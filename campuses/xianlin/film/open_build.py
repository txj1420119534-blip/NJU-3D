"""Catch an accidental mix of XL01 private and public build products.

These checks identify known internal inputs. They are not a licence check on
unknown textures, modified code or user-supplied data.
"""

import hashlib
import json


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def check_public(src, public):
    version = public / 'version.txt'
    fields = [line for line in version.read_text().splitlines() if line.startswith('private ')]
    if fields != ['private ']:
        raise ValueError('Use a separate campus build without --private')
    stamp = (src / 'source.txt').read_text().splitlines()
    blend = public / 'campus/Xianlin.blend'
    audit = public / 'campus/audit.json'
    hashes = {file: digest(file) for file in (version, blend, audit)}
    for file, h in hashes.items():
        if f'{h}  {file.resolve()}' not in stamp:
            raise ValueError(f'Tour prepared with a different input: {file.name}')
    result = json.loads(audit.read_text())
    if result['blend_sha256'] != hashes[blend] or result['errors']:
        raise ValueError('Inspect the independent public assembly')
    data = json.loads((src / 'scene/cache/stage.json').read_text())
    names = data['prototype_names']
    if not names or len(names) != data['prototypes']:
        raise ValueError('Incomplete stage')
    restricted = (
        'xl_NanjingUniversity',
        'xl_WestNJU',
        'xl_CentralUniversity',
        'xl_DuXiaInscription',
        'xl_relief_',
    )
    if any(name.startswith(restricted) or 'private_ink' in name for name in names):
        raise ValueError('Found a private inscription in the projection cache')
