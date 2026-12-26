"""Shared palette. Plain Principled materials, no textures. Reuse these names so the app can merge draw calls."""
import bpy

PALETTE = {  # name: (sRGB hex, roughness, metallic)
    "cream": ("E6DAC0", .9, 0), "white": ("ECEAE3", .9, 0), "pale-grey": ("C9C8C1", .9, 0),
    "sand": ("CDB892", .9, 0), "concrete": ("A19D93", .95, 0), "dark-concrete": ("75726B", .95, 0),
    "brown-grey": ("857668", .95, 0), "beige-brown": ("AD9473", .9, 0),
    "mustard": ("C9962F", .8, 0), "blue": ("3E6E9E", .8, 0), "brick": ("9C5B43", .95, 0),
    "roof": ("B1ABA0", 1, 0), "glass": ("2C3E48", .15, .1), "glass-green": ("35564C", .15, .1),
    "metal": ("4A4D50", .5, .4), "wood": ("6E472B", .7, 0), "tank": ("D9DDDD", .6, 0),
}


def _linear(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c] + [1]


def get(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    colour, rough, metal = PALETTE[name]
    m = bpy.data.materials.new(name)
    s = m.node_tree.nodes["Principled BSDF"].inputs
    s["Base Color"].default_value = _linear(colour)
    s["Roughness"].default_value = rough
    s["Metallic"].default_value = metal
    m.diffuse_color = _linear(colour)
    m.use_backface_culling = True  # exported as single-sided
    return m
