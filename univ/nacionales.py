"""Cifras oficiales MÁS RECIENTES por país para las fichas europeas (23/12/2026, pedido de Adrian). Donde existen, prevalecen
sobre ETER (cuyo último año completo es 2020; univ/eter.py). Cada fuente es la estadística oficial del país, con su licencia:

  fr  Francia: MESRE, «Statistiques sur les effectifs d'étudiants inscrits par établissement» (SISE, inscritos a 15 de enero),
      data.enseignementsup-recherche.gouv.fr, API Opendatasoft. Licence Ouverte 2.0 (Etalab): reutilización libre citando la fuente.
  nl  Países Bajos: DUO, Open Onderwijsdata, «Ingeschrevenen wo / hbo» (personas con inscripción principal a 1 de octubre).
      CC0 1.0 (dominio público), https://duo.nl/open_onderwijsdata/veelgestelde-vragen/hergebruik.jsp
  it  Italia: MUR, Ufficio di Statistica (USTAT), portal dati-ustat.mur.gov.it (CKAN), «Iscritti per ateneo» y, si están,
      doctorandos e inscritos internacionales por ateneo. Licencia del portal: dominio público (A1 Public Domain).
  gb  Reino Unido: HESA open data, «Table 1 - HE student enrolments by HE provider» (CC BY 4.0).
  es  España: Ministerio de Ciencia, Innovación y Universidades, SIIU, «Estadística de Estudiantes Universitarios» (EDUCAbase/
      PC-Axis), matriculados por universidad. Reutilización autorizada citando la fuente (Ley 37/2007 y aviso legal del Ministerio).

La red de las sesiones de trabajo bloquea esos dominios: todo se descarga en GitHub (univ-nacionales.yml, cada mes, día 12).
Prueba del 23/12/2026 desde GitHub: Francia y Países Bajos se bajan bien. Italia (dati-ustat.mur.gov.it) y España
(ciencia.gob.es, estadisticas.universidades.gob.es) no aceptan conexiones desde GitHub (la conexión TCP no llega a abrirse) y
HESA responde 403 (protección anti-robots de Cloudflare, también con curl): por eso por defecto solo se piden fr y nl (POR_DEFECTO).
El código de it, gb y es se queda listo: si algún día responden, basta con lanzar el workflow con «it gb es».
Emparejamiento estricto con las fichas (nada de parecidos; si dos métodos discrepan o dos registros dan la misma ficha, fuera):
  1. Wikidata (Francia trae el identificador Wikidata de cada centro; la ficha lo tiene por OpenAlex), único en los dos lados.
  2. Identificador nacional (UAI, BRIN, código MUR, UKPRN, código de universidad) → institución de ETER (BAS.NATID del volcado
     oficial; univ/data/eter_natid.json, se rehace si falta o tiene más de 90 días) → ficha que ya emparejó univ/eter.py.
  3. Nombre exacto normalizado frente al nombre de ETER de la ficha (ETER recibe los nombres de las mismas oficinas nacionales).
  4. Nombre exacto normalizado frente al nombre o un alias de la ficha. Únicos en los dos lados.
Salida: univ/data/nacionales.json {fuentes: {pais: {...}}, universidades: {clave: {f, curso, est, doc, int, muj}}} (solo las
cifras que muestra cada ficha) + univ/data/nacionales.log (cobertura, columnas, descartes).
Uso: python3 univ/nacionales.py [fr nl it gb es]   (NAC_CRUDO=carpeta para las descargas; por defecto /tmp/nac-crudo)"""
import csv, datetime, gzip, html, io, json, os, re, sys, time, urllib.parse, urllib.request, zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import eter  # noqa: E402  (norm, dominio, num, bajar_zenodo, plano)

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
CRUDO = os.environ.get('NAC_CRUDO') or '/tmp/nac-crudo'
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AURZANE-datos/1.0 (+https://aurzane.com)', 'Accept': '*/*'}
HOY = datetime.date.today()
log = []


def p(*a):
    t = ' '.join(str(x) for x in a); print(t, flush=True); log.append(t)


NAV = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'


def curl(url, t):
    """Segundo intento con curl y cabeceras de navegador (algunas webs oficiales rechazan a urllib: HESA da 403)."""
    import subprocess
    r = subprocess.run(['curl', '-sSL', '--compressed', '-m', str(t), '--retry', '2', '-A', NAV, '-H', 'Accept: text/html,application/json,text/csv,*/*;q=0.8',
                        '-H', 'Accept-Language: es-ES,es;q=0.9,en;q=0.8', '-w', '\n%{http_code}', url], capture_output=True, timeout=t * 3 + 30)
    cuerpo, _, cod = r.stdout.rpartition(b'\n')
    if r.returncode or not cod.startswith(b'2'): raise RuntimeError(f'curl {r.returncode} HTTP {cod.decode(errors="replace")} {r.stderr.decode(errors="replace")[:200]}')
    return cuerpo


def diagnostico(url):
    import subprocess
    for v in ('-4', '-6'):
        try:
            r = subprocess.run(['curl', v, '-sS', '-o', '/dev/null', '-m', '40', '-A', NAV, '-w', '%{http_code} conexión %{time_connect}s ip %{remote_ip}', url], capture_output=True, timeout=60)
            p(f'    diagnóstico {v} {url}: {r.stdout.decode()} {r.stderr.decode()[:160]}')
        except Exception as ex: p(f'    diagnóstico {v} {url}: {ex}')


def pedir(url, t=180, intentos=3):
    err = None
    for k in range(intentos):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=t).read()
        except Exception as ex:
            err = ex
            if getattr(ex, 'code', None) in (401, 403, 404, 410): break
            if k < intentos - 1: time.sleep(4 + 8 * k)
    if getattr(err, 'code', None) in (404, 410): raise err
    try: return curl(url, t)
    except Exception as ex:
        p(f'  {url}: urllib {err} · {ex}'); diagnostico(url); raise err


