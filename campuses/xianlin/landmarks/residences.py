"""Campus residences and dining halls. Metric shell, shared room stacks and porches."""
from math import pi
from kit import plates
from courts import fronts, axis, dorm
from facade import bay, stair, rail, glazing, plant_unit, entrance, services, coping, GLASS


def shop(g, x, w, code):
    wall = ('pine', 'shopred', 'saffron', 'lagoon', 'slate')[code%5]
    entrance(g, x, 0, w, 3.57, 'ashlar', False)
    g.box(wall, x, -.07, 2.71, w-.06, .41, .84)
    g.box('aluminium', x, -.21, 3.5, w, .87, .081)
    if code%3 == 1:
        g.slope(wall, x, -.69, 2.33, w-.2, 1.68, .41, .063)
        for j in range(6):
            g.slope('porcelain', x+(j-2.5)*(w-.28)/6, -.693, 2.37, (w-.28)/12, 1.69, .42, .04)
        g.box(wall, x, -1.53, 2.12, w-.2, .067, .24)


def connector(g, row, number, building):
    """Short red recessed lobby or shops between the wings of the south dorms."""
    center = g.turn(*building['anchor'], building['yaw'])
    u, v = center.local(*row['anchor'])
    street = 1 if number % 2 else 3
    real_lobby = abs(v) > 20 and abs(u) > 26
    panel = 'clay' if v > 0 else 'blue'
    h = 4.51 if real_lobby else 3.57
    plates(g, row, (0, h))
    coping(g, row, h, .35, 'ashlar')
    for f, w, _ in fronts(g, row):
        if w < 3.78:
            f.box('ash', w/2, .13, 0, w, .26, h)
            continue
        if axis(f, row['yaw']) == street and real_lobby and w > 18:
            porch = f.turn(w/2, 0)
            stair(porch, 0, -2.81, -.06, 9, 2.85, .97, 6, False)
            porch.box('ash', 0, 1.97, -.5, 10.55, 4.04, 1.47)
            entrance(porch, 0, .95, 9.3, 3.56, 'brick', False)
            for side in (-1, 1):
                porch.box('ash', side*5.13, -.41, -.25, 1.03, 1.35, 1.43)
                porch.rod('porcelain', (side*4.85, -.28, .54), (side*4.85, -.28, h), .23, 10)
                gap = (w-9.3)/2
                bay(porch, side*(4.65+gap/2), 0, gap, h, number, 'brick', .68, .31, .21)
            porch.box('porcelain', 0, -.27, h-.52, w+.12, 1.81, .64)
            porch.box('ash', 0, -.087, h+.39, 6.16, .25, .94)
            porch.letters(f'{number:02}  幢', 0, -.269, h+.85, .691, 'white', 1.32)
        else:
            n = max(1, round(w/4.49))
            width = w/n
            for j in range(n):
                x = width*(j+.5)
                if h < 4 and w > 6:
                    shop(f, x, width, number+j)
                else:
                    bay(f, x, 0, width, h, j+number, 'graphite', .62, .33, .24)
    if real_lobby:
        f = g.turn(*row['anchor'], row['yaw'])
        for offset in (-1, 1):
            f.box(panel, 0, offset*9.4, h, 11.4, 2.95, .57)


