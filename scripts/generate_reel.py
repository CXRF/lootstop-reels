import math, argparse, datetime, json, pathlib, subprocess, textwrap
import feedparser
from PIL import Image, ImageDraw, ImageFont

OUT = pathlib.Path("output")
OUT.mkdir(exist_ok=True)
FEEDS = ["https://blog.playstation.com/feed/", "https://news.xbox.com/en-us/feed/", "https://www.nintendolife.com/feeds/latest"]
p = argparse.ArgumentParser()
p.add_argument("--demo", action="store_true")
args = p.parse_args()
import hashlib
history_path=pathlib.Path("state/reel_history.json")
history=json.loads(history_path.read_text()) if history_path.exists() else {}
def story_key(title,url):
    return hashlib.sha256(re.sub(r"\W+","",title.casefold()).encode()).hexdigest()

import re, html
def clean(value):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", value)).split())
if args.demo:
    stories=[("Demo story "+str(i),"LootStop demo","https://lootstop.xyz","This is a sample news briefing for testing the daily recap format.") for i in range(1,4)]
else:
    items=[]
    now=datetime.datetime.now(datetime.timezone.utc)
    for feed_url in FEEDS:
        feed=feedparser.parse(feed_url)
        for e in feed.entries:
            stamp=e.get("published_parsed") or e.get("updated_parsed")
            if not (stamp and e.get("title") and e.get("link")):
                continue
            age=now-datetime.datetime(*stamp[:6],tzinfo=datetime.timezone.utc)
            if not datetime.timedelta(0)<=age<=datetime.timedelta(days=2):
                continue
            title=clean(e.title)
            # Select a short factual excerpt, never invent missing details.
            raw=clean(e.get("summary",""))
            if not raw:
                raw=clean(" ".join(x.get("value","") for x in e.get("content",[])))
            candidates=re.split(r"(?<=[.!?])\s+",raw)
            title_words=set(re.findall(r"\w+",title.lower()))
            ranked=[]
            for sentence in candidates:
                words=sentence.split()
                if not 6<=len(words)<=24:
                    continue
                if re.search(r"read more|click here|subscribe|affiliate|all rights reserved|the post .* appeared",sentence,re.I):
                    continue
                tokens=set(re.findall(r"\w+",sentence.lower()))
                overlap=len(tokens & title_words)/max(1,len(tokens))
                if overlap>0.85:
                    continue
                score=overlap+0.15*bool(re.search(r"\b\d+\b",sentence))
                ranked.append((score,sentence))
            summary=max(ranked,default=(0,""))[1]
            items.append((stamp,title,clean(feed.feed.get("title","Gaming news")),e.link,summary))
    stories=[]
    seen=set()
    for stamp,title,source,url,summary in sorted(items,key=lambda item:(bool(item[4]),item[0]),reverse=True):
        key=re.sub(r"\W+","",title.casefold())
        if story_key(title,url) in history or url in history or key in seen or any(s[2]==url for s in stories):
            continue
        seen.add(key)
        stories.append((title,source,url,summary))
        if len(stories)==3:
            break
    if not stories:
        print("No fresh unpublished news; skipping reel")
        raise SystemExit(0)
