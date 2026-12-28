# -*- coding: utf-8 -*-
"""AURZANE AI Manager · fase 2 (todo gratis).
Revisa el ecosistema, arregla solo lo seguro, anuncia las novedades y deja un informe para el panel (aurzane.com/ai/).
Lo ejecuta .github/workflows/ai-manager.yml cada 6 horas (la medición de PageSpeed, una vez al día).
Entradas por entorno: GITHUB_TOKEN, GITHUB_REPOSITORY, SSH (orden ssh lista), SG_DEST (usuario@host), TELEGRAM_TOKEN, DIARIO=1.
Salidas: /tmp/ai/informe.json, /tmp/ai/novedades/ (página y RSS), ai/historial.json y ai/urls.json en el repositorio."""
import json, os, re, ssl, socket, time, datetime, subprocess, urllib.request, urllib.parse, html, gzip, collections, csv, hashlib

D = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(D)
OUT = '/tmp/ai'; os.makedirs(OUT + '/novedades', exist_ok=True)
AHORA = datetime.datetime.now(datetime.timezone.utc); HOY = AHORA.date().isoformat()
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36 AurzaneAIManager/1.0'
HOSTS = ['aurzane.com', 'mind.aurzane.com', 'nexus.aurzane.com', 'live.aurzane.com', 'learn.aurzane.com', 'build.aurzane.com', 'ovp.aurzane.com']
CLAVE = ['https://aurzane.com/', 'https://mind.aurzane.com/', 'https://mind.aurzane.com/ejercicios/', 'https://mind.aurzane.com/test-de-ansiedad/',
         'https://nexus.aurzane.com/universidades/', 'https://nexus.aurzane.com/universidades/que-puedo-estudiar/', 'https://nexus.aurzane.com/calculadora-nota-pau/',
         'https://live.aurzane.com/', 'https://live.aurzane.com/calculadora-imc/', 'https://learn.aurzane.com/', 'https://build.aurzane.com/', 'https://ovp.aurzane.com/',
         'https://aurzane.com/biblioteca/', 'https://aurzane.com/privacidad.html']
COMPARTIDOS = ['https://aurzane.com/aurzane-paleta.js', 'https://aurzane.com/aurzane-idiomas.js', 'https://aurzane.com/aurzane-id.js']
SSH = os.environ.get('SSH', ''); DEST = os.environ.get('SG_DEST', '')
problemas, acciones = [], []
ESTADO = json.load(open(os.path.join(D, 'estado.json'), encoding='utf-8')) if os.path.exists(os.path.join(D, 'estado.json')) else {}
DIARIO = os.environ.get('DIARIO') == '1' or (ESTADO.get('diario') != HOY and AHORA.hour >= 6)

def aviso(nivel, texto, tipo='', dato=''):
    problemas.append({'nivel': nivel, 'texto': texto, 'tipo': tipo, 'dato': dato, 'clave': hashlib.md5((tipo + '|' + str(dato) + '|' + ('' if tipo else texto)).encode()).hexdigest()[:10]})
    print('::notice title=AI::' + nivel + ' · ' + texto)
def leer(n, d):
    try: return json.load(open(os.path.join(D, n), encoding='utf-8'))
    except Exception: return d
