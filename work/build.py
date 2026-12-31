from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT/'vendor')]
import argparse, json, time
import bpy
import photography as camera
import district, streets, walls, canal
from kit import Batch,group
from materials import get

parser=argparse.ArgumentParser()
parser.add_argument('--to',default='stage')
parser.add_argument('--district',default='Shiganshina')
parser.add_argument('--simple',action='store_true')
parser.add_argument('--rough',action='store_true')
parser.add_argument('--skip-air',action='store_true')
parser.add_argument('--pack',action='store_true')
parser.add_argument('--direct',action='store_true')
parser.add_argument('--publish',action='store_true')
parser.add_argument('--no-save',action='store_true')
parser.add_argument('--check',action='store_true')
opts=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
begin=time.monotonic()

def report(step):
    print(f'[{time.monotonic()-begin:6.1f}s] {step}   •   {len(bpy.data.objects)} objects, {len(bpy.data.meshes)} meshes',flush=True)

def metrics(scene,check):
    triangles=sum(len(m.loop_triangles) for m in bpy.data.meshes if m.users)
    vrt=sum(len(m.vertices) for m in bpy.data.meshes if m.users)
    expanded=sum(len(ob.data.loop_triangles) for ob in scene.objects if ob.type=='MESH')
    print('Unique vertices',vrt,'triangles',triangles,'including instances',expanded,flush=True)
    print(f'Maps {len(bpy.data.images)}  /  Materials {len(bpy.data.materials)}',flush=True)
    if check:
        print('Meshes requiring repair',[m.name for m in bpy.data.meshes if m.users and m.validate(verbose=False)],flush=True)

def first_pass():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=camera.setup()
    scene.name='Shiganshina  •  希干希纳区'
    scene.render.filepath='//Frames/Wall_Maria_'
    plan=json.loads(district.PLAN.read_text())
    camera.lighting()
    if not opts.skip_air: camera.atmosphere()
    report('Daylight')
    walls.build()
    report('50 m Curtain')
    canal.build()
    report('Canal and bridges')
    streets.build(plan,not opts.simple)
    report('Streets')
    district.build(plan,opts.simple)
    report('Neighborhoods')
    if not opts.rough:
        import civic
        civic.build(plan['sites'])
        report('Belfries')
        import valley
        valley.build(plan)
        report('Terrain')
        import flora
        flora.build(plan)
        import meadow
        meadow.build()
        import husbandry
        husbandry.build(plan,'Shiganshina')
        report('Gardens')
        import dressing
        dressing.build(plan)
        import touches
        touches.build(plan)
        report('Household')
        import effects
        import lamps
        lamps.streetlamp(scene,'Shiganshina')
        effects.build(district.plumes)
        report('Smoke')
    else:
        b=Batch()
        b.box((0,0,-6),(6800,6900,1),'grass')
        b.finish('Provisional landscape','07  |  Terrain')
    import shots
    if not (opts.publish or opts.direct): shots.install(scene)
    metrics(scene,opts.check)
    return scene

def inner_pass():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import urban, inner_walls, inner_water, inner_land, inner_dress, civic
    import effects, lamps, shots
    scene=camera.setup()
    name=opts.district
    scene.name={'Trost':'Trost  •  托洛斯特区','Stohess':'Stohess  •  史托黑斯区'}[name]
    scene.render.filepath='//Frames/'+name+'_'
    plan=json.loads((ROOT/(name+'.json')).read_text())
    camera.lighting()
    if not opts.skip_air: camera.atmosphere(.000321)
    report('Daylight')
    inner_walls.build(plan['site'])
    if name=='Trost':
        import garrison
        garrison.build()
        from trost_shots import SHOTS
    else:
        from sina_shots import SHOTS
    report('Gates')
    inner_water.build(plan)
    report('Water')
    inner_land.build(plan)
    import husbandry
    husbandry.build(plan,name)
    report('Pavement')
    if name=='Stohess':
        for lot in plan['lots']:
            if lot['s']==3931901:lot['l']=2
    smoke,goods=urban.populate(plan)
    report('Parcels')
    civic.build(plan['sites'])
    urban.minor_gardens(plan)
    report('Civic')
    inner_dress.build(plan,smoke,goods)
    report('Street life')
    lamps.streetlamp(scene,name)
    effects.build(smoke)
    report('Atmosphere')
    if not (opts.publish or opts.direct): shots.install(scene,SHOTS)
    metrics(scene,opts.check)
    return scene

