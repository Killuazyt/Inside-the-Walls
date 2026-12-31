"""Stone houses, market loggias and the prefecture of the eastern inner ward."""

from math import atan2, cos, exp, hypot, pi, sin, sqrt, tau
from random import Random

import bpy
import civic
import materials
from kit import Batch


smoke_points = {}


def townhouse(seed, width, depth, floors, kind="house", lod=1):
    if kind == "palace":
        return Prefecture(seed, width, depth, floors, lod).build()
    return Townhouse(seed, width, depth, floors, kind, lod).build()


def flat_reveal(b,span,base,top,r,sill,head,mat,depth,tint):
    """Punched masonry openings with a continuous height datum across the bay."""
    civic.quad(b,-span/2,-r,0,base,top,mat,tint)
    civic.quad(b,r,span/2,0,base,top,mat,tint)
    civic.quad(b,-r,r,0,base,sill,mat,tint)
    civic.quad(b,-r,r,0,head,top,mat,tint)
    for k in (-1,1):
        b.face([(k*r,0,sill),(k*r,0,head),(k*r,depth,head),
                (k*r,depth,sill)][::k],"stone",tint=.923)
    b.face([(-r,0,sill),(r,0,sill),(r,depth,sill),(-r,depth,sill)],"sandstone")
    b.face([(-r,depth,head),(r,depth,head),(r,0,head),(-r,0,head)],"stone",tint=.81)


def pediment(b,w,z,rise,depth=.249,stone="sandstone",ornate=False):
    """Projecting triangular entablature, with a deep cornice below the tympanum."""
    h = max(.069,min(.217,w*.045))
    a = w/2
    vertices = [(-a,0,z),(a,0,z),(0,0,z+rise),(-a,-depth,z),(a,-depth,z),(0,-depth,z+rise)]
    b.mesh(vertices,[(3,4,5),(2,1,0),(0,1,4,3),(1,2,5,4),(2,0,3,5)],stone,tint=.947)
    for k in (-1,1):
        b.beam((k*(a+h*.521),-depth,z),(0,-depth,z+rise+h*.034),
               depth*.563,h,stone,bevel=h*.104,tint=1.115)
        if ornate:
            b.beam((k*(a-h*.083),-depth,z-h*.899),(0,-depth,z+rise-h*.963),
                   depth*.293,h*.581,"stone",bevel=h*.083,tint=.912)
    b.box((0,-depth*.637,z-h*.518),(w+.147,depth*1.329,h*1.166),stone,bevel=h*.122)


def order(b,height,radius,mat,ornate=True):
    """Stone shaft with moulded plinth, entasis and an Ionic capital."""
    r = radius
    h = height
    b.box((0,0,r*.369),(r*3.159,r*3.159,r*.738),"stone",bevel=r*.077,tint=1.106)
    b.box((0,0,r*.856),(r*2.946,r*2.946,r*.267),mat,bevel=r*.041,tint=1.066)
    n = 16 if ornate else 10
    civic.lathe(b,[(r*.988,r*1.338),(r*1.138,r*1.398),(r*1.238,r*1.271),
                   (r*1.396,r*1.129),(r*1.44,r*1.188),(r*1.547,r*1.197),
                   (r*1.65,r),(h*.409,r*.987),(h-1.467*r,r*.852),
                   (h-r*1.421,r*.946),(h-r*1.323,r*.965),(h-r*1.238,r*.865),
                   (h-r*.928,r*.893),(h-r*.641,r*1.254),(h-r*.474,r*1.296)],
                mat,n=n,tint=.868 if mat=="marble" else 1.063)
    b.box((0,0,h-.315*r),(r*2.779,r*2.738,r*.354),mat,bevel=.037*r)
    b.box((0,0,h-.103*r),(r*3.077,r*3.012,r*.269),"stone",bevel=.041*r,tint=1.165)
    if ornate:
        for k in (-1,1):
            x = k*.966*r
            b.cyl((x,-1.172*r,h-.842*r),(x,1.172*r,h-.842*r),.391*r,mat,n=12,tint=1.012)
            for j in (-1,1):
                civic.ring(b,x,j*1.176*r,h-.841*r,r*.313,r*.065,
                           mat,segments=13,sides=5,tint=1.129)
                b.ball((x,j*1.179*r,h-.841*r),r*.139,mat,n=7,rings=4,tint=1.026)
        for j in range(15):
            a = j*tau/15
            b.cyl((r*.98*cos(a),r*.98*sin(a),1.724*r),
                  (r*.833*cos(a),r*.833*sin(a),h-1.552*r),r*.061,
                  mat,n=5,r2=r*.052,tint=1.08)


def pilaster(b,w,z0,z1,depth,mat,rich=False):
    h = z1-z0
    b.box((0,-depth*.449,z0+h/2),(w,depth,h),mat,bevel=.021 if rich else 0,tint=1.022)
    for z,span,d in ((z0+.193,w+.18,.319),(z1-.138,w+.247,.213)):
        b.box((0,-depth*.563,z),(span,depth+.137,d),mat,bevel=.016 if rich else 0,tint=.987)
    if rich:
        for v in (z0+.385,z1-.313):
            b.box((0,-depth*.603,v),(w+.119,depth+.117,.068),"stone",bevel=.009,tint=1.189)
        for k in (-1,1):
            b.box((k*.336*w,-depth*.957,z0+h/2),(.029,.037,h-.973),"sandstone",tint=.829)


def balcony(b,w,depth,z,style="iron",fancy=False):
    """Accessible stone balcony with either a turned balustrade or forged scrolls."""
    stone = style=="stone"
    mat = "sandstone" if stone else "iron"
    b.box((0,-depth*.454,z-.112),(w+.218,depth+.157,.213),"stone",bevel=.025,tint=1.004)
    b.box((0,-depth*.469,z-.013),(w+.317,depth+.218,.082),"sandstone",bevel=.016,tint=1.149)
    n = max(2,round(w/1.368)+1)
    for j in range(n):
        x = (j/(n-1)-.5)*(w-.367)
        b.box((x,-depth*.367,z-.291),(.267,depth*.873,.139),"sandstone",bevel=.015)
        b.beam((x,-.034,z-.733),(x,-depth*.733,z-.262),.163,.201,
               "stone",bevel=.019 if fancy else 0,tint=.921)
    def run(span,section):
        b.box((0,0,z+.958),(span+.056,.136 if stone else .053,.097 if stone else .068),mat)
        b.box((0,0,z+.134),(span+.023,.142 if stone else .038,.135 if stone else .046),mat)
        count = max(2,round(span/(.367 if stone else .229)))
        for j in range(count+1):
            x = (j/count-.5)*span
            if stone and (j==0 or j==count):
                b.box((x,0,z+.512),(.226,.231,.973),mat,bevel=.017)
                b.box((x,0,z+1.037),(.326,.311,.109),"stone",bevel=.012)
            elif stone:
                with b.transform(loc=(x,0,z)):
                    civic.lathe(b,[(.191,.102),(.269,.102),(.326,.059),(.389,.063),
                                  (.518,.113),(.718,.052),(.816,.046),(.892,.092),(.942,.095)],
                                mat,n=7,tint=1.038)
            else:
                b.box((x,0,z+.564),(.028,.031,.881),mat,tint=.879)
                if j%3==0:
                    b.ball((x,0,z+.836),.041,"brass",n=6,rings=3,tint=.889)
                if fancy and j<count and not section:
                    center = x+span/count*.5
                    points = [(center+.094*cos(i*tau/12),-.018,z+.532+.254*sin(i*tau/12))
                              for i in range(13)]
                    b.rope(points,.011,mat,n=4)
    with b.transform(loc=(0,-depth,0)):
        run(w,False)
    for k in (-1,1):
        with b.transform(loc=(k*w/2,-depth/2,0),rot=pi/2):
            run(depth,True)


def drape(b,w,height,key,mat):
    """A hanging, stitched silk standard shaped around its upper bar."""
    b.cyl((-w*.604,-.36,height),(w*.604,-.36,height),.035,"brass",n=8)
    for k in (-1,1):
        b.beam((k*w*.539,0,height+.063),(k*w*.539,-.348,height),.052,.054,"iron")
        b.ball((k*w*.62,-.36,height),.068,"brass",n=7,rings=4)
    rows,cols = 26,14
    vertices = []
    groups = [[],[]]
    def point(u,v):
        return (u*w+.116*v*sin(v*6+key)+.168*v*v,
                -.362-.137*v-.087*sin(pi*v)+.053*sin(19*u+key+.917*v),
                height*(1-v)-.727*(1-abs(u*2))*max(0,(v-.832)/.168))
    for j in range(rows+1):
        for i in range(cols+1):
            vertices.append(point(i/cols-.5,j/rows))
            if j and i:
                idx = j*(cols+1)+i
                trim = int(i in (1,cols) or j in (2,3,rows-1))
                groups[trim].append((idx-cols-2,idx-1,idx,idx-cols-1))
    for k,faces in enumerate(groups):
        indices = sorted({p for face in faces for p in face})
        ix = {p:i for i,p in enumerate(indices)}
        b.mesh([vertices[p] for p in indices],[tuple(ix[p] for p in f) for f in faces],
               "canvas" if k else mat,tint=(1,.719,.291) if k else .856,smooth=True)
    for i in range(3):
        a = tau*i/3+pi/2
        loop=[]
        for j in range(21):
            t = tau*j/20
            u = .151*cos(a)+.135*cos(t)
            v = .283-(.151*sin(a)+.135*sin(t))*w/height
            x,y,z = point(u,v)
            loop.append((x,y-.012,z))
        b.rope(loop,.018,"canvas",n=4,tint=(1,.747,.319))


def planter(b,x,y,z,size,seed,flowering=False):
    r = Random(seed)
    with b.transform(loc=(x,y,z),scale=size):
        civic.lathe(b,[(0,.251),(.083,.261),(.14,.148),(.273,.137),(.331,.299),
                       (.473,.39),(.567,.374),(.636,.391),(.72,.412)],"stone",n=12,tint=1.091)
        b.cyl((0,0,.705),(0,0,.727),.364,"soil",n=12)
        if flowering:
            from inner_life import InnerWorkshop
            nursery = InnerWorkshop(seed)
            nursery.b = b
            nursery.bouquet((0,0,.729),.353,.558,"tulip",14,
                            ((.649,.083,.044),(.861,.182,.113),(1.,.594,.336)))
            return
        for j in range(42):
            a = tau*j/42+r.uniform(-.236,.211)
            d = r.uniform(.096,.49)
            p,q = cos(a),sin(a)
            h = r.uniform(.24,.842)*(1-d)+.726
            origin = (.169*p,.169*q,.717)
            mid = (.62*d*p,.62*d*q,h-.031)
            tip = (d*p,d*q,h-r.uniform(.016,.143))
            b.mesh([origin,(mid[0]+q*.069,mid[1]-p*.069,h-.089),tip,
                    (mid[0]-q*.069,mid[1]+p*.069,h-.093),mid],
                   [(0,1,4),(1,2,4),(2,3,4),(3,0,4)],"leaf",tint=r.uniform(.521,1.131))
            if j%4==0:
                b.ball(mid,.045,"blossom",n=5,rings=3,tint=(1,.381,.241))


