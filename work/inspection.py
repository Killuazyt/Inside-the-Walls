"""Outer gate forecourts. Local y is distance into the town from the gate."""
from math import cos, sin, pi, tau, hypot, atan2, sqrt
from random import Random

import numpy as np

from kit import Batch, instance
from canal import grid_index, grid_mesh
from district import prop
from inner_life import InnerWorkshop
from photography import point_light
from urban import place_tree
import botany, dressing, inner_walls, streets, walls


COURT = '05  |  Customs  ·  外门查验'
GROUNDS = '05  |  Outer court  ·  门前驿道'
BED = -.031


def carriageway(end, shore, sina, check):
    """A shallow crown with worn lines at the 1.9 m track of the local carts."""
    rng = Random(813)
    reach = shore + 19
    nx, ny = 73, round(reach/.354)
    x, d = np.meshgrid(np.linspace(-4.92, 4.92, nx), np.linspace(.24, reach, ny))
    y = end + d
    u = x + .052*np.sin(d*.44 + x*.28)
    v = y + .049*np.cos(x*.82 + d*.116)
    texture, span = streets.disp('gravel')
    i = np.round(u*(texture.shape[1]/span)).astype(int) % texture.shape[1]
    j = np.round(v*(texture.shape[0]/span)).astype(int) % texture.shape[0]
    z = .018 - .00154*x*x + (texture[j, i]-.6)*.041
    z += .0062*np.sin(1.712*x + d*.57) + .0051*np.sin(.944*d - x*1.4)
    wear = 0
    for s in (-1, 1):
        centre = 1.693*s + .321*np.sin(.161*d+s) + .242*np.cos(.231*d-s)
        for track in (-.95, .95):
            offset = x - centre - track
            strength = .734 + .189*np.cos(.743*d-s) + .202*np.sin(1.721*d+track)
            width = .126 + .042*np.cos(.324*d-track+s)
            wear += np.exp(-(offset/width)**2)*strength
            wear += .48*np.exp(-((offset-.266*np.sin(d*.261))/.295)**2)
    z -= .0172*wear
    z -= np.maximum(0, d-reach+5)*.015
    z[:, [0,-1]] = -.04
    light = (.917 if sina else .735) - .31*wear
    light += .082*np.sin(.183*d + x*1.173)
    # Average at cell centres so shadows from the furrows meet both shoulders.
    value = sum(light[a:ny-1+a,b:nx-1+b] for a in (0,1) for b in (0,1))*.25
    tone = np.stack((value, value*.97, value*.919), axis=2)
    grid_mesh('Approach  •  Cart ruts and crown', GROUNDS, np.stack((x,y,z),axis=2),
              grid_index(nx,ny), np.stack((u,v),axis=2), 'gravel', tone=tone)
    b = Batch()
    for side in (-1, 1):
        station = 9.49
        while station < reach-6:
            length = rng.uniform(.703, 1.426)
            mid = station + length/2
            through = 17.4<mid<28.7 or check+1.4<mid<check+14.3 or shore-6<mid<shore+6
            level = -.019 if through else rng.uniform(.018, .036)
            x0 = side*4.93 + rng.uniform(-.012, .013)
            b.box((x0,mid,level-.091),(.261,length-.013,.182),'granite',
                  bevel=.016,tint=rng.uniform(.839,1.27))
            if not through and rng.random() < .156:
                drain = side*4.627
                b.box((drain,mid,-.025),(.321,.59,.041),'black')
                for k in range(8):
                    b.box((drain,mid-.252+k*.072,-.002),(.33,.024,.027),'iron')
            station += length
        # Rain collects in fragments of the trough, a few millimetres
        # above its lowest setts. Each patch intersects the road relief.
        for k in range(29):
            d0 = rng.uniform(9,reach-9)
            x0 = side*rng.uniform(3.815,4.558)
            half = rng.uniform(.071,.315)
            length = rng.uniform(.176,1.25)
            level = .018-.00154*x0*x0+rng.uniform(-.009,.001)
            ring = []
            for i in range(23):
                a = i*tau/23
                radius = .92+.114*sin(5*a)+rng.uniform(-.113,.134)
                ring.append((x0+half*radius*cos(a),d0+length*radius*sin(a),level))
            b.face(ring,'puddle')
    b.finish('Rills  •  Slotted drains and crossing stones', GROUNDS, (0,end,0))