def guardar(n, v): json.dump(v, open(os.path.join(D, n), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
def _get_directo(url, cab=None, t=30, datos=None, metodo=None):
    h = {'User-Agent': UA}; h.update(cab or {})
    req = urllib.request.Request(url, headers=h, data=datos, method=metodo)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=t) as r:
            b = r.read()
            if r.headers.get('Content-Encoding') == 'gzip': b = gzip.decompress(b)
            return r.status, b, int((time.time() - t0) * 1000), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read() if e.fp else b'', int((time.time() - t0) * 1000), e.headers
    except Exception as e:
        return 'ERR ' + str(e)[:80], b'', int((time.time() - t0) * 1000), {}
class _Cab(dict):
    def get(self, k, d=None): return dict.get(self, k.lower(), d)
CAPTCHA = {'n': 0, 'servidor_ok': 0}
def get(url, cab=None, t=30, datos=None, metodo=None):
    """Como _get_directo, pero si SiteGround responde con su verificación anti-robots (202 sgcaptcha) a GitHub,
    vuelve a comprobar la página desde el propio servidor por SSH, para no confundir el filtro con una caída."""
    r = _get_directo(url, cab, t, datos, metodo)
    if r[0] == 202 and b'sgcaptcha' in r[1][:3000] and datos is None and re.match(r'^https://([a-z0-9-]+\.)?aurzane\.com/', url) and SSH and DEST:
        CAPTCHA['n'] += 1
        try:
            t0 = time.time()
            o = subprocess.run(SSH.split() + [DEST, "curl -s -i -m 30 --compressed -A " + json.dumps(UA) + " " + json.dumps(url)], capture_output=True, timeout=60).stdout
            ms = int((time.time() - t0) * 1000)
            cabeza, _, cuerpo = o.partition(b'\r\n\r\n')
            lineas = cabeza.decode('latin-1').split('\r\n')
            st = int(lineas[0].split()[1]) if lineas and len(lineas[0].split()) > 1 else 'ERR'
            hd = _Cab((l.split(':', 1)[0].strip().lower(), l.split(':', 1)[1].strip()) for l in lineas[1:] if ':' in l)
            if st == 200 and b'sgcaptcha' not in cuerpo[:3000]: CAPTCHA['servidor_ok'] += 1
            return st, cuerpo, ms, hd
        except Exception: return r
    return r
def remoto(orden):
    if not SSH or not DEST: return ''
    try: return subprocess.run(SSH.split() + [DEST, orden], capture_output=True, text=True, timeout=120).stdout
    except Exception as e: return ''

# ---------- 1. Sitios: respuesta y certificado ----------
def dias_ssl(host):
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((host, 443), timeout=15) as s, ctx.wrap_socket(s, server_hostname=host) as c:
            fin = datetime.datetime.strptime(c.getpeercert()['notAfter'], '%b %d %H:%M:%S %Y %Z')
            return (fin - datetime.datetime.utcnow()).days
    except Exception: return None
sitios = []
for h in HOSTS:
    st, b, ms, _ = get('https://' + h + '/')
    d = dias_ssl(h)
    nivel = 'ok' if st == 200 and ms < 3000 and (d or 0) > 14 else ('mal' if st != 200 or (d is not None and d < 7) else 'medio')
    sitios.append({'host': h, 'codigo': st, 'ms': ms, 'ssl_dias': d, 'nivel': nivel})
    if st != 200: aviso('mal', f'{h} no responde bien ({st}).', 'sitio_caido', h)
    elif ms >= 3000: aviso('medio', f'{h} tarda {ms} ms en responder.', 'sitio_lento', h)
    if d is not None and d < 14: aviso('mal' if d < 7 else 'medio', f'El certificado de {h} caduca en {d} días.', 'ssl', h)

# ---------- 2. Páginas clave ----------
paginas = []
for u in CLAVE:
    st, b, ms, _ = get(u)
    txt = b.decode('utf-8', 'replace')
    falta = [] if st != 200 else [x for x, ok in (('título', '<title>' in txt), ('descripción', 'name="description"' in txt)) if not ok]
    nivel = 'ok' if st == 200 and not falta else ('mal' if st != 200 else 'medio')
    paginas.append({'url': u, 'codigo': st, 'ms': ms, 'nivel': nivel})
    if st != 200: aviso('mal', f'La página {u} devuelve {st}.', 'pagina_error', u)
    elif falta: aviso('medio', f'A {u} le falta: {", ".join(falta)}.', 'pagina_seo', u)

# ---------- 3. Scripts compartidos: si la caché sirve una versión vieja, se vacía ----------
viejos = []
for u in COMPARTIDOS:
    a = get(u, {'Accept-Encoding': 'identity'}); b = get(u, {'Accept-Encoding': 'gzip'})
    if a[0] == 200 and b[0] == 200 and a[1] != b[1]: viejos.append(u)
    elif a[0] != 200: aviso('mal', f'El script compartido {u} no carga ({a[0]}).', 'script_caido', u)
if viejos:
    r = remoto('site-tools-client domain-all update id=aurzane.com flush_cache=1')
    acciones.append(f'Vacié la caché de aurzane.com: servía una versión antigua de {", ".join(x.rsplit("/", 1)[1] for x in viejos)}.' + ('' if 'OK' in r else ' (sin confirmación del servidor)'))

# Lecciones de errores de JavaScript (18/11/2026): qué significan y cómo se arreglaron. La IA las usa para diagnosticar
# errores parecidos y las muestra en el panel junto al error. Para añadir una: patrón (regex), causa y arreglo.
LECCIONES_JS = [
    (r'supabase-js ya est[eé] cargado|crearClienteAurzaneID is not defined',
     'La librería de cuentas (supabase-js, desde un CDN) no llegó: bloqueador de anuncios, red lenta o CDN caída.',
     'aurzane-id.js ya no rompe la página: devuelve un cliente «sin conexión» (parche ai/parches/errores_js.py). Si vuelve a salir en una página, comprueba que carga supabase-js ANTES de /aurzane-id.js.'),
    (r'(d\.body|document\.body)[^a-z]*(is null|null is not an object|reading .(appendChild|insertBefore))|Cannot read properties of null \(reading .(appendChild|insertBefore)',
     'Un script común intentó pintar antes de que existiera el cuerpo de la página (se cargó en la cabecera o la página redirigía con JavaScript).',
     'Mover la redirección al servidor (.htaccess, como leer.html?libro=) o cargar el script con defer al final del body; los scripts comunes deben esperar a DOMContentLoaded si document.body es null.'),
    (r"Unexpected token '?'?$|Unexpected token '|Invalid or unexpected token",
     'El navegador recibió un archivo cortado o una versión vieja guardada en caché (suele pasar justo después de un despliegue).',
     'Si el archivo cambió después del error, ya está resuelto (versiones con huella en ai/parches/versiones.py). Si sigue saliendo, pasa node --check al archivo o al script de la página.'),
    (r'\.catch is not a function',
     'Las consultas de Supabase devuelven un objeto «thenable» sin .catch.',
     'Envolver la consulta en Promise.resolve(consulta).then(ok, error) en vez de usar .catch (como en mi-como-voy.js).'),
    (r"reading 'classList'|reading .classList",
     'El código buscó un elemento que la página no tiene (por ejemplo, una sección del menú sin contenido).',
     'Comprobar que getElementById devuelve algo antes de usarlo (admin.html ya lo hace desde el 16/11/2026).'),
    # Lecciones del 18/11/2026 (pruebas funcionales con 53 avisos a la vez)
    (r"Access to font at .*blocked by CORS|No 'Access-Control-Allow-Origin' header",
     'Las fuentes propias viven en aurzane.com/fuentes/ y los subdominios (mind, live, nexus...) las piden desde otro origen. La CDN de SiteGround guardó copias de las fuentes de antes de poner la cabecera que lo permite.',
     'aurzane.com/public_html/fuentes/.htaccess ya pone «Access-Control-Allow-Origin: *» (desde el 17/11/2026). Si vuelve a salir: comprobar la cabecera con curl -I -H "Origin: https://mind.aurzane.com" a la fuente y vaciar la caché (acción vaciar_cache, que también purga la CDN). Si la cabecera ya está, el aviso es de una copia vieja y se resuelve solo; no hace falta tocar las páginas. Las fuentes no rompen nada: si fallan, la página usa la letra del sistema.'),
    (r'Failed to load resource: net::ERR_(FAILED|ABORTED|BLOCKED_BY_CLIENT)',
     'Un archivo se cortó antes de llegar. El 19/11/2026 fue el propio navegador de pruebas: bloqueaba los anuncios de AdSense cortando la descarga (para no generar impresiones falsas) y eso dejaba este aviso en todas las páginas, aunque funcionaban.',
     'Las pruebas ya responden a los anuncios con un archivo vacío en vez de cortarlos. Si vuelve a salir: abrir la página con «Diagnóstico de páginas» para ver QUÉ archivo falla (sale en las líneas RED). Si es de Google (anuncios, analítica) o la página hace su función, no es un fallo; si es un archivo nuestro, revisar que exista en el servidor.'),
    (r'No aparecen las preguntas del test|No aparece la guía del ejercicio|El portal carga vacío o sin botones',
     'Casi siempre es la verificación anti-robots de SiteGround: el navegador de pruebas la pasa, pero la página se recarga y se mira antes de que el JavaScript pinte las preguntas, la guía o el formulario.',
     'Las pruebas ahora repiten cada página que falla, con más espera tras la verificación (ai/pruebas.js), y solo avisan si falla dos veces. Si aun así falla, abrir la página con el flujo «Diagnóstico de páginas» (ai/diag/urls.txt): muestra cuántas preguntas hay y todos los errores de consola y de red.'),
    # Lecciones del 06/12/2026 (revisión de todos los errores del panel con Adrián)
    (r'k\.indexOf is not a function',
     'El buscador de universidades guardaba el texto normalizado de cada carrera en la posición 3 de la fila, que es la nota de corte (un número); al buscar, intentaba usar ese número como texto.',
     'Corregido el 06/12/2026 en univ/gen/univ.js: el texto normalizado se guarda aparte (c._n) y la nota no se toca. Si vuelve a salir, buscar en univ.js otros usos de c[3] como texto.'),
    (r'Promise\.withResolvers is not a function|t\.at is not a function|pdf(\.worker)?\.min\.mjs',
     'El lector de libros usa pdf.js 4, que necesita un navegador moderno; en iPhone o iPad antiguos (iOS anterior a 15.4) no arranca.',
     'El lector ya lo resuelve solo: si pdf.js no arranca, ofrece abrir o descargar el PDF (falloLector en leer.js). Desde el 06/12/2026 además carga la versión «legacy» de pdf.js, que funciona hasta iOS 15.4. No hay que hacer nada más.'),
    (r'fbq is not defined',
     'El píxel de Meta (Facebook) no cargó porque el visitante usa un bloqueador de anuncios o rechazó las cookies.',
     'No rompe nada: la página funciona igual. No hay que hacer nada.'),
    (r'ethereum|\bs?w?xbrowser\b|swbrowser|onSystemThemeChanged|__gCrWeb|webkit\.messageHandlers|chrome-extension://|moz-extension://|safari-extension://|instantSearchSDKJSBridge|zaloJSV2',
     'No es un fallo de AURZANE: lo provoca una extensión o la app del navegador del visitante (monederos de criptomonedas, temas oscuros, navegadores de Facebook, Instagram o de móviles Xiaomi y similares, que inyectan «xbrowser»).',
     'No hay nada que arreglar. La IA ya no los cuenta como errores ni avisa por ellos.'),
    (r'Importing a module script is canceled|^Load failed$|AbortError|The operation was aborted|NetworkError when attempting to fetch',
     'El visitante cerró la página o perdió la conexión mientras se descargaba un archivo.',
     'No hay nada que arreglar salvo que se repita mucho en la misma página: entonces revisar que el archivo exista y no pese demasiado.'),
]
# Errores que no son de AURZANE (extensiones, navegadores de apps, páginas cerradas a medias): no cuentan ni generan avisos.
RUIDO_JS = r'fbq is not defined|ethereum|xbrowser|swbrowser|onSystemThemeChanged|__gCrWeb|webkit\.messageHandlers|chrome-extension://|moz-extension://|safari-extension://|instantSearchSDKJSBridge|zaloJSV2|Importing a module script is canceled|^Load failed$|AbortError|The operation was aborted|^Script error\.?$'
def leccion_js(m):
    for pat, causa, arreglo in LECCIONES_JS:
        if re.search(pat, m or '', re.I): return {'causa': causa, 'arreglo': arreglo}
    return None


# ---------- 4. Errores de JavaScript de los visitantes ----------
errores = {'total_24h': 0, 'paginas_24h': 0, 'top': [], 'lecciones': [[p_, c_, a_] for p_, c_, a_ in LECCIONES_JS], 'ruido': RUIDO_JS}
log = remoto('tail -n 3000 www/aurzane.com/privado-ai/errores.log 2>/dev/null')
if log:
    corte = (AHORA - datetime.timedelta(hours=24)).strftime('%Y-%m-%d %H:%M:%S')
    filas = [l.split('\t') for l in log.splitlines() if l.count('\t') >= 6]
    rec = [f for f in filas if f[0] >= corte and f[-1] != 'bot' and not re.search(RUIDO_JS, f[4] + ' ' + f[5], re.I)]
    errores['total_24h'] = len(rec); errores['paginas_24h'] = len({f[1] + f[2] for f in rec})
    c = collections.Counter((f[4], f[5], f[1] + f[2]) for f in rec)
    # Lección del 18/11/2026: si el archivo que falla se cambió DESPUÉS del último error, el error ya está corregido
    # (o el navegador usaba una versión vieja). No se avisa de nuevo; queda en «corregidos» para que se vea.
    ultimo = {}
    for f in rec: ultimo[(f[4], f[5], f[1] + f[2])] = max(ultimo.get((f[4], f[5], f[1] + f[2]), ''), f[0])
    def ruta_srv(u):
        m_ = re.search(r'https?://[^\s)]+', u or '')
        if not m_: return None
        x = urllib.parse.urlparse(re.sub(r':\d+(:\d+)?$', '', m_.group(0)))
        if not (x.hostname or '').endswith('aurzane.com'): return None
        pth = x.path if not x.path.endswith('/') else x.path + 'index.html'
        return f'www/{x.hostname}/public_html{pth}'
    rutas = sorted({r for (_, s_, _) in c for r in [ruta_srv(s_)] if r and re.fullmatch(r'[\w./-]+', r)})
    mt = {}
    if rutas:
        for l_ in (remoto('stat -c "%Y %n" ' + ' '.join(rutas) + ' 2>/dev/null') or '').splitlines():
            t_, _, n_ = l_.partition(' '); mt[n_] = datetime.datetime.utcfromtimestamp(int(t_)).strftime('%Y-%m-%d %H:%M:%S') if t_.isdigit() else ''
    errores['corregidos'] = []
    for k in list(c):
        r_ = ruta_srv(k[1])
        if r_ and mt.get(r_) and mt[r_] > ultimo[k]:
            if mt[r_] >= (AHORA - datetime.timedelta(hours=24)).strftime('%Y-%m-%d %H:%M:%S'):   # 19/11/2026: lo resuelto se ve 24 h y luego sale del panel
                errores['corregidos'].append({'mensaje': k[0], 'archivo': k[1], 'pagina': k[2], 'veces': c[k], 'cambiado': mt[r_]})
            del c[k]
    errores['lecciones'] = [[p_, c_, a_] for p_, c_, a_ in LECCIONES_JS]; errores['ruido'] = RUIDO_JS   # el panel las aplica a todos los errores, no solo a los 10 primeros
    errores['top'] = [{'mensaje': m, 'archivo': s, 'pagina': p, 'veces': n, 'leccion': leccion_js(m)} for (m, s, p), n in c.most_common(10)]
    for (m, s, p), n in c.most_common(3):
        if n >= 5: aviso('medio', f'Error repetido {n} veces en {p}: {m[:120]}', 'js_error', json.dumps([m[:300], s, p]))

# ---------- 5. Automatizaciones (GitHub Actions): fallos y reintento automático ----------
autos = []
GT, REPO = os.environ.get('GITHUB_TOKEN', ''), os.environ.get('GITHUB_REPOSITORY', '')
if GT and REPO:
    cab = {'Authorization': 'Bearer ' + GT, 'Accept': 'application/vnd.github+json'}
    desde = (AHORA - datetime.timedelta(hours=24)).strftime('%Y-%m-%dT%H:%M:%SZ')
    st, b, _, _ = get(f'https://api.github.com/repos/{REPO}/actions/runs?per_page=100&created=%3E{desde}', cab)
    runs = json.loads(b or b'{}').get('workflow_runs', []) if st == 200 else []
    por = collections.defaultdict(list)
    for r in runs: por[r['name']].append(r)
    for nombre, rs in sorted(por.items()):
        hechos = [r for r in rs if r['status'] == 'completed']
        mal = [r for r in hechos if r['conclusion'] == 'failure']
        ult = hechos[0] if hechos else None
        nivel = 'ok' if not mal else ('medio' if ult and ult['conclusion'] == 'success' else 'mal')
        autos.append({'nombre': nombre, 'nivel': nivel, 'detalle': f'{len(hechos)} ejecuciones, {len(mal)} fallidas'})
        if ult and ult['conclusion'] == 'failure':
            if ult.get('run_attempt', 1) == 1 and 'AI Manager' not in nombre:
                s2, _, _, _ = get(f'https://api.github.com/repos/{REPO}/actions/runs/{ult["id"]}/rerun-failed-jobs', cab, datos=b'', metodo='POST')
                acciones.append(f'Reintenté «{nombre}», que había fallado' + (' (en marcha).' if s2 in (201, 204) else f' (no se pudo: {s2}).'))
            else:
                aviso('mal', f'La automatización «{nombre}» falla y el reintento no lo arregló.', 'automatizacion', nombre)

# ---------- 6. Enlaces rotos (revisión semanal) ----------
enl = leer('../enlaces/informe.json', {})
rotos = enl.get('rotos', []) if isinstance(enl, dict) else []
enlaces = {'rotos': len(rotos), 'revisadas': enl.get('revisadas', 0) if isinstance(enl, dict) else 0,
           'ejemplos': [(r.get('url') if isinstance(r, dict) else str(r))[:140] for r in rotos[:5]]}
if len(rotos) > 0: aviso('medio', f'Hay {len(rotos)} enlaces rotos en la última revisión semanal.', 'enlaces_rotos', 'todos')

# ---------- 7. Redes sociales ----------
mk = {'ok_24h': 0, 'fallos_24h': 0, 'por_red': {}}
try:
    ayer = (AHORA - datetime.timedelta(days=1)).date().isoformat()
    for f in csv.reader(open(os.path.join(RAIZ, 'marketing', 'registro.csv'), encoding='utf-8')):
        if len(f) < 5 or f[0] < ayer: continue
        r = mk['por_red'].setdefault(f[2], {'ok': 0, 'fallos': 0})
        if f[4] in ('ok', 'feed'): r['ok'] += 1; mk['ok_24h'] += 1
        else: r['fallos'] += 1; mk['fallos_24h'] += 1; r['ultimo_error'] = ','.join(f[5:])[:300]; r['ultimo_fallo'] = max(r.get('ultimo_fallo', ''), f[0])
    # errores conocidos de las redes: la IA explica qué pasa y qué hacer en lugar de reintentar a ciegas
    CONOCIDOS = [(r'API access blocked|account.*(restricted|disabled)|unusual activity', 'Meta ha bloqueado el acceso de la app por "actividad inusual". Solo se arregla a mano: entra en developers.facebook.com con tu cuenta, pulsa "Confirmar cuenta" y completa la verificación. Mientras tanto Instagram y Facebook quedan en pausa para no empeorarlo.'),
                 (r'Error validating access token|Session has expired|invalid_grant|token.*expired', 'El permiso de la red ha caducado. Hay que volver a conectar la cuenta (renovar el token).'),
                 (r'unaudited_client_can_only_post_to_private', 'TikTok aún no ha aprobado la app: los vídeos van como borrador a tu bandeja.'),
                 (r'rate limit|Too Many|429', 'La red ha limitado las publicaciones por exceso de envíos; se reanuda sola.')]
    verif = leer('../marketing/verificacion.json', {})
    for red, v in mk['por_red'].items():
        # si una comprobación posterior a los fallos dice que la red ya funciona, no se avisa: se confirmará con la próxima publicación
        if v['fallos'] and not v['ok'] and str((verif.get('redes') or {}).get(red, '')).startswith('ok') and verif.get('fecha', '') >= v.get('ultimo_fallo', ''):
            print(f'::notice title=AI::{red}: falló en las últimas 24 h pero la comprobación posterior dice que ya funciona; sin aviso')
            continue
        if v['fallos'] and not v['ok']:
            causa = next((t for pat, t in CONOCIDOS if re.search(pat, v.get('ultimo_error', ''), re.I)), '')
            # con causa conocida que solo se arregla a mano, la IA no reintenta (empeoraría el bloqueo): solo te avisa con los pasos
            aviso('mal', f'{red}: todas las publicaciones de las últimas 24 h han fallado.' + (f' {causa}' if causa else f' Último error: {v.get("ultimo_error", "")[:120]}'), 'red_manual' if causa and 'a mano' in causa or 'volver a conectar' in causa else 'red_fallos', red)
except Exception as e: print('marketing', e)

def ficha_meta(b):
    """Imagen, resumen y título completo de una página (etiquetas og:), tal cual los publica la propia página."""
    t = b.decode('utf-8', 'replace') if isinstance(b, (bytes, bytearray)) else (b or '')
    def og(p):
        m = re.search(r'<meta[^>]+(?:property|name)=["\']' + p + r'["\'][^>]+content=["\']([^"\']*)', t) or re.search(r'<meta[^>]+content=["\']([^"\']*)["\'][^>]+(?:property|name)=["\']' + p + r'["\']', t)
        return html.unescape(m.group(1)).strip() if m else ''
    img = og('og:image')
    return {'img': img if img.startswith('https://') else '', 'desc': og('og:description') or og('description'), 'titulo_completo': og('og:title').split(' | ')[0]}

# ---------- 8. Novedades: páginas nuevas del sitemap, anunciadas solas ----------
urls_prev = set(leer('urls.json', []))
st, b, _, _ = get('https://aurzane.com/sitemap.xml')
urls = re.findall(r'<loc>([^<]+)</loc>', b.decode('utf-8', 'replace')) if st == 200 else []
nov = leer('novedades.json', [])
if urls and urls_prev:
    for u in [u for u in urls if u not in urls_prev][:40]:
        s2, b2, _, _ = get(u)
        m = re.search(r'<title>([^<]+)</title>', b2.decode('utf-8', 'replace'))
        t = html.unescape(m.group(1)).split(' | ')[0].strip() if m else u
        nov.insert(0, dict({'fecha': HOY, 'url': u, 'titulo': t}, **ficha_meta(b2)))
if urls: guardar('urls.json', sorted(set(urls)))
# 22/11/2026 (rediseño v4): cada novedad guarda su imagen, resumen y título completo (og:*) para mostrarse como tarjeta.
# Las antiguas se completan poco a poco (12 por ejecución) sin inventar nada: si la página no tiene imagen, la tarjeta va sin foto.
for n in [x for x in nov if 'img' not in x][:12]:
    try:
        s2, b2, _, _ = get(n['url'])
        if s2 == 200: n.update(ficha_meta(b2))
        else: n['img'] = ''
    except Exception: n['img'] = ''
nov = nov[:120]; guardar('novedades.json', nov)
def pagina_novedades():
    MUNDO = lambda u: (urllib.parse.urlparse(u).hostname.split('.')[0] if urllib.parse.urlparse(u).hostname != 'aurzane.com' else 'aurzane')
    TIPOS = [('Estudio reciente', 'estudio', 'Estudios'), ('Artículo', 'articulo', 'Artículos'), ('Libro abierto', 'libro', 'Libros')]
    def tipo(n):
        t = n.get('titulo', '')
        for pre, k, _ in TIPOS:
            if t.startswith(pre + ':'): return k, pre, t[len(pre) + 1:].strip()
        if re.search(r'/(test-|teste-|en/|pt/)', n['url']) or re.search(r'\btest\b|\bteste\b', t, re.I): return 'test', 'Test', t
        if re.search(r'calculadora|/calculadora-', n['url'] + t, re.I): return 'herramienta', 'Herramienta', t
        return 'pagina', 'Página', t
    def dia(f):
        d = datetime.date.fromisoformat(f); hoy = datetime.date.fromisoformat(HOY)
        if d == hoy: return 'Hoy'
        if d == hoy - datetime.timedelta(days=1): return 'Ayer'
        M = ['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre']
        return f'{d.day} de {M[d.month - 1]}'
    grupos, orden = {}, []
    for n in nov[:90]:
        if n['fecha'] not in grupos: grupos[n['fecha']] = []; orden.append(n['fecha'])
        grupos[n['fecha']].append(n)
    cuenta = {}
    bloques = ''
    FT = [(r'ansiedad|anxiety|p[áa]nico|worry', '1505142468610-359e7d316be0'), (r'estr[ée]s|stress|burnout', '1541199249251-f713e6145474'), (r'depresi|depress|[áa]nimo|mood', '1529665253569-6d01c0eaf7b6'),
          (r'sue[ñn]o|insomn|sleep', '1541781774459-bb2af2f05b55'), (r'h[áa]bito|aliment|nutri|ejercicio|exercise|diet', '1490645935967-10de6ba17061'), (r'autoestima|personalidad|personality|self', '1517841905240-472988babdf9'),
          (r'pareja|relaci|famil|amistad|couple|family', '1544027993-37dbfe43562a'), (r'soledad|lonel|isolat', '1512438248247-f0f2a5a8b7f0'), (r'duelo|p[ée]rdida|muerte|grief|resilien|trauma', '1466692476868-aef1dfb1e735'),
          (r'bienestar|felicidad|mindful|well-?being|calma', '1506126613408-eca07ce68773'), (r'carrera|universidad|vocaci|universit|career', '1541339907198-e08756dedf3f'),
          (r'aprend|estudi|educa|learn|student|school|tdah|adhd', '1434030216411-0b793f4b4173'), (r'hipoteca|vivienda|dinero|inter[ée]s|ahorro|finan', '1579621970563-ebec7560ff3e'), (r'cerebro|brain|neuro', '1559757175-5700dde675bc')]
    FK = {'libro': '1532012197267-da84d127e765', 'estudio': '1481627834876-b7833e8f5570', 'test': '1517841905240-472988babdf9', 'herramienta': '1579621970563-ebec7560ff3e'}
    import sys as _s; _s.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from banco_fotos import foto_banco, nueva_pagina
    nueva_pagina()
    def foto_nv(t, k, m):   # foto del catálogo según el tema, sin repetir en la página
        return foto_banco((t or '') + ' ' + (k or ''), m if m in ('mind', 'nexus', 'live', 'learn', 'build') else 'general', 480)
    for f in orden:
        tarjetas = ''
        for n in grupos[f]:
            k, etiqueta, tit = tipo(n); cuenta[k] = cuenta.get(k, 0) + 1
            tit = html.escape(n.get('titulo_completo') or tit)
            if n.get('titulo_completo'): tit = html.escape(re.sub(r'^(Estudio reciente|Artículo|Libro abierto):\s*', '', n['titulo_completo']))
            m = MUNDO(n['url'])
            # sin imagen propia todavía: foto real de Unsplash según el tema (nunca una imagen creada); la propia la sustituye cuando llega
            img_n = n.get('img') or foto_nv(n.get('titulo_completo') or tit, k, m)
            foto = f'<span class="nv-img"><img src="{html.escape(img_n)}" alt="" loading="lazy" width="480" height="300"></span>'
            res = f'<span class="nv-res">{html.escape(n["desc"][:170])}</span>' if n.get('desc') else ''
            tarjetas += (f'<li data-tipo="{k}"><a class="nv-c{"" if foto else " sin-foto"}" href="{html.escape(n["url"])}" style="--c:var(--m-{m})">{foto}'
                         f'<span class="nv-t"><span class="nv-tag"><i></i>{etiqueta} · {"AURZANE" if m == "aurzane" else m.upper()}</span><b>{tit}</b>{res}</span></a></li>')
        bloques += f'<section class="nv-dia"><h2><time datetime="{f}">{dia(f)}</time><span>{len(grupos[f])} {"novedad" if len(grupos[f]) == 1 else "novedades"}</span></h2><ul class="nv-g">{tarjetas}</ul></section>'
    chips = '<button type="button" class="on" data-f="">Todo</button>' + ''.join(f'<button type="button" data-f="{k}">{nom}</button>' for k, nom in [('estudio','Estudios'),('articulo','Artículos'),('libro','Libros'),('test','Tests'),('herramienta','Herramientas'),('pagina','Páginas')] if cuenta.get(k))
    vacio = '' if nov else '<p class="nv-vacio">Muy pronto verás aquí todo lo nuevo de AURZANE.</p>'
    pag = f"""<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<script src="https://aurzane.com/aurzane-paleta.js"></script>
<title>Novedades de AURZANE: tests, herramientas y contenidos nuevos</title>
<meta name="description" content="Todo lo nuevo de AURZANE: tests, calculadoras, ejercicios guiados, cursos, libros y artículos, actualizado automáticamente.">
<link rel="canonical" href="https://aurzane.com/novedades/"><link rel="alternate" type="application/rss+xml" title="Novedades de AURZANE" href="https://aurzane.com/novedades/feed.xml">
<style>
:root{{--bg:#F6F5F0;--sup:#FFFFFF;--tinta:#252724;--tinta-2:#5E605A;--linea:rgba(37,39,36,.12);--verde:#183D32;--hondo:#12251F;--champ:#C7B99B;--salvia:#EAEFEA;
 --m-aurzane:#8C7A52;--m-mind:#6A55C2;--m-nexus:#3E63B8;--m-live:#B2563A;--m-learn:#2F7A6A;--m-build:#946233;--m-ovp:#6A55C2;
 --serif:"Instrument Serif","Bodoni Moda",Georgia,serif;--sans:"Manrope","Instrument Sans",system-ui,sans-serif}}
html[data-tema="oscuro"]{{--bg:#12251F;--sup:#183D32;--tinta:#ECEAE2;--tinta-2:#B9C2BB;--linea:rgba(242,239,230,.14);--salvia:#183D32;
 --m-aurzane:#D9CDB2;--m-mind:#B7A8F2;--m-nexus:#9DB8F0;--m-live:#F0A889;--m-learn:#86D1BB;--m-build:#E0BA8E;--m-ovp:#B7A8F2}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--tinta);font:16px/1.6 var(--sans);-webkit-font-smoothing:antialiased}}
.w{{max-width:1240px;margin:0 auto;padding:0 24px}}
.nv-cab{{margin:0 calc(50% - 50vw);padding:60px calc(50vw - 50% + 24px) 40px;color:#F6F5F0;border-bottom:1px solid rgba(199,185,155,.4);background:linear-gradient(90deg,rgba(18,37,31,.95),rgba(18,37,31,.82) 50%,rgba(18,37,31,.4)),url(https://images.unsplash.com/photo-1506784983877-45594efa4cbe?w=1800&q=70&auto=format&fit=crop) center/cover no-repeat #12251F}}
.nv-cab .nv-migas,.nv-cab p{{color:#DDE2DC!important}}.nv-cab a,.nv-cab p a{{color:#F6F5F0!important}}.nv-cab h1::after{{background:linear-gradient(90deg,#C7B99B 0 62%,#5E8A78 62% 100%)!important}}
body{{overflow-x:hidden}}
.nv-migas{{font-size:.88rem;color:var(--tinta-2)}}.nv-migas a{{color:inherit}}
.nv-cab h1{{font:400 clamp(2.6rem,5vw,3.8rem)/1.02 var(--serif);margin:10px 0 0}}
.nv-cab h1::after{{content:"";display:block;width:64px;height:2px;margin-top:16px;background:linear-gradient(90deg,var(--verde) 0 62%,var(--champ) 62% 100%)}}
html[data-tema="oscuro"] .nv-cab h1::after{{background:linear-gradient(90deg,var(--champ) 0 62%,#5E8A78 62% 100%)}}
.nv-cab p{{color:var(--tinta-2);max-width:60ch;margin:16px 0 0}}.nv-cab p a{{color:var(--tinta);font-weight:600}}
.nv-filtros{{display:flex;flex-wrap:wrap;gap:8px;margin:22px 0 0}}
.nv-filtros button{{font:600 .9rem var(--sans);color:var(--tinta);background:var(--sup);border:1px solid var(--linea);border-radius:999px;padding:8px 16px;min-height:40px;cursor:pointer}}
.nv-filtros button.on{{background:var(--verde);border-color:var(--verde);color:#F6F5F0}}
html[data-tema="oscuro"] .nv-filtros button.on{{background:var(--champ);border-color:var(--champ);color:#12251F}}
.nv-dia{{padding:34px 0 6px}}
.nv-dia h2{{display:flex;align-items:baseline;gap:14px;font:400 1.9rem/1.1 var(--serif);margin:0 0 18px;padding-bottom:12px;border-bottom:1px solid var(--linea)}}
.nv-dia h2 span{{font:500 .9rem var(--sans);color:var(--tinta-2)}}
.nv-g{{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}}
.nv-c{{display:flex;flex-direction:column;height:100%;background:var(--sup);border:1px solid var(--linea);border-top:3px solid var(--c);border-radius:14px;overflow:hidden;color:inherit;text-decoration:none;transition:border-color .2s}}
.nv-c:hover{{border-color:var(--c)}}.nv-c:hover b{{text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:3px}}
.nv-img{{display:block;aspect-ratio:16/9;background:var(--salvia);overflow:hidden}}.nv-img img{{width:100%;height:100%;object-fit:cover;display:block}}
.nv-t{{display:flex;flex-direction:column;gap:8px;padding:16px 18px 18px}}
.nv-tag{{display:flex;align-items:center;gap:7px;font:700 .74rem var(--sans);letter-spacing:.08em;text-transform:uppercase;color:var(--tinta-2)}}
.nv-tag i{{width:8px;height:8px;border-radius:50%;background:var(--c)}}
.nv-c b{{font:400 1.32rem/1.22 var(--serif);color:var(--tinta)}}
.nv-res{{font-size:.92rem;line-height:1.5;color:var(--tinta-2);display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}}
.nv-c.sin-foto{{background:linear-gradient(180deg,var(--salvia),var(--sup) 70%)}}
.nv-vacio{{padding:40px 0;color:var(--tinta-2)}}
.nv-oculto{{display:none!important}}
@media (max-width:980px){{.nv-g{{grid-template-columns:repeat(2,minmax(0,1fr))}}}}
@media (max-width:600px){{.w{{padding:0 16px}}.nv-cab{{padding-top:34px}}.nv-g{{grid-template-columns:1fr;gap:12px}}.nv-c{{flex-direction:row}}.nv-img{{flex:none;width:34%;aspect-ratio:auto}}.nv-t{{padding:12px 14px}}.nv-c b{{font-size:1.12rem}}.nv-res{{-webkit-line-clamp:2}}}}
@media (prefers-reduced-motion:reduce){{.nv-c{{transition:none}}}}
</style></head><body>
<main class="w" id="contenido">
<header class="nv-cab"><p class="nv-migas"><a href="https://aurzane.com/">AURZANE</a> / Novedades</p><h1>Novedades</h1>
<p>Todo lo nuevo del ecosistema, en cuanto se publica: estudios, artículos, libros abiertos, tests y herramientas. <a href="/novedades/feed.xml">Suscríbete por RSS</a> · <a href="/mapa/">Mapa del sitio</a></p>
<div class="nv-filtros" role="group" aria-label="Filtrar por tipo">{chips}</div></header>
{vacio}{bloques}
</main>
<script>(function(){{var b=document.querySelectorAll('.nv-filtros button');b.forEach(function(x){{x.addEventListener('click',function(){{b.forEach(function(y){{y.classList.toggle('on',y===x);y.setAttribute('aria-pressed',y===x)}});var f=x.getAttribute('data-f');
document.querySelectorAll('.nv-g li').forEach(function(li){{li.classList.toggle('nv-oculto',!!f&&li.getAttribute('data-tipo')!==f)}});
document.querySelectorAll('.nv-dia').forEach(function(s){{s.classList.toggle('nv-oculto',!s.querySelector('li:not(.nv-oculto)'))}})}})}})}})();</script>
</body></html>"""
    open(OUT + '/novedades/index.html', 'w', encoding='utf-8').write(pag)
    rss = ''.join(f'<item><title>{html.escape(n["titulo"])}</title><link>{html.escape(n["url"])}</link><guid>{html.escape(n["url"])}</guid><pubDate>{datetime.datetime.fromisoformat(n["fecha"]).strftime("%a, %d %b %Y 08:00:00 +0000")}</pubDate></item>' for n in nov[:40])
    open(OUT + '/novedades/feed.xml', 'w', encoding='utf-8').write(f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Novedades de AURZANE</title><link>https://aurzane.com/novedades/</link><description>Lo nuevo de AURZANE</description><language>es</language>{rss}</channel></rss>')
pagina_novedades()

# ---------- 9. Velocidad (PageSpeed Insights, gratis), una vez al día ----------
ps = leer('pagespeed.json', [])
if DIARIO:
    ps = []
    for u in ['https://aurzane.com/', 'https://mind.aurzane.com/test-de-ansiedad/', 'https://nexus.aurzane.com/universidades/', 'https://live.aurzane.com/calculadora-imc/']:
        q = 'https://www.googleapis.com/pagespeedonline/v5/runPagespeed?' + urllib.parse.urlencode([('url', u), ('strategy', 'mobile'), ('category', 'performance'), ('category', 'seo'), ('category', 'accessibility')])
        st, b, _, _ = get(q, t=120)
        if st != 200: continue
        c = json.loads(b).get('lighthouseResult', {}).get('categories', {})
        f = lambda k: round((c.get(k, {}).get('score') or 0) * 100)
        ps.append({'url': u, 'rendimiento': f('performance'), 'seo': f('seo'), 'accesibilidad': f('accessibility')})
        if f('performance') < 50: aviso('medio', f'{u} va lenta en móvil (rendimiento {f("performance")}/100).', 'lenta_movil', u)
        time.sleep(3)
    if ps: guardar('pagespeed.json', ps)

# ---------- 12. Cola de propuestas: libros abiertos y estudios recientes (aprende de tus decisiones) ----------
# Cada propuesta se comprueba antes de llegar a la cola: tiene que tener un PDF libre que se pueda descargar,
# y si dice ser un libro tiene que tener al menos 50 páginas. Si no, la IA la descarta sola y lo apunta.
# Al aprobarla, descarga el PDF, saca la portada de la primera página y publica una ficha con lector propio.
INDEXNOW = 'bb5a4930b6afe5c8301aeafd1c898d44'
REC = OUT + '/recientes'; os.makedirs(REC + '/portadas', exist_ok=True); os.makedirs(REC + '/pdf', exist_ok=True)
TMP = '/tmp/ai/pdf'; os.makedirs(TMP, exist_ok=True)
def norm(t): return re.sub(r'[^a-z0-9áéíóúñ]+', ' ', (t or '').lower()).strip()
vistos = set(leer('vistos.json', [])); aprob = leer('aprobados.json', []); apr = leer('aprendizaje.json', {})
autodesc = leer('autodescartes.json', [])
ALOJABLE = lambda lic: lic in ('cc-by', 'cc-by-sa', 'cc-by-nd', 'cc0', 'public-domain', 'pd')
def jremoto(f, d):
    t = remoto(f'cat www/aurzane.com/privado-ai/{f} 2>/dev/null')
    try: return json.loads(t) if t.strip() else d
    except Exception: return d
INTENTOS = []
def descargar(u, dest, maxmb=80):
    try:
        req = urllib.request.Request(u, headers={'User-Agent': UA, 'Accept': 'application/pdf,*/*'})
        with urllib.request.urlopen(req, timeout=90) as r, open(dest, 'wb') as f:
            INTENTOS.append(f'{r.status} {r.headers.get("Content-Type", "")[:20]} {u[:110]}')
            n = 0
            while True:
                b = r.read(1 << 16)
                if not b: break
                n += len(b)
                if n > maxmb * 1048576: return 'grande'
                f.write(b)
        return 'ok' if open(dest, 'rb').read(5) == b'%PDF-' else 'nopdf'
    except Exception as e: INTENTOS.append(f'{str(e)[:40]} {u[:110]}'); return 'error'
def paginas_pdf(f):
    try:
        out = subprocess.run(['pdfinfo', f], capture_output=True, text=True, timeout=60).stdout
        m = re.search(r'Pages:\s+(\d+)', out); return int(m.group(1)) if m else 0
    except Exception: return 0
def portada_pdf(f, dest):
    try:
        subprocess.run(['pdftoppm', '-jpeg', '-jpegopt', 'quality=82', '-f', '1', '-l', '1', '-scale-to', '600', '-singlefile', f, dest[:-4]], capture_output=True, timeout=90)
        return os.path.exists(dest) and os.path.getsize(dest) > 3000
    except Exception: return False
def pdf_en_pagina(u):
    """Busca el PDF dentro de la página del editor (meta citation_pdf_url y enlaces de descarga), siguiendo redirecciones."""
    if not u: return []
    try:
        req = urllib.request.Request(u, headers={'User-Agent': UA, 'Accept': 'text/html,*/*'})
        with urllib.request.urlopen(req, timeout=30) as r: base = r.geturl(); b = r.read(600000)
    except Exception: return []
    if b[:5] == b'%PDF-': return [base]
    t = b.decode('utf-8', 'replace')
    c = re.findall(r'<meta[^>]+name=["\']citation_pdf_url["\'][^>]+content=["\']([^"\']+)', t) + re.findall(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+name=["\']citation_pdf_url', t)
    c += re.findall(r'href=["\']([^"\']+(?:\.pdf(?:\?[^"\']*)?|/download/[^"\']*|bitstream/[^"\']+|/pdf/?|/epdf/?))["\']', t, re.I)[:8]
    return [urllib.parse.urljoin(base, html.unescape(x)) for x in c]
def candidatos_pdf(p):
    c = [x for x in [p.get('pdf')] + p.get('pdfs', []) if x and 'europepmc.org/articles' not in x and 'ncbi.nlm.nih.gov' not in x]
    if p['tipo'] == 'estudio' and p['id'].startswith('pmc-'):
        st, b, _, _ = get('https://pmc-oa-opendata.s3.amazonaws.com/?list-type=2&prefix=' + p['id'][4:] + '.', t=30)
        ks = sorted(re.findall(r'<Key>([^<]+\.pdf)</Key>', b.decode('utf-8', 'replace'))) if st == 200 else []
        if ks: c.insert(0, 'https://pmc-oa-opendata.s3.amazonaws.com/' + ks[-1])
    if p.get('ia'):
        st, b, _, _ = get('https://archive.org/metadata/' + p['ia'], t=30)
        try:
            fs = [f for f in json.loads(b).get('files', []) if f.get('name', '').lower().endswith('.pdf')]
            fs.sort(key=lambda f: (f.get('format') != 'Text PDF', -int(f.get('size') or 0)))
            if fs: c.insert(0, f'https://archive.org/download/{p["ia"]}/' + urllib.parse.quote(fs[0]['name']))
        except Exception: pass
    doi = p.get('doi') or ''
    if doi.startswith('10.1007/') or doi.startswith('10.1186/'): c.append(f'https://link.springer.com/content/pdf/{doi}.pdf')
    if doi.startswith('10.3389/'): c.append(f'https://www.frontiersin.org/articles/{doi}/pdf')
    if doi.startswith('10.1371/'): c.append(f'https://journals.plos.org/plosone/article/file?id={doi}&type=printable')
    return list(dict.fromkeys(c))
def verificar(p, guardar_pdf=False):
    """Devuelve (ok, motivo). Rellena p['paginas'], p['portada'] y, si se pide, deja el PDF listo para publicar."""
    dest = f'{TMP}/{p["id"]}.pdf'; estado = 'nopdf'; INTENTOS.clear()
    paginas_ed = ([p['url']] + p.get('landings', []) if p['tipo'] == 'libro' and not p.get('ia') else []) + ([f'https://doi.org/{p["doi"]}'] if p.get('doi') and not p.get('ia') else [])
    for u in list(dict.fromkeys(candidatos_pdf(p) + [x for w in paginas_ed for x in pdf_en_pagina(w)]))[:10]:
        estado = descargar(u, dest)
        if estado == 'ok': p['pdf_origen'] = u; break
    if estado == 'grande': return False, 'el PDF pesa más de 80 MB'
    if estado != 'ok': return False, 'no tiene un PDF libre que se pueda descargar'
    n = paginas_pdf(dest); p['paginas'] = n
    if p['tipo'] == 'libro' and n < 50: return False, f'dice ser un libro pero el PDF solo tiene {n} páginas (es un capítulo, artículo o resumen)'
    if n < 3: return False, f'el PDF solo tiene {n} páginas'
    if portada_pdf(dest, f'{REC}/portadas/{p["id"]}.jpg'): p['portada'] = f'https://aurzane.com/biblioteca/recientes/portadas/{p["id"]}.jpg'
    if guardar_pdf and ALOJABLE(p.get('lic', '')):
        os.replace(dest, f'{REC}/pdf/{p["id"]}.pdf'); p['pdf_local'] = f'https://aurzane.com/biblioteca/recientes/pdf/{p["id"]}.pdf'
    else:
        try: os.remove(dest)
        except Exception: pass
    return True, ''
def descartar_solo(p, motivo):
    vistos.add(p['id']); autodesc.insert(0, {'fecha': HOY, 'id': p['id'], 'tipo': p['tipo'], 'titulo': (p.get('titulo') or '')[:160], 'url': p.get('url') or '', 'motivo': motivo, 'probados': INTENTOS[:6]})
    for k in ('ed:' + (p.get('editorial') or ''),):
        a = apr.setdefault(k, [0, 0]); a[1] += 1

decis = jremoto('decisiones.json', {}); pend = jremoto('propuestas.json', [])
if ESTADO.get('reintento_pdf_1') != 'v3':
    otra = {a['id'] for a in autodesc if a['motivo'].startswith('No tiene un PDF')}
    vistos -= otra; autodesc = [a for a in autodesc if a['id'] not in otra]; ESTADO['reintento_pdf_1'] = 'v3'

canal, TGT = os.environ.get('TELEGRAM_CANAL', ''), os.environ.get('TELEGRAM_TOKEN', '')
nuevos_pub, corregidas = [], 0
citas_ok = leer('citas.json', []); nuevas_citas = 0
curios_ok = leer('curiosidades.json', []); nuevas_curios = 0
for p in pend:
    d = (decis.get(p['id']) or {}).get('d')
    if d not in ('aprobar', 'descartar'): continue
    vistos.add(p['id'])
    for k in (p.get('tema') or '', 'ed:' + (p.get('editorial') or ''), 'tipo:' + p['tipo']):
        a = apr.setdefault(k, [0, 0]); a[0 if d == 'aprobar' else 1] += 1
    if p['tipo'] == 'curiosidad':
        if d == 'aprobar': curios_ok.insert(0, dict(p, fecha=HOY)); nuevas_curios += 1
        continue
    if p['tipo'] == 'articulo':   # al aprobarlo, el propio admin lo guarda en Contenido (tabla articulos) con tu sesión
        _ya = [x for x in leer('articulos_ai.json', []) if x.get('id') == p['id']]
        if _ya:   # artículo de salud ya escrito que esperaba tu revisión (auditoría 16/11/2026)
            _todos = leer('articulos_ai.json', [])
            for x in _todos:
                if x.get('id') == p['id']: x['revision'] = 'aprobada' if d == 'aprobar' else 'descartado'
            guardar('articulos_ai.json', _todos)
            acciones.append(('Revisaste y publicaste «' if d == 'aprobar' else 'Descartaste «') + p['titulo'][:80] + ('»: ya sale en Google con tu firma.' if d == 'aprobar' else '»: se queda fuera de Google y de las listas.'))
            continue
        if d == 'aprobar': art_hechos = leer('articulos_ai.json', []); art_hechos.insert(0, {'id': p['id'], 'slug': p['slug'], 'mundo': p['mundo'], 'titulo': p['titulo'], 'fuente_id': p.get('fuente_id'), 'fecha': HOY, 'via': 'admin'}); guardar('articulos_ai.json', art_hechos[:2000])
        continue
    if p['tipo'] == 'cita':
        if d == 'aprobar':
            citas_ok.insert(0, {'id': p['id'], 'texto': p['titulo'], 'autor': p.get('autores') or '', 'libro': p.get('libro') or '', 'url': p['url'], 'lic': p.get('lic') or '', 'fecha': HOY})
            nuevas_citas += 1
        continue
    if d != 'aprobar': continue
    p = dict(p); ok, motivo = verificar(p, guardar_pdf=True)
    if not ok:
        descartar_solo(p, 'Aprobada, pero al publicarla ' + motivo); corregidas += 1; continue
    p['publicado'] = HOY; aprob.insert(0, p); nuevos_pub.append(p)
    nov.insert(0, {'fecha': HOY, 'url': f'https://aurzane.com/biblioteca/recientes/{p["id"]}/', 'titulo': ('Libro abierto: ' if p['tipo'] == 'libro' else 'Estudio reciente: ') + p['titulo'][:110]})
if corregidas: acciones.append(f'Frené {corregidas} aprobaciones porque al publicarlas no cumplían (sin PDF o no eran libros completos).')
if nuevos_pub:
    acciones.append(f'Publiqué {len(nuevos_pub)} propuestas que aprobaste, con portada y lector propio en aurzane.com/biblioteca/recientes.')
    if TGT and canal:
        for p in nuevos_pub[:5]:
            txt = ('📚 Libro abierto y gratuito' if p['tipo'] == 'libro' else '🔬 Estudio reciente en acceso abierto') + f'\n\n<b>{html.escape(p["titulo"])}</b>\n{html.escape(p.get("autores") or "")} ({p.get("anio") or ""})\n\nLéelo gratis en AURZANE: https://aurzane.com/biblioteca/recientes/{p["id"]}/'
            if p.get('portada'):
                get(f'https://api.telegram.org/bot{TGT}/sendPhoto', {'Content-Type': 'application/json'}, datos=json.dumps({'chat_id': canal, 'photo': p['portada'], 'caption': txt[:1000], 'parse_mode': 'HTML'}).encode(), metodo='POST')
            else:
                get(f'https://api.telegram.org/bot{TGT}/sendMessage', {'Content-Type': 'application/json'}, datos=json.dumps({'chat_id': canal, 'text': txt, 'parse_mode': 'HTML'}).encode(), metodo='POST')
            time.sleep(2)
pend = [p for p in pend if p['id'] not in vistos]
revisadas = []
for p in pend:
    if 'paginas' in p or p['tipo'] in ('cita', 'curiosidad', 'articulo'): revisadas.append(p); continue   # los artículos esperan tu revisión, no llevan PDF
    ok, motivo = verificar(p)
    if ok: revisadas.append(p)
    else: descartar_solo(p, motivo[0].upper() + motivo[1:])
if len(revisadas) < len(pend): acciones.append(f'Revisé de nuevo la cola y saqué {len(pend) - len(revisadas)} propuestas que no tenían PDF o no eran libros completos.')
pend = revisadas
def puntos(p):
    s = 1.0
    for k in (p.get('tema') or '', 'ed:' + (p.get('editorial') or ''), 'tipo:' + p['tipo']):
        a = apr.get(k, [0, 0]); s *= (a[0] + 1) / (a[0] + a[1] + 2) * 2
    return s * (1.3 if p.get('idioma') == 'es' else 1) * (1.2 if ALOJABLE(p.get('lic', '')) else 1)
def texto_inv(ii):
    if not ii: return ''
    pos = sorted((i, w) for w, l in ii.items() for i in l); return ' '.join(w for _, w in pos)
ya = {p['id'] for p in pend} | vistos | {p['id'] for p in aprob}
BASURA = r'resumos|anais|actas|proceedings|abstracts|congres|cadernos|libro de resúmenes|memorias del|book of abstracts|programa|boletín|newsletter|editorial board|front matter|índice'
nuevos_auto = 0
if DIARIO or len(pend) < 8:
    nuevos = []
    BUENAS = ('10.11647', '10.5334', '10.1007', '10.4324', '10.14361', '10.1515', '10.1093', '10.1017', '10.3389', '10.26530', '10.4000', '10.5772', '10.3726', '10.1201', '10.12657', '10.18148', '10.3998', '10.36253', '10.46692', '10.21827', '10.5117', '10.33776', '10.47909', '10.2478')
    desde = (AHORA - datetime.timedelta(days=5 * 365)).date().isoformat()
    MALOS = ('zenodo.org', 'figshare', 'osf.io', 'researchgate', 'academia.edu', 'preprints.org', 'ssrn.com', 'scribd')
    BIEN_HOST = re.compile(r'(\.edu(\.[a-z]{2})?|\.ac\.[a-z]{2}|uji\.es|ub\.edu|us\.es|uoc\.edu|ucm\.es|uam\.es|usal\.es|unam\.mx|uba\.ar|clacso|scielo|archive\.org|libretexts|oapen|doabooks|openedition|repositori|repositorio|ruc\.udc|digibug|riull|rua\.ua|addi\.ehu|eprints|dspace)', re.I)
    def loc_buena(l):
        u = (l.get('pdf_url') or l.get('landing_page_url') or '').lower()
        return u and not any(m in u for m in MALOS) and (l.get('pdf_url') or BIEN_HOST.search(u))
    for idioma in ('es', 'en'):
        for pag in (1, 2):
            st, b, _, _ = get('https://api.openalex.org/works?' + urllib.parse.urlencode({'filter': f'type:book,is_oa:true,primary_topic.field.id:32,language:{idioma},from_publication_date:{desde}', 'sort': 'publication_date:desc', 'per-page': 100, 'page': pag, 'mailto': 'hola@aurzane.com'}), t=60)
            for w in (json.loads(b).get('results', []) if st == 200 else []):
                doi = (w.get('doi') or '').replace('https://doi.org/', '')
                locs = [l for l in (w.get('locations') or []) if (l.get('license') or '').startswith('cc') or ((w.get('best_oa_location') or {}).get('license') or '').startswith('cc')]
                editorial_ok = doi.startswith(BUENAS) and not doi.startswith('10.5281')
                buenas = [l for l in locs if loc_buena(l)] or ([w['best_oa_location']] if editorial_ok and w.get('best_oa_location') else [])
                if not buenas: continue
                loc = buenas[0]; src = loc.get('source') or {}
                lic = loc.get('license') or (w.get('best_oa_location') or {}).get('license') or ''
                if not lic.startswith('cc'): continue
                pid = 'oa-' + w['id'].rsplit('/', 1)[1]
                if pid in ya or not w.get('title'): continue
                ya.add(pid)
                base = {'id': pid, 'tipo': 'libro', 'titulo': w['title'].strip(), 'url': loc.get('landing_page_url') or ('https://doi.org/' + doi)}
                if re.search(BASURA, w['title'], re.I): descartar_solo(base, 'el título indica actas, resúmenes o material que no es un libro'); nuevos_auto += 1; continue
                nuevos.append(dict(base, autores=', '.join(a['author']['display_name'] for a in (w.get('authorships') or [])[:3]),
                    anio=w.get('publication_year'), editorial=(w.get('primary_location') or {}).get('source', {}) and ((w['primary_location'].get('source') or {}).get('host_organization_name') or '') or src.get('display_name') or '', doi=doi,
                    pdf=loc.get('pdf_url') or '', pdfs=[l.get('pdf_url') for l in buenas if l.get('pdf_url')][:4], landings=[l.get('landing_page_url') for l in buenas if l.get('landing_page_url')][:3], lic=lic, idioma=idioma,
                    tema=(w.get('primary_topic') or {}).get('display_name', ''), resumen=texto_inv(w.get('abstract_inverted_index'))[:900],
                    motivo='Libro de psicología en acceso abierto con licencia ' + lic.upper() + ', de ' + (src.get('display_name') or 'una editorial académica') + '.'))
            time.sleep(1)
    # Internet Archive: libros de psicología con licencia Creative Commons (descargas fiables)
    for lang in ('spa', 'eng'):
        q = f'mediatype:texts AND licenseurl:*creativecommons* AND (subject:psicolog* OR subject:psychology) AND language:{lang} AND year:[2010 TO 2030]'
        st, b, _, _ = get('https://archive.org/advancedsearch.php?' + urllib.parse.urlencode([('q', q), ('fl[]', 'identifier'), ('fl[]', 'title'), ('fl[]', 'creator'), ('fl[]', 'year'), ('fl[]', 'licenseurl'), ('fl[]', 'publisher'), ('fl[]', 'description'), ('sort[]', 'addeddate desc'), ('rows', '60'), ('output', 'json')]), t=60)
        for d in (json.loads(b).get('response', {}).get('docs', []) if st == 200 else []):
            pid = 'ia-' + re.sub(r'[^A-Za-z0-9._-]', '', d['identifier'])[:80]
            if pid in ya: continue
            ya.add(pid); lu = d.get('licenseurl') or ''
            m = re.search(r'licenses/([a-z-]+)/', lu); lic = ('cc-' + m.group(1)) if m else ('cc0' if 'zero' in lu or 'publicdomain' in lu else '')
            if not lic: continue
            t = d.get('title') if isinstance(d.get('title'), str) else (d.get('title') or [''])[0]
            if not t or re.search(BASURA, t, re.I): continue
            cr = d.get('creator') or ''; cr = ', '.join(cr[:3]) if isinstance(cr, list) else cr
            ds = d.get('description') or ''; ds = ' '.join(ds) if isinstance(ds, list) else ds
            nuevos.append({'id': pid, 'tipo': 'libro', 'titulo': t.strip(), 'autores': cr, 'anio': d.get('year'), 'editorial': (d.get('publisher') if isinstance(d.get('publisher'), str) else '') or 'Internet Archive',
                'url': 'https://archive.org/details/' + d['identifier'], 'ia': d['identifier'], 'pdf': '', 'lic': lic, 'idioma': 'es' if lang == 'spa' else 'en', 'tema': 'archive:psicologia',
                'resumen': html.unescape(re.sub('<[^>]+>', ' ', ds)).strip()[:900], 'motivo': f'Libro de psicología con licencia {lic.upper()} conservado en Internet Archive.'})
        time.sleep(1)
    for q, idioma, dias in (('(TITLE:"ansiedad" OR TITLE:"depresión" OR TITLE:"psicoterapia" OR TITLE:"estrés" OR TITLE:"salud mental" OR TITLE:"bienestar")', 'es', 120),
                            ('(TITLE:"anxiety" OR TITLE:"depression" OR TITLE:"psychotherapy" OR TITLE:"mindfulness" OR TITLE:"burnout" OR TITLE:"insomnia" OR TITLE:"loneliness" OR TITLE:"resilience" OR TITLE:"self-esteem") AND (PUB_TYPE:"review" OR PUB_TYPE:"systematic-review" OR PUB_TYPE:"meta-analysis")', 'en', 21)):
        desde2 = (AHORA - datetime.timedelta(days=dias)).date().isoformat()
        st, b, _, _ = get('https://www.ebi.ac.uk/europepmc/webservices/rest/search?' + urllib.parse.urlencode({'query': f'OPEN_ACCESS:y AND {q} AND FIRST_PDATE:[{desde2} TO {HOY}]', 'format': 'json', 'pageSize': 40, 'resultType': 'core'}), t=60)
        for r in (json.loads(b).get('resultList', {}).get('result', []) if st == 200 else []):
            lic = (r.get('license') or '').lower().replace(' ', '-')
            if not r.get('pmcid') or not lic.startswith('cc'): continue
            pid = 'pmc-' + r['pmcid']
            if pid in ya: continue
            ya.add(pid); revista = ((r.get('journalInfo') or {}).get('journal') or {}).get('title', '')
            au = (r.get('authorString') or '').rstrip('.').split(', '); au = ', '.join(au[:3]) + (' y otros' if len(au) > 3 else '')
            nuevos.append({'id': pid, 'tipo': 'estudio', 'titulo': html.unescape(re.sub('<[^>]+>', '', r.get('title', ''))).strip().strip('[]').rstrip('.'), 'autores': au,
                'anio': r.get('pubYear'), 'editorial': revista, 'doi': r.get('doi') or '', 'url': 'https://europepmc.org/article/PMC/' + r['pmcid'], 'pdf': '',
                'pdfs': [f['url'] for f in ((r.get('fullTextUrlList') or {}).get('fullTextUrl') or []) if f.get('documentStyle') == 'pdf' and f.get('site') not in ('Europe_PMC', 'PubMedCentral')][:3] + [f['url'] for f in ((r.get('fullTextUrlList') or {}).get('fullTextUrl') or []) if f.get('documentStyle') == 'doi'][:1],
                'lic': lic, 'idioma': idioma, 'tema': 'estudio:' + idioma, 'resumen': html.unescape(re.sub('<[^>]+>', ' ', r.get('abstractText', ''))).strip()[:900],
                'motivo': ('Revisión científica' if idioma == 'en' else 'Artículo') + f' en acceso abierto publicado en {revista} hace poco.'})
        time.sleep(1)
    nuevos.sort(key=puntos, reverse=True)
    lib = [x for x in nuevos if x['tipo'] == 'libro'][:22]; est = [x for x in nuevos if x['tipo'] == 'estudio'][:12]
    for x in lib + est:
        ok, motivo = verificar(x)
        if ok: pend.append(x)
        else: descartar_solo(x, motivo[0].upper() + motivo[1:]); nuevos_auto += 1
if nuevos_auto: acciones.append(f'Descarté sola {nuevos_auto} propuestas que no servían (sin PDF, capítulos sueltos o actas). Están en el admin por si quieres revisarlas.')
# ---------- 15. Frases de libros para redes: la IA lee los libros (dominio público y licencias libres) y propone citas ----------
# Solo libros con permiso para citar y compartir: dominio público, CC BY, CC BY-SA y CC BY-ND, más los libros abiertos aprobados.
# Cada pasada lee unos pocos libros, saca las frases con más fuerza y las manda a la cola del admin. Las que apruebas pasan
# a ai/citas.json y el marketing las convierte en vídeos e imágenes con el enlace al libro en AURZANE.
leidos = set(leer('citas_leidos.json', []))
CLAVES = ('vida', 'alma', 'mente', 'corazón', 'amor', 'miedo', 'felicidad', 'feliz', 'tiempo', 'hombre', 'humano', 'sufr', 'dolor', 'esperanza', 'libertad',
          'verdad', 'aprend', 'cambi', 'voluntad', 'pensa', 'emoci', 'sentir', 'soledad', 'valor', 'coraje', 'paz', 'calma', 'sabi', 'alegr', 'triste',
          'carácter', 'hábito', 'destino', 'educa', 'conoc', 'fuerza', 'ánimo', 'espíritu', 'alma', 'bien', 'virtud', 'paciencia', 'trabajo', 'sueño', 'deseo')
GENERAL = ('siempre', 'nunca', 'nadie', 'todo', 'quien ', 'el que ', 'la que ', 'los que ', 'cada ', 'nada ')
ANAFORA = re.compile(r'^(y|e|pero|mas|por eso|por tanto|esto|este|esta|estos|estas|eso|ese|esa|ello|él|ella|ellos|ellas|así|también|además|sin embargo|entonces|luego|aquí|allí|dijo|respondió|contestó|exclamó|en este|en esta|en el capítulo|como hemos|como vimos|como se|véase|cf|en efecto|por ejemplo|asimismo|finalmente|primero|segundo)\b', re.I)
RUIDO = re.compile(r'\d|http|www\.|@|\bet al\b|\bcap\.|\bpág|\bfig|\btabla\b|\bISBN|\bvol\.|\bed\.|[()\[\]{}<>«»"“”—–_/\\|=+*#]|\.\.|;.*;', re.I)
TECNICO = re.compile(r'estad[ií]stic|muestra|media\b|mediana|prueba t|hip[oó]tesis|variable|correlaci|regresi|varianza|desviaci|p-valor|datos|gr[aá]fico|tabla|software|programa\b|algoritmo|metodolog|procedimiento|cap[ií]tulo|apartado|secci[oó]n|art[ií]culo|ley\b|decreto|norma\b|resoluci[oó]n|participantes|encuesta|instrumento|[ií]tem|escala\b|puntuaci', re.I)
def calidad_frase(f):
    """True si la frase sirve para redes: sin restos de OCR, sin jerga técnica y con palabras reales."""
    if re.search(r'[¬•■□�]|\s[;,:.]|\s{2,}|\b[b-df-hj-np-tv-xz]\b', f, re.I): return False
    if TECNICO.search(f): return False
    pal = re.findall(r'[A-Za-záéíóúñÁÉÍÓÚÑü]+', f)
    if not pal or sum(len(x) > 18 for x in pal) or sum(len(x) <= 2 for x in pal) / len(pal) > 0.45: return False
    if re.match(r'^(vana|como|cuando|donde|aunque|porque|si|sino|mientras|pues|que)\b', f, re.I): return False
    return True
GEM_MODELOS = []
GEM_INFO = {'estado': 'sin clave', 'modelo': '', 'fallos': 0, 'segundos': 0.0}
def gemini_base(prompt, maxt=700, temp=0.3):
    """Llama a Gemini con el modelo vigente: primero los alias «-latest» (Google los mantiene al día), luego la versión flash más nueva.
    Si está saturado prueba el siguiente; tras 6 fallos o 4 minutos en una revisión deja de insistir para no bloquear al resto."""
    k = os.environ.get('GEMINI_API_KEY', '').strip()
    if not k or GEM_INFO['fallos'] >= 6 or GEM_INFO['segundos'] > 240: return ''
    cab = {'Content-Type': 'application/json', 'x-goog-api-key': k}
    if not GEM_MODELOS:
        st, b, _, _ = get('https://generativelanguage.googleapis.com/v1beta/models?pageSize=200', cab, t=40)
        try:
            ns = [m['name'].split('/')[-1] for m in json.loads(b).get('models', []) if 'generateContent' in m.get('supportedGenerationMethods', [])]
            vers = [n for n in ns if re.match(r'^gemini-\d[\d.]*-flash(-lite)?$', n)]
            vers.sort(key=lambda n: ('lite' in n, [-int(x) for x in re.findall(r'\d+', n)]))
            GEM_MODELOS.extend([n for n in ('gemini-flash-latest', 'gemini-flash-lite-latest') if n in ns] + vers[:3])
        except Exception: pass
        if not GEM_MODELOS: GEM_INFO['estado'] = f'no pude listar modelos ({st})'; GEM_INFO['fallos'] += 3; return ''
    cuerpo = json.dumps({'contents': [{'parts': [{'text': prompt}]}], 'generationConfig': {'temperature': temp, 'maxOutputTokens': max(maxt * 3, 2048)}}).encode()
    for modelo in GEM_MODELOS:
        t0 = time.time()
        st, b, _, _ = get(f'https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent', cab, datos=cuerpo, metodo='POST', t=60)
        GEM_INFO['segundos'] += time.time() - t0
        if st == 200:
            try:
                txt = ''.join(x.get('text', '') for x in json.loads(b)['candidates'][0]['content'].get('parts', [])).strip()
                if txt: GEM_INFO.update(estado='ok', modelo=modelo); return txt
            except Exception: pass
        GEM_INFO['estado'] = f'error {st} en {modelo}'; GEM_INFO['fallos'] += 1
        if GEM_INFO['fallos'] >= 6 or GEM_INFO['segundos'] > 240: break
        if st in (429, 503): time.sleep(3)
    return ia_respaldo(prompt, maxt, temp)
def ia_respaldo(prompt, maxt=700, temp=0.3):
    """Respaldo (24/11/2026): GitHub Models dejó de responder; ahora otros modelos de Gemini con la misma clave, cada uno con su cupo."""
    if GEM_INFO.get('resp_fallos', 0) >= 2: return ''
    import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from ia_respaldo import generar
    txt = generar(prompt, temp=temp, maxt=max(maxt * 3, 2048), rondas=1, t=90)
    if txt: GEM_INFO.update(estado='ok (respaldo)'); return txt
    GEM_INFO['resp_fallos'] = GEM_INFO.get('resp_fallos', 0) + 1
    return ''
def gemini_rapido(prompt): return gemini_base(prompt, 300, 0)
def es_espanol(t):
    w = re.findall(r'[a-záéíóúñ]+', t.lower()); return len(w) > 50 and sum(x in ('el', 'la', 'de', 'que', 'y', 'en', 'los', 'se', 'las', 'por', 'un', 'una', 'con', 'no') for x in w) / len(w) > 0.18
def frases_de(texto):
    texto = re.sub(r'-\n(?=[a-záéíóúñ])', '', texto); texto = re.sub(r'\s+', ' ', texto)
    out = []
    for f in re.split(r'(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿¡])', texto):
        f = f.strip()
        if not (55 <= len(f) <= 170) or not f.endswith(('.', '!', '?')) or RUIDO.search(f) or ANAFORA.match(f) or f.isupper() or not calidad_frase(f): continue
        pal = f.split()
        if not (8 <= len(pal) <= 28): continue
        propios = sum(1 for x in pal[1:] if x[:1].isupper())
        if propios > 1: continue
        b = f.lower(); s = sum(2 for k in CLAVES if k in b) + sum(1 for k in GENERAL if k in b) + (1 if re.search(r'\b(es|son|está|hay)\b', b) else 0)
        s -= propios * 2 + (2 if re.search(r'\b(yo|me|mi|nosotros|usted|señor|señora|don|doña)\b', b) else 0)
        if s >= 5: out.append((s, f))
    out.sort(reverse=True); vistas, res = set(), []
    for s, f in out:
        k = norm(f)[:60]
        if k in vistas: continue
        vistas.add(k); res.append((s, f))
    return res
libros_citables = []
st, b, _, _ = get('https://aurzane.com/biblioteca/catalogo.js', t=60)
try:
    txt = b.decode('utf-8', 'replace'); cat = json.loads(txt[txt.index('{'):txt.rstrip().rstrip(';').rindex('}') + 1])
    for L in cat.get('libros', []):
        lic = (L.get('licencia') or '').lower()
        if L.get('pdf') and ('dominio público' in lic or (lic.startswith('cc') and 'nc' not in lic)):
            libros_citables.append({'id': L['id'], 'titulo': L['titulo'], 'autores': L.get('autores') or '', 'lic': L.get('licencia') or '',
                                    'pdf': 'https://aurzane.com/biblioteca/' + L['pdf'].lstrip('/'), 'url': f'https://aurzane.com/biblioteca/libro/{L["id"]}.html',
                                    'portada': f'https://aurzane.com/biblioteca/portadas/{L["id"]}.jpg'})
except Exception as e: print('catálogo biblioteca', e)
for p in aprob:
    if p.get('pdf_local') and p['tipo'] == 'libro' and p.get('idioma') == 'es':
        libros_citables.append({'id': p['id'], 'titulo': p['titulo'], 'autores': p.get('autores', ''), 'lic': (p.get('lic') or '').upper(), 'pdf': p['pdf_local'],
                                'url': f'https://aurzane.com/biblioteca/recientes/{p["id"]}/', 'portada': p.get('portada', '')})
n_citas = 0; auto_citas = 0; pend_citas = sum(1 for p in pend if p['tipo'] == 'cita')
if ESTADO.get('recuperar_citas') != 'v1':
    # una sola vez: recupera las frases aprobadas que se perdieron por un fallo (se vuelven a leer sus libros)
    aprobadas_ids = {k for k, v in decis.items() if k.startswith('cita-') and (v or {}).get('d') == 'aprobar'} - {c['id'] for c in citas_ok}
    for L in [x for x in libros_citables if x['id'] in leidos] if aprobadas_ids else []:
        dest = f'{TMP}/cita-{L["id"]}.pdf'
        if descargar(L['pdf'], dest) != 'ok': continue
        try: texto = subprocess.run(['pdftotext', '-enc', 'UTF-8', '-f', '4', '-l', '220', dest, '-'], capture_output=True, text=True, timeout=120).stdout
        except Exception: texto = ''
        for s_, f in frases_de(texto)[:4]:
            cid = 'cita-' + hashlib.md5(f.encode()).hexdigest()[:10]
            if cid in aprobadas_ids:
                citas_ok.append({'id': cid, 'texto': f, 'autor': L['autores'], 'libro': L['titulo'], 'url': L['url'], 'lic': L['lic'], 'fecha': HOY}); aprobadas_ids.discard(cid)
    print('::notice title=AI::Citas recuperadas ' + str(len(citas_ok)) + ', sin recuperar ' + str(len(aprobadas_ids)))
    ESTADO['recuperar_citas'] = 'v1'
if pend_citas < 25:
    for L in [x for x in libros_citables if x['id'] not in leidos][:5]:
        leidos.add(L['id']); dest = f'{TMP}/cita-{L["id"]}.pdf'
        if descargar(L['pdf'], dest) != 'ok': continue
        try: texto = subprocess.run(['pdftotext', '-enc', 'UTF-8', '-f', '4', '-l', '220', dest, '-'], capture_output=True, text=True, timeout=120).stdout
        except Exception: texto = ''
        try: os.remove(dest)
        except Exception: pass
        if not es_espanol(texto[:20000]): continue
        cands = frases_de(texto)[:8]
        if os.environ.get('GEMINI_API_KEY') and cands:
            r_ = gemini_rapido('Puntúa de 1 a 10 cada frase para publicarla sola en redes como frase inspiradora (se entiende sin contexto, sin errores, tiene fuerza). '
                               'Responde solo con los números separados por comas, en el mismo orden.\n' + '\n'.join(f'{k + 1}. {f}' for k, (_, f) in enumerate(cands)))
            notas = [int(x) for x in re.findall(r'\d+', r_)][:len(cands)]
            if len(notas) == len(cands): cands = [(n_, f) for n_, (_, f) in zip(notas, cands) if n_ >= 7]
        for s, f in cands[:4]:
            cid = 'cita-' + hashlib.md5(f.encode()).hexdigest()[:10]
            if cid in ya or cid in vistos: continue
            ya.add(cid)
            if os.environ.get('GEMINI_API_KEY') and s >= 8:   # nota de Gemini 8 o más: se aprueba sola y va directa a redes
                vistos.add(cid); citas_ok.insert(0, {'id': cid, 'texto': f, 'autor': L['autores'], 'libro': L['titulo'], 'url': L['url'], 'lic': L['lic'], 'fecha': HOY, 'nota': s, 'auto': True})
                auto_citas += 1; continue
            n_citas += 1
            pend.append({'id': cid, 'tipo': 'cita', 'titulo': f, 'autores': L['autores'], 'libro': L['titulo'], 'url': L['url'], 'portada': L['portada'], 'lic': L['lic'],
                         'tema': 'cita', 'idioma': 'es', 'motivo': f'Frase de «{L["titulo"][:80]}» ({L["lic"]}). Puntuación {s}: tiene fuerza y se entiende sin contexto.'})
    if n_citas: acciones.append(f'Leí libros de la biblioteca y propuse {n_citas} frases para redes.')
# las frases que ya esperaban en la cola: Gemini las puntúa; con 8 o más se aprueban solas, con menos se descartan solas
cola_c = [p for p in pend if p['tipo'] == 'cita'][:40]
if cola_c and os.environ.get('GEMINI_API_KEY'):
    r_ = gemini_rapido('Puntúa de 1 a 10 cada frase para publicarla sola en redes como frase inspiradora de un libro (se entiende sin contexto, sin errores de escaneo, '
                       'no es técnica ni narra hechos de un personaje). Responde solo con los números separados por comas, en el mismo orden.\n' + '\n'.join(f'{k + 1}. {c["titulo"]}' for k, c in enumerate(cola_c)))
    notas = [int(x) for x in re.findall(r'\d+', r_)]
    if len(notas) == len(cola_c):
        for c, n_ in zip(cola_c, notas):
            vistos.add(c['id'])
            if n_ >= 8 and calidad_frase(c['titulo']):
                citas_ok.insert(0, {'id': c['id'], 'texto': c['titulo'], 'autor': c.get('autores') or '', 'libro': c.get('libro') or '', 'url': c['url'], 'lic': c.get('lic') or '', 'fecha': HOY, 'nota': n_, 'auto': True}); auto_citas += 1
            else:
                autodesc.insert(0, {'fecha': HOY, 'id': c['id'], 'tipo': 'cita', 'titulo': c['titulo'][:160], 'url': c['url'], 'motivo': f'Gemini le dio {n_}/10: no tiene fuerza suficiente para redes'})
        pend = [p for p in pend if p['id'] not in vistos]
if auto_citas: acciones.append(f'Aprobé sola {auto_citas} frases de libros con nota 8 o más; salen en redes sin que tengas que revisarlas.')
# La IA decide sola los libros y estudios ya verificados (PDF descargable y completo): con 7 o más se publican, con menos se descartan.
# Si la IA no responde se quedan para la siguiente pasada; nunca se publican sin nota.
cand = [p for p in pend if p['tipo'] in ('libro', 'estudio') and p.get('paginas')][:60]
auto_lib = auto_lib_no = 0
if cand:
    r_ = gemini_rapido('Eres el editor de la biblioteca gratuita de psicología AURZANE (lectores hispanohablantes, público general y estudiantes). '
                       'Puntúa de 1 a 10 si vale la pena publicar cada obra: tema de psicología o salud mental útil, obra seria y completa, no actas, '
                       'no catálogos ni boletines, no temas ajenos. Responde SOLO con una lista JSON de enteros, una nota por obra y en el mismo orden, por ejemplo [8, 5, 9].\n'
                       + '\n'.join(f'{k + 1}. [{c["tipo"]}, {c.get("idioma")}, {c.get("paginas")} págs] {c["titulo"][:160]} · {(c.get("editorial") or "")[:60]} · {(c.get("resumen") or "")[:220]}' for k, c in enumerate(cand)))
    try: notas = [int(x) for x in json.loads(re.search(r'\[[\d,\s]*\]', r_).group(0))]
    except Exception: notas = []
    print(f'::notice title=AI::Libros y estudios: {len(cand)} por decidir, la IA devolvió {len(notas)} notas')
    if len(notas) == len(cand):
        for c, n_ in zip(cand, notas):
            vistos.add(c['id'])
            if n_ >= 7 and auto_lib < 15:
                c = dict(c); ok, motivo = verificar(c, guardar_pdf=True)
                if not ok: descartar_solo(c, 'Al publicarla ' + motivo); continue
                c.update(publicado=HOY, nota=n_, auto=True); aprob.insert(0, c); nuevos_pub.append(c); auto_lib += 1
                for k in (c.get('tema') or '', 'ed:' + (c.get('editorial') or ''), 'tipo:' + c['tipo']):
                    a = apr.setdefault(k, [0, 0]); a[0] += 1
                nov.insert(0, {'fecha': HOY, 'url': f'https://aurzane.com/biblioteca/recientes/{c["id"]}/', 'titulo': ('Libro abierto: ' if c['tipo'] == 'libro' else 'Estudio reciente: ') + c['titulo'][:110]})
            elif n_ < 7:
                descartar_solo(c, f'La IA le dio {n_}/10: no encaja en la biblioteca'); auto_lib_no += 1
            else: vistos.discard(c['id'])
        pend = [p for p in pend if p['id'] not in vistos]
if auto_lib or auto_lib_no: acciones.append(f'Revisé sola la cola de libros y estudios: publiqué {auto_lib} con nota 7 o más y descarté {auto_lib_no}.')
guardar('citas_leidos.json', sorted(leidos))

sin_nota = [c for c in citas_ok if 'nota' not in c][:30]
if sin_nota and os.environ.get('GEMINI_API_KEY'):
    r_ = gemini_rapido('Puntúa de 1 a 10 cada frase para publicarla sola en redes como frase inspiradora de un libro (se entiende sin contexto, sin errores de escaneo, '
                       'no es técnica ni narra hechos de un personaje). Responde solo con los números separados por comas, en el mismo orden.\n' + '\n'.join(f'{k + 1}. {c["texto"]}' for k, c in enumerate(sin_nota)))
    notas = [int(x) for x in re.findall(r'\d+', r_)]
    if len(notas) == len(sin_nota):
        for c, n_ in zip(sin_nota, notas): c['nota'] = n_
malas_c = [c for c in citas_ok if not calidad_frase(c['texto']) or c.get('nota', 10) < 7]
if malas_c:
    citas_ok = [c for c in citas_ok if c not in malas_c]
    acciones.append(f'Retiré {len(malas_c)} frases aprobadas que tenían restos de escaneo o eran técnicas; no saldrán en redes.')
    autodesc[:0] = [{'fecha': HOY, 'id': c['id'], 'tipo': 'cita', 'titulo': c['texto'][:160], 'url': c['url'], 'motivo': 'Frase con restos de escaneo o demasiado técnica para redes'} for c in malas_c]
if nuevas_citas: acciones.append(f'Pasé {nuevas_citas} frases aprobadas al marketing: saldrán en vídeos e imágenes con enlace al libro.')
guardar('citas.json', citas_ok[:2000])
# ---------- 18. Curiosidades para Shorts y Reels: Gemini escribe guiones cortos y rigurosos; tú los apruebas ----------
TEMAS_CUR = ['un sesgo cognitivo', 'un experimento clásico de la historia de la psicología', 'cómo funciona la memoria', 'el sueño y el cerebro', 'las emociones',
             'los hábitos', 'la atención y la concentración', 'la ansiedad', 'la autoestima', 'el estrés', 'la neuroplasticidad', 'la motivación', 'el aprendizaje', 'la soledad', 'la felicidad']
if nuevas_curios: acciones.append(f'Pasé {nuevas_curios} curiosidades aprobadas a YouTube, Reels y TikTok.')
guardar('curiosidades.json', curios_ok[:1000])
def verificar_cur(c):
    rev = gemini_base('Eres verificador de divulgación científica. ¿Es correcta, verificable y no exagerada esta curiosidad de psicología? '
                      f'Gancho: {c["titulo"]}\nTexto: {c.get("resumen", "")}\nFuente: {c.get("fuente", "")}\n'
                      'Responde SOLO con JSON: {"correcta": true o false, "confianza": <1 a 10>, "motivo": "<una frase>"}', 300, 0)
    mv = re.search(r'\{.*\}', rev, re.S)
    try: return json.loads(mv.group(0)) if mv else {}
    except Exception: return {}
if os.environ.get('GEMINI_API_KEY'):
    auto_c2 = 0
    for c in [p for p in pend if p['tipo'] == 'curiosidad' and not p.get('verificada')][:6]:
        v_ = verificar_cur(c); c['verificada'] = HOY
        if v_.get('correcta') is True and int(v_.get('confianza') or 0) >= 9:
            vistos.add(c['id']); curios_ok.insert(0, dict(c, fecha=HOY, auto=True, verificacion=str(v_.get('motivo', ''))[:200])); auto_c2 += 1
        elif v_.get('correcta') is False:
            vistos.add(c['id']); autodesc.insert(0, {'fecha': HOY, 'id': c['id'], 'tipo': 'curiosidad', 'titulo': c['titulo'][:160], 'url': c['url'], 'motivo': 'La verificación encontró un error: ' + str(v_.get('motivo', ''))[:200]})
        elif v_: c['motivo'] = 'Gemini no está del todo seguro (' + str(v_.get('motivo', ''))[:160] + '). Revísala tú.'
    pend = [p for p in pend if p['id'] not in vistos]
    if auto_c2: acciones.append(f'Verifiqué y publiqué sola {auto_c2} curiosidades que estaban en la cola.')
    guardar('curiosidades.json', curios_ok[:1000])
if os.environ.get('GEMINI_API_KEY') and sum(1 for p in pend if p['tipo'] == 'curiosidad') < 10 and ESTADO.get('curiosidades') != HOY:
    usados = {c.get('fuente_id') for c in curios_ok} | {p.get('fuente_id') for p in pend}
    fuentes = [('estudio', x) for x in aprob if x['tipo'] == 'estudio' and x['id'] not in usados][:2]
    dia = AHORA.timetuple().tm_yday
    fuentes += [('tema', {'id': f'tema-{dia}-{k}', 'titulo': TEMAS_CUR[(dia * 3 + k) % len(TEMAS_CUR)]}) for k in range(4 - len(fuentes))]
    hechas_c = 0; auto_cur = 0
    for clase, f in fuentes:
        base = (f'Basándote SOLO en este estudio publicado:\nTítulo: {f["titulo"]}\nRevista: {f.get("editorial", "")}\nResumen: {f.get("resumen", "")[:1500]}'
                if clase == 'estudio' else f'Tema: {f["titulo"]}. Usa solo hechos bien establecidos en psicología, citando de dónde salen (autor y año o el experimento).')
        r = gemini_base('Escribe una curiosidad para un vídeo corto (YouTube Shorts, Reels y TikTok) de AURZANE, divulgación de psicología en español de España, '
                        'sin rayas largas, sin exagerar y sin consejos médicos. ' + base + '\nResponde SOLO con JSON: {"gancho": "<pregunta o dato que enganche, máximo 70 caracteres>", '
                        '"dato": "<la curiosidad, máximo 150 caracteres>", "explicacion": "<2 o 3 frases claras, máximo 300 caracteres>", "fuente": "<autor y año, o revista>", '
                        '"hashtags": ["<4 hashtags sin #>"]}', 700, 0.4)
        m = re.search(r'\{.*\}', r, re.S)
        try: j = json.loads(m.group(0)) if m else {}
        except Exception: j = {}
        if not (j.get('gancho') and j.get('dato')): continue
        cid = 'cur-' + hashlib.md5((j['gancho'] + j['dato']).encode()).hexdigest()[:10]
        if cid in ya or cid in vistos: continue
        ya.add(cid); hechas_c += 1
        rev = gemini_base('Eres verificador de divulgación científica. ¿Es correcta, verificable y no exagerada esta curiosidad de psicología? '
                          f'Gancho: {j["gancho"]}\nDato: {j["dato"]}\nExplicación: {j.get("explicacion", "")}\nFuente: {j.get("fuente", "")}\n'
                          'Responde SOLO con JSON: {"correcta": true o false, "confianza": <1 a 10>, "motivo": "<una frase>"}', 300, 0)
        mv = re.search(r'\{.*\}', rev, re.S)
        try: v_ = json.loads(mv.group(0)) if mv else {}
        except Exception: v_ = {}
        if v_.get('correcta') is True and int(v_.get('confianza') or 0) >= 9:
            vistos.add(cid); curios_ok.insert(0, {'id': cid, 'tipo': 'curiosidad', 'titulo': j['gancho'][:90], 'dato': j['dato'][:200], 'resumen': (j['dato'] + ' ' + j.get('explicacion', ''))[:520],
                'fuente': str(j.get('fuente', ''))[:140], 'hashtags': [re.sub(r'\W', '', str(h)) for h in (j.get('hashtags') or [])][:4], 'fuente_id': f['id'],
                'url': ('https://aurzane.com/biblioteca/recientes/' + f['id'] + '/') if clase == 'estudio' else 'https://mind.aurzane.com/', 'fecha': HOY, 'auto': True, 'verificacion': str(v_.get('motivo', ''))[:200]})
            auto_cur += 1; continue
        if v_.get('correcta') is False:
            autodesc.insert(0, {'fecha': HOY, 'id': cid, 'tipo': 'curiosidad', 'titulo': j['gancho'][:160], 'url': 'https://mind.aurzane.com/', 'motivo': 'La verificación encontró un error: ' + str(v_.get('motivo', ''))[:200]}); vistos.add(cid); continue
        pend.append({'id': cid, 'tipo': 'curiosidad', 'titulo': j['gancho'][:90], 'dato': j['dato'][:200], 'resumen': (j['dato'] + ' ' + j.get('explicacion', ''))[:520],
                     'fuente': str(j.get('fuente', ''))[:140], 'hashtags': [re.sub(r'\W', '', str(h)) for h in (j.get('hashtags') or [])][:4], 'fuente_id': f['id'],
                     'url': ('https://aurzane.com/biblioteca/recientes/' + f['id'] + '/') if clase == 'estudio' else 'https://mind.aurzane.com/', 'portada': f.get('portada', ''), 'tema': 'curiosidad', 'idioma': 'es',
                     'autores': str(j.get('fuente', ''))[:140], 'motivo': 'Guion escrito por Gemini a partir de ' + ('un estudio que aprobaste' if clase == 'estudio' else 'un tema de psicología') + '. Revisa que el dato sea correcto antes de aprobar.'})
    ESTADO['curiosidades'] = HOY
    if hechas_c: acciones.append(f'Escribí {hechas_c} curiosidades para vídeos cortos: {auto_cur} verificadas y publicadas solas, el resto en la cola por si quieres revisarlas.')
    guardar('curiosidades.json', curios_ok[:1000])
# ---------- 15b. Artículos escritos por Gemini, publicados solos en su mundo según el tema ----------
# Uno al día a partir de estudios en acceso abierto de la biblioteca o de curiosidades verificadas. Gemini lo escribe, elige
# el mundo que le corresponde por tema (MIND, LIVE, LEARN, NEXUS o BUILD) y otra pasada lo revisa. Con nota 8 o más se publica
# sin esperar aprobación en aurzane.com/articulos/<slug>/ (con el diseño de los demás artículos), aparece en la portada de su
# mundo y en el índice de artículos; si existe el secreto SUPABASE_SERVICE_KEY también se guarda en Contenido del admin.
SB_URL = 'https://chtfpqwrrarfdjcivlad.supabase.co'
SB_SRV = os.environ.get('SUPABASE_SERVICE_KEY', '').strip()
MUNDOS_A = {'mind': ('MIND', 'mind.aurzane.com', 'salud mental, emociones, personalidad, relaciones, estrés, ansiedad, autoestima, psicología'),
            'live': ('LIVE', 'live.aurzane.com', 'bienestar físico, hábitos, sueño, alimentación, ejercicio, longevidad, equilibrio vida-trabajo'),
            'learn': ('LEARN', 'learn.aurzane.com', 'aprendizaje, memoria, métodos de estudio, enseñanza, motivación para aprender'),
            'nexus': ('NEXUS', 'nexus.aurzane.com', 'universidades, carreras, orientación vocacional, tecnología, inteligencia artificial, ciencia aplicada'),
            'build': ('BUILD', 'build.aurzane.com', 'vivienda, trabajo, dinero, emprendimiento, ciudades, proyectos')}
art_hechos = leer('articulos_ai.json', [])
# Tests de AURZANE a los que puede llevar un artículo (atraen gente desde Google y la llevan a hacer el test)
TESTS_A = {'ansiedad': ('https://mind.aurzane.com/test-de-ansiedad/', 'Test de ansiedad (GAD-7)'), 'depresion': ('https://mind.aurzane.com/test-de-depresion/', 'Test de depresión (PHQ-9)'),
           'autoestima': ('https://mind.aurzane.com/test-de-autoestima/', 'Test de autoestima (Rosenberg)'), 'autocompasion': ('https://mind.aurzane.com/test-de-autocompasion/', 'Test de autocompasión'),
           'autoeficacia': ('https://mind.aurzane.com/test-de-autoeficacia/', 'Test de autoeficacia'), 'burnout': ('https://mind.aurzane.com/test-de-burnout/', 'Test de burnout'),
           'estres': ('https://mind.aurzane.com/test-de-estres/', 'Test de estrés (DASS-21)'), 'resiliencia': ('https://mind.aurzane.com/test-de-resiliencia/', 'Test de resiliencia'),
           'satisfaccion': ('https://mind.aurzane.com/test-de-satisfaccion-con-la-vida/', 'Test de satisfacción con la vida'), 'soledad': ('https://mind.aurzane.com/test-de-soledad/', 'Test de soledad'),
           'tdah': ('https://mind.aurzane.com/test-de-tdah/', 'Test de TDAH en adultos (ASRS)'), 'personalidad': ('https://mind.aurzane.com/test-de-personalidad/', 'Test de personalidad'),
           'bienestar': ('https://live.aurzane.com/test-de-bienestar/', 'Test de bienestar (OMS-5)'), 'habitos': ('https://live.aurzane.com/test-de-habitos/', 'Test de hábitos'),
           'sueno': ('https://live.aurzane.com/test-de-sueno/', 'Test de sueño'), 'vocacional': ('https://ovp.aurzane.com/portal.html', 'Test vocacional OVP')}
# Guías prácticas que la gente busca en Google, cada una ligada a su test (una de los dos artículos diarios es una guía)
GUIAS_A = [('Cómo calmar la ansiedad en el momento: técnicas con respaldo científico', 'ansiedad', 'mind'), ('Diferencia entre estrés y ansiedad y cómo saber cuál tienes', 'ansiedad', 'mind'),
           ('Señales de depresión que a menudo pasan desapercibidas', 'depresion', 'mind'), ('Qué hacer cuando no tienes ganas de nada', 'depresion', 'mind'),
           ('Cómo mejorar la autoestima con hábitos diarios', 'autoestima', 'mind'), ('Autoestima baja en adultos: de dónde viene y cómo se trabaja', 'autoestima', 'mind'),
           ('Cómo dejar de ser tan duro contigo mismo: la autocompasión explicada', 'autocompasion', 'mind'), ('Confiar en tus capacidades: qué es la autoeficacia y cómo reforzarla', 'autoeficacia', 'mind'),
           ('Síntomas de burnout y cómo recuperarte', 'burnout', 'mind'), ('Agotamiento por los estudios: cómo detectarlo a tiempo', 'burnout', 'learn'),
           ('Cómo reducir el estrés en el trabajo con cambios pequeños', 'estres', 'mind'), ('Qué le hace el estrés crónico a tu cuerpo', 'estres', 'live'),
           ('Cómo ser más resiliente después de una mala racha', 'resiliencia', 'mind'), ('Qué hace que una persona se sienta satisfecha con su vida', 'satisfaccion', 'mind'),
           ('Cómo superar la soledad cuando vives en una ciudad nueva', 'soledad', 'mind'), ('Sentirse solo rodeado de gente: por qué pasa', 'soledad', 'mind'),
           ('TDAH en adultos: síntomas que confundimos con despiste', 'tdah', 'mind'), ('Trucos de concentración que funcionan si te distraes con facilidad', 'tdah', 'learn'),
           ('Los cinco grandes rasgos de personalidad explicados sin tecnicismos', 'personalidad', 'mind'), ('Cómo medir tu bienestar emocional y por qué conviene hacerlo', 'bienestar', 'live'),
           ('Hábitos diarios que más mejoran el ánimo según la evidencia', 'habitos', 'live'), ('Cómo crear un hábito y que dure', 'habitos', 'live'),
           ('Cuántas horas hay que dormir según tu edad', 'sueno', 'live'), ('Insomnio: qué hacer cuando no puedes dormir', 'sueno', 'live'),
           ('Cómo elegir carrera si no sabes qué estudiar', 'vocacional', 'nexus'), ('Tests vocacionales: qué miden y para qué sirven de verdad', 'vocacional', 'nexus')]
# Guías de BUILD y LIVE (etapa 3 de la auditoría, tarea 41): cada una lleva a la calculadora de AURZANE del tema
CALC_A = {'hipoteca': ('https://build.aurzane.com/calculadora-hipoteca/', 'calculadora de hipoteca'), 'sueldo': ('https://build.aurzane.com/calculadora-sueldo-neto/', 'calculadora de sueldo neto'),
          'finiquito': ('https://build.aurzane.com/calculadora-finiquito/', 'calculadora de finiquito'), 'compra': ('https://build.aurzane.com/calculadora-gastos-compra-vivienda/', 'calculadora de gastos de compra de vivienda'),
          'alquiler': ('https://build.aurzane.com/calculadora-rentabilidad-alquiler/', 'calculadora de rentabilidad del alquiler'), 'ahorro': ('https://build.aurzane.com/calculadora-ahorro/', 'calculadora de ahorro'),
          'jubilacion': ('https://build.aurzane.com/calculadora-jubilacion/', 'calculadora de jubilación'), 'interes': ('https://build.aurzane.com/calculadora-interes-compuesto/', 'calculadora de interés compuesto'),
          'reforma': ('https://build.aurzane.com/calculadora-reforma/', 'calculadora de reforma'), 'imc': ('https://live.aurzane.com/calculadora-imc/', 'calculadora de IMC'),
          'agua': ('https://live.aurzane.com/calculadora-agua/', 'calculadora de agua'), 'calorias': ('https://live.aurzane.com/calculadora-calorias/', 'calculadora de calorías'),
          'ovulacion': ('https://live.aurzane.com/calculadora-ovulacion/', 'calculadora de ovulación'), 'embarazo': ('https://live.aurzane.com/calculadora-embarazo/', 'calculadora de embarazo'),
          'sueno_c': ('https://live.aurzane.com/calculadora-sueno/', 'calculadora de sueño'), 'peso': ('https://live.aurzane.com/calculadora-peso-ideal/', 'calculadora de peso ideal')}
GUIAS_MUNDO = [('Cómo calcular cuánta hipoteca puedes pagar sin ahogarte', 'hipoteca', 'build'), ('Gastos de comprar una vivienda en España además del precio', 'compra', 'build'),
               ('Del sueldo bruto al neto: qué te descuentan y por qué', 'sueldo', 'build'), ('Cómo se calcula el finiquito y qué conceptos incluye', 'finiquito', 'build'),
               ('Cómo calcular la rentabilidad real de un piso en alquiler', 'alquiler', 'build'), ('Cómo crear un fondo de emergencia paso a paso', 'ahorro', 'build'),
               ('Interés compuesto explicado con ejemplos sencillos', 'interes', 'build'), ('Cuánto cuesta reformar una vivienda y cómo presupuestarlo', 'reforma', 'build'),
               ('Cómo planificar el ahorro para la jubilación desde joven', 'jubilacion', 'build'), ('Cuánta agua hay que beber al día de verdad', 'agua', 'live'),
               ('Qué indica el IMC y qué no te dice', 'imc', 'live'), ('Cuántas calorías necesitas y por qué varían tanto', 'calorias', 'live'),
               ('Días fértiles: cómo saber cuándo ovulas', 'ovulacion', 'live'), ('Cómo calcular la fecha probable de parto y las semanas de embarazo', 'embarazo', 'live'),
               ('A qué hora acostarte para despertar descansado: los ciclos de sueño', 'sueno_c', 'live'), ('Peso ideal: qué fórmulas existen y cuánto fiarse de ellas', 'peso', 'live')]
# temas que la gente busca en Google y donde AURZANE sale lejos (seo/seo.py, Search Console): van primero
# cada tema puede ir dirigido a un país (motor de crecimiento por países de seo/seo.py)
PAIS_GUIA = {}
try:
    _temas_seo = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'seo', 'temas.json'), encoding='utf-8'))
    PAIS_GUIA = {t['titulo']: t for t in _temas_seo if t.get('pais')}
    GUIAS_A = [(t['titulo'], t['test'] if t.get('test') in TESTS_A else '', t['mundo']) for t in _temas_seo][::-1] + GUIAS_A
except Exception: _temas_seo = []
def caja_test(clave):
    if clave not in TESTS_A: return ''
    u, n = TESTS_A[clave]
    return (f'\n      <aside class="az-cta-test" style="margin:34px 0;padding:22px 24px;border-radius:18px;background:linear-gradient(150deg,#2a1f63,#5B43B8);color:#fff">'
            f'<p style="margin:0 0 4px;font-size:.8rem;font-weight:700;letter-spacing:.05em;opacity:.8">PONLO A PRUEBA</p><p style="margin:0 0 14px;font-size:1.15rem;font-weight:600;line-height:1.35">Haz el {html.escape(n)}: gratis, anónimo y con tu resultado explicado al momento.</p>'
            f'<a href="{u}" style="display:inline-block;background:#FFD9A0;color:#1b1440;font-weight:700;text-decoration:none;padding:11px 20px;border-radius:99px">Hacer el test</a></aside>')
# Tuteo siempre (nunca voseo): mismas listas que ai/parches/voseo.py, aplicadas antes de publicar cada artículo.
def _listas_voseo():
    import ast
    try:
        arbol = ast.parse(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'parches', 'voseo.py'), encoding='utf-8').read())
        v = {n.targets[0].id: ast.literal_eval(n.value) for n in arbol.body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id in ('M', 'P')}
        return v.get('M', {}), v.get('P', [])
    except Exception: return {}, []
