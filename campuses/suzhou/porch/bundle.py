"""Cross-check the forecourt in two front photographs and a flying approach.

The cameras have no surveyed pose. Manual pixel coordinates are observations
on resized frames of F (NJU's 2023-07-22 film) or the photo sizes in portal.py.
The upper screen and lawn were not used to pose the 78.6 s check image. This
is a frame of the same approach, not an independent camera or a surveyed site.
"""
from dataclasses import dataclass,asdict

import numpy as np
from scipy.optimize import least_squares

from fit import add_camera,flight,project,station,PIER,DEPTH
from portal import READINGS


@dataclass(frozen=True)
class Shape:
    east:float
    pitch:float
    crest:float
    sill:float
    west:float
    turf:float
    half:float

    def summary(self):
        return {k:float(v) for k,v in asdict(self).items()}

    def fit(self,key,pt,frame):
        x,y,z=pt
        if key.startswith(('fold','pleat')):
            # On the south side the left-most corner is too oblique to
            # separate the terminal fins from the corner in the source.
            x=self.west if frame==78 and key.startswith('fold0.') else self.east
            y=57+(y-57)*self.pitch/2.12
            z=self.crest if z>18. else self.sill
        elif key.startswith(('lawn','land')):
            x=self.turf
            y=57+np.sign(y-57)*self.half
        return x,y,z

    @property
    def depth(self):
        return self.pitch*14


ORIGINAL=Shape(-20.3,2.12,23.107,12.12,-46.4,-8.62,32.84)
NAMES=('Approach78','Approach792','Approach44','Passage786','HallA17')
FRAMES=(78,79.2,44,78.6)
SIZES=((1920,1080),(1920,1080),(1060,596),(1300,731),(1080,598))


def gate78(c,w):
    """Native 1920 x 1080 flight frame at 78.0 s.

    Reference axes first, then the 79.2 s companion view. The last boolean
    in the flight rows is used only for control vs test points in the
    BETWEEN view. The bundle uses all manual observations in the three
    fitting views. Compare their residuals only as in-sample quantities.
    """
    rows=[]
    def mark(label,P,q,r=3.,train=True):
        if q:rows.append((label,P,q,r,train))
    for j,y in enumerate(station(c)[:7]):
        for label,h,pix in [('sC',9.53,[(865,542),(840,556),(809,574),(775,593),(731,616),(677,641),(610,672)]),('sB',-.011,[(865,683),(842,706),(809,735),(774,767),(731,811),None,None])]:
            mark(label+str(j),(PIER+c[13],114-y+DEPTH,h),pix[j],3.,j not in(1,5))
    for j,y in enumerate(station(c)[:7]):
        for label,h,pix in [('nC',9.53,[(956,496),(964,492),(974,486),(980,481),(988,478),(995,476),(1001,474)]),('nB',-.011,[(954,591),(964,582),(973,574),(981,565),(988,559),(997,554),(1002,547)])]:
            mark(label+str(j),(PIER+c[13],y-DEPTH,h),pix[j],2.75,j not in(1,4))
    mark('lipS',(-16.725,44.51,9.94),(865,532))
    mark('lipN',(-16.725,69.23,9.94),(957,490))
    mark('lipCorner',(-16.725,108.89,9.94),(1020,455),3.7,False)
    mark('lawnSW',(-8.62,24.16,.006),(744,958),8.,False)
    mark('lawnNW',(-8.62,89.84,.006),(1040,548),8.,False)
    for j,(xyz,uv) in enumerate(zip([(w[10],37.62,.117),(w[10],76.38,.117),(w[11],37.62,.117),(w[11],76.38,.117)],[(1487,814),(1319,603),(1691,835),(1410,610)])):
        mark('water'+str(j),xyz,uv,6.,False)
    for i,xy in enumerate([(-46.4,28.38),(-20.3,28.38),(-20.3,85.62)]):
        for j,z in enumerate([23.107,12.12]):
            mark('fold%d.%d'%(i,j),(*xy,z),[[(149,258),(188,493)],[(573,262),(589,518)],[(937,349),(933,449)]][i][j],7.,False)
    mark('wz',(28.875,109.644,9.54),(1361,479),4.,False)
    mark('wzf',(28.875,109.644,0.),(1360,544),5.,False)
    mark('lipE',(29.085,108.89,9.94),(1367,473),4.,False)
    return rows


def between(c,w):
    """1300 x 731 frame at 78.6 s. Fit only to the colonnade and eave."""
    rows=[]
    def add(label,pt,pixel,scale=2.,train=True):
        if pixel:rows.append((label,pt,pixel,scale,train))
    for south,heads,feet in [
                (True,[(559,389),(524,402),(480,419),(422,443),(340,474),(208,521),None],
                    [(553,526),(518,556),(475,593),(419,642),(336,711),None,None]),
                (False,[(667,348),(674,344),(683,340),(690,337),(698,334),(705,332),(711,329)],
                    [(662,432),(672,424),(680,416),(688,409),(695,402),(702,397),(709,391)])]:
        for j in range(7):
            y=station(c)[j]-DEPTH
            if south:y=114-y
            for z,key,uv in [(c[9]-.03,'head',heads[j]),(-.011,'foot',feet[j])]:
                add(('south' if south else 'north')+key+str(j),(PIER+c[13],y,z),uv,2.34,j not in (1,4))
    for side,at in enumerate([(562,378),(669,344)]):
        add('lip%d'%side,(-16.725,[44.51,69.23][side],9.94),at)
    add('corner',(-16.725,108.89,9.94),(727,321),3.)
    add('wz',(29.085,108.89,9.94),(1024,349),3.)
    add('land',(-8.62,89.84,.006),(738,396),4.,False)
    add('west',(w[10],76.38,.117),(996,464),4.,False)
    add('east',(w[11],76.38,.117),(1095,473),6.,False)
    # Folds at both ends and within the flight.
    for j,u,v,x,y in [(0,170,22,188,340),(1,235,49,249,335),(2,291,73,298,331),
                         (3,337,91,341,329),(4,375,107,376,325),(5,408,120,408,323),
                         (6,436,132,436,321),(7,461,142,457,319),(8,482,151,479,318),
                         (9,501,159,498,316),(10,519,167,515,315),(11,534,173,528,314),
                         (12,547,178,542,313),(13,559,183,553,312),(14,570,188,565,312),
                         (15,580,192,575,310),(27,661,225,655,304)]:
        for k,Z,pair in [('cap',23.107,(u,v)),('sill',12.12,(x,y))]:
            add('fold%d.%s'%(j,k),(-20.3,57.+(j-13.5)*2.12,Z),pair,4.,False)
    return rows


