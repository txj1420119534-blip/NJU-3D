"""Both directions along the residential courtyards and street-front edge."""
from ren_frame import east, CANOPY


def cases(track):
    out=[]
    def path(key,points,block=False,join=False):
        line=[(*east(x,y),.018) for x,y in points]
        if join:
            line=[(*q,.038) for q in CANOPY]+line
        out.append(track(key,line,block))
        if not block:
            out.append(track(key+'_back',line[::-1]))
    path('ren_gallery',[(37.34,31.9),(46.37,31.9)],join=True)
    path('ren_ball',[(37.34,-16.21),(37.34,-22.18),(24.67,-22.18),(12.61,-22.18)])
    path('ren_net',[(34.43,-24.25),(29.35,-24.25)],True)
    path('ren_shops',[(37.34,13.),(30.,13.),(29.1,23.83),
                     (4.78,24.81),(-11.04,25.5),(-11.04,11.)])
    path('ren_cafe_wall',[(-11.04,21.3),(-22.,21.3)],True)
    path('ren_17',[(37.34,28.),(37.34,35.32),(55.1,35.32),(55.1,41.58)])
    path('ren_pier',[(39.,37.32),(49.6,37.32)],True)
    path('ren_17_wall',[(53.,40.27),(53.,49.81)],True)
    path('ren_cross',[(37.34,27.38),(15.1,27.38),(15.1,53.23),(9.5,65.46),
                     (-14.13,65.46),(-14.13,110.07),(-14.13,121.58),(-20.21,125.45)])
    path('ren_clinic', [(-34.8,116.4),(-20.,116.4),(-20.,126.68)])
    path('yong_bend',[(-14.57,116.5),(-42.,116.5),(-69.21,107.88),
                      (-95.16,94.42),(-107.54,83.33),(-112.66,87.31)])
    return out
