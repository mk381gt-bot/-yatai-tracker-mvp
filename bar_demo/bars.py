from PIL import Image, ImageDraw, ImageFont
W,H,FPS=1920,1080,30
S=2  # supersample
F="/usr/share/fonts/truetype/ipafont-gothic/ipag.ttf"
def font(px): return ImageFont.truetype(F, px*S)
BG=(25,25,25); BAR=(0x33,0x8c,0xed); TXT=(236,236,236); SUB=(160,160,160); GRID=(56,56,56)
data=[("富士山",3776),("御嶽山",3067),("白山",2702),("大山",1729),("高尾山",599)]
vmax=4000
L,R,T,B=260,1760,250,900   # plot area
n=len(data); slot=(R-L)/n; bw=slot*0.5
def ease(t): t=max(0,min(1,t)); return 1-(1-t)**3
total=int(FPS*6.5)
for f in range(total):
    t=f/FPS
    im=Image.new("RGB",(W*S,H*S),BG); d=ImageDraw.Draw(im)
    a=ease(t/0.6)
    d.text((L*S,90*S),"日本の主な山の高さ",font=font(64),fill=tuple(int(BG[i]+(TXT[i]-BG[i])*a) for i in range(3)))
    d.text((L*S,170*S),"標高（m）",font=font(32),fill=tuple(int(BG[i]+(SUB[i]-BG[i])*a) for i in range(3)))
    for v in range(0,vmax+1,1000):
        y=B-(B-T)*v/vmax
        d.line([(L*S,y*S),(R*S,y*S)],fill=GRID if v else (110,110,110),width=2*S)
        d.text(((L-24)*S,y*S),f"{v:,}",font=font(28),fill=SUB,anchor="rm")
    for i,(name,val) in enumerate(data):
        p=ease((t-0.6-i*0.25)/1.4)
        cx=L+slot*(i+0.5); x0=cx-bw/2; x1=cx+bw/2
        h=(B-T)*val/vmax*p
        if h>1:
            r=min(10,h)
            d.rounded_rectangle([x0*S,(B-h)*S,x1*S,B*S],radius=r*S,fill=BAR,corners=(True,True,False,False))
            d.text((cx*S,(B-h-18)*S),f"{int(val*p):,}",font=font(40),fill=TXT,anchor="ms")
        d.text((cx*S,(B+50)*S),name,font=font(36),fill=TXT,anchor="mm")
    d.line([(L*S,B*S),(R*S,B*S)],fill=(110,110,110),width=2*S)
    im.resize((W,H),Image.LANCZOS).save(f"frames/{f:04d}.png")
