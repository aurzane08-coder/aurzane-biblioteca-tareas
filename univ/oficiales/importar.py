# -*- coding: utf-8 -*-
"""Importa de fuentes oficiales de datos abiertos las instituciones de educación superior y su oferta vigente (23/11/2026).
Cada país se guarda en univ/data/oficial_<iso>.json con el mismo formato; univ/gen/gen.py lo une al catálogo
(completa las fichas que ya existen, sin cambiar su dirección, y añade las que faltan). Solo se guardan datos que publica la fuente.

  Colombia  SNIES, Ministerio de Educación Nacional (datos.gov.co, CC BY-SA 4.0): instituciones (n5yy-8nav) y programas (upr9-nkiz).
            En el conjunto de programas la columna del nombre trae el departamento, así que cada programa se muestra con el
            título oficial que otorga («Abogado», «Ingeniero Ambiental») y su núcleo básico de conocimiento.
  Chile     APAGADO (23/12/2026): el SIES (mifuturo.cl) tiene licencia no comercial y la web lleva anuncios. Chile sale del DEMRE
            (CC BY) con univ/chile_cifras.py → univ/data/chile_oferta.json; la antigua oficial_cl.json está en eliminar/limpieza-20261223/.
  Perú      SUNEDU (datosabiertos.gob.pe): licenciamiento institucional y programas autorizados por local.
  Brasil    INEP, Censo da Educação Superior (microdatos): instituciones y cursos de graduación en actividad.
  Argentina Dirección Nacional de Gestión Universitaria (Ministerio de Capital Humano): base de títulos universitarios oficiales con
            validez nacional (SIPES, sipes.siu.edu.ar), por institución: título, carrera, modalidad y nivel (24/11/2026).
  México    ANUIES, Anuario Estadístico de la Población Escolar en Educación Superior (anuario.anuies.mx), con datos de la SEP
            (formato 911): cada programa en cada escuela o campus, con municipio, estado, sostenimiento, nivel y modalidad (24/11/2026).
  Francia   Ministerio de Enseñanza Superior (Licence Ouverte 2.0): Parcoursup (grados) y Mon Master (másteres) de los 245 centros principales, 02/12/2026.
  Ecuador   CES, registro de oferta académica vigente de grado y posgrado (base depurada en Zenodo, doi 10.5281/zenodo.19013027, CC BY 4.0), 02/12/2026.
Uso: python3 univ/oficiales/importar.py [co cl pe br ar mx ec]"""
import io, os, re, sys, json, time, datetime, collections, unicodedata, urllib.request, urllib.parse

