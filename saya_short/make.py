import subprocess, os, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
K="/tmp/claude-0/s/999560369570/scratchpad/kaeru"; C=K+"/cuts"; B=K+"/build"; VO="/home/user/-yatai-tracker-mvp/saya_short/vo"
OUT="/home/user/-yatai-tracker-mvp/saya_short"
W,H,FPS=1080,1920,30
SERIF="/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"; SANS="/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
def F(p,s): return ImageFont.truetype(p,s,index=0)
def run(a): subprocess.run(a,check=True)
VY=580; VH=760
# ---- segments: (cut, start, end, clip_offset)
segs=[("05",0.0,2.6,0.5),("09",2.6,9.0,0),("10",9.0,15.5,0),("19b",15.5,24.9,0),("26",24.9,31.3,0),
      ("21",31.3,34.7,0),("22",34.7,35.9,1.0),("23b",35.9,37.6,0),("24a",37.6,40.4,0),("23b",40.4,44.6,2.0),("27",44.6,52.4,0)]
END=52.4; ECD=5.5; TOTAL=END+ECD
os.makedirs(B+"/seg",exist_ok=True)
def dur(f): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f]))
parts=[]
for i,(c,s,e,off) in enumerate(segs):
    d=e-s; src=f"{C}/{c}.mp4"; L=dur(src)-off
    k=max(1.0,d/L)  # slow down if clip too short
    o=f"{B}/seg/{i:02d}.mp4"
    vf=(f"[0:v]trim=start={off},setpts=(PTS-STARTPTS)*{k:.4f},fps={FPS},split[a][b];"
        f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:2,eq=brightness=-0.18:saturation=0.8[bg];"
        f"[b]scale=-2:{VH},crop={W}:{VH}[fg];[bg][fg]overlay=0:{VY},trim=duration={d:.3f},setsar=1[v]")
    run(["ffmpeg","-y","-loglevel","error","-i",src,"-filter_complex",vf,"-map","[v]","-an","-c:v","libx264","-preset","veryfast","-crf","16","-pix_fmt","yuv420p",o])
    parts.append(o)
# ---- end card (bg = blurred last frame of 27)
run(["ffmpeg","-y","-loglevel","error","-sseof","-0.3","-i",f"{C}/27.mp4","-frames:v","1",f"{B}/ec_bg.png"])
run(["python3",K+"/endcard_v2.py",f"{B}/ec_bg.png",f"{B}/seg/99_end.mp4",str(ECD)])
parts.append(f"{B}/seg/99_end.mp4")
with open(f"{B}/list.txt","w") as fh:
    for p in parts: fh.write(f"file '{p}'\n")
run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i",f"{B}/list.txt","-c","copy",f"{B}/base.mp4"])
# ---- text overlays
os.makedirs(B+"/ov",exist_ok=True)
WHITE=(255,255,255); YEL=(255,226,140); CYAN=(170,215,255)
def textimg(lines,font,fill,stroke=6,name="x",y=None,pill=None):
    im=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    lh=int(font.size*1.32); y0=y
    for j,ln in enumerate(lines):
        w=d.textlength(ln,font=font); x=(W-w)/2
        d.text((x,y0+j*lh),ln,font=font,fill=fill,stroke_width=stroke,stroke_fill=(0,0,0))
    p=f"{B}/ov/{name}.png"; im.save(p); return p
ov=[]  # (png,start,end)
# title (persistent until END)
t=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(t)
f1=F(SERIF,104); s="二度と帰ってくるな"; w=d.textlength(s,font=f1)
d.text(((W-w)/2,330),s,font=f1,fill=WHITE,stroke_width=5,stroke_fill=(0,0,0))
f2=F(SANS,44); s2="沙耶の視点"; w2=d.textlength(s2,font=f2)
d.rounded_rectangle([(W-w2)/2-30,236,(W+w2)/2+30,236+70],radius=35,fill=(200,20,30,240))
d.text(((W-w2)/2,244),s2,font=f2,fill=WHITE)
t.save(B+"/ov/title.png"); ov.append((B+"/ov/title.png",0,END))
SUBY=1385; fs=F(SANS,58); fsi=F(SANS,56)
subs=[ # (lines, start, end, kind)
 (["7年前、借金残して逃げた人。"],2.55,6.2,"in"),
 (["……うちの顔なんか、","覚えとらんじゃろ。"],6.2,9.0,"in"),
 (["東京駅まで、お願いします。"],9.0,11.7,"sa"),
 (["でも、急がなくていいです。","遠回りしてください。"],11.7,15.5,"sa"),
 (["母親がひとり、いますけど。"],15.6,18.9,"ma"),
 (["……もう、縁を切られました。"],18.9,21.9,"ma"),
 (["向こうも、","縁を切りたかったんでしょう。"],22.0,24.9,"ma"),
 (["……違う。"],25.2,27.0,"in"),
 (["おばちゃんは7年、あんたの借金を","返し続けたんよ。"],27.0,31.3,"in"),
 (["……止めてください。"],31.3,32.9,"sa"),
 (["向こうも縁を切りたかった？"],36.0,38.0,"sa"),
 (["ふざけんといてよ。"],38.0,40.4,"sa"),
 (["……おばちゃん、死んだよ。","4日前。"],40.6,44.6,"sa"),
 (["殴りに来た。一生許さん。"],44.85,48.6,"in"),
 (["……でも、これだけは","渡さんといけん。"],49.4,52.4,"in"),
]
for j,(ls,s,e,k) in enumerate(subs):
    if k=="in": ls=["（"+ls[0]]+ls[1:]; ls[-1]=ls[-1]+"）"; col=YEL; f=fsi
    elif k=="ma": col=CYAN; f=fs
    else: col=WHITE; f=fs
    ov.append((textimg(ls,f,col,name=f"s{j:02d}",y=SUBY),s,e))
