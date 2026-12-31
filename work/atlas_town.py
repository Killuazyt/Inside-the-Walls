"""Architectural massing at regional scale. Coordinates within a district remain in metres."""
import json, math
from pathlib import Path
from math import pi,tau,sin,cos,hypot,sqrt,atan2
from random import Random
from functools import lru_cache
import numpy as np
import bpy
from shapely import union_all,make_valid,affinity,get_parts,prepare
from shapely.geometry import Point, LineString, Polygon, box
from streets import page
from kit import Batch,group,instance
from materials import Graph
from atlas_land import (plain,wall_level,matte,river_line,station,INLETS,
                        NORTH_CROSSING,SOURCES,Z_FLOOR,WATER_LEVEL,
                        sample_distances,relief,channel,road_line)
from canal import grid_mesh,grid_index,BRIDGE_WIDTH,PIERS
from valley import mixstep,valnoise
from mathutils.bvhtree import BVHTree
import rings
from inner_plan import earthworks,ROSE_BRANCH,ROSE_WEST
from royal_plan import lake,BRIDGES,WELLS

ROOT=Path(__file__).parent
CENTRE={'name':'Mitras','ring':'Sina','side':'M','x':0,'y':0,'a':0.,'r':.884,'d':0.,'R':0.}
SURVEY={0:'plan',4:'Trost',9:'Stohess',12:'Mitras'}
DISTRICTS=(*rings.sites,CENTRE)
MATS={
    'pale':(.438,.357,.254),'wall':(.346,.269,.188),'red':(.212,.065,.037),
    'burnt':(.139,.047,.033),'slate':(.064,.072,.086),'blue':(.052,.082,.101),
    'white':(.494,.439,.347),'sand':(.308,.241,.161),'terracotta':(.246,.102,.061),
    'wood':(.133,.063,.028),'shrub':(.063,.103,.039),'crown':(.091,.142,.042),
    'fir':(.038,.071,.037),'soil':(.181,.105,.049),'yard':(.235,.171,.104),
    'dab':(.217,.196,.16),'path':(.275,.241,.191),'clipped':(.151,.192,.057),
    'walk':(.299,.267,.232),'cart':(.211,.179,.127),'cask':(.186,.097,.047),
    'rock':(.178,.16,.143),'bronze':(.074,.164,.143),'black':(.028,.026,.018),
    'maize':(.261,.216,.099),'oats':(.247,.217,.108),'rye':(.199,.201,.097),
    'turnip':(.14,.175,.076),'hops':(.128,.162,.072),'orchard':(.111,.154,.065),
    'plough':(.188,.151,.078),'quarry':(.281,.237,.146)}
@lru_cache(None)
def mat(k):
    return plain(k.title(),MATS[k],.58 if k=='bronze' else .83)

@lru_cache(None)
def frontage(kind):
    """One UV cell per bay and storey, on all four sides of a house."""
    m=bpy.data.materials.new('Atlas | '+kind.title()+' • façades')
    m.diffuse_color=(*MATS[kind],1.)
    m.use_nodes=True
    g=Graph(m.node_tree)
    tex=g.node('TexCoord')
    survey=g.node('SeparateXYZ',{0:tex.outputs['UV']}).outputs
    def centred(coord,mid):
        return g.math('ABSOLUTE',g.math('SUBTRACT',g.math('FRACT',coord),mid))
    u=centred(survey[0],.5)
    v=centred(survey[1],.489)
    tint=g.node('Attribute',attribute_name='Patina').outputs['Vector']
    rain=g.noise(g.vmath('MULTIPLY',tex.outputs['Object'],(1.,1.,.326)),.44,3,.65,.17,'Runoff')
    render=g.mul(g.mul(MATS[kind],tint),g.remap(rain,.214,.787,.657,1.229))
    course=g.remap(centred(survey[1],.5),.44,.493,1.,.697)
    render=g.mul(render,course)
    frame=g.math('MULTIPLY',g.remap(u,.20,.223,1.,0.),g.remap(v,.291,.314,1.,0.))
    glass=g.math('MULTIPLY',g.remap(u,.139,.176,1.,0.),g.remap(v,.223,.26,1.,0.))
    stile=g.math('MULTIPLY',g.remap(u,.007,.022,.48,1.),g.remap(v,.013,.029,.59,1.))
    render=g.mix(render,(.112,.081,.048),frame)
    light=g.mix((.016,.021,.024),(.071,.094,.103),g.remap(rain,.38,.703))
    render=g.mix(render,light,g.math('MULTIPLY',glass,stile))
    bs=g.node('BsdfPrincipled',{'Base Color':render,'Roughness':.81})
    g.arrange(g.node('OutputMaterial',{'Surface':bs.outputs[0]}))
    return m

def house_shell(b,w,d,h,inner,kind,tone):
    nx=max(2,round(w/3.14))
    ny=max(2,round(d/3.14))
    nf=max(1,round((h-.566)/(3.61 if inner else 3.04)))
    edge=((-w*.5,0),(w*.5,0),(w*.5,d),(-w*.5,d),(-w*.5,0))
    courses=(0,nx,nx+ny,nx*2+ny,2*(nx+ny))
    verts=[(x,y,z) for z in (-.44,h) for x,y in edge]
    uv=[(u,v) for v in (-.44*nf/h,nf) for u in courses]
    faces=[(j,j+1,j+6,j+5) for j in range(4)]
    faces.extend(((3,2,1,0),(5,6,7,8)))
    b.mesh(verts,faces,frontage(kind),tone,uvs=uv)

def load(i):
    return json.loads((ROOT/(SURVEY.get(i,'Region_%02d'%i)+'.json')).read_text())

def hip(b,w,d,h,rise,k,shade=1,cut=.0):
    # Oriented along Y. The end slopes meet before the ridge on hipped roofs.
    r=w*.5+.161
    v=-.134
    a=d+.134
    z=h-.061
    top=h+rise
    inset=d*cut
    pts=[(-r,v,z),(r,v,z),(r,a,z),(-r,a,z),(0,v+inset,top),(0,a-inset,top)]
    b.mesh(pts,[(0,1,4),(1,2,5,4),(2,3,5),(3,0,4,5),(0,3,2,1)],mat(k),shade)

def block(b,x,y,a,w,d,h,rise,rng,ty='simple',front=True,near=False):
    inner=ty in ('inner','palace')
    grand=ty in ('public','hall','watch','palace')
    tone=rng.uniform(.67,1.166)
    masonry='white' if grand else rng.choice(('white','pale','sand','pale')) if inner else rng.choice(('pale','wall','wall','sand'))
    colour=rng.choice(('red','burnt','terracotta','red','red','slate')) if not inner else rng.choice(('red','burnt','slate','blue','slate'))
    if ty=='palace':colour='slate'
    with b.transform((x,y,0),a):
        house_shell(b,w,d,h,inner,masonry,tone)
        truncation=rng.uniform(.15,.318) if inner else (.107 if rng.random()<.216 else 0)
        if front:
            hip(b,w,d,h,rise,colour,rng.uniform(.56,1.183),truncation)
        else:
            with b.transform((w*.5,d*.5,0),pi/2):
                hip(b,d,w,h,rise,colour,rng.uniform(.56,1.183),truncation)
        if near or rng.random()<.361:
            b.box((w*.183,d*.34,h+rise*.632),(.851,.88,rise*.99+1.48),mat('sand'),tint=tone)
        if near:
            # The door is a recessed dark frontage below a projecting hood.
            nr=max(2,round(w/3.14))
            xx=(.5+int(nr*.5)-nr*.5)*w/nr
            hh=2.984 if inner else 2.41
            b.face([(xx-.777,-.023,0.),(xx+.777,-.023,0.),
                    (xx+.777,-.023,hh),(xx-.777,-.023,hh)],mat('wood'),.68)
            b.box((xx,-.181,hh+.049),(1.825,.398,.172),mat('sand'),tint=tone)
        if ty=='palace':
            b.box((0,d*.499,17.26),(21.34,d+8.4,6.42),mat('white'))
            b.cyl((0,d*.5,19.24),(0,d*.5,24.78),10.55,mat('white'),24)
            dome(b,0,d*.5,24.77,10.92,10.44,'slate')
            b.cyl((0,d*.5,34.79),(0,d*.5,38),1.062,mat('bronze'),10,r2=.157)

