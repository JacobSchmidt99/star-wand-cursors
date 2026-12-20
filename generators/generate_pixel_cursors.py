#!/usr/bin/env python3
"""Maika's Star Wand - Stardew Valley-style pixel art cursor pack. Draws on a 32x32 grid; larger sizes use nearest-neighbor."""
import io, math, os, struct, zipfile, glob
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.dirname(os.path.abspath(__file__))
N = 32
OUTL = (47, 111, 168, 255)     # deep blue outline (handle/UI cursors)
HI = (255, 243, 176, 255)      # pale cream-yellow highlight
MID = (255, 232, 84, 255)      # sunny yellow #FFE854
SHD = (255, 212, 46, 255)      # #FFD42E
BH = (207, 238, 255, 255)      # baby blue highlight
BM = (139, 214, 255, 255)      # baby blue #8BD6FF
BS = (91, 182, 245, 255)       # baby blue shadow #5BB6F5
GH = (255, 230, 140, 255)      # gold highlight
GM = (240, 180, 41, 255)       # gold
GS = (184, 120, 20, 255)       # gold shadow
PK = (255, 119, 183, 255)      # pink
PL = (255, 179, 217, 255)      # light pink
PH = (255, 77, 158, 255)       # hot pink
PW = (255, 240, 248, 255)      # white-pink
PO = (168, 52, 104, 255)       # pink outline

