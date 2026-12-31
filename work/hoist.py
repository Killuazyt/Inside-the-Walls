"""Counterweighted cargo lift in the main light well, Mitras.

Local x runs out towards the loading road. The narrow top gangway meets
sectors 13 and 14 of the stone rim and leaves the southern stairhead clear.
"""
from math import pi, tau, cos, sin, atan2, hypot, isfinite
from random import Random

from kit import Batch, instance
from low_plan import MAIN, FLOOR
from mineshaft import BASE, TREADS, FLIGHTS, station, LIGHT
from photography import point_light
from inner_life import InnerWorkshop, _link_line
import civic, canal, walls


FRAME = '11  |  Winding tower  ·  货梯井架'
HOUSE = '11  |  Haulage  ·  卷扬机房'
CAR = '11  |  Cage  ·  吊笼与配重'
DOCK = '11  |  Receiving  ·  卸货台'
ANGLE = -pi/16
BACK, FRONT = 5.251, 7.814
SIDE = 1.394
CENTRE = 6.677
GUIDE = 1.158
LIFT = FLOOR + 8.547
BOTTOM = FLOOR + .277
TOP = BASE + .067
HEAD = 5.637
DRUM = 15.036
WEIGHT = 5.459
RADIUS = (CENTRE-WEIGHT)/2
ARBOR = 3.558
WIRE_STEP = .046
LANDING = CENTRE + 1.105
HALF_WIDTH = 1.092
BRIDGE_END = 13.612
RAMP_KNEE, RAMP_END = 9.538, 12.803
WEIGHT_TOP = HEAD-.822-(LIFT-BOTTOM)
PITCH = (BASE-FLOOR)/12
WIRE = .021
LEAD = .369
COIL_RADIUS = hypot(RADIUS,WIRE_STEP/tau)
TANGENT = pi/2+atan2(ARBOR-HEAD,DRUM-(CENTRE+RADIUS))
FIRST_TURN = 3+(LIFT-BOTTOM)/(tau*COIL_RADIUS)
TAIL = LEAD-WIRE_STEP*FIRST_TURN
PINION_LEAD = .035
LOADED = 'Lift  •  Loaded cage and four-leg bridle'
ROPE_SHADE = (.483,.449,.406)


def world(x,y,z):
    return (MAIN[0]+x*cos(ANGLE)-y*sin(ANGLE),
            MAIN[1]+x*sin(ANGLE)+y*cos(ANGLE),z)


def put(mesh,label,group,x=0,y=0,z=0,a=0):
    if isinstance(mesh,Batch):
        mesh = mesh.data(label)
    return instance(mesh,label,group,world(x,y,z),ANGLE+a)


def gas(label,here,power):
    return point_light(label,power,(1,.436,.168),world(*here),.162,LIGHT)


def follow(car,ob,factor,rotation=False):
    """Measure displacement from the initial load, along the vertical guides."""
    lock=ob.constraints.new('TRANSFORM')
    lock.target=car
    lock.map_from='LOCATION'
    lock.from_min_z=LIFT
    lock.from_max_z=LIFT+1.
    lock.use_motion_extrapolate=True
    if rotation:
        # Compose the rotation about the local axle after the tower azimuth.
        lock.name='Pitch radius and tooth ratio'
        lock.map_to='ROTATION'
        lock.map_to_y_from='Z'
        lock.mix_mode_rot='AFTER'
        lock.to_max_y_rot=factor
    else:
        lock.name='One to one return'
        lock.map_to='LOCATION'
        lock.mix_mode='ADD'
        lock.to_max_z=factor
    ob.lock_location=ob.lock_rotation=ob.lock_scale=(True,True,True)
    return ob


def rotor(b,label,group,x,z,car,factor):
    """Give the assembled shaft, wheels and fastenings a common local axle."""
    from mathutils import Vector
    b.verts=[Vector((u-x,v,h-z)) for u,v,h in b.verts]
    ob=put(b,label,group,x,0,z)
    return follow(car,ob,factor,True)


def frame_section():
    """Six metres of riveted frame with two cage guides and a ladder inside."""
    b = Batch()
    h = PITCH
    iron = walls.browned_steel()
    for side in (-1,1):
        y = side*SIDE
        for x in (BACK,FRONT):
            b.box((x,y,h/2),(.071,.163,h),'iron')
            for u in (-1,1):
                b.box((x+u*.088,y,h/2),(.039,.201,h),iron)
            for z in (.189,h*.5):
                b.box((x,y,z),(.267,.231,.358),'iron',bevel=.012)
                for t in (-1,1):
                    b.cyl((x,y,z+.091*t),(x,y+side*.152,z+.091*t),.037,'steel',7,tint=.429)
            b.box((x,y,.019),(.292,.279,.071),'rust',bevel=.007)
        for z in (.18,h*.5):
            b.box(((BACK+FRONT)*.5,y,z),(FRONT-BACK,.121,.172),'iron')
            b.box(((BACK+FRONT)*.5,y,z+.082),(FRONT-BACK,.184,.033),iron)
            if side>0:
                b.box((BACK,0,z),(.132,SIDE*2,.147),'iron')
            b.box((CENTRE,side*1.345,z),(.243,.242,.308),'iron',bevel=.016)
            b.cyl((CENTRE,y,z),(CENTRE,side*1.519,z),.051,'steel',7,tint=.617)
            for x,sign in ((BACK,1),(FRONT,-1)):
                with b.transform((x,y+side*.087,z),scale=(sign,side,1)):
                    walls.prism(b,[(-.039,-.184),(.196,-.184),(.478,.102),
                                   (.172,.386),(-.039,.386)],-.017,.026,'rust',.695)
                    for dx,dz in ((.084,.226),(.281,.073),(.149,-.046)):
                        b.cyl((dx,.016,dz),(dx,.047,dz),.026,iron,n=7)
        b.beam((BACK,y,.174),(FRONT,y,h*.5),.093,.087,iron)
        b.beam((FRONT,y,h*.5),(BACK,y,h+.17),.093,.087,'iron')
        # Only the narrow polished shoes touch the slide faces.
        b.box((CENTRE,side*1.226,h*.5),(.144,.063,h),'iron')
        b.box((CENTRE,side*GUIDE,h*.5),(.059,.087,h),'steel',tint=.597)
        b.box((WEIGHT,side*.819,h*.5),(.101,.085,h),iron)
        for z in (.219,h*.5):
            b.box(((BACK+WEIGHT)*.5,side*.826,z),(.293,.085,.131),'iron')
        # The ladder is outboard on the north truss, clear of both guides.
        b.box((BACK+.504+side*.304,1.724,h*.5),(.051,.061,h),'iron')
    for i in range(19):
        z = (i+.5)*h/19
        b.cyl((BACK+.18,1.742,z),(BACK+.828,1.742,z),.024,'steel',n=7,tint=.399)
        if i%6==1:
            for dx in (.20,.808):
                b.beam((BACK+dx,1.724,z),(BACK,SIDE,z),.044,.046,'iron')
    for a,d in ((0,1),(1,-1)):
        b.beam((BACK,-SIDE*d,.178+h*.5*a),(BACK,SIDE*d,.178+h*.5*(a+1)),
               .084,.092,'rust',tint=.715)
    b.cyl((FRONT,1.598,0),(FRONT,1.598,h),.036,'copper',n=9,tint=.681)
    b.cyl((FRONT,1.598,.433),(FRONT,1.598,.578),.053,'brass',n=9)
    b.box((FRONT,1.537,.511),(.113,.237,.081),'iron')
    return b.data('Guide frame  •  Riveted bay')


