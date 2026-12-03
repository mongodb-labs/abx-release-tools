"""Optional GitHub settings checks, using the `gh` command.

GitHub settings are not in the repository, so a static check cannot see them.
These checks read presence only: the environment, its reviewers, the names of
the secrets and variables, and the ruleset targets. No secret value is read or
printed.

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
    REQUIRED_SECRETS,
    REQUIRED_VARS,
    SETUP_ENVIRONMENT,
    Finding,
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


def check_github(root: Path, slug: str | None = None) -> list[Finding]:
    """Check the GitHub settings the onboarding guide requires.

    *slug* is set when the repository came from ``--repo``. Otherwise it is
    read from the git remote of *root*.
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

    endpoint = f"repos/{slug}/environments/{SETUP_ENVIRONMENT}"
    result = _gh(["api", endpoint], root)
    if result is None or result.returncode != 0:
        report(
            "error",
            f"environment '{SETUP_ENVIRONMENT}' not found or not readable",
        )
        return findings

    data = _parse(result) or {}
    rules = data.get("protection_rules") or []
    if not any(rule.get("type") == "required_reviewers" for rule in rules):
        report(
            "error",
            f"environment '{SETUP_ENVIRONMENT}' has no required reviewers",
        )

    _check_present(
        root, endpoint, "secret", "secrets", REQUIRED_SECRETS, "error", report
    )
    _check_present(
        root, endpoint, "variable", "variables", REQUIRED_VARS, "warn", report
    )
    _check_rulesets(root, slug, report)
    return findings


def _check_present(
    root: Path,
    environment_endpoint: str,
    kind: str,
    key: str,
    required: tuple[str, ...],
    missing_level: str,
    report,
) -> None:
    """Check that each required name exists in the environment or the repository."""
    present = _names(root, f"{environment_endpoint}/{key}", key)
    if present is None:
        report("warn", f"cannot read environment {kind}s; needs admin access")
        return

    for name in required:
        if name not in present:
            report(missing_level, f"environment {kind} {name} is missing")


def _check_rulesets(root: Path, slug: str, report) -> None:
    result = _gh(["api", f"repos/{slug}/rulesets"], root)
    if result is None or result.returncode != 0:
        report("warn", "cannot read rulesets; needs admin access")
        return
    data = _parse(result) or []
    targets = {item.get("target") for item in data if isinstance(item, dict)}
    for target in ("branch", "tag"):
        if target not in targets:
            report("warn", f"no {target} ruleset found")
