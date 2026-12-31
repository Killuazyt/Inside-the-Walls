"""Animated volumetric fire anchored in the actual hearth or forge."""
from functools import lru_cache
from math import sin,cos,pi,tau
from mathutils import Vector
from random import Random
from kit import Batch,instance
from materials import Graph
from effects import key,MAX_FRAME
import bpy

@lru_cache(None)
def fire_mesh(seed):
    m=bpy.data.materials.new('Fire  •  Charcoal '+str(seed))
    m.use_nodes=True
    m.cycles.volume_step_rate=.182
    m.cycles.emission_sampling='NONE'
    g=Graph(m.node_tree)
    p=g.node('TexCoord').outputs['Object']
    scaled=g.vmath('MULTIPLY',p,(1.76,1.659,.886))
    x,y,z=g.node('SeparateXYZ',{0:p}).outputs
    flow=g.node('Mapping',{'Vector':scaled},'Thermal draft')
    for frame in range(1,MAX_FRAME+24,16):
        key(flow.inputs['Location'],frame,(seed*.915+.115*sin(frame*.076),.137*sin(.112*frame),-.0893*frame))
    q=flow.outputs[0]
    low=g.node('TexNoise',{'Vector':q,'Scale':1.87,'Detail':3.4,'Roughness':.562,'Distortion':.281},'First rise')
    spur=g.vmath('MULTIPLY',g.vmath('SUBTRACT',low.outputs[1],.5),(.415,.525,.126))
    swirled=g.vmath('ADD',p,spur)
    cloud=g.noise(g.vmath('ADD',q,spur),4.73,3,.649,.36,'Hot gas')
    v=g.vmath('MULTIPLY',swirled,(.867,1.,0))
    radius=g.node('VectorMath',{0:v},operation='LENGTH').outputs['Value']
    xw,yw,_=g.node('SeparateXYZ',{0:swirled}).outputs
    # Separated tongues draw air through the gaps in the fuel bed.
    across=g.math('MULTIPLY',g.math('ABSOLUTE',xw),1.29)
    along=g.math('ABSOLUTE',g.math('SINE',g.math('MULTIPLY',yw,7.74)))
    along=g.math('MULTIPLY',along,.289)
    stem=g.math('ADD',across,g.math('MULTIPLY',g.math('ABSOLUTE',yw),.674))
    pinch=g.math('MULTIPLY',z,g.remap(low.outputs[0],.29,.719,1.126,.841))
    radial=g.math('ADD',pinch,g.math('ADD',g.math('MULTIPLY',stem,.939),along))
    grain=g.math('ADD',g.math('MULTIPLY',cloud,.876),g.math('MULTIPLY',low.outputs[0],1.243))
    heat=g.math('SUBTRACT',grain,radial)
    upper=g.remap(z,.76,1,.91,0)
    lower=g.remap(z,-.065,.11,0,1.)
    envelope=g.math('MULTIPLY',lower,g.math('MULTIPLY',upper,g.remap(radius,.739,1.,1,0)))
    intensity=g.math('MULTIPLY',envelope,g.remap(heat,.253,.464,.0,1.))
    flicker=g.math('MULTIPLY',intensity,g.remap(heat,.193,.847,3.3,39.))
    if seed==8: flicker=g.math('MULTIPLY',flicker,.217)
    elif seed==4: flicker=g.math('MULTIPLY',flicker,.151)
    else: flicker=g.math('MULTIPLY',flicker,.491)
    thermal=g.remap(heat,.268,.876,1074,1978)
    flame=g.node('Blackbody',{'Temperature':thermal},'Incandescence')
    vol=g.node('VolumePrincipled',{'Color':(.145,.046,.006),'Density':g.math('MULTIPLY',intensity,.347),
                    'Emission Strength':flicker,'Emission Color':flame.outputs[0]},'Flame and soot')
    vol.inputs['Density Attribute'].default_value=''
    out=g.node('OutputMaterial',{'Volume':vol.outputs[0]})
    g.arrange(out)
    b=Batch()
    b.box((0,0,.47),(2.553,2.412,1.119),m)
    return b.data('Hearth  •  Gas volume')

def kindle(x,y,z,radii,angle,collection,seed=0):
    ob=instance(fire_mesh(seed),'Hearth  •  Living coals',collection,(x,y,z),angle,radii)
    ob.display_type='WIRE'
    ob.hide_select=True
    return ob

def flicker(light,seed=0):
    rng=Random(seed+9551)
    power=light.data.energy
    for frame in range(1,MAX_FRAME+5,4):
        t=frame/24.
        light.data.energy=power*(.883+.077*sin(t*5.25+seed*7)+rng.uniform(-.142,.167))
        light.data.keyframe_insert(data_path='energy',frame=frame)

