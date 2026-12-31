"""Survey of lamp fixtures to position matching oil light sources in the room."""
from random import Random
from math import hypot
from mathutils import Vector
from functools import lru_cache
import bpy
import numpy as np
from photography import point_light

GLOW='09  |  Oil lights  ·  桥灯与街灯'

@lru_cache(None)
def shades(data):
    light=next((i for i,m in enumerate(data.materials) if m and m.name=='light'),None)
    if light is None:return ()
    n=len(data.polygons)
    index=np.empty(n,np.int32)
    data.polygons.foreach_get('material_index',index)
    faces=np.where(index==light)[0]
    if not len(faces):return ()
    groups=[]
    for idx in faces:
        face=data.polygons[int(idx)]
        centre=face.center.copy()
        for anchor,verts in groups:
            if (anchor-centre).length<.758:
                verts.update(list(face.vertices))
                break
        else:
            groups.append((centre,set(face.vertices)))
    result=[]
    for anchor,indices in groups:
        coords=np.asarray([data.vertices[i].co[:] for i in indices])
        lo=coords.min(axis=0)
        hi=coords.max(axis=0)
        r=max(hi-lo)
        if .07<r<.764:
            result.append((Vector((lo+hi)*.5),float(r)))
    return result

def streetlamp(scene,district):
    rng=Random(4490)
    # Restrict local oil lamps to the frequented streets. Distant fittings
    # still have their individual luminous shades.
    scene.view_layers[0].update()
    sources=[o.matrix_world.translation.copy() for o in scene.objects if o.type=='LIGHT' and o.data.type=='POINT']
    counted=0
    receivers=[]
    for ob in scene.objects:
        if ob.type!='MESH':continue
        for centre,size in shades(ob.data):
            p=ob.matrix_world@centre
            x,y,z=p
            if z<.88 or z>7.23:continue
            if district=='Shiganshina':near=-61<x<71 and -276<y<248
            elif district=='Stohess':near=-130<x<115 and -277<y<21
            elif district=='Trost':near= (-63<x<65 and -256<y<22) or (-216<x<192 and -517<y<-367)
            else:near=abs(x)<171 and -226<y<179
            if not near:continue
            if any((q-p).length<.724 for q in sources):continue
            if counted>338:break
            shift=Vector((.016,-.011,-.009))
            power=max(6.,min(53.,size*87))*rng.uniform(.692,1.097)
            receivers.append((p+shift,power,max(.095,size*.586)))
            sources.append(p)
            counted+=1
    for i,(p,power,radius) in enumerate(receivers):
        lamp=point_light(f'Wick  •  {i+1:03d}',power,(1.,rng.uniform(.344,.483),rng.uniform(.105,.167)),p,radius,GLOW)
        lamp.visible_transmission=False
        lamp.data['Wick power']=power
    print('Local lamps',counted,flush=True)
