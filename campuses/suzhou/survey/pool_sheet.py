"""Four pairs of construction stages. Source images are renders only."""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from flight_sheet import Image,ImageDraw,read,text,plate,TEAL,WINE,PAGE,MUTED
from revision import digest,require,write
from hill_views import SHA,LIT

# Whole assembly meshes and scenes. The first two predate the revised eaves.
MODELS={
 'old':('8b80e83c239bb096b379f6dd8072dc55553aaa34517de438fc84fda1eca74db7',
        '46405fa93646d3cca40b06a0f3976f57cbbf8cdc2c402a51f2724d1b9b1bf31a'),
 'wells':('8ab4328624cd1f1958218bd480b5dfd469e8ba5d8383f56ae102029a621a7c0b',
          'd75b27c63ba8891a74abaf5604c4e34e6022fbd76ffd0ad9026372fb3f79b607'),
 'lining':('2b4b729d00b45f798bcd769842b45ffbb59ce97daea9591595669b12b25a20d4',
           '18a201a99314bcd56f439045ff31bcb4644734bbaa9dfa3ac2119ad72b2077a7'),
 'pane':('46ea44a22063cda0658cdcca98dc7b9e944003905fc384bd9cb0a4721aa327eb',
         '36d3c4d4bd481dff509fb6aeec59383f0164e3dce3e77eb624fc5e107610a8d9'),
 'pool':('4b86591261be8af5151694f52e893661781b01e2cc67c27e3ecff895f9d3bb16',
         '3449e21bd0e119fb008d05481e43d694e53815415edbcef4cb36f539fb605792')}
BLOCKS=[
 ('opening','屋面开井',('原直行步道','弯道避开两座采光井'),
  ('old','wells'),False,9,
  [('LinkGarden','桥下'),('Lawn25','踏石'),('Lawn35','井口'),('ShaftEast','东井下方')],
  '先开楼板和覆土，再调整井下木格栅。末行能看到第一步留下的遮挡。'),
 ('soffit','从大厅向上看',('开井后保留旧排布','收短格栅，错开接缝，改折檐'),
  ('wells','lining'),True,4,
  [('WestSky','西井'),('EastSky','东井'),('WestTop','屋面'),('ArcCanopy','悬梯')],
  '两处眼位不同。井口可见范围受实心木条、井壁与玻璃分格共同影响。'),
 ('channel','斜窗内外',('折檐初装','分区调玻璃，补沟盖板和内侧斜框'),
  ('lining','pane'),True,4,
  [('Channel','沟边'),('ArcCanopy','内侧'),('LinkShift','桥南移轴'),('ArcShift','大厅移轴')],
  '最后两行保留传感器偏移和原始画幅比例。每行光照相同，玻璃着色与构件有变化。'),
 ('boughs','穿过连桥',('檐沟版','庭园试色和桥北树形修订'),
  ('pane','pool'),False,4,
  [('Lawn22','F22'),('Lawn35','F35'),('Lawn52','F52'),('Lawn74','F74')],
  '踏石与草坡局部试色。乔木根部未移，调整树高、朝向与可见枝叶，树种和枝形为推定。')]


