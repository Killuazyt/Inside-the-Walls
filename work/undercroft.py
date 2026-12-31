"""Stohess. The old stair from the service street into the vaulted galleries.

The cut is in the paving south of the prefecture square. Positive local Y is
the direction of descent. Every elevation, including the drain, is absolute.
"""
from math import cos, sin, pi, tau, exp
from random import Random

import bpy
import civic
import materials
import photography
from kit import Batch
from life import Workshop


CUT = (63.60,67.82,-174.22,-163.62)
ORIGIN = ((CUT[0]+CUT[1])/2,CUT[2],0)
GRADE = -.031
START = .215
PITCH = .304
RISER = .1735
REST = 1.131
MID = START+14*PITCH
SECOND = MID+REST
FOOT = SECOND+14*PITCH
DECK = GRADE-28*RISER
RADIUS = 1.826
SPRING = DECK+1.922
ENTRY = 10.936
JUNCTION = 21.789
END = 37.11
MASONRY = "04  |  Stohess • Under the street  ·  旧城地下道"
OIL = "09  |  Stohess • Vault lights  ·  地下油灯"


def damp(key):
    """Patchy absorption and a film of moisture on the original stone maps."""
    name = "Undercroft • "+key.title()
    previous = bpy.data.materials.get(name)
    if previous:
        return previous
    mat = materials.get(key).copy()
    mat.name = name
    tree = mat.node_tree
    bs = next(n for n in tree.nodes if n.type=="BSDF_PRINCIPLED")
    out = next(n for n in tree.nodes if n.type=="OUTPUT_MATERIAL")
    graph = object.__new__(materials.Graph)
    graph.tree,graph.nodes = tree,tree.nodes
    for socket in ("Base Color","Roughness"):
        inp = bs.inputs[socket]
        old = inp.links[0].from_socket if inp.links else inp.default_value
        if socket=="Base Color":
            albedo = old
        else:
            rough = old
    p = graph.node("NewGeometry").outputs["Position"]
    # Shared stone originally meets the canal at z=0. Here the moisture
    # line starts at the underground drain, several metres below the river.
    for node in list(tree.nodes):
        if node.bl_idname=="ShaderNodeSeparateXYZ":
            graph.put(node.inputs[0],graph.vmath("ADD",p,(0,0,1.861-DECK)))
    flow = graph.noise(graph.vmath("MULTIPLY",p,(2.8,2.8,.397)),.941,5,.64,.331,
                       "Mineral runoff")
    spread = graph.noise(p,1.266,5,.692,.218,"Capillary fringe")
    grain = graph.noise(p,18.9,4,.663,.418,"Efflorescence")
    z = graph.node("SeparateXYZ",{0:p}).outputs[2]
    tide = graph.math("SUBTRACT",z,graph.math("MULTIPLY",spread,1.65))
    wick = graph.remap(tide,DECK-.911,DECK+.118,.89,.028)
    drops = graph.remap(graph.math("ADD",flow,graph.math("MULTIPLY",grain,.397)),
                        .692,.856,.021,.897)
    water = graph.math("MAXIMUM",wick,drops)
    pigment = graph.mul(albedo,(.269,.314,.297),water,name="Dark, saturated pores")
    salt = graph.remap(graph.math("ADD",spread,grain),1.164,1.391,0,.307)
    pigment = graph.mix(pigment,(.417,.389,.337),salt,name="Salt bloom")
    algae = graph.remap(graph.math("ADD",flow,grain),1.023,1.331,0,.734)
    light = graph.remap(z,-2.781,-1.033,.014,1.)
    pigment = graph.mul(pigment,(.423,.641,.233),graph.math("MULTIPLY",light,algae),
                        name="Algae near the head of the stair")
    graph.put(bs.inputs["Base Color"],pigment)
    graph.put(bs.inputs["Roughness"],graph.mix(rough,.357,water))
    graph.put(bs.inputs["Coat Weight"],graph.math("MULTIPLY",water,.219))
    graph.put(bs.inputs["Coat Roughness"],graph.remap(grain,.251,.778,.126,.32))
    graph.arrange(out)
    return mat


def bonded_wall(b,length,z0,z1,rand,course=.343,bed=.699):
    """Exterior at Y=0, with recessed mortar behind individual dressed blocks."""
    b.box((0,.292,(z0+z1)/2),(length,.519,z1-z0),"vault",tint=.539)
    rows = max(1,round((z1-z0)/course))
    h = (z1-z0)/rows
    stone = damp("stone")
    granite = damp("granite")
    for j in range(rows):
        left = -length/2
        z = z0+h*(j+.5)
        while left<length/2-.01:
            w = bed*rand.uniform(.76,1.228)
            if j%2 and left==-length/2:
                w *= .547
            if left+w>length/2-.264:
                w = length/2-left
            d = rand.uniform(.107,.156)
            shade = rand.uniform(.792,1.114)
            if rand.random()<.082:
                shade *= .76
            material = granite if rand.random()<.071 else stone
            if -.731<z<.067 and rand.random()<.143:
                shade *= .752
            b.box((left+w/2,.108-d/2,z),(w-rand.uniform(.008,.017),d,h-.011),
                  material,bevel=rand.uniform(.012,.028),tint=shade)
            left += w


def tread(b,left,right,y,z,rand):
    """A rounded, chipped nosing. The two traffic lines polish the limestone."""
    n = max(6,round((right-left)/.149))
    points,faces = [],[]
    for i in range(n+1):
        x = left+(right-left)*i/n
        lane = exp(-((abs(x)-.595-.128*sin(1.57*y))/.421)**2)
        dip = -.009*lane+rand.uniform(-.003,.002)
        wear = rand.uniform(-.007,.008)+.017*lane
        edge = rand.uniform(.013,.024)
        profile = [(.029,-RISER-.083),(.02+wear,-.081),(-.008+wear,-.053),
                   (-.017+wear,-edge),(.016+wear,dip-.002),
                   (.091,dip),(.194,dip*.63),(PITCH+.011,-.002),
                   (PITCH+.011,-RISER-.083)]
        size = len(profile)
        points.extend((x,y+PITCH-u,z+v) for u,v in profile)
        if i:
            start = (i-1)*size
            for j in range(size):
                p,q = start+j,start+(j+1)%size
                faces.append((p,p+size,q+size,q))
    faces.extend([tuple(range(size)),tuple(range(len(points)-1,len(points)-size-1,-1))])
    b.mesh(points,[tuple(reversed(f)) for f in faces],damp("stone"),
           tint=rand.uniform(.834,1.207))


