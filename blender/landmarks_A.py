# Landmarks grupo A (Soba, Sole, Luna, Sakura, SunMart, Maruta, Garota). Needs morioh_kit.py exec'd first (B, get_col, planar_uv...).
import math, random


# ============================================================ helpers
def rot(x, y, rz, u, v):
    c, s = math.cos(rz), math.sin(rz)
    return (x + u * c - v * s, y + u * s + v * c)


def wall(b, mat, a, c, t, H, ops=(), zb=0.0, glass="Glass", frame="Metal"):
    """axis-aligned wall from a to c (xy), thickness t, height H, openings ops=(u0,u1,z0,z1[,panes]) (u along the wall).
    panes>0 -> glass + frame inside the opening."""
    L = math.hypot(c[0] - a[0], c[1] - a[1])
    dx, dy = (c[0] - a[0]) / L, (c[1] - a[1]) / L

    def seg(g, u0, u1, z0, z1, tt=t):
        if u1 - u0 < 0.01 or z1 - z0 < 0.01:
            return
        px, py = a[0] + dx * (u0 + u1) / 2, a[1] + dy * (u0 + u1) / 2
        b.box(g, (px, py, zb + (z0 + z1) / 2), (abs(dx) * (u1 - u0) + abs(dy) * tt, abs(dy) * (u1 - u0) + abs(dx) * tt, z1 - z0))
    u = 0.0
    for op in sorted(ops, key=lambda o: o[0]):
        u0, u1, z0, z1 = op[:4]
        seg(mat, u, u0, 0, H)
        seg(mat, u0, u1, 0, z0)
        seg(mat, u0, u1, z1, H)
        u = u1
        n = op[4] if len(op) > 4 else 0
        if n:
            seg(glass, u0, u1, z0, z1, 0.05)
            ft = t + 0.06
            seg(frame, u0 - 0.04, u1 + 0.04, z0 - 0.05, z0 + 0.05, ft)
            seg(frame, u0 - 0.04, u1 + 0.04, z1 - 0.05, z1 + 0.05, ft)
            seg(frame, u0 - 0.04, u0 + 0.05, z0, z1, ft)
            seg(frame, u1 - 0.05, u1 + 0.04, z0, z1, ft)
            for i in range(1, n):
                um = u0 + (u1 - u0) * i / n
                seg(frame, um - 0.03, um + 0.03, z0, z1, ft)
    seg(mat, u, L, 0, H)


def parapet(b, mat, cap, W, D, zr, h=1.0, t=0.3, gaps=None):
    gaps = gaps or {}
    hx, hy = W / 2, D / 2
    sides = {'front': ((-hx, -hy + t / 2), (hx, -hy + t / 2)), 'back': ((-hx, hy - t / 2), (hx, hy - t / 2)),
             'left': ((-hx + t / 2, -hy), (-hx + t / 2, hy)), 'right': ((hx - t / 2, -hy), (hx - t / 2, hy))}
    for name, (a, c) in sides.items():
        g = gaps.get(name, [])
        wall(b, mat, a, c, t, h, [(g0, g1, 0, h) for g0, g1 in g], zb=zr)
        wall(b, cap, a, c, t + 0.12, 0.1, [(g0, g1, 0, 0.1) for g0, g1 in g], zb=zr + h)


def fire_escape(b, face, wp, u0, levels, mat="Metal", lane=0.95, PL=1.7, riser=0.26, tread=0.28):
    """metal fire escape zig-zag attached to a wall. face right(+x)/left(-x)/back(+y)/front(-y); wp = wall coordinate;
    u0 = start along wall (+u). levels = list of z (first = ground, no platform). Returns total span along u."""
    nf = len(levels) - 1
    nmax = max(int(math.ceil((levels[i + 1] - levels[i]) / riser)) for i in range(nf))
    L = nmax * tread
    PW = 2 * lane
    side = face in ('right', 'left')

    def bx(g, u, n, z, su, sn, sz):
        if face == 'right': x, y = wp + n, u
        elif face == 'left': x, y = wp - n, u
        elif face == 'back': x, y = u, wp + n
        else: x, y = u, wp - n
        b.box(g, (x, y, z), (sn, su, sz) if side else (su, sn, sz))
    near_c, far_c = u0 + PL / 2, u0 + PL + L + PL / 2
    for k in range(1, nf + 1):
        z = levels[k]
        uc = near_c if k % 2 == 0 else far_c
        bx(mat, uc, PW / 2, z - 0.04, PL, PW, 0.08)
        bx(mat, uc, PW / 2, z - 0.12, PL - 0.1, 0.08, 0.1)
        bx(mat, uc, PW, z + 0.95, PL, 0.04, 0.05)
        bx(mat, uc, PW, z + 0.5, PL, 0.03, 0.03)
        for du in (-PL / 2 + 0.03, 0, PL / 2 - 0.03):
            bx(mat, uc + du, PW, z + 0.5, 0.04, 0.04, 1.0)
        ue = uc - PL / 2 if k % 2 == 0 else uc + PL / 2          # the end away from the stairs
        bx(mat, ue, PW / 2, z + 0.95, 0.04, PW, 0.05)
        bx(mat, ue, PW / 2, z + 0.5, 0.03, PW, 0.03)
        for nn in (0.03, PW / 2, PW):
            bx(mat, ue, nn, z + 0.5, 0.04, 0.04, 1.0)
        for nn in (0.3, PW - 0.3):
            bx(mat, uc, nn, z - 0.4, 0.06, 0.06, 0.6)
    for i in range(nf):
        z0, z1 = levels[i], levels[i + 1]
        dz = z1 - z0
        n = int(math.ceil(dz / riser))
        run = L / n
        inner = (i % 2 == 0)
        nc = lane * 0.5 if inner else lane * 1.5
        ustart, d = (u0 + PL, 1) if inner else (u0 + PL + L, -1)
        for j in range(1, n + 1):
            ut = ustart + d * (j - 0.5) * run
            zt = z0 + dz * j / n
            bx(mat, ut, nc, zt - 0.03, run + 0.01, lane * 0.9, 0.06)
            for sn in (-1, 1):
                bx(mat, ut, nc + sn * lane * 0.46, zt - 0.17, run, 0.05, 0.34)
            rn = lane if inner else PW
            bx(mat, ut, rn, zt + 0.92, run + 0.01, 0.04, 0.04)
            if j % 4 == 1:
                bx(mat, ut, rn, zt + 0.46, 0.04, 0.04, 0.92)
        if True:
            bx(mat, ustart + d * L * 0.5, nc, z0 + dz * 0.5 - 0.4, L, 0.05, 0.05)
    return 2 * PL + L


def lantern(b, x, y, z, s=1.0, mat='Red', cap='Dark'):
    b.blob(mat, (x, y, z), (0.5 * s, 0.5 * s, 0.75 * s), seg=8, rings=4)
    b.cyl(cap, (x, y, z + 0.38 * s), 0.17 * s, 0.07, seg=8)
    b.cyl(cap, (x, y, z - 0.38 * s), 0.17 * s, 0.07, seg=8)
    b.cyl(cap, (x, y, z + 0.62 * s), 0.015, 0.4 * s, seg=4)


def stool(b, x, y, h=0.6, top="Red", leg="Metal", r=0.2):
    b.cyl(top, (x, y, h), r, 0.08, seg=8)
    b.cyl(leg, (x, y, h / 2), 0.035, h, seg=5)
    b.cyl(leg, (x, y, 0.03), 0.18, 0.04, seg=8)


def chair(b, x, y, rz=0.0, mat="Wood", seat_h=0.45, w=0.42):
    b.box(mat, (x, y, seat_h), (w, w, 0.05), rz=rz)
    bx_, by_ = rot(x, y, rz, 0, w / 2 - 0.02)
    b.box(mat, (bx_, by_, seat_h + 0.25), (w, 0.04, 0.45), rz=rz)
    for su in (-1, 1):
        for sv in (-1, 1):
            lx, ly = rot(x, y, rz, su * (w / 2 - 0.04), sv * (w / 2 - 0.04))
            b.box(mat, (lx, ly, seat_h / 2), (0.04, 0.04, seat_h), rz=rz)


def bike(b, x, y, rz=0.0, mat='Metal', tire='Dark', col='Red'):
    def Lc(u, v, z):
        px, py = rot(x, y, rz, u, v)
        return (px, py, z)
    for u in (-0.5, 0.5):
        b.cyl(tire, Lc(u, 0, 0.33), 0.33, 0.05, 'Y', seg=12, rz=rz)
        b.cyl(mat, Lc(u, 0, 0.33), 0.05, 0.07, 'Y', seg=6, rz=rz)
    b.box(col, Lc(0.0, 0, 0.62), (0.95, 0.04, 0.05), rz=rz)
    b.box(col, Lc(-0.1, 0, 0.5), (0.04, 0.04, 0.55), rz=rz, ry=0.35)
    b.box(col, Lc(0.35, 0, 0.7), (0.04, 0.04, 0.7), rz=rz, ry=-0.2)
    b.box(mat, Lc(0.45, 0, 1.02), (0.05, 0.5, 0.04), rz=rz)
    b.box(tire, Lc(-0.2, 0, 0.9), (0.28, 0.1, 0.06), rz=rz)
    b.box(mat, Lc(0.62, 0, 0.62), (0.3, 0.36, 0.26), rz=rz)


def plants(b, pts, pot="Pot", leaf="Leaf"):
    for x, y in pts:
        b.cyl(pot, (x, y, 0.22), 0.22, 0.44, seg=8, r2=0.17)
        b.blob(leaf, (x, y, 0.65), (0.6, 0.6, 0.55), seg=7, rings=4)


def hedge(b, x, y, L, axis='X', leaf="Leaf", h=0.9):
    n = max(2, int(L / 0.7))
    for i in range(n):
        t = -L / 2 + L * (i + 0.5) / n
        px, py = (x + t, y) if axis == 'X' else (x, y + t)
        b.blob(leaf, (px, py, h * 0.55), (0.85, 0.85, h), seg=7, rings=4)


def ac_unit(b, x, y, z, rz=0.0, body="Metal", fan="Dark"):
    b.box(body, (x, y, z), (0.9, 0.35, 0.6), rz=rz)
    fx, fy = rot(x, y, rz, 0.0, -0.18)
    b.cyl(fan, (fx, fy, z), 0.22, 0.04, 'Y', seg=10, rz=rz)


def downpipe(b, x, y, z_top, mat="Metal"):
    b.cyl(mat, (x, y, z_top / 2 + 0.05), 0.055, z_top - 0.1, seg=6)
    b.box(mat, (x, y, 0.12), (0.16, 0.16, 0.08))


def striped_awning(b, g1, g2, x0, x1, y_wall, z_hi, z_lo, depth, sw=0.5, valance=0.3, side=-1):
    """awning with stripes running down the slope. y_wall = wall face, side=-1 means projecting to -Y."""
    ang = math.atan2(z_hi - z_lo, depth)
    ln = math.hypot(depth, z_hi - z_lo)
    n = max(1, int(round((x1 - x0) / sw)))
    w = (x1 - x0) / n
    for i in range(n):
        x = x0 + (i + 0.5) * w
        g = g1 if i % 2 == 0 else g2
        b.box(g, (x, y_wall + side * depth / 2, (z_hi + z_lo) / 2), (w, ln, 0.06), rx=-side * ang * -1 if False else ang * (1 if side < 0 else -1))
        b.box(g, (x, y_wall + side * depth, z_lo - valance / 2 + 0.02), (w, 0.04, valance))


def gable_wall_y(b, g, y, x0, x1, z0, rise, t=0.2):
    """triangular gable infill in the XZ plane at y (ridge along Y)."""
    xm = (x0 + x1) / 2
    pts = [(x0, y - t / 2, z0), (x1, y - t / 2, z0), (xm, y - t / 2, z0 + rise),
           (x0, y + t / 2, z0), (x1, y + t / 2, z0), (xm, y + t / 2, z0 + rise)]
    b.poly(g, pts, [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)])


def arch_window(b, wallm, trim, glass, frame, xc, yw, w, z0, zs, t=0.3):
    """arched window on a FRONT (-Y) wall whose opening (rect up to zs+w/2) already exists. Fills spandrels, glass, ring."""
    r = w / 2
    ztop = zs + r
    n = 8
    sw = r / n
    for side in (-1, 1):
        for k in range(n):
            xa = xc + side * (k * sw)
            xb = xc + side * ((k + 1) * sw)
            xin = xc + side * (k * sw)          # inner edge (closer to center) is the HIGH point of this strip
            dxh = abs(xin - xc)
            zhi = zs + math.sqrt(max(r * r - dxh * dxh, 0.0))
            hgt = ztop - zhi
            if hgt > 0.02:
                b.box(wallm, ((xa + xb) / 2, yw, zhi + hgt / 2), (sw + 0.005, t, hgt))
    # corner pieces under the spandrels (outside the arch radius but below zs are part of the wall already)
    b.box(glass, (xc, yw, (z0 + zs) / 2), (w, 0.05, zs - z0))
    b.cyl(glass, (xc, yw, zs), r, 0.04, 'Y', seg=14)
    ry = -t / 2
    for i in range(12):
        a = math.radians((i + 0.5) * 15)
        cx = xc + (r + 0.07) * math.cos(a)
        cz = zs + (r + 0.07) * math.sin(a)
        b.box(trim, (cx, yw + ry, cz), (0.34, t + 0.08, 0.15), ry=math.pi / 2 - a)
    b.box(trim, (xc, yw + ry, ztop + 0.12), (0.34, t + 0.14, 0.34))
    for sx in (-1, 1):
        b.box(trim, (xc + sx * (r + 0.07), yw + ry, (z0 + zs) / 2), (0.15, t + 0.08, zs - z0))
        b.box(frame, (xc + sx * (r - 0.02), yw - t / 2 - 0.01, (z0 + zs) / 2), (0.05, 0.05, zs - z0))
    b.box(frame, (xc, yw - 0.04, (z0 + zs) / 2), (0.06, 0.08, zs - z0 + 0.0))
    b.box(frame, (xc, yw - 0.04, zs), (w, 0.08, 0.06))
    b.box(frame, (xc, yw - 0.04, (z0 + zs) / 2 - 0.2), (w, 0.07, 0.05))
    for a in (60, 120):
        ar = math.radians(a)
        b.box(frame, (xc + r * 0.5 * math.cos(ar), yw - 0.04, zs + r * 0.5 * math.sin(ar)), (0.05, 0.07, r), ry=math.pi / 2 - ar + math.pi / 2)
    b.box(trim, (xc, yw - t / 2 - 0.1, z0 - 0.07), (w + 0.55, 0.3, 0.14))


