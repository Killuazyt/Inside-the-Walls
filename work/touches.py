"""Riverside working tackle and domestic fittings for Shiganshina. All units metres."""
from math import sin, cos, atan2, pi, tau, sqrt, ceil, exp
from mathutils import Vector, Matrix
from kit import Batch, frame
from life import _sheet, _turn, _strap
from district import HARBOR, CARTS, HOMES, buildings

X, Y, Z = (Vector(v) for v in ((1,0,0), (0,1,0), (0,0,1)))
LIGHTER = (-19.39, 16.8, -1.65)
DRAY = (-26.53, 5.58, .006)
BEARING = -2.95
TUB = (19.03, -40.454, .012)


def samples(n):
    return [i/n for i in range(n+1)]


def smooth(points, n=4):
    """Centripetal spacing through bends, with no overshoot at the ends."""
    pts = list(map(Vector, points))
    axis = [(d-a).normalized() for a,d in zip(pts,pts[1:])]
    tangent = [axis[0]] + [(p+q).normalized() for p,q in zip(axis,axis[1:])] + [axis[-1]]
    path = []
    for i,(a,d) in enumerate(zip(pts,pts[1:])):
        k = (d-a).length
        for t in samples(n)[:-1]:
            path.append(a.lerp(d,t*t*(3-2*t)) + k*t*(1-t)*((1-t)*tangent[i]-t*tangent[i+1]))
    return path + [pts[-1]]


def laid(b, points, r, tint=1., pitch=8.3, n=15):
    """Three-strand right-hand lay. Sweep one scalloped skin without hidden cores."""
    pts = [Vector(points[0])]
    for p in points[1:]:
        q = Vector(p)
        v = pts[-1]
        length = (q-v).length
        if length > .00001:
            count = ceil(length/(.09*pitch*r))
            pts.extend(v.lerp(q, i/count) for i in range(1,count+1))
    vertices,faces = [],[]
    u = None
    twist = 0.
    lobes = []
    for i in range(n):
        a = tau*(i+.5)/n
        radius = r*(.867+.159*cos(3*a)-.026*cos(6*a))
        lobes.append((radius*cos(a),radius*sin(a)))
    for j,p in enumerate(pts):
        tangent = (pts[min(j+1,len(pts)-1)]-pts[max(0,j-1)]).normalized()
        if u is None:
            u,v = frame(tangent)
        else:
            u = previous.rotation_difference(tangent) @ u
            v = tangent.cross(u)
            twist += tau*(p-pts[j-1]).length/(pitch*r)
        s,t = u*cos(twist)+v*sin(twist), v*cos(twist)-u*sin(twist)
        vertices.extend(p+s*x+t*y for x,y in lobes)
        if j:
            k = (j-1)*n
            for i in range(n):
                h = k+(i+1)%n
                faces.append((k+i,h,h+n,k+i+n))
        previous = tangent
    b.mesh(vertices,faces,'rope',tint,smooth=True)
    b.face(vertices[:n][::-1],'rope',tint*.74)
    b.face(vertices[-n:],'rope',tint*.82)


def whip(b,p,d,r,w,turns,mat='rope',tint=.64):
    axis = Vector(d).normalized()
    u,v = frame(axis)
    p = Vector(p)
    b.rope([p+axis*(w*2.02*turns*t)+r*(cos(tau*turns*t)*u+sin(tau*turns*t)*v)
            for t in samples(turns*15)], w, mat, n=6, tint=tint)


