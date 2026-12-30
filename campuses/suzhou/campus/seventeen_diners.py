"""Small removable groups at the dining tables. Local front is positive X."""
from math import pi
from plants import bulb


def guest(m,k):
    # Canteen 16 chairs have 475 mm seats. Knees tuck under the tabletop.
    top=['shirt','ivory','redwood','denim','lilac','slate'][k]
    pants=['slate','charcoal','denim'][k%3]
    lean=.083 if k%2 else .022
    for side in (-1,1):
        hip=(0,.071*side,.553)
        knee=(.437,side*.096,.492)
        ankle=(.387+.053*side,.115*side,.124)
        m.tube(pants,hip,knee,.096,.073,n=8)
        m.tube(pants,knee,ankle,.073,.052,n=8)
        m.box('ivory',ankle[0]+.059,ankle[1],.061,.239,.112,.101)
        m.tube('white',ankle,(ankle[0]+.142,ankle[1],.085),.063,.042,n=7)
        elbow=(.196+.027*side,.218*side,.809)
        wrist=(.456,side*.156,.935+.061*side)
        m.tube(top,(lean,side*.159,1.084),elbow,.072,.061,n=8)
        m.tube(top if k%3 else 'peach',elbow,wrist,.06,.039,n=7)
        bulb(m,'peach',*wrist,.064,.044,.047)
        if side>0:
            for i in (-.009,.009):
                m.tube('oak',(.412,.194+i,1.039),(.61,.041+i,.901),.006,n=5)
    m.tube(top,(.001,0,.552),(lean,0,1.044),.149,.176,n=9)
    bulb(m,top,lean,0.,1.064,.17,.213,.119,8,5)
    m.tube('peach',(lean+.011,0.,1.074),(lean+.039,0.,1.24),.079,.074,n=8)
    bulb(m,'peach',lean+.061,-.006,1.298,.123,.105,.147,9,6)
    bulb(m,'hair',lean+.024,.003,1.393,.141,.115,.106,9,5)
    if k%2:
        bulb(m,'hair',lean-.055,0.,1.282,.078,.111,.138,8,4)
        bulb(m,'hair',lean-.127,.016,1.359,.074,.067,.07)
    m.box('green17',.613,.0,.833,.373,.475,.014)
    m.cylinder('ivory',.593,.004,.839,.887,.123,14)
    m.cylinder('paper',.593,.004,.881,.895,.102,14)
    for y,c in [(-.173,'green_lane'),(.18,'ribbon17')]:
        m.cylinder(c,.651,y,.841,.952,.046,10)
        m.cylinder('oak',.651,y,.948,.956,.037,10)


def install(patrons,tables,floor):
    for j,(x,y) in enumerate(tables):
        if (j+2*floor)%3:continue
        for side in ((-1,1) if j%2 else (1,)):
            code=(j//3+floor*2+(1 if side>0 else 0))%6
            patrons(code,x+.383*(1 if j%2==0 or side>0 else -1),y+side*.781,-side*pi*.5)
