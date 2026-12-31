"""Place stone and timber townhouses on the survey; share meshes across courtyards."""
from random import Random
from math import sin,cos,hypot,pi,tau
from functools import lru_cache
from mathutils import Vector
import numpy as np
import bpy
import civic, houses, sina_arch, arbor
from kit import instance,Batch
from botany import linden,grove,coppice,meadow,ivy
from district import offset
from photography import point_light
from materials import get

COLS={
    'Foundry':'04  |  Foundry Square  ·  铁匠铺',
    'Parade':'04  |  Arsenal Street  ·  军工街',
    'Quartermaster':'04  |  Customs Street  ·  关税街',
    'Powder quay':'04  |  Powder Quay  ·  军港',
    'Ordnance':'04  |  Garrison Street  ·  驻屯街',
    'Masons':'04  |  West wards  ·  石匠街区',
    'Braziers':'04  |  East wards  ·  铜器街区',
    'Sculptors':'04  |  West wards  ·  石雕坊',
    'Palatine':'04  |  East wards  ·  东街区',
    'Piazza':'04  |  Piazza  ·  拱廊广场',
    'Prefecture':'04  |  Prefecture  ·  总督府',
    'Exchange':'04  |  Exchange  ·  交易街',
    'Boulevard':'04  |  Boulevard  ·  大道',
    'Terrace':'04  |  Terrace  ·  西岸台街',
    'Crown':'04  |  Royal houses  ·  王都',
    'Embassy':'04  |  Ambassadors  ·  使节街',
    'Loggia':'04  |  Portico  ·  画廊街'
}
TREES='06  |  Urban trees  ·  庭园与行道树'
GARDENS='06  |  Gardens  ·  树篱与林地'
PLAZAS='06  |  Garden fixtures  ·  中庭'
FIRE='09  |  Hearths  ·  灯火'
CACHE={}

def commission(h,sina):
    w,d,f,k,seed,quality=(h[s] for s in 'wdfksl')
    if quality>0:
        job=seed
    else:
        # Cast facades of similar proportions on a common structural bay.
        classification=(w<14.23) if sina else (w<10.376)
        if quality==-1:
            job=(sina,classification,f,k,seed%6)
        else:
            job=(sina,classification,f,k,seed%3,'near')
    if job in CACHE: return CACHE[job]
    lod=max(0,quality)
    goods=None
    if sina:
        data=sina_arch.townhouse(seed,w,d,f,k,lod)
        chimneys=sina_arch.smoke_points.get(data.name,[])
    else:
        house=houses.House(seed,w,d,f,k,lod)
        data=house.build()
        goods=house.shop_type
        chimneys=houses.smoke_points.get(data.name,[])
    CACHE[job]=data,w,d,chimneys,goods
    return CACHE[job]

def populate(plan):
    rng=Random(98332)
    R=rng.uniform
    sina=plan['site']['ring']=='Sina'
    smoke=[]
    goods={}
    for i,h in enumerate(plan['lots']):
        x,y,a,w,d,f,k,z,l,seed=(h[key] for key in 'xyawdfkzls')
        data,w0,d0,outlets,shop=commission(h,sina)
        height=R(.967,1.039) if sina else R(.965,1.065)
        if k=='palace':height=1.
        floor=-.009 if l>0 else -.041
        obj=instance(data,f'{z}  •  {k.title()} {i+1:04d}',COLS[z],(x,y,floor),a,(w/w0,d/d0,height))
        val=R(.846,1.078) if sina else R(.74,1.06)
        obj.color=(val,val*R(.915,1.043),val*R(.869,1.076),1)
        obj['Storeys']=f
        obj['Frontage (m)']=w
        if shop:goods[seed]=shop
        rate=(.133 if l>0 else .049 if not l else .008) if sina else (.181 if l>0 else .088 if not l else .015)
        if outlets and rng.random()<rate:
            u,v,hz=rng.choice(outlets)
            sx,sy=offset(h,u*w/w0,v*d/d0)
            smoke.append((sx,sy,floor+hz*height-.022))
        if l>=2 and k not in ('palace','house','dryloft'):
            if not sina:
                spec=houses.House(seed,w,d,f,k,l)
                doors=[op for op in spec.apertures(0,0,w,0,spec.level[1]) if op.use in ('cart','door')]
                if not doors:continue
                u=doors[0].x
            else:u=0.
            px,py=offset(h,u,1.83 if sina else 1.15)
            point_light('Doorway  •  Firelight',R(51,123),(1,.442,.149),(px,py,2.27 if sina else 1.85),.38,FIRE)
    print('Lots',len(plan['lots']),'frames',len(CACHE),'smoke',len(smoke),flush=True)
    return smoke,goods

