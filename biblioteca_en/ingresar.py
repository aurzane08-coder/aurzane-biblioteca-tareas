# -*- coding: utf-8 -*-
"""AURZANE Library in English, fase 2 (27/12/2026, pedida por Adrian). Entra sola, por tandas, cada noche.
De los candidatos de biblioteca_en/candidatos.json (cosechar.py) toma primero los clásicos de Proyecto Gutenberg más leídos y, por cada libro:
  1. Comprueba en el catálogo de Proyecto Gutenberg que es de dominio público también en Europa: todos los autores murieron hace más de 70 años
     (o, si no consta la muerte, nacieron antes de 1850). Si no, se descarta.
  2. La IA lo coloca en la jerarquía de la biblioteca (biblioteca/jerarquia.json: categoría > subcategoría) y escribe una ficha
     propia en inglés (de qué trata, para quién es, por qué leerlo). Así cada página aporta texto propio, no copiado.
  3. Descarga el texto, le quita la cabecera y la licencia de Proyecto Gutenberg (así queda como texto de dominio público, sin su marca)
     y crea un lector propio por capítulos. Descarga también la portada.
Publica en aurzane.com/en/library/: portada con las categorías, una página por categoría y por subcategoría, la ficha y el lector de cada
libro, y un sitemap. Solo guarda en el repositorio los metadatos (biblioteca_en/ingresados.json). Nunca borra: copia en eliminar/."""
import os, re, sys, json, html, time, hashlib, datetime, subprocess, urllib.request, urllib.error
R = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(R)
sys.path.insert(0, os.path.join(RAIZ, 'ai')); from ia_respaldo import generar
SSH = os.environ.get('SSH', ''); DEST = os.environ.get('SG_DEST', '')
WEB = 'www/aurzane.com/public_html'; DIR = WEB + '/en/library'; URL = 'https://aurzane.com/en/library/'
HOY = datetime.date.today(); MAX = int(os.environ.get('MAX', '30')); LIMITE_MUERTE = HOY.year - 71
CAND = os.path.join(R, 'candidatos.json'); ING = os.path.join(R, 'ingresados.json')
J = json.load(open(os.path.join(RAIZ, 'biblioteca', 'jerarquia.json'), encoding='utf-8'))
E = lambda s: html.escape(str(s or ''), quote=True)
leer = lambda f, d: json.load(open(f, encoding='utf-8')) if os.path.exists(f) else d
COLS = [('#A9C6F5', '#2457B0'), ('#F2D06B', '#7A5B00'), ('#C9B2F7', '#6A41C4'), ('#F5A05A', '#A84B0C'), ('#E8DFC9', '#6B5E40')]
SUB = {n: (es, en) for n, es, en in J['temas_nuevos']}
CAT_DE = {n: c for c in J['categorias'] for n in c['temas']}
SUB_EN = {}   # nombres en inglés de todas las subcategorías (las de psicología, 1-50, salen de su nombre en español traducido en la jerarquía)
for c in J['categorias']:
    for n in c['temas']: SUB_EN[n] = SUB.get(n, (None, None))[1]
PSICO_EN = {1: 'Cognition & mental processes', 2: 'Neuropsychology & the brain', 3: 'Emotions & emotional regulation', 4: 'Habits & behaviour change', 5: 'Motivation & goals',
            6: 'Personality & identity', 7: 'Thoughts, beliefs & biases', 8: 'Clinical psychology', 9: 'Psychotherapy', 10: 'Lifespan development', 11: 'Social psychology',
            12: 'Learning & educational psychology', 13: 'Sleep, stress & wellbeing', 14: 'Parenting & family', 15: 'Work & leadership', 16: 'Sport psychology', 17: 'Economic psychology & decisions',
            18: 'Digital psychology', 19: 'Biological psychology', 20: 'Research methods', 21: 'Intelligence & creativity', 22: 'Trauma & recovery', 23: 'Mindfulness & meditation',
            24: 'Meaning & purpose', 25: 'Influence & interpersonal behaviour', 26: 'Individual differences', 27: 'Neurodevelopment & neurodiversity', 28: 'Language & social cognition',
            29: 'Prevention & mental health', 30: 'History of psychology', 31: 'Careers & vocational guidance', 32: 'Health psychology', 33: 'Addiction', 34: 'Sexuality, gender & intimacy',
            35: 'Forensic psychology', 36: 'Philosophy for life', 37: 'Grief & loss', 38: 'Self-esteem & self-care', 39: 'Life stories', 40: 'Perception & the senses', 41: 'Ethics & morality',
            42: 'Creativity, art & music', 43: 'Environmental psychology', 44: 'Food & eating behaviour', 45: 'Media & beliefs', 46: 'Time & life transitions', 47: 'Consciousness',
            48: 'Ageing', 49: 'Risk & emergencies', 50: 'AI & computational neuroscience'}
for n, v in PSICO_EN.items(): SUB_EN.setdefault(n, v); SUB_EN[n] = SUB_EN[n] or v
slug = lambda t: re.sub(r'-+', '-', re.sub(r'[^a-z0-9]+', '-', t.lower())).strip('-')[:70]


