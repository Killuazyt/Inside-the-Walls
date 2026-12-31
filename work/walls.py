"""Maria's southern salient. Geometry in metres, Z-up, both gate faces modelled."""
from math import pi, sin, cos, hypot, sqrt, tau, atan2
from random import Random

from kit import Batch, group, instance
from life import Workshop

COLLECTION = '01 • Maria | Fortifications'
WATER_X = -17
RADIUS = 320
ARC_COUNT = 51
ARC_STEP = pi / ARC_COUNT
ARC_LENGTH = 2 * RADIUS * sin(ARC_STEP/2)
ARC_Y = 30 - RADIUS*cos(ARC_STEP/2)


def prism(b, outline, y0, y1, material, tint=1):
    """Sweep a positive XZ profile in Y; y0 faces the countryside."""
    n = len(outline)
    pts = [(x, y, z) for y in (y0, y1) for x, z in outline]
    faces = [tuple(range(n)), tuple(reversed(range(n,2*n)))]
    faces.extend((i, i+n, (i+1)%n+n, (i+1)%n) for i in range(n))
    b.mesh(pts, faces, material, tint)


def weathered_skin(portal=False):
    """Add local runoff to the existing world-space limestone weathering."""
    import bpy
    from materials import get, Graph
    name = 'Fortification • '+('winch stains' if portal else 'joints and buttress returns')
    existing = bpy.data.materials.get(name)
    if existing:
        return existing
    tree = bpy.data.node_groups.new(name,'ShaderNodeTree')
    tree.interface.new_socket(name='Mineral wash',in_out='OUTPUT',socket_type='NodeSocketColor')
    g = Graph(tree)
    out = tree.nodes.new('NodeGroupOutput')
    world = g.node('NewGeometry').outputs['Position']
    local = g.node('TexCoord').outputs['Object']
    x,_,z = g.node('SeparateXYZ',{0:local}).outputs
    channels = g.noise(g.vmath('MULTIPLY',world,(2.2,2.2,.091)),1,5,.694,.169,'Water tracks')
    rain = g.noise(g.vmath('MULTIPLY',world,(.367,.367,.134)),1,4,.662,.21,'Leaking joints')
    flow = g.math('ADD',g.math('MULTIPLY',channels,.562),g.math('MULTIPLY',rain,.438))
    damp = g.remap(flow,.388,.68,.021,.967,'Patchy seepage')
    tint = (1.,1.,1.)

    def drip(sill, fall, intensity):
        # Streaks start below the actual moulding and fade independently.
        height = g.math('ADD',z,g.math('MULTIPLY',flow,fall))
        trace = g.remap(height,sill-.11,sill+fall*.63,0,intensity)
        return g.math('MULTIPLY',g.math('MULTIPLY',trace,damp),
                      g.remap(z,sill-.167,sill+.031,1,0))

    if portal:
        # Track positions are measured in gate-local coordinates. The same
        # material is used on the south gate, beyond the reach of the sluice.
        road = g.math('ABSOLUTE',g.math('SUBTRACT',g.math('ABSOLUTE',x),3.56))
        river_x = g.math('ABSOLUTE',g.math('ADD',x,-WATER_X))
        sluice = g.math('ABSOLUTE',g.math('SUBTRACT',river_x,4.25))
        track = g.remap(g.math('MINIMUM',road,sluice),.159,1.366,.935,0)
        corrosion = g.math('MULTIPLY',track,g.remap(flow,.338,.658,.249,1))
        tint = g.mul(tint,(.653,.396,.233),corrosion,name='Iron oxide beneath the runners')
        tint = g.mul(tint,(.308,.297,.231),drip(46.17,12.35,1.037),name='Winch drainage')
        tint = g.mul(tint,(.566,.618,.482),g.remap(z,17.661,20.73,.702,0),name='Splashback')
    else:
        recess = g.remap(g.math('ABSOLUTE',x),6.772,8.86,0,.933)
        joint = g.math('MULTIPLY',recess,g.remap(rain,.317,.687,.182,1.0))
        tint = g.mul(tint,(.486,.472,.396),joint,name='Sheltered arrises')
        tint = g.mul(tint,(.348,.337,.286),drip(22.63,7.876,.983),name='Dry joint')
        tint = g.mul(tint,(.341,.383,.236),drip(11.71,6.722,.926),name='Apron')
        # Break up the continuous specular strip on the battered face.
        lip = g.math('MULTIPLY',g.remap(z,11.23,12.01,0,1),g.remap(z,13.64,14.16,1,0))
        trail = g.math('MULTIPLY',lip,g.remap(flow,.28,.666,.16,.794))
        tint = g.mul(tint,(.581,.563,.494),trail,name='Wash across the batter')
        tint = g.mul(tint,(.328,.282,.227),drip(49.57,9.675,.769),name='Rust under the coping')
        splash = g.math('MULTIPLY',g.remap(z,.11,8.67,.891,0),joint)
        tint = g.mul(tint,(.42,.501,.291),splash,name='Damp heel')
    g.put(out.inputs[0],tint)
    g.arrange(out)
    mat = get('wall').copy()
    mat.name = name
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bs = next(node for node in nodes if node.type=='BSDF_PRINCIPLED')
    base = bs.inputs['Base Color'].links[0].from_socket
    wash = nodes.new('ShaderNodeGroup')
    wash.node_tree = tree
    wash.location = (bs.location.x-585,bs.location.y+262)
    mul = nodes.new('ShaderNodeMixRGB')
    mul.location = (bs.location.x-283,bs.location.y+127)
    mul.blend_type = 'MULTIPLY'
    mul.inputs[0].default_value = 1.
    links.new(base,mul.inputs[1])
    links.new(wash.outputs[0],mul.inputs[2])
    links.new(mul.outputs[0],bs.inputs['Base Color'])
    return mat


def curtain(b, length, seed, nearby, skin='wall'):
    """Slightly battered heel, pale sloping apron, dry joint, chalk coping."""
    rng = Random(seed)
    value = rng.uniform(.96, 1.05)
    offset = rng.uniform(-70,75)
    half = length/2
    # Vertical profile derived by comparing the sill and the main horizontal
    # construction joint with the centre pier of an undamaged bay.
    courses = [(-6.0, 6.02, .76), (.53, 6.02, .86), (1.05, 5.96, .96),
               (11.70, 5.70, 1.00), (13.82, 5.03, 1.037), (13.92, 4.99, 1.095),
               (22.6, 4.99, .90), (22.69, 4.91, .50), (22.78, 4.91, .81),
               (22.84, 5.00, 1.0), (49.53, 5.00, 1.0), (49.92, 4.62, 1.34)]
    for side in (-1,1):
        with b.transform(scale=(1,side,1)):
            for (z0,d0,_), (z1,d1,light) in zip(courses,courses[1:]):
                start = offset if side==1 else 16.5-offset
                pts = [(-half,-d0,z0),(half,-d0,z0),(half,-d1,z1),(-half,-d1,z1)]
                b.face(pts,skin,value*light,[(start+x,z) for x,y,z in pts])
    b.box((0,0,49.84),(length,9.24,.27),'stone',tint=1.1)
    if nearby:
        # The working deck has pitched stone slabs and misaligned mortar gaps.
        for j in range(6):
            y = (j-2.5)*1.54
            x = -half
            while x < half-.0001:
                width = rng.uniform(1.52,2.48)
                if half-x < width+.55:
                    width = half-x
                b.box((x+width/2,y,49.961),(width-.013,1.528,.078+rng.uniform(-.007,.007)),
                      'stone',bevel=.011,tint=rng.uniform(.86,1.22))
                x += width
    else:
        b.box((0,0,49.955),(length,9.23,.09),'stone',tint=.96)


def pier(b, seed, working=False, through=False):
    """Projecting retaining ribs with a flared foot and a slab across the crest."""
    rng = Random(seed)
    shade = rng.uniform(1.05,1.16)
    # Width, reach and height; the chamfers catch light even at district scale.
    profile = [(1.35,7.69,-6), (1.35,7.69,.75),(1.33,7.61,1.1),
               (1.16,6.48,11.64),(1.14,6.37,13.02),(1.13,6.20,16.1),
               (1.12,6.08,22.59),(1.12,6.065,22.68),(1.12,6.08,22.76),
               (1.12,6.08,50.96),(1.015,5.95,51.07)]
    for side in (-1,1):
        with b.transform(scale=(1,side,1)):
            def section(q):
                w, d, z = q
                return [(-w,-4.38,z),(-w,-d+.105,z),(-w+.105,-d,z),
                        (w-.105,-d,z),(w,-d+.105,z),(w,-4.38,z)]
            for i,(p,q) in enumerate(zip(profile,profile[1:])):
                low, high = section(p),section(q)
                for j in range(5):
                    pts=[low[j], low[j+1], high[j+1],high[j]]
                    b.face(pts,'wall',shade*(.76 if i==6 else 1))
            b.face(section(profile[-1]),'stone',1.39)
            b.face([section(profile[0])[5],section(profile[0])[0],
                    section(profile[-1])[0],section(profile[-1])[5]],'wall',shade)
            if working:
                b.box((0,-5.16,51.068),(2.19,1.72,.092),'sandstone',bevel=.041,tint=.93)
                for x in (-.84,.84):
                    b.box((x,-4.31,50.49),(.108,.17,.92),'iron',bevel=.014)
                    b.cyl((x,-4.22,50.76),(x,-4.1,50.76),.078,'iron',8)
            elif through:
                b.box((0,-5.16,51.068),(2.191,1.731,.093),'stone',tint=1.154)
    if working:
        for lane in (-3.89,-1.56,0,1.56,3.89):
            w=1.445 if lane==0 else (1.51 if abs(lane)<3 else 1.295)
            b.box((0,lane,49.913),(.672,w,.172),'stone',bevel=.017,tint=.905)
        b.box((0,0,49.754),(.711,9.486,.395),'stone',bevel=.043,tint=.897)
    elif through:
        b.box((0,0,49.87),(.655,9.271,.258),'stone',tint=.887)
    else:
        b.box((0,0,50.40),(2.225,9.4,1.015),'wall',bevel=.08,tint=shade)
        b.box((0,0,50.943),(2.12,9.05,.16),'stone',bevel=.064,tint=1.27)


def rails(b, length, seed, curved=False, simple=False, turn=None):
    rng = Random(seed)
    for lane in (-2.43,2.43):
        count=int(length/.68)
        for j in range(count):
            x = length*((j+.5)/count-.5)+rng.uniform(-.015,.015)
            if simple:
                b.box((x,lane,50.046),(.197,1.98,.118),'timber',tint=rng.uniform(.76,1.19))
                continue
            b.box((x,lane,50.046),(.197,1.98,.118),'timber',rot=rng.uniform(-.01,.01),
                  bevel=.009,tint=rng.uniform(.72,1.23))
            for y in (lane-.72,lane+.72):
                b.box((x,y,50.121),(.183,.263,.038),'iron',tint=.75)
                for dy in (-.10,.10):
                    b.cyl((x,y+dy,50.132),(x,y+dy,50.169),.03,'rust',6)
        for y in (lane-.72,lane+.72):
            run=length*(1-y/(30-ARC_Y)) if curved else length
            if simple:
                b.box((0,y,50.178),(run,.101,.156),'iron')
                b.box((0,y,50.276),(run,.118,.067),'steel',tint=.431)
                continue
            pieces=((-run*.5,run*.5),) if turn is None else ((-run*.5,turn[0]),(turn[1],run*.5))
            for a,c in pieces:
                mid=(a+c)*.5
                b.box((mid,y,50.138),(c-a,.165,.044),'iron')
                b.box((mid,y,50.201),(c-a,.052,.122),'rust',tint=.57)
                b.box((mid,y,50.276),(c-a,.10,.067),'steel',bevel=.012,tint=.48)
            for side in (-1,1):
                x = side*(run*.5-.215)
                for dy in (-.043,.043):
                    b.box((x,y+dy,50.21),(.424,.04,.084),'iron')


