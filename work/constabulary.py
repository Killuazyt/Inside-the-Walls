"""Island fortress of the Military Police, west lake of Mitras.

Coordinates are in metres about the centre of the island. The bridge joins
the south quay at (0,-90) and the water postern faces east at (45,-10.4).
"""
from math import pi, tau, sin, cos, atan2, hypot, sqrt, asin
from random import Random
import bpy
import numpy as np

from kit import Batch, instance
from life import Workshop
from district import prop
from photography import point_light
from materials import Graph, get
import botany, canal, civic, dressing, garrison, inner_walls, streets, walls


X, Y = -295, -100
GRADE = -.026
LAKE = -1.65
WALK = 6.417
WATER_GATE = -10.4
FORT = '04  |  Mitras  ·  宪兵团水堡'
HALL = '04  |  Mitras  ·  水堡内院与卫队厅'
QUAY = '02  |  Mitras  ·  水堡石桥与船埠'
DETAIL = '05  |  Mitras  ·  宪兵团值勤与物资'


def put(data,name,x=0,y=0,z=0,a=0,col=FORT,scale=1):
    if isinstance(data,Batch):
        data = limestone(data,name)
    return instance(data,name,col,(X+x,Y+y,z),a,scale)


def lake_stone(key):
    """Shared patchy sediment, leaching and runoff on the masonry facing water."""
    name = 'Mitras  •  Lake-worn '+key
    existing = bpy.data.materials.get(name)
    if existing:
        return existing
    label = 'Mitras  •  Rain and capillary rise'
    group = bpy.data.node_groups.get(label)
    if group is None:
        group = bpy.data.node_groups.new(label,'ShaderNodeTree')
        group.interface.new_socket(name='Minerals',in_out='OUTPUT',socket_type='NodeSocketColor')
        g = Graph(group)
        out = group.nodes.new('NodeGroupOutput')
        p = g.node('NewGeometry').outputs['Position']
        z = g.node('SeparateXYZ',{0:p}).outputs[2]
        flow = g.noise(g.vmath('MULTIPLY',p,(2.168,2.168,.113)),1.,5,.687,.259,'Rain runs')
        mineral = g.noise(g.vmath('MULTIPLY',p,(.259,.259,.122)),1.,5,.671,.154,'Stone beds')
        crust = g.noise(p,1.867,6,.652,.254,'Lichen and moss')
        splash = g.math('SUBTRACT',z,g.math('MULTIPLY',crust,1.361))
        stain = g.math('ADD',g.math('MULTIPLY',flow,.596),g.math('MULTIPLY',mineral,.404))
        streak = g.remap(stain,.525,.721,.013,.841,'Mortar streaks')
        shade = g.mul((1.,1.,1.),(.527,.479,.418),streak)
        shade = g.mul(shade,g.remap(mineral,.273,.694,.718,1.076))
        roots = g.math('MULTIPLY',g.remap(splash,-1.421,.71,1.,0.),
                       g.remap(crust,.396,.736,0.,.967))
        shade = g.mul(shade,(.291,.486,.173),roots,name='Mossy joints')
        g.put(out.inputs[0],shade)
        g.arrange(out)
    mat = get(key).copy()
    mat.name = name
    tree = mat.node_tree
    bs = next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    base = bs.inputs['Base Color'].links[0].from_socket
    wear = tree.nodes.new('ShaderNodeGroup')
    wear.node_tree = group
    wear.location = (bs.location.x-564,bs.location.y+253)
    blend = tree.nodes.new('ShaderNodeMixRGB')
    blend.blend_type = 'MULTIPLY'
    blend.location = (bs.location.x-275,bs.location.y+163)
    blend.inputs[0].default_value = .931
    tree.links.new(base,blend.inputs[1])
    tree.links.new(wear.outputs[0],blend.inputs[2])
    tree.links.new(blend.outputs[0],bs.inputs['Base Color'])
    return mat


def limestone(b,name):
    """Pale mineral surface, warm quoins and darker slate on the water side."""
    palette = {
        'ashlar': (1.411,1.528,1.762), 'vault': (1.276,1.442,1.64),
        'sandstone': (1.137,1.347,1.614), 'stone': (1.317,1.406,1.579),
        'slate': (.471,.622,.807), 'clay': (.284,.56,.857),
        'tile': (.343,.634,.989),
    }
    tones = {b.mats[key]:rgb for key,rgb in palette.items() if key in b.mats}
    for i,slot in enumerate(b.slots):
        if slot in tones:
            r,g,c = b.tints[i]
            u,v,w = tones[slot]
            b.tints[i] = (r*u,g*v,c*w)
    data = b.data(name)
    for key in ('ashlar','vault'):
        if key in b.mats:
            data.materials[b.mats[key]] = lake_stone(key)
    return data


def deck(s):
    """Shallow symmetric crest, level at both thresholds."""
    return GRADE + 1.016*(1+cos(s*pi/28))*.5


def deck_surface(width):
    """Shallow relief between the parapets, with a worn two-way wheel gauge."""
    x,s = np.meshgrid(np.linspace(-width,width,67),np.linspace(-28,28,199))
    u = x+.052*np.sin(s*.537+x*.297)
    v = s+.039*np.cos(x*1.275+s*.194)
    texture,span = streets.disp('paving')
    ii = np.round(u*(texture.shape[1]/span)).astype(int)%texture.shape[1]
    jj = np.round(v*(texture.shape[0]/span)).astype(int)%texture.shape[0]
    wear = 0
    for sign in (-1,1):
        lane = 1.713*sign+.297*np.cos(.228*s+sign)+.154*np.sin(.361*s)
        for track in (-.951,.951):
            offset = x-lane-track
            strength = .644+.211*np.sin(.784*s-track)+.159*np.cos(.27*s+sign)
            wear += np.exp(-np.square(offset/.213))*strength
    high = GRADE+.508*(1+np.cos(s*pi/28))
    crown = .019-.00104*x*x+.043*(texture[jj,ii]-.59)-.0138*wear
    fade = np.minimum(1,(28-np.abs(s))*.694)*np.minimum(1,(width-np.abs(x))*1.647)
    z = high+fade*crown
    shade = (.907-.323*wear+.06*np.sin(2.31*x+.15*s))[:-1,:-1]
    tone = np.stack((shade,.998*shade,.938*shade),axis=2)
    canal.grid_mesh('Fortress  •  Rubbed cobbles',QUAY,
                    np.stack((x+X,s+Y-62,z),axis=2),canal.grid_index(x.shape[1],x.shape[0]),
                    np.stack((u,v),axis=2),'paving',tone=tone)