def louvres(b,w,h,mat,side,r,rich):
    face = side*w/2
    colour = r.uniform(.712,1.192)
    if rich:
        b.box((face,0,h/2),(w,.038,h),"char",tint=.743)
        for i in (0,1):
            b.box((side*(w-.052)*i+side*.026,-.011,h/2),(.063,.069,h+.011),
                  mat,tint=colour)
        for z in (.045,h/2,h-.045):
            b.box((face,-.014,z),(w,.079,.092),mat,tint=colour*.953)
        n = max(8,round(h/.096))
        for j in range(n):
            z = (j+.5)*h/n
            if abs(z-h/2)<.074 or z<.086 or z>h-.086:
                continue
            b.box((face,-.022,z),(w-.113,.034,h/n*.935),mat,rot=(-.491,0,0),
                  tint=colour*r.uniform(.82,1.097))
        for z in (.124,h-.124):
            b.cyl((0,-.025,z-.075),(0,-.025,z+.075),.024,"iron",n=6)
            b.box((face*.441,-.053,z),(w*.457,.022,.038),"iron")
    else:
        b.box((face,0,h/2),(w,.052,h),mat,tint=colour)
        for z in (.167,h*.5,h-.167):
            civic.quad(b,face-w/2,face+w/2,-.028,z-.033,z+.032,mat,colour*.729)


def fanlight(b,r,z,offset,mat="glass",frame="iron",rich=False):
    path = civic.arch(r,z,r,8 if rich else 5)
    b.face([(x,offset,h) for x,h in reversed(path)],mat,tint=(1.036,1.041,1.173))
    b.box((0,offset-.046,z),(2*r,.107,.076),frame,tint=.844)
    for i in range(1,6):
        a = i*pi/6
        b.beam((0,offset-.042,z),(r*cos(a),offset-.042,z+r*sin(a)),.031,.032,frame)
    if rich:
        civic.moulding(b,r*.318,z,r*.318,offset-.062,.023,"brass",n=5)
        b.ball((0,offset-.082,z+.031),.062,"brass",n=7,rings=4)


def crown_glass():
    """Thin blown glass with a shallow draw, faint colour and local waviness."""
    name = "Prefecture • Hand-blown glass"
    old = bpy.data.materials.get(name)
    if old:
        return old
    mat = bpy.data.materials.new(name)
    mat.diffuse_color=(.729,.861,.816,.23)
    mat.use_nodes=True
    g = materials.Graph(mat.node_tree)
    p = g.node("NewGeometry").outputs["Position"]
    draw = g.noise(g.vmath("MULTIPLY",p,(4.2,4.2,1.36)),1.77,4,.526,.419,"Draw lines")
    film = g.noise(p,36,3,.591,.256,"Old lime and dust")
    normal = g.bump(draw,.0027,.481)
    tint = g.node("Attribute",attribute_name="Patina").outputs["Vector"]
    rough = g.remap(film,.307,.794,.017,.083)
    lens = g.node("BsdfGlass",{"Color":tint,"Normal":normal,"IOR":1.496,"Roughness":rough})
    # A shadow ray through a thin pane loses roughly four per cent at
    # each surface. Camera and reflected rays trace the actual interfaces.
    transmitted = g.node("BsdfTransparent",{"Color":g.mul(tint,.961)})
    shadow = g.node("LightPath").outputs["Is Shadow Ray"]
    surface = g.node("MixShader",{0:shadow,1:lens.outputs[0],2:transmitted.outputs[0]})
    out = g.node("OutputMaterial",{"Surface":surface.outputs[0]})
    g.arrange(out)
    return mat


def reception_bay(b,r,sill,head,y,opened,lit,rand,top):
    """Lined window seat with a brass pole and two independently drawn curtains."""
    h = head-sill
    rod = y+(.998 if opened else rand.uniform(.231,.337))
    rear = rod+rand.uniform(1.532,2.273)
    w = r+.361
    base = sill-.061
    for k in (-1,1):
        b.box((k*w,(y+rear)/2,(base+top)/2),(.087,rear-y,top-base),"lime",tint=.594)
    b.box((0,rear,(base+top)/2),(2*w,.127,top-base),"glow" if lit else "plaster",
          tint=rand.uniform(.646,.993) if lit else rand.uniform(.287,.672))
    b.box((0,(y+rear)/2,base),(2*w,rear-y,.096),"oak",tint=.663)
    b.box((0,(y+rear)/2,top),(2*w,rear-y,.123),"lime",tint=.627)
    if rand.random()<.208:
        return
    b.cyl((-w,rod,head+.052),(w,rod,head+.052),.017,"brass",n=8,tint=.647)
    fabric = rand.choice(("canvas","sail","sail","blue","canvas"))
    colour = rand.uniform(.741,1.064)
    drop = rand.choice((.537,.786,.931,.973,.975))
    for k in (-1,1):
        span = rand.uniform(.426,1.042)
        pull = rand.uniform(.067,.429)
        phase = rand.uniform(.091,3.261)
        length = h*drop*rand.uniform(.959,1.011)
        points,faces,uv = [],[],[]
        n = 15
        for j in range(7):
            f = j/6
            sweep = .841+f*.153-pull*sin(f*pi*.811)**3
            for i in range(n+1):
                t = i/n
                a = t*22.413+phase+.837*f
                pleat = .047*sin(a)+.013*sin(a*2+.891)
                x = k*(r+.116-r*span*sweep*t)
                depth = rod+pleat*(1+.3*f)+.056*sin(f*3.66+phase)
                z = head+.054-length*f-.026*f*sin(a*.498)-.016*t*t
                points.append((x,depth,z))
                uv.append((t*r*span,f*length))
                if i and j:
                    p = j*(n+1)+i
                    faces.append((p-n-2,p-n-1,p,p-1)[::k])
        b.mesh(points,faces,fabric,uvs=uv,tint=colour,smooth=True)
        b.rope(points[-n-1:],.007,fabric,n=4,tint=colour*.701)


def glazing(b,r,sill,head,y,frame,quality,rand,airy=False,glow_rate=.033,lining=None):
    h = head-sill
    room = rand.random()
    mat = "glow" if room<glow_rate else "glass"
    shade = rand.uniform(.791,1.157)
    if quality==0:
        civic.quad(b,-r,r,y,sill,head,mat,shade)
        civic.quad(b,-.037,.037,y-.028,sill,head,frame,.881)
        civic.quad(b,-r,r,y-.038,sill+h*.58,sill+h*.58+.053,frame,.862)
        return
    if quality==1:
        civic.quad(b,-r,r,y,sill,head,mat,shade)
        b.box((0,y-.048,sill+h/2),(.056,.105,h),frame,tint=.79)
        for j in range(1,3):
            b.box((0,y-.037,sill+h*j/3),(r*2,.082,.048),frame,tint=.872)
        return
    # Keep the hinge side and angle independent of the evening lighting rate.
    opened = rand.choice((-1,1)) if airy and room>=.033 and rand.random()<.164 else 0
    if lining and not airy and lining[0].random()<.292:
        opened=lining[0].choice((-1,1))
    if opened:
        mat = "glass"
    if lining:
        pane = crown_glass()
    rows = 4 if h>2.09 else 3
    for k in (-1,1):
        a = -k*rand.uniform(.399,1.137) if k==opened else 0
        with b.transform(loc=(k*(r-.032),y,sill+.029),rot=a):
            w = r-.034
            for j in range(rows):
                tone = rand.uniform(.738,1.212)*shade
                z = (h-.059)*j/rows
                z1 = (h-.059)*(j+1)/rows
                fy = rand.uniform(-.006,.006)
                if lining:
                    angle = (lining[0].uniform(-.009,.009),0,-k*fy/w)
                    b.box((-k*w/2,fy/2,(z+z1)/2),(w-.017,.0043,z1-z-.021),
                          pane,rot=angle,tint=(.926+.035*tone,.957+.027*tone,.951+.023*tone))
                else:
                    b.face([(0,0,z),(-k*w,fy,z),(-k*w,fy,z1),(0,0,z1)][::-k],
                           mat,tint=tone)
            for j in range(rows+1):
                depth = .074 if j==0 or j==rows else .041
                b.box((-k*w/2,-.026,j*(h-.059)/rows),(w,.078,depth),frame,tint=.898)
            for frac in (0,.984):
                b.box((-k*w*frac,-.041,h/2),(.058,.094,h),frame,tint=.819)
            if rand.random()<.577:
                b.box((-k*w*.509,-.023,h/2),(.02,.037,h),frame,tint=.914)
            if k==opened:
                b.box((-k*w,-.091,h*.43),(.019,.043,.127),"brass")
    if lining:
        reception_bay(b,r,sill,head,y,opened,mat=="glow",*lining)
    elif opened:
        civic.quad(b,-r-.396,r+.396,1.81,sill-.433,head+.384,"plank",.338)
        points,faces = [],[]
        for j in range(8):
            f = j/7
            for i in range(15):
                t = i/14
                px = opened*(r+.02-t*r*(.841-.368*sin(f*3.41)))
                py = y+1.126+.054*cos(21*t+.56*f)-.143*f*f
                points.append((px,py,head+.064-(h+.166)*f))
                if j and i:
                    p = j*15+i
                    faces.append((p-16,p-1,p,p-15))
        b.mesh(points,faces,"canvas",tint=rand.uniform(.51,.99),smooth=True)


