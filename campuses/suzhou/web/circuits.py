"""Indoor walking programmes for the eight movable cars in SJ01."""
from math import cos,dist,sin
from accessible import program
from geometry import wing


def local(positions):
    return [wing(*q[:2]) if not isinstance(q,str) else q for q in positions]


def circuits(meta):
    from reportwalk import lift_trip
    from garagewalk import through

    cars={car['key']:car for car in meta['lifts']}
    if set(cars)!={'west','north','south','well','report','library','stacks','seventeen'}:
        raise ValueError('Review the itineraries for this lift inventory')
    tours=[]

    def add(key,title,description,xy,start=0.,end=None,look=None):
        route=[]
        dots=[]
        events=[]
        metres=0.
        last=None
        for point in xy:
            if isinstance(point,str):
                name,level=point.split('/')
                car=cars[name]
                dest=car['labels'].index(level)
                if last is None:
                    raise ValueError('Boarding location required')
                angle=car['angle']
                x,y=car['xy']
                door=(x+1.12*cos(angle),y+1.12*sin(angle))
                metres+=dist(last,door)+1.12+dist(car['xy'],last)
                events.append(dict(label=car['label'],floor=level,at=metres-dist(car['xy'],last),
                                   z=car['levels'][dest]))
                dots.extend([door,car['xy'],last])
            else:
                if last is not None:
                    if dist(last,point)<1e-8:continue
                    metres+=dist(last,point)
                last=point
                dots.append(point)
            route.append(point)
        if not route or not events or isinstance(route[0],str):
            raise ValueError('No indoor journey')
        tours.append(dict(key=key,title=title,description=description,route=route,events=events,dots=dots,
                          start=start,end=end if end is not None else events[-1]['z'],metres=metres,look=look))

    def original(**kwargs):
        target,steps=program(meta,**kwargs)
        return steps[:steps.index(target['label'])],target['height']

    full,top=original()
    # The direct chord through the atrium crosses one of the stationary
    # visitors. Follow the first-floor court path round their shoulder.
    turn=full.index(wing(1.31,-97.86))
    if full[turn-1]!=wing(1.31,-64.1):
        raise ValueError('Review the first-floor atrium')
    full[turn:turn]=local(atrium())
    back=full.index(wing(44.63,-49.))+1
    if full[back]!=wing(14.7,-49.):
        raise ValueError('Review the northeast court')
    full[back:back]=local(northeast()[::-1])
    i=full.index('west/4')
    add('lift','南雍楼 · 初次乘梯','从西廊一层登梯，到四层转入连廊。',full[i-1:i+3])
    add('courts','南雍楼 · 七院与花园','穿行砖廊、竹径、水院、月门和东中院，乘南梯去二层花园。',
        local(grounds())+full[full.index('south/2'):],end=top)
    add('hall','南雍楼 · 下沉报告厅','从中庭南侧向下，依次经过后排席、前排席、舞台坡道，回到一层。',
        local(lift_trip()))
    add('garage','南雍楼 · 地下车库','下沉庭院乘梯下行，经缓坡和车库分隔步道，走至报告厅下层。',
        local([(15.37,-86.22),'well/B1',(15.07,-86.22),(14.44,-82.68),(14.44,-84.04),
               (8.66,-84.04),*through()]),end=through()[-1][2])
    add('spine','南雍楼 · 多层长线','由北门前往两翼、五层平台、下沉庭院、车库与报告厅，最后登上二层花园。',
        full,end=top)
    for extra in (False,True):
        route,z=original(library=True,platforms=extra)
        add('platforms' if extra else 'reading','图书馆 · '+('内外平台' if extra else '逐层阅览'),
            '南北厅交替乘梯，走访二、三层室外平台，再到八层阅览区。' if extra else
            '从南入口出发，逐层换乘南北两厅的电梯，抵达八层阅览区。',
            route,start=.061,end=z)
    food,z=original(seventeen=True)
    add('canteen','十七食堂 · 双厅','沿南侧廊下入内，从一层穿过北厅，乘梯后转入二层就餐区。',
        food,start=.069,end=z)
    return tours


def atrium():
    return [(-1.652,-73.064),(-.29,-81.7),(-.85,-87.15),(-.85,-95.92)]


def northeast():
    return [(29.8,-49.),(32.3,-49.24),(34.9,-49.24),(37.3,-49.)]


def grounds():
    """Nanyong metres. Walk the first floor, then board the southern car."""
    return [
        # North threshold, west court and the bamboo bed.
        (0,3.81),(0,-24.17),(-10.31,-31.06),(-39.46,-31.1),(-16.76,-31.06),
        (-16.257,-63.511),(-16.76,-67),(-33.693,-67),(-33.693,-61.47),
        (-44.699,-61.47),(-44.699,-67),(-44.699,-72.25),(-33.693,-72.25),
        (-33.693,-67),(-16.76,-67),
        # Southwest garden. Walk around the pool, never through it.
        (-16.257,-99.451),(-16.76,-103),(-34.36,-103.23),(-39.78,-103.23),(-47.7,-103),(-49.47,-103.25),
        (-57.049,-103.133),(-57.601,-102.79),(-60.163,-103.139),
        (-65.191,-103.842),(-67.458,-106.26),(-67.811,-109.53),
        (-50.326,-109.53),(-49.47,-103.25),(-39.78,-103.23),(-34.36,-103.23),(-16.76,-103),
        # West reveal of the moon gate, then the lantern court.
        (-13.749,-95.688),(-8.453,-92.091),(-5.82,-89.61),(-5.68,-85.57),
        (-5.97,-84.06),(-5.99,-69.33),(-5.67,-68.19),(-5.82,-63.24),(1.31,-64.1),
        # Northeast court and the atrium. Keep clear of the recessed stairs.
        (14.7,-64.1),(14.7,-49),*northeast(),(39.7,-49),(44.63,-49),
        *northeast()[::-1],(14.7,-49),(14.7,-64.1),
        (1.31,-64.1),*atrium(),
        (1.31,-97.86),(16.96,-97.86),(16.96,-85),
        # Pass under the bridge in the east middle garden. Continue south.
        (33.357,-84.472),(56.16,-85.02),(25.366,-86.25),(16.96,-85.02),
        (16.96,-97.86),(16.96,-121),(40.5,-121),(44.63,-121),(44.63,-104.043),
        (23.73,-104.043),(23.73,-109.24)
    ]
