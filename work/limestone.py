"""The quarry is cut in actual ground below the east wards of the royal city."""
import bpy
from mathutils import Vector
import numpy as np
from math import tau,pi,cos,sin,hypot
from random import Random
from functools import lru_cache
from shapely.geometry import MultiPoint
from shapely import delaunay_triangles,get_parts,get_coordinates
from kit import Batch,instance,group
from materials import Graph,texture
from valley import valnoise,mixstep
from low_plan import CX,CY,RX,RY,outline,border,FLOOR,MAIN,WELLS,PILASTERS
from mineshaft import LIP,LIGHT,p
from photography import point_light
from canal import lantern
CLIFF='11  |  Subsoil  ·  地下岩层'
FRAME='11  |  Shoring  ·  支架与检修道'
MIST='12  |  Air  ·  地下尘雾'

@lru_cache(None)
def rock():
    m=bpy.data.materials.new('Bedrock  •  Fractured limestone')
    m.use_nodes=True
    m.diffuse_color=(.126,.096,.067,1)
    g=Graph(m.node_tree)
    pt=g.node('NewGeometry').outputs['Position']
    sample=g.vmath('MULTIPLY',pt,(.35,.35,.35))
    tex=g.node('TexImage',{'Vector':sample},'Stone',image=texture('sandstone_cracks','diff'),
               projection='BOX',projection_blend=.314).outputs[0]
    drift=g.node('TexNoise',{'Vector':pt,'Scale':.127,'Detail':4.19,'Roughness':.581,'Distortion':.364},'Folding').outputs['Color']
    world=g.vmath('ADD',pt,g.vmath('MULTIPLY',drift,(1.132,.946,1.711)))
    bed=g.vmath('MULTIPLY',world,(.569,.641,2.018))
    first=g.noise(bed,.591,5.76,.659,.363,'Tilted bedding planes')
    second=g.noise(pt,.461,6,.704,.69,'Joints')
    ridges=g.node('TexVoronoi',{'Vector':bed,'Scale':.752,'Randomness':.775},'Cracks',feature='DISTANCE_TO_EDGE').outputs['Distance']
    joint=g.remap(ridges,.005,.093,.487,1)
    colour=g.mul(tex,(.423,.383,.35))
    colour=g.mul(colour,g.remap(first,.28,.71,.32,1.3))
    colour=g.mul(colour,joint)
    deposit=g.remap(second,.533,.716,.0,.573)
    colour=g.mul(colour,(.39,.402,.333),deposit)
    fine=g.noise(pt,29.17,3,.747,.371)
    bump=g.bump(first,.163,.837)
    bump=g.bump(joint,.041,.721,bump)
    bump=g.bump(fine,.0215,.792,bump)
    rough=g.remap(second,.28,.763,.839,.243)
    bs=g.node('BsdfPrincipled',{'Base Color':colour,'Normal':bump,'Roughness':rough,'Coat Weight':deposit,'Coat Roughness':.231})
    g.arrange(g.node('OutputMaterial',{'Surface':bs.outputs[0]}))
    return m

def roof_z(x,y):
    r=np.hypot((x-CX)/RX,(y-CY)/RY)
    h=-13.56-r*r*10.171+valnoise(x,y,42,7)*4.718+valnoise(x,y,16,9)*2.916
    h+=valnoise(x,y,7,11)*1.879+valnoise(x,y,3,13)*1.11+valnoise(x,y,1.6,15)*.64
    for px,py,rad in WELLS:
        fade=mixstep(.46,13.56,np.hypot(x-px,y-py)-rad)
        h=LIP+(h-LIP)*fade
    return np.minimum(h,-6.126)

