#!/usr/bin/env python3
"""
5D ZONE asset generator.

Everything visual in the game is built here, procedurally, as *stereo pairs*.

Layer 2 pixel byte = (LEFT_EYE_NIBBLE << 4) | RIGHT_EYE_NIBBLE
  nibble 0..10 : animated phase (palette cycled every frame by the IRQ)
  nibble 11    : black space
  nibble 12    : black "overlay" (text bars, door panels: stars never draw on it)
  nibble 13    : dim      (fixed)
  nibble 14    : mid      (fixed)
  nibble 15    : bright   (fixed)

The palette maps the left nibble to RED and the right nibble to CYAN, so with
red/cyan glasses each eye sees only its own image, and anything drawn into both
nibbles at the same place shows up white (zero parallax, on the screen plane).
"""
import math, os, struct, sys
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "build")
os.makedirs(OUT, exist_ok=True)

W, H = 256, 192
CX, CY = 128, 72          # centre of the vortex / star origin
NPH = 11                  # number of animated phases
BLACK, OVL, DIM, MID, BRI = 11, 12, 13, 14, 15
E_FAR = 8.0               # disparity (px) at infinity, uncrossed
WAVE = [7, 7, 6, 4, 2, 0, 0, 0, 1, 3, 6]   # level of each phase (0..7)
LEVELS_FIXED = [0, 0, 2, 4, 7]               # levels for nibbles 11..15

# ---------------------------------------------------------------------------
# depth model shared by sprites and stars.  z: 0 = nearest .. 255 = far
SIZES = [6, 8, 10, 12, 14, 16, 19, 22, 26, 30, 34, 38, 43, 48, 54, 60]
Z0 = 28.3
ZS = 70.0                 # z of the screen plane (zero parallax)
def disparity(z):         # crossed disparity in pixels (+ = in front of screen)
    d = E_FAR * ((ZS + Z0) / (z + Z0) - 1.0)
    return max(-7.0, min(14.0, d))
def persp(z):
    return Z0 / (z + Z0)

def depth_tables():
    persp_t, size_t, dl_t, dr_t, shade_t = [], [], [], [], []
    for z in range(256):
        p = persp(z)
        persp_t.append(min(255, int(round(255 * p))))
        dim = 60 * p
        idx = min(range(16), key=lambda i: abs(SIZES[i] - dim))
        size_t.append(idx)
        d = disparity(z)
        dl = int(math.floor(d / 2 + 0.5))
        dr = dl - int(round(d))
        dl_t.append(dl & 255); dr_t.append(dr & 255)
        shade_t.append((13 if z > 170 else 14 if z > 85 else 15) * 0x11)
    sin_t = [int(round(127 * math.sin(2 * math.pi * i / 256))) & 255 for i in range(256)]
    return bytes(persp_t), bytes(size_t), bytes(dl_t), bytes(dr_t), bytes(shade_t), bytes(sin_t)

# ---------------------------------------------------------------------------
# font: public-domain font8x8 (Daniel Hepper / IBM VGA) + a few custom glyphs
def load_font():
    src = open(os.path.join(ROOT, "tools", "font8x8_basic.h")).read()
    rows = []
    for line in src.splitlines():
        line = line.strip()
        if line.startswith("{ 0x"):
            vals = [int(v, 16) for v in line[1:line.index("}")].split(",")]
            # font8x8: bit0 = leftmost pixel.  We want bit7 = leftmost.
            rows.append([int("{:08b}".format(v)[::-1], 2) for v in vals])
    font = rows[32:128]
    custom = {
        0x80: ["..xxx...", ".....x..", "...xx...", "..x.....", "..xxxx..", "........", "........", "........"],  # superscript 2
        0x81: ["xx......", "xxxx....", "xxxxxx..", "xxxxxxx.", "xxxxxx..", "xxxx....", "xx......", "........"],  # play arrow
        0x82: ["........", "...xx...", "..xxxx..", ".xxxxxx.", "..xxxx..", "...xx...", "........", "........"],  # diamond
        0x83: ["xxxxxxxx"] * 8,                                                                                     # block
        0x84: ["..xxx...", ".....x..", "...xx...", ".....x..", "..xxx...", "........", "........", "........"],  # superscript 3                                                                                     # block
    }
    for code in sorted(custom):
        font.append([int(r.replace(".", "0").replace("x", "1"), 2) for r in custom[code]])
    return font

