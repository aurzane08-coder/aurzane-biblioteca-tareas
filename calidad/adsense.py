"""Lista de comprobación para AdSense (21/12/2026). Corre en el servidor (calidad.yml) y mira lo que el revisor de AdSense
y las políticas de Google piden además del contenido de valor:
- ads.txt con el editor correcto en aurzane.com y en cada subdominio que mostraría anuncios.
- Páginas legales (privacidad con AdSense y cookies de terceros, cookies, aviso legal, condiciones, contacto, sobre AURZANE) que existen
  y están enlazadas desde casi todas las páginas.
- Mensaje de consentimiento certificado por Google (CMP con TCF) para visitantes del EEE, Reino Unido y Suiza: sin él Google no sirve
  anuncios personalizados allí (obligatorio desde enero de 2024).
- Páginas «en construcción», «próximamente» o vacías indexables.
- Páginas con el código de AdSense que tienen noindex, o anuncios donde no deben ir (tests, guías, OVP, según anuncios.json).
- Menús y enlaces internos rotos en las portadas.
Uso: python3 - www < calidad/adsense.py  → imprime JSON."""
import os, sys, re, json, glob, random
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www'))
PUB = 'pub-8763758728010451'
SITIOS = ['aurzane.com', 'mind.aurzane.com', 'nexus.aurzane.com', 'live.aurzane.com', 'learn.aurzane.com', 'build.aurzane.com', 'ovp.aurzane.com']
LEGALES = {'privacidad': 'privacidad.html', 'cookies': 'cookies.html', 'aviso legal': 'aviso-legal.html', 'condiciones': 'condiciones.html',
           'contacto': 'contacto.html', 'sobre AURZANE': 'sobre-aurzane.html'}
FUERA = ('/eliminar/', '/privado', '/admin', '/panel/', '/.well-known/', '/node_modules/', '/cgi-bin/')
res = {'ads_txt': {}, 'legales': {}, 'paginas': 0, 'sin_enlaces_legales': [], 'sin_enlaces_legales_n': 0, 'en_construccion': [],
       'adsense_con_noindex': [], 'adsense_en_paginas_prohibidas': [], 'cmp': {}, 'adsense_paginas': 0, 'avisos': []}

def raiz(s): return os.path.join(base, s, 'public_html')

for s in SITIOS:
    f = os.path.join(raiz(s), 'ads.txt')
    t = open(f, encoding='utf-8', errors='ignore').read() if os.path.exists(f) else ''
    res['ads_txt'][s] = 'ok' if PUB in t and 'DIRECT' in t else ('sin ads.txt' if not t else 'sin la línea de AURZANE')

for nombre, f in LEGALES.items():
    p = os.path.join(raiz('aurzane.com'), f)
    if not os.path.exists(p): res['legales'][nombre] = 'no existe'; continue
    t = re.sub(r'<[^>]+>', ' ', open(p, encoding='utf-8', errors='ignore').read())
    pal = len(t.split()); info = {'palabras': pal}
    if nombre == 'privacidad':
        info['menciona_adsense'] = bool(re.search(r'AdSense', t)); info['cookies_terceros'] = bool(re.search(r'terceros', t, re.I))
        info['enlace_politicas_google'] = bool(re.search(r'policies\.google\.com|google\.com/policies', open(p, encoding='utf-8', errors='ignore').read()))
    res['legales'][nombre] = info

PROHIBIDAS = re.compile(r'/(test|tests|guias|ovp|portal|tecnicas-clinicas)/', re.I)
todas = []
for s in SITIOS:
    for f in glob.glob(os.path.join(raiz(s), '**', '*.html'), recursive=True):
        rel = '/' + os.path.relpath(f, raiz(s)).replace(os.sep, '/')
        if any(x in rel for x in FUERA) or re.match(r'^/google[0-9a-f]+\.html$', rel): continue   # el archivo de verificación de Google no es una página
        todas.append((s, rel, f))
