"""The red box's whole journey on one table, 12800 x 7200 canvas units: four times the area of an ordinary zoom deck.

    blender -b --factory-startup -P world.py -- world.webp --width 8192 --samples 32
    blender -b --factory-startup -P world.py -- close.webp --width 2400 --samples 48 --crop X Y WIDTH    (a sharp close-up)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import diorama_path  # noqa: E402,F401
import diorama  # noqa: E402
diorama.W, diorama.H, diorama.FAR = 12800, 7200, 260.0
from models import *  # noqa: E402,F403
from models import _done  # noqa: E402

TILT = 44
rnd.seed(3)
LAND, FAR_LAND, SEA, ROAD = "#f2ae00", "#efe6d6", "#0f5f6e", paint("#3b444b", .85)
GLASS, PALE = paint("#1b2f3d", .15, .2), paint(WHITE, .5)


def place(make, x, y, z=0, size=1.0, turn=0):
    old = {o.name for o in bpy.data.objects}
    make()
    bpy.context.view_layer.update()
    m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(size, 4)
    for o in bpy.data.objects:
        if o.name not in old:
            o.matrix_world = m @ o.matrix_world


def ground(points, colour, z0, z1, rough=.9, bevel=.25):
    v = [(x, y, z) for z in (z0, z1) for x, y in points]
    n = len(points)
    me = bpy.data.meshes.new("ground")
    me.from_pydata(v, [], [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])
    o = bpy.data.objects.new("ground", me)
    bpy.context.collection.objects.link(o)
    return _done(o, paint(colour, rough), bevel * 100)


def curve(points, wide, mat, z, thick=.12):
    """A flat ribbon through points: a road."""
    fine = []
    for i in range(len(points) - 1):
        p0, p1, p2, p3 = (Vector(points[max(0, min(len(points) - 1, i + k))]) for k in (-1, 0, 1, 2))
        for s in range(14):
            t = s / 14
            fine.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    fine.append(Vector(points[-1]))
    v, f = [], []
    for i, p in enumerate(fine):
        d = (fine[min(i + 1, len(fine) - 1)] - fine[max(i - 1, 0)]).normalized()
        side = Vector((-d.y, d.x)) * wide / 2
        v += [(*(p + side), z), (*(p - side), z)]
    f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(fine) - 1)]
    me = bpy.data.meshes.new("road")
    me.from_pydata(v, [], f)
    o = bpy.data.objects.new("road", me)
    bpy.context.collection.objects.link(o)
    _done(o, mat)
    return fine


def road(points):
    line = curve(points, 3.4, ROAD, .06)
    dash = []
    for i in range(2, len(line) - 2, 3):
        a, d = line[i], (line[i + 1] - line[i])
        o = solid([(-.45, -.07, 0, .9, .14, .03)], PALE, 0, (a.x, a.y, .07), math.degrees(math.atan2(d.y, d.x)))


def trees(spots, colours=("#2f6b4f", "#3c7d5a", "#255a44")):
    for x, y in spots:
        k = rnd.uniform(.8, 1.35)
        round_(x, y, .5 * k, .16 * k, 1.0 * k, paint("#7a5230", .8))
        round_(x, y, 1.9 * k, 1.0 * k, 2.4 * k, paint(rnd.choice(colours), .85), r2=.08, bevel=.1)


def block(w, d, h, colour, rows=0, roof=None):
    solid([(-w / 2, -d / 2, 0, w, d, h)], paint(colour, .6), .08)
    solid([(-w / 2 - .12, -d / 2 - .12, h, w + .24, d + .24, .3)], paint(roof or colour, .6), .05)
    n = max(2, int(w / 1.5))
    wins = [(-w / 2 + (i + .5) * w / n - .32, -d / 2 - .05, 1.1 + r * 1.75, .64, .1, 1.0) for r in range(rows) for i in range(n)]
    m = max(1, int(d / 1.5))
    wins += [(sx, -d / 2 + (i + .5) * d / m - .32, 1.1 + r * 1.75, .1, .64, 1.0) for sx in (-w / 2 - .05, w / 2 - .05) for r in range(rows) for i in range(m)]
    if wins:
        solid(wins, GLASS, .01)


def crane(boxed=True):
    """A quay crane whose arm reaches out over the water (+x)."""
    blue = paint("#1f4a68", .45)
    solid([(x, y, 0, .7, .7, 15) for x in (-3.5, 3) for y in (-4, 3.3)] + [(-3.5, y, 7, 7.2, .7, .6) for y in (-4, 3.3)] + [(x, -4, 14.4, .7, 8, .7) for x in (-3.5, 3)]
          + [(-9, y, 15, 27, .5, .8) for y in (-1.3, .8)] + [(-9 + i * 3.7, -1.3, 15.2, .3, 2.6, .3) for i in range(8)] + [(-.6, -.5, 15, .8, 1, 6.2)], blue, .05)
    for y in (-1, 1):
        rope((-.2, y * .4, 21), (17.6, y, 15.9), .09)
        rope((-.2, y * .4, 21), (-8.6, y, 15.9), .09)
    solid([(9.6, -1.6, 14.0, 2.4, 3.2, 1.0)], paint(WHITE, .4), .08)
    if boxed:
        solid([(8.1, -1.25, 11.3, 5.6, 2.5, .3)], STEEL, .05)
        for sx in (8.3, 13.4):
            for y in (-1, 1):
                rope((10.8, y * .8, 14.0), (sx, y, 11.6), .05)


def small(colour=RED, length=L):
    return lambda: container(-length / 2, -D / 2, 0, colour, length=length)


K = .44  # how big a box is on this table
MIX = (NAVY, TEAL, GREY, WHITE, "#24506e", "#7e8b94")


def stack(x, y, nx, ny, top, turn=0, red=None):
    def make():
        for i in range(nx):
            for j in range(ny):
                for k in range(top if isinstance(top, int) else rnd.randint(*top)):
                    container(i * (L + .5), j * (D + .5), k * (T + .03), RED if (i, j, k) == red else rnd.choice(MIX))
    place(make, x, y, .05, K, turn)


def ship():
    """Pointing right, waterline at 0, 64 long."""
    out = [(-32, -4.4), (-30.5, -5.2), (21, -5.2), (28, -3.4), (32.5, 0), (28, 3.4), (21, 5.2), (-30.5, 5.2), (-32, 4.4)]
    grow = lambda k: [(x * (1 if x < 20 else k), y) for x, y in out]
    ground(out, "#9c2b1c", -2, .7, .5, .1)
    ground(grow(1.03), "#16242e", .7, 4.0, .5, .1)
    ground(grow(1.04), WHITE, 4.0, 4.3, .5, .05)
    solid([(-24, -4.9, 4.3, 3.6, 9.8, 9.6), (-24.4, -6.0, 13.9, 4.0, 12, 1.7)], PALE, .1)
    solid([(-20.38, -5.7, 14.3, .1, 11.4, .8)] + [(-20.42, -4.2 + i * 1.5, 5.4 + r * 1.7, .1, .8, .8) for r in range(5) for i in range(6)] + [(-23.4 + i * 1.2, -4.95, 5.4 + r * 1.7, .7, .1, .8) for r in range(5) for i in range(3)], GLASS, .01)
    round_(-27.6, 0, 9.4, 1.3, 10, paint(RED, .45), bevel=.12)
    round_(-27.6, 0, 14.6, 1.34, .9, GLASS)

    def cargo():
        for i, x in enumerate((-46, -33.4, -20.8, -8.2, 4.4, 17, 29.6, 42.2)):
            for j in range(4):
                for k in range((3, 4, 5, 5, 4, 5, 4, 3)[i]):
                    container(x, -10.8 + j * 5.45, k * (T + .03), RED if (i, j, k) == (3, 0, 3) else rnd.choice(MIX))
    place(cargo, 2.4, 0, 4.3, K)
    rope((29, 0, 4.3), (29, 0, 11), .12, PALE)


# ---------------------------------------------------------------- the table
sea = paint(SEA, .3)
n = sea.node_tree
tx, bp, co = (n.nodes.new(t) for t in ("ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeTexCoord"))
tx.inputs["Scale"].default_value, tx.inputs["Detail"].default_value, bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = .6, 3, .5, .4
n.links.new(co.outputs["Object"], tx.inputs["Vector"]); n.links.new(tx.outputs["Fac"], bp.inputs["Height"]); n.links.new(bp.outputs["Normal"], n.nodes["Principled BSDF"].inputs["Normal"])
bpy.ops.mesh.primitive_plane_add(size=900, location=(0, 0, -2.2))
bpy.context.object.data.materials.append(sea)
ground([(-200, -200), (-24, -200), (-22, -60), (-20.5, -46), (-20.5, 14), (-23, 22), (-29, 30), (-31, 42), (-27, 60), (-30, 200), (-200, 200)], LAND, -4, 0)
ground([(200, -200), (30, -200), (27, -64), (31, -48), (30, -36), (24.5, -28), (24.5, 26), (28, 34), (36, 42), (35, 60), (40, 200), (200, 200)], FAR_LAND, -4, 0)
solid([(-23, -46, -2.4, 2.5, 60, 2.5), (24.5, -28, -2.4, 2.5, 54, 2.5)], paint("#8f9aa1", .8), .08)  # quays

# the factory, and an open box being packed
place(lambda: block(22, 11, 7, WHITE, 3, RED), -48, 32)
for i in range(4):
    solid([(-6.5 + 0, -5.5, 0, 5.2, 11, 2.2)], paint(WHITE, .6), .05, (-52 + i * 5.4, 32, 7.2)) if i % 2 == 0 else None
for x in (-56, -53.4): round_(x, 38.5, 7, .9, 14, paint("#c9543c", .7), bevel=.08)
solid([(-46.5 + i * 4, 26.35, .2, 2.8, .2, 3.4) for i in range(3)], paint("#5b6770", .5), .04)


def open_box():
    red, dark = paint(RED, .42), paint("#7e1d10", .8)
    solid([(-6, -2.45, 0, 12, 4.9, .25), (-6, -2.45, .2, 12, .2, 5), (-6, 2.25, .2, 12, .2, 5), (-6, -2.45, 5, 12, 4.9, .2), (-6, -2.45, .2, .2, 4.9, 5)], red, .04)
    solid([(-5.4 + i * .62, s, .45, .34, .16, 4.4) for i in range(18) for s in (-2.58, 2.42)] + [(-5.4 + i * .62, -1.9, 5.16, .34, 3.8, .1) for i in range(18)], red, .02)
    for s in (-1, 1): solid([(0, -.08, .25, 2.4, .16, 4.75)], red, .03, (6, s * 2.35, 0), s * 62)
    cart = [(-5.5 + i * 1.25, -2.1 + j * 1.05, .3 + k * .92, 1.18, .98, .86) for i in range(9) for j in range(4) for k in range(5) if i < 8 or k < 3 - j % 2]
    solid(cart[::2], WOOD, .03); solid(cart[1::2], paint("#d8a566", .7, grain=.2), .03)


place(open_box, -38, 20.6, .1, .8, -62)
solid([(-.9, -.9, 0, 1.7, 1.7, .25)] + [(-.8 + i * .85, -.8 + j * .85, .25 + k * .7, .78, .78, .66) for i in range(2) for j in range(2) for k in range(2)], WOOD, .03, (-32.6, 14.6, 0), 20)


def person(x, y, c, hat="#22282d"):
    round_(x, y, .7, .33, 1.4, paint(c, .6), r2=.22, bevel=.05)
    o = ball(0, 0, 33, paint("#d9a273", .5)); o.location = (x, y, 1.72)
    round_(x, y, 1.95, .35, .16, paint(hat, .6))


person(-34.4, 15.2, NAVY); person(-31.2, 16.6, "#2b7f86", RED)

# the road to the port, with the lorry on it
road([(-60, 22), (-52, 21), (-46, 14), (-49, 5), (-57, -2), (-56, -10), (-46, -13), (-37, -12), (-31, -8)])
place(lambda: (lorry(), place(small(), 0, 0, 2.35)), -52.6, .9, .06, .46, 218)
trees([(-60 + rnd.uniform(-3, 3) + (i % 5) * 1.6, 8 + rnd.uniform(-4, 6)) for i in range(9)] + [(-42 + rnd.uniform(-3, 3), 4 + rnd.uniform(-3, 5)) for i in range(7)] + [(-62 + i * 2.3, 44 + rnd.uniform(-2, 2)) for i in range(16)] + [(-61 + rnd.uniform(-2, 3), -20 + rnd.uniform(-3, 3)) for _ in range(6)])

# the first port
for y in (-34, -20, 4): place(lambda: crane(y != 4), -21.6, y, 0, .95)
place(small(), -21.6 + 10.9 * .95, -20, 8.1, .45); place(small(TEAL), -21.6 + 10.9 * .95, -34, 8.1, .45)
stack(-47, -40, 3, 4, (2, 5), red=(2, 0, 1)); stack(-47, -27.5, 3, 3, (1, 4))
place(lambda: block(7, 5, 5.5, WHITE, 2, NAVY), -55, -32)

# the sea
place(ship, 5.5, -6, -1.6, .62, 38)


def sail(c):
    ground([(-1.5, -.5), (1, -.5), (1.9, 0), (1, .5), (-1.5, .5)], c, 0, .55, .5, .05)
    rope((.1, 0, .5), (.1, 0, 4.4), .05, PALE)
    me = bpy.data.meshes.new("sail"); me.from_pydata([(.2, 0, .9), (.2, 0, 4.3), (1.7, 0, .9), (0, .05, .9), (0, .05, 4), (-1.4, .05, .9)], [], [(0, 1, 2), (3, 4, 5)])
    o = bpy.data.objects.new("sail", me); bpy.context.collection.objects.link(o); _done(o, PALE)


for x, y, t, c in ((-8, 27, 20, RED), (15, 34, 160, NAVY), (6, -39, 10, TEAL), (-12, 40, 50, WHITE)): place(lambda: sail(c), x, y, -2.1, 1, t)
round_(-2, 38, -1.9, 2.6, .9, paint("#e8cf9a", .9), r2=1.7, bevel=.1); trees([(-2.6, 38.1), (-1.5, 38.6)])

# the second port, the railway and the town
for y in (-14, 8): place(lambda: crane(False), 25.6, y, 0, .95, 180)
stack(33, 3.5, 2, 3, (1, 4)); stack(31.5, -22, 2, 3, (2, 4))
rail = [(64 - i * .0, 0) for i in range(1)]
solid([(29, s, .1, 80, .12, .24) for s in (-6.55, -5.05)], paint("#9aa4ab", .3, .7), .01)
solid([(29 + i * .95, -7.3, 0, .42, 3, .14) for i in range(84)], paint("#6d5138", .8), .02)
for i, c in enumerate((TEAL, RED, GREY, NAVY)): place(lambda: (wagon(), place(small(c), 0, 0, 2.35)), 37 + i * 6.9, -5.8, .3, .46)
place(lambda: (solid([(-6, -2.3, 1.6, 12, 4.6, 4.6)], paint(RED, .4), .15), solid([(-6.05, -1.9, 3.6, .2, 3.8, 1.8), (-5, -2.36, 3.8, 1.6, .1, 1.6), (3, -2.36, 3.8, 1.6, .1, 1.6)], GLASS, .03), wheels((-4, -2, 2, 4), .9, .5, (-1.8, 1.8))), 30.6, -5.8, .3, .46)
for x, y, w, d, h, c, r in ((41, 32, 5, 5, 13, "#cfd8dc", 6), (47.5, 34, 5, 5, 19, "#e9b44c", 10), (54, 31, 6, 5, 11, "#d86b4f", 5), (60, 35, 5, 5, 16, "#8fb3b8", 8), (45, 25.5, 6, 4, 7, "#f3f1ea", 3), (52.5, 24.5, 5, 4, 9, "#2b7f86", 4), (59.5, 25, 5, 4, 6, "#f7c948", 2), (39, 41, 5, 5, 10, "#e3a79a", 5), (50, 42, 6, 5, 14, "#f3f1ea", 7), (59, 44, 5, 5, 9, "#cfd8dc", 4)):
    place(lambda: block(w, d, h, c, r), x, y)
road([(66, 14), (56, 13), (46, 13.5), (40, 8), (41, -1), (42, -12), (47, -17), (56, -18), (67, -17)])


def house(c):
    solid([(-2, -1.6, 0, 4, 3.2, 2.6)], PALE, .05)
    me = bpy.data.meshes.new("roof"); me.from_pydata([(-2.3, -2, 2.6), (2.3, -2, 2.6), (2.3, 2, 2.6), (-2.3, 2, 2.6), (-2.3, 0, 4.3), (2.3, 0, 4.3)], [], [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)])
    o = bpy.data.objects.new("roof", me); bpy.context.collection.objects.link(o); _done(o, paint(c, .7), 3)
    solid([(-1.4, -1.66, 1, .8, .1, .9), (.6, -1.66, 1, .8, .1, .9)], GLASS, .01); solid([(-.35, -1.66, 0, .7, .1, 1.6)], paint(NAVY, .5), .01)


for i, (x, y) in enumerate(((57, 6), (62, 7), (52, 5.5), (60, 0.5), (54.5, -.5))): place(lambda: house((RED, NAVY, TEAL)[i % 3]), x, y, 0, .9, rnd.uniform(-9, 9))
trees([(49 + rnd.uniform(-1, 1), 1 + i * 2.2) for i in range(4)] + [(36 + rnd.uniform(-2, 2), 20 + rnd.uniform(-3, 8)) for _ in range(7)] + [(61 + rnd.uniform(-3, 3), -12 + rnd.uniform(-2, 1.5)) for _ in range(6)] + [(61 + rnd.uniform(-1.5, 2), -30 - i * 2.2) for i in range(6)], ("#5f9a78", "#4f8a6b", "#79ab86"))


# the shop, with its front open
def shop():
    solid([(-8, 5, 0, 16, .5, 8), (-8, -4, 0, .5, 9, 8), (7.5, -4, 0, .5, 9, 8), (-8, -4, -.2, 16, 9.5, .3)], paint("#fbf6ea", .7), .05)
    solid([(-8.4, 4.4, 8, 16.8, 1.6, .5)], paint(RED, .5), .08)  # no roof: we look in from above
    solid([(-8 + i * 2, 5.4, 6.4, 1, .3, 1.6) for i in range(0)] + [(-7.5, -4, .1, 15, 9, .06)], paint("#f3e2c6", .8), .01)
    solid([(-6 + i * 3.1, 4.85, 6.6, 1.9, .1, 1) for i in range(5)], paint(RED, .5), .03)
    solid([(-6.8, 3.6, z, 13.6, 1.5, .25) for z in (1.8, 3.8, 5.8)], WOOD, .03)
    cols = [paint(c, .5) for c in (RED, NAVY, TEAL, YELLOW, WHITE, "#e3a79a")]
    for z in (2.05, 4.05):
        for i in range(8): shoe(-6.1 + i * 1.75, 3.9, z, cols[(i + int(z)) % 6], 1)
    solid([(-2.2, -1.6, 0, 4.4, 2.6, 1.3)], paint(WHITE, .5), .1)
    shoe(-1.75, -.95, 1.3, cols[0], 3.0)


def shoe(x, y, z, mat, k):
    """A trainer, its toe to the right, built from slices like a boat."""
    slices = [(0, .42, .1), (.03, .56, .15), (.12, .66, .18), (.26, .63, .185), (.38, .52, .175), (.5, .43, .175), (.64, .37, .195), (.8, .32, .215), (.95, .27, .21), (1.07, .2, .17), (1.14, .12, .1)]
    turn = 20

    def skin(rows, m):
        v = [((q[0] + .0) * k, q[1] * k, q[2] * k) for row in rows for q in row]
        f = [(i * turn + j, i * turn + (j + 1) % turn, (i + 1) * turn + (j + 1) % turn, (i + 1) * turn + j) for i in range(len(rows) - 1) for j in range(turn)]
        f += [tuple(range(turn))[::-1], tuple(range(len(v) - turn, len(v)))]
        me = bpy.data.meshes.new("shoe")
        me.from_pydata(v, [], f)
        o = bpy.data.objects.new("shoe", me)
        o.location = (x, y + .21 * k, z)
        bpy.context.collection.objects.link(o)
        for p in me.polygons:
            p.use_smooth = True
        _done(o, m)
        o.modifiers.new("smooth", "SUBSURF").render_levels = 1
    bend = lambda v, e=.7: math.copysign(abs(v) ** e, v)
    ring = [2 * math.pi * j / turn for j in range(turn)]
    skin([[(px, wide * bend(math.cos(t)), .1 + (high - .02) * (.5 + .5 * bend(math.sin(t)))) for t in ring] for px, high, wide in slices], mat)
    skin([[(px * 1.05 - .025, (wide + .028) * bend(math.cos(t), .5), .07 + .07 * bend(math.sin(t), .5)) for t in ring] for px, high, wide in slices], PALE)
    if k < 2:
        return
    hole = ball(0, 0, 100, paint("#2a1512", .9))
    hole.scale, hole.location, hole.rotation_euler = (.13 * k, .115 * k, .05 * k), (x + .2 * k, y + .21 * k, z + .735 * k), (0, math.radians(6), 0)
    for i in range(4):  # laces
        px, top = .36 + i * .085, (.655, .575, .52, .485)[i]
        rope((x + px * k, y + (.21 - .1) * k, z + (top - .0) * k), (x + (px + .02) * k, y + (.21 + .1) * k, z + top * k), .017 * k, PALE)
    for i in range(3):  # stripes on the side
        rope((x + (.4 + i * .1) * k, y + .015 * k, z + .16 * k), (x + (.33 + i * .1) * k, y + .035 * k, z + (.42 - i * .05) * k), .02 * k, PALE)


place(shop, 47.8, -34.5, 0, 1.15)
place(lambda: (lorry(), place(small(), 0, 0, 2.35)), 51, -17.6, .06, .46, 180)
person(43.4, -37.6, NAVY); person(53.0, -36.4, TEAL, RED); person(54.4, -37.2, "#d86b4f")

everything = Matrix.Translation((0, 0, -3)) @ Matrix.Rotation(math.radians(TILT), 4, "X")
bpy.context.view_layer.update()
for o in list(bpy.data.objects):
    o.matrix_world = everything @ o.matrix_world
light(-4000, -9000, -9500, 230000, "#fff1dc", 2600, aim=(6400, 3600, 0))
shoot("#e4edf4", .62, view="Standard")