def stern_warp():
    """Eye splice on the mooring ring, two turns and a fall onto the aft thwart."""
    b = Batch()
    # The ring hangs from the first public post north of the fish skiff.
    ring = Vector((-24+.289, 5.21+(14.17-5.21)*.39, -.529))-Vector(LIGHTER)
    r = .0235
    bend = -.154
    radial = cos(bend)*Y+sin(bend)*Z
    center = ring + .118*radial
    phi = 2.285
    normal = cos(phi)*X+sin(phi)*radial
    eye = [center+.0428*(cos(phi+pi*t)*X+sin(phi+pi*t)*radial) for t in samples(22)]
    post = Vector((-.732,-4.886,0))
    theta = -.898
    wrap = [post+Vector((.099*cos(theta+tau*t), .099*sin(theta+tau*t), 1.052+.054*t))
            for t in [v*2.127 for v in samples(88)]]
    # An unloaded line has a modest belly. Keep clear of the port quarter.
    high = wrap[0]
    def span(t):
        return eye[0].lerp(high,t) - 1.165*t*(1-t)*Z
    length = (high-eye[0]).length
    def doubled(distance):
        f = min(1.,distance/.202)
        off = .09-.046*f*f*(3.-2*f)
        return span(distance/length)-normal*off
    tail = smooth([wrap[-1],(-.630,-4.849,1.151),(-.619,-4.797,1.098),
                   (-.618,-4.778,1.026),(-.609,-4.741,.842),(-.616,-4.716,.797),
                   (-.660,-4.677,.795),(-.721,-4.643,.795),(-.785,-4.640,.795)])
    core = [doubled(.439*t) for t in samples(24)[:0:-1]] + eye[::-1]
    core += [span(t) for t in samples(85)[1:-1]] + wrap + tail[1:]
    laid(b,core,r,.757)
    # A dark soft-hide chafe guard slips between the hemp and ring.
    b.rope(eye,.02355,'leather',n=12,tint=.574)
    for t in (.028,.966):
        q=phi+pi*t
        p=center+.0428*(cos(q)*X+sin(q)*radial)
        whip(b,p,-sin(q)*X+cos(q)*radial,.0242,.00185,2,'rope',.691)
    # Flat seizing travels around both legs of the eye.
    binding = []
    for t in samples(180):
        d = .218+.135*t
        p = span(d/length)
        tangent = (span((d+.001)/length)-p).normalized()
        v = normal.cross(tangent).normalized()
        w = tangent.cross(v)
        a = tau*10*t
        binding.append(p-.022*normal+.0274*(v*cos(a)+w*sin(a))+
                       .022*w*max(-1.,min(1.,4*sin(a))))
    b.rope(binding,.0068,'rope',n=6,tint=.449)
    whip(b,doubled(.386),doubled(.422)-doubled(.386),.0231,.0033,7,'rope',.642)
    whip(b,tail[-5],tail[-1]-tail[-5],.0232,.00315,7,'rope',.531)
    for j in range(7):
        p = tail[-1]+.011*(cos(j*2.4)*Z+sin(j*2.4)*Y)
        b.cyl(p, p-X*(.009+.019*cos(3*j)**2)-Z*(.002+.002*cos(j)),.006,'rope',
              n=5,r2=.003,tint=.69+.18*sin(8*j))
    # Oak bitt with a shouldered heel, iron shoe and a through-pin to catch the turns.
    with b.transform(post,.306):
        b.box((0,0,.797),(.218,.219,.055),'timber',bevel=.007,tint=.691)
        b.cyl((0,0,.805),(0,0,1.284),.079,'wood',n=12,r2=.077,tint=.73)
        b.cyl((0,0,1.283),(0,0,1.291),.077,'oak',n=12,r2=.071,tint=.605)
        for z,w in ((.841,.056),(1.249,.041)):
            _strap(b,.084,z,w,'iron',.84,n=12)
        for k in (-1,1):
            for s in (-1,1):
                b.cyl((.084*k,.084*s,.821),(.084*k,.084*s,.832),.012,'iron',n=6,r2=.008)
        b.cyl((-.175,0,1.208),(.175,0,1.208),.018,'iron',n=10)
        for s in (-1,1):
            b.cyl((s*.165,0,1.208),(s*.179,0,1.208),.024,'rust',n=10,tint=.494)
        for i in (.31,2.65,3.96):
            b.face([(.068*cos(i),.068*sin(i),1.2914),(.012,.008,1.2914),
                    (.069*cos(i+.041),.069*sin(i+.041),1.2914)],'char')
    b.finish('Lighter  •  Stern warp and seized eye',HARBOR,LIGHTER)


