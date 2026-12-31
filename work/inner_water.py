"""Continuously modelled canal, open tributary, and the arsenal branch in Trost."""
from math import sin,cos,tau,pi,ceil,hypot,atan2
from random import Random
from functools import lru_cache
import bpy
import numpy as np
from shapely.geometry import Polygon,box
from shapely import union_all
import bmesh
from kit import Batch,instance
from inner_plan import ROSE_BRANCH,ROSE_WEST
from canal import (RIVER,QUAY,BRIDGES,arch_bridge,drawbridge,railing,grid_index,
                   grid_mesh,WATER_LEVEL)
from district import prop,HARBOR

def axis(y):
    u=np.maximum(y-51.,0)
    gate=np.minimum(u/120.,1.)
    return -17-gate*(.223*u+36*np.sin(u/46.)+25*np.sin(u/72)),7+gate*(4.28+2.82*np.sin(u/59))

def crossing(y,sina):
    if sina:return 9.75 if y in (-117,-376,-696,-923,-1261) else 7.87
    if y in (-157,-644,-917):return 4.4
    return 8.21 if y in (-67,-336,-451) else 6.1

def piers(plan):
    sina=plan['site']['ring']=='Sina'
    starts=[(-24,-89,'boat'),(-10,-41,'barge'),(-10,-92,'boat'),(-24,-145,'barge'),
           (-10,-208,'boat'),(-24,-224,'boat'),(-24,-298,'barge'),(-10,-352,'barge')] if sina else [
          (-10,-42,'barge'),(-24,-92,'barge'),(-10,-124,'boat'),(-24,-141,'boat'),(-10,-179,'barge'),
          (-24,-193,'barge'),(-24,-268,'boat'),(-10,-311,'barge'),(-24,-371,'barge'),(-10,-396,'boat'),
          (-24,-432,'boat'),(-10,-477,'barge'),(-10,-528,'boat')]
    rng=Random(69083)
    q=-415 if sina else -581
    while q>=plan['shore']+14:
        if min(abs(q-y) for y in plan['crossings'])>16:
            starts.append((rng.choice([-24,-10]),q,rng.choice(['boat','barge'])))
        q-=rng.randint(39,63)
    return starts

def planform(plan):
    region=box(-24,plan['shore'],-10,56)
    if plan['site']['ring']=='Rose':
        region=region.union(Polygon(ROSE_BRANCH))
    return region

def interval(lo,hi,step):
    return np.linspace(lo,hi,max(1,round((hi-lo)/step))+1)

def fluid(plan,ports):
    points=[]
    quads=[]
    rim={}
    def panel(xx,yy):
        ny,nx=xx.shape
        coords=np.column_stack((xx.ravel(),yy.ravel()))
        vertex_ids=np.arange(sum(len(p) for p in points),sum(len(p) for p in points)+len(coords),dtype=np.int32)
        points.append(coords)
        quads.append(vertex_ids[grid_index(nx,ny)])
        m=vertex_ids.reshape(ny,nx)
        border=np.r_[m[0,:-1],m[:-1,-1],m[-1,:0:-1],m[:0:-1,0]]
        # Paired cell edges are welded after panel assembly.
        for a,b in zip(border,np.roll(border,-1)):rim[(int(a),int(b))]=1
    rows=np.unique(np.concatenate([interval(plan['shore'],-544,.965),interval(-544,-410,.41),
         interval(-410,-398,.25),interval(-398,-360,.38),interval(-360,-257,.57),
         interval(-257,29,.224),interval(29,170,.847),interval(170,2960,5.35)]))
    centre,width=axis(rows)
    xx=centre[:,None]+np.linspace(-1,1,59)*(width[:,None]+.034)
    yy=np.repeat(rows[:,None],59,axis=1)
    panel(xx,yy)
    if plan['site']['ring']=='Rose':
        span=interval(-410,-398,.25)
        panel(*np.meshgrid(interval(-195,-24.034,.291),span))
        wide=np.r_[interval(-420,-410,.25)[:-1],span,interval(-398,-386,.25)[1:]]
        panel(*np.meshgrid(interval(-228,-195,.367),wide))
    positions,remap=np.unique(np.concatenate(points).round(6),axis=0,return_inverse=True)
    remap=remap.ravel().astype(np.int32)
    faces=remap[np.concatenate(quads)]
    live=set()
    for a,b in rim:
        u,v=remap[a],remap[b]
        if (v,u) in live: live.remove((v,u))
        else: live.add((u,v))
    edge=dict(live)
    assert len(edge)==len(live)
    path=[min(edge)]
    while len(path)<len(live):path.append(edge[path[-1]])
    assert edge[path[-1]]==path[0] and len(path)==len(set(path))
    border=np.asarray(path,dtype=np.int32)
    x,y=positions.T
    h=.017*np.sin(3.1*x+4.16*y+.85*np.sin(x*2.2+y*.47))+.009*np.cos(-5.8*x+3.54*y+np.cos(y*2.24))
    h+=.007*np.sin(5.9*x+8.8*y+.56*np.cos(x*2))+.008*np.sin(1.86*x-3.6*y)
    for px,py,_ in ports:
        dist=np.hypot(x-px,y-py-.42)
        h+=.016*np.sin(11.4*dist)*np.exp(-.476*dist)
    top=np.column_stack((x,y,h+WATER_LEVEL))
    foot=top[border].copy()
    foot[:,2]=-4.517
    ids=np.arange(len(top),len(top)+len(border),dtype=np.int32)
    sides=np.column_stack((np.roll(border,-1),border,ids,np.roll(ids,-1)))
    combined=np.concatenate((top,foot))
    indices=np.concatenate((faces,sides))
    ob=grid_mesh('Canal  •  Current and locks',RIVER,combined,indices,combined[:,:2],'water')
    # On a concave shore the cap follows all the quay turns, including the
    # inside corners of the west docks. Normals face out of the water.
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    cap=bm.faces.new([bm.verts[i] for i in reversed(ids)])
    cap.normal_update()
    assert cap.normal.z<-.99
    assert all(e.is_manifold for e in bm.edges)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    print('River, closed hull',len(top),'wave samples',flush=True)
    bed=Batch()
    bed.box((-17,(plan['shore']+58)/2,-4.174),(14.08,58.54-plan['shore'],.282),'granite',tint=(.653,.815,.69))
    if plan['site']['ring']=='Rose':
        bed.box((-109.5,-404,-4.168),(171.5,12.78,.286),'stone',tint=(.468,.545,.439))
        bed.box((-211.5,-403,-4.144),(33,34,.27),'moss',tint=.63)
    bed.finish('Silt and cobbles  •  Channel bed',RIVER)

