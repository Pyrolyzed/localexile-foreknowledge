"""Renders six Foreknowledge icons in dark metal and blue, each its own design. The mod ships "mox".

  py render_variants.py [name ...] [--out variants] [--size 1280]

Designs: hourglass, armillary, talon, ouroboros, skull, mox. Each writes <name>-640.png (master) and <name>-80.png (game size).
Uses the helpers of render_icon.py. Needs numpy and Pillow.
"""
import argparse
import os
import numpy as np
import render_icon as R
from render_icon import F, norm, smooth, mix, fbm, noise, rot, round_cone

IRON, TRIM, CHAIN, GLOW, CRYSTAL, STONE, BONE, JET, PEARL = range(9)
# reflectance per material; the last three are not metals
F0 = np.array([[.050, .060, .092], [.17, .235, .38], [.095, .108, .145], [.04] * 3, [.05] * 3, [.05] * 3, [.05, .06, .09], [.05] * 3, [.05] * 3], F)


def v3(*a):
    return np.array(a, F)


def length(*a):
    return np.sqrt(sum(c * c for c in a))


def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def many(ds):
    return np.minimum.reduce(ds)


def cones(p, pts, radii, k=.0):
    """A tapering tube through the points."""
    out = None
    for i in range(len(pts) - 1):
        d = round_cone(p, v3(*pts[i]), v3(*pts[i + 1]), radii[i], radii[i + 1])
        out = d if out is None else (smin(out, d, k) if k else np.minimum(out, d))
    return out


def torus(p, c, ring, tube):
    q = p - v3(*c)
    return length(length(q[:, 0], q[:, 1]) - ring, q[:, 2]) - tube


def fold(x, z, n, phase=0.):
    """Repeats the plane n times about its centre; returns the point in the first sector (axis along +x)."""
    a, r = np.arctan2(z, x) - phase, length(x, z)
    s = 2 * np.pi / n
    a = a - s * np.round(a / s)
    return r * np.cos(a), r * np.sin(a)


def ellipsoid(p, c, r):
    q = p - v3(*c)
    r = v3(*r)
    k0, k1 = np.linalg.norm(q / r, axis=1), np.linalg.norm(q / (r * r), axis=1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6)


def bail(p, y, r=.095):
    return torus(p, (0, y, 0), r, .038)


class Design:
    tilt = (-.20, .30, -.30)
    bail = (0, .80, 0)
    ext, off = 1.27, (0, .06)
    lights = ()                        # (position, colour, reach)

    def parts(self, p):                # [(material, distance)]
        raise NotImplementedError

    def glass(self, p):                # a clear shell drawn over the rest
        return None

    def emit(self, p, mat):            # light given off, for any material
        return np.zeros_like(p)

    planes = None                      # crystals: list of (normals, offsets)
    patina = v3(1, 1, 1)               # tints the metal
    metal_shade = v3(1, 1, 1)          # darkens the finished metal, reflections included
    gem_depth = 1.                     # below 1: darker stones
    green = ()                         # which of them are green rather than blue

    def links(self, to_screen):        # the chain, in pendant space
        R.BAIL = v3(*self.bail)
        return R.build_chain(to_screen.T)


class Hourglass(Design):
    """A standing hourglass whose sand is light, caged in twisted black iron."""
    tilt = (.30, .30, -.24)
    bail = (0, 1.00, 0)
    ext, off = 1.22, (0, .08)
    lights = ((v3(0, -.42, 0), v3(.10, .42, 1.3), 3.), (v3(0, .25, 0), v3(.08, .36, 1.1), 3.5))

    def bulbs(self, p):
        y, r = p[:, 1], length(p[:, 0], p[:, 2])
        d = np.minimum(ellipsoid(p, (0, .35, 0), (.36, .30, .36)), ellipsoid(p, (0, -.35, 0), (.36, .30, .36)))
        return smin(d, np.maximum(r - .055, np.abs(y) - .2), .10)

    def glass(self, p):
        return self.bulbs(p)

    def parts(self, p):
        x, y, z = p.T
        r, ay = length(x, z), np.abs(y)
        disc = lambda h, rad, half: length(np.maximum(r - rad, 0), np.maximum(np.abs(ay - h) - half, 0)) - .018
        iron = [disc(.73, .47, .030), disc(.655, .36, .025)]
        fx, fz = fold(x, z, 4, np.pi / 4)
        a = np.arctan2(fz, fx - .455)
        column = length(fx - .455, fz) - .040 - .013 * np.cos(2 * a + y * 26)
        iron.append(np.maximum(column, ay - .72) * .7)
        q = np.stack([fx, ay, fz], 1)
        iron.append(round_cone(q, v3(.455, .74, 0), v3(.56, 1.00, 0), .065, .010))
        gx, gz = fold(x, z, 4)
        iron.append(round_cone(np.stack([gx, ay, gz], 1), v3(.46, .73, 0), v3(.66, .75, 0), .052, .010))
        iron.append(round_cone(np.stack([x, y, z], 1), v3(0, -.75, 0), v3(0, -1.10, 0), .10, .012))
        trim = [length(r - .487, ay - .73) - .026, length(r - .085, y) - .034, length(r - .375, ay - .60) - .022,
                length(fx - .455, ay * 1., fz) - .068, bail(p, 1.0), np.linalg.norm(p - v3(0, .83, 0), axis=1) - .10]
        inner = self.bulbs(p) + .035
        low = np.maximum(inner, (y + .30 + .62 * r) * .8)
        top = np.maximum(np.maximum(inner, .02 - y), (y - .27 - .38 * r) * .8)
        stream = np.maximum(r - .017, np.abs(y + .15) - .24)
        return [(IRON, many(iron)), (TRIM, many(trim)), (GLOW, many([low, top, stream]))]

    def emit(self, p, mat):
        g = fbm(p[:, 0] * 26, p[:, 1] * 26 + p[:, 2] * 19, 3)
        c = mix(v3(.004, .040, .42), v3(.06, .42, 1.55), smooth(.38, .74, g)) * (.75 + .9 * smooth(-.05, .30, p[:, 1]) * smooth(.5, .2, p[:, 1]))[:, None]
        c = mix(c, v3(.7, 1.6, 2.6), smooth(.05, .0, length(p[:, 0], p[:, 2])) * (p[:, 1] < .06))
        return c * (mat == GLOW)[:, None]


