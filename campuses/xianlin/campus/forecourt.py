"""Two bridged landings, planted parapets and the flag court.

Widths and profiles estimated from the 2021 oblique, NJU 421661_10,
486971 #005/#025. The two replaceable message panels are optional. They
depict a dated photographic state only, not a current university message.
"""
from pathlib import Path
from math import cos, sin, tau
import numpy as np

from mesh import Mesh, xy, pose, script
from cartography import LAKE_FOOT as F
from botany import spray

POLE = (-4.36,-72.37)
PANELS = (-13.47,4.76)
PALETTES = {
    'ilex':'26311c 34441d 445828 627735 7a833b',
    'loropetalum':'231925 38222b 4d2934 712e46 812e37',
    'osmanthus':'213323 2e4823 3d5d26 4d702c 738638',
}


def topiary(out):
    """A clipped mound on exposed woody stems, with individual leaf tips."""
    rng=np.random.default_rng(418331)
    for i,(name,codes) in enumerate(PALETTES.items()):
        m=Mesh()
        pal=['leaf_'+c for c in codes.split()]
        m.tube('trunk',(0.,0.,-.143),(0.,0.,.617),.064,.036,n=10)
        for a in np.arange(0.,tau,.658):
            m.tube('twig',(0.,0.,.249),(.475*cos(a),.47*sin(a),.717),.023,.012,n=5)
        # Inner shaded branches carry the leaf layer. Asymmetry in this
        # dimension matters at the long view across the canal.
        m.sphere(pal[0],(0.,0.,.69),(.813,.781,.569),n=18,m=11)
        n=2398
        t=np.arange(n)*2.3999632
        z=rng.uniform(-.855,1.,n)
        a=np.sqrt(1-z*z)
        w=.939+.038*np.cos(7*t+3.5*z)+rng.normal(0.,.043,n)
        pts=np.column_stack((w*a*np.sin(t),.969*w*a*np.cos(t),.719+z*w*.686))
        spray(m,rng,pts,.102,pal,width=.395,align=1.571-t+rng.uniform(-1.32,1.32,n),
              el=.232+.38*z+rng.normal(0.,.491,n))
        m.save(out,'prune_'+name,'Botany',prototype=True)


def court(g):
    """White stone stair cheek, pilaster, cap, chain and inclined guard."""
    for side in (-1,1):
        x=2.53*side
        g.box('stone',x,0.,.342,.493,3.53,.204)
        # Plinth and handrails run around three edges, open to the avenue.
        for y in (-1.59,-.04,1.498):
            finial(g,x,y,.471)
        for y in (-.833,.73):
            g.box('ivory',x,y,.978,.147,1.514,.117)
            g.box('ivory',x,y,.608,.087,1.518,.211)
            for j in range(4):
                g.box('stone',x,y+(j-1.5)*.314,.779,.081,.06,.214)
        g.box('ivory',x*.5,1.493,.977,abs(x),.173,.121)
        g.box('ivory',x*.5,1.493,.596,abs(x),.111,.219)
        a=(x,-1.673,1.046)
        b=(x*1.22,-2.595,.381)
        g.bar('ivory',a,b,.205,.205)
        g.bar('stone',(x,-1.673,.608),(b[0],b[1],.149),.166,.327)
        finial(g,b[0],b[1],.116,.411)
        for u in (1.89,3.41):
            g.sphere('stone',(side*u,-3.349,.147),(.201,.201,.198),n=16,m=9)
    finial(g,0.,1.495,.476)
    for j in range(4):
        # Actual tread faces, including the projecting arris.
        half=2.521-.092*j
        y=-3.238+j*.34
        g.box('ivory',0.,y,-.173,2.*half,.359,.288+j*.109)
        g.box('stone',0.,y-.173,.086+j*.109,2.*half,.047,.032)


def finial(g,x,y,z,h=.78):
    g.box('ivory',x,y,z-.066,.249,.249,h*.8+.066,taper=(.893,.893))
    g.box('stone',x,y,z+.667*h,.262,.262,.057)
    g.box('ivory',x,y,z+.74*h,.251,.251,.071,taper=(.624,.624))
    g.sphere('ivory',(x,y,z+.833*h),(.082,.082,.105),12,7)


def letters():
    """Rasterize only printed headings. University calligraphy uses epigraphy."""
    from functools import lru_cache
    from PIL import Image,ImageDraw,ImageFont
    from epigraphy import mask_geometry,encode
    path=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
    font=ImageFont.truetype(str(path),180,index=2)

    @lru_cache(maxsize=200)
    def glyph(ch):
        im=Image.new('L',(248,272))
        ImageDraw.Draw(im).text((22,0),ch,font=font,fill=255)
        geom=mask_geometry(np.asarray(im)>115,2.,tol=1.18)
        if geom.is_empty:
            raise ValueError('No outline for '+ch)
        xmin,ymin,xmax,ymax=geom.bounds
        return {'glyph':encode([geom])},((xmin+xmax)*.5-111.)/180.,(133.+(ymin+ymax)*.5)/180.,(ymax-ymin)/180.

    def line(g,x,y,z,text,w,h):
        for i,ch in enumerate(text):
            if ch.isspace():
                continue
            data,off,up,span=glyph(ch)
            script(g,data,'glyph',0,(x+(i+off+.5)*w,y,z+up*h),h*span,.006,mat='satin')
    return line


