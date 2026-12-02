"""Salidas profesionales de cada carrera para la app AURZANE Universidades (01/12/2026), con ESCO, la clasificación europea
oficial de ocupaciones (Comisión Europea, datos abiertos): https://esco.ec.europa.eu
Uso: python3 univ/salidas_esco.py <carpeta datos/app del portal> univ/data/salidas_esco.json
- Junta los nombres de grado de todos los países (como la app: en minúsculas) y los ordena por cuántas instituciones los ofrecen.
- Para cada nombre nuevo pide a ESCO las 20 ocupaciones más parecidas (en el idioma del país) y Gemini elige de esa lista
  solo las salidas típicas (nunca inventa: elige números de la lista oficial). Se guarda el nombre en español.
- Se guarda todo en univ/data/salidas_esco.json, así que cada publicación solo pregunta por los nombres nuevos (como mucho
  MAX_NUEVAS por pasada: el primer día no hace falta tenerlo todo, se completa solo en unos días).
- Escribe <datos/app>/salidas.json: {"v", "o": [[ocupación en español, id de ESCO], ...], "c": {"carrera en minúsculas": [índices de o]}}."""
import json, os, re, sys, time, unicodedata, urllib.parse, urllib.request

APP, CACHE = sys.argv[1], sys.argv[2]
SOLO_CACHE = False
if APP == 'remoto':   # 02/12/2026: pasada horaria propia: baja los países publicados y solo actualiza la caché
    import tempfile
    SOLO_CACHE, APP = True, tempfile.mkdtemp()
    _base = 'https://nexus.aurzane.com/universidades/datos/app/'
    _ua = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'}
    _ind = json.load(urllib.request.urlopen(urllib.request.Request(_base + 'indice.json', headers=_ua), timeout=60))
    for _p in _ind['paises']:
        try: open(os.path.join(APP, _p['iso'] + '.json'), 'wb').write(urllib.request.urlopen(urllib.request.Request(_base + _p['iso'] + '.json', headers=_ua), timeout=120).read())
        except Exception as _e: print('No bajé', _p['iso'], _e)
MAX_NUEVAS = int(os.environ.get('MAX_NUEVAS', '400'))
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


def gemini(prompt):
    """Gemini (la misma clave y la misma elección de modelo que univ/traducir_grados.py)."""
    k = os.environ.get('GEMINI_API_KEY', '').strip()
    if not k: return ''
    cab = {'Content-Type': 'application/json', 'x-goog-api-key': k}
    try:
        req = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models?pageSize=200', headers=cab)
        ns = [m['name'].split('/')[-1] for m in json.load(urllib.request.urlopen(req, timeout=40)).get('models', []) if 'generateContent' in m.get('supportedGenerationMethods', [])]
    except Exception as e:
        print('Gemini: no pude listar modelos:', e); return ''
    vers = sorted([n for n in ns if re.match(r'^gemini-\d[\d.]*-(flash|pro)$', n)], key=lambda n: ('flash' in n, [-int(x) for x in re.findall(r'\d+', n)]))
    cuerpo = json.dumps({'contents': [{'parts': [{'text': prompt}]}], 'generationConfig': {'temperature': 0, 'maxOutputTokens': 8192, 'responseMimeType': 'application/json'}}).encode()
    for m in [n for n in ('gemini-flash-latest',) if n in ns] + vers[:3]:
        try:
            req = urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent', data=cuerpo, headers=cab, method='POST')
            r = json.load(urllib.request.urlopen(req, timeout=120))
            return ''.join(x.get('text', '') for x in r['candidates'][0]['content'].get('parts', []))
        except Exception as e:
            print('Gemini', m, e)
            if '429' in str(e): time.sleep(30)   # límite por minuto del plan gratuito: se espera y se prueba otro modelo
            else: time.sleep(4)
    return ''


cache = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {'carreras': {}, 'ocupaciones': {}}
nombres = {}
for f in sorted(os.listdir(APP)):
    if not re.fullmatch(r'[a-z]{2}\.json', f): continue
    try: d = json.load(open(os.path.join(APP, f), encoding='utf-8'))
    except Exception: print('Archivo no válido, se salta:', f); continue
    for u in d.get('u', []):
        for o in u.get('oferta', []):
            if not o or nivel(o) != 'grado': continue
            k = o[0].strip().lower()
            x = nombres.setdefault(k, {'n': 0, 'nombre': o[0].strip(), 'idioma': IDIOMA.get(d.get('iso', ''), 'en')})
            x['n'] += 1

if cache.get('version') != 2:   # 01/12/2026: la búsqueda sola daba ruido (Derecho -> «matarife kosher»); se rehace con filtro
    cache = {'version': 2, 'carreras': {}, 'candidatos': {}, 'ocupaciones': cache.get('ocupaciones', {})}