def landing(b,y0,y1,z,n,rand):
    b.box((0,(y0+y1)/2,z-.139),(RADIUS*2+.069,y1-y0,.218),"vault",tint=.614)
    w = RADIUS*2/n
    for i in range(n):
        b.box(((i+.5-n/2)*w,(y0+y1)*.5,z-.075),(w-.009,y1-y0-.008,.153),
              damp("stone"),bevel=.018,tint=rand.uniform(.86,1.146))


def stair_height(y):
    """Floor height in the clear centre of the stair, in street coordinates."""
    if y<START:
        return GRADE
    if y<MID:
        return GRADE-RISER*(1+int((y-START)/PITCH))
    if y<SECOND:
        return GRADE-14*RISER
    return GRADE-RISER*min(28,15+int((y-SECOND)/PITCH))


def stair(b):
    rand = Random(13027)
    landing(b,-.294,START+.013,GRADE+.012,4,rand)
    landing(b,MID-.001,SECOND+.012,GRADE-14*RISER,5,rand)
    for run,start in enumerate((START,SECOND)):
        z = GRADE-14*RISER*run-.359
        b.beam((0,start-.076,z+.043),(0,start+14*PITCH+.076,z-14*RISER-.043),
               RADIUS*2+.192,.223,"vault",tint=.562)
        for j in range(14):
            y = start+j*PITCH
            top = GRADE-(run*14+j+1)*RISER
            split = rand.uniform(-.178,.123)
            edges = [-RADIUS-.023,split,RADIUS+.023]
            if (run+j)%2:
                edges = [edges[0],split-.683,split+.712,edges[-1]]
            for x0,x1 in zip(edges,edges[1:]):
                tread(b,x0+.004,x1-.004,y,top,rand)
    landing(b,FOOT-.007,10.025,DECK,4,rand)
    landing(b,10.283,ENTRY+.004,DECK,4,rand)
    drain_cover(b,0,10.154,DECK,RADIUS*2,.261)
    for k in (-1,1):
        with b.transform(loc=(k*RADIUS,5.298,0),rot=-k*pi/2):
            bonded_wall(b,10.862,DECK-.232,.367,rand,course=.339,bed=.792)
        # A low plaster fillet follows the flights into the two landings.
        for y,h in ((START,GRADE),(SECOND,GRADE-14*RISER)):
            a,c = y-.057,y+14*PITCH-.057
            b.beam((k*1.778,a,h+.086),(k*1.778,c,h-14*RISER+.086),
                   .183,.174,damp("granite"),bevel=.015,tint=.921)
        for y,h,length in ((MID,GRADE-14*RISER,REST),(FOOT,DECK,.504)):
            b.box((k*1.778,y-.057+length/2,h+.079),(.183,length,.164),
                  damp("granite"),bevel=.017,tint=.913)
        handrail(b,k)


def handrail(b,k):
    x = k*1.521
    h = .908
    points = [(k*1.733,-.064,GRADE+h-.122),(x,-.064,GRADE+h-.081),
              (x,.025,GRADE+h),(x,START-.082,GRADE+h),
              (x,MID-.082,GRADE-14*RISER+h),
              (x,SECOND-.082,GRADE-14*RISER+h),
              (x,FOOT-.082,DECK+h),(x,9.982,DECK+h),
              (x,10.041,DECK+h-.079),(k*1.796,10.043,DECK+h-.093)]
    b.rope(points,.044,"iron",n=10,tint=.742)
    for i in range(2):
        for j in (0,5,10,14):
            y = (START if not i else SECOND)-.082+j*PITCH
            rail = GRADE+h-(14*i+j)*RISER
            z = rail-.163
            b.cyl((k*1.776,y,z),(k*1.837,y,z),.104,"iron",n=12)
            b.rope([(k*1.811,y,z),(k*1.59,y,z),(x,y,z+.031),(x,y,rail)],
                   .024,"iron",n=7)
            b.cyl((x,y,z-.017),(x,y,z+.046),.039,"brass",n=8,tint=.781)
            for q in (-1,1):
                b.ball((k*1.769,y+.061*q,z),.019,"steel",n=6,rings=3,tint=.478)
            if j in (5,10):
                slope = RISER/PITCH
                b.cyl((x,y-.041,rail+slope*.041),(x,y+.041,rail-slope*.041),
                      .053,"brass",n=9,tint=.578)


def drain_cover(b,x,y,z,width,length):
    b.box((x,y,z-.178),(width+.026,length+.029,.093),"basalt",tint=.437)
    b.box((x,y,z-.102),(width+.022,length+.034,.057),"puddle")
    for k in (-1,1):
        b.box((x,y+k*(length/2-.019),z-.016),(width,.051,.049),"iron",tint=.529)
    n = max(4,round(width/.063))
    for i in range(n):
        dx = (i+.5-n/2)*width/n
        b.box((x+dx,y,z-.012),(.026,length-.044,.038),
              "iron" if i%11 else "rust",bevel=.004,tint=.657)
    for i in range(-2,3):
        b.box((x+i*width/5,y,z-.051),(.058,length,.062),"rust",tint=.617)


