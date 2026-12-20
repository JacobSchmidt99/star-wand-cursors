#!/usr/bin/env python3
"""Maika's Star Wand cursor pack generator. Requires Pillow."""
import io, math, os, struct, zipfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = os.path.dirname(os.path.abspath(__file__))
SS = 1024            # supersample canvas
MASTER = 256         # master render size
K = SS / MASTER

# Palette
STAR_HI, STAR_LO = (255, 228, 94), (255, 200, 61)
STAR_OUT = (224, 168, 12)
STAR_GLOW = (255, 214, 80)
HANDLE, HANDLE_HI, HANDLE_SH = (137, 207, 240), (214, 240, 255), (92, 160, 205)
HANDLE_OUT = (58, 111, 160)
GOLD, GOLD_HI, GOLD_OUT = (255, 196, 70), (255, 236, 160), (176, 120, 20)
PINK, PINK_LT, PINK_HOT = (255, 119, 183), (255, 179, 217), (255, 77, 158)
PINK_OUT = (196, 58, 128)
WHITE = (255, 255, 255)

# ---------- geometry helpers ----------
def star_pts(cx, cy, R, ratio=0.46, rot=-135.0, n=5):
    pts = []
    for i in range(2 * n):
        a = math.radians(rot + i * 180.0 / n)
        r = R if i % 2 == 0 else R * ratio
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def sparkle_pts(cx, cy, R, waist=0.30, rot=-90.0):
    pts = []
    for i in range(8):
        a = math.radians(rot + i * 45.0)
        r = R if i % 2 == 0 else R * waist
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def scale_poly(pts, cx, cy, s):
    return [(cx + (x - cx) * s, cy + (y - cy) * s) for x, y in pts]

class Canvas:
    """Draws in 256-unit coordinates onto the SS canvas."""
    def __init__(self):
        self.img = Image.new("RGBA", (SS, SS), (0, 0, 0, 0))
    def d(self):
        return ImageDraw.Draw(self.img)
    def layer(self):
        return Image.new("RGBA", (SS, SS), (0, 0, 0, 0))

S = lambda v: v * K

def outlined_poly(cv, pts, fill, outline, ow):
    d = cv.d()
    p = [(S(x), S(y)) for x, y in pts]
    d.polygon(p, fill=fill + (255,))
    d.line(p + [p[0]], fill=outline + (255,), width=int(S(ow)), joint="curve")
    for x, y in p:  # round the joins
        r = S(ow) / 2
        d.ellipse([x - r, y - r, x + r, y + r], fill=outline + (255,))
    # re-fill interior so round joins don't eat into the shape
    inset = scale_poly(pts, sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts), 1.0)
    d.polygon(p, fill=fill + (255,))

def gradient_poly(cv, pts, c_top, c_bot):
    mask = Image.new("L", (SS, SS), 0)
    ImageDraw.Draw(mask).polygon([(S(x), S(y)) for x, y in pts], fill=255)
    ys = [y for _, y in pts]; y0, y1 = S(min(ys)), S(max(ys))
    g = Image.new("RGBA", (SS, SS))
    gd = ImageDraw.Draw(g)
    for y in range(SS):
        t = min(1, max(0, (y - y0) / max(1, y1 - y0)))
        gd.line([(0, y), (SS, y)], fill=lerp(c_top, c_bot, t) + (255,))
    cv.img.paste(g, (0, 0), mask)

def glow(cv, pts_list, color, radius, alpha):
    g = cv.layer()
    gd = ImageDraw.Draw(g)
    for pts in pts_list:
        gd.polygon([(S(x), S(y)) for x, y in pts], fill=color + (alpha,))
    g = g.filter(ImageFilter.GaussianBlur(S(radius)))
    cv.img = Image.alpha_composite(cv.img, g)

# ---------- sparkles ----------
def draw_sparkle(cv, x, y, size, color=PINK, glow_on=True):
    if size <= 0.3:
        return
    if glow_on:
        glow(cv, [sparkle_pts(x, y, size * 1.5)], PINK_LT, size * 0.5, 170)
    outlined_poly(cv, sparkle_pts(x, y, size), color, PINK_OUT, max(1.2, size * 0.16))
    if size > 6:
        d = cv.d(); r = S(size * 0.16)
        d.ellipse([S(x) - r, S(y) - r, S(x) + r, S(y) + r], fill=WHITE + (230,))

