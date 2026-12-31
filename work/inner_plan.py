"""Street and parcel surveys in district coordinates. All dimensions in metres."""
from pathlib import Path
import sys,json
from math import pi,tau,sin,cos,atan2,hypot,ceil
from collections import Counter
from random import Random
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'vendor'))
import rings
from layout import local,rect
import shapely as sh
from shapely.geometry import Polygon,LineString,box,Point
from shapely.geometry.polygon import orient
from PIL import Image,ImageDraw

ROSE_CROSSINGS=(-67,-157,-233,-336,-451,-548,-644,-733,-831,-917,-1023)
SINA_CROSSINGS=(-62,-117,-181,-268,-376,-489,-593,-696,-812,-923,-1031,-1142,-1261,-1365)
ROSE_BRANCH=[(-24,-398),(-195,-398),(-195,-386),(-228,-386),(-228,-420),(-195,-420),(-195,-410),(-24,-410)]
ROSE_WEST=(-80,-163)
ROSE_POST=(60,-493,187,-368)
SINA_HALL=(46.5,-66,0,60,32)
SINA_WALK=(-117,-165,-34,-68)

def earthworks(r,d,setback):
    rad=r-setback
    curve=[(rad*cos(t*pi/224),-d+rad*sin(t*pi/224)) for t in range(224,449)]
    return [(-rad,-setback),*curve,(rad,-setback)]

