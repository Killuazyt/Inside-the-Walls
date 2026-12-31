"""The market gardens of Mitras and the south court. Metres, Z up.

Call once after regency, reservoir and the upper town. The paving and the
lake retain their original survey. The rough outer ground is re-triangulated
with the banks, road margins, farmyards and field boundaries as breaklines.
"""
from math import sin, cos, pi, tau, atan2, hypot, sqrt, floor, ceil
from random import Random
from functools import lru_cache
from collections import defaultdict
import bpy
import numpy as np
import shapely as sg
from shapely.geometry import Polygon, Point, LineString, box, MultiPoint
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
from kit import Batch, instance, group
from materials import get
from royal_plan import RIVER_X, PALACE_CENTER, RADIUS, disk
from valley import mixstep, valnoise, LAND, WOOD, FIELD
from canal import WATER_LEVEL, RIVER
from district import CARTS
from inner_dress import put, FLORIST
from inner_life import InnerWorkshop
from parterre import bench

HOMESTEADS='07  |  Outlying parishes  ·  城郊农庄'
GROVES='07  |  Windbreaks and orchards  ·  果园与林带'
CAUSEWAYS='07  |  Post roads  ·  郊外驿道'
EMBASSY='05  |  Embassy shops  ·  使馆街铺'
COURIERS='05  |  Royal posts  ·  车马与驿递'
APRON='03  |  Embassy paving  ·  使馆街石路'
X=RIVER_X
Y=PALACE_CENTER
LIMIT=7210.
JOIN=1604.
CROSSINGS=(-1165.,1231.)

# Interpolate one set of river stations for *all* the ground, water and
# tree queries. No long chords skipping a bend in the narrow river channel.
def _stations():
    t=np.unique(np.r_[np.arange(0,1200,14),np.arange(1200,2550,21),
                      np.arange(2550,LIMIT-JOIN,36),LIMIT-JOIN,LIMIT-JOIN+45])
    rows=[]
    for side in (-1,1):
        step=mixstep(0,185,t)
        x=X+step*(side*(116*np.sin(t/346)+39*np.sin(t/68+side))+
                  37*np.sin(t/134+side*2)+7*np.cos(t/33))
        w=7+step*(10.8+3.6*np.sin(t/83)+3.1*np.cos(t/137+side)+
                  2.2*np.sin(t/27+side)+6*mixstep(400,3500,t))
        rows.append(np.stack(((t+JOIN)*side,x,w),axis=1)[::side])
    return tuple(np.vstack(rows).T)

STATIONS,CENTRES,WIDTHS=_stations()

def stream(y):
    return np.interp(y,STATIONS,CENTRES),np.interp(y,STATIONS,WIDTHS)

def height(x,y):
    r=np.hypot(x,y-Y)
    local=mixstep(905,1230,r)
    hills=mixstep(1220,3640,r)
    high=mixstep(2170,4600,r)
    low=valnoise(x,y,334,254)*11+valnoise(x,y,119,891)*3.6+valnoise(x,y,54,42)*1.14
    ridge=np.abs(valnoise(x,y,781,734)+.34*valnoise(x,y,352,101)+.145*valnoise(x,y,177,527))
    shoulder=np.maximum(.0,1.-ridge)
    slope=hills*(65+78*shoulder+42*valnoise(x,y,690,289))+high*(177*shoulder**2+41)
    m,w=stream(y)
    d=np.abs(x-m)-w
    widening=mixstep(JOIN,JOIN+120,np.abs(y))
    # The vertical ashlar faces end at the mill head. Downstream the
    # cross section opens into a shelving bank with a shingle foreshore.
    bed=-4.60+4.53*mixstep(-.14-3.9*widening,.58+6.45*widening,d)
    relief=(local*(11.2+low)+slope)*mixstep(5,184+hills*589,d)
    apron=mixstep(886,894,r)*.037
    return bed+relief-.003+apron

def unit(u):
    return u/np.maximum(1.e-10,np.linalg.norm(u,axis=-1,keepdims=True))

def spine(points):
    """Short Catmull-Rom runs pass through the surveyed junctions."""
    p=np.asarray(points,dtype=float)
    q=np.vstack([p[0]-(p[1]-p[0]),p,p[-1]+(p[-1]-p[-2])])
    rows=[]
    for a,b,c,d in zip(q,q[1:],q[2:],q[3:]):
        length=np.linalg.norm(c-b)
        n=max(2,ceil(length/min(92,max(14,.021*np.linalg.norm(b)))))
        t=np.arange(n)[:,None]/n
        m=.5*length*(unit(b-a)+unit(c-b))
        k=.5*length*(unit(c-b)+unit(d-c))
        rows.extend((1-t)**2*((1+2*t)*b+t*m)+t**2*((3-2*t)*c+(t-1)*k))
    return np.vstack((rows,p[-1]))

def roads(plan):
    # The cardinal post roads, four longer diagonal routes, then the
    # shorter market lanes that merge into them around the farms.
    ways={
      0:[(0,-1030),(75,-1305),(28,-1593),(192,-1940),(105,-2510),(249,-3220),(85,-4510),(0,-7100)],
      1:[(-37,1220),(64,1474),(88,1971),(-25,2359),(198,3153),(242,4510),(95,7130)],
      2:[(1230,213),(1651,100),(2109,288),(2919,150),(4112,390),(7210,556)],
      -2:[(-1246,235),(-1507,145),(-1937,159),(-2617,354),(-3222,130),(-4243,271),(-7130,155)],
      5:[(1177,54),(1401,-28),(1651,100)],
      6:[(1088,492),(1308,406),(1547,424),(1627,322),(1651,100)],
      7:[(881,832),(1082,1098),(1320,1161),(1716,1519),(2128,1721),(2864,2531),(4885,5120)],
      8:[(516,1137),(699,1195),(842,1191),(1082,1098)],
      9:[(133,1225),(103,1356),(64,1474)],
      10:[(-416,1129),(-431,1231),(-528,1492),(-502,1686),(-712,1812),(-1141,1623)],
      11:[(-738,971),(-941,1098),(-1000,1436),(-1141,1623),(-1375,1937),(-1994,2383),(-2992,3509),(-5161,5060)],
      12:[(-959,537),(-1068,722),(-1211,849),(-941,1098)],
      13:[(-1174,101),(-1386,75),(-1507,145)],
      14:[(-1051,-285),(-1211,-417),(-1570,-355),(-1812,-112),(-1937,159)],
      15:[(-932,-634),(-1035,-773),(-1450,-1087),(-1633,-1465),(-2238,-1802),(-3031,-2774),(-5313,-4775)],
      16:[(-491,-1073),(-532,-1165),(-826,-1208),(-1135,-1014),(-1450,-1087)],
      17:[(-68,-1003),(-41,-1159),(75,-1305)],
      18:[(448,-1223),(408,-1461),(243,-1514),(28,-1593)],
      19:[(856,-859),(1131,-1050),(1418,-1454),(1874,-1720),(2134,-2120),(3197,-3274),(5480,-4604)],
      20:[(1097,-411),(1159,-682),(1351,-834),(1131,-1050)]
    }
    result=[]
    def lane(p,start,end):
        ds=np.hypot(p[:,0],p[:,1]-Y)
        w=(end+(start-end)*(1-mixstep(896,1064,ds)))*.5
        w*=1+.038*np.sin(ds*.068+p[:,0]*.052)*mixstep(898,991,ds)
        d=unit(np.gradient(p,axis=0))
        lateral=np.column_stack((-d[:,1],d[:,0]))*w[:,None]
        geom=Polygon(np.vstack([p+lateral,(p-lateral)[::-1]]))
        if not geom.is_valid: geom=geom.buffer(.0)
        result.append((p,w,geom))
    for key,guide in ways.items():
        nodes,start=plan['paths'][abs(key)]
        a,b=np.asarray(nodes,dtype=float)[::(-1 if key in (0,-2) else 1)][-2:]
        direct=unit(b-a)
        delta=b-np.array((0.,float(Y)))
        length=delta@direct-sqrt((delta@direct)**2-delta@delta+884**2)
        q=b-length*direct
        path=np.vstack((q,q+10*direct,spine([b]+guide)))
        lane(path,start,8.5 if abs(key)<=2 else 6.65 if key in (7,11,15,19) else 4.82)
    for pts in (
        [(-431,1231),(-301,1231),(-238,1231),(-103,1268),(-37,1220)],
        [(-532,-1165),(-330,-1165),(-211,-1165),(-41,-1159)],
        [(-416,1129),(-669,1116),(-738,971)],
        [(133,1225),(347,1321),(516,1137)],
        [(881,832),(1018,649),(1088,492)],
        [(-1246,235),(-1210,506),(-1211,849)],
        [(-1174,101),(-1211,-61),(-1051,-285)],
        [(1177,54),(1211,-168),(1097,-411)],
        [(-1211,-417),(-1198,-684),(-1035,-773)],
        [(448,-1223),(629,-1092),(856,-859)],
        [(-68,-1003),(-163,-1075),(-194,-1149),(-211,-1165)],
        [(1131,-1050),(1670,-918),(1844,-623),(2094,-342),(2109,288)],
        [(1627,322),(1713,632),(1436,1061),(1320,1161)],
        [(-1507,145),(-1641,474),(-1628,848),(-1383,1148),(-1000,1436)],
        [(-1570,-355),(-1513,-605),(-1627,-818),(-1450,-1087)]):
        w=6.34 if len(result)<22 else 3.86
        lane(spine(pts),w,w)
    for end in (1,-1):
        for side in (-1,1):
            y0=911 if end>0 else 742
            # The wheel ruts of the horse towpath narrow near the intake.
            pts=[(X+side*9.88,end*y0),(X+side*9.88,end*1421),
                 (X+side*12.34,end*1559),(X+side*15.32,end*1607)]
            # The masonry ends at the intake. Continue on each natural bank
            # as a narrowing footpath instead of cutting off at the last wall.
            for v in (1622,1646,1671,1714,1738,1767,1814):
                c,half=stream(v*end)
                pts.append((c+side*(half+8.32+1.371*cos(v*.049)),v*end))
            p=spine(pts)
            lane(p,3.95,3.73*(1.-.948*mixstep(1578,1814,np.abs(p[:,1]))))
    return result