def distances(pose,shape,frame,rows):
    xyz=[shape.fit(key,pt,frame) for key,pt,*_ in rows]
    measured=np.array([v[2] for v in rows])
    return project(pose[:8],xyz,trial=True,roll=pose[8])-measured


def localise(rows):
    """Do not use the upper room, water or lawn at 78.6 s to solve the pose."""
    start=np.array([ -2.,12.,16.,105.,-6.,548.,650.,350.,.045])
    sigma=np.array([3.,6.,2.3,4.,3.,16.,11.,19.,.039])
    train=[r for r in rows if r[-1]]
    if any(r[0].startswith(('west','east','land','fold')) for r in train):
        raise ValueError('unused check point became a control')
    def residual(p):
        delta=distances(p,ORIGINAL,78.6,train)
        return np.r_[(p-start)/sigma,(delta/np.array([r[3] for r in train])[:,None]).ravel()]
    result=least_squares(residual,start,loss='soft_l1')
    if not result.success:raise ValueError(result.message)
    return result.x


def west_rows(shape):
    for i,(label,marked,key,old,axes) in enumerate(READINGS['A17']):
        x,r,z=axes
        if i<2:x,r,z=shape.west,13.5*shape.pitch,(shape.crest,shape.sill)[i]
        for j,sign in enumerate((1,-1)):
            yield label+str(j),(x,57.+r*sign,z),marked[2*j:2*j+2],7. if i==5 else 4.2,True


def bundle(c,w):
    p79,r79=flight('F79',c,w)
    p44,r44=flight('F44',c,w)
    rows=(gate78(c,w),r79,r44)
    # Axes in metres. The G14 and A17 images supply perspective and height
    # constraints at opposite ends. Do not assume A17 also had G14's EXIF.
    start=np.r_[1.23,-5.9,19.84,104.,-9.3,813.,953.,527.,.05,p79,p44,
                -22.96,2.21,24.4,13.1,-46.4,-11.87,39.2,
                79.,1.46,508.,536.,429.]
    error=np.r_[4.,5.,2.,7.,6.,43.,24.,30.,.031,
                4.,4.,1.5,6.,6.,33.,24.,30.,.031,
                4.,4.,1.5,6.,6.,24.,18.,18.,.044,
                3.,.14,1.75,1.72,.8,2.95,4.6,
                6.,.41,56.,3.,7.]

    def unpack(p):
        shape=Shape(*p[27:34])
        x,z,f,u,v=p[34:]
        return shape,p[:27].reshape(3,9),np.array([-x,57.,z,0.,0.,f,u,v,0.])

    def loss(p):
        g,poses,west=unpack(p)
        out=[(p-start)/error]
        for frame,cam,checks in zip(FRAMES[:3],poses,rows,strict=True):
            diff=distances(cam,g,frame,checks)
            out.append((diff/np.array([r[3] for r in checks])[:,None]).ravel())
        # The upper screen's edges in G14. Preserve the earlier station as
        # a prior, and keep the water reflection out of the solve.
        a=(16*1160/36)/(26.4-g.east)
        out.append(np.array([27*g.pitch*a-630.,355.-(g.crest-.66)*a-107.5,
                             355.-(g.sill-.66)*a-228.5])/[4.,2.9,2.9])
        for _,v,mark,sigma,_ in west_rows(g):
            x,y,z=v
            k=west[5]/(x-west[0])
            pix=[west[6]-k*(y-57.),west[7]-k*(z-west[2])]
            out.append((np.array(pix)-mark)/sigma)
        return np.concatenate(out)

    result=least_squares(loss,start,loss='soft_l1')
    g,poses,west=unpack(result.x)
    if not (result.success and -25.<g.east<-22. and -48.<g.west<-45. and
            2.12<g.pitch<2.38 and 12.85<g.sill<13.7 and 23.5<g.crest<25.5 and
            37.5<g.half<40 and -13.8<g.turf<-10.5):
        raise ValueError(g)
    independent=between(c,w)
    cameras=[*poses,localise(independent),west]
    return g,cameras,(*rows,independent,list(west_rows(g)))


def install(scene,c,w):
    g,poses,_=bundle(c,w)
    for i,(key,pose,gate) in enumerate(zip(NAMES,poses,SIZES,strict=True)):
        title='A17 · 天枢楼西面' if i==4 else f'F{FRAMES[i]:.1f} · 入口和折板'
        add_camera(scene,key,title,gate,pose)
    return g
