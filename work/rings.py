"""Geographic wall atlas. One scene unit equals one kilometre.

The gates are the datum. With a district oriented like Shiganshina, the local
positive Y runs inland; turn around Z by a and add (x,y) for world coordinates.
"""
from math import pi, sin, cos, asin, sqrt, atan2, hypot
from random import Random


def _sites():
    # The three radii and orientation are canonical. Eleven local radii and
    # straight lengths are layout estimates; the southern salient matches the
    # metre-scale survey. Give unnamed districts directional designations.
    layout = (
        ('Maria',480., [('Shiganshina',.320,.205),('East district',.427,.228),
                        ('North district',.383,.194),('West district',.461,.217)]),
        ('Rose',380., [('Trost',.799,.372),('Karanes',.586,.274),
                       ('Utopia',.518,.216),('Krolva',.672,.332)]),
        ('Sina',250., [('Ehrmich',.887,.463),('Stohess',1.047,.471),
                       ('Orvud',.766,.384),('Yarckel',.716,.352)]),
    )
    for ring, radius, districts in layout:
        for i,(name,r,d) in enumerate(districts):
            side='SENW'[i]
            a=i*pi/2
            yield dict(ring=ring,side=side,R=radius,x=round(radius*sin(a),10),
                       y=round(-radius*cos(a),10),a=a,r=r,d=d,water=-.017,name=name)


sites=list(_sites())


def point(site,u,v):
    c=round(cos(site['a']))
    s=round(sin(site['a']))
    return site['x']+c*u-s*v,site['y']+s*u+c*v


def outer_gate(site):
    return point(site,0,-site['d']-site['r'])


# Vertices are generated in metre-scale local frames. Only linked objects are
# scaled into atlas units, preserving float precision around the large rings.
DETAIL_RADIUS=1900.
QUARTERS=108
SCALE=(.001,.001,.001)
PALETTE={
    'lime':((.427,.396,.326),.82),
    'rib':((.463,.442,.397),.81),
    'cap':((.545,.516,.464),.7),
    'stone':((.341,.282,.211),.8),
    'brick':((.259,.151,.097),.82),
    'roof':((.224,.076,.043),.72),
    'timber':((.078,.044,.027),.73),
    'iron':((.035,.034,.028),.55),
    'black':((.011,.013,.011),.81),
    'green':((.071,.102,.037),.8),
}


def _materials():
    import bpy
    tables={}
    for key,(base,roughness) in PALETTE.items():
        name='Atlas | '+key.title()+' • Curtain'
        existing=bpy.data.materials.get(name)
        if existing:
            tables[key]=existing
            continue
        mat=bpy.data.materials.new(name)
        mat.diffuse_color=(*base,1.)
        mat.roughness=roughness
        mat.use_nodes=True
        tree=mat.node_tree
        out=tree.nodes.get('Material Output')
        bs=tree.nodes.get('Principled BSDF')
        out.location=(610,110)
        bs.location=(280,110)
        bs.inputs['Base Color'].default_value=(*base,1)
        bs.inputs['Roughness'].default_value=roughness
        if key=='iron':
            bs.inputs['Metallic'].default_value=.58
        if key in ('lime','cap','rib','stone','brick'):
            # Noise is evaluated in object metres and breaks up the long
            # sunlit bands. It needs no bitmap or external source dependencies.
            tex=tree.nodes.new('ShaderNodeTexCoord')
            tex.location=(-1000,150)
            cloud=tree.nodes.new('ShaderNodeTexNoise')
            cloud.location=(-745,150)
            cloud.inputs['Scale'].default_value=.146 if key in ('lime','rib') else .422
            cloud.inputs['Detail'].default_value=4
            cloud.inputs['Roughness'].default_value=.68
            tree.links.new(tex.outputs['Object'],cloud.inputs['Vector'])
            ramp=tree.nodes.new('ShaderNodeValToRGB')
            ramp.location=(-489,150)
            for stop,k,p in zip(ramp.color_ramp.elements,(.628,1.241),(.227,.767)):
                stop.position=p
                stop.color=(*(v*k for v in base),1.)
            tree.links.new(cloud.outputs['Fac'],ramp.inputs[0])
            pigment=tree.nodes.new('ShaderNodeAttribute')
            pigment.attribute_name='Patina'
            pigment.location=(-455,-165)
            mult=tree.nodes.new('ShaderNodeMixRGB')
            mult.location=(-90,91)
            mult.blend_type='MULTIPLY'
            mult.inputs[0].default_value=1.
            tree.links.new(ramp.outputs['Color'],mult.inputs[1])
            tree.links.new(pigment.outputs['Vector'],mult.inputs[2])
            tree.links.new(mult.outputs[0],bs.inputs['Base Color'])
        tables[key]=mat
    return tables


