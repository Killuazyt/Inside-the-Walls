"""Ballistic spouts with velocity-dependent section, spray, and traveling disturbances."""
from math import tau,pi,cos,sin,sqrt,hypot,atan2,exp
from mathutils import Vector
import bpy
import numpy as np

FIELDS={}
JET_MOD='Jet flight | Ballistic droplets'
_BIRTH,_VELOCITY,_CLOCK,_DROP=('Jet origin','Jet tangent','Jet times','Jet section')
_G=9.81

def _flight(b,start,p,v,s,life,phase,check_bronze=False):
    """Keep the original ball and RNG stream as the still, rig only its existing vertices."""
    if not hasattr(b,'_flights'):b._flights=[]
    if b._xf is not None:
        p=b._xf @ Vector(p)
        v=b._xf.to_3x3() @ Vector(v)
    b._flights.append((start,len(b.verts),tuple(p),tuple(v),s,life,phase,check_bronze))

def _first_contact(tree,p,v,life):
    # The high plume falls around a flared bronze pedestal. Intersect its
    # actual facets once at build time. The chord error is below 0.6 mm.
    p,v=Vector(p),Vector(v)
    a=p
    dt=life/40
    for k in range(1,41):
        t=dt*k
        b=p+v*t
        b.z-=_G*t*t*.5
        chord=b-a
        distance=tree.ray_cast(a,chord,chord.length)[3]
        if distance is not None:
            return t-dt*(1.-distance/chord.length)
        a=b
    return life

def _attributes(mesh,b):
    # Vertex order of a three-ring kit.Batch.ball, with the poles along the
    # instantaneous direction of flight. Unmarked vertices bypass Set Position.
    shells={}
    data=np.zeros((4,len(mesh.vertices),3),np.float32)
    bronze=None
    if 'copper' in b.mats and any(f[-1] for f in b._flights):
        from mathutils.bvhtree import BVHTree
        shell=[f for f,i in zip(b.faces,b.slots) if i==b.mats['copper']]
        bronze=BVHTree.FromPolygons(b.verts,shell)
    for start,end,p,v,s,life,phase,check in b._flights:
        if check and bronze is not None:
            life=_first_contact(bronze,p,v,life)
        # A fully contracted interval on either side of a reset exceeds a shutter
        # sample even on the scaled-down west garden copy. No returning trail.
        period=life+.071+.029*((phase*13.429)%1)
        clock=(life,period,(phase%1)*period)
        n=(end-start-2)//2
        if n not in shells:
            rings=[(sin(a)*cos(tau*k/n),sin(a)*sin(tau*k/n),-cos(a))
                   for a in (pi/3,2*pi/3) for k in range(n)]
            shells[n]=np.array([(0,0,-1),*rings,(0,0,1)],np.float32)
        data[0,start:end]=p
        data[1,start:end]=v
        data[2,start:end]=clock
        data[3,start:end]=shells[n]*s
    for name,values in zip((_BIRTH,_VELOCITY,_CLOCK,_DROP),data):
        attr=mesh.attributes.new(name,'FLOAT_VECTOR','POINT')
        attr.data.foreach_set('vector',values.ravel())

