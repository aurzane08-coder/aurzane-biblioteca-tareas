"""Mejoras de diseño y audio de AURZANE MIND (28/12/2026, Adrian: «plan para mejorar aún más MIND… y aplicar»).
Repetible (marcas data-az="mind-mejoras" y data-az="voz"). En mind.aurzane.com:
  1. Estilo común: color por bloque en los pasos de OVP y sus planes (portada), en los niveles de puntuación de los tests,
     en «Cómo se hace» de los ejercicios y en las preguntas frecuentes; banda con foto para «Comenzar gratis»;
     etiquetas sin mayúsculas sostenidas. Claro primero; el oscuro ([data-tema="oscuro"]) usa los tonos suaves.
  2. Tests y ejercicios: la guía larga del final queda plegada en «Leer la guía completa» (sigue en la página para Google),
     con su primer párrafo visible.
  3. Ejercicios: corrige la concordancia «deja la espalda relajados» y carga la voz grabada (ejercicios/audio/voz.js,
     de mind/audio/grabar.py) antes del guion; si el archivo no está, la página sigue con la voz del navegador.
Copia previa en mind.aurzane.com/eliminar/mind-mejoras-FECHA/. Uso: python3 - www < mind_mejoras.py"""
import os, re, sys, shutil, datetime, hashlib, glob, json
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www'))
WEB = os.path.join(base, 'mind.aurzane.com', 'public_html')
hoy = datetime.datetime.now().strftime('%Y%m%d-%H%M')
n = {'estilo': 0, 'guia': 0, 'voz': 0, 'erratas': 0, 'faq_unidas': 0}
FOTO_CTA = 'https://images.unsplash.com/photo-1434030216411-0b793f4b4173?auto=format&fit=crop&w=1600&q=70'  # Unseen Studio, Unsplash (persona escribiendo)

