"""Camera rails in building grids and near the historic south and west grounds.
All shots use the real forward ray, in metres. Change an origin in the library
once and the following shot automatically shifts to the replacement camera.
"""


def timeline(a):
    a.dolly('bell','钟亭和小礼拜堂',3.75,a.register['bell'],21.74,
            [(.403,-.453,-.347),(-.267,-.06,-.37),(-1.168,.743,-.39)],
            follow=[(.284,0,-.26),(-.216,0,.138)],zoom=28.645,
            aperture=2.83,ev=.47,kelvin=.239,haze=1.02,floor=True)
    a.dolly('museum','校史博物馆',4.75,'museum_hero',46.5,
            [(5.672,-1.52,.525),(1.57,-.427,.192),(-3.46,2.663,-.539)],
            follow=[(2.32,0,-.64),(-1.2,0,.76)],zoom=37.683,
            aperture=3.,ev=.726,kelvin=.31,haze=1.093)
    # Rotating the museum drawing 180 degrees maps its south gate to +Y.
    a.add('lion','守门石狮',3.5,[(3.606,15.963,1.023),(3.137,15.25,1.185),(2.64,14.776,1.343)],
          [(2.274,12.291,1.107),(2.203,12.366,1.259)],24.77,
          space='museum',ev=1.238,focus=[3.707,3.016,2.377],kelvin=.296,aperture=2.04)
    a.dolly('lintel','金陵旧址',3.25,'museum_detail',8.98,
            [(-.563,-.562,.041),(.477,.417,.238)],
            follow=[(-.401,0,.004),(.322,0,.313)],zoom=34.081,
            ev=1.195,aperture=2.8,kelvin=.227,focus=[9.234,7.86])
    a.add('history','展厅门口',3.75,
          [(-.002,7.772,2.041),(-.171,5.698,2.168)],
          [(.013,-3.412,2.161),(-.041,-3.612,2.31)],23.3,
          space='museum',ev=(1.032,.999,.867),kelvin=.039,chroma=.931,aperture=3.2)
    a.add('timber','木梯转折',4.,
          [(-7.286,9.918,3.108),(-7.14,9.576,3.47),(-6.915,9.362,3.86)],
          [(-6.8,4.974,3.441),(-5.897,4.537,4.19)],19.306,
          space='museum',ev=.989,kelvin=.137,chroma=.935,aperture=2.48,
          focus=[3.636,3.132,4.794],ease=.529)
    a.dolly('archive','两侧展柜',4.25,'museum_gallery',8.2,
            [(-.487,-.58,-.117),(.049,.076,.027),(.763,.708,.074)],
            follow=[(-.683,0,-.116),(1.103,0,.127)],zoom=22.441,
            ev=1.041,kelvin=-.057,chroma=.893,aperture=2.64)


def on_the_avenue(q):
    # Transverse and longitudinal chainage match the planting inventory.
    from avenues import frame,BOULEVARD
    X,_=frame(BOULEVARD)
    return [(*X((x,y)),z) for x,y,z in q]


def spoke(a):
    T=on_the_avenue
    a.add('spokes','树影里的车轮',3.75,
          T([(7.817,148.634,-6.117),(8.128,149.072,-6.072),(8.683,149.878,-5.805)]),
          T([(10.42,151.994,-6.107),(10.42,152.677,-6.012),(10.251,154.707,-5.883)]),
          [34.78,31.117,30.264],ev=.471,kelvin=.267,aperture=2.04,
          focus=[3.321,3.631,4.496],ease=.435)


def basket(a):
    T=on_the_avenue
    a.add('basket','篮筐里的阳光',3.5,
          T([(11.82,158.146,-5.793),(11.978,157.947,-5.683),(11.682,157.635,-5.572)]),
          T([(10.417,155.138,-6.011),(10.648,154.37,-5.956),(10.782,153.083,-5.883)]),
          [30.76,26.84,25.123],ev=.584,kelvin=.307,aperture=1.86,
          focus=[2.474,2.11,2.847,5.68],ease=.629)


def stripe(a):
    T=on_the_avenue
    a.add('librarydoor','图书馆前',4.25,
          T([(-.658,56.776,-6.449),(.712,57.854,-6.454),(1.742,59.821,-6.412)]),
          T([(24.759,54.835,-2.72),(25.272,55.759,-2.186),(25.345,56.756,-1.657)]),
          [21.371,20.33,19.016],ev=.412,kelvin=.249,aperture=3.21,
          focus=[26.14,23.23],ease=.586,floor=True)


