"""Carved stone fountains, water jets, parterres and furniture."""
from math import pi,tau,sin,cos,exp,hypot,sqrt
from random import Random
from functools import lru_cache
from kit import instance,Batch
from botany import rad,UP,foliate
from leafwork import clipped_box, cypress_spires
from urban import PLAZAS,GARDENS,place_tree
from civic import lathe
from mathutils import Vector

def radial_ring(b,inner,outer,z0,z1,n,mat,tint=1,offset=0):
    for i in range(n):
        a0=offset+tau*(i+.005)/n
        a1=offset+tau*(i+.995)/n
        v=[(r*cos(t),r*sin(t),z) for z in (z0,z1) for r,t in
           ((inner,a0),(outer,a0),(outer,a1),(inner,a1))]
        quads=((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))
        b.mesh(v,quads,mat,tint=tint*(.969+.051*sin(6.843*i)))

def paving_star(b,count=16,r=10.83):
    rng=Random(234)
    n=count*4
    b.cyl((0,0,-.037),(0,0,.041),r,'stone',n=n,tint=.913)
    for i in range(count):
        a=tau*i/count
        da=pi/count
        mat='marble' if i%2 else 'sandstone'
        r1=r*.507
        r2=r*.83 if i%2==0 else r*.756
        for k in (-1,1):
            b.face([(r0*cos(t),r0*sin(t),.048) for r0,t in ((r1,a),(r2,a),(r1,a+k*da))][::k],mat,tint=rng.uniform(.714,.962))
            points=[(r*.867*cos(t),r*.867*sin(t),.052) for t in (a,a+da*.498*k,a+da*k)]
            points.extend([(r1*cos(a+k*da),r1*sin(a+k*da),.052),(r2*cos(a),r2*sin(a),.052)])
            b.face(points[::k],'basalt' if k==-1 else 'granite',tint=.903)
        t=a+da
        p0=rad(t)*r*.929
        p1=rad(t+pi*.5)*.186
        p2=rad(t)*.331
        b.face([p0-p2+UP*.047,p0-p1+UP*.047,p0+p2+UP*.047,p0+p1+UP*.047],'basalt')
    for r0,r1,key in ((.869,.887,'marble'),(.888,.899,'granite'),(.959,.967,'marble'),(.968,1,'basalt')):
        radial_ring(b,r*r0,r*r1,.036,.054,n,key,.885)

from hydraulics import spout as jet,register

def pool(b,r,level,bottom,outlets):
    n=240
    rings=106
    verts=[(0,0,level)]
    faces=[]
    for j in range(1,rings+1):
        t=r*j/rings
        for i in range(n):
            theta=tau*i/n
            x,y=t*cos(theta),t*sin(theta)
            z=level+.006*sin(13.78*t-4*theta)+.004*cos(19*x-1.27*y)
            for u,v in outlets:
                distance=hypot(x-u,y-v)
                z+=.021*exp(-2.16*distance)*sin(29*distance)-.037*exp(-38*distance**2)
            verts.append((x,y,z))
            a=(j-1)*n+i+1
            c=(j-1)*n+(i+1)%n+1
            if j==1:faces.append((0,a,c))
            else:faces.append((a-n,a,c,c-n))
    bottom0=len(verts)
    for i in range(n):
        a=tau*i/n
        verts.append((r*cos(a),r*sin(a),bottom))
        j=bottom0+i
        c=bottom0+(i+1)%n
        faces.append((j-n,j,c,c-n))
    faces.append(tuple(range(len(verts)-1,bottom0-1,-1)))
    b.mesh(verts,faces,'water',smooth=True)

def cup(b,z,r,height):
    points=((0,.281),(.038,.352),(.111,.374),(.143,.316),
            (.38,.447),(.61,.671),(.71,.87),(.76,.965),(.811,.984),
            (.861,.939),(.916,.943),(.94,1.),(.987,1.),(1.,.916),
            (.812,.825),(.667,.516),(.603,.34),(.58,.2))
    lathe(b,[(z+h*height,r*s) for h,s in points],'marble',n=64,tint=.837)
    b.cyl((0,0,z+.668*height),(0,0,z+.976*height),r*.946,'water',n=64)
    for i in range(22):
        a=tau*i/22
        with b.transform(rot=a):
            b.ball((r*.844,0,z+height*.712),(r*.143,r*.081,height*.063),'brass',n=9,rings=4,rot=(0,-.218,0),tint=.687)

