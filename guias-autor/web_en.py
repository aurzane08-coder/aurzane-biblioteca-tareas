"""MIND guides in English (21/12/2026): mind.aurzane.com/en/guides/<slug>/ and the index mind.aurzane.com/en/guides/.
Same design as the Spanish guides (guias-autor/web.py), built from the translated master texts in guias-autor/textos_en/
(made by traducir_en.py). Only guides that already have an English text are published; each one links to its Spanish version
with hreflang and to the English test of its topic. Usage: python3 guias-autor/web_en.py  → guias-autor/web_en/"""
import html, json, os, re, sys, datetime
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import generar as G
import web as W

SAL = os.path.join(AQUI, 'web_en'); BASE = 'https://mind.aurzane.com/en/guides/'; BASE_ES = 'https://mind.aurzane.com/guias/'
ADS = W.ADS
e = lambda s: html.escape(str(s or ''), quote=True)
M = 'https://mind.aurzane.com/en/'
TEST = {'ansiedad': (M + 'anxiety-test-gad-7/', 'Anxiety test (GAD-7)'), 'depresion': (M + 'depression-test-phq-9/', 'Depression test (PHQ-9)'),
        'estres': (M + 'stress-test-dass-21/', 'Stress test (DASS-21)'), 'autoestima': (M + 'self-esteem-test-rosenberg/', 'Self-esteem test (Rosenberg)'),
        'burnout': (M + 'burnout-test-cbi/', 'Burnout test (CBI)'), 'personalidad': (M + 'personality-test-big-five/', 'Personality test (Big Five)'),
        'soledad': (M + 'loneliness-test-ucla-3/', 'Loneliness test (UCLA-3)'), 'resiliencia': (M + 'resilience-test-brs/', 'Resilience test (BRS)'),
        'autocompasion': (M + 'self-compassion-test-scs-sf/', 'Self-compassion test'), 'autoeficacia': (M + 'self-efficacy-test-gse/', 'Self-efficacy test (GSE)'),
        'tdah': (M + 'adhd-test-asrs/', 'Adult ADHD test (ASRS)')}
GRUPOS = [('ansiedad', 'Anxiety'), ('depresion', 'Depression'), ('estres', 'Stress'), ('autoestima', 'Self-esteem'), ('burnout', 'Burnout'), ('sueno', 'Sleep'),
          ('tdah', 'Adult ADHD'), ('personalidad', 'Personality'), ('soledad', 'Loneliness'), ('bienestar', 'Wellbeing and life satisfaction'),
          ('resiliencia', 'Resilience'), ('autocompasion', 'Self-compassion'), ('autoeficacia', 'Self-efficacy'), ('habitos', 'Healthy habits'),
          ('relaciones', 'Relationships'), ('emociones', 'Emotions'), ('familia', 'Family and parenting'), ('estudio', 'Study and exams'), ('trabajo', 'Work and career')]
# Free, confidential crisis lines in English-speaking countries (and Spain, where AURZANE is based)
CRISIS = [('United States', '988', 'Suicide & Crisis Lifeline, call or text, 24/7'), ('Canada', '988', 'Suicide Crisis Helpline, call or text, 24/7'),
          ('United Kingdom', '116 123', 'Samaritans, 24/7'), ('Ireland', '116 123', 'Samaritans, 24/7'), ('Australia', '13 11 14', 'Lifeline, 24/7'),
          ('New Zealand', '1737', 'Need to talk? Call or text, 24/7'), ('Spain', '024', 'Suicidal behaviour helpline, 24/7')]


def test_de(g):
    if g['slug'].startswith('satisfaccion'): return (M + 'life-satisfaction-test-swls/', 'Life satisfaction test (SWLS)')
    if g['slug'].startswith('bienestar'): return (M + 'wellbeing-test-who-5/', 'Wellbeing test (WHO-5)')
    if g['slug'].startswith('ejercicios'): return (M + 'exercises/', 'Guided exercises')
    return TEST.get(g['tema'], (M, 'MIND tests'))


