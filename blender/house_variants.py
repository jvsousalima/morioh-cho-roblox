# 5 suburban house variants for Shinmori (anime suburbia). Needs morioh_kit.py exec'd first.
import math, random

def base_pal(**over):
    p = {"Wall": "F2E6CF", "Wall2": "E3D9C6", "Roof": "3E4B5E", "RoofRib": "333C4B", "Trim": "F7F5EF",
         "Glass": "2E3D5C", "Wood": "6B4A3A", "Concrete": "A8A39A", "Metal": "5C6670", "Accent": "E07A5F",
         "Leaf": "5E9A4E", "Pot": "C46A3C", "Cloth": "F2D16B", "Cloth2": "8EC5E8",
         "Room": "F1E4CC", "Room2": "D9E3EA", "Curtain": "F4EEE2", "Curtain2": "E6A994", "Floor": "9A6B4B", "Lamp": "FFE2A0"}
    p.update(over)
    return p


R = 0.24  # corner radius for walls: soft, hand-drawn anime silhouettes


def body(b, W, D, z0, z1, mat="Wall", corner="Trim", r=R):
    b.rprism(mat, (0, 0, (z0 + z1) / 2), W, D, z1 - z0, r=r, seg=3)
    b.rprism(corner, (0, 0, z0 + 0.12), W + 0.08, D + 0.08, 0.24, r=r + 0.04, seg=3)   # skirting


def band(b, W, D, z, h=0.18, mat="Trim", grow=0.12, r=R, dx=0.0, dy=0.0):
    b.rprism(mat, (dx, dy, z), W + grow, D + grow, h, r=r + grow / 2, seg=3)


def slab(b, W, D, h, mat="Concrete", r=0.35):
    b.rprism(mat, (0, 0, h / 2), W + 0.2, D + 0.2, h, r=r, seg=3)


def siding(b, W, D, z0, z1, step=0.42, r=R):
    z = z0 + step
    while z < z1 - 0.15:
        b.rprism("Trim", (0, 0, z), W + 0.05, D + 0.05, 0.035, r=r + 0.025, seg=3)
        z += step


def hedge(b, x, y, L, axis='X'):
    n = max(2, int(L / 0.7))
    for i in range(n):
        t = -L / 2 + L * (i + 0.5) / n
        px, py = (x + t, y) if axis == 'X' else (x, y + t)
        b.blob("Leaf", (px, py, 0.5), (0.85, 0.85, 0.9), seg=7, rings=4)


def vent(b, x, y, z0, h):
    b.cyl("Metal", (x, y, z0 + h / 2), 0.09, h, seg=8)
    b.cyl("Metal", (x, y, z0 + h + 0.08), 0.16, 0.16, seg=8)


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


