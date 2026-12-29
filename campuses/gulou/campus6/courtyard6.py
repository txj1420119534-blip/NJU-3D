"""A separate, grounded garden layer for the Rabe 360° study.

The door centre and the end of the carpet are measured on building 156229064
in the released model. Directional evidence comes from the four horizon faces
and the nadir of scene_gl-1-08, vr.nju.edu.cn/static/krpano/gulou.xml.
Paving module, perimeter, annex, planting and displays are interpretations.
No pixels or exhibit contents are transferred from the tour.
"""
import argparse,sys,math,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from summer6 import Wardrobe,BASIS,Stage,Mesh,digest
from summerforms6 import unit,UP
from summerneedles6 import basis

LEFT,RIGHT=102.30,126.78
BACK,FRONT=-758.,-739.69
AXIS=115.815
# Slabs follow a continuous, piecewise planar crossing. All side lengths in m.
X=np.array([LEFT,104.73,107.35,110.,112.,114.,RIGHT])
Y=np.array([BACK,-756.37,-754.,-749.,FRONT])
CROSS=(.205,.122,.065,.035,.018,0.,0.)
RISE=(.048,.041,.016,.0,.0)
BASE=-11.5998
def z(x,y):
    return BASE+np.interp(x,X,CROSS)+np.interp(y,Y,RISE)


def clip(p,i,v,d):
    result=[]
    for a,b in zip(p,p[1:]+p[:1]):
        u,w=d*(a[i]-v),d*(b[i]-v)
        if u>=0:result.append(a)
        if (u<0)!=(w<0):result.append(a+(b-a)*(u/(u-w)))
    return result


def segments(a,b,levels):
    # Skip sub-millimetre slivers created by roundoff at shared knots.
    breaks=[a]+[float(i) for i in levels if a+.00005<i<b-.00005]+[b]
    return zip(breaks,breaks[1:])


def groundcheck(scene):
    # Find every corner of a ground facet clipped by each grade cell. The
    # signed separation is linear within each resulting polygon, so its
    # smallest value occurs on a vertex, including road and kerb boundaries.
    samples=[]
    for j in (240,241,3527,9703,9718):
        v,t,_=scene.geo[scene.ids[j]]
        tr=scene.instances[j]
        q=((v@tr[:,:3].T+tr[:,3])@BASIS.T)[t]
        lo=q.min(1)
        hi=q.max(1)
        k=((lo[:,0]<=RIGHT)&(hi[:,0]>=LEFT)&(lo[:,1]<=FRONT)&(hi[:,1]>=BACK)
           &(lo[:,2]<-10.4)&(hi[:,2]>-13.5))
        for t in q[k]:
            for a,b in zip(X,X[1:]):
                p=clip(clip(list(t),0,a,1),0,b,-1)
                if not p:continue
                for u,v in zip(Y,Y[1:]):
                    samples.extend(clip(clip(p,1,u,1),1,v,-1))
    x,y,h=np.array(samples).T
    gap=z(x,y)-h
    i=gap.argmin()
    tr=scene.instances[25]
    v,t,m=scene.geo[scene.ids[25]]
    verts=(v@tr[:,:3].T+tr[:,3])@BASIS.T
    carpet=verts[t[np.array([scene.palette[n]['label'].endswith('signal') for n in m])]]
    end=carpet[carpet[:,:,1].min(1)<-743.6].reshape(-1,3)
    area=np.array([end.min(0),end.max(0)])
    top=end[end[:,2]>np.median(end[:,2])]
    under=float(np.min(top[:,2]-z(top[:,0],top[:,1])))
    print('Limiting ground',samples[i],gap[i],'carpet',area.round(5).tolist(),'top margin',under)
    if gap[i]<.007 or under<.004 or abs(np.mean(area[:,0])-AXIS)>.025:
        raise ValueError('Relief conflicts with ground or carpet')
    return dict(corners=len(samples),ground_margin=float(gap[i]),carpet_margin=under,
                carpet=area.tolist(),limit=samples[i].tolist())


BOX=np.array([[0,2,1],[0,3,2],[4,5,6],[4,6,7],
              [0,1,5],[0,5,4],[1,2,6],[1,6,5],
              [2,3,7],[2,7,6],[3,0,4],[3,4,7]])
CORNERS=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],
                  [-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])


def box(g,x,y,h,w,d,r,c,angle=0.,grade=False):
    pts=CORNERS*[w*.5,d*.5,r*.5]
    if angle:
        a,b=math.cos(angle),math.sin(angle)
        pts[:,:2]=pts[:,:2]@np.array([[a,b],[-b,a]])
    pts+=[x,y,h]
    if grade:pts[:,2]+=z(pts[:,0],pts[:,1])
    g.add(pts,BOX,c)


