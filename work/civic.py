"""Public buildings set on the surveyed squares, in metres, front door at (0, 0)."""

from math import atan2, cos, hypot, pi, sin, sqrt, tau
from random import Random

from kit import Batch, instance


COLLECTION = "04  |  Civic buildings  ·  市政与钟楼"


class Site:
    def __init__(self, x, y, a, length, width, kind, index):
        self.x, self.y = x, y
        self.angle = a-pi/2
        self.length, self.width = length, width
        self.kind, self.index = kind, index
        self.objects = []

    def place(self, data, name, loc=(0,0,0), rot=0):
        x,y,z = loc
        a = self.angle
        world = (self.x+x*cos(a)-y*sin(a),self.y+x*sin(a)+y*cos(a),z)
        if isinstance(data,Batch):
            data = data.data(name)
        ob = instance(data,name,COLLECTION,loc=world,rot=a+rot)
        self.objects.append(ob)
        return ob


def build(sites):
    objects = []
    for i,entry in enumerate(sites):
        site = Site(*entry,i)
        if site.kind=="minster":
            minster(site)
        elif site.kind=="guild":
            guild(site)
        elif site.kind=="granary":
            granary(site)
        elif site.kind=="watch":
            watch(site)
        objects.extend(site.objects)
    return objects


def quad(b,x0,x1,y,z0,z1,mat,tint=1):
    if min(z1-z0,x1-x0) > .0001:
        b.face([(x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1)],mat,tint=tint,
               uv=[(x0,z0),(x1,z0),(x1,z1),(x0,z1)])


def arch(r, spring, rise, n=8):
    """Two circular arcs with vertical tangents at the springing line."""
    offset = (rise*rise-r*r)/(2*r)
    arc = atan2(rise,offset)
    left = [(offset-(r+offset)*cos(j*arc/n),spring+(r+offset)*sin(j*arc/n))
            for j in range(n+1)]
    left[-1] = (0,spring+rise)
    return left+[(-x,z) for x,z in reversed(left[:-1])]


def reveal(b, span, floor, top, sill, r, spring, rise, material="ashlar",
           depth=.51, shade=1, n=8, inside=False):
    """A real door or window hole with stone reveals and a load-bearing spandrel."""
    path = arch(r,spring,rise,n)
    for y in ((0,depth) if inside else (0,)):
        quad(b,-span/2,-r,y,floor,top,material,shade)
        quad(b,r,span/2,y,floor,top,material,shade)
        quad(b,-r,r,y,floor,sill,material,shade)
        for (x,z),(u,v) in zip(path,path[1:]):
            b.face([(x,y,z),(u,y,v),(u,y,top),(x,y,top)],material,tint=shade,
                   uv=[(x,z),(u,v),(u,top),(x,top)])
    path = [(-r,sill),*path,(r,sill)]
    for (x,z),(u,v) in zip(path,path[1:]):
        b.face([(x,0,z),(x,depth,z),(u,depth,v),(u,0,v)],"stone",tint=.889)
    b.face([(-r,0,sill),(r,0,sill),(r,depth,sill),(-r,depth,sill)],"stone",tint=.91)


def stone_ring(b,r,spring,rise,width,y,thickness,mat="sandstone",n=8,seed=23):
    """Radiating arch stones with mortared joints and exposed soffits."""
    inner,outer = arch(r,spring,rise,n),arch(r+width,spring,rise+width,n)
    rand = Random(seed)
    for i in range(2*n):
        a,c,d,e = inner[i],inner[i+1],outer[i+1],outer[i]
        def inset(p,q):
            return p[0]*.982+q[0]*.018,p[1]*.982+q[1]*.018
        profile = (inset(a,c),inset(c,a),inset(d,e),inset(e,d))
        face = y+rand.uniform(-.009,.008)
        verts = [(x,t,z) for t in (face,y+thickness) for x,z in profile]
        sides = [(j,(j+1)%4,(j+1)%4+4,j+4) for j in range(4)]
        b.mesh(verts,[(0,1,2,3),(7,6,5,4),*sides],mat,tint=rand.uniform(.73,1.1))


def moulding(b,r,spring,rise,y,rad,mat="sandstone",n=8):
    b.rope([(x,y,z) for x,z in arch(r,spring,rise,n)],rad,mat,n=6)


def ring(b,x,y,z,r,tube,mat,segments=36,sides=6,tint=1):
    verts, faces = [], []
    for j in range(segments):
        a = tau*j/segments
        for i in range(sides):
            v = tau*i/sides
            radius = r+tube*cos(v)
            verts.append((x+radius*cos(a),y+tube*sin(v),z+radius*sin(a)))
            k = j*sides+i
            nxt = j*sides+(i+1)%sides
            faces.append((k,nxt,(nxt+sides)%(segments*sides),(k+sides)%(segments*sides)))
    b.mesh(verts,faces,mat,tint=tint,smooth=True)


def lathe(b,profile,material,n=16,tint=1):
    verts, faces = [], []
    for j,(z,r) in enumerate(profile):
        for i in range(n):
            verts.append((r*cos(tau*i/n),r*sin(tau*i/n),z))
            if j:
                p,q=(j-1)*n+i,(j-1)*n+(i+1)%n
                faces.append((p,q,q+n,p+n))
    b.mesh(verts,faces,material,tint=tint,smooth=True)


def pillar(b,x,y,z,height,r,material="sandstone",detail=True):
    b.cyl((x,y,z+.153),(x,y,z+height-.126),r,material,n=10,r2=r*.891)
    for v,size,scale in ((.099,.213,1.567),(.249,.114,1.25),
                         (height-.176,.102,1.27),(height-.052,.131,1.588)):
        b.cyl((x,y,z+v-size/2),(x,y,z+v+size/2),r*scale,material,n=8,tint=.93)
    if detail:
        b.cyl((x,y,z+.302),(x,y,z+.371),r*1.182,"stone",n=12,r2=r*.968)
        b.cyl((x,y,z+height-.278),(x,y,z+height-.185),r,"stone",n=12,r2=1.248*r)


def lancet(b,span,height,sill,spring,radius,seed,mat="ashlar",lower=.3):
    """Paired lancets, leaded glass, and a quatrefoil in the pointed head."""
    r = radius
    rise = r*1.583
    reveal(b,span,lower,height,sill,r,spring,rise,mat,depth=.483,n=9)
    stone_ring(b,r-.026,spring,rise,.186,-.106,.207,n=9,seed=seed)
    moulding(b,r+.164,spring,rise+.173,-.114,.039,"stone",n=9)
    for k in (-1,1):
        b.box((k*(r+.064),-.027,(spring+sill)/2),(.176,.182,spring-sill+.062),
              "sandstone",bevel=.016,tint=.898)
        b.cyl((k*(r-.019),.127,sill),(k*(r-.019),.127,spring),.073,"sandstone",n=8)
    b.box((0,-.056,sill-.082),(r*2+.581,.386,.163),"sandstone",bevel=.022)
    b.box((0,.061,sill-.161),(r*2+.279,.337,.102),"stone",bevel=.012)
    # The metal came lies in front of separate tinted panes.
    rng = Random(seed)
    tints = ((.696,1.032,1.321),(.817,.77,1.317),(1.55,.69,.432),
             (.524,.818,1.31),(.531,1.163,.769),(1.264,1.131,.88))
    rows = max(3,round((spring-sill)/.72))
    for i in range(4):
        x = r*(i-2)*.5
        for j in range(rows):
            z0 = sill+(spring-sill)*j/rows
            z1 = sill+(spring-sill)*(j+1)/rows
            tone = rng.choice(tints)
            quad(b,x,x+r*.5,.397,z0,z1,"glass",tone)
            b.beam((x,.376,z0),(x+r*.5,.376,z1),.015,.016,"iron")
            b.beam((x+r*.5,.373,z0),(x,.373,z1),.015,.018,"iron")
    for i in (1,3):
        b.box((r*(i-2)*.5,.346,(sill+spring)/2),(.036,.089,spring-sill),"iron")
    for j in range(1,rows):
        z = sill+(spring-sill)*j/rows
        b.box((0,.312,z),(r*2,.117,.034),"iron",tint=.71)
    path = arch(r,spring,rise,9)
    for i,((x,z),(u,v)) in enumerate(zip(path,path[1:])):
        b.face([(0,.397,spring),(u,.397,v),(x,.397,z)],"glass",tint=tints[i%len(tints)])
    b.box((0,.181,(sill+spring)/2),(.154,.31,spring-sill+.055),"sandstone",bevel=.022)
    for k in (-1,1):
        with b.transform(loc=(k*r/2,0,0)):
            moulding(b,r*.485,spring,r*.731,.154,.071,"sandstone")
            b.cyl((0,.33,spring),(0,.33,spring+r*.738),.019,"iron",n=5)
    center = spring+r*.981
    ring(b,0,.139,center,r*.39,.055,"sandstone",segments=18)
    for i in range(4):
        angle = i*pi/2
        ring(b,r*.182*cos(angle),.125,center+r*.182*sin(angle),
             r*.147,.028,"stone",segments=10,sides=5)
    b.box((0,.168,sill+.108),(.276,.386,.227),"stone",bevel=.02)