def guard_panel(b,length,seed):
    """Peened wrought iron with opposed scrolls and flattened spear points."""
    rand = Random(seed)
    for z,thickness in ((.595,.063),(1.108,.057),(1.217,.061)):
        b.box((0,0,z),(length,.068,thickness),"iron",bevel=.007,tint=.713)
    count = round(length/.137)
    for j in range(1,count):
        x = length*(j/count-.5)
        shade = rand.uniform(.49,.92)
        b.box((x,0,.903),(.023,.026,.687),"iron",tint=shade)
        b.box((x,-.009,1.162),(.037,.034,.044),"rust",rot=.073,tint=.611)
        b.cyl((x,0,1.232),(x,0,1.283),.031,"iron",n=6,r2=.023,tint=.717)
        b.cyl((x,0,1.274),(x,0,1.323),.012,"iron",n=4,r2=.041,tint=shade)
        b.cyl((x,0,1.321),(x,0,1.401),.041,"iron",n=4,r2=.001,tint=shade)
    for k in (-1,1):
        x = k*(length/2-.081)
        b.box((x,0,.809),(.057,.069,.799),"iron")
        b.box((x,0,.497),(.147,.161,.074),"iron",bevel=.011)
        b.ball((x,0,1.277),.069,"brass",n=8,rings=4,tint=.633)
        for t in (.731,.97):
            b.box((x,0,t),(.084,.082,.077),"rust",bevel=.009,tint=.724)
    for j in (-1,0,1):
        x = length*j*.252
        for k in (-1,1):
            points = []
            for i in range(20):
                angle = 2.119+i*1.781*pi/19
                r = .163-.113*i/19
                points.append((x+k*(.102+r*cos(angle)),-.038,.842+r*sin(angle)))
            b.rope([(x,-.034,1.085),*points],.013,"iron",n=5,tint=.767)
        civic.ring(b,x,-.035,.731,.102,.014,"iron",segments=12,sides=5)


def lamp(b,scale=1,lit=True):
    """Glazed, six-panel oil lamp centred on the wick."""
    with b.transform(scale=scale):
        b.cyl((0,0,-.292),(0,0,-.202),.082,"iron",n=6,r2=.187)
        b.cyl((0,0,-.214),(0,0,-.177),.189,"brass",n=6,r2=.172,tint=.683)
        b.cyl((0,0,-.183),(0,0,.184),.153,"light" if lit else "glass",
              n=6,r2=.191,tint=.891 if lit else .517)
        b.cyl((0,0,.175),(0,0,.206),.226,"brass",n=6,tint=.713)
        b.cyl((0,0,.201),(0,0,.314),.226,"iron",n=6,r2=.067,tint=.693)
        b.cyl((0,0,.307),(0,0,.357),.062,"rust",n=8,r2=.068,tint=.627)
        b.cyl((0,0,.348),(0,0,.391),.092,"iron",n=8,r2=.031)
        for i in range(6):
            a = tau*i/6
            x,y = cos(a),sin(a)
            b.cyl((.157*x,.157*y,-.197),(.193*x,.193*y,.202),.014,"iron",n=6)
            b.ball((.194*x,.194*y,.182),.024,"brass",n=6,rings=3)
        civic.ring(b,0,0,.413,.067,.013,"iron",segments=12,sides=5)


def street_edge(b):
    rand = Random(1139)
    # The coping overlaps both street layers while the ashlar below it
    # extends below the level of the slotted paving.
    for k in (-1,1):
        x = k*2.08
        for i in range(10):
            y = (i+.5)*1.063
            b.box((x,y,.342),(.673,1.054,.152),"granite",bevel=.019,tint=.969)
            b.box((x,y,.432),(.756,1.057,.121),"sandstone",
                  bevel=.024,tint=rand.uniform(.69,.953))
        for i in range(4):
            with b.transform(loc=(x,(i+.5)*2.641,0),rot=k*pi/2):
                guard_panel(b,2.635,rand.randrange(1000))
        for j,y in enumerate((.037,5.289,10.541)):
            with b.transform(loc=(x,y,0)):
                b.box((0,0,.062),(.818,.847,.534),"granite",bevel=.043,tint=.754)
                b.box((0,0,.712),(.644,.681,.913),damp("stone"),bevel=.029,tint=.919)
                b.box((0,0,1.139),(.739,.748,.116),"granite",bevel=.017,tint=1.034)
                b.box((0,0,1.251),(.821,.823,.151),"sandstone",bevel=.027,tint=.934)
                if not j:
                    civic.lathe(b,[(1.32,.223),(1.383,.247),(1.438,.154),(1.527,.157),
                                   (1.601,.087),(1.956,.057),(2.017,.119),(2.083,.094)],
                                "iron",n=12,tint=.882)
                    with b.transform(loc=(0,0,2.441),rot=.262):
                        lamp(b,1.31)
                    for p in (-1,1):
                        b.box((p*.141,-.352,.717),(.031,.062,.487),"brass",tint=.647)
                    for v in (.48,.948):
                        b.box((0,-.352,v),(.313,.061,.036),"brass",tint=.621)
                    b.box((0,-.346,.718),(.274,.059,.467),"lacquer",bevel=.013,tint=.476)
                    for i in range(3):
                        a = i*tau/3+pi/2
                        civic.ring(b,.067*cos(a),-.384,.718+.067*sin(a),.057,.01,
                                   "brass",segments=12,sides=5)
                else:
                    b.cyl((0,0,1.328),(0,0,1.408),.173,"iron",n=9,r2=.154)
                    b.ball((0,0,1.52),.167,"granite",n=12,rings=6)
    with b.transform(loc=(0,10.572,0)):
        b.box((0,0,.631),(4.552,.886,.467),"vault",tint=.926)
        for j in range(5):
            x = (j-2)*.913
            b.box((x,0,.901),(.901,.991,.142),"sandstone",bevel=.024,tint=.951)
        b.box((0,0,.991),(4.121,.891,.057),"granite",bevel=.019,tint=.737)


def ring_block(b,start,end,y0,y1,inner,outer,material,shade,bevel=.013):
    """Radial ashlar. The intrados is inset by a modest, worn chamfer."""
    p = bevel/inner
    verts = []
    for a,c,u,v,r in ((start+p,end-p,y0+bevel,y1-bevel,inner),
                      (start,end,y0,y1,inner+bevel),(start,end,y0,y1,outer)):
        for t,y in ((a,u),(a,v),(c,v),(c,u)):
            verts.append((-r*cos(t),y,SPRING+r*sin(t)))
    faces = [(0,1,2,3),(11,10,9,8)]
    for row in (0,4):
        for j in range(4):
            a = row+j
            c = row+(j+1)%4
            faces.append((a,a+4,c+4,c))
    b.mesh(verts,faces,material,tint=shade)


