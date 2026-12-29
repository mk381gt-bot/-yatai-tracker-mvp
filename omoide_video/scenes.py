from kit import *
# 各場面: f(g,x,c,t)  x=場面内の秒  c[i]=i番目の合図の秒  t=全体の秒（ゆらぎ用）
def phone(g,t,x,y,w,h,dark,fl,plate=0):
    c=g.c
    g.rect(x-w/2-16,y-h/2-16,w+32,h+32,fill((0,0,0),.55,MaskFilter=blur(24)),40);g.rect(x-w/2-14,y-h/2-14,w+28,h+28,fill((16,17,22)),36)
    c.save();c.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x-w/2,y-h/2,w,h),24,24),True)
    g.sunset(3,x-w/2,y-h/2,w,h,pal='dusk',sunr=.1)
    if w>h:g.person(x-w*.2,y+h*.53,h*.5);g.person(x-w*.1,y+h*.53,h*.44)
    else:g.person(x-w*.24,y+h*.5,h*.3);g.person(x-w*.04,y+h*.5,h*.27)
    if plate>0:c.drawRect(skia.Rect.MakeXYWH(x-w/2,y-h/2,w,h),fill((14,14,30),.92*plate));g.plate(t,x,y,min(w*.72,h*1.1),plate,1,-2)
    if fl>0:c.drawRect(skia.Rect.MakeXYWH(x-w/2,y-h/2,w,h),fill((255,250,240),fl))
    c.restore()
    g.c.drawCircle(x,y+h/2-26,13,line((255,255,255),.55,3))
def s_camera(g,x,c,t):
    P=g.P;g.sunset(t,g.L,g.T,g.W,g.H,hor=.6,sunr=.07 if not P else .045)
    if not P:g.person(-330,470,330);g.person(-215,470,295)
    else:g.person(-120,760,420);g.person(20,760,375)
    k=pr(x,c[2]-.3,1.6);d=pr(x,c[3]-.2,3.2)
    if not P:
        g.pop(x,.2,"人はなぜ、",0,-330,58,WHITE,out=c[2]-.6);g.pop(x,.9,"思い出を欲しがるのか",0,-225,104,(255,240,210),out=c[2]-.6,d=1.4)
    else:g.pop(x,.05,"人はなぜ、",0,-430,66,out=c[2]-.6);g.pop(x,.3,"思い出を",0,-310,118,(255,240,210),out=c[2]-.6);g.pop(x,.6,"欲しがるのか",0,-170,118,(255,240,210),out=c[2]-.6)
    if d>0:g.c.drawRect(skia.Rect.MakeXYWH(g.L,g.T,g.W,g.H),fill((6,8,20),.86*d))
    if k>0:
        fl=max(0,1-abs(x-(c[2]+1.9))/.35)*.75;w,h=(760,430) if not P else (520,760)
        phone(g,t,0,lerp(700,-10 if not P else 20,k),w,h,d,fl)
def under(g,t,a=1):
    g.bg('under');g.motes(t,.4,(170,220,220))
def s_plate(g,x,c,t):  # 墓・地図・板・道案内
    import mapdata
    P=g.P;g.bg('warm');g.motes(t,.6);m=pr(x,c[1]-.2,1)*(1-pr(x,c[2]-.3,1)) if len(c)>=5 else 0
    g.glow(lerp(0,-430,pr(x,c[4]-.2,1.4)) if len(c)>=5 and not P else 0,-20,560,(255,190,90),.28*(1-m));w=(620 if not P else 760)
    if m<1:
        g.c.save();e=pr(x,(c[3] if len(c)>=5 else c[1]),4.2) if len(c)>1 else 0;z=1+.05*min(1,x/20)
        ox=lerp(0,-430,pr(x,c[4]-.2,1.4)) if len(c)>=5 and not P else 0
        g.plate(t,ox,-20 if not P else -60,w*z*(1 if ox>-200 else 1),pr(x,.1,1.4)*(1-m),e,-3+math.sin(t*.4)*.8);g.c.restore()
        if len(c)>=5 and ox<-1:
            a=pr(x,c[4]+.3,1);X=430
            g.c.drawLine(X,300,X,120,line(PALE,.7*a,5));q=pr(x,c[4]+.8,1.6)
            for d,col,s,k in((-1,(120,130,150),"最初の泉",1.0),(1,GOLD,"記憶の湖",2.2)):
                u=pr(x,c[4]+k,1.2);path=skia.Path();path.moveTo(X,120);path.cubicTo(X,20,X+d*170,40,X+d*190*u+0.1,120-240*u);g.c.drawPath(path,line(col,.9*u*a,5))
                g.pool(t,X+d*200,-170,230,(90,110,130) if d<0 else (120,200,230),u*a);g.tx(s,X+d*200,-255,40,col,u*a)
            g.orb(X,300-140*pr(x,c[4]+.6,3.5),9,a)
        g.tx("※板と文字はイメージ",g.R-50 if not P else 0,g.B-(40 if not P else 760),22,DIM,.8*(1-m)*pr(x,1,1),'g','r' if not P else 'm')
    if m>0:mapdata.draw(g,x-c[1],m)
