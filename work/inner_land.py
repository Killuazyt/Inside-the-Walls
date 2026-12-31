"""Land, open river, stone paving and service lanes for the two inner districts."""
from math import pi,cos,sin,tau,hypot,ceil
from random import Random
import numpy as np
import bpy
from shapely.geometry import Polygon,LineString,box
from shapely import get_parts,union_all,make_valid
from kit import Batch,instance
import streets,botany,arbor
from streets import page,relief,STREETS,DRAINS
from canal import grid_mesh,grid_index
from inner_water import axis,planform
from inner_plan import earthworks,ROSE_POST
from valley import mixstep,valnoise,LAND,FIELD,WOOD,ROADS

def paving(plan):
    s=plan['site']
    sina=s['ring']=='Sina'
    rng=Random(73)
    inside=Polygon(earthworks(s['r']*1000,s['d']*1000,-1.21))
    water=planform(plan)
    base=inside.difference(water)
    if sina:
        from undercroft import CUT
        x0,x1,y0,y1=CUT
        base=base.difference(box(x0,y0,x1,y1))
    b=Batch()
    page(b,base,-.073,'gravel',.858 if sina else .69)
    items=[]
    def strip(x0,x1,y0,y1,key,step):
        relief(x0,x1,y0,y1,key,step)
        items.append(box(x0,y0,x1,y1))
    roadend=-282 if sina else -246
    left=-36.8 if sina else -32.5
    right=12.4 if sina else 9.6
    for x0,x1,k in ((left,-23.99,'paving'),(-10.01,-5.3,'paving'),(-5.3,4.87,'gravel'),(4.87,right,'paving')):
        for y0,y1 in ((roadend,-163),(-163,-27),(-27,25)):
            strip(x0,x1,y0,y1,k,.137 if y0< -163 and not sina else .117)
    if sina:
        # A promenade runs from the canal through to the second line of arcades.
        strip(right,87.66,-146.33,-64.33,'paving',.158)
        strip(right,32,-229,-146.33,'paving',.174)
        strip(-61.71,left,-224.3,-170.35,'paving',.167)
    else:
        strip(right,28.52,-116.11,-76.39,'gravel',.09)
        strip(-45,left,-112.8,-71.6,'paving',.153)
        strip(-10.01,-5.3,-511,-355,'paving',.221)
        strip(-5.3,4.87,-511,-355,'gravel',.18)
        strip(4.87,8.11,-511,-355,'paving',.21)
        strip(-196,-24,-398,-381.12,'paving',.203)
        strip(-194.97,-24,-425.94,-410,'paving',.21)
        strip(89,158,-459,-401,'gravel',.23)
        strip(107,140,-504,-459,'paving',.21)
    surface=base.difference(union_all(items))
    page(b,surface,-.031,'paving',.962 if sina else .783)
    b.finish('Stone paving  •  Alleys and carriageways',STREETS)
    b=Batch()
    for i,pts in enumerate(plan['courts']):
        if i and i%126==0:
            b.finish('Lanes  •  '+str(i),STREETS)
            b=Batch()
        key=rng.choices(('dirt','mud','gravel','paving'),(15,5,15,65) if sina else (34,13,35,18))[0]
        poly=Polygon(pts)
        if not poly.is_valid:poly=make_valid(poly)
        page(b,poly,rng.uniform(-.023,-.016),key,rng.uniform(.736,1))
    if b.verts:b.finish('Alleys  •  District',STREETS)
    b=Batch()
    for pts in plan['far_greens']:
        outline=Polygon(pts)
        page(b,outline if outline.is_valid else make_valid(outline),-.008,'grass',rng.uniform(.713,1.14))
    for i,pts in enumerate(plan['greens']):
        if sina and i==0:continue
        page(b,Polygon(pts),-.013,'grass',rng.uniform(.685,1.046))
    b.finish('Soft court  •  Grass verges and gardens',STREETS)
    # Stone drainage. Relief at the edges is built into paved beds below.
    kerbs=Batch()
    for x in (-5.314,4.857):
        w=.249
        n=round((22-roadend)/.976)
        pitch=(22-roadend)/n
        for j in range(n):
            y=roadend+(j+.5)*pitch
            cut=min(abs(y-q) for q in plan['crossings'])<5.9
            if y>-22:continue
            dz=-.025 if cut else .023
            kerbs.box((x+rng.uniform(-.017,.016),y,dz-.067),(w,pitch-.013,.133),'granite',tint=rng.uniform(.69,1.19),bevel=.013)
            if cut or j%8!=1:continue
            sx=x+(-.251 if x>0 else .251)
            kerbs.box((sx,y,-.011),(.257,.43,.023),'black')
            for k in range(6):
                kerbs.box((sx,y-.178+k*.072,.002),(.253,.019,.023),'iron',tint=.65)
    kerbs.finish('Drains  •  Rills',DRAINS)

def track(y,end):
    out=np.maximum(0,end-y)
    north=np.maximum(y,0)
    return np.minimum(out/150,1)*(out*.08+29*np.sin(out/129)+21*np.sin(out/75))+np.minimum(north/130,1)*(.06*north+21*np.sin(north/95)+8*np.sin(north/43))

