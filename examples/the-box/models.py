"""Parts for both pictures of the red box: scene.py (the slides) and world.py (the zoom deck). z is up, the ground is 0."""
import diorama_path  # noqa: F401
from diorama import *  # noqa: F403
from diorama import _done
from mathutils import Matrix

start()
YELLOW, RED, NAVY, TEAL, GREY, WHITE = "#f7b500", "#d5301a", "#173a56", "#2b7f86", "#8d9aa3", "#f3f1ea"
STEEL, RUBBER, WOOD = paint("#46525c", .4, .3), paint("#15181b", .8), paint("#c08a4e", .6, grain=.25)


def solid(blocks, mat, bevel=.05, at_=(0, 0, 0), turn=0):
    """Many blocks (x, y, z, w, d, h), each from its lowest corner, as one object."""
    v, f = [], []
    for x, y, z, w, d, h in blocks:
        n = len(v)
        v += [(x + a * w, y + b * d, z + c * h) for c in (0, 1) for b in (0, 1) for a in (0, 1)]
        f += [tuple(n + i for i in q) for q in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))]
    me = bpy.data.meshes.new("solid")
    me.from_pydata(v, [], f)
    o = bpy.data.objects.new("solid", me)
    o.location, o.rotation_euler = at_, (0, 0, math.radians(turn))
    bpy.context.collection.objects.link(o)
    return _done(o, mat, bevel * 100)


L, D, T = 12.0, 4.9, 5.2  # a 20-foot box
cache = {}


def container(x, y, z, colour=RED, turn=0, length=L):
    """Corrugated sides, a frame, and doors at the right-hand end."""
    key = colour, length
    if key not in cache:
        n = round((length - 1.1) / .62)
        step = (length - 1.1) / n
        ribs = [b for i in range(n) for y0 in (.1, D - .3) for b in [(.55 + i * step + step * .2, y0, .45, step * .55, .2, T - .9)]]
        frame = [b for y0 in (0, D - .4) for b in ((0, y0, 0, length, .4, .42), (0, y0, T - .42, length, .4, .42), (0, y0, 0, .45, .4, T), (length - .45, y0, 0, .45, .4, T))]
        frame += [b for x0 in (0, length - .4) for b in ((x0, 0, 0, .4, D, .42), (x0, 0, T - .42, .4, D, .42))]
        roof = [(.6 + i * step + step * .2, .5, T - .16, step * .55, D - 1, .1) for i in range(n)]
        doors = [(length - .25, .45, .45, .1, D / 2 - .5, T - .9), (length - .25, D / 2 + .05, .45, .1, D / 2 - .5, T - .9)]
        body = solid([(.2, .25, .2, length - .45, D - .5, T - .35)] + ribs + frame + roof + doors, paint(colour, .42), .035)
        bars = [(length - .1, y0, .3, .12, .12, T - .6) for y0 in (.95, 1.75, D - 1.87, D - 1.07)]
        bars += [(length - .08, y0, T * .42, .16, .5, .14) for y0 in (.95, D - 1.45)]
        rods = solid(bars, paint("#c9ced2", .35, .5), .02)
        cache[key] = body.data, rods.data
        for o in (body, rods):
            bpy.data.objects.remove(o)
    for me in cache[key]:
        o = bpy.data.objects.new("box", me)
        o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
        bpy.context.collection.objects.link(o)
        b = o.modifiers.new("bevel", "BEVEL")
        b.width, b.segments, b.limit_method = .035, 2, "ANGLE"


def round_(x, y, z, r, h, mat, axis="z", r2=None, bevel=.05):
    o = rod(0, 0, r * 100, h * 100, mat, top=None if r2 is None else r2 * 100, bevel=bevel * 100)
    o.location = (x, y, z)
    o.rotation_euler = (0, 0, 0) if axis == "z" else (math.radians(90), 0, 0) if axis == "y" else (0, math.radians(90), 0)
    return o


