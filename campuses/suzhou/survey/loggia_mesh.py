"""Fit the Ren A, C and E south bays into the complete site.

All old housing rows are rederived first. Keep the grade geometry, bicycles,
rear windows, unrelated blocks and roof equipment. Local axes are those of
ren_frame. Deck and window details are editable image estimates in metres.
"""
from copy import deepcopy
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from revision import require,checked
from garden_solids import extract,trim,join,geom
from residence_sets import record
import ren
from ren_frame import site
import loggia_fit as fit
from loggia_panels import HALF,RETURN,FOIL,BACK,balcony,vent,Frame
from loggia_fit import CAP,PODIUM,PITCH,STEP,AXIS,SILL,FAN,HEAD,TOP,side

BLOCKS=(0,2,4)
COUNT={0:5,2:4,4:5}
GROUP='05_housing'
FRONT='room_23_bay_'
FAN_KEY='room_23_fan'
# Selected dark inserts visible from the south. Marks beyond the visible
# foreground repeat the pattern with a phase shift. No occupant data.
DARK={0:[1,8,11],1:[2,5,6,10],2:[1,5,9],3:[3,6,8],4:[0,1,5,7]}
GRADE=4.5725
BASE=4.37


def tower(i):
    return 'dorm_23_'+chr(97+i)


def extents(i):
    _,x,y,w,d,_,_,bays,h=ren.REN[i]
    require(bays==13 and h==CAP,'Ren extent')
    return x,y,w*.5,d*.5


def sill(r):
    return CAP-(TOP+FAN if r==-1 else HEAD+SILL+STEP*r)


def centre(i,j):
    return AXIS-extents(i)[2]-PITCH*j


def previous(data,get):
    s=geom.Scene()
    park=SimpleNamespace(local=lambda *a,**kw:None)
    kit=ren.kit(s,23)
    for i in BLOCKS:
        row=ren.REN[i]
        with record(s,23,chr(97+i),row[0]):ren.tower(s,park,23,row,kit,i)
    for p in s.parts:
        require(all(np.array_equal(a,b) for a,b in zip(get(p.key),extract(p),strict=True)),p.key)
    for k,old in s.meta['residence_sets'].items():
        require(data['meta']['residence_sets'][k]==old,k)
    require(len(s.parts)==12,'original housing')


def roof(old,i):
    # The original 1.73 m parapet and the lip of the flat roof would
    # emerge through the reconstructed top vents. Recess them together.
    v,f,m,t=old
    a=v.copy()
    x,y,w,d=extents(i)
    pts=v[f]
    shield=(pts[:,:,1].max(1)<-d+.34)&(pts[:,:,2].min(1)>CAP-1.76)&(
        pts[:,:,2].max(1)<CAP+.01)&(m==geom.COLOR['ivory'])
    # The ends of the perpendicular walls also face south. Read all
    # six faces of the first complete parapet segment together.
    select=np.unique(f[6:12])
    require(shield[6:12].all() and len(select)==8 and np.ptp(v[select,0])>w*1.9,'parapet')
    a[select,1]+=.375
    # Trim the flat deck and the two internal partitions on the same line.
    slab=np.unique(f[:6])
    require(len(slab)==8 and np.all(m[:6]==geom.COLOR['tar']),'deck')
    south=slab[v[slab,1]<-d+.01]
    require(len(south)==4,'deck front edge')
    a[south,1]=-d+.296
    # Return partitions run from the deck to slightly above the parapet.
    for u in (-w+1.66,w-1.66):
        edge=(abs(v[:,0]-u)<.1)&(abs(v[:,1]+d-.1)<.003)
        require(edge.sum()==4,'gable division')
        a[edge,1]=-d+.296
    return a,f,m,t