_VM, _VP = _listas_voseo()
_VPAT = re.compile(r'(?<![\wáéíóúñ])(' + '|'.join(sorted(_VM, key=len, reverse=True)) + r')(?![\wáéíóúñ])', re.I) if _VM else None
def tutear(t):
    for a_, b_ in _VP: t = t.replace(a_, b_)
    return _VPAT.sub(lambda m: (lambda r: r[0].upper() + r[1:] if m.group(1)[0].isupper() else r)(_VM[m.group(1).lower()]), t) if _VPAT else t
def md_html(t):
    """Markdown sencillo a HTML (títulos, listas, negrita, cursiva y enlaces), escapando el resto."""
    def linea(x):
        x = html.escape(x, quote=False)
        x = re.sub(r'\[([^\]]+)\]\((https?://[^)\s]+)\)', r'<a href="\2" target="_blank" rel="noopener">\1</a>', x)
        x = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', x); x = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', r'<em>\1</em>', x)
        return x
    out, lista = [], []
    for bl in re.split(r'\n\s*\n', t.strip()):
        ls = [l.strip() for l in bl.strip().split('\n') if l.strip()]
        if not ls: continue
        if ls[0].startswith('#'):
            out.append('<h2>' + linea(ls[0].lstrip('#').strip()) + '</h2>'); ls = ls[1:]
            if not ls: continue
        if all(re.match(r'^([-*•]|\d+[.)])\s+', l) for l in ls):
            out.append('<ul>' + ''.join('<li>' + linea(re.sub(r'^([-*•]|\d+[.)])\s+', '', l)) + '</li>' for l in ls) + '</ul>')
        else: out.append('<p>' + linea(' '.join(ls)) + '</p>')
    return '\n'.join('      ' + x for x in out)
