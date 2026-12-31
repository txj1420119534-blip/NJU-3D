"""Visual weights for a dry exterior view of the western classroom facade.

A frontal reflection vector, grazing boost at the limit, and transmission.
Numbers refer to the linear preview calculation before the display curve.
These estimates are not product specifications.
"""

FINISH=[
    ['slot_smoke',[.006,.009,.010],.38,[.014,.025,.021]],
    ['slot_light',[.179,.251,.294],.64,[.021,.034,.046]],
]


def colour(index,reflection,transmission,f):
    _,rgb,boost,ink=FINISH[index]
    return reflection*((1.-f)*rgb+boost*f)+transmission*ink*(1.-f)
