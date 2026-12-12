# 5 suburban house variants for Shinmori (anime suburbia). Needs morioh_kit.py exec'd first.
import math, random

def base_pal(**over):
    p = {"Wall": "F2E6CF", "Wall2": "E3D9C6", "Roof": "3E4B5E", "RoofRib": "333C4B", "Trim": "F7F5EF",
         "Glass": "2E3D5C", "Wood": "6B4A3A", "Concrete": "A8A39A", "Metal": "5C6670", "Accent": "E07A5F",
         "Leaf": "5E9A4E", "Pot": "C46A3C", "Cloth": "F2D16B", "Cloth2": "8EC5E8"}
    p.update(over)
    return p


def body(b, W, D, z0, z1, mat="Wall", corner="Trim"):
    b.box(mat, (0, 0, (z0 + z1) / 2), (W, D, z1 - z0))
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box(corner, (sx * W / 2, sy * D / 2, (z0 + z1) / 2), (0.15, 0.15, z1 - z0))


def siding(b, W, D, z0, z1, step=0.42):
    z = z0 + step
    while z < z1 - 0.15:
        b.box("Trim", (0, 0, z), (W + 0.05, D + 0.05, 0.035))
        z += step


def plants(b, pts):
    for x, y in pts:
        b.cyl("Pot", (x, y, 0.22), 0.22, 0.44, seg=8, r2=0.17)
        b.blob("Leaf", (x, y, 0.65), (0.6, 0.6, 0.55), seg=7, rings=4)


def door(b, x, y, z, w=1.0, h=2.1, mat="Wood", glass=True):
    b.box(mat, (x, y - 0.04, z + h / 2), (w, 0.1, h))
    b.box("Trim", (x, y - 0.08, z + h + 0.05), (w + 0.3, 0.14, 0.1))
    for sx in (-1, 1):
        b.box("Trim", (x + sx * (w / 2 + 0.1), y - 0.08, z + h / 2), (0.1, 0.14, h))
    if glass:
        b.box("Glass", (x + w * 0.22, y - 0.1, z + h * 0.6), (0.16, 0.04, h * 0.55))
    b.cyl("Metal", (x - w * 0.32, y - 0.13, z + h * 0.48), 0.035, 0.28, 'Z', 6)
    b.box("Concrete", (x, y - 0.5, z - 0.12), (w + 0.8, 1.0, 0.24))


def laundry(b, x0, x1, y, z):
    b.cyl("Metal", ((x0 + x1) / 2, y, z), 0.03, x1 - x0, 'X', 6)
    r = random.Random(int(x0 * 10))
    x = x0 + 0.3
    while x < x1 - 0.4:
        w = r.uniform(0.35, 0.7)
        b.box(r.choice(("Cloth", "Cloth2", "Trim")), (x + w / 2, y, z - 0.38), (w, 0.04, 0.7))
        x += w + 0.15


def balcony(b, x0, x1, y, z, depth=1.0):
    b.box("Concrete", ((x0 + x1) / 2, y - depth / 2, z), (x1 - x0, depth, 0.16))
    b.box("Trim", ((x0 + x1) / 2, y - depth, z + 1.0), (x1 - x0 + 0.08, 0.08, 0.08))
    n = int((x1 - x0) / 0.22)
    for i in range(n + 1):
        b.box("Metal", (x0 + i * (x1 - x0) / n, y - depth, z + 0.55), (0.04, 0.04, 0.9))
    for x in (x0, x1):
        b.box("Trim", (x, y - depth / 2, z + 1.0), (0.08, depth, 0.08))


def ac(b, x, y, z, face='right'):
    if face == 'right':
        b.box("Trim", (x + 0.3, y, z), (0.55, 0.8, 0.6))
        b.cyl("Metal", (x + 0.58, y, z), 0.22, 0.04, 'X', 12)
    else:
        b.box("Trim", (x, y - 0.3, z), (0.8, 0.55, 0.6))
        b.cyl("Metal", (x, y - 0.58, z), 0.22, 0.04, 'Y', 12)


