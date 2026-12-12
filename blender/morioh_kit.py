# Morioh/Shinmori Blender kit — exec(open(path).read()) inside Blender.
# Builds stylized anime buildings out of per-material bmeshes, then makes one object per
# material (<prefix>_<Mat>) plus an inverted-hull outline (<prefix>_Outline).
import bpy, bmesh, math, json, os
from mathutils import Matrix, Vector

OUTLINE = 0.08   # metres (~0.29 stud) — "mangá" thickness


def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def get_mat(name, hexc, rough=0.8):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    rgb = [srgb_to_lin(int(hexc[i:i + 2], 16) / 255) for i in (0, 2, 4)]
    b.inputs[0].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    m.diffuse_color = (*rgb, 1)
    return m


def get_col(name, clear=True):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    elif clear:
        for o in list(col.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    return col


class B:
    """palette: {MatKey: hex}. outline_keys: which materials get the ink hull."""

    def __init__(self, prefix, palette, origin=(0, 0, 0), yaw=0.0):
        self.prefix = prefix
        self.pal = dict(palette)
        self.G = {k: bmesh.new() for k in self.pal}
        self.T0 = Matrix.Translation(Vector(origin)) @ Matrix.Rotation(yaw, 4, 'Z')

    def _bm(self, g):
        if g not in self.G:
            raise KeyError("material %s not in palette" % g)
        return self.G[g]

    def box(self, g, c, s, rz=0.0, rx=0.0, ry=0.0):
        bm = self._bm(g)
        ret = bmesh.ops.create_cube(bm, size=1.0)
        T = self.T0 @ Matrix.Translation(Vector(c)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X') @ Matrix.Diagonal((*s, 1))
        bmesh.ops.transform(bm, matrix=T, verts=ret["verts"])

    def cyl(self, g, c, r, h, axis='Z', seg=10, r2=None, rz=0.0):
        bm = self._bm(g)
        ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
        R = {'Z': Matrix.Identity(4), 'X': Matrix.Rotation(math.pi / 2, 4, 'Y'), 'Y': Matrix.Rotation(math.pi / 2, 4, 'X')}[axis]
        bmesh.ops.transform(bm, matrix=self.T0 @ Matrix.Translation(Vector(c)) @ Matrix.Rotation(rz, 4, 'Z') @ R, verts=ret["verts"])

    def blob(self, g, c, s, seg=8, rings=5):
        bm = self._bm(g)
        ret = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=0.5)
        bmesh.ops.transform(bm, matrix=self.T0 @ Matrix.Translation(Vector(c)) @ Matrix.Diagonal((*s, 1)), verts=ret["verts"])

    def poly(self, g, pts, faces):
        bm = self._bm(g)
        vs = [bm.verts.new(self.T0 @ Vector(p)) for p in pts]
        for f in faces:
            try:
                bm.faces.new([vs[i] for i in f])
            except ValueError:
                pass

    def rprism(self, g, c, W, D, H, r=0.2, seg=3, rz=0.0, radii=None, taper=0.0):
        """box with rounded vertical edges (soft anime corners). radii: per-corner (+x+y,-x+y,-x-y,+x-y).
        taper: top shrinks by this much on each side (slightly leaning walls)."""
        bm = self._bm(g)
        rr = radii or (r, r, r, r)
        ring = []
        for (sx, sy, a0), ri in zip(((1, 1, 0.0), (-1, 1, 90.0), (-1, -1, 180.0), (1, -1, 270.0)), rr):
            ri = max(0.0, min(ri, W / 2 - 0.01, D / 2 - 0.01))
            cx, cy = sx * (W / 2 - ri), sy * (D / 2 - ri)
            n = seg if ri > 0.001 else 0
            for i in range(n + 1):
                a = math.radians(a0 + 90.0 * i / max(n, 1))
                ring.append((cx + ri * math.cos(a), cy + ri * math.sin(a)))
                if n == 0:
                    break
        T = self.T0 @ Matrix.Translation(Vector(c)) @ Matrix.Rotation(rz, 4, 'Z')
        kx = (W / 2 - taper) / (W / 2) if W > 0 else 1
        ky = (D / 2 - taper) / (D / 2) if D > 0 else 1
        bot = [bm.verts.new(T @ Vector((x, y, -H / 2))) for x, y in ring]
        top = [bm.verts.new(T @ Vector((x * kx, y * ky, H / 2))) for x, y in ring]
        bm.faces.new(list(reversed(bot)))
        bm.faces.new(top)
        n = len(ring)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((bot[i], bot[j], top[j], top[i]))

    def arc_awning(self, g, cx, y_face, z, w, depth, n=6, t=0.08, rib_g=None):
        """curved (barrel) awning sticking out of a front face (-Y)."""
        for i in range(n):
            a0 = math.pi / 2 * i / n
            a1 = math.pi / 2 * (i + 1) / n
            p0 = (depth * math.sin(a0), depth * math.cos(a0) * 0.8)
            p1 = (depth * math.sin(a1), depth * math.cos(a1) * 0.8)
            my, mz = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
            ln = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            ang = math.atan2(p1[1] - p0[1], -(p1[0] - p0[0]))
            self.box(rib_g if (rib_g and i % 2) else g, (cx, y_face - my, z + mz), (w, ln + 0.02, t), rx=ang)

    # ---------- composite pieces ----------
    def gable_wall(self, g, x, y0, y1, z0, rise, t=0.2):
        """triangular gable infill in the YZ plane at x (ridge along X)."""
        ym = (y0 + y1) / 2
        pts = [(x - t / 2, y0, z0), (x - t / 2, y1, z0), (x - t / 2, ym, z0 + rise),
               (x + t / 2, y0, z0), (x + t / 2, y1, z0), (x + t / 2, ym, z0 + rise)]
        self.poly(g, pts, [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])

    def gable_roof(self, g, cx, cy, L, Dp, z0, pitch_deg, ov=0.7, t=0.2, ribs=True, rib_g=None, ridge_g=None, ridge_axis='X'):
        """ridge along X (ridge_axis='X') or Y. L along ridge, Dp across. z0 = wall top."""
        rp = math.radians(pitch_deg)
        half = Dp / 2 + ov
        slope = half / math.cos(rp)
        rise = Dp / 2 * math.tan(rp)
        rz = 0.0 if ridge_axis == 'X' else math.pi / 2
        cs, sn = math.cos(rz), math.sin(rz)

        def P(u, v):  # u along ridge, v across
            return (cx + u * cs - v * sn, cy + u * sn + v * cs)
        for sv in (-1, 1):
            cz = z0 + rise - (half / 2) * math.tan(rp) + t / 2
            x, y = P(0, sv * half / 2)
            self.box(g, (x, y, cz), (L + 2 * ov, slope, t), rz=rz, rx=-sv * rp)
            if ribs:
                n = int((L + 2 * ov) / 0.34)
                for i in range(n):
                    u = -(L / 2 + ov) + 0.17 + i * 0.34
                    x, y = P(u, sv * half / 2)
                    self.box(rib_g or g, (x, y, cz + t / 2 + 0.03), (0.08, slope, 0.07), rz=rz, rx=-sv * rp)
            ez = z0 + rise - half * math.tan(rp) + t / 2
            x, y = P(0, sv * (half - 0.05))
            self.cyl(ridge_g or g, (x, y, ez + 0.05), 0.1, L + 2 * ov + 0.1, axis='X', seg=8, rz=rz)
        x, y = P(0, 0)
        self.cyl(ridge_g or g, (x, y, z0 + rise + t + 0.12), 0.2, L + 2 * ov + 0.25, axis='X', seg=10, rz=rz)
        self.box(ridge_g or g, (x, y, z0 + rise + t), (L + 2 * ov + 0.15, 0.36, 0.26) if ridge_axis == 'X' else (0.36, L + 2 * ov + 0.15, 0.26))
        return rise

    def hip_roof(self, g, cx, cy, L, Dp, z0, pitch_deg, ov=0.9, t=0.22, ridge_g=None, ribs=True, rib_g=None, irimoya=False, gable_g=None):
        """hip roof, ridge along X. irimoya adds small gables at ridge ends."""
        rp = math.radians(pitch_deg)
        hx, hy = L / 2 + ov, Dp / 2 + ov
        h = hy * math.tan(rp)
        rx_ = max(hx - hy, 0.3)
        ze = z0 - ov * math.tan(rp) * 0.4
        P = [(cx - hx, cy - hy, ze), (cx + hx, cy - hy, ze), (cx + hx, cy + hy, ze), (cx - hx, cy + hy, ze),
             (cx - rx_, cy, ze + h), (cx + rx_, cy, ze + h)]
        top = [(x, y, z + t) for x, y, z in P]
        pts = P + top
        # bottom (0..5) and top (6..11) surfaces + rims
        faces = [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4),
                 (6, 10, 11, 7), (7, 11, 8), (8, 11, 10, 9), (9, 10, 6),
                 (0, 6, 7, 1), (1, 7, 8, 2), (2, 8, 9, 3), (3, 9, 6, 0)]
        self.poly(g, pts, faces)
        rg = ridge_g or g
        self.cyl(rg, (cx, cy, ze + h + t + 0.12), 0.2, 2 * rx_ + 0.3, axis='X', seg=10)
        for (a, b2) in ((0, 4), (1, 5), (2, 5), (3, 4)):
            A, Bv = Vector(top[a]), Vector(top[b2])
            mid = (A + Bv) / 2
            d = Bv - A
            ln = d.length
            yaw = math.atan2(d.y, d.x)
            pitch = math.atan2(d.z, math.hypot(d.x, d.y))
            self.box(rg, (mid.x, mid.y, mid.z + 0.08), (ln, 0.26, 0.18), rz=yaw, ry=-pitch)
        if ribs:
            for sv in (-1, 1):
                n = int(2 * hx / 0.36)
                for i in range(n):
                    x = cx - hx + 0.18 + i * 0.36
                    # clip the rib to the trapezoid: length shrinks near hip ends
                    edge = max(0.0, abs(x - cx) - rx_)
                    run = hy - edge
                    if run < 0.4:
                        continue
                    ln = run / math.cos(rp)
                    yc = cy + sv * (hy - run / 2)
                    zc = ze + (run / 2) * math.tan(rp) + t + 0.03
                    self.box(rib_g or g, (x, yc, zc), (0.08, ln, 0.07), rx=-sv * rp)
        if irimoya:
            gg = gable_g or g
            gh = min(1.2, h * 0.45)
            for sx in (-1, 1):
                x = cx + sx * (rx_ - 0.05)
                hw = gh / math.tan(rp)
                self.gable_wall(gg, x, cy - hw, cy + hw, ze + h - gh + t, gh, t=0.12)
        return h

    def window(self, face, u, zc, w, h, half, frame='Trim', glass='Glass', panes=2, sill=True, hood='Metal', depth=0.06, shutter=None, bars=False):
        def P(du, dz, dn):
            if face == 'front': return (u + du, -half - dn, zc + dz)
            if face == 'back': return (-(u + du), half + dn, zc + dz)
            if face == 'left': return (-half - dn, -(u + du), zc + dz)
            return (half + dn, u + du, zc + dz)
        side = face in ('left', 'right')

        def Bx(g, du, dz, dn, sw, sh, sd):
            self.box(g, P(du, dz, dn), (sd, sw, sh) if side else (sw, sd, sh))
        t = 0.09
        if 'Room' in self.pal and glass == 'Glass':
            self._window_room(Bx, P, u, zc, w, h, frame, panes, sill, hood, shutter, bars, face)
            return
        Bx(glass, 0, 0, 0.02, w, h, 0.06)
        Bx(frame, 0, h / 2 + t / 2, depth, w + 2 * t, t, 0.12)
        Bx(frame, 0, -h / 2 - t / 2, depth, w + 2 * t, t, 0.12)
        Bx(frame, -w / 2 - t / 2, 0, depth, t, h, 0.12)
        Bx(frame, w / 2 + t / 2, 0, depth, t, h, 0.12)
        for i in range(1, panes):
            Bx(frame, -w / 2 + w * i / panes, 0, depth, 0.06, h, 0.1)
        if sill:
            Bx(frame, 0, -h / 2 - 0.13, 0.12, w + 0.4, 0.08, 0.24)
        if hood:
            Bx(hood, 0, h / 2 + 0.22, 0.22, w + 0.3, 0.06, 0.42)
        if shutter:  # amado box above/side
            Bx(shutter, -w / 2 - 0.45, 0, 0.12, 0.5, h + 0.2, 0.22)

    def _window_room(self, Bx, P, u, zc, w, h, frame, panes, sill, hood, shutter, bars, face):
        """Janela funda com cômodo falso atrás do vidro (vidro fica transparente no Roblox)."""
        import random
        D = 0.32                       # profundidade do nicho (para fora da parede)
        t = 0.09
        seed = int(abs(u * 97 + zc * 31 + w * 13 + h * 7) * 10) + len(self.prefix) * 1000 + sum(map(ord, face))
        r = random.Random(seed)
        room = r.choice(('Room', 'Room2')) if 'Room2' in self.pal else 'Room'
        cur = r.choice(('Curtain', 'Curtain2')) if 'Curtain2' in self.pal else 'Curtain'
        # fundo, piso, teto
        Bx(room, 0, 0, 0.012, w, h, 0.024)
        Bx('Floor' if 'Floor' in self.pal else room, 0, -h / 2 + 0.03, D / 2, w, 0.06, D)
        Bx(room, 0, h / 2 - 0.02, D / 2, w, 0.04, D)
        # moldura funda (laterais do nicho)
        Bx(frame, 0, h / 2 + t / 2, (D + 0.08) / 2, w + 2 * t, t, D + 0.08)
        Bx(frame, 0, -h / 2 - t / 2, (D + 0.08) / 2, w + 2 * t, t, D + 0.08)
        Bx(frame, -w / 2 - t / 2, 0, (D + 0.08) / 2, t, h, D + 0.08)
        Bx(frame, w / 2 + t / 2, 0, (D + 0.08) / 2, t, h, D + 0.08)
        # cortinas (uma ou duas, às vezes meio fechadas)
        cw = w * r.uniform(0.16, 0.3)
        Bx('Metal', 0, h / 2 - 0.08, 0.14, w, 0.03, 0.03)
        for sx in ((-1, 1) if r.random() < 0.75 else (r.choice((-1, 1)),)):
            Bx(cur, sx * (w / 2 - cw / 2), -0.04, 0.12, cw, h * 0.9, 0.05)
            Bx(cur, sx * (w / 2 - cw / 2 - cw * 0.3), -0.04, 0.15, cw * 0.25, h * 0.9, 0.03)
        # um objeto de casa
        item = r.randrange(5)
        fz = -h / 2 + 0.06
        if item == 0 and h > 0.9:          # luminária de pé
            x = r.uniform(-w * 0.2, w * 0.2)
            Bx('Metal', x, fz + h * 0.3, 0.14, 0.04, h * 0.6, 0.04)
            Bx('Lamp', x, fz + h * 0.62, 0.14, 0.3, 0.22, 0.22)
        elif item == 1:                     # planta em vaso
            x = r.uniform(-w * 0.25, w * 0.25)
            Bx('Pot', x, fz + 0.14, 0.14, 0.22, 0.28, 0.18)
            Bx('Leaf', x, fz + 0.42, 0.14, 0.38, 0.32, 0.2)
        elif item == 2 and w > 1.1:         # estante com livros
            sw = min(w * 0.45, 0.9)
            x = r.choice((-1, 1)) * (w / 2 - sw / 2 - cw * 0.6)
            sh = min(h * 0.75, 1.3)
            Bx('Wood', x, fz + sh / 2, 0.08, sw, sh, 0.12)
            for k in range(3):
                z = fz + 0.12 + k * sh / 3
                bx = x - sw / 2 + 0.06
                while bx < x + sw / 2 - 0.08:
                    bw = r.uniform(0.04, 0.08)
                    Bx(r.choice(('Accent', 'Curtain', 'Trim', 'Glass')), bx + bw / 2, z + 0.1, 0.15, bw, 0.2, 0.04)
                    bx += bw + 0.01
        elif item == 3:                     # quadro na parede
            Bx('Wood', r.uniform(-0.15, 0.15) * w, h * 0.12, 0.03, min(0.5, w * 0.35), min(0.36, h * 0.3), 0.03)
            Bx('Accent', r.uniform(-0.02, 0.02), h * 0.12, 0.05, min(0.4, w * 0.28), min(0.27, h * 0.22), 0.02)
        else:                               # luminária de teto
            Bx('Lamp', 0, h / 2 - 0.12, D * 0.5, 0.36, 0.08, 0.18)
        # vidro + montantes por fora
        Bx('Glass', 0, 0, D, w, h, 0.03)
        for i in range(1, panes):
            Bx(frame, -w / 2 + w * i / panes, 0, D + 0.03, 0.06, h, 0.06)
        if bars:
            n = max(3, int(w / 0.14))
            for i in range(1, n):
                Bx('Metal', -w / 2 + w * i / n, 0, D + 0.14, 0.03, h + 0.08, 0.03)
            for dz in (-h / 2 + 0.1, h / 2 - 0.1):
                Bx('Metal', 0, dz, D + 0.14, w + 0.06, 0.03, 0.03)
        if sill:
            Bx(frame, 0, -h / 2 - 0.13, D + 0.12, w + 0.4, 0.08, 0.26)
        if hood:
            Bx(hood, 0, h / 2 + 0.22, D + 0.2, w + 0.3, 0.06, 0.42)
        if shutter:
            Bx(shutter, -w / 2 - 0.45, 0, 0.12, 0.5, h + 0.2, 0.22)

    def shoji(self, face, u, zc, w, h, half, frame, paper, nx=4, ny=6):
        def P(du, dz, dn):
            if face == 'front': return (u + du, -half - dn, zc + dz)
            if face == 'back': return (-(u + du), half + dn, zc + dz)
            if face == 'left': return (-half - dn, -(u + du), zc + dz)
            return (half + dn, u + du, zc + dz)
        side = face in ('left', 'right')

        def Bx(g, du, dz, dn, sw, sh, sd):
            self.box(g, P(du, dz, dn), (sd, sw, sh) if side else (sw, sd, sh))
        Bx(paper, 0, 0, 0.02, w, h, 0.05)
        Bx(frame, 0, h / 2, 0.06, w + 0.12, 0.1, 0.1)
        Bx(frame, 0, -h / 2, 0.06, w + 0.12, 0.1, 0.1)
        for i in range(nx + 1):
            Bx(frame, -w / 2 + w * i / nx, 0, 0.06, 0.07 if i % nx else 0.1, h, 0.08)
        for j in range(1, ny):
            Bx(frame, 0, -h / 2 + h * j / ny, 0.05, w, 0.04, 0.06)

    def pine(self, x, y, s=1.0, trunk='Bark', leaf='Pine', seed=0):
        import random
        r = random.Random(seed)
        h = 3.2 * s
        pts = [(x, y, 0), (x + 0.4 * s, y + 0.1 * s, h * 0.4), (x - 0.3 * s, y + 0.3 * s, h * 0.75), (x + 0.2 * s, y, h)]
        for a, b2 in zip(pts, pts[1:]):
            A, Bv = Vector(a), Vector(b2)
            d = Bv - A
            mid = (A + Bv) / 2
            self.box(trunk, mid, (0.28 * s, 0.28 * s, d.length), rz=math.atan2(d.y, d.x), ry=math.atan2(math.hypot(d.x, d.y), d.z))
        pads = [(0.0, 0.0, h + 0.2, 2.6), (1.0, 0.4, h * 0.7, 2.0), (-1.1, 0.5, h * 0.85, 1.8), (0.6, -0.6, h * 0.5, 1.6), (-0.5, -0.5, h * 1.1, 1.4)]
        for dx, dy, z, d in pads:
            self.blob(leaf, (x + dx * s, y + dy * s, z), (d * s, d * s * (0.8 + r.random() * 0.3), 0.55 * s), seg=8, rings=4)

    def round_tree(self, x, y, s=1.0, trunk='Bark', leaf='Leaf', seed=0):
        import random
        r = random.Random(seed)
        self.cyl(trunk, (x, y, 1.4 * s), 0.16 * s, 2.8 * s, seg=6)
        for i in range(4):
            self.blob(leaf, (x + r.uniform(-0.6, 0.6) * s, y + r.uniform(-0.6, 0.6) * s, (2.9 + r.uniform(0, 1.1)) * s),
                      (2.0 * s, 2.0 * s, 1.6 * s), seg=8, rings=5)

    # ---------- finalize ----------
    def build(self, col, outline_keys, bevel_keys=(), outline=OUTLINE):
        made = {}
        for k, bm in self.G.items():
            if len(bm.faces) == 0:
                continue
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            name = "%s_%s" % (self.prefix, k)
            me = bpy.data.meshes.new(name)
            bm.to_mesh(me)
            me.materials.append(get_mat("MK_%s_%s" % (self.prefix, k), self.pal[k]))
            ob = bpy.data.objects.new(name, me)
            col.objects.link(ob)
            if k in bevel_keys:
                bv = ob.modifiers.new("Bevel", "BEVEL")
                bv.width = 0.025
                bv.segments = 1
                bv.limit_method = 'ANGLE'
            made[name] = self.pal[k]
        # outline hull
        out = bmesh.new()
        for k in outline_keys:
            bm = self.G.get(k)
            if bm is None or len(bm.faces) == 0:
                continue
            tmp = bm.copy()
            bmesh.ops.remove_doubles(tmp, verts=tmp.verts, dist=0.001)
            tmp.normal_update()
            for v in tmp.verts:
                v.co = v.co + v.normal * outline
            me = bpy.data.meshes.new("tmp")
            tmp.to_mesh(me)
            out.from_mesh(me)
            bpy.data.meshes.remove(me)
            tmp.free()
        if len(out.faces):
            for f in out.faces:
                f.normal_flip()
            name = "%s_Outline" % self.prefix
            me = bpy.data.meshes.new(name)
            out.to_mesh(me)
            ink = get_mat("MK_Ink", "1E1A24")
            ink.use_backface_culling = True
            me.materials.append(ink)
            ob = bpy.data.objects.new(name, me)
            col.objects.link(ob)
            made[name] = "1E1A24"
        out.free()
        return made


