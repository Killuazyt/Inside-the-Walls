"""The common room of the Cornmarket inn. All coordinates follow House.storey."""

from math import cos, exp, pi, sin, sqrt, tau

from mathutils import Vector
import refreshment as near
from mathutils.geometry import delaunay_2d_cdt

from inner_life import _link_line, _loop, _rectangular_hull, _rounded
from life import Workshop, _circle, _sheet, _spindle, _strap, _turn


FLOOR = .122
SURFACE_FLAMES = True
lights = []


def room(seed, width, depth, height):
    """Build an interior in the house's own coordinates. Height is the next storey level."""
    model = Taproom(seed)
    model.furnish(width, depth, height)
    data = model.b.data('Cornmarket  ·  A public house  ·  ' + str(seed))
    lights[:] = model.lamps
    return data


class AccountPen:
    """A broad nib on paper, shared by the open register and the settled café bill.

    Pen paths are in tenths of a capital height. A new tuple lifts the quill.
    The small alphabet is drawn here so the meshes need no font or image file.
    """
    hand = {
        'B': (7, (0,0, 2,10), (-1,8, 2,10, 6,10, 7,8, 5,6, 1,5,
                                6,5, 7,3, 5,0, 1,0, 0,1)),
        'K': (7, (-1,8, 2,11, 2,7, 0,0), (8,10, 6,10, 1,4, 4,6, 5,0, 8,1)),
        'M': (10, (-1,7, 2,11, 0,0), (2,10, 4,1, 9,11, 8,1, 9,0, 11,2)),
        'S': (7, (6,7, 8,10, 4,11, 0,8, 2,6, 6,4, 6,1, 2,-1, -1,1, 1,3)),
        'T': (7, (-1,8, 1,11, 6,9, 9,10), (4,9, 2,2, 1,0, 4,0, 6,2)),
        'W': (10, (-1,8, 2,11, 2,8, 1,0, 6,9, 6,0, 10,7, 9,10)),
        'a': (5, (4,4, 3,6, 0,5, -1,1, 1,0, 4,4), (4,6, 3,0, 5,1)),
        'b': (5, (0,2, 3,9, 2,11, 1,9, 0,1, 1,0, 4,1, 4,6, 2,5, 4,3, 6,4)),
        'c': (4, (4,4, 3,6, 0,5, -1,2, 1,0, 4,1)),
        'e': (5, (0,2, 4,4, 4,6, 1,5, 0,2, 1,0, 3,0, 5,2)),
        'f': (4, (0,2, 3,8, 2,11, 1,9, 0,-3, 1,-4, 3,0, 1,2, 4,2), (-1,5, 4,5)),
        'h': (5, (0,3, 3,8, 2,11, 1,9, 0,0), (0,1, 3,6, 4,5, 3,0, 5,1)),
        'i': (3, (0,4, 1,6, 0,0, 3,1), (1,8, 1.5,9)),
        'l': (3, (0,3, 3,8, 2,11, 1,9, 0,1, 1,0, 3,2)),
        'm': (8, (-1,4, 1,6, 0,0), (0,2, 4,7, 3,0),
                  (3,2, 7,7, 6,0, 8,1)),
        'n': (5, (-1,4, 1,6, 0,0), (0,2, 4,7, 3,0, 5,1)),
        'o': (5, (4,4, 3,6, 1,5, 0,1, 2,0, 4,1, 4,5, 3,4, 5,3)),
        'p': (5, (-1,3, 2,6, 0,-4), (1,2, 4,6, 5,4, 3,0, 1,1, 5,1)),
        'r': (4, (-1,3, 1,6, 0,0), (0,2, 3,6, 4,4)),
        's': (4, (-1,2, 3,6, 2,4, 4,1, 2,0, 0,1, 4,1)),
        't': (4, (0,3, 2,9, 0,1, 1,0, 4,2), (-1,5, 4,5)),
        'u': (5, (0,5, 0,0, 2,0, 4,6), (4,5, 3,0, 5,1)),
        '0': (6, (4,9, 1,9, 0,2, 1,0, 4,0, 6,7, 4,10)),
        '1': (5, (0,7, 4,10, 2,0), (0,0, 5,0)),
        '2': (6, (0,7, 2,10, 5,10, 6,7, 0,0, 6,1)),
        '3': (6, (0,8, 3,10, 6,9, 5,6, 2,5, 6,5, 5,1, 2,0, 0,1)),
        '4': (6, (5,10, 0,3, 6,3), (4,7, 3,0)),
        '5': (6, (6,10, 2,10, 1,5, 4,6, 6,4, 4,0, 0,1)),
        '6': (6, (6,10, 3,9, 0,4, 0,1, 3,0, 5,2, 5,5, 2,5, 0,3)),
        '7': (6, (0,9, 6,10, 1,0), (1,4, 5,5)),
        '8': (6, (3,5, 0,8, 2,10, 5,10, 6,7, 0,3, 0,1, 3,0, 5,1, 5,4, 3,5)),
        '9': (6, (5,6, 4,10, 1,9, 0,6, 1,4, 6,6, 4,2, 0,0)),
        '.': (3, (0,0, .5,1)),
        ' ': (3,),
    }

    def __init__(self, b, surface):
        self.b = b
        self.surface = surface

    def stroke(self, points, width, tint=2.7, mat='black'):
        """Millimetres on the leaf. The thin mesh follows the page under the nib."""
        edge = []
        for i, (x, y) in enumerate(points):
            x0, y0 = points[max(0, i-1)]
            x1, y1 = points[min(len(points)-1, i+1)]
            dx, dy = x1-x0, y1-y0
            length = sqrt(dx*dx+dy*dy)
            if length < .001:
                continue
            dx, dy = dx/length, dy/length
            pressure = .47+.55*abs(.51*dx-.86*dy)
            if i in (0, len(points)-1) and len(points)>2:
                pressure *= .66
            r = .5*width*pressure
            edge.append([self.surface(x-r*dy, y+r*dx), self.surface(x+r*dy, y-r*dx)])
        if len(edge)>1:
            _sheet(self.b, edge, mat, tint, smooth=False)

    def write(self, word, x, y, height, width, seed=0):
        """Slight changes in slant, ink load and scale from one stroke to the next."""
        for i, char in enumerate(word):
            phase = seed*8.713 + 2.439*i
            size = .1*height*(1+.049*cos(phase))
            advance, *paths = self.hand[char]
            slope = .148 + .061*sin(phase)
            baseline = y + .049*height*sin(phase*.64)
            for path in paths:
                points = [(x+size*(u+slope*v),baseline+size*v) for u,v in zip(path[::2],path[1::2])]
                if len(points)>3:
                    points = _rounded(points,1)
                self.stroke(points, width*(1+.159*sin(phase)), 2.63+.86*cos(phase))
            x += size*(advance + .498 + .32*sin(phase))


