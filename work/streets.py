"""Limestone, setts and compacted gravel. Physical displacement in the near streets."""
from pathlib import Path
from random import Random
from math import pi, sin, cos, atan2, hypot, ceil, tau
from functools import lru_cache
import numpy as np
from PIL import Image
from shapely import Polygon, box, get_parts
from shapely.geometry.polygon import orient
import bpy
from kit import Batch,instance,group
from materials import TEX,MAPS
from canal import BANK, BRIDGE_WIDTH, grid_mesh,grid_index

STREETS='03  |  Street surfaces  ·  石铺巷陌'
DRAINS='03  |  Runnels  ·  排水沟与道沿'
WALL_INTERIOR=Polygon([(-321,235),(-321,30)]+[(321*cos(pi*i/200),30+321*sin(pi*i/200)) for i in range(201,401)]+[(321,235)])
# The northern riverbank remains open through the two arches.
CANAL=Polygon(BANK)
ROAD_SECTIONS=[(-9.98,-5.28,-237.99,251,'paving'),(-5.28,4.83,-265,251,'gravel'),
               (4.83,9,-265,251,'paving'),(-31,-24,-205.99,251,'paving'),
               (-52.5,-45,-238,-206,'gravel'),(-45,-10,-246,-238,'paving'),
               (9,29,14,63,'paving'),(17.32,24.96,-62,14,'gravel'),
               (-10,-5.28,-265,-238,'gravel')]
@lru_cache(maxsize=7)
def disp(key):
    source,_,size,_=MAPS[key]
    with Image.open(TEX/f'{source}_disp_1k.jpg') as img:
        array=np.asarray(img.convert('L'),np.float32)[::-1,:]/255
    return array,size

def relief(x0,x1,y0,y1,mat,spacing):
    array,size=disp(mat)
    nx=max(4,1+ceil((x1-x0)/spacing))
    ny=max(4,1+ceil((y1-y0)/spacing))
    x,y=np.meshgrid(np.linspace(x0,x1,nx),np.linspace(y0,y1,ny))
    # Setts gently undulate and sink into the earth rather than
    # continuing as uninterrupted mathematically straight lines.
    u=x+.048*np.cos(y*.53)+.022*np.sin(x*.91+y*.4)
    v=y+.046*np.cos(x*.65+y*.22)+.061*np.sin(y*.48)
    if mat=='paving':
        u,v=v,-u
    ix=np.round(u*(array.shape[1]/size)).astype(int)%array.shape[1]
    iy=np.round(v*(array.shape[0]/size)).astype(int)%array.shape[0]
    height=(array[iy,ix]-.59)*.045+.002
    broad=.0058*np.sin(x*1.7+y*.56)+.0043*np.sin(y*1.13-x*2.2)
    wear=np.zeros_like(height)
    if (-6<x0<1 or (x0==-8 and x1==8)):
        meander=.36*np.sin(y*.147)+.38*np.sin(y*.069)
        tracks=(-4.15,-2.73,-.637,.764,2.653,4.141) if x0==-8 else (-2.22,-.83,1.12,2.49)
        for k,track in enumerate(tracks):
            phase=k//2*3.1
            offset=meander+.31*np.cos(phase+y*.209)
            rut=.132+.041*np.cos(y*.57+phase+x)+.008*np.cos(.91*y+3.2*x)
            softness=.52+.31*np.sin(y*.284+phase)+.17*np.cos(1.231*y+x)
            wear+=np.exp(-((x-offset-track)/rut)**2)*softness
        height+=.015-(.000612 if x0==-8 else .00173)*x*x-.0223*wear
        wear=np.clip(1.13*wear,0,1)
    elif (9.5<x0<10 and abs(x1-28.52)<.2):
        # Fresh wheel grooves between the forge court, the green freight wagon and the exit.
        for centrewidth,xoff,yoff,curve in ((.747,10.725,-103.83,.45),(.793,15.72,-82.1,1.13)):
            delta=y-yoff
            route=xoff+curve*np.sin(delta*.3247)-.025*delta*delta
            r=np.abs(np.abs(x-route)-centrewidth)
            groove=np.exp(-(r/(.12+.014*np.cos(3.1*y)))**2)
            wear+=np.clip(.976+.051*np.sin(y*.592)-.063*abs(delta),0,1)*groove
        line=-112.028-.065*(x-10)-.413*np.sin(.748*x)
        wear+=np.exp(-((np.abs(y-line)-.758)/.124)**2)*np.clip(1.18-(x-7)*.073,0,.73)
        wear=np.clip(wear,0,1)
        height+=.0065-.0132*wear
    elif x0<=-23.98 and -41.5<x0 or x0>0 and x1<=12.5 or 16<x0<18 and x1<25:
        # Lighter intermittent handcart depressions along the quay flanks.
        centre=(x0+x1)*.5+.31*np.sin(y*.156)+.416*np.cos(y*.0975)
        groove=np.abs(np.abs(x-centre)-.652)
        wear=np.clip(.441+.282*np.cos(.41*y)+.162*np.cos(.817*y+.58*x),.036,.73)*np.exp(-(groove/.139)**2)
        height+=(.008 if x0>0 else 0)-.0095*wear
    elif x0>0:
        height+=.008
    z=height+broad
    idx=grid_index(nx,ny)
    vals=(1.-.408*wear[:-1,:-1]).ravel()
    tint=np.stack((vals,vals,vals),axis=1)
    ob=grid_mesh('Paving  •  Relief '+str(round(y0)),STREETS,np.stack((x,y,z),axis=2),idx,np.stack((u,v),axis=2),mat,tone=tint)
    if np.any(wear):
        attr=ob.data.attributes.new('Wheel Wear','FLOAT','POINT')
        attr.data.foreach_set('value',wear.astype(np.float32).ravel())
    return ob

