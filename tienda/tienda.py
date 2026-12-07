"""Tienda de libros de AURZANE (aurzane.com/libros/), con enlaces de afiliado de Amazon.

Cada semana:
  1. Comprueba en Google Books cada libro de la semilla (título y autor reales, portada, ISBN). Si no aparece, no se publica.
  2. Lee lo que más se busca en España (tendencias públicas de Google) y la IA propone libros reales relacionados
     o propios de la temporada. También rellena las secciones con menos libros, para que la tienda crezca variada.
     Todo pasa por la misma comprobación en Google Books antes de entrar.
  3. Genera la página de la tienda y libros.json (lo usan los tests y artículos para recomendar libros del tema).
No se copia nada de Amazon (sus normas de afiliados lo prohíben): los enlaces son búsquedas por ISBN con la etiqueta.
"""
import json, os, re, sys, time, html, datetime, unicodedata, urllib.request, urllib.parse
import sys as _s, os as _o; _s.path.insert(0, _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), '..', 'ai')); from ia_respaldo import generar as _respaldo   # IA de respaldo común
import xml.etree.ElementTree as ET

D = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('OUT', '/tmp/tienda')
TAG = 'z5464099v-21'
HOY = datetime.date.today().isoformat()
MES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'][datetime.date.today().month - 1]
os.makedirs(OUT, exist_ok=True)


def ocasion(f):
    """La guía cambia sola de nombre según la fecha: cuando acaba Navidad pasa a la siguiente ocasión."""
    md = (f.month, f.day)
    for ini, fin, nombre, primero in [((11, 1), (12, 31), 'Navidad y Reyes', None), ((1, 1), (1, 6), 'Reyes', None), ((2, 1), (2, 14), 'San Valentín', 'Relaciones y familia'),
                                      ((3, 8), (3, 19), 'el Día del Padre', 'Relaciones y familia'), ((4, 1), (4, 23), 'Sant Jordi y el Día del Libro', 'Novela y relatos'),
                                      ((4, 24), (5, 3), 'el Día de la Madre', 'Relaciones y familia'), ((6, 15), (8, 31), 'el verano', 'Novela y relatos'),
                                      ((9, 1), (9, 30), 'la vuelta a clase', 'Estudiar y aprender')]:
        if ini <= md <= fin: return nombre, primero
    return 'cualquier ocasión', None
OCASION, PRIMERA = ocasion(datetime.date.today())



def get(url, datos=None, cab=None, t=40):
    err = ''
    for i in range(2):
        try:
            rq = urllib.request.Request(url, data=datos, headers={'User-Agent': 'AURZANE-tienda/1.0', **(cab or {})})
            with urllib.request.urlopen(rq, timeout=t) as r: return r.status, r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            if e.code in (429, 503): err = f'HTTP {e.code}'; time.sleep(3); continue
            return e.code, e.read().decode('utf-8', 'replace')
        except Exception as e:
            err = str(e); time.sleep(3)
    return 0, err


def norm(t):
    t = unicodedata.normalize('NFD', str(t or '').lower())
    return re.sub(r'[^a-z0-9 ]', ' ', ''.join(c for c in t if unicodedata.category(c) != 'Mn')).split()


def slug(t): return '-'.join(norm(t))[:70]


def verificar(titulo, autor):
    """Busca el libro en Open Library y, si no, en Google Books; devuelve sus datos si el título y el autor coinciden de verdad."""
    ape = [w for w in norm(autor) if len(w) > 3 and w not in ('y', 'and')]
    pal = [w for w in norm(titulo) if len(w) > 2][:4]
    v = verificar_ol(titulo, autor, pal, ape)
    if v and v.get('portada'): return v
    g = verificar_gb(titulo, autor, pal, ape)
    if g and not g.get('portada') and v: g['portada'] = v['portada']
    return g or v


def verificar_gb(titulo, autor, pal, ape):
    for lang in ('&langRestrict=es', ''):
        q = urllib.parse.quote(f'intitle:{titulo} inauthor:{" ".join(ape[-1:]) or autor}')
        st, b = get(f'https://www.googleapis.com/books/v1/volumes?q={q}&maxResults=8&printType=books{lang}')
        if st != 200: continue
        for it in (json.loads(b).get('items') or []):
            v = it.get('volumeInfo', {})
            tv = set(norm(v.get('title', '') + ' ' + v.get('subtitle', '')))
            av = set(norm(' '.join(v.get('authors', []))))
            if not pal or not all(w in tv for w in pal[:3]) or (ape and not any(a in av for a in ape)): continue
            isbn = {x.get('type'): x.get('identifier') for x in v.get('industryIdentifiers', [])}
            img = (v.get('imageLinks') or {}).get('thumbnail', '')
            return {'isbn': isbn.get('ISBN_13') or isbn.get('ISBN_10') or '', 'portada': img.replace('http://', 'https://').replace('&edge=curl', ''),
                    'anio': (v.get('publishedDate') or '')[:4], 'editorial': v.get('publisher', ''), 'idioma': v.get('language', ''),
                    'resumen': re.sub(r'<[^>]+>', ' ', v.get('description', '') or '')[:420].strip()}
        time.sleep(1)
    return None


