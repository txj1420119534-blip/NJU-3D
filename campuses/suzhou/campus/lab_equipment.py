"""Editable furniture for the southern teaching bays, in metres.

The computer-room function is shown in A30. None of the particular hardware,
seat designs, numbers of desks or interior finishes are construction data.
"""
from math import cos,sin,pi
from geometry import AXIS,wing


def place(m,x,d,z,angle=0.):
    m.add(*wing(x,-d),z,AXIS+angle)


def chair(s,swivel):
    """A chair looking along -X, with separate seat, back and underframe."""
    m=s.east('lab_swivel' if swivel else 'lab_shell',
             '南翼 | 机房转椅' if swivel else '南翼 | 研讨椅',level=1,proto=True)
    m.box('charcoal',0,0,.423,.442,.414,.044)
    mat='denim' if swivel else 'ochre'
    m.box(mat,-.01,0,.46,.465,.458,.056)
    m.box(mat,-.239,0,.451,.032,.418,.044)
    m.box('iron',.182,0,.412,.186,.112,.058)
    m.beam('iron',(.245,0,.421),(.282,0,.716),.097,.044)
    m.beam(mat,(.228,0,.601),(.255,0,.919),.445,.061)
    m.beam('anodized',(.259,0,.627),(.283,0,.899),.321,.022)
    if swivel:
        m.tube('iron',(0,0,.107),(0,0,.405),.046,.037)
        m.tube('steel',(0,0,.213),(0,0,.296),.047)
        for i in range(5):
            a=2*pi*i/5
            x,y=.29*cos(a),.29*sin(a)
            m.beam('iron',(0.,0.,.151),(x,y,.089),.047,.036)
            m.tube('charcoal',(x-.028,y,.041),(x+.028,y,.041),.041)
        for y in (-.271,.271):
            m.beam('iron',(0.,.6*y,.408),(.066,y,.642),.035,.029)
            m.box('iron',.042,y,.654,.237,.046,.026)
    else:
        for y in (-.194,.194):
            for d in (-1,1):
                m.tube('steel',(d*.226,y*1.081,.007),(d*.174,y,.428),.019,n=6)
                m.box('iron',d*.226,y*1.081,.014,.041,.042,.028)
    return m


def furniture(s,computer):
    m=s.east('lab_station' if computer else 'lab_table',
             '南翼 | 工作台及显示器' if computer else '南翼 | 活动拼桌',level=1,proto=True)
    # Width of a place in a two-person bank. The trunking is below the screen.
    m.box('oak',0,0,.74,.726,1.057,.048)
    m.box('paper',0,0,.765,.718,1.049,.006)
    m.box('anodized',-.192,0,.683,.146,1.021,.074)
    for y in (-.46,.46):
        m.box('pearl',-.031,y,.371,.081,.056,.683)
        m.box('steel',-.012,y,.041,.63,.062,.049)
        m.box('pearl',-.012,y,.694,.621,.062,.048)
        for x in (-.274,.253):
            m.box('iron',x,y,.012,.061,.067,.024)
    if computer:
        m.box('grey_tile',-.307,0.,.52,.024,.929,.329)
        m.box('shadow',-.268,0.,.77,.053,.476,.008)
        m.box('iron',-.113,0.,.778,.205,.225,.022)
        m.box('charcoal',-.151,0.,.972,.039,.071,.382)
        m.box('iron',-.094,0.,1.13,.099,.21,.147)
        m.box('charcoal',-.052,0.,1.13,.051,.587,.351)
        m.box('display',-.024,0.,1.14,.006,.561,.309)
        m.box('opal',-.022,.243,.966,.007,.014,.004)
        m.box('inside',.218,0.,.782,.149,.421,.024)
        for i in range(5):
            for a,b in ((-.196,-.084),(-.078,.124),(.13,.191)):
                m.box('iron',.167+.025*i,(a+b)/2,.796,.019,b-a,.007)
        m.box('anodized',.184,-.349,.77,.236,.161,.004)
        m.box('iron',.209,-.35,.79,.094,.056,.037)
        m.box('steel',.188,-.35,.809,.02,.005,.004)
        m.box('charcoal',-.161,.349,.526,.31,.148,.361)
        for j in range(4):
            m.box('anodized',-.004,.349,.426+.021*j,.006,.116,.01)
        m.box('pearl',-.004,.384,.648,.008,.027,.013)
    return m


def front(s):
    """Projection board and controls, facing +X. Local origin at the wall."""
    m=s.east('lab_display','南翼 | 显示墙与书写板',level=1,proto=True)
    m.box('cedar',.022,0,1.545,.061,6.31,2.791)
    for y in (-2.118,2.118):
        m.box('anodized',.068,y,1.622,.084,1.943,1.441)
        m.box('white',.111,y,1.622,.018,1.876,1.382)
        m.box('pearl',.141,y,.895,.132,1.946,.034)
        m.box('oxblood',.171,y,.918,.026,.121,.014)
        m.box('iron',.109,y,2.614,.127,.173,.222)
    m.box('charcoal',.092,0,1.751,.124,2.241,1.36)
    m.box('display',.154,0,1.774,.014,2.162,1.216)
    m.box('steel',.147,0,2.547,.186,.254,.093)
    m.tube('iron',(.236,0.,2.547),(.281,0.,2.547),.039)
    for j in (-1,1):
        m.tube('steel',(.491,j*2.86,3.648),(.491,j*2.86,2.963),.011,n=5)
    m.box('pearl',.491,0.,2.989,.171,5.827,.092)
    m.box('opal',.491,0.,2.938,.146,5.63,.017)
    return m


def console(s):
    m=s.east('lab_console','南翼 | 讲桌与接口',level=1,proto=True)
    m.box('gunmetal',0.,0.,.05,.667,1.473,.086)
    m.box('oak',.139,0.,.49,.30,1.31,.852)
    for y in (-.635,.635):
        m.box('oak',-.125,y,.479,.426,.052,.825)
    m.box('anodized',.298,0.,.578,.028,1.199,.48)
    m.box('pearl',0.,0.,.929,.762,1.557,.053)
    m.beam('iron',(-.108,0.,.969),(.143,0.,1.121),.446,.041)
    m.beam('display',(-.122,0.,.992),(.117,0.,1.136),.391,.015)
    m.tube('charcoal',(.312,.591,.966),(.24,.591,1.288),.012,n=6)
    m.tube('iron',(.244,.591,1.284),(.103,.591,1.353),.018,n=6)
    return m


def plot(s):
    """A simple plot drawn on an opaque monitor, also used on the front display."""
    m=s.east('lab_plot','南翼 | 屏上函数曲线示意',level=1,proto=True)
    m.box('lcd',.0025,-.834,0.,.004,.245,1.012)
    for j in range(6):
        m.box('paper',.006,-.861,.408-.081*j,.005,.142-(j%3)*.031,.017)
    for j in range(8):
        m.box('denim',.002,-.611+j*.21,0.,.003,.009,.883)
    for j in range(5):
        m.box('denim',.002,.126,-.399+j*.197,.003,1.522,.01)
    m.box('white',.004,.126,-.006,.004,1.527,.007)
    m.box('white',.004,-.601,.0,.004,.007,.886)
    for line,mat in enumerate(('ochre','opal')):
        path=[]
        for i in range(33):
            u=i/32
            z=.307*cos(6*pi*u+line*pi/2)*(.39+.61*u)
            path.append((.012+line*.011,-.598+1.47*u,z))
        for a,b in zip(path,path[1:]):
            m.beam(mat,a,b,.012,.012)
    return m
