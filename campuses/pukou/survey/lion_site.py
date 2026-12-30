"""2-01 in the common campus frame. Estimated with lion_fit.py."""
CAM=(-166.284463,154.559139,-1.192274,.599308,.296206,-.193301)

# Portal and kiosk on opposite sides of the last two spaces.
LAMP=(-168.361,-148.525)
POSTS=((-179.546,-147.289),(-177.637,-147.264))
# Plane of the plaque, first estimate in metres. The west end is the
# best-constrained corner in both images. Positive Y points into the hill.
X=-168.891
Y=-136.788
Z=-2.055
SPAN=4.004
RISE=1.356
CUT=-.704
# West edge of the offset north branch as read at two assumed elevations.
BEND=((-165.46,-148.934),(-164.16,-148.911),(-162.821,-148.578),
      (-161.19,-147.662),(-160.13,-146.806),(-159.36,-145.731),
      (-158.86,-144.317),(-158.477,-142.159),(-158.043,-137.729),
      (-157.783,-134.183),(-157.783,-130.46))
# Surface not confirmed. Keep this footpath behind the monument and
# behind the upper canopy instead of running through the parking row.
TRAIL=((-157.7,-136.935),(-159.73,-136.816),(-160.664,-135.988),
       (-161.074,-134.543),(-161.358,-132.184),(-162.015,-130.588),
       (-163.64,-129.052),(-166.76,-128.837),(-169.784,-129.213),
       (-175.212,-130.141),(-183.36,-131.32),
       (-192.479,-132.853),(-201.806,-134.217),(-211.765,-134.173),
       (-224.698,-131.052),(-235.481,-126.731),(-237.338,-122.985),
       (-235.438,-119.198),(-224.318,-113.517),(-220.,-110.),
       (-222.772,-103.727),(-231.61,-97.35),(-237.658,-89.115),
       (-235.208,-84.776),(-227.676,-81.96),(-211.211,-80.658),
       (-205.614,-78.294),(-201.66,-72.684),(-200.453,-63.286),
       (-197.884,-53.724),(-197.515,-44.02))
PATH_WIDTH=2.185


def grade(site,smooth):
    """Set the forecourt and keep the turn low enough to see the plinth."""
    import numpy as np
    a,b=site.xx,site.yy
    west=smooth((a+186.)/9.)
    east=smooth((-143.-a)/7.)
    south=smooth((b+160.)/4.)
    north=smooth((-108.-b)/13.)
    # Match the foreground at calibration station 2-01, rise at the
    # verge, flatten under the plaque. Blend into the uphill walk.
    h=np.interp(b,[-158.,-152.,-148.,-144.,-140.,-136.,-132.,-128.,-115.],
                [-2.751,-2.789,-2.727,-2.467,-2.193,Z,-2.021,-1.973,-1.747])
    low=np.interp(b,[-158.,-148.,-142.,-137.,-126.,-111.],
                   [-2.812,-2.804,-2.638,-2.495,-2.106,-1.803])
    # Retain the mound under the path and a gentle crossfall along the street.
    h+=smooth((a+164.)/6.3)*(low-h)
    h+=np.clip((-178.-a)*.006,-.042,.063)*smooth((b+143.)/7.)
    h+=np.maximum(-171.-a,0.)*.022*smooth((b+148.)/12.)
    site.zz+=east*west*north*south*(h-site.zz)


def hill(site,smooth):
    """A provisional footpath cut. Keep both street crowns unchanged."""
    import numpy as np
    import shapely as sh
    q=sh.LineString(TRAIL)
    x,y=site.xx,site.yy
    use=(x>-250.)&(x<-157.)&(y>-148.)&(y<-44.)
    xy=sh.points(x[use],y[use])
    u=sh.line_locate_point(q,xy)
    d=sh.distance(q,xy)
    # The first switchback climbs to the grassy knoll. Stay clear
    # of the surveyed lanes near residence 1 at the far end.
    stations=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(TRAIL,axis=0),axis=1))]
    controls=[(7,-2.074),(8,-2.012),(9,-1.746),(10,-.916),(11,.197),
              (12,1.281),(13,2.492),(14,3.691),(15,3.836),(16,3.807),
              (17,3.967),(18,4.66),(19,4.611),(20,4.132),(21,3.114),
              (22,2.342),(23,2.337),(24,2.274),(25,2.137),(26,1.89),
              (27,1.341),(28,.347),(29,-.611),(30,-.897)]
    h=np.interp(u,[stations[k] for k,z in controls],[z for k,z in controls])
    # In small axis builds the student-road grading is absent. Keep the
    # trail descending all the way to the street instead of mixing in a
    # low DEM sample one cell before the crossing.
    end=smooth((q.length-u-4.)/4.) if getattr(site.c,"gables",False) else 1.
    w=smooth((u-17.)/11.)*smooth((12.28-d)/6.23)*end
    site.zz[use]+=w*(h-site.zz[use])


def walks():
    import numpy as np
    trail=np.asarray(TRAIL)
    # Protect the turns when walks.py fits a cubic through the controls.
    dense=[]
    for a,b in zip(trail[:-1],trail[1:]):
        steps=max(1,round(np.linalg.norm(a-b)/2.73))
        dense.extend((a+(b-a)*k/steps).tolist() for k in range(steps))
    dense.append(TRAIL[-1])
    near=[(-185.845,-154.318),(-180.266,-154.709),(-173.483,-154.98),
          (-169.271,-154.934),(-166.281,-154.549),(-164.518,-154.244),
          (-161.275,-152.842),(-158.28,-149.375),(-156.964,-144.8),
          (-156.187,-140.038),(-156.297,-138.532),(-156.71,-137.7)]
    branch=[(-167.557,-184.703),(-167.271,-175.087),(-166.616,-166.106),
            (-165.323,-161.948),(-163.266,-158.756),(-159.727,-156.519),
            (-156.352,-153.717),(-154.52,-148.867),(-154.196,-142.223),
            (-154.042,-132.306),(-153.88,-126.272),(-154.202,-116.108),
            (-155.081,-110.836)]
    return [("StoneHill","世纪雄狮 · 绕入桃花山经一舍东侧至思源南（推定）",1.41,near+dense),
            ("StoneBend","行知路 · 穿过育英路向北（推定）",1.36,branch)]


def gaze(key,x,y,z,u,v,h,d,blend):
    # Watch the stone from the road, return to the sidewalk, then turn
    # towards the back of the plinth while walking uphill.
    if key=="StoneHill":
        weight=blend(d,3.,10.)*blend(d,33.4,22.)+.88*blend(d,42.,49.)*blend(d,61.5,54.)
    else:
        weight=.9*blend(d,9.,21.)*blend(d,58.,47.)
    return u+weight*(X+.49-u),v+weight*(Y+1.15-v),h+weight*(.417-h)
