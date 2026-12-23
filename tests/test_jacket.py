"""Jacket geometry, colors, and the measure of ink against the live areas."""
from __future__ import annotations

import colorsys
import itertools
import math
import random
import re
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


def hsv_hue(rgb) -> float:
    return colorsys.rgb_to_hsv(*[max(0.0, min(1.0, c)) for c in rgb])[0] * 360


def test_no_volume_color_is_yellow():
    """The ramps go around the yellow part of the color circle."""
    for theme in ("murmuration", "sector"):
        for number in range(1, 11):
            colors = jacket.palette(theme, number, 10)
            rgb = colors["accent"] if theme == "murmuration" else colors["ground"]
            assert not 40 <= hsv_hue(rgb) <= 75, (theme, number, round(hsv_hue(rgb)))


def test_no_fragment_color_is_yellow():
    """The fragments of a volume take colors to each side of its own color."""
    for number in range(1, 11):
        colors = jacket.accent_set(number, 10)
        assert jacket.palette("murmuration", number, 10)["accent"] in colors
        for rgb in colors:
            assert not 40 <= hsv_hue(rgb) <= 75, (number, round(hsv_hue(rgb)))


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


# ---------------------------------------------------------------- facet mark
def area(points) -> float:
    """The area of a polygon. It is positive when the corners go
    counter-clockwise, which is how a face that points at the viewer goes."""
    return sum(points[i][0] * points[(i + 1) % len(points)][1]
               - points[(i + 1) % len(points)][0] * points[i][1]
               for i in range(len(points))) / 2


def test_fragment_faces_cover_its_outline():
    """The faces that point at the viewer fill the outline and nothing more:
    no hole shows the ground, and no face hangs out of the outline."""
    rng = random.Random(11)
    for _ in range(3000):
        length = rng.uniform(2.4, 30.0)
        outline, faces = jacket.fragment(rng, length, rng.uniform(-math.pi, math.pi))
        assert len(outline) >= 3 and faces
        assert all(area(corners) > 0 for corners, _, _ in faces)
        covered = sum(area(corners) for corners, _, _ in faces)
        assert covered == pytest.approx(area(outline), rel=1e-6)
        assert all(0.0 <= light <= 1.0 and 0.0 <= glint <= 1.0 for _, light, glint in faces)
        reach = max(math.hypot(x, y) for x, y in outline)
        assert reach <= jacket.REACH * length


def test_fragment_faces_take_different_tones():
    """A fragment is not a flat shape: the light gives its faces different
    tones. One fragment in a great number can have equal faces by chance."""
    rng = random.Random(12)
    flat = 0
    for _ in range(2000):
        _, faces = jacket.fragment(rng, 10.0, 0.0)
        lights = [light for _, light, _ in faces]
        flat += max(lights) - min(lights) < 0.05
    assert flat < 40


def polygons(canvas: Canvas) -> list[list[tuple[float, float]]]:
    """The corners of each filled polygon of a canvas."""
    found = []
    for op in canvas.ops:
        if op.endswith(" f") and " m " in op:
            numbers = [float(v) for v in re.findall(r"-?\d+\.\d+", op)]
            found.append(list(zip(numbers[0::2], numbers[1::2], strict=True)))
    return found


def corners_inside(canvas: Canvas, boxes) -> int:
    count = 0
    for corners in polygons(canvas):
        for x, y in corners:
            count += any(x0 + 0.01 < x < x1 - 0.01 and y0 + 0.01 < y < y1 - 0.01
                         for x0, y0, x1, y1 in boxes)
    return count


def facet_art(number: int, keep_out=None) -> tuple[Canvas, list]:
    geo = jacket.geometry_from_spine(101.0)
    colors = jacket.palette("murmuration", number, 10)
    plan = jacket.spine_plan("murmuration", geo, number, 10, False)
    boxes = jacket.keep_out_boxes(geo, plan, 5)
    art = jacket.art_facets(geo, number, 10, colors, 300.0,
                            boxes if keep_out is None else keep_out)
    return art, boxes


def test_facet_art_leaves_the_type_clear():
    art, boxes = facet_art(4)
    assert len(polygons(art)) > 20000
    assert corners_inside(art, boxes) == 0


def test_facet_art_without_the_boxes_goes_under_the_type():
    """The control for the test above: with no boxes to keep clear, fragments
    are in the places of the type, and the count sees them."""
    art, boxes = facet_art(4, keep_out=[])
    assert corners_inside(art, boxes) > 100


def band_art(mark: str) -> tuple[Canvas, jacket.Geometry, float]:
    """Jacket art with no type boxes, and the shelf position that it has."""
    geo = jacket.geometry_from_spine(101.0)
    colors = jacket.palette("murmuration", 4, 10)
    plan = jacket.spine_plan("murmuration", geo, 4, 10, False)
    return jacket.make_art("murmuration", geo, 4, 10, colors, 300.0, plan, 5, mark), geo, 300.0


