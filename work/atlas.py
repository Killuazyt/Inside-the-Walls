"""Full-size wall geography. One scene unit is a kilometre. No image planes."""
import bpy
from math import pi,cos,sin,hypot
import rings, atlas_town, atlas_land, weather
from atlas_town import DISTRICTS
import photography

def create(log):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=photography.setup(w=3840,h=2400,samples=100)
    sc.name='Walls  •  帕拉迪岛三重墙域'
    sc.render.filepath='//Frames/Atlas_'
    sc.unit_settings.system='METRIC'
    sc.unit_settings.scale_length=1000.
    sc.unit_settings.length_unit='KILOMETERS'
    rings.build()
    for ob in sc.objects:
        if ob.type=='MESH':
            ob.location.z=atlas_land.wall_level(hypot(ob.location.x,ob.location.y))
    log('Three rings')
    atlas_land.highlands()
    atlas_land.highways()
    log('Terrain')
    total,farms,fields=0,0,0
    for idx,s in enumerate(DISTRICTS):
        q=atlas_town.town(idx)
        f,ns=atlas_town.hinterland(idx)
        log(s['name']+'  '+str(q)+' plots, '+str(f)+' fields')
        fields+=f
        total+=q
        farms+=ns
    sc['Town parcels']=total
    sc['Agricultural parcels']=fields
    sc['Farmyards']=farms
    print('Settled land:',total,'lots',fields,'fields',farms,'steads',flush=True)
    photography.lighting()
    install(sc)
    return sc

def install(sc):
    skies=weather.FORECAST
    shell=skies['west']._replace(azimuth=229,altitude=1.337,sun=35.56,strength=.254,softness=.37,
              temperature=(1.,.826,.595),exposure=1.584)
    low=shell._replace(azimuth=215,altitude=2.88,sun=22.5,strength=.392,softness=.41,exposure=.81)
    midday=skies['west']._replace(altitude=42,sun=5.3,strength=1.082,exposure=.17)
    winter=skies['winter']._replace(altitude=29,sun=6.7,strength=.968,exposure=.28)
    shot=[]
    def add(label,eye,at,lens,sky):
        n=len(shot)
        ob=photography.camera('%02d  |  %s'%(n+1,label),eye,at,lens,None,clip=4600)
        ob.data.clip_start=.000186 if eye[2]<7 else .033
        ob.data.display_size=.046 if eye[2]<7 else 21.3
        f=n*96+1
        # Kilometre space keeps the three rings at measured distances. The
        # survey camera stays fixed, the obliques follow short paths.
        if n>0:
            import director
            from mathutils import Vector
            reach=(Vector(at)-Vector(eye)).length
            if n<3:
                slide,travel,rise=(-.018,.014,.003) if n==1 else (.039,.03,-.002)
            elif n in (16,17,18,19):
                slide,travel,rise=(.022,.046,.005)
            else:
                slide,travel,rise=(.031,.022,-.003) if n%2 else (-.027,.035,.011)
            director.travel(ob,(eye,at),(slide*reach,travel*reach,rise*reach,0,.97),f,f+95)
            ob['Dolly (km)']=ob['Dolly (m)']
            del ob['Dolly (m)']
            del ob['Focus at cut (m)']
        ob['Time of day']='低角度日光' if n<=2 or n==20 else ('薄云' if sky is winter else '晴日')
        ob['Reel']=n+1
        m=sc.timeline_markers.new(ob.name,frame=f)
        m.camera=ob
        if not n:sc.camera=ob
        shot.append((f,sky))
    add('三墙全域  ·  垂直俯瞰',(0,-.005,1432),(0,0,.5),29.44,shell)
    add('三墙全域  ·  南向斜视',(-171,-917,999),(-14,-43,.7),30.04,low)
    add('三重防线  ·  南线',(-124,-582,187),(-14,-373,.73),30,low)
    for j in (0,4,9,12,1,2,3,5,6,7,8,10,11):
        site=DISTRICTS[j]
        r,d=site['r'],site['d']
        z=atlas_land.wall_level(site['R'])
        def pt(x,y,h):
            return (*rings.point(site,x,y),h+z)
        if j==12:
            add('Mitras  ·  中央王都',pt(-1.64,-2.37,1.95),pt(0,0,0),34,midday)
        else:
            add(site['ring']+'  ·  '+site['name'],pt(-.837*r,-d-3.186*r,1.982*r),
                pt(0,-d*.67-r*.305,.0066),46,winter if j%4 in (0,3) else midday)
    for j in (0,4,9):
        site=DISTRICTS[j]
        r,d=site['r'],site['d']
        z=atlas_land.wall_level(site['R'])
        def pt(x,y,h):return (*rings.point(site,x,y),h+z)
        add(site['name']+'  ·  外向',pt(-.486*r,.265*r,.828*r+.064),pt(0,-.731*r,.012),31,midday)
    add('Mitras  ·  礼庭与西湖',(-.507,-.733,1.882),(-.146,-.055,1.446),37,midday)
    add('Sina  ·  北部防线',(-4.115,240.48,5.31),(-.556,249.93,.873),42,low)
    sc.frame_start=1
    sc.frame_end=len(shot)*96
    sc.render.fps=24
    weather.schedule(sc,shot)
    sc.frame_set(1)
    return shot
