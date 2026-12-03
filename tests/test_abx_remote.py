"""Tests for resolving a repository to check.

The clone is replaced with a stub, so these tests never reach GitHub.
"""

from __future__ import annotations

import pytest

from abx_release_tools import remote
from abx_release_tools.remote import parse_repository, target


@pytest.mark.parametrize(
    "value,slug",
    [
        ("owner/repo", "owner/repo"),
        ("https://github.com/owner/repo", "owner/repo"),
        ("https://github.com/owner/repo.git", "owner/repo"),
        ("https://github.com/owner/repo/", "owner/repo"),
        ("http://github.com/owner/repo", "owner/repo"),
        ("git@github.com:owner/repo.git", "owner/repo"),
        ("ssh://git@github.com/owner/repo.git", "owner/repo"),
    ],
)
def test_parse_repository(value, slug):
    assert parse_repository(value) == slug


@pytest.mark.parametrize(
    "value",
    ["owner", "owner/repo/tree/main", "https://gitlab.com/owner/repo", ""],
)
def test_parse_repository_rejects_other_forms(value):
    with pytest.raises(ValueError):
        parse_repository(value)


def test_target_clones_and_removes_the_checkout(tmp_path, monkeypatch):
    def fake_clone(slug, destination):
        assert slug == "owner/repo"
        workflows = destination / ".github" / "workflows"
        workflows.mkdir(parents=True)
        (workflows / "release.yml").write_text("on: push\njobs: {}\n")

    monkeypatch.setattr(remote, "_shallow_clone", fake_clone)

    with target("owner/repo", tmp_path) as (root, slug):
        assert slug == "owner/repo"
        assert root != tmp_path
        assert (root / ".github" / "workflows" / "release.yml").exists()

    assert not root.exists()


def test_target_without_repo_uses_the_path(tmp_path):
    with target(None, tmp_path) as (root, slug):
        assert root == tmp_path
        assert slug is None