def fender():
    """Tarred core with a net of alternating over-under ropework and a whipped eye."""
    b = Batch()
    # Bail the fender to a small iron staple just inboard of the oak rubbing strake.
    x,y = 1.004,-4.531
    b.box((x,y,.837),(.057,.127,.136),'wood',bevel=.005,tint=.778)
    b.cyl((x-.033,y,.808),(x+.146,y,.808),.011,'iron',n=9)
    b.rope([(x,y-.039,.887),(x,y-.038,.913),(x,y-.024,.934),
            (x,y,.941),(x,y+.024,.934),(x,y+.039,.913),(x,y+.039,.887)],.0096,'iron',n=7)
    anchor = Vector((1.269,-4.541,.748))
    p = smooth([(1.252,-4.513,.697),(1.246,-4.504,.816),(1.202,-4.509,.870),
                (1.136,-4.516,.881),(1.078,-4.531,.887),(1.023,-4.537,.911),
                (.997,-4.539,.918),(.985,-4.535,.936),(.994,-4.532,.953),
                (1.012,-4.534,.954),(1.067,-4.545,.921),(1.135,-4.553,.907),
                (1.191,-4.558,.898),(1.242,-4.568,.864),(1.273,-4.577,.813),
                (1.278,-4.568,.747),(1.260,-4.569,.692)])
    laid(b,p,.014,.783,n=12)
    # A gently leaning, tapered cylinder, conforming to the flare of the hull.
    with b.transform(anchor,(0,.177,-.235)):
        def profile(t):
            return .051+.049*(max(0.,sin(pi*t))**.34)+.004*sin(t*6.72)
        steps = samples(32)
        _turn(b,[(profile(t),-.587+.553*t) for t in steps],'rope',.427,24,caps=True)
        for s in (-1,1):
            for j in range(11):
                cord=[]
                for t in samples(80):
                    a = tau*(j+s*t*7)/11
                    rr = profile(t)+.0094+s*.0073*cos(tau*7*t)
                    cord.append((rr*cos(a),rr*sin(a),-.587+.553*t))
                b.rope(cord,.0076,'rope',n=5,tint=.643+.131*sin(j*2.67+s))
        for z in (-.583,-.041):
            _turn(b,[(.047,z-.024),(.06,z-.018),(.063,z+.016),(.047,z+.023)],
                  'rope',.501,16,caps=True)
            whip(b,(0,0,z-.027),Z,.061,.0077,4,'rope',.652)
        whip(b,(0,0,-.024),Z,.045,.0079,3,'rope',.741)
        b.ball((0,0,-.594),(.052,.052,.039),'rope',n=11,rings=6,tint=.403)
    b.finish('Lighter  •  Netted hemp fender',HARBOR,LIGHTER)


def surface(origin, a=0):
    """Read local Z straight from the laid paving, even on the reduced survey grid."""
    import bpy
    from mathutils.bvhtree import BVHTree
    origin = Vector(origin)
    rot = Matrix.Rotation(a,3,'Z')
    for mesh in bpy.data.meshes:
        if not mesh.name.startswith('Paving  •  Relief '):
            continue
        lo,hi = mesh.vertices[0].co, mesh.vertices[-1].co
        if not (lo.x < origin.x < hi.x and lo.y < origin.y < hi.y):
            continue
        # Slice a few metres out of this regular grid. No dependency graph update.
        nx = mesh.polygons[0].vertices[3]
        ny = len(mesh.vertices)//nx
        u,v = (nx-1)/(hi.x-lo.x),(ny-1)/(hi.y-lo.y)
        x0 = max(0,int((origin.x-lo.x-4)*u))
        x1 = min(nx,ceil((origin.x-lo.x+4)*u)+1)
        y0 = max(0,int((origin.y-lo.y-4)*v))
        y1 = min(ny,ceil((origin.y-lo.y+4)*v)+1)
        w = x1-x0
        verts = [mesh.vertices[i+j*nx].co[:] for j in range(y0,y1) for i in range(x0,x1)]
        ids = [i+j*w for j in range(y1-y0-1) for i in range(w-1)]
        tree = BVHTree.FromPolygons(verts,[(i,i+1,i+w+1,i+w) for i in ids])
        def height(x,y):
            q = origin+rot@Vector((x,y,.41))
            p = tree.ray_cast(q,-Z,.7)[0]
            return p.z-origin.z if p else -origin.z
        return height
    return lambda x,y: -origin.z


