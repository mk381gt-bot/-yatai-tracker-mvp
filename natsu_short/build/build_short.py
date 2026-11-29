# 縦型ショート「何もしない、がいちばん贅沢」を組み立てる（1080x1920, 40秒）
import subprocess, os
R=os.path.abspath(os.path.join(os.path.dirname(__file__),".."))
V=lambda n: os.path.join(R,"videos",n); A=lambda n: os.path.join(R,"audio",n)
N=lambda n: os.path.join(R,"narration",n); SUB=lambda n: os.path.join(R,"build","subs",n+".png")
WD=os.path.join(R,"build","work"); os.makedirs(WD,exist_ok=True)
X=0.5      # クロスフェードの長さ
END=40.0
FIT="scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,unsharp=5:5:0.5"
CALM="eq=brightness=-0.03:saturation=0.9:contrast=1.03"   # 明るい素材を元画像に寄せる
# (開始秒, 素材, 素材の使い始め, 追加フィルタ)
cuts=[
 (0.0, "cut_base_IMG3257.mp4", 0.0, "scale=1512:2688:flags=lanczos,crop=1080:1920:216:'768*(0.5-0.5*cos(PI*min(t/8.5\\,1)))'"),  # 雲→2人へチルトダウン
 (8.0, "cut01_feet.mp4",      1.0, FIT),
 (11.0,"cut02_phone.mp4",     1.0, FIT+",eq=saturation=0.9"),
 (14.0,"cut03_clouds.mp4",    2.0, FIT+","+CALM),
 (17.0,"cut04_back_wind.mp4", 5.0, FIT+","+CALM),   # 強い風→静まる
 (21.0,"cut05_girls.mp4",     2.0, FIT),
 (26.0,"cut06_town.mp4",      0.0, FIT),
 (30.0,"cut_base_IMG3257.mp4",2.0, FIT),
 (35.0,"cut_base_IMG3257.mp4",5.0, "scale=2160:3840:flags=lanczos,zoompan=z='1+0.5*on/150':x='iw/2-iw/zoom/2':y=0:d=1:s=1080x1920:fps=30"),  # 空へ
]
segs=[]
for i,(st,src,ss,flt) in enumerate(cuts):
    nxt=cuts[i+1][0] if i+1<len(cuts) else END
    d=nxt-st+(X if i+1<len(cuts) else 0)
    out=os.path.join(WD,f"c{i}.mp4")
    if os.path.exists(out) and os.environ.get("REUSE"): segs.append((st,d,out)); continue
    subprocess.run(["ffmpeg","-v","error","-y","-ss",str(ss),"-i",V(src),"-t",f"{d:.3f}","-an",
        "-vf",flt+f",fps=30,tpad=stop_mode=clone:stop_duration=2,trim=duration={d:.3f},format=yuv420p",
        "-c:v","libx264","-crf","16","-preset","medium",out],check=True)
    segs.append((st,d,out)); print("cut",i,f"{d:.2f}s",flush=True)
# 映像：クロスフェードでつなぎ、最後は白へ、字幕を重ねる
inp=[]; fc=[]
for _,_,p in segs: inp+=["-i",p]
last="0:v"
for i in range(1,len(segs)):
    fc.append(f"[{last}][{i}:v]xfade=transition=fade:duration={X}:offset={segs[i][0]:.3f}[x{i}]"); last=f"x{i}"
fc.append(f"[{last}]fade=in:st=0:d=1.0,fade=out:st=37.4:d=1.0:color=white[vbase]"); last="vbase"
subs=[("s1",1.2,5.4),("s2",9.0,17.0),("s3",21.3,25.0),("s4",26.0,33.2),("title",38.2,None)]
k=len(segs)
for j,(nm,a,b) in enumerate(subs):
    inp+=["-loop","1","-t",str(END),"-i",SUB(nm)]
    f=f"[{k+j}:v]format=rgba,fade=in:st={a}:d=0.5:alpha=1"
    if b: f+=f",fade=out:st={b-0.5}:d=0.5:alpha=1"
    fc.append(f+f"[t{j}]"); fc.append(f"[{last}][t{j}]overlay=0:0:format=auto[v{j}]"); last=f"v{j}"
