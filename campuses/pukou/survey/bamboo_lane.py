"""Bamboo Hill, in the avenue frame before grid rotation, metres.

The old auxiliary planting line starts inside the east end of house 21
after registration. No corresponding continuous path on the 2024 guide.
Retain the sampling stream for vegetation elsewhere on campus.
"""

RIDGE=[(-641,112),(-564,112),(-555,72),(-537,51),(-544,13),(-534,-12),
       (-534,-34),(-535,-58),(-494,-71)]
SEED=[(-564,-5),(-540,-62),(-530,-161),(-521,-216),(-524,-311)]


def uphill(s):
    from shapely import LineString
    s.road("竹山径",RIDGE,2.66,"walk",False)
    s.reserve.append(LineString(SEED).buffer(2.56/2+1.15))
