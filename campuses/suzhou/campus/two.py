"""Research complex two. Coordinates on the fixed sports-centre grid."""
import shapely as sh
from geometry import GRID
from two_frame import part,LEFT,FRONT,RIGHT,INNER_N,INNER_S,ORIGIN,xyz


def build(s,park):
    import two_west,two_roof,two_east,two_link,two_annex
    p=part(s,'research_2','横街与两处树庭')
    s.meta['quad_two']=dict(anchor=(*xyz(ORIGIN,131.352,-229.136,0.),GRID))
    s.avoid(p,list(sh.box(LEFT-1.519,-316.745,RIGHT+1.285,FRONT+1.482).exterior.coords)[:-1])
    p.slab('step',LEFT-1.13,INNER_S-1.322,RIGHT+.522,INNER_N+1.852,-.187,.017)
    p.slab('walk',LEFT-3.222,-226.047,RIGHT+2.836,-221.423,-.142,.023)
    two_west.build(s,p,park)
    two_roof.build(s)
    two_east.build(s)
    two_annex.build(s,park)
    two_link.build(s,p,park)