pendientes = [k for k, _ in sorted(nombres.items(), key=lambda kv: -kv[1]['n']) if k not in cache['carreras']][:MAX_NUEVAS]
print(f'{len(nombres)} carreras de grado; {len(cache["carreras"])} ya con salidas; ahora {len(pendientes)}')

# 1) candidatas: las 20 ocupaciones de ESCO más parecidas al nombre (en el idioma del país)
for k in pendientes:
    if k in cache['candidatos']: continue
    x = nombres[k]
    r = pedir('search', text=x['nombre'], language=x['idioma'], type='occupation', limit=20, full='false')
    if r is None: break   # ESCO caído: se sigue en la próxima publicación
    cache['candidatos'][k] = [[o['uri'], o.get('title', '')] for o in ((r.get('_embedded') or {}).get('results') or []) if o.get('uri')]
    if not cache['candidatos'][k]: cache['carreras'][k] = []   # ESCO no conoce nada parecido: no se vuelve a preguntar
    time.sleep(0.1)

# 2) filtro: Gemini elige de cada lista solo las salidas típicas de quien termina esa carrera (nunca inventa: elige números)
PROMPT = """Eres orientador profesional. Para cada carrera universitaria tienes una lista numerada de ocupaciones oficiales de ESCO.
Elige entre 3 y 6 que sean salidas profesionales TÍPICAS y directas para alguien con ese título, de la más a la menos típica.
Reglas: elige solo números de su propia lista; descarta las ocupaciones sin relación real; descarta las de profesor o docente
salvo que la carrera sea de educación o magisterio; si ninguna encaja, lista vacía.
Devuelve solo JSON: {{"1": [números], "2": [números], ...}} con la clave del número de carrera.

{bloques}"""
lista = [k for k in pendientes if cache['candidatos'].get(k)]
fallos = 0
for i in range(0, len(lista), 12):
    if fallos >= 6: print('Gemini sin cupo ahora: se sigue en la próxima pasada'); break
    lote = lista[i:i + 12]
    bloques = '\n\n'.join(f'Carrera {n + 1}: {nombres[k]["nombre"]}\n' + '\n'.join(f'  {j + 1}. {t}' for j, (_, t) in enumerate(cache['candidatos'][k])) for n, k in enumerate(lote))
    txt = gemini(PROMPT.format(bloques=bloques))
    if not txt: fallos += 1; time.sleep(60); continue   # límite por minuto: se espera un minuto y se reintenta el lote siguiente
    fallos = 0; time.sleep(6)   # sin pasar del límite por minuto
    try: d = json.loads(re.sub(r'^```(json)?|```$', '', txt.strip()))
    except Exception: print('respuesta no válida de Gemini'); continue
    for n, k in enumerate(lote):
        cand = cache['candidatos'][k]
        elegidas = [cand[j - 1][0] for j in d.get(str(n + 1), []) if isinstance(j, int) and 1 <= j <= len(cand)][:6]
        cache['carreras'][k] = elegidas
    json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)

# 3) nombre en español de las ocupaciones elegidas
for k in lista:
    for u in cache['carreras'].get(k, []):
        if u in cache['ocupaciones']: continue
        t_orig = next((t for uu, t in cache['candidatos'][k] if uu == u), '')
        if nombres[k]['idioma'] == 'es': cache['ocupaciones'][u] = t_orig; continue
        det = pedir('resource/occupation', uri=u, language='es')
        cache['ocupaciones'][u] = (det or {}).get('title') or t_orig
        time.sleep(0.1)
hechas = sum(1 for k in pendientes if k in cache['carreras'])
json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
# formato compacto (unos cientos de KB comprimido): cada ocupación una vez en "o" ([nombre, id de ESCO]) y cada carrera
# con los índices de sus ocupaciones en "c". La app lo baja una vez y lo guarda; "v" cambia solo si cambia el contenido.
import hashlib
if SOLO_CACHE: print('Caché actualizada:', len(cache['carreras']), 'carreras con salidas'); sys.exit(0)
usadas = sorted({u for k, v in cache['carreras'].items() if k in nombres for u in v if cache['ocupaciones'].get(u)})
pos = {u: i for i, u in enumerate(usadas)}
o = [[cache['ocupaciones'][u], u.rsplit('/', 1)[-1]] for u in usadas]
c = {k: [pos[u] for u in v if u in pos] for k, v in sorted(cache['carreras'].items()) if k in nombres and any(u in pos for u in v)}
cuerpo = json.dumps({'o': o, 'c': c}, ensure_ascii=False, separators=(',', ':'))
salidas = c
json.dump({'v': hashlib.md5(cuerpo.encode()).hexdigest()[:10], 'o': o, 'c': c}, open(os.path.join(APP, 'salidas.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(f'salidas.json: {len(salidas)} carreras con salidas ({hechas} nuevas en esta pasada)')
