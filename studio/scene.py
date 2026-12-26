"""Builds and renders the homepage block world. Every block sits on one grid and uses a 16x16 texture drawn below.

blender -b --factory-startup -P studio/scene.py -- OUT.png 2400 1000 160
Then: python studio/scene_webp.py OUT.png and node studio/og.cjs
"""
import math
import sys

import bpy
import numpy as np

args = sys.argv[sys.argv.index('--') + 1:]
OUT = args[0]
W, H, SAMPLES = (int(a) for a in (args[1:4] if len(args) > 3 else (1200, 500, 48)))
rng = np.random.default_rng(11)

# ---------------------------------------------------------------- textures (16x16, original)
TILES = {}


def rgb(*hexes):
    return np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in hexes], float) / 255


def tile(name, px, alpha=None):
    out = np.ones((16, 16, 4))
    out[..., :3] = px
    if alpha is not None:
        out[..., 3] = alpha
    TILES[name] = out


def speckle(pal, weights, seed):
    r = np.random.default_rng(seed)
    return rgb(*pal)[r.choice(len(pal), (16, 16), p=np.array(weights) / sum(weights))]


DIRT = (['7a5538', '8a6243', '69472e', '96704f', '5b3d28'], [5, 5, 4, 2, 2])
GRASS = (['5f9a3c', '6aa845', '548b35', '76b44f', '4a7d2f'], [6, 6, 5, 2, 2])
tile('dirt', speckle(*DIRT, 1))
tile('grass', speckle(*GRASS, 2))
side = speckle(*DIRT, 3)
top = speckle(*GRASS, 4)
drip = np.random.default_rng(5).integers(2, 6, 16)
for c in range(16):
    side[:drip[c], c] = top[:drip[c], c]
tile('grass_side', side)
tile('stone', speckle(['7d8086', '74777d', '878a90', '6a6d73'], [6, 5, 4, 2], 6))
tile('sand', speckle(['d8c793', 'cfbd87', 'e2d3a3', 'c4b17b'], [6, 5, 3, 2], 7))
tile('snow', speckle(['eef4fa', 'e3ecf5', 'f8fbff'], [6, 3, 3], 8))
tile('gravel', speckle(['7f7a76', '8f8a86', '6d6864', '9d9893'], [4, 4, 4, 2], 9))
path = speckle(['a5854f', '97783f', 'b3935c', '8a6d3a'], [5, 4, 3, 2], 10)
tile('path', path)

# cobblestone: rounded stones over dark mortar
cob = np.zeros((16, 16, 3)) + rgb('4b4d52')[0]
stones = [(0, 0, 5, 4), (6, 0, 10, 3), (11, 0, 15, 5), (0, 5, 3, 9), (4, 5, 9, 8), (10, 6, 13, 10), (14, 6, 15, 10),
          (0, 10, 5, 13), (6, 9, 9, 13), (10, 11, 15, 14), (0, 14, 3, 15), (4, 14, 9, 15), (6, 4, 10, 4)]
r = np.random.default_rng(12)
for x0, y0, x1, y1 in stones:
    base = rgb('797c82', '86898f', '6d7076')[r.integers(3)]
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if (x, y) in ((x1, y1), (x0, y1)) and x1 - x0 > 1:
                continue
            cob[y, x] = base * (1.12 if y == y0 else .86 if y == y1 else 1) * r.uniform(.96, 1.04)
tile('cobble', cob)


def planks(name, base, seed):
    r = np.random.default_rng(seed)
    px = np.zeros((16, 16, 3))
    for row in range(4):
        shade = r.uniform(.94, 1.06)
        for y in range(4):
            streak = np.repeat(r.uniform(.93, 1.05, 8), 2)
            px[row * 4 + y] = rgb(base)[0] * shade * streak[:, None]
        px[row * 4 + 3] *= .68
        px[row * 4:row * 4 + 3, (3, 11, 7, 14)[row]] *= .74
    tile(name, px)


planks('oak', 'b8935a', 13)
planks('spruce', '7b5a36', 14)
planks('dark', '4d3420', 15)


def bark(name, base, seed):
    r = np.random.default_rng(seed)
    px = np.zeros((16, 16, 3))
    for x in range(16):
        col = r.choice([.72, .9, 1.02, 1.14])
        for y in range(16):
            px[y, x] = rgb(base)[0] * col * r.choice([.9, 1, 1.08])
    tile(name, px)


bark('oak_log', '6d5433', 16)
bark('spruce_log', '4a3421', 17)
bark('birch_log', 'd5d3c8', 18)
b = TILES['birch_log']
for x, y, n in ((1, 2, 4), (9, 5, 5), (4, 9, 3), (11, 12, 4), (0, 14, 3)):
    b[y, x:x + n, :3] = rgb('3a3833')[0]
ring = np.zeros((16, 16, 3))
for y in range(16):
    for x in range(16):
        d = int(max(abs(x - 7.5), abs(y - 7.5)))
        ring[y, x] = rgb('6d5433')[0] if d >= 7 else rgb('b8935a')[0] * (1 if d % 2 else .82)
tile('log_top', ring)


def leaves(name, pal, seed, holes=.2):
    r = np.random.default_rng(seed)
    tile(name, speckle(pal, [5, 5, 4, 2], seed), (r.random((16, 16)) > holes).astype(float))


