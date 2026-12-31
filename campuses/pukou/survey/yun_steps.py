"""Four doorways opening toward the Yun Lake forecourt.

This is a level and clearance hypothesis. Only a schematic common
vestibule of house 26 is entered. No unit plan or access is asserted.
"""
from math import atan2,cos,sin

import yun as u
import yun_lane as a

OPEN=26
PLINTH=a.MARGIN+a.WALK
TOP=u.FINISH
RISE=(TOP-PLINTH)*.5
TOE=-2.057
HEAD=-1.646
HALF=2.142
DEPTH=4.097
REACH=3.652


def local(number,x,y):
    a0,b,c,d=a.portal(number)
    return (x-a0)*d-(y-b)*c,(x-a0)*c+(y-b)*d


def world(number,q,t):
    x,y,c,d=a.portal(number)
    return x+q*d+t*c,y-q*c+t*d


def turn(number):
    _,_,c,d=a.portal(number)
    return atan2(-c,d)


def height(number,q,t):
    if abs(q)<=HALF and TOE<=t<0.:
        return PLINTH+RISE if t<HEAD else TOP
    if number==OPEN and abs(q)<=REACH+.1 and 0.<=t<=DEPTH:return TOP


def metadata():
    return dict(frame=[(n,*a.portal(n)) for n in u.NUMBERS],
                step=[HALF,TOE,HEAD,PLINTH,RISE,TOP],open=[OPEN,REACH,DEPTH])


def guide(middle,court,walk):
    import shapely as sh
    meta=metadata()
    surfaces=[]
    for h,shape in ((a.OFFSET,middle),(a.COURT,court),(a.WALK,walk)):
        for poly in sh.get_parts(sh.simplify(shape,.001)):
            if not poly.area:continue
            rings=[list(g.coords) for g in (poly.exterior,*poly.interiors)]
            surfaces.append((h,poly.bounds,rings))
    meta["paving"]=surfaces
    return meta


def prepare(value):
    if not value:return None
    import shapely as sh
    layers=[]
    for h,bounds,rings in value["paving"]:
        poly=sh.Polygon(rings[0],rings[1:])
        sh.prepare(poly)
        layers.append((h,bounds,poly))
    return layers


def level(layers,x,y,ground):
    import shapely as sh
    for n in u.NUMBERS:
        h=height(n,*local(n,x,y))
        if h is not None:return h
    for h,(l,b,r,t),poly in layers:
        if l<=x<=r and b<=y<=t and sh.contains_xy(poly,x,y):return ground+h
    return ground+.073


KEYS=("JinlingTurn","JinlingOffice","JinlingFoyer","JinlingExit","JinlingWest",
      "JinlingPorch","JinlingShade","JinlingTrees","JinlingField","JinlingEdge")


def walks():
    def c(x):return x,a.yn(x)
    def door(n,times,q=.0):
        return [world(n,q,t) for t in times]
    start=c(-665.739)
    entry=door(26,[1.807])[0]
    court=c(-687.472)
    return [
        (KEYS[0],"金陵大道 · 医院前沿弯道北行",1.434,
         [(-654.934,106.739),*a.JINLING[:19]]),
        (KEYS[1],"金陵大道 · 由大道转入云湖院路",1.34,
         [(-642.62,161.368),(-641.381,165.545),(-641.061,167.937),
          (-641.422,169.914),(-642.576,171.528),(-644.431,172.242),
          (-647.096,172.594),c(-650.674),c(-658.35),start]),
        (KEYS[2],"云湖北 · 到 26 幢门厅示意",1.123,
         [start,c(-674.821),c(-678.974),(-680.813,172.491),
          (-682.073,171.814),(-682.982,170.738),
          *door(26,[-7.877,-5.212,-3.211,-2.138,-.954,.08,1.274]),entry]),
        (KEYS[3],"云湖北 · 门厅穿院到 28 幢",1.115,
         [entry,*door(26,[1.464,.197,-1.055,-2.334,-5.217,-8.877]),
          c(-683.166),*door(28,[-10.21,-7.521,-4.227,-2.243,-1.398,-.852])]),
        (KEYS[4],"云湖北 · 西行至 27 幢",1.147,
         [court,c(-701.215),c(-710.374),c(-717.43),c(-730.4),c(-739.011),
          c(-741.977),(-743.225,172.928),(-744.139,172.087),
          *door(27,[-9.081,-7.624,-5.489,-3.448,-2.227,-1.509,-.874])]),
        (KEYS[5],"云湖北 · 西端附房回到 29 幢",1.199,
         [c(-769.39),c(-759.964),c(-752.713),c(-748.166),(-746.126,173.923),
          (-745.335,174.517),(-744.891,175.367),
          *door(29,[-12.39,-8.402,-5.524,-2.737,-1.329,-.857])]),
        (KEYS[6],"云湖北 · 蓝棚内侧到院口",1.086,
         [(-656.359,150.26),(-656.371,154.38),(-656.377,159.356),(-656.398,162.97),
          (-656.658,166.274),(-657.121,169.585),(-657.835,172.469),
          (-658.891,174.898),(-660.036,176.884)]),
        (KEYS[7],"云湖北 · 穿过两排楼到苗圃",1.32,
         [court,c(-698.459),c(-706.631),c(-710.439),(-712.173,173.525),
          (-713.411,174.496),(-713.952,176.371),(-714.089,178.723),(-714.101,186.201),
          (-714.114,193.731),(-714.115,203.67),(-714.101,213.768),
          (-713.553,216.318),(-712.397,217.741),(-710.323,218.225),
          (-705.428,218.277),(-698.451,218.22)]),
        (KEYS[8],"苗圃 · 林带边缘",1.332,list(a.garden().coords)),
        (KEYS[9],"苗圃 · 绕西端附房回望公寓",1.352,
         [*list(a.spur().coords)[:1:-1],(-782.56,224.367),(-781.888,221.56),
          (-780.897,219.684),(-779.322,218.827),*list(a.north().coords)[1:7]])]


def gaze(key,x,y,z,p,q,h,blend):
    i=KEYS.index(key)
    if i in (2,3,4,5):
        n=(26,28,27,29)[i-2]
        along=local(n,x,y)[1]
        h=z+.224+.569*blend(along,-13.,-5.)*blend(along,-1.,-4.)
        if i==2:
            h-=.714*blend(along,-1.51,1.47)
        elif along>-4.452:
            # Arrive at the closed door, then glance along and out
            # over the handrail. Do not end with glass filling the view.
            fade=blend(along,-4.452,-1.039)
            az=(1 if i==5 else -1)*1.946*fade
            p,q=world(n,3.614*sin(az),along+3.614*cos(az))
            h-=.775*fade
    elif i==0:
        look=blend(y,118.,142.)*blend(y,197.,173.)
        p-=3.477*look
        q+=1.143*look
        h+=2.147*look
    elif i==1:
        h+=2.432*blend(x,-647.,-654.341)*blend(x,-665.,-660.)
    elif i==6:
        p-=1.665*blend(y,163.,159.)
        h-=.935*blend(y,163.,159.)
    elif i in (7,9):
        h+=1.882*blend(y,176.,191.)*blend(y,221.,208.)
        if i==9:
            q-=5.874*blend(x,-762.,-743.)
            h+=1.413*blend(x,-762.,-743.)
    elif i==8:
        p-=3.597*blend(y,243.,264.)*blend(y,305.,281.)
        h-=.659*blend(y,243.,264.)
    return p,q,h
