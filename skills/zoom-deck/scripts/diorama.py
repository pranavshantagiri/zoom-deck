"""A small Blender kit for zoom-deck canvases: build a miniature, light it, photograph it.

Run a scene file that imports this:
    blender -b --factory-startup -P scene.py -- world.webp --width 1600 --samples 24      (draft)
    blender -b --factory-startup -P scene.py -- world.webp --width 6400 --samples 64      (final)

Positions are canvas units (6400 x 3600, y down), exactly like plots in map.json. `d` is depth: 0 is the front of
the model, where the canvas and the picture line up; larger is further back. plot() converts a spot at some depth
into the plot that covers it. One Blender unit is 100 canvas units.
"""
import math
import random
import sys

import bpy
from mathutils import Vector

W, H, FAR = 6400, 3600, 95.0
rnd = random.Random(7)
_mats = {}


def at(x, y, d=0):
    return Vector(((x - W / 2) / 100, d / 100, (H / 2 - y) / 100))


def plot(x, y, w, d=0):
    """Canvas x, y, w of something x, y, w units big that stands d units behind the front."""
    k = FAR / (FAR + d / 100)
    return round(W / 2 + (x - W / 2) * k, 1), round(H / 2 + (y - H / 2) * k, 1), round(w * k, 1)


def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()


def rgb(hex_colour):
    c = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c] + [1]


def paint(colour, rough=.55, metal=0.0, glow=0.0, grain=0.0):
    """A material. grain > 0 streaks it like plywood; glow > 0 makes it a light."""
    key = (colour, rough, metal, glow, grain)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(str(key))
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = rgb(colour)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if glow:
        b.inputs["Emission Color"].default_value = rgb(colour)
        b.inputs["Emission Strength"].default_value = glow
    if grain:
        co, mp, tx, mix = (n.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMix"))
        mp.inputs["Scale"].default_value = (.35, 6, 9)
        tx.inputs["Detail"].default_value = 6
        mix.data_type = "RGBA"
        c = rgb(colour)
        mix.inputs[6].default_value = [v * (1 - grain) for v in c[:3]] + [1]
        mix.inputs[7].default_value = c
        link.new(co.outputs["Object"], mp.inputs[0])
        link.new(mp.outputs[0], tx.inputs[0])
        link.new(tx.outputs[0], mix.inputs[0])
        link.new(mix.outputs[2], b.inputs["Base Color"])
    _mats[key] = m
    return m


def _done(o, mat, bevel=0.0, smooth=False):
    o.data.materials.append(mat if not isinstance(mat, str) else paint(mat))
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width, b.segments, b.limit_method = bevel / 100, 3, "ANGLE"
    if smooth or bevel:
        for p in o.data.polygons:
            p.use_smooth = True
        if bevel:
            o.modifiers.new("normals", "WEIGHTED_NORMAL")
    return o


def box(x, y, w, h, mat, d=0, deep=100, bevel=4, turn=0, tilt=0, lean=0):
    """A block. x, y is its top left at the front; turn spins it like a clock hand, lean about its height, tilt back."""
    c = at(x + w / 2, y + h / 2, d + deep / 2)
    bpy.ops.mesh.primitive_cube_add(size=1, location=c)
    o = bpy.context.object
    o.scale = (w / 100, deep / 100, h / 100)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.rotation_euler = (math.radians(tilt), math.radians(turn), math.radians(lean))
    return _done(o, mat, min(bevel, w / 2.2, h / 2.2, deep / 2.2))


def ball(x, y, r, mat, d=0, squash=1):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r / 100, segments=48, ring_count=24, location=at(x, y, d))
    o = bpy.context.object
    o.scale.z = squash
    return _done(o, mat, smooth=True)


def rod(x, y, r, h, mat, d=0, top=None, face=False, bevel=3, turn=0):
    """An upright cylinder standing on y (or a cone, with another top radius). face=True points it at the viewer."""
    c = at(x, y, d) if face else at(x, y - h / 2, d)
    bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=r / 100, radius2=(r if top is None else top) / 100, depth=h / 100, location=c)
    o = bpy.context.object
    o.rotation_euler = (math.radians(90), 0, 0) if face else (0, math.radians(turn), 0)
    return _done(o, mat, min(bevel, r / 3, h / 3))


