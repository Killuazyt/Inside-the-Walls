"""Near settings for the Stohess newspaper table and cornmarket breakfast.
All sizes in metres. The silver, glaze, crumb and icing live on these meshes only.
"""
from math import cos, sin, atan2, exp, hypot, sqrt, pi, tau
from random import Random
from functools import lru_cache
import bpy
from materials import Graph
from life import _circle, _turn, _sheet, _strap
from inner_life import _loop, _rounded

# Reflectance, metal fraction, roughness, clear glaze, texture frequency, relief.
FINISH={
    'porcelain':((.772,.729,.643),0,.19,.362,179,.000042),
    'celadon':((.023,.115,.107),0,.213,.391,221,.000037),
    'silver':((.544,.509,.481),.929,.261,.038,273,.000077),
    'sponge':((.083,.028,.013),0,.852,0,364,.00103),
    'ganache':((.058,.014,.0065),0,.238,.267,87,.000133),
    'cherry':((.347,.007,.012),0,.179,.491,232,.000101),
    'preserve':((.144,.0043,.008),0,.227,.235,251,.000163),
    'chantilly':((.729,.646,.486),0,.424,.062,381,.000073),
    'roast':((.039,.011,.003),0,.085,.41,34,.000014),
    'sugar':((.879,.861,.789),0,.684,.034,873,.000359),
    'curd':((.763,.471,.129),0,.476,.11,256,.000111),
    'rind':((.414,.157,.026),0,.742,0,162,.000437),
    'crumb':((.663,.531,.32),0,.791,0,512,.000748),
    'crust':((.308,.113,.042),0,.617,0,226,.000923),
    'broth':((.256,.059,.011),0,.163,.28,83,.000183),
    'oil':((.56,.141,.023),0,.13,.421,74,.000042),
    'wax':((.709,.51,.29),0,.531,.039,259,.000077),
}

@lru_cache(None)
def finish(name):
    rgb,metal,rough,coat,frequency,depth=FINISH[name]
    m=bpy.data.materials.new('Supper  •  '+name.title())
    m.diffuse_color=(*rgb,1)
    m.roughness=rough
    m.metallic=metal
    m.use_nodes=True
    g=Graph(m.node_tree)
    p=g.node('TexCoord').outputs['Object']
    fine=g.noise(p,frequency,3.17,.611,.18,'Surface grain')
    broad=g.noise(p,frequency*.084,3.78,.631,.29,'Tone')
    colour=g.mul(rgb,g.node('Attribute',attribute_name='Patina').outputs['Vector'])
    texture=fine
    if name in ('crumb','sponge','crust'):
        pores=g.node('TexVoronoi',{'Vector':p,'Scale':frequency*.873,'Randomness':1.},
                     'Air pockets',feature='F1').outputs['Distance']
        variable=g.math('ADD',pores,g.math('MULTIPLY',fine,.37))
        pockets=g.math('ADD',variable,g.math('MULTIPLY',broad,.3))
        cell=g.remap(pockets,.411,.702,.196,1.)
        texture=g.math('MULTIPLY',cell,fine)
        colour=g.mul(colour,g.remap(texture,.064,.68,.313 if name=='crumb' else .093,1.385))
        colour=g.mul(colour,g.remap(broad,.314,.651,.72,1.154))
        if name=='crust':
            # Flour accumulates on the shoulders, with a darker baked shell.
            colour=g.mix(colour,(.748,.62,.47),g.remap(g.math('ADD',fine,broad),1.239,1.524,0,.91))
    elif name in ('curd','cherry','preserve','oil','broth','roast','rind'):
        colour=g.mul(colour,g.remap(broad,.241,.711,.467,1.24))
        if name in ('cherry','curd'):
            colour=g.mul(colour,g.remap(fine,.672,.794,1.,.496))
    elif name=='chantilly':
        colour=g.mul(colour,g.remap(fine,.196,.811,.627,1.042))
        colour=g.mul(colour,g.remap(broad,.27,.699,.73,1.053))
    elif name=='silver':
        scuff=g.noise(g.vmath('MULTIPLY',p,(.09,.15,2.31)),245,2,.65,.084,'Wheel polish')
        fine=g.math('ADD',g.math('MULTIPLY',fine,.563),g.math('MULTIPLY',scuff,.437))
        colour=g.mul(colour,g.remap(broad,.196,.74,.784,1.035))
    else:
        colour=g.mul(colour,g.remap(broad,.26,.714,.866,1.05))
    n=g.bump(texture,depth,.723)
    if name in ('porcelain','silver','ganache','cherry'):
        n=g.bump(broad,.000316,.254,n)
    inputs={'Base Color':colour,'Roughness':g.remap(fine,.217,.791,.735*rough,min(.97,rough*1.293)),
            'Metallic':metal,'Coat Weight':coat,'Coat Roughness':rough*.638,'Normal':n}
    if name in ('wax','chantilly','curd','cherry'):
        inputs['Subsurface Weight']=.167 if name=='wax' else .127
        inputs['Subsurface Scale']=.0028 if name=='wax' else .0012
    if name in ('roast','oil','broth'):inputs['IOR']=1.352
    shader=g.node('BsdfPrincipled',inputs,name.title())
    g.arrange(g.node('OutputMaterial',{'Surface':shader.outputs[0]}))
    return m