def dome(b,x,y,z,r,h,metal):
    for i in range(6):
        p=i*pi/12
        q=(i+1)*pi/12
        b.cyl((x,y,z+h*sin(p)),(x,y,z+h*sin(q)),r*cos(p),mat(metal),20,
              r2=max(.1,r*cos(q)),smooth=True)
    
def crown(b,x,y,z,r,h,k='slate',n=8):
    b.cyl((x,y,z),(x,y,z+h),r,mat(k),n,r2=.084,smooth=False)

def civic(b,datum,rng):
    x,y,a,d,w,kind=datum
    if kind=='minster':
        with b.transform((x,y,0),a-pi/2):
            block(b,0,5.86,0,w*.886,d-6.68,13.,7.24,rng,'public',True,True)
            b.box((0,4.68,13.71),(8.38,8.039,27.82),mat('white'))
            b.box((0,4.68,24.02),(8.924,8.64,.62),mat('slate'))
            b.box((0,4.68,27.94),(9.12,8.94,.74),mat('pale'))
            crown(b,0,4.68,28.31,4.38,10.31,'bronze')
            for u in (-1,1):
                for v in (-1,1):
                    crown(b,u*3.588,4.68+v*3.583,28.31,.64,3.46,'bronze',5)
                b.cyl((0,4.68+u*3.962,20.26),(0,4.68+u*4.185,20.26),1.58,mat('black'),12)
    elif kind=='watch':
        with b.transform((x,y,0),a-pi/2):
            b.cyl((0,d*.5,-.3),(0,d*.5,19),min(w,d)*.423,mat('sand'),8)
            b.cyl((0,d*.5,18.5),(0,d*.5,20),min(w,d)*.471,mat('pale'),8)
            crown(b,0,d*.5,20,w*.501,6.937,'burnt')
    else:
        block(b,x,y,a-pi/2,w,d,11.98 if kind=='guild' else 9.433,5.86,rng,'hall',True,True)
        if kind=='guild':
            with b.transform((x,y,0),a-pi/2):
                b.box((0,4.5,16.21),(5,5,9.11),mat('pale'))
                crown(b,0,4.5,20.76,3.58,5.5,'slate')

_LOBE_FACES=[(0,1+(j+1)%5,1+j) for j in range(5)]+[
    (1,2,6),(2,3,7),(3,4,7),(4,5,7),(5,1,6),(2,7,6),(5,6,7)]

def tree(b,x,y,h,rng,simple=False,pine=False,z=0.):
    # Crowns lean independently of their trunks. Near a gate the two lower
    # lobes and the trunk resolve separately against the light on the road.
    a=(.7381*x+.3719*y)%tau
    c,s=cos(a),sin(a)
    if not simple:
        b.cyl((x,y,z-.59),(x+.013*h*c,y+.013*h*s,z+h*.57),h*.022,
              mat('wood'),4,r2=h*.012)
    if pine:
        for k in range(2 if simple else 3):
            u=k/(1 if simple else 2)
            w=h*(.223-.093*u)
            t0=z+h*(.238+.367*u)
            p=[(x+.056*h*c,y+.056*h*s,z+h*(.722+.278*u))]
            for j in range(5):
                t=a+.483*k+j*tau/5
                f=1.+.191*sin(4.76*t+a)
                p.append((x+w*f*cos(t),y+w*f*sin(t),t0+.059*h*cos(3.5*t)))
            faces=[(0,j+1,(j+1)%5+1) for j in range(5)]
            if simple and k==0:
                p.append((x,y,z-.46))
                faces.extend((6,1+(j+1)%5,1+j) for j in range(5))
            else:faces.append((5,4,3,2,1))
            b.mesh(p,faces,mat('fir'),.851+.226*u+.117*s,smooth=True)
        return
    q=rng.choice(('crown','shrub','crown','fir'))
    r=h*rng.uniform(.272,.398)
    tone=rng.uniform(.664,1.267)
    def lobe(cx,cy,base,top,width,t,shade):
        pts=[(cx,cy,base)]
        for j in range(5):
            u=t+tau*j/5
            w=width*(.938+.197*sin(t+2.47*j))
            pts.append((cx+w*cos(u),cy+w*sin(u),base+(top-base)*(.517+.128*cos(t+2.48*j))))
        dx,dy=width*cos(t),width*sin(t)
        pts.extend([(cx+.395*dx,cy+.395*dy,top),(cx-.435*dx,cy-.435*dy,top-(top-base)*.131)])
        b.mesh(pts,_LOBE_FACES,mat(q),shade,smooth=True)
    if simple:
        lobe(x,y,z-.55,z+h,r,a,tone)
    else:
        lobe(x+.089*r*c,y+.089*r*s,z+.279*h,z+h,.847*r,a,tone)
        for sign in (-1,1):
            t=a+sign*1.742
            lobe(x+r*.571*cos(t),y+r*.571*sin(t),z+h*(.199+.046*sign),
                 z+h*(.731+.101*cos(t)),r*(.529+.098*sin(t)),t,tone*(.872+.145*cos(t)))

def crossing_table(i,plan):
    """Bridge station, clear width, deck rise and total approach length."""
    if i in (4,9):
        from inner_water import crossing
    result=[]
    for j,y in enumerate(BRIDGES if i==12 else plan['crossings']):
        if i==0:w=BRIDGE_WIDTH[y]
        elif i in (4,9):w=crossing(y,i==9)
        elif i==12:
            kind=2 if y in (-208,12,187,392,-280) else (1 if j%2 else 0)
            w=(5.81,7.84,10.01)[kind]
        else:w=7.6 if i>=8 else 6.22
        if i not in SURVEY:
            result.append((y,w,1.22,17.))
        elif w<5.:
            result.append((y,w,.51,19.2))
        else:
            k=(0,1,2)[(-156,42,145).index(y)] if i==0 else (
                kind if i==12 else 2 if w>8.16 else 1 if w>6.94 else 0)
            result.append((y,w,(1.39,1.565,1.69)[k],21.24))
    return result

