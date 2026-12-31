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
import json, math, os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "build")
os.makedirs(OUT, exist_ok=True)
TITLE_FONT = os.path.join(ROOT, "tools", "fonts", "Bangers-Regular.ttf")   # SIL OFL 1.1
CRAWL_FONT = os.path.join(ROOT, "tools", "fonts", "Inter-Bold.otf")        # SIL OFL 1.1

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

def draw_arrow(d, w, h):
    W_, H_ = w * SS, h * SS
    d.polygon([(W_ * 0.15, H_ * 0.1), (W_ * 0.9, H_ * 0.5), (W_ * 0.15, H_ * 0.9)], fill=BLACK)
    d.polygon([(W_ * 0.25, H_ * 0.22), (W_ * 0.78, H_ * 0.5), (W_ * 0.25, H_ * 0.78)], fill=BRI)

# ---------------------------------------------------------------------------
# title font: comic-caption glyph sprites (Bangers), white face with a grey
# lower half, black outline and a grey 3D extrusion down and to the right.
# Drawn as stereo sprites, so the backdrop shows through around every letter.
TCHARS = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789':,.!?-=()&/\u00b2\u00b3"
TNAMES = {" ": "SPACE", "'": "APOS", ":": "COLON", ",": "COMMA", ".": "DOT", "!": "EXCL", "?": "QUEST",
          "-": "DASH", "=": "EQ", "(": "LPAR", ")": "RPAR", "&": "AMP", "/": "SLASH", "\u00b2": "SQ", "\u00b3": "CUBE"}
T_SIZES = list(range(4, 10))            # 14..30 px: every glyph
T_BIG = "5DZONETHE123"                  # logo, THE END and choice digits: 2..12
T_BIG_SIZES = list(range(2, 13))

def dilate(m):
    o = m.copy()
    o[1:, :] |= m[:-1, :]; o[:-1, :] |= m[1:, :]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    o[1:, 1:] |= m[:-1, :-1]; o[1:, :-1] |= m[:-1, 1:]; o[:-1, 1:] |= m[1:, :-1]; o[:-1, :-1] |= m[1:, 1:]
    return o

def shifted(m, dx, dy):
    o = np.zeros_like(m)
    h, w = m.shape
    o[dy:, dx:] = m[:h - dy, :w - dx]
    return o

_tf = {}
def tfont(px):
    if px not in _tf:
        _tf[px] = ImageFont.truetype(TITLE_FONT, px)
    return _tf[px]

def title_text(text, H):
    """Render a string in the title style. Returns (nibbles HxW, advance).
    Column 0 is one pixel left of the pen (room for the outline)."""
    ext = 1 if H < 20 else 2
    cap = H - 2 - ext
    fs = cap * SS * 100 / 75.0                      # Bangers cap height = 0.75 em
    pieces, adv = [], 0.0
    for ch in text:
        sup = ch in "\u00b2\u00b3"
        base = {"\u00b2": "2", "\u00b3": "3"}.get(ch, ch)
        f = tfont(int(round(fs * (0.55 if sup else 1.0))))
        pieces.append((adv, base, f))
        # tracking: room for the outline and extrusion, so no letter clips its neighbour
        adv += (f.getlength(base) / SS + (1.5 if H < 20 else 2.0 + H / 30.0)) if ch != " " else H * 0.30
    W = int(adv + 6 + ext)
    img = Image.new("L", (W * SS, H * SS), 0)
    d = ImageDraw.Draw(img)
    for (x, base, f) in pieces:
        if base != " ":
            d.text(((1 + x) * SS, SS - 15 * f.size / 100.0), base, font=f, fill=255)
    a = np.array(img).reshape(H, SS, W, SS).mean(axis=(1, 3)) / 255.0
    F = a >= 0.42
    O1 = dilate(F)
    X = np.zeros_like(F)
    for k in range(1, ext + 1):
        X |= shifted(O1, k, k)
    X &= ~O1
    out = np.zeros((H, W), dtype=np.int32)
    if H >= 22:
        allm = O1 | X
        out[dilate(allm) & ~allm] = OVL
    out[X] = DIM
    out[O1] = OVL
    face = np.where(np.arange(H)[:, None] < 1 + cap * 0.55, BRI, MID) * np.ones((1, W), dtype=np.int32)
    out[F] = face[F]
    cols = np.nonzero(out.any(axis=0))[0]
    out = out[:, :(cols[-1] + 1) if len(cols) else 1]
    return out, adv