def cabeza(titulo, desc, url, url_es, foto, extra=''):
    alt = (f'<link rel="alternate" hreflang="en" href="{url}"><link rel="alternate" hreflang="es" href="{url_es}"><link rel="alternate" hreflang="x-default" href="{url_es}">')
    return f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<script src="https://aurzane.com/aurzane-paleta.js"></script>
<title>{e(titulo)} | AURZANE MIND</title>
<meta name="description" content="{e(desc)}"><link rel="canonical" href="{url}">{alt}
<meta property="og:title" content="{e(titulo)}"><meta property="og:description" content="{e(desc)}"><meta property="og:type" content="article">
<meta property="og:url" content="{url}"><meta property="og:image" content="{e(foto)}"><meta property="og:locale" content="en_US"><meta name="twitter:card" content="summary_large_image">
<meta name="google-adsense-account" content="{ADS}"><script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADS}" crossorigin="anonymous"></script>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400..600;1,6..72,400..500&family=Manrope:wght@500;700;800&display=swap" rel="stylesheet">
<script>(function(){{ try {{ if (localStorage.getItem('aurzane-tema') === 'oscuro') document.documentElement.setAttribute('data-tema','oscuro'); }} catch(e){{}} }})();</script>
{extra}</head><body>
<header class="topbar" data-nosnippet><div class="wrap"><a class="brand" href="https://mind.aurzane.com/en/">AUR<span class="z">Z</span>ANE<small>/ MIND</small></a>
<nav aria-label="MIND"><a href="/en/guides/">Guides</a><a href="/en/anxiety-test-gad-7/">Anxiety</a><a href="/en/depression-test-phq-9/">Depression</a><a href="/en/stress-test-dass-21/">Stress</a><a href="/en/self-esteem-test-rosenberg/">Self-esteem</a><a href="/en/exercises/">Exercises</a><a class="cuenta" href="{url_es}" hreflang="es" lang="es">Español</a></nav></div></header>
'''


PIE = '''<footer><div class="wrap"><span>© 2026 Adrian Sánchez Samaniego and AURZANE · All rights reserved</span><span><a href="https://mind.aurzane.com/en/guides/">Guides</a><a href="https://mind.aurzane.com/en/">MIND</a><a href="https://aurzane.com/privacidad.html">Privacy</a></span></div></footer>
</body></html>'''


def pagina(g, todas):
    est = G.estilo(g)
    a = g['autor']; po = g.get('portada') or {}; foto = po.get('foto') or ''
    velo, luz, medio = G.colores_foto(foto)
    url = BASE + g['slug'] + '/'; url_es = BASE_ES + (g.get('par') or g['slug']) + '/'; fecha = g.get('fecha') or '2026-11-30'
    url_test, nombre_test = test_de(g)
    caps = g['capitulos']; pausas = {p.get('tras'): p for p in g.get('pausas') or []}
    desc = (g.get('subtitulo') or '')[:158]
    rol = (a.get('rol') or 'Clinical psychologist')
    ld = {'@context': 'https://schema.org', '@type': 'Article', 'headline': g['titulo'], 'description': desc, 'image': foto, 'inLanguage': 'en',
          'datePublished': fecha, 'dateModified': fecha, 'mainEntityOfPage': url,
          'author': {'@type': 'Person', 'name': a['nombre'], 'jobTitle': rol}, 'reviewedBy': {'@type': 'Person', 'name': a['nombre'], 'jobTitle': rol},
          'publisher': {'@type': 'Organization', 'name': 'AURZANE', 'url': 'https://aurzane.com/'}}
    h = [cabeza(g['titulo'], desc, url, url_es, foto, f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'),
         f'<main class="gw"><style>{W.CSS % {"acento": W.legible(est["acento"]), "tinta": est["tinta"], "claro": est["claro"], "pizarra": est["pizarra"], "portada": velo, "luz": luz}}</style>',
         f'<section class="gw-hero" style="background-image:url(\'{e(foto)}\')"><div class="in"><span class="tipo">Practical guide'
         + (f' · {e(g["nivel"])}' if not g.get('compacta') and g.get('nivel') else '') + f'</span><h1>{e(g["titulo"])}</h1><p class="sub">{e(g.get("subtitulo"))}</p></div>'
         + (f'<span class="credito">Photo: {e(po.get("credito"))}</span>' if po.get('credito') else '') + '</section>',
         f'<div class="gw-franja"><div class="in"><span class="ini">AS</span><span><b>Reviewed by {e(a["nombre"])}, {e(rol.lower())}</b>'
         f'<small>{str(fecha)[:4]} edition · <a href="https://aurzane.com/politica-editorial.html">How we review our content</a></small></span></div></div>',
         '<div class="gw-marco"><aside class="gw-lado" aria-label="Guide contents"><div><nav class="gw-indice"><b>In this guide</b><ol><li><a href="#introduction">Before you start</a></li>'
         + ''.join(f'<li><a href="#c{i}">{e(c["titulo"])}</a></li>' for i, c in enumerate(caps, 1))
         + ('<li><a href="#takeaways">Key takeaways</a></li>' if g.get('conclusion') else '') + '<li><a href="#sources">Sources</a></li></ol></nav></div></aside>',
         '<article class="gw-cuerpo">',
         f'<div class="gw-acciones"><a class="gw-btn lleno" href="{url_test}">{"See the exercises" if g.get("compacta") else "Take the " + e(nombre_test)}</a>'
         f'<a class="gw-btn" href="{url_es}" hreflang="es" lang="es">Leer en español</a></div>',
         '<nav class="gw-indice" aria-label="Contents"><b>In this guide</b><ol><li><a href="#introduction">Before you start</a></li>'
         + ''.join(f'<li><a href="#c{i}">{e(c["titulo"])}</a></li>' for i, c in enumerate(caps, 1))
         + ('<li><a href="#takeaways">Key takeaways</a></li>' if g.get('conclusion') else '') + '<li><a href="#sources">Sources</a></li></ol></nav>',
         '<section class="gw-intro" id="introduction">' + ''.join(f'<p>{e(p)}</p>' for p in g.get('introduccion') or []) + '</section>']
    for i, c in enumerate(caps, 1):
        cuerpo = re.sub(r'<h[1-6][^>]*>\s*</h[1-6]>', '', c['html'])
        if c.get('uso'): cuerpo += f'<div class="gw-nota"><h4>When to use it</h4><p>{e(c["uso"])}</p></div>'
        if c.get('consejo'): cuerpo += f'<div class="gw-nota"><h4>A tip</h4><p>{e(c["consejo"])}</p></div>'
        ayuda = ''
        if c.get('_ayuda') or (g.get('ayuda') and i == len(caps)):
            ayuda = ('<div class="gw-ayuda"><h3>If you need help now</h3><p>If you are thinking about hurting yourself or you are in danger, call now. These lines are free and confidential.</p><table>'
                     + ''.join(f'<tr><td>{p}</td><td><b>{n}</b></td><td>{d}</td></tr>' for p, n, d in CRISIS)
                     + '</table><p>In any other country, call your local emergency number: <b>911</b> in North America, <b>112</b> in Europe, <b>999</b> in the UK, <b>000</b> in Australia.</p></div>')
        h.append(f'<section class="gw-cap" id="c{i}"><div class="num">{i:02d}</div><h2>{e(c["titulo"])}</h2>'
                 + (f'<p class="entrada">{e(c["entrada"])}</p>' if c.get('entrada') else '') + cuerpo + ayuda + '</section>')
        p = pausas.get(i)
        if p and p.get('foto'):
            d = p.get('dato')
            h.append(f'<figure class="gw-pausa"><div class="foto" style="background-image:url(\'{e(p["foto"])}\')"><span>Photo: {e(p.get("credito"))}</span></div>'
                     f'<div class="txt{"" if d else " solo"}"><p class="frase">{e(p.get("frase"))}<small>{e(p.get("autor_frase"))}</small></p>'
                     + (f'<div class="dato"><div class="cifra">{e(d["cifra"])}</div><p>{e(d["texto"])}</p><small>Source: {e(d.get("fuente"))}</small></div>' if d else '')
                     + '</div></figure>')
    if g.get('conclusion'):
        h.append('<section class="gw-cap" id="takeaways"><h2>Key takeaways</h2><ul class="gw-llevar">' + ''.join(f'<li>{e(x)}</li>' for x in g['conclusion']) + '</ul></section>')
    fuentes = g.get('fuentes') or G.FUENTES.get(g.get('tema'), []) + G.FUENTES.get('_comun', [])
    nota_tr = '. ' if g.get('tematica') else ', and translated from the original Spanish. '
    _n = a['nombre'].split()
    cita = f'{" ".join(_n[1:])}, {_n[0][0]}. ({fecha[:4]}). {g["titulo"]}. AURZANE. {url}'
    h.append(f'<section class="gw-cap" id="sources"><h2>Sources</h2><ol class="gw-fuentes">' + ''.join(f'<li>{e(x)}</li>' for x in fuentes) + '</ol>'
             f'<p class="gw-der">Written by {e(a["nombre"])}, {e(rol.lower())}{nota_tr}© {fecha[:4]} {e(a["nombre"])} and AURZANE. All rights reserved. '
             f'This guide is for information only and does not replace a professional assessment or treatment.<br>How to cite it: {e(cita)}</p></section></article>')
    rel = [x for x in todas if x['tema'] == g['tema'] and x['slug'] != g['slug']][:6]
    caja = ('<div class="gw-caja"><b>' + ('Practise the exercises' if g.get('compacta') else e(nombre_test)) + '</b><p>'
            + ('Guided exercises, 2 to 10 minutes.' if g.get('compacta') else 'Free, anonymous, with your result right away.')
            + f'</p><a class="gw-btn lleno" href="{url_test}">' + ('See the exercises' if g.get('compacta') else 'Take the test') + '</a>'
            + f'<a class="gw-btn" href="{url_es}" hreflang="es" lang="es">Leer en español</a></div>')
    mini = ''.join(f'<a href="/en/guides/{x["slug"]}/"><span>{k}</span>{e(x["titulo"])}</a>' for k, x in enumerate(rel[:3], 1))   # sin fotos: ya salen abajo en «Otras guías»
    h.append('<aside class="gw-lado" aria-label="Related"><div>' + caja + (f'<div class="gw-caja"><b>On this topic</b><div class="gw-mini">{mini}</div></div>' if mini else '') + '</div></aside></div>')
    if rel:
        h.append('<section class="gw-rel"><h2>More guides on this topic</h2><div class="gw-tarjetas">'
                 + ''.join(f'<a class="gw-tarjeta" href="/en/guides/{x["slug"]}/" style="background-image:url(\'{e((x.get("portada") or {}).get("foto"))}\')"><div><small>{e(x.get("nivel"))}</small><b>{e(x["titulo"])}</b></div></a>' for x in rel)
                 + '</div></section>')
    h.append('</main>' + PIE)
    return '\n'.join(h)


def indice(todas):
    desc = 'Practical psychology guides written by a clinical psychologist: what your test result means, what to do this week and when to ask for help. Free.'
    portada = (todas[0].get('portada') or {}).get('foto') or ''
    h = [cabeza('Practical psychology guides', desc, BASE, BASE_ES, portada),
         f'<main class="gw"><style>{W.CSS % {"acento": "#41779E", "tinta": "#13243A", "claro": "#E3EDF5", "pizarra": "#4A6075", "portada": "#0F2533", "luz": "#DCEBF5"}}</style>',
         f'<section class="gw-hero" style="background-image:url(\'{e(portada)}\');min-height:420px"><div class="in"><span class="tipo">Guide collection</span><h1>Practical psychology guides</h1>'
         f'<p class="sub">A guide for each result of our tests: what it means, what you may notice, what to do this week and when to ask for help. Written and reviewed by Adrian Sánchez Samaniego, clinical psychologist.</p></div></section>',
         '<div class="gw-idx">']
    COL = [('#A9C6F5', '#2457B0'), ('#F2D06B', '#7A5B00'), ('#C9B2F7', '#6A41C4'), ('#F5A05A', '#A84B0C'), ('#E8DFC9', '#6B5E40')]
    grupos = [(t, n, [x for x in todas if x['tema'] == t]) for t, n in GRUPOS]
    grupos = [gr for gr in grupos if gr[2]]
    h.append('<details class="gw-temas-menu"><summary><span>Choose a topic</span><small>' + str(len(grupos)) + ' topics</small></summary><nav class="gw-temas-lista" aria-label="Topics">' + ''.join(
        f'<a href="#topic-{t}" style="--t2:{COL[k % 5][1]}"><i></i>{e(n)}<span>{len(xs)}</span></a>' for k, (t, n, xs) in enumerate(grupos)) + '</nav></details>')
    for k, (tema, nombre, xs) in enumerate(grupos):
        h.append(f'<section class="gw-tema" id="topic-{tema}" style="--t:{COL[k % 5][0]};--t2:{COL[k % 5][1]}"><div class="gw-tema-cab"><div><h3>{e(nombre)}</h3><small>{len(xs)} guide{"s" if len(xs) != 1 else ""}</small></div></div><div class="gw-tarjetas">' + ''.join(
            f'<a class="gw-tarjeta" href="/en/guides/{x["slug"]}/" style="background-image:url(\'{e((x.get("portada") or {}).get("foto"))}\')"><div><small>{e(x.get("nivel"))}</small><b>{e(x["titulo"])}</b></div></a>' for x in xs) + '</div></section>')
    h.append(f'<p style="margin-top:30px">More guides in Spanish: <a href="{BASE_ES}" hreflang="es" lang="es">Guías prácticas de psicología</a>.</p></div></main>' + PIE)
    return '\n'.join(h)


def main():
    os.makedirs(SAL, exist_ok=True)
    d_en = os.path.join(AQUI, 'textos_en')
    todas = [json.load(open(os.path.join(d_en, f), encoding='utf-8')) for f in sorted(os.listdir(d_en)) if f.endswith('.json')] if os.path.isdir(d_en) else []
    if not todas: print('Aún no hay guías en inglés'); return
    orden = {t: k for k, (t, _) in enumerate(GRUPOS)}
    todas.sort(key=lambda x: (orden.get(x['tema'], 99), x['slug'].startswith('ejercicios'), x['slug']))
    for g in todas:
        if g.get('tematica'): G.completar(g)   # 23/12/2026: fotos reales del tema en portada y pausas
        d = os.path.join(SAL, g['slug']); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(pagina(dict(g), todas))
    open(os.path.join(SAL, 'index.html'), 'w', encoding='utf-8').write(indice(todas))
    hoy = datetime.date.today().isoformat()
    open(os.path.join(SAL, 'sitemap.xml'), 'w', encoding='utf-8').write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + ''.join(f'<url><loc>{u}</loc><lastmod>{hoy}</lastmod></url>' for u in [BASE] + [BASE + g['slug'] + '/' for g in todas]) + '</urlset>\n')
    json.dump(sorted(g['slug'] for g in todas), open(os.path.join(SAL, 'hechas.json'), 'w'))
    print('English guides:', len(todas), 'pages + index')


if __name__ == '__main__':
    main()
