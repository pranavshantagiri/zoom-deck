"""The sea in cut paper: each sheet is deeper and darker, and the floor steps down to the trench."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
for up in HERE.parents:  # find the kit wherever this example has been copied
    for kit in (up / ".claude/skills/zoom-deck/scripts", up / "skills/zoom-deck/scripts"):
        if (kit / "diorama.py").is_file():
            sys.path.insert(0, str(kit))
from diorama import *  # noqa: E402,F403

start()
card = lambda c: paint(c, .95)
CORAL, WHITE, SUN = card("#ff6b4a"), card("#fbf6ea"), card("#ffc02e")


def wave(y, amp, step, phase=0.0, left=-400, right=6800):
    n = int((right - left) / step)
    return [(left + i * step, y + amp * math.sin(i * 1.9 + phase) + amp * .5 * math.sin(i * .7 + phase * 2)) for i in range(n + 1)]


def layer(y, colour, d, amp=26, step=190, phase=0.0):
    sheet(wave(y, amp, step, phase) + [(6900, 4300), (-500, 4300)], card(colour), d, 16)


# sky, sun and clouds
box(-3000, -3000, 12400, 9600, card("#ffd9b0"), d=1100, deep=20, bevel=0)
for r, c, d in ((520, "#ffcf96", 1040), (380, "#ffc27a", 990), (250, "#ff9d4d", 940)):
    rod(5000, 640, r, 16, card(c), d, face=True)
for x, y, k, d in ((2750, 330, 1.0, 760), (6050, 300, .8, 700), (3700, 560, .6, 820)):
    sheet([(x - 330 * k, y + 60 * k), (x - 230 * k, y - 50 * k), (x - 90 * k, y - 40 * k), (x + 10 * k, y - 140 * k), (x + 150 * k, y - 60 * k), (x + 290 * k, y - 30 * k), (x + 340 * k, y + 60 * k), (x, y + 80 * k)], WHITE, d)
# the water, back to front: every sheet lies deeper and starts lower
for y, c, d, a, ph in ((985, "#7fd6d0", 800, 24, 0), (1060, "#4fc0c4", 700, 28, 1.1), (1320, "#2ba0b4", 600, 32, 2.2), (1660, "#1b7ea0", 500, 34, .6),
                       (2010, "#155f88", 400, 36, 1.7), (2380, "#10456d", 300, 36, 2.9), (2790, "#0b2e50", 200, 34, .2)):
    layer(y, c, d, a, 210, ph)
# the floor in three steps: shelf, slope, trench
sheet([(-500, 1560), (300, 1600), (900, 1720), (1350, 1960), (1650, 2300), (2000, 2620), (2600, 2860), (3300, 3010), (3900, 3230), (4300, 3700), (4300, 4300), (-500, 4300)], card("#0d3a52"), 470)
sheet([(-500, 1760), (200, 1800), (720, 1930), (1100, 2190), (1400, 2560), (1900, 2900), (2600, 3130), (3300, 3260), (3800, 3480), (4100, 4300), (-500, 4300)], card("#0a2c42"), 260)
sheet([(-500, 2050), (150, 2080), (560, 2250), (860, 2560), (1150, 2900), (1700, 3200), (2500, 3380), (3250, 3500), (3650, 4300), (-500, 4300)], card("#071e30"), 60)
sheet([(6900, 2300), (6500, 2420), (6330, 2760), (6240, 3120), (6120, 3380), (5960, 4300), (6900, 4300)], card("#071e30"), 60)
sheet([(3900, 4300), (4150, 3560), (4700, 3500), (5300, 3530), (5900, 3490), (6300, 4300)], card("#06182a"), 120)
# a boat
B = 640
sheet([(690, 905), (1290, 905), (1190, 1040), (800, 1040)], CORAL, B, smooth=False)
sheet([(985, 390), (985, 860), (1290, 860)], WHITE, B + 20, smooth=False); sheet([(955, 470), (955, 860), (740, 860)], card("#ffe3c2"), B + 30, smooth=False)
box(966, 370, 12, 540, card("#6d3b2c"), B + 26, 14, 2)


def fish(x, y, k, colour, d, way=1, eye="#fbf6ea"):
    s = lambda pts: [(x + a * k * way, y + b * k) for a, b in pts]
    sheet(s([(100, 0), (50, -46), (-30, -44), (-92, -6), (-92, 6), (-30, 44), (50, 46)]), card(colour), d)
    sheet(s([(-80, 0), (-160, -58), (-138, 0), (-160, 58)]), card(colour), d + 8, smooth=False)
    sheet(s([(16, -8), (-26, -30), (-34, 22), (4, 20)]), card("#ffffff" if k > .9 else colour), d - 14, 8)
    rod(x + 58 * k * way, y - 10 * k, 9 * k, 8, card(eye), d - 14, face=True)


# sunlight: a busy shelf
for i, (x, y) in enumerate(((2050, 1530), (2230, 1600), (2420, 1545), (2600, 1625), (2790, 1560), (2300, 1700), (2520, 1730))): fish(x, y, .62, ("#ff6b4a", "#ffc02e")[i % 2], 470 + i * 4)
for x, y, h, c, d in ((250, 1800, 330, "#ff6b4a", 230), (430, 1850, 240, "#ff9d4d", 210), (90, 1790, 250, "#ffc02e", 200), (620, 1915, 210, "#f2557a", 220), (800, 2010, 260, "#ff6b4a", 235)):
    for j in range(5):
        a = (j - 2) * .3; tube([(x, y + 40, d), (x + 60 * math.sin(a), y - h * .45, d - 6 * j), (x + h * .75 * math.sin(a), y - h * math.cos(a), d - 6 * j)], 15, card(c))
        ball(x + h * .75 * math.sin(a), y - h * math.cos(a), 24, card(c), d - 6 * j)
for x, h, d in ((1000, 420, 380), (1080, 520, 390), (1165, 380, 370)):
    sheet([(x - 18, 2150), (x - 40, 2150 - h * .4), (x + 10, 2150 - h * .7), (x - 10, 2150 - h), (x + 40, 2150 - h * .65), (x + 6, 2150 - h * .35), (x + 24, 2150)], card("#3fae7c"), d)
# twilight: a sperm whale
w = lambda pts, k=1.0, x=3820, y=2170: [(x + a * k, y + b * k) for a, b in pts]
sheet(w([(620, -60), (600, -170), (440, -215), (100, -205), (-250, -130), (-520, -40), (-700, 0), (-520, 60), (-250, 110), (150, 130), (480, 90), (590, 20)]), card("#8fb8c9"), 330, 22)
sheet(w([(-660, 0), (-800, -130), (-900, -150), (-830, -30), (-900, 90), (-790, 80)]), card("#7ba7ba"), 345, 18); sheet(w([(120, 90), (30, 240), (-60, 250), (-10, 90)]), card("#7ba7ba"), 310, 14)
sheet(w([(560, 40), (300, 76), (140, 118), (420, 108), (560, 72)]), WHITE, 312, 8); rod(4140, 2205, 13, 10, card("#0b2e50"), 312, face=True)
# midnight: an anglerfish and its lamp
s = lambda pts: [(5560 + a, 2520 + b) for a, b in pts]
sheet(s([(-250, 10), (-200, -120), (-30, -180), (170, -110), (290, -20), (290, 30), (170, 110), (-20, 160), (-190, 120)]), card("#3a2350"), 190, 22)
sheet(s([(260, 0), (400, -100), (370, 0), (400, 110)]), card("#4d2f68"), 205, 14, False); sheet(s([(20, -150), (90, -250), (180, -210), (150, -110)]), card("#4d2f68"), 210, 12)
sheet(s([(-256, 0), (-90, 28), (-60, 70), (-200, 104)]), card("#120a1e"), 172, 8, False)
for i in range(6): sheet(s([(-240 + i * 28, 6 + i * 5), (-222 + i * 28, 9 + i * 5), (-229 + i * 28, 50 + i * 3)]), WHITE, 164, 6, False)
rod(5470, 2460, 26, 10, WHITE, 172, face=True); rod(5466, 2460, 11, 10, card("#120a1e"), 164, face=True)
tube([(5530, 2350, 180), (5440, 2230, 160), (5310, 2220, 140), (5270, 2310, 130)], 7, card("#4d2f68")); ball(5268, 2335, 32, paint("#fff0b0", glow=14), 130); light(5268, 2350, 60, 34, "#ffe9a8", 40)
for i in range(26):
    x, y, r, d = rnd.randint(3300, 6200), rnd.randint(2440, 3300), rnd.choice((5, 6, 9)), rnd.randint(60, 180)
    if not (4700 < x < 6350 and 2680 < y < 2900 or 4300 < x < 5000 and y > 2980):  # keep them off the words
        ball(x, y, r, paint("#8ff0e0", glow=4), d)
# the trench: a small round submersible
k = 60
ball(5150, 3330, 92, card("#ffc02e"), k); rod(5215, 3330, 54, 30, WHITE, k - 74, face=True); rod(5215, 3330, 42, 36, paint("#bff4ff", .1, glow=1.6), k - 76, face=True)
box(5030, 3412, 240, 26, CORAL, k - 40, 90, 10); rod(5030, 3330, 34, 40, CORAL, k, turn=90); box(5110, 3205, 80, 40, CORAL, k - 30, 60, 8)
light(5290, 3330, -40, 90, "#fff1c9", 60, aim=(5800, 3500, 120)); light(5215, 3300, -110, 14, "#dffaff", 30)
# late sun from the top left, so every sheet throws a shadow on the next
light(-600, -2600, -3600, 60000, "#fff0dc", 500, aim=(3200, 1500, 400)); light(7400, 4200, -4200, 6000, "#8fc7ff", 1200, aim=(3600, 2400, 200))
shoot("#d9ecff", .55, look="AgX - Punchy", exposure=.7)
