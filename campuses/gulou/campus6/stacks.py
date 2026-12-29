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
    # VR35 right face. The silvery fascia is just below the first band of
    # louvres. The screen is recessed behind a shallow rain canopy. Keep a
    # pedestrian-height view of the bottom of the three gold letters.
    main.box('steel',mid,1.683,4.336,16.82,4.382,.558)
    main.box('silvery',mid,1.728,4.595,16.967,4.371,.32)
    main.box('white',mid,1.84,4.838,17.04,4.293,.19)
    main.box('silvery',mid,3.893,4.352,16.961,.086,.254)
    main.box('zinc',mid,3.887,4.093,16.877,.071,.052)
    main.box('porcelain',mid,1.301,4.023,16.72,4.728,.089)
    for j in range(-7,8):
        det.box('steel',mid+j*1.087,3.945,4.523,.014,.024,.402)
        det.box('zinc',mid+j*1.087,2.08,3.971,.019,3.153,.014)
        if j%3==0:det.box('lampglass',mid+j*1.087,3.178,3.955,.366,.102,.018)
    # Column wraps, low glazing, slender mullions, upper strip and transom.
    for s in (-1,1):
        u=mid+s*7.61
        main.box('steel',u,1.164,2.191,.917,3.627,3.638)
        main.box('sky_glass',u,3.003,2.242,.906,.086,3.568)
        for j in range(3):
            det.box('silvery',u,3.049,1.332+j*.872,.937,.039,.022)
        for j in (-1,1):det.box('silvery',u+j*.455,3.048,2.237,.03,.045,3.549)
        for j in range(3):
            v=mid+s*(4.566+j*1.038)
            main.box('glass',v,2.723,1.606,1.033,.045,2.127)
            main.box('glass',v,2.723,3.341,1.033,.045,1.229)
            det.box('silvery',v,2.758,1.417,1.013,.032,.024)
            det.box('silvery',v+s*.514,2.741,2.25,.047,.167,3.609)
        main.box('limestone',mid+s*3.964,2.673,2.194,.221,.478,3.721)
        main.box('zinc',mid+s*3.965,2.91,2.319,.125,.034,3.288)
        # Paired sliding leaves, one clear, level route at the centre.
        for j in range(3):
            v=mid+s*(1.457+.956*j)
            det.box('clear_glass',v,2.58,1.626,.906,.025,2.15)
            det.box('silvery',v-s*.466,2.606,1.629,.056,.123,2.246)
            det.box('silvery',v,2.627,.613,.928,.103,.135)
            det.box('silvery',v,2.637,1.404,.918,.044,.046)
            det.box('brass',v,2.657,1.414,.887,.016,.011)
        for j in range(6):
            v=mid+s*(.321+.64*j)
            det.box('sky_glass',v,2.607,3.405,.633,.071,1.067)
            det.box('silvery',v+s*.321,2.658,3.386,.031,.12,1.096)
        det.box('rail',mid+s*1.031,2.757,1.635,.041,.03,.518)
        for z in (1.409,1.862):det.box('zinc',mid+s*1.031,2.71,z,.048,.143,.048)
    for z in (2.733,3.958):
        det.box('silvery',mid,2.797,z,14.544,.147,.08)
    main.box('zinc',mid,2.705,2.814,7.81,.299,.169)
    det.box('silvery',mid,2.875,2.828,7.841,.062,.103)
    for s in (-1,1):det.box('silvery',mid+4.121*s,2.797,.53,6.233,.147,.08)
    det.box('rubber',mid,2.016,.501,4.784,1.07,.016)
    main.box('granite',mid,-1.97,.379,15.94,11.68,.228)
    for j in range(3):
        main.box('granite',mid,4.048+j*.372,.185-.083*j,16.5+.24*j,.383,.532-.166*j)
        det.box('zinc',mid,4.192+j*.372,.453-.166*j,16.453+.24*j,.038,.008)
    for u in (-5.81,5.81):
        main.box('wood',mid+u,-4.08,1.005,3.42,1.39,1.036)
        main.box('white',mid+u,-4.08,1.57,3.58,1.5,.115)
        for j in (-1,1):
            v=mid+u+.721*j
            det.box('rail',v,-4.29,1.894,.055,.056,.567)
            det.box('steel',v,-4.2,2.047,.678,.087,.396)
            det.box('ink',v,-4.246,2.047,.65,.025,.353)
        for j in range(12):
            det.box('oak',mid+u-1.577+.287*j,-3.369,1.037,.234,.04,.915)
    # An additional inner screen and open passage interrupt the blank wall.
    for j in range(-5,6):
        if j:
            v=mid+1.178*j
            main.box('glass',v,-8.02,1.765,1.168,.064,2.544)
            det.box('silvery',v,-7.931,1.429,1.16,.042,.047)
        det.box('glass',mid+1.178*j,-8.022,3.714,1.16,.058,1.212)
        det.box('zinc',mid+1.178*j+.588,-7.988,2.419,.08,.112,3.914)
    for z in (3.024,4.374):det.box('silvery',mid,-7.902,z,13.12,.149,.084)
    main.box('granite',mid,-10.103,.402,15.94,4.59,.18)
    for j in range(6):
        main.box('lampglass',mid,-.976-1.918*j,4.563,11.231,.159,.057)
    letters(det,'圖書館',mid,6.475,.641,1.254,width)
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
            'louvres':25*2*3*28,'vestibule':True,'portal06':'VR35r revised','fascia_m':4.933,'clear_m':1.96,'front_local':[west,axis,0]}
