"""Renders the Foreknowledge amulet's inventory icon: a lapis seer's eye with an hourglass pupil in an antique gold setting.

A small signed-distance-field ray marcher in numpy, so the art is original and reproducible.

  py render_icon.py --out <folder> [--size 1280]

Writes foreknowledge-640.png (master), foreknowledge-80.png (what the game shows). Needs numpy and Pillow.
"""
import argparse
import os
import numpy as np
from PIL import Image, ImageFilter

GOLD, SILVER, EYE, GEM = 0, 1, 2, 3
F = np.float32


# ---------- small helpers ----------
def norm(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-8)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t[..., None]


def hash2(ix, iy, seed=0):
    n = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + seed * 974711) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF).astype(F) / 65535


def noise(x, y, seed=0):
    ix, iy = np.floor(x), np.floor(y)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = hash2(ix, iy, seed), hash2(ix + 1, iy, seed)
    c, d = hash2(ix, iy + 1, seed), hash2(ix + 1, iy + 1, seed)
    return (a + (b - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy


def fbm(x, y, seed=0):
    return sum(noise(x * 2 ** i, y * 2 ** i, seed + i) * .5 ** (i + 1) for i in range(4))


def rot(ax, ay, az):
    cx, sx, cy, sy, cz, sz = np.cos(ax), np.sin(ax), np.cos(ay), np.sin(ay), np.cos(az), np.sin(az)
    rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return (rz @ ry @ rx).astype(F)


# ---------- geometry (pendant space: x right, y up, z to the viewer) ----------
HALF_W, HALF_H = .80, .50            # the eye opening
VR = (HALF_W ** 2 + HALF_H ** 2) / (2 * HALF_H)   # radius of the two arcs that make it
VD = VR - HALF_H


def vesica(x, y):
    """Signed distance to the almond outline."""
    x, y = np.abs(x), np.abs(y)
    tip = (y * HALF_W > (x - HALF_W) * -VD) & (x > HALF_W + 0 * y) | ((x - HALF_W) * VD > y * HALF_W)
    return np.where(tip, np.hypot(x - HALF_W, y), np.hypot(x, y + VD) - VR)


def round_cone(p, a, b, ra, rb):
    ab = b - a
    t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - a - t[:, None] * ab, axis=1) - (ra + (rb - ra) * t)


def link(p, c, axis, side, length=.085, r=.062, th=.024):
    """A chain link centred on c, long along axis, its ring lying in the axis/side plane."""
    q = p - c
    u, v = q @ axis, q @ side
    w = q @ np.cross(axis, side)
    u = u - np.clip(u, -length, length)
    return np.hypot(np.hypot(u, v) - r, w) - th


def build_rays():
    """The sunburst behind the eye: long rays up and down, shorter ones towards the corners."""
    rays = []
    for sy in (1, -1):
        for i in range(-4, 5):
            if sy == 1 and i == 0:
                continue                       # the bail sits here
            fx = i / 4 * .66
            y = np.sqrt(VR ** 2 - fx ** 2) - VD
            n = np.array([fx, y + VD]) / VR
            n[0] *= 1.35
            n /= np.linalg.norm(n)
            ln = (.56 if i % 2 == 0 else .36) * (1 - .045 * abs(i))
            if sy == -1 and i == 0:
                ln = .22
            a = np.array([fx, y * sy, -.06], F)
            b = np.array([fx + n[0] * ln, (y + n[1] * ln) * sy, -.12], F)
            rays.append((a + (b - a) * .12, b, .105 if i % 2 == 0 else .080, .014))
    for sx in (1, -1):
        rays.append((np.array([sx * HALF_W, 0, -.03], F), np.array([sx * (HALF_W + .46), 0, -.08], F), .12, .014))
    return rays


RAYS = build_rays()
DROP = np.array([0, -HALF_H - .44, .02], F)
BAIL = np.array([0, HALF_H + .23, .0], F)


def build_chain(to_pendant):
    """Links from the bail to beyond the top edge, laid out in screen space, then moved to pendant space."""
    start = np.linalg.inv(to_pendant) @ BAIL
    out = []
    for end in (np.array([-1.35, 1.30, -.35]), np.array([.82, 1.75, -.35])):
        d = end - start
        d[2] = 0
        ln = np.linalg.norm(d)
        ax = d / ln
        sag = np.array([0, -1, 0]) if end[0] < 0 else np.array([.6, -.4, 0])
        n = int(ln / .185) + 1
        for i in range(n):
            t = (i + .75) * .185 / ln
            c = start + d * t + sag * .10 * np.sin(np.pi * min(t, 1)) + np.array([0, 0, -.10 * min(1, i / 2)])
            face = np.cross(np.array([0, 0, 1.0]), ax)
            side = norm(face * (.95 if i % 2 else .42) + np.array([0, 0, .3 if i % 2 else .95]))
            side = norm(side - (side @ ax) * ax)
            out.append(((to_pendant @ c).astype(F), (to_pendant @ ax).astype(F), (to_pendant @ side).astype(F)))
    return out


CHAIN = []


def scene(p, want_mat=False):
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    v = vesica(x, y)
    th = np.arctan2(y / HALF_H, x / HALF_W)

    # setting: a heavy inner rim, a twisted rope outside it, a backing plate
    rim = np.hypot(v - .045, (z - .06) * .8) - .062
    rope = np.hypot(v - .150, z + .01) - .040 - .017 * np.cos(th * 40)
    plate = np.maximum(v - .15, np.abs(z + .10) - .05)
    gold = np.minimum(np.minimum(rim, rope * .7), plate)
    for a, b, ra, rb in RAYS:
        gold = np.minimum(gold, round_cone(p, a, b, ra, rb))
    # lids: gold crescents that close over the iris from above and below
    q = p - np.array([0, 0, -.30], F)
    ball = np.linalg.norm(q * np.array([.92, .92, 1], F), axis=1) - .665
    lid = np.maximum(np.maximum(ball, v - .02), -(v + .085 + .02 * np.cos(x * 4)))
    gold = np.minimum(gold, lid * .8)
    # bail
    b = p - BAIL
    gold = np.minimum(gold, np.hypot(np.hypot(b[:, 0], b[:, 1]) - .095, b[:, 2]) - .043)
    gold = np.minimum(gold, np.linalg.norm(p - np.array([0, HALF_H + .10, .02], F), axis=1) - .085)
    gold = np.minimum(gold, round_cone(p, np.array([0, -HALF_H - .16, .0], F), np.array([0, -HALF_H - .33, .02], F), .055, .032))
    # setting of the lower drop
    g = p - DROP
    gdist = np.hypot(g[:, 0] * 1.15, g[:, 1] * .85)
    gold = np.minimum(gold, np.hypot(gdist - .118, g[:, 2]) - .034)

    eye = np.maximum(np.maximum(np.linalg.norm(q, axis=1) - .665, v - .03), -z - .10)
    gem = np.linalg.norm(g * np.array([1.15, .85, 1.1], F), axis=1) - .115
    chain = np.full(len(p), 9, F)
    for c, a, s in CHAIN:
        near = np.linalg.norm(p - c, axis=1) - .19
        m = near < .12
        near = np.maximum(near, .02)
        if m.any():
            near[m] = link(p[m], c, a, s)
        chain = np.minimum(chain, near)
    ds = np.stack([gold, chain, eye, gem])
    if want_mat:
        return ds.min(0), ds.argmin(0)
    return ds.min(0)


def normals(p, e=.0025):
    k = np.array([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]], F)
    return norm(sum(k[i] * scene(p + k[i] * e)[:, None] for i in range(4)))


