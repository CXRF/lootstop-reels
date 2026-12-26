"""LootStop 6.1: fail-closed editorial visual renderer, no source audio."""
import argparse, hashlib, json, math, pathlib, re, subprocess, sys, tempfile, urllib.parse, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
P=argparse.ArgumentParser()
for k in ('edition','registry','assets','out','voice'): P.add_argument('--'+k,required=True)
P.add_argument('--fetch-approved',action='store_true'); A=P.parse_args()
E=json.loads(pathlib.Path(A.edition).read_text());R=json.loads(pathlib.Path(A.registry).read_text()); assets=pathlib.Path(A.assets);assets.mkdir(parents=True,exist_ok=True);out=pathlib.Path(A.out);out.mkdir(parents=True,exist_ok=True)
voice=pathlib.Path(A.voice)
def digest(path):
 with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def require(cond,msg):
 if not cond:raise SystemExit(msg)
def sh(cmd):
 p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 if p.returncode: raise RuntimeError(p.stderr.decode(errors='replace')[-1500:])
 return p.stdout
require(digest(voice)=='6f52a751e2349abe7a76735eb09dc1875298c77ea2342ffd2fef79ff81b87f22','Unapproved voice')
require(digest(pathlib.Path(str(voice)+'.json'))=='141d612cc0a95ed7efc1ca936b845c2364967f2e9217c5dbfcf69fc4d6c65860','Unapproved voice config')
require(E.get('version')=='6.1' and E.get('format') in ('gaming_moments','trailer_spotlight'),'Invalid clip format')
require((E.get('kind'),E.get('review_status')) in [('private_preview','private_preview'),('editorial','editorial_reviewed')],'Review required')
require(re.fullmatch(r'[a-zA-Z0-9_-]{1,80}',E.get('edition_id','')),'Invalid edition ID')
require(2<=len(E.get('scenes',[]))<=12 and E.get('sources'),'Missing sources or scenes')
require(all(x in E.get('platforms',{}) for x in ('youtube','instagram','facebook','tiktok')),'Missing captions')
require(all(urllib.parse.urlparse(x.get('url','')).scheme=='https' for x in E['sources']),'Sources must be HTTPS')
require(R.get('schema')==1,'Incompatible rights registry')
B={}
for S in E['scenes']:
 i=S.get('asset')
 require(i in R['assets'],'Unapproved asset '+str(i)); m=R['assets'][i]
 require(m.get('commercial_editorial_allowed') is True and m.get('game')==E['game'] and m.get('audio')=='none','Incorrect rights scope')
 require(m.get('scope') and m.get('credit') and m.get('evidence') and m.get('permission_url'),'Missing permission evidence')
 require(all(urllib.parse.urlparse(m[k]).scheme=='https' for k in ('source_url','permission_url','official_link')),'Non-HTTPS rights link')
 require(m['media_kind'] in ('animated_gif','still_png','silent_video'),'Unsupported asset type')
 name=m['filename']; require(re.fullmatch(r'[a-zA-Z0-9_.-]+',name) and pathlib.Path(name).name==name and '..' not in name,'Unsafe filename')
 path=assets/name
 if not path.exists() and A.fetch_approved:
  # Only publisher-reviewed image formats are fetched; no audiovisual/music fetches.
  require(m['media_kind'] in ('animated_gif','still_png') and urllib.parse.urlparse(m['source_url']).path.lower().endswith(('.gif','.png')),'External video requires separately vetted local silent bytes')
  temp=assets/(name+'.tmp')
  sh(['curl','--fail','--silent','--show-error','--proto','=https','--proto-redir','=https','--max-time','120','--max-filesize','60000000','-L',m['source_url'],'-o',str(temp)])
  require(digest(temp)==m['sha256'],'Remote asset changed; manual rights review required');temp.replace(path)
 require(path.is_file() and not path.is_symlink() and digest(path)==m['sha256'],'Asset missing or hash mismatch')
 if i not in B:
  info=json.loads(sh(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]));streams=info['streams']
  require(len(streams)==1 and streams[0]['codec_type']=='video','Source audio or unexpected stream is forbidden')
  require((m['media_kind']!='animated_gif' or streams[0]['codec_name']=='gif') and (m['media_kind']!='still_png' or streams[0]['codec_name']=='png'),'Unexpected media type')
  dur=float(info.get('format',{}).get('duration',0) or 0); B[i]=(path,m,dur)
for S in E['scenes']:
 require(re.fullmatch(r'#[0-9a-fA-F]{6}',S.get('accent','')) and 0.5<=float(S.get('speed',1))<=1.2 and 3<=len(S['narration'].split())<=40,'Invalid scene design or text')
