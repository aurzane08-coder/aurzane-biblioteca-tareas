#!/usr/bin/env python3
"""Revisión de diseño de AURZANE: la página ENTERA, de arriba abajo, sección por sección.

Uso:
  python3 revisar_diseno.py URL [URL ...] [opciones]
  python3 revisar_diseno.py --lista traer/lista.txt --espejo traer/servidor [opciones]   # toda la web, desde la copia del servidor

Opciones:
  --salida DIR        carpeta del informe (por defecto revision-diseno)
  --temas claro,oscuro   --anchos 1280,820,390
  --espejo DIR        sirve https://*.aurzane.com/... desde la copia local del servidor (traer/servidor): sirve en el sandbox,
                      que no llega a aurzane.com. Las fotos externas se sustituyen por una imagen neutra (solo para la prueba).
  --todo-espejo       revisa TODAS las páginas .html de la copia del servidor (toda la web)
  --muestra N         con muchas páginas de la misma plantilla, revisa como mucho N, unas pocas de cada tipo
  --lista ARCHIVO     una página por línea: URL completa o «dominio/ruta.html» (formato de traer/lista.txt)
  --rutas ARCHIVO     .py con `async def rutas(page, errores)` para dar datos de prueba (sesión, Supabase…); manda sobre --espejo
  --antes "JS"        código a ejecutar tras cargar (abrir una pestaña, una página interna…)
  --esperar MS        espera tras cargar (por defecto 2500)
  --vistas "a=JS;b=JS"   en páginas con apartados internos (portal, paneles), revisa cada uno por separado:
                      p. ej. --vistas "inicio=goToPage('resumen');cuenta=goToPage('cuenta')"

Qué hace en cada página, tema y ancho:
  1. Baja hasta el final (carga lo perezoso) y captura la página entera.
  2. Mapa de secciones: recorta CADA bloque de la página y le da un veredicto (con foto, con fondo de color, con acentos o PLANA).
  3. Avisos por gravedad (bloqueante, importante, mejora): errores de JavaScript, imágenes rotas o repetidas, textos de relleno,
     anclas rotas, desbordes, contraste, secciones planas, subrayados fuera de sitio, rayas largas, botones vacíos o sin destino,
     mayúsculas sostenidas, botones pequeños, campos con letra < 16 px en móvil, imágenes sin alt y fuentes fuera de la marca.
  4. Escribe informe.html (para mirar con las capturas), informe.md e informe.json.
"""
import argparse, asyncio, json, os, re, sys, html, statistics, mimetypes, subprocess
from playwright.async_api import async_playwright
from PIL import Image, ImageDraw

