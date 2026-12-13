"""Revisa que las páginas de AURZANE FUNCIONAN de verdad, en un navegador real y en la web publicada.

Complementa a revisar.py (que solo pide cada enlace y mira si responde):
  - errores de JavaScript y de consola al cargar,
  - recursos de la propia web que fallan (scripts, estilos, fotos, datos JSON) con 4xx/5xx,
  - fotos rotas, anclas (#seccion) que no existen, enlaces y botones sin destino ni acción,
  - páginas que se quedan en «Cargando…»,
  - calculadoras: rellena los campos con valores normales, pulsa «Calcular» y comprueba que sale un
    resultado sin NaN, undefined ni Infinity.
No envía formularios, no inicia sesión y no pulsa botones de enviar, comprar, borrar ni compartir.

Páginas: todas las de enlaces/informe.json, una muestra de las plantillas masivas (universidades, libros…).
Salida: enlaces/funciona.json y enlaces/funciona.md (resumen por gravedad).
Uso: python3 enlaces/funciona.py [--max 320] [--solo URL ...]
"""
import argparse, asyncio, collections, json, os, random, re, sys, time, urllib.parse

AQUI = os.path.dirname(os.path.abspath(__file__))
ANALISIS = os.path.join(AQUI, '..', 'diseno', 'skill', 'diseno-aurzane', 'scripts', 'analisis.js')
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36 AurzaneFunciona/1.0'
# Errores de terceros que no dependen de AURZANE (anuncios, analítica, extensiones)
RUIDO = re.compile(r'googlesyndication|doubleclick|google-analytics|googletagmanager|adsbygoogle|pagead|fundingchoices|'
                   r'translate\.google|gstatic\.com/recaptcha|ERR_BLOCKED_BY_CLIENT|favicon\.ico|net::ERR_ABORTED|'
                   r'Failed to load resource: net::ERR_FAILED|cookiebot|clarity\.ms|hotjar', re.I)
PELIGRO = re.compile(r'enviar|comprar|pagar|borrar|eliminar|suscrib|iniciar sesi|entrar|registr|compartir|descargar|'
                     r'cerrar sesi|salir|publicar|guardar|reportar|denunciar|votar|imprimir|copiar', re.I)


def plantilla(u):
    p = urllib.parse.urlparse(u)
    seg = [s for s in p.path.split('/') if s]
    if p.hostname == 'nexus.aurzane.com' and seg[:1] == ['universidades']:
        return p.hostname + '/universidades/' + (seg[2] if len(seg) > 2 and seg[2] in ('ciudad', 'carrera', 'paises') else str(min(len(seg), 4)))
    if seg and seg[0] in ('en', 'pt', 'fr', 'de', 'it'):
        return p.hostname + '/' + seg[0]
    return p.hostname + '/' + (seg[0] if seg else '')


def elegir(paginas, maximo):
    grupos = collections.defaultdict(list)
    for u in paginas:
        grupos[plantilla(u)].append(u)
    random.seed(int(time.strftime('%W')))   # muestra distinta cada semana, estable dentro de la semana
    out = []
    for g, us in grupos.items():
        us = sorted(us)
        out += us if len(us) <= 6 else [us[0]] + random.sample(us[1:], 5)
    return out[:maximo]


CALC_JS = r"""async () => {
  const txt = () => (document.querySelector('main') || document.body).innerText;
  const antes = txt();
  const campos = [...document.querySelectorAll('input[type=number], input[inputmode=decimal], input[inputmode=numeric], input[type=range]')]
    .filter(i => i.offsetParent && !i.disabled && !i.readOnly);
  if (!campos.length) return null;
  const setv = (i, v) => { Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(i, String(v)); i.dispatchEvent(new Event('input', {bubbles: true})); i.dispatchEvent(new Event('change', {bubbles: true})); };
  // Calculadora ya rellena con valores de ejemplo: se cambia el primer campo un 20 % y el resultado debe moverse
  if (campos.every(i => i.value !== '' && !isNaN(+i.value))) { const i = campos[0]; setv(i, Math.round((+i.value || 10) * 1.2 * 100) / 100); }
  for (const i of campos) {
    if (i.value !== '' && !isNaN(+i.value)) continue;
    const min = i.min !== '' ? +i.min : 0, max = i.max !== '' ? +i.max : 0;
    let v = max > min ? Math.round((min + (max - min) / 3) * 100) / 100 : (min > 0 ? min * 2 : 30);
    const s = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set; s.call(i, String(v));
    i.dispatchEvent(new Event('input', {bubbles: true})); i.dispatchEvent(new Event('change', {bubbles: true}));
  }
  for (const s of document.querySelectorAll('select')) if (s.offsetParent && s.selectedIndex < 0 && s.options.length) { s.selectedIndex = 0; s.dispatchEvent(new Event('change', {bubbles: true})); }
  const boton = [...document.querySelectorAll('button, input[type=button], input[type=submit], a[role=button]')]
    .find(b => b.offsetParent && /calcul|resultado|ver resultado|convertir|estimar/i.test(b.textContent || b.value || ''));
  if (boton) { const f = boton.closest('form'); if (f) f.addEventListener('submit', e => e.preventDefault(), {once: true}); boton.click(); }
  await new Promise(r => setTimeout(r, 900));
  const despues = txt();
  const malo = (despues.match(/\b(NaN|undefined|Infinity|null)\b/g) || []).filter(x => !(antes.match(new RegExp('\\b' + x + '\\b'))));
  return {campos: campos.length, boton: boton ? (boton.textContent || boton.value).trim().slice(0, 30) : null,
          cambia: despues !== antes, malo: [...new Set(malo)]};
}"""


