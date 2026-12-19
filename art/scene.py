#!/usr/bin/env python3
"""
The cover painting for 5D ZONE, rendered as a red/cyan anaglyph so the box art
is in 3D too.  Each eye gets its own image of the same scene (a turning
spiral, stars, and the game's objects flying out of it), and the two are
combined: red from the left eye, cyan from the right.

usage: python3 art/scene.py   ->  art/build/scene_cover.png, scene_poster.png
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "build")
EXO = os.path.join(HERE, "fonts", "Exo2-Italic-VF.ttf")
RNG = np.random.default_rng(1985)

def exo(px, weight=b"Black Italic"):
    f = ImageFont.truetype(EXO, int(px))
    f.set_variation_by_name(weight)
    return f

# ----------------------------------------------------------------- the spiral
def halftone(W, H, cell):
    """screen-space halftone dot threshold map (0..1), 45 degree screen"""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    u, v = (x + y) / (cell * 1.414), (x - y) / (cell * 1.414)
    fu, fv = u - np.floor(u) - 0.5, v - np.floor(v) - 0.5
    return np.clip(np.hypot(fu, fv) * 1.414, 0, 1)

def ink(lum, ht):
    """comic print: solid black and white, halftone dots in the mid tones"""
    dots = (ht > np.sqrt(np.clip(1 - lum, 0, 1))).astype(np.float32)
    return np.where(lum > 0.86, 1.0, np.where(lum < 0.10, 0.0, dots * 0.94 + 0.04))

def spiral_eye(W, H, cx, cy, R, eye, dmax, ht, phase=0.0):
    """One eye's view of the vortex (luminance, 0..1). dmax = disparity (px)
    of the far centre, negative: behind the screen."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    dy = y - cy
    r0 = np.hypot(x - cx, dy) + 1e-3
    d = dmax * np.clip(1 - r0 / R, 0, 1) ** 1.5           # deep at the centre
    sx = x - eye * d / 2
    dx = sx - cx
    r = np.hypot(dx, dy) + 1e-3
    th = np.arctan2(dy, dx)
    t = r / R
    v = np.sin(2 * th + 8.5 * np.log(t) + phase)
    band = np.clip(v * 3.0 + 0.4, 0, 1)                     # crisp white arms on black
    shade = 0.55 + 0.45 * np.sin(2 * th + 8.5 * np.log(t) + phase + 1.2)   # sheen across each arm
    core = np.clip((t - 0.05) / 0.12, 0, 1)
    vign = np.clip(1.35 - t * 0.9, 0, 1)
    lum = band * (0.35 + 0.65 * shade) * vign
    lum = ink(lum, ht) * core + (1 - core) * 1.0            # white-hot core: the light behind the door
    # speed lines radiating from the core
    rays = (np.sin(th * 23 + 3.1 * np.sin(th * 5)) > 0.994 - 0.004 * t) & (t > 0.16) & (t < 0.72)
    lum = np.where(rays, np.maximum(lum, 0.9 - t * 0.6), lum)
    return lum

def starfield(W, H, n, eye, dfar, dnear):
    img = np.zeros((H, W), np.float32)
    xs = RNG.uniform(0, W, n); ys = RNG.uniform(0, H, n)
    ds = RNG.uniform(dfar, dnear, n); br = RNG.uniform(0.5, 1.0, n)
    for x, y, d, b in zip(xs, ys, ds, br):
        xi, yi = int(x + eye * d / 2), int(y)
        if 1 <= xi < W - 1 and 1 <= yi < H - 1:
            img[yi, xi] = b
            if b > 0.9:
                img[yi, xi - 1] = img[yi, xi + 1] = img[yi - 1, xi] = img[yi + 1, xi] = b * 0.6
    return img

# ----------------------------------------------------------------- objects
# Inked comic objects: greyscale, heavy black outlines, cel shading.
INK = (0, 0, 0, 255)
def ss(w, h, k=3):
    im = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im), k