def remoto(orden, entrada=None, t=240):
    if not SSH: print('  (sin SSH)', orden[:80]); return ''
    return subprocess.run(SSH.split() + [DEST, orden], capture_output=True, text=True, timeout=t, input=entrada).stdout


def remoto_bin(orden, datos):
    if not SSH: return ''
    return subprocess.run(SSH.split() + [DEST, orden], capture_output=True, timeout=180, input=datos).stdout.decode('utf-8', 'replace')


def http(url, t=60, binario=False):
    req = urllib.request.Request(url, headers={'User-Agent': 'AURZANE-library/1.0 (https://aurzane.com/contacto.html)'})
    with urllib.request.urlopen(req, timeout=t) as r: b = r.read()
    return b if binario else b.decode('utf-8', 'replace')


# ---------- 1-3. ingresar libros nuevos ----------
def limpiar_gutenberg(t):
    t = t.replace('\r\n', '\n')
    a = re.search(r'\*\*\*\s*START OF (THE|THIS) PROJECT GUTENBERG[^\n]*\n', t, re.I)
    b = re.search(r'\*\*\*\s*END OF (THE|THIS) PROJECT GUTENBERG', t, re.I)
    if a: t = t[a.end():]
    b = re.search(r'\*\*\*\s*END OF (THE|THIS) PROJECT GUTENBERG', t, re.I)
    if b: t = t[:b.start()]
    t = re.sub(r'(?im)^.*project gutenberg.*$', '', t)
    t = re.sub(r'(?im)^\s*(produced by|transcribed by|e-?text prepared by|transcriber.s note).*$', '', t)
    return t.strip()


NUM = r'(\d+|[ivxlcdm]+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty[a-z-]*|thirty[a-z-]*|forty[a-z-]*|fifty[a-z-]*|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|last|final)'
CAP = re.compile(r'^\s*((chapter|book|part|act|canto|letter|stave|scene|volume)\s+' + NUM + r'\b\.?([\s:.\-]+.{0,60})?|[IVXLC]{1,7}\.?)\s*$', re.I)
LECTOR_V = 2


def capitulos(t):
    lineas = t.split('\n'); caps = []; tit = 'Beginning'; buf = []
    for i, ln in enumerate(lineas):
        if CAP.match(ln) and len(ln.strip()) < 70 and (i == 0 or not lineas[i - 1].strip()):
            if sum(len(x) for x in buf) > 200: caps.append((tit, '\n'.join(buf)))
            elif caps and buf: caps[-1] = (caps[-1][0], caps[-1][1] + '\n' + '\n'.join(buf))
            tit = ' '.join(w if re.fullmatch(r'[IVXLCDM]+\.?', w) else w.capitalize() for w in ln.split()) if ln.strip().isupper() else ln.strip(); buf = []
        else: buf.append(ln)
    if buf: caps.append((tit, '\n'.join(buf)))
    if len(caps) < 2 or len(caps) > 400:   # sin capítulos claros: tramos de unas 4.000 palabras
        pal = t.split(); caps = [(f'Part {i // 4000 + 1}', ' '.join(pal[i:i + 4000])) for i in range(0, len(pal), 4000)]
    return caps


def parrafos(txt):
    ps = [re.sub(r'\s*\n\s*', ' ', p).strip() for p in re.split(r'\n\s*\n', txt)]
    return ''.join(f'<p>{E(p).replace("_", "")}</p>' for p in ps if p)


LISTA_SUB = '\n'.join(f'{n}: {c["en"]} > {SUB_EN[n]}' for c in J['categorias'] for n in c['temas'])


def clasificar(c, meta):
    p = f'''You are a librarian. Classify this public-domain book and write its catalogue entry in natural, warm English.
Title: {c["t"]}
Author(s): {", ".join(a["name"] for a in meta.get("authors", []))}
Subjects: {"; ".join(meta.get("subjects", [])[:12])}
Bookshelves: {"; ".join(meta.get("bookshelves", [])[:8])}
Summary from the catalogue (may be machine-made): {(c.get("resumen") or "")[:900]}

Library subcategories (number: Category > Subcategory):
{LISTA_SUB}

Answer ONLY JSON: {{"sub": main subcategory number, "sub2": second subcategory number or null, "age": "adult"|"young adult"|"children",
"level": "general"|"student"|"academic", "about": "120-170 words, what the book is about, original wording, no spoilers of the ending",
"who": "one sentence: who will enjoy it", "why": ["three short reasons to read it today"], "year": first publication year as integer or null,
"title": "clean title", "subtitle": "subtitle or empty"}}'''
    try: d = json.loads(re.sub(r'^```(json)?|```$', '', generar(p, json_mode=True, temp=0.4).strip()))
    except Exception as e: print('  IA:', str(e)[:80]); return None
    if d.get('sub') not in CAT_DE or len((d.get('about') or '').split()) < 80: return None
    if d.get('sub2') not in CAT_DE or d.get('sub2') == d['sub']: d['sub2'] = None
    return d


