"""Mitras at street level. Stone roads, palace courtyards, parterres and the high valley."""
from math import sin,cos,tau,pi,atan2,hypot,ceil
from random import Random
from functools import lru_cache
from shapely import get_parts,union_all,make_valid
from shapely.geometry import Point,Polygon,box,LineString
import numpy as np
import bpy
from kit import Batch,instance
from streets import relief,page,STREETS,DRAINS
from valley import valnoise,mixstep,LAND,FIELD,WOOD
from canal import grid_index,grid_mesh,lantern
from royal_plan import disk,wet_area,shaft_holes,LAKE,CASTLE,RADIUS,PALACE_CENTER,RIVER_X,WELLS
from urban import place_tree,PLAZAS,GARDENS,TREES
from district import prop,MARKET,CARTS,HOMES
from inner_dress import lamp,put,standard,TEA,FLORIST
from dressing import puddle,MARKS
import hydraulics
from parterre import bench,cypress,pot,bed,trim,fountain,radial_ring,paving_star,jet,pool
from civic import lathe,ring
from botany import foliate,coppice,grove,meadow
from mathutils import Vector

STEPS='05  |  Royal court  ·  礼庭与车道'
LAWN='06  |  High garden  ·  御花园'
FOUNTAINS='02  |  Basins  ·  喷泉与水镜'
PALINGS='03  |  Palisade  ·  宫苑护栏'

def land_z(x,y):
    d=np.hypot(x,y-PALACE_CENTER)
    f=mixstep(RADIUS+20,RADIUS+214,d)
    foot=valnoise(x,y,204,335)*12+valnoise(x,y,71,137)*3.8
    ridge=np.abs(valnoise(x,y,470,75)+valnoise(x,y,194,53)*.426)
    distant=mixstep(996,3055,d)
    z=-.21+f*(17+foot+distant*(194-76*ridge+67*valnoise(x,y,612,348)))
    # Upper valley. Leave a sunken bed where the stream passes to the lake.
    bank=abs(x-RIVER_X)
    channel=mixstep(8.,154,bank)*.999+mixstep(1438,1784,abs(y))*.85
    baseline=-4.47+4.26*mixstep(6.89,16.5,bank)
    return np.minimum(z,baseline+(z+.21)*np.minimum(1.,channel)+4.26*mixstep(1572,1870,abs(y)))

def land():
    rng=Random(9995)
    R=rng.uniform
    a,r=np.meshgrid(np.linspace(0,tau,747),np.r_[np.linspace(879,1256,52),np.linspace(1260,6159,106)])
    x=r*np.cos(a)
    y=r*np.sin(a)+PALACE_CENTER
    z=land_z(x,y)
    wet=mixstep(29,203,z[:-1,:-1])
    raw=valnoise(x[:-1,:-1],y[:-1,:-1],147,1)*.177
    t=np.stack((.794+raw-.31*wet,.844+.61*raw-.322*wet,.692+wet*.173-raw*.52),axis=2)
    grid_mesh('Mitras  •  Hills',LAND,np.stack((x,y,z),axis=2),grid_index(x.shape[1],x.shape[0]),np.stack((x,y),axis=2),'field',tone=t)
    # The service canal has masonry walls at the rural reach, blended into the grass.
    for a in (1,-1):
        b=Batch()
        for s in (1,-1):
            x0=RIVER_X+7*s
            for i in range(7):
                y0=(854+i*112)*a
                b.box((x0+s*.37,y0,-2.21),(.818,112,4.51),'ashlar',tint=.68)
                b.box((x0+s*4.72,y0,-.286),(9.51,112,.24),'grass')
        b.finish('Canal towpath  •  Reach',LAND)
    for j in range(132):
        a=R(0,tau)
        d=R(920,2210)
        xx,yy=d*cos(a),d*sin(a)+PALACE_CENTER
        for k in range(rng.randint(7,28)):
            x,y=rng.gauss(xx,29),rng.gauss(yy,19)
            if hypot(x,y-PALACE_CENTER)<893 or abs(x-RIVER_X)<19:continue
            h=R(7,16)
            o=place_tree(x,y,h,j*67+k,0,WOOD,z=float(land_z(x,y))-1)
            o.color=(.71,R(.65,.84),.736,1)

