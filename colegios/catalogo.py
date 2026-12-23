"""Catálogo de colegios de Latinoamérica y Centroamérica con correo (07/12/2026, aprobado por Adrián).
Lee los directorios oficiales de establecimientos de cada país (portales de datos abiertos), se queda con los centros
de secundaria / bachillerato que tienen correo y arma una lista sin duplicados. Excluye el COMIL 12 (ya es cliente).
NUNCA guarda ni imprime correos en el repositorio (es público): el resultado se escribe en un archivo temporal que el
workflow sube al servidor (carpeta privada, fuera de la web) y luego se borra. En el registro solo salen cifras.
Si un portal bloquea a GitHub, se descarga desde nuestro servidor (variable SSH_EU que prepara el workflow).
Uso: python3 colegios/catalogo.py salida.json"""
import csv, io, json, os, re, shlex, ssl, subprocess, sys, time, urllib.parse, urllib.request, zipfile

UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36'}
CORREO = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}')
MAX = 300 * 1024 * 1024
NIVEL = re.compile(r'secundari|bachiller|\bmedia\b|media superior|liceo|preparatori|polimodal|diversificado|educaci[oó]n media|'
                   r'ciclo b[aá]sico|t[eé]cnico profesional|ensino m[eé]dio|colegio', re.I)
EXCLUIR = re.compile(r'comil\s*-?\s*(n[°º.o ]*)?\s*12\b|giovanni calles', re.I)
NO_ES_NOMBRE = re.compile(r'director|responsable|rector|contacto|localidad|departament|municipi|provincia|distrito|regi[oó]n|'
                          r'jurisdic|correo|mail|tel[eé]f|direcci[oó]n|domicilio|c[oó]digo|sector|zona|tipo|nivel|calle|barrio', re.I)
BUSCAR = ['establecimientos educativos', 'instituciones educativas', 'centros educativos', 'colegios', 'escuelas secundarias', 'liceos']
CKAN = {'ar': 'https://datos.gob.ar', 'mx': 'https://www.datos.gob.mx', 'cl': 'https://datos.gob.cl', 'pe': 'https://www.datosabiertos.gob.pe',
        'py': 'https://www.datos.gov.py', 'uy': 'https://catalogodatos.gub.uy', 'cr': 'https://datosabiertos.gob.go.cr', 'gt': 'https://datos.gob.gt',
        'hn': 'https://datos.gob.hn', 'pa': 'https://www.datosabiertos.gob.pa', 'do': 'https://datos.gob.do', 'bo': 'https://datos.gob.bo',
        'ec': 'https://www.datosabiertos.gob.ec'}
# conjuntos concretos que ya sabemos que son el directorio oficial del país
CONOCIDOS = {'ar': ['educacion-padron-oficial-establecimientos-educativos'], 'mx': ['catalogo_centros_trabajo_sep']}
DIRECTOS = [('pe', 'Padrón ESCALE (Minedu)', 'https://escale.minedu.gob.pe/documents/10156/0/Padron_web.zip')]
# 23/12/2026: el enlace de ESCALE da 404 desde diciembre de 2026 y el padrón actual de Perú solo se consulta por formulario
# (con límite de descargas); se deja por si vuelve a publicarse el archivo completo.
SOCRATA = {'co': 'https://www.datos.gov.co'}
# directorios oficiales de Socrata que se leen siempre, aunque la búsqueda no los devuelva
SOCRATA_FIJOS = {'co': ['cfw5-qzt5']}   # MEN_ESTABLECIMIENTOS_EDUCATIVOS_PREESCOLAR_BÁSICA_Y_MEDIA (Ministerio de Educación Nacional)
# 23/12/2026 (Adrian: listas oficiales actualizadas desde 2025): páginas oficiales que enlazan el archivo más reciente.
# (país, título, página, patrón del enlace). La fecha de la fuente sale del nombre del archivo (AAAA.MM.DD o AAAA).
PAGINAS = [('ar', 'Padrón Oficial de Establecimientos Educativos (Ministerio de Capital Humano)',
            'https://www.argentina.gob.ar/educacion/evaluacion-e-informacion-educativa/padron-oficial-de-establecimientos-educativos',
            r'padron[^"\']*\.xlsx')]
