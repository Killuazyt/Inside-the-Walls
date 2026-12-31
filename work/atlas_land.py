"""Kilometre-scale plateau, four river valleys and an inter-city road network."""
import bpy
import numpy as np
from math import pi,tau,sin,cos,hypot
from functools import lru_cache
from random import Random
from materials import Graph
from kit import Batch,instance
from canal import grid_mesh,grid_index
from valley import mixstep,valnoise

TERRAIN='Atlas | Highlands  ·  山地与盆地'
ARTERIES='Atlas | Arterial roads  ·  干道'
BASINS='Atlas | Watershed  ·  水系'
RADII=(250.,380.,480.)
LEVELS=(1.432,.867,.391,.082,-.03)
VILLAGE='Atlas | Hamlets  ·  农庄'
Z_FLOOR=-.00034
WATER_LEVEL=-.00165
EDGE=2000.
SOURCES=(4.02,251.987,381.671)
INLETS=(1.613,1.454,1.508,1.454)
NORTH_CROSSING=2.7864

def wall_level(r):
    return float(elev(r))

def elev(r):
    return np.interp(r,[0.,6.,246.,254.,376.,384.,476.,484.,626.],
        [LEVELS[0],LEVELS[0],LEVELS[1],LEVELS[1],LEVELS[2],LEVELS[2],LEVELS[3],LEVELS[3],LEVELS[4]])

def along_wall(r):
    return np.minimum(np.abs(r-250.),np.minimum(np.abs(r-380.),np.abs(r-480.)))

def ground_z(x,y):
    r=np.hypot(x,y)
    clear=along_wall(r)
    # Orient successive ridges differently, and taper the short wavelengths
    # *before* the survey grid opens up. Otherwise an oblique valley becomes
    # a row of long parallel triangles near the limits of the atlas.
    variation=valnoise(x,y,53.8,206)
    warp=valnoise(x,y,128.81,502)
    p=.829*x-.559*y+variation*8.4
    q=.559*x+.829*y+warp*12.6
    winter=mixstep(835.,525.,r)
    detail=mixstep(676.,498.,r)
    massif=valnoise(p,q,95.,394)*.673+valnoise(x,y,173.,81)*.472
    upland=mixstep(-.12,.596,massif)
    valley=.632*valnoise(p,q,78.,20)+.61*valnoise(p,q,36.,98)
    ridge=valnoise(p,q,14.23,231)*winter
    crag=valnoise(x,y,6.26,312)*detail
    crest=valley+ridge*.253+crag*.092
    folds=(1.-np.minimum(1.,np.sqrt(crest**2+.029)))**1.87
    plateau=.088+.068*variation+.041*warp+.038*ridge+.014*crag
    # Broad, weathered ridges leave the drainage pattern readable even in
    # grazing light. Keep the surveyed levels and all river slopes untouched.
    uplift=np.maximum(.006,plateau)+(.074+.928*upland**1.61)*folds
    # Low outskirts end in a broad wooded plain. No terrain boundary falls
    # within the wide aerial camera's footprint.
    outer=mixstep(917.,532.,r)
    distant=(.169+.138*warp+.092*valnoise(x,y,304.,13))*mixstep(2010.,826.,r)
    land=outer*uplift+(1.-outer)*distant
    # Give the walls a gently rolling piedmont. Flattening the entire height
    # of a mountain within a few kilometres would cut three circular cliffs.
    grade=mixstep(4.05,21.6+5.8*variation,clear)*mixstep(5.26,29.7,r)
    grade*=.137+.863*mixstep(.4,52.8+19.7*warp,clear)
    # The settled valley floor and towpath share a true longitudinal grade.
    h=np.maximum(np.abs(x),np.abs(y))
    idx=np.where(np.abs(y)>np.abs(x),np.where(np.asarray(y)<0,0,2),np.where(np.asarray(x)>0,1,3))
    u=np.where(idx==0,x,np.where(idx==1,y,np.where(idx==2,-np.asarray(x),-np.asarray(y))))
    mid,_=channel(h,idx)
    v=np.abs(u-mid)
    valley=mixstep(563.,534.,h)*mixstep(2.,5.05,h)
    base=elev(r)+(elev(h)-elev(r))*valley*mixstep(3.1,.74,v)
    foothill=mixstep(.74,11.4+4.1*variation,v)
    foothill*=.183+.817*mixstep(.74,33.+11.*warp,v)
    grade*=1.-valley*(1.-foothill)
    return base+Z_FLOOR+grade*land

