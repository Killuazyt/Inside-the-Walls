"""Trost supply headquarters and arcaded assembly yard, local dimensions in m.

Reference: the three-tier signal keep and roofed ranges around an open court
in figures 45 and 47 of A. Martín Lorenzo, pp. 26. The dimensions fit the
surveyed city block. The south road, two gates and north stair share one axis.
"""
from math import pi, sin, cos, sqrt
from random import Random
from kit import Batch, instance
import civic
import walls

CX,CY = 123.5,-430.5
COL = '04 | Trost • Garrison headquarters'
SPAN = 5.2
DEPTH = 12.2
EAVE = 12.839


def place(data, label, x, y, angle=0, z=0):
    if isinstance(data,Batch):
        data = data.data(label)
    return instance(data,label,COL,(CX+x,CY+y,z),angle)


def window(b, span, floor, height, r, seed, material, shutters=False):
    """Individual recessed arched windows, some with the lamps up."""
    rng = Random(754+seed*91)
    first = len(b.slots)
    sill = floor+height*.264
    spring = floor+height*.79-r*.65
    civic.round_window(b,span,floor,floor+height,sill,spring,r,material,seed,shutters)
    warmth=rng.random()
    if warmth<.119:
        glow = b.mats.setdefault('glow',len(b.mats))
        for i in range(first,len(b.slots)):
            if b.slots[i]==b.mats['glass']:
                if warmth<.031:
                    b.slots[i] = glow
                    b.tints[i] = (.554,.423,.315)
                else:
                    b.tints[i] = (4.832,2.494,.788)


def courses(b, width, y, z, stone='sandstone'):
    b.box((0,y,z-.107),(width,.294,.21),'stone',bevel=.026,tint=.879)
    b.box((0,y-.073,z+.024),(width,.351,.115),stone,bevel=.015)
    b.box((0,y-.019,z+.138),(width,.246,.117),stone,bevel=.019,tint=.828)


def gallery_bay(key):
    """Covered walk, exposed joists and portico. Type 0 is open to both sides."""
    b=Batch()
    rng=Random(47+key)
    r, spring, top = 2.066,3.36,5.98
    civic.arcade(b,SPAN,r,-.077,spring,top,'vault',key*13)
    for s in (-1,1):
        xx = s*(r+.209)
        b.box((xx,.309,1.543),(.494,.689,3.424),'ashlar',bevel=.031,tint=rng.uniform(.847,1.117))
        for z,w,d,h in ((.213,.644,.991,.622),(.597,.652,1.084,.133),
                        (spring-.234,.56,.869,.118),(spring-.058,.665,.955,.225)):
            b.box((xx,.284,z),(w,d,h),'stone',bevel=.026)
        b.beam((s*2.323,.067,4.943),(s*2.323,1.136,5.749),.167,.172,'timber')
        b.beam((s*2.323,2.377,5.741),(s*2.323,3.323,4.942),.167,.172,'wood')
    b.box((0,1.79,5.911),(SPAN,3.601,.152),'plank')
    for j in range(6):
        xx=SPAN*((j+.5)/6-.5)
        b.box((xx,1.794,5.714),(.153,3.549,.212),'timber',bevel=.016)
    b.box((0,.833,5.592),(SPAN,.211,.21),'wood',bevel=.012)
    y=3.421
    if key==0:
        # A cart can pass through the covered walk to the side supply courts.
        walls.barrel(b,0,spring,r,y,DEPTH,top,'vault')
        for sign in (-1,1):
            b.box((sign*(SPAN*.5+r)*.5,(DEPTH+y)*.5,top*.5-.11),
                  (SPAN*.5-r,DEPTH-y,top+.221),'ashlar')
        for k,offset in ((0,y),(pi,DEPTH)):
            with b.transform((0,offset,0),k):
                walls.voussoirs(b,0,0,spring,r-.041,.291,.203,21,'sandstone',rng)
                for sign in (-1,1):
                    b.box((sign*(r+.117),-.057,1.603),(.337,.276,3.523),'stone',bevel=.034)
    else:
        for side in (0,1):
            with b.transform((0,DEPTH if side else y,0),pi*side):
                if key in (2,5):
                    civic.gated_bay(b,SPAN,top,1.181,'ashlar',floor=.177)
                    b.box((0,-.103,.067),(3.111,.886,.237),'stone',bevel=.031)
                    b.box((0,.219,-.071),(SPAN,.417,.507),'vault')
                else:
                    b.box((0,.211,.531),(SPAN,.486,1.57),'vault',tint=.724)
                    b.box((0,.157,1.239),(SPAN,.538,.176),'stone',bevel=.021)
                    for s in (-1,1):
                        with b.transform((1.3*s,0,0)):
                            window(b,SPAN*.5,1.29,top-1.29,.513,167*side+key+12*s,'ashlar')
                            for j in range(3):
                                xx = (j-1)*.262
                                b.cyl((xx,.055,2.353),(xx,.055,4.367),.022,'iron',6)
        if key in (2,4):
            walls.lantern(b,-1.675,y-.078,3.176)
    for side in (0,1):
        with b.transform((0,DEPTH*side,0),side*pi):
            courses(b,SPAN,0,top)
            for i in range(2):
                h = (EAVE-top)*.5
                for sign in (-1,1):
                    with b.transform((sign*SPAN*.25,0,0)):
                        window(b,SPAN/2,top+h*i,h,.492 if i else .556,
                               194*key+71*sign+19*i+4*side,
                               'flaking' if i else 'ashlar',(i+key+side)%3==0)
                b.box((0,.03,top+h*(i+1)-.068),(SPAN,.213,.122),'stone',tint=.936)
            courses(b,SPAN,.012,EAVE-.211)
            for j in range(8):
                xx = SPAN*((j+.5)/8-.5)
                b.box((xx,-.131,EAVE-.449),(.136,.462,.141),'timber',bevel=.013)
            if key in (1,4):
                b.cyl((-.097,-.197,5.754),(-.097,-.197,12.444),.067,'copper',8,tint=.612)
                b.cyl((-.097,-.197,12.444),(-.097,-.574,12.716),.067,'copper',8,tint=.612)
                b.cyl((-.097,-.197,5.754),(-.097,-.512,5.554),.067,'copper',8,tint=.586)
                for z in (6.64,9.478,11.813):
                    b.box((-.097,-.118,z),(.102,.389,.066),'iron')
    # An unlit internal floor closes the reveal behind each layer of glazing.
    b.box((0,DEPTH*.5,9.364),(SPAN,DEPTH-.692,6.849),'char',tint=.239)
    return b.data('Barracks • arcade bay '+str(key))


