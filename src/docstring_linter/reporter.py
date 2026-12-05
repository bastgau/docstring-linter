"""Reporter for the docstring linter.

Format lint results for CLI output, with ANSI colors on a terminal,
and JSON export for CI/CD integration.
"""

from __future__ import annotations

import json
import os
import sys
from collections import Counter
from pathlib import Path
from typing import TYPE_CHECKING

from docstring_linter.config import Policy

if TYPE_CHECKING:
    from docstring_linter.config import ConfigOverride
    from docstring_linter.models import LintError


# ANSI codes only reach a terminal, and never when NO_COLOR holds a value (https://no-color.org)
_USE_COLOR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")


def _ansi(code: str) -> str:
    """Return an ANSI escape sequence, or nothing when colors are off.

    Args:
        code (str): SGR parameter, such as '91' for red.

    Returns:
        str: The escape sequence, or an empty string.

    """
    return f"\033[{code}m" if _USE_COLOR else ""


class Colors:
    """Define ANSI color codes for terminal output, empty when colors are off.

    Attributes:
        RED (str): Red color code.
        YELLOW (str): Yellow color code.
        GREEN (str): Green color code.
        CYAN (str): Cyan color code.
        BLUE (str): Blue color code.
        WHITE (str): Bright white color code.
        BOLD (str): Bold style code.
        DIM (str): Dim style code.
        RESET (str): Reset all styles code.

    """

    RED = _ansi("91")
    YELLOW = _ansi("93")
    GREEN = _ansi("92")
    CYAN = _ansi("96")
    BLUE = _ansi("94")
    WHITE = _ansi("97")
    BOLD = _ansi("1")
    DIM = _ansi("2")
    RESET = _ansi("0")


def _files(count: int) -> str:
    """Return a file count with the matching singular or plural noun.

    Args:
        count (int): Number of files.

    Returns:
        str: '1 file' or 'N files'.

    """
    return f"{count} file" if count == 1 else f"{count} files"


def _escape_data(text: str) -> str:
    """Escape the message of a GitHub workflow command, as @actions/core does.

    Args:
        text (str): Message text.

    Returns:
        str: Text with %, carriage returns and line feeds percent-encoded.

    """
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _escape_property(text: str) -> str:
    """Escape a property value of a GitHub workflow command, as @actions/core does.

    Args:
        text (str): Property value, such as a file path.

    Returns:
        str: Text escaped like a message, plus colons and commas.

    """
    return _escape_data(text).replace(":", "%3A").replace(",", "%2C")


def _print_summary(errors: list[LintError], files_checked: int) -> None:
    """Print the closing line of a report with errors.

    Args:
        errors (list[LintError]): Lint errors found, at least one.
        files_checked (int): Total number of files checked.

    Returns:
        None

    """
    file_count = len({e.filepath for e in errors})
    error_count = len(errors)
    print(
        f"{Colors.RED}{Colors.BOLD}✗ {error_count} error{'s' if error_count > 1 else ''}{Colors.RESET} "
        f"{Colors.DIM}in {file_count} file{'s' if file_count > 1 else ''} "
        f"({_files(files_checked)} checked).{Colors.RESET}\n"
    )


def report_cli(errors: list[LintError], files_checked: int, *, quiet: bool = False) -> None:
    """Print lint results to stdout with colors.

    Args:
        errors (list[LintError]): List of lint errors to display.
        files_checked (int): Total number of files checked.
        quiet (bool): Print only the errors, without the closing summary.

    Returns:
        None

    """
    if not errors:
        if not quiet:
            print(f"{_files(files_checked)} checked, 0 errors.")
        return

    by_file: dict[str, list[LintError]] = {}
    for error in errors:
        by_file.setdefault(error.filepath, []).append(error)

    if not quiet:
        print()
    for filepath, file_errors in sorted(by_file.items()):
        print(f"{Colors.BOLD}{filepath}{Colors.RESET}")
        for error in sorted(file_errors, key=lambda e: e.line):
            print(f"  {Colors.DIM}L{error.line:<4}{Colors.RESET} {Colors.CYAN}{error.entity_name}{Colors.RESET} {Colors.RED}[{error.rule}]{Colors.RESET} {error.message}")
        print()

    if not quiet:
        _print_summary(errors, files_checked)


