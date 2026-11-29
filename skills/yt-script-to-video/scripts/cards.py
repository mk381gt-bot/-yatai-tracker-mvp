"""文字だけの画面・図表・重ね文字（オーバーレイ）を作るための部品集。
プロジェクトごとに小さなスクリプトを書き、ここから import して使う:

    import sys; sys.path.insert(0, "<skill>/scripts")
    from cards import *
    set_out("build/g/")
    im = bg(); d = ImageDraw.Draw(im)
    text_c(d, (W/2, 470), "これらをすべて、", F(SB, 72), WHITE)
    save(im, "g10")                       # 不透明カード（画面全体）
    ov("o13a", ["体が大きかった。"], 300, [78], [WHITE], x=140, align="lm")  # 透明な重ね文字

色・フォント・背景を全カードで共通にすると、動画全体の統一感が出る。
"""
import math, random, os, glob
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H=1920,1080
def _find(pats):
    for p in pats:
        g=glob.glob(p)
        if g: return g[0]
    return None
SB=_find(["/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"])
SR=_find(["/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"])
SK=_find(["/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc"])
if not SB:
    raise SystemExit("明朝体が無い: apt-get install -y fonts-noto-cjk-extra を実行")
def F(p,s): return ImageFont.truetype(p,s,index=0)   # index 0 = JP
WHITE=(238,234,224); GOLD=(232,194,122); DIM=(95,104,108); LINE=(150,140,120); RED=(190,70,55)
OUT="./"
def set_out(p):
    global OUT; OUT=p if p.endswith("/") else p+"/"; os.makedirs(OUT,exist_ok=True)

def bg(base=(10,16,19),glow=(40,38,34)):
    """暗い背景＋中央のほのかな光＋粒子感。ドキュメンタリー調の共通背景。"""
    im=Image.new("RGB",(W,H),base)
    g=Image.new("L",(W,H),0); d=ImageDraw.Draw(g)
    d.ellipse([W*0.15,H*0.05,W*0.85,H*1.0],fill=70)
    g=g.filter(ImageFilter.GaussianBlur(220))
    im=Image.composite(Image.new("RGB",(W,H),glow),im,g)
    random.seed(1); n=Image.effect_noise((W,H),18).convert("RGB")
    return Image.blend(im,n,0.04)

def text_c(d,xy,txt,font,fill,anchor="mm",shadow=True):
    if shadow: d.text((xy[0]+3,xy[1]+3),txt,font=font,fill=(0,0,0),anchor=anchor)
    d.text(xy,txt,font=font,fill=fill,anchor=anchor)

def box(d,rect,label,font,col,fill=None,w=3):
    d.rounded_rectangle(rect,radius=14,outline=col,width=w,fill=fill)
    cx=(rect[0]+rect[2])/2; cy=(rect[1]+rect[3])/2
    if isinstance(label,str): label=[label]
    lh=font.size*1.35; y0=cy-lh*(len(label)-1)/2
    for i,l in enumerate(label): d.text((cx,y0+i*lh),l,font=font,fill=col,anchor="mm")

def cross(d,rect,col=RED,w=6,pad=40):
    d.line([(rect[0]+pad,rect[1]+pad),(rect[2]-pad,rect[3]-pad)],fill=col,width=w)
    d.line([(rect[0]+pad,rect[3]-pad),(rect[2]-pad,rect[1]+pad)],fill=col,width=w)

def arrow(d,p1,p2,col,w=4):
    d.line([p1,p2],fill=col,width=w)
    a=math.atan2(p2[1]-p1[1],p2[0]-p1[0]); L=22
    for s in (-0.45,0.45): d.line([p2,(p2[0]-L*math.cos(a+s),p2[1]-L*math.sin(a+s))],fill=col,width=w)

def save(im,name): im.save(OUT+name+".png")

def transparent(): return Image.new("RGBA",(W,H),(0,0,0,0))

def band(im,y0,y1,alpha=150):
    """文字の後ろに敷く、ぼかした黒帯（明るい映像の上でも読めるように）"""
    b=Image.new("L",(W,H),0); ImageDraw.Draw(b).rectangle([0,y0,W,y1],fill=alpha)
    blk=Image.new("RGBA",(W,H),(0,0,0,255)); blk.putalpha(b.filter(ImageFilter.GaussianBlur(40)))
    return Image.alpha_composite(im,blk)

def side_shade(im,side="left",reach=1100,fade=700,alpha=175):
    """画面の片側を暗くするグラデーション（左右寄せの文字用）"""
    g=Image.new("L",(W,H),0); d=ImageDraw.Draw(g)
    for x in range(W):
        t=(reach-x)/fade if side=="left" else (x-(W-reach))/fade
        d.line([(x,0),(x,H)],fill=int(max(0,min(1,t))*alpha))
    blk=Image.new("RGBA",(W,H),(0,0,0,255)); blk.putalpha(g)
    return Image.alpha_composite(im,blk)

def ov(name,lines,y,sizes,cols,bandy=None,fonts=None,align="mm",x=W/2,alpha=150,shade=None):
    """透明PNGの重ね文字。lines を y から縦に並べる。bandy=(y0,y1) で黒帯、shade='left'/'right' で片側を暗く。"""
    im=transparent()
    if shade: im=side_shade(im,shade)
    if bandy: im=band(im,bandy[0],bandy[1],alpha)
    d=ImageDraw.Draw(im); yy=y
    for i,l in enumerate(lines):
        f=F((fonts or [SB]*len(lines))[i],sizes[i])
        d.text((x+3,yy+3),l,font=f,fill=(0,0,0,220),anchor=align)
        d.text((x,yy),l,font=f,fill=tuple(cols[i])+(255,),anchor=align)
        yy+=sizes[i]*1.55
    im.save(OUT+name+".png")
