"""Two contrasting levels of access along Lixing and the palm lawn."""
import numpy as np
import shapely as sh
from entry_walk import grade
from ribbons import ground,lane,triangulate
import gables as g
import lixing as l
import palm as a
import student_entries as e


def record(s,verts,faces):
    # Reuse the existing browser and camera exact-triangle query. Divide
    # the mesh into bands so the inner test need not scan the road.
    if not hasattr(s,"student_walk"):
        s.student_walk=dict(angle=g.ANGLE,foot=e.FOOT,step=e.STAIR,width=e.WIDTH,ports=[],aprons=[])
    # Signed base heights and the same binary32 coordinates as in npz.
    tri=verts.astype("f4").astype(float)[faces]
    strip=np.floor(tri[:,:,1].mean(axis=1)/8.)
    for j in np.unique(strip):
        t=tri[strip==j]
        x,y=t[:,:,:2].transpose(2,0,1)
        s.student_walk["aprons"].append([float(x.min()),float(y.min()),float(x.max()),float(y.max()),
                                         t.tolist()])


def pave(c,s,shape,label):
    xy,faces=triangulate(s,shape.segmentize(1.087))
    z=ground(s,xy)
    x,y=xy.T
    if label=="ridge":
        target=np.interp(y,*zip(*a.RIDGE))
        # At the northern fork the cross slope follows the ring. Hand
        # over gradually so there is no break at the diagonal curb.
        far=np.clip((y-92.)/26.,0.,1.)
        target+=far*np.interp(x,[-432.,-428.,-424.,-420.],[.243,.106,.008,.083])
        target=np.maximum(target,z+.052)
        joint=(y<=7.)|(y>=119.9)
        fixed=joint|((y>=46.)&(y<=58.76))
        target[joint]=z[joint]+a.FALL
        target[fixed&~joint]=a.UP
    else:
        u,v=l.local(x,y)
        alpha=np.clip((u-l.LOW_EAST)/4.136,0.,1.)
        target=l.LOWER-.004+alpha*(z+a.FALL-l.LOWER+.004)
        fixed=(alpha==0.)|(alpha>=1.)
    top=grade(xy,faces,z,target,fixed,.157)
    if np.min(top-z)<.009:raise ValueError(("Paving buried",label,xy[(top-z).argmin()],np.min(top-z)))
    xyz=np.c_[xy,top]
    record(s,xyz,faces)
    p=c.part(a.KEY,label)
    p.add(xyz.tolist(),faces.tolist(),"concrete" if label=="ridge" else "flag_grey")
    # Follow the actual bank beneath each outer edge. The raised road
    # has a retaining wall on the garden side and a short kerb elsewhere.
    pairs=faces[:,[0,1,1,2,2,0]].reshape(-1,2)
    _,indices,counts=np.unique(np.sort(pairs,axis=1),axis=0,return_counts=True,return_index=True)
    feet=np.c_[xy,z-.182]
    for b,d in pairs[indices[counts==1]]:
        p.panel([xyz[b],feet[b],feet[d],xyz[d]],"foundation")
    s.reserve.append(shape.buffer(.75))


def build(c,s):
    c.group(a.KEY,"力行馆 · 棕榈斜路和草坪","road","VR 3-01 · 3-06 · 3-13 · 2-17",
            (-408.6,31.04),confidence="Survey images and interpolated access levels.")
    lane(s,a.NAME,sh.LineString(a.LINE),a.ROAD)
    pave(c,s,a.road(),"ridge")
    # Only open the width of a continuous entrance on the east. The
    # dark terrace is lower than the flower beds and their buttresses.
    shape=sh.Polygon([l.world(u,v) for u,v in (
        (l.LOW_EAST-.012,l.LOW_Y),(30.05,l.LOW_Y),(31.1,l.LOW_Y-.206),
        (32.873,l.LOW_Y-.965),(34.826,l.LOW_Y-1.217),
        (34.826,-14.876),(32.263,-15.571),(30.166,-16.329),
        (l.LOW_EAST-.012,l.Y0-9*l.DY))])
    pave(c,s,shape,"across")
    lane(s,"力行馆东路口",sh.LineString([l.world(l.LOW_EAST,-18.03),l.world(35.77,-18.03)]),3.064)
    import palm_street
    palm_street.build(c,s)
    cameras(c)


def cameras(c):
    for key,title,eye,to,f in (
        ("Line","站房前北望",(-389.634,-25.6,3.868),(-380.491,55.173,5.008),22.42),
        ("Island","草坪南端",(-389.25,-9.3,4.131),(-404.753,8.1,4.033),20.51),
        ("South","从台地看原八食堂",(-411.67,56.62,5.181),(-412.19,6.17,3.546),18.38),
        ("East","东侧台阶接环道",(-402.22,50.231,3.741),(-386.97,50.151,3.23),22.25),
        ("West","登西阶朝九舍",(-414.729,49.974,3.742),(-433.717,50.416,6.37),21.117),
        ("Curb","减速带向南",(-426.747,27.529,5.633),(-424.12,13.887,4.387),23.5),
        ("High","靠十舍的上坡",(-425.746,79.81,5.666),(-426.716,52.025,5.721),22.97),
        ("Gain","十一舍背后上坡",(-425.72,119.31,5.334),(-426.414,98.477,5.83),21.522),
        ("Turn","西阶顶端",(-425.799,50.223,5.872),(-416.142,50.735,2.998),17.322),
        ("Sky","两侧高差",(-395.,-33.322,60.002),(-405.67,27.832,2.17),26.74),
        ("View","力行馆前场",(-381.883,79.071,38.183),(-412.621,33.524,2.648),25.38)):
        c.camera("Palm"+key,"力行馆草坪 · "+title,eye,to,f)
