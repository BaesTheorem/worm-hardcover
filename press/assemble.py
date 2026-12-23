"""Write the LaTeX files of one volume."""
from __future__ import annotations

import re
from pathlib import Path

from . import dom
from .book import Book, Part, display_title
from .latex import Converter, Report, tex_escape
from .series import Series, Volume, cut, parts_range_text, volume_title

DEFAULT_LAYOUT = {"size": 11.5, "leading": 14.5, "lines": 36,
                  "paragraphs": "indent", "toc_columns": 3}


def source_words(body: dom.Node, drop_types: set[str]) -> int:
    return len(plain_text(body, drop_types).split())


def plain_text(node: dom.Node, drop_types: set[str]) -> str:
    """The reading text of a tree. This walk is separate from the converter:
    bin/check-text compares its result with the text of the PDF."""
    parts: list[str] = []

    def walk(n: dom.Node) -> None:
        for child in n.children:
            if isinstance(child, str):
                parts.append(child)
            elif child.tag in dom.HIDDEN or (drop_types and child.types() & drop_types):
                continue
            else:
                if child.tag in ("p", "br", "div", "li", "tr", "blockquote", "hr",
                                 "h1", "h2", "h3", "h4", "h5", "h6", "td", "th"):
                    parts.append("\n")
                walk(child)

    walk(node)
    return "".join(parts)


def _macro(name: str, value: str) -> str:
    return f"\\def\\{name}{{{value}}}"


def volume_data(series: Series, book: Book) -> list[dict]:
    """Title, range and parts of each volume, from the source."""
    out = []
    for volume in series.volumes:
        parts = cut(series, book, volume)
        out.append({
            "number": volume.number,
            "roman": volume.roman,
            "title": volume_title(series, volume, parts),
            "range": parts_range_text(series, parts),
            "parts": [{"label": p.label, "title": p.title,
                       "chapters": len(p.chapters)} for p in parts],
            "chapters": sum(len(p.chapters) for p in parts),
        })
    return out


def write_volume(series: Series, book: Book, volume: Volume, out_dir: Path,
                 layout: dict | None = None) -> dict:
    """Write vol.tex and one file for each chapter. Returns facts on the
    volume, with the report of the converter."""
    layout = {**DEFAULT_LAYOUT, **series.layout, **(layout or {})}
    drop_types = set(series.drop_types)
    parts: list[Part] = cut(series, book, volume)
    data = volume_data(series, book)
    this = next(d for d in data if d["number"] == volume.number)
    chapters_dir = out_dir / "chapters"
    chapters_dir.mkdir(parents=True, exist_ok=True)
    for old in chapters_dir.glob("ch-*.tex"):
        old.unlink()

    report = Report()
    words = 0
    body: list[str] = []
    multi = len(series.volumes) > 1
    for part in parts:
        if part.title or part.label:
            body.append(f"\\arc{{{tex_escape(part.label)}}}{{{tex_escape(part.title)}}}")
        for chapter in part.chapters:
            conv = Converter(drop_types=drop_types,
                             paragraph_style=layout["paragraphs"])
            latex = conv.convert(chapter.body)
            report.merge(conv.report)
            words += source_words(chapter.body, drop_types)
            name = f"ch-{chapter.number:04d}"
            (chapters_dir / f"{name}.tex").write_text(latex, encoding="utf-8")
            head = tex_escape(display_title(part, chapter))
            body.append(f"\\chap{{{tex_escape(part.title)}}}{{{head}}}")
            body.append(f"\\input{{chapters/{name}}}")

    series_list = ""
    if multi:
        rows = []
        for d in data:
            mark = 1 if d["number"] == volume.number else 0
            rows.append(f"\\serieslistitem{{{d['roman']}}}{{{tex_escape(d['title'])}}}"
                        f"{{{tex_escape(d['range'])}}}{{{mark}}}")
        series_list = "%\n  ".join(rows)

    notice = "\\par\\vskip 0.6\\baselineskip\n  ".join(
        tex_escape(p) for p in series.notice)
    colophon_lines = []
    if multi and volume.number < len(series.volumes):
        nxt = next(d for d in data if d["number"] == volume.number + 1)
        colophon_lines.append(
            f"{{\\itshape The story continues in Volume {nxt['roman']}"
            + (f", {tex_escape(nxt['title'])}" if nxt["title"] else "") + ".}")
    elif multi:
        colophon_lines.append("{\\itshape This is the last volume.}")
    colophon_lines.append("Set in EB Garamond, a typeface by Georg Duffner and Octavio Pardo.")
    colophon_lines.append("Typeset with LuaLaTeX and the memoir class.")
    colophon = "\\par\\vskip 0.5\\baselineskip\n  ".join(colophon_lines)

    lines = [
        "% Written by bin/build. Do not edit: the next build writes it again.",
        _macro("serialpt", str(layout["size"])),
        _macro("serialbl", str(layout["leading"])),
        _macro("seriallines", str(layout["lines"])),
        _macro("serialparstyle", layout["paragraphs"]),
        _macro("serialtoccolumns", str(layout["toc_columns"])),
        "\\documentclass{serialbook}",
        _macro("SeriesTitle", tex_escape(series.title)),
        _macro("SeriesAuthor", tex_escape(series.author)),
        _macro("VolumeRoman", this["roman"] if multi else ""),
        _macro("VolumeTitle", tex_escape(this["title"]) if multi else ""),
        _macro("VolumeRange", tex_escape(this["range"]) if multi else ""),
        _macro("SeriesList", series_list),
        _macro("NoticeText", notice),
        _macro("ColophonText", colophon),
        "\\begin{document}",
        "\\frontpages",
        *body,
        "\\backpages",
        "\\end{document}",
        "",
    ]
    (out_dir / "vol.tex").write_text("\n".join(lines), encoding="utf-8")
    return {**this, "words": words, "report": report,
            "layout": layout}


def tex_log_counts(log: str) -> dict[str, int]:
    wide = 0
    for m in re.finditer(r"Overfull \\hbox \(([\d.]+)pt too wide\)", log):
        if float(m.group(1)) > 2.0:
            wide += 1
    return {
        "errors": len(re.findall(r"^!", log, re.MULTILINE)),
        "undefined": len(re.findall(r"Reference .* undefined", log)),
        "missing": len(re.findall(r"Missing character", log)),
        "wide": wide,
        "widows": len(re.findall(r"lua-widow-control.*(?:Widow|Orphan|hyphen).*not removed|"
                                 r"(?:Widow|Orphan)/broken hyphen NOT removed", log,
                                 re.IGNORECASE)),
    }
