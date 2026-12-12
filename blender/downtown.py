# Downtown shop buildings for Shinmori (western-style small town centre, 1-3 floors).
# Needs morioh_kit.py exec'd first. Each variant: origin = centre of footprint at ground, front = -Y.
import math, random

def dpal(**over):
    p = {"Wall": "E9D6B9", "Wall2": "F3EBDD", "Trim": "FBF7EE", "Roof": "4A4F5C", "RoofRib": "3B404B",
         "Glass": "2E3D5C", "Wood": "6B4A3A", "Concrete": "B9B2A6", "Metal": "4F5A66", "Accent": "C8553D",
         "Stripe": "F4F1E8", "Sign": "FBF7EE", "Leaf": "5E9A4E", "Flower": "F28CB1", "Pot": "C46A3C", "Brick": "A65A42", "Mortar": "D9C9AF", "Lap": "A88B62"}
    p.update(over)
    return p


def shopfront(b, x0, x1, y, z0=0.3, h=2.6, frame="Metal", door_x=None):
    w = x1 - x0
    b.box("Glass", ((x0 + x1) / 2, y - 0.04, z0 + h / 2), (w - 0.2, 0.06, h))
    n = max(2, int(w / 1.6))
    for i in range(n + 1):
        b.box(frame, (x0 + 0.1 + i * (w - 0.2) / n, y - 0.08, z0 + h / 2), (0.1, 0.1, h + 0.05))
    b.box(frame, ((x0 + x1) / 2, y - 0.08, z0 + h), (w, 0.12, 0.12))
    b.box(frame, ((x0 + x1) / 2, y - 0.08, z0 + 0.35), (w, 0.12, 0.08))
    if door_x is not None:
        b.box("Wood", (door_x, y - 0.1, z0 + 1.1), (1.0, 0.06, 2.2))


def striped_awning(b, x0, x1, y, z, depth=1.4, a="Accent", s="Stripe", pitch=-22):
    w = x1 - x0
    n = max(4, int(w / 0.55))
    for i in range(n):
        x = x0 + (i + 0.5) * w / n
        b.box(a if i % 2 == 0 else s, (x, y - depth / 2, z), (w / n + 0.01, depth / math.cos(math.radians(pitch)), 0.07), rx=math.radians(pitch))
        b.box(a if i % 2 == 0 else s, (x, y - depth - 0.02, z - depth * math.tan(math.radians(-pitch)) / 2 - 0.15), (w / n + 0.01, 0.05, 0.32))


def signboard(b, x, y, z, w, h=0.7, g="Sign", frame="Trim"):
    b.box(frame, (x, y - 0.06, z), (w + 0.2, 0.1, h + 0.2))
    b.box(g, (x, y - 0.12, z), (w, 0.06, h))


def win(b, x, y, zc, w, h, frame="Trim", arch=False, sill=True, panes=2, face="S"):
    n = -1 if face == "S" else 1
    b.box("Glass", (x, y + n * 0.04, zc), (w, 0.06, h))
    t = 0.1
    for dz in (-h / 2 - t / 2,) + ((h / 2 + t / 2,) if not arch else ()):
        b.box(frame, (x, y + n * 0.07, zc + dz), (w + 2 * t, 0.12, t))
    for dx in (-w / 2 - t / 2, w / 2 + t / 2):
        b.box(frame, (x + dx, y + n * 0.07, zc), (t, 0.12, h))
    for i in range(1, panes):
        b.box(frame, (x - w / 2 + w * i / panes, y + n * 0.09, zc), (0.06, 0.08, h))
    if arch:
        b.cyl(frame, (x, y + n * 0.05, zc + h / 2), w / 2 + t, 0.1, axis='Y', seg=12)
        b.cyl("Glass", (x, y + n * 0.09, zc + h / 2), w / 2, 0.05, axis='Y', seg=12)
    if sill:
        b.box(frame, (x, y + n * 0.13, zc - h / 2 - 0.12), (w + 0.35, 0.22, 0.08))