AQUI = os.path.dirname(os.path.abspath(__file__))
JS = open(os.path.join(AQUI, 'analisis.js'), encoding='utf-8').read().split('*/', 1)[1].strip()
# Rendimiento: lo que hace lenta o inestable una página (vale en local y en la web real)
JS_REND = r"""async () => {
  const r = {cls: 0, lcp: null, nodos: document.getElementsByTagName('*').length, peticiones: performance.getEntriesByType('resource').length,
    pesoKB: Math.round(performance.getEntriesByType('resource').reduce((a, e) => a + (e.transferSize || e.encodedBodySize || 0), 0) / 1024),
    sinMedidas: [], grandes: [], sinLazy: [], bloqueantes: []};
  await new Promise(ok => { try {
    new PerformanceObserver(l => l.getEntries().forEach(e => { if (!e.hadRecentInput) r.cls += e.value; })).observe({type: 'layout-shift', buffered: true});
    new PerformanceObserver(l => { const e = l.getEntries().pop(); if (e) r.lcp = Math.round(e.startTime); }).observe({type: 'largest-contentful-paint', buffered: true});
  } catch (e) {} setTimeout(ok, 400); });
  r.cls = Math.round(r.cls * 1000) / 1000;
  const alto = innerHeight;
  for (const im of document.images) {
    const b = im.getBoundingClientRect(); if (!b.width) continue;
    if (!im.getAttribute('width') && !im.getAttribute('height') && !im.style.aspectRatio && getComputedStyle(im).position !== 'absolute' && getComputedStyle(im).aspectRatio === 'auto')
      r.sinMedidas.push((im.currentSrc || im.src).slice(0, 90));
    if (im.naturalWidth > Math.max(1600, b.width * 2.5 * devicePixelRatio)) r.grandes.push({src: (im.currentSrc || im.src).slice(0, 90), real: im.naturalWidth, se_ve: Math.round(b.width)});
    if (b.top + scrollY > alto * 1.5 && im.loading !== 'lazy') r.sinLazy.push((im.currentSrc || im.src).slice(0, 90));
  }
  for (const sc of document.head.querySelectorAll('script[src]:not([async]):not([defer]):not([type=module])')) r.bloqueantes.push(sc.src.slice(0, 90));
  return r;
}"""
GRAVEDAD = {
    'bloqueante': ['vistaFalsa', 'errores_js', 'rotas', 'relleno', 'anclasRotas', 'desborde'],
    'importante': ['espacio', 'planas', 'contraste', 'repetidas', 'subrayados', 'vacios', 'enlacesMuertos', 'rayas'],
    'mejora': ['mayusculas', 'pequenos', 'inputsPeq', 'sinAlt', 'fuentes', 'lentitud'],
}
NOMBRES = {
    'vistaFalsa': 'La página no llegó a mostrarse', 'errores_js': 'Errores de JavaScript', 'rotas': 'Imágenes rotas', 'relleno': 'Textos de relleno o datos sin pintar',
    'anclasRotas': 'Enlaces a secciones que no existen', 'desborde': 'Desborde horizontal', 'planas': 'Secciones planas (sin foto ni color)',
    'espacio': 'Espacio mal aprovechado (columna estrecha con hueco vacío)', 'contraste': 'Contraste insuficiente', 'repetidas': 'Imágenes repetidas en la página', 'subrayados': 'Subrayados fuera de sitio',
    'vacios': 'Botones o enlaces sin texto', 'enlacesMuertos': 'Enlaces que no llevan a ningún sitio', 'rayas': 'Rayas largas (—)',
    'mayusculas': 'Etiquetas en mayúsculas sostenidas', 'pequenos': 'Botones pequeños para el dedo', 'inputsPeq': 'Campos con letra menor de 16 px en móvil',
    'sinAlt': 'Imágenes sin texto alternativo', 'fuentes': 'Fuentes fuera de la marca', 'lentitud': 'Rendimiento (velocidad y saltos al cargar)',
}


def clave_foto(u):
    """Misma foto aunque cambie el tamaño: Unsplash y Pexels por su id; el resto sin parámetros ni sufijos de tamaño."""
    m = re.search(r'unsplash\.com/(?:flagged/)?(photo-[\w-]+)', u) or re.search(r'pexels\.com/photos/(\d+)', u)
    if m: return m.group(1)
    return re.sub(r'-\d{2,4}x\d{2,4}(?=\.\w+$)|-(?:\d{3,4})w(?=\.\w+$)', '', u.split('?')[0])


