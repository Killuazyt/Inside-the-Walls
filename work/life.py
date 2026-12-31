"""Market, domestic and inland shipping details. Dimensions are in metres."""

from math import atan2, cos, exp, hypot, pi, sin, sqrt, tau
from random import Random

from kit import Batch


def _sheet(b, rows, mat, tint=1.0, uv_size=None, smooth=True, flip=False, uv_origin=(0, 0)):
    """Index a rectangular grid with U across each row, V along the column."""
    width, height = len(rows[0]), len(rows)
    faces = []
    for j in range(height - 1):
        for i in range(width - 1):
            p = width * j + i
            face = (p, p + 1, p + width + 1, p + width)
            faces.append(face[::-1] if flip else face)
    uvs = None
    if uv_size:
        uvs = [(uv_origin[0] + uv_size[0] * i / (width - 1),
                uv_origin[1] + uv_size[1] * j / (height - 1))
               for j in range(height) for i in range(width)]
        if mat in ('oak', 'wood', 'timber', 'shutter', 'paint', 'char', 'russet') and uv_size[0] > uv_size[1]:
            uvs = [(v, -u) for u, v in uvs]
    b.mesh([v for row in rows for v in row], faces, mat, tint=tint, uvs=uvs, smooth=smooth)


def _circle(r, z, n=16, start=0.0, span=tau):
    return [(r * cos(start + span * i / n), r * sin(start + span * i / n), z)
            for i in range(n + 1)]


def _turn(b, profile, mat, tint=1.0, n=16, smooth=True, caps=False):
    """Turn a list of radius, height pairs about Z. Profile runs counterclockwise."""
    rows = [_circle(r, z, n) for r, z in profile]
    _sheet(b, rows, mat, tint, smooth=smooth)
    if caps:
        b.face(rows[0][:-1][::-1], mat, tint=tint)
        b.face(rows[-1][:-1], mat, tint=tint)


def _strap(b, r, z, height, mat='iron', tint=1.0, n=16, taper=0.0, thickness=0.006):
    top, bot = z + height / 2, z - height / 2
    profile = [(r - thickness, bot), (r, bot),
               (r + taper, top), (r + taper - thickness, top)]
    _turn(b, profile, mat, tint, n=n, smooth=False)


def _spindle(b, a, c, radius, mat='iron', n=8, tint=1.0):
    b.cyl(a, c, radius, mat, n=n, tint=tint, smooth=True)


def _dim(tint, factor):
    if isinstance(tint, tuple):
        return tuple(k * factor for k in tint)
    return tint * factor


