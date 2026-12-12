# Traditional single-storey sukiya-style house (the "quiet killer's" home) — anime faithful.
import math, os
# run morioh_kit.py first (defines B, get_col, export)

PAL = {
    "Plaster": "F3EEE2", "DarkWood": "3E2C22", "Wood": "8A6446", "Stone": "9A968C", "Tile": "4B525E",
    "TileRib": "3A404B", "Earth": "D9C7A2", "GlassW": "3D5A66", "Paper": "F7F1DE", "Metal": "6B7178",
    "Bark": "5A4232", "Pine": "3F6E47", "Leaf": "5E9A4E", "Gravel": "E2DCCD", "Water": "5BA3C2",
    "Concrete": "B3AEA4", "Shutter": "A9AEB3", "Pot": "C46A3C",
}
b = B("Kira", PAL)
LX, LY = 30.0, 26.0          # lot
FL, TOP = 0.6, 3.4           # floor level, wall top

# ---------------- walls of a wing ----------------
def wing(cx, cy, L, D, skip_front=False):
    b.box("Stone", (cx, cy, FL / 2), (L + 0.3, D + 0.3, FL))
    b.box("Plaster", (cx, cy, (FL + TOP) / 2), (L, D, TOP - FL))
    # wainscot boards + base + top beam
    b.box("Wood", (cx, cy, FL + 0.35), (L + 0.08, D + 0.08, 0.7))
    b.box("DarkWood", (cx, cy, FL + 0.72), (L + 0.12, D + 0.12, 0.1))
    b.box("DarkWood", (cx, cy, TOP - 0.15), (L + 0.14, D + 0.14, 0.26))
    # exposed posts
    for sx in (-1, 1):
        n = max(2, int(D / 1.8))
        for i in range(n + 1):
            y = cy - D / 2 + D * i / n
            b.box("DarkWood", (cx + sx * (L / 2 + 0.03), y, (FL + TOP) / 2), (0.16, 0.18, TOP - FL))
    for sy in (-1, 1):
        if skip_front and sy == -1:
            continue
        n = max(2, int(L / 1.8))
        for i in range(n + 1):
            x = cx - L / 2 + L * i / n
            b.box("DarkWood", (x, cy + sy * (D / 2 + 0.03), (FL + TOP) / 2), (0.18, 0.16, TOP - FL))

# main wing (x -6..10, y -1.5..7.5) and front wing (x -11..-3, y -5..3)
MX, MY, ML, MD = 2.0, 3.0, 16.0, 9.0
WX, WY, WL, WD = -7.0, -1.0, 8.0, 8.0
wing(MX, MY, ML, MD, skip_front=True)
wing(WX, WY, WL, WD)

# main wing front: engawa + glass sliding doors (garasu-do) with shoji behind
ey = MY - MD / 2
b.box("Wood", (MX + 2, ey - 0.7, FL - 0.05), (ML - 4, 1.4, 0.14))          # deck
for i in range(9):
    x = MX + 2 - (ML - 4) / 2 + 0.3 + i * ((ML - 4.6) / 8)
    b.box("DarkWood", (x, ey - 1.3, (FL - 0.12) / 2), (0.14, 0.14, FL - 0.12))  # deck legs
b.box("Stone", (MX + 1, ey - 1.9, 0.12), (1.4, 0.7, 0.24))                 # kutsunugi-ishi step stone
for i in range(4):
    u = MX + 2 - (ML - 4) / 2 + 1.5 + i * 3.0
    b.shoji('front', u, FL + 1.25, 2.6, 2.1, -ey, "DarkWood", "Paper", nx=3, ny=5)
    b.window('front', u, FL + 1.25, 2.7, 2.15, -ey + 0.12, frame="DarkWood", glass="GlassW", panes=2, sill=False, hood=None, depth=0.08)
# west end of main front (behind front wing) gets plain wall posts
for i in range(5):
    b.box("DarkWood", (MX - ML / 2 + 0.03 + i * 0.95, ey - 0.03, (FL + TOP) / 2), (0.18, 0.16, TOP - FL))
# eave posts for the engawa
for i in range(6):
    x = MX + 2 - (ML - 4) / 2 + i * ((ML - 4) / 5)
    b.box("DarkWood", (x, ey - 1.35, (FL + TOP) / 2), (0.16, 0.16, TOP - FL + 0.2))
b.box("DarkWood", (MX + 2, ey - 1.35, TOP + 0.05), (ML - 3.6, 0.2, 0.22))

# back windows (y = MY + MD/2) — frosted glass with wooden lattice over
by = MY + MD / 2
for x in (MX - 4, MX + 1, MX + 6):
    b.box("GlassW", (x, by + 0.02, FL + 1.5), (1.8, 0.06, 1.0))
    for i in range(10):
        b.box("DarkWood", (x - 0.9 + i * 0.2, by + 0.12, FL + 1.5), (0.06, 0.08, 1.1))
    b.box("DarkWood", (x, by + 0.12, FL + 2.07), (1.95, 0.12, 0.08))
    b.box("DarkWood", (x, by + 0.12, FL + 0.93), (1.95, 0.12, 0.08))
