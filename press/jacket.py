"""Dust jackets: the panel positions from Lulu's template, the art of each
theme, and the LaTeX file that sets the type.

All coordinates are PDF points (1/72 in) from the bottom left corner of the
jacket, as in Lulu's template.
"""
from __future__ import annotations

import math
import random
import re
import subprocess
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from .latex import tex_escape
from .pdfart import RGB, Canvas, hex_rgb, mix, oklch, rgb_hex

TEMPLATE_URL = ("https://api.lulu.com/cover/api/v1/template/?binding_type=LW&mode=full"
                "&interior_height=9&interior_width=6&num_pages={pages}"
                "&pages_per_inch=444&target=print&theme=lulu2")
THEMES = ("murmuration", "monolith", "sector")
MARKS = ("stroke", "facet")          # the two marks of the murmuration theme
WHITE = hex_rgb("F3F3EF")
BLACK = hex_rgb("101113")


@dataclass
class Geometry:
    width: float
    height: float
    back_flap: tuple[float, float]       # x of the left and right edge
    back: tuple[float, float]
    spine: tuple[float, float]
    front: tuple[float, float]
    front_flap: tuple[float, float]
    trim_y: tuple[float, float]
    live_y: tuple[float, float]
    back_flap_live: tuple[float, float]
    back_live: tuple[float, float]
    front_live: tuple[float, float]
    front_flap_live: tuple[float, float]
    estimate: bool = False

    @property
    def spine_width(self) -> float:
        return self.spine[1] - self.spine[0]

    @property
    def spine_live(self) -> tuple[float, float]:
        """Lulu's Book Creation Guide (page 16) asks for 0.125 in between
        spine text and each edge of the spine."""
        return (self.spine[0] + 9.0, self.spine[1] - 9.0)

    def live_boxes(self) -> list[tuple[float, float, float, float]]:
        y0, y1 = self.live_y
        return [(a, y0, b, y1) for a, b in
                (self.back_flap_live, self.back_live, self.spine_live,
                 self.front_live, self.front_flap_live)]


def estimated_spine_points(pages: int) -> float:
    """The spine width that Lulu's templates gave for 480, 560 and 700 pages
    (99, 112 and 135 pt) fits this line. It is for previews only: a jacket for
    print takes the width from the template of its page count."""
    return float(round(pages * 72 / 444 + 21.3))


def geometry_from_spine(spine: float, estimate: bool = True) -> Geometry:
    """Panel positions of the 6 x 9 in linen-wrap jacket for a spine width.
    The numbers are those of Lulu's template (measured 2026-12-23)."""
    bleed, flap, cover, height = 18.0, 243.0, 450.0, 702.0
    x_back = bleed + flap                    # 261
    x_spine = x_back + cover                 # 711
    x_front = x_spine + spine
    x_flap = x_front + cover
    width = x_flap + flap + bleed
    return Geometry(
        width=width, height=height,
        back_flap=(bleed, x_back), back=(x_back, x_spine), spine=(x_spine, x_front),
        front=(x_front, x_flap), front_flap=(x_flap, x_flap + flap),
        trim_y=(18.0, 684.0), live_y=(54.0, 648.0),
        back_flap_live=(54.0, 216.0), back_live=(306.0, 675.0),
        front_live=(x_front + 36.0, x_front + 36.0 + 369.0),
        front_flap_live=(x_flap + 45.0, x_flap + 45.0 + 162.0),
        estimate=estimate)


def read_template(pdf: Path) -> Geometry:
    """Read the panel positions from one of Lulu's template files. The file
    draws its rectangles in units of 0.1 pt."""
    qdf = pdf.with_suffix(".qdf")
    subprocess.run(["qpdf", "--qdf", "--object-streams=disable", str(pdf), str(qdf)],
                   capture_output=True, check=False)
    data = qdf.read_bytes().decode("latin-1")
    qdf.unlink(missing_ok=True)
    rects = [tuple(float(v) / 10 for v in m) for m in
             re.findall(r"(-?[\d.]+) (-?[\d.]+) (-?[\d.]+) (-?[\d.]+) re\b", data)]
    full = max(rects, key=lambda r: r[2] * r[3])
    width, height = full[2], full[3]
    trims = sorted((r for r in rects if abs(r[1] - 18) < 0.6 and abs(r[3] - (height - 36)) < 0.6),
                   key=lambda r: r[0])
    folds = sorted(r[0] for r in rects if r[2] < 2 and abs(r[3] - height) < 0.6)
    lives = sorted((r for r in rects if abs(r[1] - 54) < 0.6 and abs(r[3] - (height - 108)) < 0.6),
                   key=lambda r: r[0])
    if len(trims) != 3 or len(folds) != 2:
        raise ValueError(f"{pdf.name}: the template does not have the known layout "
                         f"({len(trims)} trim boxes, {len(folds)} fold lines)")
    left, spine, right = trims
    flap_lives = [r for r in lives if abs(r[2] - 162) < 1]
    cover_lives = [r for r in lives if abs(r[2] - 369) < 1]
    if len(flap_lives) != 2 or len(cover_lives) != 2:
        raise ValueError(f"{pdf.name}: the live areas are not where they were")
    return Geometry(
        width=width, height=height,
        back_flap=(left[0], folds[0]), back=(folds[0], spine[0]),
        spine=(spine[0], spine[0] + spine[2]),
        front=(right[0], folds[1]), front_flap=(folds[1], right[0] + right[2]),
        trim_y=(18.0, height - 18.0), live_y=(54.0, height - 54.0),
        back_flap_live=(flap_lives[0][0], flap_lives[0][0] + flap_lives[0][2]),
        back_live=(cover_lives[0][0], cover_lives[0][0] + cover_lives[0][2]),
        front_live=(cover_lives[1][0], cover_lives[1][0] + cover_lives[1][2]),
        front_flap_live=(flap_lives[1][0], flap_lives[1][0] + flap_lives[1][2]),
        estimate=False)


