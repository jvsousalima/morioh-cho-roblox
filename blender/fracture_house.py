# Pré-quebra de uma variante de casa em blocos para o sistema de destruição.
# Uso no Blender: exec morioh_kit.py + house_variants.py antes; depois
#   fracture(variant_name, colors, cuts, out_glb, out_png)
# Cada bloco = 1 objeto (todas as cores via textura de paleta compartilhada).
import bpy, bmesh, math, random, json
from mathutils import Vector

PAL_N = 8          # paleta 8x8 blocos de 32px = 256x256
PAL_PX = 32


def hex_rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def write_png(path, w, h, rgb_rows):
    import zlib, struct
    raw = b"".join(bytes([0]) + bytes(r) for r in rgb_rows)
    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    sig = bytes([137, 80, 78, 71, 13, 10, 26, 10])
    data = sig + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    open(path, "wb").write(data)


def make_palette(names, colors, path):
    size = PAL_N * PAL_PX
    rows = [[0] * (size * 3) for _ in range(size)]
    slot = {}
    for i, n in enumerate(names):
        cx, cy = i % PAL_N, i // PAL_N          # cy = linha a partir do TOPO da imagem
        slot[n] = ((cx + 0.5) / PAL_N, 1 - (cy + 0.5) / PAL_N)   # UV com v=0 embaixo
        h = colors[n].lstrip('#')
        rgb = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
        for y in range(cy * PAL_PX, (cy + 1) * PAL_PX):
            for x in range(cx * PAL_PX, (cx + 1) * PAL_PX):
                rows[y][x * 3:x * 3 + 3] = rgb
    write_png(path, size, size, rows)
    return slot


def cell_planes(lo, hi, tilt):
    """6 planos (co, normal apontando para FORA) de uma caixa levemente inclinada."""
    planes = []
    for ax in range(3):
        for side, val in ((-1, lo[ax]), (1, hi[ax])):
            if val is None:
                continue
            n = Vector((0, 0, 0)); n[ax] = side
            # inclinação aleatória pequena para os cortes não parecerem grade
            t = tilt.get((ax, side), (0, 0))
            o = [a for a in range(3) if a != ax]
            # mesmo plano físico para os dois vizinhos: normal para fora = side*(eixo + t)
            n[o[0]] += side * t[0]; n[o[1]] += side * t[1]
            n.normalize()
            co = Vector((0, 0, 0)); co[ax] = val
            planes.append((co, n))
    return planes


def world_bm(src):
    bm = bmesh.new()
    bm.from_mesh(src.data)
    bm.transform(src.matrix_world)
    bm.faces.layers.int.new("cap")
    return bm


def cut_bm(bm, planes):
    """corta (no lugar) um bmesh pelos planos; faces de tampa ficam com cap=1"""
    cap = bm.faces.layers.int.get("cap") or bm.faces.layers.int.new("cap")
    for co, n in planes:
        if not bm.faces:
            break
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=n, clear_outer=True)
        cut_edges = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge) and e.is_valid]
        if cut_edges:
            try:
                out = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=cut_edges)
                for f in out.get('geom', []):
                    if isinstance(f, bmesh.types.BMFace):
                        f[cap] = 1
            except Exception:
                pass
    return bm


def bm_bounds(bm):
    if not bm.verts:
        return None
    xs = [v.co.x for v in bm.verts]; ys = [v.co.y for v in bm.verts]; zs = [v.co.z for v in bm.verts]
    return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


INK = "1e1a24"
OUTLINE_KEYS = ("Wall", "Wall2", "Roof", "Concrete", "Wood", "Accent", "Leaf", "Pot")


def add_hull(big, hull_src, uv, thick):
    """casco invertido (contorno de mangá). Faces de tampa (cortes) não ganham contorno:
    assim a casa inteira não fica riscada nas emendas dos bloquinhos."""
    cap = hull_src.faces.layers.int.get("cap")
    if cap:
        dead = [f for f in hull_src.faces if f[cap] == 1]
        if dead:
            bmesh.ops.delete(hull_src, geom=dead, context='FACES')
    if not hull_src.faces:
        return
    bmesh.ops.remove_doubles(hull_src, verts=hull_src.verts, dist=0.0005)
    hull_src.normal_update()
    for v in hull_src.verts:
        v.co = v.co + v.normal * thick
    bmesh.ops.reverse_faces(hull_src, faces=hull_src.faces[:])
    uvl = hull_src.loops.layers.uv.active or hull_src.loops.layers.uv.new("UVMap")
    for f in hull_src.faces:
        for l in f.loops:
            l[uvl].uv = uv
    me = bpy.data.meshes.new("tmp_hull")
    hull_src.to_mesh(me)
    big.from_mesh(me)
    bpy.data.meshes.remove(me)


