"""Tests for rules/structure.py -- indentation, section layout, closing quotes, blank lines."""

from __future__ import annotations

import pytest
from docstring_linter.config import LinterConfig, Policy
from docstring_linter.models import CodeEntity, NodeType, ParsedDocstring

from docstring_linter.rules import validate_entity

from .conftest import _cfg, _func, _neutral, _policy_only, _rule_only  # pyright: ignore[reportPrivateUsage]

# ---------------------------------------------------------------------------
# Rule => indentation
# ---------------------------------------------------------------------------


def test_indentation_under_indented_section_line() -> None:
    """Line of a section indented by 2 spaces: returns one indentation error for the section."""
    raw = "Summary.\n\nReturns:\n  int: Value.\n  More.\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _rule_only("indentation"))
    assert [e.message for e in errors if e.rule == "indentation"] == ["Line 'int: Value.' in 'Returns:' is indented by 2 spaces, expected at least 4."]


def test_indentation_first_entry_not_at_four() -> None:
    """First Args entry indented by 8 spaces: returns indentation error."""
    raw = "Summary.\n\nArgs:\n        x (int): Value.\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _rule_only("indentation"))
    assert [e.message for e in errors if e.rule == "indentation"] == ["First entry of 'Args:' is indented by 8 spaces, expected 4."]


def test_indentation_multiline_entry() -> None:
    """Entry description continued on deeper lines: no indentation error."""
    raw = "Summary.\n\nArgs:\n    x (int): A long description\n        that wraps\n            and wraps again.\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    assert not [e for e in validate_entity(entity, ParsedDocstring(summary="Summary."), _rule_only("indentation")) if e.rule == "indentation"]


def test_indentation_description_block_ignored() -> None:
    """Indented code block in the description, outside any section: no indentation error."""
    raw = "Summary.\n\nUsage:\n\n  >>> run()\n\nArgs:\n    x (int): Value.\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    assert not [e for e in validate_entity(entity, ParsedDocstring(summary="Summary."), _rule_only("indentation")) if e.rule == "indentation"]


def test_indentation_consistent() -> None:
    """Normal Google-style docstring with 2 levels: no indentation error."""
    raw = "Summary.\n\nArgs:\n    x (int): Value.\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _rule_only("indentation"))
    assert not any(e.rule == "indentation" for e in errors)


def test_indentation_one_liner_skipped() -> None:
    """One-liner docstring: indentation rule skips it, no error."""
    entity = _func(docstring="Do something.", raw_docstring="Do something.")
    errors = validate_entity(entity, ParsedDocstring(summary="Do something."), _rule_only("indentation"))
    assert not errors


# ---------------------------------------------------------------------------
# Rule => no_trailing_whitespace
# ---------------------------------------------------------------------------


def _trailing_errors(raw: str, config: LinterConfig | None = None) -> list[str]:
    """Return the messages of the no_trailing_whitespace errors for a raw docstring."""
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), config or _rule_only("no_trailing_whitespace"))
    return [e.message for e in errors if e.rule == "no_trailing_whitespace"]


def test_no_trailing_whitespace_clean() -> None:
    """Docstring without trailing space or tab: no error."""
    assert not _trailing_errors("Summary.\n\nArgs:\n    x (int): Value.\n")


def test_no_trailing_whitespace_summary_line() -> None:
    """Space after the summary: one error naming line 1."""
    assert _trailing_errors("Summary. \n\nArgs:\n    x (int): Value.\n") == ["Trailing whitespace on 1 line of the docstring, first on line 1."]


def test_no_trailing_whitespace_several_lines() -> None:
    """Two lines ending with whitespace: one error with the count and the first line."""
    assert _trailing_errors("Summary.\n\nArgs:\n    x (int): Value.  \n    y (int): Other.\t\n") == ["Trailing whitespace on 2 lines of the docstring, first on line 4."]


def test_no_trailing_whitespace_blank_line_with_spaces() -> None:
    """Blank line holding only spaces: reported."""
    assert _trailing_errors("Summary.\n    \nArgs:\n    x (int): Value.\n") == ["Trailing whitespace on 1 line of the docstring, first on line 2."]


