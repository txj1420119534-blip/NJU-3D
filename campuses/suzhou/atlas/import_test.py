"""Import the combined visitor, walking and depth code in both orders.

Use isolated Python so a successful lookup cannot depend on the shell's
working directory or stale modules imported by another test.
"""
from pathlib import Path
import subprocess
import sys

CHILD="""
import sys,json,hashlib
from pathlib import Path
a,q=map(Path,sys.argv[1:3])
sys.path.insert(0,str(a))
if sys.argv[3]=='depth':
    import refine_picks
import build,entry_trace,levelreport,refine_picks
path=Path(levelreport.conflicts.__code__.co_filename).resolve()
if path!=(a.parent/'guide/refine.py').resolve():
    raise ValueError('unexpected walking module')
src=Path(refine_picks.__file__)
if src.resolve()!=(a/'refine_picks.py').resolve():
    raise ValueError('unexpected depth module')
info=json.loads((q/'index.json').read_bytes())
if info['refined']['script']!=hashlib.sha256(src.read_bytes()).hexdigest():
    raise ValueError('different depth encoder')
if len(info['frames'])!=75:
    raise ValueError('wrong gallery')
print('first',sys.argv[3],'depth and collision modules distinct, 75 frames')
"""


if __name__=='__main__':
    own=Path(__file__).resolve().parent
    for name in ('walk','depth'):
        subprocess.run([sys.executable,'-I','-B','-c',CHILD,own,sys.argv[1],name],check=True)