def rope(a, b, r=.07, mat=None):
    a, b = Vector(a), Vector(b)
    o = round_(*((a + b) / 2), r, (b - a).length, mat or paint("#22282d", .5), bevel=0)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = (b - a).to_track_quat("Z", "Y")


def floor(colour, rough=.9):
    """Ground that curves up into a wall, so there is no horizon line."""
    v, f, R, back = [], [], 26, 60
    curve = [(-260, 0)] + [(back + R * math.sin(a), R - R * math.cos(a)) for a in [math.pi / 2 * i / 16 for i in range(17)]] + [(back + R, 240)]
    for y, z in curve:
        v += [(-300, y, z), (300, y, z)]
    f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(curve) - 1)]
    me = bpy.data.meshes.new("floor")
    me.from_pydata(v, [], f)
    o = bpy.data.objects.new("floor", me)
    bpy.context.collection.objects.link(o)
    _done(o, paint(colour, rough), smooth=True)
    return o


def pose(turn, tilt, shift=(0, 0, 0), size=1.0, keep=()):
    """Turn the model on its table, look down on it, and slide it in the picture (right, up)."""
    m = Matrix.Translation((shift[0], 0, shift[1])) @ Matrix.Rotation(math.radians(tilt), 4, "X") @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(size, 4)
    k = Matrix.Translation((shift[0], 0, shift[1])) @ Matrix.Rotation(math.radians(tilt), 4, "X")
    bpy.context.view_layer.update()
    for o in list(bpy.data.objects):
        o.matrix_world = (k if o in keep else m) @ o.matrix_world


def sun(power=5200, sky=.62, exposure=0.0, x=-1500, y=-3200, d=-3800, size=1500):
    light(x, y, d, power * 10, "#fff1dc", size, aim=(3400, 1900, 0))
    shoot("#e4edf4", sky, exposure=exposure, view="Standard")


def wheels(xs, r=.95, wide=.8, ys=(.1, D - .1)):
    for x in xs:
        for y in ys:
            round_(x, y, r, r, wide, RUBBER, "y", bevel=.12)
            round_(x, y - (.42 if y < D / 2 else -.42), r, r * .5, .1, paint("#c9ced2", .35, .5), "y")

def lorry():
    """Its box stands at the middle, 2.35 up."""
    solid([(-L / 2 - .2, -D / 2 + .5, 1.6, L + 5, .6, .7), (-L / 2 - .2, D / 2 - 1.1, 1.6, L + 5, .6, .7), (-L / 2, -D / 2, 2.0, L, D, .3)], STEEL)
    solid([(L / 2 + .9, -D / 2 + .1, 1.5, 4.2, D - .2, 5.0), (L / 2 + 5.0, -D / 2 + .1, 1.3, .6, D - .2, 2.6)], paint(WHITE, .3), .18)
    solid([(L / 2 + 5.02, -D / 2 + .5, 4.1, .14, D - 1, 1.9), (L / 2 + 2.6, -D / 2 + .04, 4.1, 1.9, .1, 1.8)], paint("#16242e", .1, .2), .03)
    solid([(L / 2 + 5.55, -D / 2 + .4, 2.1, .12, .8, .5), (L / 2 + 5.55, D / 2 - 1.2, 2.1, .12, .8, .5)], paint("#fff3c4", .3), .03)
    wheels((-L / 2 + 1.6, -L / 2 + 3.8, L / 2 - .1, L / 2 + 4), 1.05, ys=(-D / 2 + .4, D / 2 - .4))


def wagon():
    solid([(-7.2, -D / 2, 1.75, 14.4, D, .55)], paint(NAVY, .5), .06)
    for x0 in (-4.4, 4.4):
        for dx in (-1, 1):
            for y0 in (-1.6, 1.6):
                round_(x0 + dx, y0, 1.05, .72, .3, STEEL, "y")