def s_memory(g,x,c,t):  # お金・名誉 → 記憶
    g.bg('night');g.sky(t);o=1-pr(x,c[2]-.7,.7);g.pop(x,c[0]+.2,"そこで守れと書かれていたのは",0,-250,46,DIM,out=c[2]-.6,w='B')
    for s,X,k in(("お金",-260,.9),("名誉",260,2.0)):
        g.pop(x,c[1]+k-.3,s,X,-40,120,WHITE,o);g.strike(x,c[1]+k+.8,X-150,-36,X+150,o)
    p=pr(x,c[2]-.1,1.6)
    if p>0:g.glow(0,-20,620*p,GOLD,.5*p);g.tx("記憶",0,-20,210+14*pr(x,c[2],4),(255,226,164),p,'K')
def mirror(g,x,c,t):  # 13-18
    P=g.P;g.bg('night');g.sky(t,.5);van=pr(x,c[1]+1.0,3.2);th=pr(x,c[5]-.2,3.5)
    a=pr(x,c[1]-.3,1.2);g.pop(x,c[0]+.3,"もし、思い出がすべて消えたら",0,-20,76,WHITE,out=c[1]-.6)
    if a<=0:return
    o=skia.Rect.MakeXYWH(-215,-390,430,760);g.c.drawOval(o,skia.Paint(AntiAlias=True,Shader=grad((-200,-380),(200,380),[C((52,64,98),a),C((24,28,54),a),C((62,70,100),a)])))
    g.c.save();q=skia.Path();q.addOval(o);g.c.clipPath(q,True)
    col=mix((228,198,150),(64,70,92),van);col=mix(col,(120,100,78),th);g.glow(0,60,360,GOLD,.3*a*max(1-van,th));g.person(0,470,760,col,a);r=random.Random(9)
    for i in range(46):
        px,py=r.gauss(0,58),r.uniform(-120,330);dd=pr(x,c[1]+1+r.random()*2,2.2);ang=r.uniform(0,6.3)
        g.orb(px+math.cos(ang)*260*dd,py-220*dd,r.uniform(3,6),a*(1-dd)*.9)
    if th>0:
        sh=g.person(0,470,760,col,0);pm=skia.PathMeasure(sh,False)
        while True:
            pa=skia.Path();pm.getSegment(0,pm.getLength()*th,pa,True)
            g.c.drawPath(pa,line((255,214,130),.4,12,MaskFilter=blur(9)));g.c.drawPath(pa,line((255,226,160),.95,4))
            if not pm.nextContour():break
    g.c.restore();g.c.drawOval(o,line((214,180,112),a,12));g.c.drawOval(o,line((110,80,40),a,3))
    for i,(s,k) in enumerate((("名前",.2),("顔",1.2),("体",2.1))):g.pop(x,c[3]+k-.2,s+"　同じ",-430,-160+i*110,50,PALE,out=c[5]-.5,w='B')
    g.pop(x,c[4]+.8,"何かが、足りない",490,0,58,WHITE,out=c[5]-.5);g.pop(x,c[5]+.6,"自分をつなぐ、糸",490,0,62,GOLD)
def s_nost(g,x,c,t):  # 19-23
    g.bg('warm');g.motes(t,.5);k=pr(x,c[3]-.5,1.2)
    if k<1:
        a=1-k;g.pop(x,.3,"懐かしさの心理学",0,-310,54,DIM,a,'B');N=[("昔を懐かしむ",-560,c[1]),("つながりを感じる",0,c[1]+1.7),("人生に意味を感じる",560,c[1]+3.5)]
        for i,(s,X,b) in enumerate(N):
            p=pr(x,b,1)
            if i and p>0:g.c.drawLine(N[i-1][1]+150,-60,lerp(N[i-1][1]+150,X-150,p),-60,line(GOLD,.8*a*p,4))
            g.glow(X,-60,250*p,GOLD,.3*p*a);g.c.drawCircle(X,-60,118,fill((30,24,26),p*a));g.c.drawCircle(X,-60,118,line(GOLD,p*a,4));g.tx(s,X,120,44,WHITE,p*a)
            if p>0:
                if i==0:g.photo(t,X,-58,108,'hill',-5,p*a)
                elif i==1:g.person(X-36,18,140,(236,210,160),p*a);g.person(X+36,18,128,(236,210,160),p*a)
                else:g.orb(X,-60,24+3*math.sin(t*1.5),p*a)
        g.tx("※Routledge ほか（2011）などの研究より。感じ方には個人差があります",0,330,26,DIM,a*pr(x,c[2],1),'g')
    if k>0:
        A=[(-600,-60,-7,'house'),(-300,40,5,'hill'),(0,-70,-3,'two'),(300,50,6,'table'),(600,-50,-5,'sea')]
        for i,(X,Y,r,kd) in enumerate(A):
            p=pr(x,c[3]-.2+i*.55,1.1);g.photo(t,X,Y+60*(1-p),270,kd,r,p)
        p=pr(x,c[4]-.1,2.8)
        if p>0:
            pa=skia.Path();n=int(200*p)
            for i in range(n+1):
                u=i/200;X=lerp(-860,860,u);Y=-180+50*math.sin(u*15.7)
                pa.moveTo(X,Y) if i==0 else pa.lineTo(X,Y)
            g.c.drawPath(pa,line(GOLD,.4,12,MaskFilter=blur(9)));g.c.drawPath(pa,line((255,224,156),1,4))
