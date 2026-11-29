"""spec.json（場面表）から動画を組み立てる。
使い方: python3 build_video.py spec.json

spec.json の例:
{
  "narration": "/path/narration.mp3",
  "narration_offset": 1.0,          # ナレーション開始を動画の何秒目にするか
  "end": 133.0,                      # 動画全体の長さ（ナレーション終了＋数秒の余韻）
  "graphics_dir": "build/g/",
  "workdir": "build/",
  "output": "build/final.mp4",
  "ambient": true,                   # 風の音＋低音の環境音を薄く敷く（BGMが無いとき）
  "clips": {"opening": "/path/a.mp4", "village": "/path/b.mp4"},
  "segments": [
    {"start": -1.0, "video": "opening", "ss": 0, "overlays": [["o01", 0.0]]},
    {"start": 10.9, "image": "g03a", "overlays": [["g03b", 15.6], ["g03c", 19.4]]},
    {"start": 56.1, "video": "village", "ss": 0, "dur": 3.0, "stretch": 2.0, "grade": "warm"},
    {"start": 109.1, "video": "giant", "crop": "650:366:43:34", "nofade": true}
  ]
}
時刻はすべて「ナレーション上の秒」。動画上の秒 = ナレーション秒 + narration_offset。
各場面は次の場面の start まで続く。最初の場面は -narration_offset から始めると冒頭に余白ができる。

場面のオプション:
  video / image   どちらか。video は clips のキー、image は graphics_dir 内の PNG 名（拡張子なし）
  ss, dur         動画の使う範囲（秒）。dur 省略で最後まで
  stretch         スロー倍率。省略時は場面の長さに足りなければ自動で引き伸ばす
  reverse         逆再生（カメラが寄る映像を「引き」にしたいとき）
  crop            ffmpeg の crop=w:h:x:y（黒帯の除去など。cropdetect で調べる）
  grade           "warm" で橙寄りに色補正（青い素材を他と揃える）
  dark            0〜1。背景として暗くする強さ（文字を載せる場面用）
  overlays        [[PNG名, 表示開始(ナレーション秒)], ...] 0.5秒でフェードイン。累積型の図表は差分ではなく完成形を重ねる
  nofade / nofadein  素早い切り替え用にフェードを無くす
"""
import json, subprocess, sys, os
spec=json.load(open(sys.argv[1]))
OFF=spec.get("narration_offset",1.0); END=spec["end"]
G=spec["graphics_dir"]; WD=spec.get("workdir","build/"); os.makedirs(WD,exist_ok=True)
S=spec["segments"]; segs=[]
for i,sg in enumerate(S):
    st=sg["start"]; en=S[i+1]["start"] if i+1<len(S) else END-OFF; d=en-st
    out=os.path.join(WD,f"seg{i:02d}.mp4"); inputs=[]; fc=[]
    if "image" in sg:
        inputs+=["-loop","1","-t",f"{d:.3f}","-i",os.path.join(G,sg["image"]+".png")]
        fc.append("[0:v]scale=1920:1080,format=yuv420p,fps=30[b0]")
    else:
        ss=sg.get("ss",0); dur=sg.get("dur")
        inputs+=["-i",spec["clips"][sg["video"]]]
        probe=float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",spec["clips"][sg["video"]]],capture_output=True,text=True).stdout.strip() or 10)
        avail=dur or (probe-ss)
        f=f"[0:v]trim=start={ss}"+(f":duration={dur}" if dur else "")+",setpts=PTS-STARTPTS"
        if sg.get("reverse"): f+=",reverse"
        k=sg.get("stretch") or max(1.0,d/avail)
        if k>1.0001: f+=f",setpts={k:.4f}*PTS"
        if sg.get("crop"): f+=f",crop={sg['crop']}"
        f+=",scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,unsharp=5:5:0.6"
        if sg.get("grade")=="warm": f+=",colorbalance=rs=0.06:bs=-0.06:rm=0.05:bm=-0.05,eq=brightness=-0.03:saturation=0.9"
        if sg.get("dark"): f+=f",eq=brightness=-{sg['dark']*0.3:.3f}:contrast=0.9"
        f+=f",fps=30,tpad=stop_mode=clone:stop_duration={d+1},trim=duration={d:.3f},format=yuv420p[b0]"
        fc.append(f)
    last="b0"
    for j,(png,t0) in enumerate(sg.get("overlays",[])):
        rel=max(0,t0-st)
        inputs+=["-loop","1","-t",f"{d:.3f}","-i",os.path.join(G,png+".png")]
        fc.append(f"[{j+1}:v]format=rgba,fade=in:st={rel:.3f}:d=0.5:alpha=1[o{j}]")
        fc.append(f"[{last}][o{j}]overlay=0:0:format=auto[b{j+1}]"); last=f"b{j+1}"
    fi=0 if (sg.get("nofade") or sg.get("nofadein")) else 0.35
    fo=0 if sg.get("nofade") else 0.35
    if i==0: fi=1.0
    if i==len(S)-1: fo=2.5
    parts=[]
    if fi: parts.append(f"fade=in:st=0:d={fi}")
    if fo: parts.append(f"fade=out:st={d-fo:.3f}:d={fo}")
    fc.append(f"[{last}]"+(",".join(parts) or "null")+",format=yuv420p[out]")
    subprocess.run(["ffmpeg","-v","error","-y",*inputs,"-filter_complex",";".join(fc),"-map","[out]","-t",f"{d:.3f}",
                    "-c:v","libx264","-preset","medium","-crf","18","-r","30",out],check=True)
    segs.append(os.path.abspath(out)); print(f"seg{i:02d} {d:6.2f}s ok",flush=True)
