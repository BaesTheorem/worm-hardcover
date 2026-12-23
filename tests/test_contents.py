"""The contents list of the class, set from hand-written lists of synthetic
labels. Each case runs LuaLaTeX one time on the front pages only."""
from __future__ import annotations

import itertools
import os
import re
import subprocess

import pytest

from conftest import ROOT, TINYTEX, needs_tex

pytestmark = [needs_tex, pytest.mark.slow]

HEAD = r"""\def\serialpt{11.5}
\def\serialbl{14.5}
\def\seriallines{36}
\def\serialparstyle{indent}
\def\serialtoccolumns{%d}
\documentclass{serialbook}
\def\SeriesTitle{Fixture Serial}
\def\SeriesAuthor{Nobody}
\def\VolumeRoman{I}
\def\VolumeTitle{Kindling}
\def\VolumeRange{Arcs 1 to 3}
\def\SeriesList{\serieslistitem{I}{Kindling}{Arcs 1 to 3}{1}}
\def\NoticeText{A test book.}
\def\ColophonText{}
\begin{document}
\frontpages
\end{document}
"""
TITLES = ["Kindling", "Undertow", "Lattice", "Threshold", "Ballast", "Afterglow"]
LEFT, WIDTH = 72.0, 315.0        # the type area of a right page, in points
MEASURE = 0.62 * WIDTH           # the least measure of a list in one column
LONG = "Interlude (Zebra Quartz Meadow Lantern Bonus)"
VERY_LONG = ("Interlude (Zebra Quartz Meadow Lantern Bonus Harbor Signal Copper "
             "Violet Marble Thistle)")


def chapters(part: int, count: int) -> list[str]:
    return [f"{part}.{n}" for n in range(1, count + 1)]


class Contents:
    """One LuaLaTeX run of the front pages with a given list."""

    def __init__(self, folder, parts: list[list[str]], columns: int = 1,
                 with_parts: bool = True):
        folder.mkdir(parents=True, exist_ok=True)
        self.parts = parts
        lines, page = [], 1
        for number, labels in enumerate(parts, start=1):
            if with_parts:
                lines.append(f"\\tocpart {{Arc {number}}}{{{TITLES[number - 1]}}}{{{page}}}")
                page += 2
            for label in labels:
                lines.append(f"\\tocchap {{{label}}}{{{page}}}")
                page += 7
        (folder / "list.toc").write_text("\n".join(lines) + "\n", encoding="utf-8")
        (folder / "list.tex").write_text(HEAD % columns, encoding="utf-8")
        env = dict(os.environ)
        env["PATH"] = f"{TINYTEX}:{env['PATH']}"
        env["TEXINPUTS"] = f"{ROOT / 'tex'}//:" + env.get("TEXINPUTS", "")
        result = subprocess.run(["lualatex", "-interaction=nonstopmode", "-halt-on-error",
                                 "list.tex"], cwd=folder, env=env, capture_output=True,
                                text=True, check=False)
        assert result.returncode == 0, result.stdout[-1500:]
        self.pdf = folder / "list.pdf"
        self.log = (folder / "list.log").read_text(encoding="utf-8",
                                                   errors="replace").replace("\n", "")
        info = subprocess.run(["pdfinfo", str(self.pdf)], capture_output=True, text=True,
                              check=True).stdout
        self.pages = int(re.search(r"Pages:\s+(\d+)", info).group(1))  # type: ignore[union-attr]

    def plan(self) -> tuple[float, int, int, float]:
        """Measure, units, the unit that starts the second page, space above the head."""
        m = re.search(r"contents in one column, measure\s*([\d.]+)pt,\s*(\d+)\s*units,\s*"
                      r"second page from unit\s*(\d+),\s*space above the head\s*([\d.]+)pt",
                      self.log)
        assert m, "no plan in the log"
        return float(m.group(1)), int(m.group(2)), int(m.group(3)), float(m.group(4))

    def words(self, page: int) -> list[tuple[float, float, float, str]]:
        """The words of a page: left, right, bottom, text."""
        boxes = subprocess.run(["pdftotext", "-bbox", "-f", str(page), "-l", str(page),
                                str(self.pdf), "-"], capture_output=True, text=True,
                               check=True).stdout
        return [(float(m.group(1)), float(m.group(2)), float(m.group(3)), m.group(4))
                for m in re.finditer(r'<word xMin="([\d.]+)" yMin="[\d.]+" xMax="([\d.]+)" '
                                     r'yMax="([\d.]+)">([^<]*)</word>', boxes)]

    def lines(self, page: int) -> list[tuple[float, float, float, list[str]]]:
        """The lines of a page from the top: baseline, left, right, words."""
        rows: dict[float, list[tuple[float, float, str]]] = {}
        for left, right, y, text in self.words(page):
            key = next((k for k in rows if abs(k - y) < 4.0), y)
            rows.setdefault(key, []).append((left, right, text))
        out = []
        for y in sorted(rows):
            words = sorted(rows[y])
            out.append((y, words[0][0], words[-1][1], [w for _, _, w in words]))
        return out

    def entries(self, page: int) -> list[tuple[float, float, float, list[str]]]:
        """The chapter lines of a page: lines that start with a chapter label."""
        starts = {label.split()[0] for labels in self.parts for label in labels}
        return [line for line in self.lines(page) if line[3][0] in starts]


