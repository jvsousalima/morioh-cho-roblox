# Landmarks group B for Shinmori-Cho: Hotel, School, Gym, Pool, Stadium, Plant.
# exec after morioh_kit.py in the same globals dict (needs B, Vector, bpy, planar_uv, get_col, tri_count, export).
import math, random

FACE = {'+y': 0.0, '-x': math.pi / 2, '-y': math.pi, '+x': -math.pi / 2}


# ------------------------------------------------------------------ generic helpers
def bx(b, g, axis, c, a, z, sa, sz, st):
    """box on a wall plane. axis 'x': wall runs along x at y=c ; 'y': runs along y at x=c.
    a=position along wall, sa=length along wall, sz=height, st=thickness"""
    if axis == 'x':
        b.box(g, (a, c, z), (sa, st, sz))
    else:
        b.box(g, (c, a, z), (st, sa, sz))


def wall(b, g, axis, c, a0, a1, z0, z1, t, gaps=()):
    """wall with gaps=[(g0,g1,top_abs)] : opening from z0 up to top_abs (lintel above)."""
    segs, cur = [], a0
    for g0, g1, top in sorted(gaps):
        if g0 > cur:
            segs.append((cur, g0))
        cur = g1
    if cur < a1:
        segs.append((cur, a1))

    def put(p0, p1, zz0, zz1):
        if p1 - p0 < 0.001 or zz1 - zz0 < 0.001:
            return
        bx(b, g, axis, c, (p0 + p1) / 2, (zz0 + zz1) / 2, p1 - p0, zz1 - zz0, t)
    for s0, s1 in segs:
        put(s0, s1, z0, z1)
    for g0, g1, top in gaps:
        put(g0, g1, top, z1)


def glass_wall(b, axis, c, a0, a1, z0, z1, t=0.4, sill=0.8, head=0.9, pier=3.0, wallg='Trim', glass='Glass',
               frame='Metal', pw=0.5):
    bx(b, wallg, axis, c, (a0 + a1) / 2, z0 + sill / 2, a1 - a0, sill, t)
    bx(b, wallg, axis, c, (a0 + a1) / 2, z1 - head / 2, a1 - a0, head, t)
    n = max(1, int(round((a1 - a0) / pier)))
    step = (a1 - a0) / n
    zm = (z0 + sill + z1 - head) / 2
    hh = z1 - head - z0 - sill
    for i in range(n + 1):
        a = min(max(a0 + i * step, a0 + pw / 2), a1 - pw / 2)
        bx(b, wallg, axis, c, a, zm, pw, hh, t)
    for i in range(n):
        ac = a0 + (i + 0.5) * step
        bx(b, glass, axis, c, ac, zm, step - pw, hh, 0.06)
        bx(b, frame, axis, c, ac, zm, 0.05, hh, 0.1)


def win(b, axis, c, a, z, w, h, out=-1, frame='Metal', glass='Glass', sill='Trim', curtain=None):
    """simple window on the outside of a wall plane c (outward normal sign = out)."""
    o = out
    bx(b, glass, axis, c + o * 0.03, a, z, w, h, 0.06)
    for dz in (h / 2 + 0.05, -h / 2 - 0.05):
        bx(b, frame, axis, c + o * 0.06, a, z + dz, w + 0.2, 0.1, 0.12)
    for da in (-w / 2 - 0.05, w / 2 + 0.05):
        bx(b, frame, axis, c + o * 0.06, a + da, z, 0.1, h, 0.12)
    bx(b, frame, axis, c + o * 0.06, a, z, 0.05, h, 0.1)
    if sill:
        bx(b, sill, axis, c + o * 0.14, a, z - h / 2 - 0.14, w + 0.4, 0.08, 0.28)
    if curtain:
        bx(b, curtain, axis, c + o * 0.02, a - w * 0.28, z, w * 0.3, h * 0.92, 0.05)


def window_band(b, axis, c, out, a0, a1, z0, h, mull=1.5, glass='Glass', frame='Metal', beam='Trim', gaps=()):
    """continuous ribbon window on a solid wall (school style)."""
    o = out
    segs, cur = [], a0
    for g0, g1 in sorted(gaps):
        if g0 > cur:
            segs.append((cur, g0))
        cur = g1
    if cur < a1:
        segs.append((cur, a1))
    for s0, s1 in segs:
        L = s1 - s0
        if L < 0.5:
            continue
        m = (s0 + s1) / 2
        bx(b, glass, axis, c + o * 0.04, m, z0 + h / 2, L, h, 0.06)
        bx(b, beam, axis, c + o * 0.1, m, z0 - 0.06, L, 0.12, 0.26)
        bx(b, beam, axis, c + o * 0.08, m, z0 + h + 0.05, L, 0.1, 0.2)
        bx(b, frame, axis, c + o * 0.07, m, z0 + h * 0.5, L, 0.05, 0.1)
        n = max(1, int(round(L / mull)))
        for i in range(n + 1):
            bx(b, frame, axis, c + o * 0.07, s0 + i * L / n, z0 + h / 2, 0.07, h, 0.1)


def bar(b, g, p, q, z, w, h):
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    if L < 0.001:
        return
    b.box(g, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z), (L, w, h), rz=math.atan2(q[1] - p[1], q[0] - p[0]))


def beam(b, g, A, B2, w):
    A, B2 = Vector(A), Vector(B2)
    d = B2 - A
    m = (A + B2) / 2
    b.box(g, m, (d.length, w, w), rz=math.atan2(d.y, d.x), ry=-math.atan2(d.z, math.hypot(d.x, d.y)))


def railing(b, pts, z, h=1.0, g='Metal', step=1.6, mid=True, w=0.05, infill=None):
    for p, q in zip(pts, pts[1:]):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        bar(b, g, p, q, z + h, w * 1.3, w)
        if mid and not infill:
            bar(b, g, p, q, z + h * 0.5, w * 0.7, w * 0.7)
        if infill:
            bar(b, infill, p, q, z + h * 0.52, 0.03, h * 0.78)
        n = max(1, int(L / step + 0.5))
        for i in range(n + 1):
            t = i / n
            b.box(g, (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, z + h / 2), (w, w, h))


def fence(b, pts, z, h, post='Metal', mesh='Fence', be=0.4, pstep=3.0, rails=(0.08, 0.5, 0.97), pw=0.1, bw=0.03):
    for p, q in zip(pts, pts[1:]):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if L < 0.05:
            continue
        for fr in rails:
            bar(b, post, p, q, z + h * fr, 0.05, 0.05)
        n = max(1, int(round(L / pstep)))
        for i in range(n + 1):
            t = i / n
            b.box(post, (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, z + h / 2 + 0.05), (pw, pw, h + 0.1))
        m = max(1, int(L / be))
        for i in range(m):
            t = (i + 0.5) / m
            b.box(mesh, (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, z + h / 2), (bw, bw, h * 0.92))


def lbox(b, g, x, y, th, lx, ly, z, sx, sy, sz):
    c, s = math.cos(th), math.sin(th)
    b.box(g, (x + lx * c - ly * s, y + lx * s + ly * c, z), (sx, sy, sz), rz=th)


def steps_solid(b, g, x, y, z0, d, n, rise, run, w, zb=0.0):
    """solid stairs starting at (x,y) climbing along direction d=(dx,dy) (unit axis)."""
    L = n * run
    for i in range(n):
        top = z0 + (i + 1) * rise
        s0, s1 = i * run, L
        cl = (s0 + s1) / 2
        px, py = x + d[0] * cl, y + d[1] * cl
        size = (s1 - s0, w, top - zb) if d[0] != 0 else (w, s1 - s0, top - zb)
        b.box(g, (px, py, zb + (top - zb) / 2), size)


def plant(b, x, y, s=1.0, z0=0.0, pot='Pot', leaf='Leaf'):
    b.cyl(pot, (x, y, z0 + 0.3 * s), 0.3 * s, 0.6 * s, seg=8, r2=0.22 * s)
    b.blob(leaf, (x, y, z0 + 0.95 * s), (0.9 * s, 0.9 * s, 0.9 * s), seg=7, rings=4)
    b.blob(leaf, (x + 0.2 * s, y + 0.1 * s, z0 + 1.35 * s), (0.6 * s, 0.6 * s, 0.6 * s), seg=6, rings=3)


def ac_unit(b, x, y, z, mat='Concrete', fan='Metal', w=1.6, d=0.7, h=0.9):
    b.box(mat, (x, y, z + h / 2), (w, d, h))
    b.cyl(fan, (x - w * 0.18, y - d / 2 - 0.02, z + h / 2), h * 0.36, 0.05, 'Y', 10)
    b.box(fan, (x + w * 0.28, y - d / 2 - 0.02, z + h / 2), (0.28, 0.04, h * 0.7))


def fire_escape(b, mode, c, out, v0, levels, g='Metal', run=0.27, rmax=0.22, lanes=(0.8, 2.0), lw=1.0, pl=1.5):
    """switchback fire escape. mode 'x': wall normal along x (runs along y); 'y': wall normal along y.
    c = wall plane coordinate, out = +1/-1 outward, v0 = start along wall, levels = platform z list (first = ground)."""
    def W(u, v):
        return (c + out * u, v) if mode == 'x' else (v, c + out * u)

    def sz(su, sv):
        return (su, sv) if mode == 'x' else (sv, su)
    um0, um1 = 0.1, lanes[1] + lw / 2 + 0.1
    v = v0
    info = []
    for i in range(len(levels) - 1):
        zb, zt = levels[i], levels[i + 1]
        n = int(math.ceil((zt - zb) / rmax))
        rise = (zt - zb) / n
        d = 1 if i % 2 == 0 else -1
        ul = lanes[i % 2]
        for k in range(n):
            vk = v + d * (k + 0.5) * run
            x, y = W(ul, vk)
            s = sz(lw, run + 0.02)
            b.box(g, (x, y, zb + (k + 1) * rise - 0.03), (s[0], s[1], 0.06))
        ve = v + d * n * run
        for sd in (-1, 1):
            us = ul + sd * (lw / 2 - 0.03)
            Ax, Ay = W(us, v)
            Bx_, By_ = W(us, ve)
            beam(b, g, (Ax, Ay, zb - 0.12), (Bx_, By_, zt - 0.12), 0.09)
            beam(b, g, (Ax, Ay, zb + 0.95), (Bx_, By_, zt + 0.95), 0.05)
            for k in range(0, n + 1, 4):
                vk = v + d * k * run
                px, py = W(us, vk)
                b.box(g, (px, py, zb + k * rise + 0.5), (0.04, 0.04, 1.0))
        pc = ve + d * pl / 2
        x, y = W((um0 + um1) / 2, pc)
        s = sz(um1 - um0, pl)
        b.box(g, (x, y, zt - 0.06), (s[0], s[1], 0.12))
        railing(b, [W(um1, ve), W(um1, ve + d * pl), W(um0, ve + d * pl)], zt, 1.0, g, step=1.2)
        for (uu, vv) in ((um1 - 0.1, ve + d * (pl - 0.1)), (um1 - 0.1, ve + d * 0.1)):
            px, py = W(uu, vv)
            b.box(g, (px, py, (zt - 0.12) / 2), (0.1, 0.1, zt - 0.12))
        info.append((zt, ve, pl * d))
        v = ve
    return info


def sofa(b, x, y, face, col, z0=0.26, w=2.2, d=0.9):
    th = FACE[face]

    def lb(g, lx, ly, z, sx, sy, sz):
        lbox(b, g, x, y, th, lx, ly, z0 + z, sx, sy, sz)
    lb(col, 0, 0, 0.22, w, d, 0.3)
    lb(col, 0, 0.05, 0.46, w - 0.5, d - 0.2, 0.18)
    lb(col, 0, -d / 2 + 0.14, 0.62, w, 0.28, 0.62)
    for s in (-1, 1):
        lb(col, s * (w / 2 - 0.12), 0, 0.42, 0.24, d, 0.5)
        lb('Wood', s * (w / 2 - 0.12), d / 2 - 0.1, 0.04, 0.08, 0.08, 0.08)
        lb('Wood', s * (w / 2 - 0.12), -d / 2 + 0.1, 0.04, 0.08, 0.08, 0.08)


# ------------------------------------------------------------------ HOTEL
HOTEL_PAL = {"Wall": "F6F4EE", "Trim": "E6DCC8", "Accent": "27456B", "Gold": "D9B25A", "Glass": "8CC3DE", "Metal": "5C6670",
             "Concrete": "BDB8AE", "Floor": "F0E9DA", "Rug": "9E3B3B", "Sofa": "C4553F", "Sofa2": "2F6F8F", "Wood": "6B4A3A",
             "Lamp": "FFE9A8", "Roof": "8E8A83", "Heli": "3A3F47", "HeliLine": "F2C94C", "Tank": "9AA7B4", "Sign": "1F4E79",
             "Leaf": "5E9A4E", "Pot": "C46A3C", "Curtain": "F4EEE2"}