def long_roof(length, seed):
    """Close-set tile courses, recessed attic vents and fire flues."""
    b = Batch()
    rng = Random(seed)
    half = DEPTH*.5+.51
    rise = 4.672
    civic.saddle(b,half,-length/2-.355,length/2+.355,EAVE,EAVE+rise,seed)
    for s in (-1,1):
        with b.transform((0,-s*length/2,0),0 if s==1 else pi):
            walls.prism(b,[(-6.11,EAVE-.127),(6.11,EAVE-.127),(0,EAVE+rise-.017)],
                        -.05,.335,'lime',.764)
            for j in range(3):
                xx = (j-1)*1.531
                walls.arched_inset(b,xx,-.056,EAVE+.648,.491,1.215,rng,False,True)
            b.box((0,-.032,6.229),(DEPTH,.241,13.221),'ashlar')
            courses(b,DEPTH,-.111,5.98)
            courses(b,DEPTH,-.112,EAVE-.189)
            for i in range(4):
                for z in (1.722,6.83,10.31):
                    walls.arched_inset(b,(i-1.5)*2.704,-.151,z,.751,1.572,rng,False,True)
        n = max(2,round(length/7.31))
        for j in range(n):
            x = s*4.975
            y = length*((j+.5)/n-.5)
            with b.transform((x,y,EAVE+rise*(1-abs(x)/half)-.072),s*pi/2):
                civic.rooflight(b,1.287,.826,rise/half,'timber')
    count = max(1,round(length/14))
    for i in range(count):
        x = rng.uniform(-2.11,2.243)
        y = length*((i+.613)/count-.5)
        z = EAVE+rise*(1-abs(x)/half)
        b.box((x,y,z+.454),(.732,.941,2.433),'brick')
        b.box((x,y,z+1.709),(.905,1.096,.234),'stone',bevel=.029)
        b.box((x,y,z+1.843),(.528,.764,.057),'char',tint=.389)
    return b.data('Barracks • vented tiled range')