class Armillary(Design):
    """Nested rings of a star globe turning about a captive blue star."""
    tilt = (-.18, .28, -.20)
    bail = (0, 1.03, 0)
    ext, off = 1.25, (0, .08)
    lights = ((v3(0, 0, 0), v3(.14, .55, 1.7), 2.2),)
    M2, M3, M4 = rot(1.12, .0, .35), rot(.25, 1.02, .0), rot(-.95, .55, .2)

    @staticmethod
    def band(q, rad, w, h, teeth=0, depth=.012):
        r = length(q[:, 0], q[:, 1])
        if teeth:
            rad = rad + depth * np.sign(np.cos(np.arctan2(q[:, 1], q[:, 0]) * teeth)) * .5
        return length(np.maximum(np.abs(r - rad) - w, 0), np.maximum(np.abs(q[:, 2]) - h, 0)) - .012

    def parts(self, p):
        x, y, z = p.T
        q2, q3, q4 = p @ self.M2, p @ self.M3, p @ self.M4
        iron = [self.band(p, .80, .050, .050), self.band(q2, .665, .022, .075), self.band(q4, .43, .020, .050)]
        fx, fy = fold(x, y, 4, np.pi / 4)
        iron.append(round_cone(np.stack([fx, fy, z], 1), v3(.84, 0, 0), v3(1.13, 0, 0), .070, .008))
        fx, fy = fold(x, y, 12)
        iron.append(np.linalg.norm(np.stack([fx - .87, fy, z], 1), axis=1) - .042)
        trim = [self.band(p, .80, .014, .068, 60) * .8, self.band(q3, .545, .020, .060),
                bail(p, 1.03), np.linalg.norm(p - v3(0, .90, 0), axis=1) - .075]
        ax = norm(v3(.42, .90, .12))
        rod = cones(p, [-ax * .80, ax * .80], [.022, .022])
        trim += [rod, round_cone(p, -ax * .78, -ax * 1.12, .075, .008)]
        for q, rad, a in ((q2, .665, .6), (q2, .665, 3.4), (q3, .545, -.5), (q4, .43, 2.2)):
            trim.append(np.linalg.norm(q - v3(rad * np.cos(a), rad * np.sin(a), 0), axis=1) - .075)
        star = np.linalg.norm(p, axis=1) - .265
        fx, fy = fold(x, y, 4)
        clasp = torus(p @ rot(1.5, 0, .3), (0, 0, 0), .275, .020)
        trim.append(clasp)
        return [(IRON, many(iron)), (TRIM, many(trim)), (GLOW, star)]

    def emit(self, p, mat):
        w = fbm(p[:, 0] * 6 + 3, p[:, 1] * 6 + p[:, 2] * 4, 9)
        s = fbm(p[:, 0] * 9 + w * 5, p[:, 1] * 9 + w * 4, 12)
        c = mix(v3(.002, .020, .26), v3(.16, .80, 2.1), smooth(.40, .68, s)) * (mat == GLOW)[:, None]
        # lit degree marks cut into the two broad bands
        for q, rad, n in ((p @ self.M2, .665, 28), (p @ self.M3, .545, 22)):
            a = np.arctan2(q[:, 1], q[:, 0])
            r = length(q[:, 0], q[:, 1])
            on = smooth(.80, .92, np.cos(a * n)) * smooth(.050, .036, np.abs(q[:, 2])) * (np.abs(r - rad) < .045) * (np.abs(r - rad) > .015)
            c = c + v3(.10, .55, 1.7) * (on * (mat != GLOW))[:, None]
        return c


def shard(foot, tip, radius, seed, waist=.38, sides=6):
    """Planes of a double-pointed crystal from foot to tip."""
    foot, tip = v3(*foot), v3(*tip)
    ax = norm(tip - foot)
    u = norm(np.cross(ax, v3(.3, .1, 1)))
    w = np.cross(ax, u)
    rnd = np.random.default_rng(seed)
    ln = np.linalg.norm(tip - foot)
    ns, os_ = [], []
    for i in range(sides):
        a = 2 * np.pi * (i + rnd.uniform(-.16, .16)) / sides
        out = np.cos(a) * u + np.sin(a) * w
        r = radius * rnd.uniform(.86, 1.08)
        ns.append(out)
        os_.append(out @ foot + r)
        for end, sgn, run in ((tip, 1, ln * (1 - waist)), (foot, -1, ln * waist * .55)):
            n = norm(out * run * rnd.uniform(.85, 1.15) + ax * sgn * r)
            ns.append(n)
            os_.append(n @ end)
    return np.array(ns, F), np.array(os_, F)