def pavements(plan):
    rng=Random(3698)
    base=disk(0,PALACE_CENTER,892,61).difference(union_all((wet_area(),shaft_holes())))
    b=Batch()
    page(b,base,-.072,'gravel',.69)
    central=[]
    def section(x0,x1,y0,y1,key='paving',step=.193):
        relief(x0,x1,y0,y1,key,step)
        central.append(box(x0,y0,x1,y1))
    for u,v in [(-8,8),(-26,-8),(8,26)]:
        section(u,v,-168,-84,'gravel' if u==-8 else 'paving',.153)
        section(u,v,-84,-5,'gravel' if u==-8 else 'paving',.128)
    section(-54,54,-5,28,'paving',.137)
    section(-54,54,28,71.95,'paving',.126)
    section(-54,54,114.6,155,'paving',.216)
    for s in (-1,1):
        section(*(sorted((54*s,127*s))),-19,-1.2,'paving',.217)
    section(-343,-249,-225,-190,'gravel',.166)
    surface=base.difference(union_all(central))
    roads=union_all([LineString(p).buffer(w*.5,cap_style=2,join_style=2) for p,w in plan['paths']])
    roads=roads.difference(box(-138,-170,138,179)).intersection(surface)
    page(b,surface,-.034,'paving',.893)
    page(b,roads,-.023,'gravel',.853)
    b.finish('Capital  •  Street foundations',STREETS)
    for start in range(0,len(plan['courts']),140):
        b=Batch()
        for pts in plan['courts'][start:start+140]:
            poly=Polygon(pts)
            if not poly.is_valid: poly=make_valid(poly)
            page(b,poly,rng.uniform(-.019,-.015),rng.choice(('paving','paving','gravel','gravel','dirt')),rng.uniform(.772,1.197))
        b.finish('Inner lanes  •  Raised courts',STREETS)
    b=Batch()
    for pts in plan['far_greens']:
        outline=Polygon(pts)
        page(b,outline if outline.is_valid else make_valid(outline),-.01,'grass',rng.uniform(.666,1.215))
    b.finish('Household  •  Kitchen gardens',LAWN)

def inlay():
    b=Batch()
    rng=Random(7180)
    R=rng.uniform
    for s in (-1,1):
        for x in (7.98,9.18,21.15):
            n=107
            for i in range(n):
                y=-167.25+1.51*i
                b.box((s*x,y,-.02),(.263,1.489,.097),'granite' if x!=9.18 else 'sandstone',bevel=.008,tint=R(.84,1.09))
        for x in (4.353,6.,16.,25.1,42.52):
            for i in range(39):
                y=24.32+i*1.015
                if x<6.1 and abs(y-43.7)<10.9: continue
                b.box((s*x,y,.02),(.216 if x!=6 else .483,1.002,.034),'granite' if x!=4.353 else 'marble',tint=R(.721,1.143))
        for j,y in enumerate((25.18,26.34,33,43.67,54.42,60.8,62.07)):
            for i in range(42):
                x=s*(i+.5)*1.26
                if hypot(x,y-43.67)<11.3:continue
                b.box((x,y,.014),(1.242,.301 if j%2 else .144,.042),'sandstone' if j%2 else 'granite',tint=R(.743,1.217))
    with b.transform((0,43.67,.032)):
        b.cyl((0,0,-.057),(0,0,.013),11.34,'stone',n=96)
        radial_ring(b,10.32,11.24,-.02,.023,64,'granite')
        radial_ring(b,10.646,10.88,-.012,.028,64,'marble')
        paving_star(b,r=10.31)
    b.finish('Marble  •  Carriage court',STEPS)
    b=Batch()
    for i in range(248):
        x=R(-25.5,25.5)
        if i%3:
            x=R(-7.86,7.86)
        puddle(b,x,R(-164,-6.2),R(.053,.495),R(.24,1.28),R(-.47,.256),rng)
    b.finish('Underfoot  •  Thin rainwater',MARKS)