def wheel_mark(b, path, rng, dry):
    """A splayed rut on the older apron, sampled along a Catmull-Rom spline."""
    pts = [np.array(p) for p in (path[:1] + path + path[-1:])]
    axis = []
    for a,p,q,r in zip(pts,pts[1:],pts[2:],pts[3:]):
        count = round(hypot(*(p-q))/.576)
        for j in range(count):
            t = j/count
            axis.append(p + .5*t*((q-a) + t*((2*a-5*p+4*q-r)+t*(3*p-3*q+r-a))))
    tangents = np.gradient(np.array(axis), axis=0)
    for s in (-1,1):
        verts = []
        light = rng.uniform(.645,.827) if dry else rng.uniform(.487,.711)
        for j, (centre, direction) in enumerate(zip(axis,tangents)):
            side = np.array((-direction[1],direction[0])) / hypot(*direction)
            half = rng.uniform(.141,.336) * (1+.196*sin(.691*j))
            level = -.026 + .0047*sin(.697*j)+.0018*cos(1.764*j)
            level -= max(0, 5-min(j,len(axis)-j))*.0028
            for u in (-1,-.42,0,.42,1):
                x,y = centre+side*(s*.952+u*half)
                verts.append((x,y,level-.012*abs(u)**3-.0027*(u==0)))
        faces = grid_index(5,len(axis)).tolist()
        b.mesh(verts,faces,'gravel' if dry else 'dirt',light,
               uvs=[(x,y) for x,y,z in verts],smooth=True)


def apron(end, check, sina):
    b = Batch()
    rng = Random(618)
    for side in (-1,1):
        routes = [
            [(4.4,21),(9,24),(18,31),(24,36),(36,39),(46,38),(62,30),(71,29)],
            [(4.6,check+13),(11,check+9),(19,51),(32,47),(52,51),(69,54)],
            [(4.8,check+16),(9,check+10),(9.9,check-4),(9.8,31),(6.1,23),(4.1,21.8)],
            [(13,52),(27,47),(39,44),(43,39),(44,32),(51,27),(68,24)],
            [(24,69),(23,57),(22,46),(23,37),(22,29),(17,22),(10,20),(4.2,18)],
        ]
        for i,path in enumerate(routes):
            offset = 0 if side>0 else -1.23
            adjusted = [(side*x,y+offset+rng.uniform(-.9,.92)) for x,y in path]
            wheel_mark(b,adjusted,rng,sina and i!=2)
            if not sina and i in (0,1,3):
                wheel_mark(b,[(x+rng.uniform(-.34,.29),y+.17) for x,y in adjusted],rng,True)
    b.finish('Circulation  •  Turning marks in the forecourt',GROUNDS,(0,end,0))
    b = Batch()
    for _ in range(209):
        side = rng.choice((-1,1))
        x0 = side*rng.choice((5.284,7.157,13.52,rng.uniform(14,60)))
        y0 = rng.uniform(18,check+21)
        for j in range(rng.randint(3,8)):
            x = rng.gauss(x0,.293)
            y = rng.gauss(y0,.514)
            if abs(x)<5.103:
                continue
            a = rng.uniform(0,tau)
            length = rng.uniform(.066,.237)
            if j==0:
                b.ball((x,y,BED+.004),(.036,.05,.023),'stone',n=5,rings=3,
                       rot=a,tint=rng.uniform(.43,.971))
            elif sina or j%3:
                colour = rng.choice(((.89,.73,.52),(.57,.339,.118),(.49,.363,.29)))
                botany.foliate(b,(x,y,BED+.005),a,.089,length,length*.263,.018,'straw',colour)
            else:
                b.beam((x,y,BED+.004),(x+length*cos(a),y+length*sin(a),BED+.013),
                       .008,.005,'straw',tint=.832)
    b.finish('Footfall  •  Leaves and broken straw', GROUNDS, (0,end,0))


