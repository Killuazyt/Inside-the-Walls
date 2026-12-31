"""Mitras royal court, in metres, centred on the carriage drive.

The two transverse ranges and the three spires follow the aerial layout of
the capital. The principal gate opens to the south. All passages, galleries,
drum and nave are built in the same frame as the surrounding city.
"""
from math import cos, sin, sqrt, hypot, pi, tau
from random import Random

import bpy
import civic
import materials
import sina_arch as arch
from kit import Batch, instance, COLOR


COLLECTION = "04  |  Mitras • Royal Court  ·  米特拉斯王宫"
BLUE = (.185,.321,.587)
TERRACOTTA = (.923,1.251,1.341)
CHALK = (.926,.979,1.047)
GILT = (1.094,.957,.781)
FRONT = 2.88
REAR = 171.12
GATE_DEPTH = 21.12
GATE_RADIUS = 5.727
DECK = 1.331
DRUM_CENTER = (0,93,0)
DRUM_RADIUS = 18.627
DRUM_FACES = 24
DRUM_BASE = 30.784
DRUM_TOP = 55.814
PORTAL_RADIUS = 4.044
PORTAL_SPRING = 8.879
LOWER_RADIUS = 16.936
LOWER_WALL = LOWER_RADIUS*cos(pi/12)
HALL_WIDTH = 44.8
HALL_TOP = 26.718
HALL_LINTEL = 14.13
LAMP_POSITIONS = ((5.2667,0),(15.8,0),(26.3333,0),(15.8,10.764),(15.8,-10.764))
LAMP_HEIGHT = 6.871
WRITING_BAYS = (2,5,7)


def atlas_material(key):
    """Low-detail atlas shares the court palette without bitmap dependencies."""
    name = "Atlas | Court • "+key.title()
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    code,rough,metal = materials.BASE[key]
    colour = materials.rgb(code)
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*colour,1.)
    mat.roughness = rough
    mat.metallic = metal
    mat.use_nodes = True
    g = materials.Graph(mat.node_tree)
    tint = g.node("Attribute",attribute_name=COLOR).outputs["Vector"]
    bs = g.node("BsdfPrincipled",{"Base Color":g.mul(colour,tint),
                                 "Metallic":metal,"Roughness":rough})
    out = g.node("OutputMaterial",{"Surface":bs.outputs[0]})
    g.arrange(out)
    return mat


def mesh(b,label,lod):
    # Pale limestone dressings form one order across the different buildings.
    tones = {"stone":(1.208,1.271,1.348),"sandstone":(1.091,1.238,1.414),
             "ashlar":(1.264,1.309,1.381),"marble":(.893,.923,.939)}
    slots = {b.mats[key]:v for key,v in tones.items() if key in b.mats}
    for i,slot in enumerate(b.slots):
        if slot in slots:
            r,g,c = slots[slot]
            p,q,s = b.tints[i]
            b.tints[i] = r*p,g*q,c*s
    if not lod:
        b.mats = {atlas_material(k):i for k,i in b.mats.items()}
    return b.data("Mitras • "+label)


def crown(b,size,rich):
    """Gold coronet, three rings, and paired sprays of laurel."""
    with b.transform(scale=size):
        shield = [(-.917,.776),(-.883,-.161),(-.731,-.469),(-.442,-.716),
                  (0,-.978),(.442,-.716),(.731,-.469),(.883,-.161),(.917,.776)]
        b.face([(x,-.073,z) for x,z in shield],"lacquer",tint=.632)
        b.rope([(x,-.092,z) for x,z in shield+[shield[0]]],.067,"gold",n=7)
        for i in range(3):
            a = tau*i/3+pi/2
            civic.ring(b,.347*cos(a),-.144,.347*sin(a)+.039,.311,.054,"gold",segments=24)
        b.box((0,-.073,.845),(1.508,.187,.172),"brass",bevel=.027)
        for j in range(-2,3):
            x = j*.337
            h = 1.396 if j%2==0 else 1.183
            b.face([(x-.186,-.146,.856),(x+.186,-.146,.856),(x*1.217,-.128,h)],"gold")
            b.ball((x*1.217,-.159,h),.072,"gold",n=7,rings=4)
        if not rich:
            return
        for k in (-1,1):
            stem = []
            for j in range(23):
                t = j/22
                x = k*(.491+3.736*t)
                z = -1.071+1.139*t+.169*sin(5.681*t)
                stem.append((x,-.092,z))
                for sign in (-1,1):
                    b.ball((x,-.107,z+sign*.131),(.226,.091,.071),"sandstone",
                           rot=(0,-sign*k*.597,0),n=7,rings=4,tint=1.049)
            b.rope(stem,.041,"brass",n=5)


def finial(b,z,size,lod):
    with b.transform(loc=(0,0,z),scale=size):
        b.box((0,0,.142),(.612,.612,.287),"stone",bevel=.028 if lod else 0)
        b.cyl((0,0,.243),(0,0,.584),.234,"sandstone",n=8,r2=.137)
        if lod:
            civic.lathe(b,[(.561,.176),(.644,.279),(.912,.347),(.989,.317),
                           (1.143,.198),(1.216,.287),(1.248,.279),(1.344,.069)],
                        "marble",n=12)
            b.ball((0,0,1.408),.114,"gold",n=8,rings=4)
        else:
            b.cyl((0,0,.517),(0,0,1.364),.309,"sandstone",n=6,r2=.112)


def cornice(b,width,z,lod,depth=.516):
    arch.cornice(b,width,z,depth,"sandstone",lod,spacing=.472)
    b.box((0,-depth*.612,z-.202),(width,depth*.621,.067),"brass",tint=GILT)
    b.box((0,-depth*.433,z+.154),(width,depth+.183,.183),"stone",tint=1.054)