def texto(b):
    for c in ('utf-8-sig', 'cp1252', 'latin-1'):
        try: return b.decode(c)
        except UnicodeDecodeError: pass
    return b.decode('utf-8', 'replace')


def filas_csv(t, clave_cab=None):
    """CSV con posibles líneas de cabecera de metadatos (HESA): empieza en la primera línea que contiene clave_cab."""
    ls = t.splitlines()
    if clave_cab:
        i = next((k for k, l in enumerate(ls) if clave_cab.lower() in l.lower()), 0); t = '\n'.join(ls[i:])
    dial = csv.Sniffer().sniff(t[:20000], delimiters=';,\t|')
    return list(csv.DictReader(io.StringIO(t), dialect=dial))


def n(v):
    x = eter.num(v)
    return int(round(x)) if x is not None else None


def curso_de(a):
    """2024 → «2024-25»; «2024/25», «2024/2025», «2024-2025» → «2024-25»."""
    m = re.search(r'(20\d\d|19\d\d)\s*[/-]\s*(\d{2,4})', str(a))
    if m: return f'{m.group(1)}-{m.group(2)[-2:]}'
    m = re.search(r'(20\d\d|19\d\d)', str(a))
    return f'{m.group(1)}-{str(int(m.group(1)) + 1)[-2:]}' if m else ''


def col(cab, *pat, no=None):
    c = [k for k in cab if all(re.search(x, k, re.I) for x in pat) and not (no and re.search(no, k, re.I))]
    return min(c, key=len) if c else None


# ================================================================ Francia
FR_DS = 'fr-esr-statistiques-sur-les-effectifs-d-etudiants-inscrits-par-etablissement'
FR_API = 'https://data.enseignementsup-recherche.gouv.fr/api/explore/v2.1/catalog/datasets/'


def fuente_fr():
    meta = {'nombre': 'Ministerio de Enseñanza Superior de Francia (MESRE, SISE)', 'corta': 'el Ministerio de Enseñanza Superior de Francia',
            'url': 'https://data.enseignementsup-recherche.gouv.fr/explore/dataset/' + FR_DS + '/',
            'licencia': 'Licence Ouverte 2.0 (Etalab)', 'est_txt': 'estudiantes matriculados', 'est_exp': 'Todos los niveles (grado, máster y doctorado), inscripción principal a 15 de enero.'}
    try:
        m = json.loads(pedir(FR_API + FR_DS, t=60))
        lic = ((m.get('metas') or {}).get('default') or {}).get('license')
        if lic: meta['licencia'] = lic
        p('  FR licencia según la API:', lic, '· modificado:', ((m.get('metas') or {}).get('default') or {}).get('modified'))
    except Exception as ex: p('  FR metadatos:', ex)
    filas = json.loads(pedir(FR_API + FR_DS + '/exports/json', t=600))
    p(f'  FR: {len(filas)} filas · columnas: {", ".join(sorted(filas[0])[:60]) if filas else "-"}')
    if not filas: return meta, []
    cab = list(filas[0])
    c_rent = col(cab, r'^rentree$') or col(cab, r'rentree')
    ult = {}
    for x in filas:
        i = x.get('etablissement_id_paysage') or x.get('etablissement_id_uai') or x.get('etablissement_lib')
        a = n(x.get(c_rent))
        if i and a and (i not in ult or a > ult[i][0]): ult[i] = (a, x)
    amax = max(a for a, _ in ult.values())
    regs = []
    for i, (a, x) in ult.items():
        if a < amax - 1: continue   # sin datos recientes: fusionada o cerrada
        est = n(x.get('effectif'))
        if not est: continue
        wd = x.get('etablissement_id_wikidata') or ''
        wd = wd[0] if isinstance(wd, list) and wd else wd
        uai = x.get('etablissement_id_uai') or ''
        uai = uai[0] if isinstance(uai, list) and uai else uai
        regs.append({'id': str(uai).upper(), 'nombre': x.get('etablissement_lib') or '', 'wikidata': str(wd).strip(), 'curso': curso_de(x.get('annee_universitaire') or a),
                     'est': est, 'doc': n(x.get('cursus_lmdd')), 'int': n(x.get('mobilite_internm')), 'muj': n(x.get('sexef'))})
    meta['curso'] = curso_de(amax)
    return meta, regs