# OpenStreetMap (datos abiertos ODbL): colegios con correo público en el mapa, para los países sin directorio oficial con correo
OSM_PAISES = 'ar bo br cl co cr cu do ec sv gt hn mx ni pa py pe pr uy ve'.split()
OSM_SECUNDARIA = re.compile(r'colegio|liceo|bachiller|secundari|preparatori|unidad educativa|instituto|escola estadual|ensino m[eé]dio|'
                            r'cetis|cbtis|conalep|cecyt|normal|polit[eé]cnico|t[eé]cnico|academia|high school', re.I)
TOPE_PAIS = 15 * 60   # segundos por país, para que un portal lento no se coma todo el tiempo


def bajar(url, t=120):
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=t)
        b = r.read(MAX + 1)
        if len(b) <= MAX: return b
    except Exception as e:
        err = str(e)
        if 'CERTIFICATE_VERIFY_FAILED' in err:   # portal oficial con el certificado caducado (datos públicos, solo lectura)
            try:
                b = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=t, context=ssl._create_unverified_context()).read(MAX + 1)
                if len(b) <= MAX: return b
            except Exception as e2: err += f' | sin verificar: {e2}'
    else:
        err = 'demasiado grande'
    if os.environ.get('SSH_EU') and err != 'demasiado grande':
        rem = ' '.join(shlex.quote(a) for a in ['curl', '-sSLf', '--max-time', '600', '-A', UA['User-Agent'], url])
        try:
            r = subprocess.run(shlex.split(os.environ['SSH_EU']) + [rem], capture_output=True, timeout=660)
            if r.returncode == 0 and r.stdout and len(r.stdout) <= MAX: return r.stdout
            err += f' | servidor: {r.returncode} {r.stderr[:120]!r}'
        except Exception as e2:
            err += f' | servidor: {e2}'
    raise RuntimeError(err[:240])


def js(url, t=60): return json.loads(bajar(url, t))


def dbf(b):
    """Lector mínimo de DBF (dBase III): devuelve (columnas, filas) como texto."""
    import struct
    nfil, lcab, lreg = struct.unpack('<IHH', b[4:12])
    campos, p = [], 32
    while p < lcab - 1 and b[p] != 0x0D:
        campos.append((b[p:p + 11].split(b'\0')[0].decode('latin-1').strip(), b[p + 16])); p += 32
    cab = [c for c, _ in campos]
    cod = 'utf-8'
    try: b[lcab:lcab + min(len(b) - lcab, 2_000_000)].decode('utf-8')
    except UnicodeDecodeError: cod = 'latin-1'
    filas = []
    for i in range(nfil):
        r = b[lcab + i * lreg: lcab + (i + 1) * lreg]
        if len(r) < lreg or r[:1] == b'*': continue
        q, f = 1, {}
        for c, ln in campos:
            f[c] = r[q:q + ln].decode(cod, 'replace').strip(); q += ln
        filas.append(f)
    return cab, filas


VOCAB_CAB = re.compile(r'^(nombre|cue|cue ?anexo|mail|e-?mail|correo.*|domicilio|tel[eé]fono|jurisdicci[oó]n|sector|[aá]mbito|inicial|'
                       r'primaria|secundaria|snu|localidad|departamento|c[oó]digo.*|c\. ?p\.?|rbd|amie|nivel.*|regi[oó]n|comuna)$', re.I)


def hoja(fs):
    """Columnas y filas de una hoja. Busca la fila de títulos y, si debajo hay más filas de títulos (cabecera en dos o tres
    pisos, como el padrón de Argentina), las junta: «Común» + «Secundaria» -> «Común Secundaria»."""
    txt = lambda c: str(c if c is not None else '').strip()
    k = next((i for i, f in enumerate(fs[:40]) if sum(1 for c in f if isinstance(c, str) and c.strip()) >= 3), 0)
    if not fs: return [], []
    ult = max([r for r in (k + 1, k + 2) if r < len(fs) and sum(1 for c in fs[r] if VOCAB_CAB.match(txt(c))) >= 3], default=k)
    pisos = [list(f) for f in fs[k:ult + 1]]
    ancho = max(len(p) for p in pisos)
    cab = []
    for col in range(ancho):
        partes = []
        for n, p in enumerate(pisos):
            v = txt(p[col]) if col < len(p) else ''
            if not v and n < len(pisos) - 1:   # celda combinada: hereda el título de la izquierda
                v = next((txt(p[c]) for c in range(col - 1, -1, -1) if c < len(p) and txt(p[c])), '')
            if v and v not in partes: partes.append(v)
        cab.append(' '.join(partes) if len(pisos) > 1 else (partes[0] if partes else ''))
    return cab, [dict(zip(cab, [txt(c) for c in f])) for f in fs[k + len(pisos):]]


