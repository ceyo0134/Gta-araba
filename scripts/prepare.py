"""
GLB modelini GTA V araci icin hazirlar (Blender + Sollumz, arayuzsuz).
Adimlar: ice aktar -> yonlendir/olcekle/ortala -> tekerlekleri ayir -> Sollumz fragment kur -> CodeWalker XML'e aktar.
Her adim hata verse bile devam eder; ayrintilar loglara yazilir.
"""
import os
import sys
import shutil
import traceback

import bpy
import numpy as np
from mathutils import Vector, Matrix

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "out")
MODEL = os.path.join(ROOT, "model", "skyline_r34.glb")
NAME = "ceyocar"
TARGET_LENGTH = 4.6  # metre (gercek R34 ~4.6 m)
HOOD_TEXT = "ceyo0134"


def log(*a):
    print("[prepare]", *a, flush=True)


def step(title):
    def deco(fn):
        def wrap(*a, **k):
            log(f"=== {title} ===")
            try:
                return fn(*a, **k)
            except Exception:
                log("HATA:", title)
                traceback.print_exc()
                sys.stdout.flush()
                return None
        return wrap
    return deco


os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- Sollumz
bpy.ops.wm.read_factory_settings(use_empty=True)
addons = bpy.utils.user_resource("SCRIPTS", path="addons", create=True)
dst = os.path.join(addons, "Sollumz")
shutil.rmtree(dst, ignore_errors=True)
shutil.copytree(os.path.join(ROOT, "Sollumz"), dst, ignore=shutil.ignore_patterns(".git", "tests"))
if addons not in sys.path:
    sys.path.insert(0, addons)
log("addons klasoru:", addons, "| Sollumz __init__ var:", os.path.exists(os.path.join(dst, "__init__.py")))
bpy.ops.preferences.addon_enable(module="Sollumz")
log("Blender", bpy.app.version_string, "| Sollumz acik:", "Sollumz" in bpy.context.preferences.addons)

from Sollumz.sollumz_properties import SollumType  # noqa: E402
from Sollumz.tools.blenderhelper import (  # noqa: E402
    create_blender_object, create_empty_object, add_child_of_bone_constraint,
)


# ------------------------------------------------------------------ yardimcilar
def mesh_objs():
    return [o for o in bpy.data.objects if o.type == "MESH"]


def world_verts(obj):
    me = obj.data
    n = len(me.vertices)
    a = np.empty(n * 3, dtype=np.float32)
    me.vertices.foreach_get("co", a)
    a = a.reshape(n, 3)
    m = np.array(obj.matrix_world, dtype=np.float32)
    return a @ m[:3, :3].T + m[:3, 3]


def all_bounds(objs):
    lo = np.array([1e9] * 3)
    hi = np.array([-1e9] * 3)
    for o in objs:
        v = world_verts(o)
        if len(v):
            lo = np.minimum(lo, v.min(0))
            hi = np.maximum(hi, v.max(0))
    return lo, hi


def select_only(objs, active=None):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active or objs[0]


@step("1) GLB ice aktar")
def import_model():
    bpy.ops.import_scene.gltf(filepath=MODEL)
    ms = mesh_objs()
    for o in ms:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
    for o in list(bpy.data.objects):
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    select_only(mesh_objs())
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    lo, hi = all_bounds(mesh_objs())
    log("parca:", len(mesh_objs()), "| sinirlar:", lo.round(3), hi.round(3), "boyut:", (hi - lo).round(3))


