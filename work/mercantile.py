"""Stohess • The coffee rooms, shop windows, collection counter and receiving street.

Each display is fixed to the local frame of its own frontage. The deep vaulted
arcades retain their open passage, and all public furniture is freestanding.
"""
from functools import lru_cache
from math import sin, cos, tau, pi, sqrt, atan2
from random import Random

import bpy
from mathutils import Vector
import sina_arch
import urban
from kit import Batch, instance
from photography import point_light
from life import _sheet, _turn, _strap
from inner_life import InnerWorkshop, _loop, _rounded
from inner_dress import TEA, FLORIST

WINDOWS='05  |  Display cases  ·  店铺橱窗'
COUNTER='05  |  The stationer  ·  信件与提货'
STREET='05  |  Exchange  ·  交易街'
NAME='Mercantile  •  '


def link(data,name,col,p=(0,0,0),a=0,scale=1,parent=None,tint=1):
    if isinstance(data,Batch):
        data=data.data(NAME+name)
    ob=instance(data,name,col,p,a,scale)
    ob.color=(tint,tint,tint,1)
    if parent is not None:
        ob.parent=parent
    return ob


def plate(b,p,r,mat='ceramic'):
    with b.transform(p):
        _turn(b,[(.54*r,0),(.59*r,.01),(.99*r,.023),(r,.03),(.87*r,.027),
                 (.71*r,.018),(.1*r,.017)],mat,.85,18,caps=True)
        _strap(b,r+.0006,.026,.0035,'brass',.72,n=18,thickness=.002)


def cake(b,p,r=.136):
    with b.transform(p):
        plate(b,(0,0,0),r*1.34)
        for mat,z,h,tint in (('bread',.017,.042,.843),('ceramic',.059,.009,.881),
                          ('fruit',.068,.005,(.511,.031,.01)),('bread',.073,.04,.651),
                          ('tallow',.113,.019,1.29)):
            b.cyl((0,0,z),(0,0,z+h),r,mat,n=22,r2=r*(1-.009*cos(32*z)),smooth=True,tint=tint)
        for i in range(12):
            a=tau*i/12
            x,y=r*.81*cos(a),r*.81*sin(a)
            b.ball((x,y,.136),(.022,.021,.013),'white',n=6,rings=4,tint=1.09)
            if not i%2:
                b.ball((x,y,.152),(.013,.013,.015),'fruit',n=7,rings=4,tint=(.623,.018,.005))


def tea_tin(b,p,h,r,mat):
    with b.transform(p):
        _turn(b,[(r*.93,0),(r,.009),(r,h-.029),(r*.945,h-.018),
                 (.89*r,h-.017),(.89*r,h-.006),(.87*r,h)],mat,.81,12,caps=True)
        for z in (.017,h-.044,h-.021):
            _strap(b,r+.001,z,.008,'brass',.744,n=12,thickness=.003)
        b.cyl((0,0,h-.006),(0,0,h+.009),.021,'brass',n=8,r2=.016)
        # A small cream label with an oval foil seal.
        b.box((0,-r,(h-.026)*.5),(.96*r,.008,h*.306),'white',bevel=.002,tint=(.942,.831,.61))
        b.cyl((0,-r-.004,(h-.026)*.5),(0,-r-.007,(h-.026)*.5),.168*r,'brass',n=10)


@lru_cache(None)
def stock(kind):
    """Objects on the upper shelf are shared between windows, not baked into facades."""
    b=Batch()
    if kind==0:
        cake(b,(0,0,0))
        # Thin, hollow blown-glass bell, topped by a little brass button.
        _turn(b,[(.182,.03),(.184,.051),(.175,.061),(.174,.197),(.161,.237),
                 (.127,.263),(.036,.279),(.021,.284),(.021,.281),(.035,.276),
                 (.125,.26),(.158,.234),(.171,.196),(.172,.060),(.179,.046),
                 (.179,.03)],sina_arch.crown_glass(),(.984,.995,.989),22)
        b.ball((0,0,.302),(.021,.021,.03),'brass',n=9,rings=5)
    elif kind==1:
        for j,mat in enumerate(('lacquer','copper','russet')):
            tea_tin(b,((j-1)*.162,.087 if j==1 else -.059,0),(.277,.342,.218)[j],.087,mat)
    elif kind==2:
        _turn(b,[(.108,0),(.134,.009),(.081,.018),(.024,.074),(.015,.179),
                 (.023,.208),(.012,.292),(.029,.305),(.012,.344)],'brass',.764,15,caps=True)
        for i,(z,r) in enumerate(((.079,.171),(.207,.129))):
            plate(b,(0,0,z),r)
            for j in range(7-i*2):
                a=tau*j/(7-i*2)
                x,y=r*.632*cos(a),r*.632*sin(a)
                b.ball((x,y,z+.046),(.038,.038,.027),'bread',n=8,rings=4,tint=.776+.31*cos(a))
                b.ball((x,y,z+.068),(.031,.031,.011),'ceramic',n=6,rings=3,
                       tint=(1,.56,.445) if i else (.403,.171,.081))
    elif kind==3:
        # A set of three blue-and-white porcelain jars.
        for j,scale in enumerate((.804,1.,.74)):
            with b.transform(((j-1)*.195,.045 if j==1 else -.067,0),.21*j,scale):
                _turn(b,[(.061,0),(.072,.011),(.068,.034),(.108,.139),(.101,.227),
                         (.081,.247),(.06,.251),(.063,.269),(.079,.273),
                         (.077,.291),(.031,.308),(.021,.324)],'ceramic',.94,14,caps=True)
                for r,z,h in ((.069,.022,.009),(.107,.144,.031),(.076,.282,.013)):
                    _strap(b,r+.003,z,h,'ceramic',(.025,.139,.31),n=14,thickness=.004)
                b.ball((0,0,.329),.018,'gold',n=8,rings=4)
    else:
        for j in range(4):
            with b.transform((.004*sin(j),-.024+.028*cos(j),.041*j),.064*sin(j)):
                b.box((0,0,.019),(.406,.223,.038),'white',bevel=.004,tint=(.793,.742,.591))
                for z in (.002,.039):
                    b.box((0,0,z),(.423,.236,.004),('leather','green','russet','lacquer')[j],bevel=.001)
                b.cyl((-.206,-.106,.02),(.207,-.106,.02),.021,'leather',n=8,tint=.65)
                for x in (-.171,-.145,.159):
                    b.cyl((x,-.106,.02),(x+.012,-.106,.02),.022,'brass',n=8,tint=.587)
    return b.data(NAME+'Window stock '+str(kind))


