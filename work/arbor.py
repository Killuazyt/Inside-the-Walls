"""Seeded, metre-scale deciduous trees. All leaves grow from modelled wood.

The three detail levels share the same scaffold, crown proportions and root
datum. No view-dependent geometry is involved. Each returned mesh is reused.
"""
from functools import lru_cache
from math import cos, sin, pi, tau, sqrt, hypot
from random import Random

import bpy
import numpy as np
from mathutils import Vector
from kit import Batch, frame
from materials import Graph
from leafwork import blade_material, SINGLE, coords

UP = Vector((0,0,1))
SPIRAL = 2.39996323
RADII = {'elm': (2.864,3.077), 'oak': (4.037,4.473), 'willow': (3.133,3.927)}


def horizontal(angle):
    return Vector((cos(angle),sin(angle),0))


def wood(b, nodes, widths, sides, rng, trunk=False):
    """Sweep a taper along a bent centreline, transporting the radial frame."""
    verts,faces,uv=[],[],[]
    axis=None
    phase=rng.uniform(0,tau)
    tint=rng.uniform(.786,1.231)
    uv_base=rng.uniform(-7,3)
    distance=0
    for j,(p,width) in enumerate(zip(nodes,widths)):
        tangent=(nodes[min(j+1,len(nodes)-1)]-nodes[max(0,j-1)]).normalized()
        if j:
            distance+=(p-nodes[j-1]).length
        if axis is None or abs(axis.dot(tangent))>.99:
            axis,other=frame(tangent)
        else:
            other=tangent.cross(axis).normalized()
            axis=other.cross(tangent).normalized()
        for i in range(sides+1):
            angle=phase+tau*(i%sides)/sides
            groove=1+.072*cos(3*angle+j*.213)+.051*cos(5*angle+j*.272)
            if trunk and j<4:
                groove+=.391*(1-j*.25)*max(0,cos(7*angle+.31))**2
            delta=(axis*cos(angle)+other*sin(angle))*width*groove
            if trunk and j<3:
                delta.z*=j*.316
            verts.append(p+delta)
            uv.append((uv_base+i*tau*widths[0]/sides,distance))
            if j and i<sides:
                a=(j-1)*(sides+1)+i
                faces.append((a,a+1,a+sides+2,a+sides+1))
    b.mesh(verts,faces,'bark',tint=(.985*tint,tint,1.082*tint),uvs=uv,smooth=True)


def tapered(b, nodes, radius, ratio, sides, rng):
    widths=[radius*(1-(1-ratio)*(j/(len(nodes)-1))**1.267) for j in range(len(nodes))]
    wood(b,nodes,widths,sides,rng)


def root_flare(b, radius, rng, hero):
    """Broad roots turn and disappear into the soil at the surveyed datum."""
    R=rng.uniform
    phase=R(0,tau)
    steps=7 if hero else 3
    count=rng.randint(5,8)
    for j in range(count):
        a=phase+j*tau/count+R(-.228,.197)
        forward=horizontal(a)
        side=UP.cross(forward)
        length=R(1.77,2.966)*radius
        arc=R(-.48,.417)*radius
        width=R(.264,.651)*radius
        high=R(1.233,2.14)*radius
        verts,uv,faces=[],[],[]
        for i in range(steps+1):
            t=i/steps
            mid=forward*(.58*radius+length*t)+side*(arc*sin(4.136*t))
            for k in range(steps+1):
                q=pi*k/steps
                dx=width*(1-.866*t)*cos(q)
                z=(1-t)**2.26*high*sin(q)
                verts.append(mid+side*dx+UP*z)
                uv.append((q*width,t*length))
                if i and k:
                    m=i*(steps+1)+k
                    faces.append((m,m-1,m-steps-2,m-steps-1))
        b.mesh(verts,faces,'bark',tint=R(.794,1.086),uvs=uv,smooth=True)


def twig(b, path, r0):
    """Three-sided wood to a single terminal bud, with no intervening gaps."""
    u,v=frame((path[1]-path[0]).normalized())
    verts,faces=[],[]
    for j,p in enumerate(path[:-1]):
        r=r0*(1-.69*j/(len(path)-1))
        verts.extend((p+u*r,p-(u*.5+v*.866)*r,p+(v*.866-u*.5)*r))
        if j:
            for i in range(3):
                a=(j-1)*3+i
                c=(j-1)*3+(i+1)%3
                faces.append((a,a+3,c+3,c))
    n=len(verts)
    verts.append(path[-1])
    faces.extend([(n-3,n,n-2),(n-2,n,n-1),(n-1,n,n-3)])
    b.mesh(verts,faces,'bark',tint=(1.233,1.243,1.07),smooth=True)