@step("2) Yonlendir, olcekle, ortala")
def orient_scale_center():
    ms = mesh_objs()
    lo, hi = all_bounds(ms)
    size = hi - lo
    # Uzun eksen Y olmali
    if size[0] > size[1]:
        log("uzun eksen X, 90 derece donduruluyor")
        r = Matrix.Rotation(np.pi / 2, 4, "Z")
        for o in ms:
            o.matrix_world = r @ o.matrix_world
        select_only(ms)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        lo, hi = all_bounds(ms)
        size = hi - lo
    # Cati (tavan) arkaya dogru kayiktir -> arka +Y ise 180 derece dondur (on +Y olmali)
    allv = np.vstack([world_verts(o) for o in ms])
    zthr = lo[2] + size[2] * 0.88
    roof_y = allv[allv[:, 2] > zthr][:, 1].mean()
    ctr_y = (lo[1] + hi[1]) / 2
    log("tavan y:", round(float(roof_y), 3), "merkez y:", round(float(ctr_y), 3))
    if roof_y > ctr_y:
        log("arka +Y tarafinda, 180 derece donduruluyor")
        c = Vector(((lo[0] + hi[0]) / 2, ctr_y, 0))
        r = Matrix.Translation(c) @ Matrix.Rotation(np.pi, 4, "Z") @ Matrix.Translation(-c)
        for o in ms:
            o.matrix_world = r @ o.matrix_world
    s = TARGET_LENGTH / float(size[1])
    log("olcek:", round(s, 4))
    for o in ms:
        o.matrix_world = Matrix.Scale(s, 4) @ o.matrix_world
    select_only(ms)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    lo, hi = all_bounds(ms)
    log("yeni boyut:", (hi - lo).round(3))


@step("3) Loose parcalara bol")
def split_loose():
    for o in mesh_objs():
        select_only([o])
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.separate(type="LOOSE")
        bpy.ops.object.mode_set(mode="OBJECT")
    log("toplam parca:", len(mesh_objs()))


def cluster_1d(vals, tol):
    vals = sorted(vals)
    groups = [[vals[0]]]
    for v in vals[1:]:
        if v - groups[-1][-1] <= tol:
            groups[-1].append(v)
        else:
            groups.append([v])
    return [sum(g) / len(g) for g in groups]


@step("4) Tekerlekleri bul ve ayir")
def separate_wheels():
    ms = mesh_objs()
    lo, hi = all_bounds(ms)
    cx = (lo[0] + hi[0]) / 2
    info = []
    for o in ms:
        v = world_verts(o)
        if len(v) < 8:
            continue
        a, b = v.min(0), v.max(0)
        info.append((o, (a + b) / 2, b - a))
    # tekerlek adaylari: ~0.55-0.75 m capli, yanlarda, yere yakin
    cand = [(o, c, s) for o, c, s in info
            if 0.35 < s[1] < 0.9 and 0.35 < s[2] < 0.9 and s[0] < 0.5 and abs(c[0] - cx) > 0.5 and c[2] < 0.9 * 0.5 + 0.5]
    log("tekerlek adayi parca:", len(cand))
    if not cand:
        return None
    ctr_y = (lo[1] + hi[1]) / 2
    groups = {"wheel_lf": [], "wheel_rf": [], "wheel_lr": [], "wheel_rr": []}
    for o, c, s in cand:
        front = c[1] > ctr_y
        left = c[0] < cx
        groups[("wheel_l" if left else "wheel_r") + ("f" if front else "r")].append((o, c, s))
    wheel_objs = []
    centers = {}
    for name, items in groups.items():
        log(name, "parca:", len(items))
        if not items:
            continue
        # teker merkezi: en buyuk capli (en yuksek) parcanin merkezi
        big = max(items, key=lambda t: t[2][2])
        D = float(big[2][2])
        bc = big[1]
        # sadece tekerlekle ayni merkezli ve lastik capini asmayan parcalar (jant, lastik, disk);
        # merkez disi parcalar (camurluk astari vb.) govdede kalir, yoksa oyunda tekerlekle doner
        good = [t for t in items
                if abs(t[1][1] - bc[1]) < 0.2 * D and abs(t[1][2] - bc[2]) < 0.2 * D and abs(t[1][0] - bc[0]) < 0.35
                and t[2][1] <= 1.08 * D and t[2][2] <= 1.08 * D]
        dropped = [t for t in items if t not in good]
        if dropped:
            log(name, "merkez disi parca govdeye birakildi:", len(dropped),
                [([round(float(x), 2) for x in t[1]], [round(float(x), 2) for x in t[2]]) for t in dropped][:6])
        items = good
        centers[name] = Vector((float(bc[0]), float(bc[1]), float(bc[2])))
        objs = [t[0] for t in items]
        select_only(objs)
        bpy.ops.object.join()
        w = bpy.context.view_layer.objects.active
        w.name = name
        w.data.name = name
        wheel_objs.append(w)
        log(name, "merkez:", [round(x, 3) for x in centers[name]], "capi:", round(float(big[2][2]), 3))
    rest = [o for o in mesh_objs() if o not in wheel_objs]
    select_only(rest)
    bpy.ops.object.join()
    ch = bpy.context.view_layer.objects.active
    ch.name = "chassis"
    ch.data.name = "chassis"
    log("chassis malzeme sayisi:", len(ch.data.materials), "| poligon:", len(ch.data.polygons))
    return centers