font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def card(label, body, footer, name):
    im = Image.new("RGB", (1080,1920), "#101020")
    d = ImageDraw.Draw(im)
    for y in range(0,1920,12):
        shade=int(15+25*y/1920)
        d.rectangle((0,y,1080,y+12),fill=(10,shade,shade+22))
    for x in range(-1920,1080,140):
        d.line((x,0,x+1920,1920),fill="#17334c",width=3)
    d.rounded_rectangle((55,210,1025,1740),radius=48,fill="#101020",outline="#168CFF",width=5)
    d.rectangle((0,0,1080,24), fill="#168CFF")
    d.text((90,260),"LOOTSTOP",font=ImageFont.truetype(font,82),fill="#168CFF")
    d.text((90,430),label,font=ImageFont.truetype(font,48),fill="white")
    # Original editorial gaming illustrations, not actual game screenshots.
    theme=(label+" "+body+" "+footer).lower()
    accent="#168CFF"
    if "xbox" in theme: accent="#64D879"
    elif "nintendo" in theme: accent="#FF5267"
    d.rounded_rectangle((90,505,990,790),radius=28,fill="#080812",outline=accent,width=4)
    if any(k in theme for k in ("trailer","video","showcase")):
        d.rounded_rectangle((365,545,715,745),radius=22,outline=accent,width=8)
        d.polygon([(495,580),(495,710),(610,645)],fill=accent)
    elif any(k in theme for k in ("update","patch","dlc")):
        d.arc((440,545,640,745),25,325,fill=accent,width=15)
        d.polygon([(630,555),(650,620),(585,600)],fill=accent)
    else:
        d.rounded_rectangle((340,555,740,730),radius=70,outline=accent,width=9)
        d.rectangle((405,610,485,635),fill=accent)
        d.rectangle((432,583,457,662),fill=accent)
        for x,y in [(650,600),(690,640),(610,640),(650,680)]:
            d.ellipse((x-12,y-12,x+12,y+12),fill=accent)
    d.text((110,750),"LOOTSTOP  /  ORIGINAL GRAPHIC",font=ImageFont.truetype(font,22),fill="#aabbd0")
    size=64
    while True:
        f=ImageFont.truetype(font,size)
        lines=[]
        line=""
        for word in body.split():
            candidate=(line+" "+word).strip()
            if d.textlength(candidate,font=f)>900 and line:
                lines.append(line); line=word
            else: line=candidate
        lines.append(line)
        if len(lines)*(size+20)<=480 and all(d.textlength(l,font=f)<=900 for l in lines): break
        size-=4
        if size<20: raise ValueError("Headline too long")
    d.multiline_text((90,810),"\n".join(lines),font=f,fill="white",spacing=20)
    d.text((90,1530),footer[:32],font=ImageFont.truetype(font,36),fill="#168CFF")
    d.text((90,1630),"lootstop.xyz",font=ImageFont.truetype(font,44),fill="white")
    im.save(OUT/name)

import re, html, wave
segments=[("DAILY GAMING RECAP",f"Welcome to LootStop. Here are {len(stories)} recent gaming stories, with details from the original sources.","Gaming news")]
for i,(title,source,url,summary) in enumerate(stories,1):
    segments.append((f"NEWS {i:02d}",title,source))
    if summary:
        segments.append(("SOURCE EXCERPT",summary,source))
    else:
        segments.append(("FULL STORY",f"Read the full report from {source} for more details.",source))
