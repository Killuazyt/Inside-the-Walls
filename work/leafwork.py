"""Botanical relief for physically folded blades and terminal shoots.

All pigment, relief and cut surfaces are generated here from the same midribs.
Nothing is projected from a camera. The packed image stores numerical fields
(luminance, pigmentation, height, coverage) rather than a picture of a tree.
"""
from functools import lru_cache
from math import sin, cos, pi, tau
from random import Random
import bpy
import numpy as np
from mathutils import Vector
from materials import Graph

ROWS, COLUMNS, PIXELS = 8, 4, 256
SINGLE = {'elm': 0, 'oak': 1, 'willow': 2}
BOX, CEDAR = 6, 7

@lru_cache(None)
def coords(row, variant):
    # Zero along the midrib. Leave one texel between adjacent species.
    profile=((0,0),(-1,.5),(0,1),(1,.5)) if 3<=row<6 else (
        (0,0),(-1,.154),(-1,.878),(0,1),(1,.878),(1,.154))
    return [((variant+.5+.493*x)/COLUMNS,(row+.006+.988*y)/ROWS) for x,y in profile]

def _cell(kind, index):
    """Develop a leaf, or a lateral shoot with its own alternating young leaves."""
    rng=Random(31719+index*137+kind*733)
    R=rng.uniform
    Y,X=np.indices((PIXELS,PIXELS),dtype=np.float32)
    x=((X+.5)/PIXELS-.5)/.493
    y=((Y+.5)/PIXELS-.006)/.988
    image=np.zeros((PIXELS,PIXELS,4),dtype=np.float32)
    def blade(x0,y0,x1,y1,span,tone,species):
        # A small asymmetric bend, a centrally folding lamina, raised veins
        # branching from the cambium, brighter new growth at the exposed tip.
        w=.362 if 3<=kind<=4 else .136 if kind==5 else .453 if kind in (6,7) else .3
        dx=(x1-x0)*w
        dy=y1-y0
        L=(dx*dx+dy*dy)**.5
        # Limit evaluation to the branch being grown.
        sx=span*abs(dy)/L*1.24/w
        sy=span*abs(dx)/L*1.24
        region=np.s_[max(0,int(PIXELS*(min(y0,y1)-sy))-3):min(PIXELS,int(PIXELS*(max(y0,y1)+sy))+4),
                    max(0,int(PIXELS*(.5+.493*(min(x0,x1)-sx)))-3):min(PIXELS,int(PIXELS*(.5+.493*(max(x0,x1)+sx)))+4)]
        q=image[region]
        U=(x[region]-x0)*w
        V=y[region]-y0
        t=(U*dx+V*dy)/(L*L)
        f=np.clip(t,0.,1.)
        side=(U*dy-V*dx)/(L*span)
        arc=R(-.143,.143)*np.sin(pi*f)+R(-.09,.09)*np.sin(2*pi*f)
        side+=arc
        a=np.abs(side)
        phase=R(-2.78,2.99)
        wave=R(.71,1.18)*a
        shape=np.maximum(0.,np.sin(f*pi))
        if species==0: # double serrations, oblique base
            r=(1.123-.346*f)*shape**.567
            r*=.965+.031*np.sin(tau*(14.1*f+.18*side))+.012*np.sin(tau*30.7*f+phase)
        elif species==1: # the broad rounded lobes of a summer oak
            r=(.697+.519*f)*shape**.417
            r*=.98-.255*(.5+.5*np.sin(34.1*f+phase+.773*side))**1.83
        elif species==2: # narrow, tapering willow
            r=(1.066-.236*f)*shape**.691
            r*=.984+.015*np.sin(tau*19.4*f+phase)
        elif species==BOX: # paired boxwood leaves, round at the apex
            r=(.69+.474*f)*shape**.473
        else: # slender cypress scales
            r=(1.21-.62*f)*shape**.693
            r*=.911+.088*np.sin(tau*(10.8*f+.297*side))
        inside=(t>=0)&(t<=1)&(a<r)
        vein=np.exp(-np.square(a*23))
        finer=np.sin((9*f-.881*wave+.053*np.sin(10*f))*pi+phase)
        ridge=np.exp(-np.square(finer*4.71))
        light=np.sin(12.9*f+phase)*np.sin(13.48*side+17.7*f)
        stipple=np.sin(54*f-9.1*side)*np.sin(27.1*side+23.9*f+phase)
        edge=np.clip((a-r+.081)*12.,0.,1.)
        pigment=(.48+.18*f+.099*vein+.042*ridge+.038*light+.028*stipple
                 -.076*a+.074*edge+.058*side)*tone
        gold=R(.12,.48)+.24*f+.164*vein+.15*edge+.08*light
        height=.776-.43*a**1.28+.109*vein+.042*ridge+.042*light+.019*stipple+.053*side
        for channel,field in enumerate((pigment,gold,height)):
            q[:,:,channel][inside]=field[inside]
        q[:,:,3][inside]=1.
    if kind<3:
        center=.033+.043*index/3
        stalk=(np.abs(x)<.034)&(y<.215)&(y>=-.006)
        image[stalk]=(.643,.79,.884,1)
        blade(0,center,R(-.029,.028),.993,.308,1.,kind)
    else:
        stem=(np.abs(x)<(.031-.012*y))&(y<.876)&(y>=-.006)
        image[stem]=(.41,.756,.705,1)
        if kind<=5:
            # Pairs are staggered along the final centimetres of a branchlet.
            # The two halves are physically folded along the rachis.
            narrow=.43 if kind==5 else 1.
            rows=((.112,.34,.423,.051),(.24,.501,.781,.069),
                  (.372,.634,.632,.066),(.548,.792,.36,.047))
            for j,(u,v,d,h) in enumerate(rows):
                for side in (-1,1):
                    offset=R(-.029,.036)
                    blade(0,u+offset,side*d*R(.736,1.157),v+offset+R(-.023,.026),
                          h*narrow*R(.868,1.12),R(.701,1.182),kind-3)
            blade(0,.65,.033,.997,.067*narrow,1.164,kind-3)
            # Corners of each triangular wing are porous rather than trimmed flat.
            image[:,:,3]*=(np.abs(x)<np.maximum(.016,(1-np.abs(2*y-1))*(.948+.019*np.sin(64*y+index))))
        elif kind==BOX:
            for j in range(5):
                u=j*.124+.054
                for side in (-1,1):
                    f=u+R(-.032,.028)
                    span=.553+.293*sin(j*.793)
                    blade(0,f,side*span*R(.783,1.149),f+R(.17,.277),
                          R(.073,.106),R(.705,1.151)+.032*j,kind)
            blade(0,.653,R(-.16,.12),.993,.137,1.177,BOX)
        else:
            for j in range(8):
                u=j*.085+.043
                for side in (-1,1):
                    f=u+R(-.02,.014)
                    end=side*(.627+.176*sin(j*.588))*R(.713,1.126)
                    tip=min(.941,f+R(.188,.317))
                    blade(0,f,end,tip,R(.028,.051),R(.75,1.085)+.021*j,kind)
                    # Flattened cypress sprays overlap like scales at the tip.
                    for k in range(4):
                        origin=.161+k*.151
                        sx,sy=end*origin,f+(tip-f)*origin
                        tx=sx+R(.089,.286)*side
                        ty=sy+R(.091,.138)
                        if k%2:tx+=side*.129;ty-=.062
                        blade(sx,sy,tx,ty,R(.014,.033),R(.811,1.186),kind)
            blade(0,.622,R(-.063,.06),.996,.059,1.118,kind)
    # Avoid a spurious raised perimeter when linearly sampling height near
    # the cut edge. Preserve a completely transparent gutter at cell borders.
    source=image.copy()
    vacant=source[:,:,3]==0
    for axis in (0,1):
        for step in (-1,1):
            adjacent=np.roll(source,step,axis=axis)
            valid=vacant&(adjacent[:,:,3]>0)
            image[:,:,:3][valid]=adjacent[:,:,:3][valid]
    return np.clip(image,0,1)