def bracing():
    section = frame_section()
    for i in range(12):
        ob = put(section,'Guide frame  •  Lattice',FRAME,z=FLOOR+i*PITCH)
        gain = .891+.132*cos(i*3.493)
        ob.color = (gain,.964*gain,.919*gain,1.)
    b = Batch()
    for side in (-1,1):
        for x in (BACK,FRONT):
            y = side*SIDE
            b.box((x,y,FLOOR+.154),(.419,.467,.487),'granite',bevel=.032)
            b.box((x,y,FLOOR+.394),(.397,.436,.117),'iron',bevel=.016)
            for i in (-1,1):
                for j in (-1,1):
                    u,v = x+i*.158,y+j*.165
                    b.cyl((u,v,FLOOR+.43),(u,v,FLOOR+.51),.032,'steel',6,tint=.597)
        # Tie each level into a cross bearer under the spiral tread. The
        # angle changes with the flange, so locate the nearest actual riser.
        y = side*SIDE
        theta = ANGLE+atan2(y,8.548)
        steps = (TREADS+1)*FLIGHTS
        for turn in range(3):
            heading = theta+turn*tau
            idx = max(i for i in range(steps) if station(i)[0]<=heading)
            a,z0=station(idx)
            a1,z1=station(idx+1)
            z = z0+(z1-z0)*(heading-a)/(a1-a)-.762
            b.box((8.963,y,z),(2.244,.221,.244),'iron',bevel=.012)
            b.box((8.567,y,z+.113),(.422,.273,.141),'rust',bevel=.017)
            b.beam((FRONT,y,z-1.286),(9.493,y,z),.128,.125,'iron',bevel=.012)
            b.box((FRONT,y,z),(.277,.262,.434),'iron',bevel=.011)
            for x in (FRONT,8.487,8.631,9.439):
                b.cyl((x,y,z),(x,y+side*.173,z),.043,'steel',7,tint=.592)
    # Three short levels of independent maintenance lamps.
    for k in range(3):
        z = FLOOR+15.53+24*k
        x = FRONT-.102
        b.box((x,-1.566,z),(.263,.445,.134),'iron',bevel=.011)
        canal.lantern(b,x,-1.709,z+.061,.81)
        gas('Inspection  •  Lantern',(x,-1.732,z+.449),27)
    put(b,'Guide frame  •  Pier anchors and lamps',FRAME)


def cage():
    """The loaded lift, the four bridle chains and a three-rope equalizer."""
    w = InnerWorkshop(472)
    b = w.b
    iron = walls.browned_steel()
    for j in range(13):
        b.box((0,(j-6)*.151,-.032),(2.05,.146,.064),'oak',bevel=.005,tint=w.r.uniform(.46,.751))
    for s in (-1,1):
        b.box((s*.956,0,-.093),(.164,2.013,.168),'iron',bevel=.012)
        b.box((0,s*.928,-.094),(2.113,.184,.206),'iron',bevel=.014)
        for x in (-.944,.941):
            y = .941*s
            b.box((x,y,1.183),(.125,.123,2.523),iron,bevel=.01)
            for z in (.19,1.849,2.327):
                b.box((x,y,z),(.163,.158,.156),'rust',bevel=.007,tint=.674)
                b.cyl((x,y,z),(x+.105*(1 if x>0 else -1),y,z),.031,'steel',7,tint=.438)
        for j in range(5):
            z = .127+j*.169
            b.box((0,s*.949,z),(1.836,.056,.159),'shutter',bevel=.007,tint=w.r.uniform(.521,.871))
        for z in (.887,2.164,2.349):
            b.box((0,.942*s,z),(1.925,.093,.105),'timber' if z<1 else 'iron',bevel=.008)
        for j in range(-6,7):
            b.cyl((j*.136,s*.943,.907),(j*.136,s*.943,2.161),.014,'iron',n=6)
        b.beam((-.918,s*.972,.041),(.91,s*.972,2.296),.056,.044,'iron',bevel=.006)
        b.box((0,s*.992,1.103),(.161,.094,2.387),iron,bevel=.007)
        for z in (.136,2.122):
            b.box((0,s*1.062,z),(.262,.101,.236),'iron',bevel=.009)
            for i in (-1,1):
                b.box((.079*i,s*1.144,z),(.071,.082,.208),'brass',bevel=.007,tint=.617)
                b.cyl((.079*i,s*.998,z),(.079*i,s*1.123,z),.026,'steel',7)
        b.box((s*.928,0,2.357),(.153,2.01,.134),'iron',bevel=.008)
        for j in range(5):
            b.box((s*.956,0,.117+j*.157),(.051,1.793,.149),'wood',
                  bevel=.004,tint=w.r.uniform(.517,.842))
        b.box((s*.954,0,.862),(.117,1.888,.087),'timber',bevel=.008)
        for y in (-.644,.644):
            b.box((s*.992,y,.448),(.051,.077,.872),'iron',bevel=.006)
            for z in (.071,.817):
                b.cyl((.998*s,y,z),(1.036*s,y,z),.028,'steel',6,tint=.643)
        if s<0:
            for i in range(-7,8):
                b.cyl((-.947,i*.117,.856),(-.947,i*.117,2.333),.014,'iron',n=6)
        else:
            _link_line(b,(.945,-.917,1.564),(.945,.917,1.564),.289,.0094)
            b.box((1.016,.033,.564),(.026,.447,.188),'brass',bevel=.009,tint=.628)
            for k in range(4):
                b.box((1.036,.137-k*.072,.566),(.016,.026,.119),'char',rot=(.156,0,0))
    for j in range(-5,6):
        b.box((j*.178,0,2.408),(.172,1.914,.042),'wood',bevel=.004,tint=.653)
    for s in (-1,1):
        b.box((0,s*.787,2.484),(2.019,.135,.114),'iron',bevel=.008)
        for x in (-.813,.813):
            b.cyl((x,.787*s,2.485),(x,.787*s,2.617),.049,iron,n=8)
            civic.ring(b,x,s*.787,2.629,.071,.018,'steel',14,5,.445)
            _link_line(b,(x,s*.787,2.659),(x*.127,s*.374,3.688),.012,.014)
        b.cyl((0,s*.369,3.736),(0,s*.369,4.117),.043,'steel',10,r2=.064)
        b.cyl((0,s*.366,3.841),(0,s*.366,3.952),.086,'brass',10)
    b.box((-.081,0,3.737),(.451,1.008,.146),iron,bevel=.028)
    b.cyl((0,0,3.731),(0,0,3.971),.066,'rust',n=10)
    b.cyl((0,0,3.916),(0,0,4.067),.049,'steel',n=10,r2=.033)
    for y in (-.374,0,.374):
        b.cyl((-.321,y,3.731),(.181,y,3.731),.048,'steel',8,tint=.47)
    # Bottom hinge pins on the tip-down tailboard and hand-released hooks.
    for side in (-1,1):
        y=.643*side
        b.cyl((1.013,y-.179,.041),(1.013,y+.179,.041),.028,'steel',10,tint=.53)
        for dy in (-.104,.104):
            b.cyl((1.013,y+dy-.049,.041),(1.013,y+dy+.049,.041),.041,'iron',10)
        b.box((1.014,.902*side,.863),(.042,.211,.071),'brass',bevel=.008,tint=.647)
        b.cyl((.951,.903*side,1.55),(1.023,.903*side,1.55),.025,'steel',n=8)
    w.box_crate((-.417,.379,.003),.831,.742,.626,.063,'wood',True)
    w.box_crate((-.402,.362,.63),.717,.633,.417,-.084,'oak',True)
    w.tackle_box((-.388,.396,1.051),(.622,.429,.356),-.021)
    w.cask((-.371,-.418,0),1.036,.361,-.15)
    w.sack((.398,.491,.012),1.028,.284,-.146,stripe='red')
    w.sack((.463,-.201,.019),.891,.269,.164,stripe='blue')
    w.lantern((.676,-.763,2.266),.518)
    b.cyl((.676,-.763,2.302),(.676,-.763,2.427),.015,'iron',7)
    car=put(b,LOADED,CAR,CENTRE,0,LIFT)
    car.lock_location=(True,True,False)
    car.lock_rotation=car.lock_scale=(True,True,True)
    stop=car.constraints.new('LIMIT_LOCATION')
    stop.name='Upper and lower loading stops'
    stop.use_min_z=stop.use_max_z=True
    stop.min_z,stop.max_z=BOTTOM,TOP
    lamp=gas('Lift  •  Loading light',(CENTRE+.694,-.763,LIFT+2.002),71)
    lamp.visible_transmission=False
    lamp.parent=car
    lamp.location=(.694,-.763,2.002)
    return car


