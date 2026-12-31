"""Match actual survey slots by name. Keep the name map for Blender."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re

TAGS = ('base', 'masonry', 'fired', 'stone', 'road', 'bark', 'wood', 'tile',
        'lime', 'stripe', 'enamel', 'metal', 'pane', 'foliage', 'grass', 'blade')


def response(label, k):
    lower = label.lower()
    if 'way06_chalk_cross' in lower or 'mat_ochre_03' in lower:
        return 'stripe'
    if k == 1:
        if (label.startswith('Garden_Ivy_') and not 'Stems' in label or
                'heritage06_leaf_' in label and 'vein' not in label):
            return 'blade'
        return 'foliage'
    if k == 3:
        # Individual wythe meshes already contain mortar gaps. A full
        # wall scan here would introduce a second incompatible bond.
        if re.search(r'_(west|east|museum|chapel|north)_brick', lower):
            return 'fired'
        return 'masonry'
    if k == 24 or 'patina_brick_' in lower:
        return 'fired'
    if k == 0:
        if 'plaster' in lower or 'terrace_weather' in lower or 'terrace_masonry' in lower:
            return 'lime'
        if re.search(r'kerb_|_granite|_concrete|terrace_(cap|band|trim)', lower):
            return 'stone'
        if re.search(r'_iron|_metal|_steel|_silver|_alloy', lower):
            return 'metal'
        if re.search(r'_north_(vermilion|teal)|_red_paint', lower):
            return 'wood'
    # Lettering, clear panes, light sources and unclassified fixtures
    # retain the original material.
    return {2:'pane',4:'stone',5:'grass',6:'metal',7:'wood',9:'stone',10:'tile',
            11:'stone',12:'lime',13:'road',17:'bark',18:'grass',20:'metal',
            21:'stone',22:'bark',23:'road',25:'metal',26:'enamel'}.get(k,'base')


def classes(parts):
    rows = json.loads(parts.read_bytes())['materials']
    return [dict(**m, finish=response(m['label'],m['mode'])) for m in rows]


def interior(name):
    # Keep rain streaks off sheltered lime, tile and timber.
    return bool(re.search(
        r'_(lobby|gallery|vestibule|corridor|landing|foyer|auditorium|stairs|'
        r'seminar|interior|classroom|transept|ceiling|hall_seat|lecture)(_|$)',
        name.lower()))


def mineral(tag):
    if tag.endswith(('wall_weathered_04','apron_wet_04')):return 1
    if re.search(r'_(lime|granite|pearl|dado|plaster|ceiling|oak_post)(_|$)',tag):return 2
    return 0


def write(parts, output):
    slots = classes(parts)
    meshes = json.loads(parts.read_bytes())['meshes']
    with output.open('x') as writer:
        writer.write('#pragma once\nnamespace Patina6 {\n')
        writer.write('enum class Kind { '+', '.join(TAGS)+' };\n')
        writer.write('struct Slot { Kind kind; int mode; float r,g,b; };\n')
        writer.write('inline constexpr Slot slots[]={\n')
        for m in slots:
            writer.write('    {Kind::%s, %d, %.9ef, %.9ef, %.9ef},\n' %
                         (m['finish'], m['mode'], *m['rgb']))
        writer.write('};\ninline constexpr unsigned char shelter[]={')
        writer.write(','.join(str(int(interior(m['name']))) for m in meshes))
        writer.write('};\ninline constexpr unsigned char treatment[]={')
        writer.write(','.join(str(mineral(m['label'])) for m in slots))
        writer.write('};\n}\n')
    print('Matched',len(slots),'slots',dict(Counter(x['finish'] for x in slots)))


def coverage(parts,table,proof,out):
    """First-hit counts are a visibility audit, not a visual quality score."""
    slots=classes(parts)
    meshes=json.loads(parts.read_bytes())['meshes']
    study=json.loads(proof.read_bytes())
    tally=[Counter() for _ in study['shots']]
    used=set()
    observations=set()
    with table.open() as f:
        for row in csv.DictReader(f):
            frame,obj,slot,hits,cover,flat=[int(row[k]) for k in
                ('frame','mesh','slot','hits','cover','horizontal')]
            key=(frame,obj,slot)
            if (key in observations or not 0<=frame<len(tally) or not 0<=obj<len(meshes)
                or not 0<=slot<len(slots) or hits<=0 or not 0<=cover<=hits
                or not 0<=flat<=hits or float(row['max_side_m'])<=0):
                raise ValueError(row)
            observations.add(key);used.add(slot)
            tally[frame][slots[slot]['finish']]+=hits
    population=Counter(s['finish'] for s in slots)
    registered=Counter(slots[k]['finish'] for k in used)
    allrays=sum(tally,Counter())
    ns=allrays.total()
    images=[]
    for name,entry in zip(study['shots'],tally):
        if not 0<entry.total()<=384*162:raise ValueError(name)
        images.append(dict(name=name,hits=entry.total(),classes=dict(sorted(entry.items()))))
    record=dict(raster=[384,162],scope='pinhole first hits, up to five transparent skips',
        pairs=study['camera'],slots=dict(population),visible_slots=dict(registered),
        records=len(observations),rays_per_plate=384*162,hits=ns,classes=dict(allrays),plates=images)
    with out.open('x') as f:
        json.dump(record,f,indent=2,allow_nan=False)
        f.write('\n')
    print('Survey',len(used),'of which classified',len(used)-registered['base'],
          'hits',ns,'classified',ns-allrays['base'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('parts',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--coverage',nargs=2,type=Path,metavar=('CSV','EVIDENCE'))
    args=parser.parse_args()
    if args.coverage:coverage(args.parts,*args.coverage,args.output)
    else:write(args.parts,args.output)
