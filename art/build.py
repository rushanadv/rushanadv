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
    W, H, FLOOR = 1200, 600, 552
    ps, px, py = 580, 620, FLOOR - 580          # portrait size and position

    photo = Image.open(SRC / "me.webp").convert("L").resize((ps, ps), Image.LANCZOS)
    depth = Image.open(SRC / "me-depth.webp").convert("L").resize((ps, ps), Image.LANCZOS)
    alpha = depth.point(lambda v: 255 if v > 26 else 0).filter(ImageFilter.GaussianBlur(1.1))
    lum = np.array(photo) / 255
    contrast = Image.fromarray((np.clip((lum - .03) * 1.18, 0, 1) * 255).astype("uint8"))
    cut = Image.merge("LA", (contrast, alpha)).convert("RGBA")
    a = np.array(alpha) / 255
    m = np.clip(np.clip((lum - .1) / .62, 0, 1) ** 1.05 + .2, 0, 1) * a
    mask = Image.fromarray((m * 255).astype("uint8")).convert("RGB")

    robot = cutout("robot", 380)
    rw, rh = robot.size
    blade = rw * .40

    words = ("NyayLink Vaani Sill FasalNiti GuruKul LifeRPG repo-vitals Sword-History "
             "Java Python Spring-Boot TypeScript robots hackathons startups ").replace(" ", "  ")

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

    x0, size = 56, 146
    name = HEAVY.path("Rushan", x0, 232, size, -3) + HEAVY.path("Advani", x0, 366, size, -3)
    sub = ["I build startups, hackathon", "projects and combat robots."]
    subp = "".join(TEXT.path(t, x0 + 4, 428 + i * 40, 33) for i, t in enumerate(sub))

    dur = 18
    # 0-.08 photo | robot cuts it into text | hold | robot cuts it back | hold
    k = "0;.08;.33;.55;.80;1"
    start, end = W + 30, -rw - 30
    a_, b_ = start, end
    span = start - end
    t0 = lambda t, s: s + .25 * (start + blade - t) / span   # time the blade is at x = t
    c1a, c1b, c2a, c2b = t0(W, .08), t0(0, .08), t0(W, .55), t0(0, .55)
    kt = f"0;{c1a:.4f};{c1b:.4f};{c2a:.4f};{c2b:.4f};1"

    def anim(attr, vals, times):
        return (f'<animate attributeName="{attr}" dur="{dur}s" repeatCount="indefinite" '
                f'keyTimes="{times}" values="{vals}"/>') if animated else ""

    # Without motion, show both halves at once with the robot mid-cut.
    still = 690
    if animated:
        clip = (f'<rect x="{W}" y="0" width="{W}" height="{H}">'
                + anim("x", f"{W};{W};0;0;0;0", kt)
                + anim("width", f"{W};{W};{W};{W};0;0", kt) + "</rect>")
        move = (f'<animateTransform attributeName="transform" type="translate" dur="{dur}s" '
                f'repeatCount="indefinite" keyTimes="0;.08;.33;.3301;.55;.80;1" '
                f'values="{a_} 0;{a_} 0;{b_} 0;{a_} 0;{a_} 0;{b_} 0;{b_} 0"/>')
        tr = f"translate({a_} 0)"
    else:
        clip = f'<rect x="{still}" y="0" width="{W}" height="{H}"/>'
        move, tr = "", f"translate({still - blade} 0)"

    ry = FLOOR - rh + 6
    rng = np.random.default_rng(4)
    sparks = ""
    for i in range(16):
        ang, r0, L = rng.uniform(-1.25, .1), rng.uniform(8, 40), rng.uniform(24, 90)
        cx, cy = blade, ry + 22
        x1, y1 = cx + np.cos(ang) * r0, cy + np.sin(ang) * r0
        x2, y2 = cx + np.cos(ang) * (r0 + L), cy + np.sin(ang) * (r0 + L)
        d = rng.uniform(.18, .4)
        blink = (f'<animate attributeName="opacity" values="0;1;0" dur="{d:.2f}s" '
                 f'begin="-{rng.uniform(0, 1):.2f}s" repeatCount="indefinite"/>') if animated else ""
        sparks += (f'<path d="M{x1:.0f} {y1:.0f}L{x2:.0f} {y2:.0f}" stroke="{"#fff" if i % 2 else "#ff7fb0"}" '
                   f'stroke-width="{rng.uniform(2, 4.5):.1f}">{blink}</path>')
    rattle = ('<animateTransform attributeName="transform" type="translate" dur=".16s" '
              'values="0 0;0 -1.6;0 .6;0 0" repeatCount="indefinite"/>') if animated else ""

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="Rushan Advani. I build startups, hackathon projects and combat robots.">
<defs>
<clipPath id="cut">{clip}</clipPath>
<clipPath id="name"><path d="{name}"/></clipPath>
<mask id="face" maskUnits="userSpaceOnUse" x="{px}" y="{py}" width="{ps}" height="{ps}"><image x="{px}" y="{py}" width="{ps}" height="{ps}" href="{uri(mask, 78)}"/></mask>
<pattern id="hz" width="68" height="48" patternUnits="userSpaceOnUse" y="{FLOOR}"><path fill="{YELLOW}" d="M0 0h68v48H0z"/><path d="M0 48L34 0h34L34 48z"/></pattern>
</defs>
<style>text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;white-space:pre}}</style>
<rect width="{W}" height="{H}" fill="{YELLOW}"/>
<image x="{px}" y="{py}" width="{ps}" height="{ps}" href="{uri(cut)}"/>
<path d="{name}{subp}"/>
<g clip-path="url(#cut)">
<rect width="{W}" height="{H}"/>
<g fill="{YELLOW}" font-weight="700">
<g mask="url(#face)" font-size="8.5"><rect x="{px}" y="{py}" width="{ps}" height="{ps}" opacity=".34"/>{rows(px, 6, FLOOR + 6, 114, 8.5, 7)}</g>
<g clip-path="url(#name)" font-size="10">{rows(x0, 112, 384, 100, 10, 8.5)}</g>
</g>
<path d="{name}" fill="none" stroke="{YELLOW}" stroke-width="1.5"/>
<path d="{subp}" fill="{WHITE}"/>
</g>
<rect y="{FLOOR}" width="{W}" height="{H - FLOOR}" fill="url(#hz)"/>
<g transform="{tr}">{move}
<path d="M{blade:.0f} 0V{ry + 60}" stroke="#fff" stroke-width="4"/>
<g stroke-linecap="round">{sparks}</g>
<g>{rattle}<image y="{ry}" width="{rw}" height="{rh}" href="{uri(robot, 86)}"/></g>
</g>
</svg>'''
    return svg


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


TILES = {
    "nyaylink": dict(title="NyayLink", desc="Legal help in plain language, and advocates with upfront fees. My startup, live now.",
                     yellow=False, W=1200, img_w=530, pos=(640, 40), size=100, maxw=560),
    "vaani": dict(title="Vaani", desc="Learn sign language with your hand or your cursor.", yellow=True, img_w=205, pos=(365, 20)),
    "sill": dict(title="Sill", desc="The real sky over any city, from a window seat.", yellow=False, img_w=215, pos=(355, 20)),
    "fasalniti": dict(title="FasalNiti", desc="Tells a farmer where to sell, and what comes home after costs.", yellow=False, img_w=310, pos=(266, 14)),
    "gurukul-ai": dict(title="GuruKul AI", desc="Turns a syllabus into a map, then tells you what to study today.", yellow=True, img_w=390, pos=(186, 20)),
    "liferpg": dict(title="LifeRPG", desc="Real habits level up your character. Team build, 24 hours.", yellow=True, img_w=215, pos=(355, 22)),
    "repo-vitals": dict(title="repo-vitals", desc="Six repo health tools in one C++ binary. Team build, 72 hours.", yellow=False, img_w=165, pos=(400, 18)),
    "sword-history": dict(title="Sword History", desc="Fifteen blades across five thousand years.", yellow=True, W=1200, H=340, img_w=520, pos=(664, 34), size=72),
}

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    (OUT / "hero.svg").write_text(hero())
    (OUT / "hero-still.svg").write_text(hero(False))
    for slug, kw in TILES.items():
        (OUT / f"{slug}.svg").write_text(tile(slug, **kw))
    for f in sorted(OUT.iterdir()):
        print(f"{f.stat().st_size // 1024:5d} KB  {f.name}")
