"""North bank. All dimensions relative to gym_frame.ORIGIN, in metres."""
from civic import xyz
from stand_frame import ORIGIN,AIR,frame


def cameras(s):
    frame(s,ORIGIN,'NorthFlight','北门 · V125 局部',AIR,328.,184.5,(2158.,65.))
    frame(s,ORIGIN,'NorthBankFlight','校医院与北岸遮挡 · V125',AIR,770.,433.125,(2520.,0.))
    for key,title,a,b,f in [
            ('NorthRamp','北桥 · 环路接坡',(378.768,243.189,1.575),(344.86,261.588,1.69),22.43),
            ('NorthKerb','北岸西向',(276.888,231.462,1.686),(218.213,226.99,4.41),25.85),
            ('NorthBeam','北门 · 西檐内侧',(173.267,265.199,1.591),(175.4,286.,5.163),23.573),
            ('NorthBend','北门转角',(155.54,326.718,6.1),(195.31,294.715,4.21),24.125),
            ('NorthInside','北门内侧',(190.78,257.72,2.048),(198.116,289.47,6.59),23.874),
            ('NorthLoop','西区北缘',(315.17,424.01,158.379),(248.,248.,3.928),26.12),
            ('NorthPass','北门步行通道',(191.149,306.26,1.656),(194.93,274.81,2.673),20.108),
            ('NorthDesk','东侧门厅',(212.314,297.964,1.678),(222.4,307.,2.643),21.96),
            ('ClinicTurn','校医院与河东桥头',(376.844,240.371,32.987),(298.,282.,7.513),27.61),
            ('ClinicMain','校医院 · 西沿',(247.77,303.91,1.699),(282.931,289.,5.3),20.9),
            ('ClinicDay','校医院 · 南立面',(294.797,238.678,1.733),(293.75,279.281,7.37),27.14),
            ('ClinicHall','校医院 · 入厅',(292.858,273.789,1.673),(291.101,293.853,2.1),20.731),
            ('ClinicBridge','北岸小桥',(352.46,254.171,1.677),(308.76,271.591,3.13),22.38),
            ('NorthBoulevard','真园前过河桥',(191.468,185.627,1.682),(191.78,235.,5.32),26.1),
            ('NorthFromBank','水道西向',(300.416,229.471,1.674),(208.483,212.104,5.6),27.16)]:
        s.camera(key,title,xyz(ORIGIN,*a),xyz(ORIGIN,*b),f)


# West ledge, pier and higher beam in the V125 view.
GATE=(164.90632,285.243051,9.904789,8.827544,7.751899,1.393079,
      2.800916,4.926204,.248129,172.519683,287.130714,12.281682,13.646137,
      2.358382,175.591623,5.584993,.647632)
WINDOW=(2.584,4.533,6.463)
# Two overlapping plans, a kink in the east end and a slant to the front.
JOIN=214.192
REACH=23.413
FOLD=.02182
def cap(x,y):
    return GATE[11]+FOLD*(x-GATE[9]+.231*(y-GATE[10]))
def quad():
    l,y,z,d=GATE[9:13]
    return [(l,y),(JOIN,y),(JOIN-.231*REACH,y+REACH),(l-d*.231,y+d)]
def wing():
    a,b,c,d=quad()
    return [(b[0]-.231*2.83,b[1]+2.83),(239.753,289.961),(232.917,318.512),c]


def site_xy(x,y):
    from geometry import SCALE
    return ORIGIN[0]+x/SCALE,ORIGIN[1]-y/SCALE