# speaker tags near subtitle
# big words
big=F(SERIF,150)
ov.append((textimg(["見つけた。"],big,WHITE,stroke=8,name="big1",y=860),0.25,2.6))
ov.append((textimg(["今すぐ、","止めて。"],F(SERIF,140),(255,90,90),stroke=8,name="big2",y=760),33.1,35.9))
# legend once (inner voice label) at 2.55-6.2
lg=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(lg); fl=F(SANS,34)
d.text((60,1320),"沙耶の心の声",font=fl,fill=YEL,stroke_width=4,stroke_fill=(0,0,0)); lg.save(B+"/ov/lg1.png"); ov.append((B+"/ov/lg1.png",2.55,9.0))
lg=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(lg)
d.text((60,1320),"誠",font=fl,fill=CYAN,stroke_width=4,stroke_fill=(0,0,0)); lg.save(B+"/ov/lg2.png"); ov.append((B+"/ov/lg2.png",15.6,24.9))
# ---- compose overlays
inputs=["-i",f"{B}/base.mp4"]; fc=""; last="[0:v]"
for n,(p,s,e) in enumerate(ov):
    inputs+=["-loop","1","-t",f"{TOTAL}","-i",p]
    fade=0.18
    fc+=f"[{n+1}:v]format=rgba,fade=t=in:st={s}:d={fade}:alpha=1,fade=t=out:st={max(s,e-fade)}:d={fade}:alpha=1[o{n}];"
    fc+=f"{last}[o{n}]overlay=0:0:enable='between(t,{s},{e})'[v{n}];"; last=f"[v{n}]"
fc+=f"{last}fade=t=in:st=0:d=0.4[vout]"
# ---- audio
A=[("line_mitsuketa.mp3",0.25,0.25,None),("saya_vo1.mp3",0.35,2.5,None),("line_tokyo.mp3",0.2,9.0,None),
   ("line_makoto_en.mp3",0.0,15.6,None),("saya_vo3.mp3",0.5,25.1,None),("line_tomete.mp3",0.3,31.3,None),
   ("line_fuzaken_honpen.mp3",0.2,36.0,3.85),("line_fuzaken_honpen.mp3",6.0,40.6,9.4),("saya_vo4.mp3",0.35,44.8,None)]
ai=len(ov)+1; afc=""; labs=[]
for j,(f,trim,at,endt) in enumerate(A):
    inputs+=["-i",f"{VO}/{f}"]
    tr=f"atrim=start={trim}"+(f":end={endt}" if endt else "")
    afc+=f"[{ai+j}:a]{tr},asetpts=PTS-STARTPTS,aresample=48000,adelay={int(at*1000)}|{int(at*1000)},volume=1.0[a{j}];"; labs.append(f"[a{j}]")
# ambience: rain (filtered noise) + low drone
amb=len(ov)+1+len(A)
inputs+=["-f","lavfi","-t",f"{TOTAL}","-i","anoisesrc=color=pink:amplitude=0.5:sample_rate=48000",
         "-f","lavfi","-t",f"{TOTAL}","-i","sine=frequency=55:sample_rate=48000",
         "-f","lavfi","-t",f"{TOTAL}","-i","sine=frequency=82.4:sample_rate=48000"]
afc+=f"[{amb}:a]highpass=f=900,lowpass=f=6000,volume=0.05,aformat=channel_layouts=stereo[rain];"
afc+=f"[{amb+1}:a][{amb+2}:a]amix=inputs=2,volume=0.12,tremolo=f=0.15:d=0.5,aformat=channel_layouts=stereo[drone];"
afc+="".join(labs)+f"amix=inputs={len(labs)}:normalize=0,aformat=channel_layouts=stereo[vo];"
afc+=f"[rain][drone]amix=inputs=2:normalize=0,afade=t=in:d=1,afade=t=out:st={TOTAL-1.5}:d=1.5[bed];"
afc+=f"[vo]asplit[vo1][vo2];[bed][vo2]sidechaincompress=threshold=0.03:ratio=6:release=400[bedd];"
afc+=f"[vo1][bedd]amix=inputs=2:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=11[aout]"
full=fc+";"+afc
open(B+"/fc.txt","w").write(full)
run(["ffmpeg","-y","-loglevel","error",*inputs,"-filter_complex_script",B+"/fc.txt","-map","[vout]","-map","[aout]",
     "-t",f"{TOTAL}","-c:v","libx264","-preset","medium","-crf","20","-pix_fmt","yuv420p","-r",str(FPS),
     "-c:a","aac","-b:a","192k","-movflags","+faststart",OUT+"/沙耶視点ショート.mp4"])
print("done",TOTAL)