class Town:
    def __init__(self,site):
        self.site=site
        self.sina=site['ring']=='Sina'
        self.rng=Random(851 if self.sina else 849)
        self.R=self.rng.uniform
        self.r=round(site['r']*1000)
        self.d=round(site['d']*1000)
        self.end=-self.r-self.d
        self.shore=self.end+(85 if self.sina else 77)
        self.boundary=Polygon(earthworks(self.r,self.d,30))
        self.lots=[]
        self.shapes=[]
        self.crossings=SINA_CROSSINGS if self.sina else ROSE_CROSSINGS
        self.sites=[]
        self.trees=[]
        self.courts=[]
        self.greens=[]
        self.reserves=[]
        self.paths=[]
        self.lanes=[]
        self.far_greens=[]
        self.post=[]
        self.known=set()

    def add(self,x,y,a,w,d,f,k,zone,l,shape=None):
        seed=self.rng.randrange(100000,9999999)
        while seed in self.known: seed=self.rng.randrange(100000,9999999)
        self.known.add(seed)
        self.lots.append(dict(x=round(x,4),y=round(y,4),a=round(a,6),w=round(w,4),
                              d=round(d,4),f=f,k=k,z=zone,l=l,s=seed))
        self.shapes.append(rect(x,y,a,w,d) if shape is None else shape)

    def front(self,a,b,face,angle,zone,count=0,detail=1,depth=None,style=None):
        # -pi/2 is the east side of a north/south street; zero faces south.
        inside=self.sina
        if not count: count=max(1,round((b-a)/(15.55 if inside else 10.74)))
        d=depth or (16.8 if inside else 12.4)
        weights=[self.R(.934,1.074) if inside else self.R(.86,1.115) for _ in range(count)]
        start=a
        for i,p in enumerate(weights):
            pitch=p*(b-a)/sum(weights)
            t=start+.5*pitch
            start+=pitch
            span=pitch-self.R(.788,1.07)
            amount=d-self.R(.128,1.3)
            ch=self.R(-.07,.126) if inside else self.R(-.227,.223)
            x,y=(t,face+ch) if abs(sin(angle))<.3 else (face+ch,t)
            if inside:
                kind=self.rng.choices(('house','inn','bank','arcade'),(38,14,13,35))[0]
                f=self.rng.choices((3,4,5),(30,52,18))[0]
            else:
                kind=self.rng.choices(('house','inn','workshop','dryloft','shop'),(30,10,29,10,21))[0]
                f=self.rng.choices((2,3,4),(16,58,26))[0]
            if style: kind=style[i%len(style)]
            if kind=='arcade': f=4 if i%4 else 3
            if kind=='bank': f=4
            if zone=='Foundry' and kind in ('workshop','dryloft'): f=2+(i%2)
            heading=angle+self.R(-.006,.006)
            contour=rect(x,y,heading,span,amount)
            if not self.boundary.covers(contour): continue
            if any(sh.distance(g,contour)<.59 for g in self.shapes): continue
            self.add(x,y,heading,span,amount,f,kind,zone,detail,contour)

    def reserve(self,outline,padding=0):
        self.reserves.append(outline.buffer(padding,join_style=2) if padding else outline)

    def square(self,bounds,padding=0,lawn=False):
        q=box(*bounds)
        self.reserve(q,padding)
        if lawn: self.greens.append(list(q.exterior.coords)[:-1])

    def civic(self,x,y,a,d,w,style,padding=6.57):
        self.sites.append((x,y,a,d,w,style))
        self.reserve(rect(x,y,a-pi/2,w,d),padding)

    def avenue(self,points,width):
        pts=[(round(x,3),round(y,3)) for x,y in points]
        self.paths.append((pts,round(width,3)))
        self.lanes.append(LineString(pts).buffer(width*.5,cap_style=1,join_style=1,quad_segs=3))

    def arsenal(self):
        self.square((-30.7,self.end,7.7,0),.7)
        self.square((-77,-28,58,0),5)
        self.square((-67,self.end,75,self.shore+4),6)
        self.square((-24,-157,27.3,-67))
        self.square((-54.9,-112,-24,-80))
        self.square(ROSE_POST,7.7)
        self.square((-236,-427,-24,-378),3)
        self.square((-57,-474,-29,-427))
        self.square((18,-512,192,-503))
        # Small ordnance court just below the wall. Machines and working
        # benches occupy its east edge under a pair of open sheds.
        self.front(-116.67,-76.67,27.92,-pi/2,'Foundry',4,2,12.2,
                   ('dryloft','workshop','house','workshop'))
        self.front(7.78,27,-115.34,pi,'Foundry',2,2,11.7,('shop','inn'))
        self.front(7.7,26.87,-76.82,0,'Foundry',2,2,10.2,('workshop','dryloft'))
        self.front(-61,-32.8,7.66,-pi/2,'Parade',3,2,12.73,('inn','workshop','house'))
        self.front(-152,-127.39,7.97,-pi/2,'Parade',2,2,12.5,('inn','shop'))
        self.front(-188.4,-162,7.7,-pi/2,'Parade',3,2,13.6,('house','inn','shop'))
        self.front(-226.91,-195,7.92,-pi/2,'Parade',3,1)
        self.front(-61.71,-34.1,-31.11,pi/2,'Quartermaster',3,1)
        self.front(-84,-71.98,-32.1,pi/2,'Quartermaster',1,2,13.7,('inn',))
        self.front(-152,-108.2,-31.5,pi/2,'Quartermaster',4,2,12.9,('shop','dryloft','workshop'))
        self.front(-191,-162,-31.83,pi/2,'Quartermaster',3,1)
        self.front(-226,-197,-31.19,pi/2,'Quartermaster',3,1)
        self.civic(-31.37,-95.3,pi,22,10,'granary',4)
        self.civic(50,-149,0,32,15,'guild')
        self.civic(-130,-53,pi,28,14,'guild')
        self.civic(117,-218,.09,40,19,'minster',11)
        self.civic(-268,-229,.776,14,12,'watch')
        self.civic(278,-53,-1.554,14,12,'watch')
        self.civic(-221,-527,-.196,32,15,'guild')
        self.civic(336,-747,.262,22,10,'granary')
        self.civic(121,-996,.66,14,12,'watch')
        self.civic(-393,-761,-.65,14,12,'watch')
        self.civic(-579,-339,.482,22,10,'granary')
        self.civic(524,-443,-.149,32,15,'guild')
        self.front(-77,-28.6,-380.4,0,'Powder quay',4,1,14.3,('workshop','dryloft','inn'))
        self.front(-158,-87,-380,0,'Powder quay',6,1,13.7,('house','dryloft','shop','house'))
        self.front(-75,-31,-425.7,pi,'Powder quay',4,1,12.3,('dryloft','shop','inn'))
        self.front(-157,-85,-425.62,pi,'Powder quay',7,1,12.71,('dryloft','house','shop'))
        self.front(-185,-170,-425.5,pi,'Powder quay',1,1,14,('inn',))
        self.front(-191,-169,-379.7,0,'Powder quay',2,1)
        self.front(-495,-456,7.68,-pi/2,'Ordnance',4,1)
        self.front(-445,-389,7.95,-pi/2,'Ordnance',5,1)
        self.front(69,117.2,-516.3,pi,'Ordnance',5,1,12.6)
        self.front(130,185.31,-516.6,pi,'Ordnance',5,1,13.3)
        self.square((-222,-198,-147,-152),4,True)
        self.square((258,-332,331,-237),2,True)
        self.square((-425,-409,-342,-280),4,True)

    def loggia(self):
        self.square((-34.56,self.end,10.67,0),.58)
        self.square((-81,-27.2,79,0),3)
        self.square((-76,self.end,71,self.shore+11),6)
        self.square((9,-160,107,-28),3.32)
        self.square(SINA_WALK,5,True)
        x,y,angle,w,d=SINA_HALL
        self.add(x,y,angle,w,d,4,'palace','Prefecture',2)
        self.front(-139,-72,86.1,-pi/2,'Piazza',4,2,18.5,('arcade','inn','arcade','bank'))
        self.front(10.4,85.6,-144.34,pi,'Piazza',5,2,16.9,('arcade','house','arcade','inn','bank'))
        self.front(-61,-31,10.8,-pi/2,'Prefecture',2,1,15.94,('house','bank'))
        self.front(-61,-31,-34.94,pi/2,'Boulevard',2,2,15.74,('inn','bank'))
        self.front(-223.41,-185.84,10.76,-pi/2,'Exchange',2,2,17.6,('arcade','inn'))
        self.front(-176,-161.69,10.94,-pi/2,'Exchange',1,2,16.7,('arcade',))
        self.front(-262,-230,10.63,-pi/2,'Exchange',2,1,16.2,('house','bank'))
        self.front(-221.8,-186.48,-35.21,pi/2,'Boulevard',2,2,17.2,('inn','arcade'))
        self.front(-262.8,-229.3,-35.87,pi/2,'Boulevard',2,1,16.3)
        self.front(-162.92,-75.4,-125.81,pi/2,'Terrace',5,1,16.7,('bank','house','inn','house','arcade'))
        self.front(-112.91,-58,-59.44,0,'Terrace',3,1,17.1)
        self.front(-111.92,-55,-174.21,pi,'Terrace',3,1,17.5)
        self.front(35.05,106.23,-224.11,0,'Exchange',4,1,16.82,('bank','house','inn','house'))
        self.civic(-83,-319,pi,40,19,'minster',11)
        self.civic(-303,-139,-1.544,32,15,'guild',12)
        self.civic(289,-125,.087,28,14,'guild',14)
        self.civic(351,-295,.421,14,12,'watch')
        self.civic(-413,-213,-.644,14,12,'watch')
        self.civic(-163,-599,-.794,28,14,'guild')
        self.civic(174,-664,-.23,32,15,'guild')
        self.civic(357,-766,-.991,40,19,'minster',12.5)
        self.civic(-673,-761,-.648,14,12,'watch')
        self.civic(430,-997,.71,14,12,'watch')
        self.civic(-128,-1268,pi,28,14,'guild',13)
        self.civic(753,-381,.121,32,15,'guild')
        self.civic(-755,-183,-.483,28,14,'guild')
        for region in [(161,-342,219,-236),(-452,-477,-316,-358),
                    (377,-598,491,-476),(-226,-816,-111,-713),
                    (-71,-1232,58,-1159),(649,-317,769,-195),
                    (-801,-672,-676,-537),(313,-133,379,-84)]:
            if region[0]<0<region[2]: region=(-153,-1232,-34,-1159)
            self.square(region,7,True)

    def river_streets(self):
        R=self.R
        for index,mid in enumerate(self.crossings):
            width=9.5 if self.sina else 7.23
            if mid in (-451,-157,-336,-117,-181,-376,-696):width+=2.5
            self.avenue([(-46,mid),(23,mid)],width)
            for side in (-1,1):
                x0=-32 if side<0 else 13
                end=side*R(85,197)
                self.avenue([(x0,mid),(side*58,mid+R(-1.7,1.7)),(end,mid+R(-9,9))],width)
        for contour in self.shapes:
            self.reserve(contour,4.2 if not self.sina else 6.1)
        for site in self.sites:
            self.post.append(rect(site[0],site[1],site[2]-pi/2,site[4],site[3]))

    def blocks(self):
        R=self.R
        radius=self.r
        upper=self.d
        if self.sina:
            # Long merchant blocks, two parallel avenues and lanes between the loggias.
            degs=(.022,.141,-.077,-.028,-.118,.071,.043,.036)
            def warp(x,y):
                return (x+6.91*sin(y/125+x/228)+.094*(y+161)*sin(x/248),
                        y+.023*x+6.1*sin((x+.41*y)/107)+.035*(y+200)*sin(x/113))
            for side in (-1,1):
                x=86*side
                i=0
                while abs(x)<radius:
                    width=13.27 if i%4==0 else R(6.2,9.03)
                    self.avenue([warp(x,-j*48) for j in range(22)],width)
                    x+=side*R(62,105)
                    i+=1
                for i in range(17):
                    y=-49.-i*61.44
                    self.avenue([warp(x*side,y) for x in range(19,radius+50,43)],11.23 if i%4==2 else R(6.54,9.6))
            for i in range(-4,5):
                if not i: continue
                self.avenue([(0,-593),(i*71,-483),(i*167,-237),(i*291,54)],14.18 if i%2 else 11.37)
            base=149
            centre=-848
            pitch=69.88
            extent=1080
            n=48
            minimum=pi*1.024
            maximum=pi*1.976
        else:
            # A rectilinear armourers' quarter near the northern curtain,
            # opening to radial streets on the south side of the barracks.
            for side in (-1,1):
                x=54*side
                i=0
                while abs(x)<radius-25:
                    self.avenue([(x+R(-10,10),0),(x+R(-7,7),-104),(x+R(-11,11),-273),
                                (x+R(-18,18),-404),(x+R(-21,21),-583)],R(5.5,8.5) if i%5 else 10)
                    x+=R(48,78)*side
                    i+=1
                for i in range(11):
                    y=-48.5*(i+1)
                    self.avenue([(k*side,y+R(-10.7,10.7)) for k in range(21,radius+76,85)],R(5.34,7.37) if i%3 else 8.31)
            self.avenue([(123.5,-493),(123.5,-547),(170,-653),(247,-786),(347,-882)],11.5)
            for x in ROSE_WEST:
                self.avenue([(x,-360),(x,-455)],8.5)
            base=71
            centre=-399
            pitch=48.94
            extent=836
            n=42
            minimum=pi*.986
            maximum=pi*2.014
        def arc(r,t):
            x=r*cos(t)
            y=centre+r*sin(t)
            return (x+5.4*sin(t*7+r/121)+11.96*cos(y/88+.0038*x),
                    y+8.5*cos(t*5+r/96)+6.78*sin(x/113.+.0052*y))
        i=0
        r=base
        while r<extent:
            w=R(6.71,9.41) if self.sina else R(5.29,7.7)
            if i%4==0:w*=1.52
            self.avenue([arc(r,minimum+(maximum-minimum)*j/124) for j in range(125)],w)
            r+=pitch*R(.832,1.166)
            i+=1
        for j in range(n+1):
            angle=minimum+(maximum-minimum)*(j+R(-.31,.31))/n
            start=24 if j%5==0 else self.rng.choice([1,2,3,5,6,7])*pitch
            skew=R(-.096,.096)
            width=R(6.15,9.08) if self.sina else R(4.83,7.31)
            self.avenue([arc(t,angle+skew*t/extent+.016*sin(.021*t+angle)) for t in range(int(start),extent+190,26)],
                        width*(1.55 if j%5==0 else 1))
        empty=self.boundary.difference(sh.union_all(self.reserves+self.lanes))
        return sorted(sh.get_parts(empty),key=lambda x:-x.area)

    def allot(self,block):
        if block.geom_type!='Polygon' or block.area<(117 if self.sina else 67): return
        R=self.R
        inside=self.sina
        # Straighten only small deviations, retaining courtyards and the radial streets.
        p=orient(block.simplify(1.63 if inside else 1.42),sign=1)
        if p.is_empty: return
        pts=list(p.exterior.coords)
        enlarged=p.buffer(.668,join_style=2)
        sh.prepare(enlarged)
        seen=[]
        self.courts.append([(round(x,2),round(y,2)) for x,y in pts[:-1]])
        edges=[(hypot(c-a,d-b),a,b,atan2(d-b,c-a)) for (a,b),(c,d) in zip(pts,pts[1:])]
        edges.sort(reverse=True)
        minwidth=9.36 if inside else 6.56
        for length,x0,y0,ang in edges:
            if length<minwidth+.56: continue
            n=max(1,round(length/(R(13.15,18.4) if inside else R(9.97,13.7))))
            local_weights=[R(.843,1.13) for _ in range(n)]
            pos=0
            for weight in local_weights:
                span=(length-.04)*weight/sum(local_weights)
                along=pos+span*.5
                pos+=span
                width=min(span-R(.823,1.35),20.1 if inside else 15.644)
                if width<minwidth: continue
                a=ang+R(-.009,.009)
                depth=R(14,19.2) if inside else R(10.91,15.47)
                for w,d,j in ((width,depth,0),(width*.943,depth*.77,0),
                              (width*.727,depth*.796,-.123*width),(width*.739,depth*.73,.12*width),
                              (minwidth,10.5 if inside else 8.,0)):
                    if w<minwidth: continue
                    x,y=local(x0,y0,ang,along+j,R(-.077,.33))
                    outline=rect(x,y,a,w,d)
                    if not enlarged.covers(outline):continue
                    if any(g.distance(outline)<.73 for g in seen):continue
                    seen.append(outline)
                    if inside:
                        central=hypot(x-23,(y+145)*.742)
                        floors=self.rng.choices((2,3,4,5),(8,40,41,11))[0]
                        kind=self.rng.choices(('house','arcade','inn','bank'),(63,17,14,6))[0]
                        level=0 if central<214 or (abs(x)<58 and -467<y<-24) else -1
                        if floors<3:kind='house'
                        zone='Sculptors' if x<0 else 'Palatine'
                    else:
                        central=hypot(x+10,(y+137)*.793)
                        parade=hypot((x-92)*.893,y+438)
                        floors=self.rng.choices((2,3,4),(32,53,15))[0]
                        kind=self.rng.choices(('house','shop','workshop','inn'),(58,16,19,7))[0]
                        level=0 if central<176 or parade<128 or (abs(x)<61 and y>-582) else -1
                        zone='Masons' if x<0 else 'Braziers'
                    self.add(x,y,a,w,d,floors,kind,zone,level,outline)
                    break
        if block.area<203:return
        vacant=p.buffer(-1.5)
        if seen: vacant=vacant.difference(sh.union_all([f.buffer(1.56,join_style=2) for f in seen]))
        for g in sh.get_parts(vacant):
            if g.area<17.:continue
            spot=g.representative_point()
            r=min(8.,spot.distance(g.boundary))
            if r>1.65 and self.rng.random()<(0.85 if inside else .67):
                self.trees.append((round(spot.x,3),round(spot.y,3),round(R(5.73,13.2),2)))
            if g.area>108 and r>3.63 and self.rng.random()<.67:
                self.far_greens.append([(round(p0,2),round(p1,2)) for p0,p1 in list(g.exterior.coords)[:-1]])

    def audit(self):
        shapes=self.shapes
        tree=sh.STRtree(shapes)
        clashes=[(i,j) for i,j in tree.query(shapes,predicate='dwithin',distance=.355).T if i<j]
        intrusions=tree.query(self.post,predicate='intersects')
        if intrusions.shape[1]:
            print('Sites',intrusions)
            for i in set(intrusions[1,:]):print('Site-plot clash',self.lots[i])
        print(self.site['name'],len(self.lots),'lots',len(self.courts),'blocks',len(self.trees),'trees',
              Counter(h['l'] for h in self.lots),'coverage',round(sh.area(shapes).sum()/self.boundary.area,4),flush=True)
        if clashes:
            for i,j in clashes[:3]:print('Clash',self.lots[i],self.lots[j])
        assert not clashes and not intrusions.shape[1]
        assert all(g.within(self.boundary.buffer(1.86)) for g in self.shapes)

    def preview(self,core):
        name=self.site['name']
        if core:
            w=1420
            x0,top,span,depth=(-251,4,486,552) if not self.sina else (-155,5,301,281)
        else:
            w=2180
            x0,top,span,depth=-self.r-33,26,2*self.r+66,-self.end+66
        s=w/span
        image=Image.new('RGB',(w,int(depth*s)),'#e4d8be')
        pen=ImageDraw.Draw(image)
        def path(pts):
            return [((x-x0)*s,(top-y)*s) for x,y in pts]
        def poly(pts,c,edge=None):pen.polygon(path(pts),fill=c,outline=edge)
        for pts in self.courts:poly(pts,'#d0bd96')
        for field in self.greens+self.far_greens:poly(field,'#859366')
        poly([(-24,66),(-10,66),(-10,self.shore),(-24,self.shore)],'#38637e')
        if not self.sina:poly(ROSE_BRANCH,'#38637e')
        for y in self.crossings:
            poly([(-28.4,y-3.5),(-5.6,y-3.5),(-5.6,y+3.5),(-28.4,y+3.5)],'#ae8967')
        for lot,shape in zip(self.lots,self.shapes):
            points=list(shape.exterior.coords)
            poly(points,['#a85d3f','#8a4736','#713a33','#b77551'][lot['l']],'#71402a')
            if core:pen.line(path(points[:2]),fill='#ffcd66',width=2)
        for x,y,h in self.trees:
            a,b=path([(x,y)])[0]
            r=s*h*.253
            pen.ellipse((a-r,b-r,a+r,b+r),fill='#4a6927')
        for footprint in self.post:poly(footprint.exterior.coords,'#493e41')
        if not self.sina:
            for x in ROSE_WEST:
                poly(box(x-3.2,-415,x+3.2,-393).exterior.coords,'#ae8967')
            poly(box(*ROSE_POST).exterior.coords,'#585251')
        perimeter=earthworks(self.r,self.d,0)
        pen.line(path(perimeter+[perimeter[0]]),width=round(10*s),fill='#756e6b')
        image.save(ROOT/(name+('_centre' if core else '_parcels')+'.png'))

    def run(self):
        if self.sina: self.loggia()
        else: self.arsenal()
        self.river_streets()
        for p in self.blocks():self.allot(p)
        self.preview(False)
        self.preview(True)
        self.audit()
        fields=['site','lots','trees','courts','greens','far_greens','sites','crossings','shore','end']
        document={key:getattr(self,key) for key in fields}
        (ROOT/(self.site['name']+'.json')).write_text(json.dumps(document,separators=(',',':')))

if __name__=='__main__':
    for number in sys.argv[1:] or (4,9):
        Town(rings.sites[int(number)]).run()

