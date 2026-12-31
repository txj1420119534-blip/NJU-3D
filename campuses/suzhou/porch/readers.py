"""Author table-aware poses in the same local +X frame as campus/figures.

All seats, people and accessories are scale cues. No measured anthropometry
or specific individual is implied. Stow the loose bag on seated poses rather
than balance it on an armrest. Walking backpacks are unchanged.
"""
from math import pi

import numpy as np

import figures
from geometry import COLOR,lerp


def book(m,k):
    if k not in (0,2,3,6):
        raise ValueError('expected a reading pose')
    top=('fig_linen','fig_jeans','fig_yellow','fig_lilac')[k%6]
    lean=.125
    figures.legs(m,k,True)
    figures.torso(m,k,top,lean,1.05,.552)
    for side in (-1,1):
        # Bend both elbows, preserve shoulder and knee height. Support a
        # pitched, two-page spread just above the high table.
        figures.arm(m,k,top,(lean,side*.168,1.051),
                    (.207+side*.032,side*.193,.873),
                    (.416,side*.152,.931),'book')
        pages=[(.334,0,.892),(.33,side*.164,.945),
               (.562,side*.16,1.002),(.565,0,.958)]
        corners=pages[::-1] if side>0 else pages
        m.solid('paper',[(x,y,z+dz) for dz in (-.018,0.) for x,y,z in corners])
        m.beam('fig_rust',pages[1],pages[2],.009,.018)
        for j in range(9):
            a,b=lerp(pages[0],pages[-1],.15+.082*j),lerp(pages[1],pages[2],.15+.082*j)
            for u,v in ((.129,.3),(.369,.832)):
                p,q=(lerp(a,b,g) for g in (u,v))
                m.beam('felt17',(p[0],p[1],p[2]+.002),(q[0],q[1],q[2]+.002),.0025)
    m.beam('fig_rust',(.33,0,.888),(.565,0,.95),.009,.016)
    m.beam('fig_red',(.33,0,.888),(.306,.002,.839),.011,.004)
    figures.head(m,k,lean+.064,0,1.294,.479,.038)


def diner(m,k):
    top=('fig_yellow','fig_linen','fig_rust','fig_jeans','fig_lilac','fig_graphite')[k]
    lean=.082 if k%2 else .03
    figures.legs(m,k,True,True)
    figures.torso(m,k,top,lean,1.04,.532)
    for side in (-1,1):
        # A raised left forearm stays clear of the front lip of the tray.
        figures.arm(m,k,top,(lean,.174*side,1.039),
                    (.209+.024*side,.210*side,.876 if side<0 else .816),
                    (.438,.161*side,.941 if side<0 else 1.008),'meal')
    figures.head(m,k,lean+.066,0,1.281,.194 if k%2 else .372,-.16 if k%2 else .02)
    for dy in (-.009,.009):
        m.tube('oak',(.407,.182+dy,1.039),(.531,.041+dy,.901),.006,n=5)
    # The original place setting ran under the table's dispenser. Move
    # the entire array towards its diner, inside the 0.908 m deep board.
    m.box('green17',.533,.0,.8325,.373,.475,.014)
    m.cylinder('ivory',.513,.004,.839,.887,.123,14)
    m.cylinder('paper',.513,.004,.881,.895,.102,14)
    for y,c in [(-.173,'green_lane'),(.18,'ribbon17')]:
        m.cylinder(c,.571,y,.8395,.952,.046,10)
        m.cylinder('oak',.571,y,.948,.956,.037,10)


