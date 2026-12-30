"""Exercise material sharing across each packed-key boundary without WebGL."""
from io import BytesIO
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pack import draw_data


def test(materials,count):
    v=np.zeros((count,3),dtype='<f4')
    ids=[0,1,count-1]
    v[ids]=[[1.,0.,0.],[0.,1.,0.],[0.,0.,1.]]
    # The same triangle is repeated on a different material at its three
    # vertices. The last triangle must belong to the transparent draw.
    t=np.tile(np.array(ids,dtype='<u4'),(3,1))
    m=np.array([0,1,materials-1],dtype='<u2')
    pal=np.zeros((materials,4),dtype='u1')
    pal[m]=[[7,241,17,4],[22,0,23,1],[203,135,98,8]]
    raw=BytesIO()
    p=draw_data(raw,dict(key='test',group='05_housing'),v,t,m,
                np.array([[0.,0.,0.,0.,1.]]),pal,indicator={'spans':[['1',1,2]]})
    assert p['n']==9 and p['indicator']['spans']==[['1',3,6]]
    assert [row[1][0] for row in p['slices']]==[6,3]
    a=np.frombuffer(raw.getbuffer(),dtype='<f4',count=36).reshape(9,4)
    faces=np.frombuffer(raw.getbuffer(),dtype='<u2',count=9,offset=9*16).reshape(3,3)
    assert np.array_equal(a[faces,:3],v[t])
    c=a.view('u1')[:,12:]
    assert np.array_equal(c[faces],np.repeat(pal[m,None,:],3,axis=1))
    return True


if __name__=='__main__':
    for n in (251,255,256,257,511,512,513,65536):
        assert test(n,65536)
        assert test(n,65537)
        print(n,'ok')
