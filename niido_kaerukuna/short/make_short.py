import subprocess, os
from PIL import Image, ImageDraw, ImageFont
LONG="../二度と帰ってくるな_タイトル入り_BGM_-14LUFS.mp4"
SER="/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc"
SAN="/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
W,H=1080,1920
WHITE=(255,255,255); MOM=(255,226,120); SAYA=(255,190,200)
# (start,end, [(rel_start, rel_end or None, lines, color)])
SEG=[
 (131.8,135.6,[(0,None,["「もう二度と、","帰ってくるな。」"],MOM)]),
 (4.8,10.6,[(0,None,["7年前、俺は800万の","借金を残して、","田舎から逃げた。"],WHITE)]),
 (186.9,193.5,[(0,None,["おばちゃん、家売って","畑も清掃も内職もして","7年働いたんよ。"],SAYA)]),
 (209.3,213.8,[(0,None,["……おばちゃん、死んだよ。","4日前。"],SAYA)]),
 (259.3,264.0,[(0,None,["封筒の底に、古い大学ノートが","一冊入っていた。"],WHITE)]),
 (285.0,304.4,[(0,4.3,["今日、誠がお金を","持って帰ってきた。"],MOM),
               (4.3,9.5,["親戚に見つかったら","誠がひどい目に遭う。"],MOM),
               (9.5,15.6,["あの子は弱い子じゃけん","私が鬼になるしかなかった。"],MOM),
               (15.6,None,["玄関の戸を閉めて","ずっと、泣いた。"],MOM)]),
 (310.9,314.3,[(0,None,["最後のページは","ひどく震えた字だった。"],WHITE)]),
]
END=4.0
os.makedirs("tmp",exist_ok=True)
def sub_png(path,lines,color,size=60):
    im=Image.new("RGBA",(W,520),(0,0,0,0));d=ImageDraw.Draw(im)
    f=ImageFont.truetype(SAN,size)
    for i,t in enumerate(lines):
        d.text((490,40+i*(size+30)),t,font=f,fill=color,stroke_width=7,stroke_fill=(0,0,0),anchor="ma")
    im.save(path)
# title
im=Image.new("RGBA",(W,400),(0,0,0,0));d=ImageDraw.Draw(im)
d.text((W//2,150),"「二度と帰ってくるな」",font=ImageFont.truetype(SER,94),fill=WHITE,stroke_width=8,stroke_fill=(0,0,0),anchor="mm")
im.save("tmp/title.png")
# end card text
sub_png("tmp/end.png",["最後の一行は、","本編で。"],MOM,92)
# 1) cut segments (16:9) with tiny audio fades
parts=[];subs=[];t0=0
for i,(a,b,ss) in enumerate(SEG):
    d=b-a; p=f"tmp/s{i}.mkv"
    subprocess.run(["ffmpeg","-v","error","-y","-ss",str(a),"-t",f"{d:.3f}","-i",LONG,
      "-af",f"afade=t=in:d=0.08,afade=t=out:st={d-0.12:.3f}:d=0.12","-c:v","libx264","-crf","17","-preset","fast","-r","24","-c:a","pcm_s16le","-ar","48000",p],check=True)
    parts.append(p)
    for j,(rs,re,lines,col) in enumerate(ss):
        png=f"tmp/sub{i}_{j}.png"; sub_png(png,lines,col)
        subs.append((png,t0+rs,t0+(re if re is not None else d)))
    t0+=d
# end card clip: smiling mother still + letter bgm
subprocess.run(["ffmpeg","-v","error","-y","-loop","1","-t",str(END),"-i","../panels/img/37b_7.3s.jpg","-ss","20","-t",str(END),"-i","../bgm/letter.mp3",
  "-filter_complex",f"[0:v]scale=1920:1080,zoompan=z='1+0.0008*on':d=1:s=1920x1080:fps=24,fade=t=in:d=0.6[v];[1:a]volume=0.35,afade=t=in:d=0.5,afade=t=out:st={END-1}:d=1,aresample=48000[a]",
  "-map","[v]","-map","[a]","-c:v","libx264","-crf","17","-preset","fast","-pix_fmt","yuv420p","-c:a","pcm_s16le","-ac","2","tmp/end.mkv"],check=True)
parts.append("tmp/end.mkv"); endt=t0
open("tmp/cat.txt","w").write("".join(f"file '{os.path.basename(p)}'\n" for p in parts))
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i","tmp/cat.txt","-c","copy","tmp/src.mkv"],check=True)
# 2) vertical compose
inputs=["-i","tmp/src.mkv","-i","tmp/title.png","-i","tmp/end.png"]+sum([["-i",s[0]] for s in subs],[])
fc="[0:v]crop=1440:880:240:0,split[c1][c2];[c1]scale=1080:660[fg];[c2]scale=-2:1920,crop=1080:1920,boxblur=30:2,eq=brightness=-0.25[bg];[bg][fg]overlay=0:420[v0];[v0][1:v]overlay=0:120[v1];"
last="v1"
for k,(png,a,b) in enumerate(subs):
    fc+=f"[{last}][{k+3}:v]overlay=0:1110:enable='between(t,{a:.2f},{b:.2f})'[w{k}];"; last=f"w{k}"
fc+=f"[{last}][2:v]overlay=0:1110:enable='gte(t,{endt+0.3:.2f})'[vout];[0:a]loudnorm=I=-14:TP=-1.5[aout]"
subprocess.run(["ffmpeg","-v","error","-y"]+inputs+["-filter_complex",fc,"-map","[vout]","-map","[aout]",
  "-c:v","libx264","-crf","19","-preset","medium","-pix_fmt","yuv420p","-r","24","-c:a","aac","-b:a","192k","-ar","48000","-movflags","+faststart","二度と帰ってくるな_ショート.mp4"],check=True)
print("total",endt+END)