W,H=1080,1920;bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(sz):return ImageFont.truetype(bold,sz)
def wrap(d,txt,sz,w):
 lines=[];line=''
 for word in txt.split():
  trial=(line+' '+word).strip()
  if line and d.textlength(trial,font=font(sz))>w:lines.append(line);line=word
  else:line=trial
 return lines+[line]
def card(s,m,i,count,path):
 f=out/f'first-{i}.png';sh(['ffmpeg','-y','-v','error','-i',str(path),'-frames:v','1',str(f)])
 source=Image.open(f).convert('RGB'); fit=max(W/source.width,H/source.height); bg=source.resize((int(source.width*fit),int(source.height*fit)),Image.Resampling.LANCZOS)
 l=(bg.width-W)//2;t=(bg.height-H)//2;bg=bg.crop((l,t,l+W,t+H)).filter(ImageFilter.GaussianBlur(35)); bg=Image.blend(bg,Image.new('RGB',(W,H),'#080c18'),.79)
 d=ImageDraw.Draw(bg);a=s['accent']
 d.rounded_rectangle((70,120,1010,226),28,fill='#101828',outline=a,width=3);d.text((106,143),'LOOTSTOP',font=font(47),fill='#ffffff')
 label='GAMING MOMENTS' if E['format']=='gaming_moments' else 'TRAILER SPOTLIGHT'
 d.text((620 if E['format']=='gaming_moments' else 585,160),label,font=font(24),fill=a)
 d.text((80,293),E['game'].upper(),font=font(31),fill=a)
 sz=76; lines=wrap(d,s['headline'],sz,915)
 while len(lines)>3:sz-=4;lines=wrap(d,s['headline'],sz,915)
 d.multiline_text((78,355),'\n'.join(lines),font=font(sz),fill='#f5f9ff',spacing=7)
 d.rounded_rectangle((26,654,1054,1238),25,fill='#0a111c',outline=a,width=4)
 type_label='OFFICIAL GAMEPLAY' if m['media_kind']!='still_png' else 'OFFICIAL SCREENSHOT'
 if s.get('replay'):type_label='SLOW-MOTION REPLAY'
 d.text((80,1262),type_label,font=font(26),fill=a)
 d.text((80,1303),'Credit: '+m['credit'],font=font(25),fill='#c8d8e8')
 d.text((78,1615),'lootstop.xyz',font=font(36),fill='#f3f6ff');d.text((870,1625),f'{i:02}/{count:02}',font=font(28),fill=a)
 for j in range(count):
  q=78+j*int(922/count);d.rounded_rectangle((q,1690,q+int(922/count)-10,1700),4,fill=a if j<i else '#384456')
 bg.save(out/f'card-{i}.png')
def ts(t):
 c=round(t*100);return f'{c//360000}:{c//6000%60:02}:{c//100%60:02}.{c%100:02}'
