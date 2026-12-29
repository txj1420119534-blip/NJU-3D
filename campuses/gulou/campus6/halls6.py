"""Reversible-on-rebuild work in the three halls flanking the court.
The input is always the SHA-checked 05 library. East and museum dimensions
are in the respective east_common design grids, before their final rotation.
"""
import sys
from math import sin,cos,tau,pi,asin
from random import Random
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector,Matrix
import joinery6 as j
from kit import Batch,Edge,COLOURS,letters

EAST=(-pi/2,1.)
WEST=(0,51/56.96)
MUSEUM=(pi,1.)
FRONT=-12.1775
HERE=Path(__file__).resolve().parent

COLOURS.update(marble_warm='dfddcf',ashlar_ivory='e9e5d9',ashlar_inlay='d5d2c6',
    tile_end='45484c',end_slate='55595a',pearl_pink='c69579',leaf_band='472643',
    use_mark='f5f1dc',lift='9a824f',pull='a99e83',relay='612219',lit='ff472d',
    extinguisher='ac2828',cerise='8a2237',linoleum='46453b',ochre_paint='b88944',
    dossier='bfac86',egg='e3d9bb',projector='45403b',board_ink='476860',
    crayon='cfcbb7',board_dust='5c7361',pale_chalk='9ba392',folio_edge='f4eedf',
    flannel='8f1724',varnish_pale='a97b4b',brick_pin='6e6555',conduit='c4bfae')


class WorkingGrid:
    """Read/write in the asset's local design grid, guarding legacy transforms."""
    def __init__(self,o,grid=EAST):
        self.ob=o
        if not np.allclose(o.matrix_world,np.eye(4),atol=.00001) or o.data.users!=1:
            raise ValueError(('Expected unique assembly space',o.name))
        self.rotation=np.array(Matrix.Rotation(grid[0],3,'Z'))*grid[1]
        self.p=np.empty((len(o.data.vertices),3),'f')
        o.data.vertices.foreach_get('co',self.p.ravel())
        self.p=self.p@np.linalg.inv(self.rotation).T

    def zone(self,a,b,check=None,complete=False):
        ids=np.flatnonzero(np.all((self.p>=a)&(self.p<=b),axis=1))
        # Never distort a triangle crossing a component boundary.
        touched=np.zeros(len(self.p),bool)
        touched[ids]=True
        edges=np.empty(len(self.ob.data.edges)*2,np.int32)
        self.ob.data.edges.foreach_get('vertices',edges)
        if complete:
            # Jamb corners intrude into the selection box. Keep only whole
            # pieces whose bounds lie inside it, including the hinge screws.
            while True:
                mixed=(touched[edges[::2]]!=touched[edges[1::2]])
                if not mixed.any():break
                touched[edges.reshape(-1,2)[mixed].ravel()]=False
            ids=np.flatnonzero(touched)
        if not len(ids) or check and len(ids)!=check:
            raise ValueError(('Expected components',self.ob.name,a,b,len(ids),check))
        if (touched[edges[::2]]!=touched[edges[1::2]]).any():raise ValueError(('Incomplete component',self.ob.name,a,b))
        return ids

    def turn(self,ids,x,y,a):
        p=self.p[ids,:2]-(x,y)
        self.p[ids,:2]=p@np.array([[cos(a),sin(a)],[-sin(a),cos(a)]])+(x,y)

    def finish(self):
        m=self.ob.data
        m.vertices.foreach_set('co',np.ascontiguousarray(self.p@self.rotation.T,'f').ravel())
        m.update()