def bridge():
    # Local X runs towards the castle. The five radiating rings bear on
    # the piers. The deck follows one vertical curve over all five openings.
    b = Batch()
    rng = Random(907)
    width = 4.968
    deck_surface(width)
    bearings = (-28,-17.463,-6.563,6.563,17.463,28)
    for i,(lo,hi) in enumerate(zip(bearings,bearings[1:])):
        mid = .5*(lo+hi)
        half = (hi-lo)*.5-.884
        rise = 2.514 if i==2 else 2.076 if i in (1,3) else 1.774
        radius = (half*half+rise*rise)/(2*rise)
        centre = deck(mid)-.696-radius
        angle = asin(half/radius)
        steps = 29 if i==2 else 25
        def arc(t,h=0):
            theta = angle*(2*t-1)
            return mid+(radius+h)*sin(theta), centre+(radius+h)*cos(theta)
        for j in range(steps):
            x,z = arc(j/steps)
            u,v = arc((j+1)/steps)
            b.face([(x,width,z),(u,width,v),(u,-width,v),(x,-width,z)],
                   'vault',.684,uv=[(x,width),(u,width),(u,-width),(x,-width)])
            for sign in (-1,1):
                y = sign*width
                b.face([(x,y,z),(u,y,v),(u,y,deck(u)-.145),(x,y,deck(x)-.145)][::-sign],
                       'ashlar',.793)
                key = j==steps//2
                a,c = (j+.018)/steps,(j+.982)/steps
                size = .579 if key else rng.uniform(.426,.462)
                profile = [arc(a,-.028),arc(c,-.028),arc(c,size),arc(a,size)]
                front = y + sign*(.248 if key else rng.uniform(.113,.143))
                walls.prism(b,profile,min(front,y-.061*sign),max(front,y-.061*sign),
                            'sandstone' if key else 'stone',rng.uniform(.727,1.041))
    for i,x in enumerate(bearings):
        outer = i in (0,5)
        top = deck(x)
        if outer:
            x += .442 if i==0 else -.442
        b.box((x,0,(top-.081-5.3)/2),(.901 if outer else 1.774,2*width,top+5.219),
              'vault',tint=.857)
        if outer:
            continue
        for side in (-1,1):
            with b.transform((x,0,0),scale=(1,side,1)):
                # A pointed cutwater at each upstream and downstream end.
                outline = [(-.93,4.721),(.93,4.721),(.93,5.279),(0,6.581),(-.93,5.279)]
                for low,high,tint,key in ((-5.3,-1.337,.501,'vault'),
                                          (-1.337,top-.393,.809,'ashlar'),
                                          (top-.393,top-.162,1.,'stone')):
                    verts = [(u,v,z) for z in (low,high) for u,v in outline]
                    sides = [(j,(j+1)%5,(j+1)%5+5,j+5) for j in range(5)]
                    b.mesh(verts,[(4,3,2,1,0),(5,6,7,8,9),*sides],key,tint)
                b.face([(-.93,4.813,top-.142),(.93,4.813,top-.142),
                        (0,5.032,top+.504)],'stone',.84)
                for s in (-1,1):
                    b.face([(0,5.032,top+.504),(0,6.581,top-.147),
                            (s*.93,5.279,top-.147)][::-s],'stone',.838)
                    b.face([(0,5.032,top+.504),(s*.93,5.279,top-.147),
                            (s*.93,4.813,top-.142)][::s],'stone',.948)
                b.box((0,4.804,top+.589),(.899,.574,1.343),'ashlar',bevel=.031)
                b.box((0,4.877,top+1.243),(1.023,.741,.168),'sandstone',bevel=.027)
                b.box((0,4.877,top+1.361),(.744,.632,.119),'stone',bevel=.018)
                canal.lantern(b,0,4.873,top+1.411,1.186)
    count = 62
    length = 56/count
    for j in range(count):
        x = -28+length*(j+.5)
        a,c = x-length*.5,x+length*.5
        za,zc = deck(a),deck(c)
        angle = atan2(za-zc,length)
        size = length/cos(angle)
        z = .5*(za+zc)
        for side in (-1,1):
            for offset,depth,dz,height,material in (
                    (4.86,.691,-.161,.238,'stone'),
                    (4.731,.439,.331,.742,'ashlar'),
                    (4.761,.517,.764,.153,'sandstone')):
                b.box((x,side*offset,z+dz),(size-.009,depth,height),material,
                      rot=(0,angle,0),bevel=.013,tint=rng.uniform(.774,1.047))
            # Wheel guards are flush with the nine-metre carriageway.
            b.box((x,side*4.728,z+.062),(size-.011,.457,.163),'granite',
                  rot=(0,angle,0),bevel=.014,tint=rng.uniform(.687,1.065))
            if j%4==2:
                for u in (-.139,.113):
                    b.cyl((x+u,side*4.514,z+.144),(x+u,side*4.596,z+.144),
                          .021,'iron',8)
    for s in (-1,1):
        for y in (-4.827,4.827):
            b.box((s*27.62,y,.557),(.682,.648,1.241),'ashlar',bevel=.026)
            b.box((s*27.62,y,1.211),(.731,.654,.139),'stone',bevel=.019)
            b.cyl((s*27.62,y,1.263),(s*27.62,y,1.488),.218,'sandstone',8,r2=.163)
            b.ball((s*27.62,y,1.612),.212,'sandstone',12,7)
        for j in range(36):
            x0 = rng.uniform(-26.76,26.78)
            y0 = s*rng.uniform(3.413,4.43)
            for k in range(rng.randint(2,6)):
                x = x0+rng.uniform(-.251,.238)
                y = y0+rng.uniform(-.108,.112)
                p = (x,y,deck(x)+.009)
                botany.foliate(b,p,rng.uniform(0,tau),.126,rng.uniform(.061,.167),
                               rng.uniform(.014,.038),.018,'straw',(.583,.384,.247))
    put(b,'Approach  •  Five stone arches',0,-62,a=pi/2,col=QUAY)


def platform():
    b = Batch()
    b.box((0,0,(-5.3+GRADE)/2),(90,68,5.3+GRADE),'paving',tint=.846)
    for sign in (-1,1):
        for k in range(41):
            y = -33.553+k*.93
            b.box((sign*4.214,y,-.079),(.317,.916,.144),'stone',
                  bevel=.014,tint=.694+.107*cos(11*k))
        for k in range(27):
            x = sign*(4.879+k*.928)
            b.box((x,-10.4,-.059),(.911,5.11,.116),'gravel',tint=.822)
    # Paired shallow gutters divide the forecourt from the hall steps.
    for x in (-18.637,18.637):
        for j in range(31):
            y = -21.409+j*.919
            b.box((x,y,-.073),(.371,.908,.128),'granite',bevel=.009)
            if j%5==1:
                b.box((x,y,-.007),(.303,.477,.012),'black')
                for i in range(7):
                    b.box((x,y-.21+i*.07,.001),(.328,.025,.012),'iron')
    put(b,'Island  •  Stone raft and gutters')


