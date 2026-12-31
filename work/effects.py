"""Natural wind in water, rigging and laundry, and scattering chimney plumes."""
from math import pi,cos,sin,tau
from random import Random
import numpy as np
import bpy
from kit import Batch,instance
from materials import Graph
from photography import AIR

MAX_FRAME=4440
def key(socket,frame_num,value):
    socket.default_value=value
    socket.keyframe_insert(data_path='default_value',frame=frame_num)

def smoke():
    mat=bpy.data.materials.new('Smoke  •  Beechwood')
    mat.use_nodes=True
    g=Graph(mat.node_tree)
    # All quantities are in the local plume volume, before the prevailing wind
    # and individual chimney scales are applied. Density vanishes at its edges.
    pos=g.node('TexCoord').outputs['Object']
    sx,sy,z=g.node('SeparateXYZ',{0:pos}).outputs
    rng=g.node('ObjectInfo').outputs['Random']
    strength=g.remap(rng,.09,.914,.057,.112)
    drift=g.math('MULTIPLY',g.math('MULTIPLY',z,z),strength)
    amp=g.math('ADD',.11,g.math('MULTIPLY',.195,z))
    world=g.node('NewGeometry').outputs['Position']
    wind=g.node('Mapping',{'Vector':world},'West wind')
    for k in range(0,MAX_FRAME+18,16):
        key(wind.inputs['Location'],1+k,(-.0204*k,-.002*k,-.0374*k))
    turbulent=g.node('TexNoise',{'Vector':wind.outputs[0],'Scale':.595,'Detail':4.9,'Roughness':.629,'Distortion':.537},'Shear')
    warp=g.vmath('MULTIPLY',g.vmath('SUBTRACT',turbulent.outputs[1],.5),g.math('MULTIPLY',amp,2.31))
    xy=g.node('CombineXYZ',{0:g.math('SUBTRACT',sx,drift),1:sy,2:0})
    centre=g.vmath('ADD',xy.outputs[0],warp)
    dist=g.node('VectorMath',{0:centre},operation='LENGTH').outputs['Value']
    radial=g.remap(g.math('DIVIDE',dist,amp),.11,1.17,1,0,'Dissipation')
    fade=g.math('POWER',g.remap(z,0,7.36,1,0),2.05)
    mottled=g.remap(turbulent.outputs[0],.346,.701,.031,1.36)
    density=g.math('MULTIPLY',g.math('MULTIPLY',fade,radial),mottled)
    density=g.math('MULTIPLY',density,g.remap(rng,.069,.71,.316,2.52))
    scatter=g.node('VolumeScatter',{'Color':(.863,.841,.809),'Density':density,'Anisotropy':.218},'Water vapour')
    out=g.node('OutputMaterial',{'Volume':scatter.outputs[0]})
    g.arrange(out)
    if hasattr(mat,'cycles'):
        mat.cycles.volume_step_rate=.69
    return mat

def chimneys(points):
    mat=smoke()
    b=Batch()
    b.box((3.08,0,3.76),(9.19,5.31,7.6),mat)
    data=b.data('Chimney  •  Bounded plume')
    rng=Random(92042)
    for i,p in enumerate(points):
        s=rng.uniform(.881,1.726)
        ob=instance(data,'Hearth smoke  •  '+str(i+1),AIR,p,rng.uniform(.083,.467),(s*rng.uniform(.95,1.52),rng.uniform(.758,1.234),s*rng.uniform(.74,1.335)))
        ob.display_type='WIRE'
        ob.hide_select=True