def turf(end, check, sina):
    """Root beds in the paving. Short setbacks keep the flanks accessible."""
    b = Batch()
    rng = Random(126)
    for sign in (-1,1):
        plots = [
            (53,17.3,23,6.1,3),
            (61.6,41.6,6.4,19,2),
            (39.6,check+19.6,26,7.58,3),
            (17.4,25.7 if not sina else 23.6,5.6,5.92,1),
            (14.7,check+15.9,5.76,7.37,1),
        ]
        for i,(cx,cy,width,depth,count) in enumerate(plots):
            cx *= sign
            if not sina and sign<0:
                cy -= (1.3, 1.9, -1.8, 2.3, .6)[i]
            radius = min(width,depth)*.377
            loop = []
            for j,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
                for k in range(6):
                    a = (j+k/5)*pi/2
                    r = radius if sina else radius*rng.uniform(.86,1.119)
                    loop.append((cx+sx*(width/2-radius)+r*cos(a),
                                 cy+sy*(depth/2-radius)+r*sin(a)))
            base = .123 if sina else .051
            centre = [(cx,cy,base+.136)]
            for j,(x,y) in enumerate(loop):
                u,v = loop[(j+1)%len(loop)]
                b.face([(x,y,base),(u,v,base),*centre],'grass',.83)
                size = hypot(x-u,y-v)
                if sina:
                    parts = max(1,round(size/1.38))
                    for k in range(parts):
                        t = (k+.5)/parts
                        b.box((x+t*(u-x),y+t*(v-y),.044), (size/parts+.006,.224,.266),
                              'sandstone', rot=atan2(v-y,u-x),bevel=.019,tint=rng.uniform(.91,1.18))
                else:
                    b.face([(cx+1.07*(x-cx),cy+1.133*(y-cy),-.056),
                            (cx+1.07*(u-cx),cy+1.133*(v-cy),-.056),
                            (u,v,base),(x,y,base)],'soil',.817)
                if j%2==1 or size>2:
                    for k in range(max(1,round(size*.931))):
                        t = rng.random()
                        xx = x+t*(u-x)
                        yy = y+t*(v-y)
                        z = base-.021
                        instance(botany.meadow(rng.randrange(7)),'Sedge  •  Verge',GROUNDS,
                                 (xx,end+yy,z),rng.uniform(0,tau),rng.uniform(.74,1.57))
            for j in range(count):
                u = (j+.5)/count-.5
                xx = cx + (u*width if width>depth else 0)
                yy = cy + (u*depth if depth>width else 0)
                if not sina:
                    xx += rng.uniform(-.62,.786)
                    yy += rng.uniform(-.67,.534)
                h = rng.uniform(9.23,11.52) if sina else rng.uniform(6.84,12.53)
                if i==3:
                    h *= .82
                place_tree(xx,end+yy,h,rng.randrange(23,370),1,GROUNDS,z=base-.121)
                for k in range(rng.randint(2,4)):
                    x = xx+rng.uniform(-1.517,1.483)
                    y = yy+rng.uniform(-1.391,1.284)
                    instance(botany.coppice(k%2,sina),'Hawthorn  •  Low scrub',GROUNDS,
                             (x,end+y,base+.019),rng.uniform(0,tau),rng.uniform(.53,1.28))
    b.finish('Court gardens  •  Roots and kerbs',GROUNDS,(0,end,0))


