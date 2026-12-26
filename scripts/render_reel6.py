import argparse, array, hashlib, json, math, pathlib, re, subprocess, sys, wave
from PIL import Image, ImageDraw, ImageFont
import numpy as np
P=argparse.ArgumentParser(); P.add_argument('--edition',required=True);P.add_argument('--out',required=True);P.add_argument('--voice',required=True);P.add_argument('--no-music',action='store_true'); args=P.parse_args()
edition=json.loads(pathlib.Path(args.edition).read_text())
OUT=pathlib.Path(args.out); OUT.mkdir(parents=True,exist_ok=True)
voice=pathlib.Path(args.voice)
expected='6f52a751e2349abe7a76735eb09dc1875298c77ea2342ffd2fef79ff81b87f22'
if hashlib.sha256(voice.read_bytes()).hexdigest()!=expected: raise SystemExit('Unapproved voice hash')
if hashlib.sha256(pathlib.Path(str(voice)+'.json').read_bytes()).hexdigest()!='141d612cc0a95ed7efc1ca936b845c2364967f2e9217c5dbfcf69fc4d6c65860': raise SystemExit('Unapproved voice config hash')
if edition.get('version')!='6.0' or edition.get('rights',{}).get('external_assets')!=[]: raise SystemExit('Unverified media: v6.0 accepts original graphics only')
if edition.get('rights',{}).get('review_status') not in ('private_preview','editorial_reviewed'): raise SystemExit('Editorial review required')
if not 4<=len(edition['scenes'])<=9 or not edition.get('sources'): raise SystemExit('Missing editorial sources/scenes')
if not isinstance(edition.get('edition_id'),str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',edition['edition_id']): raise SystemExit('Invalid edition ID')
if not all(x in edition.get('platforms',{}) for x in ('youtube','instagram','facebook','tiktok')): raise SystemExit('Four platform captions are required')
if not all(isinstance(edition['rights'].get(k),str) and edition['rights'][k] for k in ('editorial','graphics','voice','music')): raise SystemExit('Rights documentation incomplete')
if edition['rights']['review_status']=='editorial_reviewed' and edition.get('kind')!='editorial': raise SystemExit('Only editorial editions may be reviewed for transfer')
for s in edition['sources']:
 if not s.get('url','').startswith('https://'): raise SystemExit('Invalid source')
W,H=1080,1920
bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
regular='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
def font(sz, b=True):return ImageFont.truetype(bold if b else regular,sz)
def col(h):return tuple(int(h[i:i+2],16) for i in (1,3,5))
def check(d,x,y,c):
 d.line((x,y+20,x+20,y+42,x+60,y-6),fill=c,width=13,joint='curve')
def card(s,i,n):
 accent=s['color']; rgb=col(accent)
 xx,yy=np.meshgrid(np.arange(W),np.arange(H)); rr=((xx-550)/800)**2+((yy-820)/1100)**2
 glow=np.maximum(0,1-rr)
 base=np.zeros((H,W,3),dtype=np.uint8)
 for ch,c in enumerate(rgb): base[:,:,ch]=np.clip(8+6*ch+glow*c*.16,0,255)
 im=Image.fromarray(base);d=ImageDraw.Draw(im)
 for x in range(0,W,90):d.line((x,0,x,H),fill='#101e31',width=1)
 for y in range(0,H,90):d.line((0,y,W,y),fill='#101e31',width=1)
 d.rounded_rectangle((80,120,1000,220),26,fill='#101526',outline='#32445b',width=2)
 d.text((112,144),'LOOTSTOP',font=font(48),fill='#e6f3ff')
 d.text((760,158),'FIELD GUIDE',font=font(24),fill=accent)
 d.text((85,290),s['label'],font=font(30),fill=accent)
 lines=[];line=''
 sz=72
 for word in s['headline'].split():
  trial=(line+' '+word).strip()
  if line and d.textlength(trial,font=font(sz))>900:lines.append(line);line=word
  else:line=trial
 lines.append(line)
 if len(lines)>3: raise ValueError('Headline too long')
 d.multiline_text((83,355),'\n'.join(lines),font=font(sz),fill='#f4f8ff',spacing=6)
 d.rounded_rectangle((85,650,995,1260),42,fill='#0b1325',outline=accent,width=3)
 # Custom illustrations fabricated from elementary vector-like shapes only.
 v=s['visual']
 if v=='disc':
  d.rounded_rectangle((226,734,654,1134),35,fill='#112c43',outline=accent,width=6)
  d.rectangle((250,774,630,850),fill='#17445e')
  d.text((280,780),'GAME',font=font(44),fill='#e6f3ff')
  for r,co in [(182,'#1c4667'),(156,'#3682a5'),(129,'#0e294a'),(95,'#1e4d67'),(32,'#0b1325')]:
   d.ellipse((700-r,974-r,700+r,974+r),fill=co,outline=accent,width=3)
  d.line((567,1085,800,865),fill='#a7eeff',width=9)
 elif v=='console':
  d.rounded_rectangle((200,736,480,1140),26,fill='#1a3441',outline=accent,width=5)
  d.rounded_rectangle((252,872,428,899),13,fill='#060916')
  d.ellipse((260,1020,305,1065),fill=accent)
  d.rounded_rectangle((600,736,880,1140),26,fill='#242a42',outline='#67758b',width=5)
  d.ellipse((662,845,818,1001),outline='#ff7387',width=8)
  d.line((682,865,798,981),fill='#ff7387',width=8)
  d.text((229,1160),'DISC DRIVE',font=font(28),fill=accent);d.text((612,1160),'DIGITAL ONLY',font=font(26),fill='#aab9c9')
 elif v=='inspect':
  d.ellipse((245,722,815,1180),fill='#23435c',outline=accent,width=6)
  d.ellipse((465,899,595,1005),fill='#0b1325',outline=accent,width=5)
  for a,b in [((340,810),(650,1020)),((400,788),(720,925)),((608,1050),(713,978))]:d.line((*a,*b),fill='#f4a55f',width=6)
  d.ellipse((600,780,845,1025),outline='#f4f8ff',width=13)
  d.line((805,985,930,1110),fill='#f4f8ff',width=23)
 elif v=='ticket':
  d.rounded_rectangle((220,775,860,1125),36,fill='#2b2451',outline=accent,width=6)
  for x in (220,860):d.ellipse((x-42,908,x+42,992),fill='#0b1325')
  d.text((290,826),'BONUS CODE',font=font(47),fill='#f4f8ff')
  d.text((295,930),'XXXX - XXXX',font=font(44),fill=accent)
  d.rounded_rectangle((320,1040,760,1110),18,fill='#101526')
  d.text((383,1055),'REDEEM ONCE',font=font(29),fill='#ffc85c')
 elif v=='compare':
  for x,ht,val in [(270,280,'PRICE'),(490,180,'SHIPPING'),(710,360,'CONDITION')]:
   d.rounded_rectangle((x,1100-ht,x+105,1100),20,fill=accent if val=='CONDITION' else '#244359')
   d.text((x-35,1135),val,font=font(25),fill='#d5e9f6')
  d.line((180,1103,900,1103),fill='#55778f',width=3)
  d.text((200,705),'COMPARE THE WHOLE DEAL',font=font(30),fill=accent)
 elif v=='controller':
  d.rounded_rectangle((245,810,835,1110),100,fill='#16334d',outline=accent,width=7)
  d.rounded_rectangle((335,890,465,935),10,fill=accent);d.rounded_rectangle((377,847,422,980),10,fill=accent)
  for x,y in [(675,870),(720,915),(630,915),(675,960)]: d.ellipse((x-17,y-17,x+17,y+17),fill=accent)
  d.ellipse((500,1000,560,1060),outline='#90a7bc',width=7)
 elif v=='timeline':
  d.line((230,940,850,940),fill='#56738b',width=10)
  for j,x in enumerate((280,540,800)):
   d.ellipse((x-45,895,x+45,985),fill=accent if j==1 else '#23435c',outline=accent,width=5)
   d.rounded_rectangle((x-80,1050,x+80,1085),11,fill='#284660')
  d.text((265,780),'WHAT CHANGED?',font=font(44),fill='#f4f8ff')
 elif v=='network':
  for x,y in [(540,960),(300,800),(780,800),(300,1120),(780,1120)]:
   if x!=540:d.line((540,960,x,y),fill='#46617b',width=8)
   d.ellipse((x-52,y-52,x+52,y+52),fill='#18354a',outline=accent,width=6)
  d.ellipse((500,920,580,1000),fill=accent)
 elif v=='headline':
  for j,y in enumerate((790,920,1050)):
   d.rounded_rectangle((200,y,880,y+95),20,fill='#17334b',outline=accent if j==0 else '#314d65',width=3)
   d.rectangle((230,y+24,270,y+65),fill=accent)
   d.rounded_rectangle((300,y+30,745-j*70,y+56),8,fill='#7593ad')
 elif v=='checklist':
  for y,t in [(795,'COMPATIBILITY'),(940,'CONDITION'),(1085,'VALUE')]:
   d.rounded_rectangle((195,y,890,y+100),20,fill='#18344a')
   check(d,225,y+25,accent);d.text((315,y+26),t,font=font(40),fill='#f4f8ff')
 else: raise SystemExit('Unapproved visual')
 d.text((95,1300),'ORIGINAL EDITORIAL GRAPHIC',font=font(25),fill='#90a7bc')
 d.text((95,1600),'lootstop.xyz',font=font(36),fill='#e6f3ff')
 d.text((880,1610),f'{i:02}/{n:02}',font=font(26),fill=accent)
 for j in range(n):
  left=95+j*int(890/n); d.rounded_rectangle((left,1690,left+int(890/n)-12,1700),4,fill=accent if j<i else '#304050')
 return im
def run(cmd):subprocess.run(cmd,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
def ts(t):
 cs=round(t*100);return f'{cs//360000}:{cs//6000%60:02d}:{cs//100%60:02d}.{cs%100:02d}'
clips=[]; durations=[]; all_srt=[]; elapsed=0
for i,s in enumerate(edition['scenes'],1):
 print('Rendering scene',i,flush=True)
 card(s,i,len(edition['scenes'])).save(OUT/f'scene{i}.png')
 wav=OUT/f'voice{i}.wav'
 subprocess.run([sys.executable,'-m','piper','--model',str(voice),'--output_file',str(wav)],input=s['narration'],text=True,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 with wave.open(str(wav)) as f:speech=f.getnframes()/f.getframerate()
 dur=speech+.55; durations.append(dur); frames=math.ceil(dur*30)
 # Timing follows narration length; phrasing estimated, not word-level forced alignment.
 words=s['narration'].split(); phrases=[' '.join(words[j:j+5]) for j in range(0,len(words),5)]
 weights=[len(x) for x in phrases]; total=sum(weights); offset=0
 ass=OUT/f'scene{i}.ass'
 header='''[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,48,&H00FFFFFF,&H0000FFFF,&H00101623,&H00101623,-1,0,0,0,100,100,0,0,3,8,0,2,100,180,413,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
 lines=[]
 for phrase,weight in zip(phrases,weights):
  next_offset=offset+speech*weight/total
  clean=re.sub(r'[{}\\]','',phrase)
  lines.append(f'Dialogue: 0,{ts(offset)},{ts(next_offset)},Default,,0,0,0,,{clean}')
  all_srt.append((elapsed+offset,elapsed+next_offset,clean));offset=next_offset
 ass.write_text(header+'\n'.join(lines)+'\n')
 # Soft motion, brief cut-fades, and timed captions. Safe margins for phone UI.
 vf=f"scale=1296:2304,zoompan=z='1.00+0.035*on/{frames}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s=1080x1920:fps=30,fade=t=in:d=0.15,fade=t=out:st={dur-.18}:d=0.18,subtitles={ass}"
 clip=OUT/f'clip{i}.mp4';run(['ffmpeg','-y','-i',str(OUT/f'scene{i}.png'),'-i',str(wav),'-vf',vf,'-af','apad','-t',str(dur),'-c:v','libx264','-threads','2','-preset','veryfast','-crf','22','-pix_fmt','yuv420p','-c:a','aac','-ar','48000','-ac','2',str(clip)])
 clips.append(clip.name);elapsed+=dur
if not 61<=elapsed<=95:raise SystemExit(f'Duration outside 61-95s: {elapsed:.1f}')
(OUT/'concat.txt').write_text(''.join("file '"+x+"'\n" for x in clips))
base=OUT/'dry.mp4';run(['ffmpeg','-y','-f','concat','-safe','0','-i',str(OUT/'concat.txt'),'-c','copy',str(base)])
final=OUT/'reel.mp4'
if args.no_music:base.replace(final)
else:
 rate=24000;t=np.arange(int(rate*elapsed))/rate; beat=60/108; phase=t%beat
 roots=np.array([110,130.8128,164.8138,146.8324]);root=roots[(t/(beat*4)).astype(int)%4]
 ar=np.array([2,3,4,3]);arp=np.sin(2*np.pi*root*ar[(t/(beat/2)).astype(int)%4]*t)*np.exp(-(t%(beat/2))*10)
 bass=np.sin(2*np.pi*root*t)*np.exp(-phase*5)
 kick=np.sin(2*np.pi*(48*phase+2*(1-np.exp(-phase*35))))*np.exp(-phase*24)
 fade=np.minimum(1,np.minimum(t/.5,(elapsed-t)/.7))
 a=(fade*(.09*bass+.045*arp+.08*kick)*32767).astype('<i2')
 with wave.open(str(OUT/'bed.wav'),'wb') as f:f.setnchannels(1);f.setsampwidth(2);f.setframerate(rate);f.writeframes(a.tobytes())
 run(['ffmpeg','-y','-i',str(base),'-i',str(OUT/'bed.wav'),'-filter_complex','[1:a]volume=0.22[bed];[0:a][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]','-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','160k','-movflags','+faststart',str(final)])
def srt_time(t):
 ms=round(t*1000);return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
(OUT/'subtitles.srt').write_text('\n\n'.join(f'{i}\n{srt_time(a)} --> {srt_time(b)}\n{phrase}' for i,(a,b,phrase) in enumerate(all_srt,1)))
platforms=edition['platforms']
srcs='\n'.join(s['url'] for s in edition['sources'])
platforms['youtube']['description'] += '\n\nSources:\n'+srcs
caption={'edition_id':edition['edition_id'],'version':'6.0','kind':edition['kind'],'title':edition['title'],'sources':edition['sources'],'rights':edition['rights'],'duration_seconds':round(elapsed,2),'platforms':platforms,'media_sha256':hashlib.sha256(final.read_bytes()).hexdigest()}
(OUT/'caption.json').write_text(json.dumps(caption,indent=2));print('Duration',round(elapsed,2),flush=True)