def _loin(b,lower,upper,stone,tone):
    """Join two cross sections, ordered around the axis of travel."""
    for i in range(len(lower)):
        j=(i+1)%len(lower)
        b.face([lower[i],upper[i],upper[j],lower[j]],stone,tone)


def _sector(radius,angle,mat):
    """A linked sector of real ten-metre-thick wall between district zones."""
    from kit import Batch
    b=Batch()
    length=radius*angle
    n_bays=round(length/20)
    def section(a):
        return [((radius+d)*sin(a), radius-(radius+d)*cos(a),z)
                for d,z in ((5.75,-5),(5,50),(-5,50),(-5.75,-5))]
    pieces=max(8,round(length/120))
    # The object transforms are native Blender float32 near +/-480 km.
    # A twelve-centimetre lap hides sub-centimetre/centimetre gaps on both
    # sides of each change of frame without moving either nominal radius.
    sweep=angle+.24/radius
    last=section(-sweep/2)
    b.face(last,mat['lime'])
    for j in range(pieces):
        nxt=section(sweep*((j+1)/pieces-.5))
        _loin(b,last,nxt,mat['lime'],1)
        last=nxt
    b.face(last[::-1],mat['lime'])
    for i in range(n_bays):
        a=angle*((i+.5)/n_bays-.5)
        pos=(radius*sin(a),radius*(1-cos(a)),23.06)
        b.box(pos,(2.25,12.16,56.04),mat['rib'],rot=a)
    return b.data('Atlas | '+str(round(radius/1000))+' km • section')


def _bay_run(b,line,rng,mat):
    """District section with double taper, pale apron, crown and retaining ribs."""
    profile=((6.03,-5),(5.7,11.73),(5.04,13.85),(5.,49.45),(4.55,50),
             (-4.55,50),(-5.,49.45),(-5.04,13.85),(-5.7,11.73),(-6.03,-5))
    for (x0,y0),(x1,y1) in zip(line,line[1:]):
        dx,dy=x1-x0,y1-y0
        length=hypot(dx,dy)
        ang=atan2(dy,dx)
        c,s=dx/length,dy/length
        tone=rng.uniform(.913,1.067)
        start=[(x0+s*d,y0-c*d,z) for d,z in profile]
        end=[(x1+s*d,y1-c*d,z) for d,z in profile]
        for j in range(len(profile)):
            k=(j+1)%len(profile)
            material=mat['cap'] if j in (1,3,5,7) else mat['lime']
            b.face([start[j],end[j],end[k],start[k]],material,tone)
        b.face(start,mat['lime'],tone)
        b.face(end[::-1],mat['lime'],tone)
        # Piers bridge the narrow mitre gaps of each faceted segment.
        with b.transform((x0,y0,0),ang):
            b.box((0,0,23.058),(2.245,12.16,56.08),mat['rib'],tint=tone)
            foot=[(-1.34,-7.69,-5),(1.34,-7.69,-5),(1.34,7.69,-5),(-1.34,7.69,-5)]
            head=[(-1.12,-6.08,13.62),(1.12,-6.08,13.62),(1.12,6.08,13.62),(-1.12,6.08,13.62)]
            for j in range(4):
                k=(j+1)%4
                b.face([foot[j],foot[k],head[k],head[j]],mat['rib'],tone)