def double_door(w,g):
    # Pull apart the continuous pane in front of the entrance. Match the
    # second half to the original and keep the letters on the purple ribbons.
    ob=lambda key:w.scene.objects['gulou_bld_east_01_'+key]
    o=WorkingGrid(ob('portal'))
    y=FRONT+.2905
    turn=pi*86/180
    ids=o.zone((-.97,-11.99,.097),(.97,-11.87,2.71),40)
    if not np.array_equal(ids,np.arange(736,776)):raise ValueError('East portal topology')
    # First light, band and centre stop, now on the viewer's left.
    for a,half in ((736,.965),(744,.936)):
        o.p[a:a+8,0]=np.where(o.p[a:a+8,0]<0,-half,-.012)
    o.p[752:760,0]-=.014
    o.turn(ids[:32],-.955,y,turn)
    o.turn(ids[32:],.955,y,-turn)
    o.finish()
    for key in ('Inscription','Inscription.001'):
        o=WorkingGrid(ob(key))
        for s in (-1,1):
            # Use the gap between characters 2 and 3 and check the mesh.
            ids=o.zone((-.46 if s<0 else 0.,-11.99,1.5),
                       (0. if s<0 else .46,-11.95,1.9))
            o.p[ids,0]+=.024*s
            o.turn(ids,.955*s,y,-s*turn)
        o.finish()
    # Fit raised portal text to the ratio of label width to portal width.
    o=WorkingGrid(ob('Inscription.002'))
    o.p[:,0]*=1.28
    o.p[:,2]=3.735+(o.p[:,2]-3.729)*1.237
    o.finish()
    z=1.4045
    k=Batch()
    k.box('clear_glass',.4885-.955,0,z,.953,.021,2.609)
    k.box('leaf_band',.474-.955,-.044,1.738,.924,.027,.558)
    k.box('steel',.014-.955,-.09,z,.016,.013,2.609)
    g.append(k,.955,y,0.,-turn)
    for s in (-1,1):
        k=Batch()
        for h in (.145,2.648):
            k.box('steel',(s*.489-s*.955),0,h,.934,.034,.065)
            k.box('bronze',0,0,h,.081,.062,.074)
        for h in (.853,1.472):
            k.rod('silvery',(-s*.884,-.085,h),(-s*.884,.061,h),.013,n=10)
        k.rod('silvery',(-s*.884,.054,.843),(-s*.884,.054,1.489),.014,n=10)
        k.box('steel',0,0,1.413,.018,.035,2.596)
        g.append(k,s*.955,y,0.,-s*turn)
    return dict(pane_deg=86,letter_width_m=round(float(np.ptp(o.p[:,0])),4))


def class_doors(w,g):
    # Open one door to the curved lecture room and the door adjacent to the
    # metering cabinet. The 03/05 metalwork must move along with the timber.
    cols={}
    for tag in ('01_rear_corridor.001','fittings_03','patina_05'):
        o=WorkingGrid(w.scene.objects['gulou_bld_east_'+tag])
        for x in ([5.371,12.279] if tag.startswith('01_') else [12.279]):
            ids=o.zone((x-.551,-1.42,.104),(x+.551,-1.151,2.233),
                       40 if tag.startswith('01_') else None,True)
            o.turn(ids,x-.521,-1.199,pi*.48)
            cols[tag+'-'+str(x)]=len(ids)
            if x==12.279 and tag.startswith('01_'):
                # Light ochre repaint on the leaf seen in A10671-15.
                mat=w.p['ochre_paint']
                mesh=o.ob.data
                mesh.materials.append(mat)
                colors={'walnut','panel'}
                selected=set(ids)
                for f in mesh.polygons:
                    if f.vertices[0] in selected and any('_'+c+'_' in mesh.materials[f.material_index].name for c in colors):
                        f.material_index=len(mesh.materials)-1
        o.finish()
    for x in (5.371,12.279):
        for z in (.32,1.078,2.005):
            g.rod('bronze',(x-.521,-1.199,z),(x-.521,-1.199,z+.107),.018,1.,9)
    return cols


