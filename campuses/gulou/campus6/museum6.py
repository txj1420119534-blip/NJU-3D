"""Museum. Archival A10631, VR34 and existing 05 bay and floor structure.
Build in the pre-rotation drawing grid used by campus2/museum.py.
"""
from math import pi,tau,cos,sin,hypot
from random import Random
from pathlib import Path
import bpy
from mathutils import Vector,Matrix
import numpy as np
from kit import Batch,Edge,COLOURS,letters
from halls6 import MUSEUM,WorkingGrid,through
import lions6
import joinery6 as j

F=-10.695
L=.54
H=4.405
# front edge y, back edge y, rise to finished top and full width (m)
TREAD=[(-13.788,-13.367,.149,4.561),(-13.367,-12.567,.296,6.072),
       (-12.567,-11.742,.296,6.072),(-11.742,-11.573,.427,2.051)]
MOUNTS=((-2.235,-12.147,.296),(2.371,-12.147,.296))
SCULPTURE=(.846,.846,.919)
COL='Asset museum'

COLOURS.update(malachite='25645b',lagoon='225666',azurite='193741',lacquer='42241e',
    gilt='bc9b59',brass_old='795b26',copper_old='5d4026',petal='dac69f',
    bronze_black='392f26',aged_stone_sill='a19484',ashlar_portal='e1dfd6',wall_course_damp='736859',
    wall_course_pale='b3a798',ashlar_mark='bda88c',aged_stone_side='968c81',bulb='eee9cf',
    walnut_frame='472e20',rosewood='492a20',smoked='2c2623',plinth='60412e',
    carmine='7f121c',mahogany_line='734a2e',velour='69292b',wall_print='e1d3b9',
    accession='8a2e1f',ruby='99342a',pencil_drawing='5e5540',diorama='957c58',
    bond='c8b698',newsprint='cbb897',cold_case='6f7a7c',arch_paper='e5d8b5',
    rafters='393733',credenza='6d482f',case_trim='7f6040',burnished='b29c74',
    coolstone='777572',panel_mark='907455',archive_ink='282520',film_negative='5b5249',
    wet_granite_museum='8e8a83',whitebar='f2ece3',column_pine='ba8853',column_frame='966434')


def new_steps(w):
    # Alter the four original solids and their noses in-place. Two external
    # treads, twin slabs of the landing and a narrow stone at the final sill.
    g=Batch()
    sc=w.scene
    old=WorkingGrid(sc.objects['gulou_bld_museum_01_marble_steps'],MUSEUM)
    joint=WorkingGrid(sc.objects['gulou_bld_museum_patina_05'],MUSEUM)
    if len(old.p)!=64:raise ValueError('Unrecognised stair mesh')
    for i,(a,b,z,width) in enumerate(TREAD):
        # Determine joint strips by position rather than mesh index. The
        # vertices of each strip follow their original face winding.
        y=F-2.122+i*.356
        ids=joint.zone((-2.91,y-.181,(i+1)*.135-.002),(2.91,y+.181,(i+1)*.135+.002),56,True)
        joint.p[ids,1]=(a+b)*.5+(joint.p[ids,1]-y)*(b-a-.003)/.353
        joint.p[ids,2]+=(z-.135*(i+1))-.0001
        joint.p[ids,0]*=width/5.954
        for j0 in range(2):
            t=old.p[16*i+8*j0:16*i+8*(j0+1)]
            if abs(np.max(t[:,2])-.135*(i+1)-.001*j0)>.0002:raise ValueError('Original tread order')
            t[:,0]*=(width+.008*j0)/(5.954+.048*j0)
            if j0:
                t[:,2]+=z-.135*(i+1)
                t[:,1]+=a+.021-t[:,1].mean()
                if i==2:
                    t[:,1]+=.024
                    t[:,2]-=.004
            else:
                t[:,1]=np.where(t[:,1]<t[:,1].mean(),a,b+.001)
                t[:,2]=np.where(t[:,2]>.028,z,-.065)
    old.finish()
    joint.finish()
    # Sloping kerbs flank the two treads. Do not extend into the axial route.
    for s in (-1,1):
        x=s*2.66
        for i in range(3):
            pts=[]
            for y,z in ((-13.966,.026),(-13.354,.296)):
                for dx in ((i-1)*.252-.126,(i-1)*.252+.126):
                    pts.append((x+dx,y,z))
            g.add('aged_stone_sill' if i!=1 else 'granite',pts+[(u,v,-.065) for u,v,h in pts],
                  [(0,1,3,2),(4,6,7,5),(0,4,5,1),(1,5,7,3),(3,7,6,2),(2,6,4,0)])
        g.box('aged_stone_side',s*2.061,-11.46,.094,2.067,.707,.404)
        for z in (.481,.981,1.538):
            g.box('ashlar_mark',s*2.237,-11.383,z,.912,.023,.012)
        for i in range(11):
            u=s*(1.121+i*.154)
            g.box('wall_course_damp',u,-11.381,.574,.151,.022,.38+.013*i)
    # Slab outside the workshop model gave no floor in the isolated tests.
    g.box('wet_granite_museum',0,-14.214,-.054,6.272,.872,.125)
    for i in range(11):
        g.box('joint',(i-5)*.544,-14.219,.0081,.0028,.842,.0023)
    w.add('museum','platform',g,COL,MUSEUM)


