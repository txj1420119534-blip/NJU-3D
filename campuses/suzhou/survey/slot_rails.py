"""Parallel posts, shallow cap and an exposed wire screen at the light court.

West edge of the upper deck, followed by the second-floor shelf and
its upright infill. All sections except the survey lines are estimates.
"""
from pathlib import Path
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from slot_form import (N,S,WEST,OLD,WALL,CUTS,centre,root,height,edge,ridge,xyz,
                       design,PARAM,trim,extract,join,blank,C,require)

SILL=5.25
CROSS=91.78
SHADE='ridge_slot'
HALL='hall_floor'


def run(part,p,q,posts):
    """Top line p to q. Post distances in horizontal projection."""
    a,b=np.array(p),np.array(q)
    length=float(np.linalg.norm((b-a)[:2]))
    u=(b-a)/length
    turn=np.arctan2(u[1],u[0])
    def at(s,drop):return a+s*u-[0,0,drop]
    def band(mat,drop,w,h):part.beam(mat,at(0.,drop),at(length,drop),w,h)
    band('alum',.031,.092,.061)
    band('iron',.075,.068,.031)
    band('steel',.201,.051,.034)
    band('steel',.914,.065,.056)
    band('limestone',1.048,.354,.286)
    band('iron',.933,.215,.037)
    for t in posts:
        require(-.001<=t<=length+.001,'post distance')
        for s in (t-.065,t+.065):
            part.box('steel',*at(s,.492),.043,.097,.906,turn)
            part.box('alum',*at(s,.938),.072,.146,.067,turn)
        for z in (.124,.865):part.box('steel',*at(t,z),.137,.051,.033,turn)
    # The top, waist and base are closed sections. Keep the lower
    # mesh open to the view, with a distinct depth for each direction.
    pitch=.063
    first=np.array([u[1],-u[0],0.])*.00145
    for t in np.linspace(.031,length-.031,max(2,round(length/pitch))):
        part.box('steel',*(at(t,.558)+first),.0032,.0032,.707,turn)
    for z in np.linspace(.261,.854,11):
        part.beam('steel',at(0.,z)-first,at(length,z)-first,.0032,.0032)
    return dict(length=length,count=len(posts),p=p,q=q)


def rail():
    part=blank('ridge_deck')
    p=(centre(S),-S,height(S))
    q=(centre(N),-N,height(N))
    prev=(OLD+.22,-N,ridge.height(N)+1.2065)
    end=(WALL+.109,-S,height(S)-.021)
    stations=design(PARAM,np.arange(10))
    distances=np.linalg.norm(stations[:,:2]-p[:2],axis=1)
    # A shared post at the northern mitre limits the extension over
    # the last interval. Surveyed post 10 is within 20 mm of this end.
    main=run(part,p,q,[*distances,np.linalg.norm(np.subtract(q[:2],p[:2]))-.078])
    cross=run(part,p,end,[.299,2.239,4.201])
    north=run(part,q,prev,[.5,2.289,3.997])
    return extract(part),[main,cross,north]


def level(old):
    """Cut the former straight balcony where it would enter the garden.

    The old lower courtyard and its existing columns do not move.
    The east side of the shelf will now meet the sloping glazing.
    """
    v,f,m,t=old
    before=blank(HALL)
    before.slab('ivory',-13.2,-119.,-8.7,-CROSS,4.88,5.2)
    before.rail((-8.69,-119.,5.2),(-8.69,-CROSS,5.2),1.11,1.58,glass=True)
    a,b,k,_=extract(before)
    ids=np.r_[2130:2136,2142:2262]
    require(np.array_equal(a[b],v[f[ids]]) and np.array_equal(m[ids],k),
            'original west slab and barrier')
    clean=np.ones(len(f),bool)
    clean[ids]=False
    # Keep the opening to ground level north of d=91.78. The triangular
    # section ends on the north wall and the original inner glazing.
    block=sh.Polygon([(WEST,-S),(edge(S),-S),(edge(N),-N),
                      (OLD,-N),(OLD,-CROSS),(WEST,-CROSS)])
    section=blank(HALL)
    xyz(section,'ivory',block,lambda x,y:4.885,lambda x,y:SILL)
    section.beam('iron',(OLD,-91.761,5.163),(WEST,-91.761,5.163),.062,.157)
    section.beam('alum',(OLD+.012,-N,5.088),(OLD+.012,-CROSS,5.088),.157,.233)
    section.beam('light',(OLD+.094,-N,4.888),(OLD+.094,-CROSS,4.888),.044,.039)
    return join(trim(old,clean),extract(section)),float(block.area)


def fascia(part,p,q,rise):
    """Use a real triangular end at the first short sheet, never invert a pane."""
    def lerp(a,b,u):return a+(b-a)*u
    a,b=np.array(p),np.array(q)
    high=rise[0]-.565
    low=rise[1]-.565
    part.beam('steel',(*p,rise[0]-.354),(*q,rise[1]-.354),.166,.441)
    part.beam('iron',(*p,high+.007),(*q,low+.007),.222,.078)
    part.beam('alum',(*p,rise[0]-.135),(*q,rise[1]-.135),.182,.033)
    if max(high,low)<SILL:return 0
    if high<SILL or low<SILL:
        k=(SILL-high)/(low-high)
        j=lerp(a,b,k)
        if high<SILL:
            points=[(*j,SILL),(*q,SILL),(*q,low)]
        else:
            points=[(*p,SILL),(*j,SILL),(*p,high)]
    else:
        points=[(*p,SILL),(*q,SILL),(*q,low),(*p,high)]
    part.poly('clear',points)
    if high>SILL+.015:
        part.box('iron',*p,(high+SILL)*.5,.077,.12,high-SILL+.016)
    if min(high,low)>SILL+.862:
        part.beam('steel',(*p,SILL+.751),(*q,SILL+.751),.077,.05)
        part.beam('light',(*p,high+.034),(*q,low+.034),.04,.038)
    return 1


def install(old,paving):
    v,f,m,t=old
    start=np.flatnonzero(m==C['gravel']).reshape(-1,6)[int(N/2),0]-6
    require(start==1392 and len(f)==1852 and
            (m[start:start+6]==C['steel']).all() and
            v[f[start:]][:,:,1].max()<-89.84,'inherited western slot')
    mask=np.arange(len(f))<start
    part=blank(SHADE)
    count=0
    for d,D in zip(CUTS[:-1],CUTS[1:],strict=True):
        count+=fascia(part,(edge(d),-d),(edge(D),-D),(root(d),root(D)))
        p=(centre(d)+.199,-d,root(d)+.018)
        q=(centre(D)+.199,-D,root(D)+.018)
        part.beam('gravel',p,q,.177,.067)
    # The short end is a wall, independent of the projecting handrail.
    x=np.linspace(OLD,edge(N),4)
    for i,(a,b) in enumerate(zip(x[:-1],x[1:],strict=True)):
        count+=fascia(part,(a,-N),(b,-N),np.interp([a,b],[OLD,edge(N)],[ridge.height(N),root(N)]))
    part.box('steel',edge(N),-N,(root(N)-.5+SILL)*.5,.182,.179,root(N)-.5-SILL)
    part.beam('limestone',(WEST,-S,5.296),(edge(S),-S,5.349),.35,.223)
    require(count>=10,'infill')
    return join(join(trim(old,mask),paving),extract(part)),count
