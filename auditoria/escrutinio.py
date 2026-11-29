"""Escrutinio completo de AURZANE (29/11/2026, pedido de Adrián para AdSense): TODAS las URL de todos los sitemaps de los
siete dominios, sin muestras. Por página guarda lo que Google y AdSense miran: estado, redirecciones, indexable o no,
título, descripción, H1, canónica, texto principal (sin menú ni pie), texto propio frente a la plantilla, huella para
detectar páginas casi iguales, anuncios, licencias no comerciales, autoría o revisión profesional, datos estructurados,
imágenes sin texto alternativo, enlaces, idioma, peso y tiempo de respuesta.
Salida: auditoria/escrutinio/AAAA-MM-DD.csv.gz (una fila por URL) y AAAA-MM-DD-resumen.json."""
import re, os, csv, gzip, json, time, hashlib, datetime, collections, urllib.request, urllib.parse, concurrent.futures as cf
from html.parser import HTMLParser

DOM = ['aurzane.com', 'mind.aurzane.com', 'nexus.aurzane.com', 'live.aurzane.com', 'learn.aurzane.com', 'build.aurzane.com', 'ovp.aurzane.com']
UA = {'User-Agent': 'Mozilla/5.0 (AURZANE auditoria)'}
HILOS = int(os.environ.get('HILOS') or 10)
HOY = datetime.date.today().isoformat()
SAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'escrutinio')
os.makedirs(SAL, exist_ok=True)


def get(u, t=40, cuerpo=True):
    t0 = time.time()
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t)
        b = r.read() if cuerpo else b''
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
        return r.status, r.geturl(), r.headers.get('Content-Type', ''), b, int((time.time() - t0) * 1000)
    except urllib.error.HTTPError as e: return e.code, u, '', b'', int((time.time() - t0) * 1000)
    except Exception as e: return 0, u, str(e)[:60], b'', int((time.time() - t0) * 1000)


def sitemaps(dom):
    st, _, _, t, _ = get(f'https://{dom}/robots.txt')
    t = t.decode('utf-8', 'replace')
    print(f'  robots de {dom}: estado {st}, {len(t)} caracteres', flush=True)
    sm = re.findall(r'(?im)^sitemap:\s*(\S+)', t) or [f'https://{dom}/sitemap.xml']
    urls, vistos = [], set()
    while sm:
        s = sm.pop()
        if s in vistos: continue
        vistos.add(s); st, _, _, x, _ = get(s, 90); x = x.decode('utf-8', 'replace')
        locs = [l.replace('&amp;', '&') for l in re.findall(r'<loc>\s*([^<\s]+)\s*</loc>', x)]
        if '<sitemapindex' in x: sm += locs
        else: urls += [(s, l) for l in locs]
    return urls


class P(HTMLParser):
    SALTA = {'script', 'style', 'noscript', 'svg', 'template'}
    MARCO = {'nav', 'header', 'footer', 'aside', 'form'}

    def __init__(s):
        super().__init__(convert_charrefs=True)
        s.pila = []; s.txt = []; s.txt_todo = []; s.title = ''; s.en_title = False; s.h1 = []; s.en_h1 = False
        s.meta = {}; s.links = []; s.canon = ''; s.lang = ''; s.imgs = 0; s.sin_alt = 0; s.ld = []; s.en_ld = False; s.ldbuf = ''
        s.ads = 0; s.hreflang = 0; s.main = False; s.txt_main = []; s.en_main = 0

    def handle_starttag(s, tag, at):
        a = dict(at); s.pila.append(tag)
        if tag == 'html': s.lang = a.get('lang', '')
        if tag == 'title': s.en_title = True
        if tag == 'h1': s.en_h1 = True; s.h1.append('')
        if tag == 'main' or a.get('role') == 'main': s.en_main += 1
        if tag == 'meta':
            k = (a.get('name') or a.get('property') or '').lower()
            if k: s.meta[k] = a.get('content') or ''
        if tag == 'link':
            rel = (a.get('rel') or '').lower()
            if rel == 'canonical': s.canon = a.get('href') or ''
            if rel == 'alternate' and a.get('hreflang'): s.hreflang += 1
        if tag == 'a' and a.get('href'): s.links.append(a['href'])
        if tag == 'img':
            s.imgs += 1
            if not (a.get('alt') or '').strip() and a.get('alt') is None: s.sin_alt += 1
        if tag == 'ins' and 'adsbygoogle' in (a.get('class') or ''): s.ads += 1
        if tag == 'script' and (a.get('type') or '') == 'application/ld+json': s.en_ld = True; s.ldbuf = ''

    def handle_endtag(s, tag):
        if tag == 'title': s.en_title = False
        if tag == 'h1': s.en_h1 = False
        if tag == 'main' and s.en_main: s.en_main -= 1
        if tag == 'script' and s.en_ld: s.en_ld = False; s.ld.append(s.ldbuf)
        if tag in s.pila:
            while s.pila and s.pila.pop() != tag: pass

    def handle_data(s, d):
        if s.en_ld: s.ldbuf += d; return
        if s.en_title: s.title += d
        if s.en_h1 and s.h1: s.h1[-1] += d
        if any(t in s.SALTA for t in s.pila): return
        d = d.strip()
        if not d: return
        s.txt_todo.append(d)
        if not any(t in s.MARCO for t in s.pila): s.txt.append(d)
        if s.en_main: s.txt_main.append(d)