@lru_cache(None)
def parapet(style,variant):
    length=(11.52,7,6.1)[style]
    return railing(length,413+variant,False,style),length

def edge_run(x0,y0,x1,y1,cutouts=()):
    dx,dy=x1-x0,y1-y0
    length=hypot(dx,dy)
    ax,ay=dx/length,dy/length
    heading=atan2(-ax,ay)
    sections=[0.,length]
    for start,finish,*_ in cutouts: sections.extend((max(0,min(length,start)),max(0,min(length,finish))))
    divisions=sorted(set(sections))
    for k,(lo,hi) in enumerate(zip(divisions,divisions[1:])):
        mid=(lo+hi)*.5
        mode=next((m for a,b,m in cutouts if a<=mid<=b),0)
        if mode<0 or hi-lo<.005:continue
        n=max(1,round((hi-lo)/(11.52 if mode==0 else 7.56)))
        size=(hi-lo)/n
        for i in range(n):
            pos=lo+size*(i+.5)
            data,span=parapet(mode,(i+2*k+round(y0+x0))%5)
            ob=instance(data,'Mooring  •  Canal',QUAY,(x0+ax*pos,y0+ay*pos,0),heading,(1,size/span,1))
            ob.color=(.956,.922,.919,1)

def masonry(plan,ports):
    north=39.84
    end=plan['shore']
    sina=plan['site']['ring']=='Sina'
    for side in (-24,-10):
        intervals=[(-19.95,23.8,2)]
        if not sina and side==-24:
            intervals.append((-410,-398,-1))
        for y in plan['crossings']:
            w=crossing(y,sina)
            intervals.append((y-.5*w-.762,y+.5*w+.762,2))
        for x,y,kind in ports:
            if x==side:intervals.append((y-3.26,y+3.26,1))
        if side==-24:
            edge_run(side,end,side,north,[(a-end,b-end,m) for a,b,m in intervals])
        else:
            edge_run(side,north,side,end,[(north-b,north-a,m) for a,b,m in intervals])
    edge_run(-10,end,-24,end)
    if not sina:
        # Direction follows the inside of the quay, normal toward water.
        for yy,lo,hi in ((-398,-195,-24),(-410,-24,-195)):
            cuts=[]
            for x in ROSE_WEST:
                d=abs(lo-x)
                cuts.append((d-4.12,d+4.12,2))
            for x,p,kind in WEST_MOORINGS:
                if p!=yy:continue
                d=abs(lo-x)
                cuts.append((d-3.64,d+3.64,1))
            edge_run(lo,yy,hi,yy,cuts)
        edge_run(-195,-386,-195,-398)
        edge_run(-195,-420,-228,-420)
        edge_run(-228,-420,-228,-386)
        edge_run(-228,-386,-195,-386)
        edge_run(-195,-410,-195,-420)

WEST_MOORINGS=[(-46,-398,'barge'),(-63,-410,'boat'),(-136,-398,'boat'),(-114,-410,'barge'),(-183,-398,'barge')]
def berths(plan,ports):
    rng=Random(8831)
    def place(x,y,angle,k):
        disp=3.927 if k=='boat' else 4.613
        prop('pier',x,y,angle,z=-.004,col=HARBOR,tint=rng.uniform(.745,1.083))
        prop(k,x+cos(angle)*disp,y+sin(angle)*disp,angle,z=WATER_LEVEL,col=HARBOR,tint=rng.uniform(.699,1.1))
    for x,y,k in ports:place(x,y,pi if x==-10 else 0,k)
    if plan['site']['ring']=='Rose':
        for x,y,k in WEST_MOORINGS: place(x,y,-pi/2 if y==-398 else pi/2,k)

def spans(plan):
    sina=plan['site']['ring']=='Sina'
    source={}
    for i,y in enumerate(plan['crossings']):
        width=crossing(y,sina)
        idx=2 if width>8.16 else 1 if width>6.94 else 0
        k=idx,width
        if k not in source:
            ob=drawbridge(y,width) if width<5 else arch_bridge(y,width,idx)
            source[k]=ob.data
        else: ob=instance(source[k],'Bridge  •  Crossing',BRIDGES,(-17,y,0))
        ob.name=f'Bridge  •  {i+1:02d}  ·  {y} m'
        if sina: ob.color=(1.294,1.219,1.118,1)
    if not sina:
        for j,x in enumerate(ROSE_WEST):
            ob=arch_bridge(-404,6.26,j+1)
            ob.location.x=x
            ob.rotation_euler.z=pi/2
            ob.scale.x=6/7
            ob.name='Powder dock  •  Draw and carriage bridge '+str(j+1)

def build(plan):
    ports=piers(plan)
    fluid(plan,ports)
    masonry(plan,ports)
    berths(plan,ports)
    spans(plan)