def tube(points, r, mat, round_corners=True):
    """A bent pipe or cable through canvas points (x, y, d)."""
    cu = bpy.data.curves.new("tube", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.resolution_u = "3D", r / 100, 6, 16
    s = cu.splines.new("BEZIER" if round_corners else "POLY")
    pts = s.bezier_points if round_corners else s.points
    pts.add(len(points) - 1)
    for p, q in zip(pts, points):
        if round_corners:
            p.co = at(*q)
            p.handle_left_type = p.handle_right_type = "AUTO"
        else:
            p.co = (*at(*q), 1)
    o = bpy.data.objects.new("tube", cu)
    bpy.context.collection.objects.link(o)
    cu.materials.append(mat if not isinstance(mat, str) else paint(mat))
    return o


def sheet(points, mat, d=0, thick=14, smooth=True, bevel=2):
    """A piece of card cut along canvas points [(x, y), ...]. Stack several at different d for a paper scene."""
    cu = bpy.data.curves.new("sheet", "CURVE")
    cu.dimensions, cu.fill_mode, cu.resolution_u = "2D", "BOTH", 10
    cu.extrude, cu.bevel_depth, cu.bevel_resolution = thick / 200, bevel / 100, 2
    s = cu.splines.new("BEZIER" if smooth else "POLY")
    pts = s.bezier_points if smooth else s.points
    pts.add(len(points) - 1)
    for p, (x, y) in zip(pts, points):
        flat = ((x - W / 2) / 100, (H / 2 - y) / 100, 0)
        if smooth:
            p.co = flat
            p.handle_left_type = p.handle_right_type = "AUTO"
        else:
            p.co = (*flat, 1)
    s.use_cyclic_u = True
    o = bpy.data.objects.new("sheet", cu)
    o.rotation_euler, o.location = (math.radians(90), 0, 0), (0, d / 100, 0)
    bpy.context.collection.objects.link(o)
    cu.materials.append(mat if not isinstance(mat, str) else paint(mat, .9))
    return o


def peg(x, y, colour, d=250, size=1.0, hat=None):
    """A wooden peg person standing on y."""
    k = size
    rod(x, y, 62 * k, 190 * k, paint(colour, .4), d, top=44 * k, bevel=10 * k)
    rod(x, y - 186 * k, 45 * k, 10 * k, paint("#e8c79a", .5), d)
    ball(x, y - 240 * k, 60 * k, paint("#e3b987", .45, grain=.12), d)
    if hat:
        rod(x, y - 272 * k, 66 * k, 12 * k, paint(hat, .5), d)
        rod(x, y - 280 * k, 46 * k, 44 * k, paint(hat, .5), d, top=40 * k)


def lamp(x, y, drop, colour="#f4f0e6", d=300, power=60, warm="#ffd9a0", size=1.0):
    """A hanging lamp whose bulb really lights the room. y is the ceiling."""
    tube([(x, y, d), (x, y + drop, d)], 3, "#1c1c1c", False)
    rod(x, y + drop + 70 * size, 85 * size, 75 * size, paint(colour, .35), d, top=20 * size)
    ball(x, y + drop + 66 * size, 24 * size, paint(warm, glow=18), d)
    light(x, y + drop + 105 * size, d, power, warm, 25)


def light(x, y, d, power, colour="#ffffff", size=100, aim=None):
    """A soft light. Without aim it shines all round; with aim=(x, y, d) it is a panel facing that spot."""
    data = bpy.data.lights.new("light", "AREA" if aim else "POINT")
    data.energy, data.color = power, rgb(colour)[:3]
    if aim:
        data.size = size / 100
    else:
        data.shadow_soft_size = size / 100
    o = bpy.data.objects.new("light", data)
    o.location = at(x, y, d)
    if aim:
        o.rotation_euler = (at(*aim) - o.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(o)
    return o


def shoot(sky="#ffffff", sky_power=.25, look="AgX - Medium High Contrast", exposure=0.0, view="AgX"):
    """Photograph the model to the path after "--"."""
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["world.webp"]

    def opt(name, default):
        return int(args[args.index(name) + 1]) if name in args else default
    sc = bpy.context.scene
    cam = bpy.data.cameras.new("camera")
    cam.sensor_width, cam.lens = 36, 36 * FAR / (W / 100)
    cam.clip_end = 500
    co = bpy.data.objects.new("camera", cam)
    co.location, co.rotation_euler = (0, -FAR, 0), (math.radians(90), 0, 0)
    sc.collection.objects.link(co)
    sc.camera = co
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value, bg.inputs[1].default_value = rgb(sky), sky_power
    sc.world = world
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.samples, cy.use_denoising, cy.denoiser = opt("--samples", 64), True, "OPENIMAGEDENOISE"
    cy.use_adaptive_sampling, cy.adaptive_threshold = True, .03
    cy.max_bounces, cy.sample_clamp_indirect = 6, 4
    sc.view_settings.view_transform = view
    sc.view_settings.look, sc.view_settings.exposure = look if view == "AgX" else "None", exposure
    if "--threads" in args:
        sc.render.threads_mode, sc.render.threads = "FIXED", opt("--threads", 4)
    width = opt("--width", 1600)
    sc.render.resolution_x, sc.render.resolution_y = width, round(width * H / W)
    if "--crop" in args:  # --crop X Y WIDTH, in canvas units: render one spot in close-up
        i = args.index("--crop")
        x, y, w = (float(v) for v in args[i + 1:i + 4])
        full = round(width * W / w)
        sc.render.resolution_x, sc.render.resolution_y = full, round(full * H / W)
        sc.render.use_border = sc.render.use_crop_to_border = True
        h = w * 9 / 16
        sc.render.border_min_x, sc.render.border_max_x = x / W, (x + w) / W
        sc.render.border_min_y, sc.render.border_max_y = 1 - (y + h) / H, 1 - y / H
    out = args[0]
    kind = out.rsplit(".", 1)[-1].lower()
    sc.render.image_settings.file_format = {"webp": "WEBP", "png": "PNG"}.get(kind, "JPEG")
    sc.render.image_settings.quality = opt("--quality", 82)
    sc.render.filepath = bpy.path.abspath(out) if out.startswith("//") else __import__("os").path.abspath(out)
    bpy.ops.render.render(write_still=True)
    print("photographed", sc.render.filepath)
