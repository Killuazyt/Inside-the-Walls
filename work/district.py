"""Reconstruction of the occupiable blocks, home life and commerce."""
import bpy
from math import cos, sin, pi, atan2, hypot,tau
from mathutils import Matrix, Vector
from random import Random
from functools import lru_cache
from pathlib import Path
import json

from kit import instance, group, Batch
import houses
import life
from canal import PIERS, WATER_LEVEL
from photography import point_light

PLAN=Path(__file__).resolve().parent/'plan.json'
MARKET='05  |  Corn exchange  ·  集市'
HARBOR='05  |  Lighters and landings  ·  舟船'
CARTS='05  |  Waggons  ·  货车'
HOMES='05  |  Crafts and goods  ·  街铺什物'
LINES='05  |  Washday  ·  晾衣'
WARDS={
    'Salt quay':'04  |  West bank  ·  盐埠',
    'East quay':'04  |  Merchants’ street  ·  商街',
    'Cornmarket':'04  |  Market houses  ·  市集排屋',
    'Coppersmiths':'04  |  Coppersmiths  ·  铜匠巷',
    'Bell ward':'04  |  North east  ·  钟坊',
    'Wheelwrights':'04  |  South east  ·  车匠区',
    'Mill ward':'04  |  North west  ·  磨坊区',
    'Tanners':'04  |  South west  ·  鞣革区'}
plumes=[]
buildings={}
base_cache={}

def offset(h,x=0,y=0):
    c,s=cos(h['a']),sin(h['a'])
    return h['x']+x*c-y*s,h['y']+x*s+y*c

def settle(plan,simple=False):
    rng=Random(9684)
    for i,h in enumerate(plan['lots']):
        x,y,a,w,d,f,kind,ward,level,seed=(h[k] for k in 'xyawdfkzls')
        if simple:
            level=min(level,1)
        # Smooth transitions in detail at the edges of the occupied blocks.
        if level==2 or (ward in ('East quay','Salt quay') and abs(y)<150):
            cache_key=seed
        else:
            base_w=6.9 if w<8.4 else 10.45
            # The remote blocks still have individually built doors, roofs,
            # shutters and chimneys. Limit the number of unique wall meshes.
            cache_key=(level,f,kind if level else ('workshop' if kind=='workshop' else 'house'),base_w,
                       seed%(4 if level==1 else 9))
        if cache_key not in base_cache:
            spec=houses.House(seed,w,d,f,kind,level)
            mesh=spec.build()
            base_cache[cache_key]=(mesh,w,d,spec.shop_type,spec.wood)
        data,w0,d0,goods,wood=base_cache[cache_key]
        z=-.013 if ward in ('East quay','Salt quay','Cornmarket','Coppersmiths') else -.044
        height=rng.uniform(.939,1.084)
        if seed==828358: height=1.
        ob=instance(data,f"{ward}  •  {kind.title()} {i+1:04d}",WARDS[ward],(x,y,z),a,(w/w0,d/d0,height))
        ob.color=(*[rng.uniform(.8,1.046) for j in range(3)],1)
        ob['Storeys']=f
        ob['Frontage (m)']=w
        buildings[seed]=(ob,goods)
        chimney=houses.smoke_points.get(data.name)
        if chimney and (rng.random()<.059 or seed in (734471,754884,808695,654892,818848,342462)):
            px,py,pz=chimney[0]
            sx,sy=offset(h,px*w/w0,py*d/d0)
            plumes.append((sx,sy,z+pz*height))
    print("Dwellings",len(buildings),"unique",len(base_cache),"cooking fires",len(plumes),flush=True)

@lru_cache(None)
def props(kind,seed):
    return life.asset(kind,seed)

def prop(kind,x,y,a=0,seed=0,z=0,scale=1,col=HOMES,tint=1):
    ob=instance(props(kind,seed),kind.title()+'  •  '+str(round(y)),col,(x,y,z),a,scale)
    ob.color=(tint,tint,tint,1)
    return ob

