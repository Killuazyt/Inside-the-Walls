"""Street network, parcels and frontage survey. Standalone planning pass."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'vendor'))
from shapely.geometry import Polygon, Point, LineString, box, MultiPolygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely.affinity import rotate as turn
from shapely import get_parts
from math import sin,cos,atan2,hypot,pi,tau,ceil,sqrt
from random import Random
import json
from collections import Counter
from PIL import Image,ImageDraw

CROSSINGS=(-156,-60,42,145)
ARCHES=(-156,42,145)
N_PLAZA=193
BASIN=(-45,-238,-10,-206)
# Coordinates of the civic ensemble and secondary parish buildings.
SITES=[
    (32,51,0,40,19,'minster'),
    (-126,108,-.37,32,15,'guild'),
    (151,-87,-1.0,28,14,'guild'),
    (172,127,.56,22,10,'granary'),
    (-155,-112,1.0,26,12,'granary'),
    (-200,24,2.0,14,12,'watch'),
    (70,159,pi,14,12,'watch'),
    (-80,-202,-1.6,14,12,'watch'),
]
rng=Random(845)
R=rng.uniform
lots=[]
yards=[]
scatters=[]
trees=[]
streets=[]
lot_shapes=[]
def fieldpoint(r,t):
    x,y=7+cos(t)*r,12+sin(t)*r
    x+=3.5*sin(y/38.4)+5.7*sin((x+y)/71.3)+2.6*cos(y/22.5)
    y+=5.6*cos(x/45.3)+2.9*sin(y/27.8)+4.5*sin((x-y)/49.3)
    return x,y

def local(x,y,a,u,v):
    return (x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a))

def rect(x,y,a,w,d,margin=.0):
    t=w*.5+margin
    return Polygon([local(x,y,a,u,v) for u,v in ((-t,-margin),(t,-margin),(t,d+margin),(-t,d+margin))])

def place(x,y,a,w,d,floors,kind,zone,detail):
    seed=rng.randrange(1,999999)
    lots.append(dict(x=round(x,4),y=round(y,4),a=round(a,6),w=round(w,3),d=round(d,3),f=floors,k=kind,z=zone,l=detail,s=seed))
    lot_shapes.append(rect(x,y,a,w,d))

def frontage(a,b,face,axis,depth,mode,zone):
    length=b-a
    count=max(1,round((length+.15)/9.61))
    weights=[R(.79,1.19) for _ in range(count)]
    cursor=a
    for index,size in enumerate(weights):
        width=length*size/sum(weights)
        mid=cursor+width*.5
        cursor+=width
        w=width-R(.78,1.36)
        d=depth-R(.26,1.9)
        offset=R(-.35,.27)
        main=abs(mid)<91 or 134<mid<206
        if axis=='y':
            x,y=face+offset,mid
            ang=-pi/2 if mode=='east' else pi/2
        else:
            x,y=mid,face+offset
            ang=0 if mode=='north' else pi
        floors=rng.choices((2,3,4),(43,51,6))[0]
        kind=rng.choices(('shop','house','inn','workshop','dryloft'),(24,36,12,19,9))[0]
        if zone=='Salt quay':
            kind=rng.choices(('dryloft','workshop','house','inn'),(41,25,24,10))[0]
        if zone=='Coppersmiths':
            kind=rng.choice(('house','workshop','house','workshop','inn'))
        if zone=='Cornmarket':
            kind=('shop','inn','shop','workshop','shop')[index%5]
            floors=2+int(index%3==1)
        if zone=='East quay' and -45<=y<=19:
            kind=('shop','inn','shop','house','shop','workshop')[index%6]
            floors=3 if index%2 else 2
        if zone=='East quay' and 47<y<74:
            kind='inn' if index==0 else 'shop'
        if zone=='East quay' and 148<y<190:
            kind=rng.choice(('shop','inn','shop','workshop'))
        detail=2 if (main and (-49<mid<72 or 143<mid<184)) or zone=='Cornmarket' else 1
        place(x,y,ang+R(-.014,.014),w,d,floors,kind,zone,detail)

def main_district():
    # Quay blocks follow a straight surveyed channel. They have a service lane behind.
    for a,b in ((-258,-211),(-204,-162),(-150,-117),(-111,-66),(-54,-20),(-14,14),(63,97),(103,139),(151,191)):
        frontage(a,b,7.32,'y',11.3,'east','East quay')
    for a,b in ((-203,-162),(-150,-108),(-103,-66),(-54,-12),(-6,36),(48,93),(99,139),(151,191)):
        frontage(a,b,-30.45,'y',11.94,'west','Salt quay')
    frontage(-235,-207,-51.7,'y',11.4,'west','Salt quay')
    frontage(-43,-11,-244.3,'x',10.5,'south','Salt quay')
    frontage(18,40.1,28.34,'y',10.2,'east','Cornmarket')
    frontage(7.5,32.4,62.88,'x',10.8,'north','Cornmarket')
    frontage(7.52,32.21,14.3,'x',10.2,'south','Cornmarket')
    # The ends of the market enclose the neighboring lanes. Remove overlapping
    # corners in favor of the market's long north/south shopfronts.
    for a,b in ((-95,-66),(-54,-20),(-14,0)):
        frontage(a,b,24.18,'y',10.15,'east','Coppersmiths')
    primary=[]
    for j in sorted(range(len(lots)),key=lambda j:lots[j]['z']!='Cornmarket'):
        if any(lot_shapes[j].distance(lot_shapes[q])<.31 for q in primary):
            continue
        primary.append(j)
    keep=set(primary)
    lots[:]=[lot for i,lot in enumerate(lots) if i in keep]
    lot_shapes[:]=[lot for i,lot in enumerate(lot_shapes) if i in keep]

def street_network():
    south=[(304*cos(t*pi/150),30+304*sin(t*pi/150)) for t in range(150,301)]
    limits=Polygon([(-304,217),*south,(304,217)])
    # Protect waterfront plots, garrison workshops and the approaches to the gates.
    zones=[box(-46.5,-310,22.85,250),box(-71,-263,-33,-201),
           box(-61,-301,65,-250),box(-63,190,62,250),box(20,-99,39.2,4),
           box(18,-1,39.7,78),box(31,33,76,68)]
    for x,y,ang,length,width,name in SITES:
        zones.append(rect(x,y,ang-pi/2,width,length,5.8 if name!='watch' else 4))
    lanes=[]
    def street(path,width):
        lanes.append(LineString(path).buffer(width*.5,cap_style=1,join_style=1,quad_segs=3))
        streets.append((path,width))
    for i,radius in enumerate((53,89,125,163,202,239,276)):
        path=[fieldpoint(radius,tau*m/128) for m in range(129)]
        street(path,(5.4,5.3,6.7,4.4,5.7,4.7,5.4)[i])
    for i in range(32):
        direction=tau*(i+R(-.36,.36))/32
        start=17 if i%4==0 else rng.choice([50,86]) if i%2==0 else rng.choice([119,159,161,199])
        if start>50:
            start-=5
        turn_bias=R(-.32,.32)
        path=[]
        for radius in range(start,436,12):
            a=direction+turn_bias*(radius/390)+.029*cos(radius/39+2*direction)
            path.append(fieldpoint(radius,a))
        street(path,R(3.6,6.6) if i%4 else R(6.6,8.1))
    for i,y in enumerate(CROSSINGS):
        for side in (-1,1):
            ey=R(-20,20)
            path=[(side*16,y),(side*48,y+R(-1.3,1.3)),(side*81,y+ey*.34),(side*135,y+ey)]
            street(path,6.6 if i in (0,2,3) else 5.2)
    for y in (-208,191):
        street([(-254,y+13),(-149,y+R(-18,10)),(-53,y),(55,y),(121,y-R(-13,8)),(222,y-13)],5.8)
    # Shorter streets break up long strips of wall-front warehouses.
    for x in (-283,-223,-172,-129,-63,75,114,174,229,270):
        street([(x+R(-15,15),93),(x+R(-7,7),171),(x,223)],R(4.3,6.6))
    for geo in lot_shapes:
        zones.append(geo.buffer(3.95,join_style=2))
    return limits.difference(unary_union([*lanes,*zones])).buffer(0)

def fill_block(block):
    if block.area<65: return
    block=orient(block.simplify(1.16,preserve_topology=True),sign=1)
    if block.is_empty or block.geom_type!='Polygon': return
    points=list(block.exterior.coords)
    yards.append([(round(x,2),round(y,2)) for x,y in points[:-1]])
    allowed=block.buffer(.76,join_style=2)
    seen=[]
    edges=[]
    for a,b in zip(points,points[1:]):
        length=hypot(b[1]-a[1],b[0]-a[0])
        edges.append((length,a,atan2(b[1]-a[1],b[0]-a[0])))
    edges.sort(reverse=True)
    for length,(ax,ay),angle in edges:
        if length<5.6: continue
        n=max(1,round(length/R(8.6,11.3)))
        widths=[R(.81,1.22) for _ in range(n)]
        cursor=.04
        for i,value in enumerate(widths):
            pitch=(length-.08)*value/sum(widths)
            center=cursor+pitch*.5
            cursor+=pitch
            w=min(pitch-R(.75,1.32),14.)
            if w<5.08: continue
            depth=R(9.3,13.9)
            a=angle+R(-.024,.024)
            options=[(w,depth,0),(w,depth*.78,0),(w*.84,8.1,0),
                     (w*.7,7.38,w*.15),(w*.7,7.27,-w*.15),(5.6,6.6,0)]
            if w>10:
                options.extend([(6.3,6.68,2.48),(6.3,6.68,-2.48)])
            offset=R(-.09,.3)
            for width,d,move in options:
                if width<5.05: continue
                x,y=local(ax,ay,angle,center+move,offset)
                outline=rect(x,y,a,width,d)
                if not allowed.covers(outline): continue
                if any(outline.distance(geo)<.82 for geo in seen): continue
                seen.append(outline)
                # The denser city core has taller merchant houses.
                centre=hypot(x,y)<185
                floors=rng.choices((1,2,3,4),(4,49,39,8) if centre else (9,61,28,2))[0]
                kind=rng.choices(('house','workshop','inn','shop'),(64,18,6,12))[0]
                inside=abs(x)<64 and -196<y<188
                if x>0: zone='Bell ward' if y>0 else 'Wheelwrights'
                else: zone='Mill ward' if y>0 else 'Tanners'
                place(x,y,a,width,d,floors,kind,zone,int(inside))
                break
    budget=ceil(block.area/260)
    empty=block.buffer(-.8)
    if seen:
        empty=empty.difference(unary_union([f.buffer(1.27,join_style=2) for f in seen]))
    if empty.is_empty: return
    for sub in get_parts(empty):
        if sub.area<17: continue
        p=sub.representative_point()
        if sub.area>=28 and rng.random()<.75:
            trees.append((round(p.x,3),round(p.y,3),R(5.8,12.9)))
        elif rng.random()<.53:
            scatters.append((round(p.x,3),round(p.y,3),R(1.3,2.85)))

def check(show=True):
    from shapely.strtree import STRtree
    import numpy as np
    tree=STRtree(lot_shapes)
    near=tree.query(lot_shapes,predicate='dwithin',distance=.33)
    collisions=[(int(i),int(j)) for i,j in near.T if i<j]
    print('Houses',len(lots),'covered',int(sum(s.area for s in lot_shapes)),'m²','blocks',len(yards),'trees',len(trees))
    print(Counter(h['l'] for h in lots),Counter(h['z'] for h in lots))
    print('collisions',len(collisions),collisions[:8])
    if collisions: print([(lots[i],lots[j]) for i,j in collisions[:2]])
    w=1800; scale=w/704
    image=Image.new('RGB',(w,int(scale*564)),(245,233,214))
    pen=ImageDraw.Draw(image)
    def coords(points):
        return [((x+352)*scale,(256-y)*scale) for x,y in points]
    def poly(p,col,stroke=None):
        pen.polygon(coords(p),fill=col,outline=stroke)
    for p in yards: poly(p,'#d1c09c')
    for road,width in streets:
        pen.line(coords(road),fill='#e6d8b7',width=max(1,round((width-.35)*scale)))
    poly([(-24,269),(-10,269),(-10,-238),(-45,-238),(-45,-206),(-24,-206)],'#408094')
    for y in CROSSINGS:
        poly([(-28,y-2.9),(-6,y-2.9),(-6,y+2.9),(-28,y+2.9)],'#be9976')
    for s,h in zip(lot_shapes,lots):
        col=['#a96849','#8f513d','#6c392c'][h['l']]
        poly(s.exterior.coords,col,'#633827')
        pen.line(coords(list(s.exterior.coords)[:2]),width=2,fill='#f7c475')
    for x,y,h in trees:
        poly(Point(x,y).buffer(h*.3).exterior.coords,'#5b7537')
    for x,y,a,l,wid,k in SITES:
        poly(rect(x,y,a-pi/2,wid,l).exterior.coords,'#37343e')
    wall=[(-320,235),(-320,30)]+[(320*cos(t*pi/180),30+320*sin(t*pi/180)) for t in range(180,361)]+[(320,235)]
    pen.line(coords(wall),fill='#69655e',width=round(10*scale))
    pen.line(coords([(-352,235),(352,235)]),fill='#69655e',width=round(10*scale))
    image.save(ROOT/'plan_qc.png')
    if show:
        print('Main street: ')
        for lot in lots:
            if lot['l']==2:
                print(lot['z'],lot['x'],lot['y'],round(lot['w'],2),lot['f'],lot['k'],lot['s'])

if __name__=='__main__':
    main_district()
    for block in get_parts(street_network()):
        fill_block(block)
    check()
    data={'lots':lots,'yards':yards,'trees':trees,'shrubs':scatters,'sites':SITES,'crossings':CROSSINGS}
    (ROOT/'plan.json').write_text(json.dumps(data,separators=(',',':')))