def place_tree(x,y,height,seed,level=1,zone=TREES,colour=(.839,.898,.79),z=-.023):
    r=Random(seed*113+1734)
    k=seed%(3 if level==2 else 6)
    species='oak' if seed%5==1 else 'elm'
    tree=arbor.tree(k%3,species,level)
    radius=height/tree['height']
    span=radius*r.uniform(.773,1.03)
    ob=instance(tree,'Tree  •  Street and garden',zone,(x,y,z),r.uniform(0,tau),(span,span*r.uniform(.81,1.04),radius))
    ob.color=(*colour,1)
    return ob

def minor_gardens(plan):
    rng=Random(63435)
    R=rng.uniform
    sina=plan['site']['ring']=='Sina'
    for i,(x,y,h) in enumerate(plan['trees']):
        level=1 if (abs(x)<168 and -544<y<0) else 0
        place_tree(x,y,h,i+197,level)
    for i,pts in enumerate(plan['greens']):
        if sina and i==0:continue
        x0=min(p[0] for p in pts)
        x1=max(p[0] for p in pts)
        y0=min(p[1] for p in pts)
        y1=max(p[1] for p in pts)
        b=Batch()
        xx,yy=(x0+x1)*.5,(y0+y1)*.5
        nx=max(2,int((x1-x0)/9.38))
        ny=max(2,int((y1-y0)/9.38))
        for j in range(nx):
            for k in range(ny):
                u=x0+(x1-x0)*(j+.5)/nx+R(-.9,.9)
                v=y0+(y1-y0)*(k+.5)/ny+R(-.97,.97)
                if abs(u-xx)<6.43 or abs(v-yy)<6.36:continue
                if (j not in (0,nx-1) and k not in (0,ny-1)) and rng.random()<.55:continue
                level=1 if abs(x0)<260 and abs(y0)<253 and rng.random()<.64 else 0
                place_tree(u,v,R(6.76,13.24),rng.randint(1,38),level,GARDENS)
        for j in range(2):
            size=(x1-x0,3.71,.058) if j else (4.21,y1-y0,.077)
            b.box((xx,yy,-.033),size,'gravel',tint=.91)
        b.cyl((xx,yy,-.08),(xx,yy,.014),6.673,'paving',n=16)
        for z,r in ((0,2.19),(.28,1.98),(.54,1.4),(.78,1.18)):
            b.box((xx,yy,z+.14),(r*2,2*r,.27),'stone',tint=.897)
        b.cyl((xx,yy,1.),(xx,yy,6.947),.652,'sandstone',n=8,r2=.32)
        b.ball((xx,yy,7.42),.67,'copper',n=12,rings=8)
        b.finish('Crossing  •  Central pedestal',PLAZAS)
    # Settled gardens acquire ivy and moss that share the front foundations.
    for h in plan['lots']:
        if h['l']<0 or h['k'] in ('palace','bank'): continue
        a,w=h['a'],h['w']
        if rng.random()<(.27 if sina else .48):
            side=rng.choice((-1,1))
            x,y=offset(h,side*(w/2-R(.18,.49)),-.132)
            instance(ivy(rng.randrange(4)),'Ivy  •  Court',TREES,(x,y,-.018),a,R(.334,.812))
        if rng.random()<.61:
            x,y=offset(h,-.5*w+R(.07,.824),-.399)
            instance(meadow(rng.randrange(7)),'Nettles  •  Street',GARDENS,(x,y,-.036),a+R(-.76,.42),R(.51,1.117))