def _neighbourhood(radius,mat):
    """The through line around each inboard gate. Longitude is measured from it."""
    from kit import Batch
    b=Batch()
    rng=Random(int(radius))
    for x0,x1 in ((-DETAIL_RADIUS,-26.25),(9.25,DETAIL_RADIUS)):
        count=round((x1-x0)/20)
        x=[x0+(x1-x0)*i/count for i in range(count+1)]
        line=[(u,radius-sqrt(radius**2-u**2)) for u in x]
        _bay_run(b,line,rng,mat)
    return b.data('Atlas | '+str(round(radius/1000))+' km • gate approach')


def _salient(site,mat):
    from kit import Batch
    b=Batch()
    r=site['r']*1000
    d=site['d']*1000
    radius=site['R']*1000
    meet=radius-sqrt(radius**2-r**2)
    rng=Random(round(r))
    n=round((pi*r/20-1)/2)*2+1
    half=(n-1)//2
    turn=pi/n
    for side in (-1,1):
        count=round((d+meet)/20)
        line=[(side*r,meet-(d+meet)*j/count) for j in range(count+1)]
        line.extend((side*r*sin((j+.5)*turn),-d-r*cos((j+.5)*turn))
                    for j in range(half-1,-1,-1))
        _bay_run(b,line,rng,mat)
    label=site['ring']+' • '+site['name']
    return b.data('Atlas | '+label+' • outward arc'),2*r*sin(turn/2),-d-r*cos(turn/2)


def _arch(b,cx,r,spring,mat,sluice):
    from math import pi,sin,cos
    n=17
    arc=[(cx+r*cos(pi*i/n),spring+r*sin(pi*i/n)) for i in range(n+1)]
    for i,((x0,z0),(x1,z1)) in enumerate(zip(arc,arc[1:])):
        b.face([(x0,-9,z0),(x1,-9,z1),(x1,9,z1),(x0,9,z0)],mat['stone'],.821)
        for s in (1,-1):
            with b.transform(scale=(1,s,1)):
                b.face([(x1,-9,z1),(x0,-9,z0),(x0,-9,17.65),(x1,-9,17.65)],mat['brick'])
                rim=[(cx+rr*cos(a),-9.165,spring+rr*sin(a))
                     for rr,a in ((r,i*pi/n),(r+.91,i*pi/n),(r+.91,(i+1)*pi/n),(r,(i+1)*pi/n))]
                b.face(rim,mat['cap'],.84+.12*cos(i*21))
    for s in (-1,1):
        for sign in (-1,1):
            x=cx+sign*(r+.45)
            b.box((x,s*9,(spring-4.5)/2),(.96,.696,spring+4.5),mat['cap'])
            b.box((x,s*9,spring-.08),(1.39,.989,.39),mat['cap'])
        b.box((cx+s*r*.711,-5.24,31.956),(.54,.694,29.5),mat['iron'])
        b.box((cx+s*r*.711,-5.093,31.956),(1.05,.41,29.5),mat['stone'])
        if not sluice:
            b.box((cx+s*(r+2.13),-9.399,10.146),(1.635,.2,8.9),mat['green'])
            b.box((cx+s*(r+2.13),-9.528,11.252),(1.148,.095,1.888),mat['cap'])
    b.box((cx,-5.92,47.987),(r*1.65+1.613,2.48,3.667),mat['brick'])
    for dz in (-1.745,1.745):
        b.box((cx,-5.92,47.987+dz),(r*1.65+2.26,2.866,.309),mat['cap'])
    for j in range(5):
        b.box((cx+(j-2)*1.576,-7.212,47.887),(.618,.197,1.538),mat['black'])