def simhash(palabras):
    v = [0] * 64
    for i in range(len(palabras) - 2):
        h = int(hashlib.md5(' '.join(palabras[i:i + 3]).encode()).hexdigest()[:16], 16)
        for b in range(64): v[b] += 1 if h >> b & 1 else -1
    return sum(1 << b for b in range(64) if v[b] > 0)


def plantilla(u):
    p = urllib.parse.urlparse(u); d, r = p.netloc, p.path
    reglas = [
        (r'^/universidades/[^/]+/ciudad/[^/]+/$', 'nexus: ciudad'), (r'^/universidades/[^/]+/[^/]+/$', 'nexus: ficha de universidad'),
        (r'^/universidades/[^/]+/$', 'nexus: país o sección'), (r'^/universidades/$', 'nexus: portada universidades'),
        (r'^/en/universities/[^/]+/$', 'nexus EN: ficha'), (r'^/en/cities/', 'nexus EN: ciudad'), (r'^/en/', 'nexus EN: otras'),
        (r'^/biblioteca/libro/', 'biblioteca: ficha de libro'), (r'^/biblioteca/tema/', 'biblioteca: tema'), (r'^/biblioteca/recientes/', 'biblioteca: estudios recientes'),
        (r'^/biblioteca/leer', 'biblioteca: lector'), (r'\.pdf$', 'PDF'), (r'^/biblioteca/', 'biblioteca: otras'),
        (r'^/libros/', 'tienda de libros'), (r'^/articulos/', 'artículos'), (r'^/en/articles/', 'artículos EN'), (r'^/frases/', 'frases'),
        (r'^/temas/', 'temas'), (r'^/catalogo/', 'catálogo'), (r'^/ai/|^/estudios/|^/obras/', 'obras publicadas por la IA'),
        (r'^/test-de-', 'test'), (r'^/ejercicios/', 'ejercicio'), (r'^/calculadora', 'calculadora'), (r'^/cursos?/', 'curso'), (r'^/guias?/', 'guía'),
    ]
    for rx, n in reglas:
        if re.search(rx, r): return n
    return 'otra página'


