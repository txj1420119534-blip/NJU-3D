"""Views from before, beneath and after the south bridge at unchanged exposure."""
from argparse import ArgumentParser
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import prism_views
import court_views
from revision import read

APPROACH=(0,10,16,18,22,24)
SERIES=dict(prism_views.GROUPS,approach=APPROACH,
            fold=(35,22,16,0,29,10,18,24,52,65,75,74))


def cameras(key,site):
    if key=='apron':
        k='LinkA19'
        return {k:read(site/'campus.json')['cameras'][k]},[1014,796]
    with patch.object(prism_views,'GROUPS',SERIES):
        return prism_views.cameras(key)


def capture(**args):
    with patch.object(court_views,'cameras',lambda k:cameras(k,args['site'])):
        court_views.capture(**args,original=False)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('key',choices=list(SERIES)+['apron'])
    for k in ('site','folder','exe','out'):cli.add_argument(k,type=Path)
    cli.add_argument('--spp',choices=[4,9,16],default=4,type=int)
    capture(**vars(cli.parse_args()))