def verificar_ol(titulo, autor, pal, ape):
    """Respaldo: Open Library (si Google Books limita las consultas)."""
    st, b = get('https://openlibrary.org/search.json?' + urllib.parse.urlencode({'title': titulo, 'author': autor, 'limit': 8, 'fields': 'title,author_name,isbn,cover_i,first_publish_year,publisher,language'}))
    if st != 200: return None
    for v in json.loads(b).get('docs', []):
        tv, av = set(norm(v.get('title', ''))), set(norm(' '.join(v.get('author_name', []))))
        if not pal or not all(w in tv for w in pal[:3]) or (ape and not any(a in av for a in ape)): continue
        isbns = v.get('isbn') or []
        isbn = next((i for i in isbns if len(i) == 13 and i.startswith(('97884', '97884', '97898', '97895', '97896', '97897'))), '') or next((i for i in isbns if len(i) == 13), '')
        return {'isbn': isbn, 'portada': f'https://covers.openlibrary.org/b/id/{v["cover_i"]}-M.jpg?default=false' if v.get('cover_i') else '',
                'anio': str(v.get('first_publish_year', '')), 'editorial': (v.get('publisher') or [''])[0], 'idioma': 'spa' if 'spa' in (v.get('language') or []) else '', 'resumen': ''}
    # 17/11/2026: la búsqueda por campos no encuentra traducciones al español («Padre rico, padre pobre» está como «Rich Dad, Poor Dad»):
    # segunda búsqueda libre con el título y el apellido, aceptada solo si el autor coincide y hay pocos resultados.
    if ape:
        st, b = get('https://openlibrary.org/search.json?' + urllib.parse.urlencode({'q': titulo + ' ' + ape[-1], 'limit': 5, 'fields': 'title,author_name,isbn,cover_i,first_publish_year,publisher,language'}))
        if st == 200:
            j = json.loads(b)
            if 0 < j.get('numFound', 0) <= 20:
                for v in j.get('docs', []):
                    av = set(norm(' '.join(v.get('author_name', []))))
                    if not any(a in av for a in ape) or not v.get('cover_i'): continue
                    isbns = v.get('isbn') or []
                    isbn = next((i for i in isbns if len(i) == 13 and i.startswith('97884')), '') or next((i for i in isbns if len(i) == 13 and i.startswith(('97895', '97896', '97897', '97898'))), '')
                    return {'isbn': isbn, 'portada': f'https://covers.openlibrary.org/b/id/{v["cover_i"]}-M.jpg?default=false',
                            'anio': str(v.get('first_publish_year', '')), 'editorial': '', 'idioma': 'spa' if 'spa' in (v.get('language') or []) else '', 'resumen': ''}
    return None


def ia(prompt):
    """Gemini y, si agota su cupo, los modelos gratuitos de GitHub."""
    k = os.environ.get('GEMINI_API_KEY', '')
    for m in ('gemini-flash-latest', 'gemini-flash-lite-latest'):
        if not k: break
        st, b = get(f'https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={k}',
                    json.dumps({'contents': [{'parts': [{'text': prompt}]}], 'generationConfig': {'temperature': 0.4, 'responseMimeType': 'application/json'}}).encode(),
                    {'Content-Type': 'application/json'}, 90)
        if st == 200:
            try: return json.loads(b)['candidates'][0]['content']['parts'][0]['text']
            except Exception: pass
    return _respaldo(prompt, json_mode=True, temp=0.4)


def leer(n, d):
    try: return json.load(open(os.path.join(D, n), encoding='utf-8'))
    except Exception: return d


semilla = leer('semilla.json', {})
AF = leer('afiliados.json', {'programas': {}, 'awin_publicador': 0})
activos = set(leer('awin_activos.json', []))
if os.environ.get('AWIN_TOKEN'):
    st_a, b_a = get(f'https://api.awin.com/publishers/{AF["awin_publicador"]}/programmes?relationship=joined', cab={'Authorization': 'Bearer ' + os.environ['AWIN_TOKEN']})
    if st_a == 200:
        try:
            activos = {str(x.get('id')) for x in json.loads(b_a)} & set(AF['programas'])
            json.dump(sorted(activos), open(os.path.join(D, 'awin_activos.json'), 'w'), indent=1)
            print('::notice title=Tienda::Programas de Awin aceptados: ' + (', '.join(AF['programas'][i]['nombre'] for i in activos) or 'ninguno todavía'))
        except Exception as e: print('awin', e)
    else: print('awin: la API respondió', st_a)
