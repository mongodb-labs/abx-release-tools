"""The abx-release command line interface."""

from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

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


_LEVEL_STYLES = {"error": "bold red", "warn": "bold yellow", "ok": "green"}


def _level_text(level: str) -> Text:
    return Text(level, style=_LEVEL_STYLES.get(level, ""))


def _count_text(findings) -> str:
    errors = sum(1 for finding in findings if finding.level == "error")
    warnings = sum(1 for finding in findings if finding.level == "warn")
    passed = sum(1 for finding in findings if finding.level == "ok")
    parts = []
    if errors:
        parts.append(f"{errors} error(s)")
    if warnings:
        parts.append(f"{warnings} warning(s)")
    if passed:
        parts.append(f"{passed} passed")
    return ", ".join(parts)


def _findings_panel(title: str, findings, show_file: bool) -> Panel:
    table = Table.grid(padding=(0, 2))
    table.add_column(no_wrap=True)
    if show_file:
        table.add_column(no_wrap=True)
    table.add_column(overflow="fold")

    for finding in findings:
        row = [_level_text(finding.level)]
        if show_file:
            row.append(Text(finding.file, style="bold"))
        row.append(Text(finding.message))
        table.add_row(*row)

    errors = sum(1 for finding in findings if finding.level == "error")
    warnings = sum(1 for finding in findings if finding.level == "warn")
    border = "red" if errors else "yellow" if warnings else "green"
    heading = Text.assemble(
        (title, "bold"),
        (f" ({_count_text(findings)})", "dim"),
    )
    return Panel(table, title=heading, border_style=border, padding=(0, 1))


def _print_report(report: Report, label: str) -> None:
    global_findings = [
        finding for finding in report.findings if finding.file == ".github/workflows"
    ]
    header_lines = [
        Text(f"{len(report.workflows)} workflow(s) use {ABX_REPO}", style="dim")
    ]
    if global_findings:
        table = Table.grid(padding=(0, 2))
        table.add_column(no_wrap=True)
        table.add_column(overflow="fold")
        for finding in global_findings:
            table.add_row(_level_text(finding.level), Text(finding.message))
        header_lines.append(Text(""))
        header_lines.append(table)

    header_errors = any(finding.level == "error" for finding in global_findings)
    header_warnings = any(finding.level == "warn" for finding in global_findings)
    header_border = "red" if header_errors else "yellow" if header_warnings else "cyan"
    console.print(
        Panel(
            Group(*header_lines),
            title=Text(label, style="bold cyan"),
            border_style=header_border,
            padding=(0, 1),
        )
    )

    groups = (
        (
            "Workflow checks",
            [
                finding
                for finding in report.findings
                if finding.file
                not in ("practices", "GitHub settings", ".github/workflows")
            ],
            True,
        ),
        (
            "Release practices",
            [finding for finding in report.findings if finding.file == "practices"],
            False,
        ),
        (
            "GitHub settings",
            [
                finding
                for finding in report.findings
                if finding.file == "GitHub settings"
            ],
            False,
        ),
    )
    for title, findings, show_file in groups:
        if findings:
            console.print(_findings_panel(title, findings, show_file))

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