def ranges():
    variants = [gallery_bay(i) for i in range(6)]
    long = long_roof(SPAN*10,7119)
    front = long_roof(SPAN*5,8123)
    back = long_roof(SPAN*3,8712)
    for s in (-1,1):
        for j in range(10):
            key = (j*3+s+7)%5+1
            if j in (2,7):
                key = 0
            place(variants[key],'Barracks • side gallery',s*31.2,SPAN*(j-4.5),-s*pi/2)
        place(long,'Barracks • long roof',s*(31.2+DEPTH/2),0)
        for j in range(5):
            key = (j*2+s+8)%5+1
            place(variants[key],'Barracks • south range',s*(j+1.5)*SPAN,-26,pi)
        place(front,'Barracks • south roof',s*18.2,-26-DEPTH/2,pi/2)
        for j in range(3):
            key = (j*2+6-s)%5+1
            place(variants[key],'Barracks • headquarters wing',s*(j+3.5)*SPAN,26)
        place(back,'Barracks • wing roof',s*23.4,26+DEPTH/2,pi/2)


def stair_tower():
    """The four corners of the quadrangle are joined by square stair houses."""
    b = Batch()
    rng = Random(75)
    width = 12.22
    b.box((0,0,6.316),(width,width,13.16),'vault',bevel=.093,tint=(1.121,1.111,1.063))
    b.box((0,0,14.894),(width-.231,width-.231,4.331),'ashlar',bevel=.087)
    for h,p,t,mat in ((.34,.091,.991,'granite'),(.862,.173,.166,'stone'),
                      (5.856,.109,.167,'stone'),(6.099,.172,.282,'sandstone'),
                      (12.556,.168,.252,'stone'),(12.776,.311,.232,'sandstone'),
                      (16.343,.138,.222,'stone'),(16.622,.278,.348,'sandstone'),
                      (17.046,.384,.504,'stone')):
        civic.square_course(b,width,h,t,p,mat)
    for k in range(4):
        with b.transform(rot=k*pi/2):
            y = -width/2
            civic.corner(b,width/2,y,.795,16.3,.587,k,cut=.849)
            for j in range(5):
                xx = (j-2)*2.16
                for h in (2.143,7.211,10.253,13.495):
                    if h<6 and (j==2 or k%2==0):
                        continue
                    if h<13 and j%2==1:
                        continue
                    yy = y+.105 if h>13 else y-.021
                    walls.arched_inset(b,xx,yy,h,.543 if h>13 else .392,1.719,
                                       rng,rng.random()<.087,True)
                    if h<13:
                        b.box((xx,y-.067,h+.755),(.047,.058,1.48),'iron')
            if k%2==0:
                for j in range(3):
                    xx=(j-1)*3.414
                    walls.arched_inset(b,xx,y-.027,2.01,.481,2.112,rng,False,True)
            else:
                walls.arched_inset(b,0,y-.111,.218,2.278,3.83,rng,False)
                with b.transform((0,y-.158,.214)):
                    civic.entry(b,2.188,2.651,-.066,'timber')
                    b.box((0,-.187,-.135),(2.696,.925,.278),'stone',bevel=.026)
            for j in range(10):
                b.box(((j-4.5)*1.195,y,16.119),(.241,.494,.392),'stone',bevel=.021)
    civic.spire(b,[(17.299,9.338),(17.622,8.317),(21.886,.778),(22.013,.636)],
                'tile',4,pi/4,'clay',.68)
    civic.vane(b,22.003,.673)
    return b.data('Garrison • stair tower')


def parapet(b, size_x, size_y, z):
    """Tiled service roof surrounded by a stone parapet and exterior corbels."""
    b.box((0,0,z-.121),(size_x+.39,size_y+.39,.273),'stone',bevel=.041,tint=.832)
    b.box((0,0,z+.01),(size_x-.387,size_y-.387,.058),'paving')
    for k in range(4):
        with b.transform(rot=k*pi/2):
            width,d = (size_x,size_y) if k%2==0 else (size_y,size_x)
            y=-d*.5
            b.box((0,y,z+.392),(width+.251,.553,.978),'ashlar')
            b.box((0,y,z+.928),(width+.692,.684,.179),'sandstone',bevel=.031)
            b.box((0,y-.061,z+.072),(width+.792,.734,.227),'stone',bevel=.025)
            count = round(width/.839)
            for j in range(count):
                xx = width*((j+.5)/count-.5)
                b.box((xx,y-.106,z-.358),(.263,.398,.507),'stone',bevel=.023)