def scaffold(kind, rng):
    """Dominant leader and asymmetric crown. Side shoots start on actual nodes."""
    R=rng.uniform
    oak=kind=='oak'
    willow=kind=='willow'
    phase=R(0,tau)
    wind=horizontal(phase)
    cross=horizontal(phase+pi/2)
    lean=R(.24,.65) if not willow else R(.529,1.071)
    crook=.437 if oak else .451 if willow else .176
    collar=R(.282,.354) if not oak else R(.394,.478)
    clear=R(1.414,2.163) if oak or willow else R(2.261,2.774)
    leader=R(5.92,6.55) if oak else R(6.61,7.202)
    heights=[0,.183,.493,1.114]+[clear+(leader-clear)*(i/8)**1.041 for i in range(9)]
    spine=[]
    widths=[]
    for i,z in enumerate(heights):
        t=z/leader
        p=UP*z+wind*(t*lean+crook*sin(t*6.214))
        p+=cross*(crook*sin(1.9*pi*t)+min(t*3,1)*R(-crook*.246,crook*.246))
        spine.append(p)
        flare=(1.702,1.29,1.123,1)[min(i,3)]
        widths.append(collar*flare*(1-.776*t**1.316))

    # Real boughs rise before they turn outwards. Oaks thicken and bend low,
    # while willow limbs rise higher to carry the weight of the hanging shoots.
    stretch=1.28 if oak else .94 if not willow else 1.07
    branches=[]
    for i in range(9):
        f=i/8
        a=phase+SPIRAL*i+R(-.387,.442)
        axis,side=horizontal(a),horizontal(a+pi/2)
        start=spine[4+i]
        drop=R(-.337,.353)
        if oak:
            dz=R(.797,1.631)+.731*f
            bend=R(.297,.917)
            run=R(2.136,2.915)*(1-.534*f**2)
        elif willow:
            dz=R(2.916,3.698)-1.49*f
            bend=R(.546,1.033)
            run=R(1.912,2.639)*(1-.497*f**2)
        else:
            dz=R(1.913,2.921)-1.302*f
            bend=R(.183,.497)
            run=R(1.551,2.241)*(1-.647*f**2)
        bow=R(-.52,.63)
        nodes=[start]
        for j in range(1,8):
            t=j/7
            radial=run*t**(1.06 if oak else 1.46)+R(-.079,.071)
            lateral=bow*sin(pi*t)+R(-crook*.437,crook*.436)
            elevation=dz*t+bend*sin(pi*t)+drop*t+R(-.084,.092)
            nodes.append(start+axis*radial+side*lateral+UP*elevation)
        base_r=widths[i+4]*R(.474,.693)
        branches.append((nodes,base_r))
    return spine,widths,branches,stretch


def offshoots(branch, stretch, kind, rng):
    """Scaffold to secondary limbs to terminal sprays; independent of LOD."""
    R=rng.uniform
    primary,base_r=branch
    forward=primary[-1]-primary[0]
    forward.z=0
    forward.normalize()
    across=UP.cross(forward)
    sign=rng.choice((-1,1))
    for j in range(6):
        f=j/5
        sign=-sign
        d=R(.29,1.498)*sign
        a=forward*cos(d)+across*sin(d)
        p=primary[j+2]
        run=R(.81,1.561)*stretch*(1-.274*f)
        dz=R(.211,1.567)
        if kind=='willow':
            dz=R(.192,1.034)
        if kind=='oak' and j<3:
            dz-=.343
        lift=R(.091,.358)
        nodes=[p]
        for i in range(1,5):
            t=i*.25
            nodes.append(p+a*(run*t)+UP*(t*dz+lift*sin(pi*t))+
                         across*R(-.116,.116)+forward*R(-.062,.12))
        radius=base_r*(.467-.217*f)
        tips=[]
        for k in range(4):
            az=R(-1.88,1.88)
            q=nodes[k+1]
            direct=a*cos(az)+UP.cross(a)*sin(az)
            direction=direct*R(.34,.841)*stretch+UP*R(-.209,.679)
            if kind=='willow':
                direction.z+=.093
            mid=q+direction*.577+across*R(-.084,.097)+UP*R(.031,.149)
            tips.append(([q,mid,q+direction],direct))
        yield nodes,radius,tips


def palette(kind, rng):
    """Reflectance in linear RGB, varied coherently within each tree."""
    R=rng.uniform
    if kind=='elm':
        return (R(.097,.133),R(.146,.197),R(.028,.056))
    if kind=='willow':
        return (R(.134,.181),R(.192,.264),R(.057,.087))
    return (R(.091,.119),R(.132,.177),R(.027,.059))