def append_bm(dst, src):
    me = bpy.data.meshes.new("tmp")
    src.to_mesh(me)
    dst.from_mesh(me)
    bpy.data.meshes.remove(me)


def fracture(prefix, colors, cells, out_glb, out_png, skip=("Outline",), outline=0.08, min_faces=4):
    """cells: lista de (nome, lo, hi, tilt) agrupável por camada (lo z/hi z) e coluna (lo x/hi x).
    Corte hierárquico: camada -> coluna -> bloco (bem mais rápido com muitos bloquinhos)."""
    objs = [o for o in bpy.data.objects if o.name.startswith(prefix + "_") and o.type == 'MESH'
            and o.name[len(prefix) + 1:] not in skip and o.visible_get()]
    names = [o.name[len(prefix) + 1:] for o in objs]
    pal = {n: colors[prefix + "_" + n] for n in names}
    pal["Ink"] = INK
    # tom escuro de cada cor para o miolo dos cortes (o buraco parece buraco)
    for n in names:
        h = pal[n]
        pal[n + "_in"] = "".join("%02x" % int(int(h[i:i + 2], 16) * 0.62) for i in (0, 2, 4))
    slot = make_palette(names + ["Ink"] + [n + "_in" for n in names], pal, out_png)
    col = bpy.data.collections.get("Frac_Out") or bpy.data.collections.new("Frac_Out")
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    for o in list(col.objects):
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0:
            bpy.data.meshes.remove(me)
    mat = bpy.data.materials.get("FracPal") or bpy.data.materials.new("FracPal")
    base = {n: world_bm(o) for o, n in zip(objs, names)}
    rowcache, colcache = {}, {}
    meta = []
    for cname, lo, hi, tilt in cells:
        planes = cell_planes(lo, hi, tilt)
        zplanes = [p for p in planes if abs(p[1].z) > 0.9]
        xplanes = [p for p in planes if abs(p[1].x) > 0.5 and abs(p[1].z) < 0.9]
        yplanes = [p for p in planes if abs(p[1].y) > 0.5 and abs(p[1].z) < 0.9]
        rk = (lo[2], hi[2])
        if rk not in rowcache:
            rowcache.clear(); colcache.clear()
            rowcache[rk] = {n: cut_bm(base[n].copy(), zplanes) for n in names}
        ck = (rk, lo[0], hi[0])
        if ck not in colcache:
            colcache.clear()
            colcache[ck] = {n: cut_bm(rowcache[rk][n].copy(), xplanes) for n in names}
        big = bmesh.new()
        big.loops.layers.uv.new("UVMap")
        hull = bmesh.new()
        hull.faces.layers.int.new("cap")
        area = {}
        for n in names:
            src = colcache[ck][n]
            if not src.faces:
                continue
            bm = cut_bm(src.copy(), yplanes)
            if bm.faces:
                cl = bm.faces.layers.int.get("cap")
                area[n] = sum(f.calc_area() for f in bm.faces if not (cl and f[cl] == 1))
                if n in OUTLINE_KEYS:
                    append_bm(hull, bm)
                append_bm(big, bm)
                uvl = big.loops.layers.uv.active
                capl = big.faces.layers.int.get("cap")
                uv, uvin = slot[n], slot[n + "_in"]
                for f in big.faces:
                    if not f.tag:
                        f.tag = True
                        u = uvin if (capl and f[capl] == 1) else uv
                        for l in f.loops:
                            l[uvl].uv = u
            bm.free()
        if len(big.faces) < min_faces:
            big.free(); hull.free()
            continue
        bmesh.ops.remove_doubles(big, verts=big.verts, dist=0.0005)
        add_hull(big, hull, slot["Ink"], outline)
        hull.free()
        old = bpy.data.objects.get(cname)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)
        oldm = bpy.data.meshes.get(cname)
        if oldm:
            bpy.data.meshes.remove(oldm)
        me = bpy.data.meshes.new(cname)
        big.to_mesh(me)
        big.free()
        ob = bpy.data.objects.new(cname, me)
        ob.data.materials.append(mat)
        col.objects.link(ob)
        vs = [v.co for v in me.vertices]
        mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
        mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
        c = (mn + mx) / 2
        me.transform(__import__('mathutils').Matrix.Translation(-c))
        ob.location = c
        top = sorted(area.items(), key=lambda kv: -kv[1])[:3]
        meta.append({"name": cname, "tris": sum(len(p.vertices) - 2 for p in me.polygons),
                     "colors": [pal[n] for n, a in top if a > 0.01]})
    for b in base.values():
        b.free()
    bpy.ops.object.select_all(action='DESELECT')
    for o in col.objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=out_glb, use_selection=True, export_format='GLB',
                              export_materials='NONE', export_yup=True, export_apply=False, use_active_scene=True)
    return meta


