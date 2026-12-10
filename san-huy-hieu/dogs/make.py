"""Make the dog pictures. Tries several free picture services in turn:
1) Pollinations (Flux) 2) Pollinations (Turbo) 3) AI Horde (anonymous, community GPUs).
Then cuts the background away with rembg. Only missing pictures are made,
unless names are given (e.g. 2_walk 3_sleep) to remake those."""
import json, os, sys, time, io, base64, urllib.parse, urllib.request
from PIL import Image
D = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(D, 'prompts.json')))
only = [a for a in sys.argv[1:] if a]
UA = {'User-Agent': 'thu-phuc-thu-art/1.1'}
NEG = 'text, watermark, logo, frame, multiple dogs, cropped, blurry, deformed, extra legs'

def get(url, data=None, headers=None, timeout=180):
    h = dict(UA); h.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=h)
    return urllib.request.urlopen(req, timeout=timeout).read()

def pollinations(prompt, seed, model):
    q = urllib.parse.quote(prompt)
    return get(f'https://image.pollinations.ai/prompt/{q}?width=768&height=768&seed={seed}&nologo=true&model={model}')

def horde(prompt, seed):
    body = json.dumps({'prompt': prompt + ' ### ' + NEG, 'params': {'width': 768, 'height': 768, 'steps': 28, 'cfg_scale': 6, 'seed': str(seed), 'n': 1},
                       'models': ['AlbedoBase XL (SDXL)', 'Juggernaut XL', 'SDXL 1.0'], 'nsfw': False, 'r2': True}).encode()
    jid = json.loads(get('https://aihorde.net/api/v2/generate/async', body, {'apikey': '0000000000', 'Content-Type': 'application/json', 'Client-Agent': 'thu-phuc-thu:1.1:github'}))['id']
    for _ in range(120):
        time.sleep(10)
        st = json.loads(get('https://aihorde.net/api/v2/generate/check/' + jid))
        if st.get('done'): break
        if st.get('faulted') or not st.get('is_possible', True): raise RuntimeError('horde faulted')
    gen = json.loads(get('https://aihorde.net/api/v2/generate/status/' + jid))['generations'][0]['img']
    return get(gen) if gen.startswith('http') else base64.b64decode(gen)

PROVIDERS = [('pollinations-flux', lambda p, s: pollinations(p, s, 'flux')),
             ('pollinations-turbo', lambda p, s: pollinations(p, s, 'turbo')),
             ('ai-horde', horde)]

def fetch(prompt, seed):
    for name, fn in PROVIDERS:
        for i in range(3 if name.startswith('poll') else 1):
            try:
                im = Image.open(io.BytesIO(fn(prompt, seed))).convert('RGB')
                if im.width >= 256: return im, name
            except Exception as e:
                print(f'  {name} try {i + 1}: {e}', flush=True); time.sleep(15 + i * 15)
    return None, None

from rembg import remove, new_session
SES = new_session('isnet-general-use')
def cut(im):
    out = remove(im, session=SES, post_process_mask=True)
    out.putalpha(out.getchannel('A').point(lambda v: 0 if v < 40 else v))
    out = out.crop(out.getbbox() or (0, 0, *out.size))
    out.thumbnail((360, 360), Image.LANCZOS)
    c = Image.new('RGBA', (384, 384), (0, 0, 0, 0))
    c.paste(out, ((384 - out.width) // 2, 384 - out.height - 8), out)
    return c

credits_f = os.path.join(D, 'credits.json')
credits = json.load(open(credits_f)) if os.path.exists(credits_f) else {}
first = True
for s, sd in enumerate(P['stages']):
    for pose, pd in P['poses'].items():
        name = f'{s}_{pose}'; path = os.path.join(D, name + '.png')
        if only and name not in only: continue
        if not only and os.path.exists(path): continue
        if not first: time.sleep(16)
        first = False
        print('making', name, flush=True)
        im, who = fetch(f"{sd}, {pd}, {P['style']}", 4242 + s)
        if im is None: print('  skipped', name, flush=True); continue
        cut(im).save(path, optimize=True); credits[name] = who
        print('  ok via', who, flush=True)
        json.dump(credits, open(credits_f, 'w'), indent=1, sort_keys=True)
print('done')
