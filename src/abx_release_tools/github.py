"""Optional GitHub settings checks, using the `gh` command.

GitHub settings are not in the repository, so a static check cannot see them.
These checks use the names the workflows actually reference: the environments,
secrets, and variables that the setup steps name. A name that differs from the
onboarding guide is a warning; a referenced name that does not exist is an
error.

Most of these endpoints need admin access. A check that cannot read one
reports a warning rather than a failure, so the tool stays useful to a
non-admin.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from abx_release_tools.checks import (
    SETUP_ENVIRONMENT,
    Finding,
    referenced_credentials,
    referenced_environments,
)


def _gh(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str] | None:
    """Run a `gh` command. Return None when `gh` is not installed."""
    if not shutil.which("gh"):
        return None
    return subprocess.run(
        ["gh", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


def _parse(result: subprocess.CompletedProcess[str]):
    try:
        return json.loads(result.stdout)
    except ValueError:
        return None


def _repository_slug(root: Path) -> str | None:
    result = _gh(
        ["repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner"],
        root,
    )
    if result is None or result.returncode != 0:
        return None
    return result.stdout.strip() or None


def _names(root: Path, endpoint: str, key: str) -> set[str] | None:
    """Return the names at one endpoint, or None when it cannot be read."""
    result = _gh(["api", endpoint], root)
    if result is None or result.returncode != 0:
        return None
    data = _parse(result) or {}
    if isinstance(data, dict):
        data = data.get(key) or []
    return {item.get("name") for item in data if isinstance(item, dict)}


def check_github(
    root: Path, slug: str | None = None, check_sast: bool = True
) -> list[Finding]:
    """Check the GitHub settings the workflows depend on.

    *slug* is set when the repository came from ``--repo``. Otherwise it is
    read from the git remote of *root*. Set *check_sast* to False when the
    workflows already contain a SAST tool.
    """
    findings: list[Finding] = []

    def report(level: str, message: str) -> None:
        findings.append(Finding(level, "GitHub settings", message))

    if not shutil.which("gh"):
        report("error", "gh CLI not found; install it or omit --github")
        return findings

    if slug is None:
        slug = _repository_slug(root)
    if not slug:
        report("error", "cannot resolve the repository; run inside a checkout")
        return findings

    environments = referenced_environments(root)
    if not environments:
        report(
            "warn",
            "no abx workflow references an environment; skipped environment checks",
        )
    for environment in sorted(environments):
        result = _gh(["api", f"repos/{slug}/environments/{environment}"], root)
        if result is None or result.returncode != 0:
            report("error", f"environment '{environment}' not found or not readable")
        elif environment != SETUP_ENVIRONMENT:
            report(
                "warn",
                f"environment '{environment}' differs from the onboarding "
                f"guide's '{SETUP_ENVIRONMENT}'",
            )
        else:
            report("ok", f"environment '{environment}' exists")

    if SETUP_ENVIRONMENT in environments:
        _check_reviewers(root, slug, report)

    secrets, variables = referenced_credentials(root)
    if not secrets and not variables:
        report(
            "warn",
            "no setup step references a secret or variable; skipped those checks",
        )
    _check_present(
        root, slug, environments, "secret", "secrets", secrets, "error", report
    )
    _check_present(
        root, slug, environments, "variable", "variables", variables, "warn", report
    )
    _check_rulesets(root, slug, report)
    if check_sast:
        _check_sast(root, slug, report)
    return findings


def _check_reviewers(root: Path, slug: str, report) -> None:
    result = _gh(["api", f"repos/{slug}/environments/{SETUP_ENVIRONMENT}"], root)
    if result is None or result.returncode != 0:
        return
    data = _parse(result) or {}
    rules = data.get("protection_rules") or []
    if any(rule.get("type") == "required_reviewers" for rule in rules):
        report("ok", f"environment '{SETUP_ENVIRONMENT}' has required reviewers")
    else:
        report(
            "error",
            f"environment '{SETUP_ENVIRONMENT}' has no required reviewers",
        )


def _check_present(
    root: Path,
    slug: str,
    environments: set[str],
    kind: str,
    key: str,
    required: set[str],
    missing_level: str,
    report,
) -> None:
    """Check that each referenced name exists in an environment or the repository."""
    if not required:
        return

    endpoints = [f"repos/{slug}/actions/{key}"]
    endpoints += [
        f"repos/{slug}/environments/{environment}/{key}"
        for environment in sorted(environments)
    ]

    present: set[str] = set()
    readable = False
    for endpoint in endpoints:
        names = _names(root, endpoint, key)
        if names is None:
            continue
        readable = True
        present |= names

    if not readable:
        report("warn", f"cannot read {kind}s; needs admin access")
        return

    for name in sorted(required):
        if name not in present:
            report(missing_level, f"{kind} {name} is not defined")
        else:
            report("ok", f"{kind} {name} is defined")


def _default_branch(root: Path, slug: str) -> str:
    result = _gh(
        [
            "repo",
            "view",
            slug,
            "--json",
            "defaultBranchRef",
            "--jq",
            ".defaultBranchRef.name",
        ],
        root,
    )
    if result is None or result.returncode != 0:
        return "main"
    return result.stdout.strip() or "main"


def _check_runs(root: Path, slug: str, ref: str) -> list[dict] | None:
    result = _gh(["api", f"repos/{slug}/commits/{ref}/check-runs?per_page=100"], root)
    if result is None or result.returncode != 0:
        return None
    data = _parse(result)
    if not isinstance(data, dict):
        return None
    return data.get("check_runs") or []


def _last_merged_pr_head(root: Path, slug: str) -> str | None:
    result = _gh(
        [
            "pr",
            "list",
            "--repo",
            slug,
            "--state",
            "merged",
            "--limit",
            "1",
            "--json",
            "headRefOid",
            "--jq",
            ".[0].headRefOid",
        ],
        root,
    )
    if result is None or result.returncode != 0:
        return None
    return result.stdout.strip() or None


def _check_sast(root: Path, slug: str, report) -> None:
    """Look for a central SAST check on the default branch or last merged PR."""
    branch = _default_branch(root, slug)
    refs = [(branch, branch)]
    merged = _last_merged_pr_head(root, slug)
    if merged:
        refs.append((merged, "the last merged PR"))

    readable = False
    for ref, label in refs:
        runs = _check_runs(root, slug, ref)
        if runs is None:
            continue
        readable = True
        matches = [
            run for run in runs if "semgrep" in str(run.get("name") or "").lower()
        ]
        if not matches:
            continue
        for run in matches:
            name = run.get("name")
            conclusion = str(run.get("conclusion") or "").lower()
            if conclusion in ("success", "neutral", "skipped"):
                report("ok", f"SAST coverage detected ({name} on {label})")
            else:
                report(
                    "warn",
                    f"SAST check {name} on {label} is "
                    f"{conclusion or run.get('status')}",
                )
        return

    if readable:
        report("warn", f"no central SAST check found on {branch} or the last merged PR")
    else:
        report("warn", f"cannot read check runs on {branch}; SAST coverage unknown")


def _check_rulesets(root: Path, slug: str, report) -> None:
    result = _gh(["api", f"repos/{slug}/rulesets"], root)
    if result is None or result.returncode != 0:
        report("warn", "cannot read rulesets; needs admin access")
        return
    data = _parse(result) or []
    targets = {item.get("target") for item in data if isinstance(item, dict)}
    for target in ("branch", "tag"):
        if target in targets:
            report("ok", f"{target} ruleset found")
        else:
            report("warn", f"no {target} ruleset found")
