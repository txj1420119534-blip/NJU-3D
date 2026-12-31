"""Corresponding stations of the two directrices of the garden curtain.

An upper anchor is joined to a point farther south along the drip. Metres
in the wing frame, d=-y. Retain the upper window and two end interfaces.
"""
from pathlib import Path
import sys

import numpy as np
from scipy.interpolate import CubicSpline

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import eave_section as original
from revision import require

STATIONS=np.arange(66.,131.,2.)
SOURCE=original.trace()[3:]
require(np.array_equal(-SOURCE[:,0,1],STATIONS),'station grid')

# Corrections to the previous section, (station, dx, dz). End corrections are zero.
TOE=[
    (66,0,0),(74,-.012927,.260774),(78,.096276,.224591),
    (82,.257513,.026738),(86,.352845,-.070648),(90,.456844,-.112802),
    (94,.480699,-.132389),(98,.303652,-.124546),(102,.098957,-.008347),
    (106,-.001415,-.024611),(110,.001652,-.026082),
    (114,-.442508,-.023667),(120,-.386564,.033075),(130,0,0)]
HEAD=[
    (66,0,0),(72,-.290717,.391432),(76,-.680271,-.319834),
    (80,-1.228296,.153498),(84,-1.086822,.241104),(88,-.709384,.112776),
    (90,-.630497,.050549),(94,-.136677,-.006607),(98,.520920,-.071311),
    (102,.294889,-.276056),(106,-.245110,-.152293),(110,.198367,-.016101),
    (114,.368571,.026194),(120,.044547,.000135),(130,0,0)]
# Return to the clerestory, stations 68 through 108. The sill at the link
# opening and both exterior bays remain on the original mounting system.
UPPER=np.array([
    (-0.026356,0.014073),(-0.091823,0.028215),(-0.202997,0.02606),
    (-0.362432,0.018249),(-0.563753,0.011046),(-0.784637,0.007655),
    (-0.936292,0.009424),(-0.978736,0.016414),(-0.950949,0.027104),
    (-0.867549,0.037213),(-0.774655,0.041515),(-0.644493,0.028549),
    (-0.555841,-0.020104),(-0.433752,-0.02634),(-0.305801,-0.005762),
    (-0.190735,0.051234),(-0.0995,0.105707),(-0.012976,0.001225),
    (0.058129,-0.113943),(0.072718,-0.14422),(0.056766,-0.130937),
])
# High edge first, low edge second. Bay numbers start at zero. Indices
# 6 to 12 have direct observations of inclined sockets in the F views.
PAIRS=np.array([
    (66,66),(70,75),(74,84),(77,90),(80,94),(82,98),
    (85.265306,102.241695),(88.670560,106.088210),(90.498836,110.366610),
    (93.707904,112.605671),(97.012593,114.529827),(102.484463,116.499274),
    (106.356910,118.248801),(110,120),(114,122),(118,124),(122,126),
    (126,128),(130,130)])
BAYS=np.arange(len(PAIRS),dtype=float)


def corrected(toe=TOE,head=HEAD):
    e=SOURCE.copy()
    for j,tab in enumerate((toe,head)):
        k,x,z=np.array(tab).T
        w=CubicSpline(k,np.eye(len(k)),bc_type='natural')(STATIONS)
        e[:,j,::2]+=w@np.c_[x,z]
    e[[0,-1]]=SOURCE[[0,-1]]
    e[1:22,2,::2]+=UPPER
    require((e[:,1,2]-e[:,0,2]>.061).all() and
            (e[:,2,2]-e[:,1,2]>.21).all() and (e[:,1,0]-e[:,0,0]>.46).all() and
            (e[:,1,0]-e[:,2,0]>.077).all() and (e[:,2,2]>=13.343).all(),
            'fold gaps')
    return e


SECTIONS=corrected()


def section(d,h):
    if d<=66 or d>=110 and d%2!=0:return original.section(d,h)
    require(66<=d<=130 and d%2==0,'fixed bay')
    return [tuple(p) for p in SECTIONS[int((d-66)/2)]]


def ruling(s,E=SECTIONS,pairs=PAIRS):
    """Each end interpolates on its actual rebated polyline."""
    def on(j,t):
        v=np.clip((t-66.)*.5,0.,32.)
        i=np.minimum(31,v.astype(int))
        return E[i,j]+(v-i)[...,None]*(E[i+1,j]-E[i,j])
    return on(1,np.interp(s,BAYS,pairs[:,0])),on(0,np.interp(s,BAYS,pairs[:,1]))


def slices():
    """Insert each change of slope at both edges. Do not chord over a joint."""
    values=[BAYS]
    for p in PAIRS.T:
        require((np.diff(p)>0.).all(),'out-of-order anchors')
        values.append(np.interp(STATIONS,p,BAYS))
    s=np.unique(np.round(np.concatenate(values),12))
    high,low=ruling(s)
    for j,edge in enumerate((low,high)):
        miss=np.linalg.norm(edge[:,None]-SECTIONS[None,:,j],axis=2)
        require(miss.min(0).max()<1.e-7,'missed joint')
    return s,high,low