leaves('oak_leaves', ['3f7a2a', '4b8a33', '346822', '5a9b3f'], 19)
leaves('spruce_leaves', ['2f5a3c', '376746', '274c32', '427552'], 20, .16)
leaves('birch_leaves', ['6f9440', '7ea44b', '608436', '8fb45a'], 21)

win = np.zeros((16, 16, 3))
for y in range(16):
    for x in range(16):
        edge = x in (0, 15) or y in (0, 15) or x in (7, 8) or y in (7, 8)
        glow = 1.12 - .035 * math.hypot(x - 7.5, y - 9)
        win[y, x] = rgb('4d3420')[0] if edge else np.minimum(rgb('ffae3d')[0] * glow, 1)
tile('window', win)
door = TILES['spruce'][..., :3].copy() * 1.15
door[:, (0, 15)] *= .6
door[(0, 15), :] *= .6
door[7:9, 12:14] = rgb('d8c06a')[0]
tile('door', door)
lamp = np.zeros((16, 16, 3)) + rgb('ffb244')[0]
lamp[(0, 1, 14, 15), :] = rgb('3b3f49')[0]
lamp[:, (0, 15)] = rgb('3b3f49')[0]
lamp[5:11, 5:11] = rgb('ffdf94')[0]
tile('lamp', lamp)
wool = speckle(['ece9e1', 'e0dcd2', 'f5f3ed'], [5, 4, 3], 22)
tile('wool', wool)
for nm, c in (('skin', 'c99871'), ('mint', '5fdca2'), ('navy', '34456e'), ('hair', '4a2f1d'), ('coral', 'dd6f4e'),
              ('hay', 'cfa53a'), ('iron', '3b3f49'), ('red', 'd8473f'), ('yellow', 'f0cc45'), ('stem', '4a8a35')):
    tile(nm, rgb(c)[0] * np.random.default_rng(len(nm) * 7).choice([.93, 1, 1.05], (16, 16, 1)))
blades = np.zeros((16, 16))
r = np.random.default_rng(23)
for x in range(1, 15):
    blades[16 - r.integers(5, 14):, x] = r.random() > .25
tile('tallgrass', speckle(*GRASS, 24), blades)

