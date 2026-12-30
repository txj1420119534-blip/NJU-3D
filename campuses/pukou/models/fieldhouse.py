"""Take the nominal P21 survey block into the metric campus frame.

Only the fieldhouse, training annex, south approach and the registered
poses share this correction. Geometry in the rest of campus is untouched.
Drape and paint after the transform. Keep physical equipment in metres.
"""
from vault import place, SCALE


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
        if name=="器材区南步道":ends[-1]=(-402.,102.)
        if name=="运动馆西侧":ends[0],ends[-1]=(-423.1,111.8),(-408.4,306.11)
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
    groups={"gym","sportAnnex"}
    for name in groups:
        g=c.groups[name]
        g["xy"]=place(*g["xy"])
    for p,poses in c.parts.values():
        if p.group not in groups:continue
        if poses:
            # The surveyed *locations* change. Mat and net lengths, table
            # widths, and bench heights are independent metric estimates.
            poses[:]=[(*place(x,y,z),a,s) for x,y,z,a,s in poses]
        else:
            p.vertices[:]=[place(*pt) for pt in p.vertices]
    for j,(k,x,y,w,d,z,h,yaw) in enumerate(c.barriers):
        if k not in groups:continue
        a,b,t=place(x,y,z)
        c.barriers[j]=(k,a,b,w*SCALE,d*SCALE,t,h*SCALE,yaw)


def cameras(c):
    for name,cam in c.cameras.items():
        if not name.startswith("Gym"):continue
        for k in ("eye","target"):cam[k]=place(*cam[k])
        if cam["ortho"]:cam["ortho"]*=SCALE