def palace_bend(r):
    """Smooth the survey chords into a river bend with no lateral overshoot.

    Keep the control points at the north inlet and the farm bridge. A zero
    tangent at each oxbow and both joins eases the river onto the canal.
    """
    stations=np.array([1.508,1.918,2.22,2.532,NORTH_CROSSING,3.092,3.446,3.921])
    offset=np.array([.27,.311,.212,.131,0.,-.157,-.071,-.017])
    secant=np.diff(offset)/np.diff(stations)
    slopes=np.zeros_like(stations)
    same=secant[:-1]*secant[1:]>0.
    slopes[1:-1]=np.where(same,2*secant[:-1]*secant[1:]/(secant[:-1]+secant[1:]),0.)
    j=np.clip(np.searchsorted(stations,r)-1,0,len(stations)-2)
    run=stations[j+1]-stations[j]
    t=np.clip((r-stations[j])/run,0.,1.)
    return (offset[j]+(offset[j+1]-offset[j])*t*t*(3.-2.*t)
            +run*t*(1.-t)*((1.-t)*slopes[j]-t*slopes[j+1]))

def channel(r,index):
    """Channel centre and half-width. The spring reaches are inferred."""
    r,index=np.broadcast_arrays(r,index)
    d=along_wall(r)
    side=index*tau/4
    fade=mixstep(3.87,16.8,d)*mixstep(5.1,19.7,r)
    sweep=2.986*np.sin(r*.097+side)+1.319*np.sin(r*.218+1.02*side)
    sweep+=.47*np.sin(.539*r+side)+.146*np.cos(r*.943-side)
    w=.007+fade*(.034+.013*np.sin(.63*r+side)+.008*np.sin(1.47*r+side))
    center=-.017+fade*sweep
    # At the foot of Sina and Rose the next reach gathers in a spring
    # below the gates. Widen the west bank alone so that the towpath
    # follows a continuous grade and never has to cross the water.
    reach=r-np.where(r>316.,SOURCES[2],SOURCES[1])
    u=np.clip(reach/.143,0.,1.)
    pool=(.0136+.00261*np.sin(11.24*u+side))*np.sin(pi*u)**.63
    pool-=.0037*mixstep(.014,0.,np.abs(reach))
    center-=pool
    w+=pool
    # The capital's north and south waterways connect directly to the
    # western palace canal. The other two are spring-fed outside the city.
    inner=np.where(index==0,-.270,-.293)
    meander=mixstep(1.625,4.015,r)
    local=inner+(-.017-inner)*meander-.085*np.sin(meander*tau)*mixstep(3.95,2.17,r)
    palace=r<=4.02
    if np.any(palace):
        idx=np.broadcast_to(index,r.shape)[palace]
        inner_r=r[palace]
        here=np.where(idx==2,palace_bend(inner_r),local[palace])
        # The two shorter reaches spring from shallow, irregular head pools.
        # The dry upstream cross-section must still bury the source lip.
        eastwest=(idx%2==1)&(inner_r<=1.546)
        u=np.clip((inner_r-1.454)/.092,0.,1.)
        bulge=np.sin(u*pi)
        here+=eastwest*.0091*np.sin(u*tau+idx)*bulge
        spring=.007+.024*np.sqrt(bulge)*(.982+.231*np.sin(11.46*u+idx)-.417*u)
        center=np.asarray(center).copy()
        w=np.asarray(w).copy()
        center[palace]=here
        w[palace]=np.where(eastwest,spring,w[palace])
    return center,w