def turret():
    """Small crenellated angle towers on the two setbacks of the keep."""
    b = Batch()
    b.box((0,0,3.359),(2.757,2.757,7.18),'sandstone',bevel=.079,tint=1.127)
    for z,t,p in ((.118,.214,.163),(5.223,.22,.087),(5.477,.263,.177),(6.867,.194,.124)):
        civic.square_course(b,2.757,z,t,p)
    for j in range(4):
        with b.transform(rot=j*pi/2):
            b.box((0,-1.409,4.104),(.195,.119,1.126),'black')
            b.box((0,-1.438,3.499),(.317,.261,.106),'stone',bevel=.016)
            for s in (-1,0,1):
                x=s*1.024
                b.box((x,-1.209,7.183),(.569,.423,.626),'ashlar',bevel=.021)
                b.box((x,-1.209,7.521),(.603,.461,.11),'sandstone',bevel=.013)
    return b.data('Garrison • merlon')


def armory_office():
    """The north stair and wide entry doors behind the principal arcade."""
    b=Batch()
    rng=Random(881)
    for sign in (-1,1):
        for j in range(2):
            with b.transform((sign*(1.5+j)*SPAN,26,0)):
                civic.arcade(b,SPAN,2.078,-.083,3.612,6.517,'ashlar',j+sign*17)
                for side in (-1,1):
                    b.box((side*2.349,.318,1.733),(.514,.657,3.806),'stone',bevel=.025)
                with b.transform((0,4.423,0)):
                    if j==0:
                        civic.gated_bay(b,SPAN,6.556,1.186,'ashlar',.346)
                        b.box((0,-.112,.161),(2.874,.941,.327),'stone',bevel=.027)
                        b.box((0,-.457,.031),(3.194,.935,.126),'stone',bevel=.021)
                        b.box((0,.307,.108),(SPAN,.628,.673),'vault')
                    else:
                        for k in (-1,1):
                            with b.transform((k*1.3,0,0)):
                                window(b,2.6,-.108,6.631,.589,sign*67+k,'ashlar')
                b.box((0,2.278,6.438),(SPAN,4.531,.321),'timber')
                for k in range(6):
                    b.box(((k-2.5)*.844,2.236,6.122),(.157,4.475,.237),'wood',bevel=.02)
                walls.lantern(b,-1.683,4.343,3.464)
    with b.transform((0,26,0)):
        for j in range(6):
            h = .172*(j+1)
            b.box((0,1.063+j*.493,h*.5-.087),(8.142-.196*j,1.14,h+.174),
                  'stone',bevel=.031,tint=.753+.261*rng.random())
        b.box((0,4.434,.484),(6.966,1.068,1.09),'stone')
        civic.reveal(b,10.4,-.074,7.873,-.074,3.947,3.663,3.606,'ashlar',depth=4.48,n=15)
        civic.stone_ring(b,3.885,3.663,3.609,.489,-.267,.39,'sandstone',15)
        civic.moulding(b,4.319,3.663,4.01,-.225,.083,'stone',13)
        for sign in (-1,1):
            xx = sign*4.38
            civic.pillar(b,xx,-.041,0.,3.714,.313)
            b.box((xx,.006,3.592),(1.007,.971,.252),'stone',bevel=.02)
            with b.transform((sign*4.757,-.047,3.403),scale=(.874,.518,.869)):
                walls.lantern(b,0,0,0)
        with b.transform((0,4.402,1.014)):
            b.box((0,.222,2.715),(7.905,.422,5.711),'ashlar')
            walls.arched_inset(b,0,0,.04,4.173,5.016,rng,False)
            civic.entry(b,4.121,2.976,-.119,'timber')
            for j in range(13):
                a=pi*j/12
                b.cyl((0,-.173,2.976),(2.04*cos(a),-.173,2.976+2.04*sin(a)),.038,'brass',7)
        for j in range(4):
            y = .082+1.234*j
            walls.voussoirs(b,0,y,3.663,3.751,.29,.187,29,'stone',rng,.884)
    b.box((0,38.714,3.932),(31.2,16.169,8.008),'ashlar',bevel=.088,tint=.84)
    for sign in (-1,1):
        b.box((sign*15.309,28.489,3.221),(.624,4.921,6.733),'vault')
        b.box((sign*10.4,28.489,7.211),(10.4,4.978,1.426),'ashlar')
    place(b,'Garrison • headquarters forehall',0,0)


