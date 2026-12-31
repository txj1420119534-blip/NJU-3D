"""White mast on the hill west of the Xishan courtyard, exterior only.

Avenue-aligned local metres. The centre and upper levels use 2-17 back
and 3-13 front, the relative base level uses 3-11 left. Additional images
are independent checks of image scale. No assumptions about operation.
"""
import yun

KEY="bambooPole"
X,Y=-519.287,156.979
TIP,UPPER,LOWER,BAND=58.131,50.887,45.784,37.473
FOOT=12.87
HALF=1.162
# View index, cube face, source crop left/top/width/height, scale,
# then pixel centres and the two apparent ring diameters. The last
# visible panel tier provides a less precise mark than either ring.
SHEETS={
    "poleNorth":(2,"back",1974,5318,667,1003,1.05,[[355,148], [355,257], [354,334], [353,460]], [42,54]),
    "poleSouth":(1,"front",2880,4496,581,1071,0.99,[[319,142], [319,270], [319,360], [316,506]], [42,58]),
    "poleSummer":(0,"left",5310,5321,631,1210,0.9,[[291,144], [291,263], [290,354], [288,507]], [48,64]),
    "poleOblique":(3,"front",7076,4397,735,783,0.99,[[316,204], [316,264], [316,308], [314,378]], [23,29]),
    "poleWide":(4,"front",5959,3751,777,1125,0.8,[[256,200], [257,285], [254,343], [251,435]], [24,31]),
    "poleAway":(5,"right",0,2673,663,1830,0.78,[[64,267], [65,418], [67,524], [69,699]], [73,94]),
    "poleDetail":(6,"left",3478,2763,1014,1667,0.65,[[310,26], [310,360], [310,588], [304,973]], [110,142]),
    "poleFoot":(6,"left",3164,4840,1294,2128,0.51,[[397,586]], []),
}
# Temporary closer registration for the pole alone. Do not change
# the campus cameras, which also serve the court, street and hospital.
SHIFT=(-5.048,.528067,-.804289)


def station(i,local=False):
    pose=yun.corrected(i,yun.stations()[i])
    if local and i==6:
        return (*[a+b for a,b in zip(pose,SHIFT)],*pose[3:])
    return pose


def windows():
    data={}
    for name,(i,side,x,y,w,h,s,_,_) in SHEETS.items():
        uid,_,n,*_=yun.VIEWS[i]
        a,b,c,d,e=(round(s*k) for k in (n,x,y,x+w,y+h))
        if not (0<=b<d<=a and 0<=c<e<=a):raise ValueError((name,d,e))
        for suffix in (("","Local") if i==6 else ("",)):
            data[name+suffix]=(uid,side[0],station(i,bool(suffix)),a,b,c,d-b,e-c)
    return data

# Horizontal diameters of the two open rings.
DIAMETERS=(2.521,3.273)


def grade(site):
    """Leave the driveway, annexes and the west ring road unchanged."""
    import numpy as np
    x,y,z=site.xx,site.yy,site.zz
    # At 8 m the last unmodified grid line west of the annex is x=-512.
    # At 4 m the extra line at -508 permits a less abrupt transition.
    end=-508. if site.step==4 else -512.
    mask=(x>=-564.)&(x<end)&(y>136.)&(y<198.)
    u=x[mask]-X
    v=y[mask]-Y
    def into(coord,width,flat):
        t=np.clip((np.abs(coord)-flat)/(width-flat),0.,1.)
        return 1.-t*t*(3.-2.*t)
    east=np.clip((end-X-u)/(end-X-1.34),0.,1.)
    weight=np.where(u>0,east,into(u,42.,1.8))*into(v,np.where(v>0,40.,20.6),4.1)
    z[mask]+=weight*np.maximum(0.,12.414-z[mask])


def within(x,y):
    return (x-X)**2+(y-Y)**2<6.45**2