def ferrule(b,origin,r,pitch,reverse=False):
    with b.transform(origin,rot=pi if reverse else 0):
        with b.transform(rot=(0,pi*.5-pitch,0)):
            # Recessed mouth, bronze flared rim, compression band and hammer marks.
            lathe(b,[(-.097,r*1.58),(-.082,r*1.83),(-.06,r*1.87),(-.048,r*1.47),
                     (-.021,r*1.28),(-.014,r*1.45),(.009,r*1.23),(.015,r*.98),
                     (.014,r*.841),(.008,r*.779),(-.031,r*.721)],'brass',n=24,tint=.616)
            b.cyl((0,0,-.016),(0,0,.002),r*.823,'iron',n=26,tint=.322)
            for i in range(10):
                a=i*tau/10
                b.ball((1.76*r*cos(a),1.76*r*sin(a),-.069),r*.193,'brass',n=6,rings=3,tint=.45+.14*sin(i))

@lru_cache(None)
def fountain():
    b=Batch()
    rng=Random(1473)
    paving_star(b)
    for h,r,material in ((.141,6.44,'granite'),(.284,6.067,'sandstone'),(.416,5.7,'stone')):
        b.cyl((0,0,h-.156),(0,0,h),r,material,n=48,tint=.879)
    b.cyl((0,0,.381),(0,0,.451),5.523,'moss',n=48,tint=(.473,.596,.614))
    for z0,z1,r0,r1,mat in ((.412,.531,5.149,5.58,'granite'),(.531,.791,5.165,5.526,'stone'),
               (.791,.86,5.165,5.545,'copper'),(.86,.924,5.143,5.562,'stone'),(.924,1.038,5.103,5.607,'marble')):
        radial_ring(b,r0,r1,z0,z1,48,mat,.92)
    hits=[]
    for i in range(8):
        a=tau*i/8
        with b.transform(rot=a):
            b.box((5.394,0,.851),(.822,.721,.961),'sandstone',bevel=.052)
            b.box((5.365,0,1.361),(.919,.854,.136),'marble',bevel=.029)
            b.cyl((5.328,0,1.412),(5.328,0,1.592),.303,'copper',n=36,r2=.246)
            b.ball((5.324,0,1.677),.237,'copper',n=24,rings=12)
            b.cyl((5.212,0,1.734),(4.99,0,1.821),.094,'brass',n=22,r2=.064)
            b.cyl((5.353,0,1.799),(5.371,0,2.202),.122,'gold',n=18,r2=.014)
            ferrule(b,(4.986,0,1.821),.065,.361,True)
            jet(b,rng,(4.979,0,1.819),-1.626,.771,.916,.031)
            hits.append((3.353*cos(a),3.353*sin(a)))
    hits.extend([(2.686*cos(tau*i/12),2.686*sin(tau*i/12)) for i in range(12)])
    pool(b,5.21,.905,.358,hits)
    central=[(.442,1.796),(.95,1.795),(1.059,1.977),(1.265,1.971),(1.372,1.45),
              (1.61,1.38),(1.82,1.178),(1.916,.799),(2.121,.858),(2.163,.846),
              (2.248,.703),(2.943,.541),(3.216,.634),(3.459,.719)]
    lathe(b,central,'marble',n=80,tint=.821)
    for i in range(12):
        with b.transform(rot=tau*i/12):
            b.cyl((1.38,0,1.604),(1.57,0,1.586),.23,'copper',n=40,r2=.136)
            b.cyl((1.516,0,1.59),(1.655,0,1.554),.112,'brass',n=32,r2=.052)
            ferrule(b,(1.655,0,1.554),.057,.142)
            jet(b,rng,(1.649,0,1.555),1.037,.374,.652,.034)
            b.cyl((.821,0,2.046),(.559,0,2.947),.071,'copper',n=8,r2=.065)
    cup(b,3.239,2.15,1.13)
    lathe(b,[(4.251,.512),(4.467,.531),(4.559,.419),(4.842,.257),(5.201,.237),
             (5.357,.39),(5.653,.375)],'copper',n=18)
    cup(b,5.49,1.133,.714)
    for i in range(8):
        a=tau*(i+.5)/8
        with b.transform(rot=a):
            jet(b,rng,(2.08,0,4.346),.75,.023,3.441,.036)
            jet(b,rng,(1.09,0,6.194),.52,.021,1.881,.026)
    b.cyl((0,0,6.1),(0,0,7.654),.161,'gold',n=14,r2=.112)
    for j in range(3):
        with b.transform((0,0,7.351),(j*.73,-.56,.51*j)):
            b.rope([(.901*cos(tau*i/64),.901*sin(tau*i/64),0) for i in range(65)],.043,'gold',n=7)
    b.ball((0,0,7.38),.356,'copper',n=24,rings=12)
    b.cyl((0,0,7.691),(0,0,8.692),.065,'gold',n=8,r2=.041)
    b.ball((0,0,8.623),(.117,.117,.249),'gold',n=10,rings=6)
    return register(b,'Piazza  •  Armillary fountain')

