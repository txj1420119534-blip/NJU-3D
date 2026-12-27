"""Build the portable 01–03 contact sheets from actual renders with saved poses."""
import argparse
import base64
import hashlib
from io import BytesIO
import json
from pathlib import Path
from PIL import Image

HERE=Path(__file__).resolve().parent
MATCH={
'courts':('中央庭院','看中轴两侧的树冠层次、东西大楼和大礼堂前的高差。'),
'portal':('北大楼 · 南门','观察藤叶、门扇迎光面、石柱和窗前灌木。'),
'lobby':('北大楼 · 门厅','对照墙柱、灯罩、吊灯框架、天花木线及地面嵌边。'),
'gate':('大礼堂 · 东门','留意排水、石墙、门板表面与屋面瓦垄。'),
'stalls':('大礼堂 · 池座','比较讲台两侧、灯具、铜饰及舞台后方光线。'),
'balcony':('大礼堂 · 楼座','向下看台唇与席位。座椅采用实例，座位数待核。'),
'west_hero':('西大楼 · 草坪东望西','首稿到二稿调整了尺度。三稿集中处理砖石、窗玻璃和绿化。'),
'west_front':('西大楼 · 东立面','正交视宽相同。二稿、三稿均沿用 51 m 的假定墙长。'),
'west_reverse':('西大楼 · 西立面','对读背侧窗轴与门前台阶。树木与背景隐藏。'),
'west_detail':('西大楼 · 门套','对照题字、石材纹理、通风百叶、灌木与秋藤。'),
'west_lobby':('西大楼 · 门厅','入口机位固定。比较两侧门扇、墙裙、楼梯和室内木饰面。'),
'east_quad':('东大楼','由首版体量到开窗、屋顶，再看新树群与场地标高的关系。'),
'archive':('校史博物馆','北面入口、两侧坡屋面与周边楼体。现代图书馆仍为背景模型。'),
'west_quad':('西南楼','观察前庭与檐角，三稿补做窗套及落水管。'),
'south_quad':('东南楼','比较工字形两翼与庭院。仍缺少可定位墙体的独立尺寸图。'),
'residence':('历史宿舍群','比较四栋楼的屋面、树木和西侧高差。辛壬楼长度另有候选方案。'),
'track':('运动场东侧','平坦球场与坡地相接。东侧老宿舍采用西低东高的假设。'),
'library':('图书馆片区','老馆与现代楼群间的相对高度和树冠围合。'),
'site':('校区全景','首版平地，二稿相对地形，三稿综合多种尺度重估坡面。')
}

def read(p):
    return json.loads(p.read_text())

def sha(p):
    with p.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()

def jpeg(path):
    with Image.open(path) as im:
        rgb=Image.new('RGB',im.size,'#ebe7dd')
        im=im.convert('RGBA')
        rgb.paste(im,mask=im.getchannel('A'))
        rgb.thumbnail((996,880),Image.Resampling.LANCZOS)
        stream=BytesIO()
        rgb.save(stream,format='JPEG',quality=85,optimize=True)
        return 'data:image/jpeg;base64,'+base64.b64encode(stream.getvalue()).decode('ascii')

def groups(first,second,third):
    evidence=read(HERE.parents[2]/'docs/evidence/campus-02/manifest.json')['views']
    for k,(title,note) in MATCH.items():
        images=[base/(k+'.png') for base in (first,second,third)]
        records=[read(p.with_suffix('.json')) for p in images]
        for field in ('pose','pixels','seed','samples','engine'):
            if any(r[field]!=evidence[k][field] for r in records):
                raise ValueError(f'Mismatch {k}: {field}')
        if sha(images[0])!=evidence[k]['baseline']['sha256'] or sha(images[1])!=evidence[k]['sha256']:
            raise ValueError('Historical checksum differs: '+k)
        for p in images:
            with Image.open(p) as im:
                if list(im.size)!=records[0]['pixels']:raise ValueError(k)
                im.verify()
        yield k,title,note,images,records[-1]

def main(first,second,third,out):
    out.mkdir(exist_ok=True,parents=True)
    rows=[]
    checks={}
    for k,title,note,files,r in groups(first,second,third):
        info='Cycles　 /　 %d × %d　 ·　 %d spp　 /　 '%(*r['pixels'],r['samples'])
        info+=('正交视宽 %.1f m'%r['pose']['scale'] if r['pose']['projection']=='ORTHO' else '%.1f mm'%r['pose']['lens'])
        rows.append([title,note,info,*[jpeg(p) for p in files]])
        checks[k]=dict(**r,sha256=[sha(p) for p in files])
    with (out/'compare.html').open('x') as f:
        f.write((HERE/'gallery.html').read_text().replace('__ROWS__',json.dumps(rows,ensure_ascii=False)))
    with (out/'matched.json').open('x') as f:
        json.dump(checks,f,ensure_ascii=False,indent=2)
        f.write('\n')
    print('Verified triptychs',len(checks))

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for a in ('first','second','third','out'):ap.add_argument(a,type=Path)
    main(**vars(ap.parse_args()))
