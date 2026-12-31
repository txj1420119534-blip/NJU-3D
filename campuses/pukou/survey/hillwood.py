"""Tree envelopes east of the upper bend of Jinling Avenue (metres)."""
import yun


# Camera index, face, raw rectangle (x, y, width, height) and scale.
SHOTS={
    "woodRise":(2,"back",0,5353,2394,1437,.55),
    "woodEast":(1,"front",2151,4578,2347,1418,.62),
    "woodNotch":(2,"back",2067,5659,1791,1419,.65),
    "woodSummer":(0,"left",4189,5072,2902,1312,.45),
    "woodForks":(2,"back",1045,5689,1380,861,.95),
    "woodStems":(1,"front",1726,4905,1494,863,.96),
}


def windows():
    data={}
    for name,(i,side,x,y,w,h,s) in SHOTS.items():
        uid,_,n,*_=yun.VIEWS[i]
        pose=yun.corrected(i,yun.stations()[i])
        a,b,c,d,e=(round(s*k) for k in (n,x,y,x+w,y+h))
        if not (0<=b<d<=a and 0<=c<e<=a):raise ValueError((name,d,e))
        data[name]=(uid,side[0],pose,a,b,c,d-b,e-c)
    return data


KEY="woodGrove"
# 2-17 back (x,y), 3-13 front (x only), estimated relative height.
# Marker heights vary along the pale part of the stem. They do not
# represent ground contacts or matching branch tips.
PAIRS=[(285,606,416,27.3),(541,538,656,27.7),
       (838,479,829,28.8),(945,511,901,27.4)]
TREES=[(-572.12,137.80),(-558.67,141.26),(-541.26,133.59),(-534.95,131.24)]

# Discontinuous bamboo crown edge in winter views. Values are upper
# estimates along its northern side, not a tree or species inventory.
LIMITS=[(-616.,121.,9.8),(-608.,123.,10.5),(-600.,125.,11.4),(-590.,125.,10.),
        (-581.,125.,11.5),(-572.,128.,10.5),(-562.65,128.65,11.812),(-557.,129.,11.9),
        (-550.,126.,12.43),(-545.7,123.91,11.8),(-542.6,122.1,11.97),(-538.,119.,12.7),
        (-534.1,118.55,12.37),(-530.6,118.15,12.36),(-526.09,116.64,12.573),
        (-523.45,117.15,9.82),(-522.35,104.,10.28),(-520.39,95.67,9.86),(-518.3,91.74,9.7),
        (-514.6,92.75,9.63),(-511.45,88.6,9.541),(-509.7,86.2,9.1),(-506.,98.9,10.66),
        (-501.9,98.,9.1),(-497.73,101.3,11.9),(-493.9,105.4,12.13)]
PATCHES={"north":(-596.,-541.,157.,225.),"clinic":(-618.,-548.,116.,129.),
         "south":(-550.,-518.,91.,116.),"east":(-516.,-493.,115.,132.)}


# Limit new planting to the inner side of the avenue. The upper branches
# taper on either side of the annex. Preserve the earlier courtyard.
BORDER=[(-631.03,124.12),(-624.53,114.32),(-564.85,114.32),(-557.61,68.72),
        (-525.56,64.41),(-492.49,64.08),(-490.16,100.31),(-486.9,121.43),
        (-486.81,136.14),(-501.49,138.74),(-524.29,142.82),(-529.51,187.52),
        (-527.27,200.32),(-504.76,207.8),(-493.82,221.09),
        (-498.87,248.79),(-543.61,244.17),(-561.31,235.29),(-585.37,218.73),
        (-602.04,204.83),(-611.17,187.34),(-620.06,163.44),(-628.83,145.42)]


def belt():
    import shapely as sh
    return sh.Polygon(BORDER)


# The illustrative stem in the old stock closes four observed step
# edges when drawn with a dense summer crown. Keep its early position,
# height and heading. Only change the branching season.
CORNER=(-487.426,138.636,10.275,4.69991)

def old_stock():
    import shapely as sh
    area=belt()
    sh.prepare(area)
    def changed(x,y):
        if not (-632.<x< -486. and 64.<y<249.):return False
        if abs(x-CORNER[0])<.01 and abs(y-CORNER[1])<.01:return True
        return sh.contains_xy(area,x,y)
    return changed