@step("5) Merkezle (aks ortasi = orijin, teker merkezi z=0)")
def recenter(centers):
    wheels = [o for o in mesh_objs() if o.name.startswith("wheel_")]
    ch = bpy.data.objects["chassis"]
    cx = (centers["wheel_lf"].x + centers["wheel_rf"].x) / 2 if "wheel_lf" in centers and "wheel_rf" in centers else 0.0
    fy = max(c.y for c in centers.values())
    ry = min(c.y for c in centers.values())
    cy = (fy + ry) / 2
    cz = sum(c.z for c in centers.values()) / len(centers)
    off = Vector((-cx, -cy, -cz))
    for o in mesh_objs():
        o.location += off
    select_only(mesh_objs())
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for k in centers:
        centers[k] = centers[k] + off
    log("kaydirma:", [round(x, 3) for x in off], "| dingil mesafesi:", round(fy - ry, 3))
    # tekerlek orijinini teker merkezine tasi
    for name, c in centers.items():
        o = bpy.data.objects[name]
        o.data.transform(Matrix.Translation(-c))
        o.location = c
    lo, hi = all_bounds(mesh_objs())
    log("son sinirlar:", lo.round(3), hi.round(3))
    return centers


def _lin_to_srgb(c):
    c = max(0.0, min(1.0, float(c)))
    return 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1 / 2.4)) - 0.055


def _color_image(mat, rgba):
    img = bpy.data.images.new(f"{mat.name}_renk"[:40], 8, 8)
    px = [_lin_to_srgb(rgba[0]), _lin_to_srgb(rgba[1]), _lin_to_srgb(rgba[2]), 1.0]
    img.pixels = px * 64
    try:
        img.pack()
    except Exception:
        traceback.print_exc()
    return img


def simplify_material(mat):
    """Base Color'i dogrudan bir gorsel dugume bagla. Gorsel yoksa malzemenin rengiyle 8x8 bir doku uret."""
    if not mat or not mat.use_nodes:
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return
    inp = bsdf.inputs["Base Color"]
    if inp.is_linked and inp.links[0].from_node.type == "TEX_IMAGE" and inp.links[0].from_node.image:
        return
    img = None
    if inp.is_linked:
        seen, stack = set(), [inp.links[0].from_node]
        while stack:
            n = stack.pop()
            if n in seen:
                continue
            seen.add(n)
            if n.type == "TEX_IMAGE" and n.image:
                img = n
                break
            for i in n.inputs:
                for l in i.links:
                    stack.append(l.from_node)
    if img is not None:
        nt.links.new(img.outputs["Color"], inp)
        log("malzeme sadelestirildi (gorsel dugume baglandi):", mat.name)
        return
    rgba = list(inp.default_value)
    if inp.is_linked:
        nt.links.remove(inp.links[0])
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _color_image(mat, rgba)
    nt.links.new(tex.outputs["Color"], inp)
    log("renk dokusu uretildi:", mat.name, [round(x, 3) for x in rgba[:3]])


