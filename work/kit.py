"""Metric batched meshing, local projection, and instancing for the walled district."""
import math
from contextlib import contextmanager
from functools import lru_cache
from itertools import product
from math import sin, cos, pi
import bpy
import numpy as np
from mathutils import Matrix, Vector, Euler, Quaternion
import materials

Z = Vector((0, 0, 1))
TIMBERS = {'timber', 'wood', 'oak', 'char', 'shutter', 'russet', 'paint', 'bark', 'rope', 'dockoak'}
COLOR = 'Patina'

def group(name):
    if name is None:
        return bpy.context.scene.collection
    if not isinstance(name, str):
        return name
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col

def matrix(rot):
    if isinstance(rot, Matrix):
        return rot.to_3x3()
    if isinstance(rot, (Quaternion, Euler)):
        return rot.to_matrix()
    if isinstance(rot, (float, int)):
        return Matrix.Rotation(rot, 3, 'Z')
    return Euler(tuple(rot), 'XYZ').to_matrix()

def triple(s):
    return (s, s, s) if isinstance(s, (int, float)) else tuple(s)

def instance(data, name, collection=None, loc=(0,0,0), rot=0, scale=(1,1,1)):
    ob = bpy.data.objects.new(name, data)
    ob.location = loc
    if isinstance(rot, (int, float)):
        ob.rotation_euler.z = rot
    else:
        ob.rotation_euler = matrix(rot).to_euler()
    ob.scale = triple(scale)
    group(collection).objects.link(ob)
    return ob

# For chamfered cuboids: three points at each original corner. Construct the 
# six main rectangles, twelve edge strips and eight closing triangles once.
SIGNS = tuple(product((-1, 1), repeat=3))
BOX_FACES = ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))

