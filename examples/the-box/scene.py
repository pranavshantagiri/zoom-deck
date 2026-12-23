"""One red box, built as a miniature and photographed seven ways.

    blender -b --factory-startup -P scene.py -- cover.jpg --shot cover --width 1920 --samples 48

Shots: cover, pile, ship, lorry, train, deck, end.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from models import *  # noqa: E402,F403
from models import _done  # noqa: E402

SHOT = sys.argv[sys.argv.index("--shot") + 1]

if SHOT == "cover":
    g = floor(YELLOW)
    container(-L / 2, -D / 2, 5.2)
    top, bar = 5.2 + T, 5.2 + T + 3.0
    solid([(-L / 2, -D / 2, bar, L, .5, .5), (-L / 2, D / 2 - .5, bar, L, .5, .5), (-L / 2, -D / 2, bar, .5, D, .5), (L / 2 - .5, -D / 2, bar, .5, D, .5), (-1, -D / 2, bar, 2, D, .6)], paint("#20272d", .45, .4))
    for sx in (-1, 1):
        for sy in (-1, 1):
            rope((sx * (L / 2 - .25), sy * (D / 2 - .25), top - .05), (sx * (L / 2 - .25), sy * (D / 2 - .25), bar + .1))
            rope((sx * .8, sy * 1.6, bar + .5), (sx * .8, sy * 1.6, bar + 60))
    pose(-32, 14, (14, -9.5), 1.75, keep=(g,))
    sun()

elif SHOT == "pile":
    g = floor("#2b6f78")
    rnd.seed(4)
    crate = lambda x, y, z, w, d, h, turn=0: (solid([(-w / 2, -d / 2, 0, w, d, h)], WOOD, .04, (x, y, z), turn),
                                              solid([b for s in (-d / 2 - .1, d / 2) for b in ((-w / 2, s, 0, w, .1, .45), (-w / 2, s, h - .45, w, .1, .45), (-w / 2, s, 0, .45, .1, h), (w / 2 - .45, s, 0, .45, .1, h))]
                                                    + [b for s in (-w / 2 - .1, w / 2) for b in ((s, -d / 2, 0, .1, d, .45), (s, -d / 2, h - .45, .1, d, .45), (s, -d / 2, 0, .1, .45, h), (s, d / 2 - .45, 0, .1, .45, h))], paint("#9a6a38", .65, grain=.2), .03, (x, y, z), turn))
    crate(-6, 3, 0, 6, 5, 5, 6); crate(1, 4, 0, 5.4, 5, 6.2, -5); crate(-5.5, 3, 5, 4.4, 4, 3.6, -9); crate(1.4, 4, 6.2, 3.6, 3.4, 3, 14); crate(7.6, 3.4, 0, 4.6, 4.6, 4, 9); crate(-10.6, -1, 0, 3.2, 3, 2.8, 20)
    for x, y, z, c in ((-3.2, -2.6, 0, "#b3261e"), (-.4, -3.2, 0, "#c98a2b"), (7.2, 3.2, 4, "#24506e"), (11, -.4, 0, "#24506e"), (8.6, -2, 0, "#b3261e"), (-5.2, 2.6, 8.6, "#c98a2b")):
        m = paint(c, .45)
        round_(x, y, z + 1.6, 1.12, 3.2, m, bevel=.12)
        for h in (.5, 1.6, 2.7): round_(x, y, z + h, 1.2, .16, STEEL)
    sack = paint("#d9c39a", .95)
    for x, y, z, t in ((2.6, -2.4, 0, 8), (5.2, -2.6, 0, -14), (3.9, -2.5, 1.15, 4), (2.9, -5, 0, -8), (5.6, -5.2, 0, 12), (4.2, -5, 1.15, -4), (3.9, -3.7, 2.25, 20), (-8.6, -3.8, 0, 14), (-7.2, -4, 1.1, -8), (-6, -4.4, 0, -6)):
        o = ball(0, 0, 100, sack, squash=1); o.scale = (1.5, 1.05, .66); o.location = (x, y, z + .6); o.rotation_euler = (0, 0, math.radians(t))
    for i in range(4):  # rolled carpets
        round_(-2.5 + i * 1.35, -6.6, .65, .65, 6.5 - i * .6, paint(("#7c2f3f", "#d9b25a", "#2f5d50", "#c4573a")[i], .9), "y")
    for x, y, c, h in ((-11.5, -5.5, "#173a56", None), (12, -5.4, "#d5301a", 1)):  # two dockers
        round_(x, y, 1.7, .75, 3.4, paint(c, .6), r2=.5, bevel=.12)
        o = ball(0, 0, 78, paint("#d9a273", .5)); o.location = (x, y, 4.1)
        round_(x, y, 4.6, .85, .3, paint("#22282d", .7)); round_(x, y, 4.8, .6, .4, paint("#22282d", .7))
    o = ball(0, 0, 100, sack); o.scale = (1.25, .85, .6); o.location = (-11.2, -5.5, 5.4)
    pose(-16, 18, (13, -11.5), 1.18, keep=(g,))
    sun(sky=.5)

elif SHOT in ("lorry", "train", "deck"):
    g = floor(YELLOW)
    z = 2.35
    container(-L / 2, -D / 2, z)
    if SHOT == "lorry":
        lorry()
        shift = (-3.4, -4)
    elif SHOT == "train":
        solid([(-L / 2 - 1.2, -D / 2, 1.75, L + 2.4, D, .55)], paint(NAVY, .5), .06)
        solid([(-60, s, 0, 120, .22, .45) for s in (-1.7, 1.5)], paint("#aab3ba", .3, .7), .03)
        solid([(-60 + i * 1.7, -2.7, -.12, .75, 5.4, .22) for i in range(71)], paint("#6d5138", .8), .03)
        for x0 in (-L / 2 + 1.6, L / 2 - 1.6):
            for dx in (-1, 1):
                for y0 in (-1.6, 1.6): round_(x0 + dx, y0, 1.05, .72, .3, STEEL, "y")
        for s in (-1, 1):
            solid([(-7.2, -D / 2, 1.75, 14.4, D, .55)], paint(NAVY, .5), .06, (s * 15.6, 0, 0)); container(s * 15.6 - L / 2, -D / 2, z, TEAL if s < 0 else GREY)
            for x0 in (-4.4, 4.4):
                for dx in (-1, 1):
                    for y0 in (-1.6, 1.6): round_(s * 15.6 + x0 + dx, y0, 1.05, .72, .3, STEEL, "y")
        shift = (0, -4)
    else:
        solid([(-40, -D * 1.5 - 1.6, -8, 80, D * 3 + 3.2, 10.2)], paint(NAVY, .5), .1)
        solid([(-40, -D * 1.5 - 1.6, 2.1, 80, .25, .9)], paint(WHITE, .4), .04)
        for i, c in enumerate((GREY, TEAL, NAVY, WHITE)):
            container(-L / 2 + (-L - .5 if i % 2 else L + .5), -D / 2, z, c) if i < 2 else container(-L / 2 + (i - 2.5) * (L + .5), D / 2 + .3, z + (T if i == 9 else 0), (TEAL, WHITE)[i - 2])
        container(-L * 1.5 - .5, D / 2 + .3, z + T, RED if False else NAVY); container(-L / 2, D / 2 + .3, z + T, GREY); container(L / 2 + .5, D / 2 + .3, z + T, TEAL)
        shift = (0, -4)
    pose(-24, 16, shift, 1.95, keep=(g,))
    sun()

elif SHOT == "ship":
    sea = paint("#125a68", .3)
    n = sea.node_tree
    tx, bp = n.nodes.new("ShaderNodeTexNoise"), n.nodes.new("ShaderNodeBump")
    tx.inputs["Scale"].default_value, tx.inputs["Detail"].default_value, bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = .55, 3, .55, .5
    co = n.nodes.new("ShaderNodeTexCoord")
    n.links.new(co.outputs["Object"], tx.inputs["Vector"]); n.links.new(tx.outputs["Fac"], bp.inputs["Height"]); n.links.new(bp.outputs["Normal"], n.nodes["Principled BSDF"].inputs["Normal"])
    bpy.ops.mesh.primitive_plane_add(size=4000); bpy.context.object.data.materials.append(sea)

    def hull(z0, z1, grow, mat):
        out = [(-46, -5), (-44, -6.4), (30, -6.4), (40, -4.4), (48, 0), (40, 4.4), (30, 6.4), (-44, 6.4), (-46, 5)]
        v = [(x * (1 if k == 0 or x < 30 else grow), y, z) for k, z in enumerate((z0, z1)) for x, y in out]
        c = len(out)
        me = bpy.data.meshes.new("hull"); me.from_pydata(v, [], [tuple(range(c))[::-1], tuple(range(c, 2 * c))] + [(i, (i + 1) % c, c + (i + 1) % c, c + i) for i in range(c)])
        o = bpy.data.objects.new("hull", me); bpy.context.collection.objects.link(o); _done(o, mat, 12)
    hull(-1, 1.3, 1, paint("#9c2b1c", .5)); hull(1.3, 5.2, 1.04, paint("#1d2b36", .5)); hull(5.2, 5.6, 1.04, paint(WHITE, .5))
    white = paint(WHITE, .4)
    solid([(-43, -5, 5.5, 13, 10, 3.6), (-42, -4.4, 9.1, 10, 8.8, 2.6), (-1, -4.8, 5.5, 7, 9.6, 3.4), (-.2, -4.4, 8.9, 5.4, 8.8, 2.6), (.4, -5.4, 11.5, 4.4, 10.8, 1.9)], white, .12)
    solid([(4.75, -4.4, 12, .12, 8.8, .9), (.9, -5.45, 12, 3.4, .1, .9)] + [(-42 + i * 1.9, -5.06, 7, .8, .1, .8) for i in range(6)] + [(-41 + i * 1.9, -4.46, 10, .8, .1, .8) for i in range(5)], paint("#16242e", .1, .2), .02)
    round_(-37.5, 0, 14, 1.9, 5.4, paint(RED, .45), bevel=.15); round_(-37.5, 0, 16.4, 1.95, 1, paint("#16242e", .5))
    for x0 in (2.2, 41): rope((x0, 0, 6), (x0, 0, 21), .16, white)
    solid([(-29.6, -5.6, 6.2, 27.6, 11.2, .4), (6.4, -5.6, 6.2, 31, 11.2, .4)], STEEL, .05)
    spots = [(x0 + i * 3.85, -5.5 + j * 2.75) for x0 in (-29.4, 6.6) for i in range(7) for j in range(4)] + [(33.55, -2.75), (33.55, 0)]
    assert len(spots) == 58  # as many as the first voyage carried
    for i, (x0, y0) in enumerate(spots):
        container(0, 0, 0, RED if i % 5 in (0, 2) else (TEAL, GREY, WHITE, NAVY)[(i * 7 + i // 4) % 4], length=8)
        for o in bpy.context.collection.objects[-2:]:
            o.matrix_world = Matrix.Translation((x0, y0, 6.6)) @ Matrix.Diagonal((.455, .53, .5, 1))
    pose(-14, 17, (.3, -9.5), .59)
    sun(sky=.75)

elif SHOT == "end":
    g = floor(YELLOW)
    rnd.seed(11)
    for row in range(3):
        for col in range(5):
            high = 5 - row if row else (2, 4, 5, 3, 4)[col]
            for k in range(6 if row else high):
                c = rnd.choice((NAVY, NAVY, TEAL, GREY, "#24506e", WHITE))
                container(col * (L + .35), row * (D + .5), k * (T + .02), RED if (row, col, k) == (0, 1, 2) else c)
    pose(-28, 13, (3.5, -17), .98, keep=(g,))
    sun()