def hotel(b):
    hx, hy = 20.0, 9.0
    H0, FH, NF = 5.0, 3.375, 8
    TOP = H0 + FH * NF
    # plaza + lobby floor
    b.box("Concrete", (0, -4, 0.1), (48, 40, 0.2))
    b.box("Floor", (0, 0, 0.23), (2 * hx - 1.0, 2 * hy - 1.0, 0.06))
    for (sx, sy, cx, cy) in ((2 * hx - 3.0, 0.1, 0, 7.4), (2 * hx - 3.0, 0.1, 0, -7.4), (0.1, 2 * hy - 3.0, 18.2, 0), (0.1, 2 * hy - 3.0, -18.2, 0)):
        b.box("Gold", (cx, cy, 0.265), (sx, sy, 0.02))
    b.box("Rug", (0, -13.0, 0.215), (3.2, 10.0, 0.03))
    # lobby walls
    t = 0.4
    wall(b, "Trim", 'x', hy - 0.2, -hx, hx, 0.2, H0, t)                                     # back
    glass_wall(b, 'x', -hy + 0.2, -hx, -1.6, 0.2, H0, t, sill=0.7, head=1.0, pier=3.2)       # front glass (two spans + door)
    glass_wall(b, 'x', -hy + 0.2, 1.6, hx, 0.2, H0, t, sill=0.7, head=1.0, pier=3.2)
    bx(b, "Trim", 'x', -hy + 0.2, 0, H0 - 0.5, 3.2, 1.0, t)
    bx(b, "Glass", 'x', -hy + 0.2, 0, 3.7, 3.2, 0.9, 0.06)
    for s in (-1, 1):
        bx(b, "Gold", 'x', -hy + 0.2, s * 1.6, 2.2, 0.35, 4.0, 0.5)
    for sx in (-1, 1):
        glass_wall(b, 'y', sx * (hx - 0.2), -hy + 0.4, hy - 0.4, 0.2, H0, t, sill=0.8, head=1.0, pier=3.6)
    # ceiling lights, beams
    for x in (-16, -10.5, 10.5, 16):
        for y in (-6, -1.5, 3, 6.5):
            b.box("Lamp", (x, y, H0 - 0.05), (1.2, 1.2, 0.04))
    for x in (-14, -7, 7, 14):
        b.box("Trim", (x, 0, H0 - 0.15), (0.6, 2 * hy - 1, 0.3))
    # chandelier
    b.cyl("Gold", (0, 0, H0 - 0.12), 0.25, 0.22, seg=8)
    b.cyl("Gold", (0, 0, H0 - 0.7), 0.03, 1.2, seg=6)
    for rr, zz, n in ((1.0, 3.9, 10), (1.8, 3.6, 14)):
        b.cyl("Gold", (0, 0, zz), rr, 0.1, seg=18, r2=rr)
        for i in range(n):
            a = 2 * math.pi * i / n
            b.blob("Lamp", (rr * math.cos(a), rr * math.sin(a), zz - 0.28), (0.22, 0.22, 0.46), seg=6, rings=3)
            b.box("Gold", (rr * math.cos(a), rr * math.sin(a), zz + 0.2), (0.04, 0.04, 0.3))
    # reception desk, sign, elevators
    b.box("Wood", (0, 4.3, 0.8), (11.0, 1.0, 1.1))
    b.box("Gold", (0, 4.3, 1.4), (11.4, 1.3, 0.08))
    b.box("Gold", (0, 3.78, 0.5), (11.0, 0.05, 0.12))
    b.box("Wood", (-5.9, 2.9, 0.8), (1.0, 3.0, 1.1))
    b.box("Gold", (-5.9, 2.9, 1.4), (1.3, 3.4, 0.08))
    for x in (-3.5, 0.5, 3.5):
        b.box("Metal", (x, 4.5, 1.7), (0.7, 0.06, 0.45))
        b.box("Lamp", (x, 4.46, 1.7), (0.6, 0.02, 0.35))
    b.box("Sign", (0, hy - 0.45, 3.25), (8.0, 0.1, 1.2))
    for sx in (-1, 1):
        b.box("Gold", (0, hy - 0.5, 3.25 + sx * 0.65), (8.3, 0.06, 0.1))
    for x in (-14.5, -11.5, 11.5, 14.5):
        b.box("Metal", (x, hy - 0.45, 1.3), (1.5, 0.1, 2.3))
        b.box("Gold", (x, hy - 0.47, 1.3), (0.05, 0.1, 2.3))
        b.box("Gold", (x, hy - 0.47, 2.5), (1.7, 0.1, 0.12))
    # seating areas
    b.box("Rug", (-11.5, -2.5, 0.29), (8.0, 5.5, 0.04))
    b.box("Rug", (11.5, -2.5, 0.29), (8.0, 5.5, 0.04))
    sofa(b, -11.5, -4.4, '+y', "Sofa")
    sofa(b, -11.5, -0.6, '-y', "Sofa")
    sofa(b, -14.4, -2.5, '+x', "Sofa2", w=1.9)
    sofa(b, 11.5, -4.4, '+y', "Sofa2")
    sofa(b, 11.5, -0.6, '-y', "Sofa2")
    sofa(b, 14.4, -2.5, '-x', "Sofa", w=1.9)
    for x in (-11.5, 11.5):
        b.box("Wood", (x, -2.5, 0.5), (1.4, 0.8, 0.07))
        b.box("Gold", (x, -2.5, 0.56), (1.0, 0.5, 0.02))
        for dx in (-0.6, 0.6):
            b.box("Wood", (x + dx, -2.5, 0.38), (0.06, 0.06, 0.24))
    for (x, y) in ((-17.5, -6.5), (17.5, -6.5), (-17.5, 6), (17.5, 6), (-7, -7), (7, -7)):
        plant(b, x, y, 1.1, z0=0.26)
    for (x, y) in ((-9, -4.5), (9, -4.5), (-9, 2), (9, 2)):
        b.cyl("Trim", (x, y, 2.6), 0.45, 5.0, seg=12)
        b.cyl("Gold", (x, y, 0.4), 0.55, 0.3, seg=12)
        b.cyl("Gold", (x, y, 4.75), 0.55, 0.3, seg=12)
    # ---- tower
    b.rprism("Wall", (0, 0, (H0 + TOP) / 2), 2 * hx, 2 * hy, TOP - H0, r=0.5, seg=2)
    b.rprism("Gold", (0, 0, H0 + 0.12), 2 * hx + 0.3, 2 * hy + 0.3, 0.3, r=0.55, seg=2)
    b.rprism("Trim", (0, 0, TOP - 0.2), 2 * hx + 0.8, 2 * hy + 0.8, 0.5, r=0.6, seg=2)
    for sx in (-1, 1):
        b.box("Trim", (sx * (hx - 0.3), -hy - 0.12, (H0 + TOP) / 2), (1.4, 0.34, TOP - H0 - 0.6))
        b.box("Trim", (sx * (hx + 0.12), -hy + 0.3, (H0 + TOP) / 2), (0.34, 1.4, TOP - H0 - 0.6))
    nb = 8
    bw = 38.0 / nb
    for f in range(NF):
        z0 = H0 + f * FH
        b.box("Trim", (0, -hy - 0.8, z0 + 0.14), (38.0, 1.6, 0.28))
        b.box("Accent", (0, -hy - 1.62, z0 + 0.14), (38.2, 0.06, 0.2))
        for sx in (-1, 1):
            b.box("Trim", (sx * 19.0, -hy - 0.8, z0 + 0.14), (0.3, 1.6, 0.28))
        railing(b, [(-19, -hy - 1.55), (19, -hy - 1.55)], z0 + 0.28, 1.0, "Metal", step=1.9, infill="Glass")
        railing(b, [(-19, -hy - 1.55), (-19, -hy - 0.1)], z0 + 0.28, 1.0, "Metal", step=1.5, infill="Glass")
        railing(b, [(19, -hy - 1.55), (19, -hy - 0.1)], z0 + 0.28, 1.0, "Metal", step=1.5, infill="Glass")
        for i in range(nb):
            cx = -19 + bw * (i + 0.5)
            zc = z0 + 1.35
            b.box("Glass", (cx, -hy - 0.04, zc), (3.4, 0.06, 2.3))
            for dz in (1.18, -1.18):
                b.box("Metal", (cx, -hy - 0.08, zc + dz), (3.5, 0.1, 0.07))
            for dx in (-1.72, 0, 1.72):
                b.box("Metal", (cx + dx, -hy - 0.08, zc), (0.07, 0.1, 2.35))
            b.box("Curtain", (cx - 1.1, -hy - 0.02, zc), (0.9, 0.04, 2.2))
            b.box("Curtain", (cx + 1.1, -hy - 0.02, zc), (0.9, 0.04, 2.2))
        for i in range(nb + 1):
            b.box("Trim", (-19 + bw * i, -hy - 0.12, z0 + FH / 2 + 0.1), (0.5, 0.3, FH - 0.45))
        # back + sides: windows
        for i in range(7):
            win(b, 'x', hy, -17.4 + i * 5.8, z0 + 1.6, 1.8, 1.3, out=+1, curtain="Curtain")
        for sx in (-1, 1):
            for j in range(4):
                win(b, 'y', sx * hx, -6.5 + j * 4.4 + 0.5, z0 + 1.6, 1.5, 1.3, out=sx, curtain="Curtain")
    # roof
    b.box("Roof", (0, 0, TOP + 0.05), (2 * hx - 0.6, 2 * hy - 0.6, 0.1))
    pz = TOP + 0.1
    gap = (-8.0, -6.0, TOP + 1.0)
    wall(b, "Wall", 'x', -hy + 0.2, -hx, hx, TOP, TOP + 1.0, 0.4)
    wall(b, "Wall", 'x', hy - 0.2, -hx, hx, TOP, TOP + 1.0, 0.4)
    wall(b, "Wall", 'y', -hx + 0.2, -hy, hy, TOP, TOP + 1.0, 0.4)
    wall(b, "Wall", 'y', hx - 0.2, -hy, hy, TOP, TOP + 1.0, 0.4, gaps=[gap])
    for cy_, ax in ((-hy + 0.2, 'x'), (hy - 0.2, 'x')):
        wall(b, "Trim", ax, cy_, -hx - 0.1, hx + 0.1, TOP + 1.0, TOP + 1.14, 0.62)
    wall(b, "Trim", 'y', -hx + 0.2, -hy, hy, TOP + 1.0, TOP + 1.14, 0.62)
    wall(b, "Trim", 'y', hx - 0.2, -hy, hy, TOP + 1.0, TOP + 1.14, 0.62, gaps=[gap])
    b.box("Metal", (hx - 0.2, -7.0, TOP + 0.02), (1.4, 1.6, 0.06))        # bridge plate onto the roof
    # heliport
    hxp, hyp = -8.0, 0.5
    b.cyl("Heli", (hxp, hyp, pz + 0.05), 6.5, 0.1, seg=28)
    b.cyl("HeliLine", (hxp, hyp, pz + 0.07), 5.95, 0.1, seg=28)
    b.cyl("Heli", (hxp, hyp, pz + 0.09), 5.6, 0.1, seg=28)
    for s in (-1, 1):
        b.box("HeliLine", (hxp + s * 1.3, hyp, pz + 0.16), (0.6, 3.8, 0.04))
    b.box("HeliLine", (hxp, hyp, pz + 0.16), (2.6, 0.6, 0.04))
    for i in range(12):
        a = 2 * math.pi * i / 12
        b.box("Lamp", (hxp + 6.7 * math.cos(a), hyp + 6.7 * math.sin(a), pz + 0.12), (0.3, 0.3, 0.1))
    # water tank on legs
    tx, ty = 13.0, 4.5
    for dx in (-1.4, 1.4):
        for dy in (-1.4, 1.4):
            b.box("Metal", (tx + dx, ty + dy, pz + 1.0), (0.22, 0.22, 2.0))
    b.box("Metal", (tx, ty, pz + 2.05), (3.4, 3.4, 0.12))
    b.cyl("Tank", (tx, ty, pz + 3.65), 1.9, 3.1, seg=14)
    b.cyl("Tank", (tx, ty, pz + 5.6), 1.9, 0.8, seg=14, r2=0.3)
    for i in range(3):
        b.cyl("Metal", (tx, ty, pz + 2.6 + i * 0.9), 1.95, 0.08, seg=14)
    for k in range(9):
        b.box("Metal", (tx, ty - 1.95, pz + 0.3 + k * 0.4), (0.5, 0.05, 0.05))
    for s in (-1, 1):
        b.box("Metal", (tx + s * 0.25, ty - 1.95, pz + 2.0), (0.05, 0.05, 4.0))
    for (x, y) in ((8.0, 5.0), (9.2, 5.0)):
        b.cyl("Tank", (x, y, pz + 0.9), 0.5, 1.8, seg=10)
    # stair penthouse + AC chillers
    b.box("Trim", (14.0, -3.5, pz + 1.4), (3.4, 3.0, 2.8))
    b.box("Roof", (14.0, -3.5, pz + 2.9), (3.8, 3.4, 0.2))
    b.box("Metal", (12.27, -3.5, pz + 1.1), (0.1, 1.2, 2.2))
    b.box("Concrete", (11.9, -3.5, pz + 0.05), (0.9, 1.6, 0.1))
    for (x, y) in ((2.0, 5.5), (5.0, 5.5), (-1.0, 5.5), (3.0, -4.5)):
        ac_unit(b, x, y, pz, mat="Concrete", w=2.4, d=1.5, h=1.1)
    for x in (-3, 0, 3):
        b.cyl("Metal", (x + 8, -6.5, pz + 0.8), 0.15, 1.6, seg=8)
        b.cyl("Metal", (x + 8, -6.5, pz + 1.65), 0.28, 0.2, seg=8)
    b.cyl("Metal", (18.0, 6.5, pz + 3.0), 0.06, 6.0, seg=6)
    b.blob("Lamp", (18.0, 6.5, pz + 6.1), (0.3, 0.3, 0.3), seg=6, rings=3)
    b.cyl("Metal", (-18.0, 6.5, pz + 2.5), 0.06, 5.0, seg=6)
    # rooftop sign (letreiro)
    sy_ = -6.8
    for x in (-6.5, -2.2, 2.2, 6.5):
        b.box("Metal", (x, sy_, pz + 1.7), (0.3, 0.3, 3.4))
    b.box("Metal", (0, sy_ + 0.05, pz + 3.3), (14.6, 0.3, 0.3))
    b.box("Sign", (0, sy_ - 0.2, pz + 5.0), (14.0, 0.4, 3.0))
    for dz in (-1.6, 1.6):
        b.box("Gold", (0, sy_ - 0.42, pz + 5.0 + dz), (14.4, 0.12, 0.2))
    for dx in (-7.1, 7.1):
        b.box("Gold", (dx, sy_ - 0.42, pz + 5.0), (0.2, 0.12, 3.4))
    for i in range(20):
        b.box("Lamp", (-6.6 + i * 0.7, sy_ - 0.5, pz + 6.75), (0.16, 0.1, 0.16))
    # fire escape east side
    levels = [0.0, H0] + [H0 + FH * k for k in range(1, NF + 1)]
    fire_escape(b, 'x', hx, +1, -8.0, levels)
    # porte-cochere
    cy0 = -hy - 4.5
    b.box("Trim", (0, cy0, 4.5), (18.0, 9.0, 0.36))
    b.box("Accent", (0, -hy - 9.05, 4.5), (18.3, 0.4, 1.0))
    for sx in (-1, 1):
        b.box("Accent", (sx * 9.05, cy0, 4.5), (0.4, 9.2, 1.0))
        b.box("Gold", (sx * 9.0, cy0, 5.05), (0.5, 9.3, 0.1))
    b.box("Gold", (0, -hy - 9.0, 5.05), (18.6, 0.5, 0.1))
    b.box("Lamp", (0, cy0, 4.3), (15.0, 1.0, 0.04))
    for sx in (-1, 1):
        for y in (-hy - 8.2, -hy - 3.5):
            b.cyl("Trim", (sx * 8.0, y, 2.2), 0.4, 4.3, seg=10)
            b.cyl("Gold", (sx * 8.0, y, 0.35), 0.55, 0.3, seg=10)
            b.cyl("Gold", (sx * 8.0, y, 4.15), 0.55, 0.25, seg=10)
    b.box("Sign", (0, -hy - 9.28, 4.5), (6.0, 0.08, 0.6))
    b.box("Concrete", (0, -hy - 13.0, 0.25), (20.0, 0.35, 0.1))
    for x in (-11, 11):
        b.box("Trim", (x, -hy - 10.5, 0.45), (1.6, 6.0, 0.5))
        plant(b, x, -hy - 10.5, 1.0, z0=0.7)


