"""Versión web de las guías de autor (30/11/2026): mind.aurzane.com/guias/<slug>/ y la portada mind.aurzane.com/guias/.
Mismo texto maestro que el PDF (guias-autor/textos/*.json), con la franja «Revisado por Adrian Sánchez Samaniego, psicólogo
clínico», fotos reales citadas, recuadro de ayuda por países, fuentes, botón de descarga del PDF y enlace al test.
Uso: python3 guias-autor/web.py  → guias-autor/web/ (se sube a mind.aurzane.com/public_html/guias/)"""
import html, json, os, re, sys, datetime
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import generar as G

SAL = os.path.join(AQUI, 'web'); BASE = 'https://mind.aurzane.com/guias/'
ADS = 'ca-pub-8763758728010451'
TEST = {'ansiedad': ('mind', 'test-de-ansiedad', 'Test de ansiedad (GAD-7)'), 'depresion': ('mind', 'test-de-depresion', 'Test de depresión (PHQ-9)'),
        'estres': ('mind', 'test-de-estres', 'Test de estrés (DASS-21)'), 'autoestima': ('mind', 'test-de-autoestima', 'Test de autoestima (Rosenberg)'),
        'burnout': ('mind', 'test-de-burnout', 'Test de burnout'), 'sueno': ('live', 'test-de-sueno', 'Test de sueño'),
        'personalidad': ('mind', 'test-de-personalidad', 'Test de personalidad (Cinco Grandes)'), 'soledad': ('mind', 'test-de-soledad', 'Test de soledad'),
        'resiliencia': ('mind', 'test-de-resiliencia', 'Test de resiliencia (BRS)'), 'autocompasion': ('mind', 'test-de-autocompasion', 'Test de autocompasión'),
        'autoeficacia': ('mind', 'test-de-autoeficacia', 'Test de autoeficacia'), 'habitos': ('live', 'test-de-habitos', 'Test de hábitos saludables'),
        'tdah': ('mind', 'test-de-tdah', 'Test de TDAH en adultos (ASRS)')}
MESES = G.MESES
try: ZEN = json.load(open(os.path.join(os.path.dirname(AQUI), 'zenodo', 'publicados.json'), encoding='utf-8'))   # 28/12/2026: DOI de Zenodo
except Exception: ZEN = {}
e = lambda s: html.escape(str(s or ''), quote=True)



def legible(hx, minimo=4.6):
    """Acento oscurecido lo justo para que el texto de ese color sobre blanco (y el blanco sobre él) se lea: contraste 4,5:1 (13/12/2026)."""
    def lum(c):
        f = lambda v: v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4
        return .2126 * f(c[0] / 255) + .7152 * f(c[1] / 255) + .0722 * f(c[2] / 255)
    c = [int(hx.lstrip('#')[k:k + 2], 16) for k in (0, 2, 4)]
    for _ in range(40):
        if 1.05 / (lum(c) + .05) >= minimo: break
        c = [max(0, int(v * .95)) for v in c]
    return '#%02X%02X%02X' % tuple(c)

def test_de(g):
    if g['slug'].startswith('satisfaccion'): return ('mind', 'test-de-satisfaccion-con-la-vida', 'Test de satisfacción con la vida')
    if g['slug'].startswith('bienestar'): return ('live', 'test-de-bienestar', 'Test de bienestar (WHO-5)')
    if g['slug'].startswith('ejercicios'): return ('mind', 'ejercicios', 'Ejercicios guiados')
    return TEST.get(g['tema'], ('mind', '', 'Tests de MIND'))


