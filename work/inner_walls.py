"""The districts of Trost and Stohess. The inland gate is local (0, 0, 0).

The district footprints follow rings.sites. Both draw on the same curtain
profile, lift and rail cars as Shiganshina. Their two gate complexes are
individual designs for the garrison and military police respectively.
"""
from math import pi, tau, sin, cos, sqrt, atan2, hypot
from random import Random
from kit import Batch, instance, group
from life import Workshop
import walls

ROAD = (0., 8.73, 4.68, -.128)
CANAL = (-17., 4.6, 5.57, -4.9)
GATE_FACE = -9.18
INLAND = (-26.25, 9.25)


def stone_tone(b, sina):
    """Keep the common scale of the cladding and shift the local stone colours."""
    colours = {
        'wall': (1.096, 1.176, 1.257) if sina else (.93, .961, .988),
        'stone': (1.29, 1.386, 1.452) if sina else (1.047, 1.089, 1.116),
        'sandstone': (1.038, 1.243, 1.566) if sina else (.939, .965, 1.038),
        'ashlar': (1.153, 1.213, 1.333) if sina else (.78, .79, .81),
        'vault': (1.193, 1.412, 1.666) if sina else (.919, 1.044, 1.122),
    }
    indices = {b.mats[k]: mul for k, mul in colours.items() if k in b.mats}
    for key, index in b.mats.items():
        if getattr(key,'name','').startswith('Fortification •'):
            indices[index] = colours['wall']
    for i, slot in enumerate(b.slots):
        if slot in indices:
            a, g, c = b.tints[i]
            r, s, t = indices[slot]
            b.tints[i] = (a*r, g*s, c*t)


def rail_bed(b, length, radius, full, turn=None):
    """Mitre cross ties and track to the enclosing chord. Gauge is 1.44 m."""
    start = len(b.verts)
    if full:
        walls.rails(b, length, 424, turn=turn)
    else:
        n = round(length/.68)
        for sign in (-1, 1):
            y = sign*2.43
            for i in range(n):
                x = length*((i+.5)/n-.5)
                b.box((x,y,50.046),(.197,1.98,.118),'timber',tint=.831+.14*cos(i*11))
            for offset in (-.72,.72):
                b.box((0,y+offset,50.205),(length,.107,.208),'iron')
    if radius:
        for p in b.verts[start:]:
            # Only the chord ends need mitres. A table has a circular bed in
            # the local tangent, with the same clearance on all four rails.
            if turn is None or abs(p.x)>3.:
                p.x *= 1-p.y/radius