def build_hotel_cfg():
    return (HOTEL_PAL, ("Wall", "Trim", "Concrete", "Accent", "Roof", "Tank"), ("Trim", "Concrete"))


# ------------------------------------------------------------------ SCHOOL
SCHOOL_PAL = {"Wall": "F3E7C9", "Trim": "FFFDF4", "Band": "C9473A", "Roof": "9AA0A6", "Glass": "8EC5E8", "Metal": "5C6670",
              "Concrete": "BDB8AE", "Floor": "D9B98A", "Wood": "8A5A3C", "Board": "2F5D46", "Desk": "D8B27A", "Locker": "B7C0CA",
              "Locker2": "6FA8DC", "Clock": "FFF8E8", "Sign": "1E3A6E", "Fence": "4B5A66", "Lamp": "FFF4C8", "Accent": "3E7CB1",
              "Leaf": "5E9A4E", "Pot": "C46A3C", "Tile": "E8E1D0", "Curtain": "9CC9A4",
              "Brick": "A84B36", "Cypress": "2F5E3A", "Bark": "6B4A3A", "Ceil": "F4F1E8"}


def bike(b, x, y, th, col="Accent"):
    c, s = math.cos(th), math.sin(th)
    for lx in (-0.55, 0.55):
        b.cyl("Metal", (x + lx * c, y + lx * s, 0.32), 0.32, 0.04, 'Y', 10, rz=th)
    lbox(b, "Metal", x, y, th, 0.0, 0, 0.58, 1.0, 0.04, 0.05)
    lbox(b, col, x, y, th, -0.05, 0, 0.45, 0.9, 0.05, 0.05)
    lbox(b, "Metal", x, y, th, -0.4, 0, 0.7, 0.04, 0.04, 0.4)
    lbox(b, "Wood", x, y, th, -0.42, 0, 0.92, 0.28, 0.12, 0.06)
    lbox(b, "Metal", x, y, th, 0.5, 0, 0.9, 0.04, 0.5, 0.04)
    lbox(b, "Metal", x, y, th, 0.55, 0, 0.62, 0.04, 0.04, 0.62)
    lbox(b, "Locker2", x, y, th, 0.68, 0, 0.78, 0.3, 0.34, 0.24)


def school_shell(b, hf, mx0, mx1, my0, my1, wx0, wx1, wy0, wy1):
    t = 0.3

    def ribbon(axis, c, a0, a1, f, skips=(), doors=()):
        """perimeter wall for floor f with a ribbon-window opening (glass is added by window_band)."""
        zb = f * hf
        w0 = zb + (1.1 if f == 0 else 1.0)
        w1 = w0 + 1.7
        segs, cur = [], a0
        for k0, k1 in sorted(skips):
            if k0 > cur:
                segs.append((cur, k0))
            cur = max(cur, k1)
        if cur < a1:
            segs.append((cur, a1))
        for s0, s1 in segs:
            dg = [(d0, d1, top) for (d0, d1, top) in doors if d0 >= s0 and d1 <= s1]
            wall(b, "Wall", axis, c, s0, s1, zb, w0, t, gaps=[(d0, d1, zb + top) for (d0, d1, top) in dg])
            # piers every 6 m keep the ribbon from looking like a slot
            wall(b, "Wall", axis, c, s0, s1, w1, zb + hf, t)
            for d0, d1, top in dg:
                pass
            k = s0
            while k < s1 - 0.01:
                if all(not (d0 - 0.3 < k < d1 + 0.3) for (d0, d1, _) in dg):
                    bx(b, "Wall", axis, c, k + 0.2 if k == s0 else k, (w0 + w1) / 2, 0.4, w1 - w0, t)
                k += 6.0
            bx(b, "Wall", axis, c, s1 - 0.2, (w0 + w1) / 2, 0.4, w1 - w0, t)
            for d0, d1, top in dg:
                if top > w0 - zb:
                    wall(b, "Wall", axis, c, s0, d0, w0, min(w1, zb + top), t) if False else None
    # ground floor perimeter
    ribbon('x', my0 + t / 2, mx0, mx1, 0, skips=[(-16.0, 6.0)])
    ribbon('y', mx0 + t / 2, my0, my1, 0, doors=[(-10.8, -8.8, 2.6)])
    ribbon('x', my1 - t / 2, mx0, wx0, 0, skips=[(-6.0, 6.0)])
    ribbon('y', wx0 + t / 2, my1, wy1, 0)
    ribbon('x', wy1 - t / 2, wx0, wx1, 0, doors=[(19.5, 22.5, 2.7)])
    ribbon('y', wx1 - t / 2, my0, wy1, 0)
    # 1st floor perimeter (main block only; the wing above ground stays solid)
    ribbon('x', my0 + t / 2, mx0, mx1, 1)
    ribbon('y', mx0 + t / 2, my0, my1, 1)
    ribbon('x', my1 - t / 2, mx0, wx0, 1)
    ribbon('y', wx1 - t / 2, my0, my1, 1)
    wall(b, "Wall", 'x', my1 + t / 2, wx0, wx1, hf, 2 * hf, t)
    # slab between floors (stair void x -16..-6.5, y -13.3..-11.2)
    sz0 = hf - 0.1
    for (x0, x1, y0, y1) in ((mx0, mx1, my0, -13.3), (mx0, mx1, -11.2, my1), (mx0, -16.0, -13.3, -11.2), (-6.5, mx1, -13.3, -11.2)):
        b.box("Concrete", ((x0 + x1) / 2, (y0 + y1) / 2, sz0), (x1 - x0, y1 - y0, 0.2))
        b.box("Ceil", ((x0 + x1) / 2, (y0 + y1) / 2, sz0 - 0.11), (x1 - x0 - 0.02, y1 - y0 - 0.02, 0.02))
        b.box("Floor", ((x0 + x1) / 2, (y0 + y1) / 2, sz0 + 0.11), (x1 - x0 - 0.02, y1 - y0 - 0.02, 0.02))
    b.box("Ceil", (0, -15.0, 2 * hf - 0.01), (59.4, 14.4, 0.02))
    # ---- ground floor partitions
    wall(b, "Wall", 'y', -16.1, my0, -13.5, 0.2, hf - 0.1, 0.25)                                  # 1-A | 1-B
    wall(b, "Wall", 'x', -13.5, mx0, -6.0, 0.2, hf - 0.1, 0.25, gaps=[(-20.0, -18.0, 2.6)])      # rooms | corridor
    b.box("Floor", (-23.0, -18.0, 0.27), (13.6, 8.7, 0.1))                                        # 1-B floor
    b.box("Floor", (-18.0, -10.5, 0.25), (23.6, 5.6, 0.06))                                       # west corridor floor
    # stairs: base at x=-16 climbing east to x=-6.6 (z 3.6), y -13.3..-11.2, solid underneath
    n = 20
    run = 9.4 / n
    for i in range(n):
        top = 0.2 + (i + 1) * (hf - 0.1) / n
        x = -16.0 + (i + 0.5) * run
        b.box("Concrete", (x, -12.25, (0.2 + top) / 2), (run, 2.1, top - 0.2))
        b.box("Floor", (x, -12.25, top + 0.01), (run - 0.02, 2.0, 0.02))
    # stair railing on the open side (y -11.2) and around the void upstairs
    for z0r in (0.2, ):
        pass
    for i in range(n + 1):
        x = -16.0 + i * run
        top = 0.2 + i * (hf - 0.1) / n
        if i % 2 == 0:
            b.box("Metal", (x, -11.25, top + 0.45), (0.05, 0.05, 0.9))
    b.box("Metal", (-16.0 + 4.7, -11.25, 0.2 + (hf - 0.1) / 2 + 0.9), (math.hypot(9.4, hf - 0.1), 0.06, 0.06), ry=-math.atan2(hf - 0.1, 9.4))
    for (x0, x1, yy) in ((-16.0, -6.5, -11.1), ):
        b.box("Metal", ((x0 + x1) / 2, yy - 0.05, hf + 1.0), (x1 - x0, 0.05, 0.05))
        for k in range(8):
            b.box("Metal", (x0 + k * (x1 - x0) / 7, yy - 0.05, hf + 0.5), (0.05, 0.05, 1.0))
    b.box("Metal", (-16.05, -12.25, hf + 1.0), (0.05, 2.1, 0.05))
    # canteen (x 6..30, y -22.5..-7.5) opens into the wing corridor (x 18..24)
    b.box("Tile", (18.0, -15.0, 0.25), (23.6, 14.6, 0.06))
    wall(b, "Wall", 'x', my1, 24.0, wx1, 0.2, hf - 0.1, 0.25)
    b.box("Wood", (27.0, -12.0, 0.55), (0.8, 7.0, 1.1))                                            # serving counter
    b.box("Trim", (27.0, -12.0, 1.12), (1.0, 7.2, 0.06))
    b.box("Metal", (29.4, -12.0, 1.4), (0.8, 7.0, 2.4))                                            # kitchen back
    # wing ground: corridor x 18..24 to the gym door, washrooms + PE store east of x=24
    b.box("Tile", (21.0, 7.5, 0.25), (5.6, 29.6, 0.06))
    wall(b, "Wall", 'y', 24.0, my1, wy1, 0.2, hf - 0.1, 0.25, gaps=[(-1.0, 0.6, 2.4), (8.0, 9.6, 2.4), (17.0, 18.6, 2.4)])
    wall(b, "Wall", 'x', 5.0, 24.0, wx1, 0.2, hf - 0.1, 0.25)
    wall(b, "Wall", 'x', 13.0, 24.0, wx1, 0.2, hf - 0.1, 0.25)
    b.box("Tile", (27.0, 1.0, 0.25), (5.6, 7.6, 0.06))
    b.box("Tile", (27.0, 9.0, 0.25), (5.6, 7.6, 0.06))
    for (y0, y1) in ((-6.8, 4.6), (5.4, 12.6)):
        for k in range(3):
            yy = y0 + 1.6 + k * 2.6
            b.box("Wall", (28.6, yy, 1.1), (2.4, 0.08, 1.9))                                       # stall partitions
            b.box("Trim", (29.3, yy + 1.2, 0.45), (0.7, 0.45, 0.4))                                # toilets
        b.box("Trim", (24.7, (y0 + y1) / 2, 0.85), (0.6, 3.0, 0.12))                               # sinks
        b.box("Glass", (24.2, (y0 + y1) / 2, 1.7), (0.04, 2.8, 0.9))                               # mirror
    # ---- 1st floor partitions: corridor y -13.5..-7.5, rooms south
    z1 = hf + 0.1
    wall(b, "Wall", 'x', -13.5, mx0, mx1, z1, 2 * hf, 0.25,
         gaps=[(-21.0, -19.4, z1 + 2.5), (-9.0, -7.4, z1 + 2.5), (-1.0, 1.0, z1 + 2.5), (9.0, 10.6, z1 + 2.5), (21.0, 22.6, z1 + 2.5)])
    for xx in (-18.0, -6.0, 6.0, 18.0):
        wall(b, "Wall", 'y', xx, my0, -13.5, z1, 2 * hf, 0.25)
    for xx in (-24.0, -12.0, 0.0, 12.0, 24.0):
        for yy in (-18.0, -10.5):
            b.box("Lamp", (xx, yy, 2 * hf - 0.05), (3.0, 0.4, 0.05))
    for xx in (-23.0, -11.0, 18.0, 27.0):
        b.box("Lamp", (xx, -18.0, hf - 0.25), (3.0, 0.4, 0.05))
        b.box("Lamp", (xx, -10.5, hf - 0.25), (3.0, 0.4, 0.05))
    for yy in (-4.0, 4.0, 12.0, 20.0):
        b.box("Lamp", (21.0, yy, hf - 0.05), (0.4, 2.4, 0.05))