def overhead():
    rng=np.random.default_rng(7721)
    x,y=np.meshgrid(np.arange(CX-RX-66,CX+RX+70,3.18),np.arange(CY-RY-70,CY+RY+66,3.18))
    x=x.ravel()+rng.uniform(-1.35,1.35,x.size)
    y=y.ravel()+rng.uniform(-1.35,1.35,y.size)
    for px,py,r in WELLS:
        kept=np.hypot(x-px,y-py)>r+2.71
        theta=np.arange(112)*tau/112
        x=np.r_[x[kept],px+r*np.cos(theta),px+(r+1.634)*np.cos(theta)]
        y=np.r_[y[kept],py+r*np.sin(theta),py+(r+1.634)*np.sin(theta)]
    z=roof_z(x,y)
    xyz=np.column_stack((x,y,z))
    keys={(px,py):i for i,(px,py) in enumerate(zip(x,y))}
    tris=get_coordinates(delaunay_triangles(MultiPoint(xyz[:,:2]))).reshape((-1,4,2))[:,:3]
    centres=tris.mean(axis=1)
    keep=np.ones(len(tris),bool)
    for px,py,r in WELLS:
        keep&=np.hypot(centres[:,0]-px,centres[:,1]-py)>r-.006
    faces=[]
    for t in tris[keep]:
        ids=tuple(keys[(a,b)] for a,b in t)
        u,v,w=t
        if (v[0]-u[0])*(w[1]-u[1])>(v[1]-u[1])*(w[0]-u[0]):ids=ids[::-1]
        faces.append(ids)
    b=Batch()
    b.mesh(xyz,faces,rock(),smooth=True)
    b.finish('Vault  •  Cut through six wells',CLIFF)
    # Side walls undulate at different levels, with heavier scree at their feet.
    b=Batch()
    verts=[]
    faces=[]
    n=426
    for j in range(36):
        for i in range(n):
            angle=tau*i/n
            v=-77.56+j*2.06
            local=3.7*sin(angle*19+v*.19)+2.26*sin(7*angle-v*.431)+rng.uniform(-1.47,1.47)
            local-=max(0,-57.3-v)*.344
            xx,yy=border(angle,local)
            verts.append((xx,yy,v+rng.uniform(-.42,.51)))
            if j:
                k=(j-1)*n+i
                q=(j-1)*n+(i+1)%n
                faces.append((k,k+n,q+n,q))
    b.mesh(verts,faces,rock(),smooth=True)
    b.finish('Rock face  •  West and east',CLIFF)

def pillar(x,y,r,index):
    rng=Random(77+index)
    R=rng.uniform
    h=FLOOR-3
    peak=float(roof_z(x,y))+9.5
    b=Batch()
    n=37 if r>4 else 27
    slices=39
    verts=[]
    faces=[]
    for j in range(slices):
        t=j/(slices-1)
        z=h+(peak-h)*t
        flare=.86+.343*(1-min(1,t*5))**1.36+.882*max(0,(t-.73)/.27)**1.832
        leanx=r*.051*sin(t*4+index)
        leany=r*.063*cos(t*3.98+index)
        for i in range(n):
            a=tau*i/n
            axial=.073*sin(a*5+.78*j+index)+.047*cos(16*a-j*.36)+.089*cos(7*a+.47*t)
            rad=r*(flare+.018*cos(j*.722)+.062*sin(5.1*j)+axial+R(-.068,.067))
            verts.append((rad*cos(a)+leanx,rad*sin(a)+leany,z+R(-.36,.37)))
            if j:
                k=(j-1)*n+i
                v=(j-1)*n+(i+1)%n
                faces.append((k,v,v+n,k+n))
    b.mesh(verts,faces,rock(),smooth=True)
    for i in range(27):
        a=tau*i/27
        size=R(.081,.336)*r
        b.ball(p(r*1.088,a,FLOOR+size*.121),(size,R(.81,1.126)*size,R(.394,1.21)*size),rock(),
               n=7,rings=5,rot=(R(-.31,.295),.211,a))
    b.finish('Pillar  •  Quarry '+str(index+1),CLIFF,(x,y,0))

