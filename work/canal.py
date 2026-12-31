"""Walled channel, terminal basin, river and four navigable bridges."""
from math import pi, sin, cos, sqrt, hypot, atan2, ceil, tau, radians
from random import Random
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector
from kit import Batch, group, instance
from materials import get

QUAY='02  |  Quays  ·  河埠与栈道'
RIVER='02  |  Water  ·  航道与回船池'
BRIDGES='02  |  Bridges  ·  桥梁'
WATER_LEVEL=-1.65
PIERS=[(-24,16.8,'barge'),(-24,83.5,'boat'),(-10,-26.6,'boat'),(-24,172.2,'barge'),(-24,-78,'barge'),(-10,-142,'boat'),(-45,-216,'boat'),(-10,-224,'barge')]
BANK=[(-24,258),(-24,-206),(-45,-206),(-45,-238),(-10,-238),(-10,258)]
BRIDGE_WIDTH={-156:5.6,-60:4.05,42:6.5,145:7.6}
def channel(y):
    if y<=286:
        return -17,7
    t=y-286
    fade=min(1,t/120)
    return -17-fade*(t*.145+46*sin(t/101)+35*sin(t/65)),7+fade*(4.5+1.8*sin(t/72))

def grid_mesh(name,collection,vertices,indices,uv,material,smooth=True,tone=None):
    """A regular relief mesh can be large. Stream packed vertices into Blender."""
    data=bpy.data.meshes.new(name)
    data.materials.append(get(material) if isinstance(material,str) else material)
    verts=np.asarray(vertices,np.float32).reshape((-1,3))
    data.vertices.add(len(verts))
    data.vertices.foreach_set('co',verts.ravel())
    loops=np.asarray(indices,np.int32).reshape((-1,4))
    data.loops.add(loops.size)
    data.loops.foreach_set('vertex_index',loops.ravel())
    data.polygons.add(len(loops))
    data.polygons.foreach_set('loop_start',np.arange(0,loops.size,4,dtype=np.int32))
    data.update(calc_edges=True)
    if smooth:
        data.polygons.foreach_set('use_smooth',np.ones(len(loops),np.bool_))
    if tone is None:
        tone=np.ones((len(loops),3),np.float32)
    col=data.attributes.new('Patina','FLOAT_VECTOR','FACE')
    col.data.foreach_set('vector',np.asarray(tone,np.float32).ravel())
    coords=np.asarray(uv,np.float32).reshape((-1,2))
    data.uv_layers.new(name='Metres',do_init=False).uv.foreach_set('vector',coords[loops].ravel())
    data.update()
    if collection is None: return data
    return instance(data,name,collection)

def grid_index(nx,ny):
    starts=np.arange(nx*ny,dtype=np.int32).reshape((ny,nx))[:-1,:-1].ravel()
    return starts[:,None]+np.array([0,1,nx+1,nx],dtype=np.int32)[None,:]

