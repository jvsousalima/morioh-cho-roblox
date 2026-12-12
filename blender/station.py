# Shinmori Station (anime-faithful western-style station). Needs morioh_kit.py exec'd first.
# Layout (metres, front = -Y = plaza side, back = +Y = tracks):
#   arcade wing x -36.5..-19.5 | corner tower x -19.5..-10.5 | gap | 2-storey hall x -8..34
#   (gaps so the blocks read as separate buildings; the wing must stay clear of R_School)
#   platform + canopy behind the hall (y 6.5..11), footbridge at the east end.
import math

PAL = {"Wall": "F1E4C8", "Wall2": "EAD5AE", "Trim": "FBF7EE", "Roof": "8A4B3C", "RoofRib": "713B2F",
       "Dome": "5FA59A", "DomeRib": "4A8A80", "Glass": "2E3D5C", "Wood": "6B4A3A", "Concrete": "B9B2A6",
       "Stone": "CFC4AE", "Metal": "4F5A66", "Accent": "B7463C", "Accent2": "3C6E8F", "Gold": "D9B45A",
       "Leaf": "5E9A4E", "Pot": "C46A3C", "Canopy": "D9D3C5", "Sign": "FBF7EE"}


def win(b, face, x, y, zc, w, h, arch=False, frame="Trim", glass="Glass", panes=2, sill=True, keystone=False, hood=None):
    n = {"S": (0, -1), "N": (0, 1), "W": (-1, 0), "E": (1, 0)}[face]
    alongX = face in ("S", "N")
    t = (1, 0) if alongX else (0, 1)

    def P(du, dz, dn):
        return (x + t[0] * du + n[0] * dn, y + t[1] * du + n[1] * dn, zc + dz)

    def Bx(g, du, dz, dn, sw, sh, sd):
        b.box(g, P(du, dz, dn), (sw, sd, sh) if alongX else (sd, sw, sh))
    ax = 'Y' if alongX else 'X'
    Bx(glass, 0, 0, 0.05, w, h, 0.06)
    tk = 0.1
    Bx(frame, 0, -h / 2 - tk / 2, 0.06, w + 2 * tk, tk, 0.12)
    Bx(frame, -w / 2 - tk / 2, 0, 0.06, tk, h, 0.12)
    Bx(frame, w / 2 + tk / 2, 0, 0.06, tk, h, 0.12)
    for i in range(1, panes):
        Bx(frame, -w / 2 + w * i / panes, 0, 0.08, 0.06, h, 0.08)
    if arch:
        b.cyl(frame, P(0, h / 2, 0.04), w / 2 + tk, 0.1, axis=ax, seg=14)
        b.cyl(glass, P(0, h / 2, 0.08), w / 2, 0.05, axis=ax, seg=14)
        Bx(frame, 0, h / 2, 0.1, w, 0.06, 0.06)
        if keystone:
            Bx(frame, 0, h / 2 + w / 2 + 0.1, 0.1, 0.32, 0.42, 0.14)
    else:
        Bx(frame, 0, h / 2 + tk / 2, 0.06, w + 2 * tk, tk, 0.12)
    if sill:
        Bx(frame, 0, -h / 2 - 0.14, 0.12, w + 0.4, 0.08, 0.22)
    if hood:
        Bx(hood, 0, h / 2 + 0.25, 0.2, w + 0.4, 0.1, 0.36)


def column(b, x, y, z0, h, r=0.28, g="Trim"):
    b.box(g, (x, y, z0 + 0.12), (r * 2.6, r * 2.6, 0.24))
    b.cyl(g, (x, y, z0 + h / 2), r, h - 0.4, seg=10)
    b.box(g, (x, y, z0 + h - 0.12), (r * 2.8, r * 2.8, 0.24))