AQUI = os.path.dirname(os.path.abspath(__file__))
DATOS = os.path.join(AQUI, '..', 'data')
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AURZANE-datos/1.0 (+https://aurzane.com)'}
LOG = []


def log(*a):
    t = ' '.join(str(x) for x in a); print(t, flush=True); LOG.append(t)


def get(url, binario=False, intentos=5):
    for i in range(intentos):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
                b = r.read()
                return b if binario else b.decode('utf-8', 'replace')
        except Exception as e:
            log('  reintento', i + 1, url[:120], e); time.sleep(5 * (i + 1))
    raise RuntimeError('No responde: ' + url)


def limpio(t):
    return re.sub(r'\s+', ' ', str(t or '')).strip()


def nrm(t):
    t = unicodedata.normalize('NFD', (t or '').lower()); t = ''.join(c for c in t if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9 ]+', ' ', t).strip()


def guardar(iso, d):
    p = os.path.join(DATOS, f'oficial_{iso}.json')
    viejo = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None
    n_i, n_c = len(d['instituciones']), sum(len(x['carreras']) for x in d['instituciones'])
    if viejo and not os.environ.get('FORZAR') and n_c < 0.6 * sum(len(x['carreras']) for x in viejo['instituciones']):
        log(f'::warning::{iso}: la fuente devuelve muchas menos carreras que la última vez ({n_c}); se mantiene el archivo anterior'); return
    json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    log(f'{iso}: {n_i} instituciones · {n_c} carreras y programas vigentes → {os.path.basename(p)}')


def socrata(dom, i, where='', orden=':id'):
    out, off = [], 0
    while True:
        q = f'https://{dom}/resource/{i}.json?$limit=20000&$offset={off}&$order={orden}' + (f'&$where={urllib.parse.quote(where)}' if where else '')
        lote = json.loads(get(q)); out += lote; off += len(lote)
        if len(lote) < 20000: return out


# ------------------------------------------------------------------------------------------------ Colombia
NIVEL_CO = {'Universitaria': 'Pregrado universitario', 'Tecnológica': 'Tecnológico', 'Formación técnica profesional': 'Técnico profesional',
            'Especialización universitaria': 'Especialización', 'Especialización tecnológica': 'Especialización', 'Especialización técnico profesional': 'Especialización',
            'Especialización médico quirúrgica': 'Especialización médico-quirúrgica', 'Maestría': 'Maestría', 'Doctorado': 'Doctorado'}
IES_CO = {'Universidad': 'Universidad', 'Institución Universitaria/Escuela Tecnológica': 'Institución universitaria',
          'Institución Tecnológica': 'Institución tecnológica', 'Institución Técnica Profesional': 'Institución técnica profesional'}


def cap(t):
    """«INGENIERO AMBIENTAL» → «Ingeniero Ambiental» (mayúsculas de la fuente), respetando partículas, números romanos y «(a)»."""
    t = limpio(t)
    letras = [c for c in t if c.isalpha()]
    if not letras or sum(c.isupper() for c in letras) < 0.8 * len(letras): return arreglar(t)
    menores = {'de', 'del', 'la', 'las', 'los', 'y', 'e', 'en', 'o', 'u', 'a', 'el', 'para', 'con', 'por', 'al', 'as', 'os', 'do', 'da', 'dos', 'das', 'no', 'na', 'nos', 'nas'}
    n = [0]
    def r(m):
        w = m.group(0); i = n[0]; n[0] += 1
        if re.fullmatch(r'[ivx]{1,4}', w) and w not in ('vi',) or w in ('uc', 'tic', 'ii'): return w.upper()
        if i and w in menores: return w
        return w[:1].upper() + w[1:]
    return arreglar(re.sub(r'[^\W\d_]+', r, t.lower()))


def arreglar(t):
    """Erratas frecuentes de las fuentes y siglas societarias («S.a.» → «S.A.»)."""
    t = re.sub(r'(?<![A-Za-zÁÉÍÓÚáéíóú])(?:[A-Za-z]\.){2,}[A-Za-z]?\.?', lambda m: m.group(0).upper(), t)
    return re.sub(r'\bMa(e)?gister\b', 'Magíster', t)


def colombia():
    log('Colombia: SNIES en datos.gov.co')
    ies = socrata('www.datos.gov.co', 'n5yy-8nav')
    prog = socrata('www.datos.gov.co', 'upr9-nkiz', "nombreestadoprograma='Activo'")
    log(f'  {len(ies)} registros de instituciones · {len(prog)} programas activos')
    por_cod, inst = {}, collections.OrderedDict()
    # la sede principal primero: da nombre, ciudad y web a la institución; las seccionales suman sus programas
    for r in sorted(ies, key=lambda r: (r.get('principal_seccional') != 'Principal', r.get('c_digo_instituci_n', ''))):
        if 'Activa' not in (r.get('estado') or ''): continue
        k = nrm(r.get('nombre_instituci_n'))
        if not k: continue
        if k not in inst:
            web = limpio(r.get('p_gina_web')).split()[0] if limpio(r.get('p_gina_web')) else ''
            if web and not web.startswith('http'): web = 'https://' + web.lstrip('/')
            if web and not re.match(r'^https?://[a-z0-9.-]+\.[a-z]{2,}', web, re.I): web = ''
            f = (r.get('fecha_norma_de_creaci_n') or '')[:4]
            extra = {'cod': r.get('c_digo_instituci_n', '')}
            if f.isdigit() and 1500 < int(f) <= datetime.date.today().year and not (r.get('fecha_norma_de_creaci_n') or '').startswith('1899-12-30'): extra['anio'] = f
            if (r.get('acreditada_alta_calidad') or '').upper() == 'SI': extra['acreditacion'] = 'Acreditación institucional de alta calidad (Ministerio de Educación Nacional)'
            inst[k] = {'cod': r.get('c_digo_instituci_n', ''), 'nombre': acentuar(cap(r.get('nombre_instituci_n'))), 'tipo': 'pública' if (r.get('sector') or '').startswith('Oficial') else 'privada',
                       'tipo_ies': IES_CO.get(r.get('car_cter_acad_mico'), limpio(r.get('car_cter_acad_mico')) or 'Institución de educación superior'),
                       'ciudad': limpio(r.get('municipio_domicilio')).replace('Bogotá, D.C.', 'Bogotá').replace('Bogotá D.C.', 'Bogotá'),
                       'region': limpio(r.get('departamento_domicilio')), 'web': web, 'extra': extra, 'carreras': [], '_v': {}}
        por_cod[r.get('c_digo_instituci_n', '')] = k
    sin = collections.Counter()
    for p in prog:
        k = por_cod.get(p.get('codigoinstitucion')) or nrm(p.get('nombreinstitucion'))
        u = inst.get(k)
        if not u: sin[p.get('nombreinstitucion')] += 1; continue
        tit = acentuar(cap(p.get('nombretituloobtenido')))
        if not tit or tit.upper() in ('NA', 'N/A', 'SIN DATO'): continue
        grupo = NIVEL_CO.get(p.get('nombrenivelformacion'), limpio(p.get('nombrenivelformacion')) or 'Otros')
        sede = limpio(p.get('nombremunicipioprograma')).replace('Bogotá, D.C.', 'Bogotá').replace('Bogotá D.C.', 'Bogotá')
        if re.match(r'(?i)no (especifica|aplica|informa)|sin dato', sede): sede = ''
        mod = limpio(p.get('nombremetodologia'))
        cred = p.get('cantidadcreditos') or ''
        per, tper = p.get('cantidadperiodos') or '', (p.get('nombreperiodicidad') or '').lower()
        dur = f'{per} {"semestres" if tper.startswith("semestr") else ("años" if tper.startswith("anual") else "periodos")}' if per.isdigit() and int(per) > 1 else ''
        clave = (nrm(tit), grupo)
        x = u['_v'].get(clave)
        if x:
            if sede and sede not in x['sedes']: x['sedes'].append(sede)
            if mod and mod not in x['mod']: x['mod'].append(mod)
            continue
        x = {'n': tit, 'grupo': grupo, 'area': arreglar(limpio(p.get('nombrenbc'))), 'mod': [mod] if mod else [], 'sedes': [sede] if sede else [],
             'cred': ' · '.join(v for v in [f'{cred} créditos' if cred.isdigit() else '', dur] if v)}
        u['_v'][clave] = x; u['carreras'].append(x)
    if sin: log('  programas de instituciones que no están en el registro de instituciones:', sum(sin.values()), sin.most_common(5))
    lista = []
    for u in inst.values():
        u.pop('_v'); lista.append(u)
    guardar('co', {'pais': 'Colombia', 'fuente': 'SNIES, Ministerio de Educación Nacional de Colombia', 'fuente_url': 'https://www.datos.gov.co/d/upr9-nkiz',
                   'fecha': datetime.date.today().isoformat(), 'nota': 'Cada programa aparece con el título oficial que otorga.', 'instituciones': lista})


# ------------------------------------------------------------------------------------------------ Chile
NIVEL_CL = {'Profesional Con Licenciatura': 'Profesional con licenciatura', 'Profesional Sin Licenciatura': 'Profesional', 'Técnico de Nivel Superior': 'Técnico de nivel superior',
            'Licenciatura No Conducente a Título': 'Licenciatura', 'Bachillerato, Ciclo Inicial o Plan Común': 'Bachillerato y plan común', 'Magister': 'Magíster',
            'Doctorado': 'Doctorado', 'Especialidad Médica U Odontológica': 'Especialidad médica u odontológica', 'Diplomado (desde un semestre)': 'Diplomado', 'Postítulo': 'Postítulo'}
IES_CL = {'Universidades': 'Universidad', 'Institutos Profesionales': 'Instituto profesional', 'Centros de Formación Técnica': 'Centro de formación técnica', 'FFAA': 'Institución de las Fuerzas Armadas'}
REG_CL = {"Lib. Gral. B. O'Higgins": "O'Higgins", 'Metropolitana': 'Región Metropolitana', 'Aysén': 'Aysén'}


def chile():
    # APAGADO el 23/12/2026 (decisión de Adrian): la oferta académica del SIES (mifuturo.cl) tiene licencia no comercial (CC BY-NC)
    # o sin licencia clara, y las webs de AURZANE llevan anuncios. No se vuelve a descargar. Chile sale ahora del DEMRE (CC BY):
    # univ/chile_cifras.py (univ-nacionales.yml) → univ/data/chile_oferta.json, y univ/data/chile_instituciones.json.
    log('Chile: el SIES no se usa (licencia no comercial); ver univ/chile_cifras.py')
    return
    import openpyxl
    html = get('https://www.mifuturo.cl/bases-de-datos-de-oferta-academica/')
    urls = re.findall(r'https?://(?:www\.)?mifuturo\.cl/wp-content/uploads/[^"\'\s]*Oferta_Academica_\d{4}_SIES[^"\'\s]*\.xlsx', html)
    if not urls: raise RuntimeError('No encuentro la base de oferta académica en mifuturo.cl')
    url = sorted(urls, key=lambda u: re.search(r'Oferta_Academica_(\d{4})', u).group(1))[-1]
    anio = re.search(r'Oferta_Academica_(\d{4})', url).group(1)
    log('  base', anio, url)
    ws = openpyxl.load_workbook(io.BytesIO(get(url, binario=True)), read_only=True).worksheets[0]
    filas = ws.iter_rows(values_only=True)
    cab = [limpio(x) for x in next(filas)]
    I = {k: cab.index(k) for k in cab}
    def v(f, k): return f[I[k]] if k in I and I[k] < len(f) else None
    inst, n_f = collections.OrderedDict(), 0
    for f in filas:
        if not f or not v(f, 'Nombre IES'): continue
        if not str(v(f, 'Vigencia') or '').startswith('Vigente con estudiantes nuevos'): continue
        if v(f, 'Nivel Carrera') in ('Diplomado (desde un semestre)', 'Postítulo'): continue   # formación continua: no son carreras
        n_f += 1
        cod = str(v(f, 'Código IES'))
        u = inst.get(cod)
        if not u:
            t3 = str(v(f, 'Tipo Institución 3') or '')
            tipo = 'pública' if re.search(r'Estatal|FFAA', t3) else 'privada'
            u = inst[cod] = {'cod': cod, 'nombre': acentuar(cap(limpio(v(f, 'Nombre IES')))), 'tipo': tipo, 'tipo_ies': IES_CL.get(v(f, 'Tipo Institución 1'), 'Institución de educación superior'),
                             'ciudad': '', 'region': '', 'web': '', 'extra': {'cod': cod, 'cruch': 'CRUCH' in t3}, 'carreras': [], '_v': {}, '_c': collections.Counter(), '_r': collections.Counter()}
        comuna = acentuar(cap(limpio(v(f, 'Comuna Sede'))))
        region = REG_CL.get(limpio(v(f, 'Región Sede')), limpio(v(f, 'Región Sede')))
        peso = 50 if 'CASA CENTRAL' in str(v(f, 'Nombre Sede') or '').upper() else 1
        u['_c'][comuna] += peso; u['_r'][region] += peso
        nom = acentuar(cap(limpio(v(f, 'Nombre Carrera'))))
        grupo = NIVEL_CL.get(limpio(v(f, 'Nivel Carrera')), limpio(v(f, 'Nivel Carrera')) or 'Otros')
        clave = (nrm(nom), grupo)
        mod = limpio(v(f, 'Modalidad')); jor = limpio(v(f, 'Jornada'))
        modj = mod if mod != 'Presencial' or not jor else f'{mod} {jor.lower()}'
        aran = v(f, 'Arancel Anual')   # solo importes en pesos; la fuente marca con «Formato Valor» los que vienen en otra unidad
        aran = int(aran) if isinstance(aran, (int, float)) and aran >= 50000 and 'Pesos' in str(v(f, 'Formato Valor') or '') else 0
        dur = v(f, 'Duración Total'); dur = int(dur) if isinstance(dur, (int, float)) and dur > 0 else 0
        x = u['_v'].get(clave)
        if x:
            if comuna and comuna not in x['sedes']: x['sedes'].append(comuna)
            if modj and modj not in x['mod']: x['mod'].append(modj)
            if aran: x['_a'].append(aran)
            if dur: x['_d'].append(dur)
            continue
        acred = str(v(f, 'Acreditación Carrera o Programa') or '') == 'Acreditada'
        x = {'n': nom, 'grupo': grupo, 'area': arreglar(limpio(v(f, 'Área Carrera Genérica'))), 'mod': [modj] if modj else [], 'sedes': [comuna] if comuna else [],
             'titulo': acentuar(cap(limpio(v(f, 'Nombre Título')))), 'acreditada': acred, '_a': [aran] if aran else [], '_d': [dur] if dur else []}
        u['_v'][clave] = x; u['carreras'].append(x)
    lista = []
    for u in inst.values():
        u['ciudad'] = u.pop('_c').most_common(1)[0][0] if u['carreras'] else ''
        u['region'] = u.pop('_r').most_common(1)[0][0] if u['carreras'] else ''
        u.pop('_v')
        for x in u['carreras']:
            a, d = sorted(set(x.pop('_a'))), sorted(set(x.pop('_d')))
            partes = []
            if d: partes.append((f'{d[0]} semestre' + ('s' if d[0] > 1 else '')) if len(d) == 1 else f'{d[0]}-{d[-1]} semestres')
            if a: partes.append(f'arancel {anio}: ' + ('$' + f'{a[0]:,}'.replace(',', '.') if len(a) == 1 else 'desde $' + f'{a[0]:,}'.replace(',', '.')) + ' al año')
            if x.pop('acreditada'): partes.append('acreditada')
            x['cred'] = ' · '.join(partes)
            if not x['titulo'] or nrm(x['titulo']) == nrm(x['n']) or re.search(r'no otorga|sin informacion|^titulo$', nrm(x['titulo'])): x.pop('titulo')
        lista.append(u)
    log(f'  {n_f} filas vigentes con estudiantes nuevos')
    guardar('cl', {'pais': 'Chile', 'fuente': f'SIES, Subsecretaría de Educación Superior de Chile (oferta académica {anio})', 'fuente_url': 'https://www.mifuturo.cl/bases-de-datos-de-oferta-academica/',
                   'fecha': datetime.date.today().isoformat(), 'nota': f'Oferta vigente con admisión de estudiantes nuevos en {anio}; aranceles en pesos chilenos.', 'instituciones': lista})



# ------------------------------------------------------------------------------------------------ Perú
NIVEL_PE = {'CARRERA PROFESIONAL': 'Pregrado universitario', 'MAESTRÍA': 'Maestría', 'DOCTORADO': 'Doctorado', 'SEGUNDA ESPECIALIDAD': 'Segunda especialidad'}


def csv_pe(u):
    import csv
    b = get(u, binario=True)
    for enc in ('utf-8-sig', 'latin-1'):
        try: t = b.decode(enc); break
        except Exception: pass
    return list(csv.DictReader(io.StringIO(t), delimiter='|'))


def peru():
    log('Perú: SUNEDU (datosabiertos.gob.pe)')
    base = 'https://www.datosabiertos.gob.pe/api/3/action/package_show?id='
    def recurso(pk, pat):
        r = json.loads(get(base + pk))['result'][0]['resources']
        return next(x['url'] for x in r if x.get('format', '').lower() == 'csv' and re.search(pat, x.get('name', ''), re.I))
    lic = csv_pe(recurso('sunedu-licenciamiento-institucional', 'licenciamiento'))
    prog = csv_pe(recurso('sunedu-programas-acad%C3%A9micos', 'programas'))
    corte = (prog[0].get('FECHA_CORTE') or lic[0].get('FECHA_CORTE') or '') if prog else ''
    log(f'  {len(lic)} universidades en el registro de licenciamiento · {len(prog)} programas por local · corte {corte}')
    inst = collections.OrderedDict()
    for r in lic:
        cod = limpio(r.get('CODIGO_ENTIDAD')); est = limpio(r.get('ESTADO_LICENCIAMIENTO')).upper()
        if not cod: continue
        extra = {'cod': cod}
        if 'OTORGADA' in est:
            fin = limpio(r.get('FECHA_FIN_LICENCIAMIENTO'))
            extra['acreditacion'] = f'Licenciada por SUNEDU ({limpio(r.get("PERIODO_LICENCIAMIENTO"))} años' + (f', hasta {int(fin[6:8])}/{int(fin[4:6])}/{fin[:4]})' if re.match(r'^\d{8}$', fin) else ')')
        elif 'DENEGADA' in est:
            extra['acreditacion'] = 'Licencia denegada por SUNEDU: no puede admitir nuevos estudiantes y está en proceso de cese'
        else:
            extra['acreditacion'] = 'Sin licencia de SUNEDU'
        inst[cod] = {'cod': cod, 'nombre': acentuar(cap(r.get('NOMBRE'))), 'tipo': 'pública' if 'PÚBLIC' in limpio(r.get('TIPO_GESTION')).upper() else 'privada',
                     'tipo_ies': 'Universidad' if 'UNIVERSIDAD' in limpio(r.get('NOMBRE')).upper() else 'Escuela de posgrado' if 'POSGRADO' in limpio(r.get('NOMBRE')).upper() else 'Institución universitaria',
                     'ciudad': acentuar(cap(r.get('PROVINCIA'))), 'region': acentuar(cap(r.get('DEPARTAMENTO'))), 'web': '', 'extra': extra, 'carreras': [], '_v': {}}
    for p in prog:
        u = inst.get(limpio(p.get('CODIGO_ENTIDAD')))
        if not u: continue
        nom = acentuar(cap(p.get('DENOMINACION_PROGRAMA')))
        if not nom: continue
        grupo = NIVEL_PE.get(limpio(p.get('NIVEL_ACADEMICO')).upper(), cap(p.get('NIVEL_ACADEMICO')) or 'Otros')
        sede = acentuar(cap(p.get('PROVINCIA_LOCAL') or p.get('PROVINCIA_FILIAL')))
        clave = (nrm(nom), grupo)
        x = u['_v'].get(clave)
        if x:
            if sede and sede not in x['sedes']: x['sedes'].append(sede)
            continue
        area = limpio(p.get('NOMBRE_CLASE_PROGRAMA_N2'))
        x = {'n': nom, 'grupo': grupo, 'area': '' if area.upper() == 'NINGUNO' else acentuar(cap(area)), 'mod': [], 'sedes': [sede] if sede else [], 'cred': ''}
        u['_v'][clave] = x; u['carreras'].append(x)
    for u in inst.values(): u.pop('_v')
    fc = f'{int(corte[6:8])}/{int(corte[4:6])}/{corte[:4]}' if re.match(r'^\d{8}$', corte) else ''
    guardar('pe', {'pais': 'Perú', 'fuente': 'SUNEDU, Superintendencia Nacional de Educación Superior Universitaria del Perú', 'fuente_url': 'https://www.datosabiertos.gob.pe/dataset/sunedu-programas-acad%C3%A9micos',
                   'fecha': datetime.date.today().isoformat(), 'nota': 'Programas autorizados de las universidades licenciadas' + (f' (datos al {fc})' if fc else '') + '; también figuran las universidades con licencia denegada.',
                   'instituciones': list(inst.values())})


# ------------------------------------------------------------------------------------------------ Brasil
GRAU_BR = {'1': 'Bacharelado', '2': 'Licenciatura', '3': 'Tecnólogo', '4': 'Bacharelado e licenciatura'}
ORG_BR = {'1': 'Universidade', '2': 'Centro universitário', '3': 'Faculdade', '4': 'Instituto federal', '5': 'Centro federal de educação tecnológica'}


GRAU_CAPES = {'MESTRADO': 'Mestrado', 'DOUTORADO': 'Doutorado', 'MESTRADO PROFISSIONAL': 'Mestrado profissional', 'DOUTORADO PROFISSIONAL': 'Doutorado profissional'}


def capes():
    """Cursos de pós-graduação stricto sensu en funcionamiento, del portal de datos abiertos de la CAPES (CKAN): el año más reciente."""
    import csv
    api = 'https://dadosabertos.capes.gov.br/api/3/action/package_search?rows=50&q=' + urllib.parse.quote('cursos pos-graduacao stricto sensu')
    paquetes = json.loads(get(api))['result']['results']
    recursos = []
    for pk in paquetes:
        if 'curso' not in (pk.get('name') or '') or 'stricto' not in (pk.get('name') or ''): continue
        for r in pk.get('resources', []):
            if (r.get('format') or '').upper() == 'CSV' or (r.get('url') or '').lower().endswith('.csv'):
                anio = max([int(x) for x in re.findall(r'20\d\d', (r.get('name') or '') + ' ' + (r.get('url') or ''))] or [0])
                recursos.append((anio, r['url']))
    if not recursos: raise RuntimeError('sin recursos CSV de cursos stricto sensu')
    anio, url = max(recursos)
    log('  CAPES', anio, url)
    filas = csv.DictReader(io.StringIO(get(url, binario=True).decode('latin-1')), delimiter=';')
    for r in filas:
        r = {k.strip().upper(): (v or '').strip() for k, v in r.items() if k}
        cod = r.get('CD_ENTIDADE_EMEC') or ''
        grau = GRAU_CAPES.get((r.get('NM_GRAU_CURSO') or r.get('NM_GRAU_PROGRAMA') or '').upper())
        sit = (r.get('DS_SITUACAO_CURSO') or r.get('NM_SITUACAO_CURSO') or 'EM FUNCIONAMENTO').upper()
        nom = cap(r.get('NM_CURSO') or r.get('NM_PROGRAMA_IES') or '')
        if not cod or not grau or not nom or 'FUNCIONAMENTO' not in sit: continue
        yield cod, nom, grau, limpio(r.get('NM_GRANDE_AREA_CONHECIMENTO') or ''), cap(r.get('NM_MUNICIPIO_PROGRAMA_IES') or '')


def brasil():
    import zipfile, csv, subprocess, tempfile
    log('Brasil: Censo da Educação Superior (INEP)')
    # el servidor del INEP no envía el certificado intermedio: se completa la cadena con el de GlobalSign (sin desactivar la verificación)
    d = tempfile.mkdtemp()
    subprocess.run(f'curl -sS http://secure.globalsign.com/cacert/rnpicpedugr46ovtlsca2025.crt -o {d}/i.der && openssl x509 -inform DER -in {d}/i.der -out {d}/i.pem && '
                   f'cat /etc/ssl/certs/ca-certificates.crt {d}/i.pem > {d}/ca.pem', shell=True, check=True)
    zp, anio = None, ''
    for a in range(datetime.date.today().year - 1, datetime.date.today().year - 4, -1):
        for intento in range(4):
            r = subprocess.run(['curl', '-sSfL', '--retry', '3', '--cacert', f'{d}/ca.pem', '--max-time', '900', '-o', f'{d}/m.zip',
                                f'https://download.inep.gov.br/microdados/microdados_censo_da_educacao_superior_{a}.zip'], capture_output=True, text=True)
            if r.returncode == 0 and zipfile.is_zipfile(f'{d}/m.zip'): zp, anio = f'{d}/m.zip', str(a); break
            log('  ', a, 'intento', intento + 1, r.stderr.strip()[:150]); time.sleep(10)
        if zp: break
    if not zp: raise RuntimeError('INEP no responde')
    z = zipfile.ZipFile(zp)
    nombres = z.namelist(); log('  censo', anio, '·', [n for n in nombres if n.lower().endswith('.csv')])
    def tabla(pat):
        n = next(x for x in nombres if re.search(pat, x, re.I) and x.lower().endswith('.csv'))
        return csv.DictReader(io.TextIOWrapper(z.open(n), encoding='latin-1'), delimiter=';')
    inst = collections.OrderedDict()
    for r in tabla(r'_IES_\d{4}\.csv$|IES_\d{4}'):
        cod = r.get('CO_IES'); nom = limpio(r.get('NO_IES'))
        if not cod or not nom: continue
        cat = r.get('TP_CATEGORIA_ADMINISTRATIVA') or ''
        inst[cod] = {'cod': cod, 'nombre': cap(nom), 'tipo': 'pública' if cat in ('1', '2', '3', '7') else 'privada',
                     'tipo_ies': ORG_BR.get(r.get('TP_ORGANIZACAO_ACADEMICA') or '', 'Instituição de ensino superior'),
                     'ciudad': cap(r.get('NO_MUNICIPIO_IES') or ''), 'region': limpio(r.get('SG_UF_IES') or r.get('NO_UF_IES') or ''), 'web': '',
                     'extra': {'cod': cod, 'acronimo': limpio(r.get('SG_IES'))}, 'carreras': [], '_v': {},
                     'cifras': {'vagas': 0, 'inscritos': 0, 'ingressantes': 0, 'matriculas': 0, 'concluintes': 0}}
    n_c = 0
    for r in tabla(r'CADASTRO_CURSOS'):
        u = inst.get(r.get('CO_IES'))
        if not u or r.get('TP_SITUACAO', '1') not in ('1', ''): continue   # 1 = em atividade
        n_c += 1
        # 21/12/2026: cifras del censo por institución y por curso (plazas, inscritos, ingresantes, matriculados y titulados)
        def q(*ks):
            for k in ks:
                v = (r.get(k) or '').strip()
                if v.isdigit(): return int(v)
            return 0
        cif = {'vagas': q('QT_VG_TOTAL', 'QT_VAGA_TOTAL'), 'inscritos': q('QT_INSCRITO_TOTAL'), 'ingressantes': q('QT_ING', 'QT_INGRESSANTE'),
               'matriculas': q('QT_MAT', 'QT_MATRICULA'), 'concluintes': q('QT_CONC', 'QT_CONCLUINTE')}
        for k_, v_ in cif.items(): u['cifras'][k_] += v_
        nom = cap(r.get('NO_CURSO') or '')
        if not nom: continue
        grupo = GRAU_BR.get(r.get('TP_GRAU_ACADEMICO') or '', 'Graduação')
        sede = cap(r.get('NO_MUNICIPIO') or '')
        mod = 'A distancia' if r.get('TP_MODALIDADE_ENSINO') == '2' else 'Presencial'
        clave = (nrm(nom), grupo)
        x = u['_v'].get(clave)
        if x:
            if sede and sede not in x['sedes'] and len(x['sedes']) < 30: x['sedes'].append(sede)
            if mod not in x['mod']: x['mod'].append(mod)
            x['mat'] = x.get('mat', 0) + cif['matriculas']; x['conc'] = x.get('conc', 0) + cif['concluintes']
            continue
        x = {'n': nom, 'grupo': grupo, 'area': limpio(r.get('NO_CINE_AREA_GERAL') or ''), 'mod': [mod], 'sedes': [sede] if sede else [], 'cred': '',
             'mat': cif['matriculas'], 'conc': cif['concluintes']}
        u['_v'][clave] = x; u['carreras'].append(x)
    # posgrado stricto sensu (mestrado y doutorado) de la CAPES, unido por el código e-MEC de cada institución (02/12/2026)
    try:
        n_p = 0
        for cod, nom, grau, area, muni in capes():
            u = inst.get(cod)
            if not u: continue
            clave = (nrm(nom), grau)
            x = u['_v'].get(clave)
            if x:
                if muni and muni not in x['sedes'] and len(x['sedes']) < 30: x['sedes'].append(muni)
                continue
            x = {'n': nom, 'grupo': grau, 'area': area, 'mod': ['Presencial'], 'sedes': [muni] if muni else [], 'cred': ''}
            u['_v'][clave] = x; u['carreras'].append(x); n_p += 1
        log(f'  CAPES: {n_p} cursos de mestrado y doutorado')
    except Exception as e:
        log('::warning::CAPES no disponible, se sigue solo con graduação:', e)
    lista = []
    for u in inst.values():
        u.pop('_v')
        if not any(u['cifras'].values()): u.pop('cifras')
        if u['carreras']: lista.append(u)
    log(f'  {n_c} cursos en actividad · con cifras del censo: {sum(1 for u in lista if u.get("cifras"))}')
    guardar('br', {'pais': 'Brasil', 'fuente': f'INEP, Censo da Educação Superior {anio} (Ministério da Educação do Brasil)', 'fuente_url': 'https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/censo-da-educacao-superior',
                   'fecha': datetime.date.today().isoformat(), 'nota': f'Cursos de graduación en actividad en el censo {anio}; los nombres aparecen en portugués, como en la fuente oficial.', 'instituciones': lista})

# ------------------------------------------------------------------------------------------------ Argentina
# El buscador oficial de títulos (SIU-Toba) no tiene descarga: se consulta institución por institución y página a página,
# con una sesión propia, igual que haría una persona. Un título puede figurar varias veces (resoluciones antiguas y nuevas):
# se cuenta una vez por carrera, nivel y modalidad.
NIVEL_AR = {'G': 'Grado', 'E': 'Pregrado universitario', 'P': 'Posgrado'}


def argentina():
    import http.cookiejar, html as _h
    log('Argentina: base de títulos oficiales (DNGU, sipes.siu.edu.ar)')
    cj = http.cookiejar.CookieJar(); op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj)); op.addheaders = list(UA.items())
    B = 'https://sipes.siu.edu.ar'
    def abrir(url, datos=None):
        for i in range(5):
            try: return op.open(url, urllib.parse.urlencode(datos).encode() if datos else None, timeout=90).read().decode('latin-1')
            except Exception as e: log('  reintento', i + 1, e); time.sleep(5 * (i + 1))
        raise RuntimeError('SIPES no responde')
    def estado(t):
        return re.search(r"action='([^']+)'", t).group(1).replace('&amp;', '&'), dict(re.findall(r"<input name='([^']+)' id='[^']*' type='hidden' value='([^']*)'", t))
    def filas(t):
        out = []
        for f in re.findall(r'<tr[^>]*>([\s\S]*?)</tr>', t):
            c = [_h.unescape(limpio(re.sub(r'<[^>]+>', ' ', x))) for x in re.findall(r'<td[^>]*>([\s\S]*?)</td>', f)]
            if len(c) >= 6 and c[0] != 'Institución' and c[5] in ('Grado', 'Pregrado', 'Posgrado'): out.append(c)
        return out
    t = abrir(B + '/buscar_titulos_form.php')
    sel = re.search(r"<select name='ef_form_2822_filtro_buscadorcod_institucion'[^>]*>([\s\S]*?)</select>", t).group(1)
    insts = [(v, _h.unescape(n).strip()) for v, n in re.findall(r"<option[^>]*value='([^']*)'[^>]*>([^<]*)", sel) if v != 'nopar']
    log(f'  {len(insts)} instituciones universitarias')
    salida = []
    for cod, nombre in insts:
        act, oc = estado(t)
        d = dict(oc, form_2822_filtro_buscador='filtrar', ef_form_2822_filtro_buscadorcod_institucion=cod,
                 ef_form_2822_filtro_buscadorcod_modalidad='nopar', ef_form_2822_filtro_buscadorcod_nivel='nopar')
        t = abrir(B + act, d)
        todas, vistas, pag = [], set(), 1
        while True:
            fs = filas(t)
            nuevas = [f for f in fs if tuple(f) not in vistas]
            if not nuevas: break
            for f in nuevas: vistas.add(tuple(f))
            todas += nuevas
            if not re.search(r'P[áa&aacute;]+gina Siguiente|Página Siguiente', t) or pag > 400: break
            pag += 1
            act, oc = estado(t)
            t = abrir(B + act, dict(oc, cuadro_2823_cuadro_buscador='cambiar_pagina', cuadro_2823_cuadro_buscador__pagina_actual=str(pag)))
        carreras, idx = [], {}
        # el mismo título aparece a veces sin carrera (resoluciones antiguas): se le pone la carrera con la que figura en otra fila
        base_t = lambda x: re.sub(r'/(A|AS|ES)\b', '', x.upper()).strip()
        car_de = {}
        for f in todas:
            if f[2] and f[2].strip() and f[2] != '\xa0': car_de.setdefault((base_t(f[1]), f[5]), f[2])
        for f in todas:
            titulo, carrera, modal, nivel = f[1], f[2], f[4], f[5]
            if not (carrera and carrera.strip() and carrera != '\xa0'): carrera = car_de.get((base_t(titulo), nivel), '')
            nom = carrera if carrera else titulo
            nom = acentuar(cap(re.sub(r'\s*-\s*modalidad a distancia\s*-?\s*$', '', nom, flags=re.I)))
            grupo = {'Grado': 'Grado', 'Pregrado': 'Pregrado universitario'}.get(nivel)
            # título intermedio (técnico o analista) de una carrera de grado: se muestra con el nombre de su propio título
            if grupo == 'Pregrado universitario' and carrera and nrm(base_t(titulo)) != nrm(base_t(carrera)):
                nom = acentuar(cap(re.sub(r'\s*-\s*modalidad a distancia\s*-?\s*$', '', re.sub(r'/(a|as|es)\b', '', titulo, flags=re.I), flags=re.I)))
            if not grupo:
                tt = titulo.upper()
                grupo = 'Doctorado' if tt.startswith('DOCTOR') else 'Maestría' if tt.startswith(('MAGISTER', 'MAGÍSTER', 'MAESTR')) else 'Especialización' if tt.startswith('ESPECIALISTA') else 'Posgrado'
            mod = {'A DISTANCIA': ['A distancia'], 'PRESENCIAL': ['Presencial'], 'PRESENCIAL Y A DISTANCIA': ['Presencial', 'A distancia']}.get(modal.upper(), [])
            clave = (nrm(nom), grupo)
            if clave in idx:
                for m in mod:
                    if m not in idx[clave]['mod']: idx[clave]['mod'].append(m)
                continue
            x = {'n': nom, 'grupo': grupo, 'area': '', 'mod': mod, 'sedes': [], 'cred': '', 'titulo': acentuar(cap(titulo))}
            idx[clave] = x; carreras.append(x)
        nl = nombre.lower()
        tipo_ies = 'Universidad' if nl.startswith('universidad') or ' universidad' in nl else 'Instituto universitario' if nl.startswith('instituto universitario') else 'Institución universitaria'
        tipo = 'pública' if re.search(r'\b(Nacional|Provincial)\b', nombre) else ''   # las nacionales y provinciales son públicas; el resto, sin dato en la fuente
        salida.append({'cod': cod, 'nombre': nombre, 'tipo': tipo, 'tipo_ies': tipo_ies, 'ciudad': '', 'region': '', 'web': '', 'extra': {'cod': cod}, 'carreras': carreras})
        log(f'  {nombre}: {len(carreras)} carreras y títulos ({len(todas)} registros)')
    guardar('ar', {'pais': 'Argentina', 'fuente': 'Dirección Nacional de Gestión Universitaria, Ministerio de Capital Humano de Argentina',
                   'fuente_url': 'https://sipes.siu.edu.ar/buscar_titulos.php', 'fecha': datetime.date.today().isoformat(),
                   'nota': 'Títulos universitarios oficiales con validez nacional (grado, pregrado y posgrado), según la base pública de títulos del Ministerio.',
                   'instituciones': salida})


