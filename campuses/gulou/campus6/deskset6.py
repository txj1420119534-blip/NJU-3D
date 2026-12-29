"""An interpreted Wu-Ji-Geng work bay, after the renovation photographed in A10641.

The south end room on the upper plan is a small office. The lamp, desk objects,
screen drawing and test model are original staging, not personal possessions.
"""
from math import sin,cos,tau,pi
from lodging6 import cup,book,plant


def chair(s,x,y,z=0.):
    B=s.box
    for sign in (-1,1):
        xx=x+.194*sign
        s.line('Sled','plastic',[(xx,y+.174,z+.441),(xx,y+.196,z+.185),
            (xx,y+.219,z+.052),(xx,y+.204,z+.021),(xx,y+.156,z+.016),
            (xx,y-.21,z+.016),(xx,y-.228,z+.024),(xx,y-.229,z+.077),
            (xx,y-.154,z+.416)],.0128)
        for q in (-1,1):B('Pad','lead',xx,y+.157*q,z+.007,.034,.052,.015)
    B('Seat','plastic',x,y,z+.452,.487,.441,.061,.029)
    B('Cushion','shell',x,y,z+.483,.448,.417,.033,.016)
    # Twelve rounded windows across a bent white shell. The perforations go
    # through the whole back and cast individual shadows across the seat.
    lines=[]
    for j in range(6):
        line=[]
        for i in range(9):
            u=(i-4)*.057
            h=.486+j*.067
            p=(x+u,y-.2-.124*(h-.451)+.038*(u/.22)**2,z+h)
            line.append(p)
        lines.append(line)
    for i in range(9):
        path=[row[i] for row in lines]
        s.line('Perforated back · upright','plastic',path,.0098 if i in (0,8) else .0069)
    s.lines('Perforated back · rib','plastic',lines,.0084)
    s.line('Backrest roll','plastic',lines[-1],.018)
    s.line('Lower edge','plastic',lines[0],.015)


def image(s,x,y,z):
    # A physical screen surface, behind a slim reveal. All diagram paths are
    # geometry. The top view, facade, crosshair and dimensions are independent.
    B=s.box
    B('Screen','screen',x,y,z,.538,.003,.302,.001)
    for i in (-1,1):
        B('Panel moulding','bezel',x+.275*i,y-.001,z,.011,.017,.313,.003)
    B('Top moulding','bezel',x,y-.001,z+.156,.555,.018,.011)
    B('Bottom moulding','bezel',x,y,z-.158,.558,.019,.022)
    B('LED','diagram',x+.253,y-.011,z-.159,.009,.001,.002,0.)
    B('Tools','bezel',x,y-.0022,z+.132,.524,.001,.026,0.)
    B('Sidebar','bezel',x+.217,y-.0022,z-.013,.09,.001,.246,0.)
    drawings={'ruling':[],'amber':[],'diagram':[]}
    def art(path,color='diagram'):
        drawings[color].append([(x+a,y-(.0034 if color=='ruling' else .0044),z+b) for a,b in path])
    for i in range(22):
        a=-.26+i*.02
        art([(a,-.128),(a,.116)],'ruling')
    for i in range(13):
        b=-.128+i*.02
        art([(-.257,b),(.17,b)],'ruling')
    for i in range(13):
        a=-.24+i*.022
        art([(a,.13),(a+.009,.13),(a+.009,.138),(a,.138),(a,.13)],
            'diagram' if i%5 else 'amber')
    for i in range(17):
        v=.087-.011*i
        art([(.191,v),(.232-.006*(i%4),v)],'ruling' if i%5 else 'amber')
    for i in [-1,1]:
        def xy(u,v):return (-.051+i*u,v)
        art([xy(0.,.082),xy(.028,.069),xy(.046,.07),xy(.037,.061),xy(.026,.06),xy(.026,-.071)])
        art([xy(0.,.058),xy(.039,.058)])
        art([xy(.026,.024),xy(.131,.024),xy(.165,-.008),xy(.192,-.008),
             xy(.187,-.015),xy(.026,-.015)])
        art([xy(.17,-.015),xy(.17,-.071),xy(.026,-.071)])
        art([xy(.168,-.041),xy(.023,-.041)])
        for j in range(6):
            a=.04+j*.0214
            for v in (-.036,-.064):
                art([xy(a,v),xy(a,v+.017),xy(a+.011,v+.017),xy(a+.011,v),xy(a,v)])
        for v in (-.063,-.035,.022):
            art([xy(.011,v),xy(.011,v+.016),xy(0.,v+.016)])
        art([xy(.203,-.081),xy(0,-.081)],'amber')
        art([xy(.19,-.092),xy(.19,-.076)],'amber')
        art([xy(.023,.081),xy(.023,.101),xy(0.,.101)],'amber')
    for m,paths in drawings.items():
        s.lines('North Building · study · '+m,m,paths,.00031 if m=='ruling' else .00048)