# ================================================================ Países Bajos
NL_PAG = ['https://duo.nl/open_onderwijsdata/hoger-onderwijs/aantal-studenten/studenten-wo.jsp',
          'https://duo.nl/open_onderwijsdata/hoger-onderwijs/aantal-studenten/studenten-hbo.jsp']


def enlaces(url, pat):
    h = texto(pedir(url, t=60))
    return [urllib.parse.urljoin(url, html.unescape(x)) for x in re.findall(r'href="([^"]+)"', h) if re.search(pat, x, re.I)]


def fuente_nl():
    meta = {'nombre': 'DUO, Ministerio de Educación de los Países Bajos (Open Onderwijsdata)', 'corta': 'DUO, el organismo educativo del Gobierno neerlandés',
            'url': 'https://duo.nl/open_onderwijsdata/hoger-onderwijs/', 'licencia': 'CC0 1.0 (dominio público)',
            'est_txt': 'estudiantes de grado y máster', 'est_exp': 'Personas con inscripción principal a 1 de octubre (en los Países Bajos el doctorado no cuenta como estudios).'}
    tot, nom, anio = {}, {}, 0
    for pag in NL_PAG:
        try: ls = enlaces(pag, r'\.csv$')
        except Exception as ex: p('  NL', pag, ex); continue
        p('  NL', pag, '→', ' | '.join(ls))
        ls = [x for x in ls if re.search(r'ingeschrevenen', x, re.I) and not re.search(r'domein|soort|eerstejaars|herkomst', x, re.I)] or ls[:1]
        if not ls: continue
        filas = filas_csv(texto(pedir(ls[0], t=300)))
        cab = list(filas[0]) if filas else []
        p(f'  NL {ls[0]}: {len(filas)} filas · columnas: {cab}')
        c_id = col(cab, r'INSTELLINGSCODE') or col(cab, r'BRIN')
        c_nom = col(cab, r'INSTELLINGSNAAM')
        anios = sorted({int(m.group(1)) for k in cab for m in [re.match(r'^\s*(20\d\d)\b', k)] if m})
        if not (c_id and anios): p('  NL: no se reconocen las columnas'); continue
        a = anios[-1]; anio = max(anio, a)
        cs = [k for k in cab if re.match(rf'^\s*{a}\b', k)]
        for x in filas:
            i = (x.get(c_id) or '').strip().upper()
            if not i: continue
            tot[i] = tot.get(i, 0) + sum(n(x.get(k)) or 0 for k in cs)
            nom[i] = (x.get(c_nom) or '').strip()
    meta['curso'] = curso_de(anio) if anio else ''
    return meta, [{'id': i, 'nombre': nom[i], 'curso': meta['curso'], 'est': v} for i, v in tot.items() if v]


# ================================================================ Italia
IT_CKAN = 'https://dati-ustat.mur.gov.it/api/3/action/package_show?id='
IT_DIRECTO = 'https://dati-ustat.mur.gov.it/dataset/3dd9ca7f-9cc9-4a1a-915c-e569b181dbd5/resource/32d26e28-a0b5-45f3-9152-6072164f3e63/download/02_iscrittixateneo.csv'


