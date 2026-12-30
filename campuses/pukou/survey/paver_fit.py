"""Estimate the two hexagonal grids from repeated joints and colour centres.

The images are not redistributed. The six peak coordinates and the
already digitised rosettes suffice to reconstruct both grid estimates.
"""
from pathlib import Path
import argparse
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import meadow_fit as m
from frame import dump

# Frequency in cycles per pixel. Pixel coordinates refer to DD or NN of
# meadow_fit. Rectangles are x left, y top, width, height after cropping.
# Both lawns show the same sixfold pattern. Only one half-plane is stored.
HIGH={
    "south":((170,247,685,214),[(-.0540,.2161),(-.2096,.0599),(.1549,.1562)]),
    "west":((371,321,510,300),[(-.2480,.0332),(-.0983,.2253),(.1491,.1921)])}
WEST_GRID=((-24,48),(1,26),(-13,26),(-27,26),(14,0),(0,0),(-14,0),(25,-22),(11,-22),(-3,-22))
SOUTH_GRID=((-2,24),(-12,24),(-22,24),(10,0),(0,0),(-10,0),(21,-22),(11,-22),(1,-22),(33,-46),(23,-46),(13,-46))


def peaks(grey,name):
    """Optional check on a locally available grayscale image crop."""
    from scipy.ndimage import gaussian_filter,maximum_filter
    x,y,w,h=HIGH[name][0]
    q=grey[y:y+h,x:x+w].astype(float)
    t=(q-gaussian_filter(q,2.))*np.outer(np.hanning(h),np.hanning(w))
    n=1536
    spectrum=np.abs(np.fft.fft2(t,(n,n),axes=(0,1)))
    peak=maximum_filter(spectrum,size=25,mode="wrap")==spectrum
    iy,ix=np.where(peak&(spectrum>.27*spectrum.max()))
    dx,dy=(ix/n+.5)%1-.5,iy/n
    keep=np.where((dy<.5)&(np.hypot(dx,dy)<.28)&(np.hypot(dx,dy)>.197))[0]
    ids=keep[np.argsort(-spectrum[iy[keep],ix[keep]])[:3]]
    return np.c_[dx[ids],dy[ids]]


def grids():
    v=m.solve()[0]
    data=m.track(v)
    report={}
    for name,nodes,cam,origin,pad,check in [
        ("west",WEST_GRID,m.DD,[-377.,-222.],v[12:],(0,4,8)),
        ("south",SOUTH_GRID,(v[:6],*m.NN[1:]),[-320.,-282.],v[9:12],(1,5,6,9))]:
        (x,y,w,h),freq=HIGH[name]
        centre=np.array([x+w*.5,y+h*.5])
        xyz=m.plane(cam,[centre,centre+(1,0),centre+(0,1)],pad,origin)
        # Row vectors from pixel to ground. A frequency is a covector.
        waves=np.linalg.solve(xyz[1:,:2]-xyz[0,:2],np.array(freq).T)
        spacing=2./np.linalg.norm(waves,axis=0)
        angles=np.degrees(np.arctan2(*waves[::-1]))%60.
        # Fit the placement of the pavers independently of the Fourier
        # estimate. This allows small shear from the fitted oblique plane.
        P=np.c_[nodes,np.ones(len(nodes))]
        obs=np.array(data[name])[:,:2]
        train=np.delete(np.arange(len(nodes)),check)
        b=np.linalg.lstsq(P[train],obs[train],rcond=None)[0]
        held=np.linalg.norm((P@b-obs)[list(check)],axis=1)
        grid=np.linalg.lstsq(P,obs,rcond=None)[0]
        residual=np.linalg.norm(P@grid-obs,axis=1)
        first,second,_=grid
        nominal=np.linalg.norm([first,second,first-second],axis=1)
        # Flag inconsistent recovery above 5% or one complete module.
        if np.max(abs(nominal.mean()/spacing-1.))>.05 or np.max(held)>nominal.min():
            raise ValueError((name,nominal,spacing,held))
        report[name]=dict(from_frequency_m=spacing.round(6).tolist(),
            angle_mod_60_deg=angles.round(3).tolist(),neighbours_m=nominal.round(6).tolist(),
            grid_xy_m=grid.round(6).tolist(),held_ids=check,held_xy_error_m=held.round(4).tolist(),
            all_xy_rms_m=round(float(np.mean(residual**2)**.5),4))
    return report


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    record=grids()
    dump(args.output,record)
    print(record)
