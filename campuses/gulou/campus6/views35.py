"""Reproducible street views, matching the VR35 acceptance layouts."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from portfolio6 import Finder
from avenues import frame,BOULEVARD


def views(src,dest):
    X,_=frame(BOULEVARD)
    q=Finder(src)
    def still(tag,p,t,mm,e=.48,f=2.24):
        def raw(x):return [*X(x[:2]),x[2]]
        q.view(tag,'grid',raw(p),raw(t),mm,f=f,ev=e,temp=.22)
    still('library',(1.165,57.41,-6.33),(25.739,57.41,-3.21),20.8,.21,3.5)
    still('books',(7.754,54.382,-6.425),(28.501,57.714,-3.248),19.32,.31,3.6)
    still('stairs',(12.026,50.115,-6.418),(26.74,56.06,-5.436),24.872,.32,3.9)
    still('vr35',(-1.319,57.722,-6.413),(25.349,48.416,-6.897),18,.456,4.2)
    still('face',(-1.233,58.35,-6.379),(25.345,57.063,-2.431),22.097,.424,3.84)
    still('closer',(4.186,57.443,-6.346),(26.12,57.364,-3.397),28.608,.537,3.15)
    still('letters',(8.16,54.78,-6.253),(26.53,57.127,-1.249),76.6,.225,3.5)
    still('door',(17.92,57.013,-6.201),(24.57,57.31,-5.674),19.35,.611,3.51)
    still('reading',(23.789,57.354,-5.63),(30.874,57.192,-5.517),22.131,.942,2.73)
    q.view('vr57','north',(-.241,-59.733,-.766),(-.072,-9,.178),18.,ev=.254,temp=.21,f=4.56)
    q.write(dest)


if __name__=='__main__':views(*map(Path,sys.argv[1:]))
