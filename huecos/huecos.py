"""Buscador de huecos (28/12/2026, pedido de Adrian: «quiero realidades», un nicho que la gente busque mucho y esté mal cubierto).
Cada mes, y sin intervención:
  1. DEMANDA: lo que la gente escribe de verdad en Google (sugerencias de búsqueda) en España, México y Colombia, a partir de
     arranques que piden una herramienta o una respuesta («calculadora de…», «convertir…», «app para…», «cómo sacar…»).
     Una búsqueda que Google sugiere en varios países y en los primeros puestos la busca mucha gente.
  2. NOVEDAD: compara con el mes anterior; las que aparecen por primera vez están creciendo.
  3. COMPETENCIA (si hay clave BRAVE_API_KEY): mira los 10 primeros resultados de cada búsqueda candidata. Si mandan foros,
     páginas en inglés o páginas que no responden exactamente a la búsqueda, el hueco es real.
  4. Salida: huecos/informe.md (para leer) e huecos/datos/AAAA-MM.json (todo, para comparar meses).
Sin la clave de Brave el informe sale igual, con la competencia «sin medir».
Uso: python3 huecos/huecos.py   (variables: BRAVE_API_KEY, PAISES, MAX_COMPETENCIA)"""
import os, re, json, time, glob, datetime, unicodedata, urllib.request, urllib.parse, collections

AQUI = os.path.dirname(os.path.abspath(__file__)); DAT = os.path.join(AQUI, 'datos'); os.makedirs(DAT, exist_ok=True)
MES = datetime.date.today().strftime('%Y-%m')
PAISES = os.environ.get('PAISES', 'es,mx,co').split(',')
BRAVE = os.environ.get('BRAVE_API_KEY', '')
SERPER = os.environ.get('SERPER_API_KEY', '')   # resultados de Google; 2500 consultas gratis sin tarjeta
MAXC = int(os.environ.get('MAX_COMPETENCIA', '180'))   # el plan gratis de Brave da unas 2000 consultas al mes

ARRANQUES = ['calculadora de', 'calcular', 'convertir', 'generador de', 'plantilla de', 'simulador de', 'comparador de',
             'app para', 'aplicacion para', 'pagina para', 'programa para', 'herramienta para', 'test de', 'como sacar',
             'como hacer', 'como saber', 'cuanto cuesta', 'cuanto cobra', 'requisitos para', 'que hacer si', 'mejor app para',
             'traductor de', 'descargar', 'crear', 'curso gratis de']
LETRAS = [''] + list('abcdefghijlmnoprstuv')
MARCAS = re.compile(r'\b(whatsapp|instagram|facebook|tiktok|youtube|google|gmail|netflix|spotify|amazon|mercadona|shein|temu|'
                    r'iphone|samsung|xiaomi|roblox|minecraft|fortnite|free ?fire|chatgpt|canva|excel|word|pdf24|ilovepdf|mercado libre|'
                    r'sri|imss|sat|curp|rfc|dian|dni|nie|seguridad social|hacienda|dgt)\b')
TIPOS = [('Calculadora', r'^(calculadora|calcular|cuanto (cuesta|cobra))'), ('Conversor', r'^(convertir|traductor)'),
         ('Generador o plantilla', r'^(generador|plantilla|crear)'), ('Simulador o test', r'^(simulador|test)'),
         ('Comparador', r'^comparador'), ('App o herramienta', r'^(app|aplicacion|pagina|programa|herramienta|mejor app|descargar)'),
         ('Trámite o guía', r'^(como|requisitos|que hacer)'), ('Curso', r'^curso')]


def norm(t):
    t = unicodedata.normalize('NFD', t.lower()); t = ''.join(c for c in t if unicodedata.category(c) != 'Mn')
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9ñ ]', ' ', t)).strip()


def sugerencias(q, pais):
    u = 'https://suggestqueries.google.com/complete/search?' + urllib.parse.urlencode({'client': 'firefox', 'hl': 'es', 'gl': pais, 'q': q})
    for i in range(3):
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=20).read()
            return json.loads(r.decode('utf-8', 'replace'))[1]
        except Exception as e:
            time.sleep(3 * (i + 1)); err = e
    print('sin respuesta', q, pais, err); return []


# 1. demanda
vistas = collections.defaultdict(lambda: {'paises': {}, 'arranque': ''})
pet = 0
for a in ARRANQUES:
    for l in LETRAS:
        q = (a + ' ' + l).strip()
        for p in PAISES:
            for pos, s in enumerate(sugerencias(q + (' ' if not l else ''), p)[:10]):
                n = norm(s)
                if not n.startswith(norm(a)) or n == norm(a) or MARCAS.search(n) or len(n.split()) < 3: continue
                v = vistas[n]; v['arranque'] = a
                v['paises'][p] = max(v['paises'].get(p, 0), 10 - pos)
            pet += 1; time.sleep(0.35)
print('peticiones a Google:', pet, '· búsquedas distintas:', len(vistas))

anterior = sorted(glob.glob(os.path.join(DAT, '*.json')))
anterior = [f for f in anterior if not f.endswith(MES + '.json')]
previas = set(json.load(open(anterior[-1]))['busquedas']) if anterior else set()

filas = []
for n, v in vistas.items():
    tipo = next((t for t, rx in TIPOS if re.search(rx, n)), 'Otro')
    dem = sum(v['paises'].values()) + 6 * (len(v['paises']) - 1)
    filas.append({'q': n, 'tipo': tipo, 'paises': sorted(v['paises']), 'demanda': dem, 'nueva': bool(previas) and n not in previas})
