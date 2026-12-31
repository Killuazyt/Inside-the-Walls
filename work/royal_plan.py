"""The court quarter, the west retention lake and the service streets above the mines."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'vendor'))
from math import pi,tau,atan2,sin,cos,hypot
from random import Random
from collections import Counter
from shapely import get_parts,union_all,STRtree
from shapely.geometry import Polygon,Point,LineString,box
import json
from inner_plan import Town,ROOT
from layout import rect
from PIL import Image, ImageDraw

PALACE_CENTER=93
RADIUS=884
RIVER_X=-270
CASTLE=(-295,-100)
LAKE=(-391,-190,-198,-10)
BRIDGES=(-713,-551,-407,-280,-208,12,110,187,280,392,512,663,810,897)
# x, y, radius for the actual openings through both surface and bedrock
WELLS=((237.,-95.,12.36),(329.,-91.,9.05),(237.,6.,9.86),
       (411.,-177.,10.56),(334.,-257.,7.63),(133.,-268.,7.02))
CENTRE=(0,PALACE_CENTER)

def lake():
    return box(*LAKE).buffer(-16,join_style=3).buffer(16,quad_segs=1)

def wet_area():
    return lake().union(box(RIVER_X-7,-1610,RIVER_X+7,1610))

def disk(x,y,r,n=28):
    return Point(x,y).buffer(r,quad_segs=n)

def shaft_holes():
    return union_all([disk(x,y,r) for x,y,r in WELLS])

class Capital(Town):
    def __init__(self):
        super().__init__(dict(ring='Sina',name='Mitras',r=RADIUS/1000,d=0))
        self.rng=Random(414439)
        self.R=self.rng.uniform
        self.boundary=disk(0,PALACE_CENTER,RADIUS,52)
        self.paths=[]
        self.street_trees=[]
        self.greenplots=[]

    def way(self,pts,width,border=1.28):
        self.paths.append(([(round(x,4),round(y,4)) for x,y in pts],width))
        self.reserve(LineString(pts).buffer(width/2+border,join_style=2,cap_style=2))

    def lawn(self,bounds):
        self.greenplots.append(bounds)
        self.square(bounds,3.85)

    def precinct(self):
        self.square((-139,-169,139,181),3.86)
        self.square((-186,201,186,376),3.72)
        self.reserve(wet_area(),16.)
        for x,y,r in WELLS:
            self.reserve(disk(x,y,r+8.04,6),1.87)
        self.square((208,-124,265,-65),2)
        self.square((-402,-204,-183,2),1.6)
        self.lawn((183,103,281,166))
        self.lawn((-225,89,-168,164))
        self.lawn((311,-369,401,-313))
        self.lawn((-213,-492,-131,-404))
        self.lawn((169,446,292,551))
        self.lawn((-511,-159,-460,-71))
        self.lawn((425,66,526,169))
        self.lawn((-209,436,-136,539))
        # South portico, stone ministries and domestic facades on the outer front.
        for k in (-1,1):
            face=k*145
            a=-k*pi/2
            self.front(-159,-85,face,a,'Embassy',4,1,18.7,('house','bank','arcade','inn'))
            self.front(-68,9,face,a,'Embassy',4,2,17.1,('arcade','inn','arcade','bank'))
            if k==1:
                self.front(29,87,face,a,'Embassy',3,1,18.3)
                self.front(103,174,face,a,'Embassy',4,1,17.3)
            else:
                self.front(28,76,face,a,'Embassy',3,1,17.1)
                self.front(94,168,face,a,'Embassy',4,1,17.3)
            for lo,hi in ((26,71.7),(87,136)):
                b,e=(lo,hi) if k>0 else (-hi,-lo)
                self.front(b,e,-191,pi,'Loggia',3,1,18.2,('arcade','bank','house'))
            b,e=(-189,-20) if k<0 else (20,189)
            self.front(b,e,400,0,'Crown',9,0,17.1)
        self.front(-150,-106,204,pi/2,'Exchange',3,1,16.)
        self.front(-92,-41,204,pi/2,'Exchange',3,1,16.)
        self.front(-395,-289,14.83,0,'Crown',5,0,15.8)
        self.front(-251,-200,14.83,0,'Crown',4,0,16.1)
        for outline in self.shapes:
            self.reserve(outline,2.26)
        for p in (box(-129,-161,129,177),box(-182,202,182,374),wet_area(),shaft_holes()):
            self.post.append(p)
        # Public institutions punctuate the skyline at the ends of the avenues.
        self.civic(46,-398,-pi/2,38,18,'minster',6)
        self.civic(378,-22,.7,29,15,'guild',6)
        self.civic(-475,143,-.19,39,20,'minster',6)
        self.civic(-425,-294,.37,22,11,'granary',5)
        self.civic(-117,503,.3,28,15,'guild',6)
        self.civic(246,385,pi/2,14,12,'watch',4)

    def streets(self):
        # Long axes serve the palace and the outer markets.
        self.way([(0,-930),(0,-165)],25)
        self.way([(0,374),(0,1040)],21)
        self.way([(-1020,188),(1020,188)],16)
        self.way([(-701,-179),(-168,-179),(166,-179),(402,-214),(769,-249)],14)
        self.way([(-420,19),(420,19)],11)
        self.way([(189,-429),(189,188)],9.6)
        self.way([(178,-76),(210,-76)],9.)
        self.way([(215,-95),(413,-95)],8.5)
        self.way([(237,-435),(237,92)],8.7)
        self.way([(-665,9),(-409,9),(-307,12),(-221,12)],9.)
        self.way([(-509,111),(-342,109),(-263,111),(-171,103)],8.3)
        self.way([(-621,-275),(-310,-280),(-185,-280),(-31,-285)],12)
        self.way([(-294,-580),(-295,-231),(-295,-189)],9)
        for h in BRIDGES:
            if h in (12,110,187,-280):continue
            self.way([(RIVER_X-61,h),(RIVER_X+73,h)],8)
        for i in range(16):
            a=tau*(i+.08)/16
            contact=((181/abs(cos(a))) if abs(cos(a))>.001 else 2000)
            limit=(285 if sin(a)>0 else 312)/max(abs(sin(a)),.001)
            r=min(contact,limit)
            self.way([(r*cos(a),PALACE_CENTER+r*sin(a)),
                      (460*cos(a+.022),PALACE_CENTER+455*sin(a+.022)),
                      (966*cos(a-.071),PALACE_CENTER+968*sin(a-.071))],11.4 if i%2 else 16.8)
        for r in (267,370,481,581,695,814):
            n=round(tau*r/98)
            self.way([(r*cos(tau*j/n),PALACE_CENTER+r*sin(tau*j/n)) for j in range(n+1)],12.6 if r in (370,695) else 7.55)
            step=round(tau*(r+41)/105)
            off=self.R(-.14,.14)
            for j in range(step):
                a=tau*j/step+off
                self.way([((r-6)*cos(a),PALACE_CENTER+(r-6)*sin(a)),
                          ((r+117)*cos(a+.021),PALACE_CENTER+(r+117)*sin(a+.021))],self.R(6.45,9.67))
        # Compact wards between the royal gardens and the ring road.
        for p in (-563,-449,-362,-248,-174,88,272,378,485,580):
            a=(-264 if p in (-248,272,-362,378) else -170)
            self.way([(-548,p),(524,p+.61*sin(p))],self.R(6.4,8.6))
        for x in (-446,-332,-247,-219,-149,-80,80,166,286,373,470):
            self.way([(x,-409),(x,408)],self.R(6.57,8.8))
        self.paths=[(p,w) for p,w in self.paths if w>=11.4]

    def plan(self):
        self.precinct()
        self.streets()
        available=self.boundary.difference(union_all(self.reserves))
        for block in get_parts(available):
            if block.area<197:continue
            if block.interiors:
                # Split a block with a service court without bridging the court.
                c=Polygon(block.interiors[0]).centroid
                for g in get_parts(block.difference(LineString([(c.x-188,c.y),(c.x+188,c.y)]).buffer(3.47))):
                    self.allot(g)
            else:self.allot(block)
        for h in self.lots:
            x,y=h['x'],h['y']
            if h['l']>=1:continue
            if h['z'] in ('Sculptors','Palatine'):h['z']='Crown'
            if (abs(x)<223 and -245<y<198) or hypot(x-237,y+95)<91 or (-443<x<-155 and -246<y<35):
                h['l']=0
        self.audit()
        keys=['site','lots','trees','courts','far_greens','sites','paths','greenplots']
        result={k:getattr(self,k) for k in keys}
        result['greens']=[]
        return result

def preview(plan,r,centre,name):
    W=1056
    art=Image.new('RGB',(W,W),'#eee4cf')
    draw=ImageDraw.Draw(art)
    def pts(coords):
        return [(W*.5+(x-centre[0])*.5*W/r,W*.5-(y-centre[1])*.5*W/r) for x,y in coords]
    def poly(g,fill):
        draw.polygon(pts(g.exterior.coords),fill)
    for p,w in plan['paths']:
        draw.line(pts(p),fill='#d5c19f',width=max(1,round(w*W/(2*r))))
    for a in plan['greenplots']:
        poly(box(*a),'#698c59')
    for g in [wet_area()]:poly(g,'#548b94')
    for x,y,br in WELLS:poly(disk(x,y,br),'#282428')
    poly(box(-188,201,188,376),'#798e65')
    poly(box(-125,2,125,173),'#464761')
    poly(box(-340,-132,-250,-65),'#554641')
    for x,y,a,d,w,style in plan['sites']:
        poly(rect(x,y,a-pi/2,w,d),'#555166')
    for p in plan['lots']:
        poly(rect(*[p[m] for m in 'xyawd']),['#bf8763','#a56f55','#77483a','#d6a982'][p['l']])
    art.save(ROOT/name)

if __name__=='__main__':
    plan=Capital().plan()
    (ROOT/'Mitras.json').write_text(json.dumps(plan,separators=(',',':')))
    preview(plan,971,(0,93),'royal_city.png')
    preview(plan,475,(0,33),'royal_centre.png')