class Grid:
    def __init__(s): s.p = [[None] * N for _ in range(N)]
    def put(s, x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < N and 0 <= y < N: s.p[y][x] = c
    def get(s, x, y):
        return s.p[y][x] if 0 <= x < N and 0 <= y < N else None
    def img(s):
        im = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        for y in range(N):
            for x in range(N):
                if s.p[y][x]: im.putpixel((x, y), s.p[y][x])
        return im

def star_poly(cx, cy, R, rot=-90.0, ratio=0.45):
    pts = []
    for i in range(10):
        a = math.radians(rot + i * 36)
        r = R if i % 2 == 0 else R * ratio
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def inside(poly, x, y):
    c = False; n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c

def fill_poly_mask(poly):
    return {(x, y) for y in range(N) for x in range(N) if inside(poly, x + 0.5, y + 0.5)}

def outline_of(mask, allowed=None):
    o = set()
    for (x, y) in mask:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                q = (x + dx, y + dy)
                if q not in mask and 0 <= q[0] < N and 0 <= q[1] < N:
                    o.add(q)
    return o

# ---------- wand base ----------
STAR_C = (10.75, 10.75)
TIP = (4, 3)
U = (math.sqrt(0.5), math.sqrt(0.5))

# ---------- wand base: rasterised from the smooth wand geometry (same silhouette/proportions) ----------
PAL = {
 "SO": (218, 162, 12),    # star outline warm brown-gold
 "SH": (255, 243, 176),  # edge highlight cream
 "SY": (255, 232, 84),   # sunny yellow #FFE854
 "SA": (255, 212, 46),   # #FFD42E
 "SD": (240, 184, 40),   # amber shadow
 "BO": (47, 111, 168),   # handle outline deep blue
 "BH": (207, 238, 255),  # highlight streak
 "BM": (139, 214, 255),  # #8BD6FF
 "BS": (91, 182, 245),   # #5BB6F5
 "BD": (63, 147, 214),   # deeper shade
 "CO": (168, 52, 104),   # collar outline
 "PK": (255, 119, 183),
 "PL": (255, 179, 217),
 "PH": (255, 77, 158),
 "GO": (140, 86, 16),
 "GH": (255, 236, 160),
 "GM": (255, 200, 70),
 "GS": (224, 150, 32),
 "PW": (255, 240, 248),
}
K = 32 / 256.0
import sys
sys.path.insert(0, "/workspace/maika-star-wand")
import generate_cursors as s
C = s.STAR_C
U = s.U

def rel(x, y):
    dx, dy = x - C[0], y - C[1]
    return dx * U[0] + dy * U[1], -dx * U[1] + dy * U[0]   # t along handle, side

def pip(poly, x, y):
    c = False; n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c

def base_grid(bright=False, pulse=1.0):
    star = s.star_pts(*C, s.STAR_R * pulse)
    star_o = s.scale_poly(star, *C, 1.0)
    # outline polygon approximated by expanding radius
    star_out = s.star_pts(*C, s.STAR_R * pulse + 4.2)
    cap = s.along(200.0)
    col_c = s.along(50.0)
    g = [[None] * 32 for _ in range(32)]
    for gy in range(32):
        for gx in range(32):
            x, y = (gx + 0.5) / K, (gy + 0.5) / K
            t, sd = rel(x, y)
            inStar = pip(star, x, y); inStarO = pip(star_out, x, y)
            dcap = math.hypot(x - cap[0], y - cap[1])
            inPom = dcap <= 15.0; inPomO = dcap <= 18.5
            inCol = 37.0 <= t <= 63.0 and abs(sd) <= 21.0
            inColO = 33.0 <= t <= 67.0 and abs(sd) <= 25.0
            inHan = 40.0 <= t <= 196.0 and abs(sd) <= 13.0 or (t < 40 and math.hypot(x - s.along(40)[0], y - s.along(40)[1]) <= 13) or (t > 196 and math.hypot(x - s.along(196)[0], y - s.along(196)[1]) <= 13)
            inHanO = (27.0 <= t <= 196.0 and abs(sd) <= 17.0) or math.hypot(x - s.along(196)[0], y - s.along(196)[1]) <= 17 or math.hypot(x - s.along(40)[0], y - s.along(40)[1]) <= 17
            c = None
            # painter order: handle, pommel, collar, star
            if inHanO: c = "BO"
            if inHan:
                c = "BH" if -6.5 <= sd <= -2.5 else ("BD" if sd >= 8.0 else ("BS" if sd >= 4.5 else "BM"))
            if inPomO: c = "GO"
            if inPom:
                lx = (x - cap[0]) + (y - cap[1])
                c = "GH" if lx < -6 else ("GS" if lx > 7 else "GM")
            if inColO: c = "CO"
            if inCol:
                if t <= 41.5 or t >= 58.5: c = "GM"
                else: c = "PK"
                if abs(sd) <= 3.5 and 47 <= t <= 53: c = "GH"
            if inStarO and not (inStar): c = "SO"
            if inStar:
                # distance to star edge -> edge highlight band on top-left edges
                lx = (x - C[0]) + (y - C[1])
                c = "SY"
                if lx > 22: c = "SA"
                if lx > 40: c = "SD"
                # edge highlight: pixel whose upper-left neighbour is outside star
                if not pip(star, x - 7, y - 7) and lx < 5: c = "SH"
                if bright and c == "SA": c = "SY"
            g[gy][gx] = c
    return g

def to_img(g):
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    for y in range(32):
        for x in range(32):
            if g[y][x]: im.putpixel((x, y), PAL[g[y][x]] + (255,))
    return im

STAR_KEYS = {"SH", "SY", "SA", "SD", "SO"}
def clean_base(bright=False, pulse=1.0):
    g = base_grid(bright, pulse)
    star = s.star_pts(*C, s.STAR_R * pulse)
    # star mask incl. its outline -> solid silhouette, then outline ring outside
    inside = set()
    for gy in range(32):
        for gx in range(32):
            x, y = (gx + 0.5) / K, (gy + 0.5) / K
            if pip(star, x, y) or g[gy][gx] in STAR_KEYS:
                inside.add((gx, gy))
    # remove stray star pixels not connected to centre
    cx, cy = int(C[0] * K), int(C[1] * K)
    keep, stack = set(), [(cx, cy)]
    while stack:
        p = stack.pop()
        if p in keep or p not in inside: continue
        keep.add(p)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1): stack.append((p[0] + dx, p[1] + dy))
    inside = keep
    # fill holes: interior star pixels that were painted by collar etc. keep star on top
    out = [row[:] for row in g]
    for (x, y) in inside:
        if out[y][x] not in STAR_KEYS or out[y][x] == "SO":
            lx = ((x + 0.5) / K - C[0]) + ((y + 0.5) / K - C[1])
            out[y][x] = "SD" if lx > 40 else ("SA" if lx > 22 else "SY")
    # consistent 1px outline ring around the star
    ring = set()
    for (x, y) in inside:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                q = (x + dx, y + dy)
                if q not in inside and 0 <= q[0] < 32 and 0 <= q[1] < 32: ring.add(q)
    for (x, y) in ring: out[y][x] = "SO"
    # edge highlight: interior pixels adjacent to ring on upper/left side
    for (x, y) in inside:
        if out[y][x] == "SH": out[y][x] = "SY"
        edge = any((x + dx, y + dy) in ring for dx, dy in ((-1, 0), (0, -1), (-1, -1)))
        if edge and out[y][x] in ("SY", "SA"):
            out[y][x] = "SH" if bright is False else "SH"
    # outer outline for handle/pommel/collar where missing: ensure body boundary has outline colours
    return out


