import json,subprocess
from concurrent.futures import ThreadPoolExecutor
T={
'night':(196000,"Cinematic underscore for a Japanese emotional drama, late night inside a taxi in rainy Tokyo. Sparse, melancholic solo piano in a minor key, slow tempo around 60 BPM, soft felt piano, lots of space and silence between phrases, subtle warm ambient pad and distant soft rain texture. Introspective and lonely, a tired man's regret. Around the two-minute mark, add low sustained cello drones and a quiet pulsing tension that slowly grows, ending in an unresolved, held tense chord. Instrumental only, no drums, no vocals, mixed quietly to sit under dialogue."),
'letter':(140000,"Cinematic emotional underscore for a Japanese tearjerker drama, a son reading his late mother's handwritten notebook. Starts almost silent with a single soft piano note and a faint string pad, very slow and fragile. Gradually builds: gentle piano melody joined by warm strings (violins, viola, cello), swelling slowly into a heartfelt, cathartic emotional climax with full strings and piano around 100 to 120 seconds in, then softly resolving and fading into a tender, quiet ending. Major-minor bittersweet harmony, around 66 BPM. Instrumental only, no drums, no vocals."),
'dawn':(82000,"Cinematic underscore for the final scene of a Japanese drama, sunrise over Tokyo, a man decides to stop running and start again. Warm, hopeful, gentle solo piano in a major key with soft sustained strings, slow and steady around 70 BPM, quietly uplifting with a sense of resolve and morning light, ending on a calm, resolved chord with a gentle fade. Instrumental only, no drums, no vocals."),
}
def g(k):
    ms,p=T[k]
    r=subprocess.run(['curl','-sS','-o',f'{k}.mp3','-w','%{http_code}','-X','POST','https://api.elevenlabs.io/v1/music?output_format=mp3_44100_192','-H','xi-api-key: dummy','-H','Content-Type: application/json','-d',json.dumps({'prompt':p,'music_length_ms':ms,'force_instrumental':True})],capture_output=True,text=True)
    print(k,r.stdout,r.stderr,flush=True)
with ThreadPoolExecutor(3) as ex: list(ex.map(g,T))