def _pigments():
    name='Botany • leaf relief and venation'
    image=bpy.data.images.get(name)
    if image:return image
    width,height=PIXELS*COLUMNS,PIXELS*ROWS
    texels=np.empty((height,width,4),dtype=np.float32)
    for r in range(ROWS):
        for c in range(COLUMNS):
            texels[r*PIXELS:(r+1)*PIXELS,c*PIXELS:(c+1)*PIXELS]=_cell(r,c)
    image=bpy.data.images.new(name,width,height,alpha=True,float_buffer=False)
    image.colorspace_settings.name='Non-Color'
    image.alpha_mode='CHANNEL_PACKED'
    image.pixels.foreach_set(texels.ravel())
    image.update()
    image.pack()
    return image

def blade_material():
    """Thin leaves transmit warm light, with a slightly glaucous underside."""
    name='Canopy • summer blades'
    material=bpy.data.materials.get(name)
    if material:return material
    material=bpy.data.materials.new(name)
    material.diffuse_color=(.094,.159,.047,1)
    material.use_nodes=True
    g=Graph(material.node_tree)
    uv=g.node('TexCoord').outputs['UV']
    back=g.node('NewGeometry').outputs['Backfacing']
    old=g.node('Attribute',attribute_name='Patina').outputs['Vector']
    tint=g.mul(old,g.node('ObjectInfo').outputs['Color'])
    micro=g.node('TexImage',{'Vector':uv},'Blade pigment, relief and rim',image=_pigments(),extension='EXTEND')
    light,gold,h=g.node('SeparateXYZ',{0:micro.outputs['Color']}).outputs
    color=g.mul(tint,g.remap(light,.179,.94,.296,1.917))
    color=g.mul(color,g.mix((.87,.959,1.218),(1.147,1.043,.803),gold))
    color=g.mul(color,(1.226,1.191,1.487),back)
    normal=g.bump(h,.00317,.449)
    sheen=g.remap(light,.26,.815,.66,.418)
    surface=g.node('BsdfPrincipled',{'Base Color':color,'Normal':normal,'Roughness':sheen,
                                     'Specular IOR Level':.213,'Coat Weight':.014})
    light=g.node('BsdfTranslucent',{'Color':g.mul(color,(1.618,1.495,1.259))})
    blend=g.node('MixShader',{0:.364,1:surface.outputs[0],2:light.outputs[0]})
    alpha=g.math('GREATER_THAN',micro.outputs['Alpha'],.413)
    holes=g.node('BsdfTransparent')
    mask=g.node('MixShader',{0:alpha,1:holes.outputs[0],2:blend.outputs[0]})
    out=g.node('OutputMaterial',{'Surface':mask.outputs[0]})
    g.arrange(out)
    return material