def bridge(b,x,y,width,lift,length=17):
    # A continuous extruded deck meets each paved approach without a step.
    # Cut each joint vertically so that no daylight shows between voussoirs.
    n=16 if length>=19 else 12
    timber=width<5.
    if abs(length-21.24)<.01:abut=6.873
    elif abs(length-21.24*6/7)<.01:abut=6.873*6/7
    else:abut=length*.5-.603
    def deck(t):
        return .069+lift*(1.-(2*t-1)**2 if timber else sin(pi*t)**2)
    def strip(offset,w,low,high,material,arch=False):
        verts=[]
        faces=[(3,2,1,0)]
        for j in range(n+1):
            a=x+length*(j/n-.5)
            z=deck(j/n)
            depth=lift-.764-2.58*((a-x)/(abut-.208))**2-z if arch else low
            verts.extend([(a,y+offset+s*w*.5,z+dz) for s,dz in
                          ((-1,depth),(1,depth),(1,high),(-1,high))])
            if j:
                for k in range(4):
                    p=4*(j-1)+k
                    q=4*(j-1)+(k+1)%4
                    faces.append((p,q,q+4,p+4))
        faces.append(tuple(range(4*n,4*n+4)))
        b.mesh(verts,faces,mat(material))
    if timber:
        strip(0,width,-.227,0.,'wood')
        for s in (-1,1):
            yy=y+s*width*.467
            strip(yy-y,.181,.909,1.097,'wood')
            for j in range(11):
                xx=x+length*(j/10.-.5)
                b.box((xx,yy,deck(j/10.)+.427),(.206,.206,1.39),mat('wood'))
            for end in (-1,1):
                xx=x+4.27*end
                b.box((xx,yy,.408),(.424,.437,8.79),mat('wood'))
                b.beam((xx,yy,.11),(xx+end*1.88,yy,3.73),.273,.253,mat('cask'))
                b.beam((xx-2.722*end,yy,5.66),(xx+3.64*end,yy,4.03),.321,.363,mat('wood'))
                b.beam((xx-2.58*end,yy,5.51),(x+.287*end,yy,1.568),.094,.094,mat('black'))
        return
    strip(0,width,-.55,0.,'pale',True)
    for s in (-1,1):
        strip(s*(width*.5-.194),.431,-.014,.867,'sand')
        b.box((x+s*abut,y,-2.356),(1.27,width+.18,4.846),mat('wall'))
        if length>19.:
            strip(s*(width*.5-.194),.52,.816,1.063,'pale')
            for end in (-1,1):
                yy=y+end*(width*.5+.182)
                b.cyl((x+s*abut,yy,-3.296),(x+s*abut,yy,1.082),.769,
                      mat('sand'),6,r2=.62)

def garrison(b,rng):
    with b.transform((123.5,-430.5,0)):
        for k in (-1,1):
            block(b,0,26 if k==1 else -38.2,0,62.43,12.2,12.87,5.77,rng,'public',False,True)
            block(b,32*k,-26,0,12.5,52,11.8,4.5,rng,'public',True,True)
            block(b,k*55.56,-60.5,0,11,121,8.12,4.41,rng,'hall',True)
            block(b,0,50 if k==1 else -61,0,105,11,8.68,3.98,rng,'hall',False)
        b.box((0,31.761,16.476),(19.,12.298,8.67),mat('white'))
        b.box((0,31.761,22.131),(11.15,11.82,7.34),mat('pale'))
        b.box((0,31.761,27.323),(7,7,8.543),mat('white'))
        crown(b,0,31.761,31.57,5.63,4.051,'slate',4)
    for x in ROSE_WEST:
        with b.transform((x,-404,0),pi/2):
            bridge(b,0,0,6.26,1.565 if x==ROSE_WEST[0] else 1.69,21.24*6/7)

def island(b,rng):
    with b.transform((-295,-100,0)):
        b.box((0,0,-2.23),(90,68,4.69),mat('rock'))
        for k in (-1,1):
            b.box((0,k*34,3.511),(86,3.145,8.55),mat('sand'))
            b.box((k*45,0,3.47),(3.2,63,8.448),mat('pale'))
            block(b,k*34.82,-27,0,11.27,52.3,8.51,4.25,rng,'public',True,True)
            for m in (-1,1):
                z=12.14 if m<0 else 16.244
                b.cyl((k*42,m*31,-3.22),(k*42,m*31,z),6.725,mat('wall'),16)
                if m>0:crown(b,k*42,m*31,z,7.023,6.22)
        block(b,0,13,0,35.8,18,16.35,7.44,rng,'public',False,True)
        b.box((0,-61,.041),(6.5,58,1.114),mat('pale'))
        b.box((0,-33,5.373),(12.3,7.1,11.34),mat('white'))
        b.box((0,-36,2.01),(5.67,.6,4.53),mat('black'))
        for q in range(4):
            b.box((0,-42-13.45*q,-1.703),(6.75,2.81,4.167),mat('pale'))
    for x,y,r in WELLS:
        b.cyl((x,y,-.103),(x,y,.20),r,mat('black'),28)
        for j in range(24):
            t=j*pi/12
            b.box((x+(r+.121)*cos(t),y+(r+.121)*sin(t),.499),(.411,.264*r,.998),mat('white'),t)
    for x in (-194.7,-394.68):
        for j in range(12):
            tree(b,x,-166.67+12.07*j,rng.uniform(9.41,14.736),rng)
    for a,c in ((-376,-301.342),(-288,-280.45),(-259.9,-212.01)):
        b.box(((a+c)*.5,-197.21,.191),(c-a,4.277,.57),mat('clipped'),tint=.794)
    for k in (-1,1):
        b.box((-295+k*3.025,-162,.987),(.371,54.,.929),mat('pale'))
        for y in (-140.,-155.,-170.,-185.):
            b.box((-295+k*3.025,y,1.188),(.752,.732,1.312),mat('sand'))

def gardens(b,plan):
    """Match the axis, pool lengths and planted parterres in regency.py."""
    rng=Random(48273)
    U=rng.uniform
    page(b,box(-139.,-169.,139.,.01),.083,mat('walk'),.937)
    page(b,box(-8.83,-169.,8.83,.01),.103,mat('path'),1.174)
    for sign in (-1,1):
        x=42.167*sign
        y=-91.
        b.box((x,y,.048),(17.8,91.8,.257),mat('rock'))
        page(b,box(x-8.4,y-45.4,x+8.4,y+45.4),.243,matte('Watershed'))
        for side in (-1,1):
            b.box((x+8.5*side,y,.328),(.613,91.,.58),mat('white'))
            b.box((x,y+45.5*side,.328),(17.593,.613,.58),mat('white'))
            for j in range(8):
                tree(b,x+side*13.132,-147.+j*16.11,U(6.8,9.4),rng,False,True)
                b.box((x+8.5*side,y+(j-3.5)*10.67,.737),(.816,.853,1.063),mat('pale'))
        for j in range(4):
            yc=y+(j-1.5)*21.32
            b.cyl((x,yc,.167),(x,yc,1.911),1.116,mat('bronze'),8,r2=.285)
        for yc in (-57.28,-123.92):
            xx=88.732*sign
            b.box((xx,yc,.082),(46.26,53.46,.297),mat('clipped'),tint=.887)
            for side in (-1,1):
                xc=xx+side*21.63
                b.box((xc,yc,.621),(1.13,50.62,1.032),mat('shrub'))
                b.box((xx,yc+side*25.33,.612),(44.41,1.13,1.011),mat('shrub'))
                for j in range(4):
                    tree(b,xc-side*3.32,yc+(j-1.5)*12.77,U(8.16,13.61),rng)
            b.box((xx,yc,.249),(2.226,38.68,.072),mat('yard'))
            b.box((xx,yc,.258),(38.68,2.226,.072),mat('yard'))
            b.cyl((xx,yc,.254),(xx,yc,.569),10.08,mat('shrub'),20)
            b.cyl((xx,yc,.551),(xx,yc,.59),8.83,mat('clipped'),20)
        for j in range(10):
            if j not in (4,5):
                tree(b,125.68*sign,-155.81+j*14.43,U(10.67,14.01),rng)
        for yc in (45.182,132.64):
            xx=103.*sign
            b.box((xx,yc,.066),(35.01,30.71,.29),mat('clipped'))
            for sx in (-1,1):
                for sy in (-1,1):
                    tree(b,xx+sx*11.39,yc+sy*9.19,U(8.42,12.66),rng)
    for x0,y0,x1,y1 in [(-180.,207.,180.,368.)]+plan['greenplots']:
        cx,cy=(x0+x1)*.5,(y0+y1)*.5
        grand=x1-x0>220.
        lines=[[(x0,y0),(x1,y1)],[(x1,y0),(x0,y1)],[(cx,y0),(cx,y1)],[(x0,cy),(x1,cy)]]
        if grand:
            lines.extend([[(cx-92,y0),(cx-92,y1)],[(cx+92,y0),(cx+92,y1)],
                          [(x0,cy),(cx,y0),(x1,cy),(cx,y1),(x0,cy)]])
        garden=box(x0,y0,x1,y1)
        paths=union_all([LineString(piece).buffer(3.68 if grand else 1.814,join_style=2) for piece in lines])
        lawns=garden.difference(paths).difference(Point(cx,cy).buffer(15. if grand else 6.,quad_segs=6))
        page(b,garden,.129,mat('path'),.866)
        for lawn in get_parts(lawns):
            page(b,lawn,.162,mat('clipped'),U(.741,1.086))
            inner=lawn.buffer(-3.11)
            if inner.area<103.:continue
            for j in range(int(inner.area/(118. if grand else 108.))):
                for attempt in range(12):
                    x,y=U(*inner.bounds[::2]),U(*inner.bounds[1::2])
                    if inner.covers(Point(x,y)):break
                else:continue
                tree(b,x,y,U(7.4,13.9),rng)
        if grand:
            b.cyl((cx,cy,.116),(cx,cy,.764),10.73,mat('pale'),20)
            b.cyl((cx,cy,.741),(cx,cy,.823),9.68,matte('Watershed'),20)
            b.cyl((cx,cy,.768),(cx,cy,5.867),2.68,mat('bronze'),12,r2=.646)
        else:
            b.cyl((cx,cy,.142),(cx,cy,.711),2.69,mat('sand'),10)
            b.cyl((cx,cy,.645),(cx,cy,8.04),.628,mat('white'),8,r2=.224)
    for y in (202.4,371.9):
        for j in range(32):
            x=-182.47+11.768*j
            if abs(x)>12:tree(b,x,y,U(6.1,9.7),rng,False,True)

