"""Compare the two actual one-takes by shot time. Cameras differ in elevation and pitch."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,subprocess,sys

def font(size,style='Regular'):
    return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+style+'.ttc',size,index=2)

def pair(earlier,current,directory):
    plate=directory/'titles.png'
    movie=directory/'03-04.mp4'
    directory.mkdir(exist_ok=False)
    for file in (earlier,current):
        info=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-of','json',file]))['streams'][0]
        if info['nb_frames']!='912' or info['avg_frame_rate']!='24/1' or abs(float(info['start_time']))>.0001:
            raise ValueError('Expect two full edits from the first frame')
    image=Image.new('RGB',(1968,720),'#112d29')
    pen=ImageDraw.Draw(image)
    for x,ver,title in [(24,'03','第三稿     /     一路向北'),(984,'04','第四稿     /     秋雨初霁')]:
        pen.text((x+5,46),ver,fill='#e6b278',font=font(32,'Bold'),anchor='lm')
        pen.text((x+82,46),title,fill='#fcf6e7',font=font(31),anchor='lm')
        pen.text((x+948,47),'NJU – 3D      /      GULOU',fill='#c6d1c6',font=font(21),anchor='rm')
    pen.text((32,676),'汉口路门     —     中央庭院     —     北大楼',font=font(26),fill='#f9e8c7',anchor='lm')
    pen.text((1934,676),'同步时间对照     /     地形和运镜有调整，画面未作空间配准',font=font(22),fill='#d5e2da',anchor='rm')
    filters='[0:v]scale=960:540:flags=lanczos,setsar=1[a];[1:v]scale=960:540:flags=lanczos,setsar=1[b];[a][b]hstack=inputs=2[views];[views]pad=1968:720:24:90[deck];[deck][2:v]overlay=0:0:format=auto:repeatlast=1,format=yuv420p[out]'
    # The middle of the generated title plate is transparent.
    img=image.convert('RGBA')
    ImageDraw.Draw(img).rectangle((24,90,1943,629),fill=(0,0,0,0))
    img.save(plate)
    subprocess.run(['ffmpeg','-n','-v','error','-filter_complex_threads','2','-threads','2','-i',earlier,
                    '-threads','2','-i',current,'-i',plate,'-filter_complex',filters,
                    '-map','[out]','-map','1:a:0','-threads','3','-c:v','libx264','-crf','19','-preset','veryfast',
                    '-c:a','copy','-movflags','+faststart','-metadata','title=Gulou 03 / 04',
                    '-metadata','comment=Map data © OpenStreetMap contributors, https://www.openstreetmap.org/copyright ODbL 1.0. SRTM USGS.',movie],check=True)
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-of','json',movie]))
    v,a=info['streams']
    if v['nb_read_frames']!='912' or v['avg_frame_rate']!='24/1' or abs(float(a['duration'])-38)>.04:
        raise ValueError('Invalid dual screening copy')
    print(movie,movie.stat().st_size)

if __name__=='__main__':pair(*map(Path,sys.argv[1:]))
