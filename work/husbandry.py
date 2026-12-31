"""Measured field boundaries, farmsteads, byroads and open ground at the gates.

The floodplain is a continuous physical mesh. A packed agronomic map records
crop and row direction on it, avoiding separate floating rectangles above
the hills. Lane margins, individual structures, trees, stones and shoots all
use heights measured on that same mesh in metres.
"""
from math import sin, cos, pi, tau, atan2, hypot, ceil, sqrt
from random import Random
from functools import lru_cache

import bpy
import numpy as np
import shapely as sg
from shapely.geometry import Polygon, LineString, MultiPoint, Point, box
from mathutils import Vector, Quaternion
from kit import Batch, instance, group
from materials import Graph
from valley import LAND, FIELD, WOOD, ROADS, mixstep

WAYS='07  |  Farm lanes  ·  田间道'
FARMS='07  |  Crofts  ·  郊外农舍'
BOUNDARIES='07  |  Field margins  ·  地埂'
VERGES='07  |  Rough grazing  ·  草坡与荒地'
WILDS='07  |  Beyond Wall Maria  ·  墙外荒原'

_roots={}

def high_spots(survey,xyz,clearance):
    """Raise adjacent cross-sections only where the terrain crests between them."""
    lift=np.zeros(len(xyz))
    for t in (.25,.5,.75):
        p=(1-t)*xyz[:-1]+t*xyz[1:]
        excess=np.max(survey.heights(p[:,:,0],p[:,:,1])-p[:,:,2]+clearance,axis=1)
        lift[:-1]=np.maximum(lift[:-1],excess)
        lift[1:]=np.maximum(lift[1:],excess)
    return lift

@lru_cache(None)
def _topography(obj):
    from mathutils.bvhtree import BVHTree
    return BVHTree.FromObject(obj,bpy.context.evaluated_depsgraph_get())

class Survey:
    """Ground in world coordinates, including the actual triangle diagonal."""
    def __init__(self):
        self.object=next(o for o in group(LAND).objects if o.name.startswith(('Watershed','River valley')))
        self.tree=_topography(self.object)
    def __call__(self,x,y):
        p,n,i,distance=self.tree.ray_cast((x,y,450.),(0,0,-1),1150.)
        if p is None:raise ValueError(('No surveyed land',x,y))
        return p.z
    def heights(self,x,y):
        if np.ndim(x)==0:return self(x,y)
        return np.fromiter((self(u,v) for u,v in zip(x.ravel(),y.ravel())),float,count=x.size).reshape(x.shape)

    def seat(self,ob):
        # A planar patch can straddle a shallow crease between terrain
        # triangles. Check each tuft and close any residual gap at the root.
        roots=_roots.get(ob.data)
        if roots is None:
            points=np.empty((len(ob.data.vertices),3),np.float32)
            ob.data.vertices.foreach_get('co',points.ravel())
            roots=points[points[:,2]<-.021]
            _roots[ob.data]=roots
        if not len(roots):return
        m=np.asarray(ob.matrix_basis)
        points=roots@m[:3,:3].T+m[:3,3]
        delta=max(z-self(x,y) for x,y,z in points)
        if delta>-.018:ob.location.z-=delta+.018

    def tile(self,x,y,angle,span):
        # Fit a slope through the centre and tuck the lowest row below the
        # most recessed sample. The roots meet the soil on both sides.
        width=span*.81
        gx=(self(x+width,y)-self(x-width,y))*.5/width
        gy=(self(x,y+width)-self(x,y-width))*.5/width
        rotation=Vector((-gx,-gy,1)).to_track_quat('Z','Y')@Quaternion((0,0,1),angle)
        a=rotation@Vector((span,0,0));b=rotation@Vector((0,span,0))
        level=self(x,y)
        for k in (a,b,a+b,a-b):
            for s in (-1,1):
                level=min(level,self(x+s*k.x,y+s*k.y)-s*k.z)
        return rotation,level

def extent(plan,name):
    return (320.,-30.,235.) if name=='Shiganshina' else (plan['site']['r']*1000,plan['site']['d']*1000,0.)

def post_axis(name,end):
    if name=='Shiganshina':
        from valley import road
        return lambda y:np.where(y>0,road(y,True),road(y,False))
    from inner_land import track
    return lambda y:track(y,end)

def route_coords(points,step):
    """Evenly spaced samples of a country track with exact endpoints."""
    v=np.asarray(points,float)
    s=np.r_[0,np.cumsum(np.hypot(*np.diff(v,axis=0).T))]
    t=np.linspace(0,s[-1],max(3,ceil(s[-1]/step)+1))
    return np.column_stack([np.interp(t,s,c) for c in v.T])

def bend(points):
    p=np.asarray(points,float)
    for j in range(3):
        a=.724*p[:-1]+.276*p[1:]
        b=.276*p[:-1]+.724*p[1:]
        p=np.concatenate((p[:1],np.stack((a,b),axis=1).reshape(-1,2),p[-1:]))
    return p

def box_at(x,y,angle,w,d):
    u=np.array([cos(angle),sin(angle)])*w*.5
    v=np.array([-sin(angle),cos(angle)])*d*.5
    return Polygon(np.array((u+v,v-u,-u-v,u-v))+[x,y])

def shape_land(gis):
    """Earth, short turf, tussock shadows and row crops in one terrain surface."""
    name='Agriculture • '+gis.name
    old=bpy.data.materials.get(name)
    if old:return old
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(.116,.132,.049,1)
    mat.use_nodes=True
    g=Graph(mat.node_tree)
    geometry=g.node('NewGeometry')
    p=geometry.outputs['Position']
    uv=g.node('TexCoord').outputs['UV']
    # Blend maps at two unrelated physical scales. Split dry and wet growth
    # across the slope before adding individual soil clods and blade shadows.
    growth=g.noise(p,.133,5,.651,.316,'Grazed banks')
    hills=g.noise(p,.0103,5,.632,.417,'Rain and slope')
    bracken=g.noise(p,1.38,4,.682,.291,'Exposed earth')
    grit=g.noise(p,6.84,3,.654,.34,'Half buried gravel')
    rough=g.math('ADD',g.math('MULTIPLY',bracken,.685),g.math('MULTIPLY',grit,.315))
    strata=g.math('ADD',growth,g.math('MULTIPLY',hills,.613))
    dry=g.remap(g.math('ADD',strata,g.math('MULTIPLY',rough,.7)),1.182,1.331,.0,1.)
    bed=g.math('ADD',strata,g.math('MULTIPLY',rough,1.12))
    bare=g.remap(bed,1.465,1.633,.018,.911,'Soil beneath worn grass')
    tint=g.node('Attribute',attribute_name='Patina').outputs['Vector']
    grassUV=g.vmath('MULTIPLY',uv,(.419,.419,.419))
    dirtUV=g.vmath('MULTIPLY',uv,(.302,.302,.302))
    soil=g.sample('brown_mud_dry','diff',dirtUV)
    cover=g.sample('grass_ground','diff',grassUV)
    grass=g.mul(cover,g.mix((.546,.992,.698),(1.31,1.254,.873),dry))
    grass=g.mul(grass,tint,.66)
    grass=g.mul(grass,g.remap(hills,.21,.76,.659,1.153))
    color=g.mix(grass,g.mul(soil,(.769,.793,.724)),bare)
    color=g.mul(color,g.remap(rough,.296,.694,.577,1.293))
    # Field survey in geographic coordinates. At close range a planted edge
    # has rough gaps and short dry spill, not a separate hovering plane.
    mask=gis.sow()
    origin=gis.origin
    square=gis.scale
    jitter=g.node('TexNoise',{'Vector':p,'Scale':.072,'Detail':4,'Roughness':.692},'Furrow margins').outputs['Color']
    xyz=g.vmath('ADD',g.vmath('SUBTRACT',p,(*origin,0)),g.vmath('MULTIPLY',jitter,(3.5,3.5,0)))
    coords=g.vmath('MULTIPLY',xyz,(1/square,1/square,0))
    layers=g.node('TexImage',{'Vector':coords},'Crop, headland and bearing',image=mask,extension='CLIP')
    turn=layers.outputs['Alpha']
    planted=g.remap(turn,.139,.382,.0,1.)
    direction=g.math('MULTIPLY',turn,5.63)
    x,y,z=g.node('SeparateXYZ',{0:uv}).outputs
    along=g.math('ADD',g.math('MULTIPLY',x,g.math('COSINE',direction)),g.math('MULTIPLY',y,g.math('SINE',direction)))
    along=g.math('ADD',along,g.math('MULTIPLY',hills,13.17))
    track=g.math('SINE',g.math('MULTIPLY',along,.862))
    edge=g.remap(track,-1,-.734,.719,1)
    ridge=g.math('SINE',g.math('MULTIPLY',along,9.756))
    crop=g.mul(layers.outputs['Color'],.315)
    crop=g.mul(crop,g.remap(growth,.21,.78,.721,1.19))
    crop=g.mul(crop,g.remap(hills,.236,.748,.724,1.089))
    crop=g.mul(crop,g.remap(rough,.249,.746,.645,1.137))
    crop=g.mul(crop,g.remap(ridge,-.786,.944,.803,1.032))
    crop=g.mul(crop,edge)
    color=g.mix(color,crop,planted)
    if gis.maria:
        # Outside Maria the rain and shelter of the foothills decide where
        # grass dries off. There are no furrows or straight headlands here.
        northing=g.node('SeparateXYZ',{0:p}).outputs[1]
        outside=g.remap(northing,gis.n-3.,gis.n-13.,0.,1.)
        heath=g.noise(g.vmath('MULTIPLY',p,(.631,1.37,1.91)),.0134,5,.638,.624,'Windward heath')
        roots=g.noise(p,.0479,4,.71,.641,'Bracken and rain cuts')
        grains=g.math('ADD',g.math('MULTIPLY',roots,.347),g.math('MULTIPLY',rough,.172))
        wetness=g.math('ADD',heath,grains)
        gold=g.remap(wetness,.637,.916,0.,1.)
        wild=g.mul(color,g.mix((.632,.879,.677),(1.363,1.062,.829),gold))
        soilbed=g.mul(soil,(.781,.678,.544))
        stain=g.remap(g.math('ADD',wetness,g.math('MULTIPLY',growth,.479)),1.084,1.213,0.,.819)
        wild=g.mix(wild,soilbed,stain)
        wild=g.mul(wild,g.remap(roots,.255,.721,.714,1.108))
        color=g.mix(color,wild,outside)
    z=g.node('SeparateXYZ',{0:p}).outputs[2]
    tide=g.math('SUBTRACT',z,g.math('MULTIPLY',rough,.628))
    wet=g.remap(tide,-1.63,-.486,.98,.0)
    color=g.mix(color,g.mul(soil,(.51,.469,.315)),wet)
    normal=g.node('NormalMap',{'Color':g.sample('grass_ground','nor_gl',grassUV),'Strength':1.17}).outputs[0]
    normal=g.bump(g.mix(cover,soil,bare),.061,.93,normal)
    normal=g.bump(g.mix(rough,ridge,planted),.043,.822,normal)
    normal=g.bump(g.mix(growth,edge,planted),.36,.713,normal)
    surface=g.node('BsdfPrincipled',{'Base Color':color,'Roughness':.918,
                                     'Specular IOR Level':.111,'Normal':normal})
    out=g.node('OutputMaterial',{'Surface':surface.outputs[0]})
    g.arrange(out)
    return mat