def test_band_weight_is_full_near_a_fold_and_zero_far_from_it():
    geo = jacket.geometry_from_spine(101.0)
    s0, s1 = geo.spine
    full, fade = jacket.BAND_PAST_FOLD, jacket.BAND_FADE
    for x in (s0, (s0 + s1) / 2, s1, s0 - full, s1 + full):
        assert jacket.band_weight(x, geo) == 1.0
    for x in (s0 - full - fade, s1 + full + fade, s0 - 200.0, s1 + 200.0):
        assert jacket.band_weight(x, geo) == 0.0
    steps = [jacket.band_weight(s1 + full + fade * i / 20, geo) for i in range(21)]
    assert all(a >= b for a, b in itertools.pairwise(steps))
    assert 0.45 < jacket.band_weight(s1 + full + fade / 2, geo) < 0.55
    # the fade stays out of the live area of a cover, where the type is
    assert s1 + full + fade <= geo.front_live[0]
    assert s0 - full - fade >= geo.back_live[1]


def read_pgm(path) -> tuple[int, int, bytes]:
    data = path.read_bytes()
    fields = data.split(None, 4)
    assert fields[0] == b"P5" and fields[3] == b"255"
    return int(fields[1]), int(fields[2]), fields[4]


@pytest.mark.skipif(not shutil.which("pdftoppm"), reason="needs poppler")
@pytest.mark.parametrize("mark", jacket.MARKS)
def test_printed_band_has_no_cut_edge_at_a_fold(mark, tmp_path):
    """The position of a fold on a printed jacket is not exact. A band that
    stops at the fold shows a cut edge when the jacket sits to one side. The
    test reads the printed tone on the two sides of each fold: the band is as
    bright 0.1 in past the fold as it is on the spine, and it is gone 0.5 in
    past the fold."""
    art, geo, offset = band_art(mark)
    art.save(tmp_path / "art.pdf")
    subprocess.run(["pdftoppm", "-r", "72", "-gray", "-singlefile",
                    str(tmp_path / "art.pdf"), str(tmp_path / "art")], check=True)
    width, height, pixels = read_pgm(tmp_path / "art.pgm")
    ground = min(pixels)

    def tone(x0: float, x1: float) -> float:
        """Mean tone above the ground in the band, for the columns x0 to x1."""
        total = count = 0
        for x in range(round(x0), round(x1)):
            middle, _ = jacket.shelf_wave(offset + (x + 0.5 - geo.spine[0]), geo.height)
            for y in range(round(middle) - 16, round(middle) + 16):
                total += pixels[(height - 1 - y) * width + x] - ground
                count += 1
        return total / count

    s0, s1 = geo.spine
    on_spine = (tone(s0 + 2, s0 + 14) + tone(s1 - 14, s1 - 2)) / 2
    assert on_spine > 8
    for near, far in ((tone(s1 + 1, s1 + 8), tone(s1 + 34, s1 + 46)),
                      (tone(s0 - 8, s0 - 1), tone(s0 - 46, s0 - 34))):
        assert near > 0.7 * on_spine
        assert far < 0.25 * on_spine


@pytest.mark.parametrize("mark", jacket.MARKS)
def test_art_is_the_same_on_each_run(mark):
    """A jacket of a set can be built again alone: its art does not change."""
    geo = jacket.geometry_from_spine(101.0)
    colors = jacket.palette("murmuration", 3, 10)
    plan = jacket.spine_plan("murmuration", geo, 3, 10, False)
    first = jacket.make_art("murmuration", geo, 3, 10, colors, 200.0, plan, 3, mark)
    second = jacket.make_art("murmuration", geo, 3, 10, colors, 200.0, plan, 3, mark)
    assert first.ops == second.ops
    other = jacket.make_art("murmuration", geo, 4, 10, colors, 200.0, plan, 3, mark)
    assert first.ops != other.ops


def test_the_two_marks_draw_different_art():
    geo = jacket.geometry_from_spine(101.0)
    colors = jacket.palette("murmuration", 1, 10)
    plan = jacket.spine_plan("murmuration", geo, 1, 10, False)
    stroke = jacket.make_art("murmuration", geo, 1, 10, colors, 0.0, plan, 5, "stroke")
    facet = jacket.make_art("murmuration", geo, 1, 10, colors, 0.0, plan, 5, "facet")
    assert not polygons(stroke)                 # strokes are lines
    assert polygons(facet)


def test_unknown_mark_is_refused():
    geo = jacket.geometry_from_spine(101.0)
    colors = jacket.palette("murmuration", 1, 10)
    plan = jacket.spine_plan("murmuration", geo, 1, 10, False)
    with pytest.raises(ValueError):
        jacket.make_art("murmuration", geo, 1, 10, colors, 0.0, plan, 5, "dots")


def test_variant_names():
    assert jacket.variant_name("murmuration", "stroke") == "murmuration"
    assert jacket.variant_name("murmuration", "facet") == "murmuration-facet"
    assert jacket.variant_name("monolith", "facet") == "monolith"


def test_flock_focus_is_on_the_front_cover():
    geo = jacket.geometry_from_spine(101.0)
    for number in range(1, len(jacket.FLIGHTS) + 1):
        x, y = jacket.flock_focus(geo.front, geo.height, number)
        assert geo.front_live[0] < x < geo.front_live[1], number
        assert geo.live_y[0] + 100 < y < geo.live_y[1] - 100, number
