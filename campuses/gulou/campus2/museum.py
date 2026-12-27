"""NJU history museum, former Nanking University library by Yang Tingbao.

The plan and northern elevation published in NJU Archives 10631 govern the
historical volume only. The rebuilt stack and 1980s/2001 library are separate.
North entrance pavement datum. Area behind the exhibits remains schematic.
"""
from math import cos, sin, pi, tau
from pathlib import Path
from random import Random
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from east_common import Plane, Parts, wall, sash, span, entrance, roof, build, label

HALF = 53.035/2
BAY = 17.260/2
FRONT = -21.390/2
BACK = -FRONT
NORTH = FRONT+3.585
SOUTH = BACK-2.340
L1 = .54
L2 = L1+3.865
L3 = L1+8.640
L4 = L1+12.415
VIEWS = {
    'museum_hero': ((.19,-75.,25.476),(0,-2.719,10.416),41.34),
    'museum_inside': ((.128,-7.978,2.019),(-.119,2.916,2.236),26.6),
    'museum_detail': ((3.263,-20.38,1.548),(.117,FRONT,2.819),40.7),
    'museum_eaves': ((-13.889,-11.684,4.108),(-9.758,-10.029,8.214),21.2),
    'museum_gallery': ((-23.16,2.312,6.283),(-11.396,-1.372,5.723),23.5),
}
LIGHTS = [
    ((x,y,3.863),36,2.082,(1,.855,.723)) for y in (-5.843,-2.853,.116,2.605) for x in (-2.,2.)
]+[
    ((x,2.416,3.638),15,.558,(1,.806,.631)) for x in (-1.835,0,1.835)
]+[
    ((s*x,y,8.372),183,2.572,(1,.889,.718)) for s in (-1,1)
    for x in (11.611,17.286,22.746) for y in (-3.063,3.481)
]


def decoration(f, u, v, h):
    """Abstract painted lintel using recessed panels and traces of stylised petals."""
    x = (u+v)/2
    reach = (v-u)/2
    f.rect('pine',u,v,h-.716,h-.081,-.224,.138)
    for z,c in ((h-.699,'lapis'),(h-.628,'jade'),(h-.176,'gold'),(h-.108,'pine')):
        f.rect(c,u,v,z-.027,z+.027,.134,.222)
    mid = h-.395
    for k,c in enumerate(('lapis','jade','gold','pine')):
        w,r = reach-.615-k*.052,.211-.028*k
        if w<.26:
            break
        poly = [(x+a,mid+b) for a,b in ((-w,0),(-w+r,-r),(w-r,-r),(w,0),(w-r,r),(-w+r,r))]
        f.prism(c,poly,.141+k*.009,.152+k*.009)
    for s in (-1,1):
        center = x+s*(reach-.493)
        for k in range(8):
            a = k*pi*.25
            pts = [(center+radius*cos(a+t),mid+radius*sin(a+t))
                   for radius,t in ((.049,0),(.131,-.298),(.208,0),(.131,.298))]
            f.prism('jade',pts,.15,.192)
            f.strip('wheat',(center+.08*cos(a),mid+.08*sin(a)),
                    (center+.161*cos(a),mid+.161*sin(a)),.014,.192,.21)
        f.prism('gold',[(center+.06*cos(a),mid+.06*sin(a)) for a in span(0,tau,12)[:-1]],.15,.214)


def glazed(f, limits, b, t, trim, tower=False):
    for i,(l,r) in enumerate(zip(limits,limits[1:])):
        clear = r-l-.307
        sill = b+(.42 if tower else 1.229)
        head = t-.718
        sash(f,(l+r)/2,clear,sill,head,round(clear/.813),False)
        f.rect('brick4',l,r,b,sill,-.414,-.044)
        f.rect('red',l,r,sill-.098,sill,-.315,.015)
        f.rect('red',l,r,head,head+.215,-.285,.085)
        decoration(f,l,r,t)
    for x in limits:
        f.rect('red',x-.101,x+.101,b,t,-.428,-.054)
        trim.rod('rail',f.point(x,b,.029),f.point(x,t-.081,.029),.18,.873,n=16)
        for z,h,w,c in ((b,.26,.231,'granite'),(b+.26,.084,.213,'carve'),
                        (t-.737,.107,.209,'jade'),(t-.631,.063,.203,'gold'),
                        (t-.566,.095,.243,'pine'),(t-.477,.077,.265,'jade')):
            trim.rod(c,f.point(x,z,.03),f.point(x,z+h,.03),w,n=12)
        for z,w,d,c in ((.459,.197,.438,'jade'),(.366,.275,.583,'pine'),
                        (.275,.317,.682,'lapis'),(.183,.385,.806,'pine')):
            f.rect(c,x-w,x+w,t-z,t-z+.095,-.273,d)
            f.rect('gold',x-w+.027,x+w-.027,t-z+.032,t-z+.052,d,d+.016)


