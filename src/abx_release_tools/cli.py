"""The abx-release command line interface."""

from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console, Group
from rich.panel import Panel
from rich.text import Text

from abx_release_tools import __version__
from abx_release_tools.checks import (
    ABX_REPO,
    Report,
    check_repository,
    describe_repository,
)
from abx_release_tools.github import check_github
from abx_release_tools.practices import SAST_WORKFLOW_MISSING, check_practices
from abx_release_tools.remote import target

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
    help="Check a repository for ABX release readiness.",
)

console = Console(highlight=False)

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
            report.findings.extend(check_practices(root))
            if github:
                has_sast = any(
                    finding.level == "ok" and "SAST detected" in finding.message
                    for finding in report.findings
                )
                github_findings = check_github(root, slug, check_sast=not has_sast)
                if any(
                    finding.level == "ok" and "SAST coverage" in finding.message
                    for finding in github_findings
                ):
                    report.findings = [
                        finding
                        for finding in report.findings
                        if finding.message != SAST_WORKFLOW_MISSING
                    ]
                report.findings.extend(github_findings)
            label = slug or str(root)
    except (ValueError, RuntimeError) as error:
        _print_error(error)
        raise typer.Exit(1)

    _print_report(report, label)


def _print_error(error: Exception) -> None:
    console.print(Text.assemble(("error: ", "bold red"), (str(error), "")))


def _print_report(report: Report, label: str) -> None:
    header = Group(
        Text(label, style="bold"),
        Text(f"{len(report.workflows)} workflow(s) use {ABX_REPO}", style="dim"),
    )
    console.print(
        Panel(
            header,
            title=f"[bold cyan]abx-release {__version__}[/]",
            border_style="cyan",
            padding=(0, 1),
        )
    )

    styles = {"error": "bold red", "warn": "bold yellow", "ok": "green"}
    for finding in report.findings:
        console.print(
            Text.assemble(
                (finding.level, styles.get(finding.level, "")),
                ("  ", ""),
                (finding.file, "bold"),
                (": ", "dim"),
                (finding.message, ""),
            )
        )

    errors = len(report.errors)
    warnings = len(report.warnings)
    passed = len(report.passes)
    console.print()
    if errors:
        console.print(
            Panel(
                Text(
                    f"{errors} error(s), {warnings} warning(s), {passed} passed",
                    style="bold red",
                ),
                border_style="red",
                padding=(0, 1),
            )
        )
        raise typer.Exit(1)
    console.print(
        Panel(
            Text(
                f"ready: {passed} passed, {warnings} warning(s)",
                style="bold green",
            ),
            border_style="green",
            padding=(0, 1),
        )
    )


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
        _print_error(error)
        raise typer.Exit(1)

    if not summaries:
        console.print(Text(f"no workflow uses {ABX_REPO}/actions", style="yellow"))
        raise typer.Exit(1)

    for summary in summaries:
        console.print(Text(summary["file"], style="bold cyan"))
        for use in summary["uses"]:
            state = "pinned" if use.pinned else f"UNPINNED ({use.ref})"
            state_style = "green" if use.pinned else "bold red"
            console.print(
                Text.assemble(
                    ("  ", ""),
                    (use.job, "dim"),
                    (": ", "dim"),
                    (use.path, ""),
                    (" [", "dim"),
                    (state, state_style),
                    ("]", "dim"),
                )
            )


if __name__ == "__main__":
    app()
