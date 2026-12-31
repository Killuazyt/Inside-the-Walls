"""Lower Mitras. Measured additions to the canal, workshops and shaft market.

The local origin of each portable assembly is the sole of its stand. A person
working behind the counter faces local -Y. The common depth datum is FLOOR.
"""
from math import sin,cos,pi,tau,sqrt,hypot,atan2,exp
from random import Random
from functools import lru_cache

import bpy
import numpy as np
from mathutils import Vector
from shapely import union_all
from shapely.geometry import Point,Polygon,LineString,box
from kit import Batch,instance
from materials import Graph,get
from district import offset
from houses import House
from low_plan import MAIN,CHANNEL,WIDTH,SPANS,FLOOR,PILASTERS,CY
from mineshaft import LIGHT
from photography import point_light
from life import _sheet,_turn,_circle,_strap,_spindle
from inner_life import InnerWorkshop,_loop,_rounded
from tenements import GROUND,covered

BAZAAR='11  |  Kettle and wheelwright  ·  茶棚与修轮铺'
SHORE='11  |  Sluices  ·  石渠与引水'
PROVISIONS='11  |  Storekeepers  ·  沿街货栈'
MARKS='11  |  Rut and silt  ·  车辙与湿泥'
WATER=-1.097+.983/2
TEA=(250.232,-106.173,-1.174)
SHOP=(230.339,-112.012,.405)
PUMP=(275.952,-76.757,-.316)


def xy(p,x=0.,y=0.):
    a=p[2]
    return p[0]+x*cos(a)-y*sin(a),p[1]+x*sin(a)+y*cos(a)


def oil(name,pt,watts,size=.149,c=(1.,.393,.137)):
    return point_light('Quarry  •  '+name,watts,c,pt,size,LIGHT)


def imprint(b,x,y,z,s=1.,a=0.):
    """The quartermaster's brand on a board or a folded invoice."""
    with b.transform((x,y,z),a,s):
        for sign in (-1,1):
            b.beam((sign*.063,0,0),(0,0,.061),.008,.003,'char',tint=.54)
            b.beam((sign*.063,0,0),(0,0,-.061),.008,.003,'char',tint=.54)
        for j in range(3):
            x=(j-1)*.016
            b.box((x,-.0006,.005),(.005,.002,.038-.016*abs(j-1)),'char',tint=.43)


def tag(b,x,y,z,k=0,s=1.):
    with b.transform((x,y,z),(0,-.137+.047*k,0),s):
        b.box((0,0,-.047),(.078,.004,.113),'sail',tint=.745)
        imprint(b,0,-.0026,-.031,.327)
        for j in range(2+(k%3)):
            b.box((-.006,-.0028,-.06-j*.008),(.043-.009*(j%2),.0017,.0022),'char',tint=.54)
        b.cyl((0,-.004,-.004),(0,-.008,-.004),.0051,'brass',n=7,tint=.482)


def new_material(label,colour,rough=.53,metal=.0):
    m=bpy.data.materials.new('Undercroft  •  '+label)
    m.diffuse_color=(*colour,1.)
    m.use_nodes=True
    g=Graph(m.node_tree)
    bs=g.node('BsdfPrincipled',{'Base Color':colour,'Roughness':rough,'Metallic':metal})
    g.arrange(g.node('OutputMaterial',{'Surface':bs.outputs[0]}))
    return m


@lru_cache(None)
def damp_wall():
    """Salts, wet masonry and a dark water mark on the actual drain face."""
    m=get('stone').copy()
    m.name='Undercroft  •  Capillary rise'
    g=object.__new__(Graph)
    g.tree=m.node_tree
    g.nodes=g.tree.nodes
    bs=next(n for n in g.nodes if n.type=='BSDF_PRINCIPLED')
    color=bs.inputs['Base Color'].links[0].from_socket
    normal=bs.inputs['Normal'].links[0].from_socket
    pos=g.node('NewGeometry').outputs['Position']
    stain=g.noise(g.vmath('MULTIPLY',pos,(1.,3.48,.65)),1.24,4,.67,.24,'Leaching joints')
    clumps=g.noise(pos,20.7,3,.65,.46,'Salt crystals')
    z=g.math('SUBTRACT',g.node('SeparateXYZ',{0:pos}).outputs[2],FLOOR+WATER)
    tide=g.math('SUBTRACT',z,g.math('MULTIPLY',stain,.276))
    wet=g.remap(tide,-.019,.166,1.,0.)
    moss=g.math('MULTIPLY',wet,g.remap(g.math('ADD',clumps,stain),.89,1.251,0.,1.))
    pigment=g.mix(g.mul(color,(.31,.379,.355),wet),(.026,.044,.016),moss)
    line=g.math('ABSOLUTE',g.math('SUBTRACT',tide,.099))
    salt=g.math('MULTIPLY',g.remap(line,.001,.026,.47,0.),clumps)
    pigment=g.mix(pigment,(.133,.118,.086),salt)
    g.put(bs.inputs['Base Color'],pigment)
    g.put(bs.inputs['Roughness'],g.remap(wet,.12,.98,.762,.184))
    g.put(bs.inputs['Normal'],g.bump(clumps,.008,.57,normal))
    g.arrange(next(n for n in g.nodes if n.type=='OUTPUT_MATERIAL'))
    return m


def road_wear(x,y):
    """Traffic radiates out from the bridge. Keep paired ruts 1.3 m apart."""
    def band(axis,gauge,station,seed):
        sep=np.abs(axis)-gauge
        softness=.568+.203*np.sin(station*.583+seed)+.163*np.sin(station*1.317-seed)
        width=.147+.034*np.cos(station*1.723+seed)
        return softness*np.exp(-(sep/width)**2)
    def gate(t,lo,hi):
        return np.clip(np.minimum(t-lo,hi-t)*.4,0,1)
    # Runs start and end on dry land. None cuts through the central stairs.
    centre=-94.946+.425*np.sin((x-CHANNEL)*.145)+.249*np.sin((x-CHANNEL)*.296)
    w=band(y-centre,.667,x,0.)*(gate(x,169.,215.)+gate(x,250.,316.))
    for q,x0 in enumerate((267.022,276.214)):
        line=x0+.386*np.cos(y*.114+q)+.149*np.sin(y*.249)
        w=np.maximum(w,band(x-line,.622,y,q+2)*gate(y,-146.,-39.))
    axis=236.37+.573*np.cos(.221*y)+.263*np.cos(.389*y)
    w=np.maximum(w,band(x-axis,.652,y,3)*(gate(y,-166.,-108.)+gate(y,-82.,-29.)))
    # The loading ramp itself is protected. Approach it on a broad S bend.
    turn=249.748+5.518*np.tanh((x-252.59)*.124)
    cart=-97.57+.24*(turn-248.86)+.48*np.sin((x-250)*.369)
    w=np.maximum(w,band(y-cart,.578,x,1.73)*gate(x,248.65,266.52))
    w=np.maximum(w,.437*np.exp(-((np.abs(x-CHANNEL)-2.694)/.271)**2)*
                 (.753+.246*np.sin(3.314*y)))
    w=np.maximum(w,.621*np.exp(-((x-PUMP[0])*.587)**2-((y-PUMP[1])*.315)**2))
    return w


class Levelling:
    """Sample displaced street vertices with the same indexing as streets.relief."""
    def __init__(self):
        self.tiles=[]
        col=bpy.data.collections.get(GROUND)
        if col is None:return
        for ob in col.objects:
            if not ob.name.startswith('Quarry  •  Setts'):continue
            # Only the four underground paving meshes receive this wear layer.
            # No shared surface material or building prototype is edited.
            if ob.data.users>1:ob.data=ob.data.copy()
            m=ob.data
            p=np.empty((len(m.vertices),3),np.float32)
            m.vertices.foreach_get('co',p.ravel())
            nx=np.flatnonzero(p[:,1]!=p[0,1])[0]
            wear=m.attributes.get('Wheel Wear')
            if wear is None:
                w=road_wear(p[:,0],p[:,1])
                wear=m.attributes.new('Wheel Wear','FLOAT','POINT')
                wear.data.foreach_set('value',np.ascontiguousarray(w,dtype=np.float32))
                p[:,2]=np.maximum(-.0326,p[:,2]-.0148*w)
                m.vertices.foreach_set('co',p.ravel())
                m.update()
            p=p.reshape(-1,nx,3)
            ny,nx=p.shape[:2]
            x0,y0=p[0,0,:2]
            x1,y1=p[-1,-1,:2]
            self.tiles.append((float(x0),float(y0),float(x1),float(y1),
                               (nx-1)/float(x1-x0),(ny-1)/float(y1-y0),p[:,:,2].copy()))
    def __call__(self,x,y):
        for x0,y0,x1,y1,dx,dy,z in self.tiles:
            if x0<=x<=x1 and y0<=y<=y1:
                u,v=(x-x0)*dx,(y-y0)*dy
                j=min(int(v),len(z)-2)
                i=min(int(u),len(z[0])-2)
                u-=i
                v-=j
                a=float(z[j,i]);c=float(z[j+1,i+1])
                if v>u:return a*(1-v)+float(z[j+1,i])*(v-u)+c*u
                return a*(1-u)+float(z[j,i+1])*(u-v)+c*v
        return -.034

    def bed(self,p,w,d):
        return min(self(*xy(p,w*i/2,d*j/2)) for i in (-1,0,1) for j in (-1,0,1))-.0025


class Street:
    """Linked workshops with per-placement floor levels and working lights."""
    def __init__(self,plan):
        self.floor=Levelling()
        self.plan=plan
        self.meshes={}
        self.objects=[]
        self.used=[]
        self.r=Random(783712)
        self.walls=[]
        self.doors=[]
        for h in plan['lots']:
            w=h['w'];d=h['d']
            if not (150.<h['x']<335 and -188.<h['y']<-15.):continue
            rect=Polygon([offset(h,u,v) for u,v in
                          ((-w/2,0),(w/2,0),(w/2,d),(-w/2,d))])
            self.walls.append(rect)
            if h['l']<1:
                # The distant blocks share scaled prototypes. Keep all of the
                # frontage clear, whichever door this prototype happens to use.
                self.doors.append(Polygon([offset(h,u,v) for u,v in
                          ((-w/2,0),(w/2,0),(w/2,-1.46),(-w/2,-1.46))]))
                continue
            house=House(h['s'],w,d,h['f'],h['k'],h['l'])
            for op in house.apertures(0,0,w,0,house.level[1]):
                if op.use not in ('door','cart'):continue
                ext=op.w*.5+(.423 if op.use=='cart' else .289)
                self.doors.append(Polygon([offset(h,u,v) for u,v in
                    ((op.x-ext,.17),(op.x+ext,.17),(op.x+ext,-2.04),(op.x-ext,-2.04))]))
        self.reserved=union_all([*self.walls,*self.doors,Point(*MAIN[:2]).buffer(14.041),
                   box(245.,-99.,252.,-94.),box(CHANNEL-2.43,-299,CHANNEL+2.43,114.),
                   *(Point(x,y).buffer(r*1.34) for x,y,r in PILASTERS),
                   *(box(CHANNEL-8.,y-3.84,CHANNEL+8.,y+3.84) for y in SPANS)])
    def data(self,key,model):
        if key not in self.meshes:
            b=model() if callable(model) else model
            mesh=b.data('Quarry  •  '+key)
            self.meshes[key]=covered(mesh)
        return self.meshes[key]
    def put(self,key,model,col,p,z=None,scale=1.,tint=1.,size=None):
        x,y,a=p
        if z is None:z=self.floor(x,y)-.005
        mesh=self.data(key,model)
        ob=instance(mesh,'Lower street  •  '+key,col,(x,y,FLOOR+z),a,scale)
        ob.color=(tint*.989,tint*.963,tint*.911,1.)
        self.objects.append(ob)
        if size:
            self.used.append((key,rectangle(p,size)))
        return ob
    def valid(self,p,size,margin=.12):
        spot=rectangle(p,size).buffer(margin)
        return not self.reserved.intersects(spot) and not any(q.intersects(spot) for _,q in self.used)
    def stats(self):
        tris={m:len(m.loop_triangles) for m in self.meshes.values()}
        print('Under-city workshop:',len(tris),'meshes,',len(self.objects),'placements,',
              sum(tris.values()),'unique triangles,',sum(tris[o.data] for o in self.objects),
              'visible triangles',flush=True)


def rectangle(p,size):
    w,d=size
    return Polygon([xy(p,w*i/2,d*j/2) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))])


def counter_feet(b,w,d,y0,base=-.043):
    for i in (-1,1):
        for j in (-1,1):
            x,y=w*.364*i,d*.409*j+y0
            b.box((x,y,.5*(base+.036)),(.156,.15,.036-base),'char',bevel=.006)
            b.box((x,y,.035),(.143,.137,.028),'rust',bevel=.004,tint=.619)


def brace(b,x,y,z=.075):
    for j in range(3):
        b.box((x,y,z+.024*j),(.13,.122,.018),'iron',bevel=.004,tint=.686)
    for s in (-1,1):
        _spindle(b,(x+s*.044,y-.055,z+.024),(x+s*.044,y-.072,z+.024),.012,'rust',n=7)


