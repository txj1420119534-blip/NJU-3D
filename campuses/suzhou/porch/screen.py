"""Folded upper reading hall and the neck above the open porch.

The east and west screens have 28 main crests per side. The positions
of the corner returns, cap panels, trusses, stair head enclosures, roofing
and plant are estimates. All are building-local coordinates.
"""
from array import array

import numpy as np

from entrance import Y,IX,DECK,turn_stair
from facade import glazed
from geometry import COLOR

# Front G14 shows a saw tooth about 6 px deep at the top, 1160 px wide.
DEPTH=1.422
KEYS=('tianshu_pleats','tianshu_fins','tianshu_return','tianshu_read')


def segment(wall,metal,u,v,g,material,ceramic=False):
    lo,hi=g.sill,g.crest
    if ceramic:
        wall.wall(material,u,v,lo,hi,.094)
        for i in range(35):
            z=lo+.15+i*(hi-lo-.31)/34
            metal.wall('steel',u,v,z,z+.022,.111)
        for h in (lo+1.09,lo+4.11,lo+7.29):
            metal.wall('alum',u,v,h,h+.024,.122)
    else:
        wall.wall(material,u,v,lo,hi,.042)
        for h in (lo+.31,lo+2.74,lo+3.41,hi-2.54,hi-1.71):
            metal.wall('anodized',u,v,h,h+.046,.062)
    metal.box('two_joint',*u,(lo+hi)*.5,.108,.113,hi-lo+.062)
    metal.wall('charcoal',u,v,hi-.056,hi+.058,.139)
    metal.wall('iron',u,v,lo-.092,lo+.074,.15)
    metal.wall('steel',u,v,lo-.121,lo-.086,.13)


def main_front(wall,metal,g):
    """The trusses land inside the folds and clear the outer caps."""
    lo,hi=g.sill,g.crest
    for side,x in ((1,g.east),(-1,g.west)):
        root=x-side*DEPTH
        for j in range(28):
            y=Y-g.depth+g.pitch*j
            a,b,c=(root,y),(x,y+.5*g.pitch),(root,y+g.pitch)
            ceramic=side<0 and not 12<=j<16
            for k,(u,v) in enumerate(((a,b),(b,c))):
                if ceramic:
                    pane=('alabaster','limestone')[k]
                elif side>0:
                    pane=('vision','two_pane')[k]
                    if 9<=j<19:
                        pane=('clear','ink')[k]
                else:
                    pane=('sky','vision')[(k+j)%2]
                    for h in (lo+.21,lo+2.97,lo+5.73,lo+8.49):
                        metal.beam('steel',(*u,h),(*v,h+1.32),.061)
                        metal.beam('steel',(*v,h+1.32),(*u,h+2.64),.061)
                segment(wall,metal,u,v,g,pane,ceramic)
            metal.prism('anodized',(a,b,c),lo-.078,lo+.041)
            metal.prism('steel',(a,b,c),hi-.238,hi-.045)
            # Small returns at the foot of each tooth, open between brackets.
            l=lo-DECK
            metal.box('iron',root,b[1],DECK+.5*l,.183,.141,l)
            metal.beam('smoke',(root,b[1],DECK+.398),(*b,lo-.048),.101,.114)
        metal.box('two_joint',root,Y+g.depth,(lo+hi)*.5,.108,.113,hi-lo+.06)
        x=root-side*.067
        glazed(wall,(x,Y-g.depth),(x,Y+g.depth),DECK,lo,g.pitch,
               'vision' if side>0 else 'graphite','anodized',cross=0,splits=28)
        # Box return at the lower deck ends against the inset glazing.
        metal.box('charcoal',root,Y,DECK-.149,.147,2*g.depth,.298)
        metal.box('steel',root,Y,lo-.152,.174,2*g.depth,.143)


def ends(wall,metal,g):
    # The south end in F78 has a different rhythm from the long facades.
    # Shallow serrations across the hall, the same treatment on the
    # undocumented north return. Ten complete bays fit between the roots.
    west,east=g.west+DEPTH,g.east-DEPTH
    lo,hi=g.sill,g.crest
    inc=(east-west)/10
    for side in (-1,1):
        y=Y+g.depth*side
        for j in range(10):
            x=west+inc*j
            a,b,c=(x,y),(x+inc*.216,y+side*.417),(x+inc,y)
            segment(wall,metal,a,b,g,'graphite')
            segment(wall,metal,b,c,g,'vision')
            metal.prism('steel',(a,b,c),hi-.238,hi-.045)
            metal.prism('two_joint',(a,b,c),lo-.078,lo+.041)
            # Brackets are fixed to the transom over the stair opening,
            # not suspended above the treads.
            if x<IX-3. or x>IX+3.:
                metal.beam('iron',(x,y,DECK+.457),(*b,lo-.086),.092,.111)
            else:
                metal.beam('iron',(x,y,lo-.103),(*b,lo-.086),.068,.077)
        # The returned glass stair hood closes the middle six metres
        # without blocking the doorway at the top of the half-turn.
        for x,X in ((west,IX-3.),(IX+3.,east)):
            glazed(wall,(x,y),(X,y),DECK,lo,1.71,'clear','charcoal',cross=0)
        metal.box('steel',(west+east)/2,y,lo-.103,east-west,.166,.127)


