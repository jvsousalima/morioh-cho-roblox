# Iconic residences: protagonist's family house, abandoned Victorian mansion, mangaka's modern house.
# Needs morioh_kit.py exec'd first. Front = -Y, origin = footprint centre at ground.
import math, random


def wwin(b, face, x, y, zc, w, h, frame="Trim", glass="Glass", panes=2, sill=True, arch=False, board=None):
    """window on an arbitrary wall plane. face S/N/W/E; (x, y) on the wall surface."""
    n = {"S": (0, -1), "N": (0, 1), "W": (-1, 0), "E": (1, 0)}[face]
    alongX = face in ("S", "N")
    t = (1, 0) if alongX else (0, 1)

    def P(du, dz, dn):
        return (x + t[0] * du + n[0] * dn, y + t[1] * du + n[1] * dn, zc + dz)

    def Bx(g, du, dz, dn, sw, sh, sd, ry=0.0):
        if alongX:
            b.box(g, P(du, dz, dn), (sw, sd, sh), ry=ry)
        else:
            b.box(g, P(du, dz, dn), (sd, sw, sh), rx=-ry)
    Bx(glass, 0, 0, 0.04, w, h, 0.06)
    tk = 0.1
    Bx(frame, 0, -h / 2 - tk / 2, 0.06, w + 2 * tk, tk, 0.12)
    if not arch:
        Bx(frame, 0, h / 2 + tk / 2, 0.06, w + 2 * tk, tk, 0.12)
    Bx(frame, -w / 2 - tk / 2, 0, 0.06, tk, h, 0.12)
    Bx(frame, w / 2 + tk / 2, 0, 0.06, tk, h, 0.12)
    for i in range(1, panes):
        Bx(frame, -w / 2 + w * i / panes, 0, 0.08, 0.06, h, 0.08)
    if arch:
        ax = 'Y' if alongX else 'X'
        b.cyl(frame, P(0, h / 2, 0.04), w / 2 + tk, 0.1, axis=ax, seg=12)
        b.cyl(glass, P(0, h / 2, 0.08), w / 2, 0.05, axis=ax, seg=12)
    if sill:
        Bx(frame, 0, -h / 2 - 0.14, 0.12, w + 0.35, 0.08, 0.22)
    if board:  # boarded up: planks + an X
        for k in range(3):
            Bx(board, 0, -h / 3 + k * h / 3, 0.14, w + 0.3, 0.22, 0.06)
        Bx(board, 0, 0, 0.18, math.hypot(w, h) * 0.95, 0.2, 0.06, ry=math.atan2(h, w))
        Bx(board, 0, 0, 0.2, math.hypot(w, h) * 0.95, 0.2, 0.06, ry=-math.atan2(h, w))


# =====================================================================
# Protagonist family house: western 3 storeys, double garage left of entrance
# =====================================================================
HOME_PAL = {"Wall": "F1E6D2", "Wall2": "E4D6BC", "Trim": "FBF7EE", "Roof": "46536B", "RoofRib": "394459",
            "Glass": "2E3D5C", "Wood": "7A4E36", "Concrete": "B9B2A6", "Stone": "CFC4AE", "Metal": "4F5A66",
            "Garage": "DCD6CA", "Leaf": "5E9A4E", "Flower": "F28CB1", "Pot": "C46A3C", "Sign": "FBF7EE", "Brick": "A65A42"}


