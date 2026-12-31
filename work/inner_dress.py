"""Set dressing of the armories, river markets, and quays of the inner walls."""
from math import pi,tau,sin,cos,hypot,atan2,sqrt
from random import Random
from functools import lru_cache
from mathutils import Vector
import bpy
import botany,life,inner_life,yards,dressing,urban
from district import prop,CARTS,MARKET,HOMES,offset,LINES
from kit import instance,Batch
from photography import point_light
from dressing import FLAGS,LIGHTS,MARKS,BREAK,banner,puddle
from urban import place_tree,PLAZAS,GARDENS

ARSENAL='05  |  Arsenal  ·  军需物资'
TEA='05  |  Café  ·  露天咖啡座'
FLORIST='05  |  Flower market  ·  鲜花市集'
YARD='05  |  Riding court  ·  兵营庭院'
NEWS='05  |  Crossings  ·  街口'

@lru_cache(None)
def items(kind,seed=0):
    if kind in ('shed','hay','pen','rack'):
        return yards.asset(kind,seed)
    return inner_life.asset(kind,seed)

def put(kind,x,y,angle=0,z=.006,size=1,seed=0,col=ARSENAL,tint=1):
    obj=instance(items(kind,seed),kind.title()+'  •  '+str(round(y)),col,(x,y,z),angle,size)
    obj.color=(tint,tint,tint,1)
    return obj

def standard(x,y,i,merchants=False,h=5.22):
    b=Batch()
    banner(b,(0,0,0),h,677+i,merchants)
    b.finish('Wind flag  •  '+str(i),FLAGS,(x,y,.003))

def lamp(x,y,a=0,s=1):
    return put('boulevard',x,y,a,z=.003,size=s,col=LIGHTS)

def targets():
    rng=Random(622)
    b=Batch()
    for loc in (-.85,0,.85):
        b.beam((loc,.49,.006),(loc,-.07,1.462),.113,.089,'wood',bevel=.009)
        b.beam((loc,-.606,.012),(loc,-.07,1.462),.105,.082,'wood',bevel=.009)
    for z,v in ((.34,-.463),(1.142,-.176)):
        b.box((0,v,z),(2.137,.065,.141),'timber',bevel=.009)
    for j in range(4):
        radius=.72-j*.173
        y=-.14-.036*j
        b.cyl((0,y,1.459),(0,y-.041,1.459),radius,'straw' if j%2==0 else 'russet',n=24,tint=rng.uniform(.614,.93))
    b.cyl((0,-.303,1.459),(0,-.324,1.459),.113,'black',n=16)
    for j in range(27):
        x=rng.gauss(0,.118)
        y=rng.gauss(0,.162)
        a=min(3,int((.72-hypot(x,y))/.173))
        b.ball((x,-.186-.036*a-(.035 if hypot(x,y)<.113 else 0),1.46+y),(.017,.011,.024),'char',n=5,rings=3)
    return b.data('Garrison  •  Practice target')

def bridle_rack():
    t=life.Workshop(893)
    b=t.b
    for s in (-1,1):
        x=s*2.43
        b.box((x,0,.865),(.183,.206,1.73),'timber',bevel=.013)
        b.box((x,0,.151),(.229,.256,.293),'iron',bevel=.014)
        b.box((x,0,.013),(.384,.379,.103),'stone',bevel=.016)
        b.beam((x,0,.693),(x-s*.927,0,1.46),.104,.117,'wood')
    b.box((0,0,1.467),(5.44,.152,.196),'wood',bevel=.015)
    for j in range(8):
        x=-2.1+j*.6
        b.cyl((x,-.056,1.437),(x,-.246,1.549),.035,'iron',n=9)
        b.ball((x,-.253,1.555),.052,'brass',n=8,rings=5)
        if j in (0,4,7): continue
        droop=.325+.113*(j%3)
        for side in (-1,1):
            b.rope([(x+.109*cos(k*pi/21)+side*.013,-.155-.029*sin(k*pi/21)+.049*sin(k*pi/12),
                     1.555-droop+droop*sin(k*pi/21)) for k in range(43)],.017,'leather' if j!=2 else 'rope',n=6)
        b.box((x-.1,-.192,1.196),(.069,.034,.097),'brass',bevel=.006)
        if j%2:
            b.beam((x-.107,-.201,.889),(x+.105,-.205,.889),.026,.031,'steel')
    return b.data('Hitching rail  •  Reins')