class LowerWorkshop(InnerWorkshop):
    def oil_hook(self,x,y,top,length,h=.382):
        """Lamp suspended from an iron eye, not embedded in the crosspiece."""
        b=self.b
        z=top-length
        _spindle(b,(x,y,top+.006),(x,y,z+.046),.0069,n=7)
        _loop(b,(x,y,z+.05),.019,.022,.0049,'iron',(pi/2,0,.9),.74,10,5)
        self.lantern((x,y,z),h)

    def canopy(self):
        b=self.b
        # Front lintel pitches down from a rear storage rack. A reused sail
        # takes a shallow catenary between four rafters and three cross laths.
        rear=.773; front=-.764
        def height(y):return 2.293+.285*(y-front)
        def cover(x,y):
            u=(x+1.62)/3.24
            v=(y+.949)/1.899
            crease=.013*sin(27*x-1.43*y)+.008*cos(48*x+2.29*y)+.007*sin(12*x+.72*y)
            stretch=.872+.128*cos(3*x)
            sag=-.091*sin(pi*(y-front)/(rear-front))**2*cos(pi*x/.954)**2
            return height(y)+.061+crease*stretch+sag+.009*sin(81*u+4.1*v)
        for i in (-1,1):
            x=i*1.437
            for j,y in enumerate((front,rear)):
                z=height(y)
                b.box((x,y,z*.5-.061),(.084,.096,z+.112),'timber',bevel=.008,tint=.884)
                b.box((x,y,.007),(.21,.202,.118),'stone',bevel=.014,tint=.695)
                brace(b,x,y)
                b.beam((x,y,z-.39),(x-.387*i,y,z-.096),.061,.067,'oak',bevel=.004)
                b.beam((x,y,z-.47),(x,y+(.381 if j==0 else -.381),z+(.056 if j==0 else -.141)),
                       .067,.053,'wood',bevel=.005)
                for k in range(4):
                    _loop(b,(x,y,z-.096+k*.012),.074,.078,.0071,'rope',(.011,.046,.154),.636,12,5)
                for k in (-.036,-.151,-.376):
                    _spindle(b,(x,y-.045,z+k),(x,y-.059,z+k),.009,'rust',7,.69)
            y=front if i<0 else rear
            _spindle(b,(-1.564,y,height(y)-.064),(1.564,y,height(y)-.064),.047,'wood',n=10,tint=.753)
        for x in (-1.437,-.479,.479,1.437):
            b.beam((x,front-.127,height(front-.127)),(x,rear+.126,height(rear+.126)),.071,.078,
                   'timber',bevel=.004,tint=.842)
        for y in (front,rear):
            b.box((0,y,height(y)+.027),(3.157,.052,.022),'wood',tint=.614)
        # Six different widths of salvaged canvas. Double seams catch the lamp.
        knots=(-1.62,-1.183,-.564,.065,.57,1.224,1.62)
        mats=('sail','blue','blue','blue','blue','sail')
        tones=(.537,.658,.924,.762,.662,.67)
        for j,(x0,x1) in enumerate(zip(knots,knots[1:])):
            rows=[]
            for k in range(16):
                y=-.949+1.899*k/15
                rows.append([(x,y,cover(x,y)) for x in np.linspace(x0,x1,17)])
            _sheet(b,rows,mats[j],tones[j],(x1-x0,1.961))
            b.rope([row[0] for row in rows],.0067,'rope',n=5,tint=.569)
            # Uneven, wind-creased front hem, with a faded double edging.
            def flap(x,t):
                drop=.176+.022*cos(7*x-1.04)+.029*sin(14*x)+.017*sin(31*x)
                return (x+.015*t*sin(10*x),-.949-.037*t-.025*t*sin(34*x),
                        cover(x,-.949)-t*drop-.007*t*cos(49*x))
            ys=(0,.14,.55,.702,.74,.787,.825,.981,1.)
            steps=[[flap(x,t) for x in np.linspace(x0,x1,17)] for t in ys]
            for n,(row,q) in enumerate(zip(steps,steps[1:])):
                stripe=n in (3,5)
                _sheet(b,[q,row],('sail' if mats[j]=='blue' else 'blue') if stripe else mats[j],
                       (.574 if stripe else tones[j]),(x1-x0,.18*(ys[n+1]-ys[n])))
            b.rope(steps[-1],.0037,mats[j],n=5,tint=.496)
            for i in (3,9,12):
                x,y,z=steps[-1][i]
                b.rope([(x,y,z),(x+.004,y+.009,z-.012),(x+.001,y+.006,z-.026+.007*sin(9*x))],
                       .0019,'sack',n=4,tint=.73)
        for x,y,w,d,clr in ((-.856,-.409,.263,.307,'sack'),(.774,.112,.241,.17,'green')):
            rows=[]
            for k in range(10):
                yy=y+d*(k/9-.5)
                row=[]
                for i in range(13):
                    xx=x+w*(i/12-.5)+.06*(yy-y)
                    row.append((xx,yy,cover(xx,yy)+.006))
                rows.append(row)
            _sheet(b,rows,clr,.474,(w,d))
            for line in (rows[0],rows[-1],[r[0] for r in rows],[r[-1] for r in rows]):
                for p,q in zip(line[::2],line[1::2]):
                    b.cyl(p,q,.0025,'rope',4,tint=.77)
        # Side screen protects the jars from drips without boxing in the stove.
        for side in (-1,1):
            x=side*1.449
            start=-.454 if side<0 else .238
            end=.671
            rows=[]
            for i in range(11):
                t=i/10
                row=[]
                for j in range(25):
                    f=j/24;y=start+(end-start)*f
                    z=height(y)-.055-(.978+.113*sin(f*4.384)+.042*sin(f*21.1))*t
                    xx=x+side*(.037*sin(f*31+1.22*t)+.049*sin(f*9+2*t))*(.183+.817*t)
                    row.append((xx,y,z))
                rows.append(row)
            _sheet(b,rows,'canvas',.548,(end-start,1.174))
            for j in (0,8,16,24):
                x,y,z=rows[0][j]
                _loop(b,(x,y,z+.032),.044,.068,.0046,'rope',(pi/2,0,0),.67,11,5)
            b.rope(rows[-1],.0055,'sack',n=4,tint=.778)
        # Pegged rails and two supplies shelves across the back.
        for z in (.322,1.033,1.524):
            b.box((0,rear,z),(2.884,.072,.092),'wood',bevel=.005,tint=.873)
            if z>.4:
                b.box((0,.628,z+.061),(2.815,.282,.038),'wood',bevel=.004,tint=.855)
                b.box((0,.496,z+.104),(2.836,.032,.062),'timber',bevel=.004)
                for x in (-1.36,1.36,0.):
                    b.beam((x,.757,z-.219),(x,.512,z+.039),.047,.054,'timber',bevel=.003)
        b.box((0,.801,1.168),(.087,.073,2.417),'wood',bevel=.005)
        for j in range(7):
            b.box((0,.822,.127+j*.133),(2.849,.044,.127),'plank',bevel=.004,tint=self.r.uniform(.431,.761))
        for j in range(6):
            x=-.938+j*.36
            self.pottery((x,.623,1.113),.249+(j%3)*.05,.118,.15*j,'jar',
                         ('pottery','ceramic','pottery')[j%3],self.r.uniform(.48,.838),stripe='paint' if j%2 else None)
        for i in range(4):
            self.tin((-.974+i*.351,.626,1.604),.089,.202+.026*i,'brass' if i==2 else 'iron',i)
        self.textiles((.703,.621,1.61),.633,.213,.105,'sail',.013,.731)
        self.textiles((.709,.618,1.715),.644,.231,.074,'green',-.041,.573)
        for j,x in enumerate((-1.201,-.989,-.713,.403,.732,.91)):
            # Herbs hang by short tied cords, never by the leaves.
            b.cyl((x,.728,2.472),(x,.727,2.337),.0034,'rope',5)
            self.bunch((x,.727,2.343),.333+.059*cos(j),.063,.217*j,herb='reed' if j in (2,4) else 'leaf')
        self.oil_hook(-.534,front,2.225,.247,.438)
        self.oil_hook(.913,front,2.225,.126,.378)

    def tin(self,loc,r,h,mat,k):
        b=self.b
        with b.transform(loc):
            _turn(b,[(r*.94,0),(r,.014),(r,h-.018),(r*.95,h)],mat,.713,n=18,caps=True)
            _strap(b,r+.002,.015,.016,'rust',.637,n=18)
            _strap(b,r+.003,h-.028,.026,'brass',.652,n=18)
            _spindle(b,(0,0,h),(0,0,h+.025),.019,'timber')
            tag(b,0,-r-.002,.701*h,k,.782)

    def hearth(self):
        """Portable charcoal brazier with an intake grid and a seamed iron kettle."""
        b=self.b
        for j in range(3):
            a=j*tau/3+.373
            x=.229*cos(a);y=.229*sin(a)
            b.beam((x*1.16,y*1.16,.013),(x,y,.623),.045,.033,'iron',bevel=.003)
            b.box((x*1.16,y*1.16,.006),(.09,.072,.085),'stone',bevel=.008)
        _turn(b,[(.17,.146),(.191,.166),(.182,.216),(.207,.321),(.233,.509),
                 (.253,.531),(.232,.557),(.204,.535),(.181,.424)],'soot',.617,24,caps=True)
        _strap(b,.235,.509,.037,'rust',.665,24)
        _strap(b,.189,.218,.029,'iron',.793,24)
        for j in (-1,1):
            _loop(b,(j*.243,0,.431),.067,.077,.009,'iron',(0,pi/2,0),.827,17,6)
            _spindle(b,(j*.219,0,.482),(j*.254,0,.488),.022,'rust')
        for i in range(19):
            a=i*tau/19
            b.box((.211*cos(a),.211*sin(a),.366),(.018,.023,.105),'black',rot=a,bevel=.006)
        # Poker and wood chips laid on the cold flag beneath.
        b.box((0,0,.013),(.57,.58,.044),'basalt',bevel=.013,tint=.723)
        for j in range(8):
            a=-.27+j*.069
            b.beam((-.205,.121+j*.016,.045),(.138,.102+j*.017,.043+.017*sin(j)),
                   .037,.033,'bark' if j%2 else 'oak',tint=.623)
        _spindle(b,(-.241,-.246,.05),(-.026,-.241,.406),.008,'iron')
        _spindle(b,(-.241,-.246,.05),(-.189,-.246,.143),.015,'wood')
        _turn(b,[(.236,.539),(.262,.577),(.267,.637),(.255,.659),
                 (.227,.661),(.216,.624),(.206,.578)],'iron',.711,n=32,caps=True)
        from inn import Taproom
        red=Taproom.hearth_finish(True)
        red.name='Tea stall  •  Cracked charcoal'
        for j in range(52):
            u=sqrt(j/52)
            x,y=.199*u*cos(j*2.403),.199*u*sin(j*2.403)
            z=.649+.028*cos(17*x)*sin(26*y)
            start=len(b.verts)
            b.ball((x,y,z),(.041,.032,.022),'char' if j%3 else red,
                   n=8,rings=4,rot=j,tint=.41 if j%3 else (.019+.024*abs(sin(j*4)),.0037,.00031))
            for k in range(start,len(b.verts)):
                p=b.verts[k]
                p.x+=.0038*sin(k*15.92)
                p.y+=.0048*cos(k*7.36)
                p.z+=.0031*sin(k*6.983)
            # Darker oxidation on the upward-facing facets. Deep cracks stay hot.
            if not j%3:
                for k in range(8):
                    f=len(b.faces)-15+k*2
                    b.tints[f]=tuple(t*(.063+.133*abs(cos(8*k+j))) for t in b.tints[f])
                    b.tints[f-17]=tuple(t*.57 for t in b.tints[f-17])
        for i in range(3):
            a=i*tau/3-.223
            b.beam((.234*cos(a),.234*sin(a),.61),(.142*cos(a),.142*sin(a),.765),
                   .033,.035,'iron',bevel=.004)
        with b.transform((0,0,.772),-.38):
            _turn(b,[(.147,0),(.183,.011),(.201,.043),(.215,.081),(.218,.146),
                     (.209,.189),(.19,.229),(.153,.266),(.123,.279),(.118,.302)],
                  'iron',.812,n=36,caps=True)
            _strap(b,.216,.092,.021,'rust',.826,n=36)
            _strap(b,.122,.299,.019,'brass',.732,n=32)
            _turn(b,[(.129,.307),(.127,.322),(.104,.331),(.073,.352),(.019,.354)],
                  'copper',.621,n=28,caps=True)
            b.ball((0,0,.373),(.029,.029,.027),'timber',n=10,rings=5)
            # Rolled spout and the dark aperture at its end.
            profile=_rounded([(-.174,.121,.054),(-.262,.126,.044),(-.302,.171,.038),
                              (-.325,.242,.031),(-.362,.298,.023),(-.396,.31,.028)])
            rows=[]
            for i,(x,z,r) in enumerate(profile):
                a,c=profile[max(0,i-1)],profile[min(len(profile)-1,i+1)]
                tilt=atan2(c[1]-a[1],c[0]-a[0])
                rows.append([(x-v*sin(tilt),u,z+v*cos(tilt)) for u,v,_ in _circle(r,0,16)])
            _sheet(b,rows,'iron',.924,smooth=True)
            b.rope(rows[-1],.003,'brass',n=5,tint=.688)
            b.face(rows[-1][:-1],'black',tint=.366)
            for s in (-1,1):
                _spindle(b,(0,s*.182,.209),(0,s*.243,.209),.031,'brass',10,.572)
                b.box((0,s*.228,.219),(.055,.039,.086),'iron',bevel=.008)
            pts=[(.029*sin(a),.231*cos(a),.236+.343*sin(a)) for a in np.linspace(0,pi,24)]
            b.rope(pts,.011,'iron',n=7)
            b.rope(pts[8:16],.021,'oak',n=10,tint=.532)
            for i in range(8,16):
                with b.transform(pts[i],(pi/2,0,0)):
                    _strap(b,.022,0,.005,'rope',.633,n=9)

    def cup(self,loc,turn,h=.094,r=.058,material='ceramic',full=True):
        b=self.b
        self.pottery(loc,h,r,turn,'cup',material,.743,stripe='paint' if material=='ceramic' else 'pottery')
        if full:
            x,y,z=loc
            b.cyl((x,y,z+h*.711),(x,y,z+h*.735),r*.857,tea_liquid(),n=22)
            _loop(b,(x,y,z+h*.736),r*.83,r*.83,.00155,tea_liquid(),n=19,sides=4)

    def tea(self):
        """Enough mugs for the first wagons, a tray and a small cash float."""
        b=self.b
        self.canopy()
        b.box((0,.739,2.464),(2.93,.063,.049),'oak',bevel=.006,tint=.58)
        with b.transform((1.029,-.376,0)):
            self.hearth()
        x0,y0=-.337,-.439
        self.trestle((x0,y0,0),2.039,.621,.883)
        with b.transform((x0,y0,0)):
            counter_feet(b,2.039,.621,0.)
        self.table_linen((-.295,y0,.884),.795,.624,.422,'canvas','blue')
        with b.transform((-.302,-.448,.892),.082):
            b.box((0,0,.015),(.626,.394,.029),'wood',bevel=.011,tint=.713)
            for i in (-1,1):
                b.box((0,i*.192,.039),(.626,.011,.047),'oak',bevel=.003,tint=.738)
                b.box((i*.307,0,.043),(.013,.382,.059),'oak',bevel=.004,tint=.695)
                b.beam((i*.314,-.097,.046),(i*.346,-.074,.073),.011,.015,'brass')
                b.beam((i*.346,-.074,.073),(i*.346,.074,.073),.013,.013,'brass')
                b.beam((i*.346,.074,.073),(i*.314,.097,.046),.011,.015,'brass')
            for i,(x,y,a,h,k) in enumerate(((-.209,.068,.21,.104,'pottery'),(.054,.066,-.8,.112,'ceramic'),
                     (.185,-.08,.174,.094,'pottery'),(-.099,-.085,2.57,.095,'ceramic'))):
                self.cup((x,y,.029),a,h,.055,k,full=i in (0,3))
            b.beam((-.014,-.147,.038),(.095,-.028,.035),.008,.005,'brass')
            b.ball((-.022,-.153,.037),(.015,.023,.003),'brass',n=9,rings=3,rot=-.54,tint=.671)
        # Tea packed loose in a turned earthen jar beside a short bamboo scoop.
        self.pottery((-.917,-.301,.884),.216,.126,-.212,'jar','pottery',.638,stripe='sage')
        b.cyl((-.917,-.301,1.047),(-.917,-.301,1.077),.068,'soil',n=18)
        for j in range(41):
            r=.061*sqrt(j/41)
            xx=-.917+r*cos(j*2.39);yy=-.301+r*sin(j*2.39)
            b.ball((xx,yy,1.078+.012*(1-r/.061)),(.006,.011,.004),'reed',
                   n=4,rings=3,rot=j,tint=(.311,.244,.173))
        _spindle(b,(-.905,-.287,1.065),(-.99,-.22,1.226),.0071,'oak')
        self.tin((-1.15,-.293,.884),.071,.303,'copper',1)
        self.tin((-1.218,-.538,.884),.077,.248,'brass',2)
        self.pottery((-.934,-.578,.884),.057,.104,.01,'bowl','ceramic',.594,'paint')
        for j in range(11):
            a=j*2.39
            r=sqrt(j/11)*.054
            x=-.934+r*cos(a);y=-.578+r*sin(a)
            b.box((x,y,.918+.011*(1-r/.054)),(.025,.022,.024),'crumb',rot=(.27,-.13,j),bevel=.004,tint=.873)
        self.pottery((.365,-.289,.884),.246,.103,-.357,'jug','ceramic',.681,'pottery',True)
        self.cup((.519,-.541,.884),-.054,.11,.063,'ceramic')
        self.cup((.229,-.499,.884),.346,.097,.06,'pottery',False)
        for j,(x,y,n) in enumerate(((.156,-.683,3),(.212,-.656,1),(.267,-.674,1),(.338,-.647,2))):
            for k in range(n):
                b.cyl((x,y,.884+.0037*k),(x,y,.8876+.0037*k),.0187,
                      'brass' if j<2 else 'copper',n=15,tint=.61+.086*j)
        self.textiles((-.749,-.479,.884),.13,.158,.043,'green',-.088,.593)
        self.willow((-.793,-.667,.0),.213,.147,1.147,tint=.634,compact=True)
        self.box_crate((-.286,-.747,.0),.54,.389,.306,rot=.014,wood='oak',sealed=True)
        self.sack((.111,-.621,.001),.529,.164,.135,tint=.651,stripe='red')
        self.cask((-1.101,.174,-.007),.772,.229,.43,wood='timber')
        self.chair((.873,.233,-.019),.466,-.54)
        self.box_crate((-.528,.39,-.014),.472,.414,.438,-.112,wood='wood')
        self.bolt((-.516,.417,.014),.548,.112,'sail',(.031,-.117,.044),.514)
        return b