def castle(detail,loc):
    import court
    obs=court.build(0)
    for ob in obs:
        ob.location=ob.location*.001
        for i in range(3):ob.location[i]+=loc[i]
        ob.scale*=.001

def watercourse(i,plan):
    if i==12:return lake().union(box(-277,-1520,-263,1601))
    shore=plan.get('shore',-238)
    water=box(-24,shore,-10,243 if i==0 else 8)
    if i==0:water=water.union(box(-45,-238,-24,-206))
    if i==4:water=water.union(Polygon(ROSE_BRANCH))
    return water

def datum(i):
    site=DISTRICTS[i]
    bias={0:-235.,12:-93.}.get(i,0.)
    return (*rings.point(site,0,bias*.001),wall_level(site['R'])),site['a']

def lighter(b,x,y,a,barge=False):
    """The two hull sizes and freeboards used in the metre-scale districts."""
    length,w,draft,h=(10.43,1.414,-.321,.719) if barge else (5.62,.736,-.193,.432)
    ts=(-1.,-.73,-.22,.32,.69,.894,1.)
    rim=[]
    for sign in (1,-1):
        for t in ts[::sign]:
            fore,aft=max(0,t),max(0,-t)
            width=w*(1.-.914*fore**3.421-.318*aft**3.39)
            rim.append((sign*width,t*.5*length,h+.31*fore**3+.132*aft**2))
    n=len(rim)
    with b.transform((x,y,WATER_LEVEL*1000),a):
        pts=[(u*.736,v*.938,draft) for u,v,z in rim]+rim
        faces=[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]
        b.mesh(pts,faces,mat('wood'),.779)
        b.face(rim,mat('cask'),.944 if barge else .756)
        if barge:
            b.box((0,-.82,h+.366),(2.03,5.41,.756),mat('sand'))
            b.box((0,-2.743,h+.866),(1.69,1.19,.348),mat('wood'))
            for u in (-.633,.633):b.box((u,2.21,h+.543),(.961,.995,1.12),mat('yard'))
        else:
            for v in (-1.21,0.,1.16):
                b.box((0,v,h+.044),(1.35,.319,.156),mat('sand'),tint=.74)

def port_furniture(b,i,plan,water,spans):
    """Coping follows the actual banks, broken at bridge decks and landings."""
    rng=Random(11881+i)
    ports=[]
    cuts=[]
    axis=-270 if i==12 else -17
    for y,w,_,_ in spans:cuts.append(box(axis-12,y-w*.5-.81,axis+12,y+w*.5+.81))
    if i==0:
        ports=[(x,y,pi if x==-10 else 0,k) for x,y,k in PIERS]
    elif i in (4,9):
        from inner_water import piers,WEST_MOORINGS
        ports=[(x,y,pi if x==-10 else 0,k) for x,y,k in piers(plan)]
        if i==4:
            ports.extend((x,y,-pi/2 if y==-398 else pi/2,k) for x,y,k in WEST_MOORINGS)
            for x in ROSE_WEST:cuts.append(box(x-4.12,-416,x+4.12,-390))
    elif i==12:
        cuts.append(box(-300,-194,-290,-186))
        for j,(x,y,a) in enumerate(((-352,-178,-.734),(-218,-136,.598),(-365,-28,1.91),
                (-247,-21,.31),(-373,-145,1.73),(-271,66,.15),(-268,143,-.17),(-269,-239,.137))):
            lighter(b,x,y,a,j%3==0)
    for x,y,a,k in ports:
        barge=k=='barge'
        off=4.613 if barge else 3.927
        cuts.append(box(x-3.47,y-3.47,x+3.47,y+3.47))
        with b.transform((x,y,0.),a):
            b.box((1.354,0,-.118),(2.823,5.729,.31),mat('wood'))
            for sign in (-1,1):
                b.box((1.362,sign*2.64,.118),(2.97,.198,.372),mat('cask'))
                for u in (.441,2.563):
                    b.box((u,sign*2.39,-1.68),(.288,.277,4.893),mat('wood'),tint=.727)
            b.box((-1.49,1.36,.715),(1.272,1.21,1.378),mat('cask'))
            b.box((-1.248,.093,.527),(1.05,1.064,1.),mat('yard'))
            if barge:
                b.box((-1.49,1.36,1.847),(1.161,1.183,.885),mat('wood'))
        lighter(b,x+cos(a)*off,y+sin(a)*off,a,barge)
    gaps=union_all(cuts)
    hi={0:219.,12:929.}.get(i,-15.)
    clip=box(-405.,-768. if i==12 else -1800.,0.,hi)
    bank=list(water.exterior.coords)
    for start,end in zip(bank,bank[1:]):
        if start[1]==end[1] and (start[1]==water.bounds[3] or i==12 and start[1]==water.bounds[1]):continue
        if math.dist(start,end)<.2:continue
        b.face([(*start,-4.56),(*end,-4.56),(*end,.064),(*start,.064)],mat('sand'))
        edge=LineString((start,end)).intersection(clip).difference(gaps)
        for part in get_parts(edge):
            if part.length<.37:continue
            (x,y),(u,v)=part.coords[0],part.coords[-1]
            run=part.length
            theta=atan2(v-y,u-x)
            with b.transform((x,y,0),theta):
                b.box((run*.5,0,.047),(run,.756,.462),mat('rock'))
                b.box((run*.5,0,.468),(run,.452,.619),mat('sand'),tint=rng.uniform(.84,1.13))
                b.box((run*.5,0,.839),(run,.541,.165),mat('pale'))
                if i not in SURVEY:continue
                bays=max(1,round(run/9.96))
                for j in range(bays+1):
                    u=.33+(run-.66)*j/bays
                    b.box((u,0,.566),(.682,.697,1.275),mat('pale'))
                    if j%4==1 and j!=bays:
                        b.box((u,0,2.026),(.17,.17,2.71),mat('black'))
                        b.box((u,0,3.524),(.47,.48,.637),mat('bronze'))
                        b.box((u,0,3.896),(.61,.61,.134),mat('black'))

