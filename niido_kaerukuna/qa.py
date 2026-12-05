import subprocess, numpy as np, re, sys, difflib
from faster_whisper import WhisperModel
m=WhisperModel('small',device='cpu',compute_type='int8')
rows=[l.rstrip('\n').split('\t') for l in open('script.tsv',encoding='utf-8') if l.strip()]
def load(f):
    raw=subprocess.run(['ffmpeg','-v','quiet','-i',f,'-f','s16le','-ac','1','-ar','16000','-'],capture_output=True).stdout
    return np.frombuffer(raw,np.int16).astype(np.float32)/32768
norm=lambda s: re.sub(r'[\s、。…？！?!,.「」]','',re.sub(r'\[[^]]*\]','',s))
only=set(sys.argv[1:])
for i,(k,s,t) in enumerate(rows):
    if s=='—' or (only and f'{i:03d}' not in only): continue
    a=load(f'lines/{i:03d}.mp3')
    segs,_=m.transcribe(a,language='ja',beam_size=5)
    h=''.join(x.text for x in segs)
    r=difflib.SequenceMatcher(None,norm(t),norm(h)).ratio()
    print(f'{i:03d}\t#{k}\t{s}\t{len(a)/16000:.1f}s\t{r:.2f}\t{norm(t)}\t{norm(h)}',flush=True)
