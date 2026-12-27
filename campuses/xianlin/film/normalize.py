"""One offline mixdown to 24-bit PCM, aligned to the video frame count."""
import argparse
import subprocess as sp
from pathlib import Path
import json
import re


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mix',type=Path)
    p.add_argument('pcm',type=Path)
    a=p.parse_args()
    if a.pcm.exists():
        raise FileExistsError(a.pcm)
    command=['ffmpeg','-nostdin','-hide_banner','-i',str(a.mix),'-af']
    filt='loudnorm=I=-17:LRA=13:TP=-1.7'
    report=sp.run(command+[filt+':print_format=json','-f','null','-'],stderr=sp.PIPE,text=True,check=True)
    values=json.loads(re.findall(r'{[^{}]*}',report.stderr)[-1])
    print(values)
    for prop,tag in [('I','i'),('TP','tp'),('LRA','lra'),('thresh','thresh')]:
        filt+=f":measured_{prop}={values['input_'+tag]}"
    filt+=f":offset={values['target_offset']}:linear=true:print_format=summary"
    sp.run(command+[filt,'-ar','48000','-c:a','pcm_s24le',str(a.pcm)],check=True)


if __name__=='__main__':
    main()
