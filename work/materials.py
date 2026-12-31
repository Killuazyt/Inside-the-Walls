"""Shared surface library. UV scale in metres, scene-linear tint per face."""
from pathlib import Path
import bpy
from math import pi

TEX=Path(__file__).resolve().parent / 'tex'
# Nominal solar reflectance in display RGB, microsurface roughness and metal fraction.
BASE={
    'quaystone':('8d8679',.777,0),'dockoak':('674833',.689,0),
    'plaster':('d9cbb3',.83,0),'ochre':('c99a65',.82,0),'rose':('c27e66',.83,0),
    'lime':('c7c4b8',.84,0),'sage':('98a08b',.83,0),'flaking':('bba489',.84,0),
    'rubble':('a08e79',.87,0),'brick':('9a5c43',.78,0),'ashlar':('9f9789',.83,0),
    'wall':('b1ab9c',.82,0),'stone':('998f80',.77,0),'sandstone':('bea98b',.77,0),
    'granite':('69665e',.72,0),'moss':('596036',.8,0),'paving':('817970',.73,0),
    'dirt':('82694e',.89,0),'grass':('70733c',.88,0),'bark':('524133',.94,0),
    'leaf':('62742b',.55,0),'blossom':('efdcbe',.63,0),'soil':('54402f',.93,0),
    'timber':('523422',.69,0),'wood':('845737',.64,0),'oak':('ab7e50',.71,0),
    'plank':('8c6748',.76,0),'char':('33241d',.8,0),'shutter':('435f59',.61,0),
    'russet':('74362b',.67,0),'paint':('d3c6ae',.68,0),'tile':('a45536',.77,0),
    'slate':('666363',.68,0),'clay':('9e5133',.76,0),'soot':('444443',.77,0),
    'pottery':('ad633b',.57,0),'ceramic':('dcd2b7',.27,0),
    'iron':('3b3630',.56,.68),'steel':('93928c',.38,.81),'brass':('b4844c',.44,.81),
    'copper':('627e70',.58,.44),'rust':('804a2d',.83,.24),'rope':('a37f52',.86,0),
    'canvas':('d5c3a2',.78,0),'red':('962d26',.79,0),'blue':('3e5972',.77,0),
    'green':('525f35',.77,0),'leather':('5c3824',.5,0),'straw':('c39951',.88,0),
    'glass':('29302f',.12,.08),'glow':('986b41',.19,.15),'light':('ffc777',.22,0),
    'black':('140f0b',.96,0),'white':('e6dfd1',.7,0),'gold':('daa64a',.35,.85),
    'fruit':('d9d1c2',.37,0),'bread':('ab642e',.79,0),'sack':('978463',.87,0),
    'spray':('96acb0',.048,0),'water':('28504c',.065,0),'puddle':('594432',.09,0),'mud':('6a5445',.76,0),
    'gravel':('8e7c69',.88,0),'field':('768141',.9,0),'wheat':('b19656',.8,0),
    'reed':('98934f',.64,0),'shingle':('8d7963',.82,0),'lichen':('838455',.9,0),
    'flame':('ffd197',.4,0),'tallow':('d5bc90',.54,0),'rill':('aea08c',.63,0),
    'basalt':('5e5f5b',.69,0),'vault':('776656',.8,0),'gate':('736153',.82,0),
    'lacquer':('20353f',.27,0),'clear':('fcfdfb',.069,0),'marble':('ede5d6',.246,0),
    'foil':('fafaf6',.74,0),'sail':('bfb39d',.78,0),'crumb':('e0bf87',.91,0),
}
# map, mean image color (linear approximation), UV tile width, normal strength
MAPS={}
def mapped(keys,archive,mean,size,strength):
    for key in keys.split():
        MAPS[key]=(archive,mean,size,strength)