def paving(data,rng):
    g=Mesh(data,'courtyard_limestone_stretcher_bond')
    shades=['72726d/9','706d69/9','79776e/9','706d66/9','78756f/9','787971/9','6b6c69/9','777775/9']
    for x0,x1 in zip(X,X[1:]):
        for y0,y1 in zip(Y,Y[1:]):
            box(g,(x1+x0)*.5,(y1+y0)*.5,-.083,x1-x0,y1-y0,.143,'4a4642/9',grade=True)
    # Four units per two rows. Stagger end joints by half a block.
    width=.721
    depth=(FRONT-BACK)/51.
    for j in range(51):
        y0=BACK+j*depth+.0028
        y1=BACK+(j+1)*depth-.0028
        for x in np.arange(LEFT-(j%2)*width*.5,RIGHT,width):
            x0=max(x,LEFT)+.00275
            x1=min(x+width,RIGHT)-.00275
            if x1-x0<.025:continue
            shade=str(rng.choice(shades))
            he=rng.uniform(-.0014,.0014)
            for l,r in segments(x0,x1,X):
                for a,b in segments(y0,y1,Y):
                    box(g,(l+r)*.5,(a+b)*.5,-.0195+he,r-l,b-a,.039,shade,grade=True)
    g.finish()


def engraving(g,p,h,right,normal,w,rng,idx):
    """Original embossed line drawings take the place of exhibition photos."""
    def mark(poly,c,d):
        xyz=[[*list(p+right*x*w+normal*(.253+.0015*d)),h+u] for x,u in poly]
        g.add(xyz,[[0,j,j+1] for j in range(1,len(xyz)-1)],c)
    def rect(a,b,u,v,c,d):
        mark([(a,u),(b,u),(b,v),(a,v)],c,d)
    def band(x,y,a,b,r,c,d):
        dx=(b-y)/w
        dy=(x-a)*w
        scale=.5*r/math.hypot(dx*w,dy)
        s,t=dx*scale,dy*scale
        mark([(x-s,y-t),(a-s,b-t),(a+s,b+t),(x+s,y+t)],c,d)
    def medallion(x,y,r,c,d):
        mark([(x+r/w*math.cos(t),y+r*math.sin(t)) for t in np.arange(14)*math.tau/14],c,d)
    # Weighted, irregularly broken strokes describe captions at several scales.
    def strokes(x,y,a,lines):
        for k in range(lines):
            u=x
            stop=a if k!=lines-1 else a-(a-x)*.272
            while u<stop-.009:
                v=min(u+rng.uniform(.016,.064),stop)
                rect(u,v,y,y+.011,'67585d',3)
                u=v+rng.uniform(.003,.011)
            y-=.035
    rect(-.453,.449,1.901,1.91,'9d6b6f',2)
    rect(-.449,-.268,1.922,1.954,'8c4d57',2)
    rect(.314,.449,1.926,1.937,'a1767c',2)
    count=[2,3,1,2,2,3][idx%6]
    if count==1:areas=[(-.441,.061,1.22,1.823)]
    elif count==3:areas=[(-.439,-.179,1.474,1.804),(-.132,.133,1.363,1.77),(.177,.437,1.47,1.836)]
    else:areas=[(-.431,-.028,1.363,1.809),(.021,.428,1.346,1.842)]
    for l,(a,b,y,t) in enumerate(areas):
        v=(b-a)
        ht=t-y
        q=(a+b)*.5
        ink='403c37'
        paper=['afa598','c2b6a6','b9b1a5','beb3a1'][(l+idx)%4]
        rect(a-.009,b+.009,y-.019,t+.019,'e4d6c7',1)
        rect(a,b,y,t,paper,2)
        # City silhouettes, framed architectural sections, and garden studies.
        style=(idx+l*2)%4
        if style==1:
            for j in range(7):
                x=a+v*(j+.5)/7
                r=ht*rng.uniform(.104,.244)
                u=y+ht*rng.uniform(.292,.751)
                band(x,y+.046,x,u,.009,ink,3)
                medallion(x,u,min(v*w/11,r),'777260' if j%2==0 else '625d52',4)
            rect(a,b,y,y+.056,'756b5d',4)
        elif style==3:
            for j in range(4):
                rect(a+.023+j*.022,b-.022,y+.049+j*.032,t-.061-j*.04,
                     [ink,'95897a','5c544c','b9ae99'][j],3+j)
            band(a+.027,y+.04,b-.029,t-.061,.012,'756858',8)
        else:
            x1,x2=a+v*.101,b-v*.124
            m=y+.566*ht
            rect(a,b,y,y+.121*ht,'7a7364',3)
            rect(x1,x2,y+.075*ht,m,'897b68' if style==0 else 'ddd1b7',4)
            mark([(x1-v*.037,m),(q-.232*v,t-.18*ht),(q+.164*v,t-.18*ht),(x2+.05*v,m)],ink,5)
            band(x1,m,x2,m,.017,ink,6)
            rect(q-.098*v,q+.098*v,y+.072*ht,y+.631*ht,'b4a895',7)
            rect(q-.051*v,q+.051*v,y+.072*ht,y+.427*ht,ink,8)
            for j in [-3,-2,2,3]:
                x=q+v*j*.101
                rect(x-v*.023,x+v*.023,y+.16*ht,y+.429*ht,ink,8)
        strokes(a,y-.084,b,max(2,int((y-1.083)/.041)))
    if count==1:
        for k in range(3):
            strokes(.091,1.824-k*.273,.439,6)


