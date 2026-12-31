"""Shared outbuildings and open-air workspaces for the block interiors."""

from math import atan2, cos, hypot, pi, sin, tau

from life import Workshop, _circle, _sheet, _spindle


class Yard(Workshop):
    def fence(self):
        b, rng = self.b, self.r
        height = 1.186
        for x in (-2.159, -.713, .722, 2.159):
            b.box((x, 1.359, height / 2), (.119, .122, height), 'timber', bevel=.008,
                  tint=rng.uniform(.733, 1.044))
            b.cyl((x, 1.359, height - .018), (x, 1.359, height + .071),
                  .081, 'wood', n=4, r2=.009)
        for z in (.294, .729, 1.029):
            b.box((0, 1.284, z), (4.538, .067, .112), 'wood', bevel=.006,
                  tint=rng.uniform(.618, .924))

    def roof(self, shed):
        b, rng = self.b, self.r
        # Rain falls to the front eave, clear of the rear screen.
        front, back = (2.186, 3.061) if shed else (2.107, 2.831)
        fy, by = -1.458, 1.514
        slope = atan2(back - front, by - fy)
        length = hypot(back - front, by - fy)
        for sign in (-1, 1):
            for y, z in ((-1.13, front + .021), (1.237, back - .154)):
                x = 2.042 * sign
                b.box((x, y, z * .5), (.158, .151, z), 'timber', bevel=.006)
                b.box((x, y, .13), (.253, .257, .26), 'granite', bevel=.02)
                b.beam((x, y, z - .596), (x - sign * .519, y, z - .089),
                       .079, .106, 'wood', bevel=.005, tint=.727)
                inner = y - .459 if y > 0 else y + .459
                b.beam((x, y, z - .721),
                       (x, inner, front - .083 + (inner - fy) * (back - front) / (by - fy)),
                       .083, .095, 'wood', tint=.719)
                _spindle(b, (x, y - .083, z - .516), (x, y - .071, z - .516), .017, n=6)
        for y in (-1.13, 1.237):
            z = front + (back - front) * (y - fy) / (by - fy)
            b.box((0, y, z - .133), (4.444, .133, .161), 'timber', bevel=.007)
        for i in range(8):
            x = .64 * (i - 3.5)
            b.beam((x, fy, front - .053), (x, by, back - .053),
                   .087, .118, 'wood', bevel=.005, tint=rng.uniform(.61, .844))
        for y, z in ((fy, front), (by, back)):
            b.box((0, y, z + .011), (4.677, .084, .156), 'timber', bevel=.006)
        with b.transform((0, (fy + by) / 2, (front + back) / 2), (slope, 0, 0)):
            b.box((0, 0, .025), (4.557, length + .08, .046), 'plank', tint=.718)
            if shed:
                for j in range(3):
                    x0 = -2.334 + 1.556 * j
                    x1 = x0 + 1.556
                    y0, y1 = -length / 2 - .069, length / 2 + .079
                    z = .071 + rng.uniform(-.002, .001)
                    b.face([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)],
                           'tile', tint=.725, uv=[(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
                for i in range(24):
                    x = (i - 11.5) * .194
                    b.box((x, -length / 2 - .011, .062), (.188, .124, .046),
                          'clay', rot=(.054, 0, 0), tint=rng.uniform(.599, .961))
            else:
                for j in range(11):
                    for i in range(16):
                        x = (i - 7.5) * .287
                        y = (j - 5) * .276 + rng.uniform(-.016, .016)
                        b.box((x, y, .071), (.283, .36, .027), 'shingle',
                              rot=(-.127, 0, rng.uniform(-.014, .018)),
                              tint=rng.uniform(.477, .832))
            for sign in (-1, 1):
                b.box((sign * 2.304, 0, .071), (.072, length + .155, .132),
                      'timber', bevel=.005)
        for x in (-1.713, 0, 1.713):
            b.box((x, 1.249, (back - .264) * .5), (.091, .092, back - .264),
                  'wood', tint=.749)
        for j in range(13):
            z = .143 + j * .19
            b.box((0, 1.341, z), (4.179, .056, .177), 'wood', tint=rng.uniform(.534, .976))

    def bench(self, loc, angle=0, width=1.91):
        b = self.b
        with b.transform(loc, angle):
            for sign in (-1, 1):
                b.box((sign * width * .368, 0, .198), (.087, .337, .397),
                      'timber', bevel=.005)
                b.box((0, sign * .106, .424), (width, .206, .069),
                      'wood', bevel=.005, tint=.689 if sign < 0 else .961)
            b.box((0, 0, .209), (width * .774, .084, .081), 'wood')

    def shed(self):
        b = self.b
        self.roof(True)
        self.bench((-.669, .856, 0), width=2.111)
        self.bench((-.704, -.845, 0), angle=-.064, width=1.817)
        self.trestle((-.687, .016, 0), w=2.134, d=.794, h=.786)
        self.chair((.721, .093, 0), h=.449, rot=.17)
        self.pottery((-.938, .141, .787), .279, .107, -.649, 'jug', 'pottery', .837)
        self.pottery((-.446, -.141, .789), .118, .066, -.681, 'cup', 'ceramic', .87)
        b.box((-.222, .067, .799), (.432, .219, .024), 'oak', rot=.118, bevel=.006)
        b.box((1.211, .905, .613), (1.104, .445, .07), 'wood', bevel=.006)
        for x in (.771, 1.681):
            b.box((x, .909, .291), (.081, .354, .584), 'wood')
        self.cask((1.214, .899, .651), .311, .165, .173, True, True)
        b.box((0, 1.138, 1.95), (3.689, .098, .086), 'timber', bevel=.004)
        for x in (-1.364, -.823, -.359, .144, .661, 1.332):
            _spindle(b, (x, 1.157, 1.949), (x, .944, 1.989), .018, 'oak', n=6)
        for i, x in enumerate((-.823, .661)):
            self.apron((x, .981, 1.979), .437, .72 + i * .156, ('blue', 'sack')[i])

    def apron(self, loc, width, height, mat):
        b = self.b
        rows = []
        for i in range(9):
            t = i / 8
            row = []
            for j in range(14):
                u = j / 13
                x = width * (u - .5) * min(.22 + 1.986 * t, 1)
                y = -.076 * t + .027 * sin(23.14 * u + 2.12 * t)
                z = -height * t + .041 * sin(6.13 * u) * t
                row.append((x, y, z))
            rows.append(row)
        with b.transform(loc):
            _sheet(b, rows, mat, .823, (width, height), flip=True)
            b.rope(rows[-1], .005, mat, n=4, tint=.695)

    def bundle(self, loc, h=.778, r=.303, rot=0):
        b, rng = self.b, self.r
        with b.transform(loc, rot):
            rows = []
            for t, scale in ((0, .741), (.052, .894), (.337, 1), (.558, .774), (.736, .817),
                             (.877, .928), (1, .471)):
                row = []
                for j in range(15):
                    a = j * tau / 14
                    radius = r * scale * (1 + .086 * sin(4 * a + t * 11))
                    row.append((radius * cos(a), radius * sin(a), h * t * (1 + .051 * cos(6 * a))))
                rows.append(row)
            _sheet(b, rows, 'straw', rng.uniform(.612, .991), (r * tau, h), smooth=False)
            b.face(rows[-1][:-1], 'straw', tint=.841)
            b.rope(_circle(r * .817, h * .541, 14), .0114, 'rope', n=4, tint=.474)
            for j in range(26):
                a = j * tau / 26
                x, y = cos(a) * r, sin(a) * r
                z = h * rng.uniform(.868, 1.14)
                b.face([(.632 * x, .632 * y, h * .517),
                        (.696 * x - .014, .696 * y + .014, h * .542),
                        (1.076 * x + .035, 1.068 * y, z)], 'straw', tint=rng.uniform(.664, 1.1))

    def hay(self):
        b, rng = self.b, self.r
        self.roof(False)
        for j in range(2):
            for i in range(4):
                self.bundle((-1.728 + .638 * i, -.031 + .653 * j, 0), rng.uniform(.819, 1.211),
                            .297, .599 * j - .84 * i)
        self.bundle((-1.511, .369, 1.031), .972, .302, (0, 1.517, .068))
        self.bundle((-.521, .383, 1.019), .929, .281, (0, 1.568, .066))
        for j in range(3):
            with b.transform((.674 + .276 * j, .524, .007), (-.224, -.139 + .089 * j, 0)):
                _spindle(b, (0, 0, .131), (0, 0, 1.812 + .176 * j), .022, 'oak', n=7)
                if j == 0:
                    b.box((0, 0, .164), (.219, .038, .321), 'iron', bevel=.017)
                else:
                    b.box((0, 0, .371), (.222, .028, .027), 'iron', bevel=.005)
                    for k in range(4):
                        x = -.101 + k * .069
                        b.cyl((x, -.066, 0), (x, 0, .372), .003, 'iron', n=5, r2=.009)
        with b.transform((1.581, .411, 0), (-.257, .13, 0)):
            for s in (-1, 1):
                b.box((s * .227, 0, 1.219), (.057, .071, 2.436), 'wood', bevel=.005)
            for j in range(8):
                b.box((0, 0, .191 + j * .287), (.495, .059, .052), 'oak', tint=.691)
        self.box_crate((.876, -.634, 0), .638, .484, .382, -.144, 'wood')
        self.coil((1.54, -.652, 0), .164, 3, .017)

    def pen(self):
        b = self.b
        self.fence()
        for sign in (-1, 1):
            x = sign * 2.162
            b.box((x, .149, .577), (.123, .122, 1.154), 'timber', bevel=.006)
            for z in (.452, .996):
                b.box((x, .769, z), (.071, 1.308, .103), 'wood', bevel=.006)
            b.beam((x, .163, .171), (x, 1.347, 1.033), .045, .069, 'wood')
        # Covered manger along the back fence, with open access from three sides.
        for x in (-1.866, -.087):
            b.box((x, .663, .497), (.098, .097, .994), 'timber', bevel=.005)
        for j in range(10):
            x = -1.798 + j * .181
            b.beam((x, .788, .368), (x, .511, 1.014), .043, .058, 'wood', tint=.833)
        b.box((-.969, .514, 1.011), (1.942, .084, .074), 'oak', bevel=.005)
        b.box((-.967, .902, .347), (1.815, .483, .084), 'timber', bevel=.005)
        for j in range(4):
            self.bundle((-1.586 + j * .416, .933, .391), .562 + .09 * sin(2 * j), .211, -.244 * j)
        # Canted stave trough and iron bands.
        with b.transform((.784, -.167, 0), -.229):
            for x in (-.71, .71):
                b.box((x, 0, .126), (.141, .686, .252), 'timber', bevel=.008)
                b.box((x, 0, .426), (.078, .618, .394), 'wood', bevel=.01)
                for s in (-1, 1):
                    b.box((x, s * .289, .442), (.068, .038, .421), 'iron',
                          rot=(-s * .334, 0, 0), bevel=.004)
            b.box((0, 0, .266), (1.61, .489, .081), 'wood', bevel=.005)
            for s in (-1, 1):
                b.box((0, s * .261, .438), (1.607, .069, .396), 'wood',
                      rot=(-s * .334, 0, 0), bevel=.006)
            b.face([(-.66, -.23, .483), (.66, -.23, .483),
                    (.66, .23, .483), (-.66, .23, .483)], 'puddle')
        self.cask((1.303, .852, 0), .689, .309, .167, True, False)
        self.coil((1.767, .819, 0), .166, 3, .014)

    def rack(self):
        b, rng = self.b, self.r
        for x in (-1.424, 1.424):
            for sign in (-1, 1):
                b.beam((x, sign * .619, .01), (x, -.04 * sign, 1.937),
                       .069, .074, 'wood', bevel=.005)
            b.box((x, 0, .493), (.063, 1.022, .071), 'timber', bevel=.004)
            b.box((x, 0, 1.479), (.061, .692, .063), 'wood', bevel=.003)
        for y, z in ((0, 1.825), (.239, 1.516), (-.239, 1.516)):
            _spindle(b, (-1.581, y, z), (1.581, y, z), .033, 'wood', n=8)
        for j in range(5):
            x0, h = -1.093 + j * .537, rng.uniform(.732, 1.234)
            rows = []
            for k in range(19):
                t = (k - 9) / 9
                row = []
                for i in range(11):
                    u = i / 10
                    x = x0 + (u - .5) * .432 + t * .048
                    y = .287 * max(-1, min(t * 3.684, 1)) + .019 * sin(29 * u + t) * abs(t)
                    z = 1.87 - h * abs(t) - .039 * sin(9 * u) * abs(t)
                    row.append((x, y, z))
                rows.append(row)
            mat = ('sack', 'canvas', 'red', 'blue', 'canvas')[(j + self.seed) % 5]
            _sheet(b, rows, mat, rng.uniform(.649, .902), (.434, 2 * h))
            for edge in (rows[0], rows[-1]):
                b.rope(edge, .0058, mat, n=4, tint=.722)
        self.willow((.892, .095, 0), .263, .221, -.153, tint=.783, compact=True)


def asset(kind, seed=0):
    model = Yard(seed)
    if kind not in ('shed', 'hay', 'pen', 'rack'):
        raise ValueError('Unknown courtyard model: ' + kind)
    getattr(model, kind)()
    return model.b.data('Courtyard · ' + kind.title() + ' · ' + str(seed))