def deform(ob,kind):
    mesh=ob.data
    if mesh.shape_keys: return
    xyz=np.empty((len(mesh.vertices),3),np.float32)
    mesh.vertices.foreach_get('co',xyz.ravel())
    x,y,z=xyz.T
    if kind in ('flag','pennant'):
        indices=[i for i,m in enumerate(mesh.materials) if m.name in ('canvas','red','green','blue')]
        eligible=np.zeros(len(xyz),dtype=bool)
        for face in mesh.polygons:
            if face.material_index in indices:
                eligible[np.asarray(face.vertices)]=True
        if kind=='flag':
            eligible&=(z>4.6)&(z<14.39)
        if not np.any(eligible):return
    if kind=='river': shelter,eddies=quayside(mesh,xyz)
    ob.shape_key_add(name='Rest')
    phase0=ob.location.x*1.826+ob.location.y*.683
    if kind in ('pennant','flag','wash'):
        phase0+=sum(map(ord,mesh.name))*.314
    for i in range(4 if kind=='river' else 2):
        coords=xyz.copy()
        phase=i*pi/2+phase0
        if kind in ('river','pool'):
            dt=np.sin(x*4.3+y*6.9+phase)*.016+np.cos(y*2.22-1.74*x+phase)*.023
            if kind=='pool':
                coords[:,2]+=np.where(z>.31,dt*.139+.002*np.sin(9.6*x-.74*y+phase),0)
            else:
                if i<2:
                    dt=dt*(1.-.743*shelter)+.0103*np.sin(1.883*y+.863*x+phase+np.sin(x*1.224-y*.711))
                else:
                    dt=eddies[i-2]+.0044*(1.-.588*shelter)*np.cos(-5.92*x+8.997*y+phase+.6*np.sin(x*1.72))
                coords[:,2]+=np.where(z>-2,dt,0)
            period=69 if i<2 else 37
        elif kind=='wash':
            q=np.clip((-z-.18)*.7,0,1)
            coords[:,1]+=q*(.173*np.sin(x*2.65-z*4.25+phase)+.041*np.cos(z*.77+phase))
            coords[:,2]+=q*.067*np.cos(x*2.65-z*4.25+phase)
            period=72+round(7*sin(phase0))
        else:
            q=np.where(eligible,np.clip((14.382-z)*.098,0,1),0)
            if kind=='pennant':
                q=np.where(eligible,np.clip(x*.672,0,1),0)
            coords[:,0]+=q*.139*np.sin(.864*z+phase)
            coords[:,1]+=q*.184*np.sin(3.646*x+.987*z+phase)
            period=77+round(14*cos(phase0)) if kind=='flag' else 58+round(11*cos(phase0))
        shape=ob.shape_key_add(name=('Swell','Chop','Eddy A','Eddy B')[i] if kind=='river' else ('Gust' if i else 'Leeward'))
        shape.data.foreach_set('co',coords.ravel())
        shape.slider_min=-1.
        shape.slider_max=1.
        for k in range(1,MAX_FRAME+15,9 if i<2 else 5):
            shape.value=(.782+.135*sin(k*.017+phase0)+.056*cos(k*.088+phase0))*sin(tau*k/period+i*pi/2)
            shape.keyframe_insert(data_path='value',frame=k)

def moving_elements():
    import hydraulics
    for ob in list(bpy.context.scene.objects):
        if ob.type!='MESH': continue
        if ob.data.name in hydraulics.FIELDS or ob.data.name.startswith('Workshop · Fountain'):
            hydraulics.animate(ob,MAX_FRAME)
        if ob.name.startswith('Canal  •  Current'): deform(ob,'river')
        if ob.name.startswith('Pool  •  Current'): deform(ob,'pool')
        if ob.name.startswith('Laundry  •'): deform(ob,'wash')
        if ob.name.startswith('Wind flag  •'): deform(ob,'pennant')
        if 'oak gate and iron guides' in ob.name or 'river sluice' in ob.name: deform(ob,'flag')

def build(plumes):
    moored_craft()
    chimneys(plumes)
    moving_elements()

def moored_craft():
    """Small heave of moored boats, plus the changing belly of the bow line."""
    rng=Random(84064)
    period_frames=24*43
    sc=bpy.context.scene
    line=next((ob for ob in sc.objects if ob.name.startswith('Lighter  •  Stern')),None)
    fender=next((ob for ob in sc.objects if ob.name.startswith('Lighter  •  Netted')),None)
    def repeat(owner):
        for layer in owner.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        curve.modifiers.new('CYCLES')
                        curve.update()
    for ob in tuple(sc.objects):
        if not ob.name.startswith(('Boat  •  ','Barge  •  ')) or abs(ob.location.z+1.65)>.18: continue
        is_main=line and (ob.location-line.location).length<.045
        warp=None
        if is_main:
            ob['Berth']='West market, standing warp'
            if fender:
                fender.parent=ob
                fender.location=(0,0,0)
            line.shape_key_add(name='Made fast')
            verts=np.empty((len(line.data.vertices),3),np.float32)
            line.data.vertices.foreach_get('co',verts.ravel())
            # Fairlead ring remains fixed. Hitches on the boat move with the hull.
            a=np.clip((verts[:,0]+3.93)/2.753,0.,1.)
            verts[:,2]+=.04*a*a*(3-2*a)
            warp=line.shape_key_add(name='Slack in the line',from_mix=False)
            warp.data.foreach_set('co',verts.ravel())
            warp.slider_min=-1.
        height=ob.location.z
        period=rng.randint(9,14)
        phase=rng.uniform(0,tau)
        amp=.0133 if ob.name.startswith('Barge') else .0173
        for i in range(0,period_frames+1,8):
            t=tau*i/period_frames
            offset=amp*(.731*sin(period*t+phase)+.385*cos((period+6)*t+phase)+.148*sin((period+19)*t+phase))
            ob.location.z=height+offset
            ob.keyframe_insert(data_path='location',index=2,frame=1+i)
            if warp:
                warp.value=offset/.04
                warp.keyframe_insert(data_path='value',frame=1+i)
            else:
                ob.rotation_euler.y=.0028*sin(period*t+phase)-.0015*cos((period+3)*t)
                ob.keyframe_insert(data_path='rotation_euler',index=1,frame=1+i)
        repeat(ob)
        if warp:repeat(line.data.shape_keys)