def mannequin(b, x, y, rz=0.0, cloth="Accent", skin="Skin", z=0.0):
    b.cyl("Metal", (x, y, z + 0.02), 0.25, 0.04, seg=8)
    b.cyl("Metal", (x, y, z + 0.5), 0.03, 0.95, seg=5)
    b.box(cloth, (x, y, z + 1.0), (0.36, 0.2, 0.45), rz=rz)
    b.box(cloth, (x, y, z + 0.78), (0.4, 0.22, 0.2), rz=rz)
    b.cyl("Metal", (x, y, z + 1.3), 0.05, 0.1, seg=5)
    b.blob(skin, (x, y, z + 1.45), (0.2, 0.2, 0.26), seg=7, rings=4)
    for sx in (-1, 1):
        px, py = rot(x, y, rz, sx * 0.22, 0)
        b.box(skin, (px, py, z + 0.98), (0.07, 0.07, 0.5), rz=rz)


def finish_lm(b, col, outline_keys, bevel_keys):
    made = b.build(col, outline_keys, bevel_keys)
    for o in list(col.objects):
        if o.name == b.prefix + "_Wall":
            planar_uv(o, 4.0, 8.0)
        elif o.name == b.prefix + "_Roof":
            planar_uv(o, 2.0, 2.0)
    return made


# ============================================================ 1. SOBA
PAL_SOBA = {"Wall": "4A3426", "Wall2": "E8DFC9", "Wood": "6B4A3A", "WoodL": "A67C52", "Roof": "6A727C", "RoofRib": "4E555D",
            "Concrete": "A8A39A", "Floor": "B08A5E", "Tatami": "B5C27A", "Glass": "A9D8E8", "Noren": "1F3A5F", "NorenW": "F4F4F0",
            "Red": "C9302C", "Dark": "2B2B33", "Sign": "F2E8CF", "Metal": "6B7178", "White": "F4F4F0", "Bamboo": "6FA05A",
            "Leaf": "5E9A4E", "Pot": "C46A3C", "Ceil": "C9A27A", "Lamp": "FFE2A0"}


def soba(b):
    W, D, H, t = 10.0, 9.0, 3.4, 0.25
    hw, hd = W / 2, D / 2
    zb = 0.1
    b.rprism("Concrete", (0, -1.2, 0.08), W + 3.4, D + 5.4, 0.16, r=0.6, seg=3)
    b.box("Floor", (0, 0, 0.18), (W - 0.3, D - 0.3, 0.04))
    wall(b, "Wall", (-hw, -hd), (hw, -hd), t, H, [(0.6, 3.2, 0.9, 2.4, 3), (4.0, 6.0, 0, 2.4), (6.8, 9.4, 0.9, 2.4, 3)], zb, frame="Wood")
    wall(b, "Wall", (-hw, hd), (hw, hd), t, H, [(1.2, 3.0, 1.2, 2.3, 2), (7.0, 8.0, 0, 2.2)], zb, frame="Wood")
    wall(b, "Wall", (-hw, -hd), (-hw, hd), t, H, [(1.4, 3.6, 1.0, 2.3, 2)], zb, frame="Wood")
    wall(b, "Wall", (hw, -hd), (hw, hd), t, H, [(2.5, 5.5, 1.0, 2.3, 3)], zb, frame="Wood")
    # facade details: plank battens, beams, door frame, lattice, sign
    for i in range(int(W / 0.6)):
        x = -hw + 0.3 + i * 0.6
        if abs(x) < 1.2:
            continue
        b.box("Wood", (x, -hd - 0.15, 0.55), (0.07, 0.05, 0.9))
    b.box("Wood", (0, -hd - 0.15, 1.02), (W, 0.08, 0.08))
    b.box("Wood", (0, -hd - 0.14, 3.33), (W + 0.3, 0.3, 0.22))
    b.box("Wood", (0, -hd - 0.14, 0.14), (W + 0.1, 0.22, 0.1))
    for sx in (-1, 1):
        b.box("Wood", (sx * 1.1, -hd - 0.1, 1.3), (0.2, 0.2, 2.5))
    b.box("Wood", (0, -hd - 0.1, 2.5), (2.4, 0.2, 0.18))
    b.box("Sign", (0, -hd - 0.14, 2.95), (3.0, 0.1, 0.55))
    b.box("Wood", (0, -hd - 0.1, 2.95), (3.2, 0.12, 0.7))
    for xc in (-3.1, 3.1):
        for i in range(12):
            b.box("Wood", (xc - 1.2 + i * 0.218, -hd - 0.12, 1.65), (0.05, 0.07, 1.5))
        for z in (0.95, 1.65, 2.35):
            b.box("Wood", (xc, -hd - 0.12, z), (2.7, 0.07, 0.06))
        b.box("Wood", (xc, -hd - 0.3, 0.86), (2.9, 0.4, 0.07))               # window shelf
        b.box("Wall2", (xc, -hd - 0.12, 2.65), (2.7, 0.06, 0.28))             # white plaster band above windows
    # noren curtains + pole
    for dx in (-0.68, 0.0, 0.68):
        b.box("Noren", (dx, -hd - 0.2, 2.07), (0.6, 0.03, 0.66))
        b.box("NorenW", (dx, -hd - 0.22, 2.2), (0.18, 0.02, 0.28))
        b.box("NorenW", (dx, -hd - 0.22, 1.82), (0.4, 0.02, 0.05))
    b.cyl("Wood", (0, -hd - 0.2, 2.43), 0.035, 2.3, 'X', seg=6)
    for sx in (-1, 1):
        lantern(b, sx * 1.9, -hd - 0.85, 2.15, 1.0)
        b.box("Wood", (sx * 1.9, -hd - 0.45, 2.85), (0.1, 0.9, 0.1))
        b.box("Wood", (sx * 1.9, -hd - 0.45, 2.7), (0.08, 0.08, 0.3), rx=0.0)
    # threshold + stepping stones
    b.box("Concrete", (0, -hd - 0.35, 0.12), (2.6, 0.7, 0.14))
    for i, (sx, sy) in enumerate(((0.0, -5.7), (0.15, -6.5), (-0.1, -7.3), (0.2, -8.0))):
        b.cyl("Concrete", (sx, sy, 0.19), 0.45, 0.06, seg=8)
    # downpipes
    for sx in (-1, 1):
        downpipe(b, sx * (hw + 0.12), -hd - 0.08, 3.0)
    # ---------- interior ----------
    z0 = 0.2
    # beams + ceiling
    b.box("Ceil", (0, 0, H + zb - 0.04), (W - 0.3, D - 0.3, 0.08))
    for i in range(8):
        b.box("Wood", (-hw + 0.8 + i * 1.2, 0, H + zb - 0.16), (0.16, D - 0.3, 0.16))
    for y in (-2.5, 0.5, 3.0):
        b.box("Wood", (0, y, H + zb - 0.3), (W - 0.3, 0.14, 0.14))
    for x, y in ((-3, -2.5), (3, -2.5), (-2, 2.5), (3, 2.5), (-3.5, 0.0), (3.5, 0.3)):
        b.blob("Lamp", (x, y, 2.55), (0.55, 0.55, 0.7), seg=8, rings=4)
        b.cyl("Dark", (x, y, 2.95), 0.015, 0.8, seg=4)
    # counter + stools
    b.box("WoodL", (-1.6, 0.6, 0.7), (5.4, 0.8, 1.0))
    b.box("Wood", (-1.6, 0.35, 1.26), (5.5, 1.1, 0.07))
    b.box("Wall", (-1.6, 0.18, 0.7), (5.4, 0.04, 0.95))
    for i in range(14):
        b.box("Wood", (-4.2 + i * 0.4, 0.15, 0.7), (0.06, 0.05, 0.9))
    for i in range(6):
        stool(b, -3.7 + i * 0.95, -0.45, 0.62, "Red", "Metal")
    for i in range(4):                                                     # bowls/cups on counter
        b.cyl("White", (-3.0 + i * 1.3, 0.35, 1.34), 0.14, 0.1, seg=8, r2=0.1)
    b.cyl("Dark", (-0.2, 0.55, 1.36), 0.06, 0.14, seg=6)
    b.box("Metal", (1.2, 0.6, 0.55), (0.2, 1.0, 0.9))
    # kitchen
    b.box("Metal", (-2.8, 3.6, 0.7), (2.2, 0.8, 1.0))
    for dx in (-0.5, 0.5):
        b.cyl("Dark", (-2.8 + dx, 3.6, 1.22), 0.28, 0.04, seg=8)
        b.cyl("Metal", (-2.8 + dx, 3.6, 1.45), 0.3, 0.4, seg=8)
    b.box("Metal", (-2.8, 3.95, 2.55), (2.2, 0.8, 0.5))
    b.cyl("Metal", (-2.8, 4.1, 3.0), 0.18, 0.9, seg=6)
    b.box("WoodL", (0.4, 3.7, 0.5), (2.2, 0.8, 0.9))
    b.box("Wood", (0.4, 3.7, 0.97), (2.3, 0.9, 0.06))
    b.box("White", (1.2, 3.6, 1.04), (0.6, 0.4, 0.08))
    b.box("Metal", (3.9, 3.9, 0.95), (1.0, 0.8, 1.5))
    b.box("Dark", (3.9, 3.49, 1.5), (0.02, 0.6, 0.5)) if False else None
    for sy, z in ((4.3, 1.5), (4.3, 2.0), (4.3, 2.5)):
        b.box("Wood", (-0.8, sy, z), (6.5, 0.3, 0.05))
        for i in range(10):
            b.cyl("White", (-3.8 + i * 0.62, sy, z + 0.09), 0.13, 0.12, seg=6, r2=0.09)
    for i in range(5):
        b.cyl("Metal", (-4.0 + i * 0.5, 4.15, 3.05), 0.012, 0.3, seg=3)
        b.cyl("Metal", (-4.0 + i * 0.5, 4.1, 2.85), 0.1, 0.12, seg=6)
    # low tables on tatami platforms
    for (cx, cy, pw, pd) in ((-3.2, -3.0, 3.0, 2.2), (3.2, -2.9, 3.0, 2.2), (3.4, -0.7, 2.6, 0.01)):
        if pd < 0.1:
            continue
        b.box("Tatami", (cx, cy, 0.31), (pw, pd, 0.2))
        b.box("Wood", (cx, cy, 0.31 - 0.0), (pw + 0.1, pd + 0.1, 0.12))
        b.box("Tatami", (cx, cy, 0.42), (pw - 0.02, pd - 0.02, 0.04))
        for sx in (-1, 1):
            for sy in (-1, 1):
                b.box("Wood", (cx + sx * 0.55, cy + sy * 0.3, 0.64), (0.07, 0.07, 0.4))
        b.box("WoodL", (cx, cy, 0.86), (1.4, 0.85, 0.06))
        for sx in (-1, 1):
            b.box("Red", (cx + sx * 1.0, cy, 0.46), (0.5, 0.5, 0.06))
        for sy in (-1, 1):
            b.box("Red", (cx, cy + sy * 0.78, 0.46), (0.5, 0.5, 0.06))
        b.cyl("White", (cx - 0.3, cy, 0.93), 0.12, 0.09, seg=8, r2=0.08)
        b.cyl("White", (cx + 0.3, cy + 0.1, 0.93), 0.12, 0.09, seg=8, r2=0.08)
    # a second small table row on the right
    b.box("WoodL", (3.4, 0.0, 0.46), (1.3, 0.8, 0.06))
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box("Wood", (3.4 + sx * 0.55, sy * 0.3, 0.25), (0.07, 0.07, 0.4))
    for sx in (-1, 1):
        b.box("Red", (3.4 + sx * 1.0, 0.0, 0.26), (0.5, 0.5, 0.06))
    # menu board + wall decor
    b.box("Sign", (hw - 0.2, -2.0, 2.0), (0.04, 1.3, 0.9))
    b.box("Wood", (hw - 0.18, -2.0, 2.0), (0.03, 1.4, 1.0))
    b.box("Noren", (-hw + 0.15, 1.0, 2.0), (0.04, 1.4, 0.8))
    # ---------- roof ----------
    b.hip_roof("Roof", 0, 0, W, D, H + zb, 27, ov=1.2, ridge_g="RoofRib", rib_g="RoofRib", irimoya=True, gable_g="Wall2")
    # ---------- outdoor props ----------
    # nobori banner
    b.cyl("Wood", (-3.9, -hd - 1.2, 1.6), 0.04, 3.2, seg=5)
    b.box("Red", (-3.55, -hd - 1.2, 2.45), (0.6, 0.03, 1.5))
    b.box("White", (-3.55, -hd - 1.22, 2.9), (0.3, 0.02, 0.3))
    b.box("Wood", (-3.55, -hd - 1.2, 3.18), (0.62, 0.04, 0.04))
    # bench, plants, bike, stone lantern, bamboo
    b.box("Wood", (-3.1, -hd - 0.75, 0.42), (1.6, 0.4, 0.05))
    for sx in (-1, 1):
        b.box("Wood", (-3.1 + sx * 0.65, -hd - 0.75, 0.2), (0.07, 0.35, 0.4))
    b.box("Red", (-3.1, -hd - 0.75, 0.47), (1.0, 0.36, 0.04))
    plants(b, [(2.2, -hd - 0.7), (4.3, -hd - 0.75)])
    bike(b, 3.4, -hd - 2.0, 0.5)
    sx, sy = 5.9, -5.2
    b.box("Concrete", (sx, sy, 0.3), (0.6, 0.6, 0.2))
    b.cyl("Concrete", (sx, sy, 0.85), 0.12, 0.9, seg=6)
    b.box("Concrete", (sx, sy, 1.4), (0.55, 0.55, 0.22))
    b.box("Lamp", (sx, sy, 1.42), (0.3, 0.3, 0.14))
    b.box("Concrete", (sx, sy, 1.65), (0.75, 0.75, 0.12))
    b.cyl("Concrete", (sx, sy, 1.85), 0.12, 0.16, seg=6, r2=0.01)
    r = random.Random(4)
    for (cx, cy) in ((-6.0, -3.5), (-6.2, 2.0), (6.3, 3.0)):
        for i in range(5):
            x, y = cx + r.uniform(-0.5, 0.5), cy + r.uniform(-0.5, 0.5)
            h = r.uniform(3.2, 4.4)
            b.cyl("Bamboo", (x, y, h / 2), 0.06, h, seg=5)
            b.box("Bamboo", (x, y, 1.2), (0.12, 0.12, 0.04))
            b.blob("Leaf", (x, y, h), (0.7, 0.7, 0.45), seg=6, rings=3)
    # side AC
    ac_unit(b, hw + 0.25, 3.2, 0.9, rz=math.pi / 2)