def pavilion(sina):
    """Three clear working bays, with independent roof trusses and eaves."""
    w = InnerWorkshop(520)
    b = w.b
    supports = (-4.8,-1.6,1.6,4.8)
    if sina:
        for x in supports:
            for y in (-2.16,2.16):
                inner_walls.order(b,x,y,0,3.966,.203)
        for z,dx,dy,h,mat in ((3.984,10.31,5.019,.193,'stone'),
                              (4.153,10.17,4.946,.191,'sandstone'),
                              (4.281,10.294,5.07,.096,'brass'),
                              (4.409,10.774,5.462,.193,'stone')):
            b.box((0,0,z),(dx,dy,h),mat,bevel=.026)
        for k in (-1,1):
            with b.transform(scale=(k,1,1)):
                for j in range(19):
                    b.box((5.158,(j-9)*.263,4.216),(.184,.122,.186),'stone')
                b.face([(5.52,-2.86,4.499),(5.52,2.86,4.499),(2.66,0,5.992)],
                       'copper',tint=.811)
                for j in range(-4,5):
                    b.beam((5.52,.546*j,4.499),(2.66,0,5.992),.044,.047,'copper')
            with b.transform(scale=(1,k,1)):
                for j in range(39):
                    b.box(((j-19)*.263,2.513,4.216),(.122,.184,.186),'stone')
                b.face([(-5.52,-2.86,4.499),(5.52,-2.86,4.499),
                        (2.66,0,5.992),(-2.66,0,5.992)],'copper',tint=.851)
                for j in range(-10,11):
                    x = j*.552
                    r = min(1,(5.52-abs(x))/2.86)
                    b.beam((x,-2.86,4.499),(x,-2.86+2.86*r,4.499+1.493*r),
                           .041,.049,'copper',tint=1.088)
                for side in (-1,1):
                    b.cyl((5.52*side,-2.86,4.499),(2.66*side,0,5.992),.063,'copper',9)
                b.cyl((-5.566,-2.86,4.479),(5.566,-2.86,4.479),.086,'copper',9)
                b.cyl((k*2.66,0,5.962),(k*2.66,0,6.648),.138,'copper',10,r2=.024)
                b.ball((k*2.66,0,6.314),.143,'gold',10,6)
                b.box((0,-2.576,4.12),(.917,.147,.823),'stone',bevel=.046)
                inner_walls.rosette(b,(0,-2.643,4.12),.329)
        b.cyl((-2.682,0,5.995),(2.682,0,5.995),.078,'copper',10)
    else:
        for x in supports:
            b.box((x,0,3.449),(.206,4.981,.235),'timber',bevel=.017)
            for side in (-1,1):
                y = 2.16*side
                b.box((x,y,1.742),(.214,.227,3.482),'wood',bevel=.017,tint=.661)
                b.box((x,y,.194),(.374,.379,.458),'granite',bevel=.024)
                b.box((x,y,.437),(.291,.285,.137),'iron',bevel=.013)
                b.beam((x,y,2.444),(x,.597*y,3.381),.131,.158,'wood',bevel=.012)
                for s in (-1,1):
                    if abs(x+s)>4.81:
                        continue
                    b.beam((x,y,2.553),(x+s*.972,y,3.263),.161,.135,'timber',bevel=.012)
                    b.cyl((x+s*.131,y,2.672),(x+s*.131,y+side*.119,2.672),
                          .031,'iron',n=7)
        with b.transform(rot=pi/2):
            walls.cabin_roof(b,4.86,10.14,3.667,2.053)
        for side in (-1,1):
            y = side*2.16
            b.box((0,y,3.277),(10.41,.231,.237),'timber',bevel=.018)
            with b.transform(scale=(side,1,1)):
                b.box((5.091,0,3.665),(.191,5.33,.214),'timber',bevel=.014)
                b.box((5.125,0,4.571),(.144,.216,1.989),'timber',bevel=.015)
                b.cyl((5.151,0,4.51),(5.256,0,4.51),.399,'wood',12)
                b.cyl((5.251,0,4.51),(5.274,0,4.51),.343,'black',12)
                for k in (-1,1):
                    b.beam((5.131,k*2.45,3.618),(5.131,0,5.584),.176,.197,'wood')
                    b.beam((5.117,k*1.349,3.666),(5.117,k*.643,4.994),.134,.149,'timber')
                for j in range(-2,3):
                    half = sqrt(.346**2-(j*.115)**2)
                    b.box((5.283,j*.115,4.51),(.021,.042,2*half),'wood',bevel=.004)
        b.box((0,0,3.59),(10.216,4.91,.079),'plank',tint=.673)
    for x in (-3.2,3.2):
        head = 3.923 if sina else 3.166
        b.cyl((x,-2.16,head),(x,-2.16,2.998),.014,'iron',n=7)
        w.lantern((x,-2.16,2.935),.612)
    for side in (-1,1):
        y = 2.16*side
        z = 4.489 if sina else 3.569
        x = 5.154 if sina else 5.102
        b.rope([(x,y*1.292,z),(x,y*1.271,z-.227),(4.957,y,z-.658),
                (4.957,y,.392),(5.128,y,.236),(5.176,y,.193)],.082,'copper',n=9)
        for h in (.612,2.453):
            b.cyl((4.957,y,h),(4.957,y,h+.045),.093,'iron',9)
    inner_walls.stone_tone(b,sina)
    return b.data('Customs  •  Copper portico' if sina else 'Customs  •  Oak trusses')


def shelter_screen(sina):
    """Windbreak behind the inspection desk. The other bays are pass-through."""
    b = Batch()
    wall = 'ashlar' if sina else 'brick'
    joinery = 'lacquer' if sina else 'shutter'
    cap = 3.917 if sina else 3.279
    for x in (-3.2,0,3.2):
        b.box((x,2.16,.551),(3.091,.229,1.126),wall)
        b.box((x,2.16,1.147),(3.094,.321,.123),'stone',bevel=.021)
        b.box((x,2.16,(2.865+cap)/2),(3.087,.219,cap-2.865),'plaster' if sina else 'ochre')
        for sign in (-1,1):
            y = 2.16+sign*.106
            for z in (1.254,2.811):
                b.box((x,y,z),(3.071,.117,.12),joinery,bevel=.01)
            if sina:
                for j in range(-4,5):
                    b.box((x+j*.307,y,2.031),(.054,.063,1.491),joinery,bevel=.007)
                for z in (1.777,2.285):
                    b.box((x,y,z),(3.044,.059,.039),joinery)
            else:
                for j in range(2):
                    with b.transform((x+(-1 if j else 1)*.925,y,2.037)):
                        for k in range(6):
                            b.box(((k-2.5)*.175,0,0),(.171,.063,1.462),joinery,
                                  tint=.742+.212*cos(j+k+x))
                        for z in (-.502,.502):
                            b.box((0,.049*sign,z),(1.061,.067,.099),'timber')
                        b.beam((-.47,.053*sign,-.51),(.47,.053*sign,.51),.065,.078,'timber')
        if sina:
            b.box((x,2.16,2.015),(3.048,.021,1.537),'glass')
    return b.data('Customs  •  Shuttered screen')


