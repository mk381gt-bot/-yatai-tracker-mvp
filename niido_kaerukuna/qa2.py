import subprocess, numpy as np, sys
from faster_whisper import WhisperModel
m=WhisperModel('medium',device='cpu',compute_type='int8')
def load(f):
    raw=subprocess.run(['ffmpeg','-v','quiet','-i',f,'-f','s16le','-ac','1','-ar','16000','-'],capture_output=True).stdout
    return np.frombuffer(raw,np.int16).astype(np.float32)/32768
for i in sys.argv[1:]:
    segs,_=m.transcribe(load(f'lines/{i}.mp3'),language='ja',beam_size=5)
    print(i,''.join(x.text for x in segs),flush=True)