def _rig():
    """One native geometry node tree for all fountains, with per-object timing."""
    tree=bpy.data.node_groups.get(JET_MOD)
    if tree:return tree
    tree=bpy.data.node_groups.new(JET_MOD,'GeometryNodeTree')
    tree.is_modifier=True
    for io in ('INPUT','OUTPUT'):
        tree.interface.new_socket(name='Geometry',in_out=io,socket_type='NodeSocketGeometry')
    for name,initial in (('Clock scale',1.),('Time offset',0.)):
        sock=tree.interface.new_socket(name=name,in_out='INPUT',socket_type='NodeSocketFloat')
        sock.default_value=initial
    def node(kind,label,x,y,inputs=None,**props):
        n=tree.nodes.new(kind)
        n.label=label
        n.location=(219*x,249*y)
        for key,value in props.items():setattr(n,key,value)
        for key,value in (inputs or {}).items():
            if isinstance(value,bpy.types.NodeSocket):tree.links.new(value,n.inputs[key])
            else:n.inputs[key].default_value=value
        return n.outputs
    def attr(name,x,y):
        return node('GeometryNodeInputNamedAttribute',name,x,y,{'Name':name},data_type='FLOAT_VECTOR')['Attribute']
    def math(op,a,b,x,y,label):
        return node('ShaderNodeMath',label,x,y,{0:a,1:b},operation=op)[0]
    def vec(op,a,b,x,y,label):
        args={0:a}
        if b is not None:args['Scale' if op=='SCALE' else 1]=b
        return node('ShaderNodeVectorMath',label,x,y,args,operation=op)['Value' if op=='LENGTH' else 'Vector']
    controls=node('NodeGroupInput','Instance clock',0,3)
    seconds=node('GeometryNodeInputSceneTime','Physical time',0,2)['Seconds']
    tick=math('MULTIPLY',seconds,controls['Clock scale'],1,3,'Scale to model time')
    tick=math('ADD',tick,controls['Time offset'],2,3,'Instance phase')
    life,period,phase=node('ShaderNodeSeparateXYZ','Flight / cycle / offset',1,1,{0:attr(_CLOCK,0,1)})
    use=math('GREATER_THAN',life,0.,2,4,'Detached water only')
    time=math('ADD',tick,phase,3,3,'Stagger launches')
    raw=math('FLOORED_MODULO',time,period,4,3,'Local cycle')
    gap=math('SUBTRACT',period,life,2,2,'Closed interval')
    delay=math('MULTIPLY',gap,.5,3,2,'Half on each side')
    age=math('SUBTRACT',raw,delay,5,3,'After reset')
    age=math('MAXIMUM',age,0.,6,3,'At emission')
    age=math('MINIMUM',age,life,7,3,'Until contact')
    remain=math('SUBTRACT',life,age,8,3,'Time to contact')
    edge=math('MINIMUM',age,remain,9,3,'Nearest endpoint')
    ramp=math('MULTIPLY',life,.048,7,4,'Fractional taper')
    ramp=math('ADD',ramp,.019,8,4,'Seconds of taper')
    fade=node('ShaderNodeMapRange','Pinch off and merge',10,4,
              {'Value':edge,'From Max':ramp},interpolation_type='SMOOTHSTEP',clamp=True)['Result']
    # p(t) = p0 + v0 t + (g t) t/2. Orient the long axis on v(t).
    v0=attr(_VELOCITY,7,1)
    gt=vec('SCALE',(0,0,-_G),age,8,2,'Velocity gained')
    vel=vec('ADD',v0,gt,9,1,'Tangent at t')
    half=vec('SCALE',gt,.5,10,2,'Half velocity gain')
    mean=vec('ADD',v0,half,11,2,'Mean velocity')
    dist=vec('SCALE',mean,age,12,2,'Displacement')
    center=vec('ADD',attr(_BIRTH,12,3),dist,13,3,'Drop centre')
    w=vec('NORMALIZE',vel,None,10,1,'Long axis')
    u=vec('CROSS_PRODUCT',(0,0,1),w,11,1,'Lateral direction')
    u=vec('NORMALIZE',u,None,12,1,'Short axis')
    v=vec('CROSS_PRODUCT',w,u,13,0,'Second short axis')
    sx,sy,sz=node('ShaderNodeSeparateXYZ','Rest section',13,-1,{0:attr(_DROP,12,-1)})
    speed=vec('LENGTH',vel,None,10,-2,'Speed')
    stretch=math('MULTIPLY',speed,.193,11,-2,'Elongation')
    stretch=math('ADD',stretch,1.13,12,-2,'Aspect ratio')
    length=math('MULTIPLY',stretch,sz,14,-2,'Length along tangent')
    dx=vec('SCALE',u,sx,14,1,'Across')
    dy=vec('SCALE',v,sy,14,0,'Across')
    dz=vec('SCALE',w,length,15,-2,'Along')
    uv=vec('ADD',dx,dy,15,1,'Cross section')
    area=math('DIVIDE',1.63,stretch,14,-3,'Constant drop volume')
    radius=node('ShaderNodeMath','Radial contraction',15,-3,{0:area},operation='SQRT')[0]
    uv=vec('SCALE',uv,radius,16,0,'Preserve volume')
    offset=vec('ADD',uv,dz,17,1,'Oriented drop')
    offset=vec('SCALE',offset,fade,18,2,'Zero radius at reset')
    point=vec('ADD',center,offset,19,3,'Final vertex')
    result=node('GeometryNodeSetPosition','Isolated droplets',20,4,
                {'Geometry':controls['Geometry'],'Selection':use,'Position':point})
    node('NodeGroupOutput','Preserve topology',21,4,{'Geometry':result['Geometry']})
    return tree

def _attach(ob):
    # Geometry modifiers are object-local, whereas shape keys belong to the
    # linked mesh. Each object needs its own clock even when it shares the keys.
    if ob.modifiers.get(JET_MOD):return
    tree=_rig()
    mod=ob.modifiers.new(JET_MOD,'NODES')
    mod.node_group=tree
    sockets=tree.interface.items_tree
    for name,value in (('Clock scale',1./sqrt(max(.001,abs(ob.scale.z)))),
                       ('Time offset',(ob.location.x*.057+ob.location.y*.021)%.494)):
        sid=sockets[name].identifier
        if hasattr(mod,'properties'):
            getattr(mod.properties.inputs,sid).value=value
        else:
            mod[sid]=value