def foundation(b,x0,x1,y0,y1,base=.624):
    x,y = (x0+x1)/2,(y0+y1)/2
    w,d = x1-x0,y1-y0
    b.box((x,y,base/2-.263),(w+.33,d+.33,base+.538),"vault",tint=.69)
    b.box((x,y,base-.079),(w+.46,d+.46,.178),"stone",bevel=.031,tint=.91)


def plinth_steps(b,w,height,depth,n):
    for j in range(n):
        y = -depth*(n-j-.5)/n
        z = height*(j+1)/n
        b.box((0,y,z/2-.148),(w+(n-j)*.181,depth/n+.032,z+.295),
              "stone",bevel=.027,tint=.796+j*.149/n)
        b.box((0,y-depth/n*.459,z-.024),(w+(n-j)*.185,.123,.073),
              "sandstone",bevel=.013,tint=.82)


def lantern(b,x,y,z):
    b.box((x,y-.01,z+.177),(.114,.129,.429),"iron")
    b.beam((x,y,z+.316),(x,y-.539,z+.316),.034,.037,"iron")
    b.beam((x,y-.042,z+.036),(x,y-.332,z+.316),.027,.034,"iron")
    b.cyl((x,y-.46,z-.174),(x,y-.46,z+.098),.113,"light",n=6,r2=.136,tint=.729)
    b.cyl((x,y-.46,z+.097),(x,y-.46,z+.307),.176,"iron",n=6,r2=.027)
    b.cyl((x,y-.46,z-.289),(x,y-.46,z-.167),.037,"iron",n=6,r2=.151)
    for j in range(6):
        a = j*pi/3
        b.cyl((x+.119*cos(a),y-.46+.119*sin(a),z-.182),
              (x+.14*cos(a),y-.46+.14*sin(a),z+.107),.011,"iron",n=5)


def clock(radius):
    b = Batch()
    r = radius
    b.cyl((0,.012,0),(0,-.139,0),r,"iron",n=64,tint=(.35,.54,.933))
    for scale,tube,mat in ((1.07,.053,"sandstone"),(.975,.032,"brass"),
                           (.912,.012,"gold"),(.625,.016,"brass"),(.188,.018,"gold")):
        ring(b,0,-.14,0,r*scale,r*tube,mat,segments=52)
    for j in range(60):
        a = tau*j/60
        x,z = sin(a),cos(a)
        reach = .884 if j%5==0 else .911
        b.beam((x*r*reach,-.159,z*r*reach),(x*r*.951,-.159,z*r*.951),
               .022,.015*r,"gold")
    numerals = ("XII","I","II","III","IV","V","VI","VII","VIII","IX","X","XI")
    strokes = {
        "I": ((0,-1,0,1),(-.25,1,.25,1),(-.25,-1,.25,-1)),
        "V": ((-.573,1,0,-1),(0,-1,.573,1)),
        "X": ((-.532,1,.532,-1),(-.532,-1,.532,1)),
    }
    for i,word in enumerate(numerals):
        a = i*tau/12
        widths = [(.63 if letter=="I" else 1.31) for letter in word]
        cursor = -sum(widths)/2
        def point(t,s):
            return (r*(t*cos(a)+s*sin(a)),-.167,r*(-t*sin(a)+s*cos(a)))
        for width,letter in zip(widths,word):
            center = cursor+width/2
            for x,y,u,v in strokes[letter]:
                b.beam(point((center+x)*.079,.765+y*.093),
                       point((center+u)*.079,.765+v*.093),.021,.019*r,"gold")
            cursor += width
    for t,length,width,offset in ((3.7/12,.58,.053,.225),(.7,.792,.037,.292)):
        a = tau*t
        x,z = sin(a),cos(a)
        b.beam((-x*r*.132,-offset,-z*r*.132),(x*r*length,-offset,z*r*length),
               .047,r*width,"gold")
        b.ball((x*r*length*.748,-offset,z*r*length*.748),r*width*1.082,"gold",n=8,rings=4)
        b.face([(x*r*length,-offset,z*r*length),
                ((x*(length-.152)+z*.078)*r,-offset,(z*(length-.152)-x*.078)*r),
                ((x*(length-.105))*r,-offset,z*(length-.105)*r),
                ((x*(length-.152)-z*.078)*r,-offset,(z*(length-.152)+x*.078)*r)],"gold")
    b.cyl((0,-.16,0),(0,-.348,0),r*.082,"brass",n=16)
    b.ball((0,-.336,0),r*.069,"gold",n=10,rings=5)
    return b.data("Clockwork · 15h42")


def spire(b,profile,mat="slate",n=8,phase=pi/8,ribs="copper",tint=1):
    """Folded metal, clay, or slate roof with continuous hip flashings."""
    for i in range(n):
        a,c = tau*i/n+phase,tau*(i+1)/n+phase
        direction,other = (cos(a),sin(a)),(cos(c),sin(c))
        v = 0
        points = []
        for j,(z,r) in enumerate(profile):
            left = (r*direction[0],r*direction[1],z)
            right = (r*other[0],r*other[1],z)
            half = r*sin(pi/n)
            if j:
                end = v+hypot(z-pz,(r-pr)*cos(pi/n))
                b.face([l0,r0,right,left],mat,tint=tint,
                       uv=[(-w0,v),(w0,v),(half,end),(-half,end)])
                v = end
            points.append(left)
            l0,r0,w0,pz,pr = left,right,half,z,r
        if ribs:
            b.rope(points,.045 if profile[0][1]>1 else .022,ribs,n=6,tint=.86)
    b.face(list(reversed([(profile[0][1]*cos(tau*i/n+phase),
                           profile[0][1]*sin(tau*i/n+phase),profile[0][0])
                          for i in range(n)])),"timber",tint=.69)
    b.face([(profile[-1][1]*cos(tau*i/n+phase),
             profile[-1][1]*sin(tau*i/n+phase),profile[-1][0]) for i in range(n)],mat)


def vane(b,z,size=1):
    with b.transform(loc=(0,0,z),rot=.42,scale=size):
        b.cyl((0,0,-.164),(0,0,1.458),.042,"iron",n=8,r2=.027)
        b.ball((0,0,.114),.247,"brass",n=16,rings=9)
        b.ball((0,0,1.31),.09,"gold",n=10,rings=5)
        b.cyl((0,0,1.324),(0,0,1.695),.058,"brass",n=8,r2=.002)
        b.beam((-.724,0,.827),(.962,0,.827),.038,.054,"iron")
        b.face([(-.943,0,.827),(-.516,0,1.066),(-.614,0,.827),(-.516,0,.588)],"gold")
        b.face([(.217,0,1.051),(1.098,0,1.166),(.811,0,.831),
                (1.098,0,.581),(.217,0,.673)],"brass")


def bell(b,z,size):
    with b.transform(loc=(0,0,z),scale=size):
        lathe(b,[(0,.879),(.064,.931),(.153,.938),(.219,.801),(.303,.734),
                 (.537,.562),(.836,.471),(1.145,.427),(1.235,.369),(1.308,.157),
                 (1.327,.031)],"brass",n=20,tint=(.597,.714,.621))
        b.cyl((0,0,.051),(0,0,.064),.865,"char",n=20,tint=.31)
        b.cyl((0,0,-.129),(0,0,.183),.075,"iron",n=8)
        b.ball((0,0,-.154),.149,"iron",n=10,rings=6)
        for z,r in ((.286,.776),(.337,.728),(.918,.482),(1.004,.472)):
            b.cyl((0,0,z),(0,0,z+.031),r,"brass",n=20,tint=.741)
        for x in (-.158,.158):
            b.box((x,0,1.402),(.104,.181,.339),"iron")


