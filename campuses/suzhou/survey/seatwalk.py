"""Independent, local-frame readback of two obstacles on step-free walks.

The outlines and distances use the convex hull of the placed seat vertices.
The positive and stopped tracks come from the actual simulator and its test
definitions. This plan does not represent surrounding walls or terrain.
"""
from pathlib import Path
import argparse
import json
import sys

import numpy as np
from shapely import LineString, MultiPoint, Point
from PIL import Image, ImageDraw

BASE=Path(__file__).resolve().parents[1]
# Import NumPy first. Python's inspect belongs to the standard library.
sys.path[:0]=[str(BASE/k) for k in ('campus','film','web','survey')]
from check import apply
from geometry import read_model, wing
from stops import face,WINE,MUTED,DARK,PAGE
import clubwalk
import threewalk
from propviews import render


def controls(module):
    def raw(key,points,stop=False,contact=None):
        return dict(key=key,points=[(*wing(x,y),z) for x,y,z in points])
    return {r['key']:r['points'] for r in module.cases(raw)}


def measure(v,pose,ref,main,module,results):
    name=main.split('_')[0]
    routes=controls(module)
    origin=pose[:2].astype(float)
    c,s=np.cos(float(pose[3])),np.sin(float(pose[3]))
    rotate=np.array([[c,-s],[s,c]])
    def local(p):
        return (np.asarray(p)[..., :2]-origin) @ rotate
    bench=apply(v,pose)
    outline=MultiPoint(local(bench)).convex_hull
    center=Point(0,0)
    cams={}
    tracks={}
    for label,key in [('past',name+'_seat_contact'),('now',main),
                      ('inner',name+'_seat_inner'),('outer',name+'_seat_outer')]:
        path=routes[key]
        if not np.allclose(path,routes[key+'_back'][::-1]):raise ValueError(key)
        a,b=[results[key+suffix] for suffix in ('','_back')]
        if not all(r['stepFree'] and r['ok'] for r in (a,b)):raise ValueError(key)
        line=LineString(local(path))
        dist=line.distance(outline)
        hits=[]
        for r in (a,b):
            if label=='past':
                if not 0<r['steps']<r['total']:raise ValueError(key)
                x=local(r['actual'])
                if not .36<outline.distance(Point(x))<.59:raise ValueError(('stop',key,x))
                hits.append(x.round(5).tolist())
            elif r['steps']!=r['total'] or r['maxStep']>.02801 or dist<=.385:
                raise ValueError(('clearance',key,dist))
        if label=='past' and dist>=.385:raise ValueError(('missed control',dist))
        if label=='now':
            # 1.63 m above the pavement or the roof. Both pictures look at
            # the same seat and include the walking surface next to it.
            z=1.63+(.047 if name=='third' else 15.936)
            for suffix,sign in [('',-1),('_back',1)]:
                t=line.project(center)+sign*4.55
                eye=origin+np.array(line.interpolate(t).coords[0]) @ rotate.T
                cams[main+suffix]=[*eye,z,*origin,z-1.04,25,0]
        tracks[label]=dict(key=key,vertices=np.round(line.coords,5).tolist(),stops=hits,
                           line_to_seat_m=round(dist,5),tracks_m=[a['metres'],b['metres']])
    return dict(placement=ref,origin=origin.tolist(),hull=np.round(outline.exterior.coords,6).tolist(),
                tracks=tracks),cams


