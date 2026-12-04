"""Tests for release practice detection, independent of abx-release-tools."""

from __future__ import annotations

from pathlib import Path

from abx_release_tools.practices import check_practices


def write(root: Path, name: str, body: str) -> None:
    directory = root / ".github" / "workflows"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / name).write_text(body)


def messages(findings) -> str:
    return "\n".join(finding.message for finding in findings)


TRUSTED = """
on: release
jobs:
  publish:
    runs-on: ubuntu-latest
    permissions:
      id-token: write
    steps:
      - uses: pypa/gh-action-pypi-publish@release/v1
"""


def test_trusted_publishing_is_detected(tmp_path):
    write(tmp_path, "release.yml", TRUSTED)
    findings = check_practices(tmp_path)
    assert "PyPI trusted publishing in job 'publish'" in messages(findings)


def test_pypi_attestations_count_as_provenance(tmp_path):
    write(tmp_path, "release.yml", TRUSTED)
    findings = check_practices(tmp_path)
    assert "artifact signing or provenance detected (PyPI attestations)" in messages(
        findings
    )


def test_publish_without_id_token_is_an_error(tmp_path):
    body = TRUSTED.replace("    permissions:\n      id-token: write\n", "")
    write(tmp_path, "release.yml", body)
    findings = check_practices(tmp_path)
    assert any(
        finding.level == "error"
        and "needs 'permissions: id-token: write'" in finding.message
        for finding in findings
    )


def test_publish_with_a_stored_token_is_an_error(tmp_path):
    body = TRUSTED.replace(
        "      - uses: pypa/gh-action-pypi-publish@release/v1",
        "      - uses: pypa/gh-action-pypi-publish@release/v1\n"
        "        with:\n"
        "          password: secret",
    )
    write(tmp_path, "release.yml", body)
    findings = check_practices(tmp_path)
    assert any(
        finding.level == "error" and "uses a stored token" in finding.message
        for finding in findings
    )


def test_missing_practices_are_errors_in_a_release_workflow(tmp_path):
    write(
        tmp_path,
        "release.yml",
        "on: release\njobs:\n  build:\n    steps:\n      - run: echo hi\n",
    )
    findings = check_practices(tmp_path)
    assert any(
        finding.level == "error" and "SBOM generation not detected" in finding.message
        for finding in findings
    )
    assert any(
        finding.level == "warn" and "SAST not detected" in finding.message
        for finding in findings
    )
    assert not any(
        finding.level == "error" and "SAST not detected" in finding.message
        for finding in findings
    )


def test_missing_practices_are_warnings_without_a_release_workflow(tmp_path):
    write(
        tmp_path,
        "ci.yml",
        "on: push\njobs:\n  test:\n    steps:\n      - run: echo hi\n",
    )
    findings = check_practices(tmp_path)
    assert any(
        finding.level == "warn" and "SBOM generation not detected" in finding.message
        for finding in findings
    )
    assert not any(
        finding.level == "error" and "not detected" in finding.message
        for finding in findings
    )


def test_semgrep_and_coverity_are_sast(tmp_path):
    write(
        tmp_path,
        "sast.yml",
        "on: push\njobs:\n  run:\n    steps:\n"
        "      - uses: semgrep/semgrep-action@v1\n"
        "      - run: cov-build --dir cov-int make\n",
    )
    findings = check_practices(tmp_path)
    assert "SAST detected" in messages(findings)


def test_codeql_is_sast(tmp_path):
    write(
        tmp_path,
        "sast.yml",
        "on: push\njobs:\n  scan:\n    steps:\n"
        "      - uses: mongodb-labs/drivers-github-tools/codeql@abc\n",
    )
    findings = check_practices(tmp_path)
    assert "SAST detected" in messages(findings)


def test_drivers_github_tools_post_publish_is_dependency_scanning(tmp_path):
    write(
        tmp_path,
        "release.yml",
        "on: release\njobs:\n  publish:\n    steps:\n"
        "      - uses: mongodb-labs/drivers-github-tools/python/post-publish@abc\n",
    )
    findings = check_practices(tmp_path)
    assert "dependency scanning detected" in messages(findings)