def awin(mid, destino):
    return 'https://www.awin1.com/cread.php?' + urllib.parse.urlencode({'awinmid': mid, 'awinaffid': AF['awin_publicador'], 'ued': destino})
SECC = semilla['secciones']
cat = {x['id']: x for x in leer('catalogo.json', [])}
descartes = set(leer('descartes.json', []))
nuevos = []

# 1) semilla
INICIO = time.time()
pendientes_s = [l for l in semilla['libros'] if slug(l['titulo'] + ' ' + l['autor']) not in cat]
for l in pendientes_s[:25]:
    i = slug(l['titulo'] + ' ' + l['autor'])
    v = verificar(l['titulo'], l['autor']); time.sleep(0.4)
    if not v and l.get('original'): v = verificar(l['original'], l['autor']); time.sleep(0.4)   # traducciones que Open Library solo tiene con el título original
    if not v: print('sin verificar (se reintenta en la próxima pasada):', l['titulo']); continue
    cat[i] = {'id': i, 'titulo': l['titulo'], 'autor': l['autor'], 'temas': l['temas'], 'origen': 'semilla', 'fecha': HOY, **v}; nuevos.append(i)

# 2) tendencias de búsqueda + secciones con pocos libros
tend = []
st, b = get('https://trends.google.com/trending/rss?geo=ES')
if st == 200:
    try: tend = [x.text for x in ET.fromstring(b.encode()).iter('title')][1:31]
    except Exception as e: print('tendencias', e)
print('tendencias:', len(tend))
cuenta = {}
for x in cat.values():
    for t in x['temas']: cuenta[SECC.get(t, t)] = cuenta.get(SECC.get(t, t), 0) + 1
flojas = sorted(set(SECC.values()), key=lambda s: cuenta.get(s, 0))[:4]
ya = '; '.join(f'{x["titulo"]} ({x["autor"]})' for x in list(cat.values())[:150])
r = ia(f'Eres el librero de AURZANE, una web española de psicología y bienestar que también vende libros variados con enlace de Amazon. Estamos en {MES}.\n'
       f'Lo que más se busca hoy en Google España: {"; ".join(tend) or "(no disponible)"}.\n'
       f'Propón libros REALES (título y autor exactos, publicados y a la venta en español) para dos listas:\n'
       f'A) "tendencia": hasta 6 libros que alguien que busca esos temas, o en esta época del año (regalos, temporada, efemérides), querría comprar. Ignora tendencias de sucesos trágicos.\n'
       f'B) "crecer": 2 libros muy vendidos o muy recomendados para cada una de estas secciones con pocos libros: {", ".join(flojas)}.\n'
       f'No repitas estos: {ya}.\n'
       f'Claves de tema válidas: {", ".join(SECC)}. Los temas dicen de qué trata el libro, no las palabras de su título: una novela lleva solo «novela».\n'
       'Responde solo JSON: {"tendencia":[{"titulo":"","autor":"","temas":["clave"],"motivo":"<por qué ahora, 1 frase corta>"}],"crecer":[{"titulo":"","autor":"","temas":["clave"]}]}')
try: prop = json.loads(re.search(r'\{.*\}', r, re.S).group(0)) if r else {}
except Exception: prop = {}
for tipo in ('tendencia', 'crecer'):
    for l in (prop.get(tipo) or [])[:10]:
        if time.time() - INICIO > 900: break
        if not l.get('titulo') or not l.get('autor'): continue
        i = slug(l['titulo'] + ' ' + l['autor'])
        if i in cat:
            if tipo == 'tendencia': cat[i].update(tendencia=l.get('motivo', ''), tendencia_fecha=HOY)
            continue
        if i in descartes: continue
        v = verificar(l['titulo'], l['autor']); time.sleep(0.6)
        if not v: descartes.add(i); print('la IA propuso uno que no aparece en Google Books:', l['titulo'], '·', l['autor']); continue
        temas = [t for t in (l.get('temas') or []) if t in SECC] or ['ensayo']
        if 'novela' in temas: temas = ['novela']
        cat[i] = {'id': i, 'titulo': l['titulo'], 'autor': l['autor'], 'temas': temas, 'origen': tipo, 'fecha': HOY, **v}
        if tipo == 'tendencia': cat[i].update(tendencia=l.get('motivo', ''), tendencia_fecha=HOY)
        nuevos.append(i)

# 2b) «por qué lo recomendamos»: un párrafo breve por libro (una sola vez), para la ficha
sin_porque = [x for x in cat.values() if not x.get('porque')][:15]
if sin_porque and time.time() - INICIO < 1100:
    r = ia('Para cada libro escribe 2 frases en español de España, cálidas y concretas, sobre para quién es y qué aporta. '
           'Solo lo que se sabe con seguridad del libro; nada de cifras ni citas inventadas; sin rayas largas. '
           'Responde solo JSON {"<id>": "<texto>"}.\n' + '\n'.join(f'{x["id"]}: {x["titulo"]} de {x["autor"]}. {x.get("resumen", "")[:200]}' for x in sin_porque))
    try:
        pq = json.loads(re.search(r'\{.*\}', r, re.S).group(0)) if r else {}
        for k, v in pq.items():
            if k in cat and isinstance(v, str) and 40 < len(v) < 600: cat[k]['porque'] = v.replace('—', ',').strip()
    except Exception as e: print('porque', e)