def school(b):
    hf = 3.6
    TOP = hf * 4
    mx0, mx1, my0, my1 = -30.0, 30.0, -22.5, -7.5
    wx0, wx1, wy0, wy1 = 18.0, 30.0, -7.5, 22.5
    t = 0.3
    # ground slab and plinth
    b.box("Concrete", (0, -22.5 / 2 + 4, 0.1), (68, 62, 0.2))
    b.box("Tile", (0, -15.0, 0.22), (12.0, 15.0, 0.04))
    # ---- ground + 1st floor are hollow (v2): perimeter walls with ribbon-window openings, partitions, slab, stairs
    school_shell(b, hf, mx0, mx1, my0, my1, wx0, wx1, wy0, wy1)
    # hall walls (x in -6..6, y -22.5..-7.5)
    wall(b, "Wall", 'x', -7.65, -1.1, 1.1, 0.2, 3.6, 0.3, gaps=[(-1.1, 1.1, 2.6)]) if False else None
    # back door (rear exit, 2 m x 2.6 m)
    wall(b, "Wall", 'x', -7.65, -6.0, 6.0, 0.2, 3.6, 0.3, gaps=[(-1.0, 1.0, 2.6)])
    # front wall of hall: door gap 3.2 m + sidelight glass
    wall(b, "Wall", 'x', -22.35, -6.0, 6.0, 0.2, 0.9, 0.3, gaps=[(-1.6, 1.6, 0.9)])
    wall(b, "Wall", 'x', -22.35, -6.0, 6.0, 2.8, 3.6, 0.3)
    for (a0, a1) in ((-6.0, -1.6), (1.6, 6.0)):
        bx(b, "Glass", 'x', -22.35, (a0 + a1) / 2, 1.85, a1 - a0 - 0.3, 1.9, 0.06)
        n = 3
        for i in range(n + 1):
            bx(b, "Metal", 'x', -22.45, a0 + 0.15 + i * (a1 - a0 - 0.3) / n, 1.85, 0.07, 1.9, 0.1)
    bx(b, "Metal", 'x', -22.45, 0, 2.8, 3.4, 0.1, 0.1)
    for s in (-1, 1):
        bx(b, "Trim", 'x', -22.45, s * 1.7, 1.5, 0.2, 2.6, 0.4)
    # hall west wall with classroom door (2 m x 2.6 m)
    wall(b, "Wall", 'y', -6.15, -22.5, -7.5, 0.2, 3.6, 0.3, gaps=[(-16.0, -14.0, 2.6), (-10.5, -8.5, 2.6)])
    wall(b, "Wall", 'y', 6.15, -22.5, -7.5, 0.2, 3.6, 0.3, gaps=[(-12.0, -9.5, 2.6)])
    # hall floor: raised wood zone beyond the genkan step
    b.box("Floor", (0, -12.25, 0.34), (11.6, 9.5, 0.2))
    b.box("Concrete", (0, -17.1, 0.3), (11.6, 0.2, 0.12))
    # getabako shoe lockers: west + east wall banks and two islands
    def lockers(x, y, L, axis, face, rows=4):
        cols = max(2, int(L / 0.42))
        cw = L / cols
        if axis == 'x':
            b.box("Locker", (x, y, 0.2 + 0.9 + 0.17), (L, 0.55, 1.8))
        else:
            b.box("Locker", (x, y, 0.2 + 0.9 + 0.17), (0.55, L, 1.8))
        for r in range(rows):
            for c in range(cols):
                zz = 0.55 + r * 0.42
                off = (c + 0.5) * cw - L / 2
                if axis == 'x':
                    b.box("Locker2" if (r + c) % 3 == 0 else "Trim", (x + off, y + face * 0.29, zz), (cw - 0.04, 0.03, 0.34))
                else:
                    b.box("Locker2" if (r + c) % 3 == 0 else "Trim", (x + face * 0.29, y + off, zz), (0.03, cw - 0.04, 0.34))
    lockers(-5.7, -19.7, 5.0, 'y', 1)
    lockers(5.7, -19.7, 5.0, 'y', -1)
    lockers(-3.0, -13.0, 3.6, 'x', 1)
    lockers(-3.0, -13.0, 3.6, 'x', -1)
    lockers(3.0, -13.0, 3.6, 'x', 1)
    lockers(3.0, -13.0, 3.6, 'x', -1)
    b.box("Wood", (0, -9.0, 0.7), (5.0, 0.5, 0.06))
    for dx in (-2.2, 2.2):
        b.box("Wood", (dx, -9.0, 0.45), (0.1, 0.4, 0.5))
    b.box("Wood", (-5.9, -10.0, 1.4), (0.08, 1.5, 0.9))                      # notice board
    b.box("Board", (-5.85, -10.0, 1.4), (0.06, 1.3, 0.7))
    # ceiling lights hall
    for y in (-20.0, -15.0, -10.0):
        for x in (-3.5, 3.5):
            b.box("Lamp", (x, y, 3.33), (1.8, 0.35, 0.05))
    # ---- classroom (x -16..-6, y -22.5..-13.5)
    b.box("Floor", (-11.0, -18.0, 0.27), (9.7, 8.7, 0.1))
    wall(b, "Wall", 'x', -22.35, -16.0, -6.0, 0.2, 0.9, 0.3)
    wall(b, "Wall", 'x', -22.35, -16.0, -6.0, 2.9, 3.6, 0.3)
    for i in range(5):
        a0 = -16.0 + i * 2.0
        bx(b, "Glass", 'x', -22.35, a0 + 1.0, 1.9, 1.7, 2.0, 0.06)
        bx(b, "Metal", 'x', -22.45, a0 + 1.0, 1.9, 0.05, 2.0, 0.1)
        bx(b, "Metal", 'x', -22.45, a0 + 0.0, 1.9, 0.09, 2.0, 0.12)
        bx(b, "Curtain", 'x', -22.2, a0 + 0.35, 1.9, 0.4, 1.9, 0.05)
    bx(b, "Metal", 'x', -22.45, -6.1, 1.9, 0.09, 2.0, 0.12)
    # blackboard on west wall (x=-15.85), lined with frame + chalk tray
    b.box("Board", (-15.8, -18.0, 1.65), (0.06, 4.6, 1.25))
    b.box("Trim", (-15.78, -18.0, 2.3), (0.08, 4.8, 0.08))
    b.box("Trim", (-15.78, -18.0, 1.0), (0.1, 4.8, 0.08))
    for s in (-1, 1):
        b.box("Trim", (-15.78, -18.0 + s * 2.35, 1.65), (0.08, 0.08, 1.3))
    b.box("Clock", (-15.8, -14.3, 2.9), (0.06, 0.45, 0.45))
    b.box("Wood", (-15.8, -21.4, 1.5), (0.06, 1.0, 1.3))
    for i in range(3):
        b.box("Accent", (-15.75, -21.4, 1.1 + i * 0.4), (0.05, 0.8, 0.3))
    # teacher desk + chair
    b.box("Wood", (-14.3, -18.0, 0.75), (0.9, 1.8, 0.06))
    b.box("Wood", (-14.3, -18.8, 0.4), (0.8, 0.05, 0.7))
    b.box("Wood", (-14.3, -17.2, 0.4), (0.8, 0.05, 0.7))
    b.box("Wood", (-14.1, -18.0, 0.42), (0.04, 1.6, 0.7))
    lbox(b, "Wood", -13.4, -18.0, 0, 0, 0, 0.5, 0.4, 0.4, 0.05)
    lbox(b, "Wood", -13.55, -18.0, 0, 0, 0, 0.78, 0.06, 0.4, 0.5)
    # student desks: 4 columns (x) x 6 rows (y), facing the board (west)
    for ix in range(4):
        for iy in range(6):
            dx = -12.0 + ix * 1.5
            dy = -21.6 + iy * 1.4
            b.box("Desk", (dx, dy, 0.73), (0.5, 0.65, 0.04))
            for sx in (-0.2, 0.2):
                for sy in (-0.27, 0.27):
                    b.box("Metal", (dx + sx, dy + sy, 0.37), (0.03, 0.03, 0.72))
            b.box("Wood", (dx + 0.62, dy, 0.43), (0.38, 0.38, 0.04))
            b.box("Wood", (dx + 0.8, dy, 0.68), (0.04, 0.38, 0.4))
            for sy in (-0.15, 0.15):
                b.box("Metal", (dx + 0.62, dy + sy, 0.21), (0.03, 0.03, 0.42))
    for y in (-21.2, -14.0):
        plant(b, -6.6, y, 0.6, z0=0.32)
    for x in (-12.0, -8.0):
        b.box("Lamp", (x, -18.0, 3.33), (0.4, 6.5, 0.05))
    # ---- upper floors: solid blocks
    b.rprism("Wall", (0, -15.0, (2 * hf + TOP) / 2), 60.0, 15.0, TOP - 2 * hf, r=0.35, seg=2)
    b.rprism("Wall", (24.0, 7.5, (hf + TOP) / 2), 12.0, 30.0, TOP - hf, r=0.35, seg=2)
    wall(b, "Concrete", 'x', my0 - 0.1, mx0 - 0.2, -6.0, 0.2, 0.8, 0.25)
    wall(b, "Concrete", 'x', my0 - 0.1, 6.0, mx1 + 0.2, 0.2, 0.8, 0.25)
    wall(b, "Concrete", 'x', my1 + 0.1, mx0 - 0.2, wx0, 0.2, 0.8, 0.25)
    wall(b, "Concrete", 'y', mx0 - 0.1, my0, my1, 0.2, 0.8, 0.25)
    wall(b, "Concrete", 'y', wx1 + 0.1, my0, wy1 + 0.2, 0.2, 0.8, 0.25)
    wall(b, "Concrete", 'y', wx0 - 0.1, my1, wy1, 0.2, 0.8, 0.25)
    wall(b, "Concrete", 'x', wy1 + 0.1, wx0, wx1 + 0.2, 0.2, 0.8, 0.25)
    for z in (hf, hf * 2, hf * 3):
        for (axis, c, a0, a1) in (('x', my0 - 0.12, -30.2, 30.2), ('x', my1 + 0.12, -30.2, 18.0), ('y', mx0 - 0.12, my0, my1),
                                  ('y', wx1 + 0.12, my0, wy1 + 0.2), ('y', wx0 - 0.12, my1, wy1), ('x', wy1 + 0.12, wx0, wx1)):
            bx(b, "Band", axis, c, (a0 + a1) / 2, z, a1 - a0, 0.22, 0.26)
    b.rprism("Trim", (0, -15.0, TOP - 0.15), 61.0, 16.0, 0.4, r=0.4, seg=2)
    b.rprism("Trim", (24.0, 7.5, TOP - 0.15), 13.0, 31.0, 0.4, r=0.4, seg=2)
    # window bands (floors 0..3)
    ent_gap = [(-6.0, 6.0)]
    for f in range(4):
        z0 = f * hf + 1.0
        if f == 0:
            window_band(b, 'x', my0, -1, mx0 + 0.5, -16.0, z0 + 0.1, 1.6, mull=1.6)
            window_band(b, 'x', my0, -1, -6.0, 6.0, 99, 0.1) if False else None
            window_band(b, 'x', my0, -1, 6.0, mx1 - 0.5, z0 + 0.1, 1.6, mull=1.6)
        else:
            window_band(b, 'x', my0, -1, mx0 + 0.5, mx1 - 0.5, z0, 1.7, mull=1.5)
        window_band(b, 'x', my1, +1, mx0 + 0.5, wx0 - 0.1, z0, 1.7, mull=1.5)
        window_band(b, 'y', mx0, -1, my0 + 0.5, my1 - 0.5, z0, 1.7, mull=1.5)
        window_band(b, 'y', wx1, +1, my0 + 0.5, wy1 - 0.5, z0, 1.7, mull=1.5)
        window_band(b, 'y', wx0, -1, wy0 + 0.3, wy1 - 0.5, z0, 1.7, mull=1.5)
        window_band(b, 'x', wy1, +1, wx0 + 0.5, wx1 - 0.5, z0, 1.7, mull=1.5)
    # pilasters between window groups
    for xx in range(-24, 25, 12):
        if xx != 0:
            b.box("Trim", (xx, my0 - 0.1, TOP / 2 + 0.3), (0.7, 0.3, TOP - 1.0))
        b.box("Trim", (xx, my1 + 0.1, TOP / 2 + 0.3), (0.7, 0.3, TOP - 1.0))
    # ---- entrance: marquise, sign, clock, steps
    ey = my0
    b.box("Trim", (0, ey - 2.2, 3.55), (10.0, 4.6, 0.22))
    b.box("Accent", (0, ey - 4.52, 3.55), (10.2, 0.2, 0.55))
    for s in (-1, 1):
        b.box("Accent", (s * 5.1, ey - 2.2, 3.55), (0.2, 4.6, 0.55))
        for y in (ey - 4.2,):
            b.cyl("Trim", (s * 4.3, y, 1.8), 0.17, 3.5, seg=8)
        b.box("Concrete", (s * 4.3, ey - 4.2, 0.28), (0.6, 0.6, 0.16))
    b.box("Concrete", (0, ey - 2.5, 0.25), (9.0, 5.0, 0.1))
    b.box("Concrete", (0, ey - 5.1, 0.17), (9.0, 0.6, 0.1))
    b.box("Sign", (0, ey - 0.1, 5.25), (9.0, 0.16, 1.2))
    for dz in (-0.7, 0.7):
        b.box("Trim", (0, ey - 0.1, 5.25 + dz), (9.3, 0.2, 0.12))
    # clock on the front
    cz = 12.2
    b.box("Trim", (0, ey - 0.35, cz), (3.2, 0.4, 3.2))
    b.cyl("Trim", (0, ey - 0.65, cz), 1.35, 0.2, 'Y', 20)
    b.cyl("Clock", (0, ey - 0.77, cz), 1.2, 0.06, 'Y', 20)
    for i in range(12):
        a = 2 * math.pi * i / 12
        b.box("Metal", (1.0 * math.sin(a), ey - 0.82, cz + 1.0 * math.cos(a)), (0.08, 0.03, 0.18 if i % 3 == 0 else 0.1), ry=-a)
    b.box("Metal", (0.0, ey - 0.83, cz + 0.4), (0.1, 0.03, 0.85))
    b.box("Metal", (0.28, ey - 0.84, cz + 0.05), (0.7, 0.03, 0.1), ry=math.radians(-25))
    # ---- roof
    pz = TOP
    b.box("Roof", (0, -15.0, pz + 0.04), (59.4, 14.4, 0.08))
    b.box("Roof", (24.0, 7.5, pz + 0.04), (11.4, 29.4, 0.08))
    lip = [(-30.0, -22.5), (30.0, -22.5), (30.0, 22.5), (18.0, 22.5), (18.0, -7.5), (-30.0, -7.5), (-30.0, -22.5)]
    gapA = (-22.5, -18.5)
    for p, q in zip(lip, lip[1:]):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        bar(b, "Concrete", (p[0] + (q[0] - p[0]) * 0.0, p[1] + (q[1] - p[1]) * 0.0), q, pz + 0.3, 0.5, 0.6) if not (p[0] == -30.0 and q[0] == -30.0) else None
    # west edge lip with a gap for the escape
    b.box("Concrete", (-29.75, -13.95, pz + 0.3), (0.5, 12.9, 0.6))
    # tall grid fence (2.4 m) around the roofs, gap at the escape landing
    fpts = [[(-29.7, -7.8), (17.7, -7.8), (17.7, 22.2), (29.7, 22.2), (29.7, -22.2), (-29.7, -22.2)],
            [(-29.7, -20.0), (-29.7, -7.8)]]
    for pts in fpts:
        fence(b, pts, pz + 0.6, 2.4, post="Fence", mesh="Fence", be=0.5, pstep=3.0)
    # roof props
    b.box("Trim", (-20.0, -14.0, pz + 1.4), (3.4, 3.0, 2.8))
    b.box("Roof", (-20.0, -14.0, pz + 2.9), (3.8, 3.4, 0.2))
    b.box("Metal", (-20.0, -15.55, pz + 1.1), (1.2, 0.1, 2.2))
    for x in (-8, -4, 12):
        ac_unit(b, x, -10.0, pz, w=2.0, d=1.2, h=1.0)
    b.cyl("Concrete", (22.0, 15.0, pz + 2.0), 1.6, 3.0, seg=12)
    b.cyl("Concrete", (22.0, 15.0, pz + 3.8), 1.6, 0.6, seg=12, r2=0.3)
    for dx in (-1.1, 1.1):
        for dy in (-1.1, 1.1):
            b.box("Metal", (22.0 + dx, 15.0 + dy, pz + 0.6), (0.16, 0.16, 1.2))
    b.cyl("Metal", (14.0, -12.0, pz + 3.0), 0.05, 6.0, seg=6)
    # ---- fire escape (west end)
    levels = [0.0] + [hf * k for k in range(1, 5)]
    fire_escape(b, 'y' if False else 'x', mx0, -1, -20.5, levels, rmax=0.2)
    b.box("Metal", (-29.8, -21.25, pz + 0.02), (1.4, 1.8, 0.06))
    # ---- bicycle shed
    b.box("Concrete", (-14.0, -29.0, 0.12), (12.0, 4.0, 0.12))
    for x in (-19.5, -8.5):
        for y in (-30.7, -27.3):
            b.box("Metal", (x, y, 1.3), (0.12, 0.12, 2.5))
    b.box("Accent", (-14.0, -29.0, 2.65), (12.8, 4.6, 0.1), rx=math.radians(-4))
    b.box("Metal", (-14.0, -30.9, 0.7), (11.0, 0.05, 0.05))
    cols = ("Accent", "Band", "Locker2", "Leaf", "Wood")
    for i in range(8):
        bike(b, -18.5 + i * 1.3, -28.8, math.pi / 2, cols[i % 5])
    # plants and gate pillars
    for x in (-8, 8):
        plant(b, x, ey - 6.5, 1.2)
    for s in (-1, 1):
        b.rprism("Brick", (s * 7.5, -33.0, 1.3), 1.1, 1.1, 2.6, r=0.06)
        b.box("Concrete", (s * 7.5, -33.0, 2.68), (1.3, 1.3, 0.16))
        b.box("Brick", (s * 17.5, -33.0, 0.8), (19.0, 0.5, 1.6))
        b.box("Concrete", (s * 17.5, -33.0, 1.66), (19.2, 0.62, 0.12))
        b.box("Fence", (s * 17.5, -33.0, 2.3), (19.0, 0.06, 1.2))
        for k in range(10):
            b.box("Fence", (s * (8.3 + k * 2.0), -33.0, 2.1), (0.08, 0.08, 1.4))
        for k in range(4):
            cxp = s * (10.5 + k * 4.5)
            b.cyl("Bark", (cxp, -34.6, 0.6), 0.14, 1.2, seg=6)
            b.cyl("Cypress", (cxp, -34.6, 2.9), 0.85, 3.8, seg=8, r2=0.08)
            b.cyl("Cypress", (cxp, -34.6, 1.6), 0.95, 1.2, seg=8, r2=0.85)
    b.box("Sign", (-7.5, -33.57, 1.5), (0.7, 0.04, 0.9))