# east side window
rx = MX + ML / 2
for y in (MY - 1.5, MY + 2.0):
    b.box("GlassW", (rx + 0.02, y, FL + 1.5), (0.06, 1.6, 1.0))
    for i in range(9):
        b.box("DarkWood", (rx + 0.12, y - 0.8 + i * 0.2, FL + 1.5), (0.08, 0.06, 1.1))
# front wing: window on west side + entrance (genkan) on front face
fx0 = WX - WL / 2
b.box("GlassW", (fx0 - 0.02, WY + 1, FL + 1.5), (0.06, 2.0, 1.1))
for i in range(11):
    b.box("DarkWood", (fx0 - 0.12, WY + i * 0.2, FL + 1.5), (0.08, 0.06, 1.2))
gy = WY - WD / 2
b.box("Wood", (WX, gy - 0.05, FL + 1.05), (1.8, 0.1, 2.1))                 # sliding entrance doors
for i in range(7):
    b.box("DarkWood", (WX - 0.9 + i * 0.3, gy - 0.12, FL + 1.05), (0.05, 0.06, 2.1))
b.box("DarkWood", (WX, gy - 0.12, FL + 2.15), (2.2, 0.16, 0.16))
b.box("Stone", (WX, gy - 0.9, FL / 2 - 0.05), (2.6, 1.6, FL - 0.1))          # entrance step
b.gable_roof("Tile", WX, gy - 0.9, 2.6, 1.8, TOP - 0.3, 28, ov=0.3, t=0.14, ribs=True, rib_g="TileRib", ridge_g="TileRib", ridge_axis='Y')
for sx in (-1, 1):
    b.box("DarkWood", (WX + sx * 1.2, gy - 1.6, (FL + TOP - 0.3) / 2), (0.16, 0.16, TOP - 0.3 - FL))

# roofs (irimoya)
b.hip_roof("Tile", MX, MY, ML, MD, TOP, 24, ov=1.1, t=0.22, ridge_g="TileRib", ribs=True, rib_g="TileRib", irimoya=True, gable_g="Plaster")
b.hip_roof("Tile", WX, WY, WL, WD, TOP, 24, ov=1.1, t=0.22, ridge_g="TileRib", ribs=True, rib_g="TileRib")

# ---------------- garage + shed ----------------
GX, GY = 11.0, -9.2
b.box("Concrete", (GX, GY, 0.08), (6.2, 6.8, 0.16))
for sx in (-1, 1):
    b.box("Plaster", (GX + sx * 2.95, GY, 1.6), (0.3, 6.5, 3.2))
b.box("Plaster", (GX, GY + 3.1, 1.6), (6.2, 0.3, 3.2))
b.box("Plaster", (GX, GY - 3.15, 2.85), (6.2, 0.3, 0.7))
b.box("Shutter", (GX, GY - 3.2, 1.25), (5.6, 0.1, 2.5))
for i in range(12):
    b.box("Metal", (GX, GY - 3.27, 0.1 + i * 0.21), (5.6, 0.04, 0.04))
b.box("DarkWood", (GX, GY, 3.25), (6.4, 6.9, 0.2))
b.gable_roof("Tile", GX, GY, 6.2, 6.6, 3.3, 14, ov=0.45, t=0.16, ribs=True, rib_g="TileRib", ridge_g="TileRib", ridge_axis='Y')
SX, SY = -12.0, 10.0
b.box("Wood", (SX, SY, 1.1), (2.8, 2.4, 2.2))
for i in range(8):
    b.box("DarkWood", (SX - 1.4 + i * 0.4, SY - 1.22, 1.1), (0.06, 0.05, 2.2))
b.box("Metal", (SX, SY, 2.35), (3.3, 2.9, 0.12), rx=math.radians(-8))

# ---------------- earthen wall (tsuiji-bei) + gate ----------------
WH = 2.1
GATE_X, GATE_W = -7.0, 3.6
GAR_X0, GAR_X1 = 7.9, 14.1
def wall_seg(x0, y0, x1, y1):
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 0.2:
        return
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    ang = math.atan2(y1 - y0, x1 - x0)
    b.box("Stone", (cx, cy, 0.22), (L, 0.62, 0.44), rz=ang)
    b.box("Earth", (cx, cy, (0.44 + WH) / 2), (L, 0.5, WH - 0.44), rz=ang)
    b.box("DarkWood", (cx, cy, WH + 0.04), (L + 0.1, 0.6, 0.08), rz=ang)
    # little tiled coping roof
    rp = math.radians(30)
    for s in (-1, 1):
        ox, oy = -math.sin(ang) * s * 0.28, math.cos(ang) * s * 0.28
        b.box("Tile", (cx + ox, cy + oy, WH + 0.22), (L + 0.3, 0.66, 0.1), rz=ang, rx=-s * rp)
    b.cyl("TileRib", (cx, cy, WH + 0.42), 0.11, L + 0.35, axis='X', seg=8, rz=ang)