filas.sort(key=lambda f: -f['demanda'])

# 2. competencia (Brave Search), solo para las más buscadas
GRANDES = re.compile(r'(wikipedia|youtube|amazon|mercadolibre|facebook|instagram|tiktok|pinterest|gob\.|gov\.|\.gob|elpais|elmundo|bbc|xataka|infobae|clarin)')
FOROS = re.compile(r'(reddit|quora|forocoches|taringa|answers|foro|forum|stackexchange)')
def resultados(f):
    """Los 10 primeros resultados: Serper (Google) si hay clave, si no Brave. Devuelve [(url, título, idioma)] o None."""
    pais = 'es' if 'es' in f['paises'] else 'mx'
    if SERPER:
        r = urllib.request.Request('https://google.serper.dev/search', data=json.dumps({'q': f['q'], 'gl': pais, 'hl': 'es', 'num': 10}).encode(),
                                   headers={'X-API-KEY': SERPER, 'Content-Type': 'application/json'})
        d = json.loads(urllib.request.urlopen(r, timeout=30).read())
        return [(x.get('link', ''), x.get('title', ''), 'es') for x in d.get('organic', [])[:10]]
    u = 'https://api.search.brave.com/res/v1/web/search?' + urllib.parse.urlencode({'q': f['q'], 'count': 10, 'country': pais.upper(), 'search_lang': 'es'})
    d = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={'Accept': 'application/json', 'X-Subscription-Token': BRAVE}), timeout=30).read())
    return [(x.get('url', ''), x.get('title', ''), (x.get('language') or 'es')[:2]) for x in (d.get('web') or {}).get('results', [])[:10]]


INGLES = re.compile(r'\b(the|how|to|free|online|best|and|for|with)\b')
usadas = 0
for f in filas:
    if not (SERPER or BRAVE) or usadas >= MAXC or f['demanda'] < 20: break
    try: res = resultados(f)
    except Exception as e:
        print('competencia', e)
        if any(c in str(e) for c in ('429', '401', '403', '402')): break
        continue
    usadas += 1; time.sleep(1.1)
    pal = [w for w in f['q'].split() if len(w) > 3]
    exactas = sum(1 for u, t, l in res if pal and sum(w in norm(t) for w in pal) >= max(1, len(pal) - 1))
    foros = sum(1 for u, t, l in res if FOROS.search(u))
    grandes = sum(1 for u, t, l in res if GRANDES.search(u))
    ingles = sum(1 for u, t, l in res if l == 'en' or len(INGLES.findall(t.lower())) >= 2)
    debil = .2 + (10 - exactas) / 10 * .6 + foros / 10 * .25 + ingles / 10 * .15 - grandes / 10 * .2
    f.update({'exactas': exactas, 'foros': foros, 'grandes': grandes, 'ingles': ingles, 'debilidad': round(max(0, min(1, debil)), 2),
              'top': [u for u, t, l in res[:3]]})
for f in filas: f['oportunidad'] = round(f['demanda'] * f.get('debilidad', .5), 1)

json.dump({'mes': MES, 'paises': PAISES, 'busquedas': [f['q'] for f in filas], 'filas': filas}, open(os.path.join(DAT, MES + '.json'), 'w'), ensure_ascii=False)

# 3. informe
medidas = [f for f in filas if 'debilidad' in f]
L = [f'# Huecos de búsqueda en español · {MES}', '',
     f'Búsquedas reales sugeridas por Google en {", ".join(p.upper() for p in PAISES)}: {len(filas)} distintas a partir de {len(ARRANQUES)} arranques.',
     'Demanda: cuanto más arriba y en más países la sugiere Google, más gente la escribe (no es un número de búsquedas exacto).', '']
if medidas:
    L += ['## Mejores oportunidades (mucha demanda, resultados flojos)', '',
          '| Búsqueda | Tipo | Países | Demanda | Resultados que responden exacto | Foros | En inglés | Oportunidad |', '|---|---|---|---|---|---|---|---|']
    for f in sorted(medidas, key=lambda f: -f['oportunidad'])[:40]:
        L.append(f"| {f['q']} | {f['tipo']} | {' '.join(f['paises'])} | {f['demanda']} | {f['exactas']} de 10 | {f['foros']} | {f['ingles']} | {f['oportunidad']} |")
else:
    L += ['> Competencia sin medir: falta la clave SERPER_API_KEY (o BRAVE_API_KEY) en GitHub (Settings > Secrets). Sin ella solo se mide la demanda.', '']
L += ['', '## Lo más buscado por tipo', '']
por = collections.defaultdict(list)
for f in filas: por[f['tipo']].append(f)
for t, fs in sorted(por.items(), key=lambda x: -sum(f['demanda'] for f in x[1][:20])):
    L += [f'### {t} ({len(fs)} búsquedas)', '']
    L += [f"- {f['q']} · {' '.join(f['paises'])} · demanda {f['demanda']}" + (' · nueva este mes' if f['nueva'] else '') for f in fs[:15]] + ['']
nuevas = [f for f in filas if f['nueva']]
if nuevas:
    L += ['## Nuevas este mes (están creciendo)', ''] + [f"- {f['q']} · demanda {f['demanda']}" for f in nuevas[:40]] + ['']
open(os.path.join(AQUI, 'informe.md'), 'w').write('\n'.join(L) + '\n')
print('informe listo:', len(filas), 'búsquedas,', len(medidas), 'con competencia medida,', len(nuevas), 'nuevas')
