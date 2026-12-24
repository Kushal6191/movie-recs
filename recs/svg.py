"""Minimal deterministic SVG charts (no plotting dependency, byte-identical output across platforms)."""

from __future__ import annotations

from xml.sax.saxutils import escape

INK, MUTED, GRID, SURFACE = "#191919", "#666666", "#e6e6e6", "#ffffff"
BLUE, ORANGE, AQUA, VIOLET = "#257de0", "#f47230", "#00b894", "#6a4ce2"
FONT = "font-family=\"Helvetica, Arial, sans-serif\""


def f(x: float) -> str:
    return f"{x:.1f}"


class Canvas:
    def __init__(self, width: int, height: int, title: str, desc: str):
        self.w, self.h = width, height
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="t d">',
            f"<title id=\"t\">{escape(title)}</title><desc id=\"d\">{escape(desc)}</desc>",
            f'<rect width="{width}" height="{height}" fill="{SURFACE}"/>',
        ]

    def text(self, x, y, s, size=12, fill=INK, anchor="start", weight="normal"):
        self.parts.append(f'<text x="{f(x)}" y="{f(y)}" {FONT} font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{escape(str(s))}</text>')

    def line(self, x1, y1, x2, y2, stroke=GRID, width=1, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.parts.append(f'<line x1="{f(x1)}" y1="{f(y1)}" x2="{f(x2)}" y2="{f(y2)}" stroke="{stroke}" stroke-width="{width}"{d}/>')

    def rect(self, x, y, w, h, fill, rx=0):
        self.parts.append(f'<rect x="{f(x)}" y="{f(y)}" width="{f(max(w, 0))}" height="{f(max(h, 0))}" fill="{fill}" rx="{rx}"/>')

    def circle(self, x, y, r, fill, stroke=SURFACE):
        self.parts.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')

    def polyline(self, pts, stroke, width=2, fill="none", opacity=1.0):
        s = " ".join(f"{f(x)},{f(y)}" for x, y in pts)
        tag = "polygon" if fill != "none" else "polyline"
        op = f' fill-opacity="{opacity}"' if fill != "none" else ""
        self.parts.append(f'<{tag} points="{s}" fill="{fill}"{op} stroke="{stroke if fill == "none" else "none"}" stroke-width="{width}" stroke-linejoin="round"/>')

    def done(self) -> str:
        return "\n".join(self.parts + ["</svg>"]) + "\n"


class Axis:
    """Linear map from data to pixels."""

    def __init__(self, lo: float, hi: float, p0: float, p1: float):
        self.lo, self.hi, self.p0, self.p1 = lo, hi, p0, p1

    def __call__(self, v: float) -> float:
        return self.p0 + (v - self.lo) / (self.hi - self.lo) * (self.p1 - self.p0)


def nice_ticks(lo: float, hi: float, n: int = 5) -> list[float]:
    span = hi - lo
    raw = span / n
    mag = 10 ** (len(str(int(raw * 10**6))) - 7) if raw < 1 else 10 ** (len(str(int(raw))) - 1)
    for m in (1, 2, 2.5, 5, 10):
        if m * mag >= raw:
            step = m * mag
            break
    start = int(lo / step) * step
    ticks, v = [], start
    while v <= hi + 1e-12:
        if v >= lo - 1e-12:
            ticks.append(round(v, 10))
        v += step
    return ticks


def legend(c: Canvas, x: float, y: float, items: list[tuple[str, str]], gap: int = 150):
    for i, (label, colour) in enumerate(items):
        c.circle(x + i * gap, y - 4, 5, colour)
        c.text(x + i * gap + 10, y, label, 11, MUTED)