CSS = """<style data-az="mind-mejoras">
html.az-ds body .sh-eyebrow,html.az-ds body .eyebrow,html body .sh-eyebrow,html body .eyebrow{text-transform:none!important;letter-spacing:.01em!important;font-size:.88rem!important}
.proceso-steps>.proceso-step:nth-child(4n+1),.tarjetas>.tcard:nth-child(4n+1),.g-pasos>li:nth-child(4n+1),details.faq:nth-of-type(4n+1),.planes-grid>.plan-card:nth-child(3n+1){--c:#2457B0;--cs:#A9C6F5}
.proceso-steps>.proceso-step:nth-child(4n+2),.tarjetas>.tcard:nth-child(4n+2),.g-pasos>li:nth-child(4n+2),details.faq:nth-of-type(4n+2),.planes-grid>.plan-card:nth-child(3n+2){--c:#7A5B00;--cs:#F2D06B}
.proceso-steps>.proceso-step:nth-child(4n+3),.tarjetas>.tcard:nth-child(4n+3),.g-pasos>li:nth-child(4n+3),details.faq:nth-of-type(4n+3),.planes-grid>.plan-card:nth-child(3n+3){--c:#A84B0C;--cs:#F5A05A}
.proceso-steps>.proceso-step:nth-child(4n+4),.tarjetas>.tcard:nth-child(4n+4),.g-pasos>li:nth-child(4n+4),details.faq:nth-of-type(4n+4){--c:#6A41C4;--cs:#C9B2F7}
.proceso-step,.plan-card,.tarjetas>.tcard{background:color-mix(in srgb,var(--cs) 15%,var(--surface))!important;border:1px solid color-mix(in srgb,var(--cs) 55%,transparent)!important;border-top:5px solid var(--c)!important}
.proceso-step .num,.tarjetas>.tcard .big,.plan-card h3{color:var(--c)}
.plan-card.destacado{background:color-mix(in srgb,var(--cs) 30%,var(--surface))!important;box-shadow:0 14px 34px -18px color-mix(in srgb,var(--c) 70%,transparent)}
@media(min-width:900px){.plan-card.destacado{transform:scale(1.04)}.tarjetas{grid-template-columns:repeat(auto-fit,minmax(190px,1fr))!important}}
.g-pasos{list-style:none;padding-left:0!important;counter-reset:azp;display:grid;gap:10px;max-width:none!important;grid-template-columns:repeat(auto-fit,minmax(220px,1fr))}
.g-pasos>li{counter-increment:azp;position:relative;margin:0!important;padding:14px 16px 14px 56px;border-radius:14px;background:color-mix(in srgb,var(--cs) 16%,var(--surface));border-left:5px solid var(--c)}
.g-pasos>li::before{content:counter(azp);position:absolute;left:14px;top:12px;width:30px;height:30px;border-radius:50%;display:grid;place-items:center;font-family:'Bodoni Moda',serif;font-size:1.05rem;color:#fff;background:var(--c)}
details.faq{background:color-mix(in srgb,var(--cs) 11%,var(--surface));border:1px solid color-mix(in srgb,var(--cs) 45%,transparent)!important;border-left:5px solid var(--c)!important;border-radius:12px;padding:12px 16px!important;margin:10px 0}
details.faq[open]{background:color-mix(in srgb,var(--cs) 18%,var(--surface))}
.az-cta-foto{margin-top:26px!important;padding:40px 22px;border-radius:18px;background:linear-gradient(90deg,rgba(15,36,29,.95),rgba(15,36,29,.5)),url(""" + FOTO_CTA + """) center/cover;color:#F7F4EC}
.az-cta-foto b{display:block;font-family:'Bodoni Moda',serif;font-weight:400;font-size:1.5rem;margin-bottom:12px}
.az-cta-foto small{display:block;margin-top:10px;font-size:.75rem;opacity:.8}
.az-cta-foto small a{color:inherit}
details.az-guia-leer{margin-top:10px}
details.az-guia-leer>summary{cursor:pointer;display:inline-flex;align-items:center;gap:8px;min-height:40px;padding:8px 18px;border-radius:999px;font-weight:600;background:color-mix(in srgb,#A9C6F5 22%,var(--surface));border:1px solid color-mix(in srgb,#A9C6F5 60%,transparent);list-style:none}
details.az-guia-leer>summary::-webkit-details-marker{display:none}
details.az-guia-leer>summary::after{content:'\\25BE'}
details.az-guia-leer[open]>summary::after{content:'\\25B4'}
div#guia.guia.panel{background:radial-gradient(120% 90% at 50% 0%,#DCEBE4 0%,#E4ECF6 45%,#FBF8F2 100%)!important;border:1px solid color-mix(in srgb,#A9C6F5 55%,transparent)!important}
[data-tema="oscuro"] div#guia.guia.panel{background:radial-gradient(120% 90% at 50% 0%,#1D3A31 0%,#17263A 50%,#121A1F 100%)!important;border-color:rgba(169,198,245,.18)!important}
.bloque .angosto{max-width:1040px!important}
.angosto>details{background:color-mix(in srgb,#A9C6F5 11%,var(--surface,#fff));border:1px solid color-mix(in srgb,#A9C6F5 45%,transparent)!important;border-left:5px solid #2457B0!important;border-radius:12px;padding:12px 16px!important;margin:10px 0}
.angosto>details:nth-of-type(4n+2){border-left-color:#7A5B00!important;background:color-mix(in srgb,#F2D06B 12%,var(--surface,#fff))}
.angosto>details:nth-of-type(4n+3){border-left-color:#A84B0C!important;background:color-mix(in srgb,#F5A05A 11%,var(--surface,#fff))}
.angosto>details:nth-of-type(4n+4){border-left-color:#6A41C4!important;background:color-mix(in srgb,#C9B2F7 12%,var(--surface,#fff))}
.az-guia>p,.az-guia details.az-guia-leer>p,.az-guia details.az-guia-leer>h3,.az-guia details.az-guia-leer>ul{margin-left:auto!important;margin-right:auto!important}
.az-mi .section-head{display:flex;justify-content:space-between;align-items:flex-end;gap:12px;flex-wrap:wrap}
.az-mi-mas{display:inline-flex;align-items:center;min-height:40px;padding:8px 18px;border-radius:999px;font-weight:600;font-size:.88rem;text-decoration:none;color:var(--text,inherit);border:1px solid var(--border)}
.az-mi-mas:hover{border-color:currentColor}
.az-mi-guias{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:16px}
.az-mi-guias a{position:relative;display:flex;flex-direction:column;justify-content:flex-end;min-height:280px;padding:18px;border-radius:16px;overflow:hidden;text-decoration:none;color:#fff;background:#1b2a26 center/cover}
.az-mi-guias a::before{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(15,36,29,0) 30%,rgba(15,36,29,.92))}
.az-mi-guias a>*{position:relative}
.az-mi-guias span{font-size:.72rem;font-weight:700;opacity:.9;margin-bottom:4px}
.az-mi-guias b{font-family:'Bodoni Moda',serif;font-weight:400;font-size:1.35rem;line-height:1.2}
.az-mi-guias a:hover,.az-mi-ejs a:hover{transform:translateY(-3px)}
.az-mi-guias a,.az-mi-ejs a{transition:transform .2s ease}
.az-mi-ejs{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px}
.az-mi-ejs a{display:flex;flex-direction:column;gap:6px;min-height:150px;padding:18px;border-radius:16px;text-decoration:none;color:#fff}
.az-mi-ejs i{font-style:normal;font-size:1.6rem}
.az-mi-ejs b{font-family:'Bodoni Moda',serif;font-weight:400;font-size:1.25rem}
.az-mi-ejs span{font-size:.86rem;line-height:1.45;opacity:.9}
.az-guia[data-az="guia-v2"]>h2{font-size:clamp(1.6rem,3vw,2.2rem)!important;margin-bottom:.6em}
.az-iintro{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:28px;align-items:center;margin:0 0 26px}
.az-iintro figure{margin:0!important}.az-iintro figure img{border-radius:16px}
.az-iintro-t p{font-size:1.02rem;line-height:1.7}
.az-ig{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:16px;margin:8px 0 26px}
.az-ic{position:relative;padding:22px 22px 18px;border-radius:16px;background:color-mix(in srgb,var(--cs) 13%,var(--surface,#fff));border:1px solid color-mix(in srgb,var(--cs) 50%,transparent);border-top:5px solid var(--c)}
.az-ic:nth-child(5n+1){--c:#2457B0;--cs:#A9C6F5}.az-ic:nth-child(5n+2){--c:#7A5B00;--cs:#F2D06B}.az-ic:nth-child(5n+3){--c:#6A41C4;--cs:#C9B2F7}.az-ic:nth-child(5n+4){--c:#A84B0C;--cs:#F5A05A}.az-ic:nth-child(5n+5){--c:#6B5E40;--cs:#E8DFC9}
.az-ic .n{display:inline-grid;place-items:center;width:34px;height:34px;border-radius:50%;background:var(--c);color:#fff;font:600 .9rem 'Bodoni Moda',serif;margin-bottom:8px}
.az-ic h3{margin:0 0 8px!important;font-size:1.15rem!important;line-height:1.3;color:var(--c)}
.az-ic p,.az-ic li{font-size:.93rem!important;line-height:1.6!important}
.az-ic ul{padding-left:1.1em!important}.az-ic li::marker{color:var(--c)}
.az-ifaq{margin:10px 0 18px}.az-ifaq details{background:color-mix(in srgb,#A9C6F5 10%,var(--surface,#fff));border:1px solid color-mix(in srgb,#A9C6F5 40%,transparent)!important;border-left:5px solid #2457B0!important;border-radius:12px;padding:12px 16px!important;margin:8px 0}
.az-ifuentes{font-size:.86rem;opacity:.85}.az-ifuentes h3{font-size:1rem!important}
@media(max-width:760px){.az-iintro{grid-template-columns:1fr}.az-ig{grid-template-columns:1fr}}
[data-tema="oscuro"] .az-ic h3{color:var(--cs)}[data-tema="oscuro"] .az-ic{background:color-mix(in srgb,var(--cs) 8%,var(--surface,#151a18))}
[data-tema="oscuro"] .proceso-step .num,[data-tema="oscuro"] .tarjetas>.tcard .big,[data-tema="oscuro"] .plan-card h3{color:var(--cs)}
[data-tema="oscuro"] .proceso-step,[data-tema="oscuro"] .plan-card,[data-tema="oscuro"] .tarjetas>.tcard,[data-tema="oscuro"] .g-pasos>li,[data-tema="oscuro"] details.faq{background:color-mix(in srgb,var(--cs) 10%,var(--surface))!important}
[data-tema="oscuro"] .g-pasos>li::before{background:var(--cs);color:#0E1513}
</style>"""

