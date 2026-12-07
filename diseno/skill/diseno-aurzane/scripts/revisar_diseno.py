#!/usr/bin/env python3
"""Revisión de diseño de AURZANE de arriba abajo (no solo la parte superior).

Uso:
  python3 revisar_diseno.py URL [URL ...] [--salida carpeta] [--temas claro,oscuro] [--anchos 1280,390]
          [--antes "js a ejecutar tras cargar"] [--rutas rutas.py] [--esperar 2500]

Para cada página, tema y ancho:
  1. Captura la página entera y la corta en pantallas (arriba → abajo), para mirarlas una a una.
  2. Contraste: cada texto visible contra su fondo real (WCAG: 4,5 texto normal, 3 texto grande).
  3. Imágenes repetidas en la misma página (misma foto aunque cambie el tamaño) y rotas.
  4. Zonas planas: tramos de pantalla casi de un solo color y sin imagen (lo «todo blanco» o monótono).
  5. Subrayados: texto subrayado que no es un enlace, y enlaces subrayados en botones o tarjetas.
  6. Rayas largas (—) en el texto, desbordes horizontales, botones demasiado pequeños para el dedo,
     enlaces y botones vacíos, errores de JavaScript.
Escribe informe.md + informe.json + las capturas en la carpeta de salida.
"""
import argparse, asyncio, json, os, re, sys, statistics
from playwright.async_api import async_playwright
from PIL import Image

JS_ANALISIS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'analisis.js'), encoding='utf-8').read().split('*/', 1)[1].strip()


def clave_foto(u):
    """Misma foto aunque cambie el tamaño: Unsplash por su id, el resto sin parámetros ni sufijos de tamaño."""
    m = re.search(r'unsplash\.com/(?:flagged/)?(photo-[\w-]+)', u)
    if m: return m.group(1)
    u = u.split('?')[0]
    return re.sub(r'-\d{2,4}x\d{2,4}(?=\.\w+$)|-(?:\d{3,4})w(?=\.\w+$)', '', u)

