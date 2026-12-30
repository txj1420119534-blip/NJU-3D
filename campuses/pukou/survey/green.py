"""Low east corner of Yuying Road. Arc and pier dimensions from green_fit."""
from math import sin,cos
import numpy as np

X,Y,Z=-301.883438,-117.698997,4.964572
PITCH,YAW,CURVE=.607670,-.204469,-.010573
GRADE,QUAD=-.024742,-.000359
TX,TY,TZ=-298.050452,-111.113988,4.963624
SPAN,TOP,ANGLE,SLOPE=3.592984,2.081793,.020238,-.009814
POSTS=range(-6,6)
EDGE=.893
ROAD=.094
STUD=.023
LAMP=(-273.158,-126.574)
SORT=(-280.925,-124.189)
SIGN=(-279.508,-124.277)
LIMB=[(-279.66,-129.074),(-277.731,-125.83),(-276.232,-122.674),
      (-274.13,-119.294),(-268.711,-115.313),(-265.307,-113.08)]


def arc(k,d=0.):
    u=k*PITCH
    a=YAW+u*CURVE
    return (X+(sin(a)-sin(YAW))/CURVE-d*sin(a),
            Y-(cos(a)-cos(YAW))/CURVE+d*cos(a))


def pier(i):
    u=SPAN*i
    return TX+cos(ANGLE)*u,TY+sin(ANGLE)*u,TZ+SLOPE*u


def border():
    import verge
    left=[(-324.884,-116.453),(-318.681,-116.318),(-310.349,-116.641),
          (-304.214,-116.896)]+[arc(i,EDGE) for i in range(-2,37,2)]
    arm=[(-279.692,-123.841),(-278.038,-121.09),(-275.816,-117.374),
         (-270.183,-113.411),(-266.39,-111.178)]
    # A lamp and two pairs of trunks sit on the rounded inside corner.
    right=[(-264.074,-114.931),(-267.364,-117.086),(-272.355,-120.791),
           (-273.874,-123.993),(-273.947,-125.767),(-273.428,-127.793),
           (-272.828,-128.683),(-270.848,-130.301),(-268.31,-134.263),
           (-266.346,-135.985),(-263.239,-138.824),(-260.549,-141.785),
           (-258.148,-144.607),(-255.118,-148.938)]
    return verge.spline(left+arm,.231),verge.spline(right,.223)


def widening():
    from shapely.geometry import Polygon
    one,two=border()
    p=Polygon([*one.coords,*two.coords,(-260.756,-152.423),
               (-276.163,-136.01),(-291.981,-124.999),(-311.41,-120.91),(-324.611,-121.43)])
    if not p.is_valid:raise ValueError("Inspect the corner")
    return p