def window(b,bay,base,top,r,sill,head,style,quality,wall,tone,trim,frame,rand,
           shutter=None,access=False,glow_rate=.033,lining=None):
    """One masonry bay. Head is the flat lintel or the spring line of an arch."""
    rounded = style=="round"
    rich = quality==2
    depth = .319 if rounded else .238
    if rounded:
        civic.reveal(b,bay,base,top,sill,r,head,r,wall,depth,tone,
                     n=8 if rich else 5)
        fanlight(b,r,head,depth-.027,frame=frame,rich=rich)
        if rich:
            civic.stone_ring(b,r-.018,head,r,.161,-.074,.207,trim,n=8,
                             seed=rand.randrange(9000))
            civic.moulding(b,r+.154,head,r+.154,-.103,.037,"stone")
            b.box((0,-.092,head+r+.087),(.231,.202,.217),trim,bevel=.016,tint=1.112)
        elif quality:
            civic.moulding(b,r+.046,head,r+.046,-.023,.074,trim,n=5)
    else:
        flat_reveal(b,bay,base,top,r,sill,head,wall,depth,tone)
    glazing(b,r,sill,head,depth-.031,frame,quality,rand,
            airy=not access,glow_rate=glow_rate,lining=lining)
    if quality==0:
        civic.quad(b,-r-.113,r+.113,-.061,sill-.127,sill,trim,1.137)
        if shutter:
            for k in (-1,1):
                mid = k*(r*1.436+.128)
                civic.quad(b,mid-r*.426,mid+r*.426,-.043,sill,head,shutter,.88)
        return
    bevel = .011 if rich else 0
    for k in (-1,1):
        b.box((k*(r+.053),-.024,(sill+head)/2),(.145,.176,head-sill+.073),
              trim,bevel=bevel,tint=1.053)
        if rich:
            b.box((k*(r-.004),.053,(sill+head)/2),(.051,.173,head-sill),
                  "stone",tint=1.097)
            if rounded:
                b.box((k*(r+.047),-.069,head),(.223,.236,.104),trim,bevel=.013,tint=1.146)
    if not rounded:
        b.box((0,-.036,head+.066),(2*r+.268,.179,.147),trim,bevel=bevel,tint=1.087)
        if rich:
            b.box((0,-.067,head+.189),(2*r+.437,.242,.106),trim,bevel=.009,tint=1.074)
        if style=="gable":
            with b.transform(loc=(0,-.012,0)):
                pediment(b,2*r+.473,head+.306,.336,.22,trim)
        elif style=="brow" and rich:
            b.box((0,-.103,head+.269),(2*r+.531,.352,.084),"stone",bevel=.014,tint=1.292)
            for k in (-1,1):
                b.box((k*r,-.117,head+.091),(.116,.232,.301),trim,bevel=.012,tint=1.032)
    b.box((0,-.076,sill-.067),(2*r+.407,.349,.137),trim,bevel=bevel,tint=1.061)
    if rich and not access:
        for k in (-1,1):
            b.box((k*r*.828,-.081,sill-.177),(.138,.212,.133),trim,tint=.889)
    if shutter:
        closed = rand.random()<.113
        for k in (-1,1):
            angle = pi-.01 if closed else rand.uniform(.064,.552)
            if not closed and rich and rand.random()<.083:
                angle = rand.uniform(.611,2.711)
            with b.transform(loc=(k*(r+.064),-.168,sill+.015),rot=-k*angle):
                louvres(b,min(r*.941,(bay-2*r-.226)*.463),head-sill-.017,
                        shutter,k,rand,rich)


def cornice(b,span,z,depth,trim,quality,spacing=.382):
    b.box((0,-depth*.418,z-.114),(span,depth+.084,.198),
          trim,bevel=.023 if quality==2 else 0,tint=.919)
    b.box((0,-depth*.498,z+.023),(span+.052,depth+.122,.119),
          trim,bevel=.022 if quality==2 else 0,tint=1.122)
    if quality:
        b.box((0,-depth*.242,z-.413),(span,.612*depth,.111),"stone",tint=1.158)
        n = max(3,round(span/spacing))
        for j in range(n):
            x = span*((j+.5)/n-.5)
            b.box((x,-depth*.369,z-.289),(.144,depth*.74,.218),trim,tint=.903)
            if quality==2:
                b.box((x,-depth*.252,z-.387),(.169,depth*.56,.111),trim,tint=.867)


def rustication(b,span,z0,z1,mat,seed,width=.813):
    """Jointed, lightly chamfered blocks on the street storey."""
    rand = Random(seed)
    rows = max(1,round((z1-z0)/.394))
    dh = (z1-z0)/rows
    for j in range(rows):
        x = -span/2
        while x < span/2-.05:
            dx = min(span/2-x,rand.uniform(.78,1.162)*width)
            if x+dx>span/2-.23:
                dx = span/2-x
            b.box((x+dx*.5,-.029,z0+(j+.5)*dh),
                  (dx-.011,rand.uniform(.092,.132),dh-.009),mat,
                  bevel=rand.uniform(.016,.034),tint=rand.uniform(.781,1.123))
            x += dx


def loggia(b,span,start,top,depth,trim,wall,quality,seed):
    """An open, traversable arcade bay with a transverse stone vault."""
    r = span*.358
    spring = top-r-.632
    civic.reveal(b,span,start,top,start,r,spring,r,wall,depth=.612,
                 shade=1.031,n=9 if quality else 4,inside=quality>0)
    if not quality:
        return
    rich = quality==2
    civic.stone_ring(b,r-.024,spring,r,.243,-.121,.211,trim,n=9 if rich else 5,seed=seed)
    b.box((0,-.117,spring+r+.114),(.284,.237,.366),trim,bevel=.018,tint=1.179)
    for k in (-1,1):
        x = k*(r+span/2)*.5
        w = span/2-r
        def ledge(z,y,extra,depth,h,mat,shade,bevel=0):
            # The mitre is at the bay line. Overlapping two projecting halves
            # gives coplanar black triangles along the centre of the pier.
            b.box((x-k*extra*.25,y,z),(w+extra*.5,depth,h),mat,bevel=bevel,tint=shade)
        if rich:
            with b.transform(loc=(x,0,0)):
                rustication(b,w,start,spring,trim,seed+101*k,.992)
            ledge(spring-.176,.243,.124,.923,.083,"stone",1.034,.01)
            ledge(start+.363,.241,.127,.908,.083,trim,1.073,.011)
        ledge(spring-.051,.241,.191,.996,.152,trim,1.062)
        ledge(start+.139,.241,.152,.946,.293,"stone",1.019)
    if rich:
        civic.moulding(b,r+.225,spring,r+.225,-.132,.063,trim,n=9)
    path = civic.arch(r,spring,r,8 if rich else 4)
    for (x,z),(u,v) in zip(path,path[1:]):
        b.face([(x,.602,z),(x,depth,z),(u,depth,v),(u,.602,v)],"lime",tint=.896)
    for k in (-1,1):
        b.face([(k*r,.599,spring),(k*span/2,.599,spring),
                (k*span/2,depth,spring),(k*r,depth,spring)][::-k],"stone",tint=.918)
    if rich:
        civic.moulding(b,r,spring,r,.652,.071,"stone",n=9)
        civic.moulding(b,r,spring,r,depth-.093,.086,"sandstone",n=9)
        y = depth*.517
        z = spring+r
        b.cyl((0,y,z-.606),(0,y,z+.011),.016,"iron",n=6)
        b.cyl((0,y,z-.997),(0,y,z-.655),.146,"light",n=6,r2=.188,tint=.517)
        b.cyl((0,y,z-.691),(0,y,z-.529),.224,"iron",n=6,r2=.051)
        b.cyl((0,y,z-1.103),(0,y,z-.993),.029,"iron",n=6,r2=.187)
        for j in range(6):
            a = tau*j/6
            b.cyl((.151*cos(a),y+.151*sin(a),z-1.012),
                  (.186*cos(a),y+.186*sin(a),z-.667),.013,"brass",n=5)


def arched_door(b,span,base,top,r,wall,trim,wood,quality,seed,panelled=False):
    spring = min(top-r-.492,base+2.818)
    civic.reveal(b,span,base,top,base,r,spring,r,wall,
                 depth=.481,n=8 if quality else 4)
    if not quality:
        civic.quad(b,-r,r,.291,base,spring,wood,.753)
        b.face([(x,.294,z) for x,z in reversed(civic.arch(r,spring,r,4))],"glass")
        return
    rich = quality==2
    civic.stone_ring(b,r-.022,spring,r,.214,-.127,.209,trim,n=9 if rich else 5,seed=seed)
    fanlight(b,r,spring,.329,"glass","wood",rich)
    if panelled:
        for k in (-1,1):
            b.box((k*r/2,.372,(base+spring)/2),(r,.158,spring-base),wood,
                  bevel=.009,tint=.863)
            for p in (.039,.961):
                b.box((k*r*p,.263,(base+spring)/2),(.076,.094,spring-base),wood,
                      bevel=.008,tint=.687)
            for j in range(3):
                z=base+(.173+j*.324)*(spring-base)
                b.cyl((k*(r-.041),.201,z-.116),(k*(r-.041),.201,z+.128),
                      .038,"iron",n=8)
    else:
        with b.transform(loc=(0,0,base)):
            civic.entry(b,r*2,spring-base,.367,wood,detail=rich)
    b.box((0,-.141,spring+r+.143),(.276,.247,.298),trim,bevel=.019,tint=1.167)
    for k in (-1,1):
        with b.transform(loc=(k*(r+.134),0,0)):
            pilaster(b,.247,base,spring,.157,trim,rich)
    if rich:
        civic.moulding(b,r+.214,spring,r+.214,-.117,.061,trim,n=9)
        for k in (-1,1):
            for j in range(3):
                y = .213
                x = k*.489*r
                z = base+(j+.5)*(spring-base)/3
                w = r*.741
                h = (spring-base)/3-.184
                b.box((x,y+.043,z),(w,.087,h),wood,bevel=.026,tint=.789)
                b.box((x,y-.008,z),(w-.124,.056,h-.108),wood,bevel=.023,tint=.972)
            ring_y = .119
            civic.ring(b,k*r*.253,ring_y,base+1.198,.11,.021,"brass",segments=14)
            b.cyl((k*r*.253,ring_y,base+1.285),(k*r*.253,.281,base+1.285),
                  .051,"brass",n=9)