MUNDOS_REVISION = ('mind', 'live', 'build')   # salud y dinero: lo que la IA escribe aquí necesita revisión humana (auditoría 16/11/2026; BUILD desde 17/11/2026)
def revision_pendiente(a): return a.get('mundo') in MUNDOS_REVISION and a.get('revision') != 'aprobada'
def pagina_articulo(a):
    nombre, host, _ = MUNDOS_A[a['mundo']]
    url = f'https://aurzane.com/articulos/{a["slug"]}/'
    cuerpo = re.sub(r'\n*Fuente:.*$', '', tutear(a['cuerpo']).strip(), flags=re.S)
    fuentes = ''.join(f'<div class="source-item"><a href="{html.escape(f_["url"])}" target="_blank" rel="noopener">{html.escape(f_["titulo"])}</a><div class="src-meta">{html.escape(f_.get("meta", ""))}</div></div>' for f_ in a.get('fuentes', []))
    jl = json.dumps({'@context': 'https://schema.org', '@type': 'Article', 'headline': a['titulo'], 'description': a['resumen'], 'datePublished': a['fecha'], 'inLanguage': 'es',
                     'articleSection': a.get('categoria', ''), 'publisher': {'@type': 'Organization', 'name': 'AURZANE'}, 'author': {'@type': 'Organization', 'name': 'AURZANE'},
                     'mainEntityOfPage': {'@type': 'WebPage', '@id': url}}, ensure_ascii=False)
    pend_rev = revision_pendiente(a)
    if a.get('revision') == 'aprobada':
        jl = jl[:-1] + ', "reviewedBy": {"@type": "Person", "name": "Adrian Sánchez Samaniego", "jobTitle": "Psicólogo clínico"}}'
    rep = {'{{TITULO}}': html.escape(a['titulo']), '{{RESUMEN}}': html.escape(a['resumen']), '{{URL}}': url, '{{IMAGEN}}': html.escape(a.get('imagen') or 'https://aurzane.com/og-portada.jpg'),
           '{{JSONLD}}': jl.replace('</', '<\\/'), '{{HOST}}': host, '{{MUNDO}}': nombre, '{{TITULO_CORTO}}': html.escape(a['titulo'][:60] + ('…' if len(a['titulo']) > 60 else '')),
           '{{CATEGORIA}}': html.escape(a.get('categoria') or 'Divulgación'), '{{MINUTOS}}': str(max(2, round(len(cuerpo.split()) / 200))), '{{FECHA}}': html.escape(a['fecha']),
           '{{HERO}}': f'<div class="art-hero"><img src="{html.escape(a["imagen"])}" alt="{html.escape(a.get("categoria") or "")}" loading="lazy"></div>' if a.get('imagen') else '',
           '{{CUERPO}}': md_html(cuerpo) + caja_test(a.get('test', '')), '{{FUENTES}}': fuentes}
    h_ = open(os.path.join(D, 'plantilla_articulo.html'), encoding='utf-8').read()
    for k_, v_ in rep.items(): h_ = h_.replace(k_, v_)
    _aviso_ia = 'Artículo de divulgación redactado con ayuda de inteligencia artificial a partir de la fuente citada y revisado automáticamente.'
    if pend_rev:   # salud sin revisión humana: fuera de Google y con aviso claro hasta que se apruebe en el admin (Contenido)
        h_ = h_.replace('<title>', '<meta name="robots" content="noindex, follow">\n<title>', 1)
        h_ = h_.replace(_aviso_ia, 'Artículo de divulgación redactado con ayuda de inteligencia artificial a partir de la fuente citada. Pendiente de revisión por el psicólogo clínico de AURZANE.')
    elif a.get('revision') == 'aprobada':
        h_ = h_.replace(_aviso_ia, 'Artículo de divulgación redactado con ayuda de inteligencia artificial a partir de la fuente citada y revisado por Adrian Sánchez Samaniego' + ('.' if a.get('mundo') == 'build' else ', psicólogo clínico.'))
    os.makedirs(f'{OUT}/articulos-ai/{a["slug"]}', exist_ok=True)
    open(f'{OUT}/articulos-ai/{a["slug"]}/index.html', 'w', encoding='utf-8').write(h_)
_ah = ESTADO.get('art_dia', {}) if isinstance(ESTADO.get('art_dia'), dict) else {}
_ah = {HOY: _ah.get(HOY, {'hechos': 0, 'intentos': 0})}; ESTADO['art_dia'] = _ah
# hasta 2 artículos al día; si la IA falla (cupo, nota baja) se reintenta en la siguiente revisión, máximo 6 intentos al día
# menos y mejores (auditoría, fase 3, tarea 54): 1 artículo al día y 1 más solo si hay un tema pendiente de lo que la gente busca en Google
_usados_prev = {a.get('fuente_id') for a in art_hechos} | {a.get('fuente_id') for a in autodesc if a.get('tipo') == 'articulo'}
LIMITE_A = 1 + min(1, sum(1 for t in _temas_seo if 'guia-' + hashlib.md5(t['titulo'].encode()).hexdigest()[:8] not in _usados_prev))
# Pausa (29/11/2026, decisión de Adrian para la revisión de AdSense): no se crean artículos nuevos automáticos mientras exista
# ai/pausa_articulos.txt. Se publicarán solo guías y artículos revisados. Para reanudar: mover ese archivo a eliminar/.
PAUSA_A = os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pausa_articulos.txt'))
if PAUSA_A: print('Artículos automáticos en pausa (ai/pausa_articulos.txt)')
if not PAUSA_A and (os.environ.get('GEMINI_API_KEY') or os.environ.get('GITHUB_TOKEN')) and _ah[HOY]['hechos'] < LIMITE_A and _ah[HOY]['intentos'] < LIMITE_A * 3:
    usados_a = {a.get('fuente_id') for a in art_hechos} | {a.get('fuente_id') for a in autodesc if a.get('tipo') == 'articulo'}
    guias_libres = [('guia', {'id': 'guia-' + hashlib.md5(t.encode()).hexdigest()[:8], 'titulo': t, 'test': k, 'mundo': m}) for t, k, m in GUIAS_A
                    if 'guia-' + hashlib.md5(t.encode()).hexdigest()[:8] not in usados_a]
    guias_libres += [('guia', {'id': 'guia-' + hashlib.md5(t.encode()).hexdigest()[:8], 'titulo': t, 'test': '', 'calc': k, 'mundo': m}) for t, k, m in GUIAS_MUNDO
                     if 'guia-' + hashlib.md5(t.encode()).hexdigest()[:8] not in usados_a]
    _hace7 = (datetime.date.fromisoformat(HOY) - datetime.timedelta(days=7)).isoformat()
    for _mw in ('build', 'live'):   # LIVE y BUILD también reciben artículos: si llevan una semana sin ninguno, su guía va primero
        if not any(x.get('mundo') == _mw and x.get('fecha', '') >= _hace7 for x in art_hechos):
            _g = [x for x in guias_libres if x[1]['mundo'] == _mw][:1]
            guias_libres = _g + [x for x in guias_libres if x not in _g]
    otras_a = ([('estudio', x) for x in aprob if x['tipo'] == 'estudio' and x['id'] not in usados_a and x.get('resumen')][:2] +
               [('curiosidad', x) for x in curios_ok if x['id'] not in usados_a][:1])
    # primero las guías prácticas ligadas a un test o calculadora; los estudios, en días alternos
    fuentes_a = (otras_a + guias_libres[:4]) if (datetime.date.fromisoformat(HOY).toordinal() % 2 and _ah[HOY]['hechos'] == 0) else (guias_libres[:4] + otras_a)
    titulos_previos = '; '.join(a['titulo'] for a in art_hechos[:30])
    for clase, f in fuentes_a:
        if _ah[HOY]['intentos'] >= LIMITE_A * 3 or _ah[HOY]['hechos'] >= LIMITE_A: break
        _ah[HOY]['intentos'] += 1
        enlace_f = f'https://aurzane.com/biblioteca/recientes/{f["id"]}/' if clase == 'estudio' else (f.get('url') or '')
        base = (f'Estudio publicado en acceso abierto:\nTítulo: {f["titulo"]}\nAutores: {f.get("autores", "")}\nRevista: {f.get("editorial", "")} ({f.get("anio", "")})\nResumen: {f.get("resumen", "")[:2500]}'
                if clase == 'estudio' else
                (f'Guía práctica sobre: {f["titulo"]}. No hay una fuente única: usa solo conocimiento científico muy establecido (guías clínicas, consensos), sin cifras inventadas. '
                 f'El mundo es {f["mundo"]}. ' + (f'Menciona de forma natural, una sola vez, que en AURZANE hay un test gratuito para orientarse ({TESTS_A[f["test"]][1]}).' if f.get('test') in TESTS_A else '')
                 + (f'Menciona de forma natural, una sola vez, la {CALC_A[f["calc"]][1]} gratuita de AURZANE con este enlace en Markdown: [{CALC_A[f["calc"]][1]}]({CALC_A[f["calc"]][0]}). ' if f.get('calc') in CALC_A else '')
                 + ('Es un tema de dinero o vivienda en España: explica conceptos y cómo calcularlos, sin recomendar productos financieros concretos ni dar consejo de inversión personalizado; '
                    'si citas impuestos, tipos o límites legales, di que cambian y que conviene comprobarlos en la fuente oficial (Agencia Tributaria, Seguridad Social, BOE o la comunidad autónoma). '
                    if f.get('mundo') == 'build' else ''))
                if clase == 'guia' else f'Curiosidad verificada: {f["titulo"]}. {f.get("resumen", "")} Fuente: {f.get("fuente", "")}')
        if clase == 'guia': enlace_f = ''
        _pg = PAIS_GUIA.get(f.get('titulo')) if clase == 'guia' else None
        _variante = (f'español neutro y natural con tuteo (tú, nunca vos ni voseo: escribe «puedes», «elige», «descubre») para lectores de {_pg["pais_nombre"]}, con los términos, instituciones y exámenes propios de ese país cuando vengan al caso (sin inventar datos concretos como fechas o precios)'
                     if _pg and _pg.get('pais_nombre') and _pg.get('pais') != 'ESP' else 'español de España con tuteo (tú)')
        _crisis = (_pg or {}).get('crisis') or 'Si el tema toca malestar intenso, añade que puedes llamar al 024 (España). '
        _quien = ('una web de divulgación práctica sobre dinero, trabajo y vivienda' if f.get('mundo') == 'build' else
                  'una web de divulgación sobre salud y hábitos dirigida por un psicólogo clínico' if f.get('mundo') == 'live' else 'una web de divulgación de psicología dirigida por un psicólogo clínico')
        r = gemini_base('Eres redactor de AURZANE, ' + _quien + '. Escribe un artículo original en ' + _variante + ', '
                        'cálido y riguroso, de 600 a 900 palabras, sin rayas largas, sin diagnosticar ni recomendar medicación, para personas sin formación. '
                        'Usa SOLO lo que dice la fuente y conocimiento muy establecido; no inventes cifras. Estructura en Markdown: introducción, 3 o 4 secciones con "## " '
                        'y una sección final "## Qué puedes hacer hoy" con 3 ideas prácticas en lista. No incluyas la fuente en el cuerpo. '
                        + _crisis + base +
                        '\nElige el mundo de AURZANE que corresponde por tema: ' + '; '.join(f'{k}: {v[2]}' for k, v in MUNDOS_A.items()) +
                        ('\nNo repitas temas ya publicados: ' + titulos_previos if titulos_previos else '') +
                        '\nResponde SOLO con JSON: {"titulo": "<máx 70 caracteres>", "resumen": "<máx 155 caracteres>", "slug": "<palabras-con-guiones>", '
                        '"mundo": "mind|live|learn|nexus|build", "categoria": "<una o dos palabras>", "test": "<' + '|'.join(TESTS_A) + '|ninguno: el test de AURZANE más relacionado>", "cuerpo": "<markdown>"}', 2600, 0.5)
        m = re.search(r'\{.*\}', r, re.S)
        try: j = json.loads(m.group(0)) if m else {}
        except Exception: j = {}
        if not (j.get('titulo') and len(j.get('cuerpo', '')) > 1500): continue
        j['cuerpo'] = j['cuerpo'].replace('—', ',').replace('–', ',')
        for _k in ('titulo', 'resumen', 'cuerpo'):
            if j.get(_k): j[_k] = tutear(j[_k])
        j['slug'] = re.sub(r'[^a-z0-9-]+', '-', j.get('slug', '').lower()).strip('-')[:70] or hashlib.md5(j['titulo'].encode()).hexdigest()[:10]
        if any(a['slug'] == j['slug'] for a in art_hechos) or get(f'https://aurzane.com/articulos/{j["slug"]}/')[0] == 200: j['slug'] += '-' + HOY[5:].replace('-', '')
        j['mundo'] = j.get('mundo') if j.get('mundo') in MUNDOS_A else 'mind'
        if clase == 'guia': j['mundo'] = f['mundo']; j['test'] = f['test']
        j['test'] = j.get('test') if j.get('test') in TESTS_A else ''
        rv = gemini_base('Eres el revisor científico de AURZANE. Puntúa de 1 a 10 este artículo de divulgación: exactitud respecto a la fuente, ausencia de exageraciones, '
                         'utilidad para el lector, claridad y que no diagnostique ni sustituya a un profesional. Fuente:\n' + base[:2500] + '\n\nArtículo:\n' + j['cuerpo'][:7000] +
                         '\nResponde SOLO con JSON: {"nota": <1-10>, "motivo": "<una frase>"}', 300, 0)
        mv = re.search(r'\{.*\}', rv, re.S)
        try: v_ = json.loads(mv.group(0)) if mv else {}
        except Exception: v_ = {}
        nota_a = int(v_.get('nota') or 0)
        aid = 'art-' + hashlib.md5(j['slug'].encode()).hexdigest()[:10]
        if nota_a < 8:
            autodesc.insert(0, {'fecha': HOY, 'id': aid, 'tipo': 'articulo', 'fuente_id': f['id'], 'titulo': j['titulo'][:160], 'url': '', 'motivo': f'La revisión le dio {nota_a or "sin nota"}/10: ' + str(v_.get('motivo', ''))[:200]})
            continue
        a = {'id': aid, 'slug': j['slug'], 'mundo': j['mundo'], 'titulo': j['titulo'][:120], 'resumen': j.get('resumen', '')[:200], 'categoria': str(j.get('categoria', ''))[:40],
             'cuerpo': j['cuerpo'], 'fecha': HOY, 'nota': nota_a, 'fuente_id': f['id'], 'imagen': f.get('portada') or '', 'test': j.get('test', ''),
             'fuentes': [{'titulo': f['titulo'][:200], 'url': enlace_f, 'meta': ' · '.join(str(x) for x in (f.get('autores', '')[:120], f.get('editorial', ''), f.get('anio', '')) if x) or str(f.get('fuente', ''))}] if enlace_f else []}
        art_hechos.insert(0, a); _ah[HOY]['hechos'] += 1
        nov.insert(0, {'fecha': HOY, 'url': f'https://aurzane.com/articulos/{a["slug"]}/', 'titulo': 'Artículo: ' + a['titulo']})
        if a['mundo'] in MUNDOS_REVISION: a['revision'] = 'pendiente'
        acciones.append(f'Publiqué el artículo «{a["titulo"]}» en {MUNDOS_A[a["mundo"]][0]} (revisión {nota_a}/10)' + (', pendiente de tu revisión en Contenido: hasta que lo publiques allí no sale en Google.' if a.get('revision') == 'pendiente' else '.'))
        if SB_SRV:
            fila = {'mundo': a['mundo'], 'slug': a['slug'], 'titulo': a['titulo'], 'resumen': a['resumen'], 'cuerpo': a['cuerpo'], 'categoria': a['categoria'] or None,
                    'estado': 'borrador' if a['mundo'] in MUNDOS_REVISION else 'publicado', 'publicado_at': AHORA.isoformat()}
            st_a, b_a, _, _ = get(SB_URL + '/rest/v1/articulos', {'apikey': SB_SRV, 'Authorization': 'Bearer ' + SB_SRV, 'Content-Type': 'application/json', 'Prefer': 'return=minimal'},
                                  datos=json.dumps(fila).encode(), metodo='POST', t=30)
            if st_a not in (200, 201, 204): print('::notice title=AI::no se guardó en Contenido', st_a, b_a[:120])
        break   # uno por revisión
    ESTADO['articulo'] = HOY
    print(f'::notice title=AI::Artículos hoy: {_ah[HOY]["hechos"]} publicados en {_ah[HOY]["intentos"]} intentos')
    guardar('articulos_ai.json', art_hechos[:2000])
