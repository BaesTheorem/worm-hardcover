"""Convert the tree of one chapter to LaTeX for the serialbook class.

Rules that the conversion keeps:

- Every text node of the source goes to the output. An element that the
  converter does not know is treated as a plain container, and the report
  counts it. Thus an unknown element can lose its styling but not its words.
- The converter does not change words. It changes straight quotation marks to
  curly ones and writes the special spaces of Unicode as TeX spaces.
- Emphasis of the source stays emphasis: italic, bold, underline, strike.
"""
from __future__ import annotations

import collections
import re

from . import dom

ESCAPES = {
    "\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "$": r"\$", "&": r"\&",
    "#": r"\#", "^": r"\textasciicircum{}", "_": r"\_", "%": r"\%",
    "~": r"\textasciitilde{}",
    "\u00a0": "~",                       # no-break space
    "\u202f": r"\nobreak\hskip0.16em{}",  # narrow no-break space
    "\u2009": r"\hskip0.16em{}",          # thin space
    "\u200a": r"\hskip0.08em{}",          # hair space
    "\u2002": r"\enspace{}", "\u2003": r"\quad{}",
    "\u2004": r"\hskip0.33em{}", "\u2005": r"\hskip0.25em{}",
    "\u2006": r"\hskip0.16em{}", "\u2007": r"\hphantom{0}", "\u2008": r"\hphantom{.}",
    "\u00ad": r"\-",                      # soft hyphen
    "\u200b": r"\hskip0pt{}",             # zero-width space
    "\u2060": r"\nobreak{}",              # word joiner
    "\u2028": " ", "\u2029": " ",
}
# Characters with no printed form. They are left out and counted.
INVISIBLE = {"\ufeff", "\u200c", "\u200d", "\u200e", "\u200f", "\u202a", "\u202b",
             "\u202c", "\u202d", "\u202e", "\ufe0e", "\ufe0f"}
DASHES = "\u2014\u2015\u2e3a\u2e3b"
OPENERS = set(" \t\n\u00a0([{<\u2014\u2013-/\u201c\u2018")
ELISIONS = ("em", "til", "cause", "tis", "twas", "n", "bout", "round", "kay",
            "course", "fraid", "cept", "nother", "nuff", "im", "er", "ere",
            "cos", "coz", "s", "d", "ll", "ve", "re", "m", "t")

INLINE_EMPH = {"em", "i", "cite", "dfn", "var"}
INLINE_BOLD = {"strong", "b"}
INLINE_UNDER = {"u", "ins"}
INLINE_STRIKE = {"s", "del", "strike"}
INLINE_MONO = {"code", "tt", "kbd", "samp"}
INLINE_PLAIN = {"span", "a", "abbr", "time", "bdi", "bdo", "mark", "font", "big",
                "label", "data", "wbr", "acronym", "nobr", "ruby", "rb"}
INLINE = (INLINE_EMPH | INLINE_BOLD | INLINE_UNDER | INLINE_STRIKE | INLINE_MONO
          | INLINE_PLAIN | {"sup", "sub", "small", "br", "img", "q", "rt", "rp"})
CONTAINERS = {"div", "section", "article", "main", "body", "header", "footer",
              "aside", "figure", "figcaption", "hgroup", "center", "#document",
              "html", "details", "summary", "address", "form", "fieldset", "nav"}
HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
QUOTE_TYPES = {"z3998:letter", "z3998:verse", "z3998:poem", "z3998:song",
               "epigraph", "z3998:hymn", "z3998:signature"}

ORNAMENT_ALWAYS = set("*\u25a0\u25a1\u25aa\u25ab\u25c6\u25c7\u25cb\u25e6\u25cf"
                      "\u2299\u2619\u2767\u2766\u00a7\u2042\u203b\u2726\u2727"
                      "\u2605\u2606\u2022\u00b7#~=+\u00d7\u2248\u223c\u25ca\u2756")
ORNAMENT_REPEATED = set("-\u2013\u2014_")
PLAIN_BREAKS = {"\u25a0", "*", "***", "* * *", "#", "###", "# # #", "~", "~~~"}


def is_scene_break(text: str) -> bool:
    """True for a paragraph that holds only an ornament: '* * *', a square,
    three dashes. A lone dash or an ellipsis is speech, not a break."""
    compact = re.sub(r"\s+", "", text.replace("\u00a0", " "))
    if not compact or len(compact) > 24:
        return False
    if all(c in ORNAMENT_ALWAYS for c in compact):
        return True
    return (len(compact) >= 3 and len(set(compact)) == 1
            and compact[0] in ORNAMENT_REPEATED)


