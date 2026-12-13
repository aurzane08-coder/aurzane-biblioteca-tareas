"""Oferta de carreras de países que solo tenían el nombre de sus universidades (07/12/2026).
Fuentes oficiales en datos abiertos:
  gb  Discover Uni dataset (HESA / Office for Students, Open Government Licence): todos los grados del Reino Unido.
  it  MUR, Ufficio di Statistica, «Offerta formativa» (dominio público): todos los corsi di laurea de Italia.
  au  CRICOS (Department of Education, CC BY 2.5 AU): todos los cursos de educación superior de Australia.
  nl  DUO «Overzicht Erkenningen ho» (registro RIO, datos abiertos): grados y másteres reconocidos de los Países Bajos.
Salida: univ/data/oficial_<iso>_cursos.json, que univ/gen/gen.py fusiona con las fichas que ya existen
(por dominio de la web o por nombre). Uso: python3 univ/oferta_abierta.py [gb it au]"""
import csv, datetime, io, json, os, re, sys, time, urllib.parse, urllib.request, zipfile

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
UA = {'User-Agent': 'Mozilla/5.0 AURZANE-datos/1.0 (mailto:hola@aurzane.com)'}
csv.field_size_limit(10 ** 8)
NAVEGADOR = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'


def bajar(url, intentos=4):
    """Descarga directa; si el sitio bloquea a GitHub (HESA da 403, MUR no responde fuera de Europa), se descarga
    desde nuestro servidor de SiteGround en Europa por SSH (variable SSH_EU que prepara el workflow)."""
    for i in range(intentos):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
        except Exception as e:
            print('  reintento', url[:90], e, flush=True)
            if '403' in str(e) or 'timed out' in str(e): break
            time.sleep(4 * (i + 1))
    if os.environ.get('SSH_EU'):
        import shlex, subprocess
        rem = ' '.join(shlex.quote(a) for a in ['curl', '-sSLf', '--max-time', '900', '-A', NAVEGADOR, url])
        r = subprocess.run(shlex.split(os.environ['SSH_EU']) + [rem], capture_output=True, timeout=1000)
        if r.returncode == 0 and r.stdout:
            print('  descargado desde el servidor europeo:', url[:90], len(r.stdout), 'bytes', flush=True); return r.stdout
        print('  el servidor europeo tampoco pudo:', r.returncode, r.stderr[:300], flush=True)
    raise RuntimeError(url)


def filas(datos, sep=None):
    t = datos.decode('utf-8-sig', errors='replace')
    if sep is None: sep = ';' if t[:2000].count(';') > t[:2000].count(',') else ','
    return list(csv.DictReader(io.StringIO(t), delimiter=sep))


def col(fila, *claves):
    """Columna por nombre aproximado (los ficheros cambian de mayúsculas o de orden entre años)."""
    ks = {re.sub(r'[^a-z0-9]', '', k.lower()): k for k in fila}
    for c in claves:
        c2 = re.sub(r'[^a-z0-9]', '', c.lower())
        if c2 in ks: return ks[c2]
    for c in claves:
        c2 = re.sub(r'[^a-z0-9]', '', c.lower())
        for k2, k in ks.items():
            if c2 in k2: return k
    return None


def dominio(url):
    h = urllib.parse.urlparse(url if '//' in url else 'http://' + url).netloc.lower().split(':')[0]
    h = re.sub(r'^www\d?\.', '', h)
    p = h.split('.')
    n = 3 if len(p) >= 3 and p[-2] in ('ac', 'edu', 'co', 'gov', 'org', 'com') and len(p[-1]) == 2 else 2
    return '.'.join(p[-n:]) if h else ''


_OA_FALLOS = [0]