def cargar_catalogo():
    import csv, io
    t = http('https://www.gutenberg.org/cache/epub/feeds/pg_catalog.csv', t=180)
    cat = {}
    for f in csv.DictReader(io.StringIO(t)):
        if f.get('Type') != 'Text': continue
        aut = []
        for x in (f.get('Authors') or '').split(';'):
            x = x.strip()
            if not x or re.search(r'\[(Editor|Translator|Illustrator|Contributor|Commentator|Compiler)', x): continue
            x = re.sub(r'\s*\[[^\]]*\]', '', x)
            m = re.search(r',\s*(\d{3,4})?\??\s*-\s*(\d{3,4})?\??\s*$', x)
            nac, mue = (int(m.group(1)) if m and m.group(1) else None), (int(m.group(2)) if m and m.group(2) else None)
            if re.search(r'BCE?\b', x): nac, mue = -1, -1
            nom = re.sub(r',\s*[\d?\s\-BCE]+$', '', x).strip()
            if ',' in nom: ap, n_ = nom.split(',', 1); nom = f'{n_.strip()} {ap.strip()}'
            aut.append({'name': nom, 'birth_year': nac, 'death_year': mue})
        cat[f['Text#']] = {'languages': [l.strip() for l in (f.get('Language') or '').split(';')], 'authors': aut,
                           'subjects': [x.strip() for x in (f.get('Subjects') or '').split(';') if x.strip()],
                           'bookshelves': [x.strip() for x in (f.get('Bookshelves') or '').split(';') if x.strip()]}
    print('catálogo de Gutenberg:', len(cat))
    return cat


