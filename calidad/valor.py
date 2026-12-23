"""Detector de contenido de poco valor de AURZANE (20/12/2026, pedido por Adrián).

Revisa cada semana TODAS las páginas de los 7 sitios y dice cuáles podría ver Google como «contenido de poco valor»
(el motivo más común de rechazo de AdSense y de caída en Google) y qué hacer con cada grupo. No cambia nada en la web:
solo mide y recomienda. Lo que se aplique lo decide Adrián.

Método (el de las auditorías de contenido profesionales: Screaming Frog, Sitebulb, Oncrawl, Botify, guías de Google):
  1. Texto propio de cada página: el de <main> sin menús, pie, scripts ni estilos.
  2. Plantilla: frases que se repiten en muchas páginas del mismo tipo (con el nombre propio y las cifras cambiados por
     un comodín, para pillar las páginas «hechas en serie» donde solo cambia el nombre). Lo que queda es el texto ÚNICO.
  3. Casi duplicadas: huella simhash del texto único; páginas con huellas casi iguales forman un grupo.
  4. Datos reales de Google (Search Console, 90 días): clics e impresiones de cada página.
  5. Enlaces internos que recibe cada página (las páginas huérfanas casi nunca aportan).
  6. Lo que ya está fuera de Google (noindex o canónica a otra) no cuenta como problema.
Veredicto por página: valiosa · mejorable · plantilla (hecha en serie) · casi vacía · duplicada · ya fuera de Google.
Recomendación por grupo: mantener, enriquecer (con datos o texto propio), unir con otra, o sacar de Google (noindex;
la página sigue en la web para quien llega desde el menú o un enlace).

Entradas: carpeta con las páginas (www/<sitio>/public_html/...), variables SSH y SG_DEST para leer el acceso a Search
Console del servidor. Salidas: calidad/informe.json, calidad/informe.md y, en el servidor, privado-ai/control/calidad.json.
Uso: en el servidor  python3 - --medir www < calidad/valor.py > medidas.json
     en GitHub        python3 calidad/valor.py --informe medidas.json"""
import os, re, sys, json, html, hashlib, collections, datetime, subprocess, urllib.request, urllib.parse

# Dos fases: «--medir www» corre EN EL SERVIDOR (python3 - --medir www < valor.py) y devuelve las medidas por página en JSON,
# sin mover 500 MB de HTML; «--informe medidas.json» corre en GitHub: añade Search Console, decide y escribe el informe.
MODO = sys.argv[1] if len(sys.argv) > 1 else '--medir'
ARG = sys.argv[2] if len(sys.argv) > 2 else 'www'
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if '__file__' in globals() else '.'
D = os.path.join(R, 'calidad')
WWW = os.path.expanduser('~/' + ARG) if MODO == '--medir' and not ARG.startswith('/') else ARG
SSH = os.environ.get('SSH', ''); DEST = os.environ.get('SG_DEST', '')
HOY = datetime.date.today()
FUERA = re.compile(r'/(eliminar|privado[^/]*|admin[^/]*\.html|panel|marketing|ir|core|node_modules|tiktok|youtube|\.well-known)(/|$)')

# Tipos de página: la ruta decide. «protegida» = contenido central de AURZANE que nunca se propone sacar de Google
# (se marca para mejorar si hace falta, pero no para quitar).
TIPOS = [
    ('Fichas de universidades', r'^nexus\.aurzane\.com/universidades/[^/]+/[^/]+/$', False),
    ('Fichas de universidades en inglés', r'^nexus\.aurzane\.com/en/universities/.+/$', False),
    ('Ciudades y países de NEXUS', r'^nexus\.aurzane\.com/universidades/[^/]+/(ciudad/[^/]+/)?$', False),
    ('Carreras y guías de NEXUS', r'^nexus\.aurzane\.com/', False),
    ('Fichas de libros', r'^aurzane\.com/(biblioteca/libro|libros)/', False),
    ('Biblioteca', r'^aurzane\.com/biblioteca/', False),
    ('Artículos', r'^aurzane\.com/(articulos|en/articles)/', False),
    ('Temas', r'^aurzane\.com/temas/', False),
    ('Frases', r'^aurzane\.com/frases/', False),
    ('Guías de MIND', r'^mind\.aurzane\.com/guias/', True),
    ('Tests', r'^(mind|live)\.aurzane\.com/test-de-', True),
    ('Técnicas y ejercicios', r'^mind\.aurzane\.com/(tecnicas|ejercicios)', True),
    ('Calculadoras', r'^(build|live|nexus)\.aurzane\.com/calculadora-', True),
    ('Cursos', r'^learn\.aurzane\.com/', True),
    ('OVP', r'^ovp\.aurzane\.com/', True),
    ('Páginas legales y de la marca', r'^aurzane\.com/(privacidad|cookies|aviso-legal|condiciones|contacto|sobre-aurzane|politica-editorial)\.html$', True),
    ('Otras', r'.', False),
]
TIPOS = [(n, re.compile(p), prot) for n, p, prot in TIPOS]


