"""P18 estimated section, metres in the avenue frame, door sill z = 0."""
# Width of hall remains conditional on the P16 working envelope of 50.60 m.
GLASS = 8.16
WEST = 9.04
HEIGHT = 13.45
SOFFIT = 2.46
OFFSET = 1.84
GLASS_TOP = 13.13
PIER = 2.88
TITLE = (20.77,7.36,2.67)
APRON = -2.592
LANDING = -1.458
GROUND = APRON-.098

# centre X, width, first riser Y, tread, number, lower Z, upper Z
FLIGHTS = ((-.25,22.20,-16.26,.39,7,APRON,LANDING),
           (-.17,21.00,-7.14,.35,9,LANDING,0.))
LOWER,UPPER=FLIGHTS
VANTAGE = (3.3775,28.165,-1.1152,.79,-3.10835,-.35799)
PHOTO = (9.095,48.025,14.7052,-1.5197,-12.004,-.202,1075.802)


def measurements():
    x,w,y,t,n,z,a=LOWER
    X,W,Y,T,N,b,h=UPPER
    return [GLASS,WEST,HEIGHT,SOFFIT,OFFSET,GLASS_TOP,
            w,-y,t*n,a,W,-Y,T*N,z,PIER,x,X]


def threshold(y):
    """Smooth eye datum. Place each riser at the midpoint of a tread interval."""
    def weight(b,t,n):
        return max(0,min(1,(y-b+t*.5)/(n*t)))
    return APRON+sum((h-z)*weight(b,t,n) for x,w,b,t,n,z,h in FLIGHTS)