# ============================================================ 2. SOLE
PAL_SOLE = {"Wall": "F1E7C8", "Green": "4F8A5B", "Roof": "C0603F", "RoofRib": "9E4A31", "Trim": "F7F5EF", "Awn1": "3E8E5A",
            "Awn2": "F4F4F0", "Glass": "A9D8E8", "Metal": "5C6670", "Wood": "7A5238", "WoodL": "B88A5E", "Concrete": "A8A39A",
            "Floor": "8A6446", "Cloth": "C94A4A", "Sign": "2F6B45", "Lamp": "FFE2A0", "Room": "F1E4CC", "Curtain": "F4EEE2",
            "Pot": "C46A3C", "Leaf": "5E9A4E", "Accent": "E8B84A", "Dark": "2B2B33"}


def sole(b):
    W, D = 11.0, 10.0
    hw, hd = W / 2, D / 2
    H1, ZS = 3.7, 4.0
    t = 0.25
    zb = 0.15
    b.rprism("Concrete", (0, -1.4, 0.08), W + 3.4, D + 5.8, 0.16, r=0.6, seg=3)
    b.box("Floor", (0, 0, 0.2), (W - 0.3, D - 0.3, 0.04))
    # checker floor tiles
    for i in range(10):
        for j in range(9):
            if (i + j) % 2 == 0:
                b.box("Trim", (-4.5 + i, -4.0 + j, 0.225), (0.98, 0.98, 0.01))
    wall(b, "Wall", (-hw, -hd), (hw, -hd), t, H1, [(0.5, 4.1, 0.6, 3.1, 3), (4.5, 6.5, 0, 2.6), (6.9, 10.5, 0.6, 3.1, 3)], zb, frame="Green")
    wall(b, "Wall", (-hw, hd), (hw, hd), t, H1, [(1.0, 3.0, 1.2, 2.8, 2), (8.0, 10.0, 1.2, 2.8, 2)], zb, frame="Green")
    wall(b, "Wall", (-hw, -hd), (-hw, hd), t, H1, [(1.5, 3.5, 0.8, 2.8, 2), (6.0, 8.0, 0.8, 2.8, 2)], zb, frame="Green")
    wall(b, "Wall", (hw, -hd), (hw, hd), t, H1, [(1.5, 3.5, 0.8, 2.8, 2), (6.0, 8.0, 0.8, 2.8, 2)], zb, frame="Green")
    # green quoins + base + door frame + sign fascia
    for sx in (-1, 1):
        for sy in (-1, 1):
            for k in range(7):
                b.box("Green", (sx * (hw + 0.02), sy * (hd + 0.02), 0.5 + k * 0.52), (0.5 if k % 2 == 0 else 0.4, 0.5 if k % 2 == 0 else 0.4, 0.46))
    b.box("Green", (0, -hd - 0.05, 0.35), (W, 0.12, 0.5))
    for sx in (-1, 1):
        b.box("Trim", (sx * 1.1, -hd - 0.1, 1.4), (0.22, 0.2, 2.7))
    b.box("Trim", (0, -hd - 0.1, 2.75), (2.5, 0.2, 0.22))
    b.box("Glass", (0, -hd - 0.05, 3.2), (1.8, 0.05, 0.6))
    b.box("Trim", (0, -hd - 0.07, 3.55), (2.3, 0.1, 0.1))
    b.box("Sign", (0, -hd - 0.16, 3.82), (7.6, 0.16, 0.52))
    b.box("Trim", (0, -hd - 0.12, 3.82), (7.8, 0.12, 0.64))
    # stairs/step
    b.box("Concrete", (0, -hd - 0.45, 0.1), (2.8, 0.9, 0.2))
    # striped awning over the whole front
    striped_awning(b, "Awn1", "Awn2", -5.4, 5.4, -hd - 0.05, 3.55, 2.95, 1.9, sw=0.5, valance=0.32)
    for sx in (-1, 1):
        b.cyl("Metal", (sx * 5.3, -hd - 1.9, 2.2), 0.03, 1.6, seg=4)
        b.box("Metal", (sx * 5.3, -hd - 1.0, 3.2), (0.04, 2.0, 0.04), rx=math.radians(17) * 0)
    # doors open leaf
    b.box("Wood", (-1.0, -hd - 0.5, 1.3), (0.06, 0.8, 2.5), rz=0.0) if False else None
    # shutters + flower boxes at windows
    for x in (-4.9, -4.5):
        pass
    # ---- upper floor ----
    b.rprism("Wall", (0, 0, (ZS - 0.1 + 7.0) / 2), W, D, 7.0 - ZS + 0.1, r=0.26, seg=3)
    b.rprism("Trim", (0, 0, ZS + 0.05), W + 0.2, D + 0.2, 0.2, r=0.3, seg=3)
    b.rprism("Trim", (0, 0, 7.0 - 0.1), W + 0.3, D + 0.3, 0.22, r=0.34, seg=3)
    for u in (-3.4, 0.0, 3.4):
        b.window('front', u, 5.35, 1.4, 1.8, hd, frame="Trim", hood=None)
        for sx in (-1, 1):
            b.box("Green", (u + sx * 1.0, -hd - 0.1, 5.35), (0.5, 0.06, 1.8))
            for k in range(6):
                b.box("Trim", (u + sx * 1.0, -hd - 0.14, 4.65 + k * 0.28), (0.4, 0.02, 0.05))
        b.box("Wood", (u, -hd - 0.35, 4.3), (1.8, 0.32, 0.26))
        for k in range(6):
            b.blob("Leaf", (u - 0.7 + k * 0.28, -hd - 0.35, 4.5), (0.34, 0.34, 0.3), seg=6, rings=3)
            b.blob("Accent" if k % 2 else "Cloth", (u - 0.62 + k * 0.28, -hd - 0.45, 4.62), (0.14, 0.14, 0.14), seg=5, rings=3)
    for f, u, z, w, h, half in (('left', -2.5, 5.35, 1.4, 1.8, hw), ('left', 2.5, 5.35, 1.4, 1.8, hw), ('right', -2.5, 5.35, 1.4, 1.8, hw),
                                ('right', 2.5, 5.35, 1.4, 1.8, hw), ('back', -2.0, 5.35, 1.4, 1.8, hd), ('back', 2.0, 5.35, 1.4, 1.8, hd)):
        b.window(f, u, z, w, h, half, frame="Trim", hood=None)
    # ---- roof ----
    rise = b.gable_roof("Roof", 0, 0, W, D, 7.0, 21, ov=0.85, ribs=True, rib_g="RoofRib", ridge_g="RoofRib")
    for sx in (-1, 1):
        b.gable_wall("Wall", sx * (W / 2 - 0.1), -D / 2, D / 2, 7.0, rise, t=0.2)
        b.cyl("Glass", (sx * (W / 2 + 0.03), 0, 7.7), 0.45, 0.06, 'X', seg=10)
        b.cyl("Trim", (sx * (W / 2 + 0.02), 0, 7.7), 0.58, 0.05, 'X', seg=10)
    b.box("Roof", (3.5, 2.3, 8.7), (0.9, 0.9, 2.4))
    b.box("RoofRib", (3.5, 2.3, 9.95), (1.1, 1.1, 0.14))
    for sx in (-1, 1):
        downpipe(b, sx * (hw + 0.1), -hd - 0.1, 6.9)
    # ---- interior ----
    b.box("Trim", (0, 0, ZS - 0.15), (W - 0.3, D - 0.3, 0.1))
    for i in range(5):
        b.box("Wood", (-4.4 + i * 2.2, 0, ZS - 0.28), (0.18, D - 0.3, 0.16))
    for x, y in ((-3.4, -2.8), (-3.4, -0.2), (3.4, -2.8), (3.4, -0.2)):
        b.box("Wood", (x, y, 0.38), (0.12, 0.12, 0.75), seg=0) if False else b.cyl("Wood", (x, y, 0.37), 0.06, 0.74, seg=6)
        b.cyl("Wood", (x, y, 0.04), 0.3, 0.05, seg=8)
        b.cyl("Wood", (x, y, 0.76), 0.5, 0.04, seg=10)
        b.box("Cloth", (x, y, 0.8), (1.1, 1.1, 0.03))
        for sx, sy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            b.box("Trim", (x + sx * 0.55, y + sy * 0.55, 0.65), (1.1 if sy else 0.03, 1.1 if sx else 0.03, 0.3))
        b.cyl("Pot", (x, y, 0.88), 0.05, 0.12, seg=6)
        b.blob("Leaf", (x, y, 1.0), (0.14, 0.14, 0.14), seg=5, rings=3)
        b.blob("Accent", (x + 0.05, y, 1.06), (0.08, 0.08, 0.08), seg=5, rings=3)
        b.cyl("Trim", (x - 0.25, y - 0.15, 0.86), 0.09, 0.02, seg=8)
        b.cyl("Trim", (x + 0.25, y + 0.1, 0.86), 0.09, 0.02, seg=8)
        chair(b, x, y - 0.95, math.pi, seat_h=0.45)
        chair(b, x, y + 0.95, 0.0, seat_h=0.45)
    # open kitchen (back)
    b.box("WoodL", (-2.2, 2.0, 0.55), (6.4, 0.9, 1.0))
    b.box("Wood", (-2.2, 2.0, 1.08), (6.6, 1.1, 0.07))
    b.box("Green", (-2.2, 1.53, 0.55), (6.4, 0.05, 0.9))
    for i in range(5):
        stool(b, -4.6 + i * 1.1, 1.2, 0.68, "Cloth", "Metal")
    b.box("Metal", (-2.2, 4.0, 0.5), (4.5, 0.8, 1.0))
    for i in range(4):
        b.cyl("Dark", (-3.6 + i * 0.9, 4.0, 1.02), 0.25, 0.04, seg=8)
    b.cyl("Metal", (-2.7, 4.0, 1.2), 0.2, 0.35, seg=8)
    b.box("Metal", (-2.2, 4.2, 2.5), (4.5, 0.9, 0.5))
    b.cyl("Metal", (-2.2, 4.4, 3.2), 0.2, 1.4, seg=6)
    for z in (1.7, 2.1):
        b.box("Wood", (-2.0, 4.68, z), (5.0, 0.25, 0.05))
        for i in range(8):
            b.cyl("Trim", (-4.2 + i * 0.6, 4.68, z + 0.1), 0.12, 0.14, seg=6, r2=0.09)
    for i in range(6):
        b.cyl("Metal", (-4.1 + i * 0.5, 4.5, 2.95), 0.012, 0.35, seg=3)
        b.cyl("Metal", (-4.1 + i * 0.5, 4.45, 2.7), 0.1, 0.1, seg=6)
    b.box("WoodL", (0.4, 4.2, 0.5), (1.4, 0.8, 1.0))
    b.box("Metal", (1.8, 4.3, 0.9), (0.9, 0.7, 1.6))
    # pizza oven
    b.cyl("Wall", (3.7, 3.7, 0.45), 1.2, 0.9, seg=10)
    b.blob("Roof", (3.7, 3.7, 1.0), (2.2, 2.2, 1.6), seg=10, rings=4)
    b.box("Dark", (3.7, 2.85, 0.95), (0.7, 0.2, 0.6))
    b.cyl("Metal", (3.7, 4.2, 2.9), 0.2, 2.2, seg=6)
    b.box("Wood", (3.0, 2.2, 0.5), (0.5, 0.5, 0.9))
    # lights
    for x in (-3.4, 3.4):
        for y in (-2.8, -0.2):
            b.cyl("Dark", (x, y, 3.2), 0.012, 1.0, seg=4)
            b.blob("Lamp", (x, y, 2.6), (0.5, 0.5, 0.4), seg=8, rings=4)
    # wall frames
    b.box("Sign", (-hw + 0.16, -1.0, 2.2), (0.04, 1.1, 0.8))
    b.box("Wood", (-hw + 0.15, -1.0, 2.2), (0.03, 1.2, 0.9))
    b.box("Sign", (hw - 0.16, 0.5, 2.2), (0.04, 1.1, 0.8))
    b.box("Wood", (hw - 0.15, 0.5, 2.2), (0.03, 1.2, 0.9))
    # ---- outdoor: pavement tables, plants ----
    for x in (-3.4, 3.4):
        y = -hd - 1.3
        b.cyl("Metal", (x, y, 0.37), 0.04, 0.74, seg=5)
        b.cyl("Metal", (x, y, 0.03), 0.28, 0.04, seg=8)
        b.cyl("Cloth", (x, y, 0.76), 0.42, 0.04, seg=10)
        b.cyl("Trim", (x, y, 0.78), 0.3, 0.02, seg=8)
        chair(b, x, y + 0.7, 0.0, "Metal")
        chair(b, x, y - 0.7, math.pi, "Metal")
    for x in (-1.9, 1.9):
        b.cyl("Pot", (x, -hd - 0.6, 0.4), 0.33, 0.8, seg=8, r2=0.26)
        b.cyl("Wood", (x, -hd - 0.6, 1.0), 0.04, 0.5, seg=5)
        b.blob("Leaf", (x, -hd - 0.6, 1.5), (0.8, 0.8, 1.1), seg=7, rings=5)
    for x in (-5.0, 5.0):
        plants(b, [(x, -hd - 0.5), (x, -hd - 1.2)])
    bike(b, -2.2, -hd - 3.0, 1.2, col="Green")
    ac_unit(b, hw + 0.25, 3.0, 5.3, rz=math.pi / 2)
    ac_unit(b, hw + 0.25, -3.0, 2.0, rz=math.pi / 2)
    b.box("Metal", (-4.7, -hd - 3.2, 0.5), (0.02, 0.5, 0.9)) if False else None


