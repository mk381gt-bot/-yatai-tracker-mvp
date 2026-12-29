import sys,json,subprocess
from kit import *
import scenes as S
T=json.load(open('out/timing.json'))
name=sys.argv[1];P=name!='long';W,H=(1080,1920) if P else (1920,1080);FPS=30
LN=T[name]['lines'];TOT=T[name]['total'];st=lambda i:LN[i-1]['start'];en=lambda i:LN[i-1]['end']
yt=name.endswith('youtube');n=name[5] if P else ''
if not P:
    SC=[(S.s_camera,1,4),(S.s_plate,5,9),(S.s_memory,10,12),(S.mirror,13,18),(S.s_nost,19,23),(S.s_shape,24,30),(S.s_guide,31,40),(S.s_lethe,41,44),(S.s_soup,45,51),(S.s_punish,52,54),(S.s_firsts,55,58),(S.s_gift,59,61),(S.s_cup,62,65),(S.s_dejavu,66,69),(S.s_letgo,70,74),(S.s_choice,75,77),(S.s_answer,78,80),(S.s_end,81,83)]
    CH={1:"なぜ、残したがるのか",13:"思い出は、何のためにあるのか",31:"死んだら、記憶はどこへ行くのか",52:"忘れることは、罰なのか",70:"あなたは、何を持って帰るのか"}
    NOCAP={12,49,61,79,80,83}
else:
    SC={'1':[(S.s_camera,1,1),(S.s_plate,2,3),(S.s_guide,4,7),(S.s_letgo,8,9),(S.s_answer,10,10),(S.s_close,11,11)],
        '2':[(S.s_dejavu,1,2),(S.s_lethe,3,5),(S.s_cup,6,8),(S.s_drop,9,10),(S.s_close,11,11)],
        '3':[(S.s_letgo,1,4),(S.s_choice,5,7),(S.s_answer,8,8),(S.s_close,9,9)]}[n]
    CH={};NOCAP=set()
    CL={'1':(("忘れることは、","罰なのか？",2.3),("あなたなら、","どの思い出？")),'2':(("魂はなぜ、","忘れるのか？",2.9),("あなたの懐かしい場所は、","どこですか？")),'3':(("二千四百年前の人も、","同じことを願った",3.3),("選んだ思い出を、","聞かせてください"))}[n][0 if yt else 1]
    HD="人はなぜ、思い出を欲しがるのか"
g=G(W,H)
B=[0]+[st(a)-(.7 if not a in CH else .1) for f,a,b in SC[1:]]+[TOT+1]
def cues(f,a,b,s):
    c=[st(i)-s for i in range(a,b+1)]
    if P:
        if f is S.s_camera:c=[0,0,1.7,99]
        if f is S.s_guide:c=[-9,-.2,.3,c[0]+1.6,c[1]-.2]+[99]*5
        if f is S.s_letgo and n=='1':c=[c[0]-.0,c[0],c[1]]
        if f is S.s_cup:c=[c[0],c[1],c[2]]
        if f is S.s_letgo and n=='3':c=[c[0],c[1],c[2],c[3]]
        if f is S.s_lethe:c=[c[0],c[0],c[1],c[2]]
    return c