def rose(b,r,y,z,petals=10):
    """A stone wheel with tracery at two depths and coloured leaded lights."""
    b.cyl((0,y+.112,z),(0,y+.061,z),r,"glass",n=48,tint=(.67,.937,1.6))
    for scale,tube,offset,mat in ((1.068,.087,-.02,"stone"),(1,.044,-.111,"sandstone"),
                                  (.915,.039,-.016,"sandstone"),(.337,.034,-.06,"stone"),
                                  (.253,.019,-.068,"brass")):
        ring(b,0,y+offset,z,r*scale,r*tube,mat,segments=42)
    for j in range(petals):
        a = tau*j/petals
        dx,dz = cos(a),sin(a)
        center = r*.656
        x1,z1 = center*dx,z+center*dz
        radius = center*sin(pi/petals)
        ring(b,x1,y-.034,z1,radius,.046*r,"sandstone",segments=13,sides=5,tint=.94)
        b.cyl((x1,y+.036,z1),(x1,y+.009,z1),radius*.834,"glass",n=12,
              tint=((2.432,.628,.412) if j%2 else (.52,.938,2.188)))
        b.beam((r*.318*dx,y-.043,z+r*.318*dz),
               ((center-radius)*dx,y-.043,z+(center-radius)*dz),
               r*.093,r*.083,"sandstone")
        b.beam((r*.93*dx,y-.025,z+r*.93*dz),
               ((center+radius)*dx,y-.025,z+(center+radius)*dz),r*.053,r*.048,"stone")
    for j in range(3):
        a = tau*j/3 + pi/2
        ring(b,r*.121*cos(a),y-.052,z+r*.121*sin(a),r*.1,.019*r,"brass",segments=13)


def entry(b,w,height,y,mat="wood",detail=True):
    """Pair of oak leaves, strap hinges and punched ironwork."""
    rng = Random(int(w*91))
    for k in (-1,1):
        n = max(4,round(w/.464))
        for j in range(n):
            x = k*(j+.5)*w/(2*n)
            b.box((x,y,height/2),(w/(2*n)-.004,.11,height),
                  mat,bevel=.009 if detail else 0,tint=rng.uniform(.761,1.141))
        b.box((k*.034,y-.081,height/2),(.066,.067,height),"timber",tint=.88)
        for frac in (.136,.473,.882):
            z = height*frac
            b.box((k*w*.319,y-.076,z),(w*.336,.047,.085),"iron")
            if detail:
                for j in (.188,.292,.389,.453):
                    b.ball((k*w*j,y-.108,z),(.021,.017,.021),"iron",n=6,rings=3)
                for q in (-1,1):
                    b.beam((k*w*.246,y-.076,z),(k*w*.173,y-.076,z+q*.144),
                           .038,.038,"iron")
        b.box((k*.183,y-.086,1.101),(.166,.056,.314),"iron")
        b.cyl((k*.183,y-.172,1.171),(k*.183,y-.112,1.171),.041,"brass",n=8)
        ring(b,k*.183,y-.159,1.094,.081,.015,"brass",segments=12,sides=5)


def portal(b):
    reveal(b,7.1,.707,7.522,.711,2.461,3.782,3.157,"ashlar",.932,n=12)
    with b.transform(loc=(0,0,.712)):
        entry(b,3.651,3.072,.776,"timber")
    b.box((0,.621,3.788),(3.737,.422,.237),"sandstone",bevel=.031)
    path = arch(1.85,3.774,2.562,12)
    b.face([(x,.707,z) for x,z in reversed(path)],"stone",tint=.746)
    with b.transform(loc=(0,.637,0)):
        rose(b, .87,0,4.849,8)
    for i in range(3):
        x = 1.786+.233*i
        y = .476-.302*i
        rise = 2.527+i*.221
        stone_ring(b,x,3.779,rise,.233,y,.317,n=12,seed=119+i*31)
        moulding(b,x+.11,3.779,rise+.093,y-.058,.074,"sandstone",n=12)
        for k in (-1,1):
            b.box((k*(x+.116),y+.161,2.236),(.237,.329,3.084),"stone",tint=.851)
            pillar(b,k*(x+.036),y-.069,.712,3.067,.126)
    for k in (-1,1):
        x = k*2.589
        b.box((x,-.122,2.316),(.48,.478,3.189),"ashlar",bevel=.029,tint=.827)
        b.box((x,-.139,3.78),(.678,.563,.188),"sandstone",bevel=.026)
        b.box((x,-.14,.973),(.711,.671,.506),"stone",bevel=.042,tint=.779)
        lantern(b,x,-.334,2.948)
        b.beam((k*2.768,-.118,3.818),(0,-.118,7.219),.284,.226,"stone",bevel=.025)
        b.beam((k*2.841,-.159,3.857),(0,-.159,7.353),.276,.113,"sandstone",bevel=.012)
    b.cyl((0,-.181,7.209),(0,-.181,7.826),.14,"sandstone",n=8,r2=.037)
    b.ball((0,-.181,7.708),.116,"brass",n=8,rings=4)
    plinth_steps(b,5.573,.721,1.78,5)


def rose_wall(b):
    floor,top,center,r = 7.522,13.082,10.29,1.951
    quad(b,-3.55,-r,0,floor,top,"ashlar")
    quad(b,r,3.55,0,floor,top,"ashlar")
    for j in range(24):
        a,c = pi*j/24,pi*(j+1)/24
        x,u = -r*cos(a),-r*cos(c)
        for sign in (-1,1):
            z,v = center+sign*r*sin(a),center+sign*r*sin(c)
            end = floor if sign<0 else top
            b.face([(x,0,z),(u,0,v),(u,0,end),(x,0,end)][::sign],"ashlar")
            b.face([(x,0,z),(x,.361,z),(u,.361,v),(u,0,v)][::sign],"stone")
    rose(b,r,.179,center,12)
    for radius,tube,y,mat in ((1.953,.104,.04,"sandstone"),(2.131,.129,-.026,"stone"),
                              (2.267,.047,-.098,"sandstone")):
        ring(b,0,y,center,radius,tube,mat,segments=52)
    for j in range(24):
        a = j*tau/24
        x,z = 2.184*cos(a),center+2.184*sin(a)
        b.ball((x,-.128,z),(.064,.058,.064),"sandstone",n=6,rings=3)


def corner(b,x,y,base,top,step,seed,material="sandstone",cut=.43):
    rng = Random(seed)
    n = round((top-base)/step)
    dh = (top-base)/n
    sx,sy = (1 if x>=0 else -1),(1 if y>=0 else -1)
    for i in range(n):
        dx,dy = (cut,cut*.614) if i%2 else (cut*.614,cut)
        z = base+(i+.5)*dh
        b.box((x-sx*(dx*.5-.077),y-sy*(dy*.5-.077),z),
              (dx+.018,dy+.018,dh-.012),material,bevel=.012,tint=rng.uniform(.789,1.071))


def buttress(b, top, w, projection, foot=.66, tall=False):
    """Stepped setback with a sloping coping and a drip edge on each stage."""
    z = foot
    stages = (.288,.594,.837,1.) if tall else (.283,.692,1.)
    for j,p in enumerate(stages):
        depth = projection*(1-.179*j)
        width = w*(1-.071*j)
        end = foot+(top-foot)*p
        b.box((0,-depth*.5+.034,(z+end)/2),(width,depth+.098,end-z),
              "ashlar",bevel=.022,tint=.928)
        b.box((0,-depth*.5,end-.133),(width+.128,depth+.142,.161),
              "sandstone",bevel=.018,tint=.966)
        b.box((0,-depth*.5,end+.036),(width+.129,depth+.139,.228),
              "stone",rot=(.226,0,0),bevel=.022,tint=.723)
        z = end
    b.box((0,-projection/2,foot*.5-.235),(w+.237,projection+.261,foot+.547),
          "vault",bevel=.032,tint=.723)
    b.box((0,-projection/2,foot+.216),(w+.206,projection+.238,.463),
          "vault",bevel=.025,tint=.819)
    b.box((0,-projection/2,foot+.497),(w+.163,projection+.196,.127),
          "stone",bevel=.019,tint=.859)


def square_course(b,wide,z,h,projection,mat="stone",shade=.937):
    b.box((0,0,z),(wide+2*projection,wide+2*projection,h),mat,
          bevel=min(.033,h*.19),tint=shade)