def tipo_de(url):
    for n, p, prot in TIPOS:
        if p.search(url): return n, prot
    return 'Otras', False


def remoto(orden, t=120):
    if not SSH or not DEST: return ''
    try: return subprocess.run(SSH.split() + [DEST, orden], capture_output=True, text=True, timeout=t).stdout
    except Exception as e: print('remoto', e); return ''


def pedir(url, datos=None, cab=None):
    cuerpo = json.dumps(datos).encode() if isinstance(datos, dict) else (urllib.parse.urlencode(datos).encode() if datos else None)
    h = dict(cab or {}); h.setdefault('Content-Type', 'application/json' if isinstance(datos, dict) else 'application/x-www-form-urlencoded')
    with urllib.request.urlopen(urllib.request.Request(url, data=cuerpo, headers=h), timeout=60) as r: return json.load(r)


# ---------------------------------------------------------------- 1. leer páginas
RX_QUITAR = re.compile(r'<(script|style|noscript|svg|nav|header|footer|aside|form|template)\b[^>]*>.*?</\1>', re.S | re.I)
RX_FRASES = re.compile(r'(?<=[.!?¿¡])\s+|\n+')


ULTIMOS_DATOS = 0


def texto_de(fuente):
    m = re.search(r'<main\b[^>]*>(.*)</main>', fuente, re.S | re.I)
    s = m.group(1) if m else (re.search(r'<body\b[^>]*>(.*)</body>', fuente, re.S | re.I) or [None, fuente])[1]
    s = RX_QUITAR.sub(' ', s)
    # 20/12/2026: datos propios = elementos de lista sin enlace (por ejemplo, cada carrera de una ficha) y filas de tabla.
    # Una ficha con 200 carreras oficiales aporta, aunque sus frases sean de plantilla.
    global ULTIMOS_DATOS
    ULTIMOS_DATOS = sum(1 for li in re.findall(r'<li\b[^>]*>(.*?)</li>', s, re.S | re.I) if '<a ' not in li and len(re.sub(r'<[^>]+>', ' ', li).split()) >= 2) \
        + len(re.findall(r'<tr\b', s, re.I)) + len(re.findall(r'<dd\b', s, re.I))   # 21/12/2026: también cada dato de una lista de datos (<dd>): admisión, matrícula, sueldos...
    s = re.sub(r'<(br|p|li|h[1-6]|div|section|tr|dd|dt|summary|details|blockquote)\b[^>]*>', '\n', s, flags=re.I)
    return html.unescape(re.sub(r'<[^>]+>', ' ', s))


def norm_frase(f, p):
    f = f.lower()
    for nom in {p['h1'].lower(), p['titulo'].split('|')[0].split(':')[0].strip().lower()}:
        if len(nom) > 3: f = f.replace(nom, '#')
    f = re.sub(r'\d[\d.,]*', '0', f)
    return re.sub(r'\s+', ' ', f).strip()



