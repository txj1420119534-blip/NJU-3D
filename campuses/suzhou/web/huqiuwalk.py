"""Recheck the trimmed seams and the western entrance in the live contact mesh."""
from garage_drive import AVE,sample,stations,TOTAL
from huqiu import west,RED,GREY
from road_frame import line


def cases(track):
    out=[]
    def both(key,path,free=False):
        for suffix,row in [('',path),('_back',path[::-1])]:
            q=track('huqiu_'+key+suffix,row)
            q['stepFree']=free
            out.append(q)
    for j,u in enumerate((-1.41,0.,1.41)):
        approach=[(-112.3,-135.518+u,AVE),(-104.713,-135.821+u,AVE),
                  sample(-13.372,u),sample(-5.947,u),sample(0.,u)]
        both('cross_'+str(j),approach,True)
        both('drive_'+str(j),approach+[sample(s,u) for s in stations()[1:]]+
             [sample(TOTAL+31.435,u)])
    walkway=[(*west(d,1.685),AVE) for d in range(16,129,4)]
    both('forest',walkway+[(-101.781,-136.132,AVE),(-103.158,-144.538,AVE),
                           (-103.967,-155.25,AVE),(-103.847,-169.407,AVE)],True)
    both('jog',[(*west(d,-.842),AVE) for d in range(16,125,4)],True)
    both('zebra',[(*west(125.622,-.815),AVE),(*west(125.77,GREY),AVE),
                  (*line(125.862,-9.),-.109),(*line(126.059,-4.13),-.109),
                  (*line(126.151,-2.79),AVE),(*line(126.821,2.684),AVE)])
    both('entry',[(*line(106.211,-.61),AVE),(*line(125.671,-.61),AVE),
                  (-88.46,-131.235,AVE),(-86.91,-135.902,AVE),sample(-5.,1.41),
                  sample(0.,1.41)]+[sample(s,1.41) for s in stations()[1:]])
    climb=[(-103.66,-135.91,AVE),(-109.4,-135.65,AVE),(-113.71,-135.46,.03),
           (-117.9,-134.92,.31),(-122.02,-135.,.69),(-125.95,-136.8,1.27),
           (-129.79,-139.28,1.9),(-137.22,-144.21,3.37),(-144.41,-149.48,4.74),
           (-149.94,-153.39,5.57)]
    both('climb',climb+[(-155.47,-156.98,6.08),(-159.41,-159.06,6.27),(-167.71,-162.25,6.61)])
    for name,(x,y),dx,dy,r in [
            ('reader',sample(-.668,4.109)[:2],-1.83,0.,.627),
            ('post',(-80.329,-129.548),-1.724,0.,.438),
            ('lamp',west(91.355,GREY+1.017),-1.688,0.,.496)]:
        out.append(track('huqiu_stop_'+name,[(x+dx,y+dy,-.109),(x,y,-.109)],True,(x,y,r)))
    return out
