"""Draw two plans and a section from the actual integrated north.blend.

Use .venv/bin/python -I north_plans.py /path/north.blend /path/plans.png.
The extractor runs under Blender Python. No plans or reference images are
used at draw time. Profiles use base meshes before decorative bevels.
"""
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
LEVELS = [1.065,4.565]
CUTS = [2.375,6.452]


def extract(project,output):
    import bpy
    import numpy as np

    bpy.ops.wm.open_mainfile(filepath=str(project.resolve()),load_ui=False,use_scripts=False)
    if bpy.data.objects['gulou_bld_north_01'].get('revision') != 'campus-01':
        raise ValueError('Use the joined North building')
    groups = defaultdict(list)
    for obj in bpy.context.scene.objects:
        if obj.type!='MESH' or obj.hide_render or not obj.name.startswith('gulou_bld_north_'):
            continue
        inside = '_lobby_' in obj.name
        if obj.name.endswith(('_leaf','_plants_clay')):
            continue
        category = 'fit' if inside else 'shell'
        if '_sash_' in obj.name:
            category = 'glass'
        if obj.name.endswith(('_stone','_lime','_ceiling','_plinth','_brick')):
            category = 'wall'
        mesh = obj.data
        pts = np.empty(len(mesh.vertices)*3,dtype=np.float32)
        mesh.vertices.foreach_get('co',pts)
        matrix = np.array(obj.matrix_world)
        pts = pts.reshape(-1,3)@matrix[:3,:3].T + matrix[:3,3]
        lo,hi = pts.min(0),pts.max(0)
        tri = np.empty(3*len(mesh.loop_triangles),dtype=np.int32)
        mesh.loop_triangles.foreach_get('vertices',tri)
        corners = pts[tri].reshape(-1,3,3)
        # Slice actual triangles with the crossing edges. The secondary
        # section adds the stairs behind the axial plane without moving them.
        for label,axis,value in [('1',2,CUTS[0]),('2',2,CUTS[1]),('A',0,.00017),('B',0,3.451)]:
            if not lo[axis]<=value<=hi[axis] or label=='B' and not inside:
                continue
            dist = corners[:,:,axis]-value
            mask = (dist.min(1)<0)&(dist.max(1)>=0)
            if not mask.any():
                continue
            tri_pts, dist = corners[mask],dist[mask]
            row,col = np.where((dist<0)!=(np.roll(dist,-1,axis=1)<0))
            other = (col+1)%3
            frac = dist[row,col]/(dist[row,col]-dist[row,other])
            a,b = tri_pts[row,col],tri_pts[row,other]
            pairs = np.delete(a+(b-a)*frac[:,None],axis,axis=1).reshape(-1,2,2)
            groups[label+category].extend(pairs.round(5).tolist())
        # Project horizontal tread, landing and furniture outlines as fine
        # reference lines. Filter vertical edges and leave trim out.
        if not (obj.name.endswith('_oak') or obj.name.endswith('_stone') and not inside):
            continue
        edges = np.empty(2*len(mesh.edges),dtype=np.int32)
        mesh.edges.foreach_get('vertices',edges)
        pairs = pts[edges].reshape(-1,2,3)
        u,v = pairs[:,0,:],pairs[:,1,:]
        mask = (abs(u[:,2]-v[:,2])<.001)&(np.linalg.norm(u-v,axis=1)>.18)
        if inside:
            mask &= ((u[:,2]>1.22)&(u[:,2]<4.57))
        else:
            mask &= (u[:,1]<-11.6)&(u[:,2]<1.15)
        groups['1detail'].extend(pairs[mask,:,:2].round(5).tolist())
        if inside:
            upper = mask & (u[:,1]<-2.50) & (abs(u[:,0])<4.5)
            upper |= mask & (abs(u[:,0])>26.) & (abs(u[:,1])<3.)
            groups['2detail'].extend(pairs[upper,:,:2].round(5).tolist())
    with output.open('x') as f:
        json.dump(groups,f,separators=(',',':'))


