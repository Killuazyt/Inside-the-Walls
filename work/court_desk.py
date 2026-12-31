"""Craft details of the treasury writing table. All dimensions are metres.

The register, pen and candle are part of the existing court meshes. The middle
writing bay is the one seen at arm's length. The other desks use fewer fibres
and fewer signatures in a binding, but their dimensions and layout agree.
"""
from math import pi, tau, cos, sin, exp, sqrt, hypot, ceil
from random import Random

import bpy
import civic
from materials import Graph, rgb
from kit import COLOR

# Colour swatches are in display RGB, colour modulation in scene-linear space.
PIGMENTS = {
    'Laid paper': ('eadab5', .79, 0),
    'Goose feather': ('f2e8d1', .67, 0),
    'Iron gall': ('281c1a', .656, 0),
    'Rubric': ('81382d', .69, 0),
    'Sealing wax': ('93271d', .32, 0),
    'Beeswax': ('efcc95', .573, 0),
    'Liquid wax': ('f1b965', .177, 0),
    'Tarnished gilt': ('bd884d', .321, .848),
    'Ink pool': ('13131b', .099, .076),
    'Glazed inkstone': ('21313c', .223, .081),
    'Morocco leather': ('573124', .464, 0),
}


def pigment(key):
    name='Chancery  •  '+key
    m=bpy.data.materials.get(name)
    if m:return m
    m=bpy.data.materials.new(name)
    hex_code,rough,metal=PIGMENTS[key]
    base=rgb(hex_code)
    m.diffuse_color=(*base,1.)
    m.use_nodes=True
    g=Graph(m.node_tree)
    bs=g.node('BsdfPrincipled',{'Metallic':metal},key)
    c=g.node('Attribute',attribute_name=COLOR).outputs['Vector']
    point=g.node('NewGeometry').outputs['Position']
    if key=='Laid paper':
        # Dried rag paper. Sparse flecks of pulp, tooth and mould wires.
        uv=g.node('TexCoord').outputs['UV']
        sheet=g.noise(point,12.,4,.682,.31,'Sizing')
        lint=g.noise(g.vmath('MULTIPLY',point,(1.,1.93,1.22)),679.,2,.63,.17,'Rag fibres')
        foxing=g.noise(point,148.,3,.714,.224,'Oxidised inclusions')
        fibre=g.mix(base,(.253,.128,.042),g.remap(foxing,.704,.804,0,.53))
        fibre=g.mul(fibre,g.remap(sheet,.237,.761,.866,1.034))
        fibre=g.mul(fibre,g.remap(lint,.298,.733,.849,1.116))
        stripe=g.node('TexWave',{'Vector':uv,'Scale':111.,'Distortion':.188,
                                 'Detail':2.},'Laid lines',bands_direction='Y').outputs['Fac']
        chain=g.node('TexWave',{'Vector':uv,'Scale':8.738,'Distortion':.066,
                                'Detail':1.},'Chain lines',bands_direction='X').outputs['Fac']
        fibre=g.mul(fibre,g.remap(stripe,.511,.96,1.,.972))
        base=g.mul(fibre,g.remap(chain,.948,1.,1.,.962))
        g.put(bs.inputs['Normal'],g.bump(lint,.000296,.238,g.bump(foxing,.00031,.19)))
    elif key in ('Iron gall','Rubric'):
        flow=g.noise(point,365.,3,.65,.317,'Absorption into paper')
        base=g.mul(base,g.remap(flow,.211,.743,.473,1.559))
        rough=g.remap(flow,.312,.636,rough-.154,rough+.144)
        g.put(bs.inputs['Specular IOR Level'],.151)
    elif key=='Goose feather':
        barb=g.noise(point,383.,2,.598,.096,'Keratin')
        base=g.mul(base,g.remap(barb,.147,.798,.806,1.097))
        g.put(bs.inputs['Sheen Weight'],.166)
        g.put(bs.inputs['Normal'],g.bump(barb,.000211,.199))
    elif key=='Morocco leather':
        scale=g.noise(point,8.92,4,.617,.18,'Hand buffing')
        grain=g.noise(point,473.9,3,.652,.236,'Calfskin')
        coarse=g.noise(point,54.7,3,.714,.189)
        base=g.mul(base,g.remap(scale,.262,.693,.577,1.213))
        base=g.mul(base,g.remap(grain,.326,.66,.768,1.146))
        rough=g.remap(coarse,.291,.707,.324,.585)
        g.put(bs.inputs['Normal'],g.bump(grain,.000546,.428,g.bump(coarse,.000971,.164)))
        g.put(bs.inputs['Coat Weight'],.098)
    elif key in ('Sealing wax','Beeswax','Liquid wax'):
        fleck=g.noise(point,81.,3,.616,.274,'Wax bloom')
        base=g.mul(base,g.remap(fleck,.244,.738,.839,1.178))
        seal=key=='Sealing wax'
        g.put(bs.inputs['Subsurface Weight'],.079 if seal else .191)
        g.put(bs.inputs['Subsurface Scale'],.00128 if seal else .00611)
        g.put(bs.inputs['Normal'],g.bump(fleck,.000463,.211 if seal else .131))
        g.put(bs.inputs['Coat Weight'],.142 if seal else .066)
        rough=g.remap(fleck,.332,.683,rough-.071,rough+.122)
    elif key=='Tarnished gilt':
        wear=g.noise(point,19.417,4,.721,.294,'Surface wear')
        pits=g.noise(point,257.14,2,.66,.38,'Pitted brass')
        base=g.mul(base,g.remap(wear,.258,.778,.652,1.253))
        base=g.mix(base,(.091,.087,.049),g.remap(pits,.646,.851,0.,.591))
        rough=g.remap(wear,.327,.692,.279,.531)
        g.put(bs.inputs['Normal'],g.bump(pits,.00038,.209))
    elif key=='Glazed inkstone':
        hair=g.noise(point,91.,3,.658,.417,'Glaze')
        base=g.mul(base,g.remap(hair,.236,.771,.655,1.217))
        g.put(bs.inputs['Normal'],g.bump(hair,.0007,.121))
        g.put(bs.inputs['Coat Weight'],.441)
        g.put(bs.inputs['Coat Roughness'],.143)
    g.put(bs.inputs['Base Color'],g.mul(base,c))
    g.put(bs.inputs['Roughness'],rough)
    surface=bs.outputs[0]
    if key=='Goose feather':
        through=g.node('BsdfTranslucent',{'Color':g.mul(base,c)})
        surface=g.node('MixShader',{0:.287,1:surface,2:through.outputs[0]}).outputs[0]
    g.arrange(g.node('OutputMaterial',{'Surface':surface}))
    return m


