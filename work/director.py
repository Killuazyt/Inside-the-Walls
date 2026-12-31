"""In-camera cuts, photographed positions, native focus pulls and scene notebook."""
import bpy,importlib
from mathutils import Vector
from math import radians,pi,sin,cos
from reels import REELS,DURATION,SKIES,SLATE
import photography,weather

MODULES={'Shiganshina':'shots','Trost':'trost_shots','Stohess':'sina_shots','Mitras':'mitras_shots'}
NOTES={
'Shiganshina':'城内局部 +Y 朝北。外门 (0, −290)，内门 (0, 235)。运河常水位 −1.65 m。\n四座桥从南向北依次在 Y = −156、−60、42、145 m。市集在东岸。\n可进入的旅店在 (18.95, 62.69)，正面朝南，餐桌窗外即市集石泉。\n河面、货船、主船系缆和护舷，墙上军旗、市场旗、晾衣、炊烟及火光均有原生动画。',
'Trost':'局部 +Y 朝北。外门 (0, −1171)，内门 (0, 0)。军港向西横接主运河。\n军需广场 (11, −104)，铁匠铺 (24, −93)，兵营院 (124, −433)。\n炮位以转盘为轴，门板与配重联动。炉火、波纹与旗帜可在原生时间线播放。\n可从主门穿过城墙，沿北路进入农田。',
'Stohess':'本地 +Y 朝王都，即全域地图上的西方。内门 (0, 0)，外门 (0, −1518)。\n东区广场中心 (46.5, −106)，喷泉为实心石座、铜管、折射水柱和封闭水体。\n前往地下拱道的石阶在 (65.7, −174)。街边咖啡桌在 (82, −114)。\n城市设计参考内墙商业区，广场府邸是本次空间推演。',
'Mitras':'王宫圆厅 (0, 93)，西湖驻地 (−295, −100)，主井 (237, −95)，地下街面 −72.03 m。\n宫门、圆厅、湖桥、采光井、螺旋楼梯与地下街在同一空间内。\n货梯在相邻两镜间连续上升 2.5 m。搜索 Loaded cage 可编辑其 Z 轴关键帧。\n卷筒、齿轮、导索、灯和配重跟随吊笼。柱廊、井位、层高与街区是设计推演。',
'Atlas':'地理模型以 1 BU = 1 km 建造，三圈半径为 480、380、250 km，墙高 0.05 km。\n12 个突出城区和王都采用地理级简模。地形为推演，未压缩三墙间距。\n米制景中的希干希纳坐标先减 (0,235)，王都减 (0,93)，再除以 1000。\n希干希纳和托洛斯特以南门区为基准，史托黑斯局部 +Y 朝全域西。\n地理级地图适合布局勘察，街景、地下与室内摄影请用相应的城市工程。'
}
def linear(owner):
    a=owner.animation_data
    if not a:return
    for layer in a.action.layers:
        for strip in layer.strips:
            bag=strip.channelbag(a.action_slot)
            if bag:
                for f in bag.fcurves:
                    for p in f.keyframe_points:p.interpolation='LINEAR'
                    f.update()

def travel(ob,spec,move,start,end):
    """Retain the composed master at frame 1 of each take. A short dolly follows."""
    eye=Vector(spec[0])
    aim=Vector(spec[1])
    at=aim-eye
    v=at.normalized()
    u=v.cross(Vector((0,0,1))).normalized()
    slide,along,rise,offset,follow=move
    push=Vector((0,0,1))*rise
    direction=u*slide+along*v+push
    target=aim+u*slide*(1.-follow)+Vector((0,0,offset))
    r=ob.rotation_euler.to_quaternion()
    r1=(target-eye-direction).to_track_quat('-Z','Y')
    if r1.dot(r)<0:r1.negate()
    ob.rotation_mode='QUATERNION'
    focus=ob.data.dof.focus_distance
    # Velocity is fixed across the entry and exit frames for a seamless edit.
    for t,frame in ((0,start),(1,end)):
        ob.location=eye+t*direction
        ob.rotation_quaternion=r if not t else r1
        ob.keyframe_insert(data_path='location',frame=frame)
        ob.keyframe_insert(data_path='rotation_quaternion',frame=frame)
        if ob.data.dof.use_dof:
            ob.data.dof.focus_distance=max(.084,focus+t*((target-eye-direction).length-at.length))
            ob.data.keyframe_insert(data_path='dof.focus_distance',frame=frame)
    linear(ob);linear(ob.data)
    ob['Dolly (m)']=round(direction.length,5)
    ob['Focus at cut (m)']=round(focus,4)
    ob['From']=start
    ob['To']=end