def s_shape(g,x,c,t):  # 24-30
    g.bg('night');g.sky(t,.5);a1=1-pr(x,c[2]-.5,.8);r0=[random.Random(i) for i in range(4)]
    if a1>0:
        g.pop(x,.4,"思い出すたびに",0,-300,56,DIM,a1,'B')
        for i in range(4):
            p=pr(x,c[0]+1.2+i*1.5,1)*a1;X=-555+i*370;pa=skia.Path();rr=random.Random(4);ph=[rr.uniform(0,6.3) for _ in range(5)]
            for j in range(121):
                th=j/120*2*math.pi;R=112*(1+i*.028*sum(math.sin((k+2)*th+ph[k]+t*.15) for k in range(4)));px,py=X+R*math.cos(th),-20+R*math.sin(th)
                pa.moveTo(px,py) if j==0 else pa.lineTo(px,py)
            col=mix(PALE,GOLD,i/3);g.glow(X,-20,240,col,.25*p);g.c.drawPath(pa,fill(col,.16*p));g.c.drawPath(pa,line(col,p,5));g.tx(["あの日","1回目","2回目","3回目"][i],X,175,38,WHITE,p)
        g.tx("※記憶の変化のイメージ",0,300,24,DIM,a1*pr(x,3,1),'g')
    k=pr(x,c[2]-.4,1)*(1-pr(x,c[4]-.4,.8))
    if k>0:
        g.c.saveLayerAlpha(None,int(k*255));w,h=1040,600;b=pr(x,c[2]+1.2,2.6);g.rect(-w/2-22,-h/2-52,w+44,h+90,fill((240,234,220)),6)
        g.c.save();g.c.clipRect(skia.Rect.MakeXYWH(-w/2,-h/2-30,w,h));tp=mix((128,150,170),(20,92,196),b);bt=mix((190,196,196),(150,208,238),b)
        g.c.drawRect(skia.Rect.MakeXYWH(-w/2,-h/2-30,w,h),skia.Paint(Shader=grad((0,-h/2),(0,h/2),[C(tp),C(bt)])))
        rr=random.Random(2)
        for i in range(5):
            X=-430+i*220+8*x
            for j in range(6):g.c.drawCircle(X+rr.uniform(-70,70),-170+(i%3)*80+rr.uniform(-16,16),rr.uniform(30,56),fill((255,255,255),.5,MaskFilter=blur(14)))
        g.c.drawCircle(-250,900,720,fill((70,112,80)));g.c.drawCircle(420,820,600,fill((52,92,74)));g.person(-160,205,120,(34,40,52));g.c.restore();g.c.restore()
    p=pr(x,c[4]-.2,1)*(1-pr(x,c[6]-.4,.8))
    if p>0:
        b=pr(x,c[5]-.2,1);g.pop(x,c[4]+1.4,"記録",-420,-30,120,mix(WHITE,DIM,b),p);g.strike(x,c[4]+3,-560,-26,-280,p)
        hb=(1+.05*math.sin(t*4.2))*b;g.glow(380,-30,430*hb,(255,150,110),.5*p)
        for i in range(3):
            u=((t*.32+i/3)%1);g.c.drawCircle(380,-30,90+240*u,line((255,190,150),.5*(1-u)*b*p,3))
        g.tx("心が動いた",380,-60,84,(255,226,190),b*p,'K');g.tx("手ざわり",380,50,60,WHITE,b*p)
    q=pr(x,c[6]-.2,1.2)
    if q>0:
        g.person(0,430,560,mix((24,26,46),(40,42,62),.5),q);u=pr(x,c[6]+1.0,4.4);g.orb(20*math.sin(t*.8)*u,lerp(120,-330,u),lerp(12,20,u),q)