def draw_dot(cv, x, y, r, color=PINK_LT):
    if r <= 0.3:
        return
    glow(cv, [[(x + r * 1.8 * math.cos(t), y + r * 1.8 * math.sin(t)) for t in [i * math.pi / 8 for i in range(16)]]], PINK_LT, r * 0.8, 150)
    d = cv.d()
    R = S(r)
    d.ellipse([S(x) - R, S(y) - R, S(x) + R, S(y) + R], fill=color + (255,), outline=PINK_OUT + (255,), width=max(1, int(S(r * 0.3))))
    rr = R * 0.35
    d.ellipse([S(x) - R * 0.35 - rr, S(y) - R * 0.35 - rr, S(x) - R * 0.35 + rr, S(y) - R * 0.35 + rr], fill=WHITE + (230,))

# ---------- the wand ----------
# Star: tip toward top-left
STAR_C = (86.0, 86.0)
STAR_R = 62.0
TIP = (STAR_C[0] - STAR_R * math.cos(math.radians(45)), STAR_C[1] - STAR_R * math.sin(math.radians(45)))
U = (math.cos(math.radians(45)), math.sin(math.radians(45)))   # handle direction (down-right)
N = (-U[1], U[0])                                              # perpendicular

def along(dist, off=0.0):
    return (STAR_C[0] + U[0] * dist + N[0] * off, STAR_C[1] + U[1] * dist + N[1] * off)

def draw_handle(cv):
    w = 13.0
    start, end = 40.0, 196.0
    a, b = along(start), along(end)
    # outline capsule
    d = cv.d()
    ow = 4.0
    for extra, col in ((ow, HANDLE_OUT), (0, HANDLE)):
        ww = S(w + extra)
        d.line([S(a[0]), S(a[1]), S(b[0]), S(b[1])], fill=col + (255,), width=int(2 * ww))
        for p in (a, b):
            d.ellipse([S(p[0]) - ww, S(p[1]) - ww, S(p[0]) + ww, S(p[1]) + ww], fill=col + (255,))
    # shading stripe (lower side) and specular shine (upper side)
    sh = cv.layer(); sd = ImageDraw.Draw(sh)
    s1, s2 = along(start + 8, w * 0.55), along(end - 6, w * 0.55)
    sd.line([S(s1[0]), S(s1[1]), S(s2[0]), S(s2[1])], fill=HANDLE_SH + (150,), width=int(S(w * 0.42)))
    cv.img = Image.alpha_composite(cv.img, sh)
    h1, h2 = along(start + 10, -w * 0.45), along(end - 14, -w * 0.45)
    d = cv.d()
    d.line([S(h1[0]), S(h1[1]), S(h2[0]), S(h2[1])], fill=HANDLE_HI + (235,), width=int(S(w * 0.34)))
    for p in (h1, h2):
        r = S(w * 0.17)
        d.ellipse([S(p[0]) - r, S(p[1]) - r, S(p[0]) + r, S(p[1]) + r], fill=HANDLE_HI + (235,))
    # cute rounded end cap: little gold ball with pink gem
    cap = along(end + 4)
    r = 15.0
    d.ellipse([S(cap[0] - r - 3.5), S(cap[1] - r - 3.5), S(cap[0] + r + 3.5), S(cap[1] + r + 3.5)], fill=GOLD_OUT + (255,))
    d.ellipse([S(cap[0] - r), S(cap[1] - r), S(cap[0] + r), S(cap[1] + r)], fill=GOLD + (255,))
    hr = S(r * 0.32)
    d.ellipse([S(cap[0] - r * 0.35) - hr, S(cap[1] - r * 0.35) - hr, S(cap[0] - r * 0.35) + hr, S(cap[1] - r * 0.35) + hr], fill=GOLD_HI + (255,))