def draw_wand_base(g, bright=False):
    grid = clean_base(bright)
    for y in range(N):
        for x in range(N):
            if grid[y][x]:
                g.p[y][x] = PAL[grid[y][x]] + (255,)
    return g

# ---------- pixel sparkles ----------
def sparkle4(g, x, y, size, col=PK, core=PW):
    """size 1 = single pixel, 2 = plus, 3 = 4-point star with arms"""
    if size <= 0: return
    if size == 1:
        g.put(x, y, col); return
    arm = size - 1
    ring = [(x + dx, y + dy) for dx in range(-arm - 1, arm + 2) for dy in range(-arm - 1, arm + 2)
            if (dx == 0 and abs(dy) <= arm + 1) or (dy == 0 and abs(dx) <= arm + 1)]
    body = [(x + dx, y + dy) for dx in range(-arm, arm + 1) for dy in range(-arm, arm + 1)
            if (dx == 0 and abs(dy) <= arm) or (dy == 0 and abs(dx) <= arm)]
    for q in ring:
        if 0 <= q[0] < N and 0 <= q[1] < N and g.get(*q) is None: g.put(*q, PO)
    for q in body: g.put(*q, col)
    if size >= 3: g.put(x, y, core)
    if size >= 3:
        for q in [(x - 1, y - 1), (x + 1, y - 1), (x - 1, y + 1), (x + 1, y + 1)]:
            if g.get(*q) is None: g.put(*q, PL)

def dot(g, x, y, on, col=PL):
    if on: g.put(x, y, col)

def tw(i, n, phase):
    return 0.5 + 0.5 * math.sin(2 * math.pi * (i / n + phase))

def size_from(v):  # 0..1 -> 0..3
    return 0 if v < 0.2 else (1 if v < 0.45 else (2 if v < 0.75 else 3))

NORMAL_SP = [(4, 19, 0.0, PK), (20, 4, 0.3, PH), (19, 15, 0.6, PL), (26, 19, 0.8, PK)]
NORMAL_DOTS = [(8, 23, 0.5, PL), (24, 11, 0.15, PW), (29, 24, 0.7, PL)]

def frame_normal(i, n=8):
    g = draw_wand_base(Grid())
    for x, y, ph, c in NORMAL_SP: sparkle4(g, x, y, max(1, size_from(tw(i, n, ph))), c)
    for x, y, ph, c in NORMAL_DOTS: dot(g, x, y, tw(i, n, ph) > 0.35, c)
    return g.img()

def frame_link(i=0, n=8):
    g = draw_wand_base(Grid(), bright=True)
    # brighter: lift shadows to mid, mids toward highlight
    px = g.p
    for y in range(N):
        for x in range(N):
            if px[y][x] == SHD: px[y][x] = MID
            elif px[y][x] == MID and (x + y) < 20: px[y][x] = HI
    for x, y, ph, c in NORMAL_SP + [(2, 12, 0.15, PL), (13, 2, 0.55, PK), (22, 25, 0.4, PH)]:
        sparkle4(g, x, y, max(2, size_from(tw(i, n, ph))), c)
    for x, y, ph, c in NORMAL_DOTS: dot(g, x, y, True, c)
    return g.img()

def frame_busy(i, n=8):
    g = draw_wand_base(Grid())
    for k in range(4):
        a = 2 * math.pi * (i / n + k / 4) - math.pi / 2
        x = round(STAR_C[0] + 10.0 * math.cos(a)); y = round(STAR_C[1] + 10.0 * math.sin(a))
        sparkle4(g, x, y, 2 if k % 2 == 0 else 3, PK if k % 2 == 0 else PH)
    c = (STAR_C[0] + U[0] * 19, STAR_C[1] + U[1] * 19)
    for k in range(2):
        a = -2 * math.pi * (i / n + k / 2)
        dot(g, round(c[0] + 4 * math.cos(a)), round(c[1] + 4 * math.sin(a)), True, PL)
    return g.img()

