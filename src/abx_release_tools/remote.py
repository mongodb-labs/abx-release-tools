"""Resolve the repository to check, locally or from GitHub.

A local checkout is the normal case. `--repo` fetches a remote repository with
a shallow clone into a temporary directory, so a person can check a repository
they do not have on disk. Only the workflows are needed for the static checks,
and the clone is removed afterwards.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path

_PREFIXES = (
    "git@github.com:",
    "ssh://git@github.com/",
    "https://github.com/",
    "http://github.com/",
)


def parse_repository(value: str) -> str:
    """Return `owner/repo` from a slug or a GitHub URL.

    Accepts `owner/repo`, an HTTPS URL, and an SSH remote. Raises ValueError
    for anything else, so a typo fails before a clone is attempted.
    """
    text = value.strip()
    for prefix in _PREFIXES:
        if text.startswith(prefix):
            text = text[len(prefix) :]
            break
    text = text.removesuffix(".git").strip("/")
    parts = text.split("/")
    if len(parts) != 2 or not all(parts):
        raise ValueError(
            f"not a GitHub repository: {value!r}; use owner/repo or a GitHub URL"
        )
    return "/".join(parts)


def _shallow_clone(slug: str, destination: Path) -> None:
    """Clone the default branch of *slug* into *destination*."""
    url = f"https://github.com/{slug}.git"
    result = subprocess.run(
        ["git", "clone", "--depth", "1", "--quiet", url, str(destination)],
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    if result.returncode != 0:
        detail = result.stderr.strip() or "git clone failed"
        raise RuntimeError(f"cannot clone {slug}: {detail}")


@contextmanager
def target(repo: str | None, path: Path):
    """Yield ``(root, slug)`` for the repository to check.

    *slug* is None for a local checkout and the `owner/repo` for `--repo`.
    The temporary clone is removed when the context exits.
    """
    if repo is None:
        yield Path(path), None
        return

    slug = parse_repository(repo)
    if not shutil.which("git"):
        raise RuntimeError("git not found; --repo needs git to fetch the repository")

    directory = Path(tempfile.mkdtemp(prefix="abx-release-"))
    try:
        _shallow_clone(slug, directory)
        yield directory, slug
    finally:
        shutil.rmtree(directory, ignore_errors=True)