def pulley(g,x,y,z):
    # VR34 paired tulip sconces, bound in darkened metal.
    g.rod('bronze_black',(x,y,z-.143),(x,y-.084,z-.143),.104,.8,14)
    for s in (-1,1):
        u=x+s*.081
        g.rod('bronze_black',(x,y-.058,z-.162),(u,y-.205,z-.089),.026,1.,9)
        for h,r,c in ((-.139,.067,'bronze_black'),(-.116,.079,'copper_old'),
                      (-.094,.073,'bronze_black'),(-.082,.068,'gilt')):
            g.rod(c,(u,y-.205,z+h),(u,y-.205,z+h+.019),r,1.,14)
        g.ball('bulb',u,y-.205,z+.048,.076,.076,.168,16,10)
        g.rod('bulb',(u,y-.205,z+.19),(u,y-.205,z+.265),.037,.12,12)
        g.ball('brass',u,y-.205,z+.286,.009,.009,.027,8,5)
        for a in range(3):
            t=a*tau/3
            for r,h in ((.053,.151),(.029,.198)):
                g.rod('gilt',(u+.077*sin(t),y-.205+.077*cos(t),z),
                     (u+r*sin(t),y-.205+r*cos(t),z+h),.0036,.86,5)


def portal(w):
    g=Batch()
    label=WorkingGrid(w.scene.objects['gulou_bld_museum_01_Inscription'],MUSEUM)
    label.p[:,0]=label.p[:,0]*1.233-.039
    label.p[:,2]=4.213+(label.p[:,2]-4.17)*1.175
    label.finish()
    rng=Random(10631)
    for s in (-1,1):
        # Behind each gilded meander is a dark grille (no invented outlook).
        x=1.557*s
        g.box('bronze_black',x,F-.556,2.489,.401,.041,2.793)
        for u in (-1,1):
            g.box('brass_old',x+.207*u,F-.589,2.489,.022,.048,2.82)
        for i in range(6):
            z=1.104+.46*i
            for t in (-1,1):
                # Rotating half-key / stepped fret motif in A10631 m15.
                points=[(-.202,-.153),(.05,-.153),(.05,-.073),(-.05,-.073),
                        (-.05,.065),(.201,.065)]
                pts=[(x+v*t,F-.592,z+.227+h*t) for v,h in points]
                for a,b in zip(pts,pts[1:]):
                    g.rod('brass_old',a,b,.011,1.,6)
            g.box('copper_old',x,F-.594,z,.402,.021,.017)
        pulley(g,s*1.205,F-.631,2.884)
        # Threshold rub and rain stains around the white marble.
        for i in range(118):
            x=s*(1.064+i*.01344)
            z=.629+.033*sin(i*.847)+.124*sin(i*.066)+.106*rng.random()
            g.box('wall_course_pale',x,F-.663,(1.542+z)/2,.01346,.016,1.542-z)
            g.box('wall_course_damp',x,F-.671,(z+.318)/2,.01346,.009,z-.312)
        g.box('ashlar_portal',s*1.89,F-.685,1.563,1.644,.029,.073)
        # Foot of the transom, edge stops and fine screw heads.
        for dx in (.993,.91):
            g.box('lacquer',s*dx,F-.246,2.216,.031,.052,3.261)
        for z in (3.164,3.771,3.847):
            g.box('walnut_frame',s*.503,F-.24,z,.987,.044,.027)
        # Stone counter moulds on corona and a relief wheel on selected rolls.
        for i in range(0 if s<0 else 1,16):
            x=s*i*5.682/31
            y=F-1.156
            z=4.799
            g.rod('slate',(x,y+.034,z),(x,y-.011,z),.073,1.,14)
            g.ring('tile_end',(x,y-.016,z),.059,.006,14,(0,-1,0))
            for j0 in range(5):
                a=tau*j0/5
                g.rod('end_slate',(x,y-.012,z),(x+.045*sin(a),y-.013,z+.045*cos(a)),.008,.736,6)
    for i in range(4):
        z=4.497+i*.051
        g.box('ashlar_portal',0,F-.731-i*.023,z,5.574+.037*i,.053,.047)
    # Small stamp without inventing the signature of the calligrapher.
    g.box('brass',1.487,F-.731,4.058,.144,.018,.154)
    for dx in (-.049,0,.049):
        g.box('gold',1.487+dx,F-.744,4.055,.009,.01,.104)
        g.box('gold',1.487,F-.743,4.055+dx,.117,.008,.009)
    for j0 in range(5):
        for s in (-1,1):
            g.box('gold',1.473+s*.043,F-.734,4.174+.046*j0,.028,.021,.027)
    # Readable plaque headings only. Other plaques retain 05 placeholders.
    for s,z,words in ((-1,3.113,('南京大学','博物馆')),(1,2.348,('江苏省','爱国主义教育基地'))):
        x=s*2.207
        g.box('brass' if s<0 else 'marble_warm',x,F-.715,z,.626,.058,.41)
        for i,s0 in enumerate(words):
            letters(Edge(g,(0,F),(1,F)),s0,x,z+.082-.144*i,.749,.071 if len(s0)<6 else .048,
                    .097 if len(s0)<6 else .071,'ink' if s<0 else 'accession')
    # Raised lower door panel. Open half retained for access into the vestibule.
    for sign in (-1,1):
        g.box('wood',-.475+sign*.36,F-.278,.931,.039,.043,.511)
        g.box('satin',-.475,F-.279,.934+sign*.239,.728,.031,.021)
        for k in range(6):
            a=pi*k/5
            u=-.475+sign*(.086+.052*cos(a))
            v=.951+.075*sin(a)
            g.rod('satin',(u,F-.297,v),(u+.043*sign,F-.298,v+.047),.011,n=6)
    w.add('museum','portal',g,COL,MUSEUM)
    return float(np.ptp(label.p[:,0]))


