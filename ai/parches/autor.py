"""Página de autor y señales de autoría en MIND (28/12/2026, Adrian: «pon mi ORCID»).
En salud mental Google da mucho peso a quién firma el contenido (YMYL). Este parche, repetible (marca data-az="autor"):
  1. escribe aurzane.com/autor/ (español) y aurzane.com/en/author/ (inglés): motivaciones, formación breve, ORCID verificable
     y enlace al aviso legal; con datos estructurados de persona (sameAs ORCID);
  2. en cada página de mind.aurzane.com con la firma del psicólogo (tests, ejercicios…) añade el nombre enlazado a la página de
     autor y a ORCID, y un JSON-LD con reviewedBy;
  3. en las guías de MIND y los artículos de aurzane.com, enlaza «Revisado por Adrian Sánchez Samaniego» a la página de autor.
Copia previa de cada archivo cambiado en <web>/eliminar/autor-FECHA/. Uso: python3 - www < autor.py"""
import os, re, sys, json, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www'))
hoy = datetime.datetime.now().strftime('%Y%m%d-%H%M')
ORCID = 'https://orcid.org/0009-0003-1626-8749'
NOMBRE = 'Adrian Sánchez Samaniego'
URL_ES, URL_EN = 'https://aurzane.com/autor/', 'https://aurzane.com/en/author/'
PERSONA = {'@type': 'Person', '@id': URL_ES + '#persona', 'name': NOMBRE, 'jobTitle': 'Psicólogo clínico', 'url': URL_ES,
           'sameAs': [ORCID], 'alumniOf': {'@type': 'CollegeOrUniversity', 'name': 'Universidad del Azuay'},
           'worksFor': {'@type': 'Organization', 'name': 'AURZANE', 'url': 'https://aurzane.com/'}}
F = {'hero': ('https://images.unsplash.com/photo-1557316655-8715fdecd2d1', 'Neil Thomas'),
     'libro': ('https://images.unsplash.com/photo-1457369804613-52c61a468e7d', 'Patrick Tomasso'),
     'estante': ('https://images.unsplash.com/photo-1569728723358-d1a317aa7fba', 'YJ Lee')}
img = lambda k, w: f'{F[k][0]}?auto=format&fit=crop&w={w}&q=70'
n = {'paginas': 0, 'firmas': 0, 'enlaces': 0}


def guardar(web, ruta, nuevo):
    viejo = open(ruta, encoding='utf-8').read() if os.path.exists(ruta) else None
    if viejo == nuevo: return 0
    if viejo is not None:
        rel = os.path.relpath(ruta, os.path.join(base, web, 'public_html'))
        c = os.path.join(base, web, 'eliminar', 'autor-' + hoy, os.path.dirname(rel)); os.makedirs(c, exist_ok=True)
        shutil.copy2(ruta, c)
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    open(ruta, 'w', encoding='utf-8').write(nuevo); return 1