def shrink_and_embed(parts, max_size=1024):
    """Dokulari en fazla max_size piksele indir ve Sollumz'da gomulu isaretle."""
    seen = set()
    n = 0
    for p in parts:
        for mat in p.data.materials:
            if not mat or not mat.use_nodes:
                continue
            for node in mat.node_tree.nodes:
                if node.type != "TEX_IMAGE" or not node.image:
                    continue
                node.texture_properties.embedded = True
                n += 1
                img = node.image
                if img.name in seen:
                    continue
                seen.add(img.name)
                w, h = img.size
                if max(w, h) > max_size:
                    k = max_size / max(w, h)
                    img.scale(max(4, int(w * k)), max(4, int(h * k)))
                    try:
                        img.pack()
                    except Exception:
                        traceback.print_exc()
                log("doku:", img.name, (w, h), "->", tuple(img.size))
    log("gomulu doku dugumu:", n, "| farkli resim:", len(seen))


@step("5b) Kaputa yazi ekle")
def add_hood_text(centers):
    from mathutils import Quaternion
    ch = bpy.data.objects["chassis"]
    front_y = max(c.y for c in centers.values())
    y0 = front_y + 0.15
    hits = []
    for dy in (-0.25, 0.0, 0.25):
        ok, loc, nrm, _ = ch.ray_cast(Vector((0.0, y0 + dy, 3.0)), Vector((0, 0, -1)), distance=6.0)
        log("kaput isini:", round(y0 + dy, 3), ok, [round(x, 3) for x in loc] if ok else None, [round(x, 3) for x in nrm] if ok else None)
        if ok:
            hits.append((loc, nrm))
    if not hits:
        log("kaput bulunamadi, yazi eklenmedi")
        return
    loc = sum((h[0] for h in hits), Vector()) / len(hits)
    nrm = sum((h[1] for h in hits), Vector()).normalized()
    bpy.ops.object.text_add(location=(0, 0, 0))
    t = bpy.context.active_object
    t.data.body = HOOD_TEXT
    t.data.align_x = "CENTER"
    t.data.align_y = "CENTER"
    t.data.extrude = 0.02
    bpy.ops.object.convert(target="MESH")
    t = bpy.context.active_object
    t.name = "hood_text"
    s = 0.85 / max(t.dimensions.x, 1e-6)
    t.scale = (s, s, s)
    select_only([t])
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    rot = Vector((0, 0, 1)).rotation_difference(nrm)
    t.rotation_mode = "QUATERNION"
    t.rotation_quaternion = rot
    t.location = loc + nrm * 0.004
    select_only([t])
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    # beyaz, dokulu malzeme (Sollumz dokusuz malzemeyi sevmez)
    mat = bpy.data.materials.new("hood_text")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    img = bpy.data.images.new("hood_text_white", 4, 4)
    img.pixels = [0.96] * (4 * 4 * 4)
    try:
        img.pack()
    except Exception:
        traceback.print_exc()
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    t.data.materials.clear()
    t.data.materials.append(mat)
    select_only([ch, t], active=ch)
    bpy.ops.object.join()
    ch = bpy.data.objects["chassis"]
    log("yazi eklendi:", HOOD_TEXT, "| chassis malzeme:", len(ch.data.materials), "| poligon:", len(ch.data.polygons))