def down(im, k):
    return im.resize((im.width // k, im.height // k), Image.LANCZOS)

def g(v, a=255):
    v = int(v * 255)
    return (v, v, v, a)

def obj_eye(s):
    w, h = int(s * 1.75), int(s * 1.25)
    im, d, k = ss(w, h)
    W, H = w * k, s * k
    oy = h * k - H                                  # room above for the lashes
    def lid(sgn, amp):
        return [(W * 0.5 - math.cos(math.pi * i / 64) * W * 0.46, oy + H * 0.5 + sgn * math.sin(math.pi * i / 64) * H * amp) for i in range(65)]
    shape = lid(-1, 0.42) + lid(1, 0.36)[::-1]
    d.polygon(shape, fill=g(0.97))
    d.polygon(lid(-1, 0.42) + lid(-1, 0.22)[::-1], fill=g(0.80))         # shadow under the upper lid
    cx, cy, ir = W * 0.53, oy + H * 0.52, H * 0.29
    d.ellipse((cx - ir, cy - ir, cx + ir, cy + ir), fill=g(0.55))
    for i in range(36):                                                  # iris fibres
        a = i * math.pi / 18
        d.line((cx + math.cos(a) * ir * 0.5, cy + math.sin(a) * ir * 0.5, cx + math.cos(a) * ir * 0.95, cy + math.sin(a) * ir * 0.95),
               fill=g(0.30), width=int(2 * k))
    d.ellipse((cx - ir, cy - ir, cx + ir, cy + ir), outline=INK, width=int(4 * k))
    pr = ir * 0.46
    d.ellipse((cx - pr, cy - pr, cx + pr, cy + pr), fill=INK)
    d.ellipse((cx - ir * 0.62, cy - ir * 0.70, cx - ir * 0.18, cy - ir * 0.26), fill=g(1.0))
    d.line(shape + [shape[0]], fill=INK, width=int(7 * k), joint="curve")
    for i in range(9):                                                   # lashes
        a = math.pi * (0.14 + 0.72 * i / 8)
        x0, y0 = W * 0.5 - math.cos(a) * W * 0.44, oy + H * 0.5 - math.sin(a) * H * 0.40
        d.line((x0, y0, x0 - math.cos(a) * H * 0.10, y0 - math.sin(a) * H * 0.19), fill=INK, width=int(6 * k))
    return down(im, k)

def obj_clock(s):
    im, d, k = ss(s, int(s * 1.12))
    S = s * k
    c, cy = S / 2, S / 2 + S * 0.12
    for bx in (0.22, 0.78):                                              # alarm bells
        d.ellipse((S * bx - S * 0.16, S * 0.0, S * bx + S * 0.16, S * 0.26), fill=g(0.70), outline=INK, width=int(6 * k))
        d.ellipse((S * bx - S * 0.07, S * 0.03, S * bx + S * 0.0, S * 0.10), fill=g(1.0))
    d.ellipse((S * 0.04, cy - S * 0.46, S * 0.96, cy + S * 0.46), fill=g(0.55), outline=INK, width=int(7 * k))
    d.ellipse((S * 0.13, cy - S * 0.37, S * 0.87, cy + S * 0.37), fill=g(0.98), outline=INK, width=int(4 * k))
    d.chord((S * 0.13, cy - S * 0.37, S * 0.87, cy + S * 0.37), 20, 160, fill=g(0.86))
    for i in range(12):
        a = i * math.pi / 6
        r0 = S * (0.27 if i % 3 == 0 else 0.31)
        d.line((c + math.sin(a) * r0, cy - math.cos(a) * r0, c + math.sin(a) * S * 0.35, cy - math.cos(a) * S * 0.35),
               fill=INK, width=int((7 if i % 3 == 0 else 4) * k))
    for ang, ln, wd in ((-50, 0.19, 11), (110, 0.29, 7)):
        a = math.radians(ang)
        d.line((c, cy, c + math.sin(a) * S * ln, cy - math.cos(a) * S * ln), fill=INK, width=int(wd * k))
    d.ellipse((c - 9 * k, cy - 9 * k, c + 9 * k, cy + 9 * k), fill=INK)
    d.arc((S * 0.10, cy - S * 0.42, S * 0.90, cy + S * 0.42), 200, 250, fill=g(1.0), width=int(6 * k))
    return down(im, k)

def obj_key(s):
    w, h = int(s * 2.5), s
    im, d, k = ss(w, h)
    W, H = w * k, h * k
    lw = int(7 * k)
    d.rectangle((H * 0.86, H * 0.40, W * 0.97, H * 0.60), fill=g(0.78), outline=INK, width=lw)
    for x0 in (0.68, 0.82):
        d.rectangle((W * x0, H * 0.55, W * (x0 + 0.075), H * 0.88), fill=g(0.62), outline=INK, width=lw)
    d.ellipse((H * 0.05, H * 0.05, H * 0.95, H * 0.95), fill=g(0.80), outline=INK, width=lw)
    d.chord((H * 0.05, H * 0.05, H * 0.95, H * 0.95), 10, 120, fill=g(0.58))
    d.ellipse((H * 0.31, H * 0.31, H * 0.69, H * 0.69), fill=(0, 0, 0, 0), outline=INK, width=lw)
    d.ellipse((H * 0.34, H * 0.34, H * 0.66, H * 0.66), fill=(0, 0, 0, 0))
    d.line((H * 1.0, H * 0.45, W * 0.94, H * 0.45), fill=g(1.0), width=int(5 * k))
    d.arc((H * 0.13, H * 0.13, H * 0.87, H * 0.87), 195, 290, fill=g(1.0), width=int(7 * k))
    # punch the bow hole through
    a = np.array(im)
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    hole = (xx - H * 0.5) ** 2 + (yy - H * 0.5) ** 2 < (H * 0.16) ** 2
    a[hole] = 0
    return down(Image.fromarray(a), k)

def obj_text(text, px):
    f = exo(px)
    l, t, r, b = f.getbbox(text)
    pad = int(px * 0.16)
    w, h = r - l + 2 * pad, b - t + 2 * pad
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).text((pad - l, pad - t), text, font=f, fill=255)
    m = np.array(mask).astype(np.float32) / 255
    yy = np.linspace(0, 1, h)[:, None] * np.ones((1, w))
    face = np.where(yy < 0.5, 1.0, 0.62)                                  # cel-shaded: light top, grey bottom
    ol = np.array(mask.filter(ImageFilter.MaxFilter(int(px * 0.10) | 1))).astype(np.float32) / 255
    a = np.maximum(m, ol)
    lum = face * m
    out = np.dstack([lum, lum, lum, a])
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGBA")

def obj_door(s):
    w, h = int(s * 0.62), s
    im, d, k = ss(w, h)
    W, H = w * k, h * k
    d.rectangle((0, 0, W, H), fill=g(1.0))                               # light through the doorway
    d.polygon([(W * 0.02, 0), (W * 0.55, H * 0.07), (W * 0.55, H * 0.93), (W * 0.02, H)], fill=g(0.12), outline=INK)
    d.rectangle((0, 0, W - 1, H - 1), outline=INK, width=int(6 * k))
    return down(im, k)

def trails(W, H, cx, cy, x, y, size, eye, disp, n=7):
    """whoosh lines from the object back toward the vortex"""
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    ang = math.atan2(cy - y, cx - x)
    nx, ny = -math.sin(ang), math.cos(ang)
    for i in range(n):
        o = (i - (n - 1) / 2) * size * 0.12
        x0 = x + nx * o + math.cos(ang) * size * 0.55 + eye * disp / 2
        y0 = y + ny * o + math.sin(ang) * size * 0.55
        ln = size * (0.6 + 0.5 * ((i * 37) % 5) / 4)
        d.line((x0, y0, x0 + math.cos(ang) * ln, y0 + math.sin(ang) * ln), fill=255, width=max(3, int(size * 0.025)))
    return np.array(im).astype(np.float32) / 255

def glow(W, H, cx, cy, rad, color, strength):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    g = np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * rad * rad)) * strength
    return g[..., None] * np.array(color, np.float32)[None, None, :]