def east_front(w):
    g=Batch()
    info=double_door(w,g)
    # Restrained, inset painted panels of the portico, in front of the old
    # strips. The two raised outlines have a true recess in grazing light.
    f=FRONT
    for s in (-1,1):
        x=s*1.887
        g.box('ashlar_ivory',x,f-.708,2.141,.957,.041,2.385)
        g.box('ashlar_inlay',x,f-.731,2.164,.76,.009,2.131)
        for u in (-1,1):
            g.box('ashlar_ivory',x+u*.402,f-.744,2.161,.063,.046,2.21)
            g.box('marble_warm',x+u*.372,f-.748,2.161,.013,.028,2.135)
            g.box('marble_warm',x,f-.742,2.155+u*1.081,.771,.032,.033)
        for z in (1.076,2.074,3.095):
            g.box('ashlar_ivory',x,f-.76,z,.926,.025,.025)
        for z in (1.032,3.31,3.423):
            g.box('ashlar_ivory',x,f-.728,z,.979,.107,.046)
        g.box('mahogany',s*.046,f-.248,3.044,.047,.031,.779)
        # Exposed hinge leaves and bead around lower inset panels.
        for z in (.281,1.387,2.367):
            g.rod('bronze',(s*.981,f-.239,z),(s*.981,f-.239,z+.143),.017,1.,8)
        for z in (.392,.849):
            for direction in (-1,1):
                g.box('redwood',s*.961,f-.644+direction*.256,z,.04,.039,.334)
                g.box('redwood',s*.961,f-.644,z+direction*.157,.04,.549,.033)
        # Small knock-off plates at the marble base, articulated threshold.
        for z in (.272,.356,.931,.987):
            g.box('ashlar_ivory',x,f-.724,z,.941,.055,.027)
        g.box('bronze',s*.487,f-.044,.106,.963,.029,.011)
        for z in (.042,.078):
            g.box('marble_warm',s*1.607,f-.928,z,1.621,.042,.016)
    for x in (-1.61,-.765,0,.765,1.61):
        g.box('weather',x,f-.486,.099,.004,.862,.004)
    # The old stand-alone court vanishes on linking. Carry the 100 mm rise
    # to a separate, gently falling stone apron in the asset itself.
    for i in range(-2,3):
        a=i*.946
        vs=[(a+dx,f-d,h) for d,h in ((1.986,.013),(.92,.099))
            for dx in (-.473,.473)]
        g.add('concrete' if i%2 else 'lightstone',vs+[(x,y,-.083) for x,y,h in vs],
              [(0,1,3,2),(4,6,7,5),(0,4,5,1),(1,5,7,3),(3,7,6,2),(2,6,4,0)])
    # Fired tile ends and incised flowers below the stone coping.
    for u in range(27):
        x=(u-13)*5.042/27
        z=4.359
        y=f-1.161
        g.rod('tile_end',(x,y+.056,z),(x,y-.009,z),.079,.996,14)
        g.ring('end_slate',(x,y-.012,z),.072,.006,14,(0,1,0))
        g.rod('end_slate',(x,y-.012,z),(x,y-.027,z),.015,1,9)
        for j0 in range(7):
            a=tau*j0/7
            g.rod('end_slate',(x,y-.017,z),(x+.052*cos(a),y-.017,z+.052*sin(a)),.008,.60,5)
    w.add('east','vestibule',g,'Asset east',EAST)
    return info


def east_window(w):
    g=Batch()
    # A10671-13 shows open, outward projecting timber leaves. Size only the
    # lower light, below the fixed transom. Bronze stays support the frames.
    positions=[]
    for s in (-1,1):
        for i in range(5):
            x=16.105*s+(i-2)*3.351
            for floor in (.1,3.6,7.1):
                y=5.4775
                if (i+round(floor*2)+int(s))%4==2:
                    z=floor+.813
                    a=-s*(.97+.032*i)
                    u=x+.673*s
                    openlite=Batch()
                    for dx in (-s*.022,-s*.661):
                        openlite.box('mahogany',dx,0,.737,.041,.051,1.441)
                    for h in (.037,.661,1.429):
                        openlite.box('red_sash',-s*.341,0,h,.65,.052,.043)
                    openlite.box('clear_glass',-s*.341,0,.732,.645,.013,1.374)
                    openlite.rod('brass',(-s*.588,-.037,.654),(-s*.588,-.066,.582),.012,1.,8)
                    g.append(openlite,u,y+.035,z,a)
                    g.rod('rail',(u-s*.406,y,z+.022),
                          (u-s*.432*cos(a),y+.035-s*.432*sin(a),z+.036),.012,1,7)
                    positions.append([x,z])
                # Discrete rainwater shed and light-coloured brick voussoirs.
                g.box('limestone',x,y+.086,floor+.748,1.697,.024,.052)
                for j0 in range(7):
                    g.box('weather',x+(j0-3)*.216,y+.058,floor+2.982,.009,.021,.179)
        # Downpipe at the transition from wings to hipped roof.
        for x in (7.994*s,23.947*s):
            for y,t in ((FRONT,-1),(5.4775,1)):
                g.rod('zinc',(x,y+t*.167,.125),(x,y+t*.167,9.986),.058,.847,10)
                g.rod('steel',(x,y+t*.167,9.986),(x,y+t*.646,10.311),.05,1.32,10)
                g.rod('steel',(x,y+t*.167,.125),(x,y+t*.266,.061),.062,1.2,10)
                for k in range(8):
                    z=k*1.29+.548
                    g.ring('steel',(x,y+t*.167,z),.061,.012,12)
                    g.rod('steel',(x,y+t*.021,z),(x,y+t*.156,z),.016)
        # Set back cut-outs and a king post in the high gable. The finial is
        # retained and the contrasting end-grain pegs follow the barge board.
        for y in (1.677-1.26,1.677+1.26,1.677):
            h=21.352-abs(y-1.677)*1.282
            g.box('redwood',s*7.628,y,(18.023+h)/2,.067,.134,h-18.023)
        for y in (1.677-1.21,1.677+1.21):
            g.box('redwood',s*7.632,y,18.042,.044,.387,.103)
        g.box('mahogany',s*7.639,1.677,19.228,.096,2.872,.096)
        for sign in (-1,1):
            for i in range(7):
                u=1.677+sign*(.173+i*.227)
                z=21.583-abs(u-1.677)*(.856 if sign<0 else .946)
                g.rod('pearl_pink',(s*7.54,u,z),(s*7.673,u,z),.035,.87,8)
    w.add('east','casements',g,'Asset east',EAST)
    return positions


