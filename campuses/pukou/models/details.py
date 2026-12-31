"""Architectural details. Typeset placenames use generic Noto CJK glyphs."""
from functools import lru_cache
from math import cos,sin,pi,tau,atan2,hypot
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageFont, ImageDraw
from shapely.geometry import Polygon
from shapely import make_valid


def separate_counters(poly):
    """Avoid extruding a point contact into a shared vertical edge.

    OpenCV can return a perfectly valid polygon with a hole touching its
    shell or a preceding hole. Shift just that vertex a fraction of one
    source pixel along the bisector into the hole. Preserve the footprint
    of the outer stroke, the vertex count and all separate counters.
    """
    if not poly.interiors:return poly
    seen=set(poly.exterior.coords)
    holes=[]
    touched=False
    for ring in poly.interiors:
        pts=list(ring.coords)[:-1]
        for i,p in enumerate(pts):
            if p not in seen:continue
            d=np.array([pts[i-1],pts[(i+1)%len(pts)]])-p
            offset=(d/np.linalg.norm(d,axis=1)[:,None]).sum(axis=0)
            step=.65/(156.*np.linalg.norm(offset))
            pts[i]=tuple(p+step*offset)
            touched=True
        holes.append(pts)
        seen.update(pts)
    if not touched:return poly
    q=Polygon(poly.exterior,holes)
    if not q.is_valid or q.area<=poly.area:
        raise ValueError("Check the point contact in this glyph")
    return q


@lru_cache(maxsize=128)
def glyph(char,serif):
    fontfile="NotoSerifCJK-Bold.ttc" if serif else "NotoSansCJK-Bold.ttc"
    font=ImageFont.truetype("/usr/share/fonts/opentype/noto/"+fontfile,156,index=2)
    im=Image.new("L",(210,230),0)
    d=ImageDraw.Draw(im);d.text((105,110),char,anchor="mm",font=font,fill=255)
    contours,info=cv2.findContours((np.array(im)>127).astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE)
    if info is None:return []
    def outline(c):
        return [((int(u)-105)/156,(116-int(v))/156) for [[u,v]] in cv2.approxPolyDP(c,1.35,True)]
    shapes=[]
    for i,c in enumerate(contours):
        outer=outline(c)
        if info[0][i][3]>=0 or len(outer)<3:continue
        holes=[outline(cc) for j,cc in enumerate(contours) if info[0][j][3]==i and len(outline(cc))>=3]
        g=Polygon(outer,holes)
        if not g.is_valid:g=make_valid(g)
        shapes.extend(separate_counters(s) for s in getattr(g,"geoms",[g])
                      if s.geom_type=="Polygon" and s.area>.0004)
    return shapes


def sign(p,text,x,y,z,size,mat,yaw=0,spacing=1.3,vertical=False,serif=False,thick=.04):
    from forms import Part
    with p.at(x,y,z,yaw):
        for j,ch in enumerate(text):
            d=(j-(len(text)-1)/2)*size*spacing
            m=Part("letter","type",0)
            for outline in glyph(ch,serif):
                m.prism(outline,0,thick/size,mat)
            if m.faces:
                p.add([(u*size+(0 if vertical else d),-w*size,v*size-(d if vertical else 0))
                       for u,v,w in m.vertices],m.faces,mat)


def stairs(p,x,y,z,w,n,tread=.36,rise=.15,mat="stair",yaw=0,base=None,curbs=True):
    """y locates the bottom riser. Ascend along local +Y."""
    with p.at(x,y,z,yaw):
        floor=-.1 if base is None else base-z
        for k in range(n):
            p.block(-w/2,w/2,k*tread,(k+1)*tread,floor,rise*(k+1),mat)
            if p.detail < 2:
                p.box(0,k*tread-.014,rise*(k+1)-.018,w+.014,.045,.032,"stone")
        if curbs:
            for side in [-1,1]:
                xx=side*(w/2+.14)
                for k in range(n):
                    p.block(xx-.14,xx+.14,k*tread,(k+1)*tread,floor,rise*(k+1)+.1,"stone")
                p.tube((xx,0,.16),(xx,n*tread,n*rise+.16),.18,'granite',4)


def handrail(p,a,b,z,height=1.08,post=2.0,mat="rail"):
    dx,dy=b[0]-a[0],b[1]-a[1]
    n=max(1,round(hypot(dx,dy)/post))
    for j in range(n+1):p.cyl(a[0]+dx*j/n,a[1]+dy*j/n,z,.038,height,mat,6)
    for h in [height,.64*height,.27*height]:
        p.tube((a[0],a[1],z+h),(b[0],b[1],z+h),.041 if h==height else .02,mat,6)


def canopy(p,x,y,z,w,d,mat="frost",n=5):
    p.box(x,y,z,w,d,.078,mat)
    for j in range(n+1):
        u=x+w*(j/n-.5)
        p.box(u,y,z-.095,.1,d+.07,.17,"rail")
        if j%2==0:p.tube((u,y-d*.43,z+.05),(u,y+d*.48,z+1.08),.021,"chrome",6)
    for s in [-1,1]:p.box(x,y+s*d/2,z,w+.15,.09,.14,"metal")


def gridded(p,x,y,z,w,h,rows,cols,mat="clad",line="slate",size=.018):
    """Split regularly spaced exterior stone joints; panel faces south."""
    p.box(x,y+.07,z,w,.14,h,mat)
    for i in range(1,rows):
        p.wall(x,y-.012,z+h*(i/rows-.5),w,size*(1.4 if i%3==0 else 1),line)
    for i in range(1,cols):
        p.wall(x+w*(i/cols-.5),y-.013,z,size,h,line)


def glass_wall(p,x,y,z,w,h,rows,cols,mat="glass",frame="rail",door=False):
    """Structural glazing with a navigable central entry."""
    for j in range(rows):
        for i in range(cols):
            u=x+(i+.5-cols/2)*w/cols
            if door and j==0 and abs(i+.5-cols/2)<1: continue
            p.box(u,y,z+(j+.5)*h/rows,w/cols-.02,.035,h/rows-.035,mat if j<rows-1 else "green_glass")
    for i in range(cols+1):
        u=x+(i-cols/2)*w/cols
        bottom=h/rows if door and abs(i-cols/2)<.7 else 0
        if h>bottom:p.box(u,y-.038,z+(h+bottom)/2,.065,.12,h-bottom,frame)
    for j in range(rows+1):
        if j==0 and door: continue
        p.box(x,y-.055,z+j*h/rows,w+.05,.15,.094 if j else .12,frame)