def grove_material():
    """Broken light across groups of leaves below the resolution of the lens."""
    name='Canopy • distant stands'
    material=bpy.data.materials.get(name)
    if material:
        return material
    material=bpy.data.materials.new(name)
    material.diffuse_color=(.079,.134,.046,1)
    material.use_nodes=True
    g=Graph(material.node_tree)
    position=g.node('NewGeometry').outputs['Position']
    leaflets=g.noise(position,4.91,3,.604,.097,'Patches of sunlight')
    tint=g.node('Attribute',attribute_name='Patina').outputs['Vector']
    color=g.mul(tint,g.node('ObjectInfo').outputs['Color'])
    color=g.mul(color,g.remap(leaflets,.361,.681,.334,1.784))
    normal=g.bump(leaflets,.087,.493)
    surface=g.node('BsdfDiffuse',{'Color':color,'Normal':normal,'Roughness':.791})
    transmitted=g.node('BsdfTranslucent',{'Color':color})
    mix=g.node('MixShader',{0:.284,1:surface.outputs[0],2:transmitted.outputs[0]})
    # The tips of a folded spray split into finer lobes. Holes are cut in
    # world space on the real silhouette, irrespective of the camera.
    reach=g.node('SeparateXYZ',{0:g.node('TexCoord').outputs['UV']}).outputs[1]
    ragged=g.remap(reach,.236,1,.289,.504)
    leaf=g.math('GREATER_THAN',leaflets,ragged)
    holes=g.node('BsdfTransparent')
    cut=g.node('MixShader',{0:leaf,1:holes.outputs[0],2:mix.outputs[0]})
    out=g.node('OutputMaterial',{'Surface':cut.outputs[0]})
    g.arrange(out)
    return material


def distant_crown(b, nodes, pigment, kind, rng):
    """Four lobed, folded sprays share a real woody tip. Open gaps reveal sky."""
    R=rng.uniform
    q=nodes[-1]
    radius=1.658 if kind=='oak' else 1.385 if kind=='elm' else 1.17
    phase=R(0,tau)
    forward=(q-nodes[0]).normalized()
    for i in range(4):
        a=phase+i*SPIRAL+R(-.286,.253)
        radial=horizontal(a)
        if kind=='willow':
            drop=min(R(.957,3.962),q.z-1.35) if i else R(-.431,.649)
            rise=radial*R(.613,1.11)-UP*drop
            cross=UP.cross(radial)*R(.483,.785)
            out=radial
        else:
            rise=(radial+UP*R(-1.011,1.63)+forward*.53).normalized()*radius*R(.822,1.253)
            cross=UP.cross(radial)*R(.392,.723)*radius
            out=cross.cross(rise).normalized()
        verts=[q]
        for j in range(6):
            t=R(.789,1.114) if j%2 else R(.516,.737)
            sway=R(-.322,.338)
            verts.append(q+rise*t+cross*(.394*j-1)+out*sway)
        tone=R(.568,1.309)
        b.mesh(verts,[(0,k,k+1) for k in range(1,6)],grove_material(),
               tint=tuple(value*tone for value in pigment),smooth=True,
               uvs=[(0,0)]+[(j/5,1) for j in range(6)])