def ingresar():
    global CATALOGO
    CATALOGO = cargar_catalogo()
    cand = leer(CAND, {}); ing = leer(ING, {})
    gut = sorted([(k, v) for k, v in cand.items() if v.get('fuente') == 'Project Gutenberg' and k not in ing],
                 key=lambda kv: -(kv[1].get('descargas') or 0))
    hechos = 0; fallos = 0; fin = time.time() + int(os.environ.get('SEGUNDOS', '3000'))
    for k, c in gut:
        if hechos >= MAX or fallos >= 8 or time.time() > fin: break
        gid = re.search(r'/ebooks/(\d+)', c.get('url', '')); gid = gid and gid.group(1)
        if not gid: ing[k] = {'descartado': 'sin id'}; continue
        meta = CATALOGO.get(gid)
        if not meta: ing[k] = {'descartado': 'no está en el catálogo'}; continue
        if 'en' not in meta['languages']: ing[k] = {'descartado': 'no es inglés'}; continue
        aut = meta['authors']
        ok = bool(aut) and all((a.get('death_year') is not None and a['death_year'] <= LIMITE_MUERTE) or (a.get('death_year') is None and (a.get('birth_year') or 9999) < 1850) for a in aut)
        if not ok: ing[k] = {'descartado': 'no consta dominio público en Europa'}; continue
        u_txt = f'https://www.gutenberg.org/cache/epub/{gid}/pg{gid}.txt'
        try: texto = limpiar_gutenberg(http(u_txt, t=90)); fallos = 0
        except Exception as e: print('  texto', gid, str(e)[:60]); fallos += 1; time.sleep(3); continue
        pal = len(texto.split())
        if pal < 3000: ing[k] = {'descartado': 'demasiado corto'}; continue
        d = clasificar(c, meta)
        if not d: print('  sin clasificar:', c['t'][:50]); time.sleep(2); continue
        s = slug(d.get('title') or c['t']) or f'book-{gid}'
        if any(v.get('slug') == s for v in ing.values()): s = f'{s}-{gid}'
        caps = capitulos(texto)
        portada = ''
        if True:
            try:
                b = http(f'https://www.gutenberg.org/cache/epub/{gid}/pg{gid}.cover.medium.jpg', binario=True)
                if len(b) > 3000 and 'OK' in remoto_bin(f'mkdir -p {DIR}/covers && cat > {DIR}/covers/{s}.jpg && echo OK', b): portada = f'/en/library/covers/{s}.jpg'
            except Exception: pass
        rec = {'slug': s, 'gid': gid, 'titulo': d.get('title') or c['t'], 'subtitulo': d.get('subtitle') or '', 'autores': [a['name'] for a in aut],
               'muerte': [a.get('death_year') for a in aut], 'anio': d.get('year'), 'sub': d['sub'], 'sub2': d.get('sub2'), 'edad': d.get('age'), 'nivel': d.get('level'),
               'about': d['about'], 'who': d.get('who', ''), 'why': d.get('why') or [], 'palabras': pal, 'capitulos': len(caps), 'portada': portada,
               'origen': f'https://www.gutenberg.org/ebooks/{gid}', 'alta': HOY.isoformat(), 'lv': LECTOR_V}
        lector = pagina_lector(rec, caps)
        if SSH and 'OK' not in remoto(f'mkdir -p {DIR}/book/{s}/read && cat > {DIR}/book/{s}/read/index.html.tmp && mv {DIR}/book/{s}/read/index.html.tmp {DIR}/book/{s}/read/index.html && echo OK', lector):
            print('  no se pudo subir el lector de', s); continue
        ing[k] = rec; hechos += 1
        print(f'  + {rec["titulo"][:60]} ({SUB_EN[rec["sub"]]}, {pal} words, {len(caps)} chapters)')
        json.dump(ing, open(ING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        time.sleep(1)
    json.dump(ing, open(ING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return hechos


# ---------- páginas ----------
CSS = '''
:root{--lb-fondo:#F6F3EC;--lb-tinta:#14201B;--lb-suave:#4A5852;--lb-tarj:#FFFFFF;--lb-acc:#1F5C47}
html[data-tema="oscuro"]{--lb-fondo:#101A16;--lb-tinta:#ECE7DA;--lb-suave:#B3BDB6;--lb-tarj:#17241F;--lb-acc:#8FD3B5}
body{background:var(--lb-fondo);color:var(--lb-tinta);margin:0;font-family:"Instrument Sans",system-ui,sans-serif}
main.wrap{max-width:1240px;margin:0 auto;padding:0 24px}
main h1,main h2{font-family:"Bodoni Moda",Georgia,serif;font-weight:500;color:var(--lb-tinta)}main p,main li{line-height:1.6}
main a{color:var(--lb-acc)}
html[data-tema="oscuro"] [style*="--t:"]{--t2:var(--t)!important}
.lb-hero{position:relative;color:#F7F4EC;border-radius:22px;overflow:hidden;padding:46px 34px;margin:18px auto 26px;background-size:cover;background-position:center}
.lb-hero h1{font-family:"Bodoni Moda",serif;font-size:clamp(1.9rem,4vw,2.6rem);margin:.1em 0 .3em;color:#F7F4EC}.lb-hero p{max-width:62ch;font-size:1.02rem;line-height:1.6;color:#F7F4EC}
.lb-hero small{position:absolute;right:14px;bottom:8px;font-size:.7rem;opacity:.75}.lb-miga{color:#F7F4EC;opacity:.85;text-decoration:none;font-weight:600}
.lb-cats{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:14px;margin:10px 0 30px}
.lb-cat{display:block;text-decoration:none!important;color:inherit;border-radius:16px;padding:16px 18px;border-left:5px solid var(--t2);background:color-mix(in srgb,var(--t) 18%,var(--lb-tarj))}
.lb-cat b{display:block;color:var(--t2);font-size:1.08rem}.lb-cat span{font-size:.88rem;color:var(--lb-suave)}.lb-cat:is(:hover,:focus-visible) b{text-decoration:underline;text-underline-offset:3px}
.lb-subs{display:flex;flex-wrap:wrap;gap:8px;margin:4px 0 22px}.lb-subs a{color:var(--lb-tinta)!important;text-decoration:none!important;border-radius:99px;padding:6px 14px;font-weight:600;font-size:.88rem;background:color-mix(in srgb,var(--t) 30%,transparent);color:inherit}
.lb-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:18px;margin:8px 0 34px}
.lb-libro{text-decoration:none!important;color:inherit;display:flex;flex-direction:column;gap:6px}.lb-libro img,.lb-sin{width:100%;aspect-ratio:2/3;object-fit:cover;border-radius:10px;box-shadow:0 6px 18px rgba(0,0,0,.18)}
.lb-sin{display:flex;align-items:flex-end;padding:12px;font-family:"Bodoni Moda",serif;color:#F7F4EC;background:linear-gradient(160deg,var(--t2),#0F241D)}
.lb-libro b{font-size:.95rem;line-height:1.3;color:var(--lb-tinta)}.lb-libro span{font-size:.82rem;color:var(--lb-suave)}
.lb-ficha{display:grid;grid-template-columns:240px 1fr;gap:30px;align-items:start;margin:24px 0}@media(max-width:700px){.lb-ficha{grid-template-columns:1fr}}
.lb-ficha .lb-p img,.lb-ficha .lb-sin{max-width:240px}.lb-chips{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}.lb-chips span{border-radius:99px;padding:4px 12px;font-size:.82rem;background:color-mix(in srgb,var(--t) 30%,transparent)}
.lb-btn{display:inline-block;margin:10px 10px 0 0;padding:11px 20px;border-radius:12px;font-weight:700;text-decoration:none!important;background:var(--lb-acc);color:var(--lb-fondo)}
.lb-why{border-left:5px solid var(--t2);border-radius:14px;padding:14px 20px;background:color-mix(in srgb,var(--t) 16%,var(--lb-tarj))}
.lb-lector{max-width:70ch;margin:0 auto;font-family:Georgia,"Bodoni Moda",serif;font-size:1.12rem;line-height:1.75}.lb-lector h2{margin-top:2.2em;font-family:"Bodoni Moda",serif}
.lb-indice{margin:16px 0 30px;padding:18px 22px;border-radius:14px;background:color-mix(in srgb,#A9C6F5 16%,var(--lb-tarj))}.lb-indice a{text-decoration:none!important;display:block;padding:3px 0;break-inside:avoid}.lb-indice summary{cursor:pointer;column-span:all;margin-bottom:8px}.lb-indice nav{columns:2 220px}
.lb-cred{font-size:.82rem;opacity:.8;margin-top:30px}
.lb-miga2{margin:18px 0 0;font-size:.9rem}.lb-miga2 a{text-decoration:none!important;font-weight:600}.lb-miga2 a:hover{text-decoration:underline!important}
.lb-ficha{padding:26px;border-radius:22px;background:color-mix(in srgb,var(--t) 22%,var(--lb-tarj))}
.lb-ficha h1{margin:0 0 .2em;font-size:clamp(2rem,4vw,2.8rem)}
.lb-dos{display:grid;grid-template-columns:3fr 2fr;gap:18px;margin:0 0 22px}@media(max-width:760px){.lb-dos{grid-template-columns:1fr}}
.lb-bloque{border-radius:18px;padding:20px 24px;background:color-mix(in srgb,var(--t) 12%,var(--lb-tarj));border-top:5px solid var(--t2)}.lb-bloque h2{margin:0 0 8px}.lb-bloque p+h2{margin-top:20px}
.lb-banda{position:relative;border-radius:22px;overflow:hidden;color:#F7F4EC;padding:38px 30px;margin:26px 0;background-size:cover;background-position:center}
.lb-banda h2{color:#F7F4EC!important;margin:0 0 6px}.lb-banda p{max-width:60ch;margin:0 0 6px}.lb-banda small{position:absolute;right:14px;bottom:8px;font-size:.7rem;opacity:.75}
.lb-banda .lb-btn{background:#F7F4EC;color:#0E1513!important}
main h2{margin:1.4em 0 .5em}
html,body{overflow-x:clip}
.lb-dos{padding:18px;border-radius:24px;background:color-mix(in srgb,var(--t) 26%,var(--lb-fondo))}
.lb-subs{padding:14px;border-radius:18px;background:color-mix(in srgb,var(--t) 20%,var(--lb-tarj));border-left:5px solid var(--t2)}
.lb-miga,.lb-miga2 a{display:inline-block;padding:10px 0;min-height:40px;box-sizing:border-box}
html[data-tema="oscuro"] .lb-chips span,html[data-tema="oscuro"] .lb-subs a{background:rgba(0,0,0,.32)}
.lb-bimg{width:100%;height:150px;object-fit:cover;border-radius:12px;display:block;margin:0 0 4px}.lb-bcred{font-size:.72rem;color:var(--lb-suave);margin:0 0 12px}
footer.site{color:#E4E1D8}footer.site a{color:#F7F4EC!important;text-decoration:none}footer.site a:hover{text-decoration:underline}
'''
FOTOS = [('photo-1507842217343-583bb7270b66', 'Giammarco Boscaro'), ('photo-1481627834876-b7833e8f5570', 'Iñaki del Olmo'), ('photo-1512820790803-83ca734da794', 'Kimberly Farmer'),
         ('photo-1519682337058-a94d519337bc', 'Jaredd Craig'), ('photo-1495446815901-a7297e633e8d', 'Thought Catalog'), ('photo-1524578271613-d550eacf6090', 'Clarissa Watson')]


def foto(i): f, a = FOTOS[i % len(FOTOS)]; return f'https://images.unsplash.com/{f}?q=80&w=1600&auto=format&fit=crop', a


def cabeza(titulo, desc, url, img='', ld=None, robots=''):
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<script src="https://aurzane.com/aurzane-paleta.js"></script>
<title>{E(titulo)}</title><meta name="description" content="{E(desc)}"><link rel="canonical" href="{url}">{robots}
<meta property="og:type" content="website"><meta property="og:site_name" content="AURZANE"><meta property="og:title" content="{E(titulo)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{url}">{f'<meta property="og:image" content="{E(img)}">' if img else ''}
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Bodoni+Moda:ital,opsz,wght@0,6..96,400;0,6..96,500;0,6..96,600;1,6..96,400&family=Instrument+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/biblioteca/biblioteca.css?v=20261025a"><link rel="stylesheet" href="/en/library/library.css?v={hashlib.md5(CSS.encode()).hexdigest()[:8]}">
{f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>' if ld else ''}
<meta name="google-adsense-account" content="ca-pub-8763758728010451"><script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-8763758728010451" crossorigin="anonymous"></script>
</head>
<body>
<header class="topbar" data-nosnippet><div class="wrap"><a class="brand" href="https://aurzane.com/en/">AUR<b>Z</b>ANE</a>
<nav class="topnav" aria-label="Main"><a href="https://aurzane.com/en/">Home</a><a href="/en/library/" aria-current="page">Library</a><a href="/en/reading-guides/">Reading guides</a><a href="https://aurzane.com/biblioteca/">Biblioteca en español</a></nav></div></header>
<main class="wrap">'''


PIE = ('</main><footer class="site"><div class="wrap"><p>AURZANE Library · Free public-domain books, chosen and described by AURZANE · '
       '<a href="/en/library/">All categories</a> · <a href="/en/reading-guides/">Reading guides</a> · <a href="https://aurzane.com/biblioteca/">Biblioteca en español</a> · '
       '<a href="/privacidad.html">Privacy</a></p></div></footer></body></html>\n')


def col(cat_id):
    i = [c['id'] for c in J['categorias']].index(cat_id); t, t2 = COLS[i % 5]; return f'--t:{t};--t2:{t2}'


def tarjeta(r):
    c = CAT_DE[r['sub']]
    img = f'<img src="{E(r["portada"])}" alt="Cover of {E(r["titulo"])}" loading="lazy">' if r.get('portada') else f'<span class="lb-sin">{E(r["titulo"][:60])}</span>'
    return f'<a class="lb-libro" style="{col(c["id"])}" href="/en/library/book/{r["slug"]}/">{img}<b>{E(r["titulo"])}</b><span>{E(", ".join(r["autores"]))}</span></a>'


def abajo(n):
    for p in (1000, 100, 10):
        if n >= p: return f'{n // p * p}+'
    return str(n)


def pagina_lector(r, caps):
    url = f'{URL}book/{r["slug"]}/read/'
    ind = ''.join(f'<a href="#c{i}">{E(t)}</a>' for i, (t, _) in enumerate(caps))
    cuerpo = ''.join(f'<h2 id="c{i}">{E(t)}</h2>{parrafos(x)}' for i, (t, x) in enumerate(caps))
    return (cabeza(f'Read {r["titulo"]} by {", ".join(r["autores"])} free online | AURZANE Library', f'Read the full text of {r["titulo"]} free, chapter by chapter.', url,
                   robots='<meta name="robots" content="noindex, follow">')   # el texto es de dominio público y está en muchas webs: el lector no se indexa, la ficha sí
            + f'<p class="lb-miga2"><a href="/en/library/book/{r["slug"]}/">&larr; {E(r["titulo"])}</a></p><article class="lb-lector"><h1>{E(r["titulo"])}</h1>'
            + f'<p><i>{E(", ".join(r["autores"]))}</i></p><details class="lb-indice" open><summary><b>Contents ({len(caps)} {"chapter" if len(caps) == 1 else "chapters"})</b></summary><nav aria-label="Contents">{ind}</nav></details>{cuerpo}'
            + '<p class="lb-cred">This text is in the public domain. It has been prepared and formatted by AURZANE from a public-domain source.</p></article>' + PIE)


def pagina_libro(r, todos):
    c = CAT_DE[r['sub']]; url = f'{URL}book/{r["slug"]}/'
    img = f'<img src="{E(r["portada"])}" alt="Cover of {E(r["titulo"])}">' if r.get('portada') else f'<span class="lb-sin">{E(r["titulo"])}</span>'
    chips = [f'{c["en"]} · {SUB_EN[r["sub"]]}', {'adult': 'Adults', 'young adult': 'Young adults', 'children': 'Children'}.get(r.get('edad'), 'Adults'),
             f'{abajo(r["palabras"])} words', f'{r["capitulos"]} chapters', 'Free · public domain']
    if r.get('anio'): chips.insert(1, f'First published {r["anio"]}')
    otros = [x for x in todos if x['sub'] == r['sub'] and x['slug'] != r['slug']][:8]
    ld = {'@context': 'https://schema.org', '@type': 'Book', 'name': r['titulo'], 'author': [{'@type': 'Person', 'name': a} for a in r['autores']], 'inLanguage': 'en',
          'isAccessibleForFree': True, 'url': url, 'genre': SUB_EN[r['sub']], **({'datePublished': str(r['anio'])} if r.get('anio') else {}), **({'image': 'https://aurzane.com' + r['portada']} if r.get('portada') else {})}
    f, a = foto(r['sub'] + 3); f2, a2 = foto(r['sub'] + 1); f2 = f2.replace('&w=1600', '')
    return (cabeza(f'{r["titulo"]} by {", ".join(r["autores"])}: read free online | AURZANE Library', r['about'][:155], url, ('https://aurzane.com' + r['portada']) if r.get('portada') else '', ld)
            + f'<p class="lb-miga2"><a href="/en/library/">Library</a> › <a href="/en/library/{c["id"]}/">{E(c["en"])}</a> › <a href="/en/library/{c["id"]}/{slug(SUB_EN[r["sub"]])}/">{E(SUB_EN[r["sub"]])}</a></p>'
            + f'<section class="lb-ficha" style="{col(c["id"])}"><div class="lb-p">{img}</div><div><h1>{E(r["titulo"])}</h1>'
            + (f'<p><i>{E(r["subtitulo"])}</i></p>' if r.get('subtitulo') else '') + f'<p><b>{E(", ".join(r["autores"]))}</b></p>'
            + '<div class="lb-chips">' + ''.join(f'<span>{E(x)}</span>' for x in chips) + '</div>'
            + f'<a class="lb-btn" href="/en/library/book/{r["slug"]}/read/">Read now, free</a></div></section>'
            + f'<section class="lb-dos" style="{col(c["id"])}"><div class="lb-bloque"><h2>What it is about</h2><p>{E(r["about"])}</p></div>'
            + f'<div class="lb-bloque"><img class="lb-bimg" src="{f2}&w=900" alt="Reading a book" loading="lazy"><p class="lb-bcred">Photo: {E(a2)} / Unsplash</p><h2>Who will enjoy it</h2><p>{E(r["who"])}</p><h2>Why read it today</h2><ul>' + ''.join(f'<li>{E(x)}</li>' for x in r['why'][:4]) + '</ul></div></section>'
            + f'<section class="lb-banda" style="background-image:linear-gradient(100deg,rgba(15,36,29,.95),rgba(15,36,29,.45)),url(\'{f}\')"><h2>Start reading {E(r["titulo"])}</h2>'
            + f'<p>The complete text, {r["capitulos"]} {"chapter" if r["capitulos"] == 1 else "chapters"}, free and without signing up.</p><a class="lb-btn" href="/en/library/book/{r["slug"]}/read/">Read now, free</a><small>Photo: {E(a)} / Unsplash</small></section>'
            + (f'<h2>More in {E(SUB_EN[r["sub"]])}</h2><div class="lb-grid">' + ''.join(tarjeta(x) for x in otros) + '</div>' if otros else '')
            + f'<p class="lb-cred">Catalogue entry written by AURZANE. The book is in the public domain; text prepared by AURZANE from a public-domain edition.</p>' + PIE)


def pagina_indice(todos):
    por_cat = {}
    for r in todos:
        for n in {r['sub'], r.get('sub2')} - {None}: por_cat.setdefault(CAT_DE[n]['id'], set()).add(r['slug'])
    cats = [c for c in J['categorias'] if c['id'] in por_cat]
    f, a = foto(0)
    nuevos = sorted(todos, key=lambda r: r['alta'], reverse=True)[:12]
    return (cabeza(f'AURZANE Library: {abajo(len(todos))} free classic books to read online', f'{abajo(len(todos))} free public-domain books in English, organised by category: fiction, poetry, children, history, philosophy, science and more. Each with its own guide.', URL, f)
            + f'<section class="lb-hero" style="background-image:linear-gradient(100deg,rgba(15,36,29,.95),rgba(15,36,29,.5)),url(\'{f}\')"><a class="lb-miga" href="https://aurzane.com/biblioteca/">Biblioteca AURZANE en español</a>'
            + f'<h1>AURZANE Library</h1><p>{abajo(len(todos))} free books in English to read online, chapter by chapter, without signing up. Classics of fiction, poetry, drama, history, philosophy and science, each one with its own guide: what it is about, who will enjoy it and why it is worth reading today.</p><small>Photo: {E(a)} / Unsplash</small></section>'
            + '<h2>Browse by category</h2><div class="lb-cats">'
            + ''.join(f'<a class="lb-cat" style="{col(c["id"])}" href="/en/library/{c["id"]}/"><b>{E(c["en"])}</b><span>{abajo(len(por_cat[c["id"]]))} {"book" if len(por_cat[c["id"]]) == 1 else "books"}</span></a>' for c in cats)
            + '</div><h2>Recently added</h2><div class="lb-grid">' + ''.join(tarjeta(r) for r in nuevos) + '</div>' + PIE)


def pagina_cat(c, todos, sub=None):
    ns = [n for n in c['temas'] if any(n in (r['sub'], r.get('sub2')) for r in todos)]
    libros = [r for r in todos if (sub in (r['sub'], r.get('sub2'))) if sub] if sub else [r for r in todos if CAT_DE[r['sub']]['id'] == c['id'] or (r.get('sub2') and CAT_DE[r['sub2']]['id'] == c['id'])]
    nombre = SUB_EN[sub] if sub else c['en']
    url = f'{URL}{c["id"]}/' + (f'{slug(SUB_EN[sub])}/' if sub else '')
    i = [x['id'] for x in J['categorias']].index(c['id']); f, a = foto(i + (sub or 0))
    subs = ''.join(f'<a href="/en/library/{c["id"]}/{slug(SUB_EN[n])}/"{" aria-current=\"page\"" if n == sub else ""}>{E(SUB_EN[n])}</a>' for n in ns)
    intro = (f'{abajo(len(libros))} free {"book" if len(libros) == 1 else "books"} in {nombre.lower()}, all in the public domain and ready to read online. ' + (f'Here you will find {c["en"].lower()} classics, each with its own guide.' if not sub else
             f'Part of our {c["en"]} collection. Pick a book to see what it is about, who it is for and why it is still worth reading.'))
    return (cabeza(f'{nombre}: free books to read online | AURZANE Library', intro[:155], url, f)
            + f'<section class="lb-hero" style="background-image:linear-gradient(100deg,rgba(15,36,29,.95),rgba(15,36,29,.5)),url(\'{f}\')"><a class="lb-miga" href="/en/library/' + (f'{c["id"]}/">{E(c["en"])}' if sub else '">Library') + '</a>'
            + f'<h1>{E(nombre)}</h1><p>{E(intro)}</p><small>Photo: {E(a)} / Unsplash</small></section>'
            + f'<div class="lb-subs" style="{col(c["id"])}">{subs}</div><div class="lb-grid">' + ''.join(tarjeta(r) for r in sorted(libros, key=lambda r: r['titulo'])) + '</div>' + PIE)


def subir(ruta, cont, hu, clave):
    hh = hashlib.sha1(cont.encode()).hexdigest()[:16]
    if hu.get(clave) == hh: return 0
    if 'OK' in remoto(f'mkdir -p "$(dirname {ruta})" && cat > {ruta}.tmp && mv {ruta}.tmp {ruta} && echo OK', cont): hu[clave] = hh; return 1
    return 0


def nombre(a):
    a = re.sub(r',\s*[\d?\s\-BCE]+$', '', a).strip()
    if a.count(',') == 1: ap, n_ = a.split(','); return f'{n_.strip()} {ap.strip()}'
    return a


def publicar():
    ing = leer(ING, {}); todos = [r for r in ing.values() if r.get('slug')]
    for r in todos: r['autores'] = [nombre(a) for a in r['autores']]
    rehechos = 0
    for k, r in ing.items():   # lectores de una versión anterior: se rehacen con el texto original
        if not r.get('slug') or r.get('lv') == LECTOR_V or rehechos >= 60: continue
        try: texto = limpiar_gutenberg(http(f'https://www.gutenberg.org/cache/epub/{r["gid"]}/pg{r["gid"]}.txt', t=90))
        except Exception as e: print('  lector', r['slug'], str(e)[:60]); continue
        caps = capitulos(texto); r['capitulos'] = len(caps)
        if 'OK' in remoto(f'cat > {DIR}/book/{r["slug"]}/read/index.html.tmp && mv {DIR}/book/{r["slug"]}/read/index.html.tmp {DIR}/book/{r["slug"]}/read/index.html && echo OK', pagina_lector(r, caps)):
            r['lv'] = LECTOR_V; rehechos += 1
    if rehechos: json.dump(ing, open(ING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('lectores rehechos:', rehechos)
    if not todos: print('nada que publicar'); return
    est = leer(os.path.join(R, 'publicado.json'), {}); hu = est.setdefault('huellas', {}); n = 0
    n += subir(f'{DIR}/library.css', CSS, hu, 'css')
    n += subir(f'{DIR}/index.html', pagina_indice(todos), hu, 'index')
    urls = [(URL, HOY.isoformat())]
    for c in J['categorias']:
        if not any(CAT_DE[r['sub']]['id'] == c['id'] or (r.get('sub2') and CAT_DE[r['sub2']]['id'] == c['id']) for r in todos): continue
        n += subir(f'{DIR}/{c["id"]}/index.html', pagina_cat(c, todos), hu, c['id']); urls.append((f'{URL}{c["id"]}/', HOY.isoformat()))
        for s in c['temas']:
            if any(s in (r['sub'], r.get('sub2')) for r in todos):
                n += subir(f'{DIR}/{c["id"]}/{slug(SUB_EN[s])}/index.html', pagina_cat(c, todos, s), hu, f'{c["id"]}/{s}'); urls.append((f'{URL}{c["id"]}/{slug(SUB_EN[s])}/', HOY.isoformat()))
    for r in todos:
        n += subir(f'{DIR}/book/{r["slug"]}/index.html', pagina_libro(r, todos), hu, 'b/' + r['slug']); urls.append((f'{URL}book/{r["slug"]}/', r['alta']))
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'<url><loc>{u}</loc><lastmod>{f}</lastmod></url>\n' for u, f in urls) + '</urlset>\n'
    n += subir(f'{DIR}/sitemap.xml', xml, hu, 'sitemap')
    remoto(f"grep -q 'en/library/sitemap.xml' {WEB}/robots.txt || (mkdir -p www/aurzane.com/eliminar/library-{HOY} && cp -p {WEB}/robots.txt www/aurzane.com/eliminar/library-{HOY}/robots.txt && echo 'Sitemap: {URL}sitemap.xml' >> {WEB}/robots.txt)")
    if n: remoto('site-tools-client domain-all update id=aurzane.com flush_cache=1 >/dev/null 2>&1; true')
    est['libros'] = len(todos); json.dump(est, open(os.path.join(R, 'publicado.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'::notice title=AURZANE Library::{len(todos)} libros en inglés publicados, {n} archivos subidos')


if __name__ == '__main__':
    fases = sys.argv[1:] or ['ingresar', 'publicar']
    if 'ingresar' in fases: print('nuevos:', ingresar())
    if 'publicar' in fases: publicar()
