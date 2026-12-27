"""Verify all four full-res originals. Pack only smaller JPEGs into the portable viewer."""
import argparse
import sys
import json
from pathlib import Path
from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.insert(1,str(HERE.parent/'campus3'))
from compare import read,sha,jpeg,groups as three

NOTES={
    'courts':'四稿根据规划地形图调整中轴地面与各栋地坪。北侧台坎暂作顺坡，远处城区为背景示意。',
    'portal':'四稿重做石作、门扇细部和抱鼓石。相机固定，下午斜光改变了藤叶和柱脚的阴影。',
    'lobby':'与校方存档影像对读后，四稿增加彩绘格井、朱漆柱、匾额、壁灯和楼梯细部。格井数量和净高仍属推定。',
    'west_front':'四稿用校方图纸量得外边线约 50.75 米，保留 51 米的模型假设。正交视宽一致。',
    'site':'一稿平地，二、三稿根据遥感高程估算，四稿加入规划大纲里的历史地形读数。本机位关闭校外天际线。',
    'residence':'校方地形图支持较短的辛壬楼方案。此处仍保留较长的原型，待复核年代和扩建范围。',
}
def groups(first,second,third,fourth):
    historical=read(HERE.parents[2]/'docs/evidence/campus-03/matched.json')
    for key,title,note,files,rec in three(first,second,third):
        if [sha(p) for p in files]!=historical[key]['sha256']:
            raise ValueError('Historical source changed '+key)
        image=fourth/(key+'.png')
        own=read(image.with_suffix('.json'))
        for name in ('pose','pixels','seed','samples','engine'):
            if own[name]!=rec[name]:raise ValueError((key,name))
        with Image.open(image) as im:
            if list(im.size)!=rec['pixels']:raise ValueError(key)
            im.verify()
        yield key,title,NOTES.get(key,note),files+[image],own
def main(first,second,third,fourth,out):
    out.mkdir(exist_ok=True,parents=True)
    rows=[]
    checks={}
    for k,title,note,files,r in groups(first,second,third,fourth):
        info='Cycles　 /　 %d × %d　 ·　 %d spp　 /　 '%(*r['pixels'],r['samples'])
        info+=('正交视宽 %.1f m'%r['pose']['scale'] if r['pose']['projection']=='ORTHO' else '%.1f mm'%r['pose']['lens'])
        rows.append([title,note,info,*[jpeg(p) for p in files]])
        checks[k]=dict(**r,sha256=[sha(p) for p in files])
    with (out/'compare.html').open('x') as f:
        f.write((HERE/'gallery.html').read_text().replace('__ROWS__',json.dumps(rows,ensure_ascii=False)))
    with (out/'matched.json').open('x') as f:
        json.dump(checks,f,ensure_ascii=False,indent=2)
        f.write('\n')
    print('Verified quartets',len(checks))

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for a in ('first','second','third','fourth','out'):ap.add_argument(a,type=Path)
    main(**vars(ap.parse_args()))