def keep():
    armory_office()
    b=Batch()
    rng=Random(679)
    corner=turret()
    for stage,(w,d,y,base,top) in enumerate(((31.2,20.706,36.353,7.867,17.899),
                                            (21.291,14.004,36.136,18.012,23.959))):
        with b.transform((0,y,0)):
            b.box((0,0,(top+base)*.5),(w,d,top-base),'lime' if stage else 'ashlar',bevel=.097,
                  tint=(1.129,1.082,1.037))
            parapet(b,w,d,top)
            for k in range(4):
                with b.transform(rot=k*pi/2):
                    a,c=(w,d) if k%2==0 else (d,w)
                    front=-c*.5
                    courses(b,a+.491,front-.018,base+1.564)
                    count=round((a-3.819)/1.384)
                    for i in range(count):
                        x = (a-3.819)*((i+.5)/count-.5)
                        walls.arched_inset(b,x,front-.012,top-2.841,.49,1.435,rng,False,True)
                    if not stage:
                        count=round((a-4.081)/3.705)
                        for j in range(count):
                            x=(a-4.081)*((j+.5)/count-.5)
                            walls.arched_inset(b,x,front-.025,9.564,.793,2.517,rng,rng.random()<.116)
                            b.box((x,front-.107,10.548),(.766,.063,.053),'iron')
                        courses(b,a+.226,front,13.612)
                        for j in range(round(a/.519)):
                            x=a*((j+.5)/round(a/.519)-.5)
                            b.box((x,front-.111,13.339),(.206,.323,.244),'sandstone',bevel=.019)
                    if k==2 and not stage:
                        for j in range(9):
                            xx=(j-4)*3.124
                            if j==4:
                                continue
                            walls.arched_inset(b,xx,front-.041,2.203,.865,2.499,rng,j in (3,6))
                        walls.arched_inset(b,0,front-.098,.094,3.179,4.242,rng,False)
                        civic.entry(b,3.122,2.694,front-.21,'timber')
            for sx in (-1,1):
                for sy in (-1,1):
                    place(corner,'Keep • angle turret',sx*(w*.5-.94),y+sy*(d*.5-.957),z=top-4.118)
                    # A solid offset pilaster continues down to the base.
                    hh=top-4.041-base
                    b.box((sx*(w*.5-.94),sy*(d*.5-.957),base+hh*.5),
                          (2.702,2.702,hh),'sandstone',bevel=.081,tint=.962)
                    if not stage:
                        for j in range(4):
                            wid=2.875-.259*j
                            b.box((sx*(w*.5-.94),sy*(d*.5-.957),base-j*.179),
                                  (wid,wid,.191),'stone',bevel=.023,tint=.832+.069*j)
                        for dx in (-.82,0,.82):
                            x=sx*(w*.5-.94)+dx
                            b.beam((x,sy*(d/2-.077),base-1.283),(x,sy*(d/2+.317),base-.235),
                                   .297,.276,'sandstone',bevel=.029)
    place(b,'Garrison • stepped command keep',0,0)
    b=Batch()
    for x in (-5.631,5.631):
        walls.banner(b,x,25.233,13.184,7.644,1.668,rng)
    place(b,'Garrison • oak gate and iron guides • regimental colours',0,0)
    signal_tower()


def signal_tower():
    b=Batch()
    y0 = 32.938
    w=5.641
    dial=civic.clock(1.328)
    b.box((0,0,24.407),(w+.23,w+.23,1.066),'ashlar',bevel=.044)
    b.box((0,0,31.17),(w,w,3.943),'lime',bevel=.072)
    for i in range(4):
        a=i*pi/2
        with b.transform(rot=a):
            with b.transform((0,-w/2,0)):
                civic.arcade(b,w,1.395,24.85,27.363,29.529,'ashlar',34+i)
                for s in (-1,1):
                    b.box((s*(w/2-.274),-.037,28.862),(.568,.311,7.978),'sandstone',bevel=.021)
                    for z in (25.068,29.691,32.862):
                        b.box((s*(w/2-.274),-.112,z),(.679,.482,.344),'stone',bevel=.029)
        place(dial,'Garrison • synchronised dial',(w/2+.041)*sin(a),
              y0-(w/2+.041)*cos(a),a,31.36)
    for z,thick,projection in ((24.93,.387,.378),(25.146,.169,.19),(29.391,.286,.261),
                               (29.596,.161,.384),(32.903,.237,.197),(33.166,.337,.362)):
        civic.square_course(b,w,z,thick,projection)
    b.box((0,0,28.352),(4.916,.314,.461),'wood',bevel=.028)
    civic.bell(b,26.241,1.406)
    civic.spire(b,[(33.306,4.481),(33.419,4.153),(34.25,.174)],'slate',4,pi/4,'copper')
    civic.vane(b,34.24,.426)
    place(b,'Garrison • bell and time signal',0,y0)