def downpipe(b, x, y_wall, y_eave, z_top, x_eave=None):
    """cano de descida colado na quina + ligação com a calha do beiral"""
    xe = x if x_eave is None else x_eave
    b.cyl("Metal", (x, y_wall, z_top / 2 + 0.05), 0.065, z_top - 0.1, seg=8)
    b.box("Metal", (x, y_wall, 0.12), (0.2, 0.2, 0.08))
    b.cyl("Metal", ((x + xe) / 2, (y_wall + y_eave) / 2, z_top), 0.06, math.hypot(xe - x, y_eave - y_wall) + 0.1, 'Y' if abs(y_eave - y_wall) > abs(xe - x) else 'X', 8)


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
    slab(b, W, D, F0)
    body(b, W, D, F0, F1)
    band(b, W, D, F1 + 0.05)
    W2, D2 = W - 0.4, D - 0.4
    # single-storey kitchen annex on the left, own mono-pitch roof + vent pipe (breaks the cube)
    ax, aw, ad = -W / 2 - 1.0, 2.4, 4.2
    b.rprism("Wall", (ax, 0.9, F0 + 1.05), aw, ad, 2.1, r=0.3, radii=(0.0, 0.5, 0.5, 0.0))
    # telhado de uma água: alto encostado na casa, baixo pra fora (sem passar da parede da casa)
    xin, xout, zin, zout = -W / 2 + 0.02, ax - aw / 2 - 0.35, F1 - 0.1, F0 + 2.18
    run = xin - xout
    ang = math.atan2(zin - zout, run)
    b.box("Roof", ((xin + xout) / 2, 0.9, (zin + zout) / 2 + 0.07), (run / math.cos(ang), ad + 0.5, 0.14), ry=-ang)
    b.cyl("Metal", (xout - 0.05, 0.9, zout - 0.02), 0.08, ad + 0.5, 'Y', 8)          # calha
    downpipe(b, xout - 0.05, 0.9 - ad / 2 - 0.2, 0.9 - ad / 2 - 0.2, zout - 0.05)
    b.window('front', ax, F0 + 1.25, 1.1, 0.8, ad / 2 - 0.9, panes=2, bars=True)
    vent(b, ax + 0.5, 2.2, F0 + 2.4, 1.4)
    body(b, W2, D2, F1 + 0.14, F2, mat="Wall2")
    siding(b, W2, D2, F1 + 0.14, F2)
    skirt(b, W, D, F1 + 0.25, sides=("front", "right"))
    rise = b.gable_roof("Roof", 0, 0, W2, D2, F2, 27, ov=0.85, ribs=False, ridge_g="RoofRib")
    downpipe(b, W / 2 + 0.08, -D / 2 - 0.08, -(D2 / 2 + 0.8), F2 - 0.85 * math.tan(math.radians(27)) + 0.1, x_eave=W2 / 2 + 0.5)
    for sx in (-1, 1):
        b.gable_wall("Wall2", sx * W2 / 2, -D2 / 2, D2 / 2, F2, rise, t=0.2)
    b.window('front', 1.4, F0 + 1.3, 2.4, 1.8, D / 2, panes=4)
    door(b, -2.4, -D / 2, F0)
    b.window('front', -1.7, F1 + 1.5, 1.4, 1.1, D2 / 2)
    b.window('front', 1.6, F1 + 1.2, 2.0, 1.9, D2 / 2, panes=2, sill=False)
    balcony(b, 0.4, 2.9, -D2 / 2, F1 + 0.3)
    laundry(b, 0.5, 2.8, -D2 / 2 - 0.55, F1 + 2.0)
    for f, u, z, w, h, half in (('left', -1.0, F1 + 1.5, 1.0, 1.0, W2 / 2),
                                ('right', -1.5, F0 + 1.4, 1.5, 1.1, W / 2), ('right', 1.0, F1 + 1.5, 1.0, 1.0, W2 / 2),
                                ('back', 0, F0 + 1.4, 2.2, 1.2, D / 2), ('back', 1.4, F1 + 1.5, 1.3, 1.1, D2 / 2), ('back', -1.6, F1 + 1.5, 1.3, 1.1, D2 / 2)):
        b.window(f, u, z, w, h, half, bars=(z < F1 and f != 'back'))
    ac(b, W / 2, 1.6, F0 + 0.35)
    plants(b, [(-1.2, -D / 2 - 0.5), (3.3, -D / 2 - 0.4)])
VARIANTS.append(("V1", v1, base_pal(Wall="F2C9B8", Wall2="F6DDD0", Roof="3E7F86", RoofRib="31686E", Accent="3E7F86")))

