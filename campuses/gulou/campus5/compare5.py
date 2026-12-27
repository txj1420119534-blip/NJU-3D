"""Verify all five full-res originals. Pack only smaller JPEGs into the portable viewer."""
import argparse
import sys
import json
from pathlib import Path
from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.insert(1,str(HERE.parent/'campus4'))
from compare4 import read,sha,jpeg,groups as four

NOTES={
 'courts':'观察草坪北侧的高差、石墙和台阶。第五稿重做北端台地，冠下补入常绿下木和散叶。',
 'portal':'观察檐下、抱鼓石、墙裙和门侧的浅色灰缝。窗下有亮斑，题字尚不清晰。',
 'lobby':'第五稿在第四稿格井和匾额下加了旧砖墙裙，内墙有来自中庭的暖色反射。室内尺寸待实测。',
 'gate':'朱漆门加了合页、铜钉和细木线。档案照片里三扇门全关，这里留中间通行。',
 'west_front':'立面正交视宽不变。按图读数约 50.75 m，继续保留 51 m 墙长假设。',
 'east_quad':'加密门扇拉手和门罩，树冠与楼前灌木一起调整。请结合门厅特写检查。',
 'site':'五稿均隐藏校外天际线。飞行视角适合看体块关系，近处立面和树木另有单独镜头。',
 'residence':'辛壬楼的历史图纸支持较短的原型。重建年代仍待核对，未按任一版本直接截短。'
}
def groups(first,second,third,fourth,fifth):
    historical=read(HERE.parents[2]/'docs/evidence/campus-04/matched.json')
    for key,title,note,files,rec in four(first,second,third,fourth):
        if [sha(p) for p in files]!=historical[key]['sha256']:
            raise ValueError('Historical source changed '+key)
        image=fifth/(key+'.png')
        own=read(image.with_suffix('.json'))
        for name in ('pose','pixels','seed','samples','engine'):
            if own[name]!=rec[name]:raise ValueError((key,name))
        with Image.open(image) as im:
            if list(im.size)!=rec['pixels']:raise ValueError(key)
            im.verify()
        yield key,title,NOTES.get(key,note),files+[image],own
def main(first,second,third,fourth,fifth,out):
    out.mkdir(exist_ok=True,parents=True)
    rows=[]
    checks={}
    for k,title,note,files,r in groups(first,second,third,fourth,fifth):
        info='Cycles　 /　 %d × %d　 ·　 %d spp　 /　 '%(*r['pixels'],r['samples'])
        info+=('正交视宽 %.1f m'%r['pose']['scale'] if r['pose']['projection']=='ORTHO' else '%.1f mm'%r['pose']['lens'])
        rows.append([title,note,info,*[jpeg(p) for p in files]])
        checks[k]=dict(**r,sha256=[sha(p) for p in files])
    with (out/'compare.html').open('x') as f:
        f.write((HERE/'gallery.html').read_text().replace('__ROWS__',json.dumps(rows,ensure_ascii=False)))
    with (out/'matched.json').open('x') as f:
        json.dump(checks,f,ensure_ascii=False,indent=2)
        f.write('\n')
    print('Verified sets',len(checks))

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for a in ('first','second','third','fourth','fifth','out'):ap.add_argument(a,type=Path)
    main(**vars(ap.parse_args()))