ASS="""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,54,&H00FFFFFF,&H0000FFFF,&H00101623,&H00101623,-1,0,0,0,100,100,0,0,3,9,0,2,100,180,393,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
clips=[];elapsed=0;subs=[]
for i,s in enumerate(E['scenes'],1):
 path,m,srcdur=B[s['asset']];card(s,m,i,len(E['scenes']),path)
 voicefile=out/f'voice-{i}.wav'
 subprocess.run([sys.executable,'-m','piper','--model',str(voice),'--output_file',str(voicefile)],input=s['narration'],text=True,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 with wave.open(str(voicefile)) as w: speech=w.getnframes()/w.getframerate()
 speed=float(s.get('speed',1));dur=speech+.45
 # Do not loop a moment deceptively. Hold last frame briefly if spoken analysis outlasts motion.
 words=s['narration'].split();phrases=[' '.join(words[k:k+5]) for k in range(0,len(words),5)]
 total=sum(map(len,phrases));pos=0;lines=[]
 for ph in phrases:
  nxt=pos+speech*len(ph)/total;clean=re.sub(r'[{}\\]','',ph);lines.append(f'Dialogue: 0,{ts(pos)},{ts(nxt)},Default,,0,0,0,,{clean}');subs.append((elapsed+pos,elapsed+nxt,clean));pos=nxt
 ass=out/f'sub-{i}.ass';ass.write_text(ASS+'\n'.join(lines)+'\n')
 if m['media_kind']=='still_png':
  source_args=['-loop','1','-framerate','30','-i',str(path)]
  source_filter='[1:v]scale=1000:562:force_original_aspect_ratio=decrease,pad=1000:562:(ow-iw)/2:(oh-ih)/2:black,setsar=1,fps=30[game]'
 else:
  source_args=(['-ignore_loop','1'] if m['media_kind']=='animated_gif' else [])+['-i',str(path)]
  source_filter=f'[1:v]setpts=(PTS-STARTPTS)/{speed},scale=1000:562:force_original_aspect_ratio=decrease,pad=1000:562:(ow-iw)/2:(oh-ih)/2:black,setsar=1,fps=30,tpad=stop_mode=clone:stop_duration=30[game]'
 vf=source_filter+f';[0:v][game]overlay=40:665:shortest=1,fade=t=in:d=0.12,fade=t=out:st={max(.1,dur-.15)}:d=0.15,subtitles={ass}[v]'
 clip=out/f'clip-{i}.mp4';sh(['ffmpeg','-y','-v','error','-loop','1','-framerate','30','-i',str(out/f'card-{i}.png'),*source_args,'-i',str(voicefile),'-filter_complex_threads','2','-filter_complex',vf,'-map','[v]','-map','2:a','-af','apad','-t',str(dur),'-c:v','libx264','-threads','2','-preset','veryfast','-crf','22','-pix_fmt','yuv420p','-c:a','aac','-ar','48000','-ac','2',str(clip)])
 clips.append(clip.name);elapsed+=dur;print(f'Scene {i}: {dur:.2f}s',flush=True)
require(15<=elapsed<=95,'Clip duration outside 15–95s')
(out/'concat.txt').write_text(''.join("file '"+x+"'\n" for x in clips));dry=out/'dry.mp4';sh(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',str(out/'concat.txt'),'-c','copy',str(dry)])
# Original procedural music; no source audio and no samples.
rate=24000;t=np.arange(int(rate*elapsed))/rate;beat=60/(116 if E['format']=='gaming_moments' else 104);ph=t%beat;root=np.array([110,146.8324,130.8128,164.8138])[(t/(4*beat)).astype(int)%4]
music=(.07*np.sin(2*np.pi*root*t)*np.exp(-ph*5)+.035*np.sin(2*np.pi*root*2*t)*np.exp(-(t%(beat/2))*10)+.065*np.sin(2*np.pi*(48*ph+2*(1-np.exp(-ph*35))))*np.exp(-ph*24))*np.minimum(1,np.minimum(t/.5,(elapsed-t)/.7))
with wave.open(str(out/'bed.wav'),'wb') as f:f.setnchannels(1);f.setsampwidth(2);f.setframerate(rate);f.writeframes((music*32767).astype('<i2').tobytes())
final=out/'reel.mp4';sh(['ffmpeg','-y','-v','error','-i',str(dry),'-i',str(out/'bed.wav'),'-filter_complex','[1:a]volume=0.25[bed];[0:a][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]','-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','160k','-movflags','+faststart',str(final)])
def srt(t):
 ms=round(t*1000);return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
(out/'subtitles.srt').write_text('\n\n'.join(f'{i}\n{srt(a)} --> {srt(b)}\n{p}' for i,(a,b,p) in enumerate(subs,1)))
credit_lines=list(dict.fromkeys(f"{m['game']} visual courtesy of {m['credit']} — {m['permission_url']}" for _,m,_ in B.values()))
credits='\n'.join(credit_lines); p=E['platforms'];p['youtube']['description']+='\n\nVisual credits and permission:\n'+credits+'\nSources:\n'+'\n'.join(x['url'] for x in E['sources'])
for platform in ('instagram','facebook','tiktok'):p[platform]['caption']+='\nVisual: '+', '.join(dict.fromkeys(m['credit'] for _,m,_ in B.values()))+' | '+next(iter(B.values()))[1]['permission_url']
manifest={'version':'6.1','format':E['format'],'kind':E['kind'],'edition_id':E['edition_id'],'title':E['title'],'sources':E['sources'],'rights':{'review_status':E['review_status'],'voice':'Piper LJSpeech medium v1.0.0, public domain training data; model and config hashes verified','music':'Original procedural silent-source mix; no borrowed music','editorial':'Original LootStop commentary; official visual sources are credited','external_assets':[dict(asset_id=i,**m) for i,(_,m,_) in B.items()]},'duration_seconds':round(elapsed,2),'tiktok_creator_rewards_length_only':elapsed>60,'platforms':p,'media_sha256':digest(final)}
(out/'caption.json').write_text(json.dumps(manifest,indent=2));print('Finished',round(elapsed,2),flush=True)