def grade(s):
    # Preserve the surveyed commercial stairs on the south side, the
    # point controls at the bollards and the crossfall under the bicycles.
    x,y=s.xx,s.yy
    w=np.clip((x+304.)/5.38,0.,1.)*np.clip((-x-248.)/12.,0.,1.)
    crest=np.clip((x+292.)*.984,0.,17.884)
    # Feather the east edge into the continuing downhill carriageway.
    crest+=np.clip((x+279.)*.64,0.,9.81)
    w*=np.clip((y+128.+crest+np.clip((x+279.)*1.32,0.,14.))/(
        6.72+np.clip((x+279.)*1.32,0.,14.)),0.,1.)*np.clip((-y-93.)/13.53,0.,1.)
    w*=np.clip((y+151.7)/12.141,0.,1.)
    w*=np.maximum(np.clip((x+288.)/3.722,0.,1.),np.clip((y+128.)/3.95,0.,1.))
    # The curved outer ribbon is wider than the centreline asphalt.
    # Reach the observed grade before the studs on the north.
    w=np.maximum(w,np.clip((x+300.)/4.0,0.,1.)*np.clip((-x-272.)/6.83,0.,1.)
                 *np.clip((y+128.)/4.,0.,1.)*np.clip((-y-104.)/8.,0.,1.))
    # A coarse cell spans the stop line and the outer curve. Blend the
    # first node across the grade break to keep the stone seats supported.
    taper=np.clip((s.step-4.)/4.,0.,1.)
    w*=1.-.546*taper*np.clip(1.-abs(x+296.)/7.464,0.,1.)*np.clip(1.-abs(y+120.)/7.4,0.,1.)
    u=np.arange(-23.,49.)
    xx,yy=np.array([arc(i) for i in u]).T
    d=np.interp(x,xx,u)*PITCH
    a=np.interp(x,xx,yy)
    z=np.maximum(4.209,Z+d*GRADE+d*d*QUAD-STUD)
    b=np.clip((y-a-1.534)/np.maximum(TY-a-1.534,2.31),0.,1.)
    z+=b*(TZ+SLOPE*(x-TX)+.057-z)
    old=s.zz.copy()
    # The lamp lies on the crown of the east fork.
    z+=.234*np.exp(-((x-LAMP[0])/5.457)**2-((y-LAMP[1])/5.8)**2)
    s.zz[:]=old+w*(z-ROAD-old)
    fx=np.clip((x+336.701)/14.421,0.,1.)*np.clip((-x-263.447)/12.955,0.,1.)
    east=(TZ+SLOPE*(x-TX)-.042)
    fy=np.clip((y+116.02)/4.02,0.,1.)*np.clip((-y-89.43)/15.331,0.,1.)
    # In an 8 m mesh the anchors at y = -112 also carry both tyres of
    # the hire bikes. Preserve the original lane crossfall at those nodes.
    fy*=np.maximum(np.clip((x+304.)/5.911,0.,1.),np.clip((y+112.)/3.892,0.,1.))
    s.zz[:]+=fx*fy*(east-s.zz)
    # The old grid descended very abruptly beside the market, leaving
    # a slope across the road steeper than its gradient towards the east.
    q=np.clip((x+282.)/10.22,0.,1.)*np.clip((-x-244.)/6.918,0.,1.)
    q*=np.clip((y+177.)/19.171,0.,1.)*np.clip((-y-122.)/18.64,0.,1.)
    # The posts and the final trail section in ridge.py have independent
    # height control. Their coarse samples are shared by the east junction.
    q*=np.maximum(np.clip((y+152.)/9.74,0.,1.),np.clip((-x-264.)/6.46,0.,1.))
    dz=np.interp(x,[-282.,-275.6,-266.63,-261.41,-257.174,-248.43],
                   [4.091,4.071,3.914,3.634,3.409,2.692])
    s.zz[:]+=q*(dz-s.zz)


# North and west boundaries seen in 2-02 left. Continue behind the
# clipped edge of the market stair. Rear planting depths inferred.
SOIL=[(-283.921,-142.78),(-282.421,-140.729),(-280.703,-139.064),
      (-278.97,-138.978),(-275.801,-140.894),(-272.233,-143.876),
      (-270.901,-146.642),(-273.19,-149.61),(-275.58,-148.546),(-283.561,-148.568)]
AXES=[(-282.61,-143.312),(-281.867,-141.718),(-280.457,-140.453),(-278.876,-140.181),
      (-277.235,-141.323),(-275.517,-142.364),(-273.852,-143.874),(-272.536,-145.484),
      (-282.221,-146.661),(-280.461,-146.875),(-278.708,-147.069),(-276.997,-147.11),
      (-275.013,-147.017),(-273.264,-147.689),(-281.914,-144.787),(-280.64,-142.29),
      (-278.676,-142.219),(-276.725,-143.527),(-275.458,-145.214),(-279.712,-144.547),
      (-277.786,-144.97)]
LIDS=[(-275.72,-133.856,.331),(-273.656,-133.579,.343),(-266.754,-138.824,.396)]