def even_cuts(a, b, step):
    n = max(1, round((b - a) / step))
    return [a + (b - a) * i / n for i in range(1, n)]


def grid_cells(xs_rows, ys, zs, seed=7, jitter=0.25, tilt=0.07):
    """xs_rows: lista (por camada z) de cortes em X; ys: cortes em Y; zs: cortes em Z.
    Cada camada usa cortes X e Y deslocados aleatoriamente (aparência de rachadura)."""
    rnd = random.Random(seed)
    cells = []
    zb = [None] + list(zs) + [None]
    for r in range(len(zb) - 1):
        xb = [None] + [x + rnd.uniform(-jitter, jitter) for x in xs_rows[r]] + [None]
        yb = [None] + [y + rnd.uniform(-jitter, jitter) for y in ys[r]] + [None]
        # inclinação por corte (compartilhada pelos dois blocos vizinhos); só no plano horizontal
        xt = [(rnd.uniform(-tilt, tilt), 0.0) for _ in xb]
        yt = [(rnd.uniform(-tilt, tilt), 0.0) for _ in yb]
        for i in range(len(xb) - 1):
            for j in range(len(yb) - 1):
                tl = {(0, -1): xt[i], (0, 1): xt[i + 1], (1, -1): yt[j], (1, 1): yt[j + 1]}
                cells.append(("C%d_%d_%d" % (r, i, j), (xb[i], yb[j], zb[r]), (xb[i + 1], yb[j + 1], zb[r + 1]), tl))
    return cells


def nested_cells(bounds, xs, ys, zs, sub=(3, 3, 3), seed=7, jitter=0.22, tilt=0.08, fjit=0.04):
    """Grade em 2 níveis que se encaixam: blocos médios (C<R>_<I>_<J>) e mini blocos (F<z>_<x>_<y>)
    dentro de cada médio. Os cortes do médio são exatamente cortes do mini, então cada mini
    pertence a um único médio. Retorna (medium_cells, fine_cells, parent{fine: medium})."""
    rnd = random.Random(seed)
    (x0, x1), (y0, y1), (z0, z1) = bounds
    sx, sy, sz = sub
    zb = [z0] + list(zs) + [z1]
    medium, fine, parent = [], [], {}

    def planes(lo, hi, cuts, s):
        # médios: [(v, t)], com as pontas (bbox) sem inclinação
        med = [(lo, 0.0)] + [(c + rnd.uniform(-jitter, jitter), rnd.uniform(-tilt, tilt)) for c in cuts] + [(hi, 0.0)]
        fin, idx = [], []           # idx[i] = índice do plano mini que coincide com o médio i
        for i in range(len(med) - 1):
            idx.append(len(fin))
            fin.append(med[i])
            (va, ta), (vb, tb) = med[i], med[i + 1]
            for a in range(1, s):
                f = a / s
                fin.append((va + (vb - va) * f + rnd.uniform(-fjit, fjit), ta + (tb - ta) * f))
        idx.append(len(fin))
        fin.append(med[-1])
        return med, fin, idx

    def bound(lst, i):
        # plano da ponta (bbox) = sem limite
        return None if i == 0 or i == len(lst) - 1 else lst[i][0]

    fz = 0
    for R in range(len(zb) - 1):
        xm, xf, xi = planes(x0, x1, xs, sx)
        ym, yf, yi = planes(y0, y1, ys, sy)
        zlo, zhi = zb[R], zb[R + 1]
        zf = [zlo + (zhi - zlo) * a / sz for a in range(sz + 1)]
        for I in range(len(xm) - 1):
            for J in range(len(ym) - 1):
                tl = {(0, -1): (xm[I][1], 0.0), (0, 1): (xm[I + 1][1], 0.0),
                      (1, -1): (ym[J][1], 0.0), (1, 1): (ym[J + 1][1], 0.0)}
                medium.append(("C%d_%d_%d" % (R, I, J),
                               (bound(xm, I), bound(ym, J), None if R == 0 else zlo),
                               (bound(xm, I + 1), bound(ym, J + 1), None if R == len(zb) - 2 else zhi), tl))
        for c in range(sz):
            zl = None if (R == 0 and c == 0) else zf[c]
            zh = None if (R == len(zb) - 2 and c == sz - 1) else zf[c + 1]
            for i in range(len(xf) - 1):
                I = max(k for k in range(len(xi) - 1) if xi[k] <= i)
                for j in range(len(yf) - 1):
                    J = max(k for k in range(len(yi) - 1) if yi[k] <= j)
                    tl = {(0, -1): (xf[i][1], 0.0), (0, 1): (xf[i + 1][1], 0.0),
                          (1, -1): (yf[j][1], 0.0), (1, 1): (yf[j + 1][1], 0.0)}
                    name = "F%d_%d_%d" % (fz + c, i, j)
                    fine.append((name, (bound(xf, i), bound(yf, j), zl), (bound(xf, i + 1), bound(yf, j + 1), zh), tl))
                    parent[name] = "C%d_%d_%d" % (R, I, J)
        fz += sz
    return medium, fine, parent