# espacio de las papeleras «eliminar» (nunca se borra nada; se avisa si pasan de 1 GB para que decidas)
try:
    if ESTADO.get('papelera_dia') != HOY:
        _du = remoto('du -sm www/*/eliminar 2>/dev/null')
        _mb = sum(int(l.split()[0]) for l in _du.splitlines() if l.split() and l.split()[0].isdigit())
        if _mb > 1024: acciones.append(f'Las carpetas «eliminar» ocupan {_mb} MB en el servidor. Revísalas cuando puedas: nada se ha borrado.')
        ESTADO['papelera_dia'] = HOY
except Exception as _e: print('papelera:', _e)
# visitas de ayer (medición sin cookies de aurzane-paleta.js): un resumen al día en el registro de actividad
try:
    _ayer = (AHORA.date() - datetime.timedelta(days=1)).isoformat()
    if ESTADO.get('visitas_dia') != _ayer:
        _v = json.loads(remoto(f'cat www/aurzane.com/privado-ai/visitas/{_ayer}.json 2>/dev/null') or '{}')
        if _v.get('vistas'):
            _tot = sum(_v['vistas'].values()); _top = sorted(_v['vistas'].items(), key=lambda x: -x[1])[:5]
            _ev = _v.get('eventos') or {}; _ev = _ev if isinstance(_ev, dict) else {}
            _soc = sum(n for k, n in _ev.items() if k.startswith('socio:'))
            _og = _v.get('origen') or {}; _og = _og if isinstance(_og, dict) else {}
            _ori = ', '.join(f'{k} {n}' for k, n in sorted(_og.items(), key=lambda x: -x[1])[:4])
            acciones.append(f'Ayer: {_tot} páginas vistas ({_ori}). Más vistas: ' + '; '.join(f'{k} ({n})' for k, n in _top) + f'. Clics en socios: {_soc}.')
            guardar('visitas_resumen.json', ([{'dia': _ayer, 'vistas': _tot, 'origen': _og, 'socios': _soc}] + leer('visitas_resumen.json', []))[:400])
        ESTADO['visitas_dia'] = _ayer
except Exception as _e: print('visitas:', _e)
# todas las páginas de artículos de la IA se regeneran en cada revisión (así un cambio de diseño llega a todas)
try:
    # revisión humana: lo que publicas en el admin (Contenido) pasa a «aprobada»; la primera vez, los de salud ya publicados vuelven a borrador
    if SB_SRV:
        _cab = {'apikey': SB_SRV, 'Authorization': 'Bearer ' + SB_SRV, 'Content-Type': 'application/json'}
        _pend = [a for a in art_hechos if a.get('cuerpo') and revision_pendiente(a)]
        if _pend and ESTADO.get('revision_humana') != 'v1':
            for a in _pend:
                a['revision'] = 'pendiente'
                get(SB_URL + '/rest/v1/articulos?slug=eq.' + urllib.parse.quote(a['slug']), dict(_cab, Prefer='return=minimal'), datos=json.dumps({'estado': 'borrador'}).encode(), metodo='PATCH', t=30)
            ESTADO['revision_humana'] = 'v1'
            acciones.append(f'{len(_pend)} artículos de salud quedaron pendientes de tu revisión en Contenido; hasta entonces no salen en Google.')
        elif _pend:
            st_r, b_r, _, _ = get(SB_URL + '/rest/v1/articulos?select=slug,estado&slug=in.(' + ','.join(urllib.parse.quote(a['slug']) for a in _pend[:150]) + ')', _cab, t=30)
            try: _pub = {x['slug'] for x in json.loads(b_r) if x.get('estado') == 'publicado'} if st_r == 200 else set()
            except Exception: _pub = set()
            for a in _pend:
                if a['slug'] in _pub: a['revision'] = 'aprobada'; acciones.append(f'Revisaste y publicaste «{a["titulo"]}»: ya sale en Google con tu firma.')
        guardar('articulos_ai.json', art_hechos[:2000])
    for a in art_hechos:
        if a.get('cuerpo'): pagina_articulo(a)
    os.makedirs(OUT + '/articulos-ai', exist_ok=True)
    lista_ai = [{k: a[k] for k in ('slug', 'mundo', 'titulo', 'resumen', 'categoria', 'fecha', 'imagen', 'test') if k in a} for a in art_hechos if a.get('cuerpo') and not revision_pendiente(a)][:300]
    open(OUT + '/articulos-ai/ai.js', 'w', encoding='utf-8').write('window.__azArticulos=' + json.dumps(lista_ai, ensure_ascii=False).replace('</', '<\\/') + ';')
except Exception as e: print('::notice title=AI::páginas de artículos', str(e)[:150])
pend.sort(key=puntos, reverse=True)
pend = [x for x in pend if x['tipo'] != 'articulo']
# artículos de salud escritos por la IA que esperan tu revisión: van a la Cola del admin («Publicar en Contenido» o «Descartar»)
pend = [dict(id=a['id'], tipo='articulo', titulo=a['titulo'], url=f"https://{a['mundo']}.aurzane.com/articulo.html?mundo={a["mundo"]}&slug={urllib.parse.quote(a["slug"])}", resumen=a.get('resumen', ''), cuerpo=a.get('cuerpo', ''), slug=a['slug'], mundo=a['mundo'], categoria=a.get('categoria', ''),
             motivo='Artículo de salud escrito por la IA: revísalo. Hasta que lo publiques no sale en Google ni en las listas.')
        for a in art_hechos if a.get('cuerpo') and a.get('mundo') in MUNDOS_REVISION and a.get('revision') not in ('aprobada', 'descartado') and a['id'] not in vistos][:20] + pend
_esp = [x for x in pend if x['tipo'] in ('cita', 'curiosidad')][:40]; pend = _esp + [x for x in pend if x['tipo'] not in ('cita', 'curiosidad')][:90 - len(_esp)]
print('::notice title=AI::Cola ' + str(len(pend)) + ' propuestas: ' + ', '.join(f'{k} {v}' for k, v in collections.Counter(x['tipo'] for x in pend).items()) + ' · ' + str(nuevos_auto) + ' descartadas solas')
json.dump(pend, open(OUT + '/propuestas.json', 'w', encoding='utf-8'), ensure_ascii=False)
guardar('vistos.json', sorted(vistos)[-4000:]); guardar('aprobados.json', aprob[:400]); guardar('aprendizaje.json', apr); guardar('autodescartes.json', autodesc[:300])
nov = nov[:120]; guardar('novedades.json', nov); pagina_novedades()

# ---------- Páginas públicas: índice de recientes y una ficha con lector para cada obra ----------
E = html.escape
# 19/11/2026: títulos con cursivas de la fuente (<i>Verschickungskinder</i>): se muestran como cursiva, no como etiqueta escrita
T = lambda t: re.sub(r'&lt;(/?)(i|em|b|strong|sup|sub)&gt;', r'<\1\2>', E(t or ''))
def CORTA(t, n=880):   # los resúmenes se guardan cortados a 900 caracteres: se cierran en una frase o palabra completa
    t = (t or '').strip()
    if len(t) < n: return t
    c = t[:n]; f = c.rfind('. ')
    return c[:f + 1] if f > n * .5 else c[:c.rfind(' ')].rstrip(',;:') + '…'
SIN_ETQ = lambda t: re.sub(r'</?(i|em|b|strong|sup|sub)>', '', t or '')
LIC_TXT = {'cc-by': 'CC BY', 'cc-by-sa': 'CC BY-SA', 'cc-by-nd': 'CC BY-ND', 'cc-by-nc': 'CC BY-NC', 'cc-by-nc-sa': 'CC BY-NC-SA', 'cc-by-nc-nd': 'CC BY-NC-ND', 'cc0': 'CC0'}
LIC_URL = lambda l: 'https://creativecommons.org/publicdomain/zero/1.0/deed.es' if l == 'cc0' else f'https://creativecommons.org/licenses/{l[3:]}/4.0/deed.es'
# 22/11/2026 (rediseño v4): marfil para leer, verde profundo en la cabecera con foto, tarjetas con filete champán; claro por defecto y oscuro opcional
CSS = (':root{--bg:#F6F5F0;--sup:#FFFFFF;--tinta:#252724;--tinta-2:#5E605A;--linea:rgba(37,39,36,.12);--verde:#183D32;--hondo:#12251F;--champ:#C7B99B;--salvia:#EAEFEA;'
       '--serif:"Instrument Serif","Bodoni Moda",Georgia,serif;--sans:"Manrope","Instrument Sans",system-ui,sans-serif}'
       'html[data-tema="oscuro"]{--bg:#12251F;--sup:#183D32;--tinta:#ECEAE2;--tinta-2:#B9C2BB;--linea:rgba(242,239,230,.14);--salvia:#1D4538}'
       '*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tinta);font:16px/1.6 var(--sans);-webkit-font-smoothing:antialiased}'
       '.h{color:#F6F5F0;padding:56px 24px 48px;background:linear-gradient(90deg,rgba(18,37,31,.95),rgba(18,37,31,.8) 55%,rgba(18,37,31,.4)),url("https://images.unsplash.com/photo-1481627834876-b7833e8f5570?w=1800&q=70&auto=format&fit=crop") center/cover no-repeat #12251F}'
       '.w{max-width:1240px;margin:0 auto}h1{font:400 clamp(2.2rem,4.6vw,3.4rem)/1.05 var(--serif);margin:10px 0 0}.h h1::after{content:"";display:block;width:64px;height:2px;margin-top:16px;background:linear-gradient(90deg,#C7B99B 0 62%,#5E8A78 62% 100%)}'
       '.h p{color:#DDE2DC;max-width:62ch;margin:16px 0 0}.h a{color:#F6F5F0}'
       'main{padding:30px 24px 64px}.rt h2,.ficha h1{overflow-wrap:anywhere}'
       'main.w:has(> .rt){display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;align-items:start}'
       '.rt{display:grid;grid-template-columns:auto minmax(0,1fr);gap:20px;padding:20px;background:var(--sup);border:1px solid var(--linea);border-left:3px solid var(--champ);border-radius:14px}'
       '.rt:nth-child(4n+2),.rt:nth-child(4n+3){border-left-color:var(--verde)}html[data-tema="oscuro"] .rt:nth-child(4n+2),html[data-tema="oscuro"] .rt:nth-child(4n+3){border-left-color:#5E8A78}'
       '.rp.foto{width:150px;aspect-ratio:4/5;border-radius:12px}.rp.foto span{display:none}'
       '.rp{width:112px;max-width:100%;aspect-ratio:2/3;border-radius:6px;overflow:hidden;background:linear-gradient(160deg,#183D32,#12251F);position:relative;box-shadow:0 8px 22px -12px rgba(18,37,31,.45);display:block;border:1px solid var(--linea)}'
       '.rp img{width:100%;height:100%;object-fit:cover;object-position:top;display:block;background:#fff}.rp span{position:absolute;inset:12px;color:#F6F5F0;font:400 .9rem/1.25 var(--serif)}.rp img+span{display:none}'
       '.k{font-size:.8rem;color:var(--tinta-2);font-weight:600}.i{margin-left:8px;padding:1px 9px;border-radius:99px;background:var(--salvia);color:var(--verde)}html[data-tema="oscuro"] .i{color:#ECEAE2}'
       'h2{font:400 1.4rem/1.22 var(--serif);margin:6px 0 4px}h2 a{color:inherit;text-decoration:none}h2 a:hover{text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:3px}'
       '.a{margin:0;color:var(--tinta-2);font-size:.9rem}.r{font-size:.92rem;margin:10px 0;color:var(--tinta);display:-webkit-box;-webkit-line-clamp:4;-webkit-box-orient:vertical;overflow:hidden}'
       '.b{margin:12px 0 0}.b a{color:inherit;font-weight:600;margin-right:14px}.lee{display:inline-block;background:var(--verde);color:#F6F5F0!important;padding:9px 18px;border-radius:99px;text-decoration:none}'
       'html[data-tema="oscuro"] .lee{background:var(--champ);color:#12251F!important}'
       '.ficha{display:grid;grid-template-columns:220px minmax(0,1fr);gap:32px;align-items:start}.ficha .rp{width:220px}.ficha p{max-width:72ch}'
       '.cred{font-size:.86rem;background:var(--salvia);border-left:3px solid var(--verde);border-radius:10px;padding:12px 14px;margin:14px 0}'
       '.fh .ficha{grid-template-columns:200px minmax(0,1fr);gap:40px;align-items:end}.fh .ficha .rp{width:200px;box-shadow:0 22px 44px -16px rgba(0,0,0,.6);border-color:rgba(242,239,230,.25)}'
       '.fh .miga{display:inline-block;font-size:.85rem;color:#D9CDB2;margin-bottom:14px}.fh .k{color:#D9CDB2}.fh .a{color:#DDE2DC;margin-top:12px}.fh h1{max-width:24ch}.fh .lee{background:var(--champ);color:#12251F!important}'
       '.fcuerpo{display:grid;grid-template-columns:minmax(0,1fr) 340px;gap:56px;align-items:start}.fcuerpo h2{font-size:1.7rem;margin:0 0 10px}.r2{font-size:1.03rem;line-height:1.75;max-width:72ch;margin:0}'
       '.fcuerpo .cred{margin:0;padding:20px 22px;border-left:0;border-top:3px solid var(--champ);border-radius:14px;position:sticky;top:90px;line-height:1.6}.fcuerpo .cred b{font:400 1.25rem var(--serif)}'
       '.fcuerpo .cred a{color:var(--verde);font-weight:600}html[data-tema="oscuro"] .fcuerpo .cred a{color:#D9CDB2}'
       '#lector{margin-top:28px;background:#183D32;border-radius:14px;padding:12px;position:relative}#lector .bar{display:flex;gap:8px;align-items:center;flex-wrap:wrap;color:#ECEAE2;font-size:.88rem;padding:4px 4px 12px}'
       '#lector button,#lector .bar a{background:#24503F;color:#fff;border:0;border-radius:8px;padding:7px 12px;font:600 .85rem var(--sans);cursor:pointer;text-decoration:none}#lector .pg{flex:1}'
       '#hojas{height:min(80vh,1100px);overflow:auto;border-radius:8px;background:#12251F}#hojas canvas{display:block;margin:0 auto 10px;background:#fff;box-shadow:0 4px 14px rgba(0,0,0,.35);max-width:100%;height:auto}'
       '#lector:fullscreen #hojas{height:calc(100vh - 70px)}.ext{color:#ECEAE2;padding:30px;text-align:center}.ext a{color:#D9CDB2}.ext .lee{background:var(--champ);color:#12251F!important;margin-top:4px}'
       '@media(max-width:980px){main.w:has(> .rt){grid-template-columns:1fr}}'
       '@media(max-width:640px){.h{padding:40px 16px 36px}main{padding:22px 16px 48px}.rt{grid-template-columns:auto minmax(0,1fr);gap:14px;padding:14px}.rp,.rp.foto{width:84px}.ficha,.fh .ficha,.fcuerpo{grid-template-columns:1fr;gap:22px}.ficha .rp,.fh .ficha .rp{width:150px}.fcuerpo .cred{position:static}}')
CAB = lambda titulo, desc, canon, img: ('<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">'
    '<script src="https://aurzane.com/aurzane-paleta.js"></script>'
    f'<title>{E(titulo)}</title><meta name="description" content="{E(desc[:158])}"><link rel="canonical" href="{canon}">'
    f'<meta property="og:title" content="{E(titulo)}"><meta property="og:description" content="{E(desc[:200])}"><meta property="og:url" content="{canon}">' + (f'<meta property="og:image" content="{E(img)}">' if img else '') +
    ''
    f'<style>{CSS}</style></head><body>')
def img_rt(p):   # v4.2: los libros llevan su portada; los estudios, una foto real del banco según su tema (la primera página de un paper no luce)
    if p.get('tipo') == 'libro': return portada_html(p)
    try:
        import sys as _s; _s.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from banco_fotos import foto_banco
    except Exception: return portada_html(p)
    return f'<img src="{E(foto_banco(p.get("titulo", "") + " " + (p.get("resumen") or "")[:200], "mind"))}" alt="" loading="lazy"><span>{E(SIN_ETQ(p["titulo"])[:70])}</span>'
def portada_html(p): return (f'<img src="{E(p["portada"])}" alt="Portada de {E(SIN_ETQ(p["titulo"])[:80])}" loading="lazy" onerror="this.remove()">' if p.get('portada') else '') + f'<span>{E(SIN_ETQ(p["titulo"])[:70])}</span>'
def datos(p): return ', '.join(str(v) for v in (p.get('autores'), p.get('anio'), p.get('editorial')) if v)
def pagina_recientes():
    def tarjeta(p):
        idi = '' if p.get('idioma') == 'es' else '<span class="i">En inglés</span>'
        res = f'<p class="r">{E(p["resumen"][:420])}{"…" if len(p["resumen"]) > 420 else ""}</p>' if p.get('resumen') else ''
        f = f'/biblioteca/recientes/{p["id"]}/'
        return (f'<article class="rt"><a class="rp{"" if p.get("tipo") == "libro" else " foto"}" href="{f}">{img_rt(p)}</a><div>'
                f'<div class="k">{"Libro abierto" if p["tipo"] == "libro" else "Estudio reciente"} · {LIC_TXT.get(p.get("lic"), p.get("lic", "").upper())}' + (f' · {p["paginas"]} páginas' if p.get('paginas') else '') + f'{idi}</div>'
                f'<h2><a href="{f}">{T(p["titulo"])}</a></h2><p class="a">{E(datos(p))}</p>{res}<p class="b"><a class="lee" href="{f}">Leer en AURZANE</a></p></div></article>')
    cuerpo = ''.join(tarjeta(p) for p in aprob[:200]) or '<p>Muy pronto verás aquí libros abiertos y estudios recientes seleccionados.</p>'
    open(REC + '/index.html', 'w', encoding='utf-8').write(CAB('Libros abiertos y estudios recientes de psicología | AURZANE', 'Libros de psicología en acceso abierto y estudios recientes con licencia libre, seleccionados por AURZANE. Gratis y legales, para leer en la web.', 'https://aurzane.com/biblioteca/recientes/', aprob[0].get('portada', '') if aprob else '') +
        '<div class="h"><div class="w"><a href="https://aurzane.com/biblioteca/">Biblioteca AURZANE</a><h1>Libros abiertos y estudios recientes</h1>'
        '<p>Psicología en acceso abierto: libros con licencia libre y revisiones científicas recién publicadas, para leer aquí mismo. Todo es legal y gratuito. <a href="https://aurzane.com/novedades/">Ver todas las novedades</a>.</p></div></div>'
        f'<main class="w">{cuerpo}</main></body></html>')
    mapa = ''   # 29/11/2026: las fichas van con noindex, así que no entran en el sitemap
    _mapa_antes = ''.join(f'<url><loc>https://aurzane.com/biblioteca/recientes/{p["id"]}/</loc><lastmod>{p.get("publicado", HOY)}</lastmod></url>' for p in aprob[:400])
    open(REC + '/sitemap.xml', 'w', encoding='utf-8').write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://aurzane.com/biblioteca/recientes/</loc></url>' + mapa + '</urlset>')
    # 29/11/2026 (AdSense): son trabajos de otros autores con su resumen; se pueden leer aquí, pero fuera de Google (noindex)
    _NOINDEX_REC = lambda h: h.replace('</head>', '<meta name="robots" content="noindex, follow" data-az="contenido ajeno">\n</head>', 1) if 'data-az="contenido ajeno"' not in h else h
    for p in aprob[:400]:
        d = f'{REC}/{p["id"]}'; os.makedirs(d, exist_ok=True)
        lic = p.get('lic', ''); lt = LIC_TXT.get(lic, lic.upper())
        pdf = p.get('pdf_local') or ''
        lector = ('<div id="lector"><div class="bar"><span class="pg" id="pg">Cargando el libro…</span><button id="menos" aria-label="Reducir">−</button><button id="mas" aria-label="Ampliar">+</button>'
                  f'<button id="full">Pantalla completa</button><a href="{E(pdf)}" download>Descargar PDF</a></div><div id="hojas" tabindex="0" aria-label="Páginas del documento"></div></div>'
                  '<script src="https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js"></script><script>'
                  "(function(){var L=window.pdfjsLib;if(!L){document.getElementById('pg').textContent='No se pudo cargar el lector. Puedes descargar el PDF.';return;}"
                  "L.GlobalWorkerOptions.workerSrc='https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';"
                  "var H=document.getElementById('hojas'),pg=document.getElementById('pg'),esc=1,doc,obs,hechas={};"
                  "function ancho(){return Math.min(H.clientWidth-16,1000);}"
                  "function pinta(c){var n=+c.dataset.n;if(hechas[n]===esc)return;hechas[n]=esc;doc.getPage(n).then(function(p){var v=p.getViewport({scale:1}),s=ancho()*esc/v.width*(window.devicePixelRatio||1),vp=p.getViewport({scale:s});c.width=vp.width;c.height=vp.height;c.style.width=(ancho()*esc)+'px';p.render({canvasContext:c.getContext('2d'),viewport:vp});});}"
                  "function monta(){H.innerHTML='';hechas={};if(obs)obs.disconnect();obs=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){pinta(e.target);pg.textContent='Página '+e.target.dataset.n+' de '+doc.numPages;}});},{root:H,rootMargin:'600px 0px'});"
                  "doc.getPage(1).then(function(p){var v=p.getViewport({scale:1}),h=ancho()*esc*v.height/v.width;for(var i=1;i<=doc.numPages;i++){var c=document.createElement('canvas');c.dataset.n=i;c.style.width=(ancho()*esc)+'px';c.style.height=h+'px';c.setAttribute('aria-label','Página '+i);H.appendChild(c);obs.observe(c);}});}"
                  f"var P={json.dumps(pdf)},M=P.match(/recientes\\/pdf\\/([^\\/?#]+\\.pdf)$/i);"
                  f"Promise.all([M?fetch(P,{{method:'HEAD',redirect:'manual'}}).then(function(r){{return r.type==='opaqueredirect';}}).catch(function(){{return false;}}):false,M?fetch('/biblioteca/pdf-proxy.json',{{cache:'no-cache'}}).then(function(r){{return r.ok?r.json():null;}}).catch(function(){{return null;}}):null])"
                  f".then(function(a){{return (a[0]&&a[1]&&a[1].url)?a[1].url.replace(/\\/$/,'')+'/rec/'+M[1]:P;}}).then(function(U){{return L.getDocument(U).promise;}}).then(function(d){{doc=d;pg.textContent=d.numPages+' páginas';monta();}}).catch(function(){{var m={json.dumps(pdf)}.match(/recientes\\/pdf\\/([^\\/?#]+)\\.pdf$/i);if(m){{var u=matchMedia('(pointer:fine) and (min-width:900px)').matches?{json.dumps(pdf)}:'https://archive.org/embed/aurzane-rec-'+m[1];H.innerHTML='<iframe src=\\x22'+u+'\\x22 title=\\x22Lector\\x22 style=\\x22width:100%;height:86vh;border:0;background:#fff\\x22 allowfullscreen></iframe>';pg.textContent='Lector de Internet Archive';}}else pg.textContent='No se pudo abrir el PDF aquí. Usa Descargar PDF.';}});"
                  "document.getElementById('mas').onclick=function(){esc=Math.min(esc+.25,3);monta();};document.getElementById('menos').onclick=function(){esc=Math.max(esc-.25,.5);monta();};"
                  "document.getElementById('full').onclick=function(){var l=document.getElementById('lector');(document.fullscreenElement?document.exitFullscreen():l.requestFullscreen&&l.requestFullscreen());};"
                  "})();</script>") if pdf else (
                  f'<div id="lector"><div class="ext">Esta obra tiene licencia {E(lt)} (uso no comercial), así que la enlazamos en su sitio original en lugar de alojarla.<br><br>'
                  f'<a class="lee" href="{E(p.get("pdf_origen") or p["url"])}" target="_blank" rel="noopener">Leer gratis en el sitio original</a></div></div>')
        desc = (p.get('resumen') or f'{p["titulo"]}. {datos(p)}. Gratis y en acceso abierto.')
        ld = json.dumps({'@context': 'https://schema.org', '@type': 'Book' if p['tipo'] == 'libro' else 'ScholarlyArticle', 'name': p['titulo'], 'author': [{'@type': 'Person', 'name': a} for a in (p.get('autores') or '').split(', ') if a and a != 'y otros'],
                         'datePublished': str(p.get('anio') or ''), 'publisher': p.get('editorial') or None, 'license': LIC_URL(lic) if lic.startswith('cc') else None, 'isAccessibleForFree': True, 'image': p.get('portada') or None, 'url': f'https://aurzane.com/biblioteca/recientes/{p["id"]}/'}, ensure_ascii=False)
        open(d + '/index.html', 'w', encoding='utf-8').write(_NOINDEX_REC(CAB(f'{SIN_ETQ(p["titulo"])[:90]} | Leer gratis en AURZANE', desc, f'https://aurzane.com/biblioteca/recientes/{p["id"]}/', p.get('portada', '')) +
            f'<script type="application/ld+json">{ld}</script>'
            f'<div class="h fh"><div class="w ficha"><div class="rp">{portada_html(p)}</div><div><a class="miga" href="/biblioteca/recientes/">Libros abiertos y estudios recientes</a>'
            f'<div class="k">{"Libro abierto" if p["tipo"] == "libro" else "Estudio reciente"} · {E(lt)}' + (f' · {p["paginas"]} páginas' if p.get('paginas') else '') + ('' if p.get('idioma') == 'es' else '<span class="i">En inglés</span>') + '</div>'
            f'<h1 style="color:inherit">{T(p["titulo"])}</h1><p class="a">{E(datos(p))}</p><p class="b"><a class="lee" href="#lector">Empezar a leer</a></p></div></div></div>'
            f'<main class="w"><div class="fcuerpo"><div>' + (f'<h2>De qué trata</h2><p class="r2">{E(CORTA(p["resumen"]))}</p>' if p.get('resumen') else f'<h2>De qué trata</h2><p class="r2">{E(desc)}</p>') + '</div>'
            f'<aside class="cred"><b>Licencia y autoría</b><br>Obra de {E(p.get("autores") or "sus autores")}' + (f', publicada por {E(p["editorial"])}' if p.get('editorial') else '') + f' con licencia <a href="{LIC_URL(lic)}" target="_blank" rel="noopener license">{E(lt)}</a>. '
            f'AURZANE la ofrece sin modificaciones. <a href="{E(p["url"])}" target="_blank" rel="noopener">Ficha original</a>.</aside></div>{lector}</main></body></html>'))
pagina_recientes()

# ---------- 13. IndexNow: avisa a Bing, Yandex y otros buscadores de las páginas nuevas (gratis) ----------
nuevas = sorted({n['url'].split('#')[0] for n in nov if n['fecha'] == HOY})
if nuevas:
    por_host = collections.defaultdict(set)
    for u in nuevas: por_host[urllib.parse.urlparse(u).hostname].add(u)
    for h, us in por_host.items():
        st, _, _, _ = get('https://api.indexnow.org/indexnow', {'Content-Type': 'application/json; charset=utf-8'}, datos=json.dumps({'host': h, 'key': INDEXNOW, 'keyLocation': f'https://{h}/{INDEXNOW}.txt', 'urlList': sorted(us)[:1000]}).encode(), metodo='POST')
        print('::notice title=AI::IndexNow ' + h + ' ' + str(st))

# ---------- 14. Dominio, seguridad y SEO básico (gratis) ----------
dominio = {}
st, b, _, _ = get('https://rdap.org/domain/aurzane.com', t=30)
try:
    ev = {e['eventAction']: e['eventDate'] for e in json.loads(b).get('events', [])} if st == 200 else {}
    if ev.get('expiration'):
        fin = datetime.datetime.fromisoformat(ev['expiration'].replace('Z', '+00:00')); dominio = {'caduca': fin.date().isoformat(), 'dias': (fin - AHORA).days}
        reg = next((x[3] for e in json.loads(b).get('entities', []) if 'registrar' in e.get('roles', []) for x in (e.get('vcardArray') or [None, []])[1] if x[0] == 'fn'), 'el registrador')
        dominio['registrador'] = reg
        # 19/11/2026: aviso con 60 y 15 días de margen (antes, 30 y 10)
        if dominio['dias'] <= 60: aviso('mal' if dominio['dias'] <= 15 else 'medio', f'El dominio aurzane.com caduca el {dominio["caduca"]} (en {dominio["dias"]} días). Renuévalo en {reg} o comprueba que la renovación automática está activa.', 'vencimiento', 'dominio')
except Exception as e: print('rdap', e)
# Vencimientos que no se pueden consultar solos (hosting...): ai/vencimientos.json, con aviso a 60 y 15 días
vencimientos = []
_vf = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'vencimientos.json')
for v_ in (json.load(open(_vf, encoding='utf-8')).get('servicios', []) if os.path.exists(_vf) else []):
    try:
        dd = (datetime.date.fromisoformat(v_['caduca']) - AHORA.date()).days
        vencimientos.append(dict(v_, dias=dd))
        if dd <= 60: aviso('mal' if dd <= 15 else 'medio', f'{v_["que"]} caduca el {v_["caduca"]} (en {dd} días). Renuévalo en {v_["donde"]}: {v_.get("precio", "")}. Antes de renovar, compara precios con otros hostings.', 'vencimiento', v_['que'])
    except Exception as e: print('vencimiento', e)
if dominio.get('caduca'): vencimientos.append({'que': 'Dominio aurzane.com (' + dominio.get('registrador', '') + ')', 'caduca': dominio['caduca'], 'dias': dominio['dias']})
seguridad = []
CABS = [('strict-transport-security', 'Obliga a usar HTTPS (HSTS)'), ('x-content-type-options', 'Evita que el navegador adivine tipos de archivo'), ('referrer-policy', 'Controla qué datos de origen se comparten'), ('x-frame-options', 'Impide que otras webs incrusten la tuya')]
for h in HOSTS[:6]:
    st, _, _, cab = get(f'https://{h}/')
    csp = ((cab or {}).get('content-security-policy') or '')
    faltan = [d for k, d in CABS if not ((cab or {}).get(k) or (k == 'x-frame-options' and 'frame-ancestors' in csp))] if st == 200 else []
    seguridad.append({'host': h, 'faltan': faltan, 'nivel': 'ok' if not faltan else ('medio' if len(faltan) < 3 else 'mal')})