def frame_working(i, n=8):
    g = draw_wand_base(Grid())
    sparkle4(g, 4, 20, max(1, size_from(tw(i, n, 0))), PK)
    sparkle4(g, 20, 4, max(1, size_from(tw(i, n, 0.5))), PH)
    c = (STAR_C[0] + U[0] * 19, STAR_C[1] + U[1] * 19)
    for k in range(6):
        a = 2 * math.pi * (i / n + k / 6)
        x = round(c[0] + 4.2 * math.cos(a)); y = round(c[1] + 4.2 * math.sin(a))
        if g.get(x, y) is None or g.get(x, y) in (PL, PK):
            g.put(x, y, PW if k == 0 else (PK if k < 3 else PL))
    return g.img()

# ---------- centered pixel cursors ----------
def vline(g, x, y0, y1, c):
    for y in range(y0, y1 + 1): g.put(x, y, c)
def hline(g, y, x0, x1, c):
    for x in range(x0, x1 + 1): g.put(x, y, c)

def small_star(g, cx, cy, R=3.6):
    m = fill_poly_mask(star_poly(cx, cy, R, rot=-90, ratio=0.5))
    for q in outline_of(m):
        if g.get(*q) in (None, OUTL) or True: g.put(*q, OUTL)
    for (x, y) in m:
        l = (x + 0.5 - cx) + (y + 0.5 - cy)
        g.put(x, y, HI if l < -1.5 else (SHD if l > 1.8 else MID))

def beam(g, cells, mid=BM):
    s = set(cells)
    for q in outline_of(s): g.put(*q, OUTL)
    for q in s: g.put(*q, mid)

def frame_text():
    g = Grid()
    cells = [(15, y) for y in range(11, 27)] + [(16, y) for y in range(11, 27)]
    cells += [(x, 11) for x in range(12, 20)] + [(x, 26) for x in range(12, 20)]
    beam(g, cells)
    for y in range(12, 26): g.put(15, y, BH)
    for x in range(13, 19): g.put(x, 26, BS)
    small_star(g, 15.5, 5.5, 4.2)
    sparkle4(g, 23, 4, 2, PK); dot(g, 8, 5, True, PL)
    return g.img()

def frame_cross():
    g = Grid()
    cells = []
    for a, b in ((2, 9), (22, 29)):
        cells += [(15, y) for y in range(a, b + 1)] + [(16, y) for y in range(a, b + 1)]
        cells += [(x, 15) for x in range(a, b + 1)] + [(x, 16) for x in range(a, b + 1)]
    beam(g, cells)
    for y in range(3, 9): g.put(15, y, BH)
    for x in range(3, 9): g.put(x, 15, BH)
    small_star(g, 15.5, 15.5, 4.6)
    sparkle4(g, 25, 6, 2, PK); dot(g, 6, 25, True, PL)
    return g.img()

def frame_move():
    g = Grid()
    cells = set()
    for y in range(10, 22):
        cells |= {(15, y), (16, y)}
    for x in range(10, 22):
        cells |= {(x, 15), (x, 16)}
    heads = {
        "up": [(15, 3), (16, 3)] ,
        "down": [(15, 28), (16, 28)],
        "left": [(3, 15), (3, 16)],
        "right": [(28, 15), (28, 16)],
    }
    for k in range(4):  # arrow heads: triangles widening toward centre
        for x in range(15 - k, 17 + k):
            cells.add((x, 4 + k)); cells.add((x, 27 - k))
        for y in range(15 - k, 17 + k):
            cells.add((4 + k, y)); cells.add((27 - k, y))
    beam(g, cells)
    for y in range(9, 15): g.put(15, y, BH)
    for x in range(9, 15): g.put(x, 15, BH)
    # centre star with a light blue halo so it reads on the arrows
    m = fill_poly_mask(star_poly(15.5, 15.5, 4.2, rot=-90, ratio=0.5))
    for q in outline_of(m): g.put(*q, BH)
    small_star(g, 15.5, 15.5, 4.2)
    sparkle4(g, 27, 4, 2, PK); dot(g, 4, 27, True, PL)
    return g.img()

# ---------- binary writers ----------
def png_bytes(im):
    b = io.BytesIO(); im.save(b, "PNG", optimize=True); return b.getvalue()

