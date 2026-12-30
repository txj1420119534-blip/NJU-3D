"""River-facing façades at Ren and the end of Yong C. Public shell only."""
def wings(s):
    from ren_frame import site
    def q(x,y,z):return *site(x,y),z
    for key,label,eye,target,lens in [
        ('RenEastB','乙栋东面',(94.57,14.49,18.71),(60.57,14.49,18.71),22.11),
        ('RenEastD','丁栋东面',(70.04,56.84,18.71),(35.10,56.84,18.71),22.11),
        ('RenEastF','己栋东面',(44.07,98.20,18.71),(9.055,98.20,18.71),22.11),
        ('RenNorthB','乙栋北端',(72.54,63.21,24.44),(54.39,33.51,19.13),23.17),
        ('RenNorthF','己栋北端',(10.73,147.14,19.49),(1.13,118.97,18.71),20.1),
        ('RenOrange','丁栋河侧转角',(46.57,81.31,20.7),(35.1,73.55,20.43),26.29),
        ('RenCloister','丁栋楼间仰视',(40.04,67.78,1.657),(33.54,59.09,15.63),18.5),
        ('RenNiche','乙栋凹廊近看',(68.4,11.84,22.83),(60.02,17.64,22.47),23.93),
        ('RenAtria','己栋朝东竖窗',(19.41,118.63,14.51),(9.24,110.36,13.52),20.88),
        ('YongRiver','勇园丙 · 东面楼梯窗',(29.19,135.49,23.2),(-8.945,135.49,23.2),18.43),
        ('YongLabel','勇园丙 · 楼号',(6.82,122.9,39.02),(-8.91,134.,39.52),29.26),
        ('YongSteps','勇园丙 · 雨廊仰望',(-6.04,123.52,1.644),(-11.46,136.24,17.65),18.3)]:
        s.camera(key,label,q(*eye),q(*target),lens)


# The river-side face is handed. Aperture axes and parapet patterns
# alternate every floor while wall joints stay vertically aligned.
PITCH=3.69
LEVEL=3.675
BASE=4.58
FIRST_AXIS={1:-18.122,3:-18.251,5:-17.891}
SWING=.456
HEAD=2.545
JAMB=1.216
HUE=('RRR.R.R.RR','....R.R.R.','RR..R.R.R.','...RR.R.R.',
     'RR..R...R.','....RR.RR.','R...R.....')


def niche(p,left,warm):
    shift=-SWING if left else SWING
    a,b=shift-JAMB,shift+JAMB
    half=PITCH*.5
    # Exterior casing, horizontal cut and one solid half-sill. Work in
    # front of the original tower core so that the glass remains recessed.
    p.slab('shell',-half,.083,half,1.816,.0,.179)
    p.slab('base',-half,.228,half,1.792,LEVEL-.178,LEVEL+.001)
    p.slab('cloud',-half+.005,-.092,half-.005,.178,.0,.234)
    p.slab('cloud',-half+.005,-.092,a,.227,.234,HEAD)
    p.slab('cloud',b,-.092,half-.005,.227,.234,HEAD)
    p.slab('cloud',-half+.005,-.092,half-.005,.178,HEAD,LEVEL-.009)
    p.slab('alabaster',-half+.007,-.104,-half+.071,.177,.002,LEVEL-.018)
    p.slab('stone',-half+.004,.207,-half+.143,1.77,.17,LEVEL-.138)
    p.slab('shell',half-.099,.227,half-.004,1.77,.17,LEVEL-.138)
    # The return appears warm mainly from one side of the building.
    u,v=(a,a+.97) if left else (b-.97,b)
    p.slab('cloud',u,-.092,v,.197,.234,1.398)
    p.slab('alum',u-.027,-.127,v+.027,.201,1.398,1.449)
    x,y=(v,b) if left else (a,u)
    p.slab('clear',x,.025,y,.053,.242,1.364)
    for j in [x+.029,(x+y)*.5,y-.029]:
        p.box('alum',j,.036,.805,.029,.058,1.15)
    p.slab('alum',x-.03,-.005,y+.03,.086,1.348,1.411)
    # Colour only the service-side reveal. The remaining opening is
    # glazing, divided into an upper vent, a door and a short side-light.
    c='renochre' if warm else 'mist'
    side=(a+.074 if left else b-.074)
    p.box(c,side,.935,1.814,.142,1.406,3.267)
    p.box(c,side+(.044 if left else -.044),1.463,1.744,.239,.138,3.153)
    p.box('jade',shift,1.616,1.657,2.758,.079,2.998)
    for j in (a+.035,(a+b)*.5,b-.035):
        p.box('iron',j,1.545,1.672,.047,.084,2.923)
    for h in (.227,2.218,3.089):
        p.box('iron',shift,1.541,h,2.66,.085,.043)
    # Reveal under the deep concrete head and rain drip.
    p.slab('base',a,.147,b,1.66,HEAD,HEAD+.188)
    p.box('alum',shift,-.105,.237,2*JAMB+.032,.148,.035)