def balustrade(length,colour='stone',metal=False):
    b=Batch()
    n=max(2,round(length/4.05))
    d=length/n
    for i in range(n):
        x=(i+.5)*d-length*.5
        b.box((x,0,.117),(d-.008,.569,.34),colour,bevel=.017)
        b.box((x,0,.332),(d-.004,.589,.112),'sandstone',bevel=.016)
        if metal:
            h=1.971
            for hi in (.44,1.968,2.286):
                b.box((x,0,hi),(d,.076,.067),'iron')
            for k in range(17):
                sx=x+(k-8)*d/17
                b.box((sx,0,1.453),(.036,.036,2.148),'iron')
                b.cyl((sx,0,2.459),(sx,0,2.684),.063,'brass',n=5,r2=.004)
            b.box((x,0,1.144),(.146,.13,1.56),'iron',bevel=.015)
        else:
            h=1.03
            b.box((x,0,1.105),(d,.487,.183),'sandstone',bevel=.016)
            for k in range(10):
                xx=x+(k-4.5)*d/10
                with b.transform((xx,0,.381)):
                    lathe(b,[(0,.134),(.064,.136),(.091,.098),(.194,.124),(.396,.072),
                             (.506,.09),(.564,.129),(.652,.134)],colour,n=8,tint=1.059)
    for i in range(n+1):
        x=(i-.5*n)*d
        tall=i==0 or i==n or i%4==0
        if metal and not tall:continue
        h=2.648 if metal else 1.19
        b.box((x,0,h*.498),(.573,.639,h+.04),colour,bevel=.016)
        b.box((x,0,.351),(.659,.691,.183),'stone',bevel=.013)
        b.box((x,0,h-.174),(.637,.713,.108),colour,bevel=.012)
        b.box((x,0,h+.015),(.729,.755,.121),'sandstone',bevel=.014)
        if not tall:continue
        b.cyl((x,0,h+.053),(x,0,h+.198),.183,'copper',n=10,r2=.111)
        b.ball((x,0,h+.317),.196,'brass' if metal else colour,n=12,rings=7)
    return b.data('Enclosure  •  Iron rail' if metal else 'Enclosure  •  Balusters')

def forecourt():
    rng=Random(47372)
    R=rng.uniform
    iron=balustrade(45.32,metal=True)
    stone=balustrade(42.81)
    for s in (-1,1):
        instance(iron,'Fence  •  Parliament',PALINGS,(129.68*s,46.9,-.019),pi/2)
        instance(iron,'Fence  •  Parliament',PALINGS,(129.68*s,132.4,-.019),pi/2)
        instance(stone,'Loggia  •  Garden',PALINGS,(s*103.167,68.566,-.021))
        instance(stone,'Loggia  •  Garden',PALINGS,(s*103.167,108.29,-.021))
        for i,y in enumerate((45.182,132.64)):
            bed(103*s,y,35.01,30.71,False,border='stone',z=-.035)
            for k in (-1,1):
                for t in (-1,1):
                    place_tree((103+t*11.39)*s,y+k*9.19,R(8.42,12.661),492+t+4*k+i*20+s,1,z=.074)
            instance(pot((i+s)%4),'Urn  •  Long garden',LAWN,(103*s,y,.133),s*.5,2.3)
        for i,x in enumerate((31.36,41.27)):
            for y in (35.16,52.18,134.71):
                if y<110 and i==0:continue
                instance(pot((i+s)%4),'Urn  •  Court',STEPS,(x*s,y,.018),y*.141,1.28)
        for x in (12.73,46.234):
            for y in (26.73,61.904):
                if x<15 and y>60:continue
                lamp(x*s,y,s=.83)
        for j,x in enumerate((19.8,24.526,29.545)):
            if j==0:continue
            instance(pot(j),'Urn  •  Steps',STEPS,(s*x,65.87,.037),.657*j,1.534)
        # The turning space lies just off the paved axis.
        put('carriage',s*21.62,36.14 if s<0 else 49.07,.373 if s>0 else 3.079,z=.018,col=CARTS)
        for i,y in enumerate((-23.74,-44.33,-66.18,-90.24,-111.36,-132.48,-153.7)):
            lamp(10.05*s,y,s*.691,s=1.01)
            lamp(118.45*s,y-1.271,.19*i,s=.96)
            if i in (0,3,6): standard(s*12.52,y-.174,131+i+s,h=6.027)
        for i,x in enumerate((26.04,69.69,114.82)):
            put('carriage',x*s,-11.42+(1.356 if i==0 else -4.45),1.34 if s<0 else -1.409,col=CARTS)
        put('carriage',5.73*s,-49.71 if s>0 else -124.1,.02 if s<0 else 3.123,col=CARTS)
        for j in range(10):
            y=-155.81+j*14.43
            if j in (4,5):continue
            place_tree(s*125.68,y,R(10.67,14.01),j+700+s,1 if j%2 else 2)
            instance(bench(),'Walk  •  Seat',STEPS,(s*121.261,y-.35,-.016),s*pi/2)
            if j%3==1:
                put('carriage',s*134.79,y+.54,R(-.1,.079),col=CARTS)
    # Flanking coffee rooms under the south and east ranges.
    for j,(x,y,a) in enumerate(((140.8,-36.5,-pi/2),(-140.87,-33.33,pi/2),
             (-140.79,-24.51,pi/2),(-140.82,-130.35,pi/2),(46.511,-186.67,pi),
             (57.32,-186.67,pi),(-34.11,-186.65,pi))):
        put('coffee',x,y,a,z=-.013,col=TEA)