def s_guide(g,x,c,t):  # 31-40
    P=g.P;under(g,t);c=c+[1e4]*(10-len(c));g.ground(330 if not P else 480,(6,16,22),1,14)
    A=pr(x,c[1]-.2,1);p1=(-470,190) if not P else (-215,80);p2=(420,210) if not P else (190,330)
    dm=pr(x,c[3],1)
    g.pop(x,.3,"金の板は、死者に語りかける",0,-330 if not P else -480,54 if not P else 58,GOLD,out=c[1]+1.4,w='B')
    if x<c[1]+1:g.plate(t,0,-30,480,pr(x,.3,1)*(1-pr(x,c[1]-.4,.9)),1)
    w1=430 if not P else 330
    if A>0:
        g.pool(t,p1[0],p1[1],w1,(110,140,160),A);g.cypress(p1[0]-(190 if not P else 130),p1[1]+10,430 if not P else 470,(224,238,242),pr(x,c[2]-.3,1.3),t)
        g.tx("最初の泉",p1[0]+30,p1[1]+88,42,PALE,A)
        if dm>0 and x<c[7]:
            f=dm*(1-.35*pr(x,c[4],1));X,Y=p1[0]+30,p1[1]
            for d in(-1,1):g.c.drawLine(X-70*dm,Y-46*d*dm,X+70*dm,Y+46*d*dm,line(RED,.85*f,10))
    B=pr(x,c[4]-.1,1.4)
    if B>0:
        g.glow(p2[0],p2[1],620,(130,210,235),.32*B);g.pool(t,p2[0],p2[1],620 if not P else 440,(120,205,235),B)
        g.tx("記憶の湖" if x<c[5] and not P else "記憶の湖",p2[0],p2[1]+(100 if not P else 90),50,(214,242,252),B);g.pop(x,c[5]+.8,"女神 ムネモシュネ",p2[0],p2[1]-330 if not P else p2[1]-250,42,GOLD,out=c[6]-.3,w='B')
        G_=pr(x,c[6]-.2,1.2)
        for d in(-1,1):
            if G_>0:g.person(p2[0]+d*(250 if not P else 150),p2[1]+10,310,(18,34,44),G_);g.c.drawLine(p2[0]+d*(306 if not P else 190),p2[1]+10,p2[0]+d*(306 if not P else 190),p2[1]-350,line((190,214,214),.7*G_,5))
    S=pr(x,c[7]-.3,1.2)*(1-pr(x,c[8]-.4,1))
    if S>0:
        g.bg('night',S);g.sky(t,S*1.2);r=random.Random(12);n=pr(x,c[7]+2,2)
        for i in range(40):g.glow(r.uniform(g.L,g.R),r.uniform(g.T,60),r.uniform(10,34),(230,230,255),.6*S*n)
        g.ground(300,(8,10,20),S,30,3);g.tx("私は、母なる大地と",0,-120,78,(236,214,176),pr(x,c[7],1)*S,'K');g.tx("星きらめく天の子です",0,10,88,(214,226,255),pr(x,c[7]+2,1)*S,'K')
    N=pr(x,c[8],1)
    if N>0 and c[8]<1e4:g.glow(p1[0],p1[1],520,(160,190,210),.3*N);g.tx("？",p1[0]+30,p1[1]-150,150,WHITE,.9*N,'K')
def s_lethe(g,x,c,t):  # 41-44 / ショート2
    P=g.P;under(g,t);hy=80 if not P else 120
    g.ground(hy-40,(10,26,32),1,24,4);yb=g.B;c1=g.c;q=skia.Path();q.moveTo(-90,hy-30);q.cubicTo(120,hy+60,-420,hy+130,-640 if not P else -430,yb);q.lineTo(640 if not P else 430,yb);q.cubicTo(480,hy+160,240,hy+70,40,hy-30);q.close()
    c1.drawPath(q,skia.Paint(AntiAlias=True,Shader=grad((0,hy),(0,yb),[C((130,170,184)),C((30,64,80))])));c1.save();c1.clipPath(q,True);r=random.Random(5)
    for i in range(46):
        u=r.random();Y=lerp(hy,yb,u);X=r.uniform(-500,500)*(.3+u);l=20+90*u;dx=((t*20*(.3+u)+i*40)%160)-80;c1.drawLine(X+dx-l,Y,X+dx+l,Y,line((220,240,244),.22,2+3*u))
    c1.restore();fg=pr(x,c[3]-.2,3.5) if len(c)>3 else 0
    for i in range(7):
        u=(i+.5)/7;st=c[2]-1.2+i*.35;p=pr(x,st,1.4);X=lerp(-720,-180,u) if not P else lerp(-370,-130,u);Y=lerp(330,130,u)+(0 if not P else 170);h=lerp(260,120,u)
        cc=mix((255,214,140),(214,226,232),fg)
        g.glow(X,Y-h*.5,h*1.1,cc,.3*p);g.person(X,Y,h,mix((70,60,48),(120,136,144),fg),.92*p);g.orb(X,Y-h*.6,h*.035,p*(1-fg),(255,220,150))
        if fg>0:g.orb(X+(700 if not P else 480)*fg*(.6+u*.3),Y-h*.6-(260+60*i)*fg,h*.05*(1+fg),.8*min(1,fg*2)*(1-.3*fg),(235,240,255))
    y0=-330 if not P else -470
    g.pop(x,.4,"忘却の水",0,y0,96 if not P else 110,(214,236,240),out=c[2]-.6);g.pop(x,c[1]+.3,"プラトン『国家』 エルの物語",0,y0+105,40,DIM,out=c[2]-.4,w='B')
    if len(c)>3:g.pop(x,c[3]+.4,"すべてを忘れて、新しい命へ",0,y0,64 if not P else 60,WHITE)
_im={}
def still(g,path,a,z,fx=.5,fy=.5):
    """静止画を画面いっぱいに。z=拡大率、fx,fy=寄る中心(0-1)"""
    if path not in _im:_im[path]=skia.Image.open(path)
    im=_im[path];w,h=im.width(),im.height();k=max(g.W/w,g.H/h)*z;W,H=w*k,h*k
    g.c.drawImageRect(im,skia.Rect.MakeXYWH(g.L-(W-g.W)*fx,g.T-(H-g.H)*fy,W,H),skia.SamplingOptions(skia.CubicResampler.Mitchell()),skia.Paint(Alphaf=a))