def make_cur(im32, hotspot, sizes=(32, 64)):
    blobs, ents = [], []
    for s in sizes:
        im = im32 if s == 32 else im32.resize((s, s), Image.NEAREST)
        hx = min(s - 1, int(round(hotspot[0] * s / 32))); hy = min(s - 1, int(round(hotspot[1] * s / 32)))
        blobs.append(png_bytes(im)); ents.append((s, hx, hy))
    out = struct.pack("<HHH", 0, 2, len(sizes)); off = 6 + 16 * len(sizes)
    for (s, hx, hy), b in zip(ents, blobs):
        out += struct.pack("<BBBBHHII", s % 256, s % 256, 0, 0, hx, hy, len(b), off); off += len(b)
    return out + b"".join(blobs)

def chunk(tag, data): return tag + struct.pack("<I", len(data)) + data + (b"\0" if len(data) % 2 else b"")

def make_ani(frames, jif):
    n = len(frames)
    body = b"ACON" + chunk(b"anih", struct.pack("<9I", 36, n, n, 0, 0, 0, 0, jif, 1)) + \
        chunk(b"rate", struct.pack("<%dI" % n, *([jif] * n))) + \
        chunk(b"LIST", b"fram" + b"".join(chunk(b"icon", f) for f in frames))
    return b"RIFF" + struct.pack("<I", len(body)) + body

def parse_cur(d):
    res, typ, cnt = struct.unpack_from("<HHH", d, 0); assert (res, typ) == (0, 2)
    out = []
    for i in range(cnt):
        w, h, _, _, hx, hy, sz, off = struct.unpack_from("<BBBBHHII", d, 6 + 16 * i)
        w = w or 256
        b = d[off:off + sz]; assert b[:8] == b"\x89PNG\r\n\x1a\n"
        im = Image.open(io.BytesIO(b)); im.load(); assert im.size == (w, w) and im.mode == "RGBA"
        # crispness: every  color block must be exact for 64px (nearest from 32)
        if w == 64:
            small = im.resize((32, 32), Image.NEAREST)
            assert small.resize((64, 64), Image.NEAREST).tobytes() == im.tobytes(), "not crisp"
        assert hx < w and hy < w
        out.append((w, hx, hy))
    return out

def parse_ani(d):
    assert d[:4] == b"RIFF" and d[8:12] == b"ACON" and struct.unpack_from("<I", d, 4)[0] == len(d) - 8
    pos, anih, fr, rate = 12, None, [], None
    while pos < len(d):
        t = d[pos:pos + 4]; n = struct.unpack_from("<I", d, pos + 4)[0]; body = d[pos + 8:pos + 8 + n]
        if t == b"anih": anih = struct.unpack("<9I", body)
        elif t == b"rate": rate = struct.unpack_from("<I", body, 0)[0]
        elif t == b"LIST":
            q = 4
            while q < len(body):
                m = struct.unpack_from("<I", body, q + 4)[0]; assert body[q:q + 4] == b"icon"
                fr.append(parse_cur(body[q + 8:q + 8 + m])); q += 8 + m + (m % 2)
        pos += 8 + n + (n % 2)
    assert anih[8] & 1 and anih[1] == len(fr)
    return len(fr), rate, fr[0]

# ---------- live preview gif ----------
def font(sz, bold=False):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if bold else ""), sz)

def desktop_bg(w, h):
    im = Image.new("RGB", (w, h)); d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / h
        d.line([(0, y), (w, y)], fill=(int(120 + 60 * t), int(170 - 40 * t), int(210 - 20 * t)))
    # cozy grass strip
    d.rectangle([0, h - 46, w, h], fill=(106, 170, 76))
    for x in range(0, w, 14):
        d.polygon([(x, h - 46), (x + 4, h - 56), (x + 8, h - 46)], fill=(130, 190, 90))
    # taskbar
    d.rectangle([0, h - 22, w, h], fill=(40, 44, 60))
    d.ellipse([8, h - 17, 20, h - 5], fill=(255, 179, 217))
    return im