def reach(a):
    a.dolly('meng','树梢上的高楼',4.,a.register['mengNear'],97.4,
            [(-3.371,-.76,-1.1),(-.186,.03,.391),(4.22,2.829,2.82)],
            follow=[(-2.51,0,-3.78),(.587,0,5.439)],zoom=28.93,kelvin=.265,ev=.22,
            aperture=4.,haze=.939)
    a.dolly('library','汉口路南望',4.5,a.register['library'],165.,
            [(15.,-13.5,4.07),(-2.837,1.432,.448),(-18.,10.6,-4.73)],
            follow=[(8.1,0,1.),(-10.4,0,-3.77)],zoom=30.118,
            aperture=3.8,ev=.106,kelvin=.25,haze=.729,ease=.257)
    stripe(a)
    a.dolly('rabe','拉贝旧居',3.75,a.register['rabe'],16.474,
            [(1.162,-.988,-.087),(.322,-.041,-.021),(-1.038,.877,.007)],
            follow=[(.196,0,-.119),(-.721,0,.412)],zoom=28.638,
            aperture=2.79,ev=.418,kelvin=.23,floor=True)
    a.dolly('eight','八号楼',3.25,a.register['eightLeft'],13.517,
            [(-.832,-.782,-.037),(.688,.412,.037)],
            follow=[(-.17,0,.042),(.26,0,.618)],zoom=24.42,
            aperture=2.6,ev=.59,kelvin=.284,floor=True)
    a.dolly('tao','陶园秋树',4.,a.register['tao'],23.24,
            [(1.374,-.747,-.462),(.28,.038,-.461),(-1.312,1.298,-.527)],
            follow=[(1.012,0,-.032),(-.281,0,.277)],zoom=27.81,
            aperture=2.5,ev=.679,kelvin=.305,floor=True)
    a.add('stadium','运动场',5.,
          [(-302.859,-257.11,156.228),(-333.13,-239.72,150.93),(-355.27,-217.188,142.98)],
          [(-200.76,-25.387,1.802),(-208.861,-13.891,2.087)],
          [35.47,36.15,37.27],aperture=4.5,ev=.141,kelvin=.229,haze=.68,ease=.29)
    a.dolly('observatory','圆顶',5.,a.register['dome'],68.981,
            [(-11.48,-1.958,3.109),(-1.004,.63,.521),(8.321,3.07,-1.241)],
            follow=[(-3.85,0,1.042),(3.643,0,-1.56)],zoom=32.3,
            aperture=3.52,ev=.165,kelvin=.257,haze=.811,ease=.324)
    a.dolly('redmaple','天文楼前',3.75,a.register['tianwen'],38.23,
            [(-1.523,-.415,-1.679),(.003,.021,-1.664),(1.825,.326,-1.621)],
            follow=[(-.615,0,-.456),(.52,0,.433)],zoom=30.813,
            aperture=2.87,ev=.487,kelvin=.261,floor=True)


def campus(a):
    basket(a)
    """From the brick dormitories to the teaching buildings."""
    a.dolly('dorm','甲乙楼',4.25,'jia_hero',38.21,
            [(-3.17,-.264,.123),(-.79,.533,.318),(2.394,2.713,.85)],
            follow=[(-1.538,0,-.51),(1.274,0,.642)],zoom=33.73,
            aperture=3.26,ev=.526,kelvin=.293,haze=1.081)
    a.dolly('bottle','旧舍床前',3.75,'jia_room',2.826,
            [(.274,.236,-.052),(.449,.389,.006),(.681,.647,.047)],
            follow=[(-.112,0,-.07),(.202,0,.114)],zoom=22.616,
            focus=[2.062,2.353,2.962],aperture=1.8,ev=.783,kelvin=.111,chroma=.944)
    a.dolly('office','戊己庚楼',3.25,'wu_room',3.26,
            [(.756,.509,.022),(.407,.464,.016),(.022,.596,-.017)],
            follow=[(.281,0,-.123),(-.184,0,.192)],zoom=23.058,
            aperture=2.08,ev=.741,kelvin=.033,chroma=.87)
    a.dolly('bronze','百年大鼎',4.25,
            (-123.5199585,-187.8374529,-4.2686564,100.3574668,5.1029406,32),12.68,
            [(-1.485,-.608,-.112),(-.154,.274,.01),(1.597,.526,.132)],
            follow=[(-.244,0,.054),(.389,0,.793)],zoom=29.33,
            aperture=2.56,ev=.614,kelvin=.379,floor=True)
    a.dolly('steps','郑钢楼',3.75,a.register['zhengArc'],14.47,
            [(1.632,-1.1,-.95),(.502,.102,-.974),(-.876,.793,-.917)],
            follow=[(.492,0,-.516),(-.218,0,.353)],zoom=25.826,
            aperture=2.95,ev=.424,kelvin=.243,floor=True)
    a.dolly('sunlight','铃声前',3.5,a.register['class'],5.61,
            [(-.357,-.39,.045),(.018,-.056,.087),(.541,.337,.096)],
            follow=[(-.277,0,-.077),(.331,0,.08)],zoom=20.54,
            aperture=2.25,ev=.766,kelvin=.08,chroma=.937)
    a.dolly('chalk','西南楼',3.75,'sw_lecture',5.319,
            [(.466,.341,.124),(-.211,.679,.035)],
            follow=[(.591,0,-.224),(-.356,0,.238)],zoom=22.69,
            focus=[3.187,3.61,7.184,7.23],aperture=1.97,ev=.792,kelvin=.112)
    a.dolly('east','东大楼',4.25,'east_hero',59.31,
            [(3.96,-1.213,-.271),(.453,.037,.193),(-2.97,1.769,1.17)],
            follow=[(2.128,0,-.58),(-1.853,0,.961)],zoom=37.796,
            aperture=3.1,ev=.573,kelvin=.255,haze=1.221)
    a.dolly('inscription','门额',3.25,'east_detail',12.96,
            [(-.964,-.62,-.104),(.885,.615,.161)],
            follow=[(-.892,0,-.179),(.321,0,.311)],zoom=33.765,
            aperture=2.35,ev=.435,kelvin=.308)
    a.dolly('lecture','阶梯教室',4.,'east_theatre',8.722,
            [(.781,-.293,.071),(.078,-.119,.018),(-.637,.428,-.023)],
            follow=[(.845,0,-.3),(-.683,0,.298)],zoom=20.449,
            aperture=2.78,ev=.737,kelvin=.068,chroma=.91)
    a.dolly('west','西大楼',4.25,'west_hero',53.68,
            [(-4.827,-1.683,1.63),(-.527,-.044,.531),(3.562,2.724,-.129)],
            follow=[(-1.637,0,.873),(1.698,0,-.724)],zoom=35.07,
            aperture=2.9,ev=.689,kelvin=.262,haze=1.123)
    # The local model of the west block was surveyed at this scale in 05.
    # The sampled positions and the focus distance are already in grid metres.
    a.dolly('tiles','回廊',3.5,
            (-41.51,-60.96,5.17,6.33,-.15,23.7),14.661,
            [(-.14,-.329,-.046),(.096,1.843,.011),(-.082,3.52,.114)],
            follow=[(-.057,0,.32),(.387,0,-.111)],zoom=24.21,
            aperture=2.79,ev=.893,kelvin=.091,chroma=.934,floor=True)
    a.dolly('math','西大楼高厅',3.75,
            (-44.67,-59.38,9.35,24.25,-.01,22.),12.717,
            [(-.699,-.163,-.034),(.667,.352,.141)],
            follow=[(-1.321,0,-.173),(.947,0,.234)],
            aperture=2.57,ev=.737,kelvin=.061,chroma=.901)