@step("5c) Onizleme goruntuleri (Cycles CPU)")
def render_previews():
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 24
    sc.render.resolution_x = 900
    sc.render.resolution_y = 520
    sc.render.film_transparent = False
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.6, 0.7, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 1.2
    sc.world = w
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 4
    so = bpy.data.objects.new("sun", sun)
    so.rotation_euler = (0.9, 0.2, 0.6)
    sc.collection.objects.link(so)
    cam_d = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    tgt = bpy.data.objects.new("tgt", None)
    sc.collection.objects.link(tgt)
    con = cam.constraints.new("TRACK_TO")
    con.target = tgt
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    shots = {
        "prev_hood": ((0.0, -1.2, 3.6), (0.0, 1.5, 0.9), 40),
        "prev_3q": ((-5.2, -5.4, 2.6), (0.0, 0.0, 0.5), 35),
        "prev_rear_view": ((0.0, -6.5, 2.2), (0.0, 1.0, 0.7), 35),
    }
    for name, (loc, look, lens) in shots.items():
        cam.location = loc
        tgt.location = look
        cam_d.lens = lens
        sc.render.filepath = os.path.join(OUT, name + ".png")
        bpy.ops.render.render(write_still=True)
        log("onizleme:", name, os.path.exists(sc.render.filepath))
    for o in (cam, tgt, so):
        bpy.data.objects.remove(o, do_unlink=True)


WHEEL_DIMS = {}
SEATS = {"seat_dside_f": Vector((-0.37, -0.30, 0.05)), "seat_pside_f": Vector((0.37, -0.30, 0.05))}


@step("6) Sollumz fragment kur")
def build_fragment(centers):
    # Sag tekerlek modelleri silinir: oyun wheel_lf / wheel_lr modelini aynalayip kullanir
    for name in list(centers):
        o = bpy.data.objects.get(name)
        if o is not None:
            WHEEL_DIMS[name] = Vector(o.dimensions)
            log(name, "boyut (x,y,z):", [round(x, 3) for x in o.dimensions])
    for name in ("wheel_rf", "wheel_rr"):
        o = bpy.data.objects.get(name)
        if o is not None:
            bpy.data.objects.remove(o, do_unlink=True)
    keep = [n for n in ("wheel_lf", "wheel_lr") if bpy.data.objects.get(n) is not None]
    parts = [bpy.data.objects["chassis"]] + [bpy.data.objects[n] for n in keep]
    select_only(parts)
    bpy.ops.sollumz.converttodrawablemodel()
    parts = [bpy.data.objects[o.name] for o in parts]
    for p in parts:
        log("model:", p.name, p.sollum_type)
    from Sollumz.ydr.operators.materials import MaterialConverter
    for p in parts:
        for mat in p.data.materials:
            simplify_material(mat)
    for p in parts:
        for mat in list(p.data.materials):
            try:
                MaterialConverter(p, mat).convert("default.sps")
            except Exception:
                log("malzeme donusturulemedi:", p.name, mat.name if mat else None)
                traceback.print_exc()

    select_only(parts)
    for op in ("uv_maps_rename_by_order", "uv_maps_add_missing", "color_attrs_rename_by_order", "color_attrs_add_missing"):
        try:
            getattr(bpy.ops.sollumz, op)()
        except Exception:
            log("operator hatasi:", op)
            traceback.print_exc()

    shrink_and_embed(parts)

    # Kemikler Sollumz gibi +Y yonunde: dondurme yok (oyunda model dik/dondurulmus cikmasin)
    arm = bpy.data.armatures.new("skel")
    frag = create_blender_object(SollumType.FRAGMENT, NAME, object_data=arm)
    select_only([frag])
    bpy.ops.object.mode_set(mode="EDIT")
    root = arm.edit_bones.new("chassis")
    root.head = Vector((0, 0, 0))
    root.tail = Vector((0, 0.1, 0))
    for name, c in list(centers.items()) + list(SEATS.items()):
        b = arm.edit_bones.new(name)
        b.head = c
        b.tail = c + Vector((0, 0.1, 0))
        b.roll = 0.0
        b.parent = root
    bpy.ops.object.mode_set(mode="OBJECT")
    for name in ["chassis"] + list(centers):
        arm.bones[name].sollumz_use_physics = True

    drawable = create_empty_object(SollumType.DRAWABLE, NAME)
    drawable.parent = frag
    for p in parts:
        p.parent = drawable
        # kemige bagli nesnenin kendi donusumu sifir olmali (mesh zaten kemik merkezine gore)
        p.matrix_parent_inverse = Matrix()
        p.location = (0, 0, 0)
        p.rotation_euler = (0, 0, 0)
        p.scale = (1, 1, 1)
        add_child_of_bone_constraint(p, frag, p.name)
        if p.name.startswith("wheel_"):
            p.sollumz_is_physics_child_mesh = True
    log("fragment hazir:", frag.name, "| kemikler:", [(b.name, b.bone_properties.get_tag(), b.sollumz_use_physics) for b in arm.bones])
    return frag


