import json,subprocess
D=json.load(open('lines.json'));T={}
LONGB=("記憶、でした。","どうか私に","ここから先は、私の想像です","ここからは、私の想像です","いつか忘れてしまうことを","人はなぜ、思い出を欲しがるのか。","人が思い出を欲しがるのは","もう一度、世界に驚く")
def run(name,items,ending):
    t=.5;tl=[];inp=[];fl=[]
    for x in items:
        if 'pause' in x: t+=x['pause'];continue
        if tl: t+= 2.0 if x['chapter_start'] else 1.1 if x['text'].startswith(LONGB) else (.6 if name.startswith('long') else .4)
        n=len(tl);inp+=['-i',x['file']];fl.append(f"[{n}]aresample=48000,adelay={int(t*1000)}:all=1[a{n}]")
        tl.append({"start":round(t,3),"end":round(t+x['dur'],3),"text":x['text']});t+=x['dur']
    N=len(tl);total=t+(3 if name=='long' else 1.2)
    fc=';'.join(fl)+';'+''.join(f'[a{i}]' for i in range(N))+f"amix=inputs={N}:normalize=0:duration=longest,loudnorm=I=-16:TP=-1.5,aresample=48000,apad=whole_dur={total}[o]"
    subprocess.run(['ffmpeg','-v','error','-y',*inp,'-filter_complex',fc,'-map','[o]','-t',str(total),'-b:a','160k',f'out/{name}.mp3'],check=True)
    T[name]={"total":round(total,2),"lines":tl};print(name,round(total,1),'s')
import os;os.makedirs('out',exist_ok=True)
run('long',D['long'],1)
for n in '123':
    s=D['short'+n]
    run(f'short{n}_youtube',s[:-1],1); run(f'short{n}_insta',s[:-2]+s[-1:],1)
json.dump(T,open('out/timing.json','w'),ensure_ascii=False,indent=1)