def cheeks(p,i):
    _,_,w,d=extents(i)
    c=i==2
    a=PODIUM if c else GRADE
    edge=Frame(p,0.,-d,0.).box
    # Last stepped bay and a side return on the two opposite-handed rows.
    lip=centre(i,0)+HALF
    line=sill(COUNT[i]-1)
    edge('ivory',-w,w,FOIL,1.862,a,line)
    for r in range(-1,COUNT[i]):
        z=sill(r)
        top=CAP if r==-1 else sill(r-1)
        if r in (1,3):
            balcony(p,1,False,origin=(centre(i,0),-d,z),end=w-centre(i,0))
        else:
            edge('ivory',lip,w,FOIL,RETURN,z,top)
    # Left end stair slot behind the face. The photo only resolves the
    # dark reveal and landings. No private stair layout is inferred.
    finish=centre(i,12)-HALF
    post=finish-.34
    edge('ivory',-w,post-1.73,FOIL,1.02,line,CAP)
    edge('ivory',post,finish,FOIL,1.28,line,CAP)
    edge('ivory',post-1.73,post,FOIL,BACK,CAP-HEAD,CAP)
    edge('graphite',post-1.73,post,.932,1.001,line,CAP-HEAD)
    edge('jade',post-1.70,post-.05,.463,.543,line,CAP-HEAD)
    for r in range(COUNT[i]):
        z=sill(r)+.08
        edge('iron',post-1.73,post,.309,.466,z,z+.093)
    edge('anodized',post-.47,post-.415,.242,.541,line,CAP-HEAD)
    # Keep the north side and its separate windows in their earlier positions.
    rear_gap=w-ren.PITCH*6.5
    for sg in (-1,1):
        p.box('stone',sg*(w-rear_gap*.5),d-.433,(CAP+ren.FIRST)*.5,
              rear_gap,.907,CAP-ren.FIRST)
    z=ren.FIRST+5*ren.STEP
    p.box('shell',0,d-.362,(CAP+z)*.5,2*w,.723,CAP-z)
    # The east gable is solid only behind the corner aperture.
    for sg in (-1,1):
        start=-d+(RETURN if sg>0 else 1.02)
        end=d-1.23
        glass=end-1.875
        side_x=w*sg
        ground=a if sg>0 else GRADE
        p.box('base',side_x-sg*.193,(start+d)/2,(CAP+ground)*.5,.385,d-start,CAP-ground)
        ren.side_panel(p,sg,side_x,start,glass-start,ground,CAP,i)
        p.box('alabaster',side_x+sg*.063,end+.6,(ground+CAP)/2,.18,1.21,CAP-ground)
        p.box('jade',side_x+sg*.185,end-.9375,(ground+CAP)/2,.205,1.875,CAP-ground)
        for t in (-.51,0.,.51):
            p.box('alum',side_x+sg*.308,end-.9375+t*1.875,
                  (ground+CAP)/2,.166,.091,CAP-ground)
        n=round((CAP-ground)/2.16)
        for k in range(n+1):
            p.box('steel',side_x+sg*.26,end-.9375,ground+k*(CAP-ground)/n,.131,1.875,.077)
    edge('inside',-w+.308,w-.308,1.901,2*d-1.269,GRADE if not c else PODIUM,CAP-1.625)
    if c:deck(p,i)


