"""Tests for the optional GitHub settings checks.

The gh command is replaced with a stub, so these tests never reach GitHub.
"""

from __future__ import annotations

import subprocess

from abx_release_tools import github
from abx_release_tools.github import check_github


def fake_gh(args, cwd):
    return subprocess.CompletedProcess(args, 0, stdout="[]", stderr="")


def test_skips_checks_when_no_abx_workflow_references_them(tmp_path, monkeypatch):
    monkeypatch.setattr(github.shutil, "which", lambda name: "/usr/bin/gh")
    monkeypatch.setattr(github, "_repository_slug", lambda root: "owner/repo")
    monkeypatch.setattr(github, "_gh", fake_gh)

    findings = check_github(tmp_path)
    messages = "\n".join(finding.message for finding in findings)

    assert "skipped environment checks" in messages
    assert "skipped those checks" in messages


def test_central_semgrep_check_is_sast_coverage(tmp_path, monkeypatch):
    monkeypatch.setattr(github.shutil, "which", lambda name: "/usr/bin/gh")
    monkeypatch.setattr(github, "_repository_slug", lambda root: "owner/repo")
    monkeypatch.setattr(github, "_default_branch", lambda root, slug: "main")

    def fake(args, cwd):
        if "check-runs" in " ".join(args):
            return subprocess.CompletedProcess(
                args,
                0,
                stdout=(
                    '{"check_runs":[{"name":"semgrep-cloud-platform/scan",'
                    '"conclusion":"success"}]}'
                ),
                stderr="",
            )
        return subprocess.CompletedProcess(args, 0, stdout="[]", stderr="")

    monkeypatch.setattr(github, "_gh", fake)
    findings = check_github(tmp_path)
    assert any(
        finding.level == "ok" and "SAST coverage" in finding.message
        for finding in findings
    )
