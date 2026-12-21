"""AURZANE en inglés: portada y páginas legales (21/12/2026).
Ya hay mucho contenido en inglés (tests, guías, artículos, universidades), pero la portada aurzane.com y las páginas legales
(privacidad, cookies, aviso legal, condiciones, contacto, sobre AURZANE, política editorial) solo estaban en español.
  1. Cada página legal se traduce con la IA de AURZANE (mismo HTML, misma estructura), una segunda pasada puntúa la traducción
     y solo se publica con 9/10 o más (son textos legales). Lleva una nota: en caso de duda prevalece la versión en español.
     Se rehace sola si cambia la española (huella en estado.json).
  2. aurzane.com/en/: portada en inglés con todo lo que hay en inglés, con fotos reales del banco (sin repetir).
  3. Enlaces de idioma (hreflang) entre cada página española y la inglesa, también en la portada.
Nunca borra: antes de cambiar un archivo del servidor guarda una copia en www/aurzane.com/eliminar/legal-en-FECHA/."""
import os, re, sys, json, html, hashlib, subprocess, datetime
R = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(R, '..', 'ai')); from ia_respaldo import generar as ia
SSH = os.environ.get('SSH', ''); DEST = os.environ.get('SG_DEST', '')
WEB = 'www/aurzane.com/public_html'; HOY = datetime.date.today().isoformat()
EST_F = os.path.join(R, 'estado.json'); EST = json.load(open(EST_F)) if os.path.exists(EST_F) else {}
PAGS = [('privacidad.html', 'privacy.html'), ('cookies.html', 'cookies.html'), ('aviso-legal.html', 'legal-notice.html'), ('condiciones.html', 'terms.html'),
        ('contacto.html', 'contact.html'), ('sobre-aurzane.html', 'about.html'), ('politica-editorial.html', 'editorial-policy.html')]
ETQ = re.compile(r'<(/?[a-zA-Z][a-zA-Z0-9]*)'); HREF = re.compile(r'href="([^"]+)"')
E = lambda s: html.escape(str(s), quote=True)


def remoto(orden, entrada=None, t=120):
    return subprocess.run(SSH.split() + [DEST, orden], capture_output=True, text=True, timeout=t, input=entrada).stdout


def escribir(ruta, contenido):
    copia = f'www/aurzane.com/eliminar/legal-en-{HOY}/' + ruta.replace(WEB + '/', '')
    orden = (f'if [ -f {ruta} ] && [ ! -f {copia} ]; then mkdir -p "$(dirname {copia})" && cp -p {ruta} {copia}; fi; '
             f'mkdir -p "$(dirname {ruta})" && cat > {ruta}.tmp && mv {ruta}.tmp {ruta} && echo OK')
    return 'OK' in remoto(orden, contenido)


def traducir(main, titulo, desc):
    pedir = ('You translate a page of AURZANE, a free science-communication website run by a clinical psychologist in Spain, from Spanish into precise, '
             'plain English. It is a legal or institutional page (privacy policy, cookies, legal notice, terms, contact, about, editorial policy): translate '
             'faithfully, keep every legal meaning, name, law (RGPD = GDPR, LOPDGDD, LSSI), date, e-mail and number exactly, do not add or remove anything. '
             'Keep every HTML tag and attribute exactly as it is and in the same order; do not translate URLs or attribute values. No em dashes or en dashes. '
             'Reply ONLY with JSON: {"title": "<page title>", "description": "<meta description>", "html": "<translated HTML>"}\n\n'
             f'TITLE: {titulo}\nDESCRIPTION: {desc}\nHTML:\n{main}')
    for _ in range(2):
        r = ia(pedir, json_mode=True, temp=0.1, maxt=60000, t=300)
        try: j = json.loads(re.sub(r'^```[a-z]*\s*|\s*```$', '', (r or '').strip()))
        except Exception: print('  respuesta no legible'); continue
        h = (j.get('html') or '').replace(' — ', ', ').replace('—', ', ').replace(' – ', ', ')
        if ETQ.findall(h) == ETQ.findall(main) and HREF.findall(h) == HREF.findall(main): return j.get('title') or '', j.get('description') or '', h
        print('  la traducción cambió el HTML; reintento')
    return None