# ------------------------------------------------------------------------------------------------ México
NIVEL_MX = {'LICENCIATURA UNIVERSITARIA Y TECNOLÓGICA': 'Licenciatura', 'LICENCIATURA EN EDUCACIÓN NORMAL': 'Licenciatura en educación normal',
            'TÉCNICO SUPERIOR': 'Técnico superior universitario', 'ESPECIALIDAD': 'Especialización', 'MAESTRÍA': 'Maestría', 'DOCTORADO': 'Doctorado'}
MOD_MX = {'ESCOLARIZADA': 'Presencial', 'NO ESCOLARIZADA': 'A distancia', 'MIXTA': 'Mixta'}


def mexico():
    log('México: ANUIES, Anuario Estadístico de la Población Escolar en Educación Superior')
    U = 'https://anuario.anuies.mx/'
    def consulta(ciclo, pag, tam):
        d = [('action', 'consulta'), ('ciclo', ciclo), ('vars[]', 'MATRÍCULA'), ('desagSexo', '0'), ('desagDiscapacidad', '0'), ('desagEdad', '0'), ('desagHLI', '0'),
             ('desagProcedencia', '0'), ('niProcedencia[]', ''), ('includeEnts', '1'), ('entMode', 'all'), ('includeMuns', '1'), ('munMode', 'all'),
             ('includeSos', '1'), ('sosVals', '["PARTICULAR","PÚBLICO"]'), ('includeAnuies', '0'), ('includeSub', '0'), ('subMode', 'all'),
             ('includeInstitucion', '1'), ('includeEscuela', '1'), ('includeNivel', '1'), ('includeModalidad', '1'), ('includePrograma', '1'),
             ('includeStem', '0'), ('includeCampoAmplio', '1'), ('includeCampoEspecifico', '0'), ('includeCampoDetallado', '0'), ('includeCampoUnitario', '0'),
             ('pageSize', str(tam)), ('page', str(pag)), ('maxRows', str(tam))]
        for i in range(5):
            try:
                req = urllib.request.Request(U, data=urllib.parse.urlencode(d).encode(), headers=dict(UA, **{'Content-Type': 'application/x-www-form-urlencoded'}))
                j = json.loads(urllib.request.urlopen(req, timeout=240).read().decode('utf-8-sig'))
                if not j.get('ok'): raise RuntimeError(j.get('error') or 'respuesta sin datos')
                return j
            except Exception as e: log('  reintento', i + 1, e); time.sleep(10 * (i + 1))
        raise RuntimeError('ANUIES no responde')
    pagina = urllib.request.urlopen(urllib.request.Request(U, headers=UA), timeout=120).read().decode('utf-8', 'replace')
    ciclo = (re.findall(r'<option[^>]*value="(\d{4}-\d{4})"', pagina) or ['2025-2026'])[0]
    filas, pag = [], 1
    while True:
        j = consulta(ciclo, pag, 5000)
        filas += j.get('rows') or []
        if not (j.get('meta') or {}).get('hasMore') or pag > 60: break
        pag += 1
    log(f'  ciclo {ciclo}: {len(filas)} programas por escuela o campus')
    inst = collections.OrderedDict()
    for r in filas:
        nom_i = limpio(r.get('NOMBRE_INSTITUCION')); car = limpio(r.get('CARRERA'))
        if not nom_i or not car: continue
        mun = acentuar(cap(r.get('MUNICIPIO_CORREGIDO') or '')); ent = acentuar(cap(r.get('ENTIDAD') or ''))
        u = inst.get(nom_i)
        if not u:
            u = inst[nom_i] = {'cod': re.sub(r'[^a-z0-9]+', '-', nrm(nom_i))[:60], 'nombre': acentuar(cap(nom_i)),
                               'tipo': 'pública' if 'PÚBLIC' in limpio(r.get('SOSTENIMIENTO')).upper() else 'privada',
                               'tipo_ies': 'Universidad' if 'UNIVERSIDAD' in nom_i.upper() else 'Instituto tecnológico' if 'TECNOL' in nom_i.upper() else 'Escuela normal' if 'NORMAL' in nom_i.upper() else 'Institución de educación superior',
                               'ciudad': '', 'region': '', 'web': '', 'extra': {}, 'carreras': [], '_v': {}, '_m': collections.Counter()}
        _mt = int(r.get('MAT_TOTAL') or 0)
        u['_m'][(mun, ent)] += _mt + 1
        u.setdefault('cifras', {'matriculas': 0})['matriculas'] += _mt   # 21/12/2026: matrícula del anuario, por institución y por programa
        grupo = NIVEL_MX.get(limpio(r.get('NIVEL')).upper(), cap(r.get('NIVEL')) or 'Otros')
        nom = acentuar(cap(car)); clave = (nrm(nom), grupo)
        mod = MOD_MX.get(limpio(r.get('MODALIDAD')).upper(), cap(r.get('MODALIDAD')))
        x = u['_v'].get(clave)
        if not x:
            x = {'n': nom, 'grupo': grupo, 'area': acentuar(cap(r.get('CAMPO_AMPLIO') or '')), 'mod': [], 'sedes': [], 'cred': '', 'mat': 0}
            u['_v'][clave] = x; u['carreras'].append(x)
        x['mat'] = x.get('mat', 0) + _mt
        if mod and mod not in x['mod']: x['mod'].append(mod)
        if mun and mun not in x['sedes']: x['sedes'].append(mun)
    for u in inst.values():
        (u['ciudad'], u['region']), _ = u['_m'].most_common(1)[0] if u['_m'] else (('', ''), 0)
        u.pop('_v'); u.pop('_m')
    guardar('mx', {'pais': 'México', 'fuente': 'ANUIES, Anuario Estadístico de la Población Escolar en Educación Superior (datos de la SEP)',
                   'fuente_url': 'https://anuario.anuies.mx/', 'fecha': datetime.date.today().isoformat(),
                   'nota': f'Programas con estudiantes inscritos en el ciclo {ciclo}, por escuela o campus.', 'instituciones': list(inst.values())})


