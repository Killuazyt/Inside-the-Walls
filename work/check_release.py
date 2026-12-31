"""Re-open only. Verify image packing, take order, animation, and nearby obstructions."""
from pathlib import Path
import sys,bpy,json,math,os,hashlib,collections
import numpy as np
from mathutils import Vector
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT/'vendor')]
from reels import REELS,SLATE
import weather

scene=bpy.context.scene
region=scene['District']
packed='--packed' in sys.argv
source=Path(bpy.data.filepath)
name=source.stem
geo=region=='Atlas'
issues=[]
def ensure(truth,msg):
    if not truth:issues.append(msg)
filemaps=[i for i in bpy.data.images if i.source=='FILE' and i.type!='RENDER_RESULT' and i.filepath]
if packed:
    ensure(all(im.packed_file for im in filemaps),'missing images '+str([i.name for i in filemaps if not i.packed_file]))
    for im in filemaps:
        ensure(im.has_data or im.size[0]>0,'cannot read '+im.name)
    remaining=list(bpy.utils.blend_paths(absolute=True,packed=False))
    if remaining:print('Non-packed refs',remaining[:5])
    ensure(not any(p for p in remaining if p.strip()),'Non-packed external dependencies')
ensure(len(bpy.data.libraries)==0,'external libraries')
ensure(scene.render.engine=='CYCLES','engine')
ensure(scene.unit_settings.scale_length==(1000 if geo else 1),'unit')
ensure(scene.render.resolution_x>=3840,'resolution')
ensure(not scene.render.use_simplify,'simplify')
ensure(scene.render.image_settings.color_depth=='16','16 bit setting')
ensure(scene.render.fps==24,'frame rate')
ensure(any(text.name.startswith('00') for text in bpy.data.texts),'notebook')
ensure(not any(text.use_module for text in bpy.data.texts),'script text')
objs=list(scene.objects)
cameras=[o for o in objs if o.type=='CAMERA']
meshes=[o for o in objs if o.type=='MESH']
distinct={o.data for o in meshes}
tris=sum(len(m.loop_triangles) for m in distinct)
expanded=sum(len(o.data.loop_triangles) for o in meshes)
drivers=[o.name for o in [*objs,*bpy.data.materials,*bpy.data.meshes] if o.animation_data and o.animation_data.drivers]
gates=[o for o in scene.objects if 'sliding leaf' in o.name]
marks=sorted(scene.timeline_markers,key=lambda m:m.frame)
step=96 if geo else 120
ensure(len(marks)==len(cameras)==(21 if geo else len(REELS[region])),'camera count')
ensure(len(marks)*step==scene.frame_end,'timeline length')
ensure((scene.frame_current,scene.camera)==(1,marks[0].camera),'starts on first take')
ensure(len(gates)==(0 if geo or region=='Mitras' else 3),'gate count')
counts=collections.Counter()
for o in meshes:
    if o.get('Airborne cinder') and o.animation_data:counts['Cinders']+=1
    if o.modifiers.get('Jet flight | Ballistic droplets'):
        counts['Ballistic drops']+=1
        m=o.modifiers.get('Jet flight | Ballistic droplets')
        ensure(m.node_group and m.show_render and m.show_viewport,'inert jets '+o.name)
    if o.data.shape_keys:
        key=o.data.shape_keys
        if key.animation_data: counts[key.key_blocks[1].name]+=1
    if o.name.startswith(('Boat  •  ','Barge  •  ')) and o.animation_data:counts['Boats']+=1
if not geo:
    ensure(bool(counts),'no moving elements')
    if region!='Mitras':
        ensure(counts.get('Boats',0)>1 and counts.get('Swell',0)>=1,'water movement')
        ensure(counts.get('Leeward',0)>1,'flag movement')
    if region in ('Stohess','Mitras','Shiganshina'):ensure(counts.get('Jet A',0)>0,'fountain')
if '--v3' in sys.argv:
    ensure(not drivers,'animation driver')
    if region in ('Shiganshina','Stohess','Mitras'):ensure(counts['Ballistic drops']>=1,'droplet graph')
    if region in ('Shiganshina','Trost'):
        cinders=[ob for ob in scene.objects if ob.get('Airborne cinder')]
        ensure(len(cinders)==(12 if region=='Shiganshina' else 36),'firebrands')
        samples=[]
        start=2641 if region=='Shiganshina' else 1561
        for f in range(start,start+120):
            scene.frame_set(f)
            state=np.array([(o.location.z,o.scale.x) for o in cinders])
            if samples:
                prev=samples[-1]
                alive=(state[:,1]>1e-5)&(prev[:,1]>1e-5)
                ensure(np.all(state[alive,0]>prev[alive,0]-1e-6),'spark reset '+str(f))
            samples.append(state)
        print('Peak simultaneous live cinders',max(sum(t[:,1]>.11) for t in samples))
        scene.frame_set(1)
