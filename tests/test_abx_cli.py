"""Smoke tests for the abx-release command output."""

from pathlib import Path

from typer.testing import CliRunner

from abx_release_tools.cli import app

runner = CliRunner()
SHA = "a" * 40
USES = "mongodb-labs/abx-release-tools/actions"

GOOD = f"""
on: push
jobs:
  scan:
    runs-on: ubuntu-latest
    environment: release
    steps:
      - uses: {USES}/setup@{SHA}
        with:
          aws_role_arn: ${{{{ secrets.AWS_ROLE_ARN }}}}
          aws_region_name: ${{{{ vars.AWS_REGION_NAME }}}}
          aws_secret_id: ${{{{ secrets.AWS_SECRET_ID }}}}
      - uses: {USES}/python/generate-sbom@{SHA}
      - uses: {USES}/sbom@{SHA}
      - uses: {USES}/gpg-sign@{SHA}
"""


def write(root: Path, body: str, name: str = "release.yml") -> None:
    directory = root / ".github" / "workflows"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / name).write_text(body)


def test_check_reports_ready(tmp_path):
    write(tmp_path, GOOD)
    write(
        tmp_path,
        "on: push\njobs:\n  analyze:\n    steps:\n"
        "      - uses: github/codeql-action/analyze@v4\n",
        "codeql.yml",
    )
    result = runner.invoke(app, ["check", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert "ready" in result.output


def test_check_fails_with_errors(tmp_path):
    write(
        tmp_path,
        """
on: release
jobs:
  publish:
    runs-on: ubuntu-latest
    steps:
      - uses: pypa/gh-action-pypi-publish@release/v1
""",
    )
    result = runner.invoke(app, ["check", str(tmp_path)])
    assert result.exit_code == 1
    assert "error(s)" in result.output


def test_list_marks_an_unpinned_action(tmp_path):
    write(tmp_path, GOOD.replace(f"@{SHA}", "@main"))
    result = runner.invoke(app, ["list", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert "UNPINNED" in result.output
