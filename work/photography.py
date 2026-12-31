"""Lighting, lenses, atmosphere and render quality."""
from math import sin, cos, radians, pi
from mathutils import Vector
import bpy
from kit import Batch, group
from materials import Graph, TEX

CAMERAS='10  |  Cameras  ·  机位'
LIGHT='09  |  Daylight  ·  天光'
AIR='08  |  Atmosphere  ·  空气与炊烟'

def device(use_metal=True):
    prefs=bpy.context.preferences.addons['cycles'].preferences
    sc=bpy.context.scene
    sc.cycles.device='CPU'
    if not use_metal:
        return
    devices=prefs.get_devices_for_type('METAL')
    if any(d.type=='METAL' for d in devices):
        prefs.compute_device_type='METAL'
        for d in devices:
            d.use = d.type=='METAL'
        sc.cycles.device='GPU'
    print("Cycles compute",sc.cycles.device,flush=True)

def setup(scene=None,w=3840,h=1920,samples=144,exposure=.1):
    s=scene or bpy.context.scene
    s.render.engine='CYCLES'
    c=s.cycles
    c.samples=samples
    c.preview_samples=24
    c.use_denoising=True
    c.denoiser='OPENIMAGEDENOISE'
    c.denoising_input_passes='RGB_ALBEDO_NORMAL'
    c.denoising_prefilter='ACCURATE'
    c.denoising_use_gpu=False
    c.use_preview_denoising=True
    c.use_adaptive_sampling=True
    c.adaptive_threshold=.012 if samples>=64 else .028
    c.adaptive_min_samples=min(samples,16)
    c.max_bounces=8
    c.diffuse_bounces=3
    c.glossy_bounces=4
    c.volume_bounces=1
    c.transmission_bounces=6
    c.transparent_max_bounces=8
    c.use_light_tree=True
    c.caustics_reflective=False
    c.caustics_refractive=False
    c.sample_clamp_indirect=4.2
    c.blur_glossy=.8
    c.volume_biased=True
    c.volume_step_rate=1.17
    c.volume_max_steps=512
    c.preview_adaptive_min_samples=4
    s.render.resolution_percentage=100
    s.render.resolution_x=w
    s.render.resolution_y=h
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_depth='8'
    s.render.image_settings.color_mode='RGB'
    s.render.image_settings.compression=28
    s.render.film_transparent=False
    s.render.use_persistent_data=False
    s.render.dither_intensity=1.
    s.render.fps=24
    s.unit_settings.system='METRIC'
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=exposure
    s.view_settings.gamma=1
    return s

def lighting(azimuth=238,elevation=43,sky_strength=1.065,sun_strength=4.7,softness=.91):
    scene=bpy.context.scene
    world=bpy.data.worlds.new('Westwind  •  Afternoon Sky')
    scene.world=world
    world.use_nodes=True
    g=Graph(world.node_tree)
    coord=g.node('TexCoord').outputs['Generated']
    az=radians(azimuth)
    el=radians(elevation)
    # Align a full spherical illumination capture with its measured solar disc.
    orient=g.node('Mapping',{'Vector':coord,'Rotation':(0,0,radians(-34.19)-az)},'Orientation')
    path=TEX/'kloofendal_48d_partly_cloudy_puresky_4k.exr'
    env=g.node('TexEnvironment',{'Vector':orient.outputs[0]},'Sky radiance · 48°',image=bpy.data.images.load(str(path),check_existing=True))
    # The disc is sampled by a separate area sun, so bound the rest of the
    # dome to daylight values without double-counting the solar irradiance.
    upper=g.vmath('MINIMUM',env.outputs[0],6.5)
    tint=g.mul(upper,(.915,.98,1.01),name='Open sky')
    back=g.node('Background',{'Color':tint,'Strength':sky_strength},'Sky fill')
    output=g.node('OutputWorld',{'Surface':back.outputs[0]})
    g.arrange(output)
    light=bpy.data.lights.new('Sun  •  Butter and cobalt','SUN')
    light.energy=sun_strength
    light.angle=radians(softness)
    light.color=(1,.884,.76)
    ob=bpy.data.objects.new('Sun  •  From the river meadows',light)
    ray=Vector((cos(az)*cos(el),sin(az)*cos(el),sin(el)))
    ob.location=ray*188
    ob.rotation_euler=(-ray).to_track_quat('-Z','Y').to_euler()
    group(LIGHT).objects.link(ob)
    return ob

def atmosphere(density=.00035):
    if density<=0: return None
    mat=bpy.data.materials.new('Aerial perspective  •  aerosol')
    mat.use_nodes=True
    g=Graph(mat.node_tree)
    scatter=g.node('VolumeScatter',{'Color':(.67,.77,.88),'Density':density,'Anisotropy':.27},'Boundary layer')
    out=g.node('OutputMaterial',{'Volume':scatter.outputs[0]})
    g.arrange(out)
    b=Batch()
    b.box((0,0,124),(7200,7200,295),mat)
    ob=b.finish('Air  •  river valley',AIR)
    ob.display_type='WIRE'
    ob.hide_select=True
    return ob

def camera(name,eye,at,lens,focus=0,stop=8,shift=0,roll=0,clip=7000):
    cam=bpy.data.cameras.new(name)
    ob=bpy.data.objects.new(name,cam)
    ob.location=eye
    delta=Vector(at)-Vector(eye)
    orientation=delta.to_track_quat('-Z','Y')
    if roll:
        from mathutils import Quaternion
        orientation=orientation @ Quaternion((0,0,1),radians(roll))
    ob.rotation_euler=orientation.to_euler()
    cam.lens=lens
    cam.sensor_width=36
    cam.sensor_fit='HORIZONTAL'
    cam.shift_y=shift
    cam.clip_end=clip
    cam.clip_start=.06 if ob.location.z<60 else .35
    cam.display_size=.76 if ob.location.z<16 else 3.2
    cam.passepartout_alpha=1
    cam.dof.use_dof=focus is not None
    cam.dof.focus_distance=focus if focus else delta.length
    cam.dof.aperture_fstop=stop
    cam.dof.aperture_blades=9
    cam.dof.aperture_ratio=1.
    group(CAMERAS).objects.link(ob)
    return ob

def point_light(name,power,color,location,size=.12,collection=LIGHT):
    light=bpy.data.lights.new(name,'POINT')
    light.energy=power
    light.shadow_soft_size=size
    light.color=color
    ob=bpy.data.objects.new(name,light)
    ob.location=location
    # The physical wick is modelled. The auxiliary source must not form
    # a second bright sphere in polished or refracted lantern glass.
    if name.startswith(('Wick','Oil','Inspection','Market  •  Lamp','Lamp  •','Tallow','Quarry','Mitras •','South gate  •  Inner lantern','Tribunal  •  Entry','Wharf  •  Eaves lamp')):
        ob.visible_transmission=False
        ob.visible_glossy=False
    group(collection).objects.link(ob)
    return ob