def station(angle,r,u):
    """Convert transverse u and outward r to global XY at each of the four meridians."""
    a=round(cos(angle*pi/2))
    b=round(sin(angle*pi/2))
    return u*a+r*b,u*b-r*a

@lru_cache(None)
def matte(key):
    m=bpy.data.materials.new('Atlas | '+key)
    m.use_nodes=True
    ground=key=='Plateau'
    m.diffuse_color=(.151,.188,.064,1.) if ground else (.087,.175,.193,1.)
    g=Graph(m.node_tree)
    world=g.node('NewGeometry').outputs['Position']
    if ground:
        xy=g.vmath('MULTIPLY',world,(1.,1.,0.))
        field=g.noise(xy,1.27,3,.622,.186,'Grass and stubble')
        mottle=g.noise(xy,18.9,3,.658,.272,'Heather')
        leaf=g.noise(xy,129.,2,.61,.214,'Canopy')
        cluster=g.noise(xy,.034,4,.597,.147,'Forest boundary')
        stone=g.noise(xy,.011,4,.577,.366,'Rock and scrub')
        tone=g.node('Attribute',attribute_name='Patina').outputs['Vector']
        normal=g.node('NewGeometry').outputs['Normal']
        nz=g.node('SeparateXYZ',{0:normal}).outputs[2]
        slope=g.remap(nz,.93,.989,1.,.0)
        radius=g.node('VectorMath',{0:xy},operation='LENGTH').outputs[1]
        x,y,elevation=g.node('SeparateXYZ',{0:world}).outputs
        # The altitude of the valley floor follows the actual road grade.
        # Upland forests cross the provinces rather than tracing the walls.
        floor=LEVELS[0]
        for k,(lo,hi) in enumerate(((6.,246.),(254.,376.),(384.,476.),(484.,626.))):
            floor=g.math('SUBTRACT',floor,g.remap(radius,lo,hi,0.,LEVELS[k]-LEVELS[k+1]))
        rise=g.math('SUBTRACT',elevation,floor)
        hill=g.remap(rise,.042,.289)
        # Change crop, canopy cover, and valley-floor use on opposite banks
        # of each curtain. All measurements here are world kilometres.
        belt=None
        glacis=None
        grain=(.217,.213,.123)
        for wall,grass in zip(RADII,((.181,.201,.105),(.142,.169,.088),(.113,.145,.079))):
            grain=g.mix(grain,grass,g.remap(radius,wall-.009,wall+.01))
            dist=g.math('ABSOLUTE',g.math('SUBTRACT',radius,wall))
            belt=dist if belt is None else g.math('MINIMUM',dist,belt)
            inside=g.remap(radius,wall-.041,wall+.002,1.,0.)
            edge=g.math('MULTIPLY',inside,g.remap(dist,1.12,3.16,1.,0.))
            glacis=edge if glacis is None else g.math('MAXIMUM',edge,glacis)
        wild=g.remap(radius,480.009,480.074)
        forest=g.mix((.052,.093,.057),(.098,.133,.069),stone)
        broad=g.math('ADD',cluster,g.math('MULTIPLY',field,.12))
        woods=g.remap(broad,.41,.764,.03,.488)
        woods=g.math('ADD',woods,g.math('MULTIPLY',hill,.512),True)
        woods=g.mix(woods,g.remap(broad,.403,.691,.239,.897),wild)
        colour=g.mix(grain,forest,woods)
        stubble=g.mix((.203,.203,.11),(.316,.272,.152),g.remap(cluster,.21,.736))
        colour=g.mix(colour,stubble,g.math('MULTIPLY',glacis,.807))
        colour=g.mul(colour,g.remap(field,.192,.77,.893,1.093))
        # Let distant parcels read as low-contrast changes in the tilth.
        # Real parcel meshes replace the near fields at each settlement.
        # No field pattern is allowed past Maria's outer foot.
        off=g.math('MINIMUM',g.math('ABSOLUTE',x),g.math('ABSOLUTE',y))
        distance=g.node('VectorMath',{0:g.node('CombineXYZ',{0:off,1:belt}).outputs[0]},
                        operation='LENGTH').outputs[1]
        distance=g.math('MINIMUM',radius,distance)
        arable=g.math('MULTIPLY',g.remap(distance,1.84,15.3,1.,0.),g.remap(radius,479.96,479.99,1.,0.))
        warp=g.vmath('MULTIPLY',field,(.106,-.192,0.))
        # Vary the angle of distant strips from field to field so that
        # there is no grid aligned to the bounding box of the model.
        rows=g.vmath('ADD',g.vmath('MULTIPLY',xy,(9.47,5.29,0.)),
                     g.node('CombineXYZ',{0:g.math('MULTIPLY',y,.609),
                                          1:g.math('MULTIPLY',x,-.398)}).outputs[0])
        grid=g.vmath('FLOOR',g.vmath('ADD',rows,g.vmath('MULTIPLY',warp,(9.47,5.29,0.))))
        seed=g.noise(grid,.713,0,.5,0,'Farmland')
        harvest=g.mix((.128,.161,.078),(.264,.226,.117),g.remap(seed,.203,.774))
        parcels=g.math('MULTIPLY',arable,g.remap(field,.281,.711,.129,.681))
        colour=g.mix(colour,harvest,parcels)
        cliff=g.mix((.137,.126,.104),(.217,.203,.154),stone)
        colour=g.mix(colour,cliff,slope)
        colour=g.mul(colour,g.remap(mottle,.213,.782,.887,1.131))
        colour=g.mul(colour,g.remap(leaf,.197,.783,.832,1.174))
        colour=g.mul(colour,tone)
        snowline=g.math('ADD',elevation,g.math('MULTIPLY',field,.351))
        snow=g.remap(snowline,1.984,2.363,0,1)
        colour=g.mix(colour,(.654,.673,.689),snow)
        rough=.922
        bump=g.bump(leaf,.0017,.287)
    else:
        field=g.noise(world,973.,2,.67,.14,'Wind ripples')
        reflected=g.noise(g.vmath('MULTIPLY',world,(1.,1.,.16)),94.,3,.61,.268,'River silt')
        colour=g.mix((.019,.06,.052),(.049,.122,.106),reflected)
        rough=.232
        bump=g.bump(field,.000067,.46)
    bs=g.node('BsdfPrincipled',{'Base Color':colour,'Roughness':rough,'Normal':bump})
    g.arrange(g.node('OutputMaterial',{'Surface':bs.outputs[0]}))
    return m

