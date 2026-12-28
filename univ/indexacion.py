# -*- coding: utf-8 -*-
"""¿Qué páginas de NEXUS tiene Google de verdad? (27/12/2026, pedido de Adrian: «quiero dejar NEXUS perfecto y que todo ingrese»).
Search Console solo da clics e impresiones; para saber si una página está indexada hay que preguntarlo una a una con la
API de inspección de URL (como mucho unas 2.000 al día por propiedad). Este script, cada día:
  1. Lee los sitemaps de nexus.aurzane.com en el servidor y agrupa las URL por tipo (fichas en español, en inglés, en portugués,
     ciudades y países, notas de corte, carreras y guías, otras).
  2. Inspecciona hasta LIMITE URL, primero las nunca vistas y luego las vistas hace más de 30 días, repartidas entre los tipos.
  3. Guarda el resultado de cada URL (indexada, rastreada sin indexar, descubierta sin rastrear, excluida por noindex…)
     en univ/data/indexacion.json y escribe univ/data/indexacion.md con la proporción por tipo.
Solo lectura: no cambia nada en la web ni en Google. Usa el mismo acceso de Search Console que seo/seo.py."""
import os, re, json, random, datetime, subprocess, urllib.request, urllib.parse, urllib.error, collections
R = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(R, 'data')
SSH = os.environ.get('SSH', ''); DEST = os.environ.get('SG_DEST', '')
HOY = datetime.date.today(); LIMITE = int(os.environ.get('LIMITE', '1800'))
HOST = os.environ.get('HOST', 'nexus.aurzane.com')   # 28/12/2026: también sirve para otros mundos (p. ej. HOST=mind.aurzane.com)
NOMBRE = HOST.split('.')[0]
if NOMBRE == 'nexus': SAL = os.path.join(D, 'indexacion.json'); MD = os.path.join(D, 'indexacion.md')
else:
    _C = os.path.join(os.path.dirname(R), 'calidad'); SAL = os.path.join(_C, f'indexacion_{NOMBRE}.json'); MD = os.path.join(_C, f'indexacion_{NOMBRE}.md')


def remoto(o):
    return subprocess.run(SSH.split() + [DEST, o], capture_output=True, text=True, timeout=300).stdout


def pedir(url, datos=None, cab=None):
    if isinstance(datos, dict) and not cab: datos = urllib.parse.urlencode(datos).encode()
    elif datos is not None: datos = json.dumps(datos).encode()
    req = urllib.request.Request(url, datos, {**({'Content-Type': 'application/json'} if cab and datos else {}), **(cab or {})})
    with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read())


def tipo(u):
    p = urllib.parse.urlparse(u).path
    if NOMBRE != 'nexus':
        if p.startswith('/en/'): return 'En inglés'
        if p.startswith('/pt/'): return 'En portugués'
        if p.startswith('/guias/'): return 'Guías'
        if p.startswith('/test-de-'): return 'Tests'
        if p.startswith('/ejercicios') or p.startswith('/tecnicas'): return 'Ejercicios y técnicas'
        return 'Otras'
    if p.startswith('/en/universities/') and p.count('/') >= 5: return 'Fichas en inglés'
    if p.startswith('/pt/'): return 'Páginas en portugués'
    if '/notas-de-corte/' in p: return 'Notas de corte'
    if '/ciudad/' in p or '/cities/' in p: return 'Ciudades'
    if p.startswith('/universidades/') and p.count('/') >= 4: return 'Fichas en español'
    if p.startswith('/universidades/') and p.count('/') == 3: return 'Países'
    if '/carreras/' in p or '/careers/' in p or '/guias/' in p or '/guides/' in p: return 'Carreras y guías'
    return 'Otras'


# 1. URLs de los sitemaps (los índices de sitemap se siguen)
raiz = f'www/{HOST}/public_html'
txt = remoto(f"cd {raiz} && for f in $(ls sitemap*.xml */sitemap*.xml 2>/dev/null); do cat $f; echo; done")
urls = sorted({u for u in re.findall(r'<loc>\s*([^<\s]+)\s*</loc>', txt) if not u.endswith('.xml') and HOST in u})
print(f'URLs en los sitemaps de {HOST}:', len(urls))
if not urls: raise SystemExit('sin URLs')

# 2. acceso a Search Console
app = json.loads(remoto('cat www/aurzane.com/privado-youtube/app.json 2>/dev/null') or '{}')
rt = remoto('cat www/aurzane.com/privado-youtube/refresh_gsc 2>/dev/null').strip()
tk = pedir('https://oauth2.googleapis.com/token', {'client_id': app['client_id'], 'client_secret': app['client_secret'], 'refresh_token': rt, 'grant_type': 'refresh_token'})['access_token']
AUT = {'Authorization': 'Bearer ' + tk}
sitios = [s['siteUrl'] for s in pedir('https://www.googleapis.com/webmasters/v3/sites', cab=AUT).get('siteEntry', []) if 'aurzane' in s['siteUrl']]
prop = next((s for s in sitios if HOST in s), None) or next((s for s in sitios if s.startswith('sc-domain:aurzane')), None)
print('propiedad:', prop)