names = list(TILES)
COLS = 8
ROWS = -(-len(names) // COLS)
atlas = np.zeros((ROWS * 16, COLS * 16, 4))
for i, n in enumerate(names):
    atlas[i // COLS * 16:i // COLS * 16 + 16, i % COLS * 16:i % COLS * 16 + 16] = TILES[n]
image = bpy.data.images.new('atlas', COLS * 16, ROWS * 16, alpha=True)
image.alpha_mode = 'CHANNEL_PACKED'
image.pixels = np.flipud(atlas).ravel()
image.pack()
TID = {n: i for i, n in enumerate(names)}

# ---------------------------------------------------------------- world grid
X0, X1, Y0, Y1, Z0, Z1 = -150, 130, -6, 230, -6, 74
grid = np.zeros((X1 - X0, Y1 - Y0, Z1 - Z0), np.uint8)
BLOCK = {}  # id -> (top, side, bottom)
IDS = {}


def block(name, top, side=None, bottom=None):
    IDS[name] = len(IDS) + 1
    BLOCK[IDS[name]] = (TID[top], TID[side or top], TID[bottom or top])


block('grass', 'grass', 'grass_side', 'dirt')
for n in ('dirt', 'stone', 'sand', 'snow', 'gravel', 'path', 'cobble', 'oak', 'spruce', 'dark', 'window', 'lamp', 'hay'):
    block(n, n)
for n in ('oak_log', 'spruce_log', 'birch_log'):
    block(n, 'log_top', n, 'log_top')
for n in ('oak_leaves', 'spruce_leaves', 'birch_leaves'):
    block(n, n)
LEAF = [IDS[n] for n in ('oak_leaves', 'spruce_leaves', 'birch_leaves')]


def put(x, y, z, name, force=True):
    if X0 <= x < X1 and Y0 <= y < Y1 and Z0 <= z < Z1:
        if force or grid[x - X0, y - Y0, z - Z0] == 0:
            grid[x - X0, y - Y0, z - Z0] = IDS[name] if name else 0


def noise(x, y, scale, seed):
    r = np.random.default_rng(seed)
    n = 64
    lat = r.random((n, n))
    u, v = x / scale + 1000, y / scale + 1000
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    f, g = u - i, v - j
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    at = lambda a, b: lat[a % n, b % n]
    return (at(i, j) * (1 - f) + at(i + 1, j) * f) * (1 - g) + (at(i, j + 1) * (1 - f) + at(i + 1, j + 1) * f) * g


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


xs, ys = np.meshgrid(np.arange(X0, X1), np.arange(Y0, Y1), indexing='ij')
wob = (noise(xs, ys, 13, 1) - .5) * 12 + (noise(xs, ys, 5, 2) - .5) * 4
right = smooth((xs - 7 + wob * .7 + np.maximum(ys - 48, 0) * .75 - np.maximum(14 - ys, 0) * .4) / 24)
left = smooth((-46 - xs + wob - np.maximum(ys - 60, 0) * .2) / 18)
far = smooth((ys - 82 + wob * 1.3 + np.maximum(-xs - 10, 0) * .12) / 24)
hills = noise(xs, ys, 34, 3) * .65 + noise(xs, ys, 15, 4) * .35
ridge = smooth((ys - 118) / 70)
height = -4 + right * (7.6 + smooth((xs - 44) / 40) * 13 * (.5 + hills))
height = np.maximum(height, -4 + left * (9 + 9 * hills))
height = np.maximum(height, -4 + far * (7 + 5 * hills) + ridge * (4 + 82 * np.maximum(hills - .28, 0)))
# level building plots
HX, HY, HZ = 20, 32, 4
BX, BY, BZ = 19, 96, 4


def flatten(cx, cy, rx, ry, z):
    global height
    d = np.maximum(np.abs(xs - cx) / rx, np.abs(ys - cy) / ry)
    k = smooth((1.75 - d) / .75)
    height = height * (1 - k) + (z - 1) * k


flatten(HX + 5, HY + 3, 11, 9, HZ)
flatten(BX + 4, BY + 3, 9, 7, BZ)
ground = np.round(height).astype(int)
for i in range(X1 - X0):
    for j in range(Y1 - Y0):
        g = min(ground[i, j], Z1 - 2)
        k = g - Z0 + 1
        beach = g <= 0
        steep = max(abs(g - ground[min(i + 1, X1 - X0 - 1), j]), abs(g - ground[i, max(j - 1, 0)])) >= 3
        col = grid[i, j]
        col[:max(k - 3, 0)] = IDS['stone']
        if g >= 36 + 5 * hills[i, j]:
            col[max(k - 3, 0):k] = IDS['stone']
            if not steep:
                col[k - 1] = IDS['snow']
        elif (steep and g > 9) or g > 19 + 9 * noise(np.array(i), np.array(j), 9, 51):
            col[max(k - 3, 0):k] = IDS['stone']
        else:
            col[max(k - 3, 0):k] = IDS['sand' if beach else 'dirt']
            if not beach:
                col[k - 1] = IDS['grass']


def gz(x, y):
    return int(ground[x - X0, y - Y0]) + 1


boxes, crosses, lights = [], [], []  # partial blocks, plants, lamps


def box(x0, y0, z0, x1, y1, z1, tex, top=None):
    boxes.append((x0, y0, z0, x1, y1, z1, TID[tex], TID[top or tex]))


def lantern(x, y, z, power=150):
    box(x + .3, y + .3, z, x + .7, y + .7, z + .5, 'lamp', 'iron')
    box(x + .4, y + .4, z + .5, x + .6, y + .6, z + .62, 'iron')
    lights.append((x + .5, y + .5, z + .3, power))


def post(x, y, z=None):
    z = gz(x, y) if z is None else z
    box(x + .36, y + .36, z, x + .64, y + .64, z + 1.5, 'spruce_log')
    lantern(x, y, z + 1.5)


# ---------------------------------------------------------------- houses
def house(x, y, z, w, d, wall, frame, roof, storeys=1, chimney=True):
    """Gable faces the camera (-y); the ridge runs away from it."""
    tall = 4 * storeys
    for i in range(-1, w + 1):
        for j in range(-1, d + 1):
            for k in range(z - 5, z):
                put(x + i, y + j, k, 'cobble')
            for k in range(z, z + 26):
                put(x + i, y + j, k, None)
    for i in range(w):
        for j in range(d):
            for k in range(tall):
                if i in (0, w - 1) or j in (0, d - 1):
                    corner = i in (0, w - 1) and j in (0, d - 1)
                    put(x + i, y + j, z + k, frame if corner else 'cobble' if k == 0 else wall)
    for s in range(1, storeys + 1):  # beams that stick out at each floor
        for i in range(w):
            put(x + i, y, z + 4 * s - 1, frame)
    mid = w // 2
    for i in range(w):  # gable wall
        for k in range(min(i, w - 1 - i)):
            for j in (0, d - 1):
                put(x + i, y + j, z + tall + k, wall)
    # stair roof, one block out over the walls
    for i in range(-1, mid + 1):
        zt = z + tall + i
        for xx, inner in ((x + i, 1), (x + w - 1 - i, -1)):
            if i == mid:
                box(xx, y - 1, zt - .0, xx + 1, y + d + 1, zt + .5, roof)
                continue
            box(xx, y - 1, zt, xx + 1, y + d + 1, zt + .5, roof)
            a, b = (xx + .5, xx + 1) if inner > 0 else (xx, xx + .5)
            box(a, y - 1, zt + .5, b, y + d + 1, zt + 1, roof)
    # windows and door on the front
    for s in range(storeys):
        for wx in (2, w - 3):
            put(x + wx, y, z + 4 * s + 1, 'window')
            if not s:
                put(x + wx, y, z + 2, 'window')
                box(x + wx - .1, y - .45, z + .62, x + wx + 1.1, y, z + 1, 'spruce', 'dirt')
                for q in range(3):
                    crosses.append((x + wx + .2 + q * .3, y - .22, z + 1, .32, ('red', 'yellow', 'coral')[q]))
    put(x + mid, y, z + tall + mid - 3, 'window')
    for k in (0, 1):
        put(x + mid, y, z + k, None)
        box(x + mid, y + .1, z + k, x + mid + 1, y + .3, z + k + 1, 'door')
    for yy in range(2, d - 1, 3):  # side windows
        for s in range(storeys):
            for k in (1, 2):
                put(x, y + yy, z + 4 * s + k, 'window')
                put(x + w - 1, y + yy, z + 4 * s + k, 'window')
    lantern(x + mid - 1, y - 1, z + 2.4, 130)
    box(x + mid - .6, y - .5, z + 3, x + mid - .4, y, z + 3.12, 'iron')
    lantern(x + mid + 1, y - 1, z + 2.4, 130)
    box(x + mid + 1.4, y - .5, z + 3, x + mid + 1.6, y, z + 3.12, 'iron')
    if chimney:
        for k in range(z, z + tall + mid + 2):
            put(x + w - 2, y + d - 3, k, 'cobble')
        box(x + w - 2, y + d - 3, z + tall + mid + 2, x + w - 1, y + d - 2, z + tall + mid + 2.5, 'cobble')


house(HX, HY, HZ, 11, 9, 'oak', 'spruce_log', 'dark', storeys=1)
# side wing with its own lower roof
house(HX + 10, HY + 3, HZ, 7, 6, 'spruce', 'oak_log', 'dark', chimney=False)
house(BX, BY, BZ, 9, 8, 'spruce', 'oak_log', 'cobble', storeys=1)

# path from the door to the dock
px = HX + 5
trail = []
for t in range(0, 24):
    yy = HY - 2 - t
    xx = int(round(px - 11 * smooth(np.array(t / 15.)).item() + 0))
    if yy < Y0 + 2:
        break
    trail.append((xx, yy))
for xx, yy in trail:
    for a in (0, 1):
        g = gz(xx + a, yy)
        if g > 1:
            put(xx + a, yy, g - 1, 'path')
            put(xx + a, yy, g, None)

# dock out into the lake
DY = 26
DX = 15  # where the dock leaves the shore
for i in range(15):
    xx = DX - i
    for a in (0, 1, 2):
        box(xx, DY + a, 1.0, xx + 1, DY + a + 1, 1.25, 'spruce')
    if i % 4 == 2:
        for a in (0, 2.75):
            box(xx + .35, DY + a, -4, xx + .6, DY + a + .25, 1.9 if a == 0 else 1.0, 'spruce_log')
box(DX - 13.7, DY + 2.4, 1.25, DX - 13.4, DY + 2.7, 2.6, 'spruce_log')
lantern(DX - 14.05, DY + 2.05, 2.6, 150)
box(DX - 5.65, DY + 2.4, 1.25, DX - 5.35, DY + 2.7, 2.6, 'spruce_log')
lantern(DX - 6, DY + 2.05, 2.6, 150)
# rowing boat
bx, by = DX - 9.5, DY - 2.4
box(bx, by, .72, bx + 3.4, by + 1.5, .92, 'oak')
box(bx, by, .9, bx + 3.4, by + .2, 1.4, 'oak')
box(bx, by + 1.3, .9, bx + 3.4, by + 1.5, 1.4, 'oak')
box(bx, by, .9, bx + .2, by + 1.5, 1.4, 'oak')
box(bx + 3.2, by, .9, bx + 3.4, by + 1.5, 1.4, 'oak')
box(bx + 1.8, by + .2, 1.1, bx + 2.3, by + 1.3, 1.2, 'spruce')
# far dock, facing the first
for i in range(7):
    for a in (0, 1):
        box(BX + 4 + a, BY - 4 - i - 5, 1.0, BX + 5 + a, BY - 3 - i - 5, 1.25, 'spruce')
box(BX + 4, BY - 15, 1.25, BX + 4.3, BY - 14.7, 2.6, 'spruce_log')
lantern(BX + 3.65, BY - 15.35, 2.6, 500)

# lamps, hay and a fence by the big house
for x, y in ((HX - 3, HY - 4), (HX + 9, HY - 5), (HX - 4, HY + 6), (BX - 3, BY - 2), (BX + 11, BY - 2)):
    post(x, y)
for i in range(8):
    x, y = HX + 11 + i, HY - 6
    z = gz(x, y)
    box(x + .38, y + .38, z, x + .62, y + .62, z + 1, 'spruce')
    if gz(x + 1, y) == z and i < 7:
        for k in (.38, .75):
            box(x + .62, y + .44, z + k, x + 1.38, y + .56, z + k + .16, 'spruce')
for x, y, k in ((HX + 13, HY + 1, 0), (HX + 14, HY + 1, 0), (HX + 13, HY + 1, 1)):
    put(x, y, gz(x, y) + k, 'hay')

# two friends on the dock, original skins
def friend(x, y, z, shirt, trousers):
    box(x, y, z, x + .25, y + .25, z + .72, trousers)
    box(x + .27, y, z, x + .52, y + .25, z + .72, trousers)
    box(x, y, z + .72, x + .52, y + .25, z + 1.42, shirt)
    box(x - .23, y, z + .76, x - .01, y + .25, z + 1.42, shirt)
    box(x + .53, y, z + .76, x + .75, y + .25, z + 1.42, shirt)
    box(x + .02, y - .12, z + 1.42, x + .5, y + .37, z + 1.75, 'skin')
    box(x, y - .14, z + 1.72, x + .52, y + .39, z + 1.94, 'hair')
    box(x, y + .1, z + 1.5, x + .52, y + .39, z + 1.8, 'hair')
    for e in (.1, .32):
        box(x + e, y - .13, z + 1.55, x + e + .09, y - .11, z + 1.63, 'iron')


friend(DX - 11, DY + 1.2, 1.25, 'mint', 'navy')
friend(DX - 9.4, DY + 1.5, 1.25, 'coral', 'iron')


def sheep(x, y):
    z = gz(int(x), int(y))
    for a in (0, .85):
        for c in (0, .45):
            box(x + a, y + c, z, x + a + .2, y + c + .2, z + .5, 'hair')
    box(x - .1, y - .1, z + .45, x + 1.2, y + .75, z + 1.15, 'wool')
    box(x - .5, y + .1, z + .8, x - .08, y + .55, z + 1.25, 'hair')
    box(x - .35, y + .05, z + 1.15, x - .05, y + .6, z + 1.38, 'wool')


sheep(HX + 8.2, HY - 7.5)
sheep(HX + 11.4, HY - 9.2)

# ---------------------------------------------------------------- trees and plants
taken = []


def clear(x, y, gap):
    if HX - 5 < x < HX + 20 and HY - 9 < y < HY + 11:
        return False
    if BX - 4 < x < BX + 13 and BY - 14 < y < BY + 10:
        return False
    if any(abs(x - a) < 3 and abs(y - b) < 3 for a, b in trail) or (-2 < x < 18 and DY - 5 < y < DY + 5):
        return False
    az = math.degrees(math.atan2(x + 7.5, y + 21))
    if (y < BY and 8 < az < 20) or (y < HY and 18 < az < 43):  # keep both houses in view
        return False
    return all((x - a) ** 2 + (y - b) ** 2 >= gap * gap for a, b in taken)


def oak(x, y, kind='oak', h=None):
    z = gz(x, y)
    h = h or int(rng.integers(5, 8))
    for k in range(h - 3, h + 1):
        rad = 2 if k < h - 1 else 1
        for i in range(-rad, rad + 1):
            for j in range(-rad, rad + 1):
                if abs(i) == rad and abs(j) == rad and (k == h or rng.random() < .55):
                    continue
                put(x + i, y + j, z + k, kind + '_leaves', False)
    for k in range(h):
        put(x, y, z + k, kind + '_log')


def spruce(x, y, h=None):
    z = gz(x, y)
    h = h or int(rng.integers(9, 15))
    rad = 0
    grow = 0
    for k in range(h, 2, -1):
        for i in range(-rad, rad + 1):
            for j in range(-rad, rad + 1):
                if rad and abs(i) == rad and abs(j) == rad:
                    continue
                put(x + i, y + j, z + k, 'spruce_leaves', False)
        grow += 1
        rad = [0, 1, 1, 2, 1, 2, 2, 3, 2, 3, 2, 3, 3, 3][min(grow, 13)] if h > 10 else [0, 1, 0, 1, 2, 1, 2, 2, 1, 2][min(grow, 9)]
    for k in range(h - 1):
        put(x, y, z + k, 'spruce_log')


for x, y, kind, h in ((35, 17, 'oak', 8), (21, 48, 'spruce', 14), (17, 43, 'birch', 7), (47, 37, 'spruce', 17), (31, 49, 'spruce', 17),
                      (38, 50, 'oak', 9), (43, 47, 'spruce', 18), (26, 53, 'oak', 8)):
    taken.append((x, y))
    spruce(x, y, h) if kind == 'spruce' else oak(x, y, kind, h)
for _ in range(9000):
    x, y = int(rng.integers(X0 + 4, X1 - 4)), int(rng.integers(Y0 + 8, Y1 - 6))
    if x > 20 and y < 16:
        continue
    g = gz(x, y)
    if g > 20:
        continue
    if grid[x - X0, y - Y0, g - 1 - Z0] != IDS['grass'] or not clear(x, y, 4.6 if y > 70 else 5.5):
        continue
    if rng.random() > (.75 if noise(np.array(x), np.array(y), 22, 9) > .5 else .08):
        continue
    taken.append((x, y))
    if rng.random() < (.7 if y > 80 or x < -30 else .45):
        spruce(x, y)
    else:
        oak(x, y, 'birch' if rng.random() < .25 else 'oak')
for _ in range(5200):
    x, y = int(rng.integers(-70, 75)), int(rng.integers(Y0 + 1, 75))
    g = gz(x, y)
    if grid[x - X0, y - Y0, g - 1 - Z0] == IDS['grass'] and grid[x - X0, y - Y0, g - Z0] == 0 and not (
            HX - 1 <= x <= HX + 17 and HY - 1 <= y <= HY + 10):
        if rng.random() < .42:
            crosses.append((x + .5, y + .5, g, .8, 'tallgrass'))
        elif rng.random() < .12:
            crosses.append((x + .5, y + .5, g, .55, str(rng.choice(['red', 'yellow', 'coral', 'wool']))))

# ---------------------------------------------------------------- mesh
verts, uvs, tints = [], [], []
FACES = {
    (0, 0, 1): ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)),
    (0, 0, -1): ((0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0)),
    (0, -1, 0): ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)),
    (0, 1, 0): ((1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)),
    (-1, 0, 0): ((0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)),
    (1, 0, 0): ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)),
}
UV = np.array([(0, 0), (1, 0), (1, 1), (0, 1)], float)