def home(b):
    W, D, F1, F2 = 14.0, 10.5, 3.3, 6.4
    b.rprism("Stone", (0, 0, 0.25), W + 0.3, D + 0.3, 0.5, r=0.3)
    b.rprism("Wall", (0, 0, F2 / 2), W, D, F2, r=0.25)
    b.rprism("Brick", (-3.6, -0.1, F1 / 2 + 0.25), 6.6, D + 0.12, F1 - 0.5, r=0.28)     # brick base under garage wing
    b.rprism("Trim", (0, 0, F1 + 0.05), W + 0.2, D + 0.2, 0.24, r=0.35)
    b.rprism("Trim", (0, 0, F2), W + 0.35, D + 0.35, 0.3, r=0.4)
    # main gable roof (ridge along X) with attic = 3rd floor, plus a cross gable over the entrance
    rise = b.gable_roof("Roof", 0, 0, W, D, F2 + 0.1, 38, ov=0.7, rib_g="RoofRib", ridge_g="RoofRib")
    for sx in (-1, 1):
        b.gable_wall("Wall2", sx * W / 2, -D / 2, D / 2, F2 + 0.1, rise, t=0.25)
        wwin(b, "W" if sx < 0 else "E", sx * W / 2, 0, F2 + 1.6, 1.4, 1.3)
    cx = 2.6
    b.box("Wall2", (cx, -D / 2 + 0.6, F2 + 0.9), (4.2, 2.0, 2.0))
    crise = b.gable_roof("Roof", cx, -D / 2 + 0.9, 2.8, 4.2, F2 + 1.85, 40, ov=0.5, ridge_axis='Y', rib_g="RoofRib", ridge_g="RoofRib")
    b.poly("Wall2", [(cx - 2.1, -D / 2 - 0.42, F2 + 1.85), (cx + 2.1, -D / 2 - 0.42, F2 + 1.85), (cx, -D / 2 - 0.42, F2 + 1.85 + crise),
                     (cx - 2.1, -D / 2 - 0.2, F2 + 1.85), (cx + 2.1, -D / 2 - 0.2, F2 + 1.85), (cx, -D / 2 - 0.2, F2 + 1.85 + crise)],
           [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
    b.box("Wall2", (cx, -D / 2 - 0.3, F2 + 0.95), (4.2, 0.24, 1.8))
    wwin(b, "S", cx, -D / 2 - 0.42, F2 + 1.3, 1.6, 1.2, panes=2)
    # dormers on the main roof
    for x in (-4.0, -1.0):
        b.box("Wall2", (x, -D / 2 + 1.6, F2 + 1.25), (1.5, 1.6, 1.3))
        b.box("Glass", (x, -D / 2 + 0.78, F2 + 1.25), (0.9, 0.06, 0.8))
        for sx in (-1, 1):
            b.box("Roof", (x + sx * 0.42, -D / 2 + 1.5, F2 + 2.15), (1.05, 2.0, 0.12), ry=sx * math.radians(35))
    # double garage on the left
    for gx in (-5.3, -2.0):
        b.box("Garage", (gx, -D / 2 - 0.16, 1.5), (2.8, 0.1, 2.4))
        for k in range(6):
            b.box("Trim", (gx, -D / 2 - 0.22, 0.55 + k * 0.38), (2.8, 0.04, 0.04))
        b.box("Trim", (gx, -D / 2 - 0.2, 2.8), (3.1, 0.2, 0.2))
    b.box("Concrete", (-3.6, -D / 2 - 2.5, 0.05), (7.0, 5.0, 0.1))                  # driveway
    b.box("Wall", (-3.6, -D / 2 - 0.45, 3.0), (7.2, 0.9, 0.18))                      # little canopy over garage
    # entrance with porch, columns, steps; balcony above
    ex = 2.6
    b.box("Stone", (ex, -D / 2 - 1.2, 0.35), (3.6, 2.4, 0.7))
    for k in range(3):
        b.box("Stone", (ex, -D / 2 - 2.6 - k * 0.35, 0.12 + (2 - k) * 0.2), (2.4, 0.4, 0.24 + (2 - k) * 0.4))
    for sx in (-1, 1):
        b.cyl("Trim", (ex + sx * 1.6, -D / 2 - 2.1, 1.95), 0.16, 2.5, seg=10)
    b.box("Trim", (ex, -D / 2 - 1.2, F1 + 0.1), (3.8, 2.6, 0.25))
    for i in range(14):
        b.box("Metal", (ex - 1.75 + i * 0.27, -D / 2 - 2.4, F1 + 0.75), (0.04, 0.04, 0.9))
    b.box("Trim", (ex, -D / 2 - 2.45, F1 + 1.22), (3.7, 0.1, 0.08))
    b.box("Wood", (ex, -D / 2 - 0.06, 0.5 + 1.15), (1.3, 0.1, 2.3))
    b.box("Glass", (ex - 1.0, -D / 2 - 0.05, 1.7), (0.35, 0.06, 1.8))
    b.box("Glass", (ex + 1.0, -D / 2 - 0.05, 1.7), (0.35, 0.06, 1.8))
    b.cyl("Metal", (ex + 0.4, -D / 2 - 0.14, 1.6), 0.04, 0.1, axis='Y', seg=6)
    b.box("Sign", (ex + 1.4, -D / 2 - 0.06, 1.9), (0.5, 0.05, 0.25))                 # blank nameplate
    wwin(b, "S", ex, -D / 2, F1 + 1.4, 2.0, 2.0, panes=2, sill=False)             # balcony door
    # right side: bay window, kitchen door (side entrance), windows
    b.box("Wall", (W / 2 + 0.45, 1.2, 1.6), (0.9, 2.8, 1.8))
    b.box("Glass", (W / 2 + 0.92, 1.2, 1.75), (0.06, 2.3, 1.2))
    b.rprism("Roof", (W / 2 + 0.5, 1.2, 2.6), 1.2, 3.2, 0.14, r=0.3)
    b.box("Wood", (W / 2 + 0.06, -2.6, 1.55), (0.1, 0.9, 2.1))                      # kitchen entrance
    b.box("Stone", (W / 2 + 0.6, -2.6, 0.25), (1.2, 1.3, 0.5))
    for x in (-5.0, -2.0):
        wwin(b, "S", x, -D / 2, F1 + 1.5, 1.5, 1.4)
    wwin(b, "S", 5.8, -D / 2, 1.8, 1.4, 1.5)
    wwin(b, "S", 5.8, -D / 2, F1 + 1.5, 1.4, 1.4)
    for x in (-4.5, -1.5, 1.5, 4.5):
        wwin(b, "N", x, D / 2, 1.8, 1.4, 1.4)
        wwin(b, "N", x, D / 2, F1 + 1.5, 1.4, 1.4)
    wwin(b, "W", -W / 2, 2.0, F1 + 1.5, 1.4, 1.4)
    wwin(b, "E", W / 2, -0.5 + 3.5, F1 + 1.5, 1.4, 1.4)
    b.box("Brick", (-4.8, 2.6, F2 + 2.6), (0.8, 0.8, 3.0))   # chimney
    # front wall + gate posts + hedge + mailbox
    yW = -D / 2 - 5.3
    for x0, x1 in ((-W / 2 - 1.0, -7.5 + 0.2), (0.4 + 0.0, 1.3), (3.9, W / 2 + 1.0)):
        if x1 - x0 > 0.3:
            b.box("Stone", ((x0 + x1) / 2, yW, 0.55), (x1 - x0, 0.35, 1.1))
            b.box("Trim", ((x0 + x1) / 2, yW, 1.15), (x1 - x0 + 0.1, 0.45, 0.1))
    for x in (1.3, 3.9):
        b.box("Stone", (x, yW, 0.75), (0.55, 0.55, 1.5))
        b.box("Trim", (x, yW, 1.55), (0.7, 0.7, 0.1))
    b.box("Metal", (3.9, yW - 0.35, 1.0), (0.45, 0.3, 0.4))
    for x in (-6.8, 5.2, 6.4):
        b.blob("Leaf", (x, yW + 0.7, 0.9), (1.4, 1.0, 1.4), seg=7, rings=4)
    b.box("Stone", (ex, yW + 1.5, 0.04), (1.4, 3.0, 0.08))                         # path
    for x in (W / 2 + 1.5,):
        b.cyl("Wood", (x, D / 2 - 1.0, 1.4), 0.16, 2.8, seg=6)
        b.blob("Leaf", (x, D / 2 - 1.0, 3.2), (2.4, 2.4, 2.0), seg=8, rings=5)


# =====================================================================
# Abandoned Victorian mansion (3 storeys + attic, turret, boarded windows, weeds, iron fence)
# =====================================================================
MANSION_PAL = {"Wall": "8C9A8A", "Wall2": "7D8A7B", "Trim": "CFC8B4", "Roof": "3A3A42", "RoofRib": "2F2F36",
               "Glass": "2A3138", "Wood": "7A6650", "Board": "9C8366", "Brick": "8E4B3A", "Stone": "8F887A",
               "Metal": "2D2F33", "Weed": "6E8F45", "Weed2": "8AA352", "Sign": "F2EFE6", "Rust": "8A5A3C"}


def mansion(b):
    W, D, F = 15.0, 11.0, [0.8, 4.0, 7.1, 10.2]
    b.rprism("Stone", (0, 0, 0.4), W + 0.4, D + 0.4, 0.8, r=0.15)
    b.rprism("Wall", (0, 0, F[3] / 2), W, D, F[3], r=0.12)
    for z in [F[0] + 0.32 * i for i in range(int((F[3] - F[0]) / 0.32))]:
        b.rprism("Wall2", (0, 0, z), W + 0.04, D + 0.04, 0.045, r=0.14)                 # clapboards
    for k in (1, 2):
        b.rprism("Trim", (0, 0, F[k]), W + 0.2, D + 0.2, 0.25, r=0.2)
    b.rprism("Trim", (0, 0, F[3]), W + 0.4, D + 0.4, 0.35, r=0.3)
    # exposed brick patches where siding fell off
    for (x, y, z, w, h) in ((-5.0, -D / 2 - 0.04, 5.6, 2.2, 1.4), (4.5, -D / 2 - 0.04, 2.3, 1.6, 1.1), (1.5, -D / 2 - 0.04, 8.8, 1.8, 1.0)):
        b.box("Brick", (x, y, z), (w, 0.06, h))
    b.box("Brick", (W / 2 + 0.04, -2.0, 6.0), (0.06, 2.0, 1.6))
    # steep main roof + front cross gable (attic)
    rise = b.gable_roof("Roof", 0, 0, W, D, F[3] + 0.15, 48, ov=0.6, rib_g="RoofRib", ridge_g="RoofRib")
    for sx in (-1, 1):
        b.gable_wall("Wall", sx * W / 2, -D / 2, D / 2, F[3] + 0.15, rise, t=0.25)
    gx = -1.5
    b.box("Wall", (gx, -D / 2 + 0.8, F[3] + 1.4), (5.0, 2.4, 2.8))
    crise = b.gable_roof("Roof", gx, -D / 2 + 0.9, 2.8, 5.0, F[3] + 2.6, 52, ov=0.5, ridge_axis='Y', rib_g="RoofRib", ridge_g="RoofRib")
    b.poly("Wall", [(gx - 2.5, -D / 2 - 0.42, F[3] + 2.6), (gx + 2.5, -D / 2 - 0.42, F[3] + 2.6), (gx, -D / 2 - 0.42, F[3] + 2.6 + crise),
                    (gx - 2.5, -D / 2 - 0.2, F[3] + 2.6), (gx + 2.5, -D / 2 - 0.2, F[3] + 2.6), (gx, -D / 2 - 0.2, F[3] + 2.6 + crise)],
           [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
    b.box("Wall", (gx, -D / 2 - 0.3, F[3] + 1.3), (5.0, 0.24, 2.6))
    wwin(b, "S", gx, -D / 2 - 0.42, F[3] + 2.6, 1.0, 1.6, arch=True, board="Board")
    b.box("Trim", (gx, -D / 2 - 0.5, F[3] + 2.6 + crise - 0.4), (0.18, 0.12, 0.8))    # finial-ish
    # round turret on the front-right corner with a witch-hat cone
    tx, ty = W / 2 - 0.6, -D / 2 + 0.6
    b.cyl("Wall", (tx, ty, F[3] / 2 + 0.6), 2.0, F[3] + 1.2, seg=12)
    for k in (1, 2, 3):
        b.cyl("Trim", (tx, ty, F[k] + (0.6 if k == 3 else 0)), 2.12, 0.22, seg=12)
    b.cyl("Roof", (tx, ty, F[3] + 3.1), 2.4, 3.8, seg=12, r2=0.05)
    b.cyl("Metal", (tx, ty, F[3] + 5.4), 0.05, 1.2, seg=4)
    for k in range(3):
        for a in (-0.9, -0.2, 0.5):
            ang = -math.pi / 2 + a
            wx, wy = tx + math.cos(ang) * 2.02, ty + math.sin(ang) * 2.02
            b.box("Glass", (wx, wy, F[k] + 1.6), (0.7, 0.06, 1.3), rz=ang + math.pi / 2)
            b.box("Board", (wx + math.cos(ang) * 0.08, wy + math.sin(ang) * 0.08, F[k] + 1.6), (0.9, 0.06, 0.22), rz=ang + math.pi / 2)
    # porch: sagging roof, columns (one broken), steps, boarded door
    b.box("Wood", (-1.5, -D / 2 - 1.6, F[0] - 0.05), (6.4, 3.2, 0.15))
    b.box("Roof", (-1.5, -D / 2 - 1.6, 3.75), (6.8, 3.6, 0.15), rx=math.radians(-9), ry=math.radians(2.5))
    for x, h in ((-4.5, 2.9), (-2.5, 2.9), (-0.5, 2.9), (1.5, 1.6)):
        b.cyl("Trim", (x, -D / 2 - 3.0, F[0] + h / 2), 0.15, h, seg=8)
    b.box("Trim", (1.4, -D / 2 - 3.3, 0.25), (0.3, 1.4, 0.3), rz=0.7)                 # fallen column piece
    for k in range(3):
        b.box("Stone", (-1.5, -D / 2 - 3.5 - k * 0.35, 0.13 + (2 - k) * 0.22), (2.2, 0.4, 0.26 + (2 - k) * 0.44))
    b.box("Wood", (-1.5, -D / 2 - 0.06, F[0] + 1.2), (1.4, 0.1, 2.4))
    for k in range(4):
        b.box("Board", (-1.5, -D / 2 - 0.14, F[0] + 0.5 + k * 0.55), (1.8, 0.06, 0.24), ry=math.radians((-1) ** k * 6))
    b.box("Board", (-1.5, -D / 2 - 0.2, F[0] + 1.2), (2.6, 0.06, 0.24), ry=math.radians(55))
    # windows: all boarded up
    for k in range(3):
        for x in (-5.5, -3.2, 1.6, 4.0):
            if k == 0 and x in (-3.2,):
                continue
            wwin(b, "S", x, -D / 2, F[k] + 1.6, 1.1, 1.8, board="Board", arch=(k == 2))
        for y in (-2.5, 2.5):
            wwin(b, "W", -W / 2, y, F[k] + 1.6, 1.1, 1.8, board="Board")
            wwin(b, "E", W / 2, y + 1.2, F[k] + 1.6, 1.1, 1.8, board="Board")
        for x in (-4.5, 0, 4.5):
            wwin(b, "N", x, D / 2, F[k] + 1.6, 1.1, 1.8, board="Board")
    # chimneys
    for x in (-5.5, 3.0):
        b.box("Brick", (x, 1.5, F[3] + 3.6), (1.0, 1.0, 3.2))
        b.box("Stone", (x, 1.5, F[3] + 5.25), (1.2, 1.2, 0.15))
    # overgrown weeds hugging the walls and yard
    r = random.Random(13)
    for i in range(70):
        side = r.choice(("S", "N", "W", "E", "Y", "Y"))
        if side == "S":
            x, y = r.uniform(-W / 2, W / 2), -D / 2 - r.uniform(0.2, 1.0)
        elif side == "N":
            x, y = r.uniform(-W / 2, W / 2), D / 2 + r.uniform(0.2, 1.0)
        elif side == "W":
            x, y = -W / 2 - r.uniform(0.2, 1.0), r.uniform(-D / 2, D / 2)
        elif side == "E":
            x, y = W / 2 + r.uniform(0.2, 1.0), r.uniform(-D / 2, D / 2)
        else:
            x, y = r.uniform(-W / 2 - 2.5, W / 2 + 2.5), -D / 2 - r.uniform(3.8, 7.5)
        s = r.uniform(0.6, 1.4)
        b.blob(r.choice(("Weed", "Weed2")), (x, y, s * 0.35), (s, s, s * 0.8), seg=6, rings=4)
    for i in range(6):     # ivy climbing the left wall
        b.blob("Weed", (-W / 2 - 0.1, -3.0 + i * 0.9, 1.2 + i * 1.3), (0.4, 1.4, 1.6), seg=6, rings=4)
    # iron fence + gate (gate sign added in Roblox)
    fy = -D / 2 - 8.5
    for x in [(-W / 2 - 2.5) + i * 0.3 for i in range(int((W + 5.0) / 0.3) + 1)]:
        if abs(x + 1.5) < 1.6:
            continue
        b.box("Metal", (x, fy, 0.95), (0.05, 0.05, 1.9))
        b.box("Metal", (x, fy, 1.95), (0.08, 0.08, 0.14))
    for x0, x1 in ((-W / 2 - 2.5, -3.1), (0.1, W / 2 + 2.5)):
        for z in (0.3, 1.7):
            b.box("Metal", ((x0 + x1) / 2, fy, z), (x1 - x0, 0.06, 0.06))
    for x in (-3.1, 0.1):
        b.box("Stone", (x, fy, 1.2), (0.6, 0.6, 2.4))
        b.blob("Stone", (x, fy, 2.55), (0.5, 0.5, 0.5), seg=8, rings=5)
    b.box("Rust", (-2.3, fy - 0.4, 0.95), (1.5, 0.05, 1.8), rz=math.radians(-35))   # gate leaf hanging open
    b.box("Rust", (-0.7, fy, 0.9), (1.5, 0.05, 1.7), rz=math.radians(4))
    b.box("Sign", (-0.7, fy - 0.06, 1.2), (0.9, 0.04, 0.6))                         # "keep out" sign board


# =====================================================================
# Mangaka's modern house (bright, large, studio upstairs with big glass)
# =====================================================================
ROHAN_PAL = {"Wall": "F6F5F0", "Wall2": "E2E0DA", "Trim": "FFFFFF", "Dark": "3B3F46", "Glass": "34485E",
             "Wood": "B98A5E", "Concrete": "C2BDB3", "Stone": "D6D0C4", "Metal": "4F5A66", "Leaf": "5E9A4E",
             "Leaf2": "77B35A", "Accent": "C8553D", "Water": "7EC8E3", "Sign": "FFFFFF"}


def rohan(b):
    b.rprism("Stone", (0, 0, 0.2), 15.6, 12.4, 0.4, r=0.5)
    # ground volume
    b.rprism("Wall", (-1.0, 0.5, 1.9), 12.0, 10.5, 3.4, r=0.5)
    # upper studio volume, shifted and cantilevered, big glass studio front
    b.rprism("Wall", (1.4, -0.3, 5.5), 11.0, 10.0, 3.8, r=0.6)
    b.rprism("Dark", (1.4, -0.3, 3.55), 11.3, 10.3, 0.2, r=0.7)
    b.rprism("Dark", (1.4, -0.3, 7.5), 11.4, 10.4, 0.25, r=0.7)
    b.box("Glass", (0.6, -5.33, 5.5), (7.6, 0.06, 3.0))
    for i in range(6):
        b.box("Dark", (-3.2 + i * 1.52, -5.38, 5.5), (0.1, 0.1, 3.05))
    b.box("Dark", (0.6, -5.38, 4.0), (7.8, 0.12, 0.1))
    # rooftop terrace with glass railing and pergola
    b.box("Glass", (1.4, -5.3, 8.1), (11.0, 0.05, 0.95))
    for x in (-3.0, 1.0, 5.0):
        b.box("Wood", (x, -2.5, 9.1), (0.15, 0.15, 3.0))
    for y in (-4.5, -3.5, -2.5, -1.5, -0.5):
        b.box("Wood", (1.0, y, 10.65), (8.6, 0.12, 0.15))
    b.box("Dark", (-2.6, 2.5, 8.8), (3.0, 3.6, 2.6))                                 # stair hut
    # ground floor: wood-clad entrance recess, horizontal windows, sliding glass to garden
    b.box("Wood", (-4.0, -4.82, 1.8), (2.8, 0.12, 3.0))
    b.box("Dark", (-4.0, -4.9, 1.3), (1.0, 0.06, 2.2))
    b.box("Sign", (-3.0, -4.92, 1.9), (0.45, 0.04, 0.22))
    b.box("Glass", (1.5, -4.78, 2.2), (4.5, 0.06, 1.0))
    b.box("Dark", (1.5, -4.82, 1.65), (4.7, 0.1, 0.1))
    b.box("Glass", (5.02, 1.0, 1.7), (0.06, 6.0, 2.4))
    for y in (-2.0, 0, 2.0, 4.0):
        b.box("Dark", (5.06, y, 1.7), (0.08, 0.08, 2.4))
    for y in (-2.5, 2.5):
        b.box("Glass", (6.92, y, 5.5), (0.06, 2.4, 1.4))
        b.box("Glass", (-4.12, y + 0.5, 5.6), (0.06, 1.6, 1.4))
    for x in (-4.0, 0.0, 4.0):
        b.box("Glass", (x if x < 4 else 3.5, 5.78 if x > -4 else 5.78, 2.0), (2.0, 0.06, 1.1))
        b.box("Glass", (x + 1.4, 4.73, 5.6), (2.0, 0.06, 1.4))
    # wooden deck + garden on the east side, small pond, stepping path, trees
    b.box("Wood", (6.4, 1.0, 0.35), (2.6, 7.0, 0.12))
    b.rprism("Water", (9.0, 3.4, 0.1), 2.6, 1.8, 0.12, r=0.8)
    b.rprism("Stone", (9.0, 3.4, 0.08), 3.0, 2.2, 0.1, r=0.9)
    for i in range(5):
        b.cyl("Stone", (-4.0 + 0.1 * i, -5.6 - i * 0.75, 0.05), 0.32, 0.08, seg=10)
    for (x, y, s) in ((8.5, -3.5, 1.0), (-7.0, 4.0, 1.2), (9.0, 6.0, 0.9)):
        b.cyl("Wood", (x, y, 1.4 * s), 0.15 * s, 2.8 * s, seg=6)
        b.blob("Leaf", (x, y, 3.2 * s), (2.4 * s, 2.4 * s, 2.0 * s), seg=8, rings=5)
        b.blob("Leaf2", (x + 0.5, y - 0.3, 3.8 * s), (1.6 * s, 1.6 * s, 1.4 * s), seg=8, rings=5)
    # low white wall along the street with the house number board
    for x0, x1 in ((-8.0, -5.2), (-2.8, 8.0)):
        b.rprism("Wall2", ((x0 + x1) / 2, -7.4, 0.6), x1 - x0, 0.35, 1.2, r=0.15)
    b.box("Accent", (2.0, -7.62, 0.8), (0.6, 0.05, 0.35))
    for x in range(-2, 8, 2):
        b.blob("Leaf2", (x + 0.5, -6.7, 0.7), (1.2, 0.9, 1.0), seg=7, rings=4)


def run():
    out = {}
    for name, fn, pal, keys in (("Home", home, HOME_PAL, ("Wall", "Wall2", "Roof", "Stone", "Brick", "Garage", "Leaf", "Trim")),
                                ("Mansion", mansion, MANSION_PAL, ("Wall", "Roof", "Stone", "Brick", "Weed", "Weed2", "Board", "Trim")),
                                ("Rohan", rohan, ROHAN_PAL, ("Wall", "Wall2", "Dark", "Stone", "Wood", "Leaf", "Leaf2"))):
        col = get_col(name)
        b = B(name, pal)
        fn(b)
        b.build(col, outline_keys=keys)
        out[name] = col
    return out