@lru_cache(None)
def plain(label,base,roughness=.79):
    m=bpy.data.materials.new('Atlas | '+label)
    m.diffuse_color=(*base,1)
    m.use_nodes=True
    g=Graph(m.node_tree)
    tone=g.node('Attribute',attribute_name='Patina').outputs['Vector']
    colour=g.mul(base,tone)
    params={'Roughness':roughness}
    if label in {'Maize','Oats','Rye','Turnip','Hops','Orchard','Plough','Clipped','Yard'}:
        # Object coordinates are metres. Wind and soil break up the long
        # strips without imposing a second set of regular parcel boundaries.
        xyz=g.node('TexCoord').outputs['Object']
        ground=g.noise(xyz,.026,4,.647,.428,'Drainage')
        fibre=g.noise(g.vmath('MULTIPLY',xyz,(1.,.23,1.)),.413,3,.658,.132,'Stubble')
        grain=g.math('ADD',ground,g.math('MULTIPLY',fibre,.728))
        colour=g.mul(colour,g.remap(grain,.442,1.286,.584,1.324))
        if label not in {'Clipped','Yard'}:
            coords=g.node('SeparateXYZ',{0:xyz}).outputs
            row=g.math('ADD',coords[0],g.math('MULTIPLY',coords[1],.072))
            row=g.math('ADD',row,g.math('MULTIPLY',ground,4.3))
            pitch=4.74 if label in {'Orchard','Hops'} else 2.635
            furrow=g.math('SINE',g.math('MULTIPLY',row,tau/pitch))
            colour=g.mul(colour,g.remap(furrow,-1.,1.,.817,1.102))
            dist=g.node('VectorMath',{0:xyz},operation='LENGTH').outputs[1]
            verge=g.mix((.134,.159,.08),(.212,.202,.107),ground)
            colour=g.mix(colour,verge,g.remap(dist,1125.,3470.,.054,.831))
    elif label in {'Path','Dab','Cart','Walk','Quarry','Limestone gravel'}:
        xyz=g.node('TexCoord').outputs['Object']
        if label=='Limestone gravel':xyz=g.vmath('MULTIPLY',xyz,(1000.,1000.,1000.))
        worn=g.noise(xyz,.092,3,.664,.137,'Wheel wear')
        stones=g.noise(xyz,1.744,2,.631,.217,'Road metal')
        colour=g.mul(colour,g.remap(worn,.207,.708,.761,1.144))
        colour=g.mul(colour,g.remap(stones,.216,.728,.843,1.153))
        params['Normal']=g.bump(stones,.000041,.449)
    elif label in {'Red','Burnt','Terracotta','Slate','Blue','Pale','Wall','Sand','White','Rock'}:
        xyz=g.node('TexCoord').outputs['Object']
        age=g.noise(xyz,.33,4,.681,.39,'Weathered surface')
        colour=g.mul(colour,g.remap(age,.186,.785,.687,1.201))
        if label in {'Red','Burnt','Terracotta','Slate','Blue'}:
            z=g.node('SeparateXYZ',{0:xyz}).outputs[2]
            course=g.math('FRACT',g.math('MULTIPLY',z,5.3))
            seam=g.remap(course,.031,.233,.764,1.)
            colour=g.mul(colour,seam)
    elif label in {'Shrub','Crown','Fir'}:
        xyz=g.node('TexCoord').outputs['Object']
        leaf=g.noise(xyz,.68,4,.656,.163,'Branches')
        colour=g.mul(colour,g.remap(leaf,.219,.729,.527,1.343))
    params['Base Color']=colour
    bs=g.node('BsdfPrincipled',params)
    g.arrange(g.node('OutputMaterial',{'Surface':bs.outputs[0]}))
    return m