mapped('plaster lime sage rose ochre','grey_plaster_03',(.335,.26,.172),2.79,.75)
mapped('flaking','worn_plaster_wall',(.206,.177,.13),3.6,.94)
mapped('rubble','plaster_stone_wall_02',(.31,.255,.193),2.8,.98)
mapped('ashlar','white_sandstone_blocks_02',(.47,.395,.30),3.84,1)
mapped('brick','medieval_red_brick',(.24,.14,.09),2.23,.99)
mapped('vault','castle_wall_varriation',(.265,.226,.161),2.93,1.12)
mapped('wall','rough_plaster_brick_04',(.24,.19,.138),9.6,.84)
mapped('stone granite sandstone basalt rill clay shingle quaystone','rough_plaster_brick_04',(.24,.19,.138),1.55,.68)
mapped('moss lichen','mossy_rock',(.17,.164,.109),1.42,.96)
mapped('paving','cobblestone_floor_03',(.20,.18,.131),1.91,1.06)
mapped('gravel','cobblestone_floor_001',(.205,.19,.152),2.07,1.1)
mapped('dirt soil mud','brown_mud_dry',(.19,.11,.052),2.32,1)
mapped('grass field wheat','grass_ground',(.17,.128,.055),2.6,.8)
mapped('timber wood oak char shutter russet paint dockoak','rough_wood',(.155,.13,.101),(.65,1.14),.73)
mapped('plank','wooden_planks',(.225,.14,.085),1.84,.99)
mapped('bark','bark_brown_02',(.135,.105,.064),1.38,.97)
mapped('tile','clay_roof_tiles_03',(.295,.105,.041),2.56,1)
mapped('slate','roof_slates_02',(.299,.26,.2),2.4,.92)
mapped('red green canvas blue sack sail','rough_linen',(.3,.42,.63),.52,.61)
mapped('rust','rusty_metal_02',(.43,.30,.14),1.1,.58)

def rgb(hex_code):
    def comp(v):
        v=int(v,16)/255
        return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
    return tuple(comp(hex_code[i:i+2]) for i in (0,2,4))

def vec(v):
    return (v,v,v) if isinstance(v,(float,int)) else tuple(v)[:3]

def texture(archive,tag):
    for size in ('4k','2k','1k'):
        p=TEX / f'{archive}_{tag}_{size}.jpg'
        if p.exists():
            image = bpy.data.images.load(str(p), check_existing=True)
            if tag!='diff' and image.colorspace_settings.name!='Non-Color':
                image.colorspace_settings.name='Non-Color'
            return image
    raise FileNotFoundError((archive,tag))

class Graph:
    def __init__(self,tree):
        self.tree=tree
        self.nodes=tree.nodes
        self.nodes.clear()

    def put(self,inp,v):
        if isinstance(v,bpy.types.NodeSocket):
            self.tree.links.new(v,inp)
        elif v is not None:
            if inp.type=='RGBA':
                v=(*vec(v),1)
            elif inp.type=='VECTOR':
                v=vec(v)
            inp.default_value=v

    def node(self,kind,inputs=None,label='',**opts):
        n=self.nodes.new('ShaderNode'+kind)
        if label: n.label=label
        for k,v in opts.items():
            setattr(n,k,v)
        if inputs:
            for k,v in inputs.items():
                self.put(n.inputs[k],v)
        return n

    def math(self,op,a,b=0,clamp=False):
        return self.node('Math',{0:a,1:b},operation=op,use_clamp=clamp).outputs[0]

    def vmath(self,op,a,b=0):
        return self.node('VectorMath',{0:a,1:b},operation=op).outputs[0]

    def mix(self,a,b,t,mode='MIX',name=''):
        return self.node('MixRGB',{0:t,1:a,2:b},name,blend_type=mode).outputs[0]

    def mul(self,a,b,weight=1,name=''):
        return self.mix(a,b,weight,'MULTIPLY',name)

    def noise(self,xyz,scale,detail=3,rough=.62,dist=0,name=''):
        return self.node('TexNoise',{'Vector':xyz,'Scale':scale,'Detail':detail,'Roughness':rough,'Distortion':dist},name).outputs[0]

    def remap(self,value,lo,hi,a=0,b=1,name=''):
        return self.node('MapRange',{0:value,1:lo,2:hi,3:a,4:b},name).outputs[0]

    def bump(self,height,dist,strength,previous=None):
        return self.node('Bump',{'Height':height,'Strength':strength,'Distance':dist,'Normal':previous}).outputs[0]

    def sample(self,archive,tag,uv):
        img=texture(archive,tag)
        return self.node('TexImage',{'Vector':uv},archive+' · '+tag,image=img).outputs[0]

    def arrange(self,output):
        # Respect the direction of data flow and keep all node groups editable.
        levels={}
        def visit(node,depth):
            if levels.get(node,-1)>=depth: return
            levels[node]=depth
            for i in node.inputs:
                for l in i.links:
                    visit(l.from_node,depth+1)
        visit(output,0)
        cursor={}
        for n,col in levels.items():
            n.location=(-col*306,cursor.get(col,360))
            if n.type=='TEX_IMAGE':
                n.width=245
            if n.type in {'MATH','VECT_MATH','MIX_RGB','COMBXYZ','SEPXYZ'}:
                n.hide=True
                h=88
            else:
                h=170+23*len(n.inputs)
                if n.type=='TEX_IMAGE': h=390
                if n.type=='TEX_NOISE': h=445
                if n.type=='BSDF_PRINCIPLED': h=710
            cursor[col]=n.location.y-h
            n.select=False