def tablas(b, nombre):
    """Devuelve una lista de (columnas, filas) de un CSV, XLS(X), DBF, ZIP o RAR."""
    n = (nombre or '').lower()
    if b[:2] == b'PK' and not n.endswith('.xlsx'):
        z = zipfile.ZipFile(io.BytesIO(b))
        out = []
        for m in z.namelist():
            if re.search(r'\.(csv|txt|xlsx|xls|dbf)$', m, re.I): out += tablas(z.read(m), m)
        return out
    if b[:4] == b'Rar!':   # 23/12/2026: el directorio oficial de Chile (Mineduc) viene en RAR
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, 'a.rar'); open(f, 'wb').write(b); dst = os.path.join(d, 'x'); os.mkdir(dst)
            for orden in (['7z', 'x', '-y', '-o' + dst, f], ['unar', '-q', '-f', '-o', dst, f], ['bsdtar', '-xf', f, '-C', dst]):
                try:
                    if subprocess.run(orden, capture_output=True, timeout=600).returncode == 0: break
                except Exception: pass
            out = []
            for raiz, _, ns in os.walk(dst):
                for m in ns:
                    if re.search(r'\.(csv|txt|xlsx|xls|dbf)$', m, re.I) and not re.search(r'frecuencia|diccionario|readme|l[eé]eme', m, re.I):
                        out += tablas(open(os.path.join(raiz, m), 'rb').read(), m)
            return out
    if n.endswith('.dbf'):   # 23/12/2026: el padrón de Perú (ESCALE) viene en DBF dentro del ZIP
        return [dbf(b)]
    if n.endswith('.xlsx') or b[:2] == b'PK':
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(b), read_only=True, data_only=True)
        return [hoja(list(ws.iter_rows(values_only=True))) for ws in wb.worksheets]
    if n.endswith('.xls') or b[:8] == b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1':
        import xlrd
        wb = xlrd.open_workbook(file_contents=b)
        return [hoja([ws.row_values(i) for i in range(ws.nrows)]) for ws in wb.sheets()]
    t = b.decode('utf-8-sig', 'replace')
    if t.count('\ufffd') > 50: t = b.decode('latin-1')
    sep = max([',', ';', '|', '\t'], key=lambda s: t[:5000].count(s))
    fs = list(csv.DictReader(io.StringIO(t, newline=''), delimiter=sep, restkey='_resto'))
    cab = [c for c in (list(fs[0].keys()) if fs else []) if c and c != '_resto']
    return [(cab, fs)]


def nombre_col(cab):
    """Columna con el nombre del establecimiento."""
    pref = [c for c in cab if re.search(r'nombre|establecim|escuela|instituci|colegio|centro|plantel|unidad educ|nom_', c, re.I) and not NO_ES_NOMBRE.search(c)]
    pref.sort(key=lambda c: (not re.search(r'nombre', c, re.I), len(c)))
    if pref: return pref[0]
    pref = [c for c in cab if re.search(r'nombre', c, re.I)]
    return pref[0] if pref else None


