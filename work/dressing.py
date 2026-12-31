"""Lived-in streets: standards, worn surfaces, yard work, dinner and way lamps."""
from math import pi,tau,sin,cos,hypot,atan2,exp
from mathutils import Vector
from random import Random
from functools import lru_cache
import numpy as np
import bpy
from kit import instance,group,Batch
import life
import botany
from canal import lantern
from district import prop,buildings,offset
from photography import point_light
from houses import House

MARKS='05  |  Weather and wear  ·  雨迹与落叶'
FLAGS='05  |  Guild standards  ·  风中旗幡'
BREAK='05  |  Street life  ·  街头生活'
LIGHTS='09  |  Oil lamps  ·  灯火'

def banner(b,base,height,seed,shop=False):
    rng=Random(seed)
    vertical=height
    direction=rng.uniform(.08,.675)
    t=.84 if shop else 1.
    width=t*rng.uniform(1.69,2.44)
    depth=width*rng.uniform(.56,.78)
    with b.transform(base,direction):
        b.cyl((0,0,-.11),(0,0,height+.34),.087*t,'timber',n=13,r2=.047)
        b.cyl((0,0,-.056),(0,0,.455),.28,'granite',n=8,r2=.213)
        b.cyl((0,0,.442),(0,0,.583),.208,'iron',n=8,r2=.145)
        for h in (height,height-depth,height+.216,.617):
            b.cyl((0,0,h-.058),(0,0,h+.058),.079,'brass',n=10)
        b.cyl((0,0,height+.314),(0,0,height+.717),.102,'brass',n=8,r2=.004)
        b.ball((0,0,height+.332),(.146,.146,.117),'gold',n=10,rings=6)
        b.rope([(0,-.086,height),(-.158,-.164,.832),(.03,0,.608)],.011,'rope',n=5)
        for j in range(4):
            b.cyl((0,0,.74+j*.052),(0,0,.767+j*.052),.097,'rope',n=11)
        def cloth(u,v):
            xx=.065+u*width*(1-.144*abs(2*v-1)**3*int(shop))
            wave=.216*sin(10.8*u-.81*v+seed)+.106*cos(4.23*u+2.89*v+seed)
            yy=u**.53*wave+.047*sin(19*u+4*v+seed)*u
            zz=height-v*depth-.187*sin(pi*u)-.164*u+.154*u*cos(9.64*u+v+seed)+.037*u*sin(13.2*v+4*u)
            return xx,yy,zz
        nx,ny=49,30
        verts=[cloth(i/nx,j/ny) for j in range(ny+1) for i in range(nx+1)]
        uv=[(i*width/nx,j*depth/ny) for j in range(ny+1) for i in range(nx+1)]
        groups={}
        for j in range(ny):
            for i in range(nx):
                m=j*(nx+1)+i
                u,v=(i+.5)/nx,(j+.5)/ny
                seam=j in (0,ny-1,3,ny-4) or i in (1,nx-2)
                if seam:
                    mat='canvas'
                else:
                    mat='red' if shop else 'green'
                groups.setdefault(mat,[]).append((m,m+nx+1,m+nx+2,m+1))
        for mat,faces in groups.items():
            ids=sorted({i for f in faces for i in f})
            remap={v:j for j,v in enumerate(ids)}
            b.mesh([verts[i] for i in ids],[tuple(remap[i] for i in f) for f in faces],mat,
                   tint=(1,.772,.466) if mat=='canvas' else (1.04,.95,.86),uvs=[uv[i] for i in ids],smooth=True)
        # Two-sided applique follows the actual billow of the wool.
        def stitching(u,v,side):
            xx,yy,zz=cloth(.413+u*depth/width,.5+v)
            return xx,yy+side*.0052,zz
        for side in (-1,1):
            for radius,thickness,cx,cy in ((.286,.013,0,0),(.254,.007,0,0),
                                           (.096,.018,0,-.083),(.096,.018,-.078,.053),
                                           (.096,.018,.078,.053)):
                loop=[]
                for j in range(73):
                    a=tau*j/72
                    for rr in (radius-thickness,radius):
                        loop.append(stitching(cx+cos(a)*rr,cy+sin(a)*rr,side))
                faces=[(i,i+1,i+3,i+2)[::side] for i in range(0,144,2)]
                b.mesh(loop,faces,'canvas',tint=(1.13,.867,.543),smooth=True)