def shutter(p):
    """Vented attic. The solid nib is on the opposite side to the row below."""
    half=PITCH*.5
    a,b=SWING-JAMB,SWING+JAMB
    p.slab('shell',-half,.224,half,.687,.0,3.393)
    p.slab('cloud',-half+.005,-.092,a,.231,.0,3.401)
    p.slab('cloud',b,-.092,half-.005,.231,.0,3.401)
    p.slab('cloud',a,-.092,b,.23,3.185,3.401)
    p.slab('cloud',b-.97,-.092,b,.222,.0,1.334)
    p.slab('base',a,-.036,b,.155,.0,3.203)
    for j in range(29):
        e=b-.965 if j<12 else b
        p.slab('mist',a+.007,-.086,e-.007,-.032,.017+.109*j,.096+.109*j)
    for x in (a+.057,a+1.421,b-.061):
        p.box('alabaster',x,-.069,1.59,.038,.058,3.17)
    p.slab('alabaster',-half+.007,-.104,-half+.071,.193,.0,3.379)


def kit(s):
    from ren import prototype,back_window
    table={}
    for left in (True,False):
        for warm in (True,False):
            key=('left' if left else 'right')+('_red' if warm else '_grey')
            name='仁园 | 临河凹窗 · '+('左' if left else '右')+('暖灰' if not warm else '橙红')
            table[left,warm]=prototype(s,'bay_east_'+key,name,23,niche,left,warm)
    table['vent']=prototype(s,'east_vent','仁园 | 临河百叶',23,shutter)
    table['west']=prototype(s,'west_return','仁园 | 背河窗台',23,back_window,LEVEL)
    return table


def river(p,w,d,top,idx,add,parts):
    """Use the 7 x 10 register read in F at 110.84-114.80 seconds."""
    from math import pi
    a=FIRST_AXIS[idx]
    y=-d*.5
    for j in range(10):
        u=a+j*PITCH
        for i,row in enumerate(HUE):
            h=BASE+(6-i)*LEVEL
            add(parts[i%2==0,row[j]=='R'],u,y,h)
            add(parts['west'],(j-4.5)*3.72,-y,h,pi)
        add(parts['vent'],u,y,BASE+7*LEVEL)
    left=a-PITCH*.5
    right=left+10*PITCH
    end=right+1.434
    # Vertical glazing disappears behind the orange return in a view
    # from the north. The head lines up with the topmost balcony.
    high=BASE+6*LEVEL+HEAD
    p.slab('cloud',-w*.5,y-.089,left,y+1.692,BASE,top)
    p.slab('cloud',right,y-.089,w*.5-.303,y+1.69,high,top)
    p.slab('cloud',end,y-.091,w*.5-.303,y+1.66,BASE,high)
    p.slab('renochre',right-.003,y-.103,right+.089,y+1.513,BASE,high)
    p.slab('renjade',right+.08,y+1.468,end,y+1.584,BASE,high)
    for j in range(14):
        h=BASE+j*(high-BASE)/14+.042
        p.slab('iron',right+.044,y+1.412,end,y+1.506,h,h+.053)
    for u in [right+.11,end-.038]:
        p.box('iron',u,y+1.448,(high+BASE)/2,.052,.096,high-BASE)
    for j in range(1,7):
        h=BASE+7*LEVEL+(j-4)*.843
        if BASE<h<top:
            p.slab('stone',max(end if h<high else right,left),y-.105,w*.5,y-.059,h,h+.013)
    low=BASE+7*LEVEL
    p.slab('shell',left,y-.078,right,y+.686,low+3.392,top)
    # Align the parapet and close the corners of the west return.
    p.slab('shell',-w*.5,-y-.717,w*.5,-y+.004,low,top)
    for sign in (-1.,1.):
        p.slab('stone',sign*18.6,-y-.895,sign*w*.5,-y+.018,BASE,low)


