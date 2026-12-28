"""Create Chinese chapter markers and optional subtitles from the verified edit."""

import argparse
import json
from pathlib import Path


def mark(ms,separator):
    hours,q=divmod(ms,3600000)
    minutes,q=divmod(q,60000)
    seconds,sub=divmod(q,1000)
    return f'{hours:02d}:{minutes:02d}:{seconds:02d}{separator}{sub:03d}'


def attributed(comment):
    """Carry the terrain and map credits even when a film leaves its folder."""
    source=Path(__file__).resolve().parents[1]/'survey/NOTICE.txt'
    lines=source.read_text(encoding='utf8').splitlines()
    text=' · '.join([comment,*(s.strip() for s in lines if s.strip())])
    for special in ('\\', '=', chr(59), '#'):
        text=text.replace(special,'\\'+special)
    return text


def generate(edit,names,folder,comment='三维重建研究影像'):
    fps=edit['fps']
    total=edit['cuts'][-1]['end']
    # The short film can revisit a shot. Chapter offsets refer to its
    # first excerpt, including when validating the end of the shot.
    at={}
    for c in edit['cuts']:
        at.setdefault(c['name'],c)
    def cue(key):
        name,_,seconds=key.partition('+')
        c=at[name]
        frame=c['start']-1+int(round(float(seconds or '0')*fps))
        if not (c['start']-1<=frame<c['end']):
            raise ValueError('Chapter offset beyond source clip '+key)
        return frame
    times=[cue(row[0]) for row in names]
    titles=[row[1] for row in names]
    if times[0] or any(b<=a for a,b in zip(times,times[1:])):
        raise ValueError('Expected ordered chapter names starting at the first shot')
    srt=[]
    web=['WEBVTT\n']
    meta=[';FFMETADATA1','title=仙林 · 校园漫游','artist=NJU-3D','comment='+attributed(comment)]
    for i,(start,end,title) in enumerate(zip(times,times[1:]+[total],titles)):
        if any(char in title for char in '\r\n=;#\\'):
            raise ValueError('Unsupported chapter text')
        meta.extend(['[CHAPTER]',f'TIMEBASE=1/{fps}',f'START={start}',f'END={end}','title='+title])
        first=round(1000*start/fps)+130
        stop=min(first+3310,round(1000*end/fps)-193)
        if stop<=first:
            raise ValueError('Chapter too short')
        for rows,sep in ((srt,','),(web,'.')):
            rows.append(f'{i+1}\n{mark(first,sep)} --> {mark(stop,sep)}\n{title}\n')
    folder.mkdir(parents=True,exist_ok=False)
    with (folder/'chapters.json').open('x',encoding='utf-8') as stream:
        json.dump([dict(frame=i+1,seconds=i/fps,name=v) for i,v in zip(times,titles)],
                  stream,ensure_ascii=False,indent=2)
    for name,rows in [('chapters.ffmeta',meta),('Xianlin.srt',srt),('Xianlin.vtt',web)]:
        (folder/name).write_text('\n'.join(rows)+'\n',encoding='utf-8')
    print(len(times),'chapters',total,'frames')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cutlist',type=Path)
    p.add_argument('names',type=Path)
    p.add_argument('folder',type=Path)
    args=p.parse_args()
    generate(json.loads(args.cutlist.read_text()),json.loads(args.names.read_text()),args.folder)