def report_traceback(errors: list[LintError], files_checked: int, *, quiet: bool = False) -> None:
    """Print lint results as clickable traceback-style locations.

    Each entity produces one 'File "path", line N, in name' header followed by
    its errors, the format editors turn into a clickable link.

    Args:
        errors (list[LintError]): List of lint errors to display.
        files_checked (int): Total number of files checked.
        quiet (bool): Print only the errors, without the closing summary.

    Returns:
        None

    """
    if not errors:
        if not quiet:
            print(f"{_files(files_checked)} checked, 0 errors.")
        return

    by_entity: dict[tuple[str, int, str], list[LintError]] = {}
    for error in errors:
        by_entity.setdefault((error.filepath, error.line, error.entity_name), []).append(error)

    if not quiet:
        print()
    for (filepath, line, entity_name), entity_errors in sorted(by_entity.items()):
        location = f'{Colors.BOLD}{Colors.WHITE}File "{Path(filepath).resolve()}", line {line}{Colors.RESET}'
        print(f"{location}, in {Colors.BLUE}{entity_name}{Colors.RESET}")
        for error in entity_errors:
            print(f"    {Colors.RED}[{error.rule}]{Colors.RESET} {error.message}")
        print()

    if not quiet:
        _print_summary(errors, files_checked)


def report_statistics(errors: list[LintError], files_checked: int, *, quiet: bool = False) -> None:
    """Print the number of errors per rule, most frequent first.

    Args:
        errors (list[LintError]): List of lint errors to count.
        files_checked (int): Total number of files checked.
        quiet (bool): Print only the errors, without the closing summary.

    Returns:
        None

    """
    if not errors:
        if not quiet:
            print(f"{_files(files_checked)} checked, 0 errors.")
        return

    counts = Counter(error.rule for error in errors)
    width = len(str(max(counts.values())))
    if not quiet:
        print()
    for rule, count in sorted(counts.items(), key=lambda item: (-item[1], item[0])):
        print(f"  {count:>{width}}  {Colors.RED}{rule}{Colors.RESET}")

    if not quiet:
        print()
        _print_summary(errors, files_checked)


def report_json(errors: list[LintError], files_checked: int) -> None:
    """Print lint results as JSON to stdout.

    Args:
        errors (list[LintError]): List of lint errors to serialize.
        files_checked (int): Total number of files checked.

    Returns:
        None

    """
    report = {
        "summary": {
            "files_checked": files_checked,
            "total_errors": len(errors),
            "files_with_errors": len({e.filepath for e in errors}),
        },
        "errors": [
            {
                "filepath": e.filepath,
                "line": e.line,
                "entity_name": e.entity_name,
                "node_type": e.node_type.value,
                "rule": e.rule,
                "message": e.message,
            }
            for e in sorted(errors, key=lambda e: (e.filepath, e.line))
        ],
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))


def report_github_annotations(errors: list[LintError], files_checked: int, *, quiet: bool = False) -> None:
    """Print lint results as GitHub Actions annotations to stdout.

    Args:
        errors (list[LintError]): List of lint errors to format.
        files_checked (int): Total number of files checked.
        quiet (bool): Print only the errors, without the closing summary.

    Returns:
        None

    """
    for e in sorted(errors, key=lambda e: (e.filepath, e.line)):
        print(f"::error file={_escape_property(e.filepath)},line={e.line},title={_escape_property(e.rule)}::{_escape_data(e.message)}")

    if quiet:
        return

    error_count = len(errors)
    file_count = len({e.filepath for e in errors})
    if error_count == 0:
        print(f"{_files(files_checked)} checked, 0 errors.")
    else:
        print(f"{error_count} error{'s' if error_count > 1 else ''} in {file_count} file{'s' if file_count > 1 else ''} ({_files(files_checked)} checked).")


def report_policies(registry: dict[str, str], values: dict[str, str]) -> None:
    """Print all style policies with their value in the current config.

    Args:
        registry (dict[str, str]): Policy identifier to description.
        values (dict[str, str]): Policy identifier to configured value.

    Returns:
        None

    """
    print(f"  {Colors.BOLD}{Colors.CYAN}Policies{Colors.RESET}  {Colors.DIM}required | forbidden | optional{Colors.RESET}")
    for policy, description in registry.items():
        value = values[policy]
        color = Colors.GREEN if value != "optional" else Colors.YELLOW
        print(f"    {color}{value:<10}{Colors.RESET} {Colors.BOLD}{policy:<35}{Colors.RESET} {Colors.DIM}{description}{Colors.RESET}")
    print()