def side_windows(b, W, D, floors, z0, fh, frame="Trim"):
    for k in range(floors):
        zc = z0 + k * fh + fh * 0.55
        for sx in (-1, 1):
            b.box("Glass", (sx * (W / 2 + 0.03), 0.8, zc), (0.06, 1.2, 1.2))
            b.box(frame, (sx * (W / 2 + 0.06), 0.8, zc - 0.68), (0.14, 1.5, 0.1))
        b.box("Glass", (0, D / 2 + 0.03, zc), (1.6, 0.06, 1.2))


def ac_unit(b, x, y, z):
    b.box("Trim", (x, y, z), (0.8, 0.5, 0.6))
    b.cyl("Metal", (x, y - 0.26, z), 0.2, 0.03, axis='Y', seg=10)


# ---------- D1 "Tijolo": brick 2F, arched upper windows, cornice, striped awning ----------
def d1(b):
    W, D, F1, F2 = 8.0, 10.0, 3.4, 6.6
    b.rprism("Concrete", (0, 0, 0.15), W + 0.1, D + 0.1, 0.3, r=0.1)
    b.rprism("Brick", (0, 0, F2 / 2), W, D, F2, r=0.12)
    for z in [0.3 + 0.36 * i for i in range(int(F2 / 0.36))]:
        b.rprism("Mortar", (0, 0, z), W + 0.03, D + 0.03, 0.04, r=0.13)          # mortar lines
    b.rprism("Trim", (0, 0, F1), W + 0.2, D + 0.2, 0.25, r=0.2)
    b.rprism("Trim", (0, 0, F2 + 0.2), W + 0.5, D + 0.5, 0.4, r=0.3)
    for i in range(7):
        b.box("Trim", (-W / 2 + 0.6 + i * (W - 1.2) / 6, -D / 2 - 0.2, F2 - 0.05), (0.25, 0.25, 0.25))   # dentils
    b.rprism("Brick", (0, 0, F2 + 0.75), W + 0.2, D + 0.2, 0.7, r=0.15)        # parapet
    b.rprism("Trim", (0, 0, F2 + 1.15), W + 0.35, D + 0.35, 0.12, r=0.2)
    shopfront(b, -W / 2 + 0.4, W / 2 - 0.4, -D / 2, door_x=-2.2)
    striped_awning(b, -W / 2 + 0.3, W / 2 - 0.3, -D / 2, 3.05)
    signboard(b, 0, -D / 2, F1 - 0.3 + 0.05, 5.0, 0.45)
    for x in (-2.4, 0, 2.4):
        win(b, x, -D / 2, F1 + 1.5, 1.2, 1.7, arch=True)
    side_windows(b, W, D, 2, 0, F1)
    ac_unit(b, W / 2 + 0.3, 2.0, F1 + 0.6)