# ============================================================ 3. LUNA
PAL_LUNA = {"Wall": "B5674D", "Stone": "E4D8BF", "Awn": "7A1F3A", "Awn2": "E8D5C0", "Glass": "A9D8E8", "Frame": "3B2A24",
            "Wood": "6B4A3A", "WoodL": "A67C52", "Floor": "5A3A2A", "Floor2": "E4D8BF", "Sofa": "8E3B2E", "Sign": "1E2A44",
            "Metal": "6B7178", "Dark": "2B2B33", "Lamp": "FFE2A0", "White": "F4F4F0", "Concrete": "A8A39A", "Pot": "C46A3C",
            "Leaf": "5E9A4E", "Roof": "8A8D91", "Accent": "E8B84A"}


def luna(b):
    W, D, H, t = 9.0, 10.0, 4.4, 0.3
    hw, hd = W / 2, D / 2
    zb = 0.15
    b.rprism("Concrete", (0, -1.0, 0.08), W + 3.0, D + 4.5, 0.16, r=0.5, seg=3)
    b.box("Floor", (0, 0, 0.2), (W - 0.4, D - 0.4, 0.04))
    for i in range(8):
        for j in range(9):
            if (i + j) % 2 == 0:
                b.box("Floor2", (-3.5 + i, -4.0 + j, 0.225), (0.98, 0.98, 0.01))
    # front wall: arch windows x=+-2.9 (rect openings to apex), door x in [-1,1]
    r = 1.0
    zs = 2.7
    ztop = zs + r
    ops = [(0.6, 2.6, 0.75, ztop, 0), (3.5, 5.5, 0, 2.7, 0), (6.4, 8.4, 0.75, ztop, 0)]
    wall(b, "Wall", (-hw, -hd), (hw, -hd), t, H, ops, zb)
    for xc in (-2.9, 2.9):
        arch_window(b, "Wall", "Stone", "Glass", "Frame", xc, -hd, 2.0, 0.75 + zb, zs + zb, t)
    wall(b, "Wall", (-hw, hd), (hw, hd), t, H, [(1.5, 3.0, 1.6, 3.2, 2), (6.0, 7.5, 1.6, 3.2, 2)], zb, frame="Frame")
    wall(b, "Wall", (-hw, -hd), (-hw, hd), t, H, [(2.0, 4.0, 1.4, 3.0, 2), (6.0, 8.0, 1.4, 3.0, 2)], zb, frame="Frame")
    wall(b, "Wall", (hw, -hd), (hw, hd), t, H, [(2.0, 4.0, 1.4, 3.0, 2), (6.0, 8.0, 1.4, 3.0, 2)], zb, frame="Frame")
    # door frame + transom, step, stone base + cornice
    for sx in (-1, 1):
        b.box("Frame", (sx * 1.07, -hd - 0.1, 1.35), (0.14, 0.2, 2.7))
    b.box("Frame", (0, -hd - 0.1, 2.75), (2.3, 0.2, 0.14))
    b.box("Glass", (0, -hd - 0.02, 3.3), (1.9, 0.05, 0.9))
    for sx in (-0.5, 0, 0.5):
        b.box("Frame", (sx, -hd - 0.05, 3.3), (0.05, 0.08, 0.9))
    b.box("Frame", (0, -hd - 0.05, 3.76), (2.2, 0.1, 0.1))
    b.box("Stone", (0, -hd - 0.5, 0.1), (2.8, 1.0, 0.2))
    b.box("Stone", (0, -hd - 0.05, 0.4), (W + 0.3, 0.2, 0.5))
    b.box("Stone", (0, -hd - 0.1, H + zb - 0.22), (W + 0.5, 0.45, 0.3))
    b.box("Stone", (0, -hd - 0.1, H + zb - 0.5), (W + 0.3, 0.3, 0.1))
    for sx in (-1, 1):
        for sy in (-1, 1):
            for k in range(8):
                b.box("Stone", (sx * (hw + 0.02), sy * (hd + 0.02), 0.6 + k * 0.5), (0.5 if k % 2 == 0 else 0.4, 0.5 if k % 2 == 0 else 0.4, 0.46))
    # bordo awning over door
    striped_awning(b, "Awn", "Awn2", -1.55, 1.55, -hd - 0.12, 3.35, 2.8, 1.5, sw=0.31, valance=0.28)
    for sx in (-1, 1):
        b.box("Awn", (sx * 1.55, -hd - 0.8, 3.0), (0.05, 1.3, 0.45), rx=0) if False else None
    # lanterns / wall lamps
    for sx in (-1, 1):
        b.cyl("Metal", (sx * 1.5, -hd - 0.25, 2.9), 0.02, 0.4, seg=4)
        b.blob("Lamp", (sx * 1.5, -hd - 0.3, 2.55), (0.2, 0.2, 0.28), seg=6, rings=3)
    # rooftop vertical sign (panel only)
    b.box("Sign", (-3.6, -hd - 0.12, 6.4), (1.1, 0.22, 3.6))
    b.box("Frame", (-3.6, -hd - 0.02, 6.4), (1.3, 0.14, 3.8))
    for sx in (-0.4, 0.4):
        b.box("Metal", (-3.6 + sx, -hd + 0.1, 4.9), (0.12, 0.12, 1.2))
    for z in (4.9,):
        b.box("Metal", (-3.6, -hd + 0.1, z + 0.3), (1.2, 0.12, 0.1))
    # small menu board + plant
    b.box("Frame", (2.0, -hd - 1.0, 0.65), (0.8, 0.08, 1.1), rx=-0.12)
    b.box("Dark", (2.0, -hd - 1.04, 0.67), (0.66, 0.02, 0.9), rx=-0.12)
    b.box("Frame", (2.0, -hd - 1.0, 0.1), (0.7, 0.4, 0.1))
    plants(b, [(-1.6, -hd - 0.7), (1.6, -hd - 0.7), (-4.8, -hd - 0.6)])
    b.cyl("Pot", (4.8, -hd - 0.7, 0.35), 0.35, 0.7, seg=8, r2=0.28)
    b.blob("Leaf", (4.8, -hd - 0.7, 1.1), (0.9, 0.9, 1.0), seg=7, rings=4)
    bike(b, 3.0, -hd - 2.4, -0.4, col="Awn")
    ac_unit(b, hw + 0.25, 2.5, 3.9, rz=math.pi / 2)
    for sx in (-1, 1):
        downpipe(b, sx * (hw + 0.12), -hd - 0.12, 4.2)
    # ---------- interior ----------
    z0 = 0.2
    b.box("Wood", (0, 0, H + zb - 0.05), (W - 0.4, D - 0.4, 0.1))
    for i in range(7):
        b.box("Wood", (-3.6 + i * 1.2, 0, H + zb - 0.2), (0.14, D - 0.4, 0.14))
    # booths along left wall
    for y0 in (-2.4, 1.0):
        for sx in (-1, 1):
            xs = -3.65 if sx < 0 else -2.15
            b.box("Sofa", (xs, y0, 0.45), (0.8, 1.7, 0.45))
            bxs = xs + (-0.38 if sx < 0 else 0.38)
            b.box("Sofa", (bxs, y0, 0.95), (0.16, 1.7, 0.9))
            for k in (-1, 0, 1):
                b.box("Sofa", (xs + (0.0), y0 + k * 0.55, 0.7), (0.76, 0.02, 0.02)) if False else None
        b.box("Frame", (-2.9, y0, 0.78), (0.75, 1.1, 0.06))
        b.cyl("Frame", (-2.9, y0, 0.4), 0.05, 0.75, seg=5)
        b.cyl("White", (-2.8, y0 + 0.2, 0.84), 0.07, 0.05, seg=8, r2=0.05)
        b.cyl("Frame", (-3.0, y0 - 0.2, 0.86), 0.08, 0.03, seg=8)
        b.box("Frame", (-3.65, y0 + 0.92, 0.9), (0.9, 0.06, 1.8))           # divider
        b.blob("Lamp", (-2.9, y0, 2.9), (0.45, 0.45, 0.4), seg=8, rings=4)
        b.cyl("Dark", (-2.9, y0, 3.7), 0.012, 1.6, seg=4)
    b.box("Frame", (-3.65, 2.1, 0.9), (0.9, 0.06, 1.8)) if False else None
    # counter (right side) + stools
    b.box("Wood", (1.7, 1.2, 0.55), (0.9, 6.4, 1.0))
    b.box("WoodL", (1.65, 1.2, 1.08), (1.1, 6.5, 0.07))
    b.box("Sofa", (1.2, 1.2, 0.5), (0.04, 6.3, 0.8))
    for i in range(6):
        stool(b, 0.7, -1.4 + i * 1.0, 0.65, "Sofa", "Metal")
    for i in range(5):
        b.cyl("White", (1.5, -1.3 + i * 1.3, 1.17), 0.1, 0.08, seg=6, r2=0.07)
    # behind counter: back bar, shelves with cups, siphons
    b.box("Wood", (3.9, 1.2, 0.55), (0.9, 6.2, 1.0))
    b.box("Metal", (3.9, 0.0, 1.35), (0.5, 0.7, 0.5))
    b.cyl("Metal", (3.9, 2.0, 1.4), 0.2, 0.7, seg=8)
    for i in range(3):
        b.cyl("Glass", (3.8, 3.0 + i * 0.5, 1.28), 0.12, 0.35, seg=8, r2=0.08)
        b.blob("Glass", (3.8, 3.0 + i * 0.5, 1.5), (0.22, 0.22, 0.22), seg=8, rings=4)
    for z in (1.6, 2.1, 2.6, 3.1):
        b.box("Wood", (hw - 0.2, 1.2, z), (0.3, 6.6, 0.05))
        for i in range(14):
            b.cyl("White", (hw - 0.2, -1.8 + i * 0.46, z + 0.07), 0.09, 0.09, seg=6, r2=0.07)
    b.box("Frame", (hw - 0.12, 1.2, 2.35), (0.06, 6.8, 2.1)) if False else None
    # jukebox, plant, pinball
    b.box("Awn", (-3.8, 4.0, 0.8), (0.9, 0.5, 1.4))
    b.cyl("Accent", (-3.8, 3.78, 1.2), 0.38, 0.06, 'Y', seg=10)
    b.box("Lamp", (-3.8, 3.74, 0.55), (0.7, 0.02, 0.3))
    plants(b, [(-0.2, 4.3), (-4.0, -4.4)])
    b.box("Sign", (0.0, hd - 0.18, 2.6), (1.6, 0.04, 0.9))
    b.box("Frame", (0.0, hd - 0.16, 2.6), (1.7, 0.03, 1.0))
    # hanging lamps over bar
    for i in range(4):
        b.cyl("Dark", (1.3, -1.0 + i * 1.8, 3.6), 0.012, 1.4, seg=4)
        b.blob("Lamp", (1.3, -1.0 + i * 1.8, 2.9), (0.45, 0.45, 0.4), seg=8, rings=4)
    # ---------- flat roof ----------
    b.box("Roof", (0, 0, H + zb + 0.15), (W + 0.2, D + 0.2, 0.3))
    parapet(b, "Wall", "Stone", W + 0.2, D + 0.2, H + zb + 0.3, h=0.6, t=0.3)
    ac_unit(b, 2.0, 2.5, H + zb + 0.9)
    ac_unit(b, -2.0, 3.5, H + zb + 0.9)
    b.cyl("Metal", (3.0, -1.0, H + zb + 1.0), 0.45, 1.4, seg=8)
    b.cyl("Metal", (-1.0, 0.0, H + zb + 0.8), 0.2, 1.0, seg=6)
    b.box("Concrete", (3.2, 3.5, H + zb + 0.9), (1.4, 1.4, 1.2))


# ============================================================ 4. SAKURA
PAL_SAKURA = {"Wall": "F7F3EF", "Pink": "F2A6B8", "Roof": "B86B80", "Trim": "F7F5EF", "Glass": "A9D8E8", "Metal": "7A838C",
              "Wood": "9A6B4B", "Concrete": "A8A39A", "Floor": "E8E1D5", "P1": "E94F4F", "P2": "4F8FE9", "P3": "F2C94C",
              "Cross": "3DCC6B", "Sign": "E57395", "Room": "F1E4CC", "Curtain": "F4EEE2", "Lamp": "FFE2A0", "Pot": "C46A3C",
              "Leaf": "5E9A4E", "Accent": "8EC5E8", "Dark": "2B2B33"}