def fetch_template(pages: int, folder: Path, timeout: float = 40.0) -> Path | None:
    """Get Lulu's jacket template for a page count. One file for each count is
    kept in the folder. Returns None when Lulu cannot be reached."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"lw-6x9-{pages}-template.pdf"
    if path.exists() and path.stat().st_size > 1000:
        return path
    request = urllib.request.Request(
        TEMPLATE_URL.format(pages=pages),
        headers={"User-Agent": "Mozilla/5.0", "Origin": "https://www.lulu.com"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = response.read()
    except OSError:
        return None
    if not data.startswith(b"%PDF"):
        return None
    part = path.with_suffix(".part")
    part.write_bytes(data)
    part.replace(path)
    return path


# --------------------------------------------------------------------- colors
def volume_hue(theme: str, number: int, count: int) -> float:
    t = (number - 1) / max(1, count - 1)
    if theme == "sector":
        return 28.0 - 248.0 * t          # red-orange, magenta, violet, blue, teal, green
    return 195.0 + 180.0 * t             # cyan, blue, violet, magenta, red-orange


def palette(theme: str, number: int, count: int) -> dict[str, RGB]:
    hue = volume_hue(theme, number, count)
    if theme == "murmuration":
        return {"ground": hex_rgb("0E1014"), "ink": WHITE,
                "accent": oklch(0.80, 0.12, hue), "dim": hex_rgb("9A9DA6")}
    if theme == "monolith":
        ground = hex_rgb("1D2C7E")
        return {"ground": ground, "ink": WHITE, "accent": WHITE,
                "dim": mix(ground, WHITE, 0.70)}
    ground = oklch(0.64, 0.16, hue)
    return {"ground": ground, "ink": BLACK, "accent": WHITE, "dim": mix(ground, BLACK, 0.62)}


# ------------------------------------------------------------------------ art
# One flight path for each volume: the two frequencies and the phase of a
# Lissajous curve, and the half sizes of the figure as parts of the panel.
FLIGHTS = [(1, 1, 1.20, 0.30, 0.20), (1, 2, 0.00, 0.31, 0.19), (2, 1, 0.50, 0.30, 0.21),
           (2, 3, 0.40, 0.30, 0.20), (3, 2, 0.90, 0.31, 0.20), (2, 1, 1.30, 0.30, 0.21),
           (3, 1, 0.70, 0.31, 0.19), (3, 4, 0.30, 0.30, 0.20), (4, 3, 0.60, 0.31, 0.20),
           (4, 3, 1.40, 0.30, 0.21), (5, 2, 0.80, 0.31, 0.20), (4, 5, 0.45, 0.30, 0.20)]


def _flight_point(flight: tuple, cx: float, cy: float, rx: float, ry: float, t: float
                  ) -> tuple[float, float, float, float, float]:
    """A point of a flight path, the direction of flight there, and the width
    of the flock there in points."""
    a, b, phase, _, _ = flight
    x = cx + rx * math.sin(a * t + phase)
    y = cy + ry * math.sin(b * t)
    dx = rx * a * math.cos(a * t + phase)
    dy = ry * b * math.cos(b * t)
    norm = math.hypot(dx, dy) or 1.0
    spread = 5.0 + 20.0 * (0.5 + 0.5 * math.sin(3 * t + phase * 4)) ** 2
    return x, y, dx / norm, dy / norm, spread


def flock_focus(front: tuple[float, float], height: float, number: int
                ) -> tuple[float, float]:
    """The point on the front cover where the flock of a volume is the most
    narrow and thus the most dense: the place for a close look at the marks."""
    flight = FLIGHTS[(number - 1) % len(FLIGHTS)]
    t = (-math.pi / 2 - 4 * flight[2]) / 3
    x, y, _, _, _ = _flight_point(flight, (front[0] + front[1]) / 2, height * 0.50,
                                  (front[1] - front[0]) * flight[3], height * flight[4], t)
    return x, y


def _flock(canvas: Canvas, rng: random.Random, cx: float, cy: float, rx: float, ry: float,
           flight: tuple, count: int, colors: dict[str, RGB], scale: float,
           keep_out: list[tuple[float, float, float, float]]) -> None:
    ground, accent, ink = colors["ground"], colors["accent"], colors["ink"]
    for _ in range(count):
        t = rng.uniform(0, 2 * math.pi)
        x, y, tx, ty, spread = _flight_point(flight, cx, cy, rx, ry, t)
        sigma = scale * spread
        off = rng.gauss(0, sigma)
        along = rng.gauss(0, sigma * 0.5)
        x += -ty * off + tx * along
        y += tx * off + ty * along
        if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in keep_out):
            continue
        angle = math.atan2(ty, tx) + rng.gauss(0, 0.28)
        length = scale * rng.uniform(2.0, 5.2)
        depth = math.exp(-abs(off) / (1.6 * sigma))
        tone = 0.25 + 0.75 * depth * rng.uniform(0.7, 1.0)
        color = mix(ground, accent, tone)
        if depth > 0.75 and rng.random() < 0.07:
            color = mix(accent, ink, 0.8)
        hx, hy = math.cos(angle) * length / 2, math.sin(angle) * length / 2
        canvas.line(x - hx, y - hy, x + hx, y + hy, color, scale * rng.uniform(0.5, 0.9))


def shelf_wave(x_shelf: float, height: float) -> tuple[float, float]:
    """The height and the slope of the band that crosses all the spines of a
    set. One wave is 900 pt long: a set of ten volumes shows approximately
    one and a third waves."""
    k = 2 * math.pi / 900.0
    y = height * (0.36 + 0.10 * math.sin(k * x_shelf + 0.5))
    slope = height * 0.10 * k * math.cos(k * x_shelf + 0.5)
    return y, slope


# The band does not stop at the two folds of the spine. Lulu's Book Creation
# Guide (page 16, read 2026-12-23) gives the position of the spine a variance
# of 0.125 in. A band with a cut edge at the fold shows that edge when the
# printed spine is that far to one side. Thus the band stays full for 0.125 in
# on the cover side of each fold, and then it fades. The fade ends in the
# safety margin of the cover, before the live area.
BAND_PAST_FOLD = 9.0       # pt past a fold where the band is full
BAND_FADE = 18.0           # pt of fade after that


def band_weight(x: float, geo: Geometry) -> float:
    """The share of the marks of the spine band to keep at x: 1 on the spine
    and near it, then a smooth fall to 0 on the cover."""
    away = max(geo.spine[0] - x, x - geo.spine[1])
    if away <= BAND_PAST_FOLD:
        return 1.0
    part = (away - BAND_PAST_FOLD) / BAND_FADE
    if part >= 1.0:
        return 0.0
    return 1.0 - part * part * (3.0 - 2.0 * part)


def band_columns(rng: random.Random, geo: Geometry, density: float) -> list[float]:
    """The x of each mark of the spine band. On the spine the number of marks
    for each point of width is the same as it was when the band stopped at
    the folds (density * width marks on the width plus 8 pt)."""
    reach = BAND_PAST_FOLD + BAND_FADE
    span = geo.spine_width + 2 * reach
    count = int(span * density * geo.spine_width / (geo.spine_width + 8.0))
    columns = []
    for _ in range(count):
        x = rng.uniform(geo.spine[0] - reach, geo.spine[1] + reach)
        if rng.random() < band_weight(x, geo):
            columns.append(x)
    return columns


def art_murmuration(geo: Geometry, number: int, count: int, colors: dict[str, RGB],
                    shelf_offset: float,
                    keep_out: list[tuple[float, float, float, float]]) -> Canvas:
    canvas = Canvas(geo.width, geo.height)
    rng = random.Random(1000 + number)
    ground, accent = colors["ground"], colors["accent"]
    canvas.rect(0, 0, geo.width, geo.height, ground)
    flight = FLIGHTS[(number - 1) % len(FLIGHTS)]
    front_w = geo.front[1] - geo.front[0]
    cx = (geo.front[0] + geo.front[1]) / 2
    cy = geo.height * 0.50
    # a thin drift of marks over the whole jacket
    for _ in range(int(geo.width * 1.1)):
        x, y = rng.uniform(0, geo.width), rng.uniform(0, geo.height)
        if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in keep_out):
            continue
        angle = math.sin(x / 90 + number) + math.cos(y / 70) + rng.gauss(0, 0.3)
        length = rng.uniform(1.6, 3.6)
        hx, hy = math.cos(angle) * length / 2, math.sin(angle) * length / 2
        canvas.line(x - hx, y - hy, x + hx, y + hy,
                    mix(ground, accent, rng.uniform(0.10, 0.28)), 0.55)
    canvas.clip_begin(geo.front[0], 0, geo.width - geo.front[0], geo.height)
    _flock(canvas, rng, cx, cy, front_w * flight[3], geo.height * flight[4], flight,
           7200, colors, 1.0, keep_out)
    canvas.clip_end()
    # a small echo of the figure on the back
    bx = (geo.back[0] + geo.back[1]) / 2
    canvas.clip_begin(0, 0, geo.spine[0], geo.height)
    _flock(canvas, rng, bx, geo.height * 0.70, front_w * flight[3] * 0.42,
           geo.height * flight[4] * 0.42, flight, 1500, colors, 0.62, keep_out)
    canvas.clip_end()
    # the band that runs through all the spines of the set
    for x in band_columns(rng, geo, 11.0):
        base, slope = shelf_wave(shelf_offset + (x - geo.spine[0]), geo.height)
        off = rng.gauss(0, 13)
        y = base + off
        if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in keep_out):
            continue
        angle = math.atan(slope) + rng.gauss(0, 0.3)
        length = rng.uniform(2.0, 4.6)
        tone = 0.3 + 0.7 * math.exp(-abs(off) / 16) * rng.uniform(0.7, 1.0)
        hx, hy = math.cos(angle) * length / 2, math.sin(angle) * length / 2
        canvas.line(x - hx, y - hy, x + hx, y + hy, mix(ground, accent, tone),
                    rng.uniform(0.5, 0.85))
    return canvas


# ---------------------------------------------------------------- facet mark
# The facet mark is a small solid: a long double pyramid on a girdle of four
# points, turned in space and seen from the front. One light at the upper left
# gives each face that points at the viewer its tone, and a face that points
# between the light and the viewer shines.
Vector = tuple[float, float, float]
Point = tuple[float, float]


def _unit(v: Vector) -> Vector:
    norm = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) or 1.0
    return (v[0] / norm, v[1] / norm, v[2] / norm)


LIGHT = _unit((-0.50, 0.62, 0.60))
HALF = _unit((LIGHT[0], LIGHT[1], LIGHT[2] + 1.0))
AMBIENT = 0.36          # the tone of a face that the light does not touch
GAIN = 1.12
REACH = 0.85            # the tip of a fragment is at most this part of its length away
GLINT_POWER = 70


def _hull(points: list[Point]) -> list[Point]:
    """The convex outline of a set of points, counter-clockwise."""
    ordered = sorted(set(points))
    if len(ordered) < 3:
        return ordered

    def chain(sequence: list[Point]) -> list[Point]:
        out: list[Point] = []
        for p in sequence:
            while len(out) >= 2 and ((out[-1][0] - out[-2][0]) * (p[1] - out[-2][1])
                                     - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])) <= 0:
                out.pop()
            out.append(p)
        return out

    lower, upper = chain(ordered), chain(ordered[::-1])
    return lower[:-1] + upper[:-1]


def fragment(rng: random.Random, length: float, yaw: float
             ) -> tuple[list[Point], list[tuple[list[Point], float, float]]]:
    """One fragment with its center at the origin and its long axis at the
    angle `yaw` in the page. Returns the outline, and each face that points at
    the viewer as (corners, light, glint). `light` and `glint` are 0 to 1."""
    split = rng.uniform(0.16, 0.40)              # the girdle is nearer to the blunt end
    wide = length * rng.uniform(0.09, 0.18)
    deep = wide * rng.uniform(0.5, 1.0)
    lean = length * 0.04
    tip: Vector = (length * (1.0 - split), 0.0, 0.0)
    tail: Vector = (-length * split, 0.0, 0.0)
    girdle: list[Vector] = [
        (rng.gauss(0, lean), wide * rng.uniform(0.7, 1.3), 0.0),
        (rng.gauss(0, lean), 0.0, deep * rng.uniform(0.7, 1.3)),
        (rng.gauss(0, lean), -wide * rng.uniform(0.7, 1.3), 0.0),
        (rng.gauss(0, lean), 0.0, -deep * rng.uniform(0.7, 1.3))]
    roll = rng.uniform(0, 2 * math.pi)
    pitch = max(-1.0, min(1.0, rng.gauss(0, 0.42)))
    cr, sr = math.cos(roll), math.sin(roll)
    cp, sp = math.cos(pitch), math.sin(pitch)
    cw, sw = math.cos(yaw), math.sin(yaw)

    def turn(p: Vector) -> Vector:
        x, y, z = p
        y, z = y * cr - z * sr, y * sr + z * cr      # roll, around the long axis
        x, z = x * cp + z * sp, -x * sp + z * cp     # pitch, out of the page
        x, y = x * cw - y * sw, x * sw + y * cw      # yaw, in the page
        return (x, y, z)

    tip, tail = turn(tip), turn(tail)
    girdle = [turn(p) for p in girdle]
    faces = []
    for i in range(4):
        a, b = girdle[i], girdle[(i + 1) % 4]
        for p, q, r in ((tip, a, b), (tail, b, a)):
            u = (q[0] - p[0], q[1] - p[1], q[2] - p[2])
            v = (r[0] - p[0], r[1] - p[1], r[2] - p[2])
            normal = _unit((u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2],
                            u[0] * v[1] - u[1] * v[0]))
            if normal[2] <= 0:
                continue                             # the face points away
            light = max(0.0, normal[0] * LIGHT[0] + normal[1] * LIGHT[1] + normal[2] * LIGHT[2])
            shine = max(0.0, normal[0] * HALF[0] + normal[1] * HALF[1] + normal[2] * HALF[2])
            faces.append(([(p[0], p[1]), (q[0], q[1]), (r[0], r[1])], light,
                          shine ** GLINT_POWER))
    outline = _hull([(p[0], p[1]) for p in (tip, tail, *girdle)])
    return outline, faces


def _draw_fragment(canvas: Canvas, x: float, y: float, outline: list[Point],
                   faces: list[tuple[list[Point], float, float]], tone: float,
                   ground: RGB, accent: RGB, ink: RGB) -> None:
    """Paint one fragment. The outline goes down first in the tone of the
    darkest face, so that no ground shows where two faces meet."""
    if not faces or len(outline) < 3:
        return
    shades = []
    for corners, light, glint in faces:
        level = min(1.0, GAIN * tone * (AMBIENT + (1.0 - AMBIENT) * light ** 0.75))
        color = mix(ground, accent, level)
        if glint > 0.03:
            color = mix(color, ink, min(0.9, 1.3 * glint) * min(1.0, tone))
        shades.append((level, color, corners))
    canvas.polygon([(x + px, y + py) for px, py in outline], min(shades)[1])
    for _, color, corners in shades:
        canvas.polygon([(x + px, y + py) for px, py in corners], color)


def accent_set(number: int, count: int) -> list[RGB]:
    """The color of a volume with small steps of hue to each side. A fragment
    takes one of them: the flock keeps the color of its volume, with the play
    of color that a cut stone has."""
    hue = volume_hue("murmuration", number, count)
    return [oklch(0.80, 0.12, hue + step) for step in (-18, -12, -6, 0, 0, 6, 12, 18)]


def _inside(x: float, y: float, reach: float,
            boxes: list[tuple[float, float, float, float]]) -> bool:
    return any(x0 - reach <= x <= x1 + reach and y0 - reach <= y <= y1 + reach
               for x0, y0, x1, y1 in boxes)


def _facet_flock(canvas: Canvas, rng: random.Random, cx: float, cy: float, rx: float,
                 ry: float, flight: tuple, count: int, colors: dict[str, RGB],
                 accents: list[RGB], scale: float, large_share: float,
                 keep_out: list[tuple[float, float, float, float]]) -> None:
    """A flock of fragments on the flight path of a volume. Most fragments are
    small. A small share is large and sits near the middle of the path: these
    are the near ones, and they are painted last."""
    ground, ink = colors["ground"], colors["ink"]
    marks = []
    for _ in range(count):
        t = rng.uniform(0, 2 * math.pi)
        x, y, tx, ty, spread = _flight_point(flight, cx, cy, rx, ry, t)
        sigma = scale * spread
        large = rng.random() < large_share
        if large:
            length = scale * 8.0 * 3.8 ** (rng.random() ** 1.5)       # 8 to 30 pt
            off = rng.gauss(0, max(sigma * 0.55, 7.0 * scale))
        else:
            length = scale * rng.uniform(2.6, 6.2)
            off = rng.gauss(0, sigma)
        along = rng.gauss(0, sigma * 0.5)
        x += -ty * off + tx * along
        y += tx * off + ty * along
        yaw = math.atan2(ty, tx) + rng.gauss(0, 0.30)
        depth = math.exp(-abs(off) / (1.6 * sigma))
        tone = 0.30 + 0.70 * depth * rng.uniform(0.7, 1.0)
        if large:
            tone = max(tone, rng.uniform(0.78, 1.0))
        accent = rng.choice(accents)
        outline, faces = fragment(rng, length, yaw)
        if _inside(x, y, length * REACH, keep_out):
            continue
        marks.append((length, x, y, outline, faces, tone, accent))
    marks.sort(key=lambda mark: mark[0])
    for _, x, y, outline, faces, tone, accent in marks:
        _draw_fragment(canvas, x, y, outline, faces, tone, ground, accent, ink)


def art_facets(geo: Geometry, number: int, count: int, colors: dict[str, RGB],
               shelf_offset: float,
               keep_out: list[tuple[float, float, float, float]]) -> Canvas:
    """The murmuration with the facet mark: the same flight paths and the same
    band through the spines, made of fragments."""
    canvas = Canvas(geo.width, geo.height)
    rng = random.Random(3000 + number)
    ground, ink = colors["ground"], colors["ink"]
    accents = accent_set(number, count)
    canvas.rect(0, 0, geo.width, geo.height, ground)
    flight = FLIGHTS[(number - 1) % len(FLIGHTS)]
    front_w = geo.front[1] - geo.front[0]
    cx = (geo.front[0] + geo.front[1]) / 2
    cy = geo.height * 0.50
    # a thin drift of small fragments over the whole jacket
    for _ in range(int(geo.width * 1.1)):
        x, y = rng.uniform(0, geo.width), rng.uniform(0, geo.height)
        yaw = math.sin(x / 90 + number) + math.cos(y / 70) + rng.gauss(0, 0.3)
        length = rng.uniform(2.4, 4.6)
        outline, faces = fragment(rng, length, yaw)
        tone = rng.uniform(0.16, 0.40)
        if _inside(x, y, length * REACH, keep_out):
            continue
        _draw_fragment(canvas, x, y, outline, faces, tone, ground, rng.choice(accents), ink)
    canvas.clip_begin(geo.front[0], 0, geo.width - geo.front[0], geo.height)
    _facet_flock(canvas, rng, cx, cy, front_w * flight[3], geo.height * flight[4], flight,
                 7600, colors, accents, 1.0, 0.04, keep_out)
    canvas.clip_end()
    # a small echo of the figure on the back
    bx = (geo.back[0] + geo.back[1]) / 2
    canvas.clip_begin(0, 0, geo.spine[0], geo.height)
    _facet_flock(canvas, rng, bx, geo.height * 0.70, front_w * flight[3] * 0.42,
                 geo.height * flight[4] * 0.42, flight, 1400, colors, accents, 0.62, 0.02,
                 keep_out)
    canvas.clip_end()
    # the band that runs through all the spines of the set
    marks = []
    for x in band_columns(rng, geo, 10.0):
        base, slope = shelf_wave(shelf_offset + (x - geo.spine[0]), geo.height)
        large = rng.random() < 0.03
        off = rng.gauss(0, 7 if large else 13)
        y = base + off
        yaw = math.atan(slope) + rng.gauss(0, 0.3)
        length = rng.uniform(7.0, 13.0) if large else rng.uniform(2.6, 5.6)
        tone = 0.34 + 0.66 * math.exp(-abs(off) / 16) * rng.uniform(0.7, 1.0)
        outline, faces = fragment(rng, length, yaw)
        if _inside(x, y, length * REACH, keep_out):
            continue
        marks.append((length, x, y, outline, faces, tone, rng.choice(accents)))
    marks.sort(key=lambda mark: mark[0])
    for _, x, y, outline, faces, tone, accent in marks:
        _draw_fragment(canvas, x, y, outline, faces, tone, ground, accent, ink)
    return canvas


def art_monolith(geo: Geometry, number: int, count: int, colors: dict[str, RGB]) -> Canvas:
    canvas = Canvas(geo.width, geo.height)
    canvas.rect(0, 0, geo.width, geo.height, colors["ground"])
    return canvas


def _dial(canvas: Canvas, cx: float, cy: float, r: float, number: int, count: int,
          ink: RGB, line: float) -> None:
    """A disc cut in as many sectors as the set has volumes. The sectors up to
    this volume are full. It starts at the top and goes clockwise."""
    step = 360.0 / count
    for i in range(number):
        canvas.sector(cx, cy, r, 90 - i * step, 90 - (i + 1) * step, ink)
    canvas.ring(cx, cy, r, ink, line)
    for i in range(count):
        angle = math.radians(90 - i * step)
        canvas.line(cx, cy, cx + r * math.cos(angle), cy + r * math.sin(angle), ink, line)


def sector_spine_dial(geo: Geometry) -> tuple[float, float, float]:
    cx = (geo.spine[0] + geo.spine[1]) / 2
    r = min(26.0, (geo.spine_width - 22.0) / 2)
    return cx, geo.height * 0.50, max(6.0, r)


def art_sector(geo: Geometry, number: int, count: int, colors: dict[str, RGB]) -> Canvas:
    canvas = Canvas(geo.width, geo.height)
    ground, ink = colors["ground"], colors["ink"]
    canvas.rect(0, 0, geo.width, geo.height, ground)
    front_w = geo.front[1] - geo.front[0]
    _dial(canvas, (geo.front[0] + geo.front[1]) / 2, geo.height * 0.47, front_w * 0.33,
          number, count, ink, 1.4)
    cx, cy, r = sector_spine_dial(geo)
    _dial(canvas, cx, cy, r, number, count, ink, 0.7)
    return canvas


# ----------------------------------------------------------------------- type
FONTS = {
    "garamond": r"""\newfontfamily\garamond{EBGaramond}[Extension=.otf,UprightFont=*-Regular,
  ItalicFont=*-Italic,BoldFont=*-SemiBold,Numbers={Lining,Proportional}]""",
    "heroscn": r"""\newfontfamily\heroscn{texgyreheroscn}[Extension=.otf,UprightFont=*-regular,
  BoldFont=*-bold]""",
    "cormorant": r"""\newfontfamily\cormorant{CormorantGaramond}[Extension=.ttf,
  UprightFont=*-Medium,ItalicFont=*-MediumItalic,BoldFont=*-SemiBold,
  Numbers={Lining,Proportional}]