def signboard(b,x,height,kind,tint):
    """Cut out, double-faced shop signs on scrolled, wrought brackets."""
    with b.transform(loc=(x,-.018,height)):
        b.box((0,0,-.103),(.118,.209,.471),"iron")
        b.beam((0,.01,0),(0,-1.137,0),.047,.042,"iron")
        b.ball((0,-1.149,0),.072,"brass",n=7,rings=4)
        points = []
        for j in range(15):
            a = j*pi*1.61/14
            radius = .244-.141*j/14
            points.append((0,-.337+radius*cos(a),-.237+radius*sin(a)))
        b.rope([(0,-.035,-.144),*points],.019,"iron",n=5)
        for k in (-1,1):
            y = -.701+k*.222
            b.cyl((0,y,-.225),(0,y,.019),.012,"brass",n=6)
        for k in (-1,1):
            with b.transform(loc=(k*.046,-.701,-.562),rot=k*pi/2):
                b.cyl((0,.055,0),(0,-.008,0),.418,"timber",n=24,tint=.685)
                b.cyl((0,.003,0),(0,-.017,0),.373,"shutter",n=24,tint=tint)
                civic.ring(b,0,-.023,0,.364,.018,"brass",segments=24)
                if kind=="inn":
                    # Stylised pewter drinking vessel.
                    b.cyl((-.041,-.047,-.181),(-.041,-.047,.127),
                          .098,"brass",n=12,r2=.083)
                    b.cyl((-.041,-.047,.121),(-.041,-.047,.159),.111,"paint",n=12)
                    civic.ring(b,.064,-.049,-.012,.086,.022,"brass",segments=14)
                elif kind=="bank":
                    for j in range(3):
                        a = j*tau/3+pi/2
                        civic.ring(b,.114*cos(a),-.057,.114*sin(a),.122,.021,"gold",segments=16)
                else:
                    b.cyl((0,-.073,-.152),(0,-.073,.079),.098,"ceramic",n=9,r2=.131)
                    b.cyl((0,-.073,.079),(0,-.073,.157),.13,"brass",n=9,r2=.053)
                    b.cyl((0,-.073,.114),(0,-.073,.225),.058,"ceramic",n=9)
                    b.box((0,-.069,.229),(.174,.13,.041),"brass",bevel=.009)


def bottles(b,x,y,z,size,mat):
    with b.transform(loc=(x,y,z),scale=size):
        civic.lathe(b,[(0,.181),(.071,.196),(.609,.202),(.687,.191),
                       (.778,.088),(.926,.079),(.969,.097),(1,.099)],mat,n=7)
        b.cyl((0,0,.984),(0,0,1.043),.076,"oak",n=6)
        b.cyl((0,0,.236),(0,0,.517),.206,"canvas",n=7,tint=.872)


def awning(b,span,high,mat,seed):
    """Scalloped cotton shade, stitched panels, and two hinged iron arms."""
    rand = Random(seed)
    depth = rand.uniform(.947,1.14)
    drop = rand.uniform(.598,.809)
    b.cyl((-span/2,-.15,high),(span/2,-.15,high),.082,"timber",n=8)
    b.cyl((-span/2,-depth,high-drop),(span/2,-depth,high-drop),.033,"iron",n=8)
    for k in (-1,1):
        x = k*(span/2-.126)
        b.box((x,-.083,high-.871),(.119,.213,.293),"iron")
        b.cyl((x,-.123,high-.881),(x,-depth,high-drop),.021,"iron",n=6)
        b.cyl((x,-.121,high),(x,-depth,high-drop),.029,"iron",n=6)
        b.ball((k*span/2,-depth,high-drop),.068,"brass",n=7,rings=4)
    panels = max(7,round(span/.53)*2+1)
    for j in range(panels):
        cols,rows = 5,7
        points,faces = [],[]
        for i in range(rows+1):
            f = min(1,i/(rows-1))
            for k in range(cols+1):
                u = k/cols
                t = (j+u)/panels
                x = span*(t-.5)
                y = -.149-f*(depth-.106)
                z = high+.058-f*drop-(.095+.017*sin(t*42))*sin(f*pi)
                z -= .047*sin(t*pi)*f
                if i==rows:
                    y -= .025+.023*sin(t*23)
                    z -= .127+.102*sin(pi*u)
                points.append((x,y,z))
                if i and k:
                    p = i*(cols+1)+k
                    faces.append((p-cols-2,p-1,p,p-cols-1))
        b.mesh(points,faces,mat if j%2==0 else "canvas",tint=rand.uniform(.789,.977),smooth=True)


def shop_case(b,span,base,top,frame,wall,seed,rich,open_door=False):
    """Recessed joiner's shop case, with the hinges and stock inside the colonnade."""
    rand = Random(seed)
    w = span-.294
    sill = base+.693 if not open_door else base
    head = min(top-.491,base+2.969)
    flat_reveal(b,span,base,top,w/2,sill,head,wall,.293,.871)
    b.box((0,-.059,head+.139),(w+.103,.192,.287),frame,
          bevel=.021 if rich else 0,tint=.827)
    b.box((0,-.105,head+.296),(w+.271,.301,.083),"brass",tint=.653)
    for k in (-1,1):
        b.box((k*(w/2-.046),-.014,(head+sill)/2),(.142,.224,head-sill+.091),frame,
              bevel=.018 if rich else 0,tint=.793)
    b.box((0,.047,sill+.016),(w+.139,.358,.121),frame,tint=.923)
    civic.quad(b,-span/2,span/2,1.91,base,top,"plank",.511)
    for k in (-1,1):
        b.box((k*(span/2-.025),.959,(base+top)/2),(.05,1.916,top-base),"plank",tint=.43)
    b.box((0,.872,base+.019),(span,2.02,.107),"plank",tint=.802)
    if rich:
        # Backlit, subdivided panes at the far wall give the narrow shops
        # a second light source behind the foreground glass and merchandise.
        for j in (-1,0,1):
            x = j*w*.236
            civic.quad(b,x-.105*w,x+.105*w,1.888,base+1.048,base+2.464,
                       "glow",rand.uniform(.415,.831))
            b.box((x,1.857,base+1.786),(.032,.064,1.453),"timber")
            for z in (base+1.529,base+2.011):
                b.box((x,1.853,z),(.221*w,.076,.049),"timber")
        b.box((0,1.787,base+.995),(.81*w,.327,.128),"wood")
        for j in range(-3,4):
            bottles(b,w*j*.101,1.742,base+1.056,rand.uniform(.192,.421),
                    rand.choice(("pottery","glass","ceramic","brass")))
        if open_door:
            civic.lantern(b,-w*.311,1.83,base+2.051)
    if open_door:
        width = min(w*.5,1.203)
        for k in (-1,1):
            center = k*(width+(w*.5-width)*.5)
            if w*.5>width+.02:
                civic.quad(b,center-(w*.5-width)/2,center+(w*.5-width)/2,
                           .088,base,head,"glass",.771)
            with b.transform(loc=(k*width,.066,base),rot=-k*rand.uniform(.911,1.209)):
                x = -k*width/2
                b.box((x,0,.412),(width,.084,.766),frame,tint=.728)
                civic.quad(b,x-width/2,x+width/2,.029,.739,head-base-.286,"glass",.693)
                for v in (0,1):
                    b.box((-k*width*v,0,(head-base)*.463),(.097,.085,(head-base)*.916),
                          frame,tint=.852)
                for z in (.831,1.464,2.072,head-base-.241):
                    b.box((x,0,z),(width,.096,.069),frame,tint=.858)
                b.cyl((-k*width*.928,-.097,.952),(-k*width*.928,-.097,1.293),
                      .016,"brass",n=6)
        civic.quad(b,-w/2,w/2,.147,head-.276,head,"glass",.627)
        b.box((0,.089,head-.247),(w,.191,.084),frame,tint=.797)
        return
    b.box((0,.33,sill-.071),(w,.898,.18),"wood",tint=.813)
    b.box((0,.643,sill+.583),(w,.404,.086),"wood",tint=.912)
    for k in (-1,1):
        b.box((k*(w/2-.088),.566,sill+.671),(.112,1.114,1.614),"plank",tint=.586)
    for j in range(1,4):
        b.box((w*(j/4-.5),.071,(sill+head)/2),(.047,.076,head-sill),frame,tint=.823)
    b.box((0,.063,head-.391),(w,.081,.064),frame,tint=.864)
    civic.quad(b,-w/2,w/2,.127,head-.395,head,"glass",.893)
    if rich:
        b.box((0,.124,(head+sill-.392)*.5),(w,.012,head-sill-.392),"clear")
    count = max(4,min(12,round(w/.321)))
    for i in range(count):
        x = w*(i+.5-count/2)/(count+1)
        size = rand.uniform(.24,.381)
        mat = rand.choice(("pottery","ceramic","shutter","brass"))
        if rich:
            bottles(b,x,rand.uniform(.413,.643),sill+.624,size,mat)
            if i%4:
                bottles(b,x,.263,sill+.038,size*.789,rand.choice(("ceramic","pottery","glass")))
        else:
            b.cyl((x,.547,sill+.624),(x,.547,sill+.624+size),.074,mat,n=5,r2=.042)
    if rich:
        for j in range(4):
            b.box((-.211+rand.uniform(-.058,.066),.357,sill+.074+j*.072),
                  (.406,.217,.066),("red","green","canvas","blue")[j],
                  rot=rand.uniform(-.181,.141),bevel=.009)


def hipped_roof(b,profile,mat,tint,quality,seed):
    """Half-width, half-depth and height of each successive roof break."""
    rand = Random(seed)
    metal = "copper" if mat!="tile" else "clay"
    for j in range(4):
        with b.transform(rot=j*pi/2):
            offset = rand.uniform(0,2.51)
            v = 0
            for start,end in zip(profile,profile[1:]):
                x,d,z = start
                u,e,h = end
                if j%2:
                    x,d = d,x
                    u,e = e,u
                run = hypot(d-e,h-z)
                rows = max(1,round(run/.306)) if quality==2 else 1
                for i in range(rows):
                    f,g = i/rows,(i+1)/rows
                    w0 = x+(u-x)*f
                    w1 = x+(u-x)*g
                    y0 = -d+(d-e)*f
                    y1 = -d+(d-e)*g
                    z0 = z+(h-z)*f
                    z1 = z+(h-z)*g
                    lift = .017 if rows>1 else 0
                    points = [(-w0,y0,z0+lift),(w0,y0,z0+lift),(w1,y1,z1),(-w1,y1,z1)]
                    uv = [(-w0+offset,v+run*f),(w0+offset,v+run*f),
                          (w1+offset,v+run*g),(-w1+offset,v+run*g)]
                    b.face(points,mat,tint=tint,uv=uv)
                    if rows>1:
                        b.face([(-w0,y0,z0),(w0,y0,z0),points[1],points[0]],metal,tint=.552)
                b.cyl((-x,-d,z+.015),(-u,-e,h+.015),.071,metal,n=7,tint=.819)
                if quality:
                    b.cyl((-u,-e,h),(u,-e,h),.069,metal,n=7,tint=.713)
                v += run
            if quality:
                x,d,z = profile[0]
                if j%2:
                    x,d = d,x
                b.cyl((-x,-d-.025,z-.073),(x,-d-.025,z-.073),.084,"copper",n=7,tint=.646)
    x,d,z = profile[-1]
    b.box((0,0,z-.043),(2*x,2*d,.103),mat,tint=tint)


