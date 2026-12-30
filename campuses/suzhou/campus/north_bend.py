"""Local correction to the north canal, beyond the bridge.
Survey observations and licence in survey/canalfit.py and NOTICE.txt.
"""
import numpy as np
import shapely as sh
from scipy.interpolate import CubicSpline
from geometry import GRID,mapxy
from north_frame import ORIGIN

BEND=[(338.329,258.481),(353.,286.36296),(369.,308.94015),
      (396.,332.92082),(425.,361.26996),(459.,387.18839),
      (494.,409.54788),(520.,422.67073),(542.,425.04803),(573.,424.98559)]

# Existing Ren alignment, from the road mesh. The rendered mesh is
# rechecked separately so the fit cannot silently diverge from the road.
ROAD=np.array([[573.853,404.88],[565.604,404.832],[551.599,403.738],[531.837,401.599],
               [512.572,397.089],[493.804,390.208],[475.453,381.42],[457.52,370.725],
               [442.571,360.144],[430.605,349.676],[423.029,339.203],[419.845,328.723],
               [421.563,320.205],[428.183,313.649]])


def xy(points):
    c,s=np.cos(GRID),np.sin(GRID)
    return np.array(points)@np.array([[c,s],[-s,c]])+mapxy(*ORIGIN)


def centre(canal):
    c,s=np.cos(GRID),np.sin(GRID)
    turn=np.array([[c,-s],[s,c]])
    x0=mapxy(*ORIGIN)
    path=(sh.get_coordinates(canal)-x0)@turn
    a,b=np.array(BEND).T
    before=path[path[:,0]<a[0]-.01]
    assert abs(path[len(before),0]-a[0])<.002
    xx=np.linspace(a[0],a[-1],82)
    yy=CubicSpline(a,b,bc_type=((1,1.87),(1,-.174)))(xx)
    return sh.LineString(np.vstack([before,np.c_[xx,yy]])@turn.T+x0)


def channel(canal):
    # Keep both walks and a grass verge clear where the south bank is
    # squeezed by the street. The 0.86 m generalisation happens downstream.
    mask=sh.LineString(xy(ROAD)).buffer(6.50,quad_segs=6)
    return centre(canal).buffer(10.14,quad_segs=5).difference(mask)


def keep_clear(s,t,park):
    """Cull only after the shared, deterministic planting sequence."""
    region=sh.Polygon(xy([(315,246),(595,246),(595,455),(315,455)]))
    clash=t.all_water.intersection(region).buffer(.35)
    yard=[sh.Polygon(p) for k,p in s.coverage if k in
          ('bank_hall','bank_shed','bank_site','clinic','clinic_yard','clinic_annex')]
    extent=sh.union_all([clash,*yard]).buffer(.18)
    sh.prepare(extent)
    rejected={}
    for key,m in park.kind.items():
        if key.startswith('leaf_context_'):counter='outer_groves'
        elif key.startswith('leaf_grove_'):counter='grove_instances'
        elif key.startswith('leaf_'):counter='tree'
        elif key.startswith('shrub_'):counter='shrub'
        elif key.startswith('person_'):counter='human'
        else:continue
        n=len(m.transforms)
        m.transforms[:]=[p for p in m.transforms if not sh.contains_xy(extent,*p[:2])]
        delta=n-len(m.transforms)
        if not delta:continue
        if counter in ('outer_groves','grove_instances'):s.meta[counter]-=delta
        else:park.count[counter]-=delta
        rejected[key]=delta
    s.meta['bank_cull']=rejected