RELAJ = {'la': 'relajada', 'las': 'relajadas', 'el': 'relajado', 'los': 'relajados'}


def concord(m):
    art = m.group(1); return f'deja {art} {m.group(2)} {RELAJ[art]}'


def unir_faq(s):
    """Google da error si una página tiene dos FAQPage: se unen sus preguntas en la primera y se quita la segunda."""
    bloques = list(re.finditer(r'<script type="application/ld\+json">(.*?)</script>\n?', s, re.S))
    faqs = []
    for m in bloques:
        try: d = json.loads(m.group(1))
        except Exception: continue
        nodos = d.get('@graph', [d]) if isinstance(d, dict) else []
        for nd in nodos:
            if isinstance(nd, dict) and nd.get('@type') == 'FAQPage': faqs.append((m, d, nd))
    if len(faqs) < 2: return s
    m0, d0, f0 = faqs[0]
    vistos = {q.get('name') for q in f0.get('mainEntity', [])}
    quitar = []
    for m, d, nd in faqs[1:]:
        for q in nd.get('mainEntity', []):
            if q.get('name') not in vistos: f0.setdefault('mainEntity', []).append(q); vistos.add(q.get('name'))
        if d is nd or d.get('@graph') == [nd]: quitar.append(m)
        else: d['@graph'].remove(nd)   # (no ocurre hoy) FAQPage dentro de otro grafo
    for m in sorted(quitar, key=lambda x: -x.start()): s = s[:m.start()] + s[m.end():]
    nuevo = '<script type="application/ld+json">' + json.dumps(d0, ensure_ascii=False) + '</script>\n'
    s = s.replace(m0.group(0), nuevo, 1)
    n['faq_unidas'] += 1
    return s