def counterweight(car):
    b = Batch()
    for j in range(14):
        z = -.426-.118*j
        b.box((0,0,z),(.209,1.313,.111),'iron',bevel=.012,tint=.696+.21*sin(j))
    for s in (-1,1):
        b.box((0,s*.692,-1.184),(.171,.086,1.983),'rust',bevel=.008)
        for z in (-.286,-2.052):
            if s>0:
                b.box((0,0,z),(.211,1.48,.144),'iron',bevel=.011)
            b.box((0,s*.749,z),(.202,.052,.217),'brass',bevel=.008,tint=.611)
        b.cyl((0,s*.589,-2.156),(0,s*.589,-.107),.036,'steel',8)
        b.cyl((0,s*.589,-.284),(0,s*.589,-.147),.061,'iron',6)
        b.beam((0,s*.492,-.267),(0,0,-.064),.071,.106,'iron')
    b.cyl((0,0,-.277),(0,0,.041),.067,'brass',10)
    follow(car,put(b,'Lift  •  Adjustable ballast',CAR,WEIGHT,0,WEIGHT_TOP),-1.)


def ring_y(b,x,y,z,r,inside,width,mat,shade=1,n=48):
    walls.annulus(b,(x,y,z),r,inside,width,mat,shade,n,pi/2)


def sheave(b,x,y,z):
    """Cast iron rope wheel with a recessed round groove and eight spokes."""
    metal=walls.browned_steel()
    with b.transform((x,y,z)):
        r=RADIUS
        walls.lathe_y(b,[(-.051,r-.089),(-.052,r+.026),(-.04,r+.036),
                         (-.027,r+.029),(-.023,r-.007),(-.016,r-.016),
                         (0,r-.021),(.016,r-.016),(.023,r-.007),(.027,r+.029),
                         (.04,r+.036),(.052,r+.026),(.051,r-.089),
                         (-.051,r-.089)],metal,1,n=52)
        b.cyl((0,-.102,0),(0,.102,0),.139,'iron',24)
        for s in (-1,1):
            ring_y(b,0,s*.053,0,r+.012,r-.062,.013,'steel',.45)
            b.cyl((0,s*.094,0),(0,s*.118,0),.106,'brass',18,tint=.647)
        for i in range(8):
            a=i*tau/8+.26
            u,v=cos(a),sin(a)
            b.beam((.081*u,0,.081*v),(.558*u,0,.558*v),.067,.051,metal,bevel=.008)
            b.cyl((.551*u,-.069,.551*v),(.551*u,.069,.551*v),.017,'iron',7)


def headgear(car):
    """Open headframe. The two front sheaves turn on a common shaft."""
    b=Batch()
    metal=walls.browned_steel()
    for side in (-1,1):
        y=side*SIDE
        for x in (BACK,FRONT):
            b.box((x,y,2.599),(.231,.235,5.391),'timber',bevel=.017)
            for z in (.133,2.685,5.003):
                b.box((x,y,z),(.283,.284,.319),'iron',bevel=.011)
                for dz in (-.074,.074):
                    b.cyl((x,y,z+dz),(x,y+side*.169,z+dz),.034,'steel',7,tint=.617)
        for z in (2.676,5.218):
            b.box(((FRONT+BACK)*.5,y,z),(2.806,.26,.237),'wood',bevel=.016,tint=.763)
            b.box(((FRONT+BACK)*.5,y,z+.105),(2.841,.28,.051),metal,bevel=.006)
        b.beam((BACK,y,.187),(FRONT,y,2.674),.122,.149,'timber',bevel=.011)
        b.beam((FRONT,y,2.674),(BACK,y,5.217),.122,.149,'timber',bevel=.011)
        for x in (CENTRE-RADIUS,CENTRE+RADIUS):
            b.box((x,y,5.369),(.575,.314,.127),metal,bevel=.014)
            b.box((x,y,5.536),(.344,.215,.277),'iron',bevel=.017)
            b.cyl((x,y-.161,HEAD),(x,y+.161,HEAD),.171,metal,20)
            b.cyl((x,y-.173,HEAD),(x,y+.173,HEAD),.117,'brass',16,tint=.566)
            for j in (-1,1):
                b.cyl((x+j*.221,y,5.392),(x+j*.221,y,5.466),.032,'steel',6)
            b.cyl((x,y,5.777),(x,y,5.913),.029,'brass',8)
            b.cyl((x,y,5.858),(x,y,5.921),.049,'brass',9)
        # The same slide rails continue above the upper decking.
        for x,yy,w,d,h,mat in ((CENTRE,1.226,.144,.063,2.861,'iron'),
                              (CENTRE,GUIDE,.059,.087,2.861,'steel'),
                              (WEIGHT,.819,.101,.085,4.962,metal)):
            b.box((x,side*yy,BASE+h/2),(w,d,h),mat,tint=.664)
        b.box((CENTRE,side*1.339,2.687),(.244,.224,.274),'iron',bevel=.011)
        for z in (.21,2.687,4.847):
            b.box(((BACK+WEIGHT)*.5,side*.826,z),(.293,.085,.131),'iron')
        # Upper transport braces keep the open shaft free of crossbeams.
        b.beam((FRONT,side*1.394,4.866),(12.534,side*1.092,.146),.121,.171,metal,bevel=.009)
        b.beam((FRONT,side*1.394,2.679),(10.124,side*1.244,2.567),.092,.091,'iron')
        b.beam((FRONT,side*1.394,.125),(10.124,side*1.244,2.567),.073,.089,'iron')
        for t in (.238,.477,.716):
            p=(FRONT+(12.534-FRONT)*t,side*(1.394-.302*t),4.866-4.720*t)
            b.box(p,(.224,.166,.248),'rust',bevel=.013,tint=.791)
            b.cyl(p,(p[0],p[1]+side*.114,p[2]),.036,'steel',7,tint=.65)
        b.box((12.563,side*1.104,.143),(.438,.167,.255),'iron',bevel=.021)
        b.cyl((12.548,side*1.104,.127),(12.548,side*1.104,.304),.046,'steel',8)
    for z in (.221,2.669,4.819):
        b.box((BACK,0,z),(.133,2*SIDE,.196),'iron',bevel=.014)
    for sign in (-1,1):
        b.beam((BACK,sign*SIDE,.21),(BACK,-sign*SIDE,4.809),.089,.104,metal)
    put(b,'Crown  •  King posts and bearings',FRAME)
    for sign in (-1,1):
        x=CENTRE+sign*RADIUS
        b=Batch()
        b.cyl((x,-1.612,HEAD),(x,1.612,HEAD),.077,'steel',16,tint=.562)
        for s in (-1,1):
            b.cyl((x,s*1.579,HEAD),(x,s*1.634,HEAD),.093,'iron',8)
        for y in ((0.,) if sign<0 else (-LEAD,LEAD)):
            sheave(b,x,y,HEAD)
        label='Balance sheave' if sign<0 else 'Twin lead sheaves'
        rotor(b,'Crown  •  '+label,FRAME,x,HEAD,car,sign/RADIUS)