class Holdings:
    def __init__(self,plan,name):
        self.name=name
        self.maria=name=='Shiganshina'
        self.seed={'Shiganshina':14641,'Trost':53987,'Stohess':38012}[name]
        r,d,n=extent(plan,name)
        self.r,self.d,self.n=r,d,n
        self.end=-r-d
        self.scale=3392. if self.maria else 5376.
        self.origin=(-self.scale*.5,-self.scale*.5-(0 if self.maria else 491))
        self.axis=post_axis(name,self.end)
        self.north=250.39 if self.maria else 24.521
        self.south=-264.66 if self.maria else self.end+.48
        if self.maria:
            from valley import bank_axis as river
        else:
            from inner_water import axis as river
        self.river=river
        self.z=Survey()
        self.roads=[]
        self.holdings=[]
        self.buildings=[]
        self.fields=[]
        self.woodlines=[]
        # Do not disturb the actual wall or either original post road.
        a=np.linspace(pi,2*pi,151)
        perimeter=Polygon([(-r,n),*zip(r*np.cos(a),-d+r*np.sin(a)),(r,n)])
        wall=perimeter.buffer(38 if self.maria else 49)
        reserve=box(-3340,n-31,3340,n+28)
        y=np.arange(n,2412,4.)
        x,w=river(y)
        shoreline=Polygon(list(zip(x-w-13,y))+list(zip(x+w+13,y))[::-1])
        routes=[]
        for north in (True,False):
            y=np.arange(n,2380,4.) if north else np.arange(self.end,-3540,-4.)
            x=self.axis(y)
            routes.append(LineString(np.c_[x,y]).buffer(10.4))
        islands=[wall,reserve,shoreline,*routes]
        if self.maria:
            islands.append(box(-139,-430,134,-267))
            islands.append(box(-124,242,141,377))
            self.crofts=sg.union_all([Point(x,y).buffer(38.) for x,y in
                 ((27,325),(57,350),(76,306),(-64,318),(-130,375),(102,475),
                  (257,686),(-477,595),(510,438),(-378,-468),(389,-542),
                  (-611,40),(785,-42),(-180,739))])
            islands.append(self.crofts)
        else:
            self.crofts=sg.union_all([box_at(44.412,94.3,-.254,20.,17.),
                                      box_at(60.13,109.71,.349,16.,15.)])
            islands.append(self.crofts)
        self.closed=sg.union_all(islands)
        self.route()
        self.homesteads()
        self.strips()
        if self.maria:self.northern_estates()

    def northern_estates(self):
        """Only land north of the actual Maria curtain can be cultivated.

        Keep the order of the survey's candidate sites for seeding the
        northern architecture and hedgerows. None of the southern land use
        goes into the map, building list, paths or occupied ground.
        """
        self.all_courts=self.holdings
        self.all_rows=self.woodlines
        self.reference=sg.union_all([self.closed,self.lanes.buffer(2.867),self.yards.buffer(1.34)])
        self.fields=[t for t in self.fields if t[0].bounds[1]>self.n]
        self.woodlines=[t for t in self.woodlines if t[0].bounds[1]>self.n]
        self.roads=[t for t in self.roads if t[2].bounds[1]>self.n]
        self.lanes=sg.union_all([outline for pts,w,outline in self.roads])
        sg.prepare(self.lanes)
        self.holdings=[t for t in self.holdings if t[3].bounds[1]>self.n]
        self.yards=sg.union_all([t[3] for t in self.holdings])
        self.first_house=sum(y<self.n for x,y,*_ in self.buildings)
        self.buildings=[t for t in self.buildings if t[1]>self.n]
        self.crofts=self.crofts.intersection(box(-3340,self.n,3340,3340))

    def shoulder(self,y):
        from postroad import halfspan,scout_width
        d=abs(y-np.where(y>0,self.north,self.south))
        return np.where(y<0,scout_width(d),halfspan(d)) if self.maria else halfspan(d)

    def verge(self,x,y):
        return abs(x-self.axis(y))-self.shoulder(y)

    def way(self,points,width):
        # Join precisely at the existing shoulder, with enough overlap for
        # the two gravel edges to interlock but clear of the main wheel ruts.
        points=list(points)
        for i in (0,-1):
            x,y=points[i]
            c=float(self.axis(y))
            if abs(x-c)<6. and (y>self.north or y<self.south):
                from postroad import halfspan
                span=halfspan(abs(y-(self.north if y>0 else self.south)))
                points[i]=(c+(1 if x>c else -1)*(span+.076),y)
        p=bend(points)
        geom=LineString(p).buffer(width*.5,join_style=1,cap_style=1)
        self.roads.append((p,width,geom))

    def route(self):
        rng=Random(self.seed+22)
        R=rng.uniform
        # Headlands bend around the glacis. The first and last stations end
        # on the shoulder of the main road, clear of both wheel tracks.
        r,d,n=self.r,self.d,self.n
        self.bridge=None
        for side in (-1,1):
            contours=[]
            for j,offset in enumerate((174,491) if self.maria else (132,501,923)):
                y0=self.end-offset
                lane=float(self.axis(y0))
                apron=(4.21 if j==0 else 3.65)
                p=[(lane+side*apron,y0)]
                radius=r+offset
                for k in range(1,15):
                    a=k*pi/28
                    extension=radius+R(-32,46)
                    x=lane*(1-sin(a))+side*extension*sin(a)
                    y=-d-extension*cos(a)
                    p.append((x,y))
                for k in (1,2,3,4):
                    x=side*(radius+R(-35,39))
                    y=-d+(n+d-68)*k/4
                    p.append((x,y))
                self.way(p,R(3.13,4.63))
                contours.append(self.roads[-1][0])
            for j in range(len(contours)-1):
                for k in (3,7,11,15,18):
                    a,b=contours[j],contours[j+1]
                    start=a[int(len(a)*(k-1)/18.3)]
                    end=b[int(len(b)*(k-R(.51,1.21))/18.3)]
                    middle=.55*start+.45*end+np.array([R(-39,54),R(-31,36)])
                    self.way([start,middle,end],R(2.27,3.33))
            for k in (4,9,13,17):
                p=contours[-1]
                start=p[int(len(p)*k/18.3)]
                a=min(1.44,k*.101)
                direction=np.array((side*sin(a),-cos(a)))
                self.way([start,start+direction*174+(R(-39,45),R(-54,40)),
                          start+direction*R(323,551)],R(2.43,3.741))
        # Cross the river once. A timber farm bridge already exists at Maria.
        b=276. if self.maria else 137.
        x,w=self.river(b)
        west,east=x-w-5.37,x+w+5.37
        if self.maria:west,east=-28.62,-5.32
        else:self.bridge=(b,west,east)
        span=1170 if self.maria else 1908
        if abs(self.axis(b)-east)>7:
            self.way([(east,b),(self.axis(b)-5.29,b)],2.231)
        y1=n+216
        self.way([(west,b),(-165,b+21),(-271,y1),(-348,y1+296),
                  (-487,y1+464),(-545,y1+652),(-662,y1+836)],3.81)
        west_spine=self.roads[-1][0]
        east_spine=[]
        for j,t in enumerate((.201,.497,.719,.88)):
            a=west_spine[int(t*len(west_spine))]
            y=a[1]
            h=y+R(-116,113)
            self.way([a,(-span*.511,h),(-span*.752,y+R(-125,108)),(-span,h+R(-101,138))],R(2.61,3.93))
            s=y+R(-18,22)
            x=float(self.axis(s))
            self.way([(x+4.78,s),(.196*span,y+R(-81,65)),(.493*span,h),
                      (.821*span,y+R(-51,68)),(span,h+R(-59,178))],R(3.14,4.036))
            east_spine.append(self.roads[-1][0])
        for f in (.39,.786):
            p=[row[int(f*len(row))] for row in east_spine]
            self.way([p[0]+(29,-92),*p,p[-1]+(90,182)],2.87)
        if not self.maria:
            self.way([(self.axis(62.)+5.27,62.),(56.,67.54),(103.,108.),east_spine[0][5]],2.841)
        else:
            # The original three farm courts predate these tracks. Carry
            # the entire network around them, including shared junctions.
            for k,(p,w,geom) in enumerate(self.roads):
                for x,y,dx,dy in ((389,-542,14,12),(-611,40,0,36),(785,-42,31,0)):
                    r=np.hypot(p[:,0]-x,p[:,1]-y)
                    p+=(1.-mixstep(22.,102.,r))[:,None]*np.array([dx,dy])
                self.roads[k]=(p,w,LineString(p).buffer(w*.5))
        self.lanes=sg.union_all([g for p,w,g in self.roads])
        sg.prepare(self.lanes)

    def homesteads(self):
        rng=Random(self.seed+10)
        R=rng.uniform
        sites=[]
        exclusions=self.closed.union(self.lanes.buffer(1.19))
        sg.prepare(exclusions)
        for p,width,area in self.roads:
            line=LineString(p)
            distance=R(44,117)
            while distance<line.length-27:
                a=line.interpolate(distance-2)
                b=line.interpolate(distance+2)
                ux,uy=(b.x-a.x)*.25,(b.y-a.y)*.25
                theta=atan2(uy,ux)
                side=rng.choice((-1,1))
                angle=theta+(pi if side<0 else 0)
                c=line.interpolate(distance)
                x,y=c.x-side*uy*19,c.y+side*ux*19
                yard=box_at(x,y,angle,34.,28.)
                distance+=R(116,251)
                if exclusions.intersects(yard) or any(yard.intersects(g) for g in sites[-42:]):continue
                if any(hypot(h[0]-x,h[1]-y)<52 for h in self.holdings):continue
                # Keep both end courses of a cottage comfortably buried.
                high=[self.z(px,py) for px,py in list(yard.exterior.coords)[:-1]]
                if max(high)-min(high)>6.73:continue
                sites.append(yard)
                self.holdings.append((x,y,angle,yard))
                barn=rng.random()<.811
                for j in range(1+int(barn)):
                    kind=rng.choice((1,1,2,3)) if j==0 else 0
                    dx=(-6.98 if barn else R(-3.3,5.1)) if not j else 8.438
                    dy=R(-2.57,2.2) if not j else R(-4.12,4.77)
                    px=x+dx*cos(angle)-dy*sin(angle)
                    py=y+dx*sin(angle)+dy*cos(angle)
                    w=R(9.11,12.26)
                    d=R(6.917,10.32)
                    a=angle+(pi*.5 if j and rng.random()<.703 else R(-.043,.045))
                    self.buildings.append((px,py,a,w,d,kind))
        self.yards=sg.union_all(sites)

    def strips(self):
        """Rotate groups of narrow strips within the old irregular holdings."""
        rng=Random(self.seed)
        R=rng.uniform
        limit=self.scale*.488
        cy=self.origin[1]+self.scale*.5
        step=237 if self.maria else 281
        reach=ceil(limit/step)+1
        anchors=[((i+R(-.451,.41))*step,(j+R(-.436,.42))*step+cy) for i in range(-reach,reach+1) for j in range(-reach,reach+1)]
        allowed=box(-limit,cy-limit,limit,cy+limit).difference(self.closed).difference(self.lanes.buffer(3.88)).difference(self.yards.buffer(2.87))
        palette=((.129,.138,.061),(.116,.128,.054),(.171,.151,.077),
                 (.198,.169,.083),(.232,.192,.093),(.149,.129,.062),
                 (.097,.128,.055),(.138,.157,.059),(.173,.141,.081),
                 (.103,.092,.061),(.158,.142,.087),(.202,.172,.081))
        for cell in sg.get_parts(sg.voronoi_polygons(MultiPoint(anchors))):
            x,y=cell.centroid.coords[0]
            rad=hypot(x,y-cy)/limit
            if rad>1.184 or rng.random()<max(.059,(rad-.68)*1.754):continue
            a=(R(-.53,.44)+.37*cos(y*.006)+rng.choice((0.,pi*.5)))%pi
            u,v=cos(a),sin(a)
            p=np.asarray(cell.exterior.coords)-[x,y]
            local=Polygon(p@np.array(((u,-v),(v,u)))).buffer(-R(2.,5.),join_style=2)
            if local.is_empty:continue
            x0,y0,x1,y1=local.bounds
            count=max(1,round((x1-x0)/R(46,93)))
            l=x0
            tone=rng.randrange(len(palette))
            for i in range(count):
                r=x0+(x1-x0)*(i+1)/count+(R(-11,11) if i<count-1 else 0.)
                if rng.random()<.084:l=r;continue
                mid=(y0+y1)*.5+R(-37,37)
                divide=[y0,mid,y1] if y1-y0>186 and rng.random()<.47 else [y0,y1]
                for low,high in zip(divide,divide[1:]):
                    P=local.intersection(box(l+1.51,low+1.68,r-1.51,high-1.12))
                    if P.area<611:continue
                    pts=np.asarray(P.segmentize(44).exterior.coords)
                    X=x+pts[:,0]*u-pts[:,1]*v
                    Y=y+pts[:,0]*v+pts[:,1]*u
                    X+=9*np.sin(.0083*Y+.0046*X)+7*np.sin(.014*X)
                    Y+=8.6*np.sin(.0094*X-.0051*Y)+3.86*np.cos(.021*Y)
                    row=Polygon(np.c_[X,Y])
                    if not row.is_valid:continue
                    if rng.random()<.69:tone=rng.randrange(len(palette))
                    rgb=np.asarray(palette[tone])*R(.896,1.116)
                    for region in sg.get_parts(row.intersection(allowed)):
                        if region.geom_type!='Polygon' or region.area<422:continue
                        self.fields.append((region,rgb,a))
                        if rng.random()<.359:
                            curve=LineString(region.exterior.coords)
                            self.woodlines.append((curve,R(0,curve.length)))
                l=r

    def sow(self):
        """Linear crop reflectance and heading. Embedded numerical data only."""
        n=2048
        pixels=np.zeros((n,n,4),dtype=np.float32)
        # Texture filtering across a tilled edge should mix the rows with
        # the green-brown headland. Black RGB under alpha leaves dark rings.
        pixels[:,:,:3]=(.341,.374,.179)
        spacing=self.scale/n
        xx=(np.arange(n)+.5)*spacing+self.origin[0]+1.75
        yy=(np.arange(n)+.5)*spacing+self.origin[1]+1.75
        def paint(poly,color,a):
            u,v,r,s=poly.bounds
            i,j=np.searchsorted(xx,[u,r])
            k,l=np.searchsorted(yy,[v,s])
            if i>=j or k>=l:return
            area=sg.intersects_xy(poly,xx[None,i:j],yy[k:l,None])
            pixels[k:l,i:j][area]=(*np.minimum(np.array(color)/.315,.995),(a+pi)*1./5.63 if a<2.48 else a/5.63)
        for p,c,a in self.fields:paint(p,c,a)
        for x,y,a,p in self.holdings:paint(p,(.112,.085,.05),a%pi)
        image=bpy.data.images.new('Land survey • '+self.name,n,n,alpha=True,float_buffer=False)
        image.colorspace_settings.name='Non-Color'
        image.alpha_mode='CHANNEL_PACKED'
        image.pixels.foreach_set(pixels.ravel())
        image.update()
        image.pack()
        return image