def passage(width,depth,r,spring,high,principal):
    """An open arched carriage passage, with the leaves folded against the sides."""
    b=Batch()
    rng=Random(837 if principal else 411)
    walls.barrel(b,0,spring,r,-depth/2,depth/2,high,'vault')
    half=width*.5
    for s in (-1,1):
        b.box((s*(half+r)*.5,0,(high-.335)/2),(half-r,depth,high+.335),'ashlar')
        # Slipped iron hinges and diagonal bracing on a pair of open doors.
        if principal:
            with b.transform((s*(r-.061),-depth/2+.498,0),s*pi/2):
                for j in range(16):
                    xx=s*(j+.5)*(r-.16)/16
                    h = spring+sqrt(max(0,(r-.186)**2-(r-.16-abs(xx))**2))
                    b.box((xx,0,h*.5+.106),((r-.16)/16-.006,.107,h),'timber',
                          bevel=.01,tint=rng.uniform(.716,1.15))
                for z in (.624,1.891,spring):
                    b.box((s*(r-.18)*.5,0,z),(r-.241,.217,.141),'iron')
                b.beam((s*.161,.089,.411),(s*(r-.319),.089,spring-.118),.146,.152,'wood')
                for h in (.674,spring-.119):
                    b.cyl((0,0,h-.179),(0,0,h+.173),.197,'iron',12)
        with b.transform(rot=0 if s==1 else pi):
            y=-depth*.5
            walls.voussoirs(b,0,y,spring,r-.021,.517,.226,27,'sandstone',rng)
            walls.voussoirs(b,0,y-.077,spring,r+.468,.139,.216,29,'stone',rng,.788)
            for q in (-1,1):
                count=round(spring/.56)
                h=spring/count
                for j in range(count):
                    b.box((q*(r+.225),y-.071,h*(j+.5)),(.545,.316,h-.013),
                          'sandstone',bevel=.021,tint=rng.uniform(.819,1.167))
                b.box((q*(r+.231),y-.11,spring-.104),(.78,.611,.238),'stone',bevel=.027)
                b.box((q*(r+.228),y-.097,.328),(.746,.493,.799),'granite',bevel=.026)
                if principal:
                    walls.lantern(b,q*(r+.94),y-.108,4.47)
                    for i in range(15):
                        b.box((q*(half-.269),y-.09,.302+i*.523),(.558 if i%2 else .799,.231,.509),
                              'stone',bevel=.024,tint=rng.uniform(.778,1.106))
                else:
                    b.box((q*(half-.417),y-.043,high*.5),(.636,.191,high),'stone')
            if principal:
                for yy in (y+.413,-1.956):
                    walls.voussoirs(b,0,yy,spring,r-.054,.164,.253,23,'stone',rng,.792)
                for q in (-1,1):
                    with b.transform((q*(r-.006),-1.374,4.841),-q*pi/2):
                        walls.lantern(b,0,0,0)
    b.box((0,0,high+.172),(width+.637,depth+.445,.366),'stone',bevel=.038)
    b.box((0,0,high+.402),(width+.892,depth+.621,.149),'sandstone',bevel=.028)
    return b