def winding(car):
    """The arcs stay seated in the sheaves while all six legs change length."""
    import bpy
    from materials import get
    b=Batch()
    r=RADIUS
    def arc(x,y,end,steps):
        pts=[(x+r*cos(a),y,HEAD+r*sin(a)) for a in
             (pi+(end-pi)*i/steps for i in range(steps+1))]
        b.rope(pts,WIRE,'steel',n=10,tint=ROPE_SHADE)
    arc(CENTRE-r,0,0,64)
    for s in (-1,1):
        arc(CENTRE+r,s*LEAD,TANGENT,40)
    ob=put(b,'Transmission  •  Twin ropes and balance rope',FRAME)
    # Native dependency graph only. The point count remains fixed throughout
    # the shot to give motion blur a stable mesh even as new turns are laid.
    tree=bpy.data.node_groups.new('Hoist  •  Live rope lengths','GeometryNodeTree')
    for mode in ('INPUT','OUTPUT'):
        tree.interface.new_socket(name='Geometry',in_out=mode,socket_type='NodeSocketGeometry')
    tree.is_modifier=True
    def node(kind,title,x,y,values=None,**options):
        n=tree.nodes.new(kind)
        n.label=title
        n.location=(x*213,y*224)
        for key,val in options.items():setattr(n,key,val)
        for key,val in (values or {}).items():
            if isinstance(val,bpy.types.NodeSocket):
                tree.links.new(val,n.inputs[key])
            else:
                n.inputs[key].default_value=val
        return n
    def math(op,a,b,x,y,title):
        return node('ShaderNodeMath',title,x,y,{0:a,1:b},operation=op).outputs[0]
    def vector(u,v,w,x,y,title):
        return node('ShaderNodeCombineXYZ',title,x,y,{0:u,1:v,2:w}).outputs[0]
    def join(values,x,y,title):
        n=node('GeometryNodeJoinGeometry',title,x,y)
        for val in values:tree.links.new(val,n.inputs[0])
        return n.outputs[0]
    state=node('GeometryNodeObjectInfo','Cage datum',-1,0,{'Object':car},transform_space='ORIGINAL')
    z=node('ShaderNodeSeparateXYZ','Platform level',0,0,{0:state.outputs['Location']}).outputs['Z']
    rise=math('SUBTRACT',z,LIFT,1,0,'Travel in metres')
    turns=math('MULTIPLY',rise,1/(tau*COIL_RADIUS),2,0,'Turns taken up')
    total=math('ADD',turns,FIRST_TURN,3,0,'Total turns on each spool')
    advance=math('MULTIPLY',turns,WIRE_STEP,3,1.3,'Fleet travel')
    fleet=math('ADD',advance,LEAD,4,1.3,'Outboard winding point')
    # Helices start at the upper tangent and end at a cleat on the spinning
    # drum. Three dead turns are still seated at the bottom loading stop.
    count=768
    source=node('GeometryNodeCurvePrimitiveLine','Seed',1,-4.25).outputs[0]
    samples=node('GeometryNodeResampleCurve','Wire stations',2,-4.25,
                 {'Curve':source,'Count':count}).outputs[0]
    index=node('GeometryNodeInputIndex','Station',2,-1.4).outputs[0]
    phase=math('MULTIPLY',index,1/(count-1),3,-1.4,'Fraction of rope')
    t=math('MULTIPLY',phase,total,4,-.7,'Turns from tangent')
    angle=math('MULTIPLY',t,-tau,5,-.7,'Wrap about Y')
    u=math('ADD',angle,TANGENT,6,-.7,'Phase')
    space=math('MULTIPLY',t,WIRE_STEP,5,.7,'Pitch along drum')
    v=math('SUBTRACT',fleet,space,6,.7,'Opposed spiral pitch')
    x=math('COSINE',u,0,7,-.7,'Radial X')
    h=math('SINE',u,0,7,-2.,'Radial Z')
    x=math('MULTIPLY',x,r,8,-.7,'Pitch radius')
    h=math('MULTIPLY',h,r,8,-2.,'Pitch radius')
    x=math('ADD',x,DRUM,9,-.7,'Spool X')
    h=math('ADD',h,ARBOR,9,-2.,'Spool Z')
    curves=[]
    cap=math('ADD',z,4.082,4,3.4,'Load clevises')
    back=math('ADD',z,4.014,4,6.4,'Balance clevis')
    weight=math('SUBTRACT',WEIGHT_TOP,rise,4,7.7,'Ballast level')
    def leg(top,foot,row,title):
        curves.append(node('GeometryNodeCurvePrimitiveLine',title,12,row,
                           {'Start':top,'End':foot}).outputs[0])
    leg((CENTRE,0,HEAD),vector(CENTRE,0,back,11,7,'Return eye'),7,'Return to cage')
    leg((WEIGHT,0,HEAD),vector(WEIGHT,0,weight,11,8.4,'Ballast eye'),8.4,'Return to weight')
    a=TANGENT
    for s in (-1,1):
        row=3.7+1.56*s
        leg((CENTRE,s*LEAD,HEAD),vector(CENTRE,s*LEAD,cap,11,row,'Cage eye'),row,'Main fall')
        out=fleet if s>0 else math('MULTIPLY',fleet,-1.,8,1.7,'Port tangent')
        contact=vector(DRUM+r*cos(a),out,ARBOR+r*sin(a),11,row-1.43,'Drum tangent')
        leg((CENTRE+r+r*cos(a),s*LEAD,HEAD+r*sin(a)),contact,row-1.43,'Lead from sheave')
        axial=v if s>0 else math('MULTIPLY',v,-1.,9,-3.3,'Port pitch')
        pos=vector(x,axial,h,10,-2.25+s,'Lay of rope')
        curves.append(node('GeometryNodeSetPosition','Seated turns',12,-2.25+s,
                           {'Geometry':samples,'Position':pos}).outputs[0])
    wires=join(curves,13,2.,'All free and wound wire')
    profile=node('GeometryNodeCurvePrimitiveCircle','Steel cable',13,.2,
                 {'Resolution':10,'Radius':WIRE}).outputs[0]
    solid=node('GeometryNodeCurveToMesh','Rope section',14,2.,
               {'Curve':wires,'Profile Curve':profile,'Fill Caps':True}).outputs[0]
    tone=node('GeometryNodeStoreNamedAttribute','Oxidised steel',15,2.,
              {'Geometry':solid,'Name':'Patina','Value':ROPE_SHADE},
              data_type='FLOAT_VECTOR',domain='FACE').outputs[0]
    metal=node('GeometryNodeSetMaterial','Steel',16,2.,
               {'Geometry':tone,'Material':get('steel')}).outputs[0]
    arcs=node('NodeGroupInput','Crown arcs',16,3.3).outputs[0]
    both=join((metal,arcs),17,2.,'Wire and seated arcs')
    node('NodeGroupOutput','Ropes',18,2.,{0:both})
    ob.modifiers.new('Winding and return','NODES').node_group=tree


def spur(b,x,y,z,count,phase=0):
    """Equal pitch teeth on both stages, with a small tip and side clearance."""
    rad=.0155*count
    small=count<20
    bore=.095 if small else .153
    metal=walls.browned_steel()
    root=rad-.037
    width=.137
    with b.transform((x,y,z)):
        ring_y(b,0,0,0,root,bore*.91 if small else root-.103,width,metal,1,max(36,count))
        for k in range(count):
            a=(k+phase)*tau/count
            # Positive XZ contour. The exposed shape tapers above the pitch circle.
            profile=[((rad+dr)*cos(u),(rad+dr)*sin(u))
                     for dr,u in ((-.039,a-.030/rad),(.003,a-.022/rad),
                                  (.026,a-.012/rad),(.026,a+.012/rad),
                                  (.003,a+.022/rad),(-.039,a+.030/rad))]
            walls.prism(b,profile,-width/2,width/2,'steel',.334+.068*sin(k*14.32))
        b.cyl((0,-.096,0),(0,.096,0),bore*1.13,'iron',18)
        for s in (-1,1):
            b.cyl((0,s*.089,0),(0,s*.108,0),bore,'brass',16,tint=.57)
        if small:
            return
        for j in range(10):
            a=(j+.5)*tau/10
            u,v=cos(a),sin(a)
            b.beam((.126*u,0,.126*v),((root-.047)*u,0,(root-.047)*v),
                   .094,.099,metal,bevel=.012)
            b.cyl((.827*u,-.083,.827*v),(.827*u,.083,.827*v),.024,'iron',7)
        for s in (-1,1):
            ring_y(b,0,s*.069,0,root-.041,root-.076,.014,'rust',.721)