def skirt(b, W, D, z, dep=0.85, pitch=22, sides=("front", "left", "right"), mat="Roof"):
    rp = math.radians(pitch)
    for side in sides:
        if side == "front":
            b.box(mat, (0, -D / 2 - dep / 2 + 0.1, z), (W + 0.4, dep / math.cos(rp), 0.12), rx=rp)
        else:
            sx = -1 if side == "left" else 1
            b.box(mat, (sx * (W / 2 + dep / 2 - 0.1), 0, z), (D + 0.4, dep / math.cos(rp), 0.12), rz=math.pi / 2 * (-sx), rx=rp)


VARIANTS = []

# ---------- V1 "Sakura": 2-storey gable, salmon walls, teal roof ----------
def v1(b):
    W, D, F0, F1, F2 = 7.6, 7.0, 0.45, 3.1, 5.9
    b.box("Concrete", (0, 0, F0 / 2), (W + 0.2, D + 0.2, F0))
    body(b, W, D, F0, F1)
    b.box("Trim", (0, 0, F1 + 0.05), (W + 0.12, D + 0.12, 0.18))
    W2, D2 = W - 0.4, D - 0.4
    body(b, W2, D2, F1 + 0.14, F2, mat="Wall2")
    siding(b, W2, D2, F1 + 0.14, F2)
    skirt(b, W, D, F1 + 0.25)
    rise = b.gable_roof("Roof", 0, 0, W2, D2, F2, 27, ov=0.7, rib_g="RoofRib", ridge_g="RoofRib")
    for sx in (-1, 1):
        b.gable_wall("Wall2", sx * W2 / 2, -D2 / 2, D2 / 2, F2, rise, t=0.2)
    b.window('front', 1.4, F0 + 1.3, 2.4, 1.8, D / 2, panes=4)
    door(b, -2.4, -D / 2, F0)
    b.box("Accent", (-2.4, -D / 2 - 0.55, F0 + 2.5), (1.7, 1.1, 0.1), rx=math.radians(-10))
    b.window('front', -1.7, F1 + 1.5, 1.4, 1.1, D2 / 2)
    b.window('front', 1.6, F1 + 1.2, 2.0, 1.9, D2 / 2, panes=2, sill=False)
    balcony(b, 0.4, 2.9, -D2 / 2, F1 + 0.3)
    laundry(b, 0.5, 2.8, -D2 / 2 - 0.55, F1 + 2.0)
    for f, u, z, w, h, half in (('left', 0.5, F0 + 1.4, 1.2, 1.1, W / 2), ('left', -1.0, F1 + 1.5, 1.0, 1.0, W2 / 2),
                                ('right', -1.5, F0 + 1.4, 1.5, 1.1, W / 2), ('right', 1.0, F1 + 1.5, 1.0, 1.0, W2 / 2),
                                ('back', 0, F0 + 1.4, 2.2, 1.2, D / 2), ('back', 1.4, F1 + 1.5, 1.3, 1.1, D2 / 2), ('back', -1.6, F1 + 1.5, 1.3, 1.1, D2 / 2)):
        b.window(f, u, z, w, h, half)
    ac(b, W / 2, 1.6, F0 + 0.35)
    plants(b, [(-1.2, -D / 2 - 0.5), (3.3, -D / 2 - 0.4)])
VARIANTS.append(("V1", v1, base_pal(Wall="F2C9B8", Wall2="F6DDD0", Roof="3E7F86", RoofRib="31686E", Accent="3E7F86")))