def paste(base, sprite, x, y, eye, disp, shadow=True):
    """Composite a greyscale RGBA sprite centred at (x, y) with disparity disp."""
    xs = int(round(x + eye * disp / 2 - sprite.width / 2))
    ys = int(round(y - sprite.height / 2))
    a = np.array(sprite).astype(np.float32) / 255
    if shadow:
        sh = sprite.split()[3].filter(ImageFilter.GaussianBlur(sprite.height * 0.05))
        sa = np.array(sh).astype(np.float32) / 255 * 0.8
        blend(base, np.zeros_like(a[..., 0]), sa, xs + int(sprite.height * 0.05), ys + int(sprite.height * 0.07))
    blend(base, a[..., 0], a[..., 3], xs, ys)

def blend(base, lum, alpha, xs, ys):
    H, W = base.shape[:2]
    h, w = alpha.shape
    x0, y0, x1, y1 = max(0, xs), max(0, ys), min(W, xs + w), min(H, ys + h)
    if x0 >= x1 or y0 >= y1:
        return
    sub = (slice(y0 - ys, y1 - ys), slice(x0 - xs, x1 - xs))
    al = alpha[sub]
    base[y0:y1, x0:x1] = base[y0:y1, x0:x1] * (1 - al) + lum[sub] * al

# ----------------------------------------------------------------- scenes
ORDER = ("door", "clock", "emc2", "eye", "key")          # far to near
def render(W, H, layout):
    sprites = {
        "eye": obj_eye(layout["eye"][2]),
        "clock": obj_clock(layout["clock"][2]),
        "emc2": obj_text("E=MC\u00b2", layout["emc2"][2]),
        "key": obj_key(layout["key"][2]),
        "door": obj_door(layout["door"][2]),
    }
    cx, cy, R = layout["vortex"]
    ht = halftone(W, H, max(5, W / 170))
    eyes = []
    for eye in (+1, -1):
        img = spiral_eye(W, H, cx, cy, R, eye, -W * 0.026, ht)
        img = np.maximum(img, starfield(W, H, int(W * H / 2200), eye, -W * 0.014, W * 0.002))
        for name in ORDER:
            x, y, size, disp = layout[name]
            dpx = disp * W / 1000
            if name != "door":
                tr = trails(W, H, cx, cy, x, y, sprites[name].height, eye, dpx * 0.6)
                img = img * (1 - tr) + tr * 0.92
            paste(img, sprites[name], x, y, eye, dpx, shadow=name != "door")
        eyes.append(np.clip(img, 0, 1))
    L, Rr = eyes
    # red/cyan with a little warmth in the whites, like a printed 3D comic
    ana = np.stack([L * 0.98 + 0.02, Rr * 0.93 + 0.03, Rr * 0.97 + 0.03], -1)
    ana += RNG.normal(0, 0.015, ana.shape).astype(np.float32)
    return Image.fromarray((np.clip(ana, 0, 1) * 255).astype(np.uint8), "RGB")