def live_gif(path, normal, busy, title, zoom_filter, zoom=5):
    W, H = 720, 330
    LW = 300
    frames = []
    total = 48
    bgL = desktop_bg(LW, H)
    for f in range(total):
        canvas = Image.new("RGB", (W, H), (255, 240, 247))
        left = bgL.copy()
        t = f / total
        # wand moves in a gentle figure-eight across the "desktop"
        cx = LW / 2 - 16 + 80 * math.sin(2 * math.pi * t)
        cy = H / 2 - 30 + 40 * math.sin(4 * math.pi * t)
        cur = normal[f % len(normal)]
        left.paste(cur, (int(cx), int(cy)), cur)
        # a second 1x copy resting
        left.paste(busy[f % len(busy)], (LW - 44, 14), busy[f % len(busy)])
        canvas.paste(left, (0, 0))
        d = ImageDraw.Draw(canvas)
        d.rectangle([0, H - 22, LW, H], fill=(40, 44, 60))
        d.text((LW / 2, 14), "Actual size (1x)", font=font(15, True), fill=(255, 255, 255), anchor="mm",
               stroke_width=2, stroke_fill=(60, 60, 80))
        # right: 128px (exact 4x nearest-neighbour) Normal on white + Busy on dark
        zn = normal[f % len(normal)].resize((128, 128), Image.NEAREST)
        zb = busy[f % len(busy)].resize((128, 128), Image.NEAREST)
        for k, (im, lab) in enumerate(((zn, "Normal"), (zb, "Busy"))):
            x0 = LW + 30 + k * 196
            panel = Image.new("RGB", (170, 190), (255, 255, 255) if k == 0 else (30, 28, 40))
            pd = ImageDraw.Draw(panel)
            pd.rounded_rectangle([0, 0, 169, 189], 14, outline=(255, 200, 226), width=2)
            panel.paste(im, (21, 31), im)
            canvas.paste(panel, (x0, 62))
            d.text((x0 + 85, 272), lab, font=font(16, True), fill=(120, 70, 110), anchor="mm")
        d.text((LW + (W - LW) / 2, 32), title, font=font(20, True), fill=(214, 70, 140), anchor="mm")
        frames.append(canvas)
    pal = [fr.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for fr in frames]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=100, loop=0, disposal=1)

# ---------- main ----------
def main():
    tip = (TIP[0], TIP[1])
    normal = [frame_normal(i) for i in range(8)]
    link = frame_link()
    busy = [frame_busy(i) for i in range(8)]
    working = [frame_working(i) for i in range(8)]
    text, cross, move = frame_text(), frame_cross(), frame_move()
    files = {
        "star-wand-normal.ani": make_ani([make_cur(f, tip) for f in normal], 8),
        "star-wand-normal.cur": make_cur(normal[0], tip),
        "star-wand-link.cur": make_cur(link, tip),
        "star-wand-busy.ani": make_ani([make_cur(f, tip) for f in busy], 8),
        "star-wand-working.ani": make_ani([make_cur(f, tip) for f in working], 8),
        "star-wand-text.cur": make_cur(text, (15, 18)),
        "star-wand-precision.cur": make_cur(cross, (15, 15)),
        "star-wand-move.cur": make_cur(move, (15, 15)),
    }
    for n, b in files.items(): open(os.path.join(OUT, n), "wb").write(b)
    mac = os.path.join(OUT, "mac-png"); os.makedirs(mac, exist_ok=True)
    for n, im in {"normal": normal[0], "link": link, "busy": busy[0], "working": working[0],
                  "text": text, "precision": cross, "move": move}.items():
        for s in (64, 128): im.resize((s, s), Image.NEAREST).save(os.path.join(mac, "star-wand-%s-%d.png" % (n, s)))
    for n, fr in (("normal", normal), ("busy", busy), ("working", working)):
        for i, f in enumerate(fr):
            f.resize((128, 128), Image.NEAREST).save(os.path.join(mac, "star-wand-%s-frame%02d-128.png" % (n, i)))
    live_gif(os.path.join(OUT, "live-preview.gif"), normal, busy, "Pixel Star Wand (128px native)", Image.NEAREST)
    # contact sheet for inspection
    sheet = Image.new("RGB", (8 * 136, 3 * 136), (250, 246, 240))
    rows = [normal, busy, [link, working[0], text, cross, move, normal[3], busy[3], working[3]]]
    for r, row in enumerate(rows):
        for c, im in enumerate(row):
            bg = Image.new("RGBA", (32, 32), (255, 255, 255, 255) if c % 2 == 0 else (34, 30, 44, 255))
            bg.alpha_composite(im)
            sheet.paste(bg.resize((128, 128), Image.NEAREST).convert("RGB"), (c * 136 + 4, r * 136 + 4))
    pass
    for n in sorted(files):
        d = open(os.path.join(OUT, n), "rb").read()
        print("OK", n, parse_cur(d) if n.endswith(".cur") else parse_ani(d))

if __name__ == "__main__":
    main()