CSS = '''
.gw{--ac:%(acento)s;--ti:%(tinta)s;--cl:%(claro)s;--pz:%(pizarra)s;--pt:%(portada)s;--luz:%(luz)s}
.gw-hero{position:relative;min-height:min(78vh,640px);display:flex;align-items:flex-end;color:#fff;background:var(--pt) center/cover no-repeat;margin:0}
.gw-hero::before{content:"";position:absolute;inset:0;background:linear-gradient(180deg,color-mix(in srgb,var(--pt) 45%%,transparent) 0%%,transparent 30%%,color-mix(in srgb,var(--pt) 70%%,transparent) 62%%,var(--pt) 100%%)}
.gw-hero .in{position:relative;max-width:820px;margin:0 auto;padding:120px 20px 48px;width:100%%}
.gw-hero .tipo{display:inline-block;background:var(--luz);color:var(--pt);font:700 .78rem/1 Manrope,sans-serif;padding:7px 12px;border-radius:3px;margin-bottom:18px}
.gw-hero h1{font-family:"Newsreader",Georgia,serif;font-weight:500;font-size:clamp(2.2rem,6vw,3.8rem);line-height:1.04;margin:0 0 14px;letter-spacing:-.015em;color:#fff}
.gw-hero .sub{font-family:"Newsreader",Georgia,serif;font-style:italic;font-size:1.2rem;line-height:1.5;max-width:640px;color:#EEF1F4;margin:0}
.gw-hero .credito{position:absolute;right:12px;bottom:8px;font-size:.7rem;color:rgba(255,255,255,.65)}
.gw-franja{background:var(--cl);border-bottom:1px solid color-mix(in srgb,var(--ac) 25%%,transparent)}
.gw-franja .in{max-width:820px;margin:0 auto;padding:14px 20px;display:flex;gap:14px;align-items:center;font:500 .9rem/1.45 Manrope,sans-serif;color:var(--ti)}
.gw-franja .ini{flex:none;width:38px;height:38px;border-radius:50%%;background:var(--ac);color:#fff;display:grid;place-items:center;font:600 .95rem Newsreader,serif}
.gw-franja b{font-weight:700}
.gw-franja small{display:block;color:var(--pz);font-size:.8rem}
.gw-cuerpo{max-width:740px;margin:0 auto;padding:34px 20px 20px;font-family:"Newsreader",Georgia,serif;font-size:1.13rem;line-height:1.68;color:var(--ti)}
.gw-cuerpo p,.gw-cuerpo li{text-align:justify;hyphens:auto}
.gw-acciones{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 28px}
.gw-btn{display:inline-flex;align-items:center;gap:8px;font:700 .9rem Manrope,sans-serif;padding:11px 16px;border-radius:8px;text-decoration:none;border:1.5px solid var(--ac);color:var(--ac)}
.gw-btn.lleno{background:var(--ac);color:#fff}
.gw-indice{background:var(--cl);border-radius:12px;padding:18px 22px;margin:0 0 34px;font-family:Manrope,sans-serif}
.gw-indice b{display:block;font-size:.8rem;color:var(--pz);margin-bottom:8px}
.gw-indice ol{margin:0;padding-left:1.3em;columns:2;column-gap:26px;font-size:.95rem;line-height:1.7}
.gw-indice a{color:var(--ti);text-decoration:none}
.gw-intro p{color:var(--pz);font-size:1.2rem}
.gw-intro p:first-child::first-letter{float:left;font-size:3.6rem;line-height:.85;padding:6px 8px 0 0;color:var(--ac)}
.gw-cap{margin-top:48px;scroll-margin-top:80px}
.gw-cap .num{font-family:Newsreader,serif;font-size:3.2rem;line-height:1;color:var(--ac)}
.gw-cap h2{font-family:Newsreader,serif;font-weight:500;font-size:clamp(1.6rem,3.6vw,2.15rem);line-height:1.12;margin:4px 0 10px;color:var(--ti)}
.gw-cap .entrada{border-left:3px solid var(--ac);padding-left:14px;color:var(--pz);font-size:1.15rem}
.gw-cap h4{font:800 1rem/1.35 Manrope,sans-serif;color:var(--ac);margin:30px 0 8px}
.gw-cap li{margin-bottom:6px}
.gw-cap li::marker{color:var(--ac)}
.gw-cap blockquote{margin:22px 0;border:1px solid color-mix(in srgb,var(--ac) 22%%,transparent);border-left:4px solid var(--ac);border-radius:10px;padding:16px 20px;background:color-mix(in srgb,var(--cl) 55%%,transparent);font-style:italic}
.gw-nota{background:var(--cl);border-radius:12px;padding:16px 20px;margin:20px 0}
.gw-nota h4{font-family:Newsreader,serif!important;font-weight:500!important;font-size:1.25rem!important;color:var(--ac)!important;margin:0 0 4px!important}
.gw-pausa{margin:54px -20px;background:var(--cl)}
.gw-pausa .foto{height:min(56vh,440px);background:center/cover no-repeat;position:relative}
.gw-pausa .foto span{position:absolute;right:10px;bottom:6px;font:.68rem Manrope,sans-serif;color:rgba(255,255,255,.8)}
.gw-pausa .txt{display:grid;grid-template-columns:1.4fr 1fr;gap:28px;padding:28px 28px 32px}
.gw-pausa .txt.solo{grid-template-columns:1fr}
.gw-pausa .frase{font-family:Newsreader,serif;font-size:1.6rem;line-height:1.25;margin:0;text-align:left!important}
.gw-pausa .frase small{display:block;font:.82rem Manrope,sans-serif;color:var(--pz);margin-top:10px}
.gw-pausa .dato{border-top:3px solid var(--ac);padding-top:10px;font-family:Manrope,sans-serif}
.gw-pausa .cifra{font-family:Newsreader,serif;font-size:2.8rem;line-height:1;color:var(--ac)}
.gw-pausa .dato p{font-size:.92rem;margin:6px 0;text-align:left!important}
.gw-pausa .dato small{font-size:.75rem;color:var(--pz)}
.gw-ayuda{background:var(--ti);color:#fff;border-radius:14px;padding:22px 24px;margin:28px 0;font-family:Manrope,sans-serif}
.gw-ayuda h3{font-family:Newsreader,serif;font-weight:500;font-size:1.5rem;margin:0 0 6px;color:#fff}
.gw-ayuda p{font-size:.92rem;text-align:left!important;color:#E9ECF2}
.gw-ayuda table{width:100%%;border-collapse:collapse;font-size:.86rem}
.gw-ayuda td{padding:7px 6px;border-top:1px solid rgba(255,255,255,.14);vertical-align:top}
.gw-ayuda td:first-child{font-weight:700;width:30%%}
.gw-ayuda td b{font-family:Newsreader,serif;font-weight:500;font-size:1.2rem;color:var(--luz)}
.gw-llevar{list-style:none;padding:0}
.gw-llevar li{padding:10px 0 10px 30px;border-bottom:1px solid color-mix(in srgb,var(--ac) 18%%,transparent);position:relative}
.gw-llevar li::before{content:"✓";position:absolute;left:4px;color:var(--ac);font-weight:800;font-family:Manrope,sans-serif}
.gw-fuentes{font:.86rem/1.55 Manrope,sans-serif;color:var(--pz)}
.gw-fuentes li{text-align:left!important}
.gw-der{font:.8rem/1.5 Manrope,sans-serif;color:var(--pz);border-top:1px solid color-mix(in srgb,var(--ac) 18%%,transparent);margin-top:34px;padding-top:14px}
.gw-rel{max-width:1040px;margin:30px auto 50px;padding:0 20px}
.gw-rel h2,.gw-idx h2{font-family:Newsreader,serif;font-weight:500;font-size:1.8rem;margin:0 0 14px}
.gw-tarjetas{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:16px}
.gw-tarjeta{display:block;border-radius:14px;overflow:hidden;text-decoration:none;color:#fff;position:relative;min-height:230px;background:#223 center/cover}
.gw-tarjeta::before{content:"";position:absolute;inset:0;background:linear-gradient(180deg,transparent 30%%,rgba(10,16,24,.88))}
.gw-tarjeta div{position:absolute;left:16px;right:16px;bottom:14px}
.gw-tarjeta small{display:block;font:700 .72rem Manrope,sans-serif;opacity:.9;margin-bottom:4px}
.gw-tarjeta b{font:500 1.22rem/1.2 Newsreader,serif}
.gw-idx{max-width:1040px;margin:0 auto;padding:10px 20px 50px}
.gw-idx h3{font:800 1.05rem Manrope,sans-serif;margin:34px 0 12px}
@media (max-width:640px){.gw-indice ol{columns:1}.gw-pausa .txt{grid-template-columns:1fr}.gw-cuerpo{font-size:1.06rem}}
[data-tema="oscuro"] .gw{--ti:#E8EAF0;--cl:#1C2230;--pz:#B6BDCC}
/* 20/12/2026: en oscuro el texto se aclaraba pero el fondo de la página seguía blanco (texto blanco sobre blanco) */
body{margin:0;background:#FBFAF7}
[data-tema="oscuro"] body,[data-tema="oscuro"] .gw{background:#11161F;color:#E8EAF0}
.gw-franja small a{color:inherit;text-decoration:none;font-weight:700}
.gw-franja small a:hover{text-decoration:underline}
.gw-cuerpo a:not([class]){color:var(--ac)}
/* cada capítulo abre con una banda de color (antes eran bloques de texto planos) */
.gw-cap h2{background:var(--cl);border-left:5px solid var(--ac);border-radius:0 12px 12px 0;padding:12px 18px}
.gw-cap li::marker{color:var(--ac);font-weight:700}
.gw-cuerpo .gw-indice a{color:var(--ti)}
[data-tema="oscuro"] .gw-cuerpo strong,[data-tema="oscuro"] .gw-cap .num,[data-tema="oscuro"] .gw-btn:not(.lleno){color:color-mix(in srgb,var(--ac) 45%%,#fff)}
[data-tema="oscuro"] .gw-cuerpo a:not([class]){color:#9FC3FF}
[data-tema="oscuro"] .gw-ayuda{background:#0E131C}
/* 28/12/2026 (Adrian: «todo el diseño de MIND mejor»): índice más ancho, temas con color y guías con columnas laterales en pantallas anchas */
.gw-idx{max-width:1320px!important}
.gw-tarjetas{grid-template-columns:repeat(auto-fill,minmax(210px,1fr))}
.gw-tarjeta{transition:transform .2s ease,box-shadow .2s ease}
.gw-tarjeta:hover{transform:translateY(-3px);box-shadow:0 14px 30px -16px rgba(10,16,24,.6)}
.gw-temas{display:flex;flex-wrap:wrap;gap:8px;margin:26px 0 8px;font-family:Manrope,sans-serif}
.gw-temas a{display:inline-flex;align-items:center;gap:6px;min-height:40px;padding:6px 14px;border-radius:999px;text-decoration:none;font:700 .86rem Manrope,sans-serif;color:var(--t2);background:color-mix(in srgb,var(--t) 30%%,#fff);border:1px solid color-mix(in srgb,var(--t) 70%%,transparent)}
.gw-temas a span{font-weight:500;opacity:.75}
.gw-temas-menu{margin:26px 0 6px;border:1px solid color-mix(in srgb,var(--ac) 28%%,transparent);border-radius:14px;background:#fff;font-family:Manrope,sans-serif}
.gw-temas-menu>summary{list-style:none;cursor:pointer;display:flex;align-items:center;gap:12px;min-height:52px;padding:10px 18px;font:500 1.15rem Newsreader,serif;color:var(--ti)}
.gw-temas-menu>summary::-webkit-details-marker{display:none}
.gw-temas-menu>summary small{font:600 .8rem Manrope,sans-serif;color:var(--pz)}
.gw-temas-menu>summary::after{content:"";margin-left:auto;width:9px;height:9px;border-right:2px solid var(--ac);border-bottom:2px solid var(--ac);transform:rotate(45deg);transition:transform .2s}
.gw-temas-menu[open]>summary::after{transform:rotate(-135deg)}
.gw-temas-lista{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:2px 18px;padding:6px 18px 16px;border-top:1px solid color-mix(in srgb,var(--ac) 15%%,transparent)}
.gw-temas-lista a{display:flex;align-items:center;gap:10px;min-height:40px;padding:4px 6px;border-radius:8px;text-decoration:none;color:var(--ti);font:600 .9rem Manrope,sans-serif}
.gw-temas-lista a:hover{background:var(--cl)}
.gw-temas-lista i{flex:none;width:9px;height:9px;border-radius:50%%;background:var(--t2)}
.gw-temas-lista span{margin-left:auto;font-weight:500;color:var(--pz);font-size:.82rem}
[data-tema="oscuro"] .gw-temas-menu{background:#161C27}
.gw-tema{margin-top:38px;scroll-margin-top:80px}
.gw-tema-cab{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:8px 16px;margin:0 0 14px;padding:12px 18px;border-radius:0 14px 14px 0;border-left:5px solid var(--t2);background:color-mix(in srgb,var(--t) 22%%,#fff)}
.gw-tema-cab h3{margin:0!important;font:500 1.5rem/1.2 Newsreader,serif!important;color:var(--t2)}
.gw-tema-cab small{display:block;font:500 .85rem Manrope,sans-serif;color:var(--pz);margin-top:2px}
.gw-tema-cab a{font:700 .86rem Manrope,sans-serif;color:var(--t2);text-decoration:none}
.gw-tema-cab a:hover{text-decoration:underline}
.gw-destacadas{margin:30px 0 6px}
.gw-destacadas h2{margin-bottom:4px!important}
.gw-destacadas>p{font:500 .95rem/1.5 Manrope,sans-serif;color:var(--pz);margin:0 0 14px}
.gw-destacadas .gw-tarjetas{grid-template-columns:repeat(auto-fill,minmax(290px,1fr))}
.gw-destacadas .gw-tarjeta{min-height:300px}
.gw-destacadas .gw-tarjeta b{font-size:1.45rem}
.gw-destacadas .gw-tarjeta i{display:inline-block;margin-top:8px;font:700 .7rem Manrope,sans-serif;font-style:normal;background:rgba(255,255,255,.18);border:1px solid rgba(255,255,255,.35);padding:4px 9px;border-radius:999px}
[data-tema="oscuro"] .gw-temas a{background:color-mix(in srgb,var(--t) 14%%,#11161F);color:var(--t)}
[data-tema="oscuro"] .gw-tema-cab{background:color-mix(in srgb,var(--t) 10%%,#11161F)}
[data-tema="oscuro"] .gw-tema-cab h3,[data-tema="oscuro"] .gw-tema-cab a{color:var(--t)}
.gw-marco{display:block}
.gw-lado{display:none}
@media (min-width:1240px){
 .gw-marco{display:grid;grid-template-columns:250px minmax(0,740px) 250px;gap:44px;justify-content:center;max-width:1380px;margin:0 auto;padding:0 20px}
 .gw-marco>.gw-cuerpo{margin:0;max-width:none}
 .gw-lado{display:block;padding-top:34px}
 .gw-lado>div{position:sticky;top:84px;font-family:Manrope,sans-serif}
 .gw-lado .gw-indice{margin:0;columns:1}
 .gw-lado .gw-indice ol{columns:1;font-size:.88rem;line-height:1.55}
 .gw-lado .gw-indice li{margin-bottom:6px}
 .gw-marco>.gw-cuerpo>.gw-indice{display:none}
 .gw-caja{border-radius:14px;padding:18px;background:var(--cl);border-top:5px solid var(--ac);margin-bottom:14px}
 .gw-caja b{display:block;font:500 1.15rem/1.25 Newsreader,serif;color:var(--ti);margin-bottom:6px}
 .gw-caja p{font-size:.86rem;line-height:1.5;color:var(--pz);margin:0 0 12px}
 .gw-caja .gw-btn{width:100%%;justify-content:center;box-sizing:border-box;margin-top:6px;min-height:40px}
 .gw-mini{display:grid;gap:8px}
 .gw-mini a{display:flex;gap:10px;align-items:center;text-decoration:none;color:var(--ti);font:600 .86rem/1.3 Manrope,sans-serif;padding:6px;border-radius:10px}
 .gw-mini a:hover{background:var(--cl)}
 .gw-mini span{flex:none;width:30px;height:30px;border-radius:50%%;display:grid;place-items:center;background:var(--ac);color:#fff;font:800 .8rem Manrope,sans-serif}
 .gw-pausa{margin:54px 0}
}
@media (max-width:640px){.gw-cuerpo p,.gw-cuerpo li{text-align:left!important;hyphens:manual}}
'''


