# Landmarks grupo C (porto/industrial + natureza) para Shinmori-Cho. Requer morioh_kit.py exec'd antes.
import math, random


# ============================ helpers ============================
def beam(b, g, A, Bp, sw, sh):
    A = Vector(A); Bv = Vector(Bp); d = Bv - A; L = d.length
    if L < 1e-6:
        return
    b.box(g, (A + Bv) / 2, (L, sw, sh), rz=math.atan2(d.y, d.x), ry=-math.atan2(d.z, math.hypot(d.x, d.y)))


def lump(b, g, c, s, seg=12, rings=8, jit=0.1, seed=0, flat=False, calm_front=False):
    """blob irregular (esfera deformada). calm_front: reduz ruido na face -Y."""
    r = random.Random(seed)
    bm = b._bm(g)
    ret = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=0.5)
    for v in ret["verts"]:
        k = jit * (0.35 if (calm_front and v.co.y < -0.05) else 1.0)
        v.co *= 1.0 + r.uniform(-k, k)
        if flat:
            v.co.z = max(v.co.z, -0.36)
    bmesh.ops.transform(bm, matrix=b.T0 @ Matrix.Translation(Vector(c)) @ Matrix.Diagonal((*s, 1)), verts=ret["verts"])


def hexa(b, g, P):
    """hexaedro: P[0:4] anel 1, P[4:8] anel 2 (mesma ordem)."""
    bm = b._bm(g)
    vs = [bm.verts.new(b.T0 @ Vector(p)) for p in P]
    for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
        try:
            bm.faces.new([vs[i] for i in f])
        except ValueError:
            pass


def at_z(b, z, fn):
    """roda fn() com a origem do builder elevada em z (para pine/round_tree em terreno alto)."""
    old = b.T0
    b.T0 = old @ Matrix.Translation(Vector((0, 0, z)))
    try:
        fn()
    finally:
        b.T0 = old


def rail(b, g, A, Bp, h=1.0, step=1.4, pw=0.06, mid=True, post_g=None):
    A = Vector(A); Bv = Vector(Bp); L = (Bv - A).length
    n = max(1, int(round(L / step)))
    for i in range(n + 1):
        p = A + (Bv - A) * (i / n)
        b.box(post_g or g, (p.x, p.y, p.z + h / 2), (pw, pw, h))
    up = Vector((0, 0, h))
    beam(b, g, A + up, Bv + up, pw, pw)
    if mid:
        beam(b, g, A + up * 0.5, Bv + up * 0.5, pw * 0.7, pw * 0.7)


def stair(b, g, x, y, z, ang, n, rise, run, w, stringer=None, thick=0.08, solid=False):
    ca, sa = math.cos(ang), math.sin(ang)

    def Wd(u, v):
        return (x + u * ca - v * sa, y + u * sa + v * ca)
    for i in range(n):
        px, py = Wd(i * run + run / 2, 0)
        if solid:
            b.box(g, (px, py, z + (i + 1) * rise / 2), (run, w, (i + 1) * rise), rz=ang)
        else:
            b.box(g, (px, py, z + (i + 1) * rise - thick / 2), (run + 0.02, w, thick), rz=ang)
    if stringer:
        L = math.hypot(n * run, n * rise); sl = math.atan2(rise, run)
        for sv in (-1, 1):
            mx, my = Wd(n * run / 2, sv * (w / 2 - 0.03))
            b.box(stringer, (mx, my, z + n * rise / 2 - 0.12), (L, 0.06, 0.28), rz=ang, ry=-sl)


def stair_rails(b, g, x, y, z, ang, n, rise, run, w, h=0.95):
    ca, sa = math.cos(ang), math.sin(ang)
    for sv in (-1, 1):
        v = sv * (w / 2 + 0.03)
        A = (x + 0.0 * ca - v * sa, y + 0.0 * sa + v * ca, z + rise)
        u = n * run
        B_ = (x + u * ca - v * sa, y + u * sa + v * ca, z + n * rise)
        rail(b, g, A, B_, h=h, step=1.6)


def wall(b, g, axis, fixed, a0, a1, z0, z1, t, openings=(), rib=None, side=0, rib_step=0.9):
    """parede reta com vãos. openings: (centro, largura, z_baixo, z_topo)."""
    def put(a_lo, a_hi, zl, zh):
        if a_hi - a_lo < 0.01 or zh - zl < 0.01:
            return
        ac = (a_lo + a_hi) / 2; zc = (zl + zh) / 2
        if axis == 'x':
            b.box(g, (ac, fixed, zc), (a_hi - a_lo, t, zh - zl))
        else:
            b.box(g, (fixed, ac, zc), (t, a_hi - a_lo, zh - zl))
        if rib and side:
            a = a_lo + 0.3
            while a < a_hi - 0.1:
                off = side * (t / 2 + 0.03)
                if axis == 'x':
                    b.box(rib, (a, fixed + off, zc), (0.12, 0.06, zh - zl))
                else:
                    b.box(rib, (fixed + off, a, zc), (0.06, 0.12, zh - zl))
                a += rib_step
    cur = a0
    for (c, w, zb, zt) in sorted(openings):
        put(cur, c - w / 2, z0, z1)
        cur = c + w / 2
        put(c - w / 2, c + w / 2, z0, zb)
        put(c - w / 2, c + w / 2, zt, z1)
    put(cur, a1, z0, z1)


def frame_opening(b, gf, gg, axis, fixed, c, w, zb, zt, side, fw=0.1, mull=1):
    """moldura + vidro num vão de parede."""
    h = zt - zb; zc = (zb + zt) / 2

    def bx(g, a, z, sa, sz, sn, n=0.0):
        p = fixed + side * n
        if axis == 'x':
            b.box(g, (a, p, z), (sa, sn, sz))
        else:
            b.box(g, (p, a, z), (sn, sa, sz))
    if gg:
        bx(gg, c, zc, w, h, 0.04)
    n = 0.12
    bx(gf, c, zb - fw / 2, w + 2 * fw, fw, n, 0.04)
    bx(gf, c, zt + fw / 2, w + 2 * fw, fw, n, 0.04)
    bx(gf, c - w / 2 - fw / 2, zc, fw, h, n, 0.04)
    bx(gf, c + w / 2 + fw / 2, zc, fw, h, n, 0.04)
    for i in range(1, mull + 1):
        bx(gf, c - w / 2 + w * i / (mull + 1), zc, 0.06, h, 0.1, 0.03)


def crate(b, x, y, z, s=(0.9, 0.9, 0.9), ang=0.0, g="Crate", band="WoodDark"):
    b.box(g, (x, y, z + s[2] / 2), s, rz=ang)
    b.box(band, (x, y, z + s[2] / 2), (s[0] + 0.04, s[1] + 0.04, 0.07), rz=ang)
    ca, sa = math.cos(ang), math.sin(ang)
    for sx in (-1, 1):
        for sy in (-1, 1):
            px = x + sx * (s[0] / 2) * ca - sy * (s[1] / 2) * sa
            py = y + sx * (s[0] / 2) * sa + sy * (s[1] / 2) * ca
            b.box(band, (px, py, z + s[2] / 2), (0.07, 0.07, s[2] + 0.02), rz=ang)


def pallet(b, x, y, z, ang=0.0, w=1.2, d=1.0, g="Wood", g2="WoodDark"):
    ca, sa = math.cos(ang), math.sin(ang)

    def P(u, v):
        return (x + u * ca - v * sa, y + u * sa + v * ca)
    for u in (-w / 2 + 0.06, 0, w / 2 - 0.06):
        px, py = P(u, 0)
        b.box(g2, (px, py, z + 0.07), (0.1, d, 0.1), rz=ang)
    for v in (-d / 2 + 0.07, -d / 4 + 0.0, d / 4, d / 2 - 0.07):
        px, py = P(0, v)
        b.box(g, (px, py, z + 0.145), (w, 0.14, 0.03), rz=ang)


def barrel(b, x, y, z, g="Blue", r=0.3, h=0.9):
    b.cyl(g, (x, y, z + h / 2), r, h, seg=10)
    for dz in (0.2, h - 0.2):
        b.cyl("Steel", (x, y, z + dz), r + 0.01, 0.05, seg=10)


def mini_container(b, x, y, z, ang, g, L=6.0, Wd=2.4, H=2.6, rib="Steel", dark="Dark"):
    ca, sa = math.cos(ang), math.sin(ang)

    def P(u, v):
        return (x + u * ca - v * sa, y + u * sa + v * ca)
    b.box(g, (x, y, z + H / 2), (L, Wd, H), rz=ang)
    n = int(L / 0.42)
    for sv in (-1, 1):
        for i in range(n):
            px, py = P(-L / 2 + 0.25 + i * 0.42, sv * (Wd / 2 + 0.02))
            b.box(rib, (px, py, z + H / 2), (0.1, 0.05, H - 0.3), rz=ang)
    for su in (-1, 1):
        for sv in (-1, 1):
            for sz in (0, 1):
                px, py = P(su * (L / 2 - 0.08), sv * (Wd / 2 - 0.08))
                b.box(dark, (px, py, z + 0.08 + sz * (H - 0.16)), (0.2, 0.2, 0.16), rz=ang)
    px, py = P(-L / 2 - 0.03, 0)
    for sv in (-1, 1):
        qx, qy = P(-L / 2 - 0.04, sv * 0.5)
        b.box(rib, (qx, qy, z + H / 2), (0.05, 0.08, H - 0.3), rz=ang)


def forklift(b, x, y, ang, z=0.2, body="Orange"):
    ca, sa = math.cos(ang), math.sin(ang)

    def P(u, v):
        return (x + u * ca - v * sa, y + u * sa + v * ca)

    def bx(g, u, v, zz, su, sv, sz):
        px, py = P(u, v)
        b.box(g, (px, py, z + zz), (su, sv, sz), rz=ang)
    bx(body, 0, 0, 0.7, 2.0, 1.1, 0.7)           # corpo
    bx("Dark", -0.7, 0, 0.95, 0.6, 1.0, 0.5)      # contrapeso
    bx("Dark", 0.2, 0, 1.12, 0.7, 0.5, 0.2)       # assento
    for su in (-0.15, 0.55):
        for sv in (-0.5, 0.5):
            bx("Steel", su, sv, 1.7, 0.06, 0.06, 1.0)
    bx("Steel", 0.2, 0, 2.22, 1.0, 1.2, 0.06)     # teto gaiola
    for sv in (-0.4, 0.4):
        bx("Steel", 1.1, sv, 1.3, 0.1, 0.1, 2.2)  # mastro
        bx("Steel", 1.35, sv * 1.1, 0.06, 1.1, 0.12, 0.08)  # garfos
    bx("Steel", 1.1, 0, 1.3, 0.1, 1.0, 0.1)
    bx("Steel", 1.15, 0, 0.5, 0.15, 1.0, 0.6)
    for su in (-0.6, 0.65):
        for sv in (-1, 1):
            px, py = P(su, sv * 0.62)
            b.cyl("Dark", (px, py, z + 0.3), 0.3, 0.22, axis='X' if False else 'Y', seg=10, rz=ang)
    bx("Yellow", -1.0, 0, 1.6, 0.14, 0.14, 0.14)  # giroflex


# ============================ 1. WAREHOUSE ============================
WH_PAL = {"Wall": "A9BCCB", "WallRib": "93A8B9", "Roof": "D6DDE2", "RoofRib": "B3BEC7", "Trim": "F1EFE8",
          "Concrete": "B4AFA6", "Floor": "8E8B85", "Steel": "5E6B77", "Dark": "2B2D33", "Door": "7C93A6",
          "Wood": "B98A55", "WoodDark": "7A5535", "Glass": "9FD3E6", "Sign": "F2C94C", "Lamp": "FFF2C0",
          "Yellow": "F2C230", "Red": "D94A3D", "Orange": "E0771F", "Blue": "3F73C8", "Crate": "D1A56A",
          "Cont1": "D9594A", "Cont2": "4A82C2"}