def weighhouse(sina):
    """A used brass beam balance, stamped documents and a box of nested weights."""
    w = InnerWorkshop(1371)
    b = w.b
    w.trestle((0,0,-.014),2.413,.956,.923,finish='wood' if sina else 'oak')
    w.chair((.417,.919,0),rot=pi-.274)
    b.cyl((-1.069,-.075,3.904 if sina else 3.212),(-1.069,-.075,2.003),
          .012,'iron',n=7)
    w.lantern((-1.069,-.075,1.955),.474)
    with b.transform((-.382,.023,.911),.042):
        b.box((0,0,.039), (1.151,.561,.078),'timber',bevel=.017)
        b.box((0,0,.082), (1.166,.579,.017),'brass',bevel=.005,tint=.617)
        b.cyl((0,0,.082),(0,0,.207),.116,'brass',42,r2=.062,smooth=True)
        for level,rise,r0,r1 in ((.091,.015,.118,.12),(.106,.009,.12,.111),(.192,.018,.079,.068),(.209,.006,.068,.048)):
            b.cyl((0,0,level),(0,0,level+rise),r0,'brass',42,r2=r1,tint=.771,smooth=True)
        b.cyl((0,0,.186),(0,0,.832),.037,'brass',32,r2=.024,smooth=True)
        for z in (.269,.514,.72,.829):
            b.cyl((0,0,z),(0,0,z+.026),.049,'gold',n=32,smooth=True)
        b.cyl((0,-.061,.838),(0,.073,.838),.041,'iron',12)
        b.beam((0,-.057,.836),(.013,-.057,1.077),.011,.006,'iron')
        b.ball((0,0,.838),.053,'gold',10,6)
        b.beam((-.411,0,.862),(.411,0,.814),.042,.026,'brass',bevel=.005)
        for sign in (-1,1):
            x = .408*sign
            level = .838-.024*sign
            pan = level-.493
            b.ball((x,0,level),.038,'brass',9,5)
            b.cyl((x,0,pan-.077),(x,0,pan),.076,'brass',48,r2=.182,caps=False,smooth=True)
            b.cyl((x,0,pan-.085),(x,0,pan-.072),.079,'brass',48,smooth=True)
            b.rope([(x+.182*cos(j*tau/48),.182*sin(j*tau/48),pan)
                    for j in range(49)],.006,'gold',8)
            for j in range(3):
                a = .621+j*tau/3
                b.cyl((x,0,level-.017),(x+.182*cos(a),.182*sin(a),pan),.0047,'brass',5)
            if sign>0:
                b.cyl((x,0,pan-.071),(x,0,pan+.017),.072,'iron',n=12,r2=.061)
                b.cyl((x,0,pan+.017),(x,0,pan+.046),.031,'brass',n=12)
            else:
                for j in range(9):
                    xx = x+.036*cos(j*2.4)
                    yy = .036*sin(j*2.4)
                    b.cyl((xx,yy,pan-.071+.007*j),(xx,yy,pan-.064+.007*j),
                          .035,'gold' if j%3 else 'brass',n=14)
    with b.transform((.559,-.067,.912),-.139):
        b.box((0,0,.029),(.586,.447,.059),'leather',bevel=.014)
        for j in range(6):
            b.box((.002*j,0,.061+.002*j),(.531,.393,.002),'foil',rot=.005*j,tint=.743)
        with b.transform(rot=.025):
            for x in (-.218,-.153,.103,.208):
                b.box((x,0,.0723),(.00071,.281,.0004),'russet',tint=.824)
            for j in range(11):
                y = -.124+.025*j
                b.box((0,y-.009,.0723),(.457,.00069,.0004),'russet',tint=.876)
                for start,count in ((-.204,3),(-.141,w.r.randrange(9,15)),(.137,4)):
                    if start>0 and j<2:continue
                    x = start
                    for _ in range(count):
                        length = w.r.uniform(.003,.014)
                        dy = w.r.uniform(-.0015,.0015)
                        b.box((x,y+dy,.0728),(length,.0024,.00048),'char',rot=w.r.uniform(-.46,.49))
                        if w.r.random()<.67:
                            b.box((x+.003,y+.0023,.0728),(.0016,.009,.00048),
                                  'char',rot=w.r.uniform(-.37,.263))
                        x += length+w.r.uniform(.002,.006)
            b.cyl((.181,-.118,.073),(.181,-.118,.08),.032,'russet',n=11)
            b.cyl((.181,-.118,.08),(.181,-.118,.082),.022,'russet',n=15,tint=.664)
    for i in range(4):
        x = .251+i*.117
        r = .029+i*.006
        b.cyl((x,.274,.912),(x,.274,.912+2.13*r),r,'brass',11,r2=.9*r)
        b.ball((x,.274,.912+2.48*r),r*.484,'iron',8,4)
    w.pottery((.973,.232,.911),.141,.074,.26,'cup','ceramic')
    b.cyl((.985,.221,.943),(1.092,.247,1.309),.007,'oak',7)
    b.ball((1.079,.244,1.274),(.018,.027,.116),'canvas',8,5,rot=(0,.292,0))
    w.bolt((-.387,-.355,.951),1.037,.041,'canvas',(0,pi/2,0))
    return b.data('Customs  •  Weighing bench and receipts')


