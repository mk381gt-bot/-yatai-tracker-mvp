import sys, importlib.util, math
from PIL import Image
sys.argv=['render.py','x']
spec=importlib.util.spec_from_file_location('r','render.py'); r=importlib.util.module_from_spec(spec); spec.loader.exec_module(r)
ts=[max(a+0.1,b-1.2) for a,b,bg,fn in r.SC]
ts=sorted(set(round(x,1) for x in ts))
per=int(sys.argv[2]) if len(sys.argv)>2 else 12
for g in range(0,len(ts),per):
    sub=ts[g:g+per]; S=Image.new('RGB',(1920,math.ceil(len(sub)/3)*360))
    for k,t in enumerate(sub):
        S.paste(r.frame(t).resize((640,360)),((k%3)*640,(k//3)*360))
    S.save(f'prev/sheet_{g//per:02d}.png'); print(g//per, sub)