hx, hy = LX / 2, LY / 2
wall_seg(-hx, -hy, GATE_X - GATE_W / 2, -hy)
wall_seg(GATE_X + GATE_W / 2, -hy, GAR_X0, -hy)
wall_seg(GAR_X1, -hy, hx, -hy)
wall_seg(hx, -hy, hx, hy)
wall_seg(hx, hy, -hx, hy)
wall_seg(-hx, hy, -hx, -hy)
# gate (munamon-style): posts, doors, beam, roof
for sx in (-1, 1):
    b.box("DarkWood", (GATE_X + sx * (GATE_W / 2 + 0.05), -hy, 1.6), (0.38, 0.38, 3.2))
    b.box("Stone", (GATE_X + sx * (GATE_W / 2 + 0.05), -hy, 0.12), (0.6, 0.6, 0.24))
b.box("DarkWood", (GATE_X, -hy, 3.05), (GATE_W + 0.9, 0.36, 0.3))
for sx in (-1, 1):
    b.box("Wood", (GATE_X + sx * GATE_W / 4, -hy + 0.05, 1.35), (GATE_W / 2 - 0.08, 0.12, 2.5))
    for j in range(3):
        b.box("DarkWood", (GATE_X + sx * GATE_W / 4, -hy - 0.03, 0.5 + j * 0.85), (GATE_W / 2 - 0.1, 0.08, 0.1))
b.gable_roof("Tile", GATE_X, -hy, GATE_W + 0.8, 1.6, 3.2, 30, ov=0.45, t=0.16, ribs=True, rib_g="TileRib", ridge_g="TileRib", ridge_axis='X')
b.box("Wood", (GATE_X - GATE_W / 2 - 0.05, -hy - 0.22, 1.7), (0.22, 0.04, 0.6))     # blank nameplate

# ---------------- garden ----------------
b.box("Gravel", (4.5, -7.2, 0.03), (13.5, 7.0, 0.06))
# stepping stones gate -> genkan
import random
rr = random.Random(7)
p0, p1 = (GATE_X, -hy + 0.8), (WX, gy - 1.9)
for i in range(7):
    t = i / 6
    x = p0[0] + (p1[0] - p0[0]) * t + rr.uniform(-0.25, 0.25)
    y = p0[1] + (p1[1] - p0[1]) * t
    b.cyl("Stone", (x, y, 0.06), 0.42 + rr.uniform(-0.06, 0.08), 0.14, seg=8)
# driveway
b.box("Concrete", (11.0, -12.7, 0.03), (6.2, 0.7, 0.06))
# pond with stone rim
b.cyl("Water", (6.5, -7.5, 0.05), 2.2, 0.1, seg=16)
for i in range(14):
    a = i / 14 * math.tau
    b.blob("Stone", (6.5 + math.cos(a) * 2.35, -7.5 + math.sin(a) * 1.0 * 2.3, 0.15), (0.7, 0.55, 0.4), seg=6, rings=3)
# stone lantern (toro)
lx, ly = 2.5, -9.5
b.cyl("Stone", (lx, ly, 0.15), 0.45, 0.3, seg=6)
b.cyl("Stone", (lx, ly, 0.75), 0.14, 0.9, seg=6)
b.box("Stone", (lx, ly, 1.3), (0.7, 0.7, 0.2))
b.box("Paper", (lx, ly, 1.62), (0.5, 0.5, 0.44))
b.cyl("Stone", (lx, ly, 2.0), 0.6, 0.3, seg=6, r2=0.1)
b.blob("Stone", (lx, ly, 2.25), (0.22, 0.22, 0.22), seg=6, rings=3)
# trees and shrubs
b.pine(9.5, -5.0, 1.1, seed=1)
b.pine(-1.0, -10.5, 0.9, seed=2)
b.pine(13.0, 6.0, 1.3, seed=3)
b.round_tree(-12.0, 4.0, 1.2, seed=4)
b.round_tree(8.0, 11.0, 1.0, seed=5)
for (x, y, s) in ((0.5, -5.2, 1.0), (3.0, -4.6, 0.8), (12.5, -1.0, 1.1), (-2.5, -6.0, 0.9), (13.0, -6.5, 0.9), (-13.0, -10.5, 1.0), (-10.5, -11.0, 0.8)):
    b.blob("Leaf", (x, y, 0.45 * s), (1.5 * s, 1.2 * s, 0.95 * s), seg=8, rings=4)
# potted plant by the engawa (a certain "cat")
b.cyl("Pot", (MX + 7.5, ey - 1.0, FL + 0.25), 0.28, 0.5, seg=10, r2=0.22)
b.blob("Leaf", (MX + 7.5, ey - 1.0, FL + 0.75), (0.75, 0.75, 0.6), seg=8, rings=4)

col = get_col("KiraHouse")
made = b.build(col, outline_keys=("Plaster", "DarkWood", "Tile", "Earth", "Wood", "Concrete", "Shutter", "Pine", "Leaf", "Bark", "Stone"),
               bevel_keys=("Plaster", "Earth", "Concrete"))
print(sorted(made.items()))