def fracture_variant(prefix, colors, zs, out_dir, sub=(3, 3, 3), step=1.35, seed=7, do_medium=True, do_fine=True, parts=1):
    """Gera <V>_medium.glb + <V>_fine.glb + <V>_destruct.json (cores e pai de cada mini bloco).
    A coleção Frac_<V> precisa estar visível (as outras escondidas)."""
    import io, contextlib, os
    objs = [o for o in bpy.data.objects if o.name.startswith(prefix + "_") and o.type == 'MESH'
            and not o.name.endswith("Outline") and o.visible_get()]
    mn = [1e9] * 3; mx = [-1e9] * 3
    for o in objs:
        for v in o.bound_box:
            w = o.matrix_world @ Vector(v)
            for i in range(3):
                mn[i] = min(mn[i], w[i]); mx[i] = max(mx[i], w[i])
    pad = 0.05
    bounds = ((mn[0] - pad, mx[0] + pad), (mn[1] - pad, mx[1] + pad), (mn[2] - pad, mx[2] + pad))
    xs = even_cuts(bounds[0][0], bounds[0][1], step)
    ys = even_cuts(bounds[1][0], bounds[1][1], step)
    med, fine, parent = nested_cells(bounds, xs, ys, zs, sub=sub, seed=seed)
    jpath = os.path.join(out_dir, prefix + "_destruct.json")
    data = json.load(open(jpath)) if os.path.exists(jpath) else {}
    sink = io.StringIO()
    if do_medium:
        with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
            mm = fracture(prefix, colors, med, os.path.join(out_dir, prefix + "_medium.glb"),
                          os.path.join(out_dir, prefix + "_palette.png"), min_faces=6)
        data["medium"] = {m["name"]: ",".join(m["colors"]) for m in mm}
    if do_fine:
        # arquivo grande demais (> 20 MB) vai em partes: _fine.glb, _fine2.glb, ...
        mf = []
        n = len(fine)
        for k in range(parts):
            chunk = fine[k * n // parts:(k + 1) * n // parts]
            name = prefix + "_fine" + ("" if k == 0 else str(k + 1)) + ".glb"
            with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
                mf += fracture(prefix, colors, chunk, os.path.join(out_dir, name),
                               os.path.join(out_dir, prefix + "_palette.png"), min_faces=4, outline=0.05)
        data["fine"] = {m["name"]: ",".join(m["colors"]) for m in mf}
        data["parent"] = {m["name"]: parent[m["name"]] for m in mf}
    json.dump(data, open(jpath, "w"))
    return {k: len(v) for k, v in data.items()}