# ---------- light ----------
KEY = norm(np.array([-.55, .75, .62], F))
RIM = norm(np.array([.85, -.35, .25], F))


def env(d):
    """A dark studio: big warm softbox upper left, thin strip right, cool kicker lower right."""
    c = np.zeros_like(d) + np.array([.035, .035, .05], F)
    c += np.array([.30, .27, .24], F) * smooth(-.3, 1, d[:, 1])[:, None]
    k = d @ KEY
    c += np.array([3.6, 3.3, 2.8], F) * smooth(.80, .93, k)[:, None]
    c += np.array([.55, .48, .40], F) * smooth(.2, .8, k)[:, None]
    c += np.array([.55, .85, 1.7], F) * smooth(.72, .95, d @ RIM)[:, None]
    strip = smooth(.10, .02, np.abs(d[:, 0] - .62)) * smooth(-.2, .5, d[:, 1])
    c += np.array([1.1, 1.1, 1.1], F) * strip[:, None]
    return c


def eye_colour(p):
    """Lapis: iris fibres, gold pyrite, the glowing hourglass. Returns (albedo, emission)."""
    x, y = p[:, 0], p[:, 1]
    r, a = np.hypot(x, y), np.arctan2(y, x)
    n = fbm(x * 5 + 9, y * 5 + 3)
    base = mix(np.array([.004, .008, .075], F), np.array([.014, .040, .30], F), smooth(.3, .72, n))
    # iris
    fib = noise(a * 15 + 40, r * 5, 5) * .6 + noise(a * 34 + 90, r * 8, 8) * .4
    iris = mix(np.array([.004, .022, .24], F), np.array([.05, .33, .95], F), smooth(.30, .75, fib))
    iris = iris * (1.25 - .9 * smooth(.20, .41, r))[:, None]
    base = mix(base, iris, smooth(.425, .40, r))
    base *= (1 - .85 * smooth(.035, .0, np.abs(r - .425)))[:, None]
    # gold ring round the iris and pyrite flecks in the stone
    fleck = smooth(.60, .68, fbm(x * 21, y * 30, 21)) * smooth(.40, .47, r)
    base = mix(base, np.array([1.0, .66, .22], F), fleck * .9)
    # hourglass: |x| below a half width that pinches in the middle
    hh = .285
    ay = np.abs(y)
    w = .028 + .150 * smooth(.02, hh * .92, ay)
    d = np.maximum(np.abs(x) - w, ay - hh)
    glass = smooth(.012, -.012, d)
    base *= (1 - .93 * smooth(.075, .015, d))[:, None]
    # sand: the lower bulb full, a little left above, a stream between
    sand = ((y < -.075 - .25 * np.abs(x)) | ((y > .03) & (y < .155 + .30 * np.abs(x))) | (np.abs(x) < .016)).astype(F)
    hot = np.array([2.1, 1.02, .20], F) * (sand * glass)[:, None]
    hot += np.array([.02, .05, .13], F) * ((1 - sand) * glass)[:, None]
    caps = smooth(.012, -.004, np.maximum(np.abs(x) - .20, np.abs(ay - hh - .012) - .020))
    hot += np.array([1.35, .66, .14], F) * caps[:, None]
    halo = np.exp(-np.maximum(d, 0) * 17) * (1 - glass) * smooth(.43, .36, r)
    hot += np.array([.30, .15, .04], F) * halo[:, None]
    hot += iris * (.26 * smooth(.42, .34, r) * smooth(.0, .06, d))[:, None]
    return base, hot


