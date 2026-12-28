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
.sh-eyebrow,.eyebrow{text-transform:none!important;letter-spacing:.01em!important;font-size:.9rem!important}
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
    # banda con foto para «Comenzar gratis» (portada)
    if ruta.endswith('public_html/index.html') and 'class="az-cta-foto"' not in s:
        s = s.replace('<div style="text-align:center;margin-top:22px;"><a class="plan-cta principal"',
                      '<div class="az-cta-foto" style="text-align:center;margin-top:22px;"><b>Tu informe vocacional, gratis y en línea</b><a class="plan-cta principal"', 1)
        s = s.replace('<p class="planes-nota">Todo el proceso es gratuito. <a href="https://ovp.aurzane.com/">Ver el detalle en ovp.aurzane.com →</a></p>',
                      '<p class="planes-nota">Todo el proceso es gratuito. <a href="https://ovp.aurzane.com/">Ver el detalle en ovp.aurzane.com →</a> <small style="opacity:.7">Foto: Unseen Studio / Unsplash</small></p>', 1)
    # 2. guía larga plegada (tests y ejercicios)
    m = re.search(r'(<section class="bloque az-guia"[^>]*id="guia"[^>]*>(?:<style>.*?</style>)?<h2>.*?</h2>)(<p>.*?</p>)(.*?)(</section>)', s, re.S)
    if m and 'az-guia-leer' not in m.group(3):
        s = s[:m.start()] + m.group(1) + m.group(2) + '<details class="az-guia-leer"><summary>Leer la guía completa</summary>' + m.group(3) + '</details>' + m.group(4) + s[m.end():]
        n['guia'] += 1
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
