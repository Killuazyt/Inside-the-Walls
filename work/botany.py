"""Branching trees, turning leaves, hedges and individual wild herbs."""
from math import pi, sin, cos, tau, sqrt, exp
from random import Random
from functools import lru_cache
from mathutils import Vector
from kit import Batch,frame

UP=Vector((0,0,1))
def rad(theta,raise_by=0):
    return Vector((cos(theta),sin(theta),raise_by))

def shoot(b,root,axis,length,radius,leafseed,kind='bark',bend=.14,n=6,segs=5):
    """Faceted bark with a taper. Transport the axes from node to node."""
    r=leafseed
    P=[Vector(root)]
    direction=Vector(axis).normalized()
    for i in range(segs):
        direction=(direction+Vector((r.uniform(-bend,bend),r.uniform(-bend,bend),r.uniform(-.1,.22)))).normalized()
        P.append(P[-1]+direction*length/segs)
    uv,verts,faces=[],[],[]
    u=None
    for j,p in enumerate(P):
        d=(P[min(j+1,segs)]-P[max(0,j-1)]).normalized()
        if not u:
            u,v=frame(d)
        else:
            v=d.cross(u).normalized()
            u=v.cross(d).normalized()
        for i in range(n+1):
            angle=tau*(i%n)/n
            width=radius*(1-.68*(j/segs)**1.14)
            if j==0: width*=1.17
            width*=1+.077*sin(17.5*(i%n)+.82*j)
            verts.append(p+(u*cos(angle)+v*sin(angle))*width)
            uv.append((tau*radius*i/n,j*length/segs))
            if i<n and j:
                q=(j-1)*(n+1)+i
                faces.append((q,q+1,q+n+2,q+n+1))
    b.mesh(verts,faces,kind,tint=r.uniform(.72,1.14),uvs=uv,smooth=True)
    return P

def foliate(b,root,theta,tilt,length,width,down,kind='leaf',tint=1):
    # A folded blade, with a lifted central vein and a nodding apex.
    axis=rad(theta,tilt).normalized()*length
    span=rad(theta+pi/2)*width
    tilt_vec=UP*down
    p=Vector(root)
    m=p+axis*.464
    verts=(p,m-span-tilt_vec*.31,p+axis-tilt_vec,m+span-tilt_vec*.27,m+tilt_vec*.06)
    b.mesh(verts,[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],kind,tint)

def spray(b,r,origin,direction,size,count,hue,complexity):
    """Alternating leaves carried on real continuous branchlets."""
    R=r.uniform
    base_tone=R(.67,1.35)
    color=(base_tone*hue,base_tone,base_tone*R(.8,1.47))
    verts,faces=[],[]
    branches=4 if complexity else 3
    phase=R(0,tau)
    for twig in range(branches):
        az=phase+twig*2.39996
        tip=(rad(az,R(-.73,.913))+direction*.41).normalized()*size*R(.523,.993)
        b.cyl(origin,origin+tip,.0059 if complexity else .011,'bark',n=3,r2=.0022,caps=False)
        num=max(4,round(count/branches))
        for j in range(num):
            t=(j+.915)/num
            where=origin+tip*t
            angle=az+(1 if j%2 else -1)*R(.479,1.52)
            length=size*R(.156,.305) if complexity else min(.387,size*R(.22,.424))
            dx=rad(angle,R(-.781,.846)).normalized()*length
            dy=rad(angle+pi/2,R(-.54,.475))*(length*R(.251,.416))
            mid=where+.427*dx
            n=len(verts)
            if complexity:
                arch=UP*(length*.131)
                verts.extend((where,mid-dy,mid+.31*dx-dy*.721,where+dx-arch,mid+.31*dx+dy*.721,mid+dy,mid+arch*.51))
                faces.extend([(n,n+1,n+2,n+6),(n+2,n+3,n+6),(n+6,n+3,n+4),(n+6,n+4,n+5,n)])
            else:
                verts.extend((where,mid-dy,where+dx-UP*(length*.147),mid+dy))
                faces.append((n,n+1,n+2,n+3))
    b.mesh(verts,faces,'leaf',tint=color,smooth=True)