def flags():
    for j,(x,y,h,merchants) in enumerate((
        (-5.75,208.4,6.5,0),(5.405,208.4,6.53,0),(-5.75,194.8,6,0),(5.63,194.8,6.03,0),
        (-5.81,-260.1,5.93,0),(5.65,-260.1,5.94,0),(-7.9,146.1,5.35,0),(-26.61,140.3,5.2,0),
        (-7.14,36.51,5.39,1),(5.41,16.55,5.2,1),(8.34,58.39,4.92,1),(-25.16,35.72,5.23,1),
        (-6.11,91.66,5.01,1),(-6.03,-175.8,5.13,1))):
        b=Batch()
        banner(b,(0,0,.01),h,681+j,merchants)
        b.finish('Wind flag  •  '+str(j+1),FLAGS,(x,y,.004))

def tools():
    model=life.Workshop(21)
    b=model.b
    # A potter's lunch is still on the table.
    model.trestle((0,0,.0),w=1.72,d=.841,h=.742,finish='timber')
    model.chair((-.51,-.699,0),rot=.254)
    model.chair((1.12,.079,0),rot=pi/2-.27)
    model.pottery((.61,.18,.752),.319,.097,-.469)
    model.pottery((.225,-.22,.753),.127,.066,-1.342,'cup','ceramic')
    model.board_knife((-.157,.047,.762),-.108,True)
    model.bread((-.589,.174,.829),.273,.153,.124,.469)
    for i in range(9):
        b.ball((.3+.12*sin(i*2.1),.17*cos(i*.93)-.012,.765),(.012,.008,.007),'bread',n=5,rings=3)
    model.willow((.592,-.297,.016),.184,.254)
    lunch=b.data('Lunch  •  Jug, knife and a heel of bread')
    for x,y,a in ((5.411,-3.96,-1.48),(10.63,58.384,.142),(26.33,35.33,-1.75),(-28.67,54.4,1.7)):
        instance(lunch,'A meal  •  Left out',BREAK,(x,y,.012),a)
    m=life.Workshop(592)
    b=m.b
    # A rinsing tub and a hand-hammered washboard; sagging wet linen over a rail.
    m.cask((0,0,.016),.599,.426,opened=True,handle=True)
    b.cyl((0,0,.318),(0,0,.494),.356,'water',n=26)
    with b.transform((.129,.05,.525),(.32,.2,.71)):
        b.box((0,0,.15),(.359,.064,.782),'wood',bevel=.013)
        for j in range(19):
            b.box((0,-.043,-.147+.025*j),(.318,.032,.011),'brass')
        for k in (-1,1):
            b.box((.164*k,-.023,.16),(.044,.086,.741),'oak',bevel=.007)
    m.willow((-.693,.143,0),.253,.25,rot=.4)
    m.textiles((-.698,.14,.211),.425,.338,.133,'canvas',.32)
    m.coil((.471,-.257,0),.136)
    m.pottery((.499,.236,.014),.326,.119,.162,'jug','pottery')
    bucket=b.data('Laundry  •  Rinsing tub')
    for x,y,a in ((18.42,-25.52,1.38),(19.03,-40.454,1.225),(-28.637,-15.57,1.193),(-27.75,77.11,1.823)):
        instance(bucket,'Laundry tub',BREAK,(x,y,.012),a)
    m=life.Workshop(232)
    b=m.b
    # Loose poles, broom, chopping block, axe and offcuts.
    b.cyl((0,0,0),(0,0,.512),.279,'bark',n=15,r2=.241)
    b.cyl((0,0,.511),(0,0,.532),.212,'oak',n=15)
    b.beam((-.134,0,.59),(.246,.041,1.314),.043,.038,'wood',bevel=.009)
    b.box((-.046,0,.623),(.241,.056,.138),'steel',rot=(0,.435,0),bevel=.009,tint=.62)
    for i in range(5):
        u=.412+i*.046
        b.beam((u,-.21,.053),(u+.121,-.183,.11+i*.021),.059,.024,'oak',tint=.76)
    m.cask((-.663,.16,.008),.823,.29,wood='timber')
    block=b.data('Repair  •  Splitting oak')
    for x,y,a in ((23.11,-30.775,-1.39),(5.67,12.43,1.52),(-29.55,185.166,1.631),(-27.64,-169,1.29)):
        instance(block,'Firewood  •  Cutting block',BREAK,(x,y,.007),a)
    for k,x,y,a in (('cart',-7.78,-9.1,.41),('wagon',17.57,193.12,-1.46),('cart',11.23,-263.42,2.37),
                    ('crates',12.81,196.87,1.142),('barrels',15.112,196.39,.124),('baskets',18.762,-45.21,-1.574),
                    ('barrels',22.93,-44.75,-1.24),('firewood',18.16,-5.73,1.519),('jars',17.81,-23.16,-1.43),
                    ('baskets',-29.22,-3.54,.21),('barrels',-25.74,-19.2,.61),('crates',-8.17,66.54,.18)):
        prop(k,x,y,a,z=.006,col=BREAK)
    # A waiting bay beside the wall, for supplies and post coaches.
    for x,y,rot in ((25.21,209.25,-.032),(31,209.02,-.08),(38,207.52,-.017),(-32.44,210.16,.09),(-42.09,209.99,-.032)):
        prop('wagon' if x>0 else 'cart',x,y,pi+rot,z=-.018,col=BREAK,tint=.78)
        prop('crates' if x<0 else 'barrels',x+1.74,y+1.94,rot+.36,z=-.019,col=BREAK,tint=.792)
    for j in range(2):
        b=Batch()
        for k in range(14):
            x=k*2.154
            b.box((x,0,.551),(.144,.145,1.213),'timber',bevel=.008)
            if k:
                for h in (.468,1.01):
                    b.beam((x-2.16,0,h),(x,0,h),.083,.115,'wood')
        b.finish('Post coach  •  Hitching rail',BREAK,((17 if j else -62),213,-.024),-.03)