def raw_title_glyph(ch):
    def f(idx):
        if ch == " ":
            return np.zeros((SIZES[idx], 1), dtype=np.int32)
        return title_text(ch, SIZES[idx])[0]
    return f

def raw_emc2(idx):
    w, h = sprite_dims(2.7, idx)
    H = max(6, h + 2)
    while True:
        img, _ = title_text("E=MC\u00b2", H)
        if img.shape[1] <= w or H <= 6:
            break
        H -= 1
    out = np.zeros((max(h, img.shape[0]), max(w, img.shape[1])), dtype=np.int32)
    y0 = (out.shape[0] - img.shape[0]) // 2
    x0 = (out.shape[1] - img.shape[1]) // 2
    out[y0:y0 + img.shape[0], x0:x0 + img.shape[1]] = img
    return out

# (name, draw function or ("raw", f(idx)), aspect w/h, size indices to generate)
ALL = list(range(16))
OBJECTS = [
    ("EYE", draw_eye, 1.55, ALL),
    ("CLOCK", draw_clock, 1.0, ALL),
    ("EMC2", ("raw", raw_emc2), 2.7, ALL),
    ("KEY", draw_keyside, 2.3, ALL),
    ("BOW0", make_draw_bow(0), 1.0, [8, 9, 10, 11]),
    ("BOW1", make_draw_bow(30), 1.0, [8, 9, 10, 11]),
    ("BOW2", make_draw_bow(60), 1.0, [8, 9, 10, 11]),
    ("BOW3", make_draw_bow(90), 1.0, [8, 9, 10, 11]),
    ("RING", make_draw_ring(MID), 1.0, [9, 10, 11, 12]),
    ("RINGHOT", make_draw_ring(BRI), 1.0, [9, 10, 11, 12]),
    ("ARROW", draw_arrow, 1.0, [3, 4, 5, 6]),
]
SPR_T0 = len(OBJECTS)
for ch in TCHARS:
    OBJECTS.append(("T_" + TNAMES.get(ch, ch), ("raw", raw_title_glyph(ch)), 1.0,
                    T_BIG_SIZES if ch in T_BIG else T_SIZES))

# ---------------------------------------------------------------------------
# crawl font (Inter Bold): run-length glyphs at cap heights 2..10 for the
# perspective text crawl.  Glyph record: [yoff][nrows] then, per row,
# (x, len) pairs ending in 0xFF.  x is relative to one pixel left of the pen.
CR_CAPS = list(range(2, 11))
CR_CHARS = [chr(c) for c in range(32, 127)]
def cr_box(cap):
    asc = cap + 1                                   # one row above the caps for b, d, l
    return asc, asc + int(math.ceil(cap * 0.3))     # baseline row, line-box height

def crawl_glyph(ch, cap):
    base, LH = cr_box(cap)
    fs = cap / 0.727                                # Inter cap height = 0.727 em
    if cap <= 6:                                    # hinted 1-bit rendering for tiny sizes
        f = ImageFont.truetype(CRAWL_FONT, max(4, int(round(fs))))
        adv = int(round(f.getlength(ch)))
        W = adv + 4
        im = Image.new("1", (W, LH), 0)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        d.text((1, base), ch, font=f, fill=1, anchor="ls")
        bm = np.array(im).astype(bool)
    else:
        S8 = 8
        f = ImageFont.truetype(CRAWL_FONT, int(round(fs * S8)))
        adv = int(round(f.getlength(ch) / S8))
        W = adv + 4
        im = Image.new("L", (W * S8, LH * S8), 0)
        d = ImageDraw.Draw(im)
        d.text((S8, base * S8), ch, font=f, fill=255, anchor="ls")
        bm = np.array(im).reshape(LH, S8, W, S8).mean(axis=(1, 3)) >= 0.40 * 255
    rows = np.nonzero(bm.any(axis=1))[0]
    if len(rows) == 0:
        return bytes([0, 0]), adv, bm
    r0, r1 = rows[0], rows[-1] + 1
    out = bytearray([r0, r1 - r0])
    for y in range(r0, r1):
        x = 0
        while x < W:
            if not bm[y, x]:
                x += 1
                continue
            x1 = x
            while x1 < W and bm[y, x1]:
                x1 += 1
            out += bytes([x, x1 - x])
            x = x1
        out.append(0xFF)
    return bytes(out), adv, bm