def nota(es, en):
    r = ia('You review a translation of a legal page. Score from 1 to 10 this English version against the Spanish original: same legal meaning, nothing '
           'added or missing, names, laws, e-mails and numbers identical, natural English. Reply ONLY with JSON: {"score": <1-10>, "reason": "<one sentence>"}\n\n'
           'SPANISH:\n' + re.sub(r'<[^>]+>', ' ', es)[:15000] + '\n\nENGLISH:\n' + re.sub(r'<[^>]+>', ' ', en)[:15000], json_mode=True, temp=0, maxt=2000)
    try: j = json.loads(r)
    except Exception: j = {}
    return int(j.get('score') or 0), str(j.get('reason') or '')


def alt(es_url, en_url):
    return (f'<link rel="alternate" hreflang="es" href="{es_url}"><link rel="alternate" hreflang="en" href="{en_url}">'
            f'<link rel="alternate" hreflang="x-default" href="{es_url}">')


def enlazar_es(t, es_url, en_url):
    if f'hreflang="en" href="{en_url}"' in t: return t
    t = re.sub(r'<link rel="alternate" hreflang="[^"]*"[^>]*>', '', t)
    m = re.search(r'<link rel="canonical"[^>]*>', t)
    return t[:m.end()] + alt(es_url, en_url) + t[m.end():] if m else t.replace('</title>', '</title>' + alt(es_url, en_url), 1)


def huella(s): return hashlib.sha1(s.encode()).hexdigest()[:16]


hechas = {}
for es, en in PAGS:
    t = remoto(f'cat {WEB}/{es} 2>/dev/null')
    m = re.search(r'(<main\b[^>]*>)([\s\S]*?)(</main>)', t or '')
    if not m: print('::warning::No encuentro', es); continue
    es_url, en_url = f'https://aurzane.com/{es}', f'https://aurzane.com/en/{en}'
    h = huella(m.group(2)); existe = remoto(f'test -f {WEB}/en/{en} && echo SI').strip() == 'SI'
    if EST.get(es, {}).get('huella') == h and existe:
        hechas[en] = EST[es]['titulo']
        n_es = enlazar_es(t, es_url, en_url)
        if n_es != t: escribir(f'{WEB}/{es}', n_es)
        continue
    tit_es = html.unescape((re.search(r'<title>([^<]*)</title>', t) or [None, ''])[1])
    desc_es = html.unescape((re.search(r'<meta name="description" content="([^"]*)"', t) or [None, ''])[1])
    print('Traduciendo', es)
    r = traducir(m.group(2), tit_es, desc_es)
    if not r: print('::warning::Sin traducción válida para', es); continue
    tit, desc, main_en = r
    nt, motivo = nota(m.group(2), main_en); print(f'  nota {nt}/10: {motivo}')
    if nt < 9: print('::warning::', es, 'con', nt, '/10, no se publica'); continue
    aviso = ('\n<p style="font-size:.88rem;opacity:.8;border-left:4px solid currentColor;padding:6px 12px;margin:0 0 18px">This is an English translation for '
             f'convenience. The <a href="{es_url}" hreflang="es" lang="es">Spanish version</a> is the one that applies if there is any difference.</p>\n') if es not in ('contacto.html', 'sobre-aurzane.html') else ''
    n = t[:m.start(2)] + aviso + main_en + t[m.end(2):]
    n = re.sub(r'<html lang="[^"]*"', '<html lang="en"', n, count=1)
    n = re.sub(r'<title>[^<]*</title>', f'<title>{E(tit)}</title>', n, count=1)
    n = re.sub(r'(<meta name="description" content=")[^"]*', lambda x: x.group(1) + E(desc), n, count=1)
    n = re.sub(r'(<meta property="og:(?:title)" content=")[^"]*', lambda x: x.group(1) + E(tit), n)
    n = re.sub(r'(<meta property="og:(?:description)" content=")[^"]*', lambda x: x.group(1) + E(desc), n)
    n = re.sub(r'(<meta property="og:url" content=")[^"]*', lambda x: x.group(1) + en_url, n)
    n = re.sub(r'<link rel="(canonical|alternate)"[^>]*>\s*', '', n)
    n = n.replace('</title>', f'</title><link rel="canonical" href="{en_url}">' + alt(es_url, en_url), 1)
    if escribir(f'{WEB}/en/{en}', n):
        EST[es] = {'huella': h, 'titulo': tit, 'fecha': HOY, 'nota': nt}; hechas[en] = tit
        n_es = enlazar_es(t, es_url, en_url)
        if n_es != t: escribir(f'{WEB}/{es}', n_es)
        print('  publicada', en_url)