async def revisar(ctx, url, analisis):
    pg = await ctx.new_page()
    errs, fallos = [], []
    host = urllib.parse.urlparse(url).hostname
    pg.on('pageerror', lambda e: errs.append('JS: ' + str(e)[:220]))
    pg.on('console', lambda m: m.type == 'error' and errs.append('consola: ' + m.text[:220]))

    def resp(r):
        try:
            h = urllib.parse.urlparse(r.url).hostname or ''
            if r.status >= 400 and (h.endswith('aurzane.com') or r.request.resource_type in ('script', 'stylesheet')):
                fallos.append(f'{r.status} {r.request.resource_type}: {r.url[:160]}')
        except Exception:
            pass
    pg.on('response', resp)
    pg.on('requestfailed', lambda r: (urllib.parse.urlparse(r.url).hostname or '').endswith('aurzane.com')
          and fallos.append(f'falló {r.request.resource_type if hasattr(r, "request") else r.resource_type}: {r.url[:160]} ({r.failure})'))
    d = {'url': url}
    try:
        r = await pg.goto(url, wait_until='domcontentloaded', timeout=45000)
        d['estado'] = r.status if r else None
        try:
            await pg.wait_for_load_state('networkidle', timeout=12000)
        except Exception:
            pass
        await pg.wait_for_timeout(1200)
        # bajar hasta el final para que carguen las fotos diferidas
        await pg.evaluate("""async () => { for (let y = 0; y < document.body.scrollHeight; y += 700) { scrollTo(0, y); await new Promise(r => setTimeout(r, 60)); } scrollTo(0, 0); }""")
        await pg.wait_for_timeout(800)
        a = await pg.evaluate('(' + analisis + ')()')
        d['anclas'] = a.get('anclasRotas', [])[:8]
        d['muertos'] = a.get('enlacesMuertos', [])[:8]
        d['vacios'] = a.get('vacios', [])[:8]
        d['rotas'] = await pg.evaluate("""() => [...document.images].filter(i => i.complete && i.naturalWidth === 0 && i.offsetParent && i.src && !i.src.startsWith('data:')).map(i => i.src.slice(0, 160)).slice(0, 8)""")
        cuerpo = (await pg.evaluate("document.body ? document.body.innerText.slice(0, 2000) : ''")) or ''
        d['cargando'] = bool(re.fullmatch(r'\s*(Cargando…?|Loading…?)\s*', cuerpo)) or 'Cargando…' in cuerpo[:300] and len(cuerpo) < 400
        d['relleno'] = sorted(set(re.findall(r'\b(undefined|NaN|\[object Object\]|lorem ipsum|TODO)\b', cuerpo)))[:5]
        if re.search(r'calculadora|calcul', url):
            try:
                d['calc'] = await pg.evaluate(CALC_JS)
            except Exception as e:
                d['calc'] = {'error': str(e)[:160]}
    except Exception as e:
        d['error'] = str(e)[:200]
    d['errores'] = [e for e in dict.fromkeys(errs) if not RUIDO.search(e)][:10]
    d['fallos'] = [f for f in dict.fromkeys(fallos) if not RUIDO.search(f)][:10]
    await pg.close()
    return d