def test_no_trailing_whitespace_closing_quotes_indentation() -> None:
    """Indentation before closing quotes on their own line: not reported."""
    assert not _trailing_errors("Summary.\n\n    ")


def test_no_trailing_whitespace_disabled() -> None:
    """Rule not enabled: trailing whitespace not reported."""
    assert not _trailing_errors("Summary. \n", _neutral())


def test_no_trailing_whitespace_empty_docstring() -> None:
    """Empty docstring: rule skips it, no error."""
    assert not _trailing_errors("")


# ---------------------------------------------------------------------------
# Rule => section_capitalization
# ---------------------------------------------------------------------------


def test_section_capitalization_wrong() -> None:
    """Lowercase section header 'args:': returns section_capitalization error."""
    raw = "Summary.\n\nargs:\n    x: Value.\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _rule_only("section_capitalization"))
    assert any(e.rule == "section_capitalization" for e in errors)


def test_section_capitalization_correct() -> None:
    """Correctly capitalized section 'Args:': no error."""
    raw = "Summary.\n\nArgs:\n    x (int): Value.\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _rule_only("section_capitalization"))
    assert not any(e.rule == "section_capitalization" for e in errors)


def test_section_capitalization_multi_word() -> None:
    """Multi-word Napoleon header 'See also:': returns section_capitalization error expecting 'See Also:'."""
    raw = "Summary.\n\nSee also:\n    other().\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _rule_only("section_capitalization"))
    assert [e.message for e in errors if e.rule == "section_capitalization"] == ["Section 'See also:' should be 'See Also:'."]


# ---------------------------------------------------------------------------
# Rule => section_alias
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(("alias", "canonical"), [("Parameters", "Args"), ("Arguments", "Args"), ("Return", "Returns"), ("Keyword Arguments", "Keyword Args"), ("Example", "Examples")])
def test_section_alias_reported(alias: str, canonical: str) -> None:
    """Napoleon alias used as a header: returns section_alias error naming the canonical spelling."""
    raw = f"Summary.\n\n{alias}:\n    x (int): Value.\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _rule_only("section_alias"))
    assert [e.message for e in errors if e.rule == "section_alias"] == [f"Section '{alias}:' should be written '{canonical}:'."]


def test_section_alias_disabled() -> None:
    """Alias used, rule off: no section_alias error."""
    raw = "Summary.\n\nParameters:\n    x (int): Value.\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    assert not [e for e in validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral()) if e.rule == "section_alias"]


# ---------------------------------------------------------------------------
# Rule => section_order
# ---------------------------------------------------------------------------


def test_section_order_wrong() -> None:
    """Returns before Args: returns section_order error."""
    raw = "Summary.\n\nReturns:\n    int: Result.\n\nArgs:\n    x (int): Value.\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _rule_only("section_order"))
    assert any(e.rule == "section_order" for e in errors)


def test_section_order_correct() -> None:
    """Args before Returns: no section_order error."""
    raw = "Summary.\n\nArgs:\n    x (int): Value.\n\nReturns:\n    int: Result.\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _rule_only("section_order"))
    assert not any(e.rule == "section_order" for e in errors)


def test_section_order_unknown_section_ignored() -> None:
    """Unknown section between known sections: order check skips it."""
    raw = "Summary.\n\nArgs:\n    x (int): Value.\n\nCustom:\n    stuff.\n\nReturns:\n    int: Result.\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _rule_only("section_order"))
    assert not any(e.rule == "section_order" for e in errors)


def test_section_order_single_section_ok() -> None:
    """Only one recognized section: no section_order error."""
    raw = "Summary.\n\nArgs:\n    x (int): Value.\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _rule_only("section_order"))
    assert not any(e.rule == "section_order" for e in errors)


def test_section_order_alias_and_free_text() -> None:
    """Parameters placed like Args, Warning anywhere: no section_order error."""
    raw = "Summary.\n\nWarning:\n    Slow.\n\nParameters:\n    x (int): Value.\n\nReturns:\n    int: Result.\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    assert not [e for e in validate_entity(entity, ParsedDocstring(summary="Summary."), _rule_only("section_order")) if e.rule == "section_order"]


