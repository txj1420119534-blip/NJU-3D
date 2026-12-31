"""One repeat of the stepped south wall. x along the facade, +y into the room.

The local z origin is the bottom of the clear guard, not a storey datum.
Generate the end corner separately to return the opening along the side wall.
"""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from loggia_fit import PITCH,STEP,WIDE,LOW,VENT,LOUVRE,SILL,DROP,FAN,SCREEN,OFFSET,TOP

HALF=PITCH*.5
FOIL=-.028
BACK=.226
RETURN=1.48
REVEAL=1.795


class Frame:
    def __init__(self,part,x=0.,y=0.,z=0.):
        self.part=part
        self.origin=(x,y,z)

    def box(self,mat,a,b,c,d,h,H):
        x,y,z=self.origin
        self.part.box(mat,x+.5*(a+b),y+.5*(c+d),z+.5*(h+H),b-a,d-c,H-h)


def limits(sign,blind=False):
    """Upper opening and the lower clear area. One jamb is continuous."""
    wide,low=(LOUVRE,VENT) if blind else (WIDE,LOW)
    return OFFSET*sign-wide*.5,OFFSET*sign+wide*.5,-low*.5,low*.5


def wall(frame,sign,right,wrap=False,blind=False):
    B=frame.box
    l,r,a,b=limits(sign,blind)
    top,step,total=(FAN,FAN-SCREEN,FAN+TOP) if blind else (SILL,SILL-DROP,STEP)
    if wrap:r=right
    B('ivory',-HALF,l,FOIL,BACK,0.,top)
    if not wrap:B('ivory',r,right,FOIL,BACK,0.,top)
    if sign>0:
        B('ivory',b,r,FOIL,BACK,0.,step-.048)
        B('pearl',b-.018,r,FOIL-.026,BACK+.025,step-.048,step)
    else:
        B('ivory',l,a,FOIL,BACK,0.,step-.048)
        B('pearl',l,a+.018,FOIL-.026,BACK+.025,step-.048,step)
    B('ivory',-HALF,right,FOIL,BACK,top,total)
    if blind:return
    # The pale perforated box sits between adjacent openings. Individual
    # returns, top and bottom folds and lips throw actual small shadows.
    x=sign*.455
    left=x-1.182
    far=x+1.182
    B('mist',left,far,-.079,FOIL,top+.013,total-.045)
    for pos in (left+.024,far-.024):
        B('pearl',pos-.021,pos+.021,-.165,-.079,top+.013,total-.045)
    for h in (top+.024,total-.064):
        B('alum',left,far,-.162,-.079,h-.013,h+.013)
    for k in range(12):
        h=top+.093+.094*k
        B('alabaster',left+.048,far-.048,-.129,-.079,h,h+.048)
    B('pearl',x-.017,x+.017,-.158,-.126,top+.019,total-.05)


def vent(p):
    frame=Frame(p)
    B=frame.box
    wall(frame,1,HALF,blind=True)
    a,b,u,v=limits(1,True)
    B('slate',a,b,.195,.225,0.,FAN)
    for j in range(26):
        z=.037+j*.112
        x1,x2=(u,v) if z<FAN-SCREEN else (a,b)
        B('alabaster',x1,x2,.064,.185,z,z+.069)
    for t in [u+.037,v-.037,.09]:
        B('alum',t-.019,t+.019,.027,.19,0.,FAN)


def balcony(p,sign,shade,*,origin=(0.,0.,0.),end=None):
    frame=Frame(p,*origin)
    B=frame.box
    wrap=end is not None
    right=end if wrap else HALF
    l,r,a,b=limits(sign)
    wall(frame,sign,right,wrap)
    B('stone',-HALF,right,BACK,REVEAL,-.132,-.053)
    B('pearl',-HALF,right,BACK,REVEAL,-.053,0.)
    B('alabaster',-HALF,right,BACK,REVEAL,SILL+.012,SILL+.259)
    B('mist',-HALF,-HALF+.121,BACK,REVEAL,0.,SILL+.012)
    if wrap:
        # Two narrow windows return around the east corner. Keep the
        # outside edge open and put the corner post inside both reveals.
        B('ivory',right-.227,right,BACK,RETURN,0.,SILL-DROP)
        B('ivory',right-.227,right,BACK,RETURN,SILL,STEP)
        B('jade',right-.278,right-.226,.268,RETURN,SILL-DROP,SILL)
        for y in (.269,.835,RETURN-.04):
            B('iron',right-.328,right-.178,y-.029,y+.029,SILL-DROP,SILL)
        for z in (SILL-DROP+.036,SILL-.036):
            B('steel',right-.339,right-.195,.238,RETURN,z-.031,z+.031)
        B('graphite',b+.046,right-.245,.265,.33,SILL-DROP,SILL)
        for x in (b+.055,right-.287):
            B('steel',x-.027,x+.027,.211,.35,SILL-DROP,SILL)
    else:
        B('mist',right-.129,right,BACK,REVEAL,0.,SILL+.012)
    # Recessed door, side lining and guard. Do not populate bedrooms.
    B('inside',-HALF,right,REVEAL,REVEAL+.073,0.,STEP)
    B('jade',-1.464,1.464,1.713,1.763,.011,2.281)
    for x in (-1.445,-.63,.223,1.445):
        B('anodized',x-.027,x+.027,1.662,1.762,.011,SILL)
    for z in (.052,1.98,SILL-.044):
        B('alloy',-1.453,1.453,1.656,1.761,z-.032,z+.032)
    if shade:
        B('claret',max(l,-1.539),min(r,1.539),.823,.887,1.15,SILL-.011)
        B('graphite',max(l,-1.539),min(r,1.539),.802,.889,1.122,1.15)
    else:
        B('alabaster',-1.639,-.963,1.403,1.653,0.,SILL)
    B('clear',a+.018,b-.018,.041,.069,.064,1.103)
    B('alum',a,b,.022,.086,1.103,1.154)
    B('steel',a,b,.029,.091,.007,.069)
    for t in (a+.018,b-.018):
        B('alloy',t-.017,t+.017,.019,.088,.054,1.122)
    B('pearl',a,b,-.093,.041,-.052,-.007)
