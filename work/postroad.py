"""Crowned cart roads with gradients continuous at the town gates."""
from math import sin,cos,pi,tau,atan2,hypot
from random import Random
from functools import lru_cache
from mathutils import Vector
import numpy as np
from kit import Batch,instance
from canal import grid_index,grid_mesh
from valley import mixstep,ROADS
from streets import disp
import botany

def halfspan(u):
    return 4.647-1.791*mixstep(45.,263.,u)+.119*np.cos(u*.373)*mixstep(12,51,u)

def scout_width(u):
    """The wide gate apron narrows into an intermittent expedition trail."""
    trace=mixstep(29.,128.,u)
    distant=mixstep(151.,512.,u)
    width=3.077-1.576*distant+.241*np.sin(u*.194)+.137*np.cos(u*.562)
    return halfspan(u)*(1.-trace)+trace*width

def trail_surface():
    """Broken turf along the edge of a damp scout trail."""
    import bpy
    from materials import Graph
    name='Expedition  •  Hoof-worn clay'
    existing=bpy.data.materials.get(name)
    if existing:return existing
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    mat.diffuse_color=(.127,.086,.042,1)
    g=Graph(mat.node_tree)
    xyz=g.node('NewGeometry').outputs['Position']
    uv=g.node('TexCoord').outputs['UV']
    shade=g.node('Attribute',attribute_name='Patina').outputs['Vector']
    dew=g.noise(xyz,.471,5,.723,.482,'Drainage')
    rough=g.noise(xyz,3.833,4,.668,.511,'Patches of gravel')
    track=g.node('Attribute',attribute_name='Wheel Wear').outputs['Fac']
    edge=g.node('Attribute',attribute_name='Broken turf').outputs['Fac']
    clumps=g.math('ADD',g.math('MULTIPLY',dew,.77),g.math('MULTIPLY',rough,.413))
    verge=g.remap(g.math('ADD',edge,clumps),1.087,1.51)
    soiluv=g.vmath('MULTIPLY',uv,(.441,.389,.4))
    soil=g.sample('brown_mud_dry','diff',soiluv)
    green=g.sample('grass_ground','diff',g.vmath('MULTIPLY',xyz,(.419,.419,.419)))
    dirt=g.mul(soil,(1.221,1.357,1.461))
    earth=g.mul(dirt,shade,.699)
    damp=g.remap(g.math('ADD',g.math('MULTIPLY',track,.371),clumps),.581,.982)
    earth=g.mul(earth,(.449,.389,.317),damp)
    sward=g.mul(green,(.683,.938,.682))
    colour=g.mix(earth,sward,verge)
    colour=g.mul(colour,g.remap(rough,.213,.711,.649,1.183))
    grit=g.node('NormalMap',{'Color':g.sample('brown_mud_dry','nor_gl',soiluv),'Strength':1.34}).outputs[0]
    normal=g.bump(g.mix(soil,green,verge),.041,.86,grit)
    normal=g.bump(rough,.046,.834,normal)
    normal=g.bump(g.math('SUBTRACT',dew,track),.052,.741,normal)
    surface=g.node('BsdfPrincipled',{'Base Color':colour,'Roughness':g.mix(.941,.401,damp),
                                      'Specular IOR Level':.191,'Normal':normal})
    out=g.node('OutputMaterial',{'Surface':surface.outputs[0]})
    g.arrange(out)
    return mat

def trace(data,key):
    image,size=disp(key)
    x,y=data
    u=np.round(x*image.shape[1]/size).astype(int)%image.shape[1]
    v=np.round(y*image.shape[0]/size).astype(int)%image.shape[0]
    return image[v,u]

def milestone(b,x,y,z,a,side,k):
    with b.transform((x,y,z),a):
        b.box((0,0,.092),(.684,.55,.62),'granite',bevel=.034,tint=.762)
        b.box((0,0,.662),(.543,.391,.793),'stone',bevel=.035,tint=.834)
        b.box((0,0,1.063),(.566,.454,.112),'sandstone',bevel=.032,tint=.857)
        b.cyl((0,-.152,1.108),(0,.152,1.108),.196,'stone',n=8,r2=.183)
        for q in (-1,1):
            b.box((0,q*.212,.778),(.35,.038,.322),'copper',bevel=.012,tint=.569)
            for j in range(1+k%3):
                x0=.078*(j-k%3*.5)
                b.box((x0,q*.24,.791),(.017,.014,.161),'brass',bevel=.003)
        b.box((-.266*side,0,.57),(.045,.17,.061),'iron')
        b.rope([(-side*(.295+.057*cos(q*tau/16)),0,.457+.128*sin(q*tau/16)) for q in range(17)],.012,'iron',6)