@lru_cache(None)
def sample_distances():
    """Shared stations for the ground, cut banks, river ribbons and roads."""
    import rings
    spans=[np.array([0.,.007,.009,.012,.025,.029,.038,.061,.102,.129,.189,.198,.215,.237,.258,.263,
             .27,.277,.284,.305,.361,.391,.396,.407,.569,.812,.84,.871,.894,1.21,1.32,1.35,1.508,
             1.613,1.918,2.22,2.532,NORTH_CROSSING,3.092,3.446,3.921,4.02,6.,246.,
             254.,376.,384.,476.,484.,532.91,626.]),
           np.linspace(.118,1.31,17),np.linspace(1.35,4.02,58),np.linspace(1.454,1.546,17),
           np.linspace(4.11,533.,586),np.linspace(534.,625.,67),np.linspace(627.,787.,50)]
    # Within a district the water stops at its surveyed harbour, short of the
    # outer road gate. The next spring is a separate, downstream watershed.
    for i,town in enumerate(rings.sites):
        end=harbour(i)
        spans.append([end,end+.005,end+.011,town['R']+town['d']+town['r']])
    for k in RADII:
        spans.extend([k+np.linspace(-3.9,3.9,26),
                      k+np.array([-.102,-.078,-.05,-.0451,-.0322,-.024,-.012,-.008,0.,
                                  .014,.029,.044,.085,.148,.386,.398,.41,.42,.441,.473])])
    for s in [INLETS[1],*SOURCES[1:]]:
        spans.append([s-.003,s-.001,s,s+.003])
        if s>240:spans.append([s+.012,s+.065,s+.111,s+.143])
    spans.extend([SOURCES,[481.407],787.+np.cumsum(np.geomspace(3.7,27.5,102))])
    stations=np.unique(np.round(np.concatenate(spans),7))
    return np.r_[stations[stations<EDGE-.25],EDGE]