def strip(b,rows,mat,tint=1.,reverse=False,smooth=True,uv=None):
    m=len(rows[0])
    faces=[]
    for j in range(len(rows)-1):
        for i in range(m-1):
            n=i+j*m
            q=(n,n+1,n+m+1,n+m)
            faces.append(q[::-1] if reverse else q)
    b.mesh([v for row in rows for v in row],faces,mat,tint,uvs=uv,smooth=smooth)


def ring(b,x,y,z,r,t,mat,tint=1.,n=32,sides=5):
    with b.transform((x,y,z),(pi/2,0,0)):
        civic.ring(b,0,0,0,r,t,mat,segments=n,sides=sides,tint=tint)


def flat_line(b,pts,w,mat,tint=1.,vary=None):
    """A narrow flat ribbon along a surface, with a continuously turning nib."""
    v=[]
    for i,(x,y,z) in enumerate(pts):
        a=pts[max(0,i-1)]
        c=pts[min(len(pts)-1,i+1)]
        dx,dy=c[0]-a[0],c[1]-a[1]
        mag=max(.000001,hypot(dx,dy))
        side=.5*w/mag*(1. if vary is None else vary(i,dx/mag,dy/mag))
        v.extend(((x-side*dy,y+side*dx,z),(x+side*dy,y-side*dx,z)))
    b.mesh(v,[(j,j+1,j+3,j+2) for j in range(0,len(v)-2,2)],mat,tint)


def bead(b,p,w,d,h,mat,tint,R,n=14):
    """A wax or ink drop with an uneven, wetted contact edge."""
    x,y,z=p
    pts=[];faces=[]
    wave=[R.uniform(.813,1.18) for i in range(n)]
    for j,(height,s) in enumerate(((-.11,.887),(.141,1.),(.63,.822),(.981,.38))):
        for i in range(n):
            a=tau*i/n
            r=s*(1.+(wave[i]-1.)*(1.-.18*j))
            pts.append((x+w*r*cos(a),y+d*r*sin(a),z+h*height))
            if j:
                q=(j-1)*n+i
                t=(j-1)*n+(i+1)%n
                faces.append((q,t,t+n,q+n))
    faces.append(tuple(range(n*3,n*4)))
    faces.append(tuple(reversed(range(n))))
    b.mesh(pts,faces,mat,tint,smooth=True)