FONT = load_font()
def glyph(ch):
    c = ord(ch) if isinstance(ch, str) else ch
    if ch == "²": c = 0x80
    if ch == "³": c = 0x84
    return FONT[c - 32]

# ---------------------------------------------------------------------------
# backdrops: per-eye nibble maps
yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32
DITHER = BAYER[(np.arange(H) % 4)[:, None], (np.arange(W) % 4)[None, :]]

def tunnel_rho(eye, cx, cy, rho_s, e=E_FAR):
    """Radius rho of the tunnel ring seen at each pixel by one eye.
    A ring of radius rho has crossed disparity d = e*(rho/rho_s - 1).
    Left image is shifted by +d/2, right by -d/2.  eye = +1 left, -1 right."""
    u = xx - cx
    v = yy - cy
    rho = np.sqrt(u * u + v * v)
    for _ in range(12):
        shift = eye * 0.5 * e * (rho / rho_s - 1.0)
        rho = np.sqrt((u - shift) ** 2 + v * v)
    shift = eye * 0.5 * e * (rho / rho_s - 1.0)
    ang = np.arctan2(v, u - shift)
    return rho, ang

def quant(phase):
    return (np.floor(np.mod(phase, 1.0) * NPH).astype(np.int32)) % NPH

def fade(nib, amount):
    """amount 0..1 = probability pixel stays; dithered to BLACK"""
    out = nib.copy()
    out[DITHER >= amount] = BLACK
    return out

def floating_window(L, R, k=4):
    L[:, :k] = BLACK
    R[:, W - k:] = BLACK

def bd_vortex():
    maps = []
    for eye in (+1, -1):
        rho, ang = tunnel_rho(eye, CX, CY, rho_s=110.0)
        arms = 3
        phase = arms * ang / (2 * math.pi) - 1.25 * np.log(np.maximum(rho, 1.0))
        nib = quant(phase)
        amt = np.clip((rho - 6) / 14.0, 0, 1) * np.clip((150 - rho) / 45.0, 0, 1)
        nib = fade(nib, amt)
        maps.append(nib)
    floating_window(*maps)
    return maps

def bd_tunnel():
    maps = []
    for eye in (+1, -1):
        rho, ang = tunnel_rho(eye, CX, CY, rho_s=120.0)
        depth = 220.0 / np.maximum(rho, 2.0)          # z ~ 1/rho
        sector = np.floor((ang + math.pi) / (2 * math.pi) * 12).astype(int) % 2
        phase = depth * 0.5 + sector * 0.5 + ang / (2 * math.pi) * 0.0
        nib = quant(phase)
        amt = np.clip((rho - 8) / 16.0, 0, 1)
        nib = fade(nib, amt)
        maps.append(nib)
    floating_window(*maps)
    return maps

def bd_floor():
    yh = 84.0
    f = 128.0
    Hc = 1.0
    Zb = Hc * f / (191 - yh)
    Zc = Zb * 11.0 / 8.0
    E = E_FAR * Zc / f
    S = 0.55
    maps = []
    for eye in (+1, -1):
        ex = -eye * E / 2          # left eye sits at -E/2
        nib = np.full((H, W), BLACK, dtype=np.int32)
        dy = yy - yh
        Z = np.where(dy > 0.5, Hc * f / np.maximum(dy, 0.5), 1e9)
        X = (xx - CX - f * ex / Zc) * Z / f + ex
        cellx = np.floor(X / S).astype(np.int64) % 2
        phase = Z / (2 * S) + 0.5 * cellx
        fl = quant(phase)
        amt = np.clip((dy - 2) / 26.0, 0, 1)
        fl = fade(fl, amt)
        nib = np.where(dy > 0.5, fl, nib)
        # a distant swirling orb above the horizon
        ocx, ocy, orad = CX, 40.0, 26.0
        d = -E_FAR * 0.9
        u = xx - (ocx + eye * d / 2)
        v = yy - ocy
        r = np.sqrt(u * u + v * v)
        a = np.arctan2(v, u)
        orb = quant(2 * a / (2 * math.pi) - 1.6 * np.log(np.maximum(r, 1)))
        orb = fade(orb, np.clip((orad - r) / 6.0, 0, 1) * np.clip((r - 2) / 4.0, 0, 1))
        nib = np.where((r < orad) & (orb != BLACK), orb, nib)
        maps.append(nib)
    floating_window(*maps)
    return maps

