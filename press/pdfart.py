"""Write vector art as a one-page PDF, with the standard library only.

The jackets need thousands of small marks at exact positions. This module
writes PDF path operators directly: filled shapes and stroked lines in RGB,
with no transparency and no fonts. LuaLaTeX places the type on top.
"""
from __future__ import annotations

import math
import zlib
from pathlib import Path

RGB = tuple[float, float, float]


def hex_rgb(value: str) -> RGB:
    value = value.lstrip("#")
    return (int(value[0:2], 16) / 255, int(value[2:4], 16) / 255, int(value[4:6], 16) / 255)


def rgb_hex(rgb: RGB) -> str:
    return "".join(f"{round(max(0.0, min(1.0, c)) * 255):02X}" for c in rgb)


def mix(a: RGB, b: RGB, t: float) -> RGB:
    """a at t = 0, b at t = 1."""
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def oklch(lightness: float, chroma: float, hue_degrees: float) -> RGB:
    """OKLCH to sRGB. Steps of equal size in this space look equal to the eye,
    which a ramp of jacket colors needs. Values out of range are clipped."""
    h = math.radians(hue_degrees)
    a, b = chroma * math.cos(h), chroma * math.sin(h)
    l_ = lightness + 0.3963377774 * a + 0.2158037573 * b
    m_ = lightness - 0.1055613458 * a - 0.0638541728 * b
    s_ = lightness - 0.0894841775 * a - 1.2914855480 * b
    l3, m3, s3 = l_ ** 3, m_ ** 3, s_ ** 3
    linear = (
        4.0767416621 * l3 - 3.3077115913 * m3 + 0.2309699292 * s3,
        -1.2684380046 * l3 + 2.6097574011 * m3 - 0.3413193965 * s3,
        -0.0041960863 * l3 - 0.7034186147 * m3 + 1.7076147010 * s3,
    )

    def gamma(x: float) -> float:
        x = max(0.0, min(1.0, x))
        return 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055

    return (gamma(linear[0]), gamma(linear[1]), gamma(linear[2]))


class Canvas:
    """Coordinates are PDF points (1/72 in), origin at the bottom left."""

    def __init__(self, width: float, height: float):
        self.width = width
        self.height = height
        self.ops: list[str] = ["1 J 1 j"]       # round caps and joins
        self._fill: RGB | None = None
        self._stroke: RGB | None = None
        self._line: float | None = None

    def _set_fill(self, rgb: RGB) -> None:
        if rgb != self._fill:
            self.ops.append(f"{rgb[0]:.4f} {rgb[1]:.4f} {rgb[2]:.4f} rg")
            self._fill = rgb

    def _set_stroke(self, rgb: RGB, width: float) -> None:
        if rgb != self._stroke:
            self.ops.append(f"{rgb[0]:.4f} {rgb[1]:.4f} {rgb[2]:.4f} RG")
            self._stroke = rgb
        if width != self._line:
            self.ops.append(f"{width:.3f} w")
            self._line = width

    def rect(self, x: float, y: float, w: float, h: float, fill: RGB) -> None:
        self._set_fill(fill)
        self.ops.append(f"{x:.2f} {y:.2f} {w:.2f} {h:.2f} re f")

    def line(self, x1: float, y1: float, x2: float, y2: float, color: RGB,
             width: float) -> None:
        self._set_stroke(color, width)
        self.ops.append(f"{x1:.2f} {y1:.2f} m {x2:.2f} {y2:.2f} l S")

    def polyline(self, points: list[tuple[float, float]], color: RGB, width: float,
                 close: bool = False) -> None:
        if len(points) < 2:
            return
        self._set_stroke(color, width)
        head = f"{points[0][0]:.2f} {points[0][1]:.2f} m "
        body = " ".join(f"{x:.2f} {y:.2f} l" for x, y in points[1:])
        self.ops.append(head + body + (" s" if close else " S"))

    def polygon(self, points: list[tuple[float, float]], fill: RGB) -> None:
        if len(points) < 3:
            return
        self._set_fill(fill)
        head = f"{points[0][0]:.2f} {points[0][1]:.2f} m "
        body = " ".join(f"{x:.2f} {y:.2f} l" for x, y in points[1:])
        self.ops.append(head + body + " f")

    def _circle_path(self, cx: float, cy: float, r: float) -> str:
        k = 0.5522847498 * r
        return (f"{cx + r:.2f} {cy:.2f} m "
                f"{cx + r:.2f} {cy + k:.2f} {cx + k:.2f} {cy + r:.2f} {cx:.2f} {cy + r:.2f} c "
                f"{cx - k:.2f} {cy + r:.2f} {cx - r:.2f} {cy + k:.2f} {cx - r:.2f} {cy:.2f} c "
                f"{cx - r:.2f} {cy - k:.2f} {cx - k:.2f} {cy - r:.2f} {cx:.2f} {cy - r:.2f} c "
                f"{cx + k:.2f} {cy - r:.2f} {cx + r:.2f} {cy - k:.2f} {cx + r:.2f} {cy:.2f} c")

    def disc(self, cx: float, cy: float, r: float, fill: RGB) -> None:
        self._set_fill(fill)
        self.ops.append(self._circle_path(cx, cy, r) + " f")

    def ring(self, cx: float, cy: float, r: float, color: RGB, width: float) -> None:
        self._set_stroke(color, width)
        self.ops.append(self._circle_path(cx, cy, r) + " s")

    def sector(self, cx: float, cy: float, r: float, start: float, end: float,
               fill: RGB) -> None:
        """A pie sector. Angles are in degrees, counter-clockwise from the
        positive x axis."""
        steps = max(2, int(abs(end - start) / 3))
        points = [(cx, cy)]
        for i in range(steps + 1):
            angle = math.radians(start + (end - start) * i / steps)
            points.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
        self.polygon(points, fill)

    def clip_begin(self, x: float, y: float, w: float, h: float) -> None:
        self.ops.append(f"q {x:.2f} {y:.2f} {w:.2f} {h:.2f} re W n")
        self._fill = self._stroke = self._line = None

    def clip_end(self) -> None:
        self.ops.append("Q")
        self._fill = self._stroke = self._line = None

    def save(self, path: Path) -> None:
        stream = zlib.compress("\n".join(self.ops).encode("ascii"), 9)
        objects = [
            b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {self.width:.2f} "
             f"{self.height:.2f}] /Contents 4 0 R /Resources << >> >>").encode("ascii"),
            b"<< /Length " + str(len(stream)).encode("ascii")
            + b" /Filter /FlateDecode >>\nstream\n" + stream + b"\nendstream",
        ]
        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = []
        for number, body in enumerate(objects, 1):
            offsets.append(len(out))
            out += f"{number} 0 obj\n".encode("ascii") + body + b"\nendobj\n"
        xref = len(out)
        out += f"xref\n0 {len(objects) + 1}\n".encode("ascii")
        out += b"0000000000 65535 f \n"
        for offset in offsets:
            out += f"{offset:010d} 00000 n \n".encode("ascii")
        out += (f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
                f"startxref\n{xref}\n%%EOF\n").encode("ascii")
        Path(path).write_bytes(bytes(out))