def openalex_web(nombre, iso):
    """Web oficial de una universidad (OpenAlex) para casarla con la ficha que ya existe. Un intento corto por nombre;
    si OpenAlex falla 5 veces seguidas se deja de preguntar (el catálogo casa también por nombre)."""
    if _OA_FALLOS[0] >= 5: return '', ''
    try:
        url = 'https://api.openalex.org/institutions?' + urllib.parse.urlencode(
            {'search': nombre, 'filter': f'country_code:{iso.upper()}', 'per_page': 1, 'select': 'display_name,homepage_url,geo', 'mailto': 'hola@aurzane.com'})
        r = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20).read())
        _OA_FALLOS[0] = 0
        x = (r.get('results') or [None])[0]
        return (x.get('homepage_url') or '', (x.get('geo') or {}).get('city') or '') if x else ('', '')
    except Exception as ex:
        _OA_FALLOS[0] += 1; print('  OpenAlex no responde:', ex, flush=True)
        return '', ''


def guardar(iso, pais, fuente, url, nota, inst):
    inst = [i for i in inst if i['carreras']]
    for i in inst:
        vistos, cs = set(), []
        for c in sorted(i['carreras'], key=lambda c: (c['grupo'], c['n'])):
            k = (c['n'].lower(), c['grupo'])
            if k in vistos: continue
            vistos.add(k); cs.append(c)
        i['carreras'] = cs
    json.dump({'pais': pais, 'fuente': fuente, 'fuente_url': url, 'fecha': datetime.date.today().isoformat(), 'nota': nota, 'instituciones': inst},
              open(os.path.join(D, f'oficial_{iso}_cursos.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'{pais}: {len(inst)} instituciones, {sum(len(i["carreras"]) for i in inst)} carreras', flush=True)


# ---------------------------------------------------------------- Reino Unido
def reino_unido():
    # 13/12/2026: la página antigua (hesa.ac.uk/kisdata) ya no existe. El botón «Download the Discover Uni dataset» de
    # hesa.ac.uk/data-and-analysis/discover-uni-dataset baja el conjunto de la semana desde esta función de Azure (CC BY 4.0).
    datos = None
    for url in ('https://unistatsdatasetdownloadfunction.azurewebsites.net/api/UnistatsDatasetDownload',
                'https://www.hesa.ac.uk/files/C25061_unistats_latest.zip'):
        try: datos = bajar(url); print('Discover Uni:', url, len(datos), 'bytes', flush=True); break
        except Exception as e: print('  no se pudo', url, e, flush=True)
    if not datos: raise RuntimeError('Discover Uni no disponible')
    z = zipfile.ZipFile(io.BytesIO(datos))
    nombres = {os.path.basename(n).upper(): n for n in z.namelist()}
    print('Ficheros:', sorted(nombres)[:40])
    leer = lambda n: filas(z.read(nombres[n]), ',') if n in nombres else []
    cursos, insts, aims, locs, cloc = leer('KISCOURSE.CSV'), leer('INSTITUTION.CSV'), leer('KISAIM.CSV'), leer('LOCATION.CSV'), leer('COURSELOCATION.CSV')
    if not cursos: print('No está KISCOURSE.csv'); return
    print('Columnas KISCOURSE:', list(cursos[0])[:40]); print('Columnas INSTITUTION:', list(insts[0]) if insts else '-')
    c0 = cursos[0]
    k_ukprn, k_tit, k_url, k_aim, k_modo, k_id = col(c0, 'PUBUKPRN', 'UKPRN'), col(c0, 'TITLE'), col(c0, 'CRSEURL'), col(c0, 'KISAIMCODE', 'KISAIM'), col(c0, 'KISMODE'), col(c0, 'KISCOURSEID')
    etiqueta = {}
    if aims: a0 = aims[0]; etiqueta = {a[col(a0, 'KISAIMCODE', 'KISAIM')]: a[col(a0, 'KISAIMLABEL', 'LABEL')] for a in aims}
    nom_inst = {}
    if insts:
        i0 = insts[0]; ki = col(i0, 'PUBUKPRN', 'UKPRN'); kn = col(i0, 'LEGAL_NAME', 'FIRST_TRADING_NAME', 'NAME')
        if kn: nom_inst = {i[ki]: i[kn] for i in insts}
    # ciudad: la sede principal de cada curso
    ciudad_loc = {}
    if locs:
        l0 = locs[0]; kl = col(l0, 'LOCID'); kn2 = col(l0, 'LOCNAME'); kp = col(l0, 'UKPRN')
        ciudad_loc = {(l[kp], l[kl]): l[kn2] for l in locs if kl and kn2 and kp}
    sede = {}
    if cloc:
        q0 = cloc[0]; kc = col(q0, 'KISCOURSEID'); kl2 = col(q0, 'LOCID'); kp2 = col(q0, 'UKPRN')
        for q in cloc: sede.setdefault((q[kp2], q[kc]), set()).add(ciudad_loc.get((q[kp2], q[kl2]), ''))
    modo = {'1': 'Presencial', '2': 'Presencial (tiempo parcial)', '3': 'Presencial'}
    por, dom = {}, {}
    for c in cursos:
        u = c.get(k_ukprn, ''); t = (c.get(k_tit) or '').strip()
        if not u or not t: continue
        lab = etiqueta.get(c.get(k_aim, ''), '') or c.get(k_aim, '')
        if re.match(r'^(B|LLB|MB|BM)', lab) or 'Bachelor' in lab: g = 'Grado (Bachelor)'
        elif re.match(r'^M', lab): g = 'Máster integrado'
        else: g = 'Formación superior corta (HND, Foundation, CertHE)'
        x = por.setdefault(u, {'cod': u, 'nombre': nom_inst.get(u, ''), 'tipo': '', 'tipo_ies': 'Universidad', 'ciudad': '', 'region': '', 'web': '', 'extra': {}, 'carreras': []})
        sedes = sorted(s for s in sede.get((u, c.get(k_id, '')), set()) if s)
        x['carreras'].append({'n': f'{t} ({lab})' if lab and lab not in t else t, 'grupo': g, 'area': '', 'mod': [modo.get(c.get(k_modo, ''), 'Presencial')], 'sedes': sedes, 'cred': ''})
        d = dominio(c.get(k_url) or '')
        if d: dom.setdefault(u, {}).setdefault(d, 0); dom[u][d] += 1
    for u, x in por.items():
        if dom.get(u): x['web'] = 'https://' + max(dom[u].items(), key=lambda kv: kv[1])[0]
        if not x['nombre']:
            x['nombre'] = x['web'].split('//')[-1] or u
    guardar('gb', 'Reino Unido', 'Discover Uni dataset (HESA y Office for Students, CC BY 4.0)', 'https://www.hesa.ac.uk/data-and-analysis/discover-uni-dataset',
            'Grados que se ofrecen el próximo curso según el registro oficial del Reino Unido. Másteres y doctorados: web de cada universidad.', list(por.values()))


# ---------------------------------------------------------------- Italia
def italia():
    url = 'https://dati-ustat.mur.gov.it/dataset/bed0c71e-9f86-4a0f-a266-963b6f7bbbd2/resource/c0e63906-7190-4568-892b-0cf399f56071/download/corsidilaurea_2010-2024.csv'
    try:
        pk = json.loads(bajar('https://dati-ustat.mur.gov.it/api/3/action/package_show?id=bed0c71e-9f86-4a0f-a266-963b6f7bbbd2', 3))
        rs = [r for r in pk['result']['resources'] if re.search(r'(corsi|offerta)', (r.get('url') or '') + (r.get('name') or ''), re.I) and (r.get('url') or '').endswith('.csv')]
        rs.sort(key=lambda r: max([int(a) for a in re.findall(r'20\d\d', r['url'])] or [0]))
        if rs: url = rs[-1]['url']
    except Exception as e:
        print('  sin catálogo CKAN de MUR, uso el enlace fijo:', e)
    print('MUR:', url, flush=True)
    fs = filas(bajar(url))
    f0 = fs[0]; print('Columnas:', list(f0))
    ka, kc, kn, kcl, ks, kl = col(f0, 'AnnoA'), col(f0, 'AteneoCOD'), col(f0, 'AteneoNOME'), col(f0, 'ClasseNUMERO'), col(f0, 'SedeC'), col(f0, 'CorsoLingua')
    knom, kcn = col(f0, 'CorsoNOME'), col(f0, 'ClasseNOME')
    ultimo = max(f[ka] for f in fs)
    print('Curso más reciente:', ultimo)
    unico = {'LM-41', 'LM-42', 'LM-46', 'LM-13', 'LMG/01', 'LM-85 bis', 'LM-4 c.u.', 'LM-4 C.U.'}
    por = {}
    for f in fs:
        if f[ka] != ultimo: continue
        cl = (f.get(kcl) or '').strip()
        if cl in unico or 'ciclo unico' in (f.get(kcn) or '').lower(): g = 'Laurea magistrale a ciclo unico (grado largo)'
        elif cl.upper().startswith('LM'): g = 'Laurea magistrale (máster)'
        elif cl.upper().startswith('L'): g = 'Laurea (grado)'
        else: g = 'Otros'
        x = por.setdefault(f[kc], {'cod': f[kc], 'nombre': f[kn].strip(), 'tipo': '', 'tipo_ies': 'Universidad', 'ciudad': '', 'region': '', 'web': '', 'extra': {}, 'carreras': []})
        lengua = (f.get(kl) or '').strip()
        x['carreras'].append({'n': f[knom].strip().capitalize() if f[knom].isupper() else f[knom].strip(), 'grupo': g, 'area': (f.get(kcn) or '').strip().capitalize(),
                              'mod': [f'Docencia en {lengua.lower()}'] if lengua and lengua.lower() not in ('italiano', 'ita') else [],
                              'sedes': [(f.get(ks) or '').strip().title()] if f.get(ks) else [], 'cred': ''})
    for x in por.values():
        x['web'], x['ciudad'] = openalex_web(x['nombre'], 'it'); time.sleep(0.15)
        if not x['ciudad']:
            ss = [s for c in x['carreras'] for s in c['sedes']]
            x['ciudad'] = max(set(ss), key=ss.count) if ss else ''
    guardar('it', 'Italia', 'MUR, Ufficio di Statistica: Offerta formativa (datos abiertos, dominio público)', 'https://dati-ustat.mur.gov.it',
            f'Corsi di laurea del curso {ultimo} según el Ministerio de Universidad e Investigación de Italia.', list(por.values()))


# ---------------------------------------------------------------- Australia
def australia():
    pk = json.loads(bajar('https://data.gov.au/data/api/3/action/package_show?id=cricos'))
    rs = {r.get('name', ''): r['url'] for r in pk['result']['resources']}
    print('Recursos CRICOS:', [n for n in rs][:12])
    u_c = next(v for k, v in rs.items() if re.search(r'^CRICOS Courses', k, re.I))
    u_i = next(v for k, v in rs.items() if re.search(r'^CRICOS Institutions', k, re.I))
    u_cl = next((v for k, v in rs.items() if re.search(r'^CRICOS Course Locations', k, re.I)), None)
    cs, ins = filas(bajar(u_c), ','), filas(bajar(u_i), ',')
    cls = filas(bajar(u_cl), ',') if u_cl else []
    print('Columnas cursos:', list(cs[0])); print('Columnas instituciones:', list(ins[0]))
    i0 = ins[0]; kp, kn, kt, kw = col(i0, 'CRICOS Provider Code'), col(i0, 'Institution Name'), col(i0, 'Institution Type'), col(i0, 'Website')
    kcity = col(i0, 'Postal Address City', 'City')
    c0 = cs[0]; kcp, kcn, klev, kfield, kexp = col(c0, 'CRICOS Provider Code'), col(c0, 'Course Name'), col(c0, 'Course Level'), col(c0, 'Field of Education 1 Broad Field', 'Broad Field'), col(c0, 'Expired')
    kcc = col(c0, 'CRICOS Course Code')
    sedes = {}
    if cls:
        l0 = cls[0]; kq, kcity2 = col(l0, 'CRICOS Course Code'), col(l0, 'Location City', 'City')
        for l in cls:
            if kq and kcity2 and l.get(kcity2): sedes.setdefault(l[kq], set()).add(l[kcity2].strip().title())
    niveles = {'bachelor': 'Bachelor (grado)', 'masters': 'Master (máster)', 'doctoral': 'Doctorado', 'graduate diploma': 'Graduate diploma (posgrado)',
               'graduate certificate': 'Graduate certificate (posgrado)', 'associate degree': 'Associate degree (título corto)'}
    info = {i[kp]: i for i in ins}
    por = {}
    for c in cs:
        if kexp and (c.get(kexp) or '').strip().lower() in ('yes', 'true', 'y'): continue
        lev = (c.get(klev) or '').lower()
        g = next((v for k, v in niveles.items() if k in lev), None)
        if not g: continue   # solo educación superior (no cursos de inglés ni formación profesional)
        p = c[kcp]; i = info.get(p) or {}
        x = por.setdefault(p, {'cod': p, 'nombre': (i.get(kn) or p).strip(), 'tipo': (i.get(kt) or '').strip(), 'tipo_ies': 'Universidad' if 'universit' in (i.get(kn) or '').lower() else 'Instituto de educación superior',
                               'ciudad': (i.get(kcity) or '').strip().title() if kcity else '', 'region': '', 'web': (i.get(kw) or '').strip() if kw else '', 'extra': {}, 'carreras': []})
        if x['web'] and not x['web'].startswith('http'): x['web'] = 'https://' + x['web']
        x['carreras'].append({'n': c[kcn].strip(), 'grupo': g, 'area': (c.get(kfield) or '').strip().capitalize() if kfield else '', 'mod': [],
                              'sedes': sorted(sedes.get(c.get(kcc, ''), [])), 'cred': ''})
    guardar('au', 'Australia', 'CRICOS, Department of Education del Gobierno de Australia (CC BY 2.5 AU)', 'https://cricos.education.gov.au',
            'Cursos de educación superior registrados oficialmente (también los abiertos a estudiantes internacionales).', list(por.values()))


# ---------------------------------------------------------------- Países Bajos
def paises_bajos():
    bus = json.loads(bajar('https://onderwijsdata.duo.nl/api/3/action/package_search?' + urllib.parse.urlencode({'q': 'erkenningen ho', 'rows': 20})))
    pks = bus['result']['results']
    print('Conjuntos DUO:', [(x.get('name'), x.get('title')) for x in pks][:10])
    pks.sort(key=lambda x: 0 if re.search(r'erkenningen.*ho|ho.*erkenningen', (x.get('title') or '') + ' ' + (x.get('name') or ''), re.I) else 1)
    rs = [r for x in pks[:1] for r in x['resources'] if (r.get('format') or '').lower() == 'csv' or (r.get('url') or '').lower().endswith('.csv')]
    print('Recursos DUO:', [(r.get('name'), r.get('url')) for r in rs][:6])
    fs = filas(bajar(rs[0]['url']))
    f0 = fs[0]; print('Columnas:', list(f0))
    kc, kn, ksoort, kopl, kniv, kgraad, kplaats, kvorm = (col(f0, 'INSTELLINGSCODE'), col(f0, 'INSTELLINGSNAAM'), col(f0, 'OPLEIDINGSEENHEID_SOORT'),
        col(f0, 'OPLEIDINGSEENHEID_NAAM'), col(f0, 'NIVEAU'), col(f0, 'GRAAD'), col(f0, 'PLAATSNAAM'), col(f0, 'VORM'))
    vorm = {'voltijd': 'Tiempo completo', 'deeltijd': 'Tiempo parcial', 'duaal': 'Dual (estudio y trabajo)'}
    import collections
    kst = col(f0, 'STATUS'); print('Estados:', collections.Counter(f.get(kst, '') for f in fs).most_common(8) if kst else '-')
    hoy = datetime.date.today().isoformat()

    def fecha(v):
        v = (v or '').strip()[:10]
        m = re.match(r'(\d{2})-(\d{2})-(\d{4})', v)
        return f'{m.group(3)}-{m.group(2)}-{m.group(1)}' if m else v

    def vigente(f):
        if kst and re.search(r'(opgeheven|be[eë]indigd|inactief|ingetrokken|vervallen|historisch)', f.get(kst) or '', re.I): return False
        for k in ('INSTROOM_EINDDATUM', 'EINDDATUM_RECORD', 'ACCREDITATIE_INTREKKINGSDATUM', 'VESTIGINGSLICENTIE_EINDDATUM'):
            kk = col(f0, k)
            if kk and fecha(f.get(kk)) and fecha(f.get(kk)) < hoy: return False
        return True
    fs = [f for f in fs if vigente(f)]
    print('Programas vigentes:', len(fs))
    por = {}
    for f in fs:
        if ksoort and 'variant' in (f.get(ksoort) or '').lower(): continue
        niv, graad = (f.get(kniv) or '').upper(), (f.get(kgraad) or '').lower()
        if 'master' in graad or niv.endswith('MA'): g = 'Master (máster)'
        elif 'associate' in graad or niv.endswith('AD'): g = 'Associate degree (título corto)'
        elif niv.startswith('WO'): g = 'Bachelor universitario (WO)'
        elif niv.startswith('HBO'): g = 'Bachelor profesional (HBO)'
        else: continue
        x = por.setdefault(f[kc], {'cod': f[kc], 'nombre': f[kn].strip(), 'tipo': '', 'tipo_ies': 'Universidad' if niv.startswith('WO') else 'Universidad de ciencias aplicadas',
                                   'ciudad': (f.get(kplaats) or '').strip().title(), 'region': '', 'web': '', 'extra': {}, 'carreras': []})
        if niv.startswith('WO'): x['tipo_ies'] = 'Universidad'
        x['carreras'].append({'n': f[kopl].strip(), 'grupo': g, 'area': '', 'mod': [vorm.get((f.get(kvorm) or '').strip().lower(), (f.get(kvorm) or '').strip())] if f.get(kvorm) else [],
                              'sedes': [(f.get(kplaats) or '').strip().title()] if f.get(kplaats) else [], 'cred': ''})
    for x in por.values():
        x['web'], c = openalex_web(x['nombre'], 'nl'); time.sleep(0.15)
        x['ciudad'] = x['ciudad'] or c
    guardar('nl', 'Países Bajos', 'DUO, Overzicht Erkenningen ho (registro oficial RIO del Ministerio de Educación, datos abiertos)', 'https://onderwijsdata.duo.nl',
            'Grados y másteres reconocidos oficialmente en los Países Bajos.', list(por.values()))


# ---------------------------------------------------------------- Noruega
DBH = 'https://dbh.hkdir.no/api/hentJSONTabellData'


def dbh(tabell, filtro):
    q = {'tabell_id': tabell, 'api_versjon': 1, 'statuslinje': 'N', 'begrensning': '200000', 'kodetekst': 'J', 'desimal_separator': '.', 'variabler': ['*'], 'filter': filtro}
    r = urllib.request.Request(DBH, data=json.dumps(q).encode(), headers={**UA, 'Content-Type': 'application/json'})
    d = json.loads(urllib.request.urlopen(r, timeout=180).read())
    return d if isinstance(d, list) else d.get('data') or []


def noruega():
    """DBH (HK-dir), datos abiertos con licencia NLOD. Prueba las tablas de programas de estudio y se queda con la que
    trae institución y nombre del programa del año más reciente."""
    anio = datetime.date.today().year
    fs, tid = [], None
    for t_ in (347, 913, 914, 915, 916):
        for a in (anio, anio - 1):
            for filtro in ([{'variabel': 'Årstall', 'selection': {'filter': 'item', 'values': [str(a)]}}],
                           [{'variabel': 'Institusjonskode', 'selection': {'filter': 'all', 'values': ['*'], 'exclude': ['']}}]):
                try: r = dbh(t_, filtro)
                except Exception as ex: print('  tabla', t_, a, ex); continue
                cols = list(r[0]) if r else []
                print('  tabla', t_, a, len(r), 'filas', cols[:14], flush=True)
                if r and col(r[0], 'Studieprogramnavn', 'Programnavn') and col(r[0], 'Institusjonskode'):
                    fs, tid = r, t_; break
            if fs: break
        if fs: break
    print('Tabla elegida', tid, len(fs), 'filas')
    if not fs: return
    f0 = fs[0]
    kin, kinn, kprog, kniv, kaar, ksprak = (col(f0, 'Institusjonskode'), col(f0, 'Institusjonsnavn'), col(f0, 'Studieprogramnavn', 'Programnavn'),
                                            col(f0, 'Nivåkode', 'Nivå'), col(f0, 'Årstall'), col(f0, 'Undervisningsspråk', 'Språk'))
    kstatus = col(f0, 'Status', 'Aktiv')
    if kaar:
        ultimo = max(str(f[kaar]) for f in fs); fs = [f for f in fs if str(f[kaar]) == ultimo]; print('Año', ultimo)
    niv = lambda s: ('Máster' if re.search(r'(^M|master|HN)', s, re.I) else 'Doctorado' if re.search(r'(PH|doktor|FU)', s, re.I)
                     else 'Bachelor (grado)' if re.search(r'(^B|bachelor|LN|HK)', s, re.I) else 'Otros')
    por = {}
    for f in fs:
        if kstatus and str(f.get(kstatus, '')).strip().lower() in ('nedlagt', 'avsluttet', 'n', '0'): continue
        nombre_p = (f.get(kprog) or '').strip()
        if not nombre_p: continue
        x = por.setdefault(f[kin], {'cod': str(f[kin]), 'nombre': (f.get(kinn) or str(f[kin])).strip(), 'tipo': '', 'tipo_ies': 'Universidad', 'ciudad': '', 'region': '',
                                    'web': '', 'extra': {}, 'carreras': []})
        x['carreras'].append({'n': nombre_p, 'grupo': niv(str(f.get(kniv, ''))), 'area': '', 'mod': [f'Docencia en {f[ksprak].lower()}'] if ksprak and f.get(ksprak) else [],
                              'sedes': [], 'cred': ''})
    for x in por.values():
        x['web'], x['ciudad'] = openalex_web(x['nombre'], 'no'); time.sleep(0.15)
    guardar('no', 'Noruega', 'DBH, Direktoratet for høyere utdanning og kompetanse (HK-dir), Norsk lisens for offentlige data', 'https://dbh.hkdir.no',
            'Programas de estudio de las universidades y escuelas superiores de Noruega.', list(por.values()))


if __name__ == '__main__':
    pedir = set(sys.argv[1:]) or {'au', 'nl', 'no'}   # gb e it bloquean las descargas automáticas (07/12/2026): se piden a mano con «gb it»
    for iso, f in (('gb', reino_unido), ('it', italia), ('au', australia), ('nl', paises_bajos), ('no', noruega)):
        if iso not in pedir: continue
        try: f()
        except Exception as e: print('ERROR', iso, repr(e), flush=True)
