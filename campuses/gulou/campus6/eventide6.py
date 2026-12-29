"""Blue-hour lighting sheets for the optional independent Gulou VI photographs.

Only actual luminous surfaces are used for the road lanterns. Read the
evaluated mesh and transform, including any local changes in ground level.
The evening occupancy, street-light power, rain and lighting dates are
art direction. Do not use these estimates for a lighting survey.
"""
import argparse,json,sys
from pathlib import Path
import numpy as np
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry6 import Stage
from travelling6 import digest


def accents():
    """Photographic fill, not surveyed installations. Right-handed stage in m.

    Use narrow warm sources to rake across the relief. Positions and targets
    are independent of lens, station and exposure, including on the opposite
    side of the building and in the secondary rays in wet paving.
    """
    keys=[]
    def spot(origin,target,rgb,angle):
        direction=np.subtract(target,origin)
        dist=np.linalg.norm(direction)
        if not 0<dist<36:raise ValueError((origin,target))
        keys.append([*origin,*rgb,dist+5.,*(direction/dist),np.cos(np.deg2rad(angle))])
    for sign in (-1,1):
        # Hankou Road – outside the pedestrian openings, across the two piers.
        spot((-29.50+sign*5.55,-350.85+sign*.62,-5.38),
             (-30.14+sign*4.96,-344.81+sign*.56,-5.26),(10.96,7.74,4.96),32.)
        # Star-facing tower, creepers, stone plinth and lower wings.
        spot((2.97+sign*4.7,-18.3+sign*.76,10.4),
             (1.86+sign*2.54,-11.8+sign*.407,16.6),(21.63,13.53,6.53),27.)
        spot((3.12+sign*4.45,-16.44+sign*.72,1.23),
             (2.09+sign*2.32,-12.4+sign*.38,5.27),(8.47,5.51,3.33),29.)
        for side in (11.5,23.5):
            spot((3.03+sign*side,-18.34+sign*side*.16,2.32),
                 (1.36+sign*side,-8.57+sign*side*.16,9.47),(23.35,13.68,6.32),31.)
        # Auditorium (east) and museum (north).
        spot((-11.54-sign*.64,-102.85+sign*4.36,-1.87),
             (-18.97-sign*.32,-103.10+sign*2.88,2.54),(22.34,11.92,5.15),28.)
        spot((37.46+sign*7.33,-239.38+sign*1.12,-5.73),
             (38.52+sign*5.92,-248.4+sign*.91,.84),(35.77,20.31,9.43),34.)
    spot((3.08,-20.39,23.6),(1.47,-9.44,27.89),(56.75,28.28,13.26),23.)
    spot((-11.31,-102.04,4.47),(-19.72,-103.1,8.41),(18.21,8.28,4.77),32.)
    spot((37.12,-240.81,3.48),(38.74,-250.54,7.41),(38.25,20.27,9.78),40.)
    # The library lettering is set on three narrow panels facing west.
    for side in (-1,0,1):
        x=-13.403-side*.494
        y=-282.38+side*3.217
        spot((x-4.24,y-.67,-2.76),(x,y,-1.28),(9.91,6.57,3.15),25.)
    return keys


def clusters(xyz,tri):
    verts,faces=np.unique(tri,return_inverse=True)
    a,b,c=faces.reshape(-1,3).T
    adj=coo_matrix((np.ones(2*len(a),'B'),(np.r_[a,a],np.r_[b,c])),shape=(len(verts),)*2)
    count,member=connected_components(adj,directed=False)
    if not np.all(member[a]==member[b]) or not np.all(member[a]==member[c]):raise ValueError('Partition')
    points=xyz[verts].astype(float)
    lo=np.full((count,3),np.inf);hi=-lo.copy()
    np.minimum.at(lo,member,points)
    np.maximum.at(hi,member,points)
    return .5*(hi+lo),hi-lo,member[a]