def planar_uv(ob, su=4.0, sv=8.0):
    """UV por face: U na horizontal ao longo da face, V para cima (paredes: V = altura/8 m)."""
    me = ob.data
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    Z = Vector((0, 0, 1))
    for poly in me.polygons:
        n = poly.normal
        if abs(n.z) > 0.97:
            tng, btg = Vector((1, 0, 0)), Vector((0, 1, 0))
        else:
            tng = Z.cross(n).normalized()
            btg = n.cross(tng).normalized()
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if abs(n.z) <= 0.97 and abs(n.z) < 0.2:      # parede vertical: V absoluto pela altura
                uv.data[li].uv = (co.dot(tng) / su, co.z / sv)
            else:
                uv.data[li].uv = (co.dot(tng) / su, co.dot(btg) / sv)


def tri_count(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    res = {}
    for o in objs:
        e = o.evaluated_get(dg).to_mesh()
        res[o.name] = sum(len(p.vertices) - 2 for p in e.polygons)
        o.evaluated_get(dg).to_mesh_clear()
    return res


def export(col, path, colors_json):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    obs = [o for o in col.objects if o.type == 'MESH']
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=True,
                              export_cameras=False, export_lights=False, export_yup=True)
    with open(colors_json, 'w') as f:
        json.dump(colors_json_data(col), f, indent=1)
    return tri_count(obs)


def colors_json_data(col):
    data = {}
    for o in col.objects:
        if o.type != 'MESH' or not o.data.materials:
            continue
        m = o.data.materials[0]
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        c = b.inputs[0].default_value

        def to_srgb(x):
            return 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055
        data[o.name] = "%02X%02X%02X" % tuple(int(round(max(0, min(1, to_srgb(c[i]))) * 255)) for i in range(3))
    return data
