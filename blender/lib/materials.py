"""Shared palette. Plain Principled materials, no textures. Reuse these names so the app can merge draw calls."""
import bpy

PALETTE = {  # name: (sRGB hex, roughness, metallic)
    "cream": ("E6DAC0", .9, 0), "white": ("ECEAE3", .9, 0), "pale-grey": ("C9C8C1", .9, 0),
    "sand": ("CDB892", .9, 0), "concrete": ("A19D93", .95, 0), "dark-concrete": ("75726B", .95, 0),
    "brown-grey": ("857668", .95, 0), "beige-brown": ("AD9473", .9, 0),
    "mustard": ("C9962F", .8, 0), "blue": ("3E6E9E", .8, 0), "brick": ("9C5B43", .95, 0),
    "roof": ("B1ABA0", 1, 0), "glass": ("2C3E48", .15, .1), "glass-green": ("35564C", .15, .1),
    "metal": ("4A4D50", .5, .4), "wood": ("6E472B", .7, 0), "tank": ("D9DDDD", .6, 0),
    # Used by the evidence-based models. The first word names the surface (see README).
    "plaster-wall": ("D9CFB4", .9, 0), "plaster-white": ("E4E1D8", .9, 0), "plaster-cream": ("DCD2B4", .9, 0),
    "plaster-inside": ("C9C3B2", .9, 0), "concrete-trim": ("A9A398", .95, 0), "concrete-raw": ("A29C90", .95, 0),
    "concrete-dark": ("7D776C", .95, 0), "paint-accent": ("A29C90", .8, 0), "paint-blue": ("2B62A5", .7, 0),
    "paint-ac": ("D6D5CC", .6, 0), "paint-board": ("35543F", .9, 0), "paint-red": ("9C4A48", .8, 0),
    "glass-window": ("4A4D4A", .15, .1), "glass-green-tall": ("2F5A50", .15, .1), "glass-solar": ("1E2B44", .15, .1),
    "metal-frame": ("B9BAB4", .5, .3), "metal-dark": ("4A4D50", .5, .4), "metal-white": ("DEDDD6", .5, .2),
    "metal-pipe": ("8C8D87", .5, .3), "metal-green": ("2F6B4A", .5, .2), "metal-blue": ("3F6E96", .5, .2),
    "wood-door": ("6B4A31", .7, 0), "tank-white": ("E2E3DE", .6, 0), "roof-flat": ("BFB7AE", 1, 0),
    "roof-old": ("958B80", 1, 0), "roof-old-rib": ("8A8176", 1, 0), "roof-new-rib": ("9A9696", .9, 0),
    "roof-white": ("E6E4DC", .8, 0), "roof-new": ("A5A19F", .9, 0), "paving-steps": ("ADA699", 1, 0),
    "plaster-dome": ("E9E8E2", .6, 0), "plaster-round": ("D6D0C4", .9, 0), "metal-crest": ("6F7C88", .5, .4),
    "concrete-beam": ("B4ADA1", .95, 0), "concrete-soffit": ("A99A8A", .95, 0), "tile-panel": ("8B8B86", .7, 0),
    "glass-sky": ("4F8FB0", .1, .1), "paint-screen": ("9C4A48", .9, 0),
    "concrete-curved": ("8F8778", .95, 0), "concrete-joint": ("9C9482", .95, 0), "concrete-tank": ("C9A88F", .95, 0),
    "concrete-frame": ("DED5C4", .95, 0), "concrete-rib": ("BB9A82", .95, 0), "concrete-bay": ("A8A097", .95, 0),
    "concrete-back": ("B5AFA3", .95, 0), "plaster-beam": ("CDB98A", .9, 0), "plaster-back": ("CFCABD", .9, 0), "plaster-salmon": ("C98D6E", .9, 0),
    "paint-green": ("6F9B3C", .8, 0), "paint-pale-green": ("9EC46A", .8, 0), "paint-door-green": ("3F6B35", .7, 0),
    "paint-strip": ("C8B68F", .8, 0), "paint-slat": ("3B3A38", .7, 0), "paint-rim": ("4F86A8", .7, 0), "paint-pot": ("23221F", .5, 0),
    "paint-orange": ("C9682E", .6, 0), "paint-yellow": ("D8AE3A", .6, 0), "metal-gold": ("B08C3E", .4, .5),
    "glass-blue": ("2F6F93", .1, .1), "glass-water": ("4C7F88", .1, .1), "roof-lean": ("D9C787", .8, 0), "roof-pink": ("B79E8E", 1, 0),
    "roof-soil": ("9A7F5F", 1, 0), "lawn-garden": ("5D7A34", 1, 0), "leaf-palm": ("4A6B33", 1, 0), "wood-trunk": ("7D6B55", .9, 0),
    "wood-table": ("7A5B3E", .8, 0), "tile-grey": ("8E8D89", .5, 0), "tile-black": ("33332F", .5, 0), "tile-red": ("A8483C", .6, 0),
    "tile-yellow": ("CFA23A", .6, 0), "tile-blue": ("3D6E9A", .6, 0), "tile-green": ("4F8052", .6, 0), "tile-pool": ("7FB0BE", .4, 0),
    "concrete-gate": ("CBC3B2", .95, 0), "concrete-panel": ("A89B8B", .95, 0), "plaster-post": ("D6D0C4", .9, 0),
    "paint-white": ("E4E4DE", .7, 0), "metal-post": ("45525E", .5, .3), "roof-net": ("4D7A55", 1, 0), "roof-sheet-blue": ("2F8FA8", .7, 0),
    "concrete-column": ("8F8C86", .95, 0), "concrete-screen": ("CDBB93", .95, 0), "paint-column": ("A9BCC6", .7, 0), "plaster-side": ("AAB4BB", .9, 0), "plaster-tower": ("CDD8DE", .9, 0), "tile-pink": ("D98A93", .5, 0),
    "paving-pavers": ("B5ACA0", 1, 0), "brick-wall": ("B0563F", .95, 0), "tile-white": ("E3DFD6", .5, 0),
    "paint-green-pale": ("8FB648", .8, 0), "paint-green-mid": ("6A9433", .8, 0), "paint-green-deep": ("587F2C", .8, 0),
    "paint-kerb": ("C9A84A", .9, 0), "plaster-porch": ("D9C2A0", .9, 0), "plaster-front": ("D9C89C", .9, 0), "plaster-old": ("CDBD98", .95, 0), "paint-dado": ("8F7F66", .9, 0), "paint-letters": ("3F3B33", .7, 0),
}


def _linear(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c] + [1]


def get(name, colours=None):
    """The material called name. colours: hex values of one building that replace the palette."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    colour, rough, metal = PALETTE[name]
    colour = (colours or {}).get(name, colour).lstrip("#")
    m = bpy.data.materials.new(name)
    s = m.node_tree.nodes["Principled BSDF"].inputs
    s["Base Color"].default_value = _linear(colour)
    s["Roughness"].default_value = rough
    s["Metallic"].default_value = metal
    m.diffuse_color = _linear(colour)
    m.use_backface_culling = True  # exported as single-sided
    return m