def atlas_uv(tid, uv):
    tid = np.asarray(tid)
    e = .002
    u = (tid % COLS)[..., None] + e + uv[..., 0] * (1 - 2 * e)
    v = (ROWS - 1 - tid // COLS)[..., None] + e + uv[..., 1] * (1 - 2 * e)
    return np.stack([u / COLS, v / ROWS], -1)


see = np.isin(grid, [0] + LEAF)
pad = np.pad(see, 1, constant_values=False)
for (dx, dy, dz), corners in FACES.items():
    open_ = pad[1 + dx:pad.shape[0] - 1 + dx, 1 + dy:pad.shape[1] - 1 + dy, 1 + dz:pad.shape[2] - 1 + dz]
    idx = np.argwhere((grid > 0) & open_)
    kinds = grid[idx[:, 0], idx[:, 1], idx[:, 2]]
    slot = 0 if dz == 1 else 2 if dz == -1 else 1
    lut = np.zeros(256, int)
    for k, t in BLOCK.items():
        lut[k] = t[slot]
    tid = lut[kinds]
    base = idx + np.array([X0, Y0, Z0])
    verts.append((base[:, None, :] + np.array(corners)[None]).reshape(-1, 3))
    uvs.append(atlas_uv(tid, np.broadcast_to(UV, (len(tid), 4, 2))).reshape(-1, 2))
    shade = .88 + .24 * noise(base[:, 0].astype(float), base[:, 1].astype(float), 9, 31) + (((base * [73, 151, 283]).sum(1) % 17) / 17 - .5) * .07
    tints.append(np.repeat(shade, 4))
bv, bu, bt = [], [], []
for x0, y0, z0, x1, y1, z1, tex, top in boxes:
    size = np.array([x1 - x0, y1 - y0, z1 - z0])
    for (dx, dy, dz), corners in FACES.items():
        a, b = (0, 1) if dz else (0, 2) if dy else (1, 2)
        # long pieces repeat the texture per block instead of stretching it
        na, nb = max(1, math.ceil(size[a] - 1e-6)), max(1, math.ceil(size[b] - 1e-6))
        c = np.array(corners, float)
        for i in range(na):
            for j in range(nb):
                q = c * size
                q[:, a] = np.minimum(c[:, a] + i, size[a])
                q[:, b] = np.minimum(c[:, b] + j, size[b])
                if tex in (TID['lamp'], TID['door']):
                    uv = c[:, [a, b]]
                else:
                    uv = np.stack([q[:, a] - i, q[:, b] - j], 1)
                bv.append(q + [x0, y0, z0])
                bu.append(atlas_uv(np.array(top if dz else tex), uv))
                bt.append(np.full(4, 1.0))
for x, y, z, s, tex in crosses:
    for sx in (1, -1):
        h = s / 2
        if tex != 'tallgrass':  # flower: thin stem and a square bloom
            break
        bv.append(np.array([(x - h, y - h * sx, z), (x + h, y + h * sx, z), (x + h, y + h * sx, z + s), (x - h, y - h * sx, z + s)]))
        bu.append(atlas_uv(np.array(TID[tex]), UV))
        bt.append(np.full(4, 1.0))
    else:
        continue
    for (w, z0, z1, t) in ((.04, 0, s * .7, 'stem'), (.12, s * .7, s, tex)):
        for corners in FACES.values():
            c = np.array(corners, float)
            bv.append(np.stack([x - w + c[:, 0] * 2 * w, y - w + c[:, 1] * 2 * w, z + z0 + c[:, 2] * (z1 - z0)], 1))
            bu.append(atlas_uv(np.array(TID[t]), UV))
            bt.append(np.full(4, 1.0))
V = np.concatenate(verts + bv)
U = np.concatenate(uvs + bu)
T = np.concatenate(tints + bt)


def build(name, v, mat, uv=None, tint=None):
    n = len(v) // 4
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v))
    me.vertices.foreach_set('co', v.astype(np.float32).ravel())
    me.loops.add(len(v))
    me.loops.foreach_set('vertex_index', np.arange(len(v), dtype=np.int32))
    me.polygons.add(n)
    me.polygons.foreach_set('loop_start', np.arange(0, len(v), 4, dtype=np.int32))
    if uv is not None:
        me.uv_layers.new(name='uv').data.foreach_set('uv', uv.astype(np.float32).ravel())
    if tint is not None:
        me.attributes.new('tint', 'FLOAT', 'POINT').data.foreach_set('value', tint.astype(np.float32))
    me.update(calc_edges=True)
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- materials
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
HAZE = (.50, .27, .30)