def facade(p):
    rng = Random(1936)
    trim = Parts()
    def panel(f,half,limits,windows,key,door=False):
        holes = [(-1.021,1.021,L1,L1+3.37)] if door else []
        for x,n in windows:
            for u in [x+(i-(n-1)/2)*.887 for i in range(n)]:
                holes.append((u-.357,u+.357,L1+1.195,L1+3.043))
                sash(f,u,.714,L1+1.195,L1+3.043,2,False)
                f.rect('stone',u-.409,u+.409,L1+1.086,L1+1.193,-.403,.078)
                f.rect('granite',u-.393,u+.393,L1+.246,L1+1.068,-.023,.034)
                f.rect('stone',u-.353,u+.353,L1+.313,L1+.992,.031,.041)
        wall(f,rng,-half,half,-.686,L2,holes,.468)
        for a,b in ([(-half,-1.06),(1.06,half)] if door else [(-half,half)]):
            for z,t,d,c in ((-.593,L1+.108,.075,'stone'),(L1+.108,L1+.196,.124,'carve'),
                            (L1+3.057,L1+3.481,.085,'granite'),(L1+3.475,L1+3.547,.146,'stone'),
                            (L1+3.543,L2,.085,'stone')):
                f.rect(c,a,b,z,t,-.05,d)
        if limits[0]>-half:
            wall(f,rng,-half,limits[0],L2,8.749,thick=.439)
        if limits[-1]<half:
            wall(f,rng,limits[-1],half,L2,8.749,thick=.439)
        glazed(f,limits,L2,8.68,trim)
        f.finish(key,p)

    centers = (0,4.946,9.892,14.838)
    length = HALF-BAY
    for s in (-1,1):
        # Preserve the blank masonry at the end of each ribbon.
        for y,n in ((NORTH,-1),(SOUTH,1)):
            side = -s*n
            x = s*(HALF+BAY)/2
            f = Plane(x,y,0,n)
            limits = sorted(side*(q-length/2) for q in centers)
            windows = [(side*(c-length/2),3) for c in (2.497,7.43,12.351)]
            windows.append((side*(16.095-length/2),2))
            panel(f,length/2,limits,windows,'long_wings')
        f = Plane(s*HALF,(SOUTH+NORTH)/2,s,0)
        panel(f,(SOUTH-NORTH)/2,[-4.782,0,4.782],[(-2.667,3),(2.667,3)],'end')
        f = Plane(s*BAY,(FRONT+NORTH)/2,s,0)
        panel(f,(NORTH-FRONT)/2,[-1.7925,1.7925],[],'north_return')
        f = Plane(s*BAY,(BACK+SOUTH)/2,s,0)
        panel(f,(BACK-SOUTH)/2,[-1.17,1.17],[],'south_return')

    for y,n in ((FRONT,-1),(BACK,1)):
        f = Plane(0,y,0,n)
        panel(f,BAY,[-BAY,-2.965,2.965,BAY],[(-5.556,2),(5.556,2)],'centre',n<0)
        f = Plane(0,9.361*n,0,n)
        glazed(f,[-6.368,-3.312,3.312,6.368],L3,12.794,trim,True)
        f.finish('tower',p)
        f = Plane(6.368*n,0,n,0)
        wall(f,rng,-9.361,9.361,L3,12.922,thick=.411)
        f.finish('tower_cheek',p)
    trim.emit('painted_columns',p)
    entrance(p,FRONT,L1,True)
    steps = Parts()
    for i in range(4):
        steps.box('stone',0,FRONT-2.123+.356*i,.0675*(i+1),5.954,.357,.135*(i+1))
        steps.box('carve',0,FRONT-2.309+.356*i,.135*(i+1)-.023,6.002,.084,.048)
    steps.emit('marble_steps',p)
    roof(28.2725,25.387,NORTH-1.755,SOUTH+1.755,.6225,8.703,13.901,'wings',cut=8.227)
    roof(10.278,6.42,FRONT-1.741,BACK+1.741,0,8.702,14.143,'lower_eaves',skirt=True)
    roof(8.998,6.368,-11.129,11.129,0,12.951,19.017,'upper_eaves')


