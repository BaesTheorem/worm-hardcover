"""Jacket geometry, colors, and the measure of ink against the live areas."""
from __future__ import annotations

import colorsys
import shutil
import subprocess

import pytest

from press import jacket
from press.pdfart import Canvas, hex_rgb, oklch, rgb_hex


def test_geometry_matches_lulu_numbers_for_480_pages():
    # Measured from Lulu's template for 480 pages on 2026-12-23:
    # 21.125 x 9.75 in, spine 1.375 in that starts at 9.875 in.
    geo = jacket.geometry_from_spine(99.0)
    assert (geo.width, geo.height) == (1521.0, 702.0)
    assert geo.spine == (711.0, 810.0)
    assert geo.back_flap == (18.0, 261.0)
    assert geo.front == (810.0, 1260.0)
    assert geo.front_flap == (1260.0, 1503.0)
    assert geo.back_live == (306.0, 675.0)
    assert geo.front_live == (846.0, 1215.0)
    assert geo.live_y == (54.0, 648.0)


def test_spine_estimate_fits_the_measured_templates():
    for pages, points in ((480, 99), (560, 112), (700, 135)):
        assert abs(jacket.estimated_spine_points(pages) - points) <= 1.0


def test_live_boxes_are_inside_the_trim():
    geo = jacket.geometry_from_spine(120.0)
    for x0, y0, x1, y1 in geo.live_boxes():
        assert 18.0 <= x0 < x1 <= geo.width - 18.0
        assert geo.trim_y[0] < y0 < y1 < geo.trim_y[1]


def test_no_volume_color_is_yellow():
    """The ramps go around the yellow part of the color circle."""
    for theme in ("murmuration", "sector"):
        for number in range(1, 11):
            colors = jacket.palette(theme, number, 10)
            rgb = colors["accent"] if theme == "murmuration" else colors["ground"]
            hue = colorsys.rgb_to_hsv(*[max(0.0, min(1.0, c)) for c in rgb])[0] * 360
            assert not 40 <= hue <= 75, (theme, number, round(hue))


def test_color_helpers_round_trip():
    assert rgb_hex(hex_rgb("1D2C7E")) == "1D2C7E"
    gray = oklch(0.5, 0.0, 0.0)
    assert max(gray) - min(gray) < 0.01


def test_long_title_turns_on_the_spine():
    geo = jacket.geometry_from_spine(99.0)
    assert not jacket.spine_turned(geo, "Worm")
    assert jacket.spine_turned(geo, "The Count of Monte Cristo")


def pgm(width: int, height: int, ink: list[tuple[int, int, int, int]]) -> bytes:
    rows = [bytearray(b"\xff" * width) for _ in range(height)]
    for x0, y0, x1, y1 in ink:              # pixel boxes, from the top left
        for y in range(y0, y1):
            rows[y][x0:x1] = b"\x00" * (x1 - x0)
    return f"P5\n{width} {height}\n255\n".encode() + b"".join(bytes(r) for r in rows)


def test_ink_inside_a_live_box_passes():
    width, height, pixels = jacket.read_pgm(pgm(200, 100, [(20, 20, 60, 40)]))
    # scale 1: one pixel for each point. The box is x 10 to 80, y 50 to 90.
    assert jacket.ink_outside(width, height, pixels, [(10, 50, 80, 90)], scale=1.0) == []


def test_ink_outside_the_live_boxes_is_found():
    """The control for the measure: it must fail when ink is outside."""
    width, height, pixels = jacket.read_pgm(pgm(200, 100, [(20, 20, 60, 40), (150, 70, 160, 80)]))
    found = jacket.ink_outside(width, height, pixels, [(10, 50, 80, 90)], scale=1.0)
    assert len(found) == 1
    x0, y0, x1, y1 = found[0]
    assert (x0, x1) == (150.0, 160.0)
    assert (y0, y1) == (20.0, 30.0)


def test_ink_that_crosses_an_edge_is_found():
    width, height, pixels = jacket.read_pgm(pgm(200, 100, [(70, 20, 95, 40)]))
    found = jacket.ink_outside(width, height, pixels, [(10, 50, 80, 90)], scale=1.0)
    assert found and found[0][2] == 95.0


def test_read_pgm_refuses_a_short_file():
    with pytest.raises(ValueError):
        jacket.read_pgm(b"P5\n10 10\n255\n" + b"\x00" * 50)


@pytest.mark.skipif(not shutil.which("pdfinfo"), reason="needs poppler")
def test_canvas_writes_a_pdf_that_poppler_reads(tmp_path):
    canvas = Canvas(300, 200)
    canvas.rect(0, 0, 300, 200, hex_rgb("101113"))
    canvas.line(10, 10, 290, 190, hex_rgb("FFFFFF"), 1.0)
    canvas.sector(150, 100, 40, 90, 0, hex_rgb("FF0000"))
    canvas.ring(150, 100, 40, hex_rgb("FFFFFF"), 0.5)
    path = tmp_path / "art.pdf"
    canvas.save(path)
    info = subprocess.run(["pdfinfo", str(path)], capture_output=True, text=True,
                          check=True).stdout
    assert "Pages:           1" in info
    assert "300 x 200 pts" in info


def test_jacket_tex_has_no_art_in_the_type_only_file():
    geo = jacket.geometry_from_spine(99.0)
    text = jacket.JacketText(series="Fixture Serial", author="Nobody", number=1, roman="I",
                             count=2, title="Kindling", range_text="Arcs 1\u20133",
                             parts=[("Arc 1", "Kindling")],
                             volumes=[("I", "Kindling", "Arcs 1\u20133"),
                                      ("II", "Threshold", "Arcs 4\u2013Epilogue")],
                             notice=["A test book."])
    for theme in jacket.THEMES:
        colors = jacket.palette(theme, 1, 2)
        with_art = jacket.jacket_tex(theme, geo, text, colors, "art.pdf")
        type_only = jacket.jacket_tex(theme, geo, text, colors, None)
        assert "includegraphics" in with_art
        assert "includegraphics" not in type_only
        assert "Kindling" in type_only and "Fixture Serial" in type_only
