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
        centers[name] = Vector((float(big[1][0]), float(big[1][1]), float(big[1][2])))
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


def simplify_material(mat):
    """Base Color girisi bir Mix vb. dugume bagliysa, arkasindaki gorsel dugumu dogrudan bagla."""
    if not mat or not mat.use_nodes:
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return
    inp = bsdf.inputs["Base Color"]
    if not inp.is_linked or inp.links[0].from_node.type == "TEX_IMAGE":
        return
    seen, stack, img = set(), [inp.links[0].from_node], None
    while stack:
        n = stack.pop()
        if n in seen:
            continue
        seen.add(n)
        if n.type == "TEX_IMAGE":
            img = n
            break
        for i in n.inputs:
            for l in i.links:
                stack.append(l.from_node)
    if img is not None:
        nt.links.new(img.outputs["Color"], inp)
        log("malzeme sadelestirildi (gorsel dugume baglandi):", mat.name)
    else:
        nt.links.remove(inp.links[0])
        log("malzeme sadelestirildi (baglanti kaldirildi):", mat.name)


@step("6) Sollumz fragment kur")
def build_fragment(centers):
    parts = [bpy.data.objects["chassis"]] + [bpy.data.objects[n] for n in centers]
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
        log("malzemeler:", p.name, [m.name for m in p.data.materials], [m.sollum_type for m in p.data.materials][:3])

    select_only(parts)
    for op in ("uv_maps_rename_by_order", "uv_maps_add_missing", "color_attrs_rename_by_order", "color_attrs_add_missing"):
        try:
            getattr(bpy.ops.sollumz, op)()
        except Exception:
            log("operator hatasi:", op)
            traceback.print_exc()

    arm = bpy.data.armatures.new("skel")
    frag = create_blender_object(SollumType.FRAGMENT, NAME, object_data=arm)
    select_only([frag])
    bpy.ops.object.mode_set(mode="EDIT")
    root = arm.edit_bones.new("chassis")
    root.head = Vector((0, 0, 0))
    root.tail = Vector((0, 0, 0.1))
    for name, c in centers.items():
        b = arm.edit_bones.new(name)
        b.head = c
        b.tail = c + Vector((0, 0, 0.1))
        b.parent = root
    bpy.ops.object.mode_set(mode="OBJECT")

    drawable = create_empty_object(SollumType.DRAWABLE, NAME)
    drawable.parent = frag
    for p in parts:
        p.parent = drawable
        add_child_of_bone_constraint(p, frag, p.name)
    log("fragment hazir:", frag.name, "| kemikler:", [b.name for b in arm.bones])
    return frag


@step("7) Carpisma kutusu ekle")
def add_collision(frag):
    lo, hi = all_bounds([bpy.data.objects["chassis"]])
    comp = create_blender_object(SollumType.BOUND_COMPOSITE, NAME + ".col")
    comp.parent = frag
    bpy.ops.mesh.primitive_cube_add(size=1)
    box = bpy.context.active_object
    box.name = "chassis_col"
    box.scale = Vector((hi[0] - lo[0], hi[1] - lo[1], (hi[2] - lo[2]) * 0.8))
    box.location = Vector(((hi[0] + lo[0]) / 2, (hi[1] + lo[1]) / 2, (hi[2] + lo[2]) / 2 - 0.1 * (hi[2] - lo[2])))
    box.sollum_type = SollumType.BOUND_BOX
    box.parent = comp
    log("collision eklendi")


@step("8) Sollumz ile CodeWalker XML'e aktar")
def export_xml(frag):
    from Sollumz.sollumz_preferences import get_addon_preferences
    prefs = get_addon_preferences(bpy.context)
    ex = prefs.export_settings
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


if __name__ == "__main__":
    import_model()
    orient_scale_center()
    split_loose()
    cen = separate_wheels()
    if cen:
        cen = recenter(cen)
        frag = build_fragment(cen)
        if frag:
            add_collision(frag)
            export_xml(frag)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "debug.blend"))
    log("bitti")