def baggage(sina):
    w = InnerWorkshop(321)
    b = w.b
    if sina:
        for sign in (-1,1):
            b.box((sign*.973,0,.221),(.138,.477,.481),'stone',bevel=.022)
        for j in range(3):
            b.box((0,.178*(j-1),.472),(2.591,.169,.077),'wood',bevel=.009,tint=.738)
        w.luggage((-.737,.009,.511),-.068,1.15)
        w.luggage((.812,-.54,0),.132,1.07)
        w.luggage((.806,-.522,.417),.021,.868)
        w.textiles((-.011,.07,.514),.515,.349,.091,'green',-.113)
    else:
        w.sack((-.704,.15,0),.849,.266,.17,stripe='red')
        w.box_crate((.16,.07,0),.835,.639,.568,.043,sealed=True)
        w.tackle_box((.148,.067,.562),(.697,.441,.316),-.139)
        w.coil((.118,.061,.884),.166)
        w.cask((.933,-.214,0),.892,.349,.16,True,True)
    return b.data('Customs  •  Baggage and seating')


def barrier(sina):
    """Paired lifting arms. Each boom would reach almost to the road centre."""
    b = Batch()
    colour = 'lacquer' if sina else 'russet'
    metal = 'brass' if sina else 'iron'
    for side in (-1,1):
        with b.transform((side*5.527,0,0),scale=(side,1,1)):
            b.box((0,0,.031),(.762,1.123,.191),'granite',bevel=.031)
            for sign in (-1,1):
                y = sign*.336
                b.box((0,y,.826),(.224,.196,1.51),'timber',bevel=.014)
                b.box((0,y,.224),(.277,.258,.298),metal,bevel=.021)
                b.box((0,y,1.422),(.252,.224,.341),colour,bevel=.017)
                b.cyl((0,y,1.578),(0,y,1.689),.177,metal,n=4,r2=.049)
                b.ball((0,y,1.694),.069,metal,9,5)
                b.beam((0,y,.946),(.636,y,.123),.121,.144,'wood',bevel=.008)
                b.box((.349,y,.079),(.871,.19,.146),'timber',bevel=.01)
                b.cyl((0,.389*sign,1.325),(0,.467*sign,1.325),.087,metal,n=9)
            b.cyl((0,-.498,1.325),(0,.498,1.325),.048,'steel',n=12)
            # The tail iron runs down between the cheeks, above the sill.
            tilt = -.131 if side>0 else -.078
            with b.transform((0,0,1.325),(0,tilt,0)):
                b.box((0,0,2.167),(.123,.146,6.37),'wood',bevel=.009)
                for j in range(11):
                    b.box((0,0,.367+j*.469),(.151,.156,.465),
                          'paint' if j%2 else colour,bevel=.007,tint=.951 if sina else .679)
                b.box((0,0,-.238),(.202,.197,1.138),'iron',bevel=.014)
                for j in range(4):
                    b.box((0,0,-.941+j*.133),(.336,.384,.127),'iron',bevel=.013,tint=.83+.14*j)
                for z in (-.471,.271,1.532,3.439,5.308):
                    b.box((0,0,z),(.214 if z<.31 else .181,.209,.076),metal,bevel=.006)
                    b.cyl((0,-.128,z),(0,.128,z),.022,'steel',7)
                b.cyl((0,0,5.346),(0,0,5.479),.12,metal,8,r2=.039)
                b.ball((0,0,5.466),.061,'gold' if sina else 'steel',8,5)
            b.rope([(.107,0,.438),(.339,.049,.323),(.52,.219,.452),(.62,.267,.251)],
                   .018,'rope',n=6)
    return b.data('Customs  •  Counterweighted gates')