def stairhood(p,g):
    for side in (-1,1):
        turn_stair(p,side)
        y,v=Y+g.depth*side,Y+34.44*side
        z=g.sill-.211
        if z-DECK<2.15:raise ValueError('stair headroom')
        for x in (IX-3.,IX+3.):
            glazed(p,(x,y),(x,v),DECK,z,1.4,'clear','charcoal')
        glazed(p,(IX-3.,v),(IX+3.,v),DECK,z,1.39,'clear','charcoal')
        p.slab('steel',IX-3.06,v,IX+3.06,y,z,z+.085)
        p.box('anodized',IX,y,(g.sill+z)*.5,6.,.137,g.sill-z)


def hall(p,g):
    # Keep the stair openings, portal and all lower frames after the recess.
    v=np.frombuffer(p.xyz,dtype='<f4').reshape(-1,3)
    f=np.frombuffer(p.faces,dtype='<u4').reshape(-1,4)
    m=np.frombuffer(p.mat,dtype='H')
    vo,fo,mo=array('f'),array('I'),array('H')
    west,east=g.west+DEPTH,g.east-DEPTH
    for j in (0,1):
        a=2272*j
        i=1904*j
        part=v[a:a+237*8].copy()
        deck=part[40:72]
        deck[deck[:,0]>-23.76,0]=east+.087
        if not np.all(m[i+30:i+54]==COLOR['step']):raise ValueError('changed deck')
        fo.extend((f[i:i+237*6]-a+len(vo)//3).ravel())
        mo.extend(m[i:i+237*6])
        vo.extend(part.ravel())
    p.xyz,p.faces,p.mat=vo,fo,mo
    p.slab('step',-47.91,Y-13.61,east+.087,Y+13.61,DECK-.39,DECK)
    # Cap the continuous inner region. Faceted caps close the V returns.
    y=Y-g.depth
    h=g.crest
    p.slab('roof',west,y,east,Y+g.depth,h-.316,h-.102)
    p.slab('tar',west+.052,y+.052,east-.052,Y+g.depth-.052,h-.102,h-.053)
    for x in (west,east):
        p.box('slate',x,Y,h-.061,.158,2*g.depth,.266)
    a,b=west+1.522,east-.56
    m=(a+b)*.5
    dx=(b-a)/9
    for j in range(-6,7):
        y=Y+g.pitch*2*j
        for x in (a,b):
            p.box('pearl',x,y,(DECK+h-.334)*.5,.25,.264,h-DECK-.294)
        p.box('anodized',m,y,h-.548,b-a+.21,.177,.522)
        p.box('steel',m,y,h-1.879,b-a+.21,.119,.114)
        for k in range(9):
            x=a+k*dx
            p.beam('steel',(x,y,h-1.879),(x+.5*dx,y,h-.71),.115)
            p.beam('steel',(x+.5*dx,y,h-.71),(x+dx,y,h-1.879),.115)
    plant(p,g)


def plant(p,g):
    """Narrow service terrace. Locations inferred from F78."""
    for side in (-1,1):
        lo=Y+side*(g.depth+.69)
        hi=Y+side*39.56
        z=DECK+.153
        for x,X in [(-45.944,-39.3),(-26.993,-25.427)]:
            p.slab('moss',x,lo,X,hi,DECK-.002,z)
        for j in range(5):
            y=lo+(hi-lo)*(j+.5)/5
            p.box('alum',-42.12,y,z+.436,4.06,1.252,.87)
            for k in (-1,1):
                p.cylinder('anodized',-42.12+1.07*k,y,z+.869,z+.991,.56,16)
            for x in (-41.01,-43.23):
                for i in range(5):
                    p.box('steel',x,y-.389+.198*i,z+.991,1.131,.023,.021)
        a=Y+side*39.553
        p.rail((-47.76,a,DECK),(-25.356,a,DECK),1.058,glass=True)
        p.rail((-25.356,a,DECK),(-25.356,Y+side*g.depth,DECK),1.058,glass=True)
    p.rail((-47.76,Y-39.553,DECK),(-47.76,Y+39.553,DECK),1.056,glass=True)


def desks(p,read,g):
    """Keep the furniture clear of the new skin and hang lights from rails."""
    v,f,m,t=read
    v=v.copy()
    left,right=-39.95,-27.02
    delta=g.east-DEPTH-2.622-right
    if abs(delta)>1.49:raise ValueError('recheck upper tables')
    take=(v[:,2]>DECK-.008)&(v[:,0]>-29.01)
    if np.count_nonzero(take)!=9*8*33 or np.any(take[f].any(1)!=take[f].all(1)):
        raise ValueError(('upper reading tables',take.sum()))
    v[take,0]+=delta
    p.xyz=array('f',v.ravel())
    p.faces=array('I',f.ravel())
    p.mat=array('H',m)
    for x in (left,right+delta):
        for k in (-1,1):
            x0=x+k*1.22
            for j in range(-4,5):
                y=Y+j*4.91
                p.cylinder('iron',x0,y,DECK+8.563,g.crest-.389,.012,6)
            p.box('iron',x0,Y,g.crest-.36,.086,39.467,.096)


def rebuild(arc,parts,read,g):
    wall,metal,hood,furniture=parts
    hall(arc,g)
    main_front(wall,metal,g)
    ends(wall,metal,g)
    stairhood(hood,g)
    desks(furniture,read,g)
