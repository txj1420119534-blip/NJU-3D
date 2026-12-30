"""Right side of A16 (546 by 563). East wing frame, metres.

Single oblique shot with near-vertical sight plane and strong lens shift.
The two plan scales set an approximate positional prior. Fitting a facade
alone cannot resolve its location among identical courtyards, or its depth.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from photogates import assess,command,summarise
from forumfit import project
from sections import register,SCALE
from bamboo_frame import GATES,POSE,HEIGHT,SPAN,SIDE,RETURN
from bamboo import X,C,NEAR,EXTENT,OFFSET,BED,WIDTH,SEAT
from poolfit import ground

START=np.array([-47.04,-67.21,1.651,0.,0.,258.,266.,465.,23.938,12.671,7.56,-31.25])
SIGMA=np.array([1.06,.53,.16,.77,.097,39.,13.,6.,.42,.53,.615,.57])
MULLS=(154.7,180.,206.,231.78,257.68,283.5,309.,334.98,359.85)
WING='bamboo_wing'
SCREEN='bamboo_screen'


def marks(p):
    h,w,b,L=p[8:]
    pts=[('south',WING,(X,C-w/2,h),[377.5,42.8],[1.78,1.6]),
         ('north',WING,(X,C+w/2,h),[137.25,43.6],[1.78,1.6]),
         ('soffit',WING,(X,C-w/2,5.074),[377.5,401],[2.,1.5])]
    for i,u in enumerate(MULLS):
        pts.append((f'bay_{i}',SCREEN,(X,C+(4-i)*(w-1.812)/8,h-.148),[u,45.4],[1.29,2.27]))
    pts.extend([('north_end',WING,(L,C+b,23.94),[136.8,102],[3.73,3.38]),
                ('south_end',WING,(L,C-b,23.94),[380.67,101.1],[3.03,3.12]),
                ('south_base',WING,(L,C-b,9.283),[380.24,341.88],[3.3,3.1])])
    lines=[([(407.,33.),(395.,63.)],-b,23.94),([(455.,281.),(535.,209.)],-b,9.283),
           ([(67.,259.),(8.,210.)],b,9.283),([(108.,29.),(126.,82.)],b,23.94)]
    return pts,lines


def residual(p,prior):
    pts,lines=marks(p)
    r=[(p-prior)/SIGMA]
    for key,part,q,uv,w in pts:
        r.append((project(p[:8],[q],trial=True)[0]-uv)/w)
    for uv,d,z in lines:
        a,b=project(p[:8],[(-43.21,C+d,z),(-31.28,C+d,z)],trial=True)
        x,y=(b-a)/np.linalg.norm(b-a)
        r.append((np.array(uv)-a)@np.array([-y,x])/4.1)
    return np.concatenate(r)


def solve(prior=START):
    r=least_squares(residual,prior,args=(prior,))
    assert r.success
    return r.x


def sensitivity(p):
    out=[]
    for i,r in ((2,.14),(5,24),(11,.49)):
        for sign in (-1,1):
            prior=START.copy()
            prior[i]+=sign*r
            alt=solve(prior)
            out.append(dict(parameter=('eye_height' if i==2 else 'focal_px' if i==5 else 'return_x'),
                            prior_delta=sign*r,delta=(alt-p).round(4).tolist()))
    return out


def run(model,out=None,tool=None,spp=5):
    p=solve()
    assert np.allclose(p,[*POSE,HEIGHT,SPAN,SIDE,RETURN],rtol=0,atol=.00001)
    controls,_=marks(p)
    extra=[('north_soffit',WING,(X,C+SPAN/2,5.074),[137.,401.])]
    for i,uv in enumerate(([284,112],[284,132],[284,189],[284,209])):
        z=(20.15,16.15)[i//2]-1.052*(i%2)
        extra.append((f'sash_{i}',SCREEN,(X+.058,C-WIDTH,z),uv))
    # Ground vegetation overlaps the gravel edging. These are adjustment
    # checks, not clean held-out points. Keep the independent counts separate.
    extra.extend([('bed_left','bamboo_bed',(NEAR,C+OFFSET+EXTENT,BED),[10.,554.]),
                  ('bed_right','bamboo_bed',(NEAR,C+OFFSET-EXTENT,BED),[515.,554.])])
    views=assess(model,GATES,p[:8],[controls],[extra],None,pad=.119,
                 out=out,tool=tool,spp=spp)
    rows=views['A16R']['rows']
    for row in rows:
        assert row['snap_m']<.084,row
    # Reading the side wall at the back of the apparent court opening.
    cal=register()
    plans=[]
    for name,origin,scale,box in [('E1',(210,387),.385,[(90.76,544.51),(121.74,583.1)]),
                                  ('E2',cal['origin_E2'],SCALE,[(82.4,505.3),(113.7,548.)])]:
        xy=(np.array(box)-origin)*[scale,-scale]
        plans.append(dict(sheet=name,uv=box,xy=xy.round(3).tolist(),
                          depth_width_m=np.abs(xy[1]-xy[0]).round(3).tolist()))
    bed=ground(POSE,[r[-1] for r in extra[-2:]],BED)
    return dict(views=views,plans=plans,register_check_m=cal['test_rms_m'],
                pier_and_glass=summarise(rows[:12]),sides=summarise(rows[12:15]),
                openings=summarise(rows[15:20]),bed=summarise(rows[20:]),
                projected_bed=bed.round(3).tolist(),nominal_lane_m=[SEAT-EXTENT-OFFSET,SEAT-EXTENT+OFFSET],
                line_offsets_px=np.round(residual(p,START)[-8:]*4.1,3).tolist(),
                sensitivity=sensitivity(p))


if __name__=='__main__':command(run)
