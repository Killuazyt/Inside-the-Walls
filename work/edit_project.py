"""Portable, editable VSE conform from 24 fps Cycles camera negatives. No external scripts in the edit."""
import bpy,sys,os,json,wave
from pathlib import Path
import hashlib
import numpy as np
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT/'vendor')]
from cinema import OUT,frames
from PIL import Image
S=bpy.context.scene
D=OUT
if '--verify' in sys.argv and bpy.data.filepath:
    D=Path(bpy.data.filepath).resolve().parent
P=D/'Edit.blend'
labels=['全域','希干希纳','托洛斯特','史托黑斯','米特拉斯']
colors=['NONE','COLOR_02','COLOR_03','COLOR_05','COLOR_06']
sounds={'Wind':'风与空间回声','Street':'鸟鸣与街巷布料','Water':'河道与喷泉','Fire':'木柴与炉火','Hoist':'铰链与卷扬机'}
cuts=list(frames())
length=sum(c['length'] for c in cuts)
stems=json.loads((ROOT/'stems'/'index.json').read_text())
def prepare_screen(note):
    screen=bpy.context.screen
    bpy.context.window.workspace.name='剪辑   •   高墙之内'
    area=next(a for a in screen.areas if a.type=='VIEW_3D')
    area.type='SEQUENCE_EDITOR'
    sp=area.spaces.active;sp.view_type='SEQUENCER_PREVIEW'
    sp.show_region_channels=True;sp.show_region_ui=False;sp.show_region_toolbar=False
    sp.show_markers=True;sp.show_seconds=False;sp.show_overlays=True
    sp.use_proxies=False;sp.use_zoom_to_fit=True
    sp.timeline_overlay.show_strip_source=False
    sp.timeline_overlay.show_strip_name=True
    sp.timeline_overlay.show_strip_tag_color=True
    sp.timeline_overlay.show_strip_duration=False
    sp.timeline_overlay.show_thumbnails=True
    sp.preview_overlay.show_image_outline=False
    sp.preview_overlay.show_cursor=False
    for region in area.regions:
        if region.type in ('WINDOW','PREVIEW'):
            with bpy.context.temp_override(area=area,region=region):
                if region.type=='WINDOW' and bpy.ops.sequencer.view_all.poll():
                    print('Timeline fit',bpy.ops.sequencer.view_all())
                if region.type=='PREVIEW' and bpy.ops.sequencer.view_all_preview.poll():
                    print('Preview fit',bpy.ops.sequencer.view_all_preview())
    side=next(a for a in screen.areas if a.type=='PROPERTIES')
    side.type='TEXT_EDITOR'
    a=side.spaces.active
    a.text=note;a.show_line_numbers=False;a.show_syntax_highlight=False;a.show_word_wrap=True
    a.show_region_ui=False;a.font_size=13
