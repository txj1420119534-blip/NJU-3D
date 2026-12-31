"""Tree envelopes east of the upper bend of Jinling Avenue (metres)."""
import yun


# Camera index, face, raw rectangle (x, y, width, height) and scale.
SHOTS={
    "woodRise":(2,"back",0,5353,2394,1437,.55),
    "woodEast":(1,"front",2151,4578,2347,1418,.62),
    "woodSummer":(0,"left",4189,5072,2902,1312,.45),
    "woodForks":(2,"back",1045,5689,1380,861,.95),
    "woodStems":(1,"front",1726,4905,1494,863,.96),
}


def windows():
    data={}
    for name,(i,side,x,y,w,h,s) in SHOTS.items():
        uid,_,n,*_=yun.VIEWS[i]
        pose=yun.corrected(i,yun.stations()[i])
        a,b,c,d,e=(round(s*k) for k in (n,x,y,x+w,y+h))
        if not (0<=b<d<=a and 0<=c<e<=a):raise ValueError((name,d,e))
        data[name]=(uid,side[0],pose,a,b,c,d-b,e-c)
    return data