class Workshop:
    def __init__(self, seed):
        self.b = Batch()
        self.seed = seed
        self.r = Random(seed)

    def cask(self, loc, h=.88, r=.315, rot=0.0, opened=False, handle=False, wood='wood'):
        """Coopered vessel with oval bilge, stave gaps, set-in head and tapered hoops."""
        b, rng = self.b, self.r
        n = 20 if r > .277 else 16
        profile = [(.876, .00), (.895, .06), (.971, .265), (1.00, .50),
                   (.972, .73), (.906, .915), (.897, 1.00)]
        if handle:
            profile = [(.79, .00), (.808, .08), (.946, .76), (1.0, 1.0)]
        with b.transform(loc, rot):
            _turn(b, [(r * a - .009, h * z) for a, z in profile], 'char', n=n, smooth=False)
            uv_base = rng.random() * 1.783
            for i in range(n):
                start = tau * (i + .009) / n
                span = tau * .982 / n
                shift = rng.uniform(-.003, .004)
                rows = [_circle(a * r, h * z + shift * z, 1, start, span) for a, z in profile]
                rows.append(_circle(r * profile[-1][0] - .021, h + shift, 1, start, span))
                rows.append(_circle(r * profile[-1][0] - .022, h - .053, 1, start, span))
                _sheet(b, rows, wood, rng.uniform(.647, 1.194), (r * span, h + .05),
                       smooth=False, uv_origin=(uv_base + i * r * span, .068 * cos(2.037 * i)))
            for z in ((.114, .85) if handle else (.055, .255, .737, .929)):
                for (a, t0), (c, t1) in zip(profile, profile[1:]):
                    if z <= t1:
                        slope = (c - a) * r / (t1 - t0)
                        radius = r * a + slope * (z - t0)
                        break
                _strap(b, radius + .007 - slope * .024, h * z, h * .048, n=n,
                       taper=slope * .048, thickness=.009, tint=rng.uniform(.65, 1.45))
                a = -pi / 2 + .319 * sin(14.51 * z)
                with b.transform((0, 0, h * z), a):
                    b.box((radius + .008, 0, 0), (.0067, .065, .044 * h),
                          'iron', bevel=.002, tint=.83)
                    for y in (-.021, .021):
                        _spindle(b, (radius + .004, y, 0), (radius + .016, y, 0),
                                 .006, 'rust', n=6, tint=.847)
            rim = r * profile[-1][0] - .019
            if opened:
                b.cyl((0, 0, .01), (0, 0, .034), rim * .85, 'char', n=n)
                if handle:
                    pts = [(r * 1.025 * cos(pi * i / 14), .72 * r * sin(pi * i / 14),
                            h * .906 + r * .74 * sin(pi * i / 14)) for i in range(15)]
                    b.rope(pts, .006, 'iron')
                    _spindle(b, pts[6], pts[8], .016, 'oak')
                    for sign in (-1, 1):
                        _spindle(b, (sign * r * .94, 0, h * .906),
                                 (sign * r * 1.052, 0, h * .906), .017)
            else:
                b.cyl((0, 0, h - .068), (0, 0, h - .046), rim, 'timber', n=n)
                count = rng.choice((5, 6, 7))
                for i in range(count):
                    y1 = rim * (i * 2 / count - 1) + .0014
                    y2 = rim * ((i + 1) * 2 / count - 1) - .0014
                    x1 = sqrt(max(0, rim * rim - y1 * y1))
                    x2 = sqrt(max(0, rim * rim - y2 * y2))
                    z = h - rng.uniform(.038, .041)
                    corners = [(-x1, y1), (x1, y1), (x2, y2), (-x2, y2)]
                    b.face([(x, y, z) for x, y in corners], 'oak', tint=rng.uniform(.53, .898),
                           uv=[(y + uv_base, -x + .301 * i) for x, y in corners])
                b.cyl((r * .36, r * -.17, h - .043), (r * .36, r * -.17, h - .027),
                      .028, 'wood', n=10, r2=.025)
                if r >= .26 and rng.random() < .72:
                    # The cooper's burnt mark is inlaid a millimetre above the head.
                    with b.transform((-.093, .074, h - .037), rng.uniform(-.32, .18)):
                        for side in (-1, 1):
                            b.beam((-.053, 0, 0), (0, side * .061, 0), .007, .0015, 'char', tint=.62)
                            b.beam((.053, 0, 0), (0, side * .061, 0), .007, .0015, 'char', tint=.76)
                        b.beam((0, -.079, .0008), (0, .079, .0008), .007, .0015, 'char')

    def box_crate(self, loc, w=.68, d=.46, h=.435, rot=0.0, wood='oak', sealed=False):
        """Open slatted crate with integral corner posts and recessed end handles."""
        b, rng = self.b, self.r
        n = max(2, round(h / .109))
        board = h / n
        with b.transform(loc, rot):
            for j in range(3):
                b.box((0, (j - 1) * d / 3, .014), (w - .03, d / 3 - .01, .027),
                      wood, tint=rng.uniform(.55, .92))
            for sign in (-1, 1):
                for side in (-1, 1):
                    b.box((sign * (w / 2 - .041), side * (d / 2 - .041), h / 2),
                          (.045, .045, h), 'wood', bevel=.003)
                for j in range(n):
                    z = (j + .5) * board
                    bh = board * rng.uniform(.766, .863)
                    b.box((0, sign * (d / 2 - .009), z), (w + rng.uniform(-.005, .006), .018, bh),
                          wood, rot=(0, rng.uniform(-.005, .005), 0), bevel=.0025,
                          tint=rng.uniform(.69, 1.21))
                    x = sign * (w / 2 - .01)
                    if j == n - 1 and not sealed:
                        for end in (-1, 1):
                            b.box((x, end * d * .315, z), (.02, d * .294, bh), wood)
                        b.box((x, 0, z + bh * .342), (.021, d * .34, bh * .316),
                              wood, bevel=.003)
                    else:
                        b.box((x, 0, z), (.02, d - .038, bh), wood, tint=rng.uniform(.69, 1.21))
                    for end in (-1, 1):
                        p = end * (w / 2 - .04)
                        b.cyl((p, sign * (d / 2 - .004), z), (p, sign * (d / 2 + .003), z),
                              .0057, 'iron', n=5, caps=False)
                if sealed:
                    b.beam((-.456 * w, sign * (d / 2 + .011), board * .42),
                           (.456 * w, sign * (d / 2 + .011), h - board * .42),
                           .025, .065, 'wood', bevel=.0025)
            if sealed:
                for j in range(4):
                    b.box((0, (j - 1.5) * d / 4, h + .009), (w, d / 4 - .005, .018),
                          wood, tint=rng.uniform(.69, 1.22))

    def pottery(self, loc, h=.34, r=.126, rot=0.0, kind='jug', mat='pottery', tint=1.0,
                stripe=None, fine=False):
        """Turned vessels with inset feet, a rolled lip, return wall and strap handles."""
        b = self.b
        if kind in ('bowl', 'plate'):
            shape = [(.41, 0), (.43, .12), (.4, .17), (.65, .26), (.86, .52),
                     (.96, .84), (1, .9), (1, .98), (.94, 1), (.91, .87), (.81, .59),
                     (.6, .34), (.35, .29), (.1, .28)]
            shoulder, opening, neckz, handles = .9, .91, .86, 0
        elif kind == 'cup':
            shape = [(.74, 0), (.78, .076), (.73, .105), (.9, .26), (.967, .7),
                     (.948, .88), (1, .92), (1, .988), (.895, 1), (.847, .91),
                     (.82, .43), (.68, .128), (.22, .109)]
            shoulder, opening, neckz, handles = .912, 1, .88, 1
        elif kind == 'jar':
            shape = [(.56, 0), (.59, .054), (.565, .081), (.76, .19), (.96, .416),
                     (1, .59), (.972, .715), (.812, .838), (.663, .893), (.65, .933),
                     (.749, .95), (.739, .99), (.626, 1), (.582, .972), (.574, .891),
                     (.723, .801), (.844, .70), (.795, .43), (.47, .153)]
            shoulder, opening, neckz, handles = .977, .70, .92, 2
        else:
            shape = [(.54, .0), (.57, .05), (.54, .08), (.74, .15), (.961, .32),
                     (1, .47), (.93, .606), (.73, .721), (.437, .794), (.382, .834),
                     (.40, .936), (.477, .96), (.463, .994), (.382, 1), (.34, .953),
                     (.325, .797), (.64, .659), (.67, .38)]
            shoulder, opening, neckz, handles = .991, .399, .917, 1
        with b.transform(loc, rot):
            n = 32 if fine else (24 if r > .105 else 18)
            _turn(b, [(r * x, h * z) for x, z in shape], mat, tint, n=n, caps=True)
            if fine:
                # Coloured slip was brushed on while the turned body was still on its wheel.
                band = 'pottery' if mat == 'ceramic' else 'ceramic'
                for j in (3, 5, 7):
                    x1, z1 = shape[j]
                    x2, z2 = shape[j + 1]
                    rows = []
                    for q in (.287, .477):
                        strip = []
                        for i in range(n + 1):
                            a = tau * i / n
                            w = q + .071 * sin(5 * a + j)
                            radius = r * (x1 + w * (x2 - x1)) + .0008
                            strip.append((radius * cos(a), radius * sin(a), h * (z1 + w * (z2 - z1))))
                        rows.append(strip)
                    _sheet(b, rows, band, .757)
                if kind == 'jug':
                    for i in range(17):
                        a = tau * i / 17
                        b.ball((.998 * r * cos(a), .998 * r * sin(a), .47 * h),
                               (.0039, .0039, .0067), band, n=6, rings=4, tint=.799)
            if stripe:
                j = 4 if kind in ('bowl', 'plate') else 5
                x1, z1 = shape[j]
                x2, z2 = shape[j + 1]
                _strap(b, x1 * r + .001, h * (z1 + z2) / 2, h * (z2 - z1),
                       stripe, .9, n=n, taper=(x2 - x1) * r, thickness=.002)
            for side in range(handles):
                sign = 1 if side == 0 else -1
                base = .32 if kind == 'cup' else .5
                bulge = 1.7 if kind == 'cup' else 1.29
                pts = [(sign * r * x, 0, h * z) for x, z in [
                    (opening * .94, neckz), (opening + .174, neckz + .01),
                    (bulge - .14, neckz + .045), (bulge, neckz - .046),
                    (bulge - .009, neckz - .152), (bulge - .07, neckz - .24),
                    (shoulder + .137, base + .048), (shoulder * .96, base)]]
                if fine:
                    for _ in range(2):
                        rounded = [pts[0]]
                        for u, v in zip(pts, pts[1:]):
                            for fraction in (.25, .75):
                                rounded.append(tuple(a + fraction * (c - a) for a, c in zip(u, v)))
                        pts = rounded + [pts[-1]]
                b.rope(pts, r * .115, mat, n=9 if fine else 7, tint=tint)

    def sack(self, loc, h=.57, r=.241, rot=0.0, opened=False, tint=1.0, stripe=None):
        """Slumped grain bag with radial creases constrained at the mouth."""
        b, rng = self.b, self.r
        n = 32
        neck = rng.uniform(-.353, .354)
        phase = rng.uniform(0, tau)
        tint *= rng.uniform(.678, .973)
        with b.transform(loc, rot):
            profile = [(0, .746), (.038, .912), (.085, .943), (.151, .998), (.199, .968),
                       (.246, .986), (.307, .942), (.349, .957), (.414, .976),
                       (.457, .938), (.502, .917), (.559, .898), (.611, .831), (.67, .783)]
            if opened:
                profile += [(.759, .716), (.821, .722), (.867, .787), (.88, .819), (.97, .836), (1, .79),
                            (.97, .704), (.896, .691), (.765, .684)]
            else:
                profile += [(.744, .584), (.788, .403), (.835, .251), (.866, .202), (.889, .204),
                            (.93, .314), (.978, .343), (1, .273), (.968, .216), (.911, .209)]
            rows = []
            for j, (z, scale) in enumerate(profile):
                row = []
                for i in range(n + 1):
                    a = i * tau / n
                    creases = .036 * sin(8 * a + 3 * z + phase) + .069 * sin(5 * a + 3 * z) * z
                    lower = max(0, .62 - z) * (.098 * sin(4 * a + .17) + .069 * sin(42 * z + 3 * a))
                    folds = .032 * sin(a * 3 - z * 6) + .017 * sin(36 * z + 5 * a + phase)
                    radius = scale + creases + lower + folds
                    rise = .022 * sin(a * 3 + 5 * z + phase) + .018 * sin(a * 2 - 3 * z)
                    rise += .012 * sin(5 * a + 7 * z) + .018 * max(0, z - .4) * sin(a * 4 + phase)
                    row.append((r * (radius * cos(a) + neck * z ** 3),
                                r * (.872 * radius * sin(a) + .103 * z ** 2 * sin(phase)),
                                h * min(1.048, z + rise * min(z * 3, 1))))
                rows.append(row)
            _sheet(b, rows, 'sack', tint, (r * tau, h * 1.19), uv_origin=(phase, .373 * phase))
            b.face(rows[0][:-1][::-1], 'sack', tint=tint)
            b.face(rows[-1][:-1], 'straw' if opened else 'char', tint=.58)
            for side in (0, n // 2):
                b.rope([row[side] for row in rows[:17]], .0038, 'rope', n=4, tint=.614 * tint)
            if stripe:
                for u0, u1 in ((.108, .182), (.317, .84)):
                    band = []
                    for row in rows[:17]:
                        x, y, z = row[23]
                        dx, dy, dz = (row[24][i] - row[23][i] for i in range(3))
                        band.append([(x + u * dx, y + u * dy - .0016, z + u * dz + .0008)
                                     for u in (u0, u1)])
                    _sheet(b, band, stripe, tint=tint * 1.15)
            if opened:
                b.rope(rows[-4], .0076, 'sack', n=5, tint=tint * .757)
                mound = [rows[-1]]
                for t in (.86, .618, .412, .181, .033):
                    x0 = r * neck * .592
                    y0 = r * .086 * sin(phase)
                    mound.append([(x0 + t * (x - x0), y0 + t * (y - y0),
                                   h * (.912 - .112 * t * t) + .004 * sin(i * pi / 4))
                                  for i, (x, y, _) in enumerate(rows[-1])])
                _sheet(b, mound, 'straw', .865)
                b.face(mound[-1][:-1], 'straw', tint=.817)
                for i in range(41):
                    a, u = i * 2.4, sqrt(i / 42)
                    x = (neck * .592 + .514 * u * cos(a)) * r
                    y = (.086 * sin(phase) + .428 * u * sin(a)) * r
                    z = h * (.912 - .062 * u * u)
                    b.ball((x, y, z), (.008, .004, .004), 'straw', n=4, rings=3, rot=a)
            else:
                for j in range(2):
                    b.rope([(x * 1.04, y * 1.04, z - .007 + .013 * j) for x, y, z in rows[17][::2]],
                           .0073, 'rope', n=5, tint=.676)
                x, y, z = rows[17][24]
                b.ball((x, y - .009, z), (.021, .019, .017), 'rope', n=7, rings=4, tint=.771)
                for k in (-1, 1):
                    ends = [rows[i][24 + k] for i in (16, 15, 14, 13, 12)]
                    b.rope([(x, y, z)] + [(p, q - .013, v + .009) for p, q, v in ends[:4 + k]],
                           .0053, 'rope', n=5, tint=.777)

    def willow(self, loc, r=.245, h=.177, rot=0.0, handles=True, tint=1.0, large=False, compact=False):
        """Pale split willow over darker upright stakes, with a two-strand rolled rim."""
        b, rng = self.b, self.r
        n, bands = (22, 14) if large else (16, 11)
        if compact:
            n, bands = 10, 6
        with b.transform(loc, rot):
            def point(a, t, delta=0.0):
                radius = r * (.708 + .297 * t + .03 * sin(pi * t) + .017 * sin(5 * a)) + delta
                return radius * cos(a), radius * sin(a), h * t * (1 + .035 * sin(3 * a))
            b.cyl((0, 0, .001), (0, 0, .016), r * .723, 'sack', n=n, tint=.65 * tint)
            rows = [[point(i * tau / n, t, -.003) for i in range(n + 1)] for t in (0, .5, 1)]
            _sheet(b, rows, 'sack', tint * .54)
            for i in range(n):
                a = i * tau / n
                b.rope([point(a, t) for t in (.009, .51, 1)], .0065, 'oak', n=4, tint=tint)
            for j in range(bands):
                band = []
                for f in (.077, .91):
                    row = []
                    for i in range(2 * n + 1):
                        a = i * pi / n
                        t = (j + f) / bands
                        offset = (.008, .004, -.003, .004)[(i + 2 * j) % 4]
                        row.append(point(a, t + .008 * sin(a * 4 + j * .71), offset))
                    band.append(row)
                _sheet(b, band, 'straw', tint * rng.uniform(.56, .88), (tau * r, h / bands))
            for k in ((0,) if compact else (0, pi)):
                pts = []
                for i in range(4 * n + 1):
                    a = tau * i / (4 * n)
                    x, y, z = point(a, 1, .0045 * cos(k + (n - 3) * a))
                    pts.append((x, y, z + .005 * sin(k + (n - 3) * a)))
                b.rope(pts, .0075, 'rope', n=5, tint=tint)
            if handles:
                for s in (-1, 1):
                    pts = [(s * r * (.91 + .124 * sin(i * pi / 10)), r * .322 * cos(i * pi / 10),
                            h * .905 + r * .33 * sin(i * pi / 10)) for i in range(11)]
                    b.rope(pts, .0135, 'rope', n=6, tint=tint * .86)

    def leaf(self, loc, length=.089, width=.032, rot=0.0, tint=1.0, droop=.019, mat='leaf'):
        b = self.b
        with b.transform(loc, rot):
            rows = []
            for t in (0, .28, .57, .85, 1):
                half = width * (.046 + .444 * sin(pi * t))
                x = t * length
                z = .12 * length * sin(t * pi) - droop * t * t
                rows.append([(x, half, z + half * .41), (x, 0, z), (x, -half, z + half * .51)])
            _sheet(b, rows, mat, tint, (width, length))

    def apple(self, loc, r=.042, kind='apple', bare=False):
        """Fruit and roots with stem dimples and individual, slightly lobed outlines."""
        b, rng = self.b, self.r
        if kind == 'pear':
            tint = (rng.uniform(.40, .70), .495, .073)
            profile = [(.29, -.82), (.85, -.632), (1, -.07), (.712, .596),
                       (.437, 1.18), (.277, 1.42), (.08, 1.33)]
        elif kind == 'onion':
            tint = (rng.uniform(.58, .82), .329, .078)
            profile = [(.27, -.83), (.91, -.52), (1, .17), (.731, .615),
                       (.228, .978), (.079, 1.286)]
        elif kind == 'plum':
            tint = (.101, .053, rng.uniform(.122, .185))
            profile = [(.26, -.98), (.864, -.644), (1, .09), (.804, .76), (.37, 1), (.086, .922)]
        elif kind == 'turnip':
            tint = (.73, .586, .36)
            profile = [(.062, -1.42), (.143, -.714), (.895, -.515), (1, .05),
                       (.795, .56), (.42, .69), (.12, .586)]
        elif kind == 'green':
            tint = (rng.uniform(.28, .47), .492, .069)
            profile = [(.19, -.64), (.63, -.73), (.962, -.17), (1, .445), (.633, .816),
                       (.32, .739), (.07, .516)]
        else:
            tint = (rng.uniform(.418, .713), rng.uniform(.028, .075), .021)
            profile = [(.18, -.67), (.646, -.746), (.949, -.179), (1, .445), (.61, .823),
                       (.36, .764), (.06, .535)]
        if bare:
            b.ball(loc, (r, r * .951, r * .882), 'fruit', n=8, rings=4, tint=tint)
            return
        rot = (rng.uniform(-.92, .95), rng.uniform(-.77, .789), rng.uniform(-pi, pi))
        n = 12
        phase = rng.random() * tau
        with b.transform(loc, rot):
            rows = []
            for scale, z in profile:
                row = []
                for i in range(n + 1):
                    a = tau * i / n
                    lobes = .031 * sin(phase + 4 * a + .4 * z)
                    row.append((r * (scale * cos(a) * (1 + lobes) + .067 * z),
                                r * scale * sin(a) * (1.062 + lobes),
                                r * (z + lobes * .876)))
                rows.append(row)
            _sheet(b, rows, 'fruit', tint)
            b.face(rows[0][:-1][::-1], 'fruit', tint=_dim(tint, .69))
            b.face(rows[-1][:-1], 'wood', tint=.57)
            z = profile[-1][-1] * r
            if rng.random() < .73 and kind != 'onion':
                b.cyl((.04 * r, 0, z - .004), (.23 * r, 0, z + .49 * r),
                      r * .049, 'wood', n=5, r2=r * .032)
                if rng.random() < .197:
                    self.leaf((.144 * r, 0, z + .39 * r), 1.14 * r, .506 * r,
                              rng.uniform(-2, 2), rng.uniform(.71, 1.3), .144 * r)

    def fruit_basket(self, loc, kind='apple', r=.235, h=.168, rot=0.0, handles=True):
        b, rng = self.b, self.r
        with b.transform(loc, rot):
            self.willow((0, 0, 0), r, h, handles=handles, tint=rng.uniform(.71, 1.18))
            size = r * (.163 if kind == 'plum' else .19 if kind == 'onion' else .202)
            pitch = size * 2.03
            pit_rng=Random(int(self.seed)*701+int(h*3000)+531)
            offsets=[(.0,.0),(.11,-.063),(-.22,.08)]
            tilt=pit_rng.uniform(.184,.423)
            b.cyl((0, 0, .023), (0, 0, h - .069), .671 * r, 'sack', n=16, r2=.831 * r, tint=.433)
            for layer, cutoff in enumerate((.8, .67, .384)):
                for j in range(-3, 4):
                    for i in range(-3, 4):
                        x = pitch * (i + .5 * (j % 2) + .5 * (layer % 2))
                        y = pitch * (.866 * j + .28868 * (layer % 2))
                        if hypot(x, y) > r * cutoff:
                            continue
                        z = h + size * (-.542 + layer * 1.52 + rng.uniform(-.108, .071))
                        x += rng.uniform(-.004, .004)
                        y += rng.uniform(-.003, .003)
                        radius = size*rng.uniform(.913, 1.018)
                        if kind=='plum':
                            angle=tilt*(1+.37*layer)
                            dx,dy=offsets[layer]
                            z+=size*(pit_rng.uniform(-.134,.172)+x*.59-y*.72)
                            radius*=pit_rng.uniform(.868,1.022)
                            x,y=x*cos(angle)-y*sin(angle)+dx*size,y*cos(angle)+x*sin(angle)+dy*size
                            # Variation in wax bloom and maturity without perturbing the stall seed.
                            count=len(b.faces)
                            self.apple((x,y,z),radius,kind,bare=layer==0)
                            change=(pit_rng.uniform(.501,1.718),pit_rng.uniform(.54,1.097),pit_rng.uniform(.731,1.373))
                            for k in range(count,len(b.faces)):
                                if b.slots[k]==b.mats['fruit']:b.tints[k]=tuple(a*r for a,r in zip(b.tints[k],change))
                        else:self.apple((x,y,z),radius,kind,bare=layer==0)

    def cabbage(self, loc, r=.095):
        b, rng = self.b, self.r
        b.ball(loc, (r * .81, r * .83, r * .847), 'leaf', n=8, rings=5,
               tint=(1.79, 1.68, 1.275))
        with b.transform(loc, rng.uniform(-pi, pi)):
            for i in range(7):
                angle = i * 2.39996
                rows = []
                for j in range(7):
                    t = j / 6
                    v = -1.3 + t * (2.48 - .122 * i)
                    row = []
                    for k in range(9):
                        a = angle + (k / 8 - .5) * (2.07 + .76 * sin(t * pi))
                        rad = r * (.918 + .022 * i + .046 * sin(k * 2.5 + j + i))
                        row.append((rad * cos(a) * cos(v), rad * sin(a) * cos(v),
                                    rad * sin(v) + t * t * r * rng.uniform(-.128, .122)))
                    rows.append(row)
                _sheet(b, rows, 'leaf', (1.96 - .149 * i, 1.918 - .102 * i, 1.443 - .056 * i))
                b.rope([row[4] for row in rows[:-1]], .0023, 'leaf', n=4,
                       tint=(2.05, 1.998, 1.446))

    def bunch(self, loc, length=.37, radius=.078, rot=0.0, garlic=False, herb='leaf'):
        b, rng = self.b, self.r
        with b.transform(loc, rot):
            for i in range(9 if garlic else 12):
                a = 2.4 * i
                x = radius * sqrt((i + .5) / 12) * cos(a)
                y = radius * sqrt((i + .5) / 12) * sin(a)
                z = -length * rng.uniform(.742, 1.012)
                b.cyl((.003 * cos(a), .003 * sin(a), -.002), (x, y, z), .0031,
                      'straw', n=4, r2=.002, caps=False, tint=.711)
                if garlic:
                    self.apple((x, y, z), .033 * rng.uniform(.89, 1.14), 'turnip', bare=True)
                    for k in (-1, 0, 1):
                        b.cyl((x, y, z - .013), (x + .009 * k, y, z - rng.uniform(.033, .052)),
                              .0017, 'straw', n=3, r2=.0006, caps=False)
                else:
                    for k in range(3):
                        t = .69 + k * .127
                        self.leaf((x * t, y * t, z * t), length * .322, length * .112,
                                  (0, .741, a - .65 + .591 * k),
                                  rng.uniform(.635, 1.481), .042, herb)
            b.rope(_circle(radius * .157, -.046, 8), .007, 'rope', n=4)
            b.rope(_circle(radius * .133, -.035, 8), .005, 'rope', n=4)

    def crumb_face(self, outline, h, holes=True):
        """Cut surface with a torn crust edge, recessed air cells and toasted inclusions."""
        b, rng = self.b, self.r
        count = len(outline)
        center = (0., 0., .371 * h)
        vertices, faces, tones = [], [], []

        def add(face, tint):
            faces.append(tuple(face))
            tones.append((tint, tint * .963, tint * .923))

        # The narrow rind travels around the entire profile, including the flattened foot.
        rind = [(0, y * .941, .934 * z + .029 * h) for _, y, z in outline]
        _sheet(b, [outline + [outline[0]], rind + [rind[0]]], 'bread',
               (1.466, 1.817, 1.839), smooth=False)
        radii = (.071, .246, .403, .591, .796, 1.)
        for k, radius in enumerate(radii):
            for p in rind:
                f = radius if k == len(radii) - 1 else radius + rng.uniform(-.024, .024)
                x = 0 if k == len(radii) - 1 else rng.uniform(-.0011, .0003)
                vertices.append((x, f * p[1], center[2] + f * (p[2] - center[2])))
        add(range(count), .891)
        for k in range(len(radii) - 1):
            for j in range(count):
                a = k * count + j
                c = k * count + (j + 1) % count
                cell = (a + count, c + count, c, a)
                if not holes or rng.random() < .538:
                    add(cell, rng.uniform(.79, 1.022))
                    continue
                mid = [sum(vertices[v][i] for v in cell) / 4 for i in range(3)]
                radius = rng.uniform(.113, .523)
                depth = rng.uniform(.0016, .0062)
                start = len(vertices)
                for d, v in enumerate(cell):
                    p, q = vertices[v], vertices[cell[(d + 1) % 4]]
                    for point, mul in ((p, .792), ([(p[i] + q[i]) / 2 for i in range(3)], 1.)):
                        r = radius * mul * rng.uniform(.76, 1.17)
                        vertices.append(tuple(m + (coordinate - m) * r for coordinate, m in zip(point, mid)))
                for d, v in enumerate(cell):
                    a = start + 2 * d
                    c = start + (2 * d + 2) % 8
                    add((v, cell[(d + 1) % 4], c, a + 1, a), rng.uniform(.818, 1.083))
                center_vertex = len(vertices)
                vertices.append((mid[0] + depth, mid[1], mid[2]))
                for d in range(8):
                    add((start + d, start + (d + 1) % 8, center_vertex), rng.uniform(.196, .531))
        b.mesh(vertices, faces, 'crumb')
        b.tints[-len(tones):] = tones

    def bread(self, loc, length=.265, width=.151, h=.105, rot=0.0, slices=3, tint=1.0,
              half=False, slice_depth=0.0, seeds=0):
        """Irregular rye loaf with a flattened, tapered sole and forked oven spring."""
        b, rng = self.b, self.r
        phase = rng.uniform(0, tau)
        skew = rng.uniform(.195, .377)
        exponent = min(3.73, 1.1 + length / width)
        n = 22 if half or slice_depth else 16
        cuts = []
        if slices:
            for j in range(slices):
                cut = ((j + .5) / slices - .5) * 1.584 + rng.uniform(-.046, .046)
                if not half or cut > .091:
                    cuts.append(cut)
        samples = [(0, 0)] if half else [(-.999, 0), (-.955, 0), (-.853, 0), (-.742, 0)]
        for j, u in enumerate(cuts):
            width_cut = min(.186, rng.uniform(.019, .032) / length)
            samples.extend([(u - width_cut, .024), (u - .591 * width_cut, .076),
                            (u, -.113), (u + .526 * width_cut, .041), (u + width_cut, .011)])
            if j < len(cuts) - 1:
                samples.append(((u + cuts[j + 1]) / 2, 0))
        if slices < 3:
            samples.extend((u, 0) for u in (-.571, -.282, .121, .47, .693)
                           if (not half or u > 0) and all(abs(c - u) > .183 for c in cuts))
        samples.extend([(.749, 0), (.87, 0), (.948, 0), (.999, 0)])
        samples.sort()
        if slice_depth:
            samples = [(0., 0.), (.031, 0.)]
        vertices, faces, tints = [], [], []
        with b.transform(loc, rot):
            for u, incision in samples:
                taper = sqrt(1 - abs(u) ** exponent)
                for j in range(n):
                    a = tau * j / n - pi
                    shine = sin(5.2 * u + 2.1 * a + phase)
                    bump = .023 * sin(6 * a + phase + 9 * u) + .012 * sin(11 * a - phase + 18 * u)
                    y = sin(a) * taper * (1 + .061 * shine + bump)
                    crown = max(0, (cos(a) - .286) / .714)
                    z = .318 + (.658 if cos(a) > 0 else .467) * cos(a) * taper
                    z += (bump + .031 * shine + incision * crown ** .752) * taper
                    z = max(0., z)
                    slant = skew * y * (1 - u * u) + .019 * sin(10 * a + u * 4) * taper
                    if half:
                        slant *= min(1, u * 3)
                    x = (u + slant) * length / 2
                    if slice_depth:
                        x = slice_depth if u else 0.
                    vertices.append((x, y * width / 2, z * h))
            for i in range(len(samples) - 1):
                u, v = samples[i], samples[i + 1]
                scored = min(u[1], v[1]) < 0
                for j in range(n):
                    a = tau * (j + .5) / n - pi
                    start = i * n
                    k = (j + 1) % n
                    faces.append((start + j, start + n + j, start + n + k, start + k))
                    toasted = .87 + .209 * sin(3 * a + u[0] * 6.19 + phase)
                    toasted += .116 * cos(4.2 * a + u[0] * 2.17)
                    strength = max(0, (cos(a) - .273) / .727) if scored else 0
                    if u[1] < 0:
                        strength *= .709
                    tints.append(_dim((toasted + 1.06 * strength, toasted + 1.653 * strength,
                                       toasted + 1.931 * strength), tint))
            b.mesh(vertices, faces, 'bread', smooth=True)
            b.tints[-len(tints):] = tints
            if half or slice_depth:
                self.crumb_face(vertices[:n], h)
            else:
                b.face(vertices[:n], 'bread', tint=tint * .699)
            b.face(vertices[-n:][::-1], 'bread', tint=tint * .681)
            for _ in range(seeds):
                i = rng.randrange(2, len(samples) - 2)
                j = n // 2 + rng.randrange(-2, 3)
                x, y, z = vertices[i * n + j]
                b.ball((x + rng.uniform(-.004, .004), y, z + .0012), (.0049, .0022, .0018),
                       'crumb', n=5, rings=3, rot=(0, .299 * sin(i), rng.uniform(-pi, pi)),
                       tint=rng.uniform(.457, .933))

    def pretzel(self, loc, scale=1, rot=0.0):
        """Hand-rolled pretzel with tapering crossed ends and a slashed, swollen belly."""
        b, rng = self.b, self.r
        control = [(-.049, -.049, .039), (-.02, -.021, .036), (.002, -.006, .034),
                   (.028, .037, .019), (.052, .053, .015), (.083, .031, .014),
                   (.079, -.019, .016), (.051, -.048, .019), (0, -.061, .021),
                   (-.051, -.048, .019), (-.079, -.019, .016), (-.083, .031, .014),
                   (-.052, .053, .015), (-.028, .037, .014), (.002, -.009, .012),
                   (.018, -.027, .019), (.048, -.041, .039)]
        points = [(x + rng.uniform(-.004, .004), y + rng.uniform(-.004, .004), z)
                  for x, y, z in control]
        curve = []
        for i in range(len(points) - 1):
            p0, p1, p2, p3 = (points[max(0, min(len(points) - 1, j))] for j in (i - 1, i, i + 1, i + 2))
            for t in (0., 1/3, 2/3):
                curve.append(tuple(.5 * (2 * y + (-x + z) * t +
                                          (2 * x - 5 * y + 4 * z - w) * t*t +
                                          (-x + 3 * y - 3 * z + w) * t*t*t)
                                   for x, y, z, w in zip(p0, p1, p2, p3)))
        curve.append(points[-1])
        n = 9
        vertices, faces, tones = [], [], []
        tint = rng.uniform(.293, .689)
        with b.transform(loc, rot, (scale, scale * rng.uniform(.873, 1.181), scale)):
            for i, (x, y, z) in enumerate(curve):
                a, c = curve[max(i - 1, 0)], curve[min(i + 1, len(curve) - 1)]
                dx, dy = c[0] - a[0], c[1] - a[1]
                length = hypot(dx, dy)
                t = i / (len(curve) - 1)
                radius = .0108 + .0121 * exp(-61 * (t - .5) ** 2)
                radius += .00136 * sin(t * 21)
                for j in range(n):
                    angle = tau * j / n
                    r = radius * (1 + .037 * cos(i * .61 + 3 * angle))
                    if 20 <= i <= 28 and j == 2:
                        r *= .795
                    vertices.append((x - r * cos(angle) * dy / length, y + r * cos(angle) * dx / length,
                                     z + r * sin(angle)))
            for i in range(len(curve) - 1):
                for j in range(n):
                    v, w = i * n + j, i * n + (j + 1) % n
                    faces.append((v, w, w + n, v + n))
                    k = 1. + .189 * sin(.329 * i + .18 * j)
                    if j == 2 and 20 <= i < 28:
                        tones.append((1.311, 1.786, 1.954))
                    else:
                        tones.append((tint * k, tint * .842 * k, tint * .709 * k))
            b.mesh(vertices, faces, 'bread', smooth=True)
            b.tints[-len(tones):] = tones
            b.face(vertices[:n][::-1], 'bread', tint=tint)
            b.face(vertices[-n:], 'bread', tint=tint)
            for i in range(rng.randrange(13, 21)):
                p = vertices[n * rng.randrange(7, 42) + rng.choice((1, 2, 3))]
                size = rng.uniform(.0018, .0046)
                b.box(p, (size * 1.131, size, size * .866), 'white',
                      rot=(rng.uniform(-.49, .601), rng.uniform(-.32, .267), rng.uniform(-pi, pi)))

    def fish(self, loc, length=.391, rot=0.0, tint=1.0):
        """River fish lying on one side. Positive X is head, negative Y is belly."""
        b = self.b
        with b.transform(loc, rot, (length, length, length)):
            profile = [(-.329, .024, .025), (-.252, .053, .037), (-.124, .093, .061),
                       (.075, .127, .081), (.25, .121, .073), (.35, .098, .055),
                       (.443, .058, .028), (.499, .012, .009)]
            rows = []
            for i in range(11):
                a = tau * i / 10
                rows.append([(x, rw * cos(a), .073 + rh * sin(a)) for x, rw, rh in profile])
            _sheet(b, rows[:3], 'ceramic', _dim((.755, .765, .714), tint), (.84, .21), flip=True)
            _sheet(b, rows[2:5], 'steel', _dim((.764, 1.036, .947), tint), (.84, .24), flip=True)
            _sheet(b, rows[4:7], 'steel', _dim((.251, .421, .445), tint), (.84, .24), flip=True)
            _sheet(b, rows[6:], 'steel', .599 * tint, (.84, .3), flip=True)
            for s in (-1, 1):
                b.face([(-.28, 0, .072), (-.372, .054 * s, .069), (-.5, .122 * s, .027),
                        (-.443, 0, .045)], 'copper', tint=.736)
            b.face([(-.157, -.078, .073), (-.229, -.174, .023), (-.031, -.117, .069)],
                   'steel', tint=.333)
            b.face([(.159, .035, .147), (-.011, .108, .141), (.162, .085, .122)],
                   'copper', tint=.551)
            b.rope([(.31, -.1, .091), (.277, -.051, .145), (.279, .06, .139),
                    (.324, .103, .077)], .0051, 'pottery', n=4, tint=.619)
            b.ball((.381, -.018, .122), (.027, .026, .013), 'brass', n=7, rings=4, tint=.77)
            b.ball((.385, -.018, .132), (.014, .014, .0095), 'glass', n=6, rings=4, tint=.39)
            b.rope([(.445, .018, .101), (.488, .012, .091), (.498, -.009, .083)],
                   .0038, 'iron', n=4)


    def trestle(self, loc, w=2.68, d=.856, h=.828, rot=0.0, finish='wood'):
        b, rng = self.b, self.r
        with b.transform(loc, rot):
            count = max(3, round(d / .172))
            for i in range(count):
                y = (i - (count - 1) * .5) * d / count
                b.box((0, y, h - .026 + rng.uniform(-.0009, 0)),
                      (w + rng.uniform(-.013, .008), d / count - .004, .052),
                      finish, bevel=.004, tint=rng.uniform(.74, 1.19))
            for side in (-1, 1):
                x = side * w * .364
                b.box((x, 0, h - .092), (.097, d - .058, .084), 'timber', bevel=.006)
                b.box((x, 0, h * .279), (.102, d - .153, .095), 'wood', bevel=.004)
                for sign in (-1, 1):
                    b.beam((x, sign * d * .409, .014), (x, sign * d * .283, h - .124),
                           .094, .085, 'wood', bevel=.004, tint=rng.uniform(.69, 1.13))
                    _spindle(b, (x, sign * d * .282, h - .072), (x, sign * d * .282, h + .0016),
                             .009, n=6)
                b.beam((x, 0, h * .485), (x - side * .29 * h, 0, h - .074),
                       .056, .069, 'wood', bevel=.003)
                b.box((x + side * .091, 0, h * .292), (.025, .04, .151),
                      'oak', rot=(0, side * .067, 0), bevel=.003)
            b.box((0, 0, h * .278), (w * .736 + .236, .073, .082), 'wood', bevel=.004)
            b.box((0, 0, h - .099), (w * .722, .085, .076), 'wood', bevel=.003, tint=.783)

    def table_linen(self, loc, w=.859, d=.872, fall=.399, mat='canvas', stripe='red'):
        """A cloth curling around the table's front edge, gathered along the hem."""
        b = self.b
        with b.transform(loc):
            def linen(u, t):
                x = w * (u - .5)
                wrinkles = sin(u * 37 + .97 * t) + .518 * sin(u * 58 + 3.5) + .352 * cos(67 * u + t)
                if t >= 0:
                    return x, -d * .5 + t * d, .0058 + .0021 * wrinkles
                a = -t
                x += .013 * sin(16 * u + a * 3) * a
                y = -.5 * d - .019 - a * (.044 + .029 * wrinkles)
                z = a * (-fall + .041 * sin(8 * u) + .016 * cos(17 * u - a) - .064 * (u - .5))
                return x, y, z
            rows = [[linen(i / 56, t) for i in range(57)]
                    for t in (-1, -.946, -.89, -.856, -.827, -.793, -.7, -.59, -.48, -.37,
                              -.27, -.18, -.116, -.071, -.019, .004, .071, .22, .62, 1)]
            _sheet(b, rows, mat, uv_size=(w, d + fall))
            if stripe:
                for t in (-.89, -.827):
                    ribbon = [[(x, y - .0022, z) for x, y, z in
                               [linen(i / 56, t + delta) for i in range(57)]]
                              for delta in (0, .034)]
                    _sheet(b, ribbon, stripe)
            b.rope(rows[0], .0045, mat, n=4, tint=.761)
            for p in rows[0][::3]:
                b.rope([p, (p[0] + .002, p[1] - .001, p[2] - .01),
                        (p[0] + .006, p[1], p[2] - self.r.uniform(.016, .032))],
                       .0023, mat, n=4, tint=.681)

    def chair(self, loc, h=.438, rot=0.0):
        b = self.b
        with b.transform(loc, rot):
            b.cyl((0, 0, h - .046), (0, 0, h), .173, 'wood', n=16, r2=.166)
            for j in range(3):
                a = tau * j / 3
                b.cyl((.168 * cos(a), .168 * sin(a), .004),
                      (.103 * cos(a), .103 * sin(a), h + .002), .021, 'oak', n=8, r2=.027)
                b.beam((0, 0, h * .362), (.139 * cos(a), .139 * sin(a), h * .362),
                       .027, .026, 'wood')

    def board_knife(self, loc, rot=0.0, bread=False):
        b = self.b
        with b.transform(loc, rot):
            b.box((0, 0, .015), (.48, .303, .03), 'oak', bevel=.011, tint=.882)
            b.box((.289, 0, .015), (.148, .084, .03), 'oak', bevel=.008, tint=.882)
            _spindle(b, (.341, 0, .014), (.341, 0, .031), .012, 'char')
            for i in range(14):
                x = self.r.uniform(-.167, .12)
                b.cyl((x, -.089, .0306), (x + self.r.uniform(-.053, .019), .087, .0306),
                      .00081, 'wood', n=3, tint=.66)
            with b.transform((.12, -.098, .041), -.143):
                b.box((.053, 0, 0), (.12, .026, .019), 'timber', bevel=.005)
                for x in (.027, .091):
                    _spindle(b, (x, 0, -.0098), (x, 0, .0098), .004, 'brass', n=6)
                b.box((-.008, 0, -.002), (.018, .03, .021), 'iron', bevel=.003)
                b.face([(-.018, .012, -.003), (-.211, .016, -.009), (-.172, -.01, -.008),
                        (-.094, -.03, -.006), (-.018, -.031, -.003)], 'steel')
                b.rope([(-.211, .016, -.009), (-.172, -.01, -.008), (-.094, -.03, -.006),
                        (-.018, -.031, -.003)], .0019, 'steel', n=4, tint=1.37)
            if bread:
                self.bread((-.106, -.015, .031), .293, .211, .139, 2.037,
                           slices=4, tint=.553, half=True, seeds=24)
                self.bread((.006, .047, .047), .291, .181, .131, (0, pi / 2, -.187),
                           tint=.694, slice_depth=.016)
                self.bread((.069, .027, .063), .289, .184, .133, (0, pi / 2 + .119, .213),
                           tint=.628, slice_depth=.016)
                for i in range(28):
                    x = self.r.uniform(-.067, .184)
                    y = self.r.uniform(-.133, .092)
                    b.ball((x, y, .032), (self.r.uniform(.002, .006), .003, .0025),
                           'crumb' if i % 3 else 'bread', n=4, rings=3,
                           tint=self.r.uniform(.577, 1.131), rot=i)
            else:
                self.fish((-.008, .033, .031), .403, -.043)

    def balance(self, loc):
        b = self.b
        with b.transform(loc):
            b.box((0, 0, .029), (.292, .238, .058), 'timber', bevel=.012)
            _turn(b, [(.077, .053), (.082, .06), (.072, .078), (.031, .093), (.02, .133),
                      (.012, .428), (.024, .452), (.011, .496)], 'brass', .78, n=10, caps=True)
            _spindle(b, (0, -.049, .448), (0, .022, .448), .014, 'brass')
            b.beam((-.246, -.035, .437), (.246, -.035, .458), .012, .015, 'brass', bevel=.002)
            b.face([(-.011, -.049, .456), (.011, -.049, .456), (0, -.049, .55)], 'brass')
            for sign in (-1, 1):
                x = sign * .24
                z = .225 + sign * .01
                with b.transform((x, -.036, z)):
                    _turn(b, [(.023, -.029), (.071, -.023), (.108, -.006), (.114, .003)],
                          'brass', .805, n=14)
                    b.face(_circle(.023, -.029, n=12)[:-1], 'brass')
                    for j in range(3):
                        a = j * tau / 3
                        _spindle(b, (.11 * cos(a), .11 * sin(a), 0), (0, 0, .221),
                                 .0021, 'brass', n=4)
            for x, y, scale in ((-.09, -.063, 1.0), (-.03, -.081, .709), (.076, -.039, .803)):
                with b.transform((x, y, .058), 0, (scale, scale, scale)):
                    _turn(b, [(.024, 0), (.024, .03), (.009, .038), (.011, .046),
                              (.015, .049), (.011, .058)], 'brass', .644, n=8, caps=True)

    def lantern(self, loc, h=.295):
        b = self.b
        with b.transform(loc, 0, (h, h, h)):
            _turn(b, [(.07, -.007), (.157, -.122), (.282, -.239), (.275, -.276),
                      (.216, -.29)], 'copper', .668, n=8, caps=True)
            b.cyl((0, 0, -.767), (0, 0, -.276), .192, 'light', n=8, tint=.515)
            _turn(b, [(.149, -.863), (.245, -.816), (.243, -.762), (.209, -.739)],
                  'iron', n=8, caps=True)
            for i in range(4):
                x, y = .209 * cos(i * pi / 2), .209 * sin(i * pi / 2)
                _spindle(b, (x, y, -.799), (x, y, -.235), .0183, n=5)
            _strap(b, .213, -.598, .037, n=8, thickness=.022)
            b.rope([(.101 * cos(i * pi / 5), 0, -.041 + .202 * sin(i * pi / 5))
                    for i in range(6)], .0161, 'iron', n=5)
            _spindle(b, (0, 0, -.052), (0, 0, .009), .113, 'iron', n=8)

    def textiles(self, loc, w=.772, d=.56, height=.093, mat='blue', rot=0.0, tint=1.0):
        """Folded bolt, its rolled front return left visible."""
        b = self.b
        with b.transform(loc, rot):
            b.box((0, 0, height / 2), (w, d, height), mat, bevel=height * .293, tint=tint)
            for j in (1, 2):
                z = j * height / 3
                y = -d / 2
                b.rope([(-w * .472, y + .003, z), (-w * .2, y, z + .003),
                        (.23 * w, y, z - .001), (.48 * w, y + .004, z)],
                       .0042, mat, n=4, tint=tint * .673)
            for sign in (-1, 1):
                x = sign * w * .391
                b.rope([(x, -.494 * d, .002), (x, -.51 * d, .86 * height),
                        (x, -.468 * d, height + .004), (x + .008, .456 * d, height + .004),
                        (x, .509 * d, .839 * height), (x, .498 * d, .003)],
                       .004, 'rope', n=5, tint=.89)

    def bolt(self, loc, length=1.18, radius=.076, mat='canvas', rot=0.0, tint=1.0):
        b = self.b
        with b.transform(loc, rot):
            _spindle(b, (0, 0, 0), (0, 0, length), radius, mat, n=32, tint=tint)
            for z in (.011, .027, length - .03, length - .011):
                _strap(b, radius + .0009, z, .007, 'canvas', .82, n=28)
            for end,k in ((0,-1),(length,1)):
                # Rolled selvage and a dark spindle core at both ends.
                if not end:
                    _spindle(b,(0,0,-.008),(0,0,.001),radius*.203,'oak',n=14,tint=.741)
                    _spindle(b,(0,0,-.0086),(0,0,-.008),radius*.122,'char',n=12,tint=.396)
                spiral=[]
                for step in range(95):
                    a=step*tau/22
                    r=radius*(.212+.753*step/94)
                    spiral.append((r*cos(a),r*sin(a),end+k*(.00066+.00041*sin(2*a))))
                b.rope(spiral,radius*.022,mat,n=4,tint=tint*.437)
            for i in (-1, 0, 1):
                b.rope(_circle(radius + .002, .478 * length + .009 * i, 14),
                       .0051, 'rope', n=4, tint=.786)
            _spindle(b, (0, 0, length - .008), (0, 0, length + .019), radius * .211, 'wood')
            _spindle(b, (0, 0, length + .018), (0, 0, length + .02), radius * .146, 'char')
            b.rope([(radius, 0, .002), (radius, .009, length * .521), (radius, 0, length)],
                   .0045, mat, n=5, tint=tint * .902)


    def awning(self, kind):
        """Pitched canvas tied over ridge pole and eave rails. Seams follow the fall."""
        b, rng = self.b, self.r
        cloth, trim, y_peak, height, back, overhang = {
            'fruit': ('canvas', 'red', .074, 2.966, 2.373, .173),
            'baker': ('red', 'canvas', -.228, 2.893, 2.292, .218),
            'fish': ('blue', 'canvas', .573, 2.817, 2.421, .127),
            'cloth': ('green', 'canvas', -.114, 2.949, 2.357, .245),
        }[kind]
        sx, sy, front = 1.692, 1.079, 2.325
        for s in (-1, 1):
            for k, z in ((-1, front), (1, back)):
                x, y = sx * s, sy * k
                b.box((x, y, (z - .075) / 2), (.087, .091, z - .076), 'wood',
                      bevel=.006, tint=rng.uniform(.627, .998))
                b.box((x, y, .113), (.093, .097, .22), 'iron', bevel=.003, tint=.719)
                b.box((x, y, .028), (.192, .198, .056), 'timber', bevel=.008)
                b.beam((x, y, z - .484), (x - s * .413, y, z - .089),
                       .052, .063, 'wood', bevel=.003, tint=.825)
                b.beam((x, y, z - .436), (x, y - k * .455, z + .087),
                       .047, .061, 'wood', bevel=.003, tint=.821)
                for dz in (.145, .171, .193):
                    corner = [(x + u, y + v, z - dz) for u, v in
                              ((-.05, -.05), (.052, -.052), (.051, .052),
                               (-.052, .053), (-.052, -.051))]
                    b.rope(corner, .009, 'rope', n=5, tint=.673)
                for dz in (.189, z - .312):
                    _spindle(b, (x, y, dz), (x, y - .058, dz), .011, n=6)
                b.beam((x, y, z - .085), (x, y_peak, height - .092),
                       .063, .075, 'wood', bevel=.004)
            b.beam((s * sx, -sy, front - .419), (s * sx, sy, back - .396),
                   .048, .052, 'wood', bevel=.003, tint=.7)
            b.cyl((s * sx, y_peak, 1.894), (s * sx, y_peak, height - .041),
                  .036, 'wood', n=9, r2=.032)
            b.box((s * sx, 0, .768), (.047, sy * 2, .056), 'wood', bevel=.004, tint=.798)
        for y, z in ((-sy, front), (sy, back), (y_peak, height)):
            b.cyl((-1.882, y, z - .045), (1.882, y, z - .045), .043, 'wood', n=10)
            for sign in (-1, 1):
                b.cyl((sign * 1.843, y, z - .045), (sign * 1.878, y, z - .045),
                      .047, 'iron', n=10)
        b.box((0, sy, .675), (3.44, .071, .091), 'wood', bevel=.004)
        b.box((0, sy, 1.367), (3.436, .053, .065), 'wood', bevel=.004)

        def roof(u, v, k):
            # v=0 at the ridge and 1 at eave. Small compression wrinkles and wind lift.
            relief = .016 * sin(59 * u + v * 4) + .012 * sin(115 * u + v * 7 + .4)
            gather = .024 * sin(u * 44 + 1.9 * v) - .009 * cos(19 * u)
            y = y_peak + (k * 1.097 - y_peak) * v
            x = 3.772 * (u - .5) + (.024 + .012 * k) * sin(pi * v)
            z = height * (1 - v) + (back if k > 0 else front) * v
            z += .023 + relief * (.284 + .744 * sin(pi * v))
            z += sin(pi * v) * (gather - (.118 + .036 * k) * sin(pi * u))
            z -= .011 * sin(pi * u)
            return x, y, z

        def skirt(u, t, k):
            x, y, z = roof(u, 1, k)
            ripples = .029 * sin(52 * u + .24) + .017 * sin(103 * u)
            x += t * (.019 + .008 * sin(37 * u))
            y += k * (.032 + .041 * t + ripples * (t + .12))
            scallop = (.031 if kind == 'baker' else .011) * cos(16 * pi * u)
            z -= t * (overhang + .028 * sin(8 * u) - scallop - .017 * sin(u * 41))
            return x, y, z

        panels = 8
        for k in (-1, 1):
            for j in range(panels):
                panel = cloth
                if kind == 'fruit' and j in (0, 7):
                    panel = trim
                if kind == 'baker' and j in (1, 6):
                    panel = trim
                if kind == 'fish' and j in (2, 3):
                    panel = 'sail'
                tint = rng.uniform(.773, 1.017)
                us = [(j + i / 13) / panels for i in range(14)]
                rows = [[roof(u, v / 16, k) for u in us] for v in range(17)]
                _sheet(b, rows, panel, tint, (.4715, 1.184 - k * y_peak), flip=k < 0)
                b.rope([row[0] for row in rows], .0046, panel, n=4, tint=.614 * tint)
                rows = [rows[-1]] + [[skirt(u, t, k) for u in us] for t in (.063, .32, .71, .82, .91, 1)]
                _sheet(b, rows[:5], panel, tint, (.4715, overhang * .82), flip=k < 0)
                _sheet(b, rows[4:6], trim if panel == cloth else cloth, tint,
                       (.4715, overhang * .09), flip=k < 0)
                _sheet(b, rows[5:], panel, tint, (.4715, overhang * .09), flip=k < 0)
                b.rope(rows[-1], .0051, panel, n=4, tint=.744)
            for side in (0, 1):
                b.rope([roof(side, v / 16, k) for v in range(17)], .0068, 'rope', n=5)
                x, y, z = skirt(side, .09, k)
                b.rope([(x, y, z), (x * .963, k * 1.128, z - .109),
                        (x * .889, k * 1.118, z - .188)], .0079, 'rope', n=6)
        if kind in ('fish', 'cloth'):
            # A side screen rolls up for access in fine weather.
            s = 1 if kind == 'fish' else -1
            _spindle(b, (s * sx, -1.051, 1.911), (s * sx, 1.069, 1.911), .033, 'wood')
            rows = []
            for i in range(13):
                t = i / 12
                row = []
                for j in range(31):
                    u = j / 30
                    height_drop = 1.062 + .032 * sin(16 * u) + .078 * sin(6.283 * u)
                    y = -.542 + 1.526 * u
                    x = s * (sx + .038 + (.057 + .031 * sin(42 * u + 1.4 * t)) * t)
                    row.append((x, y, 1.93 - height_drop * t))
                rows.append(row)
            _sheet(b, rows, 'canvas' if s < 0 else 'sail', .729, (1.522, 1.069), flip=s > 0)
            b.rope(rows[-1], .009, 'rope', n=5)
            for j in (1, 14, 28):
                x, y, z = rows[0][j]
                b.rope([(x, y, z - .021), (s * sx, y, 1.961), (s * (sx - .048), y, 1.904),
                        (x, y, z - .069)], .006, 'rope', n=5)
        for i in range(2):
            # A small corner repair or contrasting patch sewn onto one of the panels.
            x0 = (.146, .827)[i]
            start = (.31, .70)[i]
            patch = []
            for j in range(4):
                row = []
                for l in range(5):
                    x, y, z = roof(x0 + .009 * l, start + .044 * j + .009 * l, -1)
                    row.append((x, y, z + .004))
                patch.append(row)
            _sheet(b, patch, cloth, .645 if i else 1.117, flip=True)
            for edge in (patch[0], patch[-1]):
                b.rope(edge, .0028, 'rope', n=4, tint=.795)

    def counter(self, kind, y0=-.53):
        b, rng = self.b, self.r
        self.trestle((0, y0, 0), finish='timber' if kind == 'fish' else 'wood')
        with b.transform((0, y0, .828)):
            if kind == 'fruit':
                self.table_linen((-.765, 0, 0), w=1.02, fall=.37, stripe='green')
                self.fruit_basket((-1.058, .096, .007), r=.232, rot=.118)
                self.fruit_basket((-.551, .127, .007), 'pear', r=.228, h=.201, rot=-.124)
                self.fruit_basket((.13, .159, 0), 'green', r=.222, rot=.167)
                self.fruit_basket((.698, .15, 0), 'plum', r=.227, h=.202, rot=.155)
                self.balance((-.147, -.227, .004))
                self.box_crate((1.064, -.182, 0), w=.477, d=.402, h=.172, rot=-.044)
                for j in range(2):
                    for i in range(2):
                        self.cabbage((.964 + i * .202, -.264 + j * .164, .117), r=.094)
                for x, y, radius in ((-1.114, -.224, .118), (-.849, -.289, .102), (-.632, -.181, .093)):
                    self.cabbage((x, y, radius * .91), r=radius)
                for i in range(7):
                    x, y = .176 + .092 * i, -.179 + rng.uniform(-.041, .05)
                    self.apple((x, y, .041), rng.uniform(.038, .047), 'onion')
                    self.leaf((x, y - .094, .005), .07, .036, rng.uniform(-pi, pi), .632, .003)
                self.bunch((.384, -.346, .048), .308, .067, rot=(.068, -1.585, .212))
                for x, y in ((-.279, -.337), (-.241, -.375), (-.296, -.379)):
                    _spindle(b, (x, y, .001), (x, y, .004), .015, 'brass', n=12, tint=.701)
            elif kind == 'baker':
                self.table_linen((.71, 0, 0), w=1.184, fall=.441, stripe='blue')
                self.willow((-.982, .081, 0), .286, .147, rot=.27)
                self.bread((-.972, -.026, .081), .346, .172, .129, .101, 3, tint=.617)
                self.bread((-.974, .164, .081), .402, .161, .111, -.133, 4, tint=.872)
                self.bread((-1.077, .073, .172), .383, .145, .101,
                           (.059, .122, 1.264), 3, tint=.994)
                self.bread((-.886, .119, .173), .291, .165, .135,
                           (-.14, -.098, 1.122), 2, tint=.511)
                self.board_knife((-.369, -.21, 0), rot=-.142, bread=True)
                self.pottery((-.551, .216, 0), .302, .116, -.612, fine=True)
                self.pottery((-.289, .183, 0), .137, .075, -.534, 'cup', 'ceramic', fine=True)
                _spindle(b, (-.289, .183, .059), (-.289, .183, .097), .061, 'glass', n=19,
                         tint=(1.755, .629, .282))
                self.bread((.039, .223, .004), .326, .154, .112, .164, 4, tint=.867)
                self.bread((.391, .269, .006), .334, .167, .142, -.018, 2, tint=.581)
                self.bread((.743, .191, .006), .289, .218, .146, -.559, 3, tint=.405)
                self.bread((.161, .017, .006), .322, .151, .133, -.197, 3, tint=1.108, seeds=21)
                self.bread((.479, -.003, .006), .232, .206, .138, .338, 1, tint=.646, seeds=26)
                self.bread((.259, .154, .112), .389, .146, .097, (.044, -.092, -.363),
                           4, tint=.828, seeds=17)
                self.pretzel((.141, -.273, .007), .99, .339)
                self.pretzel((.342, -.232, .008), 1.111, -.234)
                self.pretzel((.252, -.237, .049), 1.021, (.151, -.062, -.839))
                self.pretzel((.724, -.161, .008), 1.194, .661)
                self.pretzel((.876, -.299, .008), .877, -.441)
                self.willow((1.102, .068, .006), .173, .114, -.15, handles=False)
                for i in range(4):
                    a = i * pi / 2 + .326
                    self.bread((1.102 + .095 * cos(a), .064 + .095 * sin(a), .05),
                               .134, .113, .088, a + 1.214, slices=1, tint=rng.uniform(.68, 1.15))
                self.bread((1.089, .058, .116), .159, .105, .079, .461, slices=2)
                for i in range(26):
                    p = (rng.uniform(.029, .766), rng.uniform(-.376, -.14), .011)
                    b.ball(p, (.0034, .0028, .0021), 'crumb', n=4, rings=3, rot=i)
            elif kind == 'fish':
                self.box_crate((-.778, .014, 0), 1.055, .693, .149, -.037, 'wood')
                b.box((-.779, .012, .071), (.985, .64, .062), 'sack', rot=-.038, tint=.497)
                for j in range(2):
                    for i in range(4):
                        self.fish((-1.155 + .236 * i, (-.131, .164)[j], .113),
                                  rng.uniform(.323, .38), 1.121 + rng.uniform(-.112, .113),
                                  rng.uniform(.74, 1.145))
                self.balance((.127, .115, 0))
                self.board_knife((.391, -.218, 0), rot=-.071)
                self.willow((.935, .088, 0), .272, .183, handles=False, tint=.672)
                for i in range(4):
                    self.fish((.932, -.065 + i * .10, .141), .347, -.221 + i * .118)
                for i in range(2):
                    self.fish((.879 + i * .113, .088, .211), .39, 1.051 + i * .393)
                self.pottery((1.139, -.278, 0), .094, .113, .34, 'bowl', 'ceramic', .816)
                self.pottery((-.036, -.242, 0), .19, .112, -.689, 'jar', 'pottery', .739)
            elif kind == 'cloth':
                self.table_linen((-.848, 0, 0), .846, fall=.508, mat='red', stripe='canvas')
                for i, base in enumerate((-.873, -.031, .867)):
                    for j in range((3, 5, 2)[i]):
                        mat = ('canvas', 'red', 'blue', 'green', 'sack')[(2 * i + j) % 5]
                        self.textiles((base, .087, .008 + j * .077), .739, .543, .077,
                                      mat, rng.uniform(-.063, .059), rng.uniform(.707, 1.128))
                for i in range(3):
                    self.bolt((1.227, .293 - .186 * i, .253), .72, .084,
                              ('blue', 'red', 'canvas')[i], rot=(.0, -pi / 2, 0))
                for i, x in enumerate((-1.16, -.983, -.786, -.562, -.23, .003, .391, .557, .715, 1.083)):
                    fall = i in (3, 5, 9)
                    rot = (0, pi / 2, rng.uniform(-.233, .342)) if fall else rng.uniform(-.516, .34)
                    scale = rng.uniform(.782, 1.128)
                    start = (x, -.306 + .027 * sin(i), .061 * scale if fall else .005)
                    with b.transform(start, rot, scale):
                        mat = ('green', 'red', 'blue', 'blue', 'canvas')[i % 5]
                        _spindle(b, (0, 0, 0), (0, 0, .165), .021, 'oak', n=12)
                        _spindle(b, (0, 0, .021), (0, 0, .142), .049, mat, n=16)
                        for j in range(6):
                            _strap(b, .05, .03 + .0176 * j, .005, mat, rng.uniform(.72, 1), n=12)
                        for z in (.01, .152):
                            _spindle(b, (0, 0, z - .009), (0, 0, z + .009), .059, 'wood', n=16)
            elif kind == 'jars':
                self.table_linen((.449, 0, 0), w=1.071, fall=.345, stripe='red')
                mats = ('pottery', 'ceramic', 'clay', 'ceramic')
                for i in range(7):
                    self.pottery((-1.11 + i * .368, .207, .007), rng.uniform(.299, .417),
                                 .135, rot=rng.uniform(-1.4, 1.4), kind='jug' if i % 2 else 'jar',
                                 mat=mats[i % 4], tint=rng.uniform(.65, 1.13),
                                 stripe='copper' if i % 3 else 'ceramic')
                for i in range(9):
                    x = -1.131 + i * .28
                    if i % 3 == 0:
                        for j in range(3):
                            self.pottery((x, -.186, .007 + j * .034), .074, .124, .108 * i,
                                         'bowl', 'ceramic', stripe='pottery')
                    else:
                        self.pottery((x, -.159, .007), .147, .072, rot=.278 * i, kind='cup',
                                     mat=mats[(i + 1) % 4], stripe='ceramic')


    def market(self, kind):
        b, rng = self.b, self.r
        self.awning(kind)
        self.counter(kind)
        # Rear shelves carried on a light frame.
        for x in (-1.385, -.073, 1.385):
            b.box((x, 1.024, .686), (.061, .069, 1.362), 'wood', bevel=.005, tint=.742)
            b.beam((x, 1.024, .974), (x, .638, 1.294), .039, .048, 'wood', bevel=.003)
        for j in range(2):
            b.box((0, .826, .748 + .584 * j), (2.84, .426, .039), 'wood', bevel=.004)
        lamp_x = -1.372 if kind in ('fruit', 'cloth') else 1.427
        lamp_z = {'fruit': 1.826, 'baker': 1.944, 'fish': 1.78, 'cloth': 1.915}[kind]
        _spindle(b, (lamp_x, -1.067, 2.275), (lamp_x, -1.067, lamp_z + .042), .0043)
        self.lantern((lamp_x, -1.067, lamp_z), .314)
        self.chair((.69, .276, 0), rot=.236)
        self.cask((-1.362, .244, 0), .741, .282, -.414, wood='wood')
        if kind in ('baker', 'cloth'):
            self.sack((1.541, -.647, 0), .538, .201, -.28, opened=kind == 'baker', stripe='blue')
        else:
            self.cask((1.547, -.668, 0), .352, .197, .779, opened=True, handle=True)
        self.box_crate((-.474, .833, 0), .531, .469, .421, -.037, 'wood', sealed=True)
        self.box_crate((.24, .836, 0), .624, .453, .411, .037, 'oak', sealed=True)
        self.sack((1.079, .862, 0), .581, .246, -.17, tint=.688)
        if kind in ('fruit', 'baker'):
            self.box_crate((-.411, -.835, 0), .56, .391, .397, -.091, 'wood', sealed=True)
            self.sack((.166, -.836, 0), .607, .207, -.239, tint=.818, stripe='blue')
        else:
            self.box_crate((.334, -.781, 0), .689, .411, .471, .095, 'wood', sealed=False)
            self.sack((-.363, -.871, 0), .513, .211, -.849, tint=.697)
        if kind == 'fruit':
            self.willow((-1.379, -.924, 0), .241, .312, .181, large=True)
            for j in range(4):
                self.cabbage((-1.376 + .123 * cos(j * 1.57), -.926 + .123 * sin(j * 1.57), .269),
                             r=.089)
            for x, y, fruit in ((-1.178, -1.136, 'green'), (-1.046, -1.114, 'apple'),
                                (-.786, -1.217, 'apple')):
                self.apple((x, y, .038), .044, fruit)
            for j, x in enumerate((-.919, -.651, -.348, .353, .661, .966)):
                length = (.457, .296, .388, .291, .493, .398)[j]
                self.bunch((x, -1.078, 2.257), length, rng.uniform(.055, .093),
                           rot=(.026, -.117 + .236 * sin(j), .495 * j), garlic=j in (1, 3))
            for j in range(4):
                self.willow((-1.068 + .694 * j, .817, 1.353), rng.uniform(.159, .216),
                            rng.uniform(.107, .192), rot=.774 * j, tint=rng.uniform(.6, 1),
                            compact=True)
                self.sack((-1.096 + .713 * j, .822, .769), rng.uniform(.381, .523),
                          .196, .219 * j, opened=j in (1, 2), stripe='red' if j == 0 else None)
            self.willow((-.371, .826, 1.421), .154, .131, .245, tint=.817, compact=True)
            self.pottery((.712, .836, 1.352), .176, .074, .43, 'cup', 'ceramic')
            self.sack((.617, -.88, 0), .542, .184, .816, stripe=None)
        elif kind == 'baker':
            self.sack((-1.509, -.611, 0), .708, .249, -.141, opened=True, stripe='red')
            self.sack((-1.273, -1.016, 0), .487, .203, -.51)
            self.cask((.615, -.847, 0), .33, .184, .117, opened=True, handle=True)
            for j, (x, z, twist) in enumerate(((-1.061, 1.728, -.261), (-.783, 1.818, .482),
                                              (-.456, 1.663, -.094), (.472, 1.807, -.498),
                                              (.862, 1.728, .364))):
                _spindle(b, (x, -1.07, 2.281), (x, -1.073, z + .039), .0039, 'rope', n=5)
                b.rope([(x, -1.073, z + .077), (x - .024, -1.099, z + .042),
                        (x, -1.092, z + .003), (x + .019, -1.063, z + .022),
                        (x, -1.073, z + .077)], .0038, 'rope', n=5, tint=.763)
                self.pretzel((x, -1.057, z), rng.uniform(.999, 1.218),
                             rot=(pi / 2, -.146 + .073 * j, twist))
            self.bread((-1.105, .848, .769), .32, .181, .147, .341, 2, tint=.463)
            self.bread((-.714, .809, .769), .38, .223, .163, .095, 3, tint=.544)
            self.bread((-.869, .836, .891), .339, .148, .116, (.069, -.151, -.29), 4, tint=.896)
            self.pottery((-.311, .836, .769), .269, .116, -.546, 'jar', 'pottery', .744)
            self.bread((.264, .772, .769), .493, .163, .117, -.119, 5, tint=.912)
            self.pottery((.677, .879, .769), .359, .147, .082, 'jug', 'ceramic', .818, fine=True)
            self.bread((1.101, .818, .769), .263, .218, .166, .247, 1, tint=.596)
            self.willow((-1.089, .816, 1.354), .202, .149, .221, compact=True)
            self.bread((-1.076, .822, 1.444), .261, .179, .136, -.277, 2, tint=1.094)
            self.bread((-.581, .804, 1.354), .371, .229, .169, -.318, 3, tint=.672)
            self.bread((-.229, .826, 1.354), .324, .189, .16, .426, 2, tint=1.156)
            self.bread((-.493, .826, 1.491), .294, .184, .119, (.074, .167, -.271), 2, tint=.594)
            self.textiles((.386, .82, 1.354), .407, .343, .067, 'canvas', .037, .967)
            self.textiles((.354, .837, 1.421), .396, .328, .061, 'sack', -.067, .864)
            self.bread((.968, .841, 1.354), .514, .193, .137, .091, 5, tint=.836)
        elif kind == 'fish':
            self.cask((-1.536, -.684, 0), .453, .261, .188, opened=True, handle=True)
            self.cask((-1.232, -1.049, 0), .285, .185, .281, opened=True, handle=True)
            for j in range(4):
                x, z = .341 + j * .233, 1.828 + .061 * sin(2.228 * j)
                _spindle(b, (x, -1.074, 2.266), (x, -1.074, z + .065), .0036, 'rope', n=5)
                self.fish((x, -1.049, z), rng.uniform(.33, .449),
                          (1.471, 1.502 + .154 * sin(j), .716 * sin(j * 1.681)), .673)
            for j in range(3):
                self.cask((-1.072 + j * .679, .824, .767), .326, .186, .177 * j,
                          opened=True, handle=True)
            for j in range(7):
                self.pottery((-1.122 + j * .363, .806, 1.354), rng.uniform(.172, .312),
                             .116, -.483 * j, 'jug' if j in (1, 4) else 'jar',
                             'pottery' if j in (0, 2, 3, 4) else 'ceramic', tint=.741)
        else:
            self.willow((-1.488, -.683, 0), r=.264, h=.416, handles=True, large=True)
            for i in range(5):
                a = 1.2566 * i
                self.bolt((-1.48 + .107 * cos(a), -.694 + .107 * sin(a), .038),
                          1.144 + .137 * sin(a), .068, ('red', 'blue', 'sack', 'canvas', 'green')[i],
                          (-.082 * sin(a), .082 * cos(a), 0))
            for j in range(5):
                x = -.846 + j * .473
                mat = ('blue', 'red', 'green', 'canvas', 'blue')[j]
                self.bolt((x, .816, .768), .49, .092, mat)
                with b.transform((x - .174, -1.071, 2.248)):
                    self.hanging_cloth(.344, .605 + .166 * sin(j), mat, 'towel', phase=.731 * j)
            for j in range(3):
                for k in range(3):
                    self.textiles((-.914 + j * .903, .811, 1.354 + .097 * k),
                                  .696, .364, .097, ('red', 'green', 'blue', 'canvas')[(k + j) % 4],
                                  .085 * sin(j + 2.56 * k))
        # Waste and two of yesterday's patches of scattered straw.
        for j in range(26):
            x = rng.uniform(-1.761, 1.74)
            y = rng.uniform(-1.249, -.865)
            if j % 4 == 0:
                self.leaf((x, y, .0065), .089, .045, rng.random() * tau, .527, .004)
            else:
                b.cyl((x, y, .0048), (x + rng.uniform(-.11, .097), y + .091, .0059), .0026,
                      'straw', n=4, caps=False, tint=.61)

    def small_goods(self, kind):
        b, rng = self.b, self.r
        variant = self.seed % 3
        if kind == 'barrels':
            if variant == 0:
                self.cask((-.429, .226, 0), .914, .336, -.182)
                self.cask((.287, .232, 0), .801, .307, .062)
                self.cask((.097, -.337, 0), .628, .251, .57, wood='oak')
                self.cask((-.424, .226, .872), .462, .209, .721, opened=True, handle=True)
            elif variant == 1:
                self.cask((.417, -.238, 0), .971, .349, .164)
                self.cask((.041, .349, 0), .758, .271, -.711, wood='timber')
                self.cask((-.458, -.397, .31), .821, .31, rot=(-pi / 2, 0, .08))
                for sign in (-1, 1):
                    b.box((-.485 + sign * .189, -.004, .043), (.097, .63, .086),
                          'timber', rot=.08, bevel=.005)
            else:
                self.cask((-.286, -.212, 0), 1.016, .369, -.883, wood='oak')
                self.cask((.334, .211, 0), .927, .339, .117)
                self.sack((.431, -.392, 0), .563, .224, .216, opened=True)
                self.pottery((-.294, -.203, .975), .297, .106, .354, 'jug', 'ceramic')
        elif kind == 'crates':
            if variant == 0:
                self.box_crate((-.367, .227, 0), .683, .499, .409, .044, 'wood', True)
                self.box_crate((-.373, .207, .428), .61, .471, .44, -.124)
                self.box_crate((.355, .166, 0), .652, .497, .421, -.071, 'wood', True)
                self.box_crate((.335, .178, .44), .615, .452, .375, .028, 'oak', True)
                self.box_crate((.286, .179, .834), .553, .417, .352, .145)
                self.box_crate((-.141, -.323, 0), .584, .385, .369, -.029)
            elif variant == 1:
                self.box_crate((-.316, .174, 0), .754, .61, .598, -.028, 'wood', True)
                self.sack((-.336, .186, .616), h=.502, r=.215)
                self.box_crate((.432, .218, 0), .593, .535, .473, .038, 'oak', True)
                self.box_crate((.408, .207, .491), .54, .427, .371, -.112)
                self.sack((.149, -.321, 0), .519, .214, .611)
            else:
                self.box_crate((-.322, .167, 0), .725, .547, .511, -.039, 'wood', True)
                self.box_crate((-.311, .159, .529), .711, .516, .462, .087, 'oak', True)
                self.box_crate((.376, .157, 0), .639, .5, .459, .028)
                self.box_crate((.039, -.328, 0), .659, .347, .361, -.052, 'wood', True)
                self.cask((.018, -.311, .379), .279, .157, .485, opened=True, handle=True)
        elif kind == 'jars':
            for i in range(3):
                x = -.414 + .41 * i
                self.pottery((x, .184, 0), .533 + rng.uniform(-.045, .14), .169, 1.294 + .327 * i,
                             'jar' if (i + variant) % 2 else 'jug',
                             'pottery' if i != variant else 'ceramic', rng.uniform(.618, .968), 'clay')
            self.pottery((-.334, -.188, 0), .391, .128, .112, 'jug', 'pottery', .746)
            self.pottery((.074, -.207, 0), .201, .116, .798, 'jar', 'ceramic', .869)
            for j in range(2 + variant):
                self.pottery((.386, -.232, j * .058), .127, .153, .326, 'bowl', 'ceramic',
                             stripe='copper')
        elif kind == 'firewood':
            self.firewood()
        elif kind == 'baskets':
            self.willow((-.317, .084, 0), .253, .291, .295, large=True, tint=.817)
            if variant == 0:
                self.sack((.279, .118, 0), .695, .256, -.415, True)
                for j in range(4):
                    self.cabbage((-.32 + .122 * cos(j * 1.57), .084 + .122 * sin(j * 1.57), .256),
                                 .106)
            elif variant == 1:
                self.willow((.265, .109, 0), .251, .244, -.327)
                self.willow((.273, .109, .147), .234, .209, .21, tint=.892)
                self.willow((.282, .104, .26), .216, .224, .071, tint=.779)
                self.willow((-.317, .084, .17), .224, .27, -.071, tint=.851)
            else:
                self.fruit_basket((.281, .118, 0), 'pear', r=.236)
                self.willow((-.316, .083, .199), .241, .286, .061, tint=.766)
            self.pottery((-.014, -.261, 0), .279, .123, .851, 'jug', 'pottery', .815)
        elif kind == 'table':
            self.counter(('baker', 'fruit', 'jars')[variant], 0)
            self.box_crate((-.46, -.016, 0), .576, .412, .426, .047, 'wood', True)
            self.sack((.252, .017, 0), .581, .251, .37, tint=.67)
        else:
            raise ValueError('No domestic model called ' + kind)

    def firewood(self):
        b, rng = self.b, self.r
        for s in (-1, 1):
            b.box((s * .717, 0, .047), (.111, .84, .094), 'timber', bevel=.006)
            for k in (-1, 1):
                b.box((s * .864, k * .236, .443), (.068, .073, .886),
                      'wood', rot=(0, s * .037, 0), bevel=.004)
        for s in (-1, 1):
            b.box((0, s * .246, .126), (1.791, .079, .064), 'wood', bevel=.006, tint=.812)
        count = 6 + self.seed % 2
        for j in range(count):
            for i in range(12 - j % 2 - max(0, j - 4)):
                x = .1365 * (i - 5.5 + .5 * (j % 2) + .5 * max(0, j - 4))
                z = .219 + .1192 * j + rng.uniform(-.009, .007)
                length = rng.uniform(.562, .782)
                r = rng.uniform(.06, .075)
                y0 = rng.uniform(-.044, .044)
                with b.transform((x, y0, z), (pi / 2 + rng.uniform(-.034, .027), 0,
                                              rng.uniform(-.056, .051))):
                    _spindle(b, (0, 0, -length / 2), (0, 0, length / 2), r, 'bark', n=8,
                             tint=rng.uniform(.591, 1.149))
                    a = rng.uniform(0, tau)
                    for sign in (-1, 1):
                        end = sign * (length / 2 + .001)
                        b.cyl((0, 0, end - sign * .004), (0, 0, end), r * .899, 'oak', n=8,
                              tint=rng.uniform(.867, 1.42))
                        b.face([(r * .84 * cos(a), r * .84 * sin(a), end + .001 * sign),
                                (.019, .003, end + .001 * sign), (-.005, .002, end + .001 * sign)],
                               'timber', tint=.718)


    def hanging_cloth(self, w, h, mat, style='sheet', phase=0.0, sag=0.0):
        b = self.b

        def cloth(u, t, rear=0.0):
            # Wrinkles are pinned to two support points and blossom toward the free hem.
            wrinkle = .027 * sin(22 * u + 2.62 * t + phase) + .013 * cos(36 * u - 2.8 * t)
            hem = .025 * sin(8 * u + 1.353 * phase) + .016 * cos(21 * u + 3.6 * phase - t)
            x = w * (u + .036 * sin(t * pi + phase) * t) + .084 * t * t
            y = rear + t * (.087 + .18 * t + .034 * sin(5 * u + phase)) * min(h, 1.16)
            y += wrinkle * min(t * 4, 1) + .004 * sin(36 * u)
            z = -t * h + t * (hem + .038 * t) + sag * u
            z -= .023 * w * sin(pi * u) * (1 - t)
            return x, y, z

        def panel(u0, u1, t0, t1, width, height, rear=0.0, shade=1.0):
            rows = [[cloth(u0 + (u1 - u0) * i / width, t0 + (t1 - t0) * j / height, rear)
                     for i in range(width + 1)] for j in range(height + 1)]
            _sheet(b, rows, mat, shade, ((u1 - u0) * w, (t1 - t0) * h), flip=True)
            b.rope(rows[-1], .0036, mat, n=4, tint=.781 * shade)
            return rows

        if style in ('shirt', 'smock'):
            torso = panel(.185, .815, 0, 1, 13, 10)
            for sign in (-1, 1):
                shoulder = .5 + sign * .259
                sleeve = []
                for j in range(7):
                    t = j / 6
                    u = shoulder + sign * .213 * t
                    sleeve.append([cloth(u + sign * (.011 + .037 * t) * (i - 2),
                                         (.243 - .121 * t) * (i / 4) + .596 * t, -.009)
                                   for i in range(5)])
                _sheet(b, sleeve, mat, .931, (.186, h * .66), flip=sign < 0)
                b.rope(sleeve[-1], .0077, mat, n=5, tint=.695)
            b.rope([torso[j][6] for j in range(5)], .0065, mat, n=4, tint=.797)
            for i in range(3):
                x, y, z = torso[i + 1][6]
                b.ball((x, y - .009, z), .0066, 'wood', n=5, rings=3)
            collar = [cloth(.39 + .221 * i / 8, .093 * sin(pi * i / 8), -.008) for i in range(9)]
            b.rope(collar, .016, mat, n=5, tint=.889)
            pins = (.215, .786)
        elif style == 'breeches':
            # Sewn as one continuous web. The divided leg meets the fly at
            # one shared vertex. Woven bands are face tones, never floating film.
            upper,lower,half = 12,21,19
            verts=[];uv=[];faces=[];col=[]
            def part(u,t):
                x,y,z = cloth(u,t)
                thigh=max(0,(t-.35)/.65)
                x+=w*.014*sin(5*t+phase)*thigh
                y+=.018*sin(8*pi*u+4.78*t+phase)*min(1,4*t)
                if .043<t<.122:y-=.0032*sin(pi*(t-.043)/.079)
                v=len(verts);verts.append((x,y,z))
                uv.append((w*u,h*t))
                return v
            def seam(prev,row,c):
                for j in range(len(row)-1):
                    faces.append((row[j],row[j+1],prev[j+1],prev[j]))
                    col.append(c)
            for j in range(upper+1):
                t=.35*j/upper
                row=[part(i/(2*half),t) for i in range(2*half+1)]
                if j:seam(last,row,.823 if j in (3,4) else .98)
                last=row
            hip=row
            for side in (-1,1):
                last=hip[:half+1] if side<0 else hip[half:]
                for j in range(1,lower+1):
                    k=j/lower;t=.35+.65*k
                    split=.0136*min(1,k*7)+.018*k
                    trim=.068*k**1.68
                    if side<0:lo,hi=trim,.5-split
                    else:lo,hi=.5+split,1-trim
                    row=[part(lo+(hi-lo)*i/half,t) for i in range(half+1)]
                    seam(last,row,.869 if j>=lower-1 else 1)
                    last=row
                b.rope([verts[k] for k in last],.0028,mat,n=5,tint=.79)
            b.mesh(verts,faces,mat,uvs=uv,smooth=True)
            b.tints[-len(col):]=[(c,c,c) for c in col]
            pins = (.082, .919)
        else:
            rows = panel(0, 1, 0, 1, 22, 13)
            if style == 'towel':
                for t in (.825, .883):
                    band = [[cloth(i / 22, t + dt, -.0028) for i in range(23)] for dt in (0, .029)]
                    _sheet(b, band, 'canvas' if mat != 'canvas' else 'red', .825, flip=True)
                for p in rows[-1][1:-1:2]:
                    b.cyl(p, (p[0] + .009, p[1] + .0071, p[2] - .037), .0042,
                          mat, n=4, r2=.0024)
            pins = (.04, .956)
        for u in pins:
            x, y, z = cloth(u, 0)
            b.box((x, y - .009, z + .012), (.014, .019, .079), 'oak', rot=(-.143, .146, 0),
                  bevel=.003)
            b.box((x, y + .012, z + .012), (.014, .019, .079), 'wood', rot=(.143, .146, 0))

    def laundry(self):
        b, rng = self.b, self.r
        sag = rng.uniform(.342, .581)

        def line(x):
            return x, 0, -sag * (1 - (x / 4) ** 2)

        b.rope([line(-4 + i / 4) for i in range(33)], .009, 'rope', n=6, tint=.647)
        for sign in (-1, 1):
            _spindle(b, (sign * 3.866, 0, 0), (sign * 4., 0, 0), .016, n=7)
            b.rope([(sign * 3.891, .039 * cos(i * pi / 5), .039 * sin(i * pi / 5))
                    for i in range(11)], .007, 'iron', n=5)
        wardrobe = [
            ('towel', .62, .88, 'red'), ('sheet', 1.53, 1.448, 'canvas'),
            ('breeches', .54, .933, 'blue'), ('shirt', .863, .771, 'canvas'),
            ('towel', .462, .703, 'green'), ('smock', .925, 1.032, 'canvas'),
            ('sheet', .992, 1.19, 'canvas')]
        if self.seed % 3 == 1:
            wardrobe = [('sheet', 1.322, 1.411, 'canvas'), ('towel', .844, .967, 'canvas'),
                        ('sheet', 1.62, 1.357, 'canvas'), ('shirt', .946, .861, 'blue'),
                        ('towel', .592, .766, 'red'), ('shirt', .882, .803, 'canvas')]
        elif self.seed % 3 == 2:
            wardrobe = [('shirt', .914, .82, 'canvas'), ('breeches', .618, .996, 'blue'),
                        ('towel', .599, .718, 'canvas'), ('smock', 1.04, 1.111, 'green'),
                        ('sheet', 1.3, 1.242, 'canvas'), ('breeches', .614, 1.003, 'sack'),
                        ('smock', .986, .891, 'canvas')]
        rng.shuffle(wardrobe)
        gap = (7.33 - sum(item[1] for item in wardrobe)) / (len(wardrobe) - 1)
        x = -3.665
        for style, w, h, mat in wardrobe:
            a, c = line(x), line(x + w)
            with b.transform(a):
                self.hanging_cloth(w, h, mat, style, rng.uniform(0, tau), c[2] - a[2])
            x += w + gap


    def wheel(self, loc, radius, side=1, phase=0, color='wood'):
        """An oak, dished wheel. Axial direction is outwards along local +Z."""
        b, rng = self.b, self.r
        spokes = 12 if radius > .535 else 10
        segments = spokes * 4
        turn = (0, side * pi / 2, 0)
        with b.transform(loc, turn):
            # Iron shrink tyre and individually jointed curved felloes.
            _strap(b, radius, 0, .073, n=segments, thickness=.015, tint=.816)
            for i in range(spokes // 2):
                angle = tau * 2 / spokes
                start = phase + angle * i
                profile = [(radius - .079, -.026), (radius - .075, -.033),
                           (radius - .015, -.033), (radius - .013, .029),
                           (radius - .019, .035), (radius - .077, .035),
                           (radius - .08, .029), (radius - .079, -.026)]
                rows = [_circle(r, z, 8, start, angle - .004) for r, z in profile]
                _sheet(b, rows, color, rng.uniform(.697, 1.19), ((radius - .04) * angle, .242),
                       smooth=False)
                b.face([row[0] for row in rows[:-1]], 'timber', tint=.524)
                b.face([row[-1] for row in rows[:-1]][::-1], 'timber', tint=.524)
            for i in range(spokes):
                angle = phase + tau * (i + .5) / spokes
                with b.transform((0, 0, 0), angle):
                    # Dished spokes sit slightly inboard at the nave.
                    b.cyl((.075, 0, -.026), (radius - .07, 0, 0), .031, 'oak', n=8, r2=.021,
                          tint=rng.uniform(.569, 1.037))
                    b.box((radius - .085, 0, -.0012), (.044, .039, .038),
                          color, bevel=.005, tint=.734)
                    _spindle(b, (radius - .047, 0, .034), (radius - .047, 0, .041), .0068, n=6)
            _turn(b, [(.077, -.084), (.095, -.062), (.104, -.036), (.102, .021),
                      (.091, .073), (.07, .101)], 'wood', n=16, caps=True)
            for radius_hub, z, height in ((.098, -.054, .024), (.102, .034, .027), (.084, .091, .026)):
                _strap(b, radius_hub, z, height, n=16, thickness=.01, tint=.723)
            _spindle(b, (0, 0, .077), (0, 0, .143), .036, n=12)
            _spindle(b, (-.007, -.056, .119), (.007, .055, .119), .0073, n=6)
            b.box((.008, .053, .12), (.026, .023, .025), 'iron', bevel=.003)
            _strap(b, .061, .107, .016, 'rust', .746, n=12, thickness=.027)

    def drawbars(self, wide, start, end, z):
        b = self.b
        width = .391 if wide else .346
        for sign in (-1, 1):
            x0, x1 = sign * width, sign * .465
            a, c = (x0, start - .24, z), (x1, end - .16, .172)
            b.beam(a, c, .069, .077, 'oak', bevel=.007, tint=.779)
            b.cyl((x1, end - .237, .186), (x1, end, .149), .038, 'wood', n=10, r2=.026)
            b.cyl((x1, end - .087, .164), (x1, end - .019, .151), .031, 'iron', n=10)
            for t in (.113, .678, .875):
                p = tuple(a[i] + (c[i] - a[i]) * t for i in range(3))
                with b.transform(p, (-.147, 0, -.027 * sign)):
                    b.box((0, 0, 0), (.076, .062, .083), 'leather', bevel=.007, tint=.741)
                    b.rope([(-.028, -.005, .029), (-.038, 0, .069), (0, 0, .08),
                            (.032, 0, .067), (.029, 0, .034)], .0072, 'iron', n=5)
            foot_y = end - .441
            foot_z = .172 + (z - .172) * .281 / (end - start + .08)
            b.box((sign * .455, foot_y, foot_z * .47), (.068, .082, foot_z * .91),
                  'wood', rot=(-.152, 0, 0), bevel=.005)
            b.box((sign * .455, foot_y - .014, .017), (.081, .121, .036),
                  'iron', bevel=.005)
        y = start + .566
        cross_z = z - (z - .172) * .806 / (end - start + .08)
        b.box((0, y, cross_z), (width * 2 + .215, .082, .081), 'wood', bevel=.007)
        b.box((0, y, cross_z - .069), (.645, .053, .057), 'timber', rot=.033, bevel=.006)
        for x in (-.281, 0, .281):
            _spindle(b, (x, y, cross_z - .105), (x, y, cross_z + .049), .011, n=7)
        b.rope([(-.304, y, cross_z - .071), (-.312, y + .281, cross_z - .218),
                (-.397, y + .512, cross_z - .234), (-.428, y + .793, cross_z - .153)],
               .009, 'leather', n=6)

    def canvas_hood(self, length, w):
        b = self.b
        start, end = -length / 2 + .084, .641
        rail, rise = 1.39, .976
        hoops = 5

        def bow(u, y):
            a = pi * u
            return (w * cos(a), y, rail + rise * sin(a))

        def cloth(u, t):
            x, y, z = bow(u, start + t * (end - start))
            sag = sin(t * (hoops - 1) * pi) ** 2
            r = .051 - .025 * sag + .009 * sin(35 * u + 4 * t) + .005 * sin(69 * u - 5 * t)
            x += r * cos(pi * u)
            z += (r - .037 * sag) * sin(pi * u)
            y += .018 * sin(13 * u + .52) * sin(pi * t)
            return x, y, z

        for i in range(hoops):
            y = start + i * (end - start) / (hoops - 1)
            b.rope([bow(j / 22, y) for j in range(23)], .0215, 'oak', n=7, tint=.705)
            for sign in (-1, 1):
                _spindle(b, (sign * w, y, rail - .296), (sign * w, y, rail + .014),
                         .023, 'oak', n=7)
                _spindle(b, (sign * w, y, rail - .093), (sign * w, y, rail + .016),
                         .028, 'iron', n=8)
        for i in range(hoops - 1):
            rows = [[cloth(j / 36, (i + k / 8) / (hoops - 1))
                     for j in range(37)] for k in range(9)]
            _sheet(b, rows, 'sail', .851 + .055 * sin(2.15 * i), (2.69, .531), flip=True)
            b.rope(rows[0], .0071, 'canvas', n=5, tint=.716)
        b.rope(rows[-1], .0071, 'canvas', n=5, tint=.716)
        for side in (0, 1):
            sign = 1 - side * 2
            drop = []
            for j in range(6):
                row = []
                for k in range(33):
                    x, y, z = cloth(side, k / 32)
                    t = j / 5
                    row.append((x + sign * (.016 + .013 * sin(k * .91) * t), y,
                                z - t * (.131 + .013 * sin(3 * k))))
                drop.append(row)
            _sheet(b, drop, 'sail', .786, (end - start, .186), flip=side == 0)
            b.rope(drop[-1], .0063, 'rope', n=5, tint=.65)
            for j in range(9):
                x, y, z = drop[-1][j * 4]
                _spindle(b, (x - .018 * sign, y, z + .03), (x + .006 * sign, y, z + .03),
                         .012, 'brass', n=8)
                b.rope([(x, y, z + .033), (x + sign * .013, y, z - .038),
                        (x - sign * .066, y + .063, 1.032)], .0069, 'rope', n=5)
        # Loosely rolled rain curtain suspended at the freight end.
        y = start - .011
        b.cyl((-w * .751, y, 2.004), (w * .751, y, 2.007), .064, 'sail', n=16,
              smooth=True, tint=.729)
        for sign in (-1, 1):
            x = sign * .391
            b.rope([(x, y, 2.197), (x, y - .073, 2.023), (x, y - .046, 1.946),
                    (x, y + .045, 1.941), (x, y + .071, 2.02), (x, y, 2.198)],
                   .009, 'leather', n=5)


    def wagon(self, covered):
        b, rng = self.b, self.r
        if covered:
            length, hw, bed, rail, track = 2.878, .609, .831, 1.396, .851
            axes = [(-.836, .623), (.919, .486)]
            color = 'shutter'
        else:
            length, hw, bed, rail, track = 2.197, .479, .751, 1.248, .717
            axes = [(-.093, .573)]
            color = 'wood'
        rise, flare = rail - bed, .11
        for y, radius in axes:
            b.box((0, y, radius), (track * 2 - .069, .12, .102), 'timber', bevel=.009)
            _spindle(b, (-track - .058, y, radius), (track + .058, y, radius), .041, n=12)
            for sign in (-1, 1):
                x = sign * track
                self.wheel((x, y, radius), radius, sign, rng.uniform(.035, .887), color)
                b.box((x * .79, y, radius), (.083, .131, .112), 'iron', bevel=.004)
                b.box((x * .536, y, radius + .062), (.11, .147, .039), 'iron', bevel=.003)
                # Stacked spring leaves bent toward the bedbearers.
                for k in range(3):
                    span = .36 - .074 * k
                    for q in (-1, 1):
                        b.beam((x * .52, y, radius + .076 + .014 * k),
                               (x * .52, y + q * span, bed - .085 - .016 * k),
                               .063, .014, 'iron', bevel=.002, tint=.772)
                for q in (-1, 1):
                    _spindle(b, (x * .52 + .061, y + q * .335, bed - .087),
                             (x * .52 - .061, y + q * .335, bed - .087), .017, n=6)
            if covered and y > 0:
                b.cyl((0, y, radius + .064), (0, y, bed - .139), .166, 'timber', n=16, r2=.235)
                _spindle(b, (0, y, bed - .153), (0, y, bed - .125), .294, 'iron', n=16)
        for y in (-length * .419, length * .394):
            b.box((0, y, bed - .072), (2 * hw + .119, .088, .073),
                  'wood', bevel=.005, tint=.787)
        for sign in (-1, 1):
            b.box((sign * track * .52, 0, bed - .103), (.099, length, .119),
                  'timber', bevel=.006, tint=.717)
            # Canted stanchions and slatted sides.
            for j, y in enumerate((-.472 * length, -.187 * length, .18 * length, .467 * length)):
                b.beam((sign * (hw + .029), y, bed - .094),
                       (sign * (hw + flare + .04), y, rail + .037), .068, .063,
                       'wood', bevel=.005, tint=.875)
                for z in (.034, .251, rise - .066):
                    x = sign * (hw + .061 + flare * z / rise)
                    _spindle(b, (x - .026 * sign, y, bed + z), (x + .013 * sign, y, bed + z),
                             .011, n=7)
            board_n = 4 if covered else 3
            for j in range(board_n):
                z = rise * (j + .5) / board_n
                b.box((sign * (hw + flare * z / rise), 0, bed + z),
                      (.035, length, rise / board_n - (.014 if covered else .037)),
                      color if j in (0, board_n - 1) else 'wood',
                      rot=(0, sign * atan2(flare, rise), 0), bevel=.004, tint=rng.uniform(.621, 1))
            b.box((sign * (hw + flare), 0, rail), (.073, length + .029, .057),
                  'wood', bevel=.007)
            # Removable end boards, held by twin irons.
            for j in range(3):
                z = .076 + .161 * j
                b.box((0, sign * (length / 2 - .021), bed + z),
                      (2 * hw + 2 * flare * z / rise, .041, .147),
                      'wood', bevel=.005, tint=rng.uniform(.627, .983))
            for s in (-1, 1):
                x = s * hw * .756
                y = sign * (length / 2 + .007)
                b.box((x, y, bed + .21), (.053, .018, .491), 'iron', bevel=.005)
                for j in range(3):
                    z = bed + .064 + .161 * j
                    _spindle(b, (x, y, z), (x, y + sign * .018, z), .011, n=7)
                _spindle(b, (x - .064, y, bed), (x + .064, y, bed), .018, n=8)
        count = 8 if covered else 6
        for j in range(count):
            x = ((j + .5) / count - .5) * hw * 2
            b.box((x, 0, bed - .021), (hw * 2 / count - .005, length + .061, .042),
                  'wood', bevel=.0038, tint=rng.uniform(.616, 1.098))
        self.drawbars(covered, axes[-1][0], 3.507 if covered else 2.977, bed - .178)
        if covered:
            # Coachman's bench, foot rail, back rail and a folded wool blanket.
            for x in (-.447, .447):
                b.box((x, 1.107, bed + .237), (.063, .279, .472), 'wood', bevel=.005)
                b.box((x, .887, bed + .397), (.047, .055, .736), 'wood', bevel=.005)
                b.beam((x, 1.271, bed - .041), (x, 1.586, bed - .103),
                       .055, .046, 'iron', bevel=.004)
            b.box((0, 1.107, 1.321), (1.31, .448, .061), 'oak', bevel=.009, tint=.799)
            b.box((0, .884, 1.551), (1.223, .035, .112), 'wood', bevel=.007)
            b.box((0, 1.551, bed - .109), (1.008, .147, .048), 'wood', bevel=.008)
            self.textiles((.297, 1.128, 1.352), .52, .329, .095, 'red', -.06, .725)
            self.canvas_hood(length, hw + flare + .025)
            self.cask((-.262, -1.057, bed), .911, .304, -.261)
            self.box_crate((.314, -.996, bed), .481, .695, .381, .025, 'oak', True)
            self.sack((.278, -1.116, bed + .399), .589, .235, -.391, tint=.815, stripe=None)
            self.box_crate((-.234, -.087, bed), .62, .959, .66, .007, 'wood', True)
            self.cask((.351, -.22, bed), .756, .239, .181, wood='oak')
            self.coil((-.272, -1.069, bed + .872), .175, 4, .0121)
            b.box((.644, .891, 1.466), (.06, .058, .501), 'wood', bevel=.004, tint=.769)
            b.box((.758, .891, 1.676), (.284, .037, .041), 'wood', bevel=.004)
            b.beam((.653, .89, 1.524), (.771, .89, 1.667), .027, .027, 'iron')
            self.lantern((.859, .892, 1.609), .289)
        else:
            for sign in (-1, 1):
                # Folding leg to keep the shaft weight off the harness.
                x = sign * .294
                b.beam((x, .917, bed - .087), (x, 1.052, .028),
                       .06, .055, 'wood', bevel=.005)
                b.box((x, 1.05, .032), (.064, .081, .061), 'iron', bevel=.004)
            self.cask((-.192, -.753, bed), .83, .271, -.441)
            self.sack((.25, -.771, bed), .652, .213, .119, stripe=None)
            self.box_crate((.028, -.14, bed), .781, .539, .439, -.026, 'wood', True)
            self.box_crate((.03, -.14, bed + .457), .722, .498, .378, .051, 'oak')
            self.sack((-.18, .452, bed), .811, .256, -.334, tint=.734, stripe='red')
            self.sack((.254, .579, bed), .704, .231, -.056, tint=.922)
            self.sack((-.157, .88, bed), .565, .176, .214, tint=.677, stripe=None)
            b.rope([(-.593, .513, 1.213), (-.381, .451, 1.391), (-.192, .47, 1.548),
                    (.061, .558, 1.416), (.296, .558, 1.463), (.59, .561, 1.201)],
                   .016, 'rope', n=7, tint=.754)
            self.coil((-.184, -.758, bed + .795), .148, 3, .013)

    def coil(self, loc, radius=.219, loops=5, thickness=.014):
        b = self.b
        points = []
        for j in range(loops * 19):
            t, a = j / (loops * 19), tau * j / 19
            r = radius - (1 - t) * 2.24 * loops * thickness
            x = r * (cos(a) + .047 * sin(2 * a)) + .017 * t
            y = r * (.857 * sin(a) + .056 * cos(3 * a))
            z = thickness * (1 + .17 * sin(5 * a))
            points.append((x, y, z))
        points.extend([(radius, .109 * radius, thickness), (.873 * radius, radius * .684, thickness),
                       (.458 * radius, radius * .879, thickness * 1.313),
                       (.249 * radius, radius * .693, thickness * 2.963),
                       (.077 * radius, radius * .008, thickness * 3.112),
                       (-.569 * radius, -.329 * radius, thickness * 2.973)])
        with b.transform(loc, self.r.uniform(-.811, .875)):
            b.rope(points, thickness, 'rope', n=6, tint=.735)


    def pile(self, x, y, top, bottom, water, r=.116, iron=True):
        b, rng = self.b, self.r
        with b.transform((x, y, 0), rng.random() * pi):
            b.cyl((0, 0, bottom), (0, 0, top), r * 1.089, 'timber', n=12, r2=r,
                  tint=rng.uniform(.66, .943))
            b.cyl((0, 0, bottom), (0, 0, water + .157), r * 1.104, 'char',
                  n=12, r2=r * 1.071, tint=.518)
            b.cyl((0, 0, top - .007), (0, 0, top + .003), .917 * r, 'oak', n=12, tint=.705)
            for i in range(3):
                angle = i * 1.923
                b.face([(.913 * r * cos(angle), .913 * r * sin(angle), top + .004),
                        (.12 * r, -.005, top + .004), (.1 * r, .004, top + .004)], 'char')
            if iron:
                _strap(b, r + .011, top - .076, .064, n=12, thickness=.015, tint=.728)
                for i in range(4):
                    a = i * pi / 2
                    _spindle(b, (r * cos(a), r * sin(a), top - .076),
                             ((r + .018) * cos(a), (r + .018) * sin(a), top - .076),
                             .0098, n=6)

    def mooring(self, barge):
        b = self.b
        xpost = -1.493 if barge else -.836
        height = 1.205 if barge else 1.113
        splice = .0143 if barge else .011
        for s in (-1, 1):
            self.pile(xpost, 2.15 * s, height, -2.61, 0, .078)
            x, y = (-.984, s * 3.511) if barge else (-.423, s * 1.677)
            z = (.781 if barge else .529) + (.061 if s > 0 else .021)
            b.box((x, y, z - .099), (.096, .103, .321), 'wood', bevel=.009)
            _spindle(b, (x, y - .127, z + .026), (x, y + .127, z + .026), .022, n=8)
            rope = [(x, y - .09, z + .009), (x + .079, y - .071, z + .013),
                    (x + .066, y + .08, z - .022), (x - .014, y + .084, z - .018)]
            for i in range(1, 10):
                t = i / 10
                rope.append((x * (1 - t) + (xpost + .096) * t,
                             y * (1 - t) + 2.15 * s * t,
                             z * (1 - t) + (height - .21) * t - (.096 if barge else .053) * sin(pi * t)))
            for i in range(37):
                a = s * pi * i / 8
                rope.append((xpost + .096 * cos(a), s * 2.15 + .096 * sin(a),
                             height - .21 + i * splice / 7.2))
            rope.extend([(xpost - .104, s * 2.071, height - .207),
                         (xpost - .125, s * 2.024, height - .387)])
            b.rope(rope, splice, 'rope', n=7, tint=.79)

    def oar(self, loc, length, rot):
        b = self.b
        with b.transform(loc, rot):
            end, start = .5 * length, -.5 * length
            _spindle(b, (0, start, 0), (0, start + .262, 0), .018, 'oak', n=9)
            b.cyl((0, start + .24, 0), (0, end - .294, 0), .029, 'wood', n=9, r2=.021)
            _spindle(b, (0, start + .662, 0), (0, start + .891, 0), .032, 'leather', n=9)
            rows = []
            for y, w, thickness in ((end - .572, .027, .024), (end - .472, .064, .019),
                                    (end - .086, .083, .012), (end - .019, .078, .011),
                                    (end, .059, .009)):
                rows.append([(w * cos(j * tau / 8), y, thickness * sin(j * tau / 8))
                             for j in range(9)])
            _sheet(b, rows, 'oak', .769, (.237, .569), smooth=False, flip=True)
            b.face(rows[-1][:-1][::-1], 'oak', tint=.631)

    def boat(self, barge):
        """A flat-bottom river craft with a raked bow and transom stern."""
        b, rng = self.b, self.r
        if barge:
            length, hw, low, freeboard, planks, deck = 10.43, 1.414, -.321, .719, 7, .123
            samples, ribs = 36, 14
            trim, wood = 'russet', 'timber'
        else:
            length, hw, low, freeboard, planks, deck = 5.62, .736, -.193, .432, 5, .088
            samples, ribs = 26, 9
            trim, wood = 'shutter', 'wood'

        def dimensions(t):
            fore, aft = max(0, t), max(0, -t)
            width = hw * (1 - .914 * fore ** 3.421 - .318 * aft ** 3.39)
            height = freeboard + .31 * fore ** 3 + .132 * aft ** 2
            base = low + (.286 - .391 * low) * fore ** 5 + .121 * aft ** 3
            return width, height, base

        def hull(t, q, side, shift=0.0):
            width, height, base = dimensions(t)
            x = side * (width * (.784 + .216 * q) + shift)
            y = t * length / 2 + max(0, t) ** 4 * .092 * q
            return x, y, base + (height - base) * q

        ts = [-1 + i * 2 / samples for i in range(samples + 1)]
        for s in (-1, 1):
            for j in range(planks):
                mat = 'char' if j == 0 else trim if j == planks - 1 else wood
                f0, f1 = j / planks, (j + 1) / planks
                # Clinker overlap, a narrow outer bevel and a dark inner face.
                outline = [(f0, -.038), (f0 - .012, .008), (f0 + .005, .014),
                           (f1, -.001), (f1, -.043), (f0, -.038)]
                rows = [[hull(t, q, s, shift) for t in ts] for q, shift in outline]
                _sheet(b, rows, mat, rng.uniform(.69, 1.07),
                       (length, (freeboard - low) * 2.49 / planks), smooth=False, flip=s < 0,
                       uv_origin=(j * .549, j * .236 + s))
                if j == planks - 1:
                    _sheet(b, [[hull(t, q, s, shift) for t in ts]
                               for q, shift in ((f0 + .032, .014), (f0 + .055, .012))],
                           'paint', .67, (length, .02), flip=s < 0)
            rail = [hull(t, 1.015, s, -.01) for t in ts]
            for a, c in zip(rail, rail[1:]):
                b.beam(a, c, .089 if barge else .068, .061 if barge else .052,
                       'oak', bevel=.006, tint=.69)
            # Tarred waterline and a narrow rub strake under the sheer.
            b.rope([hull(t, .318, s, .002) for t in ts], .017, 'char', n=6, tint=.735)
            b.rope([hull(t, .804, s, .014) for t in ts], .018, 'timber', n=6)
            for i in range(ribs):
                t = -.91 + i * 1.77 / (ribs - 1)
                width, height, bottom = dimensions(t)
                q0 = max(.042, (deck - bottom) / (height - bottom))
                a, c = hull(t, q0, s, -.076), hull(t, 1, s, -.069)
                b.beam(a, c, .081 if barge else .056, .072 if barge else .047,
                       'wood', bevel=.004, tint=.798)
                if i % 2 == 0:
                    for j in range(1, planks):
                        x, y, z = hull(t, (j + .378) / planks, s, .008)
                        _spindle(b, (x - s * .017, y, z), (x + s * .009, y, z), .008, n=6)
        _sheet(b, [[hull(t, 0, s) for s in (-1, 1)] for t in ts], 'char',
               .711, (hw * 1.57, length), smooth=False, flip=True)
        _sheet(b, [[hull(-.998, j / planks, s, -.009) for s in (-1, 1)] for j in range(planks + 1)],
               'char', .554, (hw * 1.34, freeboard - low), smooth=False)
        for j in range(planks):
            transom = []
            for q in (j / planks, (j + .942) / planks):
                transom.append([hull(-1, q, s) for s in (-1, 1)])
            mat = 'char' if j < 2 else trim if j == planks - 1 else wood
            _sheet(b, transom, mat, rng.uniform(.684, 1.047),
                   (hw * 1.364, (freeboard - low) / planks), smooth=False,
                   uv_origin=(j * .389, j * .187))
        for sign in (-1, 1):
            x = sign * hw * .453
            b.box((x, -length / 2 - .013, (freeboard + low) * .5 + .12),
                  (.064, .031, freeboard - low + .017), 'iron', bevel=.005, tint=.738)
            for j in range(2, planks):
                z = low + .121 + (j + .457) / planks * (freeboard - low)
                _spindle(b, (x, -length / 2 - .02, z), (x, -length / 2 - .038, z), .011, n=6)
        b.box((0, -length / 2 + .039, .5 * freeboard + .074), (hw * 1.036, .061, freeboard + .361),
              'char', bevel=.005, tint=.65)
        if barge:
            # Rudder stock, two gudgeons and a tiller handle at the stern.
            y = -length / 2 - .079
            b.box((0, y - .056, .084), (.083, .151, .919), 'timber', bevel=.013, tint=.776)
            _spindle(b, (0, y, -.153), (0, y, 1.138), .052, 'wood', n=12)
            for z in (.237, .597):
                b.box((0, y + .045, z), (.297, .118, .066), 'iron', bevel=.007)
                _spindle(b, (0, y, z - .063), (0, y, z + .061), .064, 'iron', n=10)
            b.beam((0, y - .027, 1.107), (-.314, y + 1.031, 1.138),
                   .082, .071, 'oak', bevel=.011, tint=.755)
            _spindle(b, (-.272, y + .896, 1.132), (-.39, y + 1.271, 1.16), .024, 'leather', n=8)
        _sheet(b, [[hull(1, j / planks, s) for s in (-1, 1)] for j in range(planks + 1)],
               'timber', .755, (hw * .22, freeboard - low), smooth=False, flip=True)
        for k in (-1, 1):
            a, c = hull(k, 1.016, -1), hull(k, 1.016, 1)
            b.beam(a, c, .097, .074, 'wood', bevel=.007)
        b.beam((0, length / 2, low + .169), (0, length / 2 + .116, freeboard + .472),
               .105, .097, 'timber', bevel=.008)
        # Sealed inner sole kept above the water surface, with drainage gaps and nail heads.
        deck_length = .972 * length
        count = round(deck_length / (.227 if barge else .178))
        floor_rows = []
        for j in range(count + 1):
            y = -length / 2 + deck_length * j / count
            t = y * 2 / length
            width, height, bottom = dimensions(t)
            z = max(deck, bottom + .036)
            half = width * (.784 + .216 * (z - bottom) / (height - bottom)) - .02
            floor_rows.append([(-half, y, z - .017), (half, y, z - .017)])
            if j == count:
                continue
            half2, _, _ = dimensions(t + deck_length * 2 / (length * count))
            span = deck_length / count
            plank_half = min(half - .015, half2 * .871 - .032)
            b.box((0, y + span / 2, z - .019), (plank_half * 2, span - .006, .038),
                  'wood', bevel=.003, tint=rng.uniform(.615, 1.111))
            for sign in (-1, 1):
                x = sign * (plank_half - .058)
                _spindle(b, (x, y + span / 2, z - .008), (x, y + span / 2, z + .003), .0061, n=5)
        _sheet(b, floor_rows, 'char', smooth=False)
        # Transverse thwarts, with raised landing at the bow and transom.
        seats = [(-.95, 3), (-.675, 1), (.669, 1), (.758, 4)] if barge else [
            (-.94, 3), (-.61, 1), (.269, 1), (.569, 1), (.714, 4)]
        for start, number in seats:
            z = freeboard + .024 if abs(start) > .71 else freeboard - .074
            for i in range(number):
                t = start + i * .368 / length
                width, height, _ = dimensions(t)
                spread = width - .053
                b.box((0, length * t / 2, z), (2 * spread, .178, .055),
                      'oak', bevel=.005, tint=rng.uniform(.621, .818))
                for s in (-1, 1):
                    _spindle(b, (s * (spread - .064), t * length / 2, z - .012),
                             (s * (spread - .064), t * length / 2, z + .03), .008, n=6)
                    if i == 0:
                        b.box((s * (spread - .091), t * length / 2, (z + deck) / 2),
                              (.071, .115, z - deck), 'timber', bevel=.004)
        if barge:
            self.freighter(deck)
        else:
            self.skiff(deck)
        self.mooring(barge)


    def skiff(self, deck):
        b, rng = self.b, self.r
        self.cask((.116, -1.061, deck), .658, .253, -.251)
        self.cask((.263, .295, deck), .296, .173, .371, opened=True, handle=True, wood='oak')
        self.box_crate((-.188, -.244, deck), .608, .426, .316, -.062, 'wood')
        b.box((-.187, -.244, deck + .247), (.554, .372, .066), 'sack', rot=-.062, tint=.613)
        for i in range(4):
            self.fish((-.211, -.39 + .1 * i, deck + .281), .381, .061 * i)
        for i in range(3):
            self.fish((-.39 + .159 * i, -.24, deck + .341), .345, 1.211 + .156 * i)
        self.coil((.137, -2.432, .485), .193, 5, .012)
        self.pottery((-.271, -2.334, .484), .244, .1, rot=.315, kind='jug', mat='pottery')
        self.oar((-.082, 1.003, .409), 2.512, (.072, .07, .183))
        self.oar((.076, 1.051, .416), 2.416, (.071, .091, -.15))
        for sign in (-1, 1):
            x = sign * .716
            _spindle(b, (x, .794, .381), (x, .794, .544), .0134, n=7)
            b.rope([(x, .742, .594), (x, .753, .548), (x, .794, .523),
                    (x, .842, .539), (x, .849, .596)], .0091, 'iron', n=6)
        # Drying seine net stranded over the starboard gunwale.
        def net(u, t):
            y = -1.312 + 1.474 * u + .016 * sin(6 * t + 9 * u)
            if t <= .493:
                x = .501 + .459 * t + .008 * sin(u * 18)
                z = .147 + t * .695 + .018 * cos(u * 15)
            else:
                x = .757 + .019 * cos(u * 15 + 1) + .009 * sin(t * 4)
                z = .482 - (t - .493) * (.601 + .103 * sin(7 * u))
            return x, y, z
        for j in range(21):
            b.rope([net((j + .367 * (i % 2)) / 20, i / 12) for i in range(13)], .0026,
                   'rope', n=4, tint=.579)
        for i in range(13):
            b.rope([net((j + .367 * (i % 2)) / 20, i / 12) for j in range(21)],
                   .0024 if i not in (0, 12) else .0088, 'rope', n=4, tint=.743)
        for j in range(7):
            b.ball(net(.052 + j * .15, 1), (.017, .031, .023), 'oak', n=6, rings=4,
                   tint=rng.uniform(.69, 1.176))

    def cabin(self, deck):
        b, rng = self.b, self.r
        with b.transform((0, -1.689, deck)):
            hw, hd, rise = 1.039, 1.328, 1.77
            b.box((0, 0, .084), (2.038, 2.632, .169), 'timber', bevel=.006)
            b.box((.21, -.566, .766), (.809, .67, 1.22), 'char')
            for side in (-1, 1):
                for j in range(15):
                    x, y = hw * side, 2 * hd * (j - 7) / 15
                    segments = [(.046, rise)]
                    if j in (4, 5, 6, 9, 10, 11):
                        segments = [(.042, .918), (1.455, rise)]
                    for low, high in segments:
                        b.box((x, y, (low + high) / 2),
                              (.038, 2 * hd / 15 - .006, high - low), 'wood',
                              bevel=.003, tint=rng.uniform(.578, .955))
                for j in (-1, 1):
                    x, y = side * hw, .4427 * j
                    b.box((x, y, 1.181), (.016, .531, .559), 'glass', tint=1.146)
                    for k in (-1, 1):
                        b.box((x + side * .017, y + k * .263, 1.181),
                              (.067, .057, .573), 'timber', bevel=.004)
                        b.box((x + side * .03, y, 1.181 + k * .275),
                              (.087, .581, .052), 'shutter', bevel=.004)
                    b.box((x + side * .018, y, 1.181), (.028, .024, .493), 'wood')
                    b.box((x + side * .018, y, 1.181), (.028, .506, .022), 'wood')
                for j in (-1, 0, 1):
                    b.box((side * (hw + .02), j * (hd - .021), .857),
                          (.099, .113, 1.797), 'timber', bevel=.004)
                for z in (.626, 1.627):
                    b.box((side * (hw + .058), 0, z), (.045, 2 * hd + .055, .078),
                          'shutter', bevel=.003, tint=.837)
            for s in (-1, 1):
                y = s * (hd - .009)
                for j in range(12):
                    x = 2 * hw * (j - 5.5) / 12
                    z = rise + .217 * (1 - (x / hw) ** 2)
                    bottom = 1.625 if s > 0 and 3 < j < 8 else .11
                    b.box((x, y, (z + bottom) / 2), (2 * hw / 12 - .004, .038, z - bottom),
                          'wood', bevel=.003, tint=rng.uniform(.637, 1.014))
            for s in (-1, 1):
                b.box((.364 * s, hd + .021, .857), (.084, .063, 1.583), 'timber', bevel=.004)
            # A stern-facing scuttle with overlapping boards and a top-hung shutter.
            b.box((0, -hd - .035, 1.236), (.715, .077, .545), 'timber', bevel=.007)
            b.box((0, -hd - .082, 1.239), (.615, .021, .421), 'glass', bevel=.002)
            for x in (-.146, .146):
                b.box((x, -hd - .096, 1.236), (.026, .021, .452), 'oak', bevel=.003, tint=.661)
                b.beam((x, -hd - .081, 1.037), (x, -hd - .469, 1.32),
                       .025, .028, 'iron', bevel=.003)
            b.box((0, -hd - .096, 1.249), (.651, .025, .025), 'wood', bevel=.003)
            for j in range(4):
                b.box((0, -hd - .106 - .116 * j, 1.513 - .057 * j),
                      (.83, .134, .038), 'shutter', rot=(.452, 0, 0),
                      bevel=.003, tint=.85 + .134 * sin(j * 2.17))
            for z in (.573, 1.697):
                b.box((0, -hd - .018, z), (2.169, .075, .091), 'timber', bevel=.006)
            b.box((0, hd + .022, 1.642), (.836, .067, .085), 'timber', bevel=.005)
            b.box((0, hd + .045, .151), (.842, .166, .089), 'oak', bevel=.005)
            with b.transform((-.348, hd + .04, .183), .65):
                for j in range(5):
                    b.box((.066 + .134 * j, 0, .713), (.131, .048, 1.428),
                          'shutter', bevel=.003, tint=rng.uniform(.699, 1.143))
                for z in (.248, 1.201):
                    b.box((.193, .031, z), (.398, .015, .051), 'iron', bevel=.003)
                _spindle(b, (.596, .003, .721), (.596, .07, .721), .019, 'iron')
                b.ball((.596, .071, .721), .024, 'brass', n=8, rings=5)
            # Cambered tarred roof running out over both end screens.
            for j in range(16):
                x = (j - 7.5) * .148
                z = rise + .251 - .189 * x * x
                b.box((x, 0, z), (.164, 2.906, .053), 'char',
                      rot=(0, atan2(.378 * x, 1), 0), bevel=.005, tint=rng.uniform(.705, 1.112))
            for s in (-1, 1):
                b.rope([(.148 * (j - 8), s * 1.444, rise + .235 - .189 * (.148 * (j - 8)) ** 2)
                        for j in range(17)], .037, 'timber', n=7)
            # The upper flue folds forward on a pinned collar under low bridges.
            x, y = -.582, -.854
            with b.transform((x, y, 2.108)):
                _spindle(b, (0, 0, -.49), (0, 0, -.003), .084, n=16)
                _spindle(b, (0, 0, .003), (0, 0, .648), .084, n=16)
                with b.transform((0, 0, -.121), (0, atan2(.378 * x, 1), 0)):
                    _turn(b, [(.095, -.012), (.192, -.012), (.195, -.005), (.188, .003),
                              (.113, .012), (.095, .023)], 'iron', .603, n=20)
                    for k in range(7):
                        u, v = .165 * cos(k * tau / 7), .165 * sin(k * tau / 7)
                        _spindle(b, (u, v, 0), (u, v, .011), .009, 'rust', n=6, tint=.68)
                _turn(b, [(.115, -.175), (.115, -.083), (.099, -.074), (.097, -.023),
                          (.119, -.021), (.121, -.004), (.079, -.004)], 'rust', .543, n=20)
                _turn(b, [(.08, .003), (.121, .003), (.121, .019), (.1, .023),
                          (.099, .061), (.087, .07)], 'iron', .781, n=20)
                _spindle(b, (0, 0, -.006), (0, 0, .006), .11, 'char', n=16, tint=.391)
                for side in (-1, 1):
                    v = .126 * side
                    for u in (-.047, .047):
                        b.box((u, .102 * side, -.019), (.035, .077, .038),
                              'iron', bevel=.005)
                        _spindle(b, (u - .017, v, 0), (u + .017, v, 0), .021, n=10)
                    b.box((0, .102 * side, .021), (.054, .076, .041), 'iron', bevel=.005)
                    _spindle(b, (-.027, v, 0), (.027, v, 0), .021, n=10)
                    _spindle(b, (-.072, v, 0), (.084, v, 0), .011, 'steel', n=8, tint=.581)
                    _spindle(b, (-.077, v, 0), (-.065, v, 0), .017, 'rust', n=8)
                # Finger ring on the removable aft pin.
                b.rope([(.076, -.146 + .021*cos(a*tau/16), .026*sin(a*tau/16))
                        for a in range(17)], .0041, 'steel', n=5, tint=.588)
            _spindle(b, (x, y, 2.654), (x, y, 2.731), .091, n=12)
            for i in range(3):
                dx, dy = .067 * cos(i * tau / 3), .067 * sin(i * tau / 3)
                _spindle(b, (x + dx, y + dy, 2.696), (x + dx, y + dy, 2.889), .007, n=5)
            b.cyl((x, y, 2.827), (x, y, 2.912), .148, 'iron', n=12, r2=.036)
            b.box((.789, hd + .103, 1.533), (.039, .232, .056), 'timber', bevel=.006)
            self.lantern((.789, hd + .186, 1.449), .331)

    def freighter(self, deck):
        b, rng = self.b, self.r
        self.cabin(deck)
        for i in range(3):
            self.cask((-.724 + i * .719, .228, deck), .894 + .116 * sin(i * 3.67), .327, .659 * i)
        for i in range(3):
            x = -.737 + .742 * i
            self.box_crate((x, 1.031, deck), .694, .714, .636, .018, 'wood', True)
            self.box_crate((x, 1.842, deck), .687, .694, .532, -.017, 'oak', True)
            self.sack((x, 1.117, deck + .654), .649, .295, .51 * i, tint=.732, stripe=None)
            self.sack((x, 1.821, deck + .55), .576, .33, .739 * i, tint=.771, stripe='red')
        for i in range(2):
            self.box_crate((-.467 + .884 * i, 2.79, deck), .835, .801, .596, .013 * i,
                           'wood', sealed=True)
        self.cask((.473, 2.799, deck + .616), .668, .235, .127, opened=True)
        self.box_crate((-.397, 2.839, deck + .614), .645, .642, .478, -.12, 'oak', True)
        self.coil((.083, 4.112, .772), .239, 6, .015)
        self.coil((-.287, -4.76, .773), .204, 5, .013)
        self.cask((.534, -4.069, deck), .673, .279, -.391, opened=True, handle=True)
        self.oar((1.154, -.276, .903), 4.559, (.007, .136, -.009))
        for y in (-2.157, 1.376):
            b.box((1.206, y, .759), (.237, .075, .236), 'timber', bevel=.007)
            for x in (1.081, 1.282):
                _spindle(b, (x, y, .811), (x, y, .987), .016, n=6)
        # Canvas is draped over the irregular cargo and cross-lashed into the deck knees.
        def tarp(u, t):
            y = .632 + t * 1.627 + .021 * sin(12 * u + 2.96 * t)
            x = 2.352 * (u - .5)
            z = 1.516 - .132 * t + .031 * cos(19 * u + .85 * t)
            z -= .412 * (abs(2 * u - 1) ** 11) + .014 * sin(36 * u + 6 * t)
            z -= .171 * abs(2 * t - 1) ** 9
            return x, y, z
        rows = [[tarp(i / 40, j / 20) for i in range(41)] for j in range(21)]
        _sheet(b, rows, 'green', .753, (2.882, 1.937))
        for edge in (rows[0], rows[-1], [row[0] for row in rows], [row[-1] for row in rows]):
            b.rope(edge, .007, 'canvas', n=5, tint=.682)
        for j in (3, 10, 17):
            y = rows[j][0][1]
            pts = [(-1.36, y - .095, .691)] + [(x, q, z + .015) for x, q, z in rows[j]]
            pts.append((1.36, y + .135, .688))
            b.rope(pts, .015, 'rope', n=6, tint=rng.uniform(.657, .874))


    def crane(self, loc):
        """Pier hand winch with timber jib, iron-strapped cheeks, block and crate sling."""
        b = self.b
        with b.transform(loc):
            b.box((0, 0, 1.322), (.211, .214, 2.644), 'timber', bevel=.012)
            b.box((0, 0, .117), (.411, .437, .236), 'wood', bevel=.013)
            b.box((.963, 0, 2.418), (2.283, .178, .196), 'wood', bevel=.009)
            b.beam((.032, 0, .976), (1.44, 0, 2.364), .151, .129,
                   'timber', bevel=.007, tint=.828)
            b.beam((-.449, 0, .017), (.016, 0, 1.044), .09, .109, 'wood', bevel=.006)
            for sign in (-1, 1):
                b.beam((0, sign * .558, .011), (0, sign * .038, .841),
                       .094, .114, 'wood', bevel=.006)
                b.box((.029, sign * .125, 2.404), (.382, .03, .164), 'iron', bevel=.004)
                for x in (-.071, .079):
                    _spindle(b, (x, sign * .101, 2.411), (x, sign * .151, 2.411), .021, n=6)
            for z in (.287, .946, 1.376, 2.192, 2.569):
                b.box((0, 0, z), (.225, .227, .058), 'iron', bevel=.004, tint=.71)
            # The winding drum is carried by a pair of cheeks on the back of the upright.
            for side in (-1, 1):
                y = side * .219
                b.box((-.137, y, 1.218), (.536, .062, .153), 'wood', bevel=.006)
                b.beam((-.048, side * .098, .818), (-.314, y, 1.161),
                       .057, .078, 'timber', bevel=.003)
                _spindle(b, (-.288, side * .163, 1.216), (-.288, side * .196, 1.216),
                         .142, 'oak', n=14)
            _spindle(b, (-.288, -.303, 1.216), (-.288, .311, 1.216), .037, n=8)
            _spindle(b, (-.288, -.181, 1.216), (-.288, .183, 1.216), .089, 'wood', n=14)
            b.rope([(-.288 + .104 * cos(j * tau / 14), -.141 + .282 * j / 140,
                     1.216 + .104 * sin(j * tau / 14)) for j in range(141)], .014, 'rope', n=5)
            b.beam((-.288, -.285, 1.216), (-.458, -.285, 1.056), .036, .042,
                   'iron', bevel=.004)
            _spindle(b, (-.458, -.277, 1.056), (-.458, -.493, 1.056), .022, 'oak', n=8)
            # Lead sheave and iron lifting hook.
            for x in (-.109, 1.849):
                _spindle(b, (x, -.137, 2.518), (x, .151, 2.518), .024, n=8)
                _spindle(b, (x, .089, 2.518), (x, .157, 2.518), .088, 'iron', n=14)
            b.rope([(-.184, .142, 1.211), (-.198, .142, 2.534), (-.159, .142, 2.591),
                    (-.097, .142, 2.612), (1.856, .142, 2.61), (1.901, .142, 2.59),
                    (1.937, .142, 2.547), (1.943, .142, 1.357)], .016, 'rope', n=7, tint=.712)
            with b.transform((1.943, .142, 0)):
                b.box((0, 0, 1.286), (.136, .081, .206), 'timber', bevel=.02)
                _spindle(b, (0, -.055, 1.295), (0, .055, 1.295), .021, n=8)
                b.rope([(0, 0, 1.198), (0, 0, 1.127), (-.038, 0, 1.106),
                        (-.039, 0, 1.074), (-.013, 0, 1.054), (.034, 0, 1.062),
                        (.049, 0, 1.094)], .013, 'iron', n=6)
                self.box_crate((0, 0, .12), .617, .583, .458, .0, 'wood', True)
                for side in (-1, 1):
                    x = .243 * side
                    b.rope([(0, 0, 1.073), (x, -.311, .601), (x, -.323, .117),
                            (x, -.269, .101), (x, .278, .101), (x, .318, .118),
                            (x, .31, .608), (0, 0, 1.073)], .014, 'rope', n=6)

    def pier(self):
        b, rng = self.b, self.r
        deck = -.95
        # Cross-heads and piles continue below water. Avoid both mooring positions.
        for x in (.221, 1.359, 2.788):
            for y in (-2.691, -.969, .969, 2.691):
                top = deck + .422 if abs(y) > 2.1 else deck + .202
                if x < 1.41 and abs(y) < 1.5:
                    top = deck - .19
                self.pile(x, y, top, -4.371, -1.65, r=.1)
                if x > 1.4:
                    b.beam((x - .57, y, deck - .172), (x, y, deck - .906),
                           .094, .111, 'timber', bevel=.005)
            b.box((x, 0, deck - .136), (.163, 5.771, .179), 'timber', bevel=.008)
        for y in (-2.69, -.97, 0, .97, 2.69):
            b.box((1.516, y, deck - .261), (2.937, .16, .176), 'timber', bevel=.009)
        for i in range(29):
            y = (i - 14) * .197
            start = 1.259 if abs(y) < .939 else .016
            end = 2.964 + rng.uniform(-.018, .017)
            b.box(((start + end) / 2, y, deck - .035 + rng.uniform(-.0027, .001)),
                  (end - start, .188 + rng.uniform(-.004, .004), .069), 'wood',
                  bevel=.005, tint=rng.uniform(.591, .971))
            for x in ((1.359, 2.788) if start > .4 else (.221, 1.359, 2.788)):
                for side in (-1, 1):
                    _spindle(b, (x, y + side * .051, deck - .014),
                             (x, y + side * .051, deck + .003), .008, n=6)
        # Timber stairs descend six equal risers from the quay.
        for j in range(6):
            z = deck * (j + 1) / 6
            x = .211 * (j + .5)
            b.box((x, 0, z - .034), (.236, 1.779, .068), 'oak', bevel=.005,
                  tint=rng.uniform(.654, .871))
            for side in (-1, 1):
                _spindle(b, (x, side * .726, z - .006), (x, side * .726, z + .004),
                         .009, n=7)
        for side in (-1, 1):
            y = .911 * side
            b.beam((.012, y * .788, -.154), (1.248, y * .788, deck - .164),
                   .141, .146, 'timber', bevel=.005)
            b.box((.081, y, .223), (.111, .111, 1.313), 'wood', bevel=.006)
            b.box((1.188, y, deck + .347), (.097, .097, 1.134), 'wood', bevel=.005)
            b.beam((.016, y, .796), (1.244, y, -.104), .093, .081,
                   'wood', bevel=.008, tint=.779)
            b.rope([(.079, y, .349), (.571, y, -.079), (1.187, y, -.482)],
                   .019, 'rope', n=7, tint=.751)
        self.crane((.704, 2.011, deck))
        self.box_crate((.658, -1.844, deck), .764, .766, .623, -.04, 'wood', True)
        self.box_crate((.672, -1.817, deck + .641), .729, .644, .504, .098, 'oak', True)
        self.sack((.324, -1.193, deck), .612, .224, .091, tint=.687)
        self.cask((1.261, -2.481, deck), .961, .36, .615)
        self.cask((1.683, -1.773, deck), .809, .313, -.648, wood='timber')
        self.cask((2.131, -2.423, deck), .782, .316, -.228)
        self.coil((2.456, -1.667, deck), .252, 6, .0144)
        b.rope([(2.703, -1.629, deck + .012), (2.79, -1.436, deck + .015),
                (2.653, -1.276, deck + .017), (2.496, -1.349, deck + .017),
                (2.289, -1.416, deck + .016), (2.174, -1.511, deck + .013)],
               .0144, 'rope', n=6, tint=.711)
        self.sack((1.602, 1.58, deck), .592, .222, -.383, tint=.689, stripe=None)
        self.sack((1.68, 2.168, deck), .711, .291, .384, tint=.873, stripe='red')
        self.cask((1.691, 2.621, deck), .341, .178, .422, True, True)
        self.coil((2.331, 1.459, deck), .168, 4, .012)
        # Rope-backed fenders scuffed by landing craft.
        for y in (-1.546, 1.451):
            b.box((2.941, y, deck - .356), (.116, .204, .714), 'timber', bevel=.017)
            for z in (deck - .105, deck - .493):
                b.box((2.949, y, z), (.114, .216, .047), 'iron', bevel=.004)


    def fountain_course(self, profile, mat, split=1, tint=1.0):
        """Individual mitred stones, with a recessed mortar bed between adjacent blocks."""
        b, rng = self.b, self.r
        facet = sqrt(2) - 1
        for side in range(8):
            with b.transform(rot=side * pi / 4):
                for i in range(split):
                    u0, u1 = 2 * i / split - 1, 2 * (i + 1) / split - 1
                    rows = [[(x, x * facet * u0 + .003, z), (x, x * facet * u1 - .003, z)]
                            for x, z in profile]
                    variation = _dim(tint, rng.uniform(.866, 1.147))
                    _sheet(b, rows + [rows[0]], mat, variation, smooth=False)
                    b.face([row[0] for row in rows], mat, tint=variation)
                    b.face([row[1] for row in rows[::-1]], mat, tint=variation)

    def rosette(self, loc, radius, petals=8, mat='copper', heart='brass', tint=1.0):
        """Embossed quatrefoil or radial rosette on a vertical face normal to +X."""
        b = self.b
        with b.transform(loc, 0, radius):
            _spindle(b, (-.119, 0, 0), (.073, 0, 0), .964, mat, n=16, tint=tint * .637)
            b.rope([(.073, .946 * cos(tau * i / 20), .946 * sin(tau * i / 20)) for i in range(21)],
                   .061, mat, n=5, tint=tint)
            for i in range(petals):
                with b.transform(rot=(tau * i / petals, 0, 0)):
                    rows = []
                    for t in (0, .286, .651, .882, 1):
                        half = (.118 + .866 * sin(t * pi)) * 1.67 / petals
                        y = .116 + .767 * t
                        rows.append([(.065, y, -half), (.223 + .083 * sin(t * pi), y, .026),
                                     (.069, y, half)])
                    _sheet(b, rows, mat, tint * (.936 + .081 * cos(i * 3.2)), flip=True)
            b.ball((.186, 0, 0), (.146, .218, .218), heart, n=10, rings=6, tint=tint)

    def fountain_panels(self):
        b, rng = self.b, self.r
        for side in range(8):
            angle = side * pi / 4
            with b.transform(rot=angle):
                # Beaded border and raised interlacing stems in the recessed field.
                x = 1.903
                for sign in (-1, 1):
                    b.box((x, sign * .687, .549), (.055, .052, .411), 'sandstone',
                          bevel=.012, tint=.668)
                    b.box((x, 0, .549 + sign * .182), (.041, 1.381, .04),
                          'sandstone', bevel=.009, tint=.72)
                self.rosette((x + .004, 0, .549), .147,
                             6 if side % 2 == 0 else 8, 'sandstone', 'stone', .756)
                for sign in (-1, 1):
                    for braid in (-1, 1):
                        stem = []
                        for j in range(23):
                            t = j / 22
                            y = (.139 + .507 * t) * sign
                            depth = x + .014 + .014 * braid * sin(2 * pi * t)
                            z = .549 + .104 * braid * cos(2 * pi * t)
                            stem.append((depth, y, z))
                        b.rope(stem, .0174, 'sandstone', n=5, tint=.672)
                    b.ball((x + .016, .393 * sign, .549), (.038, .071, .064),
                           'stone', n=9, rings=6, tint=.744)
                    for s in (-1, 1):
                        b.ball((x + .008, .629 * sign, .549 + s * .11),
                               (.027, .043, .066), 'sandstone', n=8, rings=5, tint=.693,
                               rot=(s * sign * .728, 0, 0))
            with b.transform(rot=angle + pi / 8):
                # Corner clamps bind the eight slabs, mottled growth gathers in the joints.
                b.box((2.058, 0, .559), (.056, .089, .479), 'granite', bevel=.011, tint=.93)
                for z in (.387, .717):
                    b.box((2.086, 0, z), (.025, .157, .056), 'copper', bevel=.009, tint=.746)
                    for y in (-.045, .045):
                        _spindle(b, (2.095, y, z), (2.107, y, z), .014, 'brass', n=7, tint=.612)
            with b.transform(rot=angle):
                if side not in (2, 5):
                    u = rng.uniform(-.601, .412)
                    for j in range(7):
                        y = u + j * .036 + rng.uniform(-.007, .012)
                        x = 1.967 + rng.uniform(-.009, .014)
                        b.ball((x, y, .159), (rng.uniform(.022, .048), rng.uniform(.027, .069),
                                              rng.uniform(.009, .035)),
                               'lichen', n=6, rings=4, tint=rng.uniform(.436, .772))
                    for i in range(4):
                        y = u + .056 * i
                        self.leaf((2.011, y, .165), rng.uniform(.068, .115), .036,
                                  (0, -.704, rng.uniform(-1, 1)), .627, .063)
                if side in (1, 3, 4, 7):
                    x, y = 1.947, .681
                    pts = [(x, y, .763), (x, y - .023, .692), (x, y - .011, .599),
                           (x, y - .036, .523), (x, y - .013, .452), (x, y - .048, .383)]
                    b.rope(pts, .0032, 'leaf', n=4, tint=.483)
                    for i, p in enumerate(pts):
                        self.leaf(p, rng.uniform(.041, .077), .039,
                                  (1.109, .19 + .34 * sin(i), pi / 2 if i % 2 else -pi / 2),
                                  rng.uniform(.451, .765), .043)

    def fountain_pillar(self):
        b = self.b
        with b.transform(rot=pi / 8):
            _turn(b, [(.621, .172), (.626, .671), (.629, .74), (.597, .773), (.594, .817),
                      (.573, .851), (.553, .882), (.553, 1.022), (.574, 1.033), (.583, 1.072),
                      (.557, 1.111), (.483, 1.137), (.435, 1.187), (.418, 1.271)],
                  'stone', .759, n=8, smooth=False, caps=True)
            _turn(b, [(.467, 1.163), (.464, 1.209), (.447, 1.233), (.413, 1.26),
                      (.398, 1.291), (.398, 1.918), (.416, 1.948), (.459, 1.996),
                      (.46, 2.028), (.396, 2.069)], 'copper', .594, n=8, smooth=False, caps=True)
            for z in (1.214, 1.973):
                _strap(b, .466, z, .031, 'brass', .568, n=8, thickness=.038)
            _turn(b, [(.392, 2.054), (.385, 2.094), (.326, 2.127), (.301, 2.173),
                      (.297, 2.232), (.227, 3.021), (.242, 3.058), (.317, 3.118),
                      (.333, 3.19), (.377, 3.227), (.377, 3.281), (.342, 3.305)],
                  'copper', .697, n=8, smooth=False, caps=True)
            _strap(b, .386, 3.273, .029, 'brass', .642, n=8, thickness=.029)
            _turn(b, [(.339, 3.293), (.302, 3.334), (.251, 3.409), (.221, 3.538),
                      (.191, 3.639), (.108, 3.789), (.061, 4.087)],
                  'copper', .766, n=8, smooth=False, caps=True)
        for i in range(8):
            with b.transform(rot=i * pi / 4):
                for j in (-1, 1):
                    b.beam((.267, .085 * j, 2.199), (.208, .063 * j, 3.043),
                           .029, .031, 'copper', bevel=.005, tint=.838)
                b.rope([(.264, 0, 2.23), (.254, -.062, 2.411), (.244, -.067, 2.713),
                        (.221, 0, 2.987), (.244, .067, 2.713), (.254, .062, 2.411), (.264, 0, 2.23)],
                       .0127, 'brass', n=6, tint=.593)
                self.rosette((.249, 0, 2.546), .067, 5, 'copper', 'brass', .774)
                # Cast acanthus brackets carry the projecting cornice.
                b.rope([(.222, 0, 2.932), (.289, 0, 3.041), (.358, 0, 3.092), (.369, 0, 3.146),
                        (.337, 0, 3.19), (.302, 0, 3.149), (.322, 0, 3.129)],
                       .026, 'copper', n=7, tint=.769)
                b.rope([(.332, 0, 3.297), (.281, 0, 3.371), (.239, 0, 3.431), (.202, 0, 3.546),
                        (.175, 0, 3.652), (.093, 0, 3.807), (.052, 0, 4.087)],
                       .014, 'brass', n=6, tint=.552)
                if i % 2:
                    self.rosette((.377, 0, 1.617), .124, 8, 'copper', 'brass', .871)
                    _spindle(b, (.302, 0, 3.266), (.302, 0, 3.501), .027, 'copper', n=8)
                    b.cyl((.302, 0, 3.41), (.302, 0, 3.629), .05, 'brass', n=8, r2=.005, tint=.508)
        _turn(b, [(.078, 4.024), (.079, 4.081), (.056, 4.106), (.041, 4.148),
                  (.028, 4.189), (.024, 4.61), (.036, 4.632), (.007, 4.82)],
              'brass', .715, n=12, caps=True)
        b.ball((0, 0, 4.201), .105, 'brass', n=16, rings=8, tint=.773)
        b.ball((0, 0, 4.631), .048, 'gold', n=12, rings=6, tint=.827)
        # Wrought wind vane with two pierced pennons, an arrow head and curled braces.
        with b.transform((0, 0, 4.443), -.071):
            _spindle(b, (-.694, 0, 0), (.628, 0, 0), .015, 'iron', n=8)
            for y in (-.006, .006):
                b.face([(-.765, y, 0), (-.467, y, -.116), (-.543, y, 0), (-.467, y, .116)],
                       'brass', tint=.795)
                for sign in (-1, 1):
                    b.face([(.226, y, 0), (.349, y, sign * .117), (.68, y, sign * .146),
                            (.566, y, .042 * sign), (.641, y, 0)], 'copper', tint=.746)
            for sign in (-1, 1):
                b.rope([(.11, 0, 0), (.173, 0, .061 * sign), (.251, 0, .057 * sign),
                        (.274, 0, .016 * sign)], .011, 'iron', n=5)
            b.rope([(.288 + .089 * cos(i * tau / 14), 0, .092 * sin(i * tau / 14))
                    for i in range(15)], .012, 'brass', n=6)

    def fountain_spout(self, distance, level):
        b, rng = self.b, self.r
        z0, x0 = 1.618, .781
        self.rosette((.371, 0, z0), .205, 10, 'brass', 'copper', .719)
        with b.transform((.39, 0, z0), (0, pi / 2, 0)):
            _turn(b, [(.119, .025), (.107, .074), (.072, .098), (.065, .197),
                      (.058, .284), (.074, .314), (.069, .344), (.043, .355),
                      (.038, .396), (.028, .398), (.028, .358)],
                  'copper', .658, n=18)
            for radius, z in ((.103, .074), (.073, .133), (.074, .315), (.042, .388)):
                _strap(b, radius + .002, z, .019, 'brass', .811, n=18, thickness=.009)
        for side in (-1, 1):
            b.rope([(.377, .047 * side, 1.308), (.394, .052 * side, 1.353),
                    (.482, .053 * side, 1.369), (.565, .052 * side, 1.412),
                    (.656, .041 * side, 1.526), (.656, .03 * side, 1.596)],
                   .0156, 'brass', n=6, tint=.558)
            b.rope([(.558, .053 * side, 1.413), (.582, .053 * side, 1.48),
                    (.527, .057 * side, 1.518), (.488, .055 * side, 1.491),
                    (.507, .051 * side, 1.454)], .011, 'copper', n=6)
        # Ballistic stream narrows as it accelerates. Its local transverse ring
        # is perpendicular to the tangent, including at the body of the nozzle.
        dx, fall = distance - x0, z0 - level
        rows = []
        phase = rng.uniform(0, tau)
        for j in range(36):
            t = 1.021 * j / 35
            dz = -2 * fall * t
            speed = hypot(dx, dz)
            x = x0 + t * dx
            y = .0061 * sin(12 * t + phase) * t
            z = z0 - fall * t * t
            r = .0246 * sqrt(dx / speed) * (1 + .094 * t * sin(35 * t + phase))
            row = []
            for i in range(11):
                a = tau * i / 10
                radius = r * (1 + .122 * t * sin(22 * t + 4 * a + phase))
                row.append((x - radius * dz / speed * sin(a), y + radius * cos(a),
                            z + radius * dx / speed * sin(a)))
            rows.append(row)
        _sheet(b, rows, 'water')
        b.face(rows[0][:-1][::-1], 'water')
        b.face(rows[-1][:-1], 'water')
        # A horizontal stream under gravity. The release point sweeps down
        # the lower third and detached beads accelerate into the impact ring.
        import hydraulics
        flight_time=sqrt(2*fall/9.81)
        for i in range(27):
            t = rng.uniform(.634, .992)
            radius = rng.uniform(.0029, .0075)
            x = x0 + t * dx + rng.uniform(-.03, .027)
            y = rng.uniform(-.034, .034)
            z = z0 - fall * t * t + rng.uniform(-.014, .014)
            start=len(b.verts)
            b.ball((x, y, z), (radius, radius, radius * rng.uniform(1.3, 2.57)),
                   'water', n=5, rings=3, rot=(.07, -.371, 0))
            split=.41+.283*(t-.634)/.358
            p=(x0+split*dx+.49*(x-x0-t*dx),y*.378,z0-fall*split*split)
            vel=(dx/flight_time+(x-x0-t*dx)*4.641,y*4.94,-9.81*flight_time*split)
            hydraulics._flight(b,start,p,vel,radius,(1-split)*flight_time,phase*.277+i*.6187+t)
        for i in range(31):
            a, r = rng.uniform(0, tau), rng.uniform(.035, .166)
            radius = rng.uniform(.0026, .0094)
            x, y = distance + r * cos(a), r * sin(a)
            z = level + rng.uniform(.007, .099) * (1 - r * 2.31)
            start=len(b.verts)
            b.ball((x, y, z), (radius, radius, radius * rng.uniform(1.019, 2.33)),
                   'water', n=5, rings=3, rot=(.304, .236, a))
            vz=sqrt(19.62*(z-level))
            duration=vz*2/9.81
            p=(distance+.09*r*cos(a),.09*r*sin(a),level-.004)
            v=(r*cos(a)/duration,r*sin(a)/duration,vz)
            hydraulics._flight(b,start,p,v,radius,duration,phase*.509+a/tau+i*.38196)
        for i in range(9):
            a = i * tau / 9 + rng.uniform(-.097, .12)
            pts = []
            for j in range(6):
                t = j / 5
                r = .011 + t * .111
                z = level - .012 + sin(pi * t) * (.022 + .039 * abs(cos(i * 7.43))) + .016 * t
                pts.append((distance + r * cos(a), r * sin(a), z))
            b.rope(pts, .0059, 'water', n=5)

    def fountain_pool(self, impacts, level):
        b = self.b
        # Octagon clipped from a regular surface grid, then closed below the
        # stone bed so the transmissive water has one consistent boundary.
        n = 114
        apothem = 1.713
        points, faces = [], []
        for j in range(n + 1):
            y = apothem * (j * 2 / n - 1)
            half = min(apothem, apothem * sqrt(2) - abs(y))
            for i in range(n + 1):
                x = half * (i * 2 / n - 1)
                z = level + .0023 * sin(11 * x + 6 * y) * sin(16 * y - 4 * x)
                for k, (x0, y0) in enumerate(impacts):
                    r = hypot(x - x0, y - y0)
                    z += .015 * exp(-r * 3.35) * sin(r * 53 - .768 * k)
                    z -= .019 * exp(-r * r * 342)
                points.append((x, y, z))
                if i and j:
                    idx = j * (n + 1) + i
                    faces.append((idx - n - 2, idx - n - 1, idx, idx - 1))
        edge = list(range(n)) + [j * (n + 1) + n for j in range(n)]
        edge += [n * (n + 1) + n - i for i in range(n)] + [j * (n + 1) for j in range(n, 0, -1)]
        count = len(points)
        points.extend((points[p][0], points[p][1], .207) for p in edge)
        for j, idx in enumerate(edge):
            k = (j + 1) % len(edge)
            faces.append((idx, count + j, count + k, edge[k]))
        faces.append(tuple(range(len(points) - 1, count - 1, -1)))
        b.mesh(points, faces, 'water', smooth=True)

    def fountain(self):
        b = self.b
        # Base plinth and wet, darker lining behind the eight sandstone panels.
        with b.transform(rot=pi / 8):
            b.cyl((0, 0, -.026), (0, 0, .134), 2.349, 'granite', n=8, r2=2.337, tint=.717)
            b.cyl((0, 0, .126), (0, 0, .218), 2.091, 'moss', n=8, tint=.631)
            _turn(b, [(1.864, .161), (2.041, .164), (2.029, .892), (1.864, .892), (1.864, .161)],
                  'granite', .63, n=8, smooth=False)
        self.fountain_course([(2.088, -.024), (2.185, -.024), (2.19, .101), (2.17, .143),
                              (2.153, .151), (1.964, .151), (1.941, .102), (1.941, .018)],
                             'granite', split=3, tint=.99)
        self.fountain_course([(1.701, .142), (1.981, .142), (1.99, .209), (1.974, .228),
                              (1.943, .245), (1.92, .298), (1.918, .323), (1.711, .323)],
                             'stone', split=2, tint=.641)
        self.fountain_course([(1.708, .316), (1.896, .316), (1.912, .329), (1.902, .356),
                              (1.895, .368), (1.895, .742), (1.91, .762), (1.913, .788),
                              (1.704, .788)], 'stone', tint=.881)
        self.fountain_course([(1.683, .775), (1.916, .775), (1.926, .804), (1.954, .817),
                              (1.962, .858), (1.969, .911), (1.945, .941), (1.69, .941),
                              (1.666, .924), (1.662, .833)], 'sandstone', split=2, tint=.794)
        self.fountain_panels()
        self.fountain_pillar()
        impacts, level = [], .798
        for i in range(4):
            angle = pi / 2 * i
            distance = 1.346 + .051 * sin(1.964 * i)
            impacts.append((distance * cos(angle), distance * sin(angle)))
            with b.transform(rot=angle):
                self.fountain_spout(distance, level)
                if i % 2 == 0:
                    for side in (-1, 1):
                        # Water carriers set their pails across the paired iron rails.
                        y = .175 * side
                        b.box((1.121, y, .972), (1.408, .032, .039), 'iron', bevel=.005)
                        b.box((1.773, y, .952), (.102, .086, .031), 'copper', bevel=.006)
                        _spindle(b, (1.773, y, .931), (1.773, y, 1.011), .012, n=6)
                        b.box((.509, y, .977), (.056, .113, .133), 'copper', bevel=.009)
        self.fountain_pool(impacts, level)

def asset(kind, seed=0):
    """Build a reusable batch at its placement pivot. See the city plan for orientation."""
    model = Workshop(seed)
    if kind in ('fruit', 'baker', 'fish', 'cloth'):
        model.market(kind)
    elif kind in ('cart', 'wagon'):
        model.wagon(covered=kind == 'wagon')
    elif kind in ('boat', 'barge'):
        model.boat(barge=kind == 'barge')
    elif kind == 'pier':
        model.pier()
    elif kind == 'fountain':
        model.fountain()
    elif kind == 'laundry':
        model.laundry()
    else:
        model.small_goods(kind)
    label='Workshop · ' + kind.title() + ' · ' + str(seed)
    if kind=='fountain':
        import hydraulics
        return hydraulics.register(model.b,label)
    return model.b.data(label)
