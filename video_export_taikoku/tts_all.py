import json,subprocess,os,sys
L=json.load(open('lines.json')); os.makedirs('vo',exist_ok=True)
V={'M':'fiSaqrIz7Hb0ib2vfFex','Y':'H8DVt3f8QiHwZ0gHOhPW'}
for x in L:
    f=f"vo/{x['i']:03d}.mp3"
    if os.path.exists(f) and os.path.getsize(f)>1000 and open(f,'rb').read(1)!=b'{': continue
    for a in range(4):
        body=json.dumps({"text":x['text'],"model_id":"eleven_v4","voice_settings":{"stability":0.55,"similarity_boost":0.75,"style":0.15,"speed":1.0}})
        subprocess.run(["curl","-s","-o",f,"-X","POST",f"https://api.elevenlabs.io/v1/text-to-speech/{V[x['sp']]}?output_format=mp3_44100_128","-H","xi-api-key: dummy","-H","Content-Type: application/json","-d",body])
        if os.path.getsize(f)>1000 and open(f,'rb').read(1)!=b'{': break
        print('retry',x['i'],open(f,'rb').read()[:200],flush=True)
    print(x['i'],flush=True)
print('ALLDONE')