def wall_run(data,rng,key,start,stop,n,posters=True):
    """The plinth and the course joints follow the local ground only in height."""
    a=np.asarray(start,float)
    u=(np.asarray(stop)-a)/n
    w=np.linalg.norm(u)
    left=u/w
    normal=np.array([-left[1],left[0]])
    phi=math.atan2(*left[::-1])
    g=Mesh(data,'garden_circuit_'+key)
    def piece(p,h,span,depth,r,c,offset=0):
        x,y=p+offset*normal
        box(g,x,y,h,span,depth,r,c,phi)
    capstone='706b61/9'
    wall='837f74/3'
    for j in range(n+1):
        p=a+u*j
        h=z(*p)
        piece(p,h+1.251,.422,.414,2.774,wall)
        for elev,width,depth,high in [(2.514,.502,.515,.12),(2.61,.448,.471,.073),
                                      (2.69,.58,.601,.098),(2.79,.46,.479,.132)]:
            piece(p,h+elev,width,depth,high,capstone)
        piece(p,h+.203,.513,.51,.47,'665f53/3')
        if j>=n:break
        p+=u*.5
        h=z(*p)
        piece(p,h+1.093,w-.14,.286,2.473,wall)
        piece(p,h+.157,w-.15,.324,.389,'655f57/3')
        piece(p,h+2.343,w-.17,.381,.122,capstone)
        piece(p,h+2.423,w-.192,.361,.065,'47443c/10')
        if not posters:continue
        # Pink-grey museum panels suggested by the VR. Compose small blocks
        # in relief, without copying photographs or making up historical text.
        width=min(1.946,w-.748)
        piece(p,h+1.455,width+.082,.083,1.262,'3c342e/6',.181)
        piece(p,h+1.455,width,.022,1.181,'968981/6',.228)
        piece(p,h+1.455,width-.093,.013,1.102,'c3b4b1',.242)
        engraving(g,p,h,-left,normal,width,rng,j+len(key))
    g.finish()


def perimeter(data,rng,house=False):
    y=-749.985 if house else -747.463
    for name,a,b,count,posters in [
        ('west',(LEFT,-738.55),(LEFT,BACK),5,True),
        ('south',(LEFT,BACK),(RIGHT,BACK),7,True),
        ('east_of_lodge',(RIGHT,BACK),(RIGHT,y-1.165),2,False),
        ('east_of_gate',(RIGHT,y+1.16),(RIGHT,-733.9),4,True),
        ('bend',(LEFT,-738.55),(110.773,-738.55),3,True)]:
        wall_run(data,rng,name,a,b,count,posters)
    g=Mesh(data,'garden_gateway_east')
    x=RIGHT
    h=z(x,y)
    box(g,x,y,h+2.545,.754,2.997,.173,'9c9486/9')
    box(g,x,y,h+2.674,1.025,3.186,.142,'7c6652/10')
    for k in range(29):
        yy=y+(k-14)*.109
        g.tube([(x-.557,yy,h+2.721),(x,yy,h+2.84),(x+.557,yy,h+2.721)],
               [.055,.055,.055],'79503d/10',7)
    for side in (-1,1):
        # The leaves of the gate stand open against the return walls.
        yy=y+.986*side
        for k in range(9):
            box(g,x-.104-.110*k,yy,h+1.061,.026,.036,1.927,'343831/6')
        for ht in [.176,.355,1.819,1.974]:
            box(g,x-.534,yy,h+ht,1.026,.055,.047,'464a42/6')
    g.finish()


