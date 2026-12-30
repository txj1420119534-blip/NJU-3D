"""Package the Gulou VI campus viewer as one local, offline HTML document.

All map, pose and render data are embedded. This file uses no network loaders,
service workers, storage permissions, external fonts or CDN libraries.
"""
from pathlib import Path
import sys,json,argparse,base64,hashlib,struct,zlib
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from geometry6 import Stage
from travelling6 import digest
from exchange6 import buildings
from rider6 import load_rig


def read(p):return json.loads(p.read_text('utf8'))


def catalogue(src):
    z=zlib.decompressobj()
    with src.open('rb') as f:
        block=z.decompress(f.read(1048576),4096)
        n=struct.unpack_from('<I',block,8)[0]
        if block[:8]!=b'GULOU6V2' or n>6000000:raise ValueError('Header')
        if len(block)<n+32:
            block+=z.decompress(z.unconsumed_tail+f.read(1000000),n+32-len(block))
    return json.loads(block[32:32+n])


def source_parts(s,world):
    db=buildings(s)
    labels=list(db.keys())
    if not labels==[x['asset'] for x in world['buildings']]:raise ValueError('Location order')
    number={name:i+2 for i,name in enumerate(labels)}
    owners=[]
    for part in world['mesh']:
        i=part['key']
        if (part['label']!=s.parts[i]['name'] or len(owners)!=part['at']
                or len(s.users[i])!=part['instances']):raise ValueError('Stage changed')
        owners.extend(number.get(s.objects[j][0],1) for j in s.users[i])
    if set(owners)!={1,*number.values()}:raise ValueError('Missing roots')
    return owners


def special(root):
    # The arms, wheels and clothing are kept as separate rigid meshes.
    # Re-index corners with their per-face colour, then store paired
    # transforms in frame order for the director's view.
    meta,v,parts,t,rgb,poses=load_rig(root/'rider.bin')
    if 'drive' in meta:
        # Thousands of near-identical linear swatches. Re-index at a
        # perceptual precision higher than 8-bit before packing corners.
        if len(meta['parts'])!=121 or np.min(np.diff(parts.astype(int)))<0:
            raise ValueError('Drive vertex order')
        rgb=(np.rint(np.sqrt(rgb)*1023.)/1023.)**2
    tints,ix=np.unique(rgb,axis=0,return_inverse=True)
    meshes=[]
    for i,label in enumerate(meta['parts']):
        vertices=np.flatnonzero(parts==i)
        keep=parts[t[:,0]]==i
        tri=t[keep]-int(vertices[0])
        groups,inv=np.unique(np.column_stack((tri.reshape(-1),np.repeat(ix[keep],3))),
                             axis=0,return_inverse=True)
        points=np.column_stack((v[vertices[groups[:,0]]],groups[:,1]))
        meshes.append([label,points.astype('<f4'),inv.astype('<u4').ravel()])
    pose=poses[:,:,:3,:4].astype('<f4')
    packed=[struct.pack('<5I',meta['rollin'],meta['stop'],len(meshes),len(tints),meta['triangles']),
            tints.astype('<f4').tobytes(),pose.tobytes()]
    for label,p,f in meshes:
        packed.extend((struct.pack('<2I',len(p),len(f)),p.tobytes(),f.tobytes()))
    data=b''.join(packed)
    return zlib.compress(data,6)


def projector(cut,s,rig):
    lamp=cut/'lamp'
    manifest=read(lamp/'projection.json')
    if manifest['track']!=rig['hash'] or manifest['projection']!=digest(lamp/'slides.bin'):
        raise ValueError('Projector timing')
    data=(lamp/'slides.bin').read_bytes()
    index,w,h,start,change,stop=struct.unpack_from('<6I',data,8)
    if (data[:8]!=b'SLIDES06' or s.objects[index][1]!='gulou_bld_chapel_screen_02'
            or not start<change<stop<=rig['frames']):raise ValueError('Slide format')
    pixels=np.frombuffer(data,dtype='<f4',offset=88).reshape(2,h,w,3)
    picture=np.rint(255*np.sqrt(np.clip(pixels,0,1))).astype(np.uint8)
    return zlib.compress(data[:88]+picture.tobytes(),6)