def build():
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    bpy.data.orphans_purge(do_recursive=True)
    S.name='高墙之内   /   845 年'
    for ob in list(bpy.data.objects):bpy.data.objects.remove(ob,do_unlink=True)
    S.frame_start=1;S.frame_end=length
    r=S.render
    r.resolution_x=1280;r.resolution_y=640;r.resolution_percentage=100
    r.fps=24;r.fps_base=1.
    r.use_sequencer=True;r.use_compositing=False
    r.use_file_extension=True;r.image_settings.media_type='VIDEO'
    r.image_settings.file_format='FFMPEG';r.ffmpeg.format='MPEG4';r.ffmpeg.codec='H264'
    r.ffmpeg.constant_rate_factor='PERC_LOSSLESS'
    r.ffmpeg.audio_codec='AAC';r.ffmpeg.audio_channels='STEREO'
    r.ffmpeg.audio_bitrate=256;r.ffmpeg.audio_mixrate=48000
    r.filepath='//Renders/Inside_the_Walls_'
    S.view_settings.view_transform='Standard'
    S.view_settings.look='None';S.view_settings.exposure=0;S.view_settings.gamma=1.
    S.sequencer_colorspace_settings.name='sRGB'
    S.sync_mode='AUDIO_SYNC'
    S.use_audio=True;S.use_audio_scrub=False
    se=S.sequence_editor_create()
    if P.exists():raise FileExistsError(f"Keeping existing {P}. Use a fresh outputs directory.")
    for index in range(1,length+1):
        if not (D/'Frames'/f'{index:04d}.png').is_file(): raise FileNotFoundError(index)
    assert (D/'Sound'/'Mix.wav').is_file()
    for j,(key,start,end) in enumerate(stems,1):
        p=D/'Sound'/(key+'.wav')
        z=se.strips.new_sound(sounds[key],str(p),j,start)
        assert z.right_handle==end+1,(key,z.right_handle,end+1)
        z.show_waveform=True;z.sound.pack();z.sound.filepath='//Sound/'+key+'.wav'
        assert z.sound.packed_file and z.sound.packed_file.size==p.stat().st_size
        z.color_tag='COLOR_04' if key not in ('Fire','Hoist') else 'COLOR_02'
        z.select=False
        se.channels[j].name=sounds[key]
    se.channels[6].name='原始画面'
    note=bpy.data.texts.new('00   /   剪辑与底片')
    note.write('高墙之内    845 年\n\n画面  1280 × 640\n帧率  24 fps\n声音  48 kHz 立体声\n\n本文件为剪辑工程。\n请与 Frames 目录一起移动。\n\n第 6 轨为 15 段 PNG 底片。\n第 1 至 5 轨为内嵌环境声。\n静音、移动或调音量均可。\n开头和结尾按原速播放。\n\n空格播放。选中片段，\n按 N 查看属性与源路径。\n输出指向 Renders 目录。\n换镜前请先另存副本。\n\n下列帧号对应三维工程。\n\n')
    for c in cuts:
        f=c['offset']+1
        name=f"{c['index']:02d}   {c['name']}"
        im=se.strips.new_image(name,str(D/'Frames'/'0001.png'),6,f,fit_method='ORIGINAL')
        im.elements[0].filename=f'{f:04d}.png'
        for frame in range(f+1,f+c['length']):im.elements.append(f'{frame:04d}.png')
        im.directory='//Frames/'
        im.color_tag=colors[c['d']];im.select=False;im.use_proxy=False
        im.blend_type='REPLACE'
        im['工程']=c['code']+'.blend';im['工程首帧']=c['frame'];im['工程末帧']=c['last']
        im['机位']=c['shot'];im['镜名']=c['name']
        assert im.duration==c['length'] and im.left_handle==f and im.right_handle==f+c['length']
        assert im.transform.scale_x==im.transform.scale_y==1
        if c['index'] in (1,7,9,11,14):
            S.timeline_markers.new(labels[c['d']] if c['index']!=14 else '地下街',frame=f)
        note.write(name+'\n'+labels[c['d']]+'  第 '+str(c['shot'])+' 镜\n'+str(c['frame'])+' — '+str(c['last'])+'\n\n')
    note.cursor_set(0,character=0)
    S.frame_set(1)
    prepare_screen(note)
    bpy.data.file_path_foreach(lambda block,path,meta:'//Sound/'+Path(path).name if path.endswith('.wav') else None,subset={S})
    assert not any('/Users/' in p for p in bpy.utils.blend_paths(packed=False))
    bpy.ops.wm.save_as_mainfile(filepath=str(P),compress=True,relative_remap=False)
    print('EDIT SAVED',P.name,P.stat().st_size,flush=True)
