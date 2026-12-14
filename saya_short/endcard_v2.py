import math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H,FPS=1080,1920,30
DUR=float(sys.argv[3]) if len(sys.argv)>3 else 6.0
SERIF="/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
SANS="/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
if not os.path.exists(SANS): SANS="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
def F(p,s): return ImageFont.truetype(p,s,index=0)  # index0 = JP
bgsrc=sys.argv[1] if len(sys.argv)>1 else None
out=sys.argv[2] if len(sys.argv)>2 else "endcard_preview.mp4"
# background: given still (blurred) or rainy-night placeholder
if bgsrc:
    b=Image.open(bgsrc).convert("RGB"); r=max(W/b.width,H/b.height)
    b=b.resize((int(b.width*r)+1,int(b.height*r)+1)).crop((0,0,W,H)).filter(ImageFilter.GaussianBlur(28))
else:
    b=Image.new("RGB",(W,H)); d=ImageDraw.Draw(b)
    for y in range(H):
        t=y/H; d.line([(0,y),(W,y)],fill=(int(10+8*t),int(16+10*t),int(32+14*t)))
dark=Image.new("RGB",(W,H),(0,0,0)); BG=Image.blend(b,dark,0.55)
YEL=(255,214,0)
# Shorts UI: related-video link sits bottom-left (~y1560-1640); right column x>900 has buttons
AX,ATIP=300,1500
def ease(t): return 1-(1-min(max(t,0),1))**3
def frame(t):
    im=BG.copy(); d=ImageDraw.Draw(im,"RGBA")
    # 1) 封筒の中身は―― (fade 0-0.6)
    a=int(255*ease(t/0.6))
    f1=F(SERIF,92); s="封筒の中身は――"
    w=d.textlength(s,font=f1); d.text(((W-w)/2,520),s,font=f1,fill=(255,255,255,a))
    # 2) 続きは本編で (0.8-)
    a2=int(255*ease((t-0.8)/0.5))
    f2=F(SERIF,120); s2="続きは本編で"
    w=d.textlength(s2,font=f2); d.text(((W-w)/2,700),s2,font=f2,fill=(255,255,255,a2),stroke_width=3,stroke_fill=(0,0,0,a2))
    if t<1.5: return im
    # 3) 本編はこちら + arrow (pop in at 1.5, then blink/bounce)
    tt=t-1.5; sc=min(1,0.6+0.4*ease(tt/0.25))
    # label pill
    f3=F(SANS,int(76*sc)); s3="本編は下のリンクから"
    w=d.textlength(s3,font=f3); x0=max(40,AX-w/2+180); y0=1120
    d.rounded_rectangle([x0-34,y0-18,x0+w+34,y0+int(76*sc)+34],radius=28,fill=(200,20,30,235))
    d.text((x0,y0),s3,font=f3,fill=(255,255,255,255))
    # arrow: blink (on 0.4s / dim 0.2s) + bounce
    ph=(tt%0.6)/0.6; on= ph<0.67
    bob=int(22*math.sin(tt*2*math.pi/0.6))
    col=YEL+((255,) if on else (70,))
    for k,yy in enumerate([1270,1370]):  # double chevron
        y=yy+bob; c=YEL+((255 if on else 70) if k==1 else (200 if on else 50),)
        pts=[(AX-110,y),(AX,y+95),(AX+110,y),(AX+110,y+38),(AX,y+133),(AX-110,y+38)]
        d.polygon(pts,fill=c,outline=(0,0,0,c[3]))
    return im
FD=out+"_frames"; os.makedirs(FD,exist_ok=True)
n=int(DUR*FPS)
for i in range(n): frame(i/FPS).save(f"{FD}/{i:04d}.png")
subprocess.run(["ffmpeg","-y","-loglevel","error","-framerate",str(FPS),"-i",FD+"/%04d.png",
 "-c:v","libx264","-pix_fmt","yuv420p","-crf","20",out],check=True)
