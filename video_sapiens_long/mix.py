import json,subprocess,sys
tm=json.load(open("timing.json")); T=tm["T"]; TOT=tm["TOTAL"]; N=len(T)
args=["ffmpeg","-y","-loglevel","error"]
for i in range(N): args+=["-i",f"vo/{i+1:02d}.mp3"]
args+=["-f","lavfi","-i",f"anoisesrc=color=brown:amplitude=0.5:d={TOT}","-f","lavfi","-i",f"sine=frequency=55:d={TOT}","-f","lavfi","-i",f"sine=frequency=82.5:d={TOT}"]
fc=[f"[{i}:a]aresample=48000,adelay={int(T[i]*1000)}|{int(T[i]*1000)},apad[v{i}]" for i in range(N)]
fc.append("".join(f"[v{i}]" for i in range(N))+f"amix=inputs={N}:normalize=0:duration=longest,atrim=0:{TOT}[vo]")
fc.append(f"[{N}:a]lowpass=f=380,volume=0.10,aresample=48000[n]")
fc.append(f"[{N+1}:a][{N+2}:a]amix=inputs=2,tremolo=f=0.15:d=0.5,volume=0.10,aresample=48000[d]")
fc.append(f"[n][d]amix=inputs=2:normalize=0,afade=t=in:d=2,afade=t=out:st={TOT-3}:d=3,pan=stereo|c0=c0|c1=c0[amb]")
fc.append("[vo]pan=stereo|c0=c0|c1=c0[vos];[vos][amb]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[out]")
args+=["-filter_complex",";".join(fc),"-map","[out]","-t",str(TOT),"-c:a","pcm_s16le","mix.wav"]
subprocess.run(args,check=True)
