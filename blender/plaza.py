# Station plaza (fountain, flower beds, benches, lamps, bus stop) + "Café Boulevard". Needs morioh_kit.py.
import math, random

PLAZA_PAL = {"Paving": "D8D0C2", "Stone": "C9BEA8", "Ring": "B9AE98", "Water": "7EC8E3", "Trim": "FBF7EE",
             "Leaf": "5E9A4E", "Leaf2": "77B35A", "Bark": "6B4A3A", "Flower": "F28CB1", "Flower2": "F6D55C",
             "Flower3": "F2F2F2", "Soil": "6E5440", "Wood": "8B5E3C", "Metal": "3F4A55", "Lamp": "FFF4C8",
             "Green": "3F8F5A", "Glass": "2E3D5C", "Accent": "D65A4A", "Sign": "FBF7EE", "Roof": "3E4B5E"}


def bench(b, x, y, yaw):
    c, s = math.cos(yaw), math.sin(yaw)

    def R(dx, dy):
        return (x + dx * c - dy * s, y + dx * s + dy * c)
    for i in range(3):
        b.box("Wood", (*R(0, -0.15 + i * 0.16), 0.48), (1.9, 0.12, 0.06), rz=yaw)
    for i in range(2):
        b.box("Wood", (*R(0, 0.32), 0.7 + i * 0.18), (1.9, 0.05, 0.12), rz=yaw, rx=math.radians(-10))
    for sx in (-1, 1):
        b.box("Metal", (*R(sx * 0.8, 0.05), 0.24), (0.08, 0.6, 0.48), rz=yaw)
        b.box("Metal", (*R(sx * 0.8, 0.34), 0.7), (0.06, 0.06, 0.5), rz=yaw)


def lamp(b, x, y, h=4.2):
    b.cyl("Metal", (x, y, 0.25), 0.22, 0.5, seg=8)
    b.cyl("Metal", (x, y, h / 2), 0.08, h, seg=8)
    b.cyl("Metal", (x, y, h - 0.1), 0.25, 0.1, seg=8)
    b.blob("Lamp", (x, y, h + 0.25), (0.55, 0.55, 0.65), seg=10, rings=6)
    b.cyl("Metal", (x, y, h + 0.6), 0.18, 0.08, seg=8)


def tree(b, x, y, s, seed):
    r = random.Random(seed)
    b.cyl("Bark", (x, y, 1.5 * s), 0.18 * s, 3.0 * s, seg=7)
    for i in range(4):
        b.blob("Leaf" if i % 2 else "Leaf2", (x + r.uniform(-0.7, 0.7) * s, y + r.uniform(-0.7, 0.7) * s, (3.2 + r.uniform(0, 1.2)) * s),
               (2.3 * s, 2.3 * s, 1.8 * s), seg=8, rings=5)
    b.cyl("Stone", (x, y, 0.12), 0.9 * s, 0.24, seg=10)


def flowerbed(b, x, y, w, d, yaw, seed):
    r = random.Random(seed)
    b.rprism("Stone", (x, y, 0.25), w, d, 0.5, r=min(w, d) / 2 - 0.05, seg=4, rz=yaw)
    b.rprism("Soil", (x, y, 0.45), w - 0.3, d - 0.3, 0.12, r=min(w, d) / 2 - 0.2, seg=4, rz=yaw)
    c, s = math.cos(yaw), math.sin(yaw)
    for i in range(int(w * d * 1.2)):
        dx, dy = r.uniform(-w / 2 + 0.4, w / 2 - 0.4), r.uniform(-d / 2 + 0.35, d / 2 - 0.35)
        px, py = x + dx * c - dy * s, y + dx * s + dy * c
        g = r.choice(("Flower", "Flower2", "Flower3", "Leaf2", "Leaf2"))
        b.blob(g, (px, py, 0.62), (0.42, 0.42, 0.32), seg=6, rings=3)


