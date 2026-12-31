"""Photograph a run of frames with the camera, weather and set stored in the scene."""
from pathlib import Path
import sys,bpy,argparse,time,json
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT/'vendor')]
from photography import device
from reels import SLATE,DURATION
p=argparse.ArgumentParser()
p.add_argument('sequence',help='Comma-separated shot numbers or ranges separated by dashes.')
p.add_argument('--folder',default='film')
p.add_argument('--width',type=int,default=1920)
p.add_argument('--samples',type=int,default=36)
p.add_argument('--tile',type=int,default=2048)
p.add_argument('--offsets',default='')
p.add_argument('--draft',action='store_true')
p.add_argument('--cpu',action='store_true')
p.add_argument('--replace',action='store_true')
p.add_argument('--still',action='store_true')
p.add_argument('--accurate',action='store_true')
p.add_argument('--native',action='store_true')
p.add_argument('--16bit',action='store_true',dest='highbit')
p.add_argument('--end-at',type=int,default=0)
p.add_argument('--progress',action='store_true')
p.add_argument('--blur',action='store_true')
p.add_argument('--preview',default='')
p.add_argument('--adaptive',type=float,default=0)
p.add_argument('--denoise-gpu',action='store_true')
p.add_argument('--unpacked',action='store_true')
p.add_argument('--fixed-seed',action='store_true')
p.add_argument('--metal',choices=('AUTO','ON','OFF'))
args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
def span(text):
    for chunk in text.split(','):
        if '-' in chunk:
            a,b=map(int,chunk.strip().split('-'))
            yield from range(a,b+1)
        else:yield int(chunk)
sc=bpy.context.scene
region=sc['District']
code=SLATE[region][0]
geo=region=='Atlas'
marks=sorted(sc.timeline_markers,key=lambda m:m.frame)
if not args.unpacked:
    missing=[im.name for im in bpy.data.images if im.source=='FILE' and not im.packed_file and im.filepath]
    assert not missing,missing
folder=ROOT/args.folder/code
folder.mkdir(parents=True,exist_ok=True)
device(not args.cpu)
c=sc.cycles
if not args.cpu and c.device!='GPU':raise RuntimeError('Metal unavailable')
if args.metal:bpy.context.preferences.addons['cycles'].preferences.metalrt=args.metal
r=sc.render
r.use_persistent_data=True
r.resolution_percentage=100
r.image_settings.file_format='PNG'
r.image_settings.color_mode='RGB'
r.image_settings.color_depth='16' if args.highbit or args.still else '8'
r.image_settings.compression=34 if args.still else 14
r.use_motion_blur=args.blur
if args.blur:r.motion_blur_shutter=.365
if not args.native:
    r.resolution_x=args.width
    r.resolution_y=round(args.width*(.625 if geo else .5))
    c.samples=args.samples
    c.use_auto_tile=True
    c.tile_size=args.tile
    c.adaptive_min_samples=min(24 if args.still else 12,c.samples)
    c.use_adaptive_sampling=bool(args.adaptive) or args.still
    if args.adaptive:c.adaptive_threshold=args.adaptive
    if not args.still:
        c.use_animated_seed=not args.fixed_seed
        if not args.accurate:
            c.diffuse_bounces=2
            c.max_bounces=6
            c.transmission_bounces=4
            c.volume_step_rate=1.57
        if args.draft:
            c.denoising_prefilter='FAST'
            c.volume_step_rate=2.14
            c.max_bounces=5
    c.denoising_use_gpu=args.denoise_gpu
if args.progress:
    def progress(*a):
        print(*(str(x)[:84] for x in a),flush=True)
    bpy.app.handlers.render_stats.append(progress)
started=time.monotonic()
log=ROOT/'running'
log.mkdir(exist_ok=True)
stats=log/(Path(bpy.data.filepath).stem+'_'+str(args.width)+'_'+str(args.samples)+'.tsv')
capture=0
length=96 if geo else DURATION
def exposures():
    for chunk in args.sequence.split(','):
        group,sep,sub=chunk.partition('@')
        for number in span(group):
            yield number, (sub if sep else (args.offsets or f'0-{length-1}'))
for k,times in exposures():
    shot=marks[k-1]
    stem='%02d'%k
    path=folder if args.still or args.preview else folder/stem
    path.mkdir(exist_ok=True)
    for offset in span('0' if args.still else times):
        if not 0<=offset<length:raise ValueError('Invalid local frame')
        f=shot.frame+offset
        fn=path/((stem if args.still else (args.preview+stem+'_'+('%03d'%offset) if args.preview else '%04d'%offset))+'.png')
        if not args.replace and fn.exists() and fn.stat().st_size>5000:
            with fn.open('rb') as test:
                test.seek(-8,2)
                if test.read(4)==b'IEND':continue
        if args.end_at and time.time()>=args.end_at:
            raise SystemExit(9)
        t=time.monotonic()
        sc.frame_set(f)
        assert sc.camera==shot.camera,(sc.camera.name,shot.name)
        r.filepath=str(fn)
        print(f'BEGIN {code} {shot.name} / f{f} / EV {sc.view_settings.exposure:+.2f}',flush=True)
        res=bpy.ops.render.render(write_still=True)
        assert 'FINISHED' in res and fn.exists()
        dt=time.monotonic()-t
        capture+=1
        print(f'EXP {code} {k} +{offset}  {dt:.2f}s   {(time.monotonic()-started)/capture:.2f}s mean',flush=True)
        with open(stats,'a') as file:
            file.write(f'{time.time():.2f}\t{k}\t{offset}\t{dt:.2f}\t{fn.name}\n')
print(f'END {capture} frames   {time.monotonic()-started:.2f} s',flush=True)