# ------------------------------------------------------------------ GYM
GYM_PAL = {"Wall": "EDE6D3", "Trim": "FFFDF4", "Roof": "7FA6C9", "RoofRib": "6A91B5", "Accent": "3E7CB1", "Glass": "A9D8E8",
           "Metal": "5C6670", "Concrete": "BDB8AE", "Floor": "D9A55F", "Line": "FFFFFF", "Paint": "C94C4C", "Stage": "8A5A3C",
           "Curtain": "A33D3D", "Board": "F2F2F2", "Rim": "E86A2A", "Lamp": "FFF4C8", "Sign": "1E3A6E", "Bench": "B07A4A",
           "Ceil": "F4F1E8", "Pot": "C46A3C", "Leaf": "5E9A4E"}


def gym(b):
    hx, hy = 15.0, 10.0
    ze, za = 8.0, 12.0
    R = ((hy * hy) + (za - ze) ** 2) / (2.0 * (za - ze))
    zc = za - R
    pm = math.asin(hy / R)
    t = 0.3
    b.box("Concrete", (0, -4.0, 0.1), (38.0, 30.0, 0.2))
    b.box("Floor", (0, 0, 0.23), (2 * hx - 0.6, 2 * hy - 0.6, 0.06))
    # ---- walls
    wy = hy - t / 2
    wxg = hx - t / 2
    wall(b, "Wall", 'x', -wy, -hx, hx, 0.2, 5.2, t, gaps=[(-1.6, 1.6, 3.0)])
    wall(b, "Wall", 'x', wy, -hx, hx, 0.2, 5.2, t, gaps=[(-11.0, -9.0, 2.6)])
    for yy, o in ((-wy, -1), (wy, 1)):
        bx(b, "Trim", 'x', yy, 0, 7.7, 2 * hx, 0.6, t + 0.1)
        for (a0, a1) in ((-hx + 0.15, -4.5), (4.5, hx - 0.15)) if o < 0 else ((-hx + 0.15, hx - 0.15),):
            L = a1 - a0
            bx(b, "Glass", 'x', yy, (a0 + a1) / 2, 6.3, L, 2.0, 0.06)
            n = max(1, int(round(L / 2.5)))
            for i in range(n + 1):
                bx(b, "Metal", 'x', yy + o * 0.04, a0 + i * L / n, 6.3, 0.08, 2.1, 0.12)
            bx(b, "Metal", 'x', yy + o * 0.04, (a0 + a1) / 2, 6.3, L, 0.06, 0.12)
        if o < 0:
            bx(b, "Wall", 'x', yy, 0, 6.3, 9.0, 2.0, t)
    b.box("Sign", (0, -hy - 0.04, 6.3), (7.4, 0.12, 1.3))
    for dz in (-0.75, 0.75):
        b.box("Trim", (0, -hy - 0.06, 6.3 + dz), (7.7, 0.14, 0.1))
    # end gables: wall to eave + arched infill
    for sx in (-1, 1):
        b.box("Wall", (sx * wxg, 0, 4.1), (t, 2 * hy, 7.8))
        pts = []
        N = 12
        for i in range(N + 1):
            ph = -pm + 2 * pm * i / N
            pts.append((R * math.sin(ph), zc + R * math.cos(ph)))
        vs = [(sx * wxg - t / 2, y, z) for y, z in pts] + [(sx * wxg + t / 2, y, z) for y, z in pts]
        n = len(pts)
        faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, j, n + j, n + i))
        b.poly("Wall", vs, faces)
        b.box("Accent", (sx * (hx + 0.05), 0, 0.55), (0.14, 2 * hy + 0.3, 0.7))
    for yy in (-hy, hy):
        wall(b, "Accent", 'x', yy + (-0.05 if yy < 0 else 0.05), -hx, hx, 0.2, 0.9, 0.14,
             gaps=[(-1.6, 1.6, 0.9)] if yy < 0 else [(-11.0, -9.0, 0.9)])
    # ---- barrel roof
    segs = 12
    Lx = 2 * hx + 0.9
    for i in range(segs):
        p0 = -pm + 2 * pm * i / segs
        p1 = -pm + 2 * pm * (i + 1) / segs
        pmid = (p0 + p1) / 2
        ch = 2 * R * math.sin((p1 - p0) / 2) + 0.06
        rr = R + 0.12
        b.box("Roof", (0, rr * math.sin(pmid), zc + rr * math.cos(pmid)), (Lx, ch, 0.24), rx=-pmid)
        ri = R - 0.15
        b.box("Ceil", (0, ri * math.sin(pmid), zc + ri * math.cos(pmid)), (2 * hx, ch, 0.08), rx=-pmid)
        rb = R + 0.26
        for k in range(21):
            x = -hx - 0.3 + 0.2 + k * (Lx - 0.4) / 20
            b.box("RoofRib", (x, rb * math.sin(pmid), zc + rb * math.cos(pmid)), (0.1, ch, 0.08), rx=-pmid)
    for xx in range(-12, 13, 3):
        for i in range(segs):
            p0 = -pm + 2 * pm * i / segs
            p1 = -pm + 2 * pm * (i + 1) / segs
            pmid = (p0 + p1) / 2
            ch = 2 * R * math.sin((p1 - p0) / 2) + 0.06
            ri = R - 0.4
            b.box("Metal", (xx, ri * math.sin(pmid), zc + ri * math.cos(pmid)), (0.22, ch, 0.34), rx=-pmid)
    for k in range(8):
        x = -10.5 + k * 3.0
        for y in (-3.0, 3.0):
            zz = zc + math.sqrt((R - 0.5) ** 2 - y * y)
            b.box("Metal", (x, y, zz - 0.45), (0.04, 0.04, 0.9))
            b.box("Lamp", (x, y, zz - 1.0), (0.9, 0.35, 0.12))
    # ridge vents + gutters + downpipes
    for x in (-8, 0, 8):
        b.cyl("Metal", (x, 0, za + 0.55), 0.45, 0.5, seg=10)
        b.cyl("Roof", (x, 0, za + 0.95), 0.7, 0.3, seg=10, r2=0.1)
    for y in (-hy - 0.15, hy + 0.15):
        b.cyl("Metal", (0, y, ze - 0.1), 0.1, 2 * hx + 0.8, 'X', 8)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.cyl("Metal", (sx * (hx + 0.1), sy * (hy + 0.15), 4.1), 0.065, 7.8, seg=8)
    # ---- court markings
    zl = 0.262

    def ln(x, y, sx, sy, g="Line"):
        b.box(g, (x, y, zl + (0.006 if g == "Line" else 0.0)), (sx, sy, 0.012))
    cx, cy = 14.0, 7.5
    for s in (-1, 1):
        ln(0, s * cy, 2 * cx, 0.08)
        ln(s * cx, 0, 0.08, 2 * cy)
    ln(0, 0, 0.08, 2 * cy)
    for i in range(20):
        a = 2 * math.pi * (i + 0.5) / 20
        b.box("Line", (1.8 * math.cos(a), 1.8 * math.sin(a), zl + 0.006), (0.65, 0.08, 0.012), rz=a + math.pi / 2)
    for s in (-1, 1):
        b.box("Paint", (s * 11.1, 0, zl), (5.8, 4.9, 0.012))
        ln(s * 8.2, 0, 0.08, 4.9)
        for sy in (-1, 1):
            ln(s * 11.1, sy * 2.45, 5.8, 0.08)
        for i in range(14):
            a = math.pi * (i + 0.5) / 14
            px, py = s * 8.2 - s * 1.8 * math.sin(a), 1.8 * math.cos(a)
            b.box("Line", (px, py, zl + 0.006), (0.55, 0.08, 0.012), rz=math.atan2(-math.sin(a), -s * math.cos(a)))
        # hoop
        xb = s * 14.45
        b.box("Metal", (s * 14.55, 0, 3.6), (0.1, 0.1, 0.1))
        b.box("Board", (xb, 0, 3.45), (0.06, 1.8, 1.05))
        for dz in (-0.52, 0.52):
            b.box("Metal", (xb - s * 0.02, 0, 3.45 + dz), (0.08, 1.85, 0.05))
        for dy in (-0.92, 0.92):
            b.box("Metal", (xb - s * 0.02, dy, 3.45), (0.08, 0.05, 1.1))
        b.box("Line", (xb - s * 0.04, 0, 3.4), (0.02, 0.6, 0.45))
        for dy in (-0.7, 0.7):
            beam(b, "Metal", (s * 14.7, dy, 4.6), (xb, dy, 3.9), 0.07)
        rx_ = xb - s * 0.55 - s * 0.23
        for i in range(10):
            a = 2 * math.pi * i / 10
            b.box("Rim", (rx_ + 0.23 * math.cos(a), 0.23 * math.sin(a), 3.05), (0.12, 0.12, 0.05), rz=a)
        b.cyl("Line", (rx_, 0, 2.85), 0.22, 0.4, seg=8, r2=0.13)
        b.box("Accent", (s * 14.6, 0, 1.2), (0.12, 3.6, 2.0))
    # ---- stage (north side)
    b.box("Stage", (0, 8.0, 0.75), (14.0, 3.6, 1.1))
    b.box("Trim", (0, 6.15, 1.0), (14.2, 0.1, 0.15))
    for s in (-1, 1):
        for i in range(3):
            hgt = 1.1 - (i + 1) * 0.27
            b.box("Stage", (s * (7.0 + 0.4 + (i) * 0.8 + 0.4), 8.0, 0.2 + hgt / 2), (0.8, 2.4, hgt))
    b.box("Curtain", (0, 9.6, 3.2), (13.6, 0.12, 4.4))
    for s in (-1, 1):
        for i in range(5):
            b.box("Curtain", (s * (6.0 - i * 0.28), 8.8, 3.3), (0.22, 0.5 + (i % 2) * 0.15, 4.6))
    b.box("Trim", (0, 6.3, 5.4), (15.0, 0.35, 0.7))
    b.box("Sign", (0, 6.1, 5.4), (5.0, 0.06, 0.45))
    for s in (-1, 1):
        b.box("Trim", (s * 7.4, 6.3, 3.1), (0.5, 0.35, 4.6))
    # bleachers (front wall) and benches
    for s in (-1, 1):
        steps_solid(b, "Bench", s * 8.5, -6.9, 0.2, (0, -1), 3, 0.45, 0.85, 9.0, zb=0.2)
        b.box("Metal", (s * 8.5, -6.85, 1.1), (9.0, 0.05, 0.05))
        b.box("Metal", (s * 13.0 - s * 0.1, -8.2, 0.9), (0.05, 2.6, 0.05))
    # ---- front porch
    b.box("Accent", (0, -hy - 1.6, 3.5), (7.0, 3.2, 0.2))
    b.box("Trim", (0, -hy - 3.25, 3.5), (7.2, 0.15, 0.5))
    for s in (-1, 1):
        b.cyl("Trim", (s * 3.2, -hy - 3.0, 1.75), 0.15, 3.5, seg=8)
    b.box("Concrete", (0, -hy - 1.8, 0.24), (8.0, 3.6, 0.08))
    b.box("Concrete", (0, -hy - 3.9, 0.14), (8.0, 0.6, 0.08))
    for x in (-10.0, 10.0):
        ac_unit(b, x, hy + 1.0, 0.2, w=1.4, d=0.7, h=0.9)
    for x in (-6, 6):
        plant(b, x, -hy - 3.0, 1.0)


