"""Original clothed adult background figures. Meshes are in metres.

Each interchangeable part is in its joint's local frame. World-space limb
bases are solved by gait.py. Profiles run bottom to top; X faces forwards.
A slight overlap at cuffs and knees keeps the seams closed when flexed.
"""
from math import tau, pi, sin, cos
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'campus'))
from mesh import Mesh


OUTFITS=(
    # outer layer, trousers, shirt, bag, footwear, hair, face, long hair, hood
    ('323e54','302f34','d8d4c7','6b4434','cfcfca','241f1c','bb805e',False,False),
    ('c8b79f','445265','72302f','222426','ede9df','29231f','cc946c',True,False),
    ('84534d','272a28','ece3d5','454837','dddace','16171c','d49b73',False,True),
    ('c0c0b8','34465e','333633','536374','805039','28211c','c59372',False,True),
    ('344e43','63534d','e2d8cc','ae704b','323134','18171a','e5b594',True,False),
    ('a77b47','333940','e5ebe9','26252c','d4ccbc','231b19','946044',False,False),
)


def rings(m,mat,rows,steps=12):
    """Smooth connected oval sections (z, x, rx, ry[, y])."""
    polygons=[]
    vertices=[]
    for j,row in enumerate(rows):
        z,x,rx,ry,*y=row
        for k in range(steps):
            a=tau*k/steps
            vertices.append((x+rx*cos(a),(y[0] if y else 0.)+ry*sin(a),z))
            if j:
                u=(j-1)*steps+k
                v=(j-1)*steps+(k+1)%steps
                polygons.extend([(u,v,v+steps),(u,v+steps,u+steps)])
    t=(len(rows)-1)*steps
    for k in range(1,steps-1):
        polygons.extend([(0,k+1,k),(t,t+k,t+k+1)])
    m.batch(mat,np.asarray(vertices),np.asarray(polygons),True)