def high_garden(plan):
    rng=Random(352)
    R=rng.uniform
    centre=(0,287.33)
    head=Batch()
    extents=[(-180,207,180,368)]
    for x0,y0,x1,y1 in extents+list(plan['greenplots']):
        w=x1-x0
        d=y1-y0
        cx,cy=(x0+x1)*.5,(y0+y1)*.5
        # Diamond and cross paths divide grass into eight cut beds.
        p=box(x0,y0,x1,y1)
        paths=[[(x0,y0),(x1,y1)],[(x1,y0),(x0,y1)],
              [(cx,y0),(cx,y1)],[(x0,cy),(x1,cy)]]
        if w>220:paths.extend([[(cx-92,y0),(cx-92,y1)],[(cx+92,y0),(cx+92,y1)],
                              [(x0,cy),(cx,y0),(x1,cy),(cx,y1),(x0,cy)]])
        width=7.36 if w>220 else 3.628
        lawns=p.difference(union_all([LineString(path).buffer(width*.5,join_style=2) for path in paths]))
        lawns=lawns.difference(disk(cx,cy,15 if w>220 else 6))
        page(head,p,-.009,'dirt',1.172)
        for plot in get_parts(lawns):
            page(head,plot,.021,'grass',R(.714,1.037))
            inner=plot.buffer(-3.11)
            if inner.area<45:continue
            n=int(inner.area/(114 if w>220 else 101))
            for j in range(n):
                for attempt in range(12):
                    x,y=R(*inner.bounds[::2]),R(*inner.bounds[1::2])
                    if inner.covers(Point(x,y)):break
                else:continue
                place_tree(x,y,R(7.4,13.9),rng.randrange(1402),0 if w<180 else 1,LAWN)
        if w>220:
            instance(fountain(),'North garden  •  Armillary',FOUNTAINS,(cx,cy,.011))
        else:
            head.cyl((cx,cy,-.027),(cx,cy,.329),2.691,'stone',n=12)
            head.cyl((cx,cy,.26),(cx,cy,.713),1.652,'sandstone',n=12)
            head.cyl((cx,cy,.632),(cx,cy,7.872),.619,'marble',n=8,r2=.246)
            head.ball((cx,cy,8.197),.536,'copper',n=12,rings=9)
    for y in (202.4,371.9):
        for j in range(32):
            x=-182.47+11.768*j
            if abs(x)<12:continue
            instance(cypress(j%3),'North  •  Yew',LAWN,(x,y,-.036),.68*j,R(.761,1.128))
    head.finish('North park  •  Axial paths',LAWN)