def page(b,polygon,level,key,tint=1):
    if polygon.is_empty: return
    for geom in get_parts(polygon):
        if geom.geom_type!='Polygon' or geom.area<.005: continue
        if geom.interiors:
            from shapely import constrained_delaunay_triangles
            for tri in get_parts(constrained_delaunay_triangles(geom)):
                page(b,tri,level,key,tint)
            continue
        pts=list(orient(geom,sign=1).exterior.coords)[:-1]
        b.face([(x,y,level) for x,y in pts],key,tint=tint,uv=pts)

def paving(plan,detail=True):
    rng=Random(708)
    b=Batch()
    base=WALL_INTERIOR.difference(CANAL)
    page(b,base,-.075,'gravel',.67)
    inside=base
    for xa,xb,ya,yb,material in ROAD_SECTIONS:
        inside=inside.difference(box(xa,ya,xb,yb))
        cuts={ya,yb}
        for yy in (-215,-74,-16,24,63,89,134,186,226):
            if ya+.24<yy<yb-.24: cuts.add(yy)
        points=sorted(cuts)
        for lo,hi in zip(points,points[1:]):
            centre=(lo+hi)/2
            if detail and (-74<centre<63 or 134<centre<226):
                step=.083 if -16<centre<63 or 134<centre<186 else .126
                if xa<=-30 or xa>=12: step*=1.23
                relief(xa,xb,lo,hi,material,step)
            else:
                relief(xa,xb,lo,hi,material,.35 if detail else .45)
    page(b,inside,-.022,'paving',.848)
    # The alleys end at narrow soil courtyards instead of a single paved floor.
    for i,outline in enumerate(plan['yards']):
        key=rng.choices(('dirt','mud','grass','gravel','paving'),(40,24,13,17,6))[0]
        page(b,Polygon(outline),-.007-rng.uniform(0,.008),key,rng.uniform(.7,1.16))
    b.finish('Survey  •  Yards and lesser lanes',STREETS)

def verges():
    rng=Random(166)
    R=rng.uniform
    # Separate storm gutters interrupt the roadway where it meets the raised paths.
    for i,x in enumerate((-5.27,4.84)):
        for low,high in ((-264,-174),(-174,-79),(-79,0),(0,84),(84,153),(153,222),(222,251)):
            b=Batch()
            important=low in (-79,0,153)
            n=round((high-low)/.73)
            joints=[low]+[low+j*(high-low)/n+R(-.129,.129) for j in range(1,n)]+[high]
            for y,q in zip(joints,joints[1:]):
                center=.5*(y+q)
                gap=q-y
                r=.01 if important else 0
                z=.036+R(-.006,.006)
                b.box((x+(.19 if i else -.19),center,z-.064),(.263,gap-.008,.136),rng.choice(('stone','granite','stone')),bevel=r,tint=R(.66,1.11))
                b.box((x+(-.132 if i else .132),center,-.047),(.163,gap-.008,.102),'granite',bevel=r,tint=R(.77,1.23))
                if important and rng.random()<.043:
                    b.box((x,center,.012),(.333,.54,.04),'black')
                    for j in range(10):
                        b.box((x,center+(j-4.5)*.053,.035),(.334,.032,.027),'iron',bevel=.005)
                    for j in (-1,1):
                        b.box((x+j*.182,center,.048),(.038,.601,.03),'rust')
            b.finish('Gutter  •  Wheel road',DRAINS)
    # Stone threshold courses along the southern and northern landings.
    b=Batch()
    for x,a,y,length in ((-27.3,0,-244.84,36),(-51.2,pi/2,-221.8,30),(-30.13,pi/2,0,378),(6.915,pi/2,-20,407)):
        n=round(length/1.25)
        with b.transform((x,y,0),a):
            for i in range(n):
                u=(i+.5-n*.5)*length/n
                b.box((u,0,-.046),(length/n-.018,.46,.111),'stone',tint=R(.71,1.03))
    b.finish('Apron  •  Threshold bands',DRAINS)

def build(plan,detail=True):
    paving(plan,detail)
    verges()