lst=os.path.join(WD,"list.txt"); open(lst,"w").write("".join(f"file '{s}'\n" for s in segs))
noa=os.path.join(WD,"video_noaudio.mp4")
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",lst,"-c","copy",noa],check=True)
ms=int(OFF*1000)
af=f"[0:a]adelay={ms}|{ms},apad,atrim=0:{END}[n];"
if spec.get("ambient",True):
    af+=(f"anoisesrc=c=brown:a=0.5:d={END},lowpass=f=400,highpass=f=40,volume=0.05,afade=in:d=3,afade=out:st={END-4}:d=4[w];"
         f"sine=f=55:d={END},volume=0.03,afade=in:d=4,afade=out:st={END-4}:d=4[s];"
         "[w][s]amix=inputs=2:normalize=0[bed];[n][bed]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]")
else:
    af+="[n]anull[a]"
out=spec["output"]
subprocess.run(["ffmpeg","-v","error","-y","-i",spec["narration"],"-i",noa,"-filter_complex",af,"-map","1:v","-map","[a]",
                "-c:v","copy","-c:a","aac","-b:a","192k","-ar","48000","-t",str(END),"-movflags","+faststart",out],check=True)
# ダウンロードしやすい軽量版（元の高画質版は100MBを超えがちで、アプリから落とせないことがある）
base=out[:-4]
subprocess.run(["ffmpeg","-v","error","-y","-i",out,"-c:v","libx264","-preset","slow","-crf","24","-maxrate","2.5M","-bufsize","5M",
                "-c:a","aac","-b:a","128k","-movflags","+faststart",base+"_1080p_light.mp4"],check=True)
subprocess.run(["ffmpeg","-v","error","-y","-i",out,"-vf","scale=1280:720","-c:v","libx264","-preset","slow","-crf","25","-maxrate","1.2M",
                "-bufsize","2.4M","-c:a","aac","-b:a","96k","-movflags","+faststart",base+"_720p.mp4"],check=True)
for p in (out,base+"_1080p_light.mp4",base+"_720p.mp4"): print(p, f"{os.path.getsize(p)/1e6:.1f}MB")