def cabeza(titulo, desc, url, foto, extra=''):
    return f'''<!DOCTYPE html>
<html lang="es"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<script src="https://aurzane.com/aurzane-paleta.js"></script>
<title>{e(titulo)} | AURZANE MIND</title>
<meta name="description" content="{e(desc)}"><link rel="canonical" href="{url}">
<meta property="og:title" content="{e(titulo)}"><meta property="og:description" content="{e(desc)}"><meta property="og:type" content="article">
<meta property="og:url" content="{url}"><meta property="og:image" content="{e(foto)}"><meta property="og:locale" content="es_ES"><meta name="twitter:card" content="summary_large_image">
<meta name="google-adsense-account" content="{ADS}"><script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADS}" crossorigin="anonymous"></script>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400..600;1,6..72,400..500&family=Manrope:wght@500;700;800&display=swap" rel="stylesheet">
<script>(function(){{ try {{ if (localStorage.getItem('aurzane-tema') === 'oscuro') document.documentElement.setAttribute('data-tema','oscuro'); }} catch(e){{}} }})();</script>
{extra}</head><body>
<header class="topbar" data-nosnippet><div class="wrap"><a class="brand" href="https://mind.aurzane.com/">AUR<span class="z">Z</span>ANE<small>/ MIND</small></a>
<nav aria-label="MIND"><a href="/guias/">Guías</a><a href="/test-de-ansiedad/">Ansiedad</a><a href="/test-de-depresion/">Depresión</a><a href="/test-de-estres/">Estrés</a><a href="/test-de-autoestima/">Autoestima</a><a href="/ejercicios/">Ejercicios</a><a class="cuenta" href="https://aurzane.com/mi-aurzane.html">👤 Mi AURZANE</a></nav></div></header>
'''