def yard_details():
    rail=bridle_rack()
    for x,y,r in ((99,-412,0),(106,-412,0),(139,-411.8,0),(146,-411.8,0),
                  (109,-476,pi/2),(48,-461,pi/2),(6.7,-203,pi/2),(-32.5,-449,pi/2)):
        instance(rail,'Leather  •  Reins and bridles',YARD,(x,y,-.006),r)
    target=targets()
    for i in range(3):
        instance(target,'Canvas  •  Target '+str(i+1),YARD,(97.42,-431.55+i*3.93,-.018),pi/2,1.02)
    for i,(x,y,a) in enumerate(((115.11,-409,0),(131.89,-409,0),(115,-451,0),(131.85,-451,0),
                (54,-496,0),(192,-496,0),(9.7,-76.9,0),(7.91,-115,0),(-8,-63.5,0),(-27.95,-74.21,0))):
        standard(x,y,i,h=5.87 if i<6 else 4.86)
    for kind,x,y,a in (('freight',105,-435,3.078),('stores',103.75,-440.91,.156),
                ('stores',145.82,-433.9,-1.682),('freight',142.76,-423.9,2.905),
                ('stores',111.4,-471.48,-.057),('freight',136.7,-477.78,.06),
                ('stores',138.76,-472.5,-1.513),('freight',102,-504,1.55),
                ('freight',142.5,-505.7,1.55),('stores',95.43,-505.97,.131),
                ('freight',42,-469.3,-.126),('stores',41.8,-474.6,.104)):
        put(kind,x,y,a,z=-.012,col=YARD,tint=.88)
    for kind,x,y,a in (('wagon',97.7,-450.2,1.448),('cart',104.61,-426.68,.17),
                ('barrels',102.04,-432.15,.722),('crates',99.91,-421.26,.153),
                ('firewood',148.01,-413.8,-1.65),('baskets',144.5,-424,.36),
                ('barrels',147.65,-427.53,.25),('cart',142,-441.62,2.87),
                ('crates',147.11,-438.66,.032),('wagon',135.23,-447.36,-.088),
                ('crates',109.4,-481.92,.328),('barrels',111.19,-474.3,-.415)):
        prop(kind,x,y,a,z=-.006,col=YARD,tint=.83)
    for i,x in enumerate((51.4,75,85,162,174,196)):
        place_tree(x,-500.35,8.9+(i%3)*1.46,824+i,1)
    for x,y in ((115,-468.51),(132,-468.51),(95,-416.3),(151.8,-417.21),
                (96.7,-452.1),(149.33,-453.48)):
        lamp(x,y,s=.884)