def flow():
    # A single watertight body from the shallow harbour to the hills.
    # Cross-sections become denser at the inhabited reach of the canal.
    rng=Random(783)
    xnum=71
    rows=[np.linspace(-238,-206,161),np.linspace(-205.8,264,2350),
          np.linspace(264.6,365,164),np.linspace(367,2900,725)]
    yrows=np.concatenate(rows)
    widths=np.array([channel(y) for y in yrows])
    xx=widths[:,0,None]+np.linspace(-1,1,xnum)*widths[:,1,None]
    xx[:,0]-=.06
    xx[:,-1]+=.06
    yy=np.repeat(yrows[:,None],xnum,axis=1)
    basin_x=np.tile(np.linspace(-45.06,-24.06,106)[:-1],(161,1))
    basin_y=np.repeat(rows[0][:,None],105,axis=1)
    x=np.concatenate((xx.ravel(),basin_x.ravel()))
    y=np.concatenate((yy.ravel(),basin_y.ravel()))
    h=(.019*np.sin(3.4*x+4.1*y+.85*np.sin(x*2.3+y*.42))+
       .011*np.cos(-6.28*x+3.4*y+np.cos(y*2.73))+
       .008*np.sin(6.4*x+8.9*y+.42*np.cos(x*2))+.004*np.sin(11.3*x-8.63*y))
    # Weak rings at shore mooring posts.
    for bx,by,ship in PIERS:
        r=np.hypot(x-(bx+(3 if bx<-12 else -3)),y-by-2.15)
        h+=.011*np.sin(13*r)*np.exp(-.41*r)
    z=WATER_LEVEL+h
    top=np.column_stack((x,y,z))
    grid=grid_index(xnum,len(yrows))
    basin_idx=np.c_[np.arange(xx.size,len(top),dtype=np.int32).reshape((161,105)),np.arange(161)*xnum]
    basin=basin_idx.ravel()[grid_index(106,161)]
    # Walk the entire shoreline counter-clockwise and form thickness to bed.
    border=np.r_[basin_idx[0,:-1],np.arange(xnum-1),np.arange(xnum-1,xx.size,xnum),
                 np.arange(xx.size-2,xx.size-xnum-1,-1),np.arange(xx.size-2*xnum,160*xnum-1,-xnum),
                 basin_idx[-1,-2::-1],basin_idx[-2:0:-1,0]].astype(np.int32)
    ids=np.arange(len(top),len(top)+len(border),dtype=np.int32)
    sides=np.column_stack((np.roll(border,-1),border,ids,np.roll(ids,-1)))
    shore=top[border].copy()
    shore[:,2]=-4.43
    coords=np.concatenate((top,shore))
    indices=np.concatenate((grid,basin,sides))
    ob=grid_mesh('Canal  •  Current and basin',RIVER,coords,indices,coords[:,:2],'water')
    # Insert bottom caps with the same tessellation as the water bed only
    # at shoreline intervals. The canal bed is opaque and covers this seam.
    import bmesh
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    cap=bm.faces.new([bm.verts[i] for i in reversed(ids)])
    cap.normal_update()
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    bed=Batch()
    bed.box((-17,16,-4.05),(14.15,509,.26),'granite',tint=(.63,.89,.71))
    bed.box((-34.5,-222,-4.08),(21,32,.28),'moss')
    for i in range(0,480):
        x=rng.uniform(-23.96,-10.04)
        y=rng.uniform(-230,225)
        bed.ball((x,y,-3.87),(rng.uniform(.08,.58),rng.uniform(.08,.61),rng.uniform(.05,.31)),'moss',n=6,rings=3,tint=.64)
    bed.finish('Canal  •  Sunken stones',RIVER)
    return ob

def lantern(b,x,y,z,size=1):
    with b.transform((x,y,z),scale=(size,)*3):
        b.cyl((0,0,0),(0,0,.08),.19,'iron',n=8,r2=.14)
        b.cyl((0,0,.08),(0,0,.24),.116,'iron',n=8,r2=.084)
        b.cyl((0,0,.2),(0,0,.29),.098,'brass',n=8)
        b.cyl((0,0,.3),(0,0,.71),.133,'light',n=6,r2=.187,tint=.64)
        for i in range(6):
            t=i*pi/3
            x0,y0=cos(t),sin(t)
            b.cyl((x0*.13,y0*.13,.25),(x0*.2,y0*.2,.76),.015,'iron',n=5)
        b.cyl((0,0,.7),(0,0,.765),.215,'iron',n=6)
        b.cyl((0,0,.765),(0,0,.929),.24,'copper',n=6,r2=.06)
        b.cyl((0,0,.91),(0,0,.99),.062,'iron',n=8)
        b.ball((0,0,1.05),(.041,.041,.094),'brass',n=8,rings=5)
        b.cyl((0,0,.234),(0,0,.31),.162,'iron',n=6)