# 3. cola: primero las nunca vistas, luego las más antiguas; reparto por tipo para que la muestra sea representativa
est = json.load(open(SAL, encoding='utf-8')) if os.path.exists(SAL) else {}
viejo = (HOY - datetime.timedelta(days=30)).isoformat()
por_tipo = collections.defaultdict(list)
for u in urls:
    if u not in est or est[u].get('f', '') < viejo: por_tipo[tipo(u)].append(u)
for v in por_tipo.values(): random.shuffle(v); v.sort(key=lambda u: u in est)
cola = []
while len(cola) < LIMITE and any(por_tipo.values()):
    for k in list(por_tipo):
        if por_tipo[k]: cola.append(por_tipo[k].pop(0))
hechas = 0
for u in cola[:LIMITE]:
    try:
        r = pedir('https://searchconsole.googleapis.com/v1/urlInspection/index:inspect', {'inspectionUrl': u, 'siteUrl': prop, 'languageCode': 'en-US'}, AUT)
    except urllib.error.HTTPError as e:
        b = e.read()[:200].decode('utf-8', 'ignore'); print('inspección', e.code, b)
        if e.code in (429, 403): break
        continue
    except Exception as e: print('inspección', str(e)[:100]); continue
    ix = r.get('inspectionResult', {}).get('indexStatusResult', {})
    est[u] = {'f': HOY.isoformat(), 'v': ix.get('verdict'), 'c': ix.get('coverageState'), 'r': (ix.get('lastCrawlTime') or '')[:10], 'can': ix.get('googleCanonical') if ix.get('googleCanonical') not in (None, u) else None}
    hechas += 1
    if hechas % 200 == 0: json.dump(est, open(SAL, 'w', encoding='utf-8'), ensure_ascii=False); print('  ', hechas)
json.dump(est, open(SAL, 'w', encoding='utf-8'), ensure_ascii=False)

# 4. resumen
vivas = set(urls); tabla = collections.defaultdict(collections.Counter); total = collections.Counter()
for u, x in est.items():
    if u not in vivas: continue
    t = tipo(u); tabla[t][x.get('c') or '?'] += 1; tabla[t]['_n'] += 1
n_tipo = collections.Counter(tipo(u) for u in urls)
lin = [f'# {NOMBRE.upper()} en Google: qué páginas están indexadas ({HOY.strftime("%d/%m/%Y")})', '',
       f'{len(urls)} páginas en los sitemaps. Revisadas una a una con la inspección de URL de Search Console: {sum(t["_n"] for t in tabla.values())} (hoy {hechas}).', '',
       '| Tipo | Páginas | Revisadas | Indexadas | Rastreadas sin indexar | Descubiertas sin rastrear | Otras |', '|---|---|---|---|---|---|---|']
for t, n in n_tipo.most_common():
    c = tabla[t]; m = c['_n'] or 1
    ind = sum(v for k, v in c.items() if k.startswith('Submitted and indexed') or k.startswith('Indexed') or 'indexada' in k.lower() and 'no' not in k.lower())
    ras = sum(v for k, v in c.items() if 'Crawled' in k or 'rastreada' in k.lower())
    des = sum(v for k, v in c.items() if 'Discovered' in k or 'descubierta' in k.lower())
    otr = c['_n'] - ind - ras - des
    lin.append(f'| {t} | {n} | {c["_n"]} | {ind} ({100 * ind // m} %) | {ras} ({100 * ras // m} %) | {des} ({100 * des // m} %) | {otr} |')
estados = collections.Counter(x.get('c') for u, x in est.items() if u in vivas)
lin += ['', '## Estados tal como los da Google', ''] + [f'- {k}: {v}' for k, v in estados.most_common()]
open(MD, 'w', encoding='utf-8').write('\n'.join(lin) + '\n')
print('\n'.join(lin))

# 5. (otros mundos) búsquedas y páginas de los últimos 90 días en Search Console, para el análisis del mundo
if NOMBRE != 'nexus':
    fin = HOY - datetime.timedelta(days=3); ini = fin - datetime.timedelta(days=90)
    q = {'startDate': ini.isoformat(), 'endDate': fin.isoformat(), 'dimensions': ['page', 'query'], 'rowLimit': 5000,
         'dimensionFilterGroups': [{'filters': [{'dimension': 'page', 'operator': 'contains', 'expression': HOST}]}]}
    try:
        filas = pedir(f'https://www.googleapis.com/webmasters/v3/sites/{urllib.parse.quote(prop, safe="")}/searchAnalytics/query', q, AUT).get('rows', [])
    except Exception as e: filas = []; print('búsquedas', str(e)[:120])
    json.dump([{'pagina': r['keys'][0], 'consulta': r['keys'][1], 'clics': r['clicks'], 'imp': r['impressions'], 'pos': round(r['position'], 1)} for r in filas],
              open(os.path.join(os.path.dirname(SAL), f'gsc_{NOMBRE}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('búsquedas guardadas:', len(filas))