paginas = []
for host in (sorted(os.listdir(WWW)) if MODO == '--medir' else []):
    raiz = os.path.join(WWW, host, 'public_html')
    if not os.path.isdir(raiz): continue
    for dp, dn, fn in os.walk(raiz):
        for f in fn:
            if not f.endswith('.html'): continue
            ruta = os.path.join(dp, f); rel = os.path.relpath(ruta, raiz).replace(os.sep, '/')
            if FUERA.search('/' + rel): continue
            url = host + '/' + (rel[:-10] if rel.endswith('index.html') else rel)
            try: s = open(ruta, encoding='utf-8', errors='ignore').read()
            except Exception: continue
            cab = s[:8000]
            rob = re.search(r'<meta[^>]+name=["\']robots["\'][^>]+content=["\']([^"\']+)', cab, re.I)
            can = re.search(r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']https?://([^"\']+)', cab, re.I)
            fuera = bool(rob and 'noindex' in rob.group(1).lower()) or bool(can and can.group(1).rstrip('/') != url.rstrip('/'))
            if re.search(r'http-equiv=["\']refresh', cab, re.I): continue   # redirecciones
            tit = html.unescape((re.search(r'<title>(.*?)</title>', cab, re.S | re.I) or [None, ''])[1]).strip()
            h1 = html.unescape(re.sub(r'<[^>]+>', '', (re.search(r'<h1\b[^>]*>(.*?)</h1>', s, re.S | re.I) or [None, ''])[1])).strip()
            txt = texto_de(s)
            enl = set(re.findall(r'href=["\'](?:https?://([a-z.]*aurzane\.com))?(/[^"\'#?]*)', s))
            t, prot = tipo_de(url)
            js = len(txt.split()) < 60 and bool(re.search(r'\.from\(|fetch\(|location\.search', s))   # se rellena con JavaScript
            pg = {'js': js, 'url': url, 'tipo': t, 'prot': prot, 'fuera': fuera, 'titulo': tit[:120], 'h1': h1[:120],
                  'enl': [(h or host) + p for h, p in enl], 'kb': len(s) // 1024, 'palabras': len(txt.split()), 'datos': ULTIMOS_DATOS}
            # las frases se guardan ya normalizadas y como huella corta (el servidor tiene poca memoria para 30.000 textos)
            pg['frases'] = [(hashlib.blake2b(norm_frase(x.strip(), pg).encode(), digest_size=8).digest(), len(x.split()), x.strip())
                            for x in RX_FRASES.split(txt) if len(x.split()) >= 4]
            paginas.append(pg)
if MODO == '--informe':
    paginas = json.load(open(ARG, encoding='utf-8'))
print('páginas leídas:', len(paginas), file=sys.stderr)
POR_URL = {p['url']: p for p in paginas}

# ---------------------------------------------------------------- 2. plantilla (frases repetidas en el mismo tipo)
grupos = collections.defaultdict(list)
for p in paginas: grupos[p['tipo']].append(p)
# Plantilla a dos niveles: frases comunes en el tipo de página y, además, en la misma carpeta (por ejemplo, el bloque
# «estudiar en Suiza» que llevan todas las fichas suizas). Las dos cuentan como plantilla.
def comunes_de(ps):
    if len(ps) < 8: return set()
    cuenta = collections.Counter()
    for p in ps: cuenta.update({h for h, _, _ in p['frases']})
    umbral = max(3, int(len(ps) * 0.25))
    return {h for h, n in cuenta.items() if n >= umbral}
carpetas = collections.defaultdict(list)
for p in paginas:
    if MODO == '--medir': carpetas[p['tipo'] + '|' + p['url'].rstrip('/').rsplit('/', 1)[0]].append(p)
com_carpeta = {k: comunes_de(v) for k, v in carpetas.items()}
for t, ps in (grupos.items() if MODO == '--medir' else []):
    comunes_t = comunes_de(ps)
    for p in ps:
        comunes = comunes_t | com_carpeta.get(p['tipo'] + '|' + p['url'].rstrip('/').rsplit('/', 1)[0], set())
        unicas = [(n, x) for h, n, x in p['frases'] if h not in comunes]
        p['propias'] = sum(n for n, _ in unicas)
        p['plantilla'] = round(1 - p['propias'] / max(1, sum(n for _, n, _ in p['frases'])), 2)
        p['unico'] = ' '.join(x.lower() for _, x in unicas); p['frases'] = None

# ---------------------------------------------------------------- 3. casi duplicadas (minhash del texto único: rápido)
# 23/12/2026: semillas de 64 bits. Con las de 32 bits, «h ^ k» solo cambiaba la mitad baja de una huella de 64 bits y el mínimo
# era siempre la misma frase en los 12 valores: bastaba con compartir UNA frase de cinco palabras para salir «casi duplicada»
# (fichas con un 6 % de texto en común salían en el mismo grupo). Ahora cada semilla elige de verdad una frase distinta.
# El informe lleva metodo_v = 2: los generadores no usan las listas de informes anteriores (con duplicadas falsas).
SEM = [0x9E3779B97F4A7C15, 0xBF58476D1CE4E5B9, 0x94D049BB133111EB, 0xD6E8FEB86659FD93, 0xA0761D6478BD642F, 0xE7037ED1A0B428DB,
       0x8EBC6AF09C88C6E3, 0x589965CC75374CC3, 0x1D8E4E27C47D124F, 0xC2B2AE3D27D4EB4F, 0x165667B19E3779F9, 0x27D4EB2F165667C5]
# 23/12/2026: también las páginas fuera de Google, para saber cuáles estarían listas para volver (veredicto «si volviera»). Las de
# Google solo cuentan como duplicadas entre ellas (una copia fuera de Google no las perjudica); las de fuera, frente a todas.
for p in (paginas if MODO == '--medir' else []):
    w = p['unico'].split()
    if len(w) < 40: p['mh'] = None; continue
    hs = {int.from_bytes(hashlib.blake2b(' '.join(w[i:i + 5]).encode(), digest_size=8).digest(), 'big') for i in range(len(w) - 4)}
    p['mh'] = [min(h ^ k for h in hs) for k in SEM]
cubos = collections.defaultdict(list)
for i, p in enumerate(paginas):
    if p.get('mh'):
        for b in range(6): cubos[(b, p['mh'][2 * b], p['mh'][2 * b + 1])].append(i)
padre = list(range(len(paginas)))
def raiz(i):
    while padre[i] != i: padre[i] = padre[padre[i]]; i = padre[i]
    return i
for idx in cubos.values():
    if len(idx) < 2 or len(idx) > 500: continue
    for j in idx[1:]:
        if sum(a == b for a, b in zip(paginas[idx[0]]['mh'], paginas[j]['mh'])) >= 9: padre[raiz(j)] = raiz(idx[0])   # parecido de 3/4 o más
clus = collections.defaultdict(list)
for i, p in enumerate(paginas):
    if p.get('mh'): clus[raiz(i)].append(i)
for c in clus.values():
    if len(c) > 1:
        dentro = [i for i in c if not paginas[i]['fuera']]
        for i in c:
            if paginas[i]['fuera']: paginas[i]['dup_si_vuelve'] = len(dentro) + 1
            elif len(dentro) > 1: paginas[i]['dup'] = len(dentro)

# ---------------------------------------------------------------- 4. enlaces internos
entran = collections.Counter()
for p in (paginas if MODO == '--medir' else []):
    for u in set(p['enl']):
        u2 = u.rstrip('/') + '/' if not u.endswith('.html') else u
        u2 = re.sub(r'index\.html$', '', u2)
        if u2 in POR_URL and u2 != p['url']: entran[u2] += 1

if MODO == '--medir':
    CAMPOS = ('url', 'tipo', 'prot', 'fuera', 'js', 'titulo', 'palabras', 'propias', 'plantilla', 'kb', 'datos')
    json.dump([dict({k: p[k] for k in CAMPOS}, dup=p.get('dup', 0), entran=entran.get(p['url'], 0), **({'dsv': p['dup_si_vuelve']} if p.get('dup_si_vuelve') else {}))
               for p in paginas], sys.stdout, ensure_ascii=False)
    raise SystemExit(0)

# ---------------------------------------------------------------- 5. datos de Google (Search Console, 90 días)
gsc = {}
try:
    app = json.loads(remoto('cat www/aurzane.com/privado-youtube/app.json 2>/dev/null') or '{}')
    rt = remoto('cat www/aurzane.com/privado-youtube/refresh_gsc 2>/dev/null').strip()
    if app.get('client_id') and rt:
        tk = pedir('https://oauth2.googleapis.com/token', {'client_id': app['client_id'], 'client_secret': app['client_secret'], 'refresh_token': rt, 'grant_type': 'refresh_token'})['access_token']
        AUT = {'Authorization': 'Bearer ' + tk}
        sitios = [s['siteUrl'] for s in pedir('https://www.googleapis.com/webmasters/v3/sites', cab=AUT).get('siteEntry', []) if 'aurzane' in s['siteUrl'] and s.get('permissionLevel') != 'siteUnverifiedUser']
        if any(s.startswith('sc-domain:') for s in sitios): sitios = [s for s in sitios if s.startswith('sc-domain:')]
        ini, fin = (HOY - datetime.timedelta(days=93)).isoformat(), (HOY - datetime.timedelta(days=3)).isoformat()
        for s in sitios:
            inicio = 0
            while True:
                r = pedir('https://www.googleapis.com/webmasters/v3/sites/' + urllib.parse.quote(s, safe='') + '/searchAnalytics/query',
                          {'startDate': ini, 'endDate': fin, 'dimensions': ['page'], 'rowLimit': 25000, 'startRow': inicio}, AUT)
                lote = r.get('rows', [])
                for x in lote:
                    u = re.sub(r'^https?://', '', x['keys'][0]).split('#')[0].split('?')[0]
                    a = gsc.setdefault(u, [0, 0]); a[0] += x['clicks']; a[1] += x['impressions']
                if len(lote) < 25000: break
                inicio += 25000
        print('Search Console: páginas con datos', len(gsc))
    else: print('Search Console sin conectar: se sigue sin datos de Google')
except Exception as e: print('Search Console:', str(e)[:150])

# ---------------------------------------------------------------- 6. veredicto
VERED = {'valiosa': 'Valiosa', 'mejorable': 'Mejorable', 'plantilla': 'Hecha en serie (plantilla)', 'vacia': 'Casi vacía', 'duplicada': 'Casi duplicada', 'fuera': 'Ya fuera de Google'}
def juzgar(p, c, dup):
    if c >= 5 or p['propias'] >= 400 or p.get('datos', 0) >= 20: return 'valiosa'   # 20+ datos propios (carreras, filas): catálogo útil
    if p['palabras'] < 120: return 'vacia'   # incluye las que se rellenan con JavaScript (p['js']): Google suele verlas vacías o duplicadas
    if dup > 1: return 'duplicada'
    if p.get('datos', 0) >= 8: return 'mejorable'
    if p['propias'] < 120 and p['plantilla'] >= 0.6: return 'plantilla'
    if p['propias'] < 250: return 'mejorable'
    return 'valiosa'


for p in paginas:
    c, i = gsc.get(p['url'], [0, 0])
    p['clics'], p['impresiones'] = c, i; p.setdefault('entran', 0)
    p['veredicto'] = 'fuera' if p['fuera'] else juzgar(p, c, p.get('dup', 0))
    if p['fuera']: p['si_vuelve'] = juzgar(p, c, p.get('dsv', 0))   # 23/12/2026: qué sería si volviera a Google


def recomendacion(t, prot, cuenta, n):
    malas = cuenta['vacia'] + cuenta['plantilla'] + cuenta['duplicada']
    if not n or not malas: return 'Mantener: no hay problemas importantes.'
    parte = malas / max(1, n - cuenta['fuera'])
    if prot:
        return 'Enriquecer las páginas señaladas (texto propio, ejemplos, datos). Es contenido central: no se propone sacarlo de Google.'
    if parte >= 0.6:
        return ('La mayoría son páginas hechas en serie o casi vacías: sacar de Google las señaladas (noindex, siguen en la web) '
                'y dejar indexadas solo las que tienen texto propio o reciben clics. Después, enriquecer poco a poco las más buscadas.')
    return 'Sacar de Google solo las páginas señaladas como casi vacías o duplicadas, y enriquecer las «mejorables» con más visitas.'


res = {'metodo_v': 2, 'fecha': HOY.isoformat(), 'paginas': len(paginas), 'con_datos_google': bool(gsc), 'tipos': [], 'metodo': __doc__.split('Método')[1].split('Entradas:')[0].strip()}
for t, ps in sorted(grupos.items(), key=lambda z: -len(z[1])):
    cuenta = collections.Counter(p['veredicto'] for p in ps); prot = ps[0]['prot']
    ejemplo = lambda v, k=6: [{'url': 'https://' + p['url'], 'palabras_propias': p['propias'], 'datos_propios': p.get('datos', 0), 'con_javascript': p['js'], 'plantilla': p['plantilla'], 'clics': p['clics'], 'impresiones': p['impresiones'], 'enlaces_que_recibe': p['entran']}
                              for p in sorted((p for p in ps if p['veredicto'] == v), key=lambda p: (-p['impresiones'], p['propias']))[:k]]
    res['tipos'].append({'tipo': t, 'protegido': prot, 'paginas': len(ps), 'veredictos': {VERED[k]: cuenta.get(k, 0) for k in VERED},
                         'clics_90d': sum(p['clics'] for p in ps), 'impresiones_90d': sum(p['impresiones'] for p in ps),
                         'palabras_propias_mediana': sorted(p['propias'] for p in ps)[len(ps) // 2],
                         'recomendacion': recomendacion(t, prot, cuenta, len(ps)),
                         'ejemplos': {VERED[k]: ejemplo(k) for k in ('vacia', 'plantilla', 'duplicada', 'mejorable') if cuenta.get(k)}})
tot = collections.Counter(p['veredicto'] for p in paginas)
res['total'] = {VERED[k]: tot.get(k, 0) for k in VERED}
# listas completas (para aplicar después lo que Adrián decida): solo direcciones públicas y cifras
res['listas'] = {k: sorted('https://' + p['url'] for p in paginas if p['veredicto'] == k) for k in ('vacia', 'plantilla', 'duplicada')}
# 23/12/2026: fichas de universidades «mejorables» (para priorizar sus textos propios) y fichas fuera de Google que ya serían valiosas
# si volvieran (univ/data/retenidas_adsense.json las devuelve cuando Adrián lo decida).
_fichas = lambda p: p['tipo'].startswith('Fichas de universidades')
res['listas']['mejorable_fichas'] = sorted('https://' + p['url'] for p in paginas if _fichas(p) and p['veredicto'] == 'mejorable')
res['listas']['fuera_valiosa'] = sorted('https://' + p['url'] for p in paginas if _fichas(p) and p.get('si_vuelve') == 'valiosa')
res['fuera_si_vuelve'] = dict(collections.Counter(VERED[p['si_vuelve']] for p in paginas if _fichas(p) and p.get('si_vuelve')))
# 21/12/2026: páginas con impresiones en Google (90 días): las que se ven en Google no se sacan de él aunque salgan flojas; se mejoran
res['impresiones'] = {'https://' + p['url']: p['impresiones'] for p in paginas if p.get('impresiones', 0) >= 20}
os.makedirs(D, exist_ok=True)
json.dump(res, open(os.path.join(D, 'informe.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# informe legible
L = [f'# Contenido de poco valor: informe del {HOY.strftime("%d/%m/%Y")}', '',
     f'{len(paginas)} páginas revisadas en los 7 sitios' + (' con los datos de Google de los últimos 90 días.' if gsc else ' (sin datos de Google esta vez).'), '',
     '| Veredicto | Páginas |', '|---|---|'] + [f'| {k} | {v} |' for k, v in res['total'].items()] + [''] + (
     ['Fichas de universidades fuera de Google, juzgadas como si volvieran: ' + ', '.join(f'{k.lower()} {v}' for k, v in sorted(res['fuera_si_vuelve'].items(), key=lambda kv: -kv[1])) + '.', '']
     if res.get('fuera_si_vuelve') else []) + ['## Por tipo de página', '']
for t in res['tipos']:
    v = t['veredictos']
    L += [f'### {t["tipo"]} ({t["paginas"]} páginas{"; contenido central" if t["protegido"] else ""})', '',
          f'Valiosas {v["Valiosa"]} · mejorables {v["Mejorable"]} · en serie {v["Hecha en serie (plantilla)"]} · casi vacías {v["Casi vacía"]} · duplicadas {v["Casi duplicada"]} · ya fuera de Google {v["Ya fuera de Google"]}. '
          f'Palabras propias (mediana): {t["palabras_propias_mediana"]}. Google, 90 días: {t["clics_90d"]} clics y {t["impresiones_90d"]} impresiones.', '',
          f'**Qué hacer:** {t["recomendacion"]}', '']
    for k, ej in t['ejemplos'].items():
        L.append(f'- {k}: ' + ', '.join(f'[{e["url"].split("//")[1][:60]}]({e["url"]}) ({e["palabras_propias"]} palabras propias)' for e in ej[:3]))
    L.append('')
open(os.path.join(D, 'informe.md'), 'w', encoding='utf-8').write('\n'.join(L))
if SSH and DEST:
    subprocess.run(SSH.split() + [DEST, 'mkdir -p www/aurzane.com/privado-ai/control && cat > www/aurzane.com/privado-ai/control/calidad.json'],
                   input=json.dumps({k: v for k, v in res.items() if k not in ('listas', 'impresiones')}, ensure_ascii=False), text=True, timeout=120)
print(json.dumps(res['total'], ensure_ascii=False))