T = {
 'es': dict(lang='es', url=URL_ES, otra=URL_EN, otra_l='en', titulo=f'{NOMBRE}, psicólogo clínico | Sobre el autor de AURZANE',
   desc=f'Quién firma y revisa los tests, guías y ejercicios de AURZANE MIND: {NOMBRE}, psicólogo clínico. Perfil verificable en ORCID.',
   eyebrow='Sobre el autor', sub='Psicólogo clínico. Firma y revisa los tests, guías y ejercicios de AURZANE MIND.',
   h_por='Por qué hago AURZANE',
   por=['Me interesan las personas y lo que les pasa por dentro. AURZANE nace de una idea sencilla: que cualquiera, viva donde viva, pueda entender mejor lo que siente y tomar decisiones con información fiable y gratuita.',
        'Creo que cuidarse empieza por tratarse bien a uno mismo y a los demás, y que casi todo se puede aprender: a manejar la ansiedad, a estudiar mejor o a elegir un camino. Por eso cada herramienta acaba en algo práctico que puedas hacer hoy.',
        'Mi objetivo es mejorar el acceso a oportunidades y al bienestar personal, social y educativo, sobre todo para quien no tiene a mano un profesional.'],
   h_trab='Cómo trabajo los contenidos', trab=['Uso escalas validadas y de libre uso, nunca tests con derechos de autor.', 'Cada guía recoge estudios y libros citados, con sus fuentes al final.', 'Los resultados orientan, no diagnostican: si algo te preocupa, te indico a quién acudir.', 'Reviso cada guía antes de publicarla y la actualizo cuando cambia la evidencia.'],
   h_form='Formación', form='Psicólogo clínico titulado por la Universidad del Azuay (Ecuador), con trayectoria en orientación de adolescentes, evaluación psicopedagógica, adicciones y personas mayores. Los datos completos de titulación están en el aviso legal.',
   h_orcid='Perfil verificable', orcid='ORCID es el registro internacional que identifica a investigadores y autores. En mi perfil está mi trabajo de investigación sobre la evaluación del neurodesarrollo infantil.',
   b_orcid='Ver mi perfil en ORCID', b_legal='Aviso legal', b_edit='Política editorial', h_ver='Lo que reviso', foto='Foto',
   ver=[('Tests psicológicos', 'https://mind.aurzane.com/', 'Ansiedad, depresión, estrés, autoestima, personalidad y más'), ('Guías de resultados', 'https://mind.aurzane.com/guias/', 'Qué significa tu resultado y qué hacer'), ('Ejercicios guiados', 'https://mind.aurzane.com/ejercicios/', 'Respiración, relajación y calma')]),
 'en': dict(lang='en', url=URL_EN, otra=URL_ES, otra_l='es', titulo=f'{NOMBRE}, clinical psychologist | About the author of AURZANE',
   desc=f'Who signs and reviews the AURZANE MIND tests, guides and exercises: {NOMBRE}, clinical psychologist. Verifiable ORCID profile.',
   eyebrow='About the author', sub='Clinical psychologist. Signs and reviews the AURZANE MIND tests, guides and exercises.',
   h_por='Why I make AURZANE',
   por=['I care about people and what goes on inside them. AURZANE starts from a simple idea: anyone, wherever they live, should be able to understand how they feel and make decisions with reliable, free information.',
        'I believe looking after yourself starts with treating yourself and others well, and that almost everything can be learned: handling anxiety, studying better or choosing a path. That is why every tool ends with something practical you can do today.',
        'My goal is wider access to opportunities and to personal, social and educational wellbeing, especially for people who cannot easily see a professional.'],
   h_trab='How I prepare the content', trab=['I use validated, free-to-use scales, never copyrighted tests.', 'Every guide gathers cited studies and books, with the sources at the end.', 'Results guide you, they do not diagnose: if something worries you, I point you to where to get help.', 'I review every guide before it is published and update it when the evidence changes.'],
   h_form='Education', form='Clinical psychologist, graduated from the Universidad del Azuay (Ecuador), with experience in adolescent counselling, psychoeducational assessment, addiction and older adults. Full degree details are in the legal notice.',
   h_orcid='Verifiable profile', orcid='ORCID is the international registry that identifies researchers and authors. My profile lists my research work on child neurodevelopment assessment.',
   b_orcid='See my ORCID profile', b_legal='Legal notice', b_edit='Editorial policy', h_ver='What I review', foto='Photo',
   ver=[('Psychological tests', 'https://mind.aurzane.com/en/', 'Anxiety, depression, stress, self-esteem and more'), ('Result guides', 'https://mind.aurzane.com/en/guides/', 'What your result means and what to do'), ('Guided exercises', 'https://mind.aurzane.com/ejercicios/', 'Breathing, relaxation and calm')]),
}