def zonas_planas(png, alto_vista, carpeta, base):
    """Corta la captura completa en pantallas y marca los tramos casi de un solo color."""
    im = Image.open(png).convert('RGB'); W, H = im.size; out = []; n = 0
    for y in range(0, H, alto_vista):
        n += 1; tramo = im.crop((0, y, W, min(H, y + alto_vista)))
        tramo.save(os.path.join(carpeta, f'{base}-pantalla{n:02d}.png'))
        peq = tramo.resize((64, max(1, int(64 * tramo.size[1] / W)))); px = list(peq.get_flattened_data() if hasattr(peq, 'get_flattened_data') else peq.getdata())
        cuenta = {}
        for p in px: k = (p[0] // 12, p[1] // 12, p[2] // 12); cuenta[k] = cuenta.get(k, 0) + 1
        dominante = max(cuenta.values()) / len(px)
        # variación de luz: una foto o un bloque de color suben la desviación
        luz = [(.3 * p[0] + .59 * p[1] + .11 * p[2]) for p in px]
        desv = statistics.pstdev(luz) if len(luz) > 1 else 0
        out.append({'pantalla': n, 'desde_px': y, 'color_dominante_pct': round(dominante * 100), 'variacion': round(desv, 1),
                    'plana': dominante > .82 and desv < 28})
    return out

async def revisar(url, tema, ancho, args, pw, carpeta):
    alto = 844 if ancho < 600 else 900
    nav = await pw.chromium.launch()
    ctx = await nav.new_context(viewport={'width': ancho, 'height': alto}, device_scale_factor=1)
    if tema in ('claro', 'oscuro'):
        await ctx.add_cookies([{'name': 'az_tema', 'value': tema, 'domain': '.aurzane.com', 'path': '/'}])
    pg = await ctx.new_page(); errores = []
    pg.on('pageerror', lambda e: errores.append(str(e)[:200]))
    if args.rutas:
        ns = {}; exec(open(args.rutas).read(), ns); await ns['rutas'](pg, errores)
    await pg.goto(url, wait_until='load'); await pg.wait_for_timeout(args.esperar)
    if args.antes: await pg.evaluate(args.antes); await pg.wait_for_timeout(800)
    if tema in ('claro', 'oscuro'):   # por si la página no lee la cookie (pruebas en local)
        await pg.evaluate("t => { try { window.AurzaneTema && AurzaneTema.poner && AurzaneTema.poner(t); } catch (e) {} }", tema)
        await pg.wait_for_timeout(300)
    # bajar hasta el final para que carguen las imágenes perezosas
    h = await pg.evaluate('document.documentElement.scrollHeight')
    for y in range(0, h, alto // 2): await pg.evaluate(f'scrollTo(0,{y})'); await pg.wait_for_timeout(120)
    await pg.evaluate('scrollTo(0,0)'); await pg.wait_for_timeout(500)
    datos = await pg.evaluate(JS_ANALISIS)
    nombre = re.sub(r'[^\w]+', '-', url.split('//')[-1])[:60].strip('-') + f'-{tema}-{ancho}'
    png = os.path.join(carpeta, nombre + '-completa.png')
    await pg.screenshot(path=png, full_page=True)
    datos['zonas'] = zonas_planas(png, alto, carpeta, nombre)
    datos['errores_js'] = errores
    grupos = {}
    for im in datos['imagenes']: grupos.setdefault(clave_foto(im['src']), []).append(im)
    datos['repetidas'] = [{'foto': k, 'veces': len(v), 'alturas_px': [x['y'] for x in v]} for k, v in grupos.items() if len(v) > 1 and not k.startswith('data:')]
    datos['rotas'] = [im['src'] for im in datos['imagenes'] if im['rota']]
    await nav.close()
    return nombre, datos

def informe_md(res):
    L = ['# Revisión de diseño (de arriba abajo)\n']
    total = 0
    for (url, tema, ancho), (nombre, d) in res.items():
        planas = [z for z in d['zonas'] if z['plana']]
        prob = len(d['contraste']) + len(d['repetidas']) + len(d['rotas']) + len(planas) + len(d['subrayados']) + len(d['rayas']) + (1 if d['desborde'] else 0) + len(d['errores_js'])
        total += prob
        L.append(f'## {url} · {tema} · {ancho}px · {len(d["zonas"])} pantallas · {prob} avisos\n')
        if d['contraste']: L.append('**Contraste insuficiente**\n' + '\n'.join(f'- `{c["el"]}` «{c["texto"]}» {c["ratio"]}:1 (mínimo {c["minimo"]}) color {c["color"]} sobre {c["fondo"]}, a {c["y"]} px' for c in d['contraste'][:40]) + '\n')
        if d['repetidas']: L.append('**Imágenes repetidas**\n' + '\n'.join(f'- {r["foto"]} aparece {r["veces"]} veces (a {r["alturas_px"]} px)' for r in d['repetidas']) + '\n')
        if d['rotas']: L.append('**Imágenes rotas**\n' + '\n'.join('- ' + r for r in d['rotas']) + '\n')
        if planas: L.append('**Zonas planas o monótonas** (casi un solo color, sin foto ni bloque de color)\n' + '\n'.join(f'- pantalla {z["pantalla"]} (desde {z["desde_px"]} px): {z["color_dominante_pct"]} % del mismo color' for z in planas) + '\n')
        if d['subrayados']: L.append('**Subrayados**\n' + '\n'.join(f'- `{s["el"]}` «{s["texto"]}»: {s["motivo"]}' for s in d['subrayados'][:30]) + '\n')
        if d['rayas']: L.append('**Rayas largas (—) en el texto**\n' + '\n'.join(f'- `{r["el"]}» «{r["texto"]}»' for r in d['rayas'][:30]) + '\n')
        if d['desborde']: L.append(f'**Desborde horizontal**: la página es {d["desborde"]} px más ancha que la pantalla.\n')
        if d['pequenos']: L.append('**Botones o enlaces pequeños para el dedo** (menos de 32 px)\n' + '\n'.join(f'- `{p["el"]}` «{p["texto"]}» {p["ancho"]}×{p["alto"]}' for p in d['pequenos'][:20]) + '\n')
        if d['vacios']: L.append('**Botones o enlaces sin texto ni etiqueta**\n' + '\n'.join(f'- `{v["el"]}`' for v in d['vacios'][:20]) + '\n')
        if d['errores_js']: L.append('**Errores de JavaScript**\n' + '\n'.join('- ' + e for e in d['errores_js']) + '\n')
        L.append(f'Capturas: `{nombre}-pantallaNN.png` (una por pantalla, de arriba abajo).\n')
    L.insert(1, f'Total de avisos: **{total}**. Mira también cada captura: este informe no sustituye mirar la página.\n')
    return '\n'.join(L)

async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('urls', nargs='+'); ap.add_argument('--salida', default='revision-diseno')
    ap.add_argument('--temas', default='claro,oscuro'); ap.add_argument('--anchos', default='1280,390')
    ap.add_argument('--antes', default=''); ap.add_argument('--rutas', default=''); ap.add_argument('--esperar', type=int, default=2500)
    args = ap.parse_args(); os.makedirs(args.salida, exist_ok=True); res = {}
    async with async_playwright() as pw:
        for u in args.urls:
            for t in args.temas.split(','):
                for a in args.anchos.split(','):
                    res[(u, t, int(a))] = await revisar(u, t, int(a), args, pw, args.salida)
    open(os.path.join(args.salida, 'informe.md'), 'w', encoding='utf-8').write(informe_md(res))
    json.dump({f'{k[0]} | {k[1]} | {k[2]}': v[1] for k, v in res.items()}, open(os.path.join(args.salida, 'informe.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(open(os.path.join(args.salida, 'informe.md'), encoding='utf-8').read()[:6000])

if __name__ == '__main__':
    asyncio.run(main())
