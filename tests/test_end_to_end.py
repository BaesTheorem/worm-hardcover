"""Build the synthetic serial from its EPUB to checked PDFs and jackets."""
from __future__ import annotations

import json
import re
import subprocess

import pytest

from conftest import ROOT, load_tool, needs_tex

pytestmark = [needs_tex, pytest.mark.slow]


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([str(ROOT / "bin" / args[0]), *args[1:]], cwd=ROOT,
                          capture_output=True, text=True, check=False)


@pytest.fixture(scope="module")
def built():
    assert run("make-fixture").returncode == 0
    result = run("build", "fixture")
    assert result.returncode == 0, result.stdout[-2000:]
    return json.loads((ROOT / "build/fixture/volumes.json").read_text())


def test_interiors_pass_their_checks(built):
    volumes = built["volumes"]
    assert set(volumes) == {"1", "2"}
    for volume in volumes.values():
        assert volume["built"] and volume["checks_ok"]
        assert volume["pages"] % 2 == 0 and 24 <= volume["pages"] <= 800
    assert volumes["1"]["title"] == "Kindling"
    assert volumes["2"]["range"] == "Arcs 4\u2013Epilogue"


def test_contents_list_has_one_line_for_each_chapter(built):
    """The built volume has its contents in one column: each chapter label
    starts a line of its own, and the long label stays on one line. The
    cases of the list (two pages, columns) are in test_contents.py."""
    log = (ROOT / "build/fixture/vol-01/vol.log").read_text(encoding="utf-8", errors="replace")
    plans = re.findall(r"contents in one column, measure\s*([\d.]+)pt,\s*(\d+)\s*units",
                       log.replace("\n", ""))
    assert plans and plans[-1][1] == "3", plans
    assert 195.3 < float(plans[-1][0]) < 315.0          # the long label makes it wider
    boxes = subprocess.run(["pdftotext", "-bbox", "-f", "5", "-l", "5",
                            str(ROOT / "build/fixture/fixture-vol-01.pdf"), "-"],
                           capture_output=True, text=True, check=True).stdout
    words = [(float(m.group(1)), float(m.group(2)), m.group(3))
             for m in re.finditer(r'<word xMin="([\d.]+)" yMin="[\d.]+" xMax="[\d.]+" '
                                  r'yMax="([\d.]+)">([^<]*)</word>', boxes)]
    labels = [w for w in words if re.fullmatch(r"\d\.\d", w[2]) or w[2] == "Interlude"]
    assert len(labels) == 15                             # 14 chapters and one interlude
    assert len({round(w[1]) for w in labels}) == 15      # each one on its own line
    assert max(w[0] for w in labels) - min(w[0] for w in labels) < 0.5
    long_label = [w for w in words if w[2].strip("()") in
                  ("Zebra", "Quartz", "Meadow", "Lantern", "Bonus")]
    assert len(long_label) == 5
    assert len({round(w[1]) for w in long_label}) == 1   # one line


def test_text_check_passes(built):
    result = run("check-text", "fixture")
    assert result.returncode == 0, result.stdout


def test_text_check_fails_when_a_page_is_missing(built):
    """The control: the check must see a missing page."""
    result = run("check-text", "fixture", "--volume", "1", "--omit-page", "20")
    assert result.returncode == 1
    assert "FAIL" in result.stdout


def test_build_stops_on_a_source_that_is_not_the_book(built, tmp_path):
    series = (ROOT / "series" / "fixture.toml").read_text(encoding="utf-8")
    wrong = tmp_path / "wrong.toml"
    wrong.write_text(series.replace('"Lattice"', '"Not This"')
                     .replace("source/fixture/fixture.epub",
                              str(ROOT / "source/fixture/fixture.epub")), encoding="utf-8")
    result = run("build", str(wrong), "--tex-only")
    assert result.returncode == 2
    assert "part 3" in result.stdout


@pytest.mark.parametrize("theme", ["murmuration", "monolith", "sector"])
def test_jackets_pass_their_checks(built, theme):
    result = run("build-jacket", "fixture", "--theme", theme, "--offline")
    assert result.returncode == 0, result.stdout
    assert result.stdout.count("ok  ") == 10
    assert "FAIL" not in result.stdout


def test_facet_jackets_pass_their_checks_and_the_shelf_has_three_pictures(built):
    result = run("build-jacket", "fixture", "--mark", "facet", "--offline")
    assert result.returncode == 0, result.stdout
    assert "with the mark 'facet'" in result.stdout
    assert result.stdout.count("ok  ") == 10
    folder = ROOT / "build/fixture/jackets/murmuration-facet"
    assert (folder / "jackets.json").exists()
    result = run("shelf", "fixture", "--mark", "facet")
    assert result.returncode == 0, result.stdout
    for name in ("shelf.png", "fronts.png", "detail.png"):
        assert (folder / name).stat().st_size > 1000, name


def test_ink_check_fails_when_type_leaves_the_live_area(built, tmp_path):
    """The control for the jacket check: make the live areas too small, and
    the same type must fail."""
    from press import jacket
    tool = load_tool("build-jacket")
    geo = jacket.geometry_from_spine(60.0)
    text = jacket.JacketText(series="Fixture Serial", author="Nobody", number=1, roman="I",
                             count=2, title="Kindling", range_text="Arcs 1\u20133", parts=[],
                             volumes=[("I", "Kindling", ""), ("II", "Threshold", "")],
                             notice=["A test book."])
    colors = jacket.palette("monolith", 1, 2)
    tex = jacket.jacket_tex("monolith", geo, text, colors, None)
    good, _ = tool.ink_check(tmp_path, tex, geo)
    assert good
    geo.front_live = (geo.front_live[0], geo.front_live[0] + 40.0)
    bad, message = tool.ink_check(tmp_path, tex, geo)
    assert not bad
    assert "outside" in message