def workstation(s,x,y):
    z=.799
    B=s.box
    B('Desktop','plastic',x,y,.758,1.47,.76,.082,.009)
    B('Desk lip','shell',x,y-.376,.762,1.454,.008,.009,.002)
    for q in (-1,1):
        a=x+q*.671
        for j in (-1,1):B('Steel leg','plastic',a,y+.31*j,.368,.049,.049,.709,.004)
        B('Runner','plastic',a,y,.023,.064,.704,.032,.006)
        B('Runner','plastic',a,y,.7,.059,.698,.049)
        B('Grommet','lead',x+q*.558,y+.31,z+.0005,.12,.053,.0027,.001)
    B('Back','pale',x,y+.34,.568,1.304,.028,.267)
    B('Cable tray','shell',x,y+.281,.675,1.268,.102,.029)
    B('Roll file','plastic',x+.426,y+.026,.341,.377,.551,.594,.013)
    for a in (-1,1):
        for b in (-1,1):
            s.rod('Caster','lead',(x+.432+.129*a,y+.026+.157*b,.044),
                        (x+.432+.129*a+.035,y+.026+.157*b,.044),.043)
    for j in range(4):
        c=.131+.14*j
        B('Drawer','plastic',x+.426,y-.254,c,.361,.024,.135,.006)
        B('Finger pull','tin',x+.426,y-.267,c+.043,.146,.008,.011,.003)
        B('Inset','lead',x+.426,y-.272,c+.042,.125,.003,.006,0.)
    B('Display foot','tin',x,y+.181,z+.018,.219,.165,.021,.006)
    B('Display stem','tin',x,y+.216,z+.157,.056,.044,.282,.009)
    B('Display','charcoal',x,y+.19,1.14,.566,.036,.331,.012)
    B('Rear panel','lead',x,y+.217,1.14,.402,.05,.27,.012)
    s.line('Power','charcoal',[(x+.06,y+.213,1.031),(x+.066,y+.228,.955),(x+.177,y+.27,.835),
              (x+.377,y+.266,.81),(x+.545,y+.305,.804),(x+.552,y+.317,.722)],.0041)
    image(s,x,y+.17,1.14)
    B('Keyboard','charcoal',x,y-.141,.812,.417,.156,.024,.005)
    rows={'greykey':[],'lead':[],'bezel':[]}
    for r in range(6):
        b=y-.207+r*.0255
        for i in range(18):
            width=.018
            a=x-.188+.0221*i
            if r==0 and 3<=i<=8:continue
            if r==0 and i==9:
                width=.149
                a-=.066
            rows['bezel' if i<13 else 'greykey'].append((a,b,.825+r*.0006,width,.021,.008))
    for k,field in rows.items():s.blocks('Keys',k,field,.001)
    s.ellipse('Mouse','plastic',x+.276,y-.103,.822,.034,.062,.025)
    s.rod('Scroll wheel','lead',(x+.272,y-.072,.844),(x+.28,y-.072,.844),.009, n=10)
    B('Desk mat','shell',x+.276,y-.073,.8,.163,.223,.002,.001)
    s.line('Keyboard lead','bezel',[(x-.148,y-.088,.81),(x-.161,y-.018,.804),
                   (x-.109,y+.073,.806),(x-.069,y+.143,.809)],.0029)
    cup(s,x+.473,y+.181,z+.004,'seal')
    level=z
    for k,c in enumerate(['ink','red']):
        level=book(s,'Workbook',x+.546,y-.118,level,.249-.014*k,.306-.018*k,.023,c,.049+.043*k,True)
    s.rod('Pencil','oak',(x+.486,y-.192,level+.006),(x+.601,y-.062,level+.006),.004,n=6)
    s.lathe('Pencil pot','shell',(x-.492,y+.054,z),[(.047,0.),(.049,.008),(.049,.116),(.044,.116),(.043,.013)])
    for i,m in enumerate(['desk','red','charcoal','pine','blue','greykey','oak']):
        a=i*2.4
        u=x-.492+cos(a)*.062
        v=y+.054+sin(a)*.073
        h=z+.193+.029*sin(i*1.9)
        s.rod('Pencils',m,(x-.492+.017*cos(a),y+.054+.019*sin(a),z+.065),(u,v,h),.0048,n=8)
        s.rod('Graphite','ink',(u,v,h),(u+.002*cos(a),v+.002*sin(a),h+.009),.0045,.0004,n=6)
    B('Working paper','paper',x-.454,y-.158,z+.004,.286,.205,.007,.002,-.136)
    for i in range(3):
        B('Sample card','card',x-.523+i*.073,y-.17,z+.009,.056,.076,.002,.0003,-.136)
    # Cabinet suspended above a short screen, following the continuous white
    # panel and split upper shelf in the published interior photograph.
    B('Partition','pale',x,y+.51,1.312,1.825,.075,1.058,.008)
    for k in [-1,1]:
        a=x+.867*k
        B('Shared cabinet upright','plastic',a,y+.516,1.107,.057,.089,2.171,.004)
        B('Adjustable foot','tin',a,y+.516,.017,.072,.113,.034,.006)
        B('Shelf bracket','plastic',a,y+.353,1.617,.031,.31,.041)
        B('Rivet','tin',a,y+.448,.906,.012,.004,.012)
    B('Rail','tin',x,y+.468,1.253,1.809,.013,.071)
    B('Under shelf','plastic',x,y+.337,1.654,1.837,.376,.035)
    B('Shelf','plastic',x,y+.337,2.223,1.837,.376,.034)
    for a in [-.91,-.138,.29,.91]:
        B('Division','plastic',x+a,y+.337,1.943,.023,.366,.548)
    B('Sliding door','pale',x-.512,y+.153,1.944,.762,.033,.541,.004)
    B('Tab','tin',x-.202,y+.132,1.944,.023,.009,.064)
    B('Under shelf light','cold',x,y+.181,1.626,1.687,.034,.012)
    for i in range(9):
        a=x+.355+i*.057
        top=2.052+.064*sin(1.52*i)
        m=['greykey','paper','shell','lead','plastic','fir2','ink','shell','paper'][i]
        B('Folder',m,a,y+.325,(1.679+top)*.5,.054,.244,top-1.679,.0014)
        B('Tag','ivory' if i%3 else 'card',a,y+.2,1.8,.039,.002,.141,0.)
        s.rod('Ring','tin',(a,y+.193,1.733),(a,y+.197,1.733),.011)
        B('Index','ink',a,y+.197,1.845,.03,.002,.003,0.)
    for i in range(4):
        B('Swatch','paper' if i%2 else 'card',x-.02,y+.302,1.694+.044*i,.182,.17,.042)
    for i in range(5):
        a=x-.609+.051*i
        B('Reference','ivory' if i%2 else 'paper',a,y+.458,1.286+.012*sin(3*i),.047,.004,.081,0.)
        B('Magnet','seal' if not i else 'tin',a,y+.452,1.313+.012*sin(3*i),.01,.005,.013,0.)