def test_a_dry_run_workflow_is_detected(tmp_path):
    write(tmp_path, "release.yml", TRUSTED)
    write(
        tmp_path,
        "release-dry-run.yml",
        "name: Release dry run\non: workflow_dispatch\njobs:\n"
        "  dry-run:\n    steps:\n      - run: echo hi\n",
    )
    findings = check_practices(tmp_path)
    assert "release dry run detected (release-dry-run.yml)" in messages(findings)


def test_a_dry_run_input_is_detected(tmp_path):
    write(tmp_path, "release.yml", TRUSTED)
    write(
        tmp_path,
        "rehearse.yml",
        "on: workflow_dispatch\njobs:\n  go:\n    steps:\n"
        "      - uses: mongodb-labs/abx-release-tools/actions/upload-s3-assets@abc\n"
        '        with:\n          dry_run: "true"\n',
    )
    findings = check_practices(tmp_path)
    assert "release dry run detected (rehearse.yml)" in messages(findings)


def test_a_publishing_workflow_is_not_a_dry_run(tmp_path):
    write(tmp_path, "release.yml", TRUSTED)
    findings = check_practices(tmp_path)
    assert any(
        finding.level == "warn" and "release dry run not detected" in finding.message
        for finding in findings
    )


def test_a_manual_run_with_a_gated_publish_is_a_dry_run(tmp_path):
    write(
        tmp_path,
        "release.yml",
        """
on:
  release:
    types: [published]
  workflow_dispatch:
jobs:
  publish:
    if: github.event_name == 'release'
    runs-on: ubuntu-latest
    permissions:
      id-token: write
    steps:
      - uses: pypa/gh-action-pypi-publish@release/v1
""",
    )
    findings = check_practices(tmp_path)
    assert "release dry run detected (release.yml)" in messages(findings)


def test_an_ungated_publish_is_not_a_dry_run(tmp_path):
    write(
        tmp_path,
        "release.yml",
        """
on:
  release:
    types: [published]
  workflow_dispatch:
jobs:
  publish:
    runs-on: ubuntu-latest
    permissions:
      id-token: write
    steps:
      - uses: pypa/gh-action-pypi-publish@release/v1
""",
    )
    findings = check_practices(tmp_path)
    assert "release dry run not detected" in messages(findings)


def test_a_dry_run_is_not_required_without_a_release(tmp_path):
    write(
        tmp_path,
        "ci.yml",
        "on: push\njobs:\n  test:\n    steps:\n      - run: echo hi\n",
    )
    findings = check_practices(tmp_path)
    assert not any("dry run" in finding.message for finding in findings)


def test_zizmor_is_workflow_hardening(tmp_path):
    write(
        tmp_path,
        "zizmor.yml",
        "on: push\njobs:\n  scan:\n    steps:\n"
        "      - uses: zizmorcore/zizmor-action@abc\n",
    )
    findings = check_practices(tmp_path)
    assert "workflow hardening detected (zizmorcore/zizmor-action)" in messages(
        findings
    )


def test_zizmor_absence_is_not_reported(tmp_path):
    write(
        tmp_path,
        "release.yml",
        "on: release\njobs:\n  build:\n    steps:\n      - run: echo hi\n",
    )
    findings = check_practices(tmp_path)
    assert not any("zizmor" in finding.message for finding in findings)


def test_sast_and_dependency_updates_are_detected(tmp_path):
    write(
        tmp_path,
        "codeql.yml",
        "on: push\njobs:\n  analyze:\n    steps:\n"
        "      - uses: semgrep/semgrep-action@v1\n",
    )
    (tmp_path / ".github" / "dependabot.yml").write_text("version: 2\n")
    findings = check_practices(tmp_path)
    assert "SAST detected" in messages(findings)
    assert "dependency updates detected" in messages(findings)