def handwheel(b,y,z):
    side=1 if y>0 else -1
    with b.transform((DRUM,y,z)):
        ring_y(b,0,0,0,.918,.832,.109,'timber',.996)
        ring_y(b,0,0,0,.935,.913,.123,'iron',.931)
        for j in range(12):
            a=(j+.181)*tau/12
            u,v=cos(a),sin(a)
            b.beam((.074*u,0,.074*v),(.891*u,0,.891*v),.075,.071,'wood',bevel=.011,tint=.781+.226*sin(j*6.92))
            b.cyl((.907*u,0,.907*v),(1.104*u,0,1.104*v),.036,'oak',n=9,tint=.742)
            b.cyl((.954*u,0,.954*v),(.993*u,0,.993*v),.043,'iron',n=9)
            b.ball((1.103*u,0,1.103*v),.041,'wood',9,5)
            b.cyl((.875*u,0,.875*v),(.875*u,side*.071,.875*v),.026,'steel',7,tint=.57)
        b.cyl((0,-.147,0),(0,.147,0),.151,'wood',16)
        for sign in (-1,1):
            b.cyl((0,.092*sign,0),(0,.127*sign,0),.158,'iron',16)
        b.cyl((0,side*.119,0),(0,side*.184,0),.082,'steel',8,tint=.488)
        b.cyl((0,side*.169,-.126),(0,side*.169,.12),.014,'iron',6)
        b.ball((0,side*.169,.111),.027,'brass',8,5)


def machine(car):
    fixed,drum,layshaft,capstan=Batch(),Batch(),Batch(),Batch()
    b=drum
    metal=walls.browned_steel()
    mid=ARBOR-1.116
    low=mid-1.116
    # The through shaft is above the cart lane. Short independent shafts
    # below it allow two crews to work the same drum from the sides.
    b.cyl((DRUM,-2.471,ARBOR),(DRUM,2.471,ARBOR),.092,'steel',n=20,tint=.629)
    b.cyl((DRUM,-1.221,ARBOR),(DRUM,1.221,ARBOR),RADIUS-WIRE,'iron',n=56,smooth=True)
    for j in range(36):
        a=tau*j/36
        with b.transform((DRUM,0,ARBOR),(0,-a,0)):
            for s in (-1,1):
                b.box((.571,.628*s,0),(.036,1.131,.098),'wood',bevel=.003,tint=.51+.13*cos(j*.72))
    for i in (-1,0,1):
        y=i*1.209
        b.cyl((DRUM,y-.04,ARBOR),(DRUM,y+.04,ARBOR),.707,metal,48)
        ring_y(b,DRUM,y,ARBOR,.734,.694,.096,'steel',.483)
        for j in range(12):
            a=j*tau/12
            x,z=DRUM+.671*cos(a),ARBOR+.671*sin(a)
            b.cyl((x,y-.057,z),(x,y+.057,z),.021,'iron',7)
    # Thread both tails into the central flange. The clamping pins and
    # the last point of each helix rotate about the same physical axis.
    angle=TANGENT-tau*FIRST_TURN
    x,z=DRUM+RADIUS*cos(angle),ARBOR+RADIUS*sin(angle)
    for side in (-1,1):
        y=side*TAIL
        b.cyl((x,y,z),(x,y*.434,z),.034,'iron',9)
        b.cyl((x,y*.434,z),(x,0,z),.049,'brass',9,tint=.532)
    for side in (-1,1):
        for hub,z in ((layshaft,mid),(capstan,low)):
            hub.cyl((DRUM,side*1.271,z),(DRUM,side*(2.617 if z==low else 2.439),z),
                    .061,'steel',n=14,tint=.451)
        # Seat the loaded flanks, taking up backlash in opposite directions
        # at the two meshes while retaining clearance at the trailing faces.
        for wheel,pinion,z,y in ((drum,layshaft,ARBOR,1.831),(layshaft,capstan,mid,2.065)):
            spur(wheel,DRUM,side*y,z,60)
            spur(pinion,DRUM,side*y,z-1.116,12,.5+(PINION_LEAD if z==ARBOR else -PINION_LEAD))
        handwheel(capstan,side*2.611,low)
        b=fixed
        # Stone bearing beds and timber trestles, clear of the capstans.
        y=side*1.873
        b.box((DRUM+.065,y,.073),(2.513,1.303,.248),'granite',bevel=.031)
        for v in (1.392,2.331):
            y=side*v
            b.box((DRUM+.058,y,.252),(2.296,.231,.196),'timber',bevel=.019)
            b.box((DRUM,y,2.031),(.253,.221,3.452),'wood',bevel=.018,tint=.749)
            b.box((DRUM,y,3.838),(.313,.223,.219),'timber',bevel=.014)
            for s in (-1,1):
                b.beam((DRUM+s*.956,y,.303),(DRUM,y,2.647),.177,.206,'timber',bevel=.018)
            for z in (low,mid,ARBOR):
                b.box((DRUM,y,z-.114),(.377,.25,.134),'iron',bevel=.016)
                b.cyl((DRUM,y-.133,z),(DRUM,y+.133,z),.154,metal,n=18)
                b.cyl((DRUM,y-.141,z),(DRUM,y+.141,z),.106,'brass',16,tint=.587)
                for dx in (-.137,.137):
                    b.cyl((DRUM+dx,y-.136,z-.082),(DRUM+dx,y+.136,z-.082),.033,'steel',7,tint=.427)
        # The tie belongs below the pinions, out of the large wheel's sweep.
        b.box((DRUM,side*1.862,.493),(.313,1.167,.219),'timber',bevel=.014)
    # External contracting brake, pivot and weighted lever on the south side.
    y=-1.624
    drum.cyl((DRUM,y-.072,ARBOR),(DRUM,y+.072,ARBOR),.538,'iron',n=48)
    with b.transform((DRUM,y,ARBOR)):
        for j in range(34):
            a=-.273+5.857*j/34
            c=-.273+5.857*(j+1)/34
            b.beam((.564*cos(a),0,.564*sin(a)),(.564*cos(c),0,.564*sin(c)),
                   .117,.043,'leather',tint=.648)
            b.beam((.591*cos(a),0,.591*sin(a)),(.591*cos(c),0,.591*sin(c)),
                   .117,.014,'steel',tint=.431)
        b.beam((.449,0,-.376),(.489,.234,-.557),.067,.071,'iron')
        b.beam((.562,0,-.151),(1.083,0,-.325),.078,.081,'iron')
        b.cyl((.765,.269,-.228),(.765,-.051,-.228),.051,'brass',n=8)
        b.beam((.765,.235,-.228),(0,.235,-.656),.084,.115,'timber')
    b.cyl((DRUM+1.075,y,ARBOR-.328),(DRUM+1.231,y,.757),.027,'iron',n=8)
    b.box((DRUM+1.372,y,.447),(.163,.157,.791),'iron',bevel=.01)
    b.beam((DRUM+1.171,y,.727),(DRUM+2.191,y,1.083),.083,.073,'iron',bevel=.007)
    b.cyl((DRUM+1.371,y-.096,.799),(DRUM+1.371,y+.096,.799),.046,'brass',n=8)
    b.cyl((DRUM+2.021,y,1.016),(DRUM+2.287,y,1.114),.044,'oak',n=10)
    b.cyl((DRUM+2.006,y,.833),(DRUM+2.006,y,1.049),.122,metal,n=10)
    put(fixed,'Winch  •  Bearings, trestles and band brake',HOUSE)
    for hub,z,ratio,label in ((drum,ARBOR,1.,'Winding drum'),(layshaft,mid,-5.,'Intermediate shaft'),
                              (capstan,low,25.,'Paired handwheels')):
        rotor(hub,'Winch  •  '+label,HOUSE,DRUM,z,car,ratio/COIL_RADIUS)