class Talon(Design):
    """A long prophetic shard gripped by a black clawed foot."""
    tilt = (.06, .42, -.30)
    bail = (0, .98, 0)
    ext, off = 1.16, (-.10, .06)
    lights = ((v3(0, -.05, 0), v3(.08, .38, 1.35), 2.6), (v3(0, .40, .1), v3(.08, .34, 1.1), 5.))
    planes = [shard((0, .60, 0), (.02, -1.12, .02), .285, 4), shard((-.10, .40, .05), (-.46, -.62, .16), .125, 8),
              shard((.10, .40, .02), (.44, -.48, .20), .115, 15)]

    def parts(self, p):
        x, y, z = p.T
        r = length(x, z)
        iron, trim = [], []
        for k in range(4):
            a = np.pi / 4 + k * np.pi / 2 + (.12 if k % 2 else -.08)
            low = (-.10, .06, -.04, .10)[k]
            at = lambda rad, h: (rad * np.cos(a), h, rad * np.sin(a))
            pts = [at(.10, .66), at(.37, .56), at(.49, .27 + low * .5), at(.45, -.04 + low), at(.27, -.30 + low)]
            iron.append(cones(p, pts[:4], [.10, .088, .072, .060], .03))
            trim.append(cones(p, [pts[3], at(.40, -.18 + low), pts[4]], [.064, .042, .006], .02))
            for j, s in ((1, .112), (2, .096), (3, .078)):
                iron.append(ellipsoid(p, pts[j], (s, s * .9, s)))
        ridged = r - (.20 + .05 * np.cos((y - .62) * 5) + .012 * np.cos(y * 85))
        iron.append(np.maximum(ridged, np.abs(y - .68) - .13) * .6)
        iron.append(ellipsoid(p, (0, .60, 0), (.27, .12, .27)))
        trim += [length(r - .205, y - .80) - .036, length(r - .245, y - .60) - .026, bail(p, .98),
                 np.linalg.norm(p - v3(0, .84, 0), axis=1) - .085]
        crystal = many([(p @ n.T - o).max(1) for n, o in self.planes])
        return [(IRON, many(iron)), (TRIM, many(trim)), (CRYSTAL, crystal)]


class Ouroboros(Design):
    """A spined serpent swallowing its tail round a dial of midnight glass."""
    tilt = (-.30, .30, -.10)
    bail = (0, .93, 0)
    ext, off = 1.18, (0, .07)
    lights = ((v3(0, 0, .25), v3(.06, .30, 1.0), 3.),)
    RAD, HEAD = .68, 2.25              # ring radius, angle of the head
    c, s = np.cos(2.25), np.sin(2.25)
    TO_HEAD = np.array([[s, c, 0], [-c, s, 0], [0, 0, 1]], F)   # columns: forward (clockwise), outward, up

    def along(self, p):
        """0 behind the head to 1 at the tail tip, going anticlockwise."""
        return ((np.arctan2(p[:, 1], p[:, 0]) - self.HEAD) % (2 * np.pi)) / (2 * np.pi)

    def head(self, p):
        return (p - v3(self.RAD * self.c, self.RAD * self.s, .02)) @ self.TO_HEAD

    def parts(self, p):
        x, y, z = p.T
        r, t = length(x, y), self.along(p)
        thick = .080 + .062 * np.clip(np.sin(np.pi * np.clip(t * .9 + .12, 0, 1)), 0, 1) ** .8 - .070 * smooth(.62, 1., t)
        phi = np.arctan2(z, r - self.RAD)
        s = t * 2 * np.pi * self.RAD
        u, v = s / .092, phi / (np.pi / 5)
        a, b = (u + v) * .5, (u - v) * .5
        cell = np.maximum(np.abs(a - np.round(a)), np.abs(b - np.round(b)))
        body = length(r - self.RAD, z) - thick - .016 * smooth(.50, .22, cell) * np.minimum(1, thick / .1)
        iron = [body * .65]
        # spines along the back
        fx, fy = fold(x, y, 26, self.HEAD)
        lean = np.stack([fx, fy, z], 1)
        tall = .20 * smooth(1.0, .55, t) * smooth(.0, .10, t) + .02
        k = np.clip((fx - self.RAD - thick * .75) / tall, 0, 1)
        iron.append((length(fx - (self.RAD + thick * .75 + k * tall), fy + .05 * k, z) - .040 * (1 - k) - .004) * .75)
        # head: skull, open jaws, brow horns
        h = self.head(p)
        m = h * v3(1, 1, 1)
        m[:, 2] = np.abs(m[:, 2] - .02)
        skull = smin(ellipsoid(h, (.06, .03, .02), (.20, .135, .155)), ellipsoid(h, (.25, .055, .02), (.17, .070, .105)), .06)
        jaw = smin(ellipsoid(h, (.04, -.075, .02), (.17, .07, .12)), ellipsoid(h, (.21, -.125, .02), (.15, .040, .080)), .05)
        socket = np.linalg.norm(m - v3(.135, .085, .118), axis=1) - .046
        iron.append(np.maximum(np.minimum(skull, jaw), -socket))
        iron.append(cones(m, [(.02, .10, .10), (-.12, .20, .15), (-.27, .23, .17)], [.050, .034, .005], .02))
        trim = [cones(m, [(.36, .02, .055), (.35, -.075, .055)], [.022, .003]),
                cones(m, [(.27, .02, .075), (.26, -.05, .075)], [.018, .003]),
                cones(m, [(.31, -.12, .04), (.31, -.04, .045)], [.018, .003]),
                torus(p, (0, 0, .0), .515, .030), bail(p, .93), np.linalg.norm(p - v3(0, .835, 0), axis=1) - .07]
        # hands of the dial
        for ang, ln in ((1.05, .40), (2.70, .27)):
            q = p - v3(0, 0, .075)
            d = v3(np.cos(ang), np.sin(ang), 0)
            trim.append(np.maximum(cones(q, [-d * .09, d * ln * .55, d * ln], [.012, .034, .004]), np.abs(q[:, 2]) - .018))
        trim.append(np.linalg.norm((p - v3(0, 0, .07)) * v3(1, 1, 1.4), axis=1) - .060)
        dial = length(np.maximum(r - .50, 0), np.maximum(np.abs(z + .02) - .035, 0)) - .012
        eyes = np.linalg.norm(m - v3(.135, .078, .105), axis=1) - .042
        return [(IRON, many(iron)), (TRIM, many(trim)), (STONE, dial), (GLOW, eyes)]

    def emit(self, p, mat):
        x, y, z = p.T
        r, a = length(x, y), np.arctan2(y, x)
        s = 2 * np.pi / 12
        da = np.abs(a - s * np.round(a / s)) * r
        major = np.abs(np.round(a / s)) % 3 == 0
        ink = smooth(.006, -.004, np.maximum(da - np.where(major, .019, .010), np.abs(r - np.where(major, .395, .415)) - np.where(major, .065, .042)))
        ink = np.maximum(ink, smooth(.011, .004, np.abs(r - .300)))
        ink = np.maximum(ink, smooth(.013, .005, np.abs(r - .478)))
        # an eight-pointed star in the middle
        fx, fy = fold(x, y, 8)
        ink = np.maximum(ink, .75 * smooth(.006, -.006, np.abs(fy) * 1. + (fx - .245) * .22))
        n = fbm(x * 5 + 2, y * 5, 17)
        neb = mix(v3(.002, .008, .05), v3(.012, .085, .42), smooth(.36, .72, n)) * (1.2 - r)[:, None]
        c = (neb + v3(.08, .55, 1.9) * ink[:, None]) * (mat == STONE)[:, None]
        return c + v3(.35, 1.5, 3.) * (mat == GLOW)[:, None]


