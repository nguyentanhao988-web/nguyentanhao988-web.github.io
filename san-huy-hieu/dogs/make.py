import json, os, sys, time, urllib.parse, urllib.request, io
from PIL import Image, ImageDraw
D = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(D, 'prompts.json')))
only = sys.argv[1:]  # e.g. 2_walk to remake one picture

def fetch(prompt, seed):
    q = urllib.parse.quote(prompt)
    url = f'https://image.pollinations.ai/prompt/{q}?width=768&height=768&seed={seed}&nologo=true&model=flux'
    for i in range(6):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'thu-phuc-thu-art/1.0'})
            data = urllib.request.urlopen(req, timeout=180).read()
            return Image.open(io.BytesIO(data)).convert('RGBA')
        except Exception as e:
            print('  retry', i + 1, e, flush=True); time.sleep(20 + i * 15)
    raise SystemExit('failed: ' + prompt[:60])

def cut(im):
    w, h = im.size
    bg = im.convert('RGB')
    marker = (1, 254, 3)
    for x, y in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (w // 2, 0), (w // 2, h - 1), (0, h // 2), (w - 1, h // 2)]:
        r, g, b = bg.getpixel((x, y))
        if r > 200 and g > 200 and b > 200:
            ImageDraw.floodfill(bg, (x, y), marker, thresh=38)
    px, out = bg.load(), im.copy()
    po = out.load()
    for y in range(h):
        for x in range(w):
            if px[x, y] == marker:
                po[x, y] = (255, 255, 255, 0)
    box = out.getbbox() or (0, 0, w, h)
    out = out.crop(box)
    out.thumbnail((360, 360), Image.LANCZOS)
    c = Image.new('RGBA', (384, 384), (0, 0, 0, 0))
    c.paste(out, ((384 - out.width) // 2, 384 - out.height - 8), out)
    return c

first = True
for s, sd in enumerate(P['stages']):
    for pose, pd in P['poses'].items():
        name = f'{s}_{pose}'
        if only and name not in only:
            continue
        if not first:
            time.sleep(17)
        first = False
        print('making', name, flush=True)
        im = fetch(f"{sd}, {pd}, {P['style']}", 4242 + s)
        cut(im).save(os.path.join(D, name + '.png'), optimize=True)
print('done')
