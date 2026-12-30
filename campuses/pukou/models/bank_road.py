"""Joint between asphalt and concrete at the eleventh dorm on 3-11_b."""
import shapely as sh

from ribbons import cover


def build(s,line,p,area,width,lift,openings):
    # Oblique end of the asphalt. It reaches the northern stripe a few
    # metres east of the southern one. The road continues past both ends.
    black=sh.Polygon([(-360.,94.),(-360.,161.),(-462.3,161.),
                      (-459.82,130.28),(-463.33,125.93),(-464.54,106.)])
    dark=area.intersection(black)
    bright=area.difference(black)
    from fieldwalk import bend
    bend(s,p,dark,lift)
    cover(s,p,bright,"service",lift)
    import hoop_steps as q
    last=sh.box(q.X-.5*q.W-.046,129.1,q.X+.5*q.W+.046,132.)
    rim=bright.difference(line.buffer(.5*width-.24)).difference(openings).difference(last)
    cover(s,s.grades,rim,"edge",lift+.029)
    # Retain the cross-road and both turning areas as entirely flush.
    stripe=dark.intersection(line.buffer(.5*width-.028)).difference(
        line.buffer(.5*width-.162)).difference(openings).intersection(sh.box(-475.,108.,-393.182,172.))
    cover(s,s.grades,stripe,"paint",lift+.004,False)