def imagen_neutra(ruta):
    """Sustituto de foto para probar en local: degradado con textura, claramente de prueba (no se publica nunca)."""
    if os.path.exists(ruta): return
    im = Image.new('RGB', (960, 640)); d = ImageDraw.Draw(im)
    for y in range(640): d.line([(0, y), (960, y)], fill=(70 + y // 12, 92 + y // 14, 84 + y // 10))
    for x in range(-640, 960, 48): d.line([(x, 0), (x + 640, 640)], fill=(120, 140, 128), width=2)
    im.save(ruta, quality=80)


def fuentes_locales():
    """Manrope e Instrument Serif desde npm (una vez) para que las capturas se parezcan a la web real."""
    dest = os.path.expanduser('~/.cache/aurzane-fuentes')
    m = os.path.join(dest, 'node_modules/@fontsource-variable/manrope/files/manrope-latin-wght-normal.woff2')
    if not os.path.exists(m) or not os.path.exists(os.path.join(dest, 'node_modules/@supabase/supabase-js/dist/umd/supabase.js')):
        os.makedirs(dest, exist_ok=True)
        subprocess.run(['npm', 'i', '--silent', '--prefix', dest, '@fontsource-variable/manrope', '@fontsource/instrument-serif', '@supabase/supabase-js@2'], capture_output=True)
    s = os.path.join(dest, 'node_modules/@fontsource/instrument-serif/files/instrument-serif-latin-400-')
    sb = os.path.join(dest, 'node_modules/@supabase/supabase-js/dist/umd/supabase.js')
    return (m if os.path.exists(m) else None), (s if os.path.exists(s + 'normal.woff2') else None), (sb if os.path.exists(sb) else None)


async def rutas_espejo(page, espejo, neutra, fuentes, faltan):
    manrope, serif, supa = fuentes
    async def r(route):
        u = route.request.url; host = re.sub(r'^https?://', '', u).split('/')[0].split(':')[0]
        if supa and '@supabase/supabase-js' in u: return await route.fulfill(path=supa, content_type='application/javascript')
        if 'manrope' in u and manrope and u.endswith('.woff2'): return await route.fulfill(path=manrope, content_type='font/woff2')
        if 'instrument-serif' in u and serif and u.endswith('.woff2'): return await route.fulfill(path=serif + ('italic' if 'italic' in u else 'normal') + '.woff2', content_type='font/woff2')
        if re.search(r'images\.unsplash\.com|images\.pexels\.com|upload\.wikimedia\.org', u): return await route.fulfill(path=neutra, content_type='image/jpeg')
        if host == 'aurzane.com' or host.endswith('.aurzane.com'):
            ruta = u.split(host, 1)[1].split('?')[0].split('#')[0] or '/'
            if ruta.endswith('/'): ruta += 'index.html'
            f = os.path.join(espejo, host, ruta.lstrip('/'))
            if not os.path.splitext(f)[1] and os.path.exists(f + '.html'): f += '.html'
            if os.path.isfile(f): return await route.fulfill(path=f, content_type=mimetypes.guess_type(f)[0] or 'text/html')
            if re.search(r'\.(jpe?g|png|webp|avif|gif|svg|ico)$', ruta): return await route.fulfill(path=neutra, content_type='image/jpeg')
            faltan.append(host + ruta)   # la copia del servidor no tiene este archivo: lo que falle por él no es un fallo de la web
            if ruta.endswith(('.js', '.mjs')): return await route.fulfill(body='', content_type='application/javascript')
            if ruta.endswith('.css'): return await route.fulfill(body='', content_type='text/css')
            return await route.fulfill(status=404, body='')
        if 'supabase.co' in u: return await route.fulfill(status=200, content_type='application/json', body='[]')
        if route.request.resource_type == 'image': return await route.fulfill(path=neutra, content_type='image/jpeg')   # fotos de otros sitios (portadas de libros…)
        if re.search(r'\.(js)(\?|$)', u): return await route.fulfill(body='', content_type='application/javascript')
        return await route.abort()
    await page.route('**/*', r)


def tramos(png, alto_vista, carpeta, base):
    """Corta la captura completa en pantallas, de arriba abajo, para mirarlas una a una."""
    im = Image.open(png).convert('RGB'); W, H = im.size; out = []
    for i, y in enumerate(range(0, H, alto_vista), 1):
        f = f'{base}-pantalla{i:02d}.png'; im.crop((0, y, W, min(H, y + alto_vista))).save(os.path.join(carpeta, f)); out.append(f)
    return out


def recortes(png, secciones, carpeta, base):
    im = Image.open(png).convert('RGB'); W, H = im.size
    for i, s in enumerate(secciones, 1):
        y0 = max(0, s['y'] - 8); y1 = min(H, s['y'] + min(s['alto'], 1600) + 8)
        if y1 - y0 < 20: continue
        f = f'{base}-seccion{i:02d}.png'; im.crop((0, y0, W, y1)).save(os.path.join(carpeta, f)); s['captura'] = f


async def revisar(url, tema, ancho, args, pw, carpeta, neutra, fuentes, vista=('', '')):
    alto = 844 if ancho < 600 else 900
    nav = await pw.chromium.launch()
    ctx = await nav.new_context(viewport={'width': ancho, 'height': alto}, device_scale_factor=1, locale='es-ES')
    await ctx.add_cookies([{'name': 'az_tema', 'value': tema, 'domain': '.aurzane.com', 'path': '/'}])
    pg = await ctx.new_page(); errores = []; faltan = []
    pg.on('pageerror', lambda e: errores.append(str(e)[:200]))
    if args.espejo: await rutas_espejo(pg, args.espejo, neutra, fuentes, faltan)
    if args.rutas:
        ns = {}; exec(open(args.rutas).read(), ns); await ns['rutas'](pg, errores)
    try: await pg.goto(url, wait_until='load', timeout=45000)
    except Exception as e: errores.append('no carga: ' + str(e)[:150])
    await pg.wait_for_timeout(args.esperar)
    for js in (args.antes, vista[1]):
        if not js: continue
        try: await pg.evaluate(js); await pg.wait_for_timeout(900)
        except Exception as e: errores.append('JS previo: ' + str(e)[:150])
    h = await pg.evaluate('document.documentElement.scrollHeight')
    for y in range(0, h, alto // 2): await pg.evaluate(f'scrollTo(0,{y})'); await pg.wait_for_timeout(110)
    await pg.evaluate('scrollTo(0,0)'); await pg.wait_for_timeout(500)
    d = await pg.evaluate(JS)
    try: rend = await pg.evaluate(JS_REND)
    except Exception: rend = {}
    d['rendimiento'] = rend
    # La vista revisada no es la página que se quería (redirección al inicio de sesión, «Cargando…» eterno): la revisión no vale
    txt = (await pg.evaluate("document.body ? document.body.innerText.slice(0, 600) : ''")) or ''
    if 'mi-aurzane' in pg.url or re.search(r'Redirigiendo|Te llevamos a iniciar sesión|^\s*Cargando…\s*$', txt):
        d['vistaFalsa'] = [{'texto': 'la página no llegó a mostrarse (redirección o carga sin terminar): revisa la URL de prueba o los datos', 'url': pg.url}]
    avisos = []
    if rend:
        if rend.get('cls', 0) > 0.1: avisos.append({'texto': f'la página salta al cargar (CLS {rend["cls"]}; bueno: menos de 0,1)'})
        if rend.get('lcp') and not args.espejo and rend['lcp'] > 2500: avisos.append({'texto': f'lo principal tarda {rend["lcp"]} ms en verse (bueno: menos de 2500)'})
        if rend.get('nodos', 0) > 1800: avisos.append({'texto': f'{rend["nodos"]} elementos en la página (bueno: menos de 1800)'})
        for x in rend.get('grandes', [])[:10]: avisos.append({'texto': f'imagen de {x["real"]} px que se ve a {x["se_ve"]} px', 'src': x['src']})
        for x in rend.get('sinMedidas', [])[:10]: avisos.append({'texto': 'imagen sin ancho ni alto (hace saltar la página)', 'src': x})
        for x in rend.get('sinLazy', [])[:10]: avisos.append({'texto': 'imagen de abajo que carga de entrada (falta loading="lazy")', 'src': x})
        for x in rend.get('bloqueantes', [])[:10]: avisos.append({'texto': 'script en la cabecera que frena la carga (falta defer)', 'src': x})
    d['lentitud'] = avisos
    base = re.sub(r'[^\w]+', '-', url.split('//')[-1])[:70].strip('-') + (f'-{vista[0]}' if vista[0] else '') + f'-{tema}-{ancho}'
    png = os.path.join(carpeta, base + '-completa.png')
    await pg.screenshot(path=png, full_page=True)
    d['pantallas'] = tramos(png, alto, carpeta, base)
    recortes(png, d['secciones'], carpeta, base)
    externos = [e for e in errores if args.espejo and re.search(r'is not defined|Cannot read properties of undefined', e) and re.search(r'QRCode|Chart|gtag|google|lottie|Swiper|marked|DOMPurify|pdfjs', e)]
    if faltan:   # con archivos que faltan en la copia, los errores y las imágenes vacías no son de fiar: van aparte
        externos = errores[:]; d['faltan_en_copia'] = sorted(set(faltan))[:30]
        d['imagenes'] = [im for im in d['imagenes'] if not (im.get('rota') and im['src'].split('#')[0].rstrip('/') == url.split('#')[0].rstrip('/'))]
    d['errores_js'] = [e for e in errores if e not in externos]; d['avisos_espejo'] = externos
    grupos = {}
    for im in d['imagenes']: grupos.setdefault(clave_foto(im['src']), []).append(im)
    d['repetidas'] = [{'foto': k, 'veces': len(v), 'y': [x['y'] for x in v]} for k, v in grupos.items() if len(v) > 1 and not k.startswith('data:') and not k.split('?')[0].endswith('.svg')]   # iconos SVG repetidos no son fotos repetidas
    d['rotas'] = [{'src': im['src'][:120], 'y': im['y']} for im in d['imagenes'] if im['rota']]
    d['planas'] = [s for s in d['secciones'] if s['veredicto'] == 'plana']
    d['desborde'] = [{'px': d['desborde']}] if d['desborde'] else []
    d['fuentes'] = [{'fuente': k, 'textos': v} for k, v in d['fuentes'].items()]
    d['base'] = base
    await nav.close()
    return d


def linea(k, x):
    if k == 'contraste': return f'«{x["texto"]}» {x["ratio"]}:1 (mín. {x["minimo"]}), {x["color"]} sobre {x["fondo"]} · {x["el"]} · y={x["y"]}'
    if k == 'repetidas': return f'{x["foto"]} aparece {x["veces"]} veces (y={x["y"]})'
    if k == 'planas': return f'«{x["titulo"]}» · {x["el"]} · y={x["y"]}, {x["alto"]} px de alto'
    if k == 'errores_js': return str(x)
    if k == 'desborde': return f'la página es {x["px"]} px más ancha que la pantalla'
    if k == 'fuentes': return f'{x["fuente"]} ({x["textos"]} textos)'
    if k == 'pequenos': return f'«{x["texto"]}» {x["ancho"]}×{x["alto"]} · {x["el"]} · y={x["y"]}'
    partes = [f'«{x[c]}»' for c in ('texto',) if x.get(c)] + [x.get('motivo', ''), x.get('href', ''), x.get('src', ''), x.get('tam', ''), x.get('el', ''), f'y={x["y"]}' if 'y' in x else '']
    return ' · '.join(p for p in partes if p)


def informes(res, carpeta):
    md = ['# Revisión de diseño de arriba abajo\n']; tot = {'bloqueante': 0, 'importante': 0, 'mejora': 0}
    hh = ['<!DOCTYPE html><html lang="es"><meta charset="utf-8"><title>Revisión de diseño</title><style>body{font:15px/1.5 system-ui;margin:0;background:#F4F2EC;color:#222}'
          'main{max-width:1200px;margin:auto;padding:24px}h1{font-size:28px}h2{margin-top:40px;padding:12px 16px;background:#16392E;color:#fff;border-radius:12px;font-size:18px}'
          '.g{display:inline-block;border-radius:99px;padding:2px 10px;font-weight:700;font-size:12px;margin-right:6px}.bloqueante{background:#B3261E;color:#fff}.importante{background:#E8A33C}.mejora{background:#D9D4C7}'
          '.sec{display:grid;grid-template-columns:320px 1fr;gap:14px;align-items:start;background:#fff;border-radius:12px;padding:10px;margin:8px 0}.sec img{width:320px;border-radius:8px;border:1px solid #ddd}'
          '.plana{outline:3px solid #B3261E}details{background:#fff;border-radius:12px;padding:8px 14px;margin:8px 0}li{margin:3px 0}</style><main><h1>Revisión de diseño de arriba abajo</h1>']
    for (url, tema, ancho), d in res.items():
        n = {g: sum(len(d.get(k) or []) for k in ks) for g, ks in GRAVEDAD.items()}
        for g in n: tot[g] += n[g]
        cab = f'{url} · {tema} · {ancho}px · {len(d["pantallas"])} pantallas · {len(d["secciones"])} secciones'
        md.append(f'## {cab}\nBloqueantes {n["bloqueante"]} · Importantes {n["importante"]} · Mejoras {n["mejora"]}\n')
        hh.append(f'<h2>{html.escape(cab)}</h2><p><span class="g bloqueante">{n["bloqueante"]} bloqueantes</span><span class="g importante">{n["importante"]} importantes</span><span class="g mejora">{n["mejora"]} mejoras</span></p>')
        md.append('**Mapa de secciones** (de arriba abajo)\n' + '\n'.join(f'{i}. «{s["titulo"]}» → {s["veredicto"]} (y={s["y"]}, captura {s.get("captura", "-")})' for i, s in enumerate(d['secciones'], 1)) + '\n')
        hh.append('<details open><summary><b>Mapa de secciones</b></summary>' + ''.join(
            f'<div class="sec {"plana" if s["veredicto"] == "plana" else ""}"><img src="{s.get("captura", "")}" alt=""><div><b>{i}. {html.escape(s["titulo"] or s["el"])}</b><br>{s["veredicto"]} · {s["fotos"]} fotos · {s["acentos"]} acentos · y={s["y"]}</div></div>'
            for i, s in enumerate(d['secciones'], 1)) + '</details>')
        for g, ks in GRAVEDAD.items():
            for k in ks:
                xs = d.get(k) or []
                if not xs: continue
                md.append(f'**[{g}] {NOMBRES[k]}** ({len(xs)})\n' + '\n'.join('- ' + linea(k, x) for x in xs[:40]) + '\n')
                hh.append(f'<details><summary><span class="g {g}">{g}</span><b>{NOMBRES[k]}</b> ({len(xs)})</summary><ul>' + ''.join(f'<li>{html.escape(linea(k, x))}</li>' for x in xs[:60]) + '</ul></details>')
        hh.append('<details><summary><b>Pantallas de arriba abajo</b></summary>' + ''.join(f'<img src="{f}" style="width:100%;max-width:{ancho}px;display:block;margin:8px 0;border:1px solid #ccc" alt="">' for f in d['pantallas']) + '</details>')
    md.insert(1, f'Total: **{tot["bloqueante"]} bloqueantes, {tot["importante"]} importantes, {tot["mejora"]} mejoras**. Mira además cada sección y cada pantalla: el informe no sustituye mirar.\n')
    hh.insert(1, f'<p>Total: <span class="g bloqueante">{tot["bloqueante"]} bloqueantes</span><span class="g importante">{tot["importante"]} importantes</span><span class="g mejora">{tot["mejora"]} mejoras</span></p>')
    open(os.path.join(carpeta, 'informe.md'), 'w', encoding='utf-8').write('\n'.join(md))
    open(os.path.join(carpeta, 'informe.html'), 'w', encoding='utf-8').write(''.join(hh) + '</main></html>')
    json.dump({f'{k[0]} | {k[1]} | {k[2]}': v for k, v in res.items()}, open(os.path.join(carpeta, 'informe.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return tot


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('urls', nargs='*'); ap.add_argument('--salida', default='revision-diseno'); ap.add_argument('--lista', default='')
    ap.add_argument('--temas', default='claro,oscuro'); ap.add_argument('--anchos', default='1280,820,390'); ap.add_argument('--espejo', default=''); ap.add_argument('--todo-espejo', action='store_true'); ap.add_argument('--muestra', type=int, default=0)
    ap.add_argument('--antes', default=''); ap.add_argument('--vistas', default=''); ap.add_argument('--rutas', default=''); ap.add_argument('--esperar', type=int, default=2500)
    args = ap.parse_args()
    urls = list(args.urls)
    if args.lista:
        for l in open(args.lista, encoding='utf-8'):
            l = l.strip()
            if l and not l.startswith('#') and re.search(r'\.html?$|/$', l): urls.append(l if l.startswith('http') else 'https://' + l)
    if args.todo_espejo and args.espejo:   # todas las páginas que hay en la copia del servidor
        for raiz, _, fs in os.walk(args.espejo):
            for f in sorted(fs):
                if f.endswith('.html'): urls.append('https://' + os.path.relpath(os.path.join(raiz, f), args.espejo).replace(os.sep, '/'))
    if args.muestra and len(urls) > args.muestra:
        # páginas hechas con la misma plantilla (fichas de libros, de universidades…): se revisan unas pocas de cada tipo
        grupos = {}
        for u in urls:
            partes = u.split('//', 1)[1].split('/')
            clave = (partes[0], partes[1] if len(partes) > 2 else '', len(partes))
            grupos.setdefault(clave, []).append(u)
        por = max(1, args.muestra // max(1, len(grupos)))
        urls = [u for g in grupos.values() for u in sorted(g, key=len)[:max(2, por)]][:args.muestra]
        print(f'Muestra: {len(urls)} páginas de {sum(len(g) for g in grupos.values())} ({len(grupos)} tipos de página)')
    if not urls: sys.exit('Sin páginas: pasa URLs, --lista o --todo-espejo')
    os.makedirs(args.salida, exist_ok=True)
    neutra = os.path.join(args.salida, '_foto-de-prueba.jpg'); imagen_neutra(neutra)
    fuentes = fuentes_locales() if args.espejo else (None, None, None)
    res = {}
    async with async_playwright() as pw:
        for u in urls:
            vistas = [tuple(v.split('=', 1)) for v in args.vistas.split(';') if '=' in v] or [('', '')]
            for v in vistas:
                for t in args.temas.split(','):
                    for a in args.anchos.split(','):
                        clave = (u + (f' [{v[0]}]' if v[0] else ''), t, int(a))
                        res[clave] = await revisar(u, t, int(a), args, pw, args.salida, neutra, fuentes, v)
                        print('revisada', *clave, flush=True)
    tot = informes(res, args.salida)
    print(f'\nTotal: {tot["bloqueante"]} bloqueantes, {tot["importante"]} importantes, {tot["mejora"]} mejoras. Informe: {args.salida}/informe.html')


if __name__ == '__main__':
    asyncio.run(main())