def chock(b,ground,s):
    """Timber scotch under one tyre. Opposite heel faces the other way."""
    def bottom(x,y):
        return ground(s*(.717+x),-.093+s*y)
    with b.transform((.717*s,-.093,0),pi if s<0 else 0):
        # The low end runs under the iron. Trim to each stone along the base.
        contour = [(-.077,.004),(-.075,.002),(-.069,.001),(.069,.001),
                   (.075,.002),(.077,.004)]
        rows=[]
        ys=[-.034,0,.041,.077,.112,.149,.185,.222,.259,.295,.329,.364,.401,.426,.432]
        for y in ys:
            h=.573-sqrt(.573**2-min(.369,y)**2)
            h += .00022 if y>=0 else -.0015
            if y>.426:
                h-=.006
            low = [min(bottom(x,y)-.0006,h-.0047) for x,q in contour]
            ring=[(x,y,z+q-.001) for (x,q),z in zip(contour,low)]
            d=min(.006,max(.001,(h-max(low))*.28))
            ring.extend([(.077,y,h-d),(.077-d,y,h),(-.077+d,y,h),(-.077,y,h-d),ring[0]])
            rows.append(ring)
        _sheet(b,rows,'oak',.651,(.455,.462),smooth=False,flip=True)
        b.face(rows[0][:-1],'timber',.882)
        b.face(rows[-1][:-1][::-1],'wood',.617)
        # Blacksmith's strap over the block and a finger loop for pulling it clear.
        for side in (-1,1):
            x=.077*side
            b.box((x,.396,.065),(.006,.039,.137),'iron',bevel=.002,tint=.8)
            for z in (.023,.103):
                b.cyl((x,.396,z),(x+side*.009,.396,z),.008,'rust',n=7,r2=.005,tint=.66)
        b.box((0,.396,.1367),(.155,.04,.005),'iron',bevel=.001)
        for side in (-1,1):
            b.cyl((.041*side,.431,.066),(.041*side,.438,.066),.016,'iron',n=9)
        loop=smooth([(-.041,.435,.066),(-.046,.478,.045),(-.038,.524,.015),
                     (-.019,.548,.009),(.021,.542,.009),(.042,.511,.021),(.041,.436,.066)])
        for p in loop:
            p.z=max(p.z,bottom(p.x,p.y)+.009)
        laid(b,loop,.009,.689,n=12)


