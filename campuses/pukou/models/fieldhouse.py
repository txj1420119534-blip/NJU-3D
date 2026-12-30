"""Take the nominal P21 survey block into the metric campus frame.

Only the fieldhouse, training annex, south approach and the registered
poses share this correction. Geometry in the rest of campus is untouched.
Drape and paint after the transform. Keep physical equipment in metres.
"""
from vault import place, SCALE
import banks


class Approach:
    def __init__(self,site):
        self.site=site

    def free(self,x,y,w,d):
        self.site.free(*place(x,y),w*SCALE,d*SCALE)

    def hard(self,x,y,w,d,mat,offset):
        self.site.hard(*place(x,y),w*SCALE,d*SCALE,mat,offset)

    def road(self,name,coords,width,*args,**kwargs):
        ends=[place(*q) for q in coords]
        # Tie two ends into the existing circulation network. Do not
        # rescale the remote junction along the campus perimeter.
        if name=="运动馆西侧":
            ends[0],ends[-1]=(-423.1,111.8),(-408.4,306.11)
            ends[1:3]=[(-422.779,186.692),(-422.282,215.91)]
        if name=="运动馆南通道":
            ends=[(-422.973,163.779),(-410.663,163.628),(-393.961,163.384),
                  (-384.76,163.256),(-380.052,161.971),(-371.937,161.979),ends[-1]]
        if name=="运动馆绿岛西侧":ends[0]=(-386.586,163.421)
        if getattr(self.site.c,"gables",False):
            import lixing
            if name in lixing.LINKS:
                i,x=lixing.LINKS[name]
                ends[i]=lixing.crossing(x)
                kwargs["offset"]=.085
                # The rising west branch is itself kerbed. Open its
                # lip too, across the full width of the back lane.
                if name=="运动馆西侧":
                    from shapely import LineString
                    import palm
                    kwargs["openings"]=LineString(lixing.BACK).buffer(2.64).union(palm.road())
        self.site.road(name,ends,width*SCALE,*args,**kwargs)

    def strip(self,p,a,b,width,mat):
        self.site.strip(p,place(*a),place(*b),width,mat)


def register(c):
    groups={"gym"}
    def here(p,x,y,z):
        u,v,h=place(x,y,z)
        if p.name.startswith(("gym_verge","gym_island","gym_boxwood","gym_palm")):
            h+=banks.drop(v)
        return u,v,h
    for name in groups:
        g=c.groups[name]
        g["xy"]=place(*g["xy"])
    for p,poses in c.parts.values():
        if p.group not in groups:continue
        if poses:
            # The surveyed *locations* change. Mat and net lengths, table
            # widths, and bench heights are independent metric estimates.
            poses[:]=[(*here(p,x,y,z),a,s) for x,y,z,a,s in poses]
        else:
            p.vertices[:]=[here(p,*pt) for pt in p.vertices]
    for j,(k,x,y,w,d,z,h,yaw) in enumerate(c.barriers):
        if k not in groups:continue
        a,b,t=place(x,y,z)
        c.barriers[j]=(k,a,b,w*SCALE,d*SCALE,t+banks.drop(b),h*SCALE,yaw)


def cameras(c):
    for name,cam in c.cameras.items():
        if not name.startswith("Gym"):continue
        for k in ("eye","target"):cam[k]=place(*cam[k])
        if name in ("Gym","GymRoad","GymSquare"):
            u,v,h=cam["eye"]
            cam["eye"]=(u,v,h+banks.drop(v))
        if name=="GymSquare":cam["target"]=(*banks.PAD[:2],banks.TREAD+1.02)
        if cam["ortho"]:cam["ortho"]*=SCALE