def hurdle(sina):
    b = Batch()
    for x in (-1.14,1.14):
        for side in (-1,1):
            xx = x+.056*side
            b.beam((xx,side*.398,.014),(xx,-side*.105,1.014),.098,.102,
                   'wood',bevel=.009,tint=.747)
            b.box((x,side*.386,.046),(.283,.14,.091),'timber',bevel=.008)
        b.cyl((x-.166,0,.798),(x+.166,0,.798),.047,'iron',n=8)
    b.box((0,0,1.06),(3.24,.135,.176),'timber',bevel=.009)
    b.box((0,.216,.411),(2.46,.068,.089),'wood',bevel=.007)
    for side in (-1,1):
        for j in range(7):
            x = (j-3)*.445
            paint = 'lacquer' if sina else 'russet'
            b.box((x,.073*side,1.063),(.443,.021,.152),'paint' if j%2 else paint,tint=.74)
            for s in (-1,1):
                b.cyl((x+.17*s,.081*side,1.069),(x+.17*s,.092*side,1.069),.015,'iron',6)
    return b.data('Customs  •  Movable hurdles')


def boundary(sina):
    """A hitching rail at the freight yards, or cast bollards at the coach bays."""
    b = Batch()
    for j in range(5):
        x = (j-2)*2.36
        if sina:
            b.cyl((x,0,-.039),(x,0,.269),.183,'stone',10,r2=.149)
            b.cyl((x,0,.214),(x,0,1.042),.093,'iron',10,r2=.073)
            for z in (.248,.878):
                b.cyl((x,0,z),(x,0,z+.049),.098,'brass',10)
            b.ball((x,0,1.014),.115,'brass',9,6)
            if j<4:
                b.rope([(x+2.36*k/12,0,.887-.306*sin(k*pi/12))
                        for k in range(13)],.021,'iron',n=6)
        else:
            b.box((x,0,.683),(.177,.184,1.414),'timber',bevel=.014)
            b.box((x,0,.084),(.317,.311,.229),'granite',bevel=.023)
            b.box((x,0,1.358),(.201,.209,.083),'iron',bevel=.008)
            for z in (.431,1.041):
                b.cyl((x,-.151,z),(x,.117,z),.028,'iron',n=7)
            if j%2:
                b.cyl((x,0,1.279),(x,-.178,1.279),.031,'iron',n=8)
                b.rope([(x+.113*cos(k*tau/14),-.171,1.169+.113*sin(k*tau/14))
                        for k in range(15)],.015,'iron',n=6)
    if not sina:
        for z in (.429,1.041):
            b.box((0,-.104,z),(9.677,.073,.173),'wood',bevel=.009)
    return b.data('Customs  •  Chains' if sina else 'Customs  •  Hitching rail')


def stations(end, check, sina):
    roof = pavilion(sina)
    window = shelter_screen(sina)
    balance = weighhouse(sina)
    luggage = baggage(sina)
    eastern = (10.427,check-7.614,-pi/2)
    western = (-12.75 if sina else -15.91,check-7.614 if sina else check-10.36,pi/2)
    sites = [eastern,western,(34.24,27.8,pi if sina else pi-.121),
             (-39.81,27.9,pi if sina else pi+.152)]
    if not sina:
        sites.append((-27.73,26.049,pi+.152))
    for i,(x,d,a) in enumerate(sites):
        scale = 1. if i<2 else 1.183 if i==2 else .987
        def fit(data,label,u=0,v=0):
            here = (x+scale*(u*cos(a)-v*sin(a)),end+d+scale*(u*sin(a)+v*cos(a)),BED)
            return instance(data,label,COURT,here,a,scale)
        fit(roof,'Coach station' if sina else 'Freight station')
        if i in (0,2,3):
            fit(window,'Leeward screen')
        if i==0 or (sina and i==1):
            fit(balance,'Toll  •  Beam balance',0,-2.083)
            lamp = (x-1.069*cos(a)+2.158*sin(a),end+d-1.069*sin(a)-2.158*cos(a),1.669)
            source=point_light('Toll  •  Weighing lamp',24.8,(1,.478,.181),lamp,.067,COURT)
            source.visible_transmission=False
        fit(luggage,'Laid aside  •  Baggage',3.206,-1.138)
        if i in (1,2,3):
            fit(luggage,'Awaiting collection',-3.277,.453)