def main():
    os.makedirs(OUT, exist_ok=True)
    # cassette front panel art: 1100 x 1640
    W, H = 1100, 1640
    cover = render(W, H, {
        "vortex": (W * 0.52, H * 0.53, W * 0.95),
        "door": (W * 0.52, H * 0.53, 150, -16),
        "clock": (W * 0.80, H * 0.36, 230, 6),
        "emc2": (W * 0.30, H * 0.36, 120, 10),
        "eye": (W * 0.27, H * 0.66, 260, 20),
        "key": (W * 0.70, H * 0.78, 220, 30),
    })
    cover.save(os.path.join(OUT, "scene_cover.png"))
    # poster art: 1800 x 2000 (the top of a 2:3 poster)
    W, H = 1800, 2000
    poster = render(W, H, {
        "vortex": (W * 0.5, H * 0.56, W * 0.85),
        "door": (W * 0.5, H * 0.56, 240, -16),
        "clock": (W * 0.80, H * 0.45, 340, 6),
        "emc2": (W * 0.25, H * 0.47, 180, 10),
        "eye": (W * 0.27, H * 0.69, 400, 20),
        "key": (W * 0.72, H * 0.84, 320, 30),
    })
    poster.save(os.path.join(OUT, "scene_poster.png"))
    print("art: scene_cover.png", cover.size, "scene_poster.png", poster.size)

if __name__ == "__main__":
    main()

# ----------------------------------------------------------------- worn card
def wear(W, H, folds, seed=7):
    """RGBA overlay: grain, scuffs, fold creases and frayed white edges"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    a = np.zeros((H, W), np.float32)
    rgb = np.ones((H, W, 3), np.float32)
    grain = rng.normal(0, 1, (H // 4 + 1, W // 4 + 1)).astype(np.float32)
    grain = np.array(Image.fromarray(grain).resize((W, H), Image.BILINEAR))
    a += np.clip(grain * 0.035, 0, 0.08)
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    for _ in range(140):                                   # scuffs and scratches
        x0, y0 = rng.uniform(0, W), rng.uniform(0, H)
        ang, ln = rng.uniform(0, math.pi), rng.uniform(8, 90)
        d.line((x0, y0, x0 + math.cos(ang) * ln, y0 + math.sin(ang) * ln), fill=int(rng.uniform(25, 90)), width=1)
    for fx in folds:                                       # fold creases
        for k in range(6):
            d.line((fx + rng.uniform(-2, 2), 0, fx + rng.uniform(-2, 2), H), fill=int(70 - k * 8), width=2)
    for _ in range(3):                                     # cross creases
        yy = rng.uniform(H * 0.2, H * 0.8)
        d.line((0, yy, W, yy + rng.uniform(-6, 6)), fill=28, width=2)
    a = np.maximum(a, np.array(im).astype(np.float32) / 255)
    # frayed edges: white wear within ~18 px of the border, broken up by noise
    edge = np.minimum(np.minimum(x, W - 1 - x), np.minimum(y, H - 1 - y))
    n = np.array(Image.fromarray(rng.uniform(0, 1, (H // 6 + 1, W // 6 + 1)).astype(np.float32)).resize((W, H), Image.BILINEAR))
    fray = np.clip((9 - edge) / 9, 0, 1) * (n > 0.55) * 0.6
    a = np.maximum(a, fray)
    for cx_, cy_ in ((0, 0), (W, 0), (0, H), (W, H)):      # worn corners
        r = np.hypot(x - cx_, y - cy_)
        a = np.maximum(a, np.clip((40 - r) / 40, 0, 1) * (n > 0.4) * 0.7)
    out = np.dstack([rgb * np.array([0.93, 0.92, 0.88]), a])
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGBA")

def make_wear():
    os.makedirs(OUT, exist_ok=True)
    wear(2400, 1612, folds=[746, 1108, 1306]).save(os.path.join(OUT, "wear_inlay.png"))
    wear(1800, 2700, folds=[], seed=11).save(os.path.join(OUT, "wear_poster.png"))

if __name__ == "__main__":
    make_wear()