def bd_galaxy():
    maps = []
    for eye in (+1, -1):
        d = -E_FAR * 0.95
        gx, gy = CX + eye * d / 2, CY
        u = xx - gx
        v = (yy - gy) * 1.7               # tilted disc
        r = np.sqrt(u * u + v * v)
        a = np.arctan2(v, u)
        phase = 2 * a / (2 * math.pi) - 2.2 * np.log(np.maximum(r, 1))
        nib = quant(phase)
        amt = np.clip((95 - r) / 70.0, 0, 1) * 0.55 * np.clip(r / 10.0, 0.4, 1)
        nib = fade(nib, amt)
        maps.append(nib)
    floating_window(*maps)
    return maps

BACKDROPS = [("VORTEX", bd_vortex), ("TUNNEL", bd_tunnel), ("FLOOR", bd_floor), ("GALAXY", bd_galaxy)]

def combine(L, R):
    return ((L.astype(np.uint8) << 4) | R.astype(np.uint8)).astype(np.uint8)

# ---------------------------------------------------------------------------
# preview renderer (same palette maths as the Z80 IRQ)
def palette_levels(phase, bright=7):
    lev = []
    for i in range(16):
        if i < NPH:
            lev.append(WAVE[(i + phase) % NPH] * bright // 7)
        else:
            lev.append(LEVELS_FIXED[i - NPH])
    return lev

def render_rgb(buf, phase=0, bright=7):
    lev = np.array(palette_levels(phase, bright))
    Lv = lev[buf >> 4] * 255 // 7
    Rv = lev[buf & 15] * 255 // 7
    return np.stack([Lv, Rv, Rv], axis=-1).astype(np.uint8)

# ---------------------------------------------------------------------------
# sprites: vector drawings rendered 4x supersampled into shade images
SS = 4

def ss_canvas(w, h):
    img = Image.new("L", (w * SS, h * SS), 0)
    return img, ImageDraw.Draw(img)

def downsample(img, w, h):
    a = np.array(img).reshape(h, SS, w, SS).transpose(0, 2, 1, 3).reshape(h, w, SS * SS)
    out = np.zeros((h, w), dtype=np.int32)
    total = SS * SS
    for y in range(h):
        for x in range(w):
            cell = a[y, x]
            solid = np.count_nonzero(cell)
            if solid < total * 0.4:
                continue
            for v in (BRI, MID, DIM):
                if np.count_nonzero(cell == v) >= total // 4:
                    out[y, x] = v
                    break
            else:
                vals, cnt = np.unique(cell[cell > 0], return_counts=True)
                out[y, x] = int(vals[np.argmax(cnt)])
    return out

def rect(d, x0, y0, x1, y1, fill):
    d.rectangle([x0, y0, max(x0, x1), max(y0, y1)], fill=fill)

def ellipse(d, cx, cy, rx, ry, fill=None, outline=None, width=1):
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=fill, outline=outline, width=max(1, int(width)))