def ring(b,center,axis,radius,wire):
    x,y,z=center
    b.rope([(x+cos(i*pi/9)*radius,y,z+sin(i*pi/9)*radius) for i in range(19)],wire,'iron',n=6)

def railing(inside,row,reverse,zone):
    rng=Random(row*813+zone)
    b=Batch()
    # Quays follow Y, local +X always points into the canal.
    rot=pi if reverse else 0.
    length=inside
    with b.transform():
        b.box((-.404,0,-2.32),(.772,length,4.48),'vault',tint=(.83,.89,.82))
        for k in range(4):
            z=-.46-.445*k
            count=max(2,round(length/rng.uniform(1.16,1.44)))
            ends=[-.5*length]+[length*(i/count-.5)+rng.uniform(-.17,.17) for i in range(1,count)]+[.5*length]
            for y,y1 in zip(ends,ends[1:]):
                w=y1-y
                b.box((-.226+rng.uniform(-.024,.013),(y+y1)*.5,z),(.488,w-.012,.433),
                      'quaystone',bevel=.018,tint=rng.uniform(.69,1.05))
        n=max(1,round(length/1.15))
        for i in range(n):
            y=length*((i+.5)/n-.5)
            b.box((-.29+rng.uniform(-.017,.009),y,-.095),(.698,length/n-.01,.281+rng.uniform(-.011,.009)),
                  'stone',bevel=.016,tint=rng.uniform(.88,1.09))
        if zone==0:
            # Low granite coping leaves a clear view of the water. Stone
            # bollards and hanging rope guard the pedestrian lengths.
            n=max(1,round(length/1.28))
            for i in range(n):
                y=length*((i+.5)/n-.5)
                b.box((-.196,y,.126),(.36,length/n-.02,.198),'granite',bevel=.022,tint=rng.uniform(.8,1.41))
            posts=max(1,round(length/3.16))
            for j in range(posts+1):
                y=(length-.48)*(j/posts-.5)
                high=(j==0 or j==posts)
                h=.93 if high else .779
                b.box((-.221,y,.35),(.33,.35,.67),'stone',bevel=.025,tint=rng.uniform(.74,1.15))
                b.box((-.221,y,h-.145),(.306,.31,.26),'stone',bevel=.026)
                b.box((-.221,y,h+.014),(.387,.395,.107),'sandstone',bevel=.022,tint=.8)
                b.box((-.221,y,.291),(.376,.383,.067),'granite',bevel=.007,tint=1.14)
                if j!=posts:
                    d=(length-.48)/posts
                    b.rope([(-.221,y+i*d/16,.66-.168*sin(pi*i/16)) for i in range(17)],.02,'rope',n=5,tint=.56)
                if high and j==0 and length>9 and rng.random()<.58:
                    lantern(b,-.221,y,h+.046,.82)
        if zone!=2:
            n=max(1,int(length/5.6))
            for i in range(n):
                y=length*((i+.39)/n-.5)
                b.cyl((.16,y,-2.5),(.132,y,.28),.139,'dockoak',n=9,r2=.12,tint=.78)
                b.cyl((.133,y,.21),(.133,y,.265),.126,'rust',n=9)
                for h in (-.36,-1.03):
                    b.box((.05,y,h),(.31,.32,.08),'iron',bevel=.008)
                b.cyl((.1,y,-.42),(.3,y,-.42),.036,'iron',n=6)
                with b.transform((.289,y,-.529),pi/2):
                    ring(b,(0,0,0),0,.118,.019)
    return b.data('Course  •  Canal stone')

