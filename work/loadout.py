"""Loading stages of the west arm, the supply yards and the watch at Trost."""

from math import atan2, ceil, cos, hypot, pi, sin, sqrt, tau
from random import Random

import bpy
import numpy as np

from botany import meadow
from canal import WATER_LEVEL
from district import props
from inner_life import InnerWorkshop, _loop, _rectangular_hull, _rounded
from kit import Batch, instance
from life import _circle, _sheet, _spindle, _strap, _turn


PORT = '05  |  West basin  ·  西军港装卸区'
QUAY = '05  |  West arm  ·  岸吊与转运棚'
WORKS = '05  |  Cartwrights  ·  驻地外修造场'
FORAGE = '05  |  Feed yard  ·  粮秣场'
MUSTER = '05  |  Watch and drill  ·  点兵与值勤'
MARKS = '05  |  Cart and boot tracks  ·  车辙脚印'


class Ground:
    """Sample the built paving, including its displaced setts and cross fall."""

    def __init__(self):
        self.surfaces = []
        for obj in bpy.context.scene.objects:
            if obj.type != 'MESH' or not obj.name.startswith('Paving  •  Relief'):
                continue
            mesh = obj.data
            x0, y0, _ = mesh.vertices[0].co
            x1, y1, _ = mesh.vertices[-1].co
            if y0 > -376 or y1 < -506 or x1 < -238 or x0 > 192:
                continue
            points = np.empty((len(mesh.vertices), 3), dtype=np.float32)
            mesh.vertices.foreach_get('co', points.ravel())
            nx = int(np.flatnonzero(points[:, 1] != y0)[0])
            h = points[:, 2].reshape((-1, nx)).copy()
            self.surfaces.append((x0, y0, x1, y1, (nx - 1) / (x1 - x0),
                                  (len(h) - 1) / (y1 - y0), h))

    def __call__(self, x, y):
        for x0, y0, x1, y1, sx, sy, h in self.surfaces:
            if x0 <= x < x1 and y0 <= y < y1:
                u = (x - x0) * sx
                v = (y - y0) * sy
                i, j = int(u), int(v)
                a, c = u - i, v - j
                low, high = h[j, i], h[j + 1, i + 1]
                if a >= c:
                    return float(low * (1 - a) + h[j, i + 1] * (a - c) + high * c)
                return float(low * (1 - c) + h[j + 1, i] * (c - a) + high * a)
        return -.031


