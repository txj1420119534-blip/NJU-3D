"""Grid coordinates and displaced labels for the rendered campus plan."""
from math import hypot
from itertools import combinations

# Plan extent in the same E,N metres as the scene. Screen Y grows south.
WEST,NORTH,WIDTH,HEIGHT=-944.,389.,1568.,1216.
CLEAR=68.


def page(x,y):
    return [round(x-WEST,4),round(NORTH-y,4)]


def labels(points):
    """Only move printed numbers. Never change a control point or walk."""
    nodes=[list(p) for p in points]
    for loop in range(240):
        biggest=0
        for a,b in combinations(nodes,2):
            x,y=b[0]-a[0],b[1]-a[1]
            d=hypot(x,y)
            if d>=CLEAR:continue
            if d<.0001:raise ValueError('coincident map points')
            step=(CLEAR-d)*.5
            biggest=max(step,biggest)
            for i,v in enumerate((x,y)):
                a[i]-=step*v/d
                b[i]+=step*v/d
        for v in nodes:
            v[0]=max(44.,min(WIDTH-44.,v[0]))
            v[1]=max(44.,min(HEIGHT-44.,v[1]))
        if biggest<.0001:break
    else:raise ValueError('unresolved marker pair')
    return [[round(x,2),round(y,2)] for x,y in nodes]


def layout(camera,places,w,h):
    eye=camera['eye']
    size=camera['ortho']
    if (eye[:2]!=camera['target'][:2] or eye[2]<=camera['target'][2] or
        camera.get('roll') or any(camera.get('offset',[])) or size<=0):
        raise ValueError('Both must be an unshifted orthographic nadir')
    x,y=page(*eye[:2])
    px=size/w
    box=[x-size*.5,y-h*px*.5,size,h*px]
    if box[0]>0 or box[1]>0 or box[0]+size<WIDTH or box[1]+box[3]<HEIGHT:
        raise ValueError('render does not cover plan')
    centres=[]
    for row in places:
        row['point']=page(row['map_x_m'],row['map_y_m'])
        row['standing']=page(row['x_m'],row['y_m'])
        centres.append(row['point'])
    for row,tag in zip(places,labels(centres),strict=True):
        row['tag']=tag
        for x,y in [row['point'],row['standing'],row['tag']]:
            if not 0<x<WIDTH or not 0<y<HEIGHT:raise ValueError((row['id'],x,y))
    return dict(view=[WIDTH,HEIGHT],image=box,pixel_m=px,west=WEST,north=NORTH)
