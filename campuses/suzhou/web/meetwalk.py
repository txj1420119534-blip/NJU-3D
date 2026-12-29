"""A clear route to each west discussion room as well as the window bay."""


def cases(track):
    tests=[]
    def both(name,path):
        for suffix,points in [('',path),('_back',path[::-1])]:
            t=track('meet_'+name+suffix,points)
            t['stepFree']=True
            tests.append(t)

    for j,z in enumerate((5.25,9.52,13.79,18.06),2):
        for i,x in enumerate((-34.948,-29.049,-23.079)):
            both(f'room{j}_{i}',[(-16.771,-121.163,z),(x,-121.163,z),
                                  (x,-126.861,z),(x,-128.722,z)])
        both(f'corner{j}',[(-16.771,-121.163,z),(-16.771,-129.133,z)])
        both(f'wait{j}',[(-38.772,-121.163,z),(-38.772,-126.73,z),(-46.622,-126.73,z)])
    for name,a,b,hit in [('chair',(-28.98,-126.867),(-26.66,-126.867),(-28.192,-126.867,.49)),
                         ('glass',(-16.71,-127.881),(-16.71,-131.61),(-16.71,-129.994,.534)),
                         ('bench',(-41.829,-127.183),(-41.829,-129.016),(-41.829,-128.355,.442))]:
        tests.append(track('meet_'+name,[(*a,5.25),(*b,5.25)],True,hit))
    return tests
