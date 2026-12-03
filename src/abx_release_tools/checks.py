"""Static readiness checks for ABX release workflows.

The contract lives in this module, not in per-repository configuration. A
repository either wires the actions in ``abx-release-tools`` the way the
onboarding guide says, or the check reports what is missing. Reading the
repository is enough: no list of known repositories is kept.

The checks read GitHub Actions workflow files with a YAML parser, so they see
job structure. A regex over the file cannot tell which job a step belongs to,
which is what the ordering and permission checks need.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

ABX_REPO = "mongodb-labs/abx-release-tools"

# One workflow line: mongodb-labs/abx-release-tools/actions/<path>@<ref>
_ABX_USES_RE = re.compile(
    rf"^{re.escape(ABX_REPO)}/actions/(?P<path>[\w./-]+)@(?P<ref>\S+)$"
)
_SHA_RE = re.compile(r"^[0-9a-f]{40}$")
_RELEASE_FILE_RE = re.compile(r"release|publish", re.IGNORECASE)
_EXPR_REF_RE = re.compile(
    r"\$\{\{\s*(?P<kind>secrets|vars)\.(?P<name>[A-Za-z0-9_]+)\s*\}\}"
)
_GATE_RE = re.compile(
    r"\b(?P<kind>secrets|vars)\.(?P<name>[A-Za-z0-9_]+)\s*!=\s*['\"]{2}"
)

# Every action this repository ships, by the path a caller writes after
# `abx-release-tools/actions/`.
KNOWN_ACTIONS = frozenset(
    {
        "setup",
        "sbom",
        "gpg-sign",
        "authorized-pub",
        "upload-s3-assets",
        "python/generate-sbom",
        "python/publish",
        "npm/publish",
    }
)

# Actions that read the environment `setup` exports. They must run after
# `setup` in the same job: the environment does not cross job boundaries.
NEEDS_SETUP = frozenset({"sbom", "gpg-sign", "authorized-pub", "upload-s3-assets"})

# Actions that exchange the OIDC token. The job needs `id-token: write`.
NEEDS_ID_TOKEN = frozenset({"python/publish", "npm/publish"})

# The onboarding guide names the environment and the credentials. The role
# trust policy is bound to that environment, so a different name cannot assume
# the role. The secrets are environment secrets and the region is an
# environment variable.
SETUP_ENVIRONMENT = "release"
SETUP_INPUTS = {
    "aws_role_arn": "secrets.AWS_ROLE_ARN",
    "aws_region_name": "vars.AWS_REGION_NAME",
    "aws_secret_id": "secrets.AWS_SECRET_ID",
}
REQUIRED_SECRETS = ("AWS_ROLE_ARN", "AWS_SECRET_ID")
REQUIRED_VARS = ("AWS_REGION_NAME",)


@dataclass
class Finding:
    level: str  # "error" or "warn"
    file: str
    message: str


@dataclass
class ActionUse:
    job: str
    index: int
    path: str
    ref: str

    @property
    def pinned(self) -> bool:
        return bool(_SHA_RE.match(self.ref))


@dataclass
class Report:
    workflows: list[str] = field(default_factory=list)
    actions: dict[str, list[str]] = field(default_factory=dict)
    findings: list[Finding] = field(default_factory=list)

    @property
    def errors(self) -> list[Finding]:
        return [finding for finding in self.findings if finding.level == "error"]

    @property
    def warnings(self) -> list[Finding]:
        return [finding for finding in self.findings if finding.level == "warn"]

    @property
    def passes(self) -> list[Finding]:
        return [finding for finding in self.findings if finding.level == "ok"]


def workflow_files(root: Path) -> list[Path]:
    """Return the workflow files under *root*, in name order."""
    directory = Path(root) / ".github" / "workflows"
    if not directory.is_dir():
        return []
    return sorted(
        path
        for path in directory.iterdir()
        if path.suffix in (".yml", ".yaml") and path.is_file()
    )


def _abx_uses(job_name: str, job: dict) -> list[ActionUse]:
    """Return the abx-release-tools actions a job uses, in step order."""
    uses = []
    for index, step in enumerate(job.get("steps") or []):
        if not isinstance(step, dict):
            continue
        reference = step.get("uses")
        if not isinstance(reference, str):
            continue
        match = _ABX_USES_RE.match(reference.strip())
        if match:
            uses.append(
                ActionUse(
                    job=job_name,
                    index=index,
                    path=match.group("path"),
                    ref=match.group("ref"),
                )
            )
    return uses


_SETUP_ENV_VARS = ("RELEASE_ASSETS", "S3_ASSETS")


def _is_simulated_setup(step: dict) -> bool:
    """Return True when a step exports the release environment itself.

    The dry-run example does this instead of calling the setup action, because
    it has no AWS access. The step writes the variables the other actions read
    to ``GITHUB_ENV``, so it counts for the ordering check.
    """
    script = step.get("run")
    if not isinstance(script, str):
        return False
    return "GITHUB_ENV" in script and all(name in script for name in _SETUP_ENV_VARS)


def _environment_name(job: dict) -> str | None:
    environment = job.get("environment")
    if isinstance(environment, str):
        return environment
    if isinstance(environment, dict):
        return environment.get("name")
    return None


def _effective_permissions(document: dict, job: dict) -> dict:
    """Return the permissions of a job, as GitHub resolves them.

    A job-level `permissions` block replaces the workflow-level block; the two
    do not merge. A string form (`read-all`) is returned as an empty map,
    because it grants no write scope.
    """
    permissions = job.get("permissions")
    if permissions is None:
        permissions = document.get("permissions")
    if isinstance(permissions, dict):
        return permissions
    return {}


def check_repository(root: Path) -> Report:
    """Run the static checks over the workflows of the repository at *root*."""
    report = Report()
    files = workflow_files(root)
    if not files:
        report.findings.append(
            Finding("error", ".github/workflows", "no workflow files found")
        )
        return report

    any_abx = False
    for path in files:
        any_abx = _check_workflow(path, report) or any_abx

    if not any_abx:
        report.findings.append(
            Finding(
                "error",
                ".github/workflows",
                f"no workflow uses {ABX_REPO}/actions; complete the onboarding guide",
            )
        )
    return report


def _check_workflow(path: Path, report: Report) -> bool:
    """Check one workflow. Return True when it uses an abx-release-tools action."""
    name = path.name
    try:
        text = path.read_text()
        document = yaml.safe_load(text)
    except (OSError, yaml.YAMLError) as error:
        report.findings.append(Finding("error", name, f"cannot parse: {error}"))
        return False

    if not isinstance(document, dict):
        return False

    jobs = document.get("jobs") or {}
    uses: list[ActionUse] = []
    for job_name, job in jobs.items():
        if isinstance(job, dict):
            uses.extend(_abx_uses(str(job_name), job))

    if not uses:
        if _RELEASE_FILE_RE.search(name):
            report.findings.append(
                Finding(
                    "warn",
                    name,
                    f"release-like workflow does not use {ABX_REPO}/actions",
                )
            )
        return False

    report.workflows.append(name)
    known_ok = True
    pinned_ok = True
    for use in uses:
        if use.path not in KNOWN_ACTIONS:
            known_ok = False
            report.findings.append(
                Finding(
                    "error",
                    name,
                    f"job '{use.job}': unknown action '{use.path}'",
                )
            )
        if not use.pinned:
            pinned_ok = False
            report.findings.append(
                Finding(
                    "error",
                    name,
                    f"job '{use.job}': {use.path} is not pinned to a "
                    f"40-character commit SHA (ref: {use.ref})",
                )
            )
        report.actions.setdefault(use.path, []).append(use.ref)

    if known_ok:
        _ok(report, name, "action paths are known")
    if pinned_ok:
        _ok(report, name, "actions are pinned to a commit SHA")

    order_ok, environment_ok, id_token_ok = _check_jobs(name, document, jobs, report)
    if order_ok:
        _ok(report, name, "setup runs before the actions that need it")
    if environment_ok:
        _ok(report, name, f"setup jobs declare environment: {SETUP_ENVIRONMENT}")
    if id_token_ok:
        _ok(report, name, "publish jobs declare id-token: write")

    inputs_ok = _check_setup_steps(name, jobs, report)
    if inputs_ok:
        _ok(report, name, "setup inputs match the onboarding guide")
    return True


def _ok(report: Report, file: str, message: str) -> None:
    report.findings.append(Finding("ok", file, message))


def _check_jobs(
    name: str, document: dict, jobs: dict, report: Report
) -> tuple[bool | None, bool | None, bool | None]:
    """Check ordering, environment and permissions, one job at a time.

    Each return value is None when the check does not apply to the workflow.
    """
    order_ok: bool | None = None
    environment_ok: bool | None = None
    id_token_ok: bool | None = None

    for job_name, job in jobs.items():
        if not isinstance(job, dict):
            continue
        uses = _abx_uses(str(job_name), job)
        if not uses:
            continue

        setup_uses = [use.index for use in uses if use.path == "setup"]
        simulated = [
            index
            for index, step in enumerate(job.get("steps") or [])
            if _is_simulated_setup(step)
        ]
        setup_indexes = setup_uses + simulated
        for use in uses:
            if use.path not in NEEDS_SETUP:
                continue
            if order_ok is None:
                order_ok = True
            if not any(index < use.index for index in setup_indexes):
                order_ok = False
                report.findings.append(
                    Finding(
                        "error",
                        name,
                        f"job '{job_name}': setup must run before {use.path}",
                    )
                )

        if setup_uses:
            if environment_ok is None:
                environment_ok = True
            environment = _environment_name(job)
            if environment is None:
                environment_ok = False
                report.findings.append(
                    Finding(
                        "error",
                        name,
                        f"job '{job_name}': setup needs an environment, "
                        "because the role trust policy names one",
                    )
                )
            elif environment != SETUP_ENVIRONMENT:
                environment_ok = False
                report.findings.append(
                    Finding(
                        "warn",
                        name,
                        f"job '{job_name}': setup uses environment "
                        f"'{environment}'; the onboarding guide names it "
                        f"'{SETUP_ENVIRONMENT}'",
                    )
                )

        if any(use.path in NEEDS_ID_TOKEN for use in uses):
            if id_token_ok is None:
                id_token_ok = True
            permissions = _effective_permissions(document, job)
            if permissions.get("id-token") != "write":
                id_token_ok = False
                report.findings.append(
                    Finding(
                        "error",
                        name,
                        f"job '{job_name}': publishing needs "
                        "'permissions: id-token: write'",
                    )
                )

    return order_ok, environment_ok, id_token_ok


def _canonical(value) -> str:
    """Remove whitespace so `${{secrets.X}}` and `${{ secrets.X }}` compare equal."""
    return re.sub(r"\s+", "", str(value))


def _check_setup_steps(name: str, jobs: dict, report: Report) -> bool | None:
    """Check that each setup step uses the inputs the onboarding guide names.

    Returns None when the workflow has no setup step.
    """
    seen = False
    ok = True
    for job_name, job in jobs.items():
        if not isinstance(job, dict):
            continue
        for step in job.get("steps") or []:
            if not isinstance(step, dict):
                continue
            reference = step.get("uses")
            if not isinstance(reference, str):
                continue
            match = _ABX_USES_RE.match(reference.strip())
            if not match or match.group("path") != "setup":
                continue
            seen = True
            values = step.get("with") or {}
            for input_name, expected in SETUP_INPUTS.items():
                value = values.get(input_name)
                if not value:
                    ok = False
                    report.findings.append(
                        Finding(
                            "error",
                            name,
                            f"job '{job_name}': setup is missing input '{input_name}'",
                        )
                    )
                elif _canonical(value) != "${{" + expected + "}}":
                    ok = False
                    report.findings.append(
                        Finding(
                            "warn",
                            name,
                            f"job '{job_name}': setup input '{input_name}' "
                            f"uses another name; the onboarding guide uses "
                            f"${{{{ {expected} }}}}",
                        )
                    )
    return ok if seen else None


def _gate_names(step: dict) -> set[tuple[str, str]]:
    """Return the credentials a step uses as its own non-empty gate."""
    condition = step.get("if")
    if not isinstance(condition, str):
        return set()
    return set(_GATE_RE.findall(condition))


def referenced_credentials(root: Path) -> tuple[set[str], set[str]]:
    """Return the secret and variable names a repository passes to setup.

    A name that a step uses only when that same name is set, such as
    ``if: vars.KONDUKTO_SECRET_ID != ''``, is optional. It is not returned,
    because the absent name disables the step by design.
    """
    secrets: set[str] = set()
    variables: set[str] = set()
    for path in workflow_files(root):
        try:
            document = yaml.safe_load(path.read_text())
        except (OSError, yaml.YAMLError):
            continue
        if not isinstance(document, dict):
            continue
        for job in (document.get("jobs") or {}).values():
            if not isinstance(job, dict):
                continue
            for step in job.get("steps") or []:
                if not isinstance(step, dict):
                    continue
                reference = step.get("uses")
                if not isinstance(reference, str):
                    continue
                match = _ABX_USES_RE.match(reference.strip())
                if not match or match.group("path") != "setup":
                    continue
                gates = _gate_names(step)
                for value in (step.get("with") or {}).values():
                    for kind, name in _EXPR_REF_RE.findall(str(value)):
                        if (kind, name) in gates:
                            continue
                        (secrets if kind == "secrets" else variables).add(name)
    return secrets, variables


def referenced_environments(root: Path) -> set[str]:
    """Return the environment names used by jobs that run abx actions."""
    environments: set[str] = set()
    for path in workflow_files(root):
        try:
            document = yaml.safe_load(path.read_text())
        except (OSError, yaml.YAMLError):
            continue
        if not isinstance(document, dict):
            continue
        for job in (document.get("jobs") or {}).values():
            if not isinstance(job, dict) or not _abx_uses("", job):
                continue
            environment = _environment_name(job)
            if environment:
                environments.add(environment)
    return environments


def describe_repository(root: Path) -> list[dict]:
    """Return one summary per workflow that uses abx-release-tools actions."""
    summaries = []
    for path in workflow_files(root):
        try:
            document = yaml.safe_load(path.read_text())
        except (OSError, yaml.YAMLError):
            continue
        if not isinstance(document, dict):
            continue
        uses = []
        for job_name, job in (document.get("jobs") or {}).items():
            if isinstance(job, dict):
                uses.extend(_abx_uses(str(job_name), job))
        if uses:
            summaries.append({"file": path.name, "uses": uses})
    return summaries