def harbour(i):
    import rings
    s=rings.sites[i]
    cut=.052 if i==0 else (.085 if i>=8 else .077)
    return round(s['R']+s['d']+s['r']-cut,7)


def stations(start,end):
    t=sample_distances()
    return np.r_[start,t[(t>start+.00005)&(t<end-.00005)],end]


def relief(a,b):
    """Bend only the nearest valley, retaining the ordering of transverse cuts."""
    x=a.copy()
    y=b.copy()
    bed=np.full_like(a,1.e4)
    for idx,(u,r) in enumerate(((a,-b),(b,a),(-a,b),(-b,-a))):
        band=np.minimum(r*.74,39.)
        mask=(np.abs(u)<band)&(r>.59)&(r<591.)
        if not np.any(mask):continue
        rr=r[mask]
        uu=u[mask]
        v,w=channel(rr,idx)
        shift=np.clip(uu/.007,-1.,1.)*(w-.007)+v
        damp=mixstep(band[mask],.065,np.abs(uu))*mixstep(.59,.84,rr)*mixstep(591.,548.,rr)
        if idx%2==0:x[mask]+=shift*damp*(1 if idx==0 else -1)
        else:y[mask]+=shift*damp*(1 if idx==1 else -1)
        wet=(rr>=(.84 if idx%2==0 else INLETS[idx]))&(rr<=harbour(8+idx))
        wet|=(rr>=SOURCES[1])&(rr<=harbour(4+idx))
        wet|=(rr>=SOURCES[2])&(rr<=harbour(idx))
        wet&=np.abs(uu)<.0085
        low=bed[mask]
        low[wet]=elev(rr[wet])-.00445
        bed[mask]=low
    z=np.minimum(ground_z(x,y),bed)
    # Town islands, port quays and the short western branch of Trost.
    core=(x<-.222)&(x>-.342)&(abs(y)<.817)
    core|=(x>=-.283)&(x<=-.257)&(abs(y)<=.84)
    lake=(x>=-.407)&(x<=-.189)&(y>-.314)&(y<-.064)
    basin=(x>=-.057)&(x<-.01)&(y>=-480.473)&(y<=-480.441)
    arsenal=(x>-.25)&(x<-.009)&(y>=-380.42)&(y<=-380.386)
    z=np.where(core|lake|basin|arsenal,elev(np.hypot(x,y))-.004465,z)
    return x,y,z

def seam_normals(t,j):
    """The same surface derivative on either side of a streamed tile."""
    if j==0 or j==len(t)-1:
        return np.zeros((len(t),3),np.float32)
    p=np.stack(relief(*np.meshgrid(t,t[j-1:j+2])),axis=2)
    tangent=np.gradient(p[1],axis=0)
    normal=np.cross(tangent,p[2]-p[0])
    return normal/np.maximum(1.e-15,np.linalg.norm(normal,axis=1))[:,None]