def crone(g,x,y,h,a):
    g.glow(x+40,y-h*.55,h*.7,(255,180,110),.22*a);q=skia.Path();q.moveTo(x-h*.34,y);q.cubicTo(x-h*.4,y-h*.5,x-h*.3,y-h*.8,x-h*.02,y-h*.94);q.cubicTo(x+h*.12,y-h,x+h*.24,y-h*.9,x+h*.22,y-h*.74);q.cubicTo(x+h*.2,y-h*.62,x+h*.14,y-h*.62,x+h*.14,y-h*.56);q.cubicTo(x+h*.3,y-h*.5,x+h*.42,y-h*.48,x+h*.5,y-h*.5);q.lineTo(x+h*.5,y-h*.42);q.cubicTo(x+h*.4,y-h*.38,x+h*.26,y-h*.36,x+h*.2,y-h*.34);q.cubicTo(x+h*.26,y-h*.2,x+h*.3,y-h*.1,x+h*.32,y);q.close()
    g.c.drawPath(q,fill((40,28,32),a));g.c.drawPath(q,line((190,130,90),.45*a,3));f=skia.Path();f.addOval(skia.Rect.MakeXYWH(x+h*.06,y-h*.89,h*.15,h*.2));g.c.drawPath(f,fill((16,10,14),a))
def s_soup(g,x,c,t):  # 45-51
    g.bg('warm');g.motes(t,.4);a=1-pr(x,c[3]-.4,.8)
    if a>0:
        g.c.drawRect(skia.Rect.MakeXYWH(g.L,g.T,g.W,g.H),fill((6,5,6),a));still(g,'img/mengpo.png',a*pr(x,.2,2.2),1.02+.05*min(1,x/14),.3,.35)
        g.c.drawRect(skia.Rect.MakeXYWH(g.L,g.T,g.W,g.H),skia.Paint(Shader=grad((60,0),(700,0),[C((8,6,6),0),C((8,6,6),.55*a)])))
        g.tx("※中国の民間伝承。諸説あり",g.R-50,g.B-40,24,DIM,a*pr(x,2,1),'g','r')
        g.pop(x,c[1]+.7,"孟婆湯",560,-190,96,GOLD,a);g.pop(x,c[1]+1.1,"もうばとう",560,-275,32,DIM,a,'B');g.pop(x,c[2]+.2,"飲めば、忘れる",560,-70,46,WHITE,a,'B')
    b=pr(x,c[3]-.2,1)*(1-pr(x,c[5]-.4,.8))
    if b>0:
        for X,s,k in((-480,"ギリシャ",0),(480,"中国",.6)):
            p=pr(x,c[3]+k,1)*b
            g.tx(s,X,-250,50,DIM,p)
            if X<0:g.pool(t,X,0,420,(120,190,210),p);g.tx("忘却の川",X,130,48,WHITE,p)
            else:g.bowl(X,-40,240,(150,170,150),t,.8,p,(150,84,44));g.tx("忘却のスープ",X,130,48,WHITE,p)
        g.pop(x,c[4]+.1,"死とは、忘れること",0,290,80,GOLD,b,out=c[5]-.6)
    d=pr(x,c[5]-.2,1.2)
    if d>0:
        e=pr(x,c[6]-.4,1.4);g.glow(0,-20,640,(255,200,110),.35*d);g.plate(t,0,lerp(-10,60,e),lerp(520,430,e),d*(1-.35*e),1);g.pop(x,c[6]+.2,"覚えていさせてください",0,-270,86,(255,234,190))
def s_punish(g,x,c,t):  # 52-54
    g.bg('night');g.sky(t);g.motes(t,.3);g.pop(x,c[1]+.2,"思い出が、それほど大切なら",0,-190,56,DIM,w='B',out=c[2]-.4);g.pop(x,c[1]+2.4,"なぜ魂は、忘れるのか",0,-60,92,WHITE,out=c[2]-.4)
    p=pr(x,c[2],1);g.glow(0,-40,520*p,(120,140,220),.35);g.pop(x,c[2]+.1,"忘れることは、罰なのか",0,-40,104,(255,234,196))
    for i in range(5):
        u=pr(x,.3+i*.3,2);g.orb(-400+i*200,250+18*math.sin(t*.7+i),8,u*(1-.8*pr(x,c[1]+3+i*.35,1.6)))
def s_firsts(g,x,c,t):  # 55-58
    g.bg('night');a=1-pr(x,c[1]-.4,.8);r=random.Random(8)
    if a>0:
        g.person(0,440,430,(20,22,40),a)
        for i in range(22):
            p=pr(x,.2+i*.12,1);X=r.uniform(-820,820);Y=r.uniform(-330,300);X=math.copysign(max(abs(X),620),X) if -260<Y<130 else X;g.photo(3,X,Y,150,['house','hill','table','cup'][i%4],r.uniform(-14,14),p*a*.75,.15)
        g.pop(x,c[0]+1,"すべてを、覚えたまま",0,-80,90,WHITE,a)
    b=pr(x,c[1]-.3,1)*(1-pr(x,c[2]-.4,.8))
    if b>0:
        g.c.saveLayerAlpha(None,int(b*255));g.sunset(t,g.L,g.T,g.W,g.H,hor=.5,pal='dawn',seed=5,sun=.68);g.person(-260,520,420,(24,26,48));f=pr(x,c[1]+1.4,1.6)
        g.c.drawRect(skia.Rect.MakeXYWH(g.L,g.T,g.W,g.H),fill((92,96,108),.5*f));g.tx("初めての、海",260,-270,86,WHITE,1,'K');g.strike(x,c[1]+2,0,-266,360);g.c.restore()
    d=pr(x,c[2]-.2,1)
    if d>0:
        e=pr(x,c[3]-.4,1.5)
        for i in range(8,-1,-1):
            p=pr(x,c[2]+.1+i*.28,.8)*d*(1-e*(i>0)*.3);k=.86**i;col=mix((250,206,170),(40,42,72),min(1,i*.16));off=i*95
            if i==0:col=mix(col,(120,110,130),e)
            for s in((1,-1) if i else (1,)):g.person(s*off-34*k,330-i*10+0,470*k,col,p*(1-i*.09));g.person(s*off+40*k,330-i*10,430*k,col,p*(1-i*.09))
        g.pop(x,c[2]+1.6,"何百回目かの恋",0,-300,80,WHITE,out=c[3]-.4)
        g.pop(x,c[3]+.5,"別れの痛みも、すべて抱えたまま",0,-300,66,PALE)
        rr=random.Random(3)
        if e>0:
            for i in range(60):
                X=rr.uniform(g.L,g.R);Y=((rr.random()*g.H+t*420)%g.H)+g.T;g.c.drawLine(X,Y,X-5,Y+34,line((170,190,230),.28*e,2))