def dome(b, x, y, z, r, rib=True, g="Dome", rg="DomeRib", hscale=1.0):
    b.blob(g, (x, y, z), (2 * r, 2 * r, 2 * r * hscale), seg=16, rings=8)
    if rib:
        for i in range(8):
            a = math.pi * 2 * i / 8
            b.box(rg, (x + math.cos(a) * r * 0.62, y + math.sin(a) * r * 0.62, z + r * hscale * 0.72),
                  (0.12, 0.14, r * hscale * 0.95), rz=a, ry=-math.atan2(r * 0.7, r * hscale * 0.9) * 0.95)


def station(b):
    # ---------- plinth / forecourt step ----------
    b.box("Stone", (-1.25, -7.4, 0.12), (72.3, 2.0, 0.24))
    # ---------- main hall ----------
    hx0, hx1, hy0, hy1 = -8.0, 34.0, -6.5, 6.5
    hcx, HW, HD, HZ = (hx0 + hx1) / 2, hx1 - hx0, hy1 - hy0, 8.4
    b.rprism("Stone", (hcx, 0, 0.6), HW + 0.3, HD + 0.3, 1.2, r=0.2)
    b.rprism("Wall", (hcx, 0, HZ / 2), HW, HD, HZ, r=0.15)
    b.rprism("Trim", (hcx, 0, 4.3), HW + 0.2, HD + 0.2, 0.25, r=0.2)        # string course
    b.rprism("Trim", (hcx, 0, HZ - 0.2), HW + 0.5, HD + 0.5, 0.5, r=0.3)    # cornice
    b.rprism("Trim", (hcx, 0, HZ + 0.1), HW + 0.8, HD + 0.8, 0.14, r=0.4)
    b.hip_roof("Roof", hcx, 0, HW, HD, HZ + 0.15, 24, ov=0.7, ridge_g="RoofRib", rib_g="RoofRib")
    # pilasters
    for x in (hx0 + 0.3, hx0 + 9, hx0 + 22, hx0 + 31, hx1 - 0.3):
        b.box("Trim", (x, hy0 - 0.05, HZ / 2), (0.6, 0.2, HZ - 0.4))
    # central entrance pavilion with pediment
    px, pw = 13.0, 11.0
    b.rprism("Wall", (px, hy0 - 0.8, 5.0), pw, 1.8, 10.0, r=0.12)
    b.rprism("Trim", (px, hy0 - 0.8, 10.1), pw + 0.5, 2.3, 0.3, r=0.2)
    rise = 2.4
    b.poly("Wall", [(px - pw / 2 - 0.2, hy0 - 1.7, 10.25), (px + pw / 2 + 0.2, hy0 - 1.7, 10.25), (px, hy0 - 1.7, 10.25 + rise),
                    (px - pw / 2 - 0.2, hy0 + 0.6, 10.25), (px + pw / 2 + 0.2, hy0 + 0.6, 10.25), (px, hy0 + 0.6, 10.25 + rise)],
           [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
    sl = math.hypot(pw / 2 + 0.4, rise)
    for sx in (-1, 1):
        b.box("Roof", (px + sx * (pw / 4 + 0.1), hy0 - 0.55, 10.25 + rise / 2 + 0.12), (sl + 0.3, 2.7, 0.18), ry=sx * math.atan2(rise, pw / 2 + 0.4))
    b.cyl("Trim", (px, hy0 - 1.75, 11.05), 0.7, 0.12, axis='Y', seg=16)       # oculus in pediment
    b.cyl("Glass", (px, hy0 - 1.8, 11.05), 0.5, 0.1, axis='Y', seg=16)
    # big arched entrance: 3 bays
    for i, dx in enumerate((-3.4, 0, 3.4)):
        win(b, "S", px + dx, hy0 - 1.7, 2.6, 2.4, 3.6, arch=True, panes=3, sill=False, keystone=True)
    b.box("Concrete", (px, hy0 - 2.6, 0.2), (pw + 1.0, 1.8, 0.4))
    b.box("Concrete", (px, hy0 - 3.3, 0.08), (pw + 2.0, 1.2, 0.16))
    # sign board (lettering added in Roblox)
    b.box("Sign", (px, hy0 - 1.78, 6.6), (7.6, 0.12, 1.3))
    b.box("Trim", (px, hy0 - 1.75, 6.6), (8.0, 0.1, 1.6))
    # clock above sign
    b.cyl("Gold", (px, hy0 - 1.78, 8.75), 0.85, 0.1, axis='Y', seg=20)
    b.cyl("Trim", (px, hy0 - 1.84, 8.75), 0.72, 0.06, axis='Y', seg=20)
    b.box("Metal", (px, hy0 - 1.9, 8.95), (0.08, 0.04, 0.5))
    b.box("Metal", (px + 0.18, hy0 - 1.9, 8.75), (0.4, 0.04, 0.07))
    # hall windows: ground arched, upper rect with hoods
    for x in (-4.5, 1.0, 25.0, 30.5):
        win(b, "S", x, hy0, 2.4, 1.8, 2.6, arch=True, panes=2, keystone=True)
        win(b, "S", x, hy0, 6.3, 1.6, 1.6, hood="Trim")
    for x in (-4.5, 3.5, 13.0, 22.5, 30.5):
        win(b, "N", x, hy1, 2.4, 1.8, 2.6, arch=True, panes=2)
        win(b, "N", x, hy1, 6.3, 1.6, 1.6, hood="Trim")
    for y in (-3.0, 0.0, 3.0):
        win(b, "E", hx1, y, 2.4, 1.6, 2.6, arch=True)
        win(b, "E", hx1, y, 6.3, 1.4, 1.6, hood="Trim")
    # ---------- corner tower (left) ----------
    tx, ty = -15.0, -1.5
    TS = 9.0
    b.rprism("Stone", (tx, ty, 0.6), TS + 0.4, TS + 0.4, 1.2, r=1.7, seg=1)
    b.rprism("Wall", (tx, ty, 4.75), TS, TS, 9.5, r=1.5, seg=1)               # chamfered square, floors 1-2
    b.rprism("Trim", (tx, ty, 4.75), TS + 0.2, TS + 0.2, 0.25, r=1.55, seg=1)
    b.rprism("Trim", (tx, ty, 9.55), TS + 0.6, TS + 0.6, 0.45, r=1.7, seg=1)
    # quoins on chamfers
    for sx in (-1, 1):
        for sy in (-1, 1):
            for k in range(6):
                b.box("Trim", (tx + sx * (TS / 2 - 0.75), ty + sy * (TS / 2 - 0.75), 1.6 + k * 1.3), (0.5, 1.6, 0.5), rz=math.radians(45 * sx * sy))
    win(b, "S", tx, ty - TS / 2, 6.6, 1.6, 2.0, arch=True, keystone=True)
    win(b, "W", tx - TS / 2, ty, 6.6, 1.6, 2.0, arch=True, keystone=True)
    win(b, "W", tx - TS / 2, ty, 2.6, 1.6, 2.2, arch=True)
    win(b, "N", tx, ty + TS / 2, 6.6, 1.6, 2.0, arch=True)
    # 3rd floor octagon
    b.cyl("Wall", (tx, ty, 11.6), 3.9, 4.0, seg=8, rz=math.pi / 8)
    b.cyl("Trim", (tx, ty, 13.65), 4.2, 0.35, seg=8, rz=math.pi / 8)
    b.cyl("Trim", (tx, ty, 9.85), 4.15, 0.25, seg=8, rz=math.pi / 8)
    for i in range(8):
        a = math.pi * 2 * i / 8
        cx, cy = tx + math.cos(a) * 3.62, ty + math.sin(a) * 3.62
        b.box("Glass", (cx, cy, 11.8), (0.06, 1.3, 1.9), rz=a)
        b.cyl("Glass", (cx, cy, 12.75), 0.65, 0.06, axis='X', seg=10, rz=a)
        b.box("Trim", (cx + math.cos(a) * 0.05, cy + math.sin(a) * 0.05, 10.75), (0.12, 1.6, 0.12), rz=a)
    # dome + lantern + finial
    dome(b, tx, ty, 13.8, 3.7, hscale=0.95)
    b.cyl("Trim", (tx, ty, 17.4), 1.25, 0.25, seg=8, rz=math.pi / 8)
    for i in range(8):
        a = math.pi * 2 * i / 8 + math.pi / 8
        b.cyl("Trim", (tx + math.cos(a) * 1.0, ty + math.sin(a) * 1.0, 18.25), 0.11, 1.5, seg=6)
    b.cyl("Glass", (tx, ty, 18.25), 0.8, 1.5, seg=8)
    b.cyl("Trim", (tx, ty, 19.1), 1.3, 0.22, seg=8, rz=math.pi / 8)
    dome(b, tx, ty, 19.2, 1.1, rib=False)
    b.cyl("Gold", (tx, ty, 20.6), 0.2, 0.6, seg=8)
    b.blob("Gold", (tx, ty, 21.0), (0.35, 0.35, 0.35), seg=8, rings=5)
    b.cyl("Gold", (tx, ty, 21.6), 0.04, 1.1, seg=4)
    # portico with small dome at tower base (front)
    pty = ty - TS / 2 - 1.6
    b.box("Stone", (tx, pty, 0.15), (5.2, 3.6, 0.3))
    for sx in (-1, 1):
        for sy in (-1, 1):
            column(b, tx + sx * 1.9, pty + sy * 1.2, 0.3, 3.6, r=0.22)
    b.rprism("Trim", (tx, pty, 4.1), 5.0, 3.4, 0.5, r=0.4)
    b.cyl("Wall", (tx, pty, 4.55), 1.5, 0.45, seg=12)
    dome(b, tx, pty, 4.75, 1.45, hscale=0.85)
    b.blob("Gold", (tx, pty, 6.15), (0.3, 0.3, 0.3), seg=8, rings=5)
    b.box("Wood", (tx, ty - TS / 2 - 0.05, 1.6), (1.8, 0.12, 2.6))           # tower door
    b.cyl("Wood", (tx, ty - TS / 2 - 0.05, 2.9), 0.9, 0.12, axis='Y', seg=12)
    # ---------- shopping arcade (left wing) ----------
    ax0, ax1, ay0, ay1 = -36.5, -19.5, -5.0, 5.0
    acx, AW, AD, AZ = (ax0 + ax1) / 2, ax1 - ax0, ay1 - ay0, 5.2
    b.rprism("Wall2", (acx, 0.5, AZ / 2), AW, AD - 1.0, AZ, r=0.15)
    b.rprism("Trim", (acx, 0.0, AZ + 0.2), AW + 0.4, AD + 0.6, 0.4, r=0.25)
    b.rprism("Wall2", (acx, 0.0, AZ + 0.75), AW + 0.1, AD + 0.4, 0.7, r=0.2)   # parapet
    b.rprism("Trim", (acx, 0.0, AZ + 1.15), AW + 0.3, AD + 0.6, 0.12, r=0.25)
    # colonnade with arches along the front walkway
    n = 6
    for i in range(n + 1):
        x = ax0 + 0.5 + i * (AW - 1.0) / n
        b.box("Wall2", (x, ay0 - 0.2, 2.2), (0.7, 0.7, 4.4))
    for i in range(n):
        x = ax0 + 0.5 + (i + 0.5) * (AW - 1.0) / n
        span = (AW - 1.0) / n - 0.7
        b.box("Wall2", (x, ay0 - 0.2, 4.7), (span + 0.1, 0.7, 1.0))
        b.cyl("Wall2", (x, ay0 - 0.2, 3.6), span / 2, 0.68, axis='Y', seg=12)   # arch spandrel fill
    b.box("Stone", (acx, ay0, 0.1), (AW, 2.2, 0.2))
    # shopfronts behind the arcade, colourful awnings
    cols = ("Accent", "Accent2", "Gold", "Accent", "Accent2", "Accent")
    for i in range(n):
        x = ax0 + 0.5 + (i + 0.5) * (AW - 1.0) / n
        span = (AW - 1.0) / n - 0.9
        win(b, "S", x, ay0 + 1.0, 1.55, span, 2.3, panes=2, sill=False)
        b.box(cols[i], (x, ay0 + 0.55, 3.15), (span + 0.2, 0.9, 0.08), rx=math.radians(-20))
        b.box("Trim", (x, ay0 + 0.95, 3.55), (span, 0.08, 0.45))
    for y in (-2.0, 2.0):
        win(b, "W", ax0, y, 2.4, 1.6, 2.0, arch=True)
    # ---------- platform, canopy, footbridge ----------
    b.box("Concrete", (13.0, 8.75, 0.5), (50.0, 4.5, 1.0))
    b.box("Accent2", (13.0, 10.95, 1.0), (50.0, 0.14, 0.04))               # tactile edge strip
    b.box("Gold", (13.0, 10.75, 1.01), (50.0, 0.3, 0.02))
    for x in range(-8, 36, 5):
        b.cyl("Metal", (x, 9.2, 2.6), 0.12, 3.2, seg=8)
    b.box("Canopy", (13.0, 8.8, 4.3), (50.4, 4.8, 0.16), rx=math.radians(-6))
    b.box("Metal", (13.0, 11.1, 4.0), (50.4, 0.12, 0.3))
    for x in (-2, 10, 22):
        b.box("Wood", (x, 8.2, 1.45), (2.2, 0.5, 0.08))
        b.box("Metal", (x, 8.2, 1.2), (2.0, 0.08, 0.4))
    # footbridge over the tracks at the east end
    fx = 31.0
    for yy in (9.0, 19.5):
        b.rprism("Wall", (fx, yy, 4.2), 3.4, 3.4, 8.4, r=0.3)
        b.rprism("Roof", (fx, yy, 8.55), 3.9, 3.9, 0.3, r=0.4)
        win(b, "W", fx - 1.7, yy, 4.2, 1.0, 1.6)
    b.box("Wall", (fx, 14.25, 6.9), (2.6, 7.2, 2.2))
    b.box("Roof", (fx, 14.25, 8.1), (3.2, 7.6, 0.2))
    for sx in (-1, 1):
        b.box("Glass", (fx + sx * 1.31, 14.25, 7.1), (0.06, 6.6, 0.9))
    b.box("Concrete", (fx, 14.25, 5.7), (2.8, 7.4, 0.3))
    # ---------- forecourt details (planters, lamps, bike rack) ----------
    for x in (-27, -6, 4.5, 21.5, 32):
        b.rprism("Stone", (x, -8.8, 0.35), 2.4, 1.2, 0.7, r=0.4)
        b.blob("Leaf", (x - 0.5, -8.8, 0.95), (1.0, 0.9, 0.7), seg=7, rings=4)
        b.blob("Leaf", (x + 0.5, -8.8, 0.95), (1.0, 0.9, 0.7), seg=7, rings=4)
    for x in (-20.0, -9.25, 7.0, 19.0):
        b.cyl("Metal", (x, -9.5, 2.0), 0.08, 4.0, seg=6)
        b.box("Metal", (x, -9.5, 4.0), (0.8, 0.08, 0.08))
        for sx in (-1, 1):
            b.blob("Trim", (x + sx * 0.4, -9.5, 3.85), (0.36, 0.36, 0.42), seg=8, rings=5)


def run():
    col = get_col("Station")
    b = B("Stn", PAL)
    station(b)
    made = b.build(col, outline_keys=("Wall", "Wall2", "Roof", "Dome", "Stone", "Concrete", "Accent", "Accent2", "Canopy", "Leaf", "Trim"))
    return col, made