def dormer(b,w,h,pitch,trim,quality,round_cap=False):
    a = w/2
    depth = (h+.22)/pitch
    b.box((0,.173,h*.5),(w,.37,h+.067),trim,tint=.901)
    for k in (-1,1):
        b.face([(k*a,0,0),(k*a,depth,h),(k*a,0,h)][::k],"slate",tint=(.491,.623,.847))
    civic.quad(b,-a*.69,a*.69,-.023,.144,h-.166,"glass",.872)
    b.box((0,-.064,.086),(w+.159,.173,.107),trim,tint=1.04)
    if quality:
        b.box((0,-.046,h/2),(.039,.057,h-.251),"paint",tint=.718)
        b.box((0,-.041,h*.543),(w*.729,.059,.048),"paint",tint=.873)
    if round_cap:
        path = [(a*1.091*cos(t*pi/8),h+a*.697*sin(t*pi/8)) for t in range(9)]
        for (x,z),(u,v) in zip(path,path[1:]):
            b.face([(x,-.157,z),(x,depth,z),(u,depth,v),(u,-.157,v)],"copper",tint=.717)
        b.face([(x,-.08,z) for x,z in path],trim,tint=.978)
        b.rope([(x,-.148,z) for x,z in path],.048,"copper",n=6,tint=.779)
    else:
        rise = w*.307
        b.face([(-a,0,h),(a,0,h),(0,0,h+rise)],trim,tint=1.052)
        for k in (-1,1):
            b.face([(k*(a+.131),-.134,h),(k*(a+.131),depth,h),
                    (0,depth+rise/pitch,h+rise),(0,-.134,h+rise)][::k],
                   "slate",tint=(.451,.544,.759))
            b.beam((k*(a+.152),-.124,h),(0,-.124,h+rise),.138,.116,trim,tint=1.109)


def flue(b,z,w,mat,quality,seed):
    rand = Random(seed)
    b.box((0,0,z-2.091),(w,.632,4.178),mat,tint=.908)
    b.box((0,0,z-.094),(w+.109,.703,.182),"stone",tint=.837)
    b.box((0,0,z+.022),(w+.246,.859,.114),"sandstone",tint=.928)
    outlet = (0,z+.079)
    if quality:
        count = max(2,round(w/.396))
        for i in range(count):
            x = (i+.5-count/2)*(w-.034)/count
            top = z+rand.uniform(.373,.508)
            b.cyl((x,0,z+.074),(x,0,top),.146,"clay",n=8,r2=.113,tint=.741)
            b.cyl((x,0,top-.093),(x,0,top+.011),.146,"clay",n=8,tint=.689)
            b.cyl((x,0,top),(x,0,top+.017),.097,"char",n=8,tint=.396)
            if i==count//2:
                outlet = (x,top+.017)
    return outlet


class Townhouse:
    def __init__(self,seed,width,depth,floors,kind,lod):
        self.b = Batch()
        self.plumes = []
        self.seed = seed
        self.w,self.d = width,depth
        self.count = int(floors)
        self.kind = kind
        self.lod = lod
        self.arcade = kind=="arcade" or (kind=="inn" and self.random("portico").random()<.653)
        self.market = kind in ("arcade","inn")
        self.official = kind in ("bank","palace")
        self.glow_rate = .033 if self.official else .28 if kind=="inn" else .19
        rand = self.random("style")
        ground = rand.uniform(4.972,5.391) if self.arcade else rand.uniform(4.376,4.892)
        self.levels = [.231,ground,ground+rand.uniform(3.772,4.139)]
        while len(self.levels)<=self.count:
            attic = len(self.levels)==self.count
            h = rand.uniform(2.901,3.366) if attic else rand.uniform(3.28,3.713)
            self.levels.append(self.levels[-1]+h)
        self.top = self.levels[-1]
        self.wall,self.tone = rand.choice([
            ("plaster",(.897,.914,.942)),("plaster",(.942,.991,.971)),
            ("lime",(.946,.953,1.022)),("lime",(1.033,.984,.868)),
            ("ochre",(.991,1.204,1.679)),("rose",(1.039,1.448,1.626)),
            ("sage",(1.167,1.18,1.321)),("ashlar",(1.168,1.174,1.141))])
        if self.official:
            self.wall,self.tone = rand.choice([("ashlar",(1.174,1.141,1.104)),
                                               ("lime",(.911,.927,.945))])
        self.base = rand.choice(("ashlar","ashlar","stone"))
        self.trim = rand.choice(("sandstone","sandstone","stone","lime"))
        self.frame = rand.choice(("wood","paint","paint","timber","shutter"))
        self.entry = rand.choice(("wood","timber","russet","shutter"))
        self.shutters = rand.choice(("shutter","shutter","wood","russet","paint"))
        self.roof_mat = "slate" if self.official or rand.random()<.571 else "tile"
        self.roof_tone = rand.choice(((.328,.437,.637),(.512,.647,.792),(.348,.409,.469))) \
            if self.roof_mat=="slate" else rand.choice(((.662,.84,.913),(.851,.927,.942),(.492,.647,.761)))
        self.drapery = rand.choice(("red","green","blue"))
        self.bay = rand.uniform(2.827,3.617)
        self.arched = self.official or rand.random()<.546
        self.porch = rand.random()<.593
        self.paired = not self.official and rand.random()<.397
        self.ornate = self.official or rand.random()<.508
        self.gallery_depth = rand.uniform(3.162,3.67) if self.arcade else 0

    def random(self,key):
        return Random(f"sina/{self.seed}/{key}")

    def data(self,label):
        mesh = self.b.data(f"Sina · {label} {self.seed} · {self.lod}")
        smoke_points[mesh.name] = self.plumes
        return mesh

    def build(self):
        b = self.b
        civic.foundation(b,-self.w/2,self.w/2,0,self.d,self.levels[0])
        for i,z in enumerate(self.levels[1:]):
            b.box((0,self.d/2,z-.087),(self.w+.14,self.d+.14,.174),self.trim,tint=.987)
            if self.lod and i in (0,self.count-1):
                b.box((0,self.d/2,z-.168),(self.w+.244,self.d+.244,.082),
                      "stone",tint=1.041)
        for side in range(4):
            angle = side*pi/2
            length = self.w if side%2==0 else self.d
            with b.transform(loc=(self.w/2*sin(angle),self.d/2*(1-cos(angle)),0),rot=angle):
                self.street_level(side,length)
                self.upper(side,length)
                if self.lod or side==0:
                    cornice(b,length,self.top,.317,self.trim,self.lod)
        self.corners()
        self.roof()
        return self.data(self.kind.title())

    def street_level(self,side,length):
        b = self.b
        rand = self.random(f"street/{side}")
        base,top = self.levels[:2]
        frontage = side==0
        quality = self.lod if frontage else min(self.lod,1)
        offset = 0
        if self.arcade and side in (1,3):
            depth = self.gallery_depth
            k = 1 if side==1 else -1
            offset = k*depth/2
            with b.transform(loc=(-k*(length-depth)/2,0,0)):
                loggia(b,depth,base,top,.737,self.trim,self.base,quality,self.seed)
            length -= depth
        count = max(3,round(length/(4.31 if frontage else 3.381)))
        if frontage and count%2==0:
            count += 1
        step = length/count
        main = count//2 if frontage or side==2 else -1
        for j in range(count):
            x = offset+(j+.5-count/2)*step
            seed = rand.randrange(1,10000)
            with b.transform(loc=(x,0,0)):
                if frontage and self.arcade:
                    loggia(b,step,base,top,self.gallery_depth,self.trim,self.base,quality,seed)
                    with b.transform(loc=(0,self.gallery_depth,0)):
                        if quality:
                            shop_case(b,step,base,top,self.entry,self.wall,seed,quality==2,j==main)
                        else:
                            civic.quad(b,-step/2,step/2,0,base,top,"plank",.711)
                    continue
                if j==main:
                    radius = min(1.321,.326*step)
                    arched_door(b,step,base,top,radius,self.base,self.trim,self.entry,quality,seed)
                    if quality:
                        civic.plinth_steps(b,2*radius+.372,base,.72,2)
                    if quality==2 and step/2-radius>.497:
                        for k in (-1,1):
                            civic.lantern(b,k*(radius+.414),-.073,2.519)
                else:
                    radius = min(.933,step*.275)
                    if frontage and self.market:
                        shop_case(b,step,base,top,self.entry,self.base,seed,quality==2)
                        if quality:
                            awning(b,step-.236,base+3.313,self.drapery,seed)
                        continue
                    style = "round" if quality and (frontage or self.official) else "flat"
                    sill = base+1.026
                    head = top-(radius+.623 if style=="round" else .818)
                    window(b,step,base,top,radius,sill,head,style,quality,self.base,1.011,
                           self.trim,self.frame,rand,glow_rate=self.glow_rate)
                    if quality and self.official:
                        for i in range(-3,4):
                            b.box((i*radius*.267,-.035,(head+sill)/2),(.034,.042,head-sill),
                                  "iron",tint=.693)
                if quality==2:
                    w = step/2-radius-.179
                    if w>.179:
                        for k in (-1,1):
                            with b.transform(loc=(k*(step-w)/2,0,0)):
                                rustication(b,w,base,top-.152,"stone",seed+k)
        if frontage and self.lod:
            if self.arcade:
                civic.plinth_steps(b,length-.223,base,.667,2)
            if self.market or self.official:
                x = -length/2+(.244 if self.arcade else .47)
                signboard(b,x,3.341,self.kind,(.376,.598,.631))
                if self.lod==2 and self.arcade:
                    x = -length/2 + step
                    planter(b,x,-.187,base,.677,self.seed)
            if self.official and self.lod==2:
                for k in (-1,1):
                    planter(b,k*(step*.5+.15),-.494,.016,1.068,153+k)

    def upper(self,side,length):
        b = self.b
        front = side==0
        base_count = max(3,round(length/self.bay))
        if front and self.official and not base_count%2:
            base_count = max(3,base_count-1)
        step = length/base_count
        balcony_span = min(3,base_count-1) if self.official else 1
        if base_count%2==0 and not self.official:
            balcony_span = 2
        balcony_width = (balcony_span-.231)*step
        have_balcony = front and (self.porch or self.official or self.kind=="inn")
        upper_shutters = not self.official and self.random("shutters").random()<.718
        for i in range(1,self.count):
            base,top = self.levels[i:i+2]
            quality = self.lod
            if side!=0 and (i>=2 or side==2):
                quality = max(0,self.lod-1)
            rand = self.random(f"upper/{side}/{i}")
            first = i==1
            final = i==self.count-1
            for j in range(base_count):
                x = (j+.5-base_count/2)*step
                access = have_balcony and first and abs(x)<balcony_width/2
                r = min(step*.261,.741 if first else .636)
                style = "flat"
                if first and self.arched and quality:
                    style = "round"
                elif first and front and self.ornate and quality:
                    style = "gable" if j%2==0 else "brow"
                elif not final and quality and self.ornate:
                    style = "brow"
                sill = base+(.087 if access else .713 if first else .756)
                if style=="round":
                    head = top-r-.538
                elif style=="gable":
                    head = top-.936
                else:
                    head = top-(.753 if final or self.ornate else .586)
                shutter = None
                if upper_shutters and style!="round" and not access and step>r*3.582:
                    if rand.random()<(.84 if front else .407):
                        shutter = self.shutters
                with b.transform(loc=(x,0,0)):
                    window(b,step,base,top,r,sill,head,style,quality,self.wall,self.tone,
                           self.trim,self.frame,rand,shutter,access,self.glow_rate)
            if quality==2 or front and self.lod and first:
                b.box((0,-.054,base+.113),(length,.187,.127),self.trim,tint=.917)
        if have_balcony and self.lod:
            balcony(b,balcony_width,1.026,self.levels[1]+.093,
                    "stone" if self.official else "iron",self.lod==2)
            if self.lod==2 and not self.official:
                for k in (-1,1):
                    planter(b,k*balcony_width*.367,-.686,self.levels[1]+.125,.798,self.seed+k)
        if front and self.lod and self.ornate:
            n = base_count
            for j in range(n+1):
                if not self.official and j not in (0,1,n-1,n):
                    continue
                x = (j/n-.5)*(length-.551)
                with b.transform(loc=(x,0,0)):
                    pilaster(b,.414,self.levels[1]+.172,self.top-.489,.172,self.trim,self.lod==2)
            if self.official:
                with b.transform(loc=(0,-.152,0)):
                    pediment(b,length*.624,self.top+.233,1.788,.693,self.trim,ornate=True)
                    for j in range(3):
                        a = j*tau/3+pi/2
                        civic.ring(b,.209*cos(a),-.711,self.top+.829+.209*sin(a),
                                   .217,.033,"brass",segments=16)
        if front and self.lod==2 and self.official and base_count>=5:
            for k in (-1,1):
                with b.transform(loc=(k*(length/2-step),0,self.levels[1]+.953)):
                    drape(b,min(1.01,step*.297),self.top-self.levels[1]-1.671,k,self.drapery)

    def corners(self):
        b = self.b
        if not self.lod:
            return
        with b.transform(loc=(0,self.d/2,0)):
            for x in (-self.w/2,self.w/2):
                for y in (-self.d/2,self.d/2):
                    if self.lod==2 and y<0 and not self.ornate:
                        civic.corner(b,x,y,self.levels[0],self.top-.371,.41,
                                     round(x+19*y),self.trim,.531)
                    else:
                        b.box((x,y,(self.top+.187)/2),(.271,.268,self.top-.278),
                              self.trim,tint=.983)
        for k in (-1,1):
            x = k*(self.w/2-.281)
            y = -.249 if k<0 else self.d+.244
            b.rope([(x,y,self.top+.016),(x,y,self.top-.367),(x,y,.536),
                    (x,y+k*.147,.262)],.057,"copper",n=8,tint=.619)
            for z in self.levels[:-1]:
                b.cyl((x,y,z+.617),(x,y,z+.711),.069,"iron",n=7)
                b.box((x,y-k*.105,z+.662),(.063,.231,.046),"iron")

    def roof(self):
        b = self.b
        rand = self.random("roof")
        a,d = self.w/2+.261,self.d/2+.261
        z = self.top+.117
        high = self.roof_mat=="slate" and rand.random()<.838
        h = rand.uniform(3.657,4.643) if high else rand.uniform(3.09,4.288)
        roof = [(a,d,z)]
        if high:
            roof.append((a-1.867,d-1.867,z+h*.69))
        roof.append((max(.119,a-.782*min(a,d)),max(.119,d-.782*min(a,d)),z+h))
        with b.transform(loc=(0,self.d/2,0)):
            hipped_roof(b,roof,self.roof_mat,self.roof_tone,self.lod,self.seed)
        pitch = (roof[1][2]-z)/(d-roof[1][1])
        count = max(1,round((self.w-3.19)/4.066))
        for i in range(2 if self.lod else 1):
            with b.transform(loc=(0,0 if not i else self.d,0),rot=i*pi):
                for j in range(count):
                    x = (j+.5-count/2)*(self.w-3.234)/count
                    if self.official and not i and abs(x)<self.w*.296:
                        continue
                    y = .31 if high else .983
                    with b.transform(loc=(x,y,z+(y+.261)*pitch-.113)):
                        dormer(b,1.167,1.283 if high else 1.117,pitch,
                               self.trim,self.lod,self.paired)
        for k in (-1,1):
            x = k*(a-2.119)
            y = self.d*rand.uniform(.328,.713)
            with b.transform(loc=(x,y,0)):
                offset,cap = flue(b,z+h+rand.uniform(-.512,.631),rand.uniform(.781,1.206),
                                  rand.choice(("ashlar","brick",self.wall)),self.lod,self.seed+k)
                self.plumes.append((x+offset,y,cap))


