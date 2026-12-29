"""A separate mesh at the two low tower shoots, for close focus.
One shared UV vertex at the petiole. Finer pitch approaching the teeth.
"""
from math import sin,cos,pi,tau,exp
from random import Random

from kit import Batch,COLOURS
from lamina_fit import CORRECTIONS


def outline(t):
    # Polar radii, measured from the petiole in blade half-widths.
    # Recess, shoulder, broad side lobe, sinus, long apical lobe.
    knots=((0,.334),(.262,.474),(.526,.627),(.786,.714),
           (1.052,.731),(1.294,.714),(1.55,.747),(1.718,.839),
           (1.904,.967),(2.023,1.078),(2.15,.911),(2.258,.783),
           (2.361,.711),(2.461,.743),(2.679,.832),(2.876,.968),
           (3.025,1.110),(pi,1.247))
    for j in range(1,len(knots)):
        if knots[j][0]<t:continue
        a,b=knots[j-1]
        end,c=knots[j]
        u=(t-a)/(end-a)
        # Keep the tips of primary lobes pointed and the main sinuses rounded.
        left=knots[max(j-2,0)][1]
        right=knots[min(j+1,len(knots)-1)][1]
        p=(c-left)*.5 if j>1 else .14
        q=(right-b)*.5 if j<len(knots)-1 else .18
        if j==9:q=.102
        if j==10:p=-.129
        return b+u*p+u*u*(3*(c-b)-2*p-q)+u*u*u*(p+q-2*(c-b))
    return knots[-1][1]


class Close:
    def __init__(self):
        self.geometry=Batch()
        self.uv=[]
        self.count=0
        self.materials=set()

    def blade(self,V,name):
        u=Random(714953+self.count)
        mat='leaf_serra_'+name[len('leaf_'):]
        COLOURS[mat]=COLOURS[name]
        self.materials.add(mat)
        phase=u.uniform(-pi,pi)
        ripple=u.uniform(.032,.067)
        curl=u.uniform(-.088,.157)
        bridge=u.uniform(.104,.216)
        blush=u.uniform(-.06,.066)
        verts=[]
        faces=[]

        def pin(x,y,h):
            verts.append(V(x,y-.058,h))
            self.uv.append((.5+x/2.4,(1.558-y)/2.4))

        pin(0,0,bridge)
        lobes=[(0,0)]
        # Each tooth has a left tangent, one sharp tip and a short reverse.
        # The sinuses at the base and flanks have fewer, shallower teeth.
        half=u.randrange(17,23)
        n=half*2
        for i in range(n):
            a=pi*i/half
            j=min(i,n-i)
            inset=0 if j in (0,half) else u.uniform(-.185,.185)
            delta=u.uniform(.019,.056) if 2<=j<half-1 else .004
            lobes.append((a+inset*pi/half,delta))
        lobes.append((tau,0))
        ring=[]
        for i in range(1,n+1):
            a,tooth=lobes[i]
            b=lobes[i+1][0]
            for lerp,d in ((0.,0),(.355,.26*tooth),(.809,tooth),(.873,-.247*tooth)):
                beta=a+(b-a)*(lerp if a<pi or not lerp else 1.-lerp)
                ring.append((beta,d))
        ring.sort()
        m=len(ring)
        for k,frac in enumerate((.172,.438,.725,.902,1.)):
            for i,(a,tooth) in enumerate(ring):
                b=a if a<pi else tau-a
                swell=.037*sin(5.18*a+phase)+.021*sin(10*a-phase)
                r=frac*outline(b)*(1.+swell*sin(a)) + tooth*frac**9
                x,y=r*sin(a),-r*cos(a)
                # Continuous blade height. No triangle fan spikes on the veins.
                z=bridge*(1-frac**1.42)+blush*x*y
                z+=ripple*frac**1.55*(sin(6*a+phase)+.49*cos(10*a-phase))
                z+=.012*frac**3*sin(33*a+phase)+curl*x*x
                z+=.059*y*y+.016*(exp(-x*x*27.)-1.)
                z+=.041*sin(3*a+phase)*frac*(1-frac)
                pin(x,y,z)
                l=1+k*m+i
                r=1+k*m+(i+1)%m
                if not k:faces.append((0,r,l))
                elif (i+k)&1:faces.extend(((l-m,r-m,r),(l-m,r,l)))
                else:faces.extend(((l-m,r-m,l),(l,r-m,r)))
        if self.count in CORRECTIONS:
            dx,dy,dz,scale=CORRECTIONS[self.count]
            x,y,z=verts[0]
            verts=[(x+dx+scale*(a-x),y+dy+scale*(b-y),z+dz+scale*(c-z)) for a,b,c in verts]
        self.count+=1
        self.geometry.add(mat,verts,faces)
        return verts[0]

    def install(self,workshop):
        import bpy
        import numpy as np
        ob=workshop.add('north','lamina',self.geometry,'Tower')
        m=ob.data
        uv=m.uv_layers.new(name='Blade',do_init=False)
        loop=np.empty(len(m.loops),dtype='i')
        m.loops.foreach_get('vertex_index',loop)
        coords=np.asarray(self.uv,'f')[loop]
        uv.data.foreach_set('uv',coords.ravel())
        m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),'?'))
        # The same packed monochrome vein field drives the offline and
        # portable Blender materials. UV0 remains available for asset exchange.
        for key in sorted(self.materials):
            mat=workshop.p[key]
            nodes=mat.node_tree.nodes
            link=mat.node_tree.links.new
            def node(kind,x,y):
                ob=nodes.new('ShaderNode'+kind)
                ob.location=x,y
                return ob
            p=nodes.get('Principled BSDF')
            v=node('UVMap',-1140,230)
            v.uv_map='Blade'
            tex=node('TexImage',-914,275)
            tex.image=bpy.data.images['Garden_leaf_veins']
            tex.extension='EXTEND'
            link(v.outputs[0],tex.inputs[0])
            bump=node('Bump',-355,-183)
            bump.inputs['Strength'].default_value=.186
            bump.inputs['Distance'].default_value=.00162
            link(tex.outputs[0],bump.inputs['Height'])
            link(bump.outputs[0],p.inputs['Normal'])
            ramp=node('ValToRGB',-515,181)
            for el,pos,mul in zip(ramp.color_ramp.elements,(.283,.792),(.729,1.385)):
                el.position=pos
                el.color=(*[min(1,c*mul) for c in list(mat.diffuse_color)[:3]],1.)
            link(tex.outputs[0],ramp.inputs[0])
            link(ramp.outputs[0],p.inputs['Base Color'])
            p.inputs['Roughness'].default_value=.514
            p.inputs['Subsurface Weight'].default_value=.011
            p.inputs['Subsurface Scale'].default_value=.00037
        m.update()
        if self.count!=739:raise ValueError('Refit close shoots after changing the branch layout')
        return dict(leaves=self.count,triangles=len(m.polygons),sculpted=len(CORRECTIONS),
                    vein_field='Garden_leaf_veins')
