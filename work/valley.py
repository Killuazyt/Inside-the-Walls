"""Continuous land beyond the abutments. Rolling fields, drainage and cart tracks."""
from math import pi, sin, cos, hypot, atan2, tau, sqrt
from random import Random
import numpy as np
import bpy
from kit import Batch,instance,group
from canal import channel,grid_index,grid_mesh
from materials import Graph,rgb,get

LAND='07  |  Foothills  ·  河谷平原'
FIELD='07  |  Farms  ·  田亩与牧场'
WOOD='07  |  Woodlands  ·  林地'
ROADS='07  |  Roads  ·  驿道'
FARMS=[]
TREES=[]
HEDGES=[]

def saturate(t):
    return np.minimum(np.maximum(t,0),1)

def mixstep(edge0,edge1,value):
    t=saturate((value-edge0)/(edge1-edge0))
    return t*t*(3-2*t)

def valnoise(x,y,s,seed=6):
    u,v=x/s,y/s
    ix,iy=np.floor(u),np.floor(v)
    dx=u-ix
    dy=v-iy
    dx,dy=dx*dx*(3-2*dx),dy*dy*(3-2*dy)
    def hash2(i,j):
        h=np.sin(i*51.3391+j*17.3472+seed*5.1304)*41492.171638
        return 2*(h-np.floor(h))-1
    return (1-dy)*((1-dx)*hash2(ix,iy)+dx*hash2(ix+1,iy))+dy*((1-dx)*hash2(ix,iy+1)+dx*hash2(ix+1,iy+1))

def bank_axis(y):
    t=np.maximum(0,y-286)
    fade=np.minimum(1,t/120.)
    mid=-17-fade*(.145*t+46*np.sin(t/101)+35*np.sin(t/65))
    return mid,7+fade*(4.5+1.8*np.sin(t/72))

def road(y,north):
    if north:
        t=np.maximum(y-255,0)
        return .112*t+np.minimum(t/80,1)*(16*np.sin(t/42)+19*np.sin(t/103))
    t=np.minimum(y+302,0)
    return -.067*t+np.minimum(-t/100,1)*(14*np.sin(t/61)+53*np.sin(t/129))

def terrain(x,y):
    bank,width=bank_axis(y)
    dy=np.minimum(0,y-30)
    dist=np.maximum(np.hypot(x,dy)-320,y-235)
    shell=mixstep(-3,8,dist)
    # Keep both the main wall and the district curtain on surveyed flat ground.
    foundation=mixstep(10,190,dist)*mixstep(9,156,abs(y-235))
    r=np.hypot(x,y)
    mesa=np.maximum(0,r-835)
    roll=valnoise(x,y,189)*11+valnoise(x,y,83,1)*3.9+valnoise(x,y,32,8)*1.56+valnoise(x,y,14,2)*.297
    ridge=valnoise(x,y,598,9)*.56+valnoise(x,y,236,21)*.218+valnoise(x,y,118,92)*.116+valnoise(x,y,42,79)*.054+valnoise(x,y,18,174)*.03
    high=1.-np.abs(ridge)
    flank=(.25+high*.42+valnoise(x,y,578,25)*.28)*np.minimum(1,mesa/2064.)**1.48
    base=8.7+roll+35.*mixstep(424,1524,r)+147*flank
    base*=.37+.63*mixstep(20,258,np.abs(x)+np.maximum(0,np.abs(y)-421.))
    near=abs(x-bank)-width
    flood=mixstep(1.5,127,near) if np.ndim(y)==0 and y>=266 else np.where(y>=266,mixstep(1.5,127,near),1.)
    land=base*foundation*flood
    dry=-.602+shell*.558+land
    # Floodplain and the quay reveal. The town has a separate navigable bed.
    water_near=np.where(y>-238,near,100.)
    water_near=np.where((y>=-238)&(y<=-206)&(x>=-45)&(x<-24),-1,water_near)
    slope=-4.64+3.10*mixstep(-.02,1.1,water_near)+1.51*mixstep(.78,3.96,water_near)
    stream=np.minimum(slope+land,dry)
    z=np.where((y>-238)&(water_near<3.96),stream,dry)
    return np.where((x>-46)&(x<-9.3)&(y>-239)&(y<-205),-4.79,z)

def scalar(x,y):
    return float(terrain(x,y))