def draw_collar(cv):
    c = along(50.0)
    L, Wd = 13.0, 21.0   # half length along handle, half width across
    corners = []
    for sl, sw in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        corners.append((c[0] + U[0] * L * sl + N[0] * Wd * sw, c[1] + U[1] * L * sl + N[1] * Wd * sw))
    d = cv.d()
    p = [(S(x), S(y)) for x, y in corners]
    d.polygon(p, fill=PINK + (255,))
    d.line(p + [p[0]], fill=PINK_OUT + (255,), width=int(S(4.0)), joint="curve")
    for x, y in p:
        r = S(2.0); d.ellipse([x - r, y - r, x + r, y + r], fill=PINK_OUT + (255,))
    d.polygon(p, fill=PINK + (255,))
    # gold band rims
    for sl in (-1, 1):
        e1 = (c[0] + U[0] * L * sl + N[0] * Wd, c[1] + U[1] * L * sl + N[1] * Wd)
        e2 = (c[0] + U[0] * L * sl - N[0] * Wd, c[1] + U[1] * L * sl - N[1] * Wd)
        d.line([S(e1[0]), S(e1[1]), S(e2[0]), S(e2[1])], fill=GOLD + (255,), width=int(S(5.0)))
    # little gold heart/gem in collar centre
    outlined_poly(cv, sparkle_pts(c[0], c[1], 7.0, 0.42), GOLD_HI, GOLD_OUT, 1.6)

def draw_star(cv, bright=0.0, pulse=1.0):
    R = STAR_R * pulse
    pts = star_pts(*STAR_C, R)
    glow(cv, [pts], STAR_GLOW, 9 + 8 * bright, int(110 + 120 * bright))
    outlined_poly(cv, pts, STAR_LO, STAR_OUT, 4.2)
    gradient_poly(cv, scale_poly(pts, *STAR_C, 0.90), lerp(STAR_HI, WHITE, 0.25 * bright), lerp(STAR_LO, STAR_HI, 0.5 * bright))

def render_wand(sparkles=(), dots=(), bright=0.0, pulse=1.0):
    cv = Canvas()
    for sp in sparkles:
        pass
    draw_handle(cv)
    draw_collar(cv)
    draw_star(cv, bright, pulse)
    for (x, y, s, col) in sparkles:
        draw_sparkle(cv, x, y, s, col)
    for (x, y, r, col) in dots:
        draw_dot(cv, x, y, r, col)
    return cv.img.resize((MASTER, MASTER), Image.LANCZOS)

def tw(t, phase):
    """twinkle 0..1"""
    return 0.5 + 0.5 * math.sin(2 * math.pi * (t + phase))

# fixed sparkle positions around the wand (256 units)
SP_NORMAL = [  # x, y, base size, phase, color
    (30, 150, 15, 0.00, PINK),
    (160, 34, 17, 0.35, PINK_HOT),
    (150, 120, 10, 0.65, PINK_LT),
    (206, 150, 11, 0.85, PINK),
]
DOT_NORMAL = [(62, 186, 4.5, 0.5, PINK_LT), (196, 92, 4.0, 0.2, PINK), (232, 196, 3.5, 0.75, PINK_LT)]

def frame_normal(i, n=8):
    t = i / n
    sps = [(x, y, b * (0.62 + 0.38 * tw(t, ph)), c) for x, y, b, ph, c in SP_NORMAL]
    dts = [(x, y, r * (0.55 + 0.45 * tw(t, ph)), c) for x, y, r, ph, c in DOT_NORMAL]
    return render_wand(sps, dts)

SP_LINK = SP_NORMAL + [(22, 92, 11, 0.15, PINK_LT), (112, 18, 10, 0.55, PINK), (176, 196, 9, 0.4, PINK_HOT)]
def frame_link(i, n=8):
    t = i / n
    sps = [(x, y, b * (0.7 + 0.3 * tw(t * 2, ph)), c) for x, y, b, ph, c in SP_LINK]
    dts = [(x, y, r * (0.6 + 0.4 * tw(t * 2, ph)), c) for x, y, r, ph, c in DOT_NORMAL]
    return render_wand(sps, dts, bright=0.8)

def frame_busy(i, n=12):
    t = i / n
    sps = []
    for k in range(4):
        a = 2 * math.pi * (t + k / 4) - math.pi / 2
        x, y = STAR_C[0] + 80 * math.cos(a) * 0.95, STAR_C[1] + 80 * math.sin(a) * 0.95
        if x < 6 or y < 6:  # keep inside canvas
            pass
        sps.append((x, y, 12 + 3 * tw(t, k / 4), PINK if k % 2 == 0 else PINK_HOT))
    dts = []
    for k in range(3):
        c = along(150)
        a = 2 * math.pi * (-t + k / 3)
        dts.append((c[0] + 30 * math.cos(a), c[1] + 30 * math.sin(a), 4.5, PINK_LT))
    pulse = 1.0 + 0.06 * math.sin(2 * math.pi * t)
    return render_wand(sps, dts, bright=0.5 + 0.5 * tw(t, 0), pulse=pulse)

