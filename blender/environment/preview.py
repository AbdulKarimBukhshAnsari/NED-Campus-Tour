"""Pictures of the finished models in place, saved in .tmp/.

blender/run.sh blender/environment/preview.py NAME EYE TARGET [ids or "near"] [reach]
EYE and TARGET are x,y,z in campus metres. "near" loads every building within reach (default 90 m) of TARGET.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
sys.path.insert(0, HERE)
import math  # noqa: E402

import bpy  # noqa: E402
import campus  # noqa: E402
import geom  # noqa: E402
import glb  # noqa: E402
from builder import Builder  # noqa: E402
import materials  # noqa: E402
from mathutils import Vector  # noqa: E402

materials.PALETTE.update({"_sand": ("A89B78", 1, 0), "_ground": ("8F9862", 1, 0), "_grass": ("6D9249", 1, 0), "_sports": ("B98F5F", 1, 0),
                          "_parking": ("8D8C88", 1, 0), "_plaza": ("CDBFA6", 1, 0), "_path": ("D2BF9C", 1, 0), "_road": ("6D6F72", 1, 0)})


def ground(layout):
    b = Builder("ground")
    b.polygon("_ground", geom.clean(layout["boundary"]), -.06)
    for a in layout["areas"]:
        b.polygon("_" + a["kind"], geom.clean(a["polygon"]), -.05)
    for r in layout["roads"]:
        for p, q in zip(r["points"], r["points"][1:]):
            if math.dist(p, q) > .01:
                b.free_box("_road" if r["kind"] == "road" else "_path", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2),
                           ((q[0] - p[0]) / math.dist(p, q), (q[1] - p[1]) / math.dist(p, q)), math.dist(p, q) / 2 + r["width"] * .3,
                           r["width"] / 2, -.045, -.03 if r["kind"] == "road" else -.035, "bflrk")
    b.object()


def painted(name):
    """Models written by glb.py: read the real file, copies included, with its vertex colours."""
    path = os.path.join(campus.MODELS, name + ".glb")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    for ob in set(bpy.data.objects) - before:
        if ob.type != "MESH":
            continue
        for m in ob.data.materials:
            t = m.node_tree
            v = t.nodes.new("ShaderNodeVertexColor")
            v.layer_name = ob.data.color_attributes[0].name
            t.links.new(v.outputs[0], t.nodes["Principled BSDF"].inputs["Base Color"])


def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    eye, to = (tuple(map(float, q.split(","))) for q in a[1:3])
    ids = a[3] if len(a) > 3 else ""
    reach = float(a[4]) if len(a) > 4 else 90
    layout = campus.load()
    campus.reset()
    s = bpy.context.scene
    s.render.engine = "BLENDER_EEVEE"
    s.eevee.taa_render_samples = 12
    s.render.resolution_x, s.render.resolution_y = 1280, 720
    s.view_settings.view_transform = "Standard"
    s.world = bpy.data.worlds.new("sky")
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (.62, .74, .9, 1)
    s.world.node_tree.nodes["Background"].inputs[1].default_value = .75
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 2.6
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.clip_end, cam.data.lens = 4000, 30
    cam.data.clip_start = .05
    for o in (sun, cam):
        s.collection.objects.link(o)
    s.camera = cam
    cam.location = eye
    cam.rotation_euler = (Vector(to) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    sun.rotation_euler = Vector((.55, .6, -.9)).to_track_quat("-Z", "Y").to_euler()
    ground(layout)
    want = [b["id"] for b in layout["buildings"] if math.dist(b["footprint"][0], to[:2]) < reach] if ids == "near" else [i for i in ids.split(",") if i]
    if ids == "near":
        want += [g["id"] for g in layout["gates"]] + ["environment"]
    for i in want:
        path = os.path.join(campus.MODELS, i + ".glb")
        if i in ("environment", "bike"):
            painted(i)
        elif os.path.exists(path):
            bpy.ops.import_scene.gltf(filepath=path)
    s.render.filepath = os.path.join(campus.ROOT, ".tmp", a[0] + ".png")
    bpy.ops.render.render(write_still=True)


main()
