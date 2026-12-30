"""Record the exact instance rows for a detached building while constructing it.

The same front or return may have hundreds of placements across several
towers. Capture the append interval for each master, never select by distance.
Original map groups and campus placements remain unchanged.
"""
from contextlib import contextmanager

CODE=dict(zip('甲乙丙丁戊己',('jia','yi','bing','ding','wu','ji'),strict=True))
TITLE=dict(enumerate(('知园','仁园','勇园','诚园','朴园','勤园','真园'),22))


@contextmanager
def record(scene,place,code,letter):
    """Capture meshes made within the block, leaving shared yards in the group."""
    base=f'dorm_{place}_{code}'
    sets=scene.meta.setdefault('residence_sets',{})
    if base in sets:raise ValueError(('duplicate residence',base))
    def count():
        return {p.key:len(p.transforms) for p in scene.parts
                if p.group=='05_housing' and p.tags and p.tags[0]==place}
    prev=count()
    yield
    ranges={k:[prev.get(k,0),end] for k,end in count().items() if end>prev.get(k,0)}
    if ranges.get(base)!=[0,1]:raise ValueError((base,ranges))
    sets[base]=dict(place=place,code=code,letter=letter,
                    suffix=CODE[letter] if letter else 'waterside',
                    title=TITLE[place]+(letter+'栋' if letter else '北侧临水厅'),
                    ranges=ranges)


def shops(scene):
    """These street-level rooms come later than the shared balcony arrays."""
    sets=scene.meta['residence_sets']
    for code,keys in [('a',('yong_post','post_letters')),('c',('east_service','clinic_letters'))]:
        for key in keys:
            p=next(p for p in scene.parts if p.key==key)
            assert 24 in p.tags and len(p.transforms)==1
            sets['dorm_24_'+code]['ranges'][key]=[0,1]
