"""Read actual polygon boundaries, including unequal subdivisions across mullions."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import prism_stage
import prism_section as pr
import eave_channel as channel
import eave_validate as gutter
from revision import require,digest,read,write,checked
from check import tri


def seams(row,material):
    v,f,m,t=row
    p=f[m==material]
    coords=v[p].astype(float)
    ids=tri(p)
    a,b,c=v[ids].astype(float).transpose(1,0,2)
    edges=Counter()
    for u,w in zip(np.vstack((a,b,c)),np.vstack((b,c,a)),strict=True):
        edges[(tuple(u),tuple(w))]+=1
    require(max(edges.values())==1,'duplicate directed edge')
    boundary=np.array([(u,w) for u,w in edges if not edges[(w,u)]])
    # A contour may end on the opposite side of an unsplit strip. Work on
    # intervals of the actual common straight line, not welded vertex IDs.
    assignment=np.zeros(len(boundary),int)
    h,l=pr.ruling(pr.BAYS)
    lines=list(zip(h,l,strict=True))
    for side in range(2):
        axis=pr.SECTIONS[:,side]
        lines.extend(zip(axis,axis[1:]))
    coverage=[]
    for k,(start,end) in enumerate(lines):
        d=end-start
        length=np.linalg.norm(d)
        unit=d/length
        dist=boundary-start
        ab=dist@unit
        miss=np.linalg.norm(dist-ab[:,:,None]*unit,axis=2)
        sel=(miss.max(1)<.000015)&(ab.min(1)>-.000015)&(ab.max(1)<length+.000015)
        # Oppositely oriented exact matches have already cancelled. For
        # joints inside the strip set compare the two remaining unions.
        assignment[sel]+=1
        ranges=ab[sel]
        inside=0<k<len(h)-1
        intervals=[]
        for direction in (1,-1):
            u=ranges[(ranges[:,1]-ranges[:,0])*direction>0.]
            if direction<0:u=u[:,::-1]
            u=u[u[:,0].argsort()]
            if len(u)>1:require((u[1:,0]>=u[:-1,1]-.000015).all(),'overlapping seam')
            intervals.append(u)
        knots=np.unique(np.r_[0.,length,ranges.ravel()])
        probes=((knots[1:]+knots[:-1])/2)[np.diff(knots)>.00003]
        def covered(u):
            return ((u[:,0,None]<probes)&(probes<u[:,1,None])).sum(0)
        left,right=map(covered,intervals)
        require(len(probes)>0 and (np.array_equal(left,right) if inside else
                np.all(left+right==1)),'gap in rebate '+str(k))
        coverage.append([k,len(ranges),len(probes),length,float(np.max(miss[sel],initial=0.))])
    require(np.all(assignment==1),'unclassified gap')
    # Distance of the fourth corner to the plane of the first three. The
    # runtime triangles are the real geometry; these are not fabrication panels.
    q=coords[p[:,2]!=p[:,3]]
    n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
    n/=np.linalg.norm(n,axis=1)[:,None]
    offset=abs(((q[:,3]-q[:,0])*n).sum(1))
    return dict(triangles=len(a),unpaired=len(boundary),lines=coverage,
                worst_m=max(k[-1] for k in coverage),
                corner_m=np.percentile(offset,[50,90,100]).tolist())


def check(site,folder,out):
    data,get=prism_stage.verify(site,folder)
    i=[k[0] for k in data['materials']].index('eave_silver')
    joints=seams(get('ridge_glass'),i)
    print('boundaries',joints['unpaired'],joints['worst_m'],joints['corner_m'],flush=True)
    with patch.object(channel,'section',pr.section):
        plain,stats=channel.construct()
        raw=gutter.sweep(data,plain,True)
        actual=gutter.sweep(data,get('ridge_eaves'),False)
    require(stats['profile']==data['meta']['eave']['channel'] and actual['errors']==0 and
            not actual['interior'].get('gap'),'covered gutter')
    shot=gutter.east(data,get)
    require(not any(k and k[0]=='ridge_eaves' and k[2]=='paper' for k in shot),'exposed soffit')
    doc=checked(dict(model=read(folder/'assembly.json'),joints=joints,raw=raw,installed=actual,
                     east=shot,script=digest(Path(__file__)),probes=digest(Path(gutter.__file__))))
    write(out,doc)
    require(read(out)==doc,'boundary report')
    print('boundary report',digest(out),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','folder','out'):cli.add_argument(k,type=Path)
    check(**vars(cli.parse_args()))