def foundry(smoke):
    import hearth
    inner_life.SURFACE_FLAMES=False
    rng=Random(271)
    # Two associated workshops share delivery space and a pile of split oak.
    for i,(x,y,a) in enumerate(((24.45,-93.07,-pi/2),(24.781,-109.38,-pi/2))):
        fireplace=put('forge',x,y,a,tint=1. if i==0 else .71)
        hearth.firebrands(fireplace,(-.72,.526,1.056),i)
        ox,oy=x-.72*cos(a)-.37*sin(a),y-.72*sin(a)+.37*cos(a)
        light=point_light('Forge  •  Coal bed',111 if i else 132,(1,.193,.034),(ox,oy,1.251),.249,LIGHTS)
        hearth.flicker(light,i)
        hearth.kindle(x-.72*cos(a)-.526*sin(a),y-.72*sin(a)+.526*cos(a),.966,
                      (.411,.394,.721 if not i else .533),a,ARSENAL,i)
        smoke.append((x-.72*cos(a)-.79*sin(a),y-.72*sin(a)+.79*cos(a),4.919))
    for kind,x,y,a in (('freight',10.725,-103.83,.079),('stores',20.74,-87.071,-.834),
              ('stores',19.16,-104.37,-.415),('freight',-7.175,-80.1,-.042),('stores',-27.31,-85,.087),
              ('freight',-27.72,-101.51,.118),('stores',5.7,-54.67,-1.55),
              ('freight',4.17,-133.26,-.044),('stores',-7.32,-134.1,.273),
              ('freight',-6.913,-57.13,-.094),('stores',5.46,-37.17,-1.471)):
        put(kind,x,y,a,tint=rng.uniform(.732,.962))
    for kind,x,y,a in (('firewood',26.34,-87.21,-1.519),('firewood',26.51,-97.99,-1.548),
            ('baskets',21.2,-96.662,.202),('crates',20.6,-90.16,.146),('barrels',26,-101.6,.059),
            ('cart',15.6,-81.65,.916),('wagon',9.98,-111.85,-1.549),('crates',13.91,-113.56,.121),
            ('jars',20.3,-106.76,.682),('cart',-27.48,-49.7,2.873),('crates',-26.85,-95.73,.732),
            ('fish',-6.61,-101.6,1.497),('baker',-6.68,-107.29,1.55),('fruit',-6.76,-112.16,1.654),
            ('barrels',-8.1,-83.84,.262),('wagon',-6.796,-147.82,.143),('cloth',5.78,-190.85,-1.68),
            ('crates',5.87,-145.13,-.121),('wagon',-26.68,-197.05,3.181),('baskets',-7.29,-98.17,.212),
            ('cart',-6.96,-159-9.93,3.41),('baker',-26.9,-119.462,1.5),('fruit',-26.87,-125.6,1.57),
            ('jars',5.86,-80.44,.188),('barrels',6.16,-41.43,.367),('firewood',6.04,-173.21,-1.618)):
        prop(kind,x,y,a,z=.009,col=MARKET if kind in ('fish','cloth','baker','fruit') else ARSENAL,tint=rng.uniform(.79,.976))
    model=inner_life.InnerWorkshop(188)
    b=model.b
    model.trestle((0,0,0),2.81,1.042,.841,finish='timber')
    model.tackle_box((-.82,.029,.858),(.91,.627,.361),.072)
    model.gas_flask((.512,-.142,.948),.72,.09,(.0,pi/2,-.21))
    model.tongs((.006,.218,.885),-.577)
    model.gear_shroud((.951,.186,.865),.175)
    model.cable_reel((-.64,-.058,1.213),.182,.181,.281)
    model.sack((1.099,.821,.011),.838,.324,-.06,stripe='blue')
    model.coil((-.531,-.018,.031),.264)
    b.finish('Repair  •  Cylinder and leather harness',ARSENAL,(20.371,-99.383,.009),-1.545)
    # Laundry strung across the covered pass to the tannery, hung on
    # iron poles above a transverse service lane.
    for j,y in enumerate((-129.05,-139.25)):
        x=28.11
        span=9.1
        bb=Batch()
        for side in (-1,1):
            bb.cyl((x+side*span*.5,y,-.191),(x+side*span*.5,y,5.416),.073,'timber',r2=.058,n=8)
            bb.box((x+side*span*.5,y,.28),(.27,.271,.721),'stone')
        bb.finish('Wash posts',LINES)
        prop('laundry',x,y,0,j,z=5.24,col=LINES,scale=(span/8,1,1))
    for i,(x,y) in enumerate(((-26.41,-55),(-27.02,-107.7),(-27.51,-146.216),(-7.333,-137.28),
              (6.38,-59.75),(6.41,-116.81),(-7.24,-201.54),(7.62,-188.51),(-29.52,-216.62),
              (-6.97,-92.76),(6.86,-28.57),(-7.44,-25.19))):
        place_tree(x,y,rng.uniform(7.2,10.6),723+i,2 if i in (1,4,5) else 1)
    for x,y in ((5.34,-71.34),(-7.193,-30.4),(-6.28,-88.41),(6.16,-128.53),
               (5.66,-151),(-25.47,-112.43),(-26.34,-41.13),(-6.89,-196.45)):
        lamp(x,y,s=.812)

