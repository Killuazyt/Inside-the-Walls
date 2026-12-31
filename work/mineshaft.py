"""Surface wellheads, structural liners, handrails and the open helical street under Mitras."""
from math import sin,cos,tau,pi,hypot
from random import Random
from functools import lru_cache
from mathutils import Vector
from kit import Batch,instance
from low_plan import WELLS,FLOOR,MAIN
from parterre import radial_ring
from civic import lathe
from canal import lantern
from photography import point_light
from district import prop
import bpy

HEAD='11  |  Ventilation  ·  地下采光井'
TURN='11  |  Spiral road  ·  环形石阶'
LIGHT='12  |  Under-city firelight  ·  地下灯火'
BASE=-.031
LIP=-11.37
THROAT=12.36
TREADS=17
FLIGHTS=24
GATE=-pi/2
START=GATE+tau/32
SPAN=tau/8
INNER=8.531
OUTER=11.747
# The displaced cobbles of the lower street crest 38 mm above its datum.
# Share the slight grade correction across the last flight of stairs.
SILL=.046

def p(r,a,h):
    return Vector((r*cos(a),r*sin(a),h))

def wedge(b,r0,r1,a0,a1,z0,z1,key,tint=1,rise=0):
    verts=[p(r,a,z+up) for z in (z0,z1) for r,a,up in
        ((r0,a0,0),(r1,a0,0),(r1,a1,rise),(r0,a1,rise))]
    b.mesh(verts,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],key,tint)

def lining(index,r):
    rng=Random(313+index)
    b=Batch()
    # Vertical backings overlap the top of the cutout and run below the rock edge.
    n=112
    radial_ring(b,r-.169,r+.368,LIP-.495,BASE-.016,n,'vault',.48)
    for i in range(16):
        dz=(LIP-.3-BASE)/16
        z=BASE+dz*i
        k=56
        for j in range(k):
            gap=.000644
            a=tau*(j+.5*(i%2))/k
            wedge(b,r-rng.uniform(.252,.33),r+.06,a+gap,a+tau/k-gap,z+dz+.007,z-.009,
                  'vault' if i!=0 else 'granite',rng.uniform(.697,1.03))
    for i in range(8):
        a=i*pi/4
        with b.transform(rot=a):
            b.box((r-.322,0,(LIP-.319)*.5),(.291,.582,abs(LIP)+.28),'ashlar')
            for z in (-1.245,-5.375,-9.457,-11.072):
                b.box((r-.387,0,z),(.522,.741,.245),'granite',bevel=.03)
    for z in (-5.461,LIP-.11):
        radial_ring(b,r-.485,r+.529,z-.253,z+.19,n,'granite',.736)
    return b

def top(index,r):
    rng=Random(2537+index)
    b=Batch()
    for i in range(64):
        a=GATE+i*tau/64
        gap=.0009
        opening=index==0 and i in (0,1,13,14)
        wedge(b,r-.33 if not opening else r-.489,r+1.278,a+gap,a+tau/64-gap,-.238,-.004,
              'granite' if i%2==0 else 'stone',rng.uniform(.831,1.229))
        if opening:continue
        wedge(b,r-.016,r+.647,a+gap,a+tau/64-gap,-.052,.567,'stone',rng.uniform(.69,.966))
        wedge(b,r-.139,r+.747,a+gap,a+tau/64-gap,.543,.727,'sandstone',rng.uniform(.779,1.183))
        b.beam(p(r+.313,a,1.162),p(r+.313,a+tau/64,1.162),.061,.075,'iron')
        for k in range(3):
            phi=a+k*tau/192
            b.cyl(p(r+.313,phi,.714),p(r+.313,phi,1.193),.026,'iron',n=6)
        if i%4==0 or (not index and i==2):
            # Keep the east capstone off the shoulder of the pedestrian gate.
            with b.transform(rot=a+(.012 if index==0 and i==2 else 0)):
                if index==0 and i==2:
                    b.box((r+.312,0,.077),(.928,.725,.192),'granite',bevel=.019)
                b.box((r+.312,0,.761),(.875,.67,1.52),'stone',bevel=.042)
                b.box((r+.312,0,1.408),(.948,.781,.176),'sandstone',bevel=.021)
                if i%16==4:lantern(b,r+.312,0,1.521,1.23)
                else:b.ball((r+.312,0,1.627),.206,'stone',n=12,rings=7)
    if not index:
        with b.transform(rot=GATE):
            b.box((r+.244,0,.077),(.923,.677,.192),'granite',bevel=.019)
            b.box((r+.244,0,.697),(.817,.597,1.514),'stone',bevel=.027)
            b.box((r+.24,0,1.428),(.914,.684,.166),'sandstone',bevel=.014)
            b.ball((r+.244,0,1.666),.246,'stone',n=16,rings=9)
            # This railing separates the landing from the drop behind it.
            for j in range(11):
                x=INNER+j*(r+.09-INNER)/10
                b.box((x,0,.558),(.059,.051,1.138),'iron',bevel=.009)
            b.beam((INNER,0,1.111),(r+.345,0,1.111),.093,.077,'iron')
            b.beam((INNER,0,.183),(r+.345,0,.183),.081,.065,'iron')
    else:
        # Open iron bars and crossbeams cast real latticed shadows on the roofs.
        for k in range(-12,13):
            v=(r-.574)*k/12
            u=((r-.24)**2-v*v)**.5
            b.box((v,0,-.508),(.052,2*u,.083),'iron')
            if k%3==0:
                b.box((0,v,-.651),(2*u,.194,.224),'rust')
                b.box((0,v,-.766),(2*u,.263,.066),'iron')
    return b