def placements(align=True):
    # Authored displacements in metres along each instance's original
    # forward and left axes, followed by yaw. Keep the whole ankle on a
    # horizontal face. Do not shift the floor or sit height to pass tests.
    changes={
        ('person_2',1):(.23,0.,0.),
        ('person_3',21):(-.08,0.,0.),
        ('person_5',22):(-.23,-.075,0.),
        ('person_5',23):(-.23,-.075,0.),
        ('person_6',14):(0.,-.16,0.),
        ('sitting_2',0):(.51,0.,-.211),
        ('sitting_0',3):(.065,0.,0.),
    }
    # Reorient four Tianshu students from the chair's side towards the
    # table. Those resting both arms on their lap use the rear of the seat.
    for k in ('sitting_0','sitting_1'):
        for i in (0,1):
            changes[k,i]=(.05*(1-2*i),-.091 if k=='sitting_0' else -.112,pi/2)
    for k,rows in {0:(4,5),1:(4,9,10,11),2:(1,6,9),3:(0,4,5,6),4:(4,5,6)}.items():
        for j in rows:changes['sitting_'+str(k),j]=(.095,0.,0.)
    if align:
        # Follow the library aisle, the arcade at Pu Garden and the two
        # aisles beside the long seats. Keep the service-counter staff
        # facing the terminals even though they have short sight lines.
        changes.update({
            ('person_3',21):(-.40,0.,pi/2),
            ('person_6',8):(-.08,0.,pi/2),
            ('person_5',22):(-.31,-.075,.445-pi/2),
            ('person_5',23):(-.39,-.075,.445+pi/2),
        })
    return changes


def transform(key,t,changes):
    t=t.copy()
    for (k,i),(u,v,turn) in changes.items():
        if key!=k:continue
        a=float(t[i,3])
        c,s=np.cos(a),np.sin(a)
        t[i,:2]=t[i,:2].astype(float)+(u*c-v*s,u*s+v*c)
        t[i,3]=a+turn
    return t


def trestles(p,read):
    """Replace solid plinths by paired supports. Keep top and seats."""
    v,f,m,t=read
    is_hall=p.key=='community'
    w,d,h=(4.833,.462,.751) if is_hall else (1.443,.58,.816)
    # Identify each support by material, dimensions, and its complete
    # closed rectangular shell, never by nearest vertex to the reader.
    from geometry import FACES
    material=(m==COLOR['teak'])
    offsets=np.flatnonzero(np.convolve(material.astype(int),[1]*6,'valid')==6)
    removed=np.zeros(len(f),bool)
    centres=[]
    for j in offsets:
        part=f[j:j+6]
        if not np.array_equal(part-part.min(),FACES):continue
        pts=v[part.min():part.min()+8].astype(float)
        if not np.allclose(np.ptp(pts,axis=0),(w,d,h),atol=.00004,rtol=0.):continue
        if removed[j:j+6].any():raise ValueError('overlapping desk ranges')
        removed[j:j+6]=True
        centres.append(pts.mean(0))
    if (is_hall and len(centres)!=8) or (not is_hall and len(centres)<90):
        raise ValueError((p.key,len(centres)))
    keep=~removed
    ids,inverse=np.unique(f[keep].ravel(),return_inverse=True)
    p.verts(v[ids])
    p.faces.extend(inverse.ravel())
    p.mat.extend(m[keep])
    for x,y,z in centres:
        # Separate, slightly inset end frames, long apron and a foot on
        # each upright. End frames span the width of the former plinth.
        lo=z-h*.5
        top=z+h*.5-(.008 if is_hall else .0415)
        span=w*.5-.062
        for g in (-1,1):
            X=x+g*span
            for r in (-1,1):
                p.box('teak',X,y+.415*d*r,(lo+top)*.5,.083,.069,top-lo)
            p.box('steel',X,y,lo+.037,.107,d+.041,.074)
            p.box('teak',X,y,top-.054,.087,d+.073,.108)
        p.box('teak',x,y,top-.059,w-.078,.091,.118)
    return len(centres)


def tea(p,read):
    v,f,m,t=read
    # Nanyong's centre coffee table sits inside an oval seating arc.
    # Maintain a toe recess in front of the three curved cushions.
    sel=(v[:,0]>-8.03)&(v[:,0]<-6.58)&(abs(v[:,1]+17.05)<.71)
    at=sel[f]
    if (np.any(at.any(1)!=at.all(1))
            or set(m[at.all(1)].tolist())!={COLOR['iron'],COLOR['ivory']}):
        raise ValueError('recheck movable coffee table')
    w=v.copy()
    w[sel,0]+=.215
    if np.sum(sel)<80:raise ValueError('coffee table')
    p.verts(w)
    p.faces.extend(f.ravel())
    p.mat.extend(m)
    return int(np.sum(sel))
