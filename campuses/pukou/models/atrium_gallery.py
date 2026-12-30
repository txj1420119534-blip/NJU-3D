"""Four arms of the polygonal gallery. No imagery is embedded in the plaques."""
from math import pi,atan2,hypot
import octagon as o
from octagon import M,HEIGHT
from octagon_shell import local,barrier,reserve,ALL,HIGH,SOFFIT,ROOF,TILES
from details import sign


def grate(p,f,a,b,l,h,n,bars=False,security=False):
    # Local y increases towards the exterior. The grille and transom
    # are on separate planes, with a transparent pane in the reveal.
    y=.117
    w=b-a
    centre=(a+b)/2
    mid=(h+l)/2
    p.wall(centre,y,mid,w,h-l,"curtain")
    for z in (l+.013,h-.372,h-.019):
        p.box(centre,y,z,w,.085,.045,"iron")
    for j in range(n+1):
        x=a+w*j/n
        p.box(x,y,mid,.047,.079,h-l,"black")
        if j<n:
            c=x+w/(n*2)
            p.box(c,y-.043,mid-.179,.024,.04,h-l-.351,"iron")
            f.box(c+.051,y-.08,mid-.242,.128,.026,.019,"chrome_edge")
    if bars:
        k=round(w/.17)
        for i in range(k+1):
            f.cyl(a+i*w/k,.029,l,.009,h-l,"dark",6)
        for z in (l+.118,(l+h-.362)/2,h-.374):
            f.box(centre,.032,z,w,.035,.027,"dark")
    if security:
        for z in (l+.423,l+1.402,h-.482):
            f.box(centre,.013,z,w,.037,.045,"dark")


def window(c,p,f,start,end,*,gate=False):
    l=.274
    r=end-start-.232
    w=end-start
    p.block(-.027,l,0.,.297,-.44,TILES-.322,"white_tile")
    p.block(r,w+.027,0.,.297,-.44,TILES-.322,"white_tile")
    for i,z in enumerate((0.,HEIGHT)):
        a,b=z+.951,z+2.712
        h=HEIGHT if not i else TILES-.333
        p.block(l,r,0.,.293,b,h,"pearl")
        if gate and not i:
            k=r-.753
            p.block(l,k,0.,.294,-.44,a,"pearl")
            grate(p,f,l,k,a,b,3,True)
            grate(p,f,k,r,.024,b,1,True,True)
            p.block(k,r,-.016,.296,-.198,.023,"slate")
        else:
            k=r
            p.block(l,r,0.,.293,z if i else -.44,a,"pearl")
            grate(p,f,l,r,a,b,3,not i)
        f.box((l+k)/2,-.017,a-.023,k-l+.018,.099,.046,"stone")
        f.box((l+k)/2,-.022,z+.069,k-l+.032,.057,.137,"smoke")
        for x in (l,r):
            f.box(x,.175,(a+b)/2,.064,.193,b-a,"dark")
    p.box(w/2,.142,ROOF-.147,w+.033,.313,.319,"white_tile")
    p.box(w/2,.141,ROOF+.017,w+.074,.367,.06,"stone")
    reserve(c,p,w/2,.155,w,.312,-.432,ROOF)


def bins(c,p,f,x,y,z):
    for j in range(2):
        u=x+.57*j
        p.frustum(u,y,z,(.191,.18),(.238,.224),.478,"guide_blue" if j else "court_table",8,pi/8)
        p.box(u,y,z+.483,.473,.437,.057,"dark")
        f.box(u,y,z+.522,.486,.456,.046,"ink")
        f.box(u,y-.201,z+.322,.216,.021,.171,"weatherbar")
        for d in (-.042,.006,.048):
            f.box(u,y-.214,z+.319+d,.127,.009,.018,"teal")
    reserve(c,p,x+.285,y,1.062,.459,z,z+.569)