class Skull(Design):
    """The horned skull of a seer, a third eye open in its brow."""
    tilt = (.02, .34, -.13)
    bail = (0, .80, -.05)
    ext, off = 1.12, (0, .10)
    lights = ((v3(.20, -.02, .30), v3(.08, .45, 1.6), 22.), (v3(-.20, -.02, .30), v3(.08, .45, 1.6), 22.), (v3(0, .34, .62), v3(.05, .25, .9), 9.))

    def parts(self, p):
        m = p.copy()
        m[:, 0] = np.abs(m[:, 0])
        x, y, z = m.T
        bone = ellipsoid(m, (0, .24, -.08), (.47, .45, .55))
        bone = smin(bone, ellipsoid(m, (0, -.16, .18), (.30, .30, .27)), .12)
        bone = smin(bone, cones(m, [(.05, .165, .43), (.24, .165, .38), (.38, .08, .22)], [.060, .068, .05], .03), .05)   # brow
        bone = smin(bone, cones(m, [(.14, -.18, .38), (.30, -.13, .32), (.42, -.04, .10)], [.055, .062, .045], .03), .05)  # cheek
        bone = smin(bone, cones(m, [(0, .12, .46), (0, -.03, .51)], [.045, .035]), .04)                                    # nose bridge
        bone = np.maximum(bone, -(ellipsoid(m, (.19, .005, .42), (.135, .120, .20))))
        bone = np.maximum(bone, -(np.maximum(ellipsoid(m, (.035, -.185, .44), (.050, .085, .14)), -x + .008)))
        bone = np.maximum(bone, -ellipsoid(m, (.36, -.36, .24), (.13, .16, .22)))
        # teeth, along the curve of the jaw
        teeth = []
        for i in range(6):
            a = .115 + i * .235
            tx, tz = .225 * np.sin(a), .19 + .235 * np.cos(a)
            fang = i == 2
            teeth.append(ellipsoid(m, (tx, -.435 - .035 * fang, tz), (.030, .085 + .045 * fang, .036)))
        gum = length(length(x, z - .19) - .215, (y + .375) * .8) - .050
        bone = smin(bone, np.maximum(gum, -z + .14), .04)
        horn = [(.36, .42, -.02), (.62, .55, .0), (.84, .48, .10), (.93, .24, .22), (.88, -.04, .32), (.72, -.20, .40)]
        hr = [.135, .118, .098, .074, .045, .006]
        horns = cones(m, horn, hr, .04)
        ang = np.arctan2(y - .20, x - .55)
        horns = (horns - .010 * np.cos(ang * 34) * smooth(.0, .12, x - .38)) * .75
        ex, ey = m[:, 0], y - .37
        tilt_z = z - .455 + .35 * ey
        alm = R.vesica(ey * 5.0, ex * 5.0) / 5.0                         # an upright almond
        rim = length(alm - .020, tilt_z) - .034
        trim = [rim, bail(p, .80), np.linalg.norm(p - v3(0, .70, -.05), axis=1) - .075]
        trim += [cones(m, [(0, .56, .42), (0, .70, .36)], [.045, .008]), cones(m, [(.10, .50, .42), (.20, .62, .36)], [.034, .006]),
                 cones(m, [(.115, .38, .455), (.24, .42, .42)], [.030, .006])]
        eye = np.maximum(ellipsoid(m, (0, .37, .40), (.135, .20, .125)), alm - .01)
        flame = ellipsoid(m, (.185, -.005, .275), (.080, .070, .05))
        return [(BONE, np.minimum(bone, many(teeth)) * .85), (IRON, horns), (TRIM, many(trim)), (GLOW, np.minimum(eye, flame))]

    def emit(self, p, mat):
        x, y = np.abs(p[:, 0]), p[:, 1]
        ey = y - .37
        r, a = length(p[:, 0], ey), np.arctan2(ey, p[:, 0])
        fib = noise(a * 9 + 40, r * 14, 5) * .6 + noise(a * 21 + 90, r * 20, 8) * .4
        c = mix(v3(.01, .08, .60), v3(.22, 1.0, 2.2), smooth(.3, .7, fib)) * (1.15 - 4.5 * r)[:, None].clip(.25, 1.2)
        slit = smooth(.006, -.006, p[:, 0].__abs__() - .020 * np.sqrt(np.clip(1 - (ey / .115) ** 2, 0, 1)))
        c = c * (1 - .97 * slit)[:, None] + v3(.4, 1.3, 2.2) * (np.exp(-np.maximum(np.abs(p[:, 0]) - .02, 0) * 60) * (1 - slit) * smooth(.14, .08, np.abs(ey)))[:, None] * .7
        fr = length(x - .185, (y + .005) * 1.1)
        socket = mix(v3(.9, 2.2, 3.4), v3(.01, .10, .75), smooth(.012, .062, fr))
        c = np.where((y < .17)[:, None], socket, c)
        return c * (mat == GLOW)[:, None]


