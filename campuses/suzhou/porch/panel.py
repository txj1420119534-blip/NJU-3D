"""Original, removable book panel. No protected mark, lettering or date."""
import numpy as np
import shapely as sh


def enamel(p,mat,outline,back,front):
    poly=sh.orient_polygons(sh.Polygon(outline))
    shape=list(poly.exterior.coords)[:-1]
    n=len(shape)
    ids={q:i for i,q in enumerate(shape)}
    if not poly.is_valid or len(ids)!=n or front<=back:
        raise ValueError('invalid panel')
    start=p.verts((x,57.+y,z) for x in (back,front) for y,z in shape)
    faces=[]
    for tri in sh.get_parts(sh.constrained_delaunay_triangles(poly)):
        a,b,c=[ids[q] for q in list(sh.orient_polygons(tri).exterior.coords)[:-1]]
        faces.extend([(a,c,b),(n+a,n+b,n+c)])
    if len(faces)!=2*(n-2):raise ValueError('open face')
    faces.extend((i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n))
    p.index(start,faces,mat)


def contour(w,lo,hi,scallop):
    # Envelope and white field inferred from the frontal pond view.
    def side(r):
        return [(w*r*(1-(1-u)**1.55),lo+(hi-lo)*.424*(.55*u+.45*u*u))
                for u in np.arange(1,13)/12]
    top=[(w*a,hi-scallop*np.sin(np.pi*a)**2) for a in np.arange(12,-13,-1)/12]
    return [(0.,lo)]+side(1)+top+side(-1)[::-1]


def replace(p,read):
    v,f,m,t=read
    if (len(v)!=2256 or len(f)!=3260 or f[-94:].min()!=2180 or f[:-94].max()!=2179
            or not np.allclose(v[-76:].min(0),[16.77184,56.598766,.098],atol=1.e-5)):
        raise ValueError('check original plate')
    p.verts(v[:-76])
    p.faces.extend(f[:-94].ravel())
    p.mat.extend(m[:-94])
    w=float(v[-76:,1].max())-57.
    h=float(v[-76:,2].max())
    enamel(p,'lilac',contour(w,.098,h,.036),16.77184,16.889)
    enamel(p,'white',contour(w-.022,.128,h-.025,.036),16.884,16.912)
    enamel(p,'lilac',contour(w*.635,.293,.816,0.),16.908,16.929)
    # Two leaves, lower cover, and the folds of a roof above the book.
    for side in (-1,1):
        def shape(colour,corners,a,b):
            enamel(p,colour,[(side*x,z) for x,z in corners],a,b)
        shape('white',[(.007,.462),(.061,.488),(.163,.494),(.163,.68),
                       (.086,.68),(.043,.67),(.007,.64)],16.925,16.947338)
        for j in range(4):
            x=.032+j*.033
            shape('lilac',[(x,.912),(x+.012,.912),(x+.012,.975-j*.011),
                           (x,.979-j*.011)],16.911,16.924)
    def symmetric(half):
        return half+[(-x,z) for x,z in half[-2:0:-1]]
    enamel(p,'pearl',symmetric([(0.,.413),(.093,.445),(.19,.445),(.19,.641),(.173,.641),
                                (.173,.47),(.09,.47),(0.,.443)]),16.925,16.943)
    enamel(p,'lilac',symmetric([(0.,1.044),(.24,.958),(.239,.93),(0.,1.013)]),16.911,16.928)
    return dict(key=p.key,design='Original open book and folded roof. Unofficial.',
                width_m=2*w,bottom_m=.098,top_m=h,centre_y_m=57.,estimated=True)