def gallery(index):
    x,y,r=PILASTERS[index]
    t=r*1.22
    rng=Random(index+733)
    b=Batch()
    n=32
    bottom=FLOOR+23.42
    for j in range(n):
        a=tau*j/n
        a1=a+tau/n
        for k in range(6):
            r0=t+.332*k-.827
            x0,y0=p(r0,a,bottom)[:2]
            x1,y1=p(r0,a1,bottom)[:2]
            b.beam((x0,y0,bottom),(x1,y1,bottom),.327,.105,'wood',tint=rng.uniform(.58,.906))
        if not j%2:
            with b.transform(rot=a):
                b.box((t-.46,0,bottom-.162),(3.07,.238,.257),'timber')
                b.beam((t+.716,0,bottom-.267),(r*.73,0,bottom-2.11),.177,.157,'timber')
                b.box((t+.917,0,bottom+.557),(.094,.102,1.21),'wood')
                if j%8==2:
                    lantern(b,t+.915,0,bottom+1.154,.913)
                    q=p(t+.914,a,bottom+1.59)
                    point_light('Inspection  •  Fire',29,(1,.327,.117),(x+q.x,y+q.y,q.z),.161,LIGHT)
        for high in (1.081,.475):
            b.beam(p(t+.921,a,bottom+high),p(t+.921,a1,bottom+high),.068,.093,'wood',tint=.792)
    for j in range(15):
        a=tau*j/15
        b.cyl(p(t-.318,a,FLOOR+23.123),p(t-.318,a,FLOOR+27.37),.082,'wood',n=7)
        b.beam(p(t-.318,a,FLOOR+27.37),p(t-.318,a+tau/15,FLOOR+27.37),.183,.154,'wood')
    b.finish('Shore  •  Pillar walkway',FRAME,(x,y,0))

def bridge(i,j):
    ax,ay,ar=PILASTERS[i]
    bx,by,br=PILASTERS[j]
    start=Vector((ax,ay,FLOOR+23.44))
    finish=Vector((bx,by,FLOOR+23.44))
    delta=(finish-start).normalized()
    up=Vector((0,0,1))
    across=up.cross(delta)
    start+=delta*(ar*1.22+.762)
    finish-=delta*(br*1.22+.762)
    length=(finish-start).length
    panels=round(length/.35)
    b=Batch()
    def centre(t):
        return start.lerp(finish,t)-up*(.027*length*sin(t*pi))
    for k in range(panels):
        a=centre((k+.5)/panels)
        b.beam(a-across*.883,a+across*.883,length/panels-.012,.096,'wood',tint=.674+.116*sin(k*3.89))
        if k%5==0:
            for s in (-1,1):
                p=a+across*s*.769
                b.beam(p-up*.193,p+up*1.138,.107,.081,'timber')
    for s in (-1,1):
        for elev,r in ((-.14,.088),(.43,.035),(1.049,.043)):
            b.rope([centre(k/61)+across*s*.764+up*elev for k in range(62)],r,'rope' if elev>0 else 'rust',n=7)
        for k in range(1,round(length/11)):
            v=centre(k/round(length/11))+across*s*.793
            b.rope([v-up*.26,v+up*45],.049,'iron',n=6)
    b.finish('Suspended  •  Timber walk',FRAME)

def air():
    m=bpy.data.materials.new('Dust  •  Fallout')
    m.use_nodes=True
    g=Graph(m.node_tree)
    vol=g.node('VolumeScatter',{'Color':(.754,.762,.784),'Density':.00475,'Anisotropy':.254},'Calcite')
    g.arrange(g.node('OutputMaterial',{'Volume':vol.outputs[0]}))
    b=Batch()
    b.box((CX,CY,-47.41),(746,651,67.984),m)
    ob=b.finish('Mist  •  Quarry air',MIST)
    ob.display_type='WIRE'
    ob.hide_select=True
    # Broad emitters just within the openings account for diffuse skylight.
    for i,(x,y,r) in enumerate(WELLS):
        light=bpy.data.lights.new('Sky  •  Overhead '+str(i),'AREA')
        light.shape='DISK'
        light.size=r*1.69
        light.energy=r*r*78.57
        light.color=(.651,.792,1.)
        ob=bpy.data.objects.new('Vent  •  Skylight',light)
        group(LIGHT).objects.link(ob)
        ob.location=(x,y,LIP-.89)

def build():
    overhead()
    for i,(x,y,r) in enumerate(PILASTERS):
        pillar(x,y,r,i)
    for j in (0,1,2,3,5,8,10,12,15):
        gallery(j)
    for i,j in ((0,1),(2,3),(2,5),(0,8),(0,10),(2,12),(1,15)):
        bridge(i,j)
    air()