@pytest.fixture(scope="module")
def short(tmp_path_factory):
    return Contents(tmp_path_factory.mktemp("short"), [chapters(n, 6) for n in (1, 2, 3)])


def test_one_column_sets_each_chapter_on_its_own_line(short):
    assert short.pages == 6                      # i to iv, the list on v, vi is blank
    assert short.lines(6) == []
    measure, units, second, sink = short.plan()
    assert measure == pytest.approx(MEASURE, abs=0.1)
    assert (units, second) == (3, 0)
    assert sink == pytest.approx(4 * 14.5, abs=0.01)
    entries = short.entries(5)
    assert [line[3][0] for line in entries] == [c for n in (1, 2, 3) for c in chapters(n, 6)]
    assert all(len(line[3]) == 2 for line in entries)          # a label and its page
    steps = [b[0] - a[0] for a, b in itertools.pairwise(entries)]
    assert min(steps) == pytest.approx(14.5, abs=0.3)          # one line for each chapter
    lefts = {round(line[1], 1) for line in entries}
    rights = {round(line[2], 1) for line in entries}
    assert len(lefts) == 1 and max(rights) - min(rights) < 1.0
    left, right = lefts.pop(), max(rights)
    assert right - left == pytest.approx(MEASURE, abs=1.5)
    assert left - LEFT == pytest.approx(LEFT + WIDTH - right, abs=1.5)   # in the middle


def test_a_list_that_almost_fits_stays_on_one_page(tmp_path):
    """24 chapters in three parts are one line too long for the page with the
    usual space above the head. The head goes up, and the list stays whole."""
    near = Contents(tmp_path, [chapters(1, 7), chapters(2, 9), chapters(3, 8)])
    _, _, second, sink = near.plan()
    assert second == 0
    assert 2 * 14.5 <= sink < 4 * 14.5
    assert near.pages == 6
    assert len(near.entries(5)) == 24 and near.lines(6) == []


def test_a_long_list_breaks_between_two_parts(tmp_path):
    """30 chapters do not fit on one page. The break is where the two pages
    are most equal, and that is before the third part."""
    split = Contents(tmp_path, [chapters(1, 6), chapters(2, 8), chapters(3, 16)])
    _, _, second, sink = split.plan()
    assert second == 3
    assert sink == pytest.approx(4 * 14.5, abs=0.01)
    assert split.pages == 6
    assert [line[3][0] for line in split.entries(5)] == chapters(1, 6) + chapters(2, 8)
    assert [line[3][0] for line in split.entries(6)] == chapters(3, 16)
    assert "Lattice" in split.lines(6)[0][3]                   # the part line is first