def countryside():
    # A finer river floodplain and gate approach, with hill samples progressively
    # farther apart across the watershed.  Each reach is true 3D terrain.
    v=np.unique(np.concatenate([np.linspace(-5700,-2000,54),np.linspace(-2000,-705,64),
             np.linspace(-705,-380,53),np.linspace(-380,-275,68),np.linspace(-275,202,35),
             np.linspace(202,340,65),np.linspace(340,745,66),np.linspace(745,2000,68),
             np.linspace(2000,5700,54)]))
    w=np.unique(np.concatenate([np.linspace(7.01,13,10),np.linspace(13,89,43),np.linspace(89,481,52),
            np.linspace(481,912,41),np.linspace(912,2144,62),np.linspace(2144,5700,59)]))
    u=np.r_[-w[::-1],np.linspace(-7,7,22),w]
    u,v=np.meshgrid(u,v)
    mid,span=bank_axis(v)
    curr=np.sign(u)*np.minimum(abs(u)/7,1)*np.exp(-np.maximum(abs(u)-7,0)/80.)
    x=u-17+(mid+17)*np.exp(-(u/700)**2)+curr*(span-7)
    x=x+.081*np.sin(v*.754+u*.497)*mixstep(10,50,abs(u))
    z=terrain(x,v)
    idx=grid_index(x.shape[1],x.shape[0])
    heights=z[:-1,:-1]
    xx,yy=x[:-1,:-1],v[:-1,:-1]
    # Dry stubble and shade on higher slopes.
    hills=mixstep(38,155,heights)
    greenery=valnoise(xx,yy,159,20)+valnoise(xx,yy,44,12)*.31
    var=np.maximum(.43,(1+.19*valnoise(xx,yy,34,18)+.12*valnoise(xx,yy,13,8))*(1-.42*hills))
    col=np.stack(((.73+greenery*.249-.279*hills)*var,(.89+greenery*.041-.263*hills)*var,
                  (.838-greenery*.089+.48*hills)*var),axis=-1)
    ground=grid_mesh('River valley  •  Uplands and floodplain',LAND,np.stack((x,v,z),axis=-1),idx,np.stack((x,v),axis=-1),'field',tone=col)
    return ground

def cartways():
    import postroad
    postroad.travel(250.39,1365,terrain,lambda y:road(y,True),True,False,329)
    postroad.travel(-264.66,-1442,terrain,lambda y:road(y,False),False,False,713,patrol=True)
    # Shallow radial bank on the broad front so there is never a gap as
    # the cobbled gate floor changes into an unmade country road.
    b=Batch()
    b.box((0,-277,-.363),(10,24,.622),'gravel')
    b.box((0,243,-.293),(10,18,.493),'paving')
    b.finish('Gate thresholds',ROADS)

def fields():
    from husbandry import prepare
    prepare(None,'Shiganshina')

def fences_and_farms():
    from houses import house
    rng=Random(1850)
    R=rng.uniform
    wild=Random(77953)
    b=Batch()
    for north in (True,False):
        offset,direction=(265,1) if north else (-307,-1)
        for side in (-1,1):
            prev=None
            for j in range(68):
                y=offset+direction*j*2.43
                x=float(road(y,north))+side*(5.9+.14*sin(j/8))
                z=scalar(x,y)
                if (north and 35<j<42) or (not north and 11<j<19) or rng.random()<.018:
                    prev=None
                    continue
                top=R(.85,1.23)
                end=(x+R(-.097,.084),y+R(-.092,.072),z+top)
                shade=R(.56,1.3)
                if north:b.cyl((x,y,z-.33),end,.1,'timber',n=7,r2=.068,tint=shade)
                if prev:
                    for height in (.367,.801):
                        p=tuple(prev[k]+(height if k==2 else 0) for k in range(3))
                        q=(x+side*.053,y,z+height+R(-.074,.056))
                        tint=R(.68,.965)
                        if north:b.beam(p,q,.083,.127,'wood',tint=tint)
                if rng.random()<.15:
                    if north:
                        HEDGES.append((x+side*.58,y,z,R(1,3.2)))
                    else:
                        # Scrub has spread well beyond the old approach.
                        v=y+wild.uniform(-6.1,6.3)
                        u=float(road(v,False))+side*wild.uniform(8.66,25.31)
                        HEDGES.append((u,v,scalar(u,v),R(1,3.2)))
                prev=(x+side*.053,y,z)
    b.finish('Field fences  •  Rising road',FIELD)
    cottages=[house(9785+i,9.4,12.6,2 if i%2 else 1,'house' if i%3 else 'workshop',1 if i<2 else 0) for i in range(9)]
    for i,(x,y) in enumerate([(27,325),(57,350),(76,306),(-64,318),(-130,375),(102,475),
                              (257,686),(-477,595),(510,438),(-378,-468),(389,-542),(-611,40),(785,-42),(-180,739)]):
        for k in range(rng.randint(2,5)):
            a=tau*k/5+i*1.39
            px=x+18.8*cos(a)
            py=y+18.8*sin(a)
            cx,r=channel(py)
            if abs(px-cx)<r+9 or abs(px-float(road(py,True)))<14: continue
            scale=(R(.86,1.24),R(.81,1.196),R(.82,1.14))
            h=R(6.7,11.4)
            if py<235:
                # A few old oaks have survived the abandoned settlement.
                # Retain the northern random sequence and leave no plinth,
                # roof, occupied house or cut orchard in the open country.
                u,v=px+wild.uniform(-19,18),py+wild.uniform(-15,19)
                TREES.append((u,v,scalar(u,v),h))
                continue
            z=scalar(px,py)
            direction=a-pi/2.
            data=cottages[(i*3+k)%len(cottages)]
            ob=instance(data,'Steading  •  Farmhouse',FIELD,(px,py,z-.144),direction,scale)
            ob.color=(.811,.766,.712,1)
            b=Batch()
            b.box((0,6.1,-2.4),(9.24,12.2,4.66),'rubble')
            b.finish('Farmhouse  •  Stone plinth',FIELD,(px,py,z),direction,ob.scale)
            TREES.append((px+7,py+4,scalar(px+7,py+4),h))

def build(plan):
    countryside()
    cartways()
    fields()
    fences_and_farms()
