import re,json,subprocess,os,sys
P=[("薄い金の板","うすい、きんのいた"),("死んだあと、どの道を行き","しんだあと。どの道をいき"),("私は、母なる大地と、","わたしは、母なる大地と、"),("考えの足りない者","考えのたりないもの"),("金の板","きんのいた"),("薄い金の","薄いきんの"),("孟婆という","もうばという"),("何百回目","なんびゃっかいめ"),("明日の朝","あしたの朝"),("なぜ私たち","なぜわたしたち"),("私","わたし"),("今日も","きょうも"),("糸杉","いとすぎ"),("前の人生","まえの人生"),("前のこと","まえのこと"),("新しい命","新しいいのち"),("どの道を行き","どの道をいき"),("どこへ行く","どこへいく"),("何を守れ","なにを守れ"),("何を持","なにを持"),("天の子","てんの子"),("夕飯","ゆうはん"),("老婆","ろうば"),("心が動いた","こころが動いた"),("体","からだ")]
def tts(t):
    for a,b in P:t=t.replace(a,b)
    return t
md=open([f for f in os.listdir('.') if f.endswith('_台本.md')][0]).read()
L,S=md.split('\n---\n')[:2]
sets={}
cur=[]
for ch in L.split('\n## ')[1:]:
    ls=[l for l in ch.split('\n')[1:] if l.strip()]
    for i,l in enumerate(ls): cur.append((l,i==0))
sets['long']=cur
for n,s in enumerate(S.split('\n## ')[1:],1):
    ls=[l for l in s.split('\n')[1:] if l.strip()]
    sets[f'short{n}']=[(re.sub(r'^\*\*.*?\*\* ','',l),False) for l in ls]
VO="nZyvxotzaGDEPIaigNEe";out={}
for k,ls in sets.items():
    os.makedirs('vo/'+k,exist_ok=True);r=[];i=0
    for t,first in ls:
        if t.startswith('（'): r.append({"pause":15 if '15' in t else 3});continue
        i+=1;f=f"vo/{k}/{i:02d}.mp3"
        for a in range(3):
            if os.path.exists(f) and open(f,'rb').read(1)!=b'{':break
            subprocess.run(["curl","-s","-o",f,"-X","POST",f"https://api.elevenlabs.io/v1/text-to-speech/{VO}?output_format=mp3_44100_128","-H","xi-api-key: dummy","-H","Content-Type: application/json","-d",json.dumps({"text":tts(t),"model_id":"eleven_v4","voice_settings":{"stability":.55,"similarity_boost":.75,"style":.15,"speed":.95}})])
        if open(f,'rb').read(1)==b'{': sys.exit(open(f).read()[:300])
        d=float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f],capture_output=True,text=True).stdout)
        r.append({"text":t,"file":f,"dur":d,"chapter_start":first})
    out[k]=r;print(k,i,round(sum(x.get('dur',0) for x in r),1),flush=True)
json.dump(out,open('lines.json','w'),ensure_ascii=False,indent=1)