skip={'WIRE','BOUNDS'}
def near(eye,orient):
    # Measure against the evaluated local triangles at the tested frame.
    deps=bpy.context.evaluated_depsgraph_get()
    forward=orient@Vector((0,0,-1));up=orient@Vector((0,1,0));right=orient@Vector((1,0,0))
    candidates=[]
    for o in meshes:
        if o.hide_render or o.display_type in skip or not len(o.data.polygons):continue
        p=o.matrix_world.inverted_safe()@eye
        a,b=o.bound_box[0],o.bound_box[6]
        margin=.653/max(.001,min(abs(s) for s in o.scale))
        if a[0]-margin>p.x or b[0]+margin<p.x or a[1]-margin>p.y or b[1]+margin<p.y or a[2]-margin>p.z or b[2]+margin<p.z:continue
        candidates.append(o)
    found=[]
    dirs=[forward,(forward+.366*right).normalized(),(forward-.366*right).normalized(),(forward+.146*up).normalized(),(forward-.146*up).normalized()]
    for o in candidates:
        inv=o.matrix_world.inverted_safe()
        local=inv@eye
        for d in dirs:
            direction=(inv.to_3x3()@d).normalized()
            ok,loc,norm,face=o.ray_cast(local,direction,distance=.51/max(.0001,min(abs(s) for s in o.scale)),depsgraph=deps)
            if ok:
                dist=((o.matrix_world@loc)-eye).length
                if dist<.51:found.append((round(dist,4),o.name))
    return sorted(found)[:2]

report=[]
probes=(0,step//2,step-1) if '--dense' not in sys.argv else (0,step//5,step*2//5,step//2,step*3//5,step*4//5,step-1)
sun=next(o for o in scene.objects if o.type=='LIGHT' and o.data.type=='SUN')
scene.frame_set(1)
for i,m in enumerate(marks):
    cam=m.camera
    ensure(m.frame==i*step+1,'missing cut')
    positions=[]; obstructions=[]
    for offset in probes:
        scene.frame_set(m.frame+offset)
        ensure(scene.camera==cam,'wrong cut at '+str(m.frame+offset))
        if not geo:
            spec=REELS[region][i]
            sky=weather.FORECAST[spec.sky]
            ev=sky.exposure if spec.exposure is None else spec.exposure
            ensure(abs(scene.view_settings.exposure-ev)<.0001,'exposure at '+str(m.frame+offset))
            ensure(abs(sun.data.energy-sky.sun)<.0001,'sun at '+str(m.frame+offset))
        eye=cam.matrix_world.translation
        ori=cam.matrix_world.to_quaternion()
        positions.append([round(float(v),6) for v in eye])
        if not geo and '--fast' not in sys.argv:
            q=near(eye,ori)
            if q:obstructions.append([offset,q])
        if not offset:
            aperture=cam.data.dof.aperture_fstop
            focus=cam.data.dof.focus_distance
            direction=ori@Vector((0,0,-1))
            rotation=[round(float(v),9) for v in ori]
            shift=round(cam.data.shift_y,8)
            focus_on=cam.data.dof.use_dof
            ev_start=scene.view_settings.exposure
            sensor=cam.data.sensor_width
            ensure(abs(sensor-36.)<.0001 and cam.data.sensor_fit=='HORIZONTAL','unexpected sensor')
    if not geo:ensure(positions[0]!=positions[-1],'stationary camera '+cam.name)
    if obstructions: print('Check',cam.name,obstructions,flush=True)
    label=m.name.split(' · ',1)[-1] if not geo else m.name.split('|')[-1].strip()
    report.append(dict(number=i+1,name=label,frame=m.frame,focus=round(focus,3),stop=round(aperture,2),
                       lens=round(cam.data.lens,4),positions=positions,direction=list(direction),
                       quaternion=rotation,shift=shift,focus_on=focus_on,focus_end=round(cam.data.dof.focus_distance,4),
                       quaternion_end=[round(float(v),9) for v in ori],sensor=sensor,
                       exposure=round(scene.view_settings.exposure,4),light=cam.get('Time of day',''),
                       survey=cam.get('Survey',0),near=obstructions))
if region=='Mitras':
    import hoist
    car=scene.objects[hoist.LOADED]
    start=next(m.frame for m in marks if m.camera.get('Survey')==50)
    heights=[]
    for k in range(0,240,4):
        scene.frame_set(start+k);heights.append(car.matrix_world.translation.z)
    scene.frame_set(start+239);heights.append(car.matrix_world.translation.z)
    ensure(abs(heights[-1]-heights[0]-2.5)<.0001 and min(np.diff(heights))>-.0001,'hoist stroke')
report_path=ROOT/'checks'
if '--edition' in sys.argv and region in ('Shiganshina','Trost','Stohess'):
    from verify_gate import readback
    scene.frame_set(1)
    readback(scene)

report_path.mkdir(exist_ok=True)
report_data=dict(file=source.name,size=source.stat().st_size,district=region,scale=scene.unit_settings.scale_length,
                 width=scene.render.resolution_x,height=scene.render.resolution_y,frame_end=scene.frame_end,
                 objects=len(objs),cameras=len(cameras),meshes=len(distinct),materials=len(bpy.data.materials),
                 sky_baked=False,unique=tris,including_instances=expanded,drivers=drivers,motion=counts,check=issues,
                 lights=len([o for o in objs if o.type=='LIGHT']),gates=[o.name for o in gates],timeline=report,
                 packed=packed,maps=[i.name+'|'+Path(i.filepath).name for i in filemaps],
                 atlas_facts={k:scene[k] for k in ('Town parcels','Agricultural parcels','Farmyards') if k in scene})
print(region,len(cameras),'shots /',len(filemaps),'images',sum(1 for im in filemaps if im.packed_file),'packed /',len(objs),'objects /',expanded,'triangles, evaluated',dict(counts),'issues',issues,flush=True)
(report_path/(name+'.json')).write_text(json.dumps(report_data,indent=1,ensure_ascii=False))
assert not issues