# arreglo automático y seguro: cabeceras de seguridad en el .htaccess de cada sitio (con copia y vuelta atrás si algo falla)
CAB_BLOQUE = ('# BEGIN AURZANE-AI cabeceras (las escribe el AI Manager)\n<IfModule mod_headers.c>\n'
              'Header always set Strict-Transport-Security "max-age=31536000"\nHeader always set X-Content-Type-Options "nosniff"\n'
              'Header always set Referrer-Policy "strict-origin-when-cross-origin"\n'
              'Header always set Content-Security-Policy "frame-ancestors \'self\' https://aurzane.com https://*.aurzane.com"\n</IfModule>\n# END AURZANE-AI cabeceras\n')
for x_ in seguridad:
    if not x_['faltan'] or not SSH: continue
    h = x_['host']; ht = f'www/{h}/public_html/.htaccess'
    script = ('python3 - <<\'PYX\'\nimport re,os,shutil\np=' + repr(ht) + '\ns=open(p).read() if os.path.exists(p) else ""\n'
              'shutil.copy(p, p+".ai-copia-cab") if os.path.exists(p) else None\n'
              's=re.sub(r"# BEGIN AURZANE-AI cabeceras.*?# END AURZANE-AI cabeceras\\n","",s,flags=re.S)\nopen(p,"w").write(' + repr(CAB_BLOQUE) + '+s)\nprint("ok")\nPYX')
    if 'ok' not in remoto(script): continue
    time.sleep(3)
    st2, _, _, cab2 = get(f'https://{h}/')
    if st2 != 200:
        remoto(f'cp {ht}.ai-copia-cab {ht}'); aviso('medio', f'Intenté poner las cabeceras de seguridad en {h} pero la web dejó de responder; lo deshice.'); continue
    acciones.append(f'Puse las cabeceras de seguridad que faltaban en {h} (HTTPS obligatorio, protección de tipos, privacidad del origen e incrustación).')
    x_['faltan'] = []; x_['nivel'] = 'ok'
seo = []
for u in CLAVE:
    st, b, _, _ = get(u); t = b.decode('utf-8', 'replace') if st == 200 else ''
    if not t: continue
    m = re.search(r'<title>([^<]*)</title>', t); tl = len(html.unescape(m.group(1))) if m else 0
    f = [x for x, ok in (('imagen para redes (og:image)', 'og:image' in t), ('un título H1', re.search(r'<h1[\s>]', t)), ('URL canónica', 'rel="canonical"' in t), ('título de longitud correcta', 15 <= tl <= 70)) if not ok]
    seo.append({'url': u, 'faltan': f, 'nivel': 'ok' if not f else 'medio'})

# ---------- 16. Conexiones: páginas huérfanas, páginas fuera del sitemap y reparación de enlaces rotos ----------
# Huérfana = está en el sitemap pero ninguna página enlaza a ella (los visitantes no llegan). Se conectan todas desde
# aurzane.com/mapa/ (enlazado desde Novedades y el pie). Lo que el revisor encuentra y no está en el sitemap va a
# aurzane.com/sitemap-ai.xml. Los enlaces internos rotos con una página parecida se arreglan con una redirección 301
# en el .htaccess del sitio (con copia de seguridad y vuelta atrás si la portada deja de responder).
import difflib
conexiones = {'huerfanas': [], 'fuera_sitemap': [], 'redirecciones': leer('redirecciones.json', [])}
enl_inf = leer('../enlaces/informe.json', {})
enlazadas = set(u.rstrip('/') for u in enl_inf.get('enlazadas', []))
vistas_ok = [u for u in enl_inf.get('paginas_ok', [])]
MASIVAS = re.compile(r'/(biblioteca/libro|universidades/[^/]+/[^/]+|articulos|temas|notas-de-corte/[^/]+)/')
if enlazadas and urls:
    conexiones['huerfanas'] = [u for u in urls if u.rstrip('/') not in enlazadas and not MASIVAS.search(u) and u.rstrip('/') not in [h.rstrip('/') for h in ('https://' + x for x in HOSTS)]][:200]
    smap = {u.rstrip('/') for u in urls}
    conexiones['fuera_sitemap'] = sorted({u for u in vistas_ok if u.rstrip('/') not in smap and not MASIVAS.search(u) and not re.search(r'admin|privado|generar-informe|mi-aurzane|\?|/ai/|/tiktok/|portal|login', u)})[:300]
    if conexiones['huerfanas']: aviso('medio', f'{len(conexiones["huerfanas"])} páginas del sitemap no tenían ningún enlace que llevara a ellas; ya están conectadas desde aurzane.com/mapa/.')
# página de mapa: todas las páginas del sitemap por mundo
os.makedirs(OUT + '/mapa', exist_ok=True)
grupos = collections.defaultdict(list)
for u in sorted(set(urls) | set(conexiones['fuera_sitemap'])):
    if MASIVAS.search(u): continue
    h = urllib.parse.urlparse(u).hostname or ''; grupos[h.split('.')[0].upper() if h != 'aurzane.com' else 'AURZANE'].append(u)
# nombre de cada página = su título real (se guarda en caché y se renueva cada 7 días)
tit_cache = leer('mapa_titulos.json', {})
def nombre_url(u):
    c = tit_cache.get(u)
    if not c or c.get('f', '') < (datetime.date.today() - datetime.timedelta(days=7)).isoformat():
        try:
            st_, b_, _, _ = get(u); t_ = b_.decode('utf-8', 'replace') if st_ == 200 else ''
            m_ = re.search(r'<title>([^<]*)</title>', t_); n_ = html.unescape(m_.group(1)).strip() if m_ else ''
        except Exception: n_ = ''
        n_ = re.split(r'\s+[|·–—]\s+(?=AURZANE|Aurzane)', n_)[0].strip() if n_ else ''
        n_ = re.sub(r'^AURZANE\s+(MIND|NEXUS|LIVE|LEARN|BUILD|OVP)\s*[:·—–-]\s*', '', n_)
        c = {'n': n_, 'f': HOY}; tit_cache[u] = c
    if c['n']: return re.sub(r':\s*de qué trata.*$|\s*\|\s*Leer gratis.*$|\s*\|\s*AURZANE.*$', '', c['n']).strip()
    p = urllib.parse.urlparse(u).path.strip('/').split('/')[-1].replace('.html', '')
    return (p.replace('-', ' ').capitalize() if p and p != 'index' else 'Inicio de ' + ((urllib.parse.urlparse(u).hostname or u).split('.')[0].upper()))
def tipo_url(u):
    p = urllib.parse.urlparse(u).path
    for k, r in (('Tests', r'/test-de-|/en/|/pt/|-test-|/teste-'), ('Calculadoras', r'calculadora'), ('Ejercicios guiados', r'/ejercicios/'), ('Cursos', r'/curso'),
                 ('Bibliotecas y lectura', r'biblioteca|/libros|/recientes|/research|/frases|/leer'), ('Universidades', r'/universidades')):
        if re.search(r, p): return k
    return 'Páginas'
NOMBRE_MUNDO = {'AURZANE': 'AURZANE', 'MIND': 'MIND · Mente y tests', 'NEXUS': 'NEXUS · Universidades', 'LIVE': 'LIVE · Salud y día a día', 'LEARN': 'LEARN · Cursos', 'BUILD': 'BUILD · Dinero, ingresos y vivienda', 'OVP': 'OVP · Orientación vocacional'}
ORDEN = ['AURZANE', 'MIND', 'NEXUS', 'LIVE', 'LEARN', 'BUILD', 'OVP']
OCULTAR = re.compile(r'/(admin|panel|ai)/|admin|generar-informe|-cliente\.html|restablecer|google[0-9a-f]+\.html|/articulo\.html$|/cursos\.html$')
mapa_html = ''
for g in sorted(grupos, key=lambda x: ORDEN.index(x) if x in ORDEN else 99):
    por_tipo = collections.defaultdict(list)
    for u in grupos[g]:
        if OCULTAR.search(u): continue
        por_tipo[tipo_url(u)].append((nombre_url(u), u))
    if not por_tipo: continue
    mapa_html += f'<section><h2>{E(NOMBRE_MUNDO.get(g, g))}</h2>' + ''.join(
        f'<h3>{E(t)}</h3><ul>' + ''.join(f'<li><a href="{E(u)}">{E(n)}</a></li>' for n, u in sorted(set(xs), key=lambda z: z[0].lower())) + '</ul>'
        for t, xs in sorted(por_tipo.items(), key=lambda z: (z[0] == 'Páginas', z[0]))) + '</section>'
guardar('mapa_titulos.json', tit_cache)
open(OUT + '/mapa/index.html', 'w', encoding='utf-8').write(
    '<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><script src="https://aurzane.com/aurzane-paleta.js"></script>'
    '<title>Mapa de AURZANE: todas las páginas</title><meta name="description" content="Todas las páginas de AURZANE en un solo lugar: tests, calculadoras, ejercicios, universidades, cursos y biblioteca.">'
    '<link rel="canonical" href="https://aurzane.com/mapa/">'
    # 22/11/2026 (rediseño v4): marfil, títulos en serif con filete, cada mundo en su tarjeta con su punto de color; claro y oscuro
    '<style>:root{--bg:#F6F5F0;--sup:#FFFFFF;--tinta:#252724;--tinta-2:#5E605A;--linea:rgba(37,39,36,.12);--verde:#183D32;--champ:#C7B99B;--serif:"Instrument Serif","Bodoni Moda",Georgia,serif;--sans:"Manrope","Instrument Sans",system-ui,sans-serif}'
    'html[data-tema="oscuro"]{--bg:#12251F;--sup:#183D32;--tinta:#ECEAE2;--tinta-2:#B9C2BB;--linea:rgba(242,239,230,.14)}'
    '*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tinta);font:16px/1.6 var(--sans)}.w{max-width:1240px;margin:0 auto;padding:0 24px}'
    '.cab{color:#F6F5F0;background:linear-gradient(90deg,rgba(18,37,31,.95),rgba(18,37,31,.8) 50%,rgba(18,37,31,.35)),url(https://images.unsplash.com/photo-1454496522488-7a8e488e8606?w=1800&q=70&auto=format&fit=crop) center/cover no-repeat #12251F}.cab{border-bottom:1px solid rgba(199,185,155,.4)}.cab>.w{padding-top:60px;padding-bottom:52px}main.w{padding-top:30px;padding-bottom:64px}.cab .mig{color:#DDE2DC!important}.cab p{color:#DDE2DC!important}.cab a,.cab p a{color:#F6F5F0!important}.cab h1::after{background:linear-gradient(90deg,#C7B99B 0 62%,#5E8A78 62% 100%)!important}.cab .mig{font-size:.88rem;color:var(--tinta-2);margin:0}.cab a{color:inherit}'
    'h1{font:400 clamp(2.6rem,5vw,3.8rem)/1.02 var(--serif);margin:10px 0 0}h1::after{content:"";display:block;width:64px;height:2px;margin-top:16px;background:linear-gradient(90deg,var(--verde) 0 62%,var(--champ) 62% 100%)}'
    '.cab p{color:var(--tinta-2);margin:16px 0 0}.cab p a{color:var(--tinta);font-weight:600}'
    'main{padding:30px 24px 64px;columns:3 330px;column-gap:18px}section{break-inside:avoid;margin:0 0 18px;background:var(--sup);border:1px solid var(--linea);border-top:3px solid var(--champ);border-radius:14px;padding:20px 22px}'
    'h2{font:400 1.7rem/1.1 var(--serif);margin:0 0 6px}h3{font:700 .78rem var(--sans);letter-spacing:.08em;text-transform:uppercase;color:var(--tinta-2);margin:16px 0 4px}'
    'ul{list-style:none;padding:0;margin:0}li a{color:inherit;text-decoration:none;display:block;padding:6px 0;border-bottom:1px solid var(--linea);font-size:.95rem}li:last-child a{border-bottom:0}section li a{text-decoration:none!important}section li a:hover{text-decoration:underline!important;text-underline-offset:3px}'
    '@media(max-width:600px){.w{padding:0 16px}main{padding:22px 16px 48px}}</style></head><body>'
    '<header class="cab"><div class="w"><p class="mig"><a href="https://aurzane.com/">AURZANE</a> / Mapa del sitio</p><h1>Mapa del sitio</h1><p>Todas las páginas del ecosistema, por mundo y por tipo. <a href="https://aurzane.com/novedades/">Ver novedades</a> · <a href="https://aurzane.com/biblioteca/">Biblioteca</a></p></div></header>'
    f'<main class="w" id="contenido">{mapa_html}</main></body></html>')