@lru_cache(None)
def bench(stone=False):
    b=Batch()
    for side in (-1,1):
        x=.82*side
        if stone:
            b.box((x,0,.234),(.266,.587,.489),'sandstone',bevel=.034)
            for y in (-.189,.189):b.ball((x,y,.379),(.172,.157,.143),'marble',n=12,rings=7)
            continue
        b.box((x,0,.469),(.066,.608,.071),'iron',bevel=.007)
        for s in (-1,1):
            y=s*.21
            b.cyl((x,y,.006),(x,y*.747,.47),.056,'iron',n=9,r2=.032)
            b.ball((x,y,.042),(.083,.082,.047),'iron',n=9,rings=6)
            b.rope([(x,y*.636+.145*s*cos(j*pi/19),.344+.126*sin(j*pi/19)) for j in range(32)],.016,'iron',n=6)
        b.beam((x,.183,.373),(x,.369,1.056),.054,.069,'iron')
        b.rope([(x,.28,.766),(x,-.179,.747),(x,-.281,.672),(x,-.156,.46)],.032,'iron',n=8)
    if stone:b.box((0,0,.543),(2.354,.699,.164),'marble',bevel=.024)
    else:
        for j in range(6):
            b.box((0,-.241+j*.093,.536),(2.19,.084,.052),'wood',bevel=.006,tint=.735+.067*cos(j*2))
        for j in range(3):
            b.box((0,.246+.034*j,.744+.111*j),(2.141,.039,.096),'wood',bevel=.005,rot=(-.288,0,0),tint=.839)
    return b.data('Public seating  •  Stone' if stone else 'Public seating  •  Wrought iron')

@lru_cache(None)
def boxwood(seed):
    b=Batch()
    clipped_box(b,Random(seed+87612))
    return b.data('Buxus  •  Clipped hedge '+str(seed))

@lru_cache(None)
def cypress(seed):
    b=Batch()
    cypress_spires(b,Random(8276+seed))
    return b.data('Italian cypress  •  '+str(seed))

def trim(x0,y0,x1,y1,height=1,z=.174):
    length=hypot(x1-x0,y1-y0)
    n=max(1,round(length/4.4))
    a=(x1-x0)/length
    v=(y1-y0)/length
    from math import atan2
    for j in range(n):
        d=length*(j+.5)/n
        ob=instance(boxwood(j%3),'Clipped hedge  •  Border',GARDENS,(x0+a*d,y0+v*d,z),atan2(v,a),(length/n/4.28,.831,height))
        ob.color=(.773,.817,.937,1)

def bed(x,y,w,d,hedged=False,border='sandstone',z=.029):
    b=Batch()
    b.box((0,0,.055),(w-.032,d-.032,.143),'stone')
    b.box((0,0,.135),(w-.278,d-.278,.042),'grass',tint=(.733,.774,.603))
    for i in range(4):
        a=pi*i/2
        length=w if i%2==0 else d
        thickness=d if i%2==0 else w
        # Opposite end courses run through both corners. End the two returns
        # just short of them, leaving the same mortar joint as between stones.
        course=length-.352 if i%2 else length+.016
        n=max(1,round(course/.962))
        with b.transform(rot=a):
            for j in range(n):
                u=course*((j+.5)/n-.5)
                b.box((u,.5*thickness-.088,.151),(course/n-.016,.176,.189),border,bevel=.014,tint=.947+.111*cos(j*4.18+i))
        if hedged:
            u=.5*length-.492
            v=.5*thickness-.528
            trim(x-u*cos(a)-v*sin(a),y-u*sin(a)+v*cos(a),x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),.811,z+.094)
    return b.finish('Parterre  •  Lawn',GARDENS,(x,y,z))

@lru_cache(None)
def pot(seed):
    rng=Random(612+seed)
    b=Batch()
    lathe(b,[(0,.351),(.084,.361),(.092,.269),(.14,.286),(.168,.181),(.29,.19),
             (.355,.367),(.533,.412),(.69,.496),(.749,.486),(.767,.528),(.836,.511),(.821,.446)],'sandstone',n=24)
    b.cyl((0,0,.209),(0,0,.818),.142,'soil',n=20,r2=.46)
    for i in range(24):
        with b.transform(rot=tau*i/24):
            b.cyl((.37,0,.389),(.478,0,.689),.038,'marble',n=7,r2=.048,tint=.822)
    for i in range(86):
        a=i*2.389
        start=rad(a)*rng.uniform(.01,.278)+UP*.808
        end=start+rad(a,rng.uniform(.287,2.51))*.194
        b.cyl(start,end,.008,'leaf',n=4,r2=.004)
        for k in range(6):
            angle=a+2.41*k
            foliate(b,start.lerp(end,rng.uniform(.15,1.)),angle,rng.uniform(-.747,.743),rng.uniform(.12,.249),.047,.074,tint=.727)
        if i%3:continue
        tone=((1.,.149,.052),(1.19,.659,.693),(.416,.209,.631),(1.13,.997,.772))[seed%4]
        for j in range(9):
            foliate(b,end,j*tau/9,.394,.079,.033,.011,'blossom',tone)
    return b.data('Stone urn  •  Geraniums '+str(seed))
