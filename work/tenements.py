"""Inhabited quarry: repairs, stone gutters, tethered lanterns and the cloth trade."""
from math import pi,tau,sin,cos,hypot,atan2
from random import Random
from functools import lru_cache
from mathutils import Vector
import bpy
from kit import Batch,instance
from materials import get,Graph
from low_plan import CX,CY,RX,RY,FLOOR,CHANNEL,WIDTH,SPANS,PILASTERS,MAIN
from mineshaft import LIGHT
from district import prop,offset
from urban import commission
from dressing import puddle
from canal import lantern
from photography import point_light
from streets import relief

HOUSING='11  |  Underground  ·  居民街'
MARKET='11  |  Dry goods  ·  地下市集'
SEWERS='11  |  Outfall  ·  水沟与石桥'
GROUND='11  |  Sunless  ·  地下道路'

@lru_cache(None)
def panes(name):
    mat=get(name).copy()
    mat.name='Lower ward  •  '+name.title()
    bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    glass=mat.node_tree
    mat.cycles.emission_sampling='NONE'
    if name=='light':
        # Independent lamps stay alight even when the open city is in sunlight.
        return mat
    g=object.__new__(Graph)
    g.tree=glass
    g.nodes=glass.nodes
    world=g.node('NewGeometry').outputs['Position']
    tile=g.vmath('FLOOR',g.vmath('MULTIPLY',world,(.347,.36,.342)))
    random=g.node('TexWhiteNoise',{'Vector':tile},'Apartment lights').outputs[0]
    obj=g.node('ObjectInfo').outputs['Random']
    strength=g.remap(random,.639,.982,0,.125) if name=='glass' else g.remap(random,.369,.886,.001,.183)
    strength=g.math('MULTIPLY',strength,g.remap(obj,.07,.963,.478,1.09))
    g.put(bs.inputs['Emission Strength'],strength)
    g.put(bs.inputs['Emission Color'],g.mix((1.,.302,.075),(1.,.598,.246),obj))
    g.arrange(next(n for n in glass.nodes if n.type=='OUTPUT_MATERIAL'))
    return mat

@lru_cache(None)
def covered(data):
    for i,m in enumerate(data.materials):
        if m.name in ('light','glass','glow'):
            data.materials[i]=panes(m.name)
    return data

def street():
    rng=Random(415)
    left=CHANNEL-WIDTH*.5
    right=CHANNEL+WIDTH*.5
    b=Batch()
    for x0,x1 in ((CX-399,left),(right,CX+399)):
        b.box(((x1+x0)/2,CY,FLOOR-1.728),(x1-x0,630,3.388),'gravel',tint=.758)
    b.finish('Bedding  •  Sunken lanes',GROUND)
    for x0,x1,y0,y1,k in ((168,220,-146,-41,'gravel'),(220,248,-184,-27,'paving'),
                    (248,left,-169,-18,'gravel'),(right,315,-143,-40,'paving')):
        ob=relief(x0,x1,y0,y1,k,.141)
        ob.name='Quarry  •  Setts'
        ob.location.z=FLOOR
        ob.users_collection[0].objects.unlink(ob)
        bpy.data.collections[GROUND].objects.link(ob)
    b=Batch()
    for i in range(251):
        x=rng.uniform(180,262)
        y=rng.uniform(-103,-88)
        if i%2:x,y=rng.uniform(230,244),rng.uniform(-174,-41)
        puddle(b,x,y,rng.uniform(.051,.966),rng.uniform(.24,1.724),rng.uniform(-.44,.731),rng)
    b.finish('Drips  •  Puddles',GROUND,(0,0,FLOOR+.001))
    b=Batch()
    R=rng.uniform
    for i in range(820):
        x=R(171,313)
        if left<x<right:continue
        y=R(-178,-44)
        for j in range(rng.randint(2,6)):
            xx=x+R(-.68,.74)
            yy=y+R(-.67,.545)
            r=R(.009,.076)
            b.ball((xx,yy,FLOOR+.002),(r,r*R(.61,1.58),r*R(.38,.765)),
                   rng.choice(('stone','rubble','rust','char')),tint=R(.455,.821),n=5,rings=3)
    b.finish('Alluvium  •  Broken stones',GROUND)