# ---------- V2 "Menta": 2-storey hip roof, mint walls, terracotta roof, bay window ----------
def v2(b):
    W, D, F0, F1, F2 = 7.4, 7.2, 0.45, 3.1, 5.9
    slab(b, W, D, F0)
    body(b, W, D, F0, F2)
    band(b, W, D, F1 + 0.05, h=0.2)
    band(b, W, D, F2 - 0.1, h=0.24, grow=0.16)
    b.hip_roof("Roof", 0, 0, W, D, F2, 26, ov=0.9, ridge_g="RoofRib", ribs=False)
    downpipe(b, W / 2 + 0.08, -D / 2 - 0.08, -D / 2 - 0.85, F2 - 0.2, x_eave=W / 2 + 0.6)
    # 3-sided angled bay window (not a box)
    bx = 1.5
    b.box("Wall", (bx, -D / 2 - 0.42, F0 + 0.35), (1.6, 0.84, 0.7))
    b.box("Room", (bx, -D / 2 - 0.02, F0 + 1.35), (2.9, 0.04, 1.2))
    b.box("Floor", (bx, -D / 2 - 0.42, F0 + 0.76), (2.9, 0.8, 0.04))
    b.box("Lamp", (bx + 0.5, -D / 2 - 0.3, F0 + 1.7), (0.3, 0.25, 0.22))
    b.box("Metal", (bx + 0.5, -D / 2 - 0.3, F0 + 1.2), (0.04, 0.04, 0.9))
    b.box("Curtain2", (bx - 0.6, -D / 2 - 0.12, F0 + 1.35), (0.5, 0.05, 1.15))
    b.box("Glass", (bx, -D / 2 - 0.82, F0 + 1.35), (1.6, 0.08, 1.15))
    b.box("Trim", (bx, -D / 2 - 0.86, F0 + 1.35), (0.07, 0.1, 1.2))
    for sx in (-1, 1):
        b.box("Wall", (bx + sx * 1.1, -D / 2 - 0.41, F0 + 0.35), (1.02, 0.1, 0.7), rz=sx * math.radians(54))
        b.box("Glass", (bx + sx * 1.1, -D / 2 - 0.41, F0 + 1.35), (1.02, 0.08, 1.15), rz=sx * math.radians(54))
        b.box("Trim", (bx + sx * 1.4, -D / 2 - 0.02, F0 + 1.35), (0.1, 0.1, 1.2))
        b.box("Trim", (bx + sx * 0.8, -D / 2 - 0.84, F0 + 1.35), (0.1, 0.1, 1.2))
    b.rprism("Trim", (bx, -D / 2 - 0.35, F0 + 0.74), 3.1, 0.9, 0.1, r=0.35)
    b.rprism("Roof", (bx, -D / 2 - 0.38, F0 + 2.05), 3.3, 1.0, 0.16, r=0.4, taper=0.25)
    # dormer on the front roof slope
    dz = F2 + 0.95
    b.box("Wall", (-0.2, -D / 2 + 1.5, dz), (1.6, 1.4, 1.2))
    b.box("Glass", (-0.2, -D / 2 + 0.78, dz + 0.05), (1.0, 0.06, 0.75))
    for sx in (-1, 1):
        b.box("Roof", (-0.2 + sx * 0.5, -D / 2 + 1.4, dz + 0.85), (1.25, 1.9, 0.12), ry=sx * math.radians(32))
    # porch with columns
    px = -2.2
    b.box("Concrete", (px, -D / 2 - 0.8, F0 - 0.1), (2.4, 1.6, 0.25))
    for sx in (-1, 1):
        b.cyl("Trim", (px + sx * 1.0, -D / 2 - 1.45, F0 + 1.25), 0.1, 2.5, seg=8)
    b.arc_awning("Accent", px, -D / 2, F0 + 2.45, 2.7, 1.6, n=6, t=0.12)
    door(b, px, -D / 2, F0, mat="Accent")
    b.window('front', -1.7, F1 + 1.4, 1.4, 1.2, D / 2, shutter="Accent")
    b.window('front', 1.5, F1 + 1.4, 1.4, 1.2, D / 2, shutter="Accent")
    for f, u, z, w, h in (('left', 0.0, F0 + 1.4, 1.4, 1.1), ('left', 0.0, F1 + 1.4, 1.2, 1.1), ('right', -1.2, F0 + 1.4, 1.4, 1.1),
                          ('right', 1.2, F1 + 1.4, 1.2, 1.1), ('back', 1.0, F0 + 1.4, 2.0, 1.2), ('back', -1.5, F1 + 1.4, 1.3, 1.1)):
        b.window(f, u, z, w, h, W / 2 if f in ('left', 'right') else D / 2, bars=(z < F1 and f in ('left', 'right')))
    ac(b, W / 2, -1.6, F0 + 0.35)
    b.box("Metal", (px - 1.25, -D / 2 - 1.6, 1.0), (0.4, 0.3, 0.45))   # mailbox on post
    b.box("Metal", (px - 1.25, -D / 2 - 1.6, 0.4), (0.08, 0.08, 0.8))
    plants(b, [(0.0, -D / 2 - 0.5), (3.2, -D / 2 - 0.5)])
