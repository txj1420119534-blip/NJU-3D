"""Package the interactive walk. Reuse the calibrated map projection."""
from pathlib import Path
import argparse,base64,json,math,sys
from PIL import ImageDraw
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'campus3'))
from journey import map_image,load

def main(folder,out):
    out.mkdir(exist_ok=True,parents=True)
    image=map_image(folder)
    with (out/'route.png').open('xb') as f:image.save(f,format='PNG')
    shot=load(folder/'shot.json')
    pts=[]
    start=shot['poses'][0][:3];length=0
    for x,y,z,yaw,pitch,lens in shot['poses']:
        length+=math.dist(start,(x,y,z))
        start=x,y,z
        pts.append([round(j,3)for j in (x+120,42-y,z,-yaw,length,lens)])
    html=(HERE/'journey.html').read_text().replace('__POINTS__',json.dumps(pts,separators=(',',':')))
    html=html.replace('__CHAPTERS__',json.dumps([[n/shot['fps'],k]for n,k in shot['chapters']],ensure_ascii=False))
    html=html.replace('__BASE__' ,base64.b64encode((out/'route.png').read_bytes()).decode())
    with (out/'Gulou.html').open('x') as f:f.write(html)
    p=ImageDraw.Draw(image)
    path=[(q[0]*3.5,q[1]*3.5) for q in pts]
    for w,c in [(14,'#fffbeb'),(7,'#aa4325')]:p.line(path,c,width=w,joint='curve')
    for i,_ in shot['chapters']:
        p.circle(path[i],10,'#a33217','#fffce0',3)
    with (out/'course.png').open('xb') as f:image.save(f,format='PNG')
    print('Camera travel',pts[-1][4],'m. Camera peak z',max(p[2] for p in pts))
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    ap.add_argument('out',type=Path)
    main(**vars(ap.parse_args()))