def foregate():
    b=passage(10.4,DEPTH,3.681,3.724,7.842,True)
    rng=Random(113)
    b.box((0,0,12.012),(10.4,DEPTH,7.504),'ashlar',bevel=.061)
    for k in range(4):
        with b.transform(rot=k*pi/2):
            w,d = (10.4,DEPTH) if k%2==0 else (DEPTH,10.4)
            y = -d/2
            for side in (-1,1):
                civic.corner(b,w*.5*side,y,8.277,15.692,.684,61+k,cut=.627)
            for i in range(5):
                x=(i-2)*w/6
                walls.arched_inset(b,x,y-.027,9.438,.728,2.42,rng,i==1)
                b.box((x,y-.166,10.855),(.711,.075,.05),'iron')
                walls.arched_inset(b,x,y-.027,13.253,.414,1.441,rng,False,True)
            courses(b,w+.364,y,12.579)
    parapet(b,10.4,DEPTH,15.686)
    with b.transform((0,0,16.05)):
        b.box((0,0,.814),(5.794,6.171,1.717),'lime',bevel=.023)
        walls.cabin_roof(b,5.84,6.229,1.693,2.431)
        for k in (0,1):
            with b.transform(rot=k*pi):
                for i in range(4):
                    walls.arched_inset(b,(i-1.5)*1.121,-3.103,.183,.429,1.117,rng,False,True)
    place(b,'Garrison • inner gate',0,-32.1)
    b=Batch()
    for s in (-1,1):
        # The edge of each standard is picked up by the scene-wide wind rig.
        walls.banner(b,s*5.427,-38.963,12.619,7.19,1.636,rng)
    place(b,'Garrison • oak gate and iron guides • south colours',0,0)
    b=passage(12.886,2.051,3.675,3.82,7.951,False)
    for x in (-5.2,5.2):
        walls.lantern(b,x,-1.057,3.917)
        b.box((x,0,4.347),(1.591,2.487,8.853),'vault',bevel=.027)
        b.box((x,0,8.688),(1.991,2.794,.325),'sandstone',bevel=.042)
        b.ball((x,0,9.176),.426,'stone',12,8)
    place(b,'Garrison • outer portal',0,-60)


def service_house(slate=False):
    """Two-storey stores with a timber loft and external cargo beam."""
    b=Batch()
    width,length = 10.497,14.228
    h=8.162
    for i in range(2):
        mat = 'rubble' if i==0 else 'flaking'
        z=i*h/2
        b.box((0,0,z+1.959),(width,length,4.249),mat,tint=.827 if i==0 else 1.)
        b.box((0,0,z+h/2-.084),(width+.193,length+.193,.162),'timber')
        for k in (0,1):
            with b.transform(rot=k*pi):
                y=-length/2
                with b.transform((0,y,z+.082)):
                    civic.hatch(b,2.74 if i==0 else 1.914,3.018 if i==0 else 2.326,'wood')
                    for s in (-1,1):
                        with b.transform((s*3.17,0,1.171)):
                            civic.hatch(b,1.234,1.583,'shutter',opened=(k+i+s)%3==0)
                        b.box((s*1.85,-.049,1.92),(.172,.158,4.081),'timber')
                    if i:
                        b.box((0,-.389,-.014),(2.419,.835,.195),'wood',bevel=.014)
                        for s in (-1,1):
                            b.beam((s*.912,0,-.684),(s*.912,-.683,-.044),.14,.146,'timber')
                    else:
                        walls.lantern(b,1.667,-.066,2.821)
            with b.transform(rot=pi/2+k*pi):
                y=-width/2
                for j in range(5):
                    x=length*((j+.5)/5-.5)
                    with b.transform((x,y,z+1.152)):
                        civic.hatch(b,1.053,1.492,'shutter',(i+j+2*k)%4==0)
                    if j<4:
                        b.box((x+length*.1,y-.042,z+2.041),(.146,.163,h/2),'timber')
    for s in (1,-1):
        with b.transform(rot=0 if s==1 else pi):
            y=-length/2
            walls.prism(b,[(-width/2,h-.08),(width/2,h-.08),(0,h+4.618)],
                        y,y+.264,'lime',.82)
            for x in (-1.064,0,1.064):
                b.box((x,y-.037,h+1.376),(.176,.167,2.8),'wood')
            civic.loading_arm(b,9.876)
            b.box((0,y-.041,h+2.644),(2.634,.23,.195),'timber')
            for k in (-1,1):
                civic.corner(b,k*width/2,y,.11,4.037,.53,k+15,cut=.744)
                b.box((k*(width/2-.087),y,6.116),(.222,.236,4.144),'timber')
    civic.saddle(b,width*.5+.326,-length*.5-.336,length*.5+.336,h,h+4.671,
                 539 if slate else 337,'slate' if slate else 'tile')
    if slate:
        b.box((1.614,-3.213,11.703),(.887,.804,3.374),'brick')
        b.box((1.614,-3.213,13.356),(1.143,.954,.222),'stone',bevel=.029)
        b.box((1.614,-3.213,13.452),(.593,.491,.064),'char')
    return b.data('Garrison • timber storehouse')


