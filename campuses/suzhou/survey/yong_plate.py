"""Read the two independent renders and plot measurements on a shared scale."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from facade_pairs import Image,ImageDraw,read,text,plate,TEAL,WINE,PAGE,MUTED,require,digest,write
import yong_compare as test

WINDOWS=[('Yong52',(28,28,328,178),'F52  甲栋   槽口右侧的浅色倒影'),
         ('Yong53',(660,28,960,178),'F53  丙栋   阳台与前楼在下缘交叠')]


def draw(site,study,tool,bend,crop,new,court,detail,report,out):
    doc=read(report)
    pair,gate=test.frames(site,bend,crop,study,new,tool)
    rows=test.windows(crop,new,None)
    require(doc['details']==test.details(site,court,detail,pair,gate) and
            doc['script']==digest(Path(test.__file__)) and
            doc['table']==test.panel.table.SHA,'published source')
    for field,path in (('original',crop/'heads.json'),('revised',new/'heads.json'),
                       ('original_views',court/'court.json'),('revised_views',detail/'detail.json')):
        require(doc[field]==digest(path),field)
    for k,row in rows.items():
        r=doc['rows'][k]
        require(r['levels'][-2:]==row['levels'] and
                all(row[v]==r[v] for v in ('count','darker')),'non-photographic values')
    out.mkdir()
    im=Image.new('RGB',(1300,1220),PAGE)
    pen=ImageDraw.Draw(im)
    text(pen,34,47,'勇园    阳台深处的玻璃',36,WINE,True)
    text(pen,1266,47,'东区   /   24      ·      36 次采样      ·      局部放大 2 倍',20,MUTED,anchor='rm')
    for i,(root,label,color) in enumerate(((crop,'原反射参数',WINE),(new,'折射率取 1.50',TEAL))):
        x=34+632*i
        text(pen,x,103,label,23,color,True)
        for j,(name,box,caption) in enumerate(WINDOWS):
            y=135+354*j
            with Image.open(root/'heads'/(name+'.jpg')) as p:
                require(p.width>=box[2] and p.height>=box[3],'photo window')
                w,h=box[2]-box[0],box[3]-box[1]
                im.paste(p.crop(box).resize((w*2,h*2),Image.Resampling.NEAREST),
                         (x+300-w,y+150-h))
            if not i:text(pen,34,y+324,caption,19,MUTED)
    pen.line((34,849,1266,849),fill='#c1c7c2',width=2)
    text(pen,34,895,'窗头与凹口的灰度差',25,TEAL,True)
    text(pen,1266,895,'每根线段连接两版均值，数值越大，明暗反差越强。',18,MUTED,anchor='rm')
    for i,name in enumerate(('52','53')):
        x=34+632*i
        for tick in range(0,151,30):
            u=x+98+tick*3
            pen.line((u,946,u,1128),fill='#d4d7cd')
            text(pen,u,931,str(tick),15,MUTED,anchor='mm')
        for j,block in enumerate('甲乙丙'):
            y=979+58*j
            row=rows[name+'-'+str(j)]
            text(pen,x,y,'F'+name+' '+block,19,MUTED)
            a,b=[r[2] for r in row['levels']]
            require(0<a<b<150,'increasing contrast')
            u,v=[x+98+p*3 for p in (a,b)]
            pen.line((u,y,v,y),fill='#798680',width=3)
            for p,n,c,side in [(u,a,WINE,-1),(v,b,TEAL,1)]:
                pen.ellipse((p-6,y-6,p+6,y+6),fill=c)
                text(pen,p+side*16,y,f'{n:.1f}',18,c,True,anchor='rm' if side<0 else 'lm')
    text(pen,34,1174,'两版使用同一整校、机位、日照和曝光。按两个时刻共 244 处估读窗头取样，图中仅含重建画面。',19,MUTED)
    page=plate(im,out/'yong-glass.jpg')
    page['size']=list(page['size'])
    receipt=dict(page=page,report=digest(report),script=digest(Path(__file__)),rows=rows)
    write(out/'index.json',receipt)
    require(read(out/'index.json')==receipt,'figure')
    print(page,flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','study','tool','bend','crop','new','court','detail','report','out'):
        cli.add_argument(k,type=Path)
    draw(**vars(cli.parse_args()))