def gravedad(d):
    """Lista de (gravedad, texto) de una página."""
    g = []
    if d.get('error'): g.append(('bloqueante', 'no carga: ' + d['error']))
    if d.get('estado') and d['estado'] >= 400: g.append(('bloqueante', f"responde {d['estado']}"))
    for e in d.get('errores', []): g.append(('bloqueante', e))
    for f in d.get('fallos', []): g.append(('bloqueante', f))
    for r in d.get('rotas', []): g.append(('bloqueante', 'foto rota: ' + r))
    if d.get('cargando'): g.append(('bloqueante', 'se queda en «Cargando…»'))
    for x in d.get('relleno', []): g.append(('bloqueante', f'texto «{x}» en la página'))
    c = d.get('calc')
    if c:
        if c.get('error'): g.append(('bloqueante', 'calculadora: ' + c['error']))
        elif c.get('malo'): g.append(('bloqueante', 'calculadora da ' + ', '.join(c['malo'])))
        elif not c.get('cambia'): g.append(('importante', f"calculadora: rellenando {c.get('campos')} campos" + (f" y pulsando «{c['boton']}»" if c.get('boton') else '') + ' no aparece ningún resultado'))
    for x in d.get('anclas', []): g.append(('importante', 'ancla sin destino: ' + json.dumps(x, ensure_ascii=False)[:140]))
    for x in d.get('muertos', []): g.append(('importante', 'enlace o botón sin destino: ' + json.dumps(x, ensure_ascii=False)[:140]))
    for x in d.get('vacios', []): g.append(('importante', 'botón vacío: ' + json.dumps(x, ensure_ascii=False)[:140]))
    return g


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--max', type=int, default=320)
    ap.add_argument('--solo', nargs='*')
    a = ap.parse_args()
    if a.solo:
        paginas = a.solo
    else:
        inf = json.load(open(os.path.join(AQUI, 'informe.json')))
        # Las páginas privadas (panel del colegio, portal, admin) llevan al inicio de sesión: no se revisan aquí
    paginas = [u for u in elegir(inf['paginas_ok'], a.max) if not re.search(r'/(colegio|portal|admin|mi-aurzane|restablecer-contrasena)\.html', u)]
    s = open(ANALISIS).read()
    analisis = s[s.index('() => {'):].strip().rstrip(';')
    from playwright.async_api import async_playwright
    res = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(user_agent=UA, viewport={'width': 1280, 'height': 900}, locale='es-ES')
        for i, u in enumerate(paginas):
            d = await revisar(ctx, u, analisis)
            d['avisos'] = gravedad(d)
            if any(g == 'bloqueante' for g, _ in d['avisos']):
                # SiteGround a veces frena a los robots (devuelve una página de verificación): se repite despacio antes de dar el fallo por bueno
                await asyncio.sleep(20)
                d2 = await revisar(ctx, u, analisis); d2['avisos'] = gravedad(d2)
                if not any(g == 'bloqueante' for g, _ in d2['avisos']): d = d2
            res.append(d)
            if d['avisos']:
                print(f'[{i + 1}/{len(paginas)}] {u}: ' + ' | '.join(t for _, t in d['avisos'][:3]), flush=True)
            await asyncio.sleep(1.2)   # sin ráfagas: SiteGround frena a los robots rápidos
        await b.close()
    # Un mismo error en muchas páginas (un script común) se cuenta una vez, con las páginas donde sale
    por_aviso = collections.defaultdict(list)
    for d in res:
        for g, t in d['avisos']:
            por_aviso[(g, re.sub(r'https://[^\s)]+\?[^\s)]*', lambda m: m.group(0).split('?')[0], t))].append(d['url'])
    json.dump({'fecha': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'paginas': len(res), 'resultados': res},
              open(os.path.join(AQUI, 'funciona.json'), 'w'), ensure_ascii=False, indent=1)
    n = collections.Counter(g for (g, _), _u in por_aviso.items())
    lin = [f"# ¿Funciona? Revisión en navegador real ({time.strftime('%d/%m/%Y', time.gmtime())})", '',
           f"Páginas abiertas: {len(res)}. Fallos distintos: {n['bloqueante']} bloqueantes, {n['importante']} importantes.", '']
    for grav in ('bloqueante', 'importante'):
        items = sorted(((t, us) for (g, t), us in por_aviso.items() if g == grav), key=lambda x: -len(x[1]))
        if not items: continue
        lin += [f'## {grav.capitalize()}s', '']
        for t, us in items[:120]:
            lin.append(f'- {t}  \n  en {len(us)} página(s): ' + ', '.join(us[:3]) + (' …' if len(us) > 3 else ''))
        lin.append('')
    if not por_aviso:
        lin.append('Todo funciona: ningún error de JavaScript, recurso caído, foto rota, ancla sin destino ni calculadora sin resultado.')
    open(os.path.join(AQUI, 'funciona.md'), 'w').write('\n'.join(lin) + '\n')
    print(f"\n{len(res)} páginas · {n['bloqueante']} bloqueantes · {n['importante']} importantes")


if __name__ == '__main__':
    asyncio.run(main())
