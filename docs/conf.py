"""Sphinx configuration for the abx-release-tools documentation."""

import os

project = "abx-release-tools"
copyright = "2026, MongoDB, Inc."
author = "ABX"

# Read the Docs sets the full commit hash at build time. Show the short form.
build_hash = os.environ.get("READTHEDOCS_GIT_COMMIT_HASH", "dev")[:7]
version = f"({build_hash})"

extensions = ["sphinx_copybutton"]

html_theme = "furo"
html_static_path = ["_static"]
html_title = f"abx-release-tools {version}"
