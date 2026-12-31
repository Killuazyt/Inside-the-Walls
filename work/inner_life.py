"""Workshop and street furniture of the Rose and Sina districts, in metres."""

from math import atan2, cos, exp, hypot, pi, sin, sqrt, tau

from life import Workshop, _circle, _dim, _sheet, _spindle, _strap, _turn


SURFACE_FLAMES=True

def asset(kind, seed=0):
    if kind not in ('forge', 'freight', 'stores', 'carriage', 'coffee', 'flowers', 'boulevard'):
        raise ValueError('Unknown inner district furnishing: ' + kind)
    model = InnerWorkshop(seed)
    getattr(model, kind)()
    return model.b.data('Inner streets · ' + kind.title() + ' · ' + str(seed))


def _loop(b, loc, rx, ry, radius, mat='iron', rot=0., tint=1., n=20, sides=6):
    with b.transform(loc, rot):
        b.rope([(rx * cos(i * tau / n), ry * sin(i * tau / n), 0)
                for i in range(n + 1)], radius, mat, n=sides, tint=tint)


def _rounded(points, iterations=2):
    """Cut sharp corners in hand-bent rods, leaving both end fittings intact."""
    for _ in range(iterations):
        next_points = [points[0]]
        for a, c in zip(points, points[1:]):
            for t in (.25, .75):
                next_points.append(tuple(u + t * (v - u) for u, v in zip(a, c)))
        points = next_points + [points[-1]]
    return points


def _rectangular_hull(b, profile, mat, tint=1., bevel=.036, close=True, smooth=False):
    """A sequence of chamfered rectangular cross sections (rx, ry, z, y-offset)."""
    rows = []
    for x, y, z, shift in profile:
        k = min(bevel, .73 * min(x, y))
        rim = [(x, y-k), (x-k, y), (-x+k, y), (-x, y-k), (-x, -y+k),
               (-x+k, -y), (x-k, -y), (x, -y+k), (x, y-k)]
        rows.append([(u, v + shift, z) for u, v in rim])
    _sheet(b, rows, mat, tint, smooth=smooth)
    if close:
        b.face(rows[0][:-1][::-1], mat, tint=tint)
        b.face(rows[-1][:-1], mat, tint=tint)


def _link_line(b, a, c, sag=.036, wire=.0042, mat='iron'):
    """Short, interlocked links following a quadratic catenary between two hooks."""
    dx, dy, dz = [v - u for u, v in zip(a, c)]
    count = max(2, round(hypot(dx, dy, dz) / (wire * 8.23)))
    heading = atan2(dy, dx)
    horizontal = hypot(dx, dy)
    for i in range(count):
        t = (i + .5) / count
        x = a[0] + t * dx
        y = a[1] + t * dy
        z = a[2] + t * dz - 4 * t * (1 - t) * sag
        pitch = -atan2(dz - 4 * (1 - 2 * t) * sag, horizontal)
        _loop(b, (x, y, z), wire * 5.19, wire * 2.864, wire, mat,
              (pi * .5 * (i % 2), pitch, heading), .839, n=10, sides=4)


