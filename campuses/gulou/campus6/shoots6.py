"""Pendant shoots for masonry. Local wall in XZ, exterior on -Y."""
from math import sin,cos,pi,tau
from random import Random
from mathutils import Vector
from kit import Batch,COLOURS

COLOURS.update(reed='8b684a',curl='625442',dry_twig='71664e',tendril='826844',
    leaf_amber='a98e32',leaf_ivory='c6cc66',leaf_russet='9e4928',leaf_burgundy='802e25',
    leaf_gold='bb772b',leaf_green='76853d',leaf_light='859742',leaf_shade='475723',
    leaf_mid='5f752e',leaf_bronze='817236',leaf_deep='394924',leaf_vein='808947',leaf_wine='88271c')

CLUSTERS=[['leaf_green','leaf_mid','leaf_mid','leaf_light','leaf_shade','leaf_deep'],
          ['leaf_bronze','leaf_amber','leaf_mid','leaf_green','leaf_green','leaf_shade'],
          ['leaf_shade','leaf_green','leaf_mid','leaf_deep','leaf_mid'],
          ['leaf_wine','leaf_amber','leaf_burgundy','leaf_russet','leaf_bronze','leaf_gold'],
          ['leaf_bronze','leaf_light','leaf_amber','leaf_ivory','leaf_green','leaf_light']]


class Shoots:
    def __init__(self,seed):
        self.rng=Random(seed)
        self.g=Batch()
        self.total=0
        self.stems=0
        self.close=None

    def blade(self,at,scale,rake,kind,veins):
        rng=self.rng
        g=self.g
        lift=rng.uniform(-.2,.61)
        roll=rng.uniform(-.493,.475)
        uneven=rng.uniform(-.22,.27)
        wide=rng.uniform(.68,1.29)
        ca,sa=cos(rake),sin(rake)
        def V(x,y,z):
            x=x*wide*(1.+uneven*x)
            d=z+x*roll+lift*y-.327*y*y+.41*x*y
            return (at[0]+scale*(x*ca+y*sa),at[1]-scale*d,at[2]+scale*(x*sa-y*ca))
        side=[(.211,-.632,-.01),(.486,-.593,.038),(.659,-.452,.157),
              (.734,-.136,.132),(.646,-.168,.087),(.968,.273,.156),
              (.989,.381,.091),(.648,.356,-.047),(.474,.267,.049),
              (.511,.451,.137),(.418,.427,.106),(.283,.801,.141),(.234,.783,.13)]
        loop=[(0,-.437,.04),*side,(0,1.207,.012),*((-a,b,c) for a,b,c in reversed(side))]
        if not veins:loop=[loop[i] for i in (0,1,2,4,5,7,9,10,12,14,16,18,19,21,23,24,26,27)]
        v=[V(0,-.058,.273),*[V(*p) for p in loop]]
        n=len(loop)
        label=rng.choice(CLUSTERS[kind])
        self.total+=1
        if self.close is not None and veins and 4.1<at[2]<6.3 and 2.79<abs(at[0])<5.19:
            return self.close.blade(V,label)
        g.add(label,v,[(0,(i+1)%n+1,i+1) for i in range(n)])
        if veins:
            # Fine raised main vein and two laterals, in the correct fan planes.
            for j in (7,14,21):
                x,y,z=loop[j]
                g.face('leaf_vein',[V(.009,-.058,.282),V(-.012,-.058,.283),V(x*.974,y*.974,z+.017)])
        return v[1]

    def trailing(self,root,length,depth,drift,kind=0,density=.86,scale=1.,detail=False,
                 width=.007,stop=lambda x,z:False):
        """Depth increases outside the wall. One grounded stem per call."""
        g=self.g
        rng=self.rng
        p=Vector(root)
        x,y,z=p
        spacing=rng.uniform(.078,.122)*scale
        n=max(2,round(length/spacing))
        phi=rng.uniform(0,tau)
        reel=rng.randrange(max(2,int(.54*n)),n+1)
        shade=kind
        self.stems+=1
        for i in range(n):
            t=(i+1)/n
            x+=drift/n+.045*sin(i*.459+phi)+rng.uniform(-.026,.026)
            z-=length/n*(.92+.156*rng.random())
            if stop(x,z):break
            q=Vector((x,y-depth*min(1.,t*4)-.072*sin(i*.79+phi),z))
            g.rod('reed' if i>reel else 'curl',p,q,width*(1.02-.72*t),.912,4)
            if i==reel and kind!=3:shade=rng.choice((0,0,1,4))
            if i>0 and rng.random()<density:
                sign=-1 if i%2 else 1
                for s in ([sign,-sign] if rng.random()<.391 else [sign]):
                    rake=s*rng.uniform(.52,1.413)+.376*cos(phi+i*.61)
                    size=rng.uniform(.073,.128)*scale*(1.12-.38*t)
                    base=q+Vector((sin(rake)*size*1.25,-size*rng.uniform(.37,1.17),-cos(rake)*size*.99))
                    stem=self.blade(base,size,rake,shade,detail)
                    g.rod('tendril',q,stem,.0021,.67,4)
            elif detail and i and rng.random()<.341:
                # A small bare corkscrew remains on some autumn stems.
                u=q
                for j in range(1,14):
                    b=tau*j/9
                    r=.021*(1.-j/20)
                    v=q+Vector((r*(1.-cos(b))+.004*j,-.0041*j,r*sin(b)))
                    g.rod('dry_twig',u,v,.0017-j*.000059,.96,4)
                    u=v
            p=q

    def report(self):return dict(shoots=self.stems,leaves=self.total)