def test_section_order_alias_out_of_place() -> None:
    """Return before Parameters: section_order error listing canonical names."""
    raw = "Summary.\n\nReturn:\n    int: Result.\n\nParameters:\n    x (int): Value.\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = [e for e in validate_entity(entity, ParsedDocstring(summary="Summary."), _rule_only("section_order")) if e.rule == "section_order"]
    assert [e.message for e in errors] == ["Section 'Parameters:' must come before 'Return:'. Expected order: Args, Returns."]


def test_empty_free_text_section() -> None:
    """Empty See Also section: returns empty_section error, free-text sections are known sections."""
    raw = "Summary.\n\nSee Also:\n\nArgs:\n    x (int): Value.\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral())
    assert "Section 'See Also:' is empty." in [e.message for e in errors]


def test_entry_spacing_in_alias_section() -> None:
    """Badly spaced entry under Parameters: entry_spacing applies to aliases of Args."""
    raw = "Summary.\n\nParameters:\n    x(int): Value.\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral())
    assert [e.rule for e in errors if e.rule == "entry_spacing"] == ["entry_spacing"]


# ---------------------------------------------------------------------------
# Rule => empty_section
# ---------------------------------------------------------------------------


def test_empty_section_detected() -> None:
    """Args section with no content: returns empty_section error."""
    raw = "Summary.\n\nArgs:\n\nReturns:\n    int: Result.\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _rule_only("empty_section"))
    assert any(e.rule == "empty_section" and "Args" in e.message for e in errors)


def test_empty_section_cannot_be_disabled() -> None:
    """Rule listed in ignore: the empty section is still reported, the rule is always on."""
    raw = "Summary.\n\nArgs:\n\nReturns:\n    int: Result.\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral())
    assert any(e.rule == "empty_section" for e in errors)


def test_empty_section_with_content() -> None:
    """Args section with content: no empty_section error."""
    raw = "Summary.\n\nArgs:\n    x (int): Value.\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _rule_only("empty_section"))
    assert not any(e.rule == "empty_section" for e in errors)


# ---------------------------------------------------------------------------
# Rule => blank_lines
# ---------------------------------------------------------------------------

_TWO_SECTIONS = "Summary.\n\nArgs:\n    x (int): Value.\n\nReturns:\n    int: Result.\n"
_NO_GAP = "Summary.\nArgs:\n    x (int): Value.\nReturns:\n    int: Result.\n"


def test_blank_lines_after_summary_missing() -> None:
    """Description glued to the summary: returns blank_lines error."""
    raw = "Summary.\nDescription here.\n\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral())
    assert any(e.rule == "blank_lines" and "between the summary and the description, found 0" in e.message for e in errors)


def test_blank_lines_after_summary_present() -> None:
    """One blank line between summary and description: no blank_lines error."""
    raw = "Summary.\n\nDescription here.\n\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral())
    assert not any(e.rule == "blank_lines" for e in errors)


def test_blank_lines_after_summary_too_many() -> None:
    """Two blank lines between summary and description: returns blank_lines error."""
    raw = "Summary.\n\n\nDescription here.\n\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral())
    assert any(e.rule == "blank_lines" and "found 2" in e.message for e in errors)


def test_blank_lines_after_summary_only_summary() -> None:
    """Docstring limited to a summary: the gap is not checked."""
    raw = "Summary.\n\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral())
    assert not any(e.rule == "blank_lines" for e in errors)


def test_blank_lines_after_summary_section_follows() -> None:
    """Summary followed by a section header: governed by blank_lines_before_section only."""
    raw = "Summary.\nArgs:\n    x (int): Value.\n\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    cfg = _neutral(blank_lines_before_section=0)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), cfg)
    assert not any(e.rule == "blank_lines" for e in errors)


def test_blank_lines_before_section_default_missing() -> None:
    """Default of 1, no blank line before a section header: returns blank_lines error."""
    entity = _func(docstring=_NO_GAP, raw_docstring=_NO_GAP)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral(enabled_rules=["blank_lines"]))
    assert any(e.rule == "blank_lines" and "Expected 1 blank line before 'Args:' section, found 0" in e.message for e in errors)


def test_blank_lines_before_section_default_present() -> None:
    """Default of 1, one blank line before each section header: no error."""
    entity = _func(docstring=_TWO_SECTIONS, raw_docstring=_TWO_SECTIONS)
    cfg = _neutral(enabled_rules=["blank_lines"], blank_lines_before_closing_quotes=0)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), cfg)
    assert not errors


