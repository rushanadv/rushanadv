#!/usr/bin/env python3
"""Builds the profile README art. Run by hand, only when something changes.

    pip install pillow numpy fonttools brotli
    python art/build.py

Every panel is drawn in its finished state, with motion added on top. Each one
also has a still copy, which the README shows to people who ask for less motion.
"""
import base64, io
from html import escape
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

SRC = Path(__file__).parent / "src"
OUT = Path(__file__).parent.parent / "assets"
W = 1200


class Face:
    def __init__(self, wght, wdth):
        self.f = instantiateVariableFont(TTFont(SRC / "archivo.woff2"), {"wght": wght, "wdth": wdth})
        self.gs, self.cmap = self.f.getGlyphSet(), self.f.getBestCmap()
        self.upm = self.f["head"].unitsPerEm

    def width(self, s, size, track=0):
        return sum(self.gs[self.cmap[ord(c)]].width * size / self.upm + track for c in s) - track

    def path(self, s, x, y, size, track=0):
        k = size / self.upm
        pen = SVGPathPen(self.gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        for c in s:
            g = self.gs[self.cmap[ord(c)]]
            g.draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
            x += g.width * k + track
        return pen.getCommands()


NAME, BOLD, TEXT = Face(850, 74), Face(680, 96), Face(480, 100)


def uri(im, q=86):
    b = io.BytesIO()
    im.save(b, "WEBP", quality=q, method=6)
    return "data:image/webp;base64," + base64.b64encode(b.getvalue()).decode()


class Panel:
    """An SVG with a looping timeline measured in seconds."""

    def __init__(self, h, ground, label, loop):
        self.h, self.ground, self.label, self.loop = h, ground, label, loop
        self.body, self.defs, self.css, self.n = [], [], [], 0

    def add(self, s):
        self.body.append(s)

    def _key(self, prop, a, b, t0, t1, ease):
        self.n += 1
        p = lambda t: f"{100 * t / self.loop:.2f}%"
        self.css.append(f"@keyframes k{self.n}{{0%,{p(t0)}{{{prop}:{a}}}{p(t1)},100%{{{prop}:{b}}}}}"
                        f".a{self.n}{{animation:k{self.n} {self.loop}s {ease} infinite}}")
        return f"a{self.n}"

    def fade(self, s, t, d=.45):
        self.add(f'<g class="{self._key("opacity", 0, 1, t, t + d, "ease-out")}">{s}</g>')

    def wipe(self, s, x, y, w, h, t, d, steps=0):
        """Uncover from left to right, as if typed or drawn."""
        c = self._key("transform", "scaleX(0)", "scaleX(1)", t, t + d, f"steps({steps})" if steps else "ease-in-out")
        self.defs.append(f'<clipPath id="c{self.n}"><rect class="{c}" x="{x}" y="{y}" width="{w}" height="{h}" '
                         f'style="transform-origin:{x}px 0"/></clipPath>')
        self.add(f'<g clip-path="url(#c{self.n})">{s}</g>')

    def svg(self, moving=True):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {self.h}" role="img" aria-label="{escape(self.label)}">'
                f'<defs><clipPath id="frame"><rect width="{W}" height="{self.h}" rx="18"/></clipPath>{"".join(self.defs)}</defs>'
                '<style>.m{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace;white-space:pre}'
                f'{"".join(self.css) if moving else ""}</style>'
                f'<g clip-path="url(#frame)"><rect width="{W}" height="{self.h}" fill="{self.ground}"/>{"".join(self.body)}</g></svg>')


def ink(face, s, x, y, size, fill, track=0):
    return f'<path fill="{fill}" d="{face.path(s, x, y, size, track)}"/>'


