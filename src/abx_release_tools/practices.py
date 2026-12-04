"""Detect release practices, whether or not a repository uses abx-release-tools.

A repository can meet the SSDLC release requirements with other tools. These
checks recognize common ones and report what is present. A missing practice is
an error when the repository has a release workflow, and a warning otherwise.

Trusted publishing is checked structurally: the publish step must run in a job
with ``id-token: write`` and must not use a stored token.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

from abx_release_tools.checks import Finding, workflow_files

_RELEASE_FILE_RE = re.compile(r"release|publish", re.IGNORECASE)
_ATTESTATIONS_OFF_RE = re.compile(r"attestations:\s*false", re.IGNORECASE)
_ABX_PYPI_RE = re.compile(r"abx-release-tools/actions/python/publish@")
_ABX_NPM_RE = re.compile(r"abx-release-tools/actions/npm/publish@")
_ABX_REPO = "abx-release-tools/actions"

# Practices detected anywhere in the workflow text. The value is the evidence
# to show when one is found.
_PRACTICES = (
    (
        "SBOM generation",
        (
            r"(?i)\bcyclonedx\b",
            r"(?i)\bsyft\b",
            r"anchore/sbom-action",
            r"(?i)\bcdxgen\b",
            r"generate-sbom",
        ),
    ),
    (
        "dependency scanning",
        (
            r"abx-release-tools/actions/sbom",
            r"drivers-github-tools/(?:sbom|full-report|python/post-publish)",
            r"(?i)\bkondukto\b",
            r"(?i)pip-audit",
            r"(?i)osv-scanner",
            r"(?i)\btrivy\b",
            r"(?i)\bsnyk\b",
            r"dependency-check",
        ),
    ),
    (
        "artifact signing or provenance",
        (
            r"(?i)\bcosign\b",
            r"(?i)\bsigstore\b",
            r"attest-build-provenance",
            r"abx-release-tools/actions/gpg-sign",
            r"(?i)\bgarasign\b",
            r"gpg\s+--detach-sign",
            r"(?i)\bin-toto\b",
            r"(?i)\bslsa\b",
        ),
    ),
)

_SAST = (
    r"(?i)\bsemgrep\b",
    r"(?i)\bcoverity\b",
    r"drivers-github-tools/codeql",
    r"github/codeql-action",
)
_HARDENING = (
    r"zizmorcore/zizmor-action",
    r"(?i)\bzizmor\b",
)
# A dry run exercises the release actions without publishing. It is detected
# from the workflow name or a dry_run input, not the file name, because a
# repository can name the file anything.
_DRY_RUN_NAME_RE = re.compile(r"(?i)dry[\s_-]?run")
_DRY_RUN_INPUT_RE = re.compile(r"(?i)dry[_-]?run:\s*['\"]?true")
# A workflow can be its own dry run: `workflow_dispatch` runs everything, and
# the publish jobs are gated on the release event.
_EVENT_GATE_RE = re.compile(r"github\.event_name\s*==")
SAST_WORKFLOW_MISSING = "SAST not detected in the workflows"
_TRACING = (
    r"abx-release-tools/actions/authorized-pub",
    r"authorized-publication",
    r"abx-release-tools/actions/upload-s3-assets",
)


@dataclass
class Publish:
    job: str
    kind: str
    id_token: bool
    static_token: bool


def _load(path: Path):
    try:
        text = path.read_text()
        document = yaml.safe_load(text)
    except (OSError, yaml.YAMLError):
        return path, "", None
    return path, text, document if isinstance(document, dict) else None


def _permissions(document: dict, job: dict) -> dict:
    """Return the job permissions, as GitHub resolves them."""
    permissions = job.get("permissions")
    if permissions is None:
        permissions = document.get("permissions")
    return permissions if isinstance(permissions, dict) else {}


def _publish_steps(documents) -> list[Publish]:
    """Return the PyPI and npm publish steps, with their job permissions."""
    publishes: list[Publish] = []
    for _path, _text, document in documents:
        if document is None:
            continue
        for job_name, job in (document.get("jobs") or {}).items():
            if not isinstance(job, dict):
                continue
            id_token = _permissions(document, job).get("id-token") == "write"
            for step in job.get("steps") or []:
                if not isinstance(step, dict):
                    continue
                uses = step.get("uses")
                uses = uses.strip() if isinstance(uses, str) else ""
                run = step.get("run")
                run = run if isinstance(run, str) else ""
                values = step.get("with") or {}
                env = step.get("env") or {}

                if uses.startswith(
                    "pypa/gh-action-pypi-publish"
                ) or _ABX_PYPI_RE.search(uses):
                    static = "password" in values or "token" in values
                    publishes.append(Publish(str(job_name), "PyPI", id_token, static))
                elif "npm publish" in run or _ABX_NPM_RE.search(uses):
                    static = (
                        any(key in env for key in ("NODE_AUTH_TOKEN", "NPM_TOKEN"))
                        or "token" in values
                    )
                    publishes.append(Publish(str(job_name), "npm", id_token, static))
    return publishes


def _has_release(documents) -> bool:
    """Return True when the repository has a release workflow."""
    for path, text, document in documents:
        if _RELEASE_FILE_RE.search(path.name):
            return True
        if _ABX_REPO in text:
            return True
        if document is not None and _publish_steps([(path, text, document)]):
            return True
    return False


def _dry_run(documents) -> str | None:
    """Return the file name of a release dry-run workflow, if there is one.

    A dry run is a workflow whose name says so, or one that passes a true
    ``dry_run`` input to an action. It must not publish.
    """
    for path, text, document in documents:
        if document is None:
            continue

        if _publish_steps([(path, text, document)]):
            # The workflow publishes, so it is a dry run only when a manual
            # trigger runs it with the publish jobs gated on the event.
            triggers = document.get(True) or document.get("on") or {}
            manual = isinstance(triggers, dict) and "workflow_dispatch" in triggers
            if manual and _gates_publish_on_event(document):
                return path.name
            continue

        name = str(document.get("name") or "")
        named = _DRY_RUN_NAME_RE.search(name) or _DRY_RUN_NAME_RE.search(path.stem)
        if named or _DRY_RUN_INPUT_RE.search(text):
            return path.name
    return None


def _gates_publish_on_event(document: dict) -> bool:
    """Return True when every publishing job is gated on the event name."""
    gated = False
    for job_name, job in (document.get("jobs") or {}).items():
        if not isinstance(job, dict):
            continue
        if not _publish_steps([(Path(str(job_name)), "", {"jobs": {job_name: job}})]):
            continue
        condition = job.get("if")
        if not isinstance(condition, str) or not _EVENT_GATE_RE.search(condition):
            return False
        gated = True
    return gated


def _evidence(text: str, patterns) -> str | None:
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(0)
    return None


def _provenance(publishes: list[Publish], text: str) -> str | None:
    """Return provenance evidence from trusted publishing."""
    if any(
        p.kind == "PyPI" and p.id_token and not p.static_token for p in publishes
    ) and not _ATTESTATIONS_OFF_RE.search(text):
        return "PyPI attestations"
    if any(p.kind == "npm" and p.id_token and not p.static_token for p in publishes):
        return "npm provenance"
    return None


def check_practices(root: Path) -> list[Finding]:
    """Report the release practices detected in the repository at *root*."""
    findings: list[Finding] = []
    documents = [_load(path) for path in workflow_files(root)]
    text = "\n".join(loaded_text for _path, loaded_text, _doc in documents)
    release = _has_release(documents)
    level = "error" if release else "warn"
    publishes = _publish_steps(documents)

    for name, patterns in _PRACTICES:
        evidence = _evidence(text, patterns)
        if evidence is None and name == "artifact signing or provenance":
            evidence = _provenance(publishes, text)
        if evidence:
            findings.append(Finding("ok", "practices", f"{name} detected ({evidence})"))
        else:
            findings.append(Finding(level, "practices", f"{name} not detected"))

    sast = _evidence(text, _SAST)
    if sast:
        findings.append(Finding("ok", "practices", f"SAST detected ({sast})"))
    else:
        findings.append(Finding("warn", "practices", SAST_WORKFLOW_MISSING))

    dry_run = _dry_run(documents)
    if dry_run:
        findings.append(
            Finding("ok", "practices", f"release dry run detected ({dry_run})")
        )
    elif release:
        findings.append(Finding("warn", "practices", "release dry run not detected"))

    hardening = _evidence(text, _HARDENING)
    if hardening:
        findings.append(
            Finding("ok", "practices", f"workflow hardening detected ({hardening})")
        )

    dependabot = (root / ".github" / "dependabot.yml").exists() or (
        root / ".github" / "dependabot.yaml"
    ).exists()
    if dependabot:
        findings.append(Finding("ok", "practices", "dependency updates detected"))
    else:
        findings.append(Finding("warn", "practices", "dependency updates not detected"))

    tracing = _evidence(text, _TRACING)
    if tracing:
        findings.append(
            Finding("ok", "practices", f"release tracing detected ({tracing})")
        )
    else:
        findings.append(Finding("warn", "practices", "release tracing not detected"))

    findings.extend(_check_trusted_publishing(publishes))
    return findings


def _check_trusted_publishing(publishes: list[Publish]) -> list[Finding]:
    findings: list[Finding] = []
    if not publishes:
        findings.append(
            Finding(
                "warn",
                "practices",
                "no publish step detected; skipped trusted publishing",
            )
        )
        return findings

    seen: set[tuple[str, str]] = set()
    for publish in publishes:
        key = (publish.job, publish.kind)
        if key in seen:
            continue
        seen.add(key)
        if publish.static_token:
            findings.append(
                Finding(
                    "error",
                    "practices",
                    f"{publish.kind} publish in job '{publish.job}' uses a stored "
                    "token; use trusted publishing",
                )
            )
        elif not publish.id_token:
            findings.append(
                Finding(
                    "error",
                    "practices",
                    f"{publish.kind} publish in job '{publish.job}' needs "
                    "'permissions: id-token: write'",
                )
            )
        else:
            findings.append(
                Finding(
                    "ok",
                    "practices",
                    f"{publish.kind} trusted publishing in job '{publish.job}'",
                )
            )
    return findings