def marquise(centre, angle, half, z, sides=5):
    """Planes of a step-cut almond stone lying in the xy plane, long axis at the angle."""
    k = half / R.HALF_W
    c, sn = np.cos(angle), np.sin(angle)
    ns, os_ = [], []
    for sy in (1, -1):
        for i in range(sides):
            x = ((i + .5) / sides * 2 - 1) * R.HALF_W * .93
            y = np.sqrt(R.VR ** 2 - x * x) - R.VD
            n2 = np.array([x, y + R.VD]) / R.VR
            pt, n2 = np.array([x * k, y * k * sy]), np.array([n2[0], n2[1] * sy])
            pt = np.array([c * pt[0] - sn * pt[1] + centre[0], sn * pt[0] + c * pt[1] + centre[1], z])
            n2 = np.array([c * n2[0] - sn * n2[1], sn * n2[0] + c * n2[1], 0])
            for up, inset, lift in ((.45, 0, 0), (1.25, .036, .060), (-1.0, 0, 0)):
                n = norm(n2 + np.array([0, 0, up]))
                ns.append(n)
                os_.append(n @ (pt - n2 * inset + np.array([0, 0, lift])))
    ns.append(np.array([0, 0, 1.]))
    os_.append(z + .088)
    return np.array(ns, F), np.array(os_, F)


