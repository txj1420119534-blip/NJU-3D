"""Classify upper openings against ray intersections and material responses."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import yong_screen as panel
from yong_camera import solve,screen,xyz
from revision import digest,read,write,require,expand
from facade_pairs import take,LIT


def positions():
    data=read(panel.table.REF)
    require(digest(panel.table.REF)==panel.table.SHA and data['scale']==20,'Yong observations')
    all_points=[]
    for i,id in enumerate(('52','53')):
        q,_=solve(int(id))
        for k,data_k in enumerate(data['frames'][id]['blocks']):
            for r,j,l,b,v in data_k['headers']:
                u=(l+b)/40.
                locs=[xyz(k,u+du,v/20.+dv)
                      for dv in (-.81,-.61,-.41,.32,.52,.72) for du in np.linspace(-.64,.64,7)]
                all_points.extend((i,*p) for p in screen(q,locs))
    require(len(all_points)==244*42,'sample count')
    return ''.join('%d %.7f %.7f\n'%row for row in all_points).encode('ascii')


def stats(rows,names):
    def measures(r):
        return dict(count=len(r),luma=float(r[:,12].mean()),lit=float(r[:,6].mean()),
                    near_open=float(r[:,8].mean()),open=float(r[:,9].mean()),
                    outside=float(r[:,1].mean()),distance=float(r[:,2].mean()),
                    mirror=float(r[:,13].mean()),fifth=float(r[:,7].mean()),
                    reflections=Counter(names[i] if i>=0 else 'sky'
                                        for i in r[:,10].astype(int)).most_common(6))
    result={}
    for i,count in Counter(rows[:,0].astype(int)).most_common():
        item=rows[rows[:,0]==i]
        require(len(item)==count,'group')
        result[names[i]]=measures(item)
    return dict(all=measures(rows),groups=result)


def inspect(site,delta,study,include,bend,out,scratch):
    cert=panel.loggia_views.hinge_light.tool(study/'panes')
    gate,_=take(bend,'bend',*panel.cameras('bend',site),panel.MESH[1])
    require(gate['assembly']['exchange']==panel.PACKET and gate['gate']==cert,'base images')
    src=HERE/'yong_rays.cpp'
    folder=bend/'bend'
    out.mkdir()
    with TemporaryDirectory(dir=scratch or out,prefix='sz-window-') as td:
        tmp=Path(td)
        exe=tmp/'probe'
        subprocess.run(['g++',*cert['flags'],'-I'+str(include),'-I'+str(study),src,
                        '-l:libembree4.so.4','-o',exe],check=True)
        data=expand(site,delta,tmp/'model')
        require(read(delta/'assembly.json')==gate['assembly'],'inspection input')
        raw=positions()
        buf=subprocess.check_output([exe,tmp/'model/mesh.bin',folder/'layout.txt',folder/'camera.txt',
                                     *map(str,LIT)],input=raw)
    rows=np.frombuffer(buf,'<f4').reshape(244,2,21,14).astype('f8')
    require(np.isfinite(rows).all() and (rows[:,:,:,9]<=rows[:,:,:,8]).all(),'hemisphere')
    table=[item[0] for item in data['materials']]
    result={name:stats(rows[:,i].reshape(-1,14),table)
            for i,name in enumerate(('lintel','opening'))}
    result.update(cpp=digest(src),script=digest(Path(__file__)),renderer=cert['after'],
                  bend=digest(bend/'bend.json'),coordinates=sha256(raw).hexdigest(),
                  observations=panel.table.SHA,rays=sha256(buf).hexdigest())
    write(out/'probe.json',result)
    for k in ('lintel','opening'):
        print(k,result[k]['all'],flush=True)
        for m,r in list(result[k]['groups'].items())[:7]:
            print(m,r['count'],*[round(r[t],3) for t in
                  ('luma','lit','near_open','open','mirror')],r['reflections'][:3],flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for key in ('site','delta','study','include','bend','out'):cli.add_argument(key,type=Path)
    cli.add_argument('--scratch',type=Path)
    inspect(**vars(cli.parse_args()))