json.dump(EST, open(EST_F, 'w'), ensure_ascii=False, indent=1)

# ---------------------------------------------------------------- portada en inglés
plantilla = remoto(f'cat {WEB}/en/articles/index.html 2>/dev/null')
if '<main class="article wrap">' in plantilla:
    F = lambda u: u + '?w=900&q=70&auto=format&fit=crop'
    SEC = [
        ('Psychology tests', 'Free, anonymous tests with the original validated scales: anxiety (GAD-7), depression (PHQ-9), stress, self-esteem, burnout, ADHD, personality and more.',
         'https://mind.aurzane.com/en/', 'https://images.unsplash.com/photo-1522075782449-e45a34f1ddfb', 'MIND'),
        ('Practical guides', 'A guide for each test result, written and reviewed by a clinical psychologist: what it means, what to do this week and when to ask for help.',
         'https://mind.aurzane.com/en/guides/', 'https://images.unsplash.com/photo-1503803548695-c2a7b4a5b875', 'MIND'),
        ('Guided exercises', 'Breathing, relaxation and grounding exercises with an animated guide and a timer.',
         'https://mind.aurzane.com/en/exercises/', 'https://images.unsplash.com/photo-1557316655-8715fdecd2d1', 'MIND'),
        ('Articles', 'Plain-language summaries of studies and meta-analyses on learning, psychology, careers and wellbeing, with their sources.',
         'https://aurzane.com/en/articles/', 'https://images.unsplash.com/photo-1610116306796-6fea9f4fae38', 'Knowledge'),
        ('Research Hub', 'Search open access papers in psychology, education and health, with a short explanation of each one.',
         'https://aurzane.com/en/research.html', 'https://images.unsplash.com/photo-1511174511562-5f7f18b874f8', 'Knowledge'),
        ('US colleges and universities', 'Acceptance rate, tuition, net price and graduation rate of thousands of US colleges, by state and city, from official data.',
         'https://nexus.aurzane.com/en/universities/united-states/', 'https://images.unsplash.com/photo-1607013407627-6ee814329547', 'NEXUS'),
        ('Study in Spain', 'Spanish universities, degrees taught in English, how to apply, the student visa and the cost of studying in Spain.',
         'https://nexus.aurzane.com/en/', 'https://images.unsplash.com/photo-1667831083048-4ddd6a8cd4db', 'NEXUS'),
        ('Universities in the UK, Ireland, Canada, Australia and New Zealand', 'Programmes, research and how to apply as an international student.',
         'https://nexus.aurzane.com/en/universities/united-kingdom/', 'https://images.unsplash.com/photo-1589982334462-f1cead0e1519', 'NEXUS'),
    ]
    tarjetas = ''.join(f'<a class="related-card az-foto" href="{u}"><img class="az-ifoto" src="{F(f)}" alt="" loading="lazy">\n      <span class="cat">{E(c)}</span>\n'
                       f'      <h5>{E(t_)}</h5>\n      <p>{E(d)}</p>\n    </a>' for t_, d, u, f, c in SEC)
    leg = ''.join(f'<li><a href="https://aurzane.com/en/{en}">{E(hechas[en].split("|")[0].strip())}</a></li>' for es, en in PAGS if en in hechas)
    main = ('\n  <div class="tema-hero az-con-foto" style="--foto:url(&quot;https://images.unsplash.com/photo-1506744038136-46273834b3fb?q=80&w=1600&auto=format&fit=crop&quot;)">'
            '<span class="art-eyebrow">AURZANE</span><h1 class="art-title">Psychology, learning and wellbeing, backed by science</h1>'
            '<p class="art-resumen">Free tests, guides, articles and tools, created and reviewed by Adrián Sánchez Samaniego, clinical psychologist. '
            'Most of AURZANE is in Spanish; this page brings together everything that is available in English.</p>'
            '<small class="az-credito">Photo: Unsplash</small></div>\n'
            f'  <div class="related" style="margin-top:28px">\n    <div class="related-grid">{tarjetas}</div>\n  </div>\n'
            + (f'  <section style="margin-top:34px"><h2>About AURZANE and your privacy</h2><ul>{leg}</ul></section>\n' if leg else '')
            + '  <p style="margin-top:22px">Prefer Spanish? <a href="https://aurzane.com/" hreflang="es" lang="es">Ir a AURZANE en español</a>.</p>\n')
    n = re.sub(r'(<main class="article wrap">)[\s\S]*?(</main>)', lambda x: x.group(1) + main + x.group(2), plantilla, count=1)
    n = re.sub(r'<nav class="breadcrumb wrap">[\s\S]*?</nav>', '', n, count=1)
    tit = 'AURZANE in English: psychology tests, guides and university data'
    desc = 'Free psychology tests with validated scales, practical guides by a clinical psychologist, science articles and official university data, in English.'
    n = re.sub(r'<title>[^<]*</title>', f'<title>{tit}</title>', n, count=1)
    for p_ in (r'(<meta name="description" content=")[^"]*', r'(<meta property="og:description" content=")[^"]*', r'(<meta name="twitter:description" content=")[^"]*'):
        n = re.sub(p_, lambda x: x.group(1) + desc, n, count=1)
    for p_ in (r'(<meta property="og:title" content=")[^"]*', r'(<meta name="twitter:title" content=")[^"]*'):
        n = re.sub(p_, lambda x: x.group(1) + tit, n, count=1)
    n = re.sub(r'(<meta property="og:url" content=")[^"]*', lambda x: x.group(1) + 'https://aurzane.com/en/', n, count=1)
    n = re.sub(r'<link rel="(canonical|alternate)"[^>]*>\s*', '', n)
    n = n.replace('</title>', '</title><link rel="canonical" href="https://aurzane.com/en/">' + alt('https://aurzane.com/', 'https://aurzane.com/en/'), 1)
    _ld = '<script type="application/ld+json">' + json.dumps(
        {'@context': 'https://schema.org', '@type': 'WebSite', 'name': 'AURZANE', 'url': 'https://aurzane.com/en/', 'inLanguage': 'en',
         'publisher': {'@type': 'Person', 'name': 'Adrián Sánchez Samaniego', 'jobTitle': 'Clinical psychologist'}}, ensure_ascii=False) + '</script>'
    n = re.sub(r'<script type="application/ld\+json">[\s\S]*?</script>', lambda x: _ld, n, count=1)
    if escribir(f'{WEB}/en/index.html', n): print('Portada en inglés publicada')
    t = remoto(f'cat {WEB}/index.html')
    n_es = enlazar_es(t, 'https://aurzane.com/', 'https://aurzane.com/en/') if '<html' in t else t
    if n_es and n_es != t: escribir(f'{WEB}/index.html', n_es); print('Portada española enlazada con la inglesa')
remoto('site-tools-client domain-all update id=aurzane.com flush_cache=1 >/dev/null 2>&1; true')
print('Páginas legales en inglés:', len(hechas), 'de', len(PAGS))