def office(s):
    s.group('06   改造办公空间  ·  White desks')
    for i in (0,1):
        if i:s.group('07   相邻开间  ·  Shared study')
        workstation(s,3.*i,3.51)
        chair(s,3.*i-.037,2.926+.046*i)
    s.group('09   文件柜  ·  Shared shelf')
    plant(s,-.34,3.789,.8,.83)
    plant(s,2.7,3.807,.8,.596)
    s.box('Cabinet','plastic',1.514,5.112,.407,1.023,.498,.808,.005)
    for i in [-1,1]:
        s.box('Doors','pale',1.514+i*.25,4.851,.416,.494,.041,.759,.009)
        s.box('Handle','tin',1.514+i*.064,4.816,.504,.018,.036,.154,.005)
    plant(s,1.216,4.96,.813,1.33)
    for j in range(3):
        s.box('Archive','ivory',1.621,5.04,.865+j*.103,.282,.285,.094,.005)
        s.box('Label','paper',1.621,4.895,.865+j*.103,.152,.003,.059,0.)
        s.box('Label','lead',1.621,4.892,.865+j*.103,.082,.002,.007,0.)
    for x in [0.,3.]:
        s.light('Task light','AREA',(x,3.71,1.607),2.14,(1.,.94,.852),1.549,(x,3.41,.86),.038)