def parapet(b,width,y,z,seed,guard=False):
    """Walkable parapet with machicolation brackets and individual capstones."""
    rng = Random(seed)
    n = round(width/2.117)
    spacing = width/n
    b.box((0,y+.142,z-.088),(width,.933,.318),'stone',bevel=.026,tint=.858)
    b.box((0,y+.158,z+.409),(width,.698,.876),'ashlar',tint=.924)
    b.box((0,y+.134,z+.889),(width,.816,.132),'sandstone',bevel=.021)
    for i in range(n):
        x = spacing*(i+.5)-width/2
        w = .539*spacing
        b.box((x,y+.14,z+1.349),(w,.664,.853),'ashlar',bevel=.024,tint=rng.uniform(.764,1.063))
        b.box((x,y+.139,z+1.834),(w+.082,.769,.148),'stone',bevel=.021,tint=rng.uniform(.86,1.093))
        if i%3==1:
            b.box((x,y-.191,z+1.287),(.084,.034,.512),'black')
            b.box((x,y-.183,z+1.383),(.244,.061,.076),'black')
        for s in (-1,1):
            u = x+s*.31
            b.beam((u,y+.061,z-.986),(u,y-.211,z-.21),.222,.279,'stone',tint=.886)
        if guard and i%5==2:
            b.box((x,y+.051,z-.912),(.651,.203,.872),'stone',bevel=.014)
            b.box((x,y-.061,z-.927),(.118,.047,.582),'black')
            b.box((x,y-.055,z-.875),(.283,.051,.087),'black')


def curtain(length,seed):
    """Outer wall, battered waterline, and an inner wall walk."""
    b = Batch()
    rng = Random(seed)
    b.box((0,1.899,(WALK-.326)/2),(length,3.798,WALK+.02),'ashlar')
    b.box((0,1.899,WALK-.085),(length,3.834,.167),'paving',tint=.732)
    b.box((0,-.087,-2.218),(length,.371,5.962),'vault',tint=.636)
    b.box((0,-.166,-1.482),(length,.297,.363),'moss',tint=(.554,.547,.49))
    b.box((0,-.092,.795),(length,.697,.227),'stone',bevel=.029)
    b.box((0,-.057,1.049),(length,.467,.316),'granite',bevel=.029,tint=1.263)
    parapet(b,length,0,WALK,seed,True)
    n = round(length/6.671)
    for i in range(n):
        x = length*((i+.5)/n-.5)
        b.box((x,-.141,2.053),(.988,.672,6.844),'ashlar',bevel=.041,tint=.912)
        b.box((x,-.322,1.015),(1.23,.841,4.527),'vault',bevel=.022,tint=.888)
        b.box((x,-.437,3.367),(1.342,.852,.383),'stone',rot=(.317,0,0),bevel=.023)
        b.box((x,-.29,5.356),(1.148,.707,.379),'stone',rot=(.314,0,0),bevel=.029)
        b.box((x,-.533,4.383),(.213,.131,.972),'black')
        b.box((x,-.545,4.481),(.496,.107,.137),'black')
        b.box((x,-.526,3.864),(.533,.248,.132),'sandstone',bevel=.019)
        b.box((x,3.798,2.591),(.769,.473,5.437),'stone',bevel=.031,tint=.836)
        with b.transform((x,3.964,0),pi):
            if i%2:
                walls.lantern(b,0,0,3.638)
            else:
                walls.arched_inset(b,0,-.123,3.244,.305,1.409,rng,False,True)
    for j in range(round(length/.637)):
        x = rng.uniform(-length/2+.301,length/2-.301)
        h = rng.uniform(.23,1.693)
        b.ball((x,-.345,-1.627),(.458,.073,h*.313),'moss',n=6,rings=3,
               tint=(.513,.633,.687),rot=(0,rng.uniform(-.24,.22),0))
    return limestone(b,'Island  •  Curtain and machicolations')