def deck_height(x,upper):
    if upper:
        return TOP-.066*min(1,max(0,(x-BRIDGE_END)/.927))
    return BOTTOM-.262*min(1,max(0,(x-RAMP_KNEE)/(RAMP_END-RAMP_KNEE)))


def threshold(b,upper):
    """Two wheel tracks with worn plank edges. The raised sill allows the
    underside of the car to clear the paving without an excavation."""
    level=TOP if upper else BOTTOM
    knee,end=(BRIDGE_END,BRIDGE_END+.927) if upper else (RAMP_KNEE,RAMP_END)
    rng=Random(291 if upper else 991)
    h=lambda x: deck_height(x,upper)
    for start,stop in ((LANDING,knee),(knee,end)):
        pitch=atan2(h(start)-h(stop),stop-start)
        n=round((stop-start)/.201)
        length=hypot(stop-start,h(start)-h(stop))
        with b.transform((start,0,h(start)),(0,pitch,0)):
            b.box((length/2,0,-.113),(length,2.102,.036),'char',tint=.626)
            for i in range(n):
                x=(i+.5)*length/n
                b.box((x,0,-.049),(length/n-.004,2.273,.097),'oak' if i%7 else 'wood',
                      bevel=.005,tint=rng.uniform(.593,.84))
                for s in (-1,1):
                    y=s*rng.uniform(.862,.888)
                    b.cyl((x,y,-.019),(x,y,.002),.014,'iron',n=6)
            for s in (-1,1):
                y=s*HALF_WIDTH
                b.box((length/2,y,-.13),(length,.154,.298),'iron',bevel=.008)
                b.box((length/2,y,-.274),(length,.193,.037),'rust',bevel=.006)
                b.box((length/2,s*.593,.003),(length,.142,.013),'steel',bevel=.003,tint=.343)
            for y in (-.566,0,.566):
                b.box((length/2,y,-.183),(length,.153,.199),'timber',bevel=.009)
    for s in (-1,1):
        y=s*HALF_WIDTH
        if upper:
            # Clear underside of the bridge at the spiral's first turn.
            b.beam((FRONT+.113,y,-1.604),(10.217,y,-.211),.146,.167,'iron',bevel=.009)
            b.beam((10.217,y,-.211),(12.055,y,-1.325),.146,.167,'iron',bevel=.009)
            b.box((11.986,y,-.967),(.271,.27,1.587),'iron',bevel=.009)
            b.beam((FRONT+.075,y,-1.604),(FRONT+.075,1.395*s,-1.604),.179,.172,'iron')
            for x,z in ((FRONT+.125,-1.604),(10.217,-.207),(11.954,-1.344)):
                b.box((x,y,z),(.298,.203,.282),'rust',bevel=.012,tint=.663)
                for dx in (-.091,.091):
                    b.cyl((x+dx,y,z),(x+dx,y+s*.128,z),.029,'steel',7,tint=.593)
        else:
            walls.prism(b,[(LANDING,FLOOR-.087),(end,FLOOR-.087),(end,h(end)-.073),
                           (knee,level-.069),(LANDING,level-.069)],
                        min(y-.085,y+.085),max(y-.085,y+.085),'granite',.763)
        # Independently modelled guards, with kickboards, rails and collars.
        knots=([8.173,9.218,10.247,11.278,12.347,13.314] if upper
               else [8.173,RAMP_KNEE,10.731,11.856,12.676])
        for i,x in enumerate(knots):
            z=h(x)
            b.box((x,y,z+.506),(.076,.074,1.152),'iron',bevel=.008)
            b.box((x,y,z+.069),(.124,.132,.188),'rust',bevel=.011,tint=.719)
            b.ball((x,y,z+1.122),.061,'brass',n=9,rings=5,tint=.629)
            if i==0:
                continue
            v=knots[i-1]
            for dz,wd,ht,mat in ((1.073,.089,.079,'wood'),(.586,.039,.035,'iron'),
                                 (.116,.069,.182,'timber')):
                b.beam((v,y,h(v)+dz),(x,y,h(x)+dz),wd,ht,mat,bevel=.006)
            for j in range(1,5):
                dx=v+(x-v)*j/5
                b.cyl((dx,y,h(dx)+.152),(dx,y,h(dx)+1.067),.018,'iron',n=6)
    for x in (LANDING+.091,knee-.073,end-.066):
        b.box((x,0,h(x)+.007),(.125,2.067,.024),'iron',bevel=.005)
        for j in range(-5,6):
            b.cyl((x,j*.181,h(x)),(x,j*.181,h(x)+.024),.016,'steel',7,tint=.487)


def gate(b,z,upper):
    """Closed vertically sliding gates at both stops while the load is aloft."""
    x=8.064
    metal=walls.browned_steel()
    with b.transform((x,0,z)):
        for s in (-1,1):
            y=s*1.058
            b.box((0,y,1.824),(.133,.157,3.793),'timber',bevel=.014)
            for u in (-1,1):
                b.box((u*.056,y-s*.088,1.771),(.031,.063,3.509),metal,bevel=.006)
            b.box((-.091,s*1.361,2.694),(.334,.159,.144),'iron',bevel=.009)
            b.box((.004,s*1.201,2.694),(.131,.311,.144),'iron',bevel=.009)
            for dz in (.183,2.676,3.478):
                b.box((0,y,dz),(.171,.186,.187),'iron',bevel=.012)
                b.cyl((0,y,dz),(.111,y,dz),.032,'steel',8,tint=.613)
            # Individual return lines to small ballast slugs outside each jamb.
            b.cyl((-.217,s*1.011,3.509),(.093,s*1.011,3.509),.035,'iron',n=10)
            b.cyl((-.184,s*1.011,3.509),(-.126,s*1.011,3.509),.157,'brass',n=24,tint=.501)
            for u in (-.189,-.121):
                b.cyl((u-.007,s*1.011,3.509),(u+.007,s*1.011,3.509),.182,'iron',n=24)
            b.box((-.079,s*.842,1.179),(.193,.056,.061),'iron',bevel=.007)
            pts=[(-.155,s*.842,1.197)]
            pts+=[(-.155,s*(1.011-.169*cos(pi*i/14)),3.509+.169*sin(pi*i/14)) for i in range(15)]
            pts.append((-.155,s*1.180,3.191))
            b.rope(pts,.012,'rope',n=6,tint=.641)
            b.cyl((-.155,s*1.18,2.676),(-.155,s*1.18,3.233),.063,'iron',n=9)
        b.box((0,0,3.764),(.217,2.387,.177),'wood',bevel=.018)
        b.box((0,0,3.859),(.263,2.463,.039),'copper',bevel=.008,tint=.588)
        for s in (-1,1):
            b.beam((.109,s*1.053,3.048),(.109,s*.416,3.789),.088,.115,'wood',bevel=.007)
            for z0 in (.089,1.159):
                b.cyl((0,s*.862,z0),(.067,s*.862,z0),.034,'brass',7,tint=.617)
            b.box((0,s*.861,.633),(.068,.082,1.169),'iron',bevel=.008)
        for z0 in (.089,.478,1.155):
            b.box((0,0,z0),(.077,1.919,.089),metal,bevel=.009)
        for i in range(-6,7):
            b.cyl((0,i*.129,.471),(0,i*.129,1.152),.019,'iron',n=7)
        for j in range(3):
            b.box((0,0,.157+j*.121),(.043,1.797,.114),'russet',bevel=.005,tint=.81+.169*j)
        b.box((.056,0,.282),(.034,.591,.259),'iron',bevel=.013)
        # A punched four-stroke tally shared by the dock, car and lift house.
        for i in range(4):
            b.box((.077,(i-1.5)*.086,.28),(.014,.036,.157),'brass',(.139,0,0),bevel=.003)
        b.rope([(.031,-.148,1.146),(.114,-.148,1.106),(.114,.148,1.106),(.031,.148,1.146)],.017,'steel',7,.612)
        for s in (-1,1):
            b.box((.201,1.043*s,2.464),(.593,.157,.136),'timber',bevel=.012)
            b.beam((.013,1.043*s,2.055),(.444,1.043*s,2.464),.074,.081,'wood')
            canal.lantern(b,.378,s*1.043,2.529,.654)
            if not upper:
                gas('Dock  •  Gate lamps',(x+.51,s*1.013,z+2.866),42)