def draw_eye(d, w, h):
    W_, H_ = w * SS, h * SS
    cx, cy = W_ / 2, H_ / 2
    lw = max(SS, W_ * 0.05)
    # almond = intersection of two circles, approximate with a polygon
    pts = []
    for i in range(41):
        t = -1 + 2 * i / 40
        pts.append((cx + t * W_ * 0.48, cy - (1 - t * t) * H_ * 0.40))
    for i in range(41):
        t = 1 - 2 * i / 40
        pts.append((cx + t * W_ * 0.48, cy + (1 - t * t) * H_ * 0.40))
    d.polygon(pts, fill=BLACK)
    d.line(pts + [pts[0]], fill=BRI, width=int(lw))
    ellipse(d, cx, cy, H_ * 0.30, H_ * 0.30, fill=DIM, outline=MID, width=lw * 0.9)
    # spiral iris
    for k in range(3):
        a0 = k * 2 * math.pi / 3
        sp = [(cx + (H_ * 0.06 + H_ * 0.2 * t) * math.cos(a0 + 3 * t), cy + (H_ * 0.06 + H_ * 0.2 * t) * math.sin(a0 + 3 * t)) for t in np.linspace(0, 1, 12)]
        d.line(sp, fill=MID, width=int(lw * 0.6))
    ellipse(d, cx, cy, H_ * 0.11, H_ * 0.11, fill=BLACK)
    ellipse(d, cx - H_ * 0.10, cy - H_ * 0.10, H_ * 0.06, H_ * 0.06, fill=BRI)
    for i in range(7):
        t = -0.75 + 1.5 * i / 6
        x0, y0 = cx + t * W_ * 0.48, cy - (1 - t * t) * H_ * 0.40
        d.line([(x0, y0), (x0 + t * W_ * 0.05, y0 - H_ * 0.10)], fill=BRI, width=int(lw * 0.8))

def draw_clock(d, w, h):
    W_, H_ = w * SS, h * SS
    cx, cy, r = W_ / 2, H_ * 0.54, W_ * 0.40
    lw = max(SS, W_ * 0.06)
    # bells and legs
    for s in (-1, 1):
        ellipse(d, cx + s * r * 0.72, cy - r * 0.95, r * 0.32, r * 0.24, fill=MID, outline=BLACK, width=lw * 0.5)
        d.line([(cx + s * r * 0.55, cy + r * 0.8), (cx + s * r * 0.8, cy + r * 1.1)], fill=MID, width=int(lw))
    ellipse(d, cx, cy, r + lw * 0.6, r + lw * 0.6, fill=BLACK)
    ellipse(d, cx, cy, r, r, fill=BLACK, outline=BRI, width=lw)
    ellipse(d, cx, cy, r * 0.78, r * 0.78, outline=DIM, width=lw * 0.4)
    for i in range(12):
        a = i * math.pi / 6
        r0 = r * (0.70 if i % 3 == 0 else 0.78)
        d.line([(cx + r0 * math.sin(a), cy - r0 * math.cos(a)), (cx + r * 0.88 * math.sin(a), cy - r * 0.88 * math.cos(a))], fill=BRI, width=int(lw * 0.6))
    # 11:59
    a_h, a_m = (11 + 59 / 60) / 12 * 2 * math.pi, 59 / 60 * 2 * math.pi
    d.line([(cx, cy), (cx + r * 0.45 * math.sin(a_h), cy - r * 0.45 * math.cos(a_h))], fill=MID, width=int(lw * 1.1))
    d.line([(cx, cy), (cx + r * 0.72 * math.sin(a_m), cy - r * 0.72 * math.cos(a_m))], fill=BRI, width=int(lw * 0.7))
    ellipse(d, cx, cy, lw * 0.7, lw * 0.7, fill=BRI)

def text_bitmap(s):
    gl = [glyph(c) for c in s]
    w = 8 * len(gl)
    bm = np.zeros((8, w), dtype=np.int32)
    for i, g in enumerate(gl):
        for y in range(8):
            for x in range(8):
                if g[y] & (0x80 >> x):
                    bm[y, i * 8 + x] = 1
    return bm

def draw_bitmap_text(d, w, h, s, chrome=True, outline=True):
    bm = text_bitmap(s)
    bh, bw = bm.shape
    W_, H_ = w * SS, h * SS
    sc = min(W_ / (bw + 2), H_ / (bh + 2))
    ox, oy = (W_ - bw * sc) / 2, (H_ - bh * sc) / 2
    pad = sc * 0.55 if outline else 0
    for y in range(bh):
        for x in range(bw):
            if bm[y, x]:
                rect(d, ox + x * sc - pad, oy + y * sc - pad, ox + (x + 1) * sc + pad - 1, oy + (y + 1) * sc + pad - 1, BLACK)
    for y in range(bh):
        for x in range(bw):
            if bm[y, x]:
                v = BRI if (not chrome or y < 4) else MID
                if chrome and y == 4: v = DIM if x % 2 else MID
                rect(d, ox + x * sc, oy + y * sc, ox + (x + 1) * sc - 1, oy + (y + 1) * sc - 1, v)

