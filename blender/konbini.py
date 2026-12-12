# "StarMart" convenience store (anime konbini homage) with full interior. Needs morioh_kit.py.
import math, random

PAL = {"Brick": "B5674D", "BrickLine": "8E4E3A", "White": "F4F4F0", "Accent": "2F6FC4", "Accent2": "FFFFFF",
       "Glass": "A9D8E8", "Frame": "5C6670", "Floor": "ECE9E1", "Ceil": "F7F7F5", "Light": "FFF9E8",
       "Shelf": "D9DDE2", "P1": "E94F4F", "P2": "F2C94C", "P3": "4FBF7A", "P4": "4F8FE9", "P5": "F28BB2",
       "Fridge": "C9CED6", "Counter": "2F6FC4", "Dark": "2B2B33", "Concrete": "A8A39A", "Vend1": "D94040",
       "Vend2": "2F7AC4", "VendFace": "EAF7FF", "Pole": "6B7178", "Yellow": "F2D16B"}

W, D, H = 11.0, 8.5, 4.2
DOOR_X, DOOR_W = 3.0, 2.0


def build(b):
    r = random.Random(11)
    # slab, floor
    b.box("Concrete", (0, -1.0, 0.1), (W + 4, D + 4, 0.2))
    b.box("Floor", (0, 0, 0.25), (W - 0.3, D - 0.3, 0.1))
    for i in range(int(W / 0.6)):
        b.box("Shelf", (-W / 2 + 0.3 + i * 0.6, 0, 0.305), (0.02, D - 0.4, 0.01))
    # walls: sides + back (brick, with course lines), thickness 0.25
    t = 0.25
    b.box("Brick", (0, D / 2 - t / 2, H / 2), (W, t, H))
    for sx in (-1, 1):
        b.box("Brick", (sx * (W / 2 - t / 2), 0, H / 2), (t, D, H))
    z = 0.3
    while z < H - 0.3:
        b.box("BrickLine", (0, D / 2 + 0.01, z), (W, 0.03, 0.03))
        for sx in (-1, 1):
            b.box("BrickLine", (sx * (W / 2 + 0.01), 0, z), (0.03, D, 0.03))
        z += 0.3
    # front: sill + glass + mullions, door gap
    fy = -D / 2 + 0.1
    b.box("White", (0, fy, 0.45), (W, 0.25, 0.5))
    def glass_run(x0, x1):
        if x1 - x0 < 0.2:
            return
        b.box("Glass", ((x0 + x1) / 2, fy, 1.75), (x1 - x0, 0.06, 2.1))
        n = max(1, int((x1 - x0) / 1.6))
        for i in range(n + 1):
            b.box("Frame", (x0 + i * (x1 - x0) / n, fy - 0.03, 1.75), (0.08, 0.12, 2.1))
    glass_run(-W / 2 + 0.25, DOOR_X - DOOR_W / 2)
    glass_run(DOOR_X + DOOR_W / 2, W / 2 - 0.25)
    b.box("Frame", (0, fy - 0.03, 2.85), (W, 0.14, 0.1))
    b.box("White", (0, fy, (2.9 + H) / 2), (W, 0.25, H - 2.9))
    # sign band (blue with white stripe) + canopy
    b.box("Accent", (0, -D / 2 - 0.15, H - 0.45), (W + 0.3, 0.35, 0.9))
    b.box("Accent2", (0, -D / 2 - 0.34, H - 0.75), (W + 0.3, 0.04, 0.12))
    for sx in (-1, 1):
        b.box("Accent", (sx * (W / 2 + 0.1), 0, H - 0.45), (0.35, D + 0.3, 0.9))
        b.box("Accent2", (sx * (W / 2 + 0.29), 0, H - 0.75), (0.04, D + 0.3, 0.12))
    b.box("White", (0, 0, H + 0.1), (W + 0.4, D + 0.4, 0.2))
    b.box("Dark", (2.5, 1.5, H + 0.6), (2.2, 1.4, 0.8))                 # roof AC units
    b.box("Dark", (-2.5, 2.0, H + 0.5), (1.6, 1.2, 0.6))
    # ceiling + light panels
    b.box("Ceil", (0, 0, H - 0.12), (W - 0.5, D - 0.5, 0.06))
    for x in (-3.5, 0, 3.5):
        for y in (-2.0, 1.0):
            b.box("Light", (x, y, H - 0.17), (2.4, 0.4, 0.04))
    # ---- interior ----
    # fridge wall along back
    by = D / 2 - 0.25 - 0.45
    b.box("Fridge", (-0.5, by, 1.15), (8.5, 0.9, 2.1))
    for i in range(8):
        x = -4.75 + 0.5 + i * 1.06
        b.box("Glass", (x, by - 0.47, 1.1), (0.98, 0.04, 1.8))
        for s in range(4):
            for k in range(4):
                b.box(r.choice(("P1", "P2", "P3", "P4", "P5")), (x - 0.33 + k * 0.22, by - 0.25, 0.45 + s * 0.45), (0.14, 0.14, 0.32))
    # gondola shelves (3 rows)
    for gy in (-0.9, 0.9):
        for gx in (-2.6, 0.6):
            L = 3.0
            b.box("Shelf", (gx, gy, 0.9), (L, 0.9, 1.3))
            b.box("Shelf", (gx, gy, 1.6), (L, 0.2, 0.15))
            for side in (-1, 1):
                for s in range(3):
                    x = gx - L / 2 + 0.2
                    while x < gx + L / 2 - 0.2:
                        w = r.uniform(0.12, 0.25)
                        b.box(r.choice(("P1", "P2", "P3", "P4", "P5", "White")), (x + w / 2, gy + side * 0.38, 0.55 + s * 0.4), (w, 0.14, r.uniform(0.18, 0.3)))
                        x += w + 0.04
    # magazine rack along front window (left)
    b.box("Shelf", (-2.6, -D / 2 + 0.55, 0.75), (4.5, 0.4, 0.9))
    for i in range(14):
        b.box(r.choice(("P1", "P2", "P4", "P5", "Yellow")), (-4.7 + i * 0.31, -D / 2 + 0.47, 1.05), (0.26, 0.04, 0.34), rx=math.radians(-15))
    # counter (right side, near door) with register, hot-food case, coffee machine
    cx = 3.6
    b.box("Counter", (cx, 0.9, 0.75), (0.8, 3.4, 1.0))
    b.box("White", (cx, 0.9, 1.28), (1.0, 3.6, 0.06))
    b.box("Dark", (cx, 0.0, 1.5), (0.45, 0.4, 0.38))
    b.box("Glass", (cx, 1.9, 1.6), (0.7, 0.9, 0.6))
    b.box("Yellow", (cx, 1.9, 1.42), (0.6, 0.8, 0.1))
    b.box("Dark", (W / 2 - 0.6, -2.6, 0.9), (0.6, 0.6, 1.4))            # ATM
    b.box("VendFace", (W / 2 - 0.6 - 0.31, -2.6, 1.15), (0.02, 0.4, 0.3))
    b.box("Dark", (cx, 2.9, 1.55), (0.5, 0.45, 0.6))                    # coffee machine
    # ---- outside ----
    # vending machines (left of facade)
    for i, c in enumerate(("Vend1", "Vend2", "Vend1")):
        x = -W / 2 - 0.6 - i * 1.05 + 0.3
        x = -W / 2 + 0.55 + i * 1.05
        y = -D / 2 - 1.2
        b.box(c, (x, y, 0.95), (1.0, 0.75, 1.9))
        b.box("VendFace", (x, y - 0.38, 1.25), (0.8, 0.02, 0.8))
        for k in range(3):
            for j in range(2):
                b.box(r.choice(("P1", "P2", "P3", "P4")), (x - 0.25 + k * 0.25, y - 0.4, 1.05 + j * 0.35), (0.12, 0.03, 0.22))
        b.box("Dark", (x, y - 0.38, 0.45), (0.7, 0.03, 0.18))
    # trash/recycle bins
    for i, c in enumerate(("P4", "P3", "P1")):
        b.box(c, (DOOR_X + 1.6 + i * 0.6, -D / 2 - 0.6, 0.55), (0.5, 0.5, 0.9))
        b.box("Dark", (DOOR_X + 1.6 + i * 0.6, -D / 2 - 0.86, 0.85), (0.3, 0.02, 0.08))
    # pole sign (24h)
    px, py = W / 2 + 1.3, -D / 2 - 1.6
    b.box("Pole", (px, py, 2.5), (0.22, 0.22, 5.0))
    b.box("Accent", (px, py, 5.3), (1.6, 0.35, 1.3))
    b.box("Accent2", (px, py - 0.18, 5.3), (1.35, 0.02, 0.35))
    b.box("Yellow", (px, py, 4.35), (1.2, 0.3, 0.45))
    # parking lines + bike rack
    for i in range(4):
        b.box("White", (-W / 2 + 1.5 + i * 2.6, -D / 2 - 2.6, 0.21), (0.1, 2.2, 0.01))
    for i in range(5):
        b.cyl("Pole", (W / 2 + 0.4, -D / 2 + 0.6 + i * 0.6, 0.45), 0.25, 0.04, 'X', 10)


def run():
    col = get_col("Konbini")
    b = B("Konbini", PAL)
    build(b)
    made = b.build(col, outline_keys=("Brick", "White", "Accent", "Concrete", "Shelf", "Fridge", "Counter", "Dark", "Vend1", "Vend2", "Pole"),
                   bevel_keys=("White", "Concrete"))
    return col, made