def lodge(data,house=False):
    g=Mesh(data,'garden_east_lodge')
    x,y=(123.212,-753.862) if house else (122.751,-751.935)
    h=z(x,y)
    length=5.986 if house else 6.905
    front=x-length*.5
    brick='787469/3'
    cream='c7c1aa/9'
    roof='504e45/10'
    box(g,x,y,h+1.312,length,4.638,2.973,brick)
    box(g,x,y,h+.153,length+.142,4.769,.389,'6b6557/9')
    box(g,x,y,h+2.754,length+.161,4.745,.141,cream)
    # Gable is at the end facing into the garden. Verge boards, dark tile
    # pans, ridge cap and gutter follow the same pitched section.
    for xx in (front,x+length*.5):
        g.add([[xx,y-2.32,h+2.74],[xx,y+2.32,h+2.74],[xx,y,h+3.923]],
              [[0,1,2]] if xx>x else [[0,2,1]],brick)
    for side in (-1,1):
        q=[]
        for u in (-1,1):
            xx=x+(length*.5+.256)*u
            q.extend([[xx,y,h+3.923],[xx,y+side*2.684,h+2.592]])
            g.tube([q[-2],q[-1]],[.092,.092],cream,n=4)
        g.add(q,[[1,0,2],[2,3,1]] if side>0 else [[0,1,3],[3,2,0]],roof)
        for xx in np.linspace(front-.192,x+length*.5+.192,52):
            g.tube([(xx,y,h+3.931),(xx,y+2.677*side,h+2.607)],[.039,.044],roof,n=6)
        box(g,x,y+2.677*side,h+2.593,length+.551,.141,.156,roof)
    g.tube([[front-.314,y,h+3.933],[x+length*.5+.314,y,h+3.933]],[.112,.112],roof,n=12)
    # Two casements with deep projecting reveals on the west end.
    glass='363c34/2'
    for yy in (y-.426,y+.393):
        box(g,front-.076,yy,h+1.617,.088,.771,1.666,cream)
        box(g,front-.125,yy,h+1.617,.054,.619,1.484,glass)
        for ht in (1.254,1.849,2.217):
            box(g,front-.157,yy,h+ht,.041,.695,.045,cream)
    box(g,front-.122,y,h+.778,.355,1.905,.097,cream)
    for xx in (x-2.34,x-.942,x+2.012):
        box(g,xx,y+2.354,h+1.45,1.116,.136,1.366,cream)
        box(g,xx,y+2.432,h+1.45,.937,.042,1.204,glass)
        box(g,xx,y+2.469,h+1.45,.071,.066,1.204,cream)
    for k in range(6):
        xx=x+.183+.195*k
        box(g,xx,y+2.36,h+1.074,.188,.094,2.161,'594737/17')
    box(g,x+.664,y+2.411,h+1.602,.927,.057,.887,glass)
    box(g,x+1.124,y+2.46,h+.983,.046,.083,.201,'9f916c/6')
    # Vent grille and downpipes.
    box(g,front-.261,y-1.553,h+.75,.396,.878,.665,'ada89a/6')
    for k in range(16):
        box(g,front-.468,y-1.553,h+.482+k*.035,.038,.725,.014,'746f62/6')
    if house:
        # Protective grille, condensate pipe and small outside display case.
        for a in np.arange(21)*math.tau/21:
            u,v=.228*math.cos(a),.228*math.sin(a)
            g.tube([[front-.496,y-1.49,h+.77],[front-.496,y-1.49+u,h+.77+v]],
                   [.005,.004],'575448/6',5)
        for r in [.107,.151,.195,.237]:
            arc=np.linspace(0,math.tau,34)
            g.tube([[front-.499,y-1.49+r*math.cos(a),h+.77+r*math.sin(a)] for a in arc],
                   [.006]*len(arc),'675e53/6',5)
        g.tube([(front-.283,y-2,h+.624),(front-.106,y-2.074,h+.572),
                (front-.124,y-2.076,h+.033)],[.026,.026,.031],cream,7)
        box(g,front-.082,y+1.526,h+1.377,.135,.963,1.716,'392f25/6')
        box(g,front-.161,y+1.526,h+1.377,.045,.842,1.569,'7a3838')
        for ht in (1.037,1.696):
            g.tube([(front-.193,y+1.526,h+ht),(front-.215,y+1.526,h+ht)],
                   [.277,.277],'ae6b4d',24)
        box(g,x,y+2.482,h+2.485,length-.44,.063,.241,'8d3227')
    for sign in (-1,1):
        yy=y+sign*2.237
        g.tube([(front-.047,yy,h+.151),(front-.047,yy,h+2.395),(front-.091,yy+sign*.446,h+2.652)],
               [.049,.049,.062],'878675/6',8)
    g.finish()


def alley(data):
    # A short apron bridges the gate and the estimated street. No change
    # to traffic geometry on the city side of this visual study.
    g=Mesh(data,'garden_street_edge')
    y=-749.985
    h=z(RIGHT,y)
    for j in range(9):
        for k in range(8):
            x=RIGHT+j*.64+.32
            yy=y+(k-3.5)*.372
            box(g,x,yy,h-.036,.635,.368,.065,'908c80/9' if (j+k)%4 else '797869/9')
    for side in [-1,1]:
        yy=y+side*1.607
        for i in range(4):
            x=RIGHT+1.644+i*1.13
            g.tube([(x,yy,h-.272),(x,yy,h+.706)],[.071,.064],'383930/6',9)
            g.tube([(x,yy,h+.518),(x,yy,h+.618)],[.069,.069],'cbc5a2/6',9)
            g.ball((x,yy,h+.705),(.071,.071,.069),'42433d/6',9,5)
    g.finish()