def frame_working(i, n=8):
    t = i / n
    sps = [(30, 150, 13 * (0.7 + 0.3 * tw(t, 0)), PINK), (160, 34, 14 * (0.7 + 0.3 * tw(t, 0.5)), PINK_HOT)]
    dts = []
    c = along(150)
    for k in range(6):
        a = 2 * math.pi * (t + k / 6)
        dts.append((c[0] + 31 * math.cos(a), c[1] + 31 * math.sin(a), 3.0 + 2.0 * (k / 5), PINK_LT if k % 2 else PINK))
    return render_wand(sps, dts)

# ---------- centered cursors ----------
def capsule(d, p1, p2, w, col):
    d.line([S(p1[0]), S(p1[1]), S(p2[0]), S(p2[1])], fill=col, width=int(2 * S(w)))
    for p in (p1, p2):
        d.ellipse([S(p[0]) - S(w), S(p[1]) - S(w), S(p[0]) + S(w), S(p[1]) + S(w)], fill=col)

def render_text():
    cv = Canvas(); d = cv.d()
    top, bot = 78, 196
    # outline then fill I-beam
    for w, col in ((11.5, HANDLE_OUT), (7.5, HANDLE)):
        capsule(d, (128, top), (128, bot), w, col + (255,))
    for w, col in ((9.5, HANDLE_OUT), (5.5, HANDLE)):
        for y in (top, bot):
            capsule(d, (128 - 26, y), (128 + 26, y), w, col + (255,))
    capsule(d, (125, top + 8), (125, bot - 8), 2.2, HANDLE_HI + (230,))
    # tiny yellow star on top
    pts = star_pts(128, 46, 27, 0.48, rot=-90)
    glow(cv, [pts], STAR_GLOW, 7, 120)
    outlined_poly(cv, pts, STAR_LO, STAR_OUT, 3.6)
    gradient_poly(cv, scale_poly(pts, 128, 46, 0.86), STAR_HI, STAR_LO)
    draw_sparkle(cv, 172, 34, 11, PINK)
    draw_dot(cv, 84, 40, 4.5, PINK_LT)
    return cv.img.resize((MASTER, MASTER), Image.LANCZOS)

def render_precision():
    cv = Canvas(); d = cv.d()
    segs = [((128, 22), (128, 86)), ((128, 170), (128, 234)), ((22, 128), (86, 128)), ((170, 128), (234, 128))]
    for w, col in ((12, HANDLE_OUT), (8, HANDLE)):
        for a, b in segs:
            capsule(d, a, b, w, col + (255,))
    for a, b in segs:
        pass
    # baby-blue ring
    for r, col in ((44, HANDLE_OUT), (39.5, HANDLE), (31, None)):
        if col:
            d.ellipse([S(128 - r), S(128 - r), S(128 + r), S(128 + r)], outline=col + (255,), width=int(S(4.5 if col == HANDLE_OUT else 9)))
    # punch ring hole: redraw ring as annulus by compositing
    ring = cv.layer(); rd = ImageDraw.Draw(ring)
    rd.ellipse([S(128 - 44), S(128 - 44), S(128 + 44), S(128 + 44)], fill=HANDLE_OUT + (255,))
    rd.ellipse([S(128 - 40), S(128 - 40), S(128 + 40), S(128 + 40)], fill=HANDLE + (255,))
    rd.ellipse([S(128 - 31), S(128 - 31), S(128 + 31), S(128 + 31)], fill=(0, 0, 0, 0))
    # clear inside ring on base then paste ring
    hole = Image.new("RGBA", (SS, SS), (0, 0, 0, 0))
    cv.img = Image.alpha_composite(cv.img, ring)
    pts = star_pts(128, 128, 27, 0.48, rot=-90)
    outlined_poly(cv, pts, STAR_LO, STAR_OUT, 3.4)
    gradient_poly(cv, scale_poly(pts, 128, 128, 0.86), STAR_HI, STAR_LO)
    draw_sparkle(cv, 190, 62, 12, PINK)
    draw_dot(cv, 64, 192, 4.5, PINK_LT)
    return cv.img.resize((MASTER, MASTER), Image.LANCZOS)