def understory():
    """Coarse-scale shadow and dense undergrowth beneath the terminal sprays."""
    name='Canopy • shaded understory'
    m=bpy.data.materials.get(name)
    if m:return m
    m=bpy.data.materials.new(name)
    m.diffuse_color=(.032,.064,.017,1)
    m.use_nodes=True
    g=Graph(m.node_tree)
    pos=g.node('TexCoord').outputs['Object']
    leaves=g.noise(pos,25.8,2.8,.583,.38,'Trimmed foliage')
    mass=g.noise(pos,6.8,2,.491,.213,'Growth between stems')
    color=g.mul(g.node('Attribute',attribute_name='Patina').outputs['Vector'],
                g.node('ObjectInfo').outputs['Color'])
    color=g.mul(color,g.remap(mass,.254,.696,.441,1.364))
    color=g.mul(color,g.remap(leaves,.346,.68,.219,1.641))
    normal=g.bump(leaves,.062,.651)
    surface=g.node('BsdfDiffuse',{'Color':color,'Normal':normal,'Roughness':.854})
    out=g.node('OutputMaterial',{'Surface':surface.outputs[0]})
    g.arrange(out)
    return m

def shoot(b,rng,root,delta,cross,tint,row):
    """Folded terminal spray on a woody axis, tilted to expose new growth."""
    R=rng.uniform
    drag=cross.cross(delta).normalized()*delta.length*R(-.109,.072)
    arc=Vector((0,0,1))*delta.length*R(-.076,.099)
    lo=root+delta*R(.213,.379)-drag*.361
    hi=root+delta*R(.645,.799)-drag
    w=R(.659,1.08)
    v=R(.591,.99)
    b.mesh([root,lo-w*cross,hi-v*cross+arc,root+delta+arc*.473,
            hi+v*cross-arc, lo+w*cross+arc*.44],[(0,1,2,3),(0,3,4,5)],
           blade_material(),tint=tint,uvs=coords(row,rng.randrange(COLUMNS)))

