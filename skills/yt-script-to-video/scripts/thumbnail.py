"""YouTubeサムネイル（1280x720）を作る。
使い方:
  python3 thumbnail.py --image bg.png --out thumb.jpg --side right \
     --tag "ネフィリム神話" --line1 "巨人は" --line2 "実在した？" --sub "神話に残った“別の人類”の記憶"
--side は文字を置く側（絵の主役がいない側）。文字側だけ暗くして読みやすくする。
右下はYouTubeの再生時間が表示されるので、文字を置かない。
"""
import argparse
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
K="/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc"; Bd="/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
def F(p,s): return ImageFont.truetype(p,s,index=0)
a=argparse.ArgumentParser()
for k in ["image","out","tag","line1","line2","sub"]: a.add_argument("--"+k,default="")
a.add_argument("--side",default="right"); a.add_argument("--size1",type=int,default=0); a.add_argument("--size2",type=int,default=0)
o=a.parse_args()
W,H=1280,720
im=Image.open(o.image).convert("RGB").resize((W,H),Image.LANCZOS)
im=ImageEnhance.Color(ImageEnhance.Contrast(im).enhance(1.12)).enhance(1.1)
g=Image.new("L",(W,H),0); d=ImageDraw.Draw(g)
for x in range(W):
    t=(x-520)/520 if o.side=="right" else (700-x)/520
    d.line([(x,0),(x,H)],fill=int(max(0,min(1,t))*185))
im=Image.composite(Image.new("RGB",(W,H),(0,0,0)),im,g).convert("RGBA")
x0=600 if o.side=="right" else 50
s1=o.size1 or (150 if o.side=="left" else 140); s2=o.size2 or (150 if o.side=="left" else 126)
def txt(base,xy,s,font,fill,stroke=8,glow=None):
    L=Image.new("RGBA",(W,H),(0,0,0,0)); dl=ImageDraw.Draw(L)
    if glow:
        dl.text(xy,s,font=font,fill=glow,stroke_width=stroke+10,stroke_fill=glow); L=L.filter(ImageFilter.GaussianBlur(14)); dl=ImageDraw.Draw(L)
    dl.text((xy[0]+5,xy[1]+7),s,font=font,fill=(0,0,0,230),stroke_width=stroke,stroke_fill=(0,0,0,230))
    dl.text(xy,s,font=font,fill=fill,stroke_width=stroke,stroke_fill=(15,8,0,255))
    return Image.alpha_composite(base,L)
d=ImageDraw.Draw(im)
if o.tag:
    tf=F(Bd,40); tb=d.textbbox((0,0),o.tag,font=tf); tx,ty=x0+6,95
    d.rectangle([tx-14,ty-8,tx+tb[2]+14,ty+tb[3]+14],fill=(150,28,22,235)); d.text((tx,ty),o.tag,font=tf,fill=(255,240,220))
im=txt(im,(x0,175),o.line1,F(K,s1),(255,255,255,255),stroke=9)
im=txt(im,(x0,345),o.line2,F(K,s2),(255,206,92,255),stroke=9,glow=(255,140,30,120))
if o.sub: im=txt(im,(x0+6,560),o.sub,F(Bd,44 if o.side=="left" else 40),(240,236,228,255),stroke=5)
# はみ出しチェック
bb=ImageDraw.Draw(Image.new("RGB",(1,1))).textbbox((x0,345),o.line2,font=F(K,s2))
if bb[2]>W-20: print(f"警告: 2行目が右端からはみ出しそう（右端={bb[2]}）。--size2 を小さくする")
im.convert("RGB").save(o.out,quality=93); print(o.out)