def landings():
    for upper,z in ((True,TOP),(False,BOTTOM)):
        b=Batch()
        threshold(b,upper)
        gate(b,z,upper)
        put(b,'Landing  •  Bridge and guard' if upper else 'Landing  •  Ramp and guard',DOCK)


def canopy():
    """An open-sided, tile-roofed bay over the through passage."""
    b=Batch()
    rng=Random(818)
    eave,peak=4.419,5.931
    lo,hi=13.656,19.376
    left,right=14.087,18.954
    width=3.319
    height=lambda v:peak-abs(v)/width*(peak-eave)
    with b.transform(rot=-pi/2):
        civic.saddle(b,width,lo,hi,eave,peak,3519,'tile',sag=.038)
    for side in (-1,1):
        y=side*2.988
        for x in (left,right):
            b.box((x,y,.131),(.548,.563,.432),'granite',bevel=.036)
            b.box((x,y,.34),(.461,.473,.126),'stone',bevel=.022)
            b.box((x,y,2.333),(.267,.262,4.011),'timber',bevel=.023)
            for z in (.539,3.718,4.174):
                b.box((x,y,z),(.296,.307,.206),'iron',bevel=.013)
                b.cyl((x,y,z),(x,side*3.172,z),.037,'steel',7,tint=.417)
            step=1 if x==left else -1
            b.beam((x,y,3.147),(x+step*1.336,y,4.263),.161,.196,'wood',bevel=.013,tint=.681)
            b.beam((x,y,3.178),(x,side*1.597,height(1.597)-.206),.154,.191,'timber',bevel=.011)
        b.box(((lo+hi)*.5,y,4.247),(hi-lo,.261,.277),'timber',bevel=.016)
        for j in range(8):
            x=left+(right-left)*j/7
            b.beam((x,0,peak-.225),(x,side*3.216,height(3.216)-.199),
                   .107,.169,'wood',bevel=.012,tint=rng.uniform(.515,.791))
        for v in (1.196,2.252):
            b.box(((lo+hi)/2,side*v,height(v)-.306),(hi-lo,.128,.162),'timber',bevel=.008)
        b.box((right,side*1.977,2.113),(.136,2.157,4.204),'plank',bevel=.011,tint=.617)
        for z in (.171,2.752,4.178):
            b.box((right+.096,side*2.011,z),(.115,2.149,.185),'timber',bevel=.012)
        b.box((right,.983*side,2.101),(.21,.203,4.303),'timber',bevel=.018)
        # Dovetailed red planking and the same brass tally on the street gable.
        for i in range(10):
            v=1.086+i*.189
            z=height(v)-.231
            b.box((right+.093,v*side,z*.5),(.057,.183,z+.009),'russet',
                  bevel=.005,tint=rng.uniform(.631,.941))
        b.beam((right+.153,side*.996,.221),(right+.153,side*2.957,2.769),
               .097,.154,'wood',bevel=.011,tint=.724)
        for z in (.296,2.748):
            b.box((right+.161,side*2.017,z),(.087,2.178,.169),'timber',bevel=.01)
        # Rolled eaves and a downpipe empty into the bordering sett gutter.
        v=side*(width+.056)
        b.rope([(right,v,eave-.173),(right,v,eave-.474),(right,side*3.191,eave-.647),
                (right,side*3.191,.443),(right,side*3.288,.209),(right,side*3.431,.159)],
               .063,'copper',n=10,tint=.619)
        for z in (.716,2.11,3.507):
            b.cyl((right,side*3.191,z),(right,side*3.191,z+.064),.08,'iron',10)
            b.box((right,side*3.114,z+.028),(.105,.219,.041),'iron')
    b.box(((lo+hi)*.5,0,peak-.264),(hi-lo,.197,.244),'timber',bevel=.012)
    b.box((right,0,3.126),(.277,2.334,.243),'timber',bevel=.017)
    for j in range(-5,6):
        v=j*.182
        z=height(v)-.183
        b.box((right+.083,v,(3.23+z)/2),(.094,.175,z-3.23),'russet',bevel=.006,tint=rng.uniform(.53,.92))
    b.box((right+.19,0,3.693),(.115,1.127,.776),'shutter',bevel=.032,tint=.847)
    for j in range(-3,4,2):
        b.box((right+.257,.107*j,3.698),(.047,.079,.421),'brass',rot=(.13,0,0),bevel=.011)
    for z in (3.347,4.049):
        b.box((right+.249,0,z),(.066,1.136,.062),'wood',bevel=.009)
    # Rain hood and bell pull beside the sight line of the winchman.
    b.box((14.085,1.877,3.006),(.179,2.276,.211),'timber',bevel=.012)
    b.beam((13.972,2.984,2.212),(13.972,1.753,3.026),.129,.162,'wood',bevel=.009)
    with b.transform((14.085,1.073,0)):
        civic.bell(b,2.464,.315)
        b.cyl((0,0,2.39),(0,0,1.689),.012,'rope',6)
        civic.ring(b,0,0,1.643,.063,.011,'brass',18,5)
    put(b,'Haulage  •  Tiled roof, street door and call bell',HOUSE)


def stores():
    w=InnerWorkshop(710)
    b=w.b
    # A mending bench, with one spare spool and a pair of loose shackles.
    with b.transform((17.984,2.079,-.034),pi/2):
        for s in (-1,1):
            for j in (-1,1):
                b.box((.643*s,.301*j,.424),(.076,.084,.957),'timber',bevel=.008)
            b.box((0,.303*s,.602),(1.379,.062,.132),'wood',bevel=.007)
        for j in range(4):
            b.box((0,(j-1.5)*.216,.914),(1.55,.212,.073),'oak',bevel=.006,tint=w.r.uniform(.51,.916))
        w.hammer((-.515,-.203,.995),.389,1.16)
        w.tongs((-.436,.094,.981),-.211,1.12)
        w.cable_reel((.411,.058,.954),.254,.316)
        w.coil((-.155,.11,.953),.174,4,.012)
        for j in range(2):
            with b.transform((.122+j*.129,-.246,.965),(pi/2,0,.238)):
                civic.ring(b,0,0,0,.061,.013,'iron',16,6)
        w.tackle_box((.211,0,.013),(.643,.457,.341),.076)
    w.box_crate((17.921,-2.232,-.022),.921,1.077,.694,.027,'wood',True)
    w.box_crate((17.977,-2.241,.687),.716,.822,.567,-.033,'oak',True)
    w.bolt((17.378,-2.629,-.032),1.462,.145,'green',(-.112,.066,0))
    w.lantern((18.207,.671,2.828),.496)
    b.cyl((18.207,.671,2.848),(18.207,.671,3.301),.014,'iron',7)
    b.beam((18.207,.671,3.247),(18.923,.671,3.13),.107,.121,'wood',bevel=.008)
    put(b,'Haulage  •  Rope bench and waiting consignments',HOUSE)