def sheet(groups,path):
    from PIL import Image,ImageDraw,ImageFont
    from functools import lru_cache

    paper,ink,rule,red,teal = '#f6f3eb','#1b332f','#acb6a8','#97402d','#3e756e'
    w,h,ss = 2400,1480,2
    image = Image.new('RGB',(w*ss,h*ss),paper)
    draw = ImageDraw.Draw(image)

    @lru_cache(None)
    def font(size,serif):
        face = 'Serif' if serif else 'Sans'
        return ImageFont.truetype('/usr/share/fonts/opentype/noto/Noto'+face+'CJK-Regular.ttc',size*ss,index=2)

    def text(x,y,label,size=22,color=ink,anchor='lm',serif=False):
        draw.text((x*ss,y*ss),label,fill=color,font=font(size,serif),anchor=anchor)

    def line(x1,y1,x2,y2,color=rule,width=1.):
        draw.line((x1*ss,y1*ss,x2*ss,y2*ss),fill=color,width=round(width*ss))

    def dot(x,y,r,color):
        draw.ellipse(((x-r)*ss,(y-r)*ss,(x+r)*ss,(y+r)*ss),fill=color)

    def route(x1,y1,x2,y2):
        n = round(((x1-x2)**2+(y1-y2)**2)**.5/12)
        for i in range(n):
            a,b = i/n,(i+.61)/n
            line(x1+(x2-x1)*a,y1+(y2-y1)*a,x1+(x2-x1)*b,y1+(y2-y1)*b,red,2.6)
        for x,y in [(x1,y1),(x2,y2)]:
            dot(x,y,5.2,red)
            dot(x,y,2.3,paper)

    def plot(label,x0,y0,scale):
        for key,col,width in [('detail','#ae8c70',.8),('wall',ink,2.4),('shell',ink,1.6),
                              ('glass',teal,1.2),('fit','#70543c',1.4)]:
            if label=='B':
                col,width = '#aa826a',1.
            for (u,v),(p,q) in groups.get(label+key,[]):
                line(x0+u*scale,y0-v*scale,x0+p*scale,y0-q*scale,col,width)

    text(72,58,'NJU–3D     /     鼓楼校区     /     北大楼',25)
    text(2328,58,'NORTH BUILDING     /     PLAN  &  SECTION',23,anchor='rm')
    line(72,96,2328,96,width=2)
    text(69,167,'从南门到两翼',58,serif=True)
    text(2328,176,'一体化模型剖切     ·     单位 m     ·     非测绘图',25,red,'rm')
    line(1519,238,1519,1340)
    x,sc = 775,20.5
    for idx,y in enumerate((519,1086)):
        text(74,y-261,['首层平面','二层平面'][idx],35,serif=True)
        text(258,y-256,'地坪 +%.3f     /     水平剖切 +%.3f'%(LEVELS[idx],CUTS[idx]),23,teal)
        plot(str(idx+1),x,y,sc)
        ly = y+.415*sc
        route(x-sc*27.9,ly,x+sc*27.9,ly)
        if not idx:
            route(x,y+14.88*sc,x,y-8.73*sc)
            text(x+97,y+14.48*sc,'南门',22,red)
            text(1280,y-264,'北',23,teal)
            line(1324,y-238,1324,y-291,teal,2)
            for d in (-1,1):
                line(1324+d*8,y-269,1324,y-291,teal,2.4)
        for left,right in [(-32.2825,-5.2425),(-5.2425,5.2425),(5.2425,32.2825)]:
            u,v = x+left*sc,x+right*sc
            line(u,y-221,v,y-221)
            for k in (u,v):
                line(k-4,y-216,k+4,y-226,teal,1.6)
                line(k,y-230,k,y-202)
            text((u+v)/2,y-233,'%0.3f'%(right-left),16,teal,'mm')
    for j in range(5):
        line(118+sc*j*2,1330,118+sc*(j+1)*2,1330,[ink,rule][j%2],7)
    text(118,1307,'0',18,ink,'mm')
    text(118+10*sc,1307,'10 m',18,ink,'mm')
    text(1564,258,'南北纵剖',35,serif=True)
    text(2325,260,'从东向西看，南门在左',22,teal,'rm')
    # Looking east, north to the left in geographic convention; diagram
    # uses increasing model Y towards the right, so view from east to west.
    base,cx,zoom = 1283,2012,28.5
    line(1568,base,2314,base,ink,2.)
    for z in LEVELS:
        line(1568,base-z*zoom,2303,base-z*zoom,rule)
        text(1568,base-z*zoom-19,'+%.3f'%z,18,teal)
    plot('B',cx,base,zoom)
    plot('A',cx,base,zoom)
    route(cx-14.88*zoom,base-2.61*zoom,cx+8.73*zoom,base-2.61*zoom)
    text(1568,1327,'深线为中轴剖面，浅棕线补示东侧木梯及室内构件。',22)
    line(72,1370,2328,1370,width=2)
    text(72,1413,'红虚线为穿行视线抽检    /    南门至北间 23.61 m    ·    两层横廊各 55.80 m',24,red)
    text(2328,1413,'塔身上部仅有外壳，隔间与家具待复核。',23,ink,'rm')
    with path.open('xb') as stream:
        image.resize((w,h),Image.Resampling.LANCZOS).save(stream,format='PNG')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('project',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--extract',action='store_true',help=argparse.SUPPRESS)
    args = p.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    if args.extract:
        extract(args.project,args.out)
        return
    with TemporaryDirectory(dir=args.out.parent) as temp:
        data = Path(temp)/'cuts.json'
        subprocess.run([str(ROOT/'.venv-bpy/bin/python'),'-I',__file__,str(args.project),str(data),'--extract'],check=True)
        sheet(json.loads(data.read_text()),args.out)


if __name__=='__main__':
    main()
