"""East reveal centres across six rows of Zhi B, 1920 x 1080."""
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from geometry import read_model,GRID,mapxy,rotate
from check import apply
from forumfit import project
from zhi_frame import VIEWS,ROLLS,CENTER,RED

INK=[
 [[(754,494),(788,506),(832,523),(889,545)],[(755,540),(791,560),(839,585)],
  [None,(756,591),(795,619),(847,656)],[(723,621),(757,649),(800,687)],
  [(696,644),(723,675),(759,715),(806,767)],[(693,700),(723,740),(762,788)]],
 [[(795,521),(860,542),(938,567),(1034,599)],[(813,578),(882,605),(968,638)],
  [(770,610),(832,638),(907,673),(1000,716)],[(787,667),(854,704),(936,748)],
  [(745,695),(805,732),(878,777),(968,832)],[(761,758),None,(905,857)]]]


def red_fit():
    from zhi_frame import origin,W,H,TOP
    x,y=origin('b')
    def errors(p,j,sel):
        d,t,h,f,r,cor=p
        nodes=[]
        q=[]
        for i,row in enumerate(INK[j]):
            if i not in sel:continue
            for k,m in enumerate(row):
                if m is None:continue
                q.append(m)
                nodes.append((x+W+cor,y+t+(k+r*(i%2))*d,TOP-h-i*f))
        return project(VIEWS[j][3],nodes,roll=ROLLS[j])-q
    prior=[6.236,1.517,5.065,H,.5,-.075]
    def err(p):
        return np.r_[errors(p,1,range(4)).ravel()/1.42,(p-prior)/[.49,.86,.46,.095,.046,.119]]
    v=least_squares(err,prior).x
    return v,errors(v,0,range(6)),errors(v,1,range(4)),errors(v,1,[4,5])


def run(model):
    p,*checks=red_fit()
    assert np.allclose(RED,p,atol=.00001,rtol=0.)
    data,read=read_model(model)
    red=[m[0] for m in data['materials']].index('scarlet')
    origin=mapxy(*CENTER)
    def centres(key):
        part=next(item for item in data['parts'] if item['key']==key)
        v,f,m,t=read(part)
        q=apply(v,t[0])
        faces=f[m==red]
        assert faces.shape==(6*21,4)
        xyz=q[faces.reshape(21,24)].mean(axis=1)
        loc=np.array([[*rotate(x-origin[0],y-origin[1],-GRID),z] for x,y,z in xyz])
        rows=[]
        for h in sorted(set(np.round(loc[:,2],3)),reverse=True):
            row=loc[np.abs(loc[:,2]-h)<.001]
            rows.append(row[np.argsort(row[:,1])])
        assert list(map(len,rows))==[4,3]*3
        return rows
    towers={c:centres('dorm_22_'+c) for c in 'abc'}
    def measure(j,sel):
        qs=[]
        marks=[]
        for i in sel:
            for pt,m in zip(towers['b'][i],INK[j][i],strict=True):
                if m is not None:
                    qs.append(pt)
                    marks.append(m)
        errors=project(VIEWS[j][-1],qs,roll=ROLLS[j])-marks
        d=np.linalg.norm(errors,axis=1)
        return errors,dict(count=len(d),rms_px=float(np.sqrt(np.mean(d*d))),max_px=float(d.max()))
    results={}
    for (name,j,choice),test in zip([('F30',0,range(6)),('F31',1,range(4)),
                                         ('F31_other',1,[4,5])],checks,strict=True):
        v,results[name]=measure(j,choice)
        assert np.max(np.abs(v-test))<.002
    return results