def east_corridor(w):
    g=Batch()
    doors=class_doors(w,g)
    # A10671-15. Grey mount with brass clips, two switch lights and trip
    # handles. The surface conduit climbs the stair instead of ending at soffit.
    for x in (10.555,10.994):
        for u in (-.069,.069):
            g.box('relay',x+u,-1.511,2.604,.055,.019,.049)
            g.box('lit',x+u,-1.524,2.606,.031,.008,.021)
        for u in (-.16,.16):
            for z in (2.107,2.878):
                g.rod('brass',(x+u,-1.496,z),(x+u,-1.521,z),.011,.81,8)
    for z in (2.391,2.485):
        g.rod('conduit',(10.426,-1.369,z+.558),(10.254,-1.369,z+.558),.023,1.,8)
        g.rod('conduit',(10.254,-1.369,z+.558),(10.068,-1.126,z+.497),.022,1.,8)
        g.rod('conduit',(10.068,-1.126,z+.497),(10.068,1.496,z-.733),.022,1.,8)
    # Hydrant, extinguisher, rubber hose.
    for x in (17.831,17.569):
        g.rod('paper',(x,-1.60,.263),(x,-1.6,.418),.09,n=14)
        g.rod('steel',(x-.049,-1.616,.653),(x+.125,-1.632,.647),.018,.7,8)
        g.rod('signal',(x-.036,-1.61,.684),(x+.132,-1.647,.677),.016,.74,7)
        g.rod('rubber',(x-.013,-1.62,.619),(x-.087,-1.706,.601),.013)
        g.rod('rubber',(x-.087,-1.706,.601),(x-.124,-1.709,.278),.013)
        g.rod('ink',(x-.124,-1.709,.278),(x-.122,-1.709,.217),.013,1.92)
    # White service cabinet next to the glass fronted notice boards.
    g.box('dossier',18.164,-3.858,1.147,.77,.411,2.077)
    g.box('porcelain',18.164,-3.647,1.201,.703,.036,1.913)
    for i in range(2):
        g.box('cream',18.164,-3.61,.708+.95*i,.68,.024,.924)
        g.rod('bronze',(17.982,-3.552,.771+.95*i),(18.315,-3.552,.771+.95*i),.012,.96,8)
    for z in (.21,1.147,2.128):
        g.box('fence',18.164,-3.852,z,.782,.431,.013)
    # Dark threshold, corner CCTV and the slats of the high end light.
    for side in (-1,1):
        x=side*18.723
        g.box('coal',x,-2.687,.107,.227,1.51,.011)
        for i in range(11):
            g.box('bronze',x,-2.687+(i-5)*.129,2.594,.009,.014,.666)
        for z in (2.374,2.806):
            g.box('bronze',x,-2.687,z,.016,1.389,.012)
        x=side*16.988
        g.rod('steel',(x,-4.092,3.187),(x,-3.844,3.187),.023)
        g.box('canvas',x,-3.782,3.171,.193,.111,.099,side*-.25)
        g.rod('ink',(x,-3.77,3.171),(x-side*.12,-3.749,3.15),.038,.927,9)
    # First floor studio next to the service cabinet. Visible through one leaf.
    for n in range(4):
        g.append(j.shelving(10671+n,1.143,4,full=.69),11.132+1.139*n,4.738,.107)
    for x in (11.455,14.308):
        for y in (1.156,3.114):
            g.box('oak',x,y,.832,1.561,.875,.069)
            for s in (-1,1):
                for s1 in (-1,1):
                    g.box('walnut',x+s*.663,y+s1*.329,.46,.064,.072,.716)
            g.append(j.folio(int(180*x+y)),x-.052,y,.868,.218)
    g.append(j.aspidistra(129),14.916,-.627,.102)
    w.add('east','passages',g,'Asset east',EAST)
    return doors