def sakura(b):
    W, D = 9.0, 8.0
    hw, hd = W / 2, D / 2
    H1, ZS, ZT = 3.5, 3.7, 6.6
    t = 0.25
    zb = 0.15
    r = random.Random(21)
    b.rprism("Concrete", (0, -1.2, 0.08), W + 3.0, D + 4.8, 0.16, r=0.5, seg=3)
    b.box("Floor", (0, 0, 0.2), (W - 0.3, D - 0.3, 0.04))
    wall(b, "Wall", (-hw, -hd), (hw, -hd), t, H1, [(0.5, 4.0, 0.7, 2.9, 3), (5.0, 7.0, 0, 2.5), (7.4, 8.5, 1.0, 2.6, 1)], zb, frame="Pink")
    wall(b, "Wall", (-hw, hd), (hw, hd), t, H1, [(1.5, 3.0, 1.4, 2.8, 1)], zb, frame="Pink")
    wall(b, "Wall", (-hw, -hd), (-hw, hd), t, H1, [(1.5, 3.5, 1.2, 2.8, 2)], zb, frame="Pink")
    wall(b, "Wall", (hw, -hd), (hw, hd), t, H1, [(2.0, 4.0, 1.2, 2.8, 2)], zb, frame="Pink")
    # pink base, door frame, sign band
    b.box("Pink", (0, -hd - 0.05, 0.4), (W + 0.1, 0.12, 0.5))
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box("Pink", (sx * (hw + 0.02), sy * (hd + 0.02), 1.9), (0.3, 0.3, 3.5))
    for dx in (4.9, 7.1):
        b.box("Pink", (dx - 4.5, -hd - 0.1, 1.3), (0.16, 0.2, 2.6))
    b.box("Pink", (1.0, -hd - 0.1, 2.58), (2.4, 0.2, 0.16))
    b.box("Sign", (-0.1, -hd - 0.16, 3.2), (7.4, 0.14, 0.6))
    b.box("Trim", (-0.1, -hd - 0.12, 3.2), (7.6, 0.1, 0.72))
    b.box("Pink", (0, -hd - 0.2, ZS - 0.1), (W + 0.4, 0.5, 0.26))
    # display vitrine inside: shelf with products
    b.box("Trim", (-2.25, -hd + 0.5, 0.55), (3.4, 0.5, 0.7))
    for i in range(10):
        b.box(("P1", "P2", "P3")[i % 3], (-3.7 + i * 0.32, -hd + 0.5, 1.05), (0.22, 0.22, 0.3))
    b.box("Trim", (-2.25, -hd + 0.5, 1.45), (3.4, 0.5, 0.05))
    for i in range(10):
        b.box(("P3", "P1", "P2")[i % 3], (-3.7 + i * 0.32, -hd + 0.5, 1.6), (0.2, 0.2, 0.25))
    # pink awning over vitrine
    striped_awning(b, "Pink", "Trim", -4.3, 0.1, -hd - 0.05, 2.95, 2.55, 1.0, sw=0.4, valance=0.26)
    # green cross sign
    b.box("Metal", (-4.4, -hd - 0.5, 4.6), (0.1, 0.9, 0.1))
    b.box("Cross", (-4.4, -hd - 0.95, 4.9), (1.3, 0.22, 0.4))
    b.box("Cross", (-4.4, -hd - 0.95, 4.9), (0.4, 0.22, 1.3))
    b.box("Trim", (-4.4, -hd - 0.82, 4.9), (1.45, 0.08, 0.52))
    b.box("Trim", (-4.4, -hd - 0.82, 4.9), (0.52, 0.08, 1.45))
    b.box("Metal", (-4.4, -hd - 0.2, 4.0), (0.12, 0.12, 0.6))
    # step + ramp
    b.box("Concrete", (1.0, -hd - 0.4, 0.1), (2.6, 0.8, 0.2))
    # ---- interior ----
    b.box("Trim", (0, 0, 3.55), (W - 0.3, D - 0.3, 0.1))
    for x in (-3, 0, 3):
        for y in (-1.5, 1.5):
            b.box("Lamp", (x, y, 3.48), (1.6, 0.35, 0.04))
    # back wall drawers + shelves along walls
    b.box("Trim", (-1.0, hd - 0.3, 1.6), (6.4, 0.4, 2.7))
    for i in range(18):
        for j in range(6):
            b.box("Wood", (-3.9 + i * 0.36, hd - 0.52, 0.5 + j * 0.45), (0.3, 0.04, 0.36))
    b.box("Trim", (-hw + 0.35, 0.0, 1.5), (0.4, 7.0, 2.6))
    for sy in range(-3, 4):
        for z in (0.6, 1.1, 1.6, 2.1, 2.6):
            b.box(r.choice(("P1", "P2", "P3", "Pink", "Cross")), (-hw + 0.6, sy * 0.92, z), (0.14, 0.4, 0.3))
    # gondolas
    for gx in (-2.5, -0.2):
        b.box("Trim", (gx, 0.0, 0.9), (0.7, 4.0, 1.5))
        b.box("Pink", (gx, 0.0, 1.7), (0.74, 4.0, 0.1))
        for sx in (-1, 1):
            for z in (0.5, 0.95, 1.4):
                y = -1.9
                while y < 1.9:
                    w = r.uniform(0.2, 0.4)
                    b.box(r.choice(("P1", "P2", "P3", "Cross", "Pink")), (gx + sx * 0.4, y + w / 2, z), (0.12, w, 0.28))
                    y += w + 0.04
    # counter
    b.box("Pink", (1.5, 2.9, 0.55), (3.6, 0.8, 1.0))
    b.box("Trim", (1.5, 2.85, 1.08), (3.8, 1.0, 0.07))
    b.box("Dark", (0.6, 2.8, 1.25), (0.5, 0.4, 0.3))
    b.box("Cross", (2.8, 2.8, 1.25), (0.36, 0.1, 0.36)) if False else None
    b.box("Cross", (2.7, 2.7, 1.2), (0.3, 0.3, 0.08))
    b.box("Cross", (2.7, 2.7, 1.2), (0.1, 0.1, 0.26))
    b.box("Wood", (3.6, 3.2, 0.5), (0.8, 0.6, 0.9))
    b.box("Metal", (1.8, 3.6, 0.6), (1.4, 0.6, 1.0))
    # waiting chairs
    for i in range(3):
        b.box("Cross", (-hw + 0.7 + i * 0.7, -hd + 2.0, 0.42), (0.55, 0.5, 0.08))
        b.box("Cross", (-hw + 0.7 + i * 0.7, -hd + 2.25, 0.7), (0.55, 0.06, 0.5))
        b.box("Metal", (-hw + 0.7 + i * 0.7, -hd + 2.0, 0.2), (0.06, 0.06, 0.4))
    b.box("Sign", (hw - 0.16, 0.0, 2.4), (0.04, 1.6, 0.8))
    # ---- upper floor ----
    b.rprism("Wall", (0, 0, (ZS + ZT) / 2), W, D, ZT - ZS, r=0.25, seg=3)
    b.rprism("Pink", (0, 0, ZS + 0.05), W + 0.2, D + 0.2, 0.2, r=0.3, seg=3)
    b.rprism("Pink", (0, 0, ZT - 0.1), W + 0.2, D + 0.2, 0.2, r=0.3, seg=3)
    b.window('front', -2.8, 5.3, 1.7, 1.5, hd, frame="Pink", hood=None)
    b.window('front', 2.6, 5.0, 2.0, 2.2, hd, frame="Pink", hood=None, panes=2)
    # balcony
    bx0, bx1, bz = 0.7, 4.3, ZS + 0.2
    b.box("Concrete", ((bx0 + bx1) / 2, -hd - 0.55, bz), (bx1 - bx0, 1.1, 0.16))
    b.box("Pink", ((bx0 + bx1) / 2, -hd - 1.1, bz + 1.05), (bx1 - bx0 + 0.08, 0.08, 0.08))
    for i in range(int((bx1 - bx0) / 0.2) + 1):
        b.box("Metal", (bx0 + i * (bx1 - bx0) / int((bx1 - bx0) / 0.2), -hd - 1.1, bz + 0.55), (0.03, 0.03, 0.95))
    for x in (bx0, bx1):
        b.box("Pink", (x, -hd - 0.55, bz + 1.05), (0.08, 1.1, 0.08))
    # laundry on balcony
    b.cyl("Metal", (2.5, -hd - 0.5, bz + 2.0), 0.025, 3.4, 'X', seg=5)
    for sx in (0.9, 4.1):
        b.cyl("Metal", (sx, -hd - 0.5, bz + 1.1), 0.03, 1.8, seg=5)
    x = 1.0
    while x < 3.9:
        w = r.uniform(0.35, 0.65)
        b.box(r.choice(("Pink", "Accent", "Trim", "P3")), (x + w / 2, -hd - 0.5, bz + 1.6), (w, 0.04, 0.7))
        x += w + 0.15
    plants(b, [(4.0, -hd - 0.8)])
    for f, u, z, w, h, half in (('left', -1.5, 5.2, 1.4, 1.5, hw), ('left', 1.5, 5.2, 1.4, 1.5, hw), ('right', -1.5, 5.2, 1.4, 1.5, hw),
                                ('right', 1.5, 5.2, 1.4, 1.5, hw), ('back', -2.0, 5.2, 1.4, 1.5, hd), ('back', 2.0, 5.2, 1.4, 1.5, hd)):
        b.window(f, u, z, w, h, half, frame="Pink", hood=None)
    # ---- roof (ridge along Y, front gable) ----
    rise = b.gable_roof("Roof", 0, 0, D, W, ZT, 22, ov=0.8, ribs=False, ridge_axis='Y')
    for sy in (-1, 1):
        gable_wall_y(b, "Wall", sy * (D / 2 - 0.1), -W / 2 + 0.05, W / 2 - 0.05, ZT, rise, t=0.2)
    b.cyl("Pink", (0, -hd - 0.04, ZT + 1.1), 0.5, 0.08, 'Y', seg=10)
    b.cyl("Glass", (0, -hd - 0.08, ZT + 1.1), 0.38, 0.06, 'Y', seg=10)
    b.box("Trim", (0, -hd - 0.1, ZT + 1.1), (0.05, 0.05, 0.8))
    b.box("Trim", (0, -hd - 0.1, ZT + 1.1), (0.8, 0.05, 0.05))
    b.box("Wall", (-2.6, 2.0, ZT + 1.4), (0.9, 0.9, 2.2))
    b.box("Roof", (-2.6, 2.0, ZT + 2.55), (1.1, 1.1, 0.14))
    for sx in (-1, 1):
        downpipe(b, sx * (hw + 0.1), -hd - 0.1, ZT - 0.3)
    ac_unit(b, hw + 0.25, -1.0, 4.0, rz=math.pi / 2)
    ac_unit(b, hw + 0.25, 2.0, 0.9, rz=math.pi / 2)
    plants(b, [(3.2, -hd - 0.7), (4.2, -hd - 0.7), (-4.9, -hd - 0.8)])
    bike(b, -2.5, -hd - 2.2, 0.15, col="Pink")
    b.box("Metal", (-4.7, -hd - 1.3, 0.55), (0.12, 0.12, 1.1)) if False else None


# ============================================================ 5. SUNMART
PAL_SUN = {"Wall": "F28C2E", "Wall2": "F7D44C", "Trim": "F7F5EF", "Glass": "A9D8E8", "Concrete": "B4AFA6", "Asphalt": "3A3D44",
           "White": "F4F4F0", "Sign": "2A4B9B", "Floor": "E9E6DD", "Light": "FFF9E8", "Shelf": "D9DDE2", "P1": "E94F4F",
           "P2": "4F8FE9", "P3": "4FBF7A", "P4": "F2C94C", "Metal": "6B7178", "Dark": "2B2B33", "Leaf": "5E9A4E",
           "Pot": "C46A3C", "Red": "D94040"}