def analizar(item):
    sm, u = item
    st, fin, ct, b, ms = get(u)
    f = dict(url=u, sitemap=sm, dominio=urllib.parse.urlparse(u).netloc, plantilla=plantilla(u), estado=st, ms=ms, kb=round(len(b) / 1024, 1),
             redirige=fin if fin.rstrip('/') != u.rstrip('/') else '', tipo=ct.split(';')[0])
    if st != 200 or 'html' not in ct:
        return f
    h = b.decode('utf-8', 'replace'); p = P()
    try: p.feed(h)
    except Exception: pass
    txt = ' '.join(p.txt); main = ' '.join(p.txt_main) or txt
    pal = re.findall(r'\w+', main.lower())
    robots = (p.meta.get('robots', '') + ' ' + p.meta.get('googlebot', '')).lower()
    tipos = sorted({t for j in p.ld for t in re.findall(r'"@type"\s*:\s*"([^"]+)"', j)})
    internos = [l for l in p.links if l.startswith('/') or 'aurzane.com' in l]
    low = h.lower()
    f.update(title=re.sub(r'\s+', ' ', p.title).strip()[:200], title_len=len(p.title.strip()), desc_len=len(p.meta.get('description', '')),
             h1=len(p.h1), h1_txt=re.sub(r'\s+', ' ', (p.h1[0] if p.h1 else '')).strip()[:120], canonica=p.canon,
             canon_ok=int(not p.canon or p.canon.rstrip('/') == fin.rstrip('/')), noindex=int('noindex' in robots), lang=p.lang,
             palabras=len(pal), palabras_todo=len(re.findall(r'\w+', ' '.join(p.txt_todo))), simhash=format(simhash(pal), '016x') if len(pal) > 30 else '',
             texto_md5=hashlib.md5(' '.join(pal).encode()).hexdigest()[:12], ads=p.ads + ('adsbygoogle' in low and p.ads == 0),
             by_nc=int(bool(re.search(r'by[- ]nc|no comercial|non-?commercial', low))), revision=int(bool(re.search(r'revisad[oa] por|psic[oó]log[oa] (cl[ií]nic|colegiad|sanitari)', low))),
             esquema='|'.join(tipos)[:120], imgs=p.imgs, imgs_sin_alt=p.sin_alt, enlaces_int=len(internos), enlaces_ext=len(p.links) - len(internos),
             hreflang=p.hreflang, og_image=int(bool(p.meta.get('og:image'))),
             vacio=int(bool(re.search(r'(sin datos|no hay datos|pr[oó]ximamente|no disponible|en construcci[oó]n|lorem ipsum)', main.lower()))),
             muestra=main[:300].replace('\n', ' '))
    return f


def main():
    todas = []
    for d in DOM:
        x = sitemaps(d); print(d, len(x), 'URL en sus sitemaps', flush=True); todas += x
    vistos, lista = set(), []
    for sm, u in todas:
        if u not in vistos: vistos.add(u); lista.append((sm, u))
    print('Total sin repetir:', len(lista), flush=True)
    filas = []
    with cf.ThreadPoolExecutor(HILOS) as ex:
        for n, f in enumerate(ex.map(analizar, lista), 1):
            filas.append(f)
            if n % 1000 == 0: print(f'  {n} revisadas', flush=True)
    cols = sorted({k for f in filas for k in f}, key=lambda k: ['url', 'dominio', 'plantilla', 'estado'].index(k) if k in ['url', 'dominio', 'plantilla', 'estado'] else 9)
    with gzip.open(os.path.join(SAL, f'{HOY}.csv.gz'), 'wt', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=cols); w.writeheader(); w.writerows(filas)
    # resumen
    res = {'fecha': HOY, 'total': len(filas), 'por_dominio': collections.Counter(f['dominio'] for f in filas),
           'por_estado': collections.Counter(str(f['estado']) for f in filas), 'por_plantilla': {}}
    for pl in sorted({f['plantilla'] for f in filas}):
        g = [f for f in filas if f['plantilla'] == pl and f.get('palabras') is not None]
        if not g: res['por_plantilla'][pl] = {'n': sum(1 for f in filas if f['plantilla'] == pl)}; continue
        pw = sorted(f['palabras'] for f in g)
        res['por_plantilla'][pl] = {'n': sum(1 for f in filas if f['plantilla'] == pl), 'html_ok': len(g), 'mediana_palabras': pw[len(pw) // 2],
                                    'menos_de_150': sum(1 for x in pw if x < 150), 'menos_de_300': sum(1 for x in pw if x < 300),
                                    'noindex': sum(f['noindex'] for f in g), 'con_anuncios': sum(1 for f in g if f['ads']), 'by_nc': sum(f['by_nc'] for f in g),
                                    'con_revision': sum(f['revision'] for f in g), 'canon_mal': sum(1 for f in g if not f['canon_ok']),
                                    'sin_desc': sum(1 for f in g if f['desc_len'] < 50), 'h1_mal': sum(1 for f in g if f['h1'] != 1),
                                    'titulo_dup': sum(c - 1 for c in collections.Counter(f['title'] for f in g).values() if c > 1),
                                    'texto_identico': sum(c - 1 for c in collections.Counter(f['texto_md5'] for f in g).values() if c > 1)}
    json.dump(res, open(os.path.join(SAL, f'{HOY}-resumen.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1)[:6000])


if __name__ == '__main__':
    main()
