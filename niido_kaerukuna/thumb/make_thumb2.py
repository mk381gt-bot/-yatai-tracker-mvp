from PIL import Image, ImageDraw, ImageFont, ImageFilter
SER="/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc"
SAN="/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
src=Image.open("../panels/img/37b_7.3s.jpg").convert("RGB")
W,H=1280,720
def base(x0):
    sc=src.resize((W,H),Image.LANCZOS)
    bg=sc.crop((0,0,120,H)).resize((x0+200,H)).filter(ImageFilter.GaussianBlur(30))
    im=Image.new("RGB",(W,H)); im.paste(bg,(0,0)); 
    lay=Image.new("RGB",(W,H)); lay.paste(sc,(x0,0))
    m=Image.new("L",(W,H),0); dm=ImageDraw.Draw(m)
    dm.rectangle([x0+120,0,W,H],fill=255)
    for i in range(120): dm.line([(x0+i,0),(x0+i,H)],fill=int(255*i/120))
    return Image.composite(lay,im,m)
def shade(im,w,a):
    ov=Image.new("L",(W,H),0);d=ImageDraw.Draw(ov)
    for i in range(w): d.line([(i,0),(i,H)],fill=int(a*(1-i/w)**1.2))
    return Image.composite(Image.new("RGB",(W,H),(12,9,6)),im,ov)
def vtext(d,x,y,s,f):
    for ch in s:
        bb=d.textbbox((0,0),ch,font=f)
        d.text((x-(bb[0]+bb[2])/2,y),ch,font=f,fill=(255,255,255),stroke_width=6,stroke_fill=(0,0,0))
        y+=f.size*1.0
# C vertical
im=shade(base(300),640,225);d=ImageDraw.Draw(im)
f=ImageFont.truetype(SER,90)
vtext(d,410,25,"二度と",f)
vtext(d,285,95,"帰ってくるな",f)
d.text((W-40,560),"そう言った母は、",font=ImageFont.truetype(SAN,44),fill=(255,255,255),stroke_width=5,stroke_fill=(0,0,0),anchor="ra")
d.text((W-40,620),"笑っていた。",font=ImageFont.truetype(SAN,76),fill=(255,235,120),stroke_width=7,stroke_fill=(0,0,0),anchor="ra")
im.save("thumb_C.jpg",quality=92)
# D horizontal
im=shade(base(320),700,230);d=ImageDraw.Draw(im)
f=ImageFont.truetype(SER,112)
for i,t in enumerate(["「二度と","　帰って","　くるな」"]):
    d.text((30,40+i*140),t,font=f,fill=(255,255,255),stroke_width=7,stroke_fill=(0,0,0))
d.text((50,520),"母の、",font=ImageFont.truetype(SAN,56),fill=(255,255,255),stroke_width=6,stroke_fill=(0,0,0))
d.text((50,590),"最後の嘘",font=ImageFont.truetype(SAN,92),fill=(255,50,40),stroke_width=7,stroke_fill=(255,255,255))
im.save("thumb_D.jpg",quality=92)
# title-only versions
im=shade(base(300),640,225);d=ImageDraw.Draw(im)
f=ImageFont.truetype(SER,108)
vtext(d,440,20,"二度と",f)
vtext(d,290,40,"帰ってくるな",f)
im.save("thumb_E.jpg",quality=92)
im=shade(base(320),700,230);d=ImageDraw.Draw(im)
f=ImageFont.truetype(SER,132)
for i,t in enumerate(["「二度と","　帰って","　くるな」"]):
    d.text((24,60+i*200),t,font=f,fill=(255,255,255),stroke_width=8,stroke_fill=(0,0,0))
im.save("thumb_F.jpg",quality=92)
