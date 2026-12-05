import subprocess, os, re, math, glob, json
from concurrent.futures import ThreadPoolExecutor
FPS=24; XF=0.4
rows=[l.rstrip('\n').split('\t') for l in open('script.tsv',encoding='utf-8') if l.strip()]
def dur(f): return float(subprocess.run(['ffprobe','-v','quiet','-show_entries','format=duration','-of','csv=p=0',f],capture_output=True,text=True).stdout)
# timeline (same as build.py)
t=0; prev=None; rs=[]
for i,(k,s,x) in enumerate(rows):
    if prev is not None: t+= 1.2 if k!=prev else 0.7
    prev=k
    d=float(x) if s=='—' else dur(f'proc/l{i:03d}.wav')
    rs.append((k,t,t+d)); t+=d
TOTAL=t
koma={}
for k,a,b in rs: koma.setdefault(k,[]).append(a)
keys=sorted(koma,key=int)
span={k:(koma[k][0], koma[keys[j+1]][0] if j+1<len(keys) else TOTAL) for j,k in enumerate(keys)}
imgs={}
for f in sorted(glob.glob('panels/img/*.jpg')):
    m=re.match(r'(\d+)([a-z]?)_',os.path.basename(f)); imgs.setdefault(m.group(1),[]).append(f)
shots=[]
for k in keys:
    a,b=span[k]; L=imgs[k]; n=len(L); cands=koma[k][1:]
    cuts=[a]
    for j in range(1,n):
        ideal=a+j*(b-a)/n
        c=[x-0.35 for x in cands if x-0.35>cuts[-1]+1.5 and x-0.35<b-1.5]
        cuts.append(min(c,key=lambda x:abs(x-ideal)) if c else ideal)
    cuts.append(b)
    for j,f in enumerate(L): shots.append((f,cuts[j],cuts[j+1]))
json.dump(shots,open('shots.json','w'),ensure_ascii=False,indent=0)
os.makedirs('clips',exist_ok=True)
def render(idx):
    f,a,b=shots[idx]; d=(b-a)+(XF if idx<len(shots)-1 else 0)
    N=math.ceil(d*FPS)
    zin= idx%2==0
    z=f"'1.0+0.08*on/{N}'" if zin else f"'1.08-0.08*on/{N}'"
    # gentle horizontal drift alternating direction
    dx= 1 if (idx//2)%2==0 else -1
    x=f"'iw/2-(iw/zoom/2)+{dx}*on/{N}*iw*0.015'"
    vf=f"scale=3840:2160,zoompan=z={z}:x={x}:y='ih/2-(ih/zoom/2)':d={N}:s=1920x1080:fps={FPS},format=yuv420p"
    out=f'clips/{idx:03d}.mp4'
    if os.path.exists(out): return out
    subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-i',f,'-vf',vf,'-frames:v',str(N),'-c:v','libx264','-crf','18','-preset','fast',out],check=True)
    return out
with ThreadPoolExecutor(4) as ex: clips=list(ex.map(render,range(len(shots))))
# xfade chain
inp=[]; 
for c in clips: inp+=['-i',c]
fc=[]; last='[0:v]'; off=0
for i in range(1,len(clips)):
    off+= shots[i-1][2]-shots[i-1][1]
    out=f'[v{i}]'
    fc.append(f'{last}[{i}:v]xfade=transition=fade:duration={XF}:offset={off:.3f}{out}'); last=out
fc.append(f'{last}fade=t=in:st=0:d=1.0,fade=t=out:st={TOTAL-3.5:.3f}:d=3.0:color=white[vout]')
subprocess.run(['ffmpeg','-v','error','-y',*inp,'-i','narration_full.mp3','-filter_complex',';'.join(fc),
  '-map','[vout]','-map',f'{len(clips)}:a','-t',f'{TOTAL:.3f}','-c:v','libx264','-crf','19','-preset','medium','-r',str(FPS),
  '-c:a','aac','-b:a','192k','-ar','48000','-ac','2','main.mp4'],check=True)
print('TOTAL',TOTAL,'shots',len(shots),'main',dur('main.mp4'))