def dressed_wall(g,color,normal,uv,world,z):
    # Weathered, shallow staggered joints. Slight distortion of the mortar
    # keeps the long runs from reading as a regular computer grid.
    warp=g.node('TexNoise',{'Vector':world,'Scale':1.8,'Detail':4,'Roughness':.72},'Crumbling arris').outputs['Color']
    point=g.vmath('ADD',uv,g.vmath('MULTIPLY',warp,.092))
    bond=g.node('TexBrick',{'Vector':point,'Scale':1.,'Mortar Size':.025,'Mortar Smooth':.77,
           'Brick Width':3.75,'Row Height':1.65,'Color1':(.85,.84,.81),'Color2':(1.09,1.08,1.1),
           'Mortar':(.32,.292,.271)},'Limestone bond • 3.75 × 1.65 m',offset=.5,offset_frequency=2)
    color=g.mul(color,bond.outputs[0],.92)
    normal=g.bump(bond.outputs[0],.046,.88,normal)
    veins=g.noise(g.vmath('MULTIPLY',world,(1.72,1.72,.075)),1,5,.64,.22,'Winter rain')
    streaks=g.remap(veins,.27,.74,.60,1.18)
    clumps=g.noise(world,.142,5,.64,.16,'Lime leaching')
    color=g.mul(color,streaks,g.remap(clumps,.18,.63,.19,1))
    # Course-dependent moisture at the foot and metal oxide runoff at top.
    wear=g.noise(g.vmath('MULTIPLY',world,(.116,.116,.021)),.964,5,.682,.193,'Buttress runoff')
    spread=g.math('MULTIPLY',g.remap(wear,.209,.794,2.41,16.3),g.remap(veins,.251,.742,1.23,.795))
    top=g.remap(g.math('ADD',z,spread),49.,56.32,.0,1.)
    filaments=g.noise(g.vmath('MULTIPLY',world,(4.26,4.26,.163)),1.27,4,.67,.17,'Rain grooves')
    oxide=g.math('MULTIPLY',top,g.remap(g.math('ADD',filaments,g.math('MULTIPLY',wear,.937)),1.027,1.323,.0,.962))
    color=g.mul(color,(.462,.392,.336),oxide)
    foot=g.remap(g.math('SUBTRACT',z,g.math('MULTIPLY',veins,5)),-2,4,1,0)
    color=g.mul(color,(.56,.58,.49),foot)
    color=g.mul(color,g.remap(veins,.24,.61,.49,1.05),top)
    color=g.mul(color,g.remap(clumps,.22,.79,.66,1.14))
    wash=g.noise(g.vmath('MULTIPLY',world,(.09,.09,.211)),1.1,6,.74,.34,'Discolored lime')
    color=g.mul(color,g.remap(wash,.18,.69,.63,1.17))
    stain=g.remap(g.math('ADD',veins,g.math('MULTIPLY',wash,.54)),.82,.957,0,.7)
    color=g.mul(color,(.69,.61,.5),stain)
    # Algae grow on the limestone in discontinuous sprays close to damp buttress feet.
    spread=g.noise(g.vmath('MULTIPLY',world,(.74,.74,1.01)),.66,6,.69,.26,'Ground ivy')
    extent=g.math('ADD',g.math('MULTIPLY',spread,3.5),g.math('MULTIPLY',wash,6))
    base_tide=g.math('SUBTRACT',z,extent)
    moss=g.math('MULTIPLY',g.remap(base_tide,-4.46,-1.96,.98,0),g.remap(spread,.41,.61,.07,.83))
    color=g.mul(color,(.239,.347,.137),moss)
    return color,normal