def drain():
    b=Batch()
    rng=Random(38)
    R=rng.uniform
    b.box((0,CY,-1.097),(WIDTH+.21,583.66,.983),'water')
    b.box((0,CY,-1.669),(WIDTH+.22,583.9,.394),'soil',tint=.386)
    for s in (-1,1):
        x=s*(WIDTH/2+.129)
        b.box((x,CY,-1.58),(.37,588.16,3.),'vault',tint=.662)
        for i in range(437):
            y=CY+(i-218)*1.334
            crossing=min(abs(y-yy) for yy in SPANS)<3.55
            x0=x+R(-.018,.019)
            b.box((x0,y,-.105),(.564,1.318,.312),'granite',bevel=.021,tint=R(.533,1.071))
            b.box((x0,y,-.49),(.451,1.312,.451),'stone',tint=R(.571,.967))
            if i%3==1 and not crossing:
                b.box((x0,y,.385),(.143,.123,.771),'iron',tint=.53)
                b.ball((x0,y,.813),.095,'rust',n=8,rings=5)
                if min(abs(y+1.996-yy) for yy in SPANS)>5.39:
                    b.rope([(x0,y+j*.3335,.772-.284*sin(j*pi/12)) for j in range(13)],.019,'rope',n=5,tint=.492)
    for i,y in enumerate(SPANS):
        w=5.351 if y==-95 else 4.619
        for j in range(11):
            x=(j-5)*.608
            z=.346-.0348*x*x
            b.box((x,y,z-.172),(.634,w,.349),'vault',rot=(0,.0693*x,0),tint=R(.725,1.09))
            for s in (-1,1):
                b.box((x,y+s*w*.479,z+.308),(.631,.346,.693),'stone',tint=R(.783,1.16),rot=(0,.0693*x,0))
                b.box((x,y+s*w*.479,z+.717),(.639,.429,.134),'sandstone',bevel=.013,rot=(0,.0681*x,0))
                if j in (1,9):
                    lantern(b,x,y+s*w*.476,z+.762,.885)
                    point_light('Oil  •  Bridge',R(12,26),(1,.388,.144),(CHANNEL+x,y+s*w*.476,FLOOR+z+1.19),.211,LIGHT)
    ob=b.finish('Drain  •  Water and crossings',SEWERS,(CHANNEL,0,FLOOR))
    covered(ob.data)

def homes(plan):
    rng=Random(71469)
    R=rng.uniform
    count=0
    for index,h in enumerate(plan['lots']):
        x,y,a,w,d,f,k,z,l,seed=(h[key] for key in 'xyawdfkzls')
        data,w0,d0,outlets,goods=commission(h,False)
        scale=R(.918,1.024)
        step=FLOOR+.004 if l>=1 else FLOOR-.039
        obj=instance(covered(data),f'Lower ward  •  Tenement {index+1:03d}',HOUSING,
            (x,y,step),a,(w/w0,d/d0,scale))
        val=R(.525,.926)
        obj.color=(val*.867,val*.883,val*R(.793,.976),1.)
        obj['Storeys']=f
        obj['Frontage (m)']=w
        if l>0 or rng.random()<.221:
            u,v=offset(h,-w*.291,-1.181)
            if l>0:
                lamp=Batch()
                lamp.beam((-.11,.471,2.922),(-.11,-.784,2.922),.079,.085,'timber')
                lamp.beam((-.11,-.657,2.938),(-.11,.07,2.459),.061,.061,'iron')
                lamp.cyl((-.11,-.701,2.936),(-.11,-.701,3.011),.176,'iron',n=10)
                lantern(lamp,-.11,-.701,2.975,.789)
                ob=lamp.finish('Light  •  Lintel',HOUSING,(*offset(h,-w*.289,.003),step),a)
                covered(ob.data)
                u,v=offset(h,-w*.289-.11,-.698)
                lightz=step+3.397
            else:
                lightz=step+R(2.051,3.419)
            point_light('Oil  •  Door',R(21,47) if l>0 else R(53,81),
                       (1.,R(.263,.492),R(.087,.169)),(u,v,lightz),.201 if l>0 else .729,LIGHT)
            count+=1
        if l<=0:continue
        if k=='shop':
            variant={'bread':0,'cloth':1,'pots':2}.get(goods,0)
            u,v=offset(h,.176*w,-.865)
            prop('table',u,v,a,variant,z=step,scale=min(1,w/6.95),col=MARKET,tint=.817)
        u,v=offset(h,-(w/2-.895),-.893)
        prop(rng.choice(('barrels','crates','jars','firewood','baskets')),u,v,a+R(-.2,.21),
              seed=0,z=step,scale=R(.68,.917),col=MARKET,tint=R(.542,.958))
    print('Quarry houses',len(plan['lots']),'door lights',count,flush=True)