def deck(p,i):
    x,y,w,d=extents(i)
    B=Frame(p,0.,-d,0.).box
    # Upper public-facing platform, estimated at the east end of C.
    # It bridges the small service volume south of C and meets the covered
    # link. Keep clear of the descending court west of that volume.
    L=-8.73-x
    R=1.836-x
    edge=-6.794
    B('base',L,R,edge,0.,4.167,4.482)
    B('walk',L,R,edge,0.,4.482,GRADE)
    B('pearl',L-.076,L,edge,0.,4.143,4.623)
    B('pearl',L,R,edge-.079,edge,4.135,4.624)
    B('alabaster',R,R+.075,edge,0.,4.152,4.621)
    B('inside',-w+.308,w-3.696,2.537,2*d-1.269,GRADE,PODIUM)
    B('inside',w-3.696,w-.394,11.82,2*d-1.269,GRADE,PODIUM)
    # A thin perimeter soffit and the recessed secondary skin.
    B('pearl',-w+.016,w-.016,.018,2*d-.072,PODIUM,PODIUM+.126)
    B('jade',-w+.06,w-3.61,2.452,2.526,GRADE,PODIUM)
    B('jade',w-3.696,w-3.61,2.452,11.827,GRADE,PODIUM)
    for k in range(27):
        pos=-w+.076+(2*w-3.704)*k/26.
        B('steel',pos-.035,pos+.035,2.403,2.494,GRADE,PODIUM)
    for k in range(7):
        u=2.503+1.551*k
        B('steel',w-3.687,w-3.55,u-.037,u+.037,GRADE,PODIUM)
    for t in (-w+.298,-9.42,5.38,w-.483):
        B('ivory',t-.206,t+.206,.036,.55,GRADE,PODIUM)
    def rail(x1,t1,x2,t2):
        p.rail((x1,-d+t1,GRADE),(x2,-d+t2,GRADE),1.121,1.72,'alloy',True)
    rail(L+.058,edge+.082,R-.084,edge+.082)
    rail(L+.064,edge+.14,L+.064,1.837)
    rail(R-.084,edge+.143,R-.084,-.124)
    rail(w-.153,.663,w-.153,11.793)
    rail(-w+.098,.387,-25.663-x,.387)
    rail(-14.095-x,.387,L-.011,.387)
    B('stone',L+.222,R-.216,edge+.333,edge+.671,GRADE,GRADE+.298)
    B('box',L+.29,R-.301,edge+.374,edge+.63,GRADE+.298,GRADE+.592)


def build(data,get,attrs):
    previous(data,get)
    s=geom.Scene()
    tables={}
    shared=[]
    for k in range(4):
        p=s.part(GROUP,FRONT+str(k),'凹阳台',proto=True,tags=(23,))
        balcony(p,(-1,1)[k//2],bool(k%2))
        shared.append(p)
    fan=s.part(GROUP,FAN_KEY,'服务百叶',proto=True,tags=(23,))
    vent(fan)
    sets=deepcopy(data['meta']['residence_sets'])
    blocks=[]
    for i in BLOCKS:
        tag=tower(i)
        x,y,w,d=extents(i)
        p=ren.part(s,tag,tag,x,y)
        row=get(tag)
        v,f,m,t=row
        at_grade=v[f][:,:,2].max(1)<GRADE+.001
        require(np.count_nonzero(at_grade)>100,'ground floor')
        bottom=trim(row,at_grade)
        cheeks(p,i)
        tables[tag]=join(bottom,extract(p))
        tables[tag+'_roof']=roof(get(tag+'_roof'),i)
        entries=sets[tag]['ranges']
        start={item.key:len(item.transforms) for item in shared+[fan]}
        records=[]
        for j in range(13):
            X=centre(i,j)
            front=site(x+X,y-d)
            fan.add(*front,sill(-1),ren.THETA)
            for r in range(COUNT[i]):
                if j==0 and r in (1,3):continue
                dark=(j+i//2)%13 in DARK[r]
                k=(0 if side(r)<0 else 2)+int(dark)
                panel=shared[k]
                records.append([r,j,k,len(panel.transforms)])
                panel.add(*front,sill(r),ren.THETA)
        for item in shared+[fan]:
            l=start[item.key]
            h=len(item.transforms)
            require(h>l,'shared panel')
            entries[item.key]=[l,h]
        blocks.append(dict(key=tag,index=i,rows=COUNT[i],floor=GRADE,slots=records,
                    roof=CAP,soffit=PODIUM if i==2 else BASE,
                    corners=[[r,0] for r in (1,3)],rear_retained=True))
    for item in shared+[fan]:tables[item.key]=extract(item)
    attrs.update(residence_sets=sets,loggias=checked(dict(gauge=fit.gauge(),blocks=blocks,
                 dark={str(k):a for k,a in DARK.items()},estimate=True)))
    return tables