def street_lights(plan):
    rng=Random(415)
    for h in plan['lots']:
        if h['l']!=2 or h['k']=='house' and h['z']!='Coppersmiths': continue
        x,y,a,w,d,f,kind,ward,l,seed=(h[k] for k in 'xyawdfkzls')
        spec=House(seed,w,d,f,kind,l)
        doors=[op for op in spec.apertures(0,0,w,0,spec.level[1]) if op.use in ('cart','door')]
        if not doors: continue
        if kind in ('shop','inn','workshop','dryloft'):
            op=doors[0]
            px,py=offset(h,op.x,1.131)
            point_light('Hearth  •  Doorway',rng.uniform(54,119),(1,.431,.142),(px,py,1.914),.23,LIGHTS)
        if ward in ('Coppersmiths','Salt quay'):
            op=doors[0]
            p=op.x+(op.w/2+.324)*(1 if kind=='shop' or op.x<.1 else -1)
            px,py=offset(h,p,-.736)
            point_light('Tallow  •  Door iron',rng.uniform(11,24),(1,.483,.165),(px,py,2.418),.121,LIGHTS)
    # Simple public post lights on the two main arterial roads.
    b=Batch()
    b.cyl((0,0,.02),(0,0,.49),.229,'stone',n=8,r2=.177)
    b.cyl((0,0,.36),(0,0,2.78),.102,'timber',n=8,r2=.071)
    for z in (.48,.641,2.51,2.715):b.cyl((0,0,z),(0,0,z+.066),.107,'iron',n=10)
    lantern(b,0,0,2.76,.91)
    data=b.data('Post lamp  •  Oil and brass')
    for i,(x,y) in enumerate(((5.174,11.78),(5.176,70),(-5.761,-43.4),(-6.21,-96),(5.38,-106.4),(5.672,135.21),
                               (-27.74,147.73),(-25.1,-29.61),(-26.21,76.47),(5.59,-232.1),(-7.78,-197.67),(-7.75,110.91))):
        instance(data,'Lamplight  •  Street corner',LIGHTS,(x,y,.012),.618*i)
    for y in (-44.78,-27.61,-7.426):
        point_light('Oil  •  Passage',13,(1,.452,.147),(18.534,y,2.288),.16,LIGHTS)