def travel(start,finish,ground,axis,north,outer=False,seed=0,patrol=False):
    distance=abs(finish-start)
    dr=1 if north else -1
    rng=Random(92051+seed+(15 if north else 31))
    R=rng.uniform
    t=np.unique(np.r_[np.linspace(0,46,251),np.linspace(46,201,373),np.linspace(201,580,237),
                  np.linspace(580,distance,round((distance-580)/3.11)+1)])
    if dr<0:t=t[::-1]
    ys=start+t*dr
    mid=axis(ys)
    w=scout_width(t) if patrol else halfspan(t)
    m=(61 if not outer else 55)
    lateral=np.linspace(-1,1,m)
    u=np.column_stack([-(w+1.117),-(w+.51),w[:,None]*lateral[None,:],w+.51,w+1.117])
    x=mid[:,None]+u
    y=np.repeat(ys[:,None],u.shape[1],axis=1)
    camber=np.maximum(0.,1.-(u/w[:,None])**2)
    d=t[:,None]
    # The analytic hills and their rendered triangles diverge on remote
    # slopes. Fit the camber, buried shoulders, mileposts and rail feet to
    # the same triangles. The centreline and approved gate ramp stay fixed.
    from husbandry import Survey,high_spots
    try:
        land=Survey()
        ground=land.heights
    except StopIteration:
        land=None  # Standalone road detail study without a landscape object.
    survey=ground(x,y)
    lower=mixstep(0.,41.,d)
    base=np.maximum(survey,-.122-.69*lower)
    edges=mixstep(.869,1.19,abs(u)/w[:,None])
    if north:
        # The cobbled extension continues to y=25 in the inner districts.
        ramp=mixstep(0,18,d)
        level=(-.043+.038*camber)*(1-ramp)+(base+.047+.069*camber)*ramp
    else:
        ramp=mixstep(0,14,d)
        level=(-.044+.049*camber)*(1-ramp)+(base+.058+.066*camber)*ramp
    level+=mixstep(190,681,d)*.054
    wear=0
    for s in (-1,1):
        path=s*(1.641-.644*mixstep(51,273,d))+.196*np.sin(.172*d+.926*s)+.153*np.cos(d*.093+.1*s)
        for k in (-1,1):
            rut=.123+.047*np.cos(.262*y+2.03*k+s+.31*u)
            intensity=.768+.13*np.sin(d*.21+.41*s)+.102*np.cos(y*.397+.79*k)
            wear+=np.exp(-((u-path-k*.931)/rut)**2)*intensity
    wear=np.clip(wear,0.,1.)
    if patrol:
        # A cart can leave the gate, but the only marks beyond the apron
        # are a few irregular hoof paths with dry gaps between them.
        scouting=mixstep(21.,87.,d)
        wander=.19*np.sin(.123*d)+.097*np.sin(.436*d+.39)
        trails=np.zeros_like(wear)
        for s in (-1,1):
            centre=wander+s*(.763-.367*mixstep(113.,413.,d)+.128*np.sin(.337*d+.29*s))
            gait=.206+.042*np.sin(.569*d-.73*s)
            touch=.438+.174*np.cos(.439*d+.62*s)+.217*np.sin(.091*d-s)
            trails+=np.exp(-((u-centre)/gait)**2)*touch
        wear=wear*(1-scouting)+trails*scouting
    near=mixstep(18,160,d)
    r=(trace((u+.093*np.sin(y*.362),y+.11*np.cos(u*.29)),'dirt')-.541)
    z=level+.033*r*(1-near)+.0093*np.sin(u*1.639+y*.18)*np.cos(y*.49)-wear*.032-.038*edges
    z[:,[0,-1]]=survey[:,[0,-1]]-.232
    z[:,[1,-2]]=np.maximum(z[:,[1,-2]],survey[:,[1,-2]]+.019)
    if patrol:
        # Irregular verges are lower than the intact gate foundation.
        # Intersect the adjoining grass bank in a broken, eroded line.
        cut=mixstep(19.,78.,d)*mixstep(.628,1.094,abs(u)/w[:,None])
        z[:,1:-1]-=(cut*(.081+.029*np.sin(.816*y+1.25*u)))[:,1:-1]
    if land:
        far=np.flatnonzero(t>97)
        # A sparse sample is sufficient where the road is already finely
        # subdivided. Keep the outside foot of each shoulder buried.
        p=np.stack((x[far,1:-1:4],y[far,1:-1:4],z[far,1:-1:4]),axis=-1)
        if patrol:p=p[:,2:-2]
        z[far,1:-1]+=high_spots(land,p,.026)[:,None]
    trampled=(.92-.27*wear)*(.926+.239*np.cos(x*.946+y*.41)+.221*r)
    trampled*=(1-.423*edges)
    if patrol:
        rough=mixstep(26.,83.,d)
        trampled*=1.-rough*(.153+.129*np.sin(.069*d+.37*u)+.094*np.cos(.519*y+.957*u))
        trampled*=1.-rough*.365*mixstep(.577,1.,abs(u)/w[:,None])
    tint=np.stack((trampled,trampled*.921,trampled*.822),axis=-1)
    avg=sum(tint[a:len(t)-1+a,b:u.shape[1]-1+b] for a in (0,1) for b in (0,1))*.25
    model=grid_mesh(('Gate road  •  North' if north else 'Gate road  •  South'),ROADS,
        np.stack((x,y,z),axis=2),grid_index(u.shape[1],len(t)),
        np.stack((u+.07*np.sin(y*.51),y+.066*np.cos(u*.78)),axis=2),'dirt',tone=avg)
    attrib=model.data.attributes.new('Wheel Wear','FLOAT','POINT')
    attrib.data.foreach_set('value',wear.astype(np.float32).ravel())
    if patrol:
        model['Route']='Scout trail'
        # The unmaintained trail blends back into the terrain in the far
        # hills rather than terminating at a straight, squared-off edge.
        verge=np.maximum(abs(u)/w[:,None],mixstep(966.,distance,d)*1.41)
        verge*=.91+.116*np.sin(.756*d+.27*u)+.081*np.cos(2.13*d-1.87*u)
        attr=model.data.attributes.new('Broken turf','FLOAT','POINT')
        attr.data.foreach_set('value',verge.astype(np.float32).ravel())
        model.data.materials[0]=trail_surface()
        return model
    # The stone edge anchors the turn into the dirt. The shoulders are packed
    # against a shallow sloped ditch with irregular slabs and broken bedding.
    b=Batch()
    for s in (-1,1):
        for k,d0 in enumerate((13.29,47.31,139.64,322.11)):
            if not north and d0<18:d0+=6.3
            if s==1 and k in (1,3) or s==-1 and k==2:continue
            if not outer and d0<24:continue
            y0=start+dr*(d0+.44*s)
            x0=float(axis(y0))+s*(float(halfspan(d0))+.444)
            z0=float(ground(x0,y0))
            a=atan2(float(axis(y0-.1)-axis(y0+.1)),.2)
            milestone(b,x0,y0,z0,a,s,k)
        for j in range(227):
            d0=.68*j+4.87
            y0=start+dr*d0
            x0=float(axis(y0))+s*(halfspan(d0)+.523)
            z0=float(ground(x0,y0))
            c=R(-.059,.091)
            far=(d0>56)
            if j%113!=73 and rng.random()>(.62 if far else .141):
                b.box((x0+s*c,y0,z0-.057),(R(.231,.396),R(.461,.655),R(.224,.293)),
                    rng.choice(('stone','granite','rubble')),rot=R(-.09,.078),bevel=.022 if not far else 0,tint=R(.554,.961))
            if j==0 or rng.random()<.41:
                for kk in range(rng.randint(1,6)):
                    i=R(-.46,.512)
                    r0=R(.022,.138)
                    x1=x0+s*i
                    y1=y0+R(-.265,.335)
                    b.ball((x1,y1,z0+.022),(r0,r0*R(.76,1.44),r0*R(.233,.736)),
                        rng.choice(('rubble','granite','stone')),n=5,rings=3,tint=R(.563,.893))
            if not outer:continue
            if d0<12 or rng.random()<.34:continue
            x2=x0+s*R(.537,1.176)
            obj=instance(botany.meadow(j%6),'Dock  •  Roadside',ROADS,(x2,y0,float(ground(x2,y0))-.023),
                     R(0,tau),R(.737,1.505))
            obj.color=(.73,R(.66,.842),.591,1)
        if not outer:continue
        prev=None
        for j in range(75):
            d0=19.611+2.332*j
            y0=start+dr*d0
            if (31<d0<44 and s>0) or (72<d0<88 and s<0) or rng.random()<.073:
                prev=None
                continue
            x0=float(axis(y0))+s*(6.857+.111*sin(.13*y0))
            z0=float(ground(x0,y0))
            b.cyl((x0,y0,z0-.281),(x0+.026,y0-.043,z0+R(.898,1.13)),
                   .095,'timber',n=7,r2=.068,tint=R(.693,1.041))
            if prev:
                for h in (.329,.839):
                    p=tuple(prev[k]+(h if k==2 else 0) for k in range(3))
                    b.beam(p,(x0+.04*s,y0,z0+h-.06),.083,.097,'wood',tint=R(.613,.956))
            prev=(x0+.04*s,y0,z0)
    b.finish('Milestones  •  Rural wayside',ROADS)
    return model