# 3) salida
def amazon(x): return 'https://www.amazon.es/s?' + urllib.parse.urlencode({'k': x.get('isbn') or f'{x["titulo"]} {x["autor"]}', 'i': 'stripbooks', 'tag': TAG})

# Secciones de la tienda: una sola clasificación para los libros de pago elegidos y los de la biblioteca
TIENDA_S = {'ansiedad': 'Emociones, ansiedad y estrés', 'estres': 'Emociones, ansiedad y estrés', 'depresion': 'Emociones, ansiedad y estrés', 'burnout': 'Emociones, ansiedad y estrés',
            'emociones': 'Emociones, ansiedad y estrés', 'autoestima': 'Autoestima y desarrollo personal', 'autocompasion': 'Autoestima y desarrollo personal',
            'resiliencia': 'Autoestima y desarrollo personal', 'satisfaccion': 'Autoestima y desarrollo personal', 'bienestar': 'Autoestima y desarrollo personal',
            'habitos': 'Hábitos, salud y productividad', 'productividad': 'Hábitos, salud y productividad', 'autoeficacia': 'Hábitos, salud y productividad',
            'tdah': 'Hábitos, salud y productividad', 'sueno': 'Hábitos, salud y productividad', 'soledad': 'Relaciones y familia', 'relaciones': 'Relaciones y familia',
            'crianza': 'Relaciones y familia', 'personalidad': 'Mente y personalidad', 'duelo': 'Duelo y pérdidas', 'vocacional': 'Estudiar y aprender',
            'finanzas': 'Dinero y vivienda', 'vivienda': 'Dinero y vivienda', 'ciencia': 'Ciencia y tecnología', 'novela': 'Novela y relatos', 'ensayo': 'Ensayo e ideas',
            # macrotemas de la biblioteca
            'mente': 'Mente y personalidad', 'psicologia': 'Mente y personalidad', 'desarrollo': 'Autoestima y desarrollo personal', 'relatos': 'Novela y relatos',
            'desarrollo-humano': 'Relaciones y familia', 'clinica': 'Clínica y salud mental', 'aprendizaje': 'Estudiar y aprender', 'rendimiento': 'Hábitos, salud y productividad',
            'mente-digital': 'Ciencia y tecnología'}
ORDEN_S = list(dict.fromkeys(TIENDA_S.values()))

lista = sorted(cat.values(), key=lambda x: (x.get('tendencia_fecha', ''), x['fecha']), reverse=True)
# Portadas que ya no cargan (lección del AI Manager, 19/11/2026: «portada rota: El hombre en busca de sentido»):
# se prueba la portada guardada; si falla, la de Open Library por ISBN y luego la de Google Books por ISBN; si ninguna, sin portada
def portada_viva(u):
    try:
        rq = urllib.request.Request(u, method='HEAD', headers={'User-Agent': 'AURZANE-tienda/1.0'})
        with urllib.request.urlopen(rq, timeout=15) as r: return r.status == 200 and int(r.headers.get('Content-Length') or 1000) > 500
    except Exception: return False
for x in lista:
    if not x.get('portada') or portada_viva(x['portada']): continue
    otras = []
    if x.get('isbn'): otras += [f'https://covers.openlibrary.org/b/isbn/{x["isbn"]}-M.jpg?default=false']
    if x.get('isbn'):
        st_, b_ = get('https://www.googleapis.com/books/v1/volumes?q=isbn:' + x['isbn'])
        try: otras += [json.loads(b_)['items'][0]['volumeInfo']['imageLinks']['thumbnail'].replace('http://', 'https://').replace('&edge=curl', '')]
        except Exception: pass
    nueva = next((o for o in otras if portada_viva(o)), '')
    print('portada rota:', x['titulo'], '->', nueva or 'sin portada'); x['portada'] = nueva
