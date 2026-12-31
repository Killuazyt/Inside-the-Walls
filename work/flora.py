"""Scatter live vegetation on the surveyed ground, avoiding buildings and roads."""
import bpy
import numpy as np
from math import tau, pi, sin, cos, atan2, hypot
from random import Random
from functools import lru_cache
from shapely import Polygon, Point, STRtree, get_parts, unary_union
from kit import Batch,instance,group
import botany,arbor
from district import offset
import valley
from canal import channel,PIERS,BRIDGE_WIDTH
import yards

GARDENS='06  |  Courtyards  ·  庭院'
SHADE='06  |  Limes and elms  ·  椴树与榆树'
HERBS='06  |  Wild herbs  ·  石缝野草'
RIVER='06  |  River plants  ·  岸边草木'
TREES=[
    (-26.15,-9.82,7.6),(-25.92,27.46,8.6),(-26.25,50.22,6.2),(-27.02,106.32,10.4),
    (-26.69,128.64,5.5),(-26.83,184.4,7.8),(-26.44,197.6,5.25),(-26.64,-38.8,9.9),
    (-27.28,-107.12,6.46),(-26.248,-164.84,8.51),(-27.431,-199.03,7.3),
    (-6.99,17.97,7.26),(-7.69,51.22,7.76),(-6.65,106.41,7.84),(-7.28,133.66,6.11),
    (-7.47,189.55,7.62),(-7.18,-11.5,6.67),(-7.19,-39.1,8.04),(-6.88,-76.33,5.81),
    (-6.99,-129.74,7.92),(-6.86,-165.34,7.13),(-6.16,-217.61,9.05),
    (9.55,46.81,9.55),(23.167,30.73,8.51),(16.86,51.73,6.81),(23.77,58.98,7.72),
    (5.63,95.82,7.5),(5.69,146.65,6.7),(5.39,187.89,7.24),
    (22.68,-16.65,5.3),(21.71,-59.84,5.42),
    (33.78,197.0,10.07),(19.43,203.1,8.59),(-38.57,198.5,9.46),(-54.3,204.1,11.38),
    (-47.4,-197.6,7.49),(-53.58,-246.74,9.58),(12.09,-261.82,8.89),(-28.33,-256.58,7.5)]
def planter(b,x,y,r,index):
    with b.transform((x,y,0),index*.71):
        count=12
        b.cyl((0,0,-.11),(0,0,.058),r,'soil',n=count)
        for j in range(count):
            a=tau*(j+.5)/count
            b.box((r*cos(a),r*sin(a),.054),(.167,2*r*sin(pi/count)-.012,.187),'stone',rot=a,bevel=.015,tint=.83+.24*cos(j*2.31+index))
        if index%4!=0:
            for i in range(3):
                a=tau*i/3.
                b.cyl((.48*cos(a),.48*sin(a),.01),(.42*cos(a),.42*sin(a),1.15),.041,'timber',n=6)
                b.rope([(.429*cos(a),.429*sin(a),.944),(.223*cos(a+.28),.223*sin(a+.28),.79),(-.16*cos(a),-.15*sin(a),.784)],.013,'rope')

def grow(plan):
    rng=Random(371)
    R=rng.uniform
    b=Batch()
    for i,(x,y,h) in enumerate(TREES):
        species='willow' if i in (3,7,10,18,20,21) else 'oak' if i in (5,13,22,24,31,32,33,34,35) else 'elm'
        data=arbor.tree(i%(3 if species=='elm' else 2),species,2)
        scale=h/data['height']
        ob=instance(data,species.title()+'  •  Quayside',SHADE,(x,y,-.012),R(0,tau),(scale*R(.87,1.16),scale*R(.833,1.13),scale))
        ob.color=(R(.823,1.15),R(.79,1.13),R(.8,1.19),1)
        planter(b,x,y,R(.57,.92),i)
        for j in range(5):
            a=j*tau/5
            instance(botany.meadow((i+j)%8),'Ribwort  •  Tree pit',HERBS,(x+cos(a)*.48,y+sin(a)*.48,.059),R(0,tau),R(.83,1.44))
    b.finish('Tree wells  •  Setts and props',SHADE)
    for i,(x,y,height) in enumerate(plan['trees']):
        s=height/8.92
        ob=instance(arbor.tree(i%4,('oak','elm')[i%2],1),'Orchard tree',GARDENS,(x,y,-.1),R(0,tau),(s*R(.72,1.12),s*R(.72,1.12),s))
        ob.color=(R(.78,1.31),R(.77,1.15),R(.74,1.18),1)
    for i,(x,y,h) in enumerate(plan['shrubs']):
        instance(botany.coppice(i%3,False),'Hazel',GARDENS,(x,y,-.04),R(0,tau),h*.7)

