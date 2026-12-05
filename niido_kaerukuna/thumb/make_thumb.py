from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
IMG='../panels/img/'
SANS='/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc'
SERIF='/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc'
W,H=1280,720
def crop(path,box,size):
    im=Image.open(IMG+path).convert('RGB').crop(box)
    return im.resize(size,Image.LANCZOS)
def text(d,xy,s,font,fill,stroke=10,sfill=(0,0,0),anchor='la'):
    d.text(xy,s,font=font,fill=fill,stroke_width=stroke,stroke_fill=sfill,anchor=anchor)
def vignette(im,strength=0.55):
    m=Image.new('L',im.size,0); dd=ImageDraw.Draw(m)
    dd.ellipse([-im.size[0]*0.25,-im.size[1]*0.35,im.size[0]*1.25,im.size[1]*1.35],fill=255)
    m=m.filter(ImageFilter.GaussianBlur(120))
    dark=ImageEnhance.Brightness(im).enhance(1-strength)
    return Image.composite(im,dark,m)

# ---- A: 母（戸の向こうで泣く）× 誠（泣き顔）
a=Image.new('RGB',(W,H))
L=crop('34_9.4s.jpg',(520,120,1520,1080),(640,720))   # mother crying
R=crop('30b_8.1s.jpg',(560,0,1520,1080),(640,720))    # makoto crying
a.paste(L,(0,0)); a.paste(R,(640,0))
a=vignette(a,0.35)
d=ImageDraw.Draw(a)
d.line([(640,0),(640,720)],fill=(0,0,0),width=6)
# top band
band=Image.new('RGBA',(W,170),(0,0,0,170)); a.paste(band,(0,0),band)
f1=ImageFont.truetype(SERIF,112,index=0)
text(d,(W//2,88),'「二度と帰ってくるな」',f1,(255,255,255),stroke=8,anchor='mm')
f2=ImageFont.truetype(SANS,64,index=0)
text(d,(320,640),'戸の向こうで',f2,(255,230,60),stroke=9,anchor='mm')
text(d,(960,640),'母は泣いていた',f2,(255,230,60),stroke=9,anchor='mm')
a.save('thumb_A.jpg',quality=92)

# ---- B: 誠が号泣 × ノートの最後の一行
b=crop('38a_8.4s.jpg',(80,0,1520,810),(W,H))
b=vignette(b,0.5)
nb=crop('37c_7.2s.jpg',(700,330,1900,800),(600,235))
nbx=Image.new('RGB',(612,247),(255,255,255)); nbx.paste(nb,(6,6))
nbx=nbx.rotate(-4,expand=True,fillcolor=(0,0,0))
mask=nbx.convert('L').point(lambda v:255 if v>0 else 0)
b.paste(nbx,(W-nbx.size[0]-30,H-nbx.size[1]-36),mask)
d=ImageDraw.Draw(b)
f1=ImageFont.truetype(SANS,96,index=0)
text(d,(40,40),'借金から逃げた俺に',ImageFont.truetype(SANS,62,index=0),(255,255,255),stroke=8)
text(d,(36,118),'母が遺した',f1,(255,255,255),stroke=10)
text(d,(36,228),'最後の一行',f1,(255,60,50),stroke=10,sfill=(255,255,255))
b.save('thumb_B.jpg',quality=92)