@lru_cache(None)
def daisies(seed):
    b=Batch()
    rng=Random(81572+seed)
    R=rng.uniform
    colours=((.877,.135,.153),(1.05,.56,.123),(1.04,1.07,.999),(.362,.255,.693))
    for i in range(37):
        x,y=R(-1.684,1.69),R(-.687,.678)
        root=Vector((x,y,0))
        peak=Vector((x+R(-.147,.145),y+R(-.126,.134),R(.28,.551)))
        b.cyl(root,peak,.0061,'leaf',n=4,r2=.0031)
        for k in range(7):
            p=root.lerp(peak,R(.03,.83))
            foliate(b,p,R(0,tau),R(-.7,1.166),R(.131,.219),.048,.047,'leaf',R(.516,.984))
        tint=colours[seed%4]
        b.ball(peak,(.037,.036,.023),'blossom',n=7,rings=3,tint=(1.131,.577,.076))
        for j in range(9):
            foliate(b,peak,j*tau/9+.344,R(.041,.631),R(.047,.087),.028,.009,'blossom',tint)
    return b.data('Anemone  •  Stand '+str(seed))

def header_pool():
    b=Batch()
    rng=Random(40)
    b.box((0,0,.042),(17,91,.152),'granite')
    b.box((0,0,.119),(16.8,90.8,.036),'rill')
    for i,(w,d) in enumerate(((17,91),(91,17),(17,91),(91,17))):
        with b.transform(rot=i*pi/2):
            n=round(w/1.334)
            for j in range(n):
                x=w*((j+.5)/n-.5)
                b.box((x,d*.5,.21),(w/n-.009,.474,.581),'stone',bevel=.031,tint=rng.uniform(.68,1.064))
                b.box((x,d*.5,.537),(w/n-.012,.613,.136),'marble',bevel=.024,tint=rng.uniform(.776,.994))
                b.box((x,d*.5+.432,.113),(w/n-.009,.461,.266),'sandstone',bevel=.018,tint=.749)
    # Carved nozzles throw slender sprays back into the basin.
    for s in (-1,1):
        for j in range(8):
            y=(j-3.5)*10.67
            with b.transform((s*8.536,y,0),pi if s>0 else 0):
                b.box((0,0,.637),(.782,.802,.925),'sandstone',bevel=.048)
                b.box((0,0,1.094),(.88,.893,.126),'marble',bevel=.032)
                b.cyl((0,0,1.138),(0,0,1.383),.272,'copper',n=14,r2=.176)
                b.ball((0,0,1.412),(.303,.21,.208),'copper',n=16,rings=8)
                b.cyl((.179,0,1.41),(.398,0,1.481),.097,'brass',n=12,r2=.059)
                jet(b,rng,(.398,0,1.48),2.423,1.553,1.064,.031)
    for j in range(4):
        y=(j-1.5)*21.32
        with b.transform((0,y,.094)):
            lathe(b,[(0,1.114),(.487,1.014),(.724,.481),(.867,.582),(.959,.327),
                     (1.169,.31),(1.225,.625),(1.432,.347),(1.826,.111)],'copper',n=24)
            for i in range(6):
                with b.transform(rot=tau*i/6):
                    jet(b,rng,(.418,0,1.31),1.633,1.318,.965,.032)
            jet(b,rng,(0,0,1.661),.286,2.762,1.352,.06)
    return hydraulics.register(b,'Waterworks  •  Jet basins')

def pool_water():
    # A closed volume with a regular upper mesh, sharp waterline and no air gaps.
    b=Batch()
    nx,ny=149,727
    hits=[(s*5.715,(j-3.5)*10.67) for s in (-1,1) for j in range(8)]
    for j in range(4):
        offset=(j-1.5)*21.32
        hits.append((.286,offset))
        hits.extend((2.051*cos(tau*i/6),2.051*sin(tau*i/6)+offset) for i in range(6))
    x,y=np.meshgrid(np.linspace(-8.325,8.325,nx),np.linspace(-45.3425,45.3425,ny))
    z=hydraulics.basin(b,x,y,hits,.433)
    pts=list(zip(x.ravel(),y.ravel(),z.ravel()))
    faces=[]
    for j in range(ny):
        for i in range(nx):
            if i and j:
                p=j*nx+i
                faces.append((p-nx-1,p-nx,p,p-1))
    rim=list(range(nx))+[j*nx+nx-1 for j in range(1,ny)]
    rim+=[(ny-1)*nx+i for i in range(nx-2,-1,-1)]+[j*nx for j in range(ny-2,0,-1)]
    n=len(pts)
    for j,id0 in enumerate(rim):
        pts.append((*pts[id0][:2],.102))
        k=(j+1)%len(rim)
        faces.append((id0,n+j,n+k,rim[k]))
    for i in range(len(rim)):
        faces.append((n+(i+1)%len(rim),n+i,n+len(rim)))
    pts.append((0,0,.102))
    b.mesh(pts,faces,'water',smooth=True)
    return b.data('Pools  •  Surface')