def pagina(d):
    p = dict(PERSONA); 
    if d['lang'] == 'en': p = dict(p, jobTitle='Clinical psychologist', url=URL_EN)
    ld = {'@context': 'https://schema.org', '@type': 'ProfilePage', 'url': d['url'], 'inLanguage': d['lang'], 'name': d['titulo'], 'mainEntity': p}
    lis = ''.join(f'<li>{x}</li>' for x in d['trab'])
    por = ''.join(f'<p>{x}</p>' for x in d['por'])
    ver = ''.join(f'<a class="vc" href="{u}"><b>{t}</b><span>{s}</span><i aria-hidden="true">→</i></a>' for t, u, s in d['ver'])
    return f'''<!DOCTYPE html>
<html lang="{d['lang']}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<script src="https://aurzane.com/aurzane-paleta.js"></script>
<title>{d['titulo']}</title>
<meta name="description" content="{d['desc']}">
<link rel="canonical" href="{d['url']}">
<link rel="alternate" hreflang="{d['lang']}" href="{d['url']}"><link rel="alternate" hreflang="{d['otra_l']}" href="{d['otra']}"><link rel="alternate" hreflang="x-default" href="{URL_ES}">
<meta property="og:title" content="{d['titulo']}"><meta property="og:description" content="{d['desc']}"><meta property="og:image" content="{img('hero', 1200)}">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Bodoni+Moda:wght@500;700&family=Instrument+Sans:wght@400;600&display=swap" rel="stylesheet">
<script type="application/ld+json" data-az="autor">{json.dumps(ld, ensure_ascii=False)}</script>
<style>
body{{margin:0;background:var(--bg,#F6F0E8);color:var(--text,#2E2620);font:16px/1.65 "Instrument Sans",system-ui,sans-serif}}
a{{color:inherit}}.w{{max-width:1120px;margin:0 auto;padding:0 22px}}
.hero{{position:relative;color:#F5F3EE;background:#0F241D url("{img('hero', 1800)}") center/cover}}
.hero:before{{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(15,36,29,.95),rgba(15,36,29,.45))}}
.hero .w{{position:relative;padding:70px 22px 64px}}.hero .top{{font-weight:600;color:#EACF92;text-decoration:none}}
.eyebrow{{display:inline-block;margin-top:26px;padding:4px 12px;border-radius:99px;background:rgba(234,207,146,.18);color:#EACF92;font-size:.85rem;font-weight:600}}
h1{{font:700 clamp(2rem,4.6vw,3rem)/1.1 "Bodoni Moda",serif;margin:12px 0 10px}}.hero p{{max-width:60ch;font-size:1.08rem;margin:0}}
.chips{{display:flex;flex-wrap:wrap;gap:10px;margin-top:22px}}.chip{{display:inline-flex;align-items:center;min-height:40px;padding:0 18px;border-radius:99px;font-weight:600;text-decoration:none}}
.chip.o{{background:#A6CE39;color:#0F241D}}.chip.s{{border:1px solid rgba(245,243,238,.5);color:#F5F3EE}}
.cred{{font-size:.78rem;opacity:.75;margin-top:18px}}
.grid{{display:grid;grid-template-columns:1.3fr 1fr;gap:26px;margin:42px auto}}
.card{{background:color-mix(in srgb,#2457B0 9%,#fff);border-radius:18px;padding:26px 28px;border-left:5px solid #2457B0}}
.card.b{{background:color-mix(in srgb,#7A5B00 10%,#fff);border-left-color:#7A5B00}}
h2{{font:700 1.45rem/1.25 "Bodoni Moda",serif;margin:0 0 10px}}ul{{padding-left:20px;margin:0}}li{{margin:6px 0}}
.foto{{border-radius:18px;overflow:hidden;min-height:260px;background:#ddd center/cover;position:relative}}
.foto small{{position:absolute;right:10px;bottom:8px;color:#fff;font-size:.72rem;text-shadow:0 1px 3px #000}}
.orcid{{display:grid;grid-template-columns:1fr 1fr;gap:0;border-radius:18px;overflow:hidden;margin:0 auto 42px;background:#0F241D;color:#F5F3EE}}
.orcid .t{{padding:30px}}.orcid .t h2{{color:#EACF92}}.orcid .ft{{background:center/cover;min-height:240px;position:relative}}
.ver{{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin:12px auto 60px}}
.vc{{display:block;position:relative;padding:20px 22px;border-radius:16px;background:color-mix(in srgb,#6A41C4 9%,#fff);border-top:4px solid #6A41C4;text-decoration:none}}
.vc b{{display:block;font:700 1.08rem/1.3 "Bodoni Moda",serif}}.vc span{{font-size:.9rem;opacity:.8}}.vc i{{position:absolute;right:18px;top:18px;font-style:normal;color:#6A41C4}}
.vc:hover b,.chip:hover{{text-decoration:underline}}.links{{display:flex;gap:18px;flex-wrap:wrap;margin-top:16px}}.links a{{font-weight:600;color:#EACF92;text-decoration:none}}
a:focus-visible{{outline:3px solid #A6CE39;outline-offset:3px}}
@media(max-width:820px){{.grid,.orcid,.ver{{grid-template-columns:1fr}}}}
</style>
</head>
<body>
<header class="hero"><div class="w"><a class="top" href="https://aurzane.com/">AURZANE</a><br>
<span class="eyebrow">{d['eyebrow']}</span><h1>{NOMBRE}</h1><p>{d['sub']}</p>
<div class="chips"><a class="chip o" href="{ORCID}" rel="me noopener" target="_blank">{d['b_orcid']}</a><a class="chip s" href="https://aurzane.com/aviso-legal.html">{d['b_legal']}</a><a class="chip s" href="https://aurzane.com/politica-editorial.html">{d['b_edit']}</a></div>
<div class="cred">{d['foto']}: {F['hero'][1]} / Unsplash</div></div></header>
<main>
<section class="w grid"><div class="card"><h2>{d['h_por']}</h2>{por}</div>
<div class="foto" style="background-image:url('{img('libro', 900)}')" role="img" aria-label="Libros abiertos"><small>{d['foto']}: {F['libro'][1]} / Unsplash</small></div></section>
<section class="w grid"><div class="card b"><h2>{d['h_trab']}</h2><ul>{lis}</ul></div><div class="card"><h2>{d['h_form']}</h2><p>{d['form']}</p></div></section>
<section class="w"><div class="orcid"><div class="t"><h2>{d['h_orcid']}</h2><p>{d['orcid']}</p><div class="links"><a href="{ORCID}" rel="me noopener" target="_blank">orcid.org/0009-0003-1626-8749 →</a></div></div>
<div class="ft" style="background-image:url('{img('estante', 900)}')" role="img" aria-label="Estantería de libros"><small style="position:absolute;right:10px;bottom:8px;font-size:.72rem">{d['foto']}: {F['estante'][1]} / Unsplash</small></div></div></section>
<section class="w"><h2>{d['h_ver']}</h2><div class="ver">{ver}</div></section>
</main>
</body>
</html>
'''


