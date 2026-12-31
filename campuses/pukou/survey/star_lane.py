"""Calibrated frames around the planted island. See notes/verge.md."""


def windows():
    import aster as a
    from crown import GARDEN
    from forecourt import VANTAGE
    local=(*VANTAGE[:4],2.207,VANTAGE[5])
    return {
        "VergeWide":("421451","photo1280",a.DRONE,2304,384,400,1700,885),
        "VergeEast":("421451","photo1280",a.DRONE,4032,3020,963,709,897),
        "VergePatch":("1-08","f",a.AVENUE,8448,5697,4397,845,1224),
        "VergeStars":("1-08","f",a.AVENUE,4224,2324,2208,1260,1105),
        "VergePier":("1-08","f",a.AVENUE,4224,1301,2272,999,1028),
        "VergeWest":("421451","photo1280",a.DRONE,4032,920,1105,770,1149),
        # C uses a camera fitted to 1-07_l in P19. Its input angles
        # already point to the left, so render its front sensor.
        "VergeNear":("1-07_l","f",a.EAST,4224,1544,3097,1268,1112),
        "VergeSide":("1-07","l",GARDEN,4224,1544,3097,1268,1112),
        "VergeLawn":("1-03","f",a.LAWN,1840,835,749,959,468),
        "VergeBack":("1-18","b",local,1396,0,393,1396,651),
        "VergeTurn":("model","f",(11.07,79.14,-1.892,45.06,-5.4,0.),1280,0,280,1280,720),
        "VergeHill":("model","f",(20.52,66.16,-1.892,17.,-1.81,0.),1280,0,280,1280,720),
        "VergeDown":("model","f",(26.31,35.64,-.958,191.2,-5.2,0.),1280,0,280,1280,720),
        "VergeCedar":("model","f",(-8.31,69.662,-1.893,11.83,3.2,0.),1280,0,280,1280,720),
        "VergeCars":("model","f",(-10.03,42.71,-1.18,183.6,-3.1,0.),1280,0,280,1280,720),
        "VergeJoint":("model","f",(24.05,91.82,31.,-17.8,-48.61,0.),1536,0,342,1536,864),
    }