def draw_emc2(d, w, h):
    draw_bitmap_text(d, w, h, "E=mc²", chrome=True)

def draw_keyside(d, w, h):
    W_, H_ = w * SS, h * SS
    lw = max(SS, H_ * 0.10)
    cy = H_ * 0.45
    br = H_ * 0.36
    bx = br + lw
    # outline pass then colour pass
    for col, extra in ((BLACK, lw * 0.6), (None, 0)):
        c_ring = BLACK if col else BRI
        c_shaft = BLACK if col else MID
        ellipse(d, bx, cy, br + extra, br + extra, outline=c_ring, width=lw * 1.3 + 2 * extra)
        d.rectangle([bx + br - extra, cy - lw * 0.55 - extra, W_ * 0.96 + extra, cy + lw * 0.55 + extra], fill=c_shaft)
        for tx in (0.78, 0.90):
            d.rectangle([W_ * tx - extra, cy - extra, W_ * tx + lw * 1.1 + extra, cy + H_ * 0.42 + extra], fill=c_shaft)
    ellipse(d, bx, cy, br * 0.45, br * 0.45, outline=MID, width=lw * 0.4)
    d.rectangle([bx + br, cy - lw * 0.55, W_ * 0.96, cy - lw * 0.1], fill=BRI)

def make_draw_bow(angle_deg):
    def draw_bow(d, w, h):
        W_, H_ = w * SS, h * SS
        cx, cy = W_ / 2, H_ / 2
        lw = max(SS, W_ * 0.09)
        a = math.radians(angle_deg)
        def rot(px, py):
            return (cx + px * math.cos(a) - py * math.sin(a), cy + px * math.sin(a) + py * math.cos(a))
        # elongated looped bow, long axis vertical at 0 degrees
        for col, wd in ((BLACK, lw * 2.2), (BRI, lw)):
            pts = [rot(W_ * 0.22 * math.cos(t), H_ * 0.44 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 48)]
            d.line(pts, fill=col, width=int(wd))
        for col, wd in ((BLACK, lw * 1.6), (MID, lw * 0.6)):
            pts = [rot(W_ * 0.09 * math.cos(t), H_ * 0.20 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 32)]
            d.line(pts, fill=col, width=int(wd))
        c = rot(0, 0)
        ellipse(d, c[0], c[1], lw * 0.9, lw * 0.9, fill=BRI)
    return draw_bow

def make_draw_ring(col):
    def draw_ring(d, w, h):
        W_, H_ = w * SS, h * SS
        cx, cy, r = W_ / 2, H_ / 2, W_ * 0.38
        lw = max(SS, W_ * 0.07)
        ellipse(d, cx, cy, r, r, outline=BLACK, width=lw * 2.4)
        ellipse(d, cx, cy, r, r, outline=col, width=lw)
        for i in range(4):
            a = i * math.pi / 2 + math.pi / 4
            d.line([(cx + r * 0.8 * math.cos(a), cy + r * 0.8 * math.sin(a)), (cx + r * 1.25 * math.cos(a), cy + r * 1.25 * math.sin(a))], fill=col, width=int(lw))
    return draw_ring

def make_draw_glyph(ch):
    def f(d, w, h):
        draw_bitmap_text(d, w, h, ch, chrome=True)
    return f

def draw_arrow(d, w, h):
    W_, H_ = w * SS, h * SS
    d.polygon([(W_ * 0.15, H_ * 0.1), (W_ * 0.9, H_ * 0.5), (W_ * 0.15, H_ * 0.9)], fill=BLACK)
    d.polygon([(W_ * 0.25, H_ * 0.22), (W_ * 0.78, H_ * 0.5), (W_ * 0.25, H_ * 0.78)], fill=BRI)