class Prefecture(Townhouse):
    """Set-back corps de logis, paired end pavilions and a glazed central drum."""

    def __init__(self,seed,width,depth,floors,lod):
        super().__init__(seed,width,depth,floors,"palace",lod)
        self.levels = [.818,5.369,9.855,13.671,17.213,20.424][:self.count+1]
        self.top = self.levels[-1]
        self.trim = "sandstone"
        self.frame = "lacquer"
        self.wall = "rose"
        self.tone = (.973,1.471,1.713)
        self.wing = width*.177
        self.axis = width*.276
        self.link = (width-self.axis-2*self.wing)/2
        self.setback = {"wing":2.18,"axis":3.384,"link":4.732}
        self.blue = (.241,.343,.589)
        self.high = self.lod==2

    def build(self):
        b = self.b
        a = self.w/2
        outer = a-self.wing
        axis = self.axis/2
        blocks = ((-a,-outer,"wing",3),(-outer,-axis,"link",3),
                  (-axis,axis,"axis",5),(axis,outer,"link",3),(outer,a,"wing",3))
        for j,(left,right,zone,n) in enumerate(blocks):
            x = (left+right)/2
            y = self.setback[zone]
            width = right-left
            # Each bay carries a full-depth floor plate. Plan breaks expose the
            # return façades of projecting wings as well as the front elevation.
            b.box((x,(self.d+y)/2,self.levels[0]/2-.191),
                  (width,self.d-y,self.levels[0]+.382),"vault",tint=.764)
            for z in self.levels[1:]:
                b.box((x,(self.d+y)/2,z-.095),(width,self.d-y,.19),"stone",tint=.896)
            with b.transform(loc=(x,y,0)):
                self.elevation(width,n,zone,j)
            with b.transform(loc=(x,self.d,0),rot=pi):
                self.elevation(width,n,"rear",j+10)
        for k in (-1,1):
            front = self.setback["wing"]
            with b.transform(loc=(k*a,(front+self.d)/2,0),rot=k*pi/2):
                self.elevation(self.d-front,9,"side",30+k)
            for reach,zone,side in ((outer,"wing",-k),(axis,"axis",k)):
                y0,y1 = self.setback[zone],self.setback["link"]
                with b.transform(loc=(k*reach,(y0+y1)/2,0),rot=side*pi/2):
                    self.elevation(y1-y0,1,"return",40+k+round(reach))
        self.portico()
        self.roof()
        with b.transform(loc=(0,self.d*.434,0)):
            self.rotunda()
        return self.data("Prefecture")

    def elevation(self,span,n,zone,part):
        b = self.b
        step = span/n
        front = zone in ("wing","axis","link")
        door = zone in ("wing","axis","side") or zone=="rear" and part==12
        rand = self.random(f"prefecture/{part}")
        z0,z1 = self.levels[:2]
        top = self.top
        b.box((0,-.047,z0/2-.098),(span,.203,z0+.196),"stone",tint=.817)
        b.box((0,-.081,z0-.093),(span,.309,.189),self.trim,tint=.967)
        for i,(base,head) in enumerate(zip(self.levels,self.levels[1:])):
            quality = self.lod if front else min(1,self.lod)
            wall = self.wall if i else "ashlar"
            tint = self.tone if i else (1.097,1.079,1.024)
            for j in range(n):
                x = step*(j+.5-n/2)
                with b.transform(loc=(x,0,0)):
                    if zone=="return":
                        civic.quad(b,-step/2,step/2,0,base,head,wall,tint)
                        if self.lod:
                            pilaster(b,min(.534,step*.317),base,head,.137,self.trim)
                        continue
                    if not i and door and j==n//2:
                        r = min(1.26,step*.354)
                        arched_door(b,step,base,head,r,wall,"marble",self.frame,
                                    quality,self.seed+part,panelled=self.high and front)
                        if zone!="axis":
                            if self.high and front:
                                self.stone_steps(2*r+.341,1.407,5,part)
                            else:
                                civic.plinth_steps(b,2*r+.341,z0,1.407,5)
                        if self.lod and front:
                            for k in (-1,1):
                                civic.lantern(b,k*(r+.352),-.14,z0+2.213)
                        if self.high and front:
                            self.door_fittings(r,z0)
                        continue
                    style = "round" if i<=1 else "flat"
                    if i==2 and front:
                        style = "gable" if j%2==1 else "brow"
                    if quality==0:
                        style = "flat"
                    r = min(step*.263,.86 if i<=1 else .692)
                    access = i==1 and zone in ("wing","link")
                    sill = base+(.112 if access else 1.037 if not i else .776)
                    h = head-(r+.615 if style=="round" else .963 if style=="gable" else .757)
                    lining = None
                    if front and self.high:
                        lining = (self.random(f"drapes/{part}/{i}/{j}"),head-.247)
                    window(b,step,base,head,r,sill,h,style,quality,wall,tint,
                           self.trim,self.frame,rand,access=access,lining=lining)
                    if not i and front and self.lod:
                        for k in range(-3,4):
                            b.box((r*.267*k,.072,(sill+h)/2),(.032,.038,h-sill),
                                  "iron",tint=.818)
                        b.box((0,.061,sill+(h-sill)*.273),(2*r,.044,.036),"iron")
                        b.box((0,.061,sill+(h-sill)*.763),(2*r,.044,.036),"iron")
            ledge = .285 if not i else .128
            b.box((0,-ledge*.417,head-.072),(span,ledge+.118,.196),self.trim,tint=1.043)
            if self.lod and not i:
                b.box((0,-.078,head-.271),(span,.232,.149),"stone",tint=1.056)
                b.box((0,-.173,head-.193),(span,.14,.073),"marble",tint=1.021)
        if front and self.high:
            for j in range(n+1):
                w = step*.338
                x = (j-n/2)*step
                if j==0 or j==n:
                    w *= .496
                    x += w/2 if j==0 else -w/2
                with b.transform(loc=(x,0,0)):
                    rustication(b,w,z0,z1-.326,"stone",part*67+j,width=1.328)
        if self.lod and zone!="return":
            for j in range(n+1):
                if zone!="wing" and j not in (0,n):
                    continue
                x = (j/n-.5)*(span-.662)
                with b.transform(loc=(x,0,0)):
                    pilaster(b,.489,z1+.12,top-.501,.157,"sandstone",self.high and front)
                    if front:
                        b.box((0,-.163,top-.812),(.593,.043,.098),"brass",tint=.873)
        if zone in ("link","wing") and self.lod:
            balcony(b,span-.927,1.015,z1+.101,"stone" if zone=="wing" else "iron",self.high)
        if zone=="wing" and self.lod:
            for k in (-1,1):
                with b.transform(loc=(k*(span/2-.542),0,z1+1.465)):
                    drape(b,.946,top-z1-2.411,k+part,"blue")
                if self.high:
                    planter(b,k*(step*.708),-.655,0,1.206,self.seed+part+k,flowering=True)
        cornice(b,span,top,.456,self.trim,self.lod if front else min(1,self.lod))
        if self.lod:
            b.box((0,-.257,top-.195),(span,.412,.066),"gold",tint=.874)

    def door_fittings(self,r,z):
        b = self.b
        for k in (-1,1):
            x = k*r*.493
            b.box((x,.173,z+.183),(.698*r,.027,.127),"brass",bevel=.009,tint=.489)
            for i in (-1,0,1):
                for h in (.145,.221):
                    b.ball((x+i*r*.29,.154,z+h),.012,"brass",n=6,rings=3,tint=.857)
        x = -.493*r
        b.box((x,.168,z+1.472),(.393,.034,.149),"brass",bevel=.012,tint=.597)
        b.box((x,.144,z+1.474),(.342,.024,.079),"iron",bevel=.008,tint=.452)
        b.box((x,.133,z+1.49),(.339,.018,.072),"brass",rot=(-.346,0,0),tint=.518)
        b.cyl((x,.172,z+2.164),(x,.137,z+2.164),.172,"brass",n=20,tint=.633)
        b.cyl((x,.139,z+2.164),(x,.126,z+2.164),.149,"lacquer",n=20,tint=.819)
        for j in range(3):
            angle = pi/2+tau*j/3
            civic.ring(b,x+.067*cos(angle),.12,z+2.164+.067*sin(angle),
                       .061,.009,"brass",segments=16,sides=5)

    def stone_steps(self,width,depth,n,part):
        """Staggered, jointed treads. Repeated footfall hollows the leading edge."""
        b = self.b
        rand = self.random(f"worn limestone/{part}")
        run = depth/n
        rise = self.levels[0]/n
        lanes = (.463,1.706,3.597,6.149) if width>8 else (.496,)
        for j in range(n):
            y = run*j-depth
            z = rise*(j+1)
            extent = width+(n-j)*.185
            b.box((0,y+run/2+.027,z/2-.177),(extent-.014,run-.018,z+.251),
                  "stone",tint=.493)
            left = -extent/2
            while left<extent/2-.025:
                length = rand.uniform(1.171,1.992)
                if j%2 and left==-extent/2:
                    length *= .697
                right = left+length
                if right>extent/2-.618:
                    right=extent/2
                segments = max(7,round((right-left)/.112))
                points,faces = [],[]
                colour = rand.uniform(.741,.963)
                for i in range(segments+1):
                    x = left+.004+(right-left-.008)*i/segments
                    offset = min(abs(abs(x)-q) for q in lanes)
                    wear = exp(-((offset+rand.uniform(-.081,.091))/.379)**2)
                    dip = .011*wear+rand.uniform(.0005,.003)
                    chip = rand.uniform(.007,.024) if rand.random()<.037 else 0.
                    edge = .016*wear+chip+rand.uniform(-.003,.004)
                    profile = [(.004,-rise-.021),(.006,-.058),(-.036+edge,-.051),
                               (-.047+edge,-.026),(-.037+edge,.002-dip-chip),
                               (-.011,.012-dip),(.091,.004-dip*.676),
                               (run+.009,-.002),(run+.009,-rise-.021)]
                    size = len(profile)
                    points.extend((x,y+u,z+v) for u,v in profile)
                    if i:
                        start=(i-1)*size
                        for k in range(size):
                            a = start+k
                            c = start+(k+1)%size
                            faces.append((a,a+size,c+size,c))
                faces.extend((tuple(range(size)),
                              tuple(range(len(points)-1,len(points)-size-1,-1))))
                b.mesh(points,faces,"stone",tint=colour)
                left = right

    def portico(self):
        b = self.b
        w = self.axis
        d = self.setback["axis"]
        z0 = self.levels[0]
        top = self.top
        b.box((0,d/2,z0/2-.177),(w+.711,d+.071,z0+.354),"stone",tint=.894)
        b.box((0,d/2,z0-.072),(w+.847,d+.357,.169),"marble",bevel=.043)
        if self.high:
            self.stone_steps(w+.286,2.383,6,2)
        else:
            civic.plinth_steps(b,w+.286,z0,2.383,6)
        # Six stone columns carry the entire triangular front and portico roof.
        pitch = (w-1.384)/5
        radius = min((top-z0)/24.7,pitch*.226)
        base = z0+.016
        # The central intercolumniation is wider than the others, allowing
        # processions to enter between the two projecting stone plinths.
        for j,offset in enumerate((-2.5,-1.617,-.747,.747,1.617,2.5)):
            x = pitch*offset
            with b.transform(loc=(x,.989,base)):
                order(b,top-base-.91,radius,"marble",self.lod>0)
            if j in (0,5):
                with b.transform(loc=(x,d-.138,base)):
                    order(b,top-base-.91,radius*.964,"marble",self.high)
        for h,width,length,t,mat in ((-.981,.237,.147,.231,"sandstone"),
                                    (-.682,.456,.287,.557,"stone"),
                                    (-.389,.783,.632,.112,"brass"),
                                    (-.234,.884,.841,.221,"sandstone"),
                                    (-.062,1.141,.994,.137,"marble")):
            b.box((0,d/2,top+h),(w+width,d+length,t),mat,bevel=.017,tint=1.027)
        if self.lod:
            with b.transform(loc=(0,-.302,0)):
                cornice(b,w+1.201,top+.244,.427,"marble",self.lod)
            for j in range(5):
                x = (j-2)*pitch
                b.box((x,1.923,top-.942),(pitch-.461,1.979,.159),"sandstone",bevel=.026)
                b.box((x,1.923,top-1.037),(pitch-.723,1.631,.074),"stone",bevel=.021)
                with b.transform(loc=(x,1.923,top-1.108)):
                    civic.lathe(b,[(0,.196),(.037,.256),(.066,.367),(.087,.461)],
                                "brass",n=12)
        rise = w*.191
        with b.transform(loc=(0,-.139,0)):
            pediment(b,w+1.291,top+.409,rise,.519,"marble",ornate=True)
        # Rear continuation of the front pediment into the main transverse roof.
        a = w/2+.589
        for k in (-1,1):
            b.face([(k*a,-.159,top+.377),(k*a,8.316,top+.377),
                    (0,8.316,top+rise+.421),(0,-.159,top+rise+.421)][::k],
                   "slate",tint=self.blue)
            b.box((k*(a-.127),4.063,top+.219),(.291,8.463,.406),self.trim,tint=.982)
            b.cyl((k*a,-.146,top+.403),(k*a,8.375,top+.403),.078,"copper",n=8)
        b.cyl((0,-.127,top+rise+.446),(0,8.365,top+rise+.446),.107,"brass",n=10)
        if self.lod:
            with b.transform(loc=(0,-.651,top+rise*.447+.207)):
                self.cartouche(rise*.312)
            self.runner(pitch*.613,d,2.383,6)
        for k in (-1,1):
            x = k*(w/2+.744)
            b.box((x,-1.101,.337),(.711,2.481,.779),"stone",bevel=.025,tint=.872)
            b.box((x,-1.923,.491),(.852,.883,1.057),"ashlar",bevel=.038)
            b.box((x,-1.923,1.054),(.966,.983,.136),"sandstone",bevel=.031)
            b.beam((x,-1.873,.941),(x,.124,1.382),.816,.182,"sandstone",bevel=.028)
            b.box((x,-.07,.677),(.694,.53,1.355),"stone",bevel=.031)
            with b.transform(loc=(x,-1.923,1.116)):
                self.urn(1.131)

    def runner(self,width,landing,length,n):
        """A narrow woven runner follows the actual tread and nosing profile."""
        b = self.b
        base = self.levels[0]
        path = [(-length-.109,.016)]
        for j in range(n):
            y = length*(j/n-1)-.066
            z = base*(j+1)/n+.027
            if self.high:
                foot = z-base/n-.021
                path.extend([(y-.04,foot+.003),(y-.012,foot+.011),(y+.001,foot+.021),
                             (y+.005,z-.051),(y+.018,z-.016),(y+.037,z-.009),
                             (y+.093,z-.011),(y+.169,z-.017)])
                b.cyl((-width/2-.046,y-.016,foot+.026),(width/2+.046,y-.016,foot+.026),
                      .012,"brass",n=8,tint=.651)
                for k in (-1,1):
                    x = k*(width/2+.031)
                    b.ball((x,y-.016,foot+.026),.026,"brass",n=8,rings=4,tint=.918)
                    b.box((x,y-.018,foot+.006),(.046,.048,.024),"iron",bevel=.004)
            else:
                path.extend([(y-.023,z-base/n),(y,z-.021),(y+.018,z),(y+.163,z-.009)])
        if self.high:
            path.extend([(-.191,base+.013),(-.156,base+.019),(landing+.13,base+.019)])
        else:
            path.extend([(-.191,base+.023),(-.156,base+.041),(landing+.13,base+.041)])
        a = width/2
        edges = (-a,-a+.042,-a+.086,a-.086,a-.042,a)
        for j,(u,v) in enumerate(zip(edges,edges[1:])):
            for (y,z),(t,h) in zip(path,path[1:]):
                b.face([(u,y,z),(v,y,z),(v,t,h),(u,t,h)],
                       "red" if j%2==0 else "canvas",tint=.748 if j%2==0 else (.91,.613,.224))

    def cartouche(self,r):
        b = self.b
        b.cyl((0,.063,0),(0,-.193,0),r*.888,"stone",n=32,tint=.821)
        b.cyl((0,-.113,0),(0,-.214,0),r*.792,"lacquer",n=32,tint=.609)
        civic.ring(b,0,-.19,0,r*.817,.052,"brass",segments=38)
        for i in range(3):
            a = i*tau/3+pi/2
            civic.ring(b,r*.317*cos(a),-.24,r*.317*sin(a),r*.324,.041,"gold",segments=26)
        for k in (-1,1):
            stem = []
            for i in range(16):
                t = i/15
                x = k*r*(.311+3.351*t)
                z = r*(-.802+.511*t+.135*sin(t*4.37))
                stem.append((x,-.169,z))
                if i>1 and self.high:
                    for p in (-1,1):
                        b.ball((x,-.178,z+p*r*.112),(.229*r,.072,.082*r),
                               "sandstone",n=7,rings=4,rot=(0,-k*p*.542,0),tint=1.023)
            b.rope(stem,.044,"brass",n=6)

    def urn(self,size):
        b = self.b
        with b.transform(scale=size):
            b.box((0,0,.144),(.673,.673,.312),"stone",bevel=.031,tint=.997)
            civic.lathe(b,[(.291,.298),(.387,.297),(.426,.169),(.491,.143),
                           (.536,.198),(.627,.313),(.827,.36),(.913,.347),
                           (1.029,.23),(1.081,.267),(1.126,.256),(1.208,.04)],
                        "marble",n=14)
            b.ball((0,0,1.232),.082,"gold",n=8,rings=4)
            for k in (-1,1):
                civic.ring(b,k*.334,0,.814,.126,.031,"brass",segments=11)

    def roof(self):
        b = self.b
        a = self.w/2-self.wing
        y0 = self.setback["link"]
        z = self.top+.133
        half = (self.d-y0)/2
        with b.transform(loc=(0,y0+half,0)):
            b.box((0,0,z-.098),(2*a,2*half,.209),"stone")
            hipped_roof(b,[(a+.29,half+.329,z),(a-5.724,half-5.862,z+3.624),
                           (a-10.677,half-10.616,z+4.627)],
                        "slate",self.blue,self.lod,self.seed)
        wing = self.wing
        a = wing/2
        for k in (-1,1):
            x = k*(self.w-wing)/2
            front = self.setback["wing"]
            d = (self.d-front)/2
            with b.transform(loc=(x,front+d,0)):
                b.box((0,0,z-.097),(wing,2*d,.207),"stone")
                hipped_roof(b,[(a+.319,d+.319,z),(a-1.412,d-1.412,z+2.901),
                               (.872,d-a+.872,z+4.101)],
                            "slate",self.blue,self.lod,self.seed+k)
            for j in (0,1):
                y = front+a if not j else self.d-a
                with b.transform(loc=(x,y,0)):
                    self.pavilion(a,z,not j)
            if self.lod:
                for j in (-1,1):
                    with b.transform(loc=(x,front+d+j*1.491,0),rot=k*pi/2):
                        offset,cap = flue(b,z+5.241,1.186,"ashlar",self.lod,self.seed+k+j)
                        self.plumes.append((x,front+d+j*1.491+k*offset,cap))
                for j in range(3):
                    dx = k*(self.axis/2+(j+.5)*self.link/3)
                    with b.transform(loc=(dx,y0+.83,z+.514)):
                        dormer(b,1.416,1.38,.586,self.trim,self.lod,True)
                for j in range(5):
                    dx = k*(2.339+j*3.515)
                    with b.transform(loc=(dx,self.d-.771,z+.514),rot=pi):
                        dormer(b,1.367,1.321,.586,self.trim,self.lod,False)

    def pavilion(self,a,z,front):
        """Short mansard attics complete the square end projections."""
        b = self.b
        h = 1.982 if front else 1.338
        z1 = z+h
        b.box((0,0,z+h/2),(2*a,2*a,h),self.wall,tint=self.tone)
        b.box((0,0,z+.116),(2*a+.226,2*a+.226,.24),"sandstone",tint=.976)
        b.box((0,0,z1-.136),(2*a+.413,2*a+.413,.242),"sandstone",tint=1.038)
        b.box((0,0,z1+.041),(2*a+.537,2*a+.537,.113),"brass",tint=.819)
        rise = 5.246 if front else 4.233
        hipped_roof(b,[(a+.324,a+.324,z1+.076),(a-1.164,a-1.164,z1+.643*rise),
                       (a-2.077,a-2.077,z1+.812*rise),(1.238,1.238,z1+rise)],
                    "slate",self.blue,self.lod,self.seed)
        if self.lod:
            for side in range(4):
                if side==2 and front or side==0 and not front:
                    continue
                with b.transform(rot=side*pi/2):
                    for j in (-1,0,1):
                        x = j*a*.614
                        civic.quad(b,x-.56,x+.56,-a-.022,z+.323,z1-.282,"glass",.739)
                        b.box((x,-a-.036,z+h/2),(.046,.061,h-.511),self.frame)
                        for p in (-1,1):
                            b.box((x+p*.596,-a-.074,z+h/2),(.108,.166,h-.529),self.trim)
                    for k in (-1,1):
                        with b.transform(loc=(k*(a-.257),-a,0)):
                            pilaster(b,.327,z+.071,z1-.032,.213,self.trim)
                    with b.transform(loc=(0,-a+.073,z1+.753)):
                        dormer(b,1.741,1.688,rise*.426,self.trim,self.lod,front)
        z2 = z1+rise
        b.box((0,0,z2+.081),(2.816,2.816,.196),"sandstone",bevel=.029)
        b.box((0,0,z2+.218),(2.964,2.964,.134),"copper")
        civic.spire(b,[(z2+.271,1.86),(z2+.533,1.109),(z2+1.071,.503),
                       (z2+1.648,.104)],"slate",n=4,phase=pi/4,ribs="brass",tint=self.blue)
        if self.lod:
            civic.vane(b,z2+1.624,.943)

    def rotunda(self):
        b = self.b
        r = self.axis*.394
        z = self.top+4.351
        h = 5.288
        n = 18
        b.cyl((0,0,self.top+.027),(0,0,z-.076),r*1.027,"ashlar",n=n*2,tint=1.046)
        rings = [(z-.652,r*1.027),(z-.501,r*1.081),(z-.343,r*1.097),
                 (z-.208,r*1.065),(z-.076,r*1.095),(z+.189,r*1.087),(z+.264,r)]
        civic.lathe(b,rings,"sandstone",n=2*n)
        b.cyl((0,0,z-.298),(0,0,z-.19),1.099*r,"gold",n=2*n)
        b.cyl((0,0,z+.126),(0,0,z+.269),1.07*r,"stone",n=2*n)
        rand = self.random("drum")
        width = 2*r*sin(pi/n)
        for j in range(n):
            a = tau*j/n
            d = r*cos(pi/n)
            with b.transform(loc=(d*sin(a),-d*cos(a),0),rot=a):
                radius = width*.263
                window(b,width,z+.175,z+h,radius,z+.821,z+h-.814-radius,
                       "round" if self.lod else "flat",self.lod,self.wall,self.tone,
                       self.trim,"lacquer",rand)
                if self.lod:
                    with b.transform(loc=(-width/2,-.119,z+.251)):
                        order(b,h-.587,.172,"marble",self.high and j%3==0)
                    b.box((0,-.15,z+.547),(width*.541,.119,.134),"brass",tint=.754)
        base = z+h
        civic.lathe(b,[(base-.482,r-.143),(base-.358,r+.104),(base-.288,r+.184),
                       (base-.091,r+.211),(base-.044,r+.417),(base+.103,r+.44),
                       (base+.261,r+.212)],"sandstone",n=n*2)
        b.cyl((0,0,base+.117),(0,0,base+.361),r+.341,"gold",n=n*2)
        dome(b,r+.264,base+.349,r*.967,18,self.lod,self.blue,oculi=9)
        with b.transform(loc=(0,0,base+.337+r*.967)):
            cupola(b,1.159,self.lod,self.blue)