TIPO_ES = "const TIPO_ES={Research:'Investigación',Analysis:'Análisis',Guide:'Guía',AURZANE:'AURZANE'};"


def inicio_extra(s):
    """Portada: tipos de artículo en español, categorías sin «(1)» y dos secciones nuevas (guías completas y ejercicios guiados)."""
    if 'const TIPO_ES=' not in s and 'const TIPO_OVERRIDE' in s:
        s = s.replace('const TIPO_OVERRIDE', TIPO_ES + '\nconst TIPO_OVERRIDE', 1)
    s = s.replace('">${tipoArticulo(main)}</span>', '">${TIPO_ES[tipoArticulo(main)]||tipoArticulo(main)}</span>')
    s = s.replace('">${tipoArticulo(a)}</span>', '">${TIPO_ES[tipoArticulo(a)]||tipoArticulo(a)}</span>')
    s = s.replace(' (${presentes[key]})</span>', '${presentes[key]>2?\' (\'+presentes[key]+\')\':\'\'}</span>')
    s = re.sub(r'<section data-az="mind-inicio".*?</section>\n {0,6}', '', s, flags=re.S)
    usadas = set(re.findall(r'photo-[\w-]+', s))
    gi = os.path.join(WEB, 'guias', 'index.html'); ei = os.path.join(WEB, 'ejercicios', 'index.html')
    guias, ejs = [], []
    if os.path.exists(gi):
        t = open(gi, encoding='utf-8').read()
        m = re.search(r'<section class="gw-destacadas">(.*?)</section>', t, re.S)
        for a in re.findall(r'<a class="gw-tarjeta" href="([^"]+)" style="background-image:url\(\'([^\']+)\'\)"><div><small>[^<]*</small><b>([^<]+)</b>', m.group(1) if m else ''):
            pid = re.search(r'photo-[\w-]+', a[1])
            if pid and pid.group(0) in usadas: continue
            guias.append(a)
            if pid: usadas.add(pid.group(0))
            if len(guias) == 4: break
    if os.path.exists(ei):
        t = open(ei, encoding='utf-8').read()
        todos = re.findall(r'<a class="scard" style="background:(linear-gradient\([^"]+\))" href="([^"]+)"[^>]*><span class="e">([^<]*)</span><b>([^<]+)</b><span>([^<]+)</span></a>', t)
        ELEGIDOS = ['respiracion-4-7-8', 'relajacion-muscular-progresiva', 'escaneo-corporal', 'tecnica-5-4-3-2-1', 'lugar-seguro']
        PAL = ['linear-gradient(150deg,#2457B0,#142e5e)', 'linear-gradient(150deg,#8a6a08,#3f3000)', 'linear-gradient(150deg,#6A41C4,#2f1a63)',
               'linear-gradient(150deg,#A84B0C,#4f2205)', 'linear-gradient(150deg,#2f6b5a,#12302a)']
        por = {x[1].strip('/').split('/')[-1]: x for x in todos}
        ejs = [(PAL[k],) + por[sl][1:] for k, sl in enumerate([x for x in ELEGIDOS if x in por])]
    if not guias and not ejs: return s
    h = '<section data-az="mind-inicio" class="az-mi" style="margin-bottom:60px;">'
    if guias:
        h += ('<div class="section-head"><div><span class="sh-eyebrow">Guías del psicólogo</span><h2>Guías completas para ponerte en marcha</h2></div>'
              '<a class="az-mi-mas" href="/guias/">Ver las 90+ guías</a></div><div class="az-mi-guias">'
              + ''.join(f'<a href="{h_}" style="background-image:url(\'{f}\')"><span>Programa guiado</span><b>{tt}</b></a>' for h_, f, tt in guias) + '</div>')
    if ejs:
        h += ('<div class="section-head" style="margin-top:40px"><div><span class="sh-eyebrow">Con voz y temporizador</span><h2>Ejercicios guiados de 2 a 10 minutos</h2></div>'
              '<a class="az-mi-mas" href="/ejercicios/">Ver los 13 ejercicios</a></div><div class="az-mi-ejs">'
              + ''.join(f'<a href="{hr}" style="background:{g}"><i>{em}</i><b>{tt}</b><span>{d}</span></a>' for g, hr, em, tt, d in ejs) + '</div>')
    h += '</section>\n'
    return s.replace('<section id="featuredSection"', h + '      <section id="featuredSection"', 1)


