# 字幕・タイトルの透明PNG（1080x1920）を作る
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os
F="/usr/share/fonts/opentype/ipafont-mincho/ipam.ttf"
OUT=os.path.join(os.path.dirname(__file__),"subs"); os.makedirs(OUT,exist_ok=True)
W,H=1080,1920
def sub(name, lines, size=46, y=1300, color=(255,255,255), shadow=True):
    im=Image.new("RGBA",(W,H),(0,0,0,0))
    f=ImageFont.truetype(F,size); lh=int(size*1.6)
    y0=y-lh*(len(lines)-1)//2
    if shadow:
        # 文字の後ろに、上下がぼけた薄暗い帯を敷く（白い雲の上でも読めるように）
        band=Image.new("RGBA",(W,H),(0,0,0,0)); bd=ImageDraw.Draw(band)
        top=y0-lh//2-40; bot=y0+lh*(len(lines)-1)+lh//2+40
        bd.rectangle([0,top,W,bot],fill=(10,20,40,120))
        band=band.filter(ImageFilter.GaussianBlur(28)); im=Image.alpha_composite(im,band)
        sh=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(sh)
        for i,l in enumerate(lines): d.text((W//2,y0+i*lh),l,font=f,fill=(0,0,0,200),anchor="mm")
        sh=sh.filter(ImageFilter.GaussianBlur(6)); im=Image.alpha_composite(im,sh)
    d=ImageDraw.Draw(im)
    for i,l in enumerate(lines): d.text((W//2,y0+i*lh),l,font=f,fill=color+(255,),anchor="mm",stroke_width=1,stroke_fill=color+(255,))
    im.save(os.path.join(OUT,name+".png"))
sub("s1",["特別なことは、","何ひとつ起きなかった夏の日。"])
sub("s2",["スマホもポケットに入れたまま","ただ雲が形を変えるのを、見ていただけ。"])
sub("s3",["「……なんか、今日、いい日だね」"],size=44,color=(235,242,255))
sub("s4",["たぶん大人になっても、","こういう何でもない午後ばっかり","思い出すんだろうな。"])
sub("title",["何もしない、がいちばん贅沢"],size=54,y=960,color=(30,52,96),shadow=False)
print("ok")