def graph(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    nodes, links = m.node_tree.nodes, m.node_tree.links

    def add(kind, **kw):
        n = nodes.new('ShaderNode' + kind)
        for k, v in kw.items():
            setattr(n, k, v)
        return n
    return m, add, links.new


def finish(add, link, shader, start=85, span=330, most=.55, alpha=None):
    """Distance haze, so far hills fade the way they do in a game."""
    cam = add('CameraData')
    rng_ = add('MapRange')
    rng_.inputs['From Min'].default_value = start
    rng_.inputs['From Max'].default_value = start + span
    rng_.inputs['To Max'].default_value = most
    link(cam.outputs['View Distance'], rng_.inputs['Value'])
    ray = add('LightPath')
    mul = add('Math', operation='MULTIPLY')
    link(rng_.outputs[0], mul.inputs[0])
    link(ray.outputs['Is Camera Ray'], mul.inputs[1])
    haze = add('Emission')
    haze.inputs[0].default_value = (*HAZE, 1)
    haze.inputs[1].default_value = .62
    mix = add('MixShader')
    link(mul.outputs[0], mix.inputs[0])
    link(shader, mix.inputs[1])
    link(haze.outputs[0], mix.inputs[2])
    out = mix
    if alpha:  # cut the holes after the haze, or every leaf layer would add its own
        hole, out = add('BsdfTransparent'), add('MixShader')
        link(alpha, out.inputs[0])
        link(hole.outputs[0], out.inputs[1])
        link(mix.outputs[0], out.inputs[2])
    link(out.outputs[0], add('OutputMaterial').inputs[0])


blocks, add, link = graph('blocks')
tex = add('TexImage', image=image, interpolation='Closest')
tint = add('Attribute', attribute_name='tint')
mulc = add('VectorMath', operation='SCALE')
link(tex.outputs['Color'], mulc.inputs[0])
link(tint.outputs['Fac'], mulc.inputs['Scale'])
diff = add('BsdfDiffuse')
link(mulc.outputs[0], diff.inputs[0])
finish(add, link, diff.outputs[0], alpha=tex.outputs['Alpha'])

glow, add, link = graph('glow')
tex = add('TexImage', image=image, interpolation='Closest')
em = add('Emission')
em.inputs[1].default_value = 1.35
link(tex.outputs['Color'], em.inputs[0])
finish(add, link, em.outputs[0], most=.2)

water, add, link = graph('water')
wd = add('BsdfDiffuse')
wd.inputs[0].default_value = (.018, .075, .13, 1)
wg = add('BsdfGlossy')
wg.inputs['Roughness'].default_value = .035
wg.inputs[0].default_value = (.82, .9, 1, 1)
geo = add('NewGeometry')
snap = add('VectorMath', operation='SNAP')  # ripples step per texture pixel, not smoothly
snap.inputs[1].default_value = (1 / 8,) * 3
link(geo.outputs['Position'], snap.inputs[0])
sc = add('Mapping')
sc.inputs['Scale'].default_value = (.32, 1.15, 1)
link(snap.outputs[0], sc.inputs[0])
nt = add('TexNoise')
nt.inputs['Scale'].default_value = 1.0
nt.inputs['Detail'].default_value = 2
link(sc.outputs[0], nt.inputs[0])
sub = add('VectorMath', operation='SUBTRACT')
sub.inputs[1].default_value = (.5, .5, .5)
link(nt.outputs['Color'], sub.inputs[0])
amp = add('VectorMath', operation='MULTIPLY')
amp.inputs[1].default_value = (.035, .085, 0)
link(sub.outputs[0], amp.inputs[0])
nadd = add('VectorMath', operation='ADD')
nadd.inputs[1].default_value = (0, 0, 1)
link(amp.outputs[0], nadd.inputs[0])
nn = add('VectorMath', operation='NORMALIZE')
link(nadd.outputs[0], nn.inputs[0])
link(nn.outputs[0], wg.inputs['Normal'])
fr = add('Fresnel')
fr.inputs[0].default_value = 1.45
wm = add('MixShader')
link(fr.outputs[0], wm.inputs[0])
link(wd.outputs[0], wm.inputs[1])
link(wg.outputs[0], wm.inputs[2])
finish(add, link, wm.outputs[0], most=.3)


def emitter(name, colour, strength):
    m, add, link = graph(name)
    e = add('Emission')
    e.inputs[0].default_value = (*colour, 1)
    e.inputs[1].default_value = strength
    link(e.outputs[0], add('OutputMaterial').inputs[0])
    return m


glowing = np.zeros(len(U) // 4, bool)
centre = U.reshape(-1, 4, 2).mean(1)
cell = (centre[:, 0] * COLS).astype(int) + (ROWS - 1 - (centre[:, 1] * ROWS).astype(int)) * COLS
glowing = np.isin(cell, [TID['window'], TID['lamp']])
q = np.repeat(glowing, 4)
build('world', V[~q], blocks, U[~q], T[~q])
build('lit', V[q], glow, U[q])
build('water', np.array([(-600, -60, .8), (600, -60, .8), (600, 700, .8), (-600, 700, .8)], float), water)

# ---------------------------------------------------------------- sky
CAM = np.array([-7.5, -21, 13.5])
quads = []


def sky_quad(az, el, size, dist=900, h=None):
    """A square facing the camera, az in degrees right of straight ahead."""
    a, e = math.radians(az), math.radians(el)
    f = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])
    rgt = np.cross(f, (0, 0, 1))
    rgt /= np.linalg.norm(rgt)
    up = np.cross(rgt, f)
    c = CAM + f * dist
    s, t = size / 2, (h or size) / 2
    return np.array([c - rgt * s - up * t, c + rgt * s - up * t, c + rgt * s + up * t, c - rgt * s + up * t])


