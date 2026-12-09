"""lines/NNN.mp3 をトリム・音量調整してつなぎ、narration_full.mp3 / subtitles.srt / shakuhyou.tsv を作る。
使い方: script.tsv のあるフォルダで python build_narration.py（proc/ を作業用に使う）"""
import os; os.makedirs("proc", exist_ok=True)
import subprocess, re, json
rows=[l.rstrip('\n').split('\t') for l in open('script.tsv',encoding='utf-8') if l.strip()]
SR=44100
def dur(f):
    return float(subprocess.run(['ffprobe','-v','quiet','-show_entries','format=duration','-of','csv=p=0',f],capture_output=True,text=True).stdout)
def silence(sec,out):
    subprocess.run(['ffmpeg','-y','-v','quiet','-f','lavfi','-i',f'anullsrc=r={SR}:cl=mono','-t',f'{sec}','-c:a','pcm_s16le',out])
GAP_LINE=0.7; GAP_KOMA=1.2
parts=[]; t=0.0; koma={}; subs=[]; prev=None
for i,(k,s,txt) in enumerate(rows):
    if prev is not None:
        g=GAP_KOMA if k!=prev else GAP_LINE
        silence(g,f'proc/g{i:03d}.wav'); parts.append(f'proc/g{i:03d}.wav')
        koma[prev]=koma.get(prev,0)+g if k==prev else koma.get(prev,0)
        if k!=prev: koma[prev]+=g  # trailing gap belongs to previous koma
        t+=g
    prev=k
    if s=='—':
        out=f'proc/p{i:03d}.wav'; silence(float(txt),out); d=float(txt)
    else:
        out=f'proc/l{i:03d}.wav'
        # trim leading/trailing silence, normalize loudness
        subprocess.run(['ffmpeg','-y','-v','quiet','-i',f'lines/{i:03d}.mp3','-af',
          'silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.08,areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.15,areverse,loudnorm=I=-18:TP=-2:LRA=11',
          '-ar',str(SR),'-ac','1','-c:a','pcm_s16le',out])
        d=dur(out)
        subs.append((t,t+d,s,re.sub(r'\[[^]]*\]\s*','',txt).strip()))
    parts.append(out); koma[k]=koma.get(k,0)+d; t+=d
open('proc/list.txt','w').write(''.join(f"file '{p.split('/')[-1]}'\n" for p in parts))
subprocess.run(['ffmpeg','-y','-v','quiet','-f','concat','-safe','0','-i','proc/list.txt','-c:a','libmp3lame','-b:a','192k','narration_full.mp3'])
def ts(x):
    h=int(x//3600); m=int(x%3600//60); s=x%60
    return f'{h:02d}:{m:02d}:{int(s):02d},{int(round((s-int(s))*1000))%1000:03d}'
with open('subtitles.srt','w',encoding='utf-8') as f:
    for n,(a,b,s,x) in enumerate(subs,1):
        f.write(f'{n}\n{ts(a)} --> {ts(b)}\n{x}\n\n')
# 尺表
start=0; lines=['コマ\t開始\t秒数']
for k in sorted(koma,key=int):
    lines.append(f'#{k}\t{int(start//60)}:{start%60:05.2f}\t{koma[k]:.1f}'); start+=koma[k]
open('shakuhyou.tsv','w',encoding='utf-8').write('\n'.join(lines)+'\n')
print('total',t, dur('narration_full.mp3'))
