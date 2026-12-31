"""Replacement north porch, lower Wenzheng and reflecting pool.

Only the specified mesh records are replaced. The upper Tianshu screen,
roadworks, entrance and surrounding wards keep their coordinates.
"""
from array import array
import numpy as np

from fit import FRONT, LIP, PIER, DEPTH, WATER_HALF, station
from geometry import COLOR
from facade import glazed
from brick import SKIN, TOP_GAP, returns
import beds
from wenzheng import WEST, EAST, NORTH, SOUTH, BAY, CORES, rooms, core, slab

KEYS = ('east_arcade','east_forecourt','court_letters','wenzheng','wenzheng_bays',
        'wenzheng_study','tianshu')
LEVELS = (.038,4.62,9.425)
JOINT = 109.644


def incline(p,left,right,y,Y,low,high):
    """Conjectural paving build-up. The ends meet the adjacent finish."""
    if not (left<right and y<Y and abs(high-low)/(Y-y)<.05):
        raise ValueError('check paving gradient')
    p.solid('step',[(x,v,z+offset) for offset in (-.134,0.) for x,v,z in
                    [(left,y,low),(right,y,low),(right,Y,high),(left,Y,high)]])


def keep_boxes(part,streams,select):
    """Retain complete original hexahedra, including their face ordering."""
    v,f,m,t=streams
    if (len(t)!=1 or not np.all(f.reshape(-1,6,4)//8 == np.arange(len(v)//8)[:,None,None])
        or not np.all(m.reshape(-1,6) == m.reshape(-1,6)[:,:1])):
        raise ValueError('changed base construction '+part.key)
    blocks=v.reshape(-1,8,3)
    ids=np.flatnonzero(select(blocks.mean(1),m[::6]))
    part.xyz.frombytes(blocks[ids].tobytes())
    faces=f.reshape(-1,6,4)[ids]%8 + 8*np.arange(len(ids),dtype='<u4')[:,None,None]
    part.faces.frombytes(faces.tobytes())
    part.mat.frombytes(m.reshape(-1,6)[ids].astype('H').tobytes())


def reflecting_pool(p,read,water,shape=None):
    # Keep the entrance paving, path from the central arch and tree trenches.
    # Retain their support heights. The green surface meets the water coping.
    def select(centres,mat):
        if len(centres)!=159 or mat[32]!=COLOR['pond'] or mat[1]!=COLOR['lawn']:
            raise ValueError('recheck reflecting pool')
        return np.arange(159) < 31
    if shape:
        # The lawn is bounded by the tree rows. Leave the tree wells in
        # their original positions. Trim the central step at the new edge.
        v,f,m,trs=read
        boxes=v.copy().reshape(-1,8,3)
        boxes[1,:,0]=np.where(boxes[1,:,0]<0,shape.turf,14.13)
        boxes[1,:,1]=np.where(boxes[1,:,1]<57,57-shape.half,57+shape.half)
        boxes[2,:,0]=np.minimum(boxes[2,:,0],shape.turf)
        read=(boxes.reshape(-1,3),f,m,trs)
    keep_boxes(p,read,select)
    w,e=water[10:12]
    y,Y=57-WATER_HALF,57+WATER_HALF
    start,stop=(57-shape.half,57+shape.half) if shape else (24.16,89.84)
    p.slab('lawn',14.13,start,w-.14,stop,-.061,.006)
    for lo,hi in ((start,y-.232),(Y+.232,stop)):
        p.slab('lawn',w-.14,lo,27.537 if shape else e+.145,hi,-.061,.006)
    p.slab('slate',w-.14,y-.135,e+.145,Y+.135,-.13,.055)
    p.slab('pond',w,y,e,Y,.058,.108)
    for a,b in [(w-.14,w),(e,e+.145)]:
        p.slab('charcoal',a,y-.135,b,Y+.135,.055,.117)
    for level,sign in [(y,-1),(Y,1)]:
        p.box('charcoal',(w+e)*.5,level+sign*.0675,.086,e-w,.135,.062)
        # The slotted drain spans the actual revised width.
        p.box('iron',(w+e)*.5,level+.191*sign,.004,e-w+.285,.082,.041)
        for i in range(53):
            p.box('alum',w-.084+i*(e-w+.17)/52.,level+.191*sign,.024,.024,.082,.012)
    # Fine saw cuts read as facets at oblique angles.
    for x in [w-.08,e+.08]:
        for j in range(1,25):
            p.box('iron',x,y+(Y-y)*j/25,.117,.104,.011,.004)


def letters(p,read,water):
    """Reuse the printed outlines, do not copy the real university seal."""
    v,f,m,_=read
    v=v.astype('f8',copy=True)
    if abs(v[:,0].max()-13.58)>.0001 or len(v)<200:
        raise ValueError('recheck the motto geometry')
    x,width,lo,hi,wide,crest=water[13:]
    v[:,0]=x+(v[:,0]-13.54)*.78
    factor=width/16.47664
    v[:,1]=57+(v[:,1]-57)*factor
    white=np.unique(f[m==COLOR['white']])
    badge=(np.abs(v[:,1]-57)<.57)&(v[:,2]>.1)
    badge[white]=False
    plate=np.unique(f[(m==COLOR['lilac'])|(m==COLOR['pearl'])])
    badge=badge & np.isin(np.arange(len(v)),plate)
    v[badge,1]=57+(v[badge,1]-57)*wide/(1.094*factor)
    v[:,2]=.004+(v[:,2]-.0215)*.717
    # First vertices are the two horizontal rails and the eight pinned mounts.
    v[white,2]=lo+(v[white,2]-v[white,2].min())*(hi-lo)/np.ptp(v[white,2])
    v[badge,2]=.098+(v[badge,2]-v[badge,2].min())*(crest-.098)/np.ptp(v[badge,2])
    p.xyz=array('f',v.ravel())
    p.faces=array('I',f.ravel())
    p.mat=array('H',m)


def high_pier(m,x,y,w,d,low,top,stone,tag=True,clad=True):
    # The painted strip separates the stone plinth from the brick shaft.
    m.slab('limestone',x-w/2,y-d/2,x+w/2,y+d/2,low,stone-.017)
    m.box('vermilion',x,y,stone,w+.014,d+.014,.034)
    if clad:
        z=top-TOP_GAP
        m.box('joint',x,y,(z+stone+.017)*.5,w-2*SKIN,d-2*SKIN,z-stone-.017)
    else:
        z=top
        m.box('lightbrick',x,y,(z+stone+.017)*.5,w,d,z-stone-.017)
    m.box('scarlet',x,y,(top+.032+z)*.5,w-.035,d-.045,top+.032-z)
    if tag:
        m.box('scarlet',x+w*.5+.009,y-.242,top-.543,.023,.139,1.086)


# Depth behind the third blade, including a 45 mm glazing allowance.
WALL=-25.303
SHIFT=-22.97-WALL


def recess(p,read):
    """Set both wings back behind the brickwork below the upper deck.

    Shorten only the ends of the lower plates, glazing and horizontal rails.
    Redistribute the two lines of cross mullions at *unchanged* thickness.
    Upper deck, bridge, spiral openings and trusses keep the original spans.
    """
    v,f,m,t=read
    if len(v)!=7080 or len(f)!=5710 or len(t)!=1:
        raise ValueError('recheck reading room')
    v=v.copy()
    for offset,faces in [(0,0),(2272,1904)]:
        sl=slice(offset,offset+8*237)
        b=v[sl].reshape(-1,8,3)
        # Each of the two wings starts with 9 plate components followed by
        # two identical sequences of 114 wall and pier boxes.
        idx=f[faces:faces+237*6].reshape(-1,6,4)
        if not np.all((idx-offset)//8==np.arange(237)[:,None,None]):
            raise ValueError('recheck reading room joints')
        take=b[:,:,0]>-23.76
        take[5:9]=False
        b[take,0]-=SHIFT
        for k in (0,114):
            for start,n,L in [(23,7,9.65),(89,18,24.94)]:
                row=b[start+k:start+k+n+1]
                if (np.max(abs(np.ptp(row[:,:,0],axis=1)-.072))>1e-5
                    or np.max(abs(np.diff(row[:n,:,0].mean(1))-L/n))>1e-5):
                    raise ValueError('recheck cross mullions')
                row[:-1,:,0]-=SHIFT*np.arange(n)[:,None]/n
                gaps=np.diff(row[:,:,0].mean(1))
                if np.max(abs(gaps-(L-SHIFT)/n))>1e-5:
                    raise ValueError('cross mullion pitch')
    p.xyz=array('f',v.ravel())
    p.faces=array('I',f.ravel())
    p.mat=array('H',m)


def blades(p,col,dims):
    for j,depth,centres in returns(dims):
        stone=dims[7]
        w=dims[6]
        high=dims[9] if j<2 else col[9]+.032
        # The third group sits entirely outside the glazing line.
        if j==2 and centres[0][0]-w*.5<WALL+.055:
            raise ValueError('return through glazing')
        for x,y in centres:
            for a in (y,114.-y):
                p.box('limestone',x,a,(stone-.047)*.5,w-.01,depth-.004,stone+.047)
                p.box('joint',x,a,(stone+high)*.5,w-2*SKIN,depth-2*SKIN,high-stone)
                p.box('vermilion',x,a,stone+.006,w-.03,depth-.03,.012)
                p.box('iron',x,a,high-.007,w-.03,depth-.03,.014)


def arcade(p,streams,col,dims,shape=None,yard=False):
    # south wing, covered passage, west wing, hedge beds and the return all
    # keep their interfaces. Drop only the conjectural transverse roofs and
    # their piers to the east, and rebuild the tall east-facing canopy.
    def select(centres,mat):
        if (len(centres)!=375 or mat[141]!=COLOR['roof'] or mat[220]!=COLOR['anodized']
            or mat[261]!=COLOR['lightbrick'] or mat[321]!=COLOR['fern']):
            raise ValueError('recheck arcade split')
        ids=np.arange(len(centres))
        west=centres[:,0] < -23.
        return ((ids<76)|((ids>=76)&(ids<136)&west)|((ids>=138)&(ids<141))|
                ((ids>=144)&(ids<220)&west)|
                ((ids>=261)&(ids<321)&west)|((ids>=323)&(ids<=325))|
                np.isin(ids,[334,337,374])|((ids>=338)&(ids<356)))
    # Tianshu's glass neck behind the screen already has its own transom.
    # Another pane overlapping it down to +8.69 obscured the third blade
    # in all three F81 views, even where it looked clear in elevation.
    v,f,m,t=streams
    boxes=v.copy().reshape(-1,8,3)
    m=m.copy()
    if shape:
        if not np.isclose(boxes[374,:,0].max(),-8.71) or m[374*6]!=COLOR['step']:
            raise ValueError('recheck central porch threshold')
        boxes[374,:,0]=np.minimum(boxes[374,:,0],shape.turf)
    # Match the first two groups of blades to the continuous low ceiling.
    # Keep the ribs and lights tucked against it. Retain the red side walls
    # behind the blades, ending them before the first stone foot.
    boxes[338:356,:,2]+=dims[9]-8.334
    for i in [334,337]:
        boxes[i,:,0]=np.minimum(boxes[i,:,0],dims[0]-dims[6]-.012)
    edge=-26.076
    for j in (338,339,354,355):
        boxes[j,:,0]=np.minimum(boxes[j,:,0],edge)
    for j in range(340,354):
        boxes[j,:,0]+=-1.72+.062*(j-340)
        # F81 and the G14 underside show panel joints. A deep beam here
        # cut across the head of the first wall.
        x=boxes[j,:,0].mean()
        boxes[j,:,0]=x+np.sign(boxes[j,:,0]-x)*.008
        boxes[j,:4,2]=dims[9]-.004
        boxes[j,4:,2]=dims[9]+.014
    for j in [354,355]:
        boxes[j,:,2]+=dims[9]-.016-boxes[j,:,2].min()
    boxes[338,:4,1]=[43.39,43.39,70.61,70.61]
    boxes[338,4:,1]=boxes[338,:4,1]
    m[338*6:339*6]=COLOR['base']
    h,plinth=col[9:11]
    boxes[35,:,2]+=h+.032-9.5325
    boxes[36,:,2]=np.maximum(boxes[36,:,2],h+.187)
    m[35*6:36*6]=COLOR['renash']
    for j in range(41,76):
        if m[6*j] in (COLOR['iron'],COLOR['light']):
            boxes[j,:,2]+=h+.032-9.5325
    if yard:
        import garden
        garden.eaves(boxes,m)
    keep_boxes(p,(boxes.reshape(-1,3),f,m,t),select)
    if yard:garden.shadows(p)
    p.slab('iron',edge-.106,43.39,edge,70.61,dims[9]+.42,col[9]+.168)
    for material,w,z,t in [('roof',5.06,5.03,.38),('pearl',4.86,4.784,.148),
                            ('slate',5.1,5.31,.245)]:
        a,b=-52.725,-22.785
        p.box(material,(a+b)*.5,100.86,z,b-a,w,t)
    p.box('steel',-22.836,100.86,5.053,.115,5.08,.716)
    # Two slim piers face the planting on the left in A18. The low cross
    # passage terminates here, clear of the centre of the walk.
    for y in (98.742,103.018):
        high_pier(p,-22.748,y,.524,.72,-.088,h,plinth,False,False)
    for y in [*station(col),*(44.05-4.44*j for j in range(7))]:
        # Front feet of the last two piers stand on the new paving.
        low=-.011 if y<99.045 else .012+max(0.,y-DEPTH-107.49)*(.038-.012)/(FRONT-107.49)
        high_pier(p,PIER,y,2*col[13],2*DEPTH,low,h,plinth)
    # longitudinal ceiling with a true opening under the narrow roof lights
    y0,gl_start,gl_end=69.23,74.18,98.37
    left,right=-24.679,-22.449
    p.slab('renash',right,y0,-16.753,FRONT,h+.032,h+.16)
    p.slab('tar',right,y0,-16.799,FRONT,h+.16,LIP-.061)
    for a,b in [(y0,gl_start),(gl_end,FRONT)]:
        p.slab('renash',left,a,right,b,h+.032,h+.16)
        p.slab('tar',left,a,right,b,h+.16,LIP-.061)
    # A18 cross bars. Projecting the dark bands at soffit height gives
    # clear intervals of about 1.77 m followed by 0.44 m deep returns.
    for j in range(11):
        y=gl_start+2.21*j
        p.slab('clear',left,y,right,y+1.77,h+.956,h+1.001)
        if j<10:
            p.slab('steel',left,y+1.77,right,y+2.21,h+.032,h+.106)
            p.slab('cloud',left,y+1.77,right,y+2.21,h+.106,h+.956)
    p.slab('steel',left,gl_start+23.87,right,gl_end,h+.032,h+.43)
    p.slab('steel',left-.047,gl_start,left,gl_end,h+.032,h+.44)
    # G14, first folded corner at (719,261), rear soffit at v about
    # 275. The change in apparent height comes partly from perspective.
    p.slab('renash',edge,44.51,-22.345,y0,h+.032,h+.16)
    p.slab('tar',edge,44.51,-22.345,y0,h+.16,LIP-.061)
    p.slab('renash',edge,43.39,-24.625,44.51,h+.032,h+.16)
    p.slab('renash',edge,y0,WALL,70.61,h+.032,h+.16)
    p.slab('pearl',-22.345,44.51,-22.295,y0,h+.096,LIP-.073)
    p.slab('pearl',-22.34,44.51,-16.736,44.55,h+.096,LIP-.073)
    p.slab('pearl',-22.34,y0-.04,-16.736,y0,h+.096,LIP-.073)
    for z in (h+.062,LIP-.037):
        p.box('steel',-22.32,56.87,z,.077,y0-44.51,.071)
        p.box('steel',-19.544,44.51+.017,z,5.613,.077,.071)
        p.box('steel',-19.544,y0-.017,z,5.613,.077,.071)
    p.slab('iron',-16.799,y0,-16.752,FRONT,h+.057,LIP)
    p.slab('pearl',-16.752,y0,-16.725,FRONT,h+.121,LIP-.058)
    p.slab('iron',left-.111,gl_end,left,FRONT,h+.045,LIP)
    for y in np.arange(y0+.972,FRONT,1.113):
        p.box('steel',-19.602,y,h+.026,5.672,.008,.014)
    for x in [-21.23,-20.031,-18.91]:
        p.box('iron',x,(FRONT+y0)*.5,h+.025,.018,FRONT-y0,.014)
    for y in station(col)[1:]-.445:
        p.box('light',-20.274,y,h+.023,3.221,.023,.017)
    # Bridge the gap from the third blade to the recessed clerestory.
    p.slab('base',WALL,y0,-24.679,FRONT,h+.032,h+.458)
    p.slab('base',WALL,15.,-24.625,43.39,h+.032,h+.458)
    blades(p,col,dims)
    beds.base(p)
    incline(p,-21.405,-18.467,63.5,69.435,.018,.012)
    p.slab('walk',-22.61,99.045,-16.756,107.49,-.079,.012)
    incline(p,-22.61,-16.756,107.49,FRONT,.012,LEVELS[0])
    # End the inner light strip with a narrow brass planter and a gap at the turn.
    p.slab('base',-22.432,104.07,-21.883,108.675,-.021,.183)
    p.slab('fern',-22.406,104.1,-21.916,108.628,.183,.368)


def curtain(walls,y,sgn):
    # Through passage under a broad glazed transom. Leave the two middle
    # leaves open. Toilets, plugs and access control are not documented.
    low,upper,roof=LEVELS
    lintel=3.18
    for a,b in [(WEST,-3.54),(4.68,EAST)]:
        glazed(walls,(a,y),(b,y),low+.11,upper-.403,1.34,
               'clear','anodized',mull=.065,cross=0)
        walls.wall('iron',(a,y),(b,y),low,low+.11,.115)
        for z in (low+1.033,low+1.086):
            walls.wall('silver_frit',(a,y+sgn*.031),(b,y+sgn*.031),z,z+.026,.009)
    glazed(walls,(-3.54,y),(4.68,y),lintel,upper-.403,1.34,
           'clear','iron',cross=0)
    for x,side in [(-3.54,1.),(4.68,-1.)]:
        walls.box('iron',x,y,(low+lintel)*.5,.146,.24,lintel-low)
        # Raised leaves in board pockets do not intrude into the walking line.
        walls.box('anodized',x-side*.14,y+sgn*.091,(low+lintel)*.5,.109,.133,lintel-low)
        walls.box('brass',x-side*.081,y+sgn*.169,low+1.2,.044,.052,.728)
    walls.slab('iron',-3.67,y-.131,4.81,y+.131,lintel-.11,lintel+.017)
    walls.box('light',.57,y+sgn*.123,lintel-.118,6.52,.032,.022)
    # A dark spandrel follows the uninterrupted glass. The two courses of
    # horizontal mullions do not pass through the open entrance.
    for a,b in [(upper-.403,upper+.31),(roof-.68,roof-.24)]:
        walls.slab('graphite',WEST,y-.043,EAST,y+.043,a,b)
        walls.slab('iron',WEST,y-sgn*.12,EAST,y-sgn*.064,a+.02,b-.05)
    glazed(walls,(WEST,y),(EAST,y),upper+.31,roof-.68,1.34,
           'clear','anodized',mull=.068,cross=0)
    for i in range(40):
        x=WEST+(EAST-WEST)*i/39.
        a=lintel if -3.54<x<4.68 else low
        walls.box('iron',x,y+sgn*.092,(a+roof-.24)*.5,.048,.109,roof-.24-a)
    for z in (upper-.403,upper+.31,roof-.68):
        walls.box('alum',(WEST+EAST)*.5,y+sgn*.073,z,EAST-WEST,.112,.039)
    for j in range(12):
        x=WEST+j*BAY
        for i,(a,b) in enumerate(zip(LEVELS,LEVELS[1:])):
            if not i and -3.54<x<4.68:
                continue
            walls.box('base',x,y-sgn*.24,(a+b)*.5,.32,.354,b-a)
        # Original observation does not constrain individual blind positions.
        if j and j%4!=1:
            length=(.437,1.16,.733)[j%3]
            walls.box('limestone',x-BAY*.5,y-sgn*.292,roof-.736-.5*length,
                      BAY-.45,.03,length)


def windscreen(p):
    # Model real voids between vertical blades. The G08 foreground has a
    # gridded central run between two solid cheeks. F78 shows a higher crown
    # behind the screen. The enclosed service use remains uncertain.
    deck=LEVELS[-1]
    left,right=-4.04,12.975
    south,north=118.928,126.425
    hi=11.937
    for sign,y in ((-1,south),(1,north)):
        for x0,x1 in [(WEST+.54,left),(right,19.007)]:
            p.slab('base',x0,y-.095,x1,y+.095,deck,hi-.06)
            for j in range(1,round((x1-x0)/1.142)):
                x=x0+(x1-x0)*j/round((x1-x0)/1.142)
                p.box('joint',x,y+sign*.096,(hi+deck-.06)*.5,.011,.011,hi-.06-deck)
            p.box('alum',(x0+x1)*.5,y,hi-.03,x1-x0,.223,.06)
        for j in range(14):
            p.box('steel',left+(right-left)*j/13,y,(hi+deck)/2,.084,.168,hi-deck)
        for j in range(1,13*18):
            if j%18:
                p.box('pearl',left+(right-left)*j/(13*18),y,(hi+deck-.042)/2,
                      .024,.107,hi-deck-.108,.164)
        for z in (deck+.069,hi-.05):
            p.box('alum',(left+right)/2,y,z,right-left,.204,.084)
    for x in [WEST+.54,19.007,left,right]:
        p.box('base',x,(south+north)/2,(hi+deck-.08)*.5,.146,north-south-.19,hi-deck-.08)
    for a,b in [(WEST+.45,left-.04),(right+.04,19.115)]:
        p.slab('steel',a,south+.103,b,north-.103,hi-.158,hi-.073)
        for j in range(4):
            y=south+(north-south)*(j+1)/5
            p.box('joint',(a+b)*.5,y,hi-.068,b-a,.017,.013)
    # A shallow pitched cap with a ridge, not a flat projection.
    mid=(left+right)/2
    for a,b,u,v in [(left+.131,mid,hi-.404,hi+.662),(mid,right-.131,hi+.662,hi-.404)]:
        p.solid('greyblue',[(x,y,z+offset) for offset in (-.127,0.)
                            for x,y,z in [(a,south+.512,u),(b,south+.512,v),
                                          (b,north-.398,v),(a,north-.398,u)]])
        for j in range(7):
            y=south+.512+(north-south-.91)*j/6
            p.beam('alum',(a,y,u+.028),(b,y,v+.028),.077,.092)
    p.box('steel',mid,(south+north+.114)*.5,hi+.73,.146,north-south-.81,.075)
    for x in CORES:
        for dx in (-1.,1.):
            for y in (127.57,129.63):
                p.box('iron',x+dx,y,deck+.107,.163,.185,.214)
        p.box('grey_tile',x,128.6,deck+.656,2.74,2.451,.916)
        for j in range(10):
            p.box('anodized',x,127.346,deck+.318+.073*j,2.46,.101,.026)
        p.box('alum',x,128.6,deck+1.149,2.836,2.54,.074)


def wenzheng(p,walls,m,col):
    low,upper,deck=LEVELS
    slab(p,low,False)
    slab(p,upper,True)
    p.slab('roof',WEST,SOUTH,EAST,NORTH,deck-.29,deck)
    for x in CORES:
        core(m,x,low,upper)
        m.rail((x-1.775,125.,upper),(x-.043,125.,upper))
    for j,(z,top) in enumerate(zip(LEVELS,LEVELS[1:])):
        rooms(m,z,top-.29,j>0)
        for x,sgn in ((WEST,-1),(EAST,1)):
            # Punched openings and returns in the masonry end wall.
            a=SOUTH
            for y in (116.49,124.33,131.96):
                b=y-.779
                walls.slab('bluebrick',x-.163,a,x+.163,b,z,top)
                walls.slab('bluebrick',x-.163,b,x+.163,y+.779,z,z+.783)
                walls.slab('bluebrick',x-.163,b,x+.163,y+.779,z+3.61,top)
                glazed(walls,(x,y-.779),(x,y+.779),z+.783,z+3.61,
                       1.558,'jade','anodized',cross=1)
                walls.box('alum',x+sgn*.124,y,z+.781,.184,1.639,.053)
                a=y+.779
            walls.slab('bluebrick',x-.163,a,x+.163,NORTH,z,top)
    for y,sgn in [(SOUTH,-1),(NORTH,1)]:
        curtain(walls,y,sgn)
    p.slab('step',WEST-.12,FRONT,EAST+.12,SOUTH,-.187,low)
    incline(p,-16.756,EAST+.12,106.86,FRONT,-.011,low)
    incline(p,-3.537,4.67,NORTH,137.943,low,-.109)
    # Shallow horizontal shelter, flush inside the corner. The deeper western
    # strip joins the roof over the north-south line of blue-brick columns.
    h,red=col[9:11]
    p.slab('anodized',WEST-.19,FRONT,EAST+.19,SOUTH-.17,h+.032,h+.156)
    p.slab('tar',WEST-.19,FRONT+.124,EAST+.19,SOUTH-.17,h+.156,LIP-.071)
    p.slab('iron',-16.725,FRONT,EAST+.21,FRONT+.124,h+.062,LIP)
    p.slab('pearl',-16.725,FRONT-.027,EAST+.21,FRONT,h+.118,LIP-.058)
    p.slab('tar',WEST-.19,FRONT,-16.725,FRONT+.124,h+.156,LIP-.071)
    for x in (WEST-.2,EAST+.2):
        p.box('iron',x,(FRONT+SOUTH-.17)*.5,(LIP+h+.035)*.5,.086,
              SOUTH-FRONT-.17,LIP-h-.035)
    for j in range(12):
        x=WEST+BAY*j
        high_pier(p,x,JOINT,.587,1.38,-.061,h,red,False)
        p.box('scarlet',x+.013,JOINT-.698,h-.508,.129,.023,.93)
        if j<11:
            p.box('light',x+BAY*.5,111.524,h+.022,1.843,.063,.024)
        p.box('iron',x,111.244,h+.027,.016,4.706,.014)
    # Roof parapet and coping, lower than the central equipment enclosure.
    for y in (SOUTH,NORTH):
        p.box('bluebrick',(WEST+EAST)*.5,y,(deck+10.095)/2,EAST-WEST+.32,.32,10.095-deck)
        p.box('alum',(WEST+EAST)*.5,y,10.127,EAST-WEST+.387,.39,.064)
    for x in (WEST,EAST):
        p.box('bluebrick',x,(SOUTH+NORTH)*.5,(deck+10.095)/2,.32,NORTH-SOUTH-.32,10.095-deck)
        p.box('alum',x,(SOUTH+NORTH)*.5,10.127,.386,NORTH-SOUTH-.39,.064)
    windscreen(p)
    # The lobby threshold and the exterior walking surface meet at +38 mm.
    for y in (SOUTH+.934,NORTH-.981):
        m.box('carpet',.57,y,low+.005,5.475,1.76,.01)
        for x in [-3.234,4.357]:
            m.box('iron',x,y,low+.584,.18,.375,1.168)
            m.box('bluecoat',x,y-.2,low+.927,.128,.038,.141)
    for j in range(8):
        y=114.34+j*1.835
        if 119.45<y<122.9:
            continue
        m.box('light',.566,y,upper-.365,3.44,.117,.055)