def delivery():
    w=InnerWorkshop(9701)
    b=w.b
    # A low flat trolley with two long drawbars, parked clear of the ramp.
    with b.transform((11.363,-2.318,FLOOR),pi/2-.073):
        for s in (-1,1):
            for j in (-1,1):
                w.wheel((s*.626,j*.639,.284),.285,s,.231*j)
            b.cyl((-.678,.639*s,.284),(.678,.639*s,.284),.043,'iron',n=10)
            b.box((s*.395,-.086,.357),(.112,2.019,.132),'wood',bevel=.012)
            b.beam((s*.395,-.616,.381),(s*.386,-2.387,.894),.074,.069,'timber',bevel=.009)
            b.cyl((s*.386,-2.296,.862),(s*.386,-2.577,.957),.037,'wood',n=9)
            b.box((.181*s,.815,.541),(.092,.11,.526),'iron',bevel=.008)
        for j in range(10):
            b.box((0,(j-4.5)*.178,.437),(1.094,.173,.061),'wood',bevel=.006,tint=w.r.uniform(.551,.933))
        w.box_crate((-.148,.199,.471),.591,.803,.536,.043,'oak',True)
        w.sack((.152,-.493,.472),.624,.239,.453,stripe='red')
        w.textiles((-.14,.199,1.026),.521,.703,.177,'sail',.053)
        w.textiles((-.14,.199,1.212),.553,.669,.156,'blue',-.146)
    w.cask((9.181,1.823,FLOOR),.917,.322,-.078)
    w.cask((9.897,1.887,FLOOR),1.088,.376,.159)
    w.box_crate((10.844,1.873,FLOOR),.817,.983,.613,-.08,'wood',True)
    w.coil((10.798,1.854,FLOOR+.633),.351,6,.021)
    w.sack((8.706,2.146,FLOOR),.824,.222,.114,stripe='blue')
    w.sack((9.598,2.458,FLOOR),.756,.277,.123,stripe='red')
    put(b,'Receiving  •  Cloth trolley and coopered stores',DOCK)


def stop_and_signal():
    """Low wooden buffers and the signal wire in its copper guide tube."""
    b=Batch()
    metal=walls.browned_steel()
    for side in (-1,1):
        for dx in (-.706,.706):
            x,y=CENTRE+dx,side*.912
            b.box((x,y,FLOOR-.013),(.436,.235,.091),'iron',bevel=.008)
            b.box((x,y,FLOOR+.048),(.378,.19,.037),'oak',bevel=.005,tint=.511)
    # Keep passers-by away from the bottom of the lift and counterweight.
    for x,y,rot,width in (((BACK+FRONT)/2,-SIDE,0,FRONT-BACK),
                          ((BACK+FRONT)/2,SIDE,0,FRONT-BACK),(BACK,0,pi/2,SIDE*2)):
        with b.transform((x,y,FLOOR),rot):
            for k in range(3):
                b.box((0,0,.129+k*.157),(width,.072,.147),'shutter',bevel=.006,tint=.624+.143*sin(k+x))
            for h in (.553,1.437):
                b.box((0,0,h),(width,.081,.089),'iron',bevel=.007)
            for k in range(1,17):
                u=(k/17-.5)*width
                b.cyl((u,0,.544),(u,0,1.45),.016,'iron',6)
    y=1.598
    b.cyl((FRONT,y,BASE),(FRONT,y,3.052),.036,'copper',n=9,tint=.681)
    for h in (1.156,2.824):
        b.box((FRONT,1.523,h),(.088,.251,.065),'iron',bevel=.006)
        b.cyl((FRONT,y,h-.048),(FRONT,y,h+.047),.056,'brass',9,tint=.596)
    # Pull ring below, two changes of direction, and the striker beside the bell.
    for h in (FLOOR+2.217,3.164):
        x=FRONT+.093
        b.cyl((x,y-.028,h),(x,y+.028,h),.083,'brass',n=16)
        b.cyl((x,y-.209,h),(x,y+.054,h),.025,'steel',n=8,tint=.508)
        b.box((x,1.424,h),(.153,.161,.138),metal,bevel=.01)
    h=FLOOR+2.217
    pts=[(FRONT,y,h-.28)]
    pts+=[(FRONT+.093-.093*cos(t),y,h+.093*sin(t)) for t in (pi*j/16 for j in range(17))]
    pts.append((FRONT+.186,y,FLOOR+1.493))
    b.rope(pts,.01,'rope',n=7)
    civic.ring(b,FRONT+.186,y,FLOOR+1.417,.081,.014,'brass',18,6)
    pts=[(FRONT,y,3.007)]
    pts+=[(FRONT+.093-.093*cos(t),y,3.164+.093*sin(t)) for t in (pi*j/16 for j in range(9))]
    pts+=[(FRONT+.093+(14.021-FRONT-.093)*j/12,y,3.257-.103*sin(pi*j/12)) for j in range(1,13)]
    b.rope(pts,.009,'steel',n=6,tint=.504)
    b.cyl((14.021,y,3.251),(14.058,1.439,2.527),.019,'iron',n=7)
    b.cyl((14.021,1.411,3.024),(14.021,1.712,3.024),.04,'steel',n=8)
    b.ball((14.058,1.439,2.527),.077,metal,10,6)
    put(b,'Lift  •  Buffer pads, pit guards and call wire',FRAME)


def build():
    bracing()
    car=cage()
    counterweight(car)
    headgear(car)
    winding(car)
    machine(car)
    canopy()
    stores()
    landings()
    delivery()
    stop_and_signal()
    return car


def animate(start_frame,end_frame,travel=None):
    """Set a single loaded run on the cage Z channel. Positive metres go up.

    Build first. Calling again retimes the run without duplicating keyframes.
    Nothing changes the scene frame range, camera, lighting or current frame.
    """
    import bpy
    sc=bpy.context.scene
    car=sc.objects.get(LOADED)
    if car is None:
        raise RuntimeError('Build the Mitras hoist before animating it.')
    span=float(end_frame)-float(start_frame)
    if not isfinite(span) or span<=0:
        raise ValueError('The hoist needs a positive frame interval.')
    if travel is None:
        travel=min(3.,.31*span*sc.render.fps_base/sc.render.fps)
    if not BOTTOM<=LIFT+travel<=TOP:
        raise ValueError('Travel would pass a loading stop.')

    def z_curve():
        ad=car.animation_data
        if not ad or not ad.action:return
        for layer in ad.action.layers:
            for strip in layer.strips:
                bag=strip.channelbag(ad.action_slot)
                if bag:
                    f=bag.fcurves.find('location',index=2)
                    if f:return f

    old=z_curve()
    if old:old.keyframe_points.clear()
    # Quadratic acceleration over either fifth of the run with a steady
    # middle section. All dependent motions are evaluated at subframes too.
    times=(0.,.2,.8,1.)
    distance=(0.,.125,.875,1.)
    speed=(0.,1.25,1.25,0.)
    for t,q in zip(times,distance):
        car.location.z=LIFT+q*travel
        car.keyframe_insert(data_path='location',index=2,frame=start_frame+t*span)
    curve=z_curve()
    curve.extrapolation='CONSTANT'
    for i,point in enumerate(curve.keyframe_points):
        point.interpolation='BEZIER'
        point.handle_left_type=point.handle_right_type='FREE'
        x,y=point.co
        left=(times[i]-times[i-1])/3 if i else .066667
        right=(times[i+1]-times[i])/3 if i<3 else .066667
        point.handle_left=(x-left*span,y-left*speed[i]*travel)
        point.handle_right=(x+right*span,y+right*speed[i]*travel)
    curve.update()
    car.location.z=curve.evaluate(sc.frame_current+sc.frame_subframe)
    return car