def auditorium(a):
    """Solemn, nearly level, before entering the auditorium from its east."""
    a.dolly('memorial','南京大学革命烈士纪念碑',4.5,
            (-78.983836,-112.8506,11.1261084,-8.7188853,-20.4967348,25.),32.11,
            [(3.211,-1.682,1.362),(.01,.04,.23),(-2.08,2.416,-1.728)],
            follow=[(.794,0,.637),(-.729,0,-.593)],zoom=25.341,
            aperture=3.8,ev=.283,kelvin=.191,chroma=.849,haze=1.06,ease=.717)
    a.dolly('memory','拾级',3.75,
            (-71.285899,-98.996917,-1.62217,8.9524655,7.8749933,36.),18.31,
            [(-.63,-1.06,-.064),(.671,.367,.15)],
            follow=[(-.24,0,.681),(.273,0,1.541)],zoom=30.479,
            aperture=2.93,ev=.183,kelvin=.169,chroma=.873,floor=True,ease=.591)
    a.dolly('hall','大礼堂',4.75,'hall_east',37.39,
            [(-2.317,-1.49,-1.542),(-.213,.311,-1.569),(2.286,2.083,-1.541)],
            follow=[(-1.124,0,-.17),(.761,0,.612)],zoom=34.348,
            aperture=2.91,ev=.605,kelvin=.228,chroma=.947,floor=True)
    a.dolly('foyer','礼堂入口',3.75,'hall_foyer',9.16,
            [(-.066,-.82,-.097),(.12,.14,-.014),(.018,1.317,.03)],
            follow=[(.081,0,-.251),(-.11,0,.121)],zoom=24.8,
            aperture=2.35,focus=(3.19,4.82,16.81,20.6),ev=(.761,.631,.391),kelvin=-.139,chroma=.924,floor=True)
    a.dolly('stalls','池座',4.5,'hall_stalls',23.43,
            [(-.107,-.766,-.168),(.124,1.514,-.059),(-.074,3.376,-.066)],
            follow=[(-.194,0,.328),(.267,0,-.063)],zoom=28.036,
            aperture=2.81,ev=.382,kelvin=-.267,chroma=.959,fill=.752,floor=True)
    a.dolly('lectern','台口反打',3.75,'hall_lectern',18.53,
            [(.527,-.738,-.096),(-.611,.836,.125)],
            follow=[(1.132,0,.526),(-1.334,0,-.624)],zoom=24.649,
            aperture=2.4,ev=.411,kelvin=-.165,chroma=.932,fill=.819)
    a.dolly('balcony','楼座',4.25,'hall_balcony',21.87,
            [(-1.038,-.276,.245),(-.165,.031,.072),(.724,.331,-.069)],
            follow=[(-1.761,0,.761),(1.064,0,1.489)],zoom=22.48,
            aperture=2.3,ev=.368,kelvin=-.226,chroma=.931,fill=.746)