def clothesline(b,x0,y0,x1,y1,z,seed):
    rng=Random(seed+49742)
    d=hypot(x1-x0,y1-y0)
    a=atan2(y1-y0,x1-x0)
    sag=.914+rng.uniform(.015,.395)
    if seed%2==0:
        prop('laundry',(x0+x1)*.5,(y0+y1)*.5,a,seed%3,z=z,scale=(d/8,1,1),col=MARKET,tint=.63)
        return
    pts=[(x0+(x1-x0)*t/32,y0+(y1-y0)*t/32,z-sag*sin(t*pi/32)) for t in range(33)]
    b.rope(pts,.018,'rope',n=6,tint=.732)
    for k in (6,16,26):
        x,y,h=pts[k]
        h-=.921
        b.cyl((x,y,h+.697),(x,y,h+.921),.016,'iron',n=6)
        lantern(b,x,y,h,.731)
        point_light('Lamp  •  Arcade',rng.uniform(13,24),(1,.473,.193),(x,y,h+.337),.186,LIGHT)

def goods():
    b=Batch()
    for i,(x,y) in enumerate(((195.71,-94),(200.187,-94),(206.143,-94),
                 (289.4,-94),(301.903,-94),(307.95,-94))):
        clothesline(b,x,-103.69,x+.564,-86.361,FLOOR+5.36+i%2*.641,i)
    for i,y in enumerate((-129.112,-123.44,-67.1,-62.03,-58.43,-44.21,-162.23,-173.81)):
        clothesline(b,228.366,y,245.57,y+.83,FLOOR+6.11+i%2*.1165,9+i)
    o=b.finish('Candles  •  Overhead',MARKET)
    covered(o.data)
    for kind,x,y,a in (
            ('cart',203.29,-90.22,1.494),('crates',211.71,-89.221,.103),
            ('baker',219.44,-105.31,-2.717),('cloth',225.33,-111.194,-2.411),
            ('fish',254.51,-100.416,1.173),('barrels',256.66,-97.765,.17),
            ('cart',253.34,-84.12,.563),('baskets',249.48,-82.46,.107),
            ('fruit',237.84,-77.09,.331),('crates',235.64,-75.6,-.16),
            ('barrels',218.54,-92.921,.722),('jars',219.528,-92.131,.57),
            ('cart',232.713,-121.74,-.122),('crates',242.419,-118.112,.35),
            ('firewood',247.24,-110.13,.286),('jars',258.31,-102.318,.18),
            ('barge',271.667,-121.39,.0)):
        is_boat=kind=='barge'
        prop(kind,x,y,a,z=FLOOR+(-.621 if is_boat else .012),
            scale=.741 if is_boat else .984,col=MARKET,tint=.689)
        if kind in ('baker','fruit','cloth','fish'):
            point_light('Market  •  Lamp',38,(1,.47,.201),
                        (x+sin(a)*1.09,y-cos(a)*1.09,FLOOR+2.16),.214,LIGHT)

def build(plan):
    street()
    drain()
    homes(plan)
    goods()