def facade(b,length,levels,bays,seed,lod,mode="wall"):
    """One range, including its openings, axial steps and arcade where needed."""
    rand = Random(seed)
    step = length/bays
    bottom = levels[0]
    upper = levels[-1]
    balcony = mode=="balcony"
    gallery = mode=="gallery"
    entry = mode in ("entrance","balcony","gallery")
    for j in range(bays):
        x = (j+.5-bays/2)*step
        with b.transform(loc=(x,0,0)):
            for i,(z,h) in enumerate(zip(levels,levels[1:])):
                wall = "ashlar" if i==0 else "rose"
                tint = .927 if not i else TERRACOTTA
                y = 0
                if gallery and i==0:
                    y = 4.239
                    arch.loggia(b,step,z,h,y,"sandstone","ashlar",lod,seed+j)
                with b.transform(loc=(0,y,0)):
                    if entry and j==bays//2 and i==0:
                        width = min(1.507,step*.347)
                        arch.arched_door(b,step,z,h,width,wall,"sandstone","lacquer",
                                         lod,seed+53*j)
                        if not gallery:
                            civic.plinth_steps(b,width*2+.514,z,1.517,4)
                        if lod:
                            for k in (-1,1):
                                civic.lantern(b,k*(width+.361),-.104,z+2.547)
                        continue
                    rounded = i==1 and lod
                    access = balcony and i==1 and abs(j-bays//2)<2
                    r = min(step*.25,.937 if i<2 else .731)
                    sill = z+(.101 if access else 1.123 if i==0 else .772)
                    lintel = h-(.819+r if rounded else .854)
                    style = "round" if rounded else "flat"
                    quality = lod if i<2 or balcony else 0
                    arch.window(b,step,z,h,r,sill,lintel,style,quality,wall,tint,
                                "sandstone","lacquer",rand,access=access)
                    if lod and i>1:
                        b.box((0,-.074,lintel+.071),(2*r+.43,.209,.149),"sandstone")
                        for k in (-1,1):
                            b.box((k*(r+.062),-.033,(sill+lintel)/2),
                                  (.135,.144,lintel-sill),"sandstone")
                        if i==2 and j%2==0:
                            b.box((0,-.099,lintel+.194),(2*r+.557,.316,.103),
                                  "stone",tint=1.032)
    for i,z in enumerate(levels[1:-1]):
        depth = .371 if i==0 else .193
        b.box((0,-depth*.417,z-.097),(length,depth+.036,.227),
              "sandstone",tint=1.077)
        if i==0 and lod:
            b.box((0,-.109,z-.342),(length,.277,.173),"stone",tint=1.099)
    for j in range(bays+1):
        x = (j/bays-.5)*(length-.721)
        with b.transform(loc=(x,0,0)):
            if lod:
                arch.pilaster(b,.526,levels[1]+.116,upper-.461,.206,"sandstone")
            elif j in (0,bays):
                b.box((0,-.123,upper/2),(.542,.337,upper),"sandstone")
    if gallery:
        civic.plinth_steps(b,length-.87,bottom,.869,3)
        if lod:
            for j in range(1,bays,2):
                x = (j+.5-bays/2)*step
                civic.lantern(b,x+.976,4.176,3.147)
    if balcony:
        if lod:
            arch.balcony(b,step*2.777,1.159,levels[1]+.124,"stone")
            for k in (-1,1):
                with b.transform(loc=(k*(length/2-.847),0,levels[1]+1.681)):
                    arch.drape(b,1.177,upper-levels[1]-2.46,seed+k,"blue")
        with b.transform(loc=(0,-.091,0)):
            arch.pediment(b,length*.713,upper+.581,2.649,.594,"sandstone",ornate=bool(lod))
        if lod:
            with b.transform(loc=(0,-.681,upper+1.581)):
                crown(b,.622,False)
        for k in (-1,1):
            a = length*.3565
            b.face([(k*a,-.106,upper+.601),(k*a,5.436,upper+.601),
                    (0,5.436,upper+3.229),(0,-.106,upper+3.229)][::k],
                   "slate",tint=BLUE)
    cornice(b,length,upper,lod)
    if lod and length>17:
        for k in (-1,1):
            x = k*(length/2-.361)
            b.rope([(x,-.411,upper+.212),(x,-.449,upper-.482),
                    (x,-.286,upper-.826),(x,-.286,bottom+.361),
                    (x,-.489,bottom+.173)],.069,"copper",n=8,tint=.713)
            b.cyl((x,-.419,upper-.421),(x,-.419,upper-.047),.094,
                  "copper",n=8,r2=.178,tint=.724)
            for z in levels[:-1]:
                b.cyl((x,-.286,z+.818),(x,-.286,z+.936),.089,"iron",n=8)
                b.box((x,-.142,z+.877),(.052,.293,.061),"iron")


def range_block(width,depth,bays,lod,seed,mode="wall",square=False,side_walls=False):
    """Hipped wings and taller, nearly square pavilion ends."""
    b = Batch()
    rand = Random(seed)
    levels = [.396,5.436,10.183,14.297,18.246]
    if square:
        levels = [.627,5.794,10.577,14.915,18.739,22.102]
    top = levels[-1]
    a = width/2
    d = depth/2
    b.box((0,d,levels[0]/2-.221),(width,depth,levels[0]+.442),"vault",tint=.813)
    b.box((0,d,levels[0]-.089),(width+.243,depth+.262,.171),"stone")
    for z in levels[1:]:
        b.box((0,d,z-.091),(width,depth,.181),"stone",tint=.814)
    b.box((0,d,top+.136),(width+.216,depth+.209,.271),"ashlar")
    facade(b,width,levels,bays,seed,lod,mode)
    with b.transform(loc=(0,depth,0),rot=pi):
        facade(b,width,levels,bays,seed+7,lod,"entrance" if square else "wall")
    if square or side_walls:
        for k in (-1,1):
            with b.transform(loc=(k*a,d,0),rot=k*pi/2):
                facade(b,depth,levels,round(depth/4.22),seed+11*k,lod)
    a += .433
    d += .433
    z = top+.212
    if square:
        profile = [(a,d,z),(a-3.392,d-3.392,z+5.276),
                   (a-6.638,d-6.638,z+7.689),(1.436,1.436,z+8.138)]
    else:
        run = min(a,d)
        profile = [(a,d,z),(a-.43*run,d-.43*run,z+3.311),
                   (a-.89*run,d-.89*run,z+5.164)]
    with b.transform(loc=(0,depth/2,0)):
        arch.hipped_roof(b,profile,"slate",BLUE,lod,seed)
        if square:
            high = profile[-1][2]
            b.box((0,0,high+.041),(3.054,3.054,.179),"sandstone")
            civic.spire(b,[(high+.119,2.152),(high+.477,1.164),(high+1.122,.409),
                           (high+2.237,.101)],"slate",n=4,phase=pi/4,ribs="gold",tint=BLUE)
            if lod:
                civic.vane(b,high+2.189,1.047)
        if lod:
            for side in range(4 if square else 2):
                yaw = side*pi/(2 if square else 1)
                reach = d if not square or side%2==0 else a
                length = 2*(a if not square or side%2==0 else d)-6.337
                count = max(2,round(length/5.294))
                pitch = (profile[1][2]-z)/(profile[0][1]-profile[1][1])
                with b.transform(rot=yaw):
                    for j in range(count):
                        x = (j+.5-count/2)*length/count
                        if mode=="balcony" and side==0 and abs(x)<width*.31:
                            continue
                        with b.transform(loc=(x,-reach+.912,z+pitch*.912-.151)):
                            arch.dormer(b,1.413,1.561,pitch,"sandstone",1,square)
            if not square:
                for k in (-1,1):
                    x = k*(a-4.397)
                    y = rand.uniform(-1.775,1.673)
                    with b.transform(loc=(x,y,0)):
                        arch.flue(b,z+5.55,1.276,"ashlar",1,seed+k)
    return b


def gate_leaf(b,width,h,side):
    """A hinged, open, pierced carriage gate. Coordinates are relative to its pintle."""
    k = -side
    for z in (.235,.821,h-.669,h-.161):
        b.box((k*width/2,0,z),(width,.171,.13),"iron",bevel=.019)
        b.box((k*width/2,-.087,z),(width,.026,.03),"brass")
    for j in range(4):
        x = k*width*j/3
        b.box((x,0,h/2),(.136,.207,h),"lacquer",bevel=.016)
        b.cyl((x,0,h-.103),(x,0,h+.153),.116,"brass",n=8,r2=.064)
        b.ball((x,0,h+.183),.114,"gold",n=9,rings=5)
    count = max(8,round(width/.217))
    for i in range(1,count):
        x = k*(i/count)*width
        z = h+.057+.357*sin(pi*i/count)
        b.cyl((x,0,.118),(x,0,z),.036,"iron",n=6)
        b.cyl((x,0,z-.037),(x,0,z+.161),.072,"gold",n=6,r2=.009)
        for q in (.463,h-.411):
            civic.ring(b,x-.104*k,-.037,q,.096,.017,"brass",segments=10,sides=4)
    for z in (.143,1.161,h-1.463,h-.279):
        b.cyl((0,0,z-.129),(0,0,z+.153),.119,"iron",n=9)
        b.box((0,.083,z),(.231,.331,.126),"iron")
    with b.transform(loc=(k*width/2,-.142,h/2)):
        crown(b,min(width*.153,.819),False)


def passage(b,width,r,spring,top,depth,lod,seed,large):
    """Full-depth barrel vault with independent arch rings on both elevations."""
    n = 16 if lod else 7
    civic.reveal(b,width,.013,top,.013,r,spring,r,"ashlar",depth=depth,n=n,inside=True)
    b.box((0,depth/2,-.067),(2*r,depth,.155),"paving",tint=1.047)
    for j in (0,1):
        with b.transform(loc=(0,j*depth,0),rot=pi*j):
            w = .674 if large else .351
            if lod:
                civic.stone_ring(b,r-.038,spring,r,w,-.246,.401,"sandstone",n=n,seed=seed+j)
                civic.moulding(b,r+w,spring,r+w,-.227,.094,"marble",n=n)
                civic.moulding(b,r+.121,spring,r+.119,-.293,.059,"brass",n=n)
                b.box((0,-.303,spring+r+w*.417),(w*1.328,.517,w*1.319),
                      "marble",bevel=.042)
                for k in (-1,1):
                    with b.transform(loc=(k*(r+w/2),0,0)):
                        arch.rustication(b,w,.016,spring,"sandstone",seed+13*k)
                        b.box((0,-.064,spring),(w+.315,.733,.347),"marble",bevel=.032)
            else:
                civic.moulding(b,r+w*.41,spring,r+w*.41,-.117,w*.469,
                               "sandstone",n=6)
    if lod:
        for j in range(5):
            y = .441+j*(depth-.882)/4
            civic.moulding(b,r-.016,spring,r-.016,y,.167 if large else .097,"stone",n=n)
            if j in (0,1) and large:
                continue
            for k in (-1,1):
                with b.transform(loc=(k*r,y,0),rot=-k*pi/2):
                    arch.pilaster(b,.441,.014,spring,.206,"sandstone")
                    if large:
                        civic.lantern(b,0,-.188,3.771)
        if large:
            for k in (-1,1):
                with b.transform(loc=(k*(r-.188),.641,.081),rot=-k*1.529):
                    gate_leaf(b,r-.206,spring-.811,k)


def gatehouse(lod):
    b = Batch()
    w,d = 37.2,GATE_DEPTH
    h0,h1,h2,top = 7.331,13.614,18.901,23.242
    passage(b,17.2,GATE_RADIUS,6.693,h1,d,lod,317,True)
    for k in (-1,1):
        with b.transform(loc=(k*13.6,0,0)):
            passage(b,10,2.264,4.187,h0,d,lod,371+k,False)
    for j in (0,1):
        with b.transform(loc=(0,d*j,0),rot=pi*j):
            rand = Random(490+j)
            for k in (-1,1):
                with b.transform(loc=(k*13.6,0,0)):
                    arch.window(b,10,h0,h1,1.345,h0+1.05,h1-2.179,"round",lod*2,
                                "ashlar",1.033,"sandstone","lacquer",rand)
                    b.box((0,-.116,h0-.124),(10,.322,.294),"sandstone",tint=.971)
                if lod:
                    for x in (7.74,17.28):
                        with b.transform(loc=(k*x,-.212,.019)):
                            arch.order(b,top-1.187,.817,"sandstone",True)
                    with b.transform(loc=(k*10.317,0,6.763)):
                        arch.drape(b,1.649,top-7.994,j+k,"blue")
                    for reach in (6.546,16.197):
                        with b.transform(loc=(k*reach,-.173,3.692),scale=1.428):
                            civic.lantern(b,0,0,0)
            for i,(z,h) in enumerate(((h1,h2),(h2,top))):
                bays = ((-13.425,10.35),(-5.5,5.5),(0,5.5),(5.5,5.5),(13.425,10.35))
                for x,bay in bays:
                    access = not i and abs(x)<6.7
                    sill = z+(.101 if access else .984)
                    r = 1.397 if abs(x)>9 else 1.118
                    with b.transform(loc=(x,0,0)):
                        arch.window(b,bay,z,h,r,sill,h-(.946 if i else .847+r),
                                    "brow" if i else "round",2*lod,"rose",TERRACOTTA,
                                    "sandstone","lacquer",rand,access=access)
                b.box((0,-.146,z-.139),(w,.349,.311),"sandstone",tint=1.067)
            if lod:
                arch.balcony(b,13.851,1.307,h1+.129,"stone")
                for k in (-1,1):
                    with b.transform(loc=(k*13.425,0,h1+.353)):
                        b.box((0,-.145,0),(4.726,.382,.247),"marble",bevel=.028)
                        b.box((0,-.19,-.197),(4.864,.329,.128),"brass")
            cornice(b,w,top,lod)
            with b.transform(loc=(0,-.154,0)):
                arch.pediment(b,22.743,top+.504,3.851,.873,"marble",True)
            with b.transform(loc=(0,-1.021,top+1.83)):
                crown(b,.984,bool(lod))
            for k in (-1,1):
                b.face([(k*11.371,-.173,top+.514),(k*11.371,5.347,top+.514),
                        (0,5.347,top+4.362),(0,-.173,top+4.362)][::k],"slate",tint=BLUE)
                with b.transform(loc=(k*17.227,0,0)):
                    finial(b,top+.242,1.771,lod)
    for k in (-1,1):
        with b.transform(loc=(k*w/2,d/2,0),rot=k*pi/2):
            civic.quad(b,-d/2,d/2,0,-.327,h1,"ashlar")
            civic.quad(b,-d/2,d/2,0,h1,top,"rose",TERRACOTTA)
            cornice(b,d,top,lod)
    b.box((0,d/2,top+.073),(w,d,.301),"stone")
    with b.transform(loc=(0,d/2,0)):
        arch.hipped_roof(b,[(w/2+.464,d/2+.477,top+.186),
                           (w/2-3.661,d/2-3.674,top+4.371),
                           (w/2-8.113,d/2-8.126,top+6.366)],
                        "slate",BLUE,2*lod,216)
        for k in (-1,1):
            if lod:
                with b.transform(loc=(k*6.684,0,0)):
                    arch.flue(b,top+7.916,1.384,"ashlar",1,k)
    return b


def gilded_leaf(b,side):
    """Coffered inner face and external cast ornaments of a heavy hinged door."""
    k = -side
    w,h = PORTAL_RADIUS-.137,PORTAL_SPRING-DECK-.091
    b.box((k*w/2,0,h/2),(w,.208,h),"lacquer",bevel=.041)
    for j in range(3):
        for i in range(2):
            x = k*w*(i+.5)/2
            z = h*(j+.5)/3
            for q in (-1,1):
                b.box((x,q*.106,z),(w/2-.26,.101,h/3-.286),"brass",bevel=.027,tint=.764)
                b.box((x,q*.161,z),(w/2-.361,.064,h/3-.381),"lacquer",
                      bevel=.029,tint=.579)
                b.box((x,q*.192,z),(w/2-.543,.044,h/3-.582),"lacquer",bevel=.017)
                civic.ring(b,x,q*.216,z,.288,.028,"brass",segments=16)
                b.ball((x,q*.223,z),(.172,.051,.172),"gold",n=10,rings=5)
    for j in range(4):
        z = .248+j*(h-.489)/3
        b.cyl((0,0,z-.203),(0,0,z+.203),.149,"brass",n=10)
        b.ball((0,0,z+.236),.108,"brass",n=8,rings=4)
        for q in (-1,1):
            b.box((k*w*.211,q*.164,z),(w*.44,.096,.123),"iron",bevel=.017)
            for i in range(5):
                b.ball((k*w*(i+.5)*.082,q*.221,z),.043,"gold",n=7,rings=4)
    for q in (-1,1):
        y = q*.289
        x = k*(w-.193)
        civic.ring(b,x,y,1.433,.224,.037,"brass",segments=22)
        b.cyl((x,q*.074,1.671),(x,y,1.671),.084,"gold",n=8)


def hall_door(b,lod,front):
    """Three-dimensional doors rotate inward, leaving a walkable approach."""
    r,z = PORTAL_RADIUS,PORTAL_SPRING
    civic.reveal(b,14.411,DECK,HALL_LINTEL,DECK,r,z,r,"ashlar",depth=1.337,n=16)
    civic.stone_ring(b,r-.04,z,r,.611,-.238,.711,"sandstone",n=15 if lod else 6)
    civic.moulding(b,r+.598,z,r+.598,-.211,.156,"marble",n=14 if lod else 6)
    b.box((0,-.299,z+r+.31),(.96,.759,.941),"marble",bevel=.063)
    for k in (-1,1):
        x = k*(r+.317)
        with b.transform(loc=(x,0,0)):
            arch.pilaster(b,.688,DECK,z,.272,"sandstone",bool(lod))
            if lod:
                with b.transform(loc=(k*.118,-.253,DECK+3.174),scale=1.749):
                    civic.lantern(b,0,0,0)
        if lod:
            angle = 1.231 if front else .449
            with b.transform(loc=(k*(r-.111),.493,DECK+.041),rot=-k*angle):
                gilded_leaf(b,k)
    if not lod:
        return
    b.box((0,.48,z-.046),(2*r,.316,.229),"lacquer",bevel=.026)
    for i in range(1,16):
        a = i*pi/16
        b.beam((0,.492,z),(r*cos(a),.492,z+r*sin(a)),.049,.071,"brass")
    for radius in (.442,1.297,3.604):
        civic.moulding(b,radius,z,radius,.487,.061,"brass",n=13)
    with b.transform(loc=(0,.216,z+1.523)):
        crown(b,.717,False)


def hall_front(b,lod,front):
    w = HALL_WIDTH
    a = w/2
    h = HALL_TOP
    n = 9
    rand = Random(9823+front)
    hall_door(b,lod,front)
    half = a-7.2055
    for k in (-1,1):
        for i in range(3):
            step = half/3
            x = k*(7.2055+(i+.5)*step)
            with b.transform(loc=(x,0,0)):
                arch.window(b,step,DECK,HALL_LINTEL,1.426,DECK+2.212,10.417,
                            "round",lod*2,"ashlar",.977,"sandstone","lacquer",rand)
                if lod:
                    for j in range(-4,5):
                        b.box((j*.286,.047,6.999),(.049,.034,6.92),"brass",tint=.633)
                    for z in (4.252,9.694):
                        b.box((0,.029,z),(2.87,.091,.063),"iron")
    b.box((0,-.166,HALL_LINTEL-.104),(w,.427,.354),"marble")
    for i,(z,head) in enumerate(((HALL_LINTEL,20.817),(20.817,h))):
        for j in range(n):
            x = (j+.5-n/2)*w/n
            with b.transform(loc=(x,0,0)):
                r = 1.217 if not i else .961
                arch.window(b,w/n,z,head,r,z+1.079,head-(2.357 if not i else 1.178),
                            "round" if not i else "flat",2*lod if front else lod,"rose",TERRACOTTA,
                            "sandstone","lacquer",rand)
                if i and lod:
                    b.box((0,-.184,head-.913),(2.692,.427,.157),"sandstone",tint=1.117)
        b.box((0,-.087,head-.131),(w,.297,.299),"sandstone")
    cornice(b,w,h,lod,.77)
    if not front:
        civic.plinth_steps(b,14.921,DECK,3.641,9)
        for k in (-1,1):
            with b.transform(loc=(k*6.17,-.827,DECK)):
                arch.order(b,h-DECK-.686,1.007,"sandstone",False)
        with b.transform(loc=(0,-.389,0)):
            arch.pediment(b,17.236,h+.329,3.247,1.346,"marble")
        return
    b.box((0,-2.511,DECK/2-.128),(39.671,5.241,DECK+.256),"ashlar")
    b.box((0,-2.511,DECK-.078),(39.833,5.411,.184),"marble",bevel=.028,tint=.871)
    with b.transform(loc=(0,-5.127,0)):
        civic.plinth_steps(b,37.971,DECK,3.096,9)
    for k in (-1,1):
        for i,x in enumerate((6.416,10.469,14.527,18.514)):
            with b.transform(loc=(k*x,-3.597,DECK)):
                arch.order(b,h-DECK-1.227,1.043,"marble",bool(lod))
            if i==3:
                with b.transform(loc=(k*x,-.259,DECK)):
                    arch.order(b,h-DECK-1.227,.989,"marble",False)
        if lod:
            with b.transform(loc=(k*8.423,-3.843,11.037)):
                arch.drape(b,1.943,h-13.122,k,"blue")
            with b.transform(loc=(k*19.351,-7.287,0)):
                b.box((0,0,.584),(1.583,1.804,1.272),"ashlar")
                b.box((0,0,1.221),(1.794,1.957,.241),"sandstone",bevel=.046)
                finial(b,1.331,2.063,1)
    for z,span,depth,size,mat in ((-1.198,40.566,5.116,.394,"sandstone"),
             (-.743,40.862,5.427,.613,"ashlar"),(-.376,41.398,5.73,.142,"gold"),
             (-.167,41.537,5.866,.317,"marble"),(.093,41.838,6.115,.231,"sandstone")):
        b.box((0,-2.432,h+z),(span,depth,size),mat,bevel=.019 if lod else 0)
    if lod:
        for j in range(-4,5):
            x = j*4.066
            b.box((x,-2.492,h-1.436),(3.872,4.222,.133),"sandstone",bevel=.021)
            b.box((x,-2.492,h-1.533),(3.347,3.667,.109),"marble",bevel=.026)
            with b.transform(loc=(x,-2.492,h-1.581),rot=(pi/2,0,0)):
                civic.ring(b,0,0,0,.731,.081,"brass",segments=22)
                civic.ring(b,0,0,0,.526,.056,"sandstone",segments=18)
    with b.transform(loc=(0,-4.593,0)):
        arch.pediment(b,42.428,h+.367,5.519,1.147,"marble",True)
    with b.transform(loc=(0,-5.713,h+2.372)):
        crown(b,1.477,bool(lod))
    for k in (-1,1):
        b.face([(k*21.212,-4.612,h+.351),(k*21.212,2.613,h+.351),
                (0,2.613,h+5.892),(0,-4.612,h+5.892)][::k],"slate",tint=BLUE)
        b.face([(k*21.212,-4.612,h+.218),(k*21.212,2.613,h+.218),
                (k*21.212,2.613,h+.377),(k*21.212,-4.612,h+.377)][::k],
               "sandstone",tint=.837)
        # The rear tympanum closes the gable over the portico where it rises
        # above the sloping apron at the base of the drum.
        b.face([(0,2.605,h-.154),(k*21.212,2.605,h+.344),
                (0,2.605,h+5.893)][::-k],"slate",tint=BLUE)
        b.cyl((k*21.21,-4.621,h+.351),(k*21.211,2.628,h+.351),.132,"brass",n=8)
    b.cyl((0,-4.594,h+5.904),(0,2.623,h+5.904),.147,"gold",n=8)


def hall_base(lod):
    b = Batch()
    a = HALL_WIDTH/2
    b.box((0,92.5,DECK/2-.227),(HALL_WIDTH,41,DECK+.454),"ashlar")
    b.box((0,92.5,DECK-.074),(HALL_WIDTH+.073,41.127,.151),"sandstone")
    for j,y in enumerate((72,113)):
        with b.transform(loc=(0,y,0),rot=j*pi):
            hall_front(b,lod,j==0)
    for k in (-1,1):
        with b.transform(loc=(k*a,92.5,0),rot=k*pi/2):
            civic.quad(b,-20.5,20.5,0,23.876,HALL_TOP,"ashlar")
            cornice(b,41,HALL_TOP,lod)
    # Exact square-to-round flashing, with the opening left free for the nave.
    corners = [(-a,72),(a,72),(a,113),(-a,113)]
    for j,(x0,y0) in enumerate(corners):
        x1,y1 = corners[(j+1)%4]
        for i in range(6):
            u,v = i/6,(i+1)/6
            a0,a1 = (j+u-.5)*pi/2,(j+v-.5)*pi/2
            r = DRUM_RADIUS-.216
            b.face([(x0+(x1-x0)*u,y0+(y1-y0)*u,HALL_TOP+.217),
                    (x0+(x1-x0)*v,y0+(y1-y0)*v,HALL_TOP+.217),
                    (r*sin(a1),93-r*cos(a1),DRUM_BASE-.411),
                    (r*sin(a0),93-r*cos(a0),DRUM_BASE-.411)],"slate",tint=BLUE)
    return b


def garden_light(b,width,bottom,top,lod):
    """Case window cut through both sides of the ceremonial gallery."""
    r = width*.303
    sill = bottom+1.074
    spring = top-r-.989
    civic.reveal(b,width,bottom,top,sill,r,spring,r,"ashlar",.791,n=9,inside=True)
    if not lod:
        civic.quad(b,-r,r,.267,sill,spring,"glass")
        arch.fanlight(b,r,spring,.261,frame="lacquer")
        return
    for i in (0,1):
        y = .804 if i else -.033
        civic.moulding(b,r+.067,spring,r+.067,y,.118,"marble",n=9)
        for k in (-1,1):
            b.box((k*(r+.119),y,(sill+spring)/2),(.233,.231,spring-sill+.116),"sandstone")
        b.box((0,y,sill-.099),(2*r+.664,.449,.193),"marble",bevel=.024)
    b.box((0,.257,spring),(2*r,.23,.156),"lacquer")
    b.box((0,.266,sill+.083),(2*r,.172,.164),"lacquer")
    for j in range(5):
        x = (j-2)*r/2
        b.box((x,.266,(spring+sill)/2),(.079,.154,spring-sill),"lacquer")
    # The upper fan and central pair of leaves are open toward the garden.
    for j in range(1,8):
        a = pi*j/8
        b.beam((0,.264,spring),(r*cos(a),.264,spring+r*sin(a)),.057,.064,"brass")
    for k in (-1,1):
        b.box((k*r*.746,.302,(sill+spring)/2),(r*.493,.013,spring-sill),"clear")
        for j in range(1,6):
            z = sill+(spring-sill)*j/6
            b.box((k*r*.746,.248,z),(r*.504,.097,.062),"lacquer")
        with b.transform(loc=(k*(r*.482),.267,sill),rot=-k*1.123):
            b.box((-k*r*.229,0,(spring-sill)/2),(r*.474,.018,spring-sill),"clear")
            for j in range(7):
                b.box((-k*r*.238,-.017,(spring-sill)*j/6),(r*.49,.084,.059),"lacquer")
            b.box((-k*r*.472,-.021,(spring-sill)/2),(.067,.084,spring-sill),"lacquer")


def register_ink(b,seed,scribe=None):
    """Two ruled pages. Each pen stroke lies on the curve of its own leaf."""
    glyph = {
        "A":[[(0,0),(3,9),(6,0)],[(1,3),(5,3)]],
        "B":[[(0,0),(0,9),(4,9),(6,7),(4,5),(0,5)],[(4,5),(6,3),(5,1),(4,0),(0,0)]],
        "C":[[(6,8),(4,9),(1,8),(0,5),(1,1),(4,0),(6,1)]],
        "D":[[(0,0),(0,9),(3,9),(6,7),(6,2),(3,0),(0,0)]],
        "E":[[(6,9),(0,9),(0,0),(6,0)],[(0,5),(5,5)]],
        "G":[[(6,8),(4,9),(1,8),(0,5),(1,1),(4,0),(6,1),(6,4),(4,4)]],
        "H":[[(0,0),(0,9)],[(6,0),(6,9)],[(0,5),(6,5)]],
        "I":[[(1,9),(5,9)],[(3,9),(3,0)],[(1,0),(5,0)]],
        "K":[[(0,0),(0,9)],[(6,9),(0,4),(6,0)]],
        "L":[[(0,9),(0,0),(6,0)]],
        "M":[[(0,0),(0,9),(3,4),(6,9),(6,0)]],
        "N":[[(0,0),(0,9),(6,0),(6,9)]],
        "O":[[(2,9),(5,9),(6,7),(6,2),(4,0),(1,0),(0,2),(0,7),(2,9)]],
        "R":[[(0,0),(0,9),(4,9),(6,7),(4,5),(0,5)],[(2,5),(6,0)]],
        "S":[[(6,8),(4,9),(1,9),(0,7),(1,5),(5,4),(6,2),(4,0),(1,0),(0,1)]],
        "T":[[(0,9),(6,9)],[(3,9),(3,0)]],
        "U":[[(0,9),(0,2),(2,0),(4,0),(6,2),(6,9)]],
        "W":[[(0,9),(1,0),(3,6),(5,0),(6,9)]],
        "Z":[[(0,9),(6,9),(0,0),(6,0)]],
        "1":[[(1,7),(4,9),(4,0)],[(2,0),(6,0)]],
        "2":[[(0,7),(2,9),(5,9),(6,7),(0,0),(6,0)]],
        "3":[[(0,8),(3,9),(6,8),(3,5),(5,4),(6,2),(4,0),(0,1)]],
        "4":[[(5,0),(5,9),(0,3),(6,3)]],
        "5":[[(6,9),(1,9),(0,5),(4,5),(6,3),(5,1),(3,0),(0,1)]],
        "6":[[(5,9),(2,8),(0,6),(0,2),(2,0),(5,0),(6,3),(5,5),(2,5),(0,4)]],
        "7":[[(0,9),(6,9),(2,0)],[(1,5),(6,5)]],
        "8":[[(3,5),(1,6),(0,8),(3,9),(6,8),(5,6),(1,4),(0,2),(2,0),(5,0),(6,3),(3,5)]],
        "9":[[(1,0),(4,1),(6,4),(5,8),(3,9),(0,8),(0,6),(2,4),(6,4)]],
    }
    glyph["0"] = glyph["O"]
    if scribe is None:
        from court_desk import Scribe
        scribe=Scribe(b,seed)
    rand=Random(seed)
    # Keep the clerk's original figures and prices independent of the extra
    # ink detail. The pen uses a separate random stream for its pressure.
    mark=scribe.rule
    def word(value,x,y,height,material="char"):
        for i,letter in enumerate(value):
            w=height*rand.uniform(.094,.103)
            base=x+height*.893*i
            baseline=y+rand.uniform(-.00086,.00086)
            slant=scribe.r.uniform(.11,.205)
            for line in glyph[letter]:
                pts=[(base+w*(u+slant*v),baseline+height*v/9) for u,v in line]
                widths=[height*rand.uniform(.083,.117) for j in line[1:]]
                scribe.letter(pts,height,widths,material=="russet",letter in "BCDGORS0235689")
    goods = (("KORN",3),("SALZ",7),("EISEN",8),("WEIN",5),("LEINEN",4),("SILBER",16),
             ("STEIN",2),("LEDER",6),("MILCH",2),("BROT",1),("HOLZ",2),("GOLD",38))
    for page,x in enumerate((-.309,.027)):
        word("MITRAS" if not page else "KASSE",x+(.072 if not page else .083),.192,.026,"russet")
        scribe.marks(x,page)
        for y in (.231,.178,.172,-.157,-.164,-.219):
            mark((x,y),(x+.281,y),.00166,"russet")
        for v in (0,.145,.201,.281):
            mark((x+v,-.219),(x+v,.172),.00114,"russet")
        total = 0
        for i,(label,price) in enumerate(rand.sample(goods,10)):
            y = .146-i*.0321
            count = rand.randrange(2,59)
            total += price*count
            word(label,x+.014,y,.0157)
            word(str(count),x+.187-len(str(count))*.01351,y,.0151)
            word(str(price*count),x+.269-len(str(price*count))*.01351,y,.0151)
            mark((x,y-.008),(x+.281,y-.008),.00061,"leather")
        word("SUMME",x+.013,-.198,.017,"russet")
        word(str(total),x+.269-len(str(total))*.01521,-.198,.017,"russet")


def writing_desk(b,seed):
    """Open register, quill, folded letters, wax seal and a chair out of place."""
    rand = Random(seed)
    for k in (-1,1):
        for q in (-1,1):
            with b.transform(loc=(k*.984,q*.408,0)):
                civic.lathe(b,[(0,.073),(.062,.081),(.123,.046),(.226,.068),
                               (.491,.033),(.534,.08),(.633,.071),(.716,.062)],
                            "wood",n=9,tint=.819)
                b.cyl((0,0,.079),(0,0,.113),.067,"brass",n=8)
        b.box((0,k*.411,.672),(2.118,.138,.197),"timber",bevel=.017)
        b.box((k*.983,0,.672),(.129,.947,.197),"timber",bevel=.017)
        b.box((k*.483,.473,.672),(.862,.078,.144),"wood",bevel=.011,tint=.679)
        b.ball((k*.483,.531,.679),(.034,.026,.037),"brass",n=7,rings=4)
    b.box((0,0,.783),(2.34,1.092,.106),"wood",bevel=.021,tint=.817)
    b.box((0,0,.819),(2.367,1.116,.019),"brass",bevel=.006)
    b.box((0,0,.841),(2.391,1.139,.029),"wood",bevel=.009,tint=.718)
    from court_desk import Scribe
    scribe=Scribe(b,seed)
    scribe.blotter()
    with b.transform(loc=(.07,.138,.8675),rot=rand.uniform(-.179,.251)):
        scribe.register()
        register_ink(b,seed,scribe)
    # The bottom binding rests partly on the leather pad. The three books
    # share its slight pitch, while keeping their original offset and yaw.
    for j in range(3):
        x=.89+rand.uniform(-.057,.033)
        angle=rand.uniform(-.292,.223)
        if j==0:
            start=x-.1935*cos(angle)-.2295*abs(sin(angle))
            end=x+.1815*cos(angle)+.2295*abs(sin(angle))
            tilt=.012/(end-.681) if start<.681 else 0.
        with b.transform((x,-.123,.856+j*.0794+tilt*(end-x)),(0.,tilt,0.)):
            with b.transform(rot=angle):
                scribe.closed_book(j)
    with b.transform(loc=(-.629,.166,.8675),rot=-.373):
        scribe.packets()
    with b.transform(loc=(-.463,-.249,.8675)):
        scribe.inkstand()
    with b.transform(loc=(-.956,-.193,.8555)):
        scribe.candlestick()
    # Preserve the established chair position across all five desk variants.
    for _ in range(2*39+5):
        rand.random()
    with b.transform(loc=(rand.uniform(-.349,.359),1.163,0),rot=rand.uniform(-.51,.267)):
        b.box((0,0,.451),(.617,.582,.108),"wood",bevel=.023,tint=.761)
        b.box((0,0,.532),(.614,.577,.111),"red",bevel=.038,tint=.559)
        for k in (-1,1):
            for q in (-1,1):
                b.cyl((k*.261,q*.237,.024),(k*.234,q*.218,.443),.038,"wood",n=7,r2=.054)
            b.cyl((k*.241,.232,.417),(k*.241,.278,1.17),.042,"wood",n=8)
            b.ball((k*.241,.278,1.19),.057,"brass",n=8,rings=4)
        b.box((0,.269,1.023),(.501,.083,.192),"wood",bevel=.029,tint=.696)


def gallery_lamp(b):
    """A hanging brass corona with individual wax candles."""
    z = LAMP_HEIGHT
    civic.lathe(b,[(12.747,.071),(12.811,.136),(12.884,.403),
                   (12.947,.409),(12.996,.315)],"brass",n=12)
    b.cyl((0,0,z+1.609),(0,0,12.796),.029,"iron",n=7)
    b.ball((0,0,z+1.622),.143,"brass",n=8,rings=5)
    for i in range(3):
        a = tau*i/3
        b.rope([(0,0,z+1.627),(.368*cos(a),.368*sin(a),z+.603),
                (.847*cos(a),.847*sin(a),z-.496)],.023,"brass",n=5)
    with b.transform(loc=(0,0,z-.526),rot=(pi/2,0,0)):
        civic.ring(b,0,0,0,.846,.056,"brass",segments=30)
        civic.ring(b,0,0,.002,.743,.041,"brass",segments=30)
    for i in range(12):
        a = tau*i/12
        with b.transform(loc=(.807*cos(a),.807*sin(a),z-.524)):
            b.cyl((0,0,-.034),(0,0,.097),.057,"brass",n=7,r2=.117)
            b.cyl((0,0,.084),(0,0,.437),.047,"tallow",n=8)
            b.ball((0,0,.52),(.031,.034,.091),"flame",n=6,rings=4)
            b.ball((0,0,-.129),(.049,.047,.112),"brass",n=6,rings=4)


def gallery_wing(lod):
    """The long garden rooms are reached directly through the rotunda."""
    b = Batch()
    width,depth = 31.6,41
    centre = width/2
    z,top = 12.958,23.884
    b.box((centre,0,DECK/2-.23),(width,depth,DECK+.46),"ashlar")
    b.box((centre,0,DECK-.084),(width,depth,.169),"sandstone",tint=.872)
    b.box((centre,0,z+.079),(width,depth,.165),"stone")
    b.box((centre,0,top-.071),(width,depth,.183),"stone")
    for i in range(2):
        with b.transform(loc=(centre,(-1 if not i else 1)*depth/2,0),rot=i*pi):
            step = width/7
            for j in range(7):
                with b.transform(loc=((j-3)*step,0,0)):
                    garden_light(b,step,DECK,z,lod)
            facade(b,width,[z,18.596,top],7,399+i,lod)
            for j in range(8):
                x = (j/7-.5)*(width-.834)
                with b.transform(loc=(x,0,0)):
                    arch.pilaster(b,.498,DECK,z,.286,"sandstone")
            b.box((0,-.167,z-.128),(width,.494,.341),"marble")
    with b.transform(loc=(width-.683,0,0),rot=-pi/2):
        civic.quad(b,-20.5,20.5,0,z,top,"ashlar")
        for j in range(-2,3):
            with b.transform(loc=(j*8.2,0,0)):
                if abs(j)<2:
                    arch.arched_door(b,8.2,DECK,z,2.242,"ashlar",
                                     "sandstone","lacquer",lod*2,263+j)
                    if lod:
                        with b.transform(loc=(0,-.324,8.677)):
                            crown(b,.824,False)
                        for k in (-1,1):
                            civic.lantern(b,k*2.924,-.07,DECK+2.671)
                else:
                    civic.quad(b,-4.1,4.1,0,DECK,z,"ashlar")
                    if lod:
                        with b.transform(loc=(0,0,3.531)):
                            arch.drape(b,3.281,7.592,j,"blue")
    with b.transform(rot=pi/2):
        for k in (-1,1):
            x = k*(5.337+depth/2)*.5
            b.box((x,0,(top+DECK)/2),(depth/2-5.337,.231,top-DECK),"ashlar")
        b.box((0,0,(z+top)/2),(10.674,.237,top-z),"ashlar")
    with b.transform(loc=(width,0,0),rot=pi/2):
        civic.quad(b,-depth/2,depth/2,0,18.041,top,"ashlar",1.049)
    if lod:
        for x,y in LAMP_POSITIONS:
            with b.transform(loc=(x,y,0)):
                gallery_lamp(b)
        for k in (-1,1):
            for j in range(7):
                x = (j+.5)*width/7
                b.box((x,k*3.789,DECK+.012),(4.447,1.106,.024),"granite",tint=.754)
                b.box((x,k*3.772,DECK+.027),(.713,.713,.011),"marble",rot=pi/4)
            with b.transform(loc=(10.267,k*10.762,DECK+.014),rot=k*.228):
                writing_desk(b,256+k)
        for j in range(6):
            x = (j+.5)*width/6
            b.box((x,0,z-.231),(.746,depth,.478),"sandstone",bevel=.041)
            for k in (-1,1):
                for y in (5.754,15.931):
                    with b.transform(loc=(x,k*y,DECK+.017)):
                        arch.order(b,z-DECK-.473,.471,"marble",False)
        for k in (-1,1):
            b.box((centre,k*5.754,z-.243),(width,1.036,.517),"marble")
            b.box((centre,k*5.754,DECK+.014),(width,.166,.029),"brass")
        for j in range(7):
            with b.transform(loc=((j+.5)*width/7,0,0)):
                for k in (-1,1):
                    b.box((0,k*10.781,DECK+.003),(.73,9.074,.008),"marble",tint=.773)
    with b.transform(loc=(centre,0,0)):
        arch.hipped_roof(b,[(width/2+.02,depth/2+.541,top+.171),
                           (width/2-5.184,depth/2-4.668,top+3.917),
                           (width/2-11.88,depth/2-11.364,top+6.076)],
                        "slate",BLUE,lod,670)
    return b


def mosaic(b):
    """Wedge-cut stone pavement and gilded brass inlays below the lantern."""
    rand = Random(4711)
    z = DECK+.021
    bands = [(.072,2.497,"marble"),(2.51,2.637,"brass"),(2.643,3.221,"granite"),
             (3.232,7.72,"marble"),(7.731,7.851,"gold"),(7.858,8.643,"granite"),
             (8.656,8.807,"brass"),(8.819,11.665,"marble"),(11.678,11.938,"stone"),
             (11.949,12.237,"granite"),(12.251,15.29,"marble"),(15.315,16.358,"stone")]
    def v(r,a,h=0):
        return r*cos(a),r*sin(a),z+h
    for r0,r1,mat in bands:
        for i in range(96):
            a,c = tau*i/96+.00026,tau*(i+1)/96-.00026
            b.face([v(r0,a),v(r1,a),v(r1,c),v(r0,c)],mat,tint=rand.uniform(.723,.921))
    for i in range(24):
        a = tau*i/24
        point = 7.547 if i%2==0 else 6.183
        for k in (-1,1):
            b.face([v(3.292,a+k*.127,.006),v(3.291,a,.006),
                    v(point,a,.006)][::k],"lacquer" if k==1 else "granite",tint=.842)
            b.beam(v(3.291,a+k*.127,.014),v(point,a,.014),.033,.019,"brass")
        b.face([v(8.936,a,.009),v(10.239,a-.091,.009),v(11.539,a,.009),
                v(10.239,a+.091,.009)],"stone",tint=.638)
    with b.transform(loc=(0,0,z+.013),rot=(pi/2,0,0)):
        for j in range(3):
            t = j*tau/3+pi/2
            civic.ring(b,.916*cos(t),0,.916*sin(t),1.029,.035,"brass",segments=45)


def chandelier(b):
    """Two coronas of wax lights, carried by chains from the drum piers."""
    upper = 17.971
    lower = 15.471
    for i in range(4):
        a = i*pi/2+pi/24
        points = [(r*sin(a),-r*cos(a),z) for r,z in
                  ((3.191,upper),(7.639,25.391),(12.266,33.44),(17.96,44.518))]
        b.rope(points,.052,"iron",n=6)
        b.rope([(1.719*sin(a),-1.719*cos(a),lower),points[0]],.038,"brass",n=6)
    for radius,height,count in ((3.173,upper,24),(1.717,lower,14)):
        for z,tube in ((height-.142,.064),(height+.129,.082)):
            with b.transform(loc=(0,0,z),rot=(pi/2,0,0)):
                civic.ring(b,0,0,0,radius,tube,"brass",segments=64)
        for i in range(count):
            a = i*tau/count
            with b.transform(loc=(radius*sin(a),-radius*cos(a),height),rot=a):
                b.box((0,0,0),(.103,.141,.298),"brass")
                b.rope([(0,0,0),(0,-.276,-.134),(0,-.457,-.041),(0,-.516,.163)],
                       .041,"brass",n=5)
                b.cyl((0,-.516,.143),(0,-.516,.257),.084,"gold",n=9,r2=.176)
                b.cyl((0,-.516,.226),(0,-.516,.604),.074,"tallow",n=9)
                b.ball((0,-.516,.681),(.041,.042,.118),"flame",n=6,rings=4)
                b.ball((0,0,-.241),(.073,.074,.143),"gold",n=7,rings=5)
                b.cyl((0,0,-.583),(0,0,-.339),.011,"clear",n=7,r2=.089)
                b.cyl((0,0,-.339),(0,0,-.217),.089,"clear",n=7,r2=.037)
            festoon = []
            for j in range(13):
                u = j/12
                angle = (i+u)*tau/count
                festoon.append((radius*sin(angle),-radius*cos(angle),
                                height-.144-.269*sin(pi*u)))
            b.rope(festoon,.019,"brass",n=4)
    for j in range(6):
        t = tau*j/6
        b.rope([(1.699*cos(t),1.699*sin(t),lower),(.833*cos(t),.833*sin(t),lower-.461),
                (0,0,lower-.636)],.054,"brass",n=6)
    civic.lathe(b,[(lower-1.49,.021),(lower-1.225,.181),(lower-1.194,.138),
                   (lower-.927,.347),(lower-.684,.457),(lower-.58,.342),
                   (lower-.519,.473),(lower-.301,.026)],"brass",n=16)


def nave(lod):
    b = Batch()
    n = 12
    width = 2*LOWER_RADIUS*sin(pi/n)
    if lod:
        mosaic(b)
        chandelier(b)
    for j in range(n):
        a = tau*j/n
        front = j==0
        through = j%3==0
        with b.transform(loc=(LOWER_WALL*sin(a),-LOWER_WALL*cos(a),0),rot=a+pi):
            if through:
                r,spring = PORTAL_RADIUS,PORTAL_SPRING
                if j in (3,9):
                    depth = HALL_WIDTH/2-LOWER_WALL
                else:
                    depth = (21 if front else 20)-LOWER_WALL-1.337
            else:
                r,spring,depth = 2.671,8.547,1.287
            civic.reveal(b,width,DECK,HALL_LINTEL,DECK,r,spring,r,"ashlar",depth,n=12)
            if not through:
                civic.quad(b,-r,r,depth,DECK,spring+r,"lime",CHALK)
                if lod:
                    with b.transform(loc=(0,depth-.137,DECK+1.316)):
                        arch.drape(b,3.053,6.977,j,"blue" if j%2 else "red")
                    for k in (-1,1):
                        civic.lantern(b,k*2.157,depth-.17,DECK+3.617)
                    b.box((0,.596,DECK+.211),(3.727,1.054,.398),"timber",bevel=.039)
                    b.box((0,.596,DECK+.469),(3.811,1.13,.147),"leather",bevel=.058)
                    if j in WRITING_BAYS:
                        with b.transform(loc=(0,-2.336,DECK+.018)):
                            writing_desk(b,j+453)
            if lod:
                civic.stone_ring(b,r-.043,spring,r,.294,-.151,.368,
                                 "marble",n=12,seed=333+j)
                civic.moulding(b,r+.339,spring,r+.342,-.242,.074,"gold",n=13)
                with b.transform(loc=(-width/2,-.407,DECK+.01)):
                    arch.order(b,HALL_LINTEL-DECK-.571,.567,"marble",True)
                if through:
                    for y in (depth*.333,depth*.747):
                        civic.moulding(b,r-.043,spring,r-.043,y,.107,"sandstone",n=12)
                        for k in (-1,1):
                            b.box((k*(r-.028),y,(DECK+spring)/2),(.173,.298,spring-DECK),
                                  "sandstone",tint=1.032)
            z0,z1 = HALL_LINTEL,HALL_TOP+.167
            r = 2.917
            spring = 21.648
            civic.reveal(b,width,z0,z1,z0+.291,r,spring,r,"plaster",depth=1.391,n=9)
            civic.quad(b,-r,r,1.391,z0,spring+r,"stone",.418)
            if lod:
                arch.fanlight(b,2.104,spring,1.266,frame="brass")
                for i in (-1,0,1):
                    with b.transform(loc=(i*1.507,1.327,0)):
                        lit = (i==0 and j in (1,5,8,11)) or (i==1 and j==2)
                        civic.quad(b,-.563,.563,0,z0+.671,spring,
                                   "glow" if lit else "glass",.487)
                        for p in range(1,7):
                            h = z0+.671+(spring-z0-.671)*p/7
                            b.box((0,-.031,h),(1.129,.086,.062),"lacquer")
                        b.box((0,-.034,(z0+.671+spring)/2),(.053,.078,spring-z0-.671),"lacquer")
                        for k in (-1,1):
                            b.box((k*.597,-.067,(z0+.671+spring)/2),
                                  (.134,.163,spring-z0-.539),"wood",tint=.623)
                        b.box((0,-.073,z0+2.128),(1.184,.141,.166),"wood",tint=.729)
                civic.moulding(b,r+.021,spring,r+.021,-.133,.191,"marble",n=10)
                civic.moulding(b,r+.227,spring,r+.227,-.151,.069,"brass",n=10)
                with b.transform(loc=(-width/2,-.209,z0+.424)):
                    arch.order(b,z1-z0-.96,.43,"sandstone",False)
                b.box((0,-.069,z0+1.637),(6.235,.261,.169),"marble",bevel=.037)
                for i in range(-11,12):
                    b.cyl((i*.261,-.061,z0+.229),(i*.261,-.061,z0+1.594),.043,"brass",n=6)
            b.box((0,-.211,z0-.131),(width+.169,.69,.521),"sandstone",tint=1.039)
            b.box((0,-.183,z1-.131),(width+.166,.66,.483),"marble")
            b.box((0,-.246,z1-.417),(width+.142,.592,.139),"brass")
    civic.lathe(b,[(HALL_TOP-.216,LOWER_WALL-.171),(HALL_TOP+.331,LOWER_WALL-.343),
                   (HALL_TOP+.724,LOWER_WALL),(DRUM_BASE-.836,17.318),
                   (DRUM_BASE-.442,17.801),(DRUM_BASE+.306,17.833)],
                "marble",n=48,tint=.769)
    return b


def round_band(b,z,r,lod,grand=False):
    """Projecting concentric cornices leave the central nave clear."""
    depth = 1.214 if grand else .697
    bottom = z-.519
    outside = r+depth
    profile = [(bottom,r-.383),(z-.447,r+.239),(z-.271,outside-.167),
               (z-.066,outside-.121),(z+.021,outside),(z+.165,outside),
               (z+.313,r+.476),(z+.417,r+.449),(z+.447,r-1.228),
               (z+.214,r-1.491),(z-.176,r-1.471),(bottom,r-1.036),(bottom,r-.383)]
    n = DRUM_FACES*(3 if lod else 1)
    civic.lathe(b,profile,"sandstone",n=n,tint=1.064)
    civic.lathe(b,[(z-.257,outside-.163),(z-.194,outside+.042),
                   (z+.067,outside+.058),(z+.089,outside)],"gold",n=n)
    if lod:
        civic.lathe(b,[(z-.167,r-1.454),(z-.103,r-1.519),
                       (z+.047,r-1.529),(z+.074,r-1.461)],"brass",n=n)
        for i in range(72):
            a = tau*i/72
            x = (outside-.284)*sin(a)
            y = -(outside-.284)*cos(a)
            b.box((x,y,z-.488),(.334,.443,.441),"sandstone",rot=a,tint=1.016)


def drum(lod):
    b = Batch()
    n = DRUM_FACES
    r = DRUM_RADIUS
    width = 2*r*sin(pi/n)
    mid = 43.697
    levels = [DRUM_BASE,mid,DRUM_TOP]
    civic.lathe(b,[(HALL_TOP-.129,r+.169),(DRUM_BASE-1.471,r+.169),
                   (DRUM_BASE-1.398,r+.482),(DRUM_BASE-.892,r+.497),
                   (DRUM_BASE-.614,r+.297),(DRUM_BASE+.231,r+.297)],
                "ashlar",n=n,tint=.969)
    for z in levels:
        round_band(b,z,r,lod,z!=mid)
    for j in range(n):
        a = tau*j/n
        d = r*cos(pi/n)
        with b.transform(loc=(d*sin(a),-d*cos(a),0),rot=a):
            for i,(z,h) in enumerate(zip(levels,levels[1:])):
                radius = 1.497 if not i else 1.323
                sill = z+(1.184 if not i else 1.536)
                spring = h-radius-(1.789 if not i else 2.142)
                civic.reveal(b,width,z,h,sill,radius,spring,radius,"rose",
                             .898,TERRACOTTA,n=10 if lod else 5,inside=True)
                if not lod:
                    civic.quad(b,-radius,radius,.323,sill,spring,"glass",.763)
                    b.face([(x,.323,t) for x,t in reversed(civic.arch(radius,spring,radius,5))],
                           "glass",tint=.763)
                    b.box((-width/2,-.253,(z+h)/2),(.561,.718,h-z),"sandstone",tint=1.076)
                    continue
                civic.moulding(b,radius+.123,spring,radius+.123,-.072,.138,"marble",n=10)
                civic.moulding(b,radius+.071,spring,radius+.071,.918,.111,"marble",n=10)
                b.box((0,-.126,spring+radius+.214),(.408,.308,.504),
                      "sandstone",bevel=.028,tint=1.082)
                b.box((0,-.191,sill-.113),(radius*2+.561,.591,.284),"marble",bevel=.026)
                for k in (-1,1):
                    b.box((k*(radius+.101),-.076,(sill+spring)/2),(.231,.331,spring-sill),
                          "sandstone",tint=1.094)
                    b.box((k*(radius+.071),.867,(sill+spring)/2),(.174,.233,spring-sill),
                          "marble",tint=.886)
                with b.transform(loc=(-width/2,-.301,z+.44)):
                    arch.order(b,h-z-.991,.409 if not i else .371,
                               "marble",ornate=not i and j%4==0)
                with b.transform(loc=(width/2,1.11,0),rot=pi):
                    arch.pilaster(b,.608,z+.328,h-.42,.216,"sandstone")
                # Lower tier is an open belvedere with brass balusters.
                # Upper tier takes lights and atmospheric reflections.
                if not i:
                    b.box((0,.023,sill+.908),(radius*2,.167,.109),"brass")
                    b.box((0,.024,sill+.138),(radius*2,.148,.094),"stone")
                    for q in range(-6,7):
                        b.cyl((q*.223,.046,sill+.144),(q*.223,.046,sill+.927),
                              .028,"brass",n=6)
                    continue
                b.box((0,.328,(sill+spring)/2),(radius*2,.016,spring-sill),"clear")
                for k in (-1,0,1):
                    b.box((radius*.506*k,.286,(sill+spring)/2),
                          (.054,.107,spring-sill),"lacquer")
                for p in range(8):
                    b.box((0,.282,sill+(spring-sill)*p/7),(2*radius,.099,.066),"lacquer")
                for p in range(1,6):
                    t = p*pi/6
                    b.beam((0,.291,spring),(radius*cos(t),.291,spring+radius*sin(t)),
                           .052,.057,"brass")
                civic.ring(b,0,-.077,h-1.169,.396,.117,"brass",segments=14)
                b.cyl((0,.027,h-1.169),(0,-.115,h-1.169),.291,"lacquer",n=14)
    return b


def royal_dome(lod):
    b = Batch()
    base = DRUM_TOP+.298
    r = DRUM_RADIUS+.472
    rise = 18.914
    ribs = 24
    divisions = 4 if lod else 2
    rows = 24 if lod else 11
    n = divisions*ribs
    for inside in range(2 if lod else 1):
        radius = r-1.849*inside
        height = rise-1.119*inside
        profile = [(radius*cos(i*1.442/rows),base+height*sin(i*1.442/rows))
                   for i in range(rows+1)]
        for j in range(n):
            a,t = tau*j/n,tau*(j+1)/n
            v = 0
            for i,((r0,z0),(r1,z1)) in enumerate(zip(profile,profile[1:])):
                end = v+hypot(r1-r0,z1-z0)
                u0,u1 = r0*sin(pi/n),r1*sin(pi/n)
                vertices = [(r0*sin(a),-r0*cos(a),z0),(r0*sin(t),-r0*cos(t),z0),
                            (r1*sin(t),-r1*cos(t),z1),(r1*sin(a),-r1*cos(a),z1)]
                if inside:
                    b.face(vertices[::-1],"plaster",tint=.891 if i%4==0 else .823)
                else:
                    b.face(vertices,"slate",tint=BLUE,uv=[(-u0,v),(u0,v),(u1,end),(-u1,end)])
                v = end
            if j%divisions==0:
                points = [(q*sin(a),-q*cos(a),z) for q,z in profile]
                if inside:
                    b.rope(points,.146,"brass",n=7,tint=.89)
                else:
                    b.rope(points,.161,"gold",n=8 if lod else 5,tint=.866)
            if not inside and lod and j%divisions==divisions//2:
                b.rope([(q*sin(a),-q*cos(a),z) for q,z in profile],.059,"copper",n=5,tint=.679)
        if inside:
            for i in range(4,rows+1,4):
                q,z = profile[i]
                with b.transform(loc=(0,0,z),rot=(pi/2,0,0)):
                    civic.ring(b,0,0,0,q,.114,"sandstone",segments=n)
            for j in range(24):
                a = j*tau/24+pi/24
                q,z = profile[10]
                with b.transform(loc=(q*sin(a),-q*cos(a),z),rot=a):
                    with b.transform(rot=(-.597,0,0)):
                        civic.ring(b,0,.213,0,.747,.084,"brass",segments=16)
                        for i in range(8):
                            u = tau*i/8
                            b.ball((.41*cos(u),.217,.41*sin(u)),(.319,.107,.109),
                                   "gold",rot=(0,-u,0),n=7,rings=4,tint=.681)
    top = base+rise*sin(1.442)
    civic.lathe(b,[(top-1.184,2.19),(top-.661,2.453),(top,2.453),
                   (top+.295,2.279)],"brass",n=36)
    b.cyl((0,0,top-.894),(0,0,top-.836),2.372,"glow",n=36,tint=.478)
    with b.transform(loc=(0,0,top)):
        arch.cupola(b,2.519,lod,BLUE)
    return b


def tower(lod):
    """One tiered, stone belfry. Three copies frame the central dome."""
    b = Batch()
    rand = Random(6691)
    stages = [(11.72,.284,16.251),(11.72,16.251,29.774),(10.136,29.774,44.033),
              (8.987,44.033,57.864),(8.177,57.864,68.491)]
    civic.foundation(b,-6.124,6.124,-6.124,6.124,.298)
    for j,(w,z,h) in enumerate(stages):
        a = w/2
        b.box((0,0,z+.137),(w+.507,w+.507,.391),"sandstone",tint=1.046)
        b.box((0,0,h-.614),(w+.649,w+.649,.476),"sandstone")
        b.box((0,0,h-.306),(w+1.074,w+1.074,.164),"brass",tint=.912)
        b.box((0,0,h-.124),(w+1.282,w+1.282,.217),"marble")
        for i in range(4):
            with b.transform(loc=(a*sin(i*pi/2),-a*cos(i*pi/2),0),rot=i*pi/2):
                if j==4:
                    civic.reveal(b,w,z,h,z+.343,2.347,h-3.831,2.347,
                                 "plaster",.787,CHALK,n=9 if lod else 4,inside=True)
                    civic.moulding(b,2.494,h-3.831,2.494,-.124,.174,
                                   "sandstone",n=11 if lod else 4)
                    if lod:
                        b.box((0,.063,z+1.614),(5.027,.158,.161),"brass")
                        for p in range(-8,9):
                            b.cyl((p*.268,.064,z+.263),(p*.268,.064,z+1.581),
                                  .037,"iron",n=6)
                elif not j and not i:
                    arch.arched_door(b,w,z,7.416,2.021,"ashlar","sandstone",
                                     "lacquer",2*lod,779)
                    civic.plinth_steps(b,4.629,z,.946,3)
                    arch.window(b,w,7.416,h,1.294,8.363,13.053,
                                "round" if lod else "flat",lod,"rose",TERRACOTTA,
                                "sandstone","lacquer",rand)
                else:
                    sill = z+2.671
                    r = w*.15
                    arch.window(b,w,z,h,r,sill,h-r-2.436,"round" if lod else "flat",
                                lod,"plaster" if j>=2 else "ashlar",CHALK,
                                "sandstone","lacquer",rand)
                    if lod:
                        b.box((0,-.212,sill-.377),(2*r+.989,.591,.26),"marble",bevel=.037)
                        b.box((0,-.176,sill-.636),(2*r+.771,.436,.267),"brass")
                        for k in (-1,1):
                            b.box((k*(r+.557),-.087,(z+h)/2),(.347,.187,h-z-2.451),
                                  "rose",tint=TERRACOTTA)
                        if j in (2,3):
                            civic.ring(b,0,-.139,h-1.536,.393,.077,"brass",segments=14)
                for k in (-1,1):
                    x = k*(a-.614)
                    with b.transform(loc=(x,0,0)):
                        if lod:
                            arch.pilaster(b,.924,z+.342,h-.784,.372,"marble",j>=3)
                            b.box((0,-.394,(z+h)/2),(.126,.083,h-z-2.219),"brass",tint=.912)
                        else:
                            b.box((0,-.164,(z+h)/2),(.84,.373,h-z),"sandstone")
                if lod:
                    for k in (-1,1):
                        x = k*(a-1.39)
                        b.box((x,-.091,(z+h)/2),(.528,.218,h-z-1.129),"rose",tint=TERRACOTTA)
                        b.box((x,-.193,h-1.172),(.632,.221,.243),"gold",tint=.817)
                    if j in (2,4):
                        with b.transform(loc=(-a+.266,-.018,0)):
                            finial(b,h,.981,1)
    z = stages[-1][2]
    if lod:
        b.box((0,0,z-1.516),(6.733,.41,.728),"timber",bevel=.031)
        civic.bell(b,z-5.356,2.617)
        for k in (-1,1):
            x = k*3.054
            b.box((x,0,z-5.864),(.396,.464,9.31),"timber",bevel=.028)
            b.beam((x,0,z-3.139),(k*1.871,0,z-1.49),.216,.29,"timber")
            b.box((x,0,z-9.878),(.731,.804,.997),"sandstone",bevel=.046)
            for q in (-1,1):
                b.beam((x,0,z-7.138),(x,q*1.916,z-10.286),.197,.216,"timber")
                b.box((x,q*1.916,z-10.263),(.437,.469,.347),"iron")
            for h in (z-2.041,z-7.277,z-9.21):
                b.box((x,0,h),(.452,.541,.179),"iron")
    b.box((0,0,z+.217),(9.571,9.571,.443),"ashlar")
    b.box((0,0,z+.471),(9.856,9.856,.159),"gold")
    civic.spire(b,[(z+.542,7.194),(z+1.217,5.711),(z+3.367,4.976),
                   (z+7.407,3.761),(z+17.612,.855),(z+21.418,.179)],
                "slate",n=4,phase=pi/4,ribs="brass",tint=BLUE)
    for h,r in ((z+3.367,5.067),(z+7.407,3.867),(z+17.612,.992)):
        b.box((0,0,h),(sqrt(2)*r,sqrt(2)*r,.161),"gold",tint=.782)
    b.cyl((0,0,z+21.214),(0,0,z+22.853),.159,"gold",n=8,r2=.024)
    b.ball((0,0,z+21.281),.458,"gold",n=12,rings=6)
    return b


def build(lod=1):
    objects = []
    def add(data,label,loc,rot=0,scale=1):
        objects.append(instance(data,"Mitras • "+label,COLLECTION,loc=loc,rot=rot,scale=scale))

    gate = mesh(gatehouse(lod),"Royal gatehouse",lod)
    pavilion = mesh(range_block(22,GATE_DEPTH,5,lod,376,"balcony",True),
                     "Guard pavilion",lod)
    corner = mesh(range_block(22,GATE_DEPTH,5,lod,71,"entrance",True),
                  "Chancery pavilion",lod)
    front_link = mesh(range_block(35.4,17.141,9,lod,761,"entrance"),
                      "Ministers' range",lod)
    outside_link = mesh(range_block(27,17.141,7,lod,163,"wall"),
                        "Garden range",lod)
    for j,(y,label) in enumerate(((FRONT,"South"),(REAR,"North"))):
        direction = 1 if not j else -1
        add(gate,label+" • Carriage arch",(0,y,0),j*pi)
        for k in (-1,1):
            end = label+("west" if k<0 else "east")
            add(pavilion,end+" • Guard",(k*65,y,0),j*pi)
            add(corner,end+" • Chancery",(k*114,y,0),j*pi)
            add(front_link,end+" • Ministers",(k*36.3,y+direction*3.904,0),j*pi)
            add(outside_link,end+" • Garden",(k*89.5,y+direction*3.904,0),j*pi)
    court = mesh(range_block(48,22,11,lod,664,"gallery"),"Court loggia",lod)
    link = mesh(range_block(41,22,9,lod,122,"balcony",side_walls=True),
                "Tribunal wing",lod)
    north = mesh(range_block(37,22,9,lod,601,"gallery"),"Bell court",lod)
    room = mesh(gallery_wing(lod),"Gallery facing the garden",lod)
    spire = mesh(tower(lod),"Royal belfry",lod)
    for k in (-1,1):
        side = "East" if k>0 else "West"
        add(court,side+" • Court loggia",(k*54,48,0),-k*pi/2)
        add(link,side+" • Tribunal",(k*76,92.5,0),k*pi/2)
        add(north,side+" • Bell court",(k*54,131.5,0),-k*pi/2)
        add(room,side+" • Long gallery",(k*22.4,92.5,0),pi if k<0 else 0)
        add(spire,side+" • Bell tower",(k*37.233,119.28,0),k*pi/2)
    add(spire,"North • High tower",(0,134.381,0),pi,1.064)
    add(mesh(hall_base(lod),"Hall • Royal portico",lod),"Hall • Royal portico",(0,0,0))
    if lod:
        add(mesh(nave(lod),"Hall • Nave and floor",lod),"Hall • Nave and floor",DRUM_CENTER)
    add(mesh(drum(lod),"Hall • Double drum",lod),"Hall • Double drum",DRUM_CENTER)
    add(mesh(royal_dome(lod),"Hall • Dome and lantern",lod),"Hall • Dome and lantern",DRUM_CENTER)
    return objects


def lights():
    """Local, metre-scale illumination for the full-size court only."""
    from photography import point_light
    objects = []
    def add(label,power,p,radius,colour=(1,.516,.197)):
        objects.append(point_light("Mitras • "+label,power,colour,p,radius))
    for k in (-1,1):
        for x,y in LAMP_POSITIONS:
            point = (k*(22.4+x),92.5+k*y,LAMP_HEIGHT)
            add("Gallery corona",243 if not y else 173,point,.793,(1,.585,.289))
        for y in (-10.762,10.762):
            side = 1 if y>0 else -1
            x = 10.267-.956*cos(.228)+.193*sin(side*.228)
            v = y-.956*sin(side*.228)-.193*cos(.228)
            add("Garden register",8.71,(k*(22.4+x),92.5+k*v,DECK+1.513),.121)
    for z,power,radius in ((18.642,394,2.846),(16.149,241,1.683)):
        add("Nave • Chandelier",power,(0,93,z),radius)
    for j in WRITING_BAYS:
        a = j*tau/12
        r = LOWER_WALL-2.336-.193
        x,y = r*sin(a)+.956*cos(a),93-r*cos(a)+.956*sin(a)
        add("Nave • Register",13.866,(x,y,DECK+1.517),.109)
    return objects