def arrow_poly(direction):
    # arrow pointing in direction from centre
    tip, base_in, head_w, shaft_w = 108, 62, 30, 12
    shape = [(tip, 0), (base_in, -head_w), (base_in, -shaft_w), (34, -shaft_w),
             (34, shaft_w), (base_in, shaft_w), (base_in, head_w)]
    ang = {"up": -90, "right": 0, "down": 90, "left": 180}[direction]
    a = math.radians(ang)
    return [(128 + x * math.cos(a) - y * math.sin(a), 128 + x * math.sin(a) + y * math.cos(a)) for x, y in shape]

def render_move():
    cv = Canvas(); d = cv.d()
    for dr in ("up", "right", "down", "left"):
        p = arrow_poly(dr)
        pp = [(S(x), S(y)) for x, y in p]
        d.line(pp + [pp[0]], fill=HANDLE_OUT + (255,), width=int(S(8)), joint="curve")
        d.polygon(pp, fill=HANDLE + (255,))
    # centre hub
    d.ellipse([S(128 - 36), S(128 - 36), S(128 + 36), S(128 + 36)], fill=HANDLE_OUT + (255,))
    d.ellipse([S(128 - 32), S(128 - 32), S(128 + 32), S(128 + 32)], fill=HANDLE_HI + (255,))
    pts = star_pts(128, 128, 28, 0.48, rot=-90)
    outlined_poly(cv, pts, STAR_LO, STAR_OUT, 3.4)
    gradient_poly(cv, scale_poly(pts, 128, 128, 0.86), STAR_HI, STAR_LO)
    draw_sparkle(cv, 206, 50, 12, PINK)
    draw_dot(cv, 50, 206, 4.5, PINK_LT)
    return cv.img.resize((MASTER, MASTER), Image.LANCZOS)

# ---------- binary writers ----------
SIZES = (32, 48)

def png_bytes(img):
    b = io.BytesIO(); img.save(b, "PNG", optimize=True); return b.getvalue()

def make_cur(master, hotspot, sizes=SIZES):
    entries, blobs = [], []
    for s in sizes:
        im = master.resize((s, s), Image.LANCZOS)
        hx = int(round(hotspot[0] * s / MASTER)); hy = int(round(hotspot[1] * s / MASTER))
        hx = min(max(hx, 0), s - 1); hy = min(max(hy, 0), s - 1)
        entries.append((s, hx, hy)); blobs.append(png_bytes(im))
    out = struct.pack("<HHH", 0, 2, len(sizes))
    off = 6 + 16 * len(sizes)
    for (s, hx, hy), blob in zip(entries, blobs):
        out += struct.pack("<BBBBHHII", s, s, 0, 0, hx, hy, len(blob), off)
        off += len(blob)
    return out + b"".join(blobs)

def chunk(tag, data):
    return tag + struct.pack("<I", len(data)) + data + (b"\0" if len(data) % 2 else b"")

def make_ani(frames, rate_jiffies):
    n = len(frames)
    anih = struct.pack("<9I", 36, n, n, 0, 0, 0, 0, rate_jiffies, 0x1)
    rate = struct.pack("<%dI" % n, *([rate_jiffies] * n))
    fram = b"fram" + b"".join(chunk(b"icon", f) for f in frames)
    body = b"ACON" + chunk(b"anih", anih) + chunk(b"rate", rate) + chunk(b"LIST", fram)
    return b"RIFF" + struct.pack("<I", len(body)) + body

# ---------- validators ----------
def parse_cur(data):
    res, typ, cnt = struct.unpack_from("<HHH", data, 0)
    assert res == 0 and typ == 2 and cnt >= 1, "bad ICONDIR"
    out = []
    for i in range(cnt):
        w, h, cc, r, hx, hy, size, off = struct.unpack_from("<BBBBHHII", data, 6 + 16 * i)
        w, h = w or 256, h or 256
        blob = data[off:off + size]
        assert blob[:8] == b"\x89PNG\r\n\x1a\n", "frame not PNG"
        im = Image.open(io.BytesIO(blob)); im.load()
        assert im.size == (w, h) and im.mode == "RGBA", "bad PNG frame"
        assert 0 <= hx < w and 0 <= hy < h, "hotspot out of range"
        out.append(dict(size=(w, h), hotspot=(hx, hy)))
    return out