def estructurar_guia(s):
    m = re.search(r'<section class="bloque az-guia"[^>]*>.*?</section>', s, re.S)
    if not m or 'data-az="guia-v2"' in m.group(0): return s
    sec = m.group(0)
    sec = re.sub(r'<details class="az-guia-leer"><summary>[^<]*</summary>', '', sec).replace('</details></section>', '</section>') if 'az-guia-leer' in sec else sec
    ini = re.match(r'(<section[^>]*>)((?:<style>.*?</style>)?)(<h2>.*?</h2>)(.*)(</section>)$', sec, re.S)
    if not ini: return s
    abre, estilo, h2, cuerpo, cierra = ini.groups()
    scripts = ''.join(re.findall(r'<script[^>]*>.*?</script>', cuerpo, re.S))
    cuerpo = re.sub(r'<script[^>]*>.*?</script>', '', cuerpo, flags=re.S)
    trozos = re.split(r'(?=<h3>)', cuerpo)
    pre, caps = trozos[0], trozos[1:]
    fig = re.search(r'<figure>.*?</figure>', pre, re.S)
    txt = re.sub(r'<figure>.*?</figure>', '', pre, flags=re.S)
    intro = (f'<div class="az-iintro"><div class="az-iintro-t">{txt}</div>' + (fig.group(0) if fig else '') + '</div>') if fig else txt
    tarjetas, resto = [], []
    for k, c in enumerate(caps):
        t = re.sub(r'<[^>]+>', '', re.match(r'<h3>(.*?)</h3>', c, re.S).group(1)).strip().lower()
        if t.startswith('preguntas frecuentes'): resto.append(f'<div class="az-ifaq">{c}</div>')
        elif t.startswith('para saber m'): resto.append(f'<div class="az-ifuentes">{c}</div>')
        else: tarjetas.append(c)
    grid = '<div class="az-ig">' + ''.join(f'<article class="az-ic"><span class="n">{i:02d}</span>{c}</article>' for i, c in enumerate(tarjetas, 1)) + '</div>' if tarjetas else ''
    nuevo = abre.replace('<section ', '<section data-az="guia-v2" ', 1) + estilo + h2 + intro + grid + ''.join(resto) + scripts + cierra
    return s[:m.start()] + nuevo + s[m.end():]