# ------------------------------------------------------------------ POOL
POOL_PAL = {"Deck": "D8D4C8", "Tank": "7FD1E8", "Lane": "2E6FB5", "Coping": "F4F4F0", "Block": "E8E8E8", "Fence": "4F7D5A",
            "Wall": "EDE6D3", "Roof": "7FA6C9", "Trim": "FFFDF4", "Door": "2E6FB5", "Metal": "5C6670", "Concrete": "BDB8AE",
            "Floor": "CFE3E8", "Wood": "B07A4A", "Locker": "B7C0CA", "Sign": "1E3A6E", "Glass": "A9D8E8", "Leaf": "5E9A4E",
            "Flag1": "E94F4F", "Flag2": "F2D16B", "Flag3": "4F8FE9", "Door2": "E94F8F", "Water": "38C6EE"}


def pool(b):
    # deck slab: top at z=0.3, tank opening 25 x 12 centred at (0,-1), depth ~1.3 m
    tx0, tx1, ty0, ty1 = -12.5, 12.5, -7.0, 5.0
    zb, zt = -1.3, 0.3
    zm = (zb + zt) / 2
    b.box("Deck", (-15.25, 0.25, zm), (5.5, 24.5, zt - zb))
    b.box("Deck", (15.25, 0.25, zm), (5.5, 24.5, zt - zb))
    b.box("Deck", (0, -9.5, zm), (25.0, 5.0, zt - zb))
    b.box("Deck", (0, 8.75, zm), (25.0, 7.5, zt - zb))
    b.box("Tank", (0, -1.0, -1.4), (25.0, 12.0, 0.2))
    b.box("Water", (0, -1.0, -0.52), (24.8, 11.8, 1.36))
    for (x, y, sx, sy) in ((0, ty0 + 0.04, 25.0, 0.08), (0, ty1 - 0.04, 25.0, 0.08), (tx0 + 0.04, -1.0, 0.08, 12.0), (tx1 - 0.04, -1.0, 0.08, 12.0)):
        b.box("Tank", (x, y, -0.5), (sx, sy, 1.62))
    for i in range(6):
        y = -6.0 + 2.0 * i
        b.box("Lane", (0, y, -1.29), (23.6, 0.26, 0.02))
        for s in (-1, 1):
            b.box("Lane", (s * 11.9, y, -1.29), (1.0, 0.26, 0.02))
            b.box("Lane", (s * 12.45, y, -0.3), (0.06, 0.3, 0.9))
    for s in (-1, 1):
        b.box("Lane", (s * 12.0, -1.0, -1.29), (0.26, 12.0, 0.02))
    b.box("Coping", (0, ty0 - 0.2, 0.32), (26.0, 0.4, 0.06))
    b.box("Coping", (0, ty1 + 0.2, 0.32), (26.0, 0.4, 0.06))
    b.box("Coping", (tx0 - 0.2, -1.0, 0.32), (0.4, 12.8, 0.06))
    b.box("Coping", (tx1 + 0.2, -1.0, 0.32), (0.4, 12.8, 0.06))
    # deck markings
    for x in (-8.0, 0.0, 8.0):
        b.box("Floor", (x, -9.5, 0.305), (0.1, 5.0, 0.01))
    # starting blocks (north side? no: west end)
    for i in range(6):
        y = -6.0 + 2.0 * i
        b.box("Block", (-13.1, y, 0.58), (0.7, 0.8, 0.56))
        b.box("Block", (-13.0, y, 0.9), (0.76, 0.84, 0.07), ry=math.radians(-9))
        b.box("Lane", (-13.46, y, 0.95), (0.04, 0.4, 0.3))
        b.box("Block", (-13.9, y, 0.34), (0.5, 0.6, 0.08))
    # flag lines
    for x in (-6.0, 6.0):
        for y in (-7.8, 5.8):
            b.cyl("Metal", (x, y, 2.4), 0.05, 4.2, seg=6)
        b.cyl("Metal", (x, -1.0, 4.3), 0.015, 13.6, 'Y', 4)
        for i in range(24):
            b.box(("Flag1", "Flag2", "Flag3")[i % 3], (x, -7.4 + i * 0.57, 4.1), (0.02, 0.32, 0.42))
    # lifeguard chair
    lx, ly = 15.5, -1.0
    for dx in (-0.35, 0.35):
        for dy in (-0.35, 0.35):
            b.box("Wood", (lx + dx, ly + dy, 1.0), (0.08, 0.08, 1.4))
    b.box("Wood", (lx, ly, 1.7), (1.0, 1.0, 0.08))
    b.box("Wood", (lx + 0.45, ly, 2.2), (0.08, 1.0, 0.9))
    b.box("Flag1", (lx, ly, 3.0), (1.6, 1.6, 0.06))
    for k in range(5):
        b.box("Wood", (lx - 0.45, ly, 0.45 + k * 0.28), (0.08, 0.7, 0.05))
    # showers
    for i in range(3):
        sx_, sy_ = -16.0, 8.0 - i * 1.4
        b.cyl("Metal", (sx_, sy_, 1.2), 0.05, 2.0, seg=6)
        b.blob("Metal", (sx_ + 0.2, sy_, 2.25), (0.3, 0.3, 0.12), seg=6, rings=3)
        b.cyl("Concrete", (sx_, sy_, 0.38), 0.35, 0.16, seg=8)
    # fence (1.9 m) with a gate in the middle of the front
    fz, fh = zt, 1.9
    fl, fr, fb, ft = -18.2, 18.2, -12.2, 12.2
    fence(b, [(-1.4, fb), (fl, fb), (fl, ft), (-6.0, ft)], fz, fh, post="Fence", mesh="Fence", be=0.4)
    fence(b, [(1.4, fb), (fr, fb), (fr, ft), (6.0, ft)], fz, fh, post="Fence", mesh="Fence", be=0.4)
    for s in (-1, 1):
        b.box("Fence", (s * 1.45, fb, fz + 1.1), (0.2, 0.2, 2.2))
    b.box("Metal", (0, fb, fz + 2.25), (3.1, 0.1, 0.1))
    b.box("Sign", (0, fb - 0.08, fz + 1.85), (2.6, 0.06, 0.5))
    # ---- changing rooms (back, x -6..6, y 12.5..17.5), two doors facing the deck
    by0, by1 = 12.5, 17.7
    bz = 3.4
    t = 0.25
    b.box("Floor", (0, (by0 + by1) / 2, 0.34), (11.7, by1 - by0 - 0.3, 0.08))
    wall(b, "Wall", 'x', by0 + t / 2, -6.0, 6.0, 0.3, bz, t, gaps=[(-4.5, -2.5, 2.6), (2.5, 4.5, 2.6)])
    wall(b, "Wall", 'x', by1 - t / 2, -6.0, 6.0, 0.3, bz, t)
    for sx in (-1, 1):
        wall(b, "Wall", 'y', sx * 5.875, by0, by1, 0.3, bz, t)
    wall(b, "Wall", 'y', 0.0, by0, by1, 0.3, bz, t)
    b.box("Roof", (0, (by0 + by1) / 2 - 0.2, bz + 0.2), (13.4, by1 - by0 + 1.2, 0.2), rx=math.radians(2))
    b.box("Trim", (0, by0 - 0.55, bz + 0.05), (13.4, 0.15, 0.3))
    b.box("Concrete", (0, by0 - 1.0, 0.31), (13.0, 2.0, 0.04))
    for s in (-1, 1):
        for dx in (-1.1, 1.1):
            b.box("Trim", (s * 3.5 + dx, by0 + 0.0, 1.3), (0.2, 0.3, 2.6))
        b.box("Trim", (s * 3.5, by0 + 0.0, 2.7), (2.6, 0.3, 0.16))
        b.box("Door" if s < 0 else "Door2", (s * 3.5, by0 - 0.12, 3.05), (1.6, 0.06, 0.4))
    b.box("Sign", (0, by0 - 0.15, 2.75), (3.2, 0.08, 0.8))
    win(b, 'y', 6.0, 15.0, 1.9, 1.4, 1.0, out=1, curtain=None)
    win(b, 'y', -6.0, 15.0, 1.9, 1.4, 1.0, out=-1)
    # interior: lockers, benches, shower stalls
    for s in (-1, 1):
        cx0 = s * 3.0
        for i in range(5):
            b.box("Locker", (cx0 - 1.6 + i * 0.8, by1 - 0.65, 1.15), (0.74, 0.5, 1.8))
            b.box("Door", (cx0 - 1.6 + i * 0.8, by1 - 0.9, 1.5), (0.5, 0.02, 0.3)) if s < 0 else b.box("Door2", (cx0 - 1.6 + i * 0.8, by1 - 0.9, 1.5), (0.5, 0.02, 0.3))
        b.box("Wood", (cx0, 15.0, 0.62), (3.6, 0.5, 0.06))
        for dx in (-1.6, 1.6):
            b.box("Wood", (cx0 + dx, 15.0, 0.45), (0.08, 0.4, 0.4))
        b.box("Glass", (s * 5.4, 13.6, 1.4), (0.04, 1.4, 2.0))
        b.cyl("Metal", (s * 5.6, 13.0, 2.2), 0.04, 0.5, seg=6)
    # tree + bench outside
    for (x, y) in ((-22.0, -8.0), (22.0, 8.0), (-22.0, 6.0)):
        b.cyl("Wood", (x, y, 1.2), 0.2, 2.4, seg=6)
        b.blob("Leaf", (x, y, 3.4), (3.2, 3.2, 2.6), seg=8, rings=5)
        b.blob("Leaf", (x + 0.8, y + 0.5, 4.3), (2.2, 2.2, 1.8), seg=7, rings=4)


# ------------------------------------------------------------------ STADIUM
STADIUM_PAL = {"Concrete": "C9C5BB", "Wall": "E8E2D2", "Trim": "FFFFFF", "Accent": "2E6FB5", "Seat1": "D94040", "Seat2": "F4F4F0",
               "Seat3": "F2C94C", "Track": "C65A3A", "Line": "FFFFFF", "Grass": "5DB04F", "Roof": "9EA7B0", "Metal": "5C6670",
               "Glass": "5E86A6", "Lamp": "FFF4C8", "Sign": "1F4E79", "Sign2": "1C2A3A", "Booth": "F2D16B", "Dark": "2B2B33",
               "Leaf": "5E9A4E"}


