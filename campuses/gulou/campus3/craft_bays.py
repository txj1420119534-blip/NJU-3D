"""Independent relative alignment of West's 51 window axes against archive 2801.

Use bpy Python to read the model. Optionally verify recorded observations from
a lawfully obtained original scan with GIS Python. The geometric statistic is
invariant to a change of model scale. It is not evidence of wall length.
"""
from argparse import ArgumentParser
from pathlib import Path
import hashlib
import json

import numpy as np

SOURCE='https://dawww.nju.edu.cn/info/1201/2801.htm'
SHA='b95d779cb7d77698d5bea32c0d9b5f2cb9671806183451eac30884b93dc12863'
# Full-resolution pixel coordinates of gradient maxima. A pair is the
# left dark edge and right light edge of a sash in the 4086 x 2086 scan.
OBS={
    'upper':[(730,789),(814,869),(985,1046),(1070,1131),(1156,1215),
             (1273,1335),(1357,1422),(1445,1505),(1563,1624),(1647,1710),
             (1732,1795),(1865,1928),(1989,2052),(2078,2140),(2165,2227),
             (2289,2354),(2426,2492),(2518,2583),(2608,2677),(2738,2805),
             (2830,2894),(2919,2986),(3049,3116),(3142,3210),(3234,3303),
             (3434,3502),(3527,3595)],
    'lower':[(725,786),(809,868),(981,1043),(1067,1127),(1151,1212),
             (1270,1331),(1355,1418),(1441,1503),(1559,1621),(1644,1706),
             (1730,1792),(1862,1926),(2290,2355),(2426,2493),(2517,2584),
             (2608,2677),(2737,2805),(2830,2895),(2919,2986),(3050,3118),
             (3143,3210),(3235,3303),(3436,3504),(3530,3599)]
}


def verify_scan(file):
    from PIL import Image
    from scipy.ndimage import gaussian_filter1d
    if hashlib.sha256(file.read_bytes()).hexdigest()!=SHA:
        raise ValueError('Scan mismatch. Do not use a thumbnail.')
    image=np.asarray(Image.open(file).convert('L'),float)
    # Initial picks on a one-third-size contact print. Omit the portal.
    picks=[254,281,338,366,395,434,463,493,532,560,588,631,674,704,732,
           774,818,850,881,922,953,983,1026,1058,1088,1156,1187]
    for row,lo,hi in [('upper',1203,1287),('lower',1413,1518)]:
        line=gaussian_filter1d(np.median(image[lo:hi,:],axis=0),3)
        grad=np.gradient(line)
        edges=[]
        for i,x in enumerate(picks):
            if row=='lower' and 12<=i<=14:
                continue
            q=x*3
            l=np.argmin(grad[q-45:q-8])+q-45
            r=np.argmax(grad[q+8:q+47])+q+8
            if not 50<=r-l<=75:
                raise ValueError((row,i,'implausible width'))
            edges.append((l,r))
        if edges!=OBS[row]:
            raise ValueError((row,'recheck the scan and scipy/Pillow versions'))
    print('Verified both rows from the private scan.')


def compare(centres,row):
    """Leave one whole opening group out at a time, including adjacent sashes."""
    groups=[2,3,3,3,1]+([3] if row=='upper' else [])+[1,3,3,3,2]
    actual=np.array(OBS[row]).mean(axis=1)
    y=np.sort(centres)
    if len(y)!=len(actual) or len(y)!=sum(groups) or np.min(np.diff(y))<1.:
        raise ValueError((row,'unexpected number or spacing of windows'))
    q=np.repeat(np.arange(len(groups)),groups)
    predicted=np.zeros_like(y)
    for i in range(len(groups)):
        keep=q!=i
        # Restrict the planar perspective map to one straight line.
        # x_px = (a*y+b)/(c*y+1)
        design=np.column_stack((y,np.ones_like(y),-actual*y))
        a,b,c=np.linalg.lstsq(design[keep],actual[keep],rcond=None)[0]
        if np.min(1+c*y)<.5 or a-b*c<=0:
            raise ValueError('Projective pole in or near the facade')
        predicted[~keep]=(a*y[~keep]+b)/(1+c*y[~keep])
    err=predicted-actual
    return dict(n=len(y),folds=len(groups),model_axes_m=y.round(5).tolist(),
                observed_px=actual.tolist(),held_out_residual_px=err.round(3).tolist(),
                rms_px=round(float(np.mean(err**2)**.5),3),
                median_abs_px=round(float(np.median(abs(err))),3),
                worst_abs_px=round(float(np.max(abs(err))),3),
                median_pitch_px=float(np.median(np.diff(actual))))


