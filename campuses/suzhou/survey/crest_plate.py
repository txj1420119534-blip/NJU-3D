"""Compare three views of the last board and audit all 30 renders."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'guide')]
from crest_views import shots,PICKS
from terrace_plate import images,read,text,plate,TEAL,WINE,PAGE,MUTED
from garden_review import TRIAL,REVISED,LIT,fixed,rise,digest,write,require


def visit(folder,mode,sequence,model):
    spec=read(folder/'review.json')
    camera=read(folder/'poses.json')
    require(spec['mode']==mode and spec['sha256']==model and
            spec['poses']==digest(folder/'poses.json') and spec['spp']==9 and
            list(spec['light'])==list(LIT),'scene and lens')
    require(camera==json.loads(json.dumps(sequence,allow_nan=False)),'shot list')
    frames=images(folder/'views',spec['images'],camera)
    require(set(spec['images'])=={'camera.txt','layout.txt','run.json',*(k+'.jpg' for k in camera)},
            'rendered images')
    return frames,dict(camera=camera,render=spec,session=digest(folder/'review.json'))


def compare(groups,a,b):
    doc={}
    old,previous=groups[a]
    new,current=groups[b]
    for key in old.keys()&new.keys():
        require(previous['camera'][key]==current['camera'][key],'lens '+key)
        diff=np.abs(np.asarray(old[key]).astype('i2')-np.asarray(new[key]))
        doc[key]=dict(changed_gt12=int((diff.max(2)>12).sum()),mae=float(round(diff.mean(),5)))
    return {k:doc[k] for k in sorted(doc)}


def build(work,probe,prior,revision,early,final,measures,out):
    manifest=read(work/'assembly.json')
    delta=read(work/'campus.json')
    require(digest(work/'mesh.bin')==delta['mesh'] and len(delta['parts'])==21,'workset')
    full=manifest['mesh']
    groups={
        'prior':visit(prior,'prior',rise(),TRIAL),
        'revised':visit(revision,'revised',rise(),REVISED),
        'fixed':visit(early,'fixed',fixed(),REVISED),
        'full':visit(final,'full',shots('full')[0],full)}
    require(sum(len(pair[0]) for pair in groups.values())==30,'30 photographs')
    comparison={}
    for a,b in [('prior','revised'),('revised','full'),('fixed','full')]:
        dif=compare(groups,a,b)
        require(len(dif)==(3 if a=='fixed' else 6),a+' vs '+b)
        comparison[f'{a}_to_{b}']=dif
    light=read(probe)
    require(light['model']==full and light['work']==delta['mesh'],'lamp file')
    check=light['result']
    require(check['revision']['samples']==185 and check['revision']['clear']==179 and
            check['revision']['exit_view']['frustum']==0,'ray check')
    doc=dict(model=manifest,patch=delta['mesh'],optics=read(work/'views.json'),
             test=digest(probe),lamp=check,unchanged_obstructions=[
                r for r in light['details']['revision'] if r['centre']],
             shots={k:s for k,(_,s) in groups.items()},pairs=comparison,
             scripts={p.name:digest(p) for p in (Path(__file__),HERE/'terrace_plate.py')})
    if measures:
        results=read(measures)
        require(results['models']==[REVISED,full] and
                results['shots']==[groups[g][1]['session'] for g in ('revised','full')],'photometry')
        doc['colours']=results
    im=Image.new('RGB',(1376,1472),PAGE)
    g=ImageDraw.Draw(im)
    text(g,38,45,'南雍楼   /   连桥下的视线',33,WINE,True)
    text(g,1338,45,'苏州校区    东区 08',22,MUTED,anchor='rm')
    text(g,38,103,'花池与灯列修订后',24,WINE,True)
    text(g,698,103,'调整排字与右侧下层玻璃后',24,TEAL,True)
    captions=[
        (1,'72.00 s','底座向南挪约 72 厘米，台阶灯从排字旁露出'),
        (3,'72.40 s','近处的独立字，右上可见外侧玻璃的反射'),
        (8,'73.40 s','越过字牌后，斜玻璃上仍能看见对面的红窗')]
    for j,(i,title,caption) in enumerate(captions):
        require(i in PICKS,'pair')
        y=137+431*j
        for x,source in ((38,'revised'),(698,'full')):
            im.paste(groups[source][0][f'Rise{i:02}'].resize((640,360),Image.Resampling.LANCZOS),(x,y))
        text(g,38,y+391,title,21,TEAL,True)
        text(g,203,y+391,caption,21,max_width=1125)
    g.line((38,1424,1338,1424),fill='#c8c8be')
    text(g,38,1449,'模型实渲    /    每行位置、焦距、相机滚转与照明一致    /    时间对应校方穿越机影片，临时排字只作参照',18,MUTED,max_width=1300)
    out.mkdir()
    info=plate(im,out/'Crest.jpg')
    info['size']=list(info['size'])
    doc['plate']=info
    write(out/'record.json',doc)
    require(doc==read(out/'record.json'),'plate readback')
    print('plate',info,digest(out/'record.json'),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('work','probe','prior','revision','early','final','out'):cli.add_argument(k,type=Path)
    cli.add_argument('--measures',type=Path)
    build(**vars(cli.parse_args()))