def under_eaves(w):
    """Dentils, painted returns and ivory tracery of upper windows."""
    g=Batch()
    def span(g,y,h,edges,sign,tower,neck=True):
        for u,v in zip(edges,edges[1:]):
            axis=(u+v)*.5
            n=round((v-u-.307)/.813)
            width=(v-u-.307)/n
            for i in range(n):
                x=u+.1535+(i+.5)*width
                # A10631, 03. A rectangular ivory fret is visible against
                # the glass in the outer register; avoid wrapping on piers.
                for j0 in (-1,1):
                    a=x+j0*width*.147
                    z=h-1.811
                    g.box('petal',a,y-sign*.101,z,.013,.013,.741)
                    g.box('petal',x,y-sign*.101,z+j0*.371,width*.307,.014,.014)
                    g.box('petal',x+j0*width*.316,y-sign*.101,z,.011,.012,1.109)
                    g.box('petal',x+j0*width*.227,y-sign*.101,z+.006,width*.182,.011,.011)
                    g.box('petal',x,y-sign*.102,z+j0*.554,width*.647,.012,.012)
                if not tower:
                    for j0 in (-1,1):
                        g.box('petal',x+j0*.126,y-sign*.103,h-.944,.012,.012,.207)
                    g.box('petal',x,y-sign*.104,h-.872,.241,.012,.011)
            # A10631 03/04. Small petals around concentric sea-green rings.
            # Two paired tipped stems separate the rosette from the middle.
            for j0 in (-1,1):
                xx=axis+(.5*(v-u)-.505)*j0
                yy=y+sign*.224
                z=h-.392
                for r,k in ((.142,'azurite'),(.117,'malachite'),(.057,'petal')):
                    g.ring(k,(xx,yy,z),r,.012,16,(0,sign,0))
                for k in range(10):
                    a=k*tau/10
                    ax=xx+.103*cos(a)
                    az=z+.103*sin(a)
                    g.rod('petal',(ax,yy,az),(ax,yy+sign*.014,az),.013,.743,6)
                if v-u>2.724:
                    for t in (-1,1):
                        p=(xx-.157*j0,yy,z+.082*t)
                        for k in range(1,16):
                            b=k/15.
                            q=(xx-(.157+.54*b)*j0,yy,z+t*(.082+.072*sin(b*6.8)))
                            g.rod('malachite',p,q,.024,1.,6)
                            p=q
            # Woven fillets between the end medallions in each bay.
            length=v-u-2.02
            if length>.65:
                for j0 in range(max(3,round(length/.13))):
                    a=axis-length*.488+(j0+.433)*length/max(3,round(length/.13))
                    g.box('malachite',a,y+sign*.188,h-.391,.054,.013,.138)
                    g.rod('gilt',(a-.029,y+sign*.194,h-.4),(a+.021,y+sign*.194,h-.336),.006,.935,6)
                for z in (.315,.468):g.box('lagoon',axis,y+sign*.189,h-z,length+.109,.014,.016)
        for x in edges:
            for j0,(rise,out,r) in enumerate(((.405,.481,.067),(.317,.594,.076),(.21,.714,.083))):
                yy=y+sign*out
                z=h-rise
                for t in (-1,1):
                    u=x+t*(.146+.027*j0)
                    g.rod('malachite',(u,yy,z),(u,yy+sign*.086,z),r,1.,12)
                    g.ring('petal',(u,yy+sign*.088,z),r*.84,.007,14,(0,sign,0))
                    lions6.curl(g,'gilt',u,yy+sign*.086,z,(1,0,0),(0,sign,0),r*.65,.006,t,.98)
            # Turned painted collar at neck of column.
            if not neck:continue
            for i in range(16):
                a=i*tau/16
                g.rod('gilt',(x+.177*cos(a),y+sign*(.029+.177*sin(a)),h-.813),
                      (x+.213*cos(a),y+sign*(.029+.213*sin(a)),h-.712),.011,.521,6)
            for z in (.821,.914):
                g.ring('lagoon',(x,y+sign*.029,h-z),.167,.017,20)
        # The dark soffit rafter tails have small white tips in A10631-04.
        length=edges[-1]-edges[0]
        n=round(length/.171)
        for i in range(n):
            x=edges[0]+length*(i+.5)/n
            width=1.731 if not tower else 1.765
            h1=h+.097*(abs(2*(i+.5)/n-1)**5)
            g.rod('azurite',(x,y+sign*.579,h1-.071),(x,y+sign*(width-.097),h1-.218),.037,.878,7)
            g.rod('petal',(x,y+sign*(width-.105),h1-.216),(x,y+sign*(width-.063),h1-.222),.033,.939,8)
    for s in (-1,1):
        span(g,s*10.695,8.68,[-8.63,-2.965,2.965,8.63],s,False)
        span(g,s*9.361,12.794,[-6.368,-3.312,3.312,6.368],s,True)
        for t in (-1,1):
            span(g,8.355 if s>0 else -7.11,8.68,sorted(t*(8.63+4.946*i) for i in range(4)),s,False)
        cheek=Batch()
        for edges in ((-10.695,-7.11),(8.355,10.695)):
            span(cheek,-s*8.63,8.68,edges,-s,False,False)
        span(cheek,-s*26.5175,8.68,(-4.1595,.6225,5.4045),-s,False)
        g.append(cheek,a=pi/2)
    # The inscriptions keep the gilding of 05. Under the eaves only, replace
    # the self-luminous yellow lines with non-emitting mineral pigments.
    for ob in w.scene.objects:
        if not ob.name.startswith('gulou_bld_museum_01_') or ob.type!='MESH':continue
        if ob.name.split('_01_')[1].split('.')[0] not in (
                'long_wings','end','north_return','south_return','centre','tower','painted_columns'):continue
        for i,m in enumerate(ob.data.materials):
            if m.name=='gulou_mat_museum_gold_01':ob.data.materials[i]=w.p['petal']
    w.add('museum','tracery',g,COL,MUSEUM)


