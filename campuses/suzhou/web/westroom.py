"""Local walking tests for the southwest room and screen gallery."""
from southwest import CENTRE as Y,MOUTH,RISE,COUNT,ROW,LANE,BACK,LOW_SLOT,HIGH_SLOT,UP,WALK,DEPTH


def cases(track):
    out=[]
    def both(name,pt,lift=False):
        out.extend([track(name,pt),track(name+'_back',pt[::-1])])
        for t in out[-2:]:t['stepFree']=lift
    for k,side in [('north',1),('south',-1)]:
        def at(d):return Y+d*side
        def entrance(z,h,slot=LOW_SLOT):
            return [(-16.76,Y,z),(-47.327,Y,z),(-47.327,at(slot),z),
                    (-51.957,at(slot),z),(-51.957,at(h),z)]
        lower=entrance(0.,LANE)
        upper=entrance(UP,WALK,HIGH_SLOT)+[(-65.273,at(WALK),UP)]
        both('sw_'+k+'_low',lower,True)
        both('sw_'+k+'_high',upper,True)
        both('sw_'+k+'_inner',entrance(UP,WALK),True)
        up=[(MOUTH-(i+.277)*ROW*.5,at(LANE),(i+1)*RISE) for i in range(COUNT*2)]
        cross=[(-65.273,at(LANE),BACK),(-65.273,at(5.023),BACK),(-65.273,at(DEPTH),UP)]
        both('sw_'+k+'_stairs',lower+up+cross+upper[::-1])
        test=track('sw_'+k+'_step_free',lower+up,True)
        test['stepFree']=True
        out.append(test)
        out.append(track('sw_'+k+'_rail',[(-59.49,at(WALK),UP),(-59.49,at(6.19),UP)],True))
    for key,z in [('three',9.52),('four',13.79),('five',18.06)]:
        route=[(-16.76,Y,z),(-58.28,Y,z),(-64.46,Y,z)]
        if key=='five':
            out.append(track('sw_'+key+'_curtain',[route[-1],(-69.,Y,z)],True))
        else:
            route+=[(-68.261,Y,z),(-68.261,-131.4,z),(-65.13,-131.11,z)]
            both('sw_'+key+'_fold',[(-68.261,-115.35,z),(-68.261,Y,z),
                    (-68.261,-132.94,z),(-60.712,-131.545,z)],True)
            out.append(track('sw_'+key+'_west_guard',
                    [(-68.261,-125.671,z),(-72.,-125.671,z)],True,(-70.086,-125.671,.492)))
            out.append(track('sw_'+key+'_south_guard',
                    [(-63.5,-130.254,z),(-63.5,-135.22,z)],True,(-63.5,-133.772,.511)))
        both('sw_'+key,route,True)
    both('sw_stage',[(-51.98,Y-LANE,.011),(-51.98,Y,.011),(-51.501,Y,.161),(-50.44,Y,.311)])
    out.append(track('sw_desk',[(-51.98,Y,.011),(-54.37,Y,.642)],True))
    return out