@lru_cache(None)
def linden(seed=0,level=1):
    r=Random(3342+seed*101)
    R=r.uniform
    b=Batch()
    tilt=rad(r.random()*tau)*R(.04,.12)
    def trunk(t):
        return Vector((sin(t*.72)*.182,cos(t*.54)*.22-.22,t))+t*tilt
    base_r=R(.246,.394)
    height=R(6.35,7.18)
    stem=shoot(b,(0,0,-.25),UP+tilt,height,base_r,r,n=15 if level==2 else 8,segs=10,bend=.059)
    for i in range(7):
        angle=i*tau/7+R(-.36,.36)
        p=stem[1]*.81
        end=rad(angle,-.1)*R(.598,.94)
        b.cyl(p,end,base_r*.61,'bark',n=7,r2=.06,smooth=True)
    hue=R(.855,1.28)
    hscale=R(.79,1.1)
    prim=13 if level==2 else 10
    for i in range(prim):
        f=i/prim
        a=i*2.39996+.47*seed+R(-.21,.21)
        base=stem[round(3.4+6.6*f)]
        aim=rad(a,R(.09,.47)+f*.9)
        length=(3.68-1.66*f)*R(.82,1.14)*hscale
        main=shoot(b,base,aim,length,base_r*R(.367,.58)*(1-f*.35),r,n=8 if level==2 else 5,segs=5,bend=.169)
        for j in range(5 if level==2 else 4):
            a2=a+(-1 if j%2==0 else 1)*R(.56,1.46)
            stem2=main[j+1 if level==2 else j+2]
            lower=rad(a2,R(.136,1.38))
            branch=shoot(b,stem2,lower,R(.975,1.76),.056*(1-.27*f),r,n=5 if level==2 else 3,segs=3,bend=.231)
            for k in range(4 if level==2 else 3):
                theta=a2+k*2.399+R(-.45,.45)
                node=branch[min(1+k,3)]
                end=node+rad(theta,R(-.33,1.21))*R(.43,.84)
                if level==2:
                    b.cyl(node,end,.026,'bark',n=4,r2=.004,smooth=True)
                    for m in range(4):
                        place=node.lerp(end,.29+.226*m)
                        direction=rad(theta+(1 if m%2 else -1)*R(.1,2.07),R(-.65,.96))
                        p=place+direction*R(.19,.54)
                        b.cyl(place,p,.011,'bark',n=3,r2=.003)
                        spray(b,r,p,direction,R(.47,.727),r.randint(18,29),hue,True)
                else:
                    b.cyl(node,end,.04,'bark',n=3,r2=.012)
                    spray(b,r,end,(end-node).normalized(),R(.95,1.42),r.randint(14,28),hue,False)
    return b.data(f'Linden  •  {level} • {seed}')

@lru_cache(None)
def coppice(seed=0,leafy=True):
    r=Random(seed*239+48)
    R=r.uniform
    b=Batch()
    for j in range(9 if leafy else 6):
        t=2.39*j
        start=rad(t)*R(.0,.137)
        end=rad(t,R(.83,2.85))*R(.44,.94)
        end.z=min(end.z,1.85)
        b.cyl(start,end,.033,'bark',n=4,r2=.009)
        for k in range(6 if leafy else 3):
            p=start.lerp(end,R(.44,1.))
            aim=rad(t+2.39*k,R(.3,1.2))
            q=p+aim*R(.18,.538)
            b.cyl(p,q,.012,'bark',n=3,r2=.003)
            spray(b,r,q,aim,.472 if leafy else .658,27 if leafy else 13,R(.76,1.35),leafy)
            if leafy and seed%3==2 and r.random()<.29:
                for n in range(4):
                    b.ball(q+rad(n*1.46,.32)*.069,(.034,.03,.028),'blossom',n=5,rings=3,tint=(1,.63,.62))
    return b.data(f'Hedge  •  {seed} • {int(leafy)}')

