"""First court on the west terrace, reached from the north edge of the lane."""
import banks as b

X=-460.073
W=1.849
BEGIN=133.424
PITCH=.328
RISE=.16
N=4
END=BEGIN+N*PITCH
HEAD=b.COURT+N*RISE
LIP=134.713
LOW=-465.818
HIGH=-431.273
OPTIONS=(X,W,BEGIN,PITCH,RISE,N,HEAD)


def height(x,y):
    if abs(x-X)>.5*W or y<BEGIN or y>END+.12:return None
    return HEAD-RISE*sum(max(0.,min(1.,.5+(y-BEGIN-j*PITCH)/.163)) for j in range(1,N+1))


def walks():
    route=[(X,128.074),(X,129.83),(X,131.317),(X,132.776),(X,133.35),
           (X,134.044),(X,134.844),(X,135.924),(X,137.055),(X+.173,138.37),
           (-459.176,140.641),(-457.203,143.369),(-455.076,145.482),
           (-453.486,146.273),(-451.886,146.222),(-449.928,145.189),
           (-448.601,142.936),(-448.211,141.47),(-448.188,139.123)]
    yield "BankFlight","十一舍北路 · 下四级台阶入篮球场",1.214,route
    yield "BankReturn","篮球场 · 沿台阶回十一舍",1.117,route[::-1]


def cameras(c):
    c.camera("BankStep","从球场回望四级台阶",(X,141.346,b.COURT+1.66),
             (X,133.695,4.518),26)
    c.camera("BankBack","篮板背面",(X-.738,135.582,b.COURT+1.66),
             (-457.649,136.786,6.37),20)
    c.camera("BankRing","网与篮圈",(-441.56,140.715,b.COURT+1.66),
             (-440.76,136.949,6.712),25)
    c.camera("BankDrop","从路肩下到西场",(X,131.114,5.897),
             (X,138.453,4.977),21)
    c.camera("BankDeck","南缘与过道",(-469.781,116.086,19.316),
             (-450.996,143.315,3.845),26)