def traces():
    b = Batch()
    ground = surface(DRAY,BEARING)
    for s in (-1,1):
        chock(b,ground,s)
        for x,y,w,h in ((.455*s,2.522,.078,.118),(.294*s,1.05,.06,.075)):
            corners=[(x+i*w/2,y+j*h/2) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
            # An iron wear pad under the downhill shoes. Match each stone edge.
            if min(ground(*p) for p in corners)<-.002:
                verts=[(u,v,min(-.001,ground(u,v)-.0005)) for u,v in corners]
                verts.extend((u,v,.0035) for u,v in corners)
                b.mesh(verts,[(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],
                       'iron',.661)
        # Brace the two shaft shoes and fit a retaining bolt through the folding leg.
        x=s*.455
        b.beam((x,2.54,.152),(x,2.401,.156),.046,.024,'iron',bevel=.003)
        b.beam((x,2.519,.079),(x,2.422,.154),.035,.021,'iron',bevel=.003)
        b.cyl((x-.042,2.53,.116),(x+.042,2.53,.116),.009,'iron',n=9)
        b.cyl((x+s*.039,2.53,.116),(x+s*.045,2.53,.116),.012,'rust',n=6,tint=.62)
        for t in (.678,.875):
            x=s*(.346+t*.119)
            y=-.333+3.15*t
            z=.573-t*.401
            for d in (-1,1):
                b.cyl((x+s*.037,y,z+d*.019),(x+s*.042,y,z+d*.019),.0056,'brass',n=9,r2=.004,tint=.588)
    # A braided trace threaded under the iron of the outer shaft. Leave the
    # space between shafts clear, with the loose end beside the shoe.
    start=smooth([(.523,2.563,.219),(.514,2.507,.250),(.487,2.481,.266),
                  (.454,2.454,.278),(.450,2.430,.281),(.450,2.410,.294),
                  (.45,2.413,.311),(.452,2.430,.320),(.456,2.455,.311),
                  (.487,2.487,.288),(.519,2.511,.262),(.534,2.569,.206),
                  (.539,2.608,.126),(.562,2.660,.048),(.608,2.686,.015)])
    loose=smooth([(.608,2.686,0),(.711,2.691,0),(.837,2.652,0),(.956,2.684,0),
                  (.984,2.742,0),(.948,2.801,0),(.834,2.831,0),(.721,2.814,0),
                  (.622,2.781,0),(.554,2.803,0),(.527,2.873,0),(.569,2.961,0),
                  (.654,3.007,0),(.782,3.015,0),(.892,2.969,0),(.918,2.91,0),
                  (.839,2.877,0),(.756,2.898,0),(.732,2.936,0)],6)
    for p in loose:
        p.z=ground(p.x,p.y)+.01162
    path=start[:-1]+loose
    laid(b,path,.0116,.572,pitch=9.6,n=12)
    # A slipped leather keeper and a pair of brass rivets around the shortened eye.
    b.cyl((.516,2.509,.267),(.531,2.558,.221),.028,'leather',n=12,r2=.029,tint=1.25)
    for t in (.19,.71):
        b.ball((.542+.013*t,2.509+.049*t,.267-.05*t),(.005,.005,.005),'brass',n=8,rings=4,tint=.794)
    whip(b,loose[-5],loose[-1]-loose[-5],.0103,.00276,6,'leather')
    b.finish('Dray  •  Wheel scotches and traces',CARTS,DRAY,BEARING)


def end_gate():
    b=Batch()
    # Two forged eyes anchored into the outer stanchions.
    for s in (-1,1):
        for z in (1.12,1.226):
            x=.632+(z-1.12)*.194
            b.cyl((s*(x-.015),1.025,z),(s*(x+.008),1.025,z),.019,'iron',n=12,r2=.017)
        b.rope([(x*s,1.025,z) for x,z in ((.633,1.12),(.678,1.12),(.696,1.135),
                (.700,1.211),(.688,1.226),(.651,1.226))],.0096,'iron',n=8)
    # A slack retaining line around the head board, clear of the iron strapping.
    def lead(s):
        p=smooth([(.737,.916,1.096),(.727,1.017,1.136),(.718,1.109,1.144),
                  (.703,1.154,1.161),(.658,1.158,1.175),(.641,1.131,1.173),
                  (.665,1.091,1.171),(.671,1.029,1.172),(.678,1.005,1.177),
                  (.699,.996,1.182),(.725,1.007,1.186),(.738,1.053,1.192),
                  (.733,1.137,1.192),(.713,1.164,1.188),(.655,1.166,1.177)])
        return [Vector((s*v.x,v.y,v.z)) for v in p]
    mid=[(.655*(2*t-1),1.166-.027*sin(pi*t),1.177-.093*sin(pi*t)) for t in samples(48)[1:-1]]
    line = lead(-1) + mid + lead(1)[::-1]
    laid(b,line,.013,.746,n=12)
    for s in (-1,1):
        whip(b,(.728*s,1.054,1.168),Y,.039,.0061,4,'rope',.747)
    # A small coil hung from the near eye. The neck is lashed above the bights.
    def hank(t):
        a=t*tau
        return (.744+.029*(t-1.5)+.023*sin(a+.15), .916+.093*sin(a)*(.859-.23*cos(a)),
                .961+.148*cos(a)+.007*sin(3*a+t))
    hank_pts=[hank(t*3) for t in samples(111)]
    b.rope(hank_pts,.0119,'rope',n=8,tint=.722)
    binding=[(.746+.073*cos(6*pi*t),.921+.077*sin(6*pi*t),1.073-.049*t) for t in samples(72)]
    b.rope(binding,.0082,'rope',n=6,tint=.633)
    b.rope(smooth([binding[-1],(.814,.912,1.082),(.793,.947,1.108),(.751,.984,1.111),
                   (.731,1.002,1.126)]),.009,'rope',tint=.647)
    b.finish('Dray  •  Retaining line on the headboard',CARTS,DRAY,BEARING)


def woolens():
    """A tightly rolled, cross-bound wool blanket in the open crate."""
    b=Batch()
    with b.transform((.03,-.14,1.208),.051):
        for i,mat in enumerate(('sack','green','sail')):
            b.box((.003*sin(i),0,.0774+.1*i),(.58,.423,.101),mat,rot=.018*sin(i),
                  bevel=.026,tint=.682)
        for i in (-1,1):
            # Two different rolls settle into the top of the crate.
            r = .103 if i>0 else .088
            z = .325+r*.901
            mat = 'blue' if i>0 else 'sack'
            with b.transform((.007*i,.108*i,z),(.0,pi/2,.027*i)):
                def body(a,t):
                    shift = t*.276
                    seam = .009*exp(-((t-.497)/.071)**2)+.008*exp(-((t+.492)/.079)**2)
                    radial = r-seam+.0033*sin(5*a+2*t)+.002*sin(10*a+5*t)
                    rr = radial+.0028*sin(16*t+4*a)-.014*abs(t)**29
                    return rr*.96*cos(a),rr*sin(a),shift+.004*sin(3*a+7*t)
                n=40
                ts=[t*2-1 for t in samples(78)]
                rows=[[body(tau*u,t) for u in samples(n)] for t in ts]
                _sheet(b,rows,mat,.833,(r*tau,.61))
                for j in (-1,1):
                    edge=rows[0 if j<0 else -1]
                    b.face(edge[:-1][::j],mat,tint=.672)
                    spiral=[]
                    for u in samples(149):
                        a=tau*5.07*u+.72
                        q=r*(.057+.775*u)
                        w=body(a,j)[2]
                        spiral.append((q*.96*cos(a),q*sin(a),w+.0045*j))
                    b.rope(spiral,.0041,mat,n=5,tint=.521)
                    for start,end in ((.689,.713),(.754,.818),(.862,.879)):
                        for k in range(77):
                            if start <= j*(ts[k]+ts[k+1])/2 < end:
                                strip=[[(a*1.007,b0*1.007,t) for a,b0,t in row] for row in rows[k:k+2]]
                                _sheet(b,strip,'canvas' if i>0 else 'red',.743,(r*tau,.0076))
    # The twine cinches both rolls down to the top of the box.
    for s in (-1,1):
        with b.transform((.03,-.14,1.208),.051):
            path=smooth([(.148*s,-.212,.334),(.147*s,-.208,.418),(.147*s,-.174,.479),
                         (.147*s,-.101,.499),(.15*s,.11,.525),(.152*s,.175,.501),
                         (.152*s,.211,.454),(.156*s,.218,.39),(.153*s,.216,.335)])
            b.rope(path,.009,'rope',n=7,tint=.71)
            b.rope([p+s*X*.016+Z*.001 for p in path],.008,'rope',n=6,tint=.749)
    b.finish('Dray  •  Striped rolls of wool',CARTS,DRAY,BEARING)


def washday():
    """A wet towel folds over the near staves. The inner end dips into the water."""
    b=Batch()
    ground=surface(TUB,1.225)
    width=64
    rows=[]
    # Path from the liquid up to the rim, across the stave and down the outside.
    section=[(.34+.044*t,.461+.140*t,0.) for t in samples(11)[:-1]]
    section.extend([(.409-.025*cos(pi*t),.601+.022*(1-cos(pi*t)**6),0.) for t in samples(16)[:-1]])
    section.extend([(.434-.046*t+.009*sin(pi*t),.601-.417*t,t) for t in samples(40)])
    for i,(r,z,t) in enumerate(section):
        row=[]
        for u in samples(width):
            a=3.409+1.06*u+.067*t+.019*sin(7*u+3*t)
            a+=.043*t*sin(13*u-1.6*t)-.043*(2*u-1)*t
            fold=.5+.29*sin(22*u+1.83*t)+.159*cos(36*u+2.45*t)+.051*sin(65*u-t)
            dr=(.001+.05*t**.614)*fold
            if i<11:
                dr-=.019*fold
            dz=(.001+.007*t)*sin(17*u+.6*t)+.0008*cos(44*u+.3*t)
            dz+=t*(.055*sin(4*u+.637)+.043*u+.011*sin(19*u-t)-.063*u**16)
            row.append(((r+dr)*cos(a),(r+dr)*sin(a),z+dz))
        rows.append(row)
    verts=[p for row in rows for p in row]
    uv=[(.487*i/width,.0073*j if j<27 else .197+.01045*(j-27))
        for j in range(len(rows)) for i in range(width+1)]
    cells=[]
    tones=[]
    for j in range(len(rows)-1):
        for i in range(width):
            k=j*(width+1)+i
            cells.append((k,k+width+1,k+width+2,k+1))
            end=min(i,width-1-i)
            stripe=end in (4,7,8) or j in (58,59,62)
            wet=.47+.47*min(1.,j/18,(68-j)/12)
            wet*=.834+.11*sin(2.238+i*.236+j*.044)+.059*cos(i*.839+.231*j)
            if stripe:
                tones.append(('blue',wet*1.106))
            else:
                tones.append(('canvas',wet*(.82 if end==0 or j==65 else 1.)))
    # Share the same normals across the woven selvedge and the field.
    q=len(b.slots)
    b.mesh(verts,cells,'canvas',uvs=uv,smooth=True)
    for k,(mat,tint) in enumerate(tones,q):
        b.slots[k]=b.mats.setdefault(mat,len(b.mats))
        b.tints[k]=(tint,tint,tint)
    for edge in (rows[-1],[row[0] for row in rows],[row[-1] for row in rows]):
        b.rope(edge,.0026,'canvas',n=5,tint=.617)
    for i in range(1,width,2):
        v=Vector(rows[-1][i])
        b.rope([v,v+Vector((-.0017,.001,-.005)),v+Vector((.001,.003,-.008-.003*cos(i)))],
               .0015,'canvas',n=4,tint=.676)
    # Close the thin gap between the original water disk and the bilge of the tub.
    _turn(b,[(.391,.495),(.381,.494),(.356,.494)],'water',n=26)
    # A bristle brush and piece of yellow soap left on the folded wash.
    with b.transform((-.698,.14,.344),.32):
        with b.transform((-.038,-.039,.0005),.265):
            b.box((0,0,.04),(.167,.081,.026),'oak',bevel=.009,tint=.702)
            for i in range(-6,7):
                for j in range(-2,3):
                    x,y=i*.0117,j*.0132
                    b.cyl((x*1.105,y*1.151,-.001),(x,y,.032),.0065,'straw',
                          n=7,r2=.0046,tint=.549+.122*cos(i-j*3))
                    if j==0:
                        b.cyl((x,y,.052),(x,y,.0535),.0027,'timber',n=7,tint=.602)
            grip=[(-.056,0,.052),(-.045,0,.073),(-.02,0,.083),
                  (.024,0,.082),(.048,0,.07),(.056,0,.052)]
            band=smooth(grip,3)
            _sheet(b,[[(p.x,y,p.z) for y in (-.017,.017)] for p in band],'leather',1.12,flip=True)
            for y in (-.017,.017):
                b.rope([(p.x,y,p.z) for p in band],.0029,'leather',n=5,tint=.676)
            for s in (-1,1):
                b.cyl((s*.06,0,.052),(s*.06,0,.057),.005,'brass',n=8)
        with b.transform((.064,.058,.015),-.184):
            b.box((0,0,0),(.122,.077,.037),'tallow',bevel=.011,tint=(1.24,1.265,1.08))
            for i in (-1,1):
                b.rope([(-.016,.024*i,.0185),(.008,.021*i,.0184),(.036,.023*i,.0186)],
                       .00097,'tallow',n=4,tint=.756)
    # Tiny puddles pick up lamp reflections in the low joints by the hem.
    for j,(x,y,r) in enumerate(((-.233,-.426,.061),(-.203,-.506,.021),(-.29,-.462,.017),
                                  (-.143,-.427,.026),(-.369,-.312,.021),(-.317,-.395,.036))):
        points=[]
        for i in range(19):
            a=i*tau/19
            radius=r*(.94+.161*sin(3*a+j)+.081*cos(7*a-2*j))
            u=x+radius*cos(a)
            v=y+radius*sin(a)*.727
            points.append((u,v,ground(u,v)+.0009))
        c=(x,y,ground(x,y)+.0013)
        b.mesh([c]+points,[(0,1+i,1+(i+1)%19) for i in range(19)],'puddle',smooth=True)
    b.finish('Washday  •  Soaking linen and palm brush',HOMES,TUB,1.225)


def shutters():
    """Reversible pintles and a hanging ring on the yard-side inn window."""
    host=buildings.get(23839,(None,))[0]
    if host is None:
        return
    b=Batch()
    # Fitted to the two skewed leaves of the first back casement. The origin
    # of each local frame is the lower pivot. Host scale varies by frontage.
    axes=[
        ((3.235704,10.997781,.868228),((.999912,.013697,-.005482),
          (-.022190,.999767,-.004701),(-.004824,-.001059,1.0))),
        ((2.123297,11.003495,.886482),((-.963321,-.268371,-.005482),
          (.276546,-.961015,-.004701),(.004394,.002255,1.0)))]
    for k,(p,m) in zip((-1,1),axes):
        with b.transform(p,Matrix(m),scale=(-k,-k,1)):
            for h in (.133*1.54238,.864*1.54238):
                # The closed leaf shows the reverse side of the clenched iron.
                y=.026 if k<0 else .067
                with b.transform((0,y,h)):
                    if k<0:
                        pair=[(-.018,.022),(-.081,.022),(-.093,.017),(-.186,.013),
                              (-.214,.011),(-.236,.024),(-.248,.025),(-.296,0)]
                        outline=pair+[(x,-v) for x,v in pair[-2::-1]]
                        front=[(x,.007,z) for x,z in outline]
                        back=[(x,-.001,z) for x,z in outline]
                        b.face(front[::-1],'iron',tint=.875)
                        for i in range(len(front)):
                            b.face([back[i-1],back[i],front[i],front[i-1]],'iron',tint=.684)
                        b.box((-.009,-.029,0),(.031,.074,.044),'iron',bevel=.005)
                    for x in (-.054,-.159,-.241):
                        z=.006 if k<0 else -.001
                        b.cyl((x,z-.001,0),(x,z+.004,0),.009,'iron',n=8,r2=.009)
                        b.ball((x,z+.004,0),(.0076,.0049,.0076),'rust',n=8,rings=4,tint=.46)
                    # Hinge caps, with a mushroomed tip and visible washer.
                    base=-.013 if k<0 else .001
                    for z in (-.051,.051):
                        b.cyl((.002,base,z-.011),(.002,base,z+.011),.019,'iron',n=10)
                    b.cyl((.002,base,-.068),(.002,base,.068),.011,'iron',n=10)
                    b.ball((.002,base,.066),(.016,.016,.011),'iron',n=10,rings=5)
            if k<0:
                with b.transform((-.399,.026,.645)):
                    # Faceted backplate, four small clinches and a loose drop handle.
                    outline=[(0,.089),(-.023,.056),(-.025,.036),(-.042,.021),(-.043,-.026),
                             (-.022,-.041),(0,-.079),(.025,-.042),(.04,-.029),(.041,.024),
                             (.025,.041),(.021,.057)]
                    a=[(x,-.0006,z) for x,z in outline]
                    c=[(x,.005,z) for x,z in outline]
                    b.face(c[::-1],'iron',.916)
                    for j in range(len(a)):
                        b.face([a[j-1],a[j],c[j],c[j-1]],'iron',.747)
                    for x,z in ((0,.056),(0,-.05),(.03,0),(-.03,0)):
                        b.ball((x,.005,z),(.005,.004,.005),'rust',n=7,rings=4,tint=.516)
                    b.cyl((0,.004,0),(0,.012,0),.026,'brass',n=14,r2=.021,tint=.432)
                    b.cyl((0,.011,.0),(0,.031,.0),.012,'iron',n=12)
                    b.cyl((0,.029,.0),(0,.037,.0),.02,'iron',n=12,r2=.016)
                    b.rope([(.051*sin(tau*t),.015+.007*cos(tau*t),
                             -.072+.054*cos(tau*t)) for t in samples(33)],.0074,'iron',n=8)
                    for i in range(-2,3):
                        x=i*.009
                        z=-.072-.054*sqrt(1-(x/.051)**2)
                        b.cyl((x-.0038,.008,z),(x+.0039,.008,z),.0084,'brass',n=8,tint=.546)
    ob=b.finish('Copper lane  •  Inn shutter irons',HOMES)
    ob.parent=host


def build(plan):
    stern_warp()
    fender()
    traces()
    end_gate()
    woolens()
    washday()
    shutters()