def banks():
    # Distinct short blocks with open edges where ramps and wharves meet the water.
    for idx,(x,a,z,rot) in enumerate(((-24,-206,258,0),(-45,-238,-206,0),(-10,-238,258,pi))):
        def busy(y):
            if y>213: return 2
            for cy,w in BRIDGE_WIDTH.items():
                if abs(y-cy)<w*.5+.49: return 2
            for px,py,k in PIERS:
                if px==x and abs(y-py)<2.62: return 1
            if any(abs(y-pos)<3.8 for pos in ((-122,1.4,118) if x==-24 else (-184,-87,72,132,200))):
                return 1
            return 0
        cuts={a,z}
        for cy,w in BRIDGE_WIDTH.items(): cuts.update((cy-w*.5-.5,cy+w*.5+.5))
        for px,py,k in PIERS:
            if px==x: cuts.update((py-2.63,py+2.63))
        for pos in ((-122,1.4,118) if x==-24 else (-184,-87,72,132,200)):
            cuts.update((pos-3.81,pos+3.81))
        cuts.add(213)
        cuts=sorted(t for t in cuts if a<=t<=z)
        for j,(lo,hi) in enumerate(zip(cuts,cuts[1:])):
            if hi-lo<.31: continue
            mid=(lo+hi)*.5
            mesh=railing(hi-lo,idx*100+j,rot!=0,busy(mid))
            instance(mesh,'Wharf  •  Waterfront',QUAY,(x,mid,0),rot)
    for x,y,length,rot in ((-27.5,-238,35,pi/2),(-34.5,-206,21,-pi/2)):
        instance(railing(length,68,0,0),'Wharf  •  Turning basin',QUAY,(x,y,0),rot)