VEH_TYPE = ("vehicle_not_bvh",)
VEH_INCLUDE = ("map_weapon", "map_dynamic", "map_animal", "map_cover", "map_vehicle", "vehicle_not_bvh", "vehicle_bvh",
               "ped", "ragdoll", "animal", "animal_ragdoll", "object", "plant", "projectile", "explosion",
               "forklift_forks", "test_weapon", "test_camera", "test_ai", "test_script", "glass")


def set_veh_flags(obj):
    for f in VEH_TYPE:
        if hasattr(obj.composite_flags1, f):
            setattr(obj.composite_flags1, f, True)
        else:
            log("bayrak yok (1):", f)
    for f in VEH_INCLUDE:
        if hasattr(obj.composite_flags2, f):
            setattr(obj.composite_flags2, f, True)
        else:
            log("bayrak yok (2):", f)


@step("7) Carpisma: govde kutusu + teker diskleri (malzemeli, kemige bagli)")
def add_collision(frag, centers):
    from Sollumz.ybn.collision_materials import create_collision_material_from_index, collisionmats
    from Sollumz.tools.meshhelper import create_box, create_disc
    idx = {m.name: i for i, m in enumerate(collisionmats)}
    log("malzeme indeksleri: CAR_METAL", idx.get("CAR_METAL"), "RUBBER", idx.get("RUBBER"))

    comp = create_empty_object(SollumType.BOUND_COMPOSITE, NAME + ".col")
    comp.parent = frag

    lo, hi = all_bounds([bpy.data.objects["chassis"]])
    size = Vector((hi[0] - lo[0], hi[1] - lo[1], (hi[2] - lo[2]) * 0.8))
    center = Vector(((hi[0] + lo[0]) / 2, (hi[1] + lo[1]) / 2, (hi[2] + lo[2]) / 2 - 0.1 * (hi[2] - lo[2])))
    box = create_blender_object(SollumType.BOUND_BOX, name="chassis.col")
    create_box(box.data, 1, Matrix.Diagonal(size.to_4d()))
    box.parent = comp
    box.matrix_local = Matrix.Translation(center)
    box.data.materials.append(create_collision_material_from_index(idx["CAR_METAL"]))
    set_veh_flags(box)
    box.child_properties.mass = 1350.0
    add_child_of_bone_constraint(box, frag, "chassis")
    log("govde kutusu:", [round(x, 3) for x in size], "merkez:", [round(x, 3) for x in center])

    for name in centers:
        d = WHEEL_DIMS.get(name) or WHEEL_DIMS.get("wheel_lf")
        radius = float(max(d.y, d.z)) * 0.5
        width = float(min(max(d.x, 0.12), 0.3))
        disc = create_blender_object(SollumType.BOUND_DISC, name=f"{name}.col")
        create_disc(disc.data, radius=radius, length=width)
        disc.parent = comp
        disc.matrix_local = Matrix()
        disc.data.materials.append(create_collision_material_from_index(idx["RUBBER"]))
        set_veh_flags(disc)
        disc.child_properties.mass = 20.0
        add_child_of_bone_constraint(disc, frag, name)
        log(name, "disk yaricap:", round(radius, 3), "genislik:", round(width, 3))
    for o in comp.children_recursive:
        o.hide_render = True


