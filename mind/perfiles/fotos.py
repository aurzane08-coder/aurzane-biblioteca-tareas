"""Fotos reales para los 11 perfiles del test de personalidad (28/12/2026, Adrian: cambiar las ilustraciones por fotos reales).
Cada perfil es una metáfora (Fogata, Faro, Puente...), así que se busca una foto de ese objeto o paisaje, sin personas, sin rosa y sin
repetir. Busca en Pexels, recorta un cuadrado de 480 px y guarda mind/perfiles/img/<clave>.jpg y el autor en fotos.json (para el crédito).
Si una foto ya está elegida no se cambia (para cambiarla, borrar su entrada de fotos.json). Uso: PEXELS_API_KEY=… python3 mind/perfiles/fotos.py"""
import os, re, io, json, colorsys, urllib.request, urllib.parse
from PIL import Image, ImageOps

AQUI = os.path.dirname(os.path.abspath(__file__)); IMG = os.path.join(AQUI, 'img'); os.makedirs(IMG, exist_ok=True)
RUTA = os.path.join(AQUI, 'fotos.json')
PK = os.environ.get('PEXELS_API_KEY', '')
UK = os.environ.get('UNSPLASH_ACCESS_KEY', '')
PERFILES = {'EA': ('Fogata', 'campfire night'), 'EC': ('Timón', 'ship steering wheel'), 'ES': ('Sol', 'sun rays sky'),
            'EO': ('Cometa', 'comet night sky'), 'AC': ('Raíz', 'tree roots forest'), 'AS': ('Remanso', 'calm forest stream green'),
            'AO': ('Puente', 'bridge fog'), 'CS': ('Faro', 'lighthouse coast sea'), 'CO': ('Telescopio', 'telescope stars'),
            'SO': ('Horizonte', 'horizon sea sunrise'), 'PRISMA': ('Prisma', 'prism light rainbow')}
GENTE = re.compile(r'\b(man|men|woman|women|person|people|girl|boy|child|kid|couple|guy|lady|family|friends|hand|hands|face|selfie|portrait|tent|text|sign|logo|stair|staircase|leafless)\b', re.I)


def rosa(hexc):
    try:
        r, g, b = (int(hexc.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4))
    except Exception: return False
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return 0.80 <= h <= 0.97 and s > 0.25


def pedir(u):
    r = urllib.request.Request(u, headers={'User-Agent': 'AURZANE perfiles', 'Authorization': PK})
    return urllib.request.urlopen(r, timeout=60).read()


hechas = json.load(open(RUTA)) if os.path.exists(RUTA) else {}
usadas = {v['id'] for v in hechas.values()}
def unsplash(k, nom, q):
    """Unsplash pide enlazar sus fotos desde su CDN (no copiarlas) y avisar de cada uso (download_location)."""
    h = {'User-Agent': 'AURZANE perfiles', 'Authorization': 'Client-ID ' + UK}
    u = 'https://api.unsplash.com/search/photos?' + urllib.parse.urlencode({'query': q, 'per_page': 30, 'content_filter': 'high', 'orientation': 'squarish'})
    d = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=60).read())
    for p in d.get('results', []):
        alt = p.get('alt_description') or ''
        if p['id'] in usadas or GENTE.search(alt) or rosa(p.get('color', '')) or min(p['width'], p['height']) < 1500: continue
        try: urllib.request.urlopen(urllib.request.Request(p['links']['download_location'], headers=h), timeout=30).read()
        except Exception: pass
        raw = p['urls']['raw'].split('?')[0]
        return {'id': p['id'], 'perfil': nom, 'autor': (p.get('user') or {}).get('name', ''), 'fuente': 'Unsplash',
                'url': (p.get('links') or {}).get('html', ''), 'alt': alt[:90], 'src': raw + '?auto=format&fit=crop&crop=entropy&w=480&h=480&q=75'}
    return None


for k, (nom, q) in PERFILES.items():
    if k in hechas and hechas[k].get('src'): continue
    if PK:
        d = json.loads(pedir('https://api.pexels.com/v1/search?' + urllib.parse.urlencode({'query': q, 'per_page': 40})))
        for p in d.get('photos', []):
            if p['id'] in usadas or GENTE.search(p.get('alt') or '') or rosa(p.get('avg_color', '')) or min(p['width'], p['height']) < 1000: continue
            im = Image.open(io.BytesIO(pedir(p['src']['large2x']))); im = ImageOps.exif_transpose(im).convert('RGB')
            ImageOps.fit(im, (480, 480), Image.LANCZOS).save(os.path.join(IMG, k.lower() + '.jpg'), quality=82, optimize=True, progressive=True)
            hechas[k] = {'id': p['id'], 'perfil': nom, 'autor': p.get('photographer', ''), 'fuente': 'Pexels', 'url': p.get('url', ''),
                         'alt': (p.get('alt') or '')[:90], 'src': '/test-de-personalidad/img/' + k.lower() + '.jpg'}
            break
    elif UK:
        r = unsplash(k, nom, q)
        if r: hechas[k] = r
    else:
        print('sin clave de Pexels ni de Unsplash'); break
    if k in hechas: usadas.add(hechas[k]['id']); print(k, nom, '·', hechas[k]['autor'], '·', hechas[k]['alt'])
    else: print(k, nom, ': sin foto válida')
json.dump(hechas, open(RUTA, 'w'), ensure_ascii=False, indent=1)
print('perfiles con foto:', len(hechas), 'de', len(PERFILES))