\newfontfamily\cormorantlight{CormorantGaramond}[Extension=.ttf,UprightFont=*-Light,
  ItalicFont=*-LightItalic,Numbers={Lining,Proportional}]""",
    "montserrat": r"""\newfontfamily\montserrat{Montserrat}[Extension=.otf,UprightFont=*-Regular,
  ItalicFont=*-Italic,BoldFont=*-SemiBold]
\newfontfamily\montserratbold{Montserrat}[Extension=.otf,UprightFont=*-ExtraBold]""",
}
THEME_FONTS = {"murmuration": ("garamond", "heroscn"), "monolith": ("cormorant",),
               "sector": ("montserrat",)}

PREAMBLE = r"""\documentclass{article}
\usepackage[paperwidth=%(width).3fbp,paperheight=%(height).3fbp,margin=0pt]{geometry}
\usepackage{fontspec}
\usepackage{microtype}
\usepackage{graphicx}
\usepackage{tikz}
\pagestyle{empty}
\setlength\parindent{0pt}
\setlength\topskip{0pt}
\frenchspacing
%(fonts)s
\newcommand\caps[2][110]{\textls[#1]{\MakeUppercase{#2}}}
\newcommand\sz[2]{\fontsize{#1}{#2}\selectfont}
%% Print #2 at its own width, or make it smaller when it is wider than #1.
\newsavebox\fitbox
\newcommand\fitwidth[2]{\sbox\fitbox{#2}%%
  \ifdim\wd\fitbox>#1\relax\resizebox{#1}{!}{\usebox\fitbox}\else\usebox\fitbox\fi}
%% The same, with a limit #2 on the full height too.
\newcommand\fitboth[3]{\sbox\fitbox{#3}%%
  \ifdim\wd\fitbox>#1\relax\sbox\fitbox{\resizebox{#1}{!}{\usebox\fitbox}}\fi
  \ifdim\dimexpr\ht\fitbox+\dp\fitbox\relax>#2\relax
    \sbox\fitbox{\resizebox*{!}{#2}{\usebox\fitbox}}\fi
  \usebox\fitbox}
%(colors)s
\begin{document}%%
\noindent\begin{tikzpicture}[x=1bp,y=1bp,inner sep=0pt,outer sep=0pt]
\useasboundingbox (0,0) rectangle (%(width).3f,%(height).3f);
%(art)s
%(body)s
%(guides)s
\end{tikzpicture}%%
\end{document}
"""


def _node(x: float, y: float, tex: str, anchor: str = "base", color: str = "ink",
          rotate: float = 0) -> str:
    options = f"anchor={anchor},text={color}"
    if rotate:
        options += f",rotate={rotate}"
    return f"\\node[{options}] at ({x:.2f},{y:.2f}) {{{tex}}};"


def _block(x: float, y: float, width: float, tex: str, color: str = "ink") -> str:
    return (f"\\node[anchor=north west,text={color},text width={width:.2f}bp,"
            f"align=left] at ({x:.2f},{y:.2f}) {{{tex}}};")


@dataclass
class JacketText:
    series: str
    author: str
    number: int
    roman: str
    count: int
    title: str            # of this volume; can be empty
    range_text: str       # "Arcs 1–5"
    parts: list[tuple[str, str]]          # (label, title) of each part here
    volumes: list[tuple[str, str, str]]   # (roman, title, range) of all volumes
    notice: list[str]


def spine_turned(geo: Geometry, title: str) -> bool:
    """A long title cannot sit across the spine: it reads from the top down.
    The width is a rough count, 13.5 pt for each character at spine size. The
    title can become 40% smaller before it turns."""
    live = geo.spine_live[1] - geo.spine_live[0]
    return len(title) * 13.5 * 0.6 > live


def spine_plan(theme: str, geo: Geometry, number: int, count: int,
               turned: bool) -> dict:
    """Where the spine items sit. The art leaves these places empty."""
    top, bottom = geo.live_y[1], geo.live_y[0]
    plan: dict = {"turned": turned, "title_y": top - 30, "author_y": bottom + 6}
    if theme == "monolith":
        # The numeral goes down one step with each volume: on the shelf the
        # numerals of the set make a diagonal.
        high, low = top - 124, bottom + 92
        numeral = high - (high - low) * (number - 1) / max(1, count - 1)
        block = (numeral - 8, numeral + 36) if turned else (numeral - 30, numeral + 36)
    elif theme == "sector":
        _, cy, r = sector_spine_dial(geo)
        numeral = cy - r - 34
        block = (numeral - 8 if turned else numeral - 26, cy + r + 8)
    else:
        numeral = top - 26 if turned else top - 92
        block = (numeral - 8, numeral + 28) if turned else (numeral - 30, numeral + 28)
    plan["numeral_y"] = numeral
    plan["block"] = block
    if turned:
        above = (block[1] + 8, top - 2)
        below = (bottom + 24, block[0] - 8)
        low_y, high_y = max((above, below), key=lambda span: span[1] - span[0])
        plan["turn_top"] = high_y
        plan["turn_length"] = high_y - low_y
    return plan


def keep_out_boxes(geo: Geometry, plan: dict, parts: int
                   ) -> list[tuple[float, float, float, float]]:
    """Boxes where the art of the murmuration theme draws no marks."""
    s0, s1 = geo.spine
    f0, f1 = geo.front_live
    top, bottom = geo.live_y[1], geo.live_y[0]
    boxes = [
        (s0, plan["block"][0] - 4, s1, plan["block"][1] + 4),     # numeral and name
        (s0, bottom - 4, s1, bottom + 22),                        # spine author
        (f0 - 6, top - 104, f1 + 6, top + 8),                     # front title block
        (f0 - 6, bottom - 6, f1 + 6, bottom + 100),               # front volume block
    ]
    if not plan["turned"]:
        boxes.append((s0, plan["title_y"] - 8, s1, top + 6))      # spine title
    if parts:
        boxes.append((geo.back_live[0] + 50, bottom + 86, geo.back_live[1] + 6,
                      bottom + 126 + 19 * parts))                 # list of parts
    return boxes


def _flap_text(text: JacketText, font: str, head_font: str) -> tuple[str, str]:
    """The front flap (the volumes of the set) and the back flap (the notice)."""
    rows = []
    for roman, title, range_text in text.volumes:
        mark = roman == text.roman
        name = tex_escape(title) if title else f"Volume {roman}"
        first = f"\\makebox[2.5em][l]{{{roman}}}" + (f"{{\\itshape {name}}}" if mark else name)
        row = ("{\\color{accent}" if mark else "{") + first + "}"
        if range_text:
            row += (f"\\par\\nobreak\\vskip -1bp\\hskip 2.5em{{{head_font}\\sz{{6.5}}{{8}}"
                    f"\\color{{dim}}\\caps[120]{{{tex_escape(range_text)}}}}}")
        rows.append(row)
    front = (f"{head_font}\\sz{{7}}{{12}}\\caps[150]{{The volumes}}\\par\\vskip 13bp "
             f"{font}\\sz{{10.5}}{{14}}" + "\\par\\vskip 6.5bp ".join(rows) + "\\par")
    paragraphs = "\\par\\vskip 7bp ".join(tex_escape(p) for p in text.notice)
    back = (f"{head_font}\\sz{{7}}{{12}}\\caps[150]{{This copy}}\\par\\vskip 13bp "
            f"{font}\\sz{{9.5}}{{13.6}}\\raggedright {paragraphs}\\par")
    return front, back


def jacket_tex(theme: str, geo: Geometry, text: JacketText, colors: dict[str, RGB],
               art_name: str | None, guides: bool = False, plan: dict | None = None) -> str:
    """The LaTeX file of one jacket. With art_name None the file has the type
    only, in black on white: bin/build-jacket measures the ink in it."""
    front_c = (geo.front[0] + geo.front[1]) / 2
    spine_c = (geo.spine[0] + geo.spine[1]) / 2
    f0, f1 = geo.front_live
    b0, b1 = geo.back_live
    # Type that sits on the center of the front cover stays inside the live
    # area, which is not centered on the cover.
    front_w = 2 * min(front_c - f0, f1 - front_c)
    left_w = f1 - f0
    top, bottom = geo.live_y[1], geo.live_y[0]
    spine_w = geo.spine_live[1] - geo.spine_live[0]
    if plan is None:
        plan = spine_plan(theme, geo, text.number, text.count,
                          spine_turned(geo, text.series))
    series = tex_escape(text.series)
    author = tex_escape(text.author)
    title = tex_escape(text.title)
    rng = tex_escape(text.range_text)
    body: list[str] = []

    def fit(width: float, tex: str) -> str:
        return f"\\fitwidth{{{width:.2f}bp}}{{{tex}}}"

    if theme == "murmuration":
        head = "\\heroscn\\bfseries"
        big = f"{head}\\sz{{76}}{{76}}\\caps[90]{{{series}}}"
        body.append(_node(front_c, top - 62, fit(front_w, big)))
        body.append(_node(front_c, top - 92, f"{head}\\sz{{11}}{{11}}\\caps[260]{{{author}}}",
                          color="dim"))
        body.append(_node(front_c, bottom + 66,
                          f"{head}\\sz{{30}}{{30}}\\caps[60]{{{text.roman}}}", color="accent"))
        if title:
            name = f"\\garamond\\itshape\\sz{{21}}{{21}}{title}"
            body.append(_node(front_c, bottom + 34, fit(front_w, name)))
        if rng:
            body.append(_node(front_c, bottom + 10, f"{head}\\sz{{8}}{{8}}\\caps[240]{{{rng}}}",
                              color="dim"))
        flap_font, flap_head = "\\garamond", "\\heroscn\\bfseries"
        spine_title = f"{head}\\sz{{24}}{{24}}\\caps[70]{{{series}}}"
        spine_numeral = f"{head}\\sz{{30}}{{30}}\\caps[40]{{{text.roman}}}"
        spine_name = f"\\garamond\\itshape\\sz{{11.5}}{{12}}{title}"
        spine_author = f"{head}\\sz{{7.5}}{{8}}\\caps[200]{{{author}}}"
        turn_title = f"{head}\\sz{{15}}{{17}}\\caps[90]{{{series}}}"
        turn_name = f"\\garamond\\itshape\\sz{{13}}{{17}}{title}"
        list_head, list_font = f"{head}\\sz{{7}}{{12}}", "\\garamond"
        numeral_color, name_color, author_color = "accent", "ink", "dim"
    elif theme == "monolith":
        head = "\\cormorant"
        body.append(_node(f0, top - 30, fit(left_w, f"{head}\\sz{{34}}{{38}}{author}"),
                          anchor="base west"))
        body.append(_node(f0, top - 70, fit(left_w, f"{head}\\sz{{34}}{{38}}{series}"),
                          anchor="base west"))
        body.append(_node(f0, top - 150, f"{head}\\sz{{34}}{{38}}{text.roman}",
                          anchor="base west", color="dim"))
        if title:
            name = f"{head}\\itshape\\sz{{34}}{{38}}{title}"
            body.append(_node(f0, top - 190, fit(left_w, name), anchor="base west"))
        if rng:
            body.append(_node(f0, bottom + 6, f"{head}\\sz{{11}}{{12}}\\caps[150]{{{rng}}}",
                              anchor="base west", color="dim"))
        flap_font, flap_head = "\\cormorant", "\\cormorant"
        spine_title = f"{head}\\sz{{15}}{{15}}\\caps[150]{{{series}}}"
        spine_numeral = f"\\cormorantlight\\sz{{46}}{{46}}{text.roman}"
        spine_name = f"{head}\\itshape\\sz{{12.5}}{{13}}{title}"
        spine_author = f"{head}\\sz{{8.5}}{{9}}\\caps[170]{{{author}}}"
        turn_title = f"{head}\\sz{{14}}{{17}}\\caps[150]{{{series}}}"
        turn_name = f"{head}\\itshape\\sz{{14}}{{17}}{title}"
        list_head, list_font = f"{head}\\sz{{8}}{{12}}", "\\cormorant"
        numeral_color, name_color, author_color = "ink", "ink", "dim"
    else:
        head = "\\montserratbold"
        big = f"{head}\\sz{{58}}{{58}}\\caps[40]{{{series}}}"
        body.append(_node(f0, top - 44, fit(left_w, big), anchor="base west"))
        body.append(_node(f0, top - 70,
                          f"\\montserrat\\bfseries\\sz{{13}}{{13}}\\caps[120]{{{author}}}",
                          anchor="base west", color="accent"))
        body.append(_node(f0, bottom + 34, f"{head}\\sz{{26}}{{26}}{text.number:02d}",
                          anchor="base west"))
        if title:
            body.append(_node(f0 + 52, bottom + 34,
                              fit(left_w - 52, f"\\montserrat\\bfseries\\sz{{17}}{{17}}{title}"),
                              anchor="base west", color="accent"))
        if rng:
            body.append(_node(f0, bottom + 8, f"\\montserrat\\sz{{8.5}}{{9}}\\caps[160]{{{rng}}}",
                              anchor="base west"))
        flap_font, flap_head = "\\montserrat", "\\montserrat\\bfseries"
        spine_title = f"{head}\\sz{{15}}{{15}}\\caps[60]{{{series}}}"
        spine_numeral = f"{head}\\sz{{24}}{{24}}{text.number:02d}"
        spine_name = f"\\montserrat\\bfseries\\sz{{7.5}}{{8}}\\caps[80]{{{title}}}"
        spine_author = f"\\montserrat\\bfseries\\sz{{6.5}}{{7}}\\caps[140]{{{author}}}"
        turn_title = f"{head}\\sz{{12}}{{16}}\\caps[60]{{{series}}}"
        turn_name = f"\\montserrat\\bfseries\\sz{{9}}{{16}}\\caps[80]{{{title}}}"
        list_head, list_font = "\\montserrat\\bfseries\\sz{6.5}{12}", "\\montserrat"
        numeral_color, name_color, author_color = "ink", "accent", "ink"

    # ---- spine. A spine with less than 8 pt between the safety margins
    # gets no type.
    if spine_w < 8:
        pass
    elif plan["turned"]:
        body.append(_node(spine_c, plan["numeral_y"], fit(spine_w, spine_numeral),
                          color=numeral_color))
        if spine_w >= 40:
            body.append(_node(spine_c, plan["author_y"], fit(spine_w, spine_author),
                              color=author_color))
        # The title reads from the top down. A spine with room has two lines:
        # the title of the series and, to its left on the shelf, the title of
        # the volume. A thin spine has them on one line.
        if title and spine_w >= 30:
            lines = f"{turn_title}\\\\{turn_name}"
            turn = f"\\begin{{tabular}}{{@{{}}l@{{}}}}{lines}\\end{{tabular}}"
        else:
            turn = turn_title + (f"\\hskip 0.9em {turn_name}" if title else "")
        body.append(_node(spine_c, plan["turn_top"],
                          f"\\fitboth{{{plan['turn_length']:.2f}bp}}{{{spine_w:.2f}bp}}{{{turn}}}",
                          anchor="west", rotate=-90))
    else:
        body.append(_node(spine_c, plan["numeral_y"], fit(spine_w, spine_numeral),
                          color=numeral_color))
        body.append(_node(spine_c, plan["author_y"], fit(spine_w, spine_author),
                          color=author_color))
        body.append(_node(spine_c, plan["title_y"], fit(spine_w, spine_title)))
        if title:
            body.append(_node(spine_c, plan["numeral_y"] - 22, fit(spine_w, spine_name),
                              color=name_color))

    # ---- back cover: the parts of this volume, above the place of a barcode
    if text.parts:
        rows = []
        for label, name in text.parts:
            left = f"{{{list_head}\\caps[160]{{{tex_escape(label)}}}}}" if label else ""
            rows.append(f"\\makebox[5.6em][l]{{{left}}}{{{list_font}\\sz{{12.5}}{{19}}"
                        f"{tex_escape(name)}}}")
        body.append(_block(b0 + 56, bottom + 104 + 19 * len(rows), b1 - b0 - 56,
                           "\\sz{12.5}{19}" + "\\par ".join(rows) + "\\par"))
    # ---- flaps
    flap_front, flap_back = _flap_text(text, flap_font, flap_head)
    body.append(_block(geo.front_flap_live[0], top - 6,
                       geo.front_flap_live[1] - geo.front_flap_live[0], flap_front))
    body.append(_block(geo.back_flap_live[0], top - 6,
                       geo.back_flap_live[1] - geo.back_flap_live[0], flap_back))

    if art_name is None:
        color_lines = "\n".join(f"\\definecolor{{{name}}}{{HTML}}{{000000}}" for name in colors)
        art = ""
    else:
        color_lines = "\n".join(f"\\definecolor{{{name}}}{{HTML}}{{{rgb_hex(value)}}}"
                                for name, value in colors.items())
        art = (f"\\node[anchor=south west] at (0,0) {{\\includegraphics[width={geo.width:.3f}bp,"
               f"height={geo.height:.3f}bp]{{{art_name}}}}};")
    guide_lines = ""
    if guides:
        marks = ["\\begin{scope}[magenta,line width=0.4bp]"]
        for x in (geo.back_flap[0], geo.back[0], geo.spine[0], geo.spine[1], geo.front[1],
                  geo.front_flap[1]):
            marks.append(f"\\draw ({x:.2f},0) -- ({x:.2f},{geo.height:.2f});")
        marks.append(f"\\draw (0,{geo.trim_y[0]:.2f}) -- ({geo.width:.2f},{geo.trim_y[0]:.2f});")
        marks.append(f"\\draw (0,{geo.trim_y[1]:.2f}) -- ({geo.width:.2f},{geo.trim_y[1]:.2f});")
        for x0, y0, x1, y1 in geo.live_boxes():
            marks.append(f"\\draw[cyan,dashed] ({x0:.2f},{y0:.2f}) rectangle ({x1:.2f},{y1:.2f});")
        marks.append("\\end{scope}")
        guide_lines = "\n".join(marks)
    fonts = "\n".join(FONTS[name] for name in THEME_FONTS[theme])
    return PREAMBLE % {"width": geo.width, "height": geo.height, "colors": color_lines,
                       "fonts": fonts, "art": art, "body": "\n".join(body),
                       "guides": guide_lines}


def variant_name(theme: str, mark: str) -> str:
    """The name of the folder for the jackets of a theme and a mark."""
    return f"{theme}-{mark}" if theme == "murmuration" and mark != "stroke" else theme


def make_art(theme: str, geo: Geometry, number: int, count: int, colors: dict[str, RGB],
             shelf_offset: float, plan: dict, parts: int, mark: str = "stroke") -> Canvas:
    if mark not in MARKS:
        raise ValueError(f"unknown mark: {mark}")
    if theme == "murmuration":
        draw = art_facets if mark == "facet" else art_murmuration
        return draw(geo, number, count, colors, shelf_offset, keep_out_boxes(geo, plan, parts))
    if theme == "monolith":
        return art_monolith(geo, number, count, colors)
    if theme == "sector":
        return art_sector(geo, number, count, colors)
    raise ValueError(f"unknown theme: {theme}")


# ---------------------------------------------------------------- ink measure
def read_pgm(data: bytes) -> tuple[int, int, bytes]:
    """A binary PGM (P5) with 8 bits for each pixel, as pdftoppm -gray writes."""
    m = re.match(rb"P5\s+(?:#[^\n]*\n\s*)*(\d+)\s+(\d+)\s+(\d+)\s", data)
    if not m or int(m.group(3)) != 255:
        raise ValueError("not an 8-bit binary PGM")
    width, height = int(m.group(1)), int(m.group(2))
    pixels = data[m.end():m.end() + width * height]
    if len(pixels) != width * height:
        raise ValueError("the PGM is cut short")
    return width, height, pixels


def ink_outside(width: int, height: int, pixels: bytes,
                boxes: list[tuple[float, float, float, float]], scale: float,
                slack: float = 0.75, dark: int = 150) -> list[tuple[float, float, float, float]]:
    """Find ink that is not inside one of the boxes.

    The picture is the type of a jacket in black on white. `boxes` are the
    live areas in points from the bottom left; `scale` is pixels for each
    point. Returns the bounding box in points (left, bottom, right, top) of
    the ink outside, as a list with one item, or an empty list."""
    spans = []           # for each box: pixel columns and rows that are permitted
    for x0, y0, x1, y1 in boxes:
        spans.append((math.floor((x0 - slack) * scale), math.ceil((x1 + slack) * scale),
                      math.floor(height - (y1 + slack) * scale),
                      math.ceil(height - (y0 - slack) * scale)))
    table = bytes(1 if v < dark else 0 for v in range(256))
    left = top = None
    right = bottom = -1
    empty = bytes(width)
    for row in range(height):
        line = pixels[row * width:(row + 1) * width].translate(table)
        if line == empty:
            continue
        line = bytearray(line)
        for c0, c1, r0, r1 in spans:
            if r0 <= row < r1:
                a, b = max(0, c0), min(width, c1)
                line[a:b] = bytes(b - a)
        if any(line):
            first = line.index(1)
            last = len(line) - 1 - line[::-1].index(1)
            left = first if left is None else min(left, first)
            right = max(right, last)
            top = row if top is None else top
            bottom = row
    if left is None or top is None:
        return []
    return [(left / scale, (height - 1 - bottom) / scale, (right + 1) / scale,
             (height - top) / scale)]