def rectangle(x,y,w,d,a):
    c,s=cos(a),sin(a)
    return Polygon([(x+c*u-s*v,y+s*u+c*v) for u,v in
                    ((-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2))])

def cottages(ways,rng):
    """Road-front villages, then scattered backyard barns and country houses."""
    R=rng.uniform
    buffer=[g.buffer(1.14,quad_segs=1) for _,_,g in ways]
    roads=sg.STRtree(buffer)
    result=[]
    buckets=defaultdict(list)
    def settle(x,y,a,depth,span,yard,kind):
        r=hypot(x,y-Y)
        if not 894<r<2480:return
        mid,w=stream(y)
        if abs(x-mid)<w+18 or (abs(y)>1592 and abs(x-mid)<w+38):return
        if min(abs(y-k) for k in CROSSINGS)<11 and abs(x-X)<36:return
        test=rectangle(x,y,span+2.,depth+1.84,a)
        if len(roads.query(test,predicate='intersects')):return
        if test.distance(Point(0,Y))<886.:return
        u,v=floor(x/24.),floor(y/24.)
        for i in range(u-1,u+2):
            for j in range(v-1,v+2):
                if any(test.intersects(other) for other in buckets[i,j]):return
        xx,yy=np.asarray(test.exterior.coords).T
        altitudes=height(xx,yy)
        if np.ptp(altitudes)>2.98:return
        buckets[u,v].append(test)
        patch=rectangle(x+.5*yard*sin(a),y-.5*yard*cos(a),span+R(2,6),depth+yard+2,a+R(-.034,.029))
        result.append((x,y,a,depth,span,patch,kind))
    for i,(p,w,_) in enumerate(ways[:-4]):
        for side in (-1,1):
            lengths=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
            k=R(12,30)
            while k<lengths[-1]:
                j=max(0,min(len(p)-2,np.searchsorted(lengths,k)-1))
                t=(k-lengths[j])/(lengths[j+1]-lengths[j])
                direction=unit(p[j+1]-p[j])
                front=p[j]*(1-t)+p[j+1]*t
                r=hypot(front[0],front[1]-Y)
                if r>2650:break
                road=w[j]*(1-t)+w[j+1]*t
                d,span=R(7.9,13.6),R(9.2,17.6)
                setback=R(2.77,6.28)
                if r>1060:setback+=R(0,6)
                a=atan2(direction[1],direction[0])+(pi if side<0 else 0)+R(-.047,.047)
                x=front[0]-sin(a)*(road+setback+d*.5)
                y=front[1]+cos(a)*(road+setback+d*.5)
                cluster=.64+.44*cos((k-i*23)*.029)+.23*sin(.047*k)
                density=.957 if r<987 else .59 if r<1240 else .301 if r<1620 else .143
                if rng.random()<density*(1 if r<987 else cluster):
                    kind=rng.choice((1,2,4) if r<1010 else (0,1,2,3))
                    settle(x,y,a,d,span,setback,kind)
                    if rng.random()<.467:
                        setback2=R(.5,3.5)
                        rear=R(12.03,16.43)
                        settle(x-sin(a)*rear+cos(a)*R(-5,6),y+cos(a)*rear+sin(a)*R(-4,4),
                               a+rng.choice((0,pi/2))+R(-.063,.063),R(5.3,9.7),R(7.5,13.5),setback2,0)
                k+=R(11,18) if r<1340 else R(16,31)
    # A gradually broken fringe, with clearings between each group. Existing
    # houses fit inside the 884 m survey circle, including the back corners.
    for i in range(104):
        angle=tau*(i+R(-.3,.3))/104
        if rng.random()<.177:continue
        depth=R(7.9,12.6)
        for j in range(rng.randrange(2,6)):
            a=angle+(j-2)*R(.0148,.022)
            r=R(895.1,901.7)+2.*sin(angle*7)
            settle(r*cos(a),Y+r*sin(a),a+pi/2+R(-.057,.057),depth,R(9.32,15.9),r-888-depth*.5,rng.choice((1,2,4)))
    return result

def strip_fields(rng):
    """Contiguous crop strips that change bearing with each holding."""
    R=rng.uniform
    # Set the long boundaries first so neighboring furrows follow one
    # parcel instead of appearing as a checkerboard across the valley.
    seeds=[]
    for i in range(-12,13):
        for j in range(-12,13):
            x,y=(i+R(-.45,.45))*279,(j+R(-.45,.45))*279
            seeds.append((x,y))
    palette=[('wheat',(.74,.812,.529)),('wheat',(.974,.938,.702)),
             ('wheat',(.476,.774,.576)),('wheat',(.951,.74,.385)),
             ('wheat',(.704,.645,.396)),('field',(1.08,1.011,.749)),
             ('field',(.673,.867,.524)),('field',(.756,.795,.699)),
             ('field',(.511,.763,.631)),('soil',(1.661,1.556,1.264)),
             ('dirt',(.895,.844,.621))]
    parcels=[]
    for cell in sg.get_parts(sg.voronoi_polygons(MultiPoint(seeds))):
        cx,cy=cell.centroid.coords[0]
        r=hypot(cx,cy-Y)
        if r<739 or r>2990 or rng.random()<max(.064,(r-1640)/1230):continue
        a=R(-.39,.39)+.23*sin(cy*.003)+rng.choice((0.,pi*.5))
        u,v=cos(a),sin(a)
        p=np.asarray(cell.exterior.coords)-[cx,cy]
        local=Polygon(p@np.array(((u,-v),(v,u)))).buffer(-R(2.,7.),join_style=2)
        if local.is_empty:continue
        x0,y0,x1,y1=local.bounds
        step=R(34,77) if r<1690 else R(57,113)
        n=max(1,round((x1-x0)/step))
        lo=x0
        for k in range(n):
            hi=x1 if k+1==n else x0+(x1-x0)*(k+1)/n+R(-6,6)
            if rng.random()<.11:
                lo=hi
                continue
            mid=(y0+y1)*.5+R(-41,41)
            div=[y0,mid,y1] if y1-y0>161 and rng.random()<.69 else [y0,y1]
            for low,high in zip(div,div[1:]):
                patch=local.intersection(box(lo+1.38,low+1.6,hi-1.54,high-1.08))
                if patch.area<630:continue
                p=np.asarray(patch.segmentize(72).exterior.coords)[:-1]
                xx=cx+p[:,0]*u-p[:,1]*v
                yy=cy+p[:,0]*v+p[:,1]*u
                xx+=11*np.sin(.0083*yy+.0046*xx)+6*np.sin(.014*xx)
                yy+=8.6*np.sin(.0094*xx-.0051*yy)+3.86*np.cos(.021*yy)
                poly=Polygon(np.column_stack((xx,yy)))
                if not poly.is_valid:continue
                mat,tone=rng.choice(palette)
                parcels.append((poly,mat,tone,a))
            lo=hi
    return parcels

