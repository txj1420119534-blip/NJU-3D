"""A single campus, through the course of a day. Editorial times in seconds.

A technical tour with two uninterrupted long takes. The sunset compresses
time, the fountain follows the separate 24 second score. Daylight is an
art direction cue, not a report of a particular calendar date.
"""
import argparse
from pathlib import Path
import sys


HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from director import Director, FPS, smooth, axis, reel, alignment


def arrival(d,service):
    d.shot('RailAbove',8,(22,36,-6),(-27,0,0),1.06,actors=True)
    d.shot('RailFly',6,(-13,28,-2),(32,0,0),1.06,actors=True,mood='gold')
    d.shot('RailPlatform',5,(.28,2.2,0),(-3,0,0),1.06,actors=True,mood='gold')
    d.shot('Metro',5,(19,21,-4),(26,0,0),1.,actors=True)
    # Follow both walkers into the avenue. Keep the parallel bike
    # racks in the left edge instead of pushing into the pedestrians.
    d.views['JinDaWalk']=dict(d.views['JinDaWalk'],eye=[32.11,-404.73,-2.33],
                              aim=[26.6,-377.6,-2.06],lens=33.2)
    d.shot('JinDaWalk',6,(.064,4.19,.072),(-.16,0.,.197),1.019,actors=True,ev=.726)
    d.shot('Inscription',8,(3.8,1.8,-.08),(.3,0,0),1.04,actors=True)
    d.shot('Gold2',5,(.53,.22,0),(-1.16,0,0),1.,focus=7.32,aperture=.012)
    d.put('AxisToLibrary',axis(service),actors=True)


def stacks(d):
    d.shot('du_scroll',6,(.84,.78,0.),(4.4,0.,-.38),1.045,indoor=True,ev=1.414)
    d.shot('du_mezzanine',5,(-1.8,-.17,.28),(-.7,0.,.69),.976,indoor=True,ev=1.433)
    d.shot('du_mahogany',6,(-.23,1.38,.007),(-.11,1.,.33),1.,indoor=True,ev=1.781)
    d.shot('du_studyline',5,(-.24,1.93,.09),(-.8,0.,.14),1.027,indoor=True,ev=1.383)
    d.shot('du_fins',5,(2.39,-.5,-.26),(1.,0.,4.7),.968,haze=.73)
    d.shot('Bridge',5,(.76,-1.04,.69),(1.,0.,-.9),.953,mood='day')


def classes(d,route):
    d.shot('Teach_S1',5,(2.83,1.49,.32),(.3,0.,-.34),1.056)
    d.shot('Teach_S3',5,(-1.83,.5,.23),(-.92,0.,1.8),1.051)
    if route['fps']!=FPS:
        raise ValueError('Check teaching shot rate')
    stream=[]
    for j,f in enumerate(route['frames']):
        t=(j+1)/FPS
        inside=smooth((t-28.3)/5.)
        ev=.34+.18*smooth((t-8)/3.)+.717*inside+.104*smooth((t-40.1)/4.)
        stream.append(dict(f,mood='day',ev=float(ev),indoor=t>=30))
    d.put('StairsToLecture',stream)
    d.shot('Teach_lectern',5,(1.06,.31,.02),(-1.5,0.,.18),1.,ev=1.333,indoor=True)
    d.shot('Teach_court',5,(-.706,.81,.18),(-1.,0.,.88),1.04,ev=.62)