def leaves(b, path, kind, lod, pigment, rng):
    """Alternating leaves on each stem. Their first vertex lies on the twig."""
    R=rng.uniform
    weeping=kind=='willow'
    hero=lod==2
    n=rng.randint(20,22) if hero else rng.randint(10,12)
    length=(.181 if kind=='elm' else .237 if weeping else .217)*R(.86,1.177)
    if not hero:
        length*=2.053
    width=(.314 if kind=='elm' else .106 if weeping else .294)
    if not hero:
        width*=1.302
    offset=R(0,tau)
    shade=R(.59,1.394)*(.771+.029*path[-1].z)
    base_hue=R(.792,1.116)
    # Shared batches for a spray keep the build cost independent of the
    # number of material slots. No normal of a leaf depends on camera position.
    verts,faces,uv,tints=[],[],[],[]
    segments=len(path)-1
    for j in range(n):
        f=.086+.912*(j+R(.05,.904))/n
        k=min(segments-1,int(f*segments))
        root=path[k].lerp(path[k+1],f*segments-k)
        tangent=(path[k+1]-path[k]).normalized()
        az=offset+j*(2.807 if not weeping else 2.392)+R(-.48,.48)
        direct=horizontal(az)
        direction=direct+tangent*R(.238,.813)+UP*R(-.564,.699)
        if weeping:
            direction.z-=R(.261,.931)
        extent=length*R(.684,1.218)*(.81+.291*sin(f*2.775))
        dx=direction.normalized()*extent
        side=UP.cross(dx.normalized()).normalized()
        side=(side+UP*R(-.682,.697)).normalized()
        dy=side*extent*width*R(.713,1.159)
        curve=UP*extent*R(.067,.392)
        tip=root+dx-curve
        age=R(.811,1.137)*shade
        tone=(pigment[0]*base_hue*age*(1+.316*f**3),
              pigment[1]*age*(1+.136*f),pigment[2]*age*R(.766,1.142))
        m=len(verts)
        if hero:
            # An asymmetric six-vertex lamina folds along its central vein.
            basal=R(.211,.346)
            shoulder=R(.544,.731)
            w0=.631 if kind=='oak' else .641 if weeping else .903
            w1=1.035 if kind=='oak' else .804 if weeping else .856
            lower=root+dx*basal-curve*.126
            upper=root+dx*shoulder-curve*.506
            flex=UP*extent*R(.012,.078)
            verts.extend((root,lower-dy*w0-flex,upper-dy*w1-flex,tip,
                          upper+dy*w1+dx*.044-flex,lower+dy*w0+dx*.051-flex))
            uv.extend(coords(SINGLE[kind],(j+int(offset*7))%4))
            faces.extend(((m,m+1,m+2,m+3),(m,m+3,m+4,m+5)))
        else:
            front=root+dx*R(.349,.554)-curve*.342
            flex=UP*extent*(.054+.038*sin(3.51*az))
            verts.extend((root,front-dy-flex,tip,front+dy+dx*.093-flex))
            uv.extend(coords(SINGLE[kind]+3,(j+int(offset*5))%4))
            faces.extend(((m,m+1,m+2),(m,m+2,m+3)))
        tints.extend((tone,tone))
    b.mesh(verts,faces,blade_material(),uvs=uv)
    b.tints[-len(tints):]=tints