# ---------- D2 "Shotengai": pastel 2F, shutter + shop, balcony with planters, vertical sign ----------
def d2(b):
    W, D, F1, F2 = 8.0, 10.0, 3.3, 6.5
    b.rprism("Concrete", (0, 0, 0.15), W + 0.1, D + 0.1, 0.3, r=0.2)
    b.rprism("Wall", (0, 0, F2 / 2), W, D, F2, r=0.25)
    b.rprism("Trim", (0, 0, F1 + 0.05), W + 0.16, D + 0.16, 0.2, r=0.3)
    b.rprism("Trim", (0, 0, F2 + 0.2), W + 0.3, D + 0.3, 0.4, r=0.35)
    # half-open roll shutter on the left, shop glass on the right
    b.box("Metal", (-2.0, -D / 2 - 0.08, 2.35), (3.4, 0.1, 1.5))
    for i in range(8):
        b.box("Concrete", (-2.0, -D / 2 - 0.14, 1.7 + i * 0.18), (3.4, 0.04, 0.03))
    b.box("Concrete", (-2.0, -D / 2 - 0.15, 3.15), (3.6, 0.3, 0.3))
    b.box("Glass", (-2.0, -D / 2 - 0.04, 0.95), (3.2, 0.06, 1.3))
    shopfront(b, 0.3, W / 2 - 0.3, -D / 2, door_x=1.5)
    b.rprism("Accent", (1.9, -D / 2 - 0.55, 3.0), 3.8, 1.1, 0.12, r=0.35)
    # balcony
    b.box("Concrete", (0, -D / 2 - 0.5, F1 + 0.2), (W - 0.6, 1.0, 0.15))
    for i in range(22):
        b.box("Metal", (-W / 2 + 0.4 + i * (W - 0.8) / 21, -D / 2 - 0.98, F1 + 0.75), (0.04, 0.04, 0.95))
    b.box("Trim", (0, -D / 2 - 0.98, F1 + 1.25), (W - 0.6, 0.08, 0.08))
    for x in (-2.6, -1.2, 1.4, 2.8):
        b.box("Pot", (x, -D / 2 - 0.7, F1 + 0.45), (0.6, 0.35, 0.3))
        b.blob("Flower" if x < 0 else "Leaf", (x, -D / 2 - 0.7, F1 + 0.75), (0.65, 0.45, 0.4), seg=6, rings=3)
    for x in (-1.9, 1.9):
        win(b, x, -D / 2, F1 + 1.55, 2.4, 1.9, frame="Metal", sill=False)
    # vertical kanban sign on the right corner
    b.box("Metal", (W / 2 - 0.2, -D / 2 - 0.25, F1 + 1.5), (0.08, 0.4, 0.08))
    b.box("Accent", (W / 2 + 0.35, -D / 2 - 0.25, F1 + 1.3), (0.18, 0.75, 3.0))
    b.box("Sign", (W / 2 + 0.35, -D / 2 - 0.25, F1 + 1.3), (0.2, 0.6, 2.8))
    side_windows(b, W, D, 2, 0, F1)
    ac_unit(b, -W / 2 - 0.3, 1.0, F1 + 0.6)


# ---------- D3 "Esquina": 3F rounded modern-retro, ribbon windows, café ground floor ----------
def d3(b):
    W, D, F = 8.0, 10.0, [0.3, 3.4, 6.3, 9.2]
    rad = (0.3, 0.3, 2.2, 2.2)        # big curved front corners
    b.rprism("Concrete", (0, 0, 0.15), W + 0.1, D + 0.1, 0.3, radii=tuple(x + 0.05 for x in rad), seg=6)
    b.rprism("Wall", (0, 0, F[3] / 2), W, D, F[3], radii=rad, seg=6)
    for k in (1, 2):
        b.rprism("Glass", (0, -0.4, F[k] + 1.4), W + 0.04, D - 0.8 + 0.04, 1.3, radii=(0.3, 0.3, 2.22, 2.22), seg=6)
        b.rprism("Trim", (0, 0, F[k] + 0.6), W + 0.16, D + 0.16, 0.14, radii=tuple(x + 0.08 for x in rad), seg=6)
        b.rprism("Trim", (0, 0, F[k] + 2.12), W + 0.16, D + 0.16, 0.14, radii=tuple(x + 0.08 for x in rad), seg=6)
    b.rprism("Trim", (0, 0, F[3] + 0.25), W + 0.3, D + 0.3, 0.5, radii=tuple(x + 0.15 for x in rad), seg=6)
    b.rprism("Accent", (0, 0, F[1] - 0.05), W + 0.5, D + 0.5, 0.35, radii=tuple(x + 0.25 for x in rad), seg=6)   # canopy band
    shopfront(b, -2.0, 2.0, -D / 2, door_x=0.0)
    signboard(b, 0, -D / 2 - 0.3, F[1] + 0.05 + 0.0, 4.0, 0.3, frame="Accent")
    b.cyl("Metal", (W / 2 - 0.5, -D / 2 + 1.2, F[3] + 2.0), 0.05, 3.0, seg=6)          # flag pole
    b.box("Accent", (W / 2 - 0.05, -D / 2 + 1.2, F[3] + 3.0), (0.9, 0.03, 0.6))
    b.rprism("Concrete", (-1.5, 2.0, F[3] + 0.9), 2.2, 2.2, 1.3, r=0.6)
    side_windows(b, W, D, 3, F[0], 2.9)


