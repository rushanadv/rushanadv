#!/usr/bin/env python3
"""Builds the profile README art. Run by hand, only when something changes.

    pip install pillow numpy fonttools brotli
    python art/build.py
"""
import base64, io
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

SRC = Path(__file__).parent / "src"
OUT = Path(__file__).parent.parent / "assets"
YELLOW, BLACK, WHITE = "#ffc21a", "#000", "#fff"


class Face:
    def __init__(self, wght, wdth):
        f = TTFont(SRC / "archivo.woff2")
        self.f = instantiateVariableFont(f, {"wght": wght, "wdth": wdth})
        self.gs, self.cmap = self.f.getGlyphSet(), self.f.getBestCmap()
        self.upm = self.f["head"].unitsPerEm

    def width(self, s, size, track=0):
        return sum(self.gs[self.cmap[ord(c)]].width * size / self.upm + track for c in s)

    def path(self, s, x, y, size, track=0):
        k, pen = size / self.upm, SVGPathPen(self.gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        for c in s:
            g = self.gs[self.cmap[ord(c)]]
            g.draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
            x += g.width * k + track
        return pen.getCommands()

    def wrap(self, s, size, maxw):
        lines = [""]
        for w in s.split():
            t = (lines[-1] + " " + w).strip()
            if self.width(t, size) > maxw and lines[-1]:
                lines.append(w)
            else:
                lines[-1] = t
        return lines


HEAVY, TEXT = Face(900, 112), Face(560, 100)


def uri(im, q=82):
    b = io.BytesIO()
    im.save(b, "WEBP", quality=q, method=6)
    return "data:image/webp;base64," + base64.b64encode(b.getvalue()).decode()


def cutout(name, width, tol=14):
    """Object photos sit on black: flood the background away from the edges."""
    im = Image.open(SRC / f"{name}.webp").convert("L")
    pad = Image.new("L", (im.width + 2, im.height + 2), 0)
    pad.paste(im, (1, 1))
    ImageDraw.floodfill(pad, (0, 0), 255, thresh=tol)
    before = Image.new("L", pad.size, 0)
    before.paste(im, (1, 1))
    bg = (np.array(pad) == 255) & (np.array(before) <= tol)
    a = Image.fromarray(((~bg) * 255).astype("uint8")).filter(ImageFilter.MedianFilter(3))
    a = a.filter(ImageFilter.GaussianBlur(.7))
    out = Image.merge("LA", (before, a)).convert("RGBA")
    out = out.crop(a.getbbox())
    return out.resize((width, round(out.height * width / out.width)), Image.LANCZOS)


def hero(animated=True):
    W, H = 1200, 560
    ps, px, py = 556, 644, 4                    # portrait size and position

    photo = Image.open(SRC / "me.webp").convert("L").resize((ps, ps), Image.LANCZOS)
    depth = Image.open(SRC / "me-depth.webp").convert("L").resize((ps, ps), Image.LANCZOS)
    alpha = depth.point(lambda v: 255 if v > 26 else 0).filter(ImageFilter.GaussianBlur(1.1))
    lum = np.array(photo) / 255
    contrast = Image.fromarray((np.clip((lum - .03) * 1.18, 0, 1) * 255).astype("uint8"))
    cut = Image.merge("LA", (contrast, alpha)).convert("RGBA")
    a = np.array(alpha) / 255
    m = np.clip(np.clip((lum - .1) / .62, 0, 1) ** 1.05 + .2, 0, 1) * a
    mask = Image.fromarray((m * 255).astype("uint8")).convert("RGB")

    words = "NyayLink  DocsDrive  repo-vitals  Java  Python  Spring-Boot  DSA  student  aspiring  developer  "

    def rows(x, y0, y1, n, size, lh):
        out, i, y = [], 0, y0
        stream = words * 4
        while y < y1:
            o = (i * 37) % len(words)
            s = stream[o:o + n].replace(" ", ".")
            out.append(f'<text x="{x}" y="{y}" textLength="{n * size * .6:.0f}">{s}</text>')
            y += lh
            i += 1
        return "".join(out)

    x0, size = 56, 150
    name = HEAVY.path("Rushan", x0, 236, size, -3) + HEAVY.path("Advani", x0, 374, size, -3)
    before = TEXT.path("Student dev", x0 + 4, 450, 50)
    after = TEXT.path("Aspiring dev", x0 + 4, 450, 50)

    # A typing cursor sweeps left to right: photo to text, hold, then back.
    dur, cw, kt = 14, 22, "0;.12;.34;.62;.84;1"

    def anim(attr, vals):
        return (f'<animate attributeName="{attr}" dur="{dur}s" repeatCount="indefinite" '
                f'keyTimes="{kt}" values="{vals}"/>')

    if animated:
        clip = (f'<rect width="0" height="{H}">' + anim("x", f"0;0;0;0;{W};{W}")
                + anim("width", f"0;0;{W};{W};0;0") + "</rect>")
        caret = (f'<rect x="-{cw}" width="{cw}" height="{H}" fill="#fff">'
                 f'<animate attributeName="x" dur="{dur}s" repeatCount="indefinite" '
                 f'keyTimes="0;.12;.34;.3401;.62;.84;1" '
                 f'values="-{cw};-{cw};{W};-{cw};-{cw};{W};{W}"/></rect>')
    else:
        # Without motion, stop the cursor halfway through the face.
        mid = px + ps // 2
        clip = f'<rect x="{mid}" width="{W}" height="{H}"/>'
        caret = f'<rect x="{mid - cw // 2}" width="{cw}" height="{H}" fill="#fff"/>'

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="Rushan Advani. Student dev, aspiring dev.">
<defs>
<clipPath id="cut">{clip}</clipPath>
<clipPath id="name"><path d="{name}"/></clipPath>
<mask id="face" maskUnits="userSpaceOnUse" x="{px}" y="{py}" width="{ps}" height="{ps}"><image x="{px}" y="{py}" width="{ps}" height="{ps}" href="{uri(mask, 78)}"/></mask>
</defs>
<style>text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;white-space:pre}}</style>
<rect width="{W}" height="{H}" fill="{YELLOW}"/>
<image x="{px}" y="{py}" width="{ps}" height="{ps}" href="{uri(cut)}"/>
<path d="{name}{before}"/>
<g clip-path="url(#cut)">
<rect width="{W}" height="{H}"/>
<g fill="{YELLOW}" font-weight="700">
<g mask="url(#face)" font-size="8.5"><rect x="{px}" y="{py}" width="{ps}" height="{ps}" opacity=".34"/>{rows(px, 6, H + 6, 110, 8.5, 7)}</g>
<g clip-path="url(#name)" font-size="10">{rows(x0, 112, 392, 104, 10, 8.5)}</g>
</g>
<path d="{name}" fill="none" stroke="{YELLOW}" stroke-width="1.5"/>
<path d="{after}" fill="{WHITE}"/>
</g>
{caret}
</svg>'''


def tile(slug, title, desc, yellow, W=600, H=420, img_w=300, pos=None, size=62, maxw=None, tol=14):
    bg, fg, sub = (YELLOW, BLACK, BLACK) if yellow else (BLACK, YELLOW, WHITE)
    im = cutout(slug, img_w, tol)
    x, y = pos or (W - img_w - 24, 24)
    pad, ds = 34, 29
    lines = TEXT.wrap(desc, ds, maxw or W - pad * 2)
    base = H - 34 - (len(lines) - 1) * 37
    d = "".join(TEXT.path(t, pad, base + i * 37, ds) for i, t in enumerate(lines))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{title}. {desc}">'
            f'<rect width="{W}" height="{H}" fill="{bg}"/>'
            f'<image x="{x}" y="{y}" width="{im.width}" height="{im.height}" href="{uri(im)}"/>'
            f'<path fill="{fg}" d="{HEAVY.path(title, pad, base - (50 if size < 70 else 58), size, -1)}"/>'
            f'<path fill="{sub}" d="{d}"/></svg>')


def stack():
    """Solid names are in use now. The outlined one is still ahead."""
    W, H, size = 1200, 420, 84
    items = [("Java", "What I build with. Halfway through DSA.", True),
             ("Python", "DSA, started in college.", True),
             ("Spring Boot", "Next, once I finish Java.", False)]
    out = ""
    for i, (n, d, now) in enumerate(items):
        y = 116 + i * 118
        style = f'fill="{BLACK}"' if now else f'fill="none" stroke="{BLACK}" stroke-width="2.5"'
        out += f'<path {style} d="{HEAVY.path(n, 34, y, size, -1)}"/>'
        out += f'<path d="{TEXT.path(d, 640, y - 4, 29)}"/>'
    label = ". ".join(f"{n}: {d}" for n, d, _ in items)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{label}">'
            f'<rect width="{W}" height="{H}" fill="{YELLOW}"/>{out}</svg>')


TILES = {
    "nyaylink": dict(title="NyayLink", desc="Legal help in plain language. My startup, being redesigned right now.",
                     yellow=False, W=1200, img_w=530, pos=(640, 40), size=100, maxw=560),
    "docsdrive": dict(title="DocsDrive", desc="Catches docs that go wrong when a pull request changes the code.", yellow=True, img_w=300, pos=(270, 22)),
    "repo-vitals": dict(title="repo-vitals", desc="Six repo health tools in one C++ binary. Team build, 72 hours.", yellow=False, img_w=165, pos=(400, 18)),
}

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    (OUT / "hero.svg").write_text(hero())
    (OUT / "hero-still.svg").write_text(hero(False))
    (OUT / "stack.svg").write_text(stack())
    for slug, kw in TILES.items():
        (OUT / f"{slug}.svg").write_text(tile(slug, **kw))
    for f in sorted(OUT.iterdir()):
        print(f"{f.stat().st_size // 1024:5d} KB  {f.name}")
