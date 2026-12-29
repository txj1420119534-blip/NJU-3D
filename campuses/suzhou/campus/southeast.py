"""Innovation district and conference hotel. Approximate built elevations."""
from geometry import ring,mapxy


def institute(s,park):
    from tech import tower
    from tech_green import deck
    u,v=1188,781
    q=s.site('11_innovation','innovation_ring','科创大厦 | 环形园与广场',u,v,tags=(21,))
    q.cylinder('walk',0,0,-.144,-.024,104.6,99)
    q.circlewall('stone',0,0,94.3,94.3,2.61,-.053,.031,lo=-2.38,hi=2.51,n=86)
    q.circlewall('fern',0,0,88.21,88.21,1.89,-.047,.026,lo=-2.38,hi=2.51,n=86)
    import tech_ab
    from tech_crossing import crossing,southern_garden
    deck(s,park)
    crossing(s,park)
    southern_garden(s,park)
    for k in range(2):tower(s,park,k)
    for key in 'ab':tech_ab.tower(s,park,key)
    import tech_cafe,tech_west
    tech_cafe.build(s,park)
    tech_west.build(s,park)
    # Outline for automatic roadside planting, separate from the building asset.
    s.avoid(q,ring(0,0,104.9,104.9,60))


def build(s,park):
    import tech_frame,conference_frame,conference
    institute(s,park)
    conference.build(s,park)
    tech_frame.views(s)
    conference_frame.views(s)
    for k,title,a,b,lens in [
            ('Science','科创大厦',(1108,680,1.68),(1172,753,21.1),21),
            ('Innovation','科创庭院',(1187,873,4.1),(1187,748,17.67),28),
            ('Forum','国际学术交流中心',(1201,997,1.62),(1251,936,27.67),19),
            ('ForumHigh','交流中心内庭',(1259,934,40.1),(1257,926,0),21),
            ('SouthEast','东南组团',(1000,1120,146),(1191,773,13),34),
            ('EastField','东区运动场',(1027,601,1.62),(928,450,10.61),39),
            ('EastGroup','东区组团',(1277,100,361),(940,466,4),31)]:
        s.camera(k,title,(*mapxy(*a[:2]),a[2]),(*mapxy(*b[:2]),b[2]),lens)