# ---------- D4 "Faroeste": wooden 2F with stepped false-front and porch roof ----------
def d4(b):
    W, D, F1, F2 = 8.0, 10.0, 3.2, 6.2
    b.rprism("Concrete", (0, 0, 0.15), W + 0.1, D + 0.1, 0.3, r=0.1)
    b.rprism("Wall", (0, 0, F2 / 2), W, D, F2, r=0.08)
    z = 0.6
    while z < F2:
        b.rprism("Lap", (0, 0, z), W + 0.05, D + 0.05, 0.05, r=0.1)            # clapboard lines
        z += 0.32
    b.gable_roof("Roof", 0, 0.6, D - 1.0, W, F2, 25, ov=0.4, ridge_axis='Y', rib_g="RoofRib", ridge_g="RoofRib")
    # stepped false front
    b.box("Wall", (0, -D / 2 - 0.1, F2 + 0.9), (W + 0.2, 0.3, 1.8))
    b.box("Wall", (0, -D / 2 - 0.1, F2 + 2.1), (W * 0.55, 0.3, 0.8))
    b.box("Trim", (0, -D / 2 - 0.15, F2 + 1.82), (W + 0.4, 0.4, 0.14))
    b.box("Trim", (0, -D / 2 - 0.15, F2 + 2.55), (W * 0.55 + 0.3, 0.4, 0.14))
    signboard(b, 0, -D / 2 - 0.25, F2 + 0.9, W - 1.0, 1.0)
    # porch roof on posts
    b.box("Roof", (0, -D / 2 - 1.1, 3.1), (W + 0.4, 2.4, 0.12), rx=math.radians(-8))
    for x in (-W / 2, -W / 6, W / 6, W / 2):
        b.box("Wood", (x, -D / 2 - 2.1, 1.5), (0.2, 0.2, 3.0))
    b.box("Wood", (0, -D / 2 - 1.1, 0.35), (W + 0.4, 2.3, 0.1))
    shopfront(b, -W / 2 + 0.4, W / 2 - 0.4, -D / 2, frame="Wood", door_x=0.0)
    for x in (-2.2, 2.2):
        win(b, x, -D / 2, F1 + 1.4, 1.3, 1.6, frame="Trim")
    for x in (-3.0, 3.0):
        b.box("Wood", (x, -D / 2 - 1.5, 0.75), (1.0, 0.5, 0.08))               # bench
    side_windows(b, W, D, 2, 0, F1, frame="Wood")