def terrazzo(w):
    """Replicate A10671-15's fine, pale terrazzo with metre-space chips.

    Avoid the inherited multi-scale stain on a polished interior finish.
    Preserve the original network off the output for comparison.
    """
    m=bpy.data.materials['gulou_mat_east_ash_01']
    m.diffuse_color=(.347,.339,.318,1.)
    nodes=m.node_tree.nodes
    link=m.node_tree.links.new
    def make(t,x,y):
        n=nodes.new('ShaderNode'+t)
        n.label='06 / Terrazzo'
        n.location=x,y
        return n
    base=make('BsdfPrincipled',800,-3060)
    base.inputs['Roughness'].default_value=.285
    base.inputs['Coat Weight'].default_value=.12
    base.inputs['Coat Roughness'].default_value=.318
    link(base.outputs[0],nodes.get('Material Output').inputs['Surface'])
    xyz=make('TexCoord',-750,-3010)
    chips=make('TexVoronoi',-501,-3010)
    chips.inputs['Scale'].default_value=147.
    chips.voronoi_dimensions='3D'
    chips.distance='CHEBYCHEV'
    link(xyz.outputs['Object'],chips.inputs['Vector'])
    colors=make('ValToRGB',-168,-3010)
    link(chips.outputs['Distance'],colors.inputs[0])
    ramp=colors.color_ramp
    ramp.interpolation='EASE'
    for e,value,h in zip(ramp.elements,(.258,.323),(.65,.303)):
        e.position=value
        e.color=(h,h*.984,h*.92,1.)
    ramp.elements.new(.521).color=(.34,.33,.315,1)
    ramp.elements.new(.563).color=(.135,.132,.119,1)
    link(colors.outputs[0],base.inputs['Base Color'])
    # The floor divisions in the old corridor were 6 mm dark stripes.
    # Retain all 45 strips with finer, low-contrast polished grout.
    o=WorkingGrid(w.scene.objects['gulou_bld_east_01_corridor_fittings'])
    ids=o.zone((-18.801,-3.987,.099),(18.801,-1.414,.109),360,True)
    for group in ids.reshape(-1,8):
        p=o.p[group,:2]
        d=np.argmin(np.ptp(p,axis=0))
        if abs(np.ptp(p[:,d])-.006)>.00002:raise ValueError('Tile joint dimensions')
        o.p[group,d]=p[:,d].mean()+.35*(p[:,d]-p[:,d].mean())
        o.p[group,2]=.099+(o.p[group,2]-.10)*.26
    mesh=o.ob.data
    mesh.materials.append(w.p['weather'])
    points=set(ids)
    for f in mesh.polygons:
        if f.vertices[0] in points:f.material_index=len(mesh.materials)-1
    o.finish()
    return len(ids)//8