@lru_cache(None)
def fitting():
    b=Batch()
    b.cyl((0,0,.12),(0,0,.373),.013,'brass',n=10)
    _turn(b,[(.18,.036),(.178,.052),(.128,.076),(.079,.135),
             (.053,.136),(.048,.181),(.031,.198)],'copper',.827,16,caps=True)
    _strap(b,.181,.042,.014,'brass',.919,n=16)
    _turn(b,[(.042,-.119),(.078,-.088),(.091,-.047),(.078,.027),
             (.056,.051)],'light',1.032,12,caps=True)
    b.ball((0,0,-.116),(.051,.051,.018),'brass',n=10,rings=5,tint=.846)
    return b.data(NAME+'Porcelain reflector')


def cases(plan):
    # Selected shops face the active promenades. Resolve each actual host by
    # its unique survey mesh, as height and backing depth differ between lots.
    programs={9381741:(0,1,2,0),5999770:(3,4,1,3),3631846:(3,1,3,4),
              375961:(4,3,1,4),2427463:(1,2,0,3),130204:(0,1,2,0)}
    hosts={o.data.name:o for o in bpy.context.scene.objects if o.type=='MESH'
           and o.data.name.startswith('Sina · ')}
    for h in plan['lots']:
        seed=h['s']
        if seed not in programs or seed not in urban.CACHE or h['l']!=2:
            continue
        host=hosts.get(urban.CACHE[seed][0].name)
        if not host:
            continue
        # Existing crown glass transmits skylight on shadow rays. Assign at
        # object level, leaving the house mesh and its other windows intact.
        for slot in host.material_slots:
            if slot.material and slot.material.name=='clear':
                slot.link='OBJECT'
                slot.material=sina_arch.crown_glass()
        width=h['w']
        house=sina_arch.Townhouse(seed,width,h['d'],h['f'],h['k'],h['l'])
        count=max(3,round(width/4.31))
        if not count%2:count+=1
        pitch=width/count
        w=pitch-.294
        for idx,j in enumerate(i for i in range(count) if i!=count//2):
            model=Batch()
            x=(j-count//2)*pitch
            depth=house.gallery_depth
            rich=programs[seed][idx]
            for z,d in ((2.012,.507),(2.91,.811)):
                # Cleared for all of the original bottles below.
                model.box((0,.604,z),(w-.286,d,.052),'wood',bevel=.007,tint=.668)
                model.box((0,.602-d*.5,z-.012),(w-.29,.009,.012),'brass',bevel=.002,tint=.763)
            for s in (-1,1):
                model.box((s*(w/2-.167),.598,2.476),(.046,.057,.904),'wood',bevel=.006)
                model.beam((s*(w/2-.171),.638,2.636),(s*(w/2-.399),.638,2.89),
                           .029,.024,'brass',bevel=.003)
                # Fluted, gathered side curtains frame the stock, never the door.
                cloth=[]
                for row in range(15):
                    t=row/14
                    wide=w*(.177-.114*sin(pi*t)**2+.023*sin(t*8))
                    points=[]
                    for k in range(29):
                        u=k/28
                        v=1.218+.03*sin(11*u+2*t)+.061*sin(32*u+1.3*t)
                        points.append((s*(.437*w-u*wide),v,.625+2.487*t+.04*(1-t)*sin(24*u)))
                    cloth.append(points)
                _sheet(model,cloth,'sail' if rich!=4 else 'green',.804,(.759,2.494),flip=s>0)
                model.cyl((s*.441*w,1.162,1.794),(s*.369*w,1.174,1.809),.022,'rope',n=7)
                model.beam((s*.386*w,1.217,3.109),(s*.386*w,.883,2.933),
                           .018,.021,'brass',bevel=.002)
            model.cyl((-.445*w,1.217,3.109),(.445*w,1.217,3.109),.018,'brass',n=9)
            rack=link(model,'Window shelf  •  '+str(seed)+' / '+str(j+1),WINDOWS,(x,depth,0),parent=host)
            for k,m in enumerate((rich,(rich+1)%5,(rich+3)%5,(rich+2)%5)):
                u=w*(k-1.5)*.219
                link(stock(m),'Display  •  '+str(m+1),WINDOWS,(u,.582,2.038),.087*sin(seed+j+k),parent=rack)
            # Small oil light under the valance. Its reflection is subdued by
            # the glass, but the wares can still be read from the opposite walk.
            link(fitting(),'Counter light',WINDOWS,(0,.46,2.534),parent=rack)
            light=point_light('Window  •  Reflected lamplight',22 if depth else 16,(1,.702,.431),
                              (0,.46,2.484),.065,WINDOWS)
            light.parent=rack
            light.visible_transmission=False
            light.visible_glossy=False
            # The top shelf casts a deep shadow. Reflected light from the
            # back room reaches the lower bottle rack behind the curtains.
            rear=point_light('Cabinet  •  Back room',10.2 if depth else 8.8,(1,.738,.503),
                             ((idx%2-.5)*.67,1.255,2.336),.214,WINDOWS)
            rear.parent=rack
            rear.visible_transmission=False
            rear.visible_glossy=False


def parasol_folded(b):
    """Cotton gathered about a brass slider, with turned ferrule and tie tapes."""
    b.cyl((0,0,.114),(0,0,2.698),.026,'timber',n=12)
    _turn(b,[(.037,2.572),(.051,2.648),(.067,2.663),(.059,2.709),(.035,2.738),
             (.017,2.802)],'brass',.674,12,caps=True)
    for j in range(10):
        a0=tau*j/10
        rows=[]
        for i in range(27):
            t=i/26
            radius=.049+.188*t-.092*max(0,1-abs(t-.611)*3.84)
            row=[]
            for k in range(9):
                u=k/8
                a=a0+.1*tau*u+.443*t-.051*t*sin(pi*u)
                r=radius+.02*sin(pi*u)*sin(pi*t)+.031*sin(t*pi)*cos(u*tau)
                z=2.653-t*(1.317+.077*sin(pi*u)+.038*cos(4*j))
                row.append((r*cos(a),r*sin(a),z))
            rows.append(row)
        _sheet(b,rows[:-2],'sail' if j%2 else 'blue',.802,(.308,1.296))
        _sheet(b,rows[-2:],'sail' if j%2 else 'blue',.788,(.308,.054))
        _sheet(b,rows[-3:-1],'blue' if j%2 else 'canvas',.842,(.308,.054))
        b.rope(rows[-1],.004,'canvas',n=5)
        b.rope([row[0] for row in rows],.005,'rope',n=4)
        b.beam((.019*cos(a0),.019*sin(a0),2.634),
               (.156*cos(a0+.35),.156*sin(a0+.35),1.328),.014,.011,'oak')
    _strap(b,.121,1.824,.081,'leather',.881,n=21,taper=.007,thickness=.021)
    b.box((0,-.126,1.82),(.095,.014,.072),'brass',bevel=.004)
    b.box((0,-.136,1.821),(.073,.009,.055),'leather',bevel=.003)
    b.rope([(0,-.142,1.82),(.048,-.172,1.801),(.067,-.182,1.655),(.099,-.191,1.588)],
           .011,'leather',n=6)


def book(b,p,a,mat='leather'):
    with b.transform(p,a):
        b.box((0,0,.018),(.179,.231,.026),'white',bevel=.002,tint=(.919,.831,.673))
        for z in (.002,.034):
            b.box((0,0,z),(.185,.239,.004),mat,bevel=.001)
        b.cyl((-.091,-.116,.018),(-.091,.116,.018),.018,mat,n=10)
        for k in (-1,1):
            b.box((0,.102*k,.0365),(.157,.001,.001),'brass')
            b.box((.078*k,0,.0365),(.001,.205,.001),'brass')
        for i in range(3):
            b.box((0,.048-.008*i,.0368),(.08-.015*i,.0023,.001),'brass',tint=.77)
        b.rope([(.043,-.107,.015),(.046,-.133,.013),(.049,-.144,.003)],.002,'red',n=5)


def cart(b):
    """Common undercarriage for two small service trolleys. Handles point right."""
    for s in (-1,1):
        for k in (-1,1):
            x,y=.456*s,.26*k
            b.cyl((x,y,.192),(x,y,.969),.018,'brass',n=10)
            b.ball((x,y,.978),.032,'brass',n=9,rings=5)
            for z in (.276,.804):
                b.cyl((x,y,z-.043),(x,y,z+.046),.023,'iron',n=9)
        b.cyl((.454*s,-.327,.189),(.454*s,.327,.189),.015,'iron',n=8)
        for t in (-1,1):
            with b.transform((.454*s,t*.314,.189),(pi/2,0,0)):
                _strap(b,.191,0,.033,'iron',.62,n=30,thickness=.017)
                _strap(b,.172,0,.023,'brass',.697,n=30,thickness=.009)
                b.cyl((0,0,-.029),(0,0,.029),.036,'iron',n=10)
                for i in range(12):
                    x,y=cos(i*pi/6),sin(i*pi/6)
                    b.cyl((.022*x,.022*y,0),(.166*x,.166*y,0),.0061,'brass',n=6)
                for v in (-1,1):
                    b.cyl((0,0,.028*v),(0,0,.044*v),.024,'brass',n=10,r2=.018)
        b.rope(_rounded([(.456,s*.26,.829),(.568,s*.26,.98),(.692,s*.26,.988),
                         (.702,s*.211,.988)]),.015,'brass',n=8)
    b.cyl((.703,-.227,.988),(.703,.227,.988),.021,'timber',n=10,r2=.024)
    for z in (.288,.809):
        b.box((0,0,z),(.966,.566,.043),'lacquer',bevel=.011,tint=.756)
        b.box((0,0,z+.023),(.915,.523,.012),'wood',bevel=.003,tint=.646)
        for s in (-1,1):
            b.box((0,s*.273,z+.015),(.962,.017,.079),'lacquer',bevel=.004)
            b.box((s*.469,0,z+.015),(.02,.54,.079),'lacquer',bevel=.004)
            b.box((0,s*.282,z+.031),(.953,.002,.004),'gold')


def parcel(b,p,a,size=(.363,.236,.159),tint=1.):
    with b.transform(p,a):
        w,d,h=size
        b.box((0,0,h*.5),size,'sack',bevel=.006,tint=tint)
        for s in (-1,1):
            x=s*(w/2+.0007)
            b.face([(x,-d/2+.005,h-.005),(x,d/2-.005,h-.005),(x,0,h*.31)][::-s],
                   'sack',tint=.87*tint)
            b.face([(x,-d/2+.005,.004),(x,0,h*.549),(x,d/2-.005,.004)][::-s],
                   'sack',tint=.913*tint)
        for i in range(2):
            with b.transform((0,0,0),i*pi/2):
                r=(w,d)[i]/2+.0017
                b.rope([(-r,0,.004),(-r,0,h-.003),(-r+.003,0,h+.002),
                        (r-.003,0,h+.002),(r,0,h-.003),(r,0,.004)],.0026,'rope',n=6,tint=.58)
        for s in (-1,1):
            _loop(b,(s*.023,0,h+.009),.024,.01,.0025,'rope',(.328,0,.14),.619,n=11)
        b.rope([(0,0,h+.008),(-.007,.032,h+.005),(.021,.063,h+.004)],.0025,'rope',n=5)
        # Letterpress tag, corners folded down over the knot.
        with b.transform((.044,.036,h+.004),.604):
            b.box((0,0,0),(.108,.058,.001),'white',tint=(.923,.872,.713))
            for j,w0 in enumerate((.044,.055,.019)):
                b.box((.005,.013-.009*j,.00083),(w0,.002,.0004),'black')
            b.cyl((-.041,0,.001),(-.041,0,.004),.009,'russet',n=9)


@lru_cache(None)
def furnishing(key):
    t=InnerWorkshop(77)
    b=t.b
    if key=='rail':t.balustrade()
    elif key in ('chair','hat'):t.bistro_chair((0,0,0),cap=key=='hat')
    elif key=='table':t.cafe_table((0,0,0))
    elif key=='shade':
        t.parasol((0,0,0))
        # Faded green panels with fine cream seams, on the same ten brass ribs.
        canvas=b.mats['canvas']
        green=b.mats.setdefault('green',len(b.mats))
        for i,slot in enumerate(b.slots):
            if slot!=canvas:continue
            center=sum((Vector(b.verts[j]) for j in b.faces[i]),Vector())/len(b.faces[i])
            if int((atan2(center.y,center.x)+tau)*10/tau)%2:
                b.slots[i]=green
                b.tints[i]=(.916,1.323,1.66)
    elif key=='closed':parasol_folded(b)
    elif key=='service':
        cart(b)
        t.silver_pot((.291,.045,.838),-.831)
        t.pottery((.109,.075,.838),.163,.071,-.61,'jug','ceramic',1.073)
        t.pottery((.12,-.101,.838),.091,.084,.488,'bowl','ceramic',1.03)
        t.textiles((.19,-.067,.317),.372,.226,.14,'canvas',-.04)
        for i in range(4):
            plate(b,(-.231,-.021,.317+i*.018),.167)
        for i in range(3):
            t.pottery((.256,-.059,.457+i*.032),.093,.073,.16,'bowl','ceramic',1.02)
    elif key=='china':
        t.demitasse((-.184,-.136,0),.972,-1.937,.157)
        t.demitasse((.216,.184,0),.938,.292,.627)
        t.pastry((.17,-.157,.001),-.432,False)
        t.pottery((-.177,.207,0),.181,.056,.751,'jug','ceramic',1.072)
    elif key=='letters':
        t.demitasse((-.179,.189,0),1.018,1.846,.556)
        book(b,(.111,-.187,.001),-.223,'green')
        b.box((-.154,-.117,.002),(.143,.101,.003),'white',rot=.271,tint=(.95,.877,.713))
        b.cyl((-.154,-.117,.003),(-.154,-.117,.006),.019,'russet',n=11)
        b.cyl((.279,-.083,.006),(.299,.108,.006),.005,'lacquer',n=8)
        b.cyl((.279,-.083,.006),(.277,-.102,.006),.004,'brass',n=7,r2=.0003)
    elif key=='luggage':
        cart(b)
        t.luggage((.043,.013,.843),-.012,.978)
        parcel(b,(-.219,.041,.317),.023,(.347,.326,.212),.741)
        parcel(b,(.196,.027,.317),-.071,(.389,.281,.173),1.071)
        parcel(b,(.197,.031,.49),.031,(.331,.264,.172),.816)
        parcel(b,(.076,.036,1.234),.067,(.392,.27,.152),1.217)
    elif key=='bag':t.luggage((0,0,.002),0,.493)
    return b.data(NAME+key)


def terrace(i,x,y,a,tint):
    parent=link(furnishing('rail'),'Terrace  •  Screens',TEA,(x,y,.015),a,tint=tint)
    def piece(key,u,v,z=0,angle=0):
        return link(furnishing(key),'Terrace  •  '+key,TEA,(u,v,z),angle,parent=parent,tint=tint)
    # The chair backs face away from each table. Off-centre chairs have been
    # pulled out just enough for someone to come and go without moving a screen.
    left=-1.112+.114*sin(1.73*i)
    v=.073+.127*cos(i)
    piece('table',left,v)
    piece('closed' if i in (1,7) else 'shade',left,v,angle=.38*i)
    piece('china' if i in (1,3,8) else 'letters',left,v,.761,.771*i)
    piece('chair',left-.748,v+.069,angle=1.44+.117*sin(i))
    piece('chair' if i%2 else 'hat',left+.134,v-.764,angle=pi+.269*cos(i))
    if i in (1,3,7):
        piece('chair',left+.661,v+.31,angle=-1.133)
    if i in (1,4,7):
        cart=piece('service',1.099,.017,angle=-.176+i*.035)
        link(stock(2 if i!=4 else 0),'Dessert trolley  •  Cake stand',TEA,(-.193,-.018,.838),parent=cart)
    else:
        right=1.141-.097*cos(2*i)
        y1=-.083-.143*sin(.781*i)
        piece('table',right,y1)
        piece('letters' if i in (2,3) else 'china',right,y1,.761,.283*i)
        piece('chair',right+.737,y1+.137,angle=-1.492+.163*sin(i))
        piece('chair',right-.128,y1+.775,angle=.287)
        if i in (2,6):
            piece('chair',right-.418,y1-.681,angle=2.599)
            piece('bag',right-.418,y1-.681,.472,2.573)
    return parent


def invoice(b,p=(0,0,0),a=0,scale=1,seed=0,settled=False):
    """A narrow ruled account slip with a station mark, tally and pen flourish."""
    r=Random(921+seed)
    with b.transform(p,a,scale):
        b.box((0,0,.00014),(.094,.151,.00028),'white',tint=(.879,.819,.674))
        if settled:
            # The three coins belong to this table alone. Keep the ink below their feet.
            from inn import AccountPen
            pen=AccountPen(b,lambda x,y:(x*.001,y*.001,.00035))
            for y,weight in ((65,.52),(42,.98),(39,.41),(-18,.54),(-37,.81),(-64,.45)):
                pen.stroke([(-39,y),(39,y)],weight,1.12,'russet')
            for x in (-27,19):
                pen.stroke([(x,-18),(x,39)],.54,1.27,'russet')
            pen.write('Stohess',-23.6,47,13.1,1.09,9)
            for j,(qty,name) in enumerate((('2','Kaffee'),('1','Torte'))):
                y=26-16*j
                pen.write(qty,-36,y,8,.88,j)
                pen.write(name,-23,y,9.7,.91,4+j)
                pen.write(qty,26,y,8.41,.84,7+j)
            pen.write('Summa',-24,-32,10.6,.883,7)
            pen.write('3',26,-32,9.1,1.01,2)
            pen.stroke([(23,-34),(35,-33)],.679)
            # A worn rosette stamp, handwritten day and a clerk's initial with a long tail.
            def ring(radius,lobes=0):
                return [(-30+(radius+lobes*cos(6*t))*cos(t),
                         -51+(radius+lobes*cos(6*t))*sin(t)) for t in (tau*i/60 for i in range(61))]
            pen.stroke(ring(8.14),.921,.831,'russet')
            pen.stroke(ring(4.51,1.92),1.31,1.01,'russet')
            pen.stroke([(-31,-50),(-29,-52)],1.83,.921,'russet')
            pen.write('8 Mai',-15,-55,7.3,.783,19)
            pen.write('B.',17,-55,11.61,1.08,21)
            flourish=[(18,-55),(10,-58),(22,-58),(39,-56),(34,-53),(31,-59),(36,-60)]
            pen.stroke(_rounded(flourish,2),.836)
            return
        def mark(x,y,w,h=.0008,material='black',tint=.827):
            u,v=x+w,y+h
            b.face([(x,y,.00046),(u,y,.00046),(u,v,.00046),(x,v,.00046)],material,tint=tint)
        for y in (-.064,-.046,.041,.058):
            mark(-.04,y,.08,.00061,'russet')
        for x in (-.039,.011,.028,.039):
            mark(x,-.046,.00059,.087,'russet')
        for y in (.036,.025,.014,.003,-.008,-.019,-.03):
            mark(-.038,y-.001,.076,.00037,'russet')
            if r.random()>.83:continue
            for x,n in ((-.035,r.randint(6,10)),(.017,r.randint(1,2)),(.031,1)):
                for j in range(n):
                    w=r.uniform(.00067,.0028)
                    mark(x+j*.004,y,w,r.uniform(.0012,.0046),'black',r.uniform(.59,1.14))
        for i in range(13):
            mark(-.024+.00377*i,.048,.00263,.006+sin(i)*.001,'black',.584)
        b.rope([(-.029+.00147*i,-.055+.0042*sin(i*.91)+.002*sin(i*.384),.00057)
                for i in range(39)],.00061,'black',n=4,tint=.719)
        b.cyl((-.031,.052,.00043),(-.031,.052,.00084),.00561,'russet',n=15)
        b.cyl((-.031,.052,.00084),(-.031,.052,.00098),.00321,'white',n=15,tint=(.711,.488,.345))


def check_paid():
    b=Batch()
    invoice(b,(.257,-.321,.00011),-.109,1.04,settled=True)
    # The coins were left on the tabletop in this original breakfast setting.
    for j,(x,y) in enumerate(((.219,-.271),(.296,-.296),(.247,-.319))):
        with b.transform((x,y,.004),j*.972):
            _loop(b,(0,0,0),.0084,.0084,.00042,'brass',tint=.652,n=15,sides=4)
            for s in (-1,1):
                b.rope([(0,.006,.0002),(.004*s,.001,.0002),(0,-.005,.0002)],
                       .0006,'gold',tint=.8,n=4)
            for k in range(12):
                a=k*tau/12
                b.cyl((.012*cos(a),.012*sin(a),-.0012),(.012*cos(a),.012*sin(a),-.0007),
                      .00071,'brass',n=5,tint=.8)
    link(b,'Café  •  The settled bill',TEA,(82.293-.284,-114.41-.913,.776),-pi/2)


def post_sign(b,p):
    with b.transform(p):
        b.box((0,0,0),(1.899,.072,.269),'lacquer',bevel=.012,tint=.727)
        for z in (-.114,.116):
            b.box((0,-.039,z),(1.869,.006,.009),'brass')
        for s in (-1,1):
            with b.transform((s*.656,-.039,0)):
                _loop(b,(0,0,0),.091,.091,.0045,'gold',(pi/2,0,0),n=23)
                b.box((0,0,0),(.119,.006,.079),'brass',bevel=.002)
                for k in (-1,1):
                    b.beam((.059*k,-.005,.038),(0,-.005,-.012),.005,.003,'lacquer')
                    b.beam((.059*k,-.005,-.039),(.011*k,-.005,-.004),.005,.003,'lacquer')
        # Cast lettering sits on the fascia, including the returns of the serifs.
        glyphs=[
            [(-.054,-.075),(-.054,.073),(.029,.073),(.053,.051),(.053,.015),(.024,-.006),(-.054,-.006)],
            [(-.026,-.076),(-.056,-.052),(-.06,.035),(-.039,.069),(.009,.078),
             (.048,.057),(.061,.014),(.051,-.044),(.032,-.07),(-.026,-.076)],
            [(.046,.042),(.045,.062),(.011,.078),(-.031,.068),(-.049,.047),(-.041,.018),
             (.036,-.015),(.049,-.042),(.03,-.07),(-.007,-.075),(-.049,-.059),(-.052,-.035)],
            [(-.062,.053),(-.062,.073),(.062,.073),(.062,.053)]]
        for i,strokes in enumerate(glyphs):
            x=(i-1.5)*.197
            for (u,w),(v,z) in zip(strokes,strokes[1:]):
                b.beam((x+u,-.041,w),(x+v,-.041,z),.014,.015,'gold',bevel=.002)
            if i in (0,3):
                t=x-(.054 if i==0 else 0)
                if i==3:b.box((t,-.041,0),(.016,.013,.15),'gold',bevel=.001)
                b.box((t,-.041,-.074),(.065,.013,.01),'gold',bevel=.001)


def balance(b):
    """Small parcel balance with separate stem, pans, weights and pivot."""
    _turn(b,[(.112,0),(.124,.017),(.111,.032),(.061,.041),(.034,.074),
             (.019,.109),(.016,.387),(.027,.395),(.022,.429)],'brass',.756,n=16,caps=True)
    b.ball((0,0,.444),(.019,.019,.026),'brass',n=10,rings=6)
    b.cyl((0,-.049,.386),(0,.031,.386),.016,'iron',n=10)
    b.beam((-.218,-.032,.394),(.218,-.032,.378),.011,.019,'gold',bevel=.002)
    for side in (-1,1):
        x=side*.211
        with b.transform((x,-.032,.381-side*.008)):
            _loop(b,(0,0,0),.013,.013,.0037,'brass',rot=(pi/2,0,0),n=10,sides=4)
            for i in range(3):
                a=i*tau/3
                b.cyl((0,0,-.011),(.101*cos(a),.101*sin(a),-.247),.0015,'iron',n=5)
            _turn(b,[(.019,-.282),(.084,-.268),(.108,-.247),(.104,-.244),
                     (.079,-.262),(.02,-.275)],'brass',.872,n=18,caps=True)
            if side>0:
                _turn(b,[(.032,-.272),(.034,-.266),(.031,-.224),(.013,-.219),
                         (.013,-.205)],'iron',.941,n=11,caps=True)
            else:
                b.box((0,0,-.258),(.116,.063,.01),'white',rot=.128,tint=(.91,.85,.732))
                b.cyl((0,0,-.253),(0,0,-.25),.011,'russet',n=8)


def stationer():
    """A small lockable stationer's kiosk under the exchange arcades."""
    t=InnerWorkshop(292)
    b=t.b
    for s in (-1,1):
        for k in (-1,1):
            x,y=s*.919,k*.397
            b.box((x,y,.433),(.097,.106,.897),'timber',bevel=.008)
            b.box((x,y,.097),(.105,.109,.201),'iron',bevel=.007)
            b.cyl((x,y,.912),(x,y,2.383),.033,'timber',n=12,r2=.029)
            for z in (.969,1.979,2.101,2.304):
                b.cyl((x,y,z-.021),(x,y,z+.021),.041,'brass',n=12)
            b.beam((x,y,1.983),(x-s*.32,y,2.267),.046,.04,'wood',bevel=.004)
            b.beam((x,y,2.037),(x,y-.227*k,2.261),.034,.047,'wood',bevel=.005)
        b.box((s*.913,0,.475),(.061,.792,.797),'lacquer',bevel=.006)
        b.box((0,s*.393,.474),(1.759,.044,.789),'shutter',bevel=.006,tint=.581)
    for j in (-1,0,1):
        x=j*.572
        b.box((x,-.426,.481),(.537,.031,.638),'lacquer',bevel=.013)
        b.box((x,-.445,.478),(.457,.012,.567),'shutter',bevel=.004,tint=.873)
        for k in (-1,1):
            b.box((x,-.455,.478+.28*k),(.444,.008,.008),'brass')
            b.box((x+k*.222,-.455,.478),(.008,.008,.566),'brass')
        if j:
            b.box((x,-.467,.54),(.313,.036,.108),'brass',bevel=.007,tint=.764)
            b.box((x,-.487,.54),(.246,.011,.041),'black',bevel=.004)
            b.box((x,-.509,.562),(.262,.055,.016),'brass',rot=(.397,0,0),bevel=.004,tint=.733)
        else:
            b.box((0,-.471,.478),(.336,.028,.209),'brass',bevel=.008,tint=.753)
            for k in (-1,1):
                b.beam((.16*k,-.488,.573),(0,-.488,.428),.009,.009,'iron')
                b.beam((.154*k,-.488,.384),(.031*k,-.488,.455),.009,.009,'iron')
            b.cyl((0,-.488,.429),(0,-.498,.429),.034,'russet',n=18)
    b.box((0,0,.114),(1.949,.897,.071),'lacquer',bevel=.006)
    b.box((0,-.103,.88),(2.021,1.124,.068),'timber',bevel=.01)
    b.box((0,-.101,.917),(2.069,1.129,.043),'oak',bevel=.009,tint=.689)
    b.box((0,-.671,.919),(2.043,.011,.011),'brass')
    # Letter slots behind the scale, with packets partly withdrawn.
    b.box((0,.422,1.447),(1.715,.046,.988),'timber',tint=.485)
    rng=Random(713)
    for j in range(5):
        b.box((0,.261,.954+j*.229),(1.722,.299,.027),'wood',bevel=.004,tint=.686)
        for i in range(7):
            x=(i-3)*.244
            b.box((x,.108,.954+j*.229),(.072,.008,.021),'brass',bevel=.001)
            if j==4 or rng.random()<.221:continue
            if rng.random()<.35:
                parcel(b,(x,.221,.968+j*.229),.04,(.213,.201,.144),rng.uniform(.668,1.197))
                continue
            for k in range(rng.randint(1,5)):
                b.box((x,.221+rng.uniform(-.041,.024),.979+j*.229+k*.024),
                      (.204,.21,.024),'white',rot=rng.uniform(-.102,.11),bevel=.002,
                      tint=(.761,.69,.541) if k%2 else (.524,.463,.382))
    for j in range(8):
        b.box(((j-3.5)*.244,.261,1.412),(.022,.308,.936),'wood',bevel=.002)
    with b.transform((-.455,-.316,.939),-.137):
        balance(b)
    book(b,(.006,-.374,.939),.216)
    invoice(b,(.013,-.395,.976),.036)
    b.cyl((.121,-.493,.944),(.174,-.273,.944),.0054,'lacquer',n=8)
    b.cyl((.121,-.493,.944),(.116,-.507,.944),.0049,'brass',n=7,r2=.0003)
    parcel(b,(.545,-.266,.94),.043,(.513,.377,.201),.885)
    parcel(b,(.532,-.243,1.141),-.077,(.412,.278,.14),1.081)
    # A hand-seamed copper roof and a pair of warm sconces.
    b.box((0,0,2.254),(2.252,1.422,.077),'timber',bevel=.011)
    for s in (-1,1):
        a0=[(x,s*.744,2.307) for x in (-1.147,1.147)]
        a1=[(x,s*.328,2.582) for x in (-.731,.731)]
        b.face([a0[0],a0[1],a1[1],a1[0]][::-s],'copper',.751)
        b.face([(s*1.147,-.744,2.307),(s*1.147,.744,2.307),
                (s*.731,.328,2.582),(s*.731,-.328,2.582)][::s],'copper',.784)
        b.box((0,s*.718,2.292),(2.315,.048,.068),'copper',bevel=.006)
        b.box((s*1.124,0,2.292),(.047,1.449,.068),'copper',bevel=.006)
        for i in range(9):
            u=(i-4)/4
            b.beam((1.145*u,s*.742,2.31),(.731*u,s*.328,2.583),.014,.017,'copper',bevel=.003)
        for i in (-1,0,1):
            b.beam((s*1.145,.367*i,2.31),(s*.73,.164*i,2.583),.014,.017,'copper',bevel=.003)
        with b.transform((s*.724,-.222,2.036)):
            b.cyl((0,0,.083),(0,0,.185),.008,'iron',n=8)
            b.cyl((0,0,-.157),(0,0,.036),.083,'light',n=8,r2=.104,tint=.838)
            b.cyl((0,0,.031),(0,0,.11),.129,'copper',n=8,r2=.029)
            b.cyl((0,0,-.189),(0,0,-.146),.053,'brass',n=8,r2=.098)
            for k in range(4):
                x,y=cos(k*pi/2),sin(k*pi/2)
                b.cyl((x*.085,y*.085,-.15),(x*.105,y*.105,.036),.006,'iron',n=6)
    b.box((0,0,2.593),(1.497,.678,.052),'copper',bevel=.012)
    post_sign(b,(0,-.651,2.083))
    link(b,'Post  •  Weighing letters',COUNTER,(82.97,-130.65,.008),-1.64)
    link(furnishing('luggage'),'Post  •  Parcels for collection',COUNTER,(82.836,-127.811,.011),-1.686)


def flower_order():
    """One tied bouquet hangs on a projecting hook, ready to be collected."""
    t=InnerWorkshop(529)
    b=t.b
    post=2.157
    b.box((post,-1.191,1.283),(.063,.013,.137),'iron',bevel=.004)
    for z in (1.232,1.334):
        b.cyl((post,-1.194,z),(post,-1.205,z),.006,'brass',n=7)
    b.rope(_rounded([(post,-1.188,1.301),(post,-1.514,1.301),(post,-1.553,1.32),
                     (post,-1.554,1.357)]),.008,'brass',n=7,tint=.768)
    b.beam((post,-1.195,1.242),(post,-1.445,1.302),.008,.016,'iron')
    for s in (-1,1):
        b.rope([(post,-1.522,1.315),(post+.115*s,-1.534,1.08),
                (post+.164*s,-1.544,.919),(post+.09*s,-1.54,.762)],
               .0037,'rope',n=6,tint=.671)
    with b.transform((post,-1.527,.58),(.1,.047,-.21)):
        # Overlapping creased paper with a pointed outer fold.
        paper=[]
        for i in range(11):
            u=i/10
            edge=[]
            for j in range(49):
                a=tau*(j/46)+.368
                r=.053+.106*u+.009*u*sin(6*a+u)+.0045*sin(12*a)+.008*j/48
                z=.411*u+.074*u**4*cos(2*a-.731)+.018*u*sin(a)
                edge.append((r*cos(a),r*sin(a),z))
            paper.append(edge)
        _sheet(b,paper,'sail',(.937,.768,.51),(.827,.452))
        b.rope(paper[-1],.0019,'canvas',n=4,tint=.72)
        b.rope([row[-1] for row in paper],.0024,'sack',n=4,tint=.753)
        tint=[(.94,.28,.197),(.824,.124,.081),(1,.833,.732)]
        for j in range(9):
            a=j*2.39996
            r=sqrt(j/9)*.133
            x,y=r*cos(a),r*sin(a)
            h=.54-.084*j/9
            b.cyl((x*.306,y*.306,-.078+.016*sin(j)),(x,y,h),.0041,'leaf',n=6)
            t.blossom((x,y,h),.053,(.16*sin(j),.248*cos(j),.74*j),'rose',tint[j%3])
            if j>1:
                t.foliage((x*.774,y*.774,h-.074),a+.16,.101,.043,.047,'round',.781)
        _strap(b,.103,.162,.047,'red',.671,n=24,taper=.009,thickness=.013)
        for s in (-1,1):
            loop=[]
            for i in range(25):
                a=tau*i/24
                x=s*.047*(1-cos(a))
                z=.16+.027*sin(a)+.024*(1-cos(a))
                y=-.111-.028*sin(a*.5)
                loop.append([(x,y,z),(x+s*.006,y-.003,z+.016)])
            _sheet(b,loop,'red',.898,(.017,.236))
            _sheet(b,[[(s*(.023+.05*t+.009*sin(6*t)+u),-.112+.014*t-.012*sin(6*t),.169-.192*t)
                      for u in (0,.023)] for t in (0,.17,.31,.56,.78,1)],'red',.814,(.024,.192))
        with b.transform((-.008,-.156,.095),(pi/2-.131,.134,-.119)):
            invoice(b,scale=.799,seed=74)
            b.cyl((0,.056,.001),(0,.056,.005),.006,'brass',n=9)
        b.rope([(-.02,-.108,.167),(-.015,-.147,.164),(-.001,-.151,.138)],.0022,'rope',n=5)
    link(b,'Florist  •  Collected at noon',FLORIST,(81.81,-101.96,.014),-1.61)


def menu():
    b=Batch()
    for s in (-1,1):
        with b.transform((0,s*.201,.02),(s*.172,0,0)):
            for k in (-1,1):
                b.box((.338*k,0,.559),(.048,.047,1.186),'timber',bevel=.005)
            for z in (.256,1.091):
                b.box((0,0,z),(.669,.044,.069),'wood',bevel=.005,tint=.751)
            b.box((0,0,.674),(.634,.029,.796),'soot',bevel=.004,tint=.297)
            if s>0:continue
            for z in (.314,1.031,.784):
                b.box((0,-.0157,z),(.572,.0025,.004),'canvas',tint=.741)
            ink=(.984,.937,.787)
            b.rope(_rounded([(-.122,-.018,.944),(-.108,-.018,.877),(-.049,-.018,.83),
                             (.06,-.018,.835),(.103,-.018,.944),(-.126,-.018,.944)]),
                   .0076,'white',n=5,tint=ink)
            b.rope(_rounded([(.096,-.018,.93),(.184,-.018,.928),
                             (.167,-.018,.879),(.078,-.018,.871)]),.006,'white',n=5,tint=ink)
            b.rope([(-.171,-.018,.836),(.013,-.018,.82),(.165,-.018,.836)],.005,
                   'white',n=5,tint=ink)
            for k in (-1,0,1):
                b.rope([(k*.047+.009*sin(i*.86),-.018,.963+i*.006)
                        for i in range(10)],.0039,'white',n=5,tint=ink)
            for j in range(5):
                z=.715-.079*j
                b.box((-.239,-.016,z),(.017,.002,.017),'brass',rot=(0,pi/4,0))
                # Hand marks in pale chalk, with the price set in tallies.
                for k in range(3+(j*3)%4):
                    u=-.197+.053*k
                    b.rope([(u,-.019,z-.005),(u+.009,-.019,z+.016),
                            (u+.021,-.019,z-.011),(u+.04,-.019,z+.006)],.0037,
                           'canvas',n=4,tint=.857)
                for k in range(j%3+1):
                    b.box((.202+k*.019,-.017,z),(.006,.003,.037),'canvas',rot=(0,.155,0))
    for s in (-1,1):
        b.cyl((.302*s,0,1.13),(.388*s,0,1.13),.018,'brass',n=9)
        b.rope([(.339*s,-.117,.507),(.34*s,0,.474),(.34*s,.117,.507)],.0044,'brass',n=5)
    link(b,'Café  •  Daily board',TEA,(81.293,-118.21,.009),-1.97)


def delivery():
    """Keep the crossing free. Every parcel is east of the kerb, by the covered van."""
    from touches import surface
    p=(5.84,-203.815,.012)
    a=3.33
    ground=surface(p,a)
    b=Batch()
    # Keep the existing hinged legs. Fit tapered shoes to the actual stones
    # under both feet, with pinned stays to brace the joints on the shafts.
    for s in (-1,1):
        x=.455*s
        y=3.052
        contour=[(-.048,-.062),(-.04,-.071),(.04,-.071),(.048,-.062),
                 (.048,.062),(.04,.071),(-.04,.071),(-.048,.062)]
        rows=[]
        for u,v in contour:
            low=min(-.005,ground(x+u,y+v)-.001)
            rows.append([(x+.952*u,y+.97*v,low),(x+u,y+v,low+.002),
                         (x+u,y+v,-.0027),(x+.957*u,y+.97*v,-.0007)])
        _sheet(b,rows+[rows[0]],'iron',.927,(.018,.461),smooth=False,flip=True)
        b.face([r[0] for r in reversed(rows)],'iron',.607)
        b.face([r[-1] for r in rows],'iron',.891)
        for y,z in ((3.08,.216),(3.062,.083),(2.81,.263)):
            b.cyl((.481*s,y,z),(.509*s,y,z),.014,'iron',n=10)
            b.cyl((.508*s,y,z),(.514*s,y,z),.008,'brass',n=8)
        b.beam((.5*s,3.062,.083),(.5*s,2.81,.263),.012,.021,'iron',bevel=.003)
        b.beam((.5*s,3.062,.083),(.5*s,3.08,.216),.012,.026,'iron',bevel=.003)
        b.cyl((.49*s,2.941,.176),(.51*s,2.941,.176),.011,'brass',n=8)
    # Shipment docket tied to the central front board, above the two shafts.
    x=-.456
    b.rope([(x,1.449,1.221),(x-.051,1.481,1.192),(x-.017,1.489,1.131),
            (x+.019,1.486,1.131),(x+.017,1.452,1.221)],.0046,'rope',n=6)
    b.cyl((x,1.439,1.221),(x,1.459,1.221),.014,'brass',n=8)
    with b.transform((x-.009,1.489,1.041),(pi/2,.105,pi-.043)):
        b.box((0,0,0),(.141,.224,.004),'leather',bevel=.001)
        invoice(b,(0,0,.0021),.013,1.35,11)
        b.cyl((0,.089,.003),(0,.089,.007),.009,'brass',n=8)
    link(b,'Exchange  •  Rest and waybill',STREET,p,a)
    # A valise and the unpacked books beside the warehouse landing.
    t=InnerWorkshop(944)
    b=t.b
    t.box_crate((0,0,0),.889,.608,.478,0,'wood',True)
    parcel(b,(-.173,-.009,.496),.038,(.431,.39,.258),1.04)
    parcel(b,(-.175,.018,.754),-.116,(.348,.311,.179),.743)
    t.luggage((.228,.003,.499),pi/2+.042,.71)
    t.box_crate((-.117,-.622,.001),.648,.411,.343,-.117,'oak',True)
    book(b,(-.083,-.612,.362),-.394)
    book(b,(-.061,-.625,.398),-.222,'lacquer')
    link(b,'Exchange  •  Incoming books',STREET,(8.038,-208.224,.009),-1.487)


def build(plan):
    cases(plan)
    check_paid()
    stationer()
    menu()
    flower_order()
    delivery()
