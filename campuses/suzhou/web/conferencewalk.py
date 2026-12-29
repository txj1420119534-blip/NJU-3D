"""Named routes through control 35, in the same grid as buildings 21/40."""
from conference import CORE,CY,CX,X0,Y0,Y1,FLOOR
from conference_floor import AX,TAIL,HALL,LATERAL,LOBBY,CAP,DOOR,RIGHT,INNER,FRONT
from techwalk import site


def cases(track,keys):
    rows=[]
    def walk(name,points,flat=True):
        pts=[site(*p) if len(p)==3 else site(*p,FLOOR) for p in points]
        for suffix,order in [('',pts),('_back',pts[::-1])]:
            r=track('conf_'+name+suffix,order)
            if flat:r['stepFree']=True
            rows.append(r)

    def stop(name,p,q,z,contact,r=.47):
        rows.append(track('conf_'+name,[site(*p,z),site(*q,z)],True,site(*contact,r)))

    from conference_gate import ENTRY,OUT
    walk('meridian',[(AX,DOOR+3.887),(AX,-174.),(AX,HALL),(AX,-133.),(AX,TAIL+.925,.045)])
    for i in (-1,1):
        x=AX+i*ENTRY
        walk('entrance'+str(i),[(AX,OUT,.052),(AX,DOOR-4.212,.052),
             (x,DOOR-3.662,.052),(x,DOOR-.189,.052),(x,DOOR+.173),
             (x,DOOR+3.156),(AX,DOOR+3.887),(AX,HALL)])
    stop('rotor',(AX,DOOR-3.618),(AX,DOOR+.436),.052,(AX,DOOR),.684)
    walk('pond',[(8.03,CY,.044),(X0-1.21,CY,.044),(X0-.741,CY),
                 (23.172,CY),(23.172,CY+8.296),(51.67,CY+8.296),(51.67,CY)])
    stop('shaft',(51.67,CY),(CORE+1.671,CY),FLOOR,(CORE,CY))
    stop('screen',(89.311,-164.327),(99.337,-164.327),FLOOR,(CAP,-164.327))
    for i,y in enumerate(LATERAL):
        walk('hotel'+str(i),[(AX,y),(73.47,y,.052),(66.,y),(CX+3.62,y)])
    walk('court',[(CX+2.119,y) for y in (Y0+.432,CY-3.,CY+3.,Y1-.418)])
    walk('atrium',[(AX,-183.672),(AX,HALL),(96.39,HALL),
                    (98.132,HALL,.052),(102.051,HALL),(141.822,HALL)])
    y=(INNER+FRONT)*.5+.471
    walk('suites',[(AX,y),(98.394,y,.052),(102.22,y),(RIGHT-.318,y)])
    if 'forum_mezzanine' in keys:
        from conference_gallery import X,SPAN,START,TOP,LAND,EDGE,RISE,FIRST,BACK
        from conference_floor import UP
        j=FLOOR+RISE
        v=X+SPAN
        u=UP+.012
        walk('stair',[(AX,START-1.266),(X,START-1.266),(X,START),(X,TOP,j),
             (X,LAND-1.08,j),(v,LAND-1.08,j),(v,TOP,j),(v,START,UP),
             (v,START-.922,u),(v,FIRST,u),(93.651,FIRST,u)],False)
        w=EDGE+.768
        walk('gallery',[(93.413,FIRST,u),(w,FIRST,u),(w,START-1.021,u),
             (w,LAND+1.414,u),(w,BACK,u),(94.114,BACK,u)],True)
        stop('rail',(AX,FIRST),(AX,FIRST+4.371),u,(AX,FIRST+2.38))
        stop('desk',(82.,-170.39),(77.546,-170.39),FLOOR,(79.137,-170.39))
    return rows