def tower_shaft(site):
    b = Batch()
    center = 3.55
    foundation(b,-3.55,3.55,-3.55,3.55,.708)
    for i in range(4):
        a = i*pi/2
        with b.transform(loc=(center*sin(a),-center*cos(a),0),rot=a):
            if i==0:
                portal(b)
                rose_wall(b)
                b.box((0,-.087,7.544),(6.793,.296,.169),"stone",bevel=.018)
                for k in (-1,1):
                    with b.transform(loc=(k*3.154,0,0)):
                        buttress(b,17.93,.742,.989,.717,True)
            elif i==2:
                quad(b,-3.55,3.55,0,.705,13.082,"ashlar")
            else:
                with b.transform(loc=(-1.073 if i==1 else 1.073,0,0)):
                    lancet(b,4.954,13.082,3.114,8.606,1.43,167+i,lower=.705)
                if i==1:
                    quad(b,1.404,3.55,0,.705,13.082,"ashlar")
                else:
                    quad(b,-3.55,-1.404,0,.705,13.082,"ashlar")
                with b.transform(loc=(-3.142 if i==1 else 3.142,0,0)):
                    buttress(b,17.942,.743,.966,.714,True)
            quad(b,-3.55,3.55,0,13.082,18.337,"ashlar",.941)
            for j in range(-2,3):
                if i==2 or (i==1 and j>0) or (i==3 and j<0):
                    continue
                x = j*.999
                with b.transform(loc=(x,-.076,0)):
                    path = arch(.367,16.23,.622,5)
                    b.face([(-.367,0,13.79),(.367,0,13.79),*[(u,0,z) for u,z in reversed(path)]],
                           "vault",tint=.643)
                    moulding(b,.383,16.227,.63,-.046,.061,"sandstone",n=6)
                    for k in (-1,1):
                        b.box((k*.38,-.029,15.012),(.111,.153,2.475),"sandstone",tint=.91)
                    if j%2==0:
                        quad(b,-.103,.103,-.013,14.218,15.876,"black",.891)
                    b.box((0,-.047,13.742),(.926,.246,.137),"stone",bevel=.018,tint=.937)
    for x in (-3.55,3.55):
        for y in (-3.55,3.55):
            corner(b,x,y,.789,18.231,.414,round(100*x+117*y))
    for z,h,p,mat in ((13.087,.203,.189,"sandstone"),
                      (13.233,.129,.234,"stone"),(18.159,.305,.165,"stone"),
                      (18.376,.141,.273,"sandstone")):
        square_course(b,7.1,z,h,p,mat)
    b.box((0,0,20.643),(6.573,6.573,4.559),"ashlar",tint=.944)
    for x in (-3.291,3.291):
        for y in (-3.291,3.291):
            corner(b,x,y,18.433,22.796,.396,round(91*x+17*y),cut=.619)
    square_course(b,6.572,18.471,.168,.336,"stone")
    square_course(b,6.572,22.778,.224,.166,"sandstone")
    square_course(b,6.572,22.958,.152,.311,"stone")
    site.place(b,"Minster · West stair, portal and rose",(0,center,0))
    dial = clock(1.749)
    for i in range(4):
        a = i*pi/2
        site.place(dial,"Minster · Copper and gold dial",
                   (3.301*sin(a),center-3.301*cos(a),20.652),a)


def belfry(site):
    b = Batch()
    width = 6.219
    for i in range(4):
        a = i*pi/2
        with b.transform(loc=(width*.5*sin(a),-width*.5*cos(a),0),rot=a):
            for k in (-1,1):
                with b.transform(loc=(k*width*.25,0,0)):
                    reveal(b,width/2,22.984,27.596,23.244,.937,25.744,1.42,
                           "ashlar",depth=.547,n=8,inside=True)
                    stone_ring(b,.941,25.744,1.415,.188,-.1,.216,n=8)
                    for d in (-1,1):
                        pillar(b,d*1.01,-.073,23.238,2.504,.117,detail=False)
                    b.box((0,-.063,23.23),(2.418,.351,.143),"sandstone",bevel=.02)
                    for j in range(8):
                        b.box(((j-3.5)*.227,.213,23.506),(.041,.052,.591),"iron")
                    b.box((0,.215,23.841),(1.904,.074,.061),"iron")
            for j in range(9):
                x = (j-4)*.721
                b.box((x,-.144,27.398),(.262,.482,.344),"stone",bevel=.025,tint=.923)
                b.beam((x,-.013,27.009),(x,-.426,27.649),.173,.151,"sandstone")
    for x in (-1.392,1.392):
        b.box((x,0,25.907),(.248,5.723,.297),"timber")
        for y in (-1.394,1.394):
            with b.transform(loc=(x,y,0)):
                bell(b,24.324,1.017)
    b.box((0,0,25.942),(5.672,.236,.287),"timber")
    square_course(b,width,27.618,.256,.526,"stone")
    square_course(b,width,27.804,.161,.673,"sandstone")
    square_course(b,width,27.927,.123,.583,"granite")
    for i in range(4):
        a = i*pi/2
        with b.transform(loc=(3.475*sin(a),-3.475*cos(a),0),rot=a):
            for j in range(15):
                x = (j-7)*.411
                b.box((x,0,28.399),(.078,.076,.903),"iron")
                if j%3==1:
                    b.ball((x,0,28.914),.084,"brass",n=6,rings=4)
            for z in (28.066,28.78,28.86):
                b.box((0,0,z),(6.943,.077,.073),"iron")
            x = 3.438
            b.box((x,0,28.626),(.536,.531,1.362),"ashlar",bevel=.018)
            b.box((x,0,29.284),(.673,.674,.142),"sandstone",bevel=.015)
            with b.transform(loc=(x,0,0)):
                spire(b,[(29.327,.474),(29.605,.283),(30.857,.04)],"copper",4,pi/4)
                b.ball((0,0,30.877),.087,"brass",n=8,rings=4)
    b.cyl((0,0,27.971),(0,0,28.362),3.322,"timber",n=8)
    spire(b,[(28.229,3.557),(28.572,3.146),(29.054,2.893),
             (37.502,.348),(38.417,.112)],"slate",tint=(.438,.524,.618))
    for i in range(4):
        a = i*pi/2
        with b.transform(loc=(2.62*sin(a),-2.62*cos(a),0),rot=a):
            b.box((0,.352,29.576),(.734,.837,1.146),"copper",tint=.761)
            quad(b,-.247,.247,-.074,29.114,29.948,"char")
            for j in range(5):
                b.box((0,-.1,29.21+.144*j),(.518,.106,.064),"copper",rot=(.39,0,0))
            with b.transform(loc=(0,.325,0)):
                spire(b,[(30.142,.716),(31.646,.041)],"copper",4,pi/4)
    vane(b,38.42,1.144)
    site.place(b,"Minster · Open bell chamber & west needle",(0,3.55,0))


def saddle(b,half,y0,y1,eave,ridge,seed,material="tile",sag=.072,steps=True):
    r = Random(seed)
    length = y1-y0
    pitch = (ridge-eave)/half
    metres = hypot(half,ridge-eave)
    rows = max(1,round(metres/.32))
    count = rows if steps else 1
    split = max(1,round(length/1.42)) if steps else 1
    for side in (-1,1):
        with b.transform(loc=(0,(y0+y1)/2,0),rot=side*pi/2):
            offset = r.uniform(0,2.56)
            for j in range(count):
                y = -half+half*j/count
                y2 = -half+half*(j+1)/count
                v = j*.32*rows/count
                v2 = (j+1)*.32*rows/count
                for i in range(split):
                    x0 = length*(i/split-.5)
                    x1 = length*((i+1)/split-.5)
                    drop0 = sag*sin(pi*i/split)**2
                    drop1 = sag*sin(pi*(i+1)/split)**2
                    z = ridge+y*pitch
                    z2 = ridge+y2*pitch
                    lip = .026 if steps else 0
                    a = (x0,y,z-drop0+lip)
                    c = (x1,y,z-drop1+lip)
                    tone = r.uniform(.548,.742)
                    b.face([a,c,(x1,y2,z2-drop1),(x0,y2,z2-drop0)],
                           material,tint=(tone,1.193*tone,1.331*tone),
                           uv=[(x0+offset,v),(x1+offset,v),(x1+offset,v2),(x0+offset,v2)])
                    if steps:
                        b.face([(x0,y,z-drop0-.006),(x1,y,z-drop1-.006),c,a],"clay",tint=.731)
            b.face([(-length/2,0,ridge-.144),(length/2,0,ridge-.144),
                    (length/2,-half,eave-.144),(-length/2,-half,eave-.144)],"plank",tint=.67)
            for k in (-1,1):
                x = k*(length/2-.059)
                b.beam((x,-half,eave-.066),(x,0,ridge-.066),.172,.166,"timber")
                b.beam((x,-half,eave+.041),(x,0,ridge+.041),.221,.063,"clay",tint=.862)
            for i in range(split):
                x = length*(i/split-.5)
                u = length*((i+1)/split-.5)
                down = sag*sin(pi*i/split)**2
                down2 = sag*sin(pi*(i+1)/split)**2
                b.beam((x,-half+.071,eave-.117-down),(u,-half+.071,eave-.117-down2),
                       .156,.202,"timber",tint=.82)
                b.cyl((x,-half-.066,eave-.132-down),(u,-half-.066,eave-.132-down2),
                      .097,"copper",n=8,tint=.61)
    n = max(3,round(length/.481)) if steps else 1
    for j in range(n):
        y = y0+length*j/n
        z = ridge+.042-sag*sin(pi*j/n)**2
        end = ridge+.042-sag*sin(pi*(j+1)/n)**2
        b.cyl((0,y-.032,z),(0,y+length/n+.032,end),.142,"clay",r2=.112,n=8,tint=r.uniform(.65,1))