class Taproom(Workshop):
    def furnish(self, width, depth, height):
        self.lamps = []
        self.half = width * .5 - .284
        self.ceiling = height - .20 - FLOOR
        with self.b.transform((0, 0, FLOOR)):
            self.joinery(width, depth, height)
            self.front_window()
            self.entrance()
            self.window_table()
            self.common_table()
            self.fireplace()
            self.serving_bar()
            self.store()
            self.chandelier()
            self.footfall()

    def light(self, name, loc, power, radius, color=(1., .488, .174)):
        center = tuple(self.b._xf @ Vector(loc))
        self.lamps.append((name, center, power, color, radius))

    def joinery(self, width, depth, height):
        from houses import House
        b, rng = self.b, self.r
        shell = House(self.seed, width, depth, 3, 'inn', 2)
        span = self.half * 2
        top = self.ceiling
        # The reveals terminate on the same patches as the exterior shell.
        for side, (x, y, length) in enumerate(((0, .284, width), (self.half, depth / 2, depth),
                                                (0, depth - .284, width), (-self.half, depth / 2, depth))):
            with b.transform((x, y, 0), side * pi / 2):
                runs = []
                start = .288 - length * .5
                for op in shell.apertures(side, 0, length, 0, height):
                    sill = op.sill - FLOOR
                    head = sill + op.h
                    with b.transform((op.x, 0, 0)):
                        for s in (-1, 1):
                            leg = s * (op.w / 2 + .046)
                            b.box((leg, .026, sill + op.h / 2), (.107, .07, op.h + .087),
                                  'wood', bevel=.008, tint=.89)
                            b.box((leg - s * .026, .061, sill + op.h / 2),
                                  (.026, .017, op.h + .064), 'oak', bevel=.004, tint=.61)
                            for z in (sill + .089, head - .087):
                                _spindle(b, (leg + .017 * s, .054, z), (leg + .017 * s, .064, z),
                                         .008, 'char', n=6)
                        b.box((0, .043, head + .073), (op.w + .296, .096, .146),
                              'timber', bevel=.011, tint=1.283)
                        b.box((0, .049, head + .146), (op.w + .357, .142, .036),
                              'wood', bevel=.006, tint=.71)
                        if op.use == 'door':
                            runs.append((start, op.x - op.w / 2 - .097))
                            start = op.x + op.w / 2 + .097
                            b.box((0, .041, .027), (op.w + .046, .188, .054),
                                  'wood', bevel=.009, tint=.81)
                        else:
                            b.box((0, .046, sill - .116), (op.w + .204, .076, .077),
                                  'wood', bevel=.009, tint=.842)
                runs.append((start, length * .5 - .288))
                for left, right in runs:
                    width_run = right - left
                    center = (left + right) * .5
                    b.box((center, .014, .266), (width_run, .033, .532), 'timber', tint=.846)
                    n = max(2, round(width_run / .207))
                    for i in range(n):
                        x0 = left + (i + .5) * width_run / n
                        b.box((x0, .035, .263), (width_run / n - .004, .029, .481),
                              'wood', bevel=.004, tint=rng.uniform(.534, .919))
                    for z, h, d in ((.064, .126, .086), (.486, .077, .068), (.536, .033, .091)):
                        b.box((center, d * .5, z), (width_run, d, h), 'timber',
                              bevel=.006, tint=1.214)
        for j in range(15):
            x = (j - 7) * .434
            b.box((x, depth / 2, top - .055), (.139, depth - .565, .125),
                  'wood', bevel=.006, tint=rng.uniform(.542, .824))
        for y in (.436, 2.739, 4.817, 7.394, depth - .429):
            b.box((0, y, top - .189), (span, .224, .233), 'timber',
                  bevel=.015, tint=rng.uniform(.818, 1.184))
            for sign in (-1, 1):
                x = sign * (self.half - .089)
                b.box((x, y, top - .322), (.237, .262, .154), 'wood', bevel=.011, tint=.737)
                if abs(y - 4.817) > .1:
                    b.beam((x, y, top - .856), (x - sign * .612, y, top - .281),
                           .148, .156, 'timber', bevel=.01, tint=1.212)
                if y < .6 or y > 7.0:
                    self.post((x, y, 0), top - .298)
        # Single king post at the end of the communal table.
        with b.transform((-.652, 4.817, 0)):
            self.post((0, 0, 0), top - .303)
            for side in (-1, 1):
                b.beam((side * .029, 0, top - .981), (side * .716, 0, top - .287),
                       .141, .151, 'wood', bevel=.009, tint=.745)
                for x, z in ((.123, top - .886), (.614, top - .387)):
                    _spindle(b, (side * x, -.083, z), (side * x, .083, z), .014, 'oak')
        # A limewashed stud partition hides the larder without closing the right aisle.
        left, right = -self.half, 1.374
        center, length = (left + right) / 2, right - left
        b.box((center, 8.214, top / 2), (length, .126, top), 'ochre',
              bevel=.012, tint=(.66, .721, .825))
        for x in (left + .117, -.929, right - .086):
            self.post((x, 8.214, 0), top - .093)
        for z in (.106, 2.488, top - .168):
            b.box((center, 8.214, z), (length, .195, .168), 'timber', bevel=.009)
        for x in (left + .137, right - .114):
            s = 1 if x < 0 else -1
            b.beam((x, 8.214, 2.51), (x + .829 * s, 8.214, top - .144),
                   .172, .114, 'wood', bevel=.009, tint=.72)

    def post(self, loc, h):
        b = self.b
        with b.transform(loc):
            b.box((0, 0, h / 2), (.188, .188, h), 'timber', bevel=.012, tint=1.13)
            for z, w, height, mat in ((.102, .243, .204, 'stone'), (.221, .224, .068, 'wood'),
                                      (.285, .213, .056, 'iron'), (h - .186, .203, .049, 'iron'),
                                      (h - .102, .239, .122, 'wood'), (h - .02, .273, .061, 'timber')):
                b.box((0, 0, z), (w, w, height), mat, bevel=.008, tint=.787)

    def front_window(self):
        b = self.b
        with b.transform((-1.516, .433, 2.662)):
            _spindle(b, (-1.319, 0, 0), (1.319, 0, 0), .017)
            for sign in (-1, 1):
                x = sign * 1.272
                _spindle(b, (x, -.149, 0), (x, .019, 0), .014)
                b.ball((sign * 1.344, 0, 0), .037, 'brass')
                phase = .63 if sign == 1 else 2.438
                height = 1.794 if sign == -1 else 1.716
                width = .528 if sign == -1 else .437

                def point(u, t, offset=0):
                    gathered = exp(-((t - .623) / .193) ** 2)
                    reach = width * (1 - .648 * gathered - .287 * t)
                    x = sign * (1.208 - u * reach + .037 * sin(4.59 * t + phase))
                    ripple = .048 * sin(27.3 * u + t * 2.1 + phase) + .016 * sin(51 * u - t * 4.7)
                    y = .013 + ripple * (1 - .734 * gathered) + .068 * sin(t * 3.41)
                    y += t ** 4 * (.078 + .031 * sin(10 * u + phase))
                    z = -.027 - t * height + t * (.026 * cos(13 * u + phase) - .046 * u)
                    z -= .017 * sin(pi * u * 6) ** 2 * (1 - t)
                    return x, y + offset, z

                rows = [[point(i / 47, j / 29) for i in range(48)] for j in range(30)]
                _sheet(b, rows, 'canvas', .852 if sign == -1 else .921, (.79, height), flip=sign < 0)
                for t in (.905, .93, .956):
                    trim = [[point(i / 47, t + step, .0019) for i in range(48)]
                            for step in (0, .008 if t == .93 else .003)]
                    _sheet(b, trim, 'red', .779, flip=sign < 0)
                b.rope(rows[-1], .0031, 'canvas', n=4, tint=.692)
                b.rope([row[-1] for row in rows], .003, 'canvas', n=4, tint=.744)
                for k in range(7):
                    x, y, z = point(k / 6, 0)
                    _loop(b, (x, 0, -.012), .031 + abs(y) * .59, .043, .005, 'brass',
                          (0, pi / 2, 0), n=12, sides=5)
                near = point(1., .615)
                outer = point(.0, .622)
                cord = [(outer[0] + sign * .037, -.137, near[2] + .023),
                        (near[0] - sign * .026, .036, near[2] + .034),
                        (near[0] - sign * .018, .105, near[2] + .022),
                        (near[0] + sign * .034, .127, near[2] - .012),
                        (outer[0], .122, outer[2] - .018),
                        (outer[0] + sign * .037, -.137, outer[2] + .013)]
                b.rope(_rounded(cord), .009, 'rope', n=7, tint=.816)
                p = cord[3]
                end = (p[0] - sign * .017, p[1] + .009, p[2] - .188)
                b.rope([p, end], .006, 'rope')
                b.ball(end, (.016, .016, .023), 'brass', n=8, rings=5)
                b.cyl(end, (end[0], end[1], end[2] - .083), .012, 'rope', n=10, r2=.029)
        with b.transform((-.028, .288, 1.897), pi):
            self.sconce()

    def entrance(self):
        b = self.b
        with b.transform((-self.half, 1.974, 0), pi / 2):
            self.hooks(2.187, clothes=True)
        with b.transform((self.half, .849, 0), -pi / 2):
            self.hooks(.656)
        self.cask((2.799, .842, 0), .687, .234, .872, opened=True, handle=True)
        for i in range(3):
            p = (2.767 + i * .042, .771 + i * .071, .064)
            q = (2.99 - i * .069, .75 + i * .197, 1.089 + .148 * i)
            _spindle(b, p, q, .016, 'wood')
            b.ball(q, (.026, .026, .042), 'brass', n=8, rings=4)
        # Mat woven in strips with a dark border and worn fringe.
        with b.transform((1.774, .913, 0), .033):
            for i in range(28):
                y = (i - 13.5) * .025
                color = 'red' if i in (1, 3, 4, 23, 24, 26) else 'rope'
                b.box((.005 * sin(i), y, .006), (1.22, .026, .012), color, bevel=.003,
                      tint=self.r.uniform(.481, .791))
                for side in (-1, 1):
                    b.rope([(side * .606, y, .007), (side * .63, y + .005 * sin(i), .006),
                            (side * self.r.uniform(.642, .679), y + .009 * cos(i), .004)],
                           .003, 'rope', n=4, tint=.579)

    def hooks(self, length, clothes=False):
        b = self.b
        z = 1.863
        b.box((0, -.041, z), (length, .073, .151), 'wood', bevel=.012, tint=.782)
        b.box((0, -.067, z + .079), (length + .032, .123, .028), 'timber', bevel=.005)
        count = 5 if clothes else 2
        for i in range(count):
            x = (i - (count - 1) / 2) * (length - .227) / (count - 1)
            with b.transform((x, -.073, z)):
                b.box((0, -.009, 0), (.046, .024, .121), 'iron', bevel=.005)
                b.rope(_rounded([(0, 0, .018), (0, -.093, -.071), (0, -.162, -.042),
                                 (0, -.168, .041)]), .012, 'iron')
                b.ball((0, -.168, .041), .018, 'brass', n=8, rings=4, tint=.731)
                if clothes and i in (0, 2, 3):
                    self.wrap('blue' if i == 0 else 'canvas' if i == 2 else 'green',
                              .53 if i < 3 else .336, 1.243 if i == 0 else .953 - .14 * (i - 2))

    def wrap(self, cloth, width, length):
        b, rng = self.b, self.r
        phase = rng.uniform(-pi, pi)
        b.rope([(0, -.102, -.131), (-.027, -.119, .017), (.003, -.145, .026),
                (.032, -.141, -.006), (.025, -.133, -.147)], .008, cloth, n=5)
        rows = []
        for j in range(24):
            t = j / 23
            row = []
            for i in range(26):
                u = i / 25
                drape = .11 + .89 * (1 - exp(-6.54 * t))
                x = width * (u - .5) * drape + .054 * t * sin(4.1 * t + phase)
                y = -.128 - .046 * drape * sin(25 * u + 2.51 * t + phase) - .018 * sin(41 * u - t)
                z = -.091 - length * t + t * (.049 * sin(10 * u + phase) + .101 * (u - .5))
                row.append((x, y, z))
            rows.append(row)
        _sheet(b, rows, cloth, .783, (width, length), flip=True)
        for seam in (rows[-1], [row[0] for row in rows], [row[-1] for row in rows]):
            b.rope(seam, .005, cloth, n=5, tint=.522)

    def candle(self, loc, height=.155, lift=.156, lit=True, power=1.75, metal='brass', fine=False):
        b, rng = self.b, self.r
        count = 50 if fine else 12
        with b.transform(loc):
            if lift > .025:
                profile = [(.071, 0), (.074, .014), (.067, .022), (.052, .026),
                           (.032, .037), (.019, .059), (.014, lift * .638),
                           (.027, lift * .714), (.026, lift * .772), (.018, lift - .023)]
                _turn(b, profile, metal, .951, n=count, caps=True)
            else:
                _spindle(b, (0, 0, 0), (0, 0, lift), .019, metal)
            _turn(b, [(.017, lift - .026), (.062, lift - .009), (.067, lift + .006),
                      (.062, lift + .009), (.053, lift + .002), (.034, lift - .003),
                      (.032, lift + .044), (.028, lift + .047), (.027, lift)],
                  metal, .864, n=count, caps=True)
            with b.transform((0, 0, lift + .013)):
                rows = []
                for z, r in ((0, .027), (.71, .026), (.963, .027), (1, .023), (.947, .016),
                             (.919, .003)):
                    row = []
                    for i in range(count + 1):
                        a = tau * i / count
                        rad = r * (1 + .031 * sin(5 * a + height * 7.71))
                        dz = max(0, z - .7) * (.023 * cos(3 * a + height) + .01 * sin(7 * a))
                        row.append((rad * cos(a), rad * sin(a), z * height + dz))
                    rows.append(row)
                wax = near.finish('wax') if fine else 'tallow'
                _sheet(b, rows, wax, 1.184)
                for i in range(7 if fine else 3):
                    a = rng.uniform(-pi, pi)
                    x, y = .025 * cos(a), .025 * sin(a)
                    h = rng.uniform(.013, min(height * .74, .083))
                    b.ball((x, y, .971 * height - h * .5), (.005, .004, h / 2),
                           wax, n=10 if fine else 7, rings=6 if fine else 5, rot=a, tint=1.094)
                    b.ball((x, y, .974 * height - h), (.0041, .0043, .0064),
                           wax, n=9 if fine else 6, rings=5 if fine else 4, tint=1.121)
                wick = height * .942 + .011
                b.rope([(0, 0, height * .892), (0, 0, wick), (.003, .001, wick + .008)],
                       .0016, 'char', n=5)
                if lit:
                    bend = rng.uniform(.009, .021)
                    if fine:
                        near.flame(b, wick, bend)
                    else:
                        rows = [[(x + bend * t * t, y + t * .003, wick + .047 * t)
                                 for x, y, _ in _circle(r, 0, n=9)]
                                for t, r in ((0, .002), (.19, .0082), (.35, .0089), (.61, .0058),
                                             (.796, .0034), (1, .0003))]
                        _sheet(b, rows, 'flame', (1.611, 1.298, .994))
                    if power > 0:
                        self.light('Tallow wick', (.006, -.007, wick + .029), power, .048)

    def sconce(self):
        b = self.b
        b.box((0, -.024, 0), (.095, .048, .314), 'timber', bevel=.009, tint=.697)
        for z in (-.123, .123):
            _spindle(b, (0, -.043, z), (0, -.064, z), .018, 'brass')
        b.rope(_rounded([(0, -.046, .027), (0, -.122, -.063), (0, -.172, -.071),
                         (0, -.226, -.037), (0, -.226, .018)]), .012, 'iron', n=8)
        self.candle((0, -.226, .012), .198, .028, metal='iron')

    def chandelier(self):
        b, rng = self.b, self.r
        with b.transform((.496, 4.817, 2.269), .231):
            top = self.ceiling - 2.269 - .29
            _spindle(b, (0, 0, top - .124), (0, 0, top), .019)
            _loop(b, (0, 0, top - .134), .033, .042, .009, 'iron', (pi / 2, 0, 0))
            _turn(b, [(.433, -.038), (.451, -.038), (.451, .031), (.433, .031), (.433, -.038)],
                  'iron', .812, n=40, smooth=False)
            for z in (-.03, .022):
                _loop(b, (0, 0, z), .452, .452, .005, 'brass', n=40)
            for i in range(6):
                with b.transform(rot=i * tau / 6):
                    if not i % 2:
                        _link_line(b, (.439, 0, .026), (.009, 0, top - .151),
                                   sag=.009, wire=.0062)
                    b.rope(_rounded([(.442, 0, .007), (.509, 0, -.086), (.566, 0, -.083),
                                     (.614, 0, -.043), (.61, 0, .044)]), .011, 'iron', n=6)
                    _spindle(b, (.427, 0, .006), (.466, 0, .006), .016, 'brass')
                    self.candle((.61, 0, .036), rng.uniform(.137, .221), .021, i != 2,
                                power=0, metal='iron')
            for side in (-1, 1):
                self.light('Hanging wheel', (side * .369, 0, .259), 5.23, .274)

    def tankard(self, loc, rot=0, ale=0., fine=False):
        b, rng = self.b, self.r
        with b.transform(loc, rot):
            n = 16 if fine else 12
            _turn(b, [(.059, .004), (.052, .153), (.048, .153), (.051, .016)],
                  'timber', .759, n=n, caps=True, smooth=False)
            for j in range(n):
                a, span = j * tau / n, tau * .976 / n
                rows = [_circle(r, z, 1, a, span) for r, z in
                        ((.062, .001), (.055, .153), (.048, .155), (.048, .143))]
                _sheet(b, rows, 'oak', rng.uniform(.588, 1.045), (.022, .156),
                       smooth=False, uv_origin=(.203 + .024 * j, .27 + rot))
            for z, r in ((.014, .063), (.113, .0583), (.146, .0571)):
                _strap(b, r, z, .012, 'steel', .631, n=n, taper=-.0006, thickness=.0021)
                b.ball((0, -r, z), .0031, 'brass', n=6, rings=3)
            # Laminated handle, with a brass tang at either pivot.
            points = _rounded([(.056, 0, .13), (.088, 0, .152), (.115, 0, .143),
                               (.108, 0, .093), (.091, 0, .051), (.061, 0, .041)])
            b.rope(points, .0092, 'wood', n=7)
            for x, z in ((.054, .13), (.061, .041)):
                _spindle(b, (x - .001, 0, z), (x + .009, 0, z), .012, 'brass')
            if ale:
                r = .051 - ale * .003
                top = .016 + .135 * ale
                b.cyl((0, 0, top - .004), (0, 0, top), r, 'fruit', n=24,
                      tint=(.282, .083, .008))
                for i in range(41 if fine else 11):
                    a = rng.uniform(0, tau)
                    d = r - .0035 - rng.uniform(0, .014) ** 2 / .014
                    size = rng.uniform(.0013, .005)
                    b.ball((d * cos(a), d * sin(a), top + size * .31),
                           (size, size, size * .626), 'tallow', n=6, rings=4,
                           tint=rng.uniform(.72, 1.19))

    def wet_ring(self, loc, radius=.062):
        b, rng = self.b, self.r
        with b.transform(loc):
            for phase, span, weight in ((.037, 1.746, .0034), (2.284, .454, .0014),
                                        (3.311, 2.773, .0021)):
                points = _circle(radius, 0, 16, phase, span)
                b.rope(points, weight, 'leather', n=5, tint=(.51, .339, .231))
            for i in range(8):
                x, y = rng.uniform(-.105, .136), rng.uniform(-.073, .086)
                size = rng.uniform(.0014, .0043)
                b.ball((x, y, .0006), (size, .94 * size, .44 * size),
                       'fruit', n=6, rings=3, tint=(.069, .022, .003))

    def spoon(self, loc, rot=0.):
        b = self.b
        with b.transform(loc, rot):
            rows = [[(x * 1.39, y, z) for x, y, _ in _circle(r, 0, 18)] for r, z in
                    ((.002, 0), (.011, .0014), (.018, .0047), (.024, .011), (.024, .0127),
                     (.022, .0128), (.017, .0065), (.01, .0031), (.002, .0016))]
            _sheet(b, rows, 'steel', .818)
            b.rope([(x, y, .0121) for x, y, z in rows[3]], .0013, 'steel', n=5)
            points = [(.026, 0, .01), (.052, 0, .016), (.138, 0, .009), (.176, 0, .003)]
            b.rope(_rounded(points), .0036, 'steel', n=7, tint=.904)
            b.ball((.169, 0, .004), (.027, .009, .0033), 'steel', n=9, rings=5,
                   rot=(0, .041, 0), tint=.788)

    def stew(self, loc, fine=False):
        b, rng = self.b, self.r
        with b.transform(loc):
            if fine:
                profile = [(.046, 0), (.053, .002), (.054, .007), (.051, .011),
                           (.067, .014), (.087, .022), (.104, .035), (.119, .054),
                           (.128, .073), (.129, .078), (.127, .081), (.123, .082),
                           (.12, .079), (.116, .068), (.107, .049), (.089, .032),
                           (.067, .024), (.043, .022), (.011, .021)]
                _turn(b, profile, 'ceramic', .93, n=56, caps=True)
                _turn(b, [(.107, .037), (.12, .054), (.123, .061)],
                      'copper', .904, n=56)
                for radius, z in ((.126, .066), (.1296, .076)):
                    _loop(b, (0, 0, z), radius, radius, .0014, 'pottery', n=56, sides=4)
            else:
                self.pottery((0, 0, 0), .079, .131, kind='bowl', mat='ceramic', stripe='copper')
            broth=near.finish('broth') if fine else 'fruit'
            _turn(b, [(.079, .032), (.106, .047), (.108, .052), (.103, .05), (.001, .05)],
                  broth, 1. if fine else (.356, .083, .018), n=54 if fine else 36, caps=True)
            for i in range(21):
                d = .088 * sqrt(i / 21)
                a = i * 2.4
                h = rng.uniform(.009, .017)
                color = rng.choice(((.91, .551, .185), (.831, .154, .017), (.119, .037, .012)))
                b.box((d * cos(a), d * sin(a), .048 + rng.uniform(-.008, .003)),
                      (.023, .015, 1.59 * h), 'fruit', rot=(.19 * sin(i), .437 * cos(i), a),
                      bevel=.006, tint=color)
            for i in range(38 if fine else 12):
                a = rng.uniform(0, tau)
                d = .097 * sqrt(rng.random())
                b.ball((d * cos(a), d * sin(a), .0512), (.0061, .0023, .0016), 'leaf',
                       n=6, rings=3, rot=a * 3.18, tint=rng.uniform(.647, 1.569))
            if fine:
                for i in range(56):
                    a = rng.random() * tau
                    d = .099 * sqrt(rng.random())
                    r = rng.uniform(.00074, .0031)
                    b.ball((d * cos(a), d * sin(a), .0503), (1.21 * r, r, r * .376),
                           near.finish('oil'), n=8, rings=4, tint=.963)

    def bread(self, loc, length=.265, width=.151, h=.105, rot=0., slices=3, tint=1.,
              half=False, slice_depth=0., seeds=0):
        if not (half or slice_depth):
            return super().bread(loc, length, width, h, rot, slices, tint, seeds=seeds)
        # Close food photography needs a continuous crust across the rounded shoulder.
        b, rng = self.b, self.r
        n = 58
        us = (0, .21, .83, 1.) if slice_depth else [sin(.5 * pi * i / 37) for i in range(38)]
        with b.transform(loc, rot):
            rows, tones = [], []
            for u in us:
                row = []
                taper = 1 if slice_depth else sqrt(max(.0001, 1 - u ** 2.347))
                for j in range(n):
                    a = tau * j / n - pi
                    grain = .012 * sin(11 * a + 8.41 * u) + .009 * cos(17 * a - 18.3 * u)
                    grain += .0072 * sin(21 * a + 41.17 * u)
                    rounded = max(0, cos(a)) ** 3
                    mark = 0.
                    toasted = .952 + .178 * cos(a * 2.31 + 4 * u) + .083 * sin(a * 5.71 - u * 6.91)
                    if not slice_depth:
                        for cut in (.257, .671):
                            offset = (u - cut - sin(a) * .159) / .073
                            mark += (.075 * exp(-((abs(offset) - .849) / .683) ** 2)
                                     - .129 * exp(-offset ** 2)) * rounded
                            toasted += .643 * exp(-((offset + .39) / .911) ** 2) * rounded
                    y = width * .5 * taper * sin(a) * (1. + .029 * sin(3 * a + u) + grain)
                    z = .329 + (.644 if cos(a) > 0 else .469) * cos(a) * taper
                    z += taper * (grain + .023 * sin(5 * a + u * 4.5) + mark)
                    depth = slice_depth or length * .5
                    x = u * depth + grain * min(1, 3 * u) * (.073 if half else .018)
                    row.append((x, y, max(0, z) * h))
                    if u != us[-1]:
                        tone = tint * toasted * rng.uniform(.879, 1.094)
                        tones.append((tone, tone * (.931 + .612 * max(mark, 0)), tone * .806))
                rows.append(row + [row[0]])
            # Ease the corners of the scored shoulder without erasing its ridges.
            for k,row in enumerate(rows):
                smoothed=[tuple(.181*row[(i-1)%n][d]+.638*row[i][d]+.181*row[(i+1)%n][d]
                                for d in range(3)) for i in range(n)]
                rows[k]=smoothed+[smoothed[0]]
            _sheet(b, rows, near.finish('crust'), flip=True)
            b.tints[-len(tones):] = tones
            self.crumb_face(rows[0][:-1], h)
            if slice_depth:
                with b.transform((slice_depth, 0, 0), (0, 0, pi)):
                    self.crumb_face([(0, -y, z) for x, y, z in rows[-1][:-1][::-1]], h, holes=False)
            else:
                b.face(rows[-1][:-1][::-1], 'bread', tint=tint * .873)
            for i in range(seeds):
                k = rng.randrange(2, len(rows) - 4)
                j = n // 2 + rng.randrange(-7, 8)
                x, y, z = rows[k][j]
                b.ball((x, y, z + .0009), (.0047, .0021, .0014), 'crumb', n=6, rings=4,
                       rot=(.316 * sin(i), .376 * cos(i), 2.314 * i), tint=rng.uniform(.4, .826))

    def crumb_face(self, outline, h, holes=True):
        # Constrain a random crumb field to the actual sawn outline of the loaf.
        b, rng = self.b, self.r
        rind = [(0, .945 * y, .933 * z + .027 * h) for _, y, z in outline]
        _sheet(b, [outline + [outline[0]], rind + [rind[0]]],
               'bread', (1.33, 1.572, 1.82), smooth=False)
        points = [Vector((y, z)) for _, y, z in reversed(rind)]
        border = tuple(range(len(rind)))
        limit = max(abs(y) for _, y, z in rind)
        for j in range(443 if holes else 77):
            points.append(Vector((rng.uniform(-limit, limit), rng.uniform(.028 * h, .985 * h))))
        xy, _, cells, *_ = delaunay_2d_cdt(points, [], [border], 1, .000005, False)
        used = sorted({i for cell in cells for i in cell})
        remap = {i: k for k, i in enumerate(used)}
        xy = [xy[i] for i in used]
        verts = [(0., y, z) for y, z in xy]
        faces, tints = [], []

        def polygon(ids, tone):
            faces.append(ids)
            tints.append((tone, tone * .968, tone * .899))

        for indices in cells:
            face = tuple(remap[i] for i in reversed(indices))
            if not holes or rng.random() < .586:
                polygon(face, rng.uniform(.862, 1.132))
                continue
            center = sum((xy[i] for i in face), Vector((0, 0))) / len(face)
            scale = rng.uniform(.207, .677)
            base = len(verts)
            for k, i in enumerate(face):
                p, q = xy[i], xy[face[(k + 1) % len(face)]]
                for t,weight in ((0,.526),(.25,.773),(.5,.945),(.75,.773)):
                    y,z=center.lerp(p.lerp(q,t),scale*weight*rng.uniform(.942,1.057))
                    verts.append((0,y,z))
            for k,i in enumerate(face):
                a=base+k*4
                c=base+((k+1)%len(face))*4
                polygon((i,face[(k+1)%len(face)],c,a+3,a+2,a+1,a),rng.uniform(.89,1.107))
            bottom=len(verts)
            verts.append((rng.uniform(.00074,.00321),center.x,center.y))
            for k in range(4*len(face)):
                polygon((base+k,base+(k+1)%(4*len(face)),bottom),rng.uniform(.434,.747))
        b.mesh(verts, faces, near.finish('crumb'))
        b.tints[-len(tints):] = tints

    def bench(self, loc, length, rot=0.):
        b = self.b
        with b.transform(loc, rot):
            for s in (-1, 1):
                x = s * (length / 2 - .149)
                b.box((0, s * .082, .421), (length, .161, .055), 'wood', bevel=.008,
                      tint=.961 + .124 * s)
                b.box((x, 0, .352), (.124, .307, .086), 'timber', bevel=.006)
                for sign in (-1, 1):
                    b.beam((x, sign * .141, .005), (x, sign * .074, .39),
                           .071, .064, 'wood', bevel=.005, tint=.843)
                    _spindle(b, (x, sign * .077, .393), (x, sign * .077, .45), .007, 'iron')
            b.box((0, 0, .319), (length - .116, .061, .111), 'timber', bevel=.005)

    def chair(self, loc, h=.438, rot=0.):
        b = self.b
        with b.transform(loc, rot):
            _turn(b, [(.148, h - .061), (.173, h - .05), (.184, h - .045),
                      (.186, h - .029), (.183, h - .012), (.173, h - .005),
                      (.152, h), (.129, h - .003), (.103, h - .008), (.031, h - .011)],
                  'wood', 1.064, n=24, caps=True)
            _strap(b, .187, h - .039, .01, 'iron', .811, n=24, thickness=.003)
            for k in range(4):
                with b.transform(rot=k * pi / 2):
                    a = Vector((.195, 0, .003))
                    c = Vector((.117, 0, h - .012))
                    axis = c - a
                    with b.transform(a, axis.to_track_quat('Z', 'Y')):
                        profile = ((.019, 0), (.025, .014), (.026, .036), (.021, .071),
                                   (.018, .174), (.026, .263), (.028, .34), (.021, .395),
                                   (.021, .567), (.028, .734), (.023, .81), (.032, .847),
                                   (.031, .869), (.021, .903), (.023, 1.0))
                        _turn(b, [(r, t * axis.length) for r, t in profile],
                              'wood', .728 + .24 * sin(k + rot), n=10, caps=True)
                    _spindle(b, (.118, 0, h - .027), (.118, 0, h - .004), .014, 'oak', n=9, tint=.641)
                    b.beam((.168, 0, h * .311), (0, .168, h * .311),
                           .026, .039, 'wood', bevel=.004, tint=.742)
                    _spindle(b, (.183, 0, h - .037), (.191, 0, h - .037), .006, 'brass', n=6)
            if h > .62:
                _loop(b, (0, 0, h * .317), .182, .182, .011, 'iron', n=24)

    def window_table(self):
        b = self.b
        with b.transform((-1.481, 1.066, 0), -.019):
            start=len(b.verts)
            self.trestle((0, 0, 0), 2.163, .817, .779, finish='wood')
            # Resolve the actual last plank, including the sub-millimetre set-down.
            inv=b._xf.inverted()
            points=(inv@Vector(p) for p in b.verts[start:])
            top=max(v.z for v in points if abs(v.x)>.961 and v.y>.251)-.779
            self.bench((.368, .666, 0), 1.203, .089)
            self.chair((-.683, .757, 0), rot=.276)
            with b.transform((0, 0, .779)):
                with b.transform((.649, 0, 0), pi):
                    self.table_linen((0, 0, 0), .566, .821, .319, stripe='blue')
                near.breadboard(self,(-.014,.063,0),3.249)
                self.stew((.595, .157, .007), fine=True)
                self.spoon((.769, .069, .007), 1.216)
                self.pottery((-.829, -.191, 0), .296, .107, 3.366, 'jug', 'ceramic',
                             tint=(.856, .927, .88), stripe='copper', fine=True)
                self.wet_ring((-.693, .086, .0001))
                self.tankard((-.542, .193, 0), 2.918, .813, fine=True)
                with b.transform((-.381,-.198,0),0,(1.118,1.118,1.036)):
                    near.saucer(b,True)
                near.farmhouse_cheese(b,(-.466,-.204,.00865),-.097)
                self.candle((.769, -.193, .007), .143, .194, fine=True, power=1.423)
                self.pottery((.327, -.247, 0), .099, .047, -.603, 'cup',
                             'pottery', .676, 'ceramic', fine=True)
                with b.transform((.327,-.247,0)):
                    _turn(b,[(.033,.055),(.0397,.063),(.039,.064),(.036,.0632),(.002,.063)],
                          near.finish('roast'),1.23,n=36,caps=True)
                    _loop(b,(0,0,.0636),.038,.038,.00084,'bread',tint=.571,n=32,sides=5)
                near.fallen_crumbs(b,top)

    def common_table(self):
        b = self.b
        with b.transform((-2.004, 4.104, 0), pi / 2):
            self.trestle((0, 0, 0), 2.297, .821, .783)
            self.bench((-.016, .794, 0), 2.17, -.017)
            self.chair((-.641, -.757, 0), rot=.317)
            self.chair((.133, -.682, 0), rot=.837)
            self.pottery((-.886, .167, .783), .321, .121, -.618,
                         'jug', 'pottery', 1.168, 'ceramic')
            self.tankard((-.727, -.239, .783), -2.027)
            self.stew((-.381, -.157, .783))
            self.spoon((-.169, -.203, .783), -1.662)
            self.candle((-.074, .161, .783), .237, .209, power=1.901)
            self.pottery((.262, .017, .783), .097, .167, kind='bowl',
                         mat='ceramic', tint=.874, stripe='clay')
            for k in range(5):
                a = k * tau / 5
                self.apple((.262 + .087 * cos(a), .016 + .087 * sin(a), .872),
                           .045, 'apple', bare=True)
            self.apple((.263, .014, .914), .053, 'pear')
            self.bread((.765, -.074, .783), .349, .192, .143, .713, slices=3)
            self.tankard((.848, .232, .783), .197, .58)
        with b.transform((2.498, 5.355, 0), pi / 2 + .047):
            self.trestle((0, 0, 0), 1.174, .731, .764)
            self.chair((.197, .671, 0), rot=.251)
            self.pottery((-.353, -.167, .764), .194, .078, .736, 'jar',
                         'ceramic', .801, 'pottery')
            self.candle((.369, -.139, .764), .123, .163, lit=False)
            self.pottery((.097, .136, .764), .119, .053, .94, 'cup', 'ceramic', .829, 'copper')
            self.wet_ring((-.089, .11, .765), .041)

    def fireplace(self):
        b, rng = self.b, self.r
        with b.transform((self.half, 3.553, 0), -pi / 2):
            for j in range(5):
                b.box(((j - 2) * .384, -.562, .048), (.381, 1.124, .096),
                      'granite', bevel=.008, tint=rng.uniform(.583, .927))
            b.box((0, -.094, .671), (1.647, .188, 1.173), 'brick', tint=.143)
            for j in range(7):
                for i in range(5):
                    x = (i - 2) * .244 + (.109 if j % 2 else -.012)
                    b.box((x, -.199, .167 + j * .131), (.241, .031, .127), 'clay',
                          bevel=.005, tint=rng.uniform(.054, .231))
            # Masonry jambs, a segmented arch with a larger keystone, timber lintel.
            for s in (-1, 1):
                b.box((s * .719, -.338, .677), (.321, .663, 1.166), 'brick',
                      bevel=.009, tint=.41)
                for j in range(7):
                    width = .329 if j % 2 else .271
                    b.box((s * (.548 + width / 2), -.704, .177 + .161 * j),
                          (width, .123, .156), 'sandstone', bevel=.009,
                          tint=rng.uniform(.562, .897))
                b.box((s * .718, -.723, .169), (.379, .153, .147), 'granite', bevel=.013)
                b.box((s * .712, -.739, .704), (.359, .147, .086), 'stone', bevel=.011)
                b.box((s * .719, -.706, 1.276), (.369, .206, .129), 'stone', bevel=.012)
            for j in range(13):
                a1, a2 = pi * (j + .011) / 13, pi * (j + .985) / 13
                deep = -.793 if j == 6 else -.763 + rng.uniform(-.005, .004)
                h = .608 if j == 6 else .562
                ring = [(.551 * cos(a1), .707 + .412 * sin(a1)),
                        (.727 * cos(a1), .707 + h * sin(a1)),
                        (.727 * cos(a2), .707 + h * sin(a2)),
                        (.551 * cos(a2), .707 + .412 * sin(a2))]
                verts = [(x, y, z) for y in (deep, -.249) for x, z in ring]
                faces = [(0, 1, 2, 3), (7, 6, 5, 4)]
                for i in range(4):
                    k = (i + 1) % 4
                    faces.append((i, i + 4, k + 4, k))
                b.mesh(verts, faces, 'stone', tint=rng.uniform(.61, 1.08))
                b.tints[-1] = (.253, .239, .228)
                fill = [ring[3], ring[2], (ring[2][0], 1.335),
                        (ring[1][0], 1.335), ring[1], ring[0]]
                b.face([(x, -.69, z) for x, z in fill], 'brick', tint=.469)
            b.box((0, -.437, 1.362), (1.827, .871, .137), 'timber', bevel=.019, tint=.912)
            b.box((0, -.467, 1.449), (1.889, .931, .057), 'wood', bevel=.009, tint=.817)
            _rectangular_hull(b, [(.838, .339, 1.476, -.341), (.838, .339, 1.543, -.341),
                                  (.613, .296, 2.244, -.296), (.464, .255, 2.579, -.255),
                                  (.464, .255, self.ceiling, -.255)],
                              'plaster', (.714, .644, .55), bevel=.027)
            _spindle(b, (-.591, -.442, .888), (.592, -.442, .888), .018)
            _link_line(b, (-.094, -.442, .887), (-.094, -.449, .731), sag=0, wire=.0052)
            with b.transform((-.094, -.448, .383)):
                _turn(b, [(.093, 0), (.139, .024), (.182, .094), (.18, .169), (.151, .213),
                          (.17, .224), (.167, .246), (.147, .239), (.132, .209), (.161, .099),
                          (.102, .033)], 'iron', .431, n=22, caps=True)
                b.rope([(.187 * cos(pi * i / 16), 0, .157 + .194 * sin(pi * i / 16))
                        for i in range(17)], .009, 'iron')
                for s in (-1, 1):
                    _spindle(b, (s * .163, 0, .156), (s * .197, 0, .156), .019, 'steel', tint=.371)
            for x in (-.396, .396):
                _spindle(b, (x, -.749, .1), (x, -.749, .424), .019)
                b.ball((x, -.749, .423), .034, 'brass')
                b.box((x, -.568, .154), (.033, .424, .034), 'iron', bevel=.004)
                for y in (-.731, -.369):
                    b.box((x, y, .129), (.041, .041, .065), 'iron', bevel=.004)
            for z in (.164, .219):
                b.box((0, -.755, z), (.805, .027, .024), 'iron', bevel=.004)
            for j in range(11):
                x = (j - 5) * .063
                _spindle(b, (x, -.742, .165), (x, -.782, .269), .007)
            self.firebed()
            for j in range(28):
                x, y = rng.uniform(-.47, .51), rng.uniform(-1.098, -.773)
                r = rng.uniform(.003, .018)
                b.ball((x, y, .096), (r, .717 * r, r * .361), 'soot',
                       n=5, rings=3, tint=rng.uniform(.14, .66))
            for j in range(3):
                x = .49 + j * .112
                end = (x + .062, -.828, .847 + .114 * j)
                _spindle(b, (x, -.978, .109), end, .009)
                _loop(b, end, .018, .041, .007, 'iron', (pi / 2, 0, 0), n=12)
                if j == 1:
                    b.box((x, -.982, .111), (.091, .174, .021), 'iron', bevel=.007)
            b.box((.646, -.829, .782), (.399, .034, .016), 'iron', bevel=.004)
            for x in (.469, .811):
                b.box((x, -.786, .782), (.018, .127, .021), 'iron')
            self.candle((-.731, -.779, 1.478), .176, .162, lit=False, metal='iron')
            self.pottery((.632, -.716, 1.478), .237, .092, -.077,
                         'jug', 'ceramic', .824, 'clay')
            for j in range(2):
                self.pottery((.386, -.727, 1.478 + .038 * j), .074, .102,
                             kind='bowl', mat='pottery', tint=.691 + j * .266)
            self.bunch((-.559, -.911, 1.432), .348, .079, rot=.183, garlic=True)
            self.bunch((-.297, -.917, 1.435), .429, .091, rot=.561, herb='leaf')
            for x in (-.559, -.297):
                _spindle(b, (x, -.874, 1.431), (x, -.957, 1.431), .009, 'iron')

    @staticmethod
    def hearth_finish(hot):
        """Powdery ash scattered over either a cold crust or the live coal below it."""
        import bpy
        from materials import Graph
        m = bpy.data.materials.new('Taproom  ·  '+('Live coal' if hot else 'Wood ash'))
        m.diffuse_color = (.26,.032,.009,1) if hot else (.018,.014,.011,1)
        m.roughness = .906
        m.use_nodes = True
        g = Graph(m.node_tree)
        p = g.node('TexCoord').outputs['Object']
        tone = g.node('Attribute',attribute_name='Patina').outputs['Vector']
        grain = g.noise(g.vmath('MULTIPLY',p,(1.14,.329,1.23)),137,4,.733,.52,'Charred fibres')
        dust = g.noise(p,58,5,.692,.38,'Ash deposits')
        powder = g.math('ADD',dust,g.math('MULTIPLY',grain,.44))
        ash = g.remap(powder,.786,.963,0,1)
        dark = (.003,.002,.001) if hot else g.mul((.027,.024,.021),tone)
        pigment = g.mix(dark,(.062,.055,.047),ash)
        normal = g.bump(grain,.00167,.823)
        normal = g.bump(dust,.00113,.645,normal)
        params = {'Base Color':pigment,'Normal':normal,'Roughness':.903,'Specular IOR Level':.119}
        if hot:
            # The two existing practical lights still illuminate the cookware and room.
            m.cycles.emission_sampling = 'NONE'
            params['Emission Color'] = g.mul((1.,.411,.119),tone)
            params['Emission Strength'] = g.remap(powder,.546,.824,17.6,.012)
        bs = g.node('BsdfPrincipled',params)
        g.arrange(g.node('OutputMaterial',{'Surface':bs.outputs[0]}))
        return m

    def charred_billet(self, a, end, radius):
        """A split billet. Broken bark stands proud of the hot wood underneath."""
        b, start = self.b, Vector(a)
        axis = Vector(end) - start
        front = axis.cross(Vector((0, 0, 1))).normalized()
        up = front.cross(axis).normalized()
        # Four draws per station preserve the existing sequence for sparks and furnishings.
        grain = [tuple(self.r.random() for _ in range(4)) for j in range(13)]
        n = 15
        segments = 19 if axis.length<.7 else 26
        rings = []
        for k in range(segments+1):
            cut, twist, shrink, grain_angle = grain[(k*7)%13]
            row = []
            for j in range(n):
                angle = tau*j/n + .13*twist + .086*sin(4*j+2*k) + .097*cos(2.17*j+.216*k)
                t = (k+.417*(cut-.5)+.259*sin(1.47*j+k)+.167*cos(7.69*j+.387*k)) / segments
                v = front*cos(angle) + up*sin(angle)
                r = radius*(.835+.113*shrink+.081*sin(j*2.392+grain_angle*2))
                row.append((start + t*axis + r*v, v))
            rings.append(row)
        for row in (rings[0], rings[-1][::-1]):
            b.face([p for p, _ in row], 'char', tint=.287)
        for k, (here, there) in enumerate(zip(rings, rings[1:])):
            for j in range(n):
                i = (j+1) % n
                pairs = (here[j], there[j], there[i], here[i])
                base = [p for p, v in pairs]
                mid = sum(base, Vector()) / 4
                phase = 2.718*j + 2.211*k + 9.71*grain[k%13][2]
                # The mouth of the grate and the ends of the sticks burn cooler.
                heat = exp(-((mid.x+.046)/.32)**2 - ((mid.y+.498)/.21)**2)
                heat *= .64+.36*cos(phase)
                if heat > .193:
                    red = .0007+.073*heat**2.71
                    b.face(base, self.embers, tint=(red,red*(.031+.215*heat),red*.008))
                else:
                    b.face(base, 'char', tint=.084)
                # Small gaps open all the way to the live wood beneath the scales.
                uplift = radius*(.041+.038*(1+sin(phase)))
                foot, cap = [], []
                for h,(p,v) in enumerate(pairs):
                    q,w = pairs[(h+1)%4]
                    # Break the bark at a different station on each side of each flake.
                    for frac in (0,.5+.219*cos(phase+h)):
                        pt = p.lerp(q,frac)
                        normal = v.lerp(w,frac)
                        gap = .017+(.061+.091*heat)*(1+sin(phase+2.42*h+5*frac))
                        if frac: gap *= .48
                        foot.append(pt.lerp(mid,gap*.58)-.052*radius*normal)
                        cap.append(pt.lerp(mid,gap)+uplift*(.973+.257*cos(h+phase)+.46*frac)*normal)
                shade = .092+.077*sin(phase*3)
                centre = sum(cap,Vector())/8 + .031*radius*sum((p[1] for p in pairs),Vector())/4
                vertices = foot+cap+[centre]
                faces = [(8+(h-1)%8,8+h,16) for h in range(8)]
                faces += [((h-1)%8,h,8+h,8+(h-1)%8) for h in range(8)]
                b.mesh(vertices,faces,self.ash,tint=shade)
                for h in range(8):
                    ash = shade*(1.69+.989*sin(phase+h)) if cos(phase*2+h*.16)>.86 else shade
                    b.tints[-16+h] = (ash,ash*.916,ash*.841)
                    b.tints[-8+h] = (.026,.019,.018)

    def firebed(self):
        b, rng = self.b, self.r
        self.ash, self.embers = self.hearth_finish(False), self.hearth_finish(True)
        b.ball((0, -.491, .123), (.494, .241, .045), 'char', n=18, rings=5, tint=.174)
        for j in range(126):
            a, d = j * 2.39996, sqrt((j + 1) / 126)
            x, y = .454 * d * cos(a), -.492 + .216 * d * sin(a)
            z = .136 + .048 * (1 - d) + rng.uniform(-.013, .008)
            size = rng.uniform(.019, .057)
            mat, tone = self.ash, rng.uniform(.099, .412)
            if rng.random() < .731 - .353 * d:
                mat, tone = self.embers, (rng.uniform(.004, .053), rng.uniform(.0005, .006), .00023)
            b.ball((x, y, z), (size, size * .729, size * .57), mat,
                   n=6, rings=4, tint=tone, rot=(.211, rng.random(), a))
        self.charred_billet((-.428,-.653,.212), (.426,-.607,.209), .046)
        self.charred_billet((-.446,-.497,.217), (.409,-.482,.211), .053)
        self.charred_billet((-.415,-.357,.211), (.434,-.381,.213), .044)
        self.charred_billet((-.226,-.659,.286), (.321,-.327,.282), .034)
        for j in range(29):
            a, d = j * 2.39996, sqrt(j / 29)
            x, y = .397 * cos(a) * d, -.488 + .153 * sin(a) * d
            length = rng.uniform(.076, .306)
            if abs(x + .073) < .176:
                length = min(length, .175)
            flare = rng.uniform(.43, 1.217)
            if not SURFACE_FLAMES:
                continue
            rows = []
            for t, r in ((0, .022), (.143, .041), (.31, .029), (.457, .03), (.679, .017),
                         (.832, .012), (.917, .009), (1, .0006)):
                dx = .053 * t * sin(7.63 * t + a) + .048 * t
                dy = .039 * t * cos(11.1 * t - a)
                rows.append([(x + u + dx, y + v + dy, .209 + t * length)
                             for u, v, _ in _circle(r * flare, 0, n=7)])
            _sheet(b, rows, 'flame')
            colors = [(k * flare, g * flare, c * flare) for k, g, c in
                      ((.276, .045, .008), (.735, .381, .089), (.866, .571, .19),
                       (.677, .298, .046), (.491, .129, .021), (.269, .064, .007),
                       (.115, .008, .001)) for _ in range(7)]
            b.tints[-len(colors):] = colors
        for i in range(19):
            x, y, z = rng.uniform(-.4, .39), rng.uniform(-.67, -.401), rng.uniform(.28, .716)
            rng.uniform(.003,.011)  # timed firebrands are emitted outside the static kitchen
        self.light('Kitchen fire', (.197, -.609, .429), 17.63, .143, (1., .258, .043))
        self.light('Birch coals', (-.329, -.603, .346), 6.65, .113, (1., .119, .023))

    def bottle(self, loc, h=.292, radius=.048, sealed=True, label=False):
        b, rng = self.b, self.r
        tint = rng.choice(((.219, .711, .238), (.301, .469, .391), (.712, .362, .165),
                           (.283, .766, .385), (.228, .313, .154)))
        with b.transform(loc, rng.uniform(-.42, .42)):
            shoulder = rng.uniform(.557, .661)
            profile = [(.813, 0), (.943, .012), (.997, .039), (1, shoulder - .065),
                       (.963, shoulder), (.846, shoulder + .047), (.528, shoulder + .117),
                       (.357, shoulder + .156), (.311, .907), (.388, .928), (.377, .951),
                       (.332, .952), (.332, .975), (.393, .977), (.391, .999),
                       (.279, 1), (.243, .978), (.252, .924)]
            _turn(b, [(r * radius, z * h) for r, z in profile],
                  'lacquer', tint, n=16, caps=True)
            if sealed:
                _spindle(b, (0, 0, .953 * h), (0, 0, h + .003), radius * .272, 'oak', tint=.713)
                if rng.random() < .515:
                    _turn(b, [(radius * .341, .896 * h), (radius * .409, .921 * h),
                              (radius * .391, 1.01 * h), (radius * .309, h + .007)],
                          'russet', rng.uniform(.622, 1.172), n=14, caps=True)
            if label:
                rows = [_circle(radius + .0007, h * z, 8, -2.49, 1.799) for z in (.199, .462)]
                _sheet(b, rows, 'canvas', (.796, .788, .636))
                for z in (.216, .239, .393, .432):
                    b.rope(_circle(radius + .0017, h * z, 8, -2.383, 1.583),
                           .00093, 'russet', n=4, tint=.716)
                with b.transform((0, -radius - .003, h * .322), (pi / 2, 0, 0)):
                    b.cyl((0, 0, 0), (0, 0, .003), .017, 'russet', n=14, tint=.668)
                    _loop(b, (0, 0, .003), .013, .013, .0016, 'gold', n=11, sides=4)

    def tap(self, loc):
        b = self.b
        with b.transform(loc):
            with b.transform(rot=(pi / 2, 0, 0)):
                _turn(b, [(.042, -.008), (.046, .006), (.042, .016), (.029, .018),
                          (.029, .031), (.019, .033), (.016, .082), (.024, .087),
                          (.022, .121), (.015, .128)], 'brass', .814, n=14, caps=True)
            b.rope(_rounded([(0, -.119, 0), (0, -.172, 0), (0, -.187, -.026),
                             (0, -.187, -.052)]), .012, 'brass', n=8)
            _spindle(b, (0, -.187, -.057), (0, -.187, -.042), .014, 'brass')
            _spindle(b, (0, -.187, -.0575), (0, -.187, -.056), .009, 'black')
            with b.transform((0, -.102, 0)):
                _turn(b, [(.022, -.029), (.026, -.019), (.026, .033), (.019, .044),
                          (.013, .049), (.009, .077), (.013, .083)], 'brass', n=12, caps=True)
                with b.transform((0, 0, .087), self.r.uniform(-1.386, 1.432)):
                    _spindle(b, (-.052, 0, 0), (.052, 0, 0), .011, 'wood')
                    for s in (-1, 1):
                        b.ball((s * .052, 0, 0), .014, 'brass', n=8, rings=5)

    def paneling(self, length, height, count, finish='shutter'):
        b, rng = self.b, self.r
        # Inset timber panels in a frame of mortised stiles and shaped rails.
        bay = (length - .103) / count
        for j in range(count + 1):
            x = (j - .5 * count) * bay
            b.box((x, -.012, height / 2), (.103, .094, height),
                  'timber', bevel=.008, tint=.997)
            for z in (.063, height - .057):
                _spindle(b, (x, -.051, z), (x, -.063, z), .009, 'oak', tint=.817)
            if j == count:
                break
            with b.transform((x + bay / 2, 0, 0)):
                for k in range(3):
                    gap = (bay - .082) / 3
                    b.box(((k - 1) * gap, -.003, height / 2), (gap - .002, .041, height - .191),
                          finish, bevel=.004, tint=rng.uniform(.663, 1.024))
                for s in (-1, 1):
                    b.box((s * (bay / 2 - .066), -.035, height / 2),
                          (.037, .039, height - .177), 'wood', bevel=.005, tint=.733)
                    b.box((0, -.035, height / 2 + s * (height / 2 - .108)),
                          (bay - .137, .039, .035), 'wood', bevel=.005, tint=.733)
                for z in (.052, height - .052):
                    b.box((0, -.017, z), (bay - .099, .074, .103), 'timber',
                          bevel=.009, tint=1.107)
                if finish == 'shutter':
                    for s in (-1, 1):
                        for direction in (-1, 1):
                            b.beam((0, -.032, height / 2 + s * .213),
                                   (direction * (bay / 2 - .123), -.032, height / 2),
                                   .018, .028, 'wood', bevel=.004, tint=.849)
                    _spindle(b, (0, -.025, height / 2), (0, -.04, height / 2), .054, 'timber', n=12)
                    _spindle(b, (0, -.04, height / 2), (0, -.051, height / 2), .041, 'brass', n=12)
                    b.ball((0, -.053, height / 2), (.025, .011, .025),
                           'brass', n=8, rings=5, tint=1.327)
                else:
                    _spindle(b, (bay * .276, -.056, height * .733),
                             (bay * .276, -.011, height * .733), .015, 'brass')
                    _loop(b, (bay * .276, -.056, height * .733 - .021), .021, .031, .0042,
                          'iron', (pi / 2, 0, 0), n=11, sides=5)
        for z, h, d in ((.046, .091, .166), (.104, .034, .135),
                        (height - .111, .031, .138), (height - .043, .084, .171)):
            b.box((0, -.003, z), (length + .056, d, h), 'wood', bevel=.008, tint=.742)

    def dresser(self):
        b, rng = self.b, self.r
        with b.transform((-.898, 8.091, 0)):
            b.box((0, -.267, .386), (4.084, .534, .772), 'timber', bevel=.007, tint=.767)
            with b.transform((0, -.541, .018)):
                self.paneling(4.076, .752, 7, 'wood')
            b.box((0, -.354, .817), (4.216, .797, .094), 'wood', bevel=.012, tint=.857)
            for x in (-1.996, -.463, 2.017):
                b.box((x, -.24, 1.639), (.096, .501, 1.559), 'wood',
                      bevel=.009, tint=.87)
                b.box((x, -.482, 1.648), (.116, .087, 1.576), 'timber', bevel=.008)
                for z in (.913, 2.316):
                    b.box((x, -.481, z), (.148, .136, .11), 'wood', bevel=.007, tint=.938)
            b.box((0, -.237, 2.431), (4.191, .616, .097), 'wood', bevel=.011, tint=.759)
            b.box((0, -.244, 2.498), (4.274, .672, .044), 'timber', bevel=.006)
            for z in (1.328, 1.789):
                b.box((-1.226, -.241, z - .029), (1.469, .519, .058),
                      'wood', bevel=.007, tint=.881)
                _spindle(b, (-1.921, -.509, z + .058), (-.504, -.509, z + .058),
                         .009, 'brass')
                for x in (-1.779, -1.228, -.733):
                    _spindle(b, (x, -.495, z), (x, -.511, z + .079), .008, 'brass')
            for z, number in ((.864, 7), (1.328, 8), (1.789, 6)):
                x = -1.832
                for j in range(number):
                    rad = rng.uniform(.042, .061)
                    self.bottle((x, rng.uniform(-.401, -.237), z), rng.uniform(.221, .341),
                                rad, label=rng.random() < .347)
                    x += .147 + (.099 if j == 3 else rng.uniform(-.004, .035))
                if x < -.719:
                    self.pottery((-.676, -.336, z), .244, .091, -.773,
                                 'jug', 'ceramic', rng.uniform(.615, 1.01), 'clay')
            b.box((.768, -.308, 1.679), (2.392, .645, .071), 'wood', bevel=.007)
            for x in (-.044, .764, 1.571):
                with b.transform((x, -.04, 1.287)):
                    self.cask((0, 0, 0), .645, .339, (pi / 2, 0, 0),
                              wood=rng.choice(('wood', 'oak')))
                    self.tap((0, -.607, -.129))
                    for s in (-1, 1):
                        b.beam((s * .107, -.111, -.351), (s * .107, -.569, -.351),
                               .121, .142, 'wood', bevel=.008, tint=.775)
                        for y in (-.172, -.519):
                            b.box((s * .228, y, -.295), (.142, .089, .135), 'wood',
                                  rot=(0, s * .557, 0), bevel=.006, tint=.694)
                b.box((x, -.711, .874), (.4, .168, .018), 'iron', bevel=.005)
                for j in range(9):
                    b.box((x + (j - 4) * .041, -.727, .886), (.012, .137, .01),
                          'steel', bevel=.002, tint=.573)
            self.tankard((.779, -.741, .892), -.429)
            for j in range(3):
                x = -.189 + .357 * j
                self.pottery((x, -.424, 1.715), .309 + .084 * sin(j * 2.43), .122,
                             rng.uniform(-.669, .531), 'jug' if j != 1 else 'jar',
                             'ceramic' if j < 2 else 'pottery', rng.uniform(.702, .943), 'copper')
            for k in range(2):
                x = .944 + k * .361
                for j in range(4 - k):
                    self.pottery((x, -.425, 1.715 + .045 * j), .091, .142, kind='bowl',
                                 mat='ceramic', tint=.854, stripe='clay' if j % 2 else 'copper')
            for j in range(3):
                self.bottle((1.542 + j * .138, -.442, 1.715), .316 - .038 * j, .055, label=j == 0)
            # A bank of upright plates rests against the rear of the rack.
            for j in range(7):
                x = -.218 + .322 * j
                self.pottery((x, -.11, 1.936), .047, .158, (pi / 2 - .193, 0, 0),
                             'plate', 'ceramic', .881, 'copper')
                for s in (-1, 1):
                    b.box((x + s * .063, -.167, 1.762), (.016, .145, .094),
                          'wood', bevel=.003)
            self.candle((-.462, -.648, .864), .179, .228, power=2.679)
            self.candle((1.912, -.626, .864), .126, .197, power=1.923)
            for i in range(5):
                x = -1.782 + .275 * i
                _spindle(b, (x, -.508, 2.393), (x, -.616, 2.358), .008, 'iron')
                self.bunch((x, -.613, 2.356), rng.uniform(.218, .357), .076,
                           rot=rng.uniform(0, tau), garlic=i in (0, 3))
            for x, h, r in ((-1.331, .39, .176), (-.843, .281, .116), (1.447, .446, .157)):
                self.pottery((x, -.271, 2.521), h, r, .113, 'jar', 'pottery', .694, 'clay')
            with b.transform((.329, -.092, 2.805)):
                _spindle(b, (0, -.047, 0), (0, .016, 0), .321, 'wood', n=24)
                _spindle(b, (0, -.056, 0), (0, -.046, 0), .293, 'shutter', n=24, tint=.633)
                _loop(b, (0, -.059, 0), .271, .271, .008, 'brass', (pi / 2, 0, 0), n=28)
                for i in range(16):
                    a = i * tau / 16
                    b.ball((.241 * cos(a), -.064, .241 * sin(a)), .011, 'brass', n=6, rings=4)
                with b.transform((-.031, -.068, -.151), scale=1.721):
                    self.tankard((0, 0, 0))

    def ledger(self, loc, rot):
        b, rng = self.b, self.r
        with b.transform(loc, rot):
            b.box((0, 0, .008), (.427, .307, .016), 'leather', bevel=.007, tint=.729)
            _spindle(b, (0, -.155, .011), (0, .155, .011), .012, 'leather')

            def paper(u, v, sign, offset=0):
                x = sign * (.004 + u * .198)
                y = v * .287
                z = .032 + .022 * sin(2.811 * u + .216) + .003 * sin(3.718 * v + sign)
                z += .0037 * (2 * v) ** 4 * u + .0027 * (1 - u)
                return x, y, z + offset

            sales = (
                ((2,'Bett',6),(1,'Milch',1),(3,'Bier',2),(2,'Suppe',3),(1,'Brot',1),
                 (2,'Braten',5),(1,'Wein',4),(3,'Brot u Bier',3),(1,'Stube',12),
                 (4,'Bier',2),(2,'Brot',1),(1,'Kost',5),(2,'Wein',4),(1,'Bett',6)),
                ((1,'Stube',12),(2,'Kaffee',2),(3,'Brot',1),(1,'Suppe',3),
                 (2,'Bier',2),(1,'Braten',5),(2,'Wein',4),(1,'Brot u Bier',3)))
            for page, sign in enumerate((-1, 1)):
                rows = [[paper(i/18, j/7-.5, sign) for i in range(19)] for j in range(8)]
                _sheet(b, rows, 'white', (.919,.848,.702), (.198,.287), flip=sign<0)
                # Stacked gatherings, closed down to the leather boards on all four edges.
                rim = rows[0] + [row[-1] for row in rows[1:]] + rows[-1][-2::-1]
                rim += [row[0] for row in rows[-2::-1]]
                lower = rim
                for k in range(25):
                    edge = [(x*(1+.002*sin(4.6*k)), y*(1+.0023*cos(2.3*k)),
                             .016+(z-.016)*(1-((k+1)/25)**1.21)) for x,y,z in rim]
                    tone = .754+.057*cos(1.28*k)
                    _sheet(b, [edge,lower], 'white', (tone,tone*.889,tone*.676),
                           smooth=False, flip=sign<0)
                    lower = edge

                def surface(x, y):
                    # Use the same facets as the leaf, reading left-to-right on both sides.
                    u, v = (x/198 if sign>0 else 1-x/198), y/287+.5
                    i, j = int(18*u), int(7*v)
                    f, g = 18*u-i, 7*v-j
                    z0 = rows[j][i][2]*(1-f)+rows[j][i+1][2]*f
                    z1 = rows[j+1][i][2]*(1-f)+rows[j+1][i+1][2]*f
                    return sign*(.004+u*.198), .001*y, z0*(1-g)+z1*g+.000112

                pen = AccountPen(b,surface)
                pen.write('Kasse', 17, 111, 14, 1.05, page)
                pen.write(str(7+page)+' Mai', 135, 114, 10, .91, page+4)
                for x in (35, 142, 146, 173):
                    pen.stroke([(x,j/7*287-143.5) for j in range(1,7)],.48,1.12,'russet')
                for j in range(17):
                    y = 101-14*j
                    pen.stroke([(11*i,y) for i in range(1,18)],.41,1.61,'russet')
                # Keep the random stream for the feather and the rest of the room stable.
                variation = [[rng.random() for _ in range(39)] for _ in range(19 if not page else 10)]
                for j,(count,item,price) in enumerate(sales[page]):
                    jitter = variation[j]
                    seed = 19*page+j
                    y = 90.3-14*j + 1.26*(jitter[0]-.5)
                    pen.write(str(count), 19+jitter[1],y,7.5,.844,seed)
                    pen.write(item, 40+4*jitter[2],y,9.51+jitter[3],.884,seed)
                    amount = str(count*price)
                    pen.write(amount,164-6*len(amount),y,8.1,.83,seed+2)
                    if j+1<len(sales[page]) and jitter[4]>.26:
                        pen.stroke([(176,y+3),(178,y+1),(183+jitter[5],y+9)],.89,1.23,'russet')
                if not page:
                    total = str(sum(q*price for q,item,price in sales[page]))
                    pen.write('Summa',91,-107,10.22,.991,32)
                    pen.write(total,164-6*len(total),-107,8.6,.925,33)
                    pen.stroke([(147,-112),(157,-111),(168,-112)],.66)
            b.rope([(0, .139, .043), (.003, -.031, .044), (.011, -.141, .041),
                    (.008, -.168, .017), (.043, -.227, .002)], .0037, 'red', n=5)
            with b.transform((.296, .041, 0)):
                _turn(b, [(.041, 0), (.044, .005), (.047, .049), (.031, .062),
                          (.022, .064), (.023, .078), (.017, .08), (.013, .071)],
                      'lacquer', .281, n=14, caps=True)
                _strap(b, .025, .076, .006, 'brass', n=16)
                with b.transform((0, 0, .071), (.139, -.431, .414)):
                    b.cyl((0, 0, -.024), (0, 0, .263), .0037, 'tallow', n=7, r2=.0008)
                    for s in (-1, 1):
                        for j in range(25):
                            t = (j + .37) / 25
                            reach = .029 * sin(t * pi) ** .64 * rng.uniform(.783, 1.076)
                            z = .069 + .186 * t
                            points = [(0, 0, z), (.51 * s * reach, -.006 * t, z + .021),
                                      (s * reach, .002, z + .037)]
                            b.rope(points, .004, 'white', n=4, tint=rng.uniform(.581, .882))

    def serving_bar(self):
        b, rng = self.b, self.r
        self.dresser()
        with b.transform((-.967, 6.361, 0)):
            length = 4.072
            b.box((0, 0, .481), (length - .07, .559, .962), 'timber', tint=.581)
            with b.transform((0, -.283, .006)):
                self.paneling(length, .952, 6)
            for s in (-1, 1):
                with b.transform((s * 2.005, 0, .006), s * pi / 2):
                    self.paneling(.579, .952, 1)
            for j in range(4):
                b.box((0, -.297 + j * .198, 1.003), (4.249, .198, .084),
                      'wood', bevel=.007, tint=.93 + rng.uniform(-.068, .12))
            b.box((0, -.394, .983), (4.233, .041, .059), 'timber', bevel=.008)
            _spindle(b, (-1.962, -.531, .22), (1.962, -.531, .22), .023, 'brass', n=16)
            for x in (-1.936, -.634, .649, 1.937):
                _spindle(b, (x, -.326, .183), (x, -.532, .218), .019, 'brass')
                _spindle(b, (x, -.336, .183), (x, -.354, .183), .052, 'brass', n=12)
                _spindle(b, (x - .021, -.531, .22), (x + .021, -.531, .22), .031, 'brass')
            self.chair((-1.62, -.841, 0), .694, rot=.479)
            self.chair((-.632, -.861, 0), .692, rot=.186)
            self.chair((.808, -.873, 0), .694, rot=.816)
            with b.transform((0, 0, 1.045)):
                self.candle((-1.821, .132, 0), .201, .193, fine=True, power=2.416)
                self.pottery((-1.473, .164, 0), .257, .111, -.669, 'jug', 'ceramic',
                             .783, 'copper', fine=True)
                self.tankard((-1.338, -.176, 0), -.417, .373, fine=True)
                self.wet_ring((-1.167, -.243, .0001))
                self.bottle((-.964, .207, 0), .316, .061, label=True)
                self.bottle((-.817, .156, 0), .277, .053, sealed=False)
                self.pottery((-.632, .096, 0), .134, .063, -.641, 'cup', 'pottery', .77, 'ceramic')
                self.ledger((.222, .013, 0), 3.079)
                self.tankard((.828, -.113, 0), -.182, .926, fine=True)
                self.wet_ring((.718, -.234, .0003))
                for i in range(9):
                    x, y = .562 + (.067 * cos(i) if i > 2 else 0), -.147 + (.048 * sin(i) if i > 2 else 0)
                    z = .0027 * i if i < 3 else 0
                    _spindle(b, (x, y, z), (x, y, z + .0027), .016, 'brass', n=14,
                             tint=rng.uniform(.436, 1.07))
                    _loop(b, (x, y, z + .0028), .012, .012, .0009, 'gold', n=12, sides=4, tint=.694)
                with b.transform((1.564, 0, 0)):
                    self.table_linen((0, 0, 0), .647, .796, .419, stripe='red')
                    self.pottery((0, -.061, .006), .066, .186, kind='bowl',
                                 mat='ceramic', stripe='copper', fine=True)
                    for x, y, z, angle in ((-.083, -.079, .046, -.57),
                                            (.088, -.041, .046, .63), (.003, -.091, .084, 1.983)):
                        self.pretzel((x, y, z), .973, angle)
                    self.candle((.144, .222, .006), .14, .238, fine=True, power=2.691)
            # Suspended service rail and the collection of dry mugs.
            for x in (-1.713, 1.693):
                _link_line(b, (x, .32, 2.354), (x, .32, self.ceiling - .081),
                           sag=0, wire=.0059)
                b.box((x, .32, self.ceiling - .058), (.14, .124, .126), 'wood', bevel=.005)
            _spindle(b, (-1.837, .32, 2.36), (1.843, .32, 2.36), .034, 'wood', n=14)
            for i in range(10):
                if i in (3, 8):
                    continue
                x = -1.542 + .342 * i
                b.rope(_rounded([(x, .318, 2.36), (x, .32, 2.22),
                                 (x, .283, 2.201), (x, .258, 2.229)]),
                       .006, 'iron', n=5)
                with b.transform((x, .292, 2.212), rng.uniform(-.427, .414)):
                    with b.transform(rot=(0, -1.82, 0)):
                        self.tankard((-.102, 0, -.091))

    def store(self):
        b = self.b
        self.cask((-2.595, 9.521, 0), 1.031, .387, .232)
        self.cask((-1.741, 9.433, 0), .983, .372, -.217, wood='oak')
        self.cask((-2.178, 8.839, 0), .839, .313, -.721)
        self.box_crate((-.967, 9.547, 0), .604, .583, .397, .094, sealed=True)
        self.box_crate((-.979, 9.505, .416), .487, .372, .341, -.126)
        self.sack((-.767, 8.917, 0), .694, .263, .774, opened=True)
        self.sack((-.267, 9.212, 0), .612, .229, 2.618, stripe='red')
        self.trestle((1.678, 9.547, 0), 2.294, .712, .821)
        self.willow((1.139, 9.591, .821), .257, .183, .462, compact=True)
        for x in (1.744, 2.157, 2.553):
            self.pottery((x, 9.571, .821), self.r.uniform(.28, .424), .148, .423,
                         'jar', 'pottery', self.r.uniform(.541, .873), 'ceramic')
        for j in range(3):
            self.box_crate((.978 + .676 * j, 9.513, 0), .623, .432, .427, .032, 'wood')
        with b.transform((1.342, 8.145, 1.884)):
            self.sconce()

    def footfall(self):
        b, rng = self.b, self.r
        # Grit and chaff brought across the threshold thin out toward the bar.
        for x0, y0, count in ((1.913, 1.624, 39), (1.218, 2.221, 21), (.557, 3.662, 14),
                              (.611, 5.349, 12), (-.788, 5.741, 6), (1.959, 3.427, 26)):
            with b.transform((x0, y0, 0)):
                for i in range(count):
                    x, y = rng.gauss(0, .244), rng.gauss(0, .173)
                    if i % 4:
                        r = rng.uniform(.0017, .009)
                        b.ball((x, y, .001), (r, r * .572, r * .412), 'gravel',
                               n=5, rings=3, rot=i * 1.951, tint=rng.uniform(.133, .581))
                    else:
                        length = rng.uniform(.024, .096)
                        b.box((x, y, .0017), (length, .003, .0022),
                              'straw', rot=i * 2.312, tint=rng.uniform(.273, .691))