def barrel(b,start,end,rand):
    """Continuous mortar bed carrying staggered courses of real wedge stones."""
    n = 21
    r = RADIUS+.029
    stone = damp("stone")
    mortar = damp("vault")
    for j in range(n):
        a,c = pi*j/n,pi*(j+1)/n
        x,h = -r*cos(a),SPRING+r*sin(a)
        u,z = -r*cos(c),SPRING+r*sin(c)
        b.face([(x,start,h),(x,end,h),(u,end,z),(u,start,z)],mortar,tint=.674,
               uv=[(start,a*r),(end,a*r),(end,c*r),(start,c*r)])
        y = start
        while y<end-.03:
            length = rand.uniform(.526,.884)
            if y==start and j%2:
                length *= .554
            if y+length>end-.242:
                length = end-y
            radius = RADIUS+rand.uniform(-.009,.011)
            tone = rand.uniform(.68,1.037)
            tint = (tone,tone*.846,tone*.762) if rand.random()<.137 else tone
            ring_block(b,a+.0018,c-.0018,y+.004,y+length-.004,radius,RADIUS+.207,
                       stone,tint,rand.uniform(.007,.014))
            y += length


def transverse_arch(b,y,rand):
    """Projecting transverse ribs and their sandstone imposts."""
    for k in (-1,1):
        x = k*(RADIUS-.092)
        for j in range(5):
            height = (SPRING-DECK)/5
            b.box((x,y,DECK+height*(j+.5)),(.286,.439,height-.007),
                  damp("granite") if not j else damp("stone"),
                  bevel=.018,tint=rand.uniform(.843,1.109))
        b.box((x,y,SPRING-.096),(.406,.587,.19),damp("stone"),bevel=.023,tint=1.197)
        b.box((x,y,SPRING-.228),(.371,.511,.083),damp("sandstone"),bevel=.014,tint=.856)
        b.box((x,y,DECK+.117),(.389,.533,.232),damp("granite"),bevel=.021,tint=.766)
    for j in range(17):
        rin = RADIUS-rand.uniform(.203,.224)
        ring_block(b,pi*j/17+.0021,pi*(j+1)/17-.0021,y-.22,y+.22,
                   rin-.064 if j==8 else rin,RADIUS+.064,damp("sandstone"),
                   rand.uniform(.686,.941),.017)


def gate(b,k):
    """A gate leaf pinned in the open position, with a latch and forged straps."""
    width = 1.379
    sign = -k
    x = sign*width/2
    for z in (.137,.361,1.526,1.733):
        b.box((x,0,z),(width+.061,.097,.082),"iron",bevel=.009,tint=.63)
    for j in range(11):
        v = j/10
        dx = sign*width*v
        h = 1.807+v*.201
        w = .068 if j in (0,10) else .033
        b.box((dx,0,(h+.084)*.5),(w,.057,h-.084),"iron",tint=.537+j*.027)
        b.cyl((dx,0,h-.041),(dx,0,h+.037),.043,"rust",n=6,r2=.031,tint=.647)
        b.cyl((dx,0,h+.018),(dx,0,h+.137),.049,"iron",n=4,r2=.002,tint=.637)
        for z in (.136,1.738):
            b.ball((dx,-.05,z),(.025,.016,.025),"steel",n=6,rings=3,tint=.573)
        if j<10:
            civic.ring(b,dx+sign*width/20,-.023,.253,.066,.011,
                       "iron",segments=10,sides=4)
    b.beam((0,.038,.289),(sign*width,.038,1.451),.045,.039,"rust",tint=.562)
    b.beam((0,-.028,1.793),(sign*width,-.028,1.99),.049,.046,"iron")
    for z in (.24,1.614):
        b.cyl((0,0,z-.078),(0,0,z+.126),.066,"rust",n=8,tint=.773)
        b.box((x*.446,-.05,z),(.612,.024,.089),"iron",bevel=.004)
        for i in range(3):
            b.ball((sign*(.104+.186*i),-.068,z),.021,"steel",n=6,rings=3,tint=.482)
    b.box((sign*(width-.097),-.046,.994),(.224,.087,.314),"iron",bevel=.018)
    b.box((sign*(width-.119),-.101,1.031),(.254,.069,.071),"rust",bevel=.009)
    b.cyl((sign*(width-.122),-.102,1.03),(sign*(width-.122),-.173,1.03),.027,"brass",n=9)
    civic.ring(b,sign*(width-.122),-.169,.953,.083,.016,"iron",segments=13)
    if k==-1:
        # Hanging by one end from the latch. An open shackle hangs at the foot.
        for i in range(13):
            with b.transform(loc=(width-.118,-.173,.875-i*.045),rot=i*pi/2,
                             scale=(.82,1,1.419)):
                civic.ring(b,0,0,0,.022,.0059,"iron",segments=8,sides=5)
        with b.transform(loc=(width-.088,-.167,.273),rot=-.314):
            arc = [(.041*cos(t*pi/8),0,.041*sin(t*pi/8)) for t in range(9)]
            b.rope([(.041,0,-.011),*arc,(-.041,0,-.081)],.009,"iron",n=7)
            b.box((0,0,-.103),(.124,.063,.109),"brass",bevel=.014,tint=.624)
            b.cyl((0,-.027,-.098),(0,-.037,-.098),.013,"iron",n=7)