class Scribe:
    def __init__(self,b,seed):
        self.b=b
        self.seed=seed
        self.fine=seed==458
        self.r=Random(seed+120147)
        self.paper=pigment('Laid paper')
        self.ink=pigment('Iron gall')
        self.gilt=pigment('Tarnished gilt')
        self.rubric=pigment('Rubric')
        self.hide=pigment('Morocco leather')
        self.seal=pigment('Sealing wax')
        self.wax=pigment('Beeswax')
        self.plume=pigment('Goose feather')
        self.pool=pigment('Ink pool')
        self.obsidian=pigment('Glazed inkstone')
        self.liquid=pigment('Liquid wax')

    def height(self,x,y):
        """Height in the book's local frame. Ink and paper share this surface."""
        u=min(1.,abs(x)/.332)
        v=y/.254
        bow=.025*sin((1.-u)*2.824)
        lift=.0081*u**7*max(0.,v if x<0 else -v)**8
        ripple=.0012*sin(27.*x+v*.65)*sin(v*2.79)+.00082*v*cos(x*48.9)
        return .098+bow+lift+ripple-.0039*exp(-abs(x)/.013)

    def ink_point(self,x,y,z=.00026):
        return -x,-y,self.height(-x,-y)+z

    def rule(self,a,c,w,mat):
        # Subdivide all rules so they follow the arch of each leaf.
        n=max(1,ceil(abs(c[0]-a[0])/.008),ceil(abs(c[1]-a[1])/.026))
        pts=[]
        for j in range(n+1):
            u=j/n
            pts.append(self.ink_point(a[0]*(1-u)+c[0]*u,a[1]*(1-u)+c[1]*u,.000155))
        col=self.rubric if mat=='russet' else self.ink
        flat_line(self.b,pts,w*.819,col,1.439 if mat=='russet' else 3.254,
                  lambda i,x,y:.977+.059*sin(i*.716))

    def letter(self,pts,height,widths,red=False,rounded=False):
        """Follow the old entries, with an edged pen and a changing draw angle."""
        R=self.r
        p=[]
        for i,(x,y) in enumerate(pts):
            if i==0 or i==len(pts)-1 or not rounded:
                p.append((x,y))
                continue
            x0,y0=pts[i-1]
            x1,y1=pts[i+1]
            cut=R.uniform(.271,.379)
            a=x+cut*(x0-x);c=y+cut*(y0-y)
            e=x+cut*(x1-x);f=y+cut*(y1-y)
            for j in range(4 if self.fine else 2):
                t=j/(3 if self.fine else 1)
                p.append((a*(1-t)**2+2*x*t*(1-t)+e*t*t,c*(1-t)**2+2*y*t*(1-t)+f*t*t))
        drawn=[]
        for i,(x,y) in enumerate(p):
            if i:
                u,v=p[i-1]
                # Long uprights, downstrokes and diagonals keep their slight bow.
                n=max(1,ceil(hypot(x-u,y-v)/(.0052 if self.fine else .0105)))
                sweep=R.uniform(-.029,.026)*height
                for j in range(1,n):
                    t=j/n
                    drawn.append(self.ink_point(u+t*(x-u)+sweep*sin(t*pi),v+t*(y-v)))
            drawn.append(self.ink_point(x,y))
        angle=R.uniform(.38,.57)
        density=R.uniform(.817,1.287) if not red else R.uniform(.774,1.067)
        def pressure(i,x,y):
            q=i/(len(drawn)-1)
            nib=.441+.819*abs(y*cos(angle)+x*sin(angle))
            return nib*(.847+.279*sin(pi*q)+.063*sin(q*7.9))*(
                    .88 if i==0 else .729 if i==len(drawn)-1 else 1.)
        flat_line(self.b,drawn,sum(widths)/len(widths)*1.243,self.rubric if red else self.ink,
                  density,pressure)
        if self.fine and height>.0162:
            for j in (0,-1):
                x,y,z=drawn[j]
                if R.random()<.613:
                    self.b.face([(x+.024*height*cos(tau*i/7),y+.025*height*sin(tau*i/7),z+.000014)
                                 for i in range(7)],self.rubric if red else self.ink,
                                tint=density*.84)

    def marks(self,x,page):
        """Small ruled flourishes, a clerk's ticks and two dried spots of ink."""
        b=self.b;R=self.r
        for side in (-1,1):
            cx=x+.1405+.113*side
            for k in (-1,1):
                pts=[self.ink_point(cx+.022*cos(i*pi/14),
                       .205+k*(.0057*sin(i*pi/14)-.0026*sin(i*pi/7))) for i in range(15)]
                flat_line(b,pts,.00108,self.rubric,.889)
            bead(b,self.ink_point(cx,.205),.0026,.0031,.00016,self.rubric,.7,R,9)
        for j in (1+page,4+page,7,9):
            y=.152-.0321*j
            x0=x-.0086
            flat_line(b,[self.ink_point(x0+u,y+v) for u,v in
                        ((-.0033,.0014),(-.0008,-.0032),(.0046,.0047))],
                      .00111,self.ink,.693,lambda i,u,v:(.36,1.29,.389)[i])
        if self.fine:
            for j in range(6):
                xx=x+.117+R.uniform(-.007,.009)
                yy=-.181+R.uniform(-.009,.01)
                r=.0016 if j==0 else R.uniform(.00022,.00061)
                bead(b,self.ink_point(xx,yy),r,r*.881,.000093,self.ink,1.26,R,7)
            pts=[]
            for j in range(63):
                t=j/62
                pts.append(self.ink_point(x+.184+.078*t+.009*sin(8.8*t),
                                         -.206+.0031*sin(12.73*t)+.0018*t))
            flat_line(b,pts,.00108,self.rubric,.762,lambda i,u,v:1.24-.891*i/62)

    def register(self):
        b=self.b;R=self.r
        b.box((0,0,.0215),(.719,.527,.043),self.hide,bevel=.012,tint=(.824,.539,.513))
        b.box((0,0,.041),(.714,.523,.016),'russet',bevel=.007,tint=.596)
        for k in (-1,1):
            b.box((k*.168,0,.058),(.331,.504,.029),self.paper,bevel=.0028,tint=.754)
        nx=52 if self.fine else 25
        ny=17 if self.fine else 7
        for k in (-1,1):
            def point(i,j):
                t=i/nx;u=2*j/ny-1
                x=k*(.332*t+t**9*(.00083*sin(19*u)+.00022*cos(39*u)))
                y=.254*u+.00068*sin(19*t+k*3.52)*abs(u)**7
                return (x,y,self.height(x,y))
            rows=[[point(i,j) for i in range(nx+1)] for j in range(ny+1)]
            strip(b,rows,self.paper,1.03 if k==1 else .977,reverse=k<0,
                  uv=[(x,y) for row in rows for x,y,z in row])
            # Signatures do not end in a single smooth block. Each has a tiny
            # fore-edge and its own deckled rim projecting past the next one.
            edges=(rows[0],[row[-1] for row in rows],list(reversed(rows[-1])))
            n=16 if self.fine else 6
            for edge in edges:
                prev=edge
                for m in range(n):
                    t=(m+1)/n
                    nudge=R.uniform(-.0013,.0006)
                    inset=.00043 if m<3 else .001
                    next_edge=[];ridge=[]
                    for i,(x,y,z) in enumerate(edge):
                        radius=(1-t)**.277
                        h=.052+(z-.052)*(1-t)
                        dx=x*(1-.009*t)+nudge*x*3.
                        dy=y*(1-.008*t)+nudge*y*3.92
                        dz=.00047*sin(i*.73+2*m)*radius
                        ridge.append((dx+inset*x*3,dy+inset*y*3.92,h+.00057+dz))
                        next_edge.append((dx,dy,h+dz))
                    strip(b,[prev,ridge],self.paper,R.uniform(.634,.949),reverse=k>0,smooth=False)
                    strip(b,[ridge,next_edge],self.paper,R.uniform(.351,.773),reverse=k>0,smooth=False)
                    prev=next_edge
            # The exposed top leaf itself has a readable cut edge.
            for edge in edges:
                strip(b,[edge,[(x,y,z-.00074) for x,y,z in edge]],self.paper,.974,
                      reverse=k>0,smooth=False)
        # Silk register tape follows the gutter and turns over the headband.
        curve=[]
        for i in range(21):
            y=.224-i*.02383
            x=.0012+.0029*sin(8.11*y)
            curve.append((x,y,self.height(x+.0092,y)+.0013))
        curve.extend([(.003,-.26,.099),(.003,-.267,.073),(.004,-.271,.018),
                      (.006,-.279,.001),(.008,-.304,.00061),(.015,-.355,.0005)])
        rows=[[(x+u,y,z+.0006*cos(178*u)) for u in (-.0094,0,.0094)] for x,y,z in curve]
        strip(b,rows,'red',.746,reverse=True)
        for s in (-1,1):
            b.rope([(x+s*.0082,y,z+.0005) for x,y,z in curve],.00061,'russet',n=4,tint=.855)
        for j in range(11 if self.fine else 3):
            u=R.uniform(-.009,.009)
            b.cyl((.015+u,-.354,.00066),(.016+u,-.36+R.uniform(-.004,.002),.00044),
                  .00055,'red',n=4,r2=.00018,tint=R.uniform(.51,.98))

    @staticmethod
    def rachis(t):
        # Rest on the inner lip at z=0.174 with the cut point below the ink.
        return (-.0121-.2391*t+.0422*t*t, .028*t+.0064*sin(pi*t),
                .138+.413*t+.0063*sin(t*pi))

    def quill(self):
        b=self.b
        plume=self.plume
        R=Random(4678+self.seed)
        count=36 if self.fine else 17
        for j in range(count):
            t=j/count
            u=(j+1)/count
            shaft=self.rachis(t);nxt=self.rachis(u)
            radius=lambda q:.000417+.00413*(1-q)**.94
            b.cyl(shaft,nxt,radius(t),plume if t>.112 else self.ink,
                  n=10 if self.fine else 7,r2=radius(u),caps=False,smooth=True,
                  tint=.98-.19*sin(pi*t))
        # Central groove on the translucent barrel and the hollow cut nib.
        b.rope([(x,y+.00417*(1-t),z) for x,y,z,t in
                [(*self.rachis(i/27),i/27) for i in range(5,22)]],
               .00047,plume,4,(.809,.721,.531))
        b.cyl((-.0118,0,.142),(-.0054,-.0006,.124),.0039,self.ink,n=8,r2=.00013)
        for side in (-1,1):
            n=(157 if side<0 else 173) if self.fine else 43
            # The two vanes have different centres, widths and directions
            # of sweep. Gaps run between individual barbs down to the shaft.
            splits=((.138,.021,.486),(.238,.008,.395),(.472,.017,.368),(.681,.009,.611),
                    (.806,.01,.487)) if side>0 else (
                    (.195,.013,.714),(.352,.017,.483),(.408,.009,.229),(.561,.012,.624),
                    (.837,.016,.354),(.956,.011,.344))
            def pos(t,f,l=1.,height=0.):
                s=max(.000089,min(.999974,t))
                bell=sin(pi*s)**.795
                start=.251 if side>0 else .292
                advance=(.078+.041*cos(pi*s))*(1.-s)**.53
                x,y,z=self.rachis(start+(.996-start)*s+advance*(.449*f+.551*f*f))
                size=(.0556 if side>0 else .0417)*bell
                size*=1.116-.303*s+.037*sin(s*19.1+2*side)+.021*cos(29.71*s)
                w=size*f*l*side
                x+=w*(.932-.061*sin(pi*s))
                z+=w*(.545-.148*s)+.0031*bell*f*cos(16*s)
                y+=w*(.31-.42*s)-.0142*bell*f*f+.0011*sin(21*s+1.)*f**3
                y+=.0018*sin(pi*f)*bell+height
                return x,y,z
            # A thin vane is divided into physically distinct, tapering barbs.
            for i in range(n):
                u=(i+.5)/n
                end=1.-sum(scale*exp(-((u-t)/d)**2) for t,d,scale in splits)
                end*=R.uniform(.969,1.026)
                if u<.097:
                    end*=R.uniform(.547,1.01)
                phase=R.uniform(.0,6.28)
                offsets=(0.,.22,.438,.646,.863,1.) if self.fine else (0.,.54,1.)
                rows=[]
                for q in (-1,1):
                    line=[]
                    for f in offsets:
                        spread=(.572-.186*f**7)/n
                        t=u+q*spread+.00079*f*f*sin(phase)
                        posn=pos(t,end*f,1.,.00026*sin(phase)*f)
                        line.append(posn)
                    rows.append(line)
                light=R.uniform(.713,1.026)*(.839 if side<0 else .976)
                strip(b,rows,plume,(light,light*.978,light*.899),reverse=side>0)
                if self.fine and i%3==1:
                    ridge=[pos(u,f*end,1.,.00045) for f in (.037,.252,.529,.799,1.)]
                    b.rope(ridge,.000327,plume,4,(1.023,.968,.822))
            for j in range(19 if self.fine else 6):
                u=R.uniform(.026,.303)
                height=R.uniform(.056,.093)
                length=R.uniform(.414,1.154)
                x,y,z=self.rachis(.193+u*.41)
                pts=[(x,y,z)]
                for i in range(1,7):
                    t=i/6
                    pts.append((x+(.03*length*side-.02)*t+.004*sin(5.6*t),y+.006*cos(6*t+j),
                                z+height*t+.0013*sin(8.74*t+j)))
                b.rope(pts,R.uniform(.000318,.000711),plume,n=4,tint=R.uniform(.648,1.132))

    def inkstand(self):
        b=self.b
        R=self.r
        profile=((0,.086),(.002,.098),(.008,.102),(.017,.103),(.022,.095),(.028,.092),
                 (.032,.094),(.108,.077),(.123,.071),(.131,.063),(.138,.049),
                 (.143,.046),(.156,.046),(.164,.042))
        n=12 if self.fine else 9
        rows=[]
        for h,r in profile:
            row=[]
            for i in range(n):
                for s in (-1,1):
                    a=(i+.5)*tau/n+s*.033
                    row.append((r*cos(a),r*sin(a),h))
            row.append(row[0])
            rows.append(row)
        strip(b,rows,self.obsidian,smooth=False)
        civic.lathe(b,((.002,.096),(.003,.1032),(.006,.105),(.01,.1037),
                      (.013,.1026),(.015,.101)),self.gilt,n=n*2,tint=.682)
        civic.lathe(b,((.142,.043),(.144,.045),(.148,.0464),(.15,.0458),
                      (.151,.044)),self.gilt,n=n*2,tint=.719)
        civic.lathe(b,((.149,.044),(.153,.047),(.158,.046),(.16,.048),(.166,.049),
                     (.17,.047),(.174,.042),(.1747,.036),(.173,.0347),
                     (.161,.034),(.153,.032)),self.gilt,n=n*3,tint=.967)
        # A dark, recessed meniscus with a narrow reflected edge.
        b.cyl((0,0,.152),(0,0,.1607),.03465,self.pool,n=n*3,smooth=True)
        ring(b,0,0,.161,.0333,.00145,self.pool,.919,n=n*3)
        if self.fine:
            ring(b,0,0,.167,.0489,.00099,self.gilt,.617,n=42)
            for j in range(27):
                a=tau*j/27+.086
                b.ball((.04686*cos(a),.04686*sin(a),.1572),(.0016,.0016,.0039),self.gilt,
                       n=5,rings=3,tint=R.uniform(.591,.854))
            # A brass cap folds back on the pin at the rear of the inkstand.
            b.box((0,-.049,.157),(.036,.024,.015),self.gilt,bevel=.002,tint=.611)
            b.cyl((-.027,-.053,.164),(.027,-.053,.164),.0054,self.gilt,n=9,tint=.766)
            with b.transform((0,-.053,.164),(.329,0,0)):
                b.box((0,-.008,.001),(.014,.016,.004),self.gilt,bevel=.001)
                b.cyl((0,-.052,-.008),(0,-.052,.001),.044,self.gilt,n=26,smooth=True)
                ring(b,0,-.052,.001,.041,.003,self.gilt,.619,n=28)
                b.cyl((0,-.052,.001),(0,-.052,.003),.033,'leather',n=22)
                for j in range(4):
                    x=R.uniform(-.021,.021)
                    bead(b,(x,-.05+R.uniform(-.01,.01),.0031),.0036,.0022,.00061,self.ink,.55,R)
            for k in (-1,1):
                for z in (.033,.107):
                    _r=.092 if z<.1 else .077
                    b.ball((k*.013,.957*_r,z),(.0025,.0025,.0025),self.gilt,7,4,tint=.619)
            # The last wipe left one narrow, varnished streak on the shoulder.
            pts=[(.009,.0441,.174),(.011,.0468,.169),(.011,.0493,.165),(.008,.0459,.156),
                 (.008,.0461,.147),(.006,.0483,.138),(.005,.0557,.133),
                 (.005,.0678,.124),(.0054,.0745,.107),(.0047,.077,.095)]
            b.rope(pts,.00169,self.pool,n=5,tint=.703)
            b.ball(pts[-1],(.0024,.0027,.0036),self.pool,n=8,rings=4,tint=.617)
        self.quill()

    def seal_mark(self):
        """Hot lac spreads out asymmetrically around the three-ring die."""
        b=self.b;R=self.r
        mat=self.seal
        n=64 if self.fine else 23
        rows=[]
        profile=((.0194,-.0032),(.0312,-.0028),(.0342,-.0001),(.0341,.0031),
                 (.0322,.0062),(.0289,.0093),(.0272,.0099),(.0259,.0086),
                 (.0253,.0061),(.0248,.005),(.0216,.0045),(.011,.0046))
        var=[R.uniform(-.00095,.00115) for j in range(n)]
        for i,(r,z) in enumerate(profile):
            pts=[]
            for j in range(n):
                a=tau*j/n
                free=max(0.,min(1.,(r-.0255)/.007))
                extra=.0024*sin(3*a-.31)+.0017*sin(5*a)+.0013*cos(9*a)+var[j]
                radius=r+free*extra
                lift=.00123*sin(3*a-.7)+.00114*cos(7*a)+.00061*sin(19*a)
                pts.append((radius*cos(a),radius*sin(a),z+lift*free))
            rows.append(pts+[pts[0]])
        strip(b,rows,mat,.762)
        b.face(rows[-1][:-1],mat,.721)
        ring(b,0,0,.0049,.0222,.00126,mat,1.08,n=n)
        ring(b,0,0,.00481,.0198,.00061,mat,.953,n=n)
        for i in range(3):
            a=tau*i/3-pi/2
            px=.00841*cos(a);py=.00841*sin(a)
            ring(b,px,py,.0056,.00741,.00132,mat,1.196,n=24 if self.fine else 13)
            b.ball((px,py,.00486),(.00113,.00113,.00062),mat,n=6,rings=3,tint=1.226)
        if self.fine:
            for i in range(35):
                a=tau*i/35
                b.ball((.0241*cos(a),.0241*sin(a),.00537),(.00059,.00059,.00066),
                       mat,n=5,rings=3,tint=R.uniform(.61,1.217))
            for x,y,r in ((.029,.021,.0063),(.035,.025,.0021),(-.023,.027,.0047),
                          (-.031,.035,.0019),(.027,-.031,.00217)):
                bead(b,(x,y,-.0017),r*.73,r,.0013+1.16*r,mat,.776,R)

    def packets(self):
        b=self.b;R=Random(13615+self.seed)
        # The leather ends under the packet. The unsupported part relaxes
        # over its edge on to the wood, a 12 mm difference in this table.
        def plane(x,y):
            u=min(1.,max(0.,(-.931*x-.364*y-.0515)/.141))
            return -.01172*u*u*(3-2*u)+.0004*sin(21*x+13*y)*sin(11*y-.12)
        def level(x,y):
            return plane(x,y)+.03481+.0013*sin(x*27.82-1.55*y)*cos(12*y)
        layers=7 if self.fine else 4
        for j in range(layers):
            t=(j+1)/layers
            dx,dy=R.uniform(-.0052,.0054),R.uniform(-.0057,.0064)
            a=R.uniform(-.034,.041)
            if j==layers-1:dx=dy=a=0.
            def sample(u,v):
                x=.155*u;y=.212*v
                x,y=dx+x*cos(a)-y*sin(a),dy+y*cos(a)+x*sin(a)
                curling=.00057*(abs(u*v)**4)*sin(j*1.35+u)
                z=plane(x,y)+t*(level(x,y)-plane(x,y))+curling
                return x,y,z
            nx=19 if self.fine else 8
            ny=21 if self.fine else 7
            rows=[[sample(2*i/nx-1,2*k/ny-1) for i in range(nx+1)] for k in range(ny+1)]
            tone=R.uniform(.768,.971) if j<layers-1 else .903
            strip(b,rows,self.paper,tone,uv=[(x,y) for row in rows for x,y,z in row])
            sides=(rows[0],[row[-1] for row in rows],list(reversed(rows[-1])),
                   list(reversed([row[0] for row in rows])))
            for edge in sides:
                bands=[edge]
                for depth,reach in ((.21,.00063),(.64,.00071),(.85,.00049),(1.025,-.0006)):
                    bands.append([(x+reach*x*6.45,y+reach*y*4.72,z-.03481/layers*depth)
                                  for x,y,z in edge])
                strip(b,bands,self.paper,tone*.904,reverse=True)
                if self.fine:
                    line=[(x+x*.00058,y+y*.00059,z) for x,y,z in bands[2]]
                    b.rope(line,.000198,self.paper,n=4,tint=R.uniform(.453,.689))
        # Separate overlapping folds. Each edge turns under the paper.
        def flap(x0,y0,x1,y1,x2,y2,h,col):
            m=15 if self.fine else 7
            rows=[]
            for j in range(m+1):
                t=min(.997,j/m)
                line=[]
                for i in range(m+1):
                    s=i/m
                    x=(x0+(x1-x0)*s)*(1.-t)+t*x2
                    y=(y0+(y1-y0)*s)*(1.-t)+t*y2
                    z=level(x,y)+.00069+h*t+.0004*sin(19.4*s+11*t)*(1-t)
                    z+=.00147*sin(pi*t)*abs(2*s-1)**4
                    line.append((x,y,z))
                rows.append(line)
            strip(b,rows,self.paper,col,uv=[(x,y) for row in rows for x,y,z in row])
            for edge in ([row[0] for row in rows],[row[-1] for row in rows]):
                strip(b,[edge,[(x,y,z-.00133) for x,y,z in edge]],self.paper,col*.72)
                if self.fine:
                    b.rope(edge,.00041,self.paper,n=4,tint=col*1.21)
        flap(.154,.211,-.154,.211,.004,-.052,.0012,.881)
        flap(.154,-.211,.154,.211,-.002,.023,.00204,.941)
        flap(-.154,.211,-.154,-.211,.012,.017,.00181,.836)
        flap(-.154,-.211,.154,-.211,.013,.042,.00403,.993)
        # Folded silk under the wax, with a cut V in each short tail.
        x0=.021;y0=-.017
        for sign in (-1,1):
            rows=[]
            for j in range(10):
                row=[]
                for i in (-1,0,1):
                    t=j/9-.081*(not i and j==9)
                    x=x0+.038*sign*t+.0091*i
                    y=y0+.082*t-.004*i*sign
                    z=level(x,y)+.00708-.00134*t*t+.00015*sin(4.61*t+i*.43)
                    row.append((x,y,z))
                rows.append(row)
            strip(b,rows,'red',.683)
            for k in (0,-1):
                b.rope([(row[k][0],row[k][1],row[k][2]+.00023) for row in rows],
                       .000387,'russet',n=4,tint=1.214)
        with b.transform((x0,y0,level(x0,y0)+.00436),rot=.174):
            self.seal_mark()

    def wick_material(self):
        """A subtle, cyclic change of tip height and heat. Native keys only."""
        name='Chancery  •  Beeswax flame'
        m=bpy.data.materials.get(name)
        if m:return m
        m=bpy.data.materials.new(name)
        m.diffuse_color=(1.,.447,.147,1.)
        m.use_nodes=True
        m.cycles.emission_sampling='NONE'
        tree=m.node_tree
        g=Graph(tree)
        breath=g.node('Value',label='Draft at the window').outputs[0]
        for j,val in enumerate((1.,.992,.96,.964,.997,1.,.989,.97,.992,.966,.986,
                                .992,.964,.952,.951,.973,.988,.979,.985,.949,.975,
                                .994,.99,.996,.974,.97,.962,.991,.999,.984,.979,.99,1.)):
            breath.default_value=val
            breath.keyframe_insert(data_path='default_value',frame=1+j*3)
        ad=tree.animation_data
        for layer in ad.action.layers:
            for section in layer.strips:
                bag=section.channelbag(ad.action_slot)
                if bag:
                    for curve in bag.fcurves:
                        for key in curve.keyframe_points:
                            key.handle_left_type=key.handle_right_type='AUTO_CLAMPED'
                        curve.modifiers.new('CYCLES')
        uv=g.node('TexCoord').outputs['UV']
        t=g.node('SeparateXYZ',{0:uv}).outputs[1]
        edge=g.node('LayerWeight',{'Blend':.347}).outputs['Facing']
        warm=g.mix((1.,.612,.213),(1.,.242,.067),g.remap(edge,.03,.812))
        colour=g.mix((.167,.223,.551),warm,g.remap(t,.046,.214))
        intensity=g.math('MULTIPLY',g.remap(breath,.949,.999,6.3,7.94),
                         g.remap(t,.071,.211,.136,1.))
        visible=g.remap(g.math('SUBTRACT',breath,t),.0,.119)
        fade=g.math('MULTIPLY',visible,g.remap(edge,.091,.899,.991,.217))
        trans=g.node('BsdfTransparent')
        core=g.node('Emission',{'Color':colour,'Strength':intensity},'Glowing gas')
        out=g.node('MixShader',{0:fade,1:trans.outputs[0],2:core.outputs[0]})
        g.arrange(g.node('OutputMaterial',{'Surface':out.outputs[0]}))
        return m

    def candlestick(self):
        b=self.b;R=self.r
        n=53 if self.fine else 23
        base=((0,.141),(.002,.153),(.006,.16),(.011,.162),(.017,.161),(.023,.156),
              (.026,.155),(.03,.148),(.038,.144),(.044,.133),(.052,.119),(.058,.1),
              (.06,.098),(.064,.092),(.071,.088),(.086,.061),(.108,.048),(.139,.039),
              (.168,.036),(.196,.042),(.209,.05),(.216,.057),(.223,.073),(.227,.074),
              (.234,.07),(.248,.058),(.257,.038),(.275,.031),(.281,.033),
              (.291,.045),(.303,.099),(.314,.127),(.331,.149),(.34,.153),(.346,.157),
              (.353,.159),(.356,.156),(.357,.147),(.354,.142),(.347,.133),(.342,.11),
              (.344,.092),(.348,.059),(.361,.055),(.367,.054),(.368,.049),
              (.367,.044),(.36,.041),(.348,.041),(.346,.012))
        civic.lathe(b,base,self.gilt,n=n,tint=.905)
        for z,r,t,s in ((.023,.155,.00231,.642),(.045,.131,.00144,.733),
                        (.068,.09,.00277,1.072),(.218,.061,.00212,.81),
                        (.232,.071,.00214,.698),(.252,.049,.00189,.732),
                        (.33,.149,.00193,.817),(.353,.1571,.00214,1.143)):
            ring(b,0,0,z,r,t,self.gilt,s,n)
        if self.fine:
            for j in range(30):
                a=tau*j/30
                with b.transform(rot=a):
                    b.rope([(.092,0,.068),(.0744,.003,.078),(.0597,.0038,.088),(.051,.003,.105),
                            (.044,0,.124)],.00167,self.gilt,n=4,tint=.781)
            for j in range(6):
                a=tau*j/6
                b.ball((.146*cos(a),.146*sin(a),.035),(.0048,.0048,.0049),self.gilt,
                       n=7,rings=4,tint=.741)
        # A worn candle with a scooped top, broad meniscus and a heavy drip.
        def radius(a,t):
            return (.04475-.00292*t+.00056*sin(a*8+3.13*t)+.00039*cos(a*11-2.17*t)
                    +.00029*cos(38*t+sin(5*a)))
        def rim(a):
            return (.5936+.0057*sin(3*a-.14)+.00319*cos(6*a+.31)
                    -.0068*exp(-((sin(a*.5-.67))/.154)**2)+.00113*sin(13*a))
        rows=[]
        for t in (0.,.183,.37,.56,.733,.826,.919,.961,.988,1.):
            row=[]
            for j in range(n+1):
                a=tau*j/n-pi/2
                r=radius(a,t)-.00178*t**47
                z=.348+.2456*t+(rim(a)-.5936)*t**7
                row.append((r*cos(a),r*sin(a),z))
            rows.append(row)
        for r,z,influence in ((.0387,.5941,1.),(.036,.593,.883),(.0331,.59,.761),
                              (.0294,.583,.422),(.0249,.5771,.163),(.021,.575,.0),(.004,.573,.0)):
            row=[]
            for j in range(n+1):
                a=tau*j/n-pi/2
                rad=r+.00149*sin(5*a)*influence
                row.append((rad*cos(a),rad*sin(a),z+(rim(a)-.5936)*influence))
            rows.append(row)
        strip(b,rows,self.wax,.944)
        b.cyl((0,0,.571),(0,0,.5772),.0256,self.liquid,n=32,smooth=True)
        ring(b,0,0,.5774,.0241,.00078,self.liquid,1.,28)
        for j,(angle,length,w) in enumerate(((1.057,.158,.0081),(1.33,.044,.0073),
            (1.782,.08,.0054),(2.724,.128,.0066),(3.514,.205,.0054),(4.284,.056,.0073),
            (5.673,.069,.0119),(.61,.189,.0072),(-.012,.086,.0054),(2.126,.039,.0061))):
            arc=R.uniform(-.108,.103)
            rows=[]
            for i in range(14):
                t=i/13
                h=rim(angle)-.0036-t*length
                u=(h-.348)/.2456
                a=angle+arc*t+.039*sin(7.1*t+j*.71)
                thick=.579-.298*sin(pi*t)+.143*cos(t*tau)+.111*sin(pi*t*2.7)**2
                thick+=.194*exp(-((t-.89)/.086)**2)
                if i==13:thick=.21
                r=radius(a,u)-.00097
                if not i:r-=.0029
                row=[]
                for k in range(9):
                    v=pi*k/8
                    df=w*thick*sin(v)
                    dt=w*(.44+.82*thick)*cos(v)
                    row.append(((r+df)*cos(a)-dt*sin(a),(r+df)*sin(a)+dt*cos(a),h))
                rows.append(row)
            strip(b,rows,self.wax,.976)
            x,y,z=rows[-2][4]
            reach=radius(a,u)+.0011
            b.ball((reach*cos(a),reach*sin(a),z-.0027),(.0047,.0049,.0077),
                   self.wax,n=9,rings=5,tint=1.037)
        # Cold drips and one shallow puddle caught in the brass saucer.
        for a,r,w in ((1.91,.077,.026),(.813,.091,.023),(.68,.114,.011),
                      (2.38,.094,.013),(-1.782,.09,.016),(.387,.11,.005)):
            h=.344+(.092-r)*.12 if r<.092 else .342+(.11-r)*.111 if r<.11 else .342+(r-.11)*.217
            bead(b,(r*cos(a),r*sin(a),h-.00073),w*.82,w,.0076,self.wax,.899,R,19)
        for j in range(17 if self.fine else 4):
            a=R.uniform(.33,2.46);r=R.uniform(.071,.125);w=R.uniform(.0016,.0051)
            h=.344+(.092-r)*.12 if r<.092 else .342+(.11-r)*.111 if r<.11 else .342+(r-.11)*.217
            bead(b,(r*cos(a),r*sin(a),h-.00027),w,w*.89,w*.806,self.wax,R.uniform(.817,1.04),R,9)
        b.rope([(.0,0,.573),(.0,.002,.589),(.002,.003,.601),(-.001,.002,.608),
                (-.004,.003,.611)],.00261,'char',n=6,tint=.362)
        b.ball((-.0039,.003,.611),(.00273,.0031,.0043),'flame',n=6,rings=4,tint=(.261,.028,.011))
        # The brightest region starts above the wick. The last millimetres
        # at the tip dissolve in the air over a four-second cycle.
        fire=((0.,.0024),(.051,.0072),(.119,.0117),(.203,.0149),(.285,.0155),
              (.399,.0141),(.531,.0112),(.674,.0072),(.824,.0046),(.947,.0025),(1.,.0003))
        rows=[];uv=[]
        for t,r in fire:
            row=[]
            for j in range(21):
                a=tau*j/20
                row.append((.0151*t**2.13-.001+cos(a)*r,.0033-.0075*t+sin(a)*r,.588+.111*t))
                uv.append((j/20,t))
            rows.append(row)
        strip(b,rows,self.wick_material(),uv=uv)

    def blotter(self):
        b=self.b
        R=Random(self.seed+241)
        b.box((0,.017,.861),(1.361,.934,.013),self.hide,bevel=.005,tint=.653)
        if not self.fine:return
        # Blind scoring and thread in the leather pad. Each turn is rounded.
        for inset,col,n in ((.011,.249,4),(.019,1.136,4),(.024,.371,4)):
            z=.86762
            w=.6805-inset;d=.467-inset
            pts=[]
            for j in range(4):
                x=(w-.011)*(1 if j in (0,3) else -1)
                y=(d-.011)*(1 if j<2 else -1)
                for i in range(7):
                    a=pi*.5*(j+i/6)
                    pts.append((x+.011*cos(a),.017+y+.011*sin(a),z))
            flat_line(b,pts+[pts[0]],.00141,self.hide,col)
        for s in (-1,1):
            for n,a in ((112,0.),(76,pi/2)):
                for i in range(n):
                    t=2.*(i+.5)/n-1.
                    x,y=(t*.644,.017+.452*s) if not a else (.665*s,.017+t*.429)
                    tint=.516+.136*sin(s+i*1.336)
                    b.box((x,y,.86764),(.00643,.00084,.00039),'sack',rot=a+.027*sin(i*.73),
                          tint=tint)
            for k in (-1,1):
                x=s*.626;y=.017+k*.411
                ring(b,x,y,.86757,.0122,.00086,self.gilt,.441,n=18,sides=4)
                ring(b,x,y,.86763,.0058,.00092,self.gilt,.482,n=12,sides=4)
        # Wiped iron gall and a broken tide line where a damp inkwell stood.
        for j in (0,1,2):
            pts=[]
            for i in range(37):
                a=(.172,1.227,2.935)[j]+(.746,1.174,.399)[j]*i/36
                r=.0952+R.uniform(-.00129,.00113)
                pts.append((-.405+r*cos(a),-.244+r*sin(a),.86761))
            flat_line(b,pts,.00346,self.ink,1.112,lambda i,x,y:.576+.289*cos(i*.538))
        for j in range(21):
            t=R.uniform(0.,1.)
            x=-.374+.242*t+R.uniform(-.021,.019)
            y=-.194+.048*t+R.uniform(-.023,.021)
            r=R.uniform(.00047,.00261) if j else .0058
            bead(b,(x,y,.86753),r*.82,r,.000377,self.pool,R.uniform(.613,1.263),R,8)
        # Fine scoring near the wrist and the brass candle foot.
        for x0,y0,h,rad,n,mat in ((.21,.44,.86769,.271,19,self.hide),
                                   (-.986,.161,.85569,.156,12,'oak'),
                                   (.57,.521,.85569,.499,22,'wood'),
                                   (.643,-.454,.85569,.314,9,'oak')):
            for j in range(n):
                x=x0+R.uniform(-rad,rad);y=y0+R.uniform(-.028,.029)
                a=R.uniform(-.536,.574)
                d=R.uniform(.014,.092)
                pts=[(x+d*cos(a)*i/7,y+d*sin(a)*i/7+.00032*cos(i),h) for i in range(8)]
                flat_line(b,pts,R.uniform(.00024,.00118),mat,R.uniform(.369,.928),
                          lambda i,x,y:.088+.83*sin(pi*i/7))
        for x,y,w in ((-.878,.033,.0069),(-.84,.102,.0024),(-.859,.043,.00216),
                      (-.811,.084,.0048),(-.854,.05,.0017),(-.825,.115,.0021)):
            bead(b,(x,y,.85558),w,w*.858,w*.571,self.wax,.934,R)

    def closed_book(self,j):
        b=self.b;R=self.r
        leather=self.hide
        stain=((.894,.861,.803),(.379,2.066,3.234),(1.652,.891,.937))[j]
        for z in (.006,.068):
            b.box((0,0,z),(.363,.459,.013),leather,bevel=.004,tint=stain)
        b.box((-.171,0,.037),(.045,.457,.077),leather,bevel=.012,tint=stain)
        count=21 if self.fine else 7
        b.box((0,0,.037),(.331,.434,.055),self.paper,tint=.651)
        for k in range(count):
            t=k/count
            h=.05/count
            w=R.uniform(.334,.338)
            d=R.uniform(.436,.442)
            tint=R.uniform(.561,.941)
            b.box((0,R.uniform(-.00082,.00093),.012+h*(k+.5)),(w,d,h*.954),self.paper,
                  bevel=.00031 if self.fine else 0.,tint=(tint,tint*.954,tint*.91))
        for k in (-1,1):
            b.box((-.177,k*.137,.036),(.041,.031,.074),self.gilt,bevel=.003,tint=.87)
            b.box((0,k*.192,.075),(.314,.0051,.0017),self.gilt,tint=.662)
            b.box((k*.157,0,.075),(.0051,.388,.0017),self.gilt,tint=.709)
            b.box((.161,k*.208,.076),(.041,.042,.006),self.gilt,bevel=.002,tint=.847)
            if self.fine:
                for s in (-1,1):
                    b.ball((.161+s*.011,k*.208,.0791),(.0022,.0022,.00081),self.gilt,n=7,rings=4)
                for z in (.023,.045):
                    b.cyl((-.201,k*.137,z),(-.197,k*.137,z),.00216,self.gilt,n=7)
                b.box((0,k*.176,.07467),(.282,.00173,.00073),leather,tint=.486)
                b.box((k*.14,0,.07467),(.00173,.354,.00073),leather,tint=.486)
        if self.fine and j==2:
            # Blind-tooled rosette and a softened gilt impression.
            for i in range(3):
                a=i*tau/3-pi*.5
                x=.0231*cos(a);y=.0231*sin(a)
                ring(b,x,y,.07473,.0204,.00153,leather,.526,n=29)
                ring(b,x,y,.07473,.0167,.00069,self.gilt,.614,n=21)
            for radius,col in ((.0537,.617),(.06,.486)):
                ring(b,0,0,.07468,radius,.00106,leather,col,n=41)
            for k in (-1,1):
                for s in (-1,1):
                    pts=[(k*(.14-.039*(1.-sin(pi*i/34))),
                          s*(.176-.039*(1.-cos(pi*i/34))),.07483) for i in range(18)]
                    flat_line(b,pts,.00182,leather,.613)
                    ring(b,k*.119,s*.155,.07471,.00471,.00112,self.gilt,.648,n=13)
            for j in range(13):
                x=R.uniform(-.129,.119);y=R.uniform(-.153,.153)
                flat_line(b,[(x,y,.07472),(x+R.uniform(.012,.026),y+.0041,.07472)],
                          .000844,leather,.61)
