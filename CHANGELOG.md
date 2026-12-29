# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html). Before 1.0.0, a minor version may contain breaking changes: they are marked **Breaking**.

Only changes visible to users are listed. CI, tests, documentation and development tooling are left out.

## [Unreleased]

## [1.0.0] - 2026-12-05

### Added

- `convention` key: `strict` (default, the previous behaviour) or `google`, which follows the Google Python Style Guide. `google` makes `returns_none`, `init_returns_none`, `documented_types`, `raises_section` and `attributes_section` optional, expects no blank line before the closing quotes, sets `type_matching = "lenient"`, `init_args_location = "either"`, turns on the exemption options below and disables `imperative_mood`, `return_type_annotation` and `raises_extraneous`. Keys set in the config file still win.
- `type_matching` option (`strict`, `equivalent`, `lenient`, default `strict`): `strict` ignores cosmetic differences (quotes, spacing, `, optional`, Sphinx `~`), `equivalent` also accepts the same type spelled differently (`Optional[X]` and `X | None`, `List` and `list`), `lenient` also lets the docstring omit `None` from a union.
- `documented_types` also applies to the type on the `Returns:` and `Yields:` lines.
- `documented_stars` policy (default `required`): `*args` and `**kwargs` entries carry their stars, or must not when `forbidden`.
- `init_args_location` option (`init`, `class`, `either`, default `init`): where the `__init__` parameters are documented.
- Exemption options, all off by default: `exclude_dunder_methods`, `exclude_private`, `exclude_overridden` (`@override`), `properties_as_attributes` (property getters documented as attributes, setters and deleters not checked).
- `sections_optional_on_one_liners` option: a one-line docstring on a fully annotated function needs no section.
- Napoleon sections: `Keyword Args` and `Other Parameters` are checked like `Args`, free-text sections (`See Also`, `Warning`, `References`, `Methods`, ...) are accepted, and multi-word headers are recognized.
- `section_alias` rule: reports Napoleon spellings (`Arguments`, `Parameters`, `Keyword Arguments`, `Return`, `Yield`, `Raise`, `Example`) and asks for the canonical name.
- `raises_extraneous` rule, configurable: a documented exception must be raised explicitly in the body. Turn it off to document exceptions propagated from called functions.
- `no_trailing_whitespace` rule.
- Per-entity suppression: `# docstring-linter: ignore` or `# docstring-linter: ignore[rule, ...]` at the end of the `def` or `class` line, or of the opening line of a module docstring. Always-on rules and policies can be named. An unknown name exits with code 2.
- `--statistics`: number of errors per rule instead of each error (`traceback` and `text` formats).
- `--quiet`: only the errors, without the config line and the summary.
- `--version`.
- `--force-exclude`: apply the exclusions to files given explicitly too. The pre-commit hook passes it.
- `--list-rules` shows the always-on rules in their own section.
- Exit code 3 on an internal error: the file is named on stderr with the traceback, and the other files are still linted.
- Python 3.13 support.

### Changed

- **Breaking:** the importable package is renamed from `linter` to `docstring_linter`. The `docstring-linter` command is unchanged.
- **Breaking:** invalid configuration, a missing path, or a file that cannot be read or parsed now exit with code 2 and a message on stderr. Syntax errors used to be printed on stdout with exit code 0, and a missing path gave "No Python files found." with exit code 0.
- **Breaking:** config values are type-checked (lists of strings, booleans, integers, choices). A wrong type is a configuration error instead of a traceback or a silent misbehaviour.
- **Breaking:** files given explicitly on the command line are always linted, even when they match `exclude`. Use `--force-exclude` to keep the previous behaviour.
- **Breaking:** `raises_match` (always-on) now only checks that documented exceptions are described. Documented exceptions that are not raised are reported by the new configurable `raises_extraneous` rule.
- **Breaking:** `Example:` is an alias of `Examples:`, reported by `section_alias`.
- `exclude` and `overrides` path patterns are resolved relative to the directory of the config file, not the current directory.
- `workers` defaults to `0` (one worker per usable CPU, sequential below 50 files) instead of `1`.
- Directories excluded by a pattern without wildcard are no longer walked.
- `imperative_mood` only checks functions and methods, and only reports a first word derived from a known verb, so nouns such as `Options` or `Settings` pass.
- `indentation`: the first entry of `Args`, `Attributes` and `Raises` must be indented by exactly 4 spaces, continuation lines by 4 or more.
- The `Config:` line is printed on stderr, so a redirected report only holds the report.
- Colors are only used when the output is a terminal, and never when `NO_COLOR` is set.
- Requires Python 3.13 or later (was 3.14 only).

