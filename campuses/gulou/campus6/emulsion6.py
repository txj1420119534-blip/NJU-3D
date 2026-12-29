"""Create the film-only attributes from the exact triangle stream and the
packed 1919-seeded vein field. These are vertex values, never a flat photograph.
Run with the Blender Python, e.g. emulsion6.py ASSEMBLED NEW_FILE.
"""
import sys,struct,json,hashlib
from pathlib import Path
import numpy as np
import bpy


def shaders(name):
    if name.endswith('north_lamina_06'):return 1
    if name.startswith('Garden_Ivy_') and '_Stems' not in name:return 1
    if name.endswith('north_shoots_06'):return 2
    if name.startswith(('gulou_veg_grove5_tree_','gulou_veg_court6_tree_')):return 3
    if name.startswith('gulou_bld_museum_guard_'):return 4
    if name.startswith('TowerRoof') and name.endswith(('_ridge','_tile')):return 5
    if name.endswith('chapel_screen_02'):return 6
    return 0


def normals(p,t,kind):
    nn=np.zeros_like(p)
    for first in range(0,len(t),65536):
        q=t[first:first+65536]
        a,b,c=(p[q[:,i]] for i in range(3))
        v=np.cross(b-a,c-a)
        v*=1/np.maximum(1e-13,np.linalg.norm(v,axis=1,keepdims=True))
        # Corner-angle weighting prevents a long twig or thin ceramic triangle
        # from pulling the adjacent vertex into the same shading normal.
        for i in range(3):
            x=p[q[:,(i+1)%3]]-p[q[:,i]]
            y=p[q[:,(i+2)%3]]-p[q[:,i]]
            w=np.arctan2(np.linalg.norm(np.cross(x,y),axis=1),(x*y).sum(axis=1))
            np.add.at(nn,q[:,i],v*w[:,None])
    return nn/np.maximum(1e-13,np.linalg.norm(nn,axis=1,keepdims=True))


def fresh_uv(t,n,slots,blade):
    # Fan indices of the new trailing vines run from a shared heart to the
    # two points on the outline. Mark stems and thin relief lines separately.
    uv=np.full((n,2),-2.,dtype='f')
    side=[(.211,-.632),(.486,-.593),(.659,-.452),(.734,-.136),(.646,-.168),
          (.968,.273),(.989,.381),(.648,.356),(.474,.267),(.511,.451),(.418,.427),
          (.283,.801),(.234,.783)]
    loop=np.array([(0,-.437),*side,(0,1.207),*((-a,b) for a,b in reversed(side))])
    work=t[blade[slots]]
    centres,counts=np.unique(work[:,0],return_counts=True)
    if not set(map(int,counts))<={18,28}:raise ValueError(('Blade fan',np.unique(counts)))
    for k,edge in [(28,loop),(18,loop[[0,1,2,4,5,7,9,10,12,14,16,18,19,21,23,24,26,27]])]:
        x,y=np.vstack([(0.,-.058),edge]).T
        ids=centres[counts==k,None]+np.arange(k+1)
        uv[ids]=np.column_stack([(.5+x/2.4),(1.5-y)/2.4])
    return uv


def fetch(folder,table):
    with bpy.data.libraries.load(str((folder/'north.blend').resolve()),link=False) as (a,b):
        b.meshes=[m['name'] for m in table['meshes'] if shaders(m['name'])==1]
        if 'Garden_leaf_veins' not in a.images:raise ValueError(('Missing vein texture',list(a.images)[:6]))
        b.images=['Garden_leaf_veins']
    image=b.images[0]
    if not image.packed_file or tuple(image.size)!=(256,256):raise ValueError('Packed vein field')
    out=np.empty(256*256*4,'f')
    image.pixels.foreach_get(out)
    field=out.reshape(256,256,4)[:,:,0]
    if np.ptp(field)<.25:raise ValueError('No vein detail')
    return {m.name:m for m in b.meshes},np.ascontiguousarray(field)


def materials(scene,out):
    meta=json.loads((scene/'survey.parts.json').read_text())
    mesh,vein=fetch(scene,meta)
    blade=np.array(['heritage06_leaf_' in m['label'] and 'leaf_vein' not in m['label'] for m in meta['materials']])
    dest=out.open('xb')
    kinds=[shaders(m['name']) for m in meta['meshes']]
    def ui(*a):dest.write(struct.pack('<'+'I'*len(a),*a))
    with dest,(scene/'survey.geo').open('rb') as f:
        n,r=struct.unpack('<II',f.read(8))
        if (n,r)!=(len(kinds),len(meta['instances'])):raise ValueError('Geometry mismatch')
        ui(0x24660108,n,r)
        vein.tofile(dest)
        for i,(kind,row) in enumerate(zip(kinds,meta['meshes'])):
            nv,nt,wind=struct.unpack('<III',f.read(12))
            if (nv,nt)!=(row['vertices'],row['faces']):raise ValueError('Mesh mismatch')
            ui(kind,nv,nt)
            if kind in (0,6):
                f.seek(nv*12+nt*16,1)
                continue
            p=np.fromfile(f,'<f4',nv*3).reshape(-1,3)
            t=np.fromfile(f,'<i4',nt*3).reshape(-1,3)
            slots=np.fromfile(f,'<i4',nt)
            norm=normals(p,t,kind)
            np.rint(np.clip(norm,-1,1)*32767).astype('<i2').tofile(dest)
            if kind==1:
                m=mesh[row['name']]
                if len(m.vertices)!=nv or len(m.loops)!=nt*3:raise ValueError(('UV mesh',row['name']))
                loops=np.empty(3*nt,'i')
                m.loops.foreach_get('vertex_index',loops)
                if not np.array_equal(loops.reshape(-1,3),t):raise ValueError(('Triangle order',row['name']))
                data=np.empty(6*nt,'f')
                m.uv_layers['Blade'].data.foreach_get('uv',data)
                uv=np.empty((nv,2),'f')
                uv[loops]=data.reshape(-1,2)
                if not np.array_equal(uv[loops],data.reshape(-1,2)):raise ValueError('UV seam inside leaf')
            if kind==2:uv=fresh_uv(t,nv,slots,blade)
            if kind in (1,2):
                if not np.isfinite(uv).all():raise ValueError('Bad UV')
                np.rint(np.clip(uv,-1,1)*32767).astype('<i2').tofile(dest)
    with out.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    print('Shading attributes',len(kinds)-kinds.count(0),'of',n,'meshes',out.stat().st_size,digest,flush=True)


if __name__=='__main__':materials(*map(Path,sys.argv[1:]))