_survey={}

def prepare(plan,name):
    gis=Holdings(plan,name)
    gis.z.object.data.materials[0]=shape_land(gis)
    _survey[name]=gis
    print('Tenant holdings',name,len(gis.fields),'strips',len(gis.roads),'ways',len(gis.holdings),'yards',flush=True)
    return gis

def build(plan,name):
    gis=_survey.get(name) or prepare(plan,name)
    crossings(gis)
    byroads(gis)
    farms(gis)
    shelter(gis)
    threshold(gis)
    mow(gis)
    inundation(gis)
    if gis.maria:wilderness(gis)
    return gis

def crossings(gis):
    """Break the existing rural fence and shoulder only at real junctions."""
    import bmesh
    lane=gis.lanes.buffer(.492)
    if gis.maria:
        lane=lane.union(box(-29.2,274.3,-5.11,277.7))
    sg.prepare(lane)
    for col in (FIELD,ROADS):
        for ob in group(col).objects:
            if ob.name.startswith(('Herbs  •  Wall crevice','Dock  •  Roadside')):
                x,y,z=ob.location
                side=1 if x>gis.axis(y) else -1
                # Keep the roadside leaves on their original side of the lane.
                radius=.424*ob.scale.x
                for i in range(24):
                    v=y+(i%2*2-1)*((i+1)//2)*.77
                    u=x+gis.axis(v)-gis.axis(y)
                    u+=side*max(.263+radius-gis.verge(u,v),0.)
                    if lane.distance(Point(u,v))<radius:continue
                    if v>gis.n:
                        cx,w=gis.river(v)
                        if abs(u-cx)<w+1.3+radius:continue
                    ob.location=(u,v,gis.z(u,v)-.019)
                    break
                gis.z.seat(ob)
                continue
            if not ob.name.startswith(('Field fences  •  Rising road','Milestones  •  Rural wayside')):continue
            # Each beam, upright and stone is a separate connected component
            # of the generated mesh. Remove full components at a field gate so
            # neighbouring beams always finish against an intact upright.
            data=ob.data
            p=np.empty((len(data.vertices),3),np.float32)
            data.vertices.foreach_get('co',p.ravel())
            inside=np.flatnonzero(sg.intersects_xy(lane,p[:,0],p[:,1]))
            if not len(inside):continue
            bm=bmesh.new()
            bm.from_mesh(data)
            bm.verts.ensure_lookup_table()
            todo=[bm.verts[i] for i in inside]
            opened=set(todo)
            while todo:
                v=todo.pop()
                for e in v.link_edges:
                    other=e.other_vert(v)
                    if other not in opened:
                        opened.add(other)
                        todo.append(other)
            bmesh.ops.delete(bm,geom=list(opened),context='VERTS')
            bm.to_mesh(data)
            bm.free()
            data.update()

def byroads(gis):
    """A crowned earth ribbon with a lower edge on both sides and worn runs."""
    import canal
    vertices=[];coords=[];colors=[];faces=[];wear=[]
    count=0
    for k,(points,width,outline) in enumerate(gis.roads):
        steps=2.53 if gis.maria else 4.46
        close=np.min(np.abs(points[:,0]))<91 and np.min(np.abs(points[:,1]-gis.n))<164
        p=route_coords(points,.941 if close and len(points)<16 else steps)
        normal=np.gradient(p,axis=0)
        normal=normal[:,::-1]*[1,-1]
        normal/=np.maximum(1.e-4,np.linalg.norm(normal,axis=1))[:,None]
        d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        half=width*(1+.039*np.sin(d*.38)+.073*np.cos(d*.18))
        u=np.array((-.609,-.446,-.278,0,.278,.446,.609))
        base=p[:,None,:]+(u[None,:]*half[:,None])[:,:,None]*normal[:,None,:]
        xy=base.reshape(-1,2)
        z=np.array([gis.z(x,y) for x,y in xy]).reshape(base.shape[:2])
        z+=np.array([-.213,.033,.047,.09,.047,.033,-.213])[None,:]
        z+=.0074*np.cos(d[:,None]*.81+u[None,:]*3.531)
        samples=np.dstack((base[:,1:-1],z[:,1:-1]))
        z[:,1:-1]+=high_spots(gis.z,samples,.021)[:,None]
        # Let the main road be the final wearing surface at a junction.
        for i in (0,-1):
            if abs(p[i,0]-gis.axis(p[i,1]))<6.:
                z[i]-=.051
        if k%2:z[:,1:-1]+=.007
        vertices.append(np.column_stack((xy,z.ravel())))
        v=np.repeat(d,len(u))
        coords.append(np.column_stack((np.tile(u,len(d))*width,v)))
        faces.append(canal.grid_index(len(u),len(d))+count)
        count+=len(xy)
        border=np.array((.618,.814,.752,.796,.897,.644))
        shade=np.outer(1.+.067*np.sin(.36*d[:-1]),border).ravel()
        colors.append(shade[:,None]*np.array((.966,.89,.798)))
        wear.append(np.outer(.347+.118*np.sin(.451*d+k)+.093*np.cos(.117*d),[0,.136,1,.02,.947,.14,0]).ravel())
    track=canal.grid_mesh('Byroads  •  Headlands and ruts',WAYS,np.concatenate(vertices),np.concatenate(faces),
                    np.concatenate(coords),'dirt',tone=np.concatenate(colors))
    attrib=track.data.attributes.new('Wheel Wear','FLOAT','POINT')
    attrib.data.foreach_set('value',np.concatenate(wear).astype(np.float32))
    if gis.bridge:
        y,x0,x1=gis.bridge
        deck=.412
        b=Batch()
        pitch=(x1-x0)/round((x1-x0)/.252)
        for x in np.arange(x0+.5*pitch,x1,pitch):
            b.box((x,y,deck),(pitch-.011,2.94,.164),'wood',tint=.836+.149*sin(2.85*x))
        for side in (-1,1):
            line=y+side*1.296
            b.beam((x0,line,deck-.187),(x1,line,deck-.187),.248,.286,'timber')
            b.beam((x0,line,deck+.834),(x1,line,deck+.834),.108,.112,'wood')
            for x in np.linspace(x0,x1,11):
                b.cyl((x,line,-4.84),(x,line,1.351),.123,'timber',n=7,r2=.081)
        for x0,sign in ((x0,-1),(x1,1)):
            for k in range(4):
                x=x0+sign*(k+.5)*.331
                b.box((x,y,-.316-.053*k),(.334,3.1,1.418-.201*k),'stone',bevel=.025)
        b.finish('Timber crossing  •  Hay road',WAYS)

def hurdle(b,points,survey,rng):
    """A split-oak rail fence. The slender rails meet the actual post axes."""
    if b is None:
        # Skip the old survey slots without constructing their geometry.
        for i in range(5*len(points)-2):rng.random()
        return
    prev=None
    for x,y in points:
        z=survey(x,y)
        offset=rng.uniform(-.076,.056)
        b.cyl((x,y,z-.37),(x+offset,y,z+rng.uniform(.976,1.27)),.091,'timber',n=4,r2=.063,tint=rng.uniform(.655,1.117))
        if prev:
            a,b0,z0=prev
            for dh in (.409,.867):
                b.beam((a,b0,z0+dh),(x+offset*.57,y,z+dh),.079,.116,'wood',tint=rng.uniform(.612,1.042))
        prev=x+offset*.57,y,z

@lru_cache(None)
def thatch():
    mat=bpy.data.materials.new('Harvest  •  Dried oat straw')
    mat.diffuse_color=(.261,.161,.051,1.)
    mat.use_nodes=True
    g=Graph(mat.node_tree)
    p=g.node('NewGeometry').outputs['Position']
    height=g.node('SeparateXYZ',{0:g.node('TexCoord').outputs['Generated']}).outputs['Z']
    straw=g.noise(g.vmath('MULTIPLY',p,(1.,1.,.253)),27.,3,.71,.396,'Bent stalks')
    sheath=g.noise(g.vmath('MULTIPLY',p,(1.,1.,.529)),3.77,4,.668,.423,'Wet sheaves')
    colour=g.mix((.076,.048,.022),(.384,.244,.103),g.remap(straw,.34,.687))
    colour=g.mul(colour,g.remap(sheath,.273,.718,.339,1.496))
    colour=g.mul(colour,g.remap(height,.143,.622,.451,1.033))
    colour=g.mul(colour,g.node('Attribute',attribute_name='Patina').outputs['Vector'])
    normal=g.bump(straw,.022,.82,g.bump(sheath,.093,.79))
    surface=g.node('BsdfDiffuse',{'Color':colour,'Roughness':.791,'Normal':normal})
    out=g.node('OutputMaterial',{'Surface':surface.outputs[0]})
    g.arrange(out)
    return mat

@lru_cache(None)
def hay(seed,close=False):
    """Uneven, weathered ricks with windblown straws and a crooked stake."""
    rng=Random(seed+871)
    R=rng.uniform
    b=Batch()
    N=23 if close else 9
    vs=[];fs=[]
    ratio=R(.679,.893)
    stretch=R(.728,1.092)
    lean=R(-.137,.151)
    mat=thatch()
    rings=((-1.,1.321),(.012,1.591),(.457,1.686),(1.053,1.706),
           (1.641,1.441),(2.327,.885),(2.554,.434),(2.633,.164))
    for j,(h,r) in enumerate(rings):
        for i in range(N):
            a=tau*i/N+.08*sin(j*.961)
            w=r*R(.871,1.139)
            vs.append(Vector((w*cos(a)+h*lean,w*ratio*sin(a),(h+R(-.123,.118))*stretch)))
            m=j*N+i
            n=j*N+(i+1)%N
            if j:fs.append((m-N,n-N,n,m))
    fs.append(tuple(range(len(vs)-N,len(vs))))
    b.mesh(vs,fs,mat,smooth=True)
    if close:
        # Leaning tufts come from the actual surface of each sheaf. The
        # dark undersides and broken edges remain clear in a low view.
        for j in range(1,len(rings)-1):
            for k in range(9*N):
                i=k%N
                l=(i+1)%N
                u=R(0,1)
                base=vs[j*N+i].lerp(vs[j*N+l],u)
                end=vs[(j+1)*N+i].lerp(vs[(j+1)*N+l],u)
                f=R(.079,.941)
                top=base.lerp(end,f)
                lateral=(vs[j*N+l]-vs[j*N+i]).normalized()*R(.017,.062)
                away=Vector((top.x-lean*top.z,top.y,0)).normalized()
                bottom=top+(base-end)*R(.318,.904)+away*R(.022,.172)
                knot=top.lerp(bottom,.592)+away*R(.031,.103)
                bottom.z-=R(.024,.27)
                b.face([top-lateral,top+lateral,knot+lateral*.516,bottom,knot-lateral*.472],mat,
                       tint=R(.638,1.386))
    b.cyl((0,0,-.317),(lean*2.94,0,stretch*R(2.943,3.26)),.046,'wood',n=5,r2=.03)
    return b.data('Harvest • Tied oat rick')

def farms(gis):
    from capital_edge import stead,grove
    rng=Random(gis.seed*2+61)
    R=rng.uniform
    if gis.maria:
        # Preserve the individual roof, height and limewash of northern
        # cottages independently of the rejected southern sites.
        for i in range(gis.first_house):
            rng.randrange(3)
            for k in range(4):rng.random()
    for x,y,a,w,d,kind in gis.buildings:
        # Lowest step sits at the public face, not in the middle of a slope.
        front=gis.z(x+sin(a)*d*.5,y-cos(a)*d*.5)
        level=.732*front+.268*gis.z(x,y)-.148
        ob=instance(stead(kind,rng.randrange(3)),'Croft  •  Barn' if kind==0 else 'Croft  •  Cottage',
                    FARMS,(x,y,level),a,(w/12,d/10,R(.819,1.112)))
        c=R(.677,.983)
        ob.color=(c,c*R(.876,1.041),c*R(.799,1.074),1)
    b=Batch()
    for x,y,a,area in (gis.all_courts if gis.maria else gis.holdings):
        occupied=not gis.maria or y>gis.n
        def loc(dx,dy):
            return x+dx*cos(a)-dy*sin(a),y+dx*sin(a)+dy*cos(a)
        if rng.random()<.524:
            s=rng.choice((-1,1))
            f=[loc(s*16,-11),loc(s*16,13),loc(s*R(-8,5),13)]
            hurdle(b if occupied else None,route_coords(f,3.316),gis.z,rng)
        if rng.random()<.876:
            u,v=loc(R(-4.1,4.3),13.661)
            scale=R(.574,.91)
            seed=rng.randrange(5)
            tall=scale*R(.917,1.482)
            if not gis.maria and abs(u)<69. and 25.<v<192.:
                from arbor import tree
                for j in range(4):
                    xx,yy=loc((j-1.5)*5.36,13.149+.82*sin(j*4.61))
                    s=scale*(.932+.193*cos(j*3.92))
                    ob=instance(tree(0,'oak',1),'Croft  •  Orchard',FARMS,
                               (xx,yy,gis.z(xx,yy)-.29),a+2.4*j,(s,s*.959,tall*(.747+.073*j)))
                    ob.color=(.861,.867,.791,1)
            elif occupied:
                ob=instance(grove(seed,4),'Croft  •  Windbreak',FARMS,
                            (u,v,gis.z(u,v)-.393),a,(scale,scale,tall))
                ob.color=(.812,.918,.863,1)
        if rng.random()<.698:
            for j in range(rng.randint(1,3)):
                u,v=loc(j*3.62-7.5,-12.)
                close=abs(u)<165. and gis.n+22.<v<gis.n+210.
                index,angle,size=rng.randrange(3),a+R(-.21,.169),R(.739,1.228)
                if occupied:instance(hay(index,close),'Mown hay  •  Rick',FARMS,(u,v,gis.z(u,v)),angle,size)
    if b.verts:b.finish('Byres  •  Kitchen gardens',BOUNDARIES)

def shelter(gis):
    from capital_edge import grove
    rng=Random(gis.seed+17)
    R=rng.uniform
    reserve=gis.reference if gis.maria else sg.union_all([gis.closed,gis.lanes.buffer(2.867),gis.yards.buffer(1.34)])
    sg.prepare(reserve)
    # Local woody field boundaries connect detached clumps of woodland.
    # The intervals include gates, pasture openings and old isolated trees.
    limit=633 if gis.maria else 1193
    count=0
    fences=0
    b=Batch()
    lines=list(gis.all_rows if gis.maria else gis.woodlines)
    rng.shuffle(lines)
    for curve,offset in lines:
        if count>=limit:break
        occupied=not gis.maria or curve.bounds[1]>gis.n
        if fences<51 and rng.random()<.203:
            d=R(23,73)
            pts=[curve.interpolate((offset+t)%curve.length).coords[0] for t in np.linspace(0,d,round(d/3.33)+1)]
            if not reserve.intersects(LineString(pts)):
                hurdle(b if occupied else None,pts,gis.z,rng)
                fences+=1
        for j in range(rng.randint(2,9)):
            f=offset+j*R(14,21)
            x,y=curve.interpolate(f%curve.length).coords[0]
            k=rng.choices([0,1,4],[.227,.147,.626])[0]
            radius=3.77 if k==0 else 8.941
            if reserve.intersects(box(x-radius,y-radius,x+radius,y+radius)):continue
            p=curve.interpolate((f+.64)%curve.length)
            angle=atan2(p.y-y,p.x-x)
            s=R(.648,1.127)
            v=s*R(.671,1.173)
            variant,scale=rng.randrange(7),(s,s*R(.741,1.201),v)
            hue=(R(.683,1.187),R(.729,1.106),R(.762,1.12),1.)
            if occupied:
                obj=instance(grove(variant,k),'Headland  •  Hedgerow',BOUNDARIES,
                             (x,y,gis.z(x,y)-.391),angle,scale)
                obj.color=hue
            count+=1
    if b.verts:b.finish('Lea  •  Dry paddocks',BOUNDARIES)
    # Clear any pre-existing valley trees falling inside a byroad or new yard.
    avoid=gis.yards.buffer(1.611).union(gis.lanes.buffer(1.81))
    if not gis.maria:
        avoid=avoid.union(gis.crofts)
    else:
        avoid=avoid.union(box(-29.1,273.3,-5.13,278.7))
        # Leave the stonework visible and move any old woodland trunks
        # growing directly through the surviving masonry.
        clearings=sg.union_all([Point(x,y).buffer(13.8) for x,y,a in RUINS])
        avoid=avoid.union(clearings)
    sg.prepare(avoid)
    moved=0
    for col in (WOOD,FIELD):
        for ob in list(group(col).objects):
            if not ob.name.startswith(('River trees','Hazel','Alder','Spruce','Thicket','Fruit tree')):continue
            x,y,z=ob.location
            ob.location.z=gis.z(x,y)-(.237 if ob.name.startswith('Hazel') else .447)
            if gis.maria and y<gis.n and ob.name.startswith(('Fruit tree','Hazel hedge')):
                ob.name='Wild hazel  •  Blackthorn' if ob.name.startswith('Hazel') else 'Volunteer  •  Oak'
                group(WILDS).objects.link(ob)
                group(col).objects.unlink(ob)
            if not avoid.contains(Point(x,y)):continue
            for i in range(96):
                a=i*2.399963
                r=3+i*.617
                u,v=x+r*cos(a),y+r*sin(a)
                if avoid.intersects(Point(u,v)):continue
                if gis.verge(u,v)<3.1:continue
                if v>gis.n:
                    cx,w=gis.river(v)
                    if abs(u-cx)<w+2.41 or v<gis.n+27:continue
                elif reserve.intersects(Point(u,v)):continue
                ob.location=(u,v,gis.z(u,v)-.376)
                moved+=1
                break
    print('Margins',sum(o.name.startswith('Headland') for o in group(BOUNDARIES).objects),
          'screens',moved,'existing trees replanted',flush=True)

def threshold(gis):
    """Gravel foundation and shallow cobble drains at the north town edge."""
    if gis.maria:return
    b=Batch()
    right=12.4 if gis.name=='Stohess' else 9.6
    b.box(((right-10)*.5,16.334,-.442),(right+10.06,18.02,.765),'dirt',tint=.693)
    # The relief of the wheel lane falls below the adjacent footway. A
    # continuous edge row closes the undercut without filling its ruts.
    rng=Random(gis.seed+821)
    for side,x in ((-1,-5.29),(1,4.877)):
        for i in range(18):
            y=7.19+(i+.5)*1.007
            b.box((x,y,-.087),(.213,.986,.217),'quaystone',tint=rng.uniform(.746,.979),bevel=.011)
            if i%4==2:
                for j in range(5):
                    b.box((x,y+(j-2)*.109,.026),(.149,.039,.009),'iron',tint=.428)
    # Short retaining stones set in soil under the end of the old pavement.
    for x0,x1 in ((-10.04,-5.322),(4.949,right)):
        count=round((x1-x0)/.699)
        for j in range(count):
            x=x0+(x1-x0)*(j+.5)/count
            b.box((x,24.934,-.173),((x1-x0)/count-.013,.279,.341),'quaystone',bevel=.016,tint=rng.uniform(.669,.981))
    b.finish('Northern threshold  •  Roadbed and drains',WAYS)

def meadow_material():
    """Separate light on a blade's papery tip and the damp base in its tuft."""
    name='Rough pasture  •  Bent grass and oats'
    mat=bpy.data.materials.get(name)
    if mat:return mat
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(.129,.167,.058,1)
    mat.use_nodes=True
    g=Graph(mat.node_tree)
    color=g.node('Attribute',attribute_name='Patina').outputs['Vector']
    color=g.mul(color,g.node('ObjectInfo').outputs['Color'])
    uv=g.node('TexCoord').outputs['UV']
    u,v,z=g.node('SeparateXYZ',{0:uv}).outputs
    height=g.remap(v,.004,.871,.251,1.187)
    color=g.mul(color,height)
    color=g.mul(color,(1.61,1.132,.966),g.remap(v,.672,.966,.0,.733))
    ridge=g.remap(g.math('ABSOLUTE',u),.0,.41,1.29,.984)
    color=g.mul(color,ridge)
    normal=g.bump(ridge,.00086,.469)
    surface=g.node('BsdfDiffuse',{'Color':color,'Normal':normal,'Roughness':.679})
    light=g.node('BsdfTranslucent',{'Color':g.mul(color,(1.466,1.281,.918))})
    mixed=g.node('MixShader',{0:.319,1:surface.outputs[0],2:light.outputs[0]})
    out=g.node('OutputMaterial',{'Surface':mixed.outputs[0]})
    g.arrange(out)
    return mat

@lru_cache(None)
def sward(kind,seed,small):
    """Mottled fine fescue, dead leaves, oats and sorrel. A tuft is one plant."""
    from botany import rad,UP,foliate
    rng=Random(39261+seed*341+kind*1901+int(small)*23)
    R=rng.uniform
    b=Batch()
    scale=(.231,.389,.614)[kind]
    n=(36,33,31)[kind] if small else (229,159,133)[kind]
    span=.993 if small else 3.57
    mat=meadow_material()
    roots=[]
    # Seedlings cluster around the tall, ripe parent grass.
    palette=((.098,.144,.032),(.113,.147,.044),(.156,.174,.049),
             (.143,.146,.046),(.214,.191,.078),(.243,.184,.081),
             (.119,.161,.064),(.144,.168,.045))
    for i in range(n):
        if small:
            a=R(0,tau)
            d=span*sqrt(rng.random())
            x,y=cos(a)*d,sin(a)*d*.829
        else:
            x,y=R(-span,span),R(-span,span)
        health=.5+.31*sin(x*1.761+y*2.544+seed)+.19*cos(y*4.76-x*2.177)
        height=R(.54,1.224)*scale*(.523+.731*health)
        ix=int(max(0,min(len(palette)-1,round(2*health+R(0.,5.65)))))
        hue=palette[ix]
        tip=R(.631,1.294)
        colour=(hue[0]*R(.787,1.211)*tip,hue[1]*tip,hue[2]*tip)
        verts=[];faces=[];uv=[]
        stalk=Vector((x,y,-.034 if small else -.079))
        roots.append(stalk)
        primary=R(0,tau)
        count=rng.randint(5,8) if small else rng.randint(4,8)
        for j in range(count):
            a=primary+2.39996*j+R(-.256,.229)
            curl=R(.058,.996)
            direction=rad(a)
            length=height*R(.768,1.213)
            base=stalk+direction*R(.0,.047)
            width=R(.0041,.0113) if small else R(.0059,.0169)
            width*=1+.241*kind
            across=rad(a+pi/2)*width
            elbow=rad(a+1.64+R(-.883,.723))*width*R(.443,.891)
            bend=(direction*(.176+.773*curl)+Vector((.267,.126,0)))*length
            m=base+bend*.229+UP*length*(.593-.121*curl)
            top=base+bend+UP*length*(1.-.749*curl**2.)
            v=len(verts)
            verts.extend((base-across,base+across,m+elbow,m-elbow,top))
            faces.extend(((v,v+1,v+2,v+3),(v+3,v+2,v+4)))
            uv.extend(((-1,0),(1,0),(1,.57),(-1,.57),(0,1)))
        b.mesh(verts,faces,mat,tint=colour,uvs=uv,smooth=True)
        ripe=rng.random()
        if ripe<.089+kind*.022:
            top=stalk+rad(primary)*.181*height+Vector((.28,.04,1))*height*R(1.1,1.71)
            b.cyl(stalk,top,.0028 if small else .0039,'reed',n=3,r2=.0016,caps=False,tint=(.976,.911,.752))
            head=Vector((.212,.062,.913))*R(.054,.142)
            b.cyl(top,top+head,.0047 if small else .0078,'straw',n=3,r2=.0014,caps=False,tint=R(.67,1.049))
            for k in range(6):
                a=primary+k*2.39996
                p=top+head*(k/7)
                rise=head*.489+rad(a)*R(.009,.027)
                cross=rad(a+pi*.5)*.0044
                b.face([p-cross,p+cross,p+rise],'straw',tint=R(.619,1.157))
        if ripe>.979:
            top=stalk+rad(primary)*.033+UP*height*R(.916,1.394)
            b.cyl(stalk,top,.0031,'leaf',n=3,r2=.0019,caps=False)
            tone=rng.choice(((.941,.953,.92),(1,.756,.241),(.247,.336,.771)))
            for k in range(6):foliate(b,top,k*tau/6,.326,.023,.008,.003,'blossom',tone)
            b.ball(top+UP*.0049,.009,'straw',n=4,rings=3)
    data=b.data(('Tussocks' if small else 'Wild meadow')+f'  •  {kind}.{seed}')
    _roots[data]=np.asarray(roots)
    return data

def flint(b,rng,p,w,d,h,kind):
    """A fractured piece of limestone with a buried foot and broken arris."""
    a=rng.uniform(0,tau)
    c,s=cos(a),sin(a)
    n=rng.choice((5,6))
    vs=[];fs=[]
    for j in range(2):
        for k in range(n):
            theta=tau*k/n+.19*j+rng.uniform(-.19,.167)
            r=rng.uniform(.689,1.239)*(1-.317*j)
            u=w*r*cos(theta);v=d*r*sin(theta)
            z=h*(rng.uniform(.39,1.169) if j else -.723)
            vs.append((p[0]+u*c-v*s,p[1]+v*c+u*s,p[2]+z))
            if j:
                m=(k+1)%n
                fs.append((k,m,n+m,n+k))
    vs.append((p[0]-.113*w,p[1],p[2]+h*rng.uniform(.869,1.176)))
    fs.extend((n+k,n+(k+1)%n,2*n) for k in range(n))
    fs.append(tuple(range(n-1,-1,-1)))
    val=rng.uniform(.617,1.11)
    b.mesh(vs,fs,kind,tint=(val,val*.958,val*.857))

@lru_cache(None)
def scatter_rock(seed):
    b=Batch()
    rng=Random(457+seed*774)
    R=rng.uniform
    for i in range(rng.randint(8,17)):
        a=i*2.39996
        offset=R(.1,.29)*sqrt(i)
        width=R(.034,.111)*(.7 if i>3 else 1)
        if not i:width=R(.076,.234)
        flint(b,rng,(offset*cos(a),offset*sin(a),-.006),width,width*R(.519,1.047),
              width*R(.367,.967),rng.choice(('granite','rubble','stone','moss')))
    return b.data(f'Exposed flint  •  {seed}')

def exposed(b,gis,rng,x,y,r):
    """Thin uneven lip of exposed clay, dipping back into the uninterrupted land."""
    n=11
    vs=[(x,y,gis.z(x,y)+.021)]
    fs=[]
    ratio=rng.uniform(.437,.926)
    lengths=[rng.uniform(.576,1.31)*r for k in range(n)]
    rot=rng.uniform(0,tau)
    for j in (0,1):
        for k in range(n):
            a=tau*k/n
            d=lengths[k]*(1. if j else .742)
            u,v=cos(a)*ratio*d,sin(a)*d
            xx=x+u*cos(rot)-v*sin(rot)
            yy=y+v*cos(rot)+u*sin(rot)
            z=gis.z(xx,yy)+(-.044 if j else rng.uniform(.009,.029))
            vs.append((xx,yy,z))
            l=(k+1)%n
            fs.append((k+1,k+1+n,l+1+n,l+1) if j else (0,k+1,l+1))
    b.mesh(vs,fs,'soil',tint=rng.uniform(.466,.766),smooth=True)
    for i in range(4):
        u=x+r*rng.uniform(-.592,.632)
        v=y+r*rng.uniform(-.584,.597)
        w=rng.uniform(.018,.074)
        flint(b,rng,(u,v,gis.z(u,v)+.007),w,w*.779,w*.498,'rubble')

def mow(gis):
    from botany import meadow as sorrel
    rng=Random(gis.seed+17523)
    R=rng.uniform
    b=Batch()
    planted=0
    def patch(x,y,s,kind,stone=False):
        nonlocal planted
        a=R(0,tau)
        pose,z=gis.z.tile(x,y,a,s)
        if z<-.95 or gis.z(x,y)-z>.116: return
        if stone:
            ob=instance(scatter_rock(rng.randrange(6)),'Scree  •  Flint',VERGES,(x,y,z-.005),pose,(s,s,s*R(.681,1.049)))
        else:
            ob=instance(sward(kind,rng.randrange(4),True),'Rough grass  •  Tuft',VERGES,
                        (x,y,z-.007),pose,(s,s,R(.771,1.394)))
            gis.z.seat(ob)
            planted+=len(ob.data.loop_triangles)
        tone=R(.719,1.128)
        ob.color=(tone*R(.911,1.143),tone,tone*R(.738,1.219),1.)
    # Work from the irregular earth at the edge of the paved crossing into
    # looser bands of straw and then the higher, unmown river-side growth.
    north0,south0=gis.north,gis.south
    for north,start in ((True,north0),(False,south0)):
        sign=1 if north else -1
        for side in (-1,1):
            for j in range(104 if north else 88):
                d=R(3.46,149 if north else 167)
                y=start+d*sign
                c=float(gis.axis(y))
                margin=gis.shoulder(y)
                x=c+side*(margin+R(1.096,2.63))
                if north and abs(x-gis.river(y)[0])<gis.river(y)[1]+.79:continue
                if gis.maria and north and abs(y-276)<2.:continue
                if gis.lanes.distance(Point(x,y))<1.191:continue
                if j%6==0:exposed(b,gis,rng,x,y,R(.491,1.19))
                patch(x,y,R(.349,.947),0,j%3==0)
                if j%4==0:
                    u=x+side*R(.789,1.314)
                    ob=instance(sorrel(j%6),'Wayside • Dock',VERGES,(u,y,gis.z(u,y)-.047),R(0,tau),R(.696,1.334))
                    gis.z.seat(ob)
    # A broken meadow across both approaches. Height and density vary with
    # the local moisture and the former line of the path.
    sites=[]
    if gis.maria:
        sites.extend((R(-83,61),R(-418,-301),R(.837,2.173)) for i in range(1572))
        sites.extend((R(-55,42),R(259,363),R(.823,1.761)) for i in range(476))
        sites.extend((R(-20,23),R(-405,-362),R(.706,1.473)) for i in range(332))
    else:
        sites.extend((R(-49,74),R(27.1,169),R(1.351,2.461)) for i in range(1216))
        sites.extend((R(-19,31),R(26.4,98),R(.716,1.737)) for i in range(653))
        sites.extend((R(-87,114),gis.end-R(19,176),R(1.339,2.289)) for i in range(680))
    rng.shuffle(sites)
    for i,(x,y,s) in enumerate(sites):
        north=y>0
        d=abs(y-(north0 if north else south0))
        if gis.verge(x,y)<.583+1.3*s:continue
        if north:
            line,w=gis.river(y)
            if abs(x-line)<w+2.36:continue
            if gis.maria and abs(y-276)<2.41 and x<-3 and x>-30:continue
        if gis.lanes.distance(Point(x,y))<s+.11 or gis.yards.distance(Point(x,y))<s:continue
        if not gis.maria and gis.crofts.distance(Point(x,y))<s:continue
        density=.587+.216*sin(.156*x+.331*y)+.161*cos(.413*x-.514*y)
        if abs(x)<20 and d<58:density+=.136
        if rng.random()>density:continue
        if i%9==3:
            exposed(b,gis,rng,x,y,R(.449,1.713))
            patch(x,y,s*R(.419,.823),0,True)
        elif planted<(1360000 if gis.maria else 1175000):
            kind=2 if rng.random()<.263 else 1 if rng.random()<.649 else 0
            patch(x,y,s,kind)
    if b.verts:b.finish('Dry bank  •  Bare patches',VERGES)
    print('Grass triangles',planted,flush=True)

@lru_cache(None)
def rushes(seed):
    """Water-loving marginal reeds and the clubbed heads of reedmace."""
    from botany import rad,UP
    rng=Random(19071+seed*811)
    R=rng.uniform
    b=Batch()
    mat=meadow_material()
    for k in range(14):
        a=2.39996*k+R(-.14,.16)
        radial=rad(a)
        h=R(.452,.907)
        p=radial*R(.01,.086)-UP*.116
        d=radial*R(.076,.415)+Vector((.093,0,0))
        v=rad(a+pi*.5)*R(.008,.018)
        m=p+UP*h*.466+d*.133
        q=p+UP*h*.824+d*.562
        tip=p+UP*h+d
        b.mesh((p-v,p+v,m+v,m-v,q-v*.58,q+v*.58,tip),((0,1,2,3),(3,2,5,4),(4,5,6)),mat,
               tint=(R(.081,.183),R(.136,.216),R(.026,.064)),
               uvs=((-1,0),(1,0),(1,.48),(-1,.48),(-.8,.856),(.8,.856),(0,1)),smooth=True)
    for k in range(1+seed%2):
        p=rad(k)*.021-UP*.101
        q=p+rad(1.643*k)*.146+UP*R(.721,1.056)
        b.cyl(p,q,.005,'reed',n=4,r2=.003,caps=False)
        b.cyl(q,q+UP*.116,.014,'timber',n=5,r2=.011)
        b.cyl(q+UP*.116,q+UP*.174,.004,'straw',n=3,r2=.0014,caps=False)
    return b.data('Typha • '+str(seed))

@lru_cache(None)
def wildflower(seed):
    """Individual ox-eye daisies, field poppies and ribwort rosettes."""
    from botany import UP,rad,foliate
    rng=Random(seed*1241+177)
    R=rng.uniform
    mat=meadow_material()
    b=Batch()
    for i in range(14):
        a=i*2.39996+R(-.244,.21)
        root=rad(a)*.017-UP*.027
        tip=root+rad(a)*R(.169,.296)+UP*R(.057,.194)
        mid=root.lerp(tip,.517)+UP*R(.065,.137)
        w=rad(a+pi/2)*R(.014,.037)
        edge=mid-UP*.014
        b.mesh((root,edge-w,mid,edge+w,tip),((0,1,2),(0,2,3),(1,4,2),(2,4,3)),
               mat,tint=(R(.066,.111),R(.123,.214),R(.027,.059)),
               uvs=((0,0),(-1,.49),(0,.536),(1,.529),(0,1)))
    colors=((1,.987,.791),(1.08,.916,.722),(.964,.622,.162),
            (.824,.083,.027),(.964,.985,.832),(.869,.812,.587))
    for j in range(2+seed%3):
        p=Vector((0,0,-.033))
        a=2.4*j
        top=p+rad(a)*R(.056,.173)+UP*R(.321,.647)
        stem=p.lerp(top,.711)+rad(a+1.12)*.048
        b.cyl(p,stem,.0029,'leaf',n=3,r2=.0017,caps=False)
        b.cyl(stem,top,.0019,'reed',n=3,r2=.0012,caps=False)
        for k in range(3):foliate(b,p.lerp(stem,.23+.23*k),a+2.42*k,.51,.09,.019,.037,'leaf',.94)
        if seed>=5:
            b.cyl(top,top+UP*.094,.011,'reed',n=5,r2=.005)
        else:
            n=6 if seed==3 else 9
            for k in range(n):
                foliate(b,top,a+k*tau/n,.917 if seed==3 else .364,
                        R(.024,.047),.023 if seed==3 else .011,.011,'blossom',colors[seed])
            b.ball(top+UP*.005,(.012,.012,.009),'straw' if seed!=3 else 'soot',n=5,rings=3)
    return b.data('Meadow flowers • '+str(seed))

def inundation(gis):
    """Detail the lip of the first meander and the lighter, grazed apron."""
    rng=Random(gis.seed+3087)
    R=rng.uniform
    start=257.78 if gis.maria else 25.84
    b=Batch()
    for i in range(466):
        y=start+R(0.,1.)**1.73*112
        if gis.maria and abs(y-276)<2.4:continue
        x,w=gis.river(y)
        side=1 if rng.random()<.676 else -1
        u=x+side*(w+R(.877,3.79))
        z=gis.z(u,y)
        if z< -1.784:continue
        if i%5==0:
            size=R(.083,.312)
            flint(b,rng,(u,y,z-.033),size,size*.741,size*R(.388,.914),'moss' if i%2 else 'rubble')
        else:
            s=R(.491,1.218)
            ob=instance(rushes(i%4),'Reedmace  •  Upper river',VERGES,(u,y,z-.016),R(0,tau),(s,s,s*R(.686,1.292)))
            gis.z.seat(ob)
    # Infill the earth just beyond the two original rows of footway stones.
    for i in range(498 if gis.maria else 273):
        if gis.maria:
            x,y=(R(-41.2,24.6),R(-397.,-339.)) if i%4 else (R(-68,-14),R(-385,-323))
            size=R(.491,1.524)
        else:
            y=start+R(.092,1.)**1.62*83
            middle=gis.axis(y)
            side=-1 if i%4 else 1
            x=middle+side*R(6.378,13.071)
            cx,w=gis.river(y)
            if abs(x-cx)<w+1.41:continue
            size=R(.462,1.136)
        if abs(x-gis.axis(y))<5.614+size:continue
        if gis.lanes.distance(Point(x,y))<size:continue
        z=gis.z(x,y)
        if i%3:
            pose,level=gis.z.tile(x,y,R(0,tau),size)
            kind=rng.choice((0,0,1,1,2))
            ob=instance(sward(kind,rng.randrange(4),True),'Rough grass  •  Close turf',
                        VERGES,(x,y,level-.006),pose,(size,size,R(.87,1.396)))
            ob.color=(R(.814,1.243),R(.84,1.131),R(.74,1.22),1.)
            gis.z.seat(ob)
            if i%7:continue
        for j in range(1+i%4):
            u=x+R(-.439,.427)
            v=y+R(-.41,.42)
            ob=instance(wildflower((i+j)%6),'Yarrow  •  Flowering weeds',
                        VERGES,(u,v,gis.z(u,v)-.007),R(0,tau),R(.644,1.197))
            gis.z.seat(ob)
        if i%9==0:
            w=R(.058,.211)
            flint(b,rng,(x,y,z-.01),w,w*R(.764,1.21),w*.612,'rubble')
    if not gis.maria:
        # Distinctive harvest racks on the eastern verge beside the new fork,
        # with a field opening aligned to the existing break in the fence.
        for x,y in ((31.1,83.),(34.8,84.),(38.5,82.3),(41.,82.7)):
            instance(hay(rng.randrange(3),True),'Harvest  •  Gate road',FARMS,
                     (x,y,gis.z(x,y)),R(-.48,.41),R(.783,1.174))
        from capital_edge import stead
        for x,y,a,w,d in ((44.412,94.3,-.254,1.137,.997),(60.13,109.71,.349,.912,.811)):
            instance(stead(0 if x<45 else 1,1 if x<45 else 0),'Stables  •  Gate pasture',FARMS,
                     (x,y,gis.z(x,y)-.374),a,(w,d,.849))
        # Raised earth where the quay wall gives way to soft riverbank.
        for side in (-1,1):
            for k in range(57):
                y=R(25.45,27.344) if k<36 else R(27.,34.)
                edge=gis.axis(y)+side*(gis.shoulder(y)+.983)
                x=R(max(-8.016,edge-3.237),edge) if side<0 else R(edge,edge+2.278)
                z=gis.z(x,y)
                w=R(.026,.189)
                flint(b,rng,(x,y,z+.012),w,w*R(.638,1.21),w*R(.311,.782),rng.choice(('granite','rubble','moss')))
                if k%4==0:
                    ob=instance(wildflower(k%5),'Coltsfoot  •  Kerb',
                             VERGES,(x,y,z-.016),R(0,tau),R(.673,1.237))
                    gis.z.seat(ob)
    b.finish('River bluff  •  Weathered limestone',VERGES)

def wild_wood(gis):
    """Irregular, connected stands in sheltered depressions south of Maria."""
    from capital_edge import grove
    rng=Random(801714)
    R=rng.uniform
    groups=[]
    # A handful of damp gullies carry a succession of larger trees, while
    # bare ridges, lakes of grass and the gate approaches remain visible.
    centres=[(-479,-238,1.41),(-593,88,-1.28),(-336,-427,-.633),
             (-266,-645,.676),(344,-372,-1.015),(451,-83,.827),
             (798,24,1.136),(289,-604,-.206),(664,-477,.682)]
    for i in range(104):
        x=R(-1911,1868)
        y=R(-1734,163.)
        if hypot(x,min(0,y-30))<384.:continue
        centres.append((x,y,R(-pi,pi)))
    for x,y,a in centres:
        shade=R(.681,1.037)
        arc=R(-.631,.63)
        count=rng.randint(8,21)
        step=R(11.7,19.94)
        for i in range(count):
            t=i-(count-1)*.5
            phi=a+arc*t/count
            u=x+t*step*cos(phi)+rng.gauss(0,18.4)
            v=y+t*step*sin(phi)+rng.gauss(0,24.2)
            if v>gis.n-39 or hypot(u,min(0,v-30))<369.:continue
            if abs(u)<154. and v>-635.:continue
            if gis.verge(u,v)<32.:continue
            if min(hypot(u-x0,v-y0) for x0,y0,a0 in RUINS)<32.:continue
            kind=rng.choices((0,1,2),(.411,.386,.203))[0]
            s=R(.647,1.341)
            w=R(.693,1.237)
            h=R(.803,1.291)
            # The clustered tree asset has deep roots, but avoid floating
            # outer trunks where a remote ridge is especially steep.
            z=gis.z(u,v)
            if kind:
                spread=(10.1 if kind==1 else 15.48)*s
                low=min(gis.z(u+spread*dx,v+spread*dy) for dx,dy in
                        ((1,0),(-1,0),(0,1),(0,-1),(.7,.7),(-.7,.7),(.7,-.7),(-.7,-.7)))
                z=min(z,low+3.32*s*h)
            tone=shade*R(.782,1.196)
            tint=(tone*R(.862,1.181),tone*R(.829,1.092),tone*R(.706,1.141),1.)
            groups.append((rng.randrange(6),kind,(u,v,z-.446),R(0,tau),(s,s*w,s*h),tint))
    rng.shuffle(groups)
    total=0
    for seed,kind,loc,a,scale,tint in groups:
        if total>=252000:break
        data=grove(seed,kind)
        ob=instance(data,'Uncut wood  •  Oak and hornbeam',WILDS,loc,a,scale)
        ob.color=tint
        total+=len(data.loop_triangles)
    print('Wild wood',total,'triangles',flush=True)

RUINS=((-396.2,-128.7,-.381),(393.6,-243.8,.264),(-104.7,-568.9,.723),(-716.3,-611.2,-.861))

@lru_cache(None)
def black_spruce(seed):
    """Overlapping whorls of pendulous, divided branches at the ruin margins."""
    from leafwork import shoot,CEDAR
    from arbor import grove_material
    rng=Random(3651+407*seed)
    R=rng.uniform
    b=Batch()
    up=Vector((0,0,1.))
    top=Vector((R(-.253,.281),R(-.314,.219),R(11.112,13.467)))
    b.cyl((0,0,-.79),top,.221,'bark',n=7,r2=.024)
    for i in range(69):
        f=(i+.783)/70.
        t=.143+.852*f
        a=2.399963*i+R(-.221,.219)
        out=Vector((cos(a),sin(a),0))
        v=up.cross(out)
        reach=R(1.952,3.07)*(1.-.941*f**1.39)
        p=top*t
        d=out*reach+up*(R(-.266,.061)*reach+.546*f)
        b.cyl(p,p+d,.042,'bark',n=3,r2=.007,caps=False)
        # Dark folded inner twigs support the finer needle silhouettes.
        tone=R(.689,1.189)*(.727+.46*f)
        tint=(.037*tone,.081*tone,.036*tone)
        pts=[p,p+d*.68-up*.4]
        for k in range(6):
            q=p+d*(.53+.46*sin(pi*k/5))
            width=reach*.78*(k/5-.5)
            pts.append(q+v*width-up*R(.081,.466))
        faces=[(0,2,1),(0,1,7)]+[(1,k,k+1) for k in range(2,7)]
        b.mesh(pts,faces,grove_material(),tint=tint,
               uvs=[(.5,0),(.5,.187)]+[(k/5,1) for k in range(6)])
        for j in range(4):
            start=p+d*(.137+.174*j)
            lateral=v*((-1 if j%2==0 else 1)*R(.153,.39)*reach)
            dart=d*R(.38,.69)+lateral+up*R(-.368,.167)
            across=dart.cross(out+up*R(-.91,-.378)).normalized()*R(.188,.368)*dart.length
            shoot(b,rng,start,dart,across,tint,CEDAR)
    return b.data(f'Spruce  •  Woodland edge {seed}')

def mature_trees():
    # Only the pines within a few dozen metres of a ruined corner need
    # individually visible sprays. The original distant forests stay intact.
    close=[]
    for ob in group(WOOD).objects:
        x,y,z=ob.location
        if y>=200. or not ob.data.name.startswith('Spruce'):continue
        d=min(hypot(x-x0,y-y0) for x0,y0,a in RUINS)
        if d<46.:close.append((d,ob))
    increase=0
    for i,(_,ob) in enumerate(sorted(close,key=lambda p:p[0])[:28]):
        data=black_spruce(i%3)
        increase+=len(data.loop_triangles)-len(ob.data.loop_triangles)
        ob.data=data
    print('Surviving spruce upgrade',increase,'expanded triangles',flush=True)

def tumbled_stone(gis):
    """A few roofless wall corners. No inhabited buildings or fenced yards."""
    from botany import coppice
    for index,(x0,y0,a) in enumerate(RUINS):
        rng=Random(7182+index*47)
        R=rng.uniform
        c,s=cos(a),sin(a)
        b=Batch()
        def xy(u,v):
            return x0+c*u-s*v,y0+s*u+c*v
        # Worn masonry is thick enough to stand in fragments without a
        # supporting roof frame. Courses sink directly into the slope.
        for side,(u0,v0,du,dv,length) in enumerate((
                 (-5.8,-3.9,0,1,8.32),(-5.44,-3.59,1,0,11.73),
                 (-5.41,4.071,1,0,7.348),(5.77,-3.23,0,1,5.721))):
            ends=[(0.,6.394,9),(8.45,length,5)] if side==1 else [
                (0.,min(length,5.566 if side!=3 else 3.417),[10,9,4,5][side])]
            for start,end,courses in ends:
                reverse=start>0
                for j in range(-1,courses):
                    # Stagger joints so every intact course bridges the one
                    # below. A broken return has a ragged, descending end.
                    remain=1. if j<1 else (1.-j/(courses+.36))**1.42
                    extent=min(end-start,.293+(end-start)*remain)
                    p=0.
                    while p<extent-.126:
                        w=R(.291,.728) if p or j%2 else R(.213,.337)
                        if extent-p-w<.212:w=extent-p
                        distance=end-p-.5*w if reverse else start+p+.5*w
                        x,y=xy(u0+distance*du,v0+distance*dv)
                        z=gis.z(x,y)
                        angle=a+(pi*.5 if dv else 0)+R(-.056,.054)
                        if j<0:
                            b.box((x,y,z-.38),(w+.038,.637,.836),'rubble',rot=angle,tint=.558)
                        else:
                            mat=rng.choice(('rubble','stone','granite','rubble','moss'))
                            off=j*.009
                            b.box((x+R(-.025,.021)+off,y+R(-.031,.033),z+j*.254+.107),
                                  (w+.014,R(.492,.623),R(.258,.286)),mat,rot=angle,
                                  bevel=R(.017,.038),tint=R(.459,.833))
                        p+=w
        for j in range(135):
            u=R(-8.71,7.9)
            v=R(-6.38,6.28)
            if j%3:u=-5.66+rng.gauss(0,1.68)
            x,y=xy(u,v)
            z=gis.z(x,y)
            w=R(.079,.459)
            flint(b,rng,(x,y,z-.026),w,R(.603,1.318)*w,w*R(.613,1.224),
                  rng.choice(('moss','rubble','granite','stone')))
        for j in range(5):
            u,v=R(-4.4,2.6),R(-3.36,3.)
            x,y=xy(u,v)
            x1,y1=xy(u+R(2.14,4.36),v+R(-2.263,2.119))
            b.beam((x,y,gis.z(x,y)+.048),(x1,y1,gis.z(x1,y1)+.117),
                   R(.136,.276),.183,'char' if j%2 else 'bark',tint=R(.683,.961))
        b.finish('Ruined footing  •  Fallen stone and weathered beams',WILDS)
        for j in range(7):
            x,y=xy(R(-7.81,1.17),R(-6.,6.))
            ob=instance(coppice(j%3,False),'Bramble  •  Tumbled masonry',WILDS,
                        (x,y,gis.z(x,y)-.143),R(0,tau),R(.699,1.387))
            ob.color=(.729,.803,.633,1.)
        for j in range(53 if index==1 else 25):
            u=R(-8.86,9.13)
            v=R(-9.42,6.48)
            if j%2==0:v=R(-6.18,-2.53)
            if j%7==1:u=-5.92
            if j>=31:
                u=R(-1.11,7.86)
                v=R(-13.51,-6.14)
            x,y=xy(u,v)
            width=R(.531,1.822)
            pose,z=gis.z.tile(x,y,R(0,tau),width)
            ob=instance(sward(j%3,rng.randrange(4),True),'Rough grass  •  Reclaimed stone',WILDS,
                        (x,y,z-.007),pose,(width,width,R(.759,1.379)))
            gis.z.seat(ob)
            ob.color=(.917,.873,.711,1.)

def broken_rails(gis):
    """Bleached stumps and fallen split oak beside the old expedition road."""
    rng=Random(30984)
    R=rng.uniform
    b=Batch()
    def site(y,side,offset):
        x=gis.axis(y)+side*(gis.shoulder(y)+offset)
        return Vector((x,y,gis.z(x,y)))
    up=Vector((0,0,1))
    for side,y,count in ((1,-313.4,3),(-1,-319.1,2),(-1,-333.81,2),
                        (1,-346.17,3),(-1,-374.9,2),(1,-419.67,2)):
        last=None
        for j in range(count):
            root=site(y-j*2.36+R(-.124,.223),side,R(1.31,1.789))
            d=R(.692,.981) if j==0 else R(.128,.569)
            lean=Vector((side*R(.097,.513),R(-.239,.176),d))
            if j==count-1:lean.y-=R(.318,.679)
            tip=root+lean
            mat='bark' if j%2 else 'timber'
            b.cyl(root-lean*.716-up*.194,tip,.099,mat,n=5,r2=.077,tint=R(.448,.861))
            for n in range(3):
                delta=Vector((R(-.034,.038),R(-.038,.034),0))
                b.cyl(tip+delta-up*.049,tip+delta+lean*R(.05,.159),.026,'wood',
                      n=4,r2=.004,tint=R(.453,.795))
            if last:
                if j==1 and count==3:
                    b.beam(last[0]+last[1]*.626,root+lean*.671,.077,.098,'timber',tint=.592)
                else:
                    end=root+Vector((side*.39,R(-.487,.307),0.))
                    end.z=gis.z(end.x,end.y)+.051
                    b.beam(last[0]+up*.045,end,.071,.108,'bark',tint=.792)
            last=(root,lean)
    b.finish('Expedition road  •  Splintered oak',WILDS)

def scree(gis):
    """Scattered cobbles and shallow runnels at the edge of the gate apron."""
    trail=next(o for o in group(ROADS).objects if o.get('Route')=='Scout trail')
    tree=_topography(trail)
    def bed(x,y):
        p,_,_,_=tree.ray_cast((x,y,40.),(0,0,-1),91.)
        return max(gis.z(x,y),p.z if p else -99.)
    rng=Random(304117)
    R=rng.uniform
    b=Batch()
    for i in range(161):
        y=-303.-R(0.,1.)**1.71*148.
        side=rng.choice((-1.,1.))
        middle=gis.axis(y)
        half=gis.shoulder(y)
        q=R(.823,1.229)
        if i%7==1:q=R(.279,.866)
        for j in range(rng.randint(2,8)):
            y0=y+rng.gauss(0,.482)
            x0=gis.axis(y0)+side*(half*q+R(-.278,.237))
            width=R(.022,.112)
            if q<.819:width*=.481
            if j==0 and q>.93:width*=1.69
            z=bed(x0,y0)
            flint(b,rng,(x0,y0,z-.004),width,width*R(.638,1.186),width*R(.294,.687),
                  rng.choice(('rubble','stone','moss','granite','rubble')))
        if i%4!=1 or q<.82:continue
        x=middle+side*(half+R(.397,.719))
        size=R(.136,.461)
        pose,z=gis.z.tile(x,y,R(0,tau),size)
        ob=instance(sward(i%2,rng.randrange(4),True),'Rough grass  •  Scoured bank',WILDS,
                    (x,y,z-.006),pose,(size,size,R(.532,1.027)))
        gis.z.seat(ob)
        ob.color=(.73,.817,.663,1.)
    b.finish('Expedition road  •  Scoured stones',WILDS)

def wilderness(gis):
    wild_wood(gis)
    mature_trees()
    tumbled_stone(gis)
    broken_rails(gis)
    scree(gis)