def rooflight(b,w,h,pitch,mat="plank"):
    a = w/2
    peak = h+w*.435
    b.face([(-a,0,0),(a,0,0),(a,0,h),(0,0,peak),(-a,0,h)],mat,tint=.863)
    quad(b,-w*.327,w*.327,-.031,.091,h-.103,"char",.485)
    for j in range(4):
        b.box((0,-.079,.179+j*(h-.271)/4),(w*.688,.124,.069),
              "wood",rot=(.47,0,0),tint=.762)
    for k in (-1,1):
        b.face([(k*a,0,0),(k*a,h/pitch+.174,h),(k*a,0,h)][::k],mat,tint=.68)
        b.box((k*a,-.037,h/2),(.106,.126,h+.044),"timber")
        b.beam((k*(a+.123),-.139,h-.073),(0,-.139,peak+.052),.116,.112,"timber")
        b.face([(k*(a+.116),-.181,h-.04),(k*(a+.116),h/pitch+.21,h-.04),
                (0,peak/pitch+.223,peak+.115),(0,-.181,peak+.115)][::k],"tile",tint=.821)
    b.cyl((0,-.212,peak+.127),(0,peak/pitch+.198,peak+.127),.086,"clay",n=6)
    b.box((0,-.056,.076),(w+.221,.229,.119),"wood",tint=.821)


def side_entry(b,span):
    reveal(b,span,.525,7.378,.714,1.214,3.188,1.907,"ashlar",depth=.611)
    stone_ring(b,1.161,3.188,1.904,.278,-.173,.311)
    moulding(b,1.276,3.188,2.011,-.216,.081)
    for k in (-1,1):
        pillar(b,k*1.212,-.182,.715,2.473,.129)
        lantern(b,k*1.571,-.064,3.168)
    path = arch(1.218,3.177,1.922)
    b.face([(x,.41,z) for x,z in reversed(path)],"plank",tint=.484)
    with b.transform(loc=(0,0,.713)):
        entry(b,2.431,2.481,.451,"wood")
    b.box((0,.213,3.192),(2.391,.413,.235),"sandstone",bevel=.028)
    for k in (-1,1):
        b.beam((k*1.641,-.17,3.17),(0,-.17,5.722),.289,.199,"stone",bevel=.019)
    plinth_steps(b,2.671,.718,1.314,4)
    lancet(b,span,11.883,7.846,9.317,.961,746,lower=7.378)


def nave(site):
    b = Batch()
    half = 7.994
    y0,y1 = 4.588,31.722
    length = y1-y0
    bay = length/6
    eave,ridge = 11.883,18.576
    foundation(b,-half,half,y0,y1,.682)
    for k in (-1,1):
        with b.transform(loc=(k*half,(y0+y1)/2,0), rot=k*pi/2):
            for j in range(6):
                with b.transform(loc=((j-2.5)*bay,0,0)):
                    if (k==1 and j==2) or (k==-1 and j==1):
                        side_entry(b,bay)
                    else:
                        lancet(b,bay,eave,2.262,8.409,1.358,202+j+11*k,lower=.667)
                        b.box((0,-.036,1.703),(bay,.225,.136),"stone",bevel=.013,tint=.838)
            for j in range(7):
                x = (j-3)*bay
                with b.transform(loc=(x,0,0)):
                    buttress(b,10.901,.864,1.186,.668)
                    b.box((0,-.358,11.251),(.524,.678,.511),"stone",bevel=.018,tint=.833)
                    b.box((0,-.398,11.551),(.647,.799,.168),"sandstone",bevel=.014)
            b.box((0,-.107,11.431),(length+.149,.231,.157),"stone",bevel=.02,tint=.893)
            b.box((0,-.143,11.766),(length+.283,.359,.267),"sandstone",bevel=.022,tint=.926)
            for j in range(37):
                x = (j-18)*(length-.22)/36
                b.box((x,-.179,11.581),(.196,.304,.208),"stone",bevel=.012)
            for j in (-1.81,1.81):
                x = j*bay
                b.rope([(x,-.562,eave-.29),(x,-.55,eave-.761),
                        (x,-.236,eave-1.08),(x,-.236,.811),(x,-.399,.429)],
                       .081,"copper",n=8,tint=.681)
                for z in (1.2,3.84,6.48,9.12):
                    b.cyl((x,-.236,z),(x,-.236,z+.104),.102,"iron",n=8)
                    b.box((x,-.091,z+.05),(.072,.22,.081),"iron")
        with b.transform(loc=(0,y0 if k==-1 else y1,0),rot=0 if k==-1 else pi):
            if k==-1:
                for s in (-1,1):
                    with b.transform(loc=(s*(half+3.55)/2,0,0)):
                        lancet(b,half-3.55,eave,2.753,8.336,1.252,39+s,lower=.665)
            else:
                quad(b,-half,half,0,.646,eave,"ashlar")
            b.face([(-half,0,eave),(half,0,eave),(0,0,ridge)],"ashlar",tint=.922)
            b.box((0,-.079,eave-.211),(half*2+.197,.278,.271),"sandstone",bevel=.022)
            for s in (-1,1):
                with b.transform(loc=(s*(half-.153),0,0)):
                    buttress(b,10.905,.84,.997,.667)
                b.beam((s*half,-.04,eave-.143),(0,-.04,ridge-.163),.271,.237,"stone")
    site.place(b,"Minster · Nave and six bays")
    roof = Batch()
    overhang = .427
    pitch = (ridge-eave)/half
    saddle(roof,half+overhang,y0-.326,y1+.224,eave-overhang*pitch+.067,ridge+.067,309)
    for k in (-1,1):
        for j in range(5):
            x = k*5.883
            y = y0+bay*(j+.998)
            z = ridge-.039-abs(x)*pitch
            with roof.transform(loc=(x,y,z),rot=k*pi/2):
                rooflight(roof,.827,.871,pitch)
    site.place(roof,"Minster · Clay nave roof")


def choir(site):
    b = Batch()
    radius = 5.799
    y0,center = 31.713,33.998
    eave,ridge = 10.901,16.092
    n = 5
    width = 2*radius*sin(pi/(2*n))
    distance = radius*cos(pi/(2*n))
    foundation(b,-radius,radius,y0,center,.658)
    for i in range(n):
        a = pi*(i+.5)/n
        x,y = cos(a)*distance, center+sin(a)*distance
        with b.transform(loc=(x,y,0),rot=a+pi/2):
            b.box((0,.091,.061),(width,.484,1.252),"vault",tint=.759)
            b.box((0,-.048,.661),(width+.123,.431,.154),"stone",bevel=.021)
            lancet(b,width,eave,2.443,7.699,1.091,400+i,lower=.665)
            b.box((0,-.096,eave-.181),(width+.239,.274,.216),"sandstone",bevel=.02)
            b.box((0,-.093,1.936),(width+.156,.246,.166),"stone",bevel=.015,tint=.873)
        points = []
        for t in (pi*i/n,pi*(i+1)/n):
            points.append(((radius+.256)*cos(t),center+(radius+.256)*sin(t),eave-.196))
        b.face([*points,(0,center,ridge)],"tile",tint=(.646,.779,.889),
               uv=[(-width/2,0),(width/2,0),(0,hypot(distance,ridge-eave))])
        b.cyl(points[0],(0,center,ridge),.106,"clay",n=8,tint=.837)
        b.beam(points[0],points[1],.149,.19,"timber",tint=.756)
    for i in range(n+1):
        a = pi*i/n
        with b.transform(loc=(radius*cos(a),center+radius*sin(a),0),rot=a+pi/2):
            buttress(b,10.18,.772,.943,.652)
    for k in (-1,1):
        with b.transform(loc=(k*radius,(y0+center)/2,0),rot=k*pi/2):
            quad(b,-(center-y0)/2,(center-y0)/2,0,.64,eave,"ashlar",.874)
            b.box((0,-.091,1.931),(center-y0,.24,.165),"stone",bevel=.017)
    saddle(b,radius+.256,y0,center,eave-.196,ridge,51,steps=False)
    with b.transform(loc=(0,center,ridge)):
        vane(b,0,.673)
    site.place(b,"Minster · Five-sided choir")


