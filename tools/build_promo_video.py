import re, subprocess, os, textwrap
base=os.path.expanduser('~/workspace/whop/tiktok-novel-videos')
script=open(f'{base}/02-bad-manners-full-script.txt').read()
text=script.replace('Narrator:',' ').replace('\n',' ')
sentences=[s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if s.strip()]
# merge very short sentences
merged=[]
for s in sentences:
    if merged and len(merged[-1])<45:
        merged[-1]+=' '+s
    else:
        merged.append(s)
total_chars=sum(len(s) for s in merged)
duration=1038.0
offset=3.0
def ts(t):
    h=int(t//3600); m=int(t%3600//60); sec=t%60
    return f"{h}:{m:02d}:{sec:05.2f}"
lines=[]
lines.append("[Script Info]\nScriptType: v4.00+\nPlayResX: 720\nPlayResY: 1280\nWrapStyle: 0\n")
lines.append("[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding")
lines.append("Style: Sub,Noto Sans,46,&H00FFFFFF,&H0000FFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,3,1,5,40,40,0,1")
lines.append("Style: Top,Noto Sans,34,&H0000D7FF,&H0000FFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,2,1,8,30,30,36,1")
lines.append("Style: Bottom,Noto Sans,26,&H00FFFFFF,&H0000FFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,2,1,2,30,30,30,1")
lines.append("\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text")
lines.append(f"Dialogue: 0,{ts(offset)},{ts(offset+duration)},Top,,0,0,0,,FULL STORY \\u00b7 17 MINUTES")
lines.append(f"Dialogue: 0,{ts(offset)},{ts(offset+duration)},Bottom,,0,0,0,,@cozypetcrew \\u00b7 Fictional story")
t=offset
for s in merged:
    d=duration*len(s)/total_chars
    wrapped='\\N'.join(textwrap.wrap(s, width=30))
    wrapped=wrapped.replace('fourteen hundred dollars','{\\c&H00FFFF&}fourteen hundred dollars{\\c&HFFFFFF&}')
    wrapped=wrapped.replace('one billion yuan','{\\c&H00FFFF&}one billion yuan{\\c&HFFFFFF&}')
    lines.append(f"Dialogue: 0,{ts(t)},{ts(t+d)},Sub,,0,0,0,,{wrapped}")
    t+=d
open(f'{base}/subs.ass','w').write('\n'.join(lines))
print(len(merged),'subtitle cues, ends',t)

# cover image
from PIL import Image, ImageDraw, ImageFont
subprocess.run(['ffmpeg','-y','-ss','12','-i',os.path.expanduser('~/workspace/whop/dandan-video/dandan_silent.mp4'),'-frames:v','1',f'{base}/cover_bg.jpg'],capture_output=True)
img=Image.open(f'{base}/cover_bg.jpg').convert('RGB')
# center crop 9:16 then resize 720x1280
w,h=img.size; cw=int(h*9/16); x=(w-cw)//2
img=img.crop((x,0,x+cw,h)).resize((720,1280))
dark=Image.new('RGB',(720,1280),(10,16,40))
img=Image.blend(img,dark,0.55)
d=ImageDraw.Draw(img)
def font(sz,bold=True):
    p='/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf'
    return ImageFont.truetype(p,sz)
def center(y,txt,sz,color):
    f=font(sz); box=d.textbbox((0,0),txt,font=f); d.text(((720-(box[2]-box[0]))/2,y),txt,font=f,fill=color)
center(180,'FULL STORY',64,(255,215,0))
center(260,'17 MINUTES',54,(255,255,255))
d.line([(160,360),(560,360)],fill=(255,215,0),width=4)
center(430,'EVERY TIME I',58,(255,255,255))
center(500,'LOSE MY TEMPER',58,(255,255,255))
center(610,'I GET $1,400',76,(255,215,0))
center(760,'SYSTEM REVENGE',48,(255,255,255))
center(1080,'@cozypetcrew',32,(200,200,200))
img.save(f'{base}/02-bad-manners-cover.jpg',quality=90)
print('cover done')