def arch_bridge(y,width,index):
    rng=Random(135+y)
    b=Batch()
    rise=(1.39,1.565,1.69)[index]
    half=10.62
    span=6.665
    def deck(x):
        return .019+rise*(1+cos(pi*x/half))*.5
    def intrados(x):
        return rise-.764-2.58*(x/span)**2
    def ceiling(x):
        return intrados(x) if abs(x)<span+.0001 else -.07
    n=38
    xs=[-half+i*(half-span)/8 for i in range(8)]
    xs.extend([-span+2*span*i/n for i in range(n+1)])
    xs.extend([span+i*(half-span)/8 for i in range(1,9)])
    t=width*.5
    for x,q in zip(xs,xs[1:]):
        z,z1=deck(x),deck(q)
        L=intrados(x) if abs(x+q)*.5<span else -.109
        L1=intrados(q) if abs(x+q)*.5<span else -.109
        b.face([(x,-t,z),(q,-t,z1),(q,t,z1),(x,t,z)],'paving',uv=[(x,-t),(q,-t),(q,t),(x,t)])
        b.face([(x,t,L),(q,t,L1),(q,-t,L1),(x,-t,L)],'vault',.74)
        for side in (-1,1):
            b.face([(x,t*side,L),(q,t*side,L1),(q,t*side,z),(x,t*side,z)][::-side],'ashlar',.826)
    for end in (-1,1):
        b.box((end*6.877,0,-1.81),(.477,width+.28,4.6),'vault')
        for side in (-1,1):
            # Pointed cutwaters rising into small stone lookouts.
            xx,yy=end*6.77,side*(t+.22)
            for k in range(8):
                z=-1.97+k*.367
                b.cyl((xx,yy,z),(xx,yy,z+.353),.747-.02*k,'granite' if k<3 else 'stone',n=8,tint=rng.uniform(.77,.98))
            b.cyl((xx,yy,.94),(xx,yy,1.034),.651,'stone',n=8,r2=.527)
    for side in (-1,1):
        # Tapered, individually cut voussoirs follow the actual vault.
        for j in range(31):
            a=-span+2*span*(j+.022)/31
            c=-span+2*span*(j+.978)/31
            h=.496 if j!=15 else .615
            poly=[]
            for x,u in ((a,0),(c,0),(c,h),(a,h)):
                slope=5.16*x/(span*span)
                poly.append((x+u*slope/sqrt(1+slope*slope),intrados(x)+u/sqrt(1+slope*slope)-.029))
            pts=[(x,side*(t+d),zz) for d in (-.042,.214 if j==15 else .143) for x,zz in poly]
            faces=[(0,1,2,3),(7,6,5,4),(4,5,1,0),(5,6,2,1),(6,7,3,2),(7,4,0,3)]
            b.mesh(pts,[f[::side] for f in faces],'sandstone' if j%4==1 else 'stone',tint=rng.uniform(.75,1.085))
        n=22
        for j in range(n):
            x=half*(2*(j+.5)/n-1)
            z=deck(x)
            angle=atan2(rise*.5*pi*sin(pi*x/half),half)
            length=2*half/n/cos(angle)
            yy=side*(t-.135)
            b.box((x,yy,z-.101),(length-.015,.602,.245),'stone',rot=(0,angle,0),bevel=.018,tint=rng.uniform(.74,1.14))
            b.box((x,yy,z+.335),(length-.009,.389,.703),'ashlar',rot=(0,angle,0),tint=rng.uniform(.68,1))
            b.box((x,yy,z+.735),(length-.011,.497,.15),'sandstone',rot=(0,angle,0),bevel=.023,tint=rng.uniform(.81,1.06))
            b.box((x,side*(t-.727),z+.044),(length,.343,.114),'granite',rot=(0,angle,0),bevel=.012,tint=1.34)
        for end in (-1,1):
            for dist in (6.78,10.79):
                x=end*dist
                z=deck(x)
                yy=side*(t-.119)
                b.box((x,yy,z+.544),(.732,.76,1.12),'stone',bevel=.037)
                b.box((x,yy,z+.20),(.854,.846,.161),'granite',bevel=.024)
                b.box((x,yy,z+1.14),(.84,.854,.157),'sandstone',bevel=.027)
                b.box((x,yy,z+1.252),(.655,.66,.096),'stone',bevel=.017)
                if dist<8 and index!=0:
                    lantern(b,x,yy,z+1.30,1.13)
                else:
                    b.ball((x,yy,z+1.427),.171,'stone',n=12,rings=7)
        # Keystones and drip courses.
        xx,yy=0,side*(t+.19)
        b.cyl((xx,yy,deck(0)+.199),(xx,yy+.052*side,deck(0)+.199),.315,'stone',n=12)
        b.cyl((xx,yy+.05*side,deck(0)+.199),(xx,yy+.08*side,deck(0)+.199),.242,'copper',n=12)
        for i in range(8):
            a=pi*i/4
            b.beam((0,yy+.087*side,deck(0)+.199),(.189*sin(a),yy+.087*side,deck(0)+.199+.19*cos(a)),.028,.018,'brass')
    return b.finish(('Tanners’ bridge','Corn exchange bridge','Bastion bridge')[index],BRIDGES,(-17,y,0))