# ------------------------------------------------------------------------------------------------ Ecuador
# Registro de oferta vigente del CES (grado y posgrado), depurado y publicado en Zenodo con licencia CC BY 4.0 (02/12/2026).
# Sustituye a la petición al CES, que no da acceso. Si sale una versión nueva del registro, Zenodo la sirve en el mismo registro.
ZENODO_EC = 'https://zenodo.org/api/records/19013027'
NIVEL_EC = {'TERCER NIVEL DE GRADO': 'Grado', 'GRADO': 'Grado', 'TECNOLÓGICO SUPERIOR': 'Técnico y tecnológico superior',
            'TECNOLÓGICO SUPERIOR UNIVERSITARIO': 'Técnico y tecnológico superior', 'TÉCNICO SUPERIOR': 'Técnico y tecnológico superior', 'ESPECIALIZACIÓN': 'Especialización',
            'ESPECIALIZACIÓN EN EL CAMPO DE LA SALUD': 'Especialidad médica u odontológica', 'DOCTORADO': 'Doctorado'}
MOD_EC = {'PRESENCIAL': 'Presencial', 'EN LÍNEA': 'En línea', 'HÍBRIDA': 'Híbrida', 'SEMIPRESENCIAL': 'Semipresencial'}


def ecuador():
    import openpyxl
    z = json.loads(get(ZENODO_EC))
    f = next(x for x in z['files'] if x['key'].lower().endswith('.xlsx'))
    wb = openpyxl.load_workbook(io.BytesIO(get(f['links']['self'], binario=True)), read_only=True)
    ws = wb['BASE MAESTRA DEPURADA'] if 'BASE MAESTRA DEPURADA' in wb.sheetnames else wb['BASE MAESTRA']
    filas = ws.iter_rows(values_only=True); cab = [limpio(c) for c in next(filas)]
    inst = {}
    for t in filas:
        r = {cab[i]: t[i] for i in range(min(len(cab), len(t)))}
        cod, car = limpio(r.get('CÓDIGO IES')), limpio(r.get('PROGRAMA/CARRERA'))
        if not cod or not car: continue
        nom_i = limpio(r.get('INSTITUCIÓN'))
        u = inst.get(cod)
        if not u:
            k = nrm(nom_i)
            tipo_ies = ('Escuela politécnica' if 'politecnica' in k and not k.startswith('universidad') else 'Universidad' if k.startswith('universidad') or ' universidad' in k
                        else 'Conservatorio' if 'conservatorio' in k else 'Instituto superior' if 'instituto' in k else 'Institución de educación superior')
            fin = limpio(r.get('FINANCIAMIENTO')).upper()
            u = inst[cod] = {'cod': cod, 'nombre': acentuar(cap(nom_i)), 'tipo': 'pública' if fin.startswith('PÚBLICA') else 'privada', 'tipo_ies': tipo_ies,
                             'ciudad': '', 'region': '', 'web': '', 'extra': {}, 'carreras': [], '_v': {}, '_m': collections.Counter()}
            sig = limpio(r.get('SIGLAS'))
            if sig: u['extra']['siglas'] = sig
            acr = limpio(r.get('ACREDITACIÓN'))
            if acr: u['extra']['acreditacion'] = cap(acr)
        canton, prov = cap(r.get('CANTÓN')), cap(r.get('PROVINCIA'))
        if canton: u['_m'][(canton, prov)] += 3 if 'MATRIZ' in limpio(r.get('LUGAR EJECUCIÓN')).upper() else 1
        tp = limpio(r.get('TIPO PROGRAMA')).upper()
        grupo = 'Maestría' if tp.startswith('MAESTR') else NIVEL_EC.get(tp) or ('Grado' if limpio(r.get('NIVEL FORMATIVO')).upper() == 'GRADO' else 'Otros')
        nom = acentuar(cap(car)); clave = (nrm(nom), grupo)
        x = u['_v'].get(clave)
        if not x:
            x = {'n': nom, 'grupo': grupo, 'area': acentuar(cap(r.get('CAMPO AMPLIO') or '')), 'mod': [], 'sedes': [], 'cred': '', 'titulo': acentuar(cap(r.get('TÍTULO OTORGA') or ''))}
            u['_v'][clave] = x; u['carreras'].append(x)
        mod = MOD_EC.get(limpio(r.get('MODALIDAD')).upper(), cap(r.get('MODALIDAD')))
        if mod and mod not in x['mod']: x['mod'].append(mod)
        if canton and canton not in x['sedes']: x['sedes'].append(canton)
    for u in inst.values():
        (u['ciudad'], u['region']), _ = u['_m'].most_common(1)[0] if u['_m'] else (('', ''), 0)
        u.pop('_v'); u.pop('_m')
    n_pos = sum(1 for u in inst.values() for c in u['carreras'] if c['grupo'] in ('Maestría', 'Especialización', 'Especialidad médica u odontológica', 'Doctorado'))
    log(f'ec: {n_pos} posgrados')
    guardar('ec', {'pais': 'Ecuador', 'fuente': 'Consejo de Educación Superior (CES), registro de oferta académica vigente (base depurada publicada en Zenodo, CC BY 4.0)',
                   'fuente_url': 'https://doi.org/10.5281/zenodo.19013027', 'fecha': datetime.date.today().isoformat(),
                   'nota': 'Carreras y programas de grado y posgrado aprobados por el CES, por institución, con modalidad y cantón donde se imparten.',
                   'modo': 'anadir',   # en las fichas que ya existen se añade lo que falta (sobre todo posgrados) sin quitar lo que ya tenían
                   'instituciones': list(inst.values())})