def portal(b):
    rand = Random(777)
    r = 1.462
    y = 10.113
    with b.transform(loc=(0,y,0)):
        civic.reveal(b,4.636,DECK-.027,.651,DECK,r,SPRING,r,
                     damp("ashlar"),ENTRY-y,n=16,inside=True)
        for j in range(19):
            key = (j==9)
            ring_block(b,j*pi/19+.0015,(j+1)*pi/19-.0015,-.196 if key else -.149,.341,
                       r-.064 if key else r-.011,r+.297 if key else r+.243,
                       damp("sandstone"),rand.uniform(.704,1.097),.018)
        for k in (-1,1):
            x = k*(r+.147)
            for j in range(6):
                h = (SPRING-DECK)/6
                b.box((x,-.043,DECK+(j+.5)*h),(.33,.183,h-.009),
                      damp("sandstone"),bevel=.019,tint=rand.uniform(.66,.928))
            b.box((x,-.11,SPRING-.074),(.381,.317,.157),
                  damp("stone"),bevel=.017,tint=1.183)
            b.box((x,-.121,DECK+.136),(.379,.311,.273),
                  damp("granite"),bevel=.027,tint=.847)
            for z in (.284,1.652):
                b.box((k*1.451,.243,DECK+z),(.163,.157,.167),"iron",bevel=.011)
            with b.transform(loc=(k*1.397,.23,DECK+.033),rot=-k*(1.443 if k==1 else 1.386)):
                gate(b,k)
        for j in range(3):
            a = tau*j/3+pi/2
            civic.ring(b,.077*cos(a),-.209,SPRING+r+.105+.077*sin(a),
                       .073,.012,"brass",segments=15,sides=5,tint=.743)
        for j in range(5):
            count = 5+j%2
            w = 3.638/count
            z = SPRING+r+.526+j*.317
            for i in range(count):
                mat = damp("stone") if j<4 else "granite"
                b.box(((i+.5-count/2)*w,-.036,z),(w-.008,.117,.308),mat,
                      bevel=.017,tint=rand.uniform(.762,1.049))
    # Rear headwall at pavement level. The back is also visible from the lane.
    b.box((0,10.558,.182),(4.378,.837,.604),"vault",tint=.899)
    for i in range(6):
        b.box(((i-2.5)*.725,10.514,.207),(.707,.941,.473),
              "stone",bevel=.026,tint=rand.uniform(.723,1.115))
    # Hinges are held clear by oak scotches on the landing.
    for k in (-1,1):
        b.box((k*1.206,11.646,DECK+.057),(.29,.211,.124),
              "wood",rot=k*.433,bevel=.014,tint=.619)
        b.box((k*1.213,11.657,DECK+.127),(.214,.094,.033),"rust",rot=k*.433)


def floor(b,start,end,rand):
    drain = -1.326
    slot = .219
    a,c = drain-slot/2,drain+slot/2
    b.box((0,(start+end)/2,DECK-.246),(2*RADIUS+.116,end-start,.181),
          "basalt",tint=.571)
    b.box((drain,(start+end)*.5,DECK-.112),(slot+.027,end-start,.103),"puddle")
    count = round((end-start)/.592)
    run = (end-start)/count
    for j in range(count):
        y = start+(j+.5)*run
        b.box(((a-RADIUS)/2,y,DECK-.083),(a+RADIUS+.014,run-.006,.157),
              damp("granite"),bevel=.013,tint=rand.uniform(.783,1.163))
        x = c
        while x<RADIUS-.02:
            dx = rand.uniform(.532,.967)
            if j%2==0 and x==c:
                dx *= .661
            if x+dx>RADIUS-.226:
                dx = RADIUS-x+.022
            mat = damp("stone") if rand.random()>.193 else damp("granite")
            b.box((x+dx/2,y,DECK-.081+rand.uniform(-.005,.004)),
                  (dx-.007,run-.008,.167),mat,bevel=.014,tint=rand.uniform(.681,1.011))
            x += dx
        for k in (-1,1):
            b.box((drain+k*(slot/2+.02),y,DECK-.027),(.056,run-.009,.043),
                  damp("granite"),bevel=.008,tint=.523)
        if j%7 in (0,1):
            for i in range(9):
                b.box((drain,y+run*(i-4)/9,DECK-.009),(slot+.037,.026,.026),"iron",
                      tint=rand.uniform(.43,.71))


def lamp_recess(b,lit):
    """Stone reveal and flue-darkened recess, built into the wall thickness."""
    r = .338
    base = DECK+.768
    spring = DECK+1.477
    civic.reveal(b,1.187,DECK-.177,SPRING+.126,base,r,spring,r,
                 damp("ashlar"),.493,n=8)
    for k in (-1,1):
        b.box((k*.539,.249,DECK+.962),(.177,.478,2.278),damp("vault"),tint=.708)
    civic.quad(b,-r,r,.492,base,spring+r,"soot",.497)
    civic.stone_ring(b,r-.017,spring,r,.111,-.068,.186,
                     damp("stone"),n=7,seed=83)
    for k in (-1,1):
        for j in range(3):
            h = (spring-base)/3
            b.box((k*(r+.044),-.014,base+(j+.5)*h),(.131,.146,h-.009),
                  damp("stone"),bevel=.008,tint=.89+j*.078)
    b.box((0,.183,base-.023),(.931,.669,.139),damp("granite"),bevel=.016)
    b.cyl((0,.141,base+.036),(0,.141,base+.111),.178,"iron",n=9,r2=.126)
    with b.transform(loc=(0,.141,base+.338),rot=.259):
        lamp(b,.812,lit)
    b.cyl((0,.276,spring+.197),(0,.276,spring+.391),.064,"soot",n=9)


def gallery(start,end,count,seed,pipe=True):
    b = Batch()
    rand = Random(seed)
    lights = []
    floor(b,start,end,rand)
    length = (end-start)/count
    for i in range(count):
        a = start+i*length
        c = a+length
        barrel(b,a,c,rand)
        for k in (-1,1):
            edges = [(a,c)]
            if k==(-1 if (i+seed)%2 else 1):
                y = a+length*(.614 if i==0 else .461)
                lit = not (seed==87 and i==1)
                edges = [(a,y-.5935),(y+.5935,c)]
                with b.transform(loc=(k*RADIUS,y,0),rot=-k*pi/2):
                    lamp_recess(b,lit)
                if lit:
                    lights.append((k*(RADIUS+.059),y,DECK+1.106,rand.uniform(23,34),.136))
            for y0,y1 in edges:
                with b.transform(loc=(k*RADIUS,(y0+y1)/2,0),rot=-k*pi/2):
                    bonded_wall(b,y1-y0,DECK-.13,SPRING+.133,rand,.337,.71)
        if i:
            transverse_arch(b,a,rand)
    if pipe:
        conduit(b,start,end,seed)
    return b,lights