def neighbourhood(d):
    d.shot('Athletics',5,(32.,28.,-5.),(-4.,0.,2.),1.04)
    d.shot('Gym',5,(-21.,25.,-7.),(5.,0.,2.),1.15)
    if 'Gym2025' in d.views:
        d.shot('Gym2025',5,(1.771,1.726,.072),(-.81,0.,1.1),1.093,ev=.511)
    else:
        d.shot('GymVR',5,(3.1,6.32,1.14),(3.6,0.,-4.2),1.13)
    d.shot('JingwenRise',6,(7.86,4.55,2.),(-.29,0.,-.96),.97)
    d.shot('MuseumDetail',4,(.84,1.32,-.16),(-1.11,.9,.79),1.047,ev=.671)
    # At 30 mm the closing position clipped the top of the tower.
    d.shot('OfficeWide',5,(-3.55,3.62,-.58),(-.84,0.,-.42),1.121,
           prime=26.2,aim_lift=1.37,mood='gold')
    d.shot('Xingyun2025',5,(-3.1,2.74,.24),(3.3,.51,.28),1.02)
    # Move north of the intervening parapet. The registered south
    # frame is kept as a still for comparison with the reference.
    source=d.views['HotelSouth']
    d.views['HotelCourt']=dict(source,eye=[251.5,-95.,35.21],lens=48.45)
    d.shot('HotelCourt',5,(-16.,4.6,3.08),(-2.4,.14,1.22),1.035)
    d.shot('Life_Cheng',5,(1.69,2.91,.21),(.3,0.,-.11),1.093)
    d.shot('Life_Canteen',5,(1.58,1.53,-.036),(.25,0,1.59),1.057)
    d.shot('Life_Hub',4,(-1.,2.56,.06),(-1.53,0.,.32),1.034,
           prime=17.66,eye_lift=0.26,aim_lift=4.41)
    d.shot('Science',6,(33.,31.,-6),(-8.,0.,7.),1.071,haze=.77)
    d.shot('Astro',7,(17.,8.56,-2.1),(-1.45,0.,2.2),1.024,mood='gold',ev=.604)
    d.shot('North_24',6,(-32.,-17.,4.78),(-3.,0.,2.),.973,mood='gold',haze=.714)
    d.shot('Humanities',5,(-34.,46.,-8.),(8.,0.,4.),1.071,mood='gold')
    d.shot('XXH_Air',6,(12.,7.,-2.),(-1.,0.,0.),1.,mood='gold',ev=.762)
    # Lower the camera below the eaves so the right-to-left tablet fits
    # between the round tile ends and the top of the glazed doors.
    d.shot('XXH_Quay',5,(-1.43,1.56,.02),(-.58,0.,0.),1.038,
           prime=56.8,eye_lift=-2.4,aim_lift=.22,mood='gold',ev=.912)
    d.shot('XXH_Reed',6,(.014,2.31,.03),(.06,0.,.11),.972,mood='gold',ev=1.112)
    d.shot('XXH_Channel',4,(-.83,.52,.02),(-.22,0.,.12),1.046,mood='gold',ev=.954)


def shore(d):
    d.shot('L09H',5,(.82,.28,.13),(.5,0.,.88),1.,label='LotusBank',day=.81,bearing=224.5,elevation=23.8,ev=.597)
    d.shot('L23H',13,(1.22,.2,.19),(1.,0.,-6.5),1.043,label='Afterglow')
    # Accelerated change in irradiance. Interpolate the colour of the sky
    # continuously and avoid the midday discontinuity of the polar angle.
    for i,f in enumerate(d.frames[-13*FPS:]):
        a=smooth(i/(13*FPS-1))
        f.update(bearing=float(221.+41.*a),elevation=float(30.6-26.2*a),
                 day=float(.59+2.41*a),ev=float(.45+.78*a),haze=.938)
    # Keep absolute elapsed time in the rig. A full 24 s cycle across
    # three angles preserves phase and jet motion through both edits.
    d.shot('BlueHigh',7,(-6.38,4.29,-1.4),(-1.4,0.,-.62),1.084,
           label='FountainHigh',fountain=True,ev=1.338)
    d.shot('Mist',6,(1.44,1.55,-.15),(.44,0.,.39),1.039,
           label='FountainWater',fountain=True,ev=1.228)
    d.shot('LakeBlue',11,(-2.71,-2.66,.33),(-1.,0.,-.42),.942,
           label='FountainShore',fountain=True,ev=1.294)
    d.shot('L5',9,(22.,-46.,21.),(-.7,0.,3.5),.973,label='XianlinNight',
           day=3.,bearing=262.,elevation=4.4,ev=1.52,haze=.9)


def tour(views,library,lecture):
    data=alignment.metadata(reel.read(library/'library.json'))
    for k,q in data['cameras'].items():
        views['du_'+k]=q
    d=Director(views)
    arrival(d,reel.read(library/'service.json'))
    stacks(d)
    classes(d,reel.read(lecture))
    neighbourhood(d)
    shore(d)
    return d


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('library',type=Path)
    p.add_argument('lecture',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('views',type=Path,nargs='+')
    p.add_argument('--cache',type=Path)
    p.add_argument('--actions',type=Path,action='append')
    o=p.parse_args()
    v={}
    for f in o.views:
        for name,frame in reel.read(f).items():
            if name in v:
                raise ValueError('Camera used twice: '+name)
            v[name]=frame
    edit=tour(v,o.library,o.lecture)
    edit.pack(o.output,o.cache,o.actions)
    print(len(edit.cuts),'shots, seconds',len(edit.frames)/FPS)