def physical_entrance(sc):
    """Check the actual walking surface. Each sample must hit the asset itself."""
    dg=bpy.context.evaluated_depsgraph_get()
    def down(x,y):
        r=sc.ray_cast(dg,Vector((-x,-y,1.212)),Vector((0,0,-1)),distance=1.51)
        if not r[0]:raise ValueError(('Missing pavement',x,y))
        return r[1].z
    # The old library contains an inward door on one side only.
    trace=[(float(y),down(.458,y)) for y in np.linspace(-14.527,-9.71,427)]
    jumps=np.diff([q[1] for q in trace])
    ids=np.flatnonzero(np.abs(jumps)>.042)
    if len(ids)!=4 or (jumps[ids]<.07).any() or jumps.max()>.177:
        raise ValueError(('Riser',[(trace[i],trace[i+1]) for i in ids]))
    hits=[]
    for x in (.177,.455,.741):
        for z in (1.043,1.576,1.923,2.298):
            ok,p,_,_,o,_=sc.ray_cast(dg,Vector((-x,14.05,z)),Vector((0,-1,0)),distance=6.418)
            if ok:raise ValueError(('Museum door',p[:],o.name))
            hits.append((x,z))
    contact=[]
    for s,(x,y,h) in enumerate(MOUNTS):
        # Test just outside each of the four carved feet.
        for dx in (-.358,.358):
            for dy in (-.379,.379):
                z=down(x+dx,y+dy)
                if abs(z-h)>.016:raise ValueError(('Lion support',x+dx,y+dy,z))
                contact.append(z)
    return dict(risers=np.round(jumps[ids],4).tolist(),foot_samples=len(trace),
            clear=len(hits),adjacent=contact,sculptures=projected(sc))


