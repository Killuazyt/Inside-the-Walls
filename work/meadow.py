"""The outer glacis and the untended banks of the river beyond the sluice."""
from math import sin,cos,tau,hypot,sqrt
from random import Random
import arbor
import numpy as np
from kit import instance,Batch
from valley import road,WOOD,FIELD
from botany import coppice,grove,meadow
from canal import channel
from husbandry import flint,_survey,sward
from shapely.geometry import Point,box

GATE='07  |  Outer meadow  ·  城郊草甸'

def pasture(kind,seed):
    return sward(kind,seed,False)

def patches():
    rng=Random(27002)
    R=rng.uniform
    sites=[]
    for field in (0,1):
        # Shore-side verge of the cart road, clear of the central ruts.
        north=field==1
        for y in np.arange(261 if north else -534,429 if north else -297,5.11):
            center=float(road(y,north))
            sidewidth=95 if north else 172
            for x in np.arange(-sidewidth,sidewidth,4.89):
                a,b=x+R(-1.42,1.42),y+R(-1.65,1.65)
                if abs(a-center)<7.366: continue
                if north:
                    bank,width=channel(b)
                    if abs(a-bank)<width+3.25:continue
                dist=hypot(a,-398-b)
                edge=hypot((a-center)/sidewidth,(b-289)/136 if north else (b+366)/171)
                distribution=1-min(1,max(0,(edge-.374)/.649))
                contour=.16*sin(.19*b+.058*a)+.167*cos(.041*b-.148*a)
                if rng.random()>(.421 if north else .847)*max(.06,distribution+contour):continue
                if dist<69 and abs(a)<78:
                    kind=1 if rng.random()<.338 else 0
                else:
                    kind=2 if rng.random()<.432 else 1
                sites.append((a,b,kind))
        for i in range(108):
            y=R(261,365) if north else R(-429,-304)
            x=float(road(y,north))+rng.choice((-1,1))*R(4.82,7.26)
            if north and -24.3<x<-10: continue
            sites.append((x,y,-1))
    gis=_survey['Shiganshina']
    ground=gis.z
    bridge=box(-29.1,274.7,-5.22,277.3)
    for i,(x,y,k) in enumerate(sites):
        a=R(0,tau)
        s=R(.78,1.17)
        h=R(.76,1.27)
        width=R(.79,1.86) if k<0 else None
        tone=(R(.734,1.065),R(.772,1.094),R(.74,1.1),1)
        point=Point(x,y)
        # Closest exposed side, measured normal to the cart track. Taper the
        # patch near the bend so no blade roots cross either wheel lane.
        slope=(gis.axis(y+.17)-gis.axis(y-.17))/.34
        edge=gis.verge(x,y)/hypot(1.,slope)
        gap=min(edge,gis.lanes.distance(point),bridge.distance(point))
        if y>0:
            bank,w=channel(y)
            gap=min(gap,abs(x-bank)-w-1.4)
        if k<0:
            if gap<width*.382:continue
            pose,level=ground.tile(x,y,a,.411)
            ob=instance(meadow(i%8),'Dock and nettle  •  Verge',GATE,(x,y,level-.013),pose,width)
        else:
            s=min(s,(gap-.071)/5.11)
            if s<.337:continue
            pose,level=ground.tile(x,y,a,3.609*s)
            ob=instance(pasture(k,i%3),'Wind grass  •  Sward',GATE,(x,y,level-.009),pose,(s,s,h))
        ground.seat(ob)
        ob.color=tone

