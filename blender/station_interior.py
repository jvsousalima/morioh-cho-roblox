# Hollows the station for interiors (needs morioh_kit.py + station.py exec'd in the same globals).
# - hall, tower and arcade wing get an inner cavity (walls ~0.3 m thick);
# - windows get holes behind the glass (glass is made translucent in Roblox);
# - door openings: centre bay of the hall pavilion, tower door, open storefronts on the wing,
#   back door from the hall to the platform.
# Run: exec kit, station.py, this file (same globals), then col,_=run(); hollow(col); export(...)
# Interiors themselves (floors, furniture, partitions) are built in Roblox with parts.
import bpy, bmesh, math
from mathutils import Matrix

WINDOWS = []          # (face, x, y, zc, w, h, arch)
_orig_win = win       # noqa: F821  (defined by station.py)


def win(b, face, x, y, zc, w, h, arch=False, **kw):     # noqa: F811
    WINDOWS.append((face, x, y, zc, w, h, arch))
    return _orig_win(b, face, x, y, zc, w, h, arch=arch, **kw)


def _cutter(name, verts_fn):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    verts_fn(bm)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.display_type = 'WIRE'
    return ob


def box_cutter(name, x0, x1, y0, y1, z0, z1):
    def f(bm):
        res = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(x1 - x0, y1 - y0, z1 - z0), verts=res["verts"])
        bmesh.ops.translate(bm, vec=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), verts=res["verts"])
    return _cutter(name, f)


def oct_cutter(name, cx, cy, apothem, z0, z1):
    r = apothem / math.cos(math.pi / 8)
    def f(bm):
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=r, radius2=r, depth=z1 - z0)
        bmesh.ops.rotate(bm, verts=res["verts"], cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 8, 3, 'Z'))
        bmesh.ops.translate(bm, vec=(cx, cy, (z0 + z1) / 2), verts=res["verts"])
    return _cutter(name, f)


def window_cutters():
    cs = []
    for i, (face, x, y, zc, w, h, arch) in enumerate(WINDOWS):
        cw = w * 0.86
        top = zc + h / 2 - (w / 2 if arch else 0) + (w * 0.25 if arch else 0) - 0.08
        bot = zc - h / 2 + 0.1
        d = 0.9   # through the wall (walls are 0.3 thick after hollowing; generous depth)
        if face in ("S", "N"):
            cs.append(box_cutter(f"cutW{i}", x - cw / 2, x + cw / 2, y - d, y + d, bot, top))
        else:
            cs.append(box_cutter(f"cutW{i}", x - d, x + d, y - cw / 2, y + cw / 2, bot, top))
    return cs


def apply_cutters(objs, cutters):
    for ob in objs:
        if ob.type != 'MESH':
            continue
        for c in cutters:
            m = ob.modifiers.new("cut", 'BOOLEAN')
            m.operation = 'DIFFERENCE'
            m.solver = 'EXACT'
            m.use_hole_tolerant = True
            m.object = c
        bpy.context.view_layer.objects.active = ob
        for m in list(ob.modifiers):
            if m.type == 'BOOLEAN':
                bpy.ops.object.modifier_apply(modifier=m.name)


def delete_faces_in(ob, regions):
    """regions: callables c(Vector)->bool; deletes faces whose centre is inside any region."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    mw = ob.matrix_world
    dead = [f for f in bm.faces if any(r(mw @ f.calc_center_median()) for r in regions)]
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    bm.to_mesh(ob.data)
    bm.free()
    return len(dead)


def in_box(x0, x1, y0, y1, z0, z1):
    return lambda c: x0 <= c.x <= x1 and y0 <= c.y <= y1 and z0 <= c.z <= z1


def in_oct(cx, cy, ap, z0, z1):
    def f(c):
        if not (z0 <= c.z <= z1):
            return False
        dx, dy = c.x - cx, c.y - cy
        for k in range(8):
            a = math.pi / 8 + k * math.pi / 4 - math.pi / 8
            if dx * math.cos(a) + dy * math.sin(a) > ap:
                return False
        return True
    return f


# cavity / door boxes in metres (x0, x1, y0, y1, z0, z1)
CAV_HALL = (-7.7, 33.7, -6.2, 6.2, 1.2, 8.15)
CAV_WING = (-36.2, -19.8, -3.7, 4.7, 0.25, 4.95)
TOWER = (-15.0, -1.5, 3.55, 1.2, 13.45)
DOORS = [
    (11.85, 14.15, -9.0, -5.6, 1.2, 4.0),      # hall centre arch bay
    (12.0, 14.4, 5.6, 7.2, 1.2, 3.8),          # hall back door to the platform
    (-15.9, -14.1, -7.4, -4.4, 1.2, 2.85),     # tower front door
]


def shop_boxes():
    ax0, AW, n = -36.5, 17.0, 6
    out = []
    for i in range(n):
        x = ax0 + 0.5 + (i + 0.5) * (AW - 1.0) / n
        span = (AW - 1.0) / n - 0.9
        out.append((x - span / 2 + 0.05, x + span / 2 - 0.05, -4.8, -3.2, 0.3, 2.65))
    return out


def make_cutters():
    cutters = [box_cutter("cavHall", *CAV_HALL), oct_cutter("cavTower", *TOWER), box_cutter("cavWing", *CAV_WING)]
    cutters += [box_cutter(f"door{i}", *b) for i, b in enumerate(DOORS + shop_boxes())]
    cutters += window_cutters()
    return cutters


def hollow(col):
    by = {o.name.split(".")[0]: o for o in col.objects}
    solid = [by[k] for k in ("Stn_Wall", "Stn_Wall2", "Stn_Stone", "Stn_Outline") if k in by]
    thin = [by[k] for k in ("Stn_Trim", "Stn_Glass", "Stn_Wood", "Stn_Accent", "Stn_Accent2", "Stn_Gold",
                            "Stn_Metal") if k in by]
    cutters = [box_cutter("cavHall", *CAV_HALL), oct_cutter("cavTower", *TOWER), box_cutter("cavWing", *CAV_WING)]
    cutters += [box_cutter(f"door{i}", *b) for i, b in enumerate(DOORS + shop_boxes())]
    cutters += window_cutters()
    apply_cutters(solid, cutters)
    for c in cutters:
        bpy.data.objects.remove(c)
    # thin/overlapping meshes: drop faces inside the cavities and the door openings (glass stays in windows)
    shrink = 0.05
    regions = [in_box(CAV_HALL[0] + shrink, CAV_HALL[1] - shrink, CAV_HALL[2] + shrink, CAV_HALL[3] - shrink,
                      CAV_HALL[4] + shrink, CAV_HALL[5] - shrink),
               in_box(CAV_WING[0] + shrink, CAV_WING[1] - shrink, CAV_WING[2] + shrink, CAV_WING[3] - shrink,
                      CAV_WING[4] + shrink, CAV_WING[5] - shrink),
               in_oct(TOWER[0], TOWER[1], TOWER[2] - shrink, TOWER[3] + shrink, TOWER[4] - shrink)]
    regions += [in_box(*b) for b in DOORS + shop_boxes()]
    deleted = {o.name: delete_faces_in(o, regions) for o in thin}
    return deleted