def conduit(b,start,end,seed):
    """Low, strapped iron water main, displaced inwards at the masonry piers."""
    x = RADIUS-.283
    z = DECK+.371
    n = max(3,round((end-start)/1.933))
    start += .519
    end -= .519
    b.cyl((x,start,z),(x,end,z),.078,"iron",n=12,tint=.71)
    for y,k in ((start,-1),(end,1)):
        elbow = [(x+.137*(1-cos(i*pi/12)),y+k*.137*sin(i*pi/12),z)
                 for i in range(7)]
        elbow.append((RADIUS+.067,y+k*.137,z))
        b.rope(elbow,.078,"iron",n=12,tint=.687)
        b.cyl((RADIUS-.11,y+k*.137,z),(RADIUS,y+k*.137,z),
              .137,"rust",n=12,tint=.635)
    for j in range(n+1):
        y = start+(end-start)*j/n
        b.cyl((x,y-.076,z),(x,y+.069,z),.097,"rust",n=12,tint=.69)
        b.cyl((x,y-.018,z),(x,y+.012,z),.112,"iron",n=12,tint=.541)
        b.box((x+.117,y,z-.089),(.324,.082,.036),"iron")
        b.box((RADIUS-.039,y,z-.096),(.083,.123,.223),"iron",bevel=.011)
        for k in (-1,1):
            b.ball((x-.094,y,z+k*.051),.019,"steel",n=6,rings=3,tint=.583)
    if seed==71:
        y = start+3.164
        b.cyl((x,y,z),(x-.202,y,z),.069,"brass",n=10,r2=.031,tint=.689)
        with b.transform(loc=(x-.223,y,z),rot=-pi/2):
            civic.ring(b,0,0,0,.17,.021,"rust",segments=16)
            for i in range(4):
                a = tau*i/4
                b.beam((0,0,0),(.166*cos(a),0,.166*sin(a)),.026,.024,"iron")


