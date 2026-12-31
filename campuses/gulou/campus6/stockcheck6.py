"""Check the optional finish bank, camera build and render log together."""
from pathlib import Path
import hashlib
import json
import os


def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def identify(renderer,inputs,bank=None):
    p=bank or os.environ.get('NJU_SURFACE6')
    if not p:return
    path=Path(p).resolve(strict=True)
    meta=json.loads(path.with_suffix('.json').read_bytes())
    h=digest(path)
    if (meta['sha256']!=h or meta['source']!=digest(Path(__file__).with_name('patina6.json'))
        or h.encode('ascii') not in Path(renderer).read_bytes()):
        raise ValueError('Check finish bank, scan register and camera build')
    inputs['surface']=h
    os.environ['NJU_SURFACE6']=str(path)


def checklog(path,inputs):
    lines=[s.split()[1].rstrip(',') for s in path.read_text().splitlines() if s.startswith('Surface6 ')]
    if lines!=([inputs['surface']] if 'surface' in inputs else []):
        raise ValueError('Missing or unexpected surface maps in '+str(path))