def tower_stack(f, code):
    # The southern face of towers 16–21 has eleven pale grid bays.
    # Keep 17 upper levels together for an inexpensive instanced grid.
    h = 3.18
    for j in range(17):
        z = j*h
        k = (code*7+j*5+j*j//5)%17
        f.box('limestone', 0, .34, z, 3.4, .83, .37)
        f.box('limestone', -1.51, .46, z+.37, .38, 1.02, h-.37)
        f.box('brick', -.81, .42, z+.37, .71, .72, h-.37)
        rail(f, .6, .07, z+.27, 2.07, 'steel', 1.06, 2)
        f.box('porcelain', -.88, .41, z+.39, .64, .55, .55)
        f.box('steel', -.88, .116, z+.43, .45, .06, .39)
        bay(f, .58, z, 2.24, h, k, 'ashlar', .85, .074, .12, .25,
            recess=1.09, count=2, room=k%2 == 1)
        if f.kit.film:
            f.kit.film.laundry(f, k, .62, .39, z+.27, 1.84)
        elif k%5 == 3:
            f.box(('cloth', 'ivory', 'blind')[j%3], .46, .36, z+1.25, .75, .085, .89)


def tower(g, row, number):
    heights = [0]+[4.16+j*3.18 for j in range(18)]
    h = heights[-1]
    plates(g, row, heights, roof='deck' if g.kit.film else 'ash')
    coping(g, row, h, 1.34, 'brick')
    if g.kit.film:
        g.kit.film.roof(g, row, h, number)
    for i, (f, w, _) in enumerate(fronts(g, row)):
        side = axis(f, row['yaw'])
        if w < 24.32:
            n = max(1, round(w/3.9))
            pitch = w/n
            for j in range(n):
                x = (j+.5)*pitch
                if w > 16 and j == n//2:
                    entrance(f, x, 0, pitch, 4.16)
                else:
                    bay(f, x, 0, pitch, 4.16, i+j, 'brick', .61)
                f.repeat('tower_back_'+str(j%2), lambda b: back_stack(b, j%2),
                         x, 0, 4.16, pitch/3.9)
            continue
        south = side == 0
        margin = .98 if south else 6.43
        n = 11 if south else 7
        pitch = (w-2*margin)/n
        for left in (-1, 1):
            x = (w/2-margin/2)*left+w/2
            f.box('brick', x, .35, 0, margin, .72, h)
            if not south:
                f.box('clay', x, -.09, 0, .27, .18, h)
                for j in range(17):
                    xx = x+left*1.76
                    f.box('glass_shadow', xx, -.068, 4.97+3.18*j, 1.47, .185, 1.81)
                    f.box('steel', xx, -.17, 4.91+3.18*j, .044, .11, 1.88)
                if left == (1 if side == 3 else -1):
                    f.letters(f'{number}', x, -.31, h-2.56, 1.88, 'brass', 1.04)
        for j in range(n):
            x = margin+pitch*(j+.5)
            if j == n//2:
                entrance(f, x, 0, pitch, 4.16, 'brick')
            else:
                bay(f, x, 0, pitch, 4.16, i+j, 'brick', .66, .23, .18)
            k = (number*3+j+side)%6
            f.repeat('tower_front_'+str(k), lambda b: tower_stack(b, k),
                     x, 0, 4.16, pitch/3.4)
    center = g.turn(*row['anchor'], row['yaw'])
    center.box('ash', 0, -6, h, 12.76, 5.71, 2.62)
    center.box('limestone', 0, -6, h+2.62, 13.12, 5.94, .19)
    for i in range(6):
        center.repeat('ventilator', plant_unit, -6.1+i*2.3, -12.73, h)


def back_stack(g, k):
    for j in range(17):
        bay(g, 0, j*3.18, 3.9, 3.18, j+k, 'clay', .55, .28, .17, .29)


def yard_stack(f, code, count):
    for j in range(count):
        k = j*j+3*j+code
        z = j*3.39
        f.box('basalt', 0, .36, z, 4.2, .8, .41)
        f.box('basalt', -1.92, .44, z+.41, .36, .99, 2.98)
        f.box('clay', -1.13, .224, z+.41, 1.18, .41, 2.98)
        f.box('ashlar', .69, .32, z+.41, 2.7, .63, .26)
        bay(f, .73, z, 2.76, 3.39, k, 'ashlar', .88, .09, .12, .24,
            recess=1.18, room=True)
        rail(f, .78, .14, z+.56, 2.63, 'steel', 1.09, 3)
        if f.kit.film:
            f.kit.film.laundry(f, k+2, .68, .421, z+.4, 2.53)
        elif k%5 in (0, 1):
            f.box(('ivory', 'blue', 'cloth')[k%3], .28, .54, z+1.12, .78, .08, .87)
        if k%3 in (0, 1):
            f.box('porcelain', 1.49, .75, z+.62, .74, .45, .57)
            f.box('steel', 1.49, .51, z+.68, .55, .04, .39)


def courtyard(g, row, number):
    floors = 5 if number == 25 else 6
    heights = [0]+[4.06+3.39*i for i in range(floors)]
    z = heights[-1]
    plates(g, row, heights, roof='deck' if g.kit.film else 'ash')
    coping(g, row, z, .96, 'basalt')
    if g.kit.film:
        g.kit.film.roof(g, row, z, number)
    services(g, row, z, number)
    for rank, (f, w, outside) in enumerate(fronts(g, row)):
        side = axis(f, row['yaw'])
        if w < 3.38:
            f.box('basalt', w/2, .25, 0, w, .5, z)
            continue
        n = max(1, round(w/4.1))
        width = w/n
        for j in range(n):
            x = (j+.5)*width
            if j == n//2 and w > 13.7:
                entrance(f, x, 0, width, 4.06, 'basalt')
            elif outside and side == 3 and number == 24:
                shop(f, x, max(width, 3.35), j)
            else:
                bay(f, x, 0, width, 4.06, j+number, 'basalt', .72, .31, .245)
            if j in (2, n-3) and n > 12:
                f.box('steel', x, .28, 4.06, width, .58, z-4.06)
                for k in range(floors-1):
                    glazing(f, x, -.13, 4.84+k*3.39, width*.69, 1.97, 'glass_silver', 2)
            elif n > 14 and j in (n//2, n//2-1) and side == 0:
                for k in range(floors-1):
                    zz = 4.06+k*3.39
                    rail(f, x, .09, zz+.23, width)
                    f.box('graphite', x, .31, zz, width, .67, .33)
                    glazing(f, x, 2.63, zz+.17, width, 2.94, 'glass_amber', 3)
            else:
                variant = (j*7+3*rank+number)%7
                f.repeat(f'yard_{variant}_{floors}', lambda b: yard_stack(b, variant, floors-1),
                         x, 0, 4.06, width/4.2)
        if outside and n > 10 and side == 0:
            f.box('graphite', w/2, -.21, z-1.26, 2.06, .64, 1.33)
            label = number
            if number == 26:
                local = g.turn(*row['anchor'], row['yaw'])
                label += local.local(*f.at(w/2, 0))[1] < 14
            f.letters(str(label), w/2, -.57, z-.63, .824, 'white')
        if outside and side == 0 and w > 12:
            f.box('clay', w*.77, 4.64, z, 6.31, 5.86, 2.86)
            f.box('slate', w*.77, 4.64, z+2.86, 6.6, 6.09, .17)
            for i in range(max(1, round(w/4.39))):
                f.box('mortar', 1.78+4.39*i, 5.08, z, .059, 9.78, .073)


def residence(g, row, key):
    number = int(key[3:5])
    if 16 <= number <= 21:
        tower(g, row, number)
    elif number >= 22:
        courtyard(g, row, number)
    else:
        dorm(g, row, key)


def eastern_hub(f, width, levels):
    # The stair and sign are on the side facing the paired courts of
    # residence 24. ADINJU 117 shows the old "学生餐厅" lettering. The
    # university's later VR 6-02 panorama labels the same panel "众创空间".
    h = levels[-1]
    end = width*.813
    recess = width*.653
    n = round(end/4.17)
    pitch = end/n
    for i in range(n):
        x = pitch*(i+.5)
        if i in (4, 5, 6):
            entrance(f, x, 0, pitch, levels[1], 'steel', False)
        else:
            bay(f, x, 0, pitch, levels[1], i, 'ashlar', .42,
                .53 if i < 4 else .17, .14, .52, count=2)
        f.box('brick', x, -.47, 5.74, pitch, 1.91, 1.08)
        f.box('brick', x, -.47, h-1.67, pitch, 1.91, 2.37)
        if x < recess:
            glazing(f, x, -.83, 6.83, pitch, h-8.49, 'glass_sage', 3)
            for j in range(5):
                f.box('darkmetal', x, -.868, 7.42+j*1.68, pitch, .081, .054)
        else:
            glazing(f, x, 3.31, 6.83, pitch, h-8.49, 'glass_shadow', 3)
            f.box('ashlar', x, .91, 10.49, pitch, 4.75, .29)
            f.box('glass_shop', x, -1.43, 10.78, pitch, .077, 1.22)
            rail(f, x, -1.46, 10.8, pitch, 'steel', 1.25, 1)
        for z in levels[1:-1]:
            f.box('lamp_white', x, 2.97, z+2.87, pitch*.42, .22, .062)
            for k in range(2):
                f.box('ivory', x, 1.88+k*2.33, z+.78, pitch*.73, .77, .076)
                f.box('steel', x, 1.88+k*2.33, z, pitch*.24, .59, .78)
                f.box('seat', x, 1.21+k*2.33, z+.46, pitch*.64, .37, .08)
                f.box('steel', x, 1.21+k*2.33, z, pitch*.36, .18, .46)
    f.box('brick', (end+width)/2, -.47, 5.74, width-end, 1.91, h-5.04)
    f.letters('众\n创\n空\n间', (end+width)/2, -1.48, 11.4, 1.32, 'white', 1.19)
    f.box('slate', width/2, .48, 5.59, width, 3.79, .18)
    # Keep a separate ground-level set of doors beneath the elevated entry.
    stair(f, width-6.12, -8.29, -.07, 11.71, 8.31, 4.04, 24)
    entrance(f, width-6.12, 3.93, 11.71, 3.11, 'ashlar', False)
    f.box('ashlar', width-6.12, 1.17, 0, 11.93, 2.31, 3.95)
    for i in range(7):
        x = (i+.5)*end/7
        f.box('ashlar', x, .29, -.31, .51, 1.08, 6.03)
        f.box('lamp_white', x, -.82, 5.49, .16, .16, .109)


def dining(g, row, key):
    # VR 4-04 and 5-08. The fourth-sixth hall has a long glass eastern limb.
    levels = [0, 4.48, 9.14, 13.88] if key != 'dining11' else [0, 4.55, 8.3, 12.43, 16.51]
    h = levels[-1]
    skin = 'brick' if key in ('dining11', 'dining89') else 'graphite'
    plates(g, row, levels)
    coping(g, row, h, .64, skin)
    services(g, row, h, 4)
    for r, (f, w, _) in enumerate(fronts(g, row)):
        side = axis(f, row['yaw'])
        if w < 5.87:
            f.box(skin, w/2, .22, 0, w, .46, h)
            continue
        main = key == 'dining' and side == 1 and w > 23
        arch = key == 'dining89' and side == 0
        if key == 'dining11' and side == 1:
            eastern_hub(f, w, levels)
            continue
        count = max(1, round(w/4.06))
        pitch = w/count
        for j in range(count):
            x = pitch*(j+.5)
            if arch and j >= count-7:
                if j%3 == 0:
                    f.box('porcelain', x, .48, 0, .67, .83, h)
                glazing(f, x, 6.43, 0, pitch, h-.43, 'glass_shop', 3)
                for k in levels[1:]:
                    rail(f, x, .11, k, pitch)
                continue
            for k, z in enumerate(levels[:-1]):
                d = levels[k+1]-z
                if not k and j in (count//2-1, count//2, count//2+1):
                    entrance(f, x, 0, pitch, d, 'slate', False)
                elif main or (key == 'dining11' and j > count/2) or (side in (0, 1) and j%5 != 0):
                    glazing(f, x, .29, z, pitch, d, 'glass_blue' if main else GLASS[(k+r+j)%5], 3)
                    f.box('glass_sage', x, .065, z, pitch, .18, .78)
                    f.box('aluminium', x, -.086, z+d*.52, pitch, .19, .078)
                    light = j%2 == 0
                    for d2 in (1.76, 3.07) if light else (1.76,):
                        f.box('ivory', x, d2, z+.72, pitch*.79, .76, .11)
                        f.box('ash', x, d2, z, pitch*.31, .55, .72)
                        f.box('seat', x, d2-.51, z+.42, pitch*.61, .29, .11)
                        f.box('steel', x, d2-.51, z, pitch*.42, .15, .42)
                else:
                    bay(f, x, z, pitch, d, j+3*k+r, skin, .62 if j%2 else .38, .32, .28)
        if main:
            entry = f.turn(w*.46, 0)
            entry.box('ashlar', 0, -2.11, 4.21, 15.29, 6.18, .39)
            for sign in (-1, 1):
                entry.rod('limestone', (6.96*sign, -4.74, -.35), (6.96*sign, -4.74, 4.22), .44, 12)
            entry.box('shopred', 0, -4.63, 3.47, 13.43, .23, .79)
            entry.letters('第四餐厅欢迎您', 0, -4.79, 3.87, .51, 'brass', 1.55)
            entry.letters('学生第四餐厅', 0, -.21, 3.89, .46, 'brick', 1.36)
            entry.letters('学 生 餐 厅', 0, -.29, 5.89, 1.17, 'white', 1.64)
            for x in (-5, -1.6, 1.6, 5):
                entry.rod('steel', (x, -.06, 4.6), (x, -.06, 6.42), .054)
            for i in range(3):
                f.box('limestone', w*.89+i*.77, -.59, 0, .35, .51, h)
        if key == 'dining11' and side == 0:
            f.letters('南京大学科创之星大学生众创空间', w*.59, -.63, h+1.71, 1.47, 'blue', 1.12)
            for i in range(12):
                x = w*.59+(i-5.5)*2.26
                f.box('steel', x, -.44, h+.11, .067, .081, 2.52)
        if w > 14:
            f.box(skin, w/2, -.42, h-.55, w+.39, 2.48, 1.18)
            f.box('ashlar', w/2, -1.74, h-.161, w+.63, .38, .84)
            for j in range(4):
                f.repeat('ventilator', plant_unit, 3+j*2.02, 5.4, h)
