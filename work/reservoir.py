"""Continuous western channel through the castle lake in Mitras."""
from math import sin,cos,pi,tau,hypot
from random import Random
import numpy as np
import bmesh
from kit import Batch,instance
from canal import grid_index,grid_mesh,RIVER,QUAY,WATER_LEVEL,arch_bridge
from inner_water import edge_run
from royal_plan import wet_area,RIVER_X,BRIDGES,CASTLE
from district import prop,HARBOR
from urban import place_tree,PLAZAS,GARDENS
from inner_dress import lamp
from parterre import bench
from regency import daisies

def surface():
    left=RIVER_X-7
    right=RIVER_X+7
    # Vertices are shared by the channel and both wings of the lake.
    centre_x=np.linspace(left,right,31)
    y=np.unique(np.r_[np.linspace(-1604,-441,297),np.linspace(-441,-190,203),
          np.linspace(-190,-174,56),np.linspace(-174,-26,354),np.linspace(-26,-10,57),
          np.linspace(-10,331,244),np.linspace(331,1604,359)])
    base=np.column_stack([t.ravel() for t in np.meshgrid(centre_x,y)])
    verts=[base]
    quads=[grid_index(len(centre_x),len(y))]
    inside=(y>=-190)&(y<=-10)
    v=y[inside]
    narrow=np.maximum(0,np.abs(v+100)-74)
    for boundary,join,count in ((-391+narrow,left,205),(-198-narrow,right,137)):
        x=np.linspace(boundary,join,count).T if join==left else np.linspace(join,boundary,count).T
        yy=np.repeat(v[:,None],count,axis=1)
        quads.append(grid_index(count,len(v))+sum(len(a) for a in verts))
        verts.append(np.column_stack((x.ravel(),yy.ravel())))
    xy,remap=np.unique(np.concatenate(verts).round(5),axis=0,return_inverse=True)
    faces=remap.ravel()[np.concatenate(quads)]
    x,y=xy.T
    h=.014*np.sin(3.94*x+2.37*y+np.sin(x*.813+y*2.13))+.009*np.sin(x*6.31-y*2.37)
    h+=.007*np.cos(x*2.137+y*1.4+np.sin(y*.83))+.007*np.sin(5.1*x+4.4*y)
    xyz=np.column_stack([x,y,h+WATER_LEVEL])
    ob=grid_mesh('Canal  •  Current in the west lake',RIVER,xyz,faces,xy,'water')
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    exterior=[e for e in bm.edges if e.is_boundary]
    shifted=bmesh.ops.extrude_edge_only(bm,edges=exterior)['geom']
    verts=[v for v in shifted if isinstance(v,bmesh.types.BMVert)]
    for vert in verts:vert.co.z=-4.522
    foot=[e for e in shifted if isinstance(e,bmesh.types.BMEdge) and e.is_boundary]
    bmesh.ops.holes_fill(bm,edges=foot,sides=0)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges)
    assert bm.calc_volume(signed=True)>131300
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    b=Batch()
    b.box((RIVER_X,0,-4.429),(14.04,3213,.253),'mud',tint=.367)
    b.box((-293.71,-100,-4.412),(195.42,180.13,.252),'basalt',tint=.516)
    b.finish('Lake bed  •  Pebble and sand',RIVER)

def gates():
    rng=Random(1828)
    widths={}
    catalog=[]
    for j,yy in enumerate(BRIDGES):
        kind=2 if yy in (-208,12,187,392,-280) else (1 if j%2 else 0)
        if len(catalog)<=5 or not any(t==kind for _,_,t in catalog):
            width=(5.81,7.84,10.01)[kind]
            ob=arch_bridge(yy,width,kind)
            ob.location.x=RIVER_X
            catalog.append((ob.data,width,kind))
        else:
            data,width,t=rng.choice([p for p in catalog if p[2]==kind])
            ob=instance(data,'Kingsway  •  Arched bridge','02  |  Bridges  ·  桥梁',(RIVER_X,yy,0))
        widths[yy]=width
    edges=list(wet_area().exterior.coords)
    for (x0,y0),(x1,y1) in zip(edges,edges[1:]):
        cuts=[]
        if abs(y1-y0)>600:
            y0,y1=[min(929,max(-768,y)) for y in (y0,y1)]
            for yy,w in widths.items():
                if min(y0,y1)<yy<max(y0,y1):
                    t=abs(yy-y0)
                    cuts.append((t-w/2-.512,t+w/2+.512,-1))
        if y0==y1==-190 and x0==-277:
            cuts.append((13,23,-1))
        edge_run(x0,y0,x1,y1,cuts)
    # Paint the stone face under the approach to the fortress.
    b=Batch()
    b.box((-295,-190.412,-2.228),(10.068,.885,4.383),'ashlar')
    b.finish('Castle  •  Abutment',QUAY)

def beds():
    rng=Random(6523)
    R=rng.uniform
    for i in range(39):
        x=-374.19+i*4.22
        if abs(x+295)<6.72 or abs(x-RIVER_X)<9.72:continue
        if i%3==0:
            lamp(x,-191.383,s=.88)
        if i%4==2:
            instance(bench(False),'Esplanade  •  Reading seat',PLAZAS,(x,-193.19,.019),pi)
        for j in range(3):
            ob=instance(daisies((i//7+j)%4),'Flower  •  West bank',GARDENS,(x,-195.72-j*1.37,.006),R(-.07,.122),(1.248,1.17,R(.68,1.163)))
            ob.color=(R(.812,.989),R(.833,1),R(.738,.917),1)
    b=Batch()
    for a,c in ((-376,-301.342),(-288,-280.45),(-259.9,-212.01)):
        b.box(((a+c)*.5,-197.21,-.005),(c-a,4.277,.169),'soil',tint=.69)
        n=round((c-a)/1.031)
        for i in range(n):
            x=a+(i+.5)*(c-a)/n
            for s in (-1,1):
                b.box((x,-197.21+2.238*s,.087),((c-a)/n-.012,.218,.301),'stone',bevel=.023,tint=R(.838,1.061))
    b.finish('Lake  •  Terrace beds',GARDENS)
    for side,x in enumerate((-194.7,-394.68)):
        for j in range(12):
            y=-166.67+12.07*j
            place_tree(x,y,R(9.41,14.736),420+side+j*11,1)
            lamp(x+(-1.46 if not side else 1.53),y+4.47,s=.924)
    for i,(x,y,a) in enumerate(((-352,-178,-.734),(-218,-136,.598),(-365,-28,1.91),(-247,-21,.31),
              (-373,-145,1.73),(-271,66,.15),(-268,143,-.17),(-269,-239,.137))):
        prop('boat' if i%3 else 'barge',x,y,a,seed=i%2,z=WATER_LEVEL,col=HARBOR,tint=.825)

def build():
    surface()
    gates()
    beds()

