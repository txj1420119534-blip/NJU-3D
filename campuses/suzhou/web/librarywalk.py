"""Stairs and level routes in the assumed interior of the west library."""
from civicwalk import routes
from library_frame import CENTER,Z,MEZZ,DECK
from library_access import STOPS,STAIR,BEGIN,RUN,REST


def cases(track,bridges=False,gate=False):
    paths=[('library_through',[(0.,-69.,.051),(0.,-38.,.047),(0.,-31.,Z),
            (0.,31.,Z),(0.,44.,.039)],False,True),
           ('library_sidelight',[(0.,-25.237,Z),(9.,-25.237,Z)],True,False),
           ('library_glass',[(15.,-36.,Z),(15.,-24.,Z)],True,False)]
    for i,k in enumerate((-1,1)):
        x,u=(q*k for q in STAIR)
        end=BEGIN+RUN
        P=[(x,-17.347,Z)]
        for j,(z,t) in enumerate(zip(STOPS,STOPS[1:])):
            mid=(z+t)*.5
            P.extend([(x,BEGIN,z),(x,end,mid),(x,end+REST/2,mid),
                      (u,end+REST/2,mid),(u,end,mid),(u,BEGIN,t),
                      (u,-13.367,t)])
            if j+2<len(STOPS):P.append((x,-13.367,t))
        P.extend([(u,-17.347,STOPS[-1]),(0.,-17.347,STOPS[-1])])
        paths.extend([('library_stairs_'+str(i),P,False,False),
                      ('library_risers_'+str(i),P[:3],True,True),
                      ('library_last_rail_'+str(i),[(x,-13.29,STOPS[-1]),(x,-9.,STOPS[-1])],True,False)])
        paths.append(('library_wing_'+str(i),[(0.,-33.12,Z),(k*34.73,-33.12,Z),
                      (k*34.73,33.12,Z),(0.,33.12,Z)],False,True))
    for i,z in enumerate(STOPS):
        line=[(-17.537,-7.612),(-17.537,7.612),(-17.537,17.347),
              (17.537,17.347),(17.537,-17.347),(-17.537,-17.347),(-17.537,-7.612)]
        paths.append(('library_ring_'+str(i+1),[(*p,z) for p in line],False,True))
        if i:
            paths.append(('library_drop_'+str(i+1),[(0.,17.34,z),(0.,9.,z)],True,False))
    for k in (-1,1):
        paths.append(('library_deck_'+str(k),[(-38.1,k*23.7,DECK),
                      (38.1,k*23.7,DECK)],False,True))
        paths.append(('library_mezz_'+str(k),[(-38.1,k*23.7,MEZZ),
                      (38.1,k*23.7,MEZZ)],False,True))
        path=[(39.686*k,-192.925,.029),(39.686*k,-62.087,.029),
              (39.686*k,-45.381,.039),(0.,-45.381,.047),(0.,24.473,Z)]
        paths.append(('library_lamps_'+str(k),path,False,True))
        paths.append(('library_lawn_'+str(k),[(0.,-87.589,.042),(0.,-89.716,-.016),
                      (22.718*k,-89.716,-.016),(22.718*k,-110.432,-.016),
                      (22.718*k,-112.693,.024),(22.718*k,-115.45,.024),
                      (39.686*k,-115.45,.029)],False,True))
    paths.extend([('library_colonnade',[(0.,-115.4,.024),(34.53,-115.4,.024),
                   (39.686,-115.4,.029)],False,True),
                  ('library_cab_post',[(-17.537,-8.695,Z),(-20.773,-8.695,Z)],True,False)])
    if bridges:
        from platformwalk import loop
        loop(paths,gate)
    return routes(track,CENTER,paths)


def lift_route(platforms=False):
    """Exchange cars on every landing. Stop to look south from the reading hall."""
    path=[(0.,-69.),(0.,-17.347),(-17.537,-17.347),(-17.537,-7.612)]
    for i in range(2,9):
        path.append(('library/' if i%2==0 else 'stacks/')+str(i))
        if platforms and i in (2,3):
            from platformwalk import circuit
            y=-7.612 if i==2 else 7.612
            approach=[(-17.537,-17.347),(0.,-17.347)]
            path.extend(approach+circuit()+approach[::-1]+[(-17.537,y)])
        if i<8:
            path.append((-17.537,7.612 if i%2==0 else -7.612))
    path.extend([(-17.537,-17.347),(0.,-17.347),(0.,-30.22)])
    return path