def contactos(cab, fs, pais, fuente, todo_secundaria=False, fecha=''):
    cmail = [c for c in cab if re.search(r'mail|correo', c, re.I)]
    if not cmail: return []
    cnom = nombre_col(cab)
    # columnas que dicen el nivel u oferta; si el directorio no tiene ninguna, no se puede filtrar y se toma todo
    cniv = [c for c in cab if re.search(r'nivel|oferta|modalidad|secundari|media|bachiller|tipo|servicio|ciclo|educaci', c, re.I)]
    cciu = next((c for c in cab if re.search(r'localidad|municipio|ciudad|comuna|distrito|cant[oó]n', c, re.I)), None)
    # 23/12/2026: directorios con varios años en la misma tabla (MEN de Colombia, 2011 en adelante): solo el año más reciente,
    # porque los correos de años viejos rebotan y la fecha de la fuente es la de la última actualización
    cano = next((c for c in cab if re.fullmatch(r'a[_ñn]?o|anio|agno|year|a[ñn]o_?(lectivo|escolar)?|vigencia', c.strip(), re.I)), None)
    if cano:
        anos = [int(m.group()) for m in (re.search(r'(19|20)\d\d', str(f.get(cano) or '')) for f in fs) if m]
        if anos:
            ult = str(max(anos)); fs = [f for f in fs if ult in str(f.get(cano) or '')]
            print(f'    {cano}: solo el año {ult} ({len(fs)} filas)', flush=True)
    out = []
    for f in fs:
        txt = ' '.join(f'{k} {v}' for k, v in f.items() if k in cniv and v and str(v).strip() not in ('0', '0.0', 'NO', 'No', 'no', 'N', '-'))
        if not todo_secundaria and cniv and not NIVEL.search(txt): continue
        nom = (f.get(cnom) or '').strip() if cnom else ''
        if EXCLUIR.search(nom) or EXCLUIR.search(' '.join(str(v) for v in f.values())): continue
        for c in cmail:
            for m in CORREO.findall(str(f.get(c) or '')):
                out.append({'correo': m.lower().strip('.'), 'colegio': re.sub(r'\s+', ' ', nom)[:160], 'pais': pais,
                            'ciudad': (f.get(cciu) or '').strip()[:80] if cciu else '', 'fuente': fuente[:120], 'fecha_fuente': (fecha or '')[:10]})
    return out


def leer(url, nombre, pais, fuente, todo_secundaria=False, fecha=''):
    b = bajar(url, 300)
    res = []
    for cab, fs in tablas(b, nombre or url):
        res += contactos(cab, fs, pais, fuente, todo_secundaria, fecha)
    return res


def leer_socrata(base, i, pais, titulo, fecha):
    """23/12/2026: datos.gov.co responde 410 (Gone) en /api/views/<id>/rows.csv; la descarga va por /resource/<id>.csv."""
    try: return leer(f'{base}/resource/{i}.csv?$limit=2000000', 'x.csv', pais, titulo, fecha=fecha)
    except Exception: return leer(f'{base}/api/views/{i}/rows.csv?accessType=DOWNLOAD', 'x.csv', pais, titulo, fecha=fecha)


def ultimo_de_pagina(pais, titulo, pag, patron):
    """Busca en la página oficial el archivo más reciente y lo lee. Devuelve (filas, título con la fecha)."""
    h = bajar(pag, 90).decode('utf-8', 'replace')
    enlaces = [urllib.parse.urljoin(pag, l) for l in re.findall(r'''href=["']([^"']+)["']''', h) if re.search(patron, l, re.I)]
    def fecha(u):
        n = urllib.parse.unquote(u.rsplit('/', 1)[-1])
        m = re.search(r'(20\d\d)[._-](\d\d)[._-](\d\d)', n)
        if m: return '-'.join(m.groups())
        m = re.search(r'(20\d\d)', n)
        return f'{m.group(1)}-04-30' if m else ''   # los padrones anuales corresponden a abril de cada año
    enlaces = sorted(set(enlaces), key=fecha, reverse=True)
    if not enlaces: raise RuntimeError('no se encontró el enlace al archivo en la página')
    u, f = enlaces[0], fecha(enlaces[0])
    print(f'  archivo más reciente: {u.rsplit("/", 1)[-1][:90]} (fecha {f or "desconocida"})', flush=True)
    return leer(u, u, pais, titulo, fecha=f), titulo