def arrows(f,x,z,side):
    f.box(x,-.043,z,.302,.067,.148,"ink")
    f.box(x,-.08,z,.095,.013,.103,"hedge")
    f.box(x,-.09,z,.068,.009,.083,"jade_lite")
    for i in (-1,1):
        f.girder((x+.081*side,-.093),(x+.116*side,-.093),z-.009,z+.01,.013,"mint")
        f.tube((x+.094*side,-.094,z+.032*i),(x+.126*side,-.094,z),.009,"mint",6)
    f.cyl(x,-.043,z+.065,.01,2.310,"metal",7)
    f.box(x,-.044,z+.211,.034,.027,.026,"rail")
    f.box(x,-.043,z+2.328,.094,.072,.066,"metal")


def doorway(c,p,f,i):
    a=4.15019-M
    b=5.50878-M
    w=b-a
    mid=(a+b)/2
    # Outer casing occupies the measured span. The doors into the
    # four rooms are closed. Upper room numbers remain unverified.
    p.block(-.053,a,0.,.312,-.263,TILES-.334,"pearl")
    p.block(b,M+.017,0.,.312,-.263,TILES-.334,"pearl")
    for j,z in enumerate((0.,HEIGHT)):
        h=z+2.735986
        p.block(a,b,0.,.311,h,TILES-.336 if j else HEIGHT,"pearl")
        for x in (a+.035,b-.035):
            p.box(x,.097,z+1.368,.074,.212,2.736,"mahogany")
        p.block(a+.058,b-.058,.102,.211,z,h-.554,"mahogany")
        p.block(a+.071,b-.071,.119,.212,h-.479,h-.068,"pane1")
        for k in range(1,4):
            f.box(a+k*w/4,.091,h-.276,.037,.083,.467,"wood")
        for k in (h-.504,h-.035):
            p.box(mid,.086,k,w,.187,.081,"mahogany")
        f.box(mid+.234,.083,z+1.072,.008,.044,2.137,"leather")
        f.box(mid-.132,.085,z+1.759,.448,.046,.369,"timber")
        f.wall(mid-.132,.06,z+1.759,.411,.321,"pane0")
        f.box(mid+.12,.082,z+.994,.053,.061,.223,"brass")
        f.box(mid+.057,.037,z+1.031,.191,.033,.034,"brushed")
        for start,end in ((0.,a),(b,M)):
            f.block(start,end,-.043,.016,z,z+.145,"smoke")
        f.box(b+.438,-.039,z+2.167,.419,.052,.128,"guide_blue")
        if not j:
            sign(f,str(o.NUMBERS[i]),b+.438,-.069,z+2.163,.097,"white",spacing=.691,thick=.004)
        f.box(b+.344,-.017,z+1.187,.089,.045,.146,"metal")
        f.box(b+.344,-.046,z+1.201,.061,.016,.073,"ivory")
        if i in (0,2) or j:arrows(f,b+.793,z+.352,-1)
        if i in (1,3) and not j:
            f.box(M-.431,-.028,.399,.611,.283,.746,"red_lacquer")
            f.box(M-.431,-.182,.691,.512,.026,.102,"red")
            f.box(M-.431,-.032,1.48,.69,.085,.679,"metal")
            f.wall(M-.431,-.081,1.48,.595,.581,"green_glass")
            f.box(M-.431,-.092,1.56,.392,.017,.113,"white")
            reserve(c,p,M-.431,-.044,.626,.293,0.,.74)
    reserve(c,p,M/2,.148,M,.331,-.285,TILES)


def exhibit(f,x,z,scheme):
    """Small original geometric studies stand in for framed campus photos."""
    f.box(x,-.032,z,.804,.071,.707,"wood")
    f.box(x,-.076,z,.747,.019,.662,"brass")
    f.wall(x,-.088,z,.69,.61,"sand")
    f.wall(x,-.091,z+.054,.596,.419,"sky_glass")
    f.wall(x,-.095,z-.104,.595,.118,"hedge")
    f.wall(x,-.099,z+.005,.345,.143,"ivory")
    f.panel([(x-.248,-.104,z+.063),(x+.247,-.104,z+.063),(x,-.104,z+.226)],
            "red" if scheme==0 else "roof_dark")
    for j in range(-2,3):
        f.wall(x+.063*j,-.101,z+.001,.037,.091,"pane2")
    for j in range(-3,4):
        f.wall(x+.043*j,-.091,z-.232,.023,.023,"socle")