def dome(b,r,z,rise,ribs,lod,tint,oculi=0):
    """Elliptical slate shell with standing brass ribs and glazed roundels."""
    divisions = 4 if lod else 2
    rows = 19 if lod else 10
    profile = [(z+rise*sin(1.413*j/rows),r*cos(1.413*j/rows)) for j in range(rows+1)]
    civic.spire(b,profile,mat="slate",n=ribs*divisions,phase=-pi/2,ribs=None,tint=tint)
    for i in range(ribs):
        a = tau*i/ribs
        points = [((v+.028)*sin(a),-(v+.028)*cos(a),h+.017) for h,v in profile]
        b.rope(points,r*.0091,"brass",n=6 if lod else 4,tint=.747)
    if oculi and lod:
        u = .389
        radial = r*cos(u)
        slope = atan2(r*sin(u),rise*cos(u))
        for i in range(oculi):
            angle = tau*i/oculi+pi/ribs
            with b.transform(rot=angle):
                with b.transform(loc=(0,-radial,z+rise*sin(u)),rot=(-slope,0,0)):
                    v = r*.066
                    b.cyl((0,v*.342,0),(0,-v*.123,0),v*.964,"copper",n=18)
                    b.cyl((0,-v*.112,0),(0,-v*.145,0),v*.794,"glass",n=18)
                    civic.ring(b,0,-v*.149,0,v*.862,v*.127,"brass",segments=20)
                    b.box((0,-v*.187,0),(.099*v,.132*v,1.718*v),"brass")
                    b.box((0,-v*.183,0),(1.718*v,.126*v,.094*v),"brass")


def cupola(b,size,lod,tint):
    with b.transform(scale=size):
        civic.lathe(b,[(-.184,.831),(-.069,1.047),(.027,1.076),(.098,1.013),
                       (.177,.884),(.365,.81),(.461,.893),(.541,.877)],"brass",n=16)
        b.cyl((0,0,.476),(0,0,.606),.859,"sandstone",n=16)
        b.cyl((0,0,.51),(0,0,1.824),.577,"glass",n=8)
        for i in range(8):
            a = i*tau/8
            with b.transform(loc=(.679*sin(a),-.679*cos(a),.549),rot=a):
                civic.pillar(b,0,0,0,1.373,.086,"marble",detail=bool(lod))
        b.cyl((0,0,1.832),(0,0,1.973),.814,"sandstone",n=16)
        b.cyl((0,0,1.961),(0,0,2.018),.911,"gold",n=16)
        civic.spire(b,[(2.009,.932),(2.23,.809),(2.414,.653),(2.582,.421),
                       (2.681,.153),(2.913,.082)],"slate",n=8,ribs="brass",tint=tint)
        civic.vane(b,2.851,.786)