def stand(b, side, ranges, D, N, rise, run, skip_aisle=True):
    def Wd(s, d):
        if side == 'N':
            return (s, 40.0 + d)
        if side == 'S':
            return (s, -(40.0 + d))
        if side == 'E':
            return (57.0 + d, s)
        return (-(57.0 + d), s)

    def bxx(g, s0, s1, d0, d1, z0, z1):
        (xa, ya), (xb, yb) = Wd(s0, d0), Wd(s1, d1)
        b.box(g, ((xa + xb) / 2, (ya + yb) / 2, (z0 + z1) / 2), (abs(xb - xa), abs(yb - ya), z1 - z0))
    top = N * rise
    for (sa, sb) in ranges:
        for i in range(N):
            bxx("Concrete", sa, sb, i * run, D, 0.0, (i + 1) * rise)
        # seat sections
        s = sa + 0.3
        k = 0
        while s + 3.0 < sb:
            e = min(s + 8.8, sb - 0.3)
            for i in range(N):
                zt = (i + 1) * rise
                bxx(("Seat1", "Seat2", "Seat3")[(k + i // 5) % 3], s, e, i * run + run * 0.5, i * run + run * 0.95, zt, zt + 0.22)
            s = e + 1.4
            k += 1
        # back facade
        bxx("Wall", sa, sb, D, D + 0.15, 0.0, top + 0.2)
        bxx("Wall", sa, sb, D - 0.4, D + 0.15, top, top + 1.1)
        bxx("Trim", sa - 0.05, sb + 0.05, D - 0.55, D + 0.3, top + 1.1, top + 1.28)
        bxx("Accent", sa, sb, D + 0.15, D + 0.24, top - 3.4, top - 2.3)
        bxx("Trim", sa, sb, D + 0.15, D + 0.3, 0.0, 0.5)
        n = int((sb - sa) / 8.0)
        for j in range(n + 1):
            sc = sa + j * (sb - sa) / max(n, 1)
            bxx("Trim", sc - 0.45, sc + 0.45, D + 0.15, D + 0.6, 0.0, top + 1.28)
            if j < n:
                sm = sc + (sb - sa) / max(n, 1) / 2
                for dz in (2.6,):
                    bxx("Glass", sm - 1.6, sm + 1.6, D + 0.15, D + 0.22, dz, dz + 2.0)
                    bxx("Trim", sm - 1.7, sm + 1.7, D + 0.15, D + 0.26, dz - 0.12, dz)
        # front rail
        bxx("Metal", sa, sb, 0.0, 0.08, 0.42, 0.55)
    # ad boards in front (gaps at centre)
    allr = [(ranges[0][0], ranges[-1][1])]
    L = allr[0][1] - allr[0][0]
    cnt = int(L / 6.0)
    for j in range(cnt):
        s0 = allr[0][0] + j * 6.0
        s1 = s0 + 5.8
        sc = (s0 + s1) / 2
        if abs(sc) < 3.2:
            continue
        if any(a < sc < c for (a, c) in ((ranges[0][1], ranges[-1][0]),)) and len(ranges) > 1:
            continue
        bxx(("Accent", "Seat1", "Seat3", "Seat2")[j % 4], s0, s1, -0.5, -0.3, 0.0, 1.1)
        bxx("Trim", s0, s1, -0.52, -0.28, 1.1, 1.16)


def light_tower(b, x, y, h=28.0):
    hb, ht = 1.6, 0.9
    levels = 6
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        beam(b, "Metal", (x + sx * hb, y + sy * hb, 0), (x + sx * ht, y + sy * ht, h), 0.24)
    for i in range(levels + 1):
        z = h * i / levels
        hf = hb + (ht - hb) * z / h
        for sgn in (-1, 1):
            b.box("Metal", (x, y + sgn * hf, z), (2 * hf, 0.12, 0.12))
            b.box("Metal", (x + sgn * hf, y, z), (0.12, 2 * hf, 0.12))
    for i in range(levels):
        z0, z1 = h * i / levels, h * (i + 1) / levels
        h0 = hb + (ht - hb) * z0 / h
        h1 = hb + (ht - hb) * z1 / h
        for k in range(4):
            a = k * math.pi / 2
            c, s = math.cos(a), math.sin(a)

            def R(u, v):
                return (x + u * c - v * s, y + u * s + v * c)
            for sg in (-1, 1):
                p0 = R(-sg * h0, h0)
                p1 = R(sg * h1, h1)
                beam(b, "Metal", (p0[0], p0[1], z0), (p1[0], p1[1], z1), 0.09)
    th = math.atan2(-y, -x)
    th2 = th + math.pi / 2
    zc = h + 1.9
    b.box("Metal", (x, y, h + 0.1), (3.2, 3.2, 0.25))
    for dz in (-0.95, 0.0, 0.95):
        pass
    lbox(b, "Metal", x, y, th2, 0, -0.35, zc, 6.8, 0.3, 3.6)
    for r in range(3):
        for c in range(6):
            lbox(b, "Lamp", x, y, th2, -2.5 + c * 1.0, -0.6, zc - 1.1 + r * 1.1, 0.8, 0.12, 0.8)
    lbox(b, "Metal", x, y, th2, 0, 0.0, zc, 0.3, 0.3, 3.6)


def booth(b, x, y):
    b.box("Booth", (x, y, 1.6), (3.6, 2.6, 3.0))
    b.box("Trim", (x, y, 3.15), (4.0, 3.0, 0.2))
    b.box("Roof", (x, y - 1.1, 3.3), (4.2, 1.6, 0.12), rx=math.radians(-6))
    b.box("Glass", (x, y - 1.32, 1.9), (2.4, 0.06, 1.1))
    b.box("Trim", (x, y - 1.4, 1.25), (2.7, 0.5, 0.1))
    for s in (-1, 1):
        b.box("Metal", (x + s * 1.25, y - 1.34, 1.9), (0.08, 0.08, 1.2))
    b.box("Sign2", (x, y - 1.32, 2.85), (0.9, 0.05, 0.35))
    b.box("Accent", (x, y - 1.33, 0.35), (3.6, 0.05, 0.6))


def stadium(b):
    # ground
    b.box("Concrete", (0, -6.0, 0.1), (160.0, 136.0, 0.2))
    # running track + pitch
    def trk(w, d, r, zt, g):
        b.rprism(g, (0, 0, zt / 2), w, d, zt, r=r, seg=5)
    W0, D0, R0 = 112.0, 78.0, 30.0
    trk(W0, D0, R0, 0.2, "Track")
    for k in range(1, 6):
        wk, dk, rk = W0 - 3.2 * k, D0 - 3.2 * k, R0 - 3.2 * k
        trk(wk, dk, rk, 0.2 + 0.012 * (2 * k - 1), "Line")
        trk(wk - 0.3, dk - 0.3, rk - 0.15, 0.2 + 0.012 * (2 * k), "Grass" if k == 5 else "Track")
    zl = 0.325
    PX, PY = 44.0, 28.0
    for s in (-1, 1):
        b.box("Line", (0, s * PY, zl + 0.003), (2 * PX, 0.18, 0.006))
        b.box("Line", (s * PX, 0, zl + 0.003), (0.18, 2 * PY, 0.006))
        b.box("Line", (s * (PX - 8.0), 0, zl + 0.003), (0.18, 22.0, 0.006))
        for sy in (-1, 1):
            b.box("Line", (s * (PX - 4.0), sy * 11.0, zl + 0.003), (8.0, 0.18, 0.006))
        b.box("Line", (s * (PX - 2.5), 0, zl + 0.003), (0.18, 8.0, 0.006))
        b.box("Metal", (s * (PX + 0.9), 3.7, 1.2), (0.12, 0.12, 2.4))
        b.box("Metal", (s * (PX + 0.9), -3.7, 1.2), (0.12, 0.12, 2.4))
        b.box("Metal", (s * (PX + 0.9), 0, 2.4), (0.12, 7.5, 0.12))
    b.box("Line", (0, 0, zl + 0.003), (0.18, 2 * PY, 0.006))
    for i in range(24):
        a = 2 * math.pi * (i + 0.5) / 24
        b.box("Line", (5.0 * math.cos(a), 5.0 * math.sin(a), zl + 0.003), (2.2, 0.18, 0.006), rz=a + math.pi / 2)
    # stands
    stand(b, 'N', [(-70.0, 70.0)], 20.0, 22, 0.42, 0.9)
    stand(b, 'S', [(-70.0, -9.0), (9.0, 70.0)], 20.0, 22, 0.42, 0.9)
    stand(b, 'E', [(-32.0, 32.0)], 18.0, 18, 0.42, 0.95)
    stand(b, 'W', [(-32.0, 32.0)], 18.0, 18, 0.42, 0.95)
    # canopies over north and south stands
    th = math.atan2(2.4, 24.0)
    for side in (1, -1):
        spans = [(-70.0, 70.0)] if side == 1 else [(-70.0, -9.6), (9.6, 70.0)]
        for (a0, a1) in spans:
            yc = side * (40.0 + 8.8)
            b.box("Roof", ((a0 + a1) / 2, yc, 15.75), (a1 - a0, 25.0, 0.5), rx=side * th)
            b.box("Trim", ((a0 + a1) / 2, side * 61.0, 17.0), (a1 - a0, 0.3, 0.8))
            b.box("Accent", ((a0 + a1) / 2, side * 36.9, 14.4), (a1 - a0, 0.3, 0.6))
            n = int((a1 - a0) / 10.0)
            for j in range(n + 1):
                x = a0 + j * (a1 - a0) / n
                b.box("Metal", (x, side * 59.5, 8.5), (0.7, 0.7, 17.0))
                beam(b, "Metal", (x, side * 59.5, 9.5), (x, side * 47.0, 15.2), 0.28)
                beam(b, "Metal", (x, side * 59.5, 13.5), (x, side * 41.0, 14.9), 0.2)
    # light towers
    for sx in (-1, 1):
        for sy in (-1, 1):
            light_tower(b, sx * 73.5, sy * 57.0, 28.0)
    # scoreboard on the east stand
    ex = 73.4
    sh = 18 * 0.42
    for s in (-1, 1):
        b.box("Metal", (ex + 0.6, s * 6.0, sh + 3.0), (0.6, 0.6, 6.0))
    b.box("Sign2", (ex, 0, sh + 8.0), (0.6, 15.0, 6.2))
    b.box("Trim", (ex - 0.34, 0, sh + 11.2), (0.1, 15.4, 0.2))
    b.box("Trim", (ex - 0.34, 0, sh + 4.9), (0.1, 15.4, 0.2))
    b.box("Sign", (ex - 0.1, 0, sh + 12.4), (0.6, 15.0, 1.7))
    for i in range(4):
        b.box("Lamp", (ex - 0.36, -5.2 + i * 3.5 + 1.0, sh + 8.2), (0.08, 2.4, 2.2))
    b.box("Lamp", (ex - 0.36, 0, sh + 5.9), (0.08, 12.0, 0.5))
    # ---- main gate (south)
    gy = -59.0
    for sx in (-1, 1):
        b.rprism("Wall", (sx * 11.4, gy, 7.5), 4.0, 3.6, 15.0, r=0.25, seg=2)
        b.box("Accent", (sx * 11.4, gy - 1.85, 11.0), (4.1, 0.15, 1.2))
        b.box("Trim", (sx * 11.4, gy, 15.2), (4.4, 4.0, 0.4))
        for z in (4.0, 8.0):
            b.box("Trim", (sx * 11.4, gy - 1.85, z), (3.4, 0.1, 0.3))
    b.box("Wall", (0, gy, 13.6), (22.0, 3.6, 2.6))
    b.box("Trim", (0, gy, 15.1), (23.0, 3.9, 0.35))
    b.box("Accent", (0, gy - 1.85, 12.5), (22.0, 0.12, 0.4))
    b.box("Sign", (0, gy - 1.9, 13.9), (15.0, 0.16, 1.9))
    for dz in (-1.1, 1.1):
        b.box("Trim", (0, gy - 1.9, 13.9 + dz), (15.4, 0.2, 0.14))
    for sx in (-1, 1):
        b.box("Trim", (sx * 7.7, gy - 1.9, 13.9), (0.16, 0.2, 2.2))
    for sx in (-1, 1):
        b.cyl("Metal", (sx * 15.5, gy - 3.0, 7.0), 0.08, 14.0, seg=6)
        b.box("Seat1" if sx < 0 else "Accent", (sx * 15.5 + 1.0, gy - 3.0, 12.8), (2.0, 0.05, 1.3))
    # turnstiles
    ty = -56.0
    for x in (-6.0, -3.0, 0.0, 3.0, 6.0):
        b.box("Metal", (x, ty, 0.6), (0.3, 0.3, 1.0))
        b.cyl("Metal", (x, ty, 1.15), 0.18, 0.2, seg=8)
        for k in range(3):
            a = k * 2 * math.pi / 3 + 0.4
            b.box("Metal", (x + 0.3 * math.cos(a), ty + 0.3 * math.sin(a), 1.0), (0.6, 0.05, 0.05), rz=a)
    for x in (-7.5, -4.5, -1.5, 1.5, 4.5, 7.5):
        b.box("Metal", (x, ty, 0.5), (0.1, 1.2, 1.0))
    # ticket booths + queue rails
    for x in (-27.0, -20.0, -13.0, 13.0, 20.0, 27.0):
        booth(b, x, -66.0)
    for y in (-72.0, -75.0):
        railing(b, [(-10.0, y), (10.0, y)], 0.2, 1.0, "Metal", step=2.5)
    b.box("Concrete", (0, -74.0, 0.21), (24.0, 0.2, 0.02))
    # trees + plaza lamps
    for (x, y) in ((-38.0, -70.0), (38.0, -70.0), (-60.0, -68.0), (60.0, -68.0), (-45.0, 66.0), (45.0, 66.0), (0.0, 66.0)):
        b.cyl("Dark", (x, y, 1.4), 0.2, 2.8, seg=6)
        b.blob("Leaf", (x, y, 3.8), (3.6, 3.6, 3.0), seg=8, rings=5)
    for x in (-34.0, -6.0, 6.0, 34.0):
        b.cyl("Metal", (x, -62.0, 3.0), 0.08, 6.0, seg=6)
        b.box("Lamp", (x, -62.0, 6.1), (0.6, 0.6, 0.15))


# ------------------------------------------------------------------ POWER PLANT
PLANT_PAL = {"Concrete": "BDB8AE", "Wall": "D6D2C6", "Wall2": "B7B2A4", "Roof": "6E7A86", "RoofRib": "5A6672", "Red": "D94040",
             "White": "F4F4F0", "Metal": "5C6670", "Dark": "2B2B33", "Fence": "7B8793", "Trafo": "8FA39B", "Insul": "D8C9A0",
             "Tank": "D9DDE2", "Yellow": "F2C94C", "Blue": "4F8FE9", "Glass": "8EC5E8", "Lamp": "FFF4C8", "Sign": "1F4E79"}


def lattice(b, x, y, h, hb=2.8, ht=0.7, levels=7):
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        beam(b, "Metal", (x + sx * hb, y + sy * hb, 0), (x + sx * ht, y + sy * ht, h), 0.24)
    for i in range(levels + 1):
        z = h * i / levels
        hf = hb + (ht - hb) * z / h
        for sg in (-1, 1):
            b.box("Metal", (x, y + sg * hf, z), (2 * hf, 0.12, 0.12))
            b.box("Metal", (x + sg * hf, y, z), (0.12, 2 * hf, 0.12))
    for i in range(levels):
        z0, z1 = h * i / levels, h * (i + 1) / levels
        h0 = hb + (ht - hb) * z0 / h
        h1 = hb + (ht - hb) * z1 / h
        for k in range(4):
            a = k * math.pi / 2
            c, s = math.cos(a), math.sin(a)

            def R(u, v):
                return (x + u * c - v * s, y + u * s + v * c)
            for sg in (-1, 1):
                p0 = R(-sg * h0, h0)
                p1 = R(sg * h1, h1)
                beam(b, "Metal", (p0[0], p0[1], z0), (p1[0], p1[1], z1), 0.1)
    tips = []
    for zz, w in ((h - 10.0, 9.0), (h - 5.5, 7.0), (h - 1.5, 5.0)):
        hf = hb + (ht - hb) * zz / h
        b.box("Metal", (x, y, zz), (2 * w, 0.26, 0.26))
        beam(b, "Metal", (x - w, y, zz), (x - hf * 0.6, y, zz + 1.8), 0.12)
        beam(b, "Metal", (x + w, y, zz), (x + hf * 0.6, y, zz + 1.8), 0.12)
        for sg in (-1, 1):
            b.cyl("Insul", (x + sg * (w - 0.3), y, zz - 0.7), 0.1, 1.2, seg=6)
            tips.append((x + sg * (w - 0.3), y, zz - 1.3))
    b.cyl("Metal", (x, y, h + 1.0), 0.1, 2.0, seg=6)
    return tips


def trafo(b, x, y):
    b.box("Concrete", (x, y, 0.3), (5.4, 3.8, 0.2))
    b.box("Trafo", (x, y, 1.9), (3.6, 2.4, 2.9))
    b.box("Metal", (x, y, 3.4), (3.7, 2.5, 0.12))
    b.cyl("Trafo", (x, y - 0.3, 4.0), 0.45, 3.0, 'X', 10)
    for i in range(7):
        b.box("Trafo", (x + 2.3, y - 1.0 + i * 0.35, 1.9), (0.22, 0.22, 2.5))
    b.box("Metal", (x + 2.3, y, 3.2), (0.3, 2.6, 0.1))
    b.box("Metal", (x + 2.3, y, 0.7), (0.3, 2.6, 0.1))
    for dx in (-1.0, 0.0, 1.0):
        b.cyl("Insul", (x + dx, y + 0.6, 4.1), 0.17, 1.2, seg=8)
        for k in range(3):
            b.cyl("Insul", (x + dx, y + 0.6, 3.8 + k * 0.35), 0.3, 0.07, seg=8)
        b.cyl("Metal", (x + dx, y + 0.6, 4.8), 0.12, 0.12, seg=6)
    b.box("Dark", (x - 1.9, y, 1.6), (0.1, 0.9, 0.9))
    b.box("Yellow", (x, y - 1.25, 2.9), (0.8, 0.02, 0.4))


def tank(b, x, y, r=3.0, h=7.0):
    b.cyl("Concrete", (x, y, 0.4), r + 0.5, 0.4, seg=14)
    b.cyl("Tank", (x, y, 0.6 + h / 2), r, h, seg=14)
    for z in (2.2, 4.6):
        b.cyl("Metal", (x, y, z), r + 0.05, 0.1, seg=14)
    b.cyl("Tank", (x, y, 0.6 + h + 0.4), r, 0.8, seg=14, r2=r * 0.35)
    b.cyl("Metal", (x, y, 0.6 + h + 1.0), 0.3, 0.25, seg=8)
    for s in (-1, 1):
        b.box("Metal", (x + r + 0.08, y + s * 0.3, 0.6 + h / 2), (0.05, 0.05, h))
    for k in range(int(h / 0.4)):
        b.box("Metal", (x + r + 0.08, y, 0.9 + k * 0.4), (0.06, 0.6, 0.05))
    b.cyl("Yellow", (x - r - 0.8, y, 1.0), 0.18, 1.6, 'X', 8)


def chimney(b, x, y, H=32.0):
    b.cyl("Concrete", (x, y, 0.7), 2.9, 1.0, seg=12)
    n = 8
    r0, r1 = 2.2, 1.3
    z = 1.2
    sh = (H - z) / n
    for i in range(n):
        ra = r0 + (r1 - r0) * i / n
        rb = r0 + (r1 - r0) * (i + 1) / n
        b.cyl("Red" if i % 2 == 0 else "White", (x, y, z + sh * i + sh / 2), ra, sh, seg=12, r2=rb)
    b.cyl("Dark", (x, y, H + 0.1), r1 + 0.1, 0.35, seg=12)
    b.cyl("Metal", (x, y, 24.0), 2.0, 0.12, seg=12)
    for k in range(16):
        a = 2 * math.pi * k / 16
        b.box("Metal", (x + 2.0 * math.cos(a), y + 2.0 * math.sin(a), 24.5), (0.05, 0.05, 1.0))
    b.cyl("Metal", (x, y, 24.95), 2.0, 0.05, seg=12)
    # ladder on the +x side
    for s in (-1, 1):
        b.box("Metal", (x + r0 * 0.95, y + s * 0.3, 12.0), (0.06, 0.06, 23.5))
    for k in range(int(23.0 / 0.45)):
        z = 1.5 + k * 0.45
        rr = r0 + (r1 - r0) * (z / H)
        b.box("Metal", (x + rr + 0.02, y, z), (0.05, 0.6, 0.05))
    b.blob("Lamp", (x, y, H + 0.6), (0.4, 0.4, 0.4), seg=6, rings=3)


def plant_fn(b):
    b.box("Concrete", (0, 0, 0.1), (66.0, 46.0, 0.2))
    # ---- fence (60 x 40) with a vehicle gate at the front
    fx, fy = 29.5, 19.5
    fence(b, [(-3.5, -fy), (-fx, -fy), (-fx, fy), (fx, fy), (fx, -fy), (3.5, -fy)], 0.2, 2.4, post="Fence", mesh="Fence", be=0.45, pstep=3.0)
    for s in (-1, 1):
        b.box("Metal", (s * 3.5, -fy, 1.6), (0.4, 0.4, 2.8))
        b.box("Yellow", (s * 3.5, -fy - 0.21, 2.6), (0.42, 0.02, 0.4))
    # ---- turbine hall (hollow) x -27..-3, y 4..18
    hx0, hx1, hy0, hy1 = -27.0, -3.0, 4.0, 18.0
    hz = 13.0
    t = 0.4
    cx_, cy_ = (hx0 + hx1) / 2, (hy0 + hy1) / 2
    b.box("Concrete", (cx_, cy_, 0.24), (hx1 - hx0, hy1 - hy0, 0.08))
    for yy, gp in ((hy0 + t / 2, [(-17.5, -12.5, 5.5)]), (hy1 - t / 2, [])):
        wall(b, "Wall", 'x', yy, hx0, hx1, 0.2, 9.0, t, gaps=gp)
        glass_wall(b, 'x', yy, hx0, hx1, 9.0, hz, t, sill=0.05, head=1.4, pier=3.0, wallg="Wall")
        bx(b, "Wall2", 'x', yy + (-1 if yy < 10 else 1) * 0.22, cx_, 0.5, hx1 - hx0, 0.8, 0.1)
    for xx in (hx0 + t / 2, hx1 - t / 2):
        wall(b, "Wall", 'y', xx, hy0, hy1, 0.2, hz, t)
    # roof
    rise = b.gable_roof("Roof", cx_, cy_, hx1 - hx0, hy1 - hy0, hz, 12, ov=0.5, ribs=True, rib_g="RoofRib", ridge_g="RoofRib")
    for xx in (hx0, hx1):
        b.gable_wall("Wall", xx + (t / 2 if xx < 0 else -t / 2) * 0 + (0.0), hy0, hy1, hz, rise, t=t)
    for xx in range(-25, -4, 4):
        b.box("Metal", (xx, cy_, hz - 0.2), (0.25, hy1 - hy0 - 0.8, 0.4))
    b.box("Sign", (-15.0, hy0 - 0.15, 7.6), (10.0, 0.14, 1.7))
    for dz in (-0.95, 0.95):
        b.box("White", (-15.0, hy0 - 0.17, 7.6 + dz), (10.3, 0.16, 0.12))
    for s in (-1, 1):
        b.box("Metal", (-15.0 + s * 2.7, hy0 - 0.1, 2.9), (0.3, 0.3, 5.8))
    b.box("Metal", (-15.0, hy0 - 0.1, 5.8), (5.7, 0.3, 0.3))
    for k in range(10):
        b.box("Yellow" if k % 2 == 0 else "Dark", (-17.0 + k * 0.4 + 0.2, hy0 - 0.3, 6.15), (0.4, 0.04, 0.3))
    # interior machinery
    for xx in (-23.0, -15.0, -7.0):
        b.box("Concrete", (xx, 11.0, 0.9), (6.4, 3.2, 1.4))
        b.cyl("Blue", (xx, 11.0, 2.4), 1.3, 5.6, 'X', 12)
        b.box("Metal", (xx + 3.4, 11.0, 2.4), (1.2, 2.2, 2.2))
        b.cyl("Yellow", (xx - 3.4, 11.0, 2.4), 0.5, 0.8, 'X', 10)
        b.box("Dark", (xx, 9.2, 1.5), (1.0, 0.3, 0.8))
        b.cyl("Yellow", (xx - 2.0, 14.0, 2.0), 0.25, 5.0, 'Y', 8)
    for yy in (6.0, 16.0):
        b.box("Yellow", (cx_, yy, 9.8), (hx1 - hx0 - 1.0, 0.4, 0.5))
    b.box("Yellow", (-12.0, 11.0, 9.9), (1.0, 10.4, 0.5))
    b.box("Metal", (-12.0, 11.0, 9.3), (1.6, 1.0, 0.8))
    b.cyl("Metal", (-12.0, 11.0, 8.2), 0.04, 2.0, seg=4)
    for x in (-24, -16, -8):
        for y in (7.5, 14.5):
            b.box("Lamp", (x, y, 12.5), (1.4, 0.3, 0.1))
    # ---- boiler house x -1..9, y 8..18, 10 m
    b.box("Wall2", (4.0, 13.0, 5.2), (10.0, 10.0, 10.0))
    b.box("Concrete", (4.0, 13.0, 10.3), (10.6, 10.6, 0.4))
    b.box("Roof", (4.0, 13.0, 10.55), (9.6, 9.6, 0.1))
    for i in range(4):
        win(b, 'x', 8.0, 0.2 + i * 2.5 + 0.9, 6.2, 1.4, 2.4, out=-1, sill="Concrete")
    b.box("Metal", (3.0, 7.9, 1.6), (2.4, 0.2, 3.0))
    b.box("Yellow", (3.0, 7.78, 3.4), (2.4, 0.04, 0.25))
    for x in (0.0, 8.0):
        b.cyl("Metal", (x, 8.0, 5.0), 0.2, 10.0, seg=8)
    # ---- chimneys
    chimney(b, 14.0, 14.0)
    chimney(b, 20.0, 14.0)
    # breeching duct
    b.box("Metal", (10.0, 14.0, 4.5), (8.0, 1.6, 1.6))
    # ---- transformer yard (x 14..28, y -17..1)
    for (x, y) in ((17.5, -12.5), (24.5, -12.5), (17.5, -5.0), (24.5, -5.0)):
        trafo(b, x, y)
    fence(b, [(13.2, -17.4), (28.8, -17.4), (28.8, 1.6), (13.2, 1.6), (13.2, -17.4)], 0.2, 1.8, post="Metal", mesh="Fence", be=0.5, pstep=3.5)
    # gantry (portal frame)
    gy_ = 3.5
    for x in (14.5, 27.5):
        b.box("Metal", (x, gy_, 4.0), (0.4, 0.4, 8.0))
        b.box("Metal", (x, gy_ + 0.0, 0.3), (0.9, 0.9, 0.2))
    b.box("Metal", (21.0, gy_, 8.0), (14.0, 0.35, 0.35))
    b.box("Metal", (21.0, gy_, 6.0), (13.0, 0.25, 0.25))
    for x in (17.5, 21.0, 24.5):
        b.cyl("Insul", (x, gy_, 7.0), 0.15, 1.6, seg=8)
        for k in range(3):
            b.cyl("Insul", (x, gy_, 6.5 + k * 0.45), 0.28, 0.07, seg=8)
    # switchgear cabinets
    for i in range(4):
        b.box("Metal", (15.0 + i * 1.3, -16.3, 1.2), (1.1, 0.8, 2.0))
        b.box("Yellow", (15.0 + i * 1.3, -16.72, 1.8), (0.6, 0.02, 0.3))
    # ---- lattice towers + cables
    tips_a = lattice(b, 26.0, 10.0, 30.0)
    lattice(b, -26.0, -4.0, 28.0, hb=2.6)
    for (tx_, ty_, tz_) in tips_a[::2]:
        beam(b, "Dark", (tx_, ty_, tz_), (tx_ - 4.0, gy_, 7.6), 0.06)
    # ---- tanks + pipes
    for x in (-21.0, -14.0, -7.0):
        tank(b, x, -12.0)
    for z, g in ((4.6, "Yellow"), (5.3, "Blue")):
        b.cyl(g, (-14.0, -6.0, z), 0.16, 22.0, 'X', 8)
    for x in range(-24, -3, 4):
        b.box("Metal", (x, -6.0, 2.4), (0.25, 0.25, 4.8))
        b.box("Metal", (x, -6.0, 4.9), (0.2, 1.0, 0.2))
    b.cyl("Yellow", (-3.4, -1.0, 4.6), 0.16, 10.0, 'Y', 8)
    b.cyl("Blue", (-3.0, 2.0, 5.3), 0.16, 4.0, 'Y', 8)
    # ---- guard hut + poles
    b.box("Wall", (7.0, -17.0, 1.6), (3.0, 2.6, 2.8))
    b.box("Roof", (7.0, -17.0, 3.1), (3.6, 3.2, 0.2))
    b.box("Glass", (7.0, -18.34, 1.9), (2.2, 0.06, 1.0))
    b.box("Metal", (7.0, -18.4, 1.3), (2.4, 0.3, 0.1))
    for (x, y) in ((-5.0, -2.0), (10.0, -2.0), (-5.0, -16.0), (10.0, 6.0)):
        b.cyl("Metal", (x, y, 4.5), 0.1, 9.0, seg=6)
        b.box("Metal", (x, y, 9.0), (1.4, 0.3, 0.12))
        b.box("Lamp", (x, y, 8.85), (1.2, 0.25, 0.08))
    # painted markings on the arena floor
    for x in (-2.0, 4.0, 10.0):
        b.box("Yellow", (x, -9.0, 0.205), (0.2, 12.0, 0.01))
    b.box("Yellow", (4.0, -9.0, 0.205), (12.2, 0.2, 0.01))
    for (x, y) in ((-3.0, -1.0), (11.0, -1.0), (-3.0, -17.0), (11.0, -17.0)):
        b.cyl("Yellow", (x, y, 0.5), 0.3, 0.6, seg=8)
        b.box("Dark", (x, y, 0.9), (0.6, 0.6, 0.1))


# ------------------------------------------------------------------ build_all
def _cfg():
    L = []
    for name, fn, pal, outl, bev in (
            ("Hotel", hotel, HOTEL_PAL, ("Wall", "Trim", "Concrete", "Accent", "Roof", "Tank"), ("Trim", "Concrete")),
            ("School", school, SCHOOL_PAL, ("Wall", "Trim", "Concrete", "Band", "Accent", "Locker"), ("Trim", "Concrete")),
            ("Gym", gym, GYM_PAL, ("Wall", "Trim", "Roof", "Concrete", "Accent", "Stage"), ("Trim", "Concrete")),
            ("Pool", pool, POOL_PAL, ("Wall", "Trim", "Roof", "Concrete", "Deck", "Coping"), ("Trim", "Concrete")),
            ("Stadium", stadium, STADIUM_PAL, ("Concrete", "Wall", "Trim", "Accent", "Roof", "Booth"), ("Trim", "Concrete")),
            ("Plant", plant_fn, PLANT_PAL, ("Wall", "Wall2", "Concrete", "Roof", "Red", "White", "Trafo", "Tank"), ("Concrete",))):
        if fn is not None:
            L.append((name, fn, pal, outl, bev))
    return L


LANDMARKS = _cfg()


def build_all(spacing=200.0, only=None, yoff=0.0):
    col = get_col("LM_B") if only is None else (bpy.data.collections.get("LM_B") or get_col("LM_B"))
    made = {}
    for i, (prefix, fn, pal, outl, bev) in enumerate(LANDMARKS):
        if only and prefix not in only:
            continue
        for o in list(col.objects):
            if o.name.startswith(prefix + "_"):
                bpy.data.objects.remove(o, do_unlink=True)
        b = B(prefix, pal, origin=(i * spacing, yoff, 0))
        fn(b)
        made.update(b.build(col, outl, bev))
        for suffix, (su, sv) in (("Wall", (4, 8)), ("Roof", (2, 2))):
            ob = bpy.data.objects.get("%s_%s" % (prefix, suffix))
            if ob is not None:
                planar_uv(ob, su, sv)
        for key in ("Floor", "Glass", "Court"):
            m = bpy.data.materials.get("MK_%s_%s" % (prefix, key))
            if m is not None:
                bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
                bsdf.inputs["Roughness"].default_value = 0.15 if key in ("Floor", "Court") else 0.1
    return col, made
