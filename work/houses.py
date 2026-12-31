"""Street and waterside buildings. Local +Y runs into each lot from its shopfront."""

from dataclasses import dataclass
from math import ceil, cos, hypot, pi, sin
from random import Random
from mathutils import Matrix, Vector

from kit import Batch


smoke_points = {}


@dataclass(frozen=True)
class Opening:
    use: str
    x: float
    w: float
    sill: float
    h: float
    spacing: float


def house(seed, width, depth, floors, kind="house", lod=1):
    return House(seed, width, depth, floors, kind, lod).build()


class House:
    def __init__(self, seed, width, depth, floors, kind, lod):
        self.b = Batch()
        self.seed = seed
        self.tavern = (seed == 828358 and kind == "inn" and lod == 2)
        self.quay_shop = seed == 204632 and kind == "shop" and lod > 0
        self.w = width
        self.d = depth
        self.floors = floors
        self.kind = kind
        self.lod = lod
        self.plumes = []
        self.flower_budget = 3 if lod == 2 else 0
        r = self.rng("facade")
        ground = r.uniform(3.38, 3.76) if kind != "house" else r.uniform(3.02, 3.59)
        self.level = [0.0, ground]
        for i in range(1, floors):
            self.level.append(self.level[-1] + r.uniform(2.69, 3.08))
        self.top = self.level[-1]
        self.style = r.choices(("plain", "frame", "band", "rough"),
                               (4, 9, 2, 1))[0]
        if kind == "dryloft":
            self.style = "frame"
        self.wall = r.choices(("plaster", "lime", "ochre", "rose", "sage", "flaking"),
                              (8, 5, 4, 2, 2, 2))[0]
        self.tint = (r.uniform(.83, 1.09), r.uniform(.83, 1.01), r.uniform(.78, 1.01))
        base = ("rubble", "ashlar", "flaking", "brick", self.wall, self.wall)
        self.base = r.choice(base) if floors > 1 and r.random() < .59 else self.wall
        self.foot = r.choice(("rubble", "ashlar", "stone"))
        self.trim = r.choice(("sandstone", "stone", "paint"))
        self.wood = r.choice(("wood", "timber", "timber"))
        self.wood_tint = r.uniform(.69, 1.23)
        self.frame = r.choice(("paint", "oak", "wood", "timber", "shutter"))
        self.shutter = r.choice(("russet", "shutter", "shutter", "oak", "wood", "paint"))
        self.shade = r.choice(("russet", "wood", "oak", "shutter"))
        self.ajar = r.random()
        self.shutters = r.uniform(.25, .96)
        self.jut = r.uniform(.14, .26) if self.style == "frame" else r.uniform(.0, .065)
        self.gable_front = r.random() < (.78 if width < depth * .91 else .21)
        self.roof_mat = "slate" if r.random() < .067 and kind != "dryloft" else "tile"
        self.cap = "clay" if self.roof_mat == "tile" else "soot"
        value = r.uniform(.683,1.084)
        hue,smoke = r.uniform(.859,1.129),r.uniform(.84,1.173)
        weather = self.rng("kiln").choices(
            ((.961,.967,.933),(.751,.899,1.001),(.573,.693,.867),
             (.438,.591,.763),(.317,.467,.619),(.658,.945,1.216)),
            (13,25,26,16,9,11))[0] if self.roof_mat=="tile" else (.657,.71,.741)
        self.roof_tint = (value*weather[0],value*hue*weather[1],value*smoke*weather[2])
        self.brace = r.choice(("single", "knees", "cross"))
        self.quoin = self.style == "band" or (r.random() < .21 and self.style != "frame")
        self.drain = r.random() < .5
        self.shop_type = r.choice(("bread", "pots", "cloth"))

    def rng(self, part):
        return Random(f"{self.seed}/{part}")

    def front(self, storey):
        return -self.jut * min(storey, 1)

    def build(self):
        # Settlement is coherent across each frame, including its window
        # reveals and all connected rainwater fittings.
        r = self.rng("settlement")
        shape = Matrix((
            (1, r.uniform(-.004,.004), r.uniform(-.088,.088)/(self.top+3.3)),
            (r.uniform(-.006,.006), 1, r.uniform(-.139,.112)/(self.top+2.8)),
            (r.uniform(-.005,.005), r.uniform(-.001,.004), 1)))
        if self.tavern:
            shape=Matrix.Identity(3)
        with self.b.transform(rot=shape):
            for i in range(self.floors):
                self.storey(i)
            self.roof()
        data = self.b.data(f"BURGH · {self.kind} · {self.seed} · {self.lod}")
        smoke_points[data.name] = [tuple(shape @ Vector(p)) for p in self.plumes]
        return data

    def storey(self, i):
        f = self.front(i)
        d = self.d - f
        z, top = self.level[i:i+2]
        wall = self.wall if i else self.base
        b = self.b
        if not self.lod:
            low = z if i else -.55
            b.box((0, f+d/2, (low+top)/2), (self.w, d, top-low), wall, tint=self.tint)
        else:
            # Continuous floors and ceilings are visible through the open bays.
            b.box((0, f+d/2, top-.1), (self.w-.09, d-.09, .18), "plank", tint=.67)
            if not i:
                b.box((0, f+d/2, .042), (self.w-.04, d-.04, .16), "plank", tint=.83)
        if not i:
            b.box((0, f+d/2, -.23), (self.w+.045, d+.045, .69), self.foot, tint=.81)
        if i or self.lod:
            frame = self.style in ("frame", "rough")
            mat = self.wood if frame else self.trim
            b.box((0, f+d/2, top-.097), (self.w+.143, d+.163, .206), mat,
                  bevel=.016 if self.lod==2 else 0,tint=.82)
            if i == 0 and self.style == "frame" and self.floors > 1:
                b.box((0, f+d/2-self.jut/2, top-.08),
                      (self.w+.07, d+self.jut+.07, .19), self.wood, tint=.68)
            if self.lod and self.style == "band":
                b.box((0, f+d/2, top-.18), (self.w+.21, d+.18, .058), mat, tint=.73)
        sides = ((0, f, self.w), (self.w/2, f+d/2, d),
                 (0, self.d, self.w), (-self.w/2, f+d/2, d))
        for side, (x, y, length) in enumerate(sides):
            with b.transform(loc=(x, y, 0), rot=side*pi/2):
                self.elevation(side, i, length, z, top, wall)

    def apertures(self, side, i, length, z, top):
        r = self.rng(f"bays/{side}")
        n = max(2, round((length - .32) / r.uniform(2.38, 3.03)))
        bay = (length - .42) / n
        xs = [(j-(n-1)/2) * bay + r.uniform(-.085, .085) for j in range(n)]
        shift = self.rng(f"renewal/{side}/{i}")
        sill = z + r.uniform(.83, 1.01) + shift.uniform(-.068,.059)
        head = min(top-.42, sill+r.uniform(1.35, 1.65))
        w = min(bay*.438, r.uniform(.95, 1.29))
        if i == 0 and side == 0 and self.kind == "shop":
            # Keep the customer entrance at the left of the sales hatch.
            door_w = min(1.45, .252*length)
            return [Opening("door", -.303*length, door_w, .16, 2.32, .34*length),
                    Opening("stall", .152*length, .564*length, .87, 1.63, .60*length)]
        if i == 0 and side == 0 and self.kind in ("workshop", "dryloft"):
            x = -length/2 + 1.94
            openings = [Opening("cart", x, 2.81, .126, 2.66, 3.48)]
            m = max(1, round((length-3.78)/2.56))
            step = (length-3.72)/m
            for j in range(m):
                cx = -length/2 + 3.72 + step*(j+.5)
                openings.append(Opening("window", cx, min(step*.55, 1.46), .95, 1.52, step))
            return openings
        if i == self.floors-1 and i > 0 and self.kind == "dryloft" and side in (0, 2):
            return [Opening("gallery", 0, length-.75, z+.06, top-z-.43, length)]
        door = None
        if i == 0 and side in (0, 2):
            door = r.randrange(n)
            if self.kind == "inn" and side == 0:
                door = n//2
            if side == 2 and r.random() < .45:
                door = None
        openings = []
        for j, x in enumerate(xs):
            if j == door:
                dw = min(bay*.68, 1.68 if self.kind == "inn" else r.uniform(1.09, 1.36))
                openings.append(Opening("door", x, dw, .18, r.uniform(2.12, 2.37), bay))
            elif side in (1, 3) and self.rng(f"blank/{side}/{i}/{j}").random() < .22:
                # A pair of smaller casements over the south quay storeroom.
                if self.quay_shop and side==1 and i==2 and j<2:
                    openings.append(Opening("window",x,w*.866,sill,head-sill-.098,bay))
                continue
            else:
                xpos = x+shift.uniform(-.071,.071)
                width = w*shift.uniform(.946,1.036)
                if self.tavern and not i and side==0: width=1.93
                openings.append(Opening("window", xpos, width, sill, head-sill, bay))
        return openings

    def elevation(self, side, i, length, z, top, wall):
        openings = self.apertures(side, i, length, z, top)
        b = self.b
        fine = self.lod == 2
        if self.lod:
            # An outward plane with actual openings and deep jambs. Wall UVs use
            # elevation coordinates, preserving the coursing beside each reveal.
            def patch(x0, x1, z0, z1):
                if x1-x0 < .001 or z1-z0 < .001:
                    return
                b.face([(x0,0,z0), (x1,0,z0), (x1,0,z1), (x0,0,z1)], wall, tint=self.tint,
                       uv=[(x0,z0), (x1,z0), (x1,z1), (x0,z1)])
                if fine or i == 0:
                    start,end = max(x0,-length/2+.276),min(x1,length/2-.276)
                    if end>start+.001:
                        b.face([(start,.284,z1),(end,.284,z1),(end,.284,z0),(start,.284,z0)],
                               "flaking",tint=.69)

            low = z if i else -.53
            prev = -length/2
            for op in openings:
                l, h = op.x-op.w/2, op.x+op.w/2
                s, t = op.sill, op.sill+op.h
                patch(prev, l, low, top)
                patch(l, h, low, s)
                patch(l, h, t, top)
                depth = .29
                b.face([(l,0,s), (l,depth,s), (l,depth,t), (l,0,t)], wall, tint=.69)
                b.face([(h,0,t), (h,depth,t), (h,depth,s), (h,0,s)], wall, tint=.68)
                b.face([(l,0,s), (h,0,s), (h,depth,s), (l,depth,s)], self.trim, tint=.73)
                b.face([(l,depth,t), (h,depth,t), (h,0,t), (l,0,t)], self.wood, tint=.62)
                prev = h
            patch(prev, length/2, low, top)
        if self.lod and not i:
            prev = -length/2
            for op in openings + [Opening("end", length/2, 0, 0, 0, 0)]:
                if op.sill > .45:
                    continue
                end = op.x - op.w/2
                if end-prev > .025:
                    b.box(((prev+end)/2, -.023, .202), (end-prev,.074,.39), self.foot, tint=.82)
                    if fine:
                        b.box(((prev+end)/2, -.04, .404), (end-prev,.098,.054), "stone", tint=.79)
                prev = op.x + op.w/2
        if self.style == "frame" and i:
            self.timbering(length, z, top, openings)
        elif self.quoin:
            self.cornerstones(length, z, top, side, i)
        if i == 0 and side == 0 and self.jut > .1 and self.floors > 1 and self.lod:
            n = int(length/.69)
            for j in range(n):
                x = (j-(n-1)/2) * (length-.31)/n
                b.box((x,-.13,top-.234), (.169,.424,.198), self.wood,
                      bevel=.013 if fine else 0,tint=.72)
                if fine:
                    b.beam((x,.01,top-.55), (x,-.267,top-.22), .136,.141,self.wood,
                           bevel=.011,tint=.87)
                    self.peg(x,-.344,top-.234)
        for j, op in enumerate(openings):
            rng = self.rng(f"detail/{side}/{i}/{j}")
            with b.transform(loc=(op.x, 0, op.sill)):
                if op.use == "window":
                    self.window(op, side, i, rng)
                elif op.use == "stall":
                    self.stall(op, rng)
                elif op.use == "gallery":
                    self.gallery(op, rng, side)
                else:
                    self.door(op, side, rng)
        if self.lod and side == 0 and i == 0:
            if self.kind in ("shop", "inn", "workshop"):
                self.sign(-length/2+.34, top-.28)
            if fine and self.kind != "shop":
                self.foundation_detail(length, openings)
            if fine and self.kind not in ("dryloft","inn") and self.rng("ivy").random()<.53:
                self.ivy(length,openings)
        if not i and wall=="brick" and openings and (
                fine and side in (1,3) or self.quay_shop and side==1):
            self.sidewall(length,top,openings)

    def sidewall(self,length,top,openings):
        b = self.b
        b.box((0,-.061,top-.328),(length+.084,.202,.129),"timber",bevel=.012,tint=.77)
        for k in (-1,1):
            x = k*(length/2-.219)
            b.box((x,-.018,top*.499),(.188,.19,top-.296),"timber",bevel=.013,tint=.83)
            b.beam((x,-.018,top-1.061),(x-k*.661,-.018,top-.369),
                   .147,.157,"timber",bevel=.012,tint=.87)
        self.foundation_detail(length,openings)
        if self.kind!="inn" and self.rng("garden").random()<.78:
            self.ivy(length,openings)
        for op in openings[::3]:
            shelf = op.sill-.312
            for k in (-1,1):
                x = op.x+k*op.w*.356
                b.beam((x,-.031,shelf-.261),(x,-.246,shelf-.054),.025,.029,"iron")
                b.box((x,-.147,shelf-.046),(.035,.264,.032),"iron")
            b.box((op.x,-.174,shelf),(op.w+.167,.228,.081),"oak",bevel=.012,tint=.739)
            r = self.rng(f"jar/{op.x}")
            for j in range(3):
                x = op.x + op.w*(j-1)*.284
                self.jug(x,-.172,shelf+.041,r.uniform(.124,.239),r.choice(("pottery","ceramic","clay")))

    def peg(self,x,y,z):
        self.b.cyl((x,y+.014,z),(x,y-.006,z),.018,"char",n=6,tint=1.3)

    def cornerstones(self, length, z, top, side, i):
        b = self.b
        r = self.rng(f"stone/{side}/{i}")
        n = max(1, round((top-z)/.33)) if self.lod else 1
        dh = (top-z)/n
        for j in range(n):
            for k in (-1,1):
                w = .23 if (j+side)%2 else .39
                x = k*(length/2 - w/2)
                b.box((x, -.017, z+(j+.5)*dh), (w,.083,dh-.012), self.trim,
                      bevel=.012 if self.lod == 2 else 0, tint=r.uniform(.69, 1.02))

    def timbering(self, length, z, top, openings):
        b = self.b
        mat = self.wood
        h = top-z
        posts = [-length/2+.064]
        if len(openings) > 1:
            posts += [(a.x+b_.x)/2 for a, b_ in zip(openings, openings[1:])]
        posts.append(length/2-.064)
        for x in posts:
            b.box((x,-.028,z+h/2), (.172,.146,h-.045), mat,
                  bevel=.012 if self.lod==2 else 0,tint=self.wood_tint)
            if self.lod==2:
                for height in (z+.217,top-.268):
                    self.peg(x,-.102,height)
        b.box((0,-.042,z+.081), (length,.138,.166), mat,
              bevel=.014 if self.lod==2 else 0,tint=self.wood_tint)
        if not openings or openings[0].use != "window":
            return
        sill = openings[0].sill
        b.box((0,-.049,sill-.093), (length,.117,.142), mat,
              bevel=.009 if self.lod==2 else 0,tint=.82)
        if not self.lod:
            return
        for j, op in enumerate(openings):
            for k in (-1,1):
                x = op.x + k*(op.w/2+.064)
                b.box((x,-.017,(top+sill)/2), (.122,.125,top-sill-.012), mat,
                      bevel=.008 if self.lod==2 else 0,tint=.86)
            if self.brace == "cross":
                for k in (-1,1):
                    b.beam((op.x+k*op.w/2,-.019,z+.13),
                           (op.x-k*op.w/2,-.019,sill-.13),.121,.124,mat,tint=.87)
            elif self.brace == "knees":
                for k in (-1,1):
                    b.beam((op.x,-.022,z+.13),
                           (op.x+k*.63,-.022,sill-.13),.123,.121,mat,tint=.9)
            elif j in (0, len(openings)-1):
                k = -1 if j == 0 else 1
                b.beam((op.x-k*.33,-.022,z+.14),
                       (op.x+k*.43,-.022,sill-.12),.111,.099,mat,tint=.83)
        for k, post in ((-1, posts[0]), (1, posts[-1])):
            b.beam((post,-.018,top-.88), (post-k*.541,-.018,top-.15),
                   .131,.129,mat,tint=.87)

    def panel(self, x, y, z, w, h, mat, tint=1):
        l, r = x-w/2, x+w/2
        low, high = z-h/2, z+h/2
        self.b.face([(l,y,low), (r,y,low), (r,y,high), (l,y,high)], mat, tint=tint)

    def window(self, op, side, i, r):
        b = self.b
        w, h = op.w, op.h
        quay_window = self.quay_shop and side==1 and i==2 and op.x<0
        fine = self.lod == 2 or quay_window
        room = r.random()
        inn = self.kind == "inn"
        # The original glazed rooms retain their shaded panes and shutter
        # positions when more of the houses light up towards dusk.
        shaded = room < (.165 if inn else .066)
        lit = room < (.28 if inn else .19)
        lit_mat = "glow" if lit else "glass"
        sashes = r.random() < self.shutters and op.spacing > w*1.93
        frame = self.frame
        if not self.lod:
            self.panel(0, -.013, h/2, w+.1, h+.12, "char", .68)
            self.panel(0, -.022, h/2, w, h, lit_mat, r.uniform(.77, 1.2))
            self.panel(0, -.03, h/2, .054, h, frame)
            self.panel(0, -.035, h*.61, w, .05, frame)
            self.panel(0, -.022, -.045, w+.24, .106, self.trim)
            if sashes:
                for k in (-1,1):
                    self.panel(k*(w*.72+.111), -.082, h/2, w*.431, h, self.shutter, .82)
            return
        air = self.rng(f"casement/{side}/{i}/{op.x}")
        unlatched = fine and not shaded and side in (0,2) and air.random()<.219
        if quay_window:
            unlatched = op.x<-self.d*.25
            sashes = not unlatched
        if self.tavern and not i:
            sashes=False
            self.inn_sash(w,h,side==0)
        elif unlatched:
            self.casement(w,h,air)
        elif fine:
            nx = 4 if w >= 1.11 and r.random()<.46 else 2
            ny = 3 if r.random() < .68 else 2
            for j in range(nx):
                for k in range(ny):
                    x0, x1 = j*w/nx-w/2, (j+1)*w/nx-w/2
                    z0, z1 = k*h/ny, (k+1)*h/ny
                    y0 = .16+r.uniform(-.004,.004)
                    y1 = .16+r.uniform(-.004,.004)
                    mat = lit_mat if not shaded or r.random() > .12 else "glass"
                    b.face([(x0,y0,z0), (x1,y1,z0), (x1,y1,z1), (x0,y0,z1)], mat,
                           tint=r.uniform(.78,1.27))
            for j in range(1, nx):
                b.box((j*w/nx-w/2,.122,h/2), (.053 if j == nx/2 else .019,.05,h),
                      frame, tint=r.uniform(.7,1.12))
            for k in range(1, ny):
                b.box((0,.131,k*h/ny), (w,.057,.034 if ny == 3 else .047), frame, tint=.82)
        else:
            self.panel(0,.158,h/2,w,h,lit_mat,r.uniform(.7,1.22))
            b.box((0,.121,h/2),(.05,.07,h),frame,tint=.87)
            b.box((0,.127,h*.59),(w,.065,.05),frame,tint=.85)
        for k in (-1,1):
            b.box((k*(w/2-.027),.104,h/2), (.081,.146,h+.046), frame, tint=.78)
            b.box((0,.101,h/2+k*(h/2-.023)), (w,.149,.079), frame, tint=.93)
        bevel = .014 if fine else 0
        surround = self.style == "band" or (i == 0 and self.style != "frame")
        if surround:
            for k in (-1,1):
                b.box((k*(w/2+.05),-.015,h/2),(.115,.119,h+.04),self.trim,bevel=bevel,tint=.9)
        head_mat = self.trim if surround else self.wood
        b.box((0,-.022,h+.071), (w+.291,.206,.161),head_mat,bevel=bevel,tint=.92)
        b.box((0,-.067,-.049), (w+.322,.369,.129),head_mat,bevel=bevel,tint=.91)
        if fine and surround:
            b.box((0,-.047,h+.144),(w+.36,.242,.061),head_mat,bevel=.011,tint=.87)
            for k in (-1,1):
                b.box((k*w*.391,-.068,-.137),(.127,.19,.132),head_mat,tint=.78)
        closed = False
        if sashes:
            closed = r.random() < .076 and not unlatched
            for k in (-1,1):
                latched = closed or (air.random()<.137 and not unlatched)
                max_angle = .55 if side in (0,2) else .199
                angle = pi-.017 if latched else r.uniform(.03,max_angle)
                if not latched and side in (0,2) and r.random()<.217:
                    angle = r.uniform(.647,2.725)
                hinge = w/2 + (.014 if latched else .072)
                with b.transform(loc=(k*hinge,-.129,.012+air.uniform(-.016,.013)),rot=-k*angle):
                    self.shutter_leaf(k,w*.49,h-.024,r)
        if quay_window and unlatched:
            self.herbs(w,r)
        elif (fine and not closed and not self.tavern and self.flower_budget > 0 and i <= 2
                and (side == 0 or side in (1,3) and i > 0)
                and r.random() < (.37 if side == 0 else .09)):
            self.flower_budget -= 1
            self.herbs(w,r)

    def inn_sash(self,w,h,opened):
        # Two glazed frames fold out of the common room into the market air.
        b=self.b
        for k in (-1,1):
            pivot=(k*(w/2-.049),.021 if opened else .147,0)
            with b.transform(loc=pivot,rot=k*(1.76 if k<0 else 1.479) if opened else 0.):
                span=.5*w-.05
                b.box((-k*span*.5,0,h*.5),(span,.005,h-.061),"clear")
                for x in (-k*.023,-k*(span-.025)):
                    b.box((x,0,h*.5),(.056,.071,h-.013),self.frame,bevel=.006)
                for t in (.034,h*.333,h*.667,h-.034):
                    b.box((-k*span*.5,0,t),(span,.063,.051),self.frame,bevel=.004)
                b.box((-k*span*.5,0,h*.5),(.031,.041,h-.073),self.frame,bevel=.003)
                for t in (.226,h-.226):
                    b.cyl((0,0,t-.071),(0,0,t+.071),.029,"iron",n=8)
                b.box((-k*(span-.038),.051,h*.461),(.018,.069,.152),"brass",bevel=.004)
        b.box((0,.208,-.04),(w+.161,.369,.097),"wood",bevel=.012)

    def casement(self,w,h,r):
        b = self.b
        opened = r.choice((-1,1))
        for k in (-1,1):
            angle = -k*r.uniform(.611,1.231) if k==opened else 0
            with b.transform(loc=(k*(w/2-.039),.169,0),rot=angle):
                span = w/2-.041
                self.panel(-k*span/2,0,h/2,span,h,"glass",tint=.937)
                b.box((-k*span,-.017,h/2),(.058,.062,h),self.frame,tint=.81)
                for z in (.047,h*.333,h*.666,h-.049):
                    b.box((-k*span/2,-.029,z),(span,.051,.042),self.frame,tint=.88)
                b.box((-k*span,-.056,h*.452),(.017,.053,.137),"brass",tint=.82)
        # A narrow curtain some distance back from the open half of the sash.
        vertices, faces = [], []
        for v in range(6):
            t = v/5
            for j in range(12):
                u = j/11
                x = opened*(w*.5 - u*w*(.255+.186*t+.116*sin(4*t)))
                y = .84+.042*sin(24*u+.76*t)-.148*t*t
                z = h+.135 - t*(h+.147)+.027*t*sin(u*11)
                vertices.append((x,y,z))
                if j and v:
                    p = v*12+j
                    faces.append((p-13,p-1,p,p-12))
        b.mesh(vertices,faces,"canvas",tint=r.uniform(.56,.94),smooth=True)

    def shutter_leaf(self, k, w, h, r):
        b = self.b
        y = -.019
        tone = r.uniform(.72,1.06)
        if self.lod == 2:
            n = max(3,round(w/.147))
            for j in range(n):
                x = k*w*(j+.5)/n
                b.box((x,0,h/2), (w/n-.003,.051,h+r.uniform(-.014,.008)),
                      self.shutter,tint=tone*r.uniform(.822,1.14))
            if r.random()<.49:
                b.beam((k*w*.106,-.034,h*.177),(k*w*.888,-.034,h*.825),
                       .038,.066,self.shutter,tint=tone*.82)
        else:
            b.box((k*w/2,0,h/2), (w,.046,h), self.shutter, tint=tone)
        for z in (h*.133,h*.864):
            b.box((k*w/2,y-.018,z), (w,.043,.091), self.shutter, tint=tone*.74)
            if self.lod == 2:
                b.box((k*w*.231,-.062,z), (w*.55,.009,.036), "iron",tint=.89)
                b.cyl((0,-.041,z-.057),(0,-.041,z+.056),.018,"iron",n=6)
                b.box((k*w*.183,.027,z), (w*.427,.013,.049),"iron",tint=.87)

    def herbs(self, w, r):
        b = self.b
        length = min(w*r.uniform(.62,.97),1.21)
        mat = r.choice(("oak","wood","russet","pottery"))
        b.box((0,-.238,.095),(length,.206,.171),mat,bevel=.009,tint=.87)
        b.box((0,-.238,.177),(length+.033,.229,.036),mat,tint=.82)
        b.box((0,-.238,.197),(length-.039,.18,.01),"soil")
        for k in (-1,1):
            x = k*length*.326
            b.rope([(x,-.02,-.12),(x,-.36,-.065),(x,-.36,.151)],.013,"iron",n=5)
        blooms = r.choice(((1,.215,.076),(1,.58,.18),(1,.92,.73),(.8,.115,.084)))
        for j in range(round(length*65)):
            x = r.uniform(-.475,.475)*length
            y = r.uniform(-.319,-.157)
            height = r.uniform(.062,.277)
            angle = r.uniform(0,2*pi)
            dx, dy = cos(angle)*.107, sin(angle)*.092
            z = .196 + height
            b.mesh([(x,y,.194),(x-dy*.456,y+dx*.383,z-.082),
                    (x+dx,y+dy,z),(x+dy*.452,y-dx*.422,z-.087),
                    (x+dx*.24,y+dy*.276,z-.031)],
                   [(0,1,4),(1,2,4),(2,3,4),(3,0,4)],"leaf",
                   tint=(r.uniform(.51,1.49),r.uniform(.42,1.31),r.uniform(.51,.97)))
            if j%5 == 0:
                for k in range(5):
                    a = k*2*pi/5
                    b.ball((x+dx+.017*cos(a),y+dy+.014*sin(a),z+.017*sin(a)),
                           (.017,.016,.016),"blossom",n=4,rings=2,tint=blooms)
        for i in range(6):
            x = r.uniform(-.424,.424)*length
            start = (x,-.296,.214)
            for j in range(r.randint(3,11)):
                y = -.325 - min(j,2)*.034
                z = .227-j*.048
                end = (x+r.uniform(-.021,.029),y,z-.035)
                b.cyl(start,end,.0035,"leaf",n=3,caps=False)
                self.vine_leaf(x,y,z,(-1)**(i+j)*r.uniform(.041,.079),r)
                start = end
                x = end[0]

    def vine_leaf(self,x,y,z,a,r):
        h = abs(a)*r.uniform(.87,1.58)
        dy = r.uniform(-.047,.023)
        b = self.b
        b.mesh([(x,y,z),(x+a*.28,y+dy,z+h*.258),(x+a*.84,y+dy,z+h*.06),
                (x+a*.956,y+dy*.66,z-h*.264),(x+a*1.32,y+dy*.615,z-h*.85),
                (x+a*.381,y+dy,z-h*.754),(x+a*.211,y-.031,z-h*.481),
                (x+a*.556,y+dy-.026,z-h*.257)],
               [(j,(j+1)%7,7) for j in range(7)],"leaf",
               tint=(r.uniform(.37,1.15),r.uniform(.42,1.13),r.uniform(.39,.83)),smooth=True)

    def ivy(self,length,openings):
        b = self.b
        r = self.rng("climber")
        left = min(op.x-op.w/2 for op in openings)+length/2
        right = length/2-max(op.x+op.w/2 for op in openings)
        sign = -1 if left>right and self.kind!="shop" else 1
        available = min(1.19, (left if sign<0 else right)-.208)
        if available < .28:
            return
        x0 = sign*(length/2-available*.48)
        h = r.uniform(1.533,self.level[1]-.221)
        for branch in range(5):
            x = x0+r.uniform(-.084,.084)
            y = -.112
            off = r.uniform(-.16,.16)
            steps = int(h*r.uniform(6.1,11.2))
            points = [(x,y,-.067)]
            for j in range(steps+1):
                z = j*.089
                x = x0+off*j/steps + sin(.29*j+branch)*available*.148
                y = -.121+.043*cos(.528*j+branch)+min(0,z-.43)*.291
                points.append((x,y,z))
                for k in (-1,1):
                    self.vine_leaf(x,y,z+r.uniform(-.028,.036),k*r.uniform(.056,.126),r)
            b.rope(points,.006,"bark",n=4)

    def door(self, op, side, r):
        b = self.b
        fine = self.lod == 2
        w, h = op.w, op.h
        cart = op.use == "cart"
        public = side == 0 and self.kind in ("shop", "inn", "workshop", "dryloft")
        if not self.lod:
            self.panel(0,-.016,h/2,w+.17,h+.18,self.wood,.75)
            self.panel(0,-.028,h/2,w,h,"black" if public else self.shade)
            self.panel(0,-.036,h*.88,w,.071,"iron")
            self.panel(0,-.036,h*.12,w,.071,"iron")
            return
        jamb = self.wood if cart or self.style=="frame" else self.trim
        for k in (-1,1):
            b.box((k*(w/2+.063),-.016,h/2),(.16,.213,h+.045),jamb,
                  bevel=.012 if fine else 0,tint=.88)
            if fine:
                b.box((k*(w/2+.034),.012,.129),(.215,.299,.256),"stone",bevel=.014,tint=.77)
                b.box((k*(w/2-.023),.141,h/2),(.075,.179,h),self.wood,tint=.77)
        b.box((0,-.028,h+.084),(w+.435,.286,.184),jamb,
              bevel=.015 if fine else 0,tint=.92)
        b.box((0,-.074,-.109),(w+.412,.677,.22),"stone",
              bevel=.019 if fine else 0,tint=.87)
        if not cart:
            b.box((0,-.346,-.194),(w+.489,.59,.206),"granite",
                  bevel=.02 if fine else 0,tint=.97)
        if fine and (self.style == "band" or self.kind == "inn"):
            self.pediment(w,h)
        partly_open = public or ((self.ajar > .71 or r.random() < .13) and side==0)
        if partly_open and not self.tavern:
            # Room partitions block the rear windows without sealing the entrance.
            b.box((0,2.98,1.41),(w+1.82,.13,3.1),"flaking",tint=.49)
            b.box((-w/2-.39,1.73,1.4),(.09,2.89,3.06),"plank",tint=.46)
            b.box((w/2+.42,1.7,1.4),(.1,2.9,3.05),"plank",tint=.49)
            if fine:
                b.box((0,2.69,.751),(w+.39,.42,.096),"wood",tint=.6)
                for k in (-1,1):
                    b.box((k*w*.413,2.69,.365),(.095,.31,.78),"wood",tint=.58)
                self.jug(.14,2.58,.796,.26,"pottery")
                self.lamp(0,2.53,1.93,False)
        if not cart and h >= 2.25:
            self.panel(0,.147,h-.137,w,.274,"glass")
            b.box((0,.08,h-.273),(w,.157,.076),self.wood)
            for j in range(1,5):
                b.box((j*w/5-w/2,.078,h-.129),(.019,.049,.27),self.frame)
            h -= .31
        if cart:
            for k in (-1,1):
                angle = k*r.uniform(.428,1.107) if partly_open else 0
                with b.transform(loc=(k*(w/2-.061),.031,.007),rot=angle):
                    self.door_leaf(-k,w/2-.05,h-.026,r,True)
        else:
            angle = r.uniform(.87,1.62) if public else r.uniform(.16,.88)
            if self.tavern and side==0: angle=pi/2
            with b.transform(loc=(-w/2+.042,.254,.007),rot=angle if partly_open else 0):
                self.door_leaf(1,w-.044,h-.014,r,False)
        if side==0 and (public or r.random() < .59):
            k = 1 if self.kind == "shop" or op.x < .1 else -1
            self.lamp(k*(w/2+.324),-.36,min(2.21,op.h-.098),True)

    def pediment(self, w, h):
        b = self.b
        top = h+.167
        b.box((0,-.073,top),(w+.57,.377,.067),self.trim,bevel=.01,tint=.86)
        b.face([(-w*.55,-.042,top),(w*.55,-.042,top),(0,-.042,top+.263)],
               self.trim,tint=.78)
        for k in (-1,1):
            b.beam((0,-.073,top+.265),(k*(w*.5+.19),-.073,top),
                   .217,.069,self.trim,bevel=.009,tint=.95)

    def door_leaf(self, k, w, h, r, cart):
        b = self.b
        m = self.shade
        if self.lod == 2:
            n = max(4,round(w/.183))
            for j in range(n):
                b.box((k*(j+.5)*w/n,0,h/2),(w/n-.003,.056,h-r.uniform(.001,.007)),
                      m,bevel=.004,tint=r.uniform(.76,1.12))
            b.beam((k*.102,.052,.233),(k*(w-.087),.052,h-.226),
                   .049,.128,self.wood,tint=.95)
            if not cart and self.style == "band":
                for j in range(3):
                    for s in (-1,1):
                        x = k*w*.5+s*w*.227
                        z = (j+.5)*(h-.218)/3+.109
                        b.box((x,-.042,z),(w*.393,.036,h*.228),m,bevel=.014,tint=.73)
                b.box((k*w/2,-.061,h/2),(.077,.058,h-.021),m,tint=.86)
        else:
            b.box((k*w*.5,0,h*.5),(w,.069,h),m,tint=.86)
        for z in (.238,h-.24):
            b.box((k*w/2,.052,z),(w,.062,.139),self.wood,tint=.77)
            b.box((k*w*.301,-.072,z),(w*.624,.017,.057),"iron")
            if self.lod == 2:
                b.cyl((k*.011,-.046,z-.092),(k*.011,-.046,z+.094),.025,"iron",n=7)
                for j in (.082,.29,.558):
                    b.ball((k*w*j,-.084,z),(.015,.007,.015),"steel",n=5,rings=3,tint=.58)
        x = k*(w-.132)
        b.box((x,-.062,.934),(.102,.042,.226),"iron")
        b.cyl((x,-.067,.951),(x,-.141,.951),.021,"brass",n=7)
        if self.lod == 2:
            ring = [(x+.056*cos(j*pi/6),-.144,.897+.056*sin(j*pi/6)) for j in range(13)]
            b.rope(ring,.009,"brass",n=5)

    def lamp(self, x, y, z, bracket):
        b = self.b
        fine = self.lod == 2
        if bracket:
            b.box((x,-.052,z+.11),(.119,.112,.371),"iron")
            b.beam((x,-.061,z+.291),(x,y-.06,z+.291),.035,.032,"iron")
            if fine:
                b.cyl((x,-.077,z+.078),(x,y+.038,z+.293),.013,"iron",n=5)
        b.cyl((x,y,z+.158),(x,y,z+.309),.016,"iron",n=6)
        shade="light" if not bracket or self.rng("oil").random()<.64 else "glass"
        b.cyl((x,y,z-.179),(x,y,z+.088),.105,shade,n=6,r2=.123,tint=.76)
        if shade=="light":
            b.ball((x,y,z-.042),(.024,.024,.065),"flame",n=7,rings=4)
        b.cyl((x,y,z+.078),(x,y,z+.196),.173,"iron",n=6,r2=.029)
        b.cyl((x,y,z-.239),(x,y,z-.168),.042,"iron",n=6,r2=.14)
        if fine:
            for j in range(6):
                dx,dy = cos(j*pi/3),sin(j*pi/3)
                b.cyl((x+.107*dx,y+.107*dy,z-.186),
                      (x+.125*dx,y+.125*dy,z+.088),.009,"iron",n=5)

    def sign(self, x, z):
        b = self.b
        y = -.73
        b.box((x,-.036,z-.052),(.124,.135,.394),self.wood)
        b.beam((x,-.069,z),(x,-1.177,z),.092,.093,self.wood)
        b.beam((x,-.194,z-.169),(x,-.488,z),.048,.07,self.wood)
        for s in (-1,1):
            b.cyl((x,y+s*.222,z),(x,y+s*.222,z-.231),.013,"iron",n=6)
        z -= .462
        b.cyl((x-.041,y,z),(x+.041,y,z),.371,"wood",n=12)
        b.cyl((x-.043,y,z),(x+.043,y,z),.337,"shutter",n=12,tint=.49)
        for k in (-1,1):
            if self.kind == "inn":
                b.cyl((x+k*.047,y-.034,z-.143),(x+k*.047,y-.034,z+.122),
                      .089,"brass",n=9,r2=.078)
                b.cyl((x+k*.047,y-.034,z+.107),(x+k*.047,y-.034,z+.145),.103,"paint",n=9)
                if self.lod==2:
                    points = [(x+k*.053,y+.023+.129*cos(t*pi/8),z+.083*sin(t*pi/8))
                              for t in range(-4,5)]
                    b.rope(points,.021,"brass",n=5)
            elif self.kind=="workshop":
                b.beam((x+k*.048,y-.117,z-.189),(x+k*.048,y+.091,z+.137),.048,.039,"oak")
                b.beam((x+k*.049,y-.062,z+.181),(x+k*.049,y+.183,z+.029),.093,.084,"paint")
            elif self.shop_type=="bread":
                b.ball((x+k*.047,y,z),(.055,.246,.106),"straw",n=9,rings=5,rot=(.19,0,0))
                for j in (-1,0,1):
                    b.beam((x+k*.096,y+.098*j-.03,z+.036),
                           (x+k*.096,y+.098*j+.031,z-.056),.013,.017,"wood")
            elif self.shop_type=="cloth":
                for j,mat in enumerate(("red","canvas","blue")):
                    b.cyl((x+k*.047,y-.111+j*.111,z-.137),
                          (x+k*.047,y-.111+j*.111,z+.136),.053,mat,n=7)
            else:
                self.jug(x+k*.061,y,z-.166,.302,"pottery")

    def stall(self, op, r):
        b = self.b
        w, h = op.w, op.h
        if not self.lod:
            self.panel(0,-.021,h/2,w,h,"char")
            b.face([(-w/2,-.13,h+.39),(-w/2,-1.16,h-.175),
                    (w/2,-1.16,h-.175),(w/2,-.13,h+.39)],"canvas",tint=.85)
            return
        n = max(1,round(w/2.79))
        for j in range(n+1):
            x = j*w/n-w/2
            b.box((x,.018,h/2),(.132,.249,h+.104),self.wood,
                  bevel=.014 if self.lod==2 else 0,tint=.75)
            b.box((x,-.019,h-.078),(.206,.247,.233),self.wood,tint=.83)
        b.box((0,-.049,h+.069),(w+.437,.287,.157),self.wood,
              bevel=.015 if self.lod==2 else 0,tint=.95)
        b.box((0,.111,-.037),(w+.319,.483,.094),"oak",bevel=.013,tint=.79)
        b.box((0,2.37,.541),(w+.289,.091,2.898),"flaking",tint=.52)
        for k in (-1,1):
            b.box((k*(w/2+.061),1.18,.566),(.144,2.389,2.72),"plank",tint=.46)
        self.awning(w+.32,h+.442,r)
        for z in (.06,.628,1.176):
            b.box((0,1.937,z-.043),(w-.038,.478,.087),"oak",tint=.75)
        for x in (-w*.429,w*.429):
            b.box((x,2.051,.482),(.097,.194,2.582),self.wood,tint=.86)
        self.lamp(w*.209,1.437,1.377,False)
        if self.lod==1:
            for i in range(7):
                b.ball((w*(i-3)/9,1.883,.788),(.167,.176,.191),"pottery",n=6,rings=4)
            return
        for j in range(3):
            z = (.06,.628,1.176)[j]
            count = min(19,round(w/.334))
            for i in range(count):
                x = (i-(count-1)/2)*(w-.181)/count + r.uniform(-.022,.022)
                if r.random()<.116:
                    continue
                if self.shop_type=="bread":
                    b.ball((x,r.uniform(1.814,1.96),z+.081),(.138,.166,.086),"bread",
                           n=8,rings=5,tint=(1,r.uniform(.74,1.2),.75))
                elif self.shop_type=="cloth":
                    mat = r.choice(("green","red","canvas","blue","leather"))
                    radius = r.uniform(.081,.139)
                    if r.random()<.36:
                        y = r.uniform(1.844,2.027)
                        top = z+r.uniform(.314,.439)
                        b.cyl((x,y,z),(x+.017,y,top),radius,mat,n=10,tint=r.uniform(.71,1.1))
                        b.cyl((x+.017,y,top),(x+.017,y,top+.033),.029,"wood",n=6)
                        b.cyl((x+.01,y,z+.192),(x+.011,y,z+.206),radius+.004,"rope",n=10)
                    else:
                        y = r.uniform(1.642,1.751)
                        b.cyl((x,y,z+radius),(x+.019,2.216,z+radius),radius,mat,n=10,
                              tint=r.uniform(.65,1.127))
                        b.cyl((x,y-.018,z+radius),(x,y+.018,z+radius),.032,"oak",n=6)
                else:
                    self.jug(x,1.873,z,r.uniform(.224,.351),r.choice(("pottery","ceramic","clay")))
        if self.shop_type=="pots":
            for j in range(3):
                self.jug(-w*.294+j*.212,.071,.014,r.uniform(.168,.28),"ceramic")
        elif self.shop_type=="cloth":
            for j in range(4):
                b.box((-w*.236+r.uniform(-.046,.034),.078,.051+j*.072),(.61,.328,.076),
                      ("red","canvas","green","blue")[j],rot=r.uniform(-.096,.087),
                      bevel=.031,tint=r.uniform(.78,1.079))
        else:
            b.box((-w*.267,.097,.041),(.826,.352,.065),"oak",bevel=.014)
            for j in range(3):
                b.ball((-w*.267+(j-1)*.23,.096,.147),(.104,.16,.077),
                       "bread",n=9,rings=5,tint=r.uniform(.89,1.198))
        self.jug(w*.337,.124,.016,.249,"pottery")
        self.jug(w*.337-.188,.031,.017,.139,"ceramic")
        # A tied cloth hanging down one jamb. Its folds follow a thin rail.
        right = w*.5-.136
        b.cyl((right-.455,.318,h-.071),(right+.122,.318,h-.071),.016,"wood",n=7)
        verts, faces = [], []
        for j in range(11):
            f = j/10
            length = 1.346
            for i in range(15):
                t = i/14
                x = right - (.324-.172*sin(f*3.99))*t
                y = .318 + .046*sin(t*26+.86*f) - f*.061
                z = h-.06-f*length + .019*f*sin(t*13)
                verts.append((x,y,z))
                if i and j:
                    p = j*15+i
                    faces.append((p-16,p-1,p,p-15))
        b.mesh(verts,faces,"canvas",tint=.71,smooth=True)

    def jug(self, x, y, z, h, mat):
        b = self.b
        profile = ((0,.206),(.341,.332),(.62,.281),(.88,.133),(.97,.149),(1,.151))
        n = 9 if self.lod==2 else 6
        vertices = []
        faces = []
        for j,(dz,rad) in enumerate(profile):
            for i in range(n):
                a = 2*pi*i/n
                vertices.append((x+h*rad*cos(a),y+h*rad*sin(a),z+h*dz))
                if j:
                    p, q = (j-1)*n+i, (j-1)*n+(i+1)%n
                    faces.append((p,q,q+n,p+n))
        b.mesh(vertices,faces,mat,smooth=True)
        b.cyl((x,y,z+h*.945),(x,y,z+h*.968),h*.127,"black",n=n)

    def awning(self, w, z, r):
        b = self.b
        color = r.choice(("red","green","blue","canvas","canvas"))
        n = max(5,round(w/.346)) | 1
        m = 9 if self.lod == 2 else 3
        ny = 9 if self.lod == 2 else 3
        drop = r.uniform(.423,.512)
        x0, x1 = -w/2,w/2
        y0, y1 = -.076,-1.181
        for x in (x0,x1):
            b.beam((x,-.037,z-.87),(x,y1,z-drop),.058,.059,"wood")
            b.cyl((x,-.06,z-.04),(x,y1,z-drop),.032,"oak",n=7)
        b.cyl((x0-.049,y1,z-drop),(x1+.049,y1,z-drop),.034,"wood",n=7)
        b.box((0,-.065,z-.038),(w+.14,.13,.117),self.wood,tint=.73)
        for j in range(n):
            mat = color if j%2==0 else "canvas"
            verts = []
            faces = []
            uv = []
            bottom = []
            for v in range(ny+2):
                t = min(v,ny)/ny
                for i in range(m+1):
                    u = (j+i/m)/n
                    x = (u-.5)*w
                    wave = .016*sin(u*31+t*2.17)+.014*sin(u*n*2*pi)+.008*sin(u*89+4*t)
                    y = y0 + (y1-y0)*t
                    height = z - t*drop - .138*sin(pi*t) - .043*t*sin(pi*u) + wave
                    distance = t*1.273
                    if v>ny:
                        height -= .085+.078*sin(pi*i/m)
                        y += wave-.026-.039*sin(u*46)
                        bottom.append((x,y,height))
                        distance += .156
                    verts.append((x,y,height))
                    uv.append((x,distance))
                    if i and v:
                        p = v*(m+1)+i
                        faces.append((p-m-2,p-1,p,p-m-1))
            b.mesh(verts,faces,mat,tint=r.uniform(.81,1.03),uvs=uv,smooth=True)
            if self.lod==2:
                b.rope(bottom,.008,"rope",n=4,tint=.86)
                if j%3==0:
                    edge = [verts[(m+1)*k] for k in range(ny+1)]
                    b.rope(edge,.006,"canvas",n=4,tint=.71)

    def gallery(self, op, r, side):
        b = self.b
        w, h = op.w, op.h
        self.panel(0,1.84 if self.lod else -.028,h/2,w,h,"plank",.27)
        b.box((0,-.31,-.072),(w+.32,.938,.158),"plank",tint=.68)
        b.box((0,-.746,.876),(w+.244,.114,.104),self.wood)
        b.box((0,-.749,.129),(w+.224,.101,.09),self.wood,tint=.79)
        n = max(3,round(w/1.686))
        for j in range(n+1):
            x = w*(j/n-.5)
            b.box((x,-.007,h*.49),(.113,.159,h+.112),self.wood,tint=.82)
            b.box((x,-.733,.412),(.11,.114,1.022),self.wood)
            b.beam((x,-.012,-.661),(x,-.676,-.099),.113,.114,self.wood)
            if j == n:
                break
            b.beam((x,-.743,.163),(x+w/n,-.743,.826),.083,.076,self.wood,tint=.87)
            if self.lod:
                b.beam((x,-.743,.826),(x+w/n,-.743,.163),.083,.076,self.wood,tint=.79)
        if not self.lod:
            return
        for k in (-1,1):
            b.box((k*w/2,-.341,.867),(.127,.773,.11),self.wood)
        if self.seed==808695 and side==0:
            # The dyer's east rail. Two small pieces share one bay and a
            # clear section lets the keeper lift a load from the street.
            lengths = ((-.426,.104,.926,"sail"),(-.231,.073,1.477,"blue"),
                       (-.157,.041,.672,"canvas"),(.076,.143,1.163,"leather"),
                       (.253,.069,.728,"red"),(.383,.094,1.378,"sack"))
            for x,span,length,mat in lengths:
                width=w*span
                with b.transform(loc=(x*w,0,0)):
                    self.drape(width,length,mat,r,r.uniform(12.5,31.4),
                               r.uniform(.027,.168),r.uniform(.046,.225))
                    for k in (-1,1):
                        dx = k*width*r.uniform(.278,.42)
                        b.box((dx,-.749,.962),(.038,.188,.041),
                              "oak",rot=r.uniform(-.177,.185),bevel=.006,tint=.816)
                        b.box((dx,-.825,.916),(.037,.031,.091),"oak",bevel=.004)
            return
        for j in range(n):
            if r.random()<.38:
                continue
            x = w*((j+.5)/n-.5)
            length = r.uniform(.732,1.349)
            width = w/n*r.uniform(.47,.79)
            mat = r.choice(("canvas","leather","red","blue","canvas"))
            with b.transform(loc=(x,0,0)):
                self.drape(width,length,mat,r)

    def drape(self,width,length,mat,r,frequency=23,lean=.109,billow=.084):
        b = self.b
        nx, nz = (21,14) if self.lod==2 else (7,5)
        verts, faces, uv = [], [], []
        angle = r.uniform(-.083,.092)
        phase = r.uniform(-3,3)
        for v in range(-4,nz+1):
            f = max(0,v/nz)
            for u in range(nx+1):
                t = u/nx
                fold = .026*sin(t*frequency+phase+f*3.32)+.011*sin(t*(frequency+10)-f*5.1)
                x = width*(t-.5) + lean*f*f + .036*sin(f*4.1)*sin(t*4)
                y = -.824 - .076*f - fold*(.338+f) - billow*sin(f*pi)
                z = .931-f*length + f*(.037*sin(t*8+phase)+angle*t) + fold*.262
                if v<0:
                    y,z = ((-.626+fold,.543+angle*t),(-.658+fold*.331,.896),
                           (-.681,.937),(-.786,.941))[v+4]
                verts.append((x,y,z))
                uv.append((x,f*length+min(0,v)*.049))
                if v>-4 and u:
                    p = (v+4)*(nx+1)+u
                    faces.append((p-nx-2,p-1,p,p-nx-1))
        b.mesh(verts,faces,mat,uvs=uv,tint=r.uniform(.75,1.139),smooth=True)
        if self.lod==2:
            b.rope(verts[-nx-1:],.006,mat,n=4,tint=.731)
            for j in (0,nx):
                b.rope(verts[j::nx+1],.005,mat,n=4,tint=.691)
            if mat!="leather" and r.random()<.58:
                points = verts[-3*(nx+1):-2*(nx+1)]
                b.rope([(x,y-.003,z) for x,y,z in points],.01,
                       "red" if mat=="canvas" else "canvas",n=4,tint=.67)

    def foundation_detail(self, length, openings):
        r = self.rng("course")
        b = self.b
        # Where limewash ends, the occasional exposed and rounded plinth block.
        n = round(length/.536)
        if self.foot!="ashlar":
            for j in range(n):
                x = (j+.5-n/2)*length/n
                if any(abs(x-op.x)<op.w/2+.279 and op.sill<.4 for op in openings):
                    continue
                if r.random()<.16:
                    continue
                height = r.uniform(.241,.349)
                b.box((x,-.066,.353-height/2),(length/n-.019,.082,height),
                      "stone",rot=(0,r.uniform(-.062,.051),r.uniform(-.045,.049)),
                      bevel=r.uniform(.016,.036),tint=r.uniform(.56,.91))
        for j in range(round(length*1.9)):
            x = r.uniform(-length/2+.12,length/2-.12)
            if any(abs(x-op.x) < op.w/2+.176 and op.sill<.4 for op in openings):
                continue
            h = r.uniform(.035,.139)
            for i in range(4):
                dx,dy = r.uniform(-.097,.097),r.uniform(-.085,-.018)
                b.face([(x-.015,-.135,-.029),(x+.011,-.128,-.029),
                        (x+dx,-.135+dy,h*r.uniform(.5,1.26))],"leaf",tint=r.uniform(.43,1.12))
            if r.random()<.4:
                b.ball((x,-.174,.013),(.07,.044,.051),"granite",n=6,rings=3,tint=.89)

    def roof(self):
        b = self.b
        r = self.rng("roof")
        f = self.front(self.floors-1)
        length, span = (self.d-f,self.w) if self.gable_front else (self.w,self.d-f)
        center = (self.d+f)/2
        pitch = min(r.uniform(.72,1.16), 11.1/span)
        ridge = self.top + pitch*span/2 + .077
        run = span/2 + r.uniform(.238,.344)
        half = length/2 + r.uniform(.18,.29)
        roof_shape = self.rng("carpentry")
        clip = 0
        if self.kind!="dryloft" and span*pitch>5.4 and roof_shape.random()<.27:
            clip = min(length*.151,span*roof_shape.uniform(.128,.178))
        dip = roof_shape.uniform(.032,.102) if self.lod else 0
        angle = pi/2 if self.gable_front else 0
        with b.transform(loc=(0,center,0),rot=angle):
            for k in (-1,1):
                with b.transform(loc=(k*length/2,0,self.top),rot=k*pi/2):
                    self.gable(span,pitch,k,max(0,clip-half+length/2))
                with b.transform(rot=0 if k==-1 else pi):
                    self.slope(half,run,ridge,pitch,k,clip,dip)
                    self.eaves(length,half,run,ridge,pitch,k)
                    self.dormers(length,span,ridge,pitch,k)
                    if clip:
                        self.half_hip(half,ridge,pitch,clip)
            cap_half = half - clip
            n = max(2, round(2*cap_half/.391)) if self.lod==2 else (6 if self.lod else 1)
            for i in range(n):
                x0 = -cap_half+2*cap_half*i/n-.015
                x1 = -cap_half+2*cap_half*(i+1)/n+.015
                z0 = ridge+.027-self.sag(x0,half,0,run,dip)
                z1 = ridge+.027-self.sag(x1,half,0,run,dip)
                b.cyl((x0,0,z0),(x1,0,z1),.123,self.cap,n=9 if self.lod==2 else 6,
                      r2=.102,tint=self.fired(roof_shape.uniform(.78,1.15)))
            count = 2 if length>9.5 and r.random()<.47 else 1
            for j in range(count):
                side = 1 if j else -1
                x = side*min(cap_half-.476,r.uniform(.262,.396)*length)
                y = r.uniform(-.102,.102)*span
                z = ridge-abs(y)*pitch
                crown = max(ridge+.361,z+r.uniform(.94,1.684))
                with b.transform(loc=(x,y,0)):
                    flue,plume_z = self.chimney(z,crown,r)
                world_xy = (-y,center+x+flue) if self.gable_front else (x+flue,center+y)
                self.plumes.append((*world_xy,plume_z))

    def gable(self, span, pitch, k, cut):
        b = self.b
        r = self.rng(f"gable/{k}")
        h = span*pitch/2
        half = span/2
        frame = self.style=="frame" or self.kind=="dryloft" or r.random()<.28
        mat = "plank" if self.kind=="dryloft" else self.wall
        height = h-pitch*cut
        top = [(cut,0,height+.058),(-cut,0,height+.058)] if cut else [(0,0,h+.058)]
        b.face([(-half,0,0),(half,0,0),*top],mat,tint=self.tint)
        b.box((0,-.033,.028),(span+.083,.194,.171),self.wood,tint=.77)
        for s in (-1,1):
            b.beam((s*half,-.045,-.039),(s*cut,-.045,height-.018),.184,.163,self.wood,tint=.81)
        if cut:
            b.box((0,-.032,height-.052),(2*cut+.16,.172,.157),self.wood,tint=.78)
        slots = 2 if h>3.11 and span>6.18 else 1
        if self.kind=="dryloft":
            slots = 1
        roof_lift = (height>3.12 and self.gable_front and k<0 and
                     (self.kind=="dryloft" or r.random()<.19))
        if roof_lift:
            slots = 1
        sill = .231 if roof_lift else min(.666,h*.208)
        wh = min(1.87 if roof_lift else 1.113,h*.481)
        ww = .992 if roof_lift else min(.829,span*.136)
        for j in range(slots):
            x = (j-(slots-1)*.5)*min(2.194,span*.296)
            with b.transform(loc=(x,0,sill)):
                self.panel(0,-.043,wh/2,ww+.127,wh+.095,self.wood,.72)
                self.panel(0,-.056,wh/2,ww,wh,"black" if roof_lift else "glass",.71)
                if self.lod:
                    for s in (-1,1):
                        b.box((s*ww/2,-.081,wh/2),(.093,.123,wh+.077),self.wood,tint=.84)
                    b.box((0,-.111,-.026),(ww+.25,.233,.095),self.wood,tint=.8)
                    if not roof_lift:
                        b.box((0,-.078,wh/2),(.045,.046,wh),self.frame,tint=.8)
                        b.box((0,-.079,wh*.59),(ww,.052,.047),self.frame,tint=.75)
                    else:
                        b.box((0,-.427,wh+.313),(.133,.991,.159),self.wood,tint=.69)
                        b.cyl((-.071,-.816,wh+.153),(.071,-.816,wh+.153),.129,"iron",n=9)
                        b.cyl((0,-.902,wh+.128),(0,-.902,.022),.015,"rope",n=6)
                        b.box((0,-.283,-.028),(ww+.287,.618,.115),"plank")
                        for s in (-1,1):
                            b.box((s*ww*.769,-.093,wh/2),(ww*.47,.08,wh),"plank",tint=.74)
                            b.beam((s*.336,-.039,wh+.021),(0,-.914,wh+.316),
                                   .076,.075,self.wood)
        if frame and h>1.78:
            course = sill+wh+.124
            b.box((0,-.053,course),((h-course)*2/pitch,.139,.121),self.wood,tint=.83)
            b.box((0,-.056,(course+height)/2),(.137,.164,height-course),self.wood,tint=.81)
            if slots>1:
                b.box((0,-.046,course/2),(.116,.114,course),self.wood,tint=.86)
            for s in (-1,1):
                dx = (h-course)/pitch
                b.box((s*dx,-.056,course/2),(.126,.137,course),self.wood,tint=.86)
                b.beam((s*(half-.18),-.047,.058),(s*dx,-.047,course-.27),
                       .133,.149,self.wood,tint=.88)
                if height>3.41:
                    b.beam((0,-.045,course+.066),(s*dx*.578,-.045,course+(height-course)*.46),
                           .12,.112,self.wood,tint=.88)

    def half_hip(self, half, ridge, pitch, clip):
        b = self.b
        base = ridge-clip*pitch
        rise = hypot(clip,clip*pitch)
        b.face([(half,-clip,base),(half,clip,base),(half-clip,0,ridge)],
               self.roof_mat,tint=self.roof_tint,uv=[(-clip,0),(clip,0),(0,rise)])
        b.beam((half-.043,-clip,base-.07),(half-.043,clip,base-.07),
               .133,.159,self.wood,tint=.74)
        for k in (-1,1):
            b.cyl((half,k*clip,base+.025),(half-clip,0,ridge+.017),
                  .091,self.cap,n=8,tint=self.fired(.981))

    def fired(self,brightness):
        return tuple(c*brightness for c in self.roof_tint)

    @staticmethod
    def sag(x,half,y,run,dip):
        # Ridge deflection tapers to zero over the wall plates and end bays.
        return dip*max(0,1-(x/(half*.655))**2)**2*max(0,1-(y/(run*.588))**2)**2

    def slope(self, half, run, ridge, pitch, side, clip, dip):
        b = self.b
        r = self.rng(f"slope/{side}")
        low = ridge-run*pitch
        meters = hypot(run,run*pitch)
        tile = self.roof_mat=="tile"
        row = .32 if tile else .16
        rows = max(1,round(meters/row))
        offset = r.uniform(-1.26,1.26)
        tile_w = 2.56/12
        stepped = self.lod==2 and tile
        bands = rows if stepped else (6 if self.lod else 1)
        levels = [-run+run*j/bands for j in range(bands+1)]
        if clip and min(abs(y+clip) for y in levels)>.017:
            levels.append(-clip)
            levels.sort()
        # Each old tile has its own tone and leading edge. The underlying
        # survey alternates whole and half tiles on successive courses.
        for fy,by in zip(levels,levels[1:]):
            front = half-max(0,fy+clip)
            back = half-max(0,by+clip)
            fv = (1+fy/run)*rows*row
            bv = (1+by/run)*rows*row
            if stepped:
                phase = tile_w/2 if round(fv/row)%2==0 else 0
                first = ceil((-front+offset+phase)/tile_w)*tile_w-offset-phase
                cuts = [first+k*tile_w for k in range(ceil(2*front/tile_w))]
                stops = [x for x in cuts if -front+.025<x<front-.025]
            else:
                segments = 9 if self.lod else 1
                stops = [front*(2*j/segments-1) for j in range(1,segments)]
            left = -front
            for right in stops+[front]:
                lx, rx = left*back/front, right*back/front
                z0 = ridge+fy*pitch-self.sag(left,half,fy,run,dip)
                z1 = ridge+fy*pitch-self.sag(right,half,fy,run,dip)
                z2 = ridge+by*pitch-self.sag(rx,half,by,run,dip)
                z3 = ridge+by*pitch-self.sag(lx,half,by,run,dip)
                lip = r.uniform(.014,.033) if stepped else 0
                a,d = (left,fy,z0+lip),(right,fy,z1+lip)
                tint = self.roof_tint
                if stepped:
                    pigment = r.uniform(.822,1.119)
                    if r.random()<.024:
                        pigment *= r.uniform(.477,.696)
                    tint = self.fired(pigment)
                b.face([a,d,(rx,by,z2),(lx,by,z3)],self.roof_mat,tint=tint,
                       uv=[(left+offset,fv),(right+offset,fv),(rx+offset,bv),(lx+offset,bv)])
                if stepped:
                    b.face([(left,fy,z0-.004),(right,fy,z1-.004),d,a],self.cap,
                           tint=self.fired(r.uniform(.631,1.119)))
                left = right
        if self.lod:
            b.face([(-half,-clip,ridge-clip*pitch-.128),(half,-clip,ridge-clip*pitch-.128),
                    (half,-run,low-.123),(-half,-run,low-.123)],"plank",tint=.58)
        for k in (-1,1):
            x = k*(half-.034)
            end = ridge-clip*pitch
            b.beam((x,-run,low-.057),(x,-clip,end-.057),.145,.159,self.wood,tint=.77)
            if self.lod:
                b.beam((x,-run,low+.012),(x,-clip,end+.012),.153,.046,self.cap,tint=self.fired(.91))

    def eaves(self, length, half, run, ridge, pitch, side):
        b = self.b
        low = ridge-run*pitch
        b.box((0,-run+.073,low-.081),(2*half,.133,.166),self.wood,tint=.68)
        if not self.lod:
            return
        count = max(3,round(length/.764))
        for j in range(count+1):
            x = (j/count-.5)*(length-.12)
            b.beam((x,-run+.022,low-.146),(x,-run+.557,low-.146+.53*pitch),
                   .109,.144,self.wood,tint=.72)
        if self.quay_shop and self.gable_front and side==-1:
            self.shop_gutter(length,half,-run-.065,low-.049)
            return
        if self.drain:
            y = -run-.048
            z = low-.102
            b.cyl((-half,y,z),(half,y,z),.069,"copper",n=7,tint=.53)
            if self.lod==2:
                n = round(length/1.1)
                for j in range(n):
                    x = (j+.5-n/2)*length/n
                    b.cyl((x-.014,y,z),(x+.014,y,z),.078,"iron",n=8)
            x = side*(length*.5-.17)
            yp = y+.146
            b.rope([(x,y,z),(x,y,z-.209),(x,yp,z-.363),(x,yp,.473),
                    (x,yp-.163,.273)],.052,"copper",n=8,tint=.48)
            for q in self.level[:-1]:
                b.cyl((x,yp,q+.753),(x,yp,q+.836),.063,"iron",n=7)
                b.box((x,yp+.091,q+.79),(.049,.159,.042),"iron")

    def shop_gutter(self,length,half,y,z):
        """Rolled tin trough, folded joints and a downpipe strapped to the post."""
        b = self.b
        rng = self.rng("tinwork")
        x = -.246*length
        face = -self.w/2
        pipe = face-.199
        metal = (.488,.589,.602)
        def bed(t):
            return z+.004*abs(t-x)
        def section(t):
            return [(t,y+.089*cos(j*pi/10),bed(t)-.096*sin(j*pi/10)) for j in range(11)]
        pieces = (-half,-half*.776,x,-.829,.967,2.468,4.007,half)
        for a,c in zip(pieces,pieces[1:]):
            start,end = section(a),section(c)
            b.mesh(start+end,[(j,j+1,j+12,j+11) for j in range(10)],
                   "steel",tint=rng.uniform(.354,.529),smooth=True)
            for j in (0,10):
                b.cyl(start[j],end[j],.013,"steel",n=7,tint=metal)
            b.rope(start,.011,"iron",n=5)
            b.beam((a,y+.076,bed(a)-.027),(a,y+.213,bed(a)-.143),.031,.029,"iron")
        for a in (-half,half):
            b.face(section(a),"steel",tint=metal)
        h = bed(x)
        b.cyl((x,y,h-.208),(x,y,h-.066),.069,"steel",n=10,r2=.13,tint=metal)
        b.rope([(x,y,h-.184),(x,y,h-.297),(x,pipe,h-.497),(x,pipe,.534),
                (x,pipe-.051,.422),(x,pipe-.268,.282)],.061,"steel",n=10,tint=metal)
        b.cyl((x,pipe-.252,.292),(x,pipe-.274,.278),.065,"steel",n=10,tint=.393)
        b.cyl((x,pipe-.274,.278),(x,pipe-.275,.277),.052,"black",n=10)
        for h in (.579,2.228,3.922,5.084,6.819,8.373):
            b.cyl((x,pipe,h-.04),(x,pipe,h+.046),.074,"iron",n=9,tint=.626)
            b.box((x,pipe+.113,h),(.039,.208,.043),"iron")
            b.box((x,face-.046,h),(.197,.099,.106),"iron",bevel=.009)
        for j in range(4):
            stem = []
            n = rng.randint(32,75)
            for i in range(n):
                a = .233*i+1.13*j
                h = .079*i-.026
                dx = x+.109*cos(a)+(.134 if j%2 else -.098)*i/n
                dy = pipe-.093+.041*sin(i*.634)
                stem.append((dx,dy,h))
                if i and rng.random()<.907:
                    self.vine_leaf(dx,dy,h,(-1)**(i+j)*rng.uniform(.054,.139),rng)
            b.rope(stem,.009,"bark",n=5)

    def dormers(self, length, span, ridge, pitch, side):
        b = self.b
        r = self.rng(f"dormers/{side}")
        if span*pitch < 4.68 or r.random()<.283:
            return
        count = min(4,max(1,round(length/r.uniform(3.39,6.77))))
        grouped = self.kind in ("workshop","dryloft") and count>1 and r.random()<.646
        if grouped:
            count = max(1,count//2)
        offset = r.uniform(-.139,.139)*length/(count+.91)
        for j in range(count):
            x = (j+.5-count/2)*length/(count+.18) + r.uniform(-.096,.123) + offset
            y = -span*r.uniform(.335,.37)
            z = ridge+pitch*y-.023
            with b.transform(loc=(x,y,z)):
                if grouped:
                    self.shed(pitch,min(3.154,length/count-.978),r)
                else:
                    self.dormer(pitch,min(r.uniform(1.139,1.684),length/(count+.25)-.61),r)

    def shed(self,pitch,w,r):
        b=self.b
        height = r.uniform(.948,1.193)
        run = (height+.117)/(pitch*.73)
        depth = height+.117 + run*pitch*.27
        mat = self.wood
        b.box((0,0,.518*height),(w,.164,height),"plank",tint=.573)
        for k in (-1,1):
            x = k*w/2
            b.face([(x,0,0),(x,run,depth),(x,0,height)][::k],"plank",tint=.75)
            b.box((x,-.075,height*.492),(.141,.163,height+.08),mat,tint=.723)
        for j in range(-1,2):
            x=j*w/3.23
            self.panel(x,-.091,height*.499,w*.267,height*.766,"glass",.773)
            if self.lod:
                b.box((x,-.116,height*.51),(.053,.048,height*.837),mat,tint=.762)
                b.box((x,-.119,height*.556),(w*.268,.041,.056),mat,tint=.88)
        b.box((0,-.099,.059),(w+.246,.276,.123),mat,tint=.817)
        b.box((0,-.133,height+.012),(w+.215,.224,.149),mat,tint=.706)
        half=w/2+.154
        b.face([(-half,-.228,height+.076),(half,-.228,height+.076),
                (half,run+.127,depth),(-half,run+.127,depth)],self.roof_mat,tint=self.roof_tint)

    def dormer(self, pitch, w, r):
        b = self.b
        h = r.uniform(.948,1.261)
        rise = w*.397
        a = w/2
        b.face([(-a,0,0),(a,0,0),(a,0,h),(0,0,h+rise),(-a,0,h)],
               self.wall,tint=self.tint)
        self.panel(0,-.016,h/2,w*.682,h*.84,self.wood,.81)
        self.panel(0,-.027,h/2,w*.54,h*.739,"glass",.78)
        self.panel(0,-.042,h/2,.051,h*.759,self.frame,.75)
        b.box((0,-.041,h*.069),(w*.816,.169,.094),self.wood,tint=.7)
        for k in (-1,1):
            b.face([(k*a,0,0),(k*a,h/pitch+.147,h),(k*a,0,h)][::k],"plank",tint=.67)
            length = hypot(a+.112,rise+.103)
            tip = h+rise+.072
            end = h-.031
            far = tip/pitch+.17
            near = end/pitch+.17
            points = [(k*(a+.112),-.156,end),(k*(a+.112),near,end),
                      (0,far,tip),(0,-.156,tip)]
            coords = [(0,0),(near+.156,0),(far+.156,length),(0,length)]
            b.face(points[::k],self.roof_mat,tint=self.roof_tint,uv=coords[::k])
            b.beam((k*(a+.115),-.112,end-.043),(0,-.112,tip-.042),
                   .117,.11,self.wood,tint=.7)
            if self.lod:
                b.box((k*a,-.029,h/2),(.089,.119,h),self.wood,tint=.75)
                b.beam((k*(a+.081),-.141,end-.041),(k*(a+.081),near,end-.041),
                       .112,.111,self.wood,tint=.71)
        if self.lod:
            b.cyl((0,-.163,h+rise+.078),(0,(h+rise)/pitch,h+rise+.078),
                  .078,self.cap,n=7,tint=self.fired(.926))
            b.box((0,-.079,h*.57),(w*.582,.074,.043),self.frame,tint=.87)

    def chimney(self, base, top, r):
        b = self.b
        dx,dy = r.uniform(.548,.861),r.uniform(.553,.727)
        low = base-.652
        mat = r.choice(("brick","plaster","lime","flaking","ashlar"))
        b.box((0,0,(low+top)/2),(dx,dy,top-low),mat,tint=r.uniform(.68,1.03))
        b.box((0,0,top-.111),(dx+.155,dy+.155,.16),"stone",
              bevel=.019 if self.lod==2 else 0,tint=.78)
        b.box((0,0,top-.017),(dx+.219,dy+.219,.085),"brick",tint=.56)
        if self.lod:
            b.box((0,0,top-.336),(dx+.083,dy+.083,.079),"brick",tint=.64)
            b.box((0,0,top+.022),(dx-.058,dy-.081,.024),"char",tint=.31)
            for s in (-1,1):
                b.box((s*dx/2,0,top+.073),(.116,dy+.101,.137),"brick",tint=.76)
                b.box((0,s*dy/2,top+.073),(dx-.096,.11,.137),"brick",tint=.74)
        if r.random()<.536:
            count = 2 if dx>.678 else 1
            for i in range(count):
                x = (i-(count-1)/2)*.347
                b.cyl((x,0,top),(x,0,top+.378),.157,"clay",n=8,r2=.112,tint=.71)
                b.cyl((x,0,top+.312),(x,0,top+.395),.146,"clay",n=8,tint=.63)
                b.cyl((x,0,top+.38),(x,0,top+.399),.102,"black",n=8)
            return (count-1)*.1735, top+.398
        return 0, top+(.143 if self.lod else .053)