def test_blank_lines_before_section_zero() -> None:
    """Configured to 0, no blank line before a section header: no error."""
    entity = _func(docstring=_NO_GAP, raw_docstring=_NO_GAP)
    cfg = _neutral(enabled_rules=["blank_lines"], blank_lines_before_section=0, blank_lines_before_closing_quotes=0)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), cfg)
    assert not errors


def test_blank_lines_before_section_zero_but_gap_present() -> None:
    """Configured to 0, a blank line before a section header: returns blank_lines error."""
    entity = _func(docstring=_TWO_SECTIONS, raw_docstring=_TWO_SECTIONS)
    cfg = _neutral(enabled_rules=["blank_lines"], blank_lines_before_section=0, blank_lines_before_closing_quotes=0)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), cfg)
    assert any(e.rule == "blank_lines" and "found 1" in e.message for e in errors)


def test_blank_lines_before_section_two() -> None:
    """Configured to 2, only one blank line before a section header: returns blank_lines error."""
    entity = _func(docstring=_TWO_SECTIONS, raw_docstring=_TWO_SECTIONS)
    cfg = _neutral(enabled_rules=["blank_lines"], blank_lines_before_section=2, blank_lines_before_closing_quotes=0)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), cfg)
    assert any(e.rule == "blank_lines" and "Expected 2 blank lines" in e.message for e in errors)


def test_blank_lines_section_on_first_line_skipped() -> None:
    """Section header on the first line of the docstring: not counted."""
    raw = "Args:\n    x (int): Value.\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    cfg = _neutral(enabled_rules=["blank_lines"], blank_lines_before_closing_quotes=0)
    errors = validate_entity(entity, ParsedDocstring(summary=None), cfg)
    assert not any(e.rule == "blank_lines" for e in errors)


def test_blank_lines_before_closing_quotes_default_missing() -> None:
    """Default of 1, no blank line before the closing quotes: returns blank_lines error."""
    entity = _func(docstring="Summary.\n\nDetails.", raw_docstring="Summary.\n\nDetails.\n    ")
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral(enabled_rules=["blank_lines"]))
    assert any(e.rule == "blank_lines" and 'before closing """, found 0' in e.message for e in errors)


def test_blank_lines_before_closing_quotes_default_present() -> None:
    """Default of 1, one blank line before the closing quotes: no error."""
    entity = _func(docstring="Summary.\n\nDetails.", raw_docstring="Summary.\n\nDetails.\n\n    ")
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral(enabled_rules=["blank_lines"]))
    assert not errors


def test_blank_lines_before_closing_quotes_too_many() -> None:
    """Default of 1, two blank lines before the closing quotes: returns blank_lines error."""
    entity = _func(docstring="Summary.\n\nDetails.", raw_docstring="Summary.\n\nDetails.\n\n\n    ")
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral(enabled_rules=["blank_lines"]))
    assert any(e.rule == "blank_lines" and "found 2" in e.message for e in errors)


def test_blank_lines_before_closing_quotes_zero() -> None:
    """Configured to 0, no blank line before the closing quotes: no error."""
    entity = _func(docstring="Summary.\n\nDetails.", raw_docstring="Summary.\n\nDetails.\n    ")
    cfg = _neutral(enabled_rules=["blank_lines"], blank_lines_before_closing_quotes=0)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), cfg)
    assert not errors


@pytest.mark.parametrize("expected", [0, 1])
def test_closing_quotes_on_text_line(expected: int) -> None:
    """Multi-line docstring closed on the line of its last text: one error saying so, whatever the configured count."""
    entity = _func(docstring="Summary.\n\nDetails.", raw_docstring="Summary.\n\n    Details.")
    cfg = _neutral(blank_lines_before_closing_quotes=expected)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), cfg)
    assert [e.message for e in errors] == ['Closing """ must be on its own line.']


def test_no_blank_line_in_section_cannot_be_disabled() -> None:
    """Rule listed in ignore: the blank line between entries is still reported, the rule is always on."""
    raw = "Summary.\n\nArgs:\n    x (int): First.\n\n    y (str): Second.\n\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral())
    assert any(e.rule == "no_blank_line_in_section" for e in errors)