def main_street(b,i,plan,spans):
    """The arterial, walking pavements and gutters at the three surveyed gates."""
    shore=plan.get('shore',-238.)
    start,end=plan.get('end',-290.)+14.,220. if i==0 else -15.
    left,right={0:(-31.,9.),4:(-32.5,9.6),9:(-36.8,12.4)}[i]
    intervals=sorted((y-w*.5-1.1,y+w*.5+1.1) for y,w,_,_ in spans)
    # A shallow camber, not a separate flat overlay. At every intersection
    # the carriageway returns to the same height as the bridge landings.
    prev=start
    for lo,hi in [*intervals,(end,end)]:
        if lo-prev<=.7:
            prev=hi
            continue
        pitch=(lo-prev)/max(2,round((lo-prev)/9.1))
        coords=np.linspace(prev,lo,1+round((lo-prev)/pitch))
        for j,(y0,y1) in enumerate(zip(coords,coords[1:])):
            top0=.074 if j==0 else .206
            top1=.074 if j==len(coords)-2 else .206
            for sign,edge in ((-1,-5.296),(1,4.861)):
                xs=(0.,.141,.246,.573,.686,.937,1.)
                for k,(a,c) in enumerate(zip(xs,xs[1:])):
                    def pt(t,y,h):
                        drift=.284*sin(.0481*y)+.187*sin(.092*y+.732*sign)
                        return (-.191+(edge+.191)*t+drift*sin(t*pi),y,.074+(h-.074)*(1.-t*t))
                    vs=[pt(a,y0,top0),pt(c,y0,top0),pt(c,y1,top1),pt(a,y1,top1)]
                    tone=(.827+.059*sin(y0*.217+sign)) if k in (1,3) else .925
                    b.face(vs[::sign],mat('cart' if k==5 else 'path'),tone)
        for x0,x1 in ((-9.98,-5.296),(4.861,right),(left,-24.02)):
            bot=max(prev,(-205.99 if i==0 else shore) if x1<-20 else start)
            if bot>=lo:continue
            # The west bank is interrupted by the arsenal branch in Trost.
            runs=((bot,min(lo,-410.)),(max(bot,-398.),lo)) if i==4 and x1<-20 else ((bot,lo),)
            for y0,y1 in runs:
                if y1-y0<.077:continue
                b.box(((x0+x1)*.5,(y0+y1)*.5,.047),(x1-x0,y1-y0,.314),mat('walk'),tint=.873)
                if x1>-20:
                    x=x0 if x0>0 else x1
                    b.box((x,(y0+y1)*.5,.137),(.289,y1-y0,.226),mat('rock'),tint=.741)
        prev=hi

def civic_gardens(b,i,plan):
    """The cross paths and tree-lined courts of the inner districts."""
    rng=Random(63435)
    for j,points in enumerate(plan['greens']):
        if i==9 and j==0:continue
        x0,y0,x1,y1=Polygon(points).bounds
        w,d=x1-x0,y1-y0
        x,y=(x0+x1)*.5,(y0+y1)*.5
        nx,ny=max(2,int(w/9.38)),max(2,int(d/9.38))
        for u in range(nx):
            for v in range(ny):
                a=x0+w*(u+.5)/nx+rng.uniform(-.9,.9)
                k=y0+d*(v+.5)/ny+rng.uniform(-.97,.97)
                if abs(a-x)<6.43 or abs(k-y)<6.36:continue
                if 0<u<nx-1 and 0<v<ny-1 and rng.random()<.55:continue
                tree(b,a,k,rng.uniform(6.76,13.24),rng)
        b.box((x,y,.116),(w,3.71,.087),mat('walk'))
        b.box((x,y,.123),(4.21,d,.096),mat('walk'))
        b.cyl((x,y,.126),(x,y,.19),6.673,mat('path'),16)
        b.cyl((x,y,.181),(x,y,1.13),2.19,mat('rock'),8,r2=1.26)
        b.cyl((x,y,1.04),(x,y,7.39),.652,mat('sand'),8,r2=.32)