def s_gift(g,x,c,t):  # 59-61
    k=pr(x,c[1]-.2,5);g.bg('night');g.bg('dawn',k);g.sky(t,1-k)
    if k>0:g.sunset(t,g.L,g.T,g.W,g.H,hor=.62,pal='dawn',seed=9,sunr=.1,a=k)
    v=1-pr(x,c[1]-.5,1.2)
    if v>0:g.pool(t,0,140,1100,(130,190,220),v);g.pop(x,.3,"忘却の水",0,-60,70,PALE,v)
    g.pop(x,c[1]+.2,"罰",-300,-250,130,(250,240,235),out=c[2]-.3);g.strike(x,c[1]+1.2,-390,-246,-210,1-pr(x,c[2]-.3,.6));g.pop(x,c[1]+1.7,"贈り物",190,-250,150,(255,250,226),out=c[2]-.3)
    g.pop(x,c[2],"もう一度、世界に驚くために",0,-250,92,(255,252,238));g.person(0,470,240,(44,34,60),k)
def s_cup(g,x,c,t):  # 62-65 / ショート2
    P=g.P;under(g,t);n=len(c);g.glow(0,60,640,(110,180,200),.22);W,Hh=(300,380);xs=[(-330,0),(330,1)] if not P else [(-215,0),(215,1)]
    if P:W,Hh=270,400
    yT=-190;base=yT+Hh
    lead=c[0] if n==4 else -9
    if n==4:g.pop(x,.4,"見逃せない、一節",0,-330,70,GOLD,out=c[1]-.4)
    f1=pr(x,c[-3]+.2,2.4)*.55;f2=pr(x,c[-2]+.3,3)
    for X,k in xs:
        a=pr(x,c[-3]-.3 if k==0 else c[-2]-.4,1)
        if a<=0:continue
        lv=f1 if k==0 else .55*pr(x,c[-2]-.3,1)+.45*f2;h=Hh*lv;q=skia.Path();s=W*.12;q.moveTo(X-W/2,yT);q.lineTo(X-W/2+s,base);q.lineTo(X+W/2-s,base);q.lineTo(X+W/2,yT);q.close()
        g.c.save();g.c.clipPath(q,True);g.c.drawRect(skia.Rect.MakeXYWH(X-W/2,base-h,W,h),skia.Paint(Shader=grad((0,base-h),(0,base),[C((150,214,232),.9*a),C((40,96,126),.9*a)])));g.c.drawOval(skia.Rect.MakeXYWH(X-W/2,base-h-9,W,18),fill((214,244,250),.8*a*min(1,lv*5)));g.c.restore()
        g.c.drawPath(q,line((220,236,240),.8*a,5));y=base-Hh*.55
        for i in range(int(W/22)):g.c.drawLine(X-W/2+i*22,y,X-W/2+i*22+11,y,line(GOLD,.95*a,4))
        if k==0:g.tx("決まった量",X,y-32,34,GOLD,a*pr(x,c[-3]+1,1)*(1-pr(x,c[-1]-.4,.6)))
        z=pr(x,c[-1]-.2,1);g.tx("飲みすぎなかった魂" if k==0 else "飲みすぎた魂",X,base+60,42 if not P else 38,mix(WHITE,GOLD,z) if k==0 else mix(WHITE,DIM,z),a)
        if k==0:g.glow(X,40,420*z,GOLD,.45);g.tx("？",X,-20,120,(255,234,190),z,'K')
        elif f2>.95:
            for i in range(6):g.c.drawCircle(X+(-1)**i*(W/2+6),yT+((t*130+i*66)%Hh),6,fill((170,224,240),.7*a))
