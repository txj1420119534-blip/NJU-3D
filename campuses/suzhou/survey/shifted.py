"""Rectilinear shift by selecting a film gate, without resampling the image."""
from pathlib import Path
from PIL import Image
import sys,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'film'))
from frame import prepare


def shifted(tool,model,meta,out,name,eye,target,size,centre,fx,spp):
    out.mkdir(parents=True,exist_ok=False)
    layout=out/'layout.txt'
    prepare(model,layout,meta)
    W,H=size
    cx,cy=centre
    w,h=2*max(cx,W-cx),2*max(cy,H-cy)
    cam=out/'camera.txt'
    with cam.open('x') as f:print(*eye,*target,36*fx/w,0,file=f)
    with (out/'renderer.log').open('x') as log:
        q=subprocess.run([tool,model/'mesh.bin',layout,cam,str(w),str(h),str(spp),
                          '1','1','1','1'],stdout=subprocess.PIPE,stderr=log,check=True)
    img=Image.frombytes('RGB',(w,h),q.stdout)
    u,v=w//2-cx,h//2-cy
    img.crop((u,v,u+W,v+H)).save(out/name)
