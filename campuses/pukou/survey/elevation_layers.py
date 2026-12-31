"""View masks shared by Blender Cycles and the offline WebGL guide.

Keys are named views. Select complete editable parts by asset ID and
part suffix. Never change the source objects to isolate an elevation.
"""
from fnmatch import fnmatchcase


TWIN_SITE=("clipped_*","narrow_*","slender*","well_shrubs","tyre","corrugated",
           "car_port","cycle_port","drainage","service_paving",
           "vehicle_*","delivery_cycle*","delivery_pot*")
FACADES={
    **{"Quad"+k:("humanities",("boxes","petals")) for k in ("Front","Back","End","WestWall")},
    **{"D7N"+k+"Ortho":("diningNorth",()) for k in ("Front","Back","East","West")},
    **{"D7"+k+"Ortho":("diningOld",()) for k in ("South","Rear","East","West")},
    **{"Bath"+k+"Ortho":("bath",()) for k in ("South","North","East","West")},
    **{"Clinic"+side+"Ortho":("clinic",("apron","paving_seams")) for side in "WENS"},
    **{"Scholar"+k:("scholar",()) for k in ("Relief","Reverse","Profile","Side")},
    **{k:("noticeGallery",("structure","paving","parking","cycle*"))
       for k in ("NoticeFront","NoticeReverse")},
    **{k:("lion",()) for k in ("StoneFacade","StoneReverse")},
    "TwinOrtho":("twin",TWIN_SITE+("toe","shop_apron","market_steps","wings","parapets",
                     "flank_windows","market","kitchen","roof_tiles","rooftop","delivery_doors",
                     "notch","tower","court","well_ring","lane_shops","upper_shops",
                     "barrel_roof","air_handling")),
    **{f"Twin{side}Ortho":("twin",TWIN_SITE) for side in ("South","North","East","West")},
    **{"Porter"+k+face:("porter"+name,()) for k,name in (("W","West"),("E","East"))
       for face in ("Front","Back","Inside","Outer")},
    "GateInsideOrtho":("south",("island","verge","stela","stone_letters",
                                "inscription_relief","gate_lanes","geometry"),"porterEast","porterWest"),
    "GateElevation":("south",("island","verge","stela","stone_letters",
                              "inscription_relief","gate_lanes","geometry"),"porterEast","porterWest"),
    "GateOrtho":("south",("island","verge","stela","stone_letters",
                          "inscription_relief","gate_lanes","geometry","guardhouses")),
    "StarOrtho":("star",("apron",)),
    "StarFrontOrtho":("star",("apron",)),
    "StarBackOrtho":("star",("apron",)),
    **{k:("hall",("east_banks","west_banks"))
       for k in ("HallOrtho","HallEastOrtho","HallWestOrtho","HallBackOrtho")},
    **{"Poly"+k:("northCourt",()) for k in ("Front","Back","Side","Left")},
    **{"PolyStore"+k:("northWorks",()) for k in ("Front","Back")},
    **{k:("yuhui",("apron","grooves","planting","yard_accents","yu_willow","yu_elm",
                   "parkGrove0","parkGrove1","parkLight","parkCycle0","parkCycle1","parkCycle2",
                   "parkPalm0","parkPalm1","parkStone","parkBelt0","parkBelt1",
                   "yu_palm","yu_cycle0","yu_cycle1",*(f"shrub{j}" for j in range(10))))
       for k in ("YuhuiOrtho","YuhuiBackOrtho","YuhuiNorthOrtho","YuhuiSouthOrtho")},
    **{k:("siyuan",("parking","paving","court"))
       for k in ("LibraryOrtho","LibraryBackOrtho","LibrarySideOrtho","LibraryEastOrtho")},
    **{"Octagon"+k+"Ortho":("octagon",()) for k in ("North","South","East","West")},
    **{k:("teaching",("tiers","inlay","nosing","flights","lawn","courtyard_detail",
                    "grade","east_lane","hedges","lane_*","inner_hedge*","pedal_cycle*","west_*"))
       for k in ("TeachingOrtho","TeachingBackOrtho","TeachingNorthOrtho","TeachingSouthOrtho")},
    **{k:("gym",("island","palm","planter","planter_top","parking","verge","boxwood0","boxwood1","boxwood2"))
       for k in ("GymOrtho","GymBackOrtho","GymEastOrtho")},
    **{k:("xiping",("court_paths","garden","palm","shade0","shade1"))
       for k in ("XipingOrtho","XipingBackOrtho","XipingNorthOrtho","XipingSouthOrtho")},
    **{k:("south2",("concourse","paving_joints","rail_fence","shade0","shade1","fir0","fir1"))
       for k in ("SouthTwoOrtho","SouthTwoRearOrtho")},
    "Dorm15Ortho":("home15",()),
    **{f"Gable{i}{k}":(f"home{i:02}",()) for i in range(1,12)
       for k in ("Main","Rear","End","Return")},
    **{f"Hillside{side}Ortho":("century",()) for side in ("North","South","East","West")},
    **{"Orchard"+side+"Ortho":(asset,()) for side,asset in
       (("South","home13"),("Court","home14"),("North","home12"),
        ("West","home12"),("East","home15"),("Door","lobby14"))},
    **{k:("atelier",("body","fittings","portal","portal_trim","screens","backwall","backwall_trim",
                    "garden_walk","brickwork","garden_stone"))
       for k in ("ArtGalleryOrtho","ArtReverseOrtho")},
    "ArtMoonOrtho":("atelier",("body","fittings","gallery","fretwork","inscriptions","backwall",
                              "backwall_trim","garden_walk","brickwork","garden_stone")),
    "ArtSalonOrtho":("salon",("court","ground_trim")),
    "ArtGateOrtho":("porch",()),
    **{"PalmStation"+k:("substation",("paving","shrubs","outcrop"))
       for k in ("West","East","North","South")},
    **{"Eighth"+k+"Ortho":("bagua",("apron","inner_tree*","verge_*","palm*"))
       for k in ("East","West","North","South")},
    **{"Lixing"+k:("lixing",("hedge_*","tussock_*","sapling","beds"))
       for k in ("South","North","Left","Right")},
    **{"Dorm25"+k+"Ortho":("home25",()) for k in ("","N","E","W")},
    **{f"Yun{i}{side}Ortho":(f"home{i}",()) for i in range(26,30) for side in "SNEW"},
    **{f"Rear{i}{side}Ortho":(f"home{i}",("street_apron","parking","rotunda_hedge*","student_bike_*"))
       for i in range(16,22) for side in "EWNS"},
    **{k:("home23",("street_apron","parking",*(f"rotunda_hedge{j}" for j in range(3)),
                   *(f"student_bike_{col}" for col in ("chrome","teal","car_red","blue"))))
       for k in ("DormOrtho","DormNorthOrtho","DormSouthOrtho","DormRearOrtho")},
    **{k:("dining15",("forecourt","drains","fork_lamp","cycle_*","gate_hedge*","yard_*",
                     "service_court","grates"))
       for k in ("DiningOrtho","DiningRearOrtho","DiningSouthOrtho","DiningNorthOrtho")},
}


def shown(part,layer):
    if layer is None:return True
    group,skip,*other=layer
    owner,_,detail=part.partition("_")
    return owner in (group,*other) and not any(fnmatchcase(detail,k) for k in skip)


def layers(scene,meshes):
    """Resolve before packing. Keep near geometry and original instances."""
    result={}
    indices={m["name"]:j for j,m in enumerate(meshes) if not m["far"]}
    for key,rule in FACADES.items():
        if key not in scene["cameras"] or rule[0] not in scene["assets"]:continue
        if not scene["cameras"][key].get("ortho"):raise ValueError("Expected orthographic "+key)
        visible=[p["name"] for p in scene["parts"] if shown(p["name"],rule) and p["faces"]]
        if not visible:raise ValueError("Empty elevation "+key)
        missing=set(visible).difference(indices)
        if missing:raise ValueError(("Missing part in elevation",key,sorted(missing)))
        result[key]=[indices[p] for p in visible]
    return result
