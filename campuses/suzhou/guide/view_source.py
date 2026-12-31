"""Read the graph, storey plans and modules of the trusted N8 walking viewer."""
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from level import WEB,require

TAG=b'<script id="data" type="application/json">'


def find(source,needle):
    at=source.find(needle)
    require(at>=0 and source.find(needle,at+1)<0,('module missing or duplicated',needle[:28]))
    return at


def scene(source,graph):
    start=find(source,TAG)+len(TAG)
    end=source.find(b'</script>',start)
    require(0<end-start<8_000_000,'data block')
    meta=json.loads(source[start:end])
    require(meta.get('guide')==graph and meta['model']==graph['model'],'base graph')
    require(len(meta['marks'])==59 and meta['indoor'] and
            all(p['key']!='level' for p in meta['indoor']),'guide controls')
    for name in ['guide','levelui','links','path','walk','lifts']:
        find(source,(WEB/(name+'.js')).read_bytes())
    return meta