@lru_cache(None)
def tea_liquid():
    return new_material('Bohea',(.063,.023,.0094),.091)


def tea_shop(scene):
    p=TEA
    level=scene.floor(*p[:2])-.004
    obj=scene.put('Four cups  ·  炭火茶棚',LowerWorkshop(17019).tea,BAZAAR,p,level,tint=.941,size=(3.266,2.036))
    import hearth
    # Steam follows the opening of the curved spout. A second, narrower
    # plume starts immediately above the last full glass at the counter.
    vapor=hearth.steam(obj,(1.029-.396*cos(.38),-.376+.396*sin(.38),1.083),
                      (.092,.079,.516),7)
    vapor.rotation_euler.y=-.284
    hearth.steam(obj,(.519,-.541,.965),(.048,.045,.267),3)
    ember=hearth.kindle(1.029,-.376,.622,(.189,.171,.122),0,BAZAAR,4)
    ember.parent=obj
    for title,x,y,z,en,sz,clr in (
            ('Hot coals',1.033,-.608,.703,2.67,.076,(1.,.181,.038)),
            ('Kettle light',-.541,-.779,1.742,33.51,.151,(1.,.467,.219)),
            ('Intake light',.902,-.842,1.894,19.33,.138,(1.,.557,.304))):
        lamp=oil(title,(*xy(p,x,y),FLOOR+level+z),en,sz,clr)
        if title=='Hot coals':hearth.flicker(lamp,4)


def paring(b,loc,rot,radius=.019,span=1.47,tint=1.):
    """A single curled shaving with a loose tail."""
    with b.transform(loc,rot):
        rows=[]
        for j in range(19):
            t=j/18
            a=t*tau*span
            r=radius*(1.-.452*t)
            x=r*sin(a)
            z=radius+.001-r*cos(a)
            rows.append([(x,t*radius*1.51+s*.0045,z) for s in (-1,1)])
        _sheet(b,rows,'oak',tint,(.009,span*tau*radius))


def vice(b,x,y,z):
    with b.transform((x,y,z)):
        _turn(b,[(.087,.0),(.093,.022),(.088,.045),(.066,.061),(.054,.129)],'iron',.879,16,caps=True)
        for i in (-1,1):
            for j in (-1,1):
                _spindle(b,(i*.052,j*.052,-.003),(i*.052,j*.052,.047),.0095,'rust',6,.541)
        b.box((0,-.031,.112),(.124,.319,.092),'iron',bevel=.011)
        for t in (-.142,-.018):
            b.box((0,t,.157),(.119,.069,.163),'iron',bevel=.011,tint=.713)
            b.box((0,t,.239),(.165,.068,.049),'steel',bevel=.007,tint=.523)
            for i in (-1,1):
                for j in range(6):
                    b.box((i*(.013+.011*j),t,.264),(.004,.055,.0018),'iron')
        _spindle(b,(0,-.27,.107),(0,.139,.107),.023,'steel',12,.532)
        _spindle(b,(0,-.266,.107),(0,-.201,.107),.037,'iron',12)
        _spindle(b,(-.081,-.246,.247),(.108,-.246,-.079),.009,'steel',7,.474)
        for p in ((-.081,-.246,.247),(.108,-.246,-.079)):b.ball(p,.0163,'rust',7,4)
        # Fresh spoke held between both jaws, a tenon ready at its far end.
        b.box((.028,-.08,.263),(.618,.058,.056),'oak',bevel=.008,tint=1.243)
        b.box((.375,-.08,.263),(.078,.031,.029),'oak',bevel=.004,tint=1.273)
        b.cyl((-.267,-.08,.263),(-.355,-.08,.263),.029,'wood',n=8,r2=.019)
        for xx in (-.154,-.147,.269):
            b.box((xx,-.08,.2915),(.002,.045,.0015),'char',tint=.597)
        for t in (-.1,-.09,-.08,-.07):
            b.box((-.041,t,.2916),(.043,.001,.0018),'timber',rot=.143,tint=.648)


def spoke_brace(b,loc,a):
    """A crank drill, offset handle, ferrules and a short helical auger."""
    with b.transform(loc,a):
        shaft=[(-.222,0,0),(-.123,0,0),(-.097,.106,0),(.041,.106,0),(.072,0,0),(.146,0,0)]
        b.rope(_rounded(shaft,1),.011,'iron',n=8,tint=.934)
        _spindle(b,(-.072,.106,0),(.017,.106,0),.021,'oak',9,.713)
        _spindle(b,(-.219,0,0),(-.177,0,0),.019,'brass',9,.637)
        b.ball((-.227,0,0),(.018,.038,.033),'wood',n=11,rings=5)
        _spindle(b,(.122,0,0),(.184,0,0),.021,'steel',9,.522)
        b.cyl((.183,0,0),(.273,0,0),.006,'iron',n=6,r2=.002)
        b.rope([(.186+.079*i/26,.006*cos(i*.95),.006*sin(i*.95)) for i in range(27)],
               .0027,'steel',n=4,tint=.644)


def wooden_felloe(b,loc,rot,scale=1.):
    """A replacement segment with mortices waiting for two spokes."""
    with b.transform(loc,rot,scale):
        rows=[]
        for a in np.linspace(-.579,.579,14):
            rows.append([(rad*sin(a),rad*cos(a)-.484,z) for rad,z in
                         ((.443,0),(.443,.051),(.526,.051),(.526,0),(.443,0))])
        _sheet(b,rows,'oak',1.253,(.268,.579),smooth=False,flip=True)
        b.face(rows[0][:-1],'timber',tint=.817)
        b.face(rows[-1][:-1][::-1],'wood',tint=.918)
        for a in (-.293,.293):
            b.box((.454*sin(a),.454*cos(a)-.484,.0513),(.044,.016,.0017),'char',rot=-a,tint=.493)