def station(index):
    f,i=divmod(index,TREADS+1)
    sweep=SPAN*.813/TREADS
    a=START+f*SPAN+i*sweep
    riser=f*TREADS+i
    height=BASE+(FLOOR-BASE)*riser/(FLIGHTS*TREADS)
    height+=SILL*max(0,min(1,(riser-(FLIGHTS-1)*TREADS)/TREADS))
    return a,height

def stair():
    x,y,_=MAIN
    g=Batch()
    rng=Random(482291)
    N=FLIGHTS*(TREADS+1)
    for j in range(5):
        a=GATE+(START-GATE)*j/5
        b=GATE+(START-GATE)*(j+1)/5
        wedge(g,INNER,THROAT-.269,a,b,BASE-.53,BASE,'granite',.82)
        g.cyl(p(INNER,a,BASE),p(INNER,a,BASE+1.114),.028,'iron',n=7)
        g.beam(p(INNER,a,BASE+1.114),p(INNER,b,BASE+1.114),.086,.081,'iron')
    # Each flight has 17 risers and a broad, level landing on a load-bearing post.
    for i in range(N):
        a,z=station(i)
        b,h=station(i+1)
        landing=(i+1)%(TREADS+1)==0
        first=(i%(TREADS+1)==0)
        if landing:
            for k in range(4):
                wedge(g,INNER,OUTER,a+(b-a)*k/4,a+(b-a)*(k+1)/4,z-.475,z,'stone',rng.uniform(.739,1.057))
        else:
            wedge(g,INNER,OUTER,a,b+.0009,z-.443,z,'stone' if i%3 else 'granite',rng.uniform(.76,1.195))
            wedge(g,INNER-.058,OUTER+.054,b-.0083,b+.002,z-.09,z+.012,'sandstone',rng.uniform(.63,.84))
        if i==N-1:
            # End the two guards at proper newels. The rest of the landing
            # is open towards the market. A chamfer meets the street setts.
            for r in (INNER+.129,OUTER-.129):
                g.cyl(p(r,a,z-.087),p(r,a,z+1.131),.061,'iron',n=9,r2=.052)
                g.cyl(p(r,a,z-.032),p(r,a,z+.141),.123,'iron',n=9,r2=.088)
                g.ball(p(r,a,z+1.201),.104,'brass',n=12,rings=7)
            wedge(g,INNER,OUTER,b,b+.031,z-.176,z,'granite',.896,rise=-SILL+.009)
            continue
        for r in (INNER+.129,OUTER-.129):
            for dh,diam,key in ((1.097,.082,'iron'),(.226,.056,'iron'),(.674,.043,'rust')):
                g.beam(p(r,a,z+dh),p(r,b,h+dh),diam,diam,key)
            for k in range(6 if landing else 2):
                fac=k/(6 if landing else 2)
                t=a+(b-a)*fac
                top=z+(h-z)*fac+1.09
                anchor=first and k==0
                rod=.061 if anchor else .026
                g.cyl(p(r,t,z-.043),p(r,t,top),rod,'iron',n=7,r2=rod*.891)
                if anchor:
                    g.ball(p(r,t,top+.104),.104,'brass',n=9,rings=6)
                    g.cyl(p(r,t,z-.009),p(r,t,z+.147),.124,'iron',n=8,r2=.087)
            # Iron edge girders and cross-ties.
            g.beam(p(r,a,z-.493),p(r,b,h-.493),.183,.296,'iron')
            g.beam(p(r,a,z-.656),p(r,b,h-.656),.227,.064,'rust')
        if i%3==0:
            g.beam(p(INNER-.06,a,z-.402),p(OUTER+.06,a,z-.402),.143,.184,'iron')
    # Entrance from the surface. The first five steps are visible between the jambs.
    for i in range(8):
        a=START+(i+.927)*SPAN
        r=12.891
        with g.transform(rot=a):
            g.cyl((r,0,FLOOR-.611),(r,0,LIP-.371),.911,'ashlar',n=12,r2=.813)
            for z in (FLOOR+.07,FLOOR+1.162,-60.81,-48.13,-36.21,-23.996,LIP-.52):
                g.cyl((r,0,z-.369),(r,0,z+.371),1.066,'granite',n=12)
                g.cyl((r,0,z+.306),(r,0,z+.434),1.107,'stone',n=12)
    for i in range(FLIGHTS):
        a=START+(i+.927)*SPAN
        z=station((i+1)*(TREADS+1))[1]
        with g.transform(rot=a):
            if i<FLIGHTS-1:
                g.box((10.334,0,z-.607),(4.064,.51,.388),'iron',bevel=.033)
                g.beam((12.6,0,z-3.977),(8.702,0,z-.687),.219,.286,'iron')
                g.beam((12.4,0,z-.682),(10.219,0,z-1.996),.169,.191,'iron')
                g.box((12.05,0,z-1.411),(.135,.713,2.062),'rust')
            if z<LIP:
                # The lamp stands on its own bracket, clear of column bands.
                g.box((11.86,0,z+1.153),(.873,.324,.083),'iron',bevel=.01)
                g.beam((11.592,0,z+1.119),(12.22,0,z+.676),.089,.099,'rust')
                lantern(g,11.588,0,z+1.191,.778)
                pt=p(11.511,a,z+1.581)
                point_light('Gas lamps  •  Landing',rng.uniform(25,39),
                    (1.,.418,.153),(pt.x+x,pt.y+y,pt.z),.185,LIGHT)
    g.finish('Descent  •  408 steps and 24 landings',TURN,(x,y,0))

