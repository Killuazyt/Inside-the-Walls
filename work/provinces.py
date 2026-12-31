"""Independent street plans for the nine secondary wall towns, in metres."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'vendor'))
from math import pi,tau,sin,cos,hypot
from random import Random
from shapely.geometry import Point,Polygon,LineString,box
from shapely import get_parts,union_all
from inner_plan import Town
import rings

PHOTOGRAPHIC=(0,4,9)
class Salient(Town):
    def __init__(self,index):
        super().__init__(rings.sites[index])
        self.index=index
        self.rng=Random(30373+index*347)
        self.R=self.rng.uniform
        self.crossings=[]
        self.clearing=[]

    def way(self,pts,width):
        self.paths.append(([(round(x,3),round(y,3)) for x,y in pts],round(width,4)))
        self.reserve(LineString(pts).buffer(width*.5+1.05,cap_style=2,join_style=2))

    def roads(self):
        self.square((-38,self.shore-32,15,23))
        self.way([(0,self.end-6),(0,6)],12.53)
        self.square((-78,self.end-7,78,self.end+62))
        self.square((-71,-52,86,9))
        stop=-83
        while stop>self.shore+14:
            self.crossings.append(stop)
            length=self.R(.626,.831)*self.r
            xs=min(length,(max(0.,(self.r-18)**2-min(0.,stop+self.d)**2))**.5)
            self.way([(-xs,stop+self.R(-29,26)),(-44,stop),(33,stop),
                      (xs,stop+self.R(-33,36))],self.R(8.13,13.15))
            stop-=self.rng.randint(79,110)
        # A principal civic group and piazza at the inland end of every district.
        self.civic(57,-129,0,34 if self.sina else 29,16.45,'minster',4.97)
        self.square((10,-148,55,-84))
        self.civic(-73,-73,pi,23,15,'guild',5.37)
        for k in (-1,1):
            for j in range(1,max(2,round(self.r/225))):
                x=k*self.r*self.R(.37,.715)
                y=self.R(-self.d*.98,-self.d*.38)
                self.civic(x,y,pi*.5,14.,12.,'watch',4.45)
        span=self.R(63.,87.74)
        inward=83.
        n=0
        while inward<self.r-49:
            rr=inward
            n+=1
            angle=self.R(-.087,.087)
            curve=[]
            for j in range(1+round(rr/13)):
                t=pi+pi*j/round(rr/13)
                amp=rr+sin(t*4.161+angle)*rr*.0199
                curve.append((cos(t)*amp,-self.d+sin(t)*amp))
            route=[(curve[0][0]+self.R(-12,11),-3),*curve,(curve[-1][0]+self.R(-12,11),-3)]
            self.way(route,self.R(6.5,10.87))
            nr=max(5,round(pi*(rr+span*.49)/self.R(95,125)))
            for j in range(1,nr):
                t=pi+pi*(j+self.R(-.17,.17))/nr
                self.way([((rr-7)*cos(t),-self.d+(rr-7)*sin(t)),
                   ((rr+span*1.16)*cos(t+angle*.42),-self.d+(rr+span*1.16)*sin(t+angle*.42))],self.R(5.119,8.234))
            inward+=span
        for k in (-1,1):
            for j in range(1,4):
                t=pi*1.5+k*pi*(.073+j*.112+self.R(-.012,.013))
                self.way([(0,-self.d+.061*self.r),(.452*self.r*cos(t+.057),-self.d+.452*self.r*sin(t+.057)),
                      (self.r*cos(t),-self.d+self.r*sin(t))],self.R(7.49,12.74))
        for j in range(self.rng.randint(4,9)):
            x=self.rng.choice([-1,1])*self.R(115,self.r*.77)
            y=-self.R(61,self.d+self.r*.529)
            self.square((x-17,y-27,x+36,y+27),2.7,True)

    def create(self):
        self.roads()
        free=self.boundary.difference(union_all(self.reserves))
        for block in get_parts(free):
            if block.area<133:continue
            if block.interiors:
                c=Polygon(block.interiors[0]).centroid
                for p in get_parts(block.difference(LineString([(c.x-558,c.y),(c.x+558,c.y)]).buffer(3.2))):
                    self.allot(p)
            else:self.allot(block)
        from layout import rect
        self.post=[rect(x,y,a-pi/2,w,d) for x,y,a,d,w,k in self.sites]
        self.post.append(box(-24,self.shore,-10,8))
        self.audit()
        words=('site','lots','trees','sites','paths','greens','courts','crossings','shore','end')
        return {k:getattr(self,k) for k in words}

if __name__=='__main__':
    for i,site in enumerate(rings.sites):
        if i in PHOTOGRAPHIC:continue
        plan=Salient(i).create()
        (ROOT/f'Region_{i:02d}.json').write_text(json.dumps(plan,separators=(',',':')))
