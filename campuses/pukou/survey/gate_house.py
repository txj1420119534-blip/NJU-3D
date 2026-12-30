"""Working measurements of the paired porticoes at Xuefu Road. See gate_house_fit."""
import stations as s

# Half separation, roof front, breadth, depth and height, pillar pitch,
# front setback, top of fluting and ground floor above the gate datum.
HOUSE=(26.169088,-6.724240,12.110125,8.391084,5.627575,3.713757,.434427,3.896396,.201593)
X,Y,W,D,H,PITCH,SET,NECK,DECK=HOUSE
BACK=Y+D
C=(-.761667,-13.011861,.675766,-41.292876,.077976,.722699)
HISTORY=(-.793017,47.058388,1.742873,3.569443,7.007461,-.466757)


def station(pose):
    x,south,z,*angles=pose
    return (x,south-s.GATE,z+s.ENTRY,*angles)


def windows():
    # Front at A, both side faces at B. Rear cameras at C are independently
    # located from the towers. The archival lens is rounded to 924 pixels.
    a=station(s.A)
    b=station(s.B)
    c=station(C)
    return {
        "southRecord":("YXNDTP-08-073","f",station(HISTORY),1848,37,543,1774,786),
        "southGroup":("1-01","f",a,2432,144,797,2152,604),
        "southWest":("1-01","f",a,4864,480,1867,1110,523),
        "southEast":("1-01","f",a,4864,3490,1991,1110,523),
        "southCourtW":("1-12","l",b,2560,1922,912,638,560),
        "southCourtE":("1-12","r",b,2560,0,912,638,560),
        "southReverseW":("1-13","l",c,2240,996,644,956,676),
        "southReverseE":("1-13","b",c,2240,0,644,921,676),
        "southArch":("1-12","f",b,1702,179,358,1255,717),
    }


def cameras(c):
    def at(x,y,z):return (x,s.GATE+y,s.ENTRY+z)
    for name,label,eye,target,f in [
        ("SouthPorch","西侧廊柱",(-18.45,-12.92,1.71),(-26.,-4.51,2.383),23.6),
        ("SouthLedge","东廊下入口", (17.82,-7.29,1.653),(26.308,-4.886,1.954),22.7),
        ("SouthCanopy","西廊下的檐口",(-29.44,-8.648,1.753),(-26.11,-5.66,3.232),20.),
        ("SouthCorner","东侧门房背面", (21.802,9.02,1.671),(26.198,1.241,2.449),21.4),
        ("SouthPiers","内侧向西",(-8.21,6.437,1.811),(-23.331,-.021,2.43),22.64),
        ("SouthOut","校内回望南一门",(-.023,23.672,1.765),(.06,.11,4.253),16.86),
        ("SouthWing","门楼与两翼",(-25.86,-36.71,20.631),(1.842,-1.276,2.691),24.87),
    ]:
        c.camera(name,"南一门 · "+label,at(*eye),at(*target),f)