def thickets():
    gis=_survey['Shiganshina']
    rng=Random(26125)
    R=rng.uniform
    accumulated=[]
    for i in range(114):
        theta=R(0,tau)
        distance=R(414,1388)
        x0=distance*cos(theta)
        y0=distance*sin(theta)
        if abs(y0-235)<48:continue
        for j in range(rng.randint(8,33)):
            x=rng.gauss(x0,22.1)
            y=rng.gauss(y0,17.4)
            if abs(y-235)<14 or (-470<y<440 and -200<x<170): continue
            if hypot(x,min(0,y-30))<352 and y<260: continue
            bank,span=channel(y)
            if y>245 and (abs(x-bank)<span+6 or abs(x-float(road(y,True)))<14):continue
            if y<-280 and abs(x-float(road(y,False)))<12:continue
            accumulated.append((x,y))
    arr=np.asarray(accumulated)
    zs=gis.z.heights(arr[:,0],arr[:,1])
    for i,(x,y) in enumerate(accumulated):
        s=R(.85,1.73)
        data=grove(i%5,True) if i%4<2 else arbor.tree(i%3,'elm',0)
        tree=instance(data,'Thicket  •  Ridge',WOOD,(x,y,zs[i]-.74),R(0,tau),(s,s*R(.76,1.26),s*R(.83,1.17)))
        tree.color=(R(.639,.994),R(.622,.88),R(.553,1.116),1)
    # Place actual willow thickets at the end of the quay.
    for i in range(96):
        y=R(257,368)
        mid,width=channel(y)
        s=rng.choice((-1,1))
        x=mid+s*(width+R(1.13,4.8))
        z=gis.z(x,y)
        if abs(y-276.)<2.3:continue
        instance(coppice(i%3,i%3==0),'Willow  •  River bend',FIELD,(x,y,z-.387),R(0,tau),R(.673,1.334))
    for i in range(81):
        x=R(-101,102)
        y=R(-343,-298)
        if abs(x-float(road(y,False)))<6.1:continue
        z=gis.z(x,y)
        instance(coppice(i%3,i%3==0),'Blackthorn  •  Glacis',GATE,(x,y,z-.197),R(0,tau),R(.429,1.47))

def walls_of_fields():
    gis=_survey['Shiganshina']
    rng=Random(1152)
    scour=Random(86997)
    R=rng.uniform
    b=Batch()
    for side in (-1,1):
        for i in range(85):
            # Frost-heaved talus lies in drifts below the outer curtain.
            # There is no regular dry-stone field edge on this side.
            if i%9==0:
                centre=scour.uniform(18.62,163.1)
                offset=scour.uniform(7.26,22.74)
            x=side*max(13.1,centre+scour.gauss(0,4.68))
            y=30.-sqrt(320.**2-x*x)-max(5.81,offset+scour.gauss(0,3.2))+R(-.3,.3)
            if rng.random()<.05: continue
            z=gis.z(x,y)
            s=scour.uniform(.262,.761) if i%9 else scour.uniform(.942,1.496)
            flint(b,rng,(x,y,z-.016),s*R(.41,1.14),s*R(.684,1.08),s*R(.116,.637),
                  rng.choice(('moss','granite','rubble')))
    b.finish('Talus  •  Glacis',GATE)
    # Pedestrian footbridge beyond the reserve and a dry-stone rowing quay.
    y=276.
    b=Batch()
    for x in (-25.3,-22.4,-11.6,-8.65):
        for side in (-1,1):
            b.cyl((x,side*1.046,-2.82),(x,side*1.046,.466),.198,'timber',n=9,r2=.153)
            b.beam((x,side*1.046,.075),(x,side*1.046,1.32),.124,.122,'timber')
    for side in (-1,1):
        for height in (.154,.776,1.24):
            b.beam((-27.92,side*1.08,height),(-6.12,side*1.08,height),.129,.176,'timber')
        for u in (-1,1):
            b.beam((-17+5.26*u,side*1.068,-1.718),(-17+1.36*u,side*1.068,.233),.21,.258,'wood')
    for i in range(74):
        b.box((-27.792+.294*i,0,.268),(.285,2.4,.106),'wood',bevel=.009,tint=R(.71,1.126))
    for x in (-27.92,-6.07):
        for j in range(3):
            b.box((x+(j+.47)*.29*(-1 if x<-20 else 1),0,.074-.126*j),(.367,2.39,.294),'granite',bevel=.014)
    b.finish('Footbridge  •  Beyond the gate',FIELD,(0,y,0))

def build():
    patches()
    thickets()
    walls_of_fields()