def assemble(opt,*,model=None):
    rig=read(opt.cut/'edit.json')
    earth=read(opt.nav.with_suffix('.json'))
    static=read(opt.render.with_suffix('.json'))
    rider=read(opt.bike/'rider.json')
    gust=read(opt.wind/'gust.json')
    if not {rig['hash']}=={static['camera'],earth['camera'],rider['track'],
                             gust['script'],digest(opt.cut/'camera.txt')}:
        raise ValueError('Inconsistent takes')
    if (static['sha256']!=digest(opt.render) or earth['sha256']!=digest(opt.nav)
            or gust['flight']!=digest(opt.wind/'drop.txt')):raise ValueError('Mismatched bake')
    if any(v['blocked'] for v in earth['paths'].values()):
        raise ValueError('Blocked walking sample')
    world=catalogue(opt.render)
    s=Stage(opt.src) if model is None else model
    if model is not None and (world.get('additions')!=model.additions or
            model.additions['walkable']!=digest(opt.src/'survey.geo') or
            model.additions['bike']!=rider['rider']):
        raise ValueError('A different photographic edition has been baked')
    owners=source_parts(s,world)
    if len(owners)!=static['instances']:raise ValueError('Instance map')
    views=read(opt.landings)
    if (views['camera']!=rig['hash'] or views['geometry']!=static['sha256']
            or views['nav']!=earth['sha256'] or views['survey']!=digest(opt.src/'survey.geo')):
        raise ValueError('Rebuild the entrance views against this geometry')
    doors=[]
    for b,v in zip(world['buildings'],views['selection'],strict=True):
        if (b['asset']!=v['asset'] or not v['clear'] or not v['direct']
                or len(v['view'])!=6 or not np.isfinite(v['view']).all() or v['view'][5]!=21):
            raise ValueError('Bad approach for '+b['asset'])
        doors.append([round(t,6) for t in v['view'][:5]])
    folder=HERE/'viewer6'
    code=(folder/'frame.html').read_text('utf8')
    style=(folder/'layout.css').read_text('utf8')
    def block(key,x):
        nonlocal code
        token='{{'+key+'}}'
        if code.count(token)!=1:raise ValueError(key)
        code=code.replace(token,x)
    def syntax(path):return (folder/path).read_text('utf8').strip()
    script='\n\n'.join(syntax(n) for n in
        ('read.js','engine.js','raster.js','tour.js','controls.js','plan.js','main.js'))
    if script.count("'§DOORS§'")!=1:raise ValueError('Missing entrance data')
    script=script.replace("'§DOORS§'",json.dumps(doors,separators=(',',':')))
    for tag,name in [('VOXEL_VS','surface.vert'),('VOXEL_FS','surface.frag'),('FAST_FS','navigation.frag'),
                     ('FULL_VS','full.vert'),('TONE_FS','tone.frag')]:
        glsl=syntax(name)
        marker="'§"+tag+"§'"
        if script.count(marker)!=1:raise ValueError('Missing shader '+name)
        script=script.replace(marker,json.dumps(glsl))
    block('STYLE',style)
    block('CODE',script)
    def b64(data):return base64.b64encode(data).decode('ascii')
    block('BICYCLE',b64(special(opt.bike)))
    block('LAMP',b64(projector(opt.cut,s,rig)))
    block('GUST',b64(zlib.compress((opt.wind/'drop.txt').read_bytes(),7)))
    block('PICK',b64(bytes(owners)))
    block('FLOOR',b64(opt.nav.read_bytes()))
    block('MESH',b64(opt.render.read_bytes()))
    with opt.out.open('xb') as f:f.write(code.encode('utf8'))
    print(opt.out,opt.out.stat().st_size,digest(opt.out))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('src','cut','render','nav','wind','bike','out'):p.add_argument(k,type=Path)
    p.add_argument('--landings',required=True,type=Path)
    assemble(p.parse_args())