def report_options(registry: dict[str, str], values: dict[str, str]) -> None:
    """Print the options that change what is checked, with their current value.

    Args:
        registry (dict[str, str]): Option identifier to description.
        values (dict[str, str]): Option identifier to configured value.

    Returns:
        None

    """
    print(f"  {Colors.BOLD}{Colors.CYAN}Options{Colors.RESET}  {Colors.DIM}settings that change what gets checked{Colors.RESET}")
    for option, description in registry.items():
        print(f"    {Colors.GREEN}{values[option]:<10}{Colors.RESET} {Colors.BOLD}{option:<35}{Colors.RESET} {Colors.DIM}{description}{Colors.RESET}")
    print()


def report_overrides(overrides: list[ConfigOverride], base: dict[str, str]) -> None:
    """Print the per-path overrides, showing only what they change.

    Args:
        overrides (list[ConfigOverride]): Overrides declared in the config file.
        base (dict[str, str]): Base value of every policy and option, for comparison.

    Returns:
        None

    """
    if not overrides:
        return

    count = len(overrides)
    print(f"  {Colors.BOLD}{Colors.CYAN}Overrides{Colors.RESET}  {Colors.DIM}{count} declared, applied in order, the last match wins{Colors.RESET}")

    for override in overrides:
        print(f"    {Colors.BOLD}{', '.join(override.paths)}{Colors.RESET}")
        if override.select is not None:
            print(f"      {Colors.GREEN}{'select':<34}{Colors.RESET}{', '.join(override.select)}")
        if override.ignore:
            print(f"      {Colors.GREEN}{'ignore':<34}{Colors.RESET}{', '.join(override.ignore)}")
        for name, value in override.values.items():
            shown = value.value if isinstance(value, Policy) else str(value)
            was = base.get(name, "")
            print(f"      {Colors.GREEN}{name:<34}{Colors.RESET}{shown:<12}{Colors.DIM}(base: {was}){Colors.RESET}")
        print()


def _print_always_on(rules: list[str], registry: dict[str, str]) -> None:
    """Print the rules that cannot be disabled, after the configurable ones.

    Args:
        rules (list[str]): Always-on rule identifiers, in category order.
        registry (dict[str, str]): Rule identifier to description.

    Returns:
        None

    """
    if not rules:
        return
    print(f"  {Colors.BOLD}{Colors.CYAN}Always on{Colors.RESET}  {Colors.DIM}cannot be disabled{Colors.RESET}")
    for rule in rules:
        print(f"    {Colors.GREEN}✔{Colors.RESET} {Colors.BOLD}{rule:<35}{Colors.RESET} {Colors.DIM}{registry[rule]}{Colors.RESET}")
    print()


def report_rules(categories: dict[str, list[str]], registry: dict[str, str], off_by_default: frozenset[str], always_on: frozenset[str], enabled: frozenset[str]) -> None:
    """Print the configurable rules grouped by category, with their enabled status.

    Rules that cannot be disabled follow in a section of their own, since they
    show up in the reports as well.

    Args:
        categories (dict[str, list[str]]): Category name to rule identifiers.
        registry (dict[str, str]): Rule identifier to description.
        off_by_default (frozenset[str]): Rules the active convention disables by default.
        always_on (frozenset[str]): Rules that cannot be disabled, listed after the categories.
        enabled (frozenset[str]): Rules enabled in the current config.

    Returns:
        None

    """
    total = len(registry) - len(always_on)
    off = len(off_by_default - always_on)
    print(f"\n{Colors.BOLD}docstring-linter rules{Colors.RESET}  {Colors.DIM}{total} configurable rules ({total - off} enabled by default, {off} disabled by default){Colors.RESET}\n")
    for category, rules in categories.items():
        listed = [rule for rule in rules if rule not in always_on]
        if not listed:
            continue
        print(f"  {Colors.BOLD}{Colors.CYAN}{category}{Colors.RESET}")
        for rule in listed:
            is_enabled = rule in enabled
            status = f"{Colors.GREEN}✔{Colors.RESET}" if is_enabled else f"{Colors.RED}✘{Colors.RESET}"
            opt_in = f"  {Colors.YELLOW}(disabled by default){Colors.RESET}" if rule in off_by_default else ""
            name_style = Colors.BOLD if is_enabled else Colors.DIM
            print(f"    {status} {name_style}{rule:<35}{Colors.RESET} {Colors.DIM}{registry[rule]}{Colors.RESET}{opt_in}")
        print()

    _print_always_on([rule for rules in categories.values() for rule in rules if rule in always_on], registry)