def minster(site):
    tower_shaft(site)
    belfry(site)
    nave(site)
    choir(site)


def arcade(b,span,r,sill,spring,ceiling,mat,seed):
    reveal(b,span,sill,ceiling,sill,r,spring,r,mat,depth=.651,n=8,inside=True)
    stone_ring(b,r-.036,spring,r,.211,-.109,.181,n=8,seed=seed)
    for k in (-1,1):
        pillar(b,k*(r+.086),-.064,sill,spring-sill,.166,detail=False)
        b.box((k*(r+.092),.116,spring),(.513,.682,.178),"sandstone",bevel=.026)
    b.box((0,-.072,spring+r+.117),(.342,.217,.319),"sandstone",bevel=.019)


def round_window(b,span,floor,ceil,sill,spring,r,wall,seed,shutters=False):
    reveal(b,span,floor,ceil,sill,r,spring,r,wall,depth=.29,n=5)
    stone_ring(b,r-.017,spring,r,.129,-.068,.141,n=5,seed=seed)
    profile = [(-r,.239,sill),(r,.239,sill)]
    profile.extend((x,.239,z) for x,z in reversed(arch(r,spring,r,5)))
    b.face(profile,"glass",tint=(.92,1.14,1.183))
    h = spring-sill
    for k in (-1,1):
        b.box((k*(r+.046),-.026,(spring+sill)/2),(.141,.147,h+.012),"sandstone",tint=.894)
        if shutters:
            angle = -.167*k
            with b.transform(loc=(k*(r+.118),-.114,sill),rot=angle):
                b.box((k*r*.449,0,h/2),(.896*r,.061,h),"shutter",tint=.829)
                for z in (.16,h-.16):
                    b.box((k*r*.445,-.048,z),(r*.918,.055,.096),"shutter",tint=.738)
    b.box((0,-.046,sill-.048),(2*r+.416,.28,.143),"stone",bevel=.016,tint=.913)
    b.box((0,.134,sill+h*.5+r*.482),(.074,.092,h+r*.979),"wood",tint=.762)
    for z in (spring,sill+h*.513):
        b.box((0,.147,z),(2*r,.096,.079),"wood",tint=.812)
    for a in (.25*pi,.75*pi):
        b.beam((0,.162,spring),(r*cos(a),.162,spring+r*sin(a)),.039,.041,"wood",tint=.741)


def gated_bay(b,span,top,r,mat,floor=.473):
    spring = floor+2.251
    reveal(b,span,floor,top,floor,r,spring,r,mat,depth=.525,n=8)
    with b.transform(loc=(0,0,floor)):
        entry(b,r*2,spring-floor,.327,"wood",detail=False)
    b.face([(x,.273,z) for x,z in reversed(arch(r,spring,r))],"glass",tint=.871)
    b.box((0,.152,spring),(2*r,.203,.131),"timber",tint=.761)
    for i in range(1,8):
        a = i*pi/8
        b.beam((0,.226,spring),(r*cos(a),.226,spring+r*sin(a)),.047,.049,"oak",tint=.846)
    stone_ring(b,r-.043,spring,r,.207,-.102,.194,n=8)
    for k in (-1,1):
        b.box((k*(r+.048),-.03,(floor+spring)/2),(.167,.209,spring-floor),
              "sandstone",bevel=.014,tint=.922)


def council_lantern(site):
    b = Batch()
    y = 4.29
    width = 5.282
    b.box((0,0,14.991),(width,width,5.684),"ashlar",tint=1.097)
    for z,h,p in ((15.015,.191,.117),(15.146,.103,.176),(17.721,.234,.197),(17.911,.121,.343)):
        square_course(b,width,z,h,p,"sandstone")
    dial = clock(1.033)
    for i in range(4):
        a = i*pi/2
        site.place(dial,"Council · Brass dial",((width/2+.031)*sin(a),
                   y-(width/2+.031)*cos(a),16.436),a)
        with b.transform(loc=(2.257*sin(a),-2.257*cos(a),0),rot=a):
            arcade(b,4.513,1.08,17.976,19.513,21.127,"lime",36+i)
        for k in (-1,1):
            with b.transform(loc=(width/2*sin(a),-width/2*cos(a),0),rot=a):
                b.box((k*2.282,-.063,16.412),(.32,.257,2.483),"sandstone",bevel=.028)
    bell(b,18.427,1.129)
    b.box((0,0,20.216),(3.642,.29,.289),"timber")
    square_course(b,4.513,21.113,.237,.217)
    square_course(b,4.513,21.281,.121,.366,"sandstone")
    spire(b,[(21.295,2.684),(21.653,2.343),(22.381,2.279),
             (23.119,1.857),(23.674,1.03),(23.837,.689),(24.331,.342),
             (24.572,.113)],"copper",n=8,tint=(.836,.881,.761))
    vane(b,24.578,.887)
    site.place(b,"Council · Street clock and bell",(0,y,0))


def stepped_gable(b,w,top,rise):
    n = 7
    dh = rise/n
    for j in range(n):
        span = w*(1-j/n)
        z = top+j*dh
        b.box((0,.061,z+dh*.501),(span,.497,dh+.025),"brick",
              tint=(.851,.894,.896))
        if j%2 or j==n-1:
            b.box((0,.049,z+dh),(span+.134,.627,.142),"sandstone",bevel=.019,tint=.913)
        else:
            for s in (-1,1):
                b.box((s*(span/2-w/(4*n)),.049,z+dh),(w/(2*n)+.146,.627,.142),
                      "sandstone",bevel=.018,tint=.923)
        for s in (-1,1):
            x = s*(span*.5-.134)
            b.box((x,-.139,z+dh*.5),(.208,.189,dh+.02),"stone",bevel=.012,tint=.926)
    for j in range(3):
        z = top+.34+2*j*dh
        for i in range(-2+j,3-j):
            x = i*1.929
            quad(b,x-.297,x+.297,-.213,z,z+1.002,"char",.726)
            b.box((x,-.219,z+.521),(.071,.079,1.022),"wood")
            b.box((x,-.232,z-.064),(.848,.216,.134),"sandstone",bevel=.017)
            for s in (-1,1):
                b.beam((x+s*.433,-.211,z+.962),(x,-.211,z+1.297),
                       .127,.129,"sandstone")
    with b.transform(loc=(0,0,top+rise+.061)):
        vane(b,0,.681)


def city_standard(b,x,z,key):
    b.cyl((x-.759,-.337,z),(x+.759,-.337,z),.045,"brass",n=7)
    for k in (-1,1):
        a = x+k*.65
        b.beam((a,0,z+.083),(a,-.342,z),.067,.069,"iron")
        b.ball((x+k*.762,-.337,z),.069,"brass",n=8,rings=4)
    rows,cols = 23,12
    vertices = []
    faces = {"ground":[],"border":[]}
    def surface(t,f):
        px = x + t*1.04 + .126*f*f + .071*f*sin(5*f+key)
        py = -.337 + .068*sin(17*t+2*f) - .173*sin(f*pi) - .136*f*f
        pz = z - 5.442*f - (.814-1.628*abs(t))*max(0,(f-.86)/.14)
        return px,py,pz
    for j in range(rows+1):
        f = j/rows
        for i in range(cols+1):
            t = i/cols-.5
            vertices.append(surface(t,f))
            if not i or not j:
                continue
            p = j*(cols+1)+i
            group = "border" if i in (1,cols) or j in (2,3,rows-2) else "ground"
            faces[group].append((p-cols-2,p-1,p,p-cols-1))
    b.mesh(vertices,faces["ground"],"blue",tint=(.668,.833,.957),smooth=True)
    b.mesh(vertices,faces["border"],"canvas",tint=(.89,.708,.33),smooth=True)
    for i in range(3):
        a = i*tau/3+pi/2
        points=[]
        for j in range(19):
            t = .149*cos(a)+.142*cos(j*tau/18)
            f = (1.667-.149*sin(a)-.142*sin(j*tau/18))/5.442
            px,py,pz = surface(t,f)
            points.append((px,py-.014,pz))
        b.rope(points,.018,"canvas",n=5,tint=(.87,.638,.313))


