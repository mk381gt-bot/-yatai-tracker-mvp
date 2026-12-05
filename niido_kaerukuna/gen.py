import csv, json, subprocess, sys, os
from concurrent.futures import ThreadPoolExecutor
V={'誠N':'aeFr7JZaVm2rwnkGfuP3','誠':'aeFr7JZaVm2rwnkGfuP3','母':'xE6NbKmUvY3BhBzNAYsV','沙耶':'5I5dvUIAoHkJi5p41hL1'}
rows=[l.rstrip('\n').split('\t') for l in open('script.tsv',encoding='utf-8') if l.strip()]
only=set(sys.argv[1:])
def gen(i):
    k,s,t=rows[i]
    if s=='—': return
    out=f'lines/{i:03d}.mp3'
    if only and f'{i:03d}' not in only: return
    if not only and os.path.exists(out): return
    body=json.dumps({'text':t,'model_id':'eleven_v4'})
    r=subprocess.run(['curl','-sS','-o',out,'-w','%{http_code}','-X','POST',
      f'https://api.elevenlabs.io/v1/text-to-speech/{V[s]}?output_format=mp3_44100_128',
      '-H','xi-api-key: dummy','-H','Content-Type: application/json','-d',body],capture_output=True,text=True)
    print(i,r.stdout,r.stderr.strip(),flush=True)
with ThreadPoolExecutor(4) as ex: list(ex.map(gen,range(len(rows))))
