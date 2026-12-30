"""West edge at the northern basketball court. All dimensions in metres.

Tie the far edge of the grey runoff and seven visible feet to a single
3-11 front crop. The 3, 3-05 and 3-12 panoramas have different foliage.
Use their visible, common pair of lamp heads only as image checks.
"""
from math import cos,sin

# Primary observations in a front tile mosaic cropped at (2484,5506)
# before .77 scaling. Keep these separate from the more distant shots.
FEET=[(165,691),(282,586),(388,495),(478,409),(558,342),(357,528),(615,757)]
BORDER=[(210,691),(312,585),(412,495),(484,435),(561,368)]
# The last segment is hidden by branches. End it at the existing deck.
WEST=-488.56
BASES=[(-489.668,238.541),(-489.597,243.711),(-489.415,248.845),
       (-489.482,254.331),(-489.272,259.174)]
LIGHT=(-489.308,246.929)
OTHER=(-479.08,236.966)
# Nominal bracket. The upper cap stands 0.188 m above it in the rig.
HEIGHT=9.574
END=(238.093,271.135)
SIZES=(1.032,1.127,1.203,1.094,.986)


def grade(s):
    # Link the lawn below the trees to the same GROUND as the south
    # and east edges. Avoid a 0.8 m artificial drop next to the kerb.
    import numpy as np
    from banks import GROUND
    x,y,z=s.xx,s.yy,s.zz
    i=(x>=-507.)&(x< -484.)&(y>=212.)&(y<=289.)
    a,b=x[i],y[i]
    def smooth(t):
        t=np.clip(t,0.,1.)
        return t*t*(3.-2.*t)
    w=smooth((a+507.)/11.)*smooth((b-212.)/20.)*smooth((289.-b)/17.)
    z[i]+=w*(GROUND-z[i])


def check_frame(roots,head,edge,checks):
    import numpy as np
    from platform_fit import project,camera_matrix
    from backcourt_fit import crop
    import gables
    import upper
    from banks import COURT
    f=camera_matrix(*crop(gables.COURTS,"front",8704,2484,5506,.77))
    seen=project(f,roots)
    delta=seen-np.asarray(FEET)
    pole=project(f,[head])[0]
    a=f[:2]-np.asarray(BORDER)[:,:,None]*f[2]
    xy=np.linalg.solve(a[:,:,:2],-a[:,:,2:3]*(COURT-.014)-a[:,:,3:])[:,:,0]
    if np.max(abs(delta))>.1 or max(abs(pole-[357.,117.]))>1.6:
        raise ValueError(("West roots and mast",delta,pole))
    if max(abs(xy[:,0]-edge))>.326:raise ValueError(("Runoff",edge,xy))
    # Same principal lamppost further east. Do not treat the remaining
    # upper-canopy lights as a reliable complete inventory.
    residuals={}
    for name,cam,observed in [
        ("Z",crop(upper.WEST,"left",8448,7168,6144,.82),(610.,884.)),
        ("W",crop(gables.WINTER,"front",8704,2560,4608,.90),(498.,510.))]:
        d=project(camera_matrix(*cam),[checks])[0]-observed
        residuals[name]=d.tolist()
    return dict(roots_px=delta.tolist(),lamp_px=pole.tolist(),edge_m=(xy[:,0]-edge).tolist(),
                eastern_lamp_delta_px=residuals)


def walks():
    yield "BankRunoff","从北侧边线沿白刷树列走向篮架",1.368,[
        (-486.709,268.807),(-486.584,265.214),(-486.47,259.033),
        (-486.372,251.507),(-486.509,245.321),(-486.049,242.14),
        (-484.761,240.711),(-483.03,240.314),(-480.568,240.207),
        (-478.931,240.724),(-478.022,241.622),(-476.451,243.274),
        (-475.381,246.231),(-475.102,249.107)]


def gaze(x,y,z,a,b,s,blend):
    t=.733*blend(s,3.,8.)*blend(s,20.,15.)-.35*blend(s,23.,27.)*blend(s,34.,30.)
    dx,dy=a-x,b-y
    return x+dx*cos(t)-dy*sin(t),y+dx*sin(t)+dy*cos(t),z-.13

# A second crop at (1536+268/.37,5120+454/.37), scale .37*1.4.
# Trees with an unresolved common crown are placed at the lower end.
BELOW=[(-487.215,231.040,1.03,175,158),(-485.309,228.094,.787,184,220),
       (-484.11,231.093,.964,280,164),(-482.265,228.068,1.035,291,228),
       (-477.857,231.346,.766,497,174),(-477.018,230.466,.64,514,193),
       (-480.661,221.535,.772,224,385),(-478.675,222.015,1.116,313,379),
       (-475.312,230.783,1.082,578,191)]
