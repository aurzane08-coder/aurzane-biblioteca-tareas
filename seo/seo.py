"""SEO automático con Search Console (solo lectura).

Cada día:
  1. Lee las búsquedas reales de los últimos 28 días (consulta y página) de todas las propiedades de AURZANE.
  2. Páginas con muchas impresiones y pocos clics para su posición: la IA reescribe título y descripción
     usando las palabras con las que la gente las busca.
       - Páginas estáticas: se cambian en el servidor (copia del original en www/<sitio>/eliminar/seo-FECHA/).
       - Universidades: se guardan en univ/data/gsc_titulos.json y el generador del portal las usa.
       - Páginas que se regeneran solas (tienda, biblioteca, artículos) no se tocan.
     Como mucho 4 páginas al día y cada página una vez cada 45 días; seo/cambios.json guarda el antes y el después
     para medir si mejoró.
  3. Búsquedas con impresiones donde AURZANE sale lejos (posición > 12): la IA propone temas de artículo que
     ai/manager.py escribe (seo/temas.json).
  4. Resumen para el panel de resultados (seo/resumen.json).
Entradas: SSH, SG_DEST, GEMINI_API_KEY (y GITHUB_TOKEN como respaldo de IA).
"""
import json, os, re, subprocess, datetime, urllib.request, urllib.parse, collections, html
import sys as _s, os as _o; _s.path.insert(0, _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), '..', 'ai')); from ia_respaldo import generar as _respaldo   # IA de respaldo común

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(R, 'seo')
SSH = os.environ.get('SSH', ''); DEST = os.environ.get('SG_DEST', '')
HOY = datetime.date.today()
CTR_ESPERADO = {1: .28, 2: .15, 3: .10, 4: .07, 5: .05, 6: .04, 7: .03, 8: .025, 9: .02, 10: .018}
# las fichas de libros (biblioteca/libro/) sí se optimizan: si un generador las rehace, el paso «mantener» vuelve a poner el título nuevo
GENERADAS = re.compile(r'aurzane\.com/(libros|biblioteca/(?!libro/)|articulos|novedades|mapa|frases|marketing|ir|panel|colegios/contacto)/|/admin|portal\.html|mi-aurzane')
MAX_DIA = int(os.environ.get('SEO_MAX_DIA', '8'))   # páginas que la IA reescribe al día (16/11/2026: de 4 a 8, hay pocas con clics y muchas con impresiones)


def remoto(orden, entrada=None, t=120):
    if not SSH or not DEST: return ''
    try: return subprocess.run(SSH.split() + [DEST, orden], capture_output=True, text=True, timeout=t, input=entrada).stdout
    except Exception as e: print('remoto', e); return ''


def leer(n, d):
    try: return json.load(open(os.path.join(D, n), encoding='utf-8'))
    except Exception: return d