class Mox(Design):
    """A great oval of jet, stars drowned in it, on a worn silver medallion with four gemmed points.

    After Magic's Mox Jet (the black oval, its knotted bezel, a chain at each side) and Mox Emerald (step cut, ball prongs),
    and Path of Exile's Ashes of the Stars (gemmed petals, pearls, beading) and Astramentis (the ribbed round medallion).
    """
    tilt = (-.20, .26, -.10)
    ext, off = 1.25, (0, .02)
    patina, gem_depth = v3(.78, .66, .52), .62
    metal_shade = v3(.27, .36, .43)
    lights = ((v3(0, 0, .75), v3(.03, .12, .42), 1.2),)
    PETALS = ((0, .775, np.pi / 2), (0, -.775, np.pi / 2), (.70, 0, 0), (-.70, 0, 0))
    planes = [marquise((x, y), a, .205, .085) for x, y, a in PETALS]
    green = (2, 3)
    LUGS = ((-.66, .56, 0), (.66, .56, 0))
    AX, AY = .335, .435                # the jet oval

    def links(self, to_screen):
        out = []
        for lug, end in zip(self.LUGS, ((-1.40, 1.42, -.25), (1.40, 1.36, -.25))):
            start = to_screen @ v3(*lug)
            d = v3(*end) - start
            d[2] = 0
            ln = np.linalg.norm(d)
            ax = d / ln
            for i in range(int(ln / .185) + 2):
                t = (i + .62) * .185
                c = start + ax * t + v3(0, -.05 * np.sin(np.pi * min(t / ln, 1)), -.05 * min(i, 1))
                face = norm(np.cross(v3(0, 0, 1), ax))
                side = norm(face * (.95 if i % 2 else .42) + v3(0, 0, .3 if i % 2 else .95))
                side = norm(side - (side @ ax) * ax)
                out.append(tuple((to_screen.T @ v).astype(F) for v in (c, ax, side)))
        return out

    def oval(self, x, y):
        k0, k1 = length(x / self.AX, y / self.AY), length(x / self.AX ** 2, y / self.AY ** 2)
        return k0 * (k0 - 1) / np.maximum(k1, 1e-4)

    def parts(self, p):
        x, y, z = p.T
        r, o = length(x, y), self.oval(x, y)
        m = np.stack([np.abs(x), np.abs(y), z], 1)
        # medallion, its four fields ribbed towards the rim
        u, w = (m[:, 0] + m[:, 1]) * .7071, (m[:, 0] - m[:, 1]) * .7071
        disc = length(np.maximum(r - .70, 0), np.maximum(np.abs(z + .06) - .045, 0)) - .012
        pitch = .092
        bars = length(w - pitch * np.round(w / pitch), (z + .004) * .9) - .024
        bars = np.maximum(np.maximum(bars, r - .69), .09 - o)
        iron = [disc * .7]
        trim = [length(r - .725, (z + .015) * .9) - .043, bars * .8]
        fx, fy = fold(x, y, 56)
        trim.append(length(fx - .790, fy, z + .02) - .036)
        # knotted bezel round the jet, with ball prongs
        a = np.arctan2(y / self.AY, x / self.AX)
        knot = np.abs((a / (2 * np.pi) * 18) % 1 - .5) * 2
        bez = length(o - .030, z - .10) - .037 - .015 * smooth(.80, .97, knot)
        trim.append(bez * .8)
        iron.append(np.maximum(np.abs(o - .030) - .045, np.abs(z - .02) - .08))
        for i in range(4):
            b = np.pi / 4 + i * np.pi / 2
            q = (self.AX * 1.0 * np.cos(b), self.AY * 1.0 * np.sin(b), .165)
            trim.append(np.linalg.norm(p - v3(*q), axis=1) - .040)
        # petals: pointed settings, each edged with beads
        for cx, cy, ang in self.PETALS:
            c, s = np.cos(ang), np.sin(ang)
            lx, ly = (x - cx) * c + (y - cy) * s, -(x - cx) * s + (y - cy) * c
            k = .285 / R.HALF_W
            v = R.vesica(lx / k, ly / k) * k
            iron.append(np.maximum(v, np.abs(z - .01) - .075) - .010)
            trim.append(length(v + .012, z - .10) - .024)
            trim.append(length(v + .052, z - .095) - .013)
            out = np.sign(cx + cy)
            tip = v3(cx, cy, .02) + v3(c, s, 0) * out * .27
            iron.append(round_cone(p, tip, tip + v3(c, s, 0) * out * .16, .048, .008))
        # pearls in the four fields
        pc = np.linalg.norm(m - v3(.405, .425, .055), axis=1)
        q = m - v3(.405, .425, .035)
        trim.append(length(length(q[:, 0], q[:, 1]) - .078, q[:, 2]) - .020)
        fine = np.linalg.norm(m - v3(.235, .605, .02), axis=1) - .034
        fine = np.minimum(fine, np.linalg.norm(m - v3(.565, .235, .02), axis=1) - .034)
        # lugs for the chain
        for lug in self.LUGS:
            trim.append(torus(p, lug, .070, .030))
        jet = np.maximum(ellipsoid(p, (0, 0, .06), (self.AX + .01, self.AY + .01, .20)), -z)
        gems = many([(p @ n.T - off).max(1) for n, off in self.planes])
        return [(IRON, many(iron)), (TRIM, many(trim)), (PEARL, np.minimum(pc - .072, fine)), (JET, jet), (CRYSTAL, gems)]

    def emit(self, p, mat):
        x, y = p[:, 0], p[:, 1]
        # ashes of stars: a drifting band of blue dust with a few sharp points
        band = smooth(.30, .0, np.abs(y - x * .9 + .10 * np.sin(x * 9)))
        dust = smooth(.44, .78, fbm(x * 7 + 4, y * 7 + 1, 23)) * band
        c = v3(.012, .10, .52) * dust[:, None]
        for cells, seed, size, power in ((13, 61, .16, 1.), (24, 67, .15, .5)):
            gx, gy = x * cells, y * cells
            ix, iy = np.floor(gx), np.floor(gy)
            jx, jy = R.hash2(ix, iy, seed) * .6 + .2, R.hash2(ix, iy, seed + 1) * .6 + .2
            lit = R.hash2(ix, iy, seed + 2) > .72 - .22 * band
            c = c + v3(.55, 1.2, 2.2) * (smooth(size, 0, length(gx - ix - jx, gy - iy - jy)) * lit * power)[:, None]
        # one four-pointed star, off centre
        sx, sy = np.abs(x - .085), np.abs(y - .10)
        flare = np.exp(-(sx * 95 + sy * 13)) + np.exp(-(sy * 95 + sx * 17)) + 1.3 * np.exp(-length(sx, sy) * 38)
        c = c + v3(.45, 1.15, 2.4) * flare[:, None]
        return c * (mat == JET)[:, None]


DESIGNS = {c.__name__.lower(): c for c in (Hourglass, Armillary, Talon, Ouroboros, Skull, Mox)}
VIEW = v3(0, 0, 1)
KEY, RIM = R.KEY, norm(v3(.85, -.20, .25))