def stamp(b,a0,offset,phase,mode):
    # Store two quadrature modes in local mesh space. No frame callbacks or external caches.
    if not hasattr(b,'_jets'): b._jets=[]
    if b._xf is not None:
        offset=b._xf.to_3x3() @ Vector(offset)
    b._jets.append((a0,len(b.verts),tuple(offset),phase,mode))

def register(b,name):
    mesh=b.data(name)
    if hasattr(b,'_jets'):
        FIELDS[mesh.name]=b._jets
    if hasattr(b,'_flights'):
        _attributes(mesh,b)
    return mesh

def spout(b,rng,p0,travel,height,drop,radius):
    dx=travel
    x0,y0,z0=p0
    def trajectory(t):
        return x0+t*dx,y0+.0061*t*sin(phi+15*t),z0+4*height*t*(1-t)-drop*t*t
    def dz(t):return 4*height-(8*height+2*drop)*t
    phi=rng.uniform(0,tau)
    incoming=hypot(dx,dz(0))
    sides=12
    slices=43
    upright=height>2 and abs(travel)<.4
    pts=[];faces=[]; keys=[]
    top=4*height/(8*height+2*drop)
    duration=sqrt(2*(4*height+drop)/_G)
    step=(top*.976 if upright else 1.005)/slices
    for j in range(slices+1):
        t=step*j
        x,y,z=trajectory(t)
        a=dz(t);v=hypot(dx,a)
        tilt=t/(slices*step)
        r=radius*min(1.72,sqrt(incoming/v))
        r*=1+(.041+.147*tilt**2)*sin(phi+36*t)-.182*tilt**4
        if upright:r*=1-.559*tilt**3
        for k in range(sides):
            ang=tau*k/sides
            rr=r*(1+(.029+.21*tilt*tilt)*sin(26*t+3*ang+phi)+.1*tilt*cos(81*t-2*ang))
            pts.append((x-rr*a/v*sin(ang),y+rr*cos(ang),z+rr*dx/v*sin(ang)))
            if j:
                q=j*sides+k; q1=j*sides+(k+1)%sides
                faces.append((q-sides,q1-sides,q1,q))
        p=phi-14*t
        keys.append(((.003*tilt,.0012*tilt+.012*tilt*tilt,.012*sin(pi*tilt)),p))
    faces.extend([tuple(reversed(range(sides))),tuple(range(slices*sides,(slices+1)*sides))])
    start=len(b.verts)
    b.mesh(pts,faces,'spray',smooth=True)
    for k,(amp,p) in enumerate(keys):
        stamp(b,start+k*sides,amp,p,0)
        m=b._jets[-1]
        b._jets[-1]=(m[0],m[0]+sides,*m[2:])
    # The impact is surrounded by an irregular crown of clear beads, then by
    # turbulent, aerated water that thins down into the surface film.
    x,y,z=trajectory(1)
    for j in range(48 if upright else 31):
        a=rng.random()*tau
        d=rng.uniform(.004,.31 if upright else .238)
        s=rng.uniform(.0033,.0183)*(1.223 if upright else 1.)
        h=max(.002,rng.uniform(-.017,.151)*(1-2.977*d))
        p=(x+d*cos(a),y+d*sin(a),z+h-.004)
        start=len(b.verts)
        b.ball(p,(s,s,s*rng.uniform(1.4,2.9)),'spray',n=6,rings=3,rot=(0,.264+1.29*d,a))
        # Impact ejecta travel radially out and back into the water. Their
        # horizontal progress is strictly positive even at the crest.
        vz=sqrt(2*_G*max(.017,.93*h))
        life=2*vz/_G
        p=(x+.12*d*cos(a),y+.12*d*sin(a),z-.004)
        v=(1.03*d*cos(a)/life,1.03*d*sin(a)/life,vz)
        _flight(b,start,p,v,s,life,(a+phi)/tau+j*.381966)
    for j in range(79 if upright else 24):
        a=rng.random()*tau
        r=rng.random()**1.61
        d=(.03+.45*r) if upright else (.007+.157*r)
        t=rng.uniform(.436 if upright else .534,.993)
        if upright and j%3==0:t=rng.uniform(.333,.651)
        x,y,z=trajectory(t)
        s=rng.uniform(.003,.024 if upright else .011)
        h=rng.uniform(-.015,.035)
        c=(x+cos(a)*d*t,y+sin(a)*d*t,z+h)
        start=len(b.verts)
        b.ball(c,(s,s,s*min(3.37,1.346+abs(dz(t))*.47)),'spray',
            n=6 if s>.013 else 5,rings=3,rot=(0,atan2(dx,dz(t)),0))
        # Release on the descending side, using the derivative of the very
        # same arc (including its slight lateral wobble) in metres/second.
        e=top+.003 if upright else max(top+.07,.398)+.24*(t-.534)/.459
        bend=dz(e)
        speed=hypot(dx,bend)
        normal=(cos(a),sin(a),0) if upright else (-bend*sin(a)/speed,cos(a),dx*sin(a)/speed)
        width=radius*min(1.72,sqrt(incoming/speed))*(.75 if upright else .97)
        emit=tuple(q+width*n for q,n in zip(trajectory(e),normal))
        scatter=.09+.99*d if upright else .04+1.67*d
        dy=.0061*(sin(phi+15*e)+15*e*cos(phi+15*e))
        vx,vy,vz=(q/duration+scatter*n for q,n in zip((dx,dy,bend),normal))
        vz=min(-.023,vz)
        life=(sqrt(vz*vz+2*_G*(emit[2]-z0+drop))+vz)/_G
        _flight(b,start,emit,(vx,vy,vz),s,life,(a+phi)/tau+j*.618034+.92*t,upright)
    if upright:
        # The nearly vertical jet breaks up at its apex. No self-intersecting
        # tube is bent back onto itself. Rivulets separate with distinct speeds.
        for n in range(5):
            a=tau*n/5+phi
            taper=rng.uniform(.31,.771)
            for q in range(9):
                t=top-.045+q*.0219*taper
                x,y,z=trajectory(t)
                v=.053+q*.017
                s=(.034-.0029*q)*rng.uniform(.72,1.1)
                start=len(b.verts)
                b.ball((x+v*cos(a),y+v*sin(a),z+v*.563),(s,s,s*1.67),'spray',n=7,rings=4,rot=(0,-.686,a))
                stamp(b,start,(.015*cos(a),.015*sin(a),.042+.002*q),phi+a-4*t,0)