def plaque(g,x,y,h):
    """Four observed characters, physically extruded from Noto Serif contours."""
    import cv2
    import shapely as shp
    from PIL import Image,ImageDraw,ImageFont
    font=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc',386,index=2)
    cv2.setNumThreads(1)
    mat='356e59/6'
    for idx,char in enumerate('拉贝旧居'):
        mask=Image.new('L',(448,448))
        ImageDraw.Draw(mask).text((224,209),char,fill=255,font=font,anchor='mm')
        a,b,c,d=mask.getbbox()
        rings,_=cv2.findContours(np.uint8(np.asarray(mask)>127),
                                  cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
        shape=shp.Polygon()
        for ring in rings:
            if cv2.contourArea(ring)<7:continue
            p=shp.Polygon(ring[:,0,:]).buffer(0).simplify(1.073)
            shape=shape.symmetric_difference(p)
        if shape.area<14000:raise ValueError(('Sign tracing',char))
        origin=x+(idx-1.5)*.332
        def point(p,t):
            return [origin+(p[0]-(a+c)*.5)*.00081,y-t,h-(p[1]-(b+d)*.5)*.00079]
        for tri in shp.get_parts(shp.constrained_delaunay_triangles(shape)):
            pts=list(shp.orient_polygons(tri).exterior.coords)[:3]
            g.add([point(q,.018) for q in pts],[[0,2,1]],mat)
        for piece in shp.get_parts(shp.orient_polygons(shape)):
            for loop in [piece.exterior,*piece.interiors]:
                pts=list(loop.coords)
                for u,v in zip(pts,pts[1:]):
                    g.add([point(u,0),point(u,.018),point(v,.018),point(v,0)],
                          [[0,1,2],[2,3,0]],mat)


def effigy(g,x,y,h):
    # The silhouette records a seated bronze bust with a jacket, book and
    # raised collar. There is intentionally no attempt at a facial likeness.
    verdigris='45453a/6'
    coat='373932/6'
    edge='525145/6'
    g.loft([(x,y,h+1.35,.228,.221),(x,y,h+1.404,.358,.268),
        (x,y,h+1.652,.391,.237),(x+.011,y+.021,h+1.85,.394,.218),
        (x-.024,y,h+1.973,.281,.224),(x-.051,y,h+2.028,.143,.144)],coat,n=15,power=.728)
    for side in [-1,1]:
        g.tube([(x+.272*side,y,h+1.849),(x+.353*side,y-.041,h+1.817),
                (x+.361*side,y-.116,h+1.574),(x+.321*side,y-.172,h+1.539),
                (x+.103*side,y-.273,h+1.604)],[.11,.127,.126,.124,.092],verdigris,11)
        g.tube([(x+side*.163,y-.143,h+2.0),(x+side*.24,y-.161,h+1.924),
                (x+side*.098,y-.207,h+1.712)],[.059,.03,.016],edge,7,.468)
        g.ball([x+side*.077,y-.275,h+1.629],[.099,.066,.068],edge,11,6)
    box(g,x-.057,y-.337,h+1.618,.39,.091,.207,coat,-.24)
    g.ball([x-.045,y,h+2.001],[.128,.112,.203],verdigris,13,8)
    g.loft([(x-.124,y-.109,h+2.008,.07,.053),(x-.099,y-.084,h+2.074,.126,.113),
            (x-.075,y-.045,h+2.221,.148,.168),(x-.053,y-.019,h+2.321,.149,.167),
            (x-.036,y-.001,h+2.385,.105,.119),(x-.037,y,h+2.401,.06,.082)],verdigris,n=15)
    g.ball([x-.051,y+.022,h+2.317],[.15,.169,.107],coat,14,8)
    g.ball([x-.079,y-.034,h+2.181],[.172,.067,.063],verdigris,10,6)
    for i in [-1,1]:
        g.tube([[x-.122,y-.147,h+2.067],[x+.101*i-.041,y-.141,h+2.002],
                [x+.164*i,y-.078,h+1.977]],[.019,.045,.068],coat,7)


def memorial(data,house=False):
    # A roofed masonry niche looking down the transverse walk, not a doorway.
    g=Mesh(data,'garden_west_recess')
    x,y=104.67,-749.985 if house else -747.44
    h=z(x,y)
    dark='34332b/3'
    brick='686153/3'
    box(g,x-.45,y,h+.623,.165,1.957,1.341,dark)
    box(g,x,y,h+.012,1.128,2.118,.095,'6b655b/9')
    for k in (-1,1):
        box(g,x,y+k*.875,h+.61,1.1,.197,1.268,brick)
        box(g,x,y+k*.875,h+1.209,1.151,.258,.099,'817f71/9')
        for i in range(10):
            box(g,x+.551,y+k*.875,h+.09+i*.106,.021,.185,.094,
                ['746e62/3','696252/3','7e7261/3'][i%3])
    for i in range(25):
        a=i*math.pi/25
        b=(i+1)*math.pi/25
        pts=[]
        for xx in (x-.532,x+.557):
            pts.extend([[xx,y+r*math.cos(t),h+1.252+r*math.sin(t)] for r,t in
                        [(.773,a),(.773,b),(.971,b),(.971,a)]])
        g.add(pts,BOX[:,::-1],brick if i%2 else '756b5b/3')
        g.add([[x-.422,y,h+1.252],pts[0],pts[1]],[[0,1,2]],dark)
    g.finish()
    if not house:original_lamps(data)
    # Interpretative limestone sign. No invented lettering, dates or names.
    g=Mesh(data,'garden_entrance_marker')
    x,y=(109.481,-742.66) if house else (111.899,-742.12)
    h=z(x,y)
    for k,w,d,r in [(.047,2.396,1.084,.162),(.529,1.902,.717,.861),
                    (.963,2.194,.924,.147),(1.626,1.987,.438,1.261)]:
        box(g,x,y,h+k,w,d,r,'b2aea2/9')
    if house:plaque(g,x,y-.218,h+1.773)
    else:
        box(g,x,y-.229,h+1.762,1.471,.031,.038,'47735d/6')
        box(g,x,y-.228,h+1.641,1.034,.036,.019,'5d7965/6')
    g.finish()
    # Simple sculptural mass on a granite plinth: explicitly not a portrait.
    g=Mesh(data,'garden_memorial_mass')
    x,y=(118.923,-745.296) if house else (119.804,-745.296)
    h=z(x,y)
    for k,w,d,r in [(.052,1.064,1.014,.193),(.709,.876,.851,1.254),(1.318,.94,.922,.092)]:
        box(g,x,y,h+k,w,d,r,'373634/9')
    if house:
        effigy(g,x,y,h)
        g.finish()
        return
    stone='5a574b/6'
    g.loft([(x,y,h+1.35,.277,.217),(x,y,h+1.56,.408,.233),(x,y,h+1.87,.455,.249),
            (x,y,h+1.977,.36,.225),(x-.033,y,h+2.126,.16,.159)],stone,n=11)
    g.loft([(x-.047,y-.043,h+2.041,.133,.124),(x-.083,y-.035,h+2.217,.177,.169),
            (x-.043,y-.031,h+2.372,.187,.161),(x-.039,y-.024,h+2.486,.141,.152),
            (x-.039,y-.024,h+2.51,.067,.074)],stone,n=11)
    g.finish()


def original_lamps(data):
    g=Mesh(data,'garden_sockets_and_globes')
    for sign in [-1,1]:
        x=AXIS+sign*1.165
        y=-741.425
        # Round glass and stepped sockets over the base model's rectangular
        # proxy. No extra light source is needed in this daytime exposure.
        g.ball([x,y,-8.795],[.256,.256,.271],'ddc488',n=24,k=14)
        g.loft([(x,y,-9.191,.052,.052),(x,y,-9.082,.082,.082),
                (x,y,-9.047,.143,.143),(x,y,-9.004,.142,.142)],'493d2b/6',18)
        g.loft([(x,y,-10.664,.138,.138),(x,y,-10.611,.135,.135),
                (x,y,-10.515,.094,.094),(x,y,-10.412,.058,.058)],'453a2a/6',18)
    for x in [119.347,122.613]:
        for height in [-10.262,-6.292]:
            for u in [-.82,.82]:
                box(g,x+u,-739.403,height+1.224,.096,.132,2.531,'cec1a6/9')
            for u in [-.01,1.645,2.406]:
                box(g,x,-739.412,height+u,1.795,.13,.097,'d5c6a7/9')
            box(g,x,-739.419,height+1.224,.06,.146,2.398,'c6b399/9')
            box(g,x,-739.419,height+1.976,1.526,.117,.059,'c6b599/9')
    g.finish()


def fence(g,a,b):
    a,b=np.asarray(a),np.asarray(b)
    length=float(np.linalg.norm(b-a))
    u=(b-a)/length
    phi=math.atan2(u[1],u[0])
    for ht in [.177,.371]:
        box(g,*((a+b)*.5),ht,length,.042,.042,'604530/17',phi,True)
    n=math.ceil(length/.226)
    for j in range(n):
        p=a+(j+.5)/n*(b-a)
        box(g,*p,.275,.089,.062,.477,'66482e/17',phi,True)
        box(g,*p,.511,.072,.055,.024,'7d633b/17',phi,True)


def grove_tips(data,rng):
    colors=['496638','2b4e26','566d27','788a35','9b9d3d','ba9c31','c2a149','ac7727','744917']
    sets=[]
    for j in range(6):
        subset=colors[:4] if j<2 else colors[1:7] if j<4 else colors[3:]
        mats=[data.material(x+'/1') for x in subset]
        n=349 if j>=2 else 532
        k=rng.uniform(-.92,1,n)
        t=np.sqrt(1.-k*k)
        a=rng.uniform(-math.pi,math.pi,n)
        vec=np.stack([np.cos(a)*t,np.sin(a)*t,k],1)
        u=np.stack([-np.sin(a),np.cos(a),k*0],1)
        r=rng.uniform(.32,.98,n)**.69+.119*np.cos(a*4+k)
        core=vec*r[:,None]
        if j>=2:core*=np.array([.726,.789,1.112])
        length=rng.uniform(.079,.155,n) if j>=2 else rng.uniform(.102,.258,n)
        points=core+vec*length[:,None]+UP*rng.uniform(-.088,.084,n)[:,None]
        span=u*(length*rng.uniform(.248,.452,n))[:,None]
        mid=(points+core)*.5
        p=np.stack([core,mid-span,mid+UP*.016,points,mid+span],1)
        f=(np.arange(n)[:,None,None]*5+np.array([[0,1,2],[0,2,4],[2,1,3],[4,2,3]])[None])
        c=rng.choice(mats,n)
        sets.append(data.mesh('garden_leaf_spray_%d'%j,p.reshape(-1,3),f.reshape(-1,3),np.repeat(c,4),True))
    return sets


def beds(data,rng,sets,offset=0.):
    a=-2.52 if offset else 0.
    areas=[
        (103.01,106.449,-756.304,-749.667+a,False),
        (103.03,106.714,-745.651+a,-740.437,False),
        (112.216,117.934,-756.204,-750.323+a,False),
        (118.283+offset,125.822,-745.986,-740.135,True),
        (110.476+offset,112.775+offset,-745.436,-742.879,True),
        (119.461,125.579,-757.32 if offset else -756.638,-756.42 if offset else -754.934,False)]
    if offset:
        areas.extend([(116.228,123.728,-748.363,-746.689,True),
                      (106.955,110.809,-748.243,-746.064,False)])
    g=Mesh(data,'garden_edging')
    i=0
    for left,right,low,high,rail in areas:
        cx,cy=(left+right)*.5,(high+low)*.5
        w,d=right-left,high-low
        box(g,cx,cy,.026,w,d,.075,'413e2b/5',grade=True)
        v=[(left,low),(right,low),(right,high),(left,high)]
        for j in range(4):
            a,b=np.array(v[j]),np.array(v[(j+1)%4])
            box(g,*((a+b)*.5),.048,*((w,.099) if j%2==0 else (.099,d)),.134,'8d8373/9',grade=True)
            if rail:fence(g,a,b)
        for x in np.arange(left+.245,right-.12,.441):
            for y in np.arange(low+.231,high-.138,.456):
                xx=x+rng.uniform(-.067,.067)
                yy=y+rng.uniform(-.071,.069)
                if (xx-(118.923 if offset else 119.804))**2+(yy+745.296)**2<.57:continue
                h=rng.uniform(.122,.279)
                if rail:h+=.049
                tint=int(rng.choice(sets[:2]))
                tr=basis(UP,rng.uniform(0,math.tau))*np.array([.329,.334,h])[None,:]
                data.place('garden_ground_%04d'%i,tint,tr,[xx,yy,z(xx,yy)+.064+h*.77])
                i+=1
    g.finish()


def flowers(data,rng,offset=0.):
    # Small terracotta pots of chrysanthemums at the foot of the stone stairs.
    pots=[]
    for j in range(3):
        g=Mesh(data,'garden_mum_%d'%j)
        terra='9a5c41/9' if j!=2 else 'b8b7a0/9'
        g.loft([(0,0,0,.1,.1),(0,0,.214,.151,.151),(0,0,.217,.159,.159),
                (0,0,.25,.159,.159)],terra,n=20)
        for i in range(28):
            a=i*2.399963
            r=.17*math.sqrt((i+.1)/28)
            x,y=math.cos(a)*r,math.sin(a)*r
            top=.534+rng.uniform(-.022,.059)-.63*r
            g.tube([(x*.53,y*.53,.238),(x*.77,y*.77,.357),(x,y,top)],
                   [.005,.004,.003],'2b4d22/1',4)
            g.ball((x,y,.331),(.063,.047,.071),'365622/1',6,4)
            tint=['9e1c22','e6ae08','e6d9c4'][j]
            for a in np.arange(6)*math.pi/3:
                u,v=.029*math.cos(a),.029*math.sin(a)
                g.ball((x+u,y+v,top+.006),(.024,.023,.027),tint,5,3)
            g.ball((x,y,top+.022),(.022,.022,.016),'f1ab18',6,3)
        pots.append(data.mesh(g.name,np.concatenate(g.p),np.concatenate(g.t),np.concatenate(g.m),True))
    coords=[]
    for sign in [-1,1]:
        coords.extend((AXIS+offset+sign*1.982,-743.94-i*.396,i%3) for i in range(4))
    coords.extend(((117.705 if offset else 118.519)+i*.388,-746.314,idx) for i,idx in enumerate([2,1,0,0,0,1,2]))
    for i,(x,y,k) in enumerate(coords):
        rot=basis(UP,rng.uniform(0,math.tau))*rng.uniform(.86,1.15)
        data.place('garden_planter_%02d'%i,pots[k],rot,[x,y,z(x,y)-.002])


def trees(data,rng,models,offset=0.):
    roots=[(120.885+offset*1.358,-743.126,11.74,.324),(105.721,-743.685,9.723,.244),
           (114.065,-754.283,11.447,.231),(104.339,-753.762,10.793,.212),
           (123.716,-756.851 if offset else -755.833,10.391,.152),(124.283,-742.408,8.542,.161)]
    if offset:roots.extend([(125.278,-744.79,8.149,.147),(123.592,-747.19,11.475,.181)])
    k=0
    for j,(x,y,H,r) in enumerate(roots):
        g=Mesh(data,'garden_plane_%02d'%j)
        base=np.array([x,y,z(x,y)+.012])
        dx,dy=rng.uniform(-.099,.096,2)
        if j==0:dx,dy=(.026,-.046) if offset else (.153,-.018)
        def bole(t):
            return base+[dx*t+.117*math.sin(.843*t),dy*t+.09*math.sin(1.155*t),t]
        def trunk(a):
            return r*(.115+.88*(1.-a/H)**1.43+.168*np.exp(-1.86*a))
        bark='574633/17'
        top=1.262+rng.uniform(-.138,.039)
        for u,c in [(np.linspace(-.052,top,13),'d7d4bb/9'),(np.linspace(top,H,54),bark)]:
            g.tube([bole(t) for t in u],trunk(u),c,n=14)
        if not j and offset:
            branch=[bole(.683),bole(1.475)+[.431,-.069,0.],bole(3.69)+[1.942,-.201,0.],
                    bole(5.128)+[3.251,-.461,0.],bole(7.97)+[4.554,-.508,0.]]
            g.tube(branch,[.232,.219,.186,.141,.082],bark,n=14)
            g.tube([branch[0],branch[0]*.27+branch[1]*.73],[.233,.228],'d7d4bb/9',14)
        for i in range(7):
            a=i*2.399963
            d=np.array([math.sin(a),math.cos(a),0.])
            g.tube([bole(.323),base+d*.448+UP*.028,base+d*.89-UP*.022],
                   [r*.492,r*.376,.039],'92886a/9',8)
        for i in range(17):
            a=j+.827+i*2.399963
            t=H*(.197+i*.042)+rng.uniform(-.339,.362)
            fork=bole(t)
            aim=np.array([math.sin(a),math.cos(a),0.])
            side=np.array([-math.cos(a),math.sin(a),0.])
            width=H*rng.uniform(.26,.467)*(1.-.034*i)
            reach=rng.uniform(.29,.468)*H*(1.-i*.029)
            if i<3 and j==0:
                t=1.866+i*1.035
                fork=bole(t)
                reach+=1.34
            branch=aim*width+UP*reach
            if not j and offset:
                # The mature fork in the VR face frames the dormer without
                # obscuring it. Keep the smaller twigs above the lintel.
                if branch[0]<0:branch[0]*=.54
                branch[2]+=max(0.,9.2-t-branch[2])+.81
            bend=side*rng.uniform(-.265,.418)-UP*.448
            def stem(s):
                return fork+branch*s+bend*math.sin(math.pi*s)+.093*aim*math.sin(10*s)
            steps=np.linspace(0.,1.,15)
            thick=.64*trunk(t)
            g.tube([stem(s) for s in steps],.009+thick*(1.-steps)**1.38,bark,n=9)
            for l in range(6):
                start=.428+l*.097
                p=stem(start)
                q=stem(min(1.,start+.19))+side*((-1)**l)*rng.uniform(.578,1.446)+UP*rng.uniform(.319,1.256)
                mid=(p+q)*.5-UP*rng.uniform(.028,.173)
                g.tube([p,mid,q],[.037,.021,.004],bark,n=7)
                other=mid+.32*aim+.17*UP-.328*side
                g.tube([mid,other],[.012,.004],bark,n=5)
                for tip in [q,other]:
                    if offset and not j and tip[2]-base[2]<8.28:continue
                    end=tip+UP*rng.uniform(.058,.28)-side*.092
                    dims=rng.uniform([.759,.629,.715],[1.264,1.037,1.342])
                    rot=basis(q-p,a+start)*dims[None,:]
                    idx=rng.choice(models[2:] if j in (0,1,4) else models[2:4])
                    data.place('garden_spray_%04d'%k,int(idx),rot,end)
                    k+=1
        g.finish()
    return roots


def drifts(data,rng):
    g=Mesh(data,'garden_autumn_drift')
    for i in range(278):
        x,y=rng.uniform([LEFT+.097,BACK+.103],[RIGHT-.11,FRONT-.097])
        h=z(x,y)+.002
        a=rng.uniform(-math.pi,math.pi)
        u=np.array([math.cos(a),math.sin(a),0.])
        v=np.array([-math.sin(a),math.cos(a),0.])
        p=np.array([x,y,h])
        c=str(rng.choice(['a6822a/1','b8a451/1','7f5724/1','866531/1']))
        span=rng.uniform(.045,.127)
        v*=span*.243
        u*=span*.51
        pts=[p-u+UP*.006,p+v+UP*.006,p+.317*u+.758*v+UP*.009,
             p+u+UP*.012,p+.276*u-.727*v+UP*.008,p-v+UP*.007,p+UP*.003]
        g.add(pts,[[6,(i+1)%6,i] for i in range(6)],c)
    g.finish()


def eyes(data,take):
    p=np.loadtxt(take/'camera.txt',skiprows=1920,max_rows=90)
    if len(p)!=90 or (p[:,-1]!=19).any():raise ValueError('Rabe take')
    eye=p[:,:3]@BASIS.T
    x,y,h=eye.T
    if not ((x>LEFT)&(x<RIGHT)&(y>BACK)&(y<FRONT)).all():raise ValueError('Pose outside')
    above=h-z(x,y)
    if above.min()<1.21:raise ValueError('Headroom')
    # Conservatives in a 52 cm envelope around the entire 90 frame camera
    # move. Check per triangle boxes wherever the instance bounds overlap.
    low=eye.min(0)-.52
    high=eye.max(0)+.52
    for label,k,mat in data.draw:
        name,v,t,_=data.meshes[k]
        m=BASIS@mat
        q=v@m[:,:3].T+m[:,3]
        if (q.max(0)<low).any() or (q.min(0)>high).any():continue
        hit=((q[t].max(1)>=low)&(q[t].min(1)<=high)).all(1)
        if hit.any():raise ValueError(('Camera envelope',label,name,int(hit.sum())))
    return dict(frames=len(p),clearance=.52,min_height=float(above.min()),max_height=float(above.max()),
                eye_at_1960=float(above[40]),sweep=digest(take/'camera.txt'))


def make(o):
    offset=113.746-AXIS if o.house else 0.
    scene=Stage(o.stage)
    grade=groundcheck(scene)
    data=Wardrobe()
    rng=np.random.default_rng(680386)
    paving(data,rng)
    perimeter(data,rng,o.house)
    lodge(data,o.house)
    if o.house:alley(data)
    memorial(data,o.house)
    models=grove_tips(data,rng)
    beds(data,rng,models,offset)
    flowers(data,rng,offset)
    layout=trees(data,rng,models,offset)
    drifts(data,rng)
    replacement=None
    if o.house:
        from rabehouse6 import rebuild
        replacement=rebuild(data,scene)
    route=eyes(data,o.take)
    print('Eye heights',route)
    # Only labels and these numeric codes differ from the other accessory.
    for m in data.palette:m['label']=m['label'].replace('summer_','garden_')
    for name,v,t,_ in data.meshes:
        edge=np.diff(v.astype(float)[t],axis=1)
        if np.min(np.linalg.norm(np.cross(*edge.transpose(1,0,2)),axis=1))<1.e-10:
            raise ValueError('Degenerate triangle: '+name)
    data.save(o.out,dict(scene=digest(o.stage/'survey.geo'),survey=grade,route=route,stems=layout,
                         replacement=replacement,
                         ref='https://vr.nju.edu.cn/static/krpano/gulou.xml#scene_gl-1-08',
                         scope='VR-informed courtyard trial. Wall limits, dimensions and contents are inferred.'),
              manifest='courtyard.json')
    if replacement:
        with (o.out/'replace.txt').open('xb') as f:f.write(b'24 25\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['stage','take','out']:p.add_argument(k,type=Path)
    p.add_argument('--house',action='store_true',help='Resurvey the house from JJC4 51a')
    make(p.parse_args())
