"""Decode the three garden movies and compare velocity against distance."""
from argparse import ArgumentParser
from pathlib import Path
import subprocess
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import pool_flight as flight
from facade_pairs import Image,ImageDraw,TEAL,WINE,PAGE,MUTED,text,plate,digest,write,read,require

PICKS=(0,19,34,75)
GLIDE=(0,72,144,216)
TRIAL='ca4f6ee46d82007711980591d279746c6e93ae5743dd66123d5ae089a1e05124'


def frames(dst,row,count,size,rate,selected):
    video=dst/'shot.mp4'
    review=flight.inspect(dst,count,rate,size)
    require(row['video']==review and row['samples']==4 and
            row['camera']==digest(dst/'camera.txt') and len(set(row['rgb']))==count,'take')
    cmd=['ffmpeg','-nostdin','-loglevel','error','-xerror','-threads','1','-i',video,
         '-filter_threads','1','-map','0:v:0','-fps_mode','passthrough','-pix_fmt','rgb24',
         '-c:v','rawvideo','-threads','1','-f','rawvideo','-']
    gallery={}
    diff=[]
    prev=None
    length=size[0]*size[1]*3
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as ff:
        for i in range(count):
            px=ff.stdout.read(length)
            require(len(px)==length,'missing frame')
            p=np.frombuffer(px,'u1').astype('i2')
            if i in selected:gallery[i]=Image.frombytes('RGB',size,px)
            if prev is not None:diff.append(float(abs(p-prev).mean()))
            prev=p
        require(not ff.stdout.read(1) and ff.wait()==0,'decoder')
    stats=dict(max_delta=max(diff),after=int(np.argmax(diff)),mean=float(np.mean(diff)),
               min_delta=min(diff),frames={str(k):review['hashes'][k] for k in selected})
    require(stats['min_delta']>0,'repeated frame')
    return gallery,stats


def check(folder,mode,version):
    doc=read(folder/'flight.json')
    dst=folder/version
    item=read(dst/'receipt.json')
    _,cameras=flight.flight(mode)
    require(doc['source']==flight.SHA and doc['scene'][1]==TRIAL and doc['mode']==mode and
            doc['code']==digest(Path(flight.__file__)) and doc['poses']==flight.readable(cameras)
            and doc['rate']==flight.RATE[mode] and item['tag']==version and
            item['flight']==digest(folder/'flight.json') and item['light']==list(flight.LIT)
            and flight.track(cameras)==(dst/'camera.txt').read_text(),'pose source')
    same=mode=='match'
    if same:
        require(read(folder/'verified.json')[version]==digest(dst/'receipt.json'),'pair proof')
    images,stats=frames(dst,item,len(cameras),(960,540) if same else (1280,720),
                        doc['rate'],PICKS if same else GLIDE)
    eyes=np.array([c['eye'] for c in cameras.values()])
    ds=flight.distance(eyes)
    speed=ds*doc['rate']
    acceleration=np.linalg.norm(np.diff(eyes,2,axis=0),axis=1)*doc['rate']**2
    for k,v in [('metres',sum(ds)),('max_speed',max(speed)),('min_speed',min(speed)),
                ('max_acceleration',max(acceleration))]:
        require(abs(v-doc['travel'][k])<1.e-6,('campus path',k))
    stats.update(receipt=digest(dst/'receipt.json'),travel=doc['travel'])
    return images,stats,item,np.c_[np.cumsum(ds)-.5*ds,speed]


def graph(g,fast,slow,y):
    x,w,h=123,1168,132
    text(g,30,y,'摄影机速度     /     m/s',21,TEAL,True)
    text(g,650,y,'按影像时间    3.0 s',18,WINE,True)
    text(g,1000,y,'匀速重拍    9.0 s',18,TEAL,True)
    y+=34
    for v in (0,5,10,15,20,25):
        z=y+h*(1-v/25)
        g.line((x,z,x+w,z),fill=(211,216,208),width=1)
        text(g,x-16,z,str(v),15,MUTED,anchor='rm')
    for v in (0,6,12,18,24,30,36):
        u=x+w*v/36
        text(g,u,y+h+21,str(v),15,MUTED,anchor='mm')
    for curve,color in [(fast,WINE),(slow,TEAL)]:
        g.line([(x+w*s/36,y+h*(1-v/25)) for s,v in curve],fill=color,width=4,joint='curve')
    text(g,30,y+h+21,'里程 m',16,MUTED)


def publish(match,glide,out):
    a,x,left,speed=check(match,'match','original')
    b,y,right,speed2=check(match,'match','revised')
    c,z,slow,low=check(glide,'glide','revised')
    require(np.array_equal(speed,speed2) and left['inputs']!=right['inputs'] and
            left['camera']==right['camera'] and left['renderer']==right['renderer']==slow['renderer']
            and right['inputs']==slow['inputs'] and left['flight']==right['flight'],'matching takes')
    im=Image.new('RGB',(1360,2148),PAGE)
    g=ImageDraw.Draw(im)
    text(g,30,40,'南雍楼    /    穿过连桥，飞上草坡',33,WINE,True)
    text(g,1330,40,'三维摄影     /     影片回读',20,MUTED,anchor='rm')
    for j,name in enumerate(('原版    N8','修订    采光罩、弧形踏石和树池')):
        text(g,30+j*660,93,name,22,(WINE,TEAL)[j],True)
    for j,i in enumerate(PICKS):
        t=122+j*378
        for col,key in enumerate((a,b)):
            im.paste(key[i].resize((640,360),Image.Resampling.LANCZOS),(30+660*col,t))
        g.rectangle((30,t,188,t+36),fill=WINE)
        text(g,42,t+18,f'{i:02}    /    {i/25:.2f} s',17,PAGE,True)
    text(g,30,1657,'匀速版    /    同一起点和终点，按距离重新布置摄影机',21,TEAL,True)
    for j,i in enumerate(GLIDE):
        u=30+j*332
        im.paste(c[i].resize((304,171),Image.Resampling.LANCZOS),(u,1686))
        g.rectangle((u,1686,u+68,1716),fill=TEAL)
        text(g,u+9,1701,f'{i/24:.1f} s',15,PAGE,True)
    graph(g,speed,low,1898)
    text(g,30,2120,'上四排两列的机位、焦距和横滚相同。时间从首帧算起。折线按帧间位移计算，不代表真实飞行速度。',18,MUTED)
    out.mkdir()
    proof=plate(im,out/'hill-passage.jpg')
    rec=dict(page=proof,original=x,revised=y,glide=z,code=digest(Path(__file__)))
    write(out/'readback.json',rec)
    require(read(out/'readback.json')==flight.readable(rec),'readback')
    print(proof,flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('match','glide','out'):cli.add_argument(k,type=Path)
    publish(**vars(cli.parse_args()))