web_a = os.path.join(base, 'aurzane.com', 'public_html')
n['paginas'] += guardar('aurzane.com', os.path.join(web_a, 'autor', 'index.html'), pagina(T['es']))
n['paginas'] += guardar('aurzane.com', os.path.join(web_a, 'en', 'author', 'index.html'), pagina(T['en']))

RX_IMG_FIRMA = re.compile(r'<img src="https://aurzane\.com/img/firma\.png"[^>]*>\s*')   # 28/12/2026 (Adrian): fuera las firmas manuscritas
RX_FIRMA = re.compile(r'(<aside class="firma"[^>]*>.*?)(</aside>)', re.S)
RX_NOMBRE = re.compile(r'((?:Revisado por|Reviewed by|Revisto por) )(Adrian Sánchez Samaniego)(?!</a>)')
web_m = os.path.join(base, 'mind.aurzane.com', 'public_html')


def recorrer(raiz):
    for d, subs, fs in os.walk(raiz):
        subs[:] = [s for s in subs if s not in ('eliminar', 'privado', 'node_modules')]
        for f in fs:
            if f.endswith('.html'): yield os.path.join(d, f)


for _f in ('sobre-aurzane.html', 'en/about.html', 'en/sobre-aurzane.html'):
    _r = os.path.join(web_a, _f)
    if os.path.exists(_r):
        _s = open(_r, encoding='utf-8').read()
        if 'img/firma.png' in _s: n['sin_firma'] = n.get('sin_firma', 0) + guardar('aurzane.com', _r, RX_IMG_FIRMA.sub('', _s))