def guardar(ruta, nuevo, viejo):
    if nuevo == viejo: return False
    rel = os.path.relpath(ruta, WEB)
    c = os.path.join(base, 'mind.aurzane.com', 'eliminar', 'mind-mejoras-' + hoy, os.path.dirname(rel)); os.makedirs(c, exist_ok=True)
    shutil.copy2(ruta, c); open(ruta, 'w', encoding='utf-8').write(nuevo); return True


voz = os.path.join(WEB, 'ejercicios', 'audio', 'voz.js')
v = hashlib.sha1(open(voz, 'rb').read()).hexdigest()[:8] if os.path.exists(voz) else ''
cambios = 0
paginas = [os.path.join(WEB, 'index.html')] + glob.glob(os.path.join(WEB, 'test-de-*', 'index.html')) + \
          glob.glob(os.path.join(WEB, 'ejercicios', 'index.html')) + glob.glob(os.path.join(WEB, 'ejercicios', '*', 'index.html'))
for ruta in paginas:
    if '/audio/' in ruta: continue
    s0 = s = open(ruta, encoding='utf-8').read()
    # 1. estilo (se reemplaza entero en cada pasada, así los cambios de este archivo llegan)
    s = re.sub(r'<style data-az="mind-mejoras">.*?</style>\n?', '', s, flags=re.S)
    s = s.replace('</head>', CSS + '\n</head>', 1); n['estilo'] += 1
    if ruta.endswith('public_html/index.html'): s = inicio_extra(s)
    # banda con foto para «Comenzar gratis» (portada)
    if ruta.endswith('public_html/index.html') and 'class="az-cta-foto"' not in s:
        s = s.replace('<div style="text-align:center;margin-top:22px;"><a class="plan-cta principal"',
                      '<div class="az-cta-foto" style="text-align:center;margin-top:22px;"><b>Tu informe vocacional, gratis y en línea</b><a class="plan-cta principal"', 1)
        s = s.replace('<p class="planes-nota">Todo el proceso es gratuito. <a href="https://ovp.aurzane.com/">Ver el detalle en ovp.aurzane.com →</a></p>',
                      '<p class="planes-nota">Todo el proceso es gratuito. <a href="https://ovp.aurzane.com/">Ver el detalle en ovp.aurzane.com →</a> <small style="opacity:.7">Foto: Unseen Studio / Unsplash</small></p>', 1)
    # 2. guía del final: visible y ordenada en tarjetas (28/12/2026, Adrian: «hay casi cero información»; plegada no se veía)
    s = estructurar_guia(s)
    if '/ejercicios/' in ruta: s = s.replace('Este test forma parte de las herramientas gratuitas de AURZANE.', 'Este ejercicio forma parte de las herramientas gratuitas de AURZANE.')
    if '/test-de-' in ruta or '/ejercicios/' in ruta: s = unir_faq(s)
    # 3. ejercicios: concordancia y voz grabada
    if '/ejercicios/' in ruta and 'GUIA' in s:
        s2 = re.sub(r'deja (la|las|el|los) ([a-záéíóúñ]+) relajados', concord, s)
        if s2 != s: n['erratas'] += 1; s = s2
        s = re.sub(r'<script data-az="voz"[^>]*></script>\n?', '', s)
        if v:
            i = s.find('var G=GUIA'); j = s.rfind('<script', 0, i)
            if j > 0:
                s = s[:j] + f'<script data-az="voz" src="https://mind.aurzane.com/ejercicios/audio/voz.js?v={v}"></script>\n' + s[j:]
                n['voz'] += 1
    if guardar(ruta, s, s0): cambios += 1
print('mind_mejoras:', n, '· archivos cambiados:', cambios, '· voz', v or 'sin voz.js todavía')
