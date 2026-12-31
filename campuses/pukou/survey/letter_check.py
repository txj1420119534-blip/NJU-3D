"""Close-check CJK outline extrusions in both sign fonts, without Blender.

The input inventory includes labels that currently appear only in the
guide or camera list. It tests sign geometry even before it is placed.
"""
import ast
import json
from pathlib import Path
import sys

import numpy as np

MODELS=Path(__file__).resolve().parents[1]/"models"
sys.path[:0]=[str(MODELS),str(MODELS.parent/"survey")]
from details import glyph
from forms import Part
from monument_check import solid


def inventory():
    chars=set()
    for path in sorted(MODELS.glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node,ast.Constant) and isinstance(node.value,str):
                chars.update(c for c in node.value if "\u3400"<=c<="\u9fff")
    return sorted(chars)


def audit():
    chars=inventory()
    report={"characters":len(chars)}
    for font,serif in (("sans",False),("serif",True)):
        count=faces=0
        for ch in chars:
            shapes=glyph(ch,serif)
            if not shapes:raise ValueError(("Empty character",font,ch))
            for i,poly in enumerate(shapes):
                points=[v for ring in (poly.exterior,*poly.interiors) for v in list(ring.coords)[:-1]]
                if len(set(points))!=len(points):
                    raise ValueError(("Unresolved point contact",font,ch,i))
                p=Part("letter","type",1)
                p.prism(poly,0.,1.,"chalk")
                v=np.asarray(p.vertices)
                f=np.asarray(p.faces)
                solid((font,ch,i),v,f)
                a,b,c=v[f].transpose(1,0,2)
                volume=np.sum(np.cross(b-a,c-a)*a)/6
                if abs(volume-poly.area)>1.e-8:
                    raise ValueError(("Extrusion volume",font,ch,i,poly.area,volume))
                count+=1
                faces+=len(f)
        report[font]={"contours":count,"triangles":faces}
    return report


if __name__=="__main__":
    print(json.dumps(audit()))