def probe(path):
    import bpy
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),load_ui=False,use_scripts=False)
    obj=bpy.data.objects['gulou_bld_west_east']
    mesh=obj.data
    panes={i for i,m in enumerate(mesh.materials) if '_pane_' in m.name}
    axes={'upper':[],'lower':[]}
    for face in mesh.polygons:
        if face.material_index in panes and face.normal.x>.99:
            centre=obj.matrix_world @ face.center
            axes['upper' if centre.z>5.5 else 'lower'].append(centre.y)
    return {'reference':SOURCE,'scan_sha256':SHA,'dimensions_px':[4086,2086],
            'method':'leave one window group out per floor, horizontal pixel residual only',
            'rows':{row:compare(x,row) for row,x in axes.items()}}


def plot(file,output):
    """Draw an image-free comparison chart on one shared local metre axis."""
    from PIL import Image, ImageDraw, ImageFont
    data=json.loads(file.read_text())
    if data['scan_sha256']!=SHA or data['dimensions_px']!=[4086,2086]:
        raise ValueError('Please regenerate the report from the West asset.')
    bg='#F6F4EB'
    ink='#153A36'
    accent='#AC5732'
    muted='#58726D'
    guide='#CCCEC0'
    teal='#27766D'
    im=Image.new('RGB',(1800,1110),bg)
    draw=ImageDraw.Draw(im)
    fonts={}
    def label(x,y,text,sz=27,color=ink,align='lm',serif=False):
        if (sz,serif) not in fonts:
            style='Serif' if serif else 'Sans'
            fonts[sz,serif]=ImageFont.truetype(
                '/usr/share/fonts/opentype/noto/Noto'+style+'CJK-Regular.ttc',sz,index=2)
        draw.text((x,y),text,fill=color,anchor=align,font=fonts[sz,serif])
    def rule(x1,y1,x2,y2,color=guide,width=2):
        draw.line((x1,y1,x2,y2),fill=color,width=width)
    draw.rectangle((72,49,87,72),fill=accent)
    label(106,59,'NJU–3D      /      鼓楼校区      +      西大楼      /      03',23)
    label(1727,59,'立面复核      /      历史影像  2801',23,accent,'rm')
    rule(72,102,1727,102)
    label(68,169,'东立面的 51 个窗轴',54,serif=True)
    label(1727,174,'水平方向     ·     每次留出整组窗，独立预测这一组的位置',26,muted,'rm')
    label(72,252,'投影位置减图像读数，单位为原图像素。向右偏为正，向左偏为负。',25)
    label(1727,252,'横轴为模型局部 Y，单位 m',23,muted,'rm')
    def px(y):
        return round(1000+y*28.1)
    for key,caption,cy in [('upper','二层',438),('lower','一层',772)]:
        r=data['rows'][key]
        label(72,cy-81,caption,37,serif=True)
        label(72,cy-20,'%d 窗    /    %d 组'%(r['n'],r['folds']),23,muted)
        label(72,cy+34,'均方根差',21,muted)
        label(72,cy+84,'%.3f px'%r['rms_px'],31,accent)
        for i in (-10,0,10):
            y=cy-8*i
            rule(px(-25),y,px(25),y,muted if not i else guide,2)
            label(px(-25)-21,y,('%+d'%i if i else '0'),21,muted,'rm')
        for axis,diff in zip(r['model_axes_m'],r['held_out_residual_px']):
            x=px(axis)
            y=round(cy-8*diff)
            tone=accent if diff>=0 else teal
            rule(x,cy,x,y,tone,5)
            draw.ellipse((x-7,y-7,x+7,y+7),fill=tone)
            if abs(diff)==r['worst_abs_px']:
                label(x-9,y-29,'%.2f'%diff,22,tone,'rm')
            draw.rectangle((x-14,cy+105,x+14,cy+151),fill='#CDD9CD',outline=muted,width=2)
            rule(x,cy+105,x,cy+151,muted,1)
            rule(x-14,cy+124,x+14,cy+124,muted,1)
        if key=='lower':
            label(px(0),cy+128,'门洞',21,muted,'mm')
            for v in (-20,-10,0,10,20):
                label(px(v),cy+185,('%+d'%v if v else '0'),22,muted,'mm')
    rule(72,1015,1727,1015)
    label(72,1061,'据南京大学档案馆《金陵大学的西大楼》扫描件读点，原幅 4,086 × 2,086。',23,muted)
    label(1727,1061,'仅校核相对开间，不提供绝对长度。',23,accent,'rm')
    with output.open('xb') as f:
        im.save(f,format='PNG')


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('file',type=Path)
    parser.add_argument('output',type=Path,nargs='?')
    args=parser.parse_args()
    if args.output and args.file.suffix=='.json':
        plot(args.file,args.output)
    elif args.output:
        report=probe(args.file)
        with args.output.open('x') as out:
            json.dump(report,out,indent=2,allow_nan=False)
            out.write('\n')
    else:
        verify_scan(args.file)
