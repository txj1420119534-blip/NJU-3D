"""Metre-scale detail for the Xianlin residence entrance courts."""
from collections import defaultdict
from functools import lru_cache
from math import atan, cos, sin, tau
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from clearance import rect
from epigraphy import mask_geometry, encode
from mesh import Mesh, xy, script


@lru_cache(maxsize=None)
def glyph(text, serif):
    """Typeset legible words in a local open font. No photographic outlines."""
    family = 'NotoSerifCJK' if serif else 'NotoSansCJK'
    path = Path('/usr/share/fonts/opentype/noto') / (family + '-Bold.ttc')
    f = ImageFont.truetype(str(path), 180, index=2)
    x0, y0, x1, y1 = f.getbbox(text)
    im = Image.new('L', (x1-x0+24, y1-y0+24))
    ImageDraw.Draw(im).text((12-x0,12-y0), text, 255, font=f)
    return encode([mask_geometry(np.asarray(im) >= 127, 4., tol=1.07)])[0]


def typeface(m, text, x, y, z, width, height, mat, depth=.031, serif=False):
    g = glyph(text, serif)
    script(m, {'line': [g]}, 'line', 0, (x,y,z),
           min(height, width / g['width']), depth, mat=mat)


def spaced(m, text, x, y, z, step, height, mat, depth=.03, serif=False):
    for i, char in enumerate(text):
        typeface(m, char, x+(i-.5*(len(text)-1))*step, y, z,
                 min(step*.94,height*1.19), height, mat, depth, serif)


def facing(m, x, y, z, w, h, pitch=.128, mat='post', grout='granite'):
    """Pale ceramic facing and fine recessed grid, facing the street (-Y)."""
    m.box(mat, x,y+.028,z, w,.056,h)
    for i in range(1, round(w/pitch)):
        m.box(grout, x-w*.5+i*w/round(w/pitch), y-.003, z, .008,.006,h)
    for j in range(1, round(h/pitch)):
        m.box(grout, x,y-.005,z+j*h/round(h/pitch),w,.004,.008)


def circle(m, mat, x, y, z, w, h, thick=.02, n=28):
    points = [(x+w*.5*cos(tau*i/n), y, z+h*.5*sin(tau*i/n)) for i in range(n)]
    m.poly(mat, points + [(a,y+thick,c) for a,b,c in points],
           [list(range(n)),list(range(n,2*n))[::-1]] +
           [[(i+1)%n,i,n+i,n+(i+1)%n] for i in range(n)])


def canopy(m, x, y, z, height, span, seed):
    """Short secondary branches support overlapping leaf masses in close shots."""
    rng = np.random.default_rng(seed)
    for i in range(14):
        angle = i*2.398+seed*.7
        distance = (.66 if i<9 else .45)*span*rng.uniform(.88,1.13)
        px,py = x+distance*cos(angle), y+distance*sin(angle)
        h = z+height*((.578 if i<9 else .723)+rng.uniform(-.055,.035))
        a = (x,y,z+height*(.315+.018*i))
        b = (x+.59*(px-x),y+.59*(py-y),h-.61)
        m.tube('bark',a,b,.049,.029,6)
        m.tube('twig',b,(px,py,h+.15),.029,.011,6)
        size = span*rng.uniform(.391,.601)
        m.instance('shrub' if i%3==0 else 'shrub_gloss',px,py,h,angle,
                   (size,.781*size,.691*size),tilt=rng.uniform(-.381,.43),
                   pitch=rng.uniform(-.224,.164))


def planting_ring(m, x, y, z, r, kind, scale, season):
    """Raised lawn collar with radial stones, seasonal groundcover and one tree."""
    n = 30
    m.tube('soil', (x,y,z-.29), (x,y,z-.02), r+.01, n=n)
    for i in range(n):
        a = (i+.5)*tau/n
        m.box(('granite','border','stone')[i%3],x+(r+.11)*cos(a),y+(r+.11)*sin(a),
              z-.22, .24, (r+.13)*tau/n+.003, .26, 360.*(i+.5)/n)
    m.instance(kind,x,y,z-.05,season*.91,scale)
    if season in (5,81,83):
        canopy(m,x,y,z-.05,9.5*scale,3.95*scale,season)
    rng = np.random.default_rng(season)
    for i in range(28):
        angle = i*2.4
        rr = np.sqrt((i+2)/31)*r
        p = 'marigold' if i%6==2 else 'grass_shade'
        m.instance(p,x+rr*cos(angle),y+rr*sin(angle),z-.028,angle,
                   rng.uniform(.49,.808))


class Forecourt:
    """Clip new wearing surfaces against actual unpaved terrain triangles.

    The skin contains only plantable ground. Existing streets, footpaths, kerbs
    and steps keep their full mapped width. No new building footing is made.
    """
    def __init__(self, skin, frame, level):
        self.m = Mesh(frame, level)
        self.skin = skin
        self.overlay = defaultdict(list)

    def patch(self, mat, x0, y0, x1, y1):
        self.overlay[mat].append(rect(self.m.frame, x0, y0, x1, y1))

    def height(self, x, y):
        return float(self.skin.height(*xy(self.m.frame,x,y)))-self.m.z0

    def cycle(self, tag, x, y, angle, rise):
        # Bikes need matching front and rear contacts on the graded apron.
        c, s = cos(angle), sin(angle)
        fore = (self.height(x+c*.59,y+s*.59)-self.height(x-c*.59,y-s*.59))/1.18
        left = (self.height(x-s*.31,y+c*.31)-self.height(x+s*.31,y-c*.31))/.62
        self.m.instance(tag,x,y,self.height(x,y)+rise,angle,
                        tilt=atan(left),pitch=-atan(fore))

    def finish(self, rise):
        world = Mesh()
        world.merge(self.m)
        for key, items in self.overlay.items():
            self.skin.transfer(world, key, items, rise)
        return world
