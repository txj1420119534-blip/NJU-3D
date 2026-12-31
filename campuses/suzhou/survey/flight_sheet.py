"""Decode the actual 73+73 south approach frames and certify matched views."""
from argparse import ArgumentParser
from pathlib import Path
import subprocess
import sys

from PIL import Image,ImageDraw
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'guide')]
from stair_flight import flight,positions,check_video,digest,write,require,MODEL,SCENE,FPS
from paired import read,text,plate,TEAL,WINE,PAGE,MUTED

TAKES=('before','after')
CONTROL='e56049632a48d6107d7d37a21ef0c87f268767a44415d0b98af1462bcc71e289'
NAMES=('宽梯原版','换灯位、排字和墙板')
PICKS=(1,25,49,73)


def decode(video):
    cmd=['ffmpeg','-nostdin','-loglevel','error','-xerror','-threads','1','-i',str(video),
         '-filter_threads','1','-map','0:v:0','-fps_mode','passthrough','-pix_fmt','rgb24',
         '-c:v','rawvideo','-threads','1','-f','rawvideo','-']
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as sub:
        try:
            for _ in range(73):
                s=sub.stdout.read(960*540*3)
                require(len(s)==960*540*3,'short frame')
                yield np.frombuffer(s,'u1').reshape(540,960,3)
            require(not sub.stdout.read(1) and not sub.wait(),'decode')
        finally:
            sub.stdout.close()


def verify(root):
    doc=read(root/'flight.json')
    logs=read(root/'clips.json')
    poses=flight()
    require(doc['model']==MODEL and doc['scene']==SCENE and doc['study']==CONTROL and
            digest(root/'flight.json')==logs['flight'] and doc['fps']==FPS and
            len(poses)==doc['frames']==73 and list(doc['views'])==list(poses),'paired takes')
    require((doc['width'],doc['height'],doc['spp'])==(960,540,4),'sensor')
    require(all(doc[k]['checks']['0.1']==0 for k in ('base_clearance','trial_clearance')),'camera clips')
    def matrix(group):
        return np.array([[*v['eye'],*v['target'],v['lens'],0.,0.,0.,v['roll']] for v in group.values()])
    vals=matrix(poses)
    recorded=matrix(doc['views'])
    require(np.allclose(vals,recorded,rtol=0.,atol=1e-9),'derived trajectory')
    cameras=[]
    for key in TAKES:
        d=root/key
        require(logs[key]==check_video(d,poses,(960,540),4),'modified stream')
        require(np.allclose(np.loadtxt(d/'camera.txt'),vals,rtol=0.,atol=1.e-9),'incorrect camera')
        cameras.append(digest(d/'camera.txt'))
    require(cameras[0]==cameras[1] and logs['before']['film']!=logs['after']['film'],'comparison')
    delta=[]
    seen={}
    jumps=[[],[]]
    prev=None
    streams=[decode(root/k/'shot.mp4') for k in TAKES]
    for i,pair in enumerate(zip(*streams,strict=True),1):
        a,b=pair
        d=np.abs(a.astype('i2')-b)
        delta.append(int((d.max(2)>12).sum()))
        if prev is not None:
            for p,(x,y) in enumerate(zip(prev,pair,strict=True)):
                jumps[p].append(float(np.mean(np.abs(x.astype('i2')-y))))
        if i in PICKS:seen[i]=[Image.fromarray(a),Image.fromarray(b)]
        prev=pair
    require(len(delta)==73 and min(delta)>0 and len(seen)==4 and all(min(v)>0 for v in jumps),'motion')
    info={k:doc[k] for k in ('model','study','renderer','metres','speed_m_s','spp','light')}
    info.update(streams=logs,record=digest(root/'clips.json'),cameras=cameras[0],
                clearance_m=[doc[k]['guaranteed_m'] for k in ('base_clearance','trial_clearance')],
                delta_gt12=delta,bank_deg=np.percentile(positions()[:,6],[0,100]).tolist(),
                frame_change=[dict(from_frame=1+int(np.argmax(j)),mae=round(max(j),6)) for j in jumps],
                source=digest(Path(__file__)))
    return seen,info


def make(root,out):
    frames,info=verify(root)
    out.mkdir()
    im=Image.new('RGB',(1360,1684),PAGE)
    g=ImageDraw.Draw(im)
    text(g,30,39,'南雍楼   /   从运动场到宽梯',33,WINE,True)
    text(g,1330,39,'同轨三维摄影      12.30 m     /     24 fps',21,MUTED,anchor='rm')
    for j,label in enumerate(NAMES):text(g,30+j*660,94,label,23,WINE if not j else TEAL,True)
    for n,i in enumerate(PICKS):
        y=121+n*385
        for j,im0 in enumerate(frames[i]):
            im.paste(im0.resize((640,360),Image.Resampling.LANCZOS),(30+j*660,y))
        g.rectangle((30,y,166,y+39),fill=WINE)
        text(g,42,y+19,f'{i:02d}   /   {(i-1)/FPS:.1f} s',17,PAGE,True)
    text(g,30,1660,'每行机位、焦距与滚转相同。此处保留墙板试装阶段，后续坡顶和花池另见复拍。',18,MUTED)
    info['plate']=plate(im,out/'Flight.jpg')
    info['plate']['size']=list(info['plate']['size'])
    write(out/'motion.json',info)
    require(info==read(out/'motion.json'),'readback')
    print('flight',info['plate'],info['frame_change'],digest(out/'motion.json'))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('out',type=Path)
    make(**vars(cli.parse_args()))