# ------------------------------------------------------------------------------------------------ Francia
# Ministerio de Enseñanza Superior (data.enseignementsup-recherche.gouv.fr, Licence Ouverte 2.0), 02/12/2026:
# principales centros (245, con web oficial), grados de Parcoursup (licence, BUT, PASS…) y másteres de Mon Master.
ODS_FR = 'https://data.enseignementsup-recherche.gouv.fr/api/explore/v2.1/catalog/datasets'
FILI_FR = {'Licence': 'Licence', 'Licence_Las': 'Licence', 'PASS': 'Licence', 'BUT': 'Bachelor universitario de tecnología (BUT)',
           'Ecole d\'Ingénieur': 'Ingeniería', 'Ecole de Commerce': 'Escuela de negocios', 'DE secteur sanitaire': 'Diploma de Estado (salud)',
           'DE secteur social': 'Diploma de Estado (social)', 'BTS': 'Técnico superior (BTS)', 'CPGE': 'Clase preparatoria (CPGE)', 'DN MADE': 'Diseño (DN MADE)',
           'Autre formation': 'Otros', 'EFTS': 'Otros', 'IFSI': 'Diploma de Estado (salud)'}


def francia():
    def todo(ds, select=''):
        u = f'{ODS_FR}/{ds}/exports/json' + (f'?select={urllib.parse.quote(select)}' if select else '')
        return json.loads(get(u))
    etab = todo('fr-esr-principaux-etablissements-enseignement-superieur')
    inst, por_uai, por_nom = {}, {}, []
    for e in etab:
        uai = limpio(e.get('uai'))
        if not uai: continue
        loc = (e.get('localisation') or '').split('>')
        tipos = e.get('type_d_etablissement') or []
        u = inst[uai] = {'cod': uai.lower(), 'nombre': limpio(e.get('uo_lib')), 'tipo': 'pública' if (e.get('secteur_d_etablissement') or '') == 'public' else 'privada',
                         'tipo_ies': 'Universidad' if 'Université' in tipos else 'Grande école' if any('cole' in t for t in tipos) else 'Institución de educación superior',
                         'ciudad': limpio(loc[-1]) if loc else '', 'region': limpio(loc[0]) if loc else '', 'web': limpio(e.get('url')),
                         'extra': {'siglas': limpio(e.get('sigle'))} if e.get('sigle') else {}, 'carreras': [], '_v': set()}
        for c in [uai] + list(e.get('anciens_codes_uai') or []): por_uai[limpio(c)] = u
        por_nom.append((nrm(u['nombre']), u))
    por_nom.sort(key=lambda x: -len(x[0]))

    def de(uai, nombre):
        u = por_uai.get(limpio(uai))
        if u: return u
        k = nrm(nombre)
        for n, x in por_nom:
            if len(n) > 8 and (k == n or k.startswith(n + ' ')): return x
        for n, x in por_nom:   # «École universitaire de premier cycle - Campus d'Orsay Université Paris-Saclay»
            if len(n) > 14 and (' ' + n + ' ') in (' ' + k + ' '): return x
        return None

    def poner(u, nom, grupo, area, ciudad, mod):
        clave = (nrm(nom), grupo)
        if clave in u['_v']: return
        u['_v'].add(clave); u['carreras'].append({'n': nom, 'grupo': grupo, 'area': area, 'mod': mod, 'sedes': [ciudad] if ciudad else [], 'cred': ''})
    sin = collections.Counter()
    pc = todo('fr-esr-parcoursup')
    ses = max((str(r.get('session') or '') for r in pc), default='')
    for r in pc:
        if str(r.get('session') or '') != ses: continue
        fili = limpio(r.get('fili'))
        if fili in ('CPGE', 'BTS'): continue   # se imparten en institutos de secundaria, no en universidades
        u = de(r.get('cod_uai'), r.get('g_ea_lib_vx'))
        if not u: sin[limpio(r.get('g_ea_lib_vx'))[:60]] += 1; continue
        nom = limpio(r.get('lib_for_voe_ins')) or limpio(r.get('form_lib_voe_acc'))
        if not nom: continue
        poner(u, nom, FILI_FR.get(fili, fili or 'Otros'), limpio(r.get('fil_lib_voe_acc')), limpio(r.get('ville_etab')), [])
    log(f'fr: Parcoursup {ses}; sin centro principal (muestra): {sin.most_common(8)}')
    mm = todo('fr-esr-mon_master')
    ses2 = max((str(r.get('session') or '') for r in mm), default='')
    sin2 = collections.Counter()
    for r in mm:
        if str(r.get('session') or '') != ses2: continue
        u = de(r.get('eta_uai'), r.get('eta_nom'))
        if not u: sin2[limpio(r.get('eta_nom'))[:60]] += 1; continue
        men, par = cap(r.get('mention')), limpio(r.get('parcours'))
        nom = 'Master ' + men + (f' · {par}' if par and nrm(par) != nrm(men) else '')
        mods = ['En línea' if 'DISTANCE' in str(m).upper() else 'Presencial' for m in (r.get('modalite_enseignement') or [])]
        poner(u, nom, 'Máster', '', limpio(r.get('lieu_acad_lib')), sorted(set(mods)))
    log(f'fr: Mon Master {ses2}; sin centro principal (muestra): {sin2.most_common(8)}')
    for u in inst.values(): u.pop('_v')
    guardar('fr', {'pais': 'Francia', 'fuente': 'Ministerio de Enseñanza Superior de Francia: Parcoursup, Mon Master y registro de centros (Licence Ouverte 2.0)',
                   'fuente_url': 'https://data.enseignementsup-recherche.gouv.fr/', 'fecha': datetime.date.today().isoformat(),
                   'nota': f'Grados de Parcoursup {ses} y másteres de Mon Master {ses2}, en su nombre oficial en francés.',
                   'instituciones': [u for u in inst.values()]})


sys.path.insert(0, os.path.join(AQUI, '..', 'gen'))
from acentos import acentuar as _acentuar  # noqa: E402


def acentuar(t): return _acentuar(t, forzar=True)   # mismo diccionario que gen.py, palabra a palabra

if __name__ == '__main__':
    paises = sys.argv[1:] or ['co', 'pe', 'br', 'ar', 'mx', 'ec', 'fr']   # sin 'cl': el SIES no se usa (23/12/2026)
    for iso, f in (('co', colombia), ('cl', chile), ('pe', peru), ('br', brasil), ('ar', argentina), ('mx', mexico), ('ec', ecuador), ('fr', francia)):
        if iso not in paises: continue
        try: f()
        except Exception as e: log(f'::warning::{iso}: no se pudo importar: {e}')
    open(os.path.join(DATOS, 'oficiales.log'), 'w', encoding='utf-8').write('\n'.join(LOG) + '\n')