def series(src,model,roof,spp):
    report=src/'report.json'
    doc=read(report)
    mesh,scene=MODELS[model]
    if roof:
        require(doc['inputs']==dict(mesh=mesh,scene=scene) and doc['sun']==list(LIT),'roof assembly')
        packs=[(src/str(i),r['poses'],r['files'],r['dimensions']) for i,r in enumerate(doc['series'])]
    else:
        require(doc['input']==mesh and doc['scene']==scene and doc['light']==list(LIT)
                and doc['gates']==SHA and doc['poses']==digest(src/'lenses.json'),'hill assembly')
        packs=[(src/'views',read(src/'lenses.json'),doc['photos'],[960,540])]
    shots={}
    for folder,poses,files,shape in packs:
        for key,expected in files.items():
            require(Path(key).name==key and digest(folder/key)==expected,('archive',model,key))
        receipt=read(folder/'run.json')
        names=receipt['frames']
        require(shape==[receipt['width'],receipt['height']] and receipt['spp']==doc['spp']==spp
                and [receipt[k] for k in ('sun','ambient','exposure')]==list(LIT)
                and names==list(poses) and not receipt['motion'],'camera order')
        cameras=[list(map(float,line.split())) for line in (folder/'camera.txt').read_text().splitlines()]
        require(len(cameras)==len(names),'camera count')
        for i,name in enumerate(names):
            path=folder/(name+'.jpg')
            require(name not in shots and path.name in files,'unique shot')
            with Image.open(path) as p:
                require(list(p.size)==shape and p.mode=='RGB','image size')
                p.verify()
            p=poses[name]
            expected=[*p['eye'],*p['target'],p['lens'],p.get('ortho',0),
                      *p.get('offset',[0.,0.] if p.get('roll') else [])]
            if p.get('roll'):expected.append(p['roll'])
            require(cameras[i]==expected and np.isfinite(expected).all(),('camera values',name))
            shots[name]=(path,dict(pose=p,shape=shape,row=cameras[i],
                                   poses=files['camera.txt']),files[path.name])
    require(len(shots)==15,'series size')
    return shots,dict(index=digest(report),engine=doc['tool']['renderer'],mesh=mesh,scene=scene)


def page(out,number,case,inputs):
    key,title,labels,models,roof,spp,choices,caption=case
    (left,a),(right,b)=[series(source,m,roof,spp) for source,m in zip(inputs,models,strict=True)]
    different_engine=number==3
    require((a['engine']!=b['engine'])==different_engine and left.keys()==right.keys(),'pair tool')
    rows={}
    for k,(p,cam,h) in left.items():
        require(cam==right[k][1],('different camera',k))
        rows[k]=dict(camera=cam['poses'],size=cam['shape'],images=[h,right[k][2]])
    heights=[round(640*rows[k]['size'][1]/rows[k]['size'][0]) for k,_ in choices]
    height=155+sum(h+26 for h in heights)
    im=Image.new('RGB',(1360,height),PAGE)
    g=ImageDraw.Draw(im)
    text(g,30,40,'南雍楼   /   '+title,33,WINE,True)
    text(g,1330,40,f'同机位实渲      {spp} 样本 / 像素      {number:02}   /   04',21,MUTED,anchor='rm')
    for j,label in enumerate(labels):
        text(g,30+j*660,92,label,23,WINE if not j else TEAL,True,max_width=640)
    y=120
    for (name,label),high in zip(choices,heights,strict=True):
        pics=[]
        for j,source in enumerate((left,right)):
            with Image.open(source[name][0]) as picture:
                pics.append(np.asarray(picture,dtype=np.int16))
                im.paste(picture.resize((640,high),Image.Resampling.LANCZOS),(30+j*660,y))
        delta=int((np.abs(pics[0]-pics[1]).max(2)>12).sum())
        require(delta>100,('no visible change',name))
        rows[name]['delta_gt12']=delta
        x=30+max(76,22*len(label)+20)
        g.rectangle((30,y-2,x,y+34),fill=WINE)
        text(g,(x+30)//2,y+16,label,17,PAGE,True,anchor='mm')
        y+=high+26
    text(g,30,height-27,caption,18,MUTED,max_width=1296)
    item=plate(im,out/('hill-'+key+'.jpg'))
    item['size']=list(item['size'])
    return dict(output=item,inputs=[a,b],spp=spp,measured=rows,shown=[k for k,_ in choices])


def main(folders,out):
    out.mkdir()
    pages=[]
    pairs=(folders[:2],folders[2:4],folders[3:5],folders[5:7])
    for i,(block,sources) in enumerate(zip(BLOCKS,pairs,strict=True)):
        page_info=page(out,i+1,block,sources)
        print(block[0],page_info['output'],flush=True)
        pages.append(page_info)
    info=dict(script=digest(Path(__file__)),sun=list(LIT),pairs=pages)
    record=out/'hill-pairs.json'
    write(record,info)
    require(info==read(record),'readback')
    print('verified',digest(record),flush=True)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('folders',type=Path,nargs=7,
                   help='old, wells, roof-wells, roof-lining, roof-pane, pane, pool')
    p.add_argument('out',type=Path)
    main(**vars(p.parse_args()))