def panel(p,x,a,b,h0,h1,vent,lights):
    """Punched openings and narrow flashings, with glazing behind the jambs."""
    r=.59
    def wall(lo,hi,z0,z1):
        p.slab('cloud',x-.29,lo,x+.098,hi,z0,z1)
    wall(a,vent-r,h0,h1)
    wall(vent+r,b,h0,h1)
    last=h0
    for h in lights:
        wall(vent-r,vent+r,last,h-r)
        last=h+r
        p.slab('graphite',x-.128,vent-r,x-.06,vent+r,h-r,h+r)
        for side in (-1.,1.):
            p.box('steel',x-.012,vent+side*.555,h,.149,.065,1.179)
            p.box('steel',x-.012,vent,h+side*.555,.149,1.045,.069)
        p.box('alum',x+.028,vent,h-.593,.295,1.253,.051)
    wall(vent-r,vent+r,last,h1)


def stair(p,x,a,b,z,high,yong):
    """Opaque stair core and two layers of curtain wall, local +X facing out."""
    w=b-a
    k=5 if yong else 3
    p.slab('inside',x-.315,a,x-.181,b,z,high)
    p.slab('renjade',x+.018,a,x+.082,b,z,high)
    for j in range(k+1):
        v=a+j*w/k
        mat='iron' if yong or j!=1 else 'cloud'
        p.box(mat,x+.098,v,(z+high)/2,.112,.059 if mat=='iron' else .256,high-z)
    n=11 if yong else 8
    step=(high-z)/n
    for j in range(n):
        h=z+step*j
        for dz in (0.,.5):
            p.box('iron',x+.104,(a+b)*.5,h+dz*step,.089,w,.06)
        if yong:
            for k0,k1 in ((0.,1.6),(2.8,3.95)):
                lo=a+w/k*k0
                hi=a+w/k*k1
                p.slab('jade',x+.075,lo,x+.103,hi,h+.239,h+1.611)
                for t in ((lo,(lo+hi)*.5,hi) if k0==0 else (lo,hi)):
                    p.box('anodized',x+.139,t,h+.907,.093,.052,1.463)
                for t in (h+.191,h+1.611):
                    p.box('anodized',x+.133,(lo+hi)*.5,t,.127,hi-lo,.075)
        elif j%2:
            p.box('base',x-.146,(a+b)*.5,h-.054,.154,w,.129)
    p.box('alum',x+.104,(a+b)*.5,high-.024,.136,w,.054)


def north(p,x,d,top,idx):
    """North end wall with square vents at every other storey."""
    y=-d*.5
    k={1:2.12,3:1.989,5:1.871}[idx]
    slit=y+.715
    p.slab('cloud',x-.36,y-.071,x+.103,slit,BASE,top)
    # The colour on the inside of this slot can be seen obliquely.
    p.slab('renochre',x-.233,slit,x-.177,slit+.487,BASE,top)
    panel(p,x,slit+.487,k,BASE,top,k-1.412,[6.41+2*LEVEL*j for j in range(4)])
    for j in range(8):
        h=BASE+(j+1)*(top-BASE)/8
        p.slab('cloud',x-.33,slit,x+.103,slit+.487,h-.415,h)
    for v,h,w,a in [
        (1.21,0.,1.271,4.12),(3.095,4.12,.629,2.435),
        (4.967,6.545,1.268,4.976),(3.715,11.521,1.252,2.47),
        (6.226,13.991,1.248,4.973),(3.715,18.964,1.252,2.464),
        (1.222,21.428,.625,4.948)]:
        p.slab('renash',x+.082,y+v,x+.124,y+v+w,top-h-a,top-h)
    end=-y-.219
    stair(p,x,k,end,BASE,top,False)
    p.slab('cloud',x-.39,end,x+.128,-y,BASE,top)


def yong_c(p,x,d,top):
    """East end of Yong C, facing the bend of the river."""
    y=-d*.5
    k=1.245
    panel(p,x,y,k,BASE,top,y+.838,[16.899,31.817])
    for v,h,w,a in [
        (.71,0.,1.198,4.037),(1.908,4.037,1.21,2.418),(3.741,6.46,.61,4.865),
        (6.738,11.326,.621,2.597),(3.741,13.94,.61,4.84),(1.908,18.785,1.21,2.449),
        (6.738,18.788,.621,2.449),(.71,21.242,1.198,4.874),(7.359,21.243,.623,4.854),
        (3.741,26.111,1.761,2.457),(1.909,31.044,1.822,4.937),
        (7.359,33.506,.623,4.85)]:
        p.slab('renash',x+.082,y+v,x+.124,y+v+w,top-h-a,top-h)
    end=-y-.422
    stair(p,x,k,end,BASE,top,True)
    p.slab('cloud',x-.319,end,x+.127,-y,BASE,top)
