"""Public furnishing hypotheses. No dwelling, kitchen or personnel detail."""
import shapely as sh
from ren import THETA
from ren_frame import site
from seventeen_frame import ENTRY,DECK,stair_xy,REAR,LOW,N_TOP,HIGH,WIDTH,LIFT
from seventeen_roof import heights
from canteen16 import lunch,booth,counter


def interior(s,make):
    from seventeen import plans,corners,BRIM
    def proto(k,label,fn):
        p=s.part('05_housing','canteen_17_'+k,'十七食堂 | '+label,proto=True,tags=(37,),level=1)
        fn(p)
        return p
    table=proto('table','四人桌与曲木椅',lunch)
    back=proto('booth','软座与种植箱',booth)
    bar=proto('line','取餐窗口',counter)
    from seventeen_diners import guest,install
    people=[proto('guest_'+str(k),'就餐者和餐盘',lambda m:guest(m,k)) for k in range(6)]
    def put(p,u,v,z,a=0.,k=1.):p.add(*site(u,v),z,THETA+a,k)
    count=[]
    # Clear the interior approaches at both floors. A service screen closes
    # just the counter back. No drawing of the actual room layout was found.
    for h,z in enumerate([ENTRY,DECK]):
        part=make('lights_'+str(h),('首层' if not h else '二层')+' | 吊灯与木吊顶')
        for i in [0,1]:
            west,a,b,east=plans(i)
            def underside(x,y):
                if not h:return BRIM+.011
                q=(x-east(y)+WIDTH)/WIDTH
                if q<.0:return REAR-1.115
                high=heights(LOW,N_TOP if i else HIGH,(y-a)/(b-a))
                return REAR+q*(high-REAR)-.376
            surface=sh.Polygon(corners(a+.813 if h or i else 42.85,b-.73,
                              lambda y:east(y)-(1.11 if h else 1.94),west+.946))
            paths=[]
            if i:
                paths=[[(20.24,88.67),(20.24,116.72)],[(20.61,97.47),(20.61,118.42)],
                        [(26.8,82.46),(26.8,97.47)],[(18.04,88.67),(31.56,88.67)],
                        [(31.56,82.46),(31.56,88.67)],[(14.,97.47),(26.8,97.47)]]
                service=(17.427,[101.862,107.04,112.218])
                lounge=(28.631,93.15)
            else:
                paths=[[(55.1,42.77),(55.1,46.29),(50.15,49.15),(50.15,60.81),
                        (45.41,68.029),(45.41,77.82)],
                       [(42.946,77.82),(42.946,74.01),(46.31,71.96),(46.31,60.81),
                        (51.65,60.81),(51.65,48.14),(56.16,48.14)],
                       [(41.,60.81),(51.65,60.81)]]
                service=(43.492,[46.94,52.118,57.296])
                lounge=(54.978,55.56)
            exclusions=[sh.LineString(q).buffer(.932) for q in paths]
            if i:exclusions.append(sh.box(15.13,86.76,19.32,90.52))
            x,centres=service
            for y in centres:
                put(bar,x,y,z+.009,k=.913)
                part.box('teak',x-.649,y,z+3.493,2.177,5.171,.226)
                part.box('light',x+.45,y,z+3.371,.121,4.936,.062)
                exclusions.append(sh.box(x-2.1,y-2.681,x+2.13,y+2.681))
            for k in (-1,1):
                y=(centres[0]+centres[-1])*.5+k*7.776
                part.box('oak',x-.776,y,z+1.798,2.213,.135,3.594)
            u,v=lounge
            put(back,u,v,z+.004)
            exclusions.append(sh.box(u-1.653,v-2.819,u+1.654,v+2.821))
            for j in range(1,5):
                y=a+(b-a)*j/5
                exclusions.append(sh.Point(east(y)-1.47,y).buffer(.52))
            for j in range(17):
                x=west+1.15+j*.513
                end=b-1.795
                start=a+1.8 if h or i else 44.549
                # Do not run even the lower-floor battens through the
                # moving cabin. The hoistway cuts both ceiling planes.
                if i and x<LIFT[0]+1.62:start=LIFT[1]+2.36
                top=BRIM if not h else 9.664
                part.box('oak',x,(start+end)*.5,top-.097,.134,end-start,.197)
                if j%3==1:part.box('light',x,(start+end)*.5,top-.211,.085,end-start-.19,.042)
                if h:
                    for n in range(8):
                        y=start+(end-start)*(n+.5)/8
                        z0=underside(x,y)
                        if z0>top+.007:part.cylinder('joint17',x,y,top-.018,z0,.023,6)
            ready=surface.buffer(-.257).difference(sh.union_all(exclusions))
            tables=[]
            for u in range(8):
                x=west+2.29+u*2.704
                for v in range(10):
                    y=a+3.92+v*3.472
                    if not ready.contains(sh.box(x-.891,y-1.169,x+.891,y+1.169)):continue
                    put(table,x,y,z+.004)
                    tables.append([x,y])
                    top=underside(x,y)
                    low=z+2.445
                    if top<low+.42:continue
                    part.cylinder('joint17',x,y,low+.16,top,.017,7)
                    part.cylinder('lunch19',x,y,low,low+.168,.291,12)
                    part.cylinder('light',x,y,low-.027,low+.014,.242,12)
            count.append(len(tables))
            install(lambda k,u,v,r:put(people[k],u,v,z+.004,r),tables,2*h+i)
    s.meta['seventeen'].update(tables=count,service=len(bar.transforms),booths=len(back.transforms),
                                people=sum(len(p.transforms) for p in people))


def views(s):
    def point(u,v,z):return *site(u,v),z
    top=DECK+1.63
    seat=ENTRY+1.63
    for key,label,eye,target,lens in [
        ('MealThreshold','南门与雨廊',(55.1,36.14,1.677),(55.01,42.83,2.38),20.87),
        ('MealTriangle','折檐后侧平台',(36.,85.,107.),(38.,80.,4.),27.3),
        ('MealWest','背面窄巷',(37.96,49.12,1.628),(41.41,62.,3.28),19.61),
        ('MealHall','南厅门口向内',(55.1,44.216,seat),(47.14,57.292,1.65),20.1),
        ('MealService','取餐廊',(50.15,56.91,seat),(42.615,52.38,1.69),24.6),
        ('MealUnder','由北门向外',(45.41,72.51,seat),(37.41,85.7,1.78),19.2),
        ('MealSplit','桥下回看入口',(36.6,80.62,seat),(46.87,76.5,1.615),19.22),
        ('MealCorner','二层角桌',(51.65,48.14,top),(56.17,57.1,5.61),21.),
        ('MealTruss','二层坡顶餐厅',(46.31,71.96,top),(54.17,48.97,6.483),20.7),
        ('MealUpper','北厅长窗',(20.24,107.44,top),(31.,90.,6.383),19.11),
        ('MealRamp','过桥',(32.76,80.62,top),(44.67,80.61,top+.246),20.72),
        ('MealCab','北厅电梯',(20.24,88.67,seat),(17.53,88.67,1.62),20.52),
        ('MealClimb','河边登阶',(*stair_xy(9.94),seat),(*stair_xy(0.),top+.198),18.98),
        ('MealQuiet','北厅回望庭院',(20.61,97.47,seat),(14.,100.51,1.769),20.18)]:
        s.camera(key,'十七食堂 · '+label,point(*eye),point(*target),lens)