def verify():
    seq=S.sequence_editor
    allstrips=list(seq.strips)
    plates=sorted([o for o in allstrips if o.type=='IMAGE'],key=lambda o:o.left_handle)
    audio=[o for o in allstrips if o.type=='SOUND']
    assert len(audio)==len(stems)==5 and len(plates)==len(cuts)==15
    assert S.frame_start==1 and S.frame_end==length and S.frame_current==1 and S.render.fps==24
    assert S.view_settings.view_transform=='Standard'
    assert not any(t.use_module for t in bpy.data.texts)
    for snd in audio:
        assert snd.sound.packed_file and snd.sound.packed_file.size>5000 and not snd.mute
        assert snd.sound.packed_file.data==Path(bpy.path.abspath(snd.sound.filepath)).read_bytes()
    paths=bpy.data.file_path_map(subset={S})[S]
    print('Source files',len(paths),[q for q in paths if not q.startswith('//Frames/')][:6],flush=True)
    assert all(q.startswith(('//Frames/','//Sound/')) for q in paths)
    if '--full' in sys.argv:assert all(Path(bpy.path.abspath(q)).is_file() for q in paths)
    for p,c in zip(plates,cuts):
        assert p.directory=='//Frames/' and p.duration==c['length'] and p['机位']==c['shot']
        assert p['工程']==c['code']+'.blend' and p['工程首帧']==c['frame']
        assert p.left_handle==c['offset']+1 and p.right_handle==c['offset']+1+c['length']
        for f in range(p.left_handle,p.right_handle):
            name=p.strip_elem_from_frame(f).filename
            assert name==f'{f:04d}.png',(f,name)
            if '--full' in sys.argv:assert (Path(bpy.path.abspath(p.directory))/name).is_file()
    print('CONFIRMED',len(plates),'cut points and',length,'frame mappings. All 5 stems internal.',flush=True)
    directory=ROOT/'vse_qc';directory.mkdir(exist_ok=True)
    if '--mixdown' in sys.argv:
        dest=directory/'edit_track.wav'
        assert 'FINISHED' in bpy.ops.sound.mixdown(filepath=str(dest),check_existing=False,container='WAV',codec='PCM',format='S16',channels='STEREO',mixrate=48000,accuracy=128)
        def data(path):
            with wave.open(str(path)) as wav:return np.frombuffer(wav.readframes(wav.getnframes()),'<i2').astype(np.float64)
        x=data(D/'Sound'/'Mix.wav');y=data(dest)
        err=abs(x-y[:len(x)])
        print('AUDIO',len(x),len(y),np.corrcoef(x,y[:len(x)])[0,1],float(err.mean()),float(err.max()),flush=True)
        assert len(x)<=len(y) and err.mean()<1.6
    assert S.render.image_settings.media_type=='VIDEO'
    assert any(a.type=='SEQUENCE_EDITOR' and a.spaces.active.view_type=='SEQUENCER_PREVIEW' for a in bpy.context.screen.areas)
    S.render.image_settings.media_type='IMAGE';S.render.image_settings.file_format='PNG'
    S.render.image_settings.color_mode='RGB';S.render.image_settings.color_depth='8'
    base=Path(bpy.data.filepath).parent
    probes=[1,2,48,49,174,175,294,342,390]
    if '--full' in sys.argv:probes=[1,48,49,174,175,cuts[12]['offset']+1,cuts[13]['offset']+1,length]
    for f in probes:
        ref=base/'Frames'/f'{f:04d}.png'
        if not ref.exists():continue
        dest=directory/f'check_{f:04d}.png'
        S.frame_set(f);S.render.filepath=str(dest)
        assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        x=np.asarray(Image.open(ref)).astype(float)
        y=np.asarray(Image.open(dest)).astype(float)
        print('CHECK',f,'mean %.5f max %.2f'%(np.mean(abs(x-y)),np.max(abs(x-y))),flush=True)
        assert np.max(abs(x-y))<=2 and np.mean(abs(x-y))<.26
    print('PASSED VSE',flush=True)
if __name__=='__main__':
    if '--verify' in sys.argv: verify()
    else:build()