def splash(g,key,world,uv,color,normal,rough):
    # A broken wet line on the timber piles and masonry, above a darker submerged course.
    z=g.node('SeparateXYZ',{0:world}).outputs[2]
    ripple=g.noise(world,4.3,5,.73,.474,'Impacts')
    tide=g.noise(g.vmath('MULTIPLY',world,(1.64,1.64,.911)),.46,5,.74,.42,'Splash')
    pocks=g.noise(world,26.1,4,.71,.41,'Pores')
    low=g.math('ADD',g.math('MULTIPLY',ripple,.219),g.math('MULTIPLY',tide,.714))
    irregular=g.math('SUBTRACT',z,low)
    wet=g.remap(irregular,-2.143,-1.274,.986,.0)
    rim=g.remap(irregular,-2.046,-1.751,1,.0)
    color=g.mul(color,(.388,.401,.397),wet)
    color=g.mul(color,g.remap(ripple,.17,.78,.688,1.201))
    breakup=g.math('ADD',ripple,g.math('MULTIPLY',pocks,.517))
    moss=g.math('MULTIPLY',g.remap(breakup,.637,.931,.015,1.),rim)
    if key=='quaystone':
        lichen=g.sample('mossy_rock','diff',g.vmath('MULTIPLY',uv,1.34))
        color=g.mix(color,g.mul(lichen,(.327,.477,.249)),moss)
        normal=g.bump(moss,.023,.772,normal)
        spray=g.noise(g.vmath('MULTIPLY',world,(4.16,4.16,.53)),.96,4,.68,.47,'Rust')
        color=g.mul(color,(.487,.301,.223),g.remap(spray,.591,.73,.0,.712))
    else:
        color=g.mul(color,(.627,.721,.374),moss)
    rough=g.mix(rough,g.remap(pocks,.338,.716,.143,.412),wet)
    return color,normal,rough

def water(g,bs,world,out,key):
    # Two wavelengths of capillary ripples on top of the modelled long waves.
    if key=='spray':
        g.put(bs.inputs['Base Color'],(.967,.999,.994))
        g.put(bs.inputs['Transmission Weight'],.994)
        g.put(bs.inputs['IOR'],1.333)
        g.put(bs.inputs['Roughness'],.051)
        g.put(bs.inputs['Normal'],g.bump(g.noise(world,51,2.3,.637,.38),.00214,.38))
        return
    if key=='water':
        mapping=g.node('Mapping',{'Vector':world},'Drift of capillary waves')
        for k in range(0,4071,70):
            socket=mapping.inputs['Location']
            socket.default_value=(-.001647*k,.00319*k,-.000199*k)
            socket.keyframe_insert(data_path='default_value',frame=k+1)
        world=mapping.outputs[0]
    w=g.vmath('MULTIPLY',world,(1.27,3.82,1))
    swell=g.noise(w,2.25,3,.56,.54,'Wake')
    ripple=g.noise(g.vmath('MULTIPLY',world,(.92,2.13,1)),22,2,.62,.1,'Capillary ripples')
    shelter=g.node('Attribute',label='Quay shelter',attribute_name='Shelter').outputs['Fac']
    small=g.remap(shelter,0,1,.229,.103)
    wave=g.remap(shelter,0,1,.292,.089)
    normal=g.bump(ripple,.002,small)
    normal=g.bump(swell,.0154,wave if key=='water' else .075,normal)
    g.put(bs.inputs['Normal'],normal)
    g.put(bs.inputs['Base Color'],(.88,.965,.953) if key=='water' else (.96,.937,.87))
    g.put(bs.inputs['Transmission Weight'],1.)
    g.put(bs.inputs['IOR'],1.333)
    g.put(bs.inputs['Roughness'],.043 if key=='water' else .072)
    if key=='water':
        volume=g.node('VolumePrincipled',{'Color':(.056,.115,.104),'Density':.98,'Anisotropy':.26,
                         'Absorption Color':(.022,.461,.402)},'Sediment • scattering and absorption')
        volume.inputs['Density Attribute'].default_value=''
        g.put(out.inputs['Volume'],volume.outputs[0])