def ckan_recurso(paquete, pat):
    r = json.loads(pedir(IT_CKAN + paquete, t=60))['result']
    rs = [x for x in r.get('resources') or [] if re.search(pat, (x.get('name') or '') + ' ' + (x.get('url') or ''), re.I) and re.search(r'csv', (x.get('format') or '') + (x.get('url') or ''), re.I)]
    return r, (rs[0] if rs else None)


def it_tabla(paquete, pat):
    pk, rs = ckan_recurso(paquete, pat)
    if not rs: p(f'  IT {paquete}: sin recurso «{pat}»; hay:', ' | '.join(x.get('name') or '' for x in pk.get('resources') or [])); return pk, [], None
    filas = filas_csv(texto(pedir(rs['url'], t=300)))
    p(f'  IT {paquete} «{rs.get("name")}» {rs["url"]}: {len(filas)} filas · columnas: {list(filas[0]) if filas else "-"}')
    return pk, filas, rs


def it_sumar(filas, c_val=None):
    """{código de ateneo: (nombre, curso, total)} del año más reciente."""
    if not filas: return {}, None
    cab = list(filas[0])
    c_a = col(cab, r'^anno') or col(cab, r'anno')
    c_cod = col(cab, r'ateneo.*cod|cod.*ateneo')
    c_nom = col(cab, r'ateneo.*nom|nom.*ateneo') or col(cab, r'ateneo', no=r'cod')
    c_v = c_val or col(cab, r'^isc') or col(cab, r'iscritt|numero|totale|^n$|count', no=r'anno|cod|nom')
    if not (c_a and c_cod and c_v): p('  IT: columnas no reconocidas', cab); return {}, None
    anios = sorted({str(x.get(c_a)).strip() for x in filas if x.get(c_a)})
    a = max(anios, key=lambda s: int(re.search(r'\d{4}', s).group(0)) if re.search(r'\d{4}', s) else 0)
    out = {}
    for x in filas:
        if str(x.get(c_a)).strip() != a: continue
        i = str(x.get(c_cod)).strip()
        if not i: continue
        nm, _, t = out.get(i, ((x.get(c_nom) or '').strip(), a, 0))
        out[i] = (nm, a, t + (n(x.get(c_v)) or 0))
    return out, a


def fuente_it():
    meta = {'nombre': 'Ministerio de Universidades e Investigación de Italia (MUR, USTAT)', 'corta': 'el Ministerio de Universidades de Italia (MUR)',
            'url': 'https://dati-ustat.mur.gov.it/', 'licencia': 'dominio público (portal de datos abiertos del MUR)',
            'est_txt': 'estudiantes de grado y máster', 'est_exp': 'Matriculados en grados, másteres y estudios de ciclo único (sin doctorado).'}
    try: pk, filas, rs = it_tabla('iscritti', r'iscritti per ateneo')
    except Exception as ex:
        p('  IT API CKAN:', ex, '· se prueba la descarga directa'); pk, rs = {}, {'url': IT_DIRECTO}
        filas = filas_csv(texto(pedir(IT_DIRECTO, t=300)))
    lic = pk.get('license_title') or pk.get('license_id')
    if lic: meta['licencia'] = lic; p('  IT licencia:', lic)
    isc, a = it_sumar(filas)
    if not isc: return meta, []
    meta['curso'] = curso_de(a)
    extra = {}
    for paq, pat, k in (('formazione-post-laurea', r'dottorat.*iscritti per ateneo|iscritti per ateneo', 'doc'), ('iscritti', r'internazional.*ateneo', 'int')):
        try:
            _, f2, _ = it_tabla(paq, pat)
            s, a2 = it_sumar(f2)
            if s and curso_de(a2) == meta['curso']: extra[k] = s
            elif s: p(f'  IT {k}: su último curso ({a2}) no es el de los inscritos ({a}); no se usa')
        except Exception as ex: p(f'  IT {k}:', ex)
    regs = []
    for i, (nm, _, t) in isc.items():
        if not t: continue
        r = {'id': i, 'nombre': nm, 'curso': meta['curso'], 'est': t}
        for k, s in extra.items():
            if s.get(i) and s[i][2]: r[k] = s[i][2]
        regs.append(r)
    return meta, regs


# ================================================================ Reino Unido
GB_URL = 'https://www.hesa.ac.uk/data-and-analysis/students/table-1.zip'


