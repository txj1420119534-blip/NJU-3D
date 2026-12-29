"""Optional fit-out study for the Science Hall, without a verified floor plan."""
from math import pi
from details import sign


def auditorium(c,key):
    """Sight lines and aisle-scale elements. No claim of seat capacity."""
    textile=c.part(key,"seating",1)
    stage=c.part(key,"proscenium",1)
    back=c.part(key,"aisles",1)
    for j in range(19):
        y=23.2+j*1.57
        z=-j*.12
        for i in range(-14,15):
            if abs(i) in (0,8):continue
            # Keep a rear-facing wooden seat shell, inset trim and tablet
            # distinct from the acoustic upholstery towards the stage.
            x=7.5+i*1.13
            p=textile
            p.box(x,y-.467,z+.705,.882,.071,.815,"mahogany")
            p.box(x,y-.527,z+.684,.766,.046,.54,"timber")
            p.box(x,y-.557,z+.934,.812,.037,.043,"brass")
            p.box(x,y-.512,z+1.053,.171,.025,.071,"metal")
            p.box(x,y-.312,z+.79,.876,.117,.623,"seat")
            p.box(x,y-.403,z+1.135,.734,.165,.114,"seat")
            for a in (-1,1):
                u=x+a*.458
                p.box(u,y-.018,z+.326,.07,.319,.62,"iron")
                p.box(u,y+.023,z+.644,.104,.679,.063,"oak")
                p.box(u,y-.059,z+.038,.126,.413,.056,"rail")
        if j%2==1:
            for i in (-14,-9,-7,-1,1,7,9,14):
                x=7.5+i*1.13
                u=x+(.477 if i in (-9,-1,7,14) else -.477)
                back.box(u,y-.041,z+.242,.069,.293,.13,"iron")
                back.box(u,y-.196,z+.247,.046,.02,.067,"beam")
        for i in (-16.5,-8,0,8,16.5):
            x=7.5+i*1.13
            back.box(x,y-.677,z+.052,.96,.078,.015,"stair")
    # Rear cross-aisle and side walls. Narrow luminous rails locate exits.
    for side in (-1,1):
        x=7.5+side*19.93
        with back.at(x,38.2,0,side*pi/2):
            for i in range(-9,11):
                u=i*1.88
                back.box(u,.131,1.83,1.789,.129,6.16,"wood" if i%4 else "timber")
                for k in range(5):
                    back.box(u-.654+k*.33,.209,3.39,.024,.045,1.97,"shade")
                back.box(u,.182,.53,1.86,.113,.107,"bronze")
            for y in (-14.,12.):
                z=-1.73 if side*y>0 else -.16
                back.box(y,.276,z+1.36,2.41,.169,2.71,"dark")
                for v in (-1,1):
                    back.box(y+v*.552,.37,z+1.319,1.072,.079,2.57,"mahogany")
                    back.box(y+v*.45,.422,z+1.18,.75,.065,.06,"chrome")
                back.box(y,.366,z+2.92,.979,.139,.29,"teal")
                sign(back,"出口",y,.458,z+2.91,.175,"ivory",spacing=1.46,yaw=pi)
        for i in range(5):
            y=22.8+8.3*i
            z=-i*.63
            back.tube((x-side*.47,y,z+.03),(x-side*.47,y,z+.976),.031,"brass",8)
            back.tube((x-side*.47,y,z+.976),(x-side*.47,y+6.9,z+.481),.041,"wood",8)
    # Rear acoustic cladding and projection booth are a sight-line study.
    # The approach behind the audience remains open into the foyer.
    back.box(-2.45,16.132,3.254,4.104,.143,.287,"wood")
    back.box(-2.45,16.202,3.662,1.176,.129,.342,"teal")
    sign(back,"出口",-2.45,16.28,3.649,.18,"ivory",spacing=1.48,yaw=pi)
    for i in range(23):
        x=-11.831+i*1.756
        if abs(x+2.45)>2.87:
            back.box(x,16.158,1.922,1.678,.17,3.809,"mahogany" if i%3==1 else "wood")
            for h in (.267,3.616):
                back.box(x,16.247,h,1.677,.071,.069,"brass")
            for j in range(5):
                back.box(x+(j-2)*.326,16.237,2.02,.099,.121,2.626,"timber")
        back.box(x,16.083,7.918,1.697,.263,7.814,"mahogany" if i%3==1 else "wood")
        for j in range(8):
            back.box(x-.711+j*.201,16.227,8.721,.077,.073,5.49,"timber")
    back.box(7.5,16.37,3.969,39.673,.436,.211,"mahogany")
    back.box(7.5,16.586,3.864,39.641,.078,.036,"beam")
    back.box(7.5,16.584,5.27,11.54,1.061,2.565,"seat")
    back.box(7.5,17.112,5.21,10.894,.118,1.583,"ink")
    for i in range(-3,4):
        x=7.5+1.536*i
        if i:
            back.box(x,17.179,5.221,1.431,.073,1.426,"pane0" if i%2 else "pane1")
        else:
            back.tube((x,17.18,5.186),(x,17.48,5.186),.19,"dark",12)
            back.tube((x,17.462,5.186),(x,17.513,5.186),.144,"glass",12)
    back.box(7.5,17.175,6.078,11.176,.267,.178,"bronze")
    for i in range(5):
        x=7.5+(i-2)*6.
        back.box(x,16.275,10.282,3.696,.147,.489,"ink")
        for j in range(5):back.box(x,16.375,10.126+.077*j,3.625,.069,.031,"rail")
    # A modest setup for a lecture. The screen is left blank and unbranded.
    with stage.at(z=-1.72):
        for i in range(24):
            stage.box(7.5,59.81+i*.427,.773,38.75,.418,.031,"wood" if i%4==0 else "timber")
        for side in (-1,1):
            x=7.5+side*14.61
            stage.box(x,65.4,5.78,6.926,.28,3.983,"ink")
            stage.box(x,65.228,5.78,6.681,.085,3.718,"slate")
            stage.box(x,65.102,5.78,6.527,.128,3.555,"pane0")
            stage.box(x,65.2,3.69,7.09,.579,.152,"oak")
            for j in range(8):
                stage.box(7.5+side*10.42,63.13-(j/8)**2*.57,9.17-j*.38,
                          .71,.81,.344,"dark")
                stage.box(7.5+side*10.42,62.71-(j/8)**2*.57,9.17-j*.38,
                          .622,.037,.261,"ink")
            for i in range(8):
                stage.cyl(7.5+side*(9.81+i*.187),66.36+.057*(-1)**i,.768,.147,9.93,
                          "drape" if i%2 else "poppy",8)
            for i in range(4):
                a=7.5+side*(5.25+1.51*i)
                stage.box(a,60.14,1.018,.92,.52,.45,"dark")
                stage.box(a,59.87,1.047,.831,.031,.297,"ink")
        stage.box(7.5,65.6,10.79,39.21,.26,.588,"seat")
        stage.box(7.5,65.73,12.33,39.34,.23,2.82,"mahogany")
        for k in range(-42,43):
            stage.box(7.5+k*.457,65.538,12.261,.148,.172,2.523,"seat")
        stage.box(7.5,65.43,10.44,39.21,.24,.055,"brass")
        stage.box(7.5,72.116,1.1,20.11,.18,.16,"ink")
        for x in (-.93,8.86):
            stage.box(x,63.002,1.243,.69,.112,.931,"timber")
            stage.box(x,62.93,1.243,.527,.067,.772,"mahogany")
            for k in (-1,1):
                stage.tube((x+k*.242,63.12,1.9),(x+k*.192,63.23,2.241),.016,"iron",7)
                stage.tube((x+k*.192,63.23,2.241),(x+k*.131,63.41,2.323),.023,"ink",7)
    # Painted ceiling tiles, grilles and pendant luminaires are separate
    # from the area lights. The underside faces the audience.
    for i in range(14):
        y=18.09+i*3.11
        for j in range(-4,5):
            x=7.5+j*4.18
            back.box(x,y,12.021,4.09,2.889,.211,"cool" if (i+j)%3 else "pale")
            if j%2==0:
                back.cyl(x,y,11.883,.139,.037,"beam",9)
            elif i%2==1:
                for k in range(6):back.box(x,y-.27+k*.109,11.903,.83,.053,.039,"slate")