def support(b,offset):
    """Ray cast in the frame of the dish, including raised gilt rims."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    start=b.faces[offset][0]
    inverse=b._xf.inverted()
    mesh=BVHTree.FromPolygons([inverse@Vector(p) for p in b.verts[start:]],
                              [tuple(i-start for i in face) for face in b.faces[offset:]])
    def hit(x,y):
        co,n,_,_=mesh.ray_cast((x,y,.041),(0,0,-1),.06)
        if co is None:raise ValueError('Outside dish: '+str((x,y)))
        return co.z,Vector((0,0,1)).rotation_difference(n if n.z>0 else -n)
    return hit


def fleck(b,p,r,rng,mat,tint=1.):
    """Flattened uncut base, irregular torn face and a broken crown."""
    a=rng.uniform(-pi,pi)
    n=6 if r<.0022 else 8
    height=r*rng.uniform(.452,1.41)
    narrow=rng.uniform(.382,.922)
    angles=[tau*(j+rng.uniform(-.202,.202))/n for j in range(n)]
    rim=[(r*cos(u)*rng.uniform(.69,1.28),narrow*r*sin(u)*rng.uniform(.71,1.311)) for u in angles]
    with b.transform(p,a):
        rows=[]
        for z,extent in ((0,.703),(.294,1.),(.798,.619)):
            row=[(x*extent+r*z*.171,y*extent-.083*z*r,height*z*rng.uniform(.767,1.179)) for x,y in rim]
            rows.append(row+[row[0]])
        _sheet(b,rows,mat,tint,smooth=False)
        b.face(rows[0][:-1][::-1],mat,tint=tint)
        for j in range(n):
            b.face([rows[-1][j],rows[-1][j+1],(.067*r,-.201*r,height)],mat,tint=tint*rng.uniform(.839,1.166))


def saucer(b,large=False):
    """The raised gold edge follows the rolled rim of the porcelain."""
    n=80 if large else 68
    body=finish('porcelain')
    if large:
        shape=[(.024,.002),(.066,.002),(.067,0),(.073,0),(.074,.002),(.081,.0026),
               (.094,.0057),(.113,.0147),(.121,.0176),(.123,.0199),(.1229,.022),
               (.121,.023),(.115,.022),(.105,.0185),(.094,.0134),(.086,.01),
               (.079,.0084),(.053,.0084),(.012,.0084)]
        _turn(b,shape,body,n=n,caps=True)
        _turn(b,[(.12,.02309),(.1177,.02275)],'gold',.759,n=n)
        _turn(b,[(.099,.016),(.098,.01554)],finish('celadon'),n=n)
    else:
        shape=[(.023,.002),(.034,.0019),(.036,0),(.041,0),(.042,.0018),(.051,.0032),
               (.073,.009),(.088,.0157),(.095,.019),(.097,.0212),(.0965,.023),
               (.095,.0239),(.092,.0232),(.084,.0198),(.074,.0152),(.057,.0102),
               (.047,.0086),(.04,.0085),(.038,.0093),(.035,.0093),(.033,.008),(.014,.008)]
        _turn(b,shape,body,n=n,caps=True)
        _turn(b,[(.0947,.024),(.0928,.02356)],'gold',.763,n=n)
        _turn(b,[(.08,.0181),(.0791,.01768)],finish('celadon'),n=n)


def cutlery(b,fork=False):
    """Shallow hollow spoon or a three-tined fork. Both have flattened silver stems."""
    metal=finish('silver')
    if fork:
        # The tines and the rounded end bear on opposite shoulders of the dish.
        for k in (-1,0,1):
            y=.0056*k
            points=[(-.089,y,.024),(-.078,y,.0223),(-.06,y,.018),(-.052,y,.0175),
                    (-.046,y,.0185),(-.041,.004*k,.019)]
            b.rope(_rounded(points,1),.00123,metal,n=8)
        stem=[(-.053,.0178,.0081,.0012),(-.047,.0185,.0087,.0014),
              (-.04,.0192,.0078,.0015),(-.031,.02,.0047,.0015),(-.024,.021,.0031,.0014),
              (.042,.023,.0043,.0015),(.073,.024,.006,.0018),(.084,.0245,.0068,.0016),
              (.089,.0248,.0052,.0015),(.092,.025,.002,.0012)]
    else:
        # At 61 mm off-centre the bowl underside is in contact with the saucer.
        rows=[[(x*1.417-.029,y,z) for x,y,_ in _circle(radius,0,28)] for radius,z in (
            (.001,.0117),(.008,.0126),(.0133,.0153),(.016,.0187),(.0161,.0195),
            (.0153,.0195),(.013,.0163),(.008,.0138),(.001,.0128))]
        _sheet(b,rows,metal)
        b.face(rows[-1][:-1],metal)
        b.face(rows[0][:-1][::-1],metal)
        stem=[(-.008,.019,.005,.0012),(.001,.0195,.0036,.0013),(.014,.019,.0027,.0013),
              (.058,.022,.0039,.0013),(.075,.0255,.0054,.0017),(.083,.027,.0061,.0017),
              (.088,.0274,.0043,.0016),(.091,.0279,.0016,.001)]
    rows=[[(x,y*w,z+u*thick) for y,u,_ in _circle(1,0,12)] for x,z,w,thick in stem]
    _sheet(b,rows,metal)
    b.face(rows[0][:-1][::-1],metal)
    b.face(rows[-1][:-1],metal)
    edge=stem[-4:]
    for s in (-1,1):
        b.rope([(x,s*w*.51,z+t*.891) for x,z,w,t in edge],.00029,'brass',n=5,tint=.839)


def cup(b,p,angle,scale,full):
    body,ink=finish('porcelain'),finish('celadon')
    with b.transform(p,angle,scale):
        saucer(b)
        n=68
        profile=[(.018,.0096),(.023,.0094),(.024,.008),(.031,.008),(.032,.0096),(.031,.013),
                 (.026,.016),(.03,.018),(.038,.0234),(.046,.0327),(.052,.047),
                 (.054,.059),(.0548,.068),(.0548,.078),(.054,.09),(.0535,.099),
                 (.055,.104),(.0551,.1053),(.0544,.1061),(.0524,.106),(.0516,.105),(.051,.102),
                 (.0501,.099),(.05,.091),(.0511,.079),(.0512,.061),(.048,.049),
                 (.041,.035),(.034,.029),(.024,.024),(.009,.023)]
        _turn(b,profile,body,n=n,caps=True)
        _turn(b,[(.0551,.104),(.05527,.1053),(.0545,.1062),(.0524,.1061)],'gold',.79,n=n)
        _turn(b,[(.0543,.061),(.0547,.0656)],ink,n=n)
        _turn(b,[(.05492,.069),(.05492,.06992)],ink,n=n)
        _turn(b,[(.03139,.013),(.03,.01383)],'gold',.63,n=n)
        # Each motif sits against the curve, with a pinprick of gilt at its centre.
        for j in range(14):
            a=(j+.5)*tau/14
            with b.transform((.0546*cos(a),.0546*sin(a),.0803),a):
                for sign in (-1,1):
                    b.ball((0,.0014*sign,.0007),(.000476,.00112,.0022),ink,n=8,rings=5,
                           rot=(sign*.729,0,0))
                b.ball((.00027,0,-.00172),(.00051,.00077,.00113),'gold',n=7,rings=4)
        path=_rounded([(.051,0,.084),(.075,0,.095),(.09,0,.089),(.093,0,.075),(.086,0,.054),
                       (.068,0,.041),(.055,0,.039),(.048,0,.041)],3)
        b.rope(path,.0054,body,n=14)
        b.rope([(x,y-.0052,z) for x,y,z in path],.000658,'gold',n=7,tint=.679)
        for x,z in ((.053,.084),(.05,.041)):
            b.ball((x,0,z),(.005,.009,.007),body,n=13,rings=7)
        # Coffee forms a meniscus on the glaze, and tiny bubbles cluster along the far lip.
        h=.038+.056*full
        r=.05122 if h>.061 else .048+.0032*(h-.049)/.012
        _turn(b,[(r-.004,h-.004),(r,h-.001),(r,h+.00133),(r-.0013,h+.00062),
                 (r-.004,h+.00004),(.029,h),(.003,h)],finish('roast'),n=n,caps=True)
        rng=Random(round(1187*full))
        rows=[]
        for k in range(3):
            row=[]
            for j in range(73):
                a=tau*j/72
                w=.0031+.0016*sin(3*a)+.0007*cos(13*a)+.00047*sin(23*a+.17)
                d=(.0003,.00173,.0018+w)[k]
                row.append(((r-d)*cos(a),(r-d)*sin(a),h+(.00128,.000694,.00015)[k]))
            rows.append(row)
        _sheet(b,rows,'bread',(.588,.531,.475))
        for i in range(27):
            a=i*.052+.16+rng.uniform(-.01,.017)
            d=r-.003-rng.uniform(0,.0033)
            s=rng.uniform(.00044,.0014)
            b.ball((d*cos(a),d*sin(a),h+.00029),(s,s,s*.67),finish('roast'),
                   n=7,rings=4,tint=(3.1,4.2,1.75))
        with b.transform((0,-.0563,.00088),-.139):
            cutlery(b)


def silver_service(b,p,angle):
    metal=finish('silver')
    with b.transform(p,angle):
        n=68
        profile=[(.032,.0014),(.052,0),(.061,.0007),(.065,.004),(.067,.01),
                 (.067,.017),(.062,.02),(.06,.027),(.066,.035),(.078,.054),
                 (.084,.073),(.085,.088),(.084,.107),(.079,.13),(.068,.158),
                 (.065,.169),(.066,.184),(.069,.192),(.072,.195),(.072,.199),(.069,.201)]
        _turn(b,profile,metal,n=n,caps=True)
        for r,z in ((.0677,.011),(.0855,.086),(.0724,.1975)):
            _strap(b,r,z,.0033,'brass',.886,n=n,thickness=.0017)
        for z in (.081,.091):
            _loop(b,(0,0,z),.0851,.0851,.00087,'brass',tint=.818,n=n,sides=5)
        # A separately turned lid sits in the rolled collar, on a dark hinge.
        _turn(b,[(.044,.201),(.07,.201),(.071,.203),(.069,.206),(.064,.207),(.058,.213),
                 (.048,.222),(.031,.23),(.019,.232),(.018,.236),(.012,.239)],
              metal,n=n,caps=True)
        _strap(b,.0714,.2033,.0023,'gold',.831,n=n,thickness=.001)
        _turn(b,[(.009,.237),(.01,.241),(.016,.245),(.016,.25),(.014,.254),(.005,.259)],
              'timber',.578,n=26,caps=True)
        b.cyl((-.07,-.012,.201),(-.07,.012,.201),.0062,'brass',n=16)
        b.box((-.076,0,.2),(.022,.019,.005),metal,rot=(0,.207,0),bevel=.0014)
        b.cyl((-.037,0,.227),(-.037,0,.228),.002,'iron',n=10)
        handle=_rounded([(-.058,0,.174),(-.091,0,.19),(-.118,0,.19),(-.143,0,.169),
                         (-.136,0,.101),(-.11,0,.063),(-.072,0,.061)],3)
        b.rope(handle,.011,'timber',n=16,tint=.59)
        for z,x in ((.176,-.066),(.061,-.077)):
            b.cyl((x+.007,0,z),(x-.017,0,z+.004),.018,metal,r2=.0121,n=20,smooth=True)
            b.cyl((x-.014,0,z+.0035),(x-.018,0,z+.0044),.0129,'brass',n=20,smooth=True)
        stem=_rounded([(.056,.076,.031),(.091,.083,.03),(.114,.103,.024),
                       (.123,.152,.017),(.139,.198,.014),(.163,.213,.018)],3)
        rows=[]
        for j,(x,z,r) in enumerate(stem):
            a,c=stem[max(0,j-1)],stem[min(j+1,len(stem)-1)]
            phi=atan2(c[1]-a[1],c[0]-a[0])
            rows.append([(x-v*sin(phi),u,z+v*cos(phi)) for u,v,_ in _circle(r,0,28)])
        _sheet(b,rows,metal)
        _sheet(b,[[(x-v*sin(phi)+l*cos(phi),u,z+v*cos(phi)+l*sin(phi))
                   for u,v,_ in _circle(r-.0024,0,28)] for l in (0,-.004,-.011)],metal,.612)
        b.rope(rows[-1],.00166,'brass',n=8,tint=.762)
        b.face([(x-v*sin(phi)-.011*cos(phi),u,z+v*cos(phi)-.011*sin(phi))
                for u,v,_ in _circle(r-.0023,0,28)[:-1]],'black')


def sugar_basin(b,p):
    with b.transform(p):
        _turn(b,[(.018,0),(.032,0),(.032,.004),(.026,.007),(.045,.011),(.054,.016),
                 (.063,.034),(.071,.057),(.071,.063),(.069,.066),(.066,.065),
                 (.065,.058),(.059,.039),(.054,.026),(.051,.018),(.032,.018),(.009,.018)],
              finish('porcelain'),n=58,caps=True)
        _turn(b,[(.07112,.057),(.07112,.0584)],finish('celadon'),n=58)
        _turn(b,[(.0704,.0641),(.06904,.06612),(.067,.0655)],'gold',.696,n=58)
        # A bottom layer supports the uneven top row of broken loaf sugar.
        rng=Random(994)
        for j in range(3):
            for k in (-2,-1,0,1,2):
                for i in (-1,0,1):
                    if j==2 and ((k==2 and i>0) or (k==0 and i==-1)):continue
                    # Rotate each course just a little, keeping the cubes seated.
                    x,y=k*.0189+i*.0023,i*.0201-.0023*k
                    z=.02594+.016*j
                    b.box((x,y,z),(.017,.018,.016),finish('sugar'),
                          rot=-.115+rng.uniform(-.093,.063),bevel=rng.uniform(.0011,.0023),
                          tint=rng.uniform(.746,1.03))
        b.box((.011,.013,.074),(.017,.018,.016),finish('sugar'),rot=.24,bevel=.0017)
        b.box((-.014,.011,.073),(.014,.016,.014),finish('sugar'),rot=-.413,bevel=.0021)


def rosette(b,p,phase,scale):
    # The six lobes twist as the fluted nozzle rises and draws a curl at the tip.
    with b.transform(p,phase,scale):
        rows=[]
        for j in range(17):
            t=j/16
            z=.026*t
            rx=.0153*(.679+.423*sin(min(1,t*2.63)*pi*.613))*(1-.946*t**1.104)
            row=[]
            for i in range(43):
                a=tau*i/42
                spiral=a+1.626*t-.093*sin(5*t)
                flute=.86+.243*cos(6*a)+.027*sin(12*a+.23)
                r=rx*flute*(1+.033*cos(5*a+t))
                row.append((r*cos(spiral)+.0069*t**3,r*sin(spiral)-.0032*t**4,
                            z+.00068*sin(2*a+5*t)*sin(pi*t)))
            rows.append(row)
        _sheet(b,rows,finish('chantilly'))
        b.face(rows[-1][:-1],finish('chantilly'))


def cherry(b,p):
    with b.transform(p,(.118,-.192,.461)):
        rows=[]
        for j in range(19):
            v=pi*(j+.39)/18.78
            row=[]
            for i in range(33):
                a=tau*i/32
                r=.0129*sin(v)*(1-.037*cos(v))*(1-.049*cos(2*a)+.028*sin(3*a))
                z=.0114*(1-cos(v))-.0038*exp(-13*(pi-v)**2)+.00021*sin(3*a)*sin(v)
                row.append((r*cos(a),r*sin(a),z))
            rows.append(row)
        _sheet(b,rows,finish('cherry'))
        b.face(rows[-1][:-1],finish('cherry'),tint=.47)
        b.face(rows[0][:-1][::-1],finish('cherry'))
        b.rope(_rounded([(0,0,.018),(.001,.001,.028),(-.006,.004,.041),
                         (-.016,.008,.049),(-.024,.012,.05)]),.00082,'leaf',
               n=7,tint=(.673,.578,.168))
        b.ball((-.024,.012,.05),(.00192,.00117,.00125),'bark',n=8,rings=4)


def cake(b,p,angle):
    """One cut wedge, filled with cherries. The point has already been tasted."""
    with b.transform(p,angle):
        first=len(b.faces)
        saucer(b,True)
        plate=support(b,first)
        rng=Random(257)
        # Two cut edges, curved outer crust, small bite marks on the narrow end.
        points=[]
        for i in range(31):
            t=i/31
            points.append((-.074+.129*t,-.018-.036*t))
        for i in range(27):
            a=-.443+.886*i/27
            points.append((-.059+.126*cos(a),.126*sin(a)))
        for i in range(31):
            t=i/31
            points.append((.055-.13*t,.054-.033*t))
        for i in range(23):
            t=i/23
            points.append((-.075+.001*t+.011*abs(sin(3*pi*t))**.62+.002*sin(38*t),.021-.039*t))
        z=.00837
        underneath=[(x,y,max(z,plate(x,y)[0]-.00007)) for x,y in points]
        b.face(underneath[::-1],finish('sponge'))
        for k,(name,h) in enumerate((('sponge',.0168),('chantilly',.0087),('sponge',.0135),
                                     ('preserve',.0043),('chantilly',.0069),('sponge',.0142),('ganache',.0053))):
            # The same ring joins adjacent fillings. Avoid the dark gap between layers.
            above=[]
            for i,(x,y) in enumerate(points):
                w=(.00182*sin(x*59)+.00121*sin(y*119+k*.356)
                   +.00079*cos(y*327+x*117+k*.31)+rng.uniform(-.00049,.00049))
                if k==6:w*=.26
                if k==5 and 31<=i<58:w-=.0051*max(0.,sin(i*.96))**7
                above.append((x,y,z+h+w))
            rows=[underneath+[underneath[0]]]
            for j in range(1,4):
                row=[]
                for i,((x,y,z1),(_,_,z2)) in enumerate(zip(underneath,above)):
                    t=j/4
                    prev,nxt=points[i-1],points[(i+1)%len(points)]
                    dx,dy=nxt[0]-prev[0],nxt[1]-prev[1]
                    bulge={'sponge':.00029,'preserve':.00083,'chantilly':.00111,'ganache':.00074}[name]
                    texture=.00124 if name=='sponge' else .00048
                    scale=sin(pi*t)*(bulge+rng.uniform(-texture,texture))/hypot(dx,dy)
                    row.append((x+dy*scale,y-dx*scale,z1*(1-t)+t*z2))
                rows.append(row+[row[0]])
            rows.append(above+[above[0]])
            _sheet(b,rows,finish(name),(.986,.957,1.035) if k==2 else 1)
            # A few fruit fragments carried through the cream by the knife.
            if name in ('chantilly','preserve'):
                for side in (-1,1):
                    local=Random(1973+side*70+k)
                    for j in range(7 if name=='preserve' else 28):
                        index=local.randrange(1,30) if side<0 else local.randrange(59,88)
                        t=local.uniform(.172,.821)
                        x,y,z1=underneath[index]
                        z2=above[index][2]
                        x+=local.uniform(-.0011,.0012)
                        y+=side*.00068
                        if name=='preserve':
                            size=local.uniform(.0024,.0063)
                            b.ball((x,y,(z1+z2)*.5), (size,.00084,local.uniform(.0018,.00349)),
                                   finish('cherry'),n=11,rings=6,rot=(0,local.uniform(-.4,.4),side*.264),
                                   tint=(.216,.312,.301))
                        else:
                            size=local.uniform(.000246,.00091)
                            b.ball((x,y,z1+(z2-z1)*t), (size,.00056,size*.745),
                                   finish('sponge'),n=5,rings=3,rot=(0,local.uniform(-1.,1.),side*.264),
                                   tint=(1.482,1.71,1.657))
            z+=h
            underneath=above
        b.face(above,finish('ganache'))
        # Shaved dark chocolate on the outer arc, with a few curls on top.
        for i in range(53):
            a=rng.uniform(-.379,.374)
            r=.1261
            pos=(-.059+r*cos(a),r*sin(a),rng.uniform(.015,.067))
            b.box(pos,(.0021,rng.uniform(.003,.008),rng.uniform(.004,.013)),
                  finish('ganache'),rot=(rng.uniform(-.94,.947),.118,a),bevel=.00062,tint=rng.uniform(.47,1.231))
        for i in range(9):
            x=rng.uniform(-.052,-.022)
            y=rng.uniform(-.016,.013)
            with b.transform((x,y,z+.00224),rng.uniform(-.75,1.219)):
                rows=[]
                for j in range(16):
                    t=j/15
                    a=t*tau*1.159
                    r=.0028-.0011*t
                    rows.append([(r*cos(a),u+.0037*t,r*sin(a)) for u in (-.00151,.00151)])
                _sheet(b,rows,finish('ganache'),.704)
        for x,y,phase,size in ((.043,.026,.17,.957),(.045,-.006,-1.4,1.04),(.025,-.028,1.77,.823)):
            rosette(b,(x,y,z-.00088),phase,size)
        cherry(b,(.01,.006,z-.00087))
        for i in range(28):
            x=rng.uniform(-.091,-.073)
            y=rng.uniform(-.036,.025)
            base,tilt=plate(x,y)
            with b.transform((x,y,base-.000046),tilt):
                fleck(b,(0,0,0),rng.uniform(.00091,.00376),rng,
                      finish('sponge' if i%4 else 'chantilly'),rng.uniform(.638,1.35))
        with b.transform((.002,-.079,0),-.073):
            cutlery(b,True)


def service(model):
    """A newspaper, two coffees and a shared slice on the nearest table only."""
    b=model.b
    cup(b,(.064,-.241,0),-.427,1.056,.708)
    cup(b,(.389,.174,0),.486,.966,.464)
    cake(b,(.27,-.049,.00015),.416)
    silver_service(b,(.082,.319,0),.194)
    sugar_basin(b,(-.039,.091,.00013))
    # Keep these coordinates aligned with the settled account and embossed coins.
    for x,y in ((.219,-.271),(.296,-.296),(.247,-.319)):
        with b.transform((x,y,0)):
            _turn(b,[(.014,.00052),(.015,.00095),(.015,.00283),(.0145,.00345),
                     (.013,.00334),(.011,.00315),(.0101,.00394)],'brass',.819,n=32,caps=True)
    rng=Random(9871)
    for j in range(18):
        x=.266+rng.uniform(-.094,.105)
        y=-.179+rng.uniform(-.048,.032)
        if hypot(x-.27,y+.049)<.127:continue
        fleck(b,(x,y,-.00012),rng.uniform(.00086,.00294),rng,
              finish('sponge' if j%3 else 'crumb'),rng.uniform(.594,1.327))


def carve(b):
    """An old scale-tang bread knife, with turned rivets and a honed edge."""
    metal=finish('silver')
    rows=[]
    for x,w,h,z in ((-.012,.013,.008,.010),(.002,.0134,.0099,.01),(.016,.0113,.0097,.0099),
                    (.038,.012,.0099,.01),(.087,.014,.01,.01),(.108,.0147,.01,.01),
                    (.114,.012,.008,.01),(.116,.009,.005,.01)):
        section=[]
        for i in range(21):
            a=i*tau/20
            y=cos(a)*w
            section.append((x,y,z+h*sin(a)))
        rows.append(section)
    _sheet(b,rows,'timber',.673,(.072,.13))
    b.face(rows[0][:-1][::-1],'timber',tint=.664)
    b.face(rows[-1][:-1],'timber',tint=.622)
    for x in (.018,.062,.097):
        b.cyl((x,0,.001),(x,0,.0201),.0034,'brass',n=14)
        b.ball((x,0,.02005),(.00365,.00365,.00068),'brass',n=12,rings=4)
    b.box((-.011,0,.01),(.012,.031,.0204),metal,bevel=.0022,tint=.723)
    # The spine is thicker than the bevel. The tip just touches the board.
    rows=[]
    for x,start,end in ((-.209,.011,.012),(-.206,.006,.012),(-.197,-.003,.012),
                        (-.18,-.013,.012),(-.151,-.023,.012),(-.125,-.026,.012),
                        (-.091,-.028,.012),(-.033,-.025,.012),(-.014,-.024,.012)):
        h=.00036+.0062*(x+.209)/.195
        w=end-start
        rows.append([(x,start,h),(x,start+.12*w,h-.00014),(x,end,h+.0008),
                     (x,end,h+.0035),(x,start+.12*w,h+.00214),(x,start,h+.00036),(x,start,h)])
    _sheet(b,rows,metal,.931,smooth=False)
    b.face(rows[0][:-1][::-1],metal)
    b.face(rows[-1][:-1],metal)


def breadboard(model,p,a):
    b=model.b
    rng=Random(69)
    with b.transform(p,a):
        b.box((0,0,.015),(.48,.303,.03),'oak',bevel=.008,tint=.811)
        b.box((.29,0,.015),(.15,.081,.03),'oak',bevel=.009,tint=.796)
        with b.transform((.34,0,.0298)):
            _turn(b,[(.012,0),(.012,.00045),(.0098,.00071),(.0092,.00016)],'brass',.463,n=23)
            b.cyl((0,0,.00027),(0,0,.00033),.0099,'char',n=23)
        for j in range(31):
            x=rng.uniform(-.166,.113)
            b.cyl((x,-.091,.03001),(x+rng.uniform(-.039,.019),rng.uniform(.036,.129),.03003),
                  rng.uniform(.00014,.00031),'wood',n=4,tint=rng.uniform(.496,.92))
        with b.transform((.119,-.11,.03),-.127):
            first=len(b.faces)
            carve(b)
            blade=support(b,first)
            for j in range(4):
                x,y=-.182+.027*j,.005-.0037*j
                h,tilt=blade(x,y)
                with b.transform((x,y,h-.000037),tilt):
                    fleck(b,(0,0,0),rng.uniform(.00082,.00137),rng,finish('crumb'))
        model.bread((-.106,-.015,.03014),.293,.211,.139,2.037,
                    slices=4,tint=.812,half=True,seeds=24)
        model.bread((.013,.047,.04624),.291,.181,.131,(0,pi/2,-.187),
                    tint=.911,slice_depth=.016)
        model.bread((.047,.025,.06237),.289,.184,.133,(0,pi/2,.213),
                    tint=.839,slice_depth=.016)
        # Crumbs gather alongside the cut and the knife, with a few on the blade.
        for j in range(44):
            if j%3==0:
                x=rng.uniform(.027,.176)
                y=rng.uniform(-.092,-.073)
            elif j%3==1:
                x=rng.uniform(-.173,-.091)
                y=rng.uniform(-.133,-.084)
            else:
                x=rng.uniform(-.049,-.006)
                y=rng.uniform(-.076,.028)
            fleck(b,(x,y,.02991),.00061+.00367*rng.random()**2,rng,
                  finish('crumb' if j%4 else 'crust'),rng.uniform(.667,1.173))


def fallen_crumbs(b,height):
    # Most pieces sit in small clusters where the meal was eaten, off the board.
    rng=Random(176)
    for cx,cy,num in ((-.187,.278,10),(-.043,.318,5),(.036,.277,16),(.191,.291,8),(.28,.313,4)):
        for j in range(num):
            x=rng.gauss(cx,.021)
            y=max(.256,min(.363,rng.gauss(cy,.019)))
            r=.00076+.0041*rng.random()**2.1
            fleck(b,(x,y,height-.000067),r,rng,finish('crumb' if j%5 else 'crust'),rng.uniform(.684,1.114))


def cheese_face(b,border,pits,xyz):
    """Triangulate around open cheese eyes. Each opening returns into the cut."""
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt
    verts=[Vector(p) for p in border]
    loops=[list(range(len(verts)))]
    lines=[]
    openings=[]
    mat=finish('curd')
    for k,(x,y,rx,ry) in enumerate(pits):
        start=len(verts)
        outline=[]
        for i in range(19):
            a=tau*i/19
            u=rx*cos(a)*(1+.067*sin(3*a+k))
            v=ry*sin(a)*(1+.116*cos(2*a+k))
            outline.append((u,v))
            verts.append(Vector((x+u,y+v)))
        loops.append(list(range(start,len(verts))))
        openings.append(verts[start:])
        rows=[]
        for ratio,d in ((1.,0),(.923,.17),(.84,.54),(.62,.958),(.33,1.162),(.176,1.217)):
            row=[xyz(x+u*ratio,y+v*ratio,d*rx) for u,v in outline]
            rows.append(row+[row[0]])
        _sheet(b,rows,mat,.946)
        b.face(rows[-1][:-1],mat,tint=.754)
    for loop in loops:
        lines.extend(zip(loop,loop[1:]+loop[:1]))
    xy,_,cells,*_=delaunay_2d_cdt(verts,list(lines),loops[:1],1,.000001,False)
    def inside(v,polygon):
        crossed=0
        for j,a in enumerate(polygon):
            c=polygon[j-1]
            if (a.y>v.y)!=(c.y>v.y) and v.x<(c.x-a.x)*(v.y-a.y)/(c.y-a.y)+a.x:
                crossed+=1
        return crossed%2
    faces=[]
    for indices in cells:
        v=sum((xy[i] for i in indices),Vector((0,0)))/len(indices)
        if any(inside(v,opening) for opening in openings):continue
        faces.append(tuple(indices))
    b.mesh([xyz(u,v,0) for u,v in xy],faces,mat)


def farmhouse_cheese(b,p,angle):
    with b.transform(p,angle):
        r=.135
        z=.052
        a0,a1=-.487,.821
        arc=_circle(r,0,36,a0,a1-a0)
        low=[(0,0,0)]+arc
        b.face(low[::-1],finish('curd'))
        # The top and the broad cut face have genuine recessed eyes.
        cheese_face(b,[(x,y) for x,y,_ in low],[
            (.023,.005,.0038,.0029),(.044,.027,.003,.0027),(.075,.011,.0052,.0036),
            (.066,-.013,.00153,.0021),(.101,-.019,.0045,.003),
            (.096,-.032,.002,.0016),(.072,.052,.0036,.0027),(.101,.041,.002,.0014),
            (.113,.014,.0028,.0033),(.083,-.022,.0019,.0023)],
            lambda x,y,d:(x,y,z-d))
        c,s=cos(a1),sin(a1)
        cheese_face(b,[(0,0),(z,0),(z,r),(0,r)],[
            (.018,.015,.0028,.0031),(.039,.04,.0042,.0031),(.028,.056,.0039,.0048),
            (.012,.06,.0017,.0024),(.037,.081,.0021,.003),(.025,.095,.0054,.0076),
            (.009,.092,.0021,.0026),(.011,.122,.0029,.0034),(.038,.116,.0022,.0028)],
            lambda v,u,d:(u*c+d*s,u*s-d*c,v))
        x,y,_=arc[0]
        b.face([(0,0,0),(x,y,0),(x,y,z),(0,0,z)],finish('curd'))
        rows=[_circle(r+dr,v,36,a0,a1-a0) for dr,v in ((0,0),(.0013,.0017),
              (.0017,.006),(.0021,.025),(.0015,.048),(.00095,.051),(0,z))]
        _sheet(b,rows,finish('rind'))
        b.face([row[0] for row in rows],finish('rind'),tint=.963)
        b.face([row[-1] for row in reversed(rows)],finish('rind'),tint=.963)
        _sheet(b,[_circle(r,z+.00011,36,a0,a1-a0),_circle(r-.0032,z+.00016,36,a0,a1-a0)],
               finish('rind'),1.39)


@lru_cache(None)
def luminous_wick():
    # A translucent sheet of hot vapour rather than a solid white drop.
    m=bpy.data.materials.new('Supper  •  Laminar flame')
    m.use_nodes=True
    m.diffuse_color=(1,.324,.082,1)
    m.cycles.emission_sampling='NONE'
    g=Graph(m.node_tree)
    src=g.node('Attribute',attribute_name='Patina').outputs['Vector']
    normal=g.node('NewGeometry')
    dot=g.node('VectorMath',{0:normal.outputs['Normal'],1:normal.outputs['Incoming']},
               operation='DOT_PRODUCT').outputs['Value']
    parallel=g.math('ABSOLUTE',dot)
    veil=g.remap(parallel,.09,.91,.161,.957)
    flame=g.node('Emission',{'Color':src,'Strength':g.math('MULTIPLY',veil,3.32)},'Hot zone')
    layer=g.node('BsdfTransparent',{'Color':(.79,.759,.712)})
    out=g.node('AddShader',{0:layer.outputs[0],1:flame.outputs[0]})
    g.arrange(g.node('OutputMaterial',{'Surface':out.outputs[0]}))
    return m


def flame(b,wick,bend):
    mat=luminous_wick()
    profile=[(0,.001,(.114,.064,.052)),(.073,.0041,(.057,.113,.272)),
             (.124,.0053,(.113,.156,.386)),(.19,.0062,(.419,.163,.029)),
             (.227,.00647,(.916,.296,.026)),(.303,.00661,(1.531,.527,.083)),
             (.407,.00612,(1.662,.751,.164)),(.508,.0054,(1.736,.817,.179)),
             (.62,.00428,(1.53,.623,.134)),(.72,.0033,(1.297,.478,.086)),
             (.829,.00209,(1.018,.348,.062)),(.934,.001,(.862,.244,.029)),
             (1.,.00016,(.476,.095,.008))]
    rows=[]
    tints=[]
    for t,r,c in profile:
        rows.append([(x+bend*t*t*.657,y+.0031*t,wick+.0387*t-.0012) for x,y,_ in _circle(r,0,21)])
        tints.extend([c]*21)
    _sheet(b,rows,mat)
    b.tints[-(len(profile)-1)*21:]=tints[:-21]
    b.ball((.0029,.00094,wick+.0081),(.00141,.00117,.00171),mat,tint=(.584,.064,.004),n=7,rings=4)
    # Molten wax in the well around the wick.
    _turn(b,[(.002,wick-.014),(.014,wick-.012),(.012,wick-.011),(.002,wick-.0112)],
          finish('wax'),1.29,n=40,caps=True)