def get(key):
    old=bpy.data.materials.get(key)
    if old: return old
    if key not in BASE:
        raise KeyError('Unknown material '+key)
    hex_code,rough,metal=BASE[key]
    albedo=rgb(hex_code)
    mat=bpy.data.materials.new(key)
    mat.diffuse_color=(*albedo,1)
    mat.roughness=rough
    mat.metallic=metal
    mat.use_nodes=True
    g=Graph(mat.node_tree)
    out=g.node('OutputMaterial')
    bs=g.node('BsdfPrincipled',{'Metallic':metal,'Roughness':rough},key.title())
    g.put(out.inputs['Surface'],bs.outputs['BSDF'])
    world=g.node('NewGeometry').outputs['Position']
    if key in ('water','puddle','spray'):
        water(g,bs,world,out,key)
        g.arrange(out)
        return mat
    color=albedo
    normal=None
    uv=None
    if key in MAPS:
        source,mean,scale,strength=MAPS[key]
        uv=g.node('TexCoord').outputs['UV']
        sx,sy=(scale,scale) if isinstance(scale,(float,int)) else scale
        scaled=g.vmath('MULTIPLY',uv,(1/sx,1/sy,1))
        if key in ('ashlar','quaystone','stone','sandstone','granite','basalt','vault','brick'):
            # Offset horizontal sampling on reused masonry. Keep every bed joint
            # at its surveyed height around the entire arcade.
            random=g.node('ObjectInfo').outputs['Random']
            jump=g.node('CombineXYZ',{0:g.math('MULTIPLY',random,3.618)},'Masonry phase').outputs[0]
            scaled=g.vmath('ADD',scaled,jump)
        diff=g.sample(source,'diff',scaled)
        normal_map=g.sample(source,'nor_gl',scaled)
        norm=g.node('NormalMap',{'Strength':strength,'Color':normal_map},'Surveyed surface')
        normal=norm.outputs[0]
        modulation=tuple(a/m for a,m in zip(albedo,mean))
        color=g.mul(diff,modulation)
        if key in {'wall','stone','granite','sandstone','clay','rill','basalt'}:
            color=g.mix(color,albedo,.74 if key=='wall' else .27)
        rough_tex=g.sample(source,'rough',scaled)
        rough=g.mix(rough,rough_tex,.48)
    if key in ('quaystone','dockoak'):
        color,normal,rough=splash(g,key,world,uv,color,normal,rough)
    # Intentional broad-scale variations are anchored in world space so
    # linked buildings do not share identical sun bleaching and dampness.
    if key in ('wall','plaster','ochre','rose','lime','sage','flaking','rubble','ashlar','brick','vault','stone','granite','sandstone','paving','gravel','mud','dirt','tile','slate','grass','field','wheat','clay','soot','bark'):
        z=g.node('SeparateXYZ',{0:world}).outputs[2]
        if key=='wall':
            color,normal=dressed_wall(g,color,normal,uv,world,z)
        elif key in ('paving','gravel','mud','dirt'):
            patches=g.noise(world,.47,5,.68,.24,'Damp stone and earth')
            smaller=g.noise(world,4.3,3,.74,.32)
            damp=g.remap(g.math('ADD',patches,g.math('MULTIPLY',smaller,.34)),.665,.828,0,.96)
            color=g.mul(color,g.remap(patches,.3,.68,.82,1.23))
            color=g.mul(color,(.43,.42,.39),damp)
            wear=g.node('Attribute',label='Wheel traffic',attribute_name='Wheel Wear').outputs['Fac']
            traffic=g.math('MULTIPLY',wear,g.remap(patches,.176,.714,.537,1.14))
            color=g.mul(color,(.472,.362,.269),traffic)
            wet=g.math('MAXIMUM',damp,traffic)
            rough=g.mix(rough,.172,wet)
            g.put(bs.inputs['Coat Weight'],g.math('MULTIPLY',wet,.58))
            g.put(bs.inputs['Coat Roughness'],.15)
            if key in ('paving','gravel'):
                soil_uv=g.vmath('MULTIPLY',world,.237)
                mud=g.sample('brown_mud_dry','diff',soil_uv)
                silt=g.noise(world,.21,6,.65,.39,'Runoff and silt')
                stain=g.remap(g.math('ADD',silt,g.math('MULTIPLY',smaller,.43)),.711,.951,0,.85)
                silt_mask=g.math('MULTIPLY',stain,g.remap(traffic,.18,.76,1,.293))
                color=g.mix(color,g.mul(mud,(.79,1.012,1.139)),silt_mask)
                caked=g.noise(world,22.5,2.7,.617,.084,'Tracked earth')
                broken=g.remap(g.math('ADD',smaller,g.math('MULTIPLY',caked,.563)),.664,.968,0,1)
                stamp=g.math('MULTIPLY',traffic,broken)
                color=g.mix(color,g.mul(mud,(.672,.657,.522)),stamp)
                normal=g.bump(caked,.0087,stamp,normal)
                rough=g.mix(rough,.72,stain)
                normal=g.bump(mud,.009,.38,normal)
        else:
            size=.57 if key not in ('grass','field','wheat') else .049
            patina=g.noise(world,size,5,.66,.17,'Surface aging')
            color=g.mul(color,g.remap(patina,.25,.73,.69,1.15))
            if key in ('plaster','ochre','rose','lime','sage','flaking','rubble','ashlar','brick','vault','stone','granite','sandstone'):
                streaks=g.noise(g.vmath('MULTIPLY',world,(3.,3.,.73)),1.,4,.68,.14,'Moisture tide line')
                underground=g.math('LESS_THAN',z,-37.)
                storey=g.math('ADD',z,g.math('MULTIPLY',underground,72.03))
                height=g.math('SUBTRACT',storey,g.math('MULTIPLY',streaks,1.58))
                color=g.mul(color,(.49,.46,.39),g.remap(height,-.94,.62,1,0))
                color=g.mul(color,(.30,.42,.31),g.remap(height,-2.43,-1.99,1,0))
            if key in ('plaster','ochre','rose','lime','sage'):
                wash=g.vmath('MULTIPLY',uv,(.242,.27,.21))
                lime=g.sample('worn_plaster_wall','diff',wash)
                mask=g.remap(g.math('ADD',streaks,g.math('MULTIPLY',patina,.61)),.757,1.12,.02,.68)
                color=g.mix(color,g.mul(lime,(1.55,1.54,1.67)),mask)
                normal=g.bump(lime,.008,.46,normal)
            if key in ('tile','slate','clay'):
                color=g.mul(color,(.44,.55,.46),g.remap(patina,.545,.707,0,.76))
                frost=g.noise(world,3.124,4,.71,.14,'Lichen and frost')
                weather=g.math('ADD',patina,g.math('MULTIPLY',frost,.57))
                color=g.mix(color,(.296,.268,.182),g.remap(weather,.914,1.026,0,.427))
            if key in ('field','wheat'):
                patch=g.noise(world,.194,4,.68,.169,'Grasses')
                color=g.mul(color,g.remap(patch,.17,.77,.47,1.259))
                straw=g.remap(g.math('ADD',patina,g.math('MULTIPLY',patch,.62)),.842,1.154,0,.61)
                color=g.mix(color,(.209,.148,.053),straw)
                # Slightly wandering furrows follow the ground-plane survey.
                if key=='wheat':
                    u,v=g.node('SeparateXYZ',{0:uv}).outputs[:2]
                    theta=g.math('ADD',u,g.math('MULTIPLY',v,.193))
                    theta=g.math('ADD',theta,g.math('MULTIPLY',patina,2.83))
                    rows=g.math('SINE',g.math('MULTIPLY',theta,2.384))
                    color=g.mul(color,g.remap(rows,-.673,.633,.704,1.063))
                    normal=g.bump(rows,.068,.732,normal)
                else:
                    color=g.mul(color,(.79,.818,.7))
    if key=='lacquer':
        g.put(bs.inputs['Coat Weight'],.42)
        g.put(bs.inputs['Coat Roughness'],.136)
        pores=g.noise(world,139,3)
        rough=g.remap(pores,.28,.74,.179,.334)
        normal=g.bump(pores,.00042,.19)
    if key=='clear':
        g.put(bs.inputs['Transmission Weight'],.96)
        g.put(bs.inputs['IOR'],1.48)
        normal=g.bump(g.noise(world,6,3,.47,.12),.002,.14)
    if key=='marble':
        stone=g.vmath('MULTIPLY',world,(.88,2.74,1.73))
        streak=g.noise(stone,1.82,5,.524,.49,'Calcite')
        fissure=g.math('ABSOLUTE',g.math('SUBTRACT',streak,.47))
        color=g.mix(albedo,(.258,.256,.239),g.remap(fissure,.001,.029,.74,0))
        fog=g.noise(world,2.1,5,.61,.76)
        color=g.mul(color,g.remap(fog,.16,.73,.674,1.18))
        rough=g.remap(fog,.28,.74,.18,.334)
        normal=g.bump(fissure,.00058,.16)
        g.put(bs.inputs['Coat Weight'],.152)
    if key in ('glass','glow'):
        normal=g.bump(g.noise(world,4.1,3,.53,.23),.015,.31)
        tarnish=g.noise(world,38,4,.58,0)
        rough=g.remap(tarnish,.25,.8,.027,.169)
        g.put(bs.inputs['Coat Weight'],.78)
        g.put(bs.inputs['Coat Roughness'],.041)
        g.put(bs.inputs['IOR'],1.61)
        if key=='glass':
            g.put(bs.inputs['Transmission Weight'],.085)
    if key in ('timber','oak','wood','shutter','russet','char','paint','plank'):
        fade=g.noise(world,1.73,4,.72,.24,'Dried wood and handling marks')
        color=g.mul(color,g.remap(fade,.27,.78,.66,1.32))
        if key in ('shutter','russet','paint'):
            chipped=g.noise(world,16.,5,.71,.6,'Flaking finish')
            color=g.mix(color,(.14,.093,.04),g.remap(chipped,.68,.734,0,.78))
    if key in ('red','blue','green','canvas','sack','sail'):
        g.put(bs.inputs['Sheen Weight'],.22)
        color=g.mul(color,g.remap(g.noise(world,3.8,3),.21,.68,.65,1.16))
        weave=g.noise(world,9.73,4,.68,.1)
        color=g.mul(color,g.remap(weave,.29,.65,.55,1.13))
        color=g.mul(color,(.69,.53,.36),g.remap(weave,.58,.75))
    if key in ('fruit','bread','pottery','ceramic','leather','tallow','iron','steel','gold','copper','brass','rope','straw','soot','white'):
        fine=g.noise(world,175 if key in ('bread','fruit') else 89,3,.65)
        normal=g.bump(fine,.0018,.68 if key in ('bread','iron','rope') else .27)
        wear=g.noise(world,12 if key not in ('fruit','bread') else 24,4,.64,.15)
        color=g.mul(color,g.remap(wear,.28,.76,.62,1.26))
        rough=g.remap(fine,.2,.7,rough*.77,min(1,rough*1.23))
        if key=='bread':
            color=g.mul(color,(.51,.24,.18),g.remap(wear,.558,.749))
            charred=g.noise(world,10.44,4,.69,.2)
            color=g.mul(color,(.69,.37,.19),g.remap(charred,.45,.718,0,.821))
            flour=g.remap(g.math('ADD',fine,wear),.608,.949,.429,0)
            color=g.mix(color,(.74,.61,.43),flour)
        if key in ('fruit','ceramic'):
            g.put(bs.inputs['Coat Weight'],.18)
        if key=='fruit':
            color=g.mul(color,(.52,.42,.28),g.remap(fine,.66,.72))
    if key=='crumb':
        crumb=g.noise(world,263,2.7,.52,.19)
        cell=g.remap(crumb,.223,.414,.03,1)
        normal=g.bump(cell,.0028,.891)
        color=g.mul(color,g.remap(cell,.20,.98,.434,1))
    if key in ('leaf','blossom','reed'):
        n=g.noise(world,28,2)
        color=g.mul(color,g.remap(n,.21,.78,.56,1.42))
        normal=g.bump(n,.0012,.48)
    # Surface tint is stored once per face, with a second grading control
    # per building available in Object Properties / Viewport Display.
    tone=g.node('Attribute',label='Face pigment',attribute_name='Patina').outputs['Vector']
    color=g.mul(color,tone,name='Pigment')
    ob=g.node('ObjectInfo').outputs['Color']
    color=g.mul(color,ob,name='Instance variation')
    g.put(bs.inputs['Base Color'],color)
    g.put(bs.inputs['Normal'],normal)
    g.put(bs.inputs['Roughness'],rough)
    if key in ('glow','light','flame'):
        # The luminous panes occupy many tiny triangles. Sources are sampled
        # at the fixtures, with the mesh radiance retained for reflections.
        mat.cycles.emission_sampling='NONE'
    if key=='light':
        fresnel=g.node('Fresnel',{'IOR':1.49}).outputs[0]
        core=g.remap(fresnel,.04,.54,2.25,.14)
        soot=g.noise(world,22.,3,.69,.16)
        g.put(bs.inputs['Transmission Weight'],.75)
        g.put(bs.inputs['Coat Weight'],.61)
        g.put(bs.inputs['Roughness'],g.remap(soot,.28,.67,.073,.36))
        g.put(bs.inputs['Emission Color'],g.mul((1,.392,.098),tone))
        variation=g.node('ObjectInfo').outputs['Random']
        pool=g.remap(variation,.21,.83,.618,1.128)
        g.put(bs.inputs['Emission Strength'],g.math('MULTIPLY',g.math('MULTIPLY',core,pool),g.remap(soot,.28,.74,.51,1.28)))
        trans=g.node('BsdfTransparent',{'Color':(.972,.942,.876)})
        shadow=g.node('LightPath').outputs['Is Shadow Ray']
        lens=g.node('MixShader',{0:shadow,1:bs.outputs[0],2:trans.outputs[0]},'Translucent lantern glass')
        g.put(out.inputs['Surface'],lens.outputs[0])
    if key in ('glow','flame'):
        colour=g.mul((1,.421,.114),tone)
        if key=='glow':
            variation=g.node('ObjectInfo').outputs['Random']
            room=g.remap(variation,.039,.941,.192,1.036)
            pores=g.noise(g.vmath('MULTIPLY',world,(.478,.478,.765)),1.,2,.627,.16,'Lamps behind the glass')
            warmth=g.mix((1,.75,.54),(.93,1.26,1.69),variation)
            colour=g.mul(colour,g.mul(warmth,g.math('MULTIPLY',room,g.remap(pores,.31,.783,.447,1.34))))
        g.put(bs.inputs['Emission Color'],colour)
        g.put(bs.inputs['Emission Strength'],{'glow':.143,'flame':15}[key])
    if key in ('leaf','blossom','reed','canvas','red','blue','green','sail'):
        weight=.34 if key in ('leaf','blossom','reed') else .082
        translucent=g.node('BsdfTranslucent',{'Color':color,'Normal':normal})
        mix=g.node('MixShader',{0:weight,1:bs.outputs[0],2:translucent.outputs[0]})
        g.put(out.inputs['Surface'],mix.outputs[0])
    if not world.is_linked: g.nodes.remove(world.node)
    g.arrange(out)
    return mat