def _gate(mat,outer):
    from kit import Batch
    b=Batch()
    lo,hi=(-10.,10.) if outer else (-26.25,9.25)
    cx=(lo+hi)/2
    b.box((cx,0,33.821),(hi-lo,10,32.358),mat['lime'])
    b.box((cx,0,49.8),(hi-lo,10.16,.43),mat['cap'])
    openings=[(0,4.67,8.71,False)]
    if not outer:
        openings.insert(0,(-17,5.55,4.625,True))
    previous=lo
    for x,r,z,water in openings:
        b.box(((previous+x-r)/2,0,6.325),(x-r-previous,18,22.65),mat['brick'])
        _arch(b,x,r,z,mat,water)
        if water:
            for i in range(9):
                b.box((x+r*(i-4)*.25,0,9.091),(.273,.33,8.01),mat['iron'])
            b.box((x,0,5.57),(r*2,.6,.64),mat['iron'])
        else:
            low=-.1 if outer else 7.84
            b.box((x,0,(low+14)/2),(2*r,.71,14-low),mat['timber'])
            for i in range(5):
                b.box((x,0,low+(14-low)*i/5),(2*r,.934,.324),mat['iron'])
        previous=x+r
    b.box(((previous+hi)/2,0,6.325),(hi-previous,18,22.65),mat['brick'])
    b.box((cx,0,17.636),(hi-lo,18,.261),mat['brick'])
    edges=[lo,hi]+([] if outer else [-8.27])
    for x in edges:
        b.box((x,0,34.23),(2.245,12.16,33.74),mat['rib'])
    # The first course of an angled bay stops at its centreline. Extend the
    # two jambs into the adjacent bay by more than its bevel, below the ribs.
    for x in (lo,hi):
        b.box((x,0,6.208),(1.572,12.38,22.52),mat['stone'])
    for side in (-1,1):
        for h in (15.116,17.666):
            b.box((cx,9*side,h),(hi-lo+.724,1.234,.469),mat['cap'])
        n=round((hi-lo)/1.22)
        for j in range(n):
            b.box((lo+(j+.5)*(hi-lo)/n,9.117*side,16.35),(.453,.365,1.035),mat['black'])
    if outer:
        b.box((0,5.362,29.17),(9.07,1.014,22.954),mat['timber'])
        for s in (-1,1):
            b.box((s*5.31,5.94,33.179),(1.699,2.37,31.33),mat['brick'])
        for j in range(5):
            b.box((0,5.97,18.16+j*5.14),(9.61,.377,.61),mat['iron'])
        b.box((0,5.873,43.86),(10.82,1.618,10.28),mat['stone'])
        for h in (39.,44.31,48.94):
            b.box((0,6.14,h),(12.516,2.206,.479),mat['cap'])
    for x in (lo-3.40,hi+3.40):
        b.box((x,-9.737,3.3),(6.47,6.4,8.86),mat['brick'])
        b.box((x,-9.737,6.09),(6.728,6.594,3.18),mat['cap'])
        for sign in (-1,1):
            for j in range(2):
                b.box((x+sign*(.815+j*1.737),-13.122,6.21),(.736,.247,1.37),mat['black'])
            b.box((x+sign*1.721,-9.737,8.959),(4.599,7.353,.38),mat['roof'],rot=(0,sign*.701,0))
        b.box((x,-13.033,1.657),(1.772,.421,3.324),mat['timber'])
    label='Frontier port' if outer else 'Inland port'
    return b.data('Atlas | '+label)


def build():
    from kit import group, instance
    mat=_materials()
    gates=(_gate(mat,False),_gate(mat,True))
    for ring in ('Maria','Rose','Sina'):
        districts=[d for d in sites if d['ring']==ring]
        radius=districts[0]['R']
        start=asin(DETAIL_RADIUS/(radius*1000))
        span=(pi/2-2*start)/QUARTERS
        sector=_sector(radius*1000,span,mat)
        tangent=_neighbourhood(radius*1000,mat)
        main=group('Atlas | '+ring+' • '+str(round(radius))+' km')
        towns=group('Atlas | '+ring+' • district gates')
        for site in districts:
            angle=site['a']
            datum=(site['x'],site['y'],0)
            label='Atlas | '+ring+' / '+site['name']
            for i in range(QUARTERS):
                a=angle+start+span*(i+.5)
                loc=(radius*sin(a),-radius*cos(a),0)
                instance(sector,'Atlas | '+ring+' • '+site['side']+f' {i+1:03}',main,loc,a,SCALE)
            instance(tangent,label+' • main line',towns,datum,angle,SCALE)
            instance(gates[0],label+' • sluice and road',towns,datum,angle,SCALE)
            wall,width,offset=_salient(site,mat)
            instance(wall,label+' • district arc',towns,datum,angle,SCALE)
            front=(*point(site,0,offset/1000),0)
            instance(gates[1],label+' • outer gate',towns,front,angle+pi,(.001*width/20,.001,.001))