def render(size):
    global CHAIN
    to_screen = rot(-.20, .30, -.36)
    to_p = to_screen.T
    CHAIN = build_chain(to_p)
    ext, off = 1.27, np.array([.0, .06], F)
    g = (np.arange(size, dtype=F) + .5) / size * 2 - 1
    sx, sy = np.meshgrid(g * ext + off[0], -g * ext + off[1])
    o = np.stack([sx.ravel(), sy.ravel(), np.full(size * size, 1.6, F)], 1).astype(F) @ to_screen
    d = (np.array([0, 0, -1], F) @ to_screen).astype(F)
    t = np.zeros(len(o), F)
    alive = np.arange(len(o))
    hit = np.zeros(len(o), bool)
    for _ in range(110):
        dist = scene(o[alive] + d * t[alive, None])
        done = dist < .0012
        hit[alive[done]] = True
        t[alive] += np.maximum(dist, .0005) * .85
        alive = alive[~done & (t[alive] < 3.4)]
        if not len(alive):
            break
    idx = np.nonzero(hit)[0]
    p = o[idx] + d * t[idx, None]
    _, mat = scene(p, True)
    n = normals(p)
    ns, ps = n @ to_screen.T, p @ to_screen.T
    # occlusion and the key light's shadow
    ao = np.zeros(len(p), F)
    for i, s in enumerate((.03, .07, .14, .24)):
        ao += np.maximum(s - scene(p + n * s), 0) / s * (.42, .30, .22, .14)[i]
    ao = np.clip(1 - 1.15 * ao, .04, 1)
    ld = (KEY @ to_screen).astype(F)
    sh, st = np.ones(len(p), F), np.full(len(p), .02, F)
    for _ in range(26):
        h = scene(p + n * .012 + ld * st[:, None])
        sh = np.minimum(sh, 9 * np.maximum(h, 0) / st)
        st += np.clip(h, .015, .12)
    sh = np.clip(sh, 0, 1)

    # surface wear, as a normal wobble on the metal
    wob = np.stack([fbm(p[:, 0] * 17, p[:, 1] * 17, s) - .47 for s in (31, 47, 63)], 1)
    metal = mat <= SILVER
    nm = norm(ns + wob * np.where(metal, .42, .0)[:, None])
    view = np.array([0, 0, 1], F)
    refl = 2 * (nm @ view)[:, None] * nm - view
    fres = (1 - np.clip(nm @ view, 0, 1)) ** 5
    ndl = np.clip(nm @ KEY, 0, 1) * sh
    e = env(refl)
    col = np.zeros_like(p)

    f0 = np.where((mat == GOLD)[:, None], np.array([.92, .53, .17], F), np.array([.42, .38, .35], F))
    grime = smooth(.25, .75, fbm(p[:, 0] * 8, p[:, 1] * 8, 77)) * .45 + .55
    spec = np.clip(nm @ norm(KEY + view), 0, 1) ** 26 * sh
    m = (f0 + (1 - f0) * fres[:, None]) * (e * (.35 + .65 * sh)[:, None]) + f0 * (ndl * .50)[:, None] + f0 * (spec * 1.5)[:, None]
    col[metal] = (m * (ao ** 1.35 * grime)[:, None])[metal]

    alb, emi = eye_colour(p)
    coat = np.clip(nm @ norm(KEY + view), 0, 1)
    gloss = smooth(.9950, .9978, coat) * 2.0 + coat ** 60 * .09
    lit = alb * (.22 + 1.10 * ndl)[:, None] * ao[:, None] + emi * (.45 + .55 * ao)[:, None]
    lit += (.03 + .6 * fres)[:, None] * e * ao[:, None] * .25 + gloss[:, None] * np.array([.85, .93, 1], F)
    lit += np.array([.10, .28, .9], F) * (np.clip(nm @ RIM, 0, 1) ** 2 * .10)[:, None] * ao[:, None]
    col[mat == EYE] = lit[mat == EYE]

    gm = np.array([.006, .035, .34], F) * (.35 + 1.1 * ndl)[:, None] + np.array([.05, .30, 1.0], F) * (np.clip(.35 - (nm @ KEY), 0, 1) * .8)[:, None]
    gm += (smooth(.96, .985, coat) * 2.4)[:, None] + (.05 + .6 * fres)[:, None] * e
    col[mat == GEM] = gm[mat == GEM]

    img = np.zeros((size * size, 4), F)
    img[idx, :3] = col
    img[idx, 3] = 1
    return img.reshape(size, size, 4)