json.dump(lista, open(os.path.join(D, 'catalogo.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(sorted(descartes), open(os.path.join(D, 'descartes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
hace35 = (datetime.date.today() - datetime.timedelta(days=35)).isoformat()
pub = [{'id': x['id'], 't': x['titulo'], 'a': x['autor'], 'temas': x['temas'], 's': TIENDA_S.get(x['temas'][0], 'Ensayo e ideas'), 'img': x.get('portada', ''),
        'u': amazon(x), 'f': f'https://aurzane.com/libros/{x["id"]}/', 'r': (x.get('resumen') or '')[:220], 'y': x.get('anio', ''), 'd': x['fecha'],
        'tend': x.get('tendencia', '') if x.get('tendencia_fecha', '') >= hace35 else ''} for x in lista]
json.dump(pub, open(os.path.join(OUT, 'libros.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
_afil = {k: {'n': v['nombre'], 'd': v['donde'], 'u': awin(k, v['url'])} for k, v in AF['programas'].items() if k in activos and v.get('url')}
if (AF.get('udemy') or {}).get('enlace'):   # Udemy por Impact (17/11/2026): ocupa el hueco «cursos» de LEARN, con cursos en español
    _afil = {'udemy': {'n': 'Udemy', 'd': 'cursos', 'u': AF['udemy']['enlace'] + '?u=' + urllib.parse.quote('https://www.udemy.com/courses/search/?q=curso&lang=es&sort=relevance', safe='')}, **_afil}
open(os.path.join(OUT, 'afiliados.js'), 'w', encoding='utf-8').write('window.__azAfil=' + json.dumps(_afil, ensure_ascii=False) + ';')
# versión .js para que los tests y artículos de los subdominios la carguen sin problemas de CORS
open(os.path.join(OUT, 'libros.js'), 'w', encoding='utf-8').write('window.__azLibros=' + json.dumps(pub, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + ';')

# catálogo completo de la tienda: los elegidos (de pago) + la biblioteca (gratis para leer aquí, y fichas de libros actuales con Amazon)
todo = [{'t': x['t'], 'a': x['a'], 'img': x['img'], 'f': x['f'], 'c': x['u'], 'p': 'p', 's': x['s'], 'd': x['d'], 'tend': x['tend'], 'y': x['y'], 'top': 1} for x in pub]
clave = lambda t: ' '.join([w for w in norm(t) if len(w) > 2][:3])
vistos = {clave(x['t']) for x in todo}
st, js = 0, ''
for _ in range(3):   # SiteGround a veces frena a GitHub con su verificación (202): se reintenta y, si no, se usa la última copia buena
    st, js = get('https://aurzane.com/biblioteca/catalogo.js', t=90)
    if st == 200 and js.lstrip().startswith(('window', 'var', 'const', '{', '/*')) and '"libros"' in js: break
    st = 0; time.sleep(20)
CACHE_B = os.path.join(D, 'biblioteca_cache.js')
if st == 200: open(CACHE_B, 'w', encoding='utf-8').write(js)
elif os.path.exists(CACHE_B): js = open(CACHE_B, encoding='utf-8').read(); st = 200; print('biblioteca: se usa la última copia guardada')
n_gratis = n_ref = 0
if st == 200:
    try:
        B = json.loads(js[js.index('{'):js.rstrip().rstrip(';').rindex('}') + 1])
        macro = {}
        for m in B['macrotemas']:
            for t in m['temas']: macro[str(t)] = m['id']
        for l in B['libros']:
            k = clave(l['titulo'])
            if l.get('tipo') == 'pdf': n_gratis += 1   # misma cifra que la biblioteca y la portada (cifras/cifras.py)
            if k in vistos:
                # si un libro elegido de pago también se puede leer gratis aquí, la tienda lo muestra como gratis
                if l.get('tipo') == 'pdf':
                    for x in todo:
                        if x.get('top') and clave(x['t']) == k: x.update(p='g', f=f'https://aurzane.com/biblioteca/libro/{l["id"]}.html', lic=l.get('licencia', ''))
                continue
            vistos.add(k)
            aut = (l.get('autores') or '').split(';')[0].strip()
            if ',' in aut and aut.count(',') == 1: a_, b_ = aut.split(','); aut = f'{b_.strip()} {a_.strip()}'
            gratis = l.get('tipo') == 'pdf'
            todo.append({'t': l['titulo'], 'a': aut, 'img': ('https://aurzane.com/biblioteca/' + l['portada']) if l.get('portada') else '',
                         'f': f'https://aurzane.com/biblioteca/libro/{l["id"]}.html', 'c': l.get('buscar') or '', 'p': 'g' if gratis else 'p',
                         's': TIENDA_S.get(macro.get(str(l.get('principal')), ''), 'Mente y personalidad'), 'd': l.get('alta', ''), 'tend': '', 'y': l.get('anio') or '',
                         'lic': l.get('licencia', '') if gratis else ''})
            if not gratis: n_ref += 1
    except Exception as e: print('biblioteca', e)
open(os.path.join(OUT, 'tienda.js'), 'w', encoding='utf-8').write('window.__azTienda=' + json.dumps(todo, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + ';')

E = html.escape
def tarjeta(x):
    img = f'<img src="{E(x["img"])}" alt="Portada de {E(x["t"])}" loading="lazy" width="128" height="192">' if x['img'] else f'<span class="sin">{E(x["t"])}</span>'
    return (f'<a class="libro" href="{E(x["f"])}"><span class="por">{img}</span><span class="dat"><span class="et pago">Amazon</span><b>{E(x["t"])}</b><span class="au">{E(x["a"])}</span>'
            + (f'<span class="tend">{E(x["tend"])}</span>' if x['tend'] else '') + '</span></a>')

# fichas de los libros elegidos: páginas propias para que Google las encuentre («libro X», «de qué trata X»)
TEST_S = {'ansiedad': ('https://mind.aurzane.com/test-de-ansiedad/', 'el test de ansiedad'), 'estres': ('https://mind.aurzane.com/test-de-estres/', 'el test de estrés'),
          'depresion': ('https://mind.aurzane.com/test-de-depresion/', 'el test de depresión'), 'burnout': ('https://mind.aurzane.com/test-de-burnout/', 'el test de burnout'),
          'autoestima': ('https://mind.aurzane.com/test-de-autoestima/', 'el test de autoestima'), 'autocompasion': ('https://mind.aurzane.com/test-de-autocompasion/', 'el test de autocompasión'),
          'resiliencia': ('https://mind.aurzane.com/test-de-resiliencia/', 'el test de resiliencia'), 'satisfaccion': ('https://mind.aurzane.com/test-de-satisfaccion-con-la-vida/', 'el test de satisfacción con la vida'),
          'bienestar': ('https://live.aurzane.com/test-de-bienestar/', 'el test de bienestar'), 'habitos': ('https://live.aurzane.com/test-de-habitos/', 'el test de hábitos'),
          'sueno': ('https://live.aurzane.com/test-de-sueno/', 'el test de sueño'), 'soledad': ('https://mind.aurzane.com/test-de-soledad/', 'el test de soledad'),
          'tdah': ('https://mind.aurzane.com/test-de-tdah/', 'el test de TDAH en adultos'), 'personalidad': ('https://mind.aurzane.com/test-de-personalidad/', 'el test de personalidad'),
          'vocacional': ('https://ovp.aurzane.com/portal.html', 'el test vocacional OVP'), 'autoeficacia': ('https://mind.aurzane.com/test-de-autoeficacia/', 'el test de autoeficacia'),
          'finanzas': ('https://build.aurzane.com/calculadora-sueldo-neto/', 'la calculadora de sueldo neto'), 'vivienda': ('https://build.aurzane.com/calculadora-hipoteca/', 'la calculadora de hipoteca')}
ficha_t = open(os.path.join(D, 'ficha.html'), encoding='utf-8').read()
urls = ['https://aurzane.com/libros/']
for x, c in zip(pub, lista):
    rel = [y for y in pub if y['s'] == x['s'] and y['id'] != x['id']][:4]
    tk = next((TEST_S[t] for t in x['temas'] if t in TEST_S), None)
    datos = ' · '.join(v for v in (x['y'], c.get('editorial', ''), ('ISBN ' + c['isbn']) if c.get('isbn') else '') if v)
    jl = json.dumps({'@context': 'https://schema.org', '@type': 'Book', 'name': x['t'], 'author': {'@type': 'Person', 'name': x['a']}, 'isbn': c.get('isbn') or None,
                     'image': x['img'] or None, 'datePublished': x['y'] or None, 'publisher': c.get('editorial') or None, 'inLanguage': 'es', 'url': x['f']}, ensure_ascii=False)
    # título de 60 caracteres como máximo (Google corta los largos): se recorta en este orden (auditoría final, 17/11/2026)
    _tt = next((c for c in (f"{x['t']}, de {x['a']}: de qué trata y dónde comprarlo", f"{x['t']}, de {x['a']}: de qué trata", f"{x['t']}, de {x['a']}", x['t']) if len(c) <= 60), x['t'][:60].rsplit(' ', 1)[0])
    rep = {'{{TITULO}}': E(_tt), '{{T}}': E(x['t']), '{{A}}': E(x['a']), '{{URL}}': x['f'], '{{AMZ}}': E(x['u']),
           '{{OTRAS}}': ''.join(f'<a class="btn2" href="{E(awin(k, v["busqueda"].replace("{q}", urllib.parse.quote(c.get("isbn") or (x["t"] + " " + x["a"])))))}" target="_blank" rel="sponsored nofollow noopener">Comprar en {E(v["nombre"])}</a>'
                                for k, v in AF['programas'].items() if k in activos and v.get('busqueda')), '{{SECCION}}': E(x['s']), '{{DATOS}}': E(datos),
           '{{IMG}}': (f'<img src="{E(x["img"])}" alt="Portada de {E(x["t"])}" width="260" height="390">' if x['img'] else f'<span class="sin">{E(x["t"])}</span>'),
           '{{OG}}': E(x['img'] or 'https://aurzane.com/og-portada.jpg'), '{{DESC}}': E((c.get('porque') or x['r'] or f'{x["t"]}, de {x["a"]}.')[:155]),
           '{{PORQUE}}': (f'<h2>Por qué lo recomendamos</h2><p>{E(c["porque"])}</p>' if c.get('porque') else ''),
           '{{RESUMEN}}': (f'<h2>De qué trata</h2><p>{E(c["resumen"])}</p>' if c.get('resumen') else ''),
           '{{TEND}}': (f'<p class="tend">Muy buscado este mes: {E(x["tend"])}</p>' if x['tend'] else ''),
           '{{TEST}}': (f'<aside class="test">¿Te interesa este tema? Haz <a href="{tk[0]}">{E(tk[1])}</a>: gratis, anónimo y con tu resultado explicado.</aside>' if tk else ''),
           '{{REL}}': ''.join(tarjeta(y) for y in rel), '{{JSONLD}}': jl.replace('</', '<\\/')}
    h_ = ficha_t
    for k_, v_ in rep.items(): h_ = h_.replace(k_, v_)
    os.makedirs(os.path.join(OUT, x['id']), exist_ok=True)
    open(os.path.join(OUT, x['id'], 'index.html'), 'w', encoding='utf-8').write(h_); urls.append(x['f'])
open(os.path.join(OUT, 'sitemap.xml'), 'w', encoding='utf-8').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                                                    + ''.join(f'<url><loc>{u}</loc><lastmod>{HOY}</lastmod></url>' for u in urls) + '</urlset>\n')

tendencia = [x for x in pub if x['tend']][:12]
estrella = next((x for x in tendencia if x['img']), None) or next((x for x in pub if x['img']), None)
jl = json.dumps({'@context': 'https://schema.org', '@type': 'ItemList', 'name': 'Tienda de libros AURZANE', 'numberOfItems': len(todo),
                 'itemListElement': [{'@type': 'ListItem', 'position': k + 1, 'url': x['f'], 'name': x['t']} for k, x in enumerate(pub[:60])]}, ensure_ascii=False)
# Guías propias de AURZANE (07/12/2026): las escritas por Adrián, en la tienda junto a los libros, con su foto y el enlace a la colección
def guias_propias():
    try: gs = json.loads(get('https://mind.aurzane.com/guias/indice.json', t=40)[1])
    except Exception as ex:
        try: gs = json.load(open(os.path.join(D, '..', 'guias-autor', 'web', 'indice.json'), encoding='utf-8'))
        except Exception: print('Sin índice de guías:', ex); return ''
    gs = [g for g in gs if g.get('foto')]
    if not gs: return ''
    vistos, el = set(), []
    for g in gs:   # una por tema para que se vea variado
        if g.get('tema') in vistos: continue
        vistos.add(g['tema']); el.append(g)
    el = (el + [g for g in gs if g not in el])[:8]
    n = len(gs) // 10 * 10
    tarj = ''.join(f'<a class="guia-p" href="https://mind.aurzane.com/guias/{E(g["slug"])}/" style="background-image:url(\'{E(g["foto"])}\')"><span><small>{E(g.get("nivel") or "Guía práctica")}</small><b>{E(g["titulo"])}</b></span></a>' for g in el)
    return (f'<section class="sec guias-propias"><h2>Guías de AURZANE</h2><p class="nota">Escritas y revisadas por Adrián Sánchez Samaniego, psicólogo clínico. '
            f'Qué significa tu resultado en cada test, qué hacer esta semana y cuándo pedir ayuda. Gratis y en PDF.</p><div class="guias-rej">{tarj}</div>'
            f'<p><a class="mas" style="display:inline-block" href="https://mind.aurzane.com/guias/">Ver las {n}+ guías</a></p></section>')


pag = open(os.path.join(D, 'plantilla.html'), encoding='utf-8').read()
n_pago = sum(1 for x in todo if x['p'] == 'p')
for k, v in {'{{N}}': f'{n_gratis + n_pago:,}'.replace(',', '.'), '{{NG}}': f'{n_gratis:,}'.replace(',', '.'), '{{NP}}': f'{n_pago:,}'.replace(',', '.'),
             '{{MES}}': MES, '{{FECHA}}': HOY, '{{JSONLD}}': jl.replace('</', '<\\/'), '{{SECCIONES_JS}}': json.dumps(ORDEN_S, ensure_ascii=False),
             '{{ESTRELLA}}': (f'<a class="estrella" href="{E(estrella["f"])}"><span class="por">{"<img src=" + chr(34) + E(estrella["img"]) + chr(34) + " alt=" + chr(34) + "Portada de " + E(estrella["t"]) + chr(34) + ">" if estrella["img"] else ""}</span>'
                              f'<span class="dat"><small>LIBRO DE LA SEMANA</small><b>{E(estrella["t"])}</b><span class="au">{E(estrella["a"])}</span>'
                              f'<span class="txt">{E(estrella["tend"] or (cat.get(estrella["id"], {}).get("porque") or estrella["r"])[:200])}</span><span class="ver">Ver el libro</span></span></a>' if estrella else ''),
             '{{TENDENCIA}}': (f'<section class="sec destacada"><h2>Lo más buscado en {MES}</h2><p class="nota">Elegidos a partir de lo que más se busca en España estas semanas.</p><div class="rejilla">{"".join(tarjeta(x) for x in tendencia)}</div></section>' if tendencia else ''),
             '{{ESTATICO}}': ''.join(tarjeta(x) for x in pub), '{{OCASION}}': OCASION, '{{GUIAS}}': guias_propias()}.items():
    pag = pag.replace(k, v)
open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(pag)
print(f'::notice title=Tienda::{len(todo)} libros en la tienda ({len(pub)} elegidos, {n_ref} de la biblioteca con Amazon, {n_gratis} gratis); {len(nuevos)} nuevos esta vez ({sum(1 for i in nuevos if cat[i]["origen"] == "tendencia")} por tendencias)')

# 4) guía de regalos de temporada (Navidad, Reyes, Sant Jordi, verano...): ideas por tipo de persona, con los libros elegidos

PARA = [('Para quien vive con estrés o ansiedad', 'Emociones, ansiedad y estrés'), ('Para quien quiere cambiar de hábitos', 'Hábitos, salud y productividad'),
        ('Para quien está en un momento de cambio', 'Autoestima y desarrollo personal'), ('Para padres, madres y parejas', 'Relaciones y familia'),
        ('Para quien empieza la universidad o duda qué estudiar', 'Estudiar y aprender'), ('Para curiosos de la mente', 'Mente y personalidad'),
        ('Para quien disfruta de una buena novela', 'Novela y relatos'), ('Para quien quiere entender el mundo', 'Ciencia y tecnología'),
        ('Para quien quiere ordenar sus finanzas', 'Dinero y vivienda'), ('Para quien está atravesando una pérdida', 'Duelo y pérdidas')]
if PRIMERA: PARA.sort(key=lambda x: x[1] != PRIMERA)   # en cada ocasión va primero lo que más se regala
bloques = []
for titulo_b, s_ in PARA:
    ls = [x for x in pub if x['s'] == s_ and x['img']][:4]
    if ls: bloques.append(f'<section class="sec"><h2>{E(titulo_b)}</h2><div class="rejilla">{"".join(tarjeta(x) for x in ls)}</div></section>')
if bloques:
    reg = open(os.path.join(D, 'plantilla.html'), encoding='utf-8').read()
    ini, fin = reg.index('<main class="w">'), reg.index('</main>')
    cuerpo = (f'<main class="w"><div class="hero" style="grid-template-columns:1fr"><div><h1>Libros para regalar en {E(OCASION)}</h1>'
              f'<p>Ideas según la persona: libros que se leen con gusto y ayudan de verdad, elegidos por AURZANE. Pulsa uno para ver de qué trata y su precio.</p></div></div>'
              + ''.join(bloques) + '<p><a class="mas" style="display:inline-block" href="/libros/">Ver toda la tienda de libros</a></p>'
              '<p class="aviso">Enlaces de afiliado de Amazon: si compras, AURZANE recibe una pequeña comisión y a ti no te cuesta más.</p>')
    reg = reg[:ini] + cuerpo + reg[fin:]
    reg = re.sub(r'<script src="/libros/tienda.js" defer></script>\s*<script>.*?</script>', '', reg, flags=re.S)
    reg = reg.replace('<title>Tienda de libros: gratis y de pago, psicología, novela y más | AURZANE</title>', f'<title>Libros para regalar en {E(OCASION)}: ideas por persona | AURZANE</title>')
    reg = reg.replace('<link rel="canonical" href="https://aurzane.com/libros/">', '<link rel="canonical" href="https://aurzane.com/libros/regalar/">')
    reg = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="Ideas de libros para regalar en {E(OCASION)}: para quien vive con estrés, para estudiantes, para amantes de la novela, para padres y más.">', reg)
    for k, v in {'{{N}}': '', '{{NG}}': '', '{{NP}}': '', '{{MES}}': MES, '{{FECHA}}': HOY, '{{JSONLD}}': '{}', '{{OCASION}}': OCASION, '{{GUIAS}}': ''}.items(): reg = reg.replace(k, v)
    os.makedirs(os.path.join(OUT, 'regalar'), exist_ok=True)
    open(os.path.join(OUT, 'regalar', 'index.html'), 'w', encoding='utf-8').write(reg)
    sm = open(os.path.join(OUT, 'sitemap.xml'), encoding='utf-8').read().replace('</urlset>', f'<url><loc>https://aurzane.com/libros/regalar/</loc><lastmod>{HOY}</lastmod></url></urlset>')
    open(os.path.join(OUT, 'sitemap.xml'), 'w', encoding='utf-8').write(sm)