### Removed

- **Breaking:** the `style` key and the hidden `--style` option. `style = "google"` is now an unknown configuration key (exit code 2).

### Fixed

- Functions defined under `if`, `try`, `with`, `for`, `while` or `match` blocks are analysed. The body of an `if __name__ == "__main__":` guard is skipped.
- `@overload` signatures no longer require a docstring.
- A generator nested in a function no longer makes the enclosing function a generator. Raises in nested functions are ignored as well.
- `raise err` with a variable no longer asks to document `err`. `raise exc` in an `except E as exc` block and a bare `raise` report the caught exception types. `raise mod.Error()` is detected.
- The first parameter of a method is skipped by position (except for `@staticmethod`), not by its `self` or `cls` name.
- Attributes assigned through tuple unpacking (`self.a, self.b = ...`) are detected.
- `(int, optional)` and string forward references (`"Node"`) no longer cause a type mismatch.
- `Returns:` without a type prefix (the Google guide form) is accepted, and a description containing `:` is no longer read as a type.
- `exclude` globs with `**` or `dir/*` match as expected.
- `select = ["ALL"]` in an override enables every rule instead of none.
- `--config` pointing to a missing file is an error instead of silently using the defaults.
- The GitHub Action passes its inputs through environment variables instead of interpolating them into the shell command.
- GitHub annotations escape special characters in messages and properties.
- "1 file checked" instead of "1 files checked".
- No traceback when the output pipe is closed early (`| head`).

## [0.9.0] - 2026-08-02

### Added

- Style policies, set to `required`, `forbidden` or `optional` instead of being turned on or off: `returns_none`, `init_returns_none`, `summary_on_first_line`, `summary_final_period`, `args_section`, `returns_section`, `yields_section`, `raises_section`, `attributes_section`, `description_section`, `examples_section`, `notes_section`, `todo_section`, `documented_types`, `returns_descriptions`. Defaults: `optional` for the description, examples, notes and todo sections, `forbidden` for `init_returns_none`, `required` for the others.
- Per-path overrides (`[[tool.docstring-linter.overrides]]`) with `paths` globs, `select`, `ignore`, policies and file-level options. Only the last matching override applies, on top of the root config.
- `traceback` output format: one location header per entity, clickable in editors.
- `--list-rules` lists the policies, the options and the overrides with their current values.
- `blank_lines_before_section` and `blank_lines_before_closing_quotes` options (default 1).
- `exclude_empty_init_module` option (default `true`): docstring optional on empty `__init__.py` modules.
- `entry_spacing` rule: entries must be written `name (type): description`.
- Always-on rules, which report an outright defect and cannot be ignored: `args_match`, `attributes_match`, `blank_lines`, `duplicate_arg`, `empty_section`, `entry_spacing`, `no_blank_line_in_section`, `raises_match`, `returns_match`, `summary_exists`, `yields_match`. Listing one in `ignore` is a configuration error.
- `*args` and `**kwargs` must be documented, with their stars.
- Descriptions are required on `Returns:`, `Yields:` and `Raises:` entries.
- Exactly one blank line is expected between the summary and the description.

### Changed