def fuente_gb():
    meta = {'nombre': 'HESA (Higher Education Statistics Agency, Jisc)', 'corta': 'HESA, la agencia oficial de estadística universitaria del Reino Unido',
            'url': 'https://www.hesa.ac.uk/data-and-analysis/students/table-1', 'licencia': 'CC BY 4.0',
            'est_txt': 'estudiantes matriculados', 'est_exp': 'Todos los niveles de educación superior (grado, máster y doctorado), a tiempo completo y parcial.'}
    b = pedir(GB_URL, t=300)
    z = zipfile.ZipFile(io.BytesIO(b))
    nombre = max((x for x in z.namelist() if x.lower().endswith('.csv')), key=lambda x: z.getinfo(x).file_size)
    t = texto(z.read(nombre))
    p('  GB', nombre, '· cabecera:', ' / '.join(t.splitlines()[:16])[:1500])
    filas = filas_csv(t, 'UKPRN')
    cab = list(filas[0]) if filas else []
    p(f'  GB: {len(filas)} filas · columnas: {cab}')
    c_id, c_nom = col(cab, r'UKPRN'), col(cab, r'provider', no=r'type|country|region|ukprn')
    c_a = col(cab, r'academic year') or col(cab, r'year')
    c_v = col(cab, r'^number$') or col(cab, r'number|count|value')
    if not (c_id and c_a and c_v): p('  GB: columnas no reconocidas'); return meta, []
    otras = [k for k in cab if k not in (c_id, c_nom, c_a, c_v) and not re.search(r'country|region|marker', k, re.I)]
    for k in otras: p(f'  GB valores de «{k}»:', sorted({x.get(k) for x in filas})[:20])
    a = max({x[c_a] for x in filas if x.get(c_a)}, key=lambda s: int(re.search(r'\d{4}', s).group(0)) if re.search(r'\d{4}', s) else 0)
    tot, doc, nom = {}, {}, {}
    def es_total(v): return bool(re.match(r'\s*(all|total)', str(v or ''), re.I))
    for x in filas:
        if x.get(c_a) != a: continue
        i = (x.get(c_id) or '').strip()
        if not i or i.lower().startswith('total'): continue
        cats = {k: x.get(k) for k in otras}
        v = n(x.get(c_v)) or 0
        nom[i] = (x.get(c_nom) or '').strip()
        if all(es_total(c) for c in cats.values()): tot[i] = max(tot.get(i, 0), v)
        niv = next((c for k, c in cats.items() if re.search(r'level', k, re.I)), '')
        if re.search(r'research', str(niv), re.I) and all(es_total(c) for k, c in cats.items() if not re.search(r'level', k, re.I)): doc[i] = doc.get(i, 0) + v
    meta['curso'] = curso_de(a)
    return meta, [{'id': i, 'nombre': nom[i], 'curso': meta['curso'], 'est': v, **({'doc': doc[i]} if doc.get(i) else {})} for i, v in tot.items() if v]


# ================================================================ España
ES_INICIO = ['https://www.ciencia.gob.es/Ministerio/Estadisticas/SIIU/Estudiantes.html',
             'https://estadisticas.universidades.gob.es/dynPx/inebase/index.htm?type=pcaxis&path=/Universitaria/Alumnado/&file=pcaxis',
             'https://estadisticas.universidades.gob.es/jaxiPx/menu.do?type=pcaxis&path=/Universitaria/Alumnado&file=pcaxis']


def px(t):
    """PC-Axis: {'vars': [(nombre, [valores])], 'datos': [números]} (la última variable cambia más rápido)."""
    def bloque(k):
        m = re.search(rf'^{k}\s*=\s*(.*?);\s*$', t, re.M | re.S)
        return m.group(1) if m else ''
    orden = re.findall(r'"([^"]*)"', bloque('STUB')) + re.findall(r'"([^"]*)"', bloque('HEADING'))
    vars_ = []
    for v in orden:
        m = re.search(rf'^VALUES\("{re.escape(v)}"\)\s*=\s*(.*?);\s*$', t, re.M | re.S)
        vars_.append((v, re.findall(r'"([^"]*)"', m.group(1)) if m else []))
    d = re.search(r'^DATA\s*=\s*(.*?);\s*$', t, re.M | re.S)
    datos = [eter.num(x.strip('"')) for x in re.split(r'[\s]+', d.group(1).strip())] if d else []
    titulo = re.findall(r'"([^"]*)"', bloque('TITLE'))
    return {'vars': vars_, 'datos': datos, 'titulo': ' '.join(titulo)}


def px_celdas(P):
    import itertools
    for k, combo in enumerate(itertools.product(*[v for _, v in P['vars']])):
        if k < len(P['datos']): yield dict(zip([a for a, _ in P['vars']], combo)), P['datos'][k]