def env(d):
    """Night studio: a cool softbox upper left, a strong blue edge light on the right."""
    c = np.zeros_like(d) + v3(.05, .06, .09)
    c += v3(.30, .36, .48) * smooth(-.3, 1, d[:, 1])[:, None]
    k = d @ KEY
    c += v3(5.2, 5.6, 6.4) * smooth(.78, .94, k)[:, None]
    c += v3(.9, 1.0, 1.25) * smooth(.15, .8, k)[:, None]
    c += v3(.5, 1.5, 4.6) * smooth(.62, .95, d @ RIM)[:, None]
    strip = smooth(.10, .02, np.abs(d[:, 0] - .62)) * smooth(-.2, .5, d[:, 1])
    return c + v3(1.2, 1.7, 2.6) * strip[:, None]


def march(f, o, d, far=3.6, steps=130):
    t, hit, alive = np.zeros(len(o), F), np.zeros(len(o), bool), np.arange(len(o))
    for _ in range(steps):
        dist = f(o[alive] + d * t[alive, None])
        done = dist < .0012
        hit[alive[done]] = True
        t[alive] += np.maximum(dist, .0006) * .85
        alive = alive[~done & (t[alive] < far)]
        if not len(alive):
            break
    return t, hit


def grad(f, p, e=.0022):
    k = np.array([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]], F)
    return norm(sum(k[i] * f(p + k[i] * e)[:, None] for i in range(4)))


def crystal(dz, p, n, d, to_s):
    """Looks into a crystal: bend the ray, find the facet it leaves by, light that and the glowing heart."""
    which = np.stack([np.abs((p @ pn.T - po).max(1)) for pn, po in dz.planes]).argmin(0)
    cosi = -(n @ d)
    eta = 1 / 1.7
    k = np.sqrt(np.maximum(1 - eta * eta * (1 - cosi ** 2), 0))
    r = norm(d[None] * eta + n * (eta * cosi - k)[:, None])
    col = np.zeros_like(p)
    for i, (pn, po) in enumerate(dz.planes):
        s = which == i
        if not s.any():
            continue
        q, rr, thr = p[s].copy(), r[s].copy(), np.ones(s.sum(), F)
        acc = np.zeros_like(q)
        for bounce in range(3):
            den = rr @ pn.T
            tt = np.where(den > 1e-4, (po - q @ pn.T) / np.maximum(den, 1e-4), 99)
            tt = np.where(tt < 1e-3, 99, tt)
            j = tt.argmin(1)
            dist = np.minimum(tt[np.arange(len(j)), j], 1.5)
            mid = q + rr * (dist * .5)[:, None]
            veil = fbm(mid[:, 0] * 7 + mid[:, 2] * 5, mid[:, 1] * 3.5, 41 + i)
            acc += mix(v3(.001, .010, .10), v3(.02, .22, 1.05), smooth(.44, .74, veil)) * (thr * np.minimum(dist * 1.9, .8))[:, None]
            q = q + rr * dist[:, None]
            nn = pn[j]
            out = norm(rr + nn * .35)
            acc += env(out @ to_s.T) * v3(.03, .17, .58) * (thr * .40)[:, None]
            rr = norm(rr - 2 * (rr * nn).sum(1)[:, None] * nn)
            thr = thr * .55
        col[s] = acc
    return col, np.isin(which, dz.green)


