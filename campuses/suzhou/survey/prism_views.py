"""Select paired frames on the calibrated flight to the two trees."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import court_views
from hill_views import samples,shot,require

GROUPS={'edge':(65,75),'field':(75,65,35,52,29,74),'near':(15,22,25,35,45,55,65,75),
        'turn':(16,29,31,35,52,74,65,75)}


def cameras(key):
    v=samples()
    rows={f'Lawn{i:02}':shot(v[i]) for i in GROUPS[key]}
    require(len(rows)==len(GROUPS[key]),'duplicate frames')
    return json.loads(json.dumps(rows,allow_nan=False)),[960,540]


def capture(**args):
    with patch.object(court_views,'cameras',cameras):
        court_views.capture(**args,original=False)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('key',choices=list(GROUPS))
    for k in ('site','folder','exe','out'):cli.add_argument(k,type=Path)
    cli.add_argument('--spp',choices=[4,9,16],default=4,type=int)
    capture(**vars(cli.parse_args()))