def curtain(site, group_name, sina):
    """Join the inner arc to the two straight returns and the outer semicircle."""
    r = site['r']*1000
    d = site['d']*1000
    R = site['R']*1000
    n = round((pi*r/20-1)/2)*2+1
    turn = pi/n
    chord = 2*r*sin(turn*.5)
    apothem = r*cos(turn*.5)
    arc_y = -d-r
    col = group(group_name)
    b = Batch()
    walls.pier(b,187,True)
    stone_tone(b,sina)
    rib = b.data(site['ring']+' • buttress and walkway')
    cache = {}
    gun = walls.cannon()
    lift = walls.lift_frame()
    shed = signal_house() if not sina else None
    load = powder_cart() if not sina else None
    bearings = transfer_table() if not sina else None
    skin = walls.weathered_skin()
    rng = Random(int(r))

    def run(points, kind, side, radius=0):
        for j, ((x0,y0),(x1,y1)) in enumerate(zip(points,points[1:])):
            x,y = (x0+x1)*.5,(y0+y1)*.5
            if side < 0:
                x0,y0,x1,y1 = x1,y1,x0,y0
            a = atan2(y1-y0,x1-x0)
            length = hypot(x1-x0,y1-y0)
            full = kind != 'return' and j < (6 if sina else 11)
            table = not sina and kind!='return' and j in (1,3,8)
            key = (radius, full, rng.randrange(3 if full else 5), table)
            if key not in cache:
                b = Batch()
                walls.curtain(b,20,423+13*key[2],full,skin)
                cut=tuple((.326+k*1.344)*20/length for k in (-1,1)) if table else None
                rail_bed(b,20,radius,full,cut)
                stone_tone(b,sina)
                cache[key] = b.data(site['ring']+' • wall and parallel tracks')
            instance(cache[key],kind+' • 20 m bay',col,(x,y,0),a,(length/20,1,1))
            # A pier belongs to the far end of each chord, away from the gate.
            px,py = points[j+1]
            instance(rib,kind+' • pier',col,(px,py,0),a)

            # Local -Y faces the open plain on both curved walls. Timber
            # lifts face the enclosed streets. Keep all equipment on the track.
            def place(mesh, label, u, v, angle=0):
                pos = (x+u*cos(a)-v*sin(a),y+v*cos(a)+u*sin(a),50.)
                return instance(mesh,kind+' • '+label,col,pos,a+angle)
            if kind == 'return':
                if not sina and j in (2,9,15):
                    place(gun,'watch piece',rng.uniform(-2,3),-2.43)
                continue
            outer = kind == 'outer'
            if sina:
                if j in (0,4,15) and (outer or j != 15):
                    place(gun,'watch piece',rng.uniform(-2.9,2.9),-2.43)
                if j == 2 and side == (1 if outer else -1):
                    place(lift,'inspection hoist',0.,0.,pi if outer else 0)
                continue
            if j in (0,1,2,3,5,6,8,9,10,14,18,24,36,48,60):
                place(gun,'battery',rng.uniform(-4.37,-3.48 if j in (1,3,8) else -1.8),-2.43)
                if j in (0,2,3,5,6,8):
                    place(gun,'battery',rng.uniform(3.84 if j in (3,8) else 2,6),-2.43)
            if j in (0,2,4,6,10):
                place(load,'shot wagon',rng.uniform(-5,-1 if j==4 else 3),2.43,pi if side<0 else 0)
            if j in (1,7) and (outer or j == 7):
                place(shed,'signal station',2.85,0.,pi if not outer else 0)
            if j in (4,11) or (j==1 and not outer):
                place(lift,'stores hoist',4.43,0.,pi if outer else 0)
            if table:
                place(bearings[0],'transfer bed',.326,0.)
                for v in (-2.43,2.43):
                    disc=place(bearings[1],'rail transfer',.326,v)
                    disc.lock_rotation=(True,True,False)
                    disc.lock_location=disc.lock_scale=(True,True,True)

    for side, x0 in zip((-1,1),INLAND):
        count = round((2000-abs(x0))/20)
        line = []
        for j in range(count+1):
            x = x0+(2000*side-x0)*j/count
            line.append((x,R-sqrt(R*R-x*x) if j else 0))
        run(line,'inland',side,R)
        # Start at the actual gate sill, within seven cm of the chord.
        arc = [(side*chord*.5,arc_y)]
        arc.extend((side*r*sin((i+.5)*turn),-d-r*cos((i+.5)*turn))
                   for i in range(1,(n+1)//2))
        run(arc,'outer',side,apothem)
        meet = R-sqrt(R*R-r*r)
        m = round((d+meet)/20)
        run([(side*r,-d+(meet+d)*i/m) for i in range(m+1)],'return',side)
    from inner_land import terrain
    walls.continuation(site['ring'],col,R,6225.,lambda x,y:terrain(x,y,site),
                       tint=(1.096,1.176,1.257) if sina else (.93,.961,.988))
    return chord, arc_y, apothem


def powder_cart():
    """Rail trolley with shoe brake, bolted drawbar and stowed shot."""
    w = Workshop(2913)
    b = w.b
    for x in (-.67,.67):
        b.cyl((x,-.809,.5335),(x,.809,.5335),.053,'iron',10)
        for s in (-1,1):
            y = .72*s
            b.cyl((x,y-.064,.5335),(x,y+.064,.5335),.224,'iron',24)
            b.cyl((x,y-.098,.5335),(x,y+.098,.5335),.102,'rust',12)
            b.cyl((x,.613*s,.5335),(x,.651*s,.5335),.246,'steel',24,tint=.43)
            b.box((x,.553*s,.626),(.233,.157,.168),'steel',bevel=.012,tint=.397)
    for s in (-1,1):
        b.box((0,.553*s,.731),(2.631,.178,.191),'timber',bevel=.013)
        b.box((1.297*s,0,.75),(.168,1.576,.152),'iron',bevel=.016)
        b.box((.618,.772*s,.958),(1.304,.067,.188),'wood',bevel=.011)
    for j in range(13):
        b.box(((j-6)*.194,0,.838),(.189,1.619,.088),'oak',bevel=.008,tint=w.r.uniform(.62,1))
    for i in range(2):
        b.box((i*1.124+.067,0,.977),(.072,1.53,.189),'wood',bevel=.012)
    for layer in range(3):
        for i in range(4-layer):
            for j in range(6-layer):
                p = (.225+(i+.5*layer)*.248,-.623+(j+.5*layer)*.248,1.006+.176*layer)
                b.ball(p,.123,'iron',12,8,tint=w.r.uniform(.57,1.34))
    w.cask((-.518,.259,.879),.881,.344)
    w.box_crate((-.639,-.415,.878),.872,.518,.416,.031,'wood',True)
    w.coil((-.518,.235,1.769),.258,4,.014)
    b.beam((-1.346,0,.759),(-1.869,0,1.384),.091,.084,'timber',bevel=.009)
    b.cyl((-1.869,-.33,1.389),(-1.869,.33,1.389),.046,'oak',9)
    return b.data('Trost • shot trolley')


def transfer_table():
    """A pair of quarter-turn tables connected by a short transfer track."""
    b = Batch()
    for y in (-2.43,2.43):
        b.cyl((0,y,.095),(0,y,.16),1.523,'iron',48)
    for j in range(5):
        b.box((0,(j-2)*.56,.055),(2.05,.191,.107),'timber',bevel=.009)
    for x in (-.72,.72):
        b.box((x,0,.201),(.082,2.172,.152),'iron')
        b.box((x,0,.276),(.10,2.172,.067),'steel',bevel=.012,tint=.48)
    bed=b.data('Trost • transfer tie')
    b=Batch()
    b.cyl((0,0,.16),(0,0,.236),1.514,'iron',48)
    b.cyl((0,0,.224),(0,0,.255),1.46,'wood',48,tint=.691)
    for i in range(24):
        t=i*pi/12
        b.cyl((1.366*cos(t),1.366*sin(t),.246),(1.366*cos(t),1.366*sin(t),.273),.033,'iron',6)
    b.cyl((0,0,.251),(0,0,.294),.316,'iron',12)
    b.cyl((0,0,.276),(0,0,.319),.093,'brass',9)
    for y in (-.72,.72):
        b.box((0,y,.276),(2.688,.10,.067),'steel',bevel=.012,tint=.48)
    return bed,b.data('Trost • quarter turn')


def signal_house():
    """Tile-roofed sentry cabin, slung outside the roadway on corbel beams."""
    b = Batch()
    rng = Random(8643)
    with b.transform((0,6.374,0),pi/2):
        b.box((0,0,-.31),(4.464,5.542,.591),'stone',bevel=.054)
        b.box((0,0,1.386),(3.846,4.781,2.761),'lime')
        for s in (-1,1):
            y = s*2.127
            b.beam((-1.49,y,-3.875),(1.982,y,-.524),.461,.462,'stone',bevel=.051)
            b.box((0,y,-.643),(4.381,.438,.441),'stone',bevel=.035)
            b.box((-1.09,y,-.093),(1.912,.242,.239),'timber',bevel=.013)
        for k in range(4):
            with b.transform(rot=k*pi/2):
                w,d = (3.846,4.781) if k%2 == 0 else (4.781,3.846)
                y = -d*.5
                for z in (.093,.809,2.325,2.718):
                    b.box((0,y,z),(w+.145,.183,.129),'timber',bevel=.009)
                for i in range(4):
                    x = w*(i/3-.5)
                    b.box((x,y,1.358),(.145,.149,2.713),'wood',bevel=.012)
                for x in (-w/3,w/3):
                    walls.arched_inset(b,x,y-.033,1.043,.669,.993,rng,False)
                if k == 3:
                    b.box((0,y-.111,1.119),(1.012,.139,2.222),'plank',bevel=.022)
                    b.ball((.367,y-.201,1.15),.047,'brass',8,4)
                else:
                    for s in (-1,1):
                        b.beam((.611*s,y-.086,.817),(-.611*s,y-.086,2.311),
                               .107,.092,'timber',bevel=.011)
        walls.cabin_roof(b,3.846,4.781,2.819,1.944)
        for s in (-1,1):
            b.box((0,2.464*s,4.413),(.162,.156,3.843),'timber',bevel=.013)
            b.cyl((0,2.464*s,6.314),(0,2.464*s,6.703),.127,'iron',8,r2=.033)
        b.box((0,0,6.059),(.173,5.41,.158),'timber',bevel=.017)
        for i in range(3):
            y = (i-1)*1.28
            b.cyl((0,y,5.81),(0,y,6.115),.032,'iron',8)
            b.cyl((0,y,5.436),(0,y,5.879),.208,'brass',14,r2=.127)
            b.cyl((0,y,5.381),(0,y,5.537),.305,'brass',14,r2=.19)
            b.ball((0,y,5.349),.071,'iron',8,5)
    return b.data('Trost • roofed signal station')


def threshold(label, col, portals, extent, y, angle, radius, sina, rng):
    """A pair of continuous barrel vaults and the mass between the archways."""
    left,right = extent
    center = (left+right)*.5
    length = right-left
    inland = len(portals)==2
    b = Batch()
    level = 17.65
    stone = 'ashlar' if sina else 'vault'
    walls.gate_core(b,left,right,portals,-GATE_FACE,level,stone)
    b.box((center,0,49.729),(length,9.8,.534),'stone',bevel=.158,tint=1.35)
    for i in range(round(length/1.2)):
        width = length/round(length/1.2)
        x = left+(i+.5)*width
        b.box((x,0,49.942),(width-.016,9.18,.116),'stone',bevel=.016,
              tint=rng.uniform(.851,1.151))
    rail = Batch()
    rail_bed(rail,length,0 if inland else -radius,True)
    rail.finish(label+' • rails',col,(center,y,0),angle)
    for x in [left,right]+([-8.27] if inland else []):
        with b.transform((x,0,0)):
            walls.pier(b,24,True)
    stone_tone(b,sina)
    b.finish(label+' • cut stone and arches',col,(0,y,0),angle)

    for x,z,r,floor in portals:
        water = floor < -1
        b = Batch()
        walls.install_gate(label+(' • sluice' if water else ' • road'),col,y,angle,x,r,inland,water,rng)
        for side in (-1,1):
            with b.transform(scale=(1,side,1)):
                walls.arch_trim(b,x,GATE_FACE,z,r,floor,rng,not sina)
                # Transverse ribs stop at tall courses in the interior jambs.
                for yy in (-5.61,-1.437):
                    walls.voussoirs(b,x,yy,z,r-.139,.247,.398,27,'stone',rng,.918)
                    for s in (-1,1):
                        xx = x+s*(r-.041)
                        count = round((z-floor)/.74)
                        h = (z-floor)/count
                        for j in range(count):
                            b.box((xx,yy-.209,floor+(j+.5)*h),(.194,.43,h-.012),
                                  'stone',bevel=.015,tint=rng.uniform(.692,1.238))
                        b.box((xx,yy-.209,z-.116),(.347,.61,.232),'stone',bevel=.025)
                for s in (-1,1):
                    for yy in (-7.21,-3.462):
                        with b.transform((x+s*(r-.021),yy,4.059),-s*pi/2):
                            walls.lantern(b,0,0,0)
                    walls.lantern(b,x+s*(r+1.635),GATE_FACE-.06,3.587)
                if sina:
                    # Narrow gilt archivolt and carved keystone.
                    walls.voussoirs(b,x,GATE_FACE-.423,z,r+.978,.089,.038,35,'gold',rng,.93)
                    for s in (-1,1):
                        b.box((x+s*(r+.993),GATE_FACE-.417,(z+floor)/2),
                              (.077,.078,z-floor),'brass',bevel=.011)
                    with b.transform((x,GATE_FACE-.47,z+r+.576)):
                        walls.prism(b,[(-.276,-.732),(.276,-.732),(.489,.901),(-.489,.901)],
                                    -.29,.328,'sandstone',1.13)
                        rosette(b,(0,-.324,.31),.307)
                else:
                    # Outer cast bands bear dark stains beneath the bolts.
                    walls.voussoirs(b,x,GATE_FACE-.368,z,r+.979,.207,.111,33,'granite',rng,.782)
                    for k in range(33):
                        t = pi*(k+.5)/33
                        xx,zz = x+(r+1.075)*cos(t),z+(r+1.075)*sin(t)
                        b.cyl((xx,GATE_FACE-.449,zz),(xx,GATE_FACE-.508,zz),.06,'iron',7)
                        b.cyl((xx,GATE_FACE-.489,zz),(xx,GATE_FACE-.533,zz),.029,'rust',6)
        stone_tone(b,sina)
        b.finish(label+(' • portcullis trim' if water else ' • road archivolts'),col,(0,y,0),angle)


def rosette(b, point, size, petals=8):
    """A cast flower on the stone archivolts and copper escutcheons."""
    with b.transform(point,scale=size):
        b.cyl((0,.041,0),(0,-.061,0),1,'copper',24)
        walls.annulus(b,(0,-.066,0),1.05,.948,.082,'brass',rot=pi/2)
        for j in range(petals):
            a = j*tau/petals
            b.ball((.511*cos(a),-.111,.511*sin(a)),(.394,.092,.161),'gold',8,4,
                   rot=(0,-a,0),tint=.786+.173*cos(j*4))
        b.ball((0,-.149,0),(.24,.139,.24),'brass',10,6)


def military_standard(b, x, y, rng):
    """Stohess military-police colours, a green unicorn sewn on an ivory shield."""
    width, top, length = 1.613,14.377,8.131
    phase = rng.uniform(0,tau)
    b.cyl((x-width*.648,y,top),(x+width*.648,y,top),.055,'brass',12)
    for sign in (-1,1):
        xx = x+sign*width*.56
        b.beam((xx,y,top),(xx,y+1.122,top+.193),.067,.064,'iron')
        b.ball((x+sign*width*.648,y,top),.094,'gold',10,6)
    for j in range(7):
        xx=x+(j/6-.5)*width
        b.box((xx,y-.016,top-.127),(.081,.119,.34),'leather',bevel=.015)
        b.cyl((xx,y-.060,top-.231),(xx,y-.093,top-.231),.026,'brass',6)

    def point(u,v,lift):
        wave = sin(5*v+phase)
        xx = x+width*u+.437*v*v+.157*v*wave
        yy = y-.079-lift-.086*cos(u*tau*3+2*v+phase)*(.16+.962*v)
        yy -= v*(.214+.244*sin(7.25*u+4*v+phase)+.161*sin(12*v+phase))
        zz = top-length*v-.44*v**7*(1-abs(2*u))+.051*v*cos(7*u+4.73*v)
        return xx,yy,zz

    for j in range(47):
        for i in range(26):
            border = i in (0,25) or j in (3,5,41,44,46)
            corners = [((i+di)/26-.5,(j+dj)/47) for di,dj in ((0,0),(0,1),(1,1),(1,0))]
            b.face([point(u,v,0) for u,v in corners],'canvas' if border else 'blue',
                   (1,.723,.311) if border else (.55,.618,.636),
                   [(width*u,length*v) for u,v in corners])

    # Polygon strips follow the folded textile. All layers share wind keys.
    def stitch(outline, material, tone, lift):
        for (v0,left0,right0),(v1,left1,right1) in zip(outline,outline[1:]):
            steps = max(1,round((v1-v0)*10))
            for j in range(steps):
                def pt(i,j):
                    v = v0+(v1-v0)*j/steps
                    u0 = left0+(left1-left0)*j/steps
                    u1 = right0+(right1-right0)*j/steps
                    return point(.337*(u0+(u1-u0)*i/16),.331+.071*v,lift)
                for i in range(16):
                    b.face([pt(i,j),pt(i,j+1),pt(i+1,j+1),pt(i+1,j)],material,tone)
    stitch([(-1.21,-1.05,1.05),(.38,-1.05,1.05),(1.188,-.009,.009)],
           'canvas',(.953,.701,.315),.019)
    stitch([(-1.121,-.959,.959),(.326,-.959,.959),(1.046,-.01,.01)],
           'canvas',(.927,.983,1.19),.031)
    emerald=(.305,.934,.511)
    stitch([(-.725,-.344,-.231),(-.491,-.424,.262),(-.176,-.589,.462),
            (.06,-.387,.612),(.362,-.244,.68),(.764,-.465,.157)],'green',emerald,.048)
    stitch([(-.36,-.426,-.392),(.056,-.797,-.339),(.228,-.812,-.592),
            (.313,-.742,-.683)],'green',emerald,.053)
    stitch([(-1.046,-.898,-.856),(-.363,-.497,-.269)],'green',emerald,.051)
    stitch([(-.842,.218,.257),(-.395,-.188,.178)],'green',emerald,.051)
    for k in range(4):
        stitch([(-.44+k*.242,.133,.389),(-.135+k*.242,.271,.731),
                (-.079+k*.242,.571,.746)],'green',(.238,.48,.336),.061)
    stitch([(-.227,-.35,-.208),(-.148,-.327,-.264)],'canvas',1.17,.065)


def port_colours(label, col, portals, y, angle, sina, rng):
    b = Batch()
    for x,z,r,floor in portals:
        for side in (-1,1):
            if floor < -1 and side==1:
                continue
            xx = x+side*(r+2.641)
            if sina:
                military_standard(b,xx,-10.194,rng)
            else:
                walls.banner(b,xx,-10.116,14.391,8.783,1.791,rng)
    b.finish(label+' • oak gate and iron guides • colours',col,(0,y,0),angle)


def trost_tower():
    """Battered stone bastion with an open fighting gallery, a bell and gutters."""
    rng = Random(483)
    b = Batch()
    b.box((0,0,8.544),(7.55,7.753,18.112),'vault',bevel=.325,tint=.975)
    for width,z,height,stone in ((8.564,.564,1.448,'granite'),(8.294,1.483,.391,'stone'),
                                    (7.963,1.778,.191,'sandstone'),(7.914,5.614,.333,'stone'),
                                    (7.83,10.597,.242,'granite'),(7.939,14.866,.184,'sandstone'),
                                    (8.117,17.184,.38,'stone'),(8.51,17.445,.196,'sandstone')):
        b.box((0,0,z),(width,width+.181,height),stone,bevel=.043)
    for k in range(4):
        with b.transform(rot=k*pi/2):
            w,d = (7.55,7.753) if k%2==0 else (7.753,7.55)
            y = -d*.5
            for s in (-1,1):
                for j in range(22):
                    z = 1.933+j*.677
                    q = .932 if (k+j)%2 else 1.438
                    b.box((s*(w*.5-q*.5+.086),y+.23,z),(q,.781,.659),
                          'stone',bevel=.033,tint=rng.uniform(.68,1.051))
                b.box((2.439*s,y-.141,9.397),(.568,.473,15.178),'granite',bevel=.027)
                for j in range(8):
                    b.box((2.439*s,y-.356,2.711+j*1.91),(.758,.219,.206),'iron',bevel=.016)
                    for sign in (-1,1):
                        x = 2.439*s+.254*sign
                        b.cyl((x,y-.458,2.711+j*1.91),(x,y-.537,2.711+j*1.91),.058,'rust',6)
            for j in range(7):
                zz = 5.93+j*1.47
                for jx in (-1,0,1):
                    if jx==0 and j%2==0:
                        continue
                    if j%2 and jx:
                        continue
                    walls.arched_inset(b,jx*1.257,y-.022,zz,.392,1.063,rng,rng.random()<.13,True)
            for j in range(8):
                xx = w*((j+.5)/8-.5)
                b.beam((xx,y+.082,16.032),(xx,y-.528,17.213),.284,.323,'stone',bevel=.03)
            b.box((0,y-.239,18.047),(w+.305,.519,1.078),'brick')
            b.box((0,y-.239,18.654),(w+.424,.64,.195),'stone',bevel=.027)
            for j in range(5):
                xx = (w+.52)*(j/4-.5)
                b.box((xx,y-.213,19.259),(.923,.562,1.164),'ashlar',bevel=.032)
                b.box((xx,y-.243,19.897),(1.046,.673,.193),'stone',bevel=.038)
    # A projecting portal breaks the heavy stone plinth at ground level.
    door_y = -4.369
    b.box((0,-4.077,2.244),(3.457,.572,4.759),'vault',bevel=.053)
    b.box((0,-4.09,4.706),(3.784,.809,.214),'stone',bevel=.035)
    b.box((0,-4.123,4.875),(3.974,.921,.142),'sandstone',bevel=.029)
    walls.arched_inset(b,0,door_y,.298,2.296,3.8,rng,False)
    for i in range(14):
        x = (i-6.5)*.153
        h = 2.589+sqrt(1.099**2-x**2)
        b.box((x,door_y-.118,.305+h*.5),(.147,.132,h),'timber',bevel=.011,tint=rng.uniform(.57,1.11))
    for j in range(3):
        b.box((0,door_y-.212,.717+j*1.11),(2.22,.112,.13),'iron',bevel=.011)
        for i in range(9):
            x = (i-4)*.247
            b.cyl((x,door_y-.253,.717+j*1.11),(x,door_y-.299,.717+j*1.11),.034,'steel',7,tint=.51)
    for s in (-1,1):
        walls.lantern(b,1.831*s,door_y-.064,3.47)
        walls.annulus(b,(s*.27,door_y-.294,1.57),.127,.089,.041,'iron',rot=pi/2)
        b.cyl((s*.27,door_y-.051,1.679),(s*.27,door_y-.354,1.679),.053,'iron',7)
    for i in range(3):
        b.box((0,door_y-.343*i-.11,.294-i*.128),(2.88+.22*i,1.223,.245),'granite',bevel=.029)
    # Hooded bell below a tile roof set back from the open gallery.
    for s in (-1,1):
        for q in (-1,1):
            x,y = 1.94*s,1.854*q
            b.box((x,y,19.293),(.245,.24,3.509),'timber',bevel=.024)
            b.beam((x,y,20.074),(x-.782*s,y,20.935),.169,.154,'wood',bevel=.012)
            b.beam((x,y,20.031),(x,y-.82*q,20.949),.166,.159,'wood',bevel=.012)
        b.box((0,s*1.854,20.976),(4.33,.255,.249),'wood',bevel=.016)
        b.box((s*1.94,0,20.976),(.252,4.181,.271),'wood',bevel=.016)
    walls.cabin_roof(b,4.325,4.251,21.151,2.617)
    b.box((0,0,20.912),(4.41,.323,.411),'timber',bevel=.023)
    bell(b,(0,0,20.711),1.133)
    b.rope([(0,0,19.1),(.092,.121,18.711),(.125,0,17.438)],.027,'rope')
    stone_tone(b,False)
    return b.data('Trost • crenellated bell house')


def bell(b, center, size):
    with b.transform(center,scale=size):
        profile = [(-1.39,.823),(-1.28,.81),(-1.19,.724),(-1.08,.691),
                   (-.823,.581),(-.342,.483),(-.113,.389),(-.035,.172)]
        for (z0,r0),(z1,r1) in zip(profile,profile[1:]):
            b.cyl((0,0,z0),(0,0,z1),r0,'brass',32,r2=r1,tint=.67,smooth=True)
        for z,r in ((-1.253,.817),(-1.119,.719),(-.356,.496),(-.28,.486)):
            b.cyl((0,0,z),(0,0,z+.034),r,'gold',32,tint=.56)
        b.cyl((0,0,-.14),(0,0,.161),.114,'iron',10)
        b.ball((0,0,-1.431),.121,'iron',12,8)


def cantilever(b, x, z, width, front, back, rail=True, slots=None):
    """Plank walk with through-beams, raking struts and cast safety rail."""
    depth = back-front
    y = (front+back)*.5
    n = round(width/1.66)
    ties=[(i/n-.5)*(width-.39) for i in range(n+1)]
    if slots:
        ties=[u for u in ties if abs(abs(u)-slots)>1.28]
        ties.extend(k*(slots+j*.889) for k in (-1,1) for j in (-1,1))
    for u in ties:
        xx=x+u
        b.box((xx,y,z-.227),(.241,depth+.193,.281),'wood',bevel=.021)
        b.beam((xx,back,z-2.315),(xx,front+.242,z-.316),.201,.21,'timber',bevel=.02)
        b.box((xx,back-.071,z-2.195),(.389,.369,.545),'iron',bevel=.027)
        b.box((xx,front+.182,z-.231),(.29,.214,.317),'iron',bevel=.016)
        if rail:
            b.cyl((xx,front+.111,z),(xx,front+.111,z+1.127),.041,'iron',9)
            b.ball((xx,front+.111,z+1.13),.069,'iron',8,4)
    boards = round(depth/.264)
    for j in range(boards):
        yj=front+(j+.5)*depth/boards
        runs=((-width/2,width/2),)
        if slots and yj+depth/(2*boards)>-7.71:
            runs=((-width/2,-slots-.696),(-slots+.696,slots-.696),(slots+.696,width/2))
        for a,c in runs:
            b.box((x+(a+c)/2,yj,z-.027),(c-a,depth/boards-.008,.121),
                  'oak',bevel=.012,tint=.647+.103*sin(j*14.69))
    if slots:
        for s in (-1,1):
            xx=x+s*slots
            b.box((xx,-7.887,z-.219),(1.941,.174,.274),'timber',bevel=.012)
            b.box((xx,-7.887,z+.064),(1.446,.124,.196),'iron',bevel=.017)
            for k in (-1,1):
                b.cyl((xx+k*.712,-7.887,z),(xx+k*.712,-7.887,z+1.08),.041,'iron',9)
            for h in (.561,1.057):
                b.cyl((xx-.74,-7.887,z+h),(xx+.74,-7.887,z+h),.039,'iron',9)
    if rail:
        for h in (.551,1.093):
            b.cyl((x-width/2,front+.111,z+h),(x+width/2,front+.111,z+h),.034,'iron',8)
            for s in (-1,1):
                xx=x+s*(width-.39)/2
                b.cyl((xx,front+.111,z+h),(xx,back,z+h),.035,'iron',8)


def drive(b, center, scale=1):
    """Exposed return wheels and paired haul chains at the head of the lift."""
    with b.transform(center,scale=scale):
        b.cyl((0,.421,0),(0,-.981,0),.224,'iron',18)
        b.cyl((0,-.485,0),(0,-.986,0),.363,'steel',18,tint=.317)
        b.cyl((0,-.94,0),(0,-1.098,0),.214,'brass',10)
        b.cyl((0,-1.059,0),(0,-1.126,0),.115,'iron',8)
        for j in range(12):
            a = j*tau/12
            b.beam((.156*cos(a),-.679,.156*sin(a)),(1.248*cos(a),-.679,1.248*sin(a)),
                   .089,.134,'iron',bevel=.017,tint=1.333)
        for j in range(48):
            a = j*tau/48
            b.box((1.362*cos(a),-.719,1.362*sin(a)),(.148,.291,.093),'iron',
                  rot=(0,-a,0),bevel=.014)
        walls.annulus(b,(0,-.683,0),1.34,1.164,.303,'iron',1.17,48,pi/2)
        walls.annulus(b,(0,-.86,0),1.257,1.213,.063,'brass',.82,48,pi/2)
        for j in range(12):
            a = j*tau/12
            x,z = 1.244*cos(a),1.244*sin(a)
            b.cyl((x,-.884,z),(x,-.95,z),.049,'rust',7)


def trost_balance(col,label,x,y,angle,water):
    """Outer runners clear the lip of the inspection walk throughout travel."""
    half=4.447 if water else 3.713
    key=label+(' • sluice' if water else ' • road')
    leaf=col.objects[key+' • sliding leaf']
    stop=leaf.constraints[0]
    low=24.482 if water else 21.243
    high=low+stop.max_z-stop.min_z
    b=Batch()
    line=Batch()
    for s in (-1,1):
        xx=x+s*half
        b.box((xx,-7.242,0),(1.011,.653,5.339),'granite',bevel=.062,tint=.671)
        for j in range(6):
            b.box((xx,-7.242,(j-2.5)*.996),(1.044,.728,.136),'iron',bevel=.012)
        for k in (-1,1):
            for t in (-1,1):
                b.box((xx+k*.422,-6.889,t*2.294),(.118,.22,.441),'iron',bevel=.016)
                b.cyl((xx+k*.422,-7.613,t*2.487),(xx+k*.422,-7.671,t*2.487),.059,'rust',8)
            pos=xx+k*.214
            b.cyl((pos,-7.267,2.56),(pos,-7.267,2.852),.096,'iron',12,r2=.066)
            line.cyl((pos,-7.267,0),(pos,-7.267,-1),.047,'rope',10,tint=.737)
        b.box((xx,-7.239,2.635),(1.062,.731,.143),'iron',bevel=.027)
    weights=b.finish(key+' • travelling stone',col,(0,y,low),angle)
    weights.lock_location=(True,True,True)
    rev=weights.constraints.new('TRANSFORM')
    rev.name='Balance gate from the gallery'
    rev.target=leaf
    rev.map_from=rev.map_to='LOCATION'
    rev.mix_mode='REPLACE'
    rev.from_min_z,rev.from_max_z=stop.min_z,stop.max_z
    rev.to_min_y=rev.to_max_y=y
    rev.to_min_z,rev.to_max_z=high,low
    falls=line.finish(key+' • gallery ropes',col,(0,y,42.718),angle)
    walls.moving_fall(falls,weights,2.806,low,high)


def trost_head(b, x, water, tower, rng):
    """Cabled iron gantry with separate inspection landings and a signal turret."""
    half = 4.447 if water else 3.713
    w = (half+1.247)*2
    for s in (-1,1):
        xx = x+s*half
        b.box((xx,-5.61,30.641),(1.014,1.54,26.23),'brick',bevel=.09,tint=.827)
        for dx in (-.424,.424):
            b.box((xx+dx,-6.431,31.013),(.186,.296,26.391),'iron',bevel=.024)
        for j in range(11):
            z = 18.447+j*2.31
            b.box((xx,-6.523,z),(1.384,.363,.195),'iron',bevel=.019)
            b.beam((xx-.391,-6.544,z),(xx+.391,-6.544,z+2.19),.121,.161,'steel',tint=.326)
            for q in (-1,1):
                b.cyl((xx+q*.528,-6.631,z),(xx+q*.528,-6.77,z),.073,'rust',7)
        for k in (-1,1):
            u=xx+k*.422
            b.box((u,-6.713,30.18),(.074,.118,24.616),'steel',tint=.399)
            b.box((xx+k*.533,-7.03,42.854),(.126,.503,.628),'iron',bevel=.014)
            b.cyl((u-.038,-7.03,42.718),(u+.038,-7.03,42.718),.26,'iron',20)
        b.cyl((xx-.588,-7.03,42.718),(xx+.588,-7.03,42.718),.076,'brass',12)
        b.cyl((xx-.415,-7.03,42.718),(xx+.415,-7.03,42.718),.19,'timber',28)
    # The two-storey machinery room projects from the stone crest.
    b.box((x,-5.147,46.594),(w+1.166,.552,6.731),'brick',tint=.666)
    for s in (-1,1):
        xx = x+s*(w*.5-.084)
        b.box((xx,-6.241,46.541),(1.043,2.916,6.721),'ashlar',bevel=.063)
        b.box((xx,-6.211,43.481),(1.266,3.282,.533),'stone',bevel=.052)
        b.box((xx,-6.26,46.892),(1.255,3.078,.331),'stone',bevel=.052)
        b.box((xx,-6.289,49.694),(1.48,3.348,.491),'sandstone',bevel=.052)
        for z in (44.169,47.518):
            walls.arched_inset(b,xx,-7.705,z,.357,1.53,rng,False,True)
        drive(b,(x+s*(half-1.143),-5.62,45.791),1.058)
        drive(b,(x+s*(half-2.916),-5.801,44.311),.534)
        b.cyl((x+s*(half-.23),-6.73,42.179),(x+s*(half-.23),-6.73,46.11),.053,'rope',8)
    for h in (43.376,47.635,49.692):
        b.box((x,-6.049,h),(w+.897,2.338,.421),'granite',bevel=.048)
        b.box((x,-6.173,h+.239),(w+1.433,2.716,.176),'stone',bevel=.033)
    for i in range(7):
        xx = x+(i-3)*(w-1.731)/7
        b.box((xx,-6.852,48.667),((w-1.727)/7-.144,.528,1.496),'timber',bevel=.013)
        walls.arched_inset(b,xx,-7.139,48.075,.507,1.031,rng,i in (1,4,5),True)
    cantilever(b,x,43.122,w+1.49,-8.391,-4.92)
    cantilever(b,x,30.839,w+.71,-9.073,-4.95,slots=half)
    for s in (-1,1):
        xx = x+s*(half+.764)
        for q in (-1,1):
            b.cyl((xx+q*.219,-5.374,17.482),(xx+q*.219,-5.374,44.242),.044,'iron',8)
        for j in range(78):
            z = 17.884+j*.336
            b.cyl((xx-.246,-5.374,z),(xx+.246,-5.374,z),.023,'iron',7)
    if tower:
        w,d = 6.03,4.139
        with b.transform((x,-6.739,50)):
            b.box((0,0,.111),(w+.874,d+.946,.419),'sandstone',bevel=.046)
            b.box((0,0,2.494),(w,d,4.681),'lime',bevel=.056)
            for k in range(4):
                with b.transform(rot=k*pi/2):
                    a,c=(w,d) if k%2==0 else (d,w)
                    for i in range(3):
                        xx=a*(i-1)*.289
                        walls.arched_inset(b,xx,-c/2-.014,.937,.721,2.876,rng,i==1)
                    for s in (-1,1):
                        b.box((s*(a/2-.193),-c/2,2.437),(.565,.411,4.819),'ashlar',bevel=.037)
            for z,q,h in ((.682,.548,.219),(4.376,.417,.203),(4.731,.68,.338)):
                b.box((0,0,z),(w+q,d+q,h),'stone',bevel=.033)
            walls.cabin_roof(b,w+.473,d+.481,4.999,2.471)
            b.cyl((0,0,6.94),(0,0,10.41),.077,'timber',10)
            b.ball((0,0,10.454),.139,'brass',10,5)
            b.box((0,0,9.213),(3.867,.14,.154),'timber',bevel=.022)
            for i in range(3):
                b.ball(((i-1)*1.543,0,8.862),.242,'iron',10,6)
                b.cyl(((i-1)*1.543,0,9.151),((i-1)*1.543,0,8.942),.028,'rope',6)


def order(b, x, y, base, height, radius):
    """A fluted stone order with a square plinth and octagonal capital."""
    r = radius
    with b.transform((x,y,base)):
        b.box((0,0,.383*r),(2.837*r,2.837*r,.766*r),'stone',bevel=.08*r)
        b.box((0,0,height-.236*r),(2.947*r,2.947*r,.472*r),'sandstone',bevel=.053*r)
        for z,h,r0,r1,mat in ((.732*r,.336,1.31,1.31,'sandstone'),
                              (1.052*r,.194,1.241,1.142,'stone'),
                              (1.215*r,.211,1.171,1.19,'sandstone'),
                              (1.408*r,.094,1.128,1.128,'brass'),
                              (height-1.833*r,.158,.917,.914,'gold'),
                              (height-1.694*r,.189,1.048,1.043,'stone'),
                              (height-1.526*r,.802,.911,1.343,'sandstone'),
                              (height-.753*r,.305,1.422,1.413,'stone')):
            b.cyl((0,0,z),(0,0,z+h*r),r*r0,mat,24,r2=r*r1,smooth=True)
        # Tapered facets around the shaft keep the vertical shadows legible.
        z0,z1 = 1.44*r,height-1.817*r
        n = 64
        verts = [(sin(tau*i/n)*rr*(1-.068*(i%4==2)),cos(tau*i/n)*rr*(1-.068*(i%4==2)),z)
                 for rr,z in ((r,z0),(.86*r,z1)) for i in range(n)]
        b.mesh(verts,[(i,i+n,n+(i+1)%n,(i+1)%n) for i in range(n)],'sandstone')
        for j in range(10):
            with b.transform(rot=j*tau/10):
                b.ball((0,-1.088*r,height-1.139*r),(.178*r,.142*r,.419*r),
                       'stone',6,4,rot=(.367,0,0),tint=1.131)


def cornice(b, x, y, z, width, depth, dentils=True):
    for dz,extension,h,mat in ((-.421,.131,.217,'granite'),(-.266,.261,.107,'sandstone'),
                               (-.191,.307,.056,'gold'),(0,.238,.331,'stone'),
                               (.185,.427,.132,'sandstone'),(.296,.573,.119,'stone'),
                               (.397,.664,.087,'copper')):
        b.box((x,y,z+dz),(width+extension,depth+extension,h),mat,bevel=.019)
    if dentils:
        n = round(width/.361)
        for j in range(n):
            xx = x+width*((j+.5)/n-.5)
            b.box((xx,y-depth/2-.152,z-.038),(.159,.218,.217),'sandstone',bevel=.016)


def cap(b, z0, radius, height):
    """Raised copper seams and a lantern finial over an octagonal drum."""
    profile = [(0,1),(.09,1.012),(.116,.958),(.191,.921),(.342,.844),
               (.509,.734),(.658,.589),(.761,.404),(.841,.215),(.873,.174)]
    for j,((a,ra),(c,rc)) in enumerate(zip(profile,profile[1:])):
        b.cyl((0,0,z0+height*a),(0,0,z0+height*c),radius*ra,
              'copper',32,r2=radius*rc,caps=False,smooth=True,tint=.648+.033*j)
    for i in range(16):
        a = i*tau/16
        pts = [(radius*r*cos(a),radius*r*sin(a),z0+t*height) for t,r in profile]
        b.rope(pts,.036,'brass' if i%4==0 else 'copper',6,tint=.874)
    z = z0+.867*height
    for h,r,mat in ((.087,.223,'brass'),(.23,.147,'copper'),(.326,.182,'gold')):
        b.cyl((0,0,z+h-.109),(0,0,z+h+.054),radius*r,mat,16)
    b.cyl((0,0,z+.346),(0,0,z+2.211),.069,'brass',10,r2=.028)
    b.ball((0,0,z+.658),.228,'gold',16,10)
    b.cyl((0,0,z+1.791),(0,0,z+2.396),.131,'gold',8,r2=.009)


def stohess_tower():
    """A police lodge, its lantern and bronze-roofed octagonal belvedere."""
    rng = Random(6925)
    b = Batch()
    w = 7.801
    b.box((0,0,6.941),(w,w,14.77),'ashlar',bevel=.145)
    for z in (1.074,6.184,13.936):
        cornice(b,0,0,z,w+.207,w+.207,z>1.1)
    for k in range(4):
        with b.transform(rot=k*pi/2):
            y = -w/2
            for s in (-1,1):
                for j in range(15):
                    bw = 1.017 if (k+j)%2 else .748
                    b.box((s*(w*.5-bw*.5+.061),y+.081,.46+.878*j),(bw,.408,.859),
                          'sandstone',bevel=.037,tint=rng.uniform(.853,1.22))
                order(b,s*2.452,y-.146,6.54,7.03,.318)
                walls.arched_inset(b,s*1.13,y-.063,7.504,1.345,4.105,rng,(s+k)%3==1)
                for j in range(4):
                    b.box((s*1.13,y-.163,8.064+j*.931),(1.324,.086,.051),'iron')
                rosette(b,(s*1.117,y-.113,12.618),.343)
            b.box((0,y-.278,7.216),(4.531,.781,.168),'stone',bevel=.031)
            for j in range(13):
                xx = (j-6)*.338
                b.cyl((xx,y-.61,7.255),(xx,y-.61,8.112),.045,'iron',8)
                b.ball((xx,y-.61,7.734),(.063,.063,.121),'brass',8,4)
            b.box((0,y-.61,8.125),(4.452,.091,.114),'brass',bevel=.025)
            if k:
                for j in (-1,0,1):
                    walls.arched_inset(b,j*1.654,y-.021,2.152,.74,2.464,rng,k==1 and j==1)
            else:
                y -= .47
                b.box((0,y+.257,2.547),(4.037,.505,5.184),'ashlar',bevel=.048)
                walls.arched_inset(b,0,y-.142,.395,2.269,4.313,rng,False)
                for s in (-1,1):
                    order(b,s*1.714,y-.222,.378,4.571,.262)
                    walls.lantern(b,s*2.428,y-.139,3.64)
                    b.box((s*.532,y-.227,1.946),(1.058,.248,3.17),'shutter',bevel=.031)
                    for j in range(3):
                        b.box((s*.532,y-.354,.886+1.028*j),(.792,.073,.784),'brass',bevel=.012,tint=.67)
                        b.box((s*.532,y-.391,.886+1.028*j),(.704,.053,.689),'shutter',bevel=.024,tint=.738)
                        rosette(b,(s*.532,y-.435,.886+1.028*j),.123,6)
                    b.ball((s*.153,y-.454,1.746),.074,'gold',10,5)
                for i in range(3):
                    b.box((0,y-.405*i-.428,.314-i*.135),(4.22+.21*i,1.513,.212),'stone',bevel=.034)
                for i in range(9):
                    a=pi*i/8
                    b.cyl((0,y-.297,3.526),(1.051*cos(a),y-.297,3.526+1.051*sin(a)),.023,'brass',7)
                cornice(b,0,y-.222,5.122,4.044,.86)
    # An actual open colonnade around the darker masonry lantern core.
    b.cyl((0,0,14.218),(0,0,18.715),2.671,'ashlar',16,tint=.923)
    for z,h,r,mat in ((14.298,.417,4.176,'sandstone'),(14.754,.218,4.017,'stone'),
                      (18.524,.244,3.74,'stone'),(18.811,.331,3.943,'sandstone'),
                      (19.143,.267,4.147,'stone'),(19.313,.123,4.24,'gold')):
        b.cyl((0,0,z-h*.5),(0,0,z+h*.5),r,mat,16)
    for i in range(8):
        with b.transform(rot=i*pi/4):
            walls.arched_inset(b,0,-2.662,15.438,1.073,2.337,rng,i%5==1)
            order(b,0,-3.568,14.811,3.753,.214)
            b.cyl((0,-3.648,15.569),(2.557,-2.586,15.569),.049,'brass',8)
            for j in range(1,8):
                x = 2.557*j/8
                y = -3.648+1.062*j/8
                b.cyl((x,y,14.822),(x,y,15.553),.046,'stone',8)
                b.ball((x,y,15.083),(.088,.088,.168),'sandstone',8,4)
    cap(b,19.371,4.041,4.697)
    stone_tone(b,True)
    return b.data('Stohess • copper police lodge')


def pediment(b, x, y, z, half):
    rise = .459*half
    with b.transform((x,y,z)):
        walls.prism(b,[(-half,0),(half,0),(0,rise)],-.36,.834,'ashlar')
        b.box((0,-.121,.113),(2*half+.495,.992,.357),'sandstone',bevel=.048)
        for s in (-1,1):
            for dz,yy,t,h,mat in ((-.33,-.413,.134,.147,'stone'),
                                  (-.193,-.52,.152,.068,'brass'),
                                  (0,-.212,.908,.291,'sandstone'),
                                  (.181,-.216,1.313,.153,'copper')):
                b.beam((s*(half+.199),yy,dz-.091),(0,yy,dz+rise),t,h,mat,bevel=.021)
            n=round(half/.458)
            for j in range(n):
                f=(j+.5)/n
                b.box((s*half*f,-.454,rise*(1-f)-.445),(.217,.242,.241),
                      'stone',rot=(0,s*.43,0),bevel=.019)
            # Hand-laid brass climbing foliage on the tympanum.
            b.rope([(s*half*q,-.448,rise*(.189+.113*sin(pi*q))) for q in (.17,.29,.44,.57,.68)],
                   .052,'brass',7)
            for i in range(7):
                q=.196+i*.066
                zz = rise*(.204+.117*sin(pi*q))
                b.ball((s*half*q,-.491,zz),(.29,.062,.114),'brass',8,4,rot=(0,-.762*s,0))
        rosette(b,(0,-.455,rise*.396),min(rise*.293,1.32),12)


def stohess_head(b,x,water,rng):
    """Clad lift guides and the broad carved pediment of the inland gate."""
    w = 13.731 if water else 12.94
    for sign in (-1,1):
        xx = x+sign*(w*.5-.986)
        b.box((xx,-5.637,33.523),(1.584,1.467,31.911),'ashlar',bevel=.086)
        for h in (18.934,30.446,42.333,49.473):
            b.box((xx,-5.996,h),(1.862,2.197,.472),'stone',bevel=.043)
            b.box((xx,-6.084,h+.294),(2.127,2.302,.121),'brass',bevel=.026)
        order(b,xx,-6.485,19.223,11.029,.412)
        order(b,xx,-6.485,30.736,11.44,.412)
        xx = x+sign*(w*.5-2.294)
        b.box((xx,-5.316,32.651),(.422,.689,28.635),'copper',bevel=.049)
        for dx in (-.192,.192):
            b.box((xx+dx,-5.687,32.798),(.089,.166,28.276),'iron',bevel=.012)
        for j in range(12):
            b.box((xx,-5.779,19.433+j*2.149),(.734,.176,.092),'brass',bevel=.012)
        b.cyl((xx,-5.911,18.773),(xx,-5.911,46.789),.044,'iron',9)
    b.box((x,-5.79,46.273),(w,1.651,7.002),'ashlar',bevel=.039)
    for h in (42.912,48.971):
        cornice(b,x,-5.783,h,w+.294,2.068)
    for i in range(5):
        xx=x+(i-2)*(w-2.938)/5
        walls.arched_inset(b,xx,-6.647,44.323,1.194,3.073,rng,rng.uniform(0,1)<.17)
        b.box((xx,-6.802,45.568),(1.261,.075,.078),'iron')
        b.box((xx,-6.811,47.777),(1.474,.33,.16),'stone',bevel=.018)
    # Setback gallery and carved pilasters shelter the gate mechanism below.
    b.box((x,-6.589,19.412),(w+.715,3.317,3.488),'ashlar')
    for j in range(5):
        xx = x+(j-2)*(w-1.753)/5
        walls.arched_inset(b,xx,-8.258,18.254,1.168,2.204,rng,j==3)
    cornice(b,x,-6.591,21.311,w+1.338,3.436)
    pediment(b,x,-8.129,21.685,w*.542)
    for j in range(6):
        order(b,x+(j-2.5)*(w-1.753)/5,-8.618,17.849,3.029,.166)
    # Bronze seal on the wall above each archway.
    rose_y = -5.29
    b.cyl((x,-4.911,33.625),(x,rose_y,33.625),3.424,'stone',52)
    walls.annulus(b,(x,rose_y-.14,33.625),3.254,3.071,.315,'brass',1.15,56,pi/2)
    b.cyl((x,rose_y,33.625),(x,rose_y-.172,33.625),3.082,'copper',56,tint=.628)
    rosette(b,(x,rose_y-.24,33.625),1.718,12 if water else 8)
    for k in range(24):
        a = tau*k/24
        b.ball((x+2.567*cos(a),rose_y-.248,33.625+2.567*sin(a)),(.176,.127,.114),
               'gold',8,4,rot=(0,-a,0),tint=.816)


def gallery(b, extent, sina, rng):
    left,right=extent
    width = right-left
    mid = (left+right)*.5
    y = GATE_FACE
    if sina:
        cornice(b,mid,y-.165,15.014,width+.528,.833)
        cornice(b,mid,y-.179,17.68,width+.493,1.08)
        count = round(width/1.861)
        for i in range(count):
            xx = left+width*(i+.5)/count
            walls.arched_inset(b,xx,y-.017,15.575,.737,1.379,rng,i%7==2)
            b.cyl((xx-.309,y-.171,16.254),(xx+.309,y-.171,16.254),.034,'iron',8)
        for i in range(count+1):
            order(b,left+width*i/count,y-.287,15.428,1.798,.136)
        for x in (left+.36,right-.36):
            for j in range(17):
                b.box((x,y-.045,.424+.83*j),(.612 if j%2==0 else .827,.224,.812),
                      'sandstone',bevel=.029,tint=rng.uniform(.876,1.132))
    else:
        b.box((mid,y-.311,16.414),(width+.271,1.083,2.741),'brick',bevel=.065,tint=.844)
        for z in (14.826,17.684):
            b.box((mid,y-.415,z),(width+.972,1.782,.512),'granite',bevel=.063)
            b.box((mid,y-.513,z+.33),(width+1.27,1.873,.189),'stone',bevel=.031)
        count = round(width/1.211)
        for i in range(count):
            xx = left+width*(i+.5)/count
            walls.arched_inset(b,xx,y-.864,15.537,.391,1.424,rng,False,True)
            b.beam((xx,y+.04,13.85),(xx,y-1.211,14.787),.261,.344,'granite',bevel=.029)
            b.box((xx,y-1.194,14.71),(.413,.453,.377),'stone',bevel=.029)
        for x in (left+.331,right-.331):
            for j in range(19):
                b.box((x,y-.051,.321+.756*j),(.542 if j%2 else .894,.23,.728),
                      'granite',bevel=.023,tint=rng.uniform(.847,1.084))
        for j in range(round(width/3.7)+1):
            x = mid+width*(j/round(width/3.7)-.5)
            b.box((x,y-.96,16.548),(.276,.284,2.707),'iron',bevel=.036,tint=1.31)
            for z in (15.437,16.491,17.204):
                b.cyl((x,y-1.082,z),(x,y-1.186,z),.065,'rust',6)


def defence_wings(b, rng):
    """Short splayed works leave a clear central road from the outer portal."""
    for s in (-1,1):
        with b.transform(scale=(s,1,1)):
            for idx,(x0,y0,x1,y1) in enumerate(((19.,-13.421,25.1,-13.142),
                                                   (25.1,-13.142,30.86,-11.865),
                                                   (30.86,-11.865,35.2,-9.22),
                                                   (35.2,-9.22,38.91,-5.7))):
                dist = hypot(x1-x0,y1-y0)
                with b.transform(((x0+x1)*.5,(y0+y1)*.5,0),atan2(y1-y0,x1-x0)):
                    b.box((0,0,2.416),(dist+.41,3.121,5.33),'vault',tint=.811)
                    b.box((0,0,.864),(dist+.532,3.468,1.877),'granite',bevel=.06,tint=.882)
                    b.box((0,0,1.819),(dist+.612,3.573,.239),'stone',bevel=.04)
                    b.box((0,0,5.164),(dist+.367,3.421,.309),'stone',bevel=.044)
                    b.box((0,-1.332,5.732),(dist+.268,.632,.853),'brick')
                    b.box((0,-1.332,6.221),(dist+.297,.71,.149),'stone',bevel=.027)
                    for i in range(3):
                        xx = dist*(i-1)/3
                        walls.arched_inset(b,xx,-1.591,2.711,.323,1.383,rng,False,True)
                        b.box((xx,-1.338,6.626),(.833,.611,.784),'ashlar',bevel=.025)
                        b.box((xx,-1.338,7.033),(.941,.7,.143),'stone',bevel=.027)
                b.cyl((x0,y0,-.31),(x0,y0,5.224),1.914,'vault',10)
                b.cyl((x0,y0,5.149),(x0,y0,5.359),2.059,'stone',10)
                if idx==0:
                    b.cyl((x0,y0,5.299),(x0,y0,8.944),1.882,'brick',10)
                    for j in range(-2,3):
                        with b.transform((x0,y0,0),j*pi/5):
                            walls.arched_inset(b,0,-1.885,6.261,.387,1.31,rng,False,True)
                    b.cyl((x0,y0,8.681),(x0,y0,8.918),2.061,'stone',10)
                    b.cyl((x0,y0,8.915),(x0,y0,11.161),2.173,'slate',10,r2=.024)
                    b.ball((x0,y0,11.169),.112,'brass',10,5)


def inspection(col, label, extent, y, angle, inland, sina):
    """A partly written manifest, waiting stores and chain-linked posts."""
    w = Workshop(238 if inland else 997)
    b,rng = w.b,w.r
    # Room for the street along X=0. The left quay remains open to barges.
    for s in (-1,1):
        x = s*5.248
        for j in range(4):
            yy = -10.152-j*2.189
            base = .937 if sina else .872
            b.cyl((x,yy,-.126),(x,yy,base),.116,'iron',12,r2=.082)
            b.cyl((x,yy,.023),(x,yy,.197),.152,'stone',12,r2=.139)
            b.cyl((x,yy,base-.137),(x,yy,base-.062),.111,'brass' if sina else 'rust',12)
            b.ball((x,yy,base),.126,'brass' if sina else 'iron',12,7)
            if j<3 and not (s==1 and j==1):
                b.rope([(x,yy-2.189*k/16,base-.182-.296*sin(k*pi/16))
                        for k in range(17)],.022,'iron' if sina else 'rope',6)
    with b.transform((8.456,-13.597,0),.091 if inland else -.171):
        w.trestle((0,0,.013),2.642,.938,.876,finish='timber' if sina else 'oak')
        w.chair((.62,.84,.012),rot=3.415)
        b.box((-.153,-.013,.926),(.642,.496,.087),'leather',rot=.074,bevel=.016)
        for j in range(11):
            b.box((-.154+.002*j,-.019,.958+.003*j),(.621,.459,.004),
                  'sack',rot=.079+.006*cos(j),tint=1.167)
        for j in range(12):
            b.box((-.203,-.205+j*.031,.991),(rng.uniform(.317,.482),.006,.001),'char',rot=.076)
        b.cyl((.237,-.017,.931),(.237,-.017,1.061),.064,'pottery',12,r2=.044)
        b.cyl((.237,-.017,.995),(.422,-.075,1.351),.009,'oak',7)
        b.ball((.388,-.068,1.299),(.019,.032,.107),'canvas',8,5,rot=(.162,.486,0))
        w.lantern((1.041,.115,.91),.413)
        w.pottery((-.859,.107,.888),.217,.082,kind='jug',mat='ceramic' if sina else 'pottery')
        w.bolt((-.649,-.329,.956),.632,.056,'canvas',(0,pi/2,0))
    with b.transform((extent[0]+.291,-13.322,0),.101):
        w.cask((-.441,-.524,0),1.026,.364)
        w.box_crate((.024,.316,0),.964,.681,.596,.071,'oak',True)
        w.box_crate((-.058,.336,.59),.691,.514,.374,-.126,'wood',True)
        w.sack((.39,-.563,.017),.714,.259,.422)
        w.coil((-.445,-.551,1.024),.265,5,.017)
        if sina:
            w.textiles((-.119,.33,.982),.609,.402,.113,'blue',.116)
        else:
            w.cask((-.921,.336,.015),.948,.311,-.077,True,True)
    if inland:
        for x in (-24.23,-9.77):
            for yy in (-11.581,-15.894):
                b.cyl((x,yy,-.124),(x,yy,.36),.134,'iron',10,r2=.106)
                b.cyl((x,yy,.344),(x,yy,.421),.18,'iron',12)
                b.cyl((x,yy,.02),(x,yy,.084),.18,'rust',10,r2=.169)
    b.finish(label+' • manifests and customs station',col,(0,y,0),angle)


def gate(col, label, y, extent, radius, sina, tower):
    inland = y==0
    angle = 0 if inland else pi
    portals = (CANAL,ROAD) if inland else (ROAD,)
    rng = Random(9426 if inland else 1058)
    threshold(label,col,portals,extent,y,angle,radius,sina,rng)
    if not sina:
        for x,z,r,floor in portals:
            trost_balance(col,label,x,y,angle,floor<-1)
    if inland:
        walls.counterweights(col,(
            (label+' • road',0,5.98,3.56,25.406,pi),
            (label+' • sluice',-17.,5.98,4.25,22.996,pi)))
    port_colours(label,col,portals,y,angle,sina,rng)
    left,right = extent
    for x in (left-4.067,right+4.067):
        loc = (x,-10.728,0) if inland else (-x,y+10.728,0)
        instance(tower,label+' • duty station',col,loc,angle)
    for town_face in (True,False):
        b = Batch()
        with b.transform(scale=(1,1 if town_face else -1,1)):
            gallery(b,extent,sina,rng)
            for x,z,r,floor in portals:
                water = floor < -1
                if town_face:
                    if sina:
                        stohess_head(b,x,water,rng)
                    else:
                        trost_head(b,x,water,inland and not water,rng)
                else:
                    # Outside each guardhouse the closed counterweight slots are
                    # protected by an exposed grille on the road side only.
                    if inland:
                        walls.lifting_gear(b,x,rng,water)
                    else:
                        walls.outer_head(b,rng)
                    for sign in (-1,1):
                        if water and sign==1:
                            continue
                        xx = x+sign*(r+2.37)
                        for j in range(3):
                            walls.arched_inset(b,xx,GATE_FACE-.034,4.74+j*3.311,.482,1.607,rng,False)
                        if sina:
                            rosette(b,(xx,GATE_FACE-.126,2.115),.534)
            if town_face and not inland and not sina:
                defence_wings(b,rng)
        stone_tone(b,sina)
        b.finish(label+(' • lift and town gallery' if town_face else ' • reverse face'),
                 col,(0,y,0),angle)
    inspection(col,label,extent,y,angle,inland,sina)


def build(site):
    """Construct one district in a local metre-based scene."""
    sina = site['ring']=='Sina'
    main = '01 | '+site['ring']+' • '+site['name']
    col = group(main+' • port and garrison')
    chord, arc_y, radius = curtain(site,main+' • curtain and artillery',sina)
    tower = stohess_tower() if sina else trost_tower()
    gate(col,site['name']+' • inland',0,INLAND,0,sina,tower)
    gate(col,site['name']+' • outer',arc_y,(-chord*.5,chord*.5),radius,sina,tower)