def mono(s, x, y, size, fill, weight=400):
    return (f'<text class="m" x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'textLength="{len(s) * size * .602:.0f}">{escape(s)}</text>')


def header():
    H, ps = 560, 560
    p = Panel(H, "#0b0a0d", "Rushan Advani. Student dev, aspiring developer.", 1)
    photo = Image.open(SRC / "me.webp").convert("RGB").resize((ps, ps), Image.LANCZOS)
    a = Image.open(SRC / "me-depth.webp").convert("L").resize((ps, ps), Image.LANCZOS)
    a = a.point(lambda v: 255 if v > 26 else 0).filter(ImageFilter.GaussianBlur(1.6))
    # The shoulders run off the photo, so let them fall into the dark.
    a = np.array(a) / 255
    ramp = np.ones(ps)
    ramp[:150] = np.linspace(0, 1, 150) ** 1.4
    ramp[-150:] = ramp[:150][::-1]
    a = a * ramp[None, :]
    photo.putalpha(Image.fromarray((a * 255).astype("uint8")))
    p.add(f'<image x="{(W - ps) // 2}" y="6" width="{ps}" height="{ps}" href="{uri(photo, 88)}"/>')
    white, edge, size = "#f3efe9", 44, 100
    gap = 118                                   # room for the neck between the two words
    track = -.012
    natural = NAME.width("RUSHAN", 1, track) + NAME.width("ADVANI", 1, track)
    size = (W - 2 * edge - gap) / natural
    x2 = W - edge - NAME.width("ADVANI", size, track * size)
    p.css.append("@keyframes up{from{transform:translateY(105%)}}"
                 ".u{transform-box:fill-box;animation:up 1.1s cubic-bezier(.16,1,.3,1) both}")
    base = 512
    p.defs.append(f'<clipPath id="line"><rect y="{base - size * .8:.0f}" width="{W}" height="{size * .86:.0f}"/></clipPath>')
    p.add('<g clip-path="url(#line)">')
    for word, x, d in (("RUSHAN", edge, .1), ("ADVANI", x2, .22)):
        p.add(f'<path class="u" style="animation-delay:{d}s" fill="{white}" d="{NAME.path(word, x, base, size, track * size)}"/>')
    p.add("</g>")
    p.add(ink(BOLD, "Student dev,", edge, 74, 34, white) + ink(BOLD, "aspiring developer.", edge, 114, 34, white))
    for i, s in enumerate(("Working on", "NyayLink.")):
        p.add(ink(BOLD, s, W - edge - BOLD.width(s, 34), 74 + 40 * i, 34, white))
    return p


def nyaylink():
    """The worked example from the NyayLink home page."""
    p = Panel(650, "#140b06", "NyayLink example. You write: My landlord has not returned my security deposit, three months "
              "after I moved out. NyayLink explains the kind of matter, what to keep ready and what usually comes next.", 13)
    court = Image.open(SRC / "court.webp")
    p.defs.append('<linearGradient id="g" x2="0" y2="1"><stop offset=".35" stop-color="#140b06" stop-opacity="0"/>'
                  '<stop offset="1" stop-color="#140b06"/></linearGradient>')
    p.add(f'<image width="{W}" height="220" href="{uri(court, 84)}"/><rect width="{W}" height="221" fill="url(#g)"/>')
    x, cream, gold = 56, "#fff3df", "#e9b765"
    for i, (s, t, d) in enumerate((("My landlord has not returned my security", .2, 1.1),
                                   ("deposit, three months after I moved out.", 1.3, 1.1))):
        y = 288 + i * 60
        p.wipe(ink(BOLD, s, x, y, 50, cream, -.5), x, y - 46, BOLD.width(s, 50, -.5) + 4, 62, t, d, len(s))
    rows = (("Kind of matter", "Renting and tenancy"),
            ("Keep ready", "Rent agreement, deposit receipt, messages"),
            ("What comes next", "A written notice asking for the deposit back"))
    for i, (k, v) in enumerate(rows):
        y = 446 + i * 68
        p.add(f'<path d="M{x} {y - 44}H{W - x}" stroke="{gold}" stroke-opacity=".32" stroke-width="1.5"/>'
               + ink(TEXT, k, x, y, 32, gold))
        p.fade(ink(TEXT, v, 360, y, 32, cream), 2.9 + i * .7)
    return p


def docsdrive():
    """Scenario 02 from the DocsDrive repository: a default port changes."""
    p = Panel(560, "#1530f0", "DocsDrive example. A pull request changes DEFAULT_PORT from 8080 to 3000 in config.py. "
              "DocsDrive finds the sentence in docs/setup.md that still says 8080 and suggests 3000.", 11)
    x, w, c = 56, W - 112, "#fff"
    p.add(ink(TEXT, "config.py", x, 74, 30, "#c5ceff"))
    p.wipe(f'<rect x="{x}" y="96" width="{w}" height="62" fill="#0b1c9e"/>' + mono("- DEFAULT_PORT = 8080", x + 22, 138, 34, "#ffb3b3"),
           x, 96, w, 62, .4, .6)
    p.wipe(f'<rect x="{x}" y="158" width="{w}" height="62" fill="#0b1c9e"/>' + mono("+ DEFAULT_PORT = 3000", x + 22, 200, 34, "#a8ffcf"),
           x, 158, w, 62, 1.1, .6)
    p.add(ink(TEXT, "docs/setup.md", x, 284, 30, "#c5ceff"))
    p.add(f'<rect x="{x}" y="306" width="{w}" height="130" fill="#fff"/>')
    size, a, b, d = 38, "The development server listens on port ", "8080", " by default."
    tx, ty = x + 26, 388
    bx = tx + TEXT.width(a, size)
    bw = BOLD.width(b, size)
    p.wipe(f'<rect x="{bx - 4:.0f}" y="350" width="{bw + 8:.0f}" height="52" fill="#ffd23f"/>', round(bx - 4), 350, round(bw + 8), 52, 2.6, .5)
    p.add(ink(TEXT, a, tx, ty, size, "#0b0f2b") + ink(BOLD, b, bx, ty, size, "#0b0f2b") + ink(TEXT, d, bx + bw, ty, size, "#0b0f2b"))
    p.fade(ink(BOLD, "This sentence is now wrong.", x, 504, 40, c, -.3), 3.6)
    s = "Suggested fix: 3000"
    p.fade(ink(BOLD, s, W - x - BOLD.width(s, 40, -.3), 504, 40, "#ffd23f", -.3), 4.7)
    return p


def repo_vitals():
    """Real leakdog output, on a sample project holding AWS's published example key."""
    p = Panel(470, "#0a1f18", "repo-vitals example. The command repo-vitals leakdog scan finds a critical AWS access key "
              "in src/upload.js, line 2. Scanned 3 files, 1 finding.", 9)
    x, s, mint = 56, 36, "#d8ffea"
    cmd = "./repo-vitals leakdog scan ."
    p.add(mono("$", x, 88, s, "#4be39b", 700))
    cw = s * .602
    p.wipe(mono(cmd, x + 2 * cw, 88, s, mint, 700), round(x + 2 * cw), 48, round(len(cmd) * cw) + 2, 56, .2, 1.1, len(cmd))
    p.fade(mono("[CRITICAL]", x, 184, s, "#ff7a6b", 700) + mono("src/upload.js:2", x + 11 * cw, 184, s, mint), 1.6, .1)
    for i, line in enumerate(("Type: AWS Access Key", "Match: AKIAIOSFODNN7EXAMPLE", "Entropy: 3.7 bits/char (MODERATE)")):
        p.fade(mono(line, x, 236 + i * 52, s, "#9fd8bd"), 1.8 + i * .15, .1)
    p.fade(f'<path d="M{x} 368H{W - x}" stroke="#4be39b" stroke-opacity=".4" stroke-width="1.5"/>'
           + mono("Scanned: 3 files | 1 findings | 1 critical", x, 422, s, mint), 2.5, .1)
    return p


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name, make in (("header", header), ("nyaylink", nyaylink), ("docsdrive", docsdrive), ("repo-vitals", repo_vitals)):
        panel = make()
        for suffix, moving in (("", True), ("-still", False)):
            f = OUT / f"{name}{suffix}.svg"
            f.write_text(panel.svg(moving))
            print(f"{f.stat().st_size // 1024:4d} KB  {f.name}")