def terrain(x,y,site):
    r,d=site['r']*1000,site['d']*1000
    dist=np.maximum(y,np.hypot(x,np.minimum(y+d,0))-r)
    fade=mixstep(13,240,dist)*mixstep(14,130,abs(y))
    boundary=np.hypot(x,y+d)
    shelter=mixstep(390,3256,boundary-r)
    noise=valnoise(x,y,674,37)+.61*valnoise(x,y,312,78)+.35*valnoise(x,y,138,62)+.146*valnoise(x,y,55,813)
    rolling=14+8.67*valnoise(x,y,179,419)+4*valnoise(x,y,58,451)
    mid,width=axis(y)
    bank=abs(x-mid)-width
    away=np.where(y>12,mixstep(3.,148,bank),1.)
    hills=fade*away*(rolling+shelter*(131-78*abs(noise)*.738+56*valnoise(x,y,584,81)))
    ground=-.67+.514*mixstep(0,15,dist)+hills
    shore=-r-d+(85 if site['ring']=='Sina' else 77)
    depth=np.where(y>shore-3,bank,68)
    basin=-4.76+3.19*mixstep(-.1,.97,depth)+1.416*mixstep(.86,4.9,depth)
    if site['ring']=='Rose':
        below=((y>-413)&(y<-395)&(x>-199)&(x<-20))|((x>-237)&(x<-187)&(y>-428)&(y<-378))
        ground=np.where(below,-4.866,ground)
    return np.where(depth<5.,np.minimum(basin+hills,ground),ground)

def countryside(plan):
    site=plan['site']
    f=lambda x,y: terrain(x,y,site)
    end=plan['end']
    ys=np.unique(np.r_[np.linspace(-6512,end-360,119),np.linspace(end-360,end+40,57),
            np.linspace(end+40,-460,48),np.linspace(-460,-346,37),np.linspace(-346,-52,21),
            np.linspace(-52,152,63),np.linspace(152,734,85),np.linspace(734,5867,117)])
    side=np.unique(np.r_[np.linspace(7.011,14.4,8),np.linspace(14.4,98,29),np.linspace(98,271,42),
            np.linspace(271,961,51),np.linspace(961,1655,43),np.linspace(1655,6258,77)])
    t,y=np.meshgrid(np.r_[-side[::-1],np.linspace(-7,7,8),side],ys)
    mid,w=axis(y)
    bank=np.clip(t/7,-1,1)*np.exp(-np.maximum(abs(t)-7,0)/87.)
    x=t-17+(mid+17)*np.exp(-(t/1820)**2)+bank*(w-7)
    z=f(x,y)
    if site['ring']=='Sina':
        from undercroft import CUT
        x0,x1,y0,y1=CUT
        trench=(x>x0-17)&(x<x1+18)&(y>y0-26)&(y<y1+53)
        z=np.where(trench,-12.,z)
    index=grid_index(x.shape[1],x.shape[0])
    hill=mixstep(32,154,z[:-1,:-1])
    rawnoise=valnoise(x[:-1,:-1],y[:-1,:-1],217,333)*.23
    col=np.stack((.868+rawnoise-.286*hill,.823+.53*rawnoise-.32*hill,.689+hill*.45-rawnoise),axis=2)
    grid_mesh('Watershed  •  River valley',LAND,np.stack((x,y,z),axis=2),index,np.stack((x,y),axis=2),'field',tone=col)
    import postroad
    postroad.travel(24.521,2241,f,lambda y:track(y,end),True,True,397 if site['ring']=='Rose' else 913)
    postroad.travel(end+.48,end-2188,f,lambda y:track(y,end),False,True,863 if site['ring']=='Rose' else 524)
    rng=Random(153)
    R=rng.uniform
    positions=[]
    for k in range(147):
        x0=R(-2178,2211)
        y0=R(end-1249,1159)
        for j in range(rng.randint(10,39)):
            x=rng.gauss(x0,30.6)
            y=rng.gauss(y0,21.4)
            r,d=site['r']*1000,site['d']*1000
            dist=max(y,hypot(x,min(y+d,0))-r)
            if dist<20 or abs(y)<16:continue
            if y>end and y<0 and dist<63:continue
            center,width=axis(y)
            if y>0 and abs(x-center)<width+4:continue
            if abs(x-track(y,end))<8:continue
            positions.append((x,y))
    for i in range(123):
        y=R(37,289)
        cx,w=axis(y)
        x=cx+rng.choice([-1,1])*(w+R(3.1,37.1))
        if abs(x-track(y,end))<6.71:continue
        positions.append((x,y))
    positions=[(x,y) for x,y in positions if not (0<y<186 and -6.6<x<9.8)]
    arr=np.asarray(positions)
    levels=f(arr[:,0],arr[:,1])
    for i,(x,y) in enumerate(positions):
        if abs(x)<89 and (y<159 and y>0 or end-181<y<end):
            mesh=arbor.tree(i%2,'willow' if y>0 else 'oak',1)
        else:mesh=botany.grove(i%5,True) if i%8>4 else arbor.tree(i%4,'oak',0)
        v=R(.762,1.7)
        ob=instance(mesh,'River trees  •  Riparian woodland',WOOD,(x,y,float(levels[i]-.396)),R(0,tau),(v,v*R(.84,1.29),v*R(.77,1.28)))
        ob.color=(R(.617,.937),R(.68,.96),R(.623,1.),1)
    plots(plan)

def plots(plan):
    # The same land supports crop rows, headlands, lanes and trees.
    from husbandry import prepare
    prepare(plan,plan['site']['name'])

def build(plan):
    paving(plan)
    countryside(plan)
