"""Teaching plaza to Yuhui Tower. Use the P23, P24 stations unchanged."""
import plaza as p
import yu


def windows():
    # The first two stations are fitted facing west. Their nadirs have
    # north at the upper edge. Letters here address the fitted rig. For
    # the mapping to the original cube faces see notes/aisle.md.
    a=p.campus(p.AXIS)
    b=p.campus(p.AIR)
    c=p.campus(p.EYE)
    d=yu.campus(yu.ROAD)
    return {
        "AisleFromRoad":("1-04","f",d,1312,0,256,1312,1056),
        "AisleToYu":("1-04","b",d,1312,0,256,1312,1056),
        "AisleNorth":("1-04","r",d,1312,0,256,1312,1056),
        "AisleSouth":("1-04","l",d,1312,0,256,1312,1056),
        "AisleWest":("1","f",a,1312,0,256,1312,1056),
        "AisleTree":("1","r",a,1312,0,256,1312,1056),
        "AisleNadir":("1","plaza_d",p.AXIS,1312,0,0,1312,1312),
        "AisleEast":("1","b",a,1312,0,256,1312,1056),
        "AislePool":("1","l",a,1312,0,256,1312,1056),
        "AisleFlags":("1-11","plaza_d",p.AIR,1056,0,0,1056,1056),
        "AisleReturn":("1-11","b",b,2112,0,768,2112,1344),
        "AisleHigh":("1-11","r",b,1584,0,384,1584,960),
        "AisleRim":("1-15","b",c,1280,0,256,1280,768),
        "AisleLetter":("1-15","r",c,1280,0,256,1280,768),
        "AisleMain":("1-15","f",c,1280,0,256,1280,768),
    }