def powder_quay():
    rng=Random(947)
    for i,(x,y,a) in enumerate(((-56.7,-389,.0),(-89.44,-419.87,2.84),(-106,-387.19,.26),
                                (-146.45,-387.91,-.319),(-31.28,-422.21,2.81),(-188.24,-419.7,3.1))):
        put('stores',x,y,a,z=-.002,tint=rng.uniform(.696,1.011))
        put('freight',x+4.426,y+1.7,1.41+(.12 if i%2 else 0),z=.008,tint=.854)
        prop('barrels',x+2.872,y-1.362,.15*i,z=.007,tint=.84)
        prop('crates',x-3.19,y+1.46,-.123*i,z=.009,tint=.839)
    for i,x in enumerate((-48.4,-87.31,-124,-179)):
        prop('wagon' if i%2 else 'cart',x,-383.84,pi/2+.09*i,z=.012,col=CARTS)
    for i,x in enumerate((-69,-95,-123.1,-178.56)):
        standard(x,-396.655,i+22,h=5.16,merchants=True)
    for i,x in enumerate((-139,-128,-95,-58,-32.2)):
        place_tree(x,-422.11,9+i%3,150+i,1)
    for x in (-146.7,-121.7,-102.65,-70,-32.4):
        lamp(x,-396.76,s=.77)

def shopwares(plan,goods):
    rng=Random(891)
    for h in plan['lots']:
        if h['l']<0:continue
        x,y,a,w,d,f,k,zone,l,s=(h[t] for t in 'xyawdfkzls')
        if k=='shop' and l>=1 and zone not in ('Powder quay','Foundry'):
            u,v=offset(h,.172*w,-.867)
            variant={'bread':0,'cloth':1,'pots':2}.get(goods.get(s),1)
            prop('table',u,v,a,variant,z=.009,col=HOMES,tint=.83)
        if l>0 or rng.random()>.394:continue
        u,v=offset(h,rng.choice((-1,1))*(w*.5-1.277),-.893)
        prop(rng.choice(('baskets','barrels','firewood','jars','crates')),u,v,a+rng.uniform(-.17,.17),
             seed=0,z=-.025,scale=rng.uniform(.69,.962),col=HOMES,tint=rng.uniform(.73,1.02))

def traces(plan):
    rng=Random(8426)
    R=rng.uniform
    sina=plan['site']['ring']=='Sina'
    b=Batch()
    for num in range(209):
        x=R(-9.53,9) if num<120 else R(10,78 if sina else 27)
        y=R(-274,-26) if num<120 else R(-140,-71) if sina else R(-114,-77)
        puddle(b,x,y,R(.069,.496),R(.283,1.38),R(-.353,.594),rng)
    b.finish('Rain  •  Draining water',MARKS)
    b=Batch()
    for i in range(626):
        x0=rng.choice((-29.1,-25.14,-9.16,-5.156,4.703,5.255,7.14,R(-4.18,4.18)))
        y0=R(-233,-19)
        if i%3==1:
            x0=R(10.68,80 if sina else 27)
            y0=R(-143,-66.3) if sina else R(-115,-76)
        if not sina and i%8==1:
            x0=R(95,146)
            y0=R(-455,-408)
        for m in range(rng.randint(4,15)):
            x,y=rng.gauss(x0,.362),rng.gauss(y0,.754)
            if -24<x<-10:continue
            rot=R(0,tau)
            z=.015 if x>4.86 else .009
            if -5.26<x<4.86: z=.0187-.00171*x*x+.0058*sin(x*1.7+y*.56)+.0043*sin(y*1.13-x*2.2)
            if m%4==0:
                u=R(.008,.066)
                b.ball((x,y,z-.007),(u,u*R(.644,1.28),u*R(.278,.622)),rng.choice(('stone','dirt','wood')),n=5,rings=3,tint=R(.316,.936),rot=rot)
            elif m%2==0 or sina:
                l=R(.055,.183)
                colour=rng.choice(((.86,.699,.54),(.464,.261,.11),(.591,.438,.293),(1.31,.846,.392)))
                botany.foliate(b,(x,y,z+.002),rot,R(.08,.221),l,l*R(.18,.307),.019,'straw',colour)
            else:
                l=R(.067,.365)
                b.beam((x,y,z),(x+l*cos(rot),y+l*sin(rot),z+.005),.008,.004,'straw',tint=R(.617,1.174))
    b.finish('Street surface  •  Footfalls',MARKS)

def build(plan,smoke,goods):
    import inspection
    inspection.build(plan)
    if plan['site']['ring']=='Rose':
        foundry(smoke)
        yard_details()
        powder_quay()
        import loadout
        loadout.build(plan)
    else:
        import colonnade,undercroft
        colonnade.build()
        import mercantile
        mercantile.build(plan)
        undercroft.build()
    shopwares(plan,goods)
    traces(plan)
