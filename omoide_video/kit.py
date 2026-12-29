import skia,numpy as np,math,random
FD='/usr/share/fonts/opentype/noto/';_tf={};_f={}
def font(w,s):
    fn={'K':'NotoSerifCJK-Black','B':'NotoSerifCJK-Bold','M':'NotoSerifCJK-Medium','g':'NotoSansCJK-Medium','G':'NotoSansCJK-Bold'}[w]
    if w not in _tf:_tf[w]=skia.Typeface.MakeFromFile(FD+fn+'.ttc',0)
    if (w,s) not in _f:
        f=skia.Font(_tf[w],s);f.setSubpixel(True);f.setEdging(skia.Font.Edging.kAntiAlias);_f[w,s]=f
    return _f[w,s]
WHITE=(242,238,228);GOLD=(236,196,118);DIM=(150,156,170);PALE=(196,214,235);RED=(196,84,70)
def ease(x):x=max(0.,min(1.,x));return x*x*(3-2*x)
def pr(t,a,d=.8):return ease((t-a)/d)
def lerp(a,b,p):return a+(b-a)*p
def mix(a,b,p):return tuple(int(lerp(x,y,p)) for x,y in zip(a,b))
def C(c,a=1.):return skia.Color(*[int(v) for v in c],int(max(0,min(1,a))*255))
PLUS=skia.BlendMode.kPlus
def fill(col,a=1.,**k):return skia.Paint(AntiAlias=True,Color=C(col,a),**k)
def line(col,a=1.,w=3,**k):return skia.Paint(AntiAlias=True,Color=C(col,a),Style=skia.Paint.kStroke_Style,StrokeWidth=w,StrokeCap=skia.Paint.kRound_Cap,StrokeJoin=skia.Paint.kRound_Join,**k)
def blur(s):return skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,s)
def grad(p0,p1,cols,pos=None):return skia.GradientShader.MakeLinear([p0,p1],cols,pos)
BGC={'night':[(10,14,34),(24,28,58),(44,38,66)],'under':[(6,14,22),(12,30,40),(20,40,46)],'dusk':[(30,30,72),(150,78,92),(246,166,98)],'warm':[(16,14,22),(34,26,28),(52,36,28)],'dawn':[(52,70,122),(196,140,150),(252,214,160)],'day':[(54,112,176),(116,168,210),(214,226,226)]}
class G:
    def __init__(s,W,H):
        s.W,s.H=W,H;s.P=H>W;s.cx=W/2;s.cy=770 if s.P else 490
        s.arr=np.zeros((H,W,4),np.uint8);s.sf=skia.Surface(s.arr);s.c=s.sf.getCanvas()
        s.L,s.R,s.T,s.B=-s.cx,W-s.cx,-s.cy,H-s.cy
        s.bgs={};r=random.Random(7)
        s.stars=[(r.uniform(s.L,s.R),r.uniform(s.T,s.B),r.uniform(.8,2.3),r.uniform(0,6.3),r.uniform(.25,.8)) for _ in range(170)]
        s.dust=[(r.uniform(s.L,s.R),r.uniform(s.T,s.B),r.uniform(1.2,3),r.uniform(5,14),r.uniform(0,6.3)) for _ in range(46)]
        n=np.random.default_rng(3).normal(0,1.5,(H,W,1));s.noise=n
    def bg(s,k,a=1.):
        if k not in s.bgs:
            cs=np.array(BGC[k],float);y=np.linspace(0,1,s.H)[:,None]
            im=np.stack([np.interp(y,[0,.55,1],cs[:,i]) for i in range(3)],-1)*np.ones((s.H,s.W,1))
            X=np.linspace(-1,1,s.W)[None,:];r=np.sqrt(X**2*.8+((y-.45)*1.7)**2);im*=np.clip(1.12-.42*r,.3,1.1)[...,None]
            im=np.clip(im+s.noise,0,255);im=np.dstack([im,np.full((s.H,s.W),255.)]).astype(np.uint8)
            s.bgs[k]=skia.Image.fromarray(im.copy(),skia.kRGBA_8888_ColorType)
        s.c.drawImage(s.bgs[k],s.L,s.T,skia.SamplingOptions(),skia.Paint(Alphaf=a))
    def sky(s,t,a=1.,ymax=9999):
        for x,y,r,ph,al in s.stars:
            if y<ymax:s.c.drawCircle(x,y,r,fill((235,235,255),a*al*(.65+.35*math.sin(t*.9+ph))))
    def motes(s,t,a=.5,col=(240,210,150)):
        h=s.B-s.T
        for x,y,r,sp,ph in s.dust:
            s.c.drawCircle(x+16*math.sin(t*.3+ph),s.T+(y-s.T-sp*t)%h,r,fill(col,a*(.6+.4*math.sin(t*.7+ph))))
    def glow(s,x,y,r,col=GOLD,a=.6):
        if a<=.003 or r<1:return
        s.c.drawCircle(x,y,r,skia.Paint(Shader=skia.GradientShader.MakeRadial((x,y),r,[C(col,a),C(col,a*.35),C(col,0)],[0,.35,1]),BlendMode=PLUS))
    def orb(s,x,y,r,a=1.,col=(255,226,160)):
        s.glow(x,y,r*6,col,.45*a);s.c.drawCircle(x,y,r,fill((255,248,226),a,MaskFilter=blur(max(.6,r*.18))))
    def tx(s,t,x,y,sz,col=WHITE,a=1.,w='B',an='m',sh=.8):
        if a<=.004:return
        f=font(w,sz);m=f.measureText(t);x0=x-(m/2 if an=='m' else m if an=='r' else 0);y0=y+sz*.36
        if sh:s.c.drawString(t,x0,y0+2,f,fill((0,0,0),a*sh,MaskFilter=blur(sz*.12)))
        s.c.drawString(t,x0,y0,f,fill(col,a))
    def pop(s,x,at,t,X,Y,sz,col=WHITE,a=1.,w='K',d=1.,out=None,an='m'):
        p=pr(x,at,d);o=1-pr(x,out,.7) if out is not None else 1
        s.tx(t,X,Y+16*(1-p),sz,col,a*p*o,w,an)
    def strike(s,x,at,X0,Y,X1,a=1.):
        p=pr(x,at,.6)
        if p>0:s.c.drawLine(X0,Y,lerp(X0,X1,p),Y,line(RED,.9*a,7))
    def rect(s,x,y,w,h,p,r=0):s.c.drawRoundRect(skia.Rect.MakeXYWH(x,y,w,h),r,r,p)
    # ---- 絵の部品 ----
    def person(s,x,y,h,col=(12,12,22),a=1.,p=None):
        """y=足元。後ろ姿の人影"""
        q=skia.Path();w=h*.15
        P=[(-.16,0),(-.62,0),(-.66,.3),(-.74,.42),(-.98,.44),(-1.12,.56),(-1.06,.72),(-.98,.79),(-.7,.815),(-.26,.835),(-.24,.87)]
        pts=[(x+u*w,y-v*h) for u,v in P]+[(x-u*w,y-v*h) for u,v in P[::-1]]+[(x,y-h*.36)]
        n=len(pts);m=lambda i:((pts[i%n][0]+pts[(i+1)%n][0])/2,(pts[i%n][1]+pts[(i+1)%n][1])/2)
        q.moveTo(*m(0))
        for i in range(1,n+1):q.quadTo(*pts[i%n],*m(i))
        q.close()
        q.addOval(skia.Rect.MakeXYWH(x-h*.068,y-h,h*.136,h*.17))
        s.c.drawPath(q,p or fill(col,a));return q
    def sunset(s,t,x,y,w,h,hor=.62,sun=.5,pal='dusk',seed=1,sunr=.09,a=1.):
        c=s.c;c.save();c.clipRect(skia.Rect.MakeXYWH(x,y,w,h),True);cs=BGC[pal];hy=y+h*hor;sx=x+w*sun
        c.drawRect(skia.Rect.MakeXYWH(x,y,w,h*hor),skia.Paint(Shader=grad((x,y),(x,hy),[C(q,a) for q in cs]),Dither=True))
        sy=hy-h*sunr*.55;s.glow(sx,sy,h*.75,(255,170,90),.55*a);c.drawCircle(sx,sy,h*sunr,fill((255,240,205),a,MaskFilter=blur(h*.006)))
        c.drawRect(skia.Rect.MakeXYWH(x,hy,w,h*(1-hor)),skia.Paint(Shader=grad((x,hy),(x,y+h),[C(mix(cs[2],(60,40,70),.45),a),C((18,20,46),a)]),Dither=True))
        r=random.Random(seed)
        for i in range(70):
            u=r.random()**1.5;yy=hy+h*(1-hor)*u;sp=.05+.5*u;xx=sx+r.gauss(0,1)*w*sp*.35+math.sin(t*.5+i)*w*.006
            l=w*(.012+.055*u)*r.uniform(.6,1.4);c.drawLine(xx-l,yy,xx+l,yy,line((255,206,140),a*(.5-.32*u)*(.6+.4*math.sin(t*1.1+i*1.7)),max(1,h*.0035*(1+2*u))))
        c.restore()
    def plate(s,t,x,y,w,a=1.,eng=1.,rot=-3,lines=None):
        c=s.c;h=w*.56
        if a<=0:return
        c.saveLayerAlpha(None,int(a*255));c.translate(x,y);c.rotate(rot);r=random.Random(5);q=skia.Path();pts=[]
        for i in range(40):pts.append((-w/2+w*i/40,-h/2+r.uniform(-1,1)*w*.0025))
        for i in range(24):pts.append((w/2+r.uniform(-1,1)*w*.0025,-h/2+h*i/24))
        for i in range(40):pts.append((w/2-w*i/40,h/2+r.uniform(-1,1)*w*.003))
        for i in range(24):pts.append((-w/2+r.uniform(-1,1)*w*.0025,h/2-h*i/24))
        q.moveTo(*pts[0]);[q.lineTo(*p) for p in pts[1:]];q.close()
        c.drawPath(q,fill((0,0,0),.6,MaskFilter=blur(w*.03)))
        c.drawPath(q,skia.Paint(AntiAlias=True,Dither=True,Shader=grad((-w/2,-h/2),(w/2,h/2),[C((168,116,46)),C((238,196,110)),C((196,140,60)),C((246,212,134)),C((160,108,42))],[0,.28,.5,.72,1])))
        c.save();c.clipPath(q,True)
        for fx in (-.25,0,.25):
            c.drawLine(fx*w,-h/2,fx*w+w*.004,h/2,line((110,70,24),.35,w*.004));c.drawLine(fx*w+w*.006,-h/2,fx*w+w*.01,h/2,line((255,238,180),.35,w*.004))
        c.drawLine(-w/2,0,w/2,h*.006,line((110,70,24),.3,w*.004))
        lines=lines or ["ΜΝΑΜΟΣΥΝΑΣ","ΓΑΣ ΥΙΟΣ ΕΙΜΙ","ΚΑΙ ΟΥΡΑΝΟΥ","ΑΣΤΕΡΟΕΝΤΟΣ"];n=len(lines);tot=sum(map(len,lines));k=eng*tot
        for i,l in enumerate(lines):
            sub=l[:max(0,int(k))];k-=len(l);f=font('M',w*.075);yy=-h/2+h*(i+.72)/(n+.35)*1.0+w*.02
            c.drawString(sub,-w*.42+1.5,yy+1.5,f,fill((255,240,190),.55));c.drawString(sub,-w*.42,yy,f,fill((84,50,14),.92))
        sw=((t*.11)%1.6-.3)*w*1.4-w*.5
        c.drawRect(skia.Rect.MakeXYWH(sw-w*.2,-h,w*.4,h*2),skia.Paint(Shader=grad((sw-w*.2,0),(sw+w*.2,w*.12),[C((255,250,220),0),C((255,250,220),.4),C((255,250,220),0)]),BlendMode=PLUS))
        c.restore();c.restore()
    def cypress(s,x,y,h,col=(222,236,240),a=1.,t=0):
        s.glow(x,y-h*.5,h*.9,col,.28*a);q=skia.Path();w=h*.13;k=math.sin(t*.6)*h*.006
        q.moveTo(x+k,y-h);q.cubicTo(x+w*.7,y-h*.7,x+w*1.25,y-h*.3,x+w*.55,y-h*.08);q.lineTo(x-w*.55,y-h*.08);q.cubicTo(x-w*1.25,y-h*.3,x-w*.7,y-h*.7,x+k,y-h);q.close()
        s.c.drawRect(skia.Rect.MakeXYWH(x-w*.12,y-h*.1,w*.24,h*.1),fill(mix(col,(60,60,60),.5),a))
        s.c.drawPath(q,skia.Paint(AntiAlias=True,Shader=grad((x-w,0),(x+w,0),[C(mix(col,(70,100,110),.6),a),C(col,a),C(mix(col,(70,100,110),.5),a)])))
        r=random.Random(3)
        for i in range(16):
            u=r.uniform(.12,.85);dx=r.uniform(-.6,.6)*w*(1-u*.8);s.c.drawLine(x+dx,y-h*u,x+dx*.75,y-h*(u+.08),line((255,255,255),.25*a,2))
    def pool(s,t,x,y,w,col,a=1.,seed=2):
        h=w*.2;o=skia.Rect.MakeXYWH(x-w/2,y-h/2,w,h);s.glow(x,y,w*.8,col,.22*a)
        s.c.drawOval(o,skia.Paint(AntiAlias=True,Shader=grad((x,y-h/2),(x,y+h/2),[C(mix(col,(10,20,30),.55),a),C(mix(col,(10,20,30),.15),a)])))
        for i in range(3):
            u=((t*.13+i/3)%1);s.c.drawOval(skia.Rect.MakeXYWH(x-w*.45*u,y-h*.45*u,w*.9*u,h*.9*u),line((255,255,255),.4*a*(1-u),2))
        s.c.drawOval(o,line(mix(col,(255,255,255),.4),.5*a,2))
    def ground(s,y,col=(8,12,18),a=1.,amp=16,seed=1,t=0):
        q=skia.Path();q.moveTo(s.L,s.B)
        n=60
        for i in range(n+1):
            u=i/n;q.lineTo(lerp(s.L,s.R,u),y+amp*math.sin(u*5+seed)+amp*.5*math.sin(u*13+seed*2))
        q.lineTo(s.R,s.B);q.close();s.c.drawPath(q,fill(col,a))
    def photo(s,t,x,y,w,kind,rot=0,a=1.,fade=0.):
        if a<=0:return
        c=s.c;h=w*1.12;c.saveLayerAlpha(None,int(min(1,a)*255));c.translate(x,y);c.rotate(rot)
        s.rect(-w/2+4,-h/2+8,w,h,fill((0,0,0),.5,MaskFilter=blur(14)),6);s.rect(-w/2,-h/2,w,h,fill((240,234,220)),5)
        m=w*.06;iw=w-2*m;ih=h*.76;X,Y=-w/2+m,-h/2+m;c.save();c.clipRect(skia.Rect.MakeXYWH(X,Y,iw,ih),True)
        base=Y+ih
        if kind=='sea':s.sunset(t,X,Y,iw,ih)
        elif kind=='two':
            s.sunset(t,X,Y,iw,ih,pal='dusk',hor=.7,sun=.72);s.person(-iw*.12,base+ih*.05,ih*.62);s.person(iw*.1,base+ih*.05,ih*.54)
        elif kind=='hill':
            c.drawRect(skia.Rect.MakeXYWH(X,Y,iw,ih),skia.Paint(Shader=grad((0,Y),(0,base),[C(q) for q in BGC['day']])))
            c.drawCircle(-iw*.2,base+iw*.55,iw*.75,fill((94,132,92)));c.drawCircle(iw*.4,base+iw*.5,iw*.62,fill((70,108,80)))
            s.person(-iw*.12,base-ih*.13,ih*.26,(40,44,54))
        elif kind=='table':
            c.drawRect(skia.Rect.MakeXYWH(X,Y,iw,ih),skia.Paint(Shader=grad((0,Y),(0,base),[C((74,46,34)),C((150,92,54))])));s.glow(0,Y+ih*.12,iw*.8,(255,200,120),.8)
            c.drawPath(_lamp(0,Y+ih*.02,iw*.3),fill((250,224,170)));c.drawRect(skia.Rect.MakeXYWH(X,base-ih*.3,iw,ih*.3),fill((108,64,38)))
            s.person(-iw*.31,base-ih*.24,ih*.5,(46,28,26));s.person(iw*.31,base-ih*.24,ih*.46,(46,28,26));c.drawRect(skia.Rect.MakeXYWH(X,base-ih*.3,iw,ih*.3),fill((128,78,46)))
            for q,cc in((-.2,(235,228,214)),(.2,(235,228,214)),(0,(196,84,60))):s.bowl(iw*q,base-ih*.17,iw*(.17 if q else .22),cc,t,.7)
        elif kind=='cup':
            c.drawRect(skia.Rect.MakeXYWH(X,Y,iw,ih),skia.Paint(Shader=grad((0,Y),(0,base),[C((34,32,60)),C((90,70,96))])));s.glow(0,Y+ih*.45,iw*.7,(255,220,130),.7);s.trophy(0,base-ih*.12,ih*.62)
        elif kind=='house':
            c.drawRect(skia.Rect.MakeXYWH(X,Y,iw,ih),skia.Paint(Shader=grad((0,Y),(0,base),[C(q) for q in BGC['dusk']])));s.house(0,base-ih*.1,iw*.5,(34,26,40));c.drawRect(skia.Rect.MakeXYWH(X,base-ih*.12,iw,ih*.12),fill((26,20,32)))
        if fade>0:c.drawRect(skia.Rect.MakeXYWH(X,Y,iw,ih),fill((238,232,220),fade))
        c.restore();c.restore()
    def house(s,x,y,w,col=(30,26,38),a=1.,lit=1.):
        h=w*.55;q=skia.Path();q.moveTo(x-w*.6,y-h);q.lineTo(x,y-h*1.75);q.lineTo(x+w*.6,y-h);q.close();s.c.drawPath(q,fill(col,a));s.c.drawRect(skia.Rect.MakeXYWH(x-w/2,y-h,w,h),fill(col,a))
        for dx in(-.24,.24):
            s.glow(x+w*dx,y-h*.5,w*.35,(255,200,110),.5*a*lit);s.c.drawRect(skia.Rect.MakeXYWH(x+w*dx-w*.1,y-h*.68,w*.2,h*.36),fill((255,214,140),a*lit))
    def trophy(s,x,y,h,a=1.):
        g=fill((236,190,96),a);c=s.c;c.drawRect(skia.Rect.MakeXYWH(x-h*.2,y-h*.12,h*.4,h*.12),g);c.drawRect(skia.Rect.MakeXYWH(x-h*.04,y-h*.4,h*.08,h*.3),g)
        q=skia.Path();q.moveTo(x-h*.27,y-h);q.lineTo(x+h*.27,y-h);q.cubicTo(x+h*.27,y-h*.5,x+h*.1,y-h*.38,x,y-h*.38);q.cubicTo(x-h*.1,y-h*.38,x-h*.27,y-h*.5,x-h*.27,y-h);q.close();c.drawPath(q,g)
        for d in(-1,1):c.drawOval(skia.Rect.MakeXYWH(x+d*h*.29-h*.1,y-h*.92,h*.2,h*.3),line((236,190,96),a,h*.04))
    def bowl(s,x,y,w,col=(200,190,170),t=0,steam=1.,a=1.,liq=(120,80,50)):
        c=s.c;h=w*.5;q=skia.Path();q.moveTo(x-w/2,y);q.cubicTo(x-w*.46,y+h*.75,x-w*.22,y+h,x,y+h);q.cubicTo(x+w*.22,y+h,x+w*.46,y+h*.75,x+w/2,y);q.close()
        c.drawPath(q,skia.Paint(AntiAlias=True,Shader=grad((x-w/2,y),(x+w/2,y+h),[C(col,a),C(mix(col,(20,16,16),.6),a)])))
        c.drawOval(skia.Rect.MakeXYWH(x-w/2,y-w*.1,w,w*.2),fill(mix(col,(255,255,255),.25),a));c.drawOval(skia.Rect.MakeXYWH(x-w*.45,y-w*.08,w*.9,w*.16),fill(liq,a))
        if steam:
            for i in range(3):
                q=skia.Path();bx=x+(i-1)*w*.2
                for j in range(14):
                    u=j/13;px=bx+math.sin(u*5+t*1.1+i*2)*w*.05*(1+u);py=y-w*.05-u*w*.8
                    q.moveTo(px,py) if j==0 else q.lineTo(px,py)
                c.drawPath(q,line((255,255,255),.22*steam*a,w*.05,MaskFilter=blur(w*.035)))
def _lamp(x,y,w):
    q=skia.Path();q.moveTo(x-w*.25,y);q.lineTo(x+w*.25,y);q.lineTo(x+w*.6,y+w*.5);q.lineTo(x-w*.6,y+w*.5);q.close();return q