def es_rastrear():
    """Recorre los menús de EDUCAbase (PC-Axis) del Ministerio desde su página de la estadística y apunta las tablas."""
    vistos, cola, tablas = set(), list(ES_INICIO), {}
    while cola and len(vistos) < 260:
        u = cola.pop(0)
        if u in vistos: continue
        vistos.add(u)
        try: h = texto(pedir(u, t=60, intentos=2))
        except Exception as ex: p('  ES', u, ex); continue
        for href, tit in re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', h, re.S):
            v = urllib.parse.urljoin(u, html.unescape(href)); tt = re.sub(r'<[^>]+>|\s+', ' ', html.unescape(tit)).strip()
            host = urllib.parse.urlparse(v).netloc
            if not re.search(r'estadisticas\.(universidades|ciencia|educacion|mecd)[\w.]*\.gob\.es|ciencia\.gob\.es', host): continue
            if re.search(r'\.px($|&)|file=[^&]+\.px', v, re.I) or 'Tabla.htm' in v or 'tabla.do' in v:
                tablas.setdefault(v, tt)
            elif re.search(r'Alumnado|Estudiantes|EEU|Matricul|pcaxis|inebase|menu\.do|Datos\.htm', v, re.I) and v not in vistos and not re.search(r'\.(pdf|xlsx?|zip|docx?)$', v, re.I):
                if 'ciencia.gob.es' in host and not re.search(r'Estadisticas', v, re.I): continue
                cola.append(v)
    p(f'  ES: {len(vistos)} páginas recorridas, {len(tablas)} tablas')
    for v, tt in list(tablas.items())[:400]: p('   tabla:', tt[:140], '→', v)
    return tablas


def es_descargar_px(url):
    pr = urllib.parse.urlparse(url); q = urllib.parse.parse_qs(pr.query)
    host = f'{pr.scheme}://{pr.netloc}'
    cands = [url] if url.lower().endswith('.px') else []
    if q.get('path') and q.get('file'):
        ruta = q['path'][0].rstrip('/') + '/' + q['file'][0]
        base = '/jaxiPx' if '/jaxiPx/' in pr.path else '/' + pr.path.strip('/').split('/')[0]
        cands += [f'{host}{base}/files/_px/es/px{ruta}', f'{host}/jaxiPx/files/_px/es/px{ruta}', f'{host}{base}/files/_px/es/px{ruta}?nocab=1']
    for c in cands:
        try:
            t = texto(pedir(c, t=120, intentos=2))
            if 'DATA' in t and 'VALUES' in t: return t, c
        except Exception: pass
    return None, None


def fuente_es():
    meta = {'nombre': 'Ministerio de Ciencia, Innovación y Universidades (SIIU, Estadística de Estudiantes Universitarios)', 'corta': 'el Ministerio de Universidades',
            'url': 'https://www.ciencia.gob.es/Ministerio/Estadisticas/SIIU/Estudiantes.html', 'licencia': 'reutilización autorizada citando la fuente (Ley 37/2007)',
            'est_txt': 'estudiantes de grado y máster', 'est_exp': 'Matriculados en grados y másteres oficiales.'}
    tablas = es_rastrear()
    # tablas de matriculados por universidad: una de grado y otra de máster (y doctorado si la hay), del curso más reciente
    elegidas = {}
    for v, tt in tablas.items():
        s = (tt + ' ' + urllib.parse.unquote(v)).lower()
        if not re.search(r'matricul', s) or not re.search(r'universidad', s) or re.search(r'centro|rama|ámbito|ambito|nacionalidad|edad|acceso|procedencia|evoluci', s): continue
        niv = 'grado' if re.search(r'grado', s) else 'master' if re.search(r'máster|master', s) else 'doctorado' if re.search(r'doctor', s) else None
        a = max([int(x) for x in re.findall(r'(20\d\d)', s)] or [0])
        if niv and (niv not in elegidas or a > elegidas[niv][0]): elegidas[niv] = (a, v, tt)
    p('  ES tablas elegidas:', elegidas)
    tot, doc, curso = {}, {}, ''
    for niv, (a, v, tt) in elegidas.items():
        t, de = es_descargar_px(v)
        if not t: p('  ES: no se pudo bajar el PC-Axis de', v); continue
        P = px(t)
        p(f'  ES {niv} {de}: «{P["titulo"]}» · variables:', [(k, vs[:6], len(vs)) for k, vs in P['vars']])
        k_uni = next((k for k, _ in P['vars'] if re.search(r'universidad', k, re.I)), None)
        k_cur = next((k for k, _ in P['vars'] if re.search(r'curso|periodo|año', k, re.I)), None)
        if not k_uni: continue
        cur = None
        if k_cur:
            cur = max(dict(P['vars'])[k_cur], key=lambda s: int(re.search(r'\d{4}', s).group(0)) if re.search(r'\d{4}', s) else 0)
        otras = [k for k, _ in P['vars'] if k not in (k_uni, k_cur)]
        for celda, val in px_celdas(P):
            if val is None or (k_cur and celda[k_cur] != cur): continue
            if not all(re.match(r'\s*(total|ambos|todos|todas)', celda[k], re.I) for k in otras): continue
            u = celda[k_uni].strip()
            if re.match(r'\s*(total|todas)', u, re.I): continue
            (doc if niv == 'doctorado' else tot)[u] = (doc if niv == 'doctorado' else tot).get(u, 0) + int(val)
        curso = curso or curso_de(cur or a)
    if 'master' not in elegidas and 'grado' in elegidas: meta['est_txt'] = 'estudiantes de grado'; meta['est_exp'] = 'Matriculados en grados oficiales.'
    meta['curso'] = curso
    return meta, [{'id': u, 'nombre': u, 'curso': curso, 'est': v, **({'doc': doc[u]} if doc.get(u) else {})} for u, v in tot.items() if v]