def royal_pass():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import regency,reservoir,court
    import urban,civic,lamps,effects,shots
    import limestone,mineshaft,tenements
    from mitras_shots import SHOTS
    scene=camera.setup()
    scene.name='Mitras  •  王都米特拉斯'
    scene.render.filepath='//Frames/Mitras_'
    plan=json.loads((ROOT/'Mitras.json').read_text())
    under=json.loads((ROOT/'Underground.json').read_text())
    camera.lighting()
    if not opts.skip_air: camera.atmosphere(.00043)
    report('Sky')
    if not opts.simple:
        court.build(1)
        court.lights()
        report('Palace')
        regency.build(plan)
        report('Gardens')
        reservoir.build()
        report('Charter lake')
        if not opts.rough:
            import constabulary
            constabulary.build()
        report('Constabulary')
        smoke,goods=urban.populate(plan)
        civic.build(plan['sites'])
        urban.minor_gardens(plan)
        import capital_edge
        capital_edge.build(plan)
        report('City')
    else:
        regency.pavements(plan)
        smoke=[]
    mineshaft.build()
    import hoist
    hoist.build()
    report('Wells')
    limestone.build()
    report('Cavern')
    tenements.build(under)
    import underground_life
    underground_life.build(under)
    report('Underground')
    if not opts.simple:
        lamps.streetlamp(scene,'Mitras')
    effects.build(smoke)
    report('Atmosphere')
    if not (opts.publish or opts.direct): shots.install(scene,SHOTS)
    metrics(scene,opts.check)
    return scene

def present(scene):
    # Keep the start view lightweight, with the rendered framing one click away.
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                view=area.spaces.active
                view.clip_end=3900 if opts.district=='Atlas' else 8700
                view.clip_start=.00028 if opts.district=='Atlas' else .08
                view.overlay.show_overlays=False
                view.shading.type='SOLID'
                view.shading.color_type='MATERIAL'
                view.shading.light='STUDIO'
                view.shading.show_cavity=True
                view.shading.cavity_type='SCREEN'
                view.shading.show_shadows=True
                view.shading.show_object_outline=False
                view.region_3d.view_distance=145
                view.region_3d.view_location=(0,10,8)
                view.region_3d.view_perspective='CAMERA'
                view.region_3d.view_camera_zoom=8
    scene.cycles.device='GPU'

if __name__=='__main__':
    if opts.district=='Shiganshina':
        primary=first_pass()
    elif opts.district=='Atlas':
        import atlas
        primary=atlas.create(report)
        metrics(primary,opts.check)
    elif opts.district=='Mitras':
        primary=royal_pass()
    else:
        primary=inner_pass()
    if opts.direct or opts.publish:
        import director
        director.install(primary,opts.district)
    present(primary)
    if not opts.no_save:
        bpy.context.preferences.filepaths.save_version=0
        destination=ROOT.parent/'outputs' if opts.publish else ROOT
        if opts.pack:
            bpy.ops.file.pack_all()
            report('Packed')
        destination.mkdir(exist_ok=True,parents=True)
        target=str(destination/(opts.to+'.blend'))
        if Path(target).exists():raise FileExistsError('Choose a new output name with --to: '+target)
        bpy.ops.wm.save_as_mainfile(filepath=target,compress=opts.pack,relative_remap=True)
        report('Saved')
