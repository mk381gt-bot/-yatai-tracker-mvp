"""script.tsv の各行を ElevenLabs (eleven_v4) で lines/NNN.mp3 に生成する。
使い方: python tts_gen.py script.tsv voices.json [NNN ...]
  voices.json 例: {"誠N": "<voice_id>", "誠": "<voice_id>", "母": "<voice_id>"}
  NNN を渡すとその行だけ作り直す。渡さなければ未生成の行だけ作る。
API キーはプロキシが付けるので xi-api-key はダミーでよい。"""
import json, subprocess, sys, os
from concurrent.futures import ThreadPoolExecutor
script, vfile, *only = sys.argv[1:]
V = json.load(open(vfile, encoding="utf-8"))
rows = [l.rstrip("\n").split("\t") for l in open(script, encoding="utf-8") if l.strip()]
os.makedirs("lines", exist_ok=True)
only = set(only)
def gen(i):
    k, s, t = rows[i]
    if s == "—": return
    out = f"lines/{i:03d}.mp3"
    if only and f"{i:03d}" not in only: return
    if not only and os.path.exists(out): return
    body = json.dumps({"text": t, "model_id": "eleven_v4"})
    r = subprocess.run(["curl", "-sS", "-o", out, "-w", "%{http_code}", "-X", "POST",
        f"https://api.elevenlabs.io/v1/text-to-speech/{V[s]}?output_format=mp3_44100_128",
        "-H", "xi-api-key: dummy", "-H", "Content-Type: application/json", "-d", body],
        capture_output=True, text=True)
    print(i, s, r.stdout, r.stderr.strip(), flush=True)
with ThreadPoolExecutor(4) as ex: list(ex.map(gen, range(len(rows))))