FUENTES = {'fr': fuente_fr, 'nl': fuente_nl, 'it': fuente_it, 'gb': fuente_gb, 'es': fuente_es}
POR_DEFECTO = ['fr', 'nl']   # it, gb y es no responden desde GitHub (ver arriba)


# ================================================================ puente con ETER (identificador nacional)
def natid_eter():
    f = os.path.join(D, 'eter_natid.json')
    try:
        d = json.load(open(f, encoding='utf-8'))
        if (HOY - datetime.date.fromisoformat(d['descarga'])).days <= 90 and d.get('ids'): return d['ids']
    except Exception: pass
    p('Puente ETER: se baja el volcado oficial (Zenodo) para leer los identificadores nacionales (BAS.NATID)')
    filas, origen = eter.bajar_zenodo()
    if not filas: return {}
    ids = {}
    for x in filas:
        x = eter.plano(x)
        i, nat, pa = eter.txt(x.get('BAS.ETERID')), eter.txt(x.get('BAS.NATID')), eter.txt(x.get('BAS.COUNTRY')).lower()[:2]
        if i and nat and eter.PAIS.get(pa, pa) in FUENTES: ids[i] = nat.strip().upper()
    json.dump({'fuente': 'ETER (BAS.NATID)', 'origen': origen, 'descarga': str(HOY), 'ids': ids}, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    p(f'Puente ETER: {len(ids)} identificadores nacionales')
    return ids


def natid_norm(s):
    s = re.sub(r'\s+', '', str(s or '').upper())
    return s.lstrip('0') if s.isdigit() else s


# ================================================================ emparejamiento
def emparejar(iso, regs, fichas, eter_f, natid):
    fs = fichas.get(iso, [])
    por_wd, por_nom, por_eter_nom = {}, {}, {}
    for f in fs:
        if f['wd']: por_wd.setdefault(f['wd'], set()).add(f['clave'])
        for nm in {eter.norm(f['nombre'])} | {eter.norm(a) for a in f['alias'] or []}:
            if len(nm) >= 4: por_nom.setdefault(nm, set()).add(f['clave'])
    claves_pais = {f['clave'] for f in fs}
    eid_clave = {v['eter_id']: c for c, v in eter_f.items() if c in claves_pais}
    for c, v in eter_f.items():
        if c in claves_pais and v.get('nombre_eter'): por_eter_nom.setdefault(eter.norm(v['nombre_eter']), set()).add(c)
    nat_clave = {}
    for eid, nat in natid.items():
        if eid in eid_clave: nat_clave.setdefault(natid_norm(nat), set()).add(eid_clave[eid])
    r_wd, r_nom, r_id = {}, {}, {}
    for r in regs:
        if r.get('wikidata'): r_wd.setdefault(r['wikidata'], []).append(r)
        r_nom.setdefault(eter.norm(r['nombre']), []).append(r)
        r_id.setdefault(natid_norm(r['id']), []).append(r)
    asign, como, desc = {}, {'wikidata': 0, 'id nacional (ETER)': 0, 'nombre de ETER': 0, 'nombre de la ficha': 0}, {'discrepan': 0, 'repetido': 0}
    for k, r in enumerate(regs):
        cand = {}
        w = r.get('wikidata')
        if w and len(r_wd.get(w, [])) == 1 and len(por_wd.get(w, ())) == 1: cand['wikidata'] = next(iter(por_wd[w]))
        i = natid_norm(r['id'])
        if i and len(r_id.get(i, [])) == 1 and len(nat_clave.get(i, ())) == 1: cand['id nacional (ETER)'] = next(iter(nat_clave[i]))
        nm = eter.norm(r['nombre'])
        if len(nm) >= 4 and len(r_nom.get(nm, [])) == 1:
            if len(por_eter_nom.get(nm, ())) == 1: cand['nombre de ETER'] = next(iter(por_eter_nom[nm]))
            if len(por_nom.get(nm, ())) == 1: cand['nombre de la ficha'] = next(iter(por_nom[nm]))
        if not cand: continue
        if len(set(cand.values())) > 1: desc['discrepan'] += 1; continue
        asign[k] = (next(iter(cand.values())), next(iter(cand)))
    usos = {}
    for k, (c, _) in asign.items(): usos.setdefault(c, []).append(k)
    out, muestras = {}, []
    nombres = {f['clave']: f['nombre'] for f in fs}
    for c, ks in usos.items():
        if len(ks) > 1: desc['repetido'] += len(ks); continue
        r, m = regs[ks[0]], asign[ks[0]][1]
        out[c] = {'f': iso, 'curso': r['curso'], **{x: r[x] for x in ('est', 'doc', 'int', 'muj') if r.get(x)}}
        if r.get('doc') and r.get('est') and r['doc'] > r['est']: out[c].pop('doc')
        if r.get('int') and r['int'] > r['est']: out[c].pop('int', None)
        como[m] += 1
        muestras.append(f'{iso} · {m} · {r["nombre"]} ({fmt(r["est"])}) → {nombres[c]}')
    return out, como, desc, muestras


def fmt(x): return f'{x:,}'.replace(',', '.')


def main():
    paises = [a for a in sys.argv[1:] if a in FUENTES] or POR_DEFECTO
    pags = json.load(open(os.path.join(D, 'universidades_paginas.json'), encoding='utf-8'))
    fichas = {}
    for x in pags:
        fichas.setdefault(x[2], []).append({'clave': x[0], 'nombre': x[1], 'wd': x[3] or '', 'web': x[4] if len(x) > 4 else '', 'alias': x[6] if len(x) > 6 else []})
    eter_f = (json.load(open(os.path.join(D, 'eter.json'), encoding='utf-8')) or {}).get('universidades') or {}
    previo = {}
    try: previo = json.load(open(os.path.join(D, 'nacionales.json'), encoding='utf-8'))
    except Exception: pass
    fuentes, univ = dict(previo.get('fuentes') or {}), {c: v for c, v in (previo.get('universidades') or {}).items() if v.get('f') not in paises}
    natid = natid_eter()
    muestras = []
    for iso in paises:
        p(f'\n== {iso} ==')
        try: meta, regs = FUENTES[iso]()
        except Exception as ex:
            p(f'::warning::{iso}: la fuente no responde o cambió ({ex}); se conservan los datos anteriores')
            univ.update({c: v for c, v in (previo.get('universidades') or {}).items() if v.get('f') == iso}); continue
        if not regs:
            p(f'::warning::{iso}: sin registros; se conservan los datos anteriores')
            univ.update({c: v for c, v in (previo.get('universidades') or {}).items() if v.get('f') == iso}); continue
        out, como, desc, mu = emparejar(iso, regs, fichas, eter_f, natid)
        meta.update({'registros': len(regs), 'fichas': len(out), 'descarga': str(HOY)})
        fuentes[iso] = meta; univ.update(out); muestras += mu
        p(f'{iso}: {len(regs)} instituciones en la fuente (curso {meta.get("curso")}) · {len(out)} fichas de {len(fichas.get(iso, []))} · '
          + ', '.join(f'{k} {v}' for k, v in como.items()) + ' · descartadas: ' + ', '.join(f'{k} {v}' for k, v in desc.items()))
    json.dump({'nota': 'Cifras oficiales nacionales más recientes que ETER; solo las que muestra cada ficha. Ver univ/nacionales.py.',
               'fuentes': fuentes, 'universidades': dict(sorted(univ.items()))},
              open(os.path.join(D, 'nacionales.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    open(os.path.join(D, 'nacionales.log'), 'w', encoding='utf-8').write('\n'.join(log) + '\n\nEmparejamientos (fuente → ficha):\n' + '\n'.join(muestras) + '\n')


if __name__ == '__main__':
    main()