def _chamfer_faces():
    faces = []
    for i, face in enumerate(BOX_FACES):
        faces.append(tuple(v*3+i//2 for v in face))
    for a in range(3):
        b,c = (a+1)%3,(a+2)%3
        for k,corner in enumerate(SIGNS):
            if corner[a] == 1:
                continue
            other = k + (1<<(2-a))
            strip = (k*3+b, other*3+b, other*3+c, k*3+c)
            faces.append(strip if corner[b]*corner[c]==-1 else strip[::-1])
    for k,(x,y,z) in enumerate(SIGNS):
        face = tuple(range(3*k,3*k+3))
        faces.append(face if x*y*z==1 else face[::-1])
    return tuple(faces)

CHAMFER_FACES = _chamfer_faces()

@lru_cache(maxsize=128)
def _circle(n):
    return [(cos(i*2*pi/n),sin(i*2*pi/n)) for i in range(n)]

@lru_cache(maxsize=128)
def _sides(n):
    return [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]

def frame(tangent):
    if abs(tangent.z) > .99999:
        u = Vector((1,0,0))
        u = (u-u.dot(tangent)*tangent).normalized()
    else:
        u = Z.cross(tangent).normalized()
    return u, tangent.cross(u)

class Batch:
    def __init__(self):
        self.verts = []
        self.local = []
        self.faces = []
        self.mats = {}
        self.slots = []
        self.tints = []
        self.smooth = []
        self.uvs = []
        self._xf = None
        self._flip = False

    @contextmanager
    def transform(self, loc=(0,0,0), rot=0, scale=(1,1,1)):
        prev,flip = self._xf,self._flip
        xf = Matrix.Translation(Vector(loc)) @ (matrix(rot) @ Matrix.Diagonal(Vector(triple(scale)))).to_4x4()
        self._xf = xf if prev is None else prev @ xf
        self._flip = self._xf.to_3x3().determinant() < 0
        try:
            yield self
        finally:
            self._xf,self._flip=prev,flip

    def _put(self, verts, faces, mat, tint, smooth, uvs=None, local=None):
        start,first = len(self.verts),len(self.faces)
        vs = list(verts)
        self.local.extend(vs if local is None else local)
        if self._xf is None:
            self.verts.extend(vs)
        else:
            self.verts.extend(self._xf @ Vector(v) for v in vs)
        if self._flip:
            self.faces.extend(tuple(start+j for j in reversed(f)) for f in faces)
        else:
            self.faces.extend(tuple(start+j for j in f) for f in faces)
        count = len(self.faces)-first
        if uvs is not None:
            self.uvs.append((start, start+len(vs), list(uvs)))
        self.slots.extend([self.mats.setdefault(mat,len(self.mats))]*count)
        self.tints.extend([triple(tint)[:3]]*count)
        self.smooth.extend([bool(smooth)]*count)

    def mesh(self, verts, faces, mat, tint=1, uvs=None, smooth=False):
        self._put(verts,faces,mat,tint,smooth,uvs)

    def face(self, points, mat, tint=1, uv=None, smooth=False):
        points=list(points)
        if len(points)>=3:
            self._put(points,[range(len(points))],mat,tint,smooth,uv)

    def box(self, center, size, mat, rot=0, bevel=0, tint=1):
        h = [abs(d)*.5 for d in size]
        if min(h)<1.e-7:
            return
        c = Vector(center)
        # The origins of neighboring blocks differ so fine textures do not
        # repeat from an identical grain cut on each board or stone.
        b = min(bevel,min(h)*.86)
        if b>1.e-6:
            x,y,z=h
            points = [Vector(p) for i,j,k in SIGNS for p in (
                (i*x,j*(y-b),k*(z-b)),(i*(x-b),j*y,k*(z-b)),(i*(x-b),j*(y-b),k*z))]
            faces=CHAMFER_FACES
        else:
            points=[Vector((i*h[0],j*h[1],k*h[2])) for i,j,k in SIGNS]
            faces=BOX_FACES
        if rot:
            rotation=matrix(rot)
            verts=[c+rotation@p for p in points]
        else:
            verts=[c+p for p in points]
        if mat in TIMBERS:
            a=h.index(max(h))
            u,v=(a+1)%3,(a+2)%3
            off=(c.x+c.y*.378,c.y-c.z*.48,c.z+c.x*.62)
            local=[(p[u]+off[0],p[v]+off[1],p[a]+off[2]) for p in points]
        elif rot:
            local=[c+p for p in points]
        else:
            local=None
        self._put(verts,faces,mat,tint,False,local=local)

    def beam(self, a, b, width, depth, mat, bevel=0, tint=1):
        a,b=Vector(a),Vector(b)
        direction=b-a
        if direction.length<.00001:
            return
        axis=direction.normalized()
        u,v=frame(axis)
        self.box((a+b)*.5, (width,depth,direction.length),mat,Matrix((u,v,axis)).transposed(),bevel,tint)

    def cyl(self, a, b, radius, mat, n=10, r2=None, tint=1, caps=True, smooth=False):
        a,b=Vector(a),Vector(b)
        if (b-a).length_squared<1.e-12:
            return
        u,v=frame((b-a).normalized())
        if r2 is None:
            r2=radius
        n=max(3,n)
        loop=[u*x+v*y for x,y in _circle(n)]
        verts=[a+p*radius for p in loop]+[b+p*max(.00001,r2) for p in loop]
        faces=_sides(n)
        if caps:
            faces=faces+[tuple(reversed(range(n))),tuple(range(n,2*n))]
        if mat in TIMBERS:
            local=[(p.dot(u),p.dot(v),height) for height,r in ((a.z,radius),(a.z+(b-a).length,r2)) for p in (d*r for d in loop)]
        else:
            local=None
        self._put(verts,faces,mat,tint,smooth,local=local)
        if smooth and caps:
            self.smooth[-2:]=[False,False]

    def ball(self, center, radii, mat, n=10, rings=6, tint=1, rot=0):
        rx,ry,rz=triple(radii)
        n,rings=max(3,n),max(2,rings)
        verts=[(0,0,-rz)]
        faces=[]
        for j in range(1,rings):
            phi=j*pi/rings
            verts.extend((rx*x*sin(phi),ry*y*sin(phi),-rz*cos(phi)) for x,y in _circle(n))
            if j>1:
                off=1+(j-2)*n
                faces.extend(tuple(k+off for k in f) for f in _sides(n))
        end=len(verts)
        verts.append((0,0,rz))
        for i in range(n):
            faces.append((0,1+(i+1)%n,i+1))
            faces.append((end,end-n+i,end-n+(i+1)%n))
        c=Vector(center)
        if rot:
            rotation=matrix(rot)
            verts=[c+rotation@Vector(p) for p in verts]
        else:
            verts=[c+Vector(p) for p in verts]
        self._put(verts,faces,mat,tint,True)

    def rope(self, points, radius, mat, n=6, tint=1):
        pts=[]
        for p in points:
            if not pts or (Vector(p)-pts[-1]).length>1.e-5:
                pts.append(Vector(p))
        if len(pts)<2:
            return
        verts,faces=[],[]
        u=None
        for i,p in enumerate(pts):
            tangent=pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]
            tangent.normalize()
            if u is None or abs(u.dot(tangent))>.999:
                u,v=frame(tangent)
            else:
                v=tangent.cross(u).normalized()
                u=v.cross(tangent).normalized()
            verts.extend(p+radius*(u*x+v*y) for x,y in _circle(n))
            if i>0:
                off=n*(i-1)
                faces.extend(tuple(k+off for k in f) for f in _sides(n))
        faces.extend([tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))])
        self._put(verts,faces,mat,tint,True)

    def _project_uv(self, indices, starts, lengths):
        p=np.asarray(self.local,dtype=np.float32)
        n=np.cross(p[indices[starts+1]]-p[indices[starts]],p[indices[starts+2]]-p[indices[starts]])
        n/=np.maximum(1.e-15,np.linalg.norm(n,axis=1))[:,None]
        axis=np.zeros_like(n)
        axis[:,0],axis[:,1]=-n[:,1],n[:,0]
        axis[np.abs(n[:,2])>.99995]=[1,0,0]
        axis/=np.maximum(1.e-15,np.linalg.norm(axis,axis=1))[:,None]
        v=np.cross(n,axis)
        basis=np.stack((axis,v),axis=1)
        uv=np.einsum('ijk,ik->ij',basis.repeat(lengths,axis=0),p[indices])
        if self.uvs:
            custom=np.full((len(p),2),np.nan,np.float32)
            for i,j,values in self.uvs:
                custom[i:j]=values
            mask=np.isfinite(custom[indices,0])
            uv[mask]=custom[indices[mask]]
        return uv

    def data(self, name):
        mesh = bpy.data.meshes.new(name)
        if not self.faces:
            return mesh
        for mat in self.mats:
            mesh.materials.append(materials.get(mat) if isinstance(mat,str) else mat)
        lengths=np.fromiter(map(len,self.faces),dtype=np.int32,count=len(self.faces))
        starts=np.cumsum(lengths,dtype=np.int32)-lengths
        indices=np.fromiter((i for f in self.faces for i in f),dtype=np.int32,count=int(lengths.sum()))
        verts=np.asarray(self.verts,dtype=np.float32)
        mesh.vertices.add(len(verts))
        mesh.vertices.foreach_set('co',verts.ravel())
        mesh.loops.add(len(indices))
        mesh.loops.foreach_set('vertex_index',indices)
        mesh.polygons.add(len(self.faces))
        mesh.polygons.foreach_set('loop_start',starts)
        mesh.update(calc_edges=True)
        mesh.polygons.foreach_set('material_index',np.asarray(self.slots,np.int32))
        mesh.polygons.foreach_set('use_smooth',np.asarray(self.smooth,np.bool_))
        tint=mesh.attributes.new(COLOR,'FLOAT_VECTOR','FACE')
        tint.data.foreach_set('vector',np.asarray(self.tints,np.float32).ravel())
        uvs=self._project_uv(indices,starts,lengths)
        mesh.uv_layers.new(name='Metres',do_init=False).uv.foreach_set('vector',uvs.ravel())
        mesh.update()
        return mesh

    def finish(self, name, collection=None, loc=(0,0,0), rot=0, scale=(1,1,1)):
        return instance(self.data(name),name,collection,loc,rot,scale)