def continuation(name,col,radius,far,terrain,y0=0.,tint=(1.,1.,1.)):
    """Follow the parent ring from the detailed survey to the edge of terrain.
    Profiles share exactly the same end cuts, including crown and track levels.
    The first two kilometres of Maria are modelled on a straight tangent.
    """
    import numpy as np
    count=round((far-2000.)/20.)
    for sign in (-1,1):
        x=np.linspace(2000.,far,count+1)*sign
        u=x-sign*2000. if y0 else x
        y=y0+radius-np.sqrt(radius**2-u*u)
        heights=np.asarray(terrain(x,y),float)
        # Consolidate short outcrops into a broad, buildable change of grade.
        heights=np.convolve(np.pad(heights,(4,4),mode='edge'),
                            np.array([1,2,3,4,5,4,3,2,1])/25.,mode='valid')
        heights[:5]*=np.linspace(0.,1.,5)
        heights[0]=0.
        local=np.stack([terrain(x,y+d) for d in (-6.,0.,6.)])
        foot=np.minimum(heights-9,np.min(local,axis=0)-6.)
        b=Batch()
        # A closed shell mitred at each twenty metre pier. Radial normals
        # are shared by the adjoining half-sections, even at high curvature.
        for i in range(count+1):
            slope=float(u[i]/radius)
            nx,ny=-slope,(1.-slope*slope)**.5
            def p(d,h):
                return (float(x[i])+d*nx,float(y[i])+d*ny,float(heights[i])+h)
            down=float(foot[i]-heights[i])
            profile=[(-6.02,down),(-5.70,11.70),(-5.,13.92),(-5.,49.53),
                     (-4.62,50.),(4.62,50.),(5.,49.53),(5.,13.92),(5.70,11.70),(6.02,down)]
            row=[p(d,h) for d,h in profile]
            if i:
                for j in range(len(row)-1):
                    quad=[prev[j],row[j],row[j+1],prev[j+1]]
                    b.face(quad if sign>0 else quad[::-1],'wall' if j not in (3,4,5) else 'stone',
                           tint,[(20.*(i-1 if k in (0,3) else i),v[2]) for k,v in enumerate(quad)]
                           [::sign] if j not in (3,4,5) else None)
                for lane in (-3.15,-1.71,1.71,3.15):
                    b.beam(tie[lane],p(lane,.205+50),.109,.209,'iron')
                for s in (-1,1):
                    b.box(p(s*5.18,(51.04+down)*.5),(2.16,1.849,51.04-down),
                          'wall',rot=atan2(slope,ny),tint=tint)
                    b.box(p(s*6.012,(11.91+down)*.5),(2.35,1.554,11.91-down),
                          'wall',rot=atan2(slope,ny),tint=tint)
            tie={d:p(d,50.205) for d in (-3.15,-1.71,1.71,3.15)}
            prev=row
        b.face(row[::-1] if sign>0 else row,'wall',tint)
        b.finish(name+' • Distant flanks',col)