def s_dejavu(g,x,c,t):  # 66-69 / ショート2冒頭
    P=g.P;g.bg('dusk');g.c.drawRect(skia.Rect.MakeXYWH(g.L,g.T,g.W,g.H),fill((20,16,44),.45));gy=250 if not P else 430;f=len(c)==4
    r=random.Random(21);xs=[-820,-560,470,760] if not P else [-430,330]
    q=skia.Path();q.moveTo(-1000,gy);
    for i in range(41):q.lineTo(-1000+i*50,gy-150-90*math.sin(i*.35)-40*math.sin(i*.9))
    q.lineTo(1000,gy);q.close();g.c.drawPath(q,fill((58,40,78),.8))
    for i,X in enumerate(xs):g.house(X,gy+20+(i%2)*14,230 if not P else 260,(32,24,46))
    g.ground(gy+10,(20,16,34),1,8);p2=skia.Path();p2.moveTo(-26,gy+6);p2.cubicTo(60,gy+80,-120,gy+140,-250,g.B);p2.lineTo(250,g.B);p2.cubicTo(130,gy+140,120,gy+80,26,gy+6);p2.close();g.c.drawPath(p2,fill((92,70,88)))
    for X,s in((-270 if not P else -200,1),(230 if not P else 170,.8)):
        h=330*s;g.c.drawLine(X,gy+60*s,X,gy+60*s-h,line((18,14,28),1,8*s));fl=.85+.08*math.sin(t*2.1+X);g.glow(X,gy+60*s-h,260*s,(255,206,124),.8*fl);g.c.drawCircle(X,gy+60*s-h,15*s,fill((255,240,200)))
    e=c[2] if f else c[-1];h=270 if not P else 340;g.person(-10,gy+210 if not P else gy+290,h,(14,12,26),pr(x,.1 if not f else c[1]-.3,1.2))
    if f:
        o=pr(x,c[2]-.2,1.4);g.person(130,gy+150,220,(36,28,52),o);g.glow(130,gy+20,260,(255,220,170),.3*o)
        g.pop(x,c[0]+.2,"ここからは、想像です",0,-280,56,WHITE,out=c[1]-.4,w='B');g.pop(x,c[1]+1.6,"なぜか、懐かしい",0,-270,100,(255,238,206),out=c[3]-.5)
    elif x<60:g.pop(x,.15,"初めてなのに、",0,-420,84,WHITE);g.pop(x,.9,"なぜか懐かしい",0,-290,112,(255,232,190))
    if f:
        d=pr(x,c[3]+.4,1.6)
        if d>0:drop(g,t,0,-70+10*math.sin(t),52,d);g.pop(x,c[3]+1.8,"忘却の水の、飲み残し",0,-290,84,(224,242,255))
def drop(g,t,X,Y,s,a):
    g.glow(X,Y,s*6,(150,214,240),.55*a);q=skia.Path();q.moveTo(X,Y-s*1.7);q.cubicTo(X+s*.3,Y-s*.8,X+s,Y-s*.3,X+s,Y+s*.25);q.cubicTo(X+s,Y+s*1.3,X-s,Y+s*1.3,X-s,Y+s*.25);q.cubicTo(X-s,Y-s*.3,X-s*.3,Y-s*.8,X,Y-s*1.7);q.close()
    g.c.drawPath(q,skia.Paint(AntiAlias=True,Shader=grad((X-s,Y-s),(X+s,Y+s),[C((232,250,255),a),C((96,170,210),a)])));g.glow(X+s*.1,Y+s*.3,s*.9,(255,214,140),.9*a)
def s_drop(g,x,c,t):  # ショート2の結び前
    g.bg('night');g.sky(t);k=pr(x,.2,1.6);drop(g,t,0,60+12*math.sin(t),110,k);g.pop(x,c[-1]+1.5,"忘却の水の",0,-420,76,PALE);g.pop(x,c[-1]+2.1,"飲み残し",0,-280,140,(255,236,196))
    for i in range(3):
        u=(t*.2+i/3)%1;g.c.drawOval(skia.Rect.MakeXYWH(-330*u,330-60*u,660*u,120*u),line((180,224,244),.6*(1-u)*k,3))
def s_letgo(g,x,c,t,breath=0):  # 70-74 / ショート1・3
    P=g.P;g.bg('night');g.sky(t);xs=[-480,0,480] if not P else [-290,0,290];y=20 if not P else -60;L=c[1]
    ks=(.1,1.0,1.9)
    for i,(X,s) in enumerate(zip(xs,("お金","家","体"))):
        a=pr(x,.3+i*.3,1)*(1-.8*pr(x,L+ks[i]+.5,1.4))*(1-pr(x,c[2]-.4,1))
        g.c.saveLayerAlpha(None,int(a*255))
        if i==0:
            for j in range(6):o=skia.Rect.MakeXYWH(X-85,y+70-j*26,170,50);g.c.drawOval(o,fill((190,140,60)));g.c.drawOval(skia.Rect.MakeXYWH(X-85,y+62-j*26,170,50),fill((240,200,110)));g.c.drawOval(skia.Rect.MakeXYWH(X-55,y+71-j*26,110,32),line((180,130,50),1,4))
        elif i==1:g.house(X,y+120,190,(70,60,84))
        else:g.person(X,y+120,290,(196,186,180))
        g.c.restore();g.tx(s,X,y+190,46,WHITE,a)
    p=pr(x,c[2]-.2,1.8)
    if p>0:
        cl=c[3] if len(c)>3 else 1e4;q=pr(x,cl,3);z=1+.18*math.sin((t)*2*math.pi/5)*q;g.orb(0,lerp(20,90,q)-(60 if P else 0),lerp(22,34,q)*z,p)
        yy=-270 if not P else -430
        g.pop(x,c[2]+.3,"一つだけ、持って帰れるとしたら" if not P else "思い出は、",0,yy,76 if not P else 84,(255,236,196),out=cl-.3)
        if P:g.pop(x,c[2]+.7,"持って帰れる？" ,0,yy+125,96,(255,236,196),out=cl-.3)
        if cl<1e4:
            g.pop(x,cl+.3,"目を閉じて",0,yy,64 if not P else 90,WHITE,w='B');g.pop(x,(c[4] if len(c)>4 else cl)+1.0,"一つだけ、選んでください",0,yy+(100 if not P else 125),60 if not P else 68,GOLD,w='B')
            if breath:
                b0=breath[0];u=(x-b0)/(breath[1]-b0)
                if 0<u<1:
                    a=min(1,(x-b0),(breath[1]-x));g.c.drawArc(skia.Rect.MakeXYWH(-150,-60-(60 if P else 0),300,300),-90,360*(1-u),False,line(GOLD,.7*a,4))