def meadow(x,y,z,rng,scale,collection):
    ob=instance(botany.meadow(rng.randrange(8)),'Herbs  •  Wall crevice',collection,(x,y,z),rng.uniform(0,tau),scale)
    ob.color=(rng.uniform(.74,1.13),rng.uniform(.71,1.166),rng.uniform(.64,1.11),1)
    return ob

def scatter_herbs(plan):
    rng=Random(6913)
    R=rng.uniform
    for h in plan['lots']:
        if h['z'] not in ('East quay','Salt quay','Cornmarket','Coppersmiths'): continue
        for j in range(rng.randint(2,5)):
            side=rng.choice((-1,1))
            u=side*(h['w']/2+R(-.63,.19))
            x,y=offset(h,u,R(-.424,-.12))
            meadow(x,y,-.007,rng,R(.53,1.57),HERBS)
        if rng.random()<.44:
            x,y=offset(h,rng.choice((-1,1))*h['w']*.517,h['d']*.72)
            instance(botany.coppice(h['s']%3,h['l']==2),'Elder  •  House edge',GARDENS,(x,y,-.109),R(0,tau),R(.49,1.11))
    for x in (-24,-10):
        face=1 if x==-24 else -1
        for j in range(41):
            y=R(-201,210)
            if min(abs(y-yy) for yy in BRIDGE_WIDTH)<4.6 or any(px==x and abs(y-py)<3.2 for px,py,k in PIERS):
                continue
            if rng.random()<.4:
                instance(botany.ivy(j%5),'Ivy  •  Ashlar joints',RIVER,(x+face*.043,y,.139),-face*pi/2,R(.43,.98))
            for i in range(rng.randint(1,4)):
                meadow(x-face*R(.475,.764),y+R(-.37,.55),.004,rng,R(.42,.997),RIVER)
            if j%3==1:
                for i in range(rng.randint(2,5)):
                    meadow(x+face*R(.027,.231),y+R(-.38,.38),-1.77,rng,R(1.67,2.6),RIVER)
    for x in (-5.3,4.84):
        for j in range(66):
            y=R(-217,219)
            meadow(x,y,.019,rng,R(.29,.713),HERBS)
    for y in (-267,214):
        for side in (-1,1):
            for j in range(14):
                x=side*R(9.26,48.6)
                if y>0 and -26<x<-8: continue
                instance(botany.coppice(j%4,True),'Viburnum  •  Wall walk',SHADE,(x,y+R(-1.9,1.9),-.073),R(0,tau),R(.571,1.4))

def yards_and_sheds(plan):
    rng=Random(590)
    R=rng.uniform
    footprint=[]
    for h in plan['lots']:
        w=h['w']*.5
        d=h['d']
        footprint.append(Polygon([offset(h,u,v) for u,v in ((-w,0),(w,0),(w,d),(-w,d))]))
    index=STRtree(footprint)
    presets={(key,n):yards.asset(key,n) for n in (0,1) for key in ('shed','hay','pen','rack')}
    trees=STRtree([Point(x,y) for x,y,h in plan['trees']])
    placed=0
    for outline in plan['yards']:
        yard=Polygon(outline)
        if yard.area<129: continue
        ids=index.query(yard)
        cuts=[footprint[i].buffer(.85,quad_segs=1) for i in ids]
        cuts.extend(Point(*plan['trees'][i][:2]).buffer(1.23,quad_segs=2) for i in trees.query(yard))
        residual=yard.buffer(-.32).difference(unary_union(cuts))
        for region in get_parts(residual):
            if region.area<21 or region.geom_type!='Polygon': continue
            fitted=region.buffer(-1.435)
            if fitted.is_empty: continue
            for patch in get_parts(fitted):
                if patch.area<.53: continue
                p=patch.representative_point()
                a,b,c,*_=patch.minimum_rotated_rectangle.exterior.coords
                if hypot(b[0]-a[0],b[1]-a[1])<hypot(c[0]-b[0],c[1]-b[1]): a,b=b,c
                angle=atan2(b[1]-a[1],b[0]-a[0])+rng.randrange(2)*pi
                key=rng.choice(('shed','hay','pen','rack','hay','shed'))
                scale=min(1.11,max(.63,.686+patch.area/80))
                if patch.area<2: key='rack'
                ob=instance(presets[key,rng.randrange(2)],'Back court  •  '+key,GARDENS,(p.x,p.y,-.016),angle,scale)
                ob.color=(R(.79,1.08),R(.72,1.04),R(.69,1.03),1)
                placed+=1
                if placed>307: break
            if placed>307: break
        if placed>307: break
    print('Outbuildings',placed,flush=True)

