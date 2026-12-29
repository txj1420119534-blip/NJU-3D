"""Loops on mezzanine, roof deck and covered walks between lab platforms."""
from library_frame import W,Z,MEZZ,DECK
from platform_frame import END,HALL,envelope
from math import dist


def circuit():
    path=[(0.,-23.7)]
    for k,n in [(-1,19),(1,18)]:
        y=-23.7 if n%2 else 23.7
        a,b=n,n-k
        a0=envelope(a)[0]
        b0=envelope(b)[0]
        x=(W*.5+.182)*k
        path.extend([(x,y),(a0,END[a]),(HALL[k],END[a]),
                     (HALL[k],END[b]),(b0,END[b]),(x,-y),(0.,-y)])
    return path


def avenue(cases):
    """Join previously sampled walks without snapping at the intermediate ends."""
    lookup={q['key']:q for q in cases}
    parts=[lookup[k] for k in ('library_quad','school_to_office')]
    if 'library_from_gate' in lookup:
        approach=lookup['library_from_gate']
        start=approach['poses'][-1]
        raw=parts[0]['poses']
        nearest=min(range(len(raw)),key=lambda j:dist(raw[j],start))
        parts[0]=dict(parts[0],poses=raw[nearest:])
        parts.insert(0,approach)
    line=[]
    for p in parts:
        assert p['stepFree'] and not p['stop']
        if line:assert dist(line[-1],p['poses'][0])<.21
        line.extend(p['poses'])
    return [dict(key='west_avenue'+suffix,poses=points,stepFree=True,stop=False)
            for suffix,points in (('',line),('_back',line[::-1]))]


def loop(paths,gate=False):
    from geometry import SCALE
    from library_frame import CENTER
    x=(424.-CENTER[0])*SCALE
    path=[(0.,-85.76,.051),(0.,-60.,.037),(0.,-45.381,.047),(0.,-36.,Z),(0.,37.,Z),
          (0.,42.487,.039),(x,42.487,.039),(x,61.183,.036),(x,67.974,.051),
          (x,70.742,-.059),(x,110.45,-.059),(x,113.2,.051),
          (x,119.98,.051),(x,122.735,-.059),(x,187.277,-.059)]
    paths.append(('library_quad',path,False,True))
    if gate:
        from south_frame import BASE,HALF
        x,y=BASE
        for k in (-1,1):
            a=x+k*18.167
            b=x+k*HALF
            first=[(a,y-30.21,.037),(a,y-18.54,.037),(a,y-17.982,.054),
                   (a,y+13.291,.054),(a,y+14.39,.059),(a,y+25.33,.059),
                   (a,y+34.91,.046),(a,-192.925,.027),(k*39.686,-192.925,.029),
                   (k*39.686,-62.087,.029),(k*39.686,-45.381,.039),
                   (0.,-45.381,.047)]
            paths.extend([('library_from_gate'+('' if k>0 else '_w'),first,False,True),
                          ('gate_island_'+str(k),[(a,y-5.49,.054),(x,y-5.49,.269)],True,True),
                          ('gate_booth_'+str(k),[(b,y-8.447,.054),(b,y+.713,.054)],True,False),
                          ('gate_pier_'+str(k),[(b+k*6.14,y-8.447,.054),
                           (b+k*6.14,y+.72,.054)],True,False)])
    for i,z in enumerate((MEZZ,DECK)):
        paths.append(('platform_ring_'+str(i),[(*q,z) for q in circuit()],False,True))
        for n in END:
            a,b,c,d,h,k=envelope(n)
            x=HALL[k]
            y=END[n]
            paths.append(('platform_lab_'+str(n)+'_'+str(i),
                          [(x,y,z),(k*76.9,y,z)],True,False))
            q=(a+k*W*.5)*.5
            r=(y+(23.7 if n%2==0 else -23.7))*.5
            paths.append(('platform_guard_'+str(n)+'_'+str(i),
                          [(q,r,z),(q,r+7.398,z)],True,False))
    for n in END:
        x=HALL[1 if n<19 else -1]
        a,b,c,d,h,k=envelope(n)
        y=END[n]
        paths.append(('platform_entry_'+str(n),[(k*50.73,y,.039),(a,y,Z),(x,y,Z),
                      (x,(c-2.03 if n%2 else d+2.03),.047)],False,True))