def plaza(b):
    # paving: soft rounded square + circular rings around the fountain
    b.rprism("Paving", (0, 0, 0.06), 44, 36, 0.12, r=6.0, seg=6)
    b.cyl("Ring", (0, 0, 0.13), 13.5, 0.04, seg=40)
    b.cyl("Paving", (0, 0, 0.15), 13.0, 0.04, seg=40)
    b.cyl("Ring", (0, 0, 0.17), 7.6, 0.04, seg=36)
    b.cyl("Paving", (0, 0, 0.19), 7.2, 0.04, seg=36)
    for i in range(16):
        a = math.pi * 2 * i / 16
        b.box("Ring", (math.cos(a) * 10.3, math.sin(a) * 10.3, 0.16), (5.4, 0.18, 0.04), rz=a)
    # fountain: 3 tiers
    b.cyl("Stone", (0, 0, 0.45), 4.6, 0.7, seg=28)
    b.cyl("Trim", (0, 0, 0.85), 4.75, 0.14, seg=28)
    b.cyl("Water", (0, 0, 0.7), 4.25, 0.12, seg=28)
    b.cyl("Stone", (0, 0, 1.5), 0.75, 2.0, seg=12)
    b.cyl("Stone", (0, 0, 2.5), 2.0, 0.35, seg=20, r2=1.6)
    b.cyl("Trim", (0, 0, 2.7), 2.1, 0.1, seg=20)
    b.cyl("Water", (0, 0, 2.68), 1.85, 0.08, seg=20)
    b.cyl("Stone", (0, 0, 3.3), 0.4, 1.2, seg=10)
    b.cyl("Stone", (0, 0, 3.95), 1.0, 0.25, seg=14, r2=0.8)
    b.cyl("Water", (0, 0, 4.08), 0.9, 0.06, seg=14)
    b.cyl("Water", (0, 0, 4.7), 0.14, 1.3, seg=8)
    b.blob("Water", (0, 0, 5.4), (0.7, 0.7, 0.45), seg=10, rings=5)
    for i in range(8):                                   # little arcs of water falling from the middle bowl
        a = math.pi * 2 * i / 8
        b.box("Water", (math.cos(a) * 2.0, math.sin(a) * 2.0, 1.55), (0.12, 0.35, 1.9), rz=a)
    # flower beds (4 curved beds between the paths)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        flowerbed(b, math.cos(a) * 10.5, math.sin(a) * 10.5, 5.5, 2.6, a + math.pi / 2, seed=i)
    # benches facing the fountain
    for i in range(8):
        a = i * math.pi / 4
        bench(b, math.cos(a) * 6.3, math.sin(a) * 6.3, a + math.pi / 2)
    # lamps & trees on the outer ring
    for i in range(8):
        a = math.pi / 8 + i * math.pi / 4
        lamp(b, math.cos(a) * 14.5, math.sin(a) * 14.5)
    for i, (x, y) in enumerate(((-19, -14), (19, -14), (-19, 14), (19, 14), (-20.5, 0), (20.5, 0))):
        tree(b, x, y, 1.1, seed=10 + i)
    # bus stop on the south edge (shelter + pole sign)
    bx, by = 9.0, 17.0
    b.box("Paving", (bx, by, 0.2), (6.4, 2.4, 0.16))
    for sx in (-1, 1):
        b.box("Metal", (bx + sx * 2.8, by + 0.6, 1.3), (0.1, 0.1, 2.6))
    b.box("Glass", (bx, by + 0.75, 1.3), (5.6, 0.05, 1.9))
    b.rprism("Green", (bx, by + 0.1, 2.7), 6.2, 2.0, 0.14, r=0.5)
    b.box("Wood", (bx, by + 0.4, 0.55), (4.0, 0.42, 0.07))
    b.box("Metal", (bx, by + 0.4, 0.3), (3.8, 0.1, 0.5))
    b.cyl("Metal", (bx + 3.8, by - 0.6, 1.3), 0.05, 2.6, seg=6)
    b.cyl("Sign", (bx + 3.8, by - 0.6, 2.7), 0.42, 0.06, axis='Y', seg=16)
    b.cyl("Green", (bx + 3.8, by - 0.62, 2.7), 0.48, 0.04, axis='Y', seg=16)
    b.box("Sign", (bx + 3.8, by - 0.6, 1.8), (0.6, 0.06, 0.8))
    # public phone booth (green) + clock post
    b.rprism("Green", (-12.0, 16.5, 1.2), 1.1, 1.1, 2.4, r=0.15)
    b.box("Glass", (-12.0, 15.94, 1.25), (0.8, 0.04, 1.7))
    b.rprism("Trim", (-12.0, 16.5, 2.45), 1.25, 1.25, 0.12, r=0.2)
    b.cyl("Metal", (-6.0, 15.5, 2.0), 0.1, 4.0, seg=8)
    b.box("Metal", (-6.0, 15.5, 4.3), (1.1, 0.4, 1.1))
    for sx in (-1, 1):
        b.cyl("Trim", (-6.0, 15.5 + sx * 0.21, 4.3), 0.45, 0.04, axis='Y', seg=16)


