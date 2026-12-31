"""Abandoned quarry under the east side of the royal capital. All levels in metres."""
from math import sin,cos,pi,tau,hypot,atan2
from random import Random
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'vendor'))
import json
from shapely import union_all,get_parts
from shapely.geometry import Point,Polygon,box,LineString
from inner_plan import Town,ROOT
from layout import rect
from royal_plan import disk,WELLS
from PIL import Image,ImageDraw

CX,CY=297.,-96.
RX,RY=303.,246.
FLOOR=-72.03
CHANNEL=271.667
WIDTH=4.13
SPANS=(-299,-245,-196,-140,-95,-49,9,59,111)
MAIN=WELLS[0]
STOREYS=3
PILASTERS=[(177,-147,6.26),(181,-42,7.353),(286,-148,5.35),(294,-34,5.78),
           (338,-35,4.03),(337,-146,6.36),(407,-43,7.82),(394,-232,9.47),
           (230,-201,8.24),(111,-61,9.34),(118,-181,7.19),(195,-250,8.31),
           (301,-208,5.44),(359,-191,5.31),(96,-125,7.59),(190,32,8.07),
           (129,5,6.39),(251,72,9.61),(336,7,7.12),(344,67,7.64),
           (408,44,12.18),(486,-5,7.81),(471,-91,10.77),(499,-191,9.46),
           (437,-265,8.43),(231,-295,6.43),(64,-165,8.13),(54,-58,7.011),
           (547,-128,7.76),(290,-300,8.98),(216,-92.8,2.065)]
# Distance of an irregular rock face along the outer perimeter.
def border(t,offset=0):
    lobes=1.+.028*sin(5*t)+.021*sin(7*t+.3)+.027*cos(t*3.12)+.009*sin(t*28)+.0068*cos(t*51)
    return CX+(RX*lobes+offset)*cos(t),CY+(RY*lobes+offset)*sin(t)

def outline(offset):
    return Polygon([border(i*tau/256,offset) for i in range(256)])

class UnderCity(Town):
    def __init__(self):
        super().__init__(dict(ring='Rose',name='Underground',r=.30,d=0))
        self.rng=Random(1713776)
        self.R=self.rng.uniform
        self.boundary=outline(-20)

    def street(self,coords,width):
        self.reserve(LineString(coords).buffer(width*.5,cap_style=2))

    def ordain(self):
        for x,y,r in PILASTERS:
            self.reserve(disk(x,y,r*1.42+1.703,5))
        for x,y,r in WELLS:
            self.reserve(disk(x,y,23.37 if x==237 and y==-95 else r+1.67,9))
        self.reserve(box(CHANNEL-WIDTH*.5-6.19,-450,CHANNEL+WIDTH*.5+6.31,200))
        # The central landing and first street form a close, inhabited district.
        for lo,hi in [(190,220),(245,265),(278,312)]:
            for row in (-103.37,-86.74):
                facing=pi if row<-95 else 0
                if lo==190:b=-102.82 if row<-95 else -86.91
                else:b=row
                self.front(lo,hi,b,facing,'Foundry',max(2,round((hi-lo)/7.8)),1,9.6,('shop','house','inn','workshop'))
        for x,angle in [(229,pi/2),(244,-pi/2)]:
            self.front(-182,-157,x,angle,'Masons',3,1,10.22,('house','workshop','shop'))
            self.front(-136,-119,x,angle,'Masons',2,1,10.23,('shop','house'))
            self.front(-70,-42,x,angle,'Masons',3,1,11.72,('workshop','shop','house'))
        self.front(186,219,-137.56,0,'Braziers',4,1,9.9,('house','inn','house','shop'))
        self.front(244.42,265,-134.815,0,'Braziers',2,1,11.3,('shop','house'))
        self.front(191,217,-54.4,pi,'Masons',3,0,8.2)
        exclusions=union_all(self.reserves)
        keep=[i for i,q in enumerate(self.shapes) if not exclusions.intersects(q)]
        self.lots[:]=[self.lots[i] for i in keep]
        self.shapes[:]=[self.shapes[i] for i in keep]
        for shape in self.shapes: self.reserve(shape,1.691)
        self.post=[disk(x,y,r*1.255) for x,y,r in PILASTERS]
        self.post.append(box(CHANNEL-2.1,-350,CHANNEL+2.1,162))
        # Buried drain and covered crosswalks set the remaining street widths.
        for i,x in enumerate(range(18,613,43)):
            if 199<x<283:continue
            way=[(x+7.337*sin(y/46+i*.667)+self.R(-2.6,2.61),y) for y in range(-390,201,49)]
            self.street(way,self.R(4.334,8.24))
        self.street([(235,-361),(237,-136),(237,-4),(223,187)],8.3)
        for i,y in enumerate(SPANS):
            if y==-95:
                pts=[(0,-79),(112,-88),(187,-94),(316,-95),(425,-82),(612,-126)]
            else:
                pts=[(x,y+sin(x/47+3.1*i)*3.11+self.R(-2.28,2.327)) for x in range(-31,676,61)]
            self.street(pts,9.81 if y==-95 else self.R(4.39,7.76))
        self.street([(66,38),(121,-7),(185,-68),(237,-95),(345,-163),(493,-265)],6.147)
        for g in get_parts(self.boundary.difference(union_all(self.reserves))):
            if g.area<95:continue
            if g.interiors:
                q=Polygon(g.interiors[0]).centroid
                for f in get_parts(g.difference(LineString([(q.x-144,q.y),(q.x+143,q.y)]).buffer(2.31))):
                    self.allot(f)
            else:self.allot(g)
        for h in self.lots:
            dist=hypot(h['x']-237,h['y']+95)
            close=dist<55
            if h['l']>=1:
                h['l']=2 if close and h['k']!='house' else 1
            else:h['l']=0 if dist<122 else -1
            if h['k']=='shop' and dist>86: h['k']='house'
            if h['f']==4 and self.R(0,1)<.32:h['f']=3
            h['z']='Under'
        self.audit()
        result={'site':self.site,'lots':self.lots,'courts':self.courts}
        return result

def preview(plan):
    W=1200
    art=Image.new('RGB',(W,W),'#423934')
    draw=ImageDraw.Draw(art)
    def pts(coords):
        return [(W*.5+(x-CX)*1.893,W*.5-(y-CY)*1.893) for x,y in coords]
    def poly(g,fill):
        draw.polygon(pts(g.exterior.coords),fill)
    poly(outline(-9),'#88785f')
    for p in plan['lots']:
        poly(rect(*[p[m] for m in 'xyawd']),['#b4916a','#db975d','#e6ca99','#927055'][p['l']])
    poly(box(CHANNEL-WIDTH*.5,-358,CHANNEL+WIDTH*.5,170),'#486374')
    for y in SPANS: poly(box(CHANNEL-4,y-2,CHANNEL+4,y+2),'#735f48')
    for x,y,r in PILASTERS:poly(disk(x,y,r),'#463f39')
    for x,y,r in WELLS:poly(disk(x,y,r),'#fff4dd')
    art.save(ROOT/'low_town.png')

if __name__=='__main__':
    plan=UnderCity().ordain()
    preview(plan)
    (ROOT/'Underground.json').write_text(json.dumps(plan,separators=(',',':')))

