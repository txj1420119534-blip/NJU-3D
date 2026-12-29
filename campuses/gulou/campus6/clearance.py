"""Internal geometry QA on template meshes, independent of lighting or walk sequence."""
from pathlib import Path
from math import pi,cos,sin,hypot
import sys,json
import bpy
from mathutils.bvhtree import BVHTree
import numpy as np


def tree(asset):
    result=[]
    for ob in asset.objects:
        if ob.type=='MESH':
            if not np.allclose(np.array(ob.matrix_world),np.eye(4)):raise ValueError('Not local')
            result.append(BVHTree.FromPolygons([v.co[:] for v in ob.data.vertices],
                  [tuple(t.vertices) for t in ob.data.loop_triangles],all_triangles=True))
    def nearest(p,d,dist=5.2):
        return min((q.ray_cast(p,d,dist)[3] or dist for q in result),default=dist)
    return nearest


def line(vertices):
    for a,b in zip(vertices,vertices[1:]):
        n=max(1,round(hypot(a[0]-b[0],a[1]-b[1])/.127))
        yield from np.linspace(a,b,n,endpoint=False)
    yield vertices[-1]


def routes():
    F=.082
    ext=[(0,-13.377+.341*j,F-1.5+.15*j) for j in range(10)]
    ground=[(0,-10.,F),(0,-2.,F),(0,4.57,F)]
    stairs=[(0,4.914+.359*j,F+.16*(j+1)) for j in range(15)]
    for sign,n,tag in [(-1,8,'west'),(1,9,'east')]:
        x=5.918*sign
        upper=[(0,10.31,F+2.4),(0,21.974,F+2.4),(x,22.823,F+2.4),(x,33.773,F+2.4)]
        north=[(x,33.935+.371*(j-.5),F+2.4-.165*j) for j in range(1,n+1)]
        yield '88778622','south to north '+tag,ext+list(line(ground))+stairs+list(line(upper))+north,.293
    yield '88778622','to classroom',list(line([(0,3.33,F),(-2.95,3.17,F),(-3.611,4.646,F),(-5.393,4.88,F),(-6.188,4.876,F),(-7.351,4.487,F)])),.229
    steps=[(7.537+.301*j,-.08,1.07*(7-j)/7) for j in range(6,-1,-1)]
    inside=[(7.29,-.08,1.07),(4.82,-.08,1.07),(3.09,-.06,1.07),
            (2.698,-2.287,1.07),(2.06,-3.979,1.07),(-.421,-3.979,1.07)]
    yield '156050920','porch to parlour',steps+list(line(inside)),.228


def test():
    records=[]
    for key,title,course,radius in routes():
        obj=bpy.data.collections.get('G06_'+key)
        if not obj:continue
        ray=tree(obj)
        faults=[]
        errors=[]
        headspace=[]
        for x,y,z in course:
            height=.29-ray((x,y,z+.29),(0,0,-1))
            cap=ray((x,y,z+.144),(0,0,1))+.144
            errors.append(abs(height))
            headspace.append(cap)
            clearance=min(ray((x,y,z+h),(cos(a),sin(a),0),radius+.010)
                          for h in (.341,.867,1.346,1.712)
                          for a in (0,pi*.5,pi,pi*1.5))
            if abs(height)>.067 or cap<1.918 or clearance<radius:
                faults.append(np.round([x,y,z,height,cap,clearance],3).tolist())
        record=dict(title=title,way=key,positions=len(course),radius_m=radius,
                    min_headroom_m=round(min(headspace),4),foot_error_m=round(max(errors),4),
                    n_faults=len(faults),faults=faults)
        print(title,len(course),record['min_headroom_m'],record['foot_error_m'],len(faults),faults[:4])
        records.append(record)
    return records


if __name__=='__main__':
    folder=Path(sys.argv[1]).resolve()
    bpy.ops.wm.open_mainfile(filepath=str(folder/'district.blend'),load_ui=False,use_scripts=False)
    records=test()
    if not records:raise ValueError('No study selected')
    with (folder/'clearance.json').open('x') as fp:json.dump(records,fp,indent=2)
    if any(q['n_faults'] for q in records):
        raise ValueError('Revisit blocked routes')
