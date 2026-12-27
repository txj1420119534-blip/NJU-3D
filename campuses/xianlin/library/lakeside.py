"""East cladding schedule measured on the Library's 2009 DSCF0817 photograph.

Measurement image: crop u=1970..3540, v=0..1310 on 4000x2664. In that crop,
(54,132),(62,1246),(1528,1226),(1528,681) map to a 97.70x23.95 metre rectangle.
Rows below run south to north on the rectified 22 px/m working grid. No image,
texture or colour sample is needed when generating the model.
"""
from plan import EAST, LEVEL
from surface import finish

# Centre, number of nominal 520 mm modules, and any visible outward-opening
# sashes counted upwards from the sill. Most narrow far bays read as silhouettes.
SLOTS = (
    [(55,2,12),(130,1,12),(184,1,1),(210,1,1),(297,2,1),(412,2,12),(452,1,0),
     (510,1,1),(637,1,1),(735,4,12),(839,2,1),(937,1,1),(994,1,1),(1052,3,0),
     (1116,2,1),(1190,1,1),(1230,2,12),(1328,1,1),(1581,1,0),(1616,1,0),
     (1690,2,0),(1765,1,0),(1788,1,0),(1880,3,0),(1994,1,0),(2028,1,0),(2108,1,0)],
    [(84,1,0),(136,2,0),(233,1,1),(309,2,1),(372,1,1),(406,1,12),(459,2,0),
     (528,2,1),(655,2,1),(707,1,1),(828,2,1),(908,2,0),(1035,4,12),(1150,2,12),
     (1254,2,12),(1328,1,12),(1564,2,0),(1651,1,0),(1754,3,0),(1840,2,1),
     (1943,2,0),(2007,1,0),(2122,1,0)],
    [(66,2,2),(118,1,0),(217,2,0),(292,1,1),(314,1,1),(407,3,0),(510,3,1),
     (596,2,0),(678,4,0),(758,2,1),(874,4,1),(966,2,0),(1041,1,1),(1092,2,1),
     (1202,1,1),(1284,3,0),(1318,1,1),(1374,1,1),(1438,2,1),(1512,1,1),
     (1610,2,1),(1680,4,12),(1772,2,1),(1875,4,1),(1979,2,1),(2059,2,0)],
    [(60,1,0),(101,2,0),(193,2,1),(222,1,0),(297,2,12),(371,1,1),(412,2,0),
     (487,1,1),(574,2,0),(1226,3,0),(1329,1,0),(1386,1,1),(1478,1,1),(1530,2,1),
     (1640,1,0),(1704,2,1),(1848,3,0),(1934,2,1),(2036,2,1),(2089,1,0)],
    [(48,1,2),(148,2,0),(216,2,1),(266,1,1),(307,2,2),(398,2,0),(450,1,0),
     (515,2,0),(600,1,0),(1200,1,0),(1252,2,0),(1321,2,0),(1374,1,0),(1414,2,0),
     (1488,1,0),(1580,3,0),(1685,1,0),(1771,2,0),(1892,1,0),(1956,2,1),
     (2020,1,0),(2112,1,0)])


def schedule(i):
    floor, top = LEVEL[i:i+2]
    door = [(y-.5*w,y+.5*w,h,None) for y,w,h in EAST if floor<h]
    for px,n,s in SLOTS[i]:
        y = px/22.-18.9
        w = n*.52
        # The south and north portals have their 2009 dimensions estimated.
        # Preserve the present mapped centre opening and omit one conflicting
        # ground-floor light. An old lamp partly occludes the ~184 px bay.
        if any(lo-.18 < y+w/2 and hi+.18 > y-w/2 for lo,hi,_,_ in door):
            if px != 937 or i:
                raise ValueError(('Conflict with mapped aperture',i,px))
            continue
        yield y-w/2, y+w/2, 0., s
    yield from door