def warehouse(b):
    W, D, WH, RISE = 40.0, 25.0, 8.0, 4.0
    hx, hy = W / 2, D / 2
    t = 0.3
    FZ = 0.2

    def roof_z(y):
        return WH + RISE * (1 - (y / hy) ** 2)
    b.box("Concrete", (0, -2.0, 0.1), (44, 38, 0.2))
    b.box("Floor", (0, 0, 0.21), (W - 0.7, D - 0.7, 0.02))
    for x in (-hx + 0.2, hx - 0.2):
        pass
    fy, by, ex = -hy + t / 2, hy - t / 2, hx - t / 2
    wins_f = [(x, 1.6, 5.4, 7.3) for x in (-16, -3.4, 3.4, 16)]
    wall(b, "Wall", 'x', fy, -hx, hx, 0, WH, t, openings=[(-9, 6, 0, 5), (9, 6, 0, 5)] + wins_f, rib="WallRib", side=-1)
    wins_b = [(x, 1.6, 5.4, 7.3) for x in (-16, -8, 0, 8)]
    wall(b, "Wall", 'x', by, -hx, hx, 0, WH, t, openings=[(14.5, 2.0, 0, 2.4)] + wins_b, rib="WallRib", side=1)
    for sx in (-1, 1):
        wins = [(y, 1.6, 5.4, 7.3) for y in (-7, 7)]
        wall(b, "Wall", 'y', sx * ex, -hy, hy, 0, WH, t, openings=wins, rib="WallRib", side=sx)
        # tampa em arco (empena)
        pts = []
        N = 14
        for i in range(N + 1):
            y = -hy + D * i / N
            pts.append((y, roof_z(y)))
        bm_pts = []
        for xo in (sx * (ex - t / 2), sx * (ex + t / 2)):
            bm_pts.append([(xo, y, z) for (y, z) in pts])
        # faces
        P = [p for ring in bm_pts for p in ring]
        n1 = N + 1
        faces = [tuple(range(n1)), tuple(reversed(range(n1, 2 * n1)))]
        for i in range(N):
            faces.append((i, i + 1, n1 + i + 1, n1 + i))
        faces.append((N, 0, n1, n1 + N)) if False else None
        # lado inferior
        faces.append((0, n1, n1 + N, N))
        faces = [f for f in faces if f]
        b.poly("Wall", P, faces)
    # esquadrias dos vãos
    for (c, w, zb, zt) in wins_f:
        frame_opening(b, "Trim", "Glass", 'x', fy, c, w, zb, zt, -1)
    for (c, w, zb, zt) in wins_b:
        frame_opening(b, "Trim", "Glass", 'x', by, c, w, zb, zt, 1)
    for sx in (-1, 1):
        for (c, w, zb, zt) in [(y, 1.6, 5.4, 7.3) for y in (-7, 7)]:
            frame_opening(b, "Trim", "Glass", 'y', sx * ex, c, w, zb, zt, sx)
    # rodapé e cantos
    for sx in (-1, 1):
        b.box("Concrete", (0, sx * (hy + 0.05), 0.45), (W + 0.3, 0.2, 0.5))
        b.box("Concrete", (sx * (hx + 0.05), 0, 0.45), (0.2, D + 0.3, 0.5))
        for sy in (-1, 1):
            b.box("Trim", (sx * (hx + 0.02), sy * (hy + 0.02), WH / 2), (0.4, 0.4, WH))
    # ---- telhado em arco ----
    N = 12; ov = 0.8
    ys = [-hy - 0.7 + (D + 1.4) * i / N for i in range(N + 1)]
    for i in range(N):
        y0, y1 = ys[i], ys[i + 1]; z0, z1 = roof_z(y0), roof_z(y1)
        ym, zm = (y0 + y1) / 2, (z0 + z1) / 2
        ang = math.atan2(z1 - z0, y1 - y0); ln = math.hypot(y1 - y0, z1 - z0)
        b.box("Roof", (0, ym, zm + 0.09), (W + 2 * ov, ln + 0.04, 0.18), rx=ang)
        k = 0
        while True:
            x = -hx - ov + 0.6 + k * 1.2
            if x > hx + ov - 0.3:
                break
            b.box("RoofRib", (x, ym - 0.14 * math.sin(ang), zm + 0.14 * math.cos(ang)), (0.1, ln, 0.09), rx=ang)
            k += 1
    for sy in (-1, 1):
        b.box("Steel", (0, sy * (hy + 0.72), roof_z(hy + 0.7) + 0.0), (W + 2 * ov + 0.1, 0.22, 0.24))
        for sx in (-1, 1):
            b.cyl("Steel", (sx * (hx - 0.6), sy * (hy + 0.2), WH / 2 + 0.2), 0.08, WH - 0.4, seg=6)
    # cumeeira + ventiladores
    b.cyl("Steel", (0, 0, roof_z(0) + 0.28), 0.12, W + 1.6, axis='X', seg=6)
    for x in (-13, -4.5, 4.5, 13):
        b.cyl("Steel", (x, 0, roof_z(0) + 0.5), 0.35, 0.7, seg=8)
        b.blob("Steel", (x, 0, roof_z(0) + 1.0), (0.9, 0.9, 0.5), seg=8, rings=4)
    # ---- treliças internas ----
    for x in (-17.5, -12.5, -7.5, -2.5, 2.5, 7.5, 12.5, 17.5):
        for i in range(N):
            y0, y1 = ys[i] * 0.97, ys[i + 1] * 0.97
            if abs(y0) > hy - 0.1 and abs(y1) > hy - 0.1:
                continue
            beam(b, "Steel", (x, y0, roof_z(y0) - 0.12), (x, y1, roof_z(y1) - 0.12), 0.14, 0.2)
        b.box("Steel", (x, 0, 7.4), (0.14, D - 0.5, 0.2))
        for y in (-9, -6, -3, 0, 3, 6, 9):
            zt_ = roof_z(y) - 0.2
            b.box("Steel", (x, y, (7.4 + zt_) / 2), (0.08, 0.08, zt_ - 7.4))
    # lâmpadas
    for x in (-15, -5, 5, 15):
        for y in (-6.5, 6.5):
            zr = roof_z(y) - 0.2
            b.cyl("Dark", (x, y, (5.5 + zr) / 2), 0.03, zr - 5.5, seg=4)
            b.cyl("Dark", (x, y, 5.4), 0.55, 0.35, seg=8, r2=0.12)
            b.box("Lamp", (x, y, 5.18), (0.7, 0.7, 0.06))
    # ---- portões ----
    gx = -9
    b.box("Door", (gx, fy, 2.5), (6.0, 0.12, 5.0))
    for k in range(20):
        b.box("WallRib", (gx, fy - 0.07, 0.15 + k * 0.25), (6.0, 0.04, 0.07))
    for sx in (-1, 1):
        b.box("Steel", (gx + sx * 3.1, fy - 0.05, 2.5), (0.2, 0.3, 5.0))
    b.box("Yellow", (gx, fy - 0.1, 0.18), (6.0, 0.08, 0.28))
    b.cyl("Dark", (gx, fy - 0.3, 5.3), 0.28, 6.4, axis='X', seg=10)
    b.box("Steel", (gx, fy - 0.35, 5.7), (6.6, 0.55, 0.4))
    gx = 9
    for sx in (-1, 1):
        b.box("Steel", (gx + sx * 3.1, fy - 0.05, 2.5), (0.2, 0.3, 5.0))
        b.box("Yellow", (gx + sx * 3.1, fy - 0.2, 0.5), (0.1, 0.1, 1.0))
    b.cyl("Dark", (gx, fy - 0.3, 5.3), 0.32, 6.4, axis='X', seg=10)   # rolo enrolado
    b.box("Steel", (gx, fy - 0.35, 5.7), (6.6, 0.55, 0.4))
    b.box("Yellow", (gx, fy - 0.05, 5.0), (6.0, 0.12, 0.12))
    for gxx in (-9, 9):
        b.box("Steel", (gxx, fy - 1.3, 5.6), (6.6, 0.1, 0.1)) if False else None
        b.box("Lamp", (gxx, fy - 0.35, 6.1), (0.5, 0.15, 0.2))
    # plataforma de carga + marquise no portão aberto
    b.box("Concrete", (gx, fy - 1.2, 0.5), (6.6, 2.2, 0.6)) if False else None
    b.box("Trim", (gx, fy - 1.5, 6.3), (7.4, 3.0, 0.14))
    for sx in (-1, 1):
        beam(b, "Steel", (gx + sx * 3.5, fy - 0.1, 5.7), (gx + sx * 3.5, fy - 2.9, 6.2), 0.12, 0.12)
        b.cyl("Steel", (gx + sx * 3.5, fy - 2.9, 3.1), 0.09, 6.2, seg=6)
    for sx in (-1, 1):
        b.cyl("Yellow", (gx + sx * 2.6, fy - 3.4, 0.7), 0.14, 1.0, seg=8)
    # porta de serviço nos fundos
    pdx = 14.5
    b.box("Steel", (pdx - 1.1, by, 1.2), (0.1, 0.4, 2.4)) if False else None
    b.box("Door", (pdx + 0.75, by + 0.35, 1.2), (0.06, 1.0, 2.4), rz=math.radians(80)) if False else None
    frame_opening(b, "Trim", None, 'x', by, pdx, 2.0, 0.0, 2.4, 1, fw=0.12)
    b.box("Concrete", (pdx, by + 0.9, 0.12), (2.6, 1.6, 0.24))
    b.box("Trim", (pdx, by + 0.45, 2.75), (2.6, 0.9, 0.1))
    b.box("Lamp", (pdx + 1.0, by + 0.2, 2.2), (0.2, 0.12, 0.15))
    # ---- placa com número ----
    b.box("Trim", (0, fy - 0.12, 4.5), (4.4, 0.12, 3.8))
    b.box("Sign", (0, fy - 0.2, 4.5), (4.0, 0.06, 3.4))
    b.box("Steel", (0, fy - 0.1, 6.55), (4.8, 0.08, 0.14))
    for sx in (-1, 1):
        b.box("Steel", (sx * 2.5, fy - 0.1, 4.5), (0.1, 0.08, 3.9))
        b.box("Lamp", (sx * 1.0, fy - 0.35, 6.7), (0.5, 0.18, 0.18))
        beam(b, "Steel", (sx * 1.0, fy - 0.1, 6.7), (sx * 1.0, fy - 0.35, 6.75), 0.06, 0.06)
    # ---- escada externa até o telhado (lado +Y) ----
    n = 39; rise = 7.7 / n; run = 0.3
    sx0 = -10.0; sy0 = 15.0
    stair(b, "Steel", sx0, sy0, 0.2, 0.0, n, rise, run, 1.0, stringer="Steel")
    stair_rails(b, "Steel", sx0, sy0, 0.2, 0.0, n, rise, run, 1.0)
    for i in range(0, n, 6):
        x = sx0 + i * run + run / 2
        for sv in (-1, 1):
            b.box("Steel", (x, sy0 + sv * 0.5, (0.2 + (i + 1) * rise) / 2), (0.1, 0.1, 0.2 + (i + 1) * rise - 0.2))
    lx = sx0 + n * run
    b.box("Steel", (lx + 1.2, 14.3, 7.6), (2.4, 2.4, 0.12))
    for xx in (lx + 0.1, lx + 2.3):
        for yy in (13.2, 15.4):
            b.box("Steel", (xx, yy, 3.8), (0.12, 0.12, 7.6))
    rail(b, "Steel", (lx + 0.0, 15.4, 7.7), (lx + 2.4, 15.4, 7.7), h=1.0, step=1.2)
    rail(b, "Steel", (lx + 2.4, 15.4, 7.7), (lx + 2.4, 13.2, 7.7), h=1.0, step=1.1)
    rail(b, "Steel", (lx + 0.0, 13.2, 7.7), (lx + 2.4, 13.2, 7.7), h=1.0, step=1.2)
    # ligação ao beiral: grade de passagem + cleats no telhado
    y = 13.0
    while y > 4.5:
        yy = y; zz = roof_z(yy); sl = (roof_z(yy - 0.1) - roof_z(yy + 0.1)) / 0.2
        a_ = math.atan(-sl) if False else math.atan2(roof_z(yy + 0.1) - roof_z(yy - 0.1), 0.2)
        b.box("Steel", (lx + 1.2, yy, zz + 0.2), (1.6, 0.1, 0.08), rx=a_)
        y -= 0.7
    # ---- mezanino (fundos, esquerda) ----
    MZ = 3.4
    mx0, mx1, my0, my1 = -19.0, -3.0, 6.3, 12.2
    b.box("Steel", ((mx0 + mx1) / 2, (my0 + my1) / 2, MZ - 0.1), (mx1 - mx0, my1 - my0, 0.2))
    b.box("Wood", ((mx0 + mx1) / 2, (my0 + my1) / 2, MZ + 0.015), (mx1 - mx0 - 0.05, my1 - my0 - 0.05, 0.03))
    for x in (-18.6, -14.0, -9.0, -3.4):
        for y in (6.6, 11.9):
            b.box("Steel", (x, y, MZ / 2), (0.22, 0.22, MZ))
    for yb in (6.6, 9.2, 11.9):
        b.box("Steel", ((mx0 + mx1) / 2, yb, MZ - 0.32), (mx1 - mx0, 0.16, 0.24))
    rail(b, "Yellow", (mx0, my0, MZ + 0.1), (mx1, my0, MZ + 0.1), h=1.0, step=1.6)
    rail(b, "Yellow", (mx1, my0, MZ + 0.1), (mx1, 8.3, MZ + 0.1), h=1.0, step=1.4)
    rail(b, "Yellow", (mx1, 9.7, MZ + 0.1), (mx1, my1, MZ + 0.1), h=1.0, step=1.4)
    # escada do mezanino (desce para +X)
    sn = 17; srise = (MZ + 0.0 - FZ + 0.2) / sn
    # degrau de baixo (z=0.2) até o deck (z=3.4): ângulo 180°
    srun = 0.28
    sxs = mx1 + sn * srun
    stair(b, "Steel", sxs, 9.0, FZ, math.pi, sn, (MZ + 0.2 - FZ) / sn, srun, 1.2, stringer="Steel")
    stair_rails(b, "Yellow", sxs, 9.0, FZ, math.pi, sn, (MZ + 0.2 - FZ) / sn, srun, 1.2)
    # escritório no mezanino
    ox0, ox1 = -18.8, -13.8
    b.box("Trim", (ox0, 9.2, MZ + 1.4), (0.12, 5.0, 2.8))
    b.box("Trim", (ox1, 7.2, MZ + 1.4), (0.12, 1.8, 2.8))
    b.box("Trim", (ox1, 11.2, MZ + 1.4), (0.12, 2.0, 2.8))
    b.box("Trim", (ox1, 9.2, MZ + 2.5), (0.12, 2.2, 0.6))
    b.box("Glass", (ox1, 9.2, MZ + 1.4), (0.05, 2.0, 1.8)) if False else None
    b.box("Glass", (-16.3, 6.5, MZ + 1.6), (4.8, 0.05, 1.2))
    b.box("Trim", (-16.3, 6.5, MZ + 0.5), (4.8, 0.12, 1.0))
    b.box("Trim", (-16.3, 6.5, MZ + 2.45), (4.8, 0.12, 0.7))
    b.box("Trim", (-16.3, 9.2, MZ + 2.88), (5.2, 5.4, 0.12))
    b.box("Wood", (-17.8, 10.8, MZ + 0.4), (1.6, 0.7, 0.8))                  # armário
    b.box("Wood", (-16.8, 8.4, MZ + 0.75), (1.4, 0.7, 0.06))                 # mesa
    b.box("WoodDark", (-17.4, 8.4, MZ + 0.4), (0.06, 0.6, 0.8))
    b.box("WoodDark", (-16.2, 8.4, MZ + 0.4), (0.06, 0.6, 0.8))
    b.box("Dark", (-16.8, 8.5, MZ + 1.0), (0.5, 0.05, 0.35))
    b.box("Dark", (-16.8, 7.7, MZ + 0.5), (0.4, 0.4, 0.06))
    b.box("Lamp", (-16.3, 9.2, MZ + 2.8), (1.8, 0.4, 0.04))
    # caixas no mezanino
    crate(b, -10.0, 9.0, MZ + 0.2, (1.0, 0.8, 0.9), 0.2)
    crate(b, -9.3, 10.1, MZ + 0.2, (0.8, 0.8, 0.8), 0.5)
    crate(b, -10.2, 10.6, MZ + 0.2, (0.7, 0.7, 0.7), 0.0)
    crate(b, -6.0, 10.8, MZ + 0.2, (1.2, 1.0, 1.0), 0.1, g="Cont1")
    for k in range(3):
        barrel(b, -12.3 + k * 0.7, 11.3, MZ + 0.2, g=("Red", "Blue", "Orange")[k])
    # ---- estantes metálicas (lado +X, fundos) ----
    bw = 2.7
    for i in range(6):
        x = 4.0 + i * bw
        for dy in (-0.5, 0.5):
            b.box("Orange", (x, 11.0 + dy, 2.4), (0.1, 0.1, 4.4))
    for lv, zl in enumerate((0.5, 1.9, 3.3)):
        for dy in (-0.5, 0.5):
            b.box("Blue", (4.0 + 5 * bw / 2, 11.0 + dy, zl + FZ), (5 * bw, 0.08, 0.15))
        for i in range(5):
            x = 4.0 + i * bw + bw / 2
            pallet(b, x, 11.0, zl + FZ + 0.08)
            r = random.Random(100 + lv * 7 + i)
            for k in range(r.choice((1, 2, 2))):
                crate(b, x - 0.45 + k * 0.9 if False else x + (k - 0.5) * 0.55, 11.0, zl + FZ + 0.24, (0.5, 0.8, 0.5 + r.random() * 0.2), 0.0, g=r.choice(("Crate", "Crate", "Cont1", "Cont2", "Wood")))
    # ---- pilhas de paletes/caixas no centro e entrada ----
    for (x, y, a) in ((-2.0, -5.0, 0.0), (-2.0, -3.7, 0.0), (-0.7, -5.0, 0.0), (5.0, -6.0, 0.4), (-6, 2, 0.1), (-4.8, 2.1, -0.1)):
        pallet(b, x, y, FZ, a)
        crate(b, x, y, FZ + 0.18, (1.0, 0.9, 0.9), a)
        if (x + y) % 2 == 0:
            crate(b, x, y, FZ + 1.08, (0.8, 0.7, 0.7), a + 0.2)
    for k in range(5):
        pallet(b, 14.0 + (k % 3) * 1.3, -3.0 + (k // 3) * 1.15, FZ)
    for k in range(3):
        crate(b, 14.0 + k * 1.3, -3.0, FZ + 0.18, (1.0, 0.9, 1.0 - 0.15 * k), 0.0, g=("Crate", "Cont1", "Cont2")[k])
    for k in range(6):
        barrel(b, 16.5 + (k % 3) * 0.7, -8.5 + (k // 3) * 0.7, FZ, g=("Blue", "Red", "Orange")[k % 3])
    # contêineres pequenos
    mini_container(b, -12.0, -5.2, FZ, 0.0, "Cont1")
    mini_container(b, -12.0, -5.2, FZ + 2.6, 0.0, "Cont2")
    mini_container(b, 15.5, 4.0, FZ, math.pi / 2 + 0.1, "Cont2", L=6.0)
    mini_container(b, -3.0, -9.5, FZ, 0.0, "Cont1", L=3.0) if False else None
    forklift(b, 6.0, -2.5, 0.6)
    # linhas amarelas e faixas no piso
    for sy in (-1, 1):
        b.box("Yellow", (0, sy * 4.0, FZ + 0.025), (W - 4, 0.15, 0.02))
    for sx in (-1, 1):
        b.box("Yellow", (sx * 9.0, 0, FZ + 0.025), (0.15, 14, 0.02)) if False else None
    for gxx in (-9, 9):
        b.box("Yellow", (gxx, -10.6, FZ + 0.025), (6.4, 0.15, 0.02))
    # extintores e quadro elétrico
    for (x, y) in ((-6.0, 12.2), (3.0, 12.2), (0.0, -12.2)):
        b.cyl("Red", (x, y, 1.0), 0.1, 0.5, seg=8)
        b.box("Dark", (x, y + (0.1 if y > 0 else -0.1) * 0.0, 1.35), (0.08, 0.08, 0.1))
    b.box("Steel", (-0.6, 12.35, 1.8), (0.9, 0.12, 1.2))
    b.box("Dark", (-0.6, 12.27, 1.8), (0.7, 0.04, 0.9))
    # escadinhas para a doca (frente) e calços de roda
    for gxx in (-9, 9):
        b.box("Concrete", (gxx, fy - 1.3, 0.35), (6.6, 0.0 + 0.001, 0.0 + 0.001)) if False else None


WH_OUT = ("Wall", "Roof", "Concrete", "Door", "Trim", "Steel")
WH_BEV = ("Concrete",)


# ============================ 2. TANK ============================
TK_PAL = {"Shell": "EDEAE0", "ShellDk": "C9C5B8", "Band": "D9483B", "Concrete": "B0ABA2", "ConcDk": "8C887F",
          "Steel": "6A7681", "Yellow": "F2C230", "Dark": "2B2D33", "Sign": "F2C94C", "Pipe": "7C8791",
          "Red": "D9483B", "Blue": "3F73C8", "Gravel": "A39D90", "Lamp": "FFF2C0"}


def tank(b):
    R, H = 9.0, 12.0
    b.cyl("Gravel", (0, 0, 0.1), 15.2, 0.2, seg=32)
    b.cyl("Concrete", (0, 0, 0.3), R + 0.7, 0.4, seg=28)
    b.cyl("Shell", (0, 0, 0.5 + (H - 0.5) / 2), R, H - 0.5, seg=28)
    for z in (3.3, 6.4, 9.5):
        b.cyl("ShellDk", (0, 0, z), R + 0.07, 0.28, seg=28)
    b.cyl("Band", (0, 0, 11.0), R + 0.06, 0.7, seg=28)
    b.cyl("ShellDk", (0, 0, 0.8), R + 0.1, 0.5, seg=28)
    # teto em cúpula suave (caminhável)
    b.cyl("ShellDk", (0, 0, H + 0.6), R + 0.05, 1.2, seg=28, r2=2.6)
    b.cyl("Steel", (0, 0, H + 1.3), 1.4, 0.3, seg=12)
    b.cyl("Steel", (3.5, 2.5, H + 0.9), 0.5, 0.7, seg=8)
    b.blob("Steel", (3.5, 2.5, H + 1.35), (1.1, 1.1, 0.5), seg=8, rings=4)
    b.cyl("Steel", (-3.2, -1.5, H + 1.0), 0.14, 2.4, seg=6)
    # passarela circular no topo + guarda-corpo
    NR = 24
    for i in range(NR):
        th = 2 * math.pi * (i + 0.5) / NR
        rc = R + 0.6
        b.box("Steel", (rc * math.cos(th), rc * math.sin(th), H - 0.05), (2 * math.pi * rc / NR + 0.08, 1.2, 0.1), rz=th + math.pi / 2)
    ro = R + 1.15
    pts = []
    for i in range(NR):
        th = 2 * math.pi * i / NR
        pts.append((ro * math.cos(th), ro * math.sin(th)))
    for i in range(NR):
        x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % NR]
        th = 2 * math.pi * i / NR
        # abertura onde a escada chega (graus perto de 8°)
        d = abs(((math.degrees(th) - 8 + 180) % 360) - 180)
        b.box("Yellow", (x0, y0, H + 0.5), (0.07, 0.07, 1.0))
        if d > 10:
            beam(b, "Yellow", (x0, y0, H + 1.0), (x1, y1, H + 1.0), 0.07, 0.07)
            beam(b, "Yellow", (x0, y0, H + 0.5), (x1, y1, H + 0.5), 0.05, 0.05)
    # ---- escada em espiral ----
    n = 52; z0 = 0.4; rise = (H - z0) / n
    rcs = R + 0.8; run = 0.55
    dth = run / rcs
    th0 = math.radians(-162)
    ro_s = R + 1.4
    prev = None
    for i in range(n):
        th = th0 + i * dth
        z = z0 + (i + 1) * rise
        b.box("Steel", (rcs * math.cos(th), rcs * math.sin(th), z - 0.05), (0.6, 1.2, 0.1), rz=th + math.pi / 2)
        b.box("Pipe", (ro_s * math.cos(th), ro_s * math.sin(th), z - 0.2), (0.6, 0.06, 0.22), rz=th + math.pi / 2)
        if i % 4 == 0:
            b.box("Yellow", (ro_s * math.cos(th), ro_s * math.sin(th), z + 0.5), (0.07, 0.07, 1.0))
            if prev is not None:
                (pth, pz) = prev
                A = (ro_s * math.cos(pth), ro_s * math.sin(pth), pz + 1.0)
                B_ = (ro_s * math.cos(th), ro_s * math.sin(th), z + 1.0)
                beam(b, "Yellow", A, B_, 0.07, 0.07)
                beam(b, "Yellow", (A[0], A[1], A[2] - 0.5), (B_[0], B_[1], B_[2] - 0.5), 0.05, 0.05)
            prev = (th, z)
        if i % 9 == 4:
            b.box("Steel", ((ro_s - 0.2) * math.cos(th), (ro_s - 0.2) * math.sin(th), z / 2), (0.16, 0.16, z))
    # ---- placa ----
    b.box("ShellDk", (0, -R + 0.15, 8.2), (4.5, 0.6, 2.9))
    b.box("Sign", (0, -R - 0.17, 8.2), (4.1, 0.06, 2.5))
    # ---- dique de contenção ----
    NW = 40
    for i in range(NW):
        th = 2 * math.pi * (i + 0.5) / NW
        if abs(math.degrees(th) - 270) < 10:   # abertura na frente
            continue
        rc = 14.2
        b.box("Concrete", (rc * math.cos(th), rc * math.sin(th), 0.8), (2 * math.pi * rc / NW + 0.06, 0.5, 1.2), rz=th + math.pi / 2)
        b.box("ConcDk", (rc * math.cos(th), rc * math.sin(th), 1.45), (2 * math.pi * rc / NW + 0.1, 0.7, 0.14), rz=th + math.pi / 2)
    for sx in (-1, 1):  # degraus de passagem do dique
        for k in range(3):
            b.box("Concrete", (sx * 1.3, -14.2 - 0.0, 0.3 + k * 0.0), (0.1, 0.1, 0.1)) if False else None
    for k in range(3):
        b.box("Concrete", (0, -14.2 + (k - 1) * 0.0, 0.35), (2.2 + 0.0, 1.0, 0.3)) if False else None
    # tubulação
    for (ax, sgn, z) in (('X', 1, 1.1), ('Y', 1, 1.1)):
        L = 15.4 - R
        c = R + L / 2 - 0.1
        if ax == 'X':
            b.cyl("Pipe", (c, 0, z), 0.3, L, axis='X', seg=8)
            b.cyl("Pipe", (14.4, 0, z / 2), 0.3, z, seg=8)
        else:
            b.cyl("Pipe", (0, c, z), 0.3, L, axis='Y', seg=8)
        for k in range(3):
            if ax == 'X':
                b.cyl("Steel", (R + 0.8 + k * 1.8, 0, z), 0.36, 0.16, axis='X', seg=8)
            else:
                b.cyl("Steel", (0, R + 0.8 + k * 1.8, z), 0.36, 0.16, axis='Y', seg=8)
    b.cyl("Pipe", (11.3, 0, 1.6), 0.08, 1.0, seg=6)
    b.cyl("Red", (11.3, 0, 2.15), 0.35, 0.07, seg=10)
    b.cyl("Pipe", (0, 11.3, 1.6), 0.08, 1.0, seg=6)
    b.cyl("Blue", (0, 11.3, 2.15), 0.35, 0.07, seg=10)
    # casa de bombas
    b.box("ConcDk", (-11.2, 5.5, 1.3), (3.4, 2.6, 2.2))
    b.box("Steel", (-11.2, 5.5, 2.5), (3.7, 2.9, 0.2))
    b.box("Dark", (-9.45, 5.5, 1.0), (0.06, 1.0, 1.8)) if False else None
    b.box("Dark", (-11.2, 4.15, 1.0), (1.0, 0.06, 1.8))
    b.cyl("Pipe", (-9.3, 5.5, 1.2), 0.25, 3.0, axis='X', seg=8) if False else None
    for i in range(3):
        b.cyl("Pipe", (-8.2 + i * 0.0, 4.4 + i * 0.6, 0.9), 0.2, 2.0, axis='X', seg=8) if False else None
    # postes de luz e extintor
    for (x, y) in ((11, -9), (-11, -9), (12, 8)):
        b.cyl("Steel", (x, y, 2.5), 0.08, 5.0, seg=6)
        b.box("Dark", (x, y - 0.4, 5.0), (0.5, 0.9, 0.1))
        b.box("Lamp", (x, y - 0.4, 4.93), (0.4, 0.7, 0.05))
    b.cyl("Red", (-4.4, -9.3, 1.0), 0.0 + 0.001, 0.001, seg=3) if False else None


TK_OUT = ("Shell", "ShellDk", "Concrete", "Band", "ConcDk")
TK_BEV = ()


# ============================ 3. PIER ============================
PR_PAL = {"Plank": "B98A55", "PlankDk": "8A6240", "Wood": "7A5535", "Concrete": "B4AFA6", "ConcDk": "8C887F",
          "Steel": "5E6B77", "Dark": "2B2D33", "Yellow": "F2C230", "Red": "D94A3D", "Rope": "D8C7A0",
          "Lamp": "FFF2C0", "Blue": "3F73C8", "Crate": "D1A56A", "White": "F4F2EA", "Green": "3FA66B"}


def pier(b):
    L, Wd, DK = 40.0, 8.0, 1.0
    b.box("Plank", (0, 0, DK - 0.15), (L, Wd, 0.3))
    for i in range(int(Wd / 0.5) + 1):
        b.box("PlankDk", (0, -Wd / 2 + 0.25 + i * 0.5 - 0.25 if False else -3.75 + i * 0.5, DK + 0.004), (L, 0.03, 0.012))
    r = random.Random(3)
    for i in range(-18, 19, 2):
        for j in range(int(Wd / 0.5)):
            if r.random() < 0.4:
                b.box("PlankDk", (i + r.uniform(-0.8, 0.8), -3.75 + j * 0.5 + 0.25, DK + 0.004), (0.03, 0.5, 0.012))
    for sy in (-1, 1):
        b.box("Concrete", (0, sy * 3.85, DK + 0.15), (L, 0.3, 0.6))
        b.box("ConcDk", (0, sy * 3.85, DK + 0.47), (L, 0.36, 0.06))
        b.box("Concrete", (0, sy * 3.85, 0.5), (L, 0.4, 0.5))
    b.box("Concrete", (L / 2 - 0.15, 0, DK + 0.15), (0.3, Wd, 0.6))
    for y in (-3.0, 0, 3.0):
        b.box("Wood", (0, y, 0.45), (L, 0.3, 0.4))
    # estacas e contraventamentos
    for x in range(-18, 19, 4):
        for y in (-3.4, 0.0, 3.4):
            b.cyl("Concrete" if y else "Wood", (x, y, -0.1), 0.24, 1.7, seg=8)
        b.box("Wood", (x, 0, 0.1), (0.25, Wd - 0.4, 0.25))
    for sy in (-1, 1):
        for x in range(-18, 18, 4):
            beam(b, "Wood", (x, sy * 3.45, -0.7), (x + 4, sy * 3.45, 0.55), 0.18, 0.18)
            beam(b, "Wood", (x + 4, sy * 3.45, -0.7), (x, sy * 3.45, 0.55), 0.18, 0.18)
    # cabeços
    for x in (-15, -5, 5, 15):
        for sy in (-1, 1):
            y = sy * 3.35
            b.box("Dark", (x, y, DK + 0.03), (0.7, 0.7, 0.06))
            b.cyl("Dark", (x, y, DK + 0.3), 0.19, 0.5, seg=8)
            b.cyl("Dark", (x, y, DK + 0.58), 0.3, 0.16, seg=8)
            b.cyl("Yellow", (x, y, DK + 0.67), 0.31, 0.03, seg=8)
    # defensas de pneu
    for x in range(-16, 17, 4):
        for sy in (-1, 1):
            y = sy * (Wd / 2 + 0.28)
            b.cyl("Dark", (x, y, 0.85), 0.42, 0.32, axis='Y', seg=10)
            b.cyl("Steel", (x, y + sy * 0.0, 0.85), 0.17, 0.34, axis='Y', seg=8)
            b.box("Steel", (x, sy * (Wd / 2 + 0.1), 1.2), (0.04, 0.04, 0.5))
    for sy in (-1, 1):   # defensa contínua de madeira
        b.box("Wood", (0, sy * (Wd / 2 + 0.07), 0.35), (L, 0.14, 0.2))
    # postes de luz
    for (x, y, sg) in ((-14, 3.55, -1), (-4, 3.55, -1), (6, 3.55, -1), (16, 3.55, -1), (-9, -3.55, 1), (1, -3.55, 1), (11, -3.55, 1)):
        b.box("Steel", (x, y, DK + 0.1), (0.4, 0.4, 0.2))
        b.cyl("Steel", (x, y, DK + 2.4), 0.07, 4.4, seg=6)
        beam(b, "Steel", (x, y, DK + 4.3), (x, y + sg * 0.8, DK + 4.6), 0.07, 0.07)
        b.box("Dark", (x, y + sg * 0.85, DK + 4.62), (0.6, 0.35, 0.1))
        b.box("Lamp", (x, y + sg * 0.85, DK + 4.55), (0.5, 0.26, 0.05))
    # farol de sinalização na ponta
    b.cyl("Steel", (L / 2 - 0.9, 0, DK + 1.3), 0.08, 2.6, seg=6)
    b.cyl("Red", (L / 2 - 0.9, 0, DK + 2.8), 0.22, 0.35, seg=8)
    b.cyl("Dark", (L / 2 - 0.9, 0, DK + 3.05), 0.26, 0.08, seg=8)
    # boia salva-vidas
    b.box("Wood", (0.0, 3.2, DK + 0.8), (0.1, 0.1, 1.6))
    b.box("Wood", (0.0, 3.1, DK + 1.5), (0.8, 0.08, 0.1))
    b.cyl("Red", (0.0, 3.0, DK + 1.2), 0.36, 0.1, axis='Y', seg=12)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        b.box("White", (0.3 * math.cos(a), 2.95, DK + 1.2 + 0.3 * math.sin(a)), (0.14, 0.12, 0.14), ry=a)
    # escada de marinheiro
    for sx in (-0.25, 0.25):
        b.box("Steel", (10 + sx, -4.15, -0.2), (0.05, 0.05, 2.6))
    for k in range(7):
        b.box("Steel", (10, -4.15, -1.0 + k * 0.38), (0.5, 0.04, 0.04))
    # rampa do lado da terra
    beam(b, "Concrete", (-L / 2 - 3.5, 0, 0.2), (-L / 2 + 0.0, 0, DK - 0.05), 7.0, 0.3) if False else None
    b.box("Concrete", (-L / 2 - 1.6, 0, 0.55), (3.4, Wd - 0.4, 0.2), ry=math.radians(-8))
    b.box("Concrete", (-L / 2 - 1.6, 0, 0.1), (3.4, Wd - 0.4, 0.2))
    # carga e utilidades
    for (x, y, s, a) in ((-11.0, -2.5, (1.0, 0.9, 0.8), 0.1), (-9.7, -2.6, (0.8, 0.8, 0.7), 0.3), (-10.5, -2.4, (0.7, 0.7, 0.6), 0.0)):
        pass
    crate(b, -11.0, -2.5, DK, (1.0, 0.9, 0.8), 0.1, g="Crate", band="PlankDk")
    crate(b, -9.7, -2.6, DK, (0.8, 0.8, 0.7), 0.3, g="Crate", band="PlankDk")
    crate(b, -10.6, -2.5, DK + 0.8, (0.7, 0.7, 0.6), 0.0, g="Blue", band="Steel")
    for (x, y) in ((8.0, 2.8), (17.0, -2.8), (-2.0, -3.0)):
        b.cyl("Rope", (x, y, DK + 0.12), 0.38, 0.24, seg=10)
        b.cyl("PlankDk", (x, y, DK + 0.12), 0.15, 0.26, seg=8)
    for k in range(3):
        b.cyl("Blue", (3.0 + k * 0.5, -3.0, DK + 0.18), 0.2, 0.36, seg=8, r2=0.16)
    b.blob("Rope", (13.0, 2.7, DK + 0.25), (1.4, 0.9, 0.5), seg=8, rings=4)
    # banco
    b.box("Plank", (-3.0, 3.1, DK + 0.45), (1.8, 0.4, 0.08))
    b.box("Plank", (-3.0, 3.32, DK + 0.75), (1.8, 0.06, 0.3))
    for sx in (-0.8, 0.8):
        b.box("Wood", (-3.0 + sx, 3.1, DK + 0.22), (0.1, 0.4, 0.45))
    # corrente de proteção na ponta (postes + corda)
    for y in (-3.6, -1.2, 1.2, 3.6):
        b.cyl("Wood", (L / 2 - 0.3, y, DK + 0.6), 0.07, 1.2, seg=6)
    for y0, y1 in ((-3.6, -1.2), (-1.2, 1.2), (1.2, 3.6)):
        beam(b, "Rope", (L / 2 - 0.3, y0, DK + 1.0), (L / 2 - 0.3, y1, DK + 0.95), 0.04, 0.04)


PR_OUT = ("Plank", "Concrete", "Wood")
PR_BEV = ("Concrete",)


# ============================ 4. CRANE ============================
CR_PAL = {"Frame": "D9583B", "Steel": "7C8791", "Dark": "2B2D33", "Yellow": "F2C230", "White": "F4F2EA",
          "Glass": "9FD3E6", "Lamp": "FFF2C0", "Red": "E23B3B", "Concrete": "B4AFA6", "Cont": "4A82C2",
          "Cable": "3A3D44", "Rail": "5E6B77"}


def crane(b):
    GZ = 0.35
    b.box("Concrete", (0, 0, 0.1), (24, 34, 0.2))
    for sx in (-1, 1):
        b.box("Rail", (sx * 7, 0, 0.26), (0.3, 34, 0.12))
        for k in range(17):
            b.box("Dark", (sx * 7, -16 + k * 2.0, 0.21), (0.9, 0.2, 0.04))
    LEG_Z = 16.0
    legs = [(sx * 7, sy * 4.5) for sx in (-1, 1) for sy in (-1, 1)]
    for (x, y) in legs:
        b.box("Frame", (x, y, GZ + 0.2 + (LEG_Z - GZ) / 2), (0.9, 0.9, LEG_Z - GZ))
        b.box("Dark", (x, y, 0.55), (1.5, 1.8, 0.5))
        for sy in (-1, 1):
            b.cyl("Dark", (x, y + sy * 0.6, 0.38), 0.3, 0.3, axis='X', seg=10)
        for k in range(4):   # faixas de segurança
            b.box("Yellow" if k % 2 == 0 else "Dark", (x, y, 0.8 + k * 0.5 + 0.25), (0.96, 0.96, 0.25))
    for sx in (-1, 1):
        x = sx * 7
        b.box("Frame", (x, 0, 1.1), (0.8, 10, 0.7))
        b.box("Frame", (x, 0, 15.6), (0.9, 10, 1.1))
        b.box("Frame", (x, 0, 7.5), (0.5, 9.2, 0.4))
        beam(b, "Steel", (x, -4.5, 1.4), (x, 4.5, 15.2), 0.3, 0.3)
        beam(b, "Steel", (x, 4.5, 1.4), (x, -4.5, 15.2), 0.3, 0.3)
    for y in (-4.5, 4.5):
        b.box("Steel", (0, y, 3.2), (13.2, 0.4, 0.4))
        beam(b, "Steel", (-7, y, 3.0), (7, y, 15.2), 0.26, 0.26) if False else None
    # viga-caminho (treliça)
    GY0, GY1 = 16.6, 19.0
    for sy in (-1, 1):
        beam(b, "Frame", (-17, sy * 0.9, GY1), (17, sy * 0.9, GY1), 0.3, 0.3)
        beam(b, "Frame", (-17, sy * 0.9, GY0), (17, sy * 0.9, GY0), 0.3, 0.3)
        for i in range(17):
            x0 = -17 + i * 2.0
            beam(b, "Steel", (x0, sy * 0.9, GY0 if i % 2 == 0 else GY1), (x0 + 2.0, sy * 0.9, GY1 if i % 2 == 0 else GY0), 0.16, 0.16)
            b.box("Frame", (x0, sy * 0.9, (GY0 + GY1) / 2), (0.14, 0.14, GY1 - GY0))
    for i in range(18):
        b.box("Frame", (-17 + i * 2.0, 0, GY1), (0.14, 1.8, 0.14))
        b.box("Frame", (-17 + i * 2.0, 0, GY0), (0.14, 1.8, 0.14))
    b.box("Steel", (0, 0, GY1 + 0.12), (34, 0.45, 0.14))          # trilho do carrinho
    # passarelas e guarda-corpo
    for sy in (-1, 1):
        b.box("Steel", (0, sy * 1.35, GY1 + 0.05), (34, 0.6, 0.06))
        rail(b, "Yellow", (-17, sy * 1.65, GY1 + 0.08), (17, sy * 1.65, GY1 + 0.08), h=1.0, step=2.0)
    # carrinho + cabine + cabos + container
    TX = 3.5
    b.box("Dark", (TX, 0, GY1 + 0.7), (2.6, 2.4, 0.9))
    b.box("Frame", (TX, 0, GY1 + 1.3), (2.2, 2.0, 0.4))
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.cyl("Dark", (TX + sx * 1.0, sy * 0.45, GY1 + 0.3), 0.2, 0.25, axis='Y', seg=8) if False else None
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.cyl("Cable", (TX + sx * 1.1, sy * 0.9, (GY1 + 7.0) / 2), 0.04, GY1 - 7.0 - 0.3, seg=4)
    b.box("Dark", (TX, 0, 6.8), (3.2, 6.6, 0.4))
    for sy in (-1, 1):
        b.box("Steel", (TX, sy * 3.1, 6.45), (3.2, 0.3, 0.3))
    # contêiner pendurado
    b.box("Cont", (TX, 0, 5.3), (2.4, 6.0, 2.6))
    for k in range(14):
        for sx in (-1, 1):
            b.box("Steel", (TX + sx * 1.22, -2.75 + k * 0.42, 5.3), (0.06, 0.1, 2.3))
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box("Dark", (TX + sx * 1.1, sy * 2.9, 6.55), (0.28, 0.28, 0.22))
    # cabine do operador pendurada
    CXC = -6.0
    b.box("Steel", (CXC, 0, GY0 - 0.35), (2.6, 2.0, 0.2))
    b.box("Frame", (CXC, 0, GY0 - 1.5), (2.2, 2.0, 2.1))
    b.box("Glass", (CXC, -1.03, GY0 - 1.3), (1.8, 0.05, 1.3))
    b.box("Glass", (CXC - 1.13, 0, GY0 - 1.3), (0.05, 1.6, 1.3))
    b.box("Glass", (CXC + 1.13, 0, GY0 - 1.3), (0.05, 1.6, 1.3))
    b.box("Dark", (CXC, 0, GY0 - 2.62), (2.3, 2.1, 0.12))
    b.box("White", (CXC, 0, GY0 - 0.45), (2.4, 2.2, 0.12))
    for k in range(3):
        b.box("Lamp", (CXC - 0.7 + k * 0.7, -1.1, GY0 - 0.5), (0.3, 0.1, 0.12))
    # casa de máquinas
    b.box("Frame", (-13.5, 0, GY1 + 1.3), (4.0, 2.4, 2.2))
    b.box("White", (-13.5, 0, GY1 + 2.45), (4.2, 2.6, 0.14))
    for k in range(5):
        b.box("Dark", (-14.8 + k * 0.6, -1.23, GY1 + 1.3), (0.35, 0.05, 1.2))
    b.cyl("Steel", (-12.0, 0.4, GY1 + 2.9), 0.25, 0.8, seg=8)
    # mastro, estais e luzes
    TOP = 25.0
    for sy in (-1, 1):
        beam(b, "Frame", (0, sy * 0.9, GY1), (0, 0, TOP - 0.8), 0.4, 0.4)
    for sx in (-1, 1):
        beam(b, "Steel", (sx * 17, 0, GY1), (0, 0, TOP - 0.3), 0.14, 0.14)
        beam(b, "Steel", (sx * 9, 0, GY1), (0, 0, TOP - 1.5), 0.1, 0.1) if False else None
    b.box("Frame", (0, 0, TOP - 0.4), (1.4, 1.4, 0.8))
    b.cyl("Steel", (0, 0, TOP + 0.9), 0.06, 1.6, seg=4)
    b.cyl("Red", (0, 0, TOP + 0.2), 0.3, 0.4, seg=8)
    for sx in (-1, 1):
        b.cyl("Red", (sx * 17, 0, GY1 + 0.5), 0.2, 0.3, seg=6)
        b.box("Lamp", (sx * 15.5, 0, GY0 - 0.3), (0.7, 0.4, 0.12))
    for (x, y) in ((-7, 4.5), (7, 4.5)):
        b.box("Lamp", (x, y, 15.0), (0.6, 0.25, 0.14))
    # escadas de marinheiro nas pernas frontais
    for x in (-7, 7):
        for sx in (-0.25, 0.25):
            b.box("Steel", (x + sx, -5.0, GZ + 0.2 + 8.0), (0.05, 0.05, 15.6))
        z = 0.8
        while z < 15.6:
            b.box("Steel", (x, -5.0, z), (0.5, 0.05, 0.05))
            z += 0.4
        for k in range(3):
            for sx in (-0.38, 0.38):
                b.box("Steel", (x + sx, -5.05, 5 + k * 3.0), (0.04, 0.04, 0.0 + 0.001)) if False else None
        b.box("Steel", (x, -4.9, 15.2), (0.9, 0.9, 0.08)) if False else None
    # luzes de trabalho nas pernas
    for (x, y) in legs:
        b.box("Lamp", (x + (0.5 if x > 0 else -0.5), y, 9.0), (0.1, 0.4, 0.14))
    # cabos de força e carretel
    b.cyl("Dark", (7.0, 6.0, 0.55), 0.55, 0.7, axis='Y', seg=10)
    b.cyl("Cable", (7.0, 6.0, 0.55), 0.3, 0.72, axis='Y', seg=8)


CR_OUT = ("Frame", "Concrete", "Cont", "Dark")
CR_BEV = ()


# ============================ 5. LIGHTHOUSE ============================
LH_PAL = {"White": "F4F2EA", "Red": "D9483B", "Concrete": "B4AFA6", "ConcDk": "8F8B83", "Steel": "5E6B77",
          "Dark": "2B2D33", "Glass": "BFE6F2", "Lamp": "FFF2C0", "Sign": "2F5FA8", "Wood": "7A5535", "Yellow": "F2C230",
          "Rock": "7A7A78"}


def lighthouse(b):
    # quebra-mar
    b.rprism("Concrete", (0, 0, 0.6), 17.0, 8.5, 1.2, r=1.6, seg=4)
    b.rprism("ConcDk", (0, 0, 0.12), 18.0, 9.4, 0.24, r=1.9, seg=4)
    r = random.Random(7)
    for i in range(18):
        a = 2 * math.pi * i / 18 + r.uniform(-0.1, 0.1)
        x = 9.3 * math.cos(a); y = 5.0 * math.sin(a)
        b.box("ConcDk", (x, y, 0.5 + r.uniform(0, 0.3)), (1.3 + r.uniform(0, 0.5), 1.3, 1.1), rz=r.uniform(0, 1.5), rx=r.uniform(-0.2, 0.2))
    for i in range(12):
        a = 2 * math.pi * i / 12 + 0.2
        lump(b, "Rock", (10.5 * math.cos(a), 5.8 * math.sin(a), 0.1), (1.6, 1.4, 0.8), seg=7, rings=4, jit=0.2, seed=i)
    b.box("Concrete", (0, 3.9, 1.5), (14.0, 0.4, 0.6))       # parapeito (mar)
    b.cyl("Concrete", (0, 0, 1.45), 3.9, 0.5, seg=16)
    # torre
    z0, z1 = 1.7, 12.5
    def rt(z):
        return 2.5 - 0.85 * (z - z0) / (z1 - z0)
    cols = ("White", "Red", "White", "Red")
    for k in range(4):
        za = z0 + (z1 - z0) * k / 4; zb = z0 + (z1 - z0) * (k + 1) / 4
        b.cyl(cols[k], (0, 0, (za + zb) / 2), rt(za), zb - za, seg=14, r2=rt(zb))
    b.cyl("Red", (0, 0, z0 + 0.15), 2.7, 0.3, seg=14)
    # porta e janelas
    b.box("Dark", (0, -2.45, z0 + 1.0), (1.1, 0.4, 2.0))
    b.box("White", (0, -2.5, z0 + 2.15), (1.5, 0.45, 0.2))
    for sx in (-1, 1):
        b.box("White", (sx * 0.65, -2.5, z0 + 1.1), (0.15, 0.45, 2.2))
    for (th, z) in ((0.6, 5.0), (2.4, 8.0), (4.0, 3.5), (5.4, 10.4)):
        rr = rt(z)
        b.box("Dark", (rr * math.cos(th), rr * math.sin(th), z), (0.32, 0.12, 0.7), rz=th + math.pi / 2)
    # galeria
    b.cyl("White", (0, 0, 12.4), 3.15, 0.3, seg=16)
    b.cyl("Red", (0, 0, 12.65), 3.0, 0.12, seg=16)
    b.cyl("Steel", (0, 0, 12.2), 2.2, 0.35, seg=14, r2=1.7) if False else None
    NP = 20
    gp = []
    for i in range(NP):
        th = 2 * math.pi * i / NP
        gp.append((2.9 * math.cos(th), 2.9 * math.sin(th)))
    for i in range(NP):
        th = 2 * math.pi * i / NP
        d = abs(((math.degrees(th) + 30 + 180) % 360) - 180)
        b.box("White", (*gp[i], 13.1), (0.07, 0.07, 1.0))
        if d > 14:
            x1, y1 = gp[(i + 1) % NP]
            beam(b, "White", (gp[i][0], gp[i][1], 13.6), (x1, y1, 13.6), 0.07, 0.07)
            beam(b, "White", (gp[i][0], gp[i][1], 13.1), (x1, y1, 13.1), 0.05, 0.05)
    # lanterna
    b.cyl("Glass", (0, 0, 13.55), 1.35, 1.4, seg=12)
    for k in range(6):
        th = 2 * math.pi * k / 6
        b.box("Steel", (1.38 * math.cos(th), 1.38 * math.sin(th), 13.55), (0.1, 0.1, 1.4), rz=th)
    b.cyl("Steel", (0, 0, 12.8), 1.45, 0.15, seg=12)
    b.cyl("Steel", (0, 0, 14.3), 1.5, 0.15, seg=12)
    b.blob("Lamp", (0, 0, 13.55), (0.8, 0.8, 0.8), seg=8, rings=5)
    b.cyl("Red", (0, 0, 14.85), 1.7, 1.0, seg=12, r2=0.25)
    b.blob("Red", (0, 0, 15.45), (0.4, 0.4, 0.4), seg=6, rings=4)
    b.cyl("Steel", (0, 0, 15.9), 0.04, 0.8, seg=4)
    # escada em espiral externa
    n = 56; zs = z0 + 0.0; zt = 12.6
    rise = (zt - zs) / n
    dth = 2 * math.pi * 1.02 / n
    th0 = math.radians(-30)
    prev = None
    for i in range(n):
        th = th0 + i * dth
        z = zs + (i + 1) * rise
        rc = rt(z) + 0.62
        ro = rc + 0.62
        b.box("Steel", (rc * math.cos(th), rc * math.sin(th), z - 0.05), (0.44, 1.05, 0.1), rz=th + math.pi / 2)
        if i % 3 == 0:
            b.box("White", (ro * math.cos(th), ro * math.sin(th), z + 0.5), (0.06, 0.06, 1.0))
            if prev is not None:
                pth, pz, pro = prev
                A = (pro * math.cos(pth), pro * math.sin(pth), pz + 1.0)
                B_ = (ro * math.cos(th), ro * math.sin(th), z + 1.0)
                beam(b, "White", A, B_, 0.06, 0.06)
                beam(b, "White", (A[0], A[1], A[2] - 0.5), (B_[0], B_[1], B_[2] - 0.5), 0.045, 0.045)
            prev = (th, z, ro)
        if i % 7 == 3 and z > zs + 0.8:
            b.box("Steel", (ro * math.cos(th), ro * math.sin(th), (zs + z) / 2 - 0.05), (0.12, 0.12, z - zs - 0.1))
    # placa
    for sx in (-1, 1):
        b.box("Wood", (-5.8 + sx * 1.2, -2.8, 2.3), (0.14, 0.14, 1.3))
    b.box("Wood", (-5.8, -2.8, 3.05), (3.0, 0.1, 0.12)) if False else None
    b.box("White", (-5.8, -2.84, 3.05), (3.1, 0.1, 1.15))
    b.box("Sign", (-5.8, -2.9, 3.05), (2.9, 0.06, 0.95))
    # luzes e cabeços
    for x in (-7.5, 7.5):
        b.cyl("Steel", (x, -3.2, 3.0), 0.07, 3.0, seg=6)
        b.box("Dark", (x, -3.2, 4.55), (0.4, 0.4, 0.1))
        b.box("Lamp", (x, -3.2, 4.45), (0.3, 0.3, 0.06))
    for x in (-3.5, 3.5, 6.0):
        b.cyl("Dark", (x, -3.0, 1.75), 0.2, 0.5, seg=8)
        b.cyl("Dark", (x, -3.0, 2.05), 0.28, 0.14, seg=8)
    b.box("Yellow", (7.0, -2.2, 1.22), (3.0, 0.2, 0.03))


LH_OUT = ("White", "Red", "Concrete", "ConcDk")
LH_BEV = ()


# ============================ 6. CONTAINER ============================
CT_PAL = {"Body": "D8DCD5", "BodyDk": "BCC2BA", "Dark": "46494F", "Metal": "8A9097", "Sign": "F4F1E6", "Floor": "8A6A45"}


def container(b):
    L, Wd, H = 12.0, 2.4, 2.6
    y0 = -L / 2
    b.box("Body", (0, 0, 0.3 + (H - 0.3) / 2 + 0.0), (Wd - 0.1, L - 0.1, H - 0.3))
    b.box("Dark", (0, 0, 0.17), (Wd - 0.15, L - 0.2, 0.34))                         # base
    b.box("BodyDk", (0, 0, H - 0.05), (Wd, L, 0.12))                               # teto
    n = int((L - 0.5) / 0.3)
    for sx in (-1, 1):
        b.box("Metal", (sx * (Wd / 2 - 0.03), 0, 0.42), (0.1, L - 0.4, 0.1))   # longarina inferior
        b.box("Metal", (sx * (Wd / 2 - 0.03), 0, H - 0.1), (0.12, L - 0.3, 0.12))   # longarina superior
        for i in range(n):
            y = y0 + 0.5 + i * 0.3
            b.box("BodyDk", (sx * (Wd / 2 - 0.0), y + 0.0, (0.5 + H - 0.2) / 2), (0.06, 0.14, H - 0.7))
        for fy in (-2.0, 2.0):   # bolsas de empilhadeira
            b.box("Dark", (sx * (Wd / 2 + 0.01), fy, 0.34), (0.05, 0.4, 0.14))
    n2 = int((L - 0.5) / 0.5)
    for i in range(n2):
        b.box("BodyDk", (0, y0 + 0.5 + i * 0.5, H + 0.0), (Wd - 0.2, 0.15, 0.05))
    # cantoneiras
    for sx in (-1, 1):
        for sy in (-1, 1):
            for z in (0.16, H - 0.12):
                b.box("Dark", (sx * (Wd / 2 - 0.1), sy * (L / 2 - 0.1), z), (0.24, 0.24, 0.24))
    # portas (extremidade -Y)
    fy = y0
    b.box("Dark", (0, fy + 0.02, (0.3 + H - 0.14) / 2), (Wd - 0.12, 0.08, H - 0.44))    # quadro
    for sx in (-1, 1):
        cx = sx * 0.55
        b.box("Body", (cx, fy - 0.05, (0.34 + H - 0.2) / 2), (1.06, 0.08, H - 0.6))
        for k in range(5):
            b.box("BodyDk", (cx - 0.4 + k * 0.2, fy - 0.1, (0.34 + H - 0.2) / 2), (0.1, 0.05, H - 0.8))
        for z in (0.55, 1.2, 1.9, 2.3):
            b.box("Dark", (cx, fy - 0.12, z), (1.0, 0.03, 0.04))
        # hastes de travamento
        for hx in (cx - 0.42, cx + 0.42):
            b.cyl("Metal", (hx, fy - 0.15, (0.35 + H - 0.3) / 2), 0.025, H - 0.6, seg=5)
            b.box("Dark", (hx, fy - 0.15, 0.45), (0.1, 0.06, 0.08))
            b.box("Dark", (hx, fy - 0.15, H - 0.38), (0.1, 0.06, 0.08))
        b.box("Metal", (cx - sx * 0.3, fy - 0.2, 1.2), (0.12, 0.08, 0.35)) if False else None
        b.box("Metal", (sx * 0.2, fy - 0.22, 1.15), (0.06, 0.06, 0.5))
        b.box("Dark", (sx * 0.2, fy - 0.25, 1.4), (0.14, 0.04, 0.05))
        for z in (0.7, 1.7):    # dobradiças
            b.cyl("Dark", (sx * (Wd / 2 - 0.1), fy - 0.04, z), 0.045, 0.3, seg=5)
    b.box("Dark", (0, fy - 0.03, 0.15), (Wd - 0.12, 0.06, 0.22)) if False else None
    b.box("Sign", (0.55, fy - 0.12, 2.15), (0.8, 0.02, 0.3))
    b.box("Metal", (-0.55, fy - 0.12, 0.62), (0.3, 0.02, 0.18))


CT_OUT = ("Body", "BodyDk", "Dark")
CT_BEV = ()


# ============================ 7. TUNNEL ============================
TN_PAL = {"Concrete": "BDB9AF", "ConcDk": "9A968D", "Trim": "DAD6CC", "Lining": "6E727A", "Dark": "1F2026",
          "Asphalt": "4A4C52", "White": "F4F2EA", "Yellow": "F2C230", "Lamp": "FFF2C0", "Steel": "8A9097",
          "Sign": "2F8F5B", "Grass": "6FA84E", "Rock": "8A8578", "Bark": "6B4A3A", "Pine": "3E7A4A",
          "Red": "D94A3D", "Green": "3FA66B", "Curb": "A8A39A"}


def tunnel(b):
    R, SPR, TL, FT = 6.4, 3.2, 30.0, 1.2
    FH = 13.0
    r = random.Random(21)

    def hill_top(x, y):
        zt = 13.0 + 8.0 * max(0.0, y) / 36.0
        ax = abs(x)
        if ax <= 11:
            return zt
        return max(0.0, zt * (24 - ax) / 13.0)
    # terreno e pista
    b.box("Grass", (0, 2, 0.07), (64, 68, 0.14))
    b.box("Asphalt", (0, 2, 0.1), (10, 58, 0.2))
    for sx in (-1, 1):
        b.box("Curb", (sx * 5.5, 2, 0.25), (1.0, 58, 0.5))
        b.box("White", (sx * 4.75, 2, 0.205), (0.14, 58, 0.02))
    y = -26.0
    while y < 29:
        b.box("White", (0, y + 1.5, 0.205), (0.16, 3.0, 0.02))
        y += 6.0
    for sx in (-1, 1):   # acostamento fora do túnel
        b.box("Concrete", (sx * 8.0, -14.5, 0.1), (4.0, 27, 0.2))
    # morro
    XO = 6.9
    hexa(b, "Grass", [(-24, 0, 0), (-XO, 0, 0), (-XO, 0, 13), (-11, 0, 13), (-24, 36, 0), (-XO, 36, 0), (-XO, 36, 21), (-11, 36, 21)])
    hexa(b, "Grass", [(XO, 0, 0), (24, 0, 0), (11, 0, 13), (XO, 0, 13), (XO, 36, 0), (24, 36, 0), (11, 36, 21), (XO, 36, 21)])
    NH = 16
    for k in range(NH):
        x0 = -XO + 2 * XO * k / NH; x1 = -XO + 2 * XO * (k + 1) / NH
        z0 = SPR + math.sqrt(max(0, XO * XO - x0 * x0)); z1 = SPR + math.sqrt(max(0, XO * XO - x1 * x1))
        hexa(b, "Grass", [(x0, 0, z0), (x1, 0, z1), (x1, 0, 13), (x0, 0, 13), (x0, 36, z0), (x1, 36, z1), (x1, 36, 21), (x0, 36, 21)])
    hexa(b, "Grass", [(-XO, TL + 0.6, 0), (XO, TL + 0.6, 0), (XO, TL + 0.6, 21), (-XO, TL + 0.6, 21), (-XO, 36, 0), (XO, 36, 0), (XO, 36, 21), (-XO, 36, 21)])
    for i in range(14):
        x = r.choice((-1, 1)) * r.uniform(11.5, 21)
        y = r.uniform(2, 30)
        lump(b, "Rock", (x, y, hill_top(x, y) - 0.5), (r.uniform(2.5, 4.5), r.uniform(2.5, 4.0), r.uniform(1.8, 3.0)), seg=7, rings=4, jit=0.22, seed=i)
    # pinheiros e arbustos
    for i in range(22):
        x = r.uniform(-9.5, 9.5) if i < 14 else r.choice((-1, 1)) * r.uniform(12, 19)
        y = r.uniform(3, 33)
        z = hill_top(x, y) - 0.2
        s = r.uniform(1.8, 3.0)
        at_z(b, z, lambda x=x, y=y, s=s, i=i: b.pine(x, y, s, trunk="Bark", leaf="Pine", seed=i))
    # ---- face do portal ----
    b.box("Concrete", (-10.2, -FT / 2, FH / 2), (7.6, FT, FH)) if False else None
    for sx in (-1, 1):
        b.box("Concrete", (sx * 10.2, -FT / 2, FH / 2), (7.6, FT, FH))
        for k in range(4):
            b.box("ConcDk", (sx * (7.4 + k * 1.95), -FT - 0.02, FH / 2), (0.07, 0.05, FH))
        for z in (4.4, 8.8):
            b.box("ConcDk", (sx * 10.2, -FT - 0.02, z), (7.6, 0.05, 0.08))
    NS = 16
    for k in range(NS):
        x0 = -R + 2 * R * k / NS; x1 = -R + 2 * R * (k + 1) / NS
        z0 = SPR + math.sqrt(max(0, R * R - x0 * x0)); z1 = SPR + math.sqrt(max(0, R * R - x1 * x1))
        P = []
        for yy in (-FT, 0.0):
            P += [(x0, yy, z0), (x1, yy, z1), (x1, yy, FH), (x0, yy, FH)]
        # anel1 (frente) e anel2 (trás) na mesma ordem
        hexa(b, "Concrete", P)
    b.box("Trim", (0, -FT / 2 - 0.2, FH + 0.3), (29.2, FT + 0.8, 0.6))
    b.box("ConcDk", (0, -FT - 0.65, FH - 0.1), (29.6, 0.12, 0.2))
    # anel de aduelas
    NV = 18
    rm = R + 0.45
    for k in range(NV):
        a = math.pi - math.pi * (k + 0.5) / NV
        cx = rm * math.cos(a); cz = SPR + rm * math.sin(a)
        ch = 2 * rm * math.sin(math.pi / (2 * NV)) + 0.04
        tang = math.atan2(math.cos(a), -math.sin(a))
        b.box("Trim" if k % 2 == 0 else "ConcDk", (cx, -FT - 0.18, cz), (ch, 0.5, 0.9), ry=-tang + math.pi if False else -math.atan2(math.cos(a), -math.sin(a)))
    for sx in (-1, 1):
        b.box("Trim", (sx * (R + 0.45), -FT - 0.18, SPR / 2), (0.9, 0.5, SPR))
    # placa e semáforos
    b.box("Trim", (0, -FT - 0.17, 11.9), (8.8, 0.14, 1.9))
    b.box("Sign", (0, -FT - 0.27, 11.9), (8.4, 0.06, 1.5))
    for sx in (-1, 1):
        b.box("Dark", (sx * 9.5, -FT - 0.2, 7.0), (0.9, 0.3, 1.8))
        b.cyl("Red", (sx * 9.5, -FT - 0.4, 7.5), 0.25, 0.1, axis='Y', seg=8)
        b.cyl("Green", (sx * 9.5, -FT - 0.4, 6.5), 0.25, 0.1, axis='Y', seg=8)
        b.box("Lamp", (sx * 5.5, -FT - 0.3, 2.6), (0.25, 0.2, 0.4))
    # muros de arrimo (alas)
    for sx in (-1, 1):
        P0 = Vector((sx * 14.0, -FT)); P1 = Vector((sx * 23.0, -12.5))
        d = (P1 - P0).normalized()
        n = Vector((-d.y, d.x))
        if n.x * sx < 0:
            n = -n
        t = 0.9
        Q = [P0, P1, P1 + n * t, P0 + n * t]
        h0, h1 = 12.6, 1.4
        hexa(b, "Concrete", [(q.x, q.y, -0.2) for q in Q] + [(Q[0].x, Q[0].y, h0), (Q[1].x, Q[1].y, h1), (Q[2].x, Q[2].y, h1), (Q[3].x, Q[3].y, h0)])
        # capa e juntas
        beam(b, "Trim", (P0.x + n.x * t / 2, P0.y + n.y * t / 2, h0 + 0.12), (P1.x + n.x * t / 2, P1.y + n.y * t / 2, h1 + 0.12), 1.15, 0.24)
        for k in range(1, 6):
            q = P0 + (P1 - P0) * (k / 6.0)
            hh = h0 + (h1 - h0) * (k / 6.0)
            b.box("ConcDk", (q.x - n.x * 0.02, q.y - n.y * 0.02, hh / 2), (0.1, 0.1, hh), rz=math.atan2(d.y, d.x))
        # aterro atrás
        far = [P0 + n * t, P1 + n * t, P1 + n * 11, P0 + n * 11]
        hexa(b, "Grass", [(q.x, q.y, -0.2) for q in far] + [(far[0].x, far[0].y, h0), (far[1].x, far[1].y, h1), (far[2].x, far[2].y, 0.4), (far[3].x, far[3].y, 3.0)])
    # ---- tubo ----
    wl = 0.5
    for sx in (-1, 1):
        b.box("Lining", (sx * (R + wl / 2), TL / 2, SPR / 2), (wl, TL, SPR))
    NA = 12
    rm2 = R + 0.25
    for k in range(NA):
        a0 = math.pi - math.pi * k / NA; a1 = math.pi - math.pi * (k + 1) / NA
        x0, z0 = rm2 * math.cos(a0), SPR + rm2 * math.sin(a0)
        x1, z1 = rm2 * math.cos(a1), SPR + rm2 * math.sin(a1)
        b.box("Lining", ((x0 + x1) / 2, TL / 2, (z0 + z1) / 2), (math.hypot(x1 - x0, z1 - z0) + 0.04, TL, 0.5), ry=-math.atan2(z1 - z0, x1 - x0))
    b.box("Dark", (0, TL + 0.3, 5.5), (14, 0.6, 12))
    # costelas
    for y in range(3, 30, 6):
        for sx in (-1, 1):
            b.box("ConcDk", (sx * (R - 0.05), y, SPR / 2), (0.15, 0.5, SPR))
        for k in range(NA):
            a0 = math.pi - math.pi * k / NA; a1 = math.pi - math.pi * (k + 1) / NA
            rr = R - 0.05
            x0, z0 = rr * math.cos(a0), SPR + rr * math.sin(a0)
            x1, z1 = rr * math.cos(a1), SPR + rr * math.sin(a1)
            b.box("ConcDk", ((x0 + x1) / 2, y, (z0 + z1) / 2), (math.hypot(x1 - x0, z1 - z0) + 0.04, 0.5, 0.15), ry=-math.atan2(z1 - z0, x1 - x0))
    # luzes e ventiladores
    for y in range(2, 30, 3):
        for sx in (-1, 1):
            zz = SPR + math.sqrt(R * R - 3.5 * 3.5) - 0.12
            b.box("Lamp", (sx * 3.5, y, zz), (0.5, 1.4, 0.08), ry=-sx * 0.0)
        for sx in (-1, 1):
            b.box("Lamp", (sx * (R - 0.15), y, 2.6), (0.1, 0.5, 0.2))
    for y in (10, 21):
        for sx in (-1, 1):
            b.cyl("Steel", (sx * 1.6, y, 8.35), 0.55, 2.6, axis='Y', seg=8)
            b.cyl("Dark", (sx * 1.6, y - 1.31, 8.35), 0.4, 0.05, axis='Y', seg=8)
    for sx in (-1, 1):
        b.box("Green", (sx * (R - 0.1), 15, 3.0), (0.06, 0.9, 0.5))
        b.box("Steel", (sx * (R - 0.14), 15, 1.0), (0.08, 1.2, 2.0))
    # faixas de segurança + marcas
    y = 1.0
    while y < 29:
        b.box("Yellow", (5.5, y, 0.52), (0.25, 0.6, 0.02))
        b.box("Yellow", (-5.5, y, 0.52), (0.25, 0.6, 0.02))
        y += 2.0
    # guard-rails + delineadores na entrada
    for sx in (-1, 1):
        x = sx * 6.9
        b.box("Steel", (x, -15, 0.75), (0.1, 22, 0.3))
        for y in range(-25, -3, 2):
            b.box("Steel", (x, y, 0.4), (0.1, 0.1, 0.8))
        for y in range(-24, -3, 4):
            b.box("Red", (sx * 5.9, y, 0.9 + 0.2), (0.1, 0.1, 0.6)) if False else None
            b.box("White", (sx * 6.2, y, 0.95), (0.1, 0.1, 0.5))
            b.box("Red", (sx * 6.2, y, 1.15), (0.1, 0.1, 0.15))
    # placas de trânsito
    b.cyl("Steel", (8.5, -8, 1.3), 0.05, 2.6, seg=6)
    b.cyl("Red", (8.5, -8.05, 2.7), 0.46, 0.04, axis='Y', seg=12)
    b.cyl("White", (8.5, -8.1, 2.7), 0.36, 0.04, axis='Y', seg=12)
    b.cyl("Steel", (-8.5, -11, 1.3), 0.05, 2.6, seg=6)
    b.box("Dark", (-8.5, -11.05, 2.7), (1.3, 0.04, 0.9))
    b.box("Yellow", (-8.5, -11.09, 2.7), (1.18, 0.04, 0.78))
    # grama / arbustos na base
    for i in range(16):
        sx = r.choice((-1, 1))
        b.blob("Pine", (sx * r.uniform(16, 22), r.uniform(-14, -3), 0.5), (1.4, 1.4, 1.0), seg=6, rings=3)


TN_OUT = ("Concrete", "Trim", "Lining", "Rock")
TN_BEV = ()


# ============================ 8. GRAVE ============================
GV_PAL = {"Stone": "A9A59B", "StoneDk": "8B8780", "StoneLt": "C9C5BA", "Gravel": "DCD6C6", "Grass": "7DB35A",
          "WallC": "E6E0D2", "Wood": "A37B52", "WoodDark": "6E4C32", "Leaf": "7FB05A", "Bark": "6B4A3A",
          "Flower1": "E8607A", "Flower2": "F2C94C", "Flower3": "F4F2EA", "Lamp": "FFD98A", "Dark": "2B2D33",
          "Sign": "F2EBD8", "Water": "7CC4E8", "Moss": "6FA05A"}


def tourou(b, x, y, s=1.0):
    b.cyl("StoneDk", (x, y, 0.12 * s + 0.12), 0.34 * s, 0.24 * s, seg=6, r2=0.28 * s)
    b.cyl("Stone", (x, y, 0.55 * s + 0.12), 0.09 * s, 0.62 * s, seg=6)
    b.cyl("StoneDk", (x, y, 0.9 * s + 0.12), 0.26 * s, 0.1 * s, seg=6, r2=0.32 * s)
    b.cyl("Stone", (x, y, 1.0 * s + 0.12), 0.16 * s, 0.14 * s, seg=6)
    b.box("StoneLt", (x, y, 1.2 * s + 0.12), (0.34 * s, 0.34 * s, 0.3 * s))
    for (dx, dy, sx_, sy_) in ((0, -0.18, 0.16, 0.02), (0, 0.18, 0.16, 0.02), (-0.18, 0, 0.02, 0.16), (0.18, 0, 0.02, 0.16)):
        b.box("Lamp", (x + dx * s, y + dy * s, 1.2 * s + 0.12), (sx_ * s, sy_ * s, 0.18 * s))
    b.cyl("StoneDk", (x, y, 1.5 * s + 0.12), 0.46 * s, 0.26 * s, seg=4, r2=0.06 * s, rz=math.pi / 4)
    b.blob("Stone", (x, y, 1.68 * s + 0.12), (0.16 * s, 0.16 * s, 0.2 * s), seg=6, rings=3)


def grave_plot(b, cx, cy, i, r):
    G0 = 0.12
    # moldura da cova
    for sy in (-1, 1):
        b.box("StoneDk", (cx, cy + sy * 1.1, G0 + 0.08), (3.0, 0.16, 0.16))
    for sx in (-1, 1):
        b.box("StoneDk", (cx + sx * 1.42, cy, G0 + 0.08), (0.16, 2.4, 0.16))
    b.box("StoneLt", (cx, cy, G0 + 0.02), (2.8, 2.2, 0.04))
    # monumento em camadas
    h = r.uniform(1.0, 1.55)
    my = cy + 0.4
    b.box("StoneDk", (cx, my, G0 + 0.12), (1.2, 1.0, 0.24))
    b.box("Stone", (cx, my, G0 + 0.34), (0.98, 0.8, 0.2))
    b.box("StoneLt", (cx, my, G0 + 0.44 + h / 2), (0.5, 0.46, h))
    b.box("StoneDk", (cx, my, G0 + 0.44 + h + 0.04), (0.56, 0.52, 0.08))
    b.box("StoneLt", (cx, my, G0 + 0.44 + h + 0.12), (0.4, 0.36, 0.1))
    b.box("StoneDk", (cx, my - 0.236, G0 + 0.44 + h * 0.55), (0.18, 0.02, h * 0.6))    # inscrição
    if i % 3 == 1:
        b.box("StoneLt", (cx, my, G0 + 0.44 + h + 0.2), (0.3, 0.27, 0.08))
    # vasos de flores
    for sx in (-1, 1):
        vx = cx + sx * 0.78
        b.cyl("StoneDk", (vx, my - 0.1, G0 + 0.24 + 0.15), 0.1, 0.3, seg=8, r2=0.07)
        col_ = ("Flower1", "Flower2", "Flower3")[(i + (sx > 0)) % 3]
        b.blob("Leaf", (vx, my - 0.1, G0 + 0.62), (0.28, 0.28, 0.3), seg=6, rings=3)
        b.blob(col_, (vx + 0.04, my - 0.1, G0 + 0.78), (0.2, 0.2, 0.18), seg=6, rings=3)
    # incensário e oferenda
    b.box("StoneDk", (cx, cy - 0.35, G0 + 0.13), (0.7, 0.34, 0.26))
    b.box("Stone", (cx, cy - 0.35, G0 + 0.29), (0.55, 0.28, 0.06))
    b.box("Dark", (cx, cy - 0.35, G0 + 0.33), (0.4, 0.18, 0.03))
    for k in range(3):
        b.box("WoodDark", (cx - 0.1 + k * 0.1, cy - 0.35, G0 + 0.4), (0.012, 0.012, 0.14))
    b.cyl("Dark", (cx - 0.55, cy - 0.6, G0 + 0.06), 0.07, 0.12, seg=6, r2=0.06) if False else None
    b.cyl("Stone", (cx + 0.7, cy - 0.5, G0 + 0.1), 0.1, 0.2, seg=8, r2=0.12)
    b.cyl("Water", (cx + 0.7, cy - 0.5, G0 + 0.2), 0.08, 0.02, seg=8)
    if i % 3 == 0:    # sotoba de madeira
        for k in range(2):
            b.box("Wood", (cx - 0.95 + k * 1.9, cy + 0.85, G0 + 0.8), (0.09, 0.02, 1.5))
            b.box("WoodDark", (cx - 0.95 + k * 1.9, cy + 0.85, G0 + 1.55), (0.12, 0.03, 0.1))
    if i % 4 == 2:    # arbusto
        b.blob("Leaf", (cx + 1.1, cy + 0.9, G0 + 0.3), (0.5, 0.5, 0.5), seg=6, rings=3)


def grave(b):
    r = random.Random(5)
    b.box("Gravel", (0, 0, 0.06), (20, 12, 0.12))
    # caminho de pedras
    for k in range(11):
        b.box("StoneLt", (0 + (0.05 if k % 2 else -0.05), -5.6 + k * 1.0, 0.14), (1.2, 0.86, 0.04))
    # muretas
    t = 0.4
    for sx in (-1, 1):
        b.box("WallC", (sx * 9.8, 0, 0.45), (t, 12, 0.9))
        b.box("StoneDk", (sx * 9.8, 0, 0.95), (t + 0.12, 12.1, 0.1))
    b.box("WallC", (0, 5.8, 0.45), (20, t, 0.9))
    b.box("StoneDk", (0, 5.8, 0.95), (20.1, t + 0.12, 0.1))
    for sx in (-1, 1):
        b.box("WallC", (sx * 5.9, -5.8, 0.45), (8.2, t, 0.9))
        b.box("StoneDk", (sx * 5.9, -5.8, 0.95), (8.3, t + 0.12, 0.1))
        # pilares do portão
        b.box("Stone", (sx * 1.5, -5.8, 0.85), (0.55, 0.55, 1.7))
        b.box("StoneDk", (sx * 1.5, -5.8, 1.78), (0.7, 0.7, 0.12))
        b.cyl("Stone", (sx * 1.5, -5.8, 1.95), 0.16, 0.22, seg=6, r2=0.08)
        for k in range(8):   # juntas
            b.box("StoneDk", (sx * (9.8 - 0.0) + 0.0, -5.0 + k * 1.5, 0.5), (t + 0.02, 0.03, 0.04)) if False else None
        # tochos de pedra (lanternas)
        tourou(b, sx * 1.35, -4.75, 1.0)
    # degraus do portão
    b.box("StoneLt", (0, -5.75, 0.08), (2.4, 0.6, 0.16))
    b.box("StoneDk", (0, -5.75, 0.17), (2.4, 0.3, 0.06)) if False else None
    # túmulos
    xs = [-7.0, -3.4, 3.4, 7.0]; ys = [-2.9, 0.1, 3.1]
    i = 0
    for yy in ys:
        for xx in xs:
            grave_plot(b, xx, yy, i, r)
            i += 1
    # árvore + grama
    b.box("Grass", (0, 5.15, 0.14), (10, 1.0, 0.04)) if False else None
    for sx in (-1, 1):
        b.box("Grass", (sx * 9.2, 0, 0.14), (0.8, 10.6, 0.04))
        for k in range(7):
            b.blob("Leaf", (sx * 9.2, -4.6 + k * 1.5, 0.45), (0.8, 0.8, 0.7), seg=6, rings=3)
    for k in range(10):
        if abs(-8.5 + k * 1.9) > 1.6:
            b.blob("Leaf", (-8.5 + k * 1.9, 5.3, 0.45), (0.9, 0.9, 0.7), seg=6, rings=3)
    b.round_tree(0.0, 4.9, 1.45, trunk="Bark", leaf="Leaf", seed=2)
    b.cyl("Bark", (0.0, 4.9, 1.8), 0.34, 3.6, seg=7, r2=0.26)
    b.cyl("Bark", (0.0, 4.9, 0.25), 0.55, 0.5, seg=7, r2=0.34)
    for a in (0.3, 2.1, 4.0):
        b.blob("Bark", (0.7 * math.cos(a), 4.9 + 0.7 * math.sin(a), 0.2), (0.6, 0.4, 0.3), seg=5, rings=3)
    # placa de entrada
    for sx in (-1, 1):
        b.box("WoodDark", (-3.9 + sx * 0.7, -5.2, 0.85), (0.1, 0.1, 1.5))
    b.box("Wood", (-3.9, -5.25, 1.45), (1.6, 0.1, 0.7))
    b.box("Sign", (-3.9, -5.32, 1.45), (1.4, 0.04, 0.55))
    # baldes de água para as oferendas
    b.box("WoodDark", (4.0, -5.1, 0.35), (0.9, 0.5, 0.5))
    b.box("Wood", (4.0, -5.1, 0.62), (1.0, 0.6, 0.06))
    b.cyl("Wood", (3.8, -5.1, 0.82), 0.16, 0.34, seg=8, r2=0.19)
    b.cyl("Water", (3.8, -5.1, 0.97), 0.15, 0.02, seg=8)
    b.box("WoodDark", (4.2, -5.1, 0.7), (0.5, 0.03, 0.03), rz=0.4)


GV_OUT = ("WallC", "Stone", "StoneDk", "StoneLt")
GV_BEV = ()


# ============================ 9. FACEROCK ============================
FR_PAL = {"Rock": "8C877C", "RockDk": "6F6B62", "RockLt": "A8A397", "Moss": "5F9448", "Moss2": "7DB04F",
          "Dark": "2B2D33", "Rope": "D9C48F", "Paper": "F8F8F4", "Soil": "7A5C3E", "Leaf": "5E9A4E", "Flower": "F2C94C"}


def facerock(b):
    A, Bq, C, CZ = 3.2, 2.7, 4.0, 2.9

    def sy(x, z):
        return -Bq * math.sqrt(max(0.05, 1 - (x / A) ** 2 - ((z - CZ) / C) ** 2))
    b.cyl("Soil", (0, 0, 0.06), 4.6, 0.12, seg=14)
    lump(b, "RockDk", (0, -0.2, 1.0), (6.0, 5.2, 2.2), seg=12, rings=5, jit=0.05, seed=21, flat=True)
    lump(b, "Rock", (0, 0, CZ), (6.4, 5.4, 8.0), seg=14, rings=9, jit=0.10, seed=4, flat=True, calm_front=True)
    lump(b, "Rock", (-2.1, 0.5, 1.9), (3.0, 3.2, 3.4), seg=8, rings=5, jit=0.15, seed=11, flat=True)
    lump(b, "Rock", (2.2, 0.8, 1.7), (2.8, 3.0, 3.0), seg=8, rings=5, jit=0.15, seed=12, flat=True)
    lump(b, "Rock", (0.2, 1.0, 5.6), (3.8, 3.2, 2.6), seg=8, rings=5, jit=0.12, seed=13)
    # rosto
    for sx in (-1, 1):
        x = sx * 1.2
        b.blob("RockDk", (x, sy(x, 5.2) + 0.05, 5.2), (1.7, 0.9, 0.55), seg=8, rings=4)           # sobrancelha
        b.blob("Dark", (x, sy(x, 4.65) - 0.02, 4.65), (1.05, 0.7, 0.7), seg=8, rings=5)          # órbita
        b.blob("RockLt", (x, sy(x, 4.65) - 0.15, 4.65), (0.78, 0.5, 0.5), seg=8, rings=5)        # olho
        b.blob("Dark", (x + sx * 0.0, sy(x, 4.65) - 0.33, 4.65), (0.32, 0.2, 0.32), seg=6, rings=4)
        b.blob("RockDk", (x, sy(x, 4.2) - 0.0, 4.15), (1.3, 0.6, 0.3), seg=8, rings=4)           # pálpebra inferior
        xc = sx * 1.9
        b.blob("RockLt", (xc, sy(xc, 3.4) - 0.1, 3.4), (1.3, 0.9, 1.0), seg=8, rings=5)           # bochecha
        b.blob("Rock", (sx * 3.05, 0.2, 3.7), (0.7, 0.9, 1.4), seg=6, rings=4)                    # orelha
        b.blob("Dark", (sx * 0.26, sy(0, 3.1) - 0.78, 3.15), (0.24, 0.22, 0.2), seg=6, rings=3)   # narina
    b.blob("RockLt", (0, sy(0, 4.0) - 0.4, 3.95), (0.85, 1.0, 1.7), seg=8, rings=5)               # nariz (ponte)
    b.blob("RockLt", (0, sy(0, 3.2) - 0.5, 3.2), (1.05, 0.9, 0.7), seg=8, rings=5)                # ponta
    b.blob("Dark", (0, sy(0, 2.55) + 0.0, 2.55), (1.9, 0.5, 0.3), seg=8, rings=4)                 # boca
    b.blob("RockLt", (0, sy(0, 2.85) - 0.15, 2.85), (1.9, 0.6, 0.3), seg=8, rings=4)              # lábio superior
    b.blob("RockLt", (0, sy(0, 2.22) - 0.12, 2.22), (1.5, 0.6, 0.34), seg=8, rings=4)             # lábio inferior
    b.blob("Rock", (0, sy(0, 1.7) - 0.1, 1.7), (1.5, 0.9, 0.9), seg=8, rings=4)                   # queixo
    for k, z in enumerate((5.75, 6.0, 6.25)):                                                      # rugas
        b.blob("RockDk", (0, sy(0, z) + 0.0, z), (2.4 - k * 0.3, 0.3, 0.1), seg=8, rings=3)
    # musgo no topo e em manchas
    for (x, y, z, sx_, sy_, sz_, s) in ((0, 0.4, 6.7, 3.8, 3.2, 1.2, 1), (-1.6, -0.5, 6.4, 2.0, 1.8, 0.9, 2), (1.8, 0.2, 6.5, 1.8, 1.8, 0.8, 3),
                                       (-3.0, 0.2, 4.5, 0.9, 1.4, 1.8, 4), (2.9, 0.6, 3.0, 1.0, 1.5, 1.2, 5), (-2.2, -1.9, 1.2, 1.6, 1.0, 0.8, 6),
                                       (2.4, -1.6, 0.9, 1.4, 1.0, 0.7, 7), (0.0, 2.0, 6.9, 2.4, 1.5, 0.9, 8)):
        lump(b, "Moss", (x, y, z), (sx_, sy_, sz_), seg=8, rings=4, jit=0.18, seed=s)
    for k in range(7):
        a = 2 * math.pi * k / 7
        b.blob("Moss2", (2.4 * math.cos(a) * 0.9, 2.2 * math.sin(a) * 0.9 + 0.2, 6.9 - (k % 2) * 0.1), (0.9, 0.9, 0.5), seg=6, rings=3)
    # shimenawa
    n = 30
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        z = 1.05 + 0.25 * math.sin(a * 2)
        rx = A * math.sqrt(max(0.1, 1 - ((z - CZ) / C) ** 2)) + 0.12
        ry = Bq * math.sqrt(max(0.1, 1 - ((z - CZ) / C) ** 2)) + 0.12
        pts.append((rx * math.cos(a), ry * math.sin(a), z))
    for k in range(n):
        p, q = pts[k], pts[(k + 1) % n]
        beam(b, "Rope", p, q, 0.2, 0.2)
    for k in (21, 23, 25, 27, 19):
        p = pts[k]
        b.box("Paper", (p[0], p[1] - 0.1, p[2] - 0.35), (0.3, 0.05, 0.5), rz=math.atan2(p[1], p[0]) + math.pi / 2)
    # pedras e grama ao redor
    r = random.Random(9)
    for i in range(10):
        a = 2 * math.pi * i / 10 + r.uniform(-0.2, 0.2)
        lump(b, "RockDk", (4.0 * math.cos(a), 3.6 * math.sin(a), 0.15), (r.uniform(0.9, 1.6), r.uniform(0.8, 1.2), 0.7), seg=6, rings=4, jit=0.2, seed=30 + i)
    for i in range(14):
        a = 2 * math.pi * i / 14 + 0.1
        b.blob("Leaf", (4.3 * math.cos(a), 4.0 * math.sin(a), 0.3), (0.7, 0.7, 0.7), seg=6, rings=3)
    for (x, y) in ((-2.8, -3.6), (1.6, -3.9), (3.4, -3.2)):
        b.cyl("Leaf", (x, y, 0.22), 0.03, 0.3, seg=4) if False else None
        b.blob("Flower", (x, y, 0.28), (0.25, 0.25, 0.2), seg=6, rings=3)
    b.box("Rock", (0, -4.2, 0.12), (1.6, 0.8, 0.24)) if False else None
    lump(b, "RockLt", (0, -3.9, 0.2), (1.8, 0.9, 0.4), seg=8, rings=4, jit=0.08, seed=77, flat=True)    # pedra de oferenda


FR_OUT = ("Rock", "RockDk", "RockLt")
FR_BEV = ()


# ============================ 10. PARKKIT ============================
PK_PAL = {"Grass": "7DB35A", "Path": "EBDDBE", "PathDk": "D3C39F", "Stone": "C9C5BA", "StoneDk": "A29E94",
          "Water": "6EC3E8", "Wood": "B98A55", "WoodDark": "7A5535", "Roof": "B5483A", "Red": "D94A3D",
          "Yellow": "F2C230", "Blue": "3F73C8", "Steel": "6A7681", "Dark": "2B2D33", "Lamp": "FFF2C0",
          "Leaf": "5E9A4E", "Pink": "F6B8CC", "Bark": "6B4A3A", "Sign": "F6E3A1", "Sand": "E8D59A", "Flower": "E8607A"}


def bench(b, x, y, f):
    """banco virado para a direção f (vetor xy)."""
    a = math.atan2(f[0], -f[1])
    ca, sa = math.cos(a), math.sin(a)

    def P(u, v):
        return (x + u * ca - v * sa, y + u * sa + v * ca)

    def bx(g, u, v, z, su, sv, sz, rx=0.0):
        px, py = P(u, v)
        b.box(g, (px, py, z), (su, sv, sz), rz=a, rx=rx)
    for k in range(3):
        bx("Wood", 0, -0.2 + k * 0.17 - 0.1, 0.5, 1.7, 0.14, 0.05)
    for k in range(2):
        bx("Wood", 0, 0.3, 0.75 + k * 0.2, 1.7, 0.05, 0.14, rx=-0.15)
    for sx in (-1, 1):
        bx("Dark", sx * 0.78, 0, 0.25, 0.07, 0.6, 0.5)
        bx("Dark", sx * 0.82, 0.05, 0.62, 0.06, 0.5, 0.06)
        bx("Dark", sx * 0.78, 0.3, 0.7, 0.07, 0.07, 0.5)


def lamp_post(b, x, y, h=4.0, arm=None):
    b.cyl("Dark", (x, y, 0.1), 0.2, 0.2, seg=8, r2=0.14)
    b.cyl("Dark", (x, y, h / 2), 0.07, h, seg=6)
    b.blob("Lamp", (x, y, h + 0.15), (0.5, 0.5, 0.5), seg=8, rings=4)
    b.cyl("Dark", (x, y, h + 0.42), 0.25, 0.1, seg=8, r2=0.05)
    b.box("Dark", (x, y, h - 0.15), (0.34, 0.34, 0.06))


def park(b):
    r = random.Random(17)
    b.box("Grass", (0, 0, 0.06), (40, 40, 0.12))
    b.box("Path", (0, 0, 0.14), (40, 3.0, 0.04))
    b.box("Path", (0, 0, 0.14), (3.0, 40, 0.04))
    b.cyl("Path", (0, 0, 0.14), 8.4, 0.04, seg=24)
    b.cyl("PathDk", (0, 0, 0.155), 5.9, 0.03, seg=24)
    for k in range(24):
        a = 2 * math.pi * (k + 0.5) / 24
        b.box("PathDk", (7.1 * math.cos(a), 7.1 * math.sin(a), 0.165), (0.12, 1.6, 0.02), rz=a)
    # ---- fonte ----
    b.cyl("StoneDk", (0, 0, 0.45), 3.7, 0.7, seg=18, r2=3.6)
    NF = 18
    for k in range(NF):
        a = 2 * math.pi * (k + 0.5) / NF
        b.box("Stone", (3.45 * math.cos(a), 3.45 * math.sin(a), 0.9), (0.5, 2 * math.pi * 3.45 / NF + 0.04, 0.22), rz=a)
    b.cyl("Water", (0, 0, 0.84), 3.25, 0.05, seg=18)
    b.cyl("Stone", (0, 0, 1.25), 0.65, 1.0, seg=10, r2=0.5)
    b.cyl("StoneDk", (0, 0, 1.92), 1.55, 0.3, seg=14, r2=1.4)
    b.cyl("Water", (0, 0, 2.1), 1.3, 0.04, seg=14)
    b.cyl("Stone", (0, 0, 2.6), 0.22, 1.0, seg=8)
    b.blob("Stone", (0, 0, 3.2), (0.7, 0.7, 0.55), seg=8, rings=4)
    b.cyl("Water", (0, 0, 3.55), 0.07, 0.8, seg=6, r2=0.04)
    b.blob("Water", (0, 0, 4.0), (0.5, 0.5, 0.6), seg=6, rings=4)
    for k in range(8):
        a = 2 * math.pi * k / 8
        beam(b, "Water", (1.2 * math.cos(a), 1.2 * math.sin(a), 2.2), (2.3 * math.cos(a), 2.3 * math.sin(a), 1.5), 0.07, 0.07)
    # ---- bancos ----
    for (x, y) in ((6.6, -6.6), (-6.6, 6.6), (-9.4, 0.0 + 0.0)):
        if abs(x) > 9:
            continue
        d = math.hypot(x, y)
        bench(b, x, y, (-x / d, -y / d))
    # ---- gazebo ----
    gx, gy = -12.0, 10.0
    b.box("Wood", (gx, gy, 0.3), (5.0, 5.0, 0.36))
    b.box("WoodDark", (gx, gy, 0.5), (5.2, 5.2, 0.06))
    for sx in (-1, 1):
        for sy_ in (-1, 1):
            b.box("WoodDark", (gx + sx * 2.2, gy + sy_ * 2.2, 1.8), (0.24, 0.24, 2.9))
            b.box("Wood", (gx + sx * 2.2, gy + sy_ * 2.2, 0.55), (0.34, 0.34, 0.14))
    for z in (3.15,):
        b.box("WoodDark", (gx, gy - 2.2, z), (4.7, 0.2, 0.24))
        b.box("WoodDark", (gx, gy + 2.2, z), (4.7, 0.2, 0.24))
        b.box("WoodDark", (gx - 2.2, gy, z), (0.2, 4.7, 0.24))
        b.box("WoodDark", (gx + 2.2, gy, z), (0.2, 4.7, 0.24))
    for (x0, y0, x1, y1) in ((-2.2, 2.2, 2.2, 2.2), (-2.2, -2.2, -2.2, 2.2), (2.2, -2.2, 2.2, 2.2)):
        b.box("Wood", (gx + (x0 + x1) / 2, gy + (y0 + y1) / 2, 1.5), (max(0.12, abs(x1 - x0)), max(0.12, abs(y1 - y0)), 0.1))
        n = 12
        for k in range(1, n):
            px = gx + x0 + (x1 - x0) * k / n; py = gy + y0 + (y1 - y0) * k / n
            b.box("Wood", (px, py, 1.0), (0.07, 0.07, 0.9))
        b.box("Wood", (gx + (x0 + x1) / 2, gy + (y0 + y1) / 2, 0.62), (max(0.12, abs(x1 - x0)), max(0.12, abs(y1 - y0)), 0.08))
    for k in range(3):
        b.box("Wood", (gx + 1.2 - 0.0, gy - 3.0 + 0.0 + 0.0, 0.0)) if False else None
    for k in range(3):
        b.box("WoodDark", (gx, gy - 2.85 + k * 0.0 - 0.0, 0.12 + k * 0.0), (1.8 - k * 0.0, 0.5, 0.08 + k * 0.0)) if False else None
    b.box("Wood", (gx, gy - 3.0, 0.12), (1.8, 0.55, 0.24))
    b.box("Wood", (gx, gy - 2.7, 0.24), (1.8, 0.4, 0.12)) if False else None
    b.hip_roof("Roof", gx, gy, 5.0, 5.0, 3.3, 30, ov=0.8, ridge_g="WoodDark", ribs=True, rib_g="WoodDark")
    b.cyl("WoodDark", (gx, gy, 5.2), 0.08, 1.0, seg=6) if False else None
    b.blob("WoodDark", (gx, gy, 4.95), (0.4, 0.4, 0.5), seg=6, rings=4)
    b.box("Wood", (gx, gy + 1.6, 0.9), (3.0, 0.5, 0.06))
    b.box("Wood", (gx, gy, 0.85), (1.0, 1.0, 0.06))
    b.cyl("WoodDark", (gx, gy, 0.55), 0.12, 0.6, seg=6)
    # ---- parquinho ----
    px, py = 11.0, 10.5
    b.box("WoodDark", (px, py, 0.08), (10.0, 10.0, 0.16))
    b.box("Sand", (px, py, 0.1), (9.5, 9.5, 0.16))
    # escorregador
    sx0, sy0 = px - 2.8, py + 1.0
    for dx in (-0.8, 0.8):
        for dy in (-0.8, 0.8):
            b.box("Steel", (sx0 + dx, sy0 + dy, 1.0), (0.1, 0.1, 2.0))
    b.box("Yellow", (sx0, sy0, 1.8), (1.8, 1.8, 0.1))
    b.box("Red", (sx0, sy0, 3.0), (2.0, 2.0, 0.12), ) if False else None
    for dx in (-0.8, 0.8):
        for dy in (-0.8, 0.8):
            b.box("Steel", (sx0 + dx, sy0 + dy, 2.5), (0.07, 0.07, 1.4)) if False else None
    b.cyl("Red", (sx0, sy0, 3.0), 1.5, 0.9, seg=4, r2=0.1, rz=math.pi / 4) if False else None
    for dx in (-0.9, 0.9):
        b.box("Steel", (sx0 + dx, sy0, 2.5), (0.07, 0.07, 1.4)) if False else None
    for sy_ in (-1, 1):
        rail(b, "Blue", (sx0 - 0.85, sy0 + sy_ * 0.85, 1.85), (sx0 + 0.85, sy0 + sy_ * 0.85, 1.85), h=0.8, step=0.85)
    rail(b, "Blue", (sx0 - 0.85, sy0 - 0.85, 1.85), (sx0 - 0.85, sy0 + 0.85, 1.85), h=0.8, step=0.85)
    beam(b, "Red", (sx0 + 0.9, sy0, 1.8), (sx0 + 4.0, sy0, 0.35), 0.8, 0.08)
    for sy_ in (-1, 1):
        beam(b, "Red", (sx0 + 0.9, sy0 + sy_ * 0.42, 2.0), (sx0 + 4.0, sy0 + sy_ * 0.42, 0.55), 0.06, 0.2)
    for k in range(5):   # escada
        b.box("Steel", (sx0 - 1.02, sy0 + 0.0, 0.3 + k * 0.34), (0.1, 0.9, 0.05))
    for dy in (-0.45, 0.45):
        beam(b, "Steel", (sx0 - 1.1, sy0 + dy, 0.0), (sx0 - 0.95, sy0 + dy, 1.8), 0.06, 0.06)
    # balanço
    wx, wy = px + 1.5, py - 2.8
    for sy_ in (-1, 1):
        beam(b, "Steel", (wx - 2.2, wy + sy_ * 0.7, 0.1), (wx - 2.0, wy, 2.6), 0.1, 0.1)
        beam(b, "Steel", (wx + 2.2, wy + sy_ * 0.7, 0.1), (wx + 2.0, wy, 2.6), 0.1, 0.1)
    b.box("Steel", (wx, wy, 2.65), (4.4, 0.14, 0.14))
    for k, c in ((-0.9, "Yellow"), (0.9, "Red")):
        for dd in (-0.22, 0.22):
            b.box("Dark", (wx + k + dd, wy, 1.6), (0.02, 0.02, 2.1))
        b.box(c, (wx + k, wy, 0.55), (0.5, 0.2, 0.06))
    # gangorra e cavalinho de mola
    b.cyl("Steel", (px + 2.8, py + 1.0, 0.25), 0.1, 0.5, axis='Y', seg=6) if False else None
    b.box("Steel", (px + 2.8, py + 1.5, 0.3), (0.12, 0.12, 0.5))
    b.box("Blue", (px + 2.8, py + 1.5, 0.62), (0.3, 3.0, 0.1), rx=0.15)
    b.box("Red", (px + 2.8, py + 3.0, 0.8), (0.4, 0.14, 0.14)) if False else None
    b.cyl("Steel", (px - 0.5, py - 1.0, 0.3), 0.04, 0.6, seg=6)
    b.blob("Yellow", (px - 0.5, py - 1.0, 0.8), (0.4, 0.8, 0.5), seg=8, rings=4)
    b.blob("Yellow", (px - 0.5, py - 1.35, 1.1), (0.32, 0.32, 0.4), seg=6, rings=4)
    # ---- postes de luz ----
    for (x, y) in ((6.5, 6.5), (-6.8, -6.8), (-6.5, 6.5), (6.8, -6.8), (2.3, -17.5), (-2.3, -17.5), (17.5, 2.3), (-17.5, -2.3), (2.3, 17.0), (17.5, -2.3)):
        lamp_post(b, x, y)
    # ---- sinalização + bebedouro + lixeiras ----
    for sx in (-1, 1):
        b.cyl("WoodDark", (-5.0 + sx * 1.8, -18.2, 1.0), 0.09, 2.0, seg=6)
    b.box("WoodDark", (-5.0, -18.25, 1.9), (3.9, 0.1, 1.4))
    b.box("Sign", (-5.0, -18.33, 1.9), (3.6, 0.05, 1.15))
    b.box("Stone", (3.6, -8.5, 0.5), (0.5, 0.5, 0.9))
    b.cyl("Steel", (3.6, -8.5, 1.0), 0.18, 0.1, seg=8)
    b.cyl("Steel", (3.6, -8.7, 1.1), 0.03, 0.2, seg=4)
    for k, c in enumerate(("Blue", "Red")):
        b.cyl(c, (-3.7 + k * 0.6, -8.5, 0.45), 0.25, 0.8, seg=8)
        b.cyl("Dark", (-3.7 + k * 0.6, -8.5, 0.88), 0.27, 0.06, seg=8)
    # ---- canteiros ----
    for (x, y) in ((-11.5, -11.5), (11.5, -11.5), (-11.0, -3.8) if False else (-13, 2.5), (14.5, -3.8)):
        b.cyl("Stone", (x, y, 0.25), 1.7, 0.26, seg=12)
        b.cyl("Bark", (x, y, 0.3), 1.45, 0.2, seg=12)
        for k in range(12):
            a = 2 * math.pi * k / 12
            rr = 0.5 + (k % 3) * 0.3
            b.blob("Flower" if k % 2 else "Yellow", (x + rr * math.cos(a), y + rr * math.sin(a), 0.55), (0.32, 0.32, 0.3), seg=6, rings=3)
        b.blob("Leaf", (x, y, 0.5), (0.8, 0.8, 0.5), seg=6, rings=3)
    # ---- sebes ----
    def hedge_line(x0, y0, x1, y1):
        L = math.hypot(x1 - x0, y1 - y0)
        n = max(2, int(L / 0.9))
        for k in range(n + 1):
            t = k / n
            b.blob("Leaf", (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, 0.5), (1.0, 1.0, 0.85), seg=6, rings=3)
    hedge_line(-19.5, -19.5, -2.5, -19.5)
    hedge_line(2.5, -19.5, 19.5, -19.5)
    hedge_line(-19.5, 19.5, -2.5, 19.5)
    hedge_line(2.5, 19.5, 19.5, 19.5)
    hedge_line(-19.5, -19.5, -19.5, -2.5)
    hedge_line(-19.5, 2.5, -19.5, 19.5)
    hedge_line(19.5, -19.5, 19.5, -2.5)
    hedge_line(19.5, 2.5, 19.5, 19.5)
    # ---- cerejeiras + pétalas ----
    trees = [(-14, -12), (-8, -16), (14, -12), (8, -16), (-16, -5), (16, -6), (-5.5, 15), (4.5, 16), (-17, 3), (17.5, 16.5)]
    for i, (x, y) in enumerate(trees):
        b.round_tree(x, y, 1.5 + (i % 3) * 0.12, trunk="Bark", leaf="Pink", seed=i)
        for k in range(7):
            a = r.uniform(0, 6.28); d = r.uniform(1.0, 3.2)
            b.blob("Pink", (x + d * math.cos(a), y + d * math.sin(a), 0.14), (0.45, 0.35, 0.04), seg=5, rings=3)
    # tampas de saída para a rua
    for sx in (-1, 1):
        b.box("StoneDk", (sx * 1.6, -19.7, 0.2), (0.3, 0.3, 0.4))


PK_OUT = ("Stone", "StoneDk", "Roof", "Wood", "Grass")
PK_BEV = ()


# ============================ build ============================
LANDMARKS = [(p, f, pal, ok, bk) for (p, f, pal, ok, bk) in [
    ("Warehouse", warehouse, WH_PAL, WH_OUT, WH_BEV),
    ("Tank", tank, TK_PAL, TK_OUT, TK_BEV),
    ("Pier", pier, PR_PAL, PR_OUT, PR_BEV),
    ("Crane", crane, CR_PAL, CR_OUT, CR_BEV),
    ("Lighthouse", lighthouse, LH_PAL, LH_OUT, LH_BEV),
    ("Container", container, CT_PAL, CT_OUT, CT_BEV),
    ("Tunnel", tunnel, TN_PAL, TN_OUT, TN_BEV),
    ("Grave", grave, GV_PAL, GV_OUT, GV_BEV),
    ("FaceRock", facerock, FR_PAL, FR_OUT, FR_BEV),
    ("ParkKit", park, PK_PAL, PK_OUT, PK_BEV),
]]


def build_all(spacing=150.0, only=None):
    col = get_col("LM_C")
    made_all = {}
    for i, (prefix, fn, pal, ok, bk) in enumerate(LANDMARKS):
        if only and prefix not in only:
            continue
        b = B(prefix, pal, origin=(i * spacing, 0, 0))
        fn(b)
        made_all.update(b.build(col, ok, bk))
    for o in col.objects:
        if o.name.endswith("_Wall"):
            planar_uv(o, 4, 8)
        elif o.name.endswith("_Roof"):
            planar_uv(o, 2, 2)
    return col, made_all
