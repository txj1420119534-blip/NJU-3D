"""Independent directions on the auditorium. V124 sees west and south."""
from stand_frame import frame,ORIGIN
from hall_frame import FLIGHTS,point,panel,DECK,PLINTH
from lize_frame import daylight
from civic import OFFICE


def views(s):
    for key,title,a,b,lens in [
       ('Bypass','向南绕过展墙',(7.938,-43.411,PLINTH+1.625),(17.958,-37.021,3.212),20.184),
       ('Return','展墙背后',(17.48,-35.521,PLINTH+1.623),(10.337,-27.392,7.318),19.163),
       ('Plinth','回看小湖',(8.871,-28.567,DECK+1.686),(-4.321,-41.147,4.497),21.38),
       ('SouthFins','凸窗和竖肋',(31.482,-20.743,DECK+1.631),(27.224,8.973,9.21),22.083),
       ('LandingDoor','上层转角',(26.103,20.797,DECK+1.629),(20.12,15.304,DECK+1.338),21.19),
       ('EastArcade','东廊',(26.617,27.71,1.681),(-5.219,25.582,2.43),23.05),
       ('Crossing','西南角回廊',(29.611,-31.683,DECK+1.639),(21.31,-21.944,6.731),22.96)]:
        s.camera('Hall'+key,'大礼堂 · '+title,panel(*a),panel(*b),lens)
    for key,idx,corner,width in [('HallOblique',0,(2090.,907.),1747.),
                                 ('HallLakeFlight',1,(3060.,900.),779.),
                                 ('LizePathFlight',1,(2972.,962.),868.)]:
        _,_,gate,pose=FLIGHTS[idx]
        scale=gate[0]/3840.
        frame(s,OFFICE,key,'大礼堂 · V'+str(124+idx),(*pose,0.),
              width*scale,width*scale*9./16.,(corner[0]*scale,corner[1]*scale))
    frame(s,ORIGIN,'HallMountain','大礼堂 · G07 向西',daylight(),910.,511.875,(2966.,1218.))
    for key,title,a,b,lens in [
         ('WestAxis','西向展墙',(-77.753,0.,3.18931),(0.,0.,3.18931),28.),
         ('DeckFront','东面望廊',(81.19,-5.461,17.412),(11.182,-.584,8.335),35.5),
         ('LongGlass','南向玻璃厅',(6.636,-66.01,3.03),(-.73,-19.66,6.943),26.4),
         ('Landing','西弧阶',(-53.,-23.955,7.694),(-28.912,-4.417,4.758),24.8),
         ('RoofCorner','东南视角',(84.72,-95.32,39.452),(3.316,-7.828,9.326),44.8),
         ('EdgeWater','南岸望西',(-11.08,-38.038,1.721),(-37.583,-25.453,5.41),22.9),
         ('ArcHigh','北侧临湖',(-113.658,28.631,61.311),(-36.218,-2.707,3.854),26.67),
         ('BridgeWalk','拱背近看',(-68.751,-41.619,1.815),(-50.091,-33.758,2.427),23.6),
         ('BridgeSide','望北汊',(-39.845,-57.881,1.825),(-56.113,-35.931,1.173),35.17),
         ('DeckLake','水径和栏亭',(29.327,-94.824,32.336),(-17.033,-37.216,.03),26.8),
         ('DeckWide','曲桥全貌',(69.518,-38.495,75.84),(-5.436,-34.632,1.115),27.6)]:
        offset=(-3/672,(331.74221-224)/672) if key=='WestAxis' else None
        s.camera('Hall'+key,'大礼堂 · '+title,point(*a),point(*b),lens,offset=offset)
