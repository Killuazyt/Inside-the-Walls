"""Physical sky and daylight continuity. All settings live on ordinary F-curves."""
from math import sin,cos,radians
from collections import namedtuple
from mathutils import Vector
import bpy
from materials import Graph,TEX

Sky=namedtuple('Sky','capture azimuth altitude sun strength temperature dome softness haze exposure lamps windows')
FILES={
    'clear':('kloofendal_48d_partly_cloudy_puresky_4k',-34.19),
    'cirrus':('kloofendal_38d_partly_cloudy_puresky_4k',-35.77),
    'west':('evening_road_01_puresky_2k',-34.45),
    'blue':('qwantani_dusk_1_puresky_2k',-34.28),
    'gold':('qwantani_sunset_puresky_2k',-35.86)
}
FORECAST={
    'zenith':Sky('clear',246,67,5.72,1.275,(1,.907,.775),(.904,.979,1.036),.729,.000413,.305,.132,.062),
    'west':Sky('clear',238,45,4.86,1.24,(1,.883,.768),(.938,.984,1.025),.87,.000433,.285,.112,.061),
    'east':Sky('clear',291,47,5.48,1.22,(1,.884,.76),(.915,.98,1.01),.91,.000419,.29,.102,.073),
    'south':Sky('clear',267,48,5.16,1.21,(1,.901,.778),(.923,.982,1.061),.762,.000332,.29,.162,.082),
    'winter':Sky('cirrus',312,36,5.18,1.239,(1,.824,.688),(.866,.967,1.116),.749,.000434,.19,.189,.098),
    'amber':Sky('west',221,18,6.81,.524,(1,.58,.286),(.798,.967,1.126),.719,.000583,.285,.33,.209),
    'morning':Sky('west',346,21,6.95,.489,(1,.657,.31),(.713,.947,1.127),.768,.000715,.376,.244,.254),
    'low':Sky('gold',154,10,6.68,.473,(1,.447,.143),(.854,.973,1.19),.556,.000636,.65,.631,.377),
    'last':Sky('gold',91,8,5.71,.469,(1,.493,.164),(.86,.97,1.16),.58,.00074,.665,.669,.376),
    'evening':Sky('blue',166,13,.34,.239,(1,.625,.295),(.63,.749,1.114),4.7,.000556,1.04,1.11,1.05),
    'dusk':Sky('blue',104,3,0,.115,(1,.538,.276),(.632,.776,1.113),3.7,.000664,1.94,1.346,1.159)
}

def paint(prop,path,value,frame):
    setattr(prop,path,value)
    if frame is not None: prop.keyframe_insert(data_path=path,frame=frame)

def sockets(sock,value,frame):
    if sock.type=='RGBA' and len(value)==3: value=(*value,1)
    paint(sock,'default_value',value,frame)

def add_sources(scene,captures):
    g=Graph(scene.world.node_tree)
    coord=g.node('TexCoord').outputs['Generated']
    orient=g.node('Mapping',{'Vector':coord},'Cloud bearing')
    current=None
    mixture={}
    for label in dict.fromkeys(captures):
        file=FILES[label][0]
        filepath=TEX/(file+'.exr')
        img=bpy.data.images.load(str(filepath),check_existing=True)
        layer=g.node('TexEnvironment',{'Vector':orient.outputs[0]},file,image=img)
        if current is None:
            current=layer.outputs[0]
        else:
            current=g.mix(current,layer.outputs[0],0,name='Weather  •  '+label)
            mixture[label]=current.node.inputs[0]
    clipped=g.vmath('MINIMUM',current,8.67)
    correction=g.mul(clipped,(1,1,1),name='Skylight')
    back=g.node('Background',{'Color':correction,'Strength':1.},'Radiance')
    g.arrange(g.node('OutputWorld',{'Surface':back.outputs[0]}))
    return orient.inputs['Rotation'],mixture,correction.node.inputs[2],back.inputs['Strength']