def sunmart(b):
    W, D, H, t = 40.0, 30.0, 5.0, 0.35
    hw, hd = W / 2, D / 2
    zb = 0.15
    ZR = H + zb + 0.2
    r = random.Random(33)
    # ground: building slab, sidewalk, asphalt parking
    b.box("Concrete", (0, 0, 0.08), (W + 1.0, D + 1.0, 0.16))
    b.box("Concrete", (0, -hd - 1.5, 0.09), (W + 4, 3.0, 0.18))
    b.box("Asphalt", (0, -hd - 10.5, 0.07), (W + 8, 15.0, 0.14))
    b.box("Floor", (0, 0, 0.18), (W - 0.6, D - 0.6, 0.04))
    # front wall
    P = [-20.0, -14.0, -8.0, -4.0, 2.0, 8.0, 14.0, 20.0]
    ops = []
    for i in range(len(P) - 1):
        a, c = P[i] + 0.45, P[i + 1] - 0.45
        if i == 2:
            ops.append((a + 20, c + 20, 0, 2.7, 0))
        else:
            ops.append((a + 20, c + 20, 0.8, 3.7, max(2, int((c - a) / 1.9))))
    wall(b, "Wall", (-hw, -hd), (hw, -hd), t, H, ops, zb, frame="Metal")
    wall(b, "Wall", (-hw, hd), (hw, hd), t, H, [(5, 7.5, 0, 2.6), (30, 32.5, 0, 2.6)], zb)
    wall(b, "Wall", (-hw, -hd), (-hw, hd), t, H, [(6, 8, 0, 2.4), ], zb)
    wall(b, "Wall", (hw, -hd), (hw, hd), t, H, [(20, 22, 0, 2.4)], zb)
    # yellow band + sign + door frame + pilasters
    b.box("Wall2", (0, -hd - 0.1, 4.5), (W + 0.3, 0.16, 1.2))
    b.box("Wall2", (0, hd + 0.1, 4.5), (W + 0.3, 0.16, 1.2))
    for sx in (-1, 1):
        b.box("Wall2", (sx * (hw + 0.1), 0, 4.5), (0.16, D, 1.2))
    b.box("Sign", (-6.0, -hd - 0.22, 4.5), (13.0, 0.14, 0.95))
    b.box("Trim", (-6.0, -hd - 0.2, 4.5), (13.3, 0.1, 1.08))
    b.box("Trim", (0, -hd - 0.2, 3.85), (W + 0.4, 0.3, 0.12))
    b.box("Trim", (0, -hd - 0.1, 0.28), (W + 0.3, 0.2, 0.3))
    for x in P:
        b.box("Wall", (x, -hd - 0.12, 2.6), (0.9, 0.2, 5.0))
    # entrance canopy
    b.box("Wall2", (-6.0, -hd - 1.6, 3.4), (7.0, 3.2, 0.3))
    b.box("Trim", (-6.0, -hd - 3.2, 3.2), (7.1, 0.12, 0.7))
    b.box("Sign", (-6.0, -hd - 3.28, 3.2), (6.2, 0.06, 0.5))
    for sx in (-1, 1):
        b.cyl("Metal", (-6.0 + sx * 3.2, -hd - 3.0, 1.7), 0.1, 3.4, seg=8)
    # entrance carts + mat
    b.box("Dark", (-6.0, -hd - 0.8, 0.2), (2.6, 1.2, 0.02))
    # downpipes
    for sx in (-1, 1):
        downpipe(b, sx * (hw + 0.1), -hd - 0.1, 5.0)
    # ---- interior ----
    b.box("Trim", (0, 0, H + zb - 0.12), (W - 0.6, D - 0.6, 0.1))
    for ix in range(-8, 9, 2):
        for iy in range(-5, 6, 3):
            b.box("Light", (ix * 2.2, iy * 2.4, H + zb - 0.19), (2.2, 0.45, 0.04))
    # pillars
    for x in (-12, 0, 12):
        for y in (-4, 6):
            b.box("Wall2", (x, y, 2.6), (0.7, 0.7, 5.0))
    # shelf aisles (double sided gondolas) along Y
    ax = [-16.0, -12.0, -8.0, -4.0, 0.0, 4.0, 8.0, 12.0]
    colors = ("P1", "P2", "P3", "P4", "Trim", "Red")
    for ai, gx in enumerate(ax):
        y0, y1 = -6.0, 9.5
        gl = y1 - y0
        gy = (y0 + y1) / 2
        b.box("Shelf", (gx, gy, 0.85), (0.9, gl, 1.4))
        b.box("Shelf", (gx, gy, 1.78), (1.0, gl, 0.1))
        b.box("Wall2" if ai % 2 else "Wall", (gx, gy, 0.12 + 0.2), (1.0, gl + 0.02, 0.2))
        for sx in (-1, 1):
            for z in (0.62, 1.07, 1.52):
                y = y0 + 0.2
                while y < y1 - 0.4:
                    w = r.uniform(0.35, 0.6)
                    b.box(r.choice(colors), (gx + sx * 0.38, y + w / 2, z), (0.14, w - 0.04, r.uniform(0.25, 0.34)))
                    y += w
        b.box("Sign", (gx, y0 - 0.1, 3.9), (1.0, 0.05, 0.6))
        b.cyl("Metal", (gx - 0.4, y0 - 0.1, 4.35), 0.012, 0.8, seg=3)
        b.cyl("Metal", (gx + 0.4, y0 - 0.1, 4.35), 0.012, 0.8, seg=3)
    # fridge wall along back
    b.box("Shelf", (-4.0, hd - 0.7, 1.15), (26.0, 0.9, 2.2))
    for i in range(24):
        x = -16.5 + i * 1.07
        b.box("Glass", (x, hd - 1.17, 1.15), (1.0, 0.04, 1.9))
        for s in range(4):
            for k in range(4):
                b.box(r.choice(("P1", "P2", "P3", "P4", "Trim")), (x - 0.33 + k * 0.22, hd - 1.0, 0.45 + s * 0.45), (0.14, 0.14, 0.3))
    # deli / bakery counter in the back-right
    b.box("Trim", (16.0, 11.0, 0.55), (3.5, 6.0, 1.0))
    b.box("Glass", (14.9, 11.0, 1.3), (0.06, 5.8, 0.6))
    b.box("Wall2", (16.0, 11.0, 1.1), (3.7, 6.2, 0.08))
    for i in range(10):
        b.box(r.choice(("P4", "Wall", "Red")), (16.2, 8.7 + i * 0.5, 1.2), (0.4, 0.35, 0.16))
    # produce tables left-front
    for i in range(3):
        for j in range(2):
            px, py = -17.5 + i * 3.0, -9.0 + j * 2.5
            b.box("Wall2", (px, py, 0.4), (2.4, 1.6, 0.6))
            for k in range(14):
                b.blob(r.choice(("P1", "Leaf", "P4", "P3")), (px - 1.0 + (k % 7) * 0.33, py - 0.4 + (k // 7) * 0.8, 0.85), (0.3, 0.3, 0.26), seg=5, rings=3)
    # checkouts
    for i in range(5):
        cx = 4.0 + i * 3.3
        b.box("Wall2", (cx, -10.5, 0.55), (1.0, 3.0, 1.0))
        b.box("Dark", (cx + 0.05, -10.9, 1.08), (0.7, 2.0, 0.06))
        b.box("Metal", (cx - 0.3, -9.6, 1.28), (0.35, 0.4, 0.4))
        b.box("Sign", (cx, -12.0, 1.7), (0.8, 0.05, 0.4)) if False else None
        b.box("Metal", (cx + 1.0, -9.3, 0.5), (0.4, 0.4, 0.06))
        b.cyl("Metal", (cx + 1.0, -9.3, 0.25), 0.03, 0.5, seg=5)
        b.cyl("Metal", (cx, -9.0, 3.0), 0.02, 2.0, seg=3)
        b.box("Sign", (cx, -9.0, 4.0), (0.9, 0.05, 0.5))
    # baskets stack at the door + carts inside
    for i in range(6):
        b.box("Red", (-3.5, -hd + 1.5 + i * 0.0, 0.45 + i * 0.15), (0.6, 0.4, 0.14))
    # ---- roof ----
    b.box("Concrete", (0, 0, H + zb + 0.1 - 0.0), (W, D, 0.4))
    gaps = {'right': [(24.5, 26.5)]}
    parapet(b, "Wall", "Trim", W, D, ZR, h=1.0, t=0.3, gaps=gaps)
    b.box("Wall", (12.0, -8.0, ZR + 1.3), (3.2, 3.2, 2.6))
    b.box("Dark", (12.0, -9.65, ZR + 1.0), (1.0, 0.1, 2.0))
    b.box("Concrete", (12.0, -8.0, ZR + 2.7), (3.5, 3.5, 0.2))
    for i in range(5):
        ax_, ay_ = -12.0 + i * 3.5, 6.0
        b.box("Metal", (ax_, ay_, ZR + 0.45), (2.0, 1.4, 0.9))
        b.cyl("Dark", (ax_, ay_ - 0.0, ZR + 0.95), 0.55, 0.06, seg=10)
    for i in range(3):
        b.box("Glass", (-14.0 + i * 3.0, -6.0, ZR + 0.2), (2.0, 2.0, 0.4))
        b.box("Metal", (-14.0 + i * 3.0, -6.0, ZR + 0.08), (2.2, 2.2, 0.16))
    for x, y in ((0, 0), (5, -4), (-4, 2)):
        b.cyl("Metal", (x, y, ZR + 0.6), 0.1, 1.2, seg=6)
        b.cyl("Metal", (x, y, ZR + 1.3), 0.25, 0.1, seg=6)
    fire_escape(b, 'right', hw, 2.0, [0.0, ZR], "Metal")
    # ---- parking lot ----
    for i in range(16):
        x = -20.0 + i * 2.7
        b.box("White", (x, -hd - 7.0, 0.145), (0.12, 5.0, 0.01))
        b.box("White", (x, -hd - 14.0, 0.145), (0.12, 5.0, 0.01))
    b.box("White", (0, -hd - 9.7, 0.145), (W, 0.12, 0.01))
    b.box("White", (0, -hd - 11.3, 0.145), (W, 0.12, 0.01))
    for i in range(7):
        b.box("White", (-17 + i * 5.5, -hd - 10.5, 0.145), (2.5, 0.2, 0.01))
    b.box("Sign", (-14.0, -hd - 6.5, 0.15), (1.4, 1.4, 0.01))
    b.box("White", (-14.0, -hd - 6.5, 0.16), (0.2, 0.9, 0.01))
    # pole sign
    px, py = 16.0, -hd - 5.0
    b.cyl("Metal", (px, py, 3.5), 0.14, 7.0, seg=8)
    b.box("Sign", (px, py, 7.4), (3.2, 0.3, 2.0))
    b.box("Wall2", (px, py - 0.16, 7.4), (3.4, 0.06, 2.2))
    b.box("Wall", (px, py, 6.1), (2.6, 0.3, 0.5))
    # cart corral
    cx, cy = -10.0, -hd - 4.0
    b.box("Metal", (cx, cy, 0.8), (0.06, 3.4, 0.06))
    b.box("Metal", (cx - 0.6, cy, 0.8), (0.06, 3.4, 0.06))
    for sy in (-1.7, 1.7):
        b.box("Metal", (cx - 0.3, cy + sy, 0.45), (0.8, 0.05, 0.9))
    for i in range(7):
        y = cy - 1.5 + i * 0.5
        b.box("Metal", (cx - 0.3, y, 0.42), (0.5, 0.4, 0.04))
        b.box("Metal", (cx - 0.3, y, 0.7), (0.52, 0.42, 0.3))
        b.box("Red", (cx - 0.3, y, 0.95), (0.54, 0.44, 0.04))
        b.box("Metal", (cx - 0.05, y, 1.0), (0.04, 0.4, 0.04))
    # planters/trees + bollards + lamp posts
    for x in (-18, -2, 8, 18):
        b.rprism("Concrete", (x, -hd - 3.4, 0.35), 1.6, 1.6, 0.5, r=0.3, seg=3)
        b.cyl("Pot", (x, -hd - 3.4, 1.2), 0.1, 1.6, seg=5)
        b.blob("Leaf", (x, -hd - 3.4, 2.4), (1.8, 1.8, 1.6), seg=8, rings=4)
    for x in (-19, 6, 20):
        b.cyl("Metal", (x, -hd - 7.5, 2.8), 0.08, 5.6, seg=6)
        b.box("Light", (x, -hd - 7.5, 5.7), (0.9, 0.3, 0.1))
    for i in range(8):
        b.cyl("Wall2", (-2.0 + i * 1.6, -hd - 3.1, 0.4), 0.1, 0.8, seg=6) if False else None
    for x in (-3.0, -9.0):
        bike(b, x, -hd - 2.6, 1.57, col="P2")
    # vending machines left of entrance
    for i, cc in enumerate(("Red", "P2", "Red")):
        x = -18.0 + i * 1.1
        b.box(cc, (x, -hd - 0.9, 0.95), (1.0, 0.75, 1.9))
        b.box("Trim", (x, -hd - 1.28, 1.3), (0.8, 0.02, 0.8))
        for k in range(3):
            for j in range(2):
                b.box(r.choice(("P1", "P3", "P4")), (x - 0.25 + k * 0.25, -hd - 1.3, 1.1 + j * 0.35), (0.12, 0.03, 0.22))


# ============================================================ 6. MARUTA
PAL_MARUTA = {"Wall": "EFE3CC", "Trim": "F7F5EF", "Band": "C23B3B", "Glass": "A9D8E8", "Metal": "6B7178", "Concrete": "A8A39A",
              "Floor": "E8E1D5", "Floor2": "C9B79C", "Light": "FFF9E8", "Wood": "8B5A3C", "Sign": "C23B3B", "Room": "F1E4CC",
              "Curtain": "F4EEE2", "Lamp": "FFE2A0", "Pot": "C46A3C", "Leaf": "5E9A4E", "Accent": "3E7FB5", "Dark": "2B2B33",
              "P1": "E94F4F", "P2": "F2C94C", "Skin": "EBD3B8"}


def maruta(b):
    W, D = 30.0, 22.0
    hw, hd = W / 2, D / 2
    FH = 4.4
    ZT = 22.0
    zb = 0.0
    ZR = ZT + 0.2
    t = 0.4
    r = random.Random(55)
    b.box("Concrete", (0, -1.5, 0.08), (W + 3, D + 6.0, 0.16))
    b.box("Floor", (0, 0, 0.18), (W - 0.8, D - 0.8, 0.04))
    # hollow ground+2nd floor walls (0..8.8)
    E = [-15.0 + 3.75 * k for k in range(9)]
    ops = []
    for k in (0, 1, 2, 5, 6, 7):
        ops.append((E[k] + 0.4 + 15, E[k + 1] - 0.4 + 15, 0.6, 3.7, 3))
    ops.append((E[3] + 0.4 + 15, E[4] - 0.4 + 15, 0, 3.3))
    ops.append((E[4] + 0.4 + 15, E[5] - 0.4 + 15, 0, 3.3))
    wall(b, "Wall", (-hw, -hd), (hw, -hd), t, 2 * FH, ops, zb, frame="Metal")
    wall(b, "Wall", (-hw, hd), (hw, hd), t, 2 * FH, [(1.5, 3.5, 0, 2.5), (26.0, 28.0, 0, 2.5)], zb)
    wall(b, "Wall", (-hw, -hd), (-hw, hd), t, 2 * FH, [(4.0, 6.5, 0.8, 3.2, 3), (13.0, 15.5, 0.8, 3.2, 3)], zb, frame="Metal")
    wall(b, "Wall", (hw, -hd), (hw, hd), t, 2 * FH, [(4.0, 6.5, 0.8, 3.2, 3), (13.0, 15.5, 0.8, 3.2, 3)], zb, frame="Metal")
    # upper solid body
    b.box("Wall", (0, 0, 2 * FH + (ZT - 2 * FH) / 2), (W, D, ZT - 2 * FH))
    # slabs (ceiling over everything at 8.8 is part of solid body bottom) + mezzanine at 4.4 for y>2
    b.box("Floor2", (0, 6.5, FH - 0.15), (W - 0.8, 9.0, 0.3))
    b.box("Trim", (0, -2.5, 2 * FH - 0.1), (W - 0.8, 13.0, 0.2)) if False else None
    b.box("Trim", (0, 0, 2 * FH - 0.12), (W - 0.8, D - 0.8, 0.12))
    # facade: pilasters, bands, cornice
    for k, x in enumerate(E):
        b.box("Trim", (x, -hd - 0.15, ZT / 2), (0.8, 0.3, ZT))
    for f in range(1, 5):
        z = FH * f
        b.box("Band", (0, -hd - 0.1, z), (W + 0.3, 0.2, 0.55))
        for sx in (-1, 1):
            b.box("Band", (sx * (hw + 0.05), 0, z), (0.2, D + 0.3, 0.55)) if False else None
        b.box("Band", (-hw - 0.06, 0, z), (0.14, D, 0.5))
        b.box("Band", (hw + 0.06, 0, z), (0.14, D, 0.5))
    b.box("Trim", (0, -hd - 0.2, ZT - 0.25), (W + 0.7, 0.7, 0.5))
    b.box("Trim", (-hw - 0.2, 0, ZT - 0.25), (0.7, D + 0.7, 0.5))
    b.box("Trim", (hw + 0.2, 0, ZT - 0.25), (0.7, D + 0.7, 0.5))
    b.box("Trim", (0, hd + 0.2, ZT - 0.25), (W + 0.7, 0.7, 0.5))
    b.box("Trim", (0, -hd - 0.1, 0.3), (W + 0.4, 0.2, 0.5))
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box("Band", (sx * (hw + 0.1), sy * (hd + 0.1), ZT / 2), (0.5, 0.5, ZT))
    # upper windows front
    for f in range(1, 5):
        for k in range(8):
            xc = E[k] + 1.875
            b.window('front', xc, FH * f + 2.3, 2.4, 2.0, hd, frame="Trim", hood=None, panes=2)
    # side windows
    for f in range(1, 5):
        for k in range(5):
            u = -hd + 2.0 + k * 4.5
            for face, sg in (('left', 1), ('right', 1)):
                if f == 1 and k in (1, 3):
                    continue
                b.window(face, -u if face == 'left' else u, FH * f + 2.3, 2.2, 1.9, hw, frame="Trim", hood=None, panes=2)
    for f in range(1, 5):
        for xc in (-12.0, -4.0):
            b.window('back', xc * -1, FH * f + 2.3, 2.2, 1.9, hd, frame="Trim", hood=None, panes=2)
    # marquise
    b.box("Band", (0, -hd - 1.7, 3.9), (9.0, 3.4, 0.3))
    b.box("Trim", (0, -hd - 3.4, 3.75), (9.1, 0.12, 0.65))
    b.box("Sign", (0, -hd - 3.48, 3.75), (7.4, 0.06, 0.45))
    for sx in (-1, 1):
        for sy in (-1.4, -3.2):
            b.cyl("Metal", (sx * 4.3, -hd + sy, 1.9), 0.1, 3.8, seg=8)
    b.box("Dark", (0, -hd - 1.7, 0.2), (7.0, 3.0, 0.02))
    # roof deck + parapet + gaps for fire escape on the back wall
    b.box("Concrete", (0, 0, ZT + 0.0), (W, D, 0.4))
    parapet(b, "Wall", "Trim", W, D, ZR, h=1.0, t=0.4, gaps={'back': [(17.4, 20.4)]})
    # big roof sign on a truss
    sy = -hd + 1.2
    b.box("Sign", (0, sy, ZR + 2.9), (22.0, 0.4, 3.0))
    b.box("Trim", (0, sy - 0.05, ZR + 2.9), (22.4, 0.3, 3.4))
    for x in range(-10, 11, 2):
        b.box("Metal", (x, sy + 0.6, ZR + 1.5), (0.18, 0.18, 3.0))
        b.box("Metal", (x, sy + 0.6, ZR + 1.5), (0.1, 0.1, 3.4), ry=0.6) if x < 10 and False else None
    b.box("Metal", (0, sy + 0.6, ZR + 2.8), (21.5, 0.15, 0.15))
    b.box("Metal", (0, sy + 0.6, ZR + 0.4), (21.5, 0.15, 0.15))
    # water tank
    tx, ty = -10.0, 5.0
    for sx in (-1, 1):
        for sy2 in (-1, 1):
            b.box("Metal", (tx + sx * 1.0, ty + sy2 * 1.0, ZR + 1.0), (0.14, 0.14, 2.0))
    b.box("Metal", (tx, ty, ZR + 1.0), (2.2, 0.08, 0.08)) if False else None
    b.box("Metal", (tx, ty, ZR + 2.05), (2.5, 2.5, 0.12))
    b.cyl("Metal", (tx, ty, ZR + 3.3), 1.3, 2.4, seg=12)
    b.cyl("Metal", (tx, ty, ZR + 4.6), 1.35, 0.14, seg=12, r2=0.2)
    b.cyl("Metal", (tx + 1.5, ty, ZR + 1.0), 0.05, 2.0, seg=5)
    # stair hut + AC units + antenna
    b.box("Wall", (6.0, 5.0, ZR + 1.4), (3.4, 3.4, 2.8))
    b.box("Concrete", (6.0, 5.0, ZR + 2.9), (3.8, 3.8, 0.2))
    b.box("Dark", (6.0, 3.28, ZR + 1.1), (1.0, 0.1, 2.1))
    for i in range(5):
        b.box("Metal", (-2.0 + i * 2.6, 8.0, ZR + 0.5), (1.8, 1.2, 1.0))
        b.cyl("Dark", (-2.0 + i * 2.6, 8.0, ZR + 1.05), 0.45, 0.06, seg=10)
    for x, y in ((-2.0, 1.0), (1.0, 3.0)):
        b.cyl("Metal", (x, y, ZR + 1.0), 0.12, 2.0, seg=6)
        b.cyl("Metal", (x, y, ZR + 2.0), 0.3, 0.1, seg=6, r2=0.1)
    b.cyl("Metal", (10.0, 2.0, ZR + 2.5), 0.06, 5.0, seg=4)
    for z in (ZR + 1.5, ZR + 2.5, ZR + 3.5):
        b.box("Metal", (10.0, 2.0, z), (1.2, 0.05, 0.05))
    fire_escape(b, 'back', hd, 16.0, [0.0 + 0.0, FH, 2 * FH, 3 * FH, 4 * FH, ZR], "Metal") if False else None
    fire_escape(b, 'back', hd, 4.0, [0.0, FH, 2 * FH, 3 * FH, 4 * FH, ZR], "Metal")
    # ---- interior ----
    # pillars
    for x in (-9, 0, 9):
        for y in (-6, 0):
            b.rprism("Trim", (x, y, FH), 0.9, 0.9, 2 * FH - 0.3, r=0.2, seg=2)
            b.box("Band", (x, y, 0.5), (1.1, 1.1, 0.5))
    # carpet center
    b.box("Floor2", (0, -4.5, 0.215), (8.0, 9.0, 0.02))
    b.box("Band", (0, -4.5, 0.226), (7.0, 8.0, 0.01))
    # cosmetics counters + display islands
    for i, (cx, cy) in enumerate(((-11.0, -2.0), (-6.0, 0.5), (-11.0, 3.0), (4.5, -7.0), (-6.0, -7.5), (-11.0, -7.5), (11, -8), (12.5, -8))):
        if i >= 6:
            continue
        b.box("Wood", (cx, cy, 0.55), (3.0, 1.2, 1.0))
        b.box("Glass", (cx, cy, 1.15), (3.0, 1.2, 0.3))
        b.box("Trim", (cx, cy, 1.32), (3.1, 1.3, 0.05))
        for k in range(6):
            b.box(r.choice(("P1", "P2", "Accent", "Skin")), (cx - 1.2 + k * 0.48, cy, 1.42), (0.22, 0.3, 0.2))
        b.box("Sign", (cx, cy, 2.6), (1.0, 0.05, 0.5))
        b.cyl("Metal", (cx - 0.4, cy, 3.1), 0.012, 1.0, seg=3)
    # mannequins in vitrines & hall
    for (mx, my, c) in ((-13.1, -hd + 1.4, "Accent"), (-12.0, -hd + 1.4, "P1"), (-9.5, -hd + 1.4, "P2"), (-5.5, -hd + 1.4, "Accent"),
                        (-4.2, -hd + 1.4, "Band"), (5.5, -hd + 1.4, "P1"), (9.5, -hd + 1.4, "Accent"), (12.2, -hd + 1.4, "P2"),
                        (13.2, -hd + 1.4, "Band"), (-7.0, -5.0, "P1"), (-5.5, -5.2, "Accent"), (7.0, -4.5, "P2"), (5.8, -4.9, "Band")):
        mannequin(b, mx, my, rz=r.uniform(-0.4, 0.4), cloth=c)
    for k in (0, 1, 2, 5, 6, 7):
        b.box("Trim", (E[k] + 1.875, -hd + 0.9, 0.3), (2.8, 1.5, 0.2))
    # info desk
    b.rprism("Wood", (0, -2.0, 0.55), 2.6, 1.2, 1.0, r=0.4)
    b.rprism("Trim", (0, -2.0, 1.08), 2.8, 1.4, 0.07, r=0.45)
    b.box("Dark", (0.5, -2.0, 1.2), (0.4, 0.3, 0.3))
    # escalators (pair) up to the mezzanine at y=2
    steps = int(math.ceil(FH / 0.25))
    run = 0.3
    ytop = 2.0
    for ex in (8.5, 10.6):
        for j in range(1, steps + 1):
            zt = FH * j / steps
            ys = ytop - (steps - j) * run - run / 2
            b.box("Dark", (ex, ys, zt - 0.1), (1.0, run + 0.01, 0.2))
            b.box("Metal", (ex, ys, zt - 0.02), (0.96, run - 0.04, 0.03))
            for sx in (-1, 1):
                b.box("Metal", (ex + sx * 0.62, ys, zt + 0.4), (0.14, run + 0.01, 0.8))
                b.box("Dark", (ex + sx * 0.62, ys, zt + 0.84), (0.2, run + 0.01, 0.06))
    # mezzanine railing + displays
    b.box("Metal", (-4.0, 2.0, FH + 1.0), (22.0, 0.08, 0.08))
    b.box("Glass", (-4.0, 2.0, FH + 0.55), (22.0, 0.04, 0.9))
    for x in range(-15, 8, 3):
        b.box("Metal", (x + 0.0, 2.0, FH + 0.5), (0.08, 0.08, 1.0))
    b.box("Metal", (13.3, 2.0, FH + 1.0), (3.5, 0.08, 0.08))
    b.box("Glass", (13.3, 2.0, FH + 0.55), (3.5, 0.04, 0.9))
    for i in range(4):
        cx, cy = -10.0 + i * 5.0, 6.0
        b.box("Wood", (cx, cy, FH + 0.5), (3.0, 1.2, 0.9))
        b.box("Trim", (cx, cy, FH + 1.0), (3.1, 1.3, 0.06))
    for x in (-13.0, -5.0, 3.0):
        mannequin(b, x, 8.5, cloth="P2", z=FH)
    # hanging lamps + sign boards at ceiling
    for x in (-10, -3, 4, 11):
        for y in (-8, -3):
            b.blob("Lamp", (x, y, 3.4), (0.7, 0.7, 0.35), seg=8, rings=3)
            b.cyl("Metal", (x, y, 4.1), 0.012, 1.0, seg=3)
    for x in (-8, 0, 8):
        b.box("Band", (x, -9.5, 7.0), (4.0, 0.1, 1.2))
    for x, y in ((-4.0, 9.0), (4.0, 9.0)):
        b.box("Wood", (x, y, 0.5), (2.5, 1.0, 0.9))
    for x in (-12.0, -8.0):
        plants(b, [(x, 8.0)], pot="Pot", leaf="Leaf")
    for x in (-3.0, 3.0):
        plants(b, [(x, -hd + 0.9)], pot="Pot", leaf="Leaf")
    # outdoor: planters, banners, bikes
    for x in (-11, 11):
        b.rprism("Concrete", (x, -hd - 1.2, 0.35), 2.0, 1.0, 0.5, r=0.2, seg=2)
        b.blob("Leaf", (x, -hd - 1.2, 1.1), (1.7, 0.9, 1.2), seg=8, rings=4)
    for x in (-12.0, 12.0):
        b.box("Band", (x, -hd - 0.4, 6.5), (1.0, 0.06, 4.0)) if False else None
    bike(b, 5.0, -hd - 5.2, 0.4, col="Accent")
    bike(b, -6.0, -hd - 5.6, -0.3, col="P1")
    for sx in (-1, 1):
        downpipe(b, sx * (hw + 0.15), -hd - 0.15, ZT - 0.5)


# ============================================================ 7. GAROTA
PAL_GAROTA = {"Wall": "F6EBD9", "Wall2": "F2CBD0", "Wood": "8A5A3C", "Trim": "F7F5EF", "Roof": "4F6D8F", "RoofRib": "3F5877",
              "Glass": "A9D8E8", "Metal": "6B7178", "Concrete": "B0AB9F", "Floor": "9A6B4B", "Room": "F1E4CC", "Curtain": "F4EEE2",
              "Lamp": "FFE2A0", "Pot": "C46A3C", "Leaf": "5E9A4E", "Accent": "E57395", "Bark": "6B4A3A", "Blossom": "F6B6C8",
              "Pine": "3F7A4C", "Pond": "6FB6D6", "Sign": "F4F1E8", "Cloth": "8EC5E8"}


def garota(b):
    W, D = 10.0, 9.0
    hw, hd = W / 2, D / 2
    F0, F1, F2 = 0.5, 3.4, 6.2
    r = random.Random(77)
    # lot
    b.rprism("Concrete", (0, -2.2, 0.08), 17.0, 17.0, 0.16, r=0.5, seg=3)
    b.rprism("Wall", (0, 0, F0 / 2), W + 0.5, D + 0.5, F0, r=0.3, seg=3)
    b.rprism("Wall", (0, 0, (F0 + F1) / 2), W, D, F1 - F0, r=0.28, seg=3)
    b.rprism("Wood", (0, 0, F0 + 0.1), W + 0.1, D + 0.1, 0.2, r=0.3, seg=3)
    b.rprism("Wood", (0, 0, F1 + 0.05), W + 0.12, D + 0.12, 0.18, r=0.3, seg=3)
    # timber posts on facade
    for x in (-hw + 0.25, -1.4, 1.4, hw - 0.25):
        b.box("Wood", (x, -hd - 0.04, (F0 + F1) / 2), (0.16, 0.1, F1 - F0))
    # ground floor: engawa (left) with shoji, entrance (right) sliding door
    b.shoji('front', -2.8, F0 + 1.15, 2.6, 1.9, hd, "Wood", "Trim", nx=4, ny=5)
    b.shoji('front', -2.8, F0 + 1.15, 0.0, 0.0, hd, "Wood", "Trim", nx=1, ny=1) if False else None
    # engawa deck
    b.box("Wood", (-2.8, -hd - 0.6, F0 - 0.05), (3.6, 1.2, 0.1))
    for sx in (-1, 1):
        b.box("Wood", (-2.8 + sx * 1.7, -hd - 1.1, F0 / 2 - 0.05), (0.14, 0.14, F0))
    # entrance door (sliding, glass lattice)
    ex = 2.8
    b.box("Wood", (ex, -hd - 0.05, F0 + 1.15), (1.9, 0.1, 2.3))
    b.box("Glass", (ex, -hd - 0.1, F0 + 1.3), (1.5, 0.04, 1.6))
    for i in range(1, 4):
        b.box("Wood", (ex - 0.75 + i * 0.375, -hd - 0.12, F0 + 1.3), (0.04, 0.05, 1.6))
    for i in range(1, 4):
        b.box("Wood", (ex, -hd - 0.12, F0 + 0.5 + i * 0.4), (1.5, 0.05, 0.04))
    b.box("Wood", (ex, -hd - 0.12, F0 + 2.3), (2.1, 0.14, 0.14))
    b.box("Trim", (ex + 1.15, -hd - 0.1, F0 + 1.3), (0.16, 0.12, 0.3))  # nameplate base
    b.box("Sign", (ex + 1.2, -hd - 0.17, F0 + 1.55), (0.28, 0.03, 0.18))
    # genkan porch with canopy
    b.box("Concrete", (ex, -hd - 0.9, F0 - 0.1), (2.8, 1.6, 0.18))
    b.box("Concrete", (ex, -hd - 1.8, F0 - 0.28), (2.0, 0.5, 0.18))
    for sx in (-1, 1):
        b.box("Wood", (ex + sx * 1.3, -hd - 1.5, F0 + 1.25), (0.14, 0.14, 2.6))
    ang = math.radians(18)
    for sx in (-1, 1):
        b.box("Roof", (ex + sx * 0.75, -hd - 0.9, F0 + 2.85), (1.65, 2.2, 0.1), ry=-sx * ang)
    b.box("RoofRib", (ex, -hd - 0.9, F0 + 3.05), (0.14, 2.3, 0.12))
    lantern(b, ex + 0.95, -hd - 1.3, F0 + 2.3, 0.5, mat="Lamp", cap="Wood")
    # windows ground floor (right/left/back) -> fake rooms
    b.window('right', -2.0, F0 + 1.5, 1.6, 1.4, hw, frame="Trim", hood=None)
    b.window('right', 2.0, F0 + 1.5, 1.6, 1.4, hw, frame="Trim", hood=None)
    b.window('left', -2.0, F0 + 1.5, 1.6, 1.4, hw, frame="Trim", hood=None)
    b.window('left', 2.0, F0 + 1.5, 1.6, 1.4, hw, frame="Trim", hood=None)
    b.window('back', 0.0, F0 + 1.5, 2.2, 1.4, hd, frame="Trim", hood=None)
    # lower eave roof skirt
    rp = math.radians(22)
    dep = 1.0
    z = F1 + 0.2
    b.box("Roof", (0, -hd - dep / 2 + 0.1, z), (W + 0.7, dep / math.cos(rp), 0.12), rx=rp * 0.9)
    for sx in (-1, 1):
        b.box("Roof", (sx * (hw + dep / 2 - 0.1), 0, z), (D + 0.7, dep / math.cos(rp), 0.12), rz=math.pi / 2 * (-sx), rx=rp * 0.9)
    b.box("Roof", (0, hd + dep / 2 - 0.1, z), (W + 0.7, dep / math.cos(rp), 0.12), rx=-rp * 0.9)
    b.cyl("Metal", (0, -hd - dep - 0.02, z - 0.14), 0.06, W + 0.9, 'X', seg=6)
    # upper floor
    UW, UD = W - 0.8, D - 0.8
    b.rprism("Wall2", (0, 0, (F1 + 0.2 + F2) / 2), UW, UD, F2 - F1 - 0.2, r=0.26, seg=3)
    b.rprism("Wood", (0, 0, F2 - 0.1), UW + 0.1, UD + 0.1, 0.2, r=0.28, seg=3)
    # veranda on upper floor (front)
    vz = F1 + 0.35
    b.box("Wood", (0, -UD / 2 - 0.8, vz), (UW - 0.8, 1.6, 0.14))
    for x in (-UW / 2 + 0.5, UW / 2 - 0.5):
        pass
    for i in range(int((UW - 0.8) / 0.22) + 1):
        b.box("Wood", (-(UW - 0.8) / 2 + i * (UW - 0.8) / int((UW - 0.8) / 0.22), -UD / 2 - 1.58, vz + 0.55), (0.04, 0.04, 0.9))
    b.box("Wood", (0, -UD / 2 - 1.58, vz + 1.02), (UW - 0.7, 0.07, 0.07))
    for sx in (-1, 1):
        b.box("Wood", (sx * (UW - 0.8) / 2, -UD / 2 - 0.8, vz + 1.02), (0.07, 1.6, 0.07))
    for x in (-(UW - 0.8) / 2 + 0.1, (UW - 0.8) / 2 - 0.1):
        b.box("Wood", (x, -UD / 2 - 1.5, (F0 + vz) / 2 - 0.2), (0.14, 0.14, vz - F0 + 0.2)) if False else None
    # sliding doors/windows upper
    b.window('front', -1.8, vz + 1.3, 2.2, 2.0, UD / 2, frame="Trim", hood=None, panes=2)
    b.window('front', 2.0, vz + 1.3, 1.6, 2.0, UD / 2, frame="Trim", hood=None)
    # laundry
    b.cyl("Metal", (-0.3, -UD / 2 - 1.2, vz + 2.1), 0.025, 3.6, 'X', seg=5)
    for sx in (-2.1, 1.5):
        b.cyl("Metal", (sx, -UD / 2 - 1.2, vz + 1.1), 0.03, 2.0, seg=5)
    x = -1.8
    while x < 1.3:
        w = r.uniform(0.35, 0.6)
        b.box(r.choice(("Accent", "Trim", "Cloth")), (x + w / 2, -UD / 2 - 1.2, vz + 1.7), (w, 0.04, 0.7))
        x += w + 0.12
    plants(b, [(-UW / 2 + 0.9, -UD / 2 - 1.3), (UW / 2 - 0.9, -UD / 2 - 1.3)])
    for f, u, zc, w, h, half in (('left', -1.5, F1 + 1.8, 1.4, 1.5, UW / 2), ('left', 1.5, F1 + 1.8, 1.4, 1.5, UW / 2),
                                 ('right', -1.5, F1 + 1.8, 1.4, 1.5, UW / 2), ('right', 1.5, F1 + 1.8, 1.4, 1.5, UW / 2),
                                 ('back', -1.5, F1 + 1.8, 1.4, 1.5, UD / 2), ('back', 1.5, F1 + 1.8, 1.4, 1.5, UD / 2)):
        b.window(f, u, zc, w, h, half, frame="Trim", hood=None)
    # upper hip roof (irimoya)
    b.hip_roof("Roof", 0, 0, UW, UD, F2, 28, ov=1.1, ridge_g="RoofRib", ribs=True, rib_g="RoofRib", irimoya=True, gable_g="Wall2")
    # chimney vent
    b.cyl("Metal", (2.2, 1.0, F2 + 3.0), 0.1, 1.0, seg=6)
    b.cyl("Metal", (2.2, 1.0, F2 + 3.55), 0.2, 0.14, seg=6)
    for sx in (-1, 1):
        downpipe(b, sx * (hw + 0.1), -hd - 0.1, F1 + 0.05)
    # ---------- garden ----------
    gz = 0.16
    # wall around lot (low plaster wall with tile cap) y=-9.0 front, x=+-8 sides, back y=5
    t = 0.35
    wh = 1.1
    X0, X1, Y0, Y1 = -8.0, 8.0, -9.5, 5.0
    wall(b, "Wall", (X0, Y0), (X1, Y0), t, wh, [(6.8, 9.2, 0, wh)], 0.1)
    wall(b, "Wall", (X0, Y0), (X0, Y1), t, wh, [], 0.1)
    wall(b, "Wall", (X1, Y0), (X1, Y1), t, wh, [], 0.1)
    wall(b, "Wall", (X0, Y1), (X1, Y1), t, wh, [], 0.1)
    for (a, c) in (((X0, Y0), (X1, Y0)), ((X0, Y0), (X0, Y1)), ((X1, Y0), (X1, Y1)), ((X0, Y1), (X1, Y1))):
        wall(b, "Roof", a, c, t + 0.2, 0.14, [(6.8, 9.2, 0, 0.14)] if a[1] == Y0 and c[1] == Y0 else [], 0.1 + wh)
    # wood board accents on the wall
    for i in range(8):
        x = X0 + 1.0 + i * 1.7
        if abs(x) < 1.8:
            continue
        b.box("Wood", (x, Y0 - 0.18, 0.7), (0.12, 0.05, 0.9))
    # gate: posts + roof + leaves (open)
    for sx in (-1, 1):
        b.box("Wood", (sx * 1.45, Y0, 1.1), (0.28, 0.28, 2.2))
    b.box("Wood", (0, Y0, 2.15), (3.4, 0.3, 0.18))
    for sx in (-1, 1):
        b.box("Roof", (sx * 0.85, Y0, 2.5), (1.9, 1.8, 0.1), ry=-sx * math.radians(20))
    b.box("RoofRib", (0, Y0, 2.72), (0.2, 1.9, 0.12))
    b.box("Wood", (-1.15, Y0 - 0.75, 0.9), (0.06, 1.3, 1.7), rz=0.0) if False else None
    for sx in (-1, 1):
        px, py = rot(sx * 1.2, Y0, sx * 1.1, 0.0, -0.45)
        b.box("Wood", (px, py, 0.95), (0.9, 0.07, 1.7), rz=sx * 1.1)
        b.box("Metal", (px, py - 0.04, 0.95), (0.9, 0.02, 0.06), rz=sx * 1.1)
    b.box("Sign", (1.45, Y0 - 0.17, 1.5), (0.2, 0.03, 0.34))
    b.box("Wood", (1.45, Y0 - 0.15, 1.5), (0.26, 0.03, 0.4))
    b.box("Metal", (-1.45, Y0 - 0.16, 1.2), (0.22, 0.04, 0.2))
    lantern(b, 0, Y0 - 0.1, 1.7, 0.5, mat="Lamp", cap="Wood")
    # stone path (stepping stones) gate -> engawa/door
    for i in range(7):
        sx = 0.0 + (ex * 0.8 - 0.0) * (i / 7.0) * 0.9
        b.cyl("Concrete", (sx, Y0 + 1.2 + i * 0.85, gz + 0.04), 0.38, 0.1, seg=8)
    for i in range(5):
        b.cyl("Concrete", (-0.4 - i * 0.55 - 0.3, -hd - 3.0 + i * 0.1 - 2.0 + (0 if i < 5 else 0), gz + 0.04), 0.0001, 0.001, seg=3) if False else None
    # pond with stones + bridge (left)
    px, py = -5.2, -6.4
    b.rprism("Concrete", (px, py, gz + 0.05), 3.8, 2.6, 0.12, r=1.0, seg=4)
    b.rprism("Pond", (px, py, gz + 0.12), 3.4, 2.2, 0.06, r=0.9, seg=4)
    for k in range(10):
        a = k * 0.63
        b.blob("Concrete", (px + 1.75 * math.cos(a), py + 1.15 * math.sin(a), gz + 0.15), (0.45, 0.4, 0.3), seg=6, rings=3)
    b.box("Wood", (px, py, gz + 0.45), (0.9, 2.7, 0.08))
    for sx in (-1, 1):
        b.box("Wood", (px + sx * 0.4, py, gz + 0.75), (0.05, 2.7, 0.05))
    # stone lantern near pond
    sx_, sy_ = -3.4, -7.8
    b.box("Concrete", (sx_, sy_, gz + 0.12), (0.7, 0.7, 0.2))
    b.cyl("Concrete", (sx_, sy_, gz + 0.65), 0.12, 0.8, seg=6)
    b.box("Concrete", (sx_, sy_, gz + 1.15), (0.5, 0.5, 0.2))
    b.box("Lamp", (sx_, sy_, gz + 1.17), (0.28, 0.28, 0.12))
    b.box("Concrete", (sx_, sy_, gz + 1.38), (0.75, 0.75, 0.12))
    # trees: sakura (left-back), pine (right), small maples
    b.round_tree(-6.2, -2.2, 1.15, trunk="Bark", leaf="Blossom", seed=3)
    b.pine(6.2, -6.8, 1.1, trunk="Bark", leaf="Pine", seed=5)
    b.round_tree(6.4, -1.0, 0.7, trunk="Bark", leaf="Leaf", seed=9)
    # hedges + flower beds + garden props
    hedge(b, 0, 4.4, 14.0)
    hedge(b, -7.5, -1.0, 7.0, axis='Y') if False else None
    for i in range(4):
        bx_, by_ = 4.0 + (i % 2) * 1.2, -4.6 + (i // 2) * 0.9
        b.rprism("Wood", (bx_, by_, gz + 0.12), 1.0, 0.7, 0.24, r=0.1, seg=2)
        for k in range(5):
            b.blob(r.choice(("Accent", "Blossom", "Cloth", "Leaf")), (bx_ - 0.35 + k * 0.17, by_ + r.uniform(-0.15, 0.15), gz + 0.35), (0.2, 0.2, 0.22), seg=5, rings=3)
    b.box("Wood", (-3.0, -hd - 2.1, 0.5), (0.03, 0.03, 0.03)) if False else None
    plants(b, [(ex - 1.5, -hd - 1.8), (ex + 2.0, -hd - 1.7)])
    bike(b, 5.9, -3.2, 1.5, col="Accent", tire="Metal")
    b.box("Metal", (-7.5, Y0 + 0.6, 0.9), (0.4, 0.3, 0.45))  # mailbox
    b.box("Metal", (-7.5, Y0 + 0.6, 0.4), (0.08, 0.08, 0.8))
    b.box("Accent", (-7.5, Y0 + 0.45, 1.0), (0.25, 0.02, 0.1))


LANDMARKS = [
    ("Soba", soba, PAL_SOBA, ("Wall", "Wall2", "Wood", "WoodL", "Roof", "Concrete"), ("Wall", "Roof")),
    ("Sole", sole, PAL_SOLE, ("Wall", "Green", "Roof", "Concrete", "Trim", "Wood"), ("Wall", "Roof")),
    ("Luna", luna, PAL_LUNA, ("Wall", "Stone", "Awn", "Frame", "Concrete", "Roof"), ("Wall",)),
    ("Sakura", sakura, PAL_SAKURA, ("Wall", "Pink", "Roof", "Concrete", "Trim"), ("Wall", "Roof")),
    ("SunMart", sunmart, PAL_SUN, ("Wall", "Wall2", "Concrete", "Trim", "Shelf", "Metal"), ("Wall",)),
    ("Maruta", maruta, PAL_MARUTA, ("Wall", "Trim", "Band", "Concrete", "Metal"), ("Wall",)),
    ("Garota", garota, PAL_GAROTA, ("Wall", "Wall2", "Wood", "Roof", "Concrete", "Trim"), ("Wall", "Roof")),
]


def build_all(spacing=150.0, only=None):
    col = get_col("LM_A")
    made_all = {}
    for i, (prefix, fn, PAL, ok, bk) in enumerate(LANDMARKS):
        if only and prefix not in only:
            continue
        b = B(prefix, PAL, origin=(i * spacing, 0, 0))
        fn(b)
        made_all[prefix] = finish_lm(b, col, ok, bk)
    return col, made_all