def recursos_ckan(base, ids=(), consultas=()):
    paquetes = []
    for i in ids:
        try: paquetes.append(js(f'{base}/api/3/action/package_show?id={i}')['result'])
        except Exception as e: print('   package_show', i, str(e)[:120], flush=True)
    for q in consultas:
        try: paquetes += js(f'{base}/api/3/action/package_search?' + urllib.parse.urlencode({'q': q, 'rows': 15}))['result']['results']
        except Exception as e: print('   búsqueda', q, str(e)[:120], flush=True); break
    vistos, res = set(), []
    for p in paquetes:
        t = p.get('title') or ''
        if not re.search(r'escuel|establecim|institucion|centro|colegi|padr[oó]n|educa|liceo|plantel|trabajo', t, re.I): continue
        if re.search(r'salud|[oó]ptica|ni[ñn]os menores|matr[ií]cula|resultado|evaluaci|presupuest|docentes', t, re.I): continue
        rs = [r for r in p.get('resources', []) if re.search(r'csv|xls|zip', (r.get('format') or '') + (r.get('url') or ''), re.I)]
        if ids and p.get('name') in ids:   # directorio oficial conocido: solo su versión más reciente
            rs = sorted(rs, key=lambda r: (r.get('last_modified') or r.get('created') or '', r.get('name') or ''))[-1:]
        for r in rs:
            u = r.get('url') or ''
            # 22/12/2026: fecha de la última actualización de la fuente (Adrian: enviar solo a listas oficiales recientes)
            f = r.get('last_modified') or r.get('metadata_modified') or p.get('metadata_modified') or r.get('created') or ''
            if u and u not in vistos: vistos.add(u); res.append((t, r.get('name') or '', u, f))
    return res