def major_wall():
    col = group(COLLECTION)
    skin = weathered_skin()
    # Build the salient as a sequence of tangent chords rather than stretching
    # the vertical masonry texture around a cylinder. Piers cover the mitres.
    mesh_cache={}
    def bay(x, y, angle, length, index, working=False, distant=False, no_pier=False):
        key = (round(length,4), index%4 if not distant else index%3, working,no_pier)
        if key not in mesh_cache:
            b=Batch()
            seed=key[1]+148
            curtain(b,length,seed,working,skin)
            rails(b,length,seed,y<30,simple=not working)
            if not no_pier:
                with b.transform((length/2,0,0)):
                    pier(b,seed,working,through=True)
            mesh_cache[key] = b.data('Fortification • tapered bay')
        name = 'Maria • main line' if y==235 else 'Shiganshina • enceinte'
        ob=instance(mesh_cache[key],name,col,(x,y,0),angle)
        ob.color=(1+sin(3.06*index)*.032,1+sin(3.06*index)*.032,1+sin(3.06*index)*.03,1)

    for index in range(-(ARC_COUNT//2),ARC_COUNT//2+1):
        if index==0:
            continue
        ang=index*ARC_STEP
        bay((30-ARC_Y)*sin(ang),30-(30-ARC_Y)*cos(ang),ang,
            ARC_LENGTH,index,abs(index)<=4,no_pier=index==-1)
    for sign in (-1,1):
        for index in range(10):
            bay(sign*320,30+(index+.5)*20.5,sign*pi/2,20.5,index)
    for side, start in ((-1,26.25),(1,9.25)):
        count=round((2000-start)/20)
        length=(2000-start)/count
        for index in range(count):
            x=side*(start+(index+.5)*length)
            bay(x,235,0,length,index,index<4,abs(x)>352,no_pier=(side<0 and index==0))
    b=Batch()
    with b.transform((-2000,235,0)):
        pier(b,30,through=True)
    for side in (-1,1):
        b.box((side*1999.91,235,21.782),(.15,10,55.643),'wall')
    b.finish('Maria • continuation piers',col)
    from valley import terrain
    continuation('Maria',col,480000.,5668.,terrain,235.)


def voussoirs(b, x, y, z, r, width, depth, count, material, rng, tint=1):
    """Independent tapered blocks of one moulding. Local facade faces -Y."""
    for i in range(count):
        start=(i+.016)*pi/count
        end=(i+.984)*pi/count
        crown=i==count//2 and count%2==1
        ro=r+width+rng.uniform(-.009,.009)+(.08*width if crown else 0)
        outline=[(x+rr*cos(a),z+rr*sin(a)) for a,rr in ((start,r),(start,ro),(end,ro),(end,r))]
        prism(b,outline,y-depth-rng.uniform(-.009,.015)-(.04 if crown else 0),y+.018,
              material,tint*rng.uniform(.80,1.19))


def arch_profile(cx, spring, radius, count):
    return [(cx+radius*cos(i*pi/count), spring+radius*sin(i*pi/count)) for i in range(count+1)]


def barrel(b, cx, spring, radius, y0, y1, height, material='vault'):
    """Cut the through arch out of each face and join them with a vault."""
    pairs = arch_profile(cx,spring,radius,48)
    for i,((x0,z0),(x1,z1)) in enumerate(zip(pairs,pairs[1:])):
        b.face([(x0,y0,z0),(x1,y0,z1),(x1,y1,z1),(x0,y1,z0)],material,.88,
               [(i*pi*radius/48,y0),((i+1)*pi*radius/48,y0),
                ((i+1)*pi*radius/48,y1),(i*pi*radius/48,y1)])
        for y in (y0,y1):
            pts=[(x1,y,z1),(x0,y,z0),(x0,y,height),(x1,y,height)]
            b.face(pts if y==y0 else pts[::-1],material)
    b.face([(cx-radius,y0,height),(cx+radius,y0,height),
            (cx+radius,y1,height),(cx-radius,y1,height)],material)


def arched_inset(b,x,y,z,w,h,rng,lit,plain=False):
    """Limewashed jambs and ogive-shaped iron slit in the small gatehouses."""
    r=w*.5
    spring=z+h-r
    shade='glow' if lit else 'black'
    prism(b,[(x-r,z),(x+r,z),*arch_profile(x,spring,r,12)],y-.046,y+.012,shade,.62 if lit else 1)
    edge=.085 if plain else .136
    voussoirs(b,x,y,spring,r,edge,.104,9,'sandstone',rng,.91)
    for s in (-1,1):
        b.box((x+s*(r+edge/2),y-.047,(spring+z)/2),(edge,.116,spring-z),
              'stone',bevel=.013,tint=1.06)
    b.box((x,y-.092,z-.056),(w+.39,.237,.125),'sandstone',bevel=.018)
    if not plain:
        b.box((x,y-.071,z+.5*h),(.076,.07,h),'iron')
        b.box((x,y-.073,spring),(w,.07,.06),'iron')
        for i in (-1,1):
            b.box((x+i*.22*w,y-.071,z+.466*h),(.035,.07,.93*h),'iron')


def arch_trim(b, x, y, z, radius, base, rng, old):
    """White alternating archivolts against a red sandstone gate surround."""
    for r, width, depth, count, stone, tone in (
        (radius-.065,.22,.40,29,'granite',1.28),
        (radius+.13,.69,.26,27,'sandstone',.98 if old else 1.04),
        (radius+.81,.16,.33,35,'stone',1.22),
        (radius+.965,.09,.41,35,'sandstone',1.16)):
        voussoirs(b,x,y,z,r,width,depth,count,stone,rng,tone)
        for side in (-1,1):
            n=max(1,round((z-base)/.695))
            for j in range(n):
                h=(z-base)/n
                b.box((x+side*(r+width/2),y-depth*.485,base+(j+.5)*h),
                      (width+.012,depth*1.06,h-.012),stone,
                      bevel=.012,tint=tone*rng.uniform(.86,1.1))
    for side in (-1,1):
        pos=x+side*(radius+.525)
        for level,width,depth,h in [(z-.41,1.19,.92,.26),(z-.22,1.26,1.04,.1),
                                      (z-.1,1.33,1.14,.136),(base+.4,1.46,.94,.8)]:
            b.box((pos,y-.08,level),(width,depth,h),'sandstone',bevel=.025,tint=.9)


def gate_core(b,left,right,portals,width,level,stone,tint=1.):
    """Two vaults with a deep intermediate chase, guide shoes and rope ducts."""
    skin=weathered_skin(True)
    gap=.545
    # Keep the central channel clear from the sill past the raised leaf.
    for side in (-1,1):
        a,c=sorted((side*width,side*gap))
        b.box(((left+right)/2,side*(5+gap)/2,(level+49.65)/2),
              (right-left,5-gap,49.65-level),skin)
        last=left
        for x,z,r,*_ in portals:
            b.box(((last+x-r)/2,(a+c)/2,(level-5.6)/2),(x-r-last,c-a,level+5.6),stone,tint=tint)
            barrel(b,x,z,r,a,c,level,stone)
            last=x+r
        b.box(((last+right)/2,(a+c)/2,(level-5.6)/2),(right-last,c-a,level+5.6),stone,tint=tint)
    def fill(a,c,lo,hi,mat=stone):
        b.box(((a+c)/2,0,(lo+hi)/2),(c-a,2*gap,hi-lo),mat,tint=tint)
    last=left
    for x,z,r,floor,*_ in portals:
        span=4.25 if floor<-1 else 3.56
        reach=r+.219
        fill(last,x-reach,-5.6,49.65)
        # Two slim cable chases carry the load past the hidden lintel.
        for a,c in ((-reach,-span-.171),(-span+.171,span-.171),(span+.171,reach)):
            fill(x+a,x+c,22.53,45.11,'granite')
        fill(x-reach,x+reach,46.49,49.65)
        b.cyl((x-r-.235,-.253,45.81),(x+r+.235,-.253,45.81),.133,'iron',18)
        for s in (-1,1):
            xx=x+s*span
            b.cyl((xx-.275,-.253,45.81),(xx+.275,-.253,45.81),.204,'timber',24)
            for k in (-1,1):
                end=xx+k*.278
                b.cyl((end-.04,-.253,45.81),(end+.04,-.253,45.81),.282,'iron',24)
            # Full depth runners sit clear of rivet heads, lips take side load.
            h=22.51-floor
            for k in (-1,1):
                b.box((x+s*(r-.034),k*.532,floor+h/2),(.352,.092,h),'iron',bevel=.017,tint=1.35)
            b.box((x+s*(r+.193),0,floor+h/2),(.066,1.08,h),'iron',bevel=.008)
        last=x+reach
    fill(last,right,-5.6,49.65)


def gate_leaf(b, x, radius, water, rng):
    """Vertically sliding oak and iron leaf, or the upstream river grille."""
    low=0.
    high=15.35 if water else 13.92
    span=4.25 if water else 3.56
    if not water:
        # Tongues between staves prevent pinholes through the closed gate.
        b.box((x,0,high/2),(radius*2-.041,.357,high-.014),'timber',tint=.497)
        n=25
        for i in range(n):
            dx=(2*(i+.5)/n-1)*radius
            b.box((x+dx,0,(high+low)/2),(2*radius/n-.009,.50,high-low),'timber',
                  bevel=.019,tint=rng.uniform(.75,1.19))
    for i in range(9):
        dx=x+radius*(i-4)*.25
        b.box((dx,0,(high+low)*.5),(.215,.617,high-low),'iron',bevel=.025,tint=rng.uniform(.75,1.33))
        if water:
            b.cyl((dx,0,low-.32),(dx,0,low),.004,'iron',4,r2=.167)
    for j in range(6):
        zz=low+.225+j*(high-low-.476)/5
        b.box((x,0,zz),(radius*2+.26,.76,.436),'iron',bevel=.025)
        for side in (-1,1):
            b.box((x,side*.381,zz),(radius*2+.02,.051,.215),'steel',bevel=.012,tint=.42)
            for i in range(17):
                xx=x+radius*(i-8)*.125
                b.cyl((xx,side*.395,zz),(xx,side*.451,zz),.069,
                      'iron' if i%2 else 'rust',8,r2=.051,tint=.8)
    for s in (-1,1):
        # Wear plates terminate inside the jamb pockets, behind the reveal.
        for zz in (.537,high*.5,high-.537):
            b.box((x+s*(radius+.094),0,zz),(.113,.948,.721),'iron',bevel=.011)
        xx=x+s*span
        b.box((xx,0,high-.109),(.49,.493,.318),'iron',bevel=.018)
        for k in (-1,1):
            b.box((xx+.144*k,0,high+.087),(.09,.214,.283),'iron',bevel=.025)
        b.cyl((xx-.247,0,high+.133),(xx+.247,0,high+.133),.069,'brass',10)
        b.cyl((xx,0,high+.141),(xx,0,high+.47),.082,'iron',10,r2=.058)
    return high


def install_gate(label,col,y,angle,x,radius,open_,water,rng):
    """Native location limits and two shortening ropes, no script callbacks."""
    lower,upper=(-3.71,5.35) if water else (-.042,7.84)
    span=4.25 if water else 3.56
    b=Batch()
    height=gate_leaf(b,x,radius,water,rng)
    door=b.finish(label+' • sliding leaf',col,(0,y,upper if open_ else lower),angle)
    door.lock_location=(True,True,False)
    door.lock_rotation=door.lock_scale=(True,True,True)
    stop=door.constraints.new('LIMIT_LOCATION')
    stop.use_min_z=stop.use_max_z=True
    stop.min_z,stop.max_z=lower,upper
    stop.name='Sill and head stops'
    b=Batch()
    for side in (-1,1):
        xx=x+side*span
        b.cyl((xx,0,0),(xx,0,-1),.049,'rope',12)
    fall=b.finish(label+' • lifting ropes',col,(0,y,45.81),angle)
    moving_fall(fall,door,height+.357,lower,upper)
    return door


def moving_fall(fall,door,height,lower,upper):
    """The unit ropes hang from their upper eyes, measured in world metres."""
    motion=fall.constraints.new('TRANSFORM')
    motion.name='Take up as load rises'
    motion.target=door
    motion.map_from='LOCATION'
    motion.map_to='SCALE'
    motion.from_min_z,motion.from_max_z=lower,upper
    motion.to_min_x_scale=motion.to_max_x_scale=motion.to_min_y_scale=motion.to_max_y_scale=1.
    motion.to_min_z_scale=fall.location.z-height-lower
    motion.to_max_z_scale=fall.location.z-height-upper


def lantern(b,x,y,z):
    b.box((x,y,z+.47),(.123,.10,.46),'iron',bevel=.012)
    b.beam((x,y,z+.65),(x,y-.662,z+.65),.062,.072,'iron')
    b.beam((x,y,z+.3),(x,y-.418,z+.65),.056,.056,'iron')
    b.cyl((x,y-.6,z+.65),(x,y-.6,z+.316),.018,'iron',8)
    b.cyl((x,y-.6,z-.235),(x,y-.6,z+.22),.126,'light',6,r2=.196,tint=.35)
    for i in range(6):
        angle=pi/3*i
        b.cyl((x+.126*cos(angle),y-.6+.126*sin(angle),z-.247),
              (x+.196*cos(angle),y-.6+.196*sin(angle),z+.236),.019,'iron',5)
    b.cyl((x,y-.6,z+.225),(x,y-.6,z+.386),.241,'iron',6,r2=.054)
    b.cyl((x,y-.6,z-.296),(x,y-.6,z-.213),.09,'iron',6,r2=.166)


def gallery(b,x,y,width,center,h,rng):
    for dz,deep,w,thick in ((-.18,.215,0,.16),(-.086,.355,.21,.11),
                            (.042,.438,.32,.155),(.153,.54,.45,.09)):
        b.box((x,y-.4*deep,center+dz),(width+w,1.13*deep,thick),'sandstone',
              bevel=.028,tint=.94+rng.uniform(-.09,.09))
    count=round(width/.415)
    for i in range(count):
        b.box((x+width*((i+.5)/count-.5),y-.094,center-.285),(.24,.356,.26),
              'stone',bevel=.016,tint=rng.uniform(.84,1.28))
    holes=round(width/1.12)
    for i in range(holes):
        arched_inset(b,x+width*((i+.5)/holes-.5),y,center+.58,.415,h,rng,False,True)


def banner(b,x,y,top,length,width,rng):
    """Wind-rippled regimental colours with a sewn-on shield and two roses."""
    b.beam((x-width*.64,y,top),(x+width*.64,y,top),.084,.084,'timber',bevel=.01)
    for side in (-1,1):
        b.ball((x+side*width*.64,y,top),.086,'brass',8,5)
        b.beam((x+side*width*.576,y,top),(x+side*width*.576,y+.83,top+.28),.079,.09,'iron')
    phase=rng.uniform(0,pi*2)
    def at(u,v):
        q=u*2-1
        drop = length*v+.67*(1-abs(q))*v**6
        return (x+width*.5*q+.694*v*v+.15*v*sin(4*v+phase),
                y-.065-.33*v-.076*cos(u*8*pi+.8*v)*(.25+.7*v)-
                    .19*v*sin(7*u+v*4+phase)-.29*v*sin(13*v+phase),
                top-drop+.066*v*cos(5*u+phase+3*v))
    m,n=26,52
    for j in range(n):
        for i in range(m):
            border = i in (0,m-1) or j in (n-3,n-1)
            bar = j in (3,5,41) and i not in (1,m-2)
            mat = 'canvas' if border or bar else 'green'
            tint = (1,.845,.49) if border or bar else (.75,.94,.89) if mat=='green' else 1
            pts=[at(ii/m,jj/n) for ii,jj in ((i,j),(i,j+1),(i+1,j+1),(i+1,j))]
            b.face(pts,mat,tint,[(width*(ii/m),length*(jj/n)) for ii,jj in (
                         (i,j),(i,j+1),(i+1,j+1),(i+1,j))])
    def embroidery(u,v,layer):
        xx,yy,zz=at(u,v)
        return xx,yy-.016-.011*layer,zz
    for j in range(22):
        for i in range(20):
            def corner(i,j):
                width=.34 if j<15 else .34*(1-.975*(j-15)/7)
                return embroidery(.5+width*((i-10)/10),.244+.009*j,1)
            poly=[corner(i,j),corner(i,j+1),corner(i+1,j+1),corner(i+1,j)]
            outline=(i in (0,19) or j in (0,21))
            b.face(poly,'canvas',(.87,.657,.282) if outline else (.874,.947,.948))
    for s in (-1,1):
        for j in range(13):
            v=.307+.0074*j
            u=.5+s*(.147-j*.016)
            b.face([embroidery(u-.012,v,2),embroidery(u-s*.016-.012,v+.0074,2),
                    embroidery(u-s*.016+.012,v+.0074,2),embroidery(u+.012,v,2)],'green',.54)
        for layer in range(3):
            lobes=7
            r=.147*(1-layer*.33)
            u=.5+s*.147
            v=.302
            for j in range(42):
                def petal(k):
                    a=2*pi*k/42
                    rr=r*(.806+.192*cos(a*lobes+layer*1.81))
                    return embroidery(u+rr*cos(a),v+.279*rr*sin(a),3+layer)
                b.face([embroidery(u,v,3+layer),petal(j),petal(j+1)],'red',
                       (1.11+layer*.745,.59+layer*.31,.61+layer*.34))
    for i in range(6):
        x1=x+width*(i/5-.5)
        b.box((x1,y-.017,top-.12),(.073,.126,.384),'leather',bevel=.012)
        b.cyl((x1,y-.09,top-.22),(x1,y-.11,top-.22),.023,'brass',6)


def cabin_roof(b,width,depth,eaves,rise):
    """Gabled watch lodge with individually capped ridge, exposed rafters."""
    span=width*.5+.337
    bottom=eaves-.03
    ridge=eaves+rise
    half=depth*.5+.365
    rafter_len=hypot(span,rise)
    for side in (-1,1):
        with b.transform(scale=(side,1,1)):
            p=[(span,-half,bottom),(span,half,bottom),(0,half,ridge),(0,-half,ridge)]
            b.face(p,'tile',.82,[(0,0),(2*half,0),(2*half,rafter_len),(0,rafter_len)])
            b.face([(x,y,z-.067) for x,y,z in p[::-1]],'timber',.86)
            b.box((span,0,bottom-.071),(.167,2*half+.17,.195),'wood',bevel=.024)
            b.box((span+.087,0,bottom-.031),(.022,2*half+.17,.128),'copper')
            for j in range(round(2*half/.71)+1):
                y=half*(2*j/round(2*half/.71)-1)
                b.beam((span+.04,y,bottom-.101),(0,y,ridge-.1),.151,.19,'timber',bevel=.016)
    prism(b,[(-width*.5,eaves-.04),(width*.5,eaves-.04),(0,ridge-.123)],
              -depth*.5,depth*.5,'lime',.91)
    n=round(2*half/.365)
    for j in range(n):
        ya=half*(2*j/n-1)
        yb=half*(2*(j+1)/n-1)
        b.cyl((0,ya-.04,ridge),(0,yb,ridge),.133,'clay',8,r2=.111,tint=.78+.08*sin(j))


def garrison(b,x,rng):
    """Local attached guardhouse and inspection lockup on the town side."""
    w,d=6.55,6.26
    with b.transform((x,-9.95,0)):
        b.box((0,0,2.08),(w,d,5.16),'vault',bevel=.026,tint=(1.14,.95,.82))
        b.box((0,0,.318),(w+.27,d+.27,.734),'granite',bevel=.047,tint=.83)
        b.box((0,0,.707),(w+.37,d+.37,.154),'stone',bevel=.033)
        b.box((0,0,4.528),(w+.52,d+.52,.292),'sandstone',bevel=.046)
        b.box((0,0,6.166),(w+.25,d+.21,3.04),'lime',bevel=.024,tint=.94)
        for z in (4.83,5.33,7.362,7.65):
            b.box((0,0,z),(w+.45,d+.45,.161),'timber',bevel=.012)
        for s in (-1,1):
            for i in range(9):
                y=-d/2
                b.box((s*(w/2-.182),y+.095,.967+i*.405),
                      (.56 if i%2 else .69,.38,.396),'stone',bevel=.02,tint=rng.uniform(.85,1.13))
            for q in range(3):
                arched_inset(b,s*(1.41+q*.62),-d*.5-.011,2.11,.365,1.31,rng,False,True)
                b.box((s*(1.41+q*.62),-d*.5-.059,2.67),(.049,.047,1.159),'iron')
                b.box((s*(1.41+q*.62),-d*.5-.058,2.69),(.38,.047,.061),'iron')
        arched_inset(b,0,-d*.5-.166,.274,1.87,3.29,rng,False,True)
        # Recessed vertical boards stop at the intrados and expose the arch over them.
        for i in range(10):
            xx=1.71*((i+.5)/10-.5)
            h=2.32+sqrt(.87**2-xx**2)
            b.box((xx,-d/2-.224,.23+h*.5),(.165,.089,h),'timber',bevel=.012,
                  tint=rng.uniform(.74,1.22))
        for side in (-1,1):
            b.box((side*.916,-d/2-.206,.74),(.13,.244,1.11),'sandstone',bevel=.016)
            for j in (0,1,2):
                b.box((side*.453,-d/2-.286,.76+.91*j),(.853,.079,.104),'iron',bevel=.014)
                for k in range(4):
                    b.cyl((side*(.175+k*.193),-d/2-.314,.76+.91*j),
                          (side*(.175+k*.193),-d/2-.347,.76+.91*j),.023,'steel',8,tint=.32)
            b.box((.139*side,-d/2-.286,1.41),(.111,.077,.325),'iron',bevel=.013)
            b.ball((.139*side,-d/2-.376,1.493),.043,'brass',8,4)
            b.rope([(.139*side+.071*cos(i*pi/9),-d/2-.386,1.428+.071*sin(i*pi/9))
                    for i in range(19)],.012,'iron',6,tint=1.8)
        for i in range(2):
            b.box((0,-d*.5-.31*i-.27,.243-i*.146),(2.46+.24*i,.623,.226),
                  'stone',bevel=.041,tint=.88)
        lantern(b,-1.142,-d/2-.014,3.501)
        for face_width,offset,angle in ((w,-d/2-.15,0),(d,-w/2-.15,pi/2),(d,-w/2-.15,-pi/2)):
            with b.transform(rot=angle):
                for i in range(5):
                    xx=(i-2)*(face_width*.25+.026)
                    b.box((xx,offset,6.22),(.17,.19,2.82),'timber',bevel=.012)
                    if i==4:
                        continue
                    xx+=face_width/8
                    arched_inset(b,xx,offset+.025,5.57,.682,1.412,rng,rng.random()<.1)
                    if angle:
                        arched_inset(b,xx,offset+.15,2.04,.39,1.31,rng,False,True)
                    b.beam((xx-.62,offset,5.32),(xx+.62,offset,4.81),.104,.13,'wood')
                    b.beam((xx+.62,offset-.022,5.32),(xx-.62,offset-.022,4.81),.104,.13,'wood')
        cabin_roof(b,w+.41,d+.41,7.815,2.935)
        b.box((0,-d/2-.222,9.12),(.162,.154,2.82),'timber',bevel=.01)
        for s in (-1,1):
            b.beam((s*2.2,-d/2-.222,7.73),(0,-d/2-.222,9.723),.127,.142,'wood')
        with b.transform((rng.choice((-1.64,1.64)),rng.uniform(-1.48,1.32),rng.uniform(-.38,.26))):
            b.box((0,0,9.742),(.79,.93,4.31),'brick')
            b.box((0,0,11.854),(.938,1.074,.207),'stone',bevel=.025)
            b.box((0,0,11.962),(.539,.74,.042),'black')


def lifting_gear(b,x,rng,water=False):
    """Tall narrow winch head over the gate and paired iron lifting guides."""
    span=4.25 if water else 3.56
    for s in (-1,1):
        xx=x+s*span
        b.box((xx,-5.254,32.262),(.488,.514,29.72),'granite',bevel=.077,tint=.81)
        for i in (-1,1):
            b.box((xx+i*.214,-5.596,32.24),(.128,.28,29.596),'iron',bevel=.021,tint=1.22)
        b.box((xx,-5.492,32.24),(.218,.202,29.592),'steel',bevel=.014,tint=.45)
        for j in range(13):
            zz=18.21+j*2.34
            b.box((xx,-5.519,zz),(.923,.537,.16),'iron',bevel=.015)
            for q in (-1,1):
                b.cyl((xx+q*.331,-5.784,zz),(xx+q*.331,-5.861,zz),.065,'rust',7)
        # The visible lowering cables are hung from the fixed upper wheels.
        for xx1 in (xx-.34,xx+.34):
            b.cyl((xx1,-5.873,17.12),(xx1,-5.873,47.76),.041,'steel',8,tint=.49)
    w=span*2+2.97
    b.box((x,-5.892,47.835),(w,2.146,3.616),'vault',bevel=.036,tint=(1.32,1.1,.92))
    for z,d,thk in ((46.14,2.763,.326),(46.39,2.526,.12),(49.39,2.52,.149),
                    (49.606,2.668,.236),(49.81,2.853,.17)):
        b.box((x,-5.901,z),(w+d*.2,d,thk),'stone',bevel=.033,tint=1.15)
    for j in range(8):
        xx=x+w*((j+.5)/8-.5)
        b.beam((xx,-4.92,44.01),(xx,-7.067,46.111),.278,.311,'timber',bevel=.018)
        b.box((xx,-6.066,45.92),(.36,2.49,.27),'timber',bevel=.018)
    lit_window=rng.randrange(1,4)
    for j in range(5):
        xx=x+(j-2)*1.49
        arched_inset(b,xx,-6.976,47.04,.65,1.563,rng,j==lit_window)
    for s in (-1,1):
        b.cyl((x+s*span,-5.92,45.92),(x+s*span,-6.624,45.92),.402,'iron',16)
        b.cyl((x+s*span,-6.62,45.92),(x+s*span,-6.76,45.92),.111,'brass',8)
    # Trapdoor and copper drainage on the winch head.
    for i in range(10):
        xx=x+(w+.61)*((i+.5)/10-.5)
        b.box((xx,-5.853,49.904),((w+.61)/10-.01,2.924,.159),'stone',
              bevel=.022,tint=rng.uniform(.77,1.16))
    b.box((x-1.316,-5.859,49.991),(1.507,1.596,.137),'timber',bevel=.024)
    for i in range(8):
        b.box((x-1.316+(i-3.5)*.182,-5.858,50.078),(.178,1.488,.052),
              'wood',bevel=.009,tint=rng.uniform(.66,1.11))
    for s in (-1,1):
        b.box((x-1.306,-5.858+s*.412,50.115),(1.501,.116,.049),'iron',bevel=.01)
        for j in range(4):
            b.cyl((x-1.306+(j-1.5)*.43,-5.858+s*.412,50.13),
                  (x-1.306+(j-1.5)*.43,-5.858+s*.412,50.157),.022,'rust',6)
    for side in (-1,1):
        c=x+side*(w/2-.12)
        b.box((c,-5.996,49.965),(.333,2.547,.115),'copper',bevel=.013)
        b.cyl((c,-7.366,49.911),(c,-7.366,47.88),.071,'copper',10)
        b.cyl((c,-7.379,47.91),(c,-7.587,47.689),.073,'copper',10)
        b.cyl((c,-7.191,49.962),(c,-7.374,49.916),.075,'copper',10)
        for h in (48.315,49.458):
            b.box((c,-7.151,h),(.057,.53,.067),'iron',bevel=.011)


def town_gate(north):
    """Road and upstream river portal on Maria; single expedition gate south."""
    rng=Random(419 if north else 1023)
    label='Inland gate' if north else 'Expedition gate'
    y0=235 if north else ARC_Y
    left=-26.25 if north else -ARC_LENGTH/2
    right=9.25 if north else ARC_LENGTH/2
    center=(left+right)/2
    length=right-left
    portals=[(0,8.73,4.68,-.125,False)]
    if north:
        portals.insert(0,(WATER_X,4.6,5.57,-4.9,True))
    stone='vault'
    level=17.65
    width=9.18
    b=Batch()
    gate_core(b,left,right,portals,width,level,stone,(1.22,.938,.796))
    b.box((center,0,49.729),(length,9.8,.534),'stone',bevel=.158,tint=1.35)
    with b.transform((center,0,0)):
        rails(b,length,21,not north)
    for cx in [left,right]+([-8.27] if north else []):
        with b.transform((cx,0,0)):
            pier(b,24,True)
    b.finish(label+' • voussoir vaults and masonry',COLLECTION,(0,y0,0))
    for cx,spring,r,floor,water in portals:
        b=Batch()
        name=('Sluice' if water else 'Hub gate') if north else 'Expedition gate'
        install_gate(name,COLLECTION,y0,0,cx,r,north,water,rng)
        for side in (1,-1):
            inside=side==1 if north else side==-1
            with b.transform(scale=(1,side,1)):
                arch_trim(b,cx,-width,spring,r,floor,rng,not north)
                # Secondary transverse arch, bands disappear into their jambs.
                for y in (-5.438,-1.236):
                    voussoirs(b,cx,y,spring,r-.134,.206,.416,27,'stone',rng,.841)
                    for s in (-1,1):
                        n=round((spring-floor)/.681)
                        h=(spring-floor)/n
                        for j in range(n):
                            b.box((cx+s*(r-.033),y-.209,floor+(j+.5)*h),
                                  (.211,.422,h-.011),'stone',bevel=.021,
                                  tint=rng.uniform(.671,1.047))
                        b.box((cx+s*(r-.053),y-.209,spring-.106),(.326,.59,.204),
                              'stone',bevel=.024,tint=1.14)
                for xx in (cx-r+.025,cx+r-.025):
                    for yy in (-6.665,-2.686):
                        with b.transform((xx,yy,0),pi*.5 if xx<cx else -pi*.5):
                            lantern(b,0,0,3.947)
                if inside:
                    lifting_gear(b,cx,rng,water)
                    for s in (-1,1):
                        if water and s==1: continue
                        banner(b,cx+s*(r+2.196),-10.05,14.391,8.8,1.784,rng)
                else:
                    for s in (-1,1):
                        if water and s==1: continue
                        for j in range(3):
                            arched_inset(b,cx+s*(r+2.173),-width,3.35+j*4,.45,1.484,rng,False,True)
                for s in (-1,1):
                    if water and s==1: continue
                    lantern(b,cx+s*(r+1.365),-width-.04,3.256)
        b.finish(label+(' • river sluice' if water else ' • oak gate and iron guides'),
                 COLLECTION,(0,y0,0))
    for side in (1,-1):
        inner=side==1 if north else side==-1
        b=Batch()
        with b.transform(scale=(1,side,1)):
            gallery(b,center,-width,length,15.021,1.11,rng)
            for j in range(2):
                b.box((center,-width-.16*j,17.493+j*.19),
                      (length+.28*j,.461+.283*j,.155),'sandstone',bevel=.028,tint=1.075)
            for x in (left+.61,right-.61):
                for j in range(24):
                    b.box((x,-width+.02,.355+j*.718),(1.17 if j%2 else 1.439,.471,.698),
                          'stone',bevel=.028,tint=rng.uniform(.793,1.123))
            if inner:
                for x in (left-3.431,right+3.431):
                    garrison(b,x,rng)
            else:
                # Exterior wall-head and weather sheds. Keep the prairie facade
                # free of domestic timber and ornament.
                for x in (left+.961,right-.961):
                    b.box((x,-width-.326,8.432),(1.975,1.036,18.364),'vault',
                          bevel=.062,tint=(1.072,.885,.759))
                    for j in range(4):
                        z=2.04+4.484*j
                        b.box((x,-width-.583,z-.336),(2.212,.936,.304),'stone',
                              bevel=.038,tint=.937)
                        b.box((x,-width-.623,z-.093),(2.281,.986,.164),'sandstone',
                              bevel=.028,tint=.897)
                        for s in (-1,1):
                            arched_inset(b,x+s*.391,-width-.864,z+.703,.281,1.14,rng,False,True)
                    b.box((x,-width-.452,17.693),(2.316,1.322,.259),'sandstone',bevel=.041,tint=.929)
                    b.box((x,-width-.345,.354),(2.472,1.32,1.785),'granite',bevel=.046,tint=1.107)
                    b.box((x,-width-.412,1.252),(2.675,1.473,.207),'stone',bevel=.044,tint=.904)
                if not north:
                    outer_head(b,rng)
        b.finish(label+(' • town watch' if inner else ' • outer gallery'),COLLECTION,(0,y0,0))


def outer_head(b,rng):
    """Slots for layered oak doors on the expedition face."""
    b.box((0,-5.346,33.472),(12.3,.826,31.551),'vault',tint=(.727,.668,.598))
    b.box((0,-5.77,28.15),(9.128,.29,20.761),'timber',bevel=.04,tint=.834)
    for s in (-1,1):
        x=s*5.231
        b.box((x,-5.747,33.232),(1.406,1.675,31.6),'vault',bevel=.064,tint=(1.14,.971,.82))
        b.box((s*4.46,-6.471,28.411),(.377,.43,21.622),'iron',bevel=.046)
        for j in range(5):
            z=18.31+4.662*j
            b.box((x,-5.943,z),(1.793,1.813,.522),'stone',bevel=.067)
            b.box((x,-5.938,z+.372),(1.744,1.835,.185),'sandstone',bevel=.021)
            for k in (0,1):
                arched_inset(b,x,-6.589,z+1.217+k*1.48,.261,.847,rng,False,True)
    # Diagonal timber lattice of the exterior counterweight bay, with
    # cable guards in the main sill. The diamond pitch follows the arch.
    bottom,top=17.83,38.61
    for i in range(14):
        xx=(i-6.5)*.624
        b.box((xx,-5.97,(bottom+top)/2),(.616,.156,top-bottom),'timber',
              bevel=.017,tint=rng.uniform(.586,.86))
    for s in (-1,1):
        for j in range(-1,12):
            dz=j*2.196
            a=max(-4.343,-dz)
            q=min(4.343,top-bottom-dz)
            if a>=q: continue
            y=-6.236-.084*s
            b.beam((s*a,y,bottom+dz+a),(s*q,y,bottom+dz+q),.172,.212,'iron',bevel=.024,tint=1.46)
    for i in range(5):
        z=17.839+i*5.184
        b.box((0,-6.44,z),(9.427,.258,.329),'iron',bevel=.043,tint=1.292)
        for j in range(13):
            xx=(j-6)*.686
            b.cyl((xx,-6.57,z),(xx,-6.631,z),.063,'steel',7,tint=.51)
    b.box((0,-6.074,43.685),(10.763,1.381,9.994),'wall',bevel=.072,tint=.886)
    for z in (38.82,44.459,48.551):
        b.box((0,-6.168,z),(12.298,1.902,.437),'stone',bevel=.069,tint=1.083)
        b.box((0,-6.27,z+.295),(12.458,1.977,.157),'sandstone',bevel=.041)
    for i in range(7):
        arched_inset(b,(i-3)*1.454,-6.791,45.61,.614,1.938,rng,False)
    for j in range(14):
        b.beam(((j-6.5)*.786,-6.589,43.142),((j-6.5)*.786,-7.093,44.31),
               .23,.247,'timber',bevel=.014)


def annulus(b, ctr, radius, inner, thickness, mat, tint=1, n=28, rot=0):
    """Pressed wheel or bearing with the spindle along X."""
    with b.transform(ctr,rot):
        for s in (-1,1):
            xx=s*thickness/2
            for i in range(n):
                a, c=2*pi*i/n,2*pi*(i+1)/n
                pts=[(xx,r*cos(q),r*sin(q)) for r,q in (
                    (inner,a),(radius,a),(radius,c),(inner,c))]
                b.face(pts if s>0 else pts[::-1],mat,tint)
        for j,r in enumerate((inner,radius)):
            pts=[(x,r*cos(i*pi*2/n),r*sin(i*pi*2/n)) for x in (-thickness/2,thickness/2) for i in range(n)]
            faces=[(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)]
            b.mesh(pts,[f if j==0 else f[::-1] for f in faces],mat,tint,smooth=True)


def lathe_y(b,profile,mat,tint,n=32):
    """Turned, ringed metal with per-vertex runout normals."""
    pts=[(r*cos(2*pi*i/n),y,r*sin(2*pi*i/n)) for y,r in profile for i in range(n)]
    faces=[]
    for j in range(len(profile)-1):
        for i in range(n):
            u,v=j*n+i,j*n+(i+1)%n
            faces.append((u,u+n,v+n,v))
    b.mesh(pts,faces,mat,tint,smooth=True)


def browned_steel():
    """Oiled black steel with uneven handling wear and pockets of oxidation."""
    import bpy
    from materials import Graph
    name='Maria • oiled cast iron'
    if bpy.data.materials.get(name):
        return bpy.data.materials[name]
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(.095,.092,.081,1)
    mat.use_nodes=True
    g=Graph(mat.node_tree)
    coord=g.node('TexCoord').outputs['Object']
    p=g.vmath('MULTIPLY',coord,(12.5,2.4,13.5))
    flakes=g.noise(p,1.73,5,.722,.42,'Water streaks')
    pores=g.noise(coord,73,4,.77,.174,'Cooled casting')
    rough=g.noise(coord,229,2,.661,.21,'Grain')
    corrosion=g.remap(g.math('ADD',flakes,g.math('MULTIPLY',pores,.46)),.817,.962,0,.86)
    steel=g.mix((.041,.044,.047),(.176,.177,.173),g.remap(pores,.282,.709))
    oxide=g.mix((.122,.061,.029),(.294,.083,.029),g.remap(rough,.282,.709))
    color=g.mix(steel,oxide,corrosion)
    normal=g.bump(rough,.00041,.38)
    normal=g.bump(pores,.00096,.43,normal)
    normal=g.bump(corrosion,.0016,.33,normal)
    polish=g.mix(g.remap(pores,.278,.74,.284,.527),.721,corrosion)
    bs=g.node('BsdfPrincipled',{'Base Color':color,'Normal':normal,'Roughness':polish,
                                 'Metallic':g.remap(corrosion,0,.844,.854,.223),
                                 'Coat Weight':.101,'Coat Roughness':.274})
    out=g.node('OutputMaterial',{'Surface':bs.outputs[0]})
    g.arrange(out)
    return mat


def rope_loop(b,side):
    """Three hemp strands, laid around each other along a slack handle."""
    from mathutils import Vector
    base=Vector((side*.397,.667,1.103))
    def centre(t):
        return base+Vector((side*(.118*sin(pi*t)+.214*t),.326*sin(pi*t)+.086*t,
                              -.197*t-.056*sin(pi*t)))
    n=102
    for strand in range(3):
        pts=[]
        for i in range(n+1):
            t=i/n
            p=centre(t)
            tangent=(centre(t+.001)-centre(t-.001)).normalized()
            u=tangent.cross(Vector((.43,0,1))).normalized()
            v=tangent.cross(u).normalized()
            a=6*tau*t+strand*tau/3
            pts.append(p+.0128*(u*cos(a)+v*sin(a)))
        b.rope(pts,.013,'rope',6,tint=.627+strand*.077)
    for x,y,z in (centre(0),centre(1)):
        b.ball((x,y-.011,z),(.05,.057,.048),'iron',9,5)


def carriage_detail(b,metal):
    """Cast rosettes, cotter pins, riveted saddles and bronze washers."""
    # Annular seam and fine wear line along the turntable.
    for z,r,h,tint in ((.909,.944,.012,.68),(.943,.939,.009,1.083),
                       (.972,.899,.022,.472),(1.009,.895,.009,.67)):
        annulus(b,(0,0,z),r,r-.019,h,'steel',tint,64,(0,pi/2,0))
    for j in range(16):
        a=j*pi/8
        x,y=.773*cos(a),.773*sin(a)
        b.cyl((x,y,1.018),(x,y,1.029),.052,'steel',16,tint=.412)
        b.cyl((x,y,1.035),(x,y,1.049),.039,metal,8,r2=.03)
        b.cyl((x,y,1.049),(x,y,1.058),.018,'iron',7)
    for sign in (-1,1):
        with b.transform(scale=(sign,1,1)):
            for j in range(6):
                y=j*.38-.95
                b.cyl((1.201,y,.932),(1.201,y,.947),.051,metal,14)
                b.cyl((1.201,y,.966),(1.201,y,.978),.036,'steel',6,r2=.031,tint=.326)
                b.cyl((1.201,y,.977),(1.201,y,.985),.018,'rust',8)
            # Angle cleats continue well into each timber brace.
            for s in (-1,1):
                with b.transform(scale=(1,s,1)):
                    b.beam((.396,.534,1.155),(.396,.084,1.62),.018,.125,metal,bevel=.006)
                    for i in range(4):
                        z=1.188+i*.115
                        y=.501-.107*i
                        b.cyl((.386,y,z),(.424,y,z),.024,'steel',7,r2=.019,tint=.421)
                    b.box((.412,.492,1.109),(.021,.176,.167),'iron',bevel=.006)
                    b.cyl((.414,.492,1.105),(.443,.492,1.105),.028,'rust',7,r2=.023)
                    b.box((.344,.184,1.671),(.154,.031,.245),metal,bevel=.01)
                    b.cyl((.347,.181,1.689),(.347,.223,1.689),.031,'brass',6,tint=.407)
                    b.box((.304,.032,1.784),(.24,.446,.064),'iron',bevel=.016)
                    b.cyl((.304,.186,1.801),(.304,.186,1.842),.044,'steel',6,r2=.038,tint=.447)
            annulus(b,(.459,0,1.678),.146,.109,.048,'steel',.372)
            b.cyl((.513,0,1.678),(.541,0,1.678),.069,metal,24,r2=.056)
            b.cyl((.539,0,1.678),(.563,0,1.678),.036,'brass',7,tint=.518)
            b.cyl((.521,-.013,1.763),(.521,.013,1.588),.013,'iron',7)
            for i in range(8):
                a=i*pi/4
                b.cyl((.481,.129*cos(a),1.678+.129*sin(a)),
                      (.496,.129*cos(a),1.678+.129*sin(a)),.01,'rust',6)
            # A slotted side handle and an old armoury inventory tablet.
            b.box((1.265,.209,.867),(.018,.333,.075),'brass',bevel=.006,tint=.466)
            for y in (.079,.339):
                b.cyl((1.271,y,.863),(1.283,y,.863),.01,'iron',7)
            for y in (.129,.17,.189,.204,.251,.277):
                b.box((1.275,y,.869),(.003,.008,.036),'iron')
    for i in range(8):
        a=i*pi/4
        y=.463+.234*cos(a)
        z=1.283+.234*sin(a)
        b.cyl((.558,y,z),(.577,y,z),.012,'brass',6,tint=.673)
    b.cyl((.519,.463,1.283),(.583,.463,1.283),.055,'iron',14)
    b.cyl((.579,.463,1.283),(.598,.463,1.283),.044,'brass',7,r2=.033,tint=.612)
    b.cyl((.599,.463,1.512),(.744,.463,1.512),.037,'oak',13,r2=.032,tint=.492)
    b.cyl((.739,.463,1.512),(.748,.463,1.512),.037,'brass',14,tint=.581)


def cannon():
    """Rail mounted garrison prop with flanged wheels and turned muzzle."""
    b=Batch()
    metal=browned_steel()
    for side in (-1,1):
        for x in (-.885,.885):
            y=.72*side
            with b.transform((x,y,.5415),pi/2):
                b.cyl((-.172,0,0),(.171,0,0),.146,'iron',20)
                b.cyl((-.188,0,0),(.188,0,0),.072,'steel',8,tint=.53)
                for i in range(8):
                    a=i*pi/4
                    b.beam((0,.107*cos(a),.107*sin(a)),(0,.234*cos(a),.234*sin(a)),.045,.079,'iron')
                annulus(b,(0,0,0),.232,.197,.119,'steel',.45)
                annulus(b,(-side*.079,0,0),.261,.194,.033,'iron')
            b.cyl((x,y,.5415),(x,0,.5415),.063,'iron',12)
        b.box((0,side*.546,.675),(2.489,.174,.263),'timber',bevel=.021)
        for xx in (-1.094,-.885,0,.885,1.094):
            b.box((xx,side*.546,.66),(.122,.196,.309),'iron',bevel=.008)
            b.cyl((xx,side*.614,.653),(xx,side*.681,.653),.043,'rust',7)
    for j in range(10):
        b.box(((j-4.5)*.255,0,.857),(.249,2.058+.012*sin(15*j),.103),
              'oak',bevel=.009,tint=.71+.117*sin(8*j))
    for side in (-1,1):
        b.box((side*1.201,0,.896),(.128,2.06,.083),'iron',bevel=.009)
        for j in range(6):
            b.cyl((side*1.201,j*.38-.95,.925),(side*1.201,j*.38-.95,.968),.037,'rust',6)
    b.cyl((0,0,.858),(0,0,.959),.94,metal,80)
    b.cyl((0,0,.947),(0,0,1.021),.897,'iron',80,tint=1.47)
    for i in range(16):
        a=i*pi/8
        x=.773*cos(a)
        y=.773*sin(a)
        b.cyl((x,y,.963),(x,y,1.045),.04,'rust',7,tint=.71)
    for side in (-1,1):
        x=.304*side
        b.box((x,0,1.105),(.195,1.381,.187),'wood',bevel=.019,tint=.86)
        b.beam((x,-.532,1.143),(x,0,1.659),.168,.225,'timber',bevel=.014)
        b.beam((x,.551,1.143),(x,.0,1.659),.168,.225,'timber',bevel=.014)
        b.box((x,0,1.648),(.176,.412,.188),'iron',bevel=.019)
        for y in (-.481,.487):
            b.box((x,y,1.11),(.23,.088,.238),'steel',bevel=.008,tint=.436)
        b.cyl((0,0,1.678),(side*.48,0,1.678),.118,'iron',18)
        b.cyl((side*.479,0,1.678),(side*.521,0,1.678),.095,'steel',9,tint=.48)
    # Barrels run in local -Y.
    with b.transform((0,0,1.678),(-.134,0,0)):
        profile=[(-2.382,.196),(-2.365,.217),(-2.236,.223),(-2.189,.191),
                 (-1.951,.17),(-1.781,.169),(-.79,.188),(-.585,.193),
                 (-.453,.202),(-.301,.206),(-.074,.214),(.381,.226),
                 (.693,.244),(.781,.239),(.812,.224),(.829,.207),
                 (.881,.192),(.89,.135),(.91,.097),(.967,.052)]
        lathe_y(b,profile,metal,1,64)
        lathe_y(b,list(reversed([(-2.382,.123),(-2.201,.121),(-1.565,.107)])),'iron',.57)
        lathe_y(b,[(-2.385,.122),(-2.386,.13),(-2.386,.191),(-2.382,.197)],'steel',.48)
        b.cyl((0,-1.567,0),(0,-1.546,0),.11,'black',28)
        b.ball((0,.978,0),(.078,.136,.078),metal,24,16)
        for idx,(y,r,w) in enumerate([(-2.331,.226,.031),(-2.182,.199,.039),(-1.54,.184,.064),
                                      (-.581,.21,.054),(-.457,.216,.026),(.242,.243,.054),
                                      (.33,.237,.035),(.696,.253,.139),(.829,.217,.031)]):
            lathe_y(b,[(y-w*.8,r-.029),(y-w*.5,r-.004),(y-w*.38,r),(y+w*.38,r),
                       (y+w*.5,r-.005),(y+w*.62,r-.021)],
                    'brass' if idx in (1,4,7) else metal,.415 if idx in (1,4,7) else .274,56)
        for y,r in ((-.541,.204),(-.634,.20),(.191,.232),(.597,.24),(.782,.242)):
            lathe_y(b,[(y-.012,r-.014),(y-.007,r+.004),(y+.002,r+.005),
                       (y+.008,r+.002),(y+.013,r-.017)],'steel',.319,48)
        for i in range(24):
            a=i*tau/24
            b.cyl((.244*cos(a),.696,.244*sin(a)),(.257*cos(a),.696,.257*sin(a)),
                  .0073,'brass',6,tint=.582)
        # A small lifting bail riveted to the upper reinforce.
        for side in (-1,1):
            x=.086*side
            b.rope([(x,.354,.187),(x,.369,.264),(x,.39,.289),(x,.446,.306),
                    (x,.537,.304),(x,.578,.273),(x,.593,.187)],.019,metal,8)
            for y in (.371,.579):
                b.cyl((x,y,.177),(x,y,.237),.035,'brass',9,r2=.021,tint=.475)
        b.box((0,-2.162,.201),(.056,.127,.066),'iron',bevel=.016)
        b.box((0,.586,.248),(.097,.171,.097),'iron',bevel=.021)
        b.cyl((0,.607,.282),(0,.607,.329),.034,'brass',8)
    # Elevation wheel, cross spindle, iron rung and bent hand grip.
    b.cyl((-.321,.463,1.283),(.546,.463,1.283),.05,'iron',10)
    annulus(b,(.548,.463,1.283),.238,.218,.035,'iron')
    for j in range(8):
        a=j*pi/4
        b.cyl((.548,.463,1.283),(.548,.463+.221*cos(a),1.283+.221*sin(a)),.017,'steel',7,tint=.36)
    b.cyl((.539,.463,1.512),(.722,.463,1.512),.031,'wood',8)
    b.beam((-.345,.667,1.142),(.345,.667,1.142),.223,.202,'timber',bevel=.019)
    b.cyl((0,.71,1.112),(0,.71,1.57),.064,'steel',12,tint=.481)
    carriage_detail(b,metal)
    for side in (-1,1):
        rope_loop(b,side)
    return b.data('Field piece • bronze rings and iron bogie')


def lift_frame():
    """A strut-braced winch at the inner edge of the wall. Origin on the crest."""
    from mathutils import Vector
    w=Workshop(7621)
    b=w.b
    # Keep the track and the full wheel rim envelope clear of the timber sill.
    setback=3.62
    axle=3.164
    for side in (-1,1):
        xx=side*1.626
        b.box((xx,-3.804,.344),(.55,6.987,.29),'timber',bevel=.029)
        for yy in (-.67,-4.225):
            b.box((xx,yy,.14),(.668,.536,.302),'stone',bevel=.029)
            b.box((xx,yy,2.036),(.331,.331,3.421),'wood',bevel=.026)
            b.box((xx,yy,.645),(.386,.393,.216),'iron',bevel=.012)
            b.box((xx,yy,3.453),(.385,.385,.207),'iron',bevel=.009)
            b.cyl((xx-.204,yy,3.45),(xx+.204,yy,3.45),.071,'iron',8)
        b.beam((xx,-.66,.439),(xx,-4.195,3.313),.23,.264,'timber',bevel=.026)
        b.beam((xx,-1.745,1.356),(xx,-.687,2.162),.235,.221,'timber',bevel=.016)
        b.beam((xx,-4.163,1.642),(xx,-6.697,3.66),.202,.233,'wood',bevel=.024)
        b.box((xx,-4.32,3.765),(.332,8.347,.342),'timber',bevel=.029)
        for yy in (-.732,-4.211,-6.586,-7.99):
            b.box((xx,yy,3.763),(.384,.197,.402),'iron',bevel=.011)
        for i in range(5):
            b.box((xx-.242*side,-4.18,1.31+i*.509),(.318,.15,.106),'timber',bevel=.013)
        b.cyl((xx,-8.148,3.769),(xx-.42*side,-8.148,3.769),.075,'iron',8)
        for dx in (-.118,.118):
            b.cyl((xx-.254*side+dx,-8.148,3.769),(xx-.254*side+dx+.029,-8.148,3.769),
                  .326,'iron',24)
        b.cyl((xx-.33*side,-8.148,3.769),(xx-.17*side,-8.148,3.769),.317,'wood',20)
        rope_x=side*1.372
        b.rope([(rope_x,-2.51,axle+.392),(rope_x,-6.0,3.893),(rope_x,-7.23,4.016),
                (rope_x,-8.14,4.122),(rope_x,-8.343,4.087),
                (rope_x,-8.48,3.941),(rope_x,-8.518,3.769),(rope_x,-8.521,-36.17)],.044,'rope',9,tint=.817)
        # Lower struts bear on the wall and keep clear of the lift path.
        b.box((xx,-1.393,-3.071),(.386,.311,6.452),'timber',bevel=.021)
        for depth,reach in ((6.18,6.917),(3.184,4.277)):
            b.box((xx,-1.218,-depth),(.655,.857,.62),'granite',bevel=.027)
            b.beam((xx,-1.568,-depth+.041),(xx,-reach,-.124),.309,.346,'timber',bevel=.019)
            b.box((xx,-reach,-.131),(.467,.237,.57),'iron',bevel=.018)
            b.cyl((xx-.255,-reach,-.156),(xx+.255,-reach,-.156),.06,'rust',9)
        b.box((xx,-4.308,-.053),(.409,5.782,.502),'wood',bevel=.016)
        # Fixed guide wires, tensioners and shoes at each end of the cage.
        gx=side*1.794
        b.cyl((gx,-8.51,-49.86),(gx,-8.51,3.768),.033,'steel',10,tint=.438)
        b.box((xx,-8.425,3.757),(.587,.375,.251),'iron',bevel=.019)
        for h in (3.631,-49.937):
            b.cyl((gx,-8.51,h-.142),(gx,-8.51,h+.156),.082,'iron',10)
        for h in (-38.735,-36.148):
            b.box((side*1.55,-8.51,h),(.426,.191,.132),'iron',bevel=.018)
            b.cyl((gx,-8.51,h-.16),(gx,-8.51,h+.16),.102,'iron',12)
            for k in (-1,1):
                b.cyl((gx,-8.51,h+k*.128),(gx,-8.51,h+k*.157),.112,'brass',12,tint=.469)
    b.box((0,-8.059,3.63),(3.545,.244,.294),'wood',bevel=.013)
    b.box((0,-.732,3.646),(3.545,.22,.263),'wood',bevel=.013)
    b.box((0,-4.162,3.63),(3.545,.244,.294),'timber',bevel=.013)
    for i in range(25):
        height=min(i+1,4)*.148
        y=-.426-i*.271
        b.box((0,y,height-.08),(3.639 if i>2 else 2.543,.265,.16),
              'oak',bevel=.012,tint=.816+.119*sin(3*i))
        if 0<i<4:
            b.box((0,y+.049,(height-.16)*.5),(2.21,.148,height-.16),'timber',bevel=.012)
    b.box((0,-7.103,.512),(3.639,.071,.158),'iron',bevel=.008)
    for y in (-.666,-4.219):
        for s in (-1,1):
            b.beam((s*1.61,y,2.651),(s*.808,y,3.581),.188,.218,'timber',bevel=.014)
    for side in (-1,1):
        x=1.628*side
        b.beam((x,-1.311,.586),(x,-2.51,axle-.056),.256,.275,'wood',bevel=.023)
        b.beam((x,-3.51,.586),(x,-2.51,axle-.056),.256,.275,'wood',bevel=.023)
        b.box((x,-2.51,axle-.032),(.314,.615,.311),'iron',bevel=.026)
        for y in (-5.13,-7.04):
            b.box((side*1.718,y,1.116),(.112,.112,1.194),'timber',bevel=.011)
        for h in (1.153,1.712):
            b.box((side*1.718,-5.638,h),(.109,2.969,.113),'wood',bevel=.011)
    b.cyl((-1.883,-2.51,axle),(1.883,-2.51,axle),.156,'iron',18)
    for side in (-1,1):
        b.cyl((.052*side,-2.51,axle),(1.432*side,-2.51,axle),.329,'timber',24)
        for end in (.061,1.443):
            b.cyl((end*side-.029,-2.51,axle),(end*side+.029,-2.51,axle),.44,'iron',24)
        b.rope([(side*(.132+1.238*i/273),-2.51+.353*cos(i*pi*2/21),axle+.353*sin(i*pi*2/21))
                 for i in range(274)],.047,'rope',7,tint=.83)
    for side in (-1,1):
        x=1.884*side
        b.cyl((x-.139,-2.51,axle),(x+.139,-2.51,axle),.216,'wood',12)
        annulus(b,(x,-2.51,axle),1.061,.918,.147,'timber')
        annulus(b,(x,-2.51,axle),1.087,1.056,.16,'iron')
        for i in range(12):
            a=i*pi/6
            b.beam((x,-2.51,axle),(x,-2.51+1.276*cos(a),axle+1.276*sin(a)),.103,.071,'wood',bevel=.014)
            e=(x+side*.085,-2.51+.989*cos(a),axle+.989*sin(a))
            b.cyl(e,(e[0]+side*.041,e[1],e[2]),.043,'rust',7)
    # Suspended service platform and a braced bottom landing.
    with b.transform((0,-8.51,-38.665)):
        for i in range(9):
            b.box((0,(i-4)*.275,.051),(3.21,.268,.097),'wood',bevel=.016,tint=.93+.16*sin(i))
        for side in (-1,1):
            xx=side*1.372
            b.box((xx,0,-.091),(.281,2.556,.204),'timber',bevel=.019)
            b.box((xx,0,2.519),(.223,2.589,.189),'timber',bevel=.019)
            b.box((xx,0,2.519),(.256,.373,.228),'iron',bevel=.017)
            b.cyl((xx,-.011,2.593),(xx,-.011,2.789),.096,'iron',10,r2=.069)
            b.cyl((xx,-.011,2.743),(xx,-.011,2.796),.084,'rust',10)
            for sign in (-1,1):
                yy=sign*1.072
                b.box((xx,yy,1.22),(.175,.178,2.713),'wood',bevel=.018)
                b.box((xx,yy,.276),(.19,.195,.413),'iron',bevel=.012)
            b.beam((xx,1.076,.085),(xx,-1.076,2.523),.117,.111,'wood',bevel=.011)
            b.box((xx,0,1.142),(.143,2.28,.123),'oak',bevel=.014)
            b.box((0,side*1.072,2.522),(3.09,.125,.186),'wood',bevel=.013)
        # The removable bar drops into two open saddles at the lower stop.
        b.box((0,-1.201,1.135),(3.035,.107,.133),'timber',bevel=.012)
        for side in (-1,1):
            b.box((side*1.372,-1.191,1.028),(.136,.284,.079),'iron',bevel=.012)
            b.box((side*1.372,-1.283,1.097),(.136,.049,.173),'iron',bevel=.012)
        w.cask((.69,-.368,.099),.893,.314)
        w.box_crate((-.267,.241,.099),sealed=True)
        w.box_crate((-.672,-.561,.099),sealed=True)
    w.coil((1.344,-5.493,.59),.263,6,.022)
    w.lantern((-1.327,-4.91,.941),.401)
    # Landing at street level with cross sleepers, buffer blocks and a ramp.
    b.box((0,-8.51,-50.071),(4.179,2.882,.349),'granite',bevel=.025)
    for side in (-1,1):
        for y in (-9.36,-7.66):
            b.box((side*1.372,y,-49.825),(.323,.461,.16),'timber',bevel=.021)
        b.box((side*1.794,-8.51,-49.951),(.422,.412,.278),'iron',bevel=.018)
        b.beam((side*1.263,-9.85,-49.664),(side*1.263,-12.751,-50.253),.206,.208,
               'timber',bevel=.01)
        b.beam((side*1.398,-9.852,-49.441),(side*1.398,-12.744,-50.035),
               .091,.051,'iron',bevel=.007)
    for i in range(11):
        y=-9.833-(i+.5)*.265
        z=-49.508-(i+.5)*.265*.203
        b.box((0,y,z),(2.907,.262,.121),'oak',rot=(.200,0,0),bevel=.009,
              tint=.768+.167*cos(i*2.324))
        for side in (-1,1):
            x=side*1.263
            b.cyl((x,y,z+.049),(x,y,z+.073),.038,'rust',8)
    b.verts=[Vector((x,y-setback,z)) for x,y,z in b.verts]
    return b.data('Garrison • braced hoist and platform')


def counterweights(col=COLLECTION,positions=None):
    """Linked sliding ballast, coupled in pairs on the three existing guideways."""
    b=Batch()
    metal=browned_steel()
    for j in range(5):
        z=(j-2)*.523
        b.box((0,-.423,z),(1.152,.632,.511),'granite',bevel=.041,tint=.78+.182*sin(j*3.439))
        b.box((0,-.425,z-.206),(1.217,.716,.073),metal,bevel=.014)
    for s in (-1,1):
        x=s*.554
        b.box((x,-.421,0),(.107,.818,2.911),'iron',bevel=.015,tint=1.176)
        b.box((x,-.819,0),(.162,.089,2.811),'rust',bevel=.012,tint=.66)
        b.cyl((s*.182,-.804,-1.439),(s*.182,-.804,1.439),.034,'iron',8)
        for j in range(6):
            z=(j-2.5)*.516
            b.cyl((x,-.832,z),(x,-.911,z),.044,'steel',6,tint=.571)
        # The inset rollers sit on the steel channels, with the two haul
        # ropes running between the cheeks of the head and bottom saddles.
        for side in (-1,1):
            z=side*1.431
            x=.217*s
            b.cyl((x-.119,.057,z),(x+.119,.057,z),.179,metal,24)
            b.cyl((x-.137,.057,z),(x+.137,.057,z),.087,'brass',12,tint=.627)
            b.box((s*.358,-.067,z),(.104,.34,.412),'iron',bevel=.021)
            b.cyl((s*.341,0,z-.184),(s*.341,0,z+.183),.093,'rust',9,tint=.683)
            b.box((s*.358,-.141,z),(.161,.178,.561),metal,bevel=.018)
        z=1.368*s
        b.box((0,-.475,z),(1.316,.697,.177),'iron',bevel=.027)
        b.box((0,-.474,z+s*.108),(1.198,.673,.07),'brass',bevel=.011,tint=.416)
        b.beam((.478*s,-.814,-1.312),(-.478*s,-.814,1.312),.087,.089,metal,bevel=.009)
    b.cyl((0,-.862,0),(0,-.94,0),.159,'brass',16,tint=.782)
    b.cyl((0,-.919,0),(0,-.969,0),.081,'iron',8)
    data=b.data('Fortification • tracking block and paired rollers')
    # Each lift can be adjusted along Z. A single leader keeps its two
    # loaded runners level. No part of the stroke reaches the hanging flags.
    if positions is None:
        positions=(
            ('Hub gate',0,235-5.98,3.56,25.406,0),
            ('Sluice',WATER_X,235-5.98,4.25,22.996,0),
            ('Expedition gate',0,ARC_Y+5.98,3.56,33.246,pi))
    for name,x0,y0,span,z,angle in positions:
        lead=instance(data,name+' • movable counterweight',col,(x0-span,y0,z),angle)
        other=instance(data,name+' • paired counterweight',col,(x0+span,y0,z),angle)
        lead.lock_location=(True,True,False)
        other.lock_location=(True,True,True)
        bounds=lead.constraints.new('LIMIT_LOCATION')
        bounds.use_min_z=bounds.use_max_z=True
        bounds.min_z,bounds.max_z=19.784,42.096
        follow=other.constraints.new('COPY_LOCATION')
        follow.target=lead
        follow.use_x=follow.use_y=False
        follow.use_z=True
        b=Batch()
        for s in (-1,1):
            for k in (-1,1):
                xx=s*span+k*.257
                b.cyl((xx,-.472,0),(xx,-.472,-1),.045,'rope',10,tint=.728)
        line=b.finish(name+' • return ropes',col,(x0,y0,45.93),angle)
        moving_fall(line,lead,1.486,bounds.min_z,bounds.max_z)
        door=group(col).objects.get(name+' • sliding leaf')
        if door is None:
            continue
        stop=door.constraints['Sill and head stops']
        # A stopped leaf automatically disengages while the rope takes up.
        # The pair of weights is the single control for each portal.
        coupling=door.constraints.new('TRANSFORM')
        coupling.name='Reverse motion from paired weights'
        coupling.target=lead
        coupling.map_from=coupling.map_to='LOCATION'
        coupling.mix_mode='REPLACE'
        coupling.from_min_z=z+door.location.z-stop.max_z
        coupling.from_max_z=z+door.location.z-stop.min_z
        coupling.to_min_x=coupling.to_max_x=door.location.x
        coupling.to_min_y=coupling.to_max_y=door.location.y
        coupling.to_min_z,coupling.to_max_z=stop.max_z,stop.min_z
        lead['Fully open (m)']=coupling.from_min_z
        lead['Fully closed (m)']=coupling.from_max_z
        door.lock_location=(True,True,True)


def equipment():
    counterweights()
    gun=cannon()
    winch=lift_frame()
    for x in (-54,-32.423,16.61,50.38,74.7):
        instance(gun,'Inland gate • sentry piece',COLLECTION,(x,235-2.43,50))
    for i in (-4,-2,-1,1,2,4):
        ang=i*ARC_STEP
        r=(30-ARC_Y)+2.43
        instance(gun,'Outer gate • sentry piece',COLLECTION,
                 (r*sin(ang),30-r*cos(ang),50),ang)
    instance(winch,'Inland gate • timber lift',COLLECTION,(35.98,235,50))
    ang=-3*ARC_STEP
    instance(winch,'Expedition gate • timber lift',COLLECTION,
             ((30-ARC_Y)*sin(ang),30-(30-ARC_Y)*cos(ang),50),pi+ang)


def load_yard(north):
    w=Workshop(3801 if north else 9002)
    b,rng=w.b,w.r
    def bundle(x,y,z):
        for i in range(3):
            yy=y+(i-1)*.238
            w.bolt((x-.692,yy,z+.111),1.375,.11,rng.choice(('green','canvas','sack')),(0,pi/2,0))
        w.bolt((x-.746,y-.106,z+.313),1.417,.112,'canvas',(0,pi/2,0))
        w.bolt((x-.722,y+.103,z+.318),1.401,.107,'green',(0,pi/2,0))
        for x0 in (x-.481,x+.41):
            b.rope([(x0,y-.328,z+.146),(x0,y-.183,z+.42),(x0,y+.163,z+.439),
                    (x0,y+.342,z+.169),(x0,y+.33,z+.034),(x0,y-.311,z+.026),
                    (x0,y-.328,z+.146)],.015,'rope',7)
    with b.transform(scale=(1,1 if north else -1,1)):
        house_right=(9.25 if north else ARC_LENGTH/2)+3.431
        house_left=(-26.25 if north else -ARC_LENGTH/2)-3.431
        # Goods waiting on the opposite sides of the sentries' doorways.
        for s in (-1,1):
            xx=house_right if s==1 else house_left
            for j in range(3):
                x=xx+s*(1.364+j*.764)
                y=-13.733+rng.uniform(-.166,.145)
                z=rng.uniform(.703,.99)
                w.cask((x,y,-.034),z,.332,rng.uniform(-.21,.189))
                if j==2:
                    w.coil((x,y,z-.064),.238,5,.013)
            w.cask((xx+s*2.31,-14.492,-.038),.46,.218,.26,True,True)
            w.box_crate((xx-s*2.16,-13.661,-.021),1.196,.631,.654,-.075,'wood',True)
            w.box_crate((xx-s*1.958,-13.663,.646),.774,.47,.42,.031,'oak',True)
            w.sack((xx-s*2.54,-14.315,-.022),.644,.241,-.145)
            w.sack((xx-s*1.993,-14.245,-.021),.52,.204,.127)
        for j in range(2):
            xx=7.304+.911*j
            w.cask((xx,-9.842,-.022),1.116,.397,.343*j)
        w.cask((7.901,-10.61,-.018),.691,.28,.263,True)
        w.box_crate((8.722,-11.014,-.025),.764,.651,.546,.113,'wood',True)
        w.box_crate((8.723,-11.017,.533),.637,.524,.404,.059,'oak',True)
        if north:
            # Non-structural piles and ropes sit just beyond the retaining walls.
            for s in (-1,1):
                x=-17+s*6.775
                for j in range(3):
                    y=-9.86-j*3.374
                    w.pile(x,y,rng.uniform(.414,.697),-3,-1.65,.186)
                    if j<2:
                        b.rope([(x+.059*sin(i*pi/19),y-3.374*i/19,
                                 .29-.301*sin(i*pi/19)) for i in range(20)],.026,'rope',8,tint=.78)
            w.box_crate((-25.5,-11.764,-.017),1.148,.729,.58,-.044,'wood',True)
            w.box_crate((-25.541,-10.837,-.013),1.214,.71,.628,.041,'wood',True)
            w.box_crate((-25.661,-11.315,.625),.832,.6,.527,.164,'oak',True)
            w.cask((-25.631,-12.619,-.027),1.02,.405,.222)
            w.coil((-25.681,-12.592,.958),.223,5,.016)
        else:
            for j in range(3):
                w.sack((-7.628+j*.584,-10.127,-.03),.702,.268,.427*j)
            w.box_crate((-8.143,-11.516,-.021),1.791,.855,.537,.028,'wood',True)
            bundle(-8.127,-11.511,.53)
        for x,y,k in ((house_right+1.341,-15.957,1),(house_left-1.441,-15.821,1),
                      (6.468,-12.986,0),(-6.391,-12.667,0)):
            # Proportioned stone bollards with iron tether rings.
            h=.818+.203*k
            b.cyl((x,y,-.118),(x,y,h),.195,'granite',8,r2=.171,tint=.832)
            b.cyl((x,y,h-.121),(x,y,h-.062),.206,'iron',8)
            b.cyl((x,y,h-.062),(x,y,h+.031),.195,'stone',8,r2=.112,tint=.91)
            annulus(b,(x,y-.226,h-.206),.128,.106,.029,'iron',rot=pi/2)
            b.cyl((x,y-.18,h-.121),(x,y-.265,h-.121),.026,'rust',7)
        # Bolted backboard, paper notices and a long canopy over the toll desk.
        xx=house_right+6.17
        with b.transform((xx,-12.642,0),.113):
            w.trestle((0,0,-.03),2.613,.968,.89)
            w.chair((.268,1.138,-.026),rot=.301)
            w.chair((-.595,-.936,-.024),rot=.437)
            w.pottery((-.972,.096,.86),.315,.115,.214,'jug')
            w.pottery((-.736,-.153,.86),.119,.064,-.741,'cup','ceramic')
            w.board_knife((.799,.032,.86),.164,True)
            for j in range(3):
                b.box((-.114+.028*j,.022+.023*j,.862+j*.004),(.391,.481,.003),
                      'canvas',rot=(j-1)*.118,tint=.906+.036*j)
            b.box((-.222,.261,.91),(.139,.091,.096),'wood',bevel=.01,tint=.669)
            b.cyl((-.327,-.145,.877),(-.035,.147,.878),.009,'char',6)
            for s in (-1,1):
                x=s*1.488
                b.box((x,.781,1.54),(.14,.14,3.216),'wood',bevel=.016)
                b.box((x,.781,.146),(.24,.241,.384),'timber',bevel=.015)
                b.beam((x,.75,1.947),(x,-.321,2.718),.105,.121,'timber',bevel=.011)
                b.beam((x,.785,3.074),(x,-.941,2.537),.121,.111,'timber',bevel=.011)
            for j in range(8):
                b.box((0,.751-j*.235,3.167-j*.072),(3.477,.249,.068),'wood',
                      rot=(.302,0,0),bevel=.009,tint=rng.uniform(.519,.854))
            b.box((0,.781,1.89),(1.684,.125,1.195),'plank',bevel=.021)
            for h in (1.538,2.234):
                b.box((0,.865,h),(3.071,.109,.122),'timber',bevel=.014)
            for j in range(5):
                x=-.563+.284*j
                z=1.801+rng.uniform(-.136,.106)
                a=rng.uniform(-.107,.107)
                with b.transform((x,.705,z),(0,a,0)):
                    b.box((0,0,0),(.322,.008,.492),'canvas',tint=rng.uniform(.77,1.31))
                    b.cyl((0,-.007,.213),(0,-.018,.213),.018,'iron',7)
                    for k in range(11):
                        b.box((-.016,-.007,.116-k*.024),(rng.uniform(.127,.245),.003,.008),
                              'timber',tint=.861)
            w.lantern((1.477,-.85,2.439),.357)
        # Sorting bench beside the hoist keeps the approach to its ramp free.
        if north:
            with b.transform((31.026,-10.234,0)):
                for j in range(14):
                    b.box(((j-6.5)*.254,0,.213),(.248,2.844,.128),'wood',bevel=.017,
                          tint=rng.uniform(.61,.937))
                for s in (-1,1):
                    b.box((0,s*1.023,.057),(3.414,.295,.238),'timber',bevel=.017)
                    for q in (-1,1):
                        b.box((s*1.9,q*1.017,1.379),(.195,.197,2.966),'timber',bevel=.019)
                        b.box((s*1.9,q*1.017,.213),(.227,.224,.376),'iron',bevel=.011)
                        b.beam((s*1.9,q*1.017,1.875),(s*1.247,q*1.017,2.746),
                               .129,.149,'timber',bevel=.015)
                    b.box((0,s*1.017,2.771),(4.211,.192,.206),'timber',bevel=.019)
                    b.box((s*1.9,0,2.877),(.197,2.841,.156),'wood',bevel=.012)
                # The shelter protects the goods en route to the hoist.
                for j in range(12):
                    b.box((0,(j-5.5)*.257,3.079+(j-5.5)*.032),(4.414,.269,.087),
                          'timber',rot=(.124,0,0),bevel=.011,tint=rng.uniform(.73,1.13))
                for x1 in (-1.9,0,1.9):
                    b.box((x1,0,3.007),(.135,3.142,.107),'wood',rot=(.124,0,0),bevel=.009)
                w.box_crate((-.884,.495,.271),1.323,.858,.821,.031,'oak',True)
                w.box_crate((-.844,.476,1.093),.906,.593,.566,-.038,'wood',True)
                bundle(.622,.512,.272)
                w.sack((-1.09,-.451,.277),.799,.293,.033)
                w.sack((-.504,-.671,.277),.619,.237,.167)
                w.coil((.943,-.629,.277),.328,6,.021)
                w.lantern((.083,-.699,.574),.336)
                b.box((0,-1.565,.076),(2.907,.402,.211),'wood',bevel=.021)
                for i in range(4):
                    w.cask((-2.644,-1.531+i*.928,-.019),.986,.392,.119*i)
                w.sack((-3.504,-.16,-.029),.59,.279,.52)
                w.sack((-3.652,.447,-.028),.734,.294,.69)
    b.finish('Inland • customs yard' if north else 'Expedition • supplies',COLLECTION,
             (0,235 if north else ARC_Y,0))


def gun_stores():
    """Period tools, open provisions and the bedding of the gun crew."""
    w=Workshop(8431)
    b=w.b
    for x in (-.471,.463):
        b.box((x,0,.079),(.098,.651,.151),'timber',bevel=.012,tint=.746)
    for i in range(5):
        b.box((0,(i-2)*.129,.162),(1.255,.121,.061),'wood',bevel=.007,tint=.682+i*.081)
    for level in range(3):
        for i in range(5-level):
            for j in range(3-level):
                a=(i-2+.5*level)*.208
                c=(j-1+.5*level)*.208
                b.ball((a,c,.297+level*.15),.104,'iron',12,8,tint=w.r.uniform(.53,1.383))
    for s in (-1,1):
        b.box((.553*s,0,.273),(.052,.695,.222),'oak',bevel=.007,tint=.846)
        b.box((0,s*.324,.276),(1.151,.047,.196),'oak',bevel=.008,tint=.679)
    w.cask((1.127,.027,.003),.724,.274,.144)
    w.coil((1.134,.046,.698),.208,5,.016)
    w.box_crate((-1.16,.045,.002),.772,.486,.402,.094,'timber',True)
    w.textiles((-1.153,.048,.42),.653,.421,.121,'green',.134,.763)
    w.cask((-1.803,.072,.001),.333,.152,.127,True,True)
    stores=b.data('Ordnance • provisions and round shot')
    for x in (-69.64,-21.022,12.148,56.06):
        instance(stores,'Crest • sentry stores',COLLECTION,(x,235,50))
    for i in (-2,1,4):
        a=i*ARC_STEP
        instance(stores,'Crest • sentry stores',COLLECTION,((30-ARC_Y)*sin(a),30-(30-ARC_Y)*cos(a),50),a)


def rooted_ivy():
    """Stems follow the actual slope of the wall at a few damp pier feet."""
    from botany import foliate
    rng=Random(492)
    R=rng.uniform
    b=Batch()
    half=ARC_LENGTH/2
    for bay,edge,height,spread in ((-5,1,1.95,1.2),(-3,-1,1.13,1.64),
                                   (-2,1,3.04,.82),(2,-1,1.47,2.59),
                                   (4,1,2.62,1.95)):
        a=bay*ARC_STEP
        base=((30-ARC_Y)*sin(a),30-(30-ARC_Y)*cos(a),0)
        with b.transform(base,a):
            for i in range(rng.randint(9,16)):
                root=half-R(1.6,2.115)
                reach=R(-.35,spread)
                rise=height*R(.34,1.09)
                count=round(hypot(reach,rise)/.064)
                phase=R(0,tau)
                path=[]
                for k in range(count+1):
                    t=k/count
                    x=root-reach*t+.137*sin(phase+11*t)+R(-.036,.036)
                    z=-.265+rise*t
                    # Same piecewise taper as the stone plinth in curtain().
                    depth=6.02-.06*max(0,min(1,(z-.53)/.52))-.26*max(0,z-1.05)/10.65
                    p=(edge*min(x,half-1.457),-depth-R(.008,.026),z)
                    path.append(p)
                    for side in (-1,1):
                        angle=-pi/2+side*R(.22,1.42)
                        tone=R(.62,1.14)
                        foliate(b,p,angle,R(.04,.89),R(.078,.164),R(.034,.071),
                                R(.022,.126),tint=(.92*tone,tone,.81*tone))
                b.rope(path,R(.004,.011),'bark',n=4)
    b.finish('Ivy • rooted in the glacis',COLLECTION)


def weathering():
    """Catchments in block joints, quay ivy, lime deposits and broken cobbles."""
    from botany import ivy,meadow,coppice
    rng=Random(612916)
    R=rng.uniform
    # A single, uneven strip per jamb keeps the projecting gate leaves clear.
    for north in (True,False):
        offset=235 if north else ARC_Y
        sign=1 if north else -1
        left=-26.25 if north else -ARC_LENGTH/2
        right=9.25 if north else ARC_LENGTH/2
        b=Batch()
        with b.transform((0,offset,0),scale=(1,sign,1)):
            for x in (left-3.431,right+3.431):
                for side in (-1,1):
                    for j in range(35):
                        xx=x+side*R(1.181,3.694)
                        yy=R(-13.864,-13.198)
                        r=R(.017,.114)
                        b.ball((xx,yy,.021-r*.613),(r*1.437,r*.926,r),
                               rng.choice(('rubble','granite','stone','moss')),
                               n=5,rings=3,tint=R(.522,.844),rot=R(0,tau))
                    for i in range(5):
                        xx=x+side*R(1.281,3.54)
                        yy=offset+sign*R(-13.53,-13.237)
                        instance(meadow(i%5),'Sorrels • lodge',COLLECTION,
                                 (xx,yy,-.026),R(0,tau),R(.536,1.209))
                xx=x+rng.choice((-1,1))*2.986
                yy=offset+sign*(-13.415)
                instance(ivy(1 if x>0 else 0),'Vine • lodge',COLLECTION,
                         (xx,yy,4.713),pi if north else 0,R(.721,1.163))
            for x in (left-.03,right-.02):
                for j in range(4):
                    xx=x+R(-.67,.81)
                    yy=offset+sign*R(-10.118,-9.66)
                    instance(meadow(rng.randint(0,6)),'Sorrels • jamb',COLLECTION,
                             (xx,yy,-.029),R(0,tau),R(.71,1.72))
            for side in (-1,1):
                for i in range(41):
                    x=side*R(4.404,4.664)
                    y=R(-8.639,8.689)
                    r=R(.023,.067)
                    b.ball((x,y,.016-r*.59),(r*.622,1.529*r,r),
                           rng.choice(('granite','stone')),5,3,tint=R(.629,.887),rot=R(0,tau))
            # The road threshold uses a densely fitted transverse run of
            # rounded stones and two wheel ruts across the sill.
            for face in (-1,1):
                for row in range(2):
                    count=28+row
                    for i in range(count):
                        x=8.95*((i+.5)/count-.5)
                        h=R(.044,.081)-.042*(.711<abs(x)<1.417)
                        if not north and face==1: h-=.17
                        b.box((x,face*(8.411+.286*row),h-.091),
                              (8.95/count-.014,.276,.182),'stone',bevel=.025,
                              tint=R(.57,.995))
        b.finish('Drainage • worn threshold',COLLECTION)
    for y in (219.615,221.271,223.78,246.493):
        for s in (-1,1):
            x=WATER_X+s*6.942
            instance(ivy(rng.randint(0,4)),'Ivy • old sluice',COLLECTION,
                     (x,y,.058),s*pi/2,R(.567,1.654))
            for i in range(3):
                instance(meadow(rng.randint(0,5)),'Reeds • old sluice',COLLECTION,
                         (x-s*R(.016,.279),y+R(-.45,.337),-1.756),R(0,tau),R(1.34,2.77))
    # Work to the actual ground on the road side of Maria. The outer meadow
    # is slightly lower than the level stone court behind the gate.
    b=Batch()
    for sign in (-1,1):
        for j in range(97):
            u=R(11.27,109.0)
            a=u/RADIUS
            d=R(5.966,8.723)
            x=sign*(RADIUS+d)*sin(a)
            y=30-(RADIUS+d)*cos(a)
            if j%5==0:
                instance(coppice(j%4,False),'Spindle • glacis',COLLECTION,
                         (x,y,-.53),R(0,tau),R(.65,1.574))
            sz=R(.27,.827)
            b.ball((x,y,-.498),(sz*R(.754,1.812),sz*.831,sz),
                   rng.choice(('moss','granite','stone')),6,4,tint=R(.54,.95),
                   rot=(R(-.51,.52),R(-.35,.355),R(0,tau)))
            if j%2:
                instance(meadow(j%6),'Grass • glacis',COLLECTION,(x,y,-.179),R(0,tau),R(1.46,3.41))
        for xx in (sign*6.327,sign*8.172,sign*9.271):
            instance(coppice(rng.randint(0,3),False),'Spindle • outer jamb',COLLECTION,
                     (xx,ARC_Y-10.776,-.172),R(0,tau),R(.34,.92))
    b.finish('Spalled stone • glacis',COLLECTION)
    rooted_ivy()


def build():
    major_wall()
    town_gate(True)
    town_gate(False)
    equipment()
    load_yard(True)
    load_yard(False)
    gun_stores()
    weathering()