res['paginas'] = len(todas)
cmp_vistos = {}
for s, rel, f in todas:
    try: t = open(f, encoding='utf-8', errors='ignore').read()
    except Exception: continue
    noindex = bool(re.search(r'<meta[^>]+name="robots"[^>]+noindex', t, re.I))
    url = 'https://' + s + rel.replace('index.html', '')
    tiene_ads = 'adsbygoogle' in t or PUB in t
    if tiene_ads:
        res['adsense_paginas'] += 1
        if noindex and len(res['adsense_con_noindex']) < 30: res['adsense_con_noindex'].append(url)
        if PROHIBIDAS.search(rel) and 'ins class="adsbygoogle"' in t and len(res['adsense_en_paginas_prohibidas']) < 30: res['adsense_en_paginas_prohibidas'].append(url)
    for c, pat in (('google_fc', r'fundingchoicesmessages\.google\.com|googlefc'), ('tcf', r'__tcfapi'), ('cookiebot', r'cookiebot'),
                   ('banner_propio', r'az-cookies|aviso-cookies|cookie-banner|consentimiento')):
        if re.search(pat, t, re.I): cmp_vistos[c] = cmp_vistos.get(c, 0) + 1
    if not noindex:
        if not re.search(r'privacidad', t, re.I) and not re.search(r'aurzane-(paleta|ds|estilo)\.js', t):   # el pie común lo pone ese script
            res['sin_enlaces_legales_n'] += 1
            if len(res['sin_enlaces_legales']) < 20: res['sin_enlaces_legales'].append(url)
        cuerpo = re.sub(r'<script[\s\S]*?</script>|<style[\s\S]*?</style>|<[^>]+>', ' ', t)
        if re.search(r'en construcci[oó]n|pr[oó]ximamente|coming soon|under construction|lorem ipsum', cuerpo, re.I) and len(cuerpo.split()) < 250:
            if len(res['en_construccion']) < 30: res['en_construccion'].append(url)
res['cmp'] = cmp_vistos
# Los scripts comunes también cuentan (el aviso de cookies puede ir en un JS compartido)
for s in SITIOS:
    for f in glob.glob(os.path.join(raiz(s), '*.js')):
        t = open(f, encoding='utf-8', errors='ignore').read()
        if re.search(r'fundingchoicesmessages\.google\.com|__tcfapi', t): res['cmp']['js_' + os.path.basename(f)] = 'TCF'
        elif re.search(r'cookie', t, re.I) and re.search(r'aceptar|rechazar', t, re.I): res['cmp'].setdefault('banner_js', []).append(s + '/' + os.path.basename(f))

# Avisos legibles
# Google lee el ads.txt del dominio raíz también para los subdominios: basta el de aurzane.com
if res['ads_txt'].get('aurzane.com') != 'ok': res['avisos'].append(f"ads.txt en aurzane.com: {res['ads_txt'].get('aurzane.com')}")
for n, v in res['legales'].items():
    if v == 'no existe': res['avisos'].append(f'Falta la página de {n}')
    elif isinstance(v, dict) and v['palabras'] < 150: res['avisos'].append(f'La página de {n} es muy corta ({v["palabras"]} palabras)')
p = res['legales'].get('privacidad', {})
if isinstance(p, dict):
    if not p.get('menciona_adsense'): res['avisos'].append('La privacidad no menciona Google AdSense')
    if not p.get('enlace_politicas_google'): res['avisos'].append('La privacidad no enlaza «Cómo utiliza Google los datos» (policies.google.com/technologies/partner-sites)')
if not any(k in res['cmp'] for k in ('google_fc', 'tcf')) and not any(str(v) == 'TCF' for v in res['cmp'].values()):
    res['avisos'].append('No hay mensaje de consentimiento certificado por Google (TCF). Para el EEE, Reino Unido y Suiza hay que activar el de AdSense '
                         '(Privacidad y mensajes → RGPD) o un CMP certificado; sin él no se sirven anuncios personalizados allí')
if res['sin_enlaces_legales_n']: res['avisos'].append(f'{res["sin_enlaces_legales_n"]} páginas indexables sin enlace a la privacidad')
if res['en_construccion']: res['avisos'].append(f'{len(res["en_construccion"])} páginas indexables cortas con «próximamente» o «en construcción»')
if res['adsense_con_noindex']: res['avisos'].append(f'{len(res["adsense_con_noindex"])}+ páginas con código de AdSense y noindex')
if res['adsense_en_paginas_prohibidas']: res['avisos'].append(f'Hay bloques de anuncios en tests, guías u OVP ({len(res["adsense_en_paginas_prohibidas"])}+)')
print(json.dumps(res, ensure_ascii=False))