PIE = '''<footer><div class="wrap"><span>© 2026 Adrian Sánchez Samaniego y AURZANE · Todos los derechos reservados</span><span><a href="https://mind.aurzane.com/guias/">Guías</a><a href="https://mind.aurzane.com/">MIND</a><a href="https://aurzane.com/privacidad.html">Privacidad</a></span></div></footer>
</body></html>'''


def fecha_larga(iso):
    return iso[:4]   # 14/12/2026 (Adrian): solo el año


def pagina(g, todas):
    g, est = G.completar(g)
    a = g['autor']; po = g.get('portada') or {}; foto = po.get('foto') or ''
    velo, luz, medio = G.colores_foto(foto)
    url = BASE + g['slug'] + '/'; fecha = g.get('fecha') or '2026-11-30'
    mundo, test, nombre_test = test_de(g)
    url_test = f'https://{mundo}.aurzane.com/{test}/' if test else 'https://mind.aurzane.com/'
    caps = g['capitulos']; pausas = {p.get('tras'): p for p in g.get('pausas') or []}
    desc = (g.get('subtitulo') or '')[:158]
    ld = {'@context': 'https://schema.org', '@type': 'Article', 'headline': g['titulo'], 'description': desc, 'image': foto, 'inLanguage': 'es',
          'datePublished': fecha, 'dateModified': fecha, 'mainEntityOfPage': url,
          'author': {'@type': 'Person', 'name': a['nombre'], 'jobTitle': a.get('rol', '')},
          'reviewedBy': {'@type': 'Person', 'name': a['nombre'], 'jobTitle': a.get('rol', '')},
          'publisher': {'@type': 'Organization', 'name': 'AURZANE', 'url': 'https://aurzane.com/'}}
    # 21/12/2026: si ya hay versión en inglés (guias-autor/textos_en/), se enlaza con hreflang
    # 23/12/2026: las guías temáticas tienen versión inglesa con otro slug (campo «par»)
    slug_en = g.get('par') or g['slug']
    en = os.path.exists(os.path.join(AQUI, 'textos_en', slug_en + '.json'))
    alt = (f'<link rel="alternate" hreflang="es" href="{url}"><link rel="alternate" hreflang="en" href="https://mind.aurzane.com/en/guides/{slug_en}/">'
           f'<link rel="alternate" hreflang="x-default" href="{url}">') if en else ''
    h = [cabeza(g['titulo'], desc, url, foto, alt + f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'),
         f'<main class="gw"><style>{CSS % {"acento": legible(est["acento"]), "tinta": est["tinta"], "claro": est["claro"], "pizarra": est["pizarra"], "portada": velo, "luz": luz}}</style>',
         f'<section class="gw-hero" style="background-image:url(\'{e(foto)}\')"><div class="in"><span class="tipo">{e(g.get("tipo", "Guía práctica"))}'
         + (f' · {e(g["nivel"])}' if not g.get('compacta') and g.get('nivel') else '') + f'</span><h1>{e(g["titulo"])}</h1><p class="sub">{e(g.get("subtitulo"))}</p></div>'
         + (f'<span class="credito">Foto: {e(po.get("credito"))}</span>' if po.get('credito') else '') + '</section>',
         f'<div class="gw-franja"><div class="in"><span class="ini">AS</span><span><b>Revisado por {e(a["nombre"])}, {e(a.get("rol", "").lower())}</b>'
         f'<small>Edición {str(fecha)[:4]} · <a href="https://aurzane.com/politica-editorial.html">Cómo revisamos el contenido</a></small></span></div></div>',
         '<div class="gw-marco"><aside class="gw-lado" aria-label="Contenido de la guía"><div><nav class="gw-indice"><b>En esta guía</b><ol><li><a href="#introduccion">Antes de empezar</a></li>'
         + ''.join(f'<li><a href="#c{i}">{e(c["titulo"])}</a></li>' for i, c in enumerate(caps, 1))
         + ('<li><a href="#llevar">Para llevarte</a></li>' if g.get('conclusion') else '') + '<li><a href="#fuentes">Fuentes</a></li></ol></nav></div></aside>',
         '<article class="gw-cuerpo">',
         f'<div class="gw-acciones"><a class="gw-btn lleno" href="/guias/pdf/{g["slug"]}.pdf" download>Descargar en PDF</a>'
         f'<a class="gw-btn" href="{url_test}">{"Ver los ejercicios" if g.get("compacta") else "Hacer el test"}</a></div>',
         '<nav class="gw-indice" aria-label="Contenido"><b>En esta guía</b><ol><li><a href="#introduccion">Antes de empezar</a></li>'
         + ''.join(f'<li><a href="#c{i}">{e(c["titulo"])}</a></li>' for i, c in enumerate(caps, 1))
         + ('<li><a href="#llevar">Para llevarte</a></li>' if g.get('conclusion') else '') + '<li><a href="#fuentes">Fuentes</a></li></ol></nav>',
         '<section class="gw-intro" id="introduccion">' + ''.join(f'<p>{e(p)}</p>' for p in g.get('introduccion') or []) + '</section>']
    for i, c in enumerate(caps, 1):
        cuerpo = re.sub(r'<h[1-6][^>]*>\s*</h[1-6]>', '', c['html'])
        if c.get('uso'): cuerpo += f'<div class="gw-nota"><h4>Cuándo usarlo</h4><p>{e(c["uso"])}</p></div>'
        if c.get('consejo'): cuerpo += f'<div class="gw-nota"><h4>Un consejo</h4><p>{e(c["consejo"])}</p></div>'
        ayuda = ''
        if c['titulo'].startswith('Cuándo pedir ayuda') or (g.get('ayuda') and i == len(caps)):
            ayuda = ('<div class="gw-ayuda"><h3>Si lo necesitas ahora</h3><p>Si tienes pensamientos de hacerte daño o estás en peligro, llama ya. Estas líneas son gratuitas y confidenciales.</p><table>'
                     + ''.join(f'<tr><td>{p}</td><td><b>{n}</b></td><td>{d}</td></tr>' for p, n, d in G.PAISES)
                     + '</table><p>En cualquier otro país, llama al número de emergencias local: <b>112</b> en Europa y <b>911</b> en gran parte de América.</p></div>')
        h.append(f'<section class="gw-cap" id="c{i}"><div class="num">{i:02d}</div><h2>{e(c["titulo"])}</h2>'
                 + (f'<p class="entrada">{e(c["entrada"])}</p>' if c.get('entrada') else '') + cuerpo + ayuda + '</section>')
        p = pausas.get(i)
        if p and p.get('foto'):
            d = p.get('dato')
            h.append(f'<figure class="gw-pausa"><div class="foto" style="background-image:url(\'{e(p["foto"])}\')"><span>Foto: {e(p.get("credito"))}</span></div>'
                     f'<div class="txt{"" if d else " solo"}"><p class="frase">{e(p.get("frase"))}<small>{e(p.get("autor_frase"))}</small></p>'
                     + (f'<div class="dato"><div class="cifra">{e(d["cifra"])}</div><p>{e(d["texto"])}</p><small>Fuente: {e(d.get("fuente"))}</small></div>' if d else '')
                     + '</div></figure>')
    if g.get('conclusion'):
        h.append('<section class="gw-cap" id="llevar"><h2>Para llevarte</h2><ul class="gw-llevar">' + ''.join(f'<li>{e(x)}</li>' for x in g['conclusion']) + '</ul></section>')
    fuentes = g.get('fuentes') or G.FUENTES.get(g.get('tema'), []) + G.FUENTES.get('_comun', [])
    _n = a['nombre'].split()
    doi = (ZEN.get(g['slug']) or {}).get('doi')   # 28/12/2026 (Adrian): el DOI va al final, en «Cómo citarla»
    cita = f'{" ".join(_n[1:])}, {_n[0][0]}. ({fecha[:4]}). {g["titulo"]}. AURZANE. ' + (f'https://doi.org/{doi}' if doi else url)
    derechos = ('Publicada con licencia <a href="https://creativecommons.org/licenses/by-nc-nd/4.0/deed.es" rel="license">CC BY-NC-ND 4.0</a>. ' if doi
                else 'Todos los derechos reservados. ')
    h.append(f'<section class="gw-cap" id="fuentes"><h2>Fuentes</h2><ol class="gw-fuentes">' + ''.join(f'<li>{e(x)}</li>' for x in fuentes) + '</ol>'
             f'<p class="gw-der">Texto de {e(a["nombre"])}, {e(a.get("rol", "").lower())}. © {fecha[:4]} {e(a["nombre"])} y AURZANE. {derechos}'
             f'Esta guía es informativa y no sustituye una evaluación ni un tratamiento profesional.<br>Cómo citarla: {e(cita)}'
             + (f'<br>DOI: <a href="https://doi.org/{e(doi)}">{e(doi)}</a>' if doi else '') + '</p></section></article>')
    rel = [x for x in todas if x['tema'] == g['tema'] and x['slug'] != g['slug']][:6]
    # columna derecha (solo en pantallas anchas): hacer el test, descargar y tres guías del tema con miniatura
    caja_test = ('<div class="gw-caja"><b>' + ('Practica los ejercicios' if g.get('compacta') else e(nombre_test)) + '</b><p>'
                 + ('Ejercicios guiados con voz, de 2 a 10 minutos.' if g.get('compacta') else 'Gratis, anónimo y con tu resultado al momento.')
                 + f'</p><a class="gw-btn lleno" href="{url_test}">' + ('Ver los ejercicios' if g.get('compacta') else 'Hacer el test') + '</a>'
                 + f'<a class="gw-btn" href="/guias/pdf/{g["slug"]}.pdf" download>Descargar en PDF</a></div>')
    mini = ''.join(f'<a href="/guias/{x["slug"]}/"><span>{k}</span>{e(x["titulo"])}</a>' for k, x in enumerate(rel[:3], 1))   # sin fotos: ya salen abajo en «Otras guías»
    h.append('<aside class="gw-lado" aria-label="Relacionado"><div>' + caja_test + (f'<div class="gw-caja"><b>Del mismo tema</b><div class="gw-mini">{mini}</div></div>' if mini else '') + '</div></aside></div>')
    if rel:
        h.append('<section class="gw-rel"><h2>Otras guías del mismo tema</h2><div class="gw-tarjetas">'
                 + ''.join(f'<a class="gw-tarjeta" href="/guias/{x["slug"]}/" style="background-image:url(\'{e((x.get("portada") or {}).get("foto"))}\')"><div><small>{e(x.get("nivel"))}</small><b>{e(x["titulo"])}</b></div></a>' for x in rel)
                 + '</div></section>')
    h.append('</main>' + PIE)
    return '\n'.join(h)


GRUPOS = [('ansiedad', 'Ansiedad'), ('depresion', 'Depresión'), ('estres', 'Estrés'), ('autoestima', 'Autoestima'), ('burnout', 'Burnout'), ('sueno', 'Sueño'),
          ('tdah', 'TDAH en adultos'), ('personalidad', 'Personalidad'), ('soledad', 'Soledad'), ('bienestar', 'Bienestar y satisfacción con la vida'),
          ('resiliencia', 'Resiliencia'), ('autocompasion', 'Autocompasión'), ('autoeficacia', 'Autoeficacia'), ('habitos', 'Hábitos saludables'),
          ('relaciones', 'Relaciones y pareja'), ('emociones', 'Emociones'), ('familia', 'Familia y crianza'), ('estudio', 'Estudio y exámenes'), ('trabajo', 'Trabajo y carrera')]


def indice(todas):
    desc = 'Guías prácticas de psicología escritas por un psicólogo clínico: qué significa tu resultado en cada test, qué hacer esta semana y cuándo pedir ayuda. Gratis y en PDF.'
    # 28/12/2026: la portada del índice usa una foto que no lleva ninguna tarjeta (antes repetía la de la primera guía)
    _us = {re.sub(r'\?.*', '', (x.get('portada') or {}).get('foto') or '') for x in todas}
    try: portada, _ = G._fotos(['calma', 'meditacion', 'esperanza'], 'portada-indice-guias', _us, solo_paisaje=True)
    except Exception: portada = ''
    portada = portada or (todas[0].get('portada') or {}).get('foto') or ''
    h = [cabeza('Guías prácticas de psicología', desc, BASE, portada),
         f'<main class="gw"><style>{CSS % {"acento": "#41779E", "tinta": "#13243A", "claro": "#E3EDF5", "pizarra": "#4A6075", "portada": "#0F2533", "luz": "#DCEBF5"}}</style>',
         f'<section class="gw-hero" style="background-image:url(\'{e(portada)}\');min-height:420px"><div class="in"><span class="tipo">Colección de guías</span><h1>Guías prácticas de psicología</h1>'
         f'<p class="sub">Una guía para cada resultado de nuestros tests: qué significa, qué puedes notar, qué hacer esta semana y cuándo pedir ayuda. Escritas y revisadas por Adrian Sánchez Samaniego, psicólogo clínico.</p></div></section>',
         '<div class="gw-idx">']
    COL = [('#A9C6F5', '#2457B0'), ('#F2D06B', '#7A5B00'), ('#C9B2F7', '#6A41C4'), ('#F5A05A', '#A84B0C'), ('#E8DFC9', '#6B5E40')]
    dest = [x for x in todas if x['slug'] in ZEN]   # las guías completas van arriba y no se repiten en su tema (misma foto dos veces)
    grupos = [(t, n, [x for x in todas if x['tema'] == t and x['slug'] not in ZEN]) for t, n in GRUPOS]
    grupos = [gr for gr in grupos if gr[2]]
    h.append('<details class="gw-temas-menu"><summary><span>Elige un tema</span><small>' + str(len(grupos)) + ' temas</small></summary><nav class="gw-temas-lista" aria-label="Temas">' + ''.join(
        f'<a href="#tema-{t}" style="--t2:{COL[k % 5][1]}"><i></i>{e(n)}<span>{len(xs)}</span></a>' for k, (t, n, xs) in enumerate(grupos)) + '</nav></details>')
    # guías completas con DOI, primero y más grandes
    dest = [x for x in todas if x['slug'] in ZEN]
    if dest:
        h.append('<section class="gw-destacadas"><h2>Guías completas</h2><p>Programas de varias semanas, con ejercicios, fuentes y DOI para citarlas.</p><div class="gw-tarjetas">' + ''.join(
            f'<a class="gw-tarjeta" href="/guias/{x["slug"]}/" style="background-image:url(\'{e((x.get("portada") or {}).get("foto"))}\')"><div><small>{e(x.get("tipo") or "Guía completa")}</small><b>{e(x["titulo"])}</b><br><i>DOI</i></div></a>' for x in dest) + '</div></section>')
    for k, (tema, nombre, xs) in enumerate(grupos):
        mundo, test, nt = TEST.get(tema, ('mind', '', ''))
        enl = f'<a href="https://{mundo}.aurzane.com/{test}/">Hacer el {e(nt[0].lower() + nt[1:])} →</a>' if test and nt else ''
        h.append(f'<section class="gw-tema" id="tema-{tema}" style="--t:{COL[k % 5][0]};--t2:{COL[k % 5][1]}"><div class="gw-tema-cab"><div><h3>{e(nombre)}</h3><small>{len(xs)} guía{"s" if len(xs) != 1 else ""}</small></div>{enl}</div><div class="gw-tarjetas">' + ''.join(
            f'<a class="gw-tarjeta" href="/guias/{x["slug"]}/" style="background-image:url(\'{e((x.get("portada") or {}).get("foto"))}\')"><div><small>{e(x.get("nivel"))}</small><b>{e(x["titulo"])}</b></div></a>' for x in xs) + '</div></section>')
    # 14/12/2026: enlace a los compendios para profesionales, con una foto que no usa ninguna guía de esta página
    usadas = {re.sub(r'\?.*', '', (x.get('portada') or {}).get('foto') or '') for x in todas} | {re.sub(r'\?.*', '', portada)}
    f_tc, _ = G._fotos(['calma', 'meditacion', 'esperanza'], 'enlace-tecnicas-clinicas', usadas, solo_paisaje=True)
    h.append('<section class="gw-tema" id="tema-profesionales" style="--t:#E8DFC9;--t2:#6B5E40"><div class="gw-tema-cab"><h3>Para profesionales</h3><small>Compendios de técnicas</small></div><div class="gw-tarjetas">'
             f'<a class="gw-tarjeta" href="/tecnicas-clinicas/" style="background-image:url(\'{e(f_tc)}\')"><div><small>Compendios de técnicas</small><b>Técnicas clínicas para psicólogos</b></div></a></div></section>')
    h.append('</div></main>' + PIE)
    return '\n'.join(h)


def main():
    os.makedirs(SAL, exist_ok=True)
    todas = []
    for f in sorted(os.listdir(os.path.join(AQUI, 'textos'))):
        if not f.endswith('.json'): continue
        g = json.load(open(os.path.join(AQUI, 'textos', f), encoding='utf-8'))
        if not g.get('capitulos') or not g.get('enriquecida'): continue
        g, _ = G.completar(g); todas.append(g)
    orden = {t: k for k, (t, _) in enumerate(GRUPOS)}
    todas.sort(key=lambda x: (orden.get(x['tema'], 99), x['slug'].startswith('ejercicios'), x['slug']))
    for g in todas:
        d = os.path.join(SAL, g['slug']); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(pagina(dict(g), todas))
    open(os.path.join(SAL, 'index.html'), 'w', encoding='utf-8').write(indice(todas))
    # índice para enlazar cada guía desde su resultado en el test (lo usa ai/parches/guias_en_tests.py en el servidor)
    ETIQ = {'soledad-moderada': 'Sientes soledad', 'soledad-severa': ''}
    idx = []
    for g in todas:
        if g.get('tematica'): continue   # las guías temáticas no son de un resultado de test
        mundo, test, _ = test_de(g)
        idx.append({'slug': g['slug'], 'titulo': g['titulo'], 'nivel': g.get('nivel'), 'etiqueta': ETIQ.get(g['slug'], g.get('nivel')) if not g.get('compacta') else '',
                    'test': f'{mundo}.aurzane.com/{test}', 'foto': re.sub(r'w=\d+', 'w=600', (g.get('portada') or {}).get('foto') or ''), 'tema': g['tema']})
    json.dump(idx, open(os.path.join(SAL, 'indice.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    hoy = datetime.date.today().isoformat()
    open(os.path.join(SAL, 'sitemap.xml'), 'w', encoding='utf-8').write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + ''.join(f'<url><loc>{u}</loc><lastmod>{hoy}</lastmod></url>' for u in [BASE] + [BASE + g['slug'] + '/' for g in todas]) + '</urlset>\n')
    print('Web de guías:', len(todas), 'páginas + portada')


if __name__ == '__main__':
    main()
