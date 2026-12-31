"""Audit and plot six paired approaches. Keep the two kinds of gap distinct."""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np
from PIL import Image,ImageDraw
import shapely as sh
from shapely.ops import nearest_points

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from approaches import KEYS,read_model,analyse
from paired import (TEAL,BRICK,LINE,LIGHT,PAGE,WINE,DARK,MUTED,digest,read,require,
                    renders,text,plate)
from level import write

# A mesh may contain different fittings. Check the particular face and its
# material before writing a caption. Coordinates remain in the asset frame.
LABELS={
 ('person_0',994):('fig_warm','人物手臂'),
 ('west_garden_bridge',2544):('teak','西园桥栏柱帽'),
 ('forum_desk',328):('teak','交流中心候场长椅'),
 ('lakeside',32571):('teak','丽泽湖栈桥扶手'),
 ('canteen_19',16921):('lab_lip','十九食堂入口柱脚'),
 ('pu_stones',12104):('gan','朴园石岸'),
 ('pu_stones',8462):('gan','朴园另一处石岸'),
 ('canteen_17_north',224):('iron','十七食堂北厅门框'),
 ('canteen_17_south',393):('iron','十七食堂南厅门框')}
TITLES=dict(Person='朴园至商业水街',Bridge='交流中心至西园',
            Rail='十九食堂至丽泽湖',Turn='东园至西园',
            Rocks='诚园至朴园',Door='校区门诊部至十七食堂')


def feature(scene,get,p):
    if p['step'] is None:
        require(p['gap']==.5,'missing nearest face')
        return dict(label='半米内未命中')
    k,idx=p['object'],p['face']
    part=next(v for v in scene['parts'] if v['key']==k)
    vertices,faces,material,_=get(part)
    name=scene['materials'][int(material[idx])][0]
    xyz=vertices[faces[idx].astype(int)].astype(float)
    mat,label=LABELS[k,idx]
    require(name==mat,'changed material')
    lo=xyz.min(0)
    hi=xyz.max(0)
    if k=='forum_desk':
        # service() builds reception and seats in the same object. Verify
        # the 1.133 x 2.614 m seat slab before naming this face.
        require(np.allclose(lo,[78.8555,-120.821,.4335],rtol=0,atol=.001) and
                np.allclose(hi,[79.9885,-118.207,.4335],rtol=0,atol=.001),'bench changed')
    return dict(label=label,object=k,instance=p['instance'],face=idx,
                material=name,local_min=lo.tolist(),local_max=hi.tolist())


def diagram(old,new,row):
    # Draw the OLD clipped triangle and both projected centrelines. The
    # green witness need not be the nearest point of the whole new walk.
    w,h,k=342,304,3
    base=Image.new('RGB',(w*k,h*k),'#edf0eb')
    draw=ImageDraw.Draw(base)
    edge=row['before']
    hull=sh.MultiPoint(edge['projection']).convex_hull
    require(hull.geom_type in ('LineString','Polygon'),'reference face')
    ca,cb=(sh.LineString(path[:,:2]) for path in (old,new))
    pairs=[nearest_points(line,hull) for line in (ca,cb)]
    gaps=[a.distance(b) for a,b in pairs]
    require(abs(gaps[0]-edge['gap'])<.000002 and gaps[1]>gaps[0],'local improvement')
    pts=np.asarray([(p.x,p.y) for pair in pairs for p in pair])
    centre=(pts.max(0)+pts.min(0))*.5
    scale=109
    def loc(p):
        return tuple(np.rint(k*(np.array([w/2,h/2])+(p-centre)*[scale,-scale])).astype(int))
    for i in range(-4,5):
        j=i*.5
        for a,b in (((j,-3),(j,3)),((-3,j),(3,j))):
            draw.line([loc(centre+a),loc(centre+b)],fill='#d9ded9',width=2)
    poly=[loc(np.array(p)) for p in edge['projection']]
    if hull.geom_type=='Polygon':
        draw.polygon(poly,fill='#798183')
    draw.line(poly,fill=DARK,width=3*k,joint='curve')
    for curve,colour in ((ca,BRICK),(cb,TEAL)):
        line=[loc(p) for p in sh.get_coordinates(curve)]
        for width,ink in ((7,'white'),(4,colour)):
            draw.line(line,fill=ink,width=width*k,joint='curve')
    # Draw the longer clearance first, leaving both marks visible when
    # the two perpendiculars overlap on a small post or a narrow arm.
    for (a,b),colour in reversed(list(zip(pairs,(BRICK,TEAL)))):
        p,r=[loc(np.array((v.x,v.y))) for v in (a,b)]
        draw.line([p,r],fill=colour,width=2*k)
        for dot,fill in ((r,DARK),(p,colour)):
            x,y=dot
            draw.ellipse((x-5*k,y-5*k,x+5*k,y+5*k),fill=fill,outline='white',width=k)
    draw.rectangle((9*k,263*k,105*k,296*k),fill=PAGE)
    draw.rectangle((16*k,277*k,round((16+.5*scale)*k),281*k),fill=DARK)
    draw.rectangle((298*k,8*k,334*k,64*k),fill=PAGE)
    draw.polygon([(316*k,12*k),(307*k,39*k),(316*k,33*k),(325*k,39*k)],fill=DARK)
    out=base.resize((w,h),Image.Resampling.LANCZOS)
    g=ImageDraw.Draw(out)
    text(g,76,278,'½ m',14,DARK,True)
    text(g,316,51,'北',14,DARK,True,anchor='mm')
    return out,dict(projected_metres=gaps,grid_m=.5,pixels_per_metre=scale,
                    centre=centre.tolist(),points=pts.tolist())