def install(scene,region):
    base,ring,town,bias=SLATE[region]
    is_atlas=region=='Atlas'
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_depth='16'
    scene.render.image_settings.compression=34
    scene.render.fps=24
    scene.render.fps_base=1.
    scene.render.filepath='//Frames/'+base+'_'
    scene.render.use_file_extension=True
    scene.render.resolution_percentage=100
    scene.render.use_persistent_data=False
    scene.cycles.use_auto_tile=True
    scene.cycles.tile_size=1536
    scene.cycles.adaptive_min_samples=24
    scene.cycles.samples=128 if not is_atlas else 96
    scene['Project']='845  /  高墙内的世界  ·  '+town
    scene['Scale']='1 BU = 1 km' if is_atlas else '1 BU = 1 m'
    scene['District']=region
    scene['Release']='1.1'
    labels=[]
    if not is_atlas:
        lookup={int(n.split('|')[0]):v for n,v in importlib.import_module(MODULES[region]).SHOTS.items()}
        playlist=REELS[region]
        from effects import MAX_FRAME
        assert len(playlist)*DURATION <= MAX_FRAME
        moment=[]
        scene.frame_start=1
        scene.frame_end=len(playlist)*DURATION
        for i,take in enumerate(playlist):
            f=i*DURATION+1
            title='%02d  ·  %s'%(i+1,take.title)
            lens=lookup[take.number]
            ob=photography.camera(title,*lens)
            travel(ob,lens,take.motion,f,f+DURATION-1)
            ob['Time of day']=SKIES[take.sky]
            ob['Reel']=i+1
            ob['Survey']=take.number
            label=scene.timeline_markers.new(title,frame=f)
            label.camera=ob
            if not i:scene.camera=ob
            sky=weather.FORECAST[take.sky]
            if take.haze is not None:sky=sky._replace(haze=take.haze)
            if take.exposure is not None:sky=sky._replace(exposure=take.exposure)
            moment.append((f,sky))
            labels.append('%04d   %4.1f mm   %s    %s'%(f,ob.data.lens,SKIES[take.sky],title))
            if region=='Mitras' and take.number==50:
                assert playlist[i+1].number==51
                import hoist
                hoist.animate(f,f+DURATION*2-1,travel=2.5)
        weather.schedule(scene,moment)
    else:
        for marker in sorted(scene.timeline_markers,key=lambda item:item.frame):
            labels.append('%04d   %4.1f mm   %s'%(marker.frame,marker.camera.data.lens,marker.name))
    notes=['845   /   高墙内的世界     01','',ring+'     '+town+'     '+bias,'',
           '自由摄影场景   ·   Blender 5.3   ·   Cycles    24 fps','',
           '直接拖动时间线或按下表跳帧。相机、照明和曝光随标记切换。',
           '选中画面后按小键盘 0 离开或返回机位，F12 渲染当前帧。',
           '初始界面使用实体预览，贴图、透明、反射和雾气在渲染中显示。',
           '使用自选镜头时，可先复制场景或文件，再移除相机标记。',
           '纹理、天空、关键帧都已内嵌。无需外部插件或脚本自动运行。','',
           NOTES[region],'']
    if not is_atlas:
        notes.extend(['每镜 120 帧，5 秒。表内帧号为入镜构图，随后沿真实路径移动。',''])
    else:
        notes.extend(['每镜 96 帧，4 秒。首镜为固定的垂直俯瞰，余下为实距短行程的斜航。',''])
    if region in ('Shiganshina','Stohess','Trost'):
        from gate_controls import instructions
        notes.extend(instructions(scene))
    if region in ('Shiganshina','Trost'):
        notes+=['炉膛附近的火星沿上升热流各自冷却。可在大纲中查找 Rising cinder。','']
    if region in ('Shiganshina','Stohess','Mitras'):
        notes+=['喷泉水弧、水面与水滴是独立三维几何，喷出的水珠按时间和重力落下。','']
    notes+=labels+['','全部建筑与道具为本次制作。环境光及部分扫描材质来自 Poly Haven，CC0。',
        '这是对虚构城市的环境研究，原作未指定的地形、建筑间距和内部路线均为推演。',
        '实景的街面和主要取景位置细节最高。远处街坊为可绕拍的外壳，不含逐户室内。']
    page=bpy.data.texts.new('00   从这里开始  ·  机位与拍摄说明')
    page.write('\n'.join(notes)+'\n')
    page.use_fake_user=True
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='TEXT_EDITOR':area.spaces.active.text=page
    scene.frame_set(1)
    bpy.context.view_layer.update()
    print('Reel',region,len(labels),'cameras,',scene.frame_end,'frames, first',scene.camera.name,flush=True)