# ---------- V2 "Menta": 2-storey hip roof, mint walls, terracotta roof, bay window ----------
def v2(b):
    W, D, F0, F1, F2 = 7.4, 7.2, 0.45, 3.1, 5.9
    b.box("Concrete", (0, 0, F0 / 2), (W + 0.2, D + 0.2, F0))
    body(b, W, D, F0, F2)
    b.box("Trim", (0, 0, F1 + 0.05), (W + 0.12, D + 0.12, 0.2))
    b.box("Trim", (0, 0, F2 - 0.1), (W + 0.16, D + 0.16, 0.24))
    b.hip_roof("Roof", 0, 0, W, D, F2, 26, ov=0.75, ridge_g="RoofRib", rib_g="RoofRib")
    # bay window on ground floor
    bx = 1.5
    b.box("Wall", (bx, -D / 2 - 0.45, F0 + 1.1), (2.8, 0.9, 1.6))
    b.box("Glass", (bx, -D / 2 - 0.92, F0 + 1.35), (2.4, 0.06, 1.1))
    for i in range(4):
        b.box("Trim", (bx - 1.2 + i * 0.8, -D / 2 - 0.96, F0 + 1.35), (0.08, 0.1, 1.15))
    b.box("Roof", (bx, -D / 2 - 0.5, F0 + 2.05), (3.0, 1.1, 0.12), rx=math.radians(-18))
    # porch with columns
    px = -2.2
    b.box("Concrete", (px, -D / 2 - 0.8, F0 - 0.1), (2.4, 1.6, 0.25))
    for sx in (-1, 1):
        b.cyl("Trim", (px + sx * 1.0, -D / 2 - 1.45, F0 + 1.25), 0.1, 2.5, seg=8)
    b.box("Accent", (px, -D / 2 - 0.8, F0 + 2.6), (2.6, 1.8, 0.14))
    door(b, px, -D / 2, F0, mat="Accent")
    b.window('front', -1.7, F1 + 1.4, 1.4, 1.2, D / 2, shutter="Accent")
    b.window('front', 1.5, F1 + 1.4, 1.4, 1.2, D / 2, shutter="Accent")
    for f, u, z, w, h in (('left', 0.0, F0 + 1.4, 1.4, 1.1), ('left', 0.0, F1 + 1.4, 1.2, 1.1), ('right', -1.2, F0 + 1.4, 1.4, 1.1),
                          ('right', 1.2, F1 + 1.4, 1.2, 1.1), ('back', 1.0, F0 + 1.4, 2.0, 1.2), ('back', -1.5, F1 + 1.4, 1.3, 1.1)):
        b.window(f, u, z, w, h, W / 2 if f in ('left', 'right') else D / 2)
    ac(b, W / 2, -1.6, F0 + 0.35)
    b.box("Metal", (px - 1.25, -D / 2 - 1.6, 1.0), (0.4, 0.3, 0.45))   # mailbox on post
    b.box("Metal", (px - 1.25, -D / 2 - 1.6, 0.4), (0.08, 0.08, 0.8))
    plants(b, [(0.0, -D / 2 - 0.5), (3.2, -D / 2 - 0.5)])
VARIANTS.append(("V2", v2, base_pal(Wall="CFE6D4", Wall2="CFE6D4", Roof="B5553C", RoofRib="96432E", Accent="4E8F7A", Glass="2B3D52")))

# ---------- V3 "Moderna": flat roof, brick ground floor + cream upper, carport ----------
def v3(b):
    W, D, F0, F1, F2 = 7.2, 7.0, 0.3, 3.0, 6.0
    b.box("Concrete", (0, 0, F0 / 2), (W + 0.2, D + 0.2, F0))
    body(b, W, D, F0, F1, mat="Wall2", corner="Wall2")
    # brick courses
    z = F0 + 0.25
    while z < F1:
        b.box("Wood", (0, 0, z), (W + 0.04, D + 0.04, 0.03))
        z += 0.25
    b.box("Wall", (0.3, 0.2, (F1 + F2) / 2), (W + 0.6, D + 0.4, F2 - F1))   # upper floor overhangs
    b.box("Trim", (0.3, 0.2, F2 + 0.2), (W + 0.8, D + 0.6, 0.4))           # parapet
    b.box("Metal", (0.3, 0.2, F2 + 0.42), (W + 0.85, D + 0.65, 0.06))
    b.box("Concrete", (1.5, 1.5, F2 + 0.8), (1.6, 1.6, 0.8))               # stair hut / tank
    # corner window wrapping front-right upper
    b.box("Glass", (2.3, -D / 2 - 0.02, F1 + 1.5), (2.8, 0.06, 1.6))
    b.box("Glass", (W / 2 + 0.6 + 0.02, -1.6, F1 + 1.5), (0.06, 2.4, 1.6))
    b.box("Trim", (2.3, -D / 2 - 0.08, F1 + 2.35), (3.0, 0.14, 0.1))
    b.window('front', -1.8, F1 + 1.5, 1.6, 1.2, D / 2 - 0.0)
    door(b, -2.2, -D / 2, F0, mat="Metal")
    b.window('front', 1.4, F0 + 1.4, 2.0, 1.4, D / 2, panes=2, hood=None)
    for f, u, z, w, h in (('left', 0, F0 + 1.4, 1.2, 1.0), ('back', 0, F0 + 1.4, 2.0, 1.2), ('back', 1.2, F1 + 1.5, 1.6, 1.2)):
        b.window(f, u, z, w, h, W / 2 if f in ('left', 'right') else D / 2)
    # carport on the right
    cx = W / 2 + 1.6
    for y in (-D / 2 + 0.3, D / 2 - 0.6):
        b.box("Metal", (cx + 1.2, y, 1.25), (0.12, 0.12, 2.5))
    b.box("Accent", (cx, -0.15, 2.55), (2.9, D + 0.2, 0.12), rx=math.radians(3))
    b.box("Concrete", (cx, -0.2, 0.05), (2.9, D + 0.3, 0.1))
    plants(b, [(-0.6, -D / 2 - 0.5)])