class Warehouse(InnerWorkshop):
    def roof(self, half, front, back, lower, upper, slate=False):
        b, rng = self.b, self.r
        run = hypot(half, upper - lower)
        pitch = atan2(upper - lower, half)
        length = back - front
        for sign in (-1, 1):
            with b.transform((half * .5 * sign, (front + back) / 2, (lower + upper) / 2),
                             (0, sign * pitch, 0)):
                b.box((0, 0, -.042), (run, length, .084), 'plank', tint=.568)
                mat = 'slate' if slate else 'tile'
                for i in range(3):
                    y0 = length * (i / 3 - .5)
                    y1 = y0 + length / 3
                    b.face([(-run / 2, y0, .003), (run / 2, y0, .003),
                            (run / 2, y1, .003), (-run / 2, y1, .003)], mat,
                           tint=(.968, 1.047, 1.13) if slate else (.734, .879, .924),
                           uv=[(v, -u * sign) for u, v in
                               ((-run / 2, y0), (run / 2, y0), (run / 2, y1), (-run / 2, y1))])
                count = round(length / .22)
                for i in range(count):
                    y = length * ((i + .5) / count - .5)
                    b.box((sign * (run / 2 - .063), y, .003),
                          (.206, length / count - .005, .051), 'soot' if slate else 'clay',
                          rot=(rng.uniform(-.04, .036), 0, 0), tint=rng.uniform(.534, .974))
                for i in range(8):
                    y = length * (i / 7 - .5)
                    b.box((0, y, -.123), (run + .044, .103, .147),
                          'wood', bevel=.007, tint=rng.uniform(.558, .918))
                b.box((sign * run * .5, 0, -.109), (.106, length + .15, .173),
                      'timber', bevel=.008)
        count = round(length / .423)
        for i in range(count):
            y = front + i * length / count
            b.cyl((0, y, upper - .028), (0, y + length / count + .017, upper - .028),
                  .111, 'soot' if slate else 'clay', n=10, r2=.093, tint=rng.uniform(.663, .942))

    def shed(self):
        """An open-fronted goods shed with a high timber truss and an enclosed back."""
        b, rng = self.b, self.r
        for y in (-1.693, .106, 1.691):
            for sign in (-1, 1):
                x = sign * 3.151
                b.box((x, y, 1.542), (.237, .242, 3.09), 'timber', bevel=.014, tint=1.216)
                b.box((x, y, .14), (.436, .408, .351), 'granite', bevel=.019)
                for z in (.354, 2.474):
                    b.box((x, y, z), (.254, .256, .098), 'iron', bevel=.006)
                b.beam((x, y, 2.046), (x - sign * 1.001, y, 2.919), .146, .141,
                       'wood', bevel=.009, tint=.734)
                b.beam((0, y, 4.131), (3.592 * sign, y, 2.789),
                       .171, .189, 'timber', bevel=.011)
                b.beam((x * .291, y, 2.936), (x * .563, y, 3.426), .139, .143,
                       'wood', bevel=.008)
                for dx, z in ((.093, 2.122), (.933, 2.865), (.049, 2.478)):
                    xx = x - dx * sign
                    _spindle(b, (xx, y - .154, z), (xx, y + .132, z), .0245, 'iron', n=7)
            b.box((0, y, 2.929), (6.611, .215, .214), 'wood', bevel=.012, tint=.618)
            b.box((0, y, 3.518), (.17, .176, 1.467), 'timber', bevel=.01)
            b.box((0, y, 2.853), (.207, .243, .186), 'iron', bevel=.006)
        for sign in (-1, 1):
            x = sign * 3.173
            for z in (.208, 1.283, 2.874):
                b.box((x, 0, z), (.151, 3.493, .157), 'timber', bevel=.009)
            b.beam((x, .135, 2.787), (x, 1.662, .148), .151, .124, 'timber', bevel=.006)
            for i in range(9):
                b.box((x + sign * .131, .022, .122 + .184 * i),
                      (.047, 3.532, .171), 'wood', bevel=.004, tint=rng.uniform(.526, 1.154))
        for x in (-1.502, 0, 1.502):
            b.box((x, 1.707, 1.491), (.191, .204, 3.012), 'timber', bevel=.009)
        for i in range(17):
            b.box((0, 1.838, .122 + .17 * i), (6.51, .055, .16), 'wood',
                  bevel=.004, tint=rng.uniform(.527, 1.119))
        for z in (.197, 1.123, 2.493):
            b.box((0, 1.605, z), (6.387, .111, .123), 'timber', bevel=.005)
        self.roof(3.692, -2.132, 2.121, 2.949, 4.344)
        b.box((0, 0, 4.054), (.188, 4.31, .226), 'timber', bevel=.01)
        # Rope snatch block carried on the forward tie beam.
        for side in (-1, 1):
            x = .071 * side
            b.box((x, -1.834, 2.684), (.035, .134, .494), 'iron', bevel=.012)
        _spindle(b, (-.055, -1.837, 2.59), (.056, -1.837, 2.59), .116, 'brass', n=16)
        _spindle(b, (-.11, -1.837, 2.59), (.11, -1.837, 2.59), .026, 'iron')
        b.rope([(-2.98, -1.779, 2.293), (-.172, -1.864, 2.692), (0, -1.873, 2.71),
                (0, -1.946, 2.649), (0, -1.955, 2.547), (0, -1.955, 2.158)],
               .016, 'rope', n=6)
        _loop(b, (0, -1.955, 2.116), .048, .066, .013, 'iron', (pi / 2, 0, 0), n=12)
        for j in range(4):
            _loop(b, (-2.99, -1.782 - j * .021, 1.896 - .024 * j), .223, .418,
                  .013, 'rope', (pi / 2, -.36, 0), n=18, sides=5, tint=.731)
        _spindle(b, (-3.142, -1.736, 2.298), (-3.142, -1.959, 2.298), .028)
        self.lantern((2.814, -1.678, 2.422), .37)
        b.box((2.814, -1.678, 2.076), (.343, .346, .059), 'wood', bevel=.008)
        b.beam((2.813, -1.678, 2.053), (3.126, -1.678, 1.821),
               .081, .082, 'wood', bevel=.005)

    def awning(self):
        """Canvas dispatch booth. Offset tie points put the ridge under tension."""
        b, rng = self.b, self.r
        for y in (-1.529, 1.482):
            for s in (-1, 1):
                x = s * 2.309
                _spindle(b, (x, y, -.033), (x, y, 2.474), .049, 'wood', n=9)
                b.box((x, y, .112), (.239, .241, .264), 'granite', bevel=.012)
                b.beam((x, y, 2.331), (0, y, 2.991), .082, .092, 'wood', bevel=.004)
                b.beam((x, y, 1.811), (.754 * x, y, 2.317), .067, .072, 'timber')
                for i in range(3):
                    _loop(b, (x, y, 2.273 + i * .025), .061, .059, .013, 'rope', n=12, sides=4)
                _spindle(b, (x, y, 2.398), (x, y, 2.51), .063, 'brass', n=9)
            b.box((0, y, 2.317), (4.683, .086, .089), 'timber', bevel=.006)
            b.box((0, y, 2.654), (.119, .106, .752), 'wood', bevel=.006)
        _spindle(b, (0, -1.766, 3.008), (0, 1.663, 3.008), .061, 'wood')
        _spindle(b, (-2.332, 1.484, 1.14), (2.332, 1.484, 1.14), .049, 'wood')
        for sign in (-1, 1):
            def fabric(u, v):
                x = sign * u * 2.498
                y = -1.745 + 3.388 * v
                ripple = .021 * sin(13 * u - 5 * v) + .029 * cos(32 * v + 4 * u)
                z = 3.095 - u * .721 - .126 * sin(v * pi) * sin(u * pi)
                z += ripple * u + .026 * sin(7.51 * u + 1.319) * sin(pi * v)
                return x, y, z

            for panel in range(5):
                rows = [[fabric(i / 18, (panel + j / 6) / 5)
                         for i in range(19)] for j in range(7)]
                _sheet(b, rows, 'canvas', rng.uniform(.718, .961), (2.618, .67), flip=sign < 0)
                b.rope(rows[0], .0062, 'rope', n=4, tint=.691)
            lip = [fabric(1, j / 36) for j in range(37)]
            edge = [(x + .019 * sign + .015 * cos(y * 11), y, z - .177 + .046 * cos(y * 11))
                    for x, y, z in lip]
            _sheet(b, [lip, edge], 'green', .856, (.207, 3.393), flip=sign > 0)
            b.rope(edge, .008, 'canvas', n=4, tint=.71)
            for v in (0, 1):
                front = [fabric(i / 24, v) for i in range(25)]
                fold = [(x, y + (.013 if v else -.013), z - .183 - .049 * sin(11 * x))
                        for x, y, z in front]
                _sheet(b, [front, fold], 'green', .817, (2.456, .188), flip=sign < 0)
                b.rope(fold, .008, 'canvas', n=4, tint=.804)
        for j in range(2):
            x = (j - .5) * 2.286
            rows = []
            for k in range(13):
                t = k / 12
                rows.append([(x + (i / 22 - .5) * 2.281 + t * .046,
                              1.574 + t * .017 + .032 * sin(1.72 * i + t * 2.82),
                              2.327 - t * 2.166 + t * .034 * cos(.548 * i - t))
                             for i in range(23)])
            _sheet(b, rows, 'canvas', .667, (2.34, 2.18), flip=True)
            b.rope(rows[-1], .008, 'rope', n=5)

    def stock(self):
        b, rng = self.b, self.r
        for x in (-1.927, 1.927):
            b.box((x, 0, .081), (.228, 1.527, .169), 'timber', bevel=.008)
            for s in (-1, 1):
                b.box((x, s * .682, .696), (.137, .127, 1.383), 'timber', bevel=.007)
                b.box((x, s * .682, .277), (.147, .139, .119), 'iron', bevel=.006)
        for j in range(5):
            for i in range(4 if j < 4 else 3):
                y = (i - 1.5) * .276
                x = rng.uniform(-.131, .128)
                b.box((x, y, .256 + .193 * j), (rng.uniform(4.668, 5.019), .264, .187),
                      'oak' if (i + j) % 4 else 'wood', rot=(0, 0, rng.uniform(-.003, .003)),
                      bevel=.006, tint=rng.uniform(.613, 1.066))
        for x in (-1.681, 1.619):
            pts = [(x, y, z) for y, z in ((.572, .172), (.572, .912), (.281, 1.133),
                                           (-.568, 1.133), (-.583, 1.091), (-.583, .171),
                                           (-.566, .14), (.553, .14), (.572, .172))]
            for offset in (-.019, .019):
                b.rope([(u + offset, v, w) for u, v, w in pts], .017, 'rope', n=6, tint=.869)
            b.rope([(x - .032, -.588, .827), (x + .057, -.615, .77),
                    (x, -.638, .629), (x + .074, -.621, .428)], .014, 'rope', n=6)

    def bales(self):
        """Rain tarpaulin pulled taut over stacked provisions; corners collapse off the load."""
        b, rng = self.b, self.r
        for x in (-.935, .917):
            b.box((x, 0, .065), (.133, 1.498, .137), 'timber', bevel=.006)
        for i in range(5):
            b.box((0, (i - 2) * .282, .166), (2.509, .264, .073), 'wood',
                  bevel=.004, tint=rng.uniform(.491, 1.124))
        for j in range(2):
            for s in (-1, 1):
                with b.transform((s * .579, 0, .2 + .417 * j)):
                    _rectangular_hull(b, [(.536, .571, 0, 0), (.571, .603, .066, 0),
                                          (.571, .603, .348, 0), (.531, .559, .414, 0)],
                                      'sack', rng.uniform(.6, .853), bevel=.067)
                    for x in (-.363, .351):
                        b.rope([(x, y, z) for y, z in ((-.57, 0), (-.609, .067), (-.609, .351),
                                                       (-.562, .418), (.562, .418), (.61, .35),
                                                       (.61, .071), (.57, 0), (-.57, 0))],
                               .011, 'rope', n=5)
        rows = []
        for j in range(27):
            t = j / 13 - 1
            row = []
            for i in range(41):
                u = i / 20 - 1
                x = 1.213 * u + .019 * cos(u * 12 + t * 4)
                y = .698 * t + .016 * sin(31 * u + t)
                z = 1.079 + .024 * cos(18 * u - t) + .013 * sin(42 * u + 4 * t)
                z -= (.126 + .021 * sin(t * 6)) * abs(u) ** 17
                z -= (.313 + .05 * sin(13 * u + 7 * t)) * abs(t) ** 18
                row.append((x, y, z))
            rows.append(row)
        _sheet(b, rows, 'blue', (.834, .906, .814), (2.44, 1.94))
        for seam in (rows[0], rows[-1], [r[0] for r in rows], [r[-1] for r in rows]):
            b.rope(seam, .007, 'canvas', n=4, tint=.54)
        for k in (6, 21, 35):
            x = rows[0][k][0]
            points = [(x + .092, -.719, .107)]
            points.extend((row[k][0], row[k][1], row[k][2] + .021) for row in rows)
            points.append((x - .081, .713, .106))
            b.rope(points, .021, 'rope', n=6, tint=.784)

    def davit(self):
        """Shore crane. Local -Y runs out over the parapet; all running tackle returns to the drum."""
        b, rng = self.b, self.r
        for sign in (-1, 1):
            x = sign * .862
            b.box((x, .196, .134), (.567, 2.392, .338), 'granite', bevel=.041)
            b.box((x, .196, .418), (.437, 2.369, .245), 'timber', bevel=.018)
            b.box((x, -.631, 2.481), (.291, .314, 4.094), 'wood', bevel=.022, tint=.729)
            b.beam((x, 1.212, .441), (x, -.603, 3.966), .233, .223,
                   'timber', bevel=.013, tint=1.186)
            b.box((x, .54, 1.038), (.257, .251, 1.196), 'wood', bevel=.016)
            b.box((x, .158, 1.281), (.304, 1.927, .219), 'timber', bevel=.016)
            b.beam((x, -.65, 1.487), (x, -.007, 3.63), .181, .197, 'wood', bevel=.012)
            for z in (.687, 1.452, 3.247, 4.104):
                b.box((x, -.632, z), (.329, .338, .152), 'iron', bevel=.006)
                for dx in (-.082, .082):
                    _spindle(b, (x + dx, -.818, z), (x + dx, -.438, z), .027, 'steel', n=6, tint=.437)
            for y in (-.744, 1.097):
                b.box((x, y, .473), (.477, .121, .18), 'iron', bevel=.008)
            b.beam((x, -.614, 2.294), (sign * .119, -.631, 3.419),
                   .153, .166, 'timber', bevel=.011)
            b.beam((x, .343, .511), (x, -.65, 1.197), .184, .182, 'timber')
        for z in (.624, 3.521, 4.187):
            b.box((0, -.606, z), (2.251, .264, .223), 'wood', bevel=.014, tint=.738)
        for y in (1.048, -.167):
            b.box((0, y, .404), (2.221, .265, .268), 'timber', bevel=.012)
        # Oak windlass, bevelled flanges, pawl, rope turns and the hand wheel.
        with b.transform((0, .534, 1.568), (0, pi / 2, 0)):
            _spindle(b, (0, 0, -1.536), (0, 0, 1.54), .099, 'iron', n=14)
            _spindle(b, (0, 0, -.671), (0, 0, .671), .223, 'wood', n=18)
            for s in (-1, 1):
                _spindle(b, (0, 0, s * .611), (0, 0, s * .695), .403, 'wood', n=24)
                _strap(b, .412, s * .654, .076, 'iron', n=24, thickness=.018)
            turns = [(.253 * cos(i * tau / 16), .253 * sin(i * tau / 16),
                      -.547 + .977 * i / 305) for i in range(306)]
            b.rope(turns, .026, 'rope', n=6, tint=.736)
            for sign in (-1, 1):
                with b.transform((0, 0, sign * 1.276)):
                    _turn(b, [(1.081, -.069), (1.163, -.069), (1.191, -.043),
                              (1.191, .046), (1.163, .067), (1.081, .067), (1.081, -.069)],
                          'wood', .774, n=40, smooth=False)
                    _strap(b, 1.206, 0, .071, 'iron', .873, n=40, thickness=.019)
                    _spindle(b, (0, 0, -.121), (0, 0, .127), .202, 'wood', n=14)
                    for j in range(10):
                        with b.transform(rot=j * tau / 10):
                            b.box((.612, 0, 0), (1.067, .069, .078), 'wood',
                                  bevel=.007, tint=rng.uniform(.68, .927))
                            _spindle(b, (1.134, 0, 0), (1.134, 0, .142 * sign), .023)
                            b.ball((1.134, 0, .143 * sign), .031, 'oak', n=7, rings=4)
                    _strap(b, .217, .089 * sign, .057, 'iron', n=14, thickness=.018)
            _spindle(b, (0, 0, -1.592), (0, 0, -1.493), .122, 'brass', n=9)
        self.cog((1.057, .534, 1.568), .388, (0, pi / 2, 0), spokes=7)
        for s in (-1, 1):
            x = s * .251
            b.beam((x, 1.139, 3.231), (x, -5.148, 5.862),
                   .229, .243, 'wood', bevel=.015, tint=.752)
            b.beam((x, -.629, 2.357), (x, -3.893, 5.253),
                   .169, .187, 'timber', bevel=.013)
            b.beam((x, -.635, 1.461), (x, -.611, 6.334),
                   .177, .184, 'wood', bevel=.011, tint=.868)
            for t in (.021, .363, .874, .947):
                y = 1.139 - t * 6.287
                z = 3.231 + t * 2.631
                b.box((x, y, z), (.244, .165, .265), 'iron', rot=(-.396, 0, 0), bevel=.006)
                _spindle(b, (x - .149, y, z), (x + .149, y, z), .029, 'steel', n=7, tint=.36)
            b.rope([(s * .862, 1.159, .763), (s * .631, .343, 3.395),
                    (x, -.641, 6.279), (x, -2.661, 6.024), (x, -4.902, 5.884)],
                   .029, 'rope', n=7, tint=.618)
        b.box((0, -.633, 6.355), (.883, .252, .152), 'timber', bevel=.012)
        b.box((0, -.633, 6.449), (.945, .321, .076), 'copper', bevel=.011)
        _spindle(b, (0, -.633, 6.464), (0, -.633, 6.868), .034, 'iron', n=8)
        b.ball((0, -.633, 6.863), .089, 'brass', n=10, rings=6, tint=.891)
        for y, z, r in ((-.631, 4.174, .217), (-4.932, 5.732, .246), (-5.062, 3.701, .147)):
            _spindle(b, (-.108, y, z), (.111, y, z), r, 'wood', n=18)
            _spindle(b, (-.375, y, z), (.376, y, z), .048, 'iron', n=9)
            for s in (-1, 1):
                _spindle(b, (s * .063, y, z), (s * .112, y, z), r + .036, 'iron', n=18)
                if z < 4:
                    b.box((s * .132, y, z - .068), (.059, .202, .413), 'iron', bevel=.018)
        b.rope([(.416, .774, 1.619), (.121, -.342, 4.14), (.016, -.476, 4.336),
                (0, -.633, 4.409), (0, -4.884, 5.993), (0, -5.063, 5.974),
                (0, -5.189, 5.836), (0, -5.192, 3.683), (0, -5.147, 3.582),
                (0, -5.069, 3.552), (0, -4.971, 3.582), (0, -4.909, 3.711),
                (0, -4.823, 5.569)], .024, 'rope', n=7, tint=.749)
        b.box((0, -5.059, 3.442), (.312, .16, .091), 'iron', bevel=.009)
        b.rope(_rounded([(0, -5.063, 3.461), (0, -5.063, 3.368), (.084, -5.063, 3.277),
                         (.039, -5.063, 3.171), (-.079, -5.063, 3.192), (-.101, -5.063, 3.27)]),
               .027, 'iron', n=8)

    def sling(self):
        b = self.b
        _loop(b, (0, 0, -.05), .057, .095, .017, 'iron', (pi / 2, 0, pi / 2), n=13)
        for side in (-1, 1):
            x = side * .427
            b.rope([(0, 0, -.132), (x, .418, -.536), (x, .418, -1.131),
                    (x, -.418, -1.131), (x, -.418, -.536), (0, 0, -.132)],
                   .021, 'rope', n=7)
            b.box((x, 0, -1.057), (.119, .794, .107), 'timber', bevel=.006)
        self.box_crate((0, 0, -1.004), 1.196, .773, .447, 0, 'oak', sealed=True)
        for x in (-.41, .41):
            b.box((x, 0, -.769), (.044, .789, .483), 'iron', bevel=.004)

    def landing(self):
        """A fixed staging on driven piles and a stair over the west basin's existing rail."""
        b, rng = self.b, self.r
        deck = -.813
        for x in (.838, 2.809):
            for y in (-1.137, 1.232, 3.422, 5.772, 8.109, 10.471):
                self.pile(x, y, deck + .497, -4.394, WATER_LEVEL, r=.133)
                b.beam((x, y, deck - .931), (x, y + .765, deck - .129),
                       .136, .131, 'timber', bevel=.005)
            b.box((x, 4.667, deck - .135), (.164, 12.193, .161), 'wood', bevel=.006)
        for y in (-1.137, 1.232, 3.422, 5.772, 8.109, 10.471):
            b.box((1.822, y, deck - .241), (2.149, .159, .169), 'timber')
        for j in range(62):
            y = -1.394 + .197 * (j + .5)
            b.box((1.838, y, deck - .033), (2.267 + rng.uniform(-.019, .016), .189, .067),
                  'wood', bevel=.004, tint=rng.uniform(.639, 1.124))
        # Cross the stone coping midway between two of its taller bollards.
        for j in range(6):
            x = -2.397 + (j + .5) * .244
            z = -.031 + (1.007 + .031) * (j + 1) / 6
            b.box((x, 0, z - .044), (.267, 1.428, .088), 'wood', bevel=.006)
        for j in range(14):
            x = -.931 + (j + .5) * .234
            b.box((x, 0, .962), (.226, 1.428, .09), 'wood', bevel=.006, tint=rng.uniform(.696, .927))
        for s in (-1, 1):
            y = s * .611
            b.beam((-2.331, y, -.046), (-.989, y, .873), .139, .176, 'timber', bevel=.009)
            b.box((.697, y, .858), (3.396, .139, .162), 'timber', bevel=.008)
            for x, z in ((-2.249, .21), (-.876, 1.007), (.694, 1.007), (2.289, 1.007)):
                base = -.051 if x < 0 else deck
                b.box((x, y, (base + z + .931) / 2), (.108, .108, z + .931 - base),
                      'wood', bevel=.005)
            end = .701 if s == 1 else 2.236
            b.rope([(-2.244, y, 1.081), (-.876, y, 1.853), (.694, y, 1.853),
                    (end, y, 1.853)], .026, 'rope', n=6)
        for j in range(11):
            y = .708 + (j + .5) * .227
            z = 1.007 + (deck - 1.007) * (j + 1) / 11
            b.box((1.556, y, z - .037), (.989, .242, .074), 'oak', bevel=.005,
                  tint=rng.uniform(.614, .934))
        for s in (-1, 1):
            x = 1.556 + s * .446
            b.beam((x, .699, .818), (x, 3.178, deck - .106), .144, .144,
                   'timber', bevel=.007)
            b.beam((x, .716, 1.821), (x, 3.178, .018), .076, .071,
                   'wood', bevel=.006)
            for y, z in ((.679, 1.846), (3.168, .101)):
                b.box((x, y, (deck + z) / 2), (.085, .085, z - deck),
                      'wood', bevel=.005)
        self.box_crate((1.359, 8.915, deck), .748, .747, .693, .119, 'wood', True)
        self.sack((1.423, 8.93, deck + .71), .649, .285, .257, stripe='blue')
        self.cask((1.369, 9.873, deck), .917, .324, -.179)
        self.coil((2.437, 7.322, deck), .349, loops=7, thickness=.018)
        self.cask((2.47, 3.916, deck), .493, .218, -.44, opened=True, handle=True)

    def fender(self, x, width, top, length, radius, drift, strands, levels, shade):
        """Tarred oakum, diamond hitching and a doubled eye over the rubbing strake."""
        b = self.b
        # The punt's side flares by 17.4% of its breadth from keel to gunwale.
        # Trace that slope down to the water rather than hanging the pads in space.
        foot = top - length
        def centre(z):
            return (x + drift * (top - z),
                    -width * (1 + (z - .696) * .174 / 1.288) - radius - .062)

        def barrel(t):
            return radius * (.649 + .351 * (1 - (2*t - 1)**6) + .021 * sin(10*t + x))

        def point(t, r, a):
            z = foot + t * length
            u, v = centre(z)
            return (u + r*cos(a), v + r*sin(a), z)

        # Rag-filled centre, with a narrow shoulder under the lashings at each end.
        profile = [(-.075, radius*.33), (-.045, radius*.56)]
        profile += [(i/20, barrel(i/20)) for i in range(21)]
        profile += [(1.052, radius*.47), (1.078, radius*.29)]
        core = [[point(t, r, i*tau/18) for i in range(19)] for t,r in profile]
        _sheet(b, core, 'rope', (.225*shade, .248*shade, .31*shade))
        b.face(core[0][:-1][::-1], 'rope', tint=.103)
        b.face(core[-1][:-1], 'rope', tint=.271)

        # Opposing strands advance half a mesh per crossing. Alternate which one
        # rides on top, then darken the bottom few diamonds where waves break.
        for hand in (-1, 1):
            for k in range(strands):
                line = []
                for j in range(4 * levels + 1):
                    t = j / (4 * levels)
                    a = (k + .5 * hand * levels * t) * tau / strands + x
                    r = barrel(t) + .0215 + .011 * hand * cos(j*pi/4)
                    line.append(point(t, r, a))
                fade = shade * (.753 + .16 * sin(k*2.144 + hand + x))
                first = len(b.faces)
                b.rope(line, .0106, 'rope', n=5, tint=(fade*.83, fade, fade*1.26))
                for j in range(levels):
                    wet = fade * (.153 + .847 * (j / levels)**1.21)
                    b.tints[first+5*j:first+5*j+5] = [(wet*.78,wet,wet*1.37)] * 5

        # The eyes are seized around an iron staple set into the rail. The two
        # legs lie side by side outside the rail and loop over a common pin.
        with b.transform((x, -width, .696)):
            b.rope(_rounded([(-.043,0,.017),(-.043,0,.113),(-.024,0,.122),
                             (.024,0,.122),(.043,0,.113),(.043,0,.017)], 1),
                   .0115, 'iron', n=7)
            cy = centre(top)[1] + width
            neck = top - .696
            eye = [(-.017,cy,neck),(-.017,cy-.012,neck+.101),
                   (-.015,cy-.012,.094),(-.01,-.069,.122),(-.004,-.025,.143),
                   (0,.009,.148),(.003,.033,.127),(.006,.029,.102),
                   (.009,.012,.087),(.012,-.059,.079),(.017,cy+.024,.065),
                   (.017,cy+.019,neck+.08),(.017,cy+.008,neck)]
            b.rope(_rounded(eye), .0145, 'rope', n=7, tint=(.531,.63,.76))
        for end, turns, tone in ((0,3,.151),(1,4,.637)):
            # Several tight turns pin the free ends of the diamond weave.
            coil = []
            for j in range(16*turns + 1):
                t = end + (.0166*j/16 - .028) / length
                r = barrel(min(1., max(0., t))) + .022 - .011*abs(t-end)
                coil.append(point(t, r, j*tau/16 + x))
            b.rope(coil, .0084, 'rope', n=6, tint=tone*shade)
        if drift > .04:
            for t in (.293, .321):
                b.rope([point(t, barrel(t)+.046, i*tau/21) for i in range(22)],
                       .0068, 'rope', n=5, tint=(.31,.253,.224))

    def lighter(self):
        """A shallow-draught cargo punt. The planked shell is solid below the waterline."""
        b, rng = self.b, self.r
        profile = [(-5.882, .533, .751), (-5.634, .789, .559), (-5.187, 1.022, .252),
                   (-4.691, 1.236, .079), (-3.856, 1.368, 0), (-2.067, 1.401, 0),
                   (.439, 1.402, 0), (3.286, 1.394, 0), (4.278, 1.322, .076),
                   (5.086, 1.063, .261), (5.734, .541, .659), (5.927, .345, .944)]

        def line(x, width, lift, t, inset=0):
            breadth = width * (.826 + t * .174) - inset
            z = -.592 + 1.288 * t + lift * (1 - .727 * t)
            return breadth, z

        # Keel, narrow water-strake and lapstrake sides, caulked at every butt.
        for s in (-1, 1):
            for j in range(8):
                rows = []
                for t in (j / 8, (j + .968) / 8):
                    row = []
                    for x, w, q in profile:
                        y, z = line(x, w, q, t)
                        row.append((x, s * y, z))
                    rows.append(row)
                mat = 'char' if j < 4 else 'russet' if j == 6 else 'wood'
                _sheet(b, rows, mat, rng.uniform(.533, .925), (11.76, .161), smooth=False, flip=s > 0)
                b.rope(rows[0], .012, 'char', n=5, tint=.597)
            gunwale, inner, bilge, bottom = [], [], [], []
            for x, w, q in profile:
                y, z = line(x, w, q, 1)
                gunwale.append((x, s * y, z))
                inner.append((x, s * (y - .087), z - .011))
                high = line(x, w, q, 0)[1]
                bottom.append((x, s * w * .826, high))
                bilge.append((x, s * (w * .826 - .086), high))
            _sheet(b, [bilge, inner], 'timber', .659, (11.768, 1.284), flip=s < 0)
            _sheet(b, [gunwale, inner], 'wood', .844, (11.768, .09), flip=s > 0)
            b.rope(gunwale, .049, 'timber', n=7)
            if s < 0:
                port = bottom
            else:
                _sheet(b, [port, bottom], 'char', .676, flip=True, smooth=False)
        for x, w, q in (profile[0], profile[-1]):
            lower, z0 = line(x, w, q, 0)
            upper, z1 = line(x, w, q, 1)
            points = [(x, -lower, z0), (x, lower, z0), (x, upper, z1), (x, -upper, z1)]
            b.face(points if x > 0 else points[::-1], 'wood', tint=.497)
            b.box((x, 0, z1), (.111, 2 * upper, .116), 'timber', bevel=.01)
        for i in range(56):
            x = -5.813 + (i + .5) * .207
            for (a, w0, q0), (c, w1, q1) in zip(profile, profile[1:]):
                if a <= x <= c:
                    t = (x - a) / (c - a)
                    w = w0 + t * (w1 - w0)
                    q = q0 + t * (q1 - q0)
                    break
            b.box((x, 0, .352 + .447 * q), (.204, 1.823 * w, .095), 'wood',
                  bevel=.003, tint=rng.uniform(.602, .913))
        for s in (-1, 1):
            for x in (-4.279, -3.251, -2.127, -1.017, 0, 1.017, 2.127, 3.251, 4.279):
                # Follow the flare so the heel of the frame stays behind the planks.
                y = (1.263 if abs(x) < 4 else 1.174) * s
                b.box((x, y, .553), (.103, .117, .362), 'timber',
                      rot=(-s*.17, 0, 0), bevel=.007)
            b.box((4.431 * s, .965, .747), (.457, .129, .117), 'wood', bevel=.006)
            for x in (-.143, .143):
                _spindle(b, (4.431 * s + x, .965, .761), (4.431 * s + x, .965, .927), .028)
            self.pile(4.323 * s, 1.713, 1.289, -2.879, 0, .092)
            line_points = [(4.29 * s, .965, .864), (4.471 * s, .926, .819),
                           (4.607 * s, .965, .866), (4.574 * s, 1.078, .827),
                           (4.401 * s, 1.382, .877), (4.411 * s, 1.714, 1.048)]
            for k in range(42):
                a = k * tau / 14
                line_points.append((4.323 * s + .106 * cos(a), 1.713 + .106 * sin(a), 1.048 + k * .0027))
            b.rope(line_points, .017, 'rope', n=7)
        for x, top, length, radius, drift, strands, levels, shade in (
                (-3.613,.594,.493,.094,-.052,7,11,.81),
                (-1.889,.643,.484,.111, .092,8, 9,1.02),
                ( 1.979,.581,.529,.103, .024,7,12,.655),
                ( 3.668,.631,.511,.112,-.067,8,10,.768)):
            b.box((x, 0, .451), (.135, 2.347, .113), 'timber', bevel=.008)
            for (a, w0, _), (c, w1, _) in zip(profile, profile[1:]):
                if a <= x <= c:
                    width = w0 + (w1 - w0) * (x - a) / (c - a)
                    break
            self.fender(x, width, top, length, radius, drift, strands, levels, shade)
        self.coil((-4.297, -.381, .428), .343, 6, .021)
        self.cask((4.195, -.433, .433), .667, .232, .622, opened=True, handle=True)
        self.oar((.514, -1.088, .72), 4.673, (.046, .113, pi / 2))
        b.box((-5.034, .092, .841), (.133, .126, 1.257), 'timber', bevel=.008)
        b.box((-5.034, .083, 1.487), (.313, .307, .059), 'wood', bevel=.005)
        self.lantern((-5.034, .083, 1.832), .365)
        _spindle(b, (-5.918, 0, -.293), (-5.918, 0, 1.039), .069, 'wood')
        b.box((-6.13, 0, -.029), (.441, .079, .768), 'timber', bevel=.014)
        b.beam((-5.924, 0, .981), (-4.754, -.457, .825), .077, .069, 'wood', bevel=.009)

    def wheelwright(self):
        """A wheel under repair on a dishing bench, two finished tyres and shaving curls."""
        b, rng = self.b, self.r
        self.trestle((0, .174, 0), 3.078, 1.169, .831)
        with b.transform((-.729, .157, .961), (0, -pi / 2, 0)):
            self.wheel((0, 0, 0), .638, phase=.27, color='oak')
        _spindle(b, (-.729, .157, .823), (-.729, .157, 1.134), .038, 'iron', n=9)
        for angle in (.21, 2.332, 4.566):
            b.box((-.729 + .554 * cos(angle), .157 + .554 * sin(angle), .878),
                  (.124, .104, .092), 'wood', rot=angle, bevel=.006)
        self.hammer((.194, -.147, .865), .173)
        self.tongs((.812, .457, .86), -.263)
        for i in range(5):
            with b.transform((.124, .071 + i * .058, .854), .041 * sin(i)):
                b.cyl((0, 0, 0), (.461, 0, .003), .019, 'oak', n=8, r2=.024,
                      tint=rng.uniform(.774, 1.11))
                b.box((.491, 0, .004), (.08, .039, .039), 'wood', bevel=.004)
        # Marking gauge and a block plane with an angled iron.
        with b.transform((1.068, -.193, .835), -.216):
            b.box((0, 0, .041), (.354, .073, .076), 'oak', bevel=.008)
            b.box((.021, 0, .093), (.034, .066, .172), 'steel', rot=(0, .671, 0), bevel=.004)
            b.box((-.009, 0, .099), (.03, .056, .121), 'wood', rot=(0, .557, 0), bevel=.004)
            b.rope(_rounded([(.096, 0, .063), (.107, 0, .149), (.179, 0, .187),
                             (.169, 0, .124), (.159, 0, .063)]), .017, 'wood', n=8)
        self.pottery((1.008, .133, .831), .117, .09, kind='bowl',
                     mat='pottery', tint=.676)
        for j in range(17):
            x, y = 1.008 + rng.uniform(-.04, .04), .133 + rng.uniform(-.04, .04)
            _spindle(b, (x, y, .869),
                     (x + rng.uniform(-.019, .021), y, rng.uniform(.922, .998)), .004, 'iron', n=5)
        for i in range(2):
            x = 1.86 + i * .21
            with b.transform((x, .182, .623), (0, -.097, 0)):
                self.wheel((0, 0, 0), .623, phase=i * .19, color='wood' if i == 0 else 'shutter')
            b.box((x, -.177, .071), (.129, .123, .138), 'timber', bevel=.007)
            b.box((x, .548, .071), (.129, .123, .138), 'timber', bevel=.007)
        self.tackle_box((-.175, -.019, .005), (.716, .552, .343), .094, 'wood')
        for i in range(51):
            x, y = rng.uniform(-1.109, 1.672), rng.uniform(-.973, -.457)
            with b.transform((x, y, .021), rng.uniform(-pi, pi)):
                r = rng.uniform(.011, .024)
                rows = [[(r * cos(j * .735), j * .0014 + s, r * sin(j * .735))
                         for j in range(10)] for s in (-.009, .009)]
                _sheet(b, rows, 'oak', rng.uniform(.661, 1.137))

    def cable(self):
        """Large laid-rope reels in a timber cradle with tally boards and hand winding lever."""
        b, rng = self.b, self.r
        for x in (-1.286, 1.281):
            b.box((x, 0, .113), (.272, 1.542, .227), 'timber', bevel=.012)
            for s in (-1, 1):
                b.beam((x, s * .607, .184), (x, s * .048, 1.124), .158, .149,
                       'wood', bevel=.009)
            b.box((x, 0, 1.073), (.202, .314, .221), 'timber', bevel=.009)
            b.box((x, 0, 1.137), (.218, .334, .066), 'iron', bevel=.005)
        b.box((0, .574, .232), (2.619, .131, .109), 'wood', bevel=.006)
        _spindle(b, (-1.518, 0, 1.117), (1.541, 0, 1.117), .067)
        for j, x in enumerate((-.734, .003, .742)):
            with b.transform((x, 0, 1.117), (0, pi / 2, 0)):
                r = (.512, .411, .592)[j]
                _spindle(b, (0, 0, -.302), (0, 0, .302), r, 'rope', n=24, tint=.596)
                for s in (-1, 1):
                    _spindle(b, (0, 0, s * .299), (0, 0, s * .349), .708,
                             'wood', n=24, tint=rng.uniform(.539, .983))
                    _strap(b, .721, s * .324, .054, 'iron', .81, n=24, thickness=.021)
                    for k in range(6):
                        with b.transform(rot=k * tau / 6):
                            _spindle(b, (.554, 0, s * .342), (.554, 0, s * .361), .024, 'iron', n=6)
                turns = [(r * cos(i * tau / 23), r * sin(i * tau / 23), -.269 + i * .54 / 252)
                         for i in range(254)]
                b.rope(turns, .026, 'rope' if j != 1 else 'steel',
                       n=5, tint=(.842, .283, .671)[j])
        b.beam((1.503, 0, 1.117), (1.503, -.236, .911), .049, .039, 'iron', bevel=.004)
        _spindle(b, (1.499, -.236, .911), (1.739, -.236, .911), .023, 'oak')
        b.rope([(-.776, -.441, .82), (-.757, -.522, .673), (-.741, -.601, .313),
                (-.833, -.814, .058), (-.907, -.962, .027), (-1.262, -1.011, .026)],
               .022, 'rope', n=6, tint=.804)
        self.coil((-1.659, -1.002, .002), .393, 7, .021)

    def pump(self):
        """Cast-iron lifting pump, lined trough, a live jet and a few rings beneath the lip."""
        b, rng = self.b, self.r
        for i in range(5):
            b.box(((i - 2) * .69, 0, .036), (.681, 1.727, .134), 'granite',
                  bevel=.009, tint=rng.uniform(.621, .911))
        b.box((-.339, 0, .156), (2.413, 1.194, .134), 'granite', bevel=.011)
        for s in (-1, 1):
            b.box((-.34 + s * 1.148, 0, .446), (.146, 1.124, .492), 'stone', bevel=.012)
            for j in range(4):
                b.box((-.341 + (j - 1.5) * .606, .563 * s, .433),
                      (.603, .134, .483), 'stone', bevel=.01, tint=rng.uniform(.71, .962))
            b.box((-.34, s * .559, .717), (2.457, .191, .093), 'sandstone', bevel=.013)
            b.box((-.341 + s * 1.142, 0, .717), (.181, .944, .093), 'sandstone', bevel=.013)
            for x in (-1.334, .646):
                b.box((x, s * .639, .429), (.063, .035, .466), 'iron', bevel=.004)
                for z in (.231, .601):
                    _spindle(b, (x, .651 * s, z), (x, .67 * s, z), .013, 'steel', n=6, tint=.683)
        b.box((-.343, 0, .382), (2.176, .992, .34), 'puddle')
        with b.transform((1.162, .004, .105)):
            _turn(b, [(.249, 0), (.243, .067), (.19, .082), (.137, .207),
                      (.128, .717), (.169, .759), (.178, .801), (.122, .848),
                      (.116, 1.382), (.141, 1.399), (.144, 1.44), (.118, 1.473),
                      (.087, 1.528), (.031, 1.561)], 'lacquer', (.494, .703, .491), n=18, caps=True)
            for z, r in ((.092, .196), (.24, .137), (.785, .179), (1.406, .152)):
                _strap(b, r, z, .033, 'brass', .733, n=18, thickness=.015)
            b.ball((0, 0, 1.575), .048, 'brass')
            for k in range(7):
                a = k * tau / 7
                x, y = .186 * cos(a), .186 * sin(a)
                _spindle(b, (x, y, .046), (x, y, .121), .022, 'iron', n=6)
            b.rope(_rounded([(-.071, 0, 1.083), (-.188, 0, 1.037), (-.279, 0, 1.073),
                             (-.452, 0, 1.265), (-.666, 0, 1.273), (-.803, 0, 1.186),
                             (-.792, 0, 1.069)]), .058, 'lacquer', n=11, tint=(.624, .847, .766))
            for z in (1.063, 1.117):
                _spindle(b, (-.792, 0, z), (-.792, 0, z + .021), .068, 'brass', n=12)
            _spindle(b, (-.791, 0, 1.061), (-.791, 0, 1.068), .043, 'black', n=10)
            _spindle(b, (.041, -.191, 1.221), (.041, .189, 1.221), .046, 'brass', n=9)
            for s in (-1, 1):
                b.rope(_rounded([(.041, s * .149, 1.218), (.223, .133 * s, 1.369),
                                 (.411, .102 * s, 1.337), (.536, .093 * s, 1.126),
                                 (.638, .093 * s, .741), (.661, .093 * s, .652)]),
                       .022, 'iron', n=7)
            _spindle(b, (.661, -.195, .652), (.661, .195, .652), .031, 'wood', n=10)
            rows = []
            for j in range(16):
                t = j / 15
                r = .0174 - .0093 * t + .0013 * sin(j * 2.14)
                rows.append([(x - .793 + .023 * t, y + .004 * sin(7 * t), 1.062 - .624 * t)
                             for x, y, _ in _circle(r, 0, n=9)])
            _sheet(b, rows, 'rill', flip=True)
        for j in range(4):
            _loop(b, (.39, .004, .552), .057 + .082 * j, .061 + .081 * j,
                  .0061 - .001 * j, 'rill', n=24, sides=4)
        self.cask((-1.172, -.974, .007), .497, .217, .663, opened=True, handle=True, wood='oak')

    def inspection(self):
        """A stores clerk's tally table: scales, arms register, seal and balance weights."""
        b, rng = self.b, self.r
        self.trestle((0, 0, .002), 2.894, .972, .842, finish='wood')
        self.balance((-.927, .066, .844))
        self.tackle_box((.831, .07, .845), (.787, .539, .316), -.119, finish='wood')
        self.lantern((1.018, .138, 1.456), .341)
        self.pottery((.714, .087, 1.162), .12, .056, -.293, 'cup', 'ceramic', .774, 'copper')
        self.chair((-.26, .819, 0), rot=.449)
        self.sack((1.016, -.682, .001), .731, .278, -.357, stripe='blue')
        # Ink, tally marks and wax seals follow the curl of the paper.
        with b.transform((-.093, -.048, .847), -.096):
            b.box((0, 0, .015), (.722, .577, .029), 'leather', bevel=.008)
            b.box((0, 0, .04), (.684, .547, .038), 'white', bevel=.003, tint=(.747, .683, .598))

            def page(x, y, extra=0):
                return x, y, .064 + .012 * (x * 3) ** 4 + .004 * sin(19 * y + 9.58 * x) + extra

            rows = [[page((i / 26 - .5) * .693, (j / 14 - .5) * .55)
                     for i in range(27)] for j in range(15)]
            _sheet(b, rows, 'white', (.884, .81, .661), (.691, .547))
            for x in (-.313, -.272, -.071, -.027, .081, .276, .316):
                b.rope([page(x, k * .035, .0014) for k in range(-7, 8)], .00091, 'russet', n=3)
            for j in range(16):
                y = .197 - j * .028
                if j % 4 == 0:
                    b.rope([page(k * .026, y + .019, .0014) for k in range(-12, 13)],
                           .0012, 'russet', n=3)
                for x in (-.264, .089):
                    for _ in range(rng.randint(2, 4)):
                        width = rng.uniform(.018, .041)
                        points = [page(x + k * width / 7, y + rng.uniform(-.004, .007), .0013)
                                  for k in range(8)]
                        b.rope(points, .00127, 'black', n=3)
                        x += width + rng.uniform(.004, .016)
                for k in range(1 + j % 3):
                    x = -.064 + k * .011
                    b.rope([page(x, y - .004, .0014), page(x + .004, y + .009, .0012)],
                           .0015, 'black', n=3)
            for x, y in ((.202, .038), (-.247, -.183)):
                _spindle(b, page(x, y, .001), page(x, y, .011), .028, 'russet', n=16)
                _loop(b, page(x, y, .012), .022, .022, .002, 'gold', n=12, sides=4, tint=.62)
            _spindle(b, (-.181, -.107, .083), (.16, .174, .093), .0052, 'wood')
            b.cyl((-.181, -.107, .083), (-.201, -.124, .079), .006, 'steel', n=7, r2=.001)
        for j in range(4):
            x = -.673 + .089 * j
            with b.transform((x, -.348, .845), scale=1 - .126 * j):
                _turn(b, [(.036, 0), (.038, .048), (.03, .069), (.009, .073),
                          (.009, .096), (.014, .104)], 'brass', .771, n=12, caps=True)
        self.cask((-.981, -.039, .006), .577, .249, -.216, opened=True)

    def training(self):
        """Blunt practice blades, leather suspension straps, pairs of empty scabbards."""
        b, rng = self.b, self.r
        for sign in (-1, 1):
            x = sign * 1.34
            b.box((x, 0, .084), (.173, 1.023, .169), 'timber', bevel=.006)
            b.box((x, .072, .815), (.141, .136, 1.531), 'wood', bevel=.008)
            b.beam((x, -.42, .114), (x, .052, .893), .084, .079, 'timber', bevel=.006)
            b.box((x, .071, 1.465), (.154, .156, .11), 'iron', bevel=.005)
        b.box((0, -.134, .213), (2.739, .394, .113), 'wood', bevel=.007)
        for y in (-.307, .038):
            b.box((0, y, .296), (2.773, .064, .091), 'timber', bevel=.004)
        b.box((0, .063, 1.171), (2.922, .127, .118), 'wood', bevel=.008)
        for i in range(12):
            x = (i - 5.5) * .207
            _spindle(b, (x, -.016, 1.174), (x, -.208, 1.156), .024, 'oak')
            if i in (2, 6, 7, 11):
                continue
            with b.transform((x + .093, -.186, .249), (-.103, rng.uniform(-.033, .036), 0)):
                b.box((0, 0, .486), (.071, .049, .953), 'leather' if i % 3 else 'lacquer',
                      bevel=.009, tint=.774)
                for z in (.037, .785, .916):
                    b.box((0, 0, z), (.082, .054, .034), 'brass' if z == .037 else 'iron', bevel=.004)
                b.box((0, 0, .964), (.172, .069, .039), 'steel', bevel=.007, tint=.671)
                b.cyl((0, 0, .975), (0, 0, 1.224), .027, 'leather', n=9, r2=.022)
                for j in range(8):
                    _strap(b, .027 - j * .00039, 1.007 + j * .026, .009, 'rope', .536, n=8, thickness=.004)
                b.ball((0, 0, 1.231), (.036, .039, .047), 'brass', n=8, rings=5)
        for x in (-.701, .167):
            _loop(b, (x, -.217, .907), .092, .283, .014,
                  'leather', (pi / 2, .093, .133), n=18)
            b.box((x, -.24, .634), (.089, .022, .046), 'brass', bevel=.004)
        self.tackle_box((-.667, .321, .001), (.716, .361, .263), .017)

    def rail(self):
        b = self.b
        for x in (-1.861, 1.861):
            b.box((x, 0, .607), (.175, .176, 1.269), 'timber', bevel=.009)
            b.box((x, 0, .136), (.324, .324, .319), 'granite', bevel=.013)
            b.box((x, 0, 1.176), (.206, .211, .059), 'iron', bevel=.004)
            b.cyl((x, 0, 1.219), (x, 0, 1.335), .121, 'wood', n=4, r2=.024)
            _spindle(b, (x, -.149, .927), (x, .093, .931), .019, 'steel', n=7)
        for z in (.457, .938):
            b.box((0, -.107, z), (3.952, .079, .124), 'wood', bevel=.007, tint=.739)
        b.beam((-1.843, -.042, .423), (1.842, -.042, .982), .053, .084, 'wood', bevel=.005)

    def cloakbench(self):
        b, rng = self.b, self.r
        for s in (-1, 1):
            b.box((s * 1.212, .107, 1.034), (.083, .099, 2.098), 'wood', bevel=.006)
            b.box((s * 1.212, -.249, .218), (.083, .086, .437), 'wood', bevel=.006)
            b.box((s * 1.212, -.071, .371), (.108, .554, .086), 'timber', bevel=.005)
            b.box((0, -.081 + s * .113, .439), (2.782, .219, .052),
                  'wood', bevel=.005, tint=.896)
        b.box((0, .089, 1.808), (2.718, .114, .19), 'timber', bevel=.008)
        b.box((0, -.028, 2.069), (2.78, .372, .052), 'wood', bevel=.005)
        for j in range(6):
            x = (j - 2.5) * .442
            _spindle(b, (x, .034, 1.801), (x, -.169, 1.847), .022, 'oak')
            b.ball((x, -.173, 1.847), .029, 'brass', n=8, rings=4)
            if j in (1, 4, 5):
                continue
            height = rng.uniform(.863, 1.239)
            rows = []
            for k in range(19):
                t = k / 18
                f = .19 + .79 * min(1, t * 2.84) ** .66
                rows.append([(x + .481 * (i / 17 - .5) * f + .044 * sin(3 * t + j),
                              -.133 - .026 * sin(i * 1.158 + t * 4) - .018 * cos(i * 2.31 + t),
                              1.838 - height * t + .039 * t * sin(.7 * i + j))
                             for i in range(18)])
            mat = ('green', 'blue', 'canvas', 'green')[j]
            _sheet(b, rows, mat, .831, (.431, height), flip=True)
            b.rope(rows[-1], .006, mat, n=4, tint=.532)
            b.rope([r[-1] for r in rows], .004, 'rope', n=4, tint=.78)
        self.tackle_box((.876, -.084, .469), (.628, .346, .298), -.023, 'wood')
        self.lantern((.931, -.043, 2.39), .341)
        self.textiles((.047, -.03, 2.097), .487, .272, .093, 'blue', .041, .786)
        self.pottery((-.601, -.098, .465), .113, .047, -.439, 'cup', 'ceramic', .664)

    def signals(self):
        """An inspection notice under a tiny lead hood, with pegged cords and a signal bell."""
        b, rng = self.b, self.r
        for x in (-.782, .782):
            b.box((x, 0, 1.301), (.137, .164, 2.683), 'wood', bevel=.008)
            b.box((x, 0, .124), (.349, .371, .31), 'granite', bevel=.012)
            b.box((x, 0, .319), (.151, .178, .081), 'iron')
        for j in range(8):
            b.box((0, -.064, .819 + j * .174), (1.621, .078, .167), 'wood',
                  bevel=.004, tint=rng.uniform(.531, .738))
        for x in (-.737, .737):
            b.box((x, -.106, 1.413), (.104, .079, 1.478), 'timber', bevel=.005)
        for z in (.719, 2.116):
            b.box((0, -.106, z), (1.832, .125, .093), 'timber', bevel=.007)
        b.box((0, -.081, 2.472), (2.007, .747, .108), 'timber', rot=(.227, 0, 0), bevel=.007)
        b.box((0, -.098, 2.537), (2.051, .784, .037), 'copper', rot=(.227, 0, 0), bevel=.006)
        for x, z, angle, scale in ((-.421, 1.694, -.114, .906), (.035, 1.559, .044, 1.107),
                                   (.459, 1.624, -.071, .792), (-.358, 1.061, .079, .823)):
            with b.transform((x, -.119, z), (0, angle, 0), scale=scale):
                def page(u, v):
                    return u, -.017 * (v * 3.7) ** 4 - .003 * sin(31 * v), v
                _sheet(b, [[page(u, (j / 14 - .5) * .523) for u in (-.186, .186)]
                           for j in range(15)], 'white', (.861, .804, .683), (.372, .523))
                for i in range(14):
                    h = .183 - i * .0266
                    y = page(0, h)[1] - .002
                    start, end = -.143, rng.uniform(.067, .151)
                    if i == 0:
                        start, end = -.102, .104
                    b.box(((start + end) / 2, y, h), (end - start, .002, .012 if i == 0 else .004),
                          'char', tint=rng.uniform(1.133, 2.092))
                for s in (-1, 1):
                    _spindle(b, (s * .138, -.002, .216), (s * .138, -.024, .216), .009, 'iron', n=6)
                _spindle(b, (.092, .003, -.196), (.092, -.016, -.196), .031, 'russet', n=12)
        b.box((.942, -.023, 2.216), (.586, .073, .083), 'wood', bevel=.005)
        with b.transform((1.128, -.024, 1.868)):
            _spindle(b, (0, 0, .195), (0, 0, .347), .021)
            _turn(b, [(.161, 0), (.164, .019), (.132, .043), (.09, .194),
                      (.073, .219), (.033, .233)], 'brass', .791, n=18, caps=True)
            b.ball((0, 0, -.026), .034, 'iron', n=9, rings=5)
            b.rope([(0, 0, -.029), (-.037, -.063, -.372), (-.051, -.094, -.684)],
                   .009, 'rope', n=6)

    def spares(self):
        b = self.b
        self.trestle((0, 0, 0), 2.747, .938, .815)
        self.tackle_box((-.816, .039, .821), (.801, .613, .404), .062)
        self.gas_flask((-1.121, -.018, 1.318), .641, .087, (0, pi / 2, -.133))
        self.gas_flask((.3, .232, .913), .681, .091, (0, pi / 2, .112))
        self.cable_reel((1.089, -.139, .831), .232, .288, -.851)
        self.gear_shroud((-.102, -.042, .841), .418)
        self.hammer((.338, -.204, .853), -.221)
        self.box_crate((-.137, -.066, 0), .819, .594, .454, .059, 'wood')
        self.coil((-1.174, -.702, 0), .264, 6, .016)