def gauss(im, sigma):
    r = int(sigma * 3) + 1
    k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * sigma ** 2))
    k /= k.sum()
    for ax in (0, 1):
        im = np.apply_along_axis(lambda v: np.convolve(v, k, 'same'), ax, im)
    return im


def finish(img):
    """Bloom, tone curve, sRGB; returns premultiplied linear-ish floats ready to downsample."""
    size = img.shape[0]
    rgb, a = img[..., :3], img[..., 3:]
    over = np.clip(rgb - 1.0, 0, 2.5)
    s = size // 4
    small = over.reshape(s, 4, s, 4, 3).mean((1, 3))
    bloom = np.zeros_like(rgb)
    for rad, w in ((size / 110, .30), (size / 34, .22)):
        bloom += np.repeat(np.repeat(gauss(small, rad / 4), 4, 0), 4, 1) * w
    rgb = (rgb + bloom * 1.1) * a
    rgb = 1 - np.exp(-rgb * 1.55)
    rgb = np.clip(rgb, 0, 1) ** (1 / 2.2)
    rgb = np.clip(rgb + (smooth(0, 1, rgb) - rgb) * .55, 0, 1)
    return np.concatenate([rgb * a, a], -1)


def shrink(pm, to):
    k = pm.shape[0] // to
    return pm.reshape(to, k, to, k, 4).mean((1, 3))


def save(pm, path, sharpen=0.0):
    a = pm[..., 3:]
    rgb = np.where(a > 0, pm[..., :3] / np.maximum(a, 1e-4), 0)
    if sharpen:
        im = Image.fromarray((np.clip(pm[..., :3], 0, 1) * 255).astype(np.uint8))
        blur = np.asarray(im.filter(ImageFilter.GaussianBlur(.8))).astype(F) / 255
        rgb = np.clip(rgb + (pm[..., :3] - blur) * sharpen * a, 0, 1)
    out = np.concatenate([rgb, a], -1)
    Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(path)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='.')
    ap.add_argument('--size', type=int, default=1280, help='render size, a multiple of 640')
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    pm = finish(render(args.size))
    save(shrink(pm, 640), os.path.join(args.out, 'foreknowledge-640.png'))
    save(shrink(pm, 80), os.path.join(args.out, 'foreknowledge-80.png'), sharpen=.7)