def guild(site):
    w,d = site.width-.361,site.length-.286
    b = Batch()
    hall = d>30
    lower = "ashlar" if hall else "brick"
    upper = "lime" if hall else "ochre"
    arcade_depth = 3.572
    levels = (.477,4.979,8.554,12.206)
    foundation(b,-w/2,w/2,0,d,.481)
    plinth_steps(b,w-.281,.482,1.238,3)
    for j in (-1,0,1):
        with b.transform(loc=(j*w/3,0,0)):
            arcade(b,w/3,1.641,.481,2.795,levels[1],lower,31+j)
            if j:
                lantern(b,j*1.913,-.074,3.567)
        with b.transform(loc=(j*w/3,arcade_depth,0)):
            gated_bay(b,w/3,levels[1],1.142 if not j else 1.351,lower)
            lantern(b,1.67,0,3.29)
    b.box((0,d/2,levels[1]-.093),(w-.112,d-.139,.162),"plank",tint=.841)
    for k in (-1,1):
        with b.transform(loc=(k*w/2,arcade_depth/2,0),rot=k*pi/2):
            arcade(b,arcade_depth,1.113,.48,2.828,levels[1],lower,119+k)
        bays = 8 if hall else 7
        unit = (d-arcade_depth)/bays
        for j in range(bays):
            y = arcade_depth+(j+.5)*unit
            with b.transform(loc=(k*w/2,y,0),rot=k*pi/2):
                if j==bays-2:
                    gated_bay(b,unit,levels[1],.994,lower)
                    plinth_steps(b,2.144,.473,.976,3)
                else:
                    round_window(b,unit,levels[0],levels[1],1.523,3.338,.73,lower,401+j)
        with b.transform(loc=(k*w/2,d/2,0),rot=k*pi/2):
            for j in range(1,10):
                x = (j-5)*d/10
                b.box((x,-.058,8.55),(.228,.217,7.168),"sandstone",bevel=.024,tint=.837)
                b.box((x,-.087,11.953),(.342,.294,.239),"stone",bevel=.013)
    with b.transform(loc=(0,d,0),rot=pi):
        for j in range(5):
            with b.transform(loc=((j-2)*w/5,0,0)):
                if j==2:
                    gated_bay(b,w/5,levels[1],1.016,lower)
                    plinth_steps(b,2.309,.473,1.184,3)
                else:
                    round_window(b,w/5,levels[0],levels[1],1.351,3.492,.682,lower,j+37)
    for i in range(4):
        a = pi*i/2
        length = w if i%2==0 else d
        n = 5 if i%2==0 else 10
        unit = length/n
        for j in range(n):
            with b.transform(loc=(w/2*sin(a),d/2*(1-cos(a)),0),rot=a):
                with b.transform(loc=((j+.5-n*.5)*unit,0,0)):
                    for floor in (1,2):
                        z,top = levels[floor:floor+2]
                        round_window(b,unit,z,top,z+.647,z+2.226,
                                     .731 if floor==1 else .604,upper,53+3*i+j+floor,
                                     shutters=not hall and floor==2 and (j+i)%3!=2)
    for z in levels[1:]:
        b.box((0,d/2,z-.087),(w+.249,d+.249,.203),"sandstone",bevel=.031)
        b.box((0,d/2,z+.046),(w+.398,d+.398,.118),"stone",bevel=.017,tint=.949)
    with b.transform(loc=(0,d/2,0)):
        for x in (-w/2,w/2):
            for y in (-d/2,d/2):
                corner(b,x,y,.548,levels[-1]-.139,.419,round(x+y*8))
    if hall:
        for i in range(4):
            a=i*pi/2
            length=w if i%2==0 else d
            with b.transform(loc=(w/2*sin(a),d/2*(1-cos(a)),0),rot=a):
                b.box((0,.209,12.863),(length,.533,1.309),"ashlar",tint=.964)
                b.box((0,.093,13.496),(length+.051,.718,.171),"sandstone",bevel=.021)
                for j in range(round(length/1.481)):
                    x = (j+.5-round(length/1.481)/2)*1.481
                    b.box((x,.206,13.748),(.827,.512,.411),"ashlar",tint=.881)
                    b.box((x,.181,13.959),(.96,.599,.111),"stone",bevel=.012)
                x = length/2-.337
                with b.transform(loc=(x,.336,0)):
                    for j in range(4):
                        side=.693+j*.193
                        b.box((0,0,10.451+.136*j),(side,side,.141),
                              "stone",bevel=.012,tint=.819+j*.026)
                    b.box((0,0,12.727),(1.38,1.381,3.617),"ashlar",bevel=.013)
                    square_course(b,1.384,14.537,.184,.137,"sandstone")
                    spire(b,[(14.603,1.109),(15.92,.05)],"copper",4,pi/4)
        for k in (-1,1):
            city_standard(b,k*w*.302,11.972,k)
        for y,k in ((.379,1),(d-.379,-1)):
            b.face([(-w/2,y,12.33),(w/2,y,12.33),(0,y,15.155)][::k],"ashlar",tint=.858)
        saddle(b,w/2-.174,.326,d-.326,12.419,15.197,891,steps=False)
        site.place(b,"Council · Arcade and battlemented hall")
        council_lantern(site)
    else:
        top = levels[-1]
        rise = 6.831
        for y,angle in ((0,0),(d,pi)):
            with b.transform(loc=(0,y,0),rot=angle):
                stepped_gable(b,w+.279,top,rise)
        saddle(b,w/2+.275,.076,d-.076,top+.029,top+rise-.274,141)
        pitch = (rise-.303)/(w/2+.275)
        for k in (-1,1):
            for j in range(4):
                x = k*w*.361
                with b.transform(loc=(x,d*(j+.522)/4,top+rise-.322-abs(x)*pitch),rot=k*pi/2):
                    rooflight(b,1.292,1.068,pitch)
        site.place(b,"Guildhall · Market loggia and stepped gables")


def hatch(b,w,h,paint,opened=False):
    quad(b,-w/2,w/2,-.026,0,h,"char",.357)
    for k in (-1,1):
        b.box((k*(w/2+.058),-.052,h/2),(.121,.164,h+.078),"timber",tint=.874)
        with b.transform(loc=(k*(w/2+.006),-.111,.019),rot=(k*2.863 if opened else 0)):
            for j in range(3):
                b.box((-k*w*(j+.5)/6,0,h*.482),(w/6-.006,.067,h-.036),paint,
                      tint=.763+.081*j)
            for z in (h*.167,h*.81):
                b.box((-k*w/4,-.05,z),(w/2,.056,.079),"timber")
                b.box((-k*w*.127,-.085,z),(w*.274,.016,.041),"iron")
            b.beam((-k*.044,-.041,h*.169),(-k*(w/2-.043),-.041,h*.811),
                   .06,.078,paint,tint=.856)
    b.box((0,-.069,-.058),(w+.379,.236,.136),"stone",bevel=.014,tint=.812)
    b.box((0,-.049,h+.073),(w+.363,.226,.154),"timber",tint=.93)


def loading_arm(b,z):
    b.box((0,-.814,z),(.224,1.962,.217),"wood",bevel=.018,tint=.877)
    b.beam((0,-.014,z-1.062),(0,-1.242,z-.087),.144,.159,"timber")
    for k in (-1,1):
        b.beam((k*.19,-1.469,z-.418),(k*.115,-1.469,z+.117),
               .067,.079,"iron")
    b.cyl((-.13,-1.47,z-.326),(.13,-1.47,z-.326),.207,"wood",n=12)
    b.cyl((-.196,-1.47,z-.326),(.196,-1.47,z-.326),.048,"iron",n=8)
    b.rope([(0,-1.646,2.115),(0,-1.661,z-.258),(0,-1.49,z-.121),
            (0,-1.264,z-.256),(.707,-.287,z-3.716)],.019,"rope",n=6)
    b.box((.707,-.136,z-3.716),(.124,.358,.187),"iron")
    ring(b,0,-1.637,2.034,.088,.022,"iron",segments=12)


