import shapefile
from kit import *
R=[]
for s in shapefile.Reader('geo/geopandas/datasets/naturalearth_lowres/naturalearth_lowres.shp',encoding='latin-1').iterShapes():
    if s.shapeType==0 or s.bbox[2]<4 or s.bbox[0]>32 or s.bbox[3]<31 or s.bbox[1]>49:continue
    ps=list(s.parts)+[len(s.points)]
    for a,b in zip(ps,ps[1:]):R.append(s.points[a:b])
K=88;X0,Y0=18.2,39.6
def xy(lo,la):return((lo-X0)*K*.77,-(la-Y0)*K)
Q=[]
for r in R:
    q=skia.Path();q.moveTo(*xy(*r[0]));[q.lineTo(*xy(*p)) for p in r[1:]];q.close();Q.append(q)
def draw(g,x,a):
    g.c.saveLayerAlpha(None,int(a*255));g.bg('night');g.c.save();z=1+.04*min(1,max(0,x)/6);g.c.scale(z,z)
    for q in Q:g.c.drawPath(q,fill((92,78,62)));g.c.drawPath(q,line((200,170,120),.6,2))
    px,py=xy(16.1,38.68);p=pr(x,1.2,1);g.glow(px,py,150*p,GOLD,.9);g.c.drawCircle(px,py,11*p,fill((255,236,180)))
    for i in range(2):
        u=(x*.4+i/2)%1;g.c.drawCircle(px,py,12+70*u,line(GOLD,.7*(1-u)*p,3))
    g.tx("ヒッポニオン",px-36,py-8,44,(255,236,190),p,'B','r');g.tx("（現在のヴィボ・ヴァレンツィア）",px-36,py+42,26,WHITE,p,'g','r');X,Y=xy(22.3,39.4);g.tx("ギリシャ",X,Y,40,PALE,pr(x,3,1));X,Y=xy(14.6,41.6);g.tx("イタリア",X,Y,40,PALE,pr(x,.6,1))
    g.c.restore();g.c.restore()