class SupplyYard:
    def __init__(self):
        self.rng = Random(213871)
        self.floor = Ground()
        self.models = {}
        self.zone = PORT

    def model(self, kind):
        if kind not in self.models:
            if kind in ('freight', 'stores', 'hay', 'pen', 'shed', 'rack'):
                from inner_dress import items
                data = items(kind, 0)
            elif kind in ('barrels', 'crates', 'jars', 'firewood', 'baskets',
                          'barge', 'boat', 'cart', 'wagon'):
                data = props(kind, 0)
            else:
                station = Warehouse('Trost • ' + kind)
                getattr(station, 'shed' if kind == 'depot' else kind)()
                data = station.b.data('Stores  •  ' + kind.title())
            self.models[kind] = data
        return self.models[kind]

    def put(self, kind, x, y, a=0., size=1., z=None):
        if z is None:
            z = self.floor(x, y) - .003
        data = self.model(kind)
        obj = instance(data, 'Supply  •  ' + kind.title(), self.zone, (x, y, z), a, size)
        val = self.rng.uniform(.702, 1.031)
        obj.color = (val, val * self.rng.uniform(.913, 1.091), val * self.rng.uniform(.82, 1.12), 1.)
        return obj

    def group(self, rows):
        for row in rows:
            self.put(*row)

    def bay(self, cover, contents, x, y, a=0., size=1.):
        self.put(cover, x, y, a, size)
        offset = -.166 if cover == 'awning' else .064
        self.put(contents, x - sin(a) * offset, y + cos(a) * offset, a, size)

    def lift(self, x, y, a, loaded):
        crane = self.put('davit', x, y, a)
        if loaded:
            self.put('sling', x + 5.063 * sin(a), y - 5.063 * cos(a), a + .216,
                     z=crane.location.z + 3.191)

    def lighter(self, x, y, a, logs):
        self.put('lighter', x, y, a, z=WATER_LEVEL)
        if logs:
            self.put('stock', x, y, a, z=WATER_LEVEL + .5112)
        else:
            for s, kind in ((-1, 'bales'), (1, 'crates')):
                self.put(kind, x + s * 1.537 * cos(a), y + s * 1.537 * sin(a),
                         a + s * .041, z=WATER_LEVEL + .51)

    def terminal(self):
        self.zone = PORT
        self.put('landing', -228., -404.367, z=0.)
        self.put('barge', -223.142, -399.241, z=WATER_LEVEL)
        self.put('boat', -206.354, -388.168, -pi / 2, z=WATER_LEVEL)
        self.lighter(-211.181, -417.153, pi, logs=False)
        self.lift(-229.936, -397.191, pi / 2 - .044, True)
        self.lift(-212.165, -422.148, pi + .211, False)
        self.bay('depot', 'stores', -235.091, -398.289, pi / 2)
        self.bay('depot', 'bales', -235.026, -407.449, pi / 2 - .017)
        self.bay('awning', 'inspection', -230.718, -413.847, pi / 2)
        self.bay('depot', 'stock', -215.166, -382.349, -.011)
        self.bay('depot', 'cable', -205.94, -382.625, .008)
        self.bay('awning', 'spares', -202.653, -424.788, pi + .039)
        self.group((
            ('freight', -235.369, -389.629, -.129), ('crates', -230.385, -406.868, .064),
            ('barrels', -230.15, -408.537, -.127), ('stock', -234.194, -416.006, pi / 2),
            ('bales', -232.954, -393.066, .037), ('cart', -230.348, -392.413, -.203),
            ('cable', -230.118, -400.779, 1.539), ('crates', -232.292, -399.278, .025),
            ('barrels', -230.158, -386.156, 1.117), ('rail', -229.905, -383.728, .073),
            ('wagon', -224.845, -383.527, -.063), ('bales', -221.395, -384.406, -.129),
            ('crates', -210.503, -384.367, .154), ('barrels', -200.246, -384.468, -.52),
            ('cart', -198.313, -382.174, -.112),
            ('firewood', -221.609, -381.993, .074), ('stores', -222.707, -422.236, 3.113),
            ('crates', -219.502, -421.367, .497), ('barrels', -214.534, -422.197, -.084),
            ('stock', -205.811, -421.777, -.051), ('wagon', -217.339, -426.822, 1.762),
            ('rail', -223.193, -426.739, -.022), ('crates', -197.407, -422.004, .304),
        ))

    def wharves(self):
        self.zone = QUAY
        self.lift(-49.801, -396.014, -.059, True)
        self.lift(-104.484, -396.068, .146, False)
        self.lighter(-101.923, -400.804, 0, logs=True)
        # Keep the two cross-town bridges at x=-80 and x=-163 unobstructed.
        self.bay('depot', 'cable', -37.323, -385.362, -.014)
        self.bay('awning', 'inspection', -67.979, -386.212, .017)
        self.bay('depot', 'bales', -95.218, -385.922, .016)
        self.bay('depot', 'spares', -115.758, -385.238, -.026)
        self.bay('awning', 'cable', -133.517, -386.285, -.094)
        self.bay('depot', 'stock', -172.596, -385.514, -.012)
        self.bay('awning', 'training', -187.574, -385.77, .037)
        self.bay('depot', 'spares', -43.317, -420.121, pi - .033)
        self.bay('awning', 'inspection', -69.189, -420.732, pi - .044)
        self.bay('depot', 'stock', -101.418, -420.959, pi + .031)
        self.bay('depot', 'cable', -116.747, -420.022, pi - .029)
        self.bay('awning', 'bales', -146.777, -420.253, pi + .087)
        self.bay('depot', 'bales', -173.942, -421.649, pi)
        self.group((
            ('signals', -31.138, -385.381, -.481), ('pump', -32.052, -389.228, .027),
            ('barrels', -37.179, -388.318, .152), ('bales', -39.488, -396.386, .163),
            ('barrels', -41.444, -396.019, .225), ('stock', -35.363, -395.62, -.041),
            ('crates', -30.639, -395.756, .392), ('crates', -40.528, -388.037, -.381),
            ('bales', -46.725, -387.763, -.24), ('firewood', -45.276, -385.668, .246),
            ('cart', -49.031, -388.304, .144), ('firewood', -53.423, -396.739, -.035),
            ('bales', -56.049, -396.084, -.131), ('crates', -58.133, -396.192, .134),
            ('barrels', -60.113, -395.892, -.291), ('stock', -65.127, -396.08, .039),
            ('cart', -63.245, -387.286, -.091), ('baskets', -70.898, -387.315, .438),
            ('signals', -71.81, -389.217, .347), ('barrels', -72.116, -396.115, -.461),
            ('bales', -87.362, -395.917, .219), ('jars', -86.786, -389.419, -.213),
            ('stock', -92.947, -389.167, -.066), ('crates', -100.637, -388.876, .219),
            ('barrels', -101.324, -396.091, -.106), ('bales', -98.275, -396.456, -.181),
            ('stock', -110.638, -396.192, -.042), ('barrels', -114.652, -396.553, -.416),
            ('cart', -121.071, -387.366, .036), ('bales', -127.825, -388.224, -.238),
            ('barrels', -130.021, -388.061, .356), ('crates', -131.842, -396.12, .712),
            ('bales', -139.985, -396.247, .041), ('firewood', -139.811, -388.272, .11),
            ('wagon', -153.729, -387.321, -.033), ('barrels', -150.536, -396.013, .065),
            ('stock', -154.109, -396.054, .054), ('crates', -170.64, -396.362, -.244),
            ('bales', -175.285, -388.863, .139), ('rail', -187.787, -390.519, -.102),
            ('barrels', -187.071, -396.409, .483), ('crates', -188.754, -396.353, .134),
            ('bales', -31.512, -411.721, -.025), ('wagon', -36.732, -420.146, 3.19),
            ('barrels', -35.013, -411.873, -.17), ('crates', -40.415, -417.63, -.711),
            ('stock', -45.435, -411.684, -.028), ('cable', -52.548, -412.212, 3.089),
            ('bales', -50.658, -421.381, .086), ('cart', -54.482, -420.272, 2.982),
            ('barrels', -58.354, -411.536, .691), ('baskets', -61.46, -421.675, .097),
            ('crates', -66.315, -412.041, .107), ('signals', -73.712, -418.942, 2.669),
            ('bales', -72.896, -411.839, .038), ('crates', -90.385, -411.536, .169),
            ('bales', -102.916, -411.609, -.061), ('baskets', -106.146, -411.704, -.313),
            ('wagon', -109.49, -419.378, 1.751), ('crates', -110.319, -411.575, .074),
            ('stock', -121.369, -411.613, .021), ('cart', -125.218, -420.503, 3.228),
            ('freight', -134.113, -419.81, 1.393), ('barrels', -137.168, -411.892, -.642),
            ('stock', -144.236, -411.452, .025), ('cart', -151.967, -420.099, 3.176),
            ('crates', -154.812, -411.644, .017), ('bales', -172.51, -411.813, -.168),
            ('wagon', -181.716, -420.676, 3.049), ('crates', -189.672, -411.597, -.11),
        ))

    def outside(self):
        self.zone = WORKS
        self.bay('depot', 'wheelwright', 27.592, -483.846, pi - .052)
        self.bay('depot', 'stock', 36.763, -484.187, pi - .025)
        self.bay('awning', 'inspection', 22.062, -470.057, pi / 2 + .056)
        self.bay('depot', 'cable', 58.357, -465.142, -pi / 2)
        self.bay('depot', 'spares', 58.497, -474.04, -pi / 2 + .031)
        self.bay('depot', 'bales', 31.67, -430.937, -.088)
        self.bay('depot', 'training', 58.984, -408.162, -pi / 2)
        self.group((
            ('crates', 24.646, -480.491, -.212), ('wagon', 27.291, -477.937, -.703),
            ('stock', 21.348, -478.346, 1.572), ('barrels', 21.739, -473.133, -.681),
            ('signals', 25.34, -468.431, .642), ('pump', 22.195, -462.682, .053),
            ('bales', 36.427, -479.931, -.23), ('cart', 45.766, -482.253, -.316),
            ('firewood', 32.954, -480.96, .117), ('rail', 28.125, -463.981, -.014),
            ('rail', 33.691, -464.095, .082), ('cart', 35.371, -468.113, 1.435),
            ('hay', 41.815, -460.423, .114), ('pen', 41.707, -463.928, -.114),
            ('pump', 47.812, -466.193, -1.499), ('barrels', 45.359, -473.856, .174),
            ('bales', 43.07, -480.118, .168), ('wagon', 48.824, -479.694, -.023),
            ('crates', 55.087, -463.175, -.782), ('barrels', 56.604, -470.092, .165),
            ('firewood', 55.392, -476.331, 1.571), ('stock', 59.462, -482.093, 1.531),
            ('bales', 57.979, -487.576, -.083), ('rail', 59.569, -457.478, pi / 2),
            ('rail', 59.529, -433.325, pi / 2), ('stores', 58.19, -426.283, pi / 2),
            ('wagon', 43.26, -434.319, -1.901), ('crates', 37.663, -433.652, -.246),
            ('barrels', 24.919, -432.923, .236), ('bales', 24.378, -437.129, .127),
            ('cart', 36.897, -402.48, .036), ('rail', 26.03, -403.75, .019),
            ('rail', 30.572, -403.728, -.019), ('pen', 28.51, -401.186, .004),
            ('hay', 28.443, -397.624, -.017), ('cart', 57.513, -401.679, .047),
            ('crates', 56.07, -413.008, .913),
        ))
        self.bay('depot', 'wheelwright', 74.903, -494.903, .012)
        self.bay('depot', 'bales', 90.682, -494.506, .016)
        self.bay('awning', 'inspection', 108.754, -495.952, -.138)
        self.bay('awning', 'spares', 137.217, -495.648, .11)
        self.group((
            ('cart', 66.917, -499.729, -.086), ('crates', 72.669, -497.998, .486),
            ('bales', 80.917, -495.065, .098), ('barrels', 91.382, -497.797, -.471),
            ('stock', 100.388, -494.968, .036), ('signals', 112.816, -497.07, -.447),
            ('rail', 113.794, -501.219, 1.442), ('crates', 107.186, -501.046, .286),
            ('barrels', 104.283, -502.752, .036), ('cart', 92.14, -502.194, 1.48),
            ('rail', 132.755, -501.513, 1.752), ('bales', 137.739, -502.539, -.073),
            ('pump', 145.259, -495.093, -.091), ('crates', 142.658, -496.853, -.149),
            ('wagon', 151.627, -498.267, -1.46), ('baskets', 170.468, -502.757, -.089),
        ))
        self.zone = FORAGE
        self.bay('depot', 'stock', 158.278, -494.431, .037)
        self.bay('depot', 'bales', 171.734, -494.596, -.019)
        self.bay('depot', 'stores', 188.117, -478.885, pi / 2)
        self.bay('depot', 'wheelwright', 188.037, -469.673, pi / 2 + .017)
        self.bay('awning', 'inspection', 187.96, -451.568, 1.605)
        self.group((
            ('crates', 158.17, -497.948, .322), ('barrels', 173.739, -497.668, -.611),
            ('hay', 180.104, -495.122, -.036), ('pen', 179.366, -498.952, .071),
            ('wagon', 187.204, -490.169, -.481), ('cart', 199.851, -489.045, -1.367),
            ('bales', 191.746, -481.264, -.102), ('crates', 191.516, -475.68, -.523),
            ('pump', 187.366, -463.411, 1.496), ('rail', 190.846, -459.741, 1.611),
            ('rail', 191.314, -454.306, 1.582), ('freight', 201.776, -470.153, .058),
            ('stores', 204.417, -476.074, .019), ('hay', 208.138, -472.106, -1.494),
            ('pen', 204.291, -472.059, -1.618), ('bales', 199.89, -474.491, .074),
            ('rail', 204.034, -462.828, -.153), ('rail', 209.133, -463.719, -.178),
            ('hay', 188.37, -436.09, 1.533), ('pen', 192.075, -436.233, 1.599),
            ('hay', 188.451, -430.704, 1.652), ('pen', 191.917, -430.562, 1.522),
            ('wagon', 199.538, -428.465, -.051), ('pump', 187.266, -424.015, 1.444),
            ('rail', 190.238, -412.344, -.085), ('stock', 189.079, -405.132, 1.514),
            ('bales', 189.738, -398.922, .09), ('cart', 197.63, -409.84, -.16),
        ))

    def court(self):
        self.zone = MUSTER
        # Keep the service arches (y=-443.5 and -417.5) clear on both sides.
        self.bay('awning', 'inspection', 108.364, -448.371, pi - .044)
        self.bay('awning', 'spares', 149.866, -433.783, -pi / 2 - .026)
        self.bay('awning', 'training', 110.916, -485.629, pi + .137)
        self.bay('awning', 'inspection', 137.903, -485.764, pi - .105)
        self.group((
            ('training', 102.919, -453.182, 3.223), ('training', 110.648, -453.87, 3.112),
            ('crates', 105.303, -450.718, -.13), ('signals', 112.295, -448.421, 2.861),
            ('barrels', 108.202, -445.951, .594),
            ('training', 95.519, -436.418, 1.564), ('bales', 97.824, -438.038, -.087),
            ('crates', 98.688, -434.839, -.382), ('barrels', 102.156, -421.575, -.053),
            ('training', 94.334, -411.394, 1.576), ('bales', 99.467, -408.515, .022),
            ('pen', 105.086, -409.176, -.018), ('crates', 110.817, -410.418, -.235),
            ('signals', 111.976, -406.654, .254), ('barrels', 134.767, -410.816, .29),
            ('pen', 138.296, -408.916, -.056), ('pump', 145.572, -408.634, .044),
            ('baskets', 148.562, -409.126, .233), ('rack', 149.959, -412.136, -1.476),
            ('barrels', 141.459, -422.046, -.696), ('rail', 149.748, -423.041, 1.597),
            ('bales', 149.468, -429.796, .124), ('firewood', 151.579, -437.263, -.215),
            ('training', 149.493, -448.736, -1.587), ('bales', 141.126, -449.393, -.132),
            ('crates', 139.116, -448.9, -.186), ('cart', 145.624, -451.036, -.056),
            ('cloakbench', 89.45, -438.274, pi / 2), ('training', 89.619, -433.134, pi / 2),
            ('barrels', 89.542, -412.287, pi / 2, .837), ('cloakbench', 89.429, -407.152, pi / 2),
            ('crates', 157.409, -453.872, -pi / 2), ('cloakbench', 157.462, -438.239, -pi / 2),
            ('training', 157.396, -427.883, -pi / 2), ('baskets', 157.396, -412.491, -.076),
            ('cloakbench', 157.566, -407.07, -pi / 2), ('crates', 102.891, -402.01, 0),
            ('cloakbench', 143.989, -401.694, .016), ('barrels', 138.16, -458.211, .463),
            ('pump', 105.97, -472.902, -.081), ('rack', 104.343, -478.185, 1.573),
            ('crates', 114.549, -485.348, .121), ('signals', 114.252, -479.47, 1.294),
            ('wagon', 133.766, -485.853, .106), ('bales', 141.755, -478.746, .16),
            ('barrels', 139.725, -481.889, -.079), ('crates', 141.79, -484.807, .074),
            ('bales', 76.482, -429.457, 1.522), ('crates', 76.065, -452.53, -.415),
            ('barrels', 76.351, -457.681, .076), ('stock', 76.773, -404.688, 1.566),
            ('bales', 170.415, -456.737, 1.623), ('firewood', 170.448, -428.034, 1.555),
            ('barrels', 170.405, -404.711, -.112), ('cart', 111.539, -382.047, .098),
            ('crates', 106.378, -379.817, -.064), ('freight', 134.971, -381.327, .092),
            ('barrels', 139.578, -377.906, .207), ('stock', 124.378, -374.927, -.044),
        ))
        self.bay('depot', 'bales', 112.507, -374.096, .021)
        self.bay('depot', 'cable', 137.341, -374.308, -.028)

    def greenery(self):
        from urban import place_tree
        # Trees share the city's established species. Keep the open drill ground bare.
        for x, y, h, seed in ((-193.201, -382.632, 7.97, 151), (-152.268, -382.968, 7.58, 152),
                              (-74.27, -383.972, 7.48, 824), (-30.883, -421.124, 6.93, 150),
                              (-229.814, -382.174, 7.109, 826), (19.66, -489.677, 8.981, 151),
                              (52.367, -488.168, 9.114, 152), (18.409, -433.446, 8.71, 824),
                              (47.138, -405.183, 9.92, 826), (189.358, -487.315, 8.261, 151),
                              (201.274, -457.844, 8.606, 152), (189.946, -396.353, 7.816, 150)):
            place_tree(x, y, h, seed, 1, zone=MARKS, z=self.floor(x, y) - .008)
        patches = ((-229.164, -407.137), (-228.94, -409.832), (-229.019, -387.196),
                   (-220.109, -385.094), (-198.226, -385.014), (-201.961, -421.034),
                   (-183.48, -381.933), (-193.168, -382.796), (-170.31, -396.671),
                   (-155.611, -396.976), (-152.483, -382.694), (-110.493, -397.167),
                   (-97.032, -397.026), (-74.142, -383.815), (-68.742, -396.943),
                   (-61.162, -397.094), (-46.973, -396.859), (-44.739, -396.917),
                   (-30.318, -396.864), (-120.775, -411.098), (-131.019, -411.155),
                   (-87.213, -411.162), (-75.491, -411.268), (-61.072, -411.113),
                   (-41.983, -411.066), (20.202, -489.586), (52.362, -488.824),
                   (61.843, -486.138), (61.93, -470.511), (61.859, -449.74),
                   (61.843, -437.727), (61.939, -426.647), (60.685, -401.934),
                   (47.092, -405.041), (18.461, -433.452), (68.691, -491.618),
                   (81.661, -491.656), (93.452, -491.577), (101.777, -491.704),
                   (112.442, -491.557), (130.959, -491.743), (147.821, -491.672),
                   (164.471, -491.649), (176.655, -491.526), (184.979, -482.275),
                   (184.948, -453.448), (185.01, -425.176), (184.97, -406.255),
                   (98.868, -403.851), (139.305, -403.989), (147.967, -408.133),
                   (106.876, -472.611), (118.214, -469.229), (128.872, -469.329))
        for x, y in patches:
            for k in range(self.rng.randint(2, 6)):
                u = x + self.rng.uniform(-.577, .595)
                v = y + self.rng.uniform(-.261, .221)
                scale = self.rng.uniform(.351, 1.141)
                obj = instance(meadow(self.rng.randrange(7)), 'Grass  •  Between the stones',
                               MARKS, (u, v, self.floor(u, v) - .003), self.rng.uniform(0, tau), scale)
                obj.color = (.797, .792, .614, 1.)


