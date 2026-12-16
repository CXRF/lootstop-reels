import argparse, datetime, json, pathlib, subprocess, textwrap
import feedparser
from PIL import Image, ImageDraw, ImageFont

OUT = pathlib.Path("output")
OUT.mkdir(exist_ok=True)
FEEDS = ["https://blog.playstation.com/feed/", "https://news.xbox.com/en-us/feed/", "https://www.nintendolife.com/feeds/latest"]
p = argparse.ArgumentParser()
p.add_argument("--demo", action="store_true")
args = p.parse_args()
if args.demo:
    title, source, url = "Gaming news starts here", "LootStop demo", "https://lootstop.xyz"
else:
    items = []
    for url in FEEDS:
        feed = feedparser.parse(url)
        for e in feed.entries:
            stamp = e.get("published_parsed") or e.get("updated_parsed")
            if stamp and e.get("title") and e.get("link"):
                items.append((stamp, e.title, feed.feed.get("title", "Gaming news"), e.link))
    if not items:
        raise SystemExit("No dated RSS news found")
    stamp, title, source, url = max(items)
    if datetime.datetime.now(datetime.timezone.utc) - datetime.datetime(*stamp[:6], tzinfo=datetime.timezone.utc) > datetime.timedelta(days=2):
        raise SystemExit("No fresh news")
font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def card(label, body, footer, name):
    im = Image.new("RGB", (1080,1920), "#101020")
    d = ImageDraw.Draw(im)
    d.rectangle((0,0,1080,24), fill="#168CFF")
    d.text((90,260),"LOOTSTOP",font=ImageFont.truetype(font,82),fill="#168CFF")
    d.text((90,430),label,font=ImageFont.truetype(font,48),fill="white")
    size=72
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
        if len(lines)*(size+20)<=850 and all(d.textlength(l,font=f)<=900 for l in lines): break
        size-=4
        if size<20: raise ValueError("Headline too long")
    d.multiline_text((90,620),"\n".join(lines),font=f,fill="white",spacing=20)
    d.text((90,1530),footer[:32],font=ImageFont.truetype(font,36),fill="#168CFF")
    d.text((90,1630),"lootstop.xyz",font=ImageFont.truetype(font,44),fill="white")
    im.save(OUT/name)
card("GAMING NEWS",title,source,"headline.png")
card("STAY IN THE GAME","Follow LootStop for gaming updates.", "Gaming news & releases","end.png")
subprocess.run(["ffmpeg","-y","-loop","1","-i",str(OUT/"headline.png"),"-loop","1","-i",str(OUT/"end.png"),"-f","lavfi","-i","anullsrc=r=48000:cl=stereo","-filter_complex","[0:v]trim=duration=12,setpts=PTS-STARTPTS,fps=30[v0];[1:v]trim=duration=4,setpts=PTS-STARTPTS,fps=30[v1];[v0][v1]concat=n=2:v=1:a=0[v]","-map","[v]","-map","2:a","-t","16","-c:v","libx264","-preset","fast","-pix_fmt","yuv420p","-c:a","aac","-movflags","+faststart",str(OUT/"reel.mp4")],check=True)
(OUT/"caption.json").write_text(json.dumps({"title":title,"source":source,"url":url,"caption":f"{title}\n\nSource: {source}\n{url}\n\n#LootStop #GamingNews"},indent=2))