def wheelwright(scene):
    p=SHOP
    w=LowerWorkshop(893321);b=w.b
    level=scene.floor(*p[:2])-.004
    w.trestle((0,0,0),2.284,.827,.869,finish='wood')
    counter_feet(b,2.284,.827,0.)
    vice(b,-.646,-.309,.868)
    w.hammer((-.241,-.22,.902),-.154,1.03)
    w.tongs((-.875,.032,.889),.141,.898)
    b.box((.362,-.134,.877),(.658,.355,.015),'leather',rot=.049,bevel=.005,tint=.653)
    spoke_brace(b,(.356,-.172,.915),.169)
    wooden_felloe(b,(.068,.222,.869),-.064)
    wooden_felloe(b,(.061,.226,.92),.043)
    for xx in (-.821,-.531):
        _strap_at=(xx,.284,.869)
        with b.transform(_strap_at):
            _turn(b,[(.089,0),(.087,.097),(.077,.097),(.079,.002),(.089,0)],
                  'rust',.647,18,smooth=False)
            _strap(b,.089,.066,.016,'steel',.433,n=18)
    for j in range(16):
        x,y=w.r.uniform(-.965,-.104),w.r.uniform(-.093,.074)
        paring(b,(x,y,.869),w.r.uniform(-2.,1.7),w.r.uniform(.004,.016),tint=w.r.uniform(.91,1.577))
    for j in range(13):
        x=.872+w.r.uniform(-.104,.095);y=w.r.uniform(-.321,-.017)
        b.cyl((x,y,.874),(x+.034,y+.023,.873),.0047,'iron',n=5,r2=.0012)
        b.ball((x,y,.875),(.006,.006,.0038),'rust',6,3)
    # A wheel leans against the front edge. Two chocks keep its tyre still.
    with b.transform((.599,-.536,.509),(0,-.187,-pi/2)):
        w.wheel((0,0,0),.523,1,.192,'oak')
    for s in (-1,1):
        b.box((.602+s*.219,-.628,.022),(.154,.159,.089),'timber',
              rot=(0,-s*.151,.028),bevel=.008,tint=.547)
    b.box((-.224,-.548,.009),(.669,.314,.064),'timber',bevel=.005,tint=.654)
    w.tackle_box((-.227,-.553,.041),(.596,.282,.247),.045)
    w.box_crate((-1.587,.096,-.014),.612,.571,.43,-.096,'wood')
    for i in range(6):
        with b.transform((-1.614+(i%3-1)*.105,.136-.168*(i//3),.016),
                         (.036*i-.057,-.167+.073*i,.15*i)):
            h=.531+.064*i
            b.cyl((0,0,0),(0,0,h-.04),.036,'oak',n=8,r2=.024,tint=.92+.063*i)
            b.box((0,0,h-.041),(.063,.057,.094),'wood',bevel=.009)
            b.box((0,0,h+.021),(.029,.032,.052),'oak',bevel=.004)
    with b.transform((-1.046,.621,.527),(pi/2-.123,0,0)):
        _turn(b,[(.534,-.041),(.534,.042),(.521,.042),(.521,-.041),(.534,-.041)],
              'rust',.884,42,smooth=False)
        for a in np.linspace(0,tau,13)[:-1]:
            _spindle(b,(.528*cos(a),.528*sin(a),.039),(.528*cos(a),.528*sin(a),.048),.0067,'steel',6,.39)
    for x in (-1.346,-.766):
        b.box((x,.661,.049),(.202,.263,.166),'wood',bevel=.012)
        b.box((x,.734,.177),(.055,.049,.302),'timber',bevel=.007)
    w.grinding_wheel((1.668,.066,-.021),-.171)
    w.cask((-.872,-.735,-.02),.317,.194,.26,opened=True,handle=True)
    b.cyl((-.872,-.735,.175),(-.872,-.735,.189),.166,'puddle',n=16)
    b.box((.729,.233,.945),(.321,.292,.151),'wood',bevel=.007,tint=.737)
    w.table_lamp((.729,.233,1.02+.403*.473),.473)
    oil('Repair bench',(*xy(p,.647,.171),FLOOR+level+1.239),26.78,.146,(1.,.457,.203))
    # A short draught glass keeps the second wick clear of wood shavings.
    with b.transform((-1.019,-.184,.869)):
        _turn(b,[(.053,0.),(.067,.018),(.07,.044),(.058,.066),(.027,.081),
                 (.029,.106),(.036,.113)],'brass',.644,16,caps=True)
        _strap(b,.067,.044,.006,'iron',.849,16)
        _spindle(b,(0,0,.105),(0,0,.143),.011,'black',n=10)
        b.ball((.002,0,.167),(.014,.014,.038),'flame',n=8,rings=4,rot=(.031,.067,0.),
               tint=(.722,.533,.237))
        _turn(b,[(.033,.113),(.043,.127),(.046,.171),(.026,.227),(.023,.261),
                 (.024,.282)],'clear',.811,n=18,caps=False)
        _strap(b,.036,.114,.008,'iron',.629,n=16)
    oil('Small wick',(*xy(p,-1.017,-.208),FLOOR+level+1.052),5.47,.065,(1.,.477,.242))
    scene.put('Felloes  ·  补轮与木工台',b,BAZAAR,p,level,tint=.941,size=(4.397,1.886))
    # Tool marks, nails and sawdust cluster on the actual street, not a flat mat.
    b=Batch()
    for j in range(73):
        x=w.r.uniform(-1.689,1.072)
        y=w.r.uniform(-1.081,-.483)
        xx,yy=xy(p,x,y)
        z=scene.floor(xx,yy)
        if j%3:
            paring(b,(xx,yy,z+.001),j*.943,w.r.uniform(.008,.024),w.r.uniform(.91,2.036),w.r.uniform(.63,1.43))
        else:
            b.box((xx,yy,z+.002),(w.r.uniform(.035,.124),.009,.008),'oak',rot=j,tint=w.r.uniform(.654,1.15))
    scene.put('Parings  ·  木刨花',b,MARKS,(0,0,0.),0.)


def flow(b,start,end,radius,n=16):
    """A thin falling jet contracts as it accelerates. The outlet stays level."""
    x,y,z=start;u,v,h=end
    rows=[]
    for j in range(n+1):
        t=j/n
        r=radius*(1+17*t*t)**(-.223)
        cx=x+(u-x)*t
        cy=y+(v-y)*t+.0013*sin(t*14.3)
        cz=z+(h-z)*t*t
        tangent=Vector((u-x,v-y,2*t*(h-z))).normalized()
        normal=tangent.cross(Vector((0,1,0))).normalized()
        ortho=tangent.cross(normal)
        c=Vector((cx,cy,cz))
        rows.append([tuple(c+normal*dx+ortho*dy) for dx,dy,_ in _circle(r,0,9)])
    _sheet(b,rows,'spray',1.,(tau*radius,hypot(u-x,v-y,h-z)))


def ripples(b,x,y,z,scale=1,along=1.):
    """Small broken rings, tangent to the surface, with no below-water discs."""
    with b.transform((x,y,z),0,scale):
        for j,r in enumerate((.031,.058,.103,.169,.219)):
            for k in range(2):
                a=.37*j+pi*k
                rows=[]
                for d,h in ((-.009,-.001),(-.0029,.0031-.0004*j),(0,.0047-.0006*j),(.008,-.001)):
                    rows.append([((r+d)*cos(t),along*(r+d)*sin(t),h*(1+.15*sin(8*t)))
                                 for t in np.linspace(a,a+2.547+.26*sin(j),16)])
                _sheet(b,rows,'spray',.866,(r*2.7,.017),flip=True)
        for j in range(9):
            a=j*2.39
            r=.038+.024*cos(j*1.482)
            b.ball((r*cos(a),r*sin(a),.032+.021*sin(a+.1)),(.0022,.0021,.0041),
                   'spray',n=5,rings=3,rot=(.34,.25,a))


def pump_iron(b):
    """Force pump on a separate supply riser, standing clear of the outfall."""
    with b.transform((-.709,.011,.177)):
        _turn(b,[(.193,0),(.224,.032),(.216,.067),(.162,.082),(.104,.146),(.093,.218),
                 (.097,.657),(.142,.723),(.137,.829),(.115,.879),(.117,1.314),(.127,1.357),
                 (.136,1.401),(.087,1.436)],'copper',.604,24,caps=True)
        for z,r in ((.053,.224),(.247,.105),(.721,.152),(.853,.142),(1.294,.136),(1.397,.139)):
            _strap(b,r,z,.031,'iron',.77,n=20,thickness=.014)
        for j in range(6):
            a=j*tau/6
            x=.176*cos(a);y=.176*sin(a)
            _spindle(b,(x,y,.004),(x,y,.089),.015,'iron',n=6)
            _spindle(b,(x,y,.079),(x,y,.096),.024,'brass',n=6,tint=.539)
            b.beam((.158*cos(a),.158*sin(a),.061),(.087*cos(a),.087*sin(a),.228),
                   .024,.042,'copper',tint=.731)
        _turn(b,[(.068,1.43),(.066,1.483),(.041,1.495)],'iron',.822,n=16,caps=True)
        _spindle(b,(0,0,1.455),(0,0,1.672),.021,'steel',n=12,tint=.473)
        # The lever, pivot pin and short clevis all meet at the same axle.
        for s in (-1,1):
            b.beam((-.081,.041*s,1.275),(-.207,.041*s,1.691),.046,.049,'iron',bevel=.006)
            b.beam((-.207,.041*s,1.691),(-.097,.041*s,1.509),.028,.038,'rust')
            b.beam((0,.028*s,1.664),(.036,.028*s,1.768),.023,.039,'iron',bevel=.004)
        for x,z,r in ((-.206,1.694,.026),(.036,1.763,.017),(.0,1.664,.017)):
            _spindle(b,(x,-.087,z),(x,.087,z),r,'brass',n=9,tint=.641)
            _spindle(b,(x,-.093,z),(x,-.079,z),r*1.34,'steel',n=6,tint=.557)
        b.rope([(.102,0,1.781),(.032,0,1.763),(-.212,0,1.696),(-.367,0,1.653),
                (-.529,0,1.55),(-.646,0,1.332),(-.756,0,1.142)],.026,'iron',n=9)
        b.cyl((-.746,0,1.16),(-.857,0,.927),.034,'oak',n=10,r2=.039,tint=.611)
        b.ball((-.859,0,.917),.047,'brass',n=9,rings=5,tint=.569)
        # Broad smooth neck, turned nut and a drooping lip.
        profile=_rounded([(.069,.763,.078),(.217,.763,.067),(.308,.8,.061),
                          (.404,.804,.055),(.518,.773,.051),(.584,.721,.048),(.606,.654,.039)])
        rows=[]
        for i,(x,z,r) in enumerate(profile):
            a,c=profile[max(0,i-1)],profile[min(i+1,len(profile)-1)]
            pitch=atan2(c[1]-a[1],c[0]-a[0])
            rows.append([(x-v*sin(pitch),u,z+v*cos(pitch)) for u,v,_ in _circle(r,0,18)])
        _sheet(b,rows,'copper',.723)
        _spindle(b,(.176,0,.763),(.222,0,.763),.079,'iron',n=8)
        b.rope(rows[-1],.007,'brass',n=7,tint=.699)
        b.face(rows[-1][:-1],'black')
        # A short residual run from the lip, with the first drops still afloat.
        flow(b,(.603,0,.657),(.638,.0,.338),.0078)
        ripples(b,.639,.0,.348,.61)


def water_carriers(scene):
    """Overflow slab and old trough, served by a buried supply rather than sewage."""
    w=LowerWorkshop(726);b=w.b
    p=PUMP
    z=scene.floor(*p[:2])-.005
    for j in range(7):
        b.box((-.852+.284*j,0,.023),(.282,1.074,.154),'stone',bevel=.018,tint=w.r.uniform(.473,.762))
    b.box((-.71,.011,.134),(.549,.739,.092),'ashlar',bevel=.011,tint=.7)
    pump_iron(b)
    with b.transform((.255,.013,0)):
        b.box((0,0,.184),(1.313,.837,.208),'granite',bevel=.026,tint=.714)
        for s in (-1,1):
            b.box((0,s*.376,.385),(1.314,.114,.433),'granite',bevel=.019,tint=.661)
            b.box((s*.598,0,.387),(.127,.679,.43),'stone',bevel=.02,tint=.744)
            b.box((s*.597,0,.604),(.16,.874,.044),'sandstone',bevel=.013,tint=.677)
            b.box((0,s*.375,.608),(1.047,.142,.04),'sandstone',bevel=.009,tint=.58)
            for k in (-1,1):
                b.box((.513*k,.427*s,.427),(.049,.036,.338),'iron',bevel=.005)
                for h in (.307,.552):
                    _spindle(b,(.513*k,.415*s,h),(.513*k,.454*s,h),.012,'rust',n=6)
        b.box((0,0,.389),(1.113,.681,.272),'puddle')
        b.box((0,0,.298),(1.154,.664,.007),'basalt',tint=.799)
        b.box((.0,-.445,.404),(.251,.037,.186),'copper',bevel=.014,tint=.725)
        imprint(b,0,-.465,.399,.967)
        for s in (-1,1):
            for k in (-1,1):
                _spindle(b,(s*.098,-.454,.406+k*.066),(s*.098,-.47,.406+k*.066),.009,'brass',n=7)
        # A lye paddle across the far side and a folded washing cloth.
        b.box((.319,-.018,.668),(.244,1.039,.051),'wood',rot=(.003,.022,.067),bevel=.006,tint=.529)
        for j in range(11):
            b.box((.319+.006*j,-.302+.052*j,.693),(.206,.013,.016),'timber',rot=.067,bevel=.004)
        w.textiles((.332,.213,.702),.225,.366,.068,'sail',.052,.648)
    # The east curb is a stand for buckets and a hook for the after-hours lamp.
    b.box((1.147,.071,.054),(.434,1.059,.177),'stone',bevel=.013,tint=.619)
    w.cask((1.126,-.183,.14),.389,.199,-.529,True,True)
    b.cyl((1.126,-.183,.326),(1.126,-.183,.492),.177,'puddle',n=18)
    w.pottery((1.13,.217,.143),.399,.153,.531,'jar','pottery',.786,'ceramic')
    b.box((.887,.537,1.141),(.096,.103,2.388),'timber',bevel=.006,tint=.743)
    b.box((.887,.537,.134),(.201,.217,.371),'granite',bevel=.019,tint=.687)
    b.beam((.966,.614,2.183),(-.057,-.445,2.183),.093,.086,'wood',bevel=.007,tint=.646)
    b.beam((.885,.528,1.805),(.461,.086,2.165),.059,.073,'oak',bevel=.005)
    for h in (.324,1.803,2.217):
        b.box((.887,.537,h),(.12,.121,.051),'rust',bevel=.005,tint=.759)
    w.oil_hook(.108,-.276,2.183,.154,.409)
    oil('Water carriers',(*xy(p,.104,-.394),FLOOR+z+1.787),46.1,.172,(1.,.516,.258))
    scene.put('Cistern  ·  活塞水泵与旧石槽',b,SHORE,p,z,tint=.879,size=(3.314,1.298))


def post_shoe(kind):
    b=Batch()
    # Split iron foot bound to the existing post, with four leaded fasteners.
    b.box((0,0,.067),(.246,.239,.041),'rust',bevel=.008,tint=.674)
    for s in (-1,1):
        for t in (-1,1):
            _spindle(b,(.096*s,.095*t,.083),(.096*s,.095*t,.106),.0134,'iron',n=6)
        b.beam((.089*s,0,.074),(.065*s,0,.176),.043,.023,'iron',tint=.722)
    for j,z in enumerate((.158,.672)):
        b.box((0,0,z),(.163,.142,.058 if not j else .031),'iron' if not j else 'rust',
              bevel=.006,tint=.757)
        _spindle(b,(-.097,0,z),(.097,0,z),.013,'brass',n=7,tint=.524)
    # The protective wrapping sits between the upper collar and the knot.
    turns=3 if kind else 2
    knots=[(-.081,-.052),(-.067,-.07),(.063,-.07),(.082,-.056),
           (.082,.051),(.066,.072),(-.065,.072),(-.082,.056)]
    line=[(*knots[j%8],.705+.017*j/8) for j in range(8*turns+1)]
    b.rope(line,.0094,'rope',n=5,tint=.593)
    if kind:
        b.rope([line[-1],(-.108,-.039,.748),(-.087,.021,.747),(-.09,.033,.685),
                (-.108,.047,.596),(-.098,.037,.553)],.0097,'rope',n=5,tint=.517)
    return b


def mooring_point(kind):
    b=Batch()
    b.box((-.293,0,-.111),(.043,.231,.206),'rust',bevel=.009,tint=.712)
    b.box((-.242,0,.047),(.139,.236,.039),'iron',bevel=.005,tint=.743)
    _spindle(b,(-.238,0,-.092),(-.381,0,-.092),.033,'iron')
    _loop(b,(-.346,0,-.193),.117,.094,.014,'iron',(.085,pi/2-.057,0),.682,18,6)
    for s in (-1,1):
        for t in (-1,1):
            _spindle(b,(-.298,.077*s,-.124+.063*t),(-.331,.077*s,-.124+.063*t),.014,'steel',n=6,tint=.321)
    if kind:
        w=LowerWorkshop(873)
        w.b=b
        w.coil((.683,-.324,.004),.291,5,.016)
        # Lay a spare warp over the sill. Its end doubles back through the eye.
        b.rope(_rounded([(.717,-.281,.023),(.403,-.192,.027),(.268,-.125,.078),
                         (.16,-.104,.087),(-.198,-.114,.088),(-.337,-.108,.047),(-.39,-.09,-.17),
                         (-.367,.001,-.274),(-.323,.001,-.301),(-.293,.018,-.284),
                         (-.302,.059,-.233),(-.392,.073,-.228),(-.419,.041,-.282),
                         (-.425,.057,-.41),(-.447,.051,-.457)]),.0165,'rope',n=6,tint=.636)
        for j in range(3):
            b.rope([(-.447,.051,-.452),(-.462,.05+.012*j,-.486),
                    (-.451-.012*j,.033+.025*j,-.507)],.0049,'rope',n=4,tint=.532)
    return b


def courses(kind):
    """Salvaged limestone blocks interrupted by timber rubbing strakes."""
    b=Batch()
    r=Random(1361+kind)
    for i in range(6):
        y=(i-2.5)*1.334
        h=r.uniform(.133,.209)
        for j in range(2):
            # The relief is a pointed veneer fixed to the rough backing below the coping.
            xx=r.uniform(1.968,1.982)
            z=-.264-h*.5 if j==0 else -.264-h-(.442-h)*.5
            b.box((xx,y+.667*j,z),(.103,1.3165,h-.006 if j==0 else .437-h),
                  damp_wall(),rot=(r.uniform(-.003,.003),r.uniform(-.019,.022),r.uniform(-.004,.004)),
                  bevel=.008,tint=r.uniform(.562,1.083))
    if kind!=0:
        length=(2.539,3.638,2.713,1.892)[kind]
        y=(-1.421,1.256,-2.308,.527)[kind]
        b.box((1.9,y,-.358),(.114,length,.143),'wood',rot=(.012,0,.002),bevel=.012,tint=.346)
        for s in (-1,1):
            yy=y+length*.411*s
            b.box((1.826,yy,-.36),(.036,.087,.192),'rust',bevel=.004,tint=.563)
            for dz in (-.047,.047):
                _spindle(b,(1.798,yy,-.36+dz),(1.886,yy,-.36+dz),.014,'iron',n=6)
        for i in range(9):
            y0=y+length*r.uniform(-.418,.233)
            z0=-.361+r.uniform(-.031,.031)
            b.beam((1.841,y0,z0),(1.84,y0+r.uniform(.09,.416),z0+.006),.006,.004,'oak',tint=.361)
    return b


def spout(kind):
    b=Batch()
    # The conduit comes through the lower course. The grating is just beyond
    # the retaining wall, entirely outside the bridge and wheel tracks.
    with b.transform((1.717,0,-.419),(0,-pi/2,0)):
        _turn(b,[(.12,-.329),(.131,-.28),(.129,-.248),(.096,-.209),
                (.095,-.033),(.112,-.019),(.111,.017),(.087,.019),(.086,-.177)],'rust',.718,
               n=21,caps=True)
        _strap(b,.103,-.087,.046,'iron',.721,n=21)
        _strap(b,.109,.016,.013,'iron',.839,n=21)
        b.cyl((0,0,-.196),(0,0,-.118),.087,'black',n=21)
        _strap(b,.164,-.241,.042,'iron',.817,n=18,thickness=.053)
        for i in range(8):
            x=.143*cos(i*pi/4);y=.143*sin(i*pi/4)
            _spindle(b,(x,y,-.235),(x,y,-.205),.014,'steel',6,.511)
    b.box((2.781,0,.009),(.638,.687,.061),'char',bevel=.009,tint=.426)
    for s in (-1,1):
        b.box((2.783,s*.339,.046),(.713,.053,.049),'rust',bevel=.006,tint=.612)
        b.box((2.784+s*.337,0,.043),(.047,.702,.049),'iron',bevel=.006,tint=.71)
    for j in range(7):
        b.box((2.784+(j-3)*.093,0,.041),(.033,.631,.043),'iron',bevel=.006,tint=.611)
    if kind:
        flow(b,(1.734,0,-.486),(1.449,.013,WATER-.014),.0192)
        ripples(b,1.46,.014,WATER,1.21,1.188)
        for j in range(8):
            y=.018*cos(j*.871)
            b.ball((1.671-.029*j,y,-.485-.119*(j/8)**2),(.006,.005,.009),'spray',n=5,rings=3)
    else:
        for x,z in ((1.703,-.506),(1.701,-.517),(1.698,-.539),(1.692,-.581)):
            b.ball((x,0,z),(.0065,.0065,.012),'spray',n=6,rings=4)
        ripples(b,1.692,0,WATER,.513,1.153)
    return b


def arch(w):
    """A shallow segmental relieving arch below each existing stone deck."""
    b=Batch()
    r=Random(823)
    for j in range(15):
        u=(j-7)*.261
        x0,x1=u-.128,u+.128
        mid=.5*(x0+x1)
        tint=r.uniform(.715,1.034)
        y=w/2+.051+(.041 if j==7 else r.uniform(.0,.017))
        pts=[]
        for side in (-1,1):
            for x,t in ((x0,0),(x1,0),(x1,1),(x0,1)):
                z=(.034-.0348*x*x) if t else (-.118-.0912*x*x)
                pts.append((x,y*side,z))
        b.mesh(pts,((0,1,2,3),(4,7,6,5),(0,4,5,1),(3,2,6,7),(0,3,7,4),(1,5,6,2)),
               damp_wall(),tint)
    for side in (-1,1):
        y=side*w*.479
        for j in range(11):
            x=(j-5)*.608
            z=.346-.0348*x*x
            # Inside timber rubbing strips and thin gutter stones.
            with b.transform((x,y,z),(0,.0693*x,0)):
                b.box((0,-side*.204,.162),(.619,.069,.121),'wood',bevel=.007,tint=r.uniform(.418,.653))
                b.box((0,-side*.291,.005),(.615,.198,.073),'granite',bevel=.011,tint=r.uniform(.54,.834))
                if j not in (0,10):
                    _spindle(b,(0,-side*.204,.161),(0,-side*.254,.161),.019,'iron',6,.614)
                if j in (0,3,7,10):
                    for sign in (-1,1):
                        b.box((0,sign*.174,.283),(.093,.036,.558),'iron',bevel=.005,tint=.541)
                        for h in (.124,.449):
                            _spindle(b,(0,sign*.179,h),(0,sign*.204,h),.017,'rust',7,.654)
                    b.box((0,0,.613),(.137,.411,.043),'rust',bevel=.005,tint=.567)
            if j in (0,10):
                with b.transform((x+.19*(1 if j==10 else -1),y,z)):
                    b.box((0,0,.188),(.443,.51,.553),'stone',bevel=.029,tint=.723)
                    b.box((0,0,.454),(.473,.526,.073),'granite',bevel=.019,tint=.784)
                    b.box((0,0,.632),(.321,.379,.346),'sandstone',bevel=.015,tint=.824)
        with b.transform((0,y,.676),pi if side>0 else 0.):
            b.box((0,-.196,0),(.489,.062,.316),'stone',bevel=.025,tint=.764)
            b.box((0,-.228,.0),(.306,.019,.194),'copper',bevel=.012,tint=.939)
            imprint(b,0,-.241,.0,1.198)
            for s in (-1,1):
                for k in (-1,1):
                    _spindle(b,(.118*s,-.23,.07*k),(.118*s,-.244,.07*k),.009,'iron',6)
    return b


def drift(kind):
    """Small clusters collect at the boundary. Leave the channel navigable."""
    w=LowerWorkshop(96131+kind);b=w.b;r=w.r
    for j in range(4+kind):
        x=r.uniform(-.132,.107)
        y=r.uniform(-.328,.281)
        if j%4==1:
            length=r.uniform(.063,.158)
            with b.transform((x,y,.001),r.uniform(-pi,pi)):
                b.cyl((-.037,0,0),(length,0,.001),.0041,'bark',5,r2=.0021)
                b.cyl((.028,0,0),(.073,-.033,.004),.0027,'reed',5,r2=.0017)
        else:
            w.leaf((x,y,-.0011),r.uniform(.049,.143),r.uniform(.026,.057),
                   r.uniform(-pi,pi),r.uniform(.433,.912),r.uniform(.0001,.0048),
                   mat=r.choice(('reed','straw','leaf','sack')))
    return b


def lower_channel(scene):
    R=Random(7831)
    # Reconstruct only the surveyed coordinates of the existing post-centres.
    # Their original individual offsets vary by up to 19 mm.
    rng=Random(38)
    for side in (-1,1):
        a=0. if side>0 else pi
        for i in range(437):
            y=CY+(i-218)*1.334
            x=CHANNEL+side*(WIDTH/2+.129)+rng.uniform(-.018,.019)
            rng.uniform(.533,1.071)
            rng.uniform(.571,.967)
            if not (-165.<y<-23.) or i%3!=1 or min(abs(y-q) for q in SPANS)<3.55:continue
            k=(i//3+side)%2
            scene.put('Post wrappings '+str(k),lambda:post_shoe(k),SHORE,(x,y,a),0.,tint=R.uniform(.719,1.047))
            if (i//3+side)%3==1 and abs(y+121.39)>6.:
                k=int((i//3)%4==0)
                scene.put('Ring bolt '+str(k),lambda:mooring_point(k),SHORE,(x,y,a),0.,tint=R.uniform(.72,.975))
        for j in range(-8,10):
            y=CY+(j*6+2.5)*1.334
            k=R.randrange(4)
            scene.put('Drip course '+str(k),lambda:courses(k),SHORE,(CHANNEL,y,a),0.,tint=R.uniform(.699,1.024))
        for y in (-153.34,-137.13,-108.735,-80.622,-69.442,-62.558,-60.58,-44.726):
            k=R.randrange(4)
            x=CHANNEL+side*R.uniform(1.129,1.69)
            scene.put('Reed litter '+str(k),lambda:drift(k),SHORE,(x,y+R.uniform(-1.,1.),R.uniform(-.463,.498)),
                      WATER,R.uniform(.846,1.133),R.uniform(.781,1.086))
    inspection_lights(scene)
    for i,y in enumerate(SPANS):
        w=5.351 if y==-95 else 4.619
        scene.put('Drain vault '+str(w),lambda:arch(w),SHORE,(CHANNEL,y,0.),0.,tint=R.uniform(.785,1.028))
    for s,y,k in ((-1,-63.786,1),(1,-79.59,0),(1,-112.257,1),(-1,-133.981,0),(-1,-41.118,0)):
        scene.put('Outfall '+str(k),lambda:spout(k),SHORE,(CHANNEL,y,pi if s<0 else 0.),0.)


def inspection_lights(scene):
    w=LowerWorkshop(2083);b=w.b
    # The short lantern boom is fixed behind an existing guard post.
    b.box((-.172,0,.736),(.092,.094,1.414),'timber',bevel=.007,tint=.719)
    b.box((-.167,0,.146),(.154,.151,.246),'iron',bevel=.007,tint=.682)
    b.beam((-.246,-.119,1.394),(.557,.741,1.372),.066,.072,'wood',bevel=.005,tint=.621)
    b.beam((-.166,0,1.021),(.129,.275,1.381),.043,.058,'oak',bevel=.005)
    for z in (.155,.587,.928,1.403):
        b.box((-.172,0,z),(.109,.109,.042),'rust',bevel=.004,tint=.681)
        if z<.81:
            b.box((-.092,0,z),(.266,.073,.032),'iron',bevel=.003,tint=.739)
    w.oil_hook(.483,.658,1.389,.174,.341)
    for j,y,angle in ((0,-65.318,0.),(1,-109.34,pi)):
        p=(CHANNEL+(-1 if not j else 1)*(WIDTH/2+.129),y,angle)
        scene.put('Outfall lantern  ·  检修灯',b,SHORE,p,0.,tint=.827)
        oil('Outfall',(*xy(p,.496,.658),FLOOR+1.028),13.76,.135,(1.,.496,.232))


def clear_thresholds(scene):
    """Retain each existing delivery, moving only those across a measured door."""
    from tenements import MARKET
    col=bpy.data.collections.get(MARKET)
    if col is None:return
    stock={};bounds={};placed=[];tables={}
    for i,h in enumerate(scene.plan['lots'],1):
        if h['l']<=0:continue
        x,y=offset(h,-h['w']/2+.895,-.893)
        stock[(round(x,3),round(y,3))]=h
        if h['k']=='shop':
            x,y=offset(h,.176*h['w'],-.865)
            tables[(round(x,3),round(y,3))]=(i,h)
    fixed=[];changes=[]
    targets=union_all(scene.doors)
    for ob in col.objects:
        key=ob.name.split('  •')[0].lower()
        if key not in ('table','barrels','crates','jars','baskets','firewood','cart','baker','cloth','fish','fruit'):continue
        m=ob.data
        if m not in bounds:
            v=np.empty((len(m.vertices),3),np.float32)
            m.vertices.foreach_get('co',v.ravel())
            lo=v.min(axis=0)
            # Pick a point per 12 cm footprint cell from actual bottom vertices.
            low=v[v[:,2]<lo[2]+.012]
            first=np.unique(np.round(low[:,:2]*8),axis=0,return_index=True)[1]
            bounds[m]=(lo,v.max(axis=0),low[first])
        lo,hi,feet=bounds[m]
        x,y=map(float,ob.location[:2])
        origin=(x,y,float(ob.rotation_euler.z))
        shape=Polygon([xy(origin,float(i*ob.scale.x),float(j*ob.scale.y)) for i,j in
                       ((lo[0],lo[1]),(hi[0],lo[1]),(hi[0],hi[1]),(lo[0],hi[1]))])
        point=(round(x,3),round(y,3))
        # One short lane at the back is barely two metres between houses.
        # The sales table belongs behind its hatch, against the shop floor.
        if key=='table' and point in tables and targets.intersection(shape).area>.01:
            i,h=tables[point]
            facade=bpy.data.objects.get(f'Lower ward  •  Tenement {i:03d}')
            scale=facade.scale.z if facade else 1.
            ob.location=(*offset(h,.152*h['w'],.962),FLOOR+.004+.119*scale)
            continue
        placed.append(ob)
        h=stock.get(point)
        if h is None and key not in ('table','cart','baker','cloth','fish','fruit'):
            h=next((val for (u,v),val in stock.items() if abs(x-u)+abs(y-v)<.003),None)
        if h is not None and targets.intersection(shape).area>.002:
            changes.append((ob,h,shape))
        else:fixed.append(('Existing '+key,shape))
    scene.used.extend(fixed)
    from shapely.affinity import translate
    for ob,h,shape in changes:
        w=h['w']
        x,y=ob.location[:2]
        # Keep the cart bay open through its full swing. The serving table is
        # already in place at a shop, so its side stock goes to the far jamb.
        options=[(.407*w,-.863),(.347*w,-.971),(.39*w,-1.958),(.458*w,-1.786),
                 (.139*w,-.782),(.0,-.804),(-.441*w,-.814),(.327*w,-2.169)]
        options.extend((width*w,v) for v in (-1.18,-2.39,-2.621,-2.99)
                       for width in (.472,.365,-.453,-.342,.294,.175,-.036,-.219,.539))
        # In the tight back lane a small delivery can tuck around the corner
        # of the adjacent yard, or in the sheltered recess by a jamb.
        options.extend((width*w,v) for v in (-.673,-.724,-.683)
                       for width in (.29,-.26,.094,-.137,.21,-.334,.031,-.045,.433))
        options.extend((side*(.5*w+ext),v) for side in (1,-1) for ext in (1.12,1.536,2.166,2.852)
                       for v in (.13,1.117,1.922,-.385))
        for u,v in options:
            xx,yy=offset(h,u,v)
            test=translate(shape,xx-x,yy-y)
            keep=test.buffer(.089)
            if scene.reserved.intersects(keep) or any(keep.intersects(q) for _,q in scene.used):continue
            ob.location.x,ob.location.y=xx,yy
            scene.used.append(('Clear doorway',test))
            break
        else:
            scene.used.append(('Existing stock',shape))
            print('Remaining threshold',h['s'],ob.name,flush=True)
    for ob in placed:
        fs=bounds[ob.data][2]
        p=(*ob.location[:2],ob.rotation_euler.z)
        lev=[scene.floor(*xy(p,float(q[0])*ob.scale.x,float(q[1])*ob.scale.y))-
             float(q[2])*ob.scale.z for q in fs]
        # A few mm of bearing accommodates uneven setts. An entire stall can
        # otherwise sit clear of the lower side of a lane by a visible gap.
        ob.location.z=FLOOR+float(np.percentile(lev,12.))-.0021
    print('Under-city deliveries moved',len([q for k,q in scene.used if k=='Clear doorway']),flush=True)


def landing_mat(b,w,d,level=.107,material='wood'):
    """Rough crib and matching planks keep offcuts clear of the damp street."""
    for i in (-1,1):
        b.box((i*.357*w,0,(level-.088)*.5),(.093,d-.034,level+.016),'timber',bevel=.005,tint=.681)
    n=max(3,round(d/.149))
    for j in range(n):
        y=d*((j+.5)/n-.5)
        b.box((0,y,level-.023),(w,d/n-.007,.046),material,bevel=.004,tint=.74+.077*sin(j*2.7))
        for i in (-1,1):
            _spindle(b,(i*.357*w,y,level-.005),(i*.357*w,y,level+.002),.0066,'rust',6,.624)


def merchant_stock(k):
    """Several lots share these sets of lidded cases, sacks and earthenware."""
    w=LowerWorkshop(9449+k);b=w.b
    level=.105
    if k==0:
        landing_mat(b,1.783,.982,level)
        w.box_crate((-.383,.036,level),.891,.703,.636,-.031,'wood',True)
        w.box_crate((-.277,.031,level+.655),.661,.547,.532,.052,'oak',True)
        w.coil((-.295,.045,level+1.207),.238,4,.016)
        w.sack((.384,-.147,level),.764,.279,.423,stripe='red',tint=.731)
        w.sack((.61,.239,level),.644,.204,.084,tint=.719)
        w.sack((.181,.287,level),.693,.184,-.113,tint=.661)
        imprint(b,-.607,-.316,level+.361,.9)
        tag(b,-.177,-.256,level+1.001,4,1.2)
    elif k==1:
        landing_mat(b,1.582,.971,level)
        w.cask((-.395,.091,level),1.042,.374,.113,wood='timber')
        w.cask((.294,-.151,level),.747,.286,-.265)
        w.pottery((.528,.251,level),.507,.174,.432,'jar','pottery',.741)
        w.pottery((.067,.264,level),.493,.136,.218,'jug','ceramic',.586)
        w.coil((-.422,.095,level+1.004),.242,4,.017)
        w.pottery((.291,-.136,level+.707),.237,.098,.375,'jug','pottery',.76,'ceramic')
    elif k==2:
        landing_mat(b,1.297,1.115,level)
        w.canvas_rations((0,0,level),.013,mat='green')
        tag(b,.298,-.493,level+.593,4,.811)
    elif k==3:
        landing_mat(b,1.421,.901,level)
        w.box_crate((-.264,.054,level),.717,.613,.491,-.029,'wood',True)
        for i,mat in enumerate(('canvas','green','blue','red','canvas')):
            w.textiles((-.243,.048,level+.508+i*.099),.627,.524,.099,mat,.011+.026*i,.566+.081*sin(i))
        w.willow((.395,-.036,level),.307,.393,.294,tint=.723)
        for j,mat in enumerate(('sail','blue','canvas','green','red')):
            a=tau*j/5
            w.bolt((.392+.125*cos(a),-.028+.126*sin(a),level+.018),.687+.099*j,.072,mat,
                   (-.126*sin(a),.121*cos(a),-.023),tint=.653)
    elif k==4:
        landing_mat(b,1.37,.882,level)
        w.willow((-.31,-.081,level),.298,.336,-.157,tint=.849)
        for i in range(15):
            radius=.206*sqrt(i/15)
            x=-.311+radius*cos(i*2.38);y=-.076+radius*sin(i*2.38)
            if i<4:w.apple((x,y,level+.304),.059,'turnip',True)
            else:w.apple((x,y,level+.25),.057,'apple',True)
        b.cyl((-.31,-.081,level+.184),(-.31,-.081,level+.219),.229,'straw',n=16,tint=.553)
        w.sack((.304,-.116,level),.56,.247,-.34,opened=True,stripe='blue',tint=.792)
        w.pottery((.47,.261,level),.388,.129,.131,'jug','pottery',.677)
        w.pottery((.056,.235,level),.224,.108,.473,'jar','ceramic',.519)
    elif k==5:
        landing_mat(b,1.482,.836,level)
        w.box_crate((.277,.014,level),.755,.571,.563,.021,'wood',True)
        w.tackle_box((.265,.031,level+.58),(.665,.417,.317),-.117,'paint')
        w.cable_reel((-.389,-.067,level+.012),.251,.47,.171)
        w.coil((-.417,-.047,level+.501),.163,4,.012)
        w.hammer((.197,-.028,level+.933),.117,.772)
        w.tongs((.207,.103,level+.917),-.144,.625)
    elif k==6:
        landing_mat(b,1.288,.839,level)
        w.cask((-.287,.039,level),.521,.261,-.158,True,True)
        b.cyl((-.287,.039,level+.322),(-.287,.039,level+.419),.229,'puddle',n=16)
        w.pottery((.219,.046,level),.538,.181,.194,'jar','pottery',.86,'paint')
        w.pottery((.477,-.194,level),.308,.103,.432,'jug','ceramic',.763)
        w.pottery((.104,-.254,level),.124,.144,.0,'bowl','pottery',.578)
    elif k==7:
        landing_mat(b,1.531,.85,level)
        for s in (-1,1):
            w.box_crate((s*.367,.021,level),.659,.631,.477,.027*s,'wood',True)
        w.box_crate((.043,.022,level+.493),.906,.642,.431,.052,'oak',True)
        w.box_crate((.103,.051,level+.942),.653,.564,.349,-.109,'wood')
        w.bolt((.013,.103,level+.979),.568,.088,'green',(.123,-.138,.141),.723)
        w.bolt((.204,.082,level+.979),.739,.082,'sack',(.048,.106,.041),.674)
        imprint(b,.229,-.318,level+.705,.847)
    return b


CRIBS=((1.783,.982),(1.582,.971),(1.297,1.115),(1.421,.901),
       (1.37,.882),(1.482,.836),(1.288,.839),(1.531,.85))


def supply(scene,k,p,scale=1.,tone=.823,margin=.109):
    size=tuple(d*scale+.07 for d in CRIBS[k])
    if not scene.valid(p,size,margin):return False
    scene.put('Consignment '+str(k),lambda:merchant_stock(k),PROVISIONS,p,scene.floor(*p[:2])-.004,
              scale=scale,tint=tone,size=size)
    return True


def offcut(b,width,length,cloth,seed,repair=True):
    """A slit, mended drop cloth suspended by two pegged corners."""
    def point(u,t):
        x=(u-.5)*width*(1-.019*t)+.037*t*t*sin(11*u+seed)
        y=(.029*sin(16*u+seed+.9*t)+.014*sin(38*u-t)+.08*sin(t*1.73+seed))*(.17+.83*t)
        z=-length*t+.016*sin(u*11+2*seed)*t-.012*sin(8*u)*t**3-.029*sin(u*pi)
        z+=.086*t**7*exp(-((u-.391)/.059)**2)
        return x,y,z
    rows=[[point(i/26,j/11) for i in range(27)] for j in range(12)]
    _sheet(b,rows,cloth,.577+.08*sin(seed),(width,length),flip=True)
    b.rope(rows[-1],.0038,'rope',n=4,tint=.638)
    for j in (2,6,9,10,12,20,24):
        x,y,z=rows[-1][j]
        b.rope([(x,y,z),(x+.003,y,z-.013),(x-.004,y+.006,z-.026-.012*sin(j*seed))],.0017,'sack',n=4,tint=.632)
    for s in (-1,1):
        b.box((s*(width*.5-.024),-.017,-.006),(.021,.051,.085),'oak',rot=(.078,.163*s,0),bevel=.003)
    if repair:
        patch=[]
        for j in range(6):
            line=[]
            for i in range(6):
                x,y,z=point(.529+.293*i/5,.492+.25*j/5+.02*i/5)
                line.append((x,y-.0034,z))
            patch.append(line)
        _sheet(b,patch,'sack' if cloth=='canvas' else 'sail',.494,(.28*width,length*.249),flip=True)
        for edge in (patch[0],patch[-1],[row[0] for row in patch],[row[-1] for row in patch]):
            for x,y,z in edge:
                b.cyl((x-.0038,y-.002,z-.005),(x+.0038,y-.002,z+.005),.00168,'rope',4,tint=.641)


def shop_lintel(scene,h,i,spec):
    """Tie display goods to the measured timber frame of the sales hatch."""
    w=LowerWorkshop(4427+i);b=w.b
    u=h['w']*.152;span=h['w']*.564
    # The original house mesh is slightly out of plumb. Leave the ends of
    # both iron brackets deep enough in the timber to meet the lintel.
    for s in (-1,1):
        x=s*(span*.5-.046)
        b.beam((x,.045,2.414),(x,-.815,2.138),.036,.044,'iron',bevel=.004)
        b.beam((x,-.035,1.983),(x,-.782,2.15),.034,.028,'rust',bevel=.003)
        b.box((x,-.121,2.202),(.074,.027,.472),'iron',bevel=.004)
        for z in (2.023,2.412):
            _spindle(b,(x,-.08,z),(x,-.154,z),.014,'brass',n=7,tint=.471)
    _spindle(b,(-span*.5,-.788,2.152),(span*.5,-.788,2.152),.023,'oak',n=8,tint=.71)
    x_lamp=span*.181
    w.oil_hook(x_lamp,-.789,2.159,.079,.285)
    if spec.shop_type=='bread':
        for j in range(4):
            x=span*(-.389+.099*j)
            b.rope([(x,-.788,2.171),(x,-.787,1.973-.048*(j%2)),(x,-.795,1.927-.048*(j%2)),
                    (x,-.834,1.922-.048*(j%2)),(x,-.845,1.962-.048*(j%2))],.004,'iron',n=5)
            w.pretzel((x,-.812,1.893-.048*(j%2)),.813+.041*j,(pi/2,0,-.186+.17*j))
        for j in range(2):
            x=span*(.334+.074*j)
            w.bunch((x,-.791,2.143),.386+.048*j,.061,.376*j,herb='reed')
    else:
        for j in range(3):
            width=span*(.124 if j==0 else .117)
            with b.transform((span*(-.39+.146*j),-.79,2.147)):
                offcut(b,width,.53+.163*cos(j*2.39),('blue','sail','green')[j],i+j,repair=j==1)
        with b.transform((span*.356,-.79,2.146)):
            offcut(b,.421,.688,'canvas',i+3)
    obj=bpy.data.objects.get(f'Lower ward  •  Tenement {i:03d}')
    scale=float(obj.scale.z) if obj is not None else 1.
    p=(*offset(h,u,0),h['a'])
    scene.put('Counter rail '+str(i),b,PROVISIONS,p,.004,(1.,1.,scale),tint=.866)
    oil('Serving hatch',(*xy(p,x_lamp,-.891),FLOOR+.004+1.897*scale),22.16,.149,(1.,.501,.228))
    # The existing House.stall lantern has emissive glass, but no local
    # source. Pick it up through the open hatch behind the traders' goods.
    oil('Behind the counter',(*xy(p,span*.209,1.326),FLOOR+.004+2.196*scale),
        18.37,.175,(1.,.448,.173))


def menders(k):
    w=LowerWorkshop(546+k);b=w.b
    if k==0:
        # A low bench fits between the cart doorway and the corner of a workshop.
        w.trestle((0,0,0),1.942,.611,.692,finish='timber')
        counter_feet(b,1.942,.611,0.)
        w.tackle_box((-.344,.061,.692),(.694,.377,.246),-.039,'shutter')
        w.hammer((-.521,-.012,.975),.11,.734)
        w.cog((.347,-.06,.715),.171,.523,6,'iron')
        w.cog((.707,.071,.711),.115,-.518,5,'brass')
        w.tongs((.262,.188,.711),-.029,.742)
        w.shoe((.73,-.16,.7),-.14,.985)
        w.box_crate((-.39,-.239,-.008),.472,.372,.387,.038,'wood',True)
        w.sack((.314,-.221,-.014),.394,.171,.12,tint=.719)
        w.cable_reel((-.068,.115,-.009),.139,.342,.34)
    elif k==1:
        # Tavern board with unwashed stoneware on the low shelf.
        w.trestle((0,0,0),1.894,.596,.764,finish='oak')
        counter_feet(b,1.894,.596,0.)
        w.table_linen((.293,.0,.765),.677,.602,.314,'sack','red')
        w.pottery((-.662,.086,.764),.354,.153,.446,'jug','pottery',.686,'sage',True)
        w.pottery((-.142,.078,.765),.236,.082,.467,'jug','ceramic',.781)
        w.pottery((.414,.051,.772),.077,.144,.0,'plate','pottery',.884)
        w.bread((.41,.067,.798),.218,.146,.09,-.313,2,tint=.756)
        for j,(x,y) in enumerate(((.75,-.092),(.131,-.113),(-.46,-.147))):
            w.cup((x,y,.773 if j==1 else .765),.121+j*.47,.124,.064,
                  'pottery' if j%2==0 else 'ceramic',j!=1)
        w.willow((-.213,-.197,-.013),.231,.223,.146,tint=.797,compact=True)
        w.pottery((.334,-.277,-.016),.389,.132,.188,'jug','pottery',.716)
    else:
        # Small drying frame, one clean corner left exposed to the air.
        b.box((0,0,.023),(1.247,.478,.137),'wood',bevel=.008,tint=.521)
        for side in (-1,1):
            b.box((.532*side,.014,.812),(.061,.077,1.48),'wood',bevel=.005,tint=.863)
            b.beam((.528*side,.0,.39),(.217*side,.0,.084),.045,.049,'oak')
        _spindle(b,(-.604,.01,1.459),(.603,.01,1.459),.024,'wood',n=9)
        for j in (-1,1):
            with b.transform((j*.247,.008,1.462)):
                offcut(b,.456,.829+.151*j,'sack' if j<0 else 'blue',j+39)
        w.willow((-.153,.006,.094),.222,.167,.144,tint=.632,compact=True)
    return b


def shopfronts(scene):
    # Set each fitting from the actual architectural survey. No door width is
    # inferred from the frontage; each workshop and dwelling has its own jambs.
    for i,h in enumerate(scene.plan['lots'],1):
        if h['l']<1 or not(170.<h['x']<317 and -176.<h['y']<-36.):continue
        kind=h['k']
        if kind=='shop':
            spec=House(h['s'],h['w'],h['d'],h['f'],kind,h['l'])
            shop_lintel(scene,h,i,spec)
        elif kind in ('workshop','inn'):
            k=0 if kind=='workshop' else 1
            where=(1.093,1.291,1.557,1.837) if k==0 else (-.797,2.179,-2.169,-1.011)
            for q in where:
                if abs(q)+1.061>h['w']*.50:continue
                p=(*offset(h,q,-.867),h['a'])
                if not scene.valid(p,(2.002,.923)):continue
                scene.put('Street trestle '+str(k),lambda:menders(k),PROVISIONS,p,size=(2.002,.923),tint=.835)
                break
        else:
            placements=(0.,.87,-.882,1.97,-1.94)
            for j in placements:
                if abs(j)+.87>h['w']*.5:continue
                p=(*offset(h,j,-.853),h['a'])
                if i%3==1 and scene.valid(p,(1.31,.58)):
                    scene.put('Drying rail',lambda:menders(2),PROVISIONS,p,size=(1.31,.58),tint=.74)
                    break
                if supply(scene,(6,4,3,1)[i%4],p,.827,.779):break


def depot():
    """An open shed for sorting goods, with one side of the tarpaulin unrolled."""
    w=LowerWorkshop(9419);b=w.b
    landing_mat(b,3.144,1.548,.122)
    # Low shipping rack with one tied-down sail over spare cloth.
    for s in (-1,1):
        for t in (-1,1):
            x=s*1.461;y=t*.664
            z=2.217+.192*t
            b.box((x,y,z*.5),(.089,.091,z+.059),'wood',bevel=.006,tint=.722)
            b.box((x,y,.216),(.117,.119,.165),'iron',bevel=.006,tint=.684)
            b.beam((x,y,z-.433),(x-.457*s,y,z-.058),.076,.061,'timber',bevel=.005)
            b.beam((x,y,z-.456),(x,y-.374*t,z-.044-.107*t),.059,.063,'wood',bevel=.005)
            for j in range(3):
                _loop(b,(x,y,z-.039+j*.016),.087,.073,.008,'rope',(.03,.02,.04),.643,10,5)
        b.box((0,s*.664,2.178+.192*s),(3.174,.077,.086),'timber',bevel=.007)
        b.beam((1.461*s,-.808,1.996),(1.461*s,.791,2.456),.091,.062,'wood',bevel=.004)
        b.box((0,.718,.874+.534*s),(2.952,.048,.112),'plank',bevel=.005,tint=.617)
    for i in range(8):
        b.box((0,.731,.217+i*.145),(2.913,.032,.138),'plank',bevel=.004,tint=.368+.041*(i%3))
    def canopy_point(u,v):
        x=(u-.5)*3.322
        y=(v-.5)*1.838
        fall=.034*(1.-cos(pi*(v+.022)*2.))
        z=2.279+.289*y-.129*sin(pi*u)*sin(pi*v)+.013*sin(u*49-2*v)+.009*sin(31*u+2*v)
        return x,y,z-fall
    for i in range(6):
        rows=[[canopy_point((i+k/9)/6,j/11) for k in range(10)] for j in range(12)]
        _sheet(b,rows,'sack' if i==1 else 'canvas',.637 if i%2 else .524,(.553,1.98))
        b.rope([q[0] for q in rows],.006,'rope',n=4,tint=.427)
    _spindle(b,(-1.699,-.927,2.01),(1.693,-.927,2.01),.067,'sack',n=12,tint=.535)
    for x in (-1.218,-.39,.566,1.38):
        _loop(b,(x,-.925,2.012),.071,.07,.008,'rope',(0,pi/2,.041),.571,14,5)
    with b.transform((-1.459,-.179,2.165),(.0,-.277,pi/2)):
        offcut(b,.87,1.208,'green',572)
    w.box_crate((.836,.119,.121),.881,.813,.62,-.085,'wood',True)
    w.box_crate((.773,.104,.759),.776,.687,.539,.021,'oak',True)
    w.sack((.299,-.414,.121),.692,.231,-.147,tint=.833,stripe='blue')
    w.sack((-.141,-.409,.121),.624,.213,.653,tint=.723,stripe='red')
    w.cask((-.976,.133,.123),1.052,.358,.38,wood='oak')
    w.cask((-.313,.198,.121),.763,.28,-.13)
    w.cable_reel((-.976,.109,1.146),.207,.312,-.206)
    w.coil((-.327,.206,.846),.196,4,.011)
    w.textiles((.786,.114,1.315),.674,.565,.143,'sail',.02,.521)
    w.textiles((.821,.121,1.458),.661,.557,.136,'blue',-.054,.714)
    for j in (0,1):
        x=.519+j*.483
        _spindle(b,(x,-.313,.501),(x,-.298,.506),.009,'iron',6)
        tag(b,x,-.316,.5,4+j)
    w.oil_hook(-.461,-.672,1.994,.138,.351)
    return b


def warehousing(scene):
    """Leave through lanes between the peddlers and the bridge shoulders."""
    scene.reserved=union_all([scene.reserved,
        box(164.,-97.472,319.,-92.331),box(234.37,-180.,239.182,-39.),
        box(265.238,-155.,268.582,-41.),box(274.29,-158.,278.181,-80.41),
        box(274.29,-74.686,278.181,-37.29),
        LineString(((248.,-97.56),(253.326,-97.011),(262.73,-96.36))).buffer(1.89),
        LineString(((234.976,-109.42),(236.357,-117.563))).buffer(1.68)])
    for p,n in [((282.351,-100.594,pi-.138),1.),((262.93,-77.84,1.153),.96),
                ((259.66,-105.243,.793),.919),((281.423,-83.26,-1.51),.933)]:
        size=(3.462*n,1.932*n)
        if not scene.valid(p,size,.21):continue
        z=scene.floor(*p[:2])-.006
        scene.put('Ration shed  ·  帆布货栈',depot,PROVISIONS,p,z,n,.83,size)
        oil('Depot',(*xy(p,-.461*n,-.751*n),FLOOR+z+1.67*n),28.34,.154)

    # Front/back rows are intentionally short. Long aisles would hide the
    # doors of the merchants on either side of the large east-west road.
    pockets=[
      (285.381,-101.46,3.013,(5,1,0)),(287.681,-89.721,-.117,(2,7,1)),
      (292.748,-100.664,3.074,(0,2,4)),(303.21,-100.671,3.181,(2,7)),
      (294.791,-89.379,-.143,(4,3)),(303.487,-89.491,.072,(1,7,5)),
      (308.36,-89.517,.038,(5,2)),(281.136,-88.223,-1.297,(3,0,1)),
      (280.682,-104.347,-1.416,(5,2,7)),(281.879,-77.138,-1.184,(0,2,6)),
      (279.427,-70.061,-1.514,(3,2)),(282.987,-116.994,-1.901,(1,3,2)),
      (263.142,-73.696,1.334,(1,0,4)),(263.976,-81.688,1.509,(0,3,4)),
      (263.964,-88.721,1.414,(5,2)),(263.897,-101.119,1.531,(1,7,0)),
      (263.497,-116.513,1.261,(2,7,4)),(263.58,-124.611,1.545,(1,5,0)),
      (258.137,-107.604,.586,(6,0,2)),(254.351,-110.943,.821,(2,4)),
      (253.437,-105.347,.948,(6,)),(248.99,-110.98,-.745,(6,4)),
      (244.891,-112.451,-.612,(2,3)),(247.567,-118.989,.878,(1,7,5)),
      (251.367,-82.128,-2.121,(3,7)),(255.839,-83.181,2.007,(4,7,6)),
      (249.481,-77.991,-2.563,(2,3)),(240.347,-75.613,-2.719,(4,6)),
      (225.371,-78.867,-2.587,(1,2)),(221.134,-81.343,-1.707,(7,3,6)),
      (225.964,-114.343,.128,(3,0)),(219.836,-109.132,.389,(4,2,3)),
      (216.356,-103.014,2.656,(1,5,2)),(211.737,-100.937,3.143,(6,1)),
      (205.159,-100.419,2.892,(4,6)),(198.113,-100.761,3.321,(2,1)),
      (190.729,-100.713,3.256,(3,7)),(190.318,-89.621,-.154,(4,6)),
      (197.615,-90.082,.136,(3,4)),(212.916,-87.927,.573,(2,4)),
      (231.921,-125.197,1.616,(4,6)),(241.613,-125.794,-1.423,(2,7)),
      (229.744,-117.748,1.846,(0,5)),(242.216,-113.89,-.914,(4,1)),
      (231.493,-68.873,1.338,(5,1)),(241.121,-68.217,-1.695,(7,2)),
      (231.798,-59.444,1.491,(5,3)),(241.666,-59.785,-1.501,(1,6)),
      (231.414,-50.533,1.479,(2,6)),(241.851,-49.816,-1.445,(1,0)),
    ]
    R=Random(4557)
    for x,y,a,goods in pockets:
        origin=(x,y,a)
        for ix,k in enumerate(goods):
            n=R.uniform(.781,.981)
            tone=R.uniform(.629,.931)
            offset0=(0.,1.748,-1.648)[ix]
            for u,v in ((offset0,0.),(offset0+.217,-.275),(offset0-.212,.477)):
                p=(*xy(origin,u,v+R.uniform(-.198,.198)),a+R.uniform(-.219,.223))
                if supply(scene,k,p,n,tone,.13):break


def street_drain(k):
    """An iron basket seated in a bed of salvaged sandstone."""
    b=Batch()
    w,d=(.536,.274) if k else (.742,.369)
    R=Random(878+k)
    b.box((0,0,-.046),(w+.117,d+.107,.097),'black',tint=.273)
    n=10 if k else 13
    for i in range(n):
        x=(i-(n-1)/2)*w/n
        b.box((x,0,.017),(.019,d+.016,.033),'iron',bevel=.003,tint=R.uniform(.48,.87))
        for s in (-1,1):
            b.cyl((x,d*.424*s,.032),(x,d*.424*s,.036),.0062,'rust',n=6,tint=.698)
    for s in (-1,1):
        for x in (-w*.431,0.,w*.431):
            b.box((x,s*(d*.5+.084),-.049),(w*.423,.108,.164),
                  'stone',rot=.017*R.uniform(-1.,1.),bevel=.008,tint=R.uniform(.451,.613))
        b.box((s*(w*.5+.092),0,-.049),(.127,d+.062,.161),'granite',bevel=.008,tint=.572)
        b.box((0,s*(.5*d+.017),.012),(w+.083,.039,.051),'rust',bevel=.004,tint=.679)
        b.box((s*(w*.5+.017),0,.013),(.04,d,.049),'iron',bevel=.004,tint=.581)
        b.box((0,s*(d*.421),.009),(w,.019,.016),'iron',tint=.49)
        for j in (-1,1):
            y=j*(d*.5+.013)
            _spindle(b,(s*(w*.5+.013),y,.033),(s*(w*.5+.013),y,.044),.012,'steel',6,.413)
    for j in range(9):
        x=R.uniform(-.5,.5)*w;y=R.uniform(-.43,.46)*d
        b.ball((x,y,.006),(.011,.038,.016),'mud',n=5,rings=3,rot=R.uniform(-1.,1.),tint=.441)
    return b


def edge_water(b,floor,ring,level):
    # Horizontal water, then a narrow meniscus that disappears into the
    # joints. Even the rim over a deep wheel groove returns below the setts.
    x=sum(q[0] for q in ring)/len(ring)
    y=sum(q[1] for q in ring)/len(ring)
    inner=[(*p,level) for p in ring]
    outer=[]
    for u,v in ring:
        s=.032/max(.09,hypot(u-x,v-y))
        xx=u+(u-x)*s;yy=v+(v-y)*s
        outer.append((xx,yy,min(level-.0024,floor(xx,yy)-.012)))
    n=len(inner)
    b.mesh(inner+outer,[(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)],'puddle')


def soakage(scene):
    """Set existing water levels to this year's ruts. Preserve their plan."""
    b=Batch()
    col=bpy.data.collections.get(GROUND)
    for ob in col.objects if col else ():
        if not ob.name.startswith('Drips  •  Puddles'):continue
        if ob.data.users>1:ob.data=ob.data.copy()
        m=ob.data
        xyz=np.empty((len(m.vertices),3),np.float32)
        m.vertices.foreach_get('co',xyz.ravel())
        step=ob.location.z-FLOOR
        for face in m.polygons:
            ids=list(face.vertices)
            ring=[(float(x),float(y)) for x,y in xyz[ids,:2]]
            levels=[scene.floor(x,y) for x,y in ring]
            level=min(step+float(xyz[ids[0],2]),float(np.percentile(levels,43.))+.0023)
            xyz[ids,2]=level-step
            if min(levels)<level:edge_water(b,scene.floor,ring,level)
        m.vertices.foreach_set('co',xyz.ravel())
        m.update()
    R=Random(2478)
    # A little water under the hand pump. Damp lines follow both canal
    # shoulders and the approach to the tea counter.
    for x,y,a,w,d in (
            (275.979,-77.764,-.321,.72,.394),(276.48,-78.646,-1.081,.748,.175),
            (274.961,-77.892,.153,.69,.251),(276.181,-80.112,-1.249,.886,.36),
            (275.211,-82.476,-1.063,1.342,.438),(279.613,-98.734,.432,.958,.443),
            (282.311,-98.011,.211,1.274,.281),(286.411,-95.842,-.139,1.313,.303),
            (281.116,-94.221,.10,1.412,.276),(290.817,-94.631,.18,1.112,.374),
            (277.203,-96.412,-.143,.71,.386),(276.257,-93.827,.116,1.027,.361),
            (249.198,-107.334,-1.19,.772,.413),(248.561,-106.567,-.518,.436,.201),
            (248.379,-108.179,-1.449,.944,.289),(246.261,-109.416,.973,.686,.462),
            (227.541,-107.548,-.481,.961,.316),(229.589,-108.616,.183,.594,.427),
            (229.942,-113.461,.481,.798,.292),(231.919,-113.729,.816,.546,.14),
            (232.133,-114.728,.892,.42,.175),(231.683,-114.491,.816,.511,.207),
            (266.247,-65.461,1.237,1.173,.251),(267.632,-67.418,1.514,1.074,.333),
            (267.128,-71.927,1.423,.762,.212),(267.719,-77.886,1.649,1.351,.356),
            (268.319,-80.813,1.811,1.418,.121),(267.913,-88.314,1.643,.672,.242),
            (268.603,-90.498,1.233,.518,.124),(263.34,-78.184,.647,.717,.281)):
        ring=[]
        for i in range(31):
            t=tau*i/31
            r=R.uniform(.76,1.102)+.142*sin(3*t-.128)+.084*sin(6*t)
            ring.append(xy((x,y,a),w*cos(t)*r,d*sin(t)*r))
        levels=[scene.floor(*p) for p in ring]
        level=float(np.percentile(levels,43.))+.0018
        b.face([(*p,level) for p in ring],'puddle')
        edge_water(b,scene.floor,ring,level)
    scene.put('Seepage  ·  渗水',b,MARKS,(0.,0.,0.),0.)


def splinter(b,floor,p,l,w,k,mat,tint):
    """A snapped fibre or scrap of a merchant's bill, one corner curling."""
    rows=[]
    for i in range(5):
        line=[]
        for j in (-1,1):
            x=(i/4-.5)*l
            y=j*w*(.47+.107*sin(k+i))+.19*w*cos(k+i*.86)
            if i==4:x-=.32*l*(.5+.49*sin(j+k))
            u,v=xy(p,x,y)
            z=floor(u,v)+.0013+.049*w*(sin(i+j)+1)
            if i==4 and j<0:z+=.079*l
            line.append((u,v,z))
        rows.append(line)
    _sheet(b,rows,mat,tint,(w,l),flip=True)


def cobble_chip(b,floor,x,y,R):
    r=R.uniform(.015,.072)
    h=R.uniform(.005,.018)
    a=R.uniform(-pi,pi)
    n=R.randrange(4,8)
    verts=[]
    for j in range(n):
        t=tau*j/n+R.uniform(-.167,.164)
        u,v=xy((x,y,a),r*cos(t)*R.uniform(.76,1.22),r*sin(t)*R.uniform(.414,.83))
        verts.append((u,v,floor(u,v)+h*R.uniform(.24,1.29)))
    verts.extend([(u,v,z-h-.015) for u,v,z in verts])
    b.mesh(verts,[tuple(range(n))]+[(j,j+n,(j+1)%n+n,(j+1)%n) for j in range(n)],
           R.choice(('stone','granite','rubble','brick','shingle','clay','basalt')),R.uniform(.341,.81))


def ground_signs(scene):
    soakage(scene)
    # A short run of catch baskets on the lower edge of each lane.
    for i,p in enumerate((
        (268.441,-63.756,pi/2),(274.933,-79.684,pi/2),(274.841,-112.317,pi/2),
        (268.461,-133.711,pi/2),(268.47,-41.094,pi/2),(274.926,-90.541,pi/2),
        (268.249,-98.896,pi/2),(267.84,-89.845,pi/2),
        (201.839,-91.347,.026),(206.621,-98.619,-.071),(192.362,-91.772,.018),
        (285.128,-92.014,.002),(295.186,-98.372,.018),(304.42,-91.713,-.013),
        (247.718,-107.143,-1.107),(255.506,-99.016,-.06),
        (227.927,-108.131,.44),(227.717,-112.839,.482),(230.847,-115.704,.448),
        (240.184,-122.459,-1.568),(232.728,-133.42,1.54),(240.06,-64.29,1.525),
        (232.379,-61.307,1.615),(232.478,-52.284,1.544))):
        k=int(i%3!=1)
        cover=rectangle(p,((.934,.593) if k else (1.137,.683)))
        if any(cover.intersects(q) for _,q in scene.used):continue
        z=max(scene.floor(*xy(p,x,y)) for x in (-.267,.0,.267) for y in (-.14,0.,.14))-.003
        scene.put('Catch basket '+str(k),lambda:street_drain(k),MARKS,p,z,tint=.797)
    R=Random(9211)
    b=Batch()
    areas=[(186.,212.,-98.86,-90.71,41),(275.,296.,-99.27,-90.161,47),
           (265.34,269.18,-92.,-63.131,19),(274.166,279.514,-86.357,-71.716,21),
           (224.19,234.131,-114.911,-106.86,49),(244.059,253.868,-110.397,-103.017,46),
           (252.287,260.832,-104.334,-98.261,29),(231.872,241.358,-135.,-110.,28),
           (231.241,240.927,-69.991,-55.061,20)]
    for lo,hi,low,high,num in areas:
        for i in range(num):
            x=R.uniform(lo,hi);y=R.uniform(low,high)
            if hypot(x-MAIN[0],y-MAIN[1])<13.683:continue
            for j in range(R.randrange(2,8)):
                u=x+R.uniform(-.46,.46);v=y+R.uniform(-.264,.267)
                if abs(u-CHANNEL)<2.561:continue
                cobble_chip(b,scene.floor,u,v,R)
            if i%2:continue
            a=R.uniform(0,tau)
            for j in range(R.randrange(4,9)):
                p=(x+R.uniform(-.184,.21),y+R.uniform(-.138,.131),a+R.uniform(-1.578,1.631))
                if not j and i%8==2:
                    splinter(b,scene.floor,p,.147,.109,i,'sail',R.uniform(.521,.879))
                else:
                    splinter(b,scene.floor,p,R.uniform(.071,.171),R.uniform(.003,.011),
                             i+j,R.choice(('reed','straw','sack','oak')),R.uniform(.471,.893))
    scene.put('Silt, straw and stone  ·  碎料',b,MARKS,(0.,0.,0.),0.)


def build(plan):
    """Add stock and lower-city trades after tenements.build(plan)."""
    scene=Street(plan)
    tea_shop(scene)
    wheelwright(scene)
    water_carriers(scene)
    lower_channel(scene)
    clear_thresholds(scene)
    shopfronts(scene)
    warehousing(scene)
    ground_signs(scene)
    scene.stats()
    return scene