def quayside(mesh,points):
    """Subdued capillary waves in the lee, free stream in the channel."""
    from collections import defaultdict
    x,y,z=points.T
    inside=(y<261) if 'basin' in mesh.name else (y<53)
    west=np.where((y< -206.)&(x< -24),-45.,-24.) if 'basin' in mesh.name else -24.
    dist=np.minimum(abs(x-west),abs(x+10))
    if 'locks' in mesh.name:
        dist=np.where((x< -24.2)&(y> -421)&(y< -385),np.abs(np.abs(y+404)-np.where(x< -195,17,6)),dist)
    calm=np.where(inside,np.clip(1.26-dist*.651,0,1),0.)
    calm*=.865+.072*np.cos(1.231*x+1.953*y)+.063*np.sin(x*4.016-y*6.84)
    amp=.782+.218*np.sin(.5609*y+.371*x+np.cos(1.883*y))
    pts=np.where(z>-2)[0]
    xyz=points[pts]
    xyz[:,2]=-1.65+(z[pts]+1.65)*(1.-.681*calm[pts])*amp[pts]
    points[pts]=xyz
    mesh.vertices.foreach_set('co',points.ravel())
    mesh.update()
    attr=mesh.attributes.new('Shelter','FLOAT','POINT')
    attr.data.foreach_set('value',calm.astype(np.float32))
    # Local vertices indexed by 4 m bounding cells. Read actual pier and pile
    # origins back from the parapet meshes and use their scaled transforms.
    cells=defaultdict(list)
    relevant=pts[(np.abs(x[pts]+17)<21)&(abs(y[pts])<593)]
    for i,a,b in zip(relevant,np.floor(x[relevant]/4).astype(int),np.floor(y[relevant]/4).astype(int)):
        cells[int(a),int(b)].append(i)
    eddies=np.zeros((2,len(z)),dtype=np.float32)
    from mathutils import Vector
    from math import floor
    from kit import matrix
    def centre(px,py):
        a,b=floor(px/4),floor(py/4)
        ids=[i for u in [a-1,a,a+1] for v in [b-1,b,b+1] for i in cells[u,v]]
        if not ids:return
        dx=x[ids]-px
        dy=y[ids]-py
        r=np.hypot(dx,dy)
        polar=np.arctan2(dx,dy)
        band=np.sin(r*2.511+.19)*.0031+.0095
        phase=11.812*r+.68*np.cos(2.31*polar)+py*.861+dx*2.713
        val=band*np.exp(-r*1.741)
        eddies[0,ids]+=np.sin(phase)*val
        eddies[1,ids]+=np.cos(phase)*val
    for obj in bpy.context.scene.objects:
        if not obj.name.startswith(('Mooring  •  Canal','Wharf  •  Waterfront','Pier  •  ')):continue
        if abs(obj.location.x+17)>39 or abs(obj.location.y)>589:continue
        rot=matrix(obj.rotation_euler)
        if obj.name.startswith('Pier  •  '):
            for dy in (-2.2,2.2):
                pt=obj.location+rot@Vector((2.37,dy,0))
                centre(pt.x,pt.y)
        else:
            length=obj.dimensions.y if abs(rot[1][1])>.829 else obj.dimensions.x
            n=max(1,int(length/5.6))
            for k in range(n):
                loc=obj.location+rot@Vector((.16,length*((k+.39)/n-.5),0))
                centre(loc.x,loc.y)
    return calm,eddies