def fascia(g,i):
    if i==0:
        finish('weatherseal','453e40',.4,.16)
        finish('return','414448',.65,.02,.22,4.)
        finish('transom','974632',.28,.42,.12,29.)
    z, t = LEVEL[i:i+2]

    def block(m,a,b,x,d,u,v):
        if v>u and b>a:
            g.box(m,x,(a+b)*.5,(u+v)*.5,d,b-a,v-u)

    def light(a,b,openings):
        s = z+(.758 if not i else .088)
        head = t-(.29 if i<4 else .09)
        block('ashlar',a,b,62.8,.5,z-.005,s)
        block('ashlar',a,b,62.8,.5,head,t-.245)
        block('sill',a,b,62.843,.548,s,s+.043)
        block('weatherseal',a,b,63.073,.029,s-.026,s+.008)
        for y in (a,b):
            block('return',y-.012,y+.012,62.84,.387,s+.04,head)
            block('woodframe',y-.027,y+.027,62.72,.086,s+.04,head)
        panes=2 if b-a>1.78 else 1
        rows=5 if i==4 else 4
        for j in range(rows+1):
            q=s+(head-s)*j/rows
            block('transom',a,b,62.72,.103,q-.024,q+.024)
            if j==rows:
                continue
            r=q+(head-s)/rows
            for k in range(panes):
                lo=a+k*(b-a)/panes
                hi=lo+(b-a)/panes
                if k:
                    block('woodframe',lo-.022,lo+.022,62.72,.121,q,r)
                if str(j) not in str(openings) or not openings:
                    block('slit',lo,hi,62.68,.019,q,r)
                    continue
                # Actual open glazing, no fixed pane occupying the same opening.
                for m,u,v in (('window',lo,hi),('transom',lo,lo+.044),('transom',hi-.044,hi)):
                    g.curtain(m,(63.276,u),(63.276,v),(62.738,u),(62.738,v),q+.147,r,.026)
                block('transom',lo,hi,63.262,.078,q+.124,q+.192)

    def doorway(a,b,h):
        block('ashlar',a,b,62.8,.5,h,t-.246)
        top=min(t-.24,h)
        for u in (a,b):
            block('return',u-.034,u+.034,62.84,.448,z,top)
            block('charcoal',u-.053,u+.053,62.64,.159,z,top)
        block('charcoal',a,b,62.64,.179,top-.106,top)
        block('window',a,b,62.63,.029,max(z,2.708),top-.093)
        if h>8:
            for j in range(1,4):
                y=a+(b-a)*j/4
                block('foil',y-.033,y+.033,62.672,.089,max(2.7,z),top)
        if i:
            return
        block('silver',a,b,62.68,.133,2.606,2.708)
        block('charcoal',a,b,62.427,1.41,.001,.017)
        for j in range(22):
            block('sill',a+.124,b-.124,61.839+j*.056,.026,.017,.023)
        for y in (a,b):
            block('clear',y-.017,y+.017,62.021,1.259,.032,2.59)
            block('silver',y-.029,y+.029,61.392,.071,.043,2.599)
            for p in (.978,1.062):
                block('silver',y-.02,y+.02,62.028,1.24,p,p+.038)
            for x in (61.437,62.537):
                g.post('silver',x,y,.019,.047,.212,12)
                g.post('silver',x,y,2.406,.047,.211,12)
            block('charcoal',y-.044,y+.044,62.204,.581,2.481,2.573)
            for side in (-1,1):
                u=y+side*.078
                block('silver',u-.019,u+.019,61.541,.038,.789,1.412)
                for z0 in (.848,1.35):
                    block('silver',y-.081,y+.081,61.541,.034,z0,z0+.036)

    for lo,hi in ([(-18.9,78.8)] if i<3 else [(-18.9,10.),(34.,78.8)]):
        block('sill',lo,hi,62.8,.529,t-.245,t)
        last=lo
        for a,b,h,opens in sorted(schedule(i)):
            if b<lo or a>hi:
                continue
            if a<last or b>hi:
                raise ValueError(('Overlapping facade slots',i,a,b,last))
            block('ashlar',last,a,62.8,.50,z-.005,t-.245)
            if h:
                doorway(a,b,h)
            else:
                light(a,b,opens)
            last=b
        block('ashlar',last,hi,62.8,.50,z-.005,t-.245)
    if i==2:
        # Fourth-floor loggia and visible guard. The outside handrail is
        # behind the slab edge; it does not extend the model's footprint.
        for j in range(17):
            g.post('silver',62.55,10.+1.50*j,13.8,.043,1.14,10)
        for h in (.155,.337,.519,.701,.883,1.107):
            block('silver',10.,34.,62.55,.057 if h<1 else .094,13.8+h-.025,13.8+h+.026)


def check_scene(scene, deps):
    """Check the installed glazing, not just the number of schedule entries."""
    from mathutils import Vector
    from plan import xyz
    per_storey=[]
    lights=pivots=0
    for i in range(5):
        start=lights
        for a,b,h,opened in schedule(i):
            if h:
                continue
            count=2 if b-a>1.78 else 1
            pivots+=(len(str(opened)) if opened else 0)*count
            y=a+(b-a)*.25
            z=LEVEL[i]+(.758 if not i else .088)+.404
            eye=Vector(xyz(63.82,y,z))
            direction=Vector(xyz(61.93,y,z))-eye
            hit,pt,no,idx,ob,_=scene.ray_cast(deps,eye,direction.normalized(),distance=1.60)
            if not hit:
                raise ValueError(('Missing east bay',i,y,z))
            key=ob.data.materials[ob.data.polygons[idx].material_index].name
            if not key.endswith('_slit_01'):
                raise ValueError(('Blocked east bay',i,y,z,ob.name,key))
            lights+=1
        per_storey.append(lights-start)
    if per_storey!=[26,23,26,20,22] or pivots!=81:
        raise ValueError(('East schedule drift',per_storey,pivots))
    return dict(lights_by_storey=per_storey,glazing_rays=lights,outward_opening_sashes=pivots)