fc.append(f"[{last}]trim=duration={END},format=yuv420p[vout]")
# 音：ナレーション・セリフ・環境音・BGM
ai=len(segs)+len(subs)
aud=[(N("01_A.mp3"),1.0,1.0),(N("02_A.mp3"),9.0,1.0),(N("03_B.mp3"),21.3,1.0),(N("04_A.mp3"),26.0,1.0),
     (A("train.mp3"),1.5,0.22),(A("gust.mp3"),16.8,0.45)]
labels=[]
for j,(p,t,vol) in enumerate(aud):
    inp+=["-i",p]; ms=int(t*1000)
    fc.append(f"[{ai+j}:a]aresample=44100,aformat=channel_layouts=stereo,volume={vol},adelay={ms}|{ms}[a{j}]"); labels.append(f"a{j}")
j=len(aud)
# 風（セリフの直前で静かに抜ける）
inp+=["-stream_loop","1","-i",A("wind.mp3")]
fc.append(f"[{ai+j}:a]aresample=44100,aformat=channel_layouts=stereo,atrim=0:{END},"
          "volume='0.33-0.25*clip((t-19.4)/0.8,0,1)+0.25*clip((t-21.6)/1.0,0,1)':eval=frame,"
          f"afade=in:st=0:d=1.5,afade=out:st=37.5:d=2.5[aw]"); labels.append("aw"); j+=1
inp+=["-stream_loop","1","-i",A("cicadas.mp3")]
fc.append(f"[{ai+j}:a]aresample=44100,aformat=channel_layouts=stereo,atrim=0:{END},volume=0.12,afade=in:st=0:d=2,afade=out:st=36:d=3[ac]"); labels.append("ac"); j+=1
BGM=os.environ.get("BGM",A("bgm.mp3"))   # BGM=none で無し、BGM=ファイルで差し替え
# 声が入っている間は BGM を下げる（動画の秒 = BGMの秒 + 8）
SPEECH=[(9.0,17.0),(21.3,24.6),(26.0,32.4)]
HI=float(os.environ.get("BGMVOL","0.30")); LO=HI*0.55
duck="+".join(f"clip(min((t+8-{a-0.4})/0.4,({b+0.4}-(t+8))/0.4),0,1)" for a,b in SPEECH)
VOLEXPR=f"{HI}-({HI-LO})*min(1,{duck})"
if BGM!="none":
  inp+=["-i",BGM]
  fc.append(f"[{ai+j}:a]aresample=44100,aformat=channel_layouts=stereo,atrim=0:{END-8},volume='{VOLEXPR}':eval=frame,afade=in:st=0:d=2.5,afade=out:st={END-8-3}:d=3,adelay=8000|8000[ab]"); labels.append("ab")
fc.append("".join(f"[{l}]" for l in labels)+f"amix=inputs={len(labels)}:normalize=0:duration=longest,atrim=0:{END},alimiter=limit=0.9[aout]")
out=os.path.join(R,"build",os.environ.get("OUTNAME","natsu_short_final")+".mp4")
subprocess.run(["ffmpeg","-v","error","-y",*inp,"-filter_complex",";".join(fc),"-map","[vout]","-map","[aout]",
    "-c:v","libx264","-crf","18","-preset","medium","-r","30","-c:a","aac","-b:a","192k","-movflags","+faststart","-t",str(END),out],check=True)
light=out.replace(".mp4","_light.mp4")
subprocess.run(["ffmpeg","-v","error","-y","-i",out,"-c:v","libx264","-crf","24","-preset","medium","-c:a","aac","-b:a","128k","-movflags","+faststart",light],check=True)
for p in (out,light): print(p, f"{os.path.getsize(p)/1e6:.1f}MB")