class Traffic:
    def __init__(self, floor):
        self.floor = floor
        self.rng = Random(686911)

    def wheelmarks(self, b, route):
        """Follow a curved axle path. Two uneven lines of deposited road mud follow the paving."""
        rng = self.rng
        pts = [np.array(p, dtype=float) for p in (route[0], *route, route[-1])]
        path = []
        for i in range(1, len(pts) - 2):
            a, c, d, e = pts[i - 1:i + 3]
            n = max(3, ceil(np.linalg.norm(d - c) / .162))
            for j in range(n):
                t = j / n
                path.append(c + .5 * ((d - a) * t + (2*a - 5*c + 4*d - e) * t*t
                                      + (-a + 3*c - 3*d + e) * t*t*t))
        span = rng.uniform(.686, .839)
        phase = rng.uniform(0, tau)
        for s in (-1, 1):
            previous = None
            for i, p in enumerate(path[:-1]):
                dx, dy = path[i + 1] - p
                length = hypot(dx, dy)
                if length < .008:
                    continue
                nx, ny = -dy / length, dx / length
                offset = span * s + .054 * sin(.137 * i + phase) + .017 * sin(.459 * i)
                damp = .59 + .247 * sin(.108 * i + phase) + .138 * cos(.341 * i + s)
                if rng.random() > .693 + .3 * damp:
                    previous = None
                    continue
                wide = rng.uniform(.036, .074) * (.66 + .532 * damp)
                row = []
                for shift in (-1., 0., 1.):
                    x = p[0] + nx * (offset + shift * wide)
                    y = p[1] + ny * (offset + shift * wide)
                    z = self.floor(x, y) + (.002 if shift == 0 else .0001)
                    row.append((x, y, z))
                if previous is not None:
                    tone = rng.uniform(.931, 1.253) - .346 * damp
                    _sheet(b, [previous, row], 'mud', tone, flip=True)
                previous = row

    def boots(self, b, start, end):
        rng = self.rng
        dx, dy = end[0] - start[0], end[1] - start[1]
        count = max(2, round(hypot(dx, dy) / rng.uniform(.574, .74)))
        direction = atan2(dy, dx) - pi / 2
        for j in range(count):
            if rng.random() < .238:
                continue
            s = (-1) ** j
            t = (j + .5) / count
            width = s * rng.uniform(.063, .113) + .139 * sin(t * 6.47)
            px = start[0] + t * dx + width * cos(direction)
            py = start[1] + t * dy + width * sin(direction)
            angle = direction + rng.uniform(-.061, .096) - s * .083
            tone = rng.uniform(.726, .996) + .477 * t
            scale = rng.uniform(.929, 1.092)
            for shape in (((-.142, .019), (-.128, .036), (-.093, .039), (-.069, .034)),
                          ((-.039, .028), (.016, .048), (.088, .049), (.132, .032), (.145, .012))):
                rows = []
                for v, half in shape:
                    row = []
                    for k in (-1, 0, 1):
                        u = (k * half + rng.uniform(-.005, .005)) * scale
                        x = px + u * cos(angle) - v * sin(angle) * scale
                        y = py + u * sin(angle) + v * cos(angle) * scale
                        z = self.floor(x, y) + rng.uniform(.0012, .0033)
                        row.append((x, y, z))
                    rows.append(row)
                _sheet(b, rows, 'mud', tone * rng.uniform(.871, 1.051))

    def grit(self, b, x0, y0, count, grain=False):
        rng = self.rng
        heading = rng.uniform(0, tau)
        for j in range(count):
            u, v = rng.gauss(0, .783), rng.gauss(0, .239)
            x = x0 + u * cos(heading) - v * sin(heading)
            y = y0 + u * sin(heading) + v * cos(heading)
            z = self.floor(x, y)
            if grain or j % 4 == 0:
                a = heading + rng.uniform(-.738, .774)
                length = rng.uniform(.021, .217)
                endx, endy = x + length * cos(a), y + length * sin(a)
                b.beam((x, y, z + .002), (endx, endy, self.floor(endx, endy) + .004),
                       .008, .004, 'straw' if grain else 'wood', tint=rng.uniform(.633, 1.323))
            else:
                r = rng.uniform(.008, .049)
                b.ball((x, y, z - .003), (r, r * rng.uniform(.641, .991), .459 * r),
                       rng.choice(('stone', 'gravel', 'mud')), n=5, rings=3, rot=j * 2.17,
                       tint=rng.uniform(.391, 1.054))

    def runoff(self, b, x, y, length, width, phase):
        rng = self.rng
        top = self.floor(x, y) + .0013
        rim = []
        for i in range(22):
            a = i * tau / 22
            r = rng.uniform(.806, 1.149) + .053 * sin(5.61 * a)
            u, v = length * r * cos(a), width * r * sin(a)
            rim.append((x + u * cos(phase) - v * sin(phase), y + u * sin(phase) + v * cos(phase), top))
        low = [(u, v, z - .021) for u, v, z in rim]
        _sheet(b, [low + [low[0]], rim + [rim[0]]], 'puddle', smooth=False)
        b.face(rim, 'puddle')
        b.face(low[::-1], 'puddle')

    def build(self):
        routes = (
            ((-30.5,-393.01),(-46.6,-392.114),(-66.8,-392.94),(-78.4,-392.24)),
            ((-44.1,-392.18),(-69.3,-393.418),(-75.89,-394.26),(-79.68,-397.56)),
            ((-84.39,-392.87),(-103.16,-393.43),(-117.84,-391.986),(-131.88,-392.63)),
            ((-132.9,-393.49),(-151.6,-392.95),(-169.54,-392.26),(-188.9,-392.87)),
            ((-30.5,-415.01),(-45.43,-414.41),(-62.94,-415.06),(-77.477,-415.38)),
            ((-86.14,-414.64),(-111.7,-415.46),(-143.62,-414.96),(-158.42,-415.19)),
            ((-174.44,-414.95),(-189.1,-415.74),(-192.29,-419.52),(-192.97,-423.92)),
            ((-232.118,-388.23),(-232.37,-397.45),(-232.183,-405.82),(-232.701,-417.63)),
            ((123.74,-501.9),(123.27,-488.73),(124.22,-474.21),(123.59,-459.14)),
            ((122.23,-489.84),(122.71,-480.16),(122.55,-470.44),(123.132,-459.27)),
            ((123.57,-458.72),(124.56,-447.33),(126.42,-434.74),(133.76,-429.64),(142.33,-427.82)),
            ((123.16,-457.33),(121.61,-445.46),(117.38,-439.66),(111.26,-437.46),(104.93,-438.6)),
            ((93.72,-443.52),(106.14,-443.527),(119.76,-442.81),(135.83,-443.7),(154.2,-443.69)),
            ((151.7,-417.26),(137.77,-417.44),(120.48,-418.15),(112.23,-421.81),(105.46,-424.92)),
            ((128.19,-449.83),(127.7,-441.57),(127.98,-431.69),(126.73,-421.65),(124.2,-412.97)),
            ((44.72,-447.37),(50.16,-455.59),(51.17,-466.39),(52.46,-483.09),(55.72,-489.58)),
            ((21.82,-453.17),(33.71,-452.87),(49.38,-451.76),(60.49,-444.08)),
            ((31.06,-474.03),(35.37,-471.67),(40.87,-468.42),(42.3,-465.27)),
            ((71.26,-508.14),(84.68,-508.83),(102.38,-508.26),(106.14,-504.58)),
            ((136.75,-507.16),(151.56,-508.755),(167.87,-508.219),(187.44,-506.79)),
            ((194.833,-484.79),(195.16,-468.37),(194.88,-449.88),(188.19,-443.62)),
        )
        b = Batch()
        for points in routes:
            self.wheelmarks(b, points)
        b.finish('Compressed mud  •  Delivery runs', MARKS)
        b = Batch()
        for start, end in (((-46,-396.7),(-43.15,-389.71)),((-60.12,-390.12),(-67.713,-387.22)),
                           ((-52.791,-394.81),(-39.42,-393.48)),((-103.45,-394.84),(-111.01,-388.05)),
                           ((-114.2,-411.16),(-116.333,-418.57)),((-63.57,-411.08),(-68.4,-417.12)),
                           ((-230.48,-404.25),(-233.99,-411.67)),((-213.76,-423.66),(-202.44,-422.67)),
                           ((96.26,-437.19),(110.48,-430.87)),((141.38,-424.19),(144.57,-436.82)),
                           ((149.43,-436.32),(144.55,-441.14)),((122.66,-447.53),(110.36,-446.38)),
                           ((120.87,-430.15),(126.73,-413.67)),((89.85,-431.86),(90.77,-443.48)),
                           ((137.77,-482.18),(123.118,-470.73)),((122.81,-489.21),(111.662,-484.16)),
                           ((110.34,-474.39),(121.45,-473.027)),((23.28,-468.52),(27.77,-482.12)),
                           ((58.283,-472.28),(44.52,-473.77)),((190.83,-460.47),(191.37,-476.68))):
            self.boots(b, start, end)
        b.finish('Boot marks  •  Worn heels', MARKS)
        b = Batch()
        rng = self.rng
        for x0, x1, y0, y1, n in ((-190,-31,-396.36,-383.92,35),(-191,-32,-423.7,-411.41,36),
                                 (-236.81,-229.18,-420.26,-385.118,13),(92.66,151.54,-455.49,-406.31,26),
                                 (105.7,141.32,-489.36,-470.35,16),(19.33,60.21,-490.11,-432.66,26),
                                 (64.43,181.01,-514.17,-492.08,33),(186.85,203.59,-487.98,-454.43,15)):
            for _ in range(n):
                self.grit(b, rng.uniform(x0, x1), rng.uniform(y0, y1), rng.randint(5, 11))
        for x, y in ((-46,-396.72),(-52,-394.151),(-31.335,-387.84),(-48.22,-389.65),
                     (142.55,-432.46),(146.25,-436.44),(143.07,-422.45),(100.219,-430.03),
                     (130.97,-484.16),(117.95,-473.06),(25.07,-481.05),(58.42,-472.51)):
            self.grit(b, x, y, 26)
        for x, y in ((41.77,-463.53),(41.008,-462.19),(191.82,-436.72),(192.65,-431.77),
                     (178.74,-498.71),(105.76,-410.58),(137.58,-410.51),(28.267,-401.2),
                     (205.65,-473.69),(180.63,-496.68),(145.67,-411.79),(96.61,-429.7)):
            self.grit(b, x, y, 39, True)
        b.finish('Chaff, stone chips and gravel', MARKS)
        b = Batch()
        for x, y in ((-33.127,-390.468),(-46.14,-396.33),(-42.669,-396.87),(-55.311,-393.58),
                     (-64.68,-412.2),(-118.331,-414.982),(-102.322,-394.42),(-229.74,-403.3),
                     (-202.312,-384.83),(144.37,-410.293),(106.34,-474.07),(145.73,-496.33),
                     (148.831,-435.665),(123.118,-471.891),(122.551,-456.776),(95.53,-442.69),
                     (188.473,-462.885),(22.253,-464.216),(55.728,-465.591),(45.733,-466.118)):
            for k in range(4):
                radius = .533 if k == 0 else rng.uniform(.059, .244)
                self.runoff(b, x + rng.uniform(-.73, .74), y + rng.uniform(-.43, .44),
                            radius, radius * rng.uniform(.314, .709), rng.uniform(-.311, .621))
        b.finish('Rainwater  •  Loading areas', MARKS)


def build(plan):
    if plan['site']['ring'] != 'Rose':
        return
    yard = SupplyYard()
    yard.terminal()
    yard.wharves()
    yard.court()
    yard.outside()
    yard.greenery()
    Traffic(yard.floor).build()