def cargo(end,check,sina):
    from inner_dress import put
    rng = Random(184)
    first = 'carriage' if sina else 'freight'
    carts = [
        (first,-7.493,check-4.32,3.034),
        (first,7.693,check+6.77,-.064),
        ('wagon',-7.416,27.36,.116),
        ('cart',23.44,33.73,-1.136),
        (first,34.153,34.18,1.656),
        ('wagon',-38.18,33.29,-1.487),
        ('cart',-21.63,38.17,2.968),
        ('cart',-43.36,53.82,.144),
        ('wagon',45.771,53.19,1.989),
        ('cart',-32.863,check+26.91,1.631),
    ]
    if not sina:
        carts.extend([('freight',-31.69,31.74,2.91),('freight',37.26,57.33,1.586),
                      ('wagon',-52.11,30.31,-2.91),('cart',16.26,50.58,.852)])
    loads = [('barrels',7.413,check-3.718,.72),('baskets',8.937,check-3.871,-.032),
             ('crates',7.671,check+4.244,.067),('baskets',9.362,check+6.541,-.417),
             ('crates',-7.046,check-1.533,.183),('barrels',-7.729,25.197,.483),
             ('barrels',-37.232,30.797,-.03),('crates',-42.546,32.27,.022),
             ('crates',39.021,33.94,.147),('barrels',37.16,33.566,-.113),
             ('baskets',32.203,31.771,.246),('crates',25.63,31.403,-.13),
             ('barrels',-24.157,38.274,.233),('crates',-44.669,51.943,.179),
             ('crates',-33.437,check+28.611,.172),('baskets',47.031,55.314,.586)]
    if sina:
        loads.extend([('baskets',-10.966,check-2.122,.224),
                      ('crates',-9.519,check-3.827,.103),
                      ('baskets',-41.215,53.937,.598)])
    else:
        loads.extend([('stores',-11.021,check-5.731,1.686),
                      ('stores',-16.211,check-10.114,1.574),
                      ('stores',14.988,check-7.818,-1.607),
                      ('stores',34.163,27.653,3.012),
                      ('stores',-27.764,26.004,3.267),
                      ('stores',-52.62,33.298,-.069),
                      ('stores',34.606,60.51,-.142),
                      ('stores',-46.97,54.511,-.03)])
    for kind,x,d,a in carts+loads:
        fn = put if kind in ('carriage','freight','stores') else prop
        fn(kind,x,end+d,a,z=BED,col=COURT,tint=rng.uniform(.714,.986))


def control_points(end,check,sina):
    from inner_dress import put
    instance(barrier(sina),'Lift gates  •  Open',COURT,(0,end+check,BED))
    curb = hurdle(sina)
    rail = boundary(sina)
    for s in (-1,1):
        for x,d,a in ((7.582,check+.826,.169),(11.16,check+1.643,.264),
                      (16.499,18.866,-.079),(20.418,19.6,.164),
                      (51.628,40.219,1.471)):
            instance(curb,'Checkpoint  •  Movable barrier',COURT,(s*x,end+d,BED),s*a)
        for x,d,a in ((5.561,34.137,pi/2),(5.619,check+11.433,pi/2),
                      (29.5,55.11,.147),(48.81,46.672,1.517),
                      (55.817,20.817,0)):
            instance(rail,'Rail  •  Court edge',COURT,(s*x,end+d,BED),s*a)
        for x,d in ((6.018,20.616),(5.589,check-3.515),(5.696,check+18.053),
                    (26.514,29.257),(44.445,48.774),(25.132,63.791)):
            put('boulevard',s*x,end+d,z=BED,col=COURT,size=.929 if sina else .785)
        b = Batch()
        dressing.banner(b,(0,0,0),6.927,581+s,sina)
        if sina:
            b.mats = {'blue' if key=='red' else key:value for key,value in b.mats.items()}
        flag = b.data('Customs  •  Embroidered standard')
        for x,d,scale in ((9.556,check+2.49,1.06),(39.021,48.529,.913),
                          (23.724,23.463,.887)):
            instance(flag,'Wind flag  •  Inspection',dressing.FLAGS,(s*x,end+d,BED),0,scale)


def build(plan):
    sina = plan['site']['ring']=='Sina'
    end = plan['end']
    shore = plan['shore']-end
    check = 50.84 if sina else 47.52
    carriageway(end,shore,sina,check)
    apron(end,check,sina)
    turf(end,check,sina)
    stations(end,check,sina)
    control_points(end,check,sina)
    cargo(end,check,sina)

def shots(name):
    rose=name=='Trost'
    end=-1171 if rose else -1518
    check=47.52 if rose else 50.84
    head=77 if rose else 85
    def loc(x,d,z):return (x,end+d,z)
    return {
        '25  |  Checkpoint  ·  候检站':(loc(26.044,49.965,2.773),loc(-.832,15.037,6.34),26,26.37,7.1,.049),
        '26  |  Customs  ·  外门车道':(loc(-1.706,check+16.006,1.615),loc(1.31,9.4,5.513),32,22,7.1,.053),
        '27  |  The far gate  ·  外门':(loc(1.32,head+5.9,3.016),loc(-.593,5.347,16.7),21.52 if rose else 22.7,56,7.1,.056),
        '28  |  Scales  ·  台秤':(loc(6.17,check-5.931,1.824),loc(8.385,check-7.438,1.339),32,2.61,4.2,.006),
        '29  |  Stand  ·  车马场':(loc(2.734,check+11.63,2.086),loc(7.475,check+6.17,1.27),31,7.11,6.3,.022)
    }