# (name, draw function, aspect w/h, size indices to generate)
ALL = list(range(16))
GLYPH_SIZES = list(range(4, 13))
OBJECTS = [
    ("EYE", draw_eye, 1.55, ALL),
    ("CLOCK", draw_clock, 1.0, ALL),
    ("EMC2", draw_emc2, 2.7, ALL),
    ("KEY", draw_keyside, 2.3, ALL),
    ("BOW0", make_draw_bow(0), 1.0, [8, 9, 10, 11]),
    ("BOW1", make_draw_bow(30), 1.0, [8, 9, 10, 11]),
    ("BOW2", make_draw_bow(60), 1.0, [8, 9, 10, 11]),
    ("BOW3", make_draw_bow(90), 1.0, [8, 9, 10, 11]),
    ("RING", make_draw_ring(MID), 1.0, [9, 10, 11, 12]),
    ("RINGHOT", make_draw_ring(BRI), 1.0, [9, 10, 11, 12]),
    ("ARROW", draw_arrow, 1.0, [3, 4, 5, 6]),
]
for ch in "5DZONETH123":
    OBJECTS.append(("G_" + ch, make_draw_glyph(ch), 1.0, GLYPH_SIZES))

def sprite_dims(aspect, idx):
    m = SIZES[idx]
    if aspect >= 1:
        return m, max(4, int(round(m / aspect)))
    return max(4, int(round(m * aspect))), m

def encode_sprite(shade):
    """rows of spans: skip, count, data[count] ... 0xFF"""
    h, w = shade.shape
    out = bytearray()
    for y in range(h):
        x = 0
        row = shade[y]
        pos = 0
        while x < w:
            if row[x] == 0:
                x += 1
                continue
            start = x
            while x < w and row[x] != 0 and x - start < 250:
                x += 1
            skip = start - pos
            while skip > 254:   # never happens at our sizes
                out += bytes([254, 0]); skip -= 254
            out += bytes([skip, x - start])
            out += bytes(int(v) * 0x11 for v in row[start:x])
            pos = x
        out.append(0xFF)
    return bytes(out)