def highlands():
    t=sample_distances()
    t=np.r_[-t[:0:-1],t]
    # Warped grid lines track the banks down to the narrow sluice in each wall.
    # Split meshes share the same edge samples along their entire common side.
    lower=seam_normals(t,0)
    for start in range(0,len(t)-1,112):
        x,y,z=relief(*np.meshgrid(t,t[start:start+113]))
        r=np.hypot(x[:-1,:-1],y[:-1,:-1])
        d=along_wall(r)
        managed=mixstep(1.67,.64,d)*mixstep(480.,479.955,r)
        wet=mixstep(1.8,3.7,z[:-1,:-1])
        # Cut grass and cart roads form a continuous glacis at the fortification.
        red=.929+.038*managed+.21*wet
        green=.974+.042*managed+.195*wet
        blue=.967+.032*managed+.26*wet
        tint=np.stack((red,green,blue),axis=2)
        ob=grid_mesh('Atlas | Relief '+str(start),TERRAIN,np.stack((x,y,z),axis=2),
                     grid_index(x.shape[1],x.shape[0]),np.stack((x,y),axis=2),matte('Plateau'),True,tint)
        # At sunrise even a quarter-degree difference between the two
        # independent edge normals would reveal the outline of every tile.
        n=np.zeros((*x.shape,3),np.float32)
        n[0]=lower
        lower=seam_normals(t,start+len(x)-1)
        n[-1]=lower
        ob.data.normals_split_custom_set_from_vertices(n.reshape(-1,3))
        ob.data.update()
    print('Plateau resolution',len(t),len(t),flush=True)

def river_line(i,start,end):
    # At a spring the leading edge is embedded in its shore. Inlet canals
    # instead meet the water surface in the capital exactly end to end.
    spring=(start in SOURCES[1:] or start==INLETS[1])
    r=stations(start-.001 if spring else start,end)
    centre,w=channel(r,i)
    # Below the dry lip of the bank, intersect the actual sloping face.
    # The last fourteen metres of width match the opening between the quays.
    w+=.00159*mixstep(.008,.012,along_wall(r))*mixstep(.0,.003,r-start+(.003 if spring else 0.))
    u=centre[:,None]+w[:,None]*np.array([-1.,1.])
    return np.broadcast_to(r[:,None],u.shape),u


def road_line(i,start,end):
    r=stations(start,end)
    c,w=channel(r,i)
    protected=mixstep(3.95,8.3,along_wall(r))*mixstep(4.64,13.51,r)
    ax=c+w+.010+protected*(.115+.047*np.sin(r*.91+i))
    if start>480:ax=c+.017
    u=ax[:,None]+np.array([-.00586,-.00484,0.,.00484,.00586])
    return np.broadcast_to(r[:,None],u.shape),u


def highways():
    road=plain('Limestone gravel',(.251,.213,.144),.885)
    for i in range(4):
        for start,end in zip((INLETS[i],*SOURCES[1:]),np.array(RADII)-.008):
            r,u=river_line(i,start,end)
            x,y=station(i,r,u)
            h=elev(r)+WATER_LEVEL
            grid_mesh('Atlas | River '+str(i),BASINS,np.stack((x,y,h),axis=2),
                      grid_index(2,len(x))[:,::-1],np.stack((x,y),axis=2),matte('Watershed'))
        for start,end in zip((*SOURCES,481.407),(*RADII,532.91)):
            # The inboard road crosses the entire gate sill to the town apron.
            r,u=road_line(i,start,end)
            x,y=station(i,r,u)
            h=elev(r)+np.array([-.000381,.000044,.000069,.000044,-.000381])
            grid_mesh('Atlas | Radial road '+str(i),ARTERIES,np.stack((x,y,h),axis=2),
                      grid_index(5,len(x))[:,::-1],np.stack((x,y),axis=2),road)
    # Patrol lanes at the foot of every wall. Break for waterways beside each gate.
    for radius in RADII:
        for i in range(4):
            theta=np.linspace(i*pi/2+.00482/radius,(i+1)*pi/2-.03012/radius,4727)
            r=radius-np.array([.04616,.0451,.0322,.03114])
            x=r[None,:]*np.sin(theta[:,None])
            y=-r[None,:]*np.cos(theta[:,None])
            z=wall_level(radius)+np.broadcast_to(np.array([-.00038,.000035,.000035,-.00038]),x.shape)
            grid_mesh('Atlas | Patrol '+str(int(radius)),ARTERIES,np.stack((x,y,z),axis=2),
                     grid_index(4,len(x)),np.stack((x,y),axis=2),road)