def plate(out,records):
    # A scale diagram in the local bench axes. The broad strip is precisely
    # the 0.77 m diameter of the model probe. Show actual stops, not guesses.
    title=face('Noto Serif CJK SC:style=Bold',28)
    label=face('Noto Sans CJK SC:style=Bold',18)
    note=face('Noto Sans CJK SC',17)
    green='#1e6654'
    sheet=Image.new('RGB',(1576,940),PAGE)
    d=ImageDraw.Draw(sheet)
    def write(x,y,text,colour=DARK,font=note,anchor='lm'):
        d.text((x,y),text,fill=colour,font=font,anchor=anchor)
    write(28,41,'无台阶路线　/　座凳旁的往返',WINE,title)
    write(1548,41,'模型实渲　·　两端眼高 1.63 m　/　局部平面只绘座凳与测线',MUTED,note,'rm')
    d.line((28,78,1548,78),fill=WINE,width=2)
    for i,(main,title) in enumerate([('third_west','14　科研综合体三　·　西侧通道'),
                                     ('club_top','31　大学生活动中心　·　屋顶')]):
        top=140+i*390
        study=records[main]
        tracks=study['tracks']
        write(28,top-30,title,DARK,label)
        write(1548,top-30,'往返单程 %.2f m　/　座凳外缘至新中线 %.3f m'%
              (tracks['now']['tracks_m'][0],tracks['now']['line_to_seat_m']),MUTED,note,'rm')
        for j,suffix in enumerate(('','_back')):
            with Image.open(out/'views'/(main+suffix+'.jpg')) as im:
                sheet.paste(im.resize((544,306),Image.Resampling.LANCZOS),(28+554*j,top))
        plot=Image.new('RGB',(412,306),'#eeede7')
        g=ImageDraw.Draw(plot)
        def xy(p):return 206+46*p[0],153-46*p[1]
        def path(k):return [xy(p) for p in tracks[k]['vertices']]
        for x in range(-4,5):
            g.line([xy((x,-4)),xy((x,4))],fill='#d8dcd2')
        for y in range(-3,4):
            g.line([xy((-5,y)),xy((5,y))],fill='#d8dcd2')
        g.line(path('now'),width=round(.77*46),fill='#b4d6c7',joint='curve')
        g.line(path('past'),width=2,fill=WINE)
        g.line(path('now'),width=3,fill=green)
        g.polygon([xy(p) for p in study['hull']],fill='#414944')
        for hit in tracks['past']['stops']:
            x,y=xy(hit)
            g.ellipse((x-6,y-6,x+6,y+6),fill=WINE,outline=PAGE,width=2)
        g.rectangle((9,265,116,297),fill=PAGE)
        g.line([(19,276),(19,284),(65,284),(65,276)],fill=DARK,width=2)
        g.text((74,281),'1 m',fill=DARK,font=note,anchor='lm')
        sheet.paste(plot,(1136,top))
    write(28,899,'左　去程',DARK,label)
    write(582,899,'中　回程',DARK,label)
    write(1136,899,'原线与停点',WINE,label)
    write(1548,899,'新中线与 0.77 m 探测带',green,label,'rm')
    with (out/'clearance.jpg').open('xb') as f:sheet.save(f,'JPEG',quality=93,subsampling=0)


def run(args):
    report=json.loads(args.walk.read_text())
    results={r['key']:r for r in report['checks']}
    if len(results)!=len(report['checks']):raise ValueError('duplicate keys')
    data,read=read_model(args.site)
    v,_,_,poses=read(next(p for p in data['parts'] if p['key']=='bench'))
    records,cameras={},{}
    for ref,key,module in [(118,'third_west',threewalk),(85,'club_top',clubwalk)]:
        records[key],views=measure(v,poses[ref],ref,key,module,results)
        print(key,{a:r['line_to_seat_m'] for a,r in records[key]['tracks'].items()},flush=True)
        cameras.update(views)
    args.out.mkdir(parents=True)
    with (args.out/'distances.json').open('x') as f:json.dump(records,f,indent=1)
    with (args.out/'cameras.txt').open('x') as f:
        for cam in cameras.values():print(*cam,file=f)
    render(args.out,args.site,args.tool,args.out/'views',args.width,args.samples,args.jobs,cameras)
    plate(args.out,records)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('tool','site','walk','out'):ap.add_argument(name,type=Path)
    ap.add_argument('-w','--width',default=1152,type=int)
    ap.add_argument('-j','--jobs',default=2,type=int)
    ap.add_argument('-s','--samples',default=9,type=int)
    run(ap.parse_args())