def drum_tower(high):
    """Corner drum. The round base widens at the waterline."""
    b = Batch()
    rng = Random(16 if high else 88)
    h = 15.282 if high else 11.413
    r = 5.106
    n = 48
    b.cyl((0,0,-5.3),(0,0,-1.126),6.187,'vault',n,r2=6.016,tint=.688)
    b.cyl((0,0,-1.973),(0,0,-1.315),6.172,'moss',n,r2=6.09,tint=(.48,.549,.622))
    b.cyl((0,0,-1.157),(0,0,2.127),6.041,'ashlar',n,r2=r,tint=.819)
    b.cyl((0,0,1.876),(0,0,h-.092),r,'ashlar',n)
    for z,r0,r1,height,mat in ((1.771,5.412,5.31,.283,'stone'),
                              (2.054,5.313,5.151,.179,'sandstone'),
                              (6.212,5.28,5.227,.233,'stone'),
                              (h-.484,5.19,5.476,.337,'sandstone'),
                              (h-.179,5.481,5.493,.193,'stone')):
        b.cyl((0,0,z),(0,0,z+height),r0,mat,n,r2=r1)
    for j in range(n//2):
        with b.transform(rot=(j+.25)*tau/(n//2)):
            if j%2==0:
                b.box((0,-r,3.932),(.321,.139,1.374),'black')
                for s in (-1,1):
                    b.box((s*.218,-r,3.932),(.143,.19,1.36),'stone',tint=.895)
                b.box((0,-r,3.218),(.69,.272,.148),'stone',bevel=.013)
                walls.arched_inset(b,0,-r-.014,7.369,.531,1.836,rng,
                                   rng.random()<.113)
                if high:
                    walls.arched_inset(b,0,-r-.014,11.332,.872,2.008,rng,
                                       rng.random()<.156)
            b.beam((0,-r+.034,h-1.399),(0,-r-.219,h-.279),.312,.371,'stone',bevel=.021)
            b.box((0,-r-.112,h-.471),(.412,.646,.178),'stone',bevel=.022,tint=.828)
            if j%3==1:
                b.cyl((0,-r+.093,h-.949),(0,-r-.589,h-.993),.143,'granite',8,tint=.919)
                b.cyl((0,-r-.592,h-.993),(0,-r-.596,h-.993),.087,'black',8)
    if high:
        b.cyl((0,0,h),(0,0,h+.412),5.225,'timber',n)
        civic.spire(b,[(h+.223,5.887),(h+.722,5.258),(h+1.271,4.774),
                       (h+7.618,.438),(h+8.227,.178)],'slate',24,ribs='copper')
        civic.vane(b,h+8.272,1.16)
    else:
        b.cyl((0,0,h-.026),(0,0,h+.046),5.317,'paving',n,tint=.694)
        for j in range(32):
            with b.transform(rot=tau*j/32):
                b.box((0,-5.072,h+.462),(1.075,.679,.944),'ashlar',tint=rng.uniform(.838,.998))
                b.box((0,-5.073,h+.976),(1.07,.786,.146),'sandstone',bevel=.019)
                if j%2==0:
                    b.box((0,-5.069,h+1.435),(1.086,.696,.887),'ashlar',bevel=.018)
                    b.box((0,-5.072,h+1.924),(1.188,.812,.178),'stone',bevel=.021)
        b.box((0,1.679,h+.874),(3.64,2.569,1.766),'ashlar',bevel=.027)
        b.box((0,1.707,h+1.843),(3.971,3.041,.259),'stone',bevel=.025)
        with b.transform((0,.365,h)):
            civic.entry(b,1.15,1.719,-.026,'wood',False)
    return limestone(b,'Island  •  North capping tower' if high else 'Island  •  South fighting tower')


def bartizan():
    """A projecting watch turret carried on a stepped stone pendant."""
    b = Batch()
    rng = Random(132)
    for z,h,r0,r1,mat in ((0,.844,.12,.773,'stone'),(.822,.332,.773,.891,'sandstone'),
                           (1.14,.294,.848,1.018,'stone'),(1.43,.268,1.018,1.163,'sandstone'),
                           (1.69,4.627,1.079,1.079,'ashlar'),(6.21,.319,1.158,1.287,'stone'),
                           (6.52,.183,1.292,1.223,'sandstone')):
        b.cyl((0,0,z),(0,0,z+h),r0,mat,16,r2=r1)
    for j in range(6):
        with b.transform(rot=j*tau/6):
            walls.arched_inset(b,0,-1.081,3.614,.287,1.349,rng,False,True)
    civic.spire(b,[(6.663,1.367),(6.982,1.097),(9.811,.177),(10.087,.127)],
                'slate',12,ribs='copper')
    b.ball((0,0,10.187),.162,'brass',10,6)
    b.cyl((0,0,10.197),(0,0,10.882),.076,'gold',8,r2=.006)
    return limestone(b,'Police  •  Watch turret')


def through_gate(w,d,r,spring,top,principal):
    b = garrison.passage(w,d,r,spring,top,False)
    rng = Random(629)
    for side in (-1,1):
        # Paired oak leaves lie folded within the jambs. The separate iron
        # comb is lifted in its slot just behind the threshold.
        x = side*(r-.184)
        y0 = -d*.5+.72
        count = 17 if principal else 7
        length = r-.053
        for j in range(count):
            yy = y0+length*((j+.5)/count)
            b.box((x,yy,spring*.5),(.132,length/count-.004,spring-.17),'timber',
                  bevel=.007,tint=rng.uniform(.719,1.183))
        for z in (.324,spring*.54,spring-.42):
            b.box((x-side*.071,y0+.5*length,z),(.07,length+.087,.128),'iron',bevel=.007)
            b.cyl((x,y0,z-.157),(x,y0,z+.157),.133,'iron',10)
            for j in range(count):
                yy = y0+length*((j+.5)/count)
                b.cyl((x-.11*side,yy,z),(x-.132*side,yy,z),.025,'steel',n=7,tint=.547)
        b.beam((x-.091*side,y0+.062,.394),(x-.091*side,y0+length-.097,spring-.446),
               .136,.143,'wood',bevel=.009)
        b.cyl((x-side*.136,y0+length-.35,1.173),(x-side*.247,y0+length-.35,1.173),
              .047,'brass',n=10)
        with b.transform((x-side*.244,y0+length-.35,1.046),pi/2):
            civic.ring(b,0,0,0,.128,.024,'iron',18)
        for face in (-1,1):
            with b.transform(rot=pi if face==1 else 0):
                walls.lantern(b,side*(r+.877),-d*.5-.144,4.227 if principal else 3.163)
        if principal:
            for j in range(3):
                yy = -1.822+1.893*j
                with b.transform((side*(r-.04),yy,4.892),-side*pi/2):
                    walls.lantern(b,0,0,0)
    if principal:
        for k in range(3):
            y = -.5*d+1.193+k*2.581
            walls.voussoirs(b,0,y,spring,r-.131,.206,.324,31,'stone',rng,.846)
        y = -.5*d+.362
        for j in range(-9,10):
            x = j*.48
            b.cyl((x,y,5.827),(x,y,6.297),.003,'iron',4,r2=.13)
            b.box((x,y,7.561),(.147,.164,2.629),'iron',bevel=.016)
            for z in (6.449,7.542,8.307):
                b.cyl((x,y-.134,z),(x,y+.127,z),.046,'steel',7,tint=.548)
        for z in (6.449,7.542,8.307):
            b.box((0,y,z),(r*2,.184,.122),'iron')
    return b


def south_gate(turret):
    b = through_gate(16.32,7.684,4.691,3.761,8.988,True)
    rng = Random(281)
    b.box((0,0,11.903),(16.32,7.684,4.951),'ashlar')
    for j in range(4):
        with b.transform(rot=j*pi/2):
            w,d = (16.32,7.684) if j%2==0 else (7.684,16.32)
            y = -d/2
            for k in (-1,1):
                civic.corner(b,w*.5*k,y,9.462,14.246,.676,72+j,cut=.667)
            count = 3 if j%2 else 7
            for i in range(count):
                x = w*((i+.5)/count-.5)
                if abs(x)<1 and j%2==0:
                    continue
                walls.arched_inset(b,x,y-.021,10.237,.654,1.867,rng,
                                   rng.random()<.165)
            inner_walls.cornice(b,0,y-.019,12.77,w+.197,.315,True)
            parapet(b,w,y,14.252,391+j)
            if j==0:
                b.box((0,y,11.115),(2.448,.267,2.453),'sandstone',bevel=.171)
                inner_walls.rosette(b,(0,y-.171,11.117),.96,10)
            if j==2:
                walls.arched_inset(b,0,y-.033,9.897,1.149,2.367,rng,False)
                b.box((0,y-.523,9.716),(3.773,1.391,.236),'stone',bevel=.036)
                for k in range(12):
                    x = (k-5.5)*.311
                    b.cyl((x,y-1.109,9.763),(x,y-1.109,10.785),.034,'iron',8)
                b.box((0,y-1.109,10.786),(3.616,.102,.096),'brass',bevel=.017)
    b.box((0,0,14.366),(16.244,7.586,.093),'paving')
    put(b,'Fortress  •  South gate and raised grille',0,-30.158)
    for s in (-1,1):
        put(turret,'South gate  •  Watch turret',s*8.036,-33.682,10.057)
        point_light('South gate  •  Inner lantern',63,(1,.453,.178),
                    (X+3.961*s,Y-30.073,4.837),.232,DETAIL)
    b = Batch()
    for s in (-1,1):
        inner_walls.military_standard(b,s*6.132,-35.169,rng)
    put(b,'Military police  •  oak gate and iron guides  •  Colours')


def stair():
    """An exposed stair with a quarter landing onto the inner parapet."""
    b = Batch()
    rng = Random(924)
    n = 36
    step = .289
    rise = (WALK-GRADE)/n
    length = n*step
    walls.prism(b,[(0,-.067),(length,-.067),(length,WALK-.069)],
                -1.132,1.132,'ashlar',.849)
    for i in range(n):
        z = GRADE+(i+1)*rise
        b.box(((i+.5)*step,0,z-.115),(step+.035,2.427,.23),'stone',
              bevel=.009,tint=rng.uniform(.77,1.124))
    b.box((length+1.273,0,(WALK-.116)/2),(2.55,2.374,WALK+.116),'ashlar')
    b.box((length+1.273,0,WALK-.055),(2.57,2.439,.107),'stone',bevel=.014)
    for s in (-1,1):
        for k in range(10):
            x = (k*4+.364)*step
            z = GRADE+(k*4+1)*rise
            if k==9:
                x,z = length,WALK
            b.cyl((x,s*1.119,z-.134),(x,s*1.119,z+.836),.034,'iron',8)
            b.cyl((x,s*1.119,z-.077),(x,s*1.119,z+.094),.079,'iron',8,r2=.057)
        b.beam((0,s*1.119,.907),(length,s*1.119,WALK+.885),.077,.083,'wood',bevel=.009)
    b.box((length+2.451,0,WALK+.412),(.207,2.406,.869),'stone',bevel=.02)
    return limestone(b,'Island  •  Stair to the walk')


def enceinte(turret):
    platform()
    south_gate(turret)
    front = curtain(33.84,629)
    back = curtain(84,974)
    west = curtain(62,752)
    upper = drum_tower(True)
    lower = drum_tower(False)
    flight = stair()
    for s in (-1,1):
        put(front,'South wall  •  Machicolations',s*25.08,-34)
        put(lower,'South tower  •  Gun deck',42*s,-31)
        put(upper,'North tower  •  Slate cap',42*s,31)
        put(flight,'South stair  •  Wall walk',s*11.794,-29.093,a=0 if s>0 else pi)
    put(back,'North wall  •  Parade',0,34,a=pi)
    put(west,'West wall  •  Patrol',-45,0,a=-pi/2)
    for lo,hi in ((-31,WATER_GATE-3.653),(WATER_GATE+3.653,31)):
        put(curtain(hi-lo,round(hi*11)),'East wall  •  Harbour',45,(lo+hi)/2,a=pi/2)
    b = through_gate(7.306,3.798,1.869,2.789,5.946,False)
    parapet(b,7.306,-1.899,WALK,572)
    put(b,'Watch  •  Water postern',43.101,WATER_GATE,a=pi/2)


def hip_roof(b,width,depth,eave,rise):
    half = width*.5
    span = depth*.5
    end = half-span
    slant = hypot(span,rise)
    ridge = eave+rise
    b.box((0,0,eave-.103),(width,depth,.2),'timber',bevel=.019)
    for sign in (-1,1):
        with b.transform(rot=0 if sign>0 else pi):
            b.face([(-half,-span,eave),(half,-span,eave),(end,0,ridge),(-end,0,ridge)],
                   'slate',uv=[(-half,0),(half,0),(end,slant),(-end,slant)])
            b.face([(half,-span,eave),(half,span,eave),(end,0,ridge)],
                   'slate',uv=[(-span,0),(span,0),(0,slant)])
            b.cyl((-half,-span,eave),(half,-span,eave),.103,'copper',n=8)
            b.cyl((half,-span,eave),(half,span,eave),.103,'copper',n=8)
            for s in (-1,1):
                b.cyl((half,s*span,eave),(end,0,ridge),.106,'copper',n=9)
            count = max(1,round(width/3.11))
            for k in range(count):
                x = width*((k+.5)/count-.5)
                q = min(1,(half-abs(x))/span)
                b.cyl((x,-span,eave+.012),(x,-span+q*span,eave+q*rise),.037,'copper',n=6)
    b.cyl((-end-.08,0,ridge),(end+.08,0,ridge),.119,'copper',n=10)


def lodgings(turret):
    """Two barracks wings enclosing the yard and an open east-west route."""
    # Reuse the loggia carpentry, the open tunnel bay and the window joinery
    # of the Trost barracks. Their roof silhouettes and ends differ here.
    modules = {k:garrison.gallery_bay(k) for k in (0,2,3,4)}
    depth = garrison.DEPTH
    half = garrison.SPAN*4
    eave = garrison.EAVE
    for sign in (-1,1):
        axis = 22.61*sign
        centre = axis+sign*depth*.5
        for j in range(8):
            y = (j-3)*garrison.SPAN
            kind = 0 if j in (1,6) else (2,3,4,3,2,4,2,3)[j]
            ob = put(modules[kind],'Military police  •  Guard quarters',axis,y,
                     a=-sign*pi/2,col=HALL)
            ob.color = (1.193,1.288,1.398,1)
        rng = Random(614+sign)
        b = Batch()
        for end in (-1,1):
            with b.transform((0,end*half,0),pi if end>0 else 0):
                b.box((0,0,eave*.5-.087),(depth,.427,eave+.182),'ashlar')
                for j in range(4):
                    x = (j-1.5)*2.641
                    for z in (1.723,6.856,10.271):
                        walls.arched_inset(b,x,-.226,z,.821,1.827,rng,rng.random()<.094)
                for z in (.547,5.944,eave-.203):
                    garrison.courses(b,depth,-.187,z)
                for s in (-1,1):
                    civic.corner(b,s*depth*.5,-.178,.117,eave,.689,51,cut=.674)
                if sign<0:
                    walls.prism(b,[(-depth*.5,eave-.061),(depth*.5,eave-.061),(0,eave+5.123)],
                                -.127,.243,'plaster',.821)
                    for i in (-1,0,1):
                        walls.arched_inset(b,i*1.427,-.14,eave+.597,.632,1.587,rng,False)
        if sign<0:
            span = depth*.5+.398
            rise = 5.424
            civic.saddle(b,span,-half-.521,half+.521,eave,eave+rise,83,'slate')
            for s in (-1,1):
                for j in range(6):
                    x = s*4.612
                    y = (j-2.5)*6.561
                    z = eave+rise*(1-abs(x)/span)-.078
                    with b.transform((x,y,z),s*pi/2):
                        civic.rooflight(b,1.388,.932,rise/span,'ashlar')
        else:
            b.box((0,0,eave+.068),(depth+.263,2*half+.211,.419),'stone')
            for end in (-1,1):
                parapet(b,depth,-half if end<0 else half,eave+.303,217)
                with b.transform((end*depth*.5,0,0),end*pi/2):
                    parapet(b,2*half,0,eave+.303,73)
            with b.transform(rot=pi/2):
                hip_roof(b,39.59,10.184,eave+.339,3.109)
        for j,y in enumerate((-15.251,-1.773,11.648)):
            x = 1.438 if j%2 else -1.983
            z = eave+(5.452 if sign<0 else 3.282)
            b.box((x,y,z-.132),(.726,1.184,3.548),'ashlar',bevel=.051,tint=.768)
            b.box((x,y,z+1.648),(.926,1.371,.204),'stone',bevel=.024)
            for k in (-1,1):
                b.cyl((x,y+k*.284,z+1.749),(x,y+k*.284,z+2.135),.169,'clay',9)
                b.cyl((x,y+k*.284,z+2.113),(x,y+k*.284,z+2.197),.204,'soot',9)
        put(b,'Barracks  •  Vented slate roofs',centre,2.6,col=HALL)
        if sign>0:
            for y in (-18.229,23.423):
                put(turret,'Officers  •  Flanking watch',centre+5.951,y,8.843,col=HALL)


def entrance_hall():
    """Open portico and an illuminated vaulted vestibule behind it."""
    b = Batch()
    span = 4.8
    for j in range(-3,4):
        with b.transform((j*span,0,0)):
            civic.arcade(b,span,1.893,-.118,3.327,5.914,'ashlar',75+j)
            for sign in (-1,1):
                x = sign*2.149
                b.box((x,.307,1.627),(.522,.662,3.352),'ashlar',bevel=.012)
                for h in (.236,3.109):
                    b.box((x,.238,h),(.653,.892,.245),'stone',bevel=.017)
                b.beam((x,.474,4.444),(x,1.48,5.569),.127,.139,'timber',bevel=.008)
            b.box((0,1.998,5.793),(span,4.023,.287),'plank',tint=.729)
            for i in range(-2,3):
                b.box((i*.938,2.072,5.531),(.197,4.087,.249),'timber',bevel=.013)
            if j:
                with b.transform((0,3.968,0)):
                    if abs(j)==2:
                        civic.gated_bay(b,span,5.926,1.317,'ashlar',.296)
                        b.box((0,.084,.118),(span,.551,.417),'ashlar')
                        b.box((0,-.221,.217),(3.27,.833,.159),'stone',bevel=.024)
                        b.box((0,-.612,.051),(3.53,.698,.179),'stone',bevel=.024)
                        walls.lantern(b,-1.76,-.062,3.134)
                    else:
                        for s in (-1,1):
                            with b.transform((s*1.2,0,0)):
                                garrison.window(b,2.4,-.057,5.981,.679,41*j+s,'ashlar')
                                for k in (-1,0,1):
                                    b.cyl((k*.311,.072,1.414),(k*.311,.072,3.862),
                                          .023,'iron',n=7)
    for side in (-1,1):
        b.box((side*9.599,11.923,2.856),(14.387,11.809,6.122),'ashlar')
        b.box((side*9.599,5.341,2.849),(14.378,1.891,6.128),'char',tint=.283)
        b.box((side*16.658,2.611,2.863),(.315,5.381,6.112),'ashlar')
        b.box((side*16.619,11.716,2.854),(.364,15.799,6.107),'ashlar')
    for j in range(4):
        h = (j+1)*.143
        b.box((0,2.263+.391*j,h*.5-.056),(4.377-.087*j,.652,h+.106),
              'stone',bevel=.024,tint=.796+.093*cos(j))
    b.box((0,7.683,.225),(4.84,8.098,.685),'paving')
    b.box((0,15.396,2.863),(4.813,8.479,6.116),'ashlar')
    walls.barrel(b,0,3.448,1.948,3.971,11.427,5.921,'vault')
    for sign in (-1,1):
        b.box((sign*2.188,7.677,2.816),(.481,7.403,5.979),'ashlar')
        with b.transform((sign*1.875,5.073,3.814),-sign*pi/2):
            walls.lantern(b,0,0,0)
    for i,y in enumerate((3.981,7.639,10.993)):
        walls.voussoirs(b,0,y,3.448,1.847,.266,.216,23,'stone',Random(83+i))
        for sign in (-1,1):
            civic.pillar(b,sign*1.94,y-.106,.519,2.957,.129)
    with b.transform((0,11.093,.563)):
        civic.entry(b,2.211,2.971,-.061,'timber')
        inner_walls.rosette(b,(0,-.156,3.728),.447)
    garrison.courses(b,33.61,-.051,5.916)
    rng = Random(594)
    b.box((0,19.362,2.866),(33.582,.529,6.123),'ashlar')
    with b.transform((0,19.631,0),pi):
        for i in range(11):
            walls.arched_inset(b,(i-5)*2.768,-.004,1.956,.383,1.747,rng,False,True)
    put(b,'Tribunal  •  Open portico',0,7.268,col=HALL)
    for s in (-1,1):
        point_light('Tribunal  •  Entry',58,(1,.542,.241),(X+s*1.246,Y+12.341,3.814),
                    .211,DETAIL)


def hall_bay(width,h,key):
    b = Batch()
    for j in range(3):
        base = j*h
        garrison.window(b,width,base,h,.564 if j<2 else .438,81+key*379+j,
                        'ashlar' if j!=1 else 'plaster',shutters=j==1 and key==1)
        b.box((0,-.033,base+h-.046),(width,.222,.107),'stone',tint=.853)
        if j==0:
            b.box((0,-.043,base+.799),(width,.173,.114),'stone')
        if j==1:
            for s in (-1,1):
                b.box((s*.581,-.109,base+.949),(.152,.319,.348),'stone',
                      rot=(.34,0,0),bevel=.014)
    if key==2:
        b.cyl((width*.423,-.138,.083),(width*.423,-.138,h*3-.844),.083,'copper',8)
        for z in (1.237,5.791,9.843):
            b.box((width*.423,-.055,z),(.177,.351,.096),'iron',bevel=.007)
    return limestone(b,'Tribunal  •  Recessed window bay')


def command(turret):
    entrance_hall()
    base = 5.911
    floor = 4.113
    top = base+3*floor
    width,depth,cy = 33.6,19.6,17.068
    b = Batch()
    b.box((0,0,(base+top)*.5),(width-.735,depth-.735,top-base),'char',tint=.258)
    b.box((0,0,base+.022),(width,depth,.153),'stone')
    b.box((0,0,top+.013),(width,depth,.166),'paving')
    bays = [hall_bay(2.8,floor,k) for k in range(3)]
    rng = Random(629)
    for j in range(4):
        a = pi*.5*j
        w,d = (width,depth) if j%2==0 else (depth,width)
        for i in range(round(w/2.8)):
            xx = (i+.5)*2.8-w*.5
            key = 0 if j==0 and abs(xx)<2 else (j+i*7)%3
            x = xx*cos(a)+d*.5*sin(a)
            y = xx*sin(a)-d*.5*cos(a)
            put(bays[key],'Tribunal  •  Officers’ rooms',x,cy+y,base,a,HALL)
        with b.transform(rot=a):
            garrison.courses(b,w,-d*.5,top-.293)
            parapet(b,w,-d*.5,top+.085,136+j)
            for s in (-1,1):
                civic.corner(b,s*w*.5,-d*.5,base,top,.622,837+j,cut=.776)
    for sign in (-1,1):
        x = 11.216*sign
        b.box((x,-depth*.5,12.045),(.429,.372,12.206),'stone',bevel=.024)
        b.box((x,-depth*.5,6.262),(.771,.625,.613),'sandstone',bevel=.041)
    for s in (-1,1):
        b.beam((s*2.15,-9.833,9.044),(s*2.15,-11.043,10.293),.234,.281,
               'stone',bevel=.028)
    b.box((0,-10.431,10.269),(5.644,1.671,.233),'stone',bevel=.034)
    for j in range(18):
        x = (j-8.5)*.317
        civic.pillar(b,x,-11.171,10.397,.84,.071,detail=False)
    for side in (-1,1):
        for i in range(5):
            civic.pillar(b,side*2.691,-10.887+i*.256,10.397,.84,.071,detail=False)
        b.box((side*2.69,-10.471,11.263),(.218,1.433,.13),'sandstone',bevel=.017)
    b.box((0,-11.171,11.263),(5.677,.241,.13),'sandstone',bevel=.017)
    put(b,'Tribunal  •  Crenellated hall',0,cy,col=HALL)
    for s in (-1,1):
        for t in (-1,1):
            put(turret,'Tribunal  •  Stair turret',s*16.538,cy+t*9.523,12.571,col=HALL)
    b = Batch()
    for s in (-1,1):
        inner_walls.military_standard(b,s*5.632,6.443,rng)
    put(b,'Tribunal  •  oak gate and iron guides  •  Colours',col=HALL)
    topwidth,topdepth = 18.37,13.813
    topheight = 25.551
    b = Batch()
    b.box((0,0,.5*(top+topheight)),(topwidth,topdepth,topheight-top),'ashlar')
    for j in range(4):
        with b.transform(rot=j*pi/2):
            w,d = (topwidth,topdepth) if j%2==0 else (topdepth,topwidth)
            y = -d*.5
            count = 5 if j%2==0 else 4
            for i in range(count):
                x = w*((i+.5)/count-.5)
                if j==0 and i==2:
                    # The projecting clock case carries the dial above the
                    # battlements with room for the hands to clear the string course.
                    b.box((0,y-.193,22.472),(3.247,.641,3.741),'ashlar',bevel=.051)
                    for z in (20.653,24.389):
                        b.box((0,y-.293,z),(3.527,.791,.226),'stone',bevel=.037)
                    for side in (-1,1):
                        b.beam((1.169*side,y,19.742),(1.169*side,y-.473,20.61),
                               .224,.214,'stone',bevel=.022)
                    continue
                walls.arched_inset(b,x,y-.023,20.497,1.103,2.318,rng,
                                   rng.random()<.21)
                walls.arched_inset(b,x,y-.023,23.669,.384,.917,rng,False,True)
            garrison.courses(b,w,y,23.239)
            parapet(b,w,y,topheight,820+j)
    hip_roof(b,17.622,12.954,25.579,3.496)
    civic.vane(b,29.054,1.593)
    put(b,'Tribunal  •  Watch hall and slate lantern',0,cy,col=HALL)
    put(civic.clock(1.193),'Tribunal  •  Clock face',0,cy-7.441,22.586,col=HALL)
    for s in (-1,1):
        for t in (-1,1):
            put(turret,'Tribunal  •  High lookouts',s*9.083,cy+t*6.758,19.827,col=HALL)


class PatrolBoat(Workshop):
    def skiff(self,deck):
        self.box_crate((.037,-.356,deck),.768,.645,.296,.039,'oak',True)
        self.cask((.067,-1.042,deck),.288,.172,.178,opened=True,handle=True)
        self.oar((-.091,.887,.414),2.592,(.076,.081,.175))
        self.oar((.064,.968,.414),2.407,(.066,.098,-.138))
        self.coil((.062,-2.41,.483),.173,5,.011)
        self.textiles((.133,1.996,.486),.439,.338,.102,'blue',.173)


def landing():
    """A sheltered, pile-supported patrol berth and its stone landing stair."""
    w = Workshop(172)
    b = w.b
    b.box((48.283,WATER_GATE,(-5.3+GRADE)/2),(6.71,5.894,5.3+GRADE),'vault',tint=.851)
    b.box((48.287,WATER_GATE,-.113),(6.744,5.92,.173),'paving')
    b.box((48.346,WATER_GATE-2.844,.338),(6.614,.441,.747),'ashlar')
    b.box((48.338,WATER_GATE-2.844,.754),(6.799,.527,.132),'sandstone',bevel=.027)
    b.box((51.424,WATER_GATE,.332),(.441,5.839,.745),'ashlar')
    b.box((51.424,WATER_GATE,.753),(.534,5.934,.112),'sandstone',bevel=.021)
    for i in range(6):
        z = GRADE-(i+1)*.154
        b.box((49.183,-7.275+i*.374,(-5.3+z)*.5),(4.399,.402,5.3+z),
              'stone',bevel=.023,tint=w.r.uniform(.764,.941))
    dock = GRADE-.924
    # Water flows beneath both the floor and the open boat canopy.
    for j in range(7):
        y = -4.893+2.814*j
        for x in (47.82,50.524):
            w.pile(x,y,dock-.134,-4.738,LAKE,r=.144)
        b.box((49.195,y,dock-.244),(4.441,.211,.194),'timber',bevel=.017)
        b.beam((47.829,y,dock-1.475),(48.91,y,dock-.212),.174,.181,'wood')
    for x in (47.328,49.233,51.055):
        b.box((x,3.617,dock-.133),(.187,17.688,.151),'timber')
    for j in range(73):
        b.box((49.177,-5.102+.241*j,dock-.036),
              (w.r.uniform(4.294,4.398),.233,.072),'wood',bevel=.007,tint=w.r.uniform(.484,.859))
    for side in (-1,1):
        x = 52.358+side*3.286
        for j in range(4):
            y = -3.624+j*3.279
            w.pile(x,y,2.743,-4.719,LAKE,r=.131)
            b.beam((x,y,1.469),(x-side*1.276,y,2.657),.123,.169,'wood',bevel=.01)
            b.box((x,y,2.544),(.381,.311,.349),'timber',bevel=.025)
            if j<3:
                b.beam((x,y,1.727),(x,y+.828,2.679),.118,.133,'timber')
                b.beam((x,y+3.279,1.727),(x,y+2.433,2.679),.118,.133,'timber')
            b.box((52.358,y,2.661),(6.936,.147,.183),'timber')
        b.box((x,1.277,2.718),(.223,10.528,.294),'wood',bevel=.018)
    with b.transform((52.358,1.277,0)):
        civic.saddle(b,3.723,-5.457,5.457,2.892,4.463,231,'slate',sag=.031)
        for j in range(13):
            y = (j-6)*.889
            for side in (-1,1):
                b.beam((side*3.732,y,2.817),(0,y,4.351),.131,.165,'timber')
            if j in (0,12):
                b.box((0,y,3.468),(.151,.137,1.749),'wood',bevel=.009)
    w.crane((50.948,10.139,dock))
    w.coil((50.481,7.063,dock+.013),.361,6,.018)
    w.coil((50.702,-3.993,dock+.013),.236,4,.021)
    w.cask((50.118,3.753,dock),.941,.312,.164)
    w.box_crate((48.676,7.061,dock),1.073,.832,.614,.06,'wood',True)
    w.sack((48.703,7.033,dock+.609),.738,.233,.048,stripe='blue')
    for y in (-3.624,6.213):
        w.lantern((51.106,y,2.398),.515)
        b.cyl((51.106,y,2.43),(51.106,y,2.601),.014,'iron',8)
        point_light('Wharf  •  Eaves lamp',41,(1,.549,.276),
                    (X+51.106,Y+y,2.123),.185,DETAIL)
    b.rope([(50.986,6.622,dock+.067),(51.246,6.893,dock+.074),
            (51.382,7.16,dock-.039),(51.461,7.18,-1.603)],.018,'rope',6)
    put(b,'Postern  •  Pier, capstan and loading stair',col=QUAY)
    craft = PatrolBoat(237)
    craft.boat(False)
    put(craft.b,'Postern  •  Customs launch',52.197,1.474,LAKE,col=QUAY)


def well():
    w = Workshop(332)
    b = w.b
    b.cyl((0,0,-.124),(0,0,.094),2.016,'paving',n=24)
    b.cyl((0,0,.073),(0,0,.19),1.562,'stone',n=24)
    b.cyl((0,0,.18),(0,0,.291),.952,'black',n=24)
    b.cyl((0,0,.305),(0,0,.347),.944,'water',n=24)
    for n,z,h,r0,r1 in ((19,.181,.37,.915,1.273),(19,.555,.361,.927,1.283),
                        (17,.915,.174,.856,1.359)):
        for j in range(n):
            a = (j+.017+.46*sin(z*9))*tau/n
            c = a+tau*.964/n
            verts = [(r*cos(t),r*sin(t),q) for q in (z,z+h)
                     for r,t in ((r0,a),(r1,a),(r1,c),(r0,c))]
            faces = [(3,2,1,0),(4,5,6,7),*((i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4))]
            b.mesh(verts,faces,'sandstone' if n==17 else 'ashlar',tint=w.r.uniform(.711,1.11))
    for side in (-1,1):
        x = 1.433*side
        b.box((x,0,1.659),(.214,.227,3.196),'timber',bevel=.017)
        b.box((x,0,.251),(.315,.382,.323),'granite',bevel=.034)
        b.box((x,0,2.007),(.278,.354,.517),'wood',bevel=.019)
        b.beam((x,0,2.479),(x-side*.763,0,3.148),.119,.178,'timber')
    b.cyl((-1.589,0,2.089),(1.723,0,2.089),.073,'iron',12)
    b.cyl((-.849,0,2.089),(.847,0,2.089),.156,'wood',14)
    b.rope([(-.359+.72*i/324,.171*cos(tau*i/14),2.089+.171*sin(tau*i/14))
            for i in range(323)],.016,'rope',5)
    b.cyl((.352,.164,2.115),(.351,.16,1.284),.019,'rope',8)
    b.beam((1.689,0,2.093),(1.689,.193,1.706),.073,.056,'iron',bevel=.005)
    b.cyl((1.663,.193,1.706),(1.972,.193,1.706),.038,'oak',8)
    w.cask((.351,.16,.583),.546,.231,0,True,True)
    w.cask((-1.183,-.914,.112),.621,.248,.134,True,True)
    b.box((0,0,3.181),(3.618,.263,.227),'wood',bevel=.014)
    with b.transform(rot=pi/2):
        walls.cabin_roof(b,2.43,3.464,3.272,1.138)
    put(b,'Parade  •  Well, windlass and bucket',-12.418,-2.613,GRADE,-.137,DETAIL)


def duty():
    well()
    for kind,x,y,a in (('wagon',9.249,-18.309,.097),('wagon',-20.494,-2.137,3.008),
                       ('cart',-13.638,-22.109,1.387),('cart',19.773,1.255,.183),
                       ('barrels',12.575,-20.807,.098),('crates',9.446,-21.113,.174),
                       ('crates',11.754,-17.18,-.301),('crates',19.751,-.947,.216),
                       ('barrels',-17.978,-.932,-.238),('barrels',-15.479,-24.765,-.316),
                       ('crates',-12.722,-24.213,-.12),('crates',-5.522,9.596,.111),
                       ('barrels',17.817,3.613,.055),('crates',38.921,-6.936,.16),
                       ('barrels',38.114,-13.719,.584),('crates',47.561,-12.441,-.03)):
        prop(kind,X+x,Y+y,a,z=GRADE,col=DETAIL,tint=.833)
    b = Batch()
    dressing.banner(b,(0,0,0),7.351,166,True)
    b.mats = {'blue' if key=='red' else key:value for key,value in b.mats.items()}
    flag = b.data('Police  •  Parade pennant')
    for s in (-1,1):
        put(flag,'Wind flag  •  Constabulary',s*7.671,2.158,GRADE,col=DETAIL)
        put(flag,'Wind flag  •  Water tower',s*42.359,-32.472,11.451,col=DETAIL,scale=.786)
        put(flag,'Wind flag  •  Harbour',s*20.085,-32.183,WALK,col=DETAIL,scale=.729)
    b = Batch()
    rng = Random(755)
    for j in range(84):
        x = rng.choice((-4.31,4.346,-18.93,18.53,rng.uniform(-16.15,16.26)))
        y = rng.uniform(-24.11,5.395)
        depth = rng.uniform(.157,1.08)
        width = rng.uniform(.094,.418)
        level = GRADE+rng.uniform(.0008,.0024)
        outline = []
        for k in range(25):
            a = tau*k/25
            r = rng.uniform(.76,1.097)+.109*sin(3*a)
            outline.append((x+width*r*cos(a),y+depth*r*sin(a),level))
        b.face(outline,'puddle')
        for _ in range(6):
            u = rng.gauss(x,.562)
            v = rng.gauss(y,1.029)
            if rng.random()<.37:
                b.ball((u,v,GRADE+.003),(.047,.028,.021),'stone',n=5,rings=3,
                       tint=rng.uniform(.416,.96),rot=rng.uniform(0,tau))
            else:
                b.beam((u,v,GRADE+.006),(u+rng.uniform(-.104,.152),v+.107,GRADE+.007),
                       .007,.006,'straw',tint=.806)
    put(b,'Parade  •  Rain and straw',col=DETAIL)


def build():
    bridge()
    turret = bartizan()
    enceinte(turret)
    lodgings(turret)
    command(turret)
    landing()
    duty()