def split(s):
    if not P:
        if len(s)<=25:return[s]
        m=len(s)/2;i=min([i for i,ch in enumerate(s[:-1]) if ch in '、。'] or [int(m)],key=lambda i:abs(i-m));return[s[:i+1],s[i+1:]]
    out=[]
    for o in [z for z in s.replace('。','。|').split('|') if z]:
        while len(o)>19:
            n=-(-len(o)//19);m=len(o)/n;k=min([i for i in range(3,len(o)-2) if o[i-1] in 'はがをにでと、' and o[i] not in '、。はもの'] or [int(m)],key=lambda i:abs(i-m)-(3 if o[i-1]=='、' else 0)+(50 if i>20 else 0))
            out.append(o[:k]);o=o[k:]
        out.append(o)
    return out
CAPS=[split(l['text']) for l in LN]
def frame(t):
    c=g.c;c.save();c.clear(skia.ColorBLACK);c.translate(g.cx,g.cy)
    for i,(f,a,b) in enumerate(SC):
        s,e=B[i],B[i+1]+.9
        if not s<=t<e:continue
        al=ease((t-s)/.9) if i else 1;x=t-s;k={}
        if f is S.s_letgo:
            if not P:k['breath']=(en(74)-s+.5,st(75)-s-.6)
            elif n=='3':k['breath']=(en(4)-s+.05,st(5)-s-.1)
        if f is S.s_close:k=dict(yt=yt,q=CL)
        if al<1:c.saveLayerAlpha(None,int(al*255))
        else:c.save()
        f(g,x,cues(f,a,b,s),t,**k);c.restore()
    c.restore();g.cxs=0
    # 章見出し（原点は左上）
    lx,ly=g.L,g.T
    def T_(s,x,y,*a,**k):g.tx(s,x,y,*a,**k)
    for q,(li,ti) in enumerate(CH.items()):
        nx=[k for k in CH if k>li];e=st(nx[0])-1.8 if nx else st(81)
        if li>1:
            a0=en(li-1)+.1;a=min(pr(t,a0,.45),1-pr(t,st(li)+.25,.5))
            if a>0:
                c.drawRect(skia.Rect.MakeXYWH(0,0,W,H),fill((8,10,24),a));T_("第"+"一二三四五"[q]+"章",W/2,430,44,GOLD,a,'B');T_(ti,W/2,540,84,WHITE,a,'K')
        a=min(pr(t,(st(li)+1.5 if li>1 else 10),1),1-pr(t,e,.5))*.8
        T_(ti,60,52,30,WHITE,a,'B','l')
    if P:
        a=min(pr(t,st(2),.6),1-pr(t,TOT-.8,.5))*.85
        if not(n=='1' and t<3):T_(HD,W/2,170,38,WHITE,a,'B')
    if yt:  # 左横の誘導（点滅）
        a=pr(t,1.5,.8)*(.45+.55*(.5+.5*math.sin(t*2*math.pi/1.6)))*(1-pr(t,LN[-1]['start'],.5))
        g.rect(22,560,74,560,fill((10,10,20),.55*a),37);g.rect(22,560,74,560,line(GOLD,a,3),37)
        for i,ch in enumerate("本編は下のリンクから"):
            if ch!='ー':T_(ch,59,592+i*52+(12 if i>2 else 0),40,GOLD,a,'G')
    for i,l in enumerate(LN,1):
        if i in NOCAP or not l['start']-.15<=t<=l['end']+.3:continue
        a=min(pr(t,l['start']-.15,.25),1-pr(t,l['end']+.05,.25));R=CAPS[i-1];sz=44 if not P else 47;lh=sz*1.42;y=(H-70-lh*(len(R)-1)) if not P else 1400-lh*(len(R)-1)/2
        m=max(font('G',sz).measureText(r) for r in R)
        if not P:g.rect(W/2-m/2-34,y-sz*.85,m+68,lh*(len(R)-1)+sz*1.75,fill((6,8,16),.42*a,MaskFilter=blur(10)),16)
        for k,r in enumerate(R):
            f=font('G',sz);mm=f.measureText(r);X=W/2-mm/2;Y=y+k*lh+sz*.36;c.drawString(r,X,Y,f,line((0,0,0),.75*a,8));c.drawString(r,X,Y,f,fill(WHITE,a))
    k=min(pr(t,-.35,.7),1-pr(t,TOT-.9,.9))
    if k<1:c.drawRect(skia.Rect.MakeXYWH(0,0,W,H),fill((0,0,0),1-k))
    return g.arr
if sys.argv[2]=='sheet':
    from PIL import Image
    ts=[float(v) for v in sys.argv[3].split(',')];tw=480 if not P else 270;th=tw*H//W;co=4 if not P else 7
    sh=Image.new('RGB',(tw*co,th*(-(-len(ts)//co))))
    for i,t in enumerate(ts):sh.paste(Image.fromarray(frame(t)).convert('RGB').resize((tw,th),3),(i%co*tw,i//co*th))
    sh.save(sys.argv[4])
else:
    a,b=int(sys.argv[2]),int(sys.argv[3]);N=int(TOT*FPS);a=min(a,N);b=min(b,N)
    p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgba','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-threads','1','-preset','veryfast','-crf','20','-pix_fmt','yuv420p',sys.argv[4]],stdin=subprocess.PIPE)
    for i in range(a,b):p.stdin.write(frame(i/FPS).tobytes())
    p.stdin.close();sys.exit(p.wait())
