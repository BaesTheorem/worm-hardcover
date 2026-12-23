"""The converter: it keeps every word, and it changes only what it says."""
from __future__ import annotations

import collections
import unicodedata

from press import dom
from press.assemble import plain_text
from press.latex import Converter, is_scene_break, tex_escape


def convert(markup: str, **options) -> tuple[str, Converter]:
    conv = Converter(**options)
    return conv.convert(dom.body_of(dom.parse(f"<html><body>{markup}</body></html>"))), conv


def test_tex_specials_are_escaped():
    out, _ = convert("<p>50% of $5 &amp; a_b #1 {x} ~ ^ \\</p>")
    for piece in (r"50\%", r"\$5", r"\&", r"a\_b", r"\#1", r"\{x\}",
                  r"\textasciitilde{}", r"\textasciicircum{}", r"\textbackslash{}"):
        assert piece in out


def test_emphasis_keeps_its_kind():
    out, _ = convert('<p><em>a</em> <strong>b</strong> <u>c</u> <s>d</s> '
                     '<span style="text-decoration: underline;">e</span></p>')
    assert r"\emph{a}" in out
    assert r"\textbf{b}" in out
    assert r"\underLine{c}" in out
    assert r"\strikeThrough{d}" in out
    assert r"\underLine{e}" in out


def test_straight_quotes_become_curly():
    out, conv = convert("""<p>"It's here," she said. 'No,' he said. Rock 'n' roll.</p>""")
    assert "\u201cIt\u2019s here,\u201d" in out
    assert "\u2018No,\u2019" in out
    assert '"' not in out
    assert conv.report.straight_quotes > 0


def test_unknown_element_keeps_its_words():
    out, conv = convert("<p>before <blink>inside words</blink> after</p>"
                        "<custom-thing><p>a second paragraph</p></custom-thing>")
    assert "inside words" in out
    assert "a second paragraph" in out
    assert conv.report.unknown["blink"] == 1
    assert conv.report.unknown["custom-thing"] == 1


def test_scene_break_rules():
    for text in ("* * *", "***", "\u25a0", "- - -", "\u2014\u2014\u2014", "#", "~~~", "\u2042"):
        assert is_scene_break(text), text
    # Speech that is only a dash or an ellipsis is not a break.
    for text in ("\u2014", "-", "\u2026", "...", "Stop.", "", "No * here"):
        assert not is_scene_break(text), text


def test_scene_break_paragraph_becomes_the_ornament():
    out, conv = convert('<p>one</p><p style="text-align: center;">\u25a0</p><p>two</p>'
                        "<p>- - -</p><p>three</p><hr/><p>four</p>")
    assert out.count(r"\scenebreak") == 3
    assert conv.report.scene_breaks == 3
    assert "- - -" not in out


def test_speech_only_paragraph_is_kept_as_text():
    out, conv = convert("<p>\u2026</p><p>\u2014</p>")
    assert "\u2026" in out and "\u2014" in out
    assert conv.report.scene_breaks == 0


def test_a_group_of_forced_lines_has_no_first_line_indent():
    out, _ = convert("<p>alpha beta</p><p>gamma<br/>delta<br/>epsilon</p><p>zeta eta</p>")
    lines = [line for line in out.splitlines() if line]
    assert lines[0] == "\\noindent alpha beta"              # the first paragraph of a chapter
    assert lines[1].startswith("\\noindent gamma\\linebreakhere{}")
    assert lines[2] == "zeta eta"                           # a usual paragraph keeps its indent


def test_dropped_types_are_counted():
    out, conv = convert('<p>text<a epub:type="noteref" href="#n1">1</a> more</p>',
                        drop_types={"noteref"})
    assert "text" in out and "more" in out
    assert conv.report.dropped_text


def letters(text: str) -> collections.Counter:
    text = unicodedata.normalize("NFKD", text)
    return collections.Counter(c.lower() for c in text if c.isalnum())


def strip_tex(latex: str) -> str:
    """The words of a LaTeX fragment: commands go, their arguments stay."""
    import re
    latex = re.sub(r"\\begin\{serialtable\}\{.*\}", " ", latex)     # the column list
    latex = re.sub(r"\\(?:begin|end)\{[a-z]+\}(?:\{[^}]*\})?", " ", latex)
    latex = re.sub(r"\\scenebreak(?:\[[^\]]*\])?", " ", latex)
    latex = re.sub(r"\\hskip[\d.]+(?:em|pt)", " ", latex)
    latex = re.sub(r"\\[a-zA-Z]+", " ", latex)
    return latex


def test_every_letter_of_the_source_is_in_the_output():
    markup = ("<h2>A head</h2><p>First <em>paragraph</em> with <b>bold</b> words.</p>"
              "<blockquote><p>A quoted line.</p></blockquote>"
              "<ul><li>one item</li><li>two items</li></ul>"
              "<div><p>Nested <span>span <i>deep <u>deeper</u></i></span> text.</p></div>"
              "<pre>code line one\ncode line two</pre>"
              "<table><tr><td>cell a</td><td>cell b</td></tr></table>"
              "<p>Last<br/>line.</p>")
    body = dom.body_of(dom.parse(f"<html><body>{markup}</body></html>"))
    source = letters(plain_text(body, set()))
    out = Converter().convert(body)
    assert letters(strip_tex(out)) == source


def test_tex_escape_leaves_plain_words_alone():
    assert tex_escape("Gestation") == "Gestation"
    assert tex_escape("A & B") == r"A \& B"