def triangulate(ways,dwellings,parcels):
    pts=[]
    edges=[]
    polys=[]
    surfaces=['field','wheat','dirt','soil','gravel','grass','mud']
    layers=[(0,(.89,.94,.764),0.)]
    def line(xy,closed=False):
        start=len(pts)
        pts.extend(xy)
        edges.extend((j-1,j) for j in range(start+1,len(pts)))
        if closed:
            edges.append((len(pts)-1,start))
    def border(geom,mat,tone,bearing=0.):
        for piece in sg.get_parts(geom):
            if piece.is_empty or piece.area<.098:continue
            line(list(piece.exterior.coords)[:-1],True)
            polys.append(piece)
            layers.append((surfaces.index(mat),tone,bearing))
    # Irregular survey points, densest across the inhabited belt. The
    # final surface shares vertices across every field and every cartway.
    rng=np.random.default_rng(946572)
    for lo,hi,n in ((884,1300,5500),(1300,2150,4930),(2150,3190,3965),
                    (3190,4520,3510),(4520,LIMIT,4220)):
        r=np.sqrt(rng.uniform(lo*lo,hi*hi,n))
        a=rng.uniform(0,tau,n)
        pts.extend(zip(r*np.cos(a),r*np.sin(a)+Y))
    a=np.linspace(0,tau,417)[:-1]
    line(list(zip(884*np.cos(a),884*np.sin(a)+Y)),True)
    line(list(zip(897*np.cos(a),897*np.sin(a)+Y)),True)
    line([(-LIMIT,-LIMIT),(LIMIT,-LIMIT),(LIMIT,LIMIT),(-LIMIT,LIMIT)],True)
    for p,m,t,a in parcels:border(p,m,t,a)
    for j,h in enumerate(dwellings):
        tone=.796+.098*sin(j*5.4)
        border(h[5],'gravel' if j%3==0 else 'dirt',(tone,tone,tone*.884))
    # Sample both sides of the earthwork at the river stations. The water
    # itself remains level, independent of the slope of the highlands.
    for s in (-1,1):
        y=np.r_[np.linspace(727,JOIN,40),STATIONS[STATIONS>JOIN]]*s
        c,w=stream(y)
        widening=mixstep(JOIN,JOIN+120,np.abs(y))
        for side in (-1,1):
            def contour(inner,outer):
                return list(zip(c+side*(w+inner+(outer-inner)*widening),y))
            for offset in ((-.24,-4.21),(.68,6.68),(4.86,18.9),(27,59),(64,169)):
                line(contour(*offset))
            near=contour(.21,.34)
            far=contour(.72,3.89)
            margin=contour(6.61,12.18)
            border(Polygon(near+far[::-1]),'mud',(.82,.863,.73))
            border(Polygon(far+margin[::-1]),'grass',(.68,.929,.719))
    for j,(p,w,path) in enumerate(ways):
        major=j<4
        border(path,'gravel' if major else 'dirt',(1.02,.966,.812) if major else (1.22,1.178,.889))
    tri=delaunay_2d_cdt(pts,edges,[],0,.008,False)
    xy=np.array(tri[0],dtype=np.float64)
    faces=np.array(tri[2],dtype=np.int32)
    del tri,pts,edges
    centroids=xy[faces].mean(axis=1)
    select=np.hypot(centroids[:,0],centroids[:,1]-Y)>883.81
    faces=faces[select]
    centroids=centroids[select]
    # Keep only referenced points. Winding consistently faces the sky.
    keep,remap=np.unique(faces,return_inverse=True)
    xy=xy[keep]
    faces=remap.reshape(faces.shape).astype(np.int32)
    p,q,r=xy[faces].transpose((1,0,2))
    orient=(q[:,0]-p[:,0])*(r[:,1]-p[:,1])-(r[:,0]-p[:,0])*(q[:,1]-p[:,1])
    if np.any(orient<0):faces[orient<0]=faces[orient<0,::-1]
    h=height(xy[:,0],xy[:,1])
    xyz=np.column_stack([xy,h]).astype(np.float32)
    # Fragments at intersections inherit the highest-priority land use.
    ids=np.zeros(len(faces),np.int32)
    i,j=sg.STRtree(polys).query(sg.points(centroids),predicate='within')
    np.maximum.at(ids,i,j+1)
    material=np.array([e[0] for e in layers],np.int32)[ids]
    tone=np.array([e[1] for e in layers])[ids]
    angles=np.array([e[2] for e in layers])[ids]
    x,y=centroids.T
    dist=np.hypot(x,y-Y)
    center,width=stream(y)
    bank=abs(x-center)-width
    f=h[faces].mean(axis=1)
    shade=mixstep(20,211,f)
    lush=valnoise(x,y,274,591)*.41+valnoise(x,y,99,892)*.171
    outer=valnoise(x,y,420,118)+.411*valnoise(x,y,157,753)
    tone*=np.where((ids==0)[:,None],
        np.stack((1.+lush-.408*shade,1.+.45*lush-.341*shade,.92-.36*lush+.097*shade),axis=1),1.)
    # Alternating pasture and mature wooded ridges. Keep the immediate
    # lowlands open enough to read the margins and the long river bends.
    woodland=mixstep(1490,3270,dist)*mixstep(-.671,.615,outer)
    tone*=1.-woodland[:,None]*np.array((.673,.557,.32))
    tone*=1.+.13*valnoise(x,y,52,527)[:,None]
    shore=bank<.74
    material[shore]=surfaces.index('mud')
    tone[shore]=(.529,.579,.467)
    uv=xy[faces].copy()
    u,v=uv.transpose(2,0,1).copy()
    c=np.cos(angles)[:,None]
    s=np.sin(angles)[:,None]
    uv[:,:,0]=u*c+v*s
    uv[:,:,1]=v*c-u*s
    mesh=bpy.data.meshes.new('Mitras  •  Valley and crofts')
    for key in surfaces:mesh.materials.append(get(key))
    mesh.vertices.add(len(xyz))
    mesh.vertices.foreach_set('co',xyz.ravel())
    mesh.loops.add(faces.size)
    mesh.loops.foreach_set('vertex_index',faces.ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set('loop_start',np.arange(0,faces.size,3,dtype=np.int32))
    mesh.update(calc_edges=True)
    mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=np.bool_))
    mesh.polygons.foreach_set('material_index',material)
    mesh.attributes.new('Patina','FLOAT_VECTOR','FACE').data.foreach_set('vector',tone.astype(np.float32).ravel())
    mesh.uv_layers.new(name='Metres',do_init=False).uv.foreach_set('vector',uv.astype(np.float32).ravel())
    mesh.update()
    tree=BVHTree.FromPolygons(xyz.tolist(),faces.tolist(),all_triangles=True)
    def ground(x,y):
        co=tree.ray_cast((x,y,1600.),(0,0,-1),4000.)[0]
        return co.z if co else float(height(x,y))
    return mesh,ground

def water_reach(side):
    """A watertight settling reach at either end of the existing 14 m cut."""
    b=Batch()
    y=np.r_[JOIN,JOIN+.91,JOIN+3.8,STATIONS[STATIONS>JOIN]]*side
    if side<0:y=y[::-1]
    center,width=stream(y)
    # At the joint, station zero duplicates all 31 measured channel points
    # and the wave equation of reservoir.surface(). Reduce to six spans
    # after the first row with a fan on each 2.33 m panel.
    xx=[]
    yy=[]
    rows=[]
    for c,w,v in zip(center,width,y):
        joint=abs(v)==JOIN
        extra=mixstep(0,115,abs(v)-JOIN)*3.2
        row=np.linspace(c-w-extra,c+w+extra,31 if joint else 7)
        rows.append(list(range(len(xx),len(xx)+len(row))))
        xx.extend(row)
        yy.extend([v]*len(row))
    x,y=np.asarray(xx),np.asarray(yy)
    h=.014*np.sin(3.94*x+2.37*y+np.sin(x*.813+y*2.13))+.009*np.sin(x*6.31-y*2.37)
    h+=.007*np.cos(x*2.137+y*1.4+np.sin(y*.83))+.007*np.sin(5.1*x+4.4*y)
    pts=list(zip(x,y,h+WATER_LEVEL))
    faces=[]
    for u,v in zip(rows,rows[1:]):
        if len(u)==len(v):
            faces.extend((a,a+1,c+1,c) for a,c in zip(u[:-1],v[:-1]))
        else:
            full,short=(u,v) if len(u)>len(v) else (v,u)
            for k in range(6):
                a=full[5*k]
                c=short[k]
                faces.extend((j,j+1,c)[::side] for j in range(a,a+5))
                faces.append((a+5,c+1,c)[::side])
    edge=rows[0][:-1]+[row[-1] for row in rows[:-1]]
    edge+=rows[-1][:0:-1]+[row[0] for row in rows[:0:-1]]
    # Pair the two river banks on the bed to avoid a long, concave ngon.
    feet={}
    for i in edge:
        feet[i]=len(pts)
        pts.append((x[i],y[i],-4.522))
    for a,c in zip(edge,edge[1:]+edge[:1]):
        faces.append((a,feet[a],feet[c],c))
    for j,(u,v) in enumerate(zip(rows,rows[1:])):
        ring=(u if j==0 else [u[0],u[-1]])+(v[::-1] if j==len(rows)-2 else [v[-1],v[0]])
        faces.append(tuple(feet[k] for k in reversed(ring)))
    b.mesh(pts,faces,'water',smooth=True)
    b.finish('Canal  •  Current in the '+('north' if side>0 else 'south')+' meadows',RIVER)

def towing():
    b=Batch()
    for s in (-1,1):
        start=928.93 if s>0 else 767.93
        for side in (-1,1):
            end=JOIN+.05
            x=X+side*7.37
            b.box((x,s*(start+end)/2,-2.27),(.814,end-start,4.52),'ashlar',tint=.663)
            b.box((x,s*(start+end)/2,.022),(.901,end-start,.161),'stone',tint=.861)
            for j in range(45):
                y=s*(start+(end-start)*(j+.5)/45)
                if any(abs(y-bridge)<4 for bridge in CROSSINGS):continue
                b.cyl((x,y,.064),(x,y,.574),.114,'dockoak',n=7,r2=.102)
                b.cyl((x,y,.45),(x,y,.508),.119,'iron',n=7)
    b.finish('Horse towpath  •  Cut banks',CAUSEWAYS)
    # Low single-span stone bridges on two of the farm roads. The working
    # canal remains open below the soffit.
    b=Batch()
    for y in CROSSINGS:
        with b.transform((X,y,0)):
            n=24
            for k in range(n):
                x0=(k-12)*1.16
                x1=x0+1.16
                def profile(x):
                    return .074+1.773*(1.+cos(pi*x/13.92))*.5
                z0,z1=profile(x0),profile(x1)
                for s in (-1,1):
                    y0=s*3.337
                    for top,depth,mat in ((.437,.33,'ashlar'),(.909,.42,'stone')):
                        b.beam((x0,y0,z0+top),(x1,y0,z1+top),depth,.159 if top>.88 else .861,mat,tint=.85)
                b.beam((x0-.013,0,z0-.22),(x1+.013,0,z1-.22),6.84,.461,'gravel')
                b.beam((x0-.027,0,z0-.548),(x1+.027,0,z1-.548),6.89,.411,'ashlar')
            for s in (-1,1):
                b.box((s*10.44,0,-1.37),(6.91,6.97,2.72),'ashlar')
                for k in (-10,0,10):
                    x=k*1.36
                    b.box((x,s*3.341,profile(x)+.351),(.58,.526,1.378),'quaystone')
                    b.box((x,s*3.342,profile(x)+1.07),(.642,.61,.167),'sandstone')
    b.finish('Grain road  •  Two stone bridges',CAUSEWAYS)

