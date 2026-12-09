import subprocess
from PIL import Image, ImageDraw, ImageFont
LONG="../二度と帰ってくるな_タイトル入り_BGM_-14LUFS.mp4"
SER="/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc"
SAN="/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
W,H=1080,1920; A,B=531.6,590.5; D=B-A
WH=(255,255,255); DJ=(255,226,120); SONG=(190,215,255)
SUBS=[(531.6,545.4,["♪ 主題歌「朝の光まで」"],SONG),
 (545.6,548.0,["さあ、続いては","ラジオネーム"],DJ),
 (548.0,551.6,["「後悔の海の航海士」さんからの","お便りです。"],DJ),
 (551.6,556.0,["15年、会っていなかった母から","電話が来ました。"],WH),
 (556.0,558.8,["あまりの気まずさに","出られなかったのですが"],WH),
 (558.8,561.7,["心配になって","かけ直したところ……"],WH),
 (561.7,564.4,["「元気かい？」と、第一声。"],WH),
 (564.4,567.9,["声を上げて","泣いてしまいました。"],WH),
 (567.9,573.3,["なんだか気まずいですが","明日、久しぶりに","会いに行ってきます。"],WH),
 (573.3,576.7,["……いいじゃないですか！","お母さん、待ってますよ。"],DJ),
 (576.7,578.9,["後悔なんて","みんなしてます。"],DJ),
 (578.9,581.0,["笑顔で、帰りましょう！"],DJ),
 (581.0,583.5,["さて、次のお便り……"],DJ),
 (583.5,B,["♪ 主題歌「朝の光まで」"],SONG)]
def png(path,lines,col,size,fontp=SAN,h=420):
    im=Image.new("RGBA",(W,h),(0,0,0,0));d=ImageDraw.Draw(im);f=ImageFont.truetype(fontp,size)
    for i,t in enumerate(lines):
        d.text((W//2,30+i*(size+30)),t,font=f,fill=col,stroke_width=7,stroke_fill=(0,0,0),anchor="ma")
    im.save(path)
png("tmp/r_title.png",["深夜ラジオに届いた","一通の手紙"],WH,92,SER)
png("tmp/r_end.png",["本編「俺の知らない、母の7年」","関連動画から"],WH,44,SAN,200)
ins=["-ss",str(A),"-t",f"{D:.2f}","-i",LONG,"-i","tmp/r_title.png","-i","tmp/r_end.png"]
fc="[0:v]crop=1020:900:120:50,split[c1][c2];[c1]scale=1080:953[fg];[c2]scale=-2:1920,crop=1080:1920,boxblur=30:2,eq=brightness=-0.3[bg];[bg][fg]overlay=0:400[v0];[v0][1:v]overlay=0:60[v1];"
last="v1"
for k,(a,b,l,c) in enumerate(SUBS):
    p=f"tmp/r_sub{k}.png"; png(p,l,c,62); ins+=["-i",p]
    fc+=f"[{last}][{k+3}:v]overlay=0:1430:enable='between(t,{a-A:.2f},{b-A:.2f})'[w{k}];"; last=f"w{k}"
fc+=f"[{last}][2:v]overlay=0:1730:enable='gte(t,{583.5-A:.2f})',fade=t=in:d=0.5,fade=t=out:st={D-2:.2f}:d=2[vout];"
fc+=f"[0:a]afade=t=in:d=0.6,afade=t=out:st={D-2.5:.2f}:d=2.5,loudnorm=I=-14:TP=-1.5[aout]"
subprocess.run(["ffmpeg","-v","error","-y"]+ins+["-filter_complex",fc,"-map","[vout]","-map","[aout]","-c:v","libx264","-crf","19","-preset","medium","-pix_fmt","yuv420p","-r","24","-c:a","aac","-b:a","192k","-ar","48000","-movflags","+faststart","二度と帰ってくるな_ショート_ラジオ.mp4"],check=True)