# crawl plane: line top y, size, disparity and shade for each distance u.
# Letters shrink as D/(D+u); the line spacing on screen shrinks the same way
# (y = 192 - K ln((D+u)/D)), so lines never overlap as they recede.
CR_D = 60.0           # perspective distance (u units)
CR_K = 100.0          # vertical scale of the plane
CR_PITCH = 10         # u between lines
CR_CAPMAX = 10        # cap height at the bottom edge
CR_DNEAR, CR_DFAR = 4.0, -6.0
def crawl_tables():
    ty, ts, tl, tr, tsh = [], [], [], [], []
    for u in range(256):
        sc = CR_D / (CR_D + u)
        y = int(round(192 - CR_K * math.log((CR_D + u) / CR_D)))
        cap = CR_CAPMAX * sc
        sz = 0xFF if cap < 2.5 else min(int(round(cap)) - CR_CAPS[0], len(CR_CAPS) - 1)
        d = CR_DFAR + (CR_DNEAR - CR_DFAR) * sc
        dl = int(math.floor(d / 2 + 0.5))
        dr = dl - int(round(d))
        ty.append(max(0, min(255, y))); ts.append(sz); tl.append(dl & 255); tr.append(dr & 255)
        tsh.append((BRI if sc >= 0.5 else MID if sc >= 0.33 else DIM) * 0x11)
    return bytes(ty + ts + tl + tr + tsh)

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
    sheet_imgs = []
    cur = bytearray()
    shapes = {}
    for (name, fn, aspect, idxs) in OBJECTS:
        entries = {}
        for idx in idxs:
            if isinstance(fn, tuple):
                shade = fn[1](idx)
                h, w = shade.shape
            else:
                w, h = sprite_dims(aspect, idx)
                img, d = ss_canvas(w, h)
                fn(d, w, h)
                shade = downsample(img, w, h)
            shapes[(name, idx)] = shade
            data = encode_sprite(shade)
            if len(cur) + len(data) > 8192:
                pages.append(cur); cur = bytearray()
            entries[idx] = (len(pages), 0x2000 + len(cur), w, h)
            cur += data
            if idx == max(idxs) and not name.startswith("T_"):
                sheet_imgs.append((name, shade))
        for idx in range(16):
            near = min(idxs, key=lambda k: abs(k - idx))
            pg, addr, w, h = entries[near]
            table += struct.pack("<BHBB", SPRITE_PAGES[pg], addr, w, h)
    if cur:
        pages.append(cur)
    n_spr_pages = len(pages)

    # title font advances: tadv[glyph*16 + size]
    tadv = bytearray()
    tmetrics = {}
    for gi, ch in enumerate(TCHARS):
        idxs = T_BIG_SIZES if ch in T_BIG else T_SIZES
        row = []
        for idx in range(16):
            near = min(idxs, key=lambda k: abs(k - idx))
            a = title_text(ch, SIZES[near])[1] if ch != " " else SIZES[near] * 0.26
            row.append(int(round(a)))
        tadv += bytes(row)
        tmetrics[ch] = row

    # crawl font, in pages of its own after the sprites
    cdir, cadv, cmetrics = bytearray(), bytearray(), []
    ccur = bytearray()
    cpages = []
    crawl_bms = {}
    for si, cap in enumerate(CR_CAPS):
        row = []
        for ch in CR_CHARS:
            data, adv, bm = crawl_glyph(ch, cap)
            crawl_bms[(ch, cap)] = bm
            if len(ccur) + len(data) > 8192:
                cpages.append(ccur); ccur = bytearray()
            pg = SPRITE_PAGES[n_spr_pages + len(cpages)]
            cdir += struct.pack("<BH", pg, 0x2000 + len(ccur))
            ccur += data
            cadv.append(adv)
            row.append(adv)
        cmetrics.append(row)
    if ccur:
        cpages.append(ccur)
    pages += cpages
    if len(pages) > len(SPRITE_PAGES):
        sys.exit("too many sprite pages: %d" % len(pages))
    with open(os.path.join(OUT, "sprites.bin"), "wb") as f:
        for p in pages:
            f.write(bytes(p) + bytes(8192 - len(p)))
    with open(os.path.join(OUT, "crawl_dir.bin"), "wb") as f:
        f.write(cdir)
    with open(os.path.join(OUT, "crawl_adv.bin"), "wb") as f:
        f.write(cadv)
    ctab = crawl_tables()
    with open(os.path.join(OUT, "crawl_tab.bin"), "wb") as f:
        f.write(ctab)
    with open(os.path.join(OUT, "tadv.bin"), "wb") as f:
        f.write(tadv)
    cr_umax = ctab[256:512].index(0xFF)
    with open(os.path.join(OUT, "metrics.json"), "w", encoding="utf-8") as metrics:
        json.dump({"sizes": SIZES, "tchars": TCHARS, "tadv": tmetrics, "crawl_caps": CR_CAPS,
                   "crawl_adv": cmetrics, "crawl_umax": cr_umax, "crawl_pitch": CR_PITCH},
                  metrics, ensure_ascii=False)

    # sprite contact sheet (preview, stereo-free)
    lev = {0: (0, 0, 40), 11: (0, 0, 0), 12: (0, 0, 0), 13: (70, 70, 70), 14: (140, 140, 140), 15: (255, 255, 255)}
    def to_img(a):
        im = Image.new("RGB", (a.shape[1], a.shape[0]))
        im.putdata([lev.get(int(v), (255, 0, 255)) for v in a.flatten()])
        return im
    tw = sum(s.shape[1] + 4 for _, s in sheet_imgs)
    th = max(s.shape[0] for _, s in sheet_imgs)
    cs = Image.new("RGB", (tw, th), (0, 0, 60))
    x = 0
    for _, s in sheet_imgs:
        cs.paste(to_img(s), (x, 0)); x += s.shape[1] + 4
    cs.resize((tw * 3, th * 3), Image.NEAREST).save(os.path.join(OUT, "preview_sprites.png"))
    # title font and crawl font samples
    rows = [title_text("5D ZONE", SIZES[12])[0], title_text("SEASON FOUR: THE KEY", SIZES[9])[0],
            title_text("E = MC\u00b2  (1, 2 OR 3?)", SIZES[6])[0], title_text("PRESS SPACE TO ENTER", SIZES[4])[0]]
    sw, sh = max(r.shape[1] for r in rows) + 8, sum(r.shape[0] + 4 for r in rows) + 4
    ts = Image.new("RGB", (sw, sh), (0, 0, 60)); y = 4
    for r in rows:
        ts.paste(to_img(r), (4, y)); y += r.shape[0] + 4
    ts.resize((sw * 3, sh * 3), Image.NEAREST).save(os.path.join(OUT, "preview_titlefont.png"))
    sample = "Picture, if you will, a small black computer."
    crows = []
    for cap in reversed(CR_CAPS):
        bms = [crawl_bms[(ch, cap)] for ch in sample]
        advs = [cmetrics[CR_CAPS.index(cap)][ord(ch) - 32] for ch in sample]
        wtot = sum(advs) + 4
        lh = bms[0].shape[0]
        a = np.zeros((lh, wtot), dtype=np.int32); px = 0
        for bm, ad in zip(bms, advs):
            ww = min(bm.shape[1], wtot - px)
            a[:, px:px + ww][bm[:, :ww]] = BRI
            px += ad
        crows.append(a)
    sw, sh = max(r.shape[1] for r in crows) + 8, sum(r.shape[0] + 3 for r in crows) + 4
    ts = Image.new("RGB", (sw, sh), (0, 0, 60)); y = 4
    for r in crows:
        ts.paste(to_img(r), (4, y)); y += r.shape[0] + 3
    ts.resize((sw * 3, sh * 3), Image.NEAREST).save(os.path.join(OUT, "preview_crawlfont.png"))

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
    lines.append("SPR_T0 equ %d" % SPR_T0)
    for gi, ch in enumerate(TCHARS):
        lines.append("TG_%s equ %d" % (TNAMES.get(ch, ch), gi))
    lines.append("NUM_TG equ %d" % len(TCHARS))
    lines.append("CR_NS equ %d" % len(CR_CAPS))
    lines.append("CR_PITCH equ %d" % CR_PITCH)
    lines.append("CR_UMAX equ %d" % cr_umax)
    lines.append("t_hgt: db %s" % ",".join(str(v) for v in SIZES))
    lines.append("cr_lh: db %s" % ",".join(str(cr_box(c)[1]) for c in CR_CAPS))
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
    with open(os.path.join(OUT, "assets_banks.asm"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines[lines.index("; ---- backdrop pages (6 x 8K each, from page 50) ----"):]) + "\n")
    with open(os.path.join(OUT, "assets.inc"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines[:lines.index("; ---- backdrop pages (6 x 8K each, from page 50) ----")]) + "\n")
    print("sprites: %d objects, %d sprite pages + %d crawl-font pages (%d bytes)" % (
        len(OBJECTS), n_spr_pages, len(cpages), sum(len(p) for p in pages)))

if __name__ == "__main__":
    main()
