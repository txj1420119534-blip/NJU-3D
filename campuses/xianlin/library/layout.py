"""Fit-out inferences on top of mapped room functions, with reserved aisles."""
from math import pi
import shapely as sh
from plan import STAIRS, WELLS, ROUTE, LEVEL, suites


def lot(i,slab,film=False,visitors=False):
    reserved = []
    if i==0:
        reserved.extend([sh.box(-52.,6.6,-23.6,28.5),sh.box(-20,-19,7.,12.)])
    if i==1:
        reserved.append(sh.box(-11,-12,42.75,22.52))
    if i==2:
        reserved.append(sh.box(-12,-7,43.,23.1))
    if i==1 and film:
        reserved.extend([sh.box(3.,5.05,44.63,31.05),sh.box(-59.2,-3.88,-35.22,18.46),
                         sh.box(34.23,33.36,53.48,68.1), sh.box(24.66,-15.,51.6,8.21),
                         sh.box(-25.65,-9.92,-15.66,1.24)])
    if i==2 and film:
        reserved.extend([sh.box(2.,5.02,44.8,31.35), sh.box(-41.36,45.2,-31.03,57.79)])
    if visitors and i in (1,2,3):
        reserved.append(sh.box(-69.,-18.95,-57.12,-3.74))
    if visitors and i==2:
        reserved.append(sh.box(4.981,58.25,32.929,68.57))
    if visitors and i==3:
        reserved.extend([sh.box(-57.2,-18.94,-30.,-11.49),
                         sh.box(-51.41,46.7,-11.72,67.96)])
    if i==4:
        reserved.extend(sh.box(*k).buffer(.42) for k in WELLS[:2])
    reserved.extend(sh.box(x-.65,y-2.6,x+8.,y+6.71) for x,y in STAIRS)
    reserved.append(sh.box(-13.,1.,9.,21.))
    for x,y,w,h in suites(i):
        reserved.append(sh.box(x-.3,y-.25,x+w+.3,y+h+.25))
    if i==1:
        reserved.append(sh.box(-16.8,-10.42,-9.,.4))
    for key,pts in ROUTE.items():
        if pts[0][2]!=LEVEL[i]:
            continue
        reserved.append(sh.LineString([(x,y) for x,y,z in pts]).buffer(1.12))
    clearance = slab.buffer(-.70).difference(sh.union_all(reserved))
    sh.prepare(clearance)
    excluded = []
    furniture = []
    def fit(k,x,y,w,h,a=0,space=.04):
        if a:
            w,h=h,w
        rect = sh.box(x-w/2,y-h/2,x+w/2,y+h/2)
        if not clearance.contains(rect) or any(min(r,x+w/2)>max(l,x-w/2) and min(t,y+h/2)>max(b,y-h/2)
                                                 for l,b,r,t in excluded):
            return
        if k!='fixture':
            excluded.append((x-w/2-space,y-h/2-space,x+w/2+space,y+h/2+space))
        furniture.append((k,x,y,a))
    # Structural and ceiling grid precedes the room-specific furniture.
    for x in range(-63,62,9):
        for y in range(-11,79,9):
            fit('support',x,y,.64,.64,space=.36)
    for x in range(-65,63,3):
        for y in range(-16,78,4):
            fit('fixture',x,y,.3,3.96)
    # Shared reading tables around the perimeter and facing the lake.
    for x in (-65,-56,-46,-40,-33,-24,-15,-7,1,13,20,29,36,44,50,58):
        for y in (-15,-9,74,44,28):
            fit('computer' if i in (1,4) and y<5 else 'study',x,y,3.3,3.04,space=.81)
    for x in (-65,58.4,48.3):
        for y in range(-2,72,5):
            fit('study',x,y,3.3,3.04,pi/2,.61)
    if i==4:
        for x in range(-60,-11,5):
            for y in range(-7,35,6):
                fit('computer',x,y,3.3,3.04,0,.67)
    if i in (0,4):
        for x in range(-61,8,6):
            for y in [50,57,65,71]:
                fit('study',x,y,3.3,3.04,space=.61)
    for x in (-44.,-19.,-4.,25.,41.,51.):
        for y in (31.5,46.7,71.,7.2):
            fit('sofa',x,y,3.01,1.17,space=.78)
    # Stacks in zones A, B and C. Allow transverse corridors around the banks.
    banks = []
    if i in (1,2,3):
        banks.extend([(-59.,-8.,(51.6,55.65,61.,65.05)),
                      (-59.,-21.,(2.,6.05,12.,16.05,22.,26.05))])
    if i>0:
        banks.append((20.,46.,(28.2,32.25,38.,42.05,48.,52.05,58.,62.05)))
    if i==0:
        banks.append((15.,39.,(12.,16.05,22.,26.05,32.,36.05,42.,46.05)))
    if i>1:
        banks.append((27.,54.,(-11.,-6.95,-1.,3.05,9.,13.05,18.4)))
    for start,end,rows in banks:
        for n in range(int((end-start)/2.04)+1):
            for j,y in enumerate(rows):
                x=start+n*2.04
                if -41<x<-39.3 and i==2:
                    continue
                fit('stack'+str((2*n+j+3*i)%5),x,y,.656,3.895,0,.11)
    if film and i==2:
        from observation import KX,KY,PITCH,WIDTH
        for j in range(6):
            x=KX+j*PITCH
            if not slab.contains(sh.box(x-WIDTH/2,KY,x+WIDTH/2,KY+3.852)):
                raise ValueError(('Case extent',x))
            furniture.append(('folio'+str(j%3),x,KY+1.926,0.))
            furniture.append(('folio'+str((j+2)%3),x,KY+5.891,0.))
        for j,y in enumerate((51.6,55.65)):
            furniture.append(('stack'+str(j),-40.826,y,0.))
    return furniture