- **Breaking:** unknown configuration keys, rule names and policy values are rejected with exit code 2 instead of being ignored.
- **Breaking:** rules renamed or replaced:
  - `param_order` becomes `args_order`.
  - `returns_type_match` becomes `returns_match`, which also checks the description.
  - `yields_section` becomes the `yields_section` policy and the `yields_match` rule.
  - `attributes_section` becomes the `attributes_section` policy and the `attributes_match` rule.
  - `summary_first_line` becomes the `summary_on_first_line` policy.
  - `summary_punctuation` becomes the `summary_final_period` policy.
  - `blank_line_before_section`, `blank_line_after_section` and `closing_quotes_blank_line` merge into `blank_lines`.
  - `forbid_init_returns_none` becomes the `init_returns_none` policy.
  - `allow_oneliner` is replaced by the `returns_none` policy. Its default, `required`, applies to one-line docstrings too.
- **Breaking:** `exclude_empty_init` is renamed `exclude_empty_init_method`. It now only makes the docstring optional: an existing docstring is checked.
- **Breaking:** the default `exclude` no longer contains `test_*` and `*_test.py`: test files are linted.
- The default output format is `traceback` instead of `text`.

## [0.5.0] - 2026-07-25

### Added

- `returns_type_match` rule: the type of an existing `Returns:` section must match the signature. These errors were reported by `returns_section`.
- `attributes_section` checks both directions: every class attribute (class-level assignments and `self.<name>` assignments in `__init__`, dunder and upper-case names excluded) must be documented, and every documented attribute must exist.
- Package metadata: description, MIT license, keywords, classifiers and project URLs.

### Changed

- **Breaking:** `returns_none_init` is replaced by `forbid_init_returns_none`, enabled by default: `Returns: None` on `__init__` is reported. Disabling the rule requires it instead.
- **Breaking:** `returns_none_oneliner` is replaced by `allow_oneliner`, enabled by default: one-line docstrings are allowed on `-> None` functions. Disabling the rule reports them.
- No rule is disabled by default anymore.
- `attributes_section` no longer asks for an `Attributes:` section on classes without attributes.

### Fixed

- Positional-only parameters are checked by `args_match`.
- `raise` statements inside nested functions and lambdas are no longer attributed to the enclosing function.

## [0.4.0] - 2026-06-29

No user-visible change.

## [0.3.0] - 2026-06-29

### Added

- First release: `docstring-linter` command checking Google style docstrings of modules, classes, functions and methods.
- Rules: `docstring_exists`, `summary_exists`, `return_type_annotation`, `attributes_section`, `summary_first_line`, `summary_punctuation`, `summary_too_long`, `imperative_mood`, `section_capitalization`, `section_order`, `unknown_section`, `empty_section`, `blank_line_before_section`, `blank_line_after_section`, `no_blank_line_in_section`, `closing_quotes_blank_line`, `indentation`, `args_match`, `duplicate_arg`, `param_order`, `returns_section`, `yields_section`, `raises_match`, and the opt-in `returns_none_init` and `returns_none_oneliner`.
- Configuration in `[tool.docstring-linter]` of `pyproject.toml` or in `.docstring-linter.toml`, found in the current or a parent directory, or given with `--config`: `select`, `ignore`, `exclude`, `scope`, `workers`, `summary_max_length`, `exclude_empty_init`, `ignore_placeholder_docstrings`.
- Output formats `text`, `json` and `github-annotations`.
- Options `--list-rules`, `--format`, `--exclude`, `--workers` (parallel linting).
- GitHub Action and pre-commit hook.

[Unreleased]: https://github.com/bastgau/docstring-linter/compare/v1.0.0...develop
[1.0.0]: https://github.com/bastgau/docstring-linter/compare/v0.9.0...v1.0.0
[0.9.0]: https://github.com/bastgau/docstring-linter/compare/v0.5.0...v0.9.0
[0.5.0]: https://github.com/bastgau/docstring-linter/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/bastgau/docstring-linter/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/bastgau/docstring-linter/releases/tag/v0.3.0