# «Hoy en AURZANE»: frase, curiosidad, ejercicio, test y música tranquila del día para la portada (aurzane.com/hoy/hoy.json)
try:
    os.makedirs(OUT + '/hoy', exist_ok=True)
    usadas = leer('hoy_usadas.json', {'frases': [], 'dias': {}})
    # frases célebres recogidas de Proverbia (ai/frases_web/recolectar.py): se publican poco a poco, 3 nuevas al día
    fw = leer('frases_web.json', [])
    if fw:
        listas = [f for f in fw if f.get('ok') and not f.get('publicada')]
        for f in listas: f['publicada'] = HOY   # frases de autores clásicos: se publican todas en cuanto llegan
        if listas: guardar('frases_web.json', fw); acciones.append(f'Publiqué {len(listas)} frases célebres nuevas en aurzane.com/frases/.')
    pub = sorted([f for f in fw if f.get('publicada')], key=lambda f: (f['publicada'], f.get('nota', 0)), reverse=True)
    for f in pub: f['url'] = 'https://aurzane.com/frases/#' + f['id']
    os.makedirs(OUT + '/frases', exist_ok=True)
    if pub:
        # 22/11/2026 (rediseño v4.2, revisión de Adrián): cabecera con foto y la frase destacada, temas con foto para navegar,
        # buscador y filtros por tema y por autor, y cada frase como un rectángulo largo con su foto (banco de imágenes propio, AVIF).
        temas_ = collections.Counter(f['tema'] for f in pub if f['tema'] != 'frase del día')
        autores_ = collections.Counter(f['autor'] for f in pub)
        try: banco_ = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'banco', 'banco.json'), encoding='utf-8'))   # ruta fija: el gestor no siempre corre desde ai/
        except Exception: banco_ = {}
        TEMA_FOTO = {'paciencia': ('general', 'calma'), 'esperanza': ('general', 'cielo'), 'libertad': ('general', 'montana'), 'dolor': ('mind', 'tristeza'),
                     'caracter': ('mind', 'autoestima'), 'bondad': ('mind', 'familia'), 'alegria': ('mind', 'emociones'), 'naturaleza': ('general', 'naturaleza'),
                     'perseverancia': ('live', 'correr'), 'tolerancia': ('mind', 'pareja'), 'soledad': ('mind', 'soledad'), 'amistad': ('mind', 'adolescentes'),
                     'valor': ('general', 'montana'), 'sabiduria': ('learn', 'libros'), 'felicidad': ('general', 'mar'), 'pensamiento': ('mind', 'cerebro'),
                     'vida': ('general', 'paisaje'), 'tiempo': ('general', 'cielo'), 'optimismo': ('general', 'frases'), 'educacion': ('learn', 'aula'),
                     'confianza': ('mind', 'autoestima'), 'verdad': ('learn', 'lectura'), 'adversidad': ('general', 'mar'), 'gratitud': ('mind', 'familia'),
                     'miedo': ('mind', 'ansiedad'), 'conocimiento': ('learn', 'libros'), 'trabajo': ('build', 'trabajo'), 'amor': ('mind', 'pareja'),
                     'exito': ('nexus', 'graduacion'), 'humildad': ('general', 'naturaleza'), 'tristeza': ('mind', 'tristeza'), 'voluntad': ('live', 'deporte'),
                     'fracaso': ('mind', 'estres'), 'esfuerzo': ('live', 'correr'), 'mente': ('mind', 'cerebro')}
        RESERVA = ['1466692476868-aef1dfb1e735', '1506126613408-eca07ce68773', '1454496522488-7a8e488e8606', '1481627834876-b7833e8f5570', '1505142468610-359e7d316be0']
        USADAS_FR = set()
        def foto_fr(tema, semilla, ancho=640):
            m, t = TEMA_FOTO.get(tema, ('general', 'frases'))
            lista = (banco_.get(m) or {}).get(t) or (banco_.get('general') or {}).get('frases') or []
            n = int(hashlib.md5(str(semilla).encode()).hexdigest(), 16)
            lista = [x for x in lista if 'p' in x or 'r' in x]
            if lista:   # catálogo de Pexels: se sirve desde su CDN en AVIF, sin ocupar espacio en SiteGround
                w = 1600 if ancho > 800 else 640
                for k in range(len(lista)):   # no repetir foto mientras el tema tenga fotos sin usar
                    x = lista[(n + k) % len(lista)]
                    if (x.get('r') or x.get('p')) not in USADAS_FR: break
                USADAS_FR.add(x.get('r') or x.get('p'))
                if 'r' in x: return f'{x["r"]}?w={w}&h={round(w * .625)}&fit=crop&q=70&auto=format'
                return f'https://images.pexels.com/photos/{x["p"]}/pexels-photo-{x["p"]}.jpeg?auto=compress&cs=tinysrgb&w={w}&h={round(w * .625)}&fit=crop'
            return f'https://images.unsplash.com/photo-{RESERVA[n % len(RESERVA)]}?w={ancho}&q=70&fit=crop&auto=format'
        def nom_t(t): return t.replace('-', ' ').capitalize().replace('Caracter', 'Carácter').replace('Educacion', 'Educación').replace('Sabiduria', 'Sabiduría').replace('Alegria', 'Alegría').replace('Exito', 'Éxito')
        dest = max(pub[:30], key=lambda f: (f.get('nota', 0), -len(f['texto']))) if pub else None
        lista_ = ''.join(
            f'<article class="fr" id="{E(f["id"])}" data-tema="{E(f["tema"])}" data-autor="{E(f["autor"])}">'
            f'<a class="fr-img" href="#{E(f["id"])}" tabindex="-1" aria-hidden="true"><img src="{E(foto_fr(f["tema"], f["id"]))}" alt="" loading="lazy" width="640" height="400"></a>'
            f'<div class="fr-c"><p class="fr-tema"><button type="button" data-ir-t="{E(f["tema"])}">{E(nom_t(f["tema"]))}</button></p>'
            f'<blockquote>{E(f["texto"])}</blockquote>'
            f'<p class="fr-autor"><button type="button" data-ir-a="{E(f["autor"])}">{E(f["autor"])}</button>' + (f' <span>({E(f["vida"])})</span>' if f.get('vida') else '')
            + (f'<span class="fr-desc">{E(f["descripcion"])}</span>' if f.get('descripcion') else '') + '</p>'
            f'<p class="fr-pie"><span>Vía <a href="{E(f["url_fuente"])}" rel="nofollow noopener">{E(f["fuente"])}</a></span>'
            '<button type="button" class="fr-copiar">Copiar frase</button></p></div></article>' for f in pub)
        tiles_ = ''.join(f'<button type="button" class="tile" data-ir-t="{E(t)}"><img src="{E(foto_fr(t, "tema-" + t))}" alt="" loading="lazy" width="640" height="400"><span><b>{E(nom_t(t))}</b><small>{n} frases</small></span></button>'
                         for t, n in temas_.most_common(8))
        CSS_FR = ('''
:root{--bg:#F6F5F0;--sup:#FFFFFF;--tinta:#252724;--tinta-2:#5E605A;--linea:rgba(37,39,36,.12);--verde:#183D32;--hondo:#12251F;--champ:#C7B99B;--salvia:#EAEFEA;
 --serif:"Instrument Serif","Bodoni Moda",Georgia,serif;--sans:"Manrope","Instrument Sans",system-ui,sans-serif}
html[data-tema="oscuro"]{--bg:#12251F;--sup:#183D32;--tinta:#ECEAE2;--tinta-2:#B9C2BB;--linea:rgba(242,239,230,.14);--salvia:#1D4538}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tinta);font:16px/1.6 var(--sans);-webkit-font-smoothing:antialiased}
button{font:inherit;color:inherit}
.w{max-width:1280px;margin:0 auto;padding:0 24px}
.fr-cab{color:#F6F5F0;background:linear-gradient(90deg,rgba(18,37,31,.96),rgba(18,37,31,.82) 48%,rgba(18,37,31,.4)),url("FOTO_CAB") center/cover no-repeat #12251F;border-bottom:1px solid rgba(199,185,155,.4)}
.fr-cab .w{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,.9fr);gap:48px;align-items:end;padding-top:64px;padding-bottom:60px}
.fr-cab p.mig{font-size:.88rem;color:#DDE2DC;margin:0}.fr-cab a{color:#F6F5F0}
.fr-cab h1{font:400 clamp(2.8rem,5.6vw,4.6rem)/1 var(--serif);margin:12px 0 0}
.fr-cab h1::after{content:"";display:block;width:64px;height:2px;margin-top:18px;background:linear-gradient(90deg,#C7B99B 0 62%,#5E8A78 62% 100%)}
.fr-cab p.lema{max-width:52ch;color:#DDE2DC;margin:18px 0 0;font-size:1.05rem}
.fr-cab .n{margin-top:22px;font-size:.92rem;color:#C9D0C9}.fr-cab .n b{font:400 1.7rem var(--serif);color:#F6F5F0;margin-right:6px}
.dest{background:rgba(18,37,31,.62);-webkit-backdrop-filter:blur(8px);backdrop-filter:blur(8px);border:1px solid rgba(217,205,178,.35);border-radius:18px;padding:28px 30px}
.dest small{font-weight:600;color:#D9CDB2;letter-spacing:.04em}
.dest blockquote{margin:10px 0 0;font:400 clamp(1.5rem,2.4vw,2rem)/1.25 var(--serif);color:#F6F5F0}
.dest p{margin:14px 0 0;color:#DDE2DC}
.tiles{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;padding:34px 0 8px}
.tile{position:relative;aspect-ratio:16/10;border:0;border-radius:16px;overflow:hidden;padding:0;cursor:pointer;background:#183D32;text-align:left}
.tile img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;transition:transform .5s}
.tile:hover img{transform:scale(1.05)}
.tile::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(18,37,31,0) 30%,rgba(18,37,31,.9))}
.tile span{position:absolute;left:16px;right:16px;bottom:12px;z-index:1;display:flex;flex-direction:column;color:#F6F5F0}
.tile b{font:400 1.5rem/1.1 var(--serif)}.tile small{color:#DDE2DC;font-size:.84rem}
.barra{position:sticky;top:0;z-index:5;display:flex;flex-wrap:wrap;gap:12px 18px;align-items:center;margin-top:26px;padding:14px 18px;background:var(--sup);border:1px solid var(--linea);border-top:3px solid var(--champ);border-radius:16px;box-shadow:0 10px 26px rgba(18,37,31,.07)}
.barra input,.barra select{min-height:44px;border:1px solid var(--linea);border-radius:12px;background:var(--bg);color:var(--tinta);padding:0 14px;font:500 .95rem var(--sans)}
.barra input{flex:1 1 260px}.barra select{flex:0 1 220px}
.barra .cuenta{margin-left:auto;color:var(--tinta-2);font-size:.9rem}
.chips{display:flex;gap:8px;overflow-x:auto;padding:16px 0 4px;scrollbar-width:thin}
.chips button{flex:0 0 auto;min-height:38px;border:1px solid var(--linea);background:var(--sup);border-radius:999px;padding:0 14px;font:600 .86rem var(--sans);cursor:pointer}
.chips button[aria-pressed=true]{background:var(--verde);border-color:var(--verde);color:#F6F5F0}
html[data-tema="oscuro"] .chips button[aria-pressed=true]{background:var(--champ);border-color:var(--champ);color:#12251F}
.lista{display:flex;flex-direction:column;gap:16px;padding:18px 0 10px}
.fr{display:grid;grid-template-columns:320px minmax(0,1fr);background:var(--sup);border:1px solid var(--linea);border-radius:18px;overflow:hidden}
.fr:nth-child(even){grid-template-columns:minmax(0,1fr) 320px}.fr:nth-child(even) .fr-img{order:2}
.fr-img{display:block;position:relative;min-height:200px;background:#183D32}.fr-img img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}
.fr-c{padding:26px 32px 22px;display:flex;flex-direction:column;border-left:3px solid var(--champ)}
.fr:nth-child(even) .fr-c{border-left:0;border-right:3px solid #5E8A78}
.fr-tema{margin:0}.fr-tema button,.fr-autor button{border:0;background:none;padding:0;cursor:pointer}
.fr-tema button{font:600 .8rem var(--sans);color:var(--tinta-2);letter-spacing:.04em}
.fr blockquote{margin:8px 0 0;font:400 clamp(1.45rem,2.2vw,1.95rem)/1.28 var(--serif);color:var(--tinta);max-width:62ch}
.fr blockquote::before{content:"«";color:var(--champ)}.fr blockquote::after{content:"»";color:var(--champ)}
.fr-autor{margin:14px 0 0;color:var(--tinta-2)}.fr-autor button{font-weight:700;color:var(--tinta);text-decoration:underline;text-underline-offset:3px;text-decoration-thickness:1px}
.fr-desc{display:block;font-size:.9rem}
.fr-pie{margin:auto 0 0;padding-top:14px;display:flex;justify-content:space-between;align-items:center;gap:10px;font-size:.82rem;color:var(--tinta-2)}
.fr-pie a{color:inherit}.fr-copiar{border:1px solid var(--linea);background:transparent;border-radius:999px;min-height:36px;padding:0 14px;font:600 .82rem var(--sans);cursor:pointer}
.mas{display:block;margin:10px auto 0;min-height:46px;padding:0 26px;border-radius:999px;border:0;background:var(--verde);color:#F6F5F0;font:700 .95rem var(--sans);cursor:pointer}
html[data-tema="oscuro"] .mas{background:var(--champ);color:#12251F}
.autores{padding:40px 0 10px}.autores h2,.temas-t{font:400 clamp(1.7rem,3vw,2.3rem)/1.1 var(--serif);margin:0}
.autores h2::after,.temas-t::after{content:"";display:block;width:56px;height:2px;margin-top:12px;background:linear-gradient(90deg,#C7B99B 0 62%,#5E8A78 62% 100%)}
.autores div{display:flex;flex-wrap:wrap;gap:8px;margin-top:18px}
.autores button{border:1px solid var(--linea);background:var(--sup);border-radius:999px;min-height:38px;padding:0 14px;cursor:pointer;font-weight:600}
.autores small{color:var(--tinta-2);font-weight:500;margin-left:4px}
.temas-t{margin-top:40px}
.pie{font-size:.88rem;color:var(--tinta-2);padding:20px 0 60px}.pie a{color:var(--tinta);font-weight:600}
.vacio{padding:40px;text-align:center;color:var(--tinta-2)}
@media (max-width:980px){.fr-cab .w{grid-template-columns:1fr}.tiles{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:720px){.w{padding:0 16px}.fr-cab .w{padding-top:44px;padding-bottom:40px;gap:28px}
 .fr,.fr:nth-child(even){grid-template-columns:1fr}.fr:nth-child(even) .fr-img{order:0}.fr-img{min-height:0;aspect-ratio:16/8}.fr-img img{position:absolute}
 .fr-c,.fr:nth-child(even) .fr-c{border:0;border-top:3px solid var(--champ);padding:20px 18px 16px}
 .barra{position:static}.barra .cuenta{margin-left:0;width:100%}.barra select{flex:1 1 140px}}
''').replace('FOTO_CAB', foto_fr('optimismo', 'cabecera-frases', 1800))
        JS_FR = ('''<script>(function(){var L=[].slice.call(document.querySelectorAll(".fr")),q=document.getElementById("frQ"),sa=document.getElementById("frA"),cu=document.getElementById("frN"),mas=document.getElementById("frMas"),
 est={t:"",a:"",q:"",n:24};function norm(s){return(s||"").toLowerCase().normalize("NFD").replace(/[\\u0300-\\u036f]/g,"")}
 function pintar(){var v=0,qq=norm(est.q);L.forEach(function(f){var ok=(!est.t||f.dataset.tema===est.t)&&(!est.a||f.dataset.autor===est.a)&&(!qq||norm(f.textContent).indexOf(qq)>=0);
  if(ok)v++;f.hidden=!ok||v>est.n});cu.textContent=v+(v===1?" frase":" frases");mas.hidden=v<=est.n;
  document.getElementById("frVacio").hidden=v>0;[].forEach.call(document.querySelectorAll(".chips button"),function(b){b.setAttribute("aria-pressed",b.dataset.t===est.t)});sa.value=est.a;
  try{history.replaceState(null,"",location.pathname+(est.t?"?tema="+encodeURIComponent(est.t):est.a?"?autor="+encodeURIComponent(est.a):""))}catch(e){}}
 function ir(o){est.t=o.t||"";est.a=o.a||"";est.n=24;pintar();document.getElementById("frBarra").scrollIntoView({behavior:"smooth",block:"start"})}
 document.addEventListener("click",function(e){var b=e.target.closest("[data-ir-t],[data-ir-a],.chips button,.fr-copiar");if(!b)return;
  if(b.classList.contains("fr-copiar")){var f=b.closest(".fr");var t="«"+f.querySelector("blockquote").textContent+"» "+f.dataset.autor;try{navigator.clipboard.writeText(t).then(function(){b.textContent="Copiada"})}catch(x){}return}
  if(b.dataset.irA)return ir({a:b.dataset.irA});ir({t:b.dataset.irT!==undefined?b.dataset.irT:b.dataset.t})});
 q.addEventListener("input",function(){est.q=q.value;est.n=24;pintar()});sa.addEventListener("change",function(){est.a=sa.value;est.t="";est.n=24;pintar()});
 mas.addEventListener("click",function(){est.n+=24;pintar()});
 var u=new URLSearchParams(location.search);est.t=u.get("tema")||"";est.a=u.get("autor")||"";
 if(location.hash){var h=document.getElementById(location.hash.slice(1));if(h&&h.classList.contains("fr")){est.n=L.length}}pintar();})();</script>''')
        open(OUT + '/frases/index.html', 'w', encoding='utf-8').write(
            '<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><script src="https://aurzane.com/aurzane-paleta.js"></script>'
            f'<title>Frases célebres para pensar y sentirte mejor | AURZANE</title><meta name="description" content="Frases célebres de {len(autores_)} autores clásicos sobre la vida, la esperanza, la calma y el carácter, con su autor y su fuente. Busca por tema o por autor.">'
            '<link rel="canonical" href="https://aurzane.com/frases/">'
            f'<meta property="og:image" content="{E(foto_fr("optimismo", "cabecera-frases", 1800))}">'
            f'<style>{CSS_FR}</style></head><body>'
            '<header class="fr-cab"><div class="w"><div><p class="mig"><a href="https://aurzane.com/">AURZANE</a> / Frases</p><h1>Frases célebres</h1>'
            '<p class="lema">Palabras de autores clásicos para pensar, consolarte o tomar impulso. Cada día añadimos frases nuevas. '
            '<a href="https://aurzane.com/#hoy">Ver la frase de hoy</a> · <a href="https://aurzane.com/biblioteca/">Biblioteca</a></p>'
            f'<p class="n"><b>{len(pub)}</b>frases de {len(autores_)} autores</p></div>'
            + (f'<aside class="dest" aria-label="Frase destacada"><small>Frase destacada</small><blockquote>«{E(dest["texto"])}»</blockquote><p>{E(dest["autor"])}</p></aside>' if dest else '')
            + '</div></header><main class="w" id="contenido">'
            '<h2 class="temas-t">Explora por tema</h2><div class="tiles">' + tiles_ + '</div>'
            '<div class="barra" id="frBarra"><label class="sr" for="frQ" style="position:absolute;left:-9999px">Buscar</label><input id="frQ" type="search" placeholder="Busca una palabra o un autor" autocomplete="off">'
            '<label for="frA" style="position:absolute;left:-9999px">Autor</label><select id="frA"><option value="">Todos los autores</option>'
            + ''.join(f'<option value="{E(a)}">{E(a)} ({n})</option>' for a, n in sorted(autores_.items(), key=lambda x: x[0].lower()))
            + '</select><span class="cuenta" id="frN"></span></div>'
            '<div class="chips" role="group" aria-label="Filtrar por tema"><button type="button" aria-pressed="true" data-t="">Todas</button>'
            + ''.join(f'<button type="button" aria-pressed="false" data-t="{E(t)}">{E(nom_t(t))} · {n}</button>' for t, n in temas_.most_common()) + '</div>'
            + '<div class="lista">' + lista_ + '</div><p class="vacio" id="frVacio" hidden>No hay frases con ese filtro. Prueba con otra palabra o elige «Todas».</p>'
            '<button type="button" class="mas" id="frMas">Ver más frases</button>'
            '<section class="autores"><h2>Autores con más frases</h2><div>'
            + ''.join(f'<button type="button" data-ir-a="{E(a)}">{E(a)}<small>{n}</small></button>' for a, n in autores_.most_common(24)) + '</div></section>'
            '<p class="pie">Solo publicamos frases de autores en dominio público y refranes tradicionales, con su autor y la fuente donde las encontramos. Fotos reales de <a href="https://www.pexels.com/es-es/" rel="noopener">Pexels</a>.</p></main>'
            + JS_FR + '</body></html>')
    if usadas.get('dias', {}).get(HOY):
        hoy = usadas['dias'][HOY]
    else:
        pool = [c for c in leer('citas.json', []) if c.get('nota', 0) >= 8] + [dict(c, obra='', fuente=c.get('fuente', '')) for c in pub]
        libres = [c for c in pool if c['id'] not in usadas['frases'][-300:]] or pool
        sem = int(hashlib.md5(HOY.encode()).hexdigest(), 16)
        fr = libres[sem % len(libres)] if libres else None
        curs = [c for c in leer('curiosidades.json', []) if c.get('auto') or c.get('aprobada', True)]
        cur = curs[sem % len(curs)] if curs else None
        pags = leer('pruebas_paginas.json', [])
        ejs = [p['url'] for p in pags if p['tipo'] == 'ejercicio']; tests = [p['url'] for p in pags if p['tipo'] == 'test']
        musica = [b_ for b_ in leer(os.path.join('..', 'marketing', 'musica_banco.json'), []) if b_.get('calma')]
        mu = musica[(sem // 7) % len(musica)] if musica else None
        def titulo_url(u):   # el título real de la página (con tildes); si no se puede leer, el de la dirección
            try:
                m_ = re.search(rb'<title>(.*?)</title>', get(u)[1][:20000], re.S)
                if m_: return html.unescape(re.split(r'\s[|·–—-]\s|:', m_.group(1).decode('utf-8', 'ignore'))[0]).strip()
            except Exception: pass
            return urllib.parse.urlparse(u).path.strip('/').split('/')[-1].replace('-', ' ').capitalize()
        hoy = {'fecha': HOY,
               'frase': {'texto': fr['texto'], 'autor': fr.get('autor', ''), 'obra': fr.get('libro') or fr.get('obra', ''), 'url': fr.get('url', ''), 'fuente': fr.get('fuente', '')} if fr else None,
               'curiosidad': {'titulo': cur['titulo'], 'texto': cur['resumen'], 'fuente': cur.get('fuente', ''), 'url': cur.get('url', '')} if cur else None,
               'ejercicio': {'titulo': titulo_url(ejs[sem % len(ejs)]), 'url': ejs[sem % len(ejs)]} if ejs else None,
               'test': {'titulo': titulo_url(tests[(sem // 3) % len(tests)]), 'url': tests[(sem // 3) % len(tests)]} if tests else None,
               'mas_frases': bool(pub),
               'musica': {'url': f'https://aurzane.com/marketing/musica/{mu["id"]}.mp3', 'credito': mu['credito']} if mu else None}
        if mu:   # solo se ofrece la música si el archivo está de verdad en el servidor
            st_ = get(hoy['musica']['url'], metodo='HEAD')[0]
            if st_ != 200: hoy['musica'] = None
        if fr: usadas['frases'] = (usadas['frases'] + [fr['id']])[-400:]
        usadas['dias'] = {k: v for k, v in usadas.get('dias', {}).items() if k >= (AHORA.date() - datetime.timedelta(days=30)).isoformat()}
        usadas['dias'][HOY] = hoy; guardar('hoy_usadas.json', usadas)
        acciones.append('Preparé «Hoy en AURZANE» para la portada: frase, curiosidad, ejercicio, test y música del día.')
    json.dump(hoy, open(OUT + '/hoy/hoy.json', 'w', encoding='utf-8'), ensure_ascii=False)
except Exception as e:
    aviso('bajo', 'No pude preparar «Hoy en AURZANE»: ' + str(e)[:120], 'hoy', 'hoy')
# índice público de los artículos de Contenido (aurzane.com/articulos/): enlaza a cada artículo en su mundo y lo da a conocer a Google
try:
    st_l, b_l, _, _ = get('https://chtfpqwrrarfdjcivlad.supabase.co/rest/v1/articulos?select=mundo,slug,titulo,resumen,categoria,publicado_at&estado=eq.publicado&order=publicado_at.desc&limit=500',
                          {'apikey': 'sb_publishable___1v6VjDew0l8uGfMyb9Nw_YyCLTPPw', 'Authorization': 'Bearer sb_publishable___1v6VjDew0l8uGfMyb9Nw_YyCLTPPw'}, t=30)
    arts = json.loads(b_l) if st_l == 200 else []
    if arts:
        os.makedirs(OUT + '/articulos-recientes', exist_ok=True)
        url_a = lambda a: f'https://{a["mundo"]}.aurzane.com/articulo.html?mundo={a["mundo"]}&slug={urllib.parse.quote(a["slug"])}'
        # 22/11/2026 (rediseño v4): tarjetas con foto real según el tema (Unsplash, formato automático = AVIF), filete del color de su mundo
        FOTOS_T = [(r'ansiedad|p[áa]nico|preocupa', '1505142468610-359e7d316be0'), (r'estr[ée]s|burnout|agotamiento', '1541199249251-f713e6145474'), (r'depresi|[áa]nimo|triste', '1529665253569-6d01c0eaf7b6'),
                   (r'sue[ñn]o|insomnio|dormir|descans', '1541781774459-bb2af2f05b55'), (r'h[áa]bito|aliment|nutric|ejercicio|deporte', '1490645935967-10de6ba17061'), (r'autoestima|identidad|personalidad', '1517841905240-472988babdf9'),
                   (r'pareja|relaci|amistad|famil|v[íi]nculo|cuidado', '1544027993-37dbfe43562a'), (r'soledad|aislamiento', '1512438248247-f0f2a5a8b7f0'), (r'duelo|p[ée]rdida|muerte|resilien|trauma', '1466692476868-aef1dfb1e735'),
                   (r'bienestar|felicidad|satisfacc|prop[óo]sito|mindful|calma', '1506126613408-eca07ce68773'), (r'carrera|vocaci|universidad|oferta|acceso|elegir', '1541339907198-e08756dedf3f'),
                   (r'aprend|estudi|memoria|metacog|educa|ense[ñn]|tdah|atenci', '1434030216411-0b793f4b4173'), (r'curso|formaci|certific', '1522202176988-66273c2fd55f'),
                   (r'hipoteca|vivienda|dinero|ahorro|inmobil|finanz|sueldo|inver', '1579621970563-ebec7560ff3e'), (r'libro|lectura|biblioteca', '1532012197267-da84d127e765')]
        FOTOS_M = {'mind': '1559757175-5700dde675bc', 'nexus': '1541339907198-e08756dedf3f', 'live': '1454496522488-7a8e488e8606', 'learn': '1481627834876-b7833e8f5570', 'build': '1461360370896-922624d12aa1'}
        import sys as _s; _s.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from banco_fotos import foto_banco, nueva_pagina
        nueva_pagina()
        def foto_a(a):   # foto del catálogo según el tema, sin repetir en la página
            return foto_banco((a.get('categoria') or '') + ' ' + (a.get('titulo') or '') + ' ' + (a.get('resumen') or '')[:160], a.get('mundo') or 'general', 720)
        COL_M = {'mind': '#6A55C2', 'nexus': '#3E63B8', 'live': '#B2563A', 'learn': '#2F7A6A', 'build': '#946233'}
        lis_a = ''.join(f'<li><a class="ar" href="{E(url_a(a))}" style="--c:{COL_M.get(a["mundo"], "#C7B99B")}"><span class="ar-img"><img src="{foto_a(a)}" alt="" loading="lazy" width="720" height="405"></span>'
                        f'<span class="ar-t"><span class="k"><i></i>{E(a["mundo"].upper())}{" · " + E(a["categoria"]) if a.get("categoria") else ""} · {E((a.get("publicado_at") or "")[:10])}</span>'
                        f'<b>{E(a["titulo"])}</b><span class="r">{E(a.get("resumen") or "")}</span></span></a></li>' for a in arts)
        open(OUT + '/articulos-recientes/index.html', 'w', encoding='utf-8').write(
            '<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><script src="https://aurzane.com/aurzane-paleta.js"></script>'
            f'<title>Artículos recientes de psicología y bienestar | AURZANE</title><meta name="description" content="Artículos de divulgación de psicología, bienestar y aprendizaje basados en estudios científicos en acceso abierto.">'
            '<link rel="canonical" href="https://aurzane.com/articulos/recientes/"><meta property="og:image" content="https://aurzane.com/og-portada.jpg">'
            '<style>:root{--bg:#F6F5F0;--sup:#FFFFFF;--tinta:#252724;--tinta-2:#5E605A;--linea:rgba(37,39,36,.12);--verde:#183D32;--champ:#C7B99B;--salvia:#EAEFEA;--serif:"Instrument Serif","Bodoni Moda",Georgia,serif;--sans:"Manrope","Instrument Sans",system-ui,sans-serif}'
            'html[data-tema="oscuro"]{--bg:#12251F;--sup:#183D32;--tinta:#ECEAE2;--tinta-2:#B9C2BB;--linea:rgba(242,239,230,.14);--salvia:#1D4538}'
            '*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tinta);font:16px/1.6 var(--sans)}.w{max-width:1240px;margin:0 auto;padding:0 24px}'
            '.cab{color:#F6F5F0;background:linear-gradient(90deg,rgba(18,37,31,.95),rgba(18,37,31,.8) 50%,rgba(18,37,31,.35)),url(https://images.unsplash.com/photo-1481627834876-b7833e8f5570?w=1800&q=70&auto=format&fit=crop) center/cover no-repeat #12251F}.cab{border-bottom:1px solid rgba(199,185,155,.4)}.cab>.w{padding-top:60px;padding-bottom:52px}main.w{padding-top:30px;padding-bottom:64px}.cab .mig{color:#DDE2DC!important}.cab p{color:#DDE2DC!important}.cab a,.cab p a{color:#F6F5F0!important}.cab h1::after{background:linear-gradient(90deg,#C7B99B 0 62%,#5E8A78 62% 100%)!important}.cab .mig{font-size:.88rem;color:var(--tinta-2);margin:0}.cab a{color:inherit}.cab p a{color:var(--tinta);font-weight:600}'
            'h1{font:400 clamp(2.6rem,5vw,3.8rem)/1.02 var(--serif);margin:10px 0 0}h1::after{content:"";display:block;width:64px;height:2px;margin-top:16px;background:linear-gradient(90deg,var(--verde) 0 62%,var(--champ) 62% 100%)}'
            '.cab p{color:var(--tinta-2);margin:16px 0 0;max-width:64ch}'
            'main ul{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px}'
            '.ar{display:flex;flex-direction:column;height:100%;background:var(--sup);border:1px solid var(--linea);border-top:3px solid var(--c);border-radius:14px;overflow:hidden;color:inherit;text-decoration:none}'
            '.ar:hover{border-color:var(--c)}.ar:hover b{text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:3px}'
            '.ar-img{display:block;aspect-ratio:16/9;background:var(--salvia)}.ar-img img{width:100%;height:100%;object-fit:cover;display:block}'
            '.ar-t{display:flex;flex-direction:column;gap:8px;padding:16px 18px 20px}.k{display:flex;align-items:center;gap:7px;font:700 .74rem var(--sans);letter-spacing:.06em;text-transform:uppercase;color:var(--tinta-2)}.k i{width:8px;height:8px;border-radius:50%;background:var(--c)}'
            '.ar b{font:400 1.36rem/1.22 var(--serif)}.r{font-size:.92rem;color:var(--tinta-2);display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}'
            '@media(max-width:980px){main ul{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:600px){.w{padding:0 16px}main ul{grid-template-columns:1fr}}</style></head><body>'
            '<header class="cab"><div class="w"><p class="mig"><a href="https://aurzane.com/">AURZANE</a> / <a href="https://aurzane.com/articulos/">Artículos</a> / Recientes</p><h1>Artículos recientes</h1><p>Psicología, bienestar y aprendizaje explicados con claridad y con su fuente. '
            '<a href="https://aurzane.com/articulos/">Todos los artículos</a> · <a href="https://aurzane.com/novedades/">Novedades</a> · <a href="https://aurzane.com/frases/">Frases</a> · <a href="https://aurzane.com/biblioteca/">Biblioteca</a></p></div></header>'
            f'<main class="w" id="contenido"><ul>{lis_a}</ul></main></body></html>')
        conexiones['fuera_sitemap'] = sorted(set(conexiones['fuera_sitemap']) | {url_a(a) for a in arts} | {'https://aurzane.com/articulos/recientes/'} | ({'https://aurzane.com/frases/'} if os.path.exists(OUT + '/frases/index.html') else set()))
except Exception as e:
    print('::notice title=AI::índice de artículos no generado', str(e)[:120])
# Lección del 19/11/2026 (Search Console: «Página alternativa con etiqueta canónica adecuada»): en el mapa va la dirección
# canónica de cada página, «https://aurzane.com/» y no «https://aurzane.com/index.html», ni otra que ya esté en un mapa
_sm = smap if 'smap' in dir() else set()
conexiones['fuera_sitemap'] = sorted({v for v in (re.sub(r'/index\.html$', '/', u) for u in conexiones['fuera_sitemap']) if v.rstrip('/') not in _sm})
if conexiones['fuera_sitemap']:
    open(OUT + '/sitemap-ai.xml', 'w', encoding='utf-8').write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{E(u)}</loc></url>' for u in conexiones['fuera_sitemap'] if '/biblioteca/recientes/' not in u.rstrip('/') + '/' or u.rstrip('/').endswith('/biblioteca/recientes')) + '</urlset>')
# reparación de enlaces internos rotos con redirección 301 a la página más parecida
rotos_int = [r for r in enl_inf.get('rotos', []) if str(r.get('estado')) == '404' and re.match(r'^https://([a-z]+\.)?aurzane\.com/', r['url'])]
malas = [r for r in conexiones['redirecciones'] if r['desde'].rstrip('/') == r['hacia'].rstrip('/')]
conexiones['redirecciones'] = [r for r in conexiones['redirecciones'] if r not in malas]
ya_red = {r['desde'] for r in conexiones['redirecciones']}
nuevas_red = collections.defaultdict(list)
for r in malas: nuevas_red[urllib.parse.urlparse(r['desde']).hostname]
for r in rotos_int[:40]:
    u = r['url']; h = urllib.parse.urlparse(u).hostname; ruta = urllib.parse.urlparse(u).path
    if u in ya_red or not ruta or ruta == '/' or re.search(r'[\s"\'<>]', ruta) or re.search(r'\.(js|css|png|jpe?g|webp|svg|pdf|mp4)$', ruta): continue
    cands = [x for x in urls + vistas_ok if urllib.parse.urlparse(x).hostname == h]
    mejor = max(cands, key=lambda x: difflib.SequenceMatcher(None, ruta, urllib.parse.urlparse(x).path).ratio(), default=None)
    if not mejor: continue
    ratio = difflib.SequenceMatcher(None, ruta, urllib.parse.urlparse(mejor).path).ratio()
    if mejor.rstrip('/') == u.rstrip('/') or urllib.parse.urlparse(mejor).path.rstrip('/') == ruta.rstrip('/'): continue
    if ratio >= 0.82 and get(u)[0] == 404 and get(mejor)[0] == 200: nuevas_red[h].append((ruta, mejor, round(ratio, 2)))
for h, lista in nuevas_red.items():
    reglas = [x for x in conexiones['redirecciones'] if urllib.parse.urlparse(x['desde']).hostname == h] + [{'desde': f'https://{h}{a}', 'hacia': b, 'parecido': c, 'fecha': HOY} for a, b, c in lista]
    bloque = '# BEGIN AURZANE-AI redirecciones (las escribe el AI Manager; no editar a mano)\n' + ''.join(
        f'Redirect 301 {urllib.parse.urlparse(x["desde"]).path} {x["hacia"]}\n' for x in reglas) + '# END AURZANE-AI redirecciones\n'
    ht = f'www/{h}/public_html/.htaccess'
    script = ('python3 - <<\'PYX\'\nimport re,os,shutil,time\np=' + repr(ht) + '\ns=open(p).read() if os.path.exists(p) else ""\n'
              'shutil.copy(p, p+".ai-copia") if os.path.exists(p) else None\nb=' + repr(bloque) + '\n'
              's=re.sub(r"# BEGIN AURZANE-AI redirecciones.*?# END AURZANE-AI redirecciones\\n","",s,flags=re.S)\nopen(p,"w").write(b+s)\nprint("ok")\nPYX')
    if 'ok' not in remoto(script): continue
    time.sleep(3)
    if get(f'https://{h}/')[0] != 200:
        remoto(f'cp {ht}.ai-copia {ht}'); aviso('medio', f'Intenté redirigir enlaces rotos en {h} pero la web dejó de responder; lo deshice.')
        continue
    conexiones['redirecciones'] = reglas + [x for x in conexiones['redirecciones'] if urllib.parse.urlparse(x['desde']).hostname != h]
    if lista: acciones.append(f'Reparé {len(lista)} enlaces rotos en {h} redirigiéndolos a la página correcta.')
    else: acciones.append(f'Limpié redirecciones que ya no hacían falta en {h}.')
guardar('redirecciones.json', conexiones['redirecciones'][-300:])

# ---------- 16a. Contenido desactualizado y diagnóstico detallado para la revisión ----------
ANIO = AHORA.year
viejos = []
CLAVE_DATOS = r'(datos|curso|precios?|tipos?|tarifas?|IRPF|eur[ií]bor|SMI|salario m[ií]nimo|notas? de corte|plazas|cuotas?|cotizaci[oó]n|actualizad[oa]|vigente|este año|convocatoria|PAU|EBAU|matr[ií]cula)'
muestra_v = [u for u in urls if not re.search(r'/(biblioteca|universidades/[^/]+/[^/]+|articulos|temas)/', u)][:90]
for u in muestra_v:
    st, b, _, _ = get(u, t=20)
    if st != 200: continue
    t = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', b.decode('utf-8', 'replace'), flags=re.S)
    t = html.unescape(re.sub(r'<[^>]+>', ' ', t)); t = re.sub(r'\s+', ' ', t)
    halla = []
    for m in re.finditer(r'[^.]{0,80}\b(20[12]\d)\b([-/–](?:20)?\d{2})?[^.]{0,60}', t):
        y = int(m.group(1)); frase = m.group(0).strip()
        if m.group(2):   # rangos como 2025-2026 o 2025/26: cuenta el último año
            y2 = int(re.sub(r'\D', '', m.group(2))); y = max(y, y2 + 2000 if y2 < 100 else y2)
        if y <= ANIO - 1 and re.search(CLAVE_DATOS, frase, re.I) and not re.search(r'ISBN|SENESCYT|Real Decreto|Ley|ley |validaci|publicad|edici|revista|journal|et al|\(\d{4}\)|Resoluci|BOE|DOI', frase, re.I):
            halla.append(frase[:170])
    m2 = re.search(r'©\s*(20\d\d)', t)
    if m2 and int(m2.group(1)) < ANIO: halla.append(f'Pie con © {m2.group(1)}')
    if halla: viejos.append({'url': u, 'frases': halla[:4]})
if viejos:
    aviso('medio', f'{len(viejos)} páginas mencionan datos de años anteriores; revisa si hay que actualizarlas (detalle en Salud de la web).', 'contenido_viejo', 'varias')
    for v_ in viejos[:15]: print('::notice title=Viejo::' + v_['url'] + ' · ' + ' | '.join(v_['frases'])[:300])
for x_ in seo:
    if x_['faltan']: print('::notice title=SEO::' + x_['url'] + ' · ' + ', '.join(x_['faltan']))
for x_ in seguridad:
    if x_['faltan']: print('::notice title=Seguridad::' + x_['host'] + ' · ' + ', '.join(x_['faltan']))
for e_ in errores.get('top', [])[:8]: print('::notice title=ErrorJS::' + str(e_['veces']) + ' · ' + e_['pagina'][:80] + ' · ' + e_['mensaje'][:140] + ' · ' + e_['archivo'][:80])
for x_ in ps: print('::notice title=PageSpeed::' + x_['url'] + f" rend {x_['rendimiento']} seo {x_['seo']} acc {x_['accesibilidad']}")

# ---------- 16b. Pruebas funcionales (ai/pruebas.js con navegador real) y servicios de AURZANE ID ----------
pruebas = {}
try: pruebas = json.load(open(OUT + '/pruebas.json', encoding='utf-8'))
except Exception: pass
# resultados de más de 36 horas no cuentan: así el panel no muestra fallos antiguos ya corregidos (16/11/2026)
try:
    if (AHORA - datetime.datetime.fromisoformat(pruebas.get('fecha', '').replace('Z', '+00:00'))).total_seconds() > 36 * 3600: pruebas = {}
except Exception: pruebas = {}
bloq = [r_ for r_ in pruebas.get('resultados', []) if r_['ok'] is None]
fallos_abrir = [r_ for r_ in pruebas.get('resultados', []) if r_['ok'] is False and r_['detalle'].startswith('No se pudo abrir')]
if pruebas.get('resultados') and len(bloq) + len(fallos_abrir) > len(pruebas['resultados']) / 2:
    # casi todo falla a la vez al abrir: es el filtro anti-robots de SiteGround o la red de GitHub, no la web (las pruebas desde el servidor lo confirman)
    aviso('medio', f'No pude hacer las pruebas funcionales: SiteGround frenó al navegador de pruebas en {len(bloq) + len(fallos_abrir)} páginas. Se repiten en la próxima revisión.', 'pruebas_bloqueadas', 'todas')
    pruebas['resultados'] = [r_ for r_ in pruebas['resultados'] if r_ not in bloq and r_ not in fallos_abrir]
CORS_OK = None
def fuentes_con_cabecera():
    # Lección del 18/11/2026: si la fuente ya responde con la cabecera CORS, el error era de una copia vieja de la CDN
    global CORS_OK
    if CORS_OK is None:
        try:
            st_, _, _, hd_ = get('https://aurzane.com/fuentes/instrument-sans-latin-wght-normal.woff2', {'Origin': 'https://mind.aurzane.com'}, t=20)
            CORS_OK = st_ == 200 and (hd_.get('access-control-allow-origin') or '') in ('*', 'https://mind.aurzane.com')
        except Exception: CORS_OK = False
    return CORS_OK
FALLOS_P = []
for r_ in pruebas.get('resultados', []):
    if r_['ok'] is False:
        errs = [e_ for e_ in r_.get('errores', []) if not re.search(r'Access to font at .*CORS', e_)]
        if errs and all(re.search(r'Failed to load resource: net::ERR_(FAILED|ABORTED|BLOCKED_BY_CLIENT)', e_) for e_ in errs) and re.search(r'^(Carga bien|Respondí|Cambié|Hice|La guía)', r_['detalle']):
            continue   # la función va bien; solo un archivo cortado (lección del 19/11/2026)
        solo_fuentes = 'blocked by CORS' in r_['detalle'] and not errs and ' · ' in r_['detalle'] and not re.search(r'No aparecen|no salió|vacío|mal \(|devuelve|No se pudo', r_['detalle'])
        if solo_fuentes and fuentes_con_cabecera(): continue   # la función va bien; solo eran fuentes de una copia vieja ya corregida
        FALLOS_P.append((r_, errs))
# Lección del 19/11/2026: el mismo error en muchas páginas a la vez no son muchos problemas, es UNO común (un archivo
# compartido, la red o la propia prueba). Se agrupa en un solo aviso en vez de 39 iguales.
_grupos = collections.defaultdict(list)
for r_, errs in FALLOS_P: _grupos[re.sub(r'https?://\S+', 'URL', errs[0])[:160] if errs else ('sin_error:' + r_['url'])].append(r_)
for clave_g, lst in _grupos.items():
    if not clave_g.startswith('sin_error:') and len(lst) >= 4:
        lc = leccion_js(clave_g)
        aviso('mal', f'El mismo fallo en {len(lst)} páginas a la vez (por ejemplo {lst[0]["url"]} y {lst[1]["url"]}): {clave_g}. Cuando falla todo a la vez casi siempre es algo común (un archivo compartido, la red o la propia prueba), no cada página.' + (f' Causa probable: {lc["causa"]} Arreglo: {lc["arreglo"]}' if lc else ''), 'prueba_fallida', 'grupo:' + hashlib.md5(clave_g.encode()).hexdigest()[:8])
        continue
    for r_ in lst:
        lc = leccion_js(r_['detalle'])
        aviso('mal' if r_['tipo'] in ('test', 'portal', 'calculadora') else 'medio', f'Prueba fallida en {r_["url"]}: {r_["detalle"]}' + (f' (Causa probable: {lc["causa"]} Arreglo: {lc["arreglo"]})' if lc else ''), 'prueba_fallida', r_['url'])
servicios = []
for nombre, u, cab in (('AURZANE ID (inicio de sesión)', 'https://chtfpqwrrarfdjcivlad.supabase.co/auth/v1/health', {'apikey': 'sb_publishable___1v6VjDew0l8uGfMyb9Nw_YyCLTPPw'}),
                       ('Base de datos (Supabase REST)', 'https://chtfpqwrrarfdjcivlad.supabase.co/rest/v1/', {'apikey': 'sb_publishable___1v6VjDew0l8uGfMyb9Nw_YyCLTPPw'})):
    st, _, ms, _ = get(u, cab, t=20)
    bien = st in (200, 401) if 'rest' in u else st == 200
    servicios.append({'nombre': nombre, 'codigo': st, 'ms': ms, 'nivel': 'ok' if bien else 'mal'})
    if not bien: aviso('mal', f'{nombre} no responde ({st}): Mi AURZANE, OVP y el admin pueden fallar.', 'servicio_caido', nombre)
if pruebas.get('resultados'):
    n_ok = sum(1 for x in pruebas['resultados'] if x['ok'])
    print('::notice title=AI::Pruebas funcionales: ' + str(n_ok) + ' de ' + str(len(pruebas['resultados'])) + ' bien')

# ---------- 17. Taller de reparaciones: arregla sola, verifica, registra y aprende ----------
# Cada aviso tiene un tipo. Para cada tipo hay recetas (vaciar caché, reintentar una automatización, relanzar un revisor,
# diagnóstico con IA). La IA prueba primero la receta que mejor le ha funcionado antes (ai/aprendizaje_reparaciones.json),
# comprueba si el problema desapareció y lo anota. Si nada funciona, te lo deja en el admin con lo que probó y una sugerencia.
# Desde el admin puedes pedir una reparación concreta o describir un problema con su URL.
GEM = os.environ.get('GEMINI_API_KEY', '')
gem_estado = 'sin clave'
def gemini(prompt, maxt=900):
    global gem_estado
    r = gemini_base(prompt, maxt); gem_estado = GEM_INFO['estado'] + (' · ' + GEM_INFO['modelo'] if GEM_INFO['modelo'] else ''); return r
CONOC = leer('conocimiento.json', {})
SEGURAS = ['vaciar_cache', 'reintentar_flujo', 'relanzar_marketing', 'relanzar_enlaces', 'avisar']
def firma_de(p): return (p.get('tipo') or 'desconocido') + '|' + re.sub(r'https?://\S+|\d+', '#', p['texto'].lower())[:140]
def aprender_desconocido(p, f_, probadas=()):
    """Problema nuevo o que no se arregla con lo conocido: Gemini elige una acción SEGURA de la lista y explica por qué.
    Queda en ai/conocimiento.json; si la acción falla 3 veces sin ningún acierto, se olvida y vuelve a preguntar."""
    opciones = [r for r in SEGURAS if r not in probadas] or SEGURAS
    previos = '\n'.join(f"- {k.split('|', 1)[1][:90]} -> {v['receta']} ({v['ok']} aciertos, {v['fallo']} fallos)" for k, v in list(CONOC.items())[-12:])
    r = gemini('Eres el sistema de mantenimiento de AURZANE (web de psicología en SiteGround con subdominios, HTML y PHP propios, NO usa WordPress, automatizaciones en GitHub Actions, redes sociales por API). '
               'Apareció este problema: «' + p['texto'] + '». Contexto:\n' + contexto_de(p)[:3000] +
               '\n\nAcciones que puedes ordenar (solo estas): ' + ', '.join(f'{x} = {NOMBRES.get(x, x)}' for x in opciones) +
               ('\n\nLo que has aprendido antes:\n' + previos if previos else '') +
               ('\n\nLecciones de errores de JavaScript ya resueltos:\n' + '\n'.join(f'- {c_} Arreglo: {a_}' for _, c_, a_ in LECCIONES_JS) if p.get('tipo') in ('js_error', 'prueba_fallida') else '') +
               '\n\nResponde SOLO con JSON: {"receta": "<una de las acciones>", "motivo": "<una frase en español>", "explicacion": "<causa probable y cómo arreglarlo a mano si la acción no basta, máximo 6 líneas, sin rayas largas>"}', 700)
    m = re.search(r'\{.*\}', r, re.S)
    try: j = json.loads(m.group(0)) if m else {}
    except Exception: j = {}
    if j.get('receta') not in opciones: return None
    CONOC[f_] = {'receta': j['receta'], 'motivo': str(j.get('motivo', ''))[:300], 'explicacion': str(j.get('explicacion', ''))[:1500], 'ok': 0, 'fallo': 0, 'fecha': HOY, 'ejemplo': p['texto'][:200]}
    return CONOC[f_]
REP = jremoto('reparaciones.json', []); APR = leer('aprendizaje_reparaciones.json', {}); SOL = jremoto('solicitudes.json', [])
hechas_sol = set(ESTADO.get('solicitudes_hechas', []))
claves_ahora = {p['clave']: p for p in problemas}
def anotar(clave, tipo, problema, receta, resultado, detalle='', sugerencia='', firma=''):
    REP.insert(0, {'firma': firma, 'id': hashlib.md5(f'{AHORA.isoformat()}{clave}{receta}'.encode()).hexdigest()[:10], 'fecha': AHORA.isoformat()[:16], 'clave': clave, 'tipo': tipo,
                   'problema': problema[:300], 'receta': receta, 'resultado': resultado, 'detalle': detalle[:600], 'sugerencia': sugerencia[:2500]})
def aprender(tipo, receta, ok):
    a = APR.setdefault(f'{tipo}|{receta}', [0, 0]); a[0 if ok else 1] += 1
def tasa(tipo, receta):
    a = APR.get(f'{tipo}|{receta}', [0, 0]); return (a[0] + 1) / (a[0] + a[1] + 2)
NOMBRES = {'aprender': 'Aprender algo nuevo', 'vaciar_cache': 'Vaciar la caché del sitio', 'reintentar_flujo': 'Reintentar la automatización', 'relanzar_marketing': 'Relanzar las publicaciones',
           'relanzar_enlaces': 'Volver a revisar los enlaces', 'diagnostico_ia': 'Diagnóstico con IA', 'avisar': 'Avisarte', 'observar': 'Solo observar (control)'}
RECETAS = {'contenido_viejo': ['diagnostico_ia'], 'prueba_fallida': ['vaciar_cache', 'diagnostico_ia'], 'servicio_caido': ['avisar'], 'sitio_caido': ['vaciar_cache', 'diagnostico_ia'], 'sitio_lento': ['vaciar_cache', 'diagnostico_ia'], 'pagina_error': ['vaciar_cache', 'diagnostico_ia'],
           'script_caido': ['vaciar_cache', 'diagnostico_ia'], 'js_error': ['vaciar_cache', 'diagnostico_ia'], 'automatizacion': ['reintentar_flujo', 'diagnostico_ia'],
           'red_fallos': ['relanzar_marketing', 'diagnostico_ia'], 'enlaces_rotos': ['relanzar_enlaces'], 'lenta_movil': ['diagnostico_ia'],
           'pagina_seo': ['diagnostico_ia'], 'ssl': ['avisar'], 'red_manual': ['avisar']}
# lecciones de la revisión del 8-11-2026: los «sitio caído» eran el filtro anti-robots de SiteGround (ya se comprueba desde el servidor)
# y los fallos de Instagram y Facebook, el bloqueo de Meta; esos intentos no enseñan nada sobre las recetas, se olvidan una vez
if not ESTADO.get('leccion_20261108'):
    for k_ in ('sitio_caido|vaciar_cache', 'red_fallos|relanzar_marketing'): APR.pop(k_, None)
    ESTADO['leccion_20261108'] = HOY
def host_de(p):
    d = p.get('dato') or ''
    if p['tipo'] == 'js_error':
        try: d = json.loads(d)[2]
        except Exception: d = ''
    if d.startswith('http'): return urllib.parse.urlparse(d).hostname or 'aurzane.com'
    return d if d.endswith('aurzane.com') else 'aurzane.com'
def sigue_mal(p):
    t, d = p['tipo'], p.get('dato') or ''
    if t in ('sitio_caido', 'sitio_lento'):
        st, _, ms, _ = get('https://' + d + '/'); return st != 200 or (t == 'sitio_lento' and ms >= 3000)
    if t in ('pagina_error', 'script_caido'): return get(d)[0] != 200
    return None   # no se puede comprobar al momento: se verá en la próxima revisión
def disparar(flujo):
    if not (GT and REPO): return False
    st, _, _, _ = get(f'https://api.github.com/repos/{REPO}/actions/workflows/{flujo}/dispatches', {'Authorization': 'Bearer ' + GT, 'Accept': 'application/vnd.github+json', 'Content-Type': 'application/json'}, datos=b'{"ref":"main"}', metodo='POST')
    return st == 204
def ultimas_lineas_log(job, cab):
    """06/12/2026: el diagnóstico de una automatización caída necesita la línea de error real. Antes solo veía el nombre del paso
    y la IA se inventaba la causa («clave SSH» cuando el fallo de «Cifras al día» era «no encuentro la cifra del catálogo»)."""
    try:
        class _NoRed(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a, **k): return None
        op = urllib.request.build_opener(_NoRed)
        try: r = op.open(urllib.request.Request(f'https://api.github.com/repos/{REPO}/actions/jobs/{job}/logs', headers=cab), timeout=30); txt = r.read()
        except urllib.error.HTTPError as e:
            if e.code not in (301, 302, 303, 307, 308): return ''
            txt = urllib.request.urlopen(e.headers['Location'], timeout=60).read()   # el enlace firmado va sin la cabecera de GitHub
        ls = [re.sub(r'^\S+Z ', '', l) for l in txt.decode('utf-8', 'replace').splitlines()]
        ls = [l for l in ls if l.strip() and not l.startswith(('##[group]', '##[endgroup]', '\x1b[36;1m')) and '***' not in l]
        imp = [l for l in ls if re.search(r'error|Error|ERROR|Traceback|exit code|no encuentro|not found|denied|refused|Exception|fatal', l)]
        return 'Últimas líneas del registro:\n' + '\n'.join((imp[-8:] + ['...'] + ls[-12:]))[-2500:] + '\n'
    except Exception as e_:
        return f'(no pude leer el registro: {str(e_)[:80]})\n'
def contexto_de(p):
    t, d = p['tipo'], p.get('dato') or ''; c = ''
    if t == 'red_fallos':
        try: c = '\n'.join(','.join(f) for f in csv.reader(open(os.path.join(RAIZ, 'marketing', 'registro.csv'), encoding='utf-8')) if len(f) > 5 and f[2] == d and f[4] == 'error')[-1500:]
        except Exception: pass
    elif t == 'js_error':
        try:
            m, s, pg = json.loads(d); st, b, _, _ = get(s, t=20)
            c = f'Mensaje: {m}\nArchivo: {s}\nPágina: {pg}\n' + (b.decode('utf-8', 'replace')[:3000] if st == 200 else '')
        except Exception: pass
    elif t == 'automatizacion' and GT and REPO:
        cab = {'Authorization': 'Bearer ' + GT, 'Accept': 'application/vnd.github+json'}
        st, b, _, _ = get(f'https://api.github.com/repos/{REPO}/actions/runs?per_page=30&status=failure', cab)
        for r in (json.loads(b).get('workflow_runs', []) if st == 200 else []):
            if r['name'] == d:
                s2, b2, _, _ = get(r['jobs_url'], cab)
                for j in (json.loads(b2).get('jobs', []) if s2 == 200 else []):
                    c += f"Trabajo {j['name']}: " + ', '.join(f"{x['name']}={x['conclusion']}" for x in j.get('steps', []) if x.get('conclusion') == 'failure') + '\n'
                    if j.get('conclusion') == 'failure': c += ultimas_lineas_log(j['id'], cab)
                break
    elif d.startswith('http'):
        st, b, ms, _ = get(d, t=30); c = f'Estado {st}, {ms} ms. HTML inicial:\n' + b.decode('utf-8', 'replace')[:2500]
    return c
def aplicar(receta, p):
    t, h = p['tipo'], host_de(p)
    if receta == 'vaciar_cache':
        r = remoto(f'site-tools-client domain-all update id={h} flush_cache=1'); time.sleep(6)
        mal = sigue_mal(p)
        return ('pendiente' if mal is None else 'fallo' if mal else 'ok'), f'Caché de {h} vaciada' + ('' if 'OK' in r or not r else ' (sin confirmación)')
    if receta == 'reintentar_flujo':
        if not (GT and REPO): return 'fallo', 'Sin acceso a GitHub'
        cab = {'Authorization': 'Bearer ' + GT, 'Accept': 'application/vnd.github+json'}
        st, b, _, _ = get(f'https://api.github.com/repos/{REPO}/actions/runs?per_page=30', cab)
        for r in (json.loads(b).get('workflow_runs', []) if st == 200 else []):
            if r['name'] == p['dato'] and r['conclusion'] == 'failure':
                s2, _, _, _ = get(f'https://api.github.com/repos/{REPO}/actions/runs/{r["id"]}/rerun', cab, datos=b'', metodo='POST')
                return ('pendiente' if s2 in (201, 204) else 'fallo'), f'Relancé la ejecución {r["id"]}'
        return 'pendiente', 'No había ejecución fallida reciente que relanzar'
    if receta == 'relanzar_marketing': return ('pendiente' if disparar('marketing.yml') else 'fallo'), 'Relancé el marketing automático'
    if receta == 'relanzar_enlaces': return ('pendiente' if disparar('enlaces.yml') else 'fallo'), 'Relancé la revisión de enlaces'
    if receta == 'diagnostico_ia':
        # antes de diagnosticar, se comprueba otra vez: si ya no pasa, era un fallo puntual y no se inventa una causa (auditoría 16/11/2026)
        try:
            if sigue_mal(p) is False: return 'ok', 'Lo comprobé de nuevo y ya no ocurre: fue un fallo puntual, no hacía falta tocar nada.'
        except Exception: pass
        previas = [x for x in REP if x['tipo'] == t and x['resultado'] == 'ok'][:5]
        memoria = '\n'.join(f"- {x['problema'][:120]} → se arregló con «{NOMBRES.get(x['receta'], x['receta'])}»" for x in previas)
        sug = gemini('Eres el ingeniero de mantenimiento de AURZANE, una web de psicología en SiteGround (HTML y PHP propios, NO usa WordPress; subdominios mind, nexus, live, learn, build, ovp; despliegue con GitHub Actions; marketing automático en redes con sus APIs) '
                     'con automatizaciones en GitHub Actions y Supabase. Responde en español, sin rayas largas, en máximo 8 líneas: 1) causa más probable, '
                     '2) cómo arreglarlo paso a paso, 3) si es seguro hacerlo automáticamente.\n\nProblema: ' + p['texto'] + '\n\nContexto:\n' + contexto_de(p)[:5000] +
                     ('\n\nCasos parecidos que se arreglaron antes:\n' + memoria if memoria else '') +
                     ('\n\nLecciones de errores de JavaScript ya resueltos:\n' + '\n'.join(f'- {c_} Arreglo: {a_}' for _, c_, a_ in LECCIONES_JS) if t == 'js_error' else ''))
        if sug: sug = 'Hipótesis de la IA, sin comprobar (revísala antes de cambiar nada):\n' + sug
        return ('escalado' if sug else 'fallo'), ('Hipótesis de la IA lista' if sug else f'Sin diagnóstico ({gem_estado})'), sug
    return 'escalado', 'Necesita que lo revises tú'
# ---------- 16c. Tienda de libros, librero IA, boletín y libro del día en Telegram: vigila, repara y aprende de los avisos ----------
try:
    st_t, b_t, _, _ = get('https://aurzane.com/libros/', t=40)
    html_t = b_t.decode('utf-8', 'replace') if st_t == 200 else ''
    if st_t != 200:
        aviso('alto', f'La tienda de libros no responde ({st_t}). Relancé su actualización.', 'tienda', 'caida'); disparar('tienda.yml')
    else:
        fa = (re.search(r'Actualizada el (\d{4}-\d{2}-\d{2})', html_t) or [None, ''])[1]
        dias_t = (AHORA.date() - datetime.date.fromisoformat(fa)).days if fa else 99
        if dias_t >= 2:
            ok_d = disparar('tienda.yml'); acciones.append(f'La tienda llevaba {dias_t} días sin actualizarse: relancé su actualización.' if ok_d else '')
            if dias_t >= 4: aviso('medio', f'La tienda de libros lleva {dias_t} días sin actualizarse aunque la relancé.', 'tienda', 'vieja')
    st_l, b_l, _, _ = get('https://aurzane.com/libros/libros.json', t=40)
    libros_t = json.loads(b_l) if st_l == 200 else []
    if len(libros_t) < 20: aviso('medio', f'El catálogo de libros de pago tiene solo {len(libros_t)} libros o no se pudo leer ({st_l}).', 'tienda', 'catalogo')
    # muestras: fichas que abren, enlaces de Amazon con la etiqueta de afiliado y portadas que cargan
    import random as _r
    malos = []
    for x in _r.sample(libros_t, min(4, len(libros_t))):
        if 'tag=z5464099v-21' not in x.get('u', ''): malos.append(f'sin etiqueta de afiliado: {x["t"]}')
        if get(x['f'], t=30)[0] != 200: malos.append(f'ficha que no abre: {x["f"]}')
        if x.get('img') and get(x['img'], t=20)[0] not in (200, 302): malos.append(f'portada rota: {x["t"]}')
    if malos: aviso('bajo', 'Tienda: ' + '; '.join(malos[:4]), 'tienda', 'muestras')
    if get('https://aurzane.com/boletin/', t=30)[0] != 200: aviso('medio', 'La página del boletín no abre.', 'boletin', 'pagina')
    # libro del día en Telegram: si hoy no salió y ya pasó su hora, se relanza
    tl = leer('../marketing/telegram_libros.json', {})
    if tl.get('enviados') and AHORA.hour >= 18 and not (tl.get('dias') or {}).get(HOY) and len(tl['enviados']) < 365:
        if disparar('telegram-libros.yml'): acciones.append('El libro del día de Telegram no había salido: lo relancé.')
    # avisos que dejan los visitantes con «¿Algo no funciona?» en la tienda y la biblioteca
    crudo = remoto('cat www/aurzane.com/privado-ai/incidencias.json 2>/dev/null')
    inc = json.loads(crudo) if crudo.strip().startswith('[') else []
    nuevas = [x for x in inc if x.get('estado') == 'nuevo']
    vistas = set(ESTADO.get('incidencias_vistas', []))
    for x in nuevas:
        k = hashlib.md5((x.get('fecha', '') + x.get('hora', '') + x.get('texto', '')).encode()).hexdigest()[:10]
        if k in vistas: continue
        vistas.add(k)
        pg = x.get('pagina', '')
        ok_pg = get(pg, t=30)[0] == 200 if pg.startswith('https://') and 'aurzane.com' in pg else None
        diag = gemini_rapido('Un visitante de AURZANE avisa de este problema en ' + pg + ': «' + x.get('texto', '')[:400] + '». La página responde ' +
                             ('bien' if ok_pg else 'con error' if ok_pg is False else 'sin comprobar') + '. En una frase en español: qué puede ser y qué hay que revisar.')
        aviso('medio' if ok_pg is False else 'bajo', f'Aviso de un visitante en {pg or "la tienda"}: «{x.get("texto", "")[:160]}»' + (f' · Diagnóstico IA: {diag.strip()[:200]}' if diag else ''), 'visitante', k)
    ESTADO['incidencias_vistas'] = list(vistas)[-500:]
    # uso del librero (para aprender qué se busca)
    crudo2 = remoto(f'cat www/aurzane.com/privado-ai/librero-{HOY}.json 2>/dev/null')
    if crudo2.strip().startswith('{'): print('::notice title=AI::Librero IA: ' + str(json.loads(crudo2).get('total', 0)) + ' preguntas hoy')
    acciones[:] = [a for a in acciones if a]
except Exception as e:
    print('::notice title=AI::Revisión de la tienda con un fallo:', str(e)[:200])

# 1) verificar lo pendiente de revisiones anteriores
for x in REP:
    if x['resultado'] == 'pendiente' and x['fecha'] < AHORA.isoformat()[:16]:
        ok = x['clave'] not in claves_ahora
        x['resultado'] = 'ok' if ok else 'fallo'; x['detalle'] += ' · verificado en la revisión siguiente: ' + ('ya no aparece' if ok else 'sigue pasando')
        aprender(x['tipo'], x['receta'], ok)
        if x.get('firma') in CONOC: CONOC[x['firma']]['ok' if ok else 'fallo'] += 1
# 2) solicitudes desde el admin
pedidas = set()
for s_ in SOL:
    if s_.get('id') in hechas_sol: continue
    hechas_sol.add(s_.get('id'))
    if s_.get('clave') in claves_ahora: pedidas.add(s_['clave']); continue
    u = (s_.get('url') or '').strip(); txt = (s_.get('texto') or '').strip()
    p = {'tipo': 'peticion', 'dato': u, 'texto': txt or ('Revisar ' + u), 'clave': 'sol-' + str(s_.get('id'))}
    pasos = []
    if u.startswith('https://') and re.search(r'(^|\.)aurzane\.com$', urllib.parse.urlparse(u).hostname or ''):
        h = urllib.parse.urlparse(u).hostname
        st, b, ms, _ = get(u); pasos.append(f'La página responde {st} en {ms} ms')
        remoto(f'site-tools-client domain-all update id={h} flush_cache=1'); pasos.append(f'Vacié la caché de {h}')
        t = b.decode('utf-8', 'replace')
        enl = list(dict.fromkeys(urllib.parse.urljoin(u, html.unescape(m)) for m in re.findall(r'href="([^"#]+)"', t) if not m.startswith(('mailto:', 'tel:', 'javascript:'))))[:60]
        rotos_p = [x for x in enl if re.match(r'^https://([a-z]+\.)?aurzane\.com/', x) and get(x, t=20)[0] != 200]
        pasos.append(f'Revisé {len(enl)} enlaces de la página: {len(rotos_p)} rotos' + (': ' + ', '.join(rotos_p[:5]) if rotos_p else ''))
        errs = [l for l in (remoto('tail -n 2000 www/aurzane.com/privado-ai/errores.log 2>/dev/null') or '').splitlines() if urllib.parse.urlparse(u).path in l and h in l][-10:]
        pasos.append(f'{len(errs)} errores de JavaScript registrados en esa página')
    ctx = '\n'.join(pasos)
    sug = gemini('Eres el ingeniero de mantenimiento de AURZANE (web de psicología en SiteGround, HTML/PHP, GitHub Actions, Supabase). Adrián, el dueño, pide: '
                 + (txt or 'revisar la página') + (f'\nURL: {u}' if u else '') + '\n\nLo que ya comprobé:\n' + ctx +
                 '\n\nResponde en español, sin rayas largas, en máximo 10 líneas: qué pasa y cómo se arregla, paso a paso.')
    anotar(p['clave'], 'peticion', p['texto'], 'revision_pedida', 'escalado' if sug or pasos else 'fallo', ctx, sug)
    acciones.append('Atendí tu petición de reparación: ' + (txt[:80] or u[:80]) + '.')
# 3) reparar los avisos de ahora
hechos = 0; necesita = []; aprendidas = 0
for p in problemas:
    t = p.get('tipo') or 'desconocido'
    if hechos >= 8: continue
    hist_c = [x for x in REP if x['clave'] == p['clave']]
    probadas = {x['receta'] for x in hist_c if x['fecha'][:10] >= (AHORA - datetime.timedelta(days=3)).date().isoformat()}
    f_ = firma_de(p); con = CONOC.get(f_)
    agotadas = t in RECETAS and all(r in probadas for r in RECETAS[t])
    if (t not in RECETAS or agotadas) and (not con or con['fallo'] >= 3 and con['ok'] == 0) and GEM and not any(x.get('firma') == f_ and x['receta'] == 'aprender' and x['fecha'][:10] == HOY for x in REP):
        con = aprender_desconocido(p, f_, probadas)
        if con: aprendidas += 1; anotar(p['clave'], t, p['texto'], 'aprender', 'ok', 'Aprendí qué hacer con este problema nuevo: ' + NOMBRES.get(con['receta'], con['receta']) + '. ' + con['motivo'], con.get('explicacion', ''), f_)
    lista_r = list(RECETAS.get(t, []))
    if con and con['receta'] not in lista_r and not (con['fallo'] >= 3 and con['ok'] == 0): lista_r.insert(0, con['receta'])
    if not lista_r and GEM: lista_r = ['diagnostico_ia']
    if not lista_r: continue
    p['_firma'] = f_; RECETAS_P = lista_r
    if any(x['resultado'] == 'pendiente' for x in hist_c): continue
    orden = sorted([r for r in RECETAS_P if r != 'diagnostico_ia'], key=lambda r: -tasa(t, r)) + [r for r in RECETAS_P if r == 'diagnostico_ia']
    siguiente = next((r for r in orden if r not in probadas), None)
    if siguiente is None:
        if p['clave'] in pedidas: siguiente = orden[0]
        else: necesita.append(p); continue
    # Grupo de control (19/11/2026): 1 de cada 5 fallos de pruebas solo se observa, sin tocar nada. Así se sabe si vaciar la caché
    # de verdad arregla algo o si el fallo se iba solo (antes contaba como acierto cualquier fallo que desaparecía).
    if t == 'prueba_fallida' and siguiente == 'vaciar_cache' and int(hashlib.md5((p['clave'] + HOY).encode()).hexdigest(), 16) % 5 == 0:
        mal = sigue_mal(p); siguiente = 'observar'
        res = (('pendiente' if mal is None else 'fallo' if mal else 'ok'), 'Solo observado, sin tocar nada (grupo de control para medir si las reparaciones sirven)')
    else:
        res = aplicar(siguiente, p)
    hechos += 1
    resultado, detalle = res[0], res[1]; sug = res[2] if len(res) > 2 else ''
    anotar(p['clave'], t, p['texto'], siguiente, resultado, detalle, sug, f_)
    if resultado in ('ok', 'fallo') and siguiente != 'diagnostico_ia':
        aprender(t, siguiente, resultado == 'ok')
        if f_ in CONOC and CONOC[f_]['receta'] == siguiente: CONOC[f_]['ok' if resultado == 'ok' else 'fallo'] += 1
    if resultado == 'ok': acciones.append(f'Reparado: {p["texto"].rstrip(".")} ({NOMBRES.get(siguiente, siguiente).lower()}).')
    if resultado == 'escalado': necesita.append(p)
if necesita: acciones.append(f'Te dejé {len(necesita)} problemas en Reparaciones del admin con lo que probé' + (' y el diagnóstico de la IA.' if GEM else '.'))
REP = REP[:500]
json.dump(REP, open(OUT + '/reparaciones.json', 'w', encoding='utf-8'), ensure_ascii=False)
guardar('aprendizaje_reparaciones.json', APR); guardar('conocimiento.json', CONOC);
if aprendidas: acciones.append(f'Aprendí a tratar {aprendidas} problemas que no conocía; lo anoté en Reparaciones.')
ESTADO['solicitudes_hechas'] = sorted(hechas_sol)[-500:]
if GEM and gem_estado == 'sin clave':
    gemini('Responde solo: ok', 10)
print('::notice title=AI::Gemini: ' + (gem_estado if GEM else 'sin clave'))
reparaciones_inf = {'conocimiento': [dict(v, firma=k.split('|', 1)[1][:120]) for k, v in list(CONOC.items())[-40:]], 'log': [e_ for e_ in REP if e_.get('fecha', '') >= (AHORA - datetime.timedelta(hours=24)).isoformat()[:16] or e_.get('clave') in claves_ahora][:80], 'log_total': len(REP), 'aprendizaje': {k: v for k, v in APR.items()}, 'control': {t_: {'observar': round(tasa(t_, 'observar'), 2), **{r_: round(tasa(t_, r_), 2) for r_ in SEGURAS if f'{t_}|{r_}' in APR}} for t_ in {k.split('|')[0] for k in APR if k.endswith('|observar')}}, 'nombres': NOMBRES, 'gemini': gem_estado if GEM else 'sin clave',
                    'pendientes_solicitud': sum(1 for x in SOL if x.get('id') not in hechas_sol)}

if CAPTCHA['n']: print('::notice title=AI::SiteGround pidió verificación anti-robots ' + str(CAPTCHA['n']) + ' veces; comprobado desde el servidor (' + str(CAPTCHA['servidor_ok']) + ' bien).')
# ---------- 10. Resumen ----------
nivel = 'mal' if any(p['nivel'] == 'mal' for p in problemas) else ('medio' if problemas else 'ok')
lineas = [f'Revisé {len(HOSTS)} sitios, {len(CLAVE)} páginas clave, {len(autos)} automatizaciones y las publicaciones en redes.',
          # 19/11/2026: un resumen corto (antes pegaba el texto entero de los 4 primeros avisos)
          'Todo funciona bien.' if nivel == 'ok' else (f'Hay {len(problemas)} aviso' + ('s' if len(problemas) != 1 else '') + '. Lo más urgente: ' + (lambda p: (p['texto'][:150].rsplit(' ', 1)[0] + '…') if len(p['texto']) > 150 else p['texto'])(sorted(problemas, key=lambda p: {'mal': 0, 'medio': 1}.get(p['nivel'], 2))[0])),
          f'Redes: {mk["ok_24h"]} publicaciones en 24 h' + (f' y {mk["fallos_24h"]} fallos.' if mk['fallos_24h'] else ', sin fallos.'),
          f'Errores de visitantes: {errores["total_24h"]} en 24 h.' if log else 'Errores de visitantes: el registro empieza a contar desde ahora.',
          (f'Arreglé sola {len(acciones)} cosas.' if acciones else 'No hizo falta arreglar nada.'),
          (f'Novedades anunciadas hoy: {sum(1 for n in nov if n["fecha"] == HOY)}.'),
          (f'Cola: {len(pend)} propuestas por revisar en el admin.' if pend else 'Cola de propuestas vacía.')]
hist = leer('historial.json', [])
hist.append({'fecha': AHORA.isoformat()[:16], 'estado': nivel, 'avisos': len(problemas), 'arreglos': len(acciones), 'errores_24h': errores['total_24h'], 'redes_ok_24h': mk['ok_24h'], 'cola': len(pend), 'publicados': len(aprob), 'pruebas_ok': sum(1 for x in pruebas.get('resultados', []) if x['ok']), 'pruebas_total': len(pruebas.get('resultados', []))})
guardar('historial.json', hist[-400:])
if DIARIO: ESTADO['diario'] = HOY
guardar('estado.json', ESTADO)
informe = {'fecha': AHORA.isoformat(), 'estado': nivel, 'resumen': '\n'.join(lineas), 'resumen_fuente': 'automático', 'problemas': problemas, 'acciones': acciones,
           'sitios': sitios, 'paginas': paginas, 'errores': errores, 'automatizaciones': autos, 'enlaces': enlaces, 'marketing': mk, 'novedades': nov[:30], 'pagespeed': ps,
           'cola': len(pend), 'aprobados_total': len(aprob), 'publicados': [{k: x.get(k) for k in ('id', 'tipo', 'titulo', 'portada', 'publicado', 'paginas', 'lic', 'pdf_local')} for x in aprob[:40]],
           'autodescartes': autodesc[:60], 'citas_aprobadas': len(citas_ok), 'contenido_viejo': viejos, 'pruebas': pruebas, 'servicios': servicios, 'reparaciones': reparaciones_inf, 'conexiones': {'huerfanas': conexiones['huerfanas'][:80], 'n_huerfanas': len(conexiones['huerfanas']), 'fuera_sitemap': conexiones['fuera_sitemap'][:80], 'n_fuera': len(conexiones['fuera_sitemap']), 'redirecciones': conexiones['redirecciones'][-40:]}, 'dominio': dominio, 'vencimientos': sorted(vencimientos, key=lambda x: x['dias']), 'seguridad': seguridad, 'seo': seo, 'historial': hist[-120:], 'diario': DIARIO}
json.dump(informe, open(OUT + '/informe.json', 'w', encoding='utf-8'), ensure_ascii=False)

# ---------- 11. Aviso por Telegram (cuando Adrián escribe /aurzane al bot por privado) ----------
TG = os.environ.get('TELEGRAM_TOKEN', '')
if TG:
    chat = remoto('cat www/aurzane.com/privado-ai/telegram_chat 2>/dev/null').strip()
    if not chat:
        st, b, _, _ = get(f'https://api.telegram.org/bot{TG}/getUpdates?allowed_updates=%5B%22message%22%5D')
        for u in reversed(json.loads(b or b'{}').get('result', [])) if st == 200 else []:
            m = u.get('message', {})
            if m.get('chat', {}).get('type') == 'private' and (m.get('text') or '').strip().lower().startswith('/aurzane'):
                chat = str(m['chat']['id']); remoto(f'mkdir -p www/aurzane.com/privado-ai && echo {chat} > www/aurzane.com/privado-ai/telegram_chat')
                break
    print('::notice title=AI::Telegram privado: ' + ('conectado' if chat else 'sin conectar (escribe /aurzane al bot)'))
    if chat and (problemas or acciones or DIARIO):
        txt = '🤖 AURZANE AI Manager\n' + ('✅ ' if nivel == 'ok' else '⚠️ ') + '\n'.join(lineas) + '\n\nPanel: https://aurzane.com/admin.html'
        get(f'https://api.telegram.org/bot{TG}/sendMessage', {'Content-Type': 'application/json'}, datos=json.dumps({'chat_id': chat, 'text': txt[:3900], 'disable_web_page_preview': True}).encode(), metodo='POST')
print('::notice title=AI::' + lineas[1])