@lru_cache(None)
def grove(seed,conifer):
    r=Random(seed*425+638)
    R=r.uniform
    b=Batch()
    if conifer:
        b.cyl((0,0,-.6),(0,0,11.4),.24,'bark',n=5,r2=.06)
        for j in range(8):
            h=1.73+j*1.246
            radius=(2.53-j*.298)*R(.86,1.17)
            tone=R(.383,.623)
            pts=[]
            for k in range(16):
                a=tau*k/16+j*.461
                p=rad(a)*radius*(R(.799,1.163) if k%2 else R(.453,.781))
                p.z=h+R(-.392,.533)+.411*(k%2)
                pts.append(p)
            verts=[(0,0,h+.55),*pts,(.17,-.09,h+R(1.75,2.86))]
            faces=[(1+k,(k+1)%16+1,17) for k in range(16)]+[(1+k,0,(k+1)%16+1) for k in range(16)]
            b.mesh(verts,faces,'leaf',tint=(tone*.673,tone,tone*1.78),smooth=True)
    else:
        b.cyl((0,0,-.47),(.25,.05,6.3),.316,'bark',n=5,r2=.145)
        for j in range(12):
            a=2.39*j
            p=rad(a)*R(.79,2.217)
            p.z=R(3.606,6.81)
            if j>8: p=p*.29+UP*5.77
            if j<7: b.cyl((0,0,2.3),p,.126,'bark',n=4,r2=.04)
            tone=R(.61,1.28)
            b.ball(p,(R(1.19,2.38),R(1.25,2.26),R(1.39,2.764)),'leaf',n=6,rings=4,tint=(tone*R(.77,1.33),tone,tone*1.21),rot=(R(-.71,.72),R(-.48,.42),a))
        # Small sprays break up the crown against the horizon.
        for j in range(14):
            a=tau*j/14
            p=rad(a)*R(2.3,3.352)
            p.z=R(4,7.62)
            spray(b,r,p,rad(a),1.06,6,R(1,1.2),False)
    return b.data(('Spruce' if conifer else 'Alder')+f'  •  {seed}')

@lru_cache(None)
def meadow(seed):
    b=Batch()
    r=Random(873+seed*37)
    R=r.uniform
    for i in range(2+seed%7):
        p=rad(i*2.3999)*R(.01,.26)
        p.z=-.023
        for j in range(r.randint(11,22)):
            a=2.39*j+R(-.214,.231)
            h=R(.077,.38)
            v=rad(a)*R(.07,.158)
            d=rad(a+pi/2)*R(.0037,.0121)
            start=p+rad(a)*R(0,.056)
            mid=start+UP*(h*.67)+v*.27
            tip=start+v+UP*h
            b.mesh((start-d,start+d,mid+d*.62,mid-d*.62,tip),((0,1,2,3),(3,2,4)),'reed' if r.random()<.255 else 'leaf',R(.56,1.31))
        if i%3==0:
            for j in range(9):
                foliate(b,p,j*2.3999,R(.32,1.6),R(.133,.318),R(.015,.062),R(.031,.088),tint=(.74,.86,.91))
        if seed in (0,3,5,7) and i%2:
            top=p+rad(i,.4)*.122+UP*R(.23,.383)
            b.cyl(p,top,.003,'leaf',n=4,r2=.002)
            for j in range(6):
                a=tau*j/6
                foliate(b,top,a,.32,R(.014,.026),.007,.004,'blossom',tint=(1,.89,.65) if seed<5 else (1,.364,.166))
            b.ball(top+UP*.01,.007,'straw',n=5,rings=3)
    return b.data(f'Sedge and sorrel  •  {seed}')

@lru_cache(None)
def ivy(seed):
    b=Batch()
    rng=Random(662+seed*763)
    R=rng.uniform
    for n in range(5):
        p=Vector((R(-.28,.28),0,.028))
        m=rng.randint(9,28)
        route=[]
        for j in range(m):
            p=p+Vector((R(-.147,.143)+.031*(n-2),R(-.029,.025),-R(.038,.092)))
            route.append(p)
            for c in range(2):
                direction=rad(2.31*j+1.833*c,.31)
                direction.y=abs(direction.y)*.36
                tip=p+.047*direction
                side=Vector((.051*R(.67,1.28),0,R(-.041,.051)))
                b.mesh((p,tip+side,tip+Vector((R(-.04,.04),.012,-R(.069,.124))),tip-side,tip+Vector((0,.016,-.021))),
                       [(0,4,1),(1,4,2),(2,4,3),(3,4,0)],'leaf',tint=(R(.52,.99),R(.52,1.18),R(.73,1.32)))
        b.rope(route,.0053,'bark',n=4)
    return b.data(f'Ivy  •  {seed}')