class InnerWorkshop(Workshop):
    def table_lamp(self, loc, scale=1., on=True):
        """A six-light lantern with glazed panels and a visible oil mantle."""
        b = self.b
        with b.transform(loc, 0, scale):
            _turn(b, [(.105, -.403), (.134, -.368), (.126, -.349), (.149, -.31),
                      (.202, -.283), (.208, -.264), (.209, -.244), (.184, -.229)],
                  'iron', .767, n=12, caps=True)
            _strap(b, .209, -.253, .015, 'brass', .721, n=12)
            _turn(b, [(.099, -.239), (.112, -.206), (.098, -.181), (.054, -.163),
                      (.052, -.11), (.067, -.098), (.069, -.081), (.055, -.073)],
                  'brass', .644, n=14, caps=True)
            _spindle(b, (0, 0, -.092), (0, 0, -.029), .031, 'black', n=10)
            if on:
                b.ball((0, 0, .025), (.053, .053, .094), 'light', n=14, rings=7, tint=.858)
                b.ball((.003, 0, .063), (.0231, .023, .087), 'flame', n=9, rings=5,
                       tint=(.611, .517, .288), rot=(.0, -.088, 0))
            for i in range(6):
                with b.transform(rot=tau * i / 6):
                    x0, x1 = .161, .222
                    y0, y1 = .093, .128
                    b.face([(x0, -y0, -.238), (x0, y0, -.238), (x1, y1, .246),
                            (x1, -y1, .246)], 'clear')
                    b.beam((x0, -y0, -.241), (x1, -y1, .266), .023, .023, 'iron', bevel=.003)
                    b.rope([(x1 - .011, -.119, .145), (x1 - .009, -.094, .187),
                            (x1, -.048, .201), (x1, .048, .201), (x1 - .009, .094, .187),
                            (x1 - .011, .119, .145)], .0058, 'brass', n=5, tint=.615)
                    b.box((x1, 0, .239), (.026, .283, .019), 'iron', bevel=.003)
                    b.box((x0, 0, -.239), (.023, .201, .022), 'iron', bevel=.003)
            _turn(b, [(.266, .234), (.295, .246), (.293, .279), (.269, .295),
                      (.186, .359), (.118, .395), (.102, .416)],
                  'iron', .797, n=6, smooth=False, caps=True)
            _strap(b, .298, .251, .011, 'brass', .612, n=6, thickness=.013)
            _turn(b, [(.084, .394), (.097, .423), (.084, .441), (.077, .495),
                      (.105, .503), (.097, .527), (.037, .557)],
                  'copper', .588, n=12, caps=True)
            for i in range(8):
                a = i * pi / 4
                b.box((.078 * cos(a), .078 * sin(a), .466), (.013, .024, .038),
                      'black', rot=a, bevel=.003)
            b.ball((0, 0, .572), .041, 'brass', n=10, rings=6, tint=.785)
            b.cyl((0, 0, .58), (0, 0, .679), .024, 'iron', n=8, r2=.002)

    def boulevard(self):
        b = self.b
        with b.transform(rot=pi / 8):
            _turn(b, [(.266, -.011), (.321, .027), (.315, .102), (.29, .123),
                      (.251, .142), (.247, .197)], 'granite', .846, n=8, smooth=False, caps=True)
            _turn(b, [(.211, .176), (.241, .201), (.239, .252), (.216, .264),
                      (.208, .292), (.192, .328), (.176, .383), (.165, .705),
                      (.164, .821), (.192, .854), (.193, .881), (.154, .898),
                      (.124, .947), (.119, .991)], 'iron', .793, n=8, smooth=False, caps=True)
            _strap(b, .195, .87, .019, 'brass', .732, n=8)
        _turn(b, [(.122, .918), (.132, .977), (.138, 1.012), (.109, 1.048),
                  (.096, 1.098), (.102, 1.176), (.096, 1.217), (.094, 1.341),
                  (.073, 2.626), (.084, 2.669), (.088, 2.692), (.071, 2.718),
                  (.069, 3.038), (.089, 3.074), (.088, 3.116), (.113, 3.182),
                  (.136, 3.233), (.132, 3.286), (.109, 3.317)],
              'iron', .661, n=24, caps=True)
        for r, z in ((.133, .99), (.105, 1.183), (.089, 2.683), (.093, 3.102), (.138, 3.259)):
            _strap(b, r, z, .018, 'brass', .741, n=16)
        for i in range(12):
            a = tau * i / 12
            _spindle(b, (.095 * cos(a), .095 * sin(a), 1.251),
                     (.074 * cos(a), .074 * sin(a), 2.633), .0071, 'iron', n=5, tint=.882)
        for i in range(8):
            with b.transform(rot=pi * i / 4):
                b.rope([(.178, 0, .34), (.162, -.038, .526), (.161, -.039, .721),
                        (.159, 0, .824), (.161, .039, .721), (.162, .038, .526), (.178, 0, .34)],
                       .011, 'iron', n=5)
                b.ball((.164, 0, .62), (.016, .026, .051), 'copper', n=7, rings=4, tint=.579)
                _spindle(b, (.214, 0, .192), (.214, 0, .242), .017, 'iron', n=6)
                b.rope(_rounded([(.074, 0, 2.813), (.133, 0, 2.988), (.226, 0, 3.037),
                                 (.253, 0, 3.151), (.189, 0, 3.184), (.145, 0, 3.121),
                                 (.192, 0, 3.081)], 1), .018, 'iron', n=6, tint=.749)
                b.rope([(.181, 0, 3.151), (.148, 0, 3.211), (.098, 0, 3.263)],
                       .016, 'iron', n=6)
                if i % 2 == 0:
                    b.ball((.196, 0, 3.087), .024, 'brass', n=8, rings=4, tint=.627)
        self.table_lamp((0, 0, 3.69))

    def cog(self, loc, radius=.134, rot=0, spokes=6, material='iron'):
        b = self.b
        with b.transform(loc, rot, radius):
            _strap(b, .91, 0, .186, material, .677, n=24, thickness=.142)
            count = 24 if radius > .112 else 16
            for j in range(count):
                a = tau * j / count
                b.box((.933 * cos(a), .933 * sin(a), 0), (.142, .116, .155),
                      material, rot=a, tint=.697 + .118 * sin(1.49 * j))
            _spindle(b, (0, 0, -.141), (0, 0, .141), .255, material, n=12, tint=.814)
            _spindle(b, (0, 0, .138), (0, 0, .147), .128, 'black', n=9)
            for j in range(spokes):
                a = tau * j / spokes
                b.beam((.192 * cos(a), .192 * sin(a), 0), (.835 * cos(a), .835 * sin(a), 0),
                       .11, .105, material, bevel=.018)

    def gas_flask(self, loc, length=.683, radius=.088, rot=0., tint=.762):
        b = self.b
        with b.transform(loc, rot, (radius, radius, length)):
            _turn(b, [(.337, 0), (.697, .009), (.902, .025), (.992, .063), (1, .107),
                      (1, .804), (.983, .863), (.856, .9), (.502, .926), (.346, .935)],
                  'steel', tint, n=14, caps=True)
            for z in (.113, .741, .799):
                _strap(b, 1.038, z, .021, 'iron', .8, n=14, thickness=.072)
            _spindle(b, (0, 0, .926), (0, 0, .986), .326, 'iron', n=10)
            _spindle(b, (0, 0, .974), (0, 0, 1.012), .239, 'brass', n=8)
            b.box((.044, 0, .968), (.881, .203, .027), 'brass', bevel=.008)

    def tackle_box(self, loc, size=(.739, .451, .332), rot=0., finish='shutter'):
        b = self.b
        w, d, h = size
        with b.transform(loc, rot):
            b.box((0, 0, .397 * h), (w, d, .793 * h), finish, bevel=.014, tint=.723)
            b.box((0, 0, .9 * h), (w + .012, d + .014, .19 * h), finish, bevel=.009, tint=.958)
            for sign in (-1, 1):
                x = sign * w * .374
                b.box((x, 0, .502 * h), (.047, d + .026, h + .008), 'iron', bevel=.005)
                for k in (-1, 1):
                    for z in (.182, .66, .904):
                        _spindle(b, (x, k * (d * .5 + .007), h * z),
                                 (x, k * (d * .5 + .017), h * z), .0074, 'steel', n=6, tint=.557)
                x = sign * w / 2
                b.box((x, 0, .538 * h), (.017, .135, .062), 'iron', bevel=.004)
                b.rope([(x, -.051, .571 * h), (x + .027 * sign, -.067, .517 * h),
                        (x + .038 * sign, -.059, .372 * h), (x + .038 * sign, .059, .372 * h),
                        (x + .027 * sign, .067, .517 * h), (x, .051, .571 * h)],
                       .009, 'iron', n=6)
            b.box((0, -d / 2 - .011, .747 * h), (.085, .013, .104), 'brass', bevel=.004, tint=.68)
            _loop(b, (0, -d / 2 - .026, .724 * h), .016, .022, .005, 'iron', (pi / 2, 0, 0), n=10)

    def cable_reel(self, loc, radius=.219, length=.318, rot=0.):
        b = self.b
        with b.transform(loc, rot):
            for z in (.023, length - .023):
                _spindle(b, (0, 0, z - .022), (0, 0, z + .022), radius, 'wood', n=20, tint=.678)
                _strap(b, radius + .005, z, .031, 'iron', .955, n=20)
                for i in range(6):
                    x, y = .795 * radius * cos(i * pi / 3), .795 * radius * sin(i * pi / 3)
                    _spindle(b, (x, y, z - .026), (x, y, z + .027), .012, 'iron', n=6)
            _spindle(b, (0, 0, .033), (0, 0, length - .033), radius * .746, 'iron', n=18)
            _spindle(b, (0, 0, -.012), (0, 0, length + .012), radius * .219, 'steel', n=12, tint=.421)
            _spindle(b, (0, 0, length + .011), (0, 0, length + .015), radius * .161, 'black', n=10)
            turns = max(4, round((length - .1) / .019))
            b.rope([(radius * .757 * cos(i * tau / 16), radius * .757 * sin(i * tau / 16),
                     .055 + (length - .11) * i / (turns * 16))
                    for i in range(turns * 16 + 1)], .0095, 'steel', n=5, tint=.342)


    def hammer(self, loc, rot=0., scale=1., head='iron'):
        b = self.b
        with b.transform(loc, rot, scale):
            b.cyl((-.068, 0, 0), (.386, 0, 0), .0167, 'oak', n=9, r2=.0197, tint=.699)
            b.cyl((.203, 0, 0), (.376, 0, 0), .02, 'leather', n=10, r2=.022, tint=.692)
            for x in (-.024, .067, .182, .342, .38):
                _spindle(b, (x, 0, 0), (x + .013, 0, 0), .0213, 'iron', n=9)
            b.box((0, .001, 0), (.079, .159, .062), head, bevel=.009, tint=.754)
            b.box((0, -.083, 0), (.077, .031, .064), 'steel', bevel=.006, tint=.444)
            b.cyl((0, .062, 0), (0, .137, 0), .034, 'steel', n=8, r2=.014, tint=.369)
            b.box((0, 0, .031), (.039, .026, .009), 'oak', bevel=.003, tint=.65)

    def tongs(self, loc, rot=0., scale=1.):
        b = self.b
        with b.transform(loc, rot, scale):
            for s in (-1, 1):
                pts = [(-.156, .026 * s, .006 * s), (-.086, .028 * s, .006 * s),
                       (-.047, .033 * s, .006 * s), (0, 0, .006 * s),
                       (.178, -.032 * s, .006 * s), (.48, -.052 * s, .006 * s)]
                b.rope(pts, .0095, 'iron', n=7, tint=.666)
                b.box((-.126, s * .024, s * .006), (.077, .013, .029),
                      'steel', bevel=.004, tint=.322)
            _spindle(b, (0, 0, -.021), (0, 0, .021), .019, 'steel', n=8, tint=.528)

    def shoe(self, loc, rot=0., scale=1., heated=False):
        b = self.b
        tint = (.574, .194, .016) if heated else .782
        with b.transform(loc, rot, scale):
            outline = []
            for i in range(23):
                a = -.532 + (pi + 1.064) * i / 22
                x, y = .081 * cos(a), .119 * sin(a)
                dx, dy = .012 * cos(a), .012 * sin(a)
                outline.append([(x + dx, y + dy, -.006), (x + dx, y + dy, .006),
                                (x - dx, y - dy, .006), (x - dx, y - dy, -.006),
                                (x + dx, y + dy, -.006)])
            _sheet(b, outline, 'flame' if heated else 'iron', tint, smooth=False, flip=True)
            for k in (0, -1):
                b.face(outline[k][:-1], 'iron', tint=.554)
            for j in (2, 4, 6, 8, 14, 16, 18, 20):
                p, q = outline[j][1], outline[j][2]
                x, y = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
                _spindle(b, (x, y, .004), (x, y, .0077), .0052, 'black', n=5)

    def gear_shroud(self, loc, rot=0.):
        """An opened maintenance case with its pressure cylinder, reels and spare blades."""
        b = self.b
        with b.transform(loc, rot):
            b.box((0, 0, .069), (.942, .295, .134), 'iron', bevel=.014, tint=.727)
            b.box((.038, 0, .151), (.832, .26, .078), 'black', bevel=.011)
            for k in range(5):
                y = -.094 + k * .047
                b.box((-.009, y, .167), (.849, .029, .055), 'steel', bevel=.003,
                      tint=.681 - .052 * k)
                b.box((.415, y, .177), (.022, .036, .053), 'brass', bevel=.003, tint=.494)
            for sign in (-1, 1):
                y = sign * .137
                b.box((-.004, y, .176), (.897, .024, .049), 'steel', bevel=.005, tint=.677)
                for x in (-.34, -.157, .214, .34):
                    _spindle(b, (x, y, .172), (x, y + .018 * sign, .172),
                             .0096, 'brass', n=6, tint=.737)
            self.gas_flask((-.417, -.013, .272), .771, .078, (0, pi / 2, 0))
            for x in (-.297, .249):
                b.rope([(x, -.13, .156), (x, -.109, .257), (x, -.079, .331),
                        (x, -.025, .354), (x, .041, .348), (x, .079, .292), (x, .126, .178)],
                       .011, 'iron', n=7)
            with b.transform((-.383, .002, .297), (0, .0, 0)):
                _spindle(b, (-.14, 0, 0), (-.025, 0, 0), .119, 'iron', n=16)
                self.cog((-.139, 0, 0), .106, (0, -pi/2, 0), material='steel')
            b.rope([(.291, .126, .148), (.413, .162, .116), (.468, .219, .061),
                    (.427, .318, .021), (.293, .299, .014), (.201, .233, .013),
                    (.076, .203, .012), (-.05, .141, .056)], .0076, 'leather', n=6)
            b.box((.32, -.151, .084), (.163, .01, .049), 'brass', bevel=.004, tint=.627)
            for i in range(4):
                b.box((.276 + i * .029, -.158, .083), (.008, .007, .03), 'black', rot=(0, .13, 0))

    def anvil(self, loc, rot=0.):
        b, rng = self.b, self.r
        with b.transform(loc, rot):
            b.cyl((0, 0, 0), (0, 0, .588), .286, 'bark', n=18, r2=.253, tint=.695)
            _spindle(b, (0, 0, .575), (0, 0, .594), .249, 'wood', n=18, tint=.558)
            for z in (.112, .49):
                _strap(b, .289 - z * .055, z, .045, 'iron', .709, n=18, thickness=.013)
            for j in range(18):
                a = tau * j / 18
                z = rng.uniform(.289, .572)
                b.cyl((.266 * cos(a), .266 * sin(a), z),
                      (.253 * cos(a + .034), .253 * sin(a + .034), .59),
                      .007, 'char', n=4, r2=.003)
            _rectangular_hull(b, [(.194, .11, .591, 0), (.194, .109, .626, 0),
                                  (.128, .089, .653, 0), (.092, .063, .702, 0),
                                  (.087, .061, .731, 0), (.12, .078, .773, 0),
                                  (.176, .088, .794, 0)], 'iron', .697, bevel=.025)
            b.box((.039, 0, .819), (.516, .182, .066), 'iron', bevel=.009, tint=.664)
            b.box((.041, 0, .86), (.521, .184, .023), 'steel', bevel=.004, tint=.567)
            b.cyl((-.212, 0, .817), (-.482, 0, .84), .081, 'steel', n=14, r2=.005, tint=.364,
                  smooth=True)
            b.box((.249, .025, .872), (.032, .032, .0027), 'black', bevel=.001)
            _spindle(b, (.193, -.041, .871), (.193, -.041, .873), .0112, 'black', n=10)
            for s in (-1, 1):
                for k in (-1, 1):
                    x, y = s * .146, k * .118
                    b.box((x, y, .617), (.043, .084, .063), 'iron', bevel=.005)
                    _spindle(b, (x, y, .64), (x, y, .667), .018, 'steel', n=6, tint=.639)
            _link_line(b, (-.189, -.175, .586), (-.014, -.286, .511), .013, .0055)
            _link_line(b, (-.014, -.286, .511), (.176, -.189, .57), .011, .0055)
            self.hammer((.081, -.018, .913), -.439, 1.042, 'steel')
            self.shoe((-.124, -.009, .877), -.227, .784, heated=True)
            for _ in range(49):
                a, r = rng.random() * tau, rng.uniform(.293, .573)
                b.box((r * cos(a), r * sin(a), .007),
                      (rng.uniform(.006, .042), rng.uniform(.004, .021), rng.uniform(.006, .018)),
                      'soot' if rng.random() < .72 else 'iron', rot=rng.uniform(0, tau),
                      tint=rng.uniform(.366, .841))

    def furnace(self, loc):
        b, rng = self.b, self.r
        with b.transform(loc):
            b.box((0, .033, .385), (1.817, 1.377, .77), 'brick', bevel=.016, tint=.591)
            b.box((0, -.645, .328), (.611, .062, .471), 'iron', bevel=.011)
            b.box((0, -.681, .327), (.524, .049, .403), 'black', bevel=.008)
            for j in range(9):
                b.box(((j - 4) * .058, -.71, .331), (.017, .026, .424), 'iron', bevel=.003)
            for x in (-.736, -.336, .337, .735):
                b.box((x, -.677, .363), (.047, .062, .704), 'iron', bevel=.004)
                for z in (.119, .347, .635):
                    _spindle(b, (x, -.714, z), (x, -.696, z), .014, 'steel', n=6, tint=.438)
            for j in range(6):
                b.box((-.81 + .326 * j, -.013, .787), (.321, 1.474, .119), 'granite',
                      bevel=.007, tint=rng.uniform(.516, .819))
            b.box((0, .537, 1.375), (1.754, .373, 1.167), 'brick', bevel=.007, tint=.352)
            for s in (-1, 1):
                b.box((s * .796, .143, 1.359), (.226, .573, 1.109), 'brick', bevel=.007, tint=.469)
                for i in range(3):
                    b.box((s * .823, -.244, .918 + .131 * i),
                          (.211, .688 - .132 * i, .129), 'clay', bevel=.006, tint=.34 + .087 * i)
            b.box((0, .312, 1.397), (1.341, .144, .957), 'black', tint=.239)
            for j in range(9):
                for i in range(7):
                    x = -.738 + i * .236 + .117 * (j % 2)
                    if abs(x) > .69:
                        continue
                    z = .914 + j * .107
                    b.box((x, .217 + rng.uniform(-.009, .008), z), (.229, .053, .103),
                          'clay', bevel=.006, tint=rng.uniform(.036, .115))
            _rectangular_hull(b, [(.996, .823, 1.869, -.037), (.996, .823, 1.947, -.037),
                                  (.878, .734, 2.061, -.021), (.437, .397, 2.724, .029),
                                  (.407, .371, 2.817, .029)],
                              'iron', .495, bevel=.063)
            for i in range(17):
                x = (i - 8) * .106
                _spindle(b, (x, -.863, 1.907), (x, -.874, 1.907), .0116, 'steel', n=6, tint=.362)
            for x in (-.814, -.407, 0, .407, .814):
                b.beam((x, -.775, 2.016), (.467 * x, -.367, 2.776), .036, .026,
                       'iron', bevel=.004, tint=.954)
            b.box((0, .013, 3.718), (.784, .682, 2.004), 'brick', bevel=.006, tint=.716)
            for z, w, d, h in ((2.832, .84, .761, .127), (4.49, .878, .779, .116),
                               (4.692, .916, .836, .107)):
                b.box((0, .013, z), (w, d, h), 'granite', bevel=.009, tint=.587)
            for s in (-1, 1):
                b.box((s * .379, 0, 4.827), (.099, .824, .203), 'brick', bevel=.006, tint=.693)
                b.box((0, s * .368, 4.827), (.684, .091, .203), 'brick', bevel=.005, tint=.607)
            b.box((0, 0, 4.755), (.683, .684, .031), 'black')
            # Iron firepot, a bed of broken coal, orange clinker and streaks of sparks.
            with b.transform((0, -.264, .823)):
                _turn(b, [(.456, .013), (.495, .031), (.527, .137), (.53, .159),
                          (.491, .162), (.478, .118), (.388, .047)], 'iron',
                      .673, n=24, smooth=False, caps=True)
                _spindle(b, (0, 0, .052), (0, 0, .118), .476, 'black', n=24)
                for j in range(219):
                    a, r = j * 2.39996, sqrt(j / 219) * .453
                    z = .139 + .123 * (1 - r / .47) + rng.uniform(-.026, .011)
                    size = rng.uniform(.032, .077)
                    glowing = r < .349 and rng.random() > .155 + 1.52 * r
                    if glowing:
                        mat, tint = 'flame', (rng.uniform(.055, .312), rng.uniform(.004, .065), .004)
                    else:
                        mat, tint = rng.choice(('black', 'soot', 'char')), rng.uniform(.202, .587)
                    b.ball((r * cos(a), r * sin(a), z), (size, size * .738, size * .567),
                           mat, n=5, rings=4, tint=tint, rot=(rng.random(), .317, a))
                for j in range(24):
                    a, r = j * 2.39996, sqrt((j + .5) / 24) * .271
                    x, y = r * cos(a), r * sin(a)
                    length = rng.uniform(.041, .353) * (1 - 1.33 * r)
                    rows = []
                    intensity = rng.uniform(.102, .404)
                    for t, radius in ((0, .029), (.183, .038), (.26, .033), (.398, .026), (.586, .024),
                                      (.714, .018), (.816, .009), (.93, .006), (1, .001)):
                        dx = .049 * sin(t * 9 + a) * t + .052 * t
                        dy = .032 * cos(t * 7.26 - a) * t
                        rows.append([(x + dx + u, y + dy + v, .181 + length * t) for u, v, _ in
                                     _circle(radius, 0, n=7)])
                    if not SURFACE_FLAMES: continue
                    _sheet(b, rows, 'flame')
                    colors = [(intensity * fade, intensity * yellow, intensity * white)
                              for fade, yellow, white in ((.81,.262,.038),(1,.479,.141),(.91,.401,.073),
                                                          (.784,.337,.027),(.689,.172,.014),(.491,.093,.007),
                                                          (.254,.035,.002),(.136,.007,.001)) for _ in range(7)]
                    b.tints[-len(colors):] = colors
                for j in range(16):
                    x, y, z = rng.uniform(-.308, .316), rng.uniform(-.19, .21), rng.uniform(.312, .894)
                    rng.uniform(.002,.014);rng.uniform(.0009,.0018) # animated at the furnace
            for j in range(3):
                x = -.116 + j * .196
                b.beam((x, -.391, 1.061), (x - .412, -1.018 - .067 * j, 1.006),
                       .025, .031, 'iron', bevel=.004)
                b.beam((x + .114, -.224, 1.066), (x, -.393, 1.061), .028, .031,
                       'flame', tint=(.168, .0193, .002))
            for j in range(36):
                x, y = rng.uniform(-.77, .769), rng.uniform(-.698, .199)
                if hypot(x, y + .264) > .522:
                    b.ball((x, y, .851), (.019, .014, .011), 'soot', n=5, rings=3,
                           tint=rng.uniform(.206, .591))


    def bellows(self, loc):
        b = self.b
        with b.transform(loc):
            for x in (-.486, .279):
                for s in (-1, 1):
                    b.box((x, s * .135, .429), (.074, .077, .858), 'timber', bevel=.005)
                b.box((x, 0, .823), (.103, .621, .071), 'wood', bevel=.005)
            def outline(z, rise, size):
                pts = []
                for j in range(25):
                    a = tau * j / 24
                    x = cos(a)
                    y = sin(a) * (1 - .274 * x)
                    pts.append((x * .681 * size, .38 * size * y, z + rise * (1 - x) * .5))
                return pts
            rows = [outline(.837 + z, q, r) for z, q, r in (
                (0, .036, .923), (.038, .04, 1), (.078, .117, 1.025), (.102, .184, .928),
                (.134, .218, 1.033), (.162, .291, .92), (.197, .346, 1.033), (.235, .403, .934))]
            _sheet(b, rows, 'leather', .795, (3.117, .775))
            for j in (0, 4, -1):
                b.rope(rows[j], .022, 'wood', n=6, tint=.76)
            b.face(rows[0][:-1][::-1], 'wood')
            b.face(rows[-1][:-1], 'wood', tint=.723)
            b.rope(outline(1.074, .408, .941), .019, 'iron', n=6)
            for i, p in enumerate(rows[-1][:-1]):
                if i % 2 == 0:
                    x, y, z = p
                    _spindle(b, (x, y, z), (x, y, z + .027), .009, 'brass', n=6, tint=.679)
            b.cyl((.503, 0, .956), (1.13, 0, 1.06), .119, 'iron', n=12, r2=.046)
            b.box((-.184, .413, 1.212), (.112, .112, 2.424), 'wood', bevel=.007)
            b.beam((-.997, .323, 1.759), (.37, .323, 2.611), .076, .078, 'oak', bevel=.008)
            _spindle(b, (-.186, .26, 2.275), (-.186, .496, 2.275), .035, n=8)
            _link_line(b, (-.608, .294, 1.987), (-.559, .164, 1.426), .018, .0051)

    def grinding_wheel(self, loc, rot=0.):
        b = self.b
        with b.transform(loc, rot):
            for s in (-1, 1):
                x = s * .224
                for sign in (-1, 1):
                    b.beam((x, sign * .424, .016), (x, sign * .234, .657),
                           .078, .081, 'wood', bevel=.006)
                b.box((x, 0, .627), (.108, .882, .11), 'timber', bevel=.007)
                b.box((x, 0, .698), (.108, .146, .078), 'iron', bevel=.007)
                b.box((0, s * .355, .267), (.509, .059, .083), 'wood', bevel=.005)
            b.box((0, 0, .306), (.394, .711, .135), 'wood', bevel=.009, tint=.721)
            b.box((0, 0, .374), (.323, .594, .016), 'puddle', bevel=.004)
            with b.transform((0, 0, .731), (0, pi / 2, 0)):
                _turn(b, [(.309, -.092), (.326, -.083), (.331, .081),
                          (.312, .097)], 'stone', .726, n=40, caps=True)
                _spindle(b, (0, 0, -.116), (0, 0, .116), .079, 'iron', n=12)
                _spindle(b, (0, 0, -.297), (0, 0, .361), .03, 'steel', n=10, tint=.482)
            b.beam((.339, 0, .732), (.339, .053, .537), .031, .039, 'iron', bevel=.004)
            _spindle(b, (.322, .054, .534), (.519, .054, .534), .022, 'oak', n=10)
            b.box((0, -.361, .762), (.388, .117, .058), 'iron', bevel=.006)
            for s in (-1, 1):
                b.box((s * .177, -.367, .706), (.045, .069, .116), 'iron', bevel=.004)

    def blacksmith_tools(self, loc):
        b, rng = self.b, self.r
        with b.transform(loc):
            self.trestle((0, 0, 0), 2.645, .904, .832, finish='timber')
            self.gear_shroud((.143, .046, .832), -.187)
            self.tongs((-.789, .196, .852), .473, .846)
            self.hammer((-.929, -.172, .863), -.237, .817)
            self.cog((.829, -.138, .864), .162)
            self.cog((1.128, -.058, .85), .112, material='brass')
            self.pottery((1.107, .28, .833), .176, .093, -.236, 'cup', 'pottery', .589)
            # Forged vise, screw boss and a handle slid to one end.
            with b.transform((-.274, -.408, .832)):
                _turn(b, [(.097, 0), (.097, .044), (.062, .071), (.056, .159)],
                      'iron', .757, n=12, caps=True)
                for y in (-.111, .035):
                    b.box((0, y, .14), (.127, .065, .163), 'iron', bevel=.011)
                    b.box((0, y, .224), (.183, .079, .064), 'steel', bevel=.006, tint=.415)
                _spindle(b, (0, -.217, .126), (0, .121, .126), .027, 'steel', n=10, tint=.419)
                _spindle(b, (-.096, -.201, .195), (.168, -.201, .004), .0087, 'steel', n=7)
                for p in ((-.096, -.201, .195), (.168, -.201, .004)):
                    b.ball(p, .017, 'iron', n=7, rings=4)
            for i in range(18):
                x, y = rng.uniform(-.306, .694), rng.uniform(-.368, -.225)
                b.cyl((x, y, .835), (x + .037, y + .021, .835), .0043,
                      'steel', n=5, r2=.001, tint=.412)
            self.tackle_box((.279, -.231, 0), (.841, .396, .385), .077)
            self.box_crate((-.544, -.206, 0), .661, .403, .424, .084, 'wood', sealed=True)

    def tool_rack(self, loc, length=2.411):
        b, rng = self.b, self.r
        with b.transform(loc):
            for sign in (-1, 1):
                b.box((sign * length * .449, .033, 1.179), (.082, .086, 2.358),
                      'timber', bevel=.005)
                b.box((sign * length * .449, .033, .049), (.151, .351, .098),
                      'wood', bevel=.005)
            for i in range(5):
                b.box((0, .09, 1.276 + i * .18), (length, .051, .166),
                      'wood', bevel=.004, tint=rng.uniform(.456, .737))
            b.box((0, 0, 1.976), (length + .037, .095, .092), 'timber', bevel=.004)
            for j in range(9):
                x = (j - 4) * length * .109
                _spindle(b, (x, -.141, 1.992), (x, .019, 1.967), .013, 'steel', n=7, tint=.488)
                if j in (0, 1, 6, 7, 8):
                    self.shoe((x, -.09, 1.881), (pi / 2, .05 * sin(j), 0),
                              rng.uniform(.814, 1.126))
                elif j == 4:
                    self.cog((x, -.091, 1.899), .134, (pi / 2, 0, 0), spokes=5)
                else:
                    self.tongs((x, -.091, 1.852), (pi / 2, pi / 2, 0), rng.uniform(.835, 1.131))
            for sign in (-1, 1):
                _link_line(b, (sign * .948, -.091, 1.528), (sign * .433, -.08, 1.377), .175, .0047)

    def smithy_roof(self):
        b, rng = self.b, self.r
        for s in (-1, 1):
            for k in (-1, 1):
                x, y = 3.331 * s, 1.787 * k
                b.box((x, y, 1.341), (.193, .197, 2.682), 'timber', bevel=.012,
                      tint=rng.uniform(.653, .971))
                b.box((x, y, .206), (.321, .334, .412), 'granite', bevel=.019)
                b.box((x, y, .454), (.229, .227, .114), 'iron', bevel=.004)
                b.beam((x, y, 1.995), (x - .718 * s, y, 2.64),
                       .104, .163, 'wood', bevel=.007, tint=.692)
                b.beam((x, y, 1.862), (x, y - .823 * k, 2.665),
                       .123, .132, 'wood', bevel=.006, tint=.722)
                for z in (.449, 1.974, 2.287, 2.626):
                    _spindle(b, (x, y + .091 * k, z), (x, y + .118 * k, z),
                             .02, 'steel', n=7, tint=.379)
                b.box((x, y, 2.544), (.204, .208, .171), 'iron', bevel=.005, tint=.627)
            b.box((0, 1.787 * s, 2.709), (7.279, .19, .215), 'timber', bevel=.009)
            b.box((3.33 * s, 0, 2.667), (.175, 3.891, .19), 'timber', bevel=.009)
            b.box((3.331 * s, 0, 3.247), (.141, .132, 1.167), 'timber', bevel=.008)
            for k in (-1, 1):
                b.beam((s * 3.331, .097 * k, 2.763), (s * 3.331, 1.02 * k, 3.202),
                       .092, .099, 'wood', bevel=.005, tint=.677)
        b.box((0, 0, 3.706), (7.331, .173, .228), 'timber', bevel=.011)
        for i in range(13):
            x = (i - 6) * .593
            for s in (-1, 1):
                b.beam((x, s * 2.106, 2.659), (x, 0, 3.813),
                       .103, .127, 'wood', bevel=.005, tint=rng.uniform(.571, .974))
        for s in (-1, 1):
            slope = -s * atan2(1.201, 2.172)
            length = hypot(2.172, 1.201)
            with b.transform((0, s * 1.076, 3.291), (slope, 0, 0)):
                b.box((0, 0, .021), (7.379, length + .011, .051), 'plank', tint=.593)
                b.box((0, s * (length / 2 - .041), .01), (7.417, .093, .16),
                      'timber', bevel=.006)
                if s > 0:
                    orientation = pi
                else:
                    orientation = 0.
                b.box((0, 0, .063), (7.403, length, .046), 'slate', rot=orientation,
                      tint=.793)
                for i in range(31):
                    x = (i - 15) * .235
                    b.box((x, s * (length / 2 - .06), .067), (.23, .16, .045),
                          'soot', rot=(-.041 * s, .006, .007 * sin(i)),
                          tint=rng.uniform(.693, 1.116))
                for k in (-1, 1):
                    b.box((k * 3.655, 0, .052), (.096, length + .056, .14),
                          'timber', bevel=.006)
        for j in range(24):
            x = (j - 11.5) * .308
            _spindle(b, (x - .158, 0, 3.97), (x + .158, 0, 3.97), .095,
                     'soot', n=10, tint=rng.uniform(.682, 1.094))

    def forge(self):
        b, rng = self.b, self.r
        self.smithy_roof()
        self.furnace((-.72, .79, 0))
        self.bellows((-2.364, .708, 0))
        self.anvil((-.44, -.978, 0), .126)
        self.blacksmith_tools((1.997, .727, 0))
        self.tool_rack((1.921, 1.519, 0), 2.514)
        self.grinding_wheel((2.722, -.931, 0), -.343)
        self.cask((-1.909, -.638, 0), .742, .361, -.194, True, False, 'timber')
        _spindle(b, (-1.909, -.638, .655), (-1.909, -.638, .676), .306, 'puddle', n=20)
        self.cask((-2.69, -.828, 0), .566, .298, -.058, True, True)
        for j in range(43):
            a, r = rng.uniform(0, tau), rng.uniform(0, .221)
            b.ball((-2.69 + r * cos(a), -.828 + r * sin(a), .487 + rng.uniform(-.031, .025)),
                   (.071, .048, .041), rng.choice(('black', 'char', 'soot')), n=5, rings=3,
                   tint=rng.uniform(.317, .613), rot=(.384, .617, a))
        self.tongs((-2.077, -.889, .758), 1.082, 1.069)
        self.box_crate((1.447, -1.19, 0), .812, .627, .466, -.11, 'wood')
        for j in range(3):
            self.cog((1.191 + j * .242, -1.246, .413 + .033 * j), .154,
                     (.721, .109, .366 * j), material='steel' if j == 0 else 'iron')
        self.cable_reel((.836, -1.491, 0), .229, .278)
        self.tackle_box((2.022, -1.826, 0), (.731, .446, .363), .127, 'wood')
        self.coil((2.134, -1.839, .376), .148, 4, .012)
        for j in range(4):
            x = 1.427 + j * .332
            _link_line(b, (x, -1.786, 2.637), (x + .104, -1.789, 2.25 - .071 * sin(j)),
                       .016, .0051)
            self.shoe((x + .1, -1.801, 2.141 - .071 * sin(j)),
                      (pi / 2, -.111, .476 * sin(j)), 1.126)
        b.box((-2.24, 1.77, .442), (1.614, .134, .171), 'timber', bevel=.008)
        for j in range(11):
            x = -2.955 + .129 * j
            b.beam((x, 1.53, .028), (x + .036, 1.708, rng.uniform(1.1, 1.938)),
                   .049, .054, 'steel' if j % 3 else 'rust', bevel=.004, tint=.473)
        with b.transform((2.621, 1.921, .525), (0, .071, pi / 2)):
            self.wheel((0, 0, 0), .531, 1, .133, 'wood')
        self.cask((1.238, 1.819, 0), .731, .271, .134)
        self.hammer((1.23, 1.813, .73), -.327, .879)
        self.lantern((-3.026, -1.744, 2.301), .403)
        _spindle(b, (-3.026, -1.744, 2.348), (-3.026, -1.744, 2.636), .006, 'iron')


    def running_gear(self, carriage):
        """Wagon axles, separate dished wheels, turntable and layered leaf springs."""
        b, rng = self.b, self.r
        y0, track = -1.034, .946 if carriage else .954
        rear, front = (.687, .487) if carriage else (.649, .536)
        paint = 'lacquer' if carriage else 'shutter'
        for y, radius in ((y0, rear), (1.073, front)):
            b.box((0, y, radius), (track * 2 - .057, .114, .089),
                  'iron', bevel=.009, tint=.661)
            _spindle(b, (-track - .077, y, radius), (track + .077, y, radius), .042, 'steel',
                     n=12, tint=.496)
            if y > 0:
                _spindle(b, (0, y, radius + .061), (0, y, .731), .202, 'iron', n=18, tint=.617)
                _spindle(b, (0, y, .717), (0, y, .748), .324, 'steel', n=18, tint=.367)
            for s in (-1, 1):
                x = s * track
                self.wheel((x, y, radius), radius, s, rng.uniform(-.61, .58), paint)
                if carriage:
                    with b.transform((x, y, radius), (0, s * pi / 2, 0)):
                        for r in (radius - .028, radius - .068):
                            _strap(b, r, .035, .006, 'brass', .828, n=42, thickness=.006)
                        _strap(b, .105, .034, .016, 'brass', .622, n=16)
                        _spindle(b, (0, 0, .108), (0, 0, .151), .064, 'brass', n=12, tint=.779)
                        _spindle(b, (0, 0, .146), (0, 0, .161), .032, 'iron', n=8)
                x = s * .587
                b.box((x, y, radius + .037), (.128, .159, .111), paint, bevel=.009, tint=.712)
                b.box((x, y, radius + .119), (.126, .047, .163), 'iron', bevel=.005, tint=.732)
                for i in range(4):
                    span = .467 - i * .078
                    for sign in (-1, 1):
                        arc = []
                        for j in range(7):
                            t = j / 6
                            z = radius + .077 + .014 * i + (.762 - radius) * t * t * .811
                            arc.append((x, y + sign * t * span, z))
                        for a, c in zip(arc, arc[1:]):
                            b.beam(a, c, .079, .013, 'steel' if i == 0 else 'iron',
                                   tint=.374 if i == 0 else .741)
                for offset in (-.456, .456):
                    _spindle(b, (x - .071, y + offset, .823), (x + .071, y + offset, .823),
                             .027, 'brass' if carriage else 'iron', n=8, tint=.622)
        for sign in (-1, 1):
            b.box((sign * .581, 0, .798), (.116, 3.224, .092),
                  paint, bevel=.008, tint=.684)
        b.box((0, 0, .804), (.19, 3.243, .136), 'timber', bevel=.009, tint=.706)
        for y in (-1.33, -.433, .513, 1.324):
            b.box((0, y, .834), (1.535, .141, .066), paint, bevel=.005)
        self.drawbars(True, 1.161, 3.954 if carriage else 3.973, .661)
        if carriage:
            for sign in (-1, 1):
                x = .424 * sign
                b.rope([(x * .911, 1.079, .714), (x, 1.911, .546), (x * 1.051, 2.966, .371),
                        (x * 1.083, 3.647, .241)], .009, 'brass', n=5, tint=.626)
                b.rope([(sign * .523, 1.711, 1.184), (sign * .519, 2.121, .741),
                        (sign * .472, 2.811, .413), (sign * .471, 3.187, .319)],
                       .012, 'leather', n=6)
        # Iron brakes are deliberately set against the rear tyres of the parked wagon.
        for sign in (-1, 1):
            x = sign * track
            b.beam((x, y0 + rear + .051, .444), (x, y0 + rear + .037, .819),
                   .092, .072, 'timber', bevel=.011)
            _spindle(b, (x, y0 + rear + .084, .495),
                     (sign * .422, y0 + rear + .059, .496), .023, 'iron', n=8)
            b.beam((sign * .432, y0 + rear + .062, .482), (sign * .432, .188, .812),
                   .048, .031, 'iron')

    def valve_cover(self, loc, heights, transit):
        """Waxed canvas over a pair of adjacent valves, drawn tight below the taps."""
        b = self.b
        cloth = 'blue' if transit else 'green'
        n, m, span = 12, 12, .193
        with b.transform(loc):
            # Racetrack sections around the two necks. Let the cloth sag between
            # the tops, with extra fullness below the cord and a biased hem.
            loop = []
            for end in (0, 1):
                for j in range(n):
                    loop.append((1 - j/n if end else j/n, 0, 2*end-1))
                for j in range(m):
                    angle = pi*(j/m + .5-end)
                    loop.append((1-end, -cos(angle), -sin(angle)))
            rows = []
            for ratio, radius, fold in (
                    (.796,.097,.0028), (.809,.096,.0028), (.827,.095,.0026),
                    (.854,.093,.003), (.889,.088,.003), (.912,.079,.0036),
                    (.927,.067,.0036), (.938,.057,.0014), (.944,.055,.0006),
                    (.951,.055,.0007), (.965,.06,.0023), (.99,.052,.0029),
                    (1.006,.043,.0024), (1.014,.033,.0013), (1.016,.026,0)):
                row = []
                for k, (t,dx,dy) in enumerate(loop):
                    f = k*tau/len(loop)
                    u = (ratio-.796)/.22
                    extra = .73*sin(11*f + 1.48*u) + .27*sin(16*f - 2.18*u)
                    r = radius + fold*extra
                    # A shallow pleat droops between the two cylindrical shoulders.
                    centre = max(0., min(1., (t-.137)/.726))
                    r -= .016*sin(pi*centre)**2 * (.6+.4*sin(7*f+4*u))*(1-u)**2
                    h = heights[0]*(1-centre) + heights[1]*centre
                    z = h*ratio - .013*sin(pi*centre)**2 * u
                    z += (1-u)**3 * (.014*sin(f+.471) + .007*sin(6*f-.31))
                    row.append((span*t + dx*r, dy*r, z))
                rows.append(row + [row[0]])
            _sheet(b, rows, cloth, (.74,.89,.915), (.862,.245))
            # Fill the top with a shallow dip over the unsupported centre.
            top = rows[-1]
            _sheet(b, [top[:n+1], top[n+m:n+m+n+1][::-1]], cloth,
                   (.74,.89,.915), (span,.052))
            for start in (n,2*n+m):
                b.face(top[start:start+m+1], cloth, tint=(.74,.89,.915))
            b.rope(rows[0], .0026, cloth, n=5, tint=.567)
            b.rope(rows[1], .0017, 'canvas', n=4, tint=.53)
            for offset in (-.0027, .0034):
                points = [(a+.003*dx,c+.003*dy,z+offset)
                          for (a,c,z),(_,dx,dy) in zip(rows[8], loop)]
                b.rope(points+[points[0]], .0032, 'rope', n=6, tint=.687)
            # Tie facing out of the box, with both ends resting against the folds.
            a, c, z = rows[8][n//2]
            side = -1 if transit else 1
            with b.transform((a,side*abs(c),z), 0 if transit else pi):
                _loop(b,(0,-.007,.001),.009,.008,.0036,'rope',
                      (pi/2,.36,.13),tint=.698,n=12)
                for s, length in ((-1,.058),(1,.085)):
                    b.rope(_rounded([(s*.003,-.009,.003),(s*.009,-.018,-.006),
                                     (s*.011,-.031,-.028),(s*.022,-.039,-.045),
                                     (s*.023,-.044,-length)]),
                           .0031,'rope',n=6,tint=.794)

    def cylinder_crate(self, loc, rot=0., transit=False):
        b, rng = self.b, self.r
        with b.transform(loc, rot):
            self.box_crate((0, 0, 0), .668, .672, .51, wood='wood')
            # A crate being issued at the depot differs from the one on the
            # wagon. Keep the same random draws for all other linked props.
            gap = {(0,1)} if transit else {(1,0),(2,2)}
            cover = 0 if transit else 2
            pair = []
            for j in range(3):
                for i in range(3):
                    h = .739 + rng.uniform(-.015, .018)
                    angle, tone = rng.uniform(0, pi), rng.uniform(.641, .921)
                    if (i,j) in gap:
                        continue
                    if j == cover and i < 2:
                        pair.append(h)
                    elif (i, j) == ((0, 2) if transit else (2, 0)):
                        h -= .056
                        tone *= .624
                    x = (i - 1)*.193 + .0011*cos(angle*3)
                    y = (j - 1)*.198 + .0011*sin(angle*2)
                    self.gas_flask((x,y,.0275),h,.086,angle,tint=tone)
            self.valve_cover((-.193,(cover-1)*.198,.0275), pair, transit)
            for s in (-1, 1):
                for t in (-1, 1):
                    b.box((s * .0965, .0, .521 + .034 * t), (.010, .649, .032), 'wood')
                b.box((0, s * .099, .513), (.645, .012, .031), 'wood')
                for k in (-1,1):
                    b.box((s*.224,k*.341,.267), (.042,.013,.062), 'iron', bevel=.003)
                    _spindle(b,(s*.224,k*.341,.267),(s*.224,k*.353,.267),.009,'steel',n=7)
            for j in (-1, 1):
                y = j * .347
                b.box((0, y, .336), (.348, .012, .087), 'paint', bevel=.004, tint=.59)
                for i in range(5):
                    x = (i - 2) * .042
                    b.box((x, y + .008 * j, .336), (.011, .005, .059), 'char',
                          rot=(0, .181 if i < 4 else -.729, 0))

    def canvas_rations(self, loc, rot=0., mat='green'):
        b, rng = self.b, self.r
        with b.transform(loc, rot):
            self.sack((-.321, -.196, 0), .632, .253, .094, stripe='red')
            self.sack((.173, -.219, 0), .66, .257, -.341)
            self.sack((-.076, .221, 0), .726, .31, .193, stripe='blue')
            rows = []
            for j in range(25):
                v = j / 24
                row = []
                for i in range(29):
                    u = i / 28
                    x = 1.19 * (u - .5)
                    y = 1.013 * (v - .5)
                    edge = abs(2*u - 1) ** 7 + .829 * abs(2*v - 1) ** 7
                    z = .756 - .317 * edge + .029 * sin(16*u + 2*v) + .028 * sin(11*v - u)
                    z += .018 * sin(46*u + 21*v) + .016 * cos(29*v - 3*u)
                    row.append((x, y, z))
                rows.append(row)
            _sheet(b, rows, mat, .751, (1.53, 1.42))
            for edge in (rows[0], rows[-1], [row[0] for row in rows], [row[-1] for row in rows]):
                b.rope(edge, .0091, 'canvas', n=4, tint=.612)
            for i in (6, 22):
                x = rows[0][i][0]
                pts = [(x, -.47, .021)] + [(row[i][0], row[i][1], row[i][2]+.012)
                                            for row in rows] + [(x, .466, .027)]
                b.rope(pts, .013, 'rope', n=6, tint=rng.uniform(.611, .86))
                b.rope([(x, -.472, .018), (x + .014, -.171, .013), (x, .466, .023)],
                       .013, 'rope', n=6, tint=.698)

    def luggage(self, loc, rot=0., scale=1.):
        """Small valise with a domed lid, pin buckles and leather handle."""
        b = self.b
        with b.transform(loc, rot, scale):
            b.box((0, 0, .151), (.679, .43, .302), 'leather', bevel=.037, tint=.609)
            b.box((0, 0, .333), (.685, .434, .116), 'leather', bevel=.043, tint=.692)
            for s in (-1, 1):
                x = s * .219
                b.box((x, 0, .197), (.051, .456, .402), 'leather', bevel=.014, tint=.412)
                b.box((x, -.226, .246), (.061, .014, .066), 'brass', bevel=.005, tint=.71)
                b.box((x, -.234, .248), (.043, .01, .045), 'leather', bevel=.003, tint=.481)
                b.box((x, -.241, .234), (.006, .004, .027), 'brass', bevel=.001)
                b.box((s * .089, -.223, .188), (.047, .013, .053), 'brass', bevel=.004, tint=.751)
                for k in (-1, 1):
                    for z in (.039, .358):
                        b.box((s * .307, k * .178, z), (.072, .082, .071),
                              'brass', bevel=.013, tint=.562)
            b.rope(_rounded([(-.091, -.225, .186), (-.103, -.281, .203), (-.061, -.301, .207),
                             (.062, -.301, .207), (.092, -.269, .204), (.091, -.224, .186)]),
                   .0153, 'leather', n=7, tint=.854)

    def freight(self):
        b, rng = self.b, self.r
        self.running_gear(False)
        for i in range(10):
            x = (i - 4.5) * .151
            b.box((x, 0, .882), (.146, 3.155, .061), 'wood', bevel=.004, tint=rng.uniform(.551, .893))
        for s in (-1, 1):
            x = s * .773
            for j in range(3):
                b.box((x, 0, 1.001 + j * .164), (.053, 3.143, .148), 'shutter',
                      bevel=.006, tint=rng.uniform(.48, .846))
            for y in (-1.456, -.711, .012, .709, 1.471):
                b.box((s * .815, y, 1.136), (.057, .084, .614), 'wood', bevel=.005, tint=.599)
                for z in (.937, 1.283, 1.369):
                    _spindle(b, (s * .824, y, z), (s * .858, y, z), .013, 'steel', n=6, tint=.411)
            b.box((x, 0, 1.424), (.098, 3.19, .067), 'timber', bevel=.007)
            for j in range(3):
                b.box((0, s * 1.56, 1.009 + j * .16), (1.493, .061, .147), 'wood',
                      bevel=.006, tint=rng.uniform(.572, .937))
            for k in (-1, 1):
                b.box((k * .558, s * 1.603, 1.111), (.069, .021, .498), 'iron', bevel=.004)
                _spindle(b, (k * .558 - .094, s * 1.606, .914),
                         (k * .558 + .094, s * 1.606, .914), .018, 'iron')
                for z in (1., 1.159, 1.337):
                    _spindle(b, (k * .558, s * 1.606, z), (k * .558, s * 1.627, z),
                             .012, 'steel', n=7, tint=.496)
        # A small service spare on the port bracket, and a slung ladder opposite it.
        self.wheel((-.934, -.02, 1.569), .424, -1, .263, 'wood')
        _spindle(b, (-1.036, -.02, 1.568), (-.663, -.02, 1.568), .039, 'steel', n=9)
        for z in (1.363, 1.724):
            b.box((.882, -.065, z), (.059, 2.526, .059), 'oak', bevel=.007, tint=.733)
        for j in range(9):
            b.box((.884, -1.18 + .275 * j, 1.546), (.046, .055, .361), 'wood', bevel=.004)
        for y in (-.736, .733):
            b.rope([(.746, y, 1.269), (.929, y, 1.332), (.929, y, 1.762), (.854, y, 1.768),
                    (.759, y, 1.433)], .016, 'rope', n=6, tint=.674)
        self.cylinder_crate((-.367, -1.147, .915), -.025, transit=True)
        self.tackle_box((.357, -1.139, .912), (.636, .648, .397), .024, 'wood')
        self.tackle_box((.359, -1.141, 1.313), (.593, .598, .301), -.081, 'shutter')
        self.cable_reel((.347, -1.143, 1.631), .249, .274)
        self.box_crate((0, -.382, .914), 1.223, .711, .54, .018, 'wood', sealed=True)
        self.gear_shroud((.084, -.429, 1.476), .026)
        self.canvas_rations((.008, .531, .915), .018)
        b.box((0, 1.327, 1.476), (1.391, .456, .107), 'wood', bevel=.014)
        b.box((0, 1.109, 1.658), (1.336, .062, .28), 'shutter', bevel=.011, tint=.771)
        for x in (-.511, .511):
            b.box((x, 1.317, 1.211), (.066, .337, .57), 'timber', bevel=.006)
            b.beam((x, 1.492, .808), (x, 1.798, .959), .056, .064, 'iron', bevel=.004)
        b.box((0, 1.837, .961), (1.297, .183, .067), 'wood', bevel=.009, tint=.777)
        self.luggage((-.31, 1.339, 1.53), pi, .762)
        self.coil((.354, 1.342, 1.531), .189, 4, .013)
        _link_line(b, (-.551, -1.647, 1.309), (.538, -1.647, 1.322), .184, .0052)
        self.lantern((.671, -1.681, 1.486), .341)
        b.beam((.653, -1.508, 1.307), (.671, -1.683, 1.545), .028, .036, 'iron')
        # Spare wheel chocks, a discarded tie and a folded travelling blanket.
        for sign in (-1, 1):
            b.box((sign * .953, -1.413, .078), (.168, .157, .141),
                  'timber', rot=(.129, 0, 0), bevel=.012)
        self.textiles((.366, -1.142, 1.909), .512, .352, .109, 'blue', -.063)

    def stores(self):
        b, rng = self.b, self.r
        with b.transform((-1.104, .298, 0), -.016):
            for x in (-.786, 0, .786):
                b.box((x, .0, .064), (.126, 1.675, .128), 'timber', bevel=.007)
            for i in range(9):
                b.box((0, (i - 4) * .19, .143), (1.876, .176, .046),
                      'wood', bevel=.004, tint=rng.uniform(.514, .846))
            for side in (-1, 1):
                x = side * .448
                self.box_crate((x, .43, .166), .844, .765, .648, .017, 'wood', sealed=True)
                self.box_crate((x, .423, .833), .806, .724, .529, -.027, 'oak', sealed=True)
                self.tackle_box((x, -.426, .166), (.842, .734, .456), .013, 'shutter')
                self.tackle_box((x, -.428, .637), (.821, .682, .388), -.021, 'wood')
            self.cylinder_crate((-.447, -.422, 1.042), -.047)
            self.cable_reel((.433, -.403, 1.039), .279, .303, -.23)
            self.sack((-.431, .412, 1.381), .834, .328, .176, stripe='red')
            self.sack((.348, .413, 1.381), .774, .327, -.317, stripe=None)
            b.rope([(-.832, .204, .053), (-.889, .23, .901), (-.889, .181, 1.394),
                    (-.737, .136, 1.601), (-.457, .084, 1.803), (-.223, .109, 1.729),
                    (.041, .135, 1.658), (.272, .087, 1.756), (.591, .112, 1.667),
                    (.897, .164, 1.414), (.914, .159, .79), (.879, .131, .056)],
                   .019, 'rope', n=6, tint=.644)
        self.cask((.266, .744, 0), 1.037, .387, -.617)
        self.cask((.996, .939, 0), .856, .331, .376)
        self.coil((.257, .741, .998), .257, 6, .013)
        self.canvas_rations((.649, -.316, .004), -.126, 'blue')
        self.tackle_box((-1.358, -.969, 0), (1.16, .641, .424), -.085, 'wood')
        self.gear_shroud((-1.298, -1.086, .43), -.108)
        self.box_crate((-.292, -.936, .004), .719, .533, .422, .081, 'wood')
        for j in range(4):
            self.gas_flask((-.592, -1.108 + j * .108, .387), .58, .052,
                           (0, pi / 2, .039 * sin(j)), tint=.615)
        self.box_crate((1.721, .934, .002), .693, .741, .649, .013, 'wood', sealed=True)
        self.box_crate((1.716, .937, .668), .674, .714, .682, -.019, 'oak', sealed=True)
        # A wooden sack barrow left tipped against the rear stack.
        with b.transform((1.696, -.859, .199), (-.876, 0, .038)):
            for sign in (-1, 1):
                x = sign * .242
                b.box((x, 0, .897), (.067, .069, 1.808), 'wood', bevel=.006)
                _spindle(b, (x, 0, 1.772), (x, 0, 2.076), .026, 'timber', n=8)
            for j in range(6):
                b.box((0, -.019, .173 + j * .231), (.461, .047, .099),
                      'oak', bevel=.004, tint=rng.uniform(.537, .731))
            b.box((0, -.245, .021), (.548, .448, .046), 'iron', bevel=.005)
            self.tackle_box((0, -.241, .05), (.47, .359, .341), .011, 'shutter')
        _spindle(b, (1.286, -.859, .206), (2.111, -.859, .206), .033, 'iron', n=10)
        for sign in (-1, 1):
            x = 1.697 + .352 * sign
            with b.transform((x, -.859, .202), (0, sign * pi / 2, 0)):
                _strap(b, .203, 0, .084, 'iron', .911, n=22, thickness=.032)
                _spindle(b, (0, 0, -.06), (0, 0, .061), .054, 'timber', n=10)
                for i in range(8):
                    a = i * pi / 4
                    b.beam((.039 * cos(a), .039 * sin(a), 0), (.188 * cos(a), .188 * sin(a), 0),
                           .026, .035, 'wood')


    def coach_door(self, sign):
        b = self.b
        angle = .272 if sign > 0 else 0.
        with b.transform((sign * .739, .403, 0), angle):
            b.box((0, -.393, 1.227), (.077, .781, .693), 'lacquer', bevel=.023, tint=.715)
            b.box((sign * .041, -.393, 1.217), (.018, .703, .548), 'lacquer',
                  bevel=.008, tint=.911)
            b.box((-sign * .041, -.393, 1.27), (.021, .704, .486), 'leather',
                  bevel=.008, tint=.548)
            for y in (-.759, -.028):
                b.box((0, y, 1.913), (.083, .052, .76), 'lacquer', bevel=.009, tint=.584)
                b.box((sign * .044, y, 1.909), (.008, .009, .704), 'brass',
                      bevel=.002, tint=.649)
            for z in (1.558, 2.261):
                b.box((0, -.393, z), (.088, .781, .061), 'lacquer', bevel=.007, tint=.667)
                b.box((sign * .046, -.393, z -.007), (.009, .758, .012),
                      'brass', bevel=.002, tint=.714)
            b.box((0, -.393, 1.913), (.005, .689, .679), 'clear')
            for s in (-1, 1):
                y = -.393 + s * .323
                b.box((sign * .051, y, 1.215), (.012, .009, .465),
                      'brass', bevel=.003, tint=.877)
                z = 1.215 + s * .231
                b.box((sign * .051, -.393, z), (.012, .653, .011), 'brass',
                      bevel=.002, tint=.772)
                _spindle(b, (sign * .044, -.016, z - .069), (sign * .044, -.016, z + .068),
                         .0179, 'brass', n=9, tint=.658)
            # Raised coat-of-arms panel, worked in brass rather than a printed decal.
            with b.transform((.058 * sign, -.391, 1.245), 0 if sign > 0 else pi):
                self.rosette((0, 0, 0), .084, 7, 'brass', 'gold', .74)
                for side in (-1, 1):
                    pts = [(0, -.012 * side, -.127), (.003, .107 * side, -.073),
                           (.004, .122 * side, .048), (.004, .094 * side, .087)]
                    b.rope(_rounded(pts), .006, 'brass', n=6)
                    for j in range(5):
                        a = -.957 + j * .371
                        y, z = cos(a) * .121, sin(a) * .111
                        b.ball((.003, side * y, z), (.007, .014, .024), 'brass', n=7, rings=4,
                               rot=(side * (.53 + a), 0, 0), tint=.714)
                    b.rope(_rounded([(.004, side * .122, -.016), (.004, side * .194, .042),
                                     (.004, side * .256, .017), (.004, side * .219, -.034),
                                     (.004, side * .191, -.013)]), .0049, 'brass', n=5)
            _spindle(b, (0, -.684, 1.496), (sign * .09, -.684, 1.496), .021, 'brass', n=9)
            b.ball((.091 * sign, -.684, 1.496), (.028, .071, .019), 'brass',
                   n=12, rings=7, rot=(.097, 0, 0), tint=.882)
            for y in (-.139, -.264, -.389, -.514, -.639):
                _spindle(b, (-.063 * sign, y, 1.473), (-.045 * sign, y, 1.473),
                         .009, 'brass', n=7, tint=.673)

    def curtains(self, loc, w=.598, h=.637, direction=1):
        """A pair of backed curtains with narrow tie bands and a gathered upper valance."""
        b = self.b
        with b.transform(loc):
            for sign in (-1, 1):
                rows = []
                for j in range(16):
                    t = j / 15
                    row = []
                    for i in range(18):
                        u = i / 17
                        width = .21 + .33 * cos(pi * t) ** 2 + .036 * sin(t * 8)
                        y = w * sign * (.5 - u * width)
                        z = h * (1 - t) + t * (.017 * cos(9 * u + sign) + .017 * u)
                        x = (.029 * sin(26 * u + 2.2 * t) + .007 * sin(46 * u)) * width * 2
                        row.append((x, y, z))
                    rows.append(row)
                _sheet(b, rows, 'red', (.488, .324, .296), (w/2, h), flip=sign < 0)
                b.rope([row[-1] for row in rows], .0069, 'brass', n=5, tint=.656)
                y = sign * .425 * w
                _loop(b, (0, y, h * .5), .043, w * .083, .013, 'brass', tint=.579, n=16)
                b.rope([(direction * .032, y, h * .495), (direction * .026, y, h * .406),
                        (direction * .023, y - sign * .015, h * .309)],
                       .006, 'rope', n=4, tint=.847)
            rows = []
            for t in (0, .32, .68, 1):
                row = []
                for i in range(27):
                    u = i / 26
                    x = direction * (.028 + .019 * sin(62 * u))
                    row.append((x, w * (u - .5), h - (.078 + .041 * cos(7 * u)) * t))
                rows.append(row)
            _sheet(b, rows, 'red', (.464, .31, .281))
            b.rope(rows[-1], .006, 'brass', n=5, tint=.522)

    def passenger_bench(self):
        b = self.b
        b.box((0, -.936, 1.064), (1.323, .757, .288), 'leather', bevel=.047, tint=.441)
        b.box((0, -.901, 1.226), (1.324, .741, .151), 'red', bevel=.066, tint=(.428, .291, .209))
        b.rope(_rounded([(-.621, -.531, 1.228), (-.627, -.514, 1.262), (-.561, -.507, 1.276),
                         (.526, -.507, 1.276), (.618, -.507, 1.26), (.621, -.532, 1.229)]),
               .0091, 'brass', n=6, tint=.557)
        with b.transform((0, -1.221, 1.214), (.048, 0, 0)):
            b.box((0, 0, .461), (1.337, .136, .985), 'red', bevel=.062, tint=(.398, .261, .31))
            for j in range(5):
                for i in range(6):
                    x, z = -.532 + i * .202 + j%2 * .069, .107 + .151 * j
                    b.ball((x, .067, z), (.133, .047, .109), 'red', n=10, rings=6,
                           tint=(.516, .355, .298), rot=(.0, .228 * sin(i + 3 * j), .0))
                    b.ball((x + .074, .086, z + .068), .016, 'brass', n=7, rings=4, tint=.499)
        for s in (-1, 1):
            b.box((s * .581, -.86, 1.384), (.117, .551, .117), 'leather',
                  bevel=.039, tint=.658)
            x = s * .521
            _spindle(b, (x, .379, 2.219), (x, .379, 2.344), .011, 'brass', n=7)
            _loop(b, (x, .379, 2.146), .055, .094, .011, 'leather', (pi / 2, .119, 0))
        self.textiles((-.207, -.899, 1.308), .566, .344, .075, 'blue', -.143, .684)

    def carriage_body(self):
        b = self.b
        b.box((0, -.342, .888), (1.444, 2.058, .095), 'lacquer', bevel=.024, tint=.779)
        b.box((0, -.018, .937), (1.366, 1.062, .049), 'red', bevel=.011, tint=(.41,.236,.271))
        _rectangular_hull(b, [(.661, .271, .909, -.941), (.711, .382, 1.047, -.893),
                              (.732, .42, 1.109, -.916), (.742, .441, 1.171, -.928)],
                          'lacquer', .727, bevel=.069)
        # The bench is hollowed out by using a rear exterior shell above the seat.
        for s in (-1, 1):
            x = .719 * s
            for y, width in ((-.911, .977), (.539, .211)):
                b.box((x, y, 1.255), (.072, width, .634), 'lacquer', bevel=.016, tint=.717)
                b.box((s * .763, y, 1.001), (.016, width, .021), 'brass', bevel=.004, tint=.62)
            for y in (-1.365, -.436, .434, .589):
                b.box((x, y, 1.644), (.077, .079, 1.351), 'lacquer', bevel=.011, tint=.629)
                _spindle(b, (x + s * .041, y, 1.578), (x + s * .041, y, 2.264),
                         .007, 'brass', n=6, tint=.741)
            for z in (1.554, 2.277):
                b.box((x, -.905, z), (.085, .949, .083), 'lacquer', bevel=.011, tint=.696)
                b.box((x + s * .047, -.905, z), (.008, .938, .014),
                      'brass', bevel=.002, tint=.748)
            b.box((x, -.915, 1.921), (.007, .872, .681), 'clear')
            self.curtains((s * .649, -.917, 1.579), .842, .66, s)
            self.coach_door(s)
            b.box((x, .525, 1.934), (.082, .175, .749), 'lacquer', bevel=.013, tint=.644)
            # Curved side mouldings are set above the two rear mudguards.
            b.rope(_rounded([(s * .768, -1.361, 1.498), (s * .768, -1.139, 1.443),
                             (s * .768, -.851, 1.477), (s * .768, -.552, 1.424),
                             (s * .768, -.438, 1.349)]), .0092, 'brass', n=6, tint=.699)
            # Folding passenger steps and the outboard running plate.
            for k in (-1, 1):
                y = .213 * k
                b.rope(_rounded([(s * .667, y, .86), (s * .771, y, .701), (s * .876, y, .592),
                                 (s * .963, y, .568), (s * 1.031, y, .359)], 1),
                       .026, 'iron', n=8)
            for xstep, z, length in ((.914, .598, .599), (1.025, .363, .498)):
                b.box((s * xstep, 0, z), (.206, length, .046), 'iron', bevel=.01)
                b.box((s * xstep, 0, z + .023), (.181, length - .026, .012),
                      'timber', bevel=.004, tint=.419)
                b.box((s * (xstep + .105), 0, z), (.009, length, .018), 'brass',
                      bevel=.003, tint=.598)
        # Glazed bulkhead, with the dashboard and separate external driver's seat.
        b.box((0, .579, 1.247), (1.414, .081, .633), 'lacquer', bevel=.013, tint=.73)
        for z in (1.55, 2.259):
            b.box((0, .581, z), (1.432, .091, .087), 'lacquer', bevel=.012, tint=.616)
        b.box((0, .594, 1.91), (.051, .077, .711), 'lacquer', bevel=.008, tint=.564)
        for s in (-1, 1):
            b.box((s * .354, .576, 1.922), (.658, .007, .667), 'clear')
        b.box((0, -1.368, 1.761), (1.416, .093, .976), 'lacquer', bevel=.023, tint=.776)
        for z in (1.449, 1.981, 2.224):
            b.box((0, -1.416, z), (1.411, .041, .043), 'lacquer', bevel=.005, tint=.634)
            b.box((0, -1.438, z), (1.382, .009, .011), 'brass', bevel=.003, tint=.741)
        for s in (-1, 1):
            b.rope(_rounded([(s * .143, -1.429, 1.719), (s * .216, -1.429, 1.807),
                             (s * .42, -1.429, 1.794), (s * .53, -1.429, 1.673),
                             (s * .446, -1.429, 1.598), (s * .344, -1.429, 1.663),
                             (s * .407, -1.429, 1.712)]), .008, 'brass', n=6, tint=.679)
        with b.transform((0, -1.439, 1.731), -pi/2):
            self.rosette((0,0,0), .121, 7, 'brass', 'copper', .714)
        b.box((0, -1.499, 1.113), (1.308, .321, .051), 'lacquer', bevel=.009, tint=.667)
        for s in (-1, 1):
            b.beam((s * .476, -1.341, .899), (s * .476, -1.611, 1.112),
                   .051, .057, 'iron', bevel=.005)
            b.box((s * .426, -1.581, 1.331), (.058, .049, .411), 'leather', bevel=.007)
            b.box((s * .426, -1.605, 1.359), (.063, .014, .045), 'brass', bevel=.004)
        with b.transform((0, -1.461, 1.139), 0, (1.714, .534, 1.05)):
            self.luggage((0, 0, 0))
        self.passenger_bench()

    def carriage_top(self):
        b = self.b
        def arch(rx, ry, z):
            points = []
            for j in range(49):
                a = tau * j / 48
                x, y = cos(a), sin(a)
                x = (abs(x) ** .365) * (1 if x >= 0 else -1) * rx
                y = (abs(y) ** .365) * (1 if y >= 0 else -1) * ry
                points.append((x, -.376 + y, z))
            return points
        rows = [arch(rx, ry, z) for rx, ry, z in (
            (.779, 1.067, 2.248), (.812, 1.112, 2.28), (.847, 1.154, 2.309),
            (.851, 1.152, 2.354), (.798, 1.074, 2.398), (.741, 1.016, 2.43),
            (.611, .831, 2.471), (.418,.617,2.496), (.144,.259,2.511))]
        _sheet(b, rows, 'lacquer', (.51,.52,.53))
        b.face(rows[0][:-1][::-1], 'leather', tint=.411)
        b.face(rows[-1][:-1], 'lacquer', tint=.515)
        for j in (1, 3):
            b.rope(rows[j], .0092, 'brass', n=6, tint=.653)
        # A lightweight gallery rail over the leather-covered crown.
        for s in (-1, 1):
            for k in (-1, 1):
                _spindle(b, (s * .574, -.376 + k * .683, 2.401),
                         (s * .574, -.376 + k * .683, 2.691), .017, 'brass', n=9, tint=.657)
                b.ball((s * .574, -.376 + k * .683, 2.696), .024, 'brass', n=8, rings=4)
        for z in (2.589, 2.682):
            path = [(-.583, .306, z), (-.583,-1.053,z), (.583,-1.053,z), (.583,.306,z)]
            b.rope(path, .0136, 'iron', n=7)
        for s in (-1, 1):
            _spindle(b, (s * .583, -.371, 2.461), (s * .583, -.371, 2.692),
                     .0115, 'brass', n=7, tint=.631)
        self.luggage((-.233, -.57, 2.505), .039, .658)
        self.textiles((.226, -.523, 2.504), .417, .562, .146, 'blue', -.039, .544)
        for x in (-.324, .183):
            b.rope([(x, -1.055, 2.683), (x, -.774, 2.748), (x, -.49, 2.775),
                    (x, -.266, 2.73), (x, .046, 2.491)],
                   .009, 'leather', n=5)

    def carriage(self):
        b = self.b
        self.running_gear(True)
        self.carriage_body()
        self.carriage_top()
        # Driver's box, roll of leather facing the knees, and the curved splash board.
        _rectangular_hull(b, [(.392, .351, .838, .983), (.431, .366, 1.111, .949),
                              (.524, .349, 1.409, .936), (.566, .328, 1.462, .928)],
                          'lacquer', .712, bevel=.048)
        b.box((0, .944, 1.483), (1.24, .619, .078), 'lacquer', bevel=.013, tint=.576)
        b.box((0, .964, 1.561), (1.157, .513, .138), 'leather', bevel=.061, tint=.54)
        b.box((0, .679, 1.677), (1.196, .103, .362), 'leather', bevel=.041, tint=.426)
        b.box((0, .615, 1.712), (1.249, .056, .266), 'lacquer', bevel=.015, tint=.784)
        _spindle(b, (-.581, 1.218, 1.564), (.581, 1.218, 1.564), .022, 'brass', n=10, tint=.391)
        b.box((0, 1.521, 1.041), (1.251, .693, .081), 'lacquer', bevel=.018)
        for j in range(5):
            b.box((0, 1.269 + j * .131, 1.088), (1.117, .027, .015), 'timber', bevel=.004)
        rows = []
        for i in range(8):
            u = i / 7
            y = 1.81 + .177 * u - .077 * u * u
            z = 1.038 + .419 * u
            rows.append([(.629 * (2 * j / 16 - 1), y - .091 * (2 * j / 16 - 1) ** 4,
                          z + .047 * u * cos(pi * j / 8)) for j in range(17)])
        _sheet(b, rows, 'leather', .49, (1.258,.443), flip=True)
        b.rope(rows[-1], .021, 'lacquer', n=7)
        for s in (-1, 1):
            for y, radius in ((-1.034,.687), (1.073,.487)):
                # A curved black mudguard with dual brass pinstripes.
                edge = []
                for j in range(31):
                    a = -.978 + 2.054 * j / 30
                    z = radius + (radius + .087) * cos(a)
                    q = y + (radius + .087) * sin(a)
                    edge.append([(s * .831, q, z - .005), (s * .866, q, z + .01),
                                 (s * 1.032, q, z + .011), (s * 1.071, q, z - .014)])
                _sheet(b, edge, 'lacquer', .496, (.259, radius * 2.05), flip=s < 0)
                b.rope([row[3] for row in edge], .0142, 'iron', n=7, tint=.653)
                b.rope([row[2] for row in edge], .006, 'brass', n=6, tint=.692)
                for j in (5, 20):
                    _, q, z = edge[j][1]
                    b.beam((s * .621, q, z - .084), (s * .859, q, z),
                           .031, .024, 'iron', bevel=.004)
            b.beam((s * .477, 1.13, .813), (s * .478, 1.709, 1.048),
                   .068, .076, 'iron', bevel=.006)
            b.beam((s * .683, .423, 1.579), (s * .914, .504, 1.758),
                   .037, .039, 'brass', bevel=.004, tint=.644)
            _spindle(b, (s * .912, .499, 1.706), (s * .912, .499, 1.801),
                     .017, 'iron', n=8)
            self.table_lamp((s * .911, .499, 1.926), .387)
            b.rope(_rounded([(s * .567, 1.173, 1.503), (s * .589, 1.17, 1.746),
                             (s * .591, 1.076, 1.782), (s * .594, .769, 1.775),
                             (s * .566, .686, 1.673)]), .017, 'brass', n=7, tint=.669)
            b.rope([(s * .376, 1.581, 1.446), (s * .408, 1.826, 1.411),
                    (s * .459, 1.927, 1.354), (s * .513, 1.73, 1.169)],
                   .0117, 'leather', n=6)
        self.textiles((.241, .972, 1.63), .44, .369, .075, 'green', -.249, .677)


    def blossom(self, loc, size=.077, rot=0., kind='rose', tint=1.):
        b, rng = self.b, self.r
        with b.transform(loc, rot, size):
            if kind == 'rose':
                for layer, count in enumerate((6, 5, 4)):
                    for j in range(count):
                        a = tau * (j + .149 * layer) / count + rng.uniform(-.069,.067)
                        rows = []
                        for k in range(5):
                            t = k / 4
                            reach = (.241 + .748 * t ** 1.254) * (1 - layer * .286)
                            rise = .196 * layer + (.377 + .289 * layer) * sin(.572 * pi * t)
                            row = []
                            for i in range(6):
                                u = i / 5 - .5
                                angle = a + u * (1.386 + .168 * layer) + .339 * t
                                radius = reach * (1 - .668 * u * u) + .076 * sin(3 * t + u)
                                z = rise - .297 * u * u - t ** 6 * .181 + .067 * sin(5*u + j)
                                row.append((radius * cos(angle), radius * sin(angle), z))
                            rows.append(row)
                        _sheet(b, rows, 'blossom', _dim(tint, rng.uniform(.71, 1.093) * (1 - .179 * layer)),
                               flip=True)
                b.ball((0, 0, .741), (.173,.173,.339), 'blossom', n=7, rings=5, tint=_dim(tint,.481))
            elif kind == 'daisy':
                for j in range(12):
                    a = tau * j / 12
                    reach = rng.uniform(.856, 1.169)
                    with b.transform(rot=a):
                        rows = []
                        for t, half in ((.131,.026), (.53,.113), (.873,.152), (.99,.084)):
                            z = .096 * sin(t * 3.94) + .178 * sin(j * 3.56) * t
                            rows.append([(t * reach, -half, z + .037), (t * reach, 0, z),
                                         (t * reach, half, z + .061)])
                        _sheet(b, rows, 'blossom', _dim(tint,rng.uniform(.758,1.089)), flip=True)
                b.ball((0,0,.086),(.31,.31,.142), 'fruit',n=9,rings=5,tint=(1.06,.624,.088))
                for j in range(7):
                    a = tau * j/7
                    b.ball((.19*cos(a),.19*sin(a),.186),.057,'straw',n=4,rings=3,tint=.849)
            else:
                for j in range(6):
                    a = j * tau / 6
                    rows=[]
                    for k in range(5):
                        t=k/4
                        r=.093 + .611 * sin(2.49*t)
                        row=[]
                        for i in range(5):
                            u=i/4 - .5
                            angle=a+u*1.727+.092*sin(j+t)
                            row.append((r*cos(angle),r*sin(angle),1.372*t-.179*u*u*t+.077*sin(j)))
                        rows.append(row)
                    _sheet(b,rows,'blossom',_dim(tint,.749 + .184 * sin(j * 2.39)))
                b.ball((0,0,.467),(.539,.539,.414),'blossom',n=7,rings=4,tint=_dim(tint,.738))
            _spindle(b,(0,0,-.094),(0,0,.046),.156,'leaf',n=6,tint=.687)

    def foliage(self, loc, angle, length, breadth, height, shape, tint):
        b, rng = self.b, self.r
        phase = rng.random() * tau
        bend = rng.uniform(-.151, .176)
        droop = rng.uniform(.157, .542) * length
        with b.transform(loc,angle):
            rows=[]
            for j in range(10):
                u=j/9
                if shape=='tulip':
                    reach=length * u**1.93
                    w=breadth * (.12 + .88 * sin(pi*u)**.736 * (1.314-u*.58))
                    z=height * sin(1.68*u) - droop*u**3
                elif shape=='daisy':
                    reach=length * u
                    w=breadth * (.054+sin(pi*u)*(.731+.253*cos(j*2.711)))
                    z=height*u + .271*length*sin(pi*u)-droop*u**3
                else:
                    reach=length * u
                    w=breadth * (.043+sin(pi*u)**.742 * (.936+.147*cos(j*3.273)))
                    z=height*u + .216*length*sin(pi*u)-droop*u**3
                edge=bend*u*u*length
                ridge=.198*w*sin(phase+u*5.16)
                rows.append([(reach,edge+w/2,z+ridge+.166*w),(reach,edge,z),
                             (reach,edge-w/2,z-ridge+.129*w)])
            _sheet(b,rows,'leaf',tint,(breadth,length))
            if shape=='rose' and length>.141:
                b.rope([(row[1][0],row[1][1],row[1][2]+.0012) for row in rows[:8]],
                       .0011,'leaf',n=3,tint=_dim(tint,1.597))

    def bouquet(self, loc, radius=.214, height=.353, kind='rose', count=11, colors=None):
        b, rng = self.b, self.r
        if colors is None:
            colors=((.368,.018,.015),(.748,.117,.151),(.731,.249,.226))
        with b.transform(loc, rng.random() * tau):
            blossom_radius = radius * (.824 if kind=='daisy' else .916) / sqrt(count)
            for i in range(count):
                a = 2.39996 * i + rng.uniform(-.112,.112)
                t = sqrt((i + .14)/count)
                x = radius * (cos(a) * t + .044*sin(a*4.786))
                y = radius * (sin(a) * t + .05*cos(a*2.221))
                z = height * (1.089 - .286 * t*t + rng.uniform(-.158,.151))
                mid = (.479*x+.124*radius*sin(i),.436*y+.105*radius*cos(i),.416*z)
                b.rope([(.217*x,.216*y,-.057),mid,(x,y,z)],.0034,'leaf',n=5,
                       tint=(.804,1.106,.674))
                self.blossom((x,y,z), blossom_radius * rng.uniform(.791,1.243),
                             (rng.uniform(-.317,.274), .862*t + rng.uniform(-.364,.341), a),
                             kind, rng.choice(colors))
                for j in range(2):
                    u=.111 + j*.379+rng.uniform(-.086,.154)
                    p=tuple(mid[k] + ((x,y,z)[k]-mid[k])*u for k in range(3))
                    if kind=='tulip' and j==1:
                        continue
                    self.foliage(p,a+(-1 if j else 1)*1.472,radius*rng.uniform(.291,.57),
                                 radius*rng.uniform(.156,.31),height*rng.uniform(.052,.339),
                                 kind,(.831,.965+.341*cos(i),.847))
            for i in range(count+2):
                a=i*2.39996+rng.uniform(-.158,.179)
                h=height*rng.uniform(.494,.941) if kind=='tulip' else height*rng.uniform(.113,.567)
                base=(.206*radius*cos(a),.206*radius*sin(a),-.011)
                self.foliage(base,a,radius*rng.uniform(.411,1.077),radius*rng.uniform(.196,.421),
                             h,kind,(.637,1.273+.354*sin(i*2.73),1.149))
            for i in range(count//3):
                a=2.4*i+.427
                x,y=radius*.832*cos(a),radius*.834*sin(a)
                z=height*rng.uniform(.573,1.28)
                _spindle(b,(.204*x,.204*y,-.036),(x,y,z),.0021,'leaf',n=4)
                r=blossom_radius*.286
                b.ball((x,y,z),(r,r,r*1.355),'blossom',n=6,rings=4,tint=rng.choice(colors))
                b.ball((x,y,z-r*.771),(r*.962,r*.97,r),'leaf',n=6,rings=3,tint=.679)

    def urn(self, loc, r=.227, h=.436, mat='pottery', tint=.84, handles=True):
        b = self.b
        with b.transform(loc):
            _turn(b, [(r * q, h * z) for q, z in (
                (.531,0),(.592,.045),(.576,.087),(.43,.123),(.369,.206),(.414,.259),
                (.783,.422),(.889,.551),(.926,.713),(.864,.828),(.886,.896),
                (.991,.927),(1,.975),(.977,1),(.821,.986),(.787,.943),(.709,.829))],
                  mat,tint,n=20,caps=True)
            _strap(b, .932*r, h*.707, h*.046, 'brass', .617, n=20)
            _strap(b, .991*r, h*.953, h*.033, 'brass', .688, n=20)
            _spindle(b,(0,0,h*.83),(0,0,h*.911),.781*r,'soil',n=16,tint=.639)
            if handles:
                for s in (-1,1):
                    b.rope(_rounded([(s*.861*r,0,h*.851),(s*1.11*r,0,h*.94),
                                     (s*1.231*r,0,h*.827),(s*1.03*r,0,h*.54),
                                     (s*.719*r,0,h*.398)]), .051*r, mat,n=6,tint=tint)

    def bistro_chair(self, loc, rot=0., coat=False, cap=False):
        b = self.b
        with b.transform(loc, rot):
            _strap(b, .218, .452, .047, 'timber', .693, n=28, thickness=.026)
            _loop(b, (0,0,.474), .209,.209,.011,'wood',tint=.607,n=28)
            _loop(b, (0,0,.189), .207,.207,.014,'timber',tint=.681,n=24)
            # Cane seating, woven in four directions.
            for k in range(4):
                with b.transform(rot=k*pi/4):
                    count=12 if k%2==0 else 9
                    for j in range(-count,count+1):
                        x=.183*j/count
                        y=sqrt(.202*.202-x*x)
                        b.box((x,0,.456+k*.0021),(.0059,2*y,.0022), 'oak',
                              tint=.741+.121*sin(j*.69+k))
            for s in (-1,1):
                pts=[(.189*s,-.167,.013),(.164*s,-.123,.223),
                     (.145*s,-.101,.378),(.146*s,-.127,.459)]
                b.rope(_rounded(pts),.0194,'timber',n=8,tint=.656)
                _spindle(b,(.19*s,-.168,0),(.186*s,-.166,.031),.021,'brass',n=7,tint=.476)
            outer=[(-.184,.189,.012),(-.146,.154,.234),(-.142,.155,.461),
                   (-.167,.182,.591),(-.198,.224,.849),(-.142,.239,.918),(-.039,.248,.951),
                   (.039,.248,.951),(.142,.239,.918),(.198,.224,.849),(.167,.182,.591),
                   (.142,.155,.461),(.146,.154,.234),(.184,.189,.012)]
            b.rope(_rounded(outer),.0191,'timber',n=8,tint=.723)
            inner=[(-.091,.167,.463),(-.141,.18,.587),(-.112,.209,.749),(-.053,.228,.816),
                   (.053,.228,.816),(.112,.209,.749),(.141,.18,.587),(.091,.167,.463)]
            b.rope(_rounded(inner),.0142,'timber',n=7,tint=.687)
            if cap:
                # A felt brim and grosgrain ribbon rest on the cane seat.
                with b.transform((0,-.011,.489),.249,(1.,.881,1.)):
                    _turn(b,[(.159,0),(.194,.017),(.198,.026),(.153,.021),(.104,.021),
                             (.101,.061),(.096,.121),(.077,.137),(.07,.133),(.029,.121)],
                          'sack', .511,n=26,caps=True)
                    _strap(b,.104,.056,.036,'blue',.661,n=28,taper=-.006)
                    b.box((-.101,.012,.057),(.009,.061,.033),'blue',bevel=.004,tint=.681)
            if coat:
                rows=[]
                for top, depth, half in ((.184,.309,.191),(.487,.316,.213),(.724,.307,.242),
                                         (.858,.292,.25),(.946,.277,.219),(.971,.234,.205),
                                         (.962,.201,.191),(.831,.16,.191),(.667,.132,.185),
                                         (.508,.092,.171),(.485,.013,.161)):
                    row=[]
                    for i in range(24):
                        u=i/23-.5
                        wav=.019*sin(34*u+4*top)+.009*sin(62*u-3*top)
                        row.append((2*half*u,depth+wav,top+.021*sin(7*u+3*top)))
                    rows.append(row)
                _sheet(b,rows,'blue',(.438,.542,.628),(.461,1.379))
                b.rope([row[0] for row in rows],.007,'blue',n=4,tint=.413)
                b.rope(rows[0],.006,'blue',n=5,tint=.463)
                for s in (-1,1):
                    sleeve=[(s*.149,.211,.869),(s*.253,.239,.811),(s*.277,.219,.689),
                            (s*.246,.131,.489),(s*.252,.073,.311)]
                    b.rope(_rounded(sleeve),.061,'blue',n=9,tint=(.422,.517,.599))
                    _spindle(b,(s*.252,.073,.311),(s*.252,.082,.351),.063,'blue',n=10,tint=.421)
                    for j in range(2):
                        b.ball((s*.265,.013,.323+j*.024),.009,'brass',n=6,rings=4,tint=.682)
                b.rope(_rounded([(-.129,.166,.845),(-.076,.184,.949),(-.07,.228,.989),
                                 (.066,.237,.993),(.123,.19,.929),(.121,.153,.855)]),
                       .027,'blue',n=8,tint=.467)

    def cafe_table(self, loc, radius=.506, fine=False):
        b = self.b
        with b.transform(loc):
            for j in range(3):
                with b.transform(rot=j*tau/3+.416):
                    b.rope(_rounded([(.043,0,.246),(.166,0,.212),(.239,0,.147),
                                     (.268,0,.053),(.324,0,.027)]), .029, 'iron',n=8,tint=.717)
                    b.ball((.327,0,.031),(.041,.038,.032),'iron',n=9,rings=5)
                    b.rope(_rounded([(.043,0,.552),(.162,0,.661),(.262,0,.701),(.332,0,.692)]),
                           .019, 'iron',n=7,tint=.772)
                    _loop(b,(.135,0,.584),.053,.066,.008,'iron',(pi/2,.198,0),n=14)
            _turn(b,[(.081,.098),(.102,.156),(.085,.226),(.061,.248),(.071,.274),
                     (.064,.303),(.046,.493),(.056,.556),(.073,.609),(.109,.647),
                     (.136,.681),(.249,.697)], 'iron',.769,n=14,caps=True)
            for z,r in ((.268,.075),(.516,.053),(.627,.094)):
                _strap(b,r,z,.015,'brass',.764,n=14)
            _spindle(b,(0,0,.692),(0,0,.724),radius-.024,'iron',n=40,tint=.612)
            if fine:
                profile=[(radius-.01,.719),(radius-.001,.725),(radius,.73),(radius,.746),
                         (radius-.002,.753),(radius-.005,.758),(radius-.009,.7605),
                         (radius-.014,.761),(radius-.052,.761)]
                _turn(b,profile,'marble',.921,n=144,caps=True)
                _strap(b,radius+.0019,.733,.012,'brass',.746,n=144)
                for height in (.727,.739):
                    _loop(b,(0,0,height),radius+.002,radius+.002,.0013,'brass',tint=.781,n=144,sides=5)
            else:
                _turn(b,[(radius-.01,.719),(radius,.729),(radius,.748),(radius-.008,.761)],
                      'marble',.921,n=52,caps=True)
                _strap(b,radius+.002,.733,.012,'brass',.746,n=52)

    def demitasse(self, loc, scale=1., angle=.0, full=.69):
        b = self.b
        with b.transform(loc, angle, scale):
            _turn(b,[(.039,.001),(.052,.006),(.081,.011),(.097,.019),(.097,.024),
                     (.092,.026),(.076,.021),(.049,.013),(.019,.012)],
                  'ceramic',1.077,n=24,caps=True)
            _loop(b,(0,0,.025),.092,.092,.0016,'brass',tint=.829,n=24,sides=4)
            _turn(b,[(.027,.012),(.034,.018),(.03,.022),(.041,.031),(.051,.049),
                     (.056,.081),(.054,.104),(.057,.109),(.051,.111),(.049,.104),
                     (.048,.059),(.039,.042),(.028,.036),(.014,.035)],
                  'ceramic',1.068,n=24,caps=True)
            _loop(b,(0,0,.109),.055,.055,.0019,'brass',tint=.817,n=24,sides=4)
            b.rope(_rounded([(.052,0,.088),(.078,0,.096),(.091,0,.086),(.089,0,.067),
                             (.063,0,.044),(.048,0,.043)]),.0062,'ceramic',n=7,tint=1.09)
            _strap(b,.056,.072,.007,'copper',.614,n=24)
            for j in range(10):
                a=j*tau/10
                b.ball((.054*cos(a),.054*sin(a),.087),(.0027,.0027,.0031),
                       'copper',n=5,rings=3,tint=.693)
            h=.043+.054*full
            _spindle(b,(0,0,h-.011),(0,0,h),.044+.004*full,'glass',
                     n=24,tint=(.815,.277,.142))
            _loop(b,(0,0,h+.0005),.041+.004*full,.041+.004*full,.0023,
                  'bread',tint=(.64,.549,.418),n=24,sides=5)
            for j in range(13):
                a=j*.132+.37
                b.ball((.04*cos(a),.04*sin(a),h+.001),.0021,'crumb',n=5,rings=3,tint=.624)
            b.ball((-.023,-.073,.028),(.027,.012,.0034),'steel',n=12,rings=5,rot=-.086)
            b.beam((-.007,-.075,.027),(.087,-.083,.03),.0068,.003,'steel',bevel=.001)
            b.ball((.091,-.084,.03),(.016,.005,.0023),'steel',n=8,rings=4)

    def pastry(self, loc, rot=0., jam=True):
        b, rng = self.b, self.r
        with b.transform(loc,rot):
            self.pottery((0,0,.001),.023,.123,kind='plate',mat='ceramic',tint=1.1)
            _loop(b,(0,0,.023),.114,.114,.0014,'brass',tint=.821,n=28,sides=4)
            if jam:
                outline=[(-.071,-.041),(-.047,-.05),(-.027,-.042),(.041,-.064),
                         (.063,-.036),(.073,-.003),(.068,.031),(.042,.061),(-.079,.018),
                         (-.066,.009),(-.081,-.004),(-.063,-.017),(-.071,-.041)]
                for i, (mat, tint, thickness) in enumerate((
                        ('bread',.24,.019),('crumb',1.1,.007),('bread',.32,.013),
                        ('fruit',(.423,.037,.029),.004),('crumb',1.162,.008),('bread',.281,.014),
                        ('fruit',(.199,.064,.024),.005))):
                    if i==0:
                        z=.011
                    upper=[(x,y,z+thickness+.0013*sin(35*x+67*y)) for x,y in outline]
                    _sheet(b,[[(x,y,z-.0013) for x,y in outline],upper],mat,tint,smooth=False)
                    b.face(upper[:-1],mat,tint=tint)
                    z+=thickness
                for x,y in ((.041,.021),(.047,-.008),(.027,-.023)):
                    _turn_cream=[(.011,.0),(.013,.004),(.01,.009),(.006,.014),(.002,.019)]
                    with b.transform((x,y,z)):
                        _turn(b,_turn_cream,'white',1.139,n=8,caps=True)
                b.ball((.012,.011,z+.011),(.011,.011,.012),'fruit',n=10,rings=5,tint=(.446,.014,.021))
            else:
                _turn(b,[(.06,.011),(.069,.021),(.072,.037),(.068,.049),(.052,.053)],
                      'bread',.88,n=21,caps=True)
                for j in range(16):
                    a=tau*j/16
                    b.ball((.055*cos(a),.055*sin(a),.055),(.012,.012,.009),
                           'crumb',n=6,rings=4,tint=1.019)
                for j in range(12):
                    a,r=2.4*j,.042*sqrt(j/12)
                    b.ball((r*cos(a),r*sin(a),.061),(.013,.012,.013),'fruit',n=7,rings=4,
                           tint=rng.choice(((.562,.03,.024),(.069,.023,.111))))
            for j in range(17):
                x=rng.uniform(-.095,-.061)
                y=rng.uniform(-.051,.042)
                b.ball((x,y,.015),(.0039,.002,.0024),'crumb',n=4,rings=3,tint=rng.uniform(.42,.938))
            # Small steel cake fork, laid across the near edge.
            b.box((-.011,-.083,.029),(.134,.007,.003),'steel',bevel=.001)
            b.ball((.058,-.083,.029),(.02,.007,.0024),'steel',n=7,rings=4)
            for i in (-1,0,1):
                b.beam((-.056,-.083,.029),(-.099,-.083+i*.006,.027),.0027,.0021,'steel')


    def newspaper(self, loc, rot=0.):
        """Folded district gazette. The ink follows the curled pages in local coordinates."""
        b, rng = self.b, self.r
        with b.transform(loc, rot):
            def point(x, y, offset=.00018):
                fold = .0037 * exp(-4631 * (x + .017) ** 2)
                lift = .007 * max(0, -x * 6.61) ** 4 + .0027 * sin(9 * y + 1.61)
                turn = .009 * max(0, -5.04*y) ** 6 * max(0, -6*x) ** 4
                return x, y, .0044 + fold + lift + turn + offset

            for j in range(4):
                edge = rng.uniform(-.004, .0014)
                sheet = [[point((i/18 - .5)*.337 + edge, (k/10 - .5)*.41 + .5*edge,
                                -.00085*(3-j)) for i in range(19)] for k in range(11)]
                _sheet(b, sheet, 'white', (.838,.773,.665), (.337,.41))
            def ink(start, end, thickness=.00084, tint=.839):
                x0,y0=start
                x1,y1=end
                length=hypot(x1-x0,y1-y0)
                if length < .00015:
                    return
                dx=-(y1-y0)*thickness/(2*length)
                dy=(x1-x0)*thickness/(2*length)
                count=max(1,round(length/.01))
                rows=[]
                for j in range(count+1):
                    t=j/count
                    x=x0+t*(x1-x0)
                    y=y0+t*(y1-y0)
                    rows.append([point(x-dx,y-dy,.0014),point(x+dx,y+dy,.0014)])
                _sheet(b,rows,'black',tint,smooth=False,flip=True)
            for y in (.134,.139,.185):
                ink((-.153,y),(.153,y),.0016)
            letters={
                'S':[(.94,.946),(.223,1),(.037,.726),(.859,.331),(.911,.024),(.043,.116)],
                'T':[(0,.971),(.998,.971),(.5,.971),(.5,.034)],
                'O':[(.181,.951),(.779,.95),(.963,.675),(.929,.187),(.66,.039),
                     (.184,.047),(.049,.303),(.074,.758),(.181,.951)],
                'H':[(.104,.977),(.104,.024),(.104,.499),(.873,.499),(.873,.026),(.873,.977)],
                'E':[(.902,.966),(.08,.966),(.08,.546),(.791,.546),(.08,.546),(.08,.054),(.94,.054)]}
            for j, char in enumerate('STOHESS'):
                x=-.089+j*.026
                strokes=[(x+.017*u+.003*v,.147+.029*v) for u,v in letters[char]]
                for a,c in zip(strokes,strokes[1:]):
                    ink(a,c,.0034)
                for u,v in (strokes[0],strokes[-1]):
                    ink((u-.003,v),(u+.004,v),.0018)
            # Four narrow columns and a little engraved skyline.
            for i in range(4):
                x0=-.153 + i*.077
                if i:
                    ink((x0-.003,-.188),(x0-.003,.126),.00042)
                for line in range(46):
                    y=.121 - .00672*line
                    if i in (1,2) and .036<y<.109:
                        continue
                    x=x0
                    width=.00219 if line in (0,1,19,37) else .00119
                    stop=x0+rng.uniform(.052,.071)
                    while x<stop:
                        end=min(x+rng.uniform(.006,.026),x0+.071)
                        ink((x,y),(end,y),width*rng.uniform(.718,1.264),rng.uniform(.716,1.64))
                        x=end+rng.uniform(.0016,.0039)
            ink((-.076,.039),(.069,.039),.0012)
            ink((-.076,.104),(.069,.104),.0012)
            for j in range(34):
                x=-.074+j*.0041
                y=.061+.031*exp(-(.72*j-12.33)**2) + .009*abs(sin(j*.621))
                ink((x,.046),(x,y),.0021)
                ink((x-.001,.048),(x-.005,y-.001),.00052)
            # Abandoned round spectacles have separate lenses, folded temples and bridge.
            with b.transform((-.014,-.029,.02), .192):
                for s in (-1,1):
                    x=.033*s
                    _loop(b,(x,0,0),.025,.023,.00189,'brass',tint=.473,n=18)
                    b.cyl((x,0,-.001),(x,0,.001),.0231,'clear',n=19)
                    b.rope([(s*.058,0,.001),(s*.064,-.006,-.01),
                            (-s*.028,-.014,-.013),(-s*.057,-.027,-.011)],
                           .0016,'brass',n=5,tint=.457)
                b.rope([(-.009,.002,0),(0,.007,.004),(.009,.002,0)],.0017,'brass',n=6,tint=.68)

    def parasol(self, loc):
        b = self.b
        with b.transform(loc):
            _spindle(b,(0,0,.114),(0,0,2.769),.025,'wood',n=12,tint=.682)
            _turn(b,[(.071,1.928),(.074,1.966),(.048,1.994),(.043,2.072),
                     (.061,2.089),(.051,2.133)],'brass',.579,n=12,caps=True)
            ribs,r=10,1.181
            def shade(t,j,u):
                a=(j+u)*tau/ribs
                slack=sin(pi*u)
                radius=(r-.027*slack)*t
                height=2.724-.416*t-.123*t*t-.063*slack*t-.017*sin(7*u+t)*t
                return radius*cos(a),radius*sin(a),height
            for j in range(ribs):
                a=tau*j/ribs
                x,y=cos(a),sin(a)
                b.beam((.022*x,.022*y,2.684),(.59*x,.59*y,2.456),.021,.022,'oak')
                b.beam((.59*x,.59*y,2.456),(1.174*x,1.174*y,2.155),.021,.022,'wood')
                b.beam((.022*x,.022*y,2.091),(.591*x,.591*y,2.454),.013,.016,'brass')
                rows=[[shade(.014+.986*i/10,j,k/10) for k in range(11)] for i in range(11)]
                _sheet(b,rows,'canvas',.811+.082*sin(j*3.1),(.719,1.37),flip=True)
                b.rope([row[0] for row in rows],.0046,'rope',n=5,tint=.693)
                skirt=[]
                for t in (0,.149,.72,.794,.93,1):
                    row=[]
                    for i,(x,y,z) in enumerate(rows[-1]):
                        u=i/10
                        flap=t*(.024+.008*cos(u*26+j))
                        row.append((x*(1+flap),y*(1+flap),z-t*(.121+.031*sin(u*pi))))
                    skirt.append(row)
                _sheet(b,skirt[:3],'canvas',.798)
                _sheet(b,skirt[2:4],'red',.629)
                _sheet(b,skirt[3:],'canvas',.742)
                b.rope(skirt[-1],.0051,'red',n=5,tint=.529)
                x,y,z=skirt[-1][0]
                _spindle(b,(x,y,z),(x,y,z-.041),.0044,'rope',n=5)
                b.cyl((x,y,z-.036),(x,y,z-.081),.0065,'red',n=6,r2=.0143,tint=.65)
            _turn(b,[(.071,2.696),(.079,2.722),(.068,2.752),(.031,2.777),(.009,2.841)],
                  'brass',.663,n=14,caps=True)

    def silver_pot(self, loc, rot=0.):
        b = self.b
        with b.transform(loc, rot):
            _turn(b,[(.052,0),(.068,.008),(.062,.031),(.084,.069),(.079,.126),
                     (.064,.174),(.071,.204),(.055,.217),(.048,.228),(.017,.235)],
                  'steel',.844,n=24,caps=True)
            for r,z in ((.068,.016),(.082,.081),(.072,.206)):
                _strap(b,r+.002,z,.006,'brass',.857,n=24,thickness=.003)
            b.ball((0,0,.246),.016,'timber',n=10,rings=5,tint=.574)
            b.rope(_rounded([(-.054,0,.171),(-.113,0,.212),(-.136,0,.173),(-.13,0,.113),
                             (-.116,0,.062),(-.066,0,.066)]),.0121,'timber',n=8,tint=.569)
            segments=_rounded([(.049,.076,.033),(.093,.078,.029),(.114,.103,.023),
                               (.121,.153,.017),(.139,.201,.014),(.164,.214,.019)])
            rows=[]
            for j,(x,z,r) in enumerate(segments):
                a=segments[max(0,j-1)]
                c=segments[min(len(segments)-1,j+1)]
                pitch=atan2(c[1]-a[1],c[0]-a[0])
                rows.append([(x-v*sin(pitch),u,z+v*cos(pitch)) for u,v,_ in _circle(r,0,16)])
            _sheet(b,rows,'steel',.883)
            b.rope(rows[-1],.0017,'brass',n=5,tint=.892)
            b.face(rows[-1][:-1],'black')

    def balustrade(self):
        b=self.b
        y=1.546
        for x in (-2.154,-.726,.726,2.154):
            b.box((x,y,.497),(.057,.057,.996),'iron',bevel=.004)
            b.box((x,y,.128),(.143,.147,.256),'granite',bevel=.012)
            b.ball((x,y,1.019),.048,'brass',n=10,rings=5,tint=.576)
        for z in (.198,.794,.916):
            b.box((0,y,z),(4.362,.042,.039),'iron',bevel=.004)
        for j in range(21):
            x=(j-10)*.202
            _spindle(b,(x,y,.184),(x,y,.938),.0107,'iron',n=6)
            for s in (-1,1):
                b.rope(_rounded([(x,y,.261),(x+s*.044,y,.429),(x+s*.088,y,.504),
                                 (x+s*.066,y,.678),(x+s*.019,y,.697),
                                 (x+s*.023,y,.626)],1),.0079,'iron',n=5)

    def coffee(self):
        b=self.b
        self.balustrade()
        self.cafe_table((.913,-.284,0),.554,fine=self.seed==8)
        self.bistro_chair((.229,-.631,0),2.057)
        self.bistro_chair((1.731,-.209,0),-1.494,coat=True)
        if self.seed==8:
            # A guest pulled this chair sideways. Clear the silver spout in both close views.
            self.bistro_chair((1.174,.534,0),-.334)
        else:
            self.bistro_chair((1.034,.534,0),-.132)
        self.cafe_table((-1.129,.048,0),.496)
        self.parasol((-1.129,.048,0))
        self.bistro_chair((-1.899,.121,0),1.476)
        self.bistro_chair((-1.164,.872,0),.073)
        self.bistro_chair((-.909,-.731,0),-2.869,cap=True)
        with b.transform((.913,-.284,.761)):
            self.newspaper((-.299,.011,.001),-.178)
            if self.seed==8:
                # Only the newspaper table in the east square receives near china.
                from refreshment import service
                service(self)
            else:
                self.demitasse((.064,-.241,0),1.056,-.427)
                self.demitasse((.389,.174,0),.966,.486,.381)
                self.pastry((.27,-.049,.001), .416)
                self.silver_pot((.082,.319,0),.194)
                self.pottery((-.039,.091,.001),.067,.071,.061,'bowl','ceramic',1.096)
                for i in range(13):
                    a=i*2.39996
                    r=.048*sqrt((i+.1)/13)
                    b.box((r*cos(a)-.039,r*sin(a)+.091,.045+.025*(1-r/.05)),
                          (.018,.019,.016),'white',rot=(.119,.064,a),bevel=.0012)
                for x,y in ((.219,-.271),(.296,-.296),(.247,-.319)):
                    _spindle(b,(x,y,0),(x,y,.003),.015,'brass',n=12,tint=.642)
                    _spindle(b,(x,y,.002),(x,y,.004),.0101,'brass',n=10,tint=.814)
                for j in range(21):
                    x=.266+self.r.uniform(-.097,.111)
                    y=-.159+self.r.uniform(-.073,.044)
                    b.ball((x,y,.002),(.0038,.0019,.002),'crumb',n=4,rings=3,tint=.637,rot=2.4*j)
        with b.transform((-1.129,.048,.761)):
            self.demitasse((-.209,-.153,0),.996,-2.779,.116)
            self.demitasse((.159,.266,0),.986,-.312,.813)
            self.pastry((.18,-.131,0), -.96, False)
            self.urn((-.139,.216,0),.061,.149,'ceramic',.996,False)
            self.bouquet((-.139,.216,.146),.114,.143,'daisy',7,
                         ((1.016,1.034,1.03),(1.013,.532,.216)))
        self.urn((1.836,1.054,0),.267,.714,'granite',.782)
        self.bouquet((1.836,1.054,.699),.314,.421,'rose',13,
                     ((.418,.014,.024),(.78,.123,.147),(.931,.381,.341)))


    def flower_shelter(self):
        b = self.b
        for sign in (-1,1):
            x = sign * 2.157
            for y,z in ((-1.142,2.402),(1.338,2.854)):
                b.box((x,y,z/2),(.088,.092,z),'shutter',bevel=.006,tint=.719)
                b.box((x,y,.124),(.198,.196,.248),'granite',bevel=.015)
                for dz in (.297,z-.072):
                    b.box((x,y,dz),(.097,.099,.046),'brass',bevel=.006,tint=.612)
                b.beam((x,y,z-.427),(x-sign*.379,y,z-.049),.056,.069,'wood',bevel=.004,tint=.668)
                b.beam((x,y,z-.487),(x,y-.474*(1 if y>0 else -1),z+(-.119 if y>0 else .055)),
                       .061,.06,'wood',bevel=.004,tint=.699)
            b.beam((x,-1.257,2.362),(x,1.403,2.842),.071,.088,'timber',bevel=.004)
            b.box((x,.088,.347),(.055,2.471,.076),'wood',bevel=.004)
            b.rope([(x,-1.139,2.056),(x,.037,1.971),(x,1.333,2.179)],
                   .0092,'rope',n=6,tint=.687)
        for y,z in ((-1.142,2.366),(1.338,2.816)):
            b.box((0,y,z),(4.521,.094,.096),'timber',bevel=.007)
        b.box((0,1.338,1.174),(4.34,.074,.084),'wood',bevel=.005)
        for j in range(6):
            b.box((0,1.405,.091+j*.178),(4.331,.066,.162),'shutter',bevel=.005,
                  tint=.584+.184*sin(j*2.36))

        def top(u,v):
            x = (u - .5) * 4.546
            y = -1.281 + v * 2.791
            slack = sin(pi*v)
            z = 2.471 + .501*v - .201*slack*sin(pi*u)
            z -= .021*(1.-sin(pi*u))*abs(2.*v-1.)
            z += .019*sin(41*u + 4*v) * slack + .008*sin(133*u-3*v)
            return x,y,z

        def skirt(u,t):
            x,y,z=top(u,0.)
            x += .027*t + .007*sin(55*u)
            y -= t*(.041+.031*sin(41*u+.431*t)) + .032
            z -= t*(.178+.019*sin(18*u)-.036*cos(24*pi*u))
            return x,y,z
        for j in range(12):
            us=[(j+i/10)/12 for i in range(11)]
            mat = 'green' if j % 3==0 else 'sail'
            tint = .793+.127*sin(j*4.16)
            rows=[[top(u,k/18) for u in us] for k in range(19)]
            _sheet(b,rows,mat,tint,(.379,2.846))
            b.rope([row[0] for row in rows],.0045,'sack',n=4,tint=.771)
            rows=[rows[0]]+[[skirt(u,t) for u in us] for t in (.048,.241,.612,.779,.865,1)]
            _sheet(b,rows[:5],mat,tint,(.379,.17),flip=True)
            _sheet(b,rows[4:6],'sail' if mat=='green' else 'green',tint,flip=True)
            _sheet(b,rows[5:],mat,tint,flip=True)
            b.rope(rows[-1],.0046,mat,n=5,tint=.641)
        for side in (0,1):
            b.rope([top(side,j/18) for j in range(19)],.009,'rope',n=5)
        for j in range(3):
            x = -1.682 + j*.406
            _spindle(b,(x,-1.139,2.353),(x,-1.139,2.051-.039*j),.004,'rope',n=5)
            self.bunch((x,-1.139,2.077-.041*j),.313+.034*sin(j),.082,
                       (.184,.074*sin(j),.722*j),herb='leaf')
        self.lantern((1.795,-1.132,1.988),.331)
        _spindle(b,(1.795,-1.132,2.031),(1.795,-1.132,2.367),.006,n=5)

    def flower_pail(self, loc, r=.169, h=.317, mat='copper'):
        b=self.b
        with b.transform(loc):
            _turn(b,[(.654*r,0),(.697*r,.021),(.957*r,h-.039),(r,h-.028),
                     (r,h-.012),(.986*r,h),(.948*r,h-.005),(.941*r,h-.037),
                     (.703*r,.042)],mat,.639,n=16,caps=True)
            _strap(b,r+.003,h-.019,.009,'iron',.724,n=16)
            _strap(b,.692*r,.014,.027,'iron',.718,n=16)
            b.cyl((0,0,h*.736),(0,0,h*.94),r*.851,'puddle',n=16)
            pts=[(1.018*r*cos(j*pi/16),-.937*r*sin(j*pi/16),h*.813-.673*r*sin(j*pi/16))
                 for j in range(17)]
            b.rope(pts,.005,'iron',n=5)
            _spindle(b,pts[7],pts[9],.012,'wood',n=8,tint=.613)

    def watering_can(self, loc, rot=0.):
        b=self.b
        with b.transform(loc,rot):
            _turn(b,[(.167,0),(.187,.021),(.182,.275),(.157,.322),(.106,.346),
                     (.103,.378),(.089,.381),(.089,.299)],
                  'copper',.735,n=24,caps=True)
            for z in (.031,.067,.26):
                _strap(b,.19,z,.01,'brass',.582,n=24)
            b.rope(_rounded([(.135,0,.319),(.141,0,.501),(.028,0,.543),(-.118,0,.534),
                             (-.198,0,.479),(-.233,0,.311),(-.278,0,.269),(-.284,0,.107),
                             (-.183,0,.087)]),.0174,'copper',n=8,tint=.775)
            b.cyl((.143,0,.081),(.444,0,.363),.049,'copper',n=16,r2=.023,smooth=True)
            b.cyl((.439,0,.357),(.487,0,.407),.023,'brass',n=16,r2=.071,tint=.574)
            with b.transform((.487,0,.407),(0,.741,0)):
                for j in range(29):
                    a,r=j*2.39996,.058*sqrt(j/29)
                    _spindle(b,(r*cos(a),r*sin(a),-.002),(r*cos(a),r*sin(a),.003),.003,'black',n=5)

    def shears(self, loc, rot=0.):
        b=self.b
        with b.transform(loc,rot):
            for sign in (-1,1):
                z=(sign+1)*.003+.006
                _loop(b,(-.101,.031*sign,z),.04,.022,.0062,'iron',(.0,.0,-.31*sign))
                b.beam((-.075,.023*sign,z),(.018,-.005*sign,z),.011,.006,
                       'steel',bevel=.001,tint=.667)
                b.face([(-.003,-.007*sign,z),(.046,-.024*sign,z),
                        (.125,-.028*sign,z),(.031,-.001*sign,z)],'steel',tint=.782)
            _spindle(b,(0,0,0),(0,0,.019),.009,'brass',n=8)

    def flowers(self):
        b,rng=self.b,self.r
        roses=((.389,.023,.026),(.819,.053,.031),(.604,.044,.019))
        blush=((.917,.311,.275),(.998,.509,.431),(.866,.201,.229))
        cream=((1.,.962,.821),(.996,.813,.668),(.968,.996,.986))
        yellow=((1.,.688,.067),(.982,.396,.041),(.993,.841,.168))
        violet=((.284,.122,.411),(.546,.361,.794),(.323,.294,.591))
        self.flower_shelter()
        self.trestle((0,1.001,0),4.012,.701,.851,finish='shutter')
        self.trestle((0,-.138,0),3.972,.873,.694,finish='wood')
        self.table_linen((.418,-.14,.694),1.357,.884,.372,'sail','green')
        # Tall, stepped pots against the rear slat screen.
        back=[('rose',blush,.578),('daisy',cream,.426),('tulip',roses,.632),
              ('rose',cream,.497),('tulip',violet,.584),('daisy',yellow,.466)]
        for i,(kind,colors,h) in enumerate(back):
            x=-1.663+i*.666
            vessel='pottery' if i in (0,3,5) else 'granite' if i==1 else 'ceramic'
            self.urn((x,1.019,.852),.214,h,vessel,rng.uniform(.688,.972))
            self.bouquet((x,1.02,.85+h),.251,.416+.088*sin(i*1.193),kind,
                         15 if kind=='rose' else 22,colors)
        front=[(-1.631,.077,.373,'tulip',cream),(-1.043,-.214,.314,'rose',roses),
               (-.517,.094,.359,'daisy',violet),(.517,.061,.423,'rose',blush),
               (1.216,-.096,.376,'tulip',yellow),(1.73,.101,.412,'rose',cream)]
        for i,(x,y,h,kind,colors) in enumerate(front):
            self.flower_pail((x,y,.702),.171,h,'copper' if i%3 else 'steel')
            self.bouquet((x,y,.697+h),.228,.339+.064*sin(6.882*i),kind,
                         17 if kind=='rose' else 21,colors)
        self.shears((.174,-.407,.703),-.079)
        self.pottery((-.014,.064,.704),.248,.108,-.114,'jug','pottery',.769,fine=True)
        for i in range(3):
            x=.617+i*.113
            with b.transform((x,-.403,.707)):
                _spindle(b,(0,0,0),(0,0,.124),.017,'wood',n=9)
                _spindle(b,(0,0,.015),(0,0,.106),.041,('red','green','sack')[i],n=12)
                for z in (.006,.114):
                    _spindle(b,(0,0,z-.006),(0,0,z+.006),.046,'wood',n=12,tint=.811)
        # A half-finished bouquet rests across unfastened brown wrapping paper.
        b.face([(-.741,-.531,.713),(-.228,-.533,.713),(-.116,-.249,.713),(-.683,-.207,.713)],
               'sack', tint=.786)
        for j in range(5):
            x=-.598+.039*(j%2)
            y=-.287-.056*j
            z=.758+.019*sin(3.514*j)
            b.rope([(-.13,-.397+.008*j,.721),(-.32,-.393+.018*j,.727),(x,y,z)],
                   .0034,'leaf',n=5,tint=.727)
            self.blossom((x,y,z),.046,(-.247,-.663,.157*j),'rose',blush[j%3])
        self.box_crate((-1.424,-1.074,.004),.787,.638,.436,.042,'wood',sealed=True)
        self.willow((-1.406,-1.077,.463),.274,.258,.145,handles=True,large=True)
        self.bouquet((-1.404,-1.077,.684),.293,.248,'daisy',27,cream)
        self.urn((-.78,-1.016,.004),.211,.439,'pottery',.844)
        self.bouquet((-.781,-1.014,.424),.236,.296,'rose',17,roses)
        self.willow((-.212,-1.17,.002),.217,.244,.061,handles=True)
        self.bouquet((-.216,-1.172,.228),.204,.302,'tulip',17,violet)
        self.urn((.793,-1.053,.002),.237,.529,'ceramic',.698)
        self.bouquet((.791,-1.052,.529),.257,.293,'rose',16,yellow)
        self.watering_can((1.487,-1.069,.004),-.473)
        self.willow((1.702,-.748,.003),.179,.189,.334,handles=False,compact=True)
        for i in range(64):
            x,y=rng.uniform(-1.93,1.889),rng.uniform(-1.659,-.79)
            a=rng.random()*tau
            if i%3:
                col=rng.choice((roses,cream,blush,yellow))[i%3]
                self.leaf((x,y,.005),.034,.026,(0,-.149,a),col,.007,'blossom')
            else:
                self.leaf((x,y,.004),.071,.037,a,.529,.004)