class Report:
    def __init__(self) -> None:
        self.unknown = collections.Counter()      # element names
        self.images = 0
        self.invisible = collections.Counter()    # characters left out
        self.tables = 0
        self.scene_breaks = 0
        self.dropped_text = collections.Counter() # text left out on request
        self.straight_quotes = 0

    def merge(self, other: Report) -> None:
        self.unknown.update(other.unknown)
        self.invisible.update(other.invisible)
        self.dropped_text.update(other.dropped_text)
        self.images += other.images
        self.tables += other.tables
        self.scene_breaks += other.scene_breaks
        self.straight_quotes += other.straight_quotes


class Converter:
    def __init__(self, drop_types: set[str] | None = None,
                 smart_quotes: bool = True, paragraph_style: str = "indent"):
        self.drop_types = drop_types or set()
        self.smart_quotes = smart_quotes
        self.paragraph_style = paragraph_style
        self.report = Report()
        self.out: list[str] = []
        self.prev = ""            # the source character before the current one
        self.fresh = True         # the next paragraph follows a head or a break
        self.pending_blank = False

    # ------------------------------------------------------------- text
    def escape(self, text: str, following: str = "") -> str:
        out: list[str] = []
        n = len(text)
        for i, ch in enumerate(text):
            nxt = text[i + 1] if i + 1 < n else following
            if ch in INVISIBLE:
                self.report.invisible[f"U+{ord(ch):04X}"] += 1
                continue
            if ch == '"' and self.smart_quotes:
                self.report.straight_quotes += 1
                out.append("\u201c" if (not self.prev or self.prev in OPENERS) else "\u201d")
            elif ch == "'" and self.smart_quotes:
                self.report.straight_quotes += 1
                opening = (not self.prev or self.prev in OPENERS) and nxt.isalpha()
                if opening:
                    word = re.match(r"[A-Za-z]+", text[i + 1:] or "")
                    if word and word.group(0).lower() in ELISIONS:
                        opening = False
                out.append("\u2018" if opening else "\u2019")
            elif ch in DASHES:
                out.append(ch)
                # A line can end after a long dash that joins two words.
                if nxt.isalnum() and self.prev.isalnum():
                    out.append(r"\allowbreak{}")
            elif ch in ESCAPES:
                out.append(ESCAPES[ch])
            else:
                out.append(ch)
            self.prev = ch
        return "".join(out)

    def _dropped(self, node: dom.Node) -> bool:
        if self.drop_types and (node.types() & self.drop_types):
            self.report.dropped_text[" ".join(sorted(node.types() & self.drop_types))] += 1
            return True
        return False

    def inline(self, node: dom.Node) -> str:
        """LaTeX for the children of an element, as running text."""
        parts: list[str] = []
        children = node.children
        for index, child in enumerate(children):
            if isinstance(child, str):
                text = re.sub(r"[ \t\r\n\f]+", " ", child)
                following = ""
                for later in children[index + 1:]:
                    following = later if isinstance(later, str) else later.text()
                    if following:
                        break
                parts.append(self.escape(text, following[:1]))
                continue
            tag = child.tag
            if tag in dom.HIDDEN or self._dropped(child):
                continue
            if tag == "br":
                parts.append("\\linebreakhere{}")
                self.prev = " "
                continue
            if tag == "img":
                self.report.images += 1
                continue
            if tag in ("rt", "rp"):
                continue
            inner = self.inline(child)
            if not inner.strip() and "\\linebreakhere" not in inner:
                parts.append(inner)
                continue
            style = child.style()
            wrap: list[str] = []
            if tag in INLINE_EMPH:
                wrap.append("emph")
            elif tag in INLINE_BOLD:
                wrap.append("textbf")
            elif tag in INLINE_UNDER:
                wrap.append("underLine")
            elif tag in INLINE_STRIKE:
                wrap.append("strikeThrough")
            elif tag in INLINE_MONO:
                wrap.append("texttt")
            elif tag == "sup":
                wrap.append("textsuperscript")
            elif tag == "sub":
                wrap.append("textsubscript")
            elif tag == "small":
                wrap.append("textsmaller")
            elif tag == "q":
                inner = "\u201c" + inner + "\u201d"
            elif tag not in INLINE:
                self.report.unknown[tag] += 1
            if tag not in INLINE_EMPH and "italic" in style.get("font-style", ""):
                wrap.append("emph")
            weight = style.get("font-weight", "")
            if tag not in INLINE_BOLD and (weight in ("bold", "bolder") or
                                           (weight.isdigit() and int(weight) >= 600)):
                wrap.append("textbf")
            decoration = style.get("text-decoration", "") + style.get("text-decoration-line", "")
            if tag not in INLINE_UNDER and "underline" in decoration:
                wrap.append("underLine")
            if tag not in INLINE_STRIKE and "line-through" in decoration:
                wrap.append("strikeThrough")
            if "small-caps" in style.get("font-variant", "") + style.get("font-variant-caps", ""):
                wrap.append("textsc")
            if "monospace" in style.get("font-family", ""):
                wrap.append("texttt")
            # Keep the spaces at the two ends outside the command.
            lead = inner[: len(inner) - len(inner.lstrip(" "))]
            trail = inner[len(inner.rstrip(" ")):]
            core = inner.strip(" ")
            for command in wrap:
                core = f"\\{command}{{{core}}}"
            parts.append(lead + core + trail)
        return "".join(parts)

    # ------------------------------------------------------------ blocks
    def emit(self, line: str) -> None:
        self.out.append(line)

    @staticmethod
    def _tidy(latex: str) -> str:
        latex = re.sub(r" {2,}", " ", latex).strip()
        latex = re.sub(r"^(?:\\linebreakhere\{\}\s*)+", "", latex)
        latex = re.sub(r"(?:\s*\\linebreakhere\{\})+$", "", latex)
        return latex.strip()

    def _level(self, node: dom.Node) -> int:
        style = node.style()
        value = style.get("padding-left") or style.get("margin-left") or ""
        m = re.match(r"([\d.]+)\s*(px|em|rem|pt|%)?", value)
        if not m:
            return 0
        number, unit = float(m.group(1)), m.group(2) or "px"
        per_level = {"px": 30.0, "pt": 22.0, "em": 2.0, "rem": 2.0, "%": 5.0}[unit]
        return max(0, min(6, round(number / per_level)))

    def _align(self, node: dom.Node) -> str:
        align = node.style().get("text-align", "") or node.attrs.get("align", "").lower()
        classes = node.classes()
        if align == "center" or classes & {"center", "centered", "aligncenter"}:
            return "center"
        if align in ("right", "end") or classes & {"right", "alignright"}:
            return "right"
        return ""

    def paragraph(self, node: dom.Node) -> None:
        plain = node.text().replace("\u00a0", " ").strip()
        has_image = node.find("img") is not None
        if not plain:
            if has_image:
                self.report.images += len(node.findall("img"))
            elif not self.fresh:
                self.pending_blank = True
            return
        if is_scene_break(plain):
            self.scene_break(plain)
            return
        self.prev = ""
        latex = self._tidy(self.inline(node))
        if not latex:
            return
        self._open_paragraph()
        align, level = self._align(node), self._level(node)
        if align == "center":
            self.emit(f"\\begin{{centered}}{latex}\\end{{centered}}")
        elif align == "right":
            self.emit(f"\\begin{{flushedright}}{latex}\\end{{flushedright}}")
        elif level:
            self.emit(f"\\begin{{indented}}{{{level}}}{latex}\\end{{indented}}")
        else:
            # A paragraph with forced line breaks is a group of lines: a sign,
            # the head of a letter, a list of names. It gets no indent on its
            # first line, because the other lines have none.
            flush = self.fresh or "\\linebreakhere" in latex
            self.emit(("\\noindent " if flush else "") + latex)
        self.emit("")
        self.fresh = False

    def _open_paragraph(self) -> None:
        if self.pending_blank and not self.fresh:
            self.emit("\\blankline")
        self.pending_blank = False

    def scene_break(self, symbols: str = "") -> None:
        self.pending_blank = False
        if self.fresh:          # no break right after a head or another break
            return
        self.report.scene_breaks += 1
        compact = re.sub(r"\s+", " ", symbols).strip()
        if (not compact or compact in PLAIN_BREAKS
                or set(compact.replace(" ", "")) <= ORNAMENT_REPEATED):
            self.emit("\\scenebreak")
        else:
            self.prev = ""
            self.emit(f"\\scenebreak[{self.escape(compact)}]")
        self.emit("")
        self.fresh = True

    def block(self, node: dom.Node) -> None:
        """Convert the children of a container."""
        run: list[dom.Node | str] = []     # loose inline content between blocks

        def flush() -> None:
            if any((isinstance(r, str) and r.strip()) or isinstance(r, dom.Node) for r in run):
                holder = dom.Node("p")
                holder.children = list(run)
                self.paragraph(holder)
            run.clear()

        for child in node.children:
            if isinstance(child, str):
                run.append(child)
                continue
            tag = child.tag
            if tag in dom.HIDDEN or self._dropped(child):
                continue
            if tag in INLINE and tag != "img":
                run.append(child)
                continue
            flush()
            if tag == "p":
                self.paragraph(child)
            elif tag == "hr":
                self.scene_break()
            elif tag == "img":
                self.report.images += 1
            elif tag == "blockquote" or (tag in CONTAINERS and child.types() & QUOTE_TYPES):
                self._environment("quoteblock", child)
            elif tag in HEADINGS:
                self.prev = ""
                latex = self._tidy(self.inline(child))
                if latex:
                    self.pending_blank = False
                    self.emit(f"\\subhead{{{latex}}}")
                    self.emit("")
                    self.fresh = True
            elif tag in ("ul", "ol"):
                self._list(child)
            elif tag == "li":
                self.block(child)
            elif tag == "pre":
                self._pre(child)
            elif tag == "table":
                self._table(child)
            elif tag in ("dl", "dt", "dd"):
                if tag == "dl":
                    self.block(child)
                else:
                    self.paragraph(child) if not child.find("p") else self.block(child)
            else:
                if tag not in CONTAINERS:
                    self.report.unknown[tag] += 1
                level = self._level(child)
                if level and child.find("p") is not None:
                    self._environment("indentedblock", child, f"{{{level}}}")
                else:
                    self.block(child)
        flush()

    def _environment(self, name: str, node: dom.Node, argument: str = "") -> None:
        if not node.text().strip():
            return
        self._open_paragraph()
        self.emit(f"\\begin{{{name}}}{argument}")
        self.fresh = True
        self.block(node)
        self.pending_blank = False
        self.emit(f"\\end{{{name}}}")
        self.emit("")
        self.fresh = False

    def _list(self, node: dom.Node) -> None:
        items = [c for c in node.children if isinstance(c, dom.Node) and c.tag == "li"]
        if not items:
            self.block(node)
            return
        self._open_paragraph()
        env = "seriallist" if node.tag == "ul" else "serialenum"
        self.emit(f"\\begin{{{env}}}")
        for item in items:
            self.emit("\\item ")
            self.fresh = True
            if item.find("p", "ul", "ol", "blockquote", "div") is not None:
                self.block(item)
            else:
                self.prev = ""
                self.emit(self._tidy(self.inline(item)))
                self.emit("")
        self.pending_blank = False
        self.emit(f"\\end{{{env}}}")
        self.emit("")
        self.fresh = False

    def _pre(self, node: dom.Node) -> None:
        lines = node.text().strip("\n").split("\n")
        if not any(line.strip() for line in lines):
            return
        self._open_paragraph()
        self.emit("\\begin{preblock}")
        for line in lines:
            self.prev = ""
            saved, self.smart_quotes = self.smart_quotes, False
            text = self.escape(line.replace("\t", "    "))
            self.smart_quotes = saved
            self.emit("\\preline{" + text.replace(" ", "~") + "}")
        self.emit("\\end{preblock}")
        self.emit("")
        self.fresh = False

    def _table(self, node: dom.Node) -> None:
        self.report.tables += 1
        rows = []
        for tr in node.findall("tr"):
            cells = [c for c in tr.children if isinstance(c, dom.Node) and c.tag in ("td", "th")]
            rendered = []
            for cell in cells:
                self.prev = ""
                rendered.append(self._tidy(self.inline(cell)).replace("\\linebreakhere{}", " "))
            if any(rendered):
                rows.append(rendered)
        if not rows:
            return
        self._open_paragraph()
        columns = max(len(r) for r in rows)
        if columns <= 5:
            spec = "@{}" + "l" * columns + "@{}"
            self.emit(f"\\begin{{serialtable}}{{{spec}}}")
            for row in rows:
                row = row + [""] * (columns - len(row))
                self.emit(" & ".join(row) + " \\\\")
            self.emit("\\end{serialtable}")
        else:
            for row in rows:
                self.emit("\\noindent " + " \\quad ".join(c for c in row if c))
                self.emit("")
        self.emit("")
        self.fresh = False

    # ------------------------------------------------------------- entry
    def convert(self, body: dom.Node) -> str:
        self.out = []
        self.fresh = True
        self.pending_blank = False
        self.block(body)
        while self.out and not self.out[-1].strip():
            self.out.pop()
        return "\n".join(self.out) + "\n"


def tex_escape(text: str) -> str:
    """Escape a short string (a title) for LaTeX."""
    conv = Converter(smart_quotes=True)
    return conv.escape(re.sub(r"\s+", " ", text).strip())
