"""Hold the camera, geometry, sun and samples fixed during the glass study."""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from facade_pairs import Image,read,write,require,digest,take
import yong_glass as glass
import yong_screen as panel


def frames(site,bend,crop,study,new,tool):
    pair=take(bend,'bend',*panel.cameras('bend',site),panel.MESH[1])[0]
    require(pair['gate']==glass.hinge_light.tool(study/'panes') and
            pair['assembly']['exchange']==panel.PACKET,'baseline')
    gate=glass.tool(tool/'panes')
    require(pair['gate']['after']==gate['before'],'lighting pair')
    panel.crop_gate(crop,site,pair)
    panel.crop_gate(new,site,dict(pair,gate=gate))
    a,b=[read(f/'heads.json') for f in (crop,new)]
    require(a['pictures']['camera.txt']==b['pictures']['camera.txt'] and
            read(crop/'heads/run.json')['source_sha256']==read(new/'heads/run.json')['source_sha256'],
            'high sampling')
    return pair,gate


def windows(crop,new,photos):
    data=read(panel.table.REF)
    require(digest(panel.table.REF)==panel.table.SHA,'observations')
    groups={}
    all_rows=[]
    for name,item in data['frames'].items():
        key='Yong'+name+'.jpg'
        images=[(panel.gray(f/'heads'/key),panel.BOX[:2]) for f in (crop,new)]
        ref=None
        if photos is not None:
            f=photos/('F-'+name+'.jpg')
            require(digest(f)==item['hash'],'reference')
            ref=panel.gray(f)
        q,_=panel.pose.solve(int(name))
        for j,block in enumerate(item['blocks']):
            v=panel.probe(q,int(name),j,block,ref,images,data['scale'])
            groups[name+'-'+str(j)]=v
            all_rows.append(v)
    groups['all']=np.concatenate(all_rows,axis=1)
    result={}
    for k,v in groups.items():
        row=dict(count=v.shape[1],levels=v.mean(1).round(4).tolist(),
                 darker=int((v[-1,:,1]<v[-2,:,1]).sum()))
        if photos is not None:
            errors=abs(v[1:]-v[0])
            row['mae']=errors.mean(1).round(4).tolist()
            row['closer']=(errors[1]+1<errors[0]).sum(0).tolist()
            row['worse']=(errors[0]+1<errors[1]).sum(0).tolist()
        result[k]=row
    require(result['all']['count']==244,'all 244 readings')
    return result


def details(site,court,detail,pair,gate):
    a=take(court,'court',*panel.cameras('court',site),panel.MESH[1])[0]
    b=take(detail,'detail',*panel.cameras('detail',site),panel.MESH[1])[0]
    require(a['assembly']==b['assembly']==pair['assembly'] and
            a['gate']==pair['gate'] and b['gate']==gate and
            a['pictures']['layout.txt']==b['pictures']['layout.txt'],'same model')
    result={}
    for k,pose in b['poses'].items():
        require(a['poses'][k]==pose,'registered camera')
        with Image.open(court/'court'/(k+'.jpg')) as old, Image.open(detail/'detail'/(k+'.jpg')) as new:
            diff=abs(np.array(old,dtype='i2')-np.array(new,dtype='i2'))
            result[k]=[float(diff.mean()),int((diff.max(2)>12).sum())]
    return result


def run(site,study,tool,bend,crop,new,out,photos,court,detail):
    pair,gate=frames(site,bend,crop,study,new,tool)
    data=windows(crop,new,photos)
    doc=dict(levels=['lintel','opening','contrast'],photos=photos is not None,
             original=digest(crop/'heads.json'),revised=digest(new/'heads.json'),
             script=digest(Path(__file__)),table=panel.table.SHA,rows=data)
    if court or detail:
        require(court and detail,'both close-ups')
        doc.update(details=details(site,court,detail,pair,gate),
                   original_views=digest(court/'court.json'),revised_views=digest(detail/'detail.json'))
    write(out,doc)
    require(read(out)==doc,'readback')
    print(data['all'],flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for key in ('site','study','tool','bend','crop','new','out'):cli.add_argument(key,type=Path)
    for key in ('photos','court','detail'):cli.add_argument('--'+key,type=Path)
    run(**vars(cli.parse_args()))