def approach():
    water=pool_water()
    basin=header_pool()
    rng=Random(662)
    R=rng.uniform
    for s in (-1,1):
        x=42.167*s
        instance(basin,'South  •  Jet fountain',FOUNTAINS,(x,-91,-.027))
        instance(water,'Pool  •  Current',FOUNTAINS,(x,-91,-.027))
        for i in range(8):
            y=-147+i*16.11
            for side in (-1,1):
                t=x+side*13.132
                instance(cypress((s+i)%3),'Reservoir  •  Cypress',LAWN,(t,y,-.032),R(0,tau),R(.773,1.23))
                if i not in (0,7):
                    instance(bench(True),'Basin  •  Seat',LAWN,(t-side*1.53,y+2.07,-.026),-side*pi/2)
        for j,yc in enumerate((-57.28,-123.92)):
            # Formal clipped panels, paths and cut-flower borders.
            xx=88.732*s
            w=46.26
            d=53.46
            bed(xx,yc,w,d,False,z=-.031)
            for k in (-1,1):
                a=xx+k*(w*.5-1.5)
                trim(a,yc-d*.5+1.4,a,yc+d*.5-1.4,.911,z=.129)
                trim(xx-w*.5+1.4,yc+k*(d*.5-1.4),xx+w*.5-1.4,yc+k*(d*.5-1.4),.911,z=.129)
                for p in range(4):
                    y=yc+(p-1.5)*12.77
                    place_tree(a-k*3.32,y,R(8.16,13.611),j*88+s*4+k+p*3,1,LAWN,z=.073)
                for i in range(10):
                    instance(daisies((i//3+j)%4),'Delphiniums  •  Border',LAWN,
                        (a-k*1.33,yc+(i-4.5)*4.37,.112),pi/2+R(-.04,.04),(1.263,.949,R(.77,1.07)))
            m=Batch()
            with m.transform((xx,yc,.185)):
                for i in range(4):
                    with m.transform(rot=i*pi/2):
                        m.box((0,9.68,.018),(2.227,19.35,.102),'dirt',tint=.895)
                        for k in range(7):
                            px=9.83*cos(k*pi/12)
                            py=9.83*sin(k*pi/12)
                            instance(daisies((k//4+s+j)%4),'Roses  •  Border',LAWN,
                                    (xx+px*cos(i*pi/2)-py*sin(i*pi/2),yc+py*cos(i*pi/2)+px*sin(i*pi/2),.113),k*pi/12+i*pi/2+pi/2,.738)
                m.cyl((0,0,-.064),(0,0,.092),3.653,'gravel',n=28)
                lathe(m,[(.09,1.721),(.47,1.654),(.53,1.214),(.81,1.302),
                         (1.05,.649),(2.47,.496),(2.73,.891),(2.882,.937)],'marble',n=24)
                m.ball((0,0,3.432),.619,'copper',n=20,rings=14)
                m.cyl((0,0,3.902),(0,0,4.731),.146,'gold',n=10,r2=.026)
            m.finish('Walk  •  Rosette and sundial',LAWN)
        for i,y in enumerate((-161.79,-91.,-21.31)):
            for x in (32,61.43,113.66):
                lamp(x*s,y,i*.017,s=1.047)
        for k in (-1,1):
            for j in range(5):
                y=-142.02+j*26.34
                x=s*(20.127+1.181*k)
                if k==-1:
                    instance(bench(),'Avenue  •  Seat',STEPS,(x,y,.013),pi*s*.5)
                else:
                    place_tree(x,y,R(8.605,13.12),j*57+s,1,LAWN,z=-.018)

def build(plan):
    land()
    pavements(plan)
    inlay()
    forecourt()
    high_garden(plan)
    approach()