def forecourt_range(faded=False):
    """Two smaller ranges of mess rooms, stables and guard offices."""
    b=Batch()
    rng=Random(771 if faded else 689)
    length,width=20.677,11.263
    for k in range(4):
        with b.transform(rot=k*pi/2):
            w,d=(width,length) if k%2==0 else (length,width)
            n=4 if k%2==0 else 7
            for j in range(n):
                xx = w*((j+.5)/n-.5)
                with b.transform((xx,-d/2,0)):
                    if j==n//2 and k%2:
                        civic.gated_bay(b,w/n,4.621,1.028,'vault',floor=.176)
                        b.box((0,-.078,.067),(2.551,.844,.216),'stone',bevel=.025)
                        b.box((0,.126,.047),(w/n,.309,.313),'vault')
                        walls.lantern(b,1.269,-.076,2.898)
                    else:
                        window(b,w/n,-.147,4.768,.478,j+19*k,'vault')
                    window(b,w/n,4.621,3.538,.546,j+31*k,
                           'ochre' if faded else 'flaking',rng.random()<.432)
            for h in (4.637,8.046):
                courses(b,w+.248,-d/2,h)
            civic.corner(b,w/2,-d/2,.126,8.077,.573,36+k,cut=.716)
    b.box((0,0,3.964),(width-.89,length-.89,8.187),'char',tint=.291)
    for s in (-1,1):
        with b.transform(rot=0 if s==1 else pi):
            walls.prism(b,[(-width/2,8.141),(width/2,8.141),(0,12.682)],
                        -length/2,-length/2+.242,'lime')
            for j in range(3):
                walls.arched_inset(b,(j-1)*1.891,-length/2-.03,8.976,.63,1.401,rng,False)
    civic.saddle(b,width/2+.318,-length/2-.304,length/2+.306,8.134,12.702,217)
    for sign in (-1,1):
        b.box((sign*.74,sign*5.071,12.649),(.847,.635,2.513),'brick')
        b.box((sign*.74,sign*5.071,13.907),(.996,.792,.26),'stone',bevel=.023)
        for i in range(3):
            with b.transform((sign*4.622,(i-1)*6.147,9.07),sign*pi/2):
                civic.rooflight(b,1.166,.839,.764)
    if faded:
        for i,slot in enumerate(b.slots):
            if slot in (b.mats['tile'],b.mats['clay']):
                r,g,blue=b.tints[i]
                b.tints[i]=(.612*r,.855*g,1.063*blue)
    return b.data('Garrison • mess and offices')


def enclosure():
    """Low perimeter curtain with four doors to the outer service courts."""
    b=Batch()
    portal=passage(7.282,1.791,2.331,3.281,5.989,False).data('Garrison • covered service gate')
    def run(start, end):
        mid=(start+end)/2
        length=end-start
        b.box((mid,0,1.798),(length,.853,4.026),'vault',tint=.727)
        b.box((mid,0,.317),(length,1.064,1.176),'granite',bevel=.031)
        b.box((mid,0,3.813),(length,1.118,.266),'stone',bevel=.035)
        count=round(length/6.879)
        for j in range(count+1):
            x=start+j*length/count
            b.box((x,0,2.063),(.791,1.334,4.395),'ashlar',bevel=.034)
            b.box((x,0,4.291),(.978,1.473,.219),'sandstone',bevel=.029)
    with b.transform((0,-60,0)):
        run(-60,-6.442)
        run(6.442,60)
    with b.transform((0,60,0)):
        run(-60,60)
    for s in (-1,1):
        with b.transform((s*60.5,0,0),pi/2):
            run(-60,-16.615)
            run(-9.385,9.385)
            run(16.615,60)
        for t in (-1,1):
            place(portal,'Garrison • supply gate',s*60.5,t*13,pi/2)
    place(b,'Garrison • perimeter',0,0)


def build():
    ranges()
    keep()
    foregate()
    enclosure()
    stair=stair_tower()
    depot=service_house()
    slate_depot=service_house(True)
    mess=forecourt_range()
    old_mess=forecourt_range(True)
    for s in (-1,1):
        for t in (-1,1):
            place(stair,'Garrison • corner watch',s*37.3,t*32.1,s*t*pi/2)
            place(old_mess if s*t<0 else mess,'Garrison • gate office',s*53.19,t*47.821,t*pi)
            place(depot if s<0 or t<0 else slate_depot,
                  'Garrison • warehouse',s*53.77,t*25.039,pi if t<0 else 0)
        place(old_mess,'Garrison • forecourt mess',s*31.167,-50.041,pi/2)
        place(slate_depot,'Garrison • warehouse',s*53.77,0)
        place(depot,'Garrison • rear stores',s*26.421,51.997,pi/2)
