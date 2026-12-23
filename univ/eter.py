"""Cifras oficiales de las instituciones de educación superior europeas: ETER (European Tertiary Education Register), 23/12/2026.
ETER es el registro de la Comisión Europea con los datos que envían las oficinas de estadística de cada país: estudiantes por nivel,
titulados, personal, año de fundación, titularidad, tipo de institución, etc. Web: https://www.eter-project.com

Licencia: desde 2025 ETER se publica como «EHESO Microdata» (European Higher Education Sector Observatory, Comisión Europea) con
licencia Creative Commons BY 4.0 (https://national-policies.eacea.ec.europa.eu/eheso/micro-data-access): se puede reutilizar sin pago
citando la fuente (EHESO/ETER) y avisando de cualquier cambio en los datos. Las condiciones antiguas de ETER (https://eter-project.com/?p=719)
no dejaban redistribuir la base: por prudencia la descarga completa se queda en el ejecutor (ETER_CRUDO, fuera del repositorio) y
aquí solo se guardan las cifras que salen en cada ficha de AURZANE, con su fuente y año.

Descarga (por orden; la primera que funcione):
  1. API oficial 4.0: POST https://eter-project.com/api/4.0/HEIs/query/flattened filtrando por año (BAS.REFYEAR.v). Si hay
     secretos ETER_USER y ETER_PASS se entra con usuario (POST /users/login) para tener también los datos de acceso restringido.
  2. API oficial 4.0: GET /HEIs/full/flattened (todo de una vez).
  3. Volcado CSV oficial en Zenodo (comunidad ETER, DOI 10.5281/zenodo.7871040, última versión).
Emparejamiento con las fichas (univ/data/universidades_paginas.json, lo deja gen.py en cada publicación): dentro del mismo país,
por dominio de la web oficial (solo si es único en los dos lados y la web de la ficha es la portada) y, si no, por nombre exacto
normalizado (nombre nacional o inglés frente a nombre y alias de la ficha, también único en los dos lados). Nada de parecidos.
Salida: univ/data/eter.json {fuente, anio, descarga, universidades: {clave de ficha: cifras}} + univ/data/eter.log (cobertura)
        + univ/data/eter_campos.txt (variables que trae la fuente y cuáles se usan, para revisar si ETER cambia los nombres).
Uso: python3 univ/eter.py   (ETER_CRUDO=carpeta para la descarga; por defecto /tmp/eter-crudo)"""
import csv, datetime, gzip, io, json, os, re, sys, unicodedata, urllib.parse, urllib.request, zipfile

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
CRUDO = os.environ.get('ETER_CRUDO') or '/tmp/eter-crudo'
HOSTS = ['https://eter-project.com/api/4.0', 'https://www.eter-project.com/api/4.0']
ZENODO = 'https://zenodo.org/api/records/7871040'
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AURZANE-datos/1.0 (+https://aurzane.com)', 'Accept': 'application/json'}
HOY = datetime.date.today()
PAIS = {'el': 'gr', 'uk': 'gb'}   # ETER usa los códigos de Eurostat
FALTA = {'', 'm', 'a', 'x', 'xc', 'xr', 'c', 's', 'n', 'na', 'nan', 'none', 'null', '-', '.', ':'}
log = []


def p(*a):
    t = ' '.join(str(x) for x in a); print(t, flush=True); log.append(t)


# ---------------------------------------------------------------- descarga
def pedir(url, cuerpo=None, token=None, t=300):
    h = dict(UA)
    if cuerpo is not None: h['Content-Type'] = 'application/json'
    if token: h['Authorization'] = 'Bearer ' + token
    r = urllib.request.Request(url, data=json.dumps(cuerpo).encode() if cuerpo is not None else None, headers=h, method='POST' if cuerpo is not None else 'GET')
    return urllib.request.urlopen(r, timeout=t).read()


def filas_de(b):
    d = json.loads(b)
    if isinstance(d, dict):
        for k in ('data', 'results', 'HEIs', 'heis', 'items'):
            if isinstance(d.get(k), list): return d[k]
        return []
    return d if isinstance(d, list) else []


def entrar(host):
    u, c = os.environ.get('ETER_USER'), os.environ.get('ETER_PASS')
    if not (u and c): return None
    try:
        r = json.loads(pedir(host + '/users/login', {'email': u, 'password': c}, t=60))
        p('Sesión iniciada en ETER (datos de acceso restringido incluidos)'); return r.get('token')
    except Exception as ex:
        p('No se pudo entrar con usuario en ETER, se sigue con los datos públicos:', ex); return None


PAISES_ETER = ['AT', 'BE', 'BG', 'CH', 'CY', 'CZ', 'DE', 'DK', 'EE', 'EL', 'ES', 'FI', 'FR', 'HR', 'HU', 'IE', 'IS', 'IT', 'LI', 'LT', 'LU', 'LV',
               'MT', 'NL', 'NO', 'PL', 'PT', 'RO', 'SE', 'SI', 'SK', 'UK', 'AL', 'BA', 'ME', 'MK', 'RS', 'TR', 'UA', 'MD', 'GE', 'XK', 'AD', 'VA']


def consulta(host, filtro, token, t=150, intentos=2):
    import time
    for k in range(intentos):
        try: return filas_de(pedir(host + '/HEIs/query/flattened', {'filter': filtro, 'fieldIds': {}, 'searchTerms': []}, token, t=t))
        except Exception as ex:
            err = ex
            if getattr(ex, 'code', None) in (400, 401, 403, 404): break
            time.sleep(5 + 10 * k)
    raise err


def bajar_api():
    """Por país y año (respuestas pequeñas: pedir un año entero con todas las variables tardaba minutos y el servidor cortaba)."""
    for host in HOSTS:
        token = entrar(host)
        prueba = None
        for filtro in ({'BAS.COUNTRY.v': 'LU', 'BAS.REFYEAR.v': HOY.year - 4}, {'BAS.COUNTRY.v': 'LU'}):
            try:
                prueba = consulta(host, filtro, token, t=90); p(f'  prueba {host} {filtro}: {len(prueba)} filas'); break
            except Exception as ex: p(f'  prueba {host} {filtro}: {ex}')
        if prueba is None: continue
        filas = []
        for pa in PAISES_ETER:
            con, fallos = 0, 0
            for a in range(HOY.year - 1, 2010, -1):
                try: f = consulta(host, {'BAS.COUNTRY.v': pa, 'BAS.REFYEAR.v': a}, token)
                except Exception as ex:
                    fallos += 1; p(f'  {pa} {a}: {ex}')
                    if fallos >= 3: break
                    continue
                if f: filas += f; con += 1
                if con >= 3 or (not con and a < HOY.year - 8): break   # sus 3 años más recientes con datos
            p(f'  {pa}: {con} años, {len(filas)} filas en total')
        if filas: return filas, f'API oficial de ETER/EHESO ({host}/HEIs/query/flattened, por país y año)'
    return [], ''


def pistas():
    """Si nada funciona: busca en la web de descarga de ETER las direcciones de su API, para ajustar este script."""
    try:
        h = pedir('https://eter-project.com/data/data-for-download-and-visualisations/database/', t=60).decode('utf-8', 'replace')
        urls = set(re.findall(r'https?://[\w./-]*(?:api|eheso|observatory)[\w./-]*', h, re.I))
        for src in re.findall(r'<script[^>]+src="([^"]+)"', h)[:15]:
            try:
                js = pedir(urllib.parse.urljoin('https://eter-project.com/', src), t=60).decode('utf-8', 'replace')
                urls |= set(re.findall(r'https?://[\w./-]*(?:api|eheso|observatory)[\w./-]*', js, re.I))
                urls |= {'(ruta) ' + x for x in re.findall(r'["\'](/api/[\w./-]+)["\']', js)}
            except Exception: pass
        p('Pistas de la web de ETER:', ' | '.join(sorted(urls))[:3000])
    except Exception as ex: p('Pistas: no responde la web de ETER:', ex)


def bajar_zenodo():
    try:
        r = json.loads(pedir(ZENODO, t=60))
        lat = (r.get('links') or {}).get('latest')
        if lat: r = json.loads(pedir(lat if lat.startswith('https://zenodo.org/api/') else lat.replace('https://zenodo.org/records/', 'https://zenodo.org/api/records/'), t=60))
        fs = r.get('files') or []
        f = next((x for x in fs if re.search(r'\.(csv|zip)$', x.get('key', ''), re.I)), None)
        if not f: p('  Zenodo: sin CSV en', r.get('id')); return [], ''
        url = (f.get('links') or {}).get('self') or (f.get('links') or {}).get('download')
        p('  Zenodo:', r.get('metadata', {}).get('title'), r.get('metadata', {}).get('publication_date'), f['key'])
        b = pedir(url, t=900)
        if f['key'].lower().endswith('.zip'):
            z = zipfile.ZipFile(io.BytesIO(b)); n = max((x for x in z.namelist() if x.lower().endswith('.csv')), key=lambda x: z.getinfo(x).file_size)
            b = z.read(n)
        t = b.decode('utf-8-sig', 'replace')
        dial = csv.Sniffer().sniff(t[:20000], delimiters=';,\t')
        return list(csv.DictReader(io.StringIO(t), dialect=dial)), f'Volcado oficial de ETER en Zenodo ({url})'
    except Exception as ex:
        p('  Zenodo:', ex); return [], ''


def descargar():
    os.makedirs(CRUDO, exist_ok=True)
    f = os.path.join(CRUDO, 'eter.json.gz')
    if os.path.exists(f) and os.environ.get('ETER_REUSAR'):
        d = json.load(gzip.open(f, 'rt', encoding='utf-8')); return d['filas'], d['origen']
    filas, origen = bajar_api()
    if not filas: filas, origen = bajar_zenodo()
    if not filas: pistas()
    if filas: json.dump({'filas': filas, 'origen': origen}, gzip.open(f, 'wt', encoding='utf-8'))
    return filas, origen


# ---------------------------------------------------------------- normalización
def plano(x, pre=''):
    """{'BAS': {'WEBSITE': {'v': ...}}} o {'BAS.WEBSITE.v': ...} → {'BAS.WEBSITE': ...} (sin las marcas de calidad)."""
    o = {}
    for k, v in (x or {}).items():
        k2 = f'{pre}.{k}' if pre else str(k)
        if isinstance(v, dict):
            if 'v' in v and not any(isinstance(w, dict) for w in v.values()): o[k2.upper()] = v['v']
            else: o.update(plano(v, k2))
        else:
            ku = k2.upper()
            if re.search(r'\.(F|FLAG|FLAGS|R|REMARK|REMARKS|C|COMMENT)$', ku): continue
            o[re.sub(r'\.V$', '', ku)] = v
    return o


def num(v):
    if v is None: return None
    if isinstance(v, (int, float)): return v if v == v and v >= 0 else None
    s = str(v).strip()
    if s.lower() in FALTA: return None
    s = s.replace(' ', '').replace('\u00a0', '')
    if re.fullmatch(r'\d{1,3}(\.\d{3})+', s): s = s.replace('.', '')
    s = s.replace(',', '.')
    try:
        x = float(s); return (int(x) if x.is_integer() else x) if x >= 0 else None
    except ValueError: return None


def txt(v):
    s = str(v).strip() if v is not None else ''
    return '' if s.lower() in FALTA else s


MALAS = r'(WOM|WOMEN|FEM|MEN\b|MALE|FOR|NAT|MOB|CIT|FOE|FIELD|ISCEDF|UNCL|UNKN|INDIC|SHARE|RATIO|PERC|PART|FULL|PT|FT\b|AGE|NEW|ENTR|LANG|EXCH|INCOM|OUTG|COUNTRY|REG|DISTR)'


def elegir(claves, buenas, malas=None, todas=None):
    """La clave más corta que cumple todas las expresiones de «buenas» y ninguna de «malas»."""
    c = [k for k in claves if all(re.search(b, k) for b in buenas) and not (malas and re.search(malas, k))]
    return min(c, key=lambda k: (len(k), k)) if c else None


CONOCIDAS = {   # nombres reales del volcado oficial (junio de 2023); si ETER los cambia, se buscan por parecido (detectar)
    'id': 'BAS.ETERID', 'anio': 'BAS.REFYEAR', 'nombre': 'BAS.INSTNAME', 'nombre_en': 'BAS.INSTNAMEENGL', 'pais': 'BAS.COUNTRY',
    'web': 'BAS.WEBSITE', 'fundacion': 'BAS.FOUNDYEAR', 'titularidad': 'BAS.LEGALSTAT', 'categoria': 'BAS.INSTCATSTAND', 'ciudad': 'GEO.CITY',
    'distancia': 'STUD.DISTEDUINST', 'investigacion': 'RES.RESACTIVE', 'hospital': 'BAS.UNIHOSP', 'grado_max': 'STUD.HIGHDEG',
    'estudiantes': 'STUD.TOTALISCED5-7', 'doctorandos': 'RES.STUDISCED8TOTAL', 'extranjeros': 'STUD.ISCED5_7FOR',
    'titulados': 'GRAD.TOTALISCED5-7', 'doctores': 'RES.GRADISCED8TOTAL', 'pdi_fte': 'PERS.ACAFTETOTAL',
    'pdi_hc': ['PERS.ACAHCMEN', 'PERS.ACAHCWOMEN', 'PERS.ACAHCGENUNCL'], 'personal_hc': 'PERS.TOTALHC', 'personal_fte': 'PERS.TOTALFTE',
}


def detectar(claves):
    m = detectar_parecido(claves)
    for k, v in CONOCIDAS.items():
        if all(x in claves for x in (v if isinstance(v, list) else [v])): m[k] = v
    return m


def detectar_parecido(claves):
    K = sorted(claves)
    m = {
        'id': elegir(K, [r'ETERID$'], r'YEAR') or elegir(K, [r'ETER.?ID'], r'YEAR'),
        'anio': elegir(K, [r'REFYEAR']) or elegir(K, [r'(^|\.)YEAR$']),
        'nombre': elegir(K, [r'INSTNAME'], r'ENG|TRANS'),
        'nombre_en': elegir(K, [r'INSTNAME', r'ENG']),
        'pais': elegir(K, [r'^BAS\.COUNTRY$']) or elegir(K, [r'COUNTRY(CODE)?$'], r'NAME'),
        'web': elegir(K, [r'WEBSITE|WEBADDR|URL']),
        'fundacion': elegir(K, [r'FOUND'], r'YEAR.*YEAR'),
        'titularidad': elegir(K, [r'LEGALSTATUS'], r'YEAR'),
        'categoria': elegir(K, [r'INSTCATSTAND']) or elegir(K, [r'CATSTAND|CATEGORY.?STAND']),
        'ciudad': elegir(K, [r'CITY'], r'POP|NUTS'),
        'distancia': elegir(K, [r'DIST'], r'DISTR'),
        'investigacion': elegir(K, [r'RES.?ACT']),
        'hospital': elegir(K, [r'HOSP']),
        'grado_max': elegir(K, [r'HIGH.?DEG']),
        # estudiantes y titulados: el total de ISCED 5 a 7 (ciclos cortos, grado y máster) y el de ISCED 8 (doctorado)
        'estudiantes': elegir(K, [r'^STUD', r'ISCED\s*5\s*-?\s*7', r'TOT'], MALAS) or elegir(K, [r'^STUD', r'(5-7|57)', r'TOT'], MALAS) or elegir(K, [r'^STUD', r'ISCED\s*5\s*-?\s*7'], MALAS),
        'doctorandos': elegir(K, [r'^STUD', r'ISCED\s*8', r'TOT'], MALAS) or elegir(K, [r'^STUD', r'ISCED\s*8'], MALAS),
        'extranjeros': elegir(K, [r'^STUD', r'ISCED\s*5\s*-?\s*7', r'FOR', r'TOT'], r'(WOM|FEM|MEN\b|FIELD|ISCEDF|SHARE|RATIO|PERC|MOB)') or elegir(K, [r'^STUD', r'(5-7|57)', r'FOR'], r'(WOM|FEM|MEN\b|FIELD|ISCEDF|SHARE|RATIO|PERC|MOB)'),
        'titulados': elegir(K, [r'^GRAD', r'ISCED\s*5\s*-?\s*7', r'TOT'], MALAS) or elegir(K, [r'^GRAD', r'(5-7|57)'], MALAS),
        'doctores': elegir(K, [r'^GRAD', r'ISCED\s*8', r'TOT'], MALAS) or elegir(K, [r'^GRAD', r'ISCED\s*8'], MALAS),
        'pdi_hc': elegir(K, [r'^PERS', r'ACAD', r'HC'], r'(WOM|FEM|MEN\b|FOR|NAT|SHARE|RATIO|PERC|FIELD|PROF|PHD|JUN|SEN)'),
        'pdi_fte': elegir(K, [r'^PERS', r'ACAD', r'FTE'], r'(WOM|FEM|MEN\b|FOR|NAT|SHARE|RATIO|PERC|FIELD|PROF|PHD|JUN|SEN)'),
        'personal_hc': elegir(K, [r'^PERS', r'TOT', r'HC'], r'(ACAD|WOM|FEM|MEN\b|FOR|NAT|SHARE|RATIO|PERC|FIELD)'),
        'personal_fte': elegir(K, [r'^PERS', r'TOT', r'FTE'], r'(ACAD|WOM|FEM|MEN\b|FOR|NAT|SHARE|RATIO|PERC|FIELD)'),
    }
    # si no hay total de ISCED 5-7, la suma de 5, 6 y 7 (solo si están los tres)
    for k, raiz in (('estudiantes', '^STUD'), ('titulados', '^GRAD')):
        if not m[k]:
            partes = [elegir(K, [raiz, rf'ISCED\s*{n}(?!\d|\s*-)', r'TOT'], MALAS) or elegir(K, [raiz, rf'ISCED\s*{n}(?!\d|\s*-)'], MALAS) for n in (5, 6, 7)]
            if all(partes): m[k] = partes
    return m


def norm(s):
    s = unicodedata.normalize('NFKD', re.sub(r'\(.*?\)', ' ', str(s or '')).lower()).encode('ascii', 'ignore').decode()
    s = re.sub(r'\b(the|of|and|at|in|de|del|la|el|y|e|et|du|des|di|da|do|der|die|das|und|fur|van|voor|en|i|w|im|an|am)\b', ' ', s.replace('&', ' '))
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


def dominio(u):
    u = (u or '').strip().lower()
    if not u: return '', ''
    pr = urllib.parse.urlparse(u if '//' in u else 'http://' + u)
    h = re.sub(r'^(www\d?|web|portal)\.', '', pr.netloc.split(':')[0])
    camino = re.sub(r'/(index\.\w+)?$', '', pr.path or '')
    camino = re.sub(r'^/(en|es|de|fr|it|pt|nl|pl|home|start|web|portal|cms)(/|$)', '', camino.strip('/'))
    return h, camino


def main():
    filas, origen = descargar()
    if not filas:
        p('::warning::ETER no responde (API ni Zenodo). No se cambia univ/data/eter.json.')
        open(os.path.join(D, 'eter.log'), 'w', encoding='utf-8').write('\n'.join(log) + '\n'); sys.exit(0)
    filas = [plano(x) for x in filas]
    claves = set().union(*[set(x) for x in filas[:3000]])
    m = detectar(claves)
    p(f'ETER: {len(filas)} filas · {len(claves)} variables · origen: {origen}')
    falta = [k for k in ('id', 'anio', 'nombre', 'pais', 'estudiantes') if not m.get(k)]
    with open(os.path.join(D, 'eter_campos.txt'), 'w', encoding='utf-8') as f:
        f.write(f'Variables de ETER ({HOY}, {origen})\n\nUsadas por AURZANE:\n' + '\n'.join(f'  {k}: {v}' for k, v in m.items()) + '\n\nTodas:\n' + '\n'.join(sorted(claves)) + '\n')
    if falta:
        p('::warning::Faltan variables básicas en ETER:', falta, '(ver univ/data/eter_campos.txt)')
        open(os.path.join(D, 'eter.log'), 'w', encoding='utf-8').write('\n'.join(log) + '\n'); sys.exit(0)

    def val(x, k, f=num):
        c = m.get(k)
        if not c: return None
        if isinstance(c, list):
            vs = [num(x.get(z)) for z in c]
            if k == 'pdi_hc': return sum(v or 0 for v in vs) if vs[0] is not None and vs[1] is not None else None   # hombres + mujeres (+ sin dato de sexo)
            return sum(vs) if all(v is not None for v in vs) else None
        return f(x.get(c))

    # por institución, su año más reciente con estudiantes (cada país envía con un ritmo distinto); si ninguno, el más reciente
    por_id = {}
    for x in filas:
        i, a = txt(x.get(m['id'])), num(x.get(m['anio']))
        if not i or not a: continue
        por_id.setdefault(i, []).append((a, x))
    inst, raras, viejas = [], 0, 0
    for i, l in por_id.items():
        l.sort(key=lambda t: -t[0])
        a, x = next((t for t in l if val(t[1], 'estudiantes')), l[0])
        r = {'eter_id': i, 'anio': int(a), 'nombre_eter': txt(x.get(m['nombre'])), 'nombre_en': val(x, 'nombre_en', txt) or '',
             'pais': PAIS.get(txt(x.get(m['pais'])).lower()[:2], txt(x.get(m['pais'])).lower()[:2]), 'web': val(x, 'web', txt) or '', 'ciudad': val(x, 'ciudad', txt) or ''}
        for k in ('estudiantes', 'doctorandos', 'extranjeros', 'titulados', 'doctores', 'pdi_hc', 'pdi_fte', 'personal_hc', 'personal_fte',
                  'fundacion', 'titularidad', 'categoria', 'distancia', 'investigacion', 'hospital', 'grado_max'):
            v = val(x, k)
            if v is not None: r[k] = round(v) if k not in ('pdi_fte', 'personal_fte') else round(v, 1)
        if r.get('fundacion') and not (800 <= r['fundacion'] <= HOY.year): r.pop('fundacion')
        if m.get('titularidad') and r.get('titularidad') is None:
            t = txt(x.get(m['titularidad'])).lower()
            r_t = 2 if 'depend' in t or 'government' in t else 0 if 'public' in t else 1 if 'private' in t else None
            if r_t is not None: r['titularidad'] = r_t
        rangos = {'titularidad': 2, 'categoria': 2, 'distancia': 2, 'investigacion': 1, 'hospital': 1, 'grado_max': 3}
        if any(r.get(k) is not None and not (0 <= r[k] <= mx) for k, mx in rangos.items()):
            raras += 1; continue   # códigos fuera de rango: fila desplazada en el CSV, mejor no usarla
        if r['anio'] < HOY.year - 10: viejas += 1; continue   # datos de hace más de 10 años: ya no describen la institución
        if r.get('extranjeros') and r.get('estudiantes') and r['extranjeros'] > r['estudiantes']: r.pop('extranjeros')
        inst.append(r)
    anio_max = max(r['anio'] for r in inst)
    p(f'Descartadas: {raras} filas con códigos imposibles (CSV desplazado) y {viejas} instituciones sin datos de los últimos 10 años')
    p(f'Instituciones distintas en ETER: {len(inst)} · año más reciente: {anio_max} · con estudiantes: {sum(1 for r in inst if r.get("estudiantes"))}')

    # ------------------------------------------------ emparejar con las fichas
    pags = json.load(open(os.path.join(D, 'universidades_paginas.json'), encoding='utf-8'))
    fichas = {}
    for x in pags:
        fichas.setdefault(x[2], []).append({'clave': x[0], 'nombre': x[1], 'web': x[4] if len(x) > 4 else '', 'ciudad': x[5] if len(x) > 5 else '', 'alias': x[6] if len(x) > 6 else []})
    out, como, paises = {}, {'dominio': 0, 'nombre': 0}, {}
    descartes = {'dominio_repetido': 0, 'nombre_repetido': 0, 'conflicto': 0}
    muestras = []
    por_pais = {}
    for r in inst: por_pais.setdefault(r['pais'], []).append(r)
    for iso, ers in por_pais.items():
        fs = fichas.get(iso, [])
        if not fs: continue
        f_dom, f_nom = {}, {}
        for f in fs:
            h, cam = dominio(f['web'])
            if h: f_dom.setdefault(h, []).append((f, cam))
            for n in {norm(f['nombre'])} | {norm(a) for a in f['alias'] or []}:
                if len(n) >= 4: f_nom.setdefault(n, set()).add(f['clave'])
        e_dom, e_nom = {}, {}
        for r in ers:
            h, _ = dominio(r['web'])
            if h: e_dom.setdefault(h, []).append(r)
            for n in {norm(r['nombre_eter']), norm(r['nombre_en'])} - {''}:
                e_nom.setdefault(n, set()).add(r['eter_id'])
        por_clave = {f['clave']: f for f in fs}
        asign = {}   # eter_id -> (clave, cómo)
        for r in ers:
            h, _ = dominio(r['web'])
            if h and len(e_dom.get(h, [])) == 1:
                cands = f_dom.get(h, [])
                portada = [f for f, cam in cands if not cam]
                if len(cands) == 1 and not cands[0][1]: asign[r['eter_id']] = (cands[0][0]['clave'], 'dominio')
                elif len(portada) == 1: asign[r['eter_id']] = (portada[0]['clave'], 'dominio')
                elif cands: descartes['dominio_repetido'] += 1
            if r['eter_id'] in asign: continue
            cl = set()
            for n in {norm(r['nombre_eter']), norm(r['nombre_en'])} - {''}:
                if len(e_nom.get(n, ())) == 1: cl |= f_nom.get(n, set())
            if len(cl) == 1: asign[r['eter_id']] = (cl.pop(), 'nombre')
            elif len(cl) > 1: descartes['nombre_repetido'] += 1
        usos = {}
        for i, (c, _) in asign.items(): usos.setdefault(c, []).append(i)
        rid = {r['eter_id']: r for r in ers}
        for c, ids in usos.items():
            if len(ids) > 1: descartes['conflicto'] += len(ids); continue   # dos instituciones de ETER para una ficha: dudoso, fuera
            r, como_ = rid[ids[0]], asign[ids[0]][1]
            out[c] = {k: v for k, v in r.items() if k not in ('pais', 'web', 'nombre_en', 'ciudad') and v not in (None, '')}
            como[como_] += 1; paises[iso] = paises.get(iso, 0) + 1
            if len(muestras) < 400: muestras.append(f'{iso} · {como_} · {r["nombre_eter"]} → {por_clave[c]["nombre"]}')
    europa = sum(len(fichas.get(i, [])) for i in por_pais)
    p(f'Fichas emparejadas: {len(out)} de {europa} fichas de los {len(por_pais)} países de ETER (por dominio {como["dominio"]}, por nombre exacto {como["nombre"]}).')
    p('Descartadas por dudosas:', ', '.join(f'{k} {v}' for k, v in descartes.items()))
    p('Por país:', ', '.join(f'{k} {v}' for k, v in sorted(paises.items(), key=lambda t: -t[1])))
    anios = {}
    for v in out.values(): anios[v['anio']] = anios.get(v['anio'], 0) + 1
    p('Año de referencia de las fichas:', ', '.join(f'{a}: {n}' for a, n in sorted(anios.items(), reverse=True)))
    json.dump({'fuente': 'ETER, European Tertiary Education Register (Comisión Europea)', 'fuente_url': 'https://www.eter-project.com',
               'licencia': 'CC BY 4.0 (EHESO Microdata, antes ETER): https://national-policies.eacea.ec.europa.eu/eheso/micro-data-access',
               'condiciones': 'Data source: ETER/EHESO. Reutilización citando la fuente y avisando de los cambios (AURZANE redondea a la baja las cifras grandes). '
                              'Solo se guardan las cifras que muestra cada ficha.',
               'origen': origen, 'descarga': str(HOY), 'anio': anio_max, 'instituciones_eter': len(inst), 'universidades': out},
              open(os.path.join(D, 'eter.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    open(os.path.join(D, 'eter.log'), 'w', encoding='utf-8').write('\n'.join(log) + '\n\nMuestra de emparejamientos (ETER → ficha):\n' + '\n'.join(muestras) + '\n')


if __name__ == '__main__':
    main()
