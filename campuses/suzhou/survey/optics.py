"""A small off-axis calibration scene for cameras in the three viewers.

Use the GIS Python with --bpy set to Blender Python. Generated images are
diagnostics of the raster projection, not source images or map textures.
"""
from pathlib import Path
import argparse
import json
import subprocess
import sys
from types import SimpleNamespace

import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/d) for d in ('campus','survey','film')]
W,H=768,432
LOOK=[37.,-61.,17.8,67.,-9.5,620.]
CASES=[('level',0.,None),('shifted',0.,(.086,.041)),
       ('left',.297,(.033,-.061)),('right',-.424,(-.07,.037)),
       ('only',.328,None),('reset',0.,None)]


def calibration(out):
    from geometry import Scene
    from forumfit import radial,project
    site=Scene()
    m=site.part('10_places','calibration','移轴与横滚 | 校准片')
    x,y,z,a,b,f=LOOK
    eye=np.array([x,y,z])
    look=np.array(radial(a,1.,np.tan(np.radians(b))))*np.cos(np.radians(b))
    right=np.array(radial(a-90,1.,0.))
    up=np.cross(right,look)
    pts=[]
    for i,(u,v) in enumerate([(-.283,.11),(-.036,.079),(.257,.065),
                              (-.18,-.097),(.116,-.105),(.318,-.06)]):
        d=10.+1.414*i
        p=eye+d*(look+u*right+v*up)
        m.poly('scarlet',[p+.013*d*(j*right+k*up) for j,k in
                          [(-1,-1),(1,-1),(1,1),(-1,1)]])
        pts.append(p.tolist())
    expected={}
    for name,angle,shift in CASES:
        s,t=shift or (0.,0.)
        pose=[*LOOK,W*.5+W*s,H*.5+W*t]
        expected[name]=project(pose,pts,roll=angle).tolist()
        site.camera(name,name,eye.tolist(),(eye+36*look).tolist(),
                    f*36/W,offset=shift,roll=angle)
    site.meta['points']=pts
    site.save(out/'site')
    return expected


def blender_check(out):
    import bpy
    from blender import camera
    data=json.loads((out/'site/campus.json').read_text())
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    P=np.array([p+[1.] for p in data['meta']['points']]).T
    result={}
    for key,view in data['cameras'].items():
        ob=camera(scene.collection,key,view)
        bpy.context.view_layer.update()
        mat=ob.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(),x=W,y=H)
        p=np.asarray(mat@ob.matrix_world.inverted())@P
        q=p[:2]/p[3]
        result[key]=((q.T*[1,-1]+1)*[W/2,H/2]).tolist()
    with (out/'blender.json').open('x') as f:json.dump(result,f)


def browser_check(out):
    # Exercise the same column-major MVP used by the browser, in Node.
    script="""const fs=require('fs'),vm=require('vm');
    const frame=vm.runInNewContext(['reflection.js','draw.js'].map(
      f=>fs.readFileSync(require('path').join(process.argv[1],f),'utf8')).join('\\n')+'\\nframeBasis');
    const site=JSON.parse(fs.readFileSync(process.argv[2],'utf8')),rows={};
    const [w,h]=process.argv.slice(3).map(Number);
    for(const [key,view] of Object.entries(site.cameras)){
      const {mat:m}=frame(view,w/h);
      rows[key]=site.meta.points.map(([x,y,z])=>{
        const at=j=>m[j]*x+m[j+4]*y+m[j+8]*z+m[j+12];
        return [(1+at(0)/at(3))*w/2,(1-at(1)/at(3))*h/2];
      });
    }
    console.log(JSON.stringify(rows));"""
    return json.loads(subprocess.check_output(['node','-e',script,ROOT/'web',
                         out/'site/campus.json',str(W),str(H)]))


def film_check(out,tool,expected):
    from frame import run
    from PIL import Image
    run(SimpleNamespace(model=out/'site',out=out/'film',tool=tool,cameras=expected,
            width=W,samples=4,threads=2,sun=1.,ambient=1.,exposure=1.,motion=False,movie=False))
    result={}
    for key,marks in expected.items():
        R,G,B=np.rollaxis(np.asarray(Image.open(out/'film'/(key+'.png')),float),2)
        y,x=np.nonzero(R-G>49.)
        pixels=np.stack([x+.5,y+.5],1)
        assert len(pixels)>600
        results=[]
        for p in marks:
            indices=np.linalg.norm(pixels-p,axis=1)<18.
            assert 190<=indices.sum()<=352,(key,p,indices.sum())
            results.append(pixels[indices].mean(0).tolist())
        result[key]=results
    return result


def test(out,tool,bpy):
    out.mkdir(parents=True,exist_ok=False)
    expected=calibration(out)
    subprocess.run([bpy,'-I',__file__,out,'--blender-check'],check=True)
    checks={'blender':json.loads((out/'blender.json').read_text()),
            'web_matrix':browser_check(out),'embree_pixels':film_check(out,tool,expected)}
    maxima={}
    for k,result in checks.items():
        errors=np.stack([np.subtract(result[key],q) for key,q in expected.items()])
        maxima[k]=float(np.linalg.norm(errors,axis=2).max())
        assert maxima[k] < (.69 if k=='embree_pixels' else .005),(k,maxima[k])
    with (out/'optics.json').open('x') as f:
        json.dump(dict(reference=expected,checks=checks,max_px=maxima),f,indent=1)
    print(maxima)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('output',type=Path)
    ap.add_argument('--blender-check',action='store_true')
    ap.add_argument('--tool',type=Path)
    ap.add_argument('--bpy',type=Path,default=Path('.venv-bpy/bin/python'))
    args=ap.parse_args()
    if args.blender_check:blender_check(args.output)
    else:
        if not args.tool:ap.error('--tool must point to the compiled preview renderer')
        test(args.output,args.tool,args.bpy)