def skeleton(p):
    slabs = Parts()
    for s in (-1,1):
        for h in (L1,L2,L3):
            slabs.box('sand' if h==L1 else 'pearl',s*17.363,.617,h-.123,17.486,14.667,.246)
        # Original reading-room wings remain separate from the entrance hall.
        for y1,y2 in ((-6.756,-.657),(1.573,7.955)):
            slabs.box('ivory',s*BAY,(y1+y2)/2,(L1+L3)/2,.287,y2-y1,L3-L1)
        for y in (-.657,1.573):
            for x1,x2 in ((8.56,10.571),(11.966,16.576),(17.973,23.099),(24.493,26.081)):
                slabs.box('lime',s*(x1+x2)/2,y,(L1+L2)/2-.075,x2-x1,.209,L2-L1-.15)
            slabs.box('lime',s*17.367,y,L1+3.008,17.371,.222,1.305)
        for x in (13.413,20.967):
            slabs.box('lime',s*x,4.845,(L1+L2)/2-.075,.183,6.394,L2-L1-.15)
    for h in (L1,L3):
        slabs.box('sand' if h==L1 else 'pearl',0,0,h-.143,17.26,20.568,.286)
    # First floor slab cut out on both sides of the entry for the three flights.
    slabs.box('pearl',0,3.621,L2-.142,17.26,13.342,.284)
    slabs.box('pearl',0,-6.628,L2-.142,6.076,7.213,.284)
    slabs.box('lime',0,0,L4-.131,12.173,17.931,.262)
    for s in (-1,1):
        slabs.box('pearl',s*7.732,-6.643,L2-.142,1.797,7.225,.284)
        stairs(slabs,s)
    slabs.emit('structure',p)


def stairs(q,s):
    """Three flights per side. The plan defines the wells, treads are inferred."""
    step = (L2-L1)/24
    for i,(x,y,dx,dy) in enumerate(((4.152,-5.894,0,-.343),(4.152,-9.151,.261,0),
                                    (6.24,-8.629,0,.493))):
        for j in range(8):
            u,v = s*(x+dx*j),y+dy*j
            z = L1+step*(1+8*i+j)
            q.box('granite',u,v,z-.129,abs(dx) if dx else 1.248,abs(dy) if dy else 1.247,.258)
            a,b = u-(0 if dx else .568*s),v+(0 if dy else .546)
            q.rod('walnut',(a,b,z),(a,b,z+.818),.034)
        q.rod('oak',(a-7*dx*s,b-7*dy,z+.818-7*step),(a,b,z+.818),.054,n=8)
    for x,y,z,w,d in ((4.152,-9.125,L1+8*step,1.249,1.272),(6.24,-9.125,L1+16*step,1.248,1.271),
                      (5.072,-3.774,L2,4.147,1.716)):
        q.box('granite',s*x,y,z-.102,w,d,.204)