@lru_cache(None)
def stead(kind,variant):
    """Compact gabled byres, half-hipped cottages and taller coaching inns."""
    b=Batch()
    rng=Random(928+kind*4+variant)
    R=rng.uniform
    timber=kind==0
    floors=(1,1,2,2,3)[kind]
    h=(3.64,3.63,6.59,6.11,9.16)[kind]
    ridge=h+R(2.7,4.87)
    hips=(0,0,2.4,4.29,3.1)[kind] if variant!=2 else .0
    roof='slate' if variant==1 else 'tile'
    wall='plank' if timber else ('lime','ashlar','ochre','plaster','rose')[(kind+2*variant)%5]
    roof_tone=(.539,.706,.899) if roof=='slate' else (.863,.814,.705)
    b.box((0,0,-1.74),(12.14,10.09,4.14),'rubble',tint=.758)
    b.box((0,0,h*.5+.113),(12,10,h-.229),wall,tint=R(.874,1.103))
    b.box((0,0,h-.094),(12.64,10.69,.214),'timber',tint=.633)
    for s in (-1,1):
        side=[(-6.48,-5.42,h),(6.48,-5.42,h),(6.48-hips,0,ridge),(-6.48+hips,0,ridge)]
        b.face([(s*x,s*y,z) for x,y,z in side],roof,roof_tone)
        if hips:
            b.face([(s*6.48,-s*5.42,h),(s*6.48,s*5.42,h),(s*(6.48-hips),0,ridge)],roof,roof_tone)
        else:
            b.face([(s*6,-s*5.37,h-.12),(s*6,s*5.37,h-.12),(s*6,0,ridge)],wall,tint=.89)
    b.box((0,0,ridge+.042),(13.02-2*hips,.318,.232),'soot' if variant==1 else 'clay',tint=.849)
    if not timber:
        x=rng.choice((-1,1))*R(1.21,3.719)
        b.box((x,.965,ridge-.32),(.773,.712,2.98),'brick' if variant else 'ashlar')
        b.box((x,.965,ridge+1.094),(.963,.916,.284),'clay',tint=.665)
        if kind>=2:
            b.box((-x,-.791,ridge-.572),(.706,.748,3.11),'ashlar')
            b.box((-x,-.791,ridge+.951),(.892,.97,.213),'stone',tint=.671)
    for i in range(4):
        with b.transform(rot=i*pi/2):
            y=-5.016 if i%2==0 else -6.016
            step=2.47 if i%2==0 else 2.85
            count=5 if i%2==0 else 3
            for floor_id in range(floors):
                z0=.357+3.*floor_id
                if floor_id:
                    b.box((0,y+.044,z0-.166),(12.34 if i%2==0 else 10.34,.257,.19),'stone')
                for j in range(count):
                    x=step*(j-count//2)
                    front=j==count//2 and floor_id==0 and i==0
                    if timber and not front and j%2==0:continue
                    w=3.09 if timber and front else 1.424 if front else .956
                    h0=.103 if front else z0+.881
                    h1=z0+2.299
                    mat='timber' if front else 'glow' if rng.random()<.086 else 'glass'
                    b.face([(x-w/2,y,h0),(x+w/2,y,h0),(x+w/2,y,h1),(x-w/2,y,h1)],mat,tint=.64)
                    if front:
                        b.box((x,y-.103,h1+.071),(w+.371,.431,.231),'wood')
                        b.box((x,y-.272,.05),(w+.421,.732,.29),'stone')
                    elif not timber and i%2==0:
                        b.face([(x-.578,y,h0-.14),(x+.578,y,h0-.14),(x+.578,y,h0),(x-.578,y,h0)],'stone')
                        if i==0:
                            for s in (-1,1):
                                u=x+s*.79
                                b.face([(u-.223,y,h0),(u+.223,y,h0),(u+.223,y,h1),(u-.223,y,h1)],
                                       'shutter' if variant else 'russet',tint=.767)
    if kind in (2,4):
        for s in (-1,1):
            x=2.31*s
            z=h+.311
            b.box((x,-3.252,z+.417),(1.441,1.769,1.604),'plaster')
            b.box((x,-3.252,z+1.203),(1.764,2.103,.164),roof)
            b.face([(x-.394,-4.148,z+.082),(x+.394,-4.148,z+.082),
                    (x+.394,-4.148,z+.986),(x-.394,-4.148,z+.986)],'glass')
    return b.data('Steading  •  '+('Byre','Cottage','Orchard','Manse','Post house')[kind]+' '+str(variant))

def barns(plots,z):
    rng=Random(5570)
    R=rng.uniform
    for x,y,a,d,w,_,kind in plots:
        x1,y1=x+sin(a)*d/2,y-cos(a)*d/2
        # One flat floor datum, with a stepped foundation on the low side.
        base=.36*z(x,y)+.64*z(x1,y1)
        val=R(.69,1.072)
        ob=instance(stead(kind,rng.randrange(3)),'Parish  •  '+('Barn' if not kind else 'House'),
                    HOMESTEADS,(x,y,base),a,(w/12,d/10,R(.867,1.191)))
        ob.color=(val,val*R(.924,1.074),val*R(.83,1.094),1.)

@lru_cache(None)
def grove(seed,kind):
    """Rooted clusters of trees for the distant hills. Silhouettes split
    into separate crowns, using the same cut-leaf shader as the street elms."""
    from arbor import grove_material
    mat=grove_material()
    rng=Random(seed*145+378*kind)
    R=rng.uniform
    b=Batch()
    n=(1,4,8,12,6)[kind]
    for j in range(n):
        if kind==4:
            x=(j-3)*4.19+R(-.72,.72)
            y=R(-1.17,1.17)
        else:
            angle=j*2.39996+R(-.31,.31)
            r=sqrt(j)*R(3.46,5.28)
            x,y=r*cos(angle),r*sin(angle)
        h=R(9.4,18.31) if kind!=4 else R(4.74,8.32)
        radius=h*R(.227,.389)
        b.cyl((x,y,-4.3),(x+R(-.38,.39),y,h*.611),h*.0194,'bark',n=4,r2=h*.0061,caps=False)
        hue=rng.choice(((.059,.087,.036),(.061,.091,.019),(.081,.135,.033),(.117,.14,.038)))
        # Staggered oval sections on the denser boughs give the crowns a
        # rounded, uneven outline instead of the pointed tops of a fir.
        verts,uv,faces=[],[],[]
        phase=R(0,tau)
        for k in range(3):
            az=phase+k*2.39996+R(-.416,.416)
            level=(.557,.636,.756)[k]+R(-.032,.032)
            d=radius*R(.288,.612) if k<2 else radius*.197
            cx=x+d*cos(az)
            cy=y+d*sin(az)
            cap=radius*R(.739,1.024)
            depth=h*R(.212,.297)
            start=len(verts)
            verts.append((cx+.091*radius,cy,h*level-depth))
            uv.append((.5,.839))
            for row in range(2):
                for j in range(4):
                    a=az+j*tau/4+row*.813+R(-.194,.194)
                    width=cap*R(.837,1.18)
                    verts.append((cx+width*cos(a),cy+width*sin(a),h*level+(row*.864-.437+R(-.161,.152))*depth))
                    uv.append((j*.25,R(.921,1.129)))
            verts.append((cx+cap*R(-.319,.346),cy+cap*R(-.293,.217),h*level+depth))
            uv.append((.5,.941))
            for j in range(4):
                k0=start+1+j
                k1=start+1+(j+1)%4
                faces.extend(((start,k1,k0),(k0,k1,k0+4),(k1,k1+4,k0+4),
                              (start+9,k0+4,k1+4)))
        b.mesh(verts,faces,mat,uvs=uv,smooth=True)
        b.tints[-len(faces):]=[tuple(v*R(.832,1.276) for v in hue) for f in faces]
    return b.data('Hedgerow  •  %d.%d'%(kind,seed))

def shelter(ways,dwellings,parcels,z):
    rng=Random(23741)
    R=rng.uniform
    # First redrape the pre-existing belt of 3D elms, including displaced
    # trees now standing in a carriageway or courtyard.
    stock=[ob for ob in group(WOOD).objects if ob.name.startswith('Tree  •  Street and garden')]
    roads=sg.STRtree([geom for _,_,geom in ways])
    plots=sg.STRtree([p[5] for p in dwellings])
    def clear(x,y,r):
        if hypot(x,y-Y)<889+r:return False
        mid,half=stream(y)
        if abs(x-mid)<half+3.4+1.28*r:return False
        point=Point(x,y)
        if len(roads.query(point,predicate='dwithin',distance=r+.94)):return False
        if len(plots.query(point,predicate='dwithin',distance=r+.8)):return False
        return True
    placed=0
    for ob in stock:
        x,y,_=ob.location
        if not clear(x,y,2.4):
            for tries in range(94):
                xx=x+rng.gauss(0,31+.66*tries)
                yy=y+rng.gauss(0,31+.66*tries)
                if clear(xx,yy,2.4):
                    x,y=xx,yy
                    break
            else:
                x,y=X-42,R(1060,1140)
        ob.location=(x,y,z(x,y)-.136)
        placed+=1
    # Keep the higher-resolution trees along the wheel roads and towpath.
    # Use some of the original hillside stock as the country road allées.
    anchors=[]
    for i,(p,w,g) in enumerate(ways):
        if i>=20 and i<35:continue
        for j in range(1,len(p)-1):
            if hypot(p[j,0],p[j,1]-Y)>1640:break
            n=unit(p[j+1]-p[j-1])
            for s in (-1,1):
                if rng.random()>.82:continue
                x,y=p[j]+np.array((-n[1],n[0]))*s*(w[j]+R(3.27,6.39))
                if clear(x,y,2.04):anchors.append((x,y))
    # Carry two rows of the higher-resolution elms into the last inhabited
    # quay blocks, then break into irregular riparian groupings.
    for side in (-1,1):
        for yy in (906,916,927,938,-722,-734,-745,-756):
            x=X+side*14.82
            anchors.append((x,yy))
    trees_rng=Random(492904)
    for j in range(174):
        y=trees_rng.choice((-1,1))*trees_rng.uniform(961,2110)
        mid,half=stream(y)
        x=mid+trees_rng.choice((-1,1))*(half+trees_rng.uniform(18,113))
        for k in range(trees_rng.randint(2,7)):
            xx,yy=trees_rng.gauss(x,7),trees_rng.gauss(y,9)
            if clear(xx,yy,2.14):anchors.append((xx,yy))
    for i,(x,y) in enumerate(anchors):
        if i<len(stock):stock[i].location=(x,y,z(x,y)-.133)
    def clump(x,y,kind,scale=1.,angle=None):
        radius=(4,11.9,16.4,21.6,15.9)[kind]*scale
        if not clear(x,y,radius):return 0
        if abs(y)<2084 and abs(x-stream(y)[0])<108:return 0
        a=R(0,tau) if angle is None else angle
        tone=R(.61,1.21)
        ground=z(x,y)
        if radius>8:
            wz=max(0.,ground-min(z(x+radius*.71*cos(t),y+radius*.71*sin(t)) for t in (0,pi/2,pi,3*pi/2)))
            ground-=max(0,wz-2.31*scale)
        tree=instance(grove(rng.randrange(4),kind),'Trees  •  Parish',GROVES,
                      (x,y,ground-.144),a,(scale,scale*R(.801,1.169),scale*R(.813,1.243)))
        tree.color=(tone*R(.82,1.1),tone,tone*R(.84,1.32),1.)
        return (1,4,8,12,6)[kind]
    trees=0
    # A broken line of clipped hedges along the long side of selected crofts.
    for geom,mat,tone,a in parcels:
        if rng.random()>.357:continue
        p=np.array(geom.exterior.coords)
        length=np.linalg.norm(np.diff(p,axis=0),axis=1)
        j=int(length.argmax())
        d=unit(p[j+1]-p[j])
        a=atan2(d[1],d[0])
        count=max(1,round(length[j]/26.))
        for k in range(count):
            x,y=p[j]+(p[j+1]-p[j])*(k+.5)/count
            trees+=clump(x,y,4,R(.681,1.104),a)
    for side in (-1,1):
        for y in np.arange(900 if side>0 else 765,3550,10.7)*side:
            mid,half=stream(y)
            for k in (-1,1):
                if rng.random()>.61:continue
                x=mid+k*(half+R(12,54))
                trees+=clump(x,y+rng.gauss(0,4),rng.choice((0,0,1,2)),R(.67,.918))
    # Inner gardens thin into fields. Alternate open slopes with large,
    # irregular copses farther from the city, especially on the north hills.
    for i in range(367):
        a=R(0,tau)
        r=R(913,1499) if i<223 else R(1400,2740)
        x,y=r*cos(a),Y+r*sin(a)
        for j in range(rng.randrange(2,7)):
            kind=rng.choice((0,1,1,2)) if r<1360 else rng.choice((1,2,3))
            trees+=clump(x+rng.gauss(0,23),y+rng.gauss(0,27),kind,R(.731,1.25))
    for i in range(159):
        a=R(0,tau)
        r=R(1810,3820)
        x,y=r*cos(a),Y+r*sin(a)
        w=R(23,68)
        for j in range(rng.randrange(3,8)):
            trees+=clump(x+rng.gauss(0,w),y+rng.gauss(0,w),rng.choice((2,3)),R(.971,1.577))
    print('Mitras • Woodland, retained trees',placed,'copse trees',trees,flush=True)

def valley(plan):
    """Re-use the original hillside object, replacing only its staged mesh."""
    ways=roads(plan)
    dwellings=cottages(ways,Random(331159))
    parcels=strip_fields(Random(9871))
    data,z=triangulate(ways,dwellings,parcels)
    old=bpy.data.objects.get('Mitras  •  Hills')
    if old is None:
        old=instance(data,'Mitras  •  Hills',LAND)
    else:
        m=old.data
        old.data=data
        if not m.users:bpy.data.meshes.remove(m)
    for ob in list(group(LAND).objects):
        if ob.name.startswith('Canal towpath  •  Reach'):
            m=ob.data
            bpy.data.objects.remove(ob,do_unlink=True)
            if not m.users:bpy.data.meshes.remove(m)
    for s in (-1,1):water_reach(s)
    towing()
    barns(dwellings,z)
    shelter(ways,dwellings,parcels,z)
    print('Mitras • Country lanes',len(ways),'buildings',len(dwellings),'crop strips',len(parcels),flush=True)

# Street level. The front of each embassy is on x = ±145. The walk projects
# from the threshold to the street gutter, not into the carriage lane.
PAVEMENT=-.006
GUTTER=139.412
COACH=134.79
AXLE=.946

def embassy_lane(s):
    from canal import grid_mesh,grid_index
    # Ground setts cambered across the street. Finer intervals are reserved
    # for the two wheel rims running underneath the stationary coaches.
    cols=np.array([129.854,130.7,131.87,132.886,133.44,133.689,133.845,133.991,
                   134.21,134.733,135.34,135.581,135.739,135.878,136.099,136.369,
                   136.874,137.214,137.711,138.438,139.17])
    x0,y=np.meshgrid(cols if s>0 else cols[::-1],np.linspace(-166.,10.69,207))
    sway=(.107*np.sin(.278*y+s)+.064*np.cos(.392*y+.46*s)+.052*np.sin(.097*y))
    x=x0+sway*np.clip(1.-((x0-134.79)/4.4)**4,0.,1.)
    wear=np.zeros_like(x)
    for a in (-1,1):
        track=COACH+AXLE*a+sway
        stain=.632+.234*np.sin(y*.576+a*1.136)+.189*np.cos(.211*y-1.64*a)+.09*np.sin(1.84*y)
        wear+=np.clip(stain,0.,1.)*np.exp(-((x-track)/(.128+.026*np.sin(y*.421)))**2)
        # The older, fainter path bows into the inns and back to the lane.
        shift=1.219*np.sin(.062*y+s)+.347*np.cos(.253*y)
        wear+=.361*np.exp(-((x-track-shift)/.203)**2)*(.52+.45*np.sin(.261*y))
    edge=np.clip(abs(x0-134.55)/4.73,0.,1.)
    z=.0108-.024*edge**2+.0018*np.cos(x*2.64-y*1.429)-.0083*wear
    z-=.0114*(1-mixstep(0.,2.45,np.minimum(y+166.,10.69-y)))
    shade=.828+.045*np.cos(y[:-1,:-1]*.203+x[:-1,:-1]*1.69)-.181*wear[:-1,:-1]
    tone=np.stack((shade,shade*.975,shade*.917),axis=2)
    x*=s
    ob=grid_mesh('Embassy  •  Rutted carriage lane',APRON,np.stack((x,y,z),axis=2),
                 grid_index(x.shape[1],len(y)),np.stack((x,y),axis=2),'paving',tone=tone)
    attr=ob.data.attributes.new('Wheel Wear','FLOAT','POINT')
    attr.data.foreach_set('value',np.minimum(wear,1.).astype(np.float32).ravel())
    b=Batch()
    for y0,y1 in ((-160.12,-84.86),(-68.33,9.22)):
        w=144.513-GUTTER
        b.box((s*(GUTTER+w/2),.5*(y0+y1),PAVEMENT-.069),(w,y1-y0,.138),'paving',tint=.855)
    for xx in (129.657,GUTTER):
        # Copings and gratings are modular, set into a continuous dark drain.
        count=22
        for j in range(count):
            instance(drain(j%4),'Rain gully  •  Carved curb',APRON,
                     (s*xx,-162+j*8,0),pi if (xx==GUTTER)==(s<0) else 0)
    b.finish('Embassy  •  Flagged walk',APRON)

@lru_cache(None)
def drain(seed):
    b=Batch()
    rng=Random(136+seed)
    b.box((-.118,0,-.061),(.318,8.,.087),'granite',tint=.416)
    breaks=[-4]+[(j-4)+rng.uniform(-.126,.126) for j in range(1,8)]+[4]
    for y0,y1 in zip(breaks,breaks[1:]):
        b.box((.118,(y0+y1)*.5,-.042),(.232,y1-y0-.009,.148),'stone',bevel=.009,tint=rng.uniform(.589,1.063))
    if seed in (1,3):
        y=.36 if seed==1 else -2.109
        b.box((-.147,y,-.024),(.307,.618,.038),'black')
        for i in range(9):
            b.box((-.147,y+(i-4)*.069,-.004),(.308,.031,.028),'iron',bevel=.004)
        for s in (-1,1):
            b.box((-.144+s*.149,y,-.002),(.028,.683,.038),'rust',bevel=.004,tint=.721)
    return b.data('Street  •  Gully '+str(seed))

def palace_tracks():
    """Wear the surface the carriage actually travels over. No opaque decals."""
    from streets import STREETS
    for ob in list(group(STREETS).objects):
        if not ob.name.startswith('Paving  •  Relief'):continue
        mesh=ob.data
        xyz=np.empty((len(mesh.vertices),3),np.float32)
        mesh.vertices.foreach_get('co',xyz.ravel())
        x,y,z=xyz.T
        if x.min()<-129.1 or y.max()>72.1:continue
        central=x.min()<=-7.9 and x.max()>=7.9
        cross=y.min()<=-8. and y.max()>=-18.
        if not central and not cross:continue
        wear=np.zeros_like(x)
        for side in (-1,1):
            # Side-by-side tracks draw in for the central opening and
            # splay towards the drop-off on the far side of the gate.
            cx=side*(2.334+3.39*mixstep(-5,-45,y)+17.1*mixstep(18,39,y))
            sway=.127*np.sin(y*.297+side)+.196*np.cos(y*.161+side*.42)
            cx+=sway
            for j in (-1,1):
                u=x-cx-j*AXLE
                strength=.659+.217*np.sin(y*.671+.716*j)+.25*np.cos(.213*y-.29*side)+.103*np.sin(1.823*y+x)
                width=.118+.033*np.cos(y*.471+j)
                rut=np.exp(-(u/width)**2)
                old=np.exp(-((u-.381*np.sin(y*.061)-.228)/.215)**2)*.321
                wear+=(rut+old)*strength*mixstep(50,34,y)
                # The short arc of a carriage turning in off the avenue.
                r=np.hypot(x-side*16.8,y+24.83)
                turn=np.exp(-((r-11.4-j*AXLE)/.174)**2)
                wear+=turn*.529*mixstep(-27,-22,y)*mixstep(21,15,x*side)
        if cross:
            for q in (-10.71,-15.81):
                for side in (-1,1):
                    track=q+AXLE*side+.49*np.sin(x*.137)+.106*np.cos(x*.31)
                    wear+=np.exp(-((y-track)/.218)**2)*(.42+.26*np.sin(x*.146+side))
        wear=np.clip(wear,0.,1.)
        if not np.any(wear>.01):continue
        z-=wear*(.0092 if y.max()<=-5 else .0034)
        mesh.vertices.foreach_set('co',xyz.ravel())
        attr=mesh.attributes.get('Wheel Wear') or mesh.attributes.new('Wheel Wear','FLOAT','POINT')
        attr.data.foreach_set('value',wear.astype(np.float32))
        mesh.update()

def travel_bag(m,p,a,size):
    """Rolled edges, old brass rivets and a paper tag tucked under a strap."""
    b=m.b
    m.luggage(p,a,size)
    with b.transform(p,a,size):
        for s in (-1,1):
            for z in (.069,.289,.37):
                b.rope([(-.292,s*.216,z),(.291,s*.216,z)],.0046,'leather',n=5,tint=.361)
            for x in (-.292,.292):
                for z in (.059,.338):
                    b.cyl((x,s*.21,z),(x,s*.222,z),.0073,'brass',n=8,tint=.651)
            for x in (-.229,-.208,.208,.229):
                for k in range(16):
                    z=.057+.0161*k
                    if .2<z<.294:continue
                    b.face([(x-.0014,s*.229,z),(x+.0014,s*.229,z),
                            (x+.0014,s*.229,z+.009),(x-.0014,s*.229,z+.009)],
                           'rope',tint=.877)
        for x in (-.234,.234):
            for k in (-1,1):
                b.cyl((x,k*.158,.396),(x,k*.158,.404),.008,'brass',n=7,tint=.669)
        with b.transform((.132,.021,.394),.114):
            b.box((0,0,.001),(.166,.098,.003),'canvas',tint=(.912,.775,.557))
            for k in range(4):
                w=.087-.008*k
                b.box((-.017,.023-k*.014,.0028),(w,.002,.0004),'char',tint=.63)
            b.cyl((.049,-.011,.002),(.049,-.011,.005),.017,'fruit',n=12,tint=(.417,.027,.018))

@lru_cache(None)
def linked(name):
    m=InnerWorkshop(8273)
    if name=='chest':
        m.tackle_box((0,0,0),(.971,.563,.441),-.017,'wood')
        travel_bag(m,(.041,.011,.444),.112,.949)
        m.textiles((.119,.021,.821),.34,.301,.087,'red',.071,.836)
    elif name=='papers':
        m.newspaper((0,0,0),.015)
    elif name=='bag':
        travel_bag(m,(0,0,0),-.026,.788)
    elif name=='parcel':
        m.tackle_box((.0,0,0),(.698,.416,.39),-.039,'shutter')
        m.box_crate((-.023,.013,.392),.544,.348,.321,.059,'oak',True)
    elif name=='consignment':
        m.box_crate((.017,.019,0),.897,.532,.468,-.061,'wood',True)
        m.tackle_box((.096,.022,.469),(.668,.462,.346),.06,'russet')
        m.textiles((.067,.033,.814),.487,.398,.135,'canvas',.047)
        m.sack((-.689,-.074,.002),.623,.213,.289,stripe='blue')
    elif name=='packet':
        mail(m.b,(0,0,0),-.036)
    return m.b.data('Emissary  •  '+name.capitalize())

def mail(b,p,a):
    """A folded packet, corner flaps, twine and a seal in red wax."""
    with b.transform(p,a):
        for i in range(4):
            b.box((.003*i,.002*sin(i),.006+.009*i),(.268,.173,.008),'canvas',
                  rot=.024*cos(i),bevel=.0016,tint=(1.,.861,.716))
        b.face([(-.128,.082,.038),(-.01,-.045,.039),(.138,.082,.038)],'canvas',tint=(1.031,1.,.887))
        for x in (-.063,.096):
            b.rope([(x,-.083,.002),(x,-.088,.04),(x-.009,.088,.04),(x-.009,.086,.001)],.0022,'rope',n=5)
        b.cyl((.003,-.019,.038),(.003,-.019,.046),.021,'fruit',n=14,tint=(.421,.017,.011))
        b.cyl((.003,-.019,.045),(.003,-.019,.047),.013,'fruit',n=12,tint=(.247,.011,.004))
        b.box((.003,-.019,.047),(.011,.007,.002),'gold',bevel=.0004)

@lru_cache(None)
def rail(long):
    """Cast-iron hitch rail with bronze end knobs and dropped leather ties."""
    b=Batch()
    length=4.28 if long else 2.07
    for s in (-1,1):
        x=s*length/2
        b.box((x,0,.103),(.319,.33,.272),'granite',bevel=.019)
        b.cyl((x,0,.231),(x,0,1.147),.069,'iron',r2=.052,n=10)
        for z,r in ((.274,.091),(.347,.082),(.821,.079),(1.092,.076)):
            b.cyl((x,0,z-.029),(x,0,z+.028),r,'iron',n=10)
        b.ball((x,0,1.207),.089,'brass',n=10,rings=5,tint=.573)
    for z in (.616,1.013):
        b.cyl((-length/2,0,z),(length/2,0,z),.048,'iron',n=9)
    for j in range(3 if long else 1):
        x=.38*length*(j-1) if long else .238
        b.rope([(x+.097*cos(i*pi/10),-.053,.942+.097*sin(i*pi/10)) for i in range(21)],.011,'iron',n=5)
        if j==1:continue
        for k in range(2):
            q=x+.024*k
            b.rope([(q,.088*cos(i*pi/7),1.013+.073*sin(i*pi/7)-(.522-.146*k)*max(0,-sin(i*pi/7)))
                    for i in range(15)],.013 if not k else .009,'leather',n=5)
        b.box((x,-.084,.962),(.039,.032,.064),'brass',bevel=.003,tint=.662)
    return b.data('Hitching rail  •  '+('Grooms' if long else 'Stand'))

@lru_cache(None)
def guide_post():
    b=Batch()
    b.cyl((0,0,-.052),(0,0,.118),.278,'granite',n=8,r2=.252)
    b.cyl((0,0,.096),(0,0,.197),.238,'stone',n=8,r2=.227)
    b.cyl((0,0,.177),(0,0,.742),.183,'quaystone',n=8,r2=.157)
    b.cyl((0,0,.709),(0,0,.792),.229,'granite',n=8,r2=.197)
    b.cyl((0,0,.787),(0,0,.879),.194,'iron',n=12,r2=.125)
    b.ball((0,0,.921),.103,'brass',n=12,rings=6,tint=.682)
    for j in (-1,1):
        b.rope([(.059*cos(i*pi/9),j*.176,.637+.059*sin(i*pi/9)) for i in range(19)],
               .012,'iron',n=5)
    return b.data('Forecourt  •  Mooring bollard')

def gallery_posts():
    b=Batch()
    for s in (-1,1):
        # Preserve x = ±6.5 m at the main arch and ±2.3 m on each side
        # of the pedestrian passages centred on x = ±13.6 m.
        for col,x in enumerate((8.841,18.02)):
            for i in range(5):
                y=-.373-i*3.818
                xx=s*(x+.72*mixstep(1.,4.,i))
                instance(guide_post(),'Gate  •  Bollard',COURIERS,(xx,y,0))
                if i and i!=3:
                    q=s*(x+.72*mixstep(1.,4.,i-1))
                    b.rope([(xx+(q-xx)*j/22,y+.174+3.47*j/22,
                             .623-.323*sin(pi*j/22)) for j in range(23)],.018,'iron',n=5,tint=.464)
    b.finish('Gate  •  Dropped chains',COURIERS)

def florist_canopy(b):
    """The flower seller's striped canvas on a hinged wooden frame."""
    for s in (-1,1):
        x=1.564*s
        for y,z in ((-.957,2.346),(.899,2.744)):
            b.box((x,y,z*.5),(.076,.079,z+.018),'shutter',bevel=.006,tint=.71)
            b.box((x,y,.061),(.138,.146,.157),'iron',bevel=.009)
            for h in (.247,z-.32):
                b.box((x,y,h),(.091,.091,.073),'brass',bevel=.008,tint=.743)
        b.beam((x,-1.124,2.263),(x,1.062,2.724),.103,.089,'wood',bevel=.009)
        b.beam((x,.895,1.356),(x,-.041,2.497),.073,.072,'wood',bevel=.006)
        b.beam((x,-.957,1.861),(x,-.439,2.422),.067,.073,'wood',bevel=.004)
    for y,h in ((.9,2.738),(-.963,2.317)):
        b.cyl((-1.731,y,h),(1.731,y,h),.048,'wood',n=9)
        for s in (-1,1):
            b.ball((1.731*s,y,h),.069,'brass',n=9,rings=5)
    # Individually folded stripes and a weighted scalloped valance.
    n=11
    for i in range(n):
        mat='green' if i%2==0 else 'canvas'
        tint=(.681,.942,1.273) if mat=='green' else (1.067,.97,.814)
        rows=[]
        for j in range(10):
            t=j/9
            row=[]
            for k in range(7):
                u=k/6
                x=((i+u)/n-.5)*3.565
                y=1.124-2.307*t
                z=2.873-.522*t-.054*sin(t*pi)-.041*(1-(x/1.79)**2)
                z+=.012*cos(18.63*x+.442*sin(12*t+x))+.015*sin(3.747*x+1.1*t)
                row.append((x,y,z))
            rows.append(row)
        for a in (.137,.821,1.):
            new=[]
            for k,(x,y,z) in enumerate(rows[9]):
                new.append((x+.017*a,y-.014*a*(1+sin(21*x)),
                            z-a*(.113+.081*sin(pi*k/6)+.021*cos(x*6.663))))
            rows.append(new)
        points=[p for row in rows for p in row]
        faces=[(k,k+7,k+8,k+1) for k in range(len(points)-7) if k%7<6]
        uv=[(i*.323+k*.054,j*.237) for j in range(len(rows)) for k in range(7)]
        b.mesh(points,faces,mat,tint,uvs=uv,smooth=True)
        b.rope(rows[-1],.0046,'canvas',n=4,tint=.819)
    for s in (-1,1):
        x=s*1.56
        b.rope([(x,-.97,2.33),(x,-1.193,2.369),(x,-1.194,2.218),
                (x,-.957,1.88),(x,-.911,1.869)],.009,'rope',n=5,tint=.782)

@lru_cache(None)
def bouquet(kind):
    model=InnerWorkshop(8201+kind)
    shape,r,h,count,colours=[
        ('rose',.243,.389,12,((.327,.009,.021),(.817,.038,.041),(.699,.09,.118))),
        ('daisy',.221,.418,17,((.998,1.,.93),(.981,.914,.786),(.961,.807,.586))),
        ('tulip',.226,.465,17,((1.02,.491,.056),(.934,.291,.041),(.981,.691,.119))),
        ('tulip',.214,.512,15,((.529,.143,.359),(.433,.267,.701),(.812,.618,.764)))][kind]
    model.flower_pail((0,0,0),.164,.332,('copper','steel','copper','steel')[kind])
    model.bouquet((0,0,.328),r,h,shape,count,colours)
    return model.b.data('Cut flowers  •  '+('Madder roses','Daisies','Amber tulips','Purple tulips')[kind])

def pos(x,y,a,u,v):
    return x+u*cos(a)-v*sin(a),y+v*cos(a)+u*sin(a)

def florist(x,y,a):
    rng=Random(983)
    R=rng.uniform
    m=InnerWorkshop(4992)
    b=m.b
    florist_canopy(b)
    m.trestle((0,-.392,-.007),2.951,.854,.776,finish='oak')
    m.trestle((0,.596,-.007),2.957,.592,1.046,finish='wood')
    m.table_linen((-.011,-.396,.772),1.026,.863,.387,'sail','green')
    m.watering_can((1.029,-1.219,.002),-.617)
    m.shears((.173,-.68,.781),.247)
    b.face([(-.371,-.557,.781),(-.046,-.621,.782),(.304,-.302,.781),(.015,-.163,.781)],
           'canvas',tint=(.717,.62,.424))
    # A tied posy in progress. Lower each cut bloom until the actual bottom
    # petal touches its sheet of paper, then bring the stems together.
    for j,(u,v,r,bend) in enumerate(((-.279,-.347,.051,.061),(-.331,-.462,.055,.348),
                                  (-.216,-.503,.049,.538))):
        start=len(b.verts)
        m.blossom((u,v,0),r,(.03,-1.427,bend),'rose',((.769,.068,.044),(.513,.026,.058),(.883,.176,.082))[j])
        dz=.783-min(p[2] for p in b.verts[start:])
        for p in b.verts[start:]:p[2]+=dz
        b.rope([(u,v,dz),(-.176,-.421+j*.023,.797),(-.028,-.377+j*.01,.796),
                (.189+j*.029,-.29+j*.016,.784)],.0038,'leaf',n=5,tint=.817)
    # The front flap folds over the stems with a narrow cord around it.
    b.face([(-.138,-.482,.784),(.131,-.351,.784),(.107,-.267,.806),(-.18,-.368,.817)],
           'sack',tint=1.092)
    b.face([(-.18,-.368,.817),(.107,-.267,.806),(.153,-.239,.783),(-.126,-.279,.784)],
           'canvas',tint=(.75,.627,.453))
    b.rope([(-.026,-.437,.784),(-.041,-.387,.802),(-.059,-.327,.816),(-.077,-.254,.783)],.0036,'rope',n=5)
    for j in range(8):
        x0=R(-.486,.452)
        y0=R(-.777,-.593)
        b.cyl((x0,y0,.789),(x0+R(.013,.091),y0+R(-.027,.059),.792),.0027,'leaf',n=4)
    for i in range(3):
        u=.496+.12*i
        for h in (0.,.102):
            b.cyl((u,-.681,.781+h),(u,-.681,.79+h),.052,'oak',n=11)
        b.cyl((u,-.681,.788),(u,-.681,.883),.043,('red','green','canvas')[i],n=12)
    m.chair((-.47,.178,-.004),.493,-.19)
    m.box_crate((.047,.576,.001),.693,.538,.463,.024,'wood',True)
    m.box_crate((.072,.521,.464),.641,.482,.321,-.086,'oak',False)
    m.lantern((1.317,-.928,2.203),.349)
    b.cyl((1.317,-.928,2.244),(1.317,-.928,2.326),.008,'iron',n=5)
    b.finish('The rose seller  •  Morning cuttings',FLORIST,(x,y,PAVEMENT),a)
    # Shared pails in alternating heights. Their positions align with the
    # two actual trestles, rather than burying the stems inside the boards.
    petals=[(i,(u-2.5)*.469,.576,1.041,.98+.093*sin(u*1.591))
            for u,i in enumerate((3,1,2,0,1,0))]
    petals.extend(((0,-1.192,-.546,.77,1.14),(1,-.702,-.239,.77,.979),
                   (2,.648,-.294,.77,.972),(3,1.129,-.505,.77,1.053),
                   (1,-1.447,-1.279,.001,1.144),(0,-.847,-1.032,.001,.994)))
    for i,u,v,h,size in petals:
        px,py=pos(x,y,a,u,v)
        ob=instance(bouquet(i),'Bucket  •  Cut flowers',FLORIST,(px,py,PAVEMENT+h),
                    a+R(-1.661,1.947),size)
        ob.color=(R(.81,1.11),R(.838,1.034),R(.833,1.11),1.)
    # Stems and crushed petals below the stand collect against its feet.
    from botany import foliate
    b=Batch()
    for k in range(173):
        u,v=rng.gauss(-.717,.67),rng.gauss(-1.28,.221)
        if abs(u)>1.947 or v < -2.089:continue
        colour=rng.choice(((.76,.03,.04),(1.,.819,.509),(.39,.017,.042),(.82,.596,.741)))
        l=R(.032,.087)
        if k%3:
            foliate(b,(u,v,.0022),R(0,tau),R(.121,.526),l,l*.368,.004,'blossom',colour)
        else:
            foliate(b,(u,v,.0029),R(0,tau),R(.071,.171),l*1.64,l*.263,.004,'leaf',.747)
    b.finish('Rose petals and trimmings',FLORIST,(x,y,PAVEMENT),a)

def shops(plan):
    from district import prop
    from inner_dress import TEA
    # The old café terraces at two house fronts sat across the middle
    # doorways. Slide each into a neighboring bay, on the new pavement.
    for ob in list(group(TEA).objects):
        x,y,z=ob.location
        if not ob.name.startswith('Coffee'):continue
        if abs(x)>139. and -165.<y<10.:
            if x>0 and abs(y+36.50)<.04:y=-34.416
            if x<0 and abs(y+130.35)<.04:y=-135.692
            ob.location=(x,y,PAVEMENT+.0017)
        elif abs(y+186.67)<.05:
            x=43.362 if abs(x-46.511)<.1 else -38.864 if abs(x+34.11)<.1 else x
            ob.location=(x,y,-.022)
    # Anchor each stall by its own surveyed doorway, with its rear turned
    # towards the building. The central bay and both steps remain clear.
    lots={h['s']:h for h in plan['lots'] if h['z']=='Embassy'}
    h=lots[7916266]
    x,y=pos(h['x'],h['y'],h['a'],-5.027,-3.247)
    florist(x,y,h['a'])
    h=lots[2534369]
    x,y=pos(h['x'],h['y'],h['a'],5.447,-3.282)
    prop('fruit',x,y,h['a']-.057,z=PAVEMENT+.002,scale=.958,col=EMBASSY,tint=.881)
    for kind,x,y,a,scale in (
        ('cart',141.162,-101.374,-.069,.942),
        ('crates',143.101,-101.571,-1.484,.968),
        ('barrels',143.099,-99.593,-1.604,.857),
        ('baskets',141.125,-105.675,-1.156,.914),
        ('jars',143.121,-88.95,.47,.891),
        ('crates',143.221,-64.17,-1.412,.941),
        ('baskets',141.931,-63.669,-1.451,1.04),
        ('barrels',142.816,-45.104,-1.724,.847),
        ('crates',142.961,-14.891,-1.564,.897),
        ('cart',-141.314,-118.183,3.061,.936),
        ('crates',-142.941,-118.117,1.436,.956),
        ('barrels',-142.925,-99.606,1.409,.911),
        ('crates',-141.628,-99.676,1.631,.841),
        ('baskets',-141.663,-49.876,.729,.923),
        ('jars',-143.114,-63.445,1.743,.927),
        ('barrels',-142.942,-14.461,1.641,.818)):
        prop(kind,x,y,a,z=PAVEMENT+.001,col=CARTS if kind=='cart' else EMBASSY,scale=scale,tint=.799+.151*cos(x+y))
    for x,y,a in ((142.11,-126.341,-1.55),(-142.24,-144.619,1.59),(-141.61,-88.932,1.607),
                  (142.011,-24.611,-1.514)):
        instance(linked('consignment'),'Supplies  •  Incoming',EMBASSY,(x,y,PAVEMENT),a)
    for x,y,a in ((141.942,-136.55,-1.56),(-141.721,-125.266,1.603),
                  (141.192,-154.884,-1.544),(141.763,-5.511,-1.544)):
        instance(bench(),'Ambassadors  •  Bench',EMBASSY,(x,y,PAVEMENT+.003),a)
        px,py=pos(x,y,a,.455,-.038)
        instance(linked('bag'),'Satchel  •  Left on seat',EMBASSY,(px,py,PAVEMENT+.568),a+.048)
        px,py=pos(x,y,a,-.421,-.006)
        instance(linked('packet'),'Mail  •  Tied packet',EMBASSY,(px,py,PAVEMENT+.565),a-.13)

def _paving_height():
    """Collect only grids needed for the local ground contacts. Reading
    the native samples avoids constructing a second BVH of the whole town."""
    from streets import STREETS
    grids=[]
    for col in (STREETS,APRON):
        for ob in group(col).objects:
            if not ob.name.startswith(('Paving  •  Relief','Embassy  •  Rutted')):continue
            mesh=ob.data
            v=np.empty((len(mesh.vertices),3),np.float32)
            mesh.vertices.foreach_get('co',v.ravel())
            if v[:,0].min()<-145:continue
            width=np.searchsorted(v[:,1],v[0,1],side='right')
            if width<=1 or len(v)%width:continue
            grid=v.reshape((-1,width,3))
            grids.append((float(v[:,0].min()),float(v[:,0].max()),float(v[:,1].min()),float(v[:,1].max()),grid))
    def sample(x,y):
        if 139.42<abs(x)<144.513 and (-160.12<y<-84.86 or -68.33<y<9.22):return PAVEMENT
        for x0,x1,y0,y1,v in grids:
            if x0<=x<=x1 and y0<=y<=y1:
                q=(y-y0)*(len(v)-1)/(y1-y0)
                j=max(0,min(len(v)-2,int(q)))
                k=max(0,min(v.shape[1]-2,np.searchsorted(v[j,:,0],x)-1))
                u=(x-v[j,k,0])/(v[j,k+1,0]-v[j,k,0])
                t=q-j
                return float(((1.-t)*v[j,k,2]+t*v[j+1,k,2])*(1.-u)+
                             ((1.-t)*v[j,k+1,2]+t*v[j+1,k+1,2])*u)
        return -.034
    return sample

def sweepings(z=None):
    """Leaves lodge along the stone courses, with a few scuffed across
    the lane. Keep the swept central court comparatively clean."""
    from dressing import MARKS
    from botany import foliate
    z=z or _paving_height()
    rng=Random(58113)
    R=rng.uniform
    b=Batch()
    colours=((.858,.666,.377),(.685,.721,.282),(.761,.408,.118),(.464,.31,.186),
             (.381,.339,.221),(1.183,.754,.324),(.495,.579,.28))
    for s in (-1,1):
        clusters=[]
        for i in range(132):
            y=R(-160.,-7.)
            u=rng.choice((8.207,9.419,20.769,21.54,21.83,125.9,129.171,130.143,
                          139.022,139.824,143.742))
            if u>139 and -85<y<-68:continue
            clusters.append((u*s,y,R(.102,.421),R(.286,.981),rng.randint(5,16)))
        for i in range(37):
            x=R(1.,7.67) if i%2 else R(131.67,138.36)
            clusters.append((s*x,R(-161,-4),.343,.721,rng.randrange(2,7)))
        for i in range(23):
            clusters.append((s*R(17.2,49.),R(24.52,58.27),.312,.418,rng.randrange(1,6)))
        for cx,cy,rx,ry,n in clusters:
            for k in range(n):
                x,y=rng.gauss(cx,rx),rng.gauss(cy,ry)
                if abs(x)>144.01:continue
                level=z(x,y)+.0024
                a=R(0.,tau)
                length=R(.049,.172)
                if k%7==4:
                    b.ball((x,y,level-.0029),(length*.179,length*.138,length*.077),
                           'dirt' if k%2 else 'stone',n=4,rings=2,tint=R(.316,.866),rot=a)
                else:
                    hue=rng.choice(colours)
                    fold=R(.0041,.0151)
                    foliate(b,(x,y,level),a,R(.081,.231),length,R(.19,.371)*length,
                            fold,'straw',hue)
                    if k%4==2:
                        b.face([(x-.221*length*cos(a),y-.221*length*sin(a),level),
                                (x+.313*length*cos(a),y+.313*length*sin(a),level+.005),
                                (x-.003*sin(a),y+.003*cos(a),level+.003)],'oak',.71)
    b.finish('Curbside  •  Dried leaves and gravel',MARKS)

def dispatches(z):
    from district import prop
    # Waiting seats carry a selection of tied packets, folded dispatches
    # and travel cases. Where a seat already exists use its planked top.
    for i,(x,y,a) in enumerate(((-20.076,-76.487,pi/2),(20.069,-101.066,-pi/2),
                       (-27.589,35.111,-pi/2), (27.136,51.162,pi/2),
                       (119.638,1.679,0.),(-119.311,1.721,0.),
                       (-31.24,4.916,.038),(42.196,5.018,-.031))):
        h=z(x,y)+.001
        instance(bench(),'Royal posts  •  Waiting seat',COURIERS,(x,y,h),a)
        for item,u,t in (('bag',-.439,.031),
                         (('packet' if i%3 else 'papers'),.363,-.124)):
            if i in (3,5) and u<0:continue
            px,py=pos(x,y,a,u,-.034)
            instance(linked(item),'Waiting seat  •  '+item.capitalize(),COURIERS,
                     (px,py,h+(.566 if item=='bag' else .562)),a+t)
        if i in (0,2,3,6):
            px,py=pos(x,y,a,1.552,-.313)
            instance(linked('chest'),'Valises  •  Waiting',COURIERS,(px,py,z(px,py)+.002),a-.084,.887)
    for x,y,a in ((-26.87,-5.779,.016),(26.92,-5.721,-.027),
                  (79.181,-9.238,-.002),(-79.168,-9.32,.016),
                  (102.829,-9.211,.013),(-102.877,-9.243,-.025),
                  (47.783,29.423,pi/2),(-47.741,29.427,-pi/2)):
        instance(rail(abs(x)>60),'Carriage  •  Ties',COURIERS,(x,y,z(x,y)),a)
    for i,(item,x,y,a) in enumerate((
        ('chest',-24.723,34.598,.252),('parcel',-23.539,34.771,-.124),
        ('bag',-24.41,33.907,-.31),('chest',24.872,47.163,.314),
        ('parcel',25.966,47.172,-.258),('consignment',-29.827,-6.047,-.128),
        ('chest',-29.111,-6.866,-.237),('chest',24.821,-6.409,.016),
        ('bag',23.943,-6.323,.446),('parcel',-44.679,5.423,-.132),
        ('consignment',-46.137,5.46,.117),('parcel',30.307,5.081,.107),
        ('chest',31.424,5.044,-.159),('consignment',86.483,4.97,.043),
        ('parcel',87.951,5.016,-.183),('chest',-110.014,-11.638,.071),
        ('parcel',-108.914,-11.573,.136))):
        instance(linked(item),'Royal posts  •  '+item.capitalize(),COURIERS,
                 (x,y,z(x,y)+.003),a,.965+.057*cos(i))
    # The service cart is tucked beside the blind west gallery. The central
    # and the two side portals of the arched gate are left unobstructed.
    for kind,x,y,a in (('cart',-90.837,2.74,1.626),('crates',-88.376,3.069,.118),
                       ('barrels',-86.672,3.841,-.141),('crates',-87.142,2.254,.372)):
        prop(kind,x,y,a,z=z(x,y)+.002,col=COURIERS,tint=.818)
    for s in (-1,1):
        for x,y in ((94.89,4.474),(51.818,4.537),(59.285,1.138)):
            p=s*x
            instance(guide_post(),'Range  •  Carriage stop',COURIERS,(p,y,z(p,y)))

def streets(plan):
    palace_tracks()
    for s in (-1,1):embassy_lane(s)
    z=_paving_height()
    gallery_posts()
    dispatches(z)
    shops(plan)
    sweepings(z)

def build(plan):
    valley(plan)
    streets(plan)