VARIANTS.append(("V2", v2, base_pal(Wall="CFE6D4", Wall2="CFE6D4", Roof="B5553C", RoofRib="96432E", Accent="4E8F7A", Glass="2B3D52")))

# ---------- V3 "Moderna": flat roof, brick ground floor + cream upper, carport ----------
def v3(b):
    W, D, F0, F1, F2 = 7.2, 7.0, 0.3, 3.0, 6.0
    slab(b, W, D, F0)
    body(b, W, D, F0, F1, mat="Wall2", corner="Wall2")
    # brick courses
    z = F0 + 0.25
    while z < F1:
        b.box("Wood", (0, 0, z), (W + 0.04, D + 0.04, 0.03))
        z += 0.25
    UW, UD = W + 0.6, D + 0.4
    rad = (0.25, 0.25, 0.25, 1.6)                                           # big curved front-right corner
    b.rprism("Wall", (0.3, 0.2, (F1 + F2) / 2), UW, UD, F2 - F1, radii=rad, seg=6)
    b.rprism("Room", (0.3, 0.2, F1 + 1.5), UW + 0.01, UD + 0.01, 1.08, radii=tuple(x + 0.005 for x in rad), seg=6)
    b.rprism("Glass", (0.3, 0.2, F1 + 1.5), UW + 0.12, UD + 0.12, 1.1, radii=tuple(x + 0.06 for x in rad), seg=6)   # ribbon window
    b.rprism("Trim", (0.3, 0.2, F1 + 0.88), UW + 0.16, UD + 0.16, 0.1, radii=tuple(x + 0.08 for x in rad), seg=6)
    b.rprism("Trim", (0.3, 0.2, F1 + 2.12), UW + 0.16, UD + 0.16, 0.1, radii=tuple(x + 0.08 for x in rad), seg=6)
    b.rprism("Trim", (0.3, 0.2, F2 + 0.2), UW + 0.2, UD + 0.2, 0.4, radii=tuple(x + 0.1 for x in rad), seg=6)   # parapet
    b.rprism("Metal", (0.3, 0.2, F2 + 0.42), UW + 0.25, UD + 0.25, 0.06, radii=tuple(x + 0.12 for x in rad), seg=6)
    b.rprism("Concrete", (-1.2, 1.5, F2 + 0.8), 1.8, 1.6, 0.8, r=0.5)      # round stair hut
    b.cyl("Trim", (1.6, 1.6, F2 + 1.0), 0.6, 1.2, seg=12)                   # water tank
    door(b, -2.2, -D / 2, F0, mat="Metal")
    downpipe(b, -W / 2 - 0.1, -D / 2 + 0.6, -D / 2 + 0.6, F2 + 0.3, x_eave=-UW / 2 + 0.3 - 0.1)
    ac(b, -W / 2 - 0.25, 1.4, F0 + 0.35, face='front') if False else b.box("Trim", (-W / 2 - 0.3, 1.4, F0 + 0.35), (0.55, 0.8, 0.6))
    b.window('front', 1.4, F0 + 1.4, 2.0, 1.4, D / 2, panes=2, hood=None)
    for f, u, z, w, h in (('left', 0, F0 + 1.4, 1.2, 1.0), ('back', 0, F0 + 1.4, 2.0, 1.2)):
        b.window(f, u, z, w, h, W / 2 if f in ('left', 'right') else D / 2)
    # carport on the right
    cx = W / 2 + 1.6
    for y in (-D / 2 + 0.3, D / 2 - 0.6):
        b.box("Metal", (cx + 1.2, y, 1.25), (0.12, 0.12, 2.5))
    b.rprism("Accent", (cx, -0.15, 2.55), 3.0, D + 0.3, 0.12, r=0.6)
    b.box("Concrete", (cx, -0.2, 0.05), (2.9, D + 0.3, 0.1))
    plants(b, [(-0.6, -D / 2 - 0.5)])
