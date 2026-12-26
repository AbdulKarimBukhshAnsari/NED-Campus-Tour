"""Quick previews of exported GLB files, saved in .tmp/.

blender/run.sh blender/lib/preview.py --ids cis-labs,chemical        one picture each, front side
blender/run.sh blender/lib/preview.py --ids a,b --view back          back or top
blender/run.sh blender/lib/preview.py --eye "gate:235,-330,1.7:222,-303,4"   from a point to a point, with everything near it
blender/run.sh blender/lib/preview.py --overview [--around cis-labs --reach 150]
"""
import argparse
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import campus  # noqa: E402
import geom  # noqa: E402

TMP = os.path.join(campus.ROOT, ".tmp")


def scene(width=960, height=540):
    campus.reset()
    s = bpy.context.scene
    s.render.engine = "BLENDER_EEVEE"
    s.eevee.taa_render_samples = 12
    s.render.resolution_x, s.render.resolution_y = width, height
    s.render.image_settings.file_format = "PNG"
    s.view_settings.view_transform = "Standard"
    s.world = bpy.data.worlds.new("sky")
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (.74, .8, .87, 1)
    s.world.node_tree.nodes["Background"].inputs[1].default_value = .75
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = 2.6, .01
    s.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=3000, location=(0, 0, -.02))
    m = bpy.data.materials.new("ground")
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.36, .33, .25, 1)
    bpy.context.object.data.materials.append(m)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.clip_end = 4000
    s.collection.objects.link(cam)
    s.camera = cam
    return s, cam, sun


def aim(ob, pos, target):
    ob.location = pos
    ob.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()


def load(bid):
    path = os.path.join(campus.MODELS, bid + ".glb")
    if os.path.exists(path):
        bpy.ops.import_scene.gltf(filepath=path)
        return True


def shoot(s, name):
    os.makedirs(TMP, exist_ok=True)
    s.render.filepath = os.path.join(TMP, name + ".png")
    bpy.ops.render.render(write_still=True)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--ids", default="")
    a.add_argument("--view", default="front", choices=["front", "back", "top", "door"])
    a.add_argument("--eye", action="append", default=[], help="name:x,y,z:x,y,z[:lens]")
    a.add_argument("--overview", action="store_true")
    a.add_argument("--around", default="")
    a.add_argument("--reach", type=float, default=0)
    a = a.parse_args(sys.argv[sys.argv.index("--") + 1:])
    info = {b["id"]: b for b in campus.load()["buildings"]}
    for bid in filter(None, a.ids.split(",")):
        s, cam, sun = scene()
        if not load(bid):
            print("no model for", bid)
            continue
        p = geom.clean(info[bid]["footprint"])
        e = info[bid]["entrances"][0]
        i, along = geom.nearest_edge(p, (e["x"], e["y"]))
        u = geom.edge_dir(p, i)
        n = (u[1], -u[0])
        if a.view == "back":
            n, u = (-n[0], -n[1]), (-u[0], -u[1])
        c = ((min(q[0] for q in p) + max(q[0] for q in p)) / 2, (min(q[1] for q in p) + max(q[1] for q in p)) / 2)
        r = max(math.dist(c, q) for q in p)
        d, side, up, z = r * 2.0 + 8, r * 1.1, r * .55 + 5, info[bid]["height"] / 3
        if a.view == "top":
            d, side, up = r * .8, r * .3, r * 2.2
        if a.view == "door":
            c, d, side, up, z = (e["x"], e["y"]), 13, 5, 2.6, 2.6
        aim(cam, (c[0] + n[0] * d + u[0] * side, c[1] + n[1] * d + u[1] * side, up), (*c, z))
        aim(sun, (n[0] - u[0] * 1.1, n[1] - u[1] * 1.1, 1.3), (0, 0, 0))
        shoot(s, f"{bid}-{a.view}")
    for shot in a.eye:
        name, pos, to, *lens = shot.split(":")
        pos, to = ([float(v) for v in q.split(",")] for q in (pos, to))
        s, cam, sun = scene(1200, 675)
        cam.data.lens = float(lens[0]) if lens else 26
        reach = math.dist(pos[:2], to[:2]) + 45
        for k, q in info.items():
            if min(math.dist(v, pos[:2]) for v in q["footprint"]) < reach:
                load(k)
        for g in campus.load()["gates"]:
            if math.dist((g["x"], g["y"]), pos[:2]) < reach:
                load(g["id"])
        aim(cam, pos, to)
        d = Vector((pos[0] - to[0], pos[1] - to[1], 0)).normalized()
        aim(sun, (d.x - d.y * .9, d.y + d.x * .9, 1.4), (0, 0, 0))
        shoot(s, "eye-" + name)
    if a.overview:
        s, cam, sun = scene(1600, 900)
        b = info.get(a.around)
        c = b["footprint"][0] if b else (20, 20)
        reach = a.reach or (150 if b else 460)
        for k, q in info.items():
            if math.dist(q["footprint"][0], c) < reach * 1.5:
                load(k)
        aim(cam, (c[0] - reach * .5, c[1] - reach * 1.25, reach * .8), (*c, 0))
        aim(sun, (-1, -.7, 1.2), (0, 0, 0))
        shoot(s, "overview" + ("-" + a.around if a.around else ""))


main()
