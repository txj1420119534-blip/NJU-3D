"""Offline package integrity checks. Never launch bpy on the negative cases."""
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
import sys
import warnings
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo, BadZipFile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from render_kit import inventory, pack, verify, ROOT, require


def sample(items, comment=b'', member=b'', unsafe=False):
    blob=BytesIO()
    with warnings.catch_warnings(), ZipFile(blob,'w') as file:
        warnings.filterwarnings('ignore',category=UserWarning,message='Duplicate name.*')
        file.comment=comment
        for name,raw in items:
            info=ZipInfo(name,date_time=(2026,12,31,0,0,0))
            info.compress_type=ZIP_DEFLATED
            info.create_system=3
            info.external_attr=(0o120777 if unsafe else 0o100644)<<16
            info.comment=member
            file.writestr(info,raw)
    return blob.getvalue()


def test(home,patch,archive):
    expected=inventory(home,patch)
    result=verify(archive,expected)
    correct=BytesIO()
    pack(correct,expected)
    require(correct.getvalue()==archive.read_bytes(),'repeated build differs')
    records=[(ROOT+k,v) for k,v in sorted(expected.items())]
    require(sample(records)==correct.getvalue(),'in-memory rebuild')
    cases={'member comment':sample(records,member=b'!'),
           'description':sample(records,comment=b'!'),
           'symlink':sample(records,unsafe=True),
           'loss':sample(records[:-1]),
           'duplicate':sample(records+[records[0]]),
           'reversed':sample(list(reversed(records))),
           'outside':sample([('../caps.json',b'x')]+records),
           'truncated':correct.getvalue()[:-50]}
    for i,(name,raw) in enumerate(records):
        for label,wrong in [('byte',bytes([raw[0]^1])+raw[1:]),('length',raw+b'!')]:
            cases[name+label]=sample(records[:i]+[(name,wrong)]+records[i+1:])
    for label,data in cases.items():
        try:
            verify(BytesIO(data),expected)
        except (BadZipFile,ValueError):
            continue
        raise AssertionError(('accepted a bad package',label))
    print('exact',result['archive'],'files',len(expected),'rejected',len(cases))


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    for name in ('home','patch','archive'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    test(args.home,args.patch,args.archive)