def basin(b,x,y,hits,level):
    # Two oblique wind ripples, falling water dimples and concentric wave groups.
    z=level+.0029*np.sin(x*4.219+y*2.18+np.sin(.54*y))+.0037*np.cos(5.74*x-y*5.001+x*.69)
    for u,v in hits:
        edge=(abs(x-u)<1.92)&(abs(y-v)<1.92)
        r=np.hypot(x[edge]-u,y[edge]-v)
        z[edge]+=.0118*np.exp(-1.9*r)*np.cos(15.99*r)-.024*np.exp(-r*r*46)
    return z

def animate(ob,count):
    mesh=ob.data
    if mesh.attributes.get(_CLOCK) is not None:_attach(ob)
    if mesh.shape_keys:return
    raw=FIELDS.get(mesh.name)
    old=mesh.name.startswith('Workshop · Fountain')
    if not raw and not old:return
    xyz=np.empty((len(mesh.vertices),3),np.float32)
    mesh.vertices.foreach_get('co',xyz.ravel())
    x,y,z=xyz.T
    ob.shape_key_add(name='Still water')
    modes=np.zeros((4,len(x),3),dtype=np.float32)
    if raw:
        for a,b,vector,phase,w in raw:
            vec=np.asarray(vector)
            modes[w*2,a:b]=vec*cos(phase)
            modes[w*2+1,a:b]=vec*sin(phase)
    if old or mesh.name.startswith('Piazza'):
        wet=[k for k,m in enumerate(mesh.materials) if m and m.name=='water']
        selected=np.zeros(len(x),dtype=bool)
        for f in mesh.polygons:
            if f.material_index in wet:selected[np.asarray(f.vertices)]=True
        if old:
            r=np.hypot(x,y)
            branch=selected & (z>.832)
            q=np.where(branch,np.clip((r-.78)*1.86,0,1),0)
            for i in range(2):
                modes[i,:,2]+=q*.009*np.cos(28*r+i*pi/2)
                modes[i,:,1]+=.007*q*np.sin(19*r+i*pi/2)
                modes[i,:,0]+=.004*q*np.sin(19*r+i*pi/2)
        top=selected & (abs(z-(.798 if old else .905))<.044)
        for i in range(2):
            phase=i*pi/2
            a=.0037*np.sin(x[top]*11.32-y[top]*5.68+phase)
            radius=1.346 if old else 3.353
            n=4 if old else 8
            for k in range(n):
                t=tau*k/n
                d=np.hypot(x[top]-radius*cos(t),y[top]-radius*sin(t))
                a+=.0131*np.exp(-2.827*d)*np.sin(27.24*d+phase)
            modes[2+i,top,2]+=a
    for i,delta in enumerate(modes):
        shape=ob.shape_key_add(name=('Jet A','Jet B','Spray A','Spray B')[i])
        shape.data.foreach_set('co',(xyz+delta).ravel())
        shape.slider_min=-1.;shape.slider_max=1.
        period=28.468 if i<2 else 13.233
        for k in range(1,count+8,5 if i<2 else 3):
            shape.value=.96*sin(tau*k/period+(i%2)*pi/2)
            shape.keyframe_insert(data_path='value',frame=k)