def prepare(stage,dest):
    s=Stage(stage)
    dest.mkdir(parents=True,exist_ok=False)
    special=[]
    for j,m in enumerate(s.palette):
        label=m['label'];kind=m['mode']
        if 'iron_lamp' in label:code=-1
        elif kind==8 or label.endswith(('_bulb','_east_light_01','_museum_light_01')):code=1
        elif kind==27 or label.startswith('gulou_skyline06_') and kind==2:code=2
        elif kind==2 and 'screen_glass' not in label and 'lens' not in label:code=3
        else:continue
        special.append((j,code))
    panes={j for j,k in special if k==3}
    lamps={j for j,k in special if k==1}
    heads=[]
    bases=[]
    windows=0
    source=digest(stage/'survey.geo')
    # Per-face lookup refers only to a physical pane, never to an image.
    # Its centre and section dimensions will be transformed in one instance.
    maps=[]
    for mesh,(xyz,tri,mat) in enumerate(s.geo):
        name=s.parts[mesh]['name']
        road=name=='gulou_lamps_02'
        relevant=np.unique(mat)
        for j in relevant:
            j=int(j)
            bulb=road and 'cream' in s.palette[j]['label']
            if not bulb and j not in panes and j not in lamps:continue
            picked=np.flatnonzero(mat==j)
            c,size,keys=clusters(xyz,tri[picked])
            users=s.users[mesh]
            if j in panes:
                for inst in users:
                    t=s.instances[inst]
                    centers=c@t[:,:3].T+t[:,3]
                    span=size@abs(t[:,:3]).T
                    maps.append((int(inst),picked,keys,np.c_[centers,span]))
                    windows+=len(c)
                continue
            for inst in users:
                t=s.instances[inst]
                centers=c@t[:,:3].T+t[:,3]
                extent=size@abs(t[:,:3]).T
                for lamp_index,(p,r) in enumerate(zip(centers,extent)):
                    if bulb:
                        if abs(r[2]-.33)>.01:raise ValueError(('Unexpected lantern',p,r))
                        bases.append((mesh,j))
                        heads.append((p,0))
                    elif name=='gulou_court_milk_06':heads.append((p,1))
                    elif 'gate hardware' in name:heads.append((p,2))
                    elif name.startswith('gulou_bld_88778617_') and 'lampglass' in s.palette[j]['label']:
                        if r.max()<.55:heads.append((p,4))
                        elif r[1]>10 and r[2]<.111:
                            # Sample the actual long ceiling tube. A single
                            # point at the midpoint produces a dark doorway.
                            # The longer world dimension is parallel to
                            # the facade. Fit the line directly in world XY.
                            u=xyz[tri[picked[keys==lamp_index]].ravel()]
                            a=u@t[:,:3].T+t[:,3]
                            line=np.linalg.svd(a-p,full_matrices=False)[2][0]
                            line*=np.sign(line[1])
                            half=float(np.max(abs((a-p)@line)))
                            for j1 in range(-2,3):heads.append((p+line*j1*.4*half,5))
                    elif 'exterior' in name or '_entry_opal' in name or name.endswith('portal'):heads.append((p,3))
    if len(set(bases))!=1 or len(bases)<20:raise ValueError('Road lamp material')
    with (dest/'panes.bin').open('xb') as buf:
        buf.write(b'EVEN0601')
        np.array([len(s.parts),len(s.objects),len(s.palette),len(special),*bases[0],len(maps)],'<u4').tofile(buf)
        np.array(special,'<i4').tofile(buf)
        for inst,idx,keys,rows in maps:
            np.array([inst,len(idx),len(rows)],'<u4').tofile(buf)
            np.column_stack((idx,keys)).astype('<u4').tofile(buf)
            rows.astype('<f4').tofile(buf)
    # The same physical positions are used both for direct surface lighting
    # and for small visible-source scatter. Lamp colours are scene linear.
    street=[([9.45,5.01,1.92],15.2),([5.7,3.5,1.83],12.0),
            ([6.4,4.5,2.53],10.1),([3.8,2.4,1.2],8.3),
            ([3.87,2.45,1.37],8.2),([2.83,2.13,1.43],7.7)]
    points=[]
    for p,k in heads:
        color,r=street[k]
        # Four close-set sources illuminate the letters from only 0.5 m.
        if k==2 and p[2]>-2.5:color,r=[.82,.56,.267],4.2
        if not (-800<p[0]<600 and -1100<p[1]<420 and -45<p[2]<110):
            raise ValueError(('Campus search bounds',p))
        points.append([*p,*color,r,0.,0.,-1.,-.83])
    fill=accents()
    points.extend(fill)
    with (dest/'lamps.txt').open('x') as out:np.savetxt(out,np.asarray(points),'%.7f')
    note=dict(source=source,materials=digest(stage/'survey.parts.json'),panels=windows,lights=len(points),
              road=len(bases),types=[sum(k==i for _,k in heads) for i in range(len(street))],fill=len(fill),
              panes=digest(dest/'panes.bin'),fixtures=digest(dest/'lamps.txt'))
    with (dest/'source.json').open('x') as f:json.dump(note,f,indent=2)
    print('Light plan',note,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage',type=Path)
    p.add_argument('look',type=Path)
    a=p.parse_args()
    prepare(a.stage,a.look)


if __name__=='__main__':main()