def parse_ani(data):
    assert data[:4] == b"RIFF" and data[8:12] == b"ACON", "bad RIFF/ACON"
    riff_size = struct.unpack_from("<I", data, 4)[0]
    assert riff_size == len(data) - 8, "RIFF size mismatch"
    pos, anih, frames, rate = 12, None, [], None
    while pos < len(data):
        tag = data[pos:pos + 4]; size = struct.unpack_from("<I", data, pos + 4)[0]
        body = data[pos + 8:pos + 8 + size]
        if tag == b"anih":
            anih = struct.unpack("<9I", body); assert size == 36
        elif tag == b"rate":
            rate = struct.unpack("<%dI" % (size // 4), body)
        elif tag == b"LIST" and body[:4] == b"fram":
            p = 4
            while p < len(body):
                st = body[p:p + 4]; ss = struct.unpack_from("<I", body, p + 4)[0]
                assert st == b"icon"
                frames.append(parse_cur(body[p + 8:p + 8 + ss]))
                p += 8 + ss + (ss % 2)
        pos += 8 + size + (size % 2)
    assert anih and anih[8] & 1, "AF_ICON not set"
    assert anih[1] == len(frames), "frame count mismatch"
    return dict(frames=len(frames), rate=rate, flags=anih[8], cursors=frames)

# ---------- preview ----------
def checker(w, h, c1, c2, cell=16):
    im = Image.new("RGB", (w, h), c1); d = ImageDraw.Draw(im)
    for y in range(0, h, cell):
        for x in range(0, w, cell):
            if (x // cell + y // cell) % 2:
                d.rectangle([x, y, x + cell - 1, y + cell - 1], fill=c2)
    return im

def font(sz, bold=False):
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if bold else "")
    return ImageFont.truetype(p, sz)

def paste(bg, im, xy):
    bg.paste(im, xy, im)

def build_preview(normal, anims, statics, path):
    W = 1600
    sheet = Image.new("RGB", (W, 1900), (255, 240, 247))
    d = ImageDraw.Draw(sheet)
    d.text((W // 2, 46), "Maika's Star Wand Cursors", font=font(54, True), fill=(214, 70, 140), anchor="mm")
    d.text((W // 2, 100), "yellow star  -  baby blue handle  -  pink sparkles", font=font(26), fill=(150, 90, 130), anchor="mm")
    # enlarged on light & dark
    big = 440
    panels = [("Light background", (250, 250, 252), (60, 60, 70)), ("Dark background", (28, 26, 38), (235, 230, 240))]
    for i, (label, bgc, tc) in enumerate(panels):
        x0 = 60 + i * 760
        panel = Image.new("RGB", (720, 520), bgc)
        pd = ImageDraw.Draw(panel)
        pd.rounded_rectangle([0, 0, 719, 519], 28, outline=(255, 179, 217), width=4)
        paste(panel, normal.resize((big, big), Image.LANCZOS), (20, 50))
        # actual sizes
        yy = 70
        for s in (48, 32):
            for mult, lab in ((1, "1x"), (3, "3x zoom")):
                ic = normal.resize((s, s), Image.LANCZOS)
                if mult > 1:
                    ic = ic.resize((s * mult, s * mult), Image.NEAREST)
                paste(panel, ic, (500 + (0 if mult == 1 else 60), yy))
            yy += s * 3 + 30
        pd.text((585, 40), "actual size", font=font(22, True), fill=tc, anchor="mm")
        hx, hy = TIP[0] * big / MASTER + 20, TIP[1] * big / MASTER + 50
        pd.ellipse([hx - 9, hy - 9, hx + 9, hy + 9], outline=(255, 77, 158), width=3)
        pd.line([hx + 10, hy - 10, hx + 40, hy - 40], fill=(255, 77, 158), width=3)
        pd.text((hx + 44, hy - 52), "hotspot", font=font(20, True), fill=(255, 77, 158), anchor="lm")
        pd.text((360, 496), label, font=font(24, True), fill=tc, anchor="mm")
        sheet.paste(panel, (x0, 130))
    # animation rows
    y = 680
    for name, frames in anims:
        d.text((60, y + 14), name, font=font(26, True), fill=(120, 70, 110))
        y += 48
        n = len(frames)
        fw = (W - 120) // max(n, 8)
        for j, f in enumerate(frames):
            bg = checker(fw - 10, 150, (255, 255, 255), (238, 238, 244), 12) if j % 2 == 0 else Image.new("RGB", (fw - 10, 150), (30, 28, 40))
            ic = f.resize((140, 140), Image.LANCZOS)
            paste(bg, ic, ((fw - 10 - 140) // 2, 5))
            sheet.paste(bg, (60 + j * fw, y))
        y += 168
    d.text((60, y + 10), "Static cursors (centered hotspot)", font=font(26, True), fill=(120, 70, 110))
    y += 50
    for j, (name, f) in enumerate(statics):
        x = 60 + j * 250
        for k, bgc in enumerate(((255, 255, 255), (30, 28, 40))):
            bg = Image.new("RGB", (116, 130), bgc)
            paste(bg, f.resize((116, 116), Image.LANCZOS), (0, 7))
            sheet.paste(bg, (x + k * 120, y))
        d.text((x + 118, y + 146), name, font=font(22, True), fill=(120, 70, 110), anchor="mm")
    sheet = sheet.crop((0, 0, W, y + 180))
    sheet.save(path, optimize=True)

# ---------- main ----------
def main():
    files = {}
    tip = (TIP[0] - 2.0, TIP[1] - 2.0)   # outer edge of outline at the tip
    normal = [frame_normal(i) for i in range(8)]
    link = [frame_link(i) for i in range(8)]
    busy = [frame_busy(i) for i in range(12)]
    working = [frame_working(i) for i in range(8)]
    text, precision, move = render_text(), render_precision(), render_move()

    files["star-wand-normal.cur"] = make_cur(normal[0], tip)
    files["star-wand-normal.ani"] = make_ani([make_cur(f, tip) for f in normal], 8)      # 8 jiffies ~133 ms
    files["star-wand-link.ani"] = make_ani([make_cur(f, tip) for f in link], 7)
    files["star-wand-busy.ani"] = make_ani([make_cur(f, tip) for f in busy], 6)
    files["star-wand-working.ani"] = make_ani([make_cur(f, tip) for f in working], 8)
    c = (128, 128)
    files["star-wand-text.cur"] = make_cur(text, (128, 137))
    files["star-wand-precision.cur"] = make_cur(precision, c)
    files["star-wand-move.cur"] = make_cur(move, c)
    for n, b in files.items():
        with open(os.path.join(OUT, n), "wb") as fh:
            fh.write(b)

    # Mac fallback PNGs
    mac = os.path.join(OUT, "mac-png"); os.makedirs(mac, exist_ok=True)
    macset = {"normal": normal[0], "link": link[0], "busy": busy[0], "working": working[0],
              "text": text, "precision": precision, "move": move}
    for n, im in macset.items():
        for s in (64, 128):
            im.resize((s, s), Image.LANCZOS).save(os.path.join(mac, "star-wand-%s-%d.png" % (n, s)))
    # also export animation frames for Mac tools
    for n, fr in (("normal", normal), ("busy", busy)):
        for i, f in enumerate(fr):
            f.resize((128, 128), Image.LANCZOS).save(os.path.join(mac, "star-wand-%s-frame%02d-128.png" % (n, i)))

    build_preview(normal[0], [("Normal Select - sparkle twinkle (8 frames)", normal),
                              ("Link Select - brighter star, extra sparkles (8 frames)", link),
                              ("Busy - orbiting sparkles, pulsing star (12 frames)", busy),
                              ("Working in Background - mini sparkle ring (8 frames)", working)],
                  [("Text Select", text), ("Precision", precision), ("Move", move)],
                  os.path.join(OUT, "preview.png"))

    # verify
    print("TIP hotspot (256 units): %.1f, %.1f" % tip)
    for n in sorted(files):
        data = open(os.path.join(OUT, n), "rb").read()
        if n.endswith(".cur"):
            r = parse_cur(data)
            print("OK  %-26s %6d B  frames=%s" % (n, len(data), [(e["size"][0], e["hotspot"]) for e in r]))
        else:
            r = parse_ani(data)
            hs = sorted({e["hotspot"] for fr in r["cursors"] for e in fr if e["size"][0] == 32})
            print("OK  %-26s %6d B  frames=%d rate=%s jiffies flags=0x%x sizes=%s hotspot32=%s" % (
                n, len(data), r["frames"], sorted(set(r["rate"])), r["flags"],
                sorted({e["size"][0] for fr in r["cursors"] for e in fr}), hs))

if __name__ == "__main__":
    main()