def dress(plan):
    rng=Random(422159)
    R=rng.uniform
    for h in plan['lots']:
        x,y,a,w,d,f,kind,ward,l,seed=(h[k] for k in 'xyawdfkzls')
        site=h['z']
        primary=ward in ('East quay','Salt quay','Cornmarket','Coppersmiths')
        z=.007 if primary else -.024
        if not primary and rng.random()>(.22 if l else .062):
            continue
        if kind=='shop' and primary:
            if rng.random()<.88 or seed in (75779,654892,828451,818848,447208):
                px,py=offset(h,w*.18,-.812)
                goods=buildings[seed][1]
                variant={'bread':0,'cloth':1,'pots':2}.get(goods,1)
                prop('table',px,py,a,variant,z=z,scale=min(1,w/6.8))
        if (primary and (rng.random()<.68 or kind=='inn')) or not primary:
            name=rng.choice(('barrels','crates','jars','firewood','baskets'))
            u=(-1 if kind=='shop' else rng.choice((-1,1)))*max(1.55,w/2-1.04)
            if kind=='shop' and w<7 and u<0: continue
            px,py=offset(h,u,-.977 if name in ('barrels','crates') else -.78)
            prop(name,px,py,a+R(-.12,.12),rng.randrange(3),z=z,scale=R(.80,1.0),tint=R(.77,1.12))
    # A loosened mass of stalls, with a clear route for carts between the
    # fountain, bridge and great hall. Locations are rigging pivots.
    for kind,x,y,a in (
        ('fruit',8.93,21.21,-1.44),('baker',9.66,26.53,-1.56),('cloth',9.12,31.86,-1.70),
        ('fish',-6.68,31.94,1.54),('fruit',17.54,20.85,3.107),('cloth',23.03,20.96,2.91),
        ('baker',21.17,55.81,.04),('fish',12.75,55.93,-.067),('fruit',8.37,51.96,-1.49),
        ('baker',-6.81,164.13,1.49),('cloth',-6.85,171.62,1.62),
        ('fish',-27.01,68.14,1.56),('fruit',8.77,-71.9,-1.66),
        ('baker',-6.9,-115.2,1.55),('fish',-27.44,-190,1.57)):
        prop(kind,x,y,a,z=.008,col=MARKET,tint=R(.79,1.12))
    if hasattr(life.Workshop,'fountain'):
        prop('fountain',18.73,37.87,.14,z=.004,col=MARKET)
    for kind,x,y,a in (
        ('baskets',7.39,18.745,.08),('crates',11.76,23.68,.45),('barrels',-7.31,28.46,-.18),
        ('jars',22.33,53.37,.91),('crates',-7.65,174.82,-.18),('baskets',-6.994,161.39,.66),
        ('crates',5.74,8.5,-.24),('firewood',18.16,-11.7,-1.59),('barrels',18.09,-31.85,-1.44),
        ('jars',23.1,-18.52,1.36),('crates',-27.89,10.37,1.25),('barrels',-26.71,22.18,.88),
        ('crates',-27.76,87.16,.18),('barrels',-27.13,-73.2,.2),('barrels',-28.76,179.7,1.57),
        ('crates',-27.05,167.38,1.39),('baskets',-26.43,158.75,.61),('barrels',-7.98,-22.28,-.61)):
        prop(kind,x,y,a,rng.randrange(3),z=.012,col=MARKET,tint=R(.76,.985))
    for kind,x,y,a in (
        ('wagon',-6.987,7.26,-.072),('cart',4.02,-14.98,.134),
        ('cart',13.12,32.275,3.01),('wagon',24.13,46.82,-2.176),
        ('cart',-26.53,5.58,-2.95),('cart',-26.62,100.82,.12),('wagon',-26.82,159.2,3.03),
        ('cart',-6.91,181.76,-.15),('wagon',4.115,153.43,.067),('cart',5.49,84.55,3.03),
        ('wagon',-6.87,-53.18,.22),('wagon',-27.81,-92.41,.12),('cart',-7.16,-199.57,2.86),
        ('wagon',4.04,-240.76,.084),('cart',-30.51,-240.36,1.65),('cart',-6.852,204.33,-1.168)):
        prop(kind,x,y,a,z=.006,col=CARTS,tint=R(.71,1.085))
    for x,y,kind in PIERS:
        flip=x==-10
        a=pi if flip else 0
        dis=3.918 if kind=='boat' else 4.61
        prop('pier',x,y,a,z=-.008,col=HARBOR,tint=R(.75,1.11))
        prop(kind,x+(-dis if flip else dis),y,a,z=WATER_LEVEL,col=HARBOR,tint=R(.79,1.09))
    for x,y,kind in ((-24,1.4,'boat'),(-24,-122,'barge'),(-24,118,'boat'),(-10,-184,'boat'),(-10,72,'boat'),(-10,200,'barge')):
        flip=x==-10
        a=pi if flip else 0
        d=1.08 if kind=='boat' else 1.735
        prop(kind,x+(-d if flip else d),y,a,z=WATER_LEVEL,col=HARBOR,tint=R(.64,1.14))
    # Wash lines bridge opposed house walls; derive anchors from the surveyed
    # frontages, including corner lots and non-square alleys.
    for y in (-89.1,-74.4,-44.1,-33.7,-24.4,-10.1,-4.19):
        spans=[]
        for h in plan['lots']:
            if h['z'] not in ('East quay','Coppersmiths') or abs(h['y']-y)>h['w']*.5-.19: continue
            if h['z']=='East quay':
                start=offset(h,h['y']-y,h['d']-.29)
            else:
                end=offset(h,h['y']-y,.16)
            spans.append(h['z'])
        if len(set(spans))!=2: continue
        x0,y0=start
        x1,y1=end
        span=hypot(x1-x0,y1-y0)
        a=atan2(y1-y0,x1-x0)
        prop('laundry',(x0+x1)*.5,(y0+y1)*.5,a,rng.randrange(3),z=R(5.07,6.36),scale=(span/8,1,1),col=LINES)

def common_room(plan):
    import inn,hearth
    inn.SURFACE_FLAMES=False
    place=next(h for h in plan['lots'] if h['s']==828358)
    host=buildings[place['s']][0]
    x,y,a,w,d,f,k,zone,l,seed=(place[s] for s in 'xyawdfkzls')
    clearance=houses.House(seed,w,d,f,k,l).level[1]
    room=inn.room(seed,w,d,clearance)
    collection='04  |  Tavern  ·  市集旅店'
    ob=instance(room,'The brass pitcher  •  Taproom',collection)
    ob.parent=host
    for i,(name,coords,energy,color,size) in enumerate(inn.lights):
        light=point_light(name,energy,color,coords,size,collection)
        light.parent=host
        if 'fire' in name.lower() or 'hearth' in name.lower():hearth.flicker(light,i)
    flame=hearth.kindle(2.6625,3.553,.309,(.199,.448,.408),0,collection,8)
    flame.parent=host
    hearth.firebrands(ob,(2.6625,3.553,.344),8,kitchen=True)
    hearth.steam(host,(-.8831,1.2116,.839),(.116,.113,.396))

def build(plan,simple=False):
    settle(plan,simple)
    dress(plan)
    if not simple:common_room(plan)
