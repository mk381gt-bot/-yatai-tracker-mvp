import numpy as np,json,subprocess,wave
T=json.load(open('out/timing.json'));sr=48000
CH=[[45,52,57,60,64,71],[41,48,57,60,64,67],[48,55,60,64,67,74],[43,50,55,59,64,69]]
def pad(D,sh):
    n=int(D*sr);o=np.zeros((n,2),np.float32);seg=14.;rng=np.random.default_rng(1);k=0;t0=0
    while t0<D:
        a=int(t0*sr);L=min(n-a,int((seg+6)*sr));t=np.arange(L)/sr;env=np.clip(t/5,0,1)*np.clip((seg+6-t)/6,0,1);env=env*env*(3-2*env)
        for m in CH[(k+sh)%4]:
            f=440*2**((m-69)/12);am=.9 if m<56 else .5
            for d,p in((-.0016,0),(.0016,1)):
                ph=rng.uniform(0,6.28);w=np.sin(6.28318*f*(1+d)*t+ph)+.22*np.sin(12.56637*f*(1+d)*t+ph)+.06*np.sin(18.8496*f*t)
                w*=env*am*(.8+.2*np.sin(6.28*.09*t+ph));o[a:a+L,p]+=w*.7;o[a:a+L,1-p]+=w*.3
        r=np.random.default_rng(k+9)
        for j in range(3):  # 遠い鈴
            s0=int((r.uniform(2,seg-1))*sr)+a;l=min(n-s0,5*sr)
            if l>0:
                tt=np.arange(l)/sr;f=440*2**((CH[(k+sh)%4][r.integers(3,6)]+12-69)/12);b=(np.sin(6.28318*f*tt)+.3*np.sin(6.28318*f*2.76*tt)*np.exp(-tt*3))*np.exp(-tt*1.1)*np.clip(tt/.02,0,1)*.55;g=r.uniform(.25,.75);o[s0:s0+l,0]+=b*g;o[s0:s0+l,1]+=b*(1-g)
        t0+=seg;k+=1
    f=np.clip(np.arange(n)/sr/2,0,1)*np.clip((n-np.arange(n))/sr/2.5,0,1);o*=f[:,None];return o/np.abs(o).max()*.5
for i,(k,v) in enumerate(T.items()):
    o=pad(v['total'],i//2);w=wave.open(f'bgm_{k}.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((o*32767).astype('<i2').tobytes());w.close()
    subprocess.run(['ffmpeg','-v','error','-y','-i',f'out/{k}.mp3','-i',f'bgm_{k}.wav','-filter_complex','[1]aecho=.8:.6:90|170:.35|.25,loudnorm=I=-33:TP=-8,aresample=48000[b];[0]aresample=48000,aformat=channel_layouts=stereo[v];[v][b]amix=inputs=2:normalize=0:duration=first,volume=2.2dB,alimiter=limit=.84:level=0[o]','-map','[o]','-c:a','aac','-b:a','160k',f'mix_{k}.m4a'],check=True)
