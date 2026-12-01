import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import numpy as np
K="/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc"; Bd="/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
F=lambda p,s: ImageFont.truetype(p,s,index=0)
W,H=1280,720
im=Image.open(sys.argv[1]).convert("RGB").resize((W,H),Image.LANCZOS)
im=ImageEnhance.Color(ImageEnhance.Contrast(im).enhance(1.15)).enhance(1.05)
# 左上を暗く
y=np.linspace(0,1,H)[:,None]; x=np.linspace(0,1,W)[None,:]
m=np.clip(1-np.sqrt((x/0.62)**2+(y/0.62)**2),0,1)**0.8*175
im=Image.composite(Image.new("RGB",(W,H),(10,6,2)),im,Image.fromarray(m.astype(np.uint8))).convert("RGBA")
def txt(base,xy,s,font,fill,stroke=8,glow=None):
    L=Image.new("RGBA",(W,H)); d=ImageDraw.Draw(L)
    if glow: d.text(xy,s,font=font,fill=glow,stroke_width=stroke+10,stroke_fill=glow); L=L.filter(ImageFilter.GaussianBlur(14)); d=ImageDraw.Draw(L)
    d.text((xy[0]+5,xy[1]+7),s,font=font,fill=(0,0,0,230),stroke_width=stroke,stroke_fill=(0,0,0,230))
    d.text(xy,s,font=font,fill=fill,stroke_width=stroke,stroke_fill=(15,8,0,255))
    return Image.alpha_composite(base,L)
d=ImageDraw.Draw(im); tf=F(Bd,36); tag="ホモ・サピエンス"; tb=d.textbbox((0,0),tag,font=tf)
d.rectangle([40,34,40+tb[2]+28,34+tb[3]+20],fill=(150,28,22,235)); d.text((54,40),tag,font=tf,fill=(255,240,220))
im=txt(im,(44,100),"なぜ我々だけ",F(K,92),(255,255,255,255),stroke=8)
im=txt(im,(44,222),"生き残った？",F(K,104),(255,206,92,255),stroke=9,glow=(255,140,30,120))
im=txt(im,(48,600),"答えは「強さ」ではなかった",F(Bd,42),(240,236,228,255),stroke=5)
im.convert("RGB").save(sys.argv[2],quality=92)