def notice(f,x,z):
    f.box(x,-.018,z,.926,.031,1.283,"mural_teal")
    f.wall(x,-.039,z+.004,.791,.819,"terrace_sand")
    for a in (-1,1):
        for b in (-1,1):
            f.wall(x-.136+.137*a,-.045,z+.049+.144*b,.208,.218,"clad")
    f.wall(x+.135,-.046,z-.259,.432,.099,"stone")
    f.wall(x+.241,-.046,z+.341,.261,.109,"stone")
    f.wall(x-.111,-.047,z+.034,.082,.051,"red_lacquer")
    sign(f,"1F",x-.198,-.041,z+.517,.113,"white",spacing=.853,thick=.005)
    for i in range(4):
        f.wall(x,-.04,z-.457-i*.039,.782-i*.057,.014,"cool_tile")


def knuckle(c,p,f,i):
    x,y=-.151,2*M+.03
    u,v=M+.017,M-.163
    w=hypot(u-x,v-y)
    angle=atan2(v-y,u-x)
    with p.at(x,y,0.,angle),f.at(x,y,0.,angle):
        p.block(-.031,w+.019,0.,.323,-.313,TILES-.327,"pearl")
        reserve(c,p,w/2,.148,w,.327,-.331,TILES)
        for z in (0.,HEIGHT):
            f.box(w/2,-.012,z+.068,w,.043,.141,"smoke")
            arrows(f,.417,z+.341,-1)
            f.box(w/2,-.016,z+2.721,w,.047,.031,"metal")
            if z>0:
                for k in range(3):
                    f.box(1.144+k*1.513,-.023,z+1.695,1.214,.037,.932,"mural_pale")
                    f.box(1.144+k*1.513,-.044,z+1.867,.811,.016,.284,"mural_teal")
                    for j in range(2):
                        f.box(1.144+k*1.513,-.045,z+1.581-j*.152,.76,.012,.043,"mural_grey")
            elif i==2:
                for k in range(2):
                    cx=1.669+k*.943
                    f.box(cx,-.022,1.96,.781,.046,.313,"interior")
                    f.box(cx,-.051,1.96,.712,.032,.252,"socle")
                    f.box(cx+.211,-.07,1.927,.181,.011,.051,"red")
            else:
                exhibit(f,1.996,1.753,i)
                if i==0:notice(f,2.964,1.626)
    p.block(x,x+.314,y-.092,3*M+.021,-.274,TILES-.341,"pearl")
    for z in (0.,HEIGHT):
        f.box(x-.013,(y+3*M)/2,z+.068,.052,3*M-y,.143,"smoke")
    reserve(c,p,x+.156,(y+3*M)/2,.315,3*M-y,-.32,TILES)


def galleries(c):
    for i in ALL:
        with local(c,"arm_"+str(i)) as p,local(c,"trim_"+str(i),1) as f:
            with p.at(0.,0.,0.,o.at_angle(i)),f.at(0.,0.,0.,o.at_angle(i)):
                with p.at(-M+.163,M,0.,pi/2),f.at(-M+.163,M,0.,pi/2):
                    doorway(c,p,f,i)
                with p.at(-M+.163,2*M,0.,pi/2),f.at(-M+.163,2*M,0.,pi/2):
                    window(c,p,f,2*M,3*M,gate=i==0)
                knuckle(c,p,f,i)
                if i in (1,3):
                    with p.at(-M,3*M-.096),f.at(-M,3*M-.096):
                        window(c,p,f,-M,0.)
                    if i==1:bins(c,p,f,-1.71,3*M-.462,0.)
                f.box(-M/2,2*M-.141,SOFFIT-.065,M,.029,.027,"metal")
                for x in (-1.144,-2.918):
                    f.cyl(x,2*M-.141,SOFFIT-.086,.024,.089,"rail",8)
