"""Compare calibrated photo rays to the relocated GIS layer, by identity."""
from collections import Counter
import math
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from cutcheck import EDITION,require


def trace(scene,study,version,features,origin):
    """Use actual QGIS geometries and fields. An empty foreground is null."""
    edition=EDITION[version]
    meta=study['stats']
    ref={}
    for key,cam in study['cameras'].items():
        for group in cam['studies']:
            for item in group['rows']:
                ident=(key,group['id'],item['feature'],item['part'])
                require(ident not in ref,('duplicate observation',ident))
                # The original PondG14 entry labels the original calibration
                # status. Here we need its role in the N8 reread.
                role='reread' if key=='PondG14' else ('fit' if item['fit'] else 'held')
                ref[ident]=(cam,role,item)
    require(meta['observations']==len(ref)==edition['observations'],'observation inventory')
    roles=Counter()
    peak=discrepancy=0.
    for values,xyz in features:
        ident=tuple(values[k] for k in ('camera','study','feature','part'))
        require(ident in ref,('unknown observation',ident))
        cam,role,item=ref.pop(ident)
        eye=scene['cameras'][ident[0]]['eye']
        expected=np.array([eye,item['world_m']],float)
        require(xyz.shape==(2,3) and np.isfinite(xyz).all(),'observation segment')
        peak=max(peak,float(np.linalg.norm(xyz-origin-expected,axis=1).max()))
        sight=item['sight']
        blocked=sight['blocked']
        require(values['photo']==cam['code'] and values['fit']==int(role=='fit') and
                values['blocked']==int(blocked) and values['px_error']==item['error_px'] and
                values['front_m']==sight['foreground_m'],('identity',ident))
        front=values['in_front']
        if blocked:
            require(front and front==sight['part'],('foreground',ident))
        else:
            require(front is None or (hasattr(front,'isNull') and front.isNull()),('unexpected foreground',ident))
        if version=='SZ01-geo/2':
            require(values['role']==role and values['width_px']==cam['width'] and
                    values['height_px']==cam['height'],('camera gate',ident))
            a=[values['u_mark'],values['v_mark']]
            b=[values['u_model'],values['v_model']]
            require(a==item['mark'] and b==item['px'],('image points',ident))
            discrepancy=max(discrepancy,abs(math.dist(a,b)-values['px_error']))
        roles[role]+=1
        roles['blocked']+=int(blocked)
        roles['clear_held']+=int(not blocked and role=='held')
    require(not ref and peak<1e-8 and discrepancy<.008,'incomplete observation comparison')
    expected={k:edition[k] for k in ('fit','held','reread','blocked','clear_held')}
    require(roles==Counter(expected),'observation roles')
    return dict(vertices=2*edition['observations'],max_m=peak,roles=expected,
                rounded_px_delta=discrepancy if version=='SZ01-geo/2' else None)