def guardar(n, v): json.dump(v, open(os.path.join(D, n), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


TILDES = {'guia': 'guía', 'guias': 'guías', 'admision': 'admisión', 'informacion': 'información', 'educacion': 'educación', 'ubicacion': 'ubicación',
          'analisis': 'análisis', 'pagina': 'página', 'paginas': 'páginas', 'tambien': 'también',
          'region': 'región', 'opinion': 'opinión', 'opiniones': 'opiniones', 'ingenieria': 'ingeniería', 'psicologia': 'psicología', 'matricula': 'matrícula',
          'catalogo': 'catálogo', 'numero': 'número', 'facil': 'fácil', 'rapido': 'rápido'}
MINUS = {'carreras', 'carrera', 'guía', 'guías', 'admisión', 'admisiones', 'información', 'resumen', 'análisis', 'precios', 'precio', 'opiniones', 'requisitos',
         'becas', 'facultades', 'ranking', 'listado', 'lista', 'qué', 'cómo', 'cuál', 'ideas', 'clave', 'y', 'de', 'del', 'la', 'las', 'los', 'el', 'en', 'para',
         'con', 'sin', 'por', 'e', 'o', 'u', 'a', 'al', 'su', 'sus', 'es', 'son', 'hay', 'gratis', 'online', 'pdf', 'notas', 'nota', 'corte', 'universidades',
         'universidad', 'estudiar', 'test', 'calculadora', 'libro', 'autor', 'trata', 'mensaje', 'personajes', 'capítulos', 'reseña', 'ubicación', 'sedes', 'web', 'oficial'}


def estilo_es(s):
    """Tildes que la IA olvida y mayúsculas al estilo español (solo la primera palabra y los nombres propios)."""
    def palabra(m):
        w = m.group(0); base = w.lower()
        if base in TILDES and not (w[0].isupper() and m.start() == 0 and False): base = TILDES[base]; w = base if w.islower() else base[0].upper() + base[1:]
        return w
    s = re.sub(r"[A-Za-zÁÉÍÓÚáéíóúÑñÜü]+", palabra, s)
    out = []; inicio = True
    for tok in re.split(r'(\s+)', s):
        lw = tok.lower()
        if not inicio and tok[:1].isupper() and lw in MINUS and out and not out[-1].rstrip().endswith((':', '.', '?', '¿', '|')): tok = lw
        if tok.strip(): inicio = False
        out.append(tok)
    return ''.join(out)


def pedir(url, datos=None, cab=None):
    cuerpo = json.dumps(datos).encode() if isinstance(datos, (dict, list)) else (urllib.parse.urlencode(datos).encode() if datos else None)
    h = dict(cab or {}); h.setdefault('Content-Type', 'application/json' if isinstance(datos, (dict, list)) else 'application/x-www-form-urlencoded')
    with urllib.request.urlopen(urllib.request.Request(url, data=cuerpo, headers=h), timeout=60) as r: return json.load(r)


def ia(prompt):
    k = os.environ.get('GEMINI_API_KEY', '').strip()
    for m in ['gemini-flash-latest', 'gemini-flash-lite-latest']:
        if not k: break
        try:
            r = pedir(f'https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={k}',
                      {'contents': [{'parts': [{'text': prompt}]}], 'generationConfig': {'temperature': .4, 'responseMimeType': 'application/json'}})
            return json.loads(''.join(p.get('text', '') for p in r['candidates'][0]['content']['parts']))
        except Exception as e: print('gemini', m, str(e)[:120])
    t = _respaldo(prompt, json_mode=True)
    try: return json.loads(t[min([i for i in (t.find('{'), t.find('[')) if i >= 0]):]) if t else None
    except Exception as e: print('respaldo IA', str(e)[:90]); return None


# ---------------------------------------------------------------- acceso
app = json.loads(remoto('cat www/aurzane.com/privado-youtube/app.json 2>/dev/null') or '{}')
rt = remoto('cat www/aurzane.com/privado-youtube/refresh_gsc 2>/dev/null').strip()
if not app.get('client_id') or not rt:
    guardar('resumen.json', {'fecha': HOY.isoformat(), 'conectado': False, 'aviso': 'Search Console sin conectar: entra en aurzane.com/youtube/?cuenta=gsc y autoriza con tu cuenta de Google.'})
    print('::warning title=SEO::Search Console sin conectar (aurzane.com/youtube/?cuenta=gsc)'); raise SystemExit(0)
tk = pedir('https://oauth2.googleapis.com/token', {'client_id': app['client_id'], 'client_secret': app['client_secret'], 'refresh_token': rt, 'grant_type': 'refresh_token'})['access_token']
AUT = {'Authorization': 'Bearer ' + tk}
sitios = [s['siteUrl'] for s in pedir('https://www.googleapis.com/webmasters/v3/sites', cab=AUT).get('siteEntry', []) if s.get('permissionLevel') != 'siteUnverifiedUser' and 'aurzane' in s['siteUrl']]
# si existe la propiedad de dominio, cubre todos los subdominios: no se suman las demás para no duplicar
if any(s.startswith('sc-domain:') for s in sitios): sitios = [s for s in sitios if s.startswith('sc-domain:')]
ini, fin = (HOY - datetime.timedelta(days=30)).isoformat(), (HOY - datetime.timedelta(days=3)).isoformat()
filas = []
for s in sitios:
    inicio = 0
    while True:
        r = pedir('https://www.googleapis.com/webmasters/v3/sites/' + urllib.parse.quote(s, safe='') + '/searchAnalytics/query',
                  {'startDate': ini, 'endDate': fin, 'dimensions': ['query', 'page'], 'rowLimit': 25000, 'startRow': inicio}, AUT)
        lote = r.get('rows', []); filas += [{'q': x['keys'][0], 'p': x['keys'][1], 'c': x['clicks'], 'i': x['impressions'], 'pos': x['position']} for x in lote]
        if len(lote) < 25000: break
        inicio += 25000
print('sitios', sitios, 'filas', len(filas))

# ---------------------------------------------------------------- resumen
por_q = collections.defaultdict(lambda: [0, 0, 0.0]); por_p = collections.defaultdict(lambda: [0, 0, 0.0])
for f in filas:
    for k, dic in ((f['q'], por_q), (f['p'], por_p)):
        a = dic[k]; a[0] += f['c']; a[1] += f['i']; a[2] += f['pos'] * f['i']
pos = lambda a: round(a[2] / a[1], 1) if a[1] else None
res = {'fecha': HOY.isoformat(), 'conectado': True, 'periodo': [ini, fin], 'clics': sum(f['c'] for f in filas), 'impresiones': sum(f['i'] for f in filas),
       'consultas': [[q, a[0], a[1], pos(a)] for q, a in sorted(por_q.items(), key=lambda z: -z[1][1])[:30]],
       'paginas': [[p, a[0], a[1], pos(a)] for p, a in sorted(por_p.items(), key=lambda z: -z[1][0] * 1000 - z[1][1])[:30]]}

# países desde los que llegan las búsquedas
paises = []
for s_ in sitios:
    try:
        r = pedir('https://www.googleapis.com/webmasters/v3/sites/' + urllib.parse.quote(s_, safe='') + '/searchAnalytics/query',
                  {'startDate': ini, 'endDate': fin, 'dimensions': ['country'], 'rowLimit': 60}, AUT)
        paises += [[x['keys'][0].upper(), x['clicks'], x['impressions'], round(x['position'], 1)] for x in r.get('rows', [])]
    except Exception as e: print('paises', e)
res['paises'] = sorted(paises, key=lambda z: -z[2])[:30]

# de qué parte de Google llega la gente (web, imágenes, Discover, noticias...) y a qué secciones (21/12/2026)
def _seccion(u):
    m = re.match(r'https?://([^/]+)/([^/?#]*)', u or '')
    return (m.group(1).replace('www.', '') + '/' + (m.group(2) if '.' not in m.group(2) else '')) if m else u
canales = {}
for tipo in ('web', 'image', 'video', 'news', 'discover', 'googleNews'):
    tot = collections.defaultdict(lambda: [0, 0])
    for s_ in sitios:
        try:
            r = pedir('https://www.googleapis.com/webmasters/v3/sites/' + urllib.parse.quote(s_, safe='') + '/searchAnalytics/query',
                      {'startDate': ini, 'endDate': fin, 'dimensions': ['page'], 'type': tipo, 'rowLimit': 25000}, AUT)
            for x in r.get('rows', []):
                a = tot[_seccion(x['keys'][0])]; a[0] += x['clicks']; a[1] += x['impressions']
        except Exception as e: print('canal', tipo, e)
    canales[tipo] = {'clics': sum(a[0] for a in tot.values()), 'impresiones': sum(a[1] for a in tot.values()),
                     'secciones': [[k, a[0], a[1]] for k, a in sorted(tot.items(), key=lambda z: -z[1][0] * 1000 - z[1][1])[:15]]}
    print('canal', tipo, canales[tipo]['clics'], canales[tipo]['impresiones'])
res['canales'] = canales

# ---------------------------------------------------------------- 2. títulos y descripciones
cambios = leer('cambios.json', [])
hace45 = (HOY - datetime.timedelta(days=45)).isoformat()
recientes = {c['url'] for c in cambios if c['fecha'] >= hace45}
cand = []
for p, a in por_p.items():
    if a[1] < 50 or p in recientes or GENERADAS.search(p) or '#' in p: continue
    ps = pos(a)
    if not ps or ps > 20: continue
    esperado = CTR_ESPERADO.get(max(1, round(ps)), .012)
    ctr = a[0] / a[1]
    if ctr < esperado * .6: cand.append((a[1] * (esperado - ctr), p, a, ps, ctr))
cand.sort(reverse=True)
univ_t = json.load(open(os.path.join(R, 'univ/data/gsc_titulos.json'), encoding='utf-8')) if os.path.exists(os.path.join(R, 'univ/data/gsc_titulos.json')) else {}
hechos = 0
for _, p, a, ps, ctr in cand[:MAX_DIA * 3]:
    if hechos >= MAX_DIA: break
    u = urllib.parse.urlparse(p); host = u.hostname or ''
    if not re.match(r'^([a-z0-9-]+\.)?aurzane\.com$', host): continue
    if u.query: continue   # páginas con parámetros (p. ej. leer.html?libro=) comparten un solo archivo: nunca se tocan
    ruta = u.path if not u.path.endswith('/') else u.path + 'index.html'
    if '..' in ruta or not re.match(r'^/[A-Za-z0-9/_.\-]*\.html$', ruta): continue
    es_univ = host == 'nexus.aurzane.com' and ruta.startswith('/universidades/')
    archivo = f'www/{host}/public_html{ruta}'
    fuente = remoto(f'cat {archivo} 2>/dev/null')
    mt = re.search(r'<title>(.*?)</title>', fuente, re.S); md = re.search(r'<meta name="description" content="([^"]*)"', fuente)
    if not mt: continue
    t0, d0 = html.unescape(mt.group(1).strip()), html.unescape(md.group(1)) if md else ''
    qs = sorted(((q_, x) for (q_, x) in ((f['q'], f) for f in filas if f['p'] == p)), key=lambda z: -z[1]['i'])[:12]
    lista = '\n'.join(f'- «{q_}»: {x["i"]} impresiones, {x["c"]} clics, posición {x["pos"]:.1f}' for q_, x in qs)
    j = ia('Eres SEO de AURZANE, una web española de psicología, bienestar, educación y orientación vocacional. '
           f'Esta página sale en Google en la posición media {ps} con {a[1]} impresiones pero solo {a[0]} clics.\nURL: {p}\nTítulo actual: {t0}\nDescripción actual: {d0}\n'
           f'Búsquedas reales con las que aparece:\n{lista}\n\nEscribe un título nuevo (máximo 60 caracteres) y una descripción nueva (entre 120 y 155 caracteres) en español, '
           'que respondan a lo que busca la gente con esas palabras, sin prometer nada que la página no tenga, sin mayúsculas sostenidas, sin rayas largas ni emojis, '
           'con ortografía española correcta (todas las tildes), mayúscula solo en la primera palabra y en nombres propios, sin prometer guías, PDF ni contenidos que la página no tenga, '
           'manteniendo «| AURZANE» o el nombre de la marca solo si cabe. Responde JSON: {"titulo": "...", "descripcion": "...", "motivo": "una frase"}')
    if not j or not j.get('titulo') or not (20 <= len(j['titulo']) <= 70) or not (80 <= len(j.get('descripcion', '')) <= 170): continue
    t1, d1 = j['titulo'].replace('—', ',').strip(), j['descripcion'].replace('—', ',').strip()
    t1, d1 = estilo_es(t1), estilo_es(d1)
    if es_univ:
        univ_t[p] = {'titulo': t1, 'desc': d1}
    else:
        nuevo = fuente.replace(mt.group(0), '<title>' + html.escape(t1, quote=False) + '</title>', 1)
        if md: nuevo = nuevo.replace(md.group(0), '<meta name="description" content="' + html.escape(d1) + '"', 1)
        nuevo = re.sub(r'(<meta property="og:title" content=")[^"]*(")', lambda m: m.group(1) + html.escape(t1) + m.group(2), nuevo, count=1)
        nuevo = re.sub(r'(<meta property="og:description" content=")[^"]*(")', lambda m: m.group(1) + html.escape(d1) + m.group(2), nuevo, count=1)
        copia = f'www/{host}/eliminar/seo-{HOY.isoformat()}{ruta}'
        orden = f'mkdir -p "$(dirname {copia})" && cp -p {archivo} {copia} && cat > {archivo}.seo-nuevo && mv {archivo}.seo-nuevo {archivo} && echo OK'
        if 'OK' not in remoto(orden, nuevo): print('no se pudo escribir', p); continue
    cambios.append({'fecha': HOY.isoformat(), 'url': p, 'antes': {'titulo': t0, 'desc': d0, 'clics': a[0], 'impresiones': a[1], 'ctr': round(ctr, 4), 'posicion': ps},
                    'despues': {'titulo': t1, 'desc': d1}, 'motivo': str(j.get('motivo', ''))[:200], 'consultas': [q_ for q_, _ in qs[:5]], 'via': 'univ' if es_univ else 'servidor'})
    hechos += 1; print('SEO', p, '->', t1)
if hechos and any(c['via'] == 'servidor' for c in cambios[-hechos:]):
    for h_ in {urllib.parse.urlparse(c['url']).hostname for c in cambios[-hechos:]}: remoto(f'site-tools-client domain-all update id={h_} flush_cache=1 >/dev/null 2>&1; true')
json.dump(univ_t, open(os.path.join(R, 'univ/data/gsc_titulos.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# mantener: si un generador ha rehecho una página cambiada en los últimos 120 días y ha vuelto el título viejo, se pone otra vez el nuevo
MANT = r'''
import json, sys, re, html, os
n = 0
for f, t0, t1, d1 in json.load(sys.stdin):
    f = os.path.expanduser('~/' + f)
    try: s = open(f, encoding='utf-8').read()
    except Exception: continue
    m = re.search(r'<title>(.*?)</title>', s, re.S)
    if not m or html.unescape(m.group(1).strip()) != t0: continue
    s = s.replace(m.group(0), '<title>' + html.escape(t1, quote=False) + '</title>', 1)
    s = re.sub(r'(<meta name="description" content=")[^"]*(")', lambda x: x.group(1) + html.escape(d1) + x.group(2), s, count=1)
    s = re.sub(r'(<meta property="og:title" content=")[^"]*(")', lambda x: x.group(1) + html.escape(t1) + x.group(2), s, count=1)
    s = re.sub(r'(<meta property="og:description" content=")[^"]*(")', lambda x: x.group(1) + html.escape(d1) + x.group(2), s, count=1)
    open(f, 'w', encoding='utf-8').write(s); n += 1
print('mantenidos', n)
'''
lista = []
for c in cambios:
    if c.get('via') != 'servidor' or c['fecha'] < (HOY - datetime.timedelta(days=120)).isoformat(): continue
    u = urllib.parse.urlparse(c['url']); ruta = u.path if not u.path.endswith('/') else u.path + 'index.html'
    if '..' in ruta or u.query: continue
    lista.append([f'www/{u.hostname}/public_html{ruta}', c['antes']['titulo'], c['despues']['titulo'], c['despues']['desc']])
if lista:
    print(remoto('python3 -c ' + __import__('shlex').quote(MANT), json.dumps(lista)).strip())
# evaluación: cómo les va a las páginas cambiadas hace más de 21 días
for c in cambios:
    if c['fecha'] <= (HOY - datetime.timedelta(days=21)).isoformat() and c['url'] in por_p:
        a = por_p[c['url']]; c['ahora'] = {'fecha': HOY.isoformat(), 'clics': a[0], 'impresiones': a[1], 'ctr': round(a[0] / a[1], 4) if a[1] else 0, 'posicion': pos(a)}
guardar('cambios.json', cambios[-300:])

# ---------------------------------------------------------------- 3. temas de artículo
temas = leer('temas.json', [])
ya = {t['consulta'] for t in temas}
lejos = [(q, a) for q, a in por_q.items() if a[1] >= 15 and (pos(a) or 99) > 12 and q not in ya and len(q.split()) >= 2][:40]
lejos.sort(key=lambda z: -z[1][1])
if lejos:
    j = ia('Eres editor de AURZANE (psicología, bienestar, aprendizaje, universidades y orientación vocacional, en español). Estas son búsquedas de Google con las que la web aparece '
           'pero lejos de las primeras posiciones:\n' + '\n'.join(f'- «{q}» ({a[1]} impresiones, posición {pos(a)})' for q, a in lejos[:25]) +
           '\n\nElige como mucho 5 que merezcan un artículo útil y riguroso (descarta las de marcas, nombres propios de personas, contenido adulto o temas sin relación) '
           'y escribe para cada una un título de artículo claro (máximo 80 caracteres) que responda a esa búsqueda. Asigna el mundo: mind (salud mental, emociones), live (hábitos, sueño, cuerpo), '
           'learn (estudio, aprendizaje), nexus (universidades, carreras, orientación vocacional) o build (trabajo, dinero, vivienda). Asigna el test relacionado si lo hay, de esta lista: '
           'ansiedad, depresion, autoestima, autocompasion, autoeficacia, burnout, estres, resiliencia, satisfaccion, soledad, tdah, personalidad, bienestar, habitos, sueno, vocacional; si ninguno encaja, "". '
           'Responde JSON: [{"consulta": "...", "titulo": "...", "mundo": "...", "test": "..."}]')
    for t in (j if isinstance(j, list) else []):
        if isinstance(t, dict) and t.get('consulta') in dict(lejos) and t.get('mundo') in ('mind', 'live', 'learn', 'nexus', 'build') and 15 <= len(t.get('titulo', '')) <= 100:
            temas.append({'consulta': t['consulta'], 'titulo': t['titulo'].replace('—', ','), 'mundo': t['mundo'], 'test': t.get('test') or '', 'fecha': HOY.isoformat()})

# ---------------------------------------------------------------- 3b. motor de crecimiento por países
# Cada día elige hasta 3 países (los que más aparecen sin recibir clics y, por turnos, países hispanohablantes donde casi no
# estamos) y la IA estudia qué busca allí la gente para proponer artículos adaptados a ese país y a sus productos.
PAISES = {'ESP': 'España', 'MEX': 'México', 'COL': 'Colombia', 'ARG': 'Argentina', 'PER': 'Perú', 'CHL': 'Chile', 'ECU': 'Ecuador', 'VEN': 'Venezuela',
          'BOL': 'Bolivia', 'GTM': 'Guatemala', 'DOM': 'República Dominicana', 'CRI': 'Costa Rica', 'PRY': 'Paraguay', 'URY': 'Uruguay', 'PAN': 'Panamá',
          'HND': 'Honduras', 'SLV': 'El Salvador', 'NIC': 'Nicaragua', 'PRI': 'Puerto Rico', 'CUB': 'Cuba', 'USA': 'Estados Unidos (hispanohablantes)'}
CRISIS = {'ESP': 'llamar al 024 (España, gratis, 24 horas)', 'MEX': 'llamar a la Línea de la Vida, 800 911 2000 (México, gratis, 24 horas)',
          'ARG': 'llamar al 135 (Argentina, Centro de Asistencia al Suicida)', 'CHL': 'llamar al *4141 (Chile, gratis, 24 horas)',
          'PER': 'llamar al 113, opción 5 (Perú)', 'USA': 'llamar o escribir al 988 (Estados Unidos, también en español)'}
pq = collections.defaultdict(list)
for s_ in sitios:
    try:
        r = pedir('https://www.googleapis.com/webmasters/v3/sites/' + urllib.parse.quote(s_, safe='') + '/searchAnalytics/query',
                  {'startDate': ini, 'endDate': fin, 'dimensions': ['country', 'query'], 'rowLimit': 25000}, AUT)
        for x in r.get('rows', []): pq[x['keys'][0].upper()].append((x['keys'][1], x['impressions'], x['clicks'], x['position']))
    except Exception as e: print('pais-consulta', e)
hace7 = (HOY - datetime.timedelta(days=7)).isoformat()
recientes_p = {t.get('pais') for t in temas if t.get('pais') and t.get('fecha', '') >= hace7}
imp = {p_[0]: (p_[2], p_[1]) for p_ in res.get('paises', [])}
def prioridad(c):
    i_, cl = imp.get(c, (0, 0))
    return i_ * (1 - min(cl / max(i_, 1) * 10, 0.9)) + (400 if i_ < 100 else 0)   # los países donde casi no estamos también tienen turno
elegidos = sorted([c for c in PAISES if c not in recientes_p], key=prioridad, reverse=True)[:3]
for c in elegidos:
    consultas = sorted(pq.get(c, []), key=lambda z: -z[1])[:25]
    lista = '\n'.join(f'- «{q}»: {i_} impresiones, posición {p_:.0f}' for q, i_, cl, p_ in consultas) or '(todavía casi no aparecemos en este país)'
    j = ia(f'Eres el estratega de crecimiento de AURZANE, una web en español de psicología y bienestar (mind, live), estudio y aprendizaje (learn), '
           f'universidades y orientación vocacional (nexus) y trabajo y dinero (build), con tests gratuitos, una tienda de libros y un buscador de universidades de 23 países. '
           f'Queremos más visitas desde {PAISES[c]}. Búsquedas reales de ese país con las que aparece la web:\n{lista}\n\n'
           'Propón 2 artículos que la gente de ese país busque de verdad y que podamos escribir con rigor, adaptados a su realidad (sus exámenes de ingreso, sistema educativo, '
           'palabras locales), evitando temas de noticias, marcas, personas concretas, contenido adulto o datos que cambian cada año. Para cada uno indica qué le ofreceremos para que '
           f'siga en la web: un test, libros de la tienda o el buscador de universidades. Títulos de máximo 80 caracteres que incluyan el país cuando tenga sentido. '
           'Mundo: mind, live, learn, nexus o build. Test relacionado de esta lista o "": ansiedad, depresion, autoestima, autocompasion, autoeficacia, burnout, estres, resiliencia, '
           'satisfaccion, soledad, tdah, personalidad, bienestar, habitos, sueno, vocacional. Responde JSON: [{"consulta": "búsqueda principal", "titulo": "...", "mundo": "...", "test": "...", "oferta": "test|libros|universidades"}]')
    for t in (j if isinstance(j, list) else [])[:2]:
        if isinstance(t, dict) and t.get('mundo') in ('mind', 'live', 'learn', 'nexus', 'build') and 15 <= len(t.get('titulo', '')) <= 100 and t['titulo'] not in {x['titulo'] for x in temas}:
            temas.append({'consulta': t.get('consulta') or t['titulo'], 'titulo': t['titulo'].replace('—', ','), 'mundo': t['mundo'], 'test': t.get('test') or '',
                          'oferta': t.get('oferta', ''), 'pais': c, 'pais_nombre': PAISES[c],
                          'crisis': f'Si el tema toca malestar intenso, añade que se puede {CRISIS.get(c, "llamar al número de emergencias del país")}. ', 'fecha': HOY.isoformat()})
    print('país', c, PAISES[c], len(consultas), 'búsquedas')
res['paises_trabajados'] = [[t['fecha'], t['pais_nombre'], t['titulo']] for t in temas if t.get('pais')][-12:][::-1]
guardar('temas.json', temas[-200:])

# ---------------------------------------------------------------- 3c. fichas de universidades más completas
# Las fichas que ya aparecen en Google pero tienen poco texto reciben una guía (unas 400 palabras y preguntas frecuentes)
# escrita solo con los datos de la propia ficha y lo general del país; el generador del portal la añade (univ/data/fichas_ia.json).
fi_ruta = os.path.join(R, 'univ', 'data', 'fichas_ia.json')
fichas = json.load(open(fi_ruta, encoding='utf-8')) if os.path.exists(fi_ruta) else {}
cand_u = sorted([(a[1], p) for p, a in por_p.items() if re.match(r'https://nexus\.aurzane\.com/universidades/[a-z0-9-]+/[a-z0-9-]+/$', p)
                 and '/ciudad/' not in p and p not in fichas and a[1] >= 5], reverse=True)
# 20/12/2026 (Adrián: «mejor solucionar poniendo información de valor que sacar de Google»): primero las fichas que el
# detector de contenido (calidad/informe.json) marca como en serie, duplicadas o mejorables, y de 6 a 40 al día.
try:
    _cal = json.load(open(os.path.join(R, 'calidad', 'informe.json'), encoding='utf-8')).get('listas', {})
    _flojas = set(_cal.get('plantilla', [])) | set(_cal.get('duplicada', [])) | set(_cal.get('vacia', []))
except Exception: _flojas = set()
cand_u = sorted(cand_u, key=lambda z: (z[1] not in _flojas, -z[0]))[:int(os.environ.get('FICHAS_DIA', '40'))]
for imp_, p in cand_u:
    u_ = urllib.parse.urlparse(p)
    fuente = remoto(f'cat www/nexus.aurzane.com/public_html{u_.path}index.html 2>/dev/null')
    if not fuente: continue
    texto = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<script.*?</script>|<style.*?</style>|<header.*?</header>|<footer.*?</footer>', ' ', fuente, flags=re.S))))[:4000]
    qs = [f['q'] for f in sorted((f for f in filas if f['p'] == p), key=lambda x: -x['i'])[:8]]
    j = ia('Eres orientador vocacional de AURZANE. Escribe una guía en español para futuros estudiantes interesados en esta institución, usando SOLO los datos de su ficha '
           'y conocimiento general y estable sobre el sistema universitario de su país. Prohibido inventar datos concretos de la institución (rankings, precios, notas, fechas, premios, número de alumnos). '
           f'Datos de la ficha:\n{texto}\n\nBúsquedas reales con las que la gente llega: {", ".join(qs)}\n\n'
           'Formato JSON: {"titulo": "máx. 70 caracteres", "parrafos": ["4 o 5 párrafos: qué tipo de institución es y qué se puede estudiar según su listado, '
           'cómo suele ser el acceso a la universidad en ese país, cómo elegir carrera y dónde confirmar requisitos, vida de estudiante en la ciudad en términos generales"], '
           '"faq": [{"p": "pregunta que la gente busca", "r": "respuesta de 2 o 3 frases sin datos inventados"}] (3 o 4)}. Sin rayas largas.')
    if isinstance(j, dict) and j.get('parrafos') and len(' '.join(j['parrafos']).split()) >= 250:
        fichas[p] = {'titulo': str(j.get('titulo', ''))[:90], 'parrafos': [str(x).replace('—', ',') for x in j['parrafos']][:6],
                     'faq': [{'p': str(f.get('p', '')), 'r': str(f.get('r', '')).replace('—', ',')} for f in j.get('faq', [])[:5] if isinstance(f, dict)], 'fecha': HOY.isoformat()}
        print('ficha ampliada', p)
json.dump(fichas, open(fi_ruta, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
res['fichas_ampliadas'] = len(fichas)

res['cambios_titulos'] = [[c['fecha'], c['url'], c['antes']['titulo'], c['despues']['titulo'], (c.get('ahora') or {}).get('ctr'), c['antes']['ctr']] for c in cambios[-15:]][::-1]
res['temas_nuevos'] = [[t['fecha'], t['consulta'], t['titulo']] for t in temas[-10:]][::-1]
guardar('resumen.json', res)
print(f'::notice title=SEO::{len(filas)} filas · {hechos} títulos mejorados · {len(temas)} temas en cola')