for _ in range(700):
    el = rng.uniform(7, 40)
    if rng.random() < (el - 3) / 18:
        quads.append(sky_quad(rng.uniform(-50, 50), el, rng.choice([1.6, 2.2, 3.0], p=[.6, .3, .1])))
build('stars', np.concatenate(quads), emitter('star', (.85, .92, 1), 2.2))
# square moon: 8x8 pixels, craters on the same pixel grid
moon_px = ['00000000', '00100000', '00000110', '01000110', '00000000', '00011000', '00011001', '00000000']
MAZ, MEL, MS = 25.3, 5.9, 29
light_, dark_ = [], []
whole = sky_quad(MAZ, MEL, MS, 880)
o, ux, uy = whole[0], (whole[1] - whole[0]) / 8, (whole[3] - whole[0]) / 8
for r_, row in enumerate(moon_px):
    for c_, v in enumerate(row):
        p = o + ux * c_ + uy * (7 - r_)
        (dark_ if v == '1' else light_).append(np.array([p, p + ux, p + ux + uy, p + uy]))
build('moon', np.concatenate(light_), emitter('moonlit', (1, .88, .62), 1.7))
build('craters', np.concatenate(dark_), emitter('crater', (.90, .72, .48), 1.25))

# flat square clouds on their own 12-block grid
cm, add, link = graph('cloud')
cd = add('BsdfDiffuse')
cd.inputs[0].default_value = (.86, .82, .9, 1)
ce = add('Emission')
ce.inputs[0].default_value = (.60, .36, .46, 1)
ce.inputs[1].default_value = .42
ca = add('AddShader')
link(cd.outputs[0], ca.inputs[0])
link(ce.outputs[0], ca.inputs[1])
ct = add('BsdfTransparent')
cx = add('MixShader')
cx.inputs[0].default_value = .58
link(ct.outputs[0], cx.inputs[1])
link(ca.outputs[0], cx.inputs[2])
link(cx.outputs[0], add('OutputMaterial').inputs[0])
ii, jj = np.meshgrid(np.arange(-40, 40), np.arange(12, 62), indexing='ij')
field = noise(ii.astype(float), jj.astype(float), 5.5, 41) * .7 + noise(ii.astype(float), jj.astype(float), 2.2, 42) * .3 > .655
cv = []
for (dx, dy, dz), corners in FACES.items():
    for i, j in np.argwhere(field):
        if 20 < math.degrees(math.atan2(ii[i, j], jj[i, j])) < 34:  # leave the moon clear
            continue
        a, b = i + dx, j + dy
        if not dz and 0 <= a < field.shape[0] and 0 <= b < field.shape[1] and field[a, b]:
            continue
        cv.append((np.array(corners, float) + [ii[i, j], jj[i, j], 0]) * [13, 13, 5] + [0, 0, 128])