def town(i):
    s=DISTRICTS[i]
    rn=Random(i*9521+12367)
    R=rn.uniform
    plan=load(i)
    r=s['r']*1000
    d=s['d']*1000
    anchor,theta=datum(i)
    col='Atlas | '+s['ring']+' / '+s['name']
    def store(b,label):
        ob=b.finish(s['name']+'  •  '+label,col,anchor,theta,.001)
        ob['Survey']=SURVEY.get(i,f'Region_{i:02d}')
        ob['Town index']=i
        return ob
    water=watercourse(i,plan)
    spans=crossing_table(i,plan)
    if i==12:
        ground=Point(0,93).buffer(889,quad_segs=91)
        castle(0,anchor)
    else:
        ground=Polygon(earthworks(r,d,-1.64))
        if i==0:ground=affinity.translate(ground,0,235)
    b=Batch()
    page(b,ground.difference(water),-.028,mat('dab'),.853 if i<8 else 1.07)
    page(b,water,WATER_LEVEL*1000,matte('Watershed'))
    port_furniture(b,i,plan,water,spans)
    paths=plan.get('paths',[])
    if not paths:
        paths=[([(0,plan.get('end',-290)-3),(0,238 if i==0 else 3)],10.1)]
        paths.extend([([(-43,y),(28,y)],w) for y,w,_,_ in spans])
        if i==4:
            paths.extend([([(x,-422),(x,-383)],6.26) for x in ROSE_WEST])
    roads=union_all([LineString(p).buffer(w*.5,cap_style=2,join_style=2) for p,w in paths])
    if i==12:
        # The coarse plan omits streets under 11.4 m. Preserve the river
        # walks between its surviving radial roads and all bridge landings.
        roads=roads.union(water.buffer(7.45,join_style=2))
    elif i in SURVEY:
        roads=roads.union(water.buffer(5.94,join_style=2))
        main_street(b,i,plan,spans)
    page(b,roads.intersection(ground).difference(water),.069,mat('path'))
    for patch in plan.get('courts',plan.get('yards',[])):
        poly=Polygon(patch)
        page(b,poly if poly.is_valid else make_valid(poly),.045,mat(rn.choice(('yard','rock','dab','clipped'))),R(.634,1.113))
    for name in ('greens','far_greens','greenplots'):
        if name=='greenplots' and i==12:continue
        for j,pts in enumerate(plan.get(name,[])):
            if i==9 and name=='greens' and j==0:continue
            poly=box(*pts) if name=='greenplots' else Polygon(pts)
            page(b,poly if poly.is_valid else make_valid(poly),.118,mat('clipped'),R(.685,1.128))
    store(b,'Court and canals')
    b=Batch()
    for x,y,h in plan.get('trees',[]):tree(b,x,y,h,rn)
    if i in (4,9):civic_gardens(b,i,plan)
    for y,w,h,span in spans:bridge(b,-270 if i==12 else -17,y,w,h,span)
    if i==4:garrison(b,rn)
    elif i==12:
        island(b,rn)
        gardens(b,plan)
    for item in plan.get('sites',[]):civic(b,item,rn)
    store(b,'Belfries and bridges')
    for start in range(0,len(plan['lots']),740):
        b=Batch()
        for lot in plan['lots'][start:start+740]:
            x,y,a,w,d,f,k,l,s0=(lot[key] for key in 'xyawdfkls')
            near=l>=1 or (abs(x)<65 and abs(y)<236)
            rng=Random(s0)
            if i<8:
                h=(f-1)*R(2.697,3.1)+R(3.253,3.786)
                typ='simple'
                front=w<d*1.051 and rng.random()<.689
                rise=min(6.2,(w if front else d)*R(.293,.493))
            else:
                h=17.3 if k=='palace' else (f-1)*R(3.102,3.874)+R(4.0,4.633)
                typ='palace' if k=='palace' else 'inner'
                front=False if typ=='palace' else w<d*.947
                rise=min(5.233,(w if front else d)*R(.211,.374))
            block(b,x,y,a,w,d,h,rise,rng,typ,front,near)
        ob=store(b,'Roofs '+str(1+start//740))
        ob['Houses']=len(plan['lots'][start:start+740])
    return len(plan['lots'])

def survey_trail(i,b,start,end):
    """An unkerbed trail between the outer gate and the long scout route."""
    y=np.linspace(start,end,119)
    f=mixstep(start,start+93,y)*mixstep(end,end-81,y)
    mid=f*(1.014*np.sin(.026*y+i)+.721*np.cos(.049*y-i))
    w=4.84-f*(1.53+.267*np.cos(.075*y+i))
    shoulder=f*(.58+.294*np.sin(.123*y))+.98
    def line(side,delta=0.):
        return mid+side*(w+delta)
    def strip(a,bx,h1,h2,key,shade):
        points=[(u,t,z) for l,r,t in zip(a,bx,y) for u,z in ((l,h1),(r,h2))]
        faces=[(j,j+1,j+3,j+2) for j in range(0,len(points)-2,2)]
        b.mesh(points,faces,mat(key),shade)
    strip(line(-1,shoulder),line(-1),-.381,.069,'soil',.97)
    strip(line(1),line(1,shoulder),.069,-.381,'soil',.91)
    for sign in (-1,1):
        u=mid+sign*(.88+.124*np.sin(.08*y+1.336*sign))
        strip(u-.201,u+.19,.079,.079,'soil',1.082)
    return Polygon([*zip(line(-1),y),*zip(line(1)[::-1],y[::-1])])

def wilderness(i,base,angle):
    """Local topography of the uninhabited side of Maria, in metres.

    The master grid gives the walls a level foundation. Nest this finer
    survey inside the flat part, submerging the edges and omitting the
    built-up interior, the canal, the expedition road and its shoulders.
    """
    s=DISTRICTS[i]
    r,d=s['r']*1000,s['d']*1000
    title=s['name']+'  •  '
    col='Atlas | '+s['ring']+' / '+s['name']
    rng=Random(84571+i)
    R=rng.uniform
    u=np.r_[0.,6.,9.4,14.9,21.,29.,38.,np.arange(49.,1020.,12.7),np.geomspace(1030.,4670.,38)]
    v=np.r_[7.,11.,18.,29.,np.arange(41.,990.,13.1),np.geomspace(1002.,3890.,38)]
    x,y=np.meshgrid(np.r_[-u[:0:-1],u],-v[::-1])
    clear=np.hypot(x,np.minimum(y+d,0.))-r
    bank=mixstep(12.,137.,clear)*mixstep(11.,103.,-y)
    bank*=mixstep(8.8,88.,np.abs(x))*mixstep(4630.,3020.,np.abs(x))*mixstep(3860.,3110.,-y)
    low=valnoise(x,y,216.,183+i)
    soil=valnoise(x,y,69.,16+i)
    coarse=valnoise(x,y,24.,69+i)
    ridge=valnoise(x-.375*y,y+.225*x,568.,592+i)
    shape=5.67+3.099*low+1.797*soil+.678*coarse
    shape+=(25.6+18.2*ridge+6.83*low)*mixstep(142.,1760.,clear)
    z=Z_FLOOR*1000-.142+bank*np.maximum(.27,shape)
    topology=grid_index(x.shape[1],len(x))
    # The clipped edge is always below the parent mesh. No duplicate
    # terrain surface can show through the water in the terminal basin.
    topology=topology[z.ravel()[topology].max(axis=1)>Z_FLOOR*1000]
    points=np.stack((x,y,z),axis=2)
    uv=np.stack((x,y),axis=2)
    tone=np.empty((len(topology),3),np.float32)
    tone[:]=(.929,.974,.967)
    ob=grid_mesh(title+'Outer foothills',col,points,topology,uv,matte('Plateau'),True,tone)
    ob.location=base
    ob.rotation_euler.z=angle
    ob.scale=(.001,)*3
    treebed=BVHTree.FromPolygons(points.reshape((-1,3)).tolist(),topology.tolist())
    def soil_z(u,v):
        p=treebed.ray_cast((u,v,95.),(0,0,-1),101.)[0]
        return max(Z_FLOOR*1000,p.z) if p is not None else Z_FLOOR*1000
    b=Batch()
    count=0
    occupied=set()
    def clump(cx,cy,span,sweep,num,near):
        nonlocal count
        cs,sn=cos(sweep),sin(sweep)
        broad=R(.06,.34)
        size=R(7.4,16.83) if near else R(9.43,18.6)
        for j in range(num):
            u,v=rng.gauss(0,span),rng.gauss(0,span*.453)
            x=cx+cs*u-sn*v
            y=cy+sn*u+cs*v
            edge=hypot(x,min(y+d,0.))-r
            if y>-19 or y<-3770 or edge<18 or abs(x)>4420:continue
            # Keep the clear field in front of the gate, and occasional
            # gaps where seasonal runoff reaches the base of the curtain.
            if abs(x)<13.2+21*max(0,1.-edge/214.):continue
            spacing=4.27 if near else 6.34
            kk=(int(x//spacing),int(y//spacing))
            if kk in occupied:continue
            occupied.add(kk)
            h=size*R(.431,1.218)
            if j%5==0:h*=.438
            if edge<33 or y>-41:h*=.473
            tree(b,x,y,h,rng,not near,rng.random()<broad,soil_z(x,y))
            count+=1
    for sign in (-1,1):
        for _ in range(56):
            f=R(-d*.917,r*1.523)
            t=max(0.,f)/r
            radius=r+32.+(r*.899)*rng.random()**1.358
            cx=sign*radius*cos(t)
            cy=-d-min(0.,f)-radius*sin(t)
            clump(cx,cy,R(11.,47.),-sign*t-pi*.5+R(-.425,.425),rng.randint(8,32),True)
    # Beyond the nearest copses the woods grow in ribbons, following the
    # valleys rather than a line of equally spaced individual crowns.
    for _ in range(256):
        cx,cy=R(-4090.,4090.),R(-3410.,-126.)
        if hypot(cx,min(cy+d,0.))-r<r*.736:continue
        sweep=-.736+1.28*sin(.00318*cx+.00274*cy+i)
        clump(cx,cy,R(25.,129.),sweep,rng.randint(10,43),False)
    ob=b.finish(title+'Wild woodland',col,base,angle,.001)
    ob['Wild trees']=count

def north_woods(i,base,angle):
    """Orvud's wooded slopes extend well past the last cultivated strips.

    Sample the existing survey triangles, including the distortion of the
    valley grid. The tree roots must not float over the coarser foothills.
    """
    s=DISTRICTS[i]
    axis=i%4
    R=s['R']
    t=sample_distances()
    transverse=t[t<=14.]
    transverse=np.r_[-transverse[:0:-1],transverse]
    along=t[(t>R-9.)&(t<R+23.)][::-1]
    rr,uu=np.meshgrid(along,transverse,indexing='ij')
    X,Y,Z=relief(*station(axis,rr,uu))
    x=(X,Y,-X,-Y)[axis]
    y=R-(-Y,X,Y,-X)[axis]
    points=np.stack((x,y,Z-base[2]),axis=2)*1000
    land=BVHTree.FromPolygons(points.reshape((-1,3)).tolist(),grid_index(x.shape[1],len(x)).tolist())
    # Use the same polyline interpolants as the adjacent valley road.
    r,u=road_line(axis,along[-1],along[0])
    center,width=channel(r[:,0],axis)
    def project(y,arr):
        return 1000*np.interp(R-y*.001,r[:,0],arr)
    b=Batch()
    rng=Random(73209+i)
    U=rng.uniform
    groups=[]
    for _ in range(268):
        cx,cy=U(-11540.,11540.),U(-17770.,6090.)
        if hypot(cx,cy)<2710:continue
        groups.append((cx,cy,U(32.,147.),.73*sin(.001*cx-.0013*cy),rng.randint(16,58)))
    # A ribbon of alder and poplar on either bank marks the water as the
    # road peels off and meanders independently in the distance.
    for _ in range(118):
        cy=U(-18840.,6030.)
        if abs(cy)<2780:continue
        cx=project(cy,center)+rng.choice((-1,1))*(project(cy,width)+U(21.,120.))
        groups.append((cx,cy,U(16.,89.),1.45,rng.randint(7,25)))
    count=0
    for cx,cy,spread,theta,n in groups:
        cs,sn=cos(theta),sin(theta)
        major=[rng.gauss(0,spread) for _ in range(n)]
        minor=[rng.gauss(0,spread*.34) for _ in range(n)]
        px=cx+np.array(major)*cs-np.array(minor)*sn
        py=cy+np.array(major)*sn+np.array(minor)*cs
        water=np.abs(px-project(py,center))>project(py,width)+14.
        carriage=np.abs(px-project(py,u[:,2]))>18.
        reserve=np.abs(np.hypot(px,1000.*R-py)-1000.*R)>75.
        select=water&carriage&reserve&(np.hypot(px,py)>2960.)
        for x,y in zip(px[select],py[select]):
            pos=land.ray_cast((x,y,1600.),(0,0,-1),3100.)[0]
            if pos is None:continue
            tree(b,float(x),float(y),U(7.5,23.7),rng,True,rng.random()<.335,pos.z)
            count+=1
    col='Atlas | '+s['ring']+' / '+s['name']
    ob=b.finish(s['name']+'  •  Upland woods',col,base,angle,.001)
    ob['Wild trees']=count

def capital_verges(b,c,ways,road,water,inside):
    """Reproject the outer cottage survey and the two farm bridges of Mitras."""
    import capital_edge as fringe
    rng=Random(77204)
    displaced=[]
    blocked=road.buffer(1.3,quad_segs=1).union(water.buffer(3.2,quad_segs=1)).union(inside)
    prepare(blocked)
    houses=0
    for x,y,a,depth,span,apron,kind in fringe.cottages(ways,Random(331159)):
        y-=fringe.Y
        radius=hypot(x,y)
        if radius>rng.uniform(1270.,1670.):continue
        lot=fringe.rectangle(x,y,span+.571,depth+.667,a)
        if blocked.intersects(lot):continue
        local=affinity.translate(apron,0.,-fringe.Y).difference(water)
        page(b,local,Z_FLOOR*1000+.073,mat('yard'),rng.uniform(.681,.942))
        height=(4.326,7.27,8.8,5.01,10.08)[kind]*rng.uniform(.846,1.13)
        block(c,x+sin(a)*depth*.5,y-cos(a)*depth*.5,a,span,depth,height,
              min(4.78,depth*.345),rng,'inner' if radius<1024. else 'simple',False)
        houses+=1
        displaced.append(lot)
    for y in fringe.CROSSINGS:
        bridge(c,fringe.X,y-fringe.Y,6.84,1.773,27.84)
    obstacle=union_all(displaced).buffer(1.86,quad_segs=1)
    prepare(obstacle)
    for _ in range(223):
        a=rng.uniform(0.,tau)
        d=rng.uniform(896.,1325.)
        for j in range(rng.randint(4,19)):
            x=d*cos(a)+rng.gauss(0,39.)
            y=d*sin(a)+rng.gauss(0,24.)
            if hypot(x,y)<891:continue
            p=Point(x,y)
            if blocked.intersects(p) or obstacle.intersects(p):continue
            tree(c,x,y,rng.uniform(4.54,15.8),rng,True,rng.random()<.114,Z_FLOOR*1000)
    # Wet ground at the two head pools breaks up the last fields. Reserve
    # both banks from the land survey, rather than inferring a circular pond.
    for axis in (1,3):
        for _ in range(42):
            r=rng.uniform(1.448,1.726)
            u,w=channel(r,axis)
            xx,yy=station(axis,r,float(u)+rng.choice((-1,1))*(float(w)+rng.uniform(.007,.036)))
            for j in range(rng.randint(5,16)):
                x=xx*1000+rng.gauss(0.,7.6)
                y=yy*1000+rng.gauss(0.,11.9)
                p=Point(x,y)
                if blocked.intersects(p) or obstacle.intersects(p):continue
                tree(c,x,y,rng.uniform(3.42,16.8),rng,True,rng.random()<.087,Z_FLOOR*1000)
    return obstacle,houses

def hinterland(i):
    """Strip fields and farmsteads, on either bank of the interurban road."""
    s=DISTRICTS[i]
    a=s['a']
    base=(*rings.point(s,0,0),wall_level(s['R']))
    rng=Random(i*82103+117983)
    R=rng.uniform
    r=s['r']*1000
    d=s['d']*1000
    b=Batch()
    c=Batch()
    roads=[]
    wet=[]
    # The physical river comes from the shared survey. Its banks only
    # reserve dry land here, so there is a single water surface at each lip.
    if i==12:
        import capital_edge as fringe
        plan=load(12)
        palace_paths=plan['paths']
        ways=fringe.roads(plan)
        # Follow the local carriage roads until they fan out into the
        # cardinal highways. Keep the towpaths on both canal banks.
        apron=Point(0.,0.).buffer(1580.,quad_segs=61)
        for nodes,w,p in ways[2:]:
            if abs(nodes[0,0])>830 and abs(nodes[0,1]-fringe.Y)<62:continue
            q=affinity.translate(p,0.,-fringe.Y).intersection(apron)
            if q.area>1.:roads.append(q.simplify(.286))
        for j in range(4):
            end=SOURCES[0]*1000
            if j%2:
                # The east and west avenues have a gentle turn at the edge
                # of the capital. Continue their final surveyed tangent.
                sign=1 if j==1 else -1
                avenue=min((p for p,w in palace_paths if p[-1][0]*sign>880),
                           key=lambda p:abs(p[-1][1]-93.))
                approach=[(x,y-93.) for x,y in avenue[-2:]]
                road=LineString([*approach,(sign*1190,-sign*26),(sign*1540,0),(sign*end,0)])
            else:
                sign=1 if j==2 else -1
                route=ways[j//2][0]-np.array((0.,fringe.Y))
                leading=route[abs(route[:,1])<1590.]
                road=LineString([*leading,(0.,sign*2110.),(0.,sign*end)]).simplify(.136)
            roads.append(road.buffer(4.84,cap_style=2,quad_segs=3))
            rr,uu=river_line(j,INLETS[j],SOURCES[0])
            x,y=station(j,rr*1000,uu*1000)
            banks=np.stack((x,y),axis=2)
            wet.append(Polygon(np.vstack((banks[:,0],banks[::-1,1]))))
        wet.append(affinity.translate(watercourse(12,None),0,-93))
        inside=Point(0,0).buffer(889,quad_segs=91)
        # The northern tributary swings from one bank of the road to the
        # other here. Both abutments fall on the outer side of the meander.
        y=NORTH_CROSSING*1000
        with c.transform((0,y,0),pi/2):
            bridge(c,0,0,9.68,2.1,61.8)
        road=union_all(roads).difference(inside).difference(box(-6,y-30.89,6,y+30.89))
    else:
        road_end={480.:1407.,380.:1671.,250.:1987.}[s['R']]
        front=earthworks(r,d,-1.64)
        bed=survey_trail(i,b,-road_end,-r-d) if i<4 else box(-4.84,-road_end,4.84,-r-d)
        road=bed.difference(Polygon(front))
        inside=Polygon(earthworks(r,d,-18.57))
        wet.append(box(-24.6,0,-9.4,4021.))
        if i>=4:
            source=SOURCES[2 if i<8 else 1]
            rr,uu=river_line(i%4,source,s['R']+4.021)
            banks=np.stack((uu*1000,(s['R']-rr)*1000),axis=2)
            wet.append(Polygon(np.vstack((banks[:,0],banks[::-1,1]))))
        # Patrol wagons cross the canal inside the gate. The bridge terminates
        # on the arterial's west shoulder, leaving its junction unobstructed.
        bridge(c,-17,38.65,12.90,1.42,26.48)
    water=union_all(wet).buffer(1.8)
    page(b,road.difference(water),.069,mat('quarry' if i<4 else 'path'),.854 if i<4 else .934)
    paths=road.buffer(10.23,quad_segs=3)
    skip=inside.union(water).union(paths)
    count,steads,cottages=0,0,0
    if i<12:
        skip=skip.union(box(-5400,-4900 if i<4 else -36,5400,72))
        if i>=4:
            marsh=Random(64322+i)
            pools=[]
            for _ in range(10):
                cx=marsh.uniform(-87.,-46.)
                cy=marsh.uniform(-road_end-159.,-road_end+11.)
                pools.append(Point(cx,cy).buffer(marsh.uniform(9.2,26.3),quad_segs=5))
                for j in range(marsh.randint(8,29)):
                    x,y=cx+marsh.gauss(0,11.),cy+marsh.gauss(0,16.)
                    if x>-26 or water.distance(Point(x,y))<3.:continue
                    tree(c,x,y,marsh.uniform(4.13,16.8),marsh,True,False,Z_FLOOR*1000)
            skip=skip.union(union_all(pools))
    else:
        settled,cottages=capital_verges(b,c,ways,road,water,inside)
        skip=skip.union(settled).simplify(.19)
    prepare(skip)
    if i<4:
        wilderness(i,base,a)
    if i==10:
        north_woods(i,base,a)
    # Reserve the public right of way between the fields. Reeds and alder
    # trunks sit outside the usable width of the towpath and carriage road.
    if i<12:
        hedges=Random(532845+i)
        for xx in (-31.1,12.2):
            y=93.+hedges.random()*65.
            while y<3040:
                y+=hedges.uniform(33.,123.)
                for j in range(hedges.randint(3,13)):
                    y+=hedges.uniform(4.5,11.6)
                    tree(c,xx+hedges.uniform(-2.54,2.54),y,hedges.uniform(4.4,14.2),
                         hedges,False,hedges.random()<.084,Z_FLOOR*1000)
    # Mosaics follow sinuous lanes shared by adjacent plots.
    for side in (-1,1):
        ext=3540
        bank=R(0.021,.118)*rng.choice((-1,1))
        y0=-ext
        while y0<ext:
            y1=y0+R(87,233)
            x0=22.
            def pt(x,y):
                warp=62.*sin(y*.00321+i)+32.*sin(x*.00574-y*.00221)
                return (side*(x+min(1.,x*.0034)*warp),
                        y+x*bank+58.1*sin(x*.00316)+18.4*sin(.00526*y+.00387*x))
            while x0<ext-277:
                x1=x0+R(32.,148.)
                xm,ym=(x0+x1)*.5,(y0+y1)*.5
                poly=Polygon([pt(x0+1.98,y0+1.94),pt(xm,y0+1.94),pt(x1-1.22,y0+1.94),
                              pt(x1-1.22,ym),pt(x1-1.22,y1-1.75),pt(xm,y1-1.75),
                              pt(x0+1.98,y1-1.75),pt(x0+1.98,ym)])
                x0=x1
                if poly.area<18.73 or not poly.is_valid:continue
                if poly.bounds[1]<-3760 or poly.bounds[3]>3760:continue
                if skip.intersects(poly):poly=poly.difference(skip)
                if poly.is_empty:continue
                # A ragged, elongated boundary follows the arterial road.
                # In the outer belt fallow patches become small copses.
                xx,yy=pt(xm,ym)
                margin=hypot(xx*1.08,yy*.912)+261*sin(.0031*xx+.0017*yy+i)+154*sin(.00548*yy-.0014*xx)
                f=min(1.,max(0.,(margin-1054.)/2401.))
                if rng.random()<.051+.949*f*f*(3-2*f):
                    if 910.<margin<3540. and rng.random()<.128 and poly.area>1638.:
                        x,y=poly.representative_point().coords[0]
                        for _ in range(rng.randint(4,19)):
                            u,v=x+rng.gauss(0,19.6),y+rng.gauss(0,32.1)
                            if poly.contains(Point(u,v)):
                                tree(c,u,v,R(5.34,17.6),rng,True,rng.random()<.143,Z_FLOOR*1000)
                    continue
                p=rng.random()
                kind=rng.choice(('maize','oats','oats','rye','turnip','hops','plough','orchard','rye','rye','plough'))
                for part in get_parts(poly):
                    if part.geom_type!='Polygon' or part.area<181.:continue
                    if i<4:assert part.bounds[1]>=71.998,part.bounds
                    page(b,part,Z_FLOOR*1000+.034,mat(kind),R(.816,1.134))
                    count+=1
                    if p<.322:
                        pts=list(part.exterior.coords)
                        u,v=max(zip(pts,pts[1:]),key=lambda q:math.dist(*q))
                        n=min(16,max(1,int(math.dist(u,v)//R(7.48,15.24))))
                        for j in range(n):
                            if rng.random()<.169:continue
                            t=(R(.05,.953)+j)/n
                            x=u[0]+(v[0]-u[0])*t+R(-2.3,2.3)
                            y=u[1]+(v[1]-u[1])*t+R(-2.3,2.3)
                            if skip.intersects(Point(x,y)):continue
                            tree(c,x,y,R(4.2,14.6),rng,True,rng.random()<.21)
                    if p>.965 and part.area>6440.:
                        x,y=part.representative_point().coords[0]
                        if not part.contains(box(x-28,y-19,x+28,y+19)):continue
                        page(b,box(x-24,y-18,x+23,y+16),Z_FLOOR*1000+.048,mat('yard'),1.04)
                        block(c,x-8,y-14,0,11.8,19.1,R(4.13,8.89),4.67,rng)
                        block(c,x+9.2,y-4,0,8.61,14.2,4.179,3.53,rng)
                        for m in range(6):
                            tree(c,x+16.23,y+14.-5.4*m,R(6.,9.13),rng,True)
                        steads+=1
            y0=y1
    for obj,title in ((b,'Cultivation'),(c,'Farmsteads')):
        ob=obj.finish(s['name']+'  •  '+title,'Atlas | '+s['ring']+' / '+s['name'],base,a,.001)
        ob['Fields']=count
        ob['Homesteads']=steads
        if cottages:ob['Outlying houses']=cottages
    return count,steads