CAFE_PAL = {"Wall": "F3E6CF", "Stone": "CFC4AE", "Trim": "FBF7EE", "Roof": "3E4752", "RoofRib": "343B45",
            "Glass": "2E3D5C", "Wood": "5A3B2C", "Green": "2F6B4F", "Stripe": "F4F1E8", "Metal": "3F4A55",
            "Leaf": "5E9A4E", "Flower": "E8607A", "Pot": "C46A3C", "Paving": "B9AE98", "Sign": "2F6B4F",
            "Table": "F4F1E8"}


def cafe(b):
    W, D, F1, F2 = 10.0, 7.5, 3.6, 6.6
    b.rprism("Stone", (0, 0, 0.3), W + 0.3, D + 0.3, 0.6, r=0.3)
    b.rprism("Wall", (0, 0, F2 / 2), W, D, F2, r=0.25)
    b.rprism("Trim", (0, 0, F1), W + 0.3, D + 0.3, 0.22, r=0.35)
    b.rprism("Trim", (0, 0, F2 + 0.15), W + 0.5, D + 0.5, 0.35, r=0.4)
    # mansard roof: steep lower slope + low hip on top, with dormers
    b.rprism("Roof", (0, 0, F2 + 1.05), W + 0.3, D + 0.3, 1.5, r=0.4, taper=0.8)
    b.hip_roof("Roof", 0, 0, W - 1.4, D - 1.4, F2 + 1.75, 18, ov=0.2, ribs=False, ridge_g="RoofRib")
    for x in (-2.8, 0, 2.8):
        b.box("Wall", (x, -D / 2 + 0.15, F2 + 1.15), (1.2, 1.0, 1.3))
        b.box("Glass", (x, -D / 2 - 0.37, F2 + 1.15), (0.7, 0.05, 0.8))
        b.box("Roof", (x, -D / 2 + 0.1, F2 + 1.9), (1.5, 1.3, 0.14), rx=math.radians(-12))
    # ground floor: big glass front with green frames + green scalloped awning
    for i, x in enumerate((-3.3, -1.1, 1.1, 3.3)):
        b.box("Glass", (x, -D / 2 - 0.03, 1.85), (1.9, 0.06, 2.4))
        b.box("Green", (x - 0.98, -D / 2 - 0.06, 1.85), (0.12, 0.12, 2.5))
    b.box("Green", (4.3, -D / 2 - 0.06, 1.85), (0.12, 0.12, 2.5))
    b.box("Green", (0, -D / 2 - 0.06, 3.1), (W - 0.6, 0.14, 0.14))
    b.box("Wood", (-1.1, -D / 2 - 0.08, 1.7), (1.1, 0.08, 2.2))      # door
    for i in range(10):
        x = -W / 2 + 0.5 + i * (W - 1.0) / 9.0
        b.box("Green" if i % 2 == 0 else "Stripe", (x, -D / 2 - 0.9, 3.25), ((W - 1.0) / 9.0 + 0.02, 1.8, 0.07), rx=math.radians(-18))
        b.blob("Green" if i % 2 == 0 else "Stripe", (x, -D / 2 - 1.75, 2.95), (((W - 1.0) / 9.0) * 0.95, 0.12, 0.35), seg=8, rings=4)
    b.box("Sign", (0, -D / 2 - 0.1, 3.45), (5.0, 0.1, 0.5))
    # upper floor windows with flower boxes
    for x in (-3.3, -1.1, 1.1, 3.3):
        b.box("Glass", (x, -D / 2 - 0.03, F1 + 1.5), (1.1, 0.06, 1.6))
        b.box("Trim", (x, -D / 2 - 0.06, F1 + 2.4), (1.4, 0.12, 0.14))
        b.box("Wood", (x, -D / 2 - 0.25, F1 + 0.55), (1.2, 0.4, 0.3))
        b.blob("Flower", (x - 0.3, -D / 2 - 0.25, F1 + 0.8), (0.5, 0.36, 0.3), seg=6, rings=3)
        b.blob("Leaf", (x + 0.3, -D / 2 - 0.25, F1 + 0.78), (0.5, 0.36, 0.3), seg=6, rings=3)
    for f, (x, y) in (("E", (W / 2, 0)), ("W", (-W / 2, 0))):
        for dy in (-1.6, 1.6):
            for z in (1.8, F1 + 1.5):
                b.box("Glass", (x + (0.03 if f == "E" else -0.03), y + dy, z), (0.06, 1.1, 1.5))
    # terrace: paving, round tables with striped umbrellas, chairs, planters
    b.rprism("Paving", (0, -D / 2 - 3.2, 0.06), W + 1.0, 5.2, 0.12, r=0.6)
    r = random.Random(7)
    for (x, y) in ((-3.6, -D / 2 - 2.0), (0.0, -D / 2 - 2.4), (3.6, -D / 2 - 2.0), (-1.8, -D / 2 - 4.6), (1.8, -D / 2 - 4.6)):
        b.cyl("Metal", (x, y, 0.38), 0.05, 0.76, seg=6)
        b.cyl("Table", (x, y, 0.78), 0.45, 0.05, seg=14)
        b.cyl("Metal", (x, y, 1.4), 0.03, 1.4, seg=6)
        b.cyl("Green", (x, y, 2.2), 1.35, 0.32, seg=12, r2=0.08)
        b.cyl("Stripe", (x, y, 2.05), 1.36, 0.04, seg=12)
        for k in range(3):
            a = k * 2 * math.pi / 3 + r.uniform(0, 0.6)
            cx, cy = x + math.cos(a) * 0.8, y + math.sin(a) * 0.8
            b.box("Wood", (cx, cy, 0.45), (0.42, 0.42, 0.06), rz=a)
            b.box("Wood", (cx + math.cos(a) * 0.2, cy + math.sin(a) * 0.2, 0.72), (0.06, 0.42, 0.5), rz=a)
            b.cyl("Metal", (cx, cy, 0.22), 0.03, 0.44, seg=4)
    for x in (-W / 2 - 0.1, W / 2 + 0.1):
        for y in (-D / 2 - 1.0, -D / 2 - 5.4):
            b.box("Wood", (x, y, 0.35), (0.7, 0.7, 0.7))
            b.blob("Leaf", (x, y, 1.0), (0.9, 0.9, 0.9), seg=7, rings=4)


def run():
    colp = get_col("Plaza")
    bp = B("Plz", PLAZA_PAL)
    plaza(bp)
    bp.build(colp, outline_keys=("Stone", "Leaf", "Leaf2", "Green", "Wood", "Trim"))
    colc = get_col("Cafe")
    bc = B("Cafe", CAFE_PAL)
    cafe(bc)
    bc.build(colc, outline_keys=("Wall", "Stone", "Roof", "Green", "Stripe", "Leaf", "Wood"))
    return colp, colc