build('clouds', np.concatenate(cv), cm)

world = bpy.data.worlds.new('dusk')
bpy.context.scene.world = world
world.use_nodes = True
nt_ = world.node_tree
geo = nt_.nodes.new('ShaderNodeTexCoord')
sep = nt_.nodes.new('ShaderNodeSeparateXYZ')
ramp = nt_.nodes.new('ShaderNodeValToRGB')
nt_.links.new(geo.outputs['Generated'], sep.inputs[0])
nt_.links.new(sep.outputs['Z'], ramp.inputs[0])
stops = [(0, (.93, .43, .21)), (.05, (.80, .32, .25)), (.13, (.40, .19, .33)), (.22, (.12, .10, .27)), (.36, (.045, .06, .18)), (1, (.016, .028, .085))]
while len(ramp.color_ramp.elements) < len(stops):
    ramp.color_ramp.elements.new(.5)
for e, (p, c) in zip(ramp.color_ramp.elements, stops):
    e.position, e.color = p, (*c, 1)
bg = nt_.nodes['Background']
nt_.links.new(ramp.outputs[0], bg.inputs[0])
bg.inputs[1].default_value = 1.0


def lamp_ob(name, kind, loc, energy, colour, **kw):
    d = bpy.data.lights.new(name, kind)
    d.energy, d.color = energy, colour
    for k, v in kw.items():
        setattr(d, k, v)
    ob = bpy.data.objects.new(name, d)
    ob.location = loc
    bpy.context.scene.collection.objects.link(ob)
    return ob