def rural():
    rng=Random(880)
    R=rng.uniform
    for i,(x,y,z,h) in enumerate(valley.TREES+valley.HEDGES):
        if h<5.35:
            ob=instance(botany.coppice(i%4,False),'Hazel hedge',valley.FIELD,(x,y,z-.31),R(0,tau),h/2.4)
        else:
            ob=instance(arbor.tree(i%3,'oak',1),'Fruit tree',valley.FIELD,(x,y,z-.47),R(0,tau),h/8.65)
        ob.color=(R(.72,1.23),R(.68,1.16),R(.67,1.03),1)
    candidates=[]
    for j in range(237):
        cx=R(-1692,1683)
        cy=R(-1539,1605)
        n=rng.randint(5,22)
        for i in range(n):
            x,y=rng.gauss(cx,32.76),rng.gauss(cy,26.79)
            if hypot(x,min(0,y-30))<354 and y<268: continue
            if abs(y-235)<17:continue
            mid,span=channel(y)
            if y>230 and (abs(x-mid)<span+3 or abs(x-float(valley.road(y,True)))<8.7): continue
            if y<-248 and abs(x-float(valley.road(y,False)))<11: continue
            candidates.append((x,y))
    for y in np.arange(280,1005,13):
        mid,span=channel(y)
        side=rng.choice((-1,1))
        u=mid+side*R(span+4,span+15)
        if abs(u-float(valley.road(y,True)))>7.91: candidates.append((u,y))
    positions=np.asarray(candidates)
    zvalues=valley.terrain(positions[:,0],positions[:,1])
    for i,((x,y),z) in enumerate(zip(positions,zvalues)):
        distant=hypot(x,y)>642
        if abs(y-235)<19: continue
        conifer=rng.random()<(.648 if distant else .272) and (distant or abs(x)>220)
        if conifer:
            mesh=botany.grove(i%5,True)
        elif distant or abs(x)>150:
            mesh=arbor.tree(i%4,'oak',0)
        else:
            mesh=arbor.tree(i%3,'willow' if y>250 and abs(x+17)<48 else 'oak',1)
        s=R(.62,1.48) if not distant else R(.737,2.06)
        ob=instance(mesh,'Spruce' if conifer else 'Alder',valley.WOOD,(x,y,z-(2.23 if distant else .56)),R(0,tau),(s,s*R(.79,1.24),s*R(.86,1.14)))
        ob.color=(R(.74,1.25),R(.653,1.08),R(.71,1.2),1)
    for i,(x,y) in enumerate(((-8,285),(10,309),(20,291),(-37,275),(-42,275),(11,283),(-7.3,320),
                    (-12.2,-317),(20.8,-331),(-34.1,-364),(12.33,-387),(21,-417),(-12,-393),
                    (40,-387),(39,-379),(-44,-331),(-19.42,-348))):
        h=R(7.2,12.11)
        species='willow' if i in (0,3,6) else 'elm' if i in (1,5,7,9,14,16) else 'oak'
        data=arbor.tree(i%(3 if species=='elm' else 2),species,2)
        s=h/data['height']
        ob=instance(data,species.title()+'  •  Wayside',valley.FIELD,(x,y,valley.scalar(x,y)-.23),R(0,tau),(s*1.13,s*1.039,s))
        ob.color=(.839,.889,.878,1)
        for k in range(rng.randint(1,4)):
            u,v=x+R(-1.6,2.64),y+R(-2.93,3.78)
            instance(botany.coppice(k%3,False),'Hazel  •  Wayside',valley.FIELD,(u,v,valley.scalar(u,v)-.087),R(0,tau),R(.56,1.42))
    for j in range(338):
        y=R(-423,-303) if j%3 else R(253,315)
        x=float(valley.road(y,y>0))+rng.choice((-1,1))*R(4.76,29.22)
        if y>0 and -24<x<-10:
            continue
        z=valley.scalar(x,y)
        meadow(x,y,z-.017,rng,R(1.13,3.125),valley.FIELD)

def build(plan):
    grow(plan)
    scatter_herbs(plan)
    yards_and_sheds(plan)
    rural()