@step("8) Sollumz ile CodeWalker XML'e aktar")
def export_xml(frag):
    from Sollumz.sollumz_preferences import get_addon_preferences
    prefs = get_addon_preferences(bpy.context)
    ex = prefs.export_settings
    cli = os.environ.get("COMPRESSONATOR_CLI", "")
    try:
        tc = prefs.texture_compressor
        if cli and os.path.exists(cli):
            tc.compressonator_executable_path = cli
            tc.compressor = "COMPRESSONATOR"
            tc.cache_directory = ""
        log("doku sikistirici:", tc.compressor, cli, os.path.exists(cli) if cli else False)
    except Exception:
        traceback.print_exc()
    try:
        ex.target_formats = {"CWXML"}
        ex.target_versions = {"GEN8"}
        ex.limit_to_selected = True
    except Exception:
        traceback.print_exc()
    objs = [frag] + list(frag.children_recursive)
    select_only(objs, active=frag)
    res = bpy.ops.sollumz.export_assets(directory=OUT, direct_export=True)
    log("export sonucu:", res)
    for dp, _, fs in os.walk(OUT):
        for f in fs:
            p = os.path.join(dp, f)
            log("cikti:", os.path.relpath(p, ROOT), os.path.getsize(p), "bayt")


@step("9) Cikan yft.xml'i kontrol et")
def verify_xml():
    import xml.etree.ElementTree as ET
    path = os.path.join(OUT, NAME + ".yft.xml")
    if not os.path.exists(path):
        for dp, _, fs in os.walk(OUT):
            for f in fs:
                if f.endswith(".yft.xml"):
                    path = os.path.join(dp, f)
    log("dosya:", path)
    root = ET.parse(path).getroot()
    for b in root.iter("Item"):
        n = b.find("Name")
        t = b.find("Tag")
        if n is not None and t is not None and b.find("Rotation") is not None:
            r = b.find("Rotation").attrib
            tr = b.find("Translation").attrib
            log("kemik:", n.text, "tag", t.get("value"), "rot", [r.get(k) for k in "xyzw"], "poz", [tr.get(k) for k in "xyz"])
    td = root.find(".//TextureDictionary")
    log("gomulu doku sayisi (yft):", len(td.findall("Item")) if td is not None else 0)
    phys = root.find("Physics")
    if phys is None:
        log("!!! Physics YOK")
        return
    lod = phys.find("LOD1")
    groups = lod.find("Groups")
    log("gruplar:", [(g.findtext("Name"), g.find("ParentIndex").get("value") if g.find("ParentIndex") is not None else None)
                     for g in groups.findall("Item")] if groups is not None else "YOK")
    ch = lod.find("Children")
    items = ch.findall("Item") if ch is not None else []
    log("fizik cocuk sayisi:", len(items))
    for it in items:
        dr = it.find("Drawable")
        nm = 0
        if dr is not None:
            nm = len(dr.findall(".//DrawableModelsHigh/Item"))
        log("  cocuk: grup", it.find("GroupIndex").get("value"), "kutle", it.find("PristineMass").get("value"), "model", nm)
    bounds = lod.find("Archetype/Bounds")
    if bounds is None:
        bounds = lod.find(".//Bounds")
    if bounds is not None:
        log("bounds tipi:", bounds.get("type"))
        kids = bounds.find("Children")
        for k in (kids.findall("Item") if kids is not None else []):
            mats = [m.findtext("Type") for m in k.findall("Materials/Item")]
            log("  bound:", k.get("type"), "malzeme:", mats, "bayrak1:", (k.findtext("CompositeFlags1") or "").strip()[:40])


if __name__ == "__main__":
    import_model()
    orient_scale_center()
    split_loose()
    cen = separate_wheels()
    if cen:
        cen = recenter(cen)
        add_hood_text(cen)
        frag = build_fragment(cen)
        if frag:
            add_collision(frag, cen)
            bpy.context.view_layer.update()
            render_previews()
            export_xml(frag)
            verify_xml()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "debug.blend"))
    log("bitti")
