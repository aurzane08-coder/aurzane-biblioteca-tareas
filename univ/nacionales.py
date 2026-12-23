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

América Latina (23/12/2026, mismo sistema; aquí no hay ETER y las cifras salen solo de la fuente nacional):
  mx  México: ANUIES, Anuario Estadístico de la Población Escolar en Educación Superior (formato 911 de la SEP), anuario.anuies.mx:
      matrícula, nuevo ingreso, egresados, titulados, lugares ofertados y solicitudes por institución (ciclo escolar más reciente).
  co  Colombia: SNIES del Ministerio de Educación Nacional, bases consolidadas (matriculados, primer curso, inscritos, admitidos,
      graduados, docentes) y registro de IES de datos.gov.co (acreditación institucional de alta calidad, CC BY-SA 4.0).
  pe  Perú: SUNEDU en datosabiertos.gob.pe (licenciamiento y, si están publicadas, matrícula y docentes por universidad).
  ec  Ecuador: SENESCYT (SNIESE) en datosabiertos.gob.ec (matrícula y titulados por IES).
  br  Brasil: INEP, Censo da Educação Superior (microdatos, CC BY 4.0): matriculados de grado, ingresantes, titulados, mujeres,
      a distancia, plazas, inscripciones, docentes en ejercicio y con doctorado. Código e-MEC de la IES.
  cl  Chile: NO se usa. Las bases del SIES (mifuturo.cl) tienen licencia CC BY-NC 2.0, no comercial (ver la nota de Chile abajo).
  Emparejamiento: código oficial de la institución (SNIES, SUNEDU, código IES del CES; en México, el identificador que
  univ/oficiales/importar.py saca del nombre oficial de la ANUIES), que gen.py deja en universidades_paginas.json; si no, nombre exacto.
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
Uso: python3 univ/nacionales.py [fr nl it gb es mx co pe ec br ar de ca]   (NAC_CRUDO=carpeta para las descargas; por defecto /tmp/nac-crudo)"""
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


# ================================================================ América Latina (23/12/2026)
# Mismo sistema que Europa: estadística oficial de cada país por institución, emparejada con las fichas por su código oficial
# (el mismo que ya usa univ/oficiales/importar.py para crear y completar las fichas) y, si no, por nombre exacto único.
def nrm_of(t):
    """Normalización de univ/oficiales/importar.py (para rehacer el código de México, que sale del nombre)."""
    import unicodedata
    t = unicodedata.normalize('NFD', (t or '').lower()); t = ''.join(c for c in t if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9 ]+', ' ', t).strip()


def limpio(t): return re.sub(r'\s+', ' ', str(t or '')).strip()


def sin_tilde(t):
    import unicodedata
    return ''.join(c for c in unicodedata.normalize('NFD', str(t or '')) if unicodedata.category(c) != 'Mn').upper()


def leer_tabla(b, nombre=''):
    """Filas (dict) de un CSV, un XLSX o un ZIP con uno de ellos. En los Excel, la cabecera es la primera fila con 4 o más textos."""
    if b[:2] == b'PK' and not re.search(r'\.xlsx$', nombre, re.I):
        z = zipfile.ZipFile(io.BytesIO(b))
        dentro = max((x for x in z.namelist() if re.search(r'\.(csv|xlsx|txt)$', x, re.I)), key=lambda x: z.getinfo(x).file_size)
        return leer_tabla(z.read(dentro), dentro)
    if b[:2] == b'PK':
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(b), read_only=True, data_only=True)
        ws = max(wb.worksheets, key=lambda w: (w.max_row or 0))
        it = ws.iter_rows(values_only=True)
        cab = None
        for k, fila in enumerate(it):
            txt = [limpio(c) for c in fila]
            if sum(1 for c in txt if c and not re.match(r'^[\d.,]+$', c)) >= 4 and any(re.search(r'COD|INSTITUC|IES', sin_tilde(c)) for c in txt):
                cab = txt; break
            if k > 40: break
        if not cab: return []
        out = []
        for fila in it:
            if not any(c not in (None, '') for c in fila): continue
            out.append({cab[i]: fila[i] for i in range(min(len(cab), len(fila))) if cab[i]})
        return out
    t = texto(b)
    if t.count('|') > t.count(';') and t.count('|') > t.count(','):
        return list(csv.DictReader(io.StringIO(t), delimiter='|'))
    return filas_csv(t)


def col_n(cab, *pat, no=None):
    """Como col(), pero sin tildes ni mayúsculas en los nombres de columna."""
    c = [k for k in cab if all(re.search(x, sin_tilde(k), re.I) for x in pat) and not (no and re.search(no, sin_tilde(k), re.I))]
    return min(c, key=len) if c else None


def muestra(tag, filas):
    if not filas: p(f'  {tag}: sin filas'); return
    p(f'  {tag}: {len(filas)} filas · columnas: {list(filas[0])}')
    for x in filas[:2]: p('    ejemplo:', json.dumps(x, ensure_ascii=False, default=str)[:700])


# ---------------------------------------------------------------- México: ANUIES (formato 911 de la SEP)
MX_URL = 'https://anuario.anuies.mx/'


def mx_cod(nom):   # el «cod» de univ/data/oficial_mx.json
    return re.sub(r'[^a-z0-9]+', '-', nrm_of(limpio(nom)))[:60]


def fuente_mx():
    meta = {'nombre': 'ANUIES, Anuario Estadístico de la Población Escolar en Educación Superior (formato 911 de la SEP)', 'corta': 'el anuario estadístico de la ANUIES (formato 911 de la SEP)',
            'url': MX_URL, 'licencia': 'información pública de la ANUIES y la SEP, reutilizable citando la fuente', 'periodo': 'ciclo escolar',
            'est_txt': 'estudiantes matriculados', 'est_exp': 'Todos los niveles (técnico superior, licenciatura y posgrado), al inicio del ciclo escolar.'}
    pag = texto(pedir(MX_URL, t=120))
    ciclos = sorted(set(re.findall(r'value="(\d{4}-\d{4})"', pag)))
    ciclo = ciclos[-1] if ciclos else '2025-2026'
    vs = re.findall(r'class="[^"]*var-check[^"]*"[^>]*value="([^"]+)"', pag)
    p('  MX ciclos:', ciclos[-3:], '· variables:', vs)
    pedidas = [v.upper() for v in vs if re.search(r'matr|nuevo ingreso|egres|titul|lugares|solicit', v, re.I)] or ['MATRÍCULA']
    def consulta(pg, tam=5000):
        d = [('action', 'consulta'), ('ciclo', ciclo)] + [('vars[]', v) for v in pedidas] + [
             ('desagSexo', '1'), ('desagDiscapacidad', '0'), ('desagEdad', '0'), ('desagHLI', '0'), ('desagProcedencia', '0'), ('niProcedencia[]', ''),
             ('includeEnts', '1'), ('entMode', 'all'), ('includeMuns', '1'), ('munMode', 'all'), ('includeSos', '1'), ('sosVals', '["PARTICULAR","PÚBLICO"]'),
             ('includeAnuies', '0'), ('includeSub', '0'), ('subMode', 'all'), ('includeInstitucion', '1'), ('includeEscuela', '1'), ('includeNivel', '1'),
             ('includeModalidad', '1'), ('includePrograma', '1'), ('includeStem', '0'), ('includeCampoAmplio', '1'), ('includeCampoEspecifico', '0'),
             ('includeCampoDetallado', '0'), ('includeCampoUnitario', '0'), ('pageSize', str(tam)), ('page', str(pg)), ('maxRows', str(tam))]
        for k in range(5):
            try:
                req = urllib.request.Request(MX_URL, data=urllib.parse.urlencode(d).encode(), headers=dict(UA, **{'Content-Type': 'application/x-www-form-urlencoded'}))
                j = json.loads(urllib.request.urlopen(req, timeout=300).read().decode('utf-8-sig'))
                if not j.get('ok'): raise RuntimeError(j.get('error') or 'respuesta sin datos')
                return j
            except Exception as ex: p('  MX reintento', k + 1, ex); time.sleep(10 * (k + 1))
        raise RuntimeError('ANUIES no responde')
    filas, pg = [], 1
    while True:
        j = consulta(pg)
        filas += j.get('rows') or []
        if not (j.get('meta') or {}).get('hasMore') or pg > 80: break
        pg += 1
    muestra(f'MX ciclo {ciclo}', filas)
    if not filas: return meta, []
    cab = list(filas[0])
    # columnas de la ANUIES (prueba del 23/12/2026): MAT_TOTAL y M_M (mujeres), NI (nuevo ingreso), E (egresados), T (titulados),
    # LO_REAL (lugares ofertados) y SNI (solicitudes de nuevo ingreso); _M y _H son mujeres y hombres
    def c_de(*ks): return next((k for k in ks if k in cab), None)
    cs = {'est': c_de('MAT_TOTAL', 'MAT'), 'nue': c_de('NI', 'NI_TOTAL'), 'egr': c_de('E', 'E_TOTAL', 'EGR_TOTAL'), 'tit': c_de('T', 'T_TOTAL', 'TIT_TOTAL'),
          'plz': c_de('LO_REAL', 'LO', 'LO_TOTAL'), 'sol': c_de('SNI', 'SNI_TOTAL')}
    c_muj = c_de('M_M', 'MAT_M')
    p('  MX columnas elegidas:', cs, '· mujeres:', c_muj)
    if not cs['est']: return meta, []
    tot = {}
    for r in filas:
        nom = limpio(r.get('NOMBRE_INSTITUCION'))
        if not nom: continue
        x = tot.setdefault(mx_cod(nom), {'id': mx_cod(nom), 'nombre': nom})
        for k, c in list(cs.items()) + [('muj', c_muj)]:
            if c: x[k] = x.get(k, 0) + (n(r.get(c)) or 0)
        if re.search(r'DOCTOR', sin_tilde(r.get('NIVEL'))): x['doc'] = x.get('doc', 0) + (n(r.get(cs['est'])) or 0)
    meta['curso'] = curso_de(ciclo)
    a = int(ciclo[:4])
    meta['notas'] = {'egr': f'Terminaron sus estudios en el ciclo anterior ({a - 1}-{str(a)[-2:]}): el formato 911 se llena al empezar cada ciclo.',
                     'tit': f'Obtuvieron su título en el ciclo anterior ({a - 1}-{str(a)[-2:]}).'}
    regs = []
    for x in tot.values():
        if not x.get('est'): continue
        x['curso'] = meta['curso']
        regs.append({k: v for k, v in x.items() if v})
    return meta, regs


# ---------------------------------------------------------------- Colombia: SNIES (Ministerio de Educación Nacional)
CO_BASES = 'https://snies.mineducacion.gov.co/portal/ESTADISTICAS/Bases-consolidadas/'
CO_TIPOS = [('est', r'matriculad', r'primer'), ('nue', r'primer curso', None), ('sol', r'inscrit', None), ('adm', r'admitid', None), ('tit', r'graduad', None), ('pdi', r'docente', None)]


def fuente_co():
    meta = {'nombre': 'SNIES, Ministerio de Educación Nacional de Colombia (bases consolidadas)', 'corta': 'el SNIES del Ministerio de Educación Nacional de Colombia',
            'url': CO_BASES, 'licencia': 'datos abiertos del Ministerio de Educación Nacional, reutilizables citando la fuente según la Ley 1712 de 2014', 'periodo': 'año',
            'est_txt': 'estudiantes matriculados', 'est_exp': 'Pregrado y posgrado, en el segundo semestre del año.'}
    h = texto(pedir(CO_BASES, t=120))
    base = re.search(r'<base[^>]+href="([^"]+)"', h, re.I)
    base = urllib.parse.urljoin(CO_BASES, base.group(1)) if base else CO_BASES
    p('  CO base de los enlaces:', base)
    an = []
    for href, tt in re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', h, re.S):
        tt = re.sub(r'<[^>]+>|\s+', ' ', html.unescape(tt)).strip()
        if re.search(r'\.xlsx?$', href, re.I) and tt: an.append((urllib.parse.urljoin(base, html.unescape(href)), tt))
    p('  CO bases:', ' | '.join(f'{t} → {u.rsplit("/", 1)[-1]}' for u, t in an))
    tot, nom, anios = {}, {}, {}
    for campo, pat, no in CO_TIPOS:
        cand = [(int(m.group(1)), u, t) for u, t in an for m in [re.search(r'(20\d\d)', t + ' ' + u)] if m and re.search(pat, sin_tilde(t), re.I) and not (no and re.search(no, t, re.I))]
        if not cand: p(f'  CO {campo}: sin base «{pat}»'); continue
        a, u, t = max(cand)
        filas = None
        nombre = u.rsplit('/', 1)[-1]
        for v in dict.fromkeys([u, 'https://snies.mineducacion.gov.co/1778/' + nombre, 'https://www.mineducacion.gov.co/sistemasdeinformacion/1735/' + nombre]):
            try: filas = leer_tabla(pedir(v, t=600, intentos=2), v); u = v; break
            except Exception as ex: p(f'  CO {campo} {v}:', ex)
        if filas is None: continue
        muestra(f'CO {campo} «{t}» {u}', filas)
        if not filas: continue
        cab = list(filas[0])
        c_pad = col_n(cab, r'IES.?PADRE') ; c_id = col_n(cab, r'CODIGO', r'INSTITUC') or col_n(cab, r'COD.*IES')
        c_nom = col_n(cab, r'INSTITUCION DE EDUCACION SUPERIOR') or col_n(cab, r'^IES$|NOMBRE.*IES|NOMBRE.*INSTITUC')
        c_a = col_n(cab, r'^A(N|Ñ)O$') ; c_s = col_n(cab, r'SEMESTRE|PERIODO')
        c_v = col_n(cab, pat.upper() if campo != 'pdi' else r'DOCENTE', no=r'COD|^ID|NOMBRE|PROGRAMA|INSTITUC|NIVEL|DEDICACION|FORMACION') \
            or col_n(cab, r'^(TOTAL|CANTIDAD|NO\.? DE)')
        c_sx = col_n(cab, r'^SEXO$|GENERO|^ID.?SEXO', no=r'ID GENERO') or col_n(cab, r'SEXO|GENERO')
        c_nf = col_n(cab, r'NIVEL DE FORMACION', no=r'^ID') or col_n(cab, r'NIVEL.*FORMACION')
        p(f'  CO {campo} columnas: padre {c_pad} · código {c_id} · nombre {c_nom} · año {c_a} · semestre {c_s} · valor {c_v} · sexo {c_sx} · nivel {c_nf}')
        if not ((c_pad or c_id) and c_v): continue
        ya = max((n(x.get(c_a)) or 0 for x in filas), default=0) if c_a else a
        filas = [x for x in filas if not c_a or n(x.get(c_a)) == ya]
        if campo in ('est', 'pdi') and c_s:   # existencias: el último semestre, para no contar dos veces a la misma persona
            us = max(n(x.get(c_s)) or 0 for x in filas)
            filas = [x for x in filas if (n(x.get(c_s)) or 0) == us]
            if campo == 'est': meta['est_exp'] = f'Pregrado y posgrado, en el {"segundo" if us == 2 else "primer"} semestre de {ya}.'
        anios[campo] = ya
        for x in filas:
            i = natid_norm(limpio(x.get(c_pad)) if c_pad and limpio(x.get(c_pad)) not in ('', '0', 'None') else limpio(x.get(c_id)))
            if not i: continue
            v = n(x.get(c_v)) or 0
            d = tot.setdefault(i, {})
            d[campo] = d.get(campo, 0) + v
            if campo == 'est' and c_sx and re.match(r'(F|MUJER|FEMENIN)', sin_tilde(x.get(c_sx))): d['muj'] = d.get('muj', 0) + v
            if campo == 'est' and c_nf and re.search(r'DOCTOR', sin_tilde(x.get(c_nf))): d['doc'] = d.get('doc', 0) + v
            if c_nom and (not c_pad or limpio(x.get(c_id)) == limpio(x.get(c_pad))): nom.setdefault(i, limpio(x.get(c_nom)))
    if 'est' not in anios: return meta, []
    meta['curso'] = str(anios['est'])
    meta['notas'] = {k: f'Dato de {v}.' for k, v in anios.items() if v != anios['est']}
    try:   # acreditación institucional de alta calidad (registro de IES del Ministerio, datos.gov.co, CC BY-SA 4.0)
        ies = json.loads(pedir('https://www.datos.gov.co/resource/n5yy-8nav.json?$limit=50000', t=120))
        acr = {natid_norm(r.get('c_digo_instituci_n')) for r in ies if (r.get('acreditada_alta_calidad') or '').upper() == 'SI'}
        p(f'  CO acreditadas en alta calidad: {len(acr)} · columnas del registro: {list(ies[0]) if ies else "-"}')
    except Exception as ex: acr = set(); p('  CO acreditación:', ex)
    regs = []
    for i, d in tot.items():
        if not d.get('est'): continue
        r = {'id': i, 'nombre': nom.get(i, ''), 'curso': meta['curso'], **{k: v for k, v in d.items() if v}}
        if i in acr: r['etq'] = ['Acreditación institucional de alta calidad (Ministerio de Educación Nacional)']
        regs.append(r)
    return meta, regs


# ---------------------------------------------------------------- Perú: SUNEDU (datosabiertos.gob.pe)
PE_API = 'https://www.datosabiertos.gob.pe/api/3/action/'


def fuente_pe():
    meta = {'nombre': 'SUNEDU, Superintendencia Nacional de Educación Superior Universitaria (datos abiertos del Perú)', 'corta': 'la SUNEDU',
            'url': 'https://www.datosabiertos.gob.pe/', 'licencia': 'datos abiertos del Gobierno del Perú (Open Data Commons, citando la fuente)', 'periodo': 'año',
            'est_txt': 'estudiantes matriculados', 'est_exp': 'Pregrado y posgrado.'}
    nombres = []
    for u in (PE_API + 'package_list', PE_API + 'package_search?rows=200&q=sunedu'):
        try:
            j = json.loads(pedir(u, t=120, intentos=2))['result']
            nombres += j if isinstance(j, list) and j and isinstance(j[0], str) else [x.get('name') for x in (j.get('results') if isinstance(j, dict) else j) or [] if isinstance(x, dict)]
        except Exception as ex: p('  PE', u, ex)
    nombres = sorted({x for x in nombres if x})
    sun = [x for x in nombres if x.startswith('sunedu')]
    p(f'  PE: {len(nombres)} conjuntos en el portal; de SUNEDU: {sun}')
    # 23/12/2026: SUNEDU solo publica licenciamiento, programas y carnés universitarios (no matrícula ni docentes por universidad);
    # si algún día publica esas estadísticas, este bucle las recoge.
    # Licenciamiento: SUNEDU publica cada corte como un conjunto nuevo («sunedu-licenciamiento-institucional-noviembre-2026»), y
    # el conjunto sin fecha se quedó en el corte del 28/8/2024. Se leen todos y gana el de FECHA_CORTE más reciente. La etiqueta
    # se escribe igual que en univ/oficiales/importar.py y gen.py la pone en la ficha (por código SUNEDU) con su fuente y su corte.
    lic, lic_corte, regs = {}, '', {}
    for pk in sun:
        if not re.search(r'licenci|matricul|docent|ingres|postul|egres|gradu|titul|estudiant', pk, re.I): continue
        try: res = json.loads(pedir(PE_API + 'package_show?id=' + urllib.parse.quote(pk), t=120, intentos=2))['result']
        except Exception as ex: p('  PE', pk, ex); continue
        res = res[0] if isinstance(res, list) else res
        p(f'  PE {pk}: licencia {res.get("license_title")} · {res.get("license_url") or ""} · modificado {res.get("metadata_modified")} · recursos:', [(x.get('name'), x.get('format'), x.get('url')) for x in res.get('resources') or []][:8])
        for rs in (res.get('resources') or [])[:3]:
            if not re.search(r'csv|xlsx|zip', (rs.get('format') or '') + (rs.get('url') or ''), re.I): continue
            try: filas = leer_tabla(pedir(rs['url'], t=600), rs['url'])
            except Exception as ex: p('  PE', rs.get('url'), ex); continue
            muestra(f'PE {pk} «{rs.get("name")}»', filas)
            if not filas: continue
            cab = list(filas[0])
            c_id = col_n(cab, r'COD.*(ENTIDAD|UNIV)') ; c_nom = col_n(cab, r'^NOMBRE$|NOMBRE.*(ENTIDAD|UNIV)')
            if 'licenci' in pk:
                # el corte de 2024 trae FECHA_CORTE y fin de licencia (AAAAMMDD); el de noviembre de 2026, FECHA_CONSULTA e inicio (AAAA-MM-DD)
                c_e = col_n(cab, r'ESTADO.*LICENCI'); c_f = col_n(cab, r'FECHA.*FIN'); c_i = col_n(cab, r'FECHA.*INICIO'); c_p = col_n(cab, r'PERIODO.*LICENCI')
                c_c = col_n(cab, r'FECHA.*CORTE') or col_n(cab, r'FECHA.*CONSULTA')
                def f8(v): return re.sub(r'\D', '', limpio(v))[:8]
                corte = max((f8(x.get(c_c)) for x in filas if c_c and re.match(r'^\d{8}$', f8(x.get(c_c)))), default='')
                p(f'  PE {pk}: estados', dict(__import__('collections').Counter(limpio(x.get(c_e)) for x in filas)))
                p(f'  PE {pk}: {len(filas)} universidades · corte {corte}')
                if not (c_id and c_e) or corte <= lic_corte: continue
                lic, lic_corte = {}, corte
                lic_lic = (res.get('license_title') or '', rs['url'], pk)
                for x in filas:
                    i, e = natid_norm(x.get(c_id)), sin_tilde(x.get(c_e))
                    if not i: continue
                    if 'OTORGADA' in e or e == 'LICENCIADA':
                        fin = f8(x.get(c_f)) if c_f else ''; per = limpio(x.get(c_p)) if c_p else ''; ini = f8(x.get(c_i)) if c_i else ''
                        lic[i] = 'Licenciada por SUNEDU' + (f' ({per} años' if per else '') + (f'{", hasta" if per else " (hasta"} {int(fin[6:8])}/{int(fin[4:6])}/{fin[:4]})' if re.match(r'^\d{8}$', fin) else (')' if per else ''))
                        if not (per or fin) and re.match(r'^\d{8}$', ini): lic[i] += f' desde el {int(ini[6:8])}/{int(ini[4:6])}/{ini[:4]}'
                    elif 'DENEGADA' in e: lic[i] = 'Licencia denegada por SUNEDU: no puede admitir nuevos estudiantes y está en proceso de cese'
                    else: lic[i] = 'Sin licencia de SUNEDU'
                    regs.setdefault(i, {'id': i, 'nombre': limpio(x.get(c_nom))})
                continue
            campo = 'est' if re.search(r'matricul|estudiant', pk, re.I) else 'pdi' if re.search(r'docent', pk, re.I) else 'nue' if re.search(r'ingres', pk, re.I) else \
                'sol' if re.search(r'postul', pk, re.I) else 'tit' if re.search(r'gradu|titul', pk, re.I) else 'egr'
            c_a = col_n(cab, r'^(ANIO|ANO|PERIODO|ANIO_.*)$'); c_v = col_n(cab, r'^(CANTIDAD|TOTAL|NUMERO|NRO|N_)') or col_n(cab, r'MATRICUL|DOCENTES|INGRESANT|POSTULANT|EGRESAD|GRADUAD')
            p(f'  PE {campo}: código {c_id} · año {c_a} · valor {c_v}')
            if not c_id: continue
            filas_a = filas
            if c_a:
                ya = max(str(x.get(c_a)) for x in filas if x.get(c_a)); filas_a = [x for x in filas if str(x.get(c_a)) == ya]; meta['curso'] = curso_de(ya)[:4]
            for x in filas_a:
                i = natid_norm(x.get(c_id))
                if not i: continue
                d = regs.setdefault(i, {'id': i, 'nombre': limpio(x.get(c_nom))})
                d[campo] = d.get(campo, 0) + ((n(x.get(c_v)) or 0) if c_v else 1)   # sin columna de cantidad: una fila por persona
            break
    if lic:
        lt, lu, lp = lic_lic
        meta.update({'lic': lic, 'lic_corte': f'{lic_corte[:4]}-{lic_corte[4:6]}-{lic_corte[6:]}', 'lic_url': 'https://www.datosabiertos.gob.pe/dataset/' + lp,
                     'lic_licencia': 'Open Data Commons Attribution (ODC-BY)' if 'odc-by' in (lt or '').lower() or 'attribution' in (lt or '').lower() else lt})
        p(f'  PE: licenciamiento de {lp}, corte {meta["lic_corte"]}, {len(lic)} universidades, licencia {lt}')
    out = []
    for i, d in regs.items():
        d['curso'] = meta.get('curso', '') or (lic_corte[:4] if lic_corte else '')
        if lic.get(i): d['etq'] = [lic[i]]
        if d.get('est') or d.get('etq'): out.append(d)
    return meta, out


# ---------------------------------------------------------------- Ecuador: SENESCYT / SNIESE y CACES
EC_API = 'https://datosabiertos.gob.ec/api/3/action/'


def fuente_ec():
    meta = {'nombre': 'SENESCYT, Sistema Nacional de Información de la Educación Superior del Ecuador (SNIESE, datos abiertos)', 'corta': 'la SENESCYT (SNIESE)',
            'url': 'https://datosabiertos.gob.ec/', 'licencia': 'datos abiertos del Gobierno del Ecuador (citando la fuente)', 'periodo': 'año',
            'est_txt': 'estudiantes matriculados', 'est_exp': 'Grado y posgrado.'}
    pks = {}
    for q in ('matricula educacion superior', 'titulados educacion superior', 'senescyt', 'docentes educacion superior', 'caces acreditacion'):
        try:
            for x in json.loads(pedir(EC_API + 'package_search?rows=40&q=' + urllib.parse.quote(q), t=120, intentos=2))['result']['results']:
                pks[x['name']] = x
        except Exception as ex: p('  EC', q, ex)
    p(f'  EC: {len(pks)} conjuntos:', [(k, v.get('title'), (v.get('organization') or {}).get('title'), v.get('license_title'), v.get('metadata_modified', '')[:10]) for k, v in pks.items()])
    regs = {}
    for k, pk in pks.items():
        t = sin_tilde(k + ' ' + (pk.get('title') or ''))
        if not re.search(r'SUPERIOR|SENESCYT|IES|UNIVERSI', t) or not re.search(r'MATRICUL|TITULAD|DOCENT|PRIMER', t): continue
        campo = 'est' if 'MATRICUL' in t else 'tit' if 'TITULAD' in t else 'pdi' if 'DOCENT' in t else 'nue'
        if campo in {c for d in regs.values() for c in d}: continue
        for rs in pk.get('resources') or []:
            if not re.search(r'csv|xlsx|zip', (rs.get('format') or '') + (rs.get('url') or ''), re.I): continue
            try: filas = leer_tabla(pedir(rs['url'], t=600), rs['url'])
            except Exception as ex: p('  EC', rs.get('url'), ex); continue
            muestra(f'EC {k} «{rs.get("name")}»', filas)
            if not filas: continue
            cab = list(filas[0])
            c_id = col_n(cab, r'COD.*IES|CODIGO.*INSTITUC|^COD_IES|^CODIGO$'); c_nom = col_n(cab, r'NOMBRE.*IES|^IES$|NOMBRE.*INSTITUC|^INSTITUCION')
            c_a = col_n(cab, r'^(ANIO|ANO|PERIODO|ANIO.*)$'); c_v = col_n(cab, r'^(TOTAL|CANTIDAD|NUMERO|NRO)')
            p(f'  EC {campo}: código {c_id} · nombre {c_nom} · año {c_a} · valor {c_v}')
            if not (c_id or c_nom): continue
            if c_a:
                ya = max(str(x.get(c_a)) for x in filas if x.get(c_a)); filas = [x for x in filas if str(x.get(c_a)) == ya]
                if campo == 'est': meta['curso'] = re.search(r'\d{4}', ya).group(0) if re.search(r'\d{4}', ya) else ''
            for x in filas:
                i = natid_norm(x.get(c_id)) if c_id else eter.norm(x.get(c_nom))
                if not i: continue
                d = regs.setdefault(i, {'id': i, 'nombre': limpio(x.get(c_nom)) if c_nom else ''})
                d[campo] = d.get(campo, 0) + ((n(x.get(c_v)) or 0) if c_v else 1)
            meta.setdefault('licencia_' + campo, pk.get('license_title'))
            break
    out = [dict(d, curso=meta.get('curso', '')) for d in regs.values() if d.get('est')]
    return meta, out


FUENTES = {'fr': fuente_fr, 'nl': fuente_nl, 'it': fuente_it, 'gb': fuente_gb, 'es': fuente_es,
           'mx': fuente_mx, 'co': fuente_co, 'pe': fuente_pe, 'ec': fuente_ec}
POR_DEFECTO = ['fr', 'nl', 'mx', 'co']   # it, gb y es no responden desde GitHub; ec, apagado; pe (licenciamiento), de y ca se añaden abajo
# Prueba del 23/12/2026 desde GitHub: México (ANUIES) y Colombia (SNIES) se bajan bien. Perú: SUNEDU solo publica en
# datosabiertos.gob.pe licenciamiento, programas y carnés universitarios, no matrícula ni docentes por universidad (sus
# estadísticas del SIBE no son datos abiertos descargables): queda listo por si los publica. Ecuador: datosabiertos.gob.ec
# responde 403 a GitHub (cortafuegos de CloudFront, también con curl) y el SNIESE solo ofrece visores interactivos: listo y apagado.

# ================================================================ Brasil (23/12/2026)
# INEP, Censo da Educação Superior, microdatos (download.inep.gov.br). Los datos abiertos del INEP se publican bajo la licencia
# Creative Commons Atribuição (CC BY 4.0) del Portal Brasileiro de Dados Abertos. Archivo de instituciones (docentes en ejercicio,
# con doctorado) y de cursos de graduación (matriculados, ingresantes, titulados, mujeres, a distancia, plazas e inscripciones),
# sumados por institución. El año del censo es el curso académico (en Brasil coincide con el año natural).
# Identificador: código e-MEC (CO_IES), el mismo con el que univ/oficiales/importar.py crea las fichas de Brasil.
BR_ZIP = 'https://download.inep.gov.br/microdados/microdados_censo_da_educacao_superior_{}.zip'


def br_ca():
    """El servidor del INEP no envía el certificado intermedio: se completa la cadena con el de GlobalSign (sin desactivar la verificación)."""
    import subprocess
    os.makedirs(CRUDO, exist_ok=True)
    ca = os.path.join(CRUDO, 'ca-inep.pem')
    if not os.path.exists(ca):
        subprocess.run(f'curl -sS http://secure.globalsign.com/cacert/rnpicpedugr46ovtlsca2025.crt -o {CRUDO}/i.der && openssl x509 -inform DER -in {CRUDO}/i.der -out {CRUDO}/i.pem && '
                       f'cat /etc/ssl/certs/ca-certificates.crt {CRUDO}/i.pem > {ca}', shell=True, check=True)
    return ca


def br_zip():
    import subprocess
    ca = br_ca()
    for a in range(HOY.year - 1, HOY.year - 4, -1):
        zp = os.path.join(CRUDO, f'inep-{a}.zip')
        if os.path.exists(zp) and zipfile.is_zipfile(zp): return zp, a
        for intento in range(3):
            r = subprocess.run(['curl', '-sSfL', '--retry', '3', '--cacert', ca, '--max-time', '1500', '-o', zp, BR_ZIP.format(a)], capture_output=True, text=True)
            if r.returncode == 0 and zipfile.is_zipfile(zp): return zp, a
            p(f'  BR {a} intento {intento + 1}: {r.stderr.strip()[:160]}')
            if '404' in r.stderr: break
            time.sleep(10)
    raise RuntimeError('INEP no responde')


def fuente_br():
    meta = {'nombre': 'INEP, Censo da Educação Superior (Ministerio de Educación de Brasil)', 'corta': 'el INEP, el instituto oficial de estadística educativa de Brasil',
            'url': 'https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/censo-da-educacao-superior', 'licencia': 'CC BY 4.0, datos abiertos del Gobierno de Brasil',
            'est_txt': 'estudiantes de grado', 'est_exp': 'Matriculados en cursos de graduação (grado), presenciales y a distancia; el posgrado no se cuenta.',
            'periodo': 'año'}
    zp, a = br_zip()
    z = zipfile.ZipFile(zp)
    csvs = [x for x in z.namelist() if x.lower().endswith('.csv')]
    p(f'  BR censo {a}: {csvs}')
    def tabla(pat):
        nm = next(x for x in csvs if re.search(pat, os.path.basename(x), re.I))
        return nm, csv.DictReader(io.TextIOWrapper(z.open(nm), encoding='latin-1'), delimiter=';')
    def q(x, *ks):
        for k in ks:
            v = (x.get(k) or '').strip()
            if re.fullmatch(r'\d+', v): return int(v)
        return 0
    nm, t = tabla(r'_IES_\d{4}\.csv$')
    regs = {}
    for k, x in enumerate(t):
        if not k: p(f'  BR {nm} columnas: {", ".join(c for c in x if c.startswith(("QT_DOC", "QT_TEC", "CO_", "NO_IES")))}')
        i = (x.get('CO_IES') or '').strip()
        if not i: continue
        regs[i] = {'id': i, 'nombre': (x.get('NO_IES') or '').strip(), 'curso': str(a), 'est': 0, 'nue': 0, 'tit': 0, 'muj': 0, 'ead': 0, 'plz': 0, 'sol': 0,
                   'pdi': q(x, 'QT_DOC_EXE', 'QT_DOC_TOTAL'), 'pdi_dr': q(x, 'QT_DOC_EX_DOUT')}
    nm, t = tabla(r'CADASTRO_CURSOS')
    for k, x in enumerate(t):
        if not k: p(f'  BR {nm} columnas: {", ".join(c for c in x if c.startswith(("QT_MAT", "QT_ING", "QT_CONC", "TP_", "CO_IES")))[:1500]}')
        r = regs.get((x.get('CO_IES') or '').strip())
        if not r or (x.get('TP_SITUACAO') or '1').strip() not in ('1', ''): continue
        m = q(x, 'QT_MAT', 'QT_MATRICULA')
        r['est'] += m; r['nue'] += q(x, 'QT_ING', 'QT_INGRESSANTE'); r['tit'] += q(x, 'QT_CONC', 'QT_CONCLUINTE'); r['muj'] += q(x, 'QT_MAT_FEM')
        r['plz'] += q(x, 'QT_VG_TOTAL', 'QT_VAGA_TOTAL'); r['sol'] += q(x, 'QT_INSCRITO_TOTAL')
        if (x.get('TP_MODALIDADE_ENSINO') or '').strip() == '2': r['ead'] += m
    meta['curso'] = str(a)
    out = [{k: v for k, v in r.items() if v} for r in regs.values() if r['est']]
    p(f'  BR: {len(regs)} instituciones, {len(out)} con matriculados; docentes en {sum(1 for r in out if r.get("pdi"))}')
    return meta, out


FUENTES['br'] = fuente_br
POR_DEFECTO += ['br']
LATAM_COD = {'br', 'pe'}   # fichas creadas con el código oficial de la misma fuente: si la ficha lo tiene, solo se empareja por él

# ================================================================ Chile: FUERA (decisión de Adrian, 23/12/2026)
# Las cifras por institución del SIES (Subsecretaría de Educación Superior, Mineduc: matrícula, titulados y personal académico de
# mifuturo.cl) se publican en datos.gob.cl con licencia Creative Commons BY-NC 2.0, que NO permite el uso comercial. Como las webs
# de AURZANE llevan anuncios, Adrian decidió no usarlas: aquí no hay fuente de Chile, «cl» no está en FUENTES ni en POR_DEFECTO y
# nacionales.json no guarda ningún dato de Chile. No volver a añadirla salvo que el Mineduc cambie la licencia a una que permita uso
# comercial (CC BY, CC0, dominio público). El código anterior (fuente_cl) queda solo en el historial de git.
# En su lugar, las fichas de las universidades chilenas del Sistema de Acceso llevan cifras de admisión del DEMRE (CC BY en
# datos.gob.cl): vacantes, postulaciones en primera preferencia y matriculados nuevos; ver univ/chile_cifras.py (chile_cifras.json).

# ================================================================ Argentina (23/12/2026)
# Subsecretaría de Políticas Universitarias (Ministerio de Capital Humano), Departamento de Información Universitaria: Anuario de
# Estadísticas Universitarias (el más reciente, también su «adelanto»), en argentina.gob.ar, cuyos contenidos se publican con licencia
# Creative Commons Atribución 4.0. Cuadros por institución: estudiantes, nuevos inscriptos y egresados de pregrado y grado por género
# (2.1.5a estatal, 2.2.5a privada), por modalidad (a distancia) y estudiantes de posgrado por tipo de título (doctorado).
# El anuario nombra cada institución en corto («Buenos Aires», «Artes», «Abierta Interamericana»): se empareja solo si ese nombre
# corto, con el prefijo propio del tipo de institución del cuadro («Universidad Nacional de», «Universidad», «Instituto
# Universitario»...), da una única ficha; si no, se descarta (lista en el registro, para revisarla a mano).
AR_PAG = 'https://www.argentina.gob.ar/educacion/universidades/informacion/publicaciones/anuarios'
AR_PREF = {   # por tipo de institución del cuadro, en orden: el primero que da una única ficha gana; si uno da varias, se descarta
    'nac': [r'universidad nacional', r'universidad', r'instituto universitario nacional', r'instituto universitario', r''],
    'prov': [r'universidad provincial', r'universidad', r'instituto universitario provincial', r'instituto universitario', r''],
    'inst': [r'instituto universitario nacional', r'instituto universitario', r'universidad', r''],
    'priv': [r'universidad', r'pontificia universidad', r'instituto universitario', r'instituto', r'escuela universitaria', r'facultad', r''],
}


# Abreviaturas del anuario con su forma completa (la misma institución, según el listado oficial de la SPU): se desarrollan antes
# de buscar la ficha y siguen pasando por la regla de una única ficha.
AR_ABREV = {'gral sarmiento': 'general sarmiento', 'san martin': 'general san martin', 'patagonia s j bosco': 'patagonia san juan bosco',
            'centro pba': 'centro provincia buenos aires', 'noroeste pba': 'noroeste provincia buenos aires', 'scalabrini ortiz': 'raul scalabrini ortiz',
            'tierra fuego': 'tierra fuego antartida islas atlantico sur', 'defensa': 'defensa nacional', 'pedagogica': 'pedagogica nacional',
            'gendarmeria': 'gendarmeria nacional', 'river': 'river plate', 'itba': 'instituto tecnologico buenos aires'}


def ar_resto(nombre, pref):
    """«Universidad Nacional de La Plata» con «universidad nacional» → «plata» (eter.norm quita de, del, la...)."""
    t = eter.norm(re.sub(r'["“”«»]', ' ', nombre))
    m = re.match(pref + r'\b\s*(.*)$', t)
    return re.sub(r'^(las|los)\s+', '', m.group(1).strip()) if m else None


def ar_corto(t):
    c = re.sub(r'^(las|los)\s+', '', eter.norm(re.sub(r'\(\d+\)|\*', ' ', str(t or ''))))
    return AR_ABREV.get(c, c)


def ar_tipo(etq, tipo):
    t = sin_tilde(etq)
    if 'PROVINCIAL' in t: return 'prov'
    if 'INSTITUTO' in t: return 'inst' if tipo == 'nac' else 'priv'
    if 'NACIONAL' in t or 'ESTATAL' in t: return 'nac'
    if 'PRIVAD' in t or 'EXTRANJER' in t or 'INTERNACIONAL' in t: return 'priv'
    return tipo


def ar_hoja(wb, pat_tit, no=None):
    for ws in wb.worksheets:
        filas = list(ws.iter_rows(max_row=6, values_only=True))
        tit = ' '.join(str(x) for f in filas for x in f if x)
        if re.search(pat_tit, sin_tilde(tit), re.I) and not (no and re.search(no, sin_tilde(tit), re.I)): return ws, tit
    return None, ''


def ar_filas(ws, tipo0):
    """(tipo de institución, nombre corto, [valores]) de un cuadro «según institución»; la columna del nombre es la de «Institución»."""
    filas = [list(f) for f in ws.iter_rows(values_only=True)]
    h = next((k for k, f in enumerate(filas[:12]) if any(re.match(r'^\s*Instituci', str(x or '')) for x in f)), None)
    if h is None: return [], []
    ci = next(k for k, x in enumerate(filas[h]) if re.match(r'^\s*Instituci', str(x or '')))
    cab = [' '.join(str(filas[j][k] or '') for j in range(h, min(h + 3, len(filas))) if k < len(filas[j])).strip() for k in range(len(filas[h]))]
    # cabecera de dos filas: grupo («Estudiantes», «Nuevos Inscriptos»...) arriba y subcolumna («Total», «Mujeres»...) debajo
    grupo, gs = '', []
    for k in range(len(filas[h])):
        if filas[h][k] not in (None, '') and k != ci: grupo = str(filas[h][k]).strip()
        sub = str(filas[h + 1][k] or '').strip() if h + 1 < len(filas) and k < len(filas[h + 1]) else ''
        gs.append((sin_tilde(grupo), sin_tilde(sub)))
    out, tipo = [], tipo0
    for f in filas[h + 1:]:
        et = str(f[ci] or '').strip() if ci < len(f) else ''
        if not et or re.match(r'^(FUENTE|NOTA|\(\d|\*)', sin_tilde(et)): continue
        if re.match(r'^TOTAL', sin_tilde(et)): tipo = ar_tipo(et, tipo); continue
        if not any(isinstance(x, (int, float)) for x in f): continue
        out.append((tipo, et, f))
    return out, gs


def ar_valor(f, gs, grupo, sub):
    k = next((k for k, (g, s) in enumerate(gs) if re.search(grupo, g) and re.search(sub, s)), None)
    v = f[k] if k is not None and k < len(f) else None
    return int(v) if isinstance(v, (int, float)) and v >= 0 else 0


def ar_emparejar(regs, fichas_ar):
    """Nombre corto del anuario → nombre exacto de la ficha (el que luego empareja emparejar() por «nombre de la ficha»)."""
    usados, malos = {}, []
    for r in regs:
        elegido = None
        for pref in AR_PREF.get(r['tipo'], AR_PREF['priv']):
            cs = {f for f in fichas_ar if ar_resto(f, pref) == r['corto']}
            if len(cs) == 1: elegido = next(iter(cs)); break
            if len(cs) > 1: break
        if elegido: usados.setdefault(elegido, []).append(r)
        else: malos.append(f'{r["tipo"]} «{r["corto_txt"]}»')
    for nom, rs in usados.items():
        if len(rs) == 1: rs[0]['nombre'] = nom
        else: malos += [f'{x["tipo"]} «{x["corto_txt"]}» (varias filas → {nom})' for x in rs]
    p(f'  AR sin ficha segura ({len(malos)}): ' + ' · '.join(malos))
    return [r for r in regs if r.get('nombre')]


def fuente_ar():
    import openpyxl
    meta = {'nombre': 'Subsecretaría de Políticas Universitarias de Argentina, Anuario de Estadísticas Universitarias', 'corta': 'el Anuario de Estadísticas Universitarias del Gobierno argentino',
            'url': AR_PAG, 'licencia': 'CC BY 4.0, contenidos de argentina.gob.ar', 'periodo': 'año',
            'est_txt': 'estudiantes de pregrado y grado', 'est_exp': 'Carreras de pregrado y grado (sin posgrado).'}
    h = texto(pedir(AR_PAG, t=120))
    zs = []
    for href, tt in re.findall(r'<a[^>]+href="([^"]+\.zip)"[^>]*>(.*?)</a>', h, re.S | re.I):
        tt = re.sub(r'<[^>]+>|\s+', ' ', html.unescape(tt)).strip()
        m = re.search(r'(20\d\d)', tt)
        if m and 'csv' not in href.lower(): zs.append((int(m.group(1)), urllib.parse.urljoin(AR_PAG, html.unescape(href)), tt))
    if not zs: raise RuntimeError('sin anuarios en ' + AR_PAG)
    a, u, tt = max(zs)
    p(f'  AR anuario elegido: «{tt}» {u}')
    if re.search(r'adelanto', tt, re.I): meta['nombre'] += f' {a} (adelanto)'
    else: meta['nombre'] += f' {a}'
    z = zipfile.ZipFile(io.BytesIO(pedir(u, t=900)))
    def libro(pat):
        n_ = next((x for x in z.namelist() if re.search(pat, os.path.basename(x), re.I) and x.lower().endswith(('.xlsx', '.xlsm'))), None)
        return openpyxl.load_workbook(io.BytesIO(z.read(n_)), read_only=True, data_only=True) if n_ else None
    regs = {}
    for pat, tipo in ((r'^\W*Z?\s*2\.1\b.*Pregrado', 'nac'), (r'^\W*Z?\s*2\.2\b.*Pregrado', 'priv')):
        wb = libro(pat)
        if not wb: p('  AR: falta el libro', pat); continue
        ws, tit = ar_hoja(wb, r'ESTUDIANTES, NUEVOS INSCRIPTOS, REINSCRIPTOS Y EGRESADOS .*GENERO.*SEGUN INSTITUCION', r'PORCENTAJE')
        if not ws: p('  AR: sin cuadro por género en', pat); continue
        filas, gs = ar_filas(ws, tipo)
        p(f'  AR {ws.title}: «{tit[:160]}» · {len(filas)} instituciones · columnas {gs[:14]}')
        for t_, et, f in filas:
            k = (t_, ar_corto(et))
            regs[k] = {'id': f'{t_}:{ar_corto(et)}', 'tipo': t_, 'corto': ar_corto(et), 'corto_txt': et, 'curso': str(a),
                       'est': ar_valor(f, gs, r'^ESTUDIANTES', r'^TOTAL'), 'muj': ar_valor(f, gs, r'^ESTUDIANTES', r'^MUJER'),
                       'nue': ar_valor(f, gs, r'^NUEVOS', r'^TOTAL'), 'egr': ar_valor(f, gs, r'^EGRESADOS', r'^TOTAL')}
        ws, tit = ar_hoja(wb, r'PREGRADO Y GRADO POR MODALIDAD DE ESTUDIO')
        if ws:
            filas, gs = ar_filas(ws, tipo)
            for t_, et, f in filas:
                r = regs.get((t_, ar_corto(et)))
                if r: r['ead'] = ar_valor(f, gs, r'^ESTUDIANTES', r'DISTANCIA')
    for pat, tipo in ((r'^\W*Z?\s*3\.1\b.*Posgrado', 'nac'), (r'^\W*Z?\s*3\.2\b.*Posgrado', 'priv')):
        wb = libro(pat)
        ws, tit = ar_hoja(wb, r'ESTUDIANTES DE TITULOS DE POSGRADOS? POR TIPO DE TITULO') if wb else (None, '')
        if not ws: p('  AR: sin cuadro de posgrado en', pat); continue
        filas = [list(f) for f in ws.iter_rows(values_only=True)]
        hh = next((k for k, f in enumerate(filas[:12]) if any(sin_tilde(x).strip() == 'DOCTORADO' for x in f if x)), None)
        if hh is None: continue
        cd = next(k for k, x in enumerate(filas[hh]) if x and sin_tilde(x).strip() == 'DOCTORADO')
        ci = next((k for f in filas[:hh + 1] for k, x in enumerate(f) if re.match(r'^\s*Instituci', str(x or ''))), 1)
        t_, n_doc = tipo, 0
        for f in filas[hh + 1:]:
            et = str(f[ci] or '').strip() if ci < len(f) else ''
            if not et or re.match(r'^(FUENTE|NOTA|\(\d|\*)', sin_tilde(et)): continue
            if re.match(r'^TOTAL', sin_tilde(et)): t_ = ar_tipo(et, t_); continue
            r = regs.get((t_, ar_corto(et)))
            v = f[cd] if cd < len(f) else None
            if r and isinstance(v, (int, float)) and v > 0: r['doc'] = int(v); n_doc += 1
        p(f'  AR {ws.title}: doctorado en {n_doc} instituciones')
    meta['curso'] = str(a)
    meta['notas'] = {'egr': f'Terminaron sus estudios de pregrado o grado en {a}.'}
    fichas_ar = [x[1] for x in json.load(open(os.path.join(D, 'universidades_paginas.json'), encoding='utf-8')) if x[2] == 'ar']
    out = ar_emparejar([r for r in regs.values() if r['est']], fichas_ar)
    return meta, [{k: v for k, v in r.items() if v and k not in ('tipo', 'corto', 'corto_txt')} for r in out]


FUENTES['ar'] = fuente_ar
POR_DEFECTO += ['ar']


# ================================================================ Alemania (23/12/2026)
# Statistisches Bundesamt (Destatis), «Statistischer Bericht - Statistik der Studierenden» (EVAS 21311, resultados definitivos del
# semestre de invierno), tabla 21311-12 «Studierende und Studienanfänger/-innen nach Hochschularten, Ländern und Hochschulen».
# Condiciones de Destatis (https://www.destatis.de/DE/Service/Impressum/copyright-allgemein.html): reutilización permitida
# también con fines comerciales, sin permiso expreso, citando la fuente («Statistisches Bundesamt (Destatis)»); el propio
# informe dice «Vervielfältigung und Verbreitung, auch auszugsweise, mit Quellenangabe gestattet».
# Cifras por centro: estudiantes, estudiantes de primer semestre universitario (1. Hochschulsemester), extranjeros y mujeres.
# Las filas «X in Ort» son sedes de una misma Hochschule y no se cuentan aparte.
# Emparejamiento: el informe abrevia los nombres («U Freiburg i.Br.», «TU Dresden», «H Aalen»). Se desarrollan las abreviaturas
# oficiales de Destatis y se compara el nombre exacto con el de la ficha y con el de ETER; en la ficha también vale su nombre sin
# el epónimo («Albert-Ludwigs-Universität Freiburg» → «Universität Freiburg»), solo si así queda único en los dos lados.
DE_PAG = 'https://www.destatis.de/DE/Themen/Gesellschaft-Umwelt/Bildung-Forschung-Kultur/Hochschulen/Publikationen/_publikationen-innen-hochschulen-studierende-endg.html'
DE_XLSX = 'https://www.destatis.de/DE/Themen/Gesellschaft-Umwelt/Bildung-Forschung-Kultur/Hochschulen/Publikationen/Downloads-Hochschulen/statistischer-bericht-studierende-hochschulen-endg-2110410267005.xlsx?__blob=publicationFile&v=3'
DE_ABREV = {'U': 'Universität', 'TU': 'Technische Universität', 'TH': 'Technische Hochschule', 'PH': 'Pädagogische Hochschule', 'H': 'Hochschule',
            'FH': 'Fachhochschule', 'HAW': 'Hochschule für Angewandte Wissenschaften', 'HfM': 'Hochschule für Musik', 'HfMT': 'Hochschule für Musik und Theater',
            'HMT': 'Hochschule für Musik und Theater', 'HfBK': 'Hochschule für Bildende Künste', 'KH': 'Kunsthochschule', 'HU': 'Humboldt-Universität zu',
            'FU': 'Freie Universität', 'Kath.': 'Katholische', 'Ev.': 'Evangelische', 'Theol.': 'Theologische', 'Phil.-Theol.': 'Philosophisch-Theologische',
            'Priv.': 'Private', 'Kirchl.': 'Kirchliche', 'f.': 'für', 'd.': 'der', 'u.': 'und', 'Hochsch.': 'Hochschule', 'Akad.': 'Akademie',
            'Wiss.': 'Wissenschaften', 'angew.': 'angewandte', 'Techn.': 'Technische', 'Med.': 'Medizinische', 'Verw.': 'Verwaltung', 'Kunsth.': 'Kunsthochschule'}
DE_LUGAR = [(r'\bi\.\s?Br\.', 'im Breisgau'), (r'\ba\.\s?M\.', 'am Main'), (r'\ba\.\s?d\.\s?O\.', '(Oder)'), (r'\bi\.\s?d\.\s?OPf\.', 'in der Oberpfalz'), (r'\ba\.\s?Rh\.', 'am Rhein')]
DE_LAND = {'Baden-Württemberg', 'Bayern', 'Berlin', 'Brandenburg', 'Bremen', 'Hamburg', 'Hessen', 'Mecklenburg-Vorpommern', 'Niedersachsen',
           'Nordrhein-Westfalen', 'Rheinland-Pfalz', 'Saarland', 'Sachsen', 'Sachsen-Anhalt', 'Schleswig-Holstein', 'Thüringen', 'Insgesamt', 'Deutschland'}


def de_variantes(nom):
    """«U Freiburg i.Br. (Priv. U)» → ['Universität Freiburg im Breisgau', 'Universität Freiburg']: nombre desarrollado, con y sin
    la coletilla de lugar."""
    t = re.sub(r'\s*\((?:Priv|Kirchl|Staatl)[^)]*\)\s*$', '', nom).strip()
    con, sin = t, t
    for pat, rep in DE_LUGAR:
        con = re.sub(pat, rep, con); sin = re.sub(pat, '', sin)
    def exp(x): return re.sub(r'\s+', ' ', ' '.join(DE_ABREV.get(w, w) for w in x.split())).strip()
    return list(dict.fromkeys([exp(con), exp(sin)]))


def de_alias(nom):
    """Nombre de la ficha (o de ETER) sin el epónimo: «Albert-Ludwigs-Universität Freiburg» → «Universität Freiburg»;
    «Eberhard Karls Universität Tübingen» → «Universität Tübingen»; «Universität zu Köln» → «Universität Köln»."""
    out = []
    m = re.match(r'^.*?\b[A-ZÄÖÜ][\w.]*-Universität\s+(.+)$', nom or '')
    if m: out.append('Universität ' + m.group(1))
    m = re.match(r'^(?:Eberhard Karls|Bergische|Westfälische Wilhelms-)\s*Universität\s+(.+)$', nom or '')
    if m: out.append('Universität ' + m.group(1))
    out += [re.sub(r'\bUniversität zu\b', 'Universität', x) for x in [nom or ''] + out if ' zu ' in x]
    return [x for x in out if x != nom]


def de_xlsx():
    try:
        h = texto(pedir(DE_PAG, t=60, intentos=2))
        ls = sorted({urllib.parse.urljoin(DE_PAG, html.unescape(x)) for x in re.findall(r'href="([^"]*statistischer-bericht-studierende-hochschulen-endg-\d+\.xlsx[^"]*)"', h)},
                    key=lambda u: int(re.search(r'endg-(\d+)', u).group(1)))
        p('  DE informes:', ls)
        if ls: return ls[-1]
    except Exception as ex: p('  DE página de publicaciones:', ex)
    return DE_XLSX


def fuente_de():
    import openpyxl
    url = de_xlsx()
    meta = {'nombre': 'Statistisches Bundesamt (Destatis), Statistik der Studierenden', 'corta': 'la Oficina Federal de Estadística de Alemania (Destatis)',
            'url': DE_PAG, 'licencia': 'reutilización libre, también comercial, citando la fuente (Statistisches Bundesamt, Destatis)',
            'est_txt': 'estudiantes matriculados', 'est_exp': 'Todos los niveles, también el doctorado si el doctorando se matricula.',
            'int_txt': 'estudiantes con nacionalidad extranjera', 'int_exp': 'tienen nacionalidad extranjera (también quienes hicieron el bachillerato en Alemania)',
            'notas': {'nue': 'Empezaron sus estudios universitarios aquí, en su primer semestre, en el semestre de invierno.'}}
    wb = openpyxl.load_workbook(io.BytesIO(pedir(url, t=300)), read_only=True, data_only=True)
    ws = next((w for w in wb.worksheets if w.title.strip() == '21311-12'), None)
    if ws is None: p('  DE: no está la tabla 21311-12; hojas:', [w.title for w in wb.worksheets]); return meta, []
    filas = [list(r) for r in ws.iter_rows(values_only=True)]
    tit = next((str(c) for r in filas[:5] for c in r if c and '21311-12' in str(c)), '')
    m = re.search(r'Wintersemester\s+(20\d\d)\s*/\s*(\d{2,4})', tit)
    meta['curso'] = f'{m.group(1)}-{m.group(2)[-2:]}' if m else ''
    meta['periodo'] = 'semestre de invierno'
    p(f'  DE {url}: {len(filas)} filas · {tit}')
    regs, nombres = [], []
    for r in filas:
        # columna A: Hochschulart y Land; B: Hochschule; C: sus sedes («U Heidelberg in Mannheim»), ya sumadas en la fila de B
        k = next((i for i, c in enumerate(r[:3]) if isinstance(c, str) and c.strip()), None)
        if k != 1: continue
        nom = re.sub(r'\s+', ' ', r[k]).strip()
        v = [n(x) if not (isinstance(x, str) and x.strip() in ('-', '–')) else 0 for x in r[3:30]]
        if len(v) < 19 or v[0] is None or nom in DE_LAND: continue
        nombres.append((nom, v))
    base = {re.sub(r'\s*\([^)]*\)\s*$', '', x): x for x, _ in nombres}
    suma = {}
    for nom, v in nombres:   # sede en otro Land («TU München in Heilbronn», en Baden-Württemberg): se suma a su Hochschule
        mm = re.match(r'^(.+?) in [A-ZÄÖÜ][^()]*', nom)
        dueño = base.get(mm.group(1)) if mm else None
        clave = dueño if dueño and dueño != nom else nom
        if clave != nom: p(f'  DE: sede en otro Land «{nom}» → «{clave}»')
        s0 = suma.setdefault(clave, [0] * len(v))
        for j, x in enumerate(v): s0[j] += x or 0
    for nom, v in suma.items():
        if not v[0]: continue
        regs.append({'id': '', 'nombre': nom, 'variantes': de_variantes(nom), 'curso': meta['curso'], 'est': v[0], 'nue': v[1], 'int': v[6], 'muj': v[18]})
    p(f'  DE: {len(regs)} Hochschulen · ejemplos:', [(x['nombre'], x['variantes'], x['est']) for x in regs[:6]])
    return meta, regs


FUENTES['de'] = fuente_de
ALIAS_FICHA = {'de': de_alias}

# ================================================================ Canadá (23/12/2026)
# Statistics Canada, tabla 37-10-0232-01 «Postsecondary enrolments, by institution» (Postsecondary Student Information System,
# PSIS), CSV completo de la tabla. Licencia: Statistics Canada Open Licence (https://www.statcan.gc.ca/en/reference/licence),
# que permite el uso comercial citando la fuente. Cifras: matriculados (todos los programas), estudiantes internacionales,
# mujeres y doctorado (CINE 8). Emparejamiento: nombre exacto de la institución («McGill University»), único en los dos lados.
CA_ZIP = 'https://www150.statcan.gc.ca/n1/tbl/csv/37100232-eng.zip'


def fuente_ca():
    meta = {'nombre': 'Statistics Canada, tabla 37-10-0232-01 (Postsecondary Student Information System)', 'corta': 'Statistics Canada',
            'url': 'https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710023201', 'licencia': 'Statistics Canada Open Licence',
            'est_txt': 'estudiantes matriculados', 'est_exp': 'Todos los programas y niveles, a tiempo completo o parcial.'}
    os.makedirs(CRUDO, exist_ok=True)
    zf = os.path.join(CRUDO, 'ca-37100232.zip')
    import subprocess
    r = subprocess.run(['curl', '-sSL', '-m', '900', '--retry', '2', '-A', NAV, '-o', zf, '-w', '%{http_code}', CA_ZIP], capture_output=True, timeout=1000)
    if not r.stdout.startswith(b'2'): raise RuntimeError(f'StatCan HTTP {r.stdout.decode()} {r.stderr.decode()[:200]}')
    z = zipfile.ZipFile(zf)
    datos, ult, vals = {}, '', {}
    with z.open('37100232.csv') as fh:
        rd = csv.reader(io.TextIOWrapper(fh, encoding='utf-8-sig'))
        cab = next(rd); ix = {c: i for i, c in enumerate(cab)}
        c_isced = next(c for c in cab if c.startswith('International Standard Classification'))
        c_tipo, c_reg = ix.get('Institution type'), ix.get('Registration status')
        c_cip = next((ix[c] for c in cab if c.startswith('Classification of Instructional Programs')), None)
        c_st, c_g = ix.get('Status of student in Canada'), ix.get('Gender')
        for row in rd:
            if row[ix['DGUID']] or ', ' not in row[ix['GEO']]: continue   # solo instituciones (sin DGUID); Canadá y provincias lo tienen
            if any(c is not None and not row[c].startswith('Total') for c in (c_tipo, c_reg, c_cip)): continue
            isc, st, g = row[ix[c_isced]], row[c_st], row[c_g]
            for c, x in ((c_isced, isc), ('st', st), ('g', g)): vals.setdefault(c, set()).add(x)
            tot_isc, tot_st, tot_g = isc.startswith('Total'), st.startswith('Total'), g.startswith('Total')
            campo = ('est' if tot_isc and tot_st and tot_g else 'int' if tot_isc and st.startswith('International') and tot_g else
                     'muj' if tot_isc and tot_st and g == 'Woman' else 'doc' if re.match(r'Doctoral', isc) and tot_st and tot_g else None)
            if not campo: continue
            a = row[ix['REF_DATE']]; v = n(row[ix['VALUE']])
            if v is None: continue
            datos.setdefault(a, {}).setdefault(row[ix['GEO']], {})[campo] = v
    p('  CA valores:', {k: sorted(v)[:20] for k, v in vals.items()})
    if not datos: return meta, []
    ult = max(datos); meta['curso'] = curso_de(ult)
    p(f'  CA: cursos {sorted(datos)[-4:]} · último {ult}: {len(datos[ult])} instituciones')
    regs = []
    for geo, d in datos[ult].items():
        if not d.get('est'): continue
        nom, prov = geo.rsplit(', ', 1)
        regs.append({'id': '', 'nombre': nom, 'curso': meta['curso'], **d})
    return meta, regs


FUENTES['ca'] = fuente_ca

# Prueba del 23/12/2026 desde GitHub: Alemania (252 fichas, semestre de invierno 2025-26), Canadá (171 fichas, curso 2024-25) y el
# licenciamiento de Perú (corte del 25/11/2026, 105 universidades licenciadas) se bajan bien: entran en la descarga mensual.
POR_DEFECTO += ['de', 'ca', 'pe']
# Descartados el 23/12/2026 (ver también el informe de esa fecha):
#  · Portugal: la DGEEC publica los inscritos por centro en dados.gov.pt (dominio público), pero el conjunto se quedó en 2017/18 y
#    su servidor (w3.dgeec.mec.pt) no responde desde GitHub; las cifras más recientes solo están en informes PDF o en el portal nuevo.
#  · Turquía: YÖK (istatistik.yok.gov.tr) no publica ninguna licencia ni condiciones de reutilización: no se usa.
#  · India: AISHE solo publica en abierto (Open Government License India) el directorio de instituciones, sin matrícula por centro.
#  · Australia: education.gov.au no responde desde GitHub (la conexión se corta); su licencia sería CC BY 4.0.
#  · Reino Unido por otra vía: la Office for Students publica las cifras por centro con la Open Government Licence v3 (solo
#    Inglaterra), pero solo con el UKPRN, sin nombre, y el puente de ETER usa el código de HESA: haría falta una tabla UKPRN → ficha.
#  · España: datos.gob.es solo tiene matrícula por universidad de algunas comunidades (Canarias, Comunidad de Madrid) y la web del
#    Ministerio (EDUCAbase, QEDU) no acepta conexiones desde GitHub: sigue apagada.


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
    if isinstance(s, float) and s.is_integer(): s = int(s)
    s = re.sub(r'\s+', '', str(s or '').upper())
    s = re.sub(r'^(\d+)\.0$', r'\1', s)
    return s.lstrip('0') if s.isdigit() else s


# ================================================================ emparejamiento
def emparejar(iso, regs, fichas, eter_f, natid):
    fs = fichas.get(iso, [])
    por_wd, por_nom, por_eter_nom, por_cod = {}, {}, {}, {}
    for f in fs:
        if f['wd']: por_wd.setdefault(f['wd'], set()).add(f['clave'])
        if f.get('cod'): por_cod.setdefault(natid_norm(f['cod']), set()).add(f['clave'])
        extra = ALIAS_FICHA.get(iso)   # nombres derivados de la ficha (Alemania: sin el epónimo), solo valen si quedan únicos
        for nm in {eter.norm(x) for x in [f['nombre']] + list(f['alias'] or []) + [y for x in [f['nombre']] + list(f['alias'] or []) for y in (extra(x) if extra else [])]}:
            if len(nm) >= 4: por_nom.setdefault(nm, set()).add(f['clave'])
    claves_pais = {f['clave'] for f in fs}
    con_cod = {f['clave'] for f in fs if f.get('cod')}
    eid_clave = {v['eter_id']: c for c, v in eter_f.items() if c in claves_pais}
    for c, v in eter_f.items():
        if c in claves_pais and v.get('nombre_eter'):
            for x in [v['nombre_eter']] + (ALIAS_FICHA[iso](v['nombre_eter']) if iso in ALIAS_FICHA else []): por_eter_nom.setdefault(eter.norm(x), set()).add(c)
    nat_clave = {}
    for eid, nat in natid.items():
        if eid in eid_clave: nat_clave.setdefault(natid_norm(nat), set()).add(eid_clave[eid])
    r_wd, r_nom, r_id = {}, {}, {}
    for r in regs:
        if r.get('wikidata'): r_wd.setdefault(r['wikidata'], []).append(r)
        for nm in {eter.norm(x) for x in [r['nombre']] + list(r.get('variantes') or [])}: r_nom.setdefault(nm, []).append(r)
        r_id.setdefault(natid_norm(r['id']), []).append(r)
    asign, como, desc = {}, {'wikidata': 0, 'código oficial': 0, 'id nacional (ETER)': 0, 'nombre de ETER': 0, 'nombre de la ficha': 0}, {'discrepan': 0, 'repetido': 0}
    for k, r in enumerate(regs):
        cand = {}
        w = r.get('wikidata')
        if w and len(r_wd.get(w, [])) == 1 and len(por_wd.get(w, ())) == 1: cand['wikidata'] = next(iter(por_wd[w]))
        i = natid_norm(r['id'])
        if i and len(r_id.get(i, [])) == 1 and len(nat_clave.get(i, ())) == 1: cand['id nacional (ETER)'] = next(iter(nat_clave[i]))
        if i and len(r_id.get(i, [])) == 1 and len(por_cod.get(i, ())) == 1: cand['código oficial'] = next(iter(por_cod[i]))
        por_m = {'nombre de ETER': set(), 'nombre de la ficha': set()}   # variantes del nombre oficial (Alemania: abreviaturas de Destatis)
        for nm in {eter.norm(x) for x in [r['nombre']] + list(r.get('variantes') or [])}:
            if len(nm) >= 4 and len(r_nom.get(nm, [])) == 1:
                if len(por_eter_nom.get(nm, ())) == 1: por_m['nombre de ETER'] |= por_eter_nom[nm]
                if len(por_nom.get(nm, ())) == 1: por_m['nombre de la ficha'] |= por_nom[nm]
        if any(len(v) > 1 for v in por_m.values()): desc['discrepan'] += 1; continue
        cand.update({m: next(iter(v)) for m, v in por_m.items() if v})
        if iso in LATAM_COD and 'código oficial' not in cand:   # una ficha con código oficial no se empareja por parecido de nombre
            cand = {m: c for m, c in cand.items() if c not in con_cod}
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
        out[c] = {'f': iso, 'curso': r['curso'], **{x: r[x] for x in CAMPOS if r.get(x)}}
        for x in ('nue', 'tit', 'egr', 'adm', 'sol'):   # flujos de un año mayores que todos los matriculados: dato raro, fuera
            if out[c].get(x) and out[c][x] > 3 * r['est'] + 50: out[c].pop(x)
        if r.get('doc') and r.get('est') and r['doc'] > r['est']: out[c].pop('doc')
        if r.get('int') and r['int'] > r['est']: out[c].pop('int', None)
        if out[c].get('ead') and out[c]['ead'] > r['est']: out[c].pop('ead')
        if out[c].get('pdi_dr') and out[c]['pdi_dr'] > (out[c].get('pdi') or 0): out[c].pop('pdi_dr')
        como[m] += 1
        muestras.append(f'{iso} · {m} · {r["nombre"]} ({fmt(r["est"]) if r.get("est") else "; ".join(r.get("etq") or [])}) → {nombres[c]}')
    return out, como, desc, muestras


# cifras que se guardan de cada ficha: estudiantes, doctorado, internacionales, mujeres, nuevo ingreso, titulados, egresados,
# admitidos, solicitudes o inscritos, plazas, profesorado y etiquetas oficiales (licenciamiento, acreditación)
CAMPOS = ('est', 'doc', 'int', 'muj', 'nue', 'tit', 'egr', 'adm', 'sol', 'plz', 'pdi', 'etq')
CAMPOS += ('pdi_dr', 'ead')   # profesores con doctorado y estudiantes a distancia (Brasil, 23/12/2026)


def fmt(x): return f'{x:,}'.replace(',', '.')


def main():
    paises = [a for a in sys.argv[1:] if a in FUENTES] or POR_DEFECTO
    pags = json.load(open(os.path.join(D, 'universidades_paginas.json'), encoding='utf-8'))
    fichas = {}
    for x in pags:
        fichas.setdefault(x[2], []).append({'clave': x[0], 'nombre': x[1], 'wd': x[3] or '', 'web': x[4] if len(x) > 4 else '', 'alias': x[6] if len(x) > 6 else [],
                                            'cod': x[7] if len(x) > 7 else ''})   # código oficial del país (SNIES, SUNEDU, CES; México: el de oficial_mx.json)
    eter_f = (json.load(open(os.path.join(D, 'eter.json'), encoding='utf-8')) or {}).get('universidades') or {}
    previo = {}
    try: previo = json.load(open(os.path.join(D, 'nacionales.json'), encoding='utf-8'))
    except Exception: pass
    fuentes, univ = dict(previo.get('fuentes') or {}), {c: v for c, v in (previo.get('universidades') or {}).items() if v.get('f') not in paises}
    natid = natid_eter()
    muestras, hechos = [], []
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
        fuentes[iso] = meta; univ.update(out); muestras += mu; hechos.append(iso)
        p(f'{iso}: {len(regs)} instituciones en la fuente (curso {meta.get("curso")}) · {len(out)} fichas de {len(fichas.get(iso, []))} · '
          + ', '.join(f'{k} {v}' for k, v in como.items()) + ' · descartadas: ' + ', '.join(f'{k} {v}' for k, v in desc.items()))
    json.dump({'nota': 'Cifras oficiales nacionales más recientes que ETER; solo las que muestra cada ficha. Ver univ/nacionales.py.',
               'ejecucion': {'paises': hechos, 'fecha': str(HOY)}, 'fuentes': fuentes, 'universidades': dict(sorted(univ.items()))},
              open(os.path.join(D, 'nacionales.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    open(os.path.join(D, 'nacionales.log'), 'w', encoding='utf-8').write('\n'.join(log) + '\n\nEmparejamientos (fuente → ficha):\n' + '\n'.join(muestras) + '\n')


def fusionar(ruta):
    """23/12/2026: dos ejecuciones seguidas (cada una con sus países) parten de copias distintas del repositorio; al guardar, la
    última pisaba lo de la anterior. Ahora el workflow vuelve a la versión más reciente de main y solo cambia los países que
    esta ejecución bajó de verdad (ejecucion.paises), conservando los demás tal como estén."""
    nuevo = json.load(open(ruta, encoding='utf-8'))
    f = os.path.join(D, 'nacionales.json')
    try: act = json.load(open(f, encoding='utf-8'))
    except Exception: act = {}
    ps = set((nuevo.get('ejecucion') or {}).get('paises') or [])
    fu = {k: v for k, v in (act.get('fuentes') or {}).items() if k not in ps}
    fu.update({k: v for k, v in (nuevo.get('fuentes') or {}).items() if k in ps})
    un = {c: v for c, v in (act.get('universidades') or {}).items() if v.get('f') not in ps}
    un.update({c: v for c, v in (nuevo.get('universidades') or {}).items() if v.get('f') in ps})
    json.dump({'nota': nuevo.get('nota') or act.get('nota'), 'ejecucion': nuevo.get('ejecucion'), 'fuentes': dict(sorted(fu.items())), 'universidades': dict(sorted(un.items()))},
              open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'Fusión: países de esta ejecución {sorted(ps)}; en el archivo: {sorted(fu)}')


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == '--fusionar': fusionar(sys.argv[2])
    else: main()