def unit(value):
    return '≥500' if value==.5 else f'{1000*value:.2f}'


def page(rows,index,total):
    canvas=Image.new('RGB',(1534,1372),PAGE)
    g=ImageDraw.Draw(canvas)
    text(g,36,37,'南京大学苏州校区     /     N8     /     室外无台阶试走',20,WINE,True)
    text(g,1498,37,f'路线复核      {index:02}   /   {total:02}',19,MUTED,False,anchor='rm')
    text(g,36,84,'同一场景中的六处绕行',34,DARK,True)
    text(g,1498,85,'净距从行走中心线量起，单位为毫米。模型检查下限为 385.1 mm。',19,MUTED,anchor='rm')
    labels=[(36,'改线前',BRICK),(595,'改线后',TEAL),(1156,'原障碍面与两条中心线',DARK)]
    for x,title,colour in labels:
        text(g,x,134,title,19,colour,True)
    for i,(comparison,pair,diagram_,note) in enumerate(rows):
        y=155+i*395
        x=36
        g.line((x,y,1498,y),fill=LINE,width=2)
        r=comparison
        key=r['key']
        name=f"{r['a']:02}  →  {r['b']:02}      {TITLES[key]}"
        text(g,x,y+24,name,21,DARK,True,450)
        text(g,595,y+24,f"视点平移 {r['shift_m']*100:.1f} cm，沿原视向偏移 {r['along_m']*100:+.1f} cm",
             17,MUTED,False,546)
        p,q=note['map']['projected_metres']
        text(g,1156,y+24,f'至原面投影    {p*1000:.2f} → {q*1000:.2f}',17,DARK,True,342)
        for (which,tint,x1),im in zip([('before',BRICK,x),('after',TEAL,595)],pair):
            view=im.resize((544,306),Image.Resampling.LANCZOS)
            canvas.paste(view,(x1,y+46))
            cap='全段最小净距   '+unit(r[which]['gap'])+'      '+note[which]['label']
            text(g,x1,y+371,cap,18,tint,True,544)
        canvas.paste(diagram_,(1156,y+47))
        text(g,1156,y+371,'棕线为原路，绿线为改线，方格边长 0.5 m。',15,MUTED,False,342)
    text(g,36,1350,'右图沿用原路最近三角面的平面投影。下方读数取各自全段最窄处，可能位于画面以外。',17,MUTED,False,1200)
    text(g,1498,1350,'仅作模型验证',17,WINE,True,anchor='rm')
    return canvas


def build(a):
    doc=read(a.report)
    require(angles_equal(doc),'different lens or bearing')
    require(analyse(a.site,a.links,a.before,a.after,a.source)==doc,'different route or measure')
    scene,get=read_model(a.site)
    images,meta=renders(a.site,a.tool,a.render,'record.json','scene',(864,486),doc['cameras'])
    old,new=(np.loadtxt(folder/'points.txt') for folder in (a.before,a.after))
    rows=[]
    notes=[]
    for r in doc['pairs']:
        key=r['key']
        require(KEYS[(r['a'],r['b'])]==key,'wrong case')
        seq=r['a']*100+r['b']
        x,y=(t[t[:,0]==seq,2:] for t in (old,new))
        for label,pts in zip(('Old','New'),(x,y)):
            pose=doc['cameras'][key+label]
            require(np.array_equal(pts[pose['step']],pose['eye']),'unrecorded viewpoint')
        plan,projected=diagram(x,y,r)
        data=dict(key=key,map=projected,before=feature(scene,get,r['before']),
                  after=feature(scene,get,r['after']))
        rows.append((r,[images[key+side] for side in ('Old','New')],plan,data))
        notes.append(data)
    require(len(rows)==6,'six locations')
    pages=[page(rows[:3],1,2),page(rows[3:],2,2)]
    a.out.mkdir()
    records=[plate(im,a.out/f'approaches-{i}.jpg') for i,im in enumerate(pages,1)]
    write(a.out/'evidence.json',dict(measurements=doc,verification=meta,notes=notes,plates=records))


def angles_equal(doc):
    for key in KEYS.values():
        p,q=(doc['cameras'][key+side] for side in ('Old','New'))
        a,b=(np.subtract(r['target'],r['eye']) for r in (p,q))
        if p['lens']!=q['lens'] or np.linalg.norm(a-b)>1e-10:return False
    return True


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    for name in ('site','links','source','before','after','report','tool','render','out'):
        parser.add_argument(name,type=Path)
    build(parser.parse_args())
