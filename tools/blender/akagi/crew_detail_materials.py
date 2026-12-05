"""UV skin, cotton drill and small trims for the deck crew stills."""

from pathlib import Path
import bpy
from forms import materials

HERE = Path(__file__).resolve().parent
FACE = "Crew | face and neck"
SKIN = "Crew | hands and forearms"
COTTON = "Crew | worn ivory cotton"
BLUE = "Crew | blue work twill"
PANTS = "Crew | charcoal serge"
SEAM = "Crew | cotton welting"
THREAD = "Crew | bleached stitches"
INK = "Crew | black anchor thread"
TIE = "Crew | indigo neckerchief"
EYE = "Crew | warm sclera"


def base(name, rgb, rough):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    materials[name] = mat
    tree = mat.node_tree
    shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Roughness"].default_value = rough
    return mat, tree, shader


def noise(tree, vector, scale, detail=2):
    n = tree.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    tree.links.new(vector, n.inputs["Vector"])
    return n.outputs["Fac"]


def bump(tree, shader, value, strength, height):
    n = tree.nodes.new("ShaderNodeBump")
    n.inputs["Strength"].default_value = strength
    n.inputs["Distance"].default_value = height
    tree.links.new(value, n.inputs["Height"])
    tree.links.new(n.outputs["Normal"], shader.inputs["Normal"])


def ramp(tree, fac, stops):
    node = tree.nodes.new("ShaderNodeValToRGB")
    for el, (pos, col) in zip(node.color_ramp.elements, stops):
        el.position = pos
        el.color = (*col, 1)
    tree.links.new(fac, node.inputs[0])
    return node.outputs[0]


def cotton(name, color, high, rough=0.86):
    mat, tree, bs = base(name, color, rough)
    coord = tree.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    bs.inputs["Sheen Weight"].default_value = 0.16
    if "Specular IOR Level" in bs.inputs:
        bs.inputs["Specular IOR Level"].default_value = 0.22
    # Subtle sun-fade & twill variation (eliminates blotchy leopard-spot noise in WebGL & Cycles)
    fading = ramp(tree, noise(tree, coord, 38, 3), [(0.24, color), (0.78, high)])
    tree.links.new(fading, bs.inputs["Base Color"])
    weave = tree.nodes.new("ShaderNodeTexWave")
    weave.wave_type = "BANDS"
    weave.bands_direction = "DIAGONAL"
    weave.inputs["Scale"].default_value = 285
    weave.inputs["Distortion"].default_value = 0.55
    tree.links.new(coord, weave.inputs["Vector"])
    mix = tree.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 0.65
    tree.links.new(weave.outputs["Fac"], mix.inputs[1])
    tree.links.new(noise(tree, coord, 1400), mix.inputs[2])
    bump(tree, bs, mix.outputs[0], 0.14, 0.00010)
    return mat


def setup():
    cotton(COTTON, (0.50, 0.46, 0.375), (0.61, 0.57, 0.470))
    cotton(BLUE, (0.072, 0.098, 0.108), (0.108, 0.140, 0.148))
    cotton(PANTS, (0.038, 0.054, 0.064), (0.064, 0.084, 0.094))
    cotton(SEAM, (0.34, 0.31, 0.245), (0.43, 0.395, 0.315))
    cotton(THREAD, (0.56, 0.51, 0.39), (0.66, 0.61, 0.49))
    cotton(TIE, (0.032, 0.048, 0.062), (0.056, 0.074, 0.088))
    base(INK, (0.023, 0.025, 0.026), 0.89)
    mat, tree, bs = base(EYE, (0.48, 0.43, 0.38), 0.22)
    img = bpy.data.images.load(str(HERE / "crew-iris.jpg"))
    img.name = "Crew | MakeHuman brown irises"
    img.pack()
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tree.links.new(tex.outputs["Color"], bs.inputs["Base Color"])
    bs.inputs["Coat Weight"].default_value = 0.42
    bs.inputs["Coat Roughness"].default_value = 0.12
    for name, rgb in [(SKIN, (0.40, 0.238, 0.158)), (FACE, (0.40, 0.238, 0.158))]:
        mat, tree, bs = base(name, rgb, 0.62)
        bs.inputs["Subsurface Weight"].default_value = 0.055
        bs.inputs["Subsurface Scale"].default_value = 0.008
        bs.inputs["Subsurface Radius"].default_value = (1, 0.42, 0.22)
        if "Specular IOR Level" in bs.inputs:
            bs.inputs["Specular IOR Level"].default_value = 0.32
        coord = tree.nodes.new("ShaderNodeTexCoord")
        if name == FACE:
            img = bpy.data.images.load(str(HERE / "crew-face-albedo.jpg"))
            img.name = "Crew | MakeHuman complexion"
            img.pack()
            tex = tree.nodes.new("ShaderNodeTexImage")
            tex.image = img
            tree.links.new(coord.outputs["UV"], tex.inputs["Vector"])
            tree.links.new(tex.outputs["Color"], bs.inputs["Base Color"])
        else:
            tones = ramp(
                tree,
                noise(tree, coord.outputs["Object"], 42, 3),
                [(0.22, tuple(c * 0.91 for c in rgb)), (0.80, tuple(c * 1.06 for c in rgb))],
            )
            tree.links.new(tones, bs.inputs["Base Color"])
        bump(tree, bs, noise(tree, coord.outputs["Object"], 1050, 2), 0.11, 0.00010)
        rough = ramp(tree, noise(tree, coord.outputs["Object"], 95), [(0.20, (0.54,) * 3), (0.82, (0.72,) * 3)])
        tree.links.new(rough, bs.inputs["Roughness"])