def projected(sc):
    # All vertices of both finished sculptures. This includes the trim,
    # mouldings and toe tips. The ranges are a shape fit, not survey error.
    from museumfit6 import CAMERA, SILHOUETTES, project
    checks={}
    for side,outline in SILHOUETTES.items():
        obs=[]
        for layer in ('','_trim'):
            obj=sc.objects['gulou_bld_museum_guard_'+side+layer+'_06']
            obs.append(WorkingGrid(obj,MUSEUM).p)
        q=np.concatenate(obs)
        t=project(CAMERA,q)
        rect=np.r_[t.min(0),t.max(0)]
        checks[side]=dict(range_px=np.round(rect,2).tolist(),error_px=np.round(rect-outline,2).tolist(),
                sole_z=round(float(q[:,2].min()),5))
        if np.max(np.abs(rect-outline))>13 or abs(q[:,2].min()-.296)>.004:
            raise ValueError(('VR34 lion',side,rect))
    return checks


def layers(w):
    import exhibits6,staircase6
    new_steps(w)
    lions={}
    for i,origin in enumerate(MOUNTS):
        lions[str(i)]=lions6.pair(w,-1+2*i,origin,scale=SCULPTURE)
    paper=portal(w)
    awning(w)
    under_eaves(w)
    exhibits6.gallery(w)
    stairs=staircase6.rebuild(w)
    exhibits6.vestibule(w)
    return dict(guards=lions,letterspan=paper,stairs=stairs)


def match(sc,path,width,spp):
    """Render the chosen crop by optical shift. No pixels are warped."""
    from district import shoot
    from kit import Palette
    from museumfit6 import CAMERA
    x,y,z,a,b,c,f=CAMERA
    r=Vector((cos(a),-sin(a),0))
    d=Vector((sin(a)*cos(b),cos(a)*cos(b),sin(b)))
    u=r.cross(d).normalized()
    m=Matrix([r*cos(c)-u*sin(c),r*sin(c)+u*cos(c),-d]).transposed().to_4x4()
    m.translation=Vector((x,y,z))
    prev=sc.camera
    cam=bpy.data.cameras.new('VR34 study')
    cam.lens=f*5376/2048
    cam.sensor_width=36.
    cam.sensor_fit='HORIZONTAL'
    cam.shift_x=-.0625
    cam.shift_y=.0625
    ob=bpy.data.objects.new('VR34 study',cam)
    sc.collection.objects.link(ob)
    ob.matrix_world=Matrix.Rotation(pi,4,'Z')@m
    sc.camera=ob
    garden=bpy.data.collections['Garden museum']
    flag=garden.hide_render
    garden.hide_render=True
    base=Batch()
    base.box('concrete',0,13.8,-.118,40.,24.,.213)
    floor=base.build('Studio | datum',Palette('studio'),sc.collection)
    shoot(sc,path,width,width,spp)
    sc.camera=prev
    garden.hide_render=flag
    bpy.data.objects.remove(floor,do_unlink=True)
    bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.cameras.remove(cam)