def capsule(m,mat,centre,radii,n=12):
    m.sphere(mat,centre,radii,n=n,m=max(4,n//2))


def tube(m,mat,a,b,r,s=None,n=9):
    m.tube(mat,a,b,r,r if s is None else s,n=n)


def outfit(m,i,joint):
    coat,jeans,base,bag,shoe,hair,face,long,hood=OUTFITS[i%len(OUTFITS)]
    # Neutral textile albedos. No metallic paint or proprietary character assets.
    coat,jeans,base,bag,shoe,hair,face=['cloth_'+v for v in (coat,jeans,base,bag,shoe,hair,face)]
    seam='cloth_28232a'
    pale='cloth_dcdad2'
    left=1 if joint[:1]=='L' else -1
    tag=joint[1:]
    if joint=='body':
        # Tailored jacket, inner layer, collar, cuffs and a narrow rolled hem.
        rings(m,jeans,[(-.073,-.002,.084,.126),(-.018,-.009,.112,.164),(.09,.002,.101,.154)],16)
        rings(m,coat,[(-.016,-.004,.129,.174),(.018,.001,.123,.175),
              (.042,-.004,.127,.169),(.099,.004,.119,.161),(.162,.0,.108,.148),
              (.257,.009,.116,.165),(.334,.019,.121,.18),(.414,.008,.122,.188),
              (.468,.002,.106,.198),(.49,.0,.104,.183),(.515,.0,.091,.137),
              (.535,.006,.076,.08)],20)
        rings(m,coat,[(-.012,-.003,.13,.177),(.002,-.003,.132,.18),(.014,-.003,.128,.177)],18)
        rings(m,face,[(.49,.023,.058,.065),(.545,.021,.059,.064),(.614,.028,.062,.063)],12)
        rings(m,base,[(.509,.019,.082,.111),(.535,.016,.077,.086),(.551,.016,.072,.078)],16)
        for l in (-1,1):
            tube(m,coat,(.136,l*.014,.352),(.081,l*.076,.515),.017,.024)
            tube(m,coat,(.077,l*.077,.52),(-.052,l*.068,.549),.024,.017)
        for j,(v,w) in enumerate(zip([.017,.172,.30,.404],[.127,.111,.136,.131])):
            capsule(m,seam,(w,-.006,v),(.0065,.006,.0065),8)
        if hood:
            rings(m,coat,[(.403,-.098,.039,.071),(.45,-.086,.084,.136),
                            (.536,-.068,.1,.146),(.562,-.065,.063,.099)],15)
            for y in (-.05,.05):
                tube(m,pale,(.092,y,.52),(.14,y*.71,.356),.0034)
        if i!=4:
            # Two-piece backpack and straps following the shoulders and ribs.
            rings(m,bag,[(.087,-.166,.058,.105),(.113,-.166,.086,.131),(.208,-.158,.1,.145),
                          (.342,-.155,.092,.141),(.424,-.141,.074,.128),(.461,-.121,.039,.071)],16)
            rings(m,bag,[(.119,-.225,.037,.086),(.144,-.217,.067,.105),
                         (.234,-.208,.069,.115),(.262,-.201,.036,.085)],14)
            for l in (-1,1):
                path=[(-.139,l*.084,.436),(-.065,l*.103,.505),(.018,l*.122,.53),
                      (.092,l*.127,.434),(.112,l*.122,.339),(.074,l*.149,.222),(-.118,l*.119,.123)]
                for a,b in zip(path,path[1:]):
                    tube(m,bag,a,b,.019,.02,n=8)
            tube(m,seam,(-.256,-.074,.229),(-.256,.074,.229),.004)
        else:
            tube(m,bag,(.061,.137,.496),(.125,.081,.354),.012)
            tube(m,bag,(.125,.081,.354),(.087,-.163,.098),.012)
            rings(m,bag,[(-.084,.029,.067,.046,-.18),(-.015,.022,.136,.062,-.19),
                         (.084,.026,.118,.053,-.178)],12)
    elif joint=='head':
        rings(m,face,[(-.009,.033,.038,.038),(.013,.041,.05,.053),
              (.047,.018,.078,.07),(.091,.013,.084,.079),(.136,.002,.089,.082),
              (.177,-.003,.08,.072),(.21,-.009,.057,.054),(.217,-.011,.036,.038)],18)
        rings(m,hair,[(.061,-.062,.038,.064),(.118,-.033,.082,.086),(.14,-.018,.106,.093),
             (.175,-.007,.112,.089),(.209,-.006,.094,.074),(.235,-.002,.054,.044),
             (.238,.001,.021,.024)],18)
        # Cheek silhouette, nose bridge, ears, eyes and brow planes.
        rings(m,face,[(.067,.091,.008,.014),(.076,.101,.018,.015),
              (.083,.102,.016,.012),(.117,.092,.006,.009)],9)
        lip='cloth_8e5148'
        tube(m,lip,(.092,-.016,.049),(.092,.016,.049),.0027,.0027)
        for l in (-1,1):
            capsule(m,face,(.002,l*.079,.073),(.016,.014,.028),10)
            capsule(m,seam,(.091,l*.029,.103),(.003,.008,.0037),8)
            tube(m,hair,(.091,l*.016,.118),(.083,l*.047,.121),.0032,.0027)
            tube(m,hair,(.002,l*.074,.086),(.053,l*.05,.159),.012,.021)
        if long:
            rings(m,hair,[(-.185,-.154,.012,.022),(-.144,-.156,.036,.041),
                 (-.03,-.151,.044,.047),(.08,-.104,.051,.061),(.147,-.07,.036,.047)],12)
            capsule(m,seam,(-.113,0,.085),(.054,.047,.031))
    elif tag=='Thigh':
        rings(m,jeans,[(-.473,.004,.037,.044),(-.442,.006,.062,.058),
             (-.4,.007,.067,.063),(-.367,.006,.062,.061),(-.243,.011,.075,.074),
             (-.129,.004,.086,.078),(-.055,-.004,.1,.086),
             (.024,-.011,.084,.073),(.043,-.019,.059,.058)],15)
    elif tag=='Calf':
        rings(m,jeans,[(-.454,-.007,.043,.045),(-.418,-.004,.05,.051),
             (-.392,-.011,.049,.052),(-.351,-.008,.051,.05),(-.281,-.014,.055,.052),
             (-.199,-.016,.061,.059),(-.135,-.019,.067,.062),
             (-.061,-.004,.061,.057),(-.018,.004,.062,.058),(.024,.004,.048,.051)],14)
        rings(m,jeans,[(-.429,-.005,.055,.05),(-.415,-.006,.057,.052),(-.398,-.007,.051,.052)],12)
    elif tag=='Shoe':
        rings(m,pale,[(-.088,.055,.116,.04),(-.082,.054,.127,.051),
                             (-.066,.056,.13,.051),(-.061,.055,.124,.049)],16)
        rings(m,shoe,[(-.067,.056,.129,.051),(-.041,.05,.126,.053),
                      (-.023,.04,.103,.05),(.002,.01,.073,.048),(.023,-.008,.047,.043)],16)
        for n in range(3):
            tube(m,pale,(.055+.016*n,-.026,-n*.009),(.05+.016*n,.026,-n*.009),.0024)
    elif tag=='Sleeve':
        rings(m,coat,[(-.34,0.,.045,.047),(-.304,-.003,.058,.057),
              (-.231,.004,.056,.054),(-.13,.003,.064,.067),
              (-.037,0,.068,.071),(.004,.003,.064,.066),(.037,.004,.037,.041)],13)
    elif tag=='Wrist':
        rings(m,coat,[(-.252,0.,.042,.039),(-.21,-.004,.048,.044),
             (-.185,.002,.045,.046),(-.139,-.004,.046,.048),(-.059,.001,.054,.052),
             (-.013,.002,.055,.054),(.019,.0,.049,.051)],12)
        rings(m,base,[(-.267,0,.037,.035),(-.24,0,.045,.041),(-.222,.002,.047,.043)],12)
        rings(m,face,[(-.387,.031,.018,.016),(-.354,.016,.038,.023),
            (-.309,.006,.036,.02),(-.272,.002,.025,.022),(-.22,0,.026,.022)],10)
        tube(m,face,(.026,-left*.009,-.308),(.051,-left*.012,-.344),.01,.012)
    else:
        raise KeyError(joint)
    return m


def save(path,i,joints):
    for name in joints:
        outfit(Mesh(),i,name).save(path,f'Walker{i}_{name}','Pedestrians',
                                  prototype=True,note='Background adult · procedural geometry')