# ---------------------------------------------------------------------------
def main():
    persp_t, size_t, dl_t, dr_t, shade_t, sin_t = depth_tables()

    # backdrops
    bd_files = []
    previews = []
    for i, (name, fn) in enumerate(BACKDROPS):
        L, R = fn()
        buf = combine(L, R)
        fn_ = os.path.join(OUT, "bd_%s.bin" % name.lower())
        buf.tofile(fn_)
        bd_files.append(fn_)
        previews.append(Image.fromarray(render_rgb(buf, 0)))
        previews.append(Image.fromarray(render_rgb(buf, 4)))
    sheet = Image.new("RGB", (W * 2, H * len(BACKDROPS)))
    for i, im in enumerate(previews):
        sheet.paste(im, ((i % 2) * W, (i // 2) * H))
    sheet = sheet.resize((W * 4, H * 2 * len(BACKDROPS)), Image.NEAREST)
    sheet.save(os.path.join(OUT, "preview_backdrops.png"))

    # sprites, packed into 8K pages that are mapped at 0x2000 when drawn
    SPRITE_PAGES = list(range(16, 32)) + list(range(74, 96))
    pages = []          # list of bytearrays
    table = bytearray()
    names = []
    sheet_imgs = []
    cur = bytearray()
    for (name, fn, aspect, idxs) in OBJECTS:
        names.append(name)
        entries = {}
        for idx in idxs:
            w, h = sprite_dims(aspect, idx)
            img, d = ss_canvas(w, h)
            fn(d, w, h)
            shade = downsample(img, w, h)
            data = encode_sprite(shade)
            if len(cur) + len(data) > 8192:
                pages.append(cur); cur = bytearray()
            entries[idx] = (len(pages), 0x2000 + len(cur), w, h)
            cur += data
            if idx == max(idxs):
                sheet_imgs.append((name, shade))
        for idx in range(16):
            near = min(idxs, key=lambda k: abs(k - idx))
            pg, addr, w, h = entries[near]
            table += struct.pack("<BHBB", SPRITE_PAGES[pg], addr, w, h)
    if cur:
        pages.append(cur)
    if len(pages) > len(SPRITE_PAGES):
        sys.exit("too many sprite pages: %d" % len(pages))
    with open(os.path.join(OUT, "sprites.bin"), "wb") as f:
        for p in pages:
            f.write(bytes(p) + bytes(8192 - len(p)))

    # sprite contact sheet (preview, stereo-free)
    lev = {0: (0, 0, 40), 11: (0, 0, 0), 13: (70, 70, 70), 14: (140, 140, 140), 15: (255, 255, 255)}
    tw = sum(s.shape[1] + 4 for _, s in sheet_imgs)
    th = max(s.shape[0] for _, s in sheet_imgs)
    cs = Image.new("RGB", (tw, th), (0, 0, 60))
    x = 0
    for _, s in sheet_imgs:
        im = Image.new("RGB", (s.shape[1], s.shape[0]))
        im.putdata([lev.get(int(v), (255, 0, 255)) for v in s.flatten()])
        cs.paste(im, (x, 0)); x += s.shape[1] + 4
    cs.resize((tw * 3, th * 3), Image.NEAREST).save(os.path.join(OUT, "preview_sprites.png"))

    # font
    fontbin = bytes(b for g in FONT for b in g)

    # tables binary blob
    with open(os.path.join(OUT, "tables.bin"), "wb") as f:
        f.write(persp_t + size_t + dl_t + dr_t + shade_t + sin_t)
    with open(os.path.join(OUT, "font.bin"), "wb") as f:
        f.write(fontbin)
    with open(os.path.join(OUT, "sprtab.bin"), "wb") as f:
        f.write(table)

    # assembler include with constants and bank layout
    lines = ["; generated by tools/gen_assets.py -- do not edit", ""]
    lines.append("CX equ %d" % CX)
    lines.append("CY equ %d" % CY)
    lines.append("NPH equ %d" % NPH)
    for i, (name, _, _, _) in enumerate(OBJECTS):
        lines.append("SPR_%s equ %d" % (name, i))
    lines.append("NUM_SPRITES equ %d" % len(OBJECTS))
    for i, (name, _) in enumerate(BACKDROPS):
        lines.append("BD_%s equ %d" % (name, i))
    lines.append("NUM_BACKDROPS equ %d" % len(BACKDROPS))
    lines.append("")
    lines.append("wave_tab: db %s" % ",".join(str(v) for v in WAVE + WAVE))
    lines.append("fixed_lev: db %s" % ",".join(str(v) for v in LEVELS_FIXED))
    lines.append("scale_tab: db %s" % ",".join(str(v * b // 7) for b in range(8) for v in range(8)))
    lines.append("")
    # data pages
    lines.append("; ---- backdrop pages (6 x 8K each, from page 50) ----")
    for i, fn_ in enumerate(bd_files):
        for p in range(6):
            lines.append("    MMU 0 e, %d" % (50 + i * 6 + p))
            lines.append("    ORG 0x0000")
            lines.append('    INCBIN "%s", %d, 8192' % (os.path.relpath(fn_, OUT), p * 8192))
    lines.append("; ---- sprite pages ----")
    for i in range(len(pages)):
        lines.append("    MMU 0 e, %d" % SPRITE_PAGES[i])
        lines.append("    ORG 0x0000")
        lines.append('    INCBIN "sprites.bin", %d, 8192' % (i * 8192))
    with open(os.path.join(OUT, "assets_banks.asm"), "w") as f:
        f.write("\n".join(lines[lines.index("; ---- backdrop pages (6 x 8K each, from page 50) ----"):]) + "\n")
    with open(os.path.join(OUT, "assets.inc"), "w") as f:
        f.write("\n".join(lines[:lines.index("; ---- backdrop pages (6 x 8K each, from page 50) ----")]) + "\n")
    print("sprites: %d objects, %d pages (%d bytes)" % (len(OBJECTS), len(pages), sum(len(p) for p in pages)))

if __name__ == "__main__":
    main()
