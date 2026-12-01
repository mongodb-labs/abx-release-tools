"""Sphinx configuration for the abx-release-tools documentation."""

import os

project = "abx-release-tools"
copyright = "2026, MongoDB, Inc."
author = "ABX"
release = "poc"

# Read the Docs sets the full commit hash at build time. Show the short form.
build_hash = os.environ.get("READTHEDOCS_GIT_COMMIT_HASH", "dev")[:7]
version = f"{release} ({build_hash})"

extensions = []

html_theme = "furo"
html_title = f"abx-release-tools {version}"