def crossing():
    """Intersection of two perpendicular barrel vaults with a carved central boss."""
    b = Batch()
    r = RADIUS
    n = 24
    rand = Random(331)
    floor(b,-r,r,rand)
    for side in range(4):
        with b.transform(rot=side*pi/2):
            for i in range(n):
                a,c = pi*i/n,pi*(i+1)/n
                x,z = -r*cos(a),SPRING+r*sin(a)
                u,v = -r*cos(c),SPRING+r*sin(c)
                points = [(x,-r,z),(x,-abs(x),z),(u,-abs(u),v),(u,-r,v)]
                if i==0:
                    points.pop(0)
                if i==n-1:
                    points.pop(-1)
                b.face(points,damp("ashlar"),tint=.812,
                       uv=[(p[1],a*r if p[0]==x else c*r) for p in points])
                # Barrels have an outer mortar bed; return it at each crossing
                # springer, behind the voussoirs of the projecting rib.
                b.face([(-rad*cos(t),-r,SPRING+rad*sin(t))
                        for t,rad in ((a,r-.023),(a,r+.119),(c,r+.119),(c,r-.023))],
                       damp("vault"),tint=.594)
            curve = []
            for i in range(n//2+1):
                a = pi*i/n
                x = -r*cos(a)
                curve.append((x,x,SPRING+r*sin(a)-.039))
            b.rope(curve,.109,damp("sandstone"),n=9,tint=.724)
            transverse_arch(b,-r+.044,rand)
    top = SPRING+r
    b.cyl((0,0,top-.166),(0,0,top+.021),.339,damp("sandstone"),n=12)
    b.cyl((0,0,top-.247),(0,0,top-.134),.226,"granite",n=12,r2=.3)
    # Cast access plate directly above the collecting sump.
    b.cyl((0,0,DECK-.029),(0,0,DECK+.016),.516,"rust",n=32,tint=.538)
    b.cyl((0,0,DECK+.013),(0,0,DECK+.027),.461,"iron",n=32,tint=.547)
    for i in range(-6,7):
        x = i*.062
        b.box((x,0,DECK+.029),(.018,2*(.42**2-x*x)**.5,.009),
              "iron",tint=rand.uniform(.567,.846))
    for j in range(10):
        a = tau*j/10
        x,y = .488*cos(a),.488*sin(a)
        b.cyl((x,y,DECK+.012),(x,y,DECK+.031),.019,"steel",n=6,tint=.487)
    return b


def terminal(b,end,kind):
    """Close each end of the tunnel, retaining a barred store and service door."""
    with b.transform(loc=(0,end,0)):
        rand = Random(int(end*437))
        top = SPRING+RADIUS+.177
        if kind in ("west","east"):
            bonded_wall(b,2*RADIUS+.329,DECK-.166,top,rand)
        if kind=="north":
            r = .882
            spring = DECK+2.073
            civic.reveal(b,2*RADIUS+.187,DECK-.216,top,DECK,r,spring,r,
                         damp("ashlar"),.383,n=10)
            civic.stone_ring(b,r-.021,spring,r,.235,-.188,.327,
                             damp("sandstone"),n=9,seed=134)
            for k in (-1,1):
                for j in range(6):
                    h = (spring-DECK)/6
                    b.box((k*(r+.087),-.047,DECK+h*(j+.5)),(.213,.245,h-.008),
                          damp("stone"),bevel=.014,tint=rand.uniform(.683,1.026))
            civic.quad(b,-r-.027,r+.027,.369,DECK-.009,spring+r+.044,"char",.29)
            with b.transform(loc=(0,0,DECK)):
                civic.entry(b,2*r,2.061,.227,"wood")
                b.box((0,.184,2.057),(2*r,.136,.128),"timber",bevel=.019)
            for j in range(-5,6):
                x = r*j/6
                b.cyl((x,.154,spring),(x,.154,spring+(r*r-x*x)**.5+.018),
                      .021,"iron",n=7)
        if kind=="east":
            y = -2.911
            for j in range(-12,13):
                x = j*.143
                top = SPRING+(RADIUS*RADIUS-x*x)**.5
                b.box((x,y,(top+DECK)/2),(.037,.057,top-DECK+.035),"iron",
                      tint=rand.uniform(.412,.857))
                for z in (.224,1.631):
                    b.ball((x,y-.05,DECK+z),.022,"steel",n=6,rings=3,tint=.423)
            for z in (.224,1.631):
                b.box((0,y,DECK+z),(RADIUS*2,.086,.087),"iron",bevel=.007)
            b.beam((-.864,y,DECK+.283),(.866,y,DECK+1.573),.052,.084,"rust")
            for k in (-1,1):
                b.box((.864*k,y,DECK+1.183),(.096,.086,2.368),"iron")
            b.box((.774,y-.062,DECK+1.06),(.219,.096,.263),"iron",bevel=.016)
            civic.ring(b,.738,y-.117,DECK+1.04,.088,.016,"brass",segments=12)


def pendant(b):
    z = SPRING+RADIUS-.958
    with b.transform(loc=(0,0,z)):
        lamp(b,.986)
        b.cyl((0,0,.462),(0,0,.718),.017,"iron",n=8)
        b.cyl((0,0,.621),(0,0,.769),.052,"brass",n=8,r2=.117,tint=.723)
    return [(0,0,z-.018,48,.157)]


def stair_lamps(b):
    lights = []
    for k,y,energy in ((-1,4.872,19),(1,8.537,25)):
        z = stair_height(y)+1.73
        with b.transform(loc=(k*RADIUS,y,z),rot=-k*pi/2):
            b.box((0,-.045,.276),(.136,.091,.499),"iron",bevel=.023,tint=.614)
            b.beam((0,-.086,.426),(0,-.536,.426),.046,.048,"iron",bevel=.008)
            b.rope([(0,-.079,.091),(0,-.128,.234),(0,-.174,.289),(0,-.223,.327),
                    (0,-.331,.39),(0,-.377,.417)],.019,"iron",n=7)
            b.ball((0,-.527,.425),.046,"brass",n=8,rings=4,tint=.71)
            for h in (.096,.457):
                b.ball((0,-.096,h),.024,"iron",n=7,rings=3)
            with b.transform(loc=(0,-.442,0),rot=pi/2):
                lamp(b,.947)
        lights.append((k*(RADIUS-.442),y,z,energy,.129))
    return lights


def stair_debris():
    """Weeds in the curb, tracked grit and leaves trapped against the side stones."""
    w = Workshop(6613)
    b = w.b
    rng = w.r
    for k in (-1,1):
        for i in range(27):
            y = rng.uniform(.371,9.78)
            h = stair_height(y)
            x = k*rng.uniform(1.593,1.693)
            for j in range(rng.randrange(2,8)):
                ox = x+rng.uniform(-.079,.079)
                oy = y+rng.uniform(-.053,.053)
                if stair_height(oy)!=h:
                    continue
                size = rng.uniform(.012,.043)
                b.ball((ox,oy,h-.001),(size,1.16*size,.587*size),"moss",
                       n=6,rings=3,tint=rng.uniform(.36,.691))
            for j in range(rng.randrange(1,6)):
                w.leaf((x,y,h+.007),rng.uniform(.044,.138),rng.uniform(.021,.044),
                       rng.uniform(0,tau),rng.uniform(.583,1.157),rng.uniform(-.083,-.007))
        for i in range(37):
            y = rng.uniform(.149,9.913)
            ix = rng.randrange(10)
            if ix<3:
                y = (ix+.5)*1.063+rng.uniform(-.091,.106)
            z = (.342,.06,-.308,-.653)[rng.randrange(4)]
            x = k*1.796
            if z<stair_height(y):
                continue
            for j in range(rng.randrange(3,8)):
                size = rng.uniform(.017,.067)
                oy = y+rng.uniform(-.09,.09)
                b.ball((x,oy,z),(size,.897*size,.453*size),"moss",n=6,rings=3,
                       tint=rng.uniform(.264,.682))
            if rng.random()<.676:
                for j in range(rng.randrange(3,7)):
                    w.leaf((x,y,z),rng.uniform(.053,.202),rng.uniform(.012,.038),
                           (pi if k==1 else 0)+rng.uniform(-.982,.982),
                           rng.uniform(.337,.899),rng.uniform(-.037,.033))
    for run,start in enumerate((START,SECOND)):
        for i in range(14):
            h = GRADE-RISER*(run*14+i+1)
            for j in range(rng.randrange(4,20)):
                k = rng.choice((-1,1))
                x = k*rng.uniform(.592 if j==0 else 1.017,1.666)
                y = start+i*PITCH+rng.uniform(.031,.273)
                size = rng.uniform(.004,.021)
                b.ball((x,y,h-.002),(size,size*.69,size*.641),
                       rng.choice(("granite","soil","mud","brick")),n=5,rings=3,
                       tint=rng.uniform(.467,.83))
            for j in range(rng.randrange(1,6)):
                k = rng.choice((-1,1))
                x = k*rng.uniform(.811 if j==0 else 1.206,1.645)
                y = start+i*PITCH+rng.uniform(.081,.251)
                leaf = rng.choice(("leaf","leaf","straw","moss","rust"))
                w.leaf((x,y,h-.001),rng.uniform(.036,.107),rng.uniform(.023,.051),
                       rng.uniform(0,tau),rng.uniform(.391,.864),rng.uniform(-.01,.005),leaf)
    return b


def maintenance():
    """The drain has just been cleared. Lay boards over the open water channel."""
    w = Workshop(4192)
    b = w.b
    base = DECK+.004
    with b.transform(loc=(-1.328,14.137,base)):
        for j in range(6):
            b.box((0,(j-2.5)*.164,.023),(.684,.158,.046),"oak",
                  rot=.016*sin(11.32*j),bevel=.005,tint=w.r.uniform(.47,.751))
            for k in (-1,1):
                x,y = k*.175,(j-2.5)*.164
                b.cyl((x,y,.044),(x,y,.047),.009,"iron",n=6)
        w.cask((.097,.155,.045),.362,.186,.562,opened=True,handle=True)
        b.cyl((.097,.155,.209),(.097,.155,.264),.153,"puddle",n=16)
        w.coil((-.041,-.256,.046),.183,4,.013)
        b.cyl((-.164,.339,.098),(-.458,.543,1.451),.024,"oak",n=9,tint=.76)
        b.box((-.146,.339,.09),(.327,.117,.082),"timber",bevel=.012,tint=.831)
        for i in range(14):
            x = -.146+.02*(i-6.5)
            b.box((x,.34,.049),(.016,.104,.036),"straw",rot=w.r.uniform(-.15,.15),
                  tint=w.r.uniform(.301,.534))
    # A shallow timber platform takes a cache of flour clear of the waterline.
    with b.transform(loc=(-1.281,27.588,base)):
        for j in range(3):
            b.box(((j-1)*.234,0,.067),(.066,1.786,.136),"timber",bevel=.011)
        for j in range(10):
            b.box((0,(j-4.5)*.176,.159),(.705,.169,.047),"oak",bevel=.006,
                  tint=w.r.uniform(.512,.781))
        w.sack((.037,-.529,.181),.639,.273,-.324,stripe="russet")
        w.sack((-.034,.07,.181),.697,.303,.787)
        w.sack((.041,.596,.181),.594,.242,-.741)
    for i in range(224):
        x = w.r.choice((-1,1))*w.r.uniform(1.074,1.736)
        y = w.r.uniform(11.091,19.644)
        if -1.438<x<-1.21:
            continue
        r = w.r.uniform(.007,.031)
        b.ball((x,y,DECK+.002),(r,.811*r,r*w.r.uniform(.358,.974)),
               w.r.choice(("granite","brick","soil")),n=5,rings=3,tint=.657)
    return b


def storeroom(west):
    w = Workshop(1041 if west else 1052)
    b = w.b
    z = DECK+.004
    if west:
        # Keeper's stool and a half-empty mug under the oil lamp.
        w.chair((-.939,4.625,z),.552,.641)
        w.pottery((-.916,4.611,z+.552),.119,.057,.638,"cup","ceramic",.779)
        b.cyl((-.916,4.611,z+.604),(-.916,4.611,z+.626),.046,"mud",n=16)
        for j,x in enumerate((-.747,-.014,.693)):
            w.cask((x,6.047+.094*cos(j*7.16),z),.913+j*.074,.339,j*.837,
                   wood="wood" if j else "oak")
        w.box_crate((.431,5.361,z),.873,.532,.497,.119,sealed=True)
        w.box_crate((.376,5.404,z+.514),.642,.452,.413,-.056)
        w.sack((-.416,5.423,z),.678,.272,.034)
        with b.transform(loc=(1.383,4.705,z),rot=-pi/2):
            for k in (-1,1):
                for p in (-1,1):
                    b.box((k*1.249,p*.212,.871),(.09,.09,1.743),
                          "timber",bevel=.009,tint=.818)
                b.beam((k*1.253,.257,.324),(-k*1.253,.257,1.579),.066,.046,"wood")
            for j in range(3):
                h = .222+j*.665
                for k in (-1,1):
                    b.box((0,k*.119,h-.026),(2.635,.232,.052),"oak",
                          bevel=.007,tint=w.r.uniform(.514,.74))
            w.box_crate((-.671,-.028,.221),.831,.429,.435,-.053,sealed=True)
            w.sack((.062,0,.221),.534,.22,.386)
            w.sack((.662,-.009,.221),.584,.231,-.468)
            for j in range(4):
                w.pottery(((j-1.5)*.516,w.r.uniform(-.059,.047),.887),
                          w.r.uniform(.299,.473),w.r.uniform(.119,.164),j*.74,
                          mat="pottery" if j else "ceramic",tint=w.r.uniform(.6,.819))
            w.coil((-.779,.01,1.552),.192,4,.013)
            w.textiles((-.049,-.017,1.552),.798,.413,.094,"canvas",.052)
            w.textiles((-.039,-.014,1.646),.754,.396,.086,"blue",-.084)
    else:
        for j in range(3):
            for i in range(2 if j!=2 else 1):
                x,y = -.735+j*.839,9.884+.059*sin(2.871*j)
                w.box_crate((x,y,z+.541*i),.766,.589,.523,.077*sin(3.421*j+i),
                            wood="oak" if (i+j)%2 else "wood",sealed=True)
        w.cask((.727,8.872,z),1.054,.339,.652)
        w.cask((.043,8.548,z),.831,.291,-.751)
        w.sack((-.297,9.083,z),.734,.267,.766)
        w.box_crate((1.146,4.745,z),.855,.511,.478,1.44,sealed=True)
        w.textiles((1.128,4.704,z+.496),.659,.459,.121,"sack",1.532)
    return b


def build():
    objects = []
    def place(b,name,lights=(),junction=False,angle=0):
        x,y,z = ORIGIN
        if junction:
            y += JUNCTION
        objects.append(b.finish(name,MASONRY,(x,y,z),angle))
        for u,v,h,power,size in lights:
            loc = (x+u*cos(angle)-v*sin(angle),y+u*sin(angle)+v*cos(angle),h)
            objects.append(photography.point_light("Wick • "+name,power,(1,.524,.244),
                                                   loc,size,OIL))

    b = Batch()
    stair(b)
    portal(b)
    street_edge(b)
    place(b,"Open descent • Stair and ironwork",stair_lamps(b))
    place(stair_debris(),"Open descent • Weeds and grit")

    b,lights = gallery(ENTRY,JUNCTION-RADIUS,2,71)
    place(b,"South gallery • Conduit",lights)
    place(maintenance(),"Drain keeper • Timber duckboards")
    b = crossing()
    place(b,"Sump • Quadripartite vault",pendant(b),True)
    b,lights = gallery(JUNCTION+RADIUS,END,3,87)
    terminal(b,END,"north")
    place(b,"North gallery • Service door",lights)
    b,lights = gallery(RADIUS,6.6,1,201,False)
    terminal(b,6.6,"west")
    place(b,"West bay • Cellar",lights,True,pi/2)
    place(storeroom(True),"West bay • Oil and provisions",(),True,pi/2)
    b,lights = gallery(RADIUS,10.5,2,122,False)
    terminal(b,10.5,"east")
    place(b,"East bay • Strongroom",lights,True,-pi/2)
    place(storeroom(False),"East bay • Bonded goods",(),True,-pi/2)
    return objects
