"""The three post-war reading/library blocks. See NJU Archives 10631, W67, VR35.
The museum and its historical roof remain in museum.blend.
"""
from kit import Edge,edges,rectangle,letters
from towers import bay


def library(g,t,b):
    # West-facing entrance. Dimensions measured in the rotated OSM frame.
    # Main block faces west. Its central opening actually leads to the vestibule.
    west = -43.3
    axis = 3.94
    g.box('weather',-30.95,axis,9.68,24.70,82.96,9.96)
    g.box('concrete',-30.95,axis,.144,24.7,82.96,.71)
    for sign in (-1,1):
        g.box('plaster',-30.95,axis+sign*24.77,2.60,24.70,33.42,4.23)
    g.box('porcelain',-25.18,axis,2.60,13.14,16.32,4.23)
    main=Edge(g,(west,45.42),(west,-37.54))
    det=Edge(t,(west,45.42),(west,-37.54))
    mid=main.length/2
    # Twenty-five bays; each of the top three floors has a blind and two louvres.
    # Depth, blades and sill ledges survive side views and raking light.
    width=3.254
    for i in range(-12,13):
        u=mid+i*width
        main.box('white',u-width*.5,.202,9.56,.122,.73,10.45)
        if i%2==0:
            main.box('white',u-width*.5,.61,9.86,.098,.29,10.22)
        if abs(i)>=3:
            bay(main,u,2.64,2.73,1.65,3,'glass','silvery',.16,True)
            if i%3==1:
                main.box('tin',u+.63,.364,1.13,1.08,.69,.61)
                det.box('rail',u+.64,.718,1.14,.84,.041,.43)
                for v in range(6):
                    det.box('silvery',u+.64,.759,.953+v*.071,.85,.064,.022)
        for j in range(3):
            z=6.47+j*3.35
            main.box('concrete',u,.014,z,1.43,.118,2.89)
            for s in (-1,1):
                x=u+s*1.139
                main.box('steel',x,.09,z,.82,.19,2.86)
                main.box('white',u+s*.712,.238,z,.113,.615,2.96)
                for a in range(28):
                    det.box('white',x,.329,z-1.30+a*.0965,.811,.255,.046)
    main.box('white',mid+12.5*width,.232,9.56,.13,.69,10.45)
    for z in (4.63,7.99,11.34,14.69):
        main.box('porcelain',mid,.17,z,83.12,.531,.51)
    main.box('white',mid,.188,15.32,83.24,.63,1.33)
    main.box('silvery',mid,.26,16.04,83.31,.76,.143)
    # Central light canopy, vestibule and two side screens. The two doors are open.
    main.box('steel',mid,1.43,5.17,16.91,4.31,.61)
    main.box('silvery',mid,1.54,5.42,17.13,4.55,.32)
    main.box('white',mid,1.61,5.73,17.26,4.68,.39)
    for s in (-1,1):
        main.box('steel',mid+s*7.7,1.43,2.66,.76,3.64,4.54)
        main.box('glass',mid+s*7.68,3.277,2.66,.85,.097,4.49)
        bay(main,mid+s*5.03,2.68,4.58,4.43,4,'glass','silvery',2.88,True)
        main.box('lightstone',mid+s*2.39,3.29,1.91,.25,.61,2.91)
        main.box('silvery',mid+s*2.165,2.54,1.87,.066,1.53,2.88)
        main.box('lampglass',mid+s*4.38,3.01,4.846,.57,.4,.06)
    main.box('glass',mid,2.881,4.138,5.42,.16,1.45)
    main.box('lightstone',mid,3.29,3.36,5.06,.61,.25)
    main.box('lampglass',mid,3.01,4.846,.57,.4,.06)
    main.box('granite',mid,-1.97,.379,15.94,11.68,.228)
    for j in range(3):
        main.box('granite',mid,4.06+j*.375,.207-.082*j,16.50+.24*j,.49,.482-.164*j)
    for u in (-5.81,5.81):
        main.box('wood',mid+u,-4.08,1.005,3.42,1.39,1.036)
        main.box('white',mid+u,-4.08,1.57,3.58,1.5,.115)
    for x in range(-3,4):
        main.box('zinc',mid+1.835*x,-11.516,2.57,.101,.224,4.24)
    for z in (4.59,):
        for j in range(4):
            main.box('lampglass',mid,-1.12-2.6*j,z,10.72,.23,.059)
    letters(det,'圖書館',mid,6.73,.791,1.34,width)
    # South and east faces. Central-stack link is a raised bridge, not infill.
    for i,e in enumerate(edges(g,rectangle(24.7,82.96,-30.95,axis))[:3]):
        count=round(e.length/3.63)
        for j in range(4):
            for k in range(count):
                u=(k+.5)*e.length/count
                if i==1 and -4<axis-41.48+u<1.1 and j==1:continue
                bay(e,u,2.76+j*3.47,2.64,2.14,3,'glass','zinc',.13)
            e.box('porcelain',e.length/2,.17,4.11+j*3.47,e.length+.33,.62,.27)
        e.box('white',e.length/2,.1,15.32,e.length+.28,.45,1.29)
    # Roof service terrace and twin banks of HVAC. A10631 overhead.
    g.box('concrete',-30.95,axis,14.734,24.75,82.96,.174)
    for j in range(-3,4):
        g.box('basalt',-26.71,axis+j*8.68,15.37,13.42,7.56,1.09)
        for k in range(9):
            t.box('zinc',-32.85+1.53*k,axis+j*8.68,15.944,.105,7.45,.114)
    for j in range(-7,8):
        y=axis+j*4.64
        g.box('silvery',-39.17,y,15.57,3.1,2.41,1.54)
        for s in (-1,1):
            t.rod('rail',(-39.17+s*.71,y,16.31),(-39.17+s*.71,y,16.47),.615,n=14)
    # Narrow elevated link to the stack block.
    for z in (4.16,7.42):
        g.box('concrete',-11.37,-.62,z,14.66,4.11,.27)
    for side in (-1,1):
        g.box('glass',-11.37,-.62+side*1.78,5.77,14.58,.16,3.12)
        for j in range(9):
            g.box('white',-17.825+j*1.61,-.62+side*1.91,5.77,.13,.26,3.12)
    # Rear reading block, southern book stacks and the neck connecting them.
    for index,(x,y,w,d,layers) in enumerate([(11.59,-9.58,31.28,25.34,5),(9.65,-37.5,67.06,15.65,6),
                                             (11.45,-25.87,16.14,7.54,4)]):
        height=layers*3.75+.58
        g.box('plaster',x,y,height*.5-.14,w,d,height+.28)
        g.box('concrete',x,y,height+.08,w+.07,d+.06,.16)
        for i,e in enumerate(edges(g,rectangle(w,d,x,y))):
            if index==2 and i%2==0:continue
            n=round(e.length/3.1)
            for j in range(n):
                u=e.length*(j+.5)/n
                if i==0 and index==0 and abs(u-w/2)<9:continue
                if i==2 and index==1 and abs(u-w/2+2)<9:continue
                if index==0 and i==3 and u<6:continue
                for k in range(layers):
                    bay(e,u,2.36+3.75*k,e.length/n*.68,2.26,3,'glass','steel',.167,True)
                e.box('limestone',u-e.length/(2*n),.231,height/2,.23,.6,height)
            e.box('white',e.length/2,.18,height+.37,e.length+.31,.62,.83)
        if index==1:
            g.box('steel',x,y,height+1.73,28.41,10.37,3.44)
            g.box('zinc',x,y,height+3.49,28.65,10.59,.28)
            for j in range(-4,5):
                t.box('concrete',x+j*3.12,y,height+3.73,.076,10.53,.22)
    return {'reference':'A10631 + W67 + VR35r','bays_west':25,'storeys':[4,5,6],
            'louvres':25*2*3*28,'vestibule':True,'front_local':[west,axis,0]}