def terminal(b, nodes, axis, kind, lod, pigment, rng):
    """The final lateral sprays fork beside one another along a curved twig."""
    R=rng.uniform
    hero=lod==2
    count=4 if hero else 2
    for i in range(count):
        sign=-1 if i%2 else 1
        turn=R(.316,1.73)*sign
        forward=axis*cos(turn)+UP.cross(axis)*sin(turn)
        if hero:
            p=nodes[i//2].lerp(nodes[i//2+1],.561 if i%2==0 else 1.)
        else:
            p=nodes[0].lerp(nodes[-1],.498 if i==0 else 1.)
        reach=R(.466,.843)
        if kind=='oak':
            reach*=1.133
        if kind=='willow':
            # Short oblique shoots and long descending withies coexist.
            length=R(.527,1.953) if i==0 else R(1.639,3.781)
            length=max(.374,min(length,p.z-R(1.356,2.281)))
            lean=horizontal(-.327)*R(.123,.397)
            tip=p+forward*reach+lean-UP*length
            mid=p+forward*reach*.841+lean*.26-UP*length*.391
        else:
            growth=forward*reach+UP*R(-.378,.592)
            tip=p+growth
            mid=p+growth*.526+UP*R(.021,.171)
        path=[p,mid,tip] if hero else [p,tip]
        twig(b,path,.0079 if hero else .011)
        leaves(b,path,kind,lod,pigment,rng)


@lru_cache(None)
def tree(seed=0,kind='elm',lod=1):
    """Return one reusable tree mesh rooted at z=0, metres, Z up."""
    if kind not in RADII or lod not in (0,1,2):
        raise ValueError('Expected elm, oak or willow and a detail level of 0, 1 or 2')
    key=89431+int(seed)*13217+('elm','willow','oak').index(kind)*4597
    growth=Random(key)
    detail=Random(key+311)
    twigs=Random(key+237)
    height=growth.uniform(8.287,10.713)
    radius=growth.uniform(*RADII[kind])
    pigment=palette(kind,growth)
    spine,widths,branches,stretch=scaffold(kind,growth)
    b=Batch()
    wood(b,spine,widths,(5,9,17)[lod],detail,True)
    if lod:
        root_flare(b,widths[3],Random(key+72),lod==2)
    sucker=Random(key+913)
    for branch in branches:
        primary,base_r=branch
        if lod:
            tapered(b,primary,base_r,.229,7 if lod==2 else 4,detail)
        else:
            twig(b,[primary[0],*primary[2:]],base_r)
        for nodes,r0,tips in offshoots(branch,stretch,kind,growth):
            if lod==0:
                twig(b,[nodes[0],nodes[-1]],r0)
                distant_crown(b,nodes,pigment,kind,detail)
                continue
            tapered(b,nodes,r0,.226,5 if lod==2 else 3,detail)
            for path,direct in tips:
                twig(b,path if lod==2 else [path[0],path[-1]],max(.0124,r0*.426))
                terminal(b,path,direct,kind,lod,pigment,twigs)
        if lod and kind!='willow':
            start=primary[sucker.randint(2,4)]
            side=horizontal(sucker.uniform(0,tau))
            end=start+side*.631+UP*sucker.uniform(.437,1.311)
            path=[start,start.lerp(end,.512)-side*.135,end]
            twig(b,path if lod==2 else [start,end],.018)
            terminal(b,path,side,kind,lod,pigment,sucker)
    points=np.asarray(b.verts,dtype=np.float32)
    radial=np.hypot(points[:,0],points[:,1])
    r_max=float(radial.max())
    t=radial/r_max
    # Compress exceptional outlying shoots slightly without narrowing the
    # central crown or overstating the trunk's diameter at the root collar.
    spread=1+.253*(1-t)*np.minimum(1,t*3)
    points[:,:2]*=(radius/r_max*spread)[:,None]
    points[:,2]*=height/float(points[:,2].max())
    b.verts=points
    mesh=b.data(f'{kind.title()} • {seed} • LOD {lod}')
    mesh['height']=height
    mesh['radius']=radius
    if lod==2:
        # Shape keys belong to the shared mesh, but Blender's creation API
        # lives on Object. No auxiliary objects are linked into the scene.
        owner=bpy.data.objects.new('Canopy template',mesh)
        try:
            breeze(owner,key)
        finally:
            bpy.data.objects.remove(owner)
    return mesh


def breeze(ob, seed=0):
    """Subtle low-frequency crown lean and a second, locally varying gust.

    All vertices use one displacement field evaluated on their original
    coordinates, so each leaf's petiole follows its branch. Only high-detail
    hero trees are eligible. Shared meshes carry precisely one pair of keys.
    """
    mesh=ob.data
    if mesh.shape_keys:
        return
    xyz=np.empty((len(mesh.vertices),3),np.float32)
    mesh.vertices.foreach_get('co',xyz.ravel())
    x,y,z=xyz.T
    crown=np.clip((z-.91)/(mesh['height']-.91),0,1)
    radial=np.minimum(np.hypot(x,y)/mesh['radius'],1.)
    open_side=np.clip((radial-.164)*1.67,0.,1.)*np.clip(z-.8,0.,1.)
    willow=mesh.name.startswith('Willow')
    pendant=(1-crown)*open_side*float(willow)
    ob.shape_key_add(name='Rest')
    rng=Random(seed+238862)
    period_frames=8*rng.randrange(113,149)
    for i in (0,1):
        phase=rng.uniform(0,tau)
        coords=xyz.copy()
        if not i:
            # A gentle sweep is felt first along the exposed tips. Lower
            # willow branches are more flexible than the heavy oak limbs.
            wave=np.sin(.743*x+.453*y+.733*z+phase)
            coords[:,0]+=.036*crown*crown+.024*open_side*wave+.048*pendant
            coords[:,1]+=.012*open_side*np.cos(.918*y+.649*z+phase)
            coords[:,2]+=.006*open_side*wave
            period=rng.uniform(71,99)
        else:
            ripple=np.sin(1.237*x-.942*y+1.051*z+phase)
            finer=np.sin(4.217*x+.849*y+2.461*z+phase)
            coords[:,0]+=.014*open_side*ripple+.021*pendant
            coords[:,1]+=.009*crown*crown+.011*open_side*finer
            coords[:,2]+=.006*open_side*finer
            period=rng.uniform(37,51)
        key=ob.shape_key_add(name='Twig flutter' if i else 'Crown sway',from_mix=False)
        key.data.foreach_set('co',coords.ravel())
        key.slider_min=-1
        key.slider_max=1
        # Overlapping frequencies avoid a mechanically repeating oscillation.
        frequency=round(period_frames/period)
        for offset in range(0,period_frames+1,8):
            a=tau*offset/period_frames
            envelope=.716+.224*sin((3+i)*a+phase)
            key.value=envelope*sin(frequency*a+phase)+.052*cos((frequency+7)*a)
            key.keyframe_insert(data_path='value',frame=offset+1)
    keys=mesh.shape_keys
    keys.name=mesh.name+' • Breeze'
    action=keys.animation_data.action
    action.name=keys.name
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    curve.modifiers.new('CYCLES')
                    curve.update()
    mesh['breeze_period']=period_frames