def granary(site):
    b=Batch()
    w,d=site.width-.522,site.length-.379
    tall=w>10.8
    wall="flaking" if tall else "lime"
    paint="russet" if tall else "wood"
    levels = (.463,3.983,7.196,10.175) if tall else (.463,3.983,7.216)
    top = levels[-1]
    foundation(b,-w/2,w/2,0,d,.469)
    for j,(z,end) in enumerate(zip(levels,levels[1:])):
        mat = wall if j else "rubble"
        b.box((0,d/2,(z+end)/2),(w,d,end-z),mat,tint=.871)
        b.box((0,d/2,end-.083),(w+.159,d+.159,.201),"timber",tint=.802)
        for k in (-1,1):
            with b.transform(loc=(k*w/2,d/2,z),rot=k*pi/2):
                n = round(d/3.15)
                for i in range(n):
                    with b.transform(loc=((i+.5-n/2)*d/n,0,.946)):
                        hatch(b,1.012,1.246,paint,(j+i)%3==0)
                for i in range(n+1):
                    x=(i/n-.5)*d
                    b.box((x,-.019,(end-z)/2),(.139,.167,end-z),"timber",tint=.826)
                    if j and i in (0,n):
                        b.beam((x,-.061,end-z-.156),
                               (x+(.959 if i==0 else -.959),-.062,end-z-1.113),
                               .136,.139,"timber")
            with b.transform(loc=(0,0 if k<0 else d,z),rot=0 if k<0 else pi):
                with b.transform(loc=(0,0,.062)):
                    hatch(b,2.617 if j==0 else 1.783,2.685 if j==0 else 2.137,paint)
                if not j:
                    lantern(b,1.961,-.08,2.347)
                for s in (-1,1):
                    x=s*w*.337
                    with b.transform(loc=(x,0,.944)):
                        hatch(b,1.144,1.263,paint,(j+k+s)%4==0)
                    x=s*w*.202
                    b.box((x,-.061,(end-z)/2),(.169,.193,end-z),"timber",tint=.83)
        if j:
            b.box((0,-.426,z-.047),(2.579,.92,.154),"plank",tint=.733)
            for k in (-1,1):
                b.beam((k*1.015,0,z-.766),(k*1.015,-.804,z-.112),.125,.151,"timber")
                b.box((k*1.197,-.77,z+.486),(.122,.137,1.082),"timber")
                b.box((k*1.196,-.341,z+.951),(.108,.931,.116),"timber")
    plinth_steps(b,3.295,.463,.915,3)
    with b.transform(loc=(0,d,0),rot=pi):
        plinth_steps(b,3.295,.463,.916,3)
    rise = w*.529
    for y,a in ((0,0),(d,pi)):
        with b.transform(loc=(0,y,top),rot=a):
            b.face([(-w/2,0,0),(w/2,0,0),(0,0,rise)],"plank",tint=.673)
            for k in (-1,1):
                b.beam((0,-.059,rise),(k*w/2,-.059,0),.165,.171,"timber")
                b.box((k*w*.111,-.046,rise*.358),(.139,.171,rise*.719),"timber")
            b.box((0,-.063,rise*.448),(w*.579,.202,.148),"timber")
            with b.transform(loc=(0,0,.242)):
                hatch(b,1.376,1.936,paint,True)
    loading_arm(b,top+rise*.636)
    pitch = rise/(w/2)
    saddle(b,w/2+.28,-.292,d+.292,top-.28*pitch+.078,top+rise+.078,388+site.index)
    for k in (-1,1):
        for i in range(5):
            x = k*w*.358
            with b.transform(loc=(x,d*(i+.5)/5,top+rise-abs(x)*pitch),rot=k*pi/2):
                rooflight(b,1.365,.899,pitch)
    site.place(b,"Granary · Upper hoist and louvres")


def watch(site):
    b = Batch()
    w,d = site.width-.62,site.length-.458
    variant = site.index%3
    tower = (6.251,6.823,7.052)[variant]
    tower_y = tower/2
    low = 4.684
    high = (12.011,14.136,13.037)[variant]
    mat = ("brick","ashlar","rubble")[variant]
    cap = "tile" if variant!=1 else "slate"
    foundation(b,-tower/2,tower/2,0,tower,.452)
    with b.transform(loc=(0,tower_y,0)):
        for i in range(4):
            a = i*pi/2
            with b.transform(loc=(tower/2*sin(a),-tower/2*cos(a),0),rot=a):
                if i==0:
                    gated_bay(b,tower,low,1.197,mat,.457)
                    for k in (-1,1):
                        lantern(b,k*1.831,-.067,2.747)
                else:
                    quad(b,-tower/2,tower/2,0,.435,low,mat,.918)
                for course in range(2):
                    base=low+(high-low)*course/2
                    top=base+(high-low)/2
                    if course==0:
                        quad(b,-tower/2,tower/2,0,base,top,mat,.952)
                        for x in (-.942,.942):
                            quad(b,x-.125,x+.125,-.027,base+1.194,top-.644,"black")
                            b.box((x,-.076,base+1.097),(.518,.172,.119),"sandstone")
                    else:
                        for k in (-1,1):
                            with b.transform(loc=(k*tower/4,0,0)):
                                round_window(b,tower/2,base,top,base+.834,top-1.462,
                                             .64,"ashlar",site.index*37+i)
            with b.transform(loc=((tower/2+.097)*sin(a),-(tower/2+.097)*cos(a),0),rot=a):
                arcade(b,tower+.194,1.143,high+.127,high+2.582,high+4.207,
                       "ashlar" if variant==1 else "lime",71+i)
                for j in range(-4,5):
                    b.box((j*.239,.212,high+.581),(.058,.075,.92),"iron")
                b.box((0,.207,high+1.039),(2.372,.085,.086),"iron")
                for j in range(-3,4):
                    b.box((j*.856,-.113,high-.169),(.256,.384,.423),"stone",bevel=.021)
        for x in (-tower/2,tower/2):
            for y in (-tower/2,tower/2):
                corner(b,x,y,.57,high-.272,.437,round(32*x+41*y),cut=.494)
        for z in (low,(high+low)/2,high):
            square_course(b,tower,z,.229,.236,"sandstone")
            square_course(b,tower,z+.145,.107,.298,"stone")
        square_course(b,tower,high+4.178,.209,.357,"stone")
        square_course(b,tower,high+4.329,.118,.456,"sandstone")
        radius=(tower/2+.489)*sqrt(2)
        spire(b,[(high+4.349,radius),(high+4.477,radius-.128),
                 (high+6.761,radius*.363),(high+6.922,.911)],
              cap,4,pi/4,"clay" if cap=="tile" else "copper",(.628,.787,.899))
        vane(b,high+6.959,.98)
    plinth_steps(b,3.124,.46,1.122,3)
    y0=tower-.217
    depth=d-y0
    foundation(b,-w/2,w/2,y0,d,.372)
    for k in (-1,1):
        with b.transform(loc=(k*w/2,(d+y0)/2,0),rot=k*pi/2):
            for j in (-1,1):
                with b.transform(loc=(j*depth/4,0,0)):
                    round_window(b,depth/2,.372,4.691,1.391,3.274,.691,"rubble",77+j)
    with b.transform(loc=(0,d,0),rot=pi):
        for j in range(-1,2):
            with b.transform(loc=(j*w/3,0,0)):
                if j==0:
                    gated_bay(b,w/3,4.687,.896,"rubble",.375)
                    plinth_steps(b,2.114,.379,1.108,3)
                else:
                    round_window(b,w/3,.37,4.689,1.374,3.288,.651,"rubble",61+j)
    quad(b,-w/2,w/2,y0,.372,4.691,"rubble")
    for k in (-1,1):
        x=k*w/2
        b.face([(x,y0,4.69),(x,d,4.69),(x,(y0+d)/2,7.702)][::k],"plank",tint=.791)
    with b.transform(loc=(0,(y0+d)/2,0),rot=pi/2):
        saddle(b,depth/2+.256,-w/2-.199,w/2+.199,4.512,7.754,821,steps=False)
    site.place(b,"Watch · Signal loggia and guard room")