def warm_lamps():
    # Scale the radiance of flame and warm glazed windows separately from
    # the global exposure, leaving the geometry and all light paths intact.
    lights=bpy.data.materials.get('light')
    if lights:
        nt=lights.node_tree
        bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        strength=bs.inputs['Emission Strength']
        node=nt.nodes.get('Lamplighter')
        if not node and strength.links:
            node=nt.nodes.new('ShaderNodeMath')
            node.name='Lamplighter'
            node.label='Oil lamp'
            node.operation='MULTIPLY'
            old=strength.links[0].from_socket
            nt.links.new(old,node.inputs[0])
            node.inputs[1].default_value=1.
            nt.links.new(node.outputs[0],strength)
            node.hide=True
            g=object.__new__(Graph)
            g.nodes=nt.nodes
            g.arrange(next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'))
        if node: yield 'oil',node.inputs[1]
    windows=bpy.data.materials.get('glow')
    if windows:
        bs=next(n for n in windows.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        yield 'window',bs.inputs['Emission Strength']

class SkyRig:
    def __init__(self,scene,skies):
        self.scene=scene
        self.sun=next(ob for ob in scene.objects if ob.type=='LIGHT' and ob.data.type=='SUN')
        self.bearing,self.mixture,self.tint,self.radiance=add_sources(scene,[k.capture for k in skies])
        self.lights=list(warm_lamps())
        self.fittings=[l for l in bpy.data.lights if 'Wick power' in l]
        self.haze=None
        for m in bpy.data.materials:
            if m.name.startswith('Aerial perspective'):
                self.haze=m.node_tree.nodes['Volume Scatter'].inputs['Density']

    def set(self,sky,frame=None):
        az=radians(sky.azimuth)
        el=radians(sky.altitude)
        ray=Vector((cos(az)*cos(el),sin(az)*cos(el),sin(el)))
        paint(self.sun,'rotation_euler',(-ray).to_track_quat('-Z','Y').to_euler(),frame)
        paint(self.sun.data,'energy',sky.sun,frame)
        paint(self.sun.data,'angle',radians(sky.softness),frame)
        paint(self.sun.data,'color',sky.temperature,frame)
        sockets(self.bearing,(0,0,radians(FILES[sky.capture][1])-az),frame)
        for capture,sock in self.mixture.items():
            sockets(sock,float(capture==sky.capture),frame)
        sockets(self.tint,sky.dome,frame)
        sockets(self.radiance,sky.strength,frame)
        if self.haze: sockets(self.haze,sky.haze,frame)
        paint(self.scene.view_settings,'exposure',sky.exposure,frame)
        for key,sock in self.lights: sockets(sock,sky.lamps if key=='oil' else sky.windows,frame)
        factor=max(.016,min(1.14,(sky.lamps-.19)*.624))
        for light in self.fittings:
            paint(light,'energy',factor*light['Wick power'],frame)

def schedule(scene,config):
    rigs=[FORECAST[label] if isinstance(label,str) else label for frame,label in config]
    rig=SkyRig(scene,rigs)
    for (frame,_),values in zip(config,rigs):
        rig.set(values,frame)
    owners=[scene,scene.world.node_tree,rig.sun,rig.sun.data,*rig.fittings]
    if rig.haze: owners.append(rig.haze.id_data)
    owners.extend(socket.id_data for _,socket in rig.lights)
    # Set the interpolation on the generated animation clips explicitly.
    # In recent versions RNA key insertion can ignore UI default preferences.
    for owner in owners:
        ad=owner.animation_data
        if not ad or not ad.action: continue
        for layer in ad.action.layers:
            for strip in layer.strips:
                curves=strip.channelbag(ad.action_slot)
                if not curves: continue
                for curve in curves.fcurves:
                    for point in curve.keyframe_points:
                        point.interpolation='CONSTANT'
    scene.frame_set(config[0][0])
    return rig