def drawbridge(y,width):
    rng=Random(421)
    b=Batch()
    def z(x):
        return max(0,.51*(1-(x/9.61)**2))
    for j in range(76):
        x=-9.6+(j+.5)*19.2/76
        b.box((x,0,z(x)-.028),(.248,width+rng.uniform(0,.092),.138),'wood',rot=(0,atan2(x*1.02,9.61**2),0),bevel=.01,tint=rng.uniform(.76,1.13))
    for side in (-1,1):
        a=side*width*.47
        for j in range(-5,6):
            x=j*1.885
            top=z(x)
            b.box((x,a,top+.409),(.145,.168,1.28),'timber',bevel=.009)
            b.box((x,a,top+1.05),(.177,.202,.1),'rust')
            if j!=5:
                x1=x+1.885
                for h in (.43,1.03,-.19):
                    b.beam((x,a,top+h),(x1,a,z(x1)+h),.207,.245 if h<0 else .107,'timber',bevel=.009)
                b.beam((x,a,top+.289),(x1,a,z(x1)+.976),.086,.11,'wood')
        for e in (-1,1):
            x=4.27*e
            b.box((x,a,.642),(.364,.376,8.21),'timber',bevel=.014)
            b.box((x,a,4.674),(.45,.435,.149),'iron')
            b.cyl((x,a,-3.8),(x,a,.346),.31,'timber',n=9)
            b.beam((x,a,.09),(x+e*1.88,a,3.73),.223,.224,'wood')
            b.beam((x-2.722*e,a,5.666),(x+e*3.635,a,4.03),.225,.274,'wood',bevel=.012)
            # A separate chain for each leaf with swivel pins and a
            # shackle at both ends. Alternate the planes of the links.
            toe=Vector((e*.298,a+side*.129,z(.298)+1.099))
            high=Vector((x-2.588*e,a+side*.129,5.527))
            axis=(high-toe).normalized()
            along=Vector((0,1,0))
            across=axis.cross(along)
            b.box((toe.x,a,toe.z-.137),(.175,.304,.307),'iron',bevel=.009)
            b.box((high.x,a,high.z+.035),(.176,.267,.242),'rust',rot=(0,.249*e,0),bevel=.008)
            for pin in (toe,high):
                b.cyl((pin.x,a-.202,pin.z),(pin.x,a+.202,pin.z),.047,'steel',n=14)
                b.cyl(pin-Vector((0,.033,0)),pin+Vector((0,.033,0)),.079,'iron',n=14)
                b.cyl((pin.x,a+side*.204,pin.z),(pin.x,a+side*.222,pin.z),.067,'rust',n=10)
            n=33
            for i in range(n):
                t=(i+.5)/n
                c=toe.lerp(high,t)+Vector((e*.011*sin(pi*t),side*.003*sin(pi*t),-.018*sin(pi*t)))
                cross=across if i%2==0 else along
                b.rope([c+(.077*axis*cos(j*pi/8)+.036*cross*sin(j*pi/8)) for j in range(17)],.0128,'iron',n=7,tint=.767+.18*sin(i*1.774))
            # Binding and shore-side arresting line, clear of the timber.
            b.cyl((x+3.372*e,a,3.852),(x+3.372*e,a,4.154),.07,'iron',n=9)
            b.rope([(x+e*(3.372-.496*t+.07*sin(pi*t)),a,3.08-2.643*t-.055*sin(pi*t)) for t in np.linspace(0.,1.,17)],.026,'rope')
            b.box((x+2.876*e,a,.48),(.165,.286,.263),'iron',bevel=.011)
            b.box((x+3.372*e,a,3.483),(.56,.516,.938),'timber',bevel=.023)
            for h in (3.238,3.726):
                b.box((x+3.372*e,a,h),(.577,.536,.09),'rust')
            b.cyl((x,a-.212,4.932),(x,a+.212,4.932),.26,'timber',n=12)
            b.cyl((x,a-.274,4.932),(x,a+.274,4.932),.073,'steel',n=10)
    for e in (-1,1):
        x=e*4.27
        b.box((x,0,4.653),(.431,width+.55,.318),'wood',bevel=.032)
        for side in (-1,1):
            b.beam((x,side*width*.47,3.445),(x,side*width*.21,4.66),.188,.209,'wood')
        b.cyl((x,-width*.47,4.932),(x,width*.47,4.932),.09,'iron',n=10)
    for a in (-1,0,1):
        for e in (-1,1):
            b.beam((e*.021,a*width*.284,.293),(e*4.27,a*width*.284,.193),.283,.37,'timber',bevel=.009)
            b.beam((e*4.27,a*width*.284,.193),(e*8.65,a*width*.284,-.142),.283,.349,'timber',bevel=.009)
            b.box((e*.124,a*width*.284,.271),(.184,.301,.371),'iron',bevel=.012)
    return b.finish('Hoist bridge  •  Counterweights',BRIDGES,(-17,y,0))

def build():
    flow()
    banks()
    for i,y in enumerate((-156,42,145)):
        arch_bridge(y,BRIDGE_WIDTH[y],i)
    drawbridge(-60,BRIDGE_WIDTH[-60])
