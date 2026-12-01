"""Salidas profesionales de cada carrera para la app AURZANE Universidades (01/12/2026), con ESCO, la clasificación europea
oficial de ocupaciones (Comisión Europea, datos abiertos): https://esco.ec.europa.eu
Uso: python3 univ/salidas_esco.py <carpeta datos/app del portal> univ/data/salidas_esco.json
- Junta los nombres de grado de todos los países (como la app: en minúsculas) y los ordena por cuántas instituciones los ofrecen.
- Para cada nombre nuevo busca en ESCO las ocupaciones más parecidas (en el idioma del país) y guarda su nombre en español.
- Se guarda todo en univ/data/salidas_esco.json, así que cada publicación solo pregunta por los nombres nuevos (como mucho
  MAX_NUEVAS por pasada: el primer día no hace falta tenerlo todo, se completa solo en unos días).
- Escribe <datos/app>/salidas.json: {"v", "o": [[ocupación en español, id de ESCO], ...], "c": {"carrera en minúsculas": [índices de o]}}."""
import json, os, re, sys, time, unicodedata, urllib.parse, urllib.request

APP, CACHE = sys.argv[1], sys.argv[2]
MAX_NUEVAS = int(os.environ.get('MAX_NUEVAS', '600'))
API = 'https://ec.europa.eu/esco/api'
IDIOMA = {**{k: 'es' for k in 'mx co ec ar cl es pe bo ve uy cr gt py pr do cu sv hn ni pa'.split()},
          'br': 'pt', 'pt': 'pt', 'fr': 'fr', 'be': 'fr', 'de': 'de', 'at': 'de', 'ch': 'de', 'it': 'it', 'nl': 'nl',
          'se': 'sv', 'dk': 'da', 'fi': 'fi', 'pl': 'pl', 'cz': 'cs', 'gr': 'el'}


def normalizar(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(c) != 'Mn')


def nivel(o):  # igual que nivelDe() de la app
    g = normalizar(f'{o[1]} {o[0]}')
    if re.search(r'doctor', g): return 'doctorado'
    if re.search(r'maestr|master|magister|mestrado|especiali|posgrado|postgrado|pos-gradua', g): return 'master'
    if re.search(r'tecnic|tecnolog|tecnologo|formacion profesional|\bfp\b|superior universitario|profesional asociado', g): return 'tecnica'
    return 'grado'


def pedir(ruta, **q):
    url = f'{API}/{ruta}?' + urllib.parse.urlencode(q)
    for t in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'Accept': 'application/json', 'User-Agent': 'AURZANE/1.0 (hola@aurzane.com)'}), timeout=40) as r:
                return json.load(r)
        except Exception as e:
            if t == 2: print('ESCO no responde', url[:100], e); return None
            time.sleep(2 + 3 * t)


cache = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {'carreras': {}, 'ocupaciones': {}}
nombres = {}
for f in sorted(os.listdir(APP)):
    if not re.fullmatch(r'[a-z]{2}\.json', f): continue
    d = json.load(open(os.path.join(APP, f), encoding='utf-8'))
    for u in d.get('u', []):
        for o in u.get('oferta', []):
            if not o or nivel(o) != 'grado': continue
            k = o[0].strip().lower()
            x = nombres.setdefault(k, {'n': 0, 'nombre': o[0].strip(), 'idioma': IDIOMA.get(d.get('iso', ''), 'en')})
            x['n'] += 1

pendientes = [k for k, _ in sorted(nombres.items(), key=lambda kv: -kv[1]['n']) if k not in cache['carreras']][:MAX_NUEVAS]
print(f'{len(nombres)} carreras de grado; {len(cache["carreras"])} ya con salidas; ahora {len(pendientes)}')
hechas = 0
for k in pendientes:
    x = nombres[k]
    r = pedir('search', text=x['nombre'], language=x['idioma'], type='occupation', limit=5, full='false')
    if r is None: break   # ESCO caído: se sigue en la próxima publicación
    res = (r.get('_embedded') or {}).get('results') or []
    lista = []
    for o in res[:5]:
        uri = o.get('uri')
        if not uri: continue
        if uri not in cache['ocupaciones']:
            if x['idioma'] == 'es': cache['ocupaciones'][uri] = o.get('title', '')
            else:
                det = pedir('resource/occupation', uri=uri, language='es')
                cache['ocupaciones'][uri] = (det or {}).get('title') or o.get('title', '')
        lista.append(uri)
    cache['carreras'][k] = lista; hechas += 1
    if hechas % 50 == 0:
        print('...', hechas); json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    time.sleep(0.15)

json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
# formato compacto (unos cientos de KB comprimido): cada ocupación una vez en "o" ([nombre, id de ESCO]) y cada carrera
# con los índices de sus ocupaciones en "c". La app lo baja una vez y lo guarda; "v" cambia solo si cambia el contenido.
import hashlib
usadas = sorted({u for k, v in cache['carreras'].items() if k in nombres for u in v if cache['ocupaciones'].get(u)})
pos = {u: i for i, u in enumerate(usadas)}
o = [[cache['ocupaciones'][u], u.rsplit('/', 1)[-1]] for u in usadas]
c = {k: [pos[u] for u in v if u in pos] for k, v in sorted(cache['carreras'].items()) if k in nombres and any(u in pos for u in v)}
cuerpo = json.dumps({'o': o, 'c': c}, ensure_ascii=False, separators=(',', ':'))
salidas = c
json.dump({'v': hashlib.md5(cuerpo.encode()).hexdigest()[:10], 'o': o, 'c': c}, open(os.path.join(APP, 'salidas.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(f'salidas.json: {len(salidas)} carreras con salidas ({hechas} nuevas en esta pasada)')