for web, raiz in (('mind.aurzane.com', web_m), ('aurzane.com', os.path.join(web_a, 'articulos')),
                  ('live.aurzane.com', os.path.join(base, 'live.aurzane.com', 'public_html')), ('learn.aurzane.com', os.path.join(base, 'learn.aurzane.com', 'public_html'))):
    if not os.path.isdir(raiz): continue
    for ruta in recorrer(raiz):
        s = open(ruta, encoding='utf-8').read(); t = s
        if 'img/firma.png' in t: t = RX_IMG_FIRMA.sub('', t); n['sin_firma'] = n.get('sin_firma', 0) + 1
        if web in ('live.aurzane.com', 'learn.aurzane.com'):
            if t != s: n['enlaces'] += guardar(web, ruta, t)
            continue
        en = '/en/' in ruta.replace(raiz, '') or '<html lang="en"' in s
        url_a = URL_EN if en else URL_ES
        t = RX_NOMBRE.sub(lambda m: f'{m.group(1)}<a href="{url_a}" data-az="autor" style="color:inherit;text-decoration:none;border-bottom:1px solid currentColor">{m.group(2)}</a>', t)
        if 'data-az="autor-firma"' not in t and RX_FIRMA.search(t):
            et = 'About the author' if en else 'Sobre el autor'
            linea = (f'<p class="az-autor" data-az="autor-firma" style="margin:8px 0 0;font-size:.9rem"><a href="{url_a}" style="font-weight:700;color:inherit;text-decoration:none">{NOMBRE}</a>'
                     f' · <a href="{url_a}" style="color:inherit;text-decoration:none">{et}</a> · <a href="{ORCID}" rel="noopener" target="_blank" style="color:inherit;text-decoration:none">ORCID</a></p>')
            t = RX_FIRMA.sub(lambda m: m.group(1) + linea + m.group(2), t, count=1)
            can = re.search(r'<link rel="canonical" href="([^"]+)"', t)
            ld = {'@context': 'https://schema.org', '@type': 'WebPage', 'url': can.group(1) if can else '', 'reviewedBy': PERSONA, 'author': {'@id': PERSONA['@id']}}
            t = t.replace('</head>', f'<script type="application/ld+json" data-az="autor">{json.dumps(ld, ensure_ascii=False)}</script>\n</head>', 1)
            n['firmas'] += 1
        rel = ruta.replace(raiz, '')
        es_test = web == 'mind.aurzane.com' and re.search(r'/(test-de-|teste-de-|[a-z-]*-test-)', rel)
        if 'data-az="autor-firma"' not in t and not RX_FIRMA.search(t) and es_test and '<footer' in t:
            pt = '/pt/' in rel
            et = 'Sobre o autor' if pt else ('About the author' if en else 'Sobre el autor')
            rol = 'Psicólogo clínico' if pt else ('Clinical psychologist' if en else 'Psicólogo clínico')
            texto = ('Revisa e assina os testes do AURZANE MIND.' if pt else ('Reviews and signs the AURZANE MIND tests.' if en else 'Revisa y firma los tests de AURZANE MIND.'))
            caja = (f'<aside class="az-autor-caja" data-az="autor-firma" style="max-width:1120px;margin:30px auto;padding:18px 22px;border-radius:16px;'
                    f'background:color-mix(in srgb,#2457B0 9%,#fff);border-left:5px solid #2457B0;color:#2E2620;font-size:.95rem">'
                    f'<b><a href="{url_a}" style="color:inherit;text-decoration:none">{NOMBRE}</a></b>, {rol.lower()}. {texto} '
                    f'<a href="{url_a}" style="color:#2457B0;font-weight:600;text-decoration:none">{et}</a> · '
                    f'<a href="{ORCID}" rel="noopener" target="_blank" style="color:#2457B0;font-weight:600;text-decoration:none">ORCID</a></aside>\n')
            t = t.replace('<footer', caja + '<footer', 1)
            can = re.search(r'<link rel="canonical" href="([^"]+)"', t)
            ld = {'@context': 'https://schema.org', '@type': 'WebPage', 'url': can.group(1) if can else '', 'reviewedBy': PERSONA, 'author': {'@id': PERSONA['@id']}}
            t = t.replace('</head>', f'<script type="application/ld+json" data-az="autor">{json.dumps(ld, ensure_ascii=False)}</script>\n</head>', 1)
            n['firmas'] += 1
        if t != s:
            if 'data-az="autor"' in t and t.count('data-az="autor"') > s.count('data-az="autor"'): n['enlaces'] += 1
            guardar(web, ruta, t)