VARIANTS.append(("V3", v3, base_pal(Wall="F4EBD8", Wall2="B26E52", Wood="8F563F", Trim="EDE7DA", Accent="7A8C99", Glass="30455E")))

# ---------- V4 "Madeira": old wooden 2-storey, dark siding, blue-grey tile gable ----------
def v4(b):
    W, D, F0, F1, F2 = 7.0, 6.4, 0.4, 2.9, 5.4
    b.box("Concrete", (0, 0, F0 / 2), (W + 0.2, D + 0.2, F0))
    body(b, W, D, F0, F2, corner="Wood")
    # vertical board siding
    for sy in (-1, 1):
        n = int(W / 0.3)
        for i in range(n + 1):
            b.box("Wood", (-W / 2 + i * W / n, sy * (D / 2 + 0.03), (F0 + F2) / 2), (0.05, 0.05, F2 - F0))
    for sx in (-1, 1):
        n = int(D / 0.3)
        for i in range(n + 1):
            b.box("Wood", (sx * (W / 2 + 0.03), -D / 2 + i * D / n, (F0 + F2) / 2), (0.05, 0.05, F2 - F0))
    b.box("Wood", (0, 0, F1), (W + 0.14, D + 0.14, 0.16))
    skirt(b, W, D, F1 + 0.2, dep=0.9, sides=("front",))
    rise = b.gable_roof("Roof", 0, 0, W, D, F2, 28, ov=0.75, rib_g="RoofRib", ridge_g="RoofRib")
    for sx in (-1, 1):
        b.gable_wall("Wall", sx * W / 2, -D / 2, D / 2, F2, rise, t=0.2)
    # glass sliding doors with lattice (old style shop-house)
    for i, u in enumerate((-1.6, 0.2, 2.0)):
        b.window('front', u, F0 + 1.1, 1.6, 2.0, D / 2, frame="Wood", panes=2, sill=False, hood=None)
    for i in range(14):
        b.box("Wood", (-2.6 + i * 0.4, -D / 2 - 0.18, F0 + 0.55), (0.05, 0.06, 0.8))
    b.window('front', -1.5, F1 + 1.3, 1.6, 1.0, D / 2, frame="Wood")
    b.window('front', 1.5, F1 + 1.3, 1.6, 1.0, D / 2, frame="Wood")
    for f, u, z, w, h in (('left', 0, F0 + 1.3, 1.2, 1.0), ('right', 0.5, F1 + 1.3, 1.2, 1.0), ('back', 0, F0 + 1.3, 1.6, 1.0)):
        b.window(f, u, z, w, h, W / 2 if f in ('left', 'right') else D / 2, frame="Wood")
    # noren-ish cloth and bench
    b.box("Cloth2", (0.2, -D / 2 - 0.35, F0 + 2.05), (1.6, 0.04, 0.6))
    b.box("Wood", (2.6, -D / 2 - 0.6, 0.45), (1.4, 0.45, 0.08))
    for sx in (-1, 1):
        b.box("Wood", (2.6 + sx * 0.6, -D / 2 - 0.6, 0.22), (0.08, 0.4, 0.44))
    plants(b, [(-3.2, -D / 2 - 0.5), (-2.6, -D / 2 - 0.6)])
VARIANTS.append(("V4", v4, base_pal(Wall="5E4433", Wood="3F2D22", Roof="56627A", RoofRib="454F63", Trim="E8E0CF", Cloth2="2F4D7A", Glass="2F4048")))

