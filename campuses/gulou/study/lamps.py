"""A mirrored pair of three-lantern standards for the render-only lawn layer."""
from math import cos, sin, tau
from mathutils import Vector
from garden import Part, finish, place


def build():
    pole = Part()
    enamel = finish('Iron','303431')
    enamel.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = .68
    globe = finish('Opal','eee6cb')
    bulb = globe.node_tree.nodes['Principled BSDF']
    bulb.inputs['Roughness'].default_value = .32
    bulb.inputs['Emission Color'].default_value = (.92,.87,.75,1)
    bulb.inputs['Emission Strength'].default_value = .17
    stone = finish('LampBase','ada8a1',('827d70','d4d0c5'))

    def lathe(label,x,profile,n=18):
        verts = [(x+r*cos(i*tau/n),r*sin(i*tau/n),z) for z,r in profile for i in range(n)]
        faces = [(j*n+i,j*n+(i+1)%n,j*n+(i+1)%n+n,(j+1)*n+i)
                 for j in range(len(profile)-1) for i in range(n)]
        pole.add(label,verts,faces+[tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))])

    lathe(2,0,[(-.035,.29),(.06,.29),(.08,.242),(.44,.172),(.48,.161)],8)
    lathe(0,0,[(.45,.148),(.58,.148),(.59,.112),(.91,.10),(.96,.083),(1.,.097),
               (1.08,.058),(3.32,.041),(3.38,.071),(3.48,.071),(3.54,.042),(3.86,.044)])
    for side in (-1,1):
        path = [(0,3.27),(.107,3.29),(.243,3.341),(.332,3.419),(.37,3.543),(.37,3.666)]
        for (x,z),(u,h) in zip(path,path[1:]):
            pole.rod(Vector((side*x,0,z)),Vector((side*u,0,h)),.022,1.,10)
    for x,z in ((0,3.80),(-.37,3.61),(.37,3.61)):
        lathe(0,x,[(z,.038),(z+.03,.075),(z+.09,.078),(z+.115,.096)])
        lathe(1,x,[(z+.103,.072),(z+.156,.100),(z+.28,.109),(z+.41,.087),
                   (z+.55,.044),(z+.604,.008)])
    mesh = pole.mesh('Standard',[enamel,globe,stone])
    for face in mesh.polygons:
        face.use_smooth = face.material_index==1 and len(face.vertices)==4
    for side in (-1,1):
        place('Triplet_'+str(side),mesh,(side*2.91,-28.40,0))