def panels(site,out,rows):
    g=Mesh(F)
    if len(rows)!=2:
        raise ValueError('Expected photographic left and right panel texts')
    line=letters()
    for x,lines in zip(PANELS,rows):
        y=-75.74
        z=site.point(*xy(F,x,y))
        g.box('cloth_b51d18',x,y,z-.071,10.031,.192,4.045)
        g.box('paint_8e2a21',x,y-.098,z-.018,10.031,.028,.075)
        for sign in (-1,1):
            end=x+sign*5.049
            g.box('steel',end,y+.043,z-.061,.072,.148,4.096)
            g.box('alum',end,y+.041,z+4.03,.091,.16,.056)
        for u in np.arange(-4.74,4.89,1.36):
            g.box('steel',x+u,y+.153,z-.06,.056,.056,4.001)
            g.bar('steel',(x+u,y+.19,z+2.49),(x+u,y+1.837,z+.104),.057)
            g.box('concrete',x+u,y+1.81,z-.033,.228,.41,.248)
        g.box('frame',x,y+.151,z+3.687,10.06,.052,.074)
        for u,h,text in lines:
            line(g,x+u,y-.102,z+h,text,.41,.396)
        # Faint architectural line in the lower margins, no pasted media.
        g.box('paint_c03824',x,y-.104,z+.089,9.53,.019,.037)
        for side in (-1,1):
            u=x+side*2.652
            g.box('paint_c03824',u,y-.108,z+.139,1.802,.017,.034)
            g.box('paint_c03824',u,y-.108,z+.324,1.802,.017,.036)
            for i in range(13):
                g.box('paint_c03824',u+(i-6)*.139,y-.109,z+.157,.022,.019,.173)
        for d in (-1,1):
            g.bar('paint_c03824',(x,y-.11,z+.943),(x+1.17*d,y-.111,z+.583),.036,.032)
            g.box('paint_c03824',x+d*.781,y-.106,z+.131,.031,.019,.538)
    g.save(out,'Notice_421661','TemporarySigns',note='Local optional historic transcription, NJU 421661 photo 10')


def canal(site,out,notices=None):
    topiary(out)
    g=Mesh(F)
    rng=np.random.default_rng(4517)
    # Stepped parapets, horizontally linked painted rails. The flight of
    # steps and green border behind the two boards must remain accessible.
    y=-51.193
    for a,b in [(-57.,-40.35),(-32.92,23.61),(31.19,48.6)]:
        count=round((b-a)/2.59)
        points=np.linspace(a,b,count+1)
        ps=[]
        for i,x in enumerate(points):
            z=site.point(*xy(F,x,y))
            g.box('stone',x,y,z-.29,.236,.271,1.413,taper=(.932,.96))
            g.box('ivory',x,y,z+1.071,.301,.311,.096)
            g.box('granite',x,y,z+1.151,.244,.259,.051,taper=(.67,.67))
            ps.append(np.array([x,y,z]))
        for i,(a0,b0) in enumerate(zip(ps,ps[1:])):
            for z in (.12,.53,.922):
                g.bar('frame',a0+[0.,0.,z],b0+[0.,0.,z],.054,.049)
            for j in range(1,13):
                x,y,z=a0+(b0-a0)*j/13.
                g.box('frame',x,y,z+.126,.013,.019,.805)
            u=(a0+b0)*.5
            purple=(i<4 and a>-20.) or (a<-50. and i%3==2)
            shape='prune_loropetalum' if purple else 'prune_ilex'
            g.instance(shape,u[0],-50.055,u[2]+.068,rng.random()*tau,
                       (1.179,.949,rng.uniform(.944,1.099)))
    for j,x in enumerate(np.arange(-31.08,23.51,2.36)):
        z=site.point(*xy(F,x,-67.46))
        g.instance('prune_loropetalum' if j%9 in (0,1,4,5) else 'prune_osmanthus',
                   x,-67.35,z-.026,rng.random()*tau,(1.303,1.158,rng.uniform(.967,1.49)))
    for x in [-27.43,-24.88,16.214,19.093]:
        y=-74.068
        z=site.point(*xy(F,x,y))
        g.box('paving_dark',x,y,z-.158,2.21,2.268,.341)
        g.instance('prune_loropetalum',x,y,z+.135,rng.random()*tau,1.164)
    # White spheres at both sides of the flag base pass through the apron.
    for x in [-20.89,-19.75,10.996,12.213]:
        z=site.point(*xy(F,x,-75.31))
        g.sphere('stone',(x,-75.31,z+.218),(.233,.233,.237),14,8)
    g.save(out,'FlagCourt','AxisGardens')
    if notices:
        panels(site,out,notices)