VARIANTS.append(("V3", v3, base_pal(Wall="F4EBD8", Wall2="B26E52", Wood="8F563F", Trim="EDE7DA", Accent="7A8C99", Glass="30455E")))

# ---------- V4 "Madeira": old wooden 2-storey, dark siding, blue-grey tile gable ----------
def v4(b):
    W, D, F0, F1, F2 = 7.0, 6.4, 0.4, 2.9, 5.4
    slab(b, W, D, F0)
    body(b, W, D, F0, F2, corner="Wood", r=0.1)
    # back lean-to storeroom with tin roof
    b.rprism("Wood", (-1.0, D / 2 + 0.9, F0 + 1.0), 3.6, 1.8, 2.0, r=0.1)
    b.box("Metal", (-1.0, D / 2 + 1.0, F0 + 2.15), (4.0, 2.4, 0.08), rx=math.radians(-12))
    vent(b, 2.6, D / 2 + 0.25, F0, 6.2)
    # vertical board siding
    for sy in (-1, 1):
        n = int(W / 0.3)
        for i in range(n + 1):
            if 0 < i < n:
                b.box("Wood", (-W / 2 + i * W / n, sy * (D / 2 + 0.03), (F0 + F2) / 2), (0.05, 0.05, F2 - F0))
    for sx in (-1, 1):
        n = int(D / 0.3)
        for i in range(n + 1):
            if 0 < i < n:
                b.box("Wood", (sx * (W / 2 + 0.03), -D / 2 + i * D / n, (F0 + F2) / 2), (0.05, 0.05, F2 - F0))
    band(b, W, D, F1, h=0.16, mat="Wood", grow=0.14, r=0.1)
    skirt(b, W, D, F1 + 0.2, dep=0.9, sides=("front",))
    rise = b.gable_roof("Roof", 0, 0, W, D, F2, 28, ov=0.9, ribs=False, ridge_g="RoofRib")
    downpipe(b, W / 2 + 0.08, -D / 2 - 0.08, -(D / 2 + 0.85), F2 - 0.9 * math.tan(math.radians(28)) + 0.1, x_eave=W / 2 + 0.6)
    ac(b, W / 2, 1.2, F0 + 0.35)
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
        b.window(f, u, z, w, h, W / 2 if f in ('left', 'right') else D / 2, frame="Wood", bars=(z < F1))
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
    slab(b, W, D, F0)
    body(b, W, D, F0, Fs[3])
    for z in Fs[1:3]:
        band(b, W, D, z, h=0.16)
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
    b.arc_awning("Accent", 0, -D / 2, F0 + 2.35, W + 0.2, 1.2, n=6, t=0.1, rib_g="Trim")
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
    downpipe(b, W / 2 + 0.08, -D / 2 + 0.3, -D / 2 + 0.3, Fs[3] + 0.5)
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
        for k, (su, sv) in (("Wall", (4.0, 8.0)), ("Wall2", (4.0, 8.0)), ("Roof", (2.0, 2.0))):
            ob = bpy.data.objects.get("%s_%s" % (name, k))
            if ob:
                planar_uv(ob, su, sv)
    return col, made