sun = lamp_ob('sun', 'SUN', (0, 0, 50), 2.5, (1, .62, .36), angle=math.radians(2))
sun.rotation_euler = (math.radians(66), 0, math.radians(-58))  # low, from the left behind the camera
for i, (x, y, z, p) in enumerate(lights):
    lamp_ob(f'lamp{i}', 'POINT', (x, y - .45, z), p, (1, .60, .24), shadow_soft_size=.25)

cam = bpy.data.cameras.new('cam')
cam.lens_unit = 'FOV'
cam.angle = math.radians(64)
cam.clip_end = 3000
co = bpy.data.objects.new('cam', cam)
co.location = CAM
co.rotation_euler = (math.radians(90 - 3.6), 0, math.radians(-12))
bpy.context.scene.collection.objects.link(co)

s = bpy.context.scene
s.camera = co
s.render.engine = 'CYCLES'
s.cycles.samples = SAMPLES
s.cycles.use_denoising = True
s.cycles.max_bounces = 6
s.cycles.transparent_max_bounces = 24
s.cycles.sample_clamp_indirect = 4
prefs = bpy.context.preferences.addons['cycles'].preferences
for kind in ('HIP', 'OPTIX', 'CUDA'):
    try:
        prefs.compute_device_type = kind
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == kind]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == kind
            s.cycles.device = 'GPU'
            print('GPU', gpus[0].name)
            break
    except TypeError:
        pass
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = W, H, 100
s.view_settings.view_transform = 'AgX'
s.view_settings.look = 'AgX - Medium High Contrast'
s.view_settings.exposure = .55
s.render.image_settings.file_format = 'PNG'
s.render.filepath = OUT
print('faces', len(V) // 4)
bpy.ops.render.render(write_still=True)