def lesson(g,x,y,z,seed):
    """Loose chalk sketch of a campus elevation. Positions are not an event."""
    rng=Random(seed)
    def line(p,q,stroke=.006,colour='crayon'):
        # Dry, segmented strokes. Avoid a perfectly printed drawing.
        u,v=p
        a,b=q
        n=max(1,round(((a-u)**2+(b-v)**2)**.5/.16))
        prev=(x+u,y,z+v)
        for i in range(1,n+1):
            t=i/n
            point=(x+u+(a-u)*t,y+rng.uniform(-.003,.003),z+v+(b-v)*t+rng.uniform(-.003,.003))
            g.rod(colour,prev,point,stroke*rng.uniform(.72,1.22),rng.uniform(.53,1.24),5)
            prev=point
    def draw(points,t=.006,k='crayon'):
        for a,b in zip(points,points[1:]):line(a,b,t,k)
    line((-1.77,0),(1.798,0),.005)
    line((0,-.111),(0,1.446),.004,'pale_chalk')
    for s in (-1,1):
        draw([(0,1.352),(.186*s,1.113),(.302*s,1.094),(.212*s,1.061),
              (.212*s,.847),(.309*s,.738),(.346*s,.505),(.519*s,.564),
              (.537*s,.701),(.722*s,.629),(.862*s,.68),(.937*s,.713),
              (1.006*s,.589),(1.479*s,.588),(1.601*s,.653)])
        draw([(.309*s,.738),(.826*s,.738),(.876*s,.824),(.531*s,.833),
              (.191*s,.951)],.005)
        draw([(.349*s,0),(.349*s,.514),(1.543*s,.514),(1.543*s,.025)])
        draw([(.565*s,0),(.565*s,.55),(.912*s,.55),(.912*s,.005)])
        for r in (0,1):
            for d in (.435,.64,.828,1.052,1.241,1.432):
                a=d*s
                b=r*.256+.052
                draw([(a-.041,b),(a-.041,b+.173),(a+.04,b+.173),(a+.04,b),(a-.041,b)],.004)
        for r in range(4):
            a=1.473-r*.144
            line((s*a,.516),(s*(a-.041),.586),.004,'pale_chalk')
        for r in range(8):
            a=s*(.523+r*.047)
            line((a,.69),(a-.057*s,.819),.003,'pale_chalk')
        line((.124*s,.002),(.124*s,.194))
        line((.07*s,.947),(.07*s,1.064),.004)
        for r in range(3):
            line((.209*s,.212+r*.198),(.209*s,.33+r*.198),.005)
    for z0 in (.201,.623,.817,1.064):
        line((-.202,z0),(.211,z0),.004)
    lines=[(-3.174,.866),(-2.813,.388),(-2.219,.823),(-2.576,1.169),(-3.174,.866),
           (-2.576,.488),(-2.219,.823)]
    draw(lines)
    for p,q in ((lines[0],(-3.174,.196)),(lines[2],(-2.219,.184)),(lines[5],(-2.576,-.034))):
        line(p,q,.005)
    draw([(-3.174,.196),(-2.576,-.034),(-2.219,.184)])
    for u in (2.12,2.34,2.56,2.78,3.0,3.22):
        line((u,.044),(u-.25,.781),.009,'pale_chalk')
        line((1.931,u-1.961),(3.232,u*.51-.519),.004)


