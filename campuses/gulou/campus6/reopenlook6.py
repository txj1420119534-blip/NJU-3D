"""Contact pairs from the relocated Cycles scene and original camera rolls.

The objective is framing and placement, never a pixel match. Cycles tests
are normally low-sample AgX and have no cinematic optical print.
"""
from pathlib import Path
import argparse,sys,json,hashlib,subprocess
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edit6 import rd
from travelling6 import digest


def pair(o,shots,trajectory,record):
    raw=rd(record)
    i=raw['frame']-1
    found=[(k,s) for k,s in enumerate(shots,1) if s['first']<=i<s['stop']]
    (k,cut),=found
    if raw['camera']!=f"G06_{k:02}_{cut['name']}" or abs(raw['lens']-float(trajectory[i].split()[5]))>.0002:
        raise ValueError('The lenses or the shot names disagree')
    check=record.with_name(raw['file'])
    if raw['sha256']!=digest(check):raise ValueError('Blender PNG changed')
    name=f"{k:02}-{cut['name']}.mp4"
    clip,=[p/name for p in o.rolls if (p/name).is_file()]
    info=rd(clip.with_suffix('.json'))
    source=info['source']
    q=trajectory[cut['first']:cut['stop']]
    if (source['poses']!=hashlib.sha256(b''.join(q)).hexdigest() or source['shot']!=cut
            or info['media']['file']!=clip.name or info['media']['sha256']!=digest(clip)):
        raise ValueError('Source clip or camera mismatch')
    cy=Image.open(check).convert('RGB')
    w,h=cy.size
    if w*27!=h*64 or w<512:raise ValueError('Cycles contact size')
    at=i-cut['first']
    # Sample directly at the index within the clip. No time or colour
    # interpolation between camera cuts. Keep the whole image in both cases.
    req=['ffmpeg','-nostdin','-v','error','-xerror','-threads','1','-i',str(clip),
         '-filter_threads','1','-an','-vf',f'select=eq(n\\,{at}),scale={w}:{h}:in_color_matrix=bt709:'
            'in_range=tv:out_range=full:flags=lanczos+accurate_rnd+full_chroma_int,format=rgb24',
         '-frames:v','1','-threads','1','-f','rawvideo','-']
    data=subprocess.check_output(req)
    if len(data)!=w*h*3:raise ValueError('Incomplete plate')
    film=Image.frombytes('RGB',(w,h),data)
    meta=dict(frame=i,blender=raw,file=clip.name,clip_frame=at,source=info['media']['sha256'],
              identification=source['poses'],raytrace=hashlib.sha256(data).hexdigest())
    return cy,film,meta


def compare(o):
    f=o.take/'camera.txt'
    edit=rd(o.take/'edit.json')
    if digest(f)!=edit['hash'] or len(edit['shots'])!=52:raise ValueError('Editorial cut')
    trajectory=f.read_bytes().splitlines(keepends=True)
    panels=[pair(o,edit['shots'],trajectory,record) for record in o.proofs]
    w,h=panels[0][0].size
    if not all(cy.size==(w,h) for cy,_,_ in panels):raise ValueError('Frame size')
    if len({m['frame'] for _,_,m in panels})!=len(panels):raise ValueError('Repeated frame')
    dark='#0f211e';light='#f1efdf';gold='#deb47f'
    printpage=Image.new('RGB',(2*w+60,(h+70)*len(panels)+79),dark)
    paint=ImageDraw.Draw(printpage)
    def typeface(kind,size):
        return ImageFont.truetype('DejaVu'+kind+'.ttf',size)
    left,right=22,w+38
    for x,heading in [(left,'01    /    BLENDER    +    CYCLES'),(right,'02    /    FILM    +    EMBREE')]:
        paint.text((x,22),heading,font=typeface('Sans',18),fill=gold)
    for n,(cy,film,m) in enumerate(panels):
        y=61+(h+70)*n
        a=m['blender']
        printpage.paste(cy,(left,y))
        printpage.paste(film,(right,y))
        for x,label in [(left,f"B{a['frame']:04d}    {a['camera']}"),
                        (right,f"F{m['frame']:04d}    {m['file']}   +{m['clip_frame']:03d}")]:
            paint.text((x,y+h+12),label,font=typeface('SansMono',16),fill=light)
        paint.text((left+w,y+h+12),f"{a['lens']:.2f} mm",anchor='ra',font=typeface('SansMono',16),fill=gold)
    paint.text((left,printpage.height-27),'NJU-3D    /    GULOU    VI                    © OpenStreetMap contributors    ·    openstreetmap.org/copyright',
               font=typeface('Sans',13),fill=gold)
    if o.out.suffix!='.jpg' or o.out.with_suffix('.json').exists():raise ValueError('New JPEG')
    with o.out.open('xb') as f:printpage.save(f,'JPEG',quality=95,subsampling=0)
    with Image.open(o.out) as t:
        t.load()
        if t.size!=printpage.size:raise ValueError('Missing panels')
    with o.out.with_suffix('.json').open('x') as f:
        json.dump(dict(path=edit['hash'],sha256=digest(o.out),pairs=[m for _,_,m in panels]),
                  f,ensure_ascii=False,indent=2,allow_nan=False)
    print(o.out,printpage.size,digest(o.out))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('take','out'):p.add_argument(arg,type=Path)
    for opt in ('rolls','proofs'):p.add_argument('--'+opt,type=Path,nargs='+',required=True)
    compare(p.parse_args())
