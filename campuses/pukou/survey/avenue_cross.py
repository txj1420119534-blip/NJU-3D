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
    yard=yu.campus(yu.PARK)
    # Separate exposures. 1-14 is a winter view at the T junction.
    tee=(.737334,308.524604,-2.341512,-.195289,1.246285,.4522)
    return {
        "AislePark":("1-05","f",yard,1584,0,576,1584,872),
        "AisleLawn":("1-05","f",yard,2112,320,1024,1536,960),
        "AisleBack":("1-05","l",yard,1280,0,424,1280,782),
        "AisleField":("1-05","d",yard,1024,0,0,1024,1024),
        "AisleGate":("1-05","b",yard,1024,0,288,1024,736),
        "AisleFence":("1-05","r",yard,1024,0,288,1024,736),
        "AisleInlet":("model","f",(11.435,257.376,-2.172,29.,-42.,0.),1024,0,224,1024,576),
        "AisleGrate":("model","f",(13.343,274.175,-1.826,60.,-42.5,0.),1024,0,224,1024,576),
        "AisleMouth":("model","f",(-19.041,307.271,-2.316,95.,-5.,0.),1280,0,280,1280,720),
        "AisleSouthRow":("model","f",(6.24,328.115,-2.935,167.,-6.,0.),1280,0,280,1280,720),
        "AisleParallel":("model","f",(-1.125,250.31,-1.801,-19.,-6.1,0.),1280,0,280,1280,720),
        "AisleStem":("model","f",(16.717,279.387,-3.248,159.,-8.,0.),1024,0,224,1024,576),
        "AisleRail":("model","f",(14.997,276.603,-1.758,111.,-2.,0.),1280,0,280,1280,720),
        "AisleBlue":("model","f",(-10.116,265.021,-1.813,-35.4,15.7,0.),1280,0,128,1280,1056),
        "AisleIsland":("model","f",(11.549,258.482,-1.789,24.,2.,0.),1280,0,280,1280,720),
        "AisleEastPath":("model","f",(18.5,363.11,-3.337,3.,-.5,0.),1280,0,280,1280,720),
        "AisleWestPath":("model","f",(-18.075,355.56,-3.186,-2.1,-1.,0.),1280,0,280,1280,720),
        "AisleBank":("model","f",(-18.075,363.112,-3.338,.4,-19.,0.),1280,0,280,1280,720),
        "AisleTowpath":("model","f",(-17.996,333.262,-2.781,179.1,-16.,0.),1280,0,280,1280,720),
        **{"AisleT"+k.upper():("1-14",k,tee,1280,0,256,1280,792) for k in "frbl"},
        "AisleFork":("model","b",yu.campus((136.,33.9,1.33,1.4,-6.,0.)),
                     1280,0,280,1280,720),
        "AisleRow":("model","f",yu.campus((135.23,46.12,2.883,24.,2.2,0.)),
                    1280,0,280,1280,720),
        "AisleWestbound":("model","l",yu.campus((160.61,45.98,-.367,2.,-2.8,0.)),
                          1280,0,280,1280,720),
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
        # Diagnostic views of the model, independent of the cube photos.
        "AisleLow":("model","f",p.campus((-1.3,69.9,p.GROUND+1.66,0.,7.,0.)),
                    1280,0,280,1280,720),
        "AisleCut":("model","f",p.campus((-24.,62.1,p.GROUND+7.43,44.,-21.,0.)),
                    1280,0,280,1280,720),
        "AisleLip":("model","f",p.campus((15.45,63.17,p.GROUND+4.758,-36.,-16.,0.)),
                    1280,0,280,1280,720),
        "AisleTurn":("model","f",p.campus((-12.3,47.75,p.MID+1.66,145.,-14.,0.)),
                     1280,0,280,1280,720),
    }