def frame():
    x,y,_=MAIN
    b=Batch()
    for r in (12.853,):
        for k in range(4):
            a=pi/4+k*pi/2
            with b.transform(rot=a):
                b.box((r,0,FLOOR+1.622),(1.788,1.842,3.387),'ashlar',bevel=.065)
                b.box((r,0,FLOOR+3.31),(1.93,1.929,.306),'granite',bevel=.022)
    for z in (FLOOR+4.53,FLOOR+15.31,FLOOR+32.43,FLOOR+47.73):
        for i in range(8):
            a0=START+(i+.927)*SPAN
            a1=a0+SPAN
            for dh in (0,1.28):
                b.beam(p(13.66,a0,z+dh),p(13.66,a1,z+dh),.208,.226,'iron')
            corners=4
            for j in range(corners):
                q=p(13.66,a0,z).lerp(p(13.66,a1,z),j/corners)
                q1=p(13.66,a0,z).lerp(p(13.66,a1,z),(j+1)/corners)
                k=Vector((0,0,1.28))
                b.beam(q1,q1+k,.161,.195,'iron')
                b.beam(q,q1+k,.102,.114,'rust')
                b.beam(q+k,q1,.102,.114,'rust')
    b.finish('Well  •  Lateral bracing',TURN,(x,y,0))
    for i,(dx,dy,kind) in enumerate(((-3.63,-16.82,'cart'),(7.313,-15.41,'crates'),
                    (6.14,-15.761,'barrels'),(-4.7,-16.877,'baskets'))):
        prop(kind,x+dx,y+dy,.53*i,z=BASE,col=HEAD)

def build():
    for i,(x,y,r) in enumerate(WELLS):
        lining(i,r).finish('Vent  •  Lining '+str(i+1),HEAD,(x,y,0))
        top(i,r).finish('Vent  •  Stone rim '+str(i+1),HEAD,(x,y,0))
    stair()
    frame()