def clipped_box(b,rng):
    """Continuous clipped crown with exposed stems and paired box leaves.

    The softer woody core stops well inside the final dimensions. Each shoot
    starts on one of the triangulated sides of that core, even at corners.
    """
    R=rng.uniform
    up=Vector((0,0,1))
    stations=31
    half=2.128
    for i in range(14):
        x=-1.988+i*.306
        b.cyl((x,.012,-.016),(x+R(-.09,.09),R(-.14,.14),.498),R(.027,.041),'bark',n=5,r2=.009)
    # Section in the Y-Z plane, from the planting bed up to the clipped crest.
    section=[(-.128,.076),(-.247,.158),(-.263,.351),(-.254,.533),
             (-.249,.681),(-.168,.721),(.013,.734),(.175,.722),
             (.239,.676),(.258,.521),(.261,.315),(.239,.148),(.142,.075)]
    n=len(section)
    verts=[]; faces=[]
    for i in range(stations+1):
        x=half*(i*2/stations-1)
        slope=.019*sin(3.452*x)+.014*cos(6.933*x)
        for j,(y,z) in enumerate(section):
            dx=R(-.016,.016) if 0<i<stations else 0
            verts.append(Vector((x+dx,y+R(-.028,.026),z+R(-.032,.032)+slope*z)))
            if i and j:
                k=i*n+j
                faces.extend(((k-n-1,k-1,k),(k-n-1,k,k-n)))
    for s in (0,1):
        j=stations*n*s
        for i in range(1,n-1):
            f=(j+i,j+i+1,j)
            faces.append(f[::-1] if s else f)
    b.mesh(verts,faces,understory(),tint=(.047,.094,.027))
    for tri in faces:
        a,p,q=(verts[i] for i in tri)
        normal=(p-a).cross(q-a)
        area=.5*normal.length
        normal.normalize()
        # Bias branches upwards on the flanks. Accumulate just enough extra
        # shoots at the crest to suggest recent trimming rather than a mat.
        crest=max(0.,normal.z)
        count=int(area*(219+89*crest)+rng.random())
        basal=R(.625,1.086)
        for i in range(count):
            u,v=rng.random(),rng.random()
            if u+v>1:u,v=1-u,1-v
            root=a+u*(p-a)+v*(q-a)
            axis=normal+Vector((R(-1.317,1.31),R(-.459,.627),R(-.348,1.836)))
            if axis.dot(normal)<.09:axis+=normal*.673
            if root.z<.211:axis.z=max(axis.z,.109)
            axis.normalize()
            length=R(.116,.197)*(1-.13*crest)
            if i==0 and rng.random()<.167:length*=1.192
            direction=axis*length
            width=axis.cross(Vector((R(-1,1),R(-1,1),R(-.77,1.44)))).normalized()*R(.049,.096)
            shade=basal*R(.711,1.363)*(.917+.327*root.z)
            fresh=.201*crest+.11*sin(6.37*root.x)+R(-.073,.116)
            tint=(shade*(.08+fresh*.043),shade*(.131+.063*fresh),shade*R(.023,.048))
            shoot(b,rng,root,direction,width,tint,BOX)

def cypress_spires(b,rng):
    """Ascending leaders and overlapping scale sprays, narrowing to a spire."""
    R=rng.uniform
    up=Vector((0,0,1))
    def radial(a):
        return Vector((cos(a),sin(a),0))
    def girth(f):
        return (.325+.612*sin(f*pi)**.667)*(1-f**4)
    b.cyl((0,0,-.361),(.03,0,9.516),.156,'bark',n=10,r2=.021)
    # Darker lateral branch mass, behind ascending scale leaves.
    sides=14
    verts=[];faces=[]
    for j in range(27):
        f=j/26
        for k in range(sides):
            a=(k+.417*sin(7.11*f))*tau/sides
            z=.779+8.826*f+R(-.214,.227)
            r=girth(f)*R(.577,.84)+.041
            verts.append(radial(a)*r+up*z)
            if j:
                v=sides*j
                m=v+k
                n=v+(k+1)%sides
                faces.append((m-sides,n-sides,n,m))
    b.mesh(verts,faces,understory(),tint=(.023,.058,.023))
    for j in range(163):
        f=(j+R(.03,.86))/163
        a=2.39996323*j+R(-.224,.307)
        out=radial(a)
        across=up.cross(out)
        z=.643+8.726*f
        spread=girth(f)
        height=R(.532,1.157)*(1-.45*f**5)
        p=up*z
        q=p+out*spread*R(.732,.991)+up*height*.421
        b.cyl(p,q,.018,'bark',n=3,r2=.004,caps=False)
        growth=R(.67,1.352)
        for k in range(4):
            start=p.lerp(q,R(.489,.997))
            side=across*(k/3-.5)*spread*R(.51,1.014)
            top=q+side+up*R(.262,.598)+out*R(.009,.168)*spread
            b.cyl(start,top,.008,'bark',n=3,r2=.002,caps=False)
            for i in range(8):
                t=(i+R(.1,.98))/8
                origin=start.lerp(top,t)
                h=R(.193,.436)
                delta=(up+out*R(-.104,.754)+across*R(-.887,.878)).normalized()*h
                twist=radial(a+R(.511,2.707))
                cross=(twist-delta.normalized()*twist.dot(delta.normalized())).normalized()
                width=cross*h*R(.197,.404)
                tone=growth*R(.641,1.28)*(.772+.419*t)
                tint=(tone*R(.045,.081),tone*.108,tone*R(.027,.052))
                shoot(b,rng,origin,delta,width,tint,CEDAR)