def gallery(p):
    """Glass exhibition vitrines, exhibits indicated by abstract sheets."""
    q = Parts()
    rng = Random(2002)
    for s in (-1,1):
        for x in (11.889,17.392,22.932):
            for y in (-3.08,3.866):
                a = x*s
                q.box('walnut',a,y,L2+.411,4.257,1.074,.822)
                q.box('oak',a,y,L2+.846,4.321,1.127,.083)
                q.box('pearl',a,y,L2+.912,4.22,1.056,.091)
                q.box('pane',a,y,L2+1.331,4.272,1.078,.023)
                for sign in (-1,1):
                    q.box('pane',a,y+sign*.523,L2+1.133,4.259,.021,.391)
                    q.box('pane',a+sign*2.117,y,L2+1.133,.023,1.05,.391)
                    q.box('gold',a,y+sign*.509,L2+1.337,4.269,.033,.046)
                    for j in (-1,1):
                        q.box('gold',a+j*2.116,y+sign*.509,L2+1.133,.044,.044,.402)
                for i in range(6):
                    u = a-1.621+.649*i
                    q.box('wine',u,y,L2+.971,.455,.646,.04)
                    q.box(rng.choice(['ivory','wheat','pearl']),u,y,L2+1.021,.422,.615,.065)
                    for j in range(6):
                        q.box('ash',u,y+.156-.061*j,L2+1.055,.289,.009,.005)
                q.box('oak',a,y,8.921,4.311,.223,.17)
                q.box('light',a,y,8.821,4.243,.158,.031)
        for x in (12.37,17.491,22.449):
            for y in (-3.921,4.538):
                q.box('oak',s*x,y,L1+.772,2.147,1.037,.112)
                for dx in (-.964,.964):
                    for dy in (-.406,.406):
                        q.box('walnut',s*x+dx,y+dy,L1+.356,.095,.09,.712)
    q.emit('display_cases',p)


def screens(q):
    """Original reliefs, inspired by the carved hardwood screens. No scanned art."""
    for s in (-1,1):
        x = 2.927*s
        q.box('walnut',x,.447,2.127,.216,4.495,3.021)
        a = x-.126*s
        q.box('wine' if s==-1 else 'wheat',a,.447,2.354,.052,3.953,1.986)
        for y in (-1.843,2.731):
            q.box('panel',x,y,2.071,.241,.136,3.173)
            q.box('black',x,y,.677,.788,.458,.248)
            for sign in (-1,1):
                q.rod('walnut',(x+sign*.31,y,.824),(x+sign*.128,y,1.72),.11,.543,n=11)
                q.rod('bronze',(x+sign*.171,y,1.117),(x+sign*.171,y,1.296),.052,n=10)
        for z in (.867,1.111,1.258,3.411,3.555,3.691):
            q.box('black',x,.447,z,.296,4.671,.08)
        # Inlaid outlines of the library's own eaves.
        f = Plane(a-.046*s,.447,-s,0)
        f.rect('velvet',-1.741,1.741,1.536,3.195,-.035,.012)
        f.rect('sand',-1.521,1.521,1.641,1.931,.011,.022)
        for u in span(-1.393,1.393,10):
            f.rect('gold',u-.013,u+.013,1.889,2.292,.02,.033)
        for width,h in ((1.63,2.313),(.672,2.667)):
            for u,v in zip(span(-width,width,18),span(-width,width,18)[1:]):
                t = h+.144*(abs(u)/width)**4
                end = h+.144*(abs(v)/width)**4
                f.strip('gold',(u,t),(v,end),.028,.037,.059)
            for k in (-1,1):
                f.strip('wheat',(k*width,h+.144),(k*width*.715,h+.299),.031,.033,.05)
            f.strip('wheat',(-width*.714,h+.294),(width*.714,h+.294),.029,.032,.046)
        # Ornamented lower rails, nail heads and a smaller carved roof.
        for z in (1.018,1.159,3.48):
            for y in span(-2.006,2.006,31):
                f.prism('oak',[(y+.028*cos(r),z+.035*sin(r)) for r in span(0,tau,8)[:-1]],.018,.047)
        for y in (-1.934,1.934):
            f.rect('walnut',y-.049,y+.049,1.256,3.413,.034,.096)
        for z in (1.398,3.33):
            f.rect('walnut',-1.94,1.94,z-.021,z+.022,.031,.084)
        for width,h in ((1.63,2.313),(.672,2.667)):
            for y in span(-width*.94,width*.94,34):
                f.strip('oak',(y,h+.139*(abs(y)/width)**4),(y*.71,h+.291),.009,.012,.027)
        q.add('gold',f.verts,f.faces)
        q.m[-len(f.slots):] = f.slots


