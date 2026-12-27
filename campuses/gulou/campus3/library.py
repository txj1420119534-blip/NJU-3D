"""Companion asset layers. Never save over a linked edition."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import craft, grove
if __name__=='__main__':
    _,src,dst,key=sys.argv
    craft.create(Path(src),Path(dst),key,grove.studio)
