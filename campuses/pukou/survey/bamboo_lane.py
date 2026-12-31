"""Bamboo Hill, in the avenue frame before grid rotation, metres.

The old auxiliary planting line starts inside the east end of house 21
after registration. No corresponding continuous path on the 2024 guide.
Retain the sampling stream for vegetation elsewhere on campus.
"""

OLD=[(-641,112),(-564,112),(-555,72),(-537,51),(-544,13),(-534,-12),
     (-534,-34),(-535,-58),(-494,-71)]
PAVED=[(-535,-58),(-534,-34),(-534,-12),(-531.186,-2.834),
       (-529.119,10.746),(-529.118,16.943),(-530.381,25.507),
       (-533.534,38.169),(-537,51)]
# 2-17 b shows the turn of the gallery where an assumed diagonal
# used to be. Keep the north lane to the clinic and the southern
# stone climb, with no junction through the flower bed or trellis.
RIDGE=PAVED[::-1]+OLD[-1:]
NORTH=[OLD[0],(-569.701,112.)]
SEED=[(-564,-5),(-540,-62),(-530,-161),(-521,-216),(-524,-311)]


def uphill(s):
    from shapely import LineString
    if getattr(s.c,"minghu",False):
        s.road("校医院北侧",NORTH,2.66,"walk",False)
        s.c.lanes[-1]["rear_seed"]=(0.,[])
        s.reserve[-1]=LineString(OLD).buffer(2.66/2+1.15)
        s.road("竹山径",RIDGE,2.66,"walk",False)
    else:
        s.road("竹山径",OLD[:3]+RIDGE,2.66,"walk",False)
    s.c.lanes[-1]["rear_seed"]=(2.66,OLD)
    s.reserve[-1]=LineString(OLD).buffer(2.66/2+1.15)
    s.reserve.append(LineString(SEED).buffer(2.56/2+1.15))