# 4. (28/12/2026, Adrian: «quítalo, deja solo el ORCID») sin número de registro SENESCYT en las páginas públicas; en
#    «Sobre AURZANE» se pone el ORCID y el enlace a la página de autor. Los informes de OVP (archivos .js) no se tocan.
RX_SEN = re.compile(r'\s*\((?:[Rr]egistr(?:o|ation) )?SENESCYT[^)]{0,16}1033-2023-2618464\)|,?\s*(?:[Rr]egistro )?SENESCYT N\.?\s?º?\s?1033-2023-2618464')
n['senescyt'] = 0; quedan = 0
for web in ['aurzane.com', 'mind.aurzane.com', 'nexus.aurzane.com', 'live.aurzane.com', 'learn.aurzane.com', 'build.aurzane.com', 'ovp.aurzane.com']:
    raiz = os.path.join(base, web, 'public_html')
    if not os.path.isdir(raiz): continue
    for ruta in recorrer(raiz):
        s = open(ruta, encoding='utf-8', errors='ignore').read()
        if '1033-2023-2618464' not in s and 'Adrián' not in s: continue
        t = s.replace('Adrián Sánchez', 'Adrian Sánchez').replace('Adrián Mauricio', 'Adrian Mauricio')   # 28/12/2026: su nombre va sin tilde
        t = t.replace('Registro SENESCYT 1033-2023-2618464', 'ORCID 0009-0003-1626-8749')   # certificados de LEARN
        t = RX_SEN.sub('', t)
        if ruta.endswith('sobre-aurzane.html') and 'data-az="autor-orcid"' not in t:
            t = t.replace('es el responsable de AURZANE.</p>', 'es el responsable de AURZANE. <span data-az="autor-orcid">Perfil verificable en '
                          f'<a href="{ORCID}" rel="me noopener" target="_blank">ORCID</a> · <a href="{URL_ES}">Sobre el autor</a></span></p>', 1)
        if t != s: n['senescyt'] += guardar(web, ruta, t)
        if '1033-2023-2618464' in t: quedan += 1; print('  sigue el número en', ruta.replace(base, ''))
print('autor:', n, '· páginas que aún muestran el número:', quedan)

# 5. (29/12/2026, Adrian: «quita esos datos que no son importantes y puede ser riesgoso») el aviso legal y la privacidad ya no
#    muestran el NIE ni la dirección exacta: queda el nombre, la ciudad y el correo. Sin copiar aquí ningún dato personal.
RX_NIE_TOK = re.compile(r'\b[XYZ]\d{7}[A-HJ-NP-TV-Z]\b')
RX_LI = re.compile(r'\s*<li>(?:(?!</li>).){0,200}?(?:NIE/NIF|NIE:|NIF:|ID number)(?:(?!</li>).){0,200}?</li>', re.S | re.I)
RX_ETQ = re.compile(r',?\s*(?:con\s+|with\s+)?(?:NIE/NIF|NIE|NIF)\s*(?:n\.?\s?º\s*)?:?\s*(?:<[^>]+>\s*)*(?=[XYZ]\d{7})', re.I)
RX_DOM = re.compile(r'(<strong>(?:Domicilio|Dirección|Address):</strong>)[^<]*', re.I)
RX_CALLE = re.compile(r'(?:Avenida|Avda\.?|Calle|C/)\s[^,<]{2,40},\s*\d{1,4}[^,<]{0,12},\s*(?:\d{5}\s+)?(?=Salamanca)')
n['datos_personales'] = 0
for web in ['aurzane.com', 'mind.aurzane.com', 'nexus.aurzane.com', 'live.aurzane.com', 'learn.aurzane.com', 'build.aurzane.com', 'ovp.aurzane.com']:
    raiz = os.path.join(base, web, 'public_html')
    if not os.path.isdir(raiz): continue
    for ruta in recorrer(raiz):
        s = open(ruta, encoding='utf-8', errors='ignore').read()
        if not RX_NIE_TOK.search(s) and not RX_CALLE.search(s): continue
        t = RX_LI.sub('', s); t = RX_ETQ.sub('', t); t = RX_NIE_TOK.sub('', t); t = RX_CALLE.sub('', t)
        t = RX_DOM.sub(lambda m: m.group(1) + ' Salamanca (España)', t)
        if t != s: n['datos_personales'] += 1; guardar(web, ruta, t)
        if RX_NIE_TOK.search(t) or RX_CALLE.search(t): print('  siguen datos personales en', ruta.replace(base, ''))
print('datos personales quitados en', n['datos_personales'], 'páginas')