def test_blank_lines_cannot_be_disabled() -> None:
    """Rule listed in ignore: a wrong blank line count is still reported, the rule is always on."""
    entity = _func(docstring=_NO_GAP, raw_docstring=_NO_GAP)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral())
    assert any(e.rule == "blank_lines" for e in errors)


def test_blank_lines_one_liner_skipped() -> None:
    """One-liner docstring: the closing quotes count is not checked."""
    entity = _func(docstring="Summary.", raw_docstring="Summary.")
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral(enabled_rules=["blank_lines"]))
    assert not errors


def test_blank_lines_module_skipped() -> None:
    """Module entity: the closing quotes count is not checked."""
    entity = CodeEntity(
        name="mymodule",
        node_type=NodeType.MODULE,
        line=1,
        filepath="test.py",
        docstring="Summary.\n\nDetails.",
        raw_docstring="Summary.\n\nDetails.\n",
    )
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral(enabled_rules=["blank_lines"]))
    assert not errors


# ---------------------------------------------------------------------------
# Rule => no_blank_line_in_section
# ---------------------------------------------------------------------------


def test_no_blank_line_in_args_section() -> None:
    """Blank line between two Args entries: returns no_blank_line_in_section error."""
    doc = "Summary.\n\nArgs:\n    x (int): First.\n\n    y (int): Second.\n\n    "
    entity = _func(docstring=doc, raw_docstring=doc)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _rule_only("no_blank_line_in_section"))
    assert any(e.rule == "no_blank_line_in_section" and "Args" in e.message for e in errors)


def test_no_blank_line_in_raises_section() -> None:
    """Blank line between two Raises entries: returns no_blank_line_in_section error."""
    doc = "Summary.\n\nRaises:\n    ValueError: Bad.\n\n    TypeError: Wrong.\n\n    "
    entity = _func(docstring=doc, raw_docstring=doc)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _rule_only("no_blank_line_in_section"))
    assert any(e.rule == "no_blank_line_in_section" and "Raises" in e.message for e in errors)


def test_no_blank_line_in_attributes_section() -> None:
    """Blank line between two Attributes entries: returns no_blank_line_in_section error."""
    doc = "A class.\n\nAttributes:\n    x (int): First.\n\n    y (str): Second.\n\n    "
    entity = _func(docstring=doc, raw_docstring=doc, node_type=NodeType.CLASS)
    errors = validate_entity(entity, ParsedDocstring(summary="A class."), _rule_only("no_blank_line_in_section"))
    assert any(e.rule == "no_blank_line_in_section" and "Attributes" in e.message for e in errors)


def test_no_blank_line_in_section_correct() -> None:
    """No blank lines between Args entries: no error."""
    doc = "Summary.\n\nArgs:\n    x (int): First.\n    y (int): Second.\n\n    "
    entity = _func(docstring=doc, raw_docstring=doc)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _rule_only("no_blank_line_in_section"))
    assert not errors


def test_no_blank_line_in_example_ignored() -> None:
    """Blank line inside Example section: not flagged (rule only applies to Args/Attributes/Raises)."""
    doc = "Summary.\n\nExample:\n    >>> f(1)\n\n    >>> f(2)\n\n    "
    entity = _func(docstring=doc, raw_docstring=doc)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _rule_only("no_blank_line_in_section"))
    assert not errors


# ---------------------------------------------------------------------------
# Rule => entry_spacing
# ---------------------------------------------------------------------------


def _entry(line: str) -> str:
    """Build a docstring whose Args section holds a single entry."""
    return f"Summary.\n\nArgs:\n    {line}\n\n"


def test_entry_spacing_canonical() -> None:
    """Entry written 'name (type): description': no error."""
    raw = _entry("value (str): A value.")
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral())
    assert not any(e.rule == "entry_spacing" for e in errors)


def test_entry_spacing_missing_space_before_parenthesis() -> None:
    """Entry written 'name(type): description': returns entry_spacing error."""
    raw = _entry("value(str): A value.")
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral())
    assert any(e.rule == "entry_spacing" and "value (str): description" in e.message for e in errors)


