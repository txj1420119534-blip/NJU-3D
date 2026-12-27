"""Verify and index the campus-03 release. Use only the completed, unmodified renders."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re

from PIL import Image

HERE=Path(__file__).resolve().parent
SPECIAL={'tower','grass','doorway','across','hankou','hankou_after'}
def read(p):
    return json.loads(p.read_text())

def sha(p):
    with p.open('rb') as fp:
        return hashlib.file_digest(fp,'sha256').hexdigest()

def record(p):
    return dict(bytes=p.stat().st_size,sha256=sha(p))

def require(value,key):
    if not value:raise ValueError(str(key))

def collect(folder):
    campus=read(folder/'campus.json')
    require(campus['edition']=='campus-03','edition')
    totals=dict(meshes=0,base_triangles=0,cameras=0,material_blocks=0,added_base_triangles=0,
                entrance_probes=0,basement_probes=0,floor_probes=len(campus['floor_axis_m']))
    for ob in campus['linked'].values():
        totals['meshes']+=ob['meshes']
        totals['base_triangles']+=ob['triangles']
        totals['entrance_probes']+=len(ob['approach_local_xy_world_z'])
        totals['basement_probes']+=ob['basement_clear_probes']
    files={'campus.blend':record(folder/'campus.blend')}
    require(files['campus.blend']['bytes']==campus['campus_bytes'],'campus size')
    finishes=set()
    fittings=set()
    for rel in campus['relative_libraries']:
        name=rel.removeprefix('//')
        require(name in {'north.blend','east.blend','west.blend','hall.blend','quads.blend','museum.blend'},name)
        craft=read(folder/(Path(name).stem+'-craft.json'))
        files[name]=record(folder/name)
        require(files[name]['sha256']==craft['sha256'],name)
        totals['cameras']+=len(craft['unchanged_cameras'])
        totals['material_blocks']+=len(craft['finishes'])
        finishes.update(craft['finishes'].values())
        for k,ob in craft['additions'].items():
            require(ob['uv']=='UV0' and ob['base_triangles']>0,k)
            fittings.add(k)
            totals['added_base_triangles']+=ob['base_triangles']
    require(len(files)==7 and len(fittings)==11 and len(campus['linked'])==11,'missing libraries')
    totals['finish_types']=sorted(finishes)
    shot=read(folder/'shot.json')
    coords=[row[:3] for row in shot['poses']]
    require(len(coords)==912 and shot['fps']==24,'camera timebase')
    lengths=[math.dist(a,b) for a,b in zip(coords,coords[1:])]
    route=dict(path_m=round(sum(lengths),4),maximum_speed_m_s=round(max(lengths)*24,4),
               peak_z_m=round(max(p[2] for p in coords),4),frames=len(coords),fps=shot['fps'],
               keyframes_sha256=sha(folder/'poses.txt'))
    return dict(edition='campus-03',base='8da0bea',blender=campus['blender'],files=files,linked=totals,travel=route)

def shots(folder):
    old=read(HERE.parents[2]/'docs/evidence/campus-02/manifest.json')['views']
    keys=set(old)-{'closed','west_morning'}
    views={}
    v=folder/'views'
    for k in sorted(keys|SPECIAL):
        p=v/(k+'.png')
        rec=read(p.with_suffix('.json'))
        require(rec['engine']=='CYCLES' and rec['camera']==k,k)
        if k in keys:
            for attr in ('pose','pixels','seed','samples','engine'):
                require(rec[attr]==old[k][attr],(k,attr))
            rec['previous_sha256']=old[k]['sha256']
        with Image.open(p) as im:
            require(im.format=='PNG' and list(im.size)==rec['pixels'],k)
            im.verify()
        views[k]=dict(**rec,**record(p))
    return dict(views=views,prior_pose_matches=len(keys),render_count=len(views),
                render_seconds_sum=round(sum(r['seconds'] for r in views.values()),3),
                highest_process_peak_mib=max(r['peak_mib'] for r in views.values()),
                png_bytes=sum(r['bytes'] for r in views.values()))

def film(folder,log,movie):
    qa=read(movie/'movie.json')
    require(sha(movie/'Gulou.mp4')==qa['sha256'],'movie checksum')
    lines=log.read_text().splitlines()
    a=re.fullmatch(r'Loaded (\d+) unique triangles (\d+) instances',lines[0])
    b=re.fullmatch(r'frames 912 path ([\d.]+) m min sampled ([\d.]+) m at frame (\d+) warnings 0',lines[1])
    require(a and b and qa['frames']==912 and qa['duration_s']==38,'travel log')
    require(not qa['zero_small_deltas'],'frozen frames')
    require(abs(float(b[1])-collect(folder)['travel']['path_m'])<.01,'path length')
    qa.update(unique_triangles=int(a[1]),instances=int(a[2]),min_sample_m=float(b[2]),
              min_sample_frame=int(b[3]),proximity_warnings=0,renderer='Embree 4 CPU')
    return qa

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for x in ('folder','log','movie','out'):p.add_argument(x,type=Path)
    args=p.parse_args()
    data=collect(args.folder)
    data.update(shots(args.folder))
    data['movie']=film(args.folder,args.log,args.movie)
    with args.out.open('x') as out:
        json.dump(data,out,ensure_ascii=False,indent=2,allow_nan=False)
        out.write('\n')
    print({k:v for k,v in data.items() if k not in ('views','files','movie')})
