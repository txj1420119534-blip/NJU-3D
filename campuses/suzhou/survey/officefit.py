"""West administration. Fit a common envelope to the two school views.

G00 is measured at 922 × 615, with detail marks made on a crop of the 6000
pixel original. G01 is 799 × 449. Observed edges, no copied picture data.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from forumfit import project

# Each tuple contains a rough value (not a dimension label) and a prior scale.
# The ground court is level. The axial stair to the road is checked separately.
CAM=[
    ('G00','OfficeShift',(922,615),
     [0.,-104.,3.21,90.,.5,685.,461.,425.],
     [1.3,6.5,.83,1.45,3.6,72.,6.,48.]),
    ('G01','OfficeOblique',(799,449),
     [19.,-43.,2.6,122.,5.,403.,399.5,225.],
     [9.,9.,.88,18.,15.,83.,11.,38.])]
PRIORS=dict(
    width=(69.31,1.52),eave_y=(-10.86,1.77),eave_z=(16.31,.89),ridge_z=(19.22,1.02),
    wall_y=(-10.86,1.93),corner=(31.22,.86),lobby=(6.237,.47),face=(-14.36,1.71),
    back=(.31,1.72),cap=(6.812,.59),overhang=(1.02,.173),peak=(30.35,1.34),
    tower_z=(27.92,1.33),pier_z=(24.93,1.24),glass=(3.15,.31),ledge=(18.82,.97),
    eyebrow=(6.411,.64),awning=(-19.51,1.83),canopy_z=(6.24,.78),front_z=(1.26,.73),
    split=(6.31,.64),window_z=(11.68,.81),corner_inner=(27.38,.83),
    cut=(8.44,1.09),stair_x=(10.26,1.17),foot_y=(-77.,2.73),
    rise=(1.26,.28),stair_run=(4.56,1.35),pediment_back=(2.68,1.25))
START=np.array([x for row in CAM for x in row[3]]+[x for x,y in PRIORS.values()])
SCALE=np.array([x for row in CAM for x in row[4]]+[y for x,y in PRIORS.values()])


def detail(x,y):
    return (round((1360+x/.42)*922/6000,2),round((1410+y/.42)*615/4000,2))


def pairs(shape):
    (width,Y,H,hr,f,w,l,u,v,cap,proj,h,top,c,g,z,a,b,d,k,S,T,m,
     cut,sx,foot,rise,run,apex)=shape
    out=[[],[]]
    def put(mark,part,q,first,second=None,sigma=3.):
        for j,uv in enumerate((first,second)):
            if uv:
                out[j].append((mark,part,q,uv,sigma))
    for j,side in enumerate([-1,1]):
        suffix='_w' if j==0 else '_e'
        def edge(name,part,x,y,z,duo,oblique,err=3.):
            put(name+suffix,part,(x*side,y,z),detail(*duo[j]),oblique[j],err)
        edge('eave','office_roof',width/2,Y,H,[(22,338),(1358,341)],[(155,249),(742,163)],2.5)
        edge('ridge','office_roof',width/2-cut,.13,hr,[(221,286),(1168,292)],[None,None],4.)
        edge('fin','office_wall',w,f,H-1.11,[(87,356),(1294,357)],[(175,250),(682,187)],5.)
        edge('corner_foot','office_wall',w,f,k,[(94,633),(1291,637)],[(168,355),(690,362)],4.)
        edge('brick_break','office_wall',m,f,S,[(158,539),(1226,544)],[(191,324),(633,304)],3.)
        edge('glass_strip','office_wall',m,f,T,[(165,425),(1216,428)],[(191,282),(627,232)],4.)
        edge('spire_cap','office_tower',cap,u-proj,top,[(556,80),(831,81)],[(297,106),(399,72)],2.4)
        edge('spire_pier','office_tower',l,u,c,[(566,133),(819,134)],[(302,128),(392,105)],3.)
        edge('stone_foot','office_tower',l,u,k,[(569,644),(818,644)],[(299,361),(392,362)],4.)
        edge('balcony','office_tower',g,u,z,[(625,259),(760,259)],[(321,182),(367,174)],3.3)
        edge('entrance','office_porch',a,b,d,[(559,530),(828,531)],[(232,312),(338,301)],3.)
        put('stair_base'+suffix,'office_court',(side*sx,foot,.039),
            [(231,518),(700,520)][j],None,7.)
        put('stair_crown'+suffix,'office_court',(side*sx,foot+run,rise),
            [(276,481),(651,481)][j],None,6.)
    put('spire_tip','office_tower',(0.,u-proj+apex,h),detail(693,20),(362,72),3.2)
    put('spire_rear','office_tower',(cap,v+proj,top),None,(458,113),4.)
    put('pier_rear','office_tower',(l,v,c),None,(456,143),4.)
    put('eave_rear','office_roof',(width/2,9.61,H),None,(742,210),6.)
    return out


def loss(a):
    result=list((a-START)/SCALE)
    wall,edge=a[20],a[17]
    result.extend([((wall-edge)-1.48)/.31,(a[35]-a[42])/.13])
    for camera,marks in zip([a[:8],a[8:16]],pairs(a[16:])):
        _,_,xyz,uv,err=zip(*marks)
        result.extend(((project(camera,xyz,trial=True)-uv)/np.array(err)[:,None]).ravel())
    return result


def solve():
    res=least_squares(loss,START,loss='soft_l1')
    assert res.success
    return res.x


def supplemental(lower=False):
    """Second-floor upper jambs informed a revision, then test the lower jambs."""
    front=[]
    side=[]
    levels=[
        ([9.541,12.669,16.956,20.021,23.21],9.433,
         [(484,469),(423,469),(338,468),(279,467),(211,466)],
         [(864,470),(925,470),(1011,472),(1070,471),(1135,471)],
         [(430,272),(459,268),(503,263),(535,260),(572,256)]),
        ([17.02,20.16,23.32],1.779,[(334,619),(275,619),(209,618)],
         [(1014,623),(1080,625),(1140,626)],[(505,351),(542,353),(578,355)])]
    xs,h,lefts,rights,obliques=levels[int(lower)]
    for i,(x,left,right,oblique) in enumerate(zip(xs,lefts,rights,obliques,strict=True)):
        for s,mark in ((-1,left),(1,right)):
            label=('lower_' if lower else 'jamb_')+('east' if s>0 else 'west')+'_'+str(i+1)
            q=(s*x-.91,-9.694,h)
            front.append((label,'office_wall',q,detail(*mark)))
            if s>0:side.append((label,'office_wall',q,oblique))
    return [front,side]


def report(model,out,tool=None,spp=6):
    from photogates import assess,summarise
    from civic import OFFICE
    vec=solve()
    other=[a+b for a,b in zip(supplemental(),supplemental(True))]
    data=assess(model,CAM,vec,pairs(vec[16:]),other,OFFICE,.38,out=out,tool=tool,spp=spp)
    for view in data.values():
        for k in ('lower','jamb'):
            view[k]=summarise([r for r in view['rows'] if r['feature'].startswith(k+'_')])
            print(view['camera'],k,view[k])
    return dict(origin_guide=OFFICE,envelope=dict(zip(PRIORS,vec[16:].round(4).tolist())),
                views=data)


if __name__=='__main__':
    from photogates import command
    command(report)
