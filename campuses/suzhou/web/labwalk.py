"""Traverse real door openings in the teaching bays, and stop on real walls."""


def cases(track):
    tests=[]
    def both(key,points):
        for extension,path in [('',points),('_back',points[::-1])]:
            case=track('se_'+key+extension,[(x,-d,z) for x,d,z in path])
            case['stepFree']=True
            tests.append(case)

    for j,z in enumerate((5.25,9.52,13.79,18.06),2):
        for i,(front,rear) in enumerate(((25.926,39.317),(56.733,42.411))):
            # Pass from a podium to the back or go along the window side.
            for via,d in [('aisle',143.361),('sill',146.779)]:
                both(f'class{j}_{i}_{via}',[(front,137.24,z),(front,d,z),
                            (rear,d,z),(rear,137.24,z)])
        both(f'cross{j}',[(44.631,104.131,z),(44.631,137.26,z),(22.573,137.26,z)])
        for i,g in enumerate((28.131,30.707,42.017)):
            both(f'seminar{j}_{i}',[(g,137.262,z),(g,134.013,z)])
        if j>3:both(f'upper{j}',[(15.214,139.026,z),(21.511,139.026,z),
                                    (21.511,137.26,z),(25.906,137.26,z)])
    # Level two also returns to the garden. The earlier route crossed
    # what A30 shows as a discussion room.
    both('roof_return',[(18.311,132.506,5.25),(22.556,132.506,5.25),
                        (22.556,137.236,5.25),(39.31,137.236,5.25),(39.31,143.348,5.25)])
    for key,start,end,hit in [
            ('old_route',(45.03,132.51),(41.83,132.51),(43.638,132.51,.492)),
            ('monitor',(28.671,143.359),(28.671,141.63),(28.671,142.543,.492)),
            ('sill',(39.366,146.364),(39.366,148.73),(39.366,147.351,.492)),
            ('rear',(39.299,143.34),(41.81,143.34),(40.41,143.34,.492)),
            ('glass',(32.092,137.396),(32.092,140.99),(32.092,138.976,.492))]:
        tests.append(track('se_'+key,[(x,-d,5.25) for x,d in (start,end)],
                           True,(hit[0],-hit[1],hit[2])))
    for i,z in enumerate((13.79,18.06),4):
        tests.append(track('se_previous_corner'+str(i),[(22.,-139.,z),(23.71,-139.,z)],
                           True,(23.467,-139.,.493)))
    return tests
