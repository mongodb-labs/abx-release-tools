"""The `abx` command line interface."""

from __future__ import annotations

from pathlib import Path

import typer

from abx_release_tools import __version__
from abx_release_tools.checks import ABX_REPO, check_repository, describe_repository
from abx_release_tools.github import check_github
from abx_release_tools.remote import target

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
    help="Check a repository for ABX release readiness.",
)

_PATH = typer.Argument(
    Path("."),
    exists=True,
    file_okay=False,
    resolve_path=True,
    help="Repository root (default: current directory).",
)


@app.command()
def check(
    path: Path = _PATH,
    repo: str | None = typer.Option(
        None,
        "--repo",
        help="<owner>/<repo> or GitHub URL to fetch instead of reading the path.",
    ),
    github: bool = typer.Option(
        False,
        "--github",
        help="Also check GitHub settings with gh (needs admin for some).",
    ),
) -> None:
    """Check the workflows and, with --github, the GitHub settings.

    Exit status is 1 when a check fails, so the command works in CI.
    """
    try:
        with target(repo, path) as (root, slug):
            report = check_repository(root)
            if github:
                report.findings.extend(check_github(root, slug))
            label = slug or str(root)
    except (ValueError, RuntimeError) as error:
        typer.echo(f"error: {error}", err=True)
        raise typer.Exit(1)

    typer.echo(f"abx-release {__version__}: {label}")
    typer.echo(f"{len(report.workflows)} workflow(s) use {ABX_REPO}")
    for finding in report.findings:
        typer.echo(f"{finding.level}: {finding.file}: {finding.message}")

    errors = len(report.errors)
    warnings = len(report.warnings)
    typer.echo()
    if errors:
        typer.echo(f"{errors} error(s), {warnings} warning(s)")
        raise typer.Exit(1)
    typer.echo(f"ready: {warnings} warning(s)")


@app.command("list")
def list_workflows(
    path: Path = _PATH,
    repo: str | None = typer.Option(
        None,
        "--repo",
        help="<owner>/<repo> or GitHub URL to fetch instead of reading the path.",
    ),
) -> None:
    """List the abx-release-tools actions each workflow uses."""
    try:
        with target(repo, path) as (root, _slug):
            summaries = describe_repository(root)
    except (ValueError, RuntimeError) as error:
        typer.echo(f"error: {error}", err=True)
        raise typer.Exit(1)
    if not summaries:
        typer.echo(f"no workflow uses {ABX_REPO}/actions")
        raise typer.Exit(1)
    for summary in summaries:
        typer.echo(summary["file"])
        for use in summary["uses"]:
            state = "pinned" if use.pinned else f"UNPINNED ({use.ref})"
            typer.echo(f"  {use.job}: {use.path} [{state}]")


if __name__ == "__main__":
    app()