def main(salida):
    todos, resumen = [], {}
    def anotar(pais, lista, fuente):
        todos.extend(lista)
        if lista: print(f'  {pais}: {len(lista)} filas con correo en «{fuente[:70]}»', flush=True)

    for pais, base in CKAN.items():
        t0 = time.time()
        print(f'== {pais} ({base})', flush=True)
        for (titulo, nom, u, fecha) in recursos_ckan(base, CONOCIDOS.get(pais, ()), BUSCAR):
            if time.time() - t0 > TOPE_PAIS: print('  tope de tiempo del país', flush=True); break
            try: anotar(pais, leer(u, nom, pais, titulo, fecha=fecha), titulo)
            except Exception as e: print('  sin leer', titulo[:60], '|', str(e)[:140], flush=True)
    for pais, titulo, u in DIRECTOS:
        print(f'== {pais} directo: {titulo}', flush=True)
        try: anotar(pais, leer(u, u, pais, titulo, fecha=time.strftime('%Y-%m-%d')), titulo)   # padrón vivo: se actualiza siempre
        except Exception as e: print('  sin leer', str(e)[:140], flush=True)
    for pais, titulo, pag, patron in PAGINAS:
        print(f'== {pais} página oficial: {titulo[:60]}', flush=True)
        try: anotar(pais, *ultimo_de_pagina(pais, titulo, pag, patron))
        except Exception as e: print('  sin leer', str(e)[:140], flush=True)
    for pais, base in SOCRATA.items():
        print(f'== {pais} ({base})', flush=True)
        vistos = set()
        for i in SOCRATA_FIJOS.get(pais, []):
            try:
                r = js(f'{base}/api/catalog/v1?ids={i}')['results'][0]['resource']
                vistos.add(i)
                anotar(pais, leer_socrata(base, i, pais, r.get('name') or i, r.get('data_updated_at') or r.get('updatedAt') or ''), r.get('name') or i)
            except Exception as e: print('  sin leer', i, str(e)[:140], flush=True)
        for q in ['establecimientos educativos', 'instituciones educativas', 'colegios']:
            try: d = js(f'{base}/api/catalog/v1?' + urllib.parse.urlencode({'q': q, 'only': 'dataset', 'limit': 40}))
            except Exception as e: print('  ', e, flush=True); continue
            for x in d.get('results', []):
                r = x['resource']; cols = r.get('columns_name') or []
                if r['id'] in vistos or not any(re.search(r'mail|correo', c, re.I) for c in cols): continue
                if not re.search(r'educa|colegi|escuel|establecim', r.get('name') or '', re.I): continue
                vistos.add(r['id'])
                try: anotar(pais, leer_socrata(base, r['id'], pais, r.get('name') or '', r.get('data_updated_at') or r.get('updatedAt') or ''), r.get('name') or '')
                except Exception as e: print('  sin leer', r.get('name'), str(e)[:120], flush=True)

    OVERPASS = ['https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter',
                'https://overpass.kumi.systems/api/interpreter', 'https://maps.mail.ru/osm/tools/overpass/api/interpreter']
    for pais in OSM_PAISES:
        q = (f'[out:json][timeout:300];area["ISO3166-1"="{pais.upper()}"][admin_level=2]->.a;'
             'nwr(area.a)["amenity"="school"][~"^(contact:)?email$"~"@"];out tags;')
        # Overpass pide un agente que diga quién consulta (con el de navegador responde 406) y la consulta por POST.
        # El servidor principal se satura (502/504): se prueba con espejos públicos y se reintenta con espera.
        d, fallos = None, []
        for intento, srv in enumerate(OVERPASS * 2):
            try:
                req = urllib.request.Request(srv, data=urllib.parse.urlencode({'data': q}).encode(),
                                             headers={'User-Agent': 'AURZANE-colegios/1.0 (hola@aurzane.com)', 'Accept': '*/*'})
                d = json.loads(urllib.request.urlopen(req, timeout=330).read()); break
            except Exception as e:
                fallos.append(f'{srv.split("/")[2]}: {str(e)[:60]}'); time.sleep(20 if intento < len(OVERPASS) else 60)
        if d is None:
            print(f'  {pais} OpenStreetMap: sin respuesta ({" | ".join(fallos)[:300]})', flush=True); continue
        lista = []
        for el in d.get('elements', []):
            tg = el.get('tags', {}); nom = tg.get('name') or tg.get('official_name') or ''
            nivel = ' '.join(str(tg.get(k, '')) for k in ('isced:level', 'school:level', 'school', 'grades', 'school:type'))
            if not nom or EXCLUIR.search(nom): continue
            if not (OSM_SECUNDARIA.search(nom) or re.search(r'\b[23]\b|secondary|high|media|secundaria', nivel, re.I)): continue
            for m in CORREO.findall(tg.get('email', '') + ' ' + tg.get('contact:email', '')):
                lista.append({'correo': m.lower().strip('.'), 'colegio': nom[:160], 'pais': pais, 'ciudad': (tg.get('addr:city') or '')[:80], 'fuente': 'OpenStreetMap', 'fecha_fuente': ''})
        anotar(pais, lista, 'OpenStreetMap')
        time.sleep(5)

    # sin duplicados; un mismo correo que aparece en muchos centros es de una oficina (supervisión, distrito): fuera
    usos = {}
    for c in todos: usos.setdefault(c['correo'], set()).add(c['colegio'].lower())
    todos.sort(key=lambda c: c.get('fecha_fuente') or '', reverse=True)   # el mismo correo en varias fuentes: vale la más reciente
    final, vistos = [], set()
    for c in todos:
        e = c['correo']
        if e in vistos or len(usos[e]) > 3: continue
        if re.search(r'(^|\.)(gob|gov|gub)\.|minedu|mineduc|educacion\.gob|sep\.gob', e.split('@')[1]) and len(usos[e]) > 1: continue
        if not c['colegio']: continue
        vistos.add(e); c['idioma'] = 'pt' if c['pais'] == 'br' else 'es'; final.append(c)
    for c in final: resumen[c['pais']] = resumen.get(c['pais'], 0) + 1
    recientes = {}
    for c in final:
        if (c.get('fecha_fuente') or '') >= '2025-01-01': recientes[c['pais']] = recientes.get(c['pais'], 0) + 1
    print('Con fuente oficial actualizada desde 2025:', json.dumps(recientes, ensure_ascii=False))
    json.dump(final, open(salida, 'w', encoding='utf-8'), ensure_ascii=False)
    print('\nColegios con correo (sin duplicados) por país:', json.dumps(dict(sorted(resumen.items(), key=lambda x: -x[1])), ensure_ascii=False))
    print('Total:', len(final))
    json.dump({'fecha': time.strftime('%Y-%m-%d'), 'por_pais': resumen, 'total': len(final), 'recientes_por_pais': recientes},
              open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resumen.json'), 'w'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '/tmp/catalogo-colegios.json')