# ---------- D5 "Escritório": 3F small office, tile grid, rooftop sign frame ----------
def d5(b):
    W, D, F = 8.0, 10.0, [0.3, 3.3, 6.1, 8.9]
    b.rprism("Concrete", (0, 0, 0.15), W + 0.1, D + 0.1, 0.3, r=0.15)
    b.rprism("Wall", (0, 0, F[3] / 2), W, D, F[3], r=0.15)
    for x in [-W / 2 + 0.5 + i * (W - 1.0) / 8 for i in range(9)]:
        b.box("Lap", (x, -D / 2 - 0.03, (F[1] + F[3]) / 2), (0.05, 0.06, F[3] - F[1]))   # tile grid
    for k in (1, 2):
        for x in (-2.5, 0, 2.5):
            win(b, x, -D / 2, F[k] + 1.4, 2.0, 1.5, frame="Metal", panes=2, sill=False)
        b.box("Trim", (0, -D / 2 - 0.1, F[k]), (W + 0.1, 0.2, 0.18))
    b.rprism("Trim", (0, 0, F[3] + 0.25), W + 0.25, D + 0.25, 0.5, r=0.25)
    shopfront(b, -W / 2 + 0.5, 1.0, -D / 2, door_x=-2.4)
    b.box("Concrete", (2.6, -D / 2 - 0.1, 1.6), (2.4, 0.2, 2.7))
    b.box("Metal", (2.6, -D / 2 - 0.22, 1.5), (1.6, 0.06, 2.2))               # entrance door
    b.box("Accent", (2.6, -D / 2 - 0.7, 3.0), (2.6, 1.3, 0.12))                # entrance canopy
    # rooftop: sign frame + tank
    for x in (-3.0, 3.0):
        b.box("Metal", (x, -D / 2 + 1.0, F[3] + 1.4), (0.12, 0.12, 2.3))
    signboard(b, 0, -D / 2 + 0.85, F[3] + 1.9, 6.4, 1.2)
    b.cyl("Trim", (1.8, 2.5, F[3] + 1.2), 0.7, 1.4, seg=12)
    b.box("Metal", (-2.0, 2.8, F[3] + 0.8), (1.6, 1.0, 0.6))
    side_windows(b, W, D, 3, F[0], 2.8, frame="Metal")


# ---------- D6 "Florista": 1F shop with hip roof, flower stands outside ----------
def d6(b):
    W, D, H = 8.0, 9.0, 3.6
    b.rprism("Concrete", (0, 0, 0.15), W + 0.1, D + 0.1, 0.3, r=0.25)
    b.rprism("Wall", (0, 0, H / 2), W, D, H, r=0.3)
    b.rprism("Trim", (0, 0, H - 0.1), W + 0.3, D + 0.3, 0.3, r=0.4)
    b.hip_roof("Roof", 0, 0, W, D, H + 0.05, 24, ov=0.6, ridge_g="RoofRib", rib_g="RoofRib")
    shopfront(b, -W / 2 + 0.4, W / 2 - 0.4, -D / 2, frame="Trim", door_x=0.0)
    striped_awning(b, -W / 2 + 0.3, W / 2 - 0.3, -D / 2, 3.1, depth=1.2, a="Accent", s="Stripe")
    r = random.Random(3)
    for x in (-3.0, -1.6, 1.6, 3.0):
        b.box("Wood", (x, -D / 2 - 0.8, 0.45), (1.1, 0.6, 0.9), rx=math.radians(-15))
        for k in range(4):
            b.blob(r.choice(("Flower", "Leaf", "Accent", "Stripe")), (x - 0.35 + k * 0.23, -D / 2 - 0.85, 1.0 + r.uniform(0, 0.1)), (0.3, 0.3, 0.3), seg=6, rings=3)
    side_windows(b, W, D, 1, 0, H)


VARIANTS = [
    ("D1", d1, dpal(Wall="D9C9AF", Brick="A65A42", Accent="2F6B4F")),
    ("D2", d2, dpal(Wall="F2D7C9", Accent="E07A5F")),
    ("D3", d3, dpal(Wall="F4EBD8", Accent="3C6E8F")),
    ("D4", d4, dpal(Wall="CFAE7E", Wood="8B6542", Roof="6B3F33", RoofRib="56322A", Accent="B7463C")),
    ("D5", d5, dpal(Wall="C9D3D9", Lap="AEB9C1", Accent="D9B45A")),
    ("D6", d6, dpal(Wall="FFF4E0", Roof="3E7F86", RoofRib="31686E", Accent="E8607A")),
]


def build_all(spacing=14.0):
    col = get_col("Downtown")
    for i, (name, fn, pal) in enumerate(VARIANTS):
        b = B(name, pal, origin=(i * spacing, 0, 0))
        fn(b)
        b.build(col, outline_keys=("Wall", "Wall2", "Brick", "Roof", "Concrete", "Accent", "Wood", "Leaf", "Trim"))
    return col
