"""05 public envelope. Both camera solutions are fixed independently of this building."""
from civic import xyz,uv
from stand_frame import frame,FIELD,AIR,ORIGIN
from west_court_frame import FLIGHT

CORNERS=(136.58822522,174.30857018,173.34888674,97.89622834,31.77027599,
         5.62828261,5.41311066,21.98887270,25.15282331)
LEFT,RIGHT,REAR,FRONT,Z,F,D,S,T=CORNERS
C=(LEFT+RIGHT)*.5
BASE=uv(ORIGIN,C,FRONT)
W=(RIGHT-LEFT)*.5
N=REAR-FRONT
LEVELS=(0.,F,F+D,F+2.*D,S,T,Z)
RIB=(-16.39,-13.713,-10.682,-7.676,-4.401,-1.661,1.542,4.497,7.78,10.501,13.69,16.651)
UPPER=tuple(x/23.-W for x in (68.5,136.,192.5,244.5,320.,385.,457.,522.,597.,662.,733.,800.))


def views(s):
    frame(s,FIELD,'ServiceFlight','运营服务楼 · 西南航拍',FLIGHT,1120.,630.,(1360.,0.))
    frame(s,ORIGIN,'ServiceSky','运营服务楼 · 东南航拍',AIR,528.,297.,(1807.,116.))
    s.camera('ServiceFlat','运营服务楼 · 南向立面',xyz(BASE,0.,-21.41,15.74),
             xyz(BASE,0.,0.,15.74),ortho=62.21)
    s.camera('ServiceOpen','运营服务楼 · 林带内正投影',xyz(BASE,0.,-3.423,15.84),
             xyz(BASE,0.,0.,15.84),ortho=61.62)
    for key,title,p,q,f in [
            ('ServicePath','南入口',(-6.564,-3.172,1.571),(-.056,1.271,3.008),20.35),
            ('ServiceEast','沿东侧向北',(25.403,-1.98,1.66),(19.244,21.37,8.609),19.358),
            ('ServiceRear','西北角',(-26.177,80.19,3.479),(-14.87,68.728,11.261),16.284),
            ('ServiceWest','从球场看',(-32.02,6.31,1.646),(-18.13,19.869,7.732),19.461),
            ('ServiceRoof','屋顶',(-27.68,-12.981,71.336),(1.76,32.184,28.823),32.131),
            ('ServiceFins','立面分格',(12.571,-6.75,17.53),(1.064,-.12,19.53),25.64)]:
        s.camera(key,'运营服务楼 · '+title,xyz(BASE,*p),xyz(BASE,*q),f)