def s_choice(g,x,c,t):  # 75-77 / ショート3
    P=g.P;g.bg('warm');g.motes(t,.6);p=pr(x,c[1]-.2,1.2);q=pr(x,c[2]-.2,2)
    A=[(-380,-20),(380,-20)] if not P else [(-150,-270),(110,230)];w=430 if not P else 460
    g.photo(t,*A[0],w,'cup',-5,pr(x,.1,1.2)*(1-.65*p)*(1-q))
    g.glow(lerp(A[1][0],0,q),lerp(A[1][1],-40,q),560,(255,200,120),.35*p+.25*q);g.photo(t,lerp(A[1][0],0,q),lerp(A[1][1],-40,q),w*(1+.12*q),'table',4*(1-q),p)
    if P:g.pop(x,c[2]+.8,"魂が、欲しがっていたもの",0,-450,64,(255,232,190))
    else:g.pop(x,c[2]+1,"魂が欲しがっていたもの",0,360,60,(255,232,190))
def s_answer(g,x,c,t):  # 78-80
    P=g.P;g.bg('night');g.sky(t);p=min(1,x/16);y=lerp(260,60,ease(p));g.orb(0,y+(180 if P else 60),26,1)
    if not P:
        g.pop(x,c[0]+.1,"人はなぜ、思い出を欲しがるのか",0,-300,62,DIM,w='B');g.pop(x,c[1]+.2,"いつか忘れてしまうことを",0,-165,84,WHITE);g.pop(x,c[1]+1.9,"魂が、知っているから",0,-45,104,GOLD)
        if len(c)>2:g.pop(x,c[2]+.4,"それでも、ここにいたと言いたいから",0,330,58,(255,240,214))
    else:
        k=c[-1];g.pop(x,k+.2,"思い出が欲しいのは",0,-450,64,DIM,w='B')
        g.pop(x,k+1.6,"いつか忘れることを",0,-310,92,WHITE);g.pop(x,k+3.4,"魂が、",0,-165,120,GOLD);g.pop(x,k+3.8,"知っているから",0,-20,108,GOLD)
def s_end(g,x,c,t):  # 81-83
    g.sunset(t,g.L,g.T,g.W,g.H,hor=.6,sunr=.07,pal='dusk',seed=3);g.person(-520,480,360);d=pr(x,c[1]-.6,2);z=pr(x,c[2]-.4,1.4)
    g.c.drawRect(skia.Rect.MakeXYWH(g.L,g.T,g.W,g.H),fill((6,8,20),.78*d+.1*z));k=pr(x,.6,1.6)
    if z<1:g.c.saveLayerAlpha(None,int(255*(1-z)));phone(g,t,120*(1-d),lerp(700,-10,k),760,430,0,max(0,1-abs(x-3.4)/.35)*.7,pr(x,c[1]+2.0,2));g.c.restore()
    g.pop(x,c[2]+.2,"あなたが選んだ思い出を、",0,-150,64,WHITE);g.pop(x,c[2]+1.2,"コメントで聞かせてください",0,-30,92,GOLD);g.pop(x,c[2]+2.4,"スピバラ⭐ミーピー".replace("⭐","★"),0,190,46,PALE,w='B')
def s_close(g,x,c,t,yt=1,q=("","")):  # ショートの結び
    g.bg('night');g.sky(t);g.motes(t,.5);g.orb(0,430 if yt else 180,20+2*math.sin(t*1.3),1);g.pop(x,.15,q[0],0,-330,84 if len(q[0])<11 else 70,WHITE);g.pop(x,.8,q[1],0,-190,96 if len(q[1])<9 else 78,(255,232,184))
    if yt:
        b=.65+.35*math.sin(t*3);k=pr(x,q[2],.8);g.glow(0,60,420,GOLD,.25*k);g.tx("続きは",0,10,60,WHITE,k);g.rect(-330,70,660,130,fill(GOLD,(.75+.25*b)*k),65);g.tx("下のリンクから",0,135,72,(34,24,14),k,'K',sh=0)
        q_=skia.Path();o=14*math.sin(t*3);q_.moveTo(-44,225+o);q_.lineTo(0,268+o);q_.lineTo(44,225+o);g.c.drawPath(q_,line(GOLD,k*b,10))
