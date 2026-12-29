"""Original camera blocking for the 24 fps Gulou film, in metres.
Absolute tripod readings use the sixth-edition grid. Relative rails are
aligned to the local architecture or to the chief ray of an existing lens.
"""
from suites6 import timeline,reach,campus,auditorium,spoke,basket
from northpath6 import passage,end


def opening(a):
    """A leaf, one piece of roof and its place in the city."""
    a.dolly('sprig','一叶知秋',3.75,'north_tendril',3.125,
            [(-.145,-.28,-.044),(.031,-.019,.027),(.205,.217,.089)],
            follow=[(-.11,0,-.048),(.091,0,.042)],focus=[3.89,3.414,3.151,2.932,2.885],
            aperture=2.68,ev=(-.245,-.115,-.105),kelvin=.118,chroma=.958,ease=.65)
    a.add('star','脊上红星',3.75,
          [(-2.36,-25.22,28.188),(-.55,-24.6,29.44),(1.818,-24.056,30.632)],
          [(-.196,-9.867,29.024),(.161,-9.867,29.464)],35.72,
          space='north',focus=[15.37,14.644,14.271],ev=-.077,kelvin=.368,
          chroma=.958,haze=1.26,aperture=1.7)
    a.add('north','北大楼',5.5,
          [(-7.43,-60.273,1.026),(-4.608,-57.833,5.363),(-.881,-54.612,8.764)],
          [(-.448,-9,13.746),(.06,-9,17.492)],18.89,
          space='north',ev=.152,kelvin=.286,chroma=.951,haze=1.263,aperture=3.2)
    a.dolly('aerial','金陵秋色',5.25,a.register['axis'],366.,
            [(-20.,-17.6,9.4),(-.71,.085,.541),(17.2,23.41,-7.21)],
            follow=[(-13.5,0,-7.5),(17.4,0,5.8)],zoom=29.217,ev=.048,kelvin=.202,
            chroma=.984,haze=.774,aperture=4.,ease=.261)


def boulevard(a):
    """Hankou Road into the campus under the plane trees."""
    a.dolly('gate','汉口路',4.25,
            (-23.217,-364.469,-7.971,20.9218586,6.2216744,24.782),21.,
            [(1.517,-1.687,-.06),(.451,-.35,0),(-1.017,1.86,.112)],
            follow=[(.551,0,-.14),(-.292,0,.166)],
            aperture=2.79,ev=.061,kelvin=.282,chroma=.951,haze=1.13,floor=True)
    a.add('arch','入校',4.5,
          [(-30.033,-348.216,-7.731),(-30.79,-345.226,-7.591),(-31.26,-342.34,-7.466)],
          [(-39.162,-289.617,-2.126),(-40.81,-281.311,-2.24)],23.897,
          ev=[.163,.448,.242],kelvin=.24,chroma=.952,focus=[11.,18.,33.5],aperture=2.8,
          floor=True,ease=.24)
    a.add('canopy','枝隙',3.75,
          [(-30.468,-329.365,-7.552),(-30.851,-327.072,-7.473),(-31.602,-324.213,-7.35)],
          [(-37.259,-297.883,-2.557),(-35.744,-300.981,-.451)],27.724,
          focus=[22.43,17.996],aperture=2.63,ev=.279,kelvin=.34,chroma=.914,haze=1.2,
          ease=.24,floor=True)
    a.add('avenue','梧桐深处',5.5,
          [(-41.133,-286.211,-6.316),(-41.983,-282.414,-6.263),(-42.872,-278.188,-6.144)],
          [(-62.768,-145.745,.093),(-63.186,-146.,.21)],41.16,
          ev=.42,kelvin=.32,chroma=.922,haze=1.169,focus=[45.,32.84,24.16],
          floor=True,aperture=2.53,ease=.263)
    a.dolly('lineage','二源壁',3.75,(24.828178,-246.409211,-6.13947,-7.541996,.112887,34.),12.842,
            [(-1.432,-.723,-.134),(-.37,-.26,.03),(1.138,.55,.212)],
            follow=[(-.521,0,-.061),(.564,0,.074)],ev=.286,kelvin=.184,chroma=.917,
            aperture=2.46,floor=True)


def cycles(a):
    spoke(a)
    basket(a)


def film(a):
    opening(a)
    boulevard(a)
    timeline(a)
    reach(a)
    campus(a)
    auditorium(a)
    end(a)


edits={'film':film,'opening':opening,'boulevard':boulevard,'timeline':timeline,'reach':reach,
       'campus':campus,'auditorium':auditorium,'passage':passage,'end':end,'cycles':cycles}