def test_entry_spacing_space_before_colon() -> None:
    """Entry written 'name (type) : description': returns entry_spacing error."""
    raw = _entry("value (str) : A value.")
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral())
    assert any(e.rule == "entry_spacing" for e in errors)


def test_entry_spacing_no_space_after_colon() -> None:
    """Entry written 'name (type):description': returns entry_spacing error."""
    raw = _entry("value (str):A value.")
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral())
    assert any(e.rule == "entry_spacing" for e in errors)


def test_entry_spacing_missing_colon() -> None:
    """Entry written 'name (type)' without its colon: returns entry_spacing error."""
    raw = _entry("value (str)")
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral())
    assert any(e.rule == "entry_spacing" and "value (str): description" in e.message for e in errors)


def test_entry_spacing_untyped_entry() -> None:
    """Entry without a type: the canonical form drops the parenthesis."""
    raw = _entry("value : A value.")
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral())
    assert any(e.rule == "entry_spacing" and "value: description" in e.message for e in errors)


def test_entry_spacing_starred_entry() -> None:
    """Starred entry written canonically: no error."""
    raw = _entry("**opts (object): Options.")
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral())
    assert not any(e.rule == "entry_spacing" for e in errors)


def test_entry_spacing_ignores_continuation_lines() -> None:
    """Continuation line of a description: not read as an entry."""
    raw = "Summary.\n\nArgs:\n    value (str): A value that\n        wraps here.\n\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral())
    assert not any(e.rule == "entry_spacing" for e in errors)


def test_entry_spacing_ignores_other_sections() -> None:
    """Returns section content: not read as an entry."""
    raw = "Summary.\n\nReturns:\n    int:A result.\n\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral())
    assert not any(e.rule == "entry_spacing" for e in errors)


def test_entry_spacing_cannot_be_disabled() -> None:
    """Rule listed in ignore: the bad spacing is still reported, the rule is always on."""
    raw = _entry("value(str): A value.")
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _cfg(enabled_rules=[]))
    assert any(e.rule == "entry_spacing" for e in errors)


# ---------------------------------------------------------------------------
# Policies => examples_section, notes_section, todo_section
# ---------------------------------------------------------------------------


def _with_section(header: str) -> str:
    """Build a docstring holding a single named section."""
    return f"Summary.\n\n{header}:\n    Content.\n\n"


def test_examples_section_required_missing() -> None:
    """Policy required, no Examples section: returns examples_section error."""
    raw = "Summary.\n\n"
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _policy_only("examples_section", Policy.REQUIRED))
    assert any(e.rule == "examples_section" and "Missing 'Examples:'" in e.message for e in errors)


def test_examples_section_required_present_plural() -> None:
    """Policy required, an Examples section: the plural spelling is accepted."""
    raw = _with_section("Examples")
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _policy_only("examples_section", Policy.REQUIRED))
    assert not any(e.rule == "examples_section" for e in errors)


def test_examples_section_forbidden_present() -> None:
    """Policy forbidden, an Example section: returns examples_section error."""
    raw = _with_section("Example")
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _policy_only("examples_section", Policy.FORBIDDEN))
    assert any(e.rule == "examples_section" and "not allowed" in e.message for e in errors)


def test_notes_section_forbidden_present() -> None:
    """Policy forbidden, a Note section: returns notes_section error."""
    raw = _with_section("Note")
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _policy_only("notes_section", Policy.FORBIDDEN))
    assert any(e.rule == "notes_section" and "not allowed" in e.message for e in errors)


def test_todo_section_forbidden_present() -> None:
    """Policy forbidden, a Todo section: returns todo_section error."""
    raw = _with_section("Todo")
    entity = _func(docstring=raw, raw_docstring=raw)
    errors = validate_entity(entity, ParsedDocstring(summary="Summary."), _policy_only("todo_section", Policy.FORBIDDEN))
    assert any(e.rule == "todo_section" and "not allowed" in e.message for e in errors)


def test_named_sections_optional_by_default() -> None:
    """Default config: Example, Note and Todo sections are neither required nor rejected."""
    for header in ("Example", "Note", "Todo"):
        raw = _with_section(header)
        entity = _func(docstring=raw, raw_docstring=raw)
        assert not validate_entity(entity, ParsedDocstring(summary="Summary."), _neutral())