def east_theatre(w):
    g=Batch()
    rng=Random(10671)
    count=0
    for base in (.1,3.6):
        lesson(g,0.,-.742,base+1.081,int(base*160))
        for x in (-2.43,-2.18,-1.663,2.586):
            g.rod('crayon',(x,-.664,base+.759),(x+.103,-.663,base+.759),.012,.92,9)
        g.box('board_dust',1.849,-.631,base+.779,.208,.091,.056)
        g.box('oak',1.849,-.631,base+.816,.206,.090,.022)
        g.append(j.clock(.221),4.118,-1.061,base+2.729,pi)
        g.append(j.folio(1958),.121,.917,base+1.)
        g.append(j.mug(),-.855,.915,base+1.)
        for s in (-1,1):
            g.box('walnut',.875*s,1.267,base+.537,.041,.071,.807)
            g.box('brass',.886*s,1.313,base+.518,.013,.028,.72)
            # Speakers facing the stepped seats.
            g.box('projector',s*4.217,-.934,base+1.978,.349,.287,.592)
            for z,r in ((base+2.108,.064),(base+1.872,.113)):
                g.rod('ink',(s*4.217,-.791,z),(s*4.217,-.764,z),r,1,18)
                g.ring('pewter',(s*4.217,-.762,z),r,.008,16,(0,1,0))
                g.rod('projector',(s*4.217,-.764,z),(s*4.217,-.744,z),r*.36,.677,10)
            for x in (1.477*s,2.628*s,3.317*s):
                g.box('oak',x,-.724,base+.709,.077,.172,.138)
        # Slide projector with two runs of surface conduit.
        g.rod('rail',(0,5.864,base+2.84),(0,5.864,base+3.298),.026,1.,8)
        g.box('projector',0,5.864,base+2.756,.553,.423,.164)
        g.rod('ink',(.121,5.671,base+2.765),(.121,5.614,base+2.765),.062,.9,14)
        g.rod('jade',(.121,5.632,base+2.765),(.121,5.606,base+2.765),.045,.84,12)
        for i in range(8):
            g.box('gray_blue',-.151+i*.026,5.65,base+2.744,.012,.009,.071)
        for i in range(8):
            rad=8.5+i*.965
            for n in range(-11,12):
                if abs(n)==5:continue
                x=n*.508
                y=(rad**2-x*x)**.5-5.086
                a=-asin(x/rad)
                z=base+i*.091
                # Book rack under desk and label on seat crest.
                u,v=x-.173*sin(a),y+.173*cos(a)
                g.box('brass',u-sin(a)*.043,v+cos(a)*.043,z+.896,.091,.009,.029,a)
                for side in (-1,1):
                    g.box('steel',u+side*.179*cos(a),v+side*.179*sin(a),z+.487,.031,.058,.538,a)
                g.box('varnish_pale',x+.21*sin(a),y-.21*cos(a),z+.672,.399,.181,.035,a)
                if rng.random()<.085:
                    g.append(j.folio(rng.randrange(999),False,rng.choice(j.COVERS)),x+.219*sin(a),y-.219*cos(a),z+.819,a+pi*.51)
                    count+=1
    w.add('east','lecture',g,'Asset east',EAST)
    return count


def layers(w,key):
    if key=='east':
        return dict(entrance=east_front(w),windows=east_window(w),leaves=east_corridor(w),books=east_theatre(w),
                    chip_floor=terrazzo(w))
    if key=='museum':
        import museum6
        return museum6.layers(w)
    if key=='west':
        import west6
        return west6.layers(w)
    raise ValueError(key)


def through(sc,grid,points,z=.10,radius=.261):
    """Test straight segments in shoulder lanes, then sample the walking floor.
    Local grid measured in metres before the final uniform transform.
    """
    M=Matrix.Rotation(grid[0],3,'Z')@Matrix.Scale(grid[1],3)
    dg=bpy.context.evaluated_depsgraph_get()
    rays=0
    ground=[]
    for (a,b),(c,d) in zip(points,points[1:]):
        v=Vector((c-a,d-b,0))
        right=Vector((d-b,a-c,0)).normalized()
        step=M@v
        for s in (-radius,0.,radius):
            for h in (.146,.539,1.048,1.619,1.849):
                start=M@(Vector((a,b,z+h))+right*s)
                first,p,_,_,o,_=sc.ray_cast(dg,start,step.normalized(),distance=step.length)
                if first:raise ValueError(('Obstruction',a,b,c,d,s,h,list(p),o.name))
                rays+=1
        for f in np.linspace(0.,1.,max(3,1+int(v.length/.052))):
            q=M@(Vector((a,b,z+.231))+v*f)
            hit,p,_,_,o,_=sc.ray_cast(dg,q,Vector((0,0,-1)),distance=.421)
            if not hit or abs(p.z-z*grid[1])>.146:raise ValueError(('Floor',list(q),p))
            ground.append(float(p.z))
    return dict(points=points,body_rays=rays,width=2*radius*grid[1],samples=len(ground),
                min_z=min(ground),max_z=max(ground))


def inspect(sc,key):
    if key=='west':
        import west6
        return west6.check(sc)
    if key in ('east','museum'):
        sys.path.insert(0,str(HERE.parent/'campus2'))
        import east_check
        result=east_check.measurements(sc,key)
        if key=='east':
            result['classroom']=through(sc,EAST,[(0,-14.115),(0,-2.707),(5.391,-2.707),(5.391,.613),(3.512,.613)])
            result['studio']=through(sc,EAST,[(5.391,-2.707),(12.331,-2.707),(12.331,1.062)])
        else:
            import museum6,staircase6
            result['entry']=museum6.physical_entrance(sc)
            result['ascent']=staircase6.test(sc)
        return result
    return {}
