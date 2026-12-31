"""Cross-check the continuous clearance tool with GEOS and synthetic geometry."""
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
from shapely import LineString, MultiPoint


def require(ok, why):
    if not ok:
        raise ValueError(why)


def distance(v, line, low, high):
    # Form a convex hull of inside vertices and all edge/plane intersections,
    # without using the clipper or the edge traversal of the C++ implementation.
    xy = [q[:2] for q in v if low <= q[2] <= high]
    for u, w in zip(v, np.roll(v, 1, axis=0)):
        a, b = sorted([u, w], key=lambda t: t[2])
        for z in (low, high):
            if a[2] < z < b[2]:
                p = ((z - a[2]) * b + (b[2] - z) * a) / (b[2] - a[2])
                xy.append(p[:2])
    if not xy:
        return .5
    return min(.5, MultiPoint(xy).convex_hull.distance(line))


def run(tool, folder):
    rng = np.random.default_rng(7834)
    # Each pose has a separate y lane, only its own test can approach it.
    cases = [
        # A thin edge only 0.384 m from the middle of the stride. Both
        # endpoint clearances exceed 0.385 m.
        [[.05,.384,.17],[.05,.384,1.52],[.05,.51,.56]],
        [[.05,.3855,.17],[.05,.3855,1.52],[.05,.51,.56]],
        [[-.2,-.2,.3],[.6,-.2,.3],[0,.5,.3]],
        [[-.2,-.2,1.715],[.6,-.2,1.715],[0,.5,1.715]],
        [[.05,.1,.03]]*3, [[.05,.1,.035]]*3,
        [[.05,.1,.04],[.05,.1,.041],[.05,.1,.04]],
        [[.01,-.4,-.2],[.01,.41,2.2],[.01,.41,.55]],
        [[0,0,-.1],[.05,.01,-.3],[.1,0,2.]],
        [[.05,-.07,1.7],[.05,-.07,1.8],[.05,-.06,1.73],[.05,-.03,1.7]],
    ]
    fixed = len(cases)
    for i in range(960):
        a = rng.uniform([-.68,-.65,-1.1],[.68,.65,2.83],(3+i%2,3))
        if i%12 == 0:
            a[:,0] = a[0,0]
        if i%13 == 0:
            a[:,2] = a[0,2]
        cases.append(a)
    first = 0
    expected = []
    layout = ['SJ01 1 '+str(len(cases)), 'sample 127 0 0']
    samples = []
    binary = folder/'scene.bin'
    with binary.open('xb') as f:
        for i, verts in enumerate(cases):
            a = np.asarray(verts, '<f4')
            x, y, z = (0, i*8, 0)
            line = np.array([[x,y,1.63],[x+.10,y,1.63]])
            ang, scale = 0., 1.
            if i >= fixed:
                ang, scale = rng.uniform([-math.pi,.41],[math.pi,1.29])
                line[1,2] += rng.uniform(-.028,.026)
                line[:, :2] += rng.uniform(-.24,.24,2)
            pose = np.array([x,y,z,ang,scale], '<f4')
            idx = [0,1,2,len(a)-1 if len(a)==4 else 2]
            layout.append(f'item{i} {first} {len(a)} 1 1 0')
            for arr in (a,np.array(idx+[0],'<u4'),pose):
                f.write(arr.tobytes())
            first = f.tell()
            x, y, z, ang, scale = map(float, pose)
            c, s = math.cos(ang), math.sin(ang)
            v = ([x,y,z] + (a @ np.array([[c,s,0],[-s,c,0],[0,0,1.]]))*scale)
            l = LineString(line[:,:2])
            values = (l, min(line[:,2])-1.63+.034, max(line[:,2])+.084)
            best = distance(v[:3], *values)
            if len(a)==4:
                best = min(best, distance(v[[0,2,3]], *values))
            expected.append(best)
            for j, p in enumerate(line):
                samples.append(' '.join(map(str,[i+1,j,*p])))
    spec = folder/'layout.txt'
    spec.write_text('\n'.join(layout)+'\n')

    def invoke(data):
        return subprocess.run([tool,binary,spec],text=True,input=data,
                              stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    src = '\n'.join(samples)+'\n'
    proc = invoke(src)
    require(proc.returncode==0,proc.stderr)
    rows = proc.stdout.splitlines()
    require(len(rows)==len(cases), 'case count')
    worst = 0.
    for i, (line, answer) in enumerate(zip(rows,expected,strict=True)):
        a, b, gap, p, j, face = line.split()
        require(int(a)==i+1 and b=='1' and math.isfinite(float(gap)), line)
        if answer<.5-1.e-8:
            require((int(p),int(j),int(face))==(i,0,0), line)
        err = abs(float(gap)-answer)
        require(err<1.e-9, (i,line,answer))
        worst = max(worst,err)
    require(expected[0]<.385<expected[1] and math.hypot(.05,expected[0])>.385,
            'between contacts')
    require(expected[4]==.5 and 0<expected[5]<.385,'lower bound')
    decline = ['',samples[0],samples[1],src+'4 0 0 0 0\n',
               '1 0 0 0 2\n1 1 .105 0 2','1 0 0 0 2\n1 1 .04 .03 2.029',
               '1 0 0 0 2\n1 2 .05 .03 2.001',src+'oops']
    for data in decline:
        require(invoke(data).returncode!=0,'accepted invalid route')
    binary.write_bytes(binary.read_bytes()[:-1])
    require(invoke(src).returncode!=0,'accepted truncated scene')
    return dict(cases=len(rows),maximum_m=worst,negative=len(decline)+1,
                first_gap_m=expected[0],endpoint_m=math.hypot(.05,expected[0]),
                source=sha256(Path(__file__).with_name('strip.cpp').read_bytes()).hexdigest())


if __name__ == '__main__':
    binary, out = map(Path,sys.argv[1:])
    with TemporaryDirectory(dir=out.parent) as temp:
        result = run(binary, Path(temp))
    print(result)
    with out.open('x') as f:
        json.dump(result,f,indent=2)
        f.write('\n')