def awning(w):
    """VR34 and A10631 15. Move the short ridge end curls inwards and
    give the two opposing dragon heads a profile visible through the arch.
    Preserve all original faces. The tiny carvings are an interpretation.
    """
    for part,length,first,count in (('ridge',3616,2728,444),('roll',3566,3534,16)):
        old=WorkingGrid(w.scene.objects['gulou_bld_museum_01_01_roof_awning_'+part],MUSEUM)
        if len(old.p)!=length:raise ValueError(('Unknown awning',part))
        for i,s in enumerate((-1,1)):
            q=old.p[first+i*count:first+(i+1)*count]
            if abs(q[:,0].mean()-s*2.63)>.106 or np.ptp(q[:,2])<.04:
                raise ValueError(('Unexpected ridge pieces',part,i))
            q[:,0]=.055+s*1.503+(q[:,0]-s*2.6952)*.871
            q[:,1]-=.047
            q[:,2]=5.21+(q[:,2]-5.123)*1.208
        old.finish()
    COLOURS.update(slate_blue='343637',slate_tip='484441',slate_incision='28272a',worn_tip='8b7958')
    g=Batch()
    for s in (-1,1):
        # Local x runs toward the centre. The eye and crest are in front
        # of the scroll. The jaw sits in the notch above the tile.
        a=.055+1.503*s
        def f(x,y,z):return (a-s*x,-11.27-y,5.156+z)
        def bulb(k,x,y,z,rx,ry,rz):
            g.ball(k,*f(x,y,z),rx,ry,rz,14,9)
        def stroke(k,p,r,reduce=1.):
            lions6.curve(g,k,[f(*u) for u in p],r,reduce,9)
        bulb('slate_blue',-.061,.019,.155,.174,.097,.169)
        bulb('slate_blue',-.095,.01,.041,.212,.146,.095)
        bulb('slate_tip',-.106,.022,.325,.106,.077,.216)
        bulb('slate_tip',-.096,.024,.488,.128,.087,.133)
        bulb('slate_blue',.038,.063,.172,.153,.102,.105)
        bulb('slate_blue',.059,.02,.052,.129,.113,.081)
        stroke('slate_tip',[(.076,.048,.119),(.201,.052,.165),(.282,.052,.221)],.079,.86)
        bulb('slate_tip',.284,.052,.222,.047,.076,.063)
        bulb('slate_incision',.286,.123,.223,.024,.014,.019)
        stroke('slate_blue',[(.089,.045,.072),(.174,.049,.036),(.249,.053,.031),
              (.329,.052,.066)],.05,.71)
        for i in range(4):
            u=.174+.036*i
            t=.073+.586*(u-.174)
            g.rod('petal',f(u,.054,t+.025),f(u-.006,.062,t-.033),.017,.49,7)
        for h in (.044,.128):
            sign=1 if h>.1 else -1
            bulb('slate_incision',.065,h,.226,.052,.034,.047)
            g.ring('worn_tip',f(.065,h+.022*sign,.226),.038,.008,18,(0,1,0))
            bulb('slate_tip',.081,h+.031*sign,.237,.012,.012,.012)
        for j0 in range(3):
            stroke('slate_tip',[(.064,.13,.219-j0*.049),(-.026,.152,.168-j0*.037),
                  (-.099,.147,.206-j0*.042),(-.201,.098,.184-j0*.036)],.015,.46)
        for x,z,rr in ((-.092,.49,.097),(-.071,.321,.068),(-.17,.112,.061)):
            lions6.curl(g,'slate_incision',*f(x,.118,z),(1,0,0),(0,-1,0),rr,.017,s,1.512)
            lions6.curl(g,'worn_tip',*f(x,.133,z),(1,0,0),(0,-1,0),rr*.814,.006,s,1.328)
        stroke('slate_blue',[(-.049,.004,.227),(-.221,.006,.142),(-.289,.006,.154),(-.333,.007,.22)],.052,.716)
        for j0 in range(4):
            stroke('slate_tip',[(-.303,.006,.165),(-.321+j0*.019,.006,.229+j0*.017)],.014,.724)
        for i in range(8):
            u=i/7.
            bulb('slate_tip',-.31+.223*u,.053,.125+.224*u**2,.037,.038,.029)
        # Splayed side fillet and the terminating disk.
        for z,d,k,r in ((.003,.011,'slate_blue',.061),(.093,.029,'slate_tip',.054),
                        (.153,.035,'slate_incision',.028)):
            stroke(k,[(-.133,d,z),(-.683,d,z+.062),(-1.276,d,z+.143)],r,.974)
        g.rod('slate_tip',f(-1.296,.019,.226),f(-1.307,.093,.226),.061,.93,12)
        g.ring('slate_incision',f(-1.307,.097,.226),.044,.009,16,(0,-1,0))
    w.add('museum','dragons',g,COL,MUSEUM)