def puddle(b,x,y,w,d,rot,rng):
    level=(.014-.00167*x*x if -5.2<x<4.82 else .006)+rng.uniform(-.006,.006)
    ring=[]
    for i in range(38):
        a=tau*i/38
        v=(.91+.083*sin(3*a)+.073*sin(5*a)+rng.uniform(-.114,.113))
        u=w*cos(a)*v
        q=d*sin(a)*v
        ring.append((x+cos(rot)*u-sin(rot)*q,y+sin(rot)*u+cos(rot)*q,level))
    b.face(ring,'puddle')

def ground_litter():
    rng=Random(654)
    R=rng.uniform
    puddles=Batch()
    for i in range(185):
        x=R(-4.872,4.451)
        y=R(-68,200)
        if rng.random()<.16: x=R(-9.23,-5.61)
        if abs(x)<.43 and rng.random()<.4:continue
        puddle(puddles,x,y,R(.048,.361),R(.193,1.422),R(-.33,.32),rng)
    for x,y,w,d in ((-.69,-6.05,.54,1.88),(1.23,-4.03,.37,1.11),(-3.76,3.41,.62,1.63),
                    (-2.14,14.33,.39,.77),(4.03,20.469,.42,1.37),(20.416,-39.02,1.01,.64),
                    (20.144,-43.413,.537,1.269),(-27.137,-3.111,.674,1.42),
                    (9.769,24.13,1.43,.401),(6.27,23.07,.226,.86),(-2.6,172.23,.713,2.43)):
        puddle(puddles,x,y,w,d,R(-.48,.58),rng)
    puddles.finish('Rain  •  Low pools in the cart tracks',MARKS)
    def floor(x,y):
        if -5.22<x<4.84:
            return .019-.00171*x*x+.0058*sin(x*1.7+y*.56)+.0043*sin(y*1.13-x*2.2)
        return .015 if x>4.84 else .009
    for num,(lo,hi) in enumerate(((-61,-12),(-12,16),(16,45),(45,72),(130,176),(176,212))):
        b=Batch()
        for q in range(118):
            x0=rng.choice((-29.196,-24.61,-9.417,-5.036,4.671,5.192,6.443,R(-4.2,3.98)))
            if 16<=lo<63 and q%3==0: x0=R(7.5,22.5)
            if lo<0 and q%4==0: x0=rng.choice((18.641,22.935))
            y0=R(lo,hi)
            for j in range(rng.randint(3,14)):
                x,y=rng.gauss(x0,.419),rng.gauss(y0,.859)
                if -24<x<-10: continue
                z=floor(x,y)
                a=R(0,tau)
                leaf=rng.random()
                if leaf<.354:
                    length=R(.045,.19)
                    tint=rng.choice(((.49,.393,.26),(.773,.63,.427),(.44,.213,.091),(1.31,.988,.459)))
                    botany.foliate(b,(x,y,z+.002),a,R(.06,.29),length,.247*length,.019,'straw',tint)
                elif leaf<.687:
                    u=R(.011,.055)
                    b.ball((x,y,z-.009),(u,u*R(.41,1.47),u*R(.26,.647)),rng.choice(('stone','granite','dirt','oak')),n=5,rings=3,tint=R(.39,.956),rot=a)
                else:
                    length=R(.073,.377)
                    b.beam((x,y,z),(x+length*cos(a),y+length*sin(a),z+.006),.0072,.005,'straw',tint=R(.432,1.26))
        b.finish('Street corners  •  Chaff and gravel '+str(num),MARKS)

def build(plan):
    flags()
    tools()
    street_lights(plan)
    ground_litter()