@lru_cache(None)
def simmer(seed):
    mat=bpy.data.materials.new('Steam  •  Hot drinks '+str(seed))
    mat.use_nodes=True
    mat.cycles.volume_step_rate=.317
    g=Graph(mat.node_tree)
    p=g.node('TexCoord').outputs['Object']
    _,_,z=g.node('SeparateXYZ',{0:p}).outputs
    sampled=g.node('Mapping',{'Vector':g.vmath('MULTIPLY',p,(.91,.91,4.12))},'Convection')
    for frame in range(1,MAX_FRAME+20,16):
        key(sampled.inputs['Location'],frame,(seed*.736+.19*sin(frame*.041),.312*cos(frame*.036),-.0801*frame))
    heat=g.node('TexNoise',{'Vector':sampled.outputs[0],'Scale':1.047,'Distortion':.306,'Roughness':.607,'Detail':3.49})
    delta=g.vmath('SUBTRACT',heat.outputs['Color'],.5)
    delta=g.vmath('MULTIPLY',delta,g.remap(z,.009,.9,1.327,5.1))
    offset=g.vmath('ADD',p,delta)
    radius=g.node('VectorMath',{0:g.vmath('MULTIPLY',offset,(1.,1.,0))},operation='LENGTH').outputs['Value']
    radial=g.remap(radius,.045,.839,1,0)
    strength=g.remap(heat.outputs[0],.282,.667,.026,4.46 if seed==1 else 5.57)
    fall=g.math('MULTIPLY',g.remap(z,.014,.91,1,0),g.remap(z,-.01,.054,0,1))
    density=g.math('MULTIPLY',g.math('MULTIPLY',fall,radial),strength)
    vol=g.node('VolumeScatter',{'Color':(.897,.883,.854),'Anisotropy':.214,'Density':density})
    g.arrange(g.node('OutputMaterial',{'Volume':vol.outputs[0]}))
    b=Batch()
    b.box((0,0,.483),(4.4,4.4,1.025),mat)
    return b.data('Steam  •  Vapour '+str(seed))

def steam(parent,loc,scale,seed=1):
    ob=instance(simmer(seed),'Steam  •  Rising',parent.users_collection[0],loc,0,scale)
    ob.parent=parent
    ob.display_type='WIRE'
    ob.hide_select=True
    return ob

@lru_cache(None)
def brand_mesh():
    """A tapering incandescent splinter. Colour tracks the cooling surface."""
    m=bpy.data.materials.new('Hearth  •  Cooling cinder')
    m.diffuse_color=(.918,.26,.052,1)
    m.use_nodes=True
    m.cycles.emission_sampling='NONE'
    g=Graph(m.node_tree)
    tone=g.node('ObjectInfo').outputs['Color']
    light=g.node('Emission',{'Color':tone,'Strength':11.36},'Cooling wood')
    g.arrange(g.node('OutputMaterial',{'Surface':light.outputs[0]}))
    b=Batch()
    base=[(.00124*cos(i*tau/5),.00124*sin(i*tau/5),-.00028) for i in range(5)]
    b.mesh([*base,(0.,0.,-.0033),(.00044,0.,.0021)],[(5,(i+1)%5,i) for i in range(5)]+[(6,i,(i+1)%5) for i in range(5)],m)
    return b.data('Hearth  •  Beech spark')

def firebrands(parent,origin,seed,kitchen=False):
    """Separate cinders carried in the updraught. A dark interval separates lifetimes."""
    rng=Random(5281+seed*331)
    field=parent.users_collection[0]
    ox,oy,oz=origin
    for i in range(12 if kitchen else 18):
        ob=instance(brand_mesh(),'Hearth  •  Rising cinder',field)
        ob.parent=parent
        ob.hide_select=True
        ob['Airborne cinder']=True
        ob['Heat source']='Beech' if kitchen else 'Coke'
        loop=rng.randrange(134,225)
        segment=loop/4
        lag=rng.uniform(-loop,0)
        times=[]
        for j in range(4):
            life=rng.uniform(11.1,19.6) if kitchen else rng.uniform(12.9,24.9)
            span=rng.uniform(.187,.543) if kitchen else rng.uniform(.271,.657)
            width=rng.uniform(.51,.986) if kitchen else rng.uniform(.652,1.29)
            phase=rng.random()*tau
            if kitchen:
                # The iron pot hangs over the middle. Keep the updraft to
                # either side of it or in front of its soot-blackened belly.
                side=rng.choice([-1,1,1])
                X=ox+rng.uniform(-.109,.026)
                Y=oy+(rng.uniform(.325,.411) if side<0 else -rng.uniform(.148,.331))
                Z=oz+rng.uniform(.012,.084)
            else:
                angle=rng.uniform(0,tau)
                r=rng.uniform(.038,.254)
                X,Y,Z=ox+cos(angle)*r,oy+sin(angle)*r,oz+rng.uniform(-.022,.059)
            start=lag+j*segment+rng.uniform(0.,max(.001,segment-life-3.2))
            speed=.67+.42*rng.random()
            dx=rng.uniform(-.038,.021) if kitchen else rng.uniform(-.083,.094)
            dy=rng.uniform(-.028,.024) if kitchen else rng.uniform(-.07,.082)
            wig=rng.uniform(.007,.027)
            for u in (0,.078,.19,.34,.5,.68,.8,.91,1):
                a=phase+u*7.7
                strength=(min(1.,u*8.)*min(1.,(1.-u)*3.41))**.675
                size=width*strength*(.944+.086*cos(a*1.613))
                hot=(.523+.368*cos(u*2.21))*(.88+.089*sin(a))
                k=start+u*life
                p=(X+dx*u+wig*sin(a)*u,Y+dy*u+wig*cos(a)*u,Z+span*(1.367*u-.367*u*u))
                rot=(.54*cos(a)+.11,.37*sin(a)+dx*2,a*speed)
                s=(size,size,size*(1.673-.759*u)*speed)
                col=(hot,hot*(.179-.145*u),hot*(.0245-.024*u),1.)
                times.append((k,p,rot,s,col))
        times.append((times[0][0]+loop,*times[0][1:]))
        for keyframe,ob.location,ob.rotation_euler,ob.scale,ob.color in times:
            for path in ('location','rotation_euler','scale','color'):
                ob.keyframe_insert(data_path=path,frame=keyframe)
        ad=ob.animation_data
        for layer in ad.action.layers:
            for strip in layer.strips:
                bag=strip.channelbag(ad.action_slot)
                if not bag:continue
                for fcurve in bag.fcurves:
                    for keyframe in fcurve.keyframe_points:keyframe.interpolation='LINEAR'
                    fcurve.modifiers.new('CYCLES')
                    fcurve.update()