def lobby(p):
    q = Parts()
    # Match the modern vestibule photograph rather than presume a 1936 fit-out.
    for i in range(-7,8):
        for j in range(18):
            q.box('maple',i*.745,-9.791+j*.752,L1+.004,.743,.749,.014)
    for s in (-1,1):
        x = s*3.374
        for y in (-2.529,3.177):
            q.box('black',x,y,L1+.118,.736,.733,.236)
            q.box('oak',x,y,2.348,.685,.683,3.16)
            for z,h in ((1.397,.755),(2.882,1.664)):
                for u in (-1,1):
                    q.box('maple',x+.341*u,y,z,.033,.422,h)
                    q.box('maple',x,y+.341*u,z,.422,.033,h)
            q.box('walnut',x,y,3.848,.797,.803,.114)
        q.box('walnut',x,-7.624,2.229,.236,5.021,3.428)
        q.box('oak',x,-7.624,2.251,.283,4.978,3.272)
        q.box('black',s*3.896,-1.389,L1+.015,.051,8.531,.014)
    q.box('oak',0,3.717,2.311,16.873,.392,3.544)
    q.box('sand',0,3.39,2.254,6.503,.326,3.434)
    q.box('dusky',0,3.172,2.028,4.526,.116,1.842)
    for s in (-1,1):
        q.box('velvet',s*1.941,3.103,2.048,.549,.031,1.817)
        for x in span(-.159,.159,2):
            for z in span(1.331,2.761,9):
                q.box('gold',s*1.941+x,3.079,z,.033,.017,.034)
    for z,h,d in ((.61,.141,.526),(3.224,.152,.471),(3.335,.061,.553),(3.961,.149,.554)):
        q.box('schist',0,3.494,z,6.647,d,h)
    for j,text in enumerate(('誠樸雄偉','勵學敦行')):
        for char,x in zip(text,(-1.093,-.365,.365,1.093)):
            label(p,char,x,3.096,2.381-.679*j,.933,1.)
    q.box('ivory',0,-3.164,4.154,16.83,13.96,.147)
    for i in range(10):
        y = -9.454+1.371*i
        q.box('truffle',0,y,3.989,6.664,1.036,.234)
        q.box('light',0,y+.669,4.022,6.297,.197,.038)
        for x in (-2.431,2.431):
            q.rod('steel',(x,y,3.845),(x,y,3.894),.079,n=12)
            q.rod('light',(x,y,3.837),(x,y,3.847),.061,n=12)
    for s in (-1,1):
        q.box('ivory',s*5.941,-3.157,3.961,5.087,13.892,.244)
        q.box('light',s*3.375,-3.157,4.021,.098,13.779,.052)
    # Glazed lectern to the viewer's left of the motto panel.
    for x in (-2.461,-1.925):
        for y in (2.43,2.811):
            q.box('pane',x,y,1.18,.047,.052,1.269)
    for z in (.633,.789,1.472,1.811):
        q.box('pane',-2.193,2.616,z,.677,.483,.071)
        q.box('steel',-2.193,2.377,z,.669,.012,.022)
    q.box('pane',-2.193,2.611,1.644,.637,.424,.307)
    q.box('wine',2.284,-4.109,.927,1.813,.786,.766)
    q.box('velvet',2.284,-4.109,1.331,1.838,.813,.082)
    for x in (1.691,2.328):
        q.box('ivory',x,-4.21,1.465,.271,.064,.175)
    screens(q)
    q.emit('foyer',p)


def recipe(p):
    p['light'].node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value = 1.146
    p['truffle'] = p['pearl'].copy()
    p['truffle'].name = 'gulou_mat_museum_ceil_01'
    for element,tint in zip(p['truffle'].node_tree.nodes.get('Color Ramp').color_ramp.elements,
                            ((.26,.191,.142,1),(.38,.331,.291,1))):
        element.color = tint
    p['dusky'] = p['sand'].copy()
    p['dusky'].name = 'gulou_mat_museum_panel_01'
    for element,tint in zip(p['dusky'].node_tree.nodes.get('Color Ramp').color_ramp.elements,
                            ((.185,.113,.092,1.),(.322,.231,.247,1.))):
        element.color = tint
    facade(p)
    skeleton(p)
    gallery(p)
    lobby(p)


if __name__=='__main__':
    build('museum',pi,[53.035,21.390,17.260,15.465],FRONT,
          'NJU Archives 10631, 2F dimension string, north elevation and section',recipe,VIEWS,LIGHTS)
