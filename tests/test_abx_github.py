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
