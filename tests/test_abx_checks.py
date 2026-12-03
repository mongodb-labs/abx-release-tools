"""Tests for the abx-release readiness checks.

Each test writes a small workflow to a temporary repository and asserts what the
checks report. The tests never call GitHub.
"""

from __future__ import annotations

from pathlib import Path

from abx_release_tools.checks import check_repository, referenced_credentials

SHA = "a" * 40
USES = "mongodb-labs/abx-release-tools/actions"


def write(root: Path, name: str, body: str) -> Path:
    directory = root / ".github" / "workflows"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / name
    path.write_text(body)
    return path


def messages(report) -> str:
    return "\n".join(f.message for f in report.findings)


GOOD = f"""
on: push
permissions:
  contents: read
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
  publish:
    runs-on: ubuntu-latest
    permissions:
      id-token: write
    steps:
      - uses: {USES}/python/publish@{SHA}
"""


def test_good_workflow_has_no_errors(tmp_path):
    write(tmp_path, "release-python.yml", GOOD)
    report = check_repository(tmp_path)
    assert report.errors == [], messages(report)
    assert "python/publish" in report.actions
    assert any(finding.level == "ok" for finding in report.findings)


def test_unpinned_action_is_an_error(tmp_path):
    write(tmp_path, "release.yml", GOOD.replace(f"setup@{SHA}", "setup@main"))
    report = check_repository(tmp_path)
    assert any("not pinned" in m for m in map(str, messages(report).splitlines()))


def test_unknown_action_is_an_error(tmp_path):
    write(tmp_path, "release.yml", GOOD.replace("python/publish", "ruby/publish"))
    report = check_repository(tmp_path)
    assert "unknown action 'ruby/publish'" in messages(report)


def test_setup_must_run_before_dependent_action(tmp_path):
    body = f"""
on: push
jobs:
  scan:
    runs-on: ubuntu-latest
    environment: release
    steps:
      - uses: {USES}/sbom@{SHA}
      - uses: {USES}/setup@{SHA}
"""
    write(tmp_path, "release.yml", body)
    report = check_repository(tmp_path)
    assert "setup must run before sbom" in messages(report)


def test_a_step_that_exports_the_environment_counts_as_setup(tmp_path):
    body = f"""
on: push
jobs:
  dry-run:
    runs-on: ubuntu-latest
    steps:
      - name: Simulate setup
        run: |
          echo "RELEASE_ASSETS=$RUNNER_TEMP/release-assets" >> "$GITHUB_ENV"
          echo "S3_ASSETS=$RUNNER_TEMP/s3-assets" >> "$GITHUB_ENV"
      - uses: {USES}/sbom@{SHA}
"""
    write(tmp_path, "release-dry-run.yml", body)
    report = check_repository(tmp_path)
    assert report.errors == [], messages(report)


def test_setup_needs_an_environment(tmp_path):
    write(tmp_path, "release.yml", GOOD.replace("    environment: release\n", ""))
    report = check_repository(tmp_path)
    assert "setup needs an environment" in messages(report)


def test_another_environment_name_is_a_warning(tmp_path):
    write(
        tmp_path,
        "release.yml",
        GOOD.replace(
            "    environment: release\n", "    environment: release-signing\n"
        ),
    )
    report = check_repository(tmp_path)
    assert report.errors == [], messages(report)
    assert "uses environment 'release-signing'" in messages(report)


def test_publish_needs_id_token_write(tmp_path):
    write(
        tmp_path,
        "release.yml",
        GOOD.replace("      id-token: write\n", "      contents: read\n"),
    )
    report = check_repository(tmp_path)
    assert "id-token: write" in messages(report)


def test_setup_missing_input_is_an_error(tmp_path):
    write(
        tmp_path,
        "release.yml",
        GOOD.replace("          aws_secret_id: ${{ secrets.AWS_SECRET_ID }}\n", ""),
    )
    report = check_repository(tmp_path)
    assert "missing input 'aws_secret_id'" in messages(report)


def test_wrong_credential_reference_is_a_warning(tmp_path):
    write(
        tmp_path,
        "release.yml",
        GOOD.replace(
            "${{ secrets.AWS_SECRET_ID }}", "${{ secrets.AWS_SIGNING_SECRET_ID }}"
        ),
    )
    report = check_repository(tmp_path)
    assert report.errors == [], messages(report)
    assert "uses another name" in messages(report)


def test_other_credential_names_are_warnings(tmp_path):
    body = (
        GOOD.replace("    environment: release\n", "    environment: release-signing\n")
        .replace("secrets.AWS_ROLE_ARN", "vars.AWS_SIGNING_ROLE_ARN")
        .replace("vars.AWS_REGION_NAME", "vars.AWS_SIGNING_REGION")
        .replace("secrets.AWS_SECRET_ID", "vars.AWS_SIGNING_SECRET_ID")
    )
    write(tmp_path, "release.yml", body)
    report = check_repository(tmp_path)
    assert report.errors == [], messages(report)
    assert len(report.warnings) == 4


def test_a_self_gated_credential_is_optional(tmp_path):
    body = f"""
on: push
jobs:
  sbom-publish:
    runs-on: ubuntu-latest
    environment: release
    steps:
      - if: vars.KONDUKTO_SECRET_ID != ''
        uses: {USES}/setup@{SHA}
        with:
          aws_role_arn: ${{{{ secrets.AWS_ROLE_ARN }}}}
          aws_region_name: ${{{{ vars.AWS_REGION_NAME }}}}
          aws_secret_id: ${{{{ vars.KONDUKTO_SECRET_ID }}}}
"""
    write(tmp_path, "release.yml", body)
    secrets, variables = referenced_credentials(tmp_path)
    assert secrets == {"AWS_ROLE_ARN"}
    assert "AWS_REGION_NAME" in variables
    assert "KONDUKTO_SECRET_ID" not in variables


def test_no_workflow_uses_the_actions(tmp_path):
    write(
        tmp_path,
        "ci.yml",
        "on: push\njobs:\n  test:\n    steps:\n      - run: echo hi\n",
    )
    report = check_repository(tmp_path)
    assert "no workflow uses" in messages(report)


def test_unparseable_workflow_is_an_error(tmp_path):
    write(tmp_path, "release.yml", "jobs: [unterminated\n")
    report = check_repository(tmp_path)
    assert "cannot parse" in messages(report)


def test_no_workflows_at_all(tmp_path):
    report = check_repository(tmp_path)
    assert "no workflow files found" in messages(report)
