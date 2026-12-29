"""Walk routes in and around control 21 and the blue courts south of 33."""
from geometry import AXIS,rotate
from civic import xyz
from tech_frame import CENTER
from tech_court import world,U,V,RIGHT,LEFT,NORTH,SOUTH


def site(x,y,z):
    return *rotate(*xyz(CENTER,x,y,z)[:2],-AXIS),z


def field(x,y,z=-.017):
    return *rotate(*world(x,y,z)[:2],-AXIS),z


def cases(track,buildings,ball):
    rows=[]
    def both(key,p,flat=False):
        for suffix,v in (('',p),('_back',p[::-1])):
            case=track('tech_'+key+suffix,v)
            if flat:case['stepFree']=True
            rows.append(case)

    def stop(key,p,q,target):
        rows.append(track('tech_'+key,[p,q],True,target))

    if buildings:
        from tech import GAP,WIDTH,Y0,Y1
        for key,side in (('c',-1),('d',1)):
            x=side*(WIDTH+GAP)*.5
            both(key+'_vestibule',[site(x,Y1+4.712,-.023),site(x,Y1+.129,-.023),
                site(x,Y1-.145,.063),site(x,Y0+.136,.063),site(x,Y0-.152,-.023),
                site(x,Y0-3.113,-.023)])
            both(key+'_inside',[site(x+j,Y1-3.367,.063)
                    for j in (-2.418,2.414)],True)
            stop(key+'_glass',site(x,Y1-6.821,.063),site(x+4.1,Y1-6.821,.063),
                 site(x+2.886,Y1-6.821,.51))
        from tech_green import START,FLIGHTS,RUN,REST,BEG,BASE,RISE,PLAZA,FIRST,LAST,UPRUN
        for i in (-1,1):
            x=6.853*i
            path=[site(x,START+1.992,BEG)]
            for j in range(FLIGHTS):
                y=START-j*(RUN+REST)
                z=BEG+j*RISE
                path.extend((site(x,y,z),site(x,y-RUN,z+RISE)))
            h=(BASE+PLAZA)*.5
            path.extend([site(x,FIRST,BASE),site(x,FIRST-UPRUN,h),site(x,LAST+UPRUN,h),
                         site(x,LAST,PLAZA),site(x,Y0+3.183,PLAZA)])
            both(f'steps{i}',path)
        both('terrace',[site(x,Y0+18.634,PLAZA) for x in (-14.319,14.335)],True)
        both('beneath',[site(x,34.562,.051) for x in (-13.616,13.616)],True)
        stop('rail',site(5.,Y0+2.,PLAZA),site(5.,Y0-1.,PLAZA),site(5.,Y0+.142,.56))
        both('roof',[site(x,y,PLAZA) for x,y in
              [(0.,Y0+3.),(0.,0.),(68.32,0.),(-67.91,0.)]],True)
        both('covered',[site(x,0.,.047) for x in (-78.,79.)],True)
        from tech_ab import AX,AY,AD,BX,BY,BD
        for key,x,y,d in (('a',AX,AY,AD),('b',BX,BY,BD)):
            both(key+'_court',[site(x,y-2.983,.04),site(x,y-.21,.043),
                 site(x,y+.13,.063),site(x,y+d-.18,.063),site(x,y+d+.331,-.021),
                 site(x,y+d+1.416,-.021)])
            stop(key+'_partition',site(x,y+6.17,.063),site(x-4.2,y+6.17,.063),
                 site(x-2.886,y+6.17,.49))
        both('north_south',[site(0.,y,.05) for y in (67.235,13.23,-12.53,-76.132)],True)
        both('cafe',[site(x,0.,.051) for x in (77.12,106.188,115.026)],True)
        from tech_west import DOCK,DECK
        both('pond',[site(x,0.,z) for x,z in ((DOCK+1.109,DECK),(-80.,DECK),
             (-76.,.047),(78.,.047),(83.,.051),(115.026,.038))],True)
        stop('pier',site(-102.,0.,DECK),site(DOCK-1.286,0.,DECK),site(DOCK,0.,.489))
        both('shade',[site(AX,y,h) for y,h in ((-99.014,.048),(AY-.131,.048),
              (AY+.133,.063),(AY+4.,.063))],True)
        both('bridge',[site(x,0.,PLAZA) for x in (-81.938,-69.72,-66.2)],True)
        stop('west_guard',site(-79.,.18,PLAZA),site(-83.735,.18,PLAZA),site(-82.687,.18,.47))
        from tech_crossing import LIMIT
        stop('east_guard',site(LIMIT-2.86,.18,PLAZA),site(LIMIT+2.,.18,PLAZA),
             site(LIMIT-.114,.18,.47))
        for j in (-1,1):
            both('counter'+str(j),[site(87.672,y*j,.051) for y in (0.,31.86)],True)
            stop('pane'+str(j),site(100.719,7.392*j,.051),site(107.241,7.392*j,.051),
                 site(104.659,7.392*j,.459))
    if ball:
        both('across',[field(LEFT-2.286,0.,-.121),field(LEFT+.5,0.),
             field(-7.735,0.),field(7.419,0.),field(RIGHT-.5,0.),field(RIGHT+2.028,0.,-.121)])
        both('length',[field(-7.414,SOUTH-2.042,-.121),field(-7.414,SOUTH+.5),
             field(-7.414,0.),field(7.604,0.),field(7.604,NORTH-.5),field(7.604,NORTH+2.,-.121)])
        for i,x in enumerate((-U,0.,U)):
            both(f'basketball{i}',[field(x+3.907,-V+.69),field(x+3.907,V-.73)],True)
        for j in (-1,1):
            both(f'three{j}',[field(-1.481*U,j*V*.5),field(1.48*U,j*V*.5)],True)
            x,y=-35.347,6.89+j*19.333
            stop(f'tennis{j}',field(x,y-3.),field(x,y+2.),field(x,y,.52))
            x,y=j*12.731,39.596
            stop(f'volley{j}',field(x-2.,y),field(x+2.,y),field(x,y,.537))
            stop(f'post{j}',field(j*2.767,V*.5-15.378),
                 field(-j*1.34,V*.5-15.378),field(0.,V*.5-15.378,.73))
        stop('fence',field(RIGHT-2.773,5.828),field(RIGHT+2.518,5.828),field(RIGHT,5.828,.557))
    return rows