# ---------- V5 "Lavanda": narrow 3-storey townhouse, mono-pitch roof, stacked balconies ----------
def v5(b):
    W, D, F0 = 5.6, 7.2, 0.4
    Fs = [F0, 3.0, 5.6, 8.2]
    b.box("Concrete", (0, 0, F0 / 2), (W + 0.2, D + 0.2, F0))
    body(b, W, D, F0, Fs[3])
    for z in Fs[1:3]:
        b.box("Trim", (0, 0, z), (W + 0.12, D + 0.12, 0.16))
    siding(b, W, D, Fs[1], Fs[3], step=0.5)
    # mono-pitch (shed) roof rising to the back
    rp = math.radians(14)
    b.box("Roof", (0, 0.1, Fs[3] + (D / 2) * math.tan(rp) * 0.0 + 0.9), (W + 1.0, (D + 1.2) / math.cos(rp), 0.2), rx=rp)
    b.box("Wall", (0, D / 2 - 0.05, Fs[3] + 0.9), (W, 0.2, 1.8))
    for sx in (-1, 1):
        b.poly("Wall", [(sx * W / 2 - 0.1, -D / 2, Fs[3]), (sx * W / 2 - 0.1, D / 2, Fs[3]), (sx * W / 2 - 0.1, D / 2, Fs[3] + 1.8),
                        (sx * W / 2 + 0.1, -D / 2, Fs[3]), (sx * W / 2 + 0.1, D / 2, Fs[3]), (sx * W / 2 + 0.1, D / 2, Fs[3] + 1.8)],
               [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
    # ground: small shop front with awning (little bakery / florist)
    b.window('front', 0.8, F0 + 1.3, 2.8, 1.9, D / 2, panes=3, sill=False, hood=None)
    door(b, -1.9, -D / 2, F0, w=0.9, glass=True)
    b.box("Accent", (0, -D / 2 - 0.6, F0 + 2.55), (W + 0.2, 1.3, 0.1), rx=math.radians(-16))
    for i in range(6):
        b.box("Trim" if i % 2 else "Accent", (-W / 2 + 0.45 + i * 0.95, -D / 2 - 1.22, F0 + 2.3), (0.9, 0.06, 0.35))
    b.box("Trim", (0.8, -D / 2 - 0.1, F0 + 2.95), (2.8, 0.12, 0.5))      # blank sign board
    for k in (1, 2):
        z = Fs[k]
        b.window('front', 0.9, z + 1.2, 2.0, 1.8, D / 2, panes=2, sill=False, hood=None)
        b.window('front', -1.7, z + 1.5, 0.9, 1.0, D / 2)
        balcony(b, -0.3, 2.3, -D / 2, z + 0.25, depth=0.8)
    laundry(b, -0.2, 2.2, -D / 2 - 0.45, Fs[2] + 2.0)
    for f, u, z, w, h in (('left', 0, Fs[1] + 1.4, 1.0, 1.0), ('left', 0, Fs[2] + 1.4, 1.0, 1.0), ('right', 1.0, Fs[1] + 1.4, 1.0, 1.0),
                          ('back', 0, Fs[1] + 1.4, 1.6, 1.1), ('back', 0, Fs[2] + 1.4, 1.6, 1.1)):
        b.window(f, u, z, w, h, W / 2 if f in ('left', 'right') else D / 2)
    ac(b, W / 2, 1.5, Fs[1] + 0.4)
    plants(b, [(2.4, -D / 2 - 0.5), (-2.6, -D / 2 - 0.5)])
VARIANTS.append(("V5", v5, base_pal(Wall="C9B8DD", Wall2="C9B8DD", Roof="2F3B5C", RoofRib="27314D", Accent="D65A7A", Glass="2D3A58")))


def build_all(spacing=16.0):
    col = get_col("HouseVariants")
    made = {}
    for i, (name, fn, pal) in enumerate(VARIANTS):
        b = B(name, pal, origin=(i * spacing, 0, 0))
        fn(b)
        made.update(b.build(col, outline_keys=("Wall", "Wall2", "Roof", "Concrete", "Wood", "Accent", "Leaf", "Pot"),
                            bevel_keys=("Wall", "Wall2", "Concrete")))
    return col, made