segments.append(("STAY IN THE GAME","Follow LootStop for more gaming news. Check the caption for links to the original reports.","lootstop.xyz"))
clips=[]
for i,(label,body,footer) in enumerate(segments):
    card(label,body,footer,f"scene{i}.png")
    wav=OUT/f"voice{i}.wav"
    subprocess.run(["python","-m","piper","--model","voices/en_US-lessac-medium.onnx","--output_file",str(wav)],input=body,text=True,check=True)
    with wave.open(str(wav)) as a:
        duration=max(4,a.getnframes()/a.getframerate()+1)
    clip=OUT/f"scene{i}.mp4"
    frames=math.ceil(duration*30)
    vf=f"scale=1440:2560,zoompan=z='1.02+0.06*on/{frames}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s=1080x1920:fps=30,fade=t=in:d=0.3,fade=t=out:st={duration-0.3}:d=0.3"
    # Phrase captions timed proportionally to the actual narration duration.
    # This is estimated timing, not speech recognition or word alignment.
    words=body.split()
    phrases=[" ".join(words[j:j+5]) for j in range(0,len(words),5)]
    speech_duration=duration-1
    with wave.open(str(wav)) as audio:
        speech_duration=audio.getnframes()/audio.getframerate()
    weights=[max(1,len(s)) for s in phrases]
    total=sum(weights)
    def ass_time(t):
        cs=round(t*100)
        return f"{cs//360000}:{cs//6000%60:02d}:{cs//100%60:02d}.{cs%100:02d}"
    ass=OUT/f"subtitle{i}.ass"
    header="""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,48,&H00FFFFFF,&H0000FFFF,&H00101020,&H00101020,-1,0,0,0,100,100,0,0,3,10,0,2,110,180,510,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    elapsed=0
    events=[]
    for phrase,weight in zip(phrases,weights):
        end=elapsed+speech_duration*weight/total
        safe=phrase.replace(chr(92)," ").replace("{","(").replace("}",")")
        events.append(f"Dialogue: 0,{ass_time(elapsed)},{ass_time(end)},Default,,0,0,0,,{safe}")
        elapsed=end
    ass.write_text(header+"\n".join(events)+"\n",encoding="utf-8")
    vf+=f",subtitles={ass.as_posix()}"
    subprocess.run(["ffmpeg","-y","-i",str(OUT/f"scene{i}.png"),"-i",str(wav),"-vf",vf,"-af","apad","-t",str(duration),"-c:v","libx264","-preset","fast","-pix_fmt","yuv420p","-c:a","aac","-ar","48000","-ac","2",str(clip)],check=True)
    clips.append(clip.name)
(OUT/"concat.txt").write_text("".join(f"file '{c}'\n" for c in clips))
subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(OUT/"concat.txt"),"-c","copy","-movflags","+faststart",str(OUT/"reel.mp4")],check=True)
caption="Daily Gaming Recap\n\n"+"\n\n".join(f"{title}\nSource: {source}\n{url}" for title,source,url,summary in stories)+"\n\n#LootStop #GamingNews"
# Original synthesized instrumental bed; no third-party audio samples.
import array
rate=24000
beat=60/112
length=sum(float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(OUT/c)],text=True)) for c in clips)
samples=array.array("h")
notes=[110,130.8128,164.8138,146.8324]
for n in range(int(rate*length)):
    t=n/rate
    phase=t%beat
    root=notes[int(t/(beat*4))%len(notes)]
    bass=math.sin(2*math.pi*root*t)*math.exp(-phase*5)
    arp=math.sin(2*math.pi*root*[2,3,4,3][int(t/(beat/2))%4]*t)*math.exp(-(t%(beat/2))*10)
    kick=math.sin(2*math.pi*(48*phase+2*(1-math.exp(-phase*35))))*math.exp(-phase*24)
    fade=max(0,min(1,t/0.5,(length-t)/0.7))
    samples.append(int(32767*fade*(0.12*bass+0.07*arp+0.12*kick)))
with wave.open(str(OUT/"music.wav"),"wb") as music:
    music.setnchannels(1)
    music.setsampwidth(2)
    music.setframerate(rate)
    music.writeframes(samples.tobytes())
subprocess.run(["ffmpeg","-y","-i",str(OUT/"reel.mp4"),"-i",str(OUT/"music.wav"),"-filter_complex","[1:a]volume=0.30[bed];[0:a][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]","-map","0:v","-map","[a]","-c:v","copy","-c:a","aac","-b:a","160k","-movflags","+faststart",str(OUT/"mixed.mp4")],check=True)
(OUT/"mixed.mp4").replace(OUT/"reel.mp4")
(OUT/"caption.json").write_text(json.dumps({"stories":[{"title":t,"source":s,"url":u,"excerpt":x} for t,s,u,x in stories],"caption":caption},indent=2))

if not args.demo:
    today=datetime.datetime.now(datetime.timezone.utc).date()
    history={k:v for k,v in history.items() if (today-datetime.date.fromisoformat(v)).days<=30}
    for title,source,url,summary in stories:
        history[story_key(title,url)]=today.isoformat()
        history[url]=today.isoformat()
    (OUT/"reel_history.json").write_text(json.dumps(history,indent=2))