def render(dz, size):
    to_s = rot(*dz.tilt)
    links = dz.links(to_s)

    def full(p):
        parts = dz.parts(p)
        chain = np.full(len(p), 9, F)
        for c, a, s in links:
            near = np.linalg.norm(p - c, axis=1) - .19
            m = near < .12
            near = np.maximum(near, .02)
            if m.any():
                near[m] = R.link(p[m], c, a, s)
            chain = np.minimum(chain, near)
        return parts + [(CHAIN, chain)]

    def scene(p):
        return many([d for _, d in full(p)])

    g = (np.arange(size, dtype=F) + .5) / size * 2 - 1
    sx, sy = np.meshgrid(g * dz.ext + dz.off[0], -g * dz.ext + dz.off[1])
    o = np.stack([sx.ravel(), sy.ravel(), np.full(size * size, 1.8, F)], 1).astype(F) @ to_s
    d = (-VIEW @ to_s).astype(F)
    t, hit = march(scene, o, d)
    idx = np.nonzero(hit)[0]
    p = o[idx] + d * t[idx, None]
    parts = full(p)
    mat = np.array([m for m, _ in parts])[np.stack([x for _, x in parts]).argmin(0)]
    n = grad(scene, p)
    ao = np.zeros(len(p), F)
    for s, w in ((.03, .42), (.07, .30), (.14, .22), (.24, .14)):
        ao += np.maximum(s - scene(p + n * s), 0) / s * w
    ao = np.clip(1 - 1.1 * ao, .05, 1)
    ld = (KEY @ to_s).astype(F)
    sh, st = np.ones(len(p), F), np.full(len(p), .02, F)
    for _ in range(26):
        h = scene(p + n * .012 + ld * st[:, None])
        sh = np.minimum(sh, 9 * np.maximum(h, 0) / st)
        st += np.clip(h, .015, .12)

    metal = (mat == IRON) | (mat == TRIM) | (mat == CHAIN)
    rough = metal | (mat == BONE)
    wob = np.stack([fbm(p[:, 0] * 17 + p[:, 2] * 9, p[:, 1] * 17, s) - .47 for s in (31, 47, 63)], 1)
    nm = norm(n @ to_s.T + wob * np.where(rough, np.where(mat == TRIM, .22, .36), 0)[:, None])
    refl = 2 * (nm @ VIEW)[:, None] * nm - VIEW
    fres = (1 - np.clip(nm @ VIEW, 0, 1)) ** 5
    ndl = np.clip(nm @ KEY, 0, 1) * sh
    half = np.clip(nm @ norm(KEY + VIEW), 0, 1)
    e, f0 = env(refl), F0[mat] * np.where(metal[:, None], dz.patina, 1)
    grime = smooth(.25, .75, fbm(p[:, 0] * 8, p[:, 1] * 8 + p[:, 2] * 5, 77)) * .45 + .55
    glow = np.zeros_like(p)
    for pos, colour, reach in dz.lights:
        to = pos - p
        dist = np.linalg.norm(to, axis=1)
        wrap = np.clip((n * to).sum(1) / np.maximum(dist, 1e-3) * .7 + .3, 0, 1)
        glow += colour * (wrap / (1 + reach * dist * dist * 3))[:, None]

    col = (f0 + (1 - f0) * fres[:, None] * .7) * e * (.35 + .65 * sh)[:, None] + f0 * (ndl * .9 + half ** 26 * sh * 1.6)[:, None]
    col = col * (ao ** 1.3 * grime)[:, None] + glow * (.10 + f0 * 1.1) * (.3 + .7 * ao)[:, None]
    col = col * np.where(metal[:, None], dz.metal_shade, 1)
    bone = v3(.036, .046, .078) * (.30 + 1.9 * ndl)[:, None] * (ao ** 1.4 * grime)[:, None] + np.minimum(e, 1.6) * .034 * ao[:, None]
    bone += f0 * (half ** 40 * sh * .8 * ao)[:, None]
    bone += v3(.012, .055, .26) * (np.clip(nm @ RIM, 0, 1) ** 1.5 * .9 * ao)[:, None] + glow * .30 * ao[:, None]
    col = np.where((mat == BONE)[:, None], bone, col)
    sheen = (.04 + .6 * fres)[:, None] * e + (smooth(.985, .995, half) * 1.5)[:, None]
    dark = v3(.004, .010, .035) * (.3 + ndl)[:, None] + sheen * .22 * ao[:, None]
    col = np.where((mat == STONE)[:, None], dark, col)
    ball = sheen * .5 + v3(.01, .05, .25) * ndl[:, None]
    col = np.where((mat == GLOW)[:, None], ball, col)
    window = smooth(.955, .985, half) * .34 + smooth(.60, .95, nm @ norm(KEY * v3(1, 1, .4))) * .05
    jet = v3(.0015, .002, .005) + (.035 + .75 * fres)[:, None] * np.minimum(e, 3) * ao[:, None] + v3(.75, .88, 1.) * window[:, None]
    col = np.where((mat == JET)[:, None], jet, col)
    pearl = v3(.30, .38, .52) * (.25 + 1.0 * ndl)[:, None] + v3(.05, .18, .55) * (np.clip(.6 - nm @ VIEW, 0, 1) + np.clip(nm @ RIM, 0, 1) * .8)[:, None]
    pearl = pearl * ao[:, None] + (smooth(.97, .992, half) * 1.2)[:, None]
    col = np.where((mat == PEARL)[:, None], pearl, col)
    c = mat == CRYSTAL
    if c.any():
        look, green = crystal(dz, p[c], n[c], d, to_s)
        col[c] = look * dz.gem_depth * (.45 + .55 * ao[c])[:, None] + (.06 + .7 * fres[c])[:, None] * e[c] * .8 + (half[c] ** 40 * .35)[:, None]
        # bright cut edges where the facets meet
        soft = grad(scene, p[c], .014)
        edge = smooth(.02, .16, 1 - (soft * n[c]).sum(1))
        col[c] += v3(.25, .75, 1.5) * edge[:, None] * .55
        leaf = col[c][:, [0, 2, 1]] * v3(.5, .42, .46) + v3(.0, .012, .008)
        col[c] = np.where(green[:, None], leaf, col[c])
    col += dz.emit(p, mat) * (.55 + .45 * ao)[:, None]

    img = np.zeros((size * size, 4), F)
    img[idx, :3], img[idx, 3] = col, 1
    if dz.glass(p[:1]) is not None:
        far = np.where(hit, t, 9)
        tg, hg = march(dz.glass, o, d)
        gi = np.nonzero(hg & (tg < far))[0]
        q = o[gi] + d * tg[gi, None]
        gn = grad(dz.glass, q) @ to_s.T
        gf = (1 - np.clip(gn @ VIEW, 0, 1)) ** 2.6
        rf = 2 * (gn @ VIEW)[:, None] * gn - VIEW
        shine = env(rf) * (.05 + .55 * gf)[:, None] + v3(.03, .14, .48) * (gf * .9 + .05)[:, None]
        was = img[gi, 3]
        cover = np.maximum(was, np.clip(.50 + .5 * gf, 0, 1))
        img[gi, :3] = img[gi, :3] * (.92 - .4 * gf)[:, None] + shine + v3(.004, .016, .06) * (1 - was)[:, None]
        img[gi, 3] = cover
    return img.reshape(size, size, 4)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('names', nargs='*', default=list(DESIGNS))
    ap.add_argument('--out', default='variants')
    ap.add_argument('--size', type=int, default=1280, help='render size, a multiple of 640')
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    for name in args.names:
        pm = R.finish(render(DESIGNS[name](), args.size))
        R.save(R.shrink(pm, 640), os.path.join(args.out, name + '-640.png'))
        R.save(R.shrink(pm, 80), os.path.join(args.out, name + '-80.png'), sharpen=.7)