def test_a_list_with_no_fit_between_parts_fills_two_pages(tmp_path):
    """54 chapters in five parts: no break between two parts gives two pages
    that fit. The pages then fill in sequence, the head goes up, and the list
    does not take a third page."""
    parts = [chapters(n, count) for n, count in enumerate((7, 10, 13, 13, 11), start=1)]
    flow = Contents(tmp_path, parts)
    _, _, second, sink = flow.plan()
    assert second == 0
    assert sink == pytest.approx(2 * 14.5, abs=0.01)
    assert flow.pages == 6
    first, rest = flow.entries(5), flow.entries(6)
    assert len(first) + len(rest) == 54
    last, following = first[-1][3][0], rest[0][3][0]
    part = last.split(".")[0]
    assert following.split(".")[0] == part                     # the break is in a part
    place = int(last.split(".")[1])
    assert 2 <= place <= len(parts[int(part) - 1]) - 2         # not at its start or end


def test_a_wide_label_makes_the_measure_wider(tmp_path):
    wide = Contents(tmp_path, [chapters(1, 4), [*chapters(2, 4), LONG], chapters(3, 6)])
    measure, *_ = wide.plan()
    assert MEASURE + 5 < measure < WIDTH
    line = next(line for line in wide.lines(5) if "Quartz" in line[3])
    assert line[3][:-1] == LONG.split()                        # the label is on one line
    assert line[2] - line[1] == pytest.approx(measure, abs=1.5)
    entries = wide.entries(5)
    assert len({round(e[1], 1) for e in entries}) == 1


def test_a_label_wider_than_the_page_goes_to_a_second_line(tmp_path):
    wrap = Contents(tmp_path, [chapters(1, 4), [*chapters(2, 4), VERY_LONG], chapters(3, 6)])
    measure, *_ = wrap.plan()
    assert measure == pytest.approx(WIDTH, abs=0.1)
    lines = wrap.lines(5)
    first = next(i for i, line in enumerate(lines) if "Quartz" in line[3])
    second = lines[first + 1]
    assert "Thistle)" in second[3]
    assert second[0] - lines[first][0] == pytest.approx(14.5, abs=0.3)
    indent = second[1] - lines[first][1]
    assert 8.0 < indent < 13.0                                 # 1 em of the small type
    assert second[3][-1].isdigit()                             # the page is on the last line


def test_chapters_without_parts_are_one_list(tmp_path):
    plain = Contents(tmp_path, [[f"Chapter {n}" for n in range(1, 13)]], with_parts=False)
    _, units, second, _ = plain.plan()
    assert (units, second) == (1, 0)
    rows = [line for line in plain.lines(5) if line[3][0] == "Chapter"]
    assert len(rows) == 12


def test_columns_follow_the_widest_label(tmp_path):
    """With three columns, parts with short labels get three columns. The
    part with the long label gets two, and its long entry stays in one
    column."""
    cols = Contents(tmp_path, [chapters(1, 4), [*chapters(2, 4), LONG], chapters(3, 6)],
                    columns=3)
    found = [int(n) for n in re.findall(r"serialbook: contents part in (\d+) columns", cols.log)]
    assert found == [3, 2, 3]
    label = [word for word in cols.words(5) if word[3] in LONG.split()[1:]]
    assert len(label) == 5
    assert max(w[1] for w in label) - min(w[0] for w in label) < 151.0   # one of two columns
    rows = sorted({round(w[2]) for w in label})
    assert len(rows) == 2 and rows[1] - rows[0] == pytest.approx(14.5, abs=1.0)
    # a row of the first part has three chapters side by side
    row = next(line for line in cols.lines(5) if line[3][0] == "1.1")
    assert {"1.1", "1.3"} <= set(row[3])
