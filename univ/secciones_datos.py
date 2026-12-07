"""Datos reales para las secciones de la app Universidades y sus páginas de NEXUS (07/12/2026, petición de Adrián:
«que se descarguen en automático y queden corriendo»). Se ejecuta cada semana (.github/workflows/secciones.yml) y guarda
en univ/data/secciones/:
  esco.json     Cada ocupación ESCO que usan las salidas de las carreras: código ISCO-08, descripción y competencias
                esenciales y opcionales en español (Comisión Europea, ESCO, datos abiertos). Caché incremental.
  ia_ilo.json   Exposición de cada ocupación ISCO-08 (4 dígitos) a la IA generativa: gradiente y puntuación media del índice
                de la OIT 2025 (Gmyrek y otros, Working Paper 140), descargado del repositorio público de sus autores.
  salarios.json Ingreso medio mensual de los asalariados por gran grupo de ocupación (ISCO-08, 1 dígito) y país, último año
                disponible, en moneda local y en dólares PPA (ILOSTAT, OIT, indicador EAR_EMTA_SEX_OCU_CUR_NB_A).
  empleo.json   Personas ocupadas por gran grupo de ocupación y país, último año y cinco años antes, con la variación (ILOSTAT,
                EMP_TEMP_SEX_OCU_NB_A). Sirve para la sección «Demanda».
Cada archivo lleva su fuente, su fecha y la URL de descarga. Si una fuente falla, se conserva el archivo anterior.
Uso: python3 univ/secciones_datos.py [esco|ia|salarios|empleo ...]   (sin argumentos: todo)"""
import csv, gzip, io, json, os, re, sys, time, urllib.parse, urllib.request, datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(AQUI, 'data', 'secciones'); os.makedirs(OUT, exist_ok=True)
UA = {'User-Agent': 'Mozilla/5.0 (compatible; AURZANE-datos/1.0; +https://aurzane.com; hola@aurzane.com)'}
HOY = datetime.date.today().isoformat()
MAX_ESCO = int(os.environ.get('MAX_ESCO', '600'))


def bajar(url, t=120):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=t).read()


def guardar(nombre, d):
    p = os.path.join(OUT, nombre)
    json.dump(d, open(p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    os.replace(p + '.tmp', p); print('Guardado', nombre, os.path.getsize(p) // 1024, 'KB')


def leer(nombre, defecto):
    try: return json.load(open(os.path.join(OUT, nombre), encoding='utf-8'))
    except Exception: return defecto


# ------------------------------------------------------------------ ESCO: ocupaciones de las salidas de cada carrera
def esco():
    sal = json.load(open(os.path.join(AQUI, 'data', 'salidas_esco.json'), encoding='utf-8'))
    usadas = {u for us in (sal.get('carreras') or {}).values() for u in us} | set(sal.get('ocupaciones') or {})
    d = leer('esco.json', {'ocupaciones': {}})
    occ = d['ocupaciones']; nuevas = [u for u in sorted(usadas) if u not in occ][:MAX_ESCO]
    print('ESCO: ocupaciones usadas', len(usadas), '· ya guardadas', len(occ), '· a pedir ahora', len(nuevas))
    for i, u in enumerate(nuevas):
        try:
            r = json.loads(bajar('https://ec.europa.eu/esco/api/resource/occupation?language=es&uri=' + urllib.parse.quote(u, safe=''), 60))
        except Exception as ex:
            print('  ESCO falló', u[-36:], ex); time.sleep(2); continue
        L = r.get('_links') or {}
        tit = lambda xs: [x.get('title') for x in xs or [] if x.get('title')]
        isco = ''
        for g in L.get('broaderIscoGroup') or []:
            c = re.sub(r'\D', '', str(g.get('code') or g.get('uri', '').rsplit('/C', 1)[-1]))
            if len(c) == 4: isco = c
        if not isco: isco = re.sub(r'\D', '', str(r.get('code') or ''))[:4]
        desc = ((r.get('description') or {}).get('es') or {}).get('literal') or ''
        occ[u] = {'t': r.get('title') or (sal.get('ocupaciones') or {}).get(u, ''), 'isco': isco, 'd': desc[:600],
                  'esenciales': tit(L.get('hasEssentialSkill'))[:25], 'opcionales': tit(L.get('hasOptionalSkill'))[:25]}
        if i % 50 == 49: print('  ', i + 1, 'de', len(nuevas)); guardar('esco.json', {'fuente': 'ESCO, Comisión Europea', 'url': 'https://esco.ec.europa.eu', 'fecha': HOY, 'ocupaciones': occ})
        time.sleep(0.4)
    guardar('esco.json', {'fuente': 'ESCO, Comisión Europea', 'url': 'https://esco.ec.europa.eu', 'fecha': HOY, 'ocupaciones': occ})


# ------------------------------------------------------------------ OIT: exposición a la IA generativa (2025)
REPO_IA = 'pgmyrek/2025_GenAI_scores_ISCO08'
def ia():
    arbol = json.loads(bajar(f'https://api.github.com/repos/{REPO_IA}/git/trees/HEAD?recursive=1'))
    archivos = [x['path'] for x in arbol.get('tree', []) if x.get('type') == 'blob']
    print('IA OIT: archivos del repositorio:', archivos[:60])
    rawdir = os.path.join(OUT, 'raw'); os.makedirs(rawdir, exist_ok=True)
    res = {}
    # 1) árbol que usa la web interactiva de la OIT: cada ocupación de 4 dígitos con su categoría («risk») y sus tareas puntuadas
    if 'output_data.json' in archivos:
        try:
            arbol_d = json.loads(bajar(f'https://raw.githubusercontent.com/{REPO_IA}/HEAD/output_data.json', 180))
            def recorre(n):
                m = re.match(r'^(\d{4}) - (.+)$', n.get('name') or '')
                if m and n.get('risk'):
                    pts = [float(x) for x in (re.findall(r'^\(\s*([\d.]+)\s*\)', c.get('name') or '') for c in n.get('children') or []) for x in x]
                    res[m.group(1)] = {'gradiente': n['risk'], 't': m.group(2), 'tareas': len(pts)}
                    if pts: res[m.group(1)]['media'] = round(sum(pts) / len(pts), 3)
                for c in n.get('children') or []: recorre(c)
            recorre(arbol_d)
            print('IA OIT: ocupaciones con categoría', len(res))
        except Exception as ex: print('  output_data.json', ex)
    datos = [] if len(res) >= 300 else [p for p in archivos if re.search(r'\.(csv|xlsx|tsv)$', p, re.I)]
    for p in datos:
        url = f'https://raw.githubusercontent.com/{REPO_IA}/HEAD/' + urllib.parse.quote(p)
        try: b = bajar(url, 180)
        except Exception as ex: print('  no bajé', p, ex); continue
        open(os.path.join(rawdir, 'ia_' + re.sub(r'[^\w.-]', '_', p)), 'wb').write(b)
        filas = []
        if p.lower().endswith(('.csv', '.tsv')):
            txt = b.decode('utf-8-sig', 'replace')
            filas = list(csv.DictReader(io.StringIO(txt), delimiter='\t' if p.lower().endswith('.tsv') else ','))
        elif p.lower().endswith('.xlsx'):
            try:
                import openpyxl
                wb = openpyxl.load_workbook(io.BytesIO(b), read_only=True, data_only=True)
                for ws in wb.worksheets:
                    it = ws.iter_rows(values_only=True); cab = None
                    for fila in it:
                        if cab is None:
                            if fila and any(isinstance(v, str) and re.search(r'isco', v, re.I) for v in fila): cab = [str(v or '') for v in fila]
                            continue
                        filas.append(dict(zip(cab, fila)))
            except Exception as ex: print('  xlsx', p, ex)
        if not filas: continue
        cols = list(filas[0])
        print('  ', p, len(filas), 'filas · columnas', cols[:12])
        c_isco = next((c for c in cols if re.search(r'isco', c, re.I) and re.search(r'4|code|cod', c, re.I)), next((c for c in cols if re.search(r'isco', c, re.I)), None))
        c_media = next((c for c in cols if re.search(r'mean|media|score|avg', c, re.I) and not re.search(r'sd|std|desv', c, re.I)), None)
        c_sd = next((c for c in cols if re.search(r'\bsd\b|std|desv', c, re.I)), None)
        c_grad = next((c for c in cols if re.search(r'gradient|categor|exposure', c, re.I) and c not in (c_media, c_sd)), None)
        c_tit = next((c for c in cols if re.search(r'title|occupation|name|label', c, re.I) and c not in (c_isco,)), None)
        for f in filas:
            k = re.sub(r'\D', '', str(f.get(c_isco) or ''))
            if len(k) != 4: continue
            e = res.setdefault(k, {})
            try:
                if c_media and f.get(c_media) not in (None, ''): e['media'] = round(float(f[c_media]), 3)
                if c_sd and f.get(c_sd) not in (None, ''): e['sd'] = round(float(f[c_sd]), 3)
            except ValueError: pass
            if c_grad and f.get(c_grad): e['gradiente'] = str(f[c_grad]).strip()
            if c_tit and f.get(c_tit) and not e.get('t'): e['t'] = str(f[c_tit]).strip()
    if len(res) < 100:
        print('::warning::IA OIT: no encontré la tabla por ocupación (', len(res), 'filas). Revisa univ/data/secciones/raw/'); return
    guardar('ia_ilo.json', {'fuente': 'OIT, Generative AI and Jobs: A Refined Global Index of Occupational Exposure (Working Paper 140, 2025)',
                            'url': 'https://www.ilo.org/publications/generative-ai-and-jobs-refined-global-index-occupational-exposure',
                            'datos': f'https://github.com/{REPO_IA}', 'fecha': HOY, 'isco': res})


# ------------------------------------------------------------------ ILOSTAT
def ilostat(ind):
    for url in (f'https://rplumber.ilo.org/files/website/bulk/indicator/{ind}.csv.gz',
                f'https://www.ilo.org/ilostat-files/WEB_bulk_download/indicator/{ind}.csv.gz',
                f'https://rplumber.ilo.org/data/indicator/?id={ind}&format=.csv.gz',
                f'https://rplumber.ilo.org/data/indicator/?id={ind}&format=.csv',
                f'https://rplumber.ilo.org/data/indicator/?id={ind}&format=.csv.gz&sex=SEX_T'):
        try:
            b = bajar(url, 300)
            try: b = gzip.decompress(b)
            except OSError: pass
            filas = list(csv.DictReader(io.StringIO(b.decode('utf-8-sig', 'replace'))))
            if filas: print('ILOSTAT', ind, len(filas), 'filas desde', url); return filas, url
        except Exception as ex:
            print('  ILOSTAT', url, ex)
    return [], ''


GRUPOS = {'1': 'Directores y gerentes', '2': 'Profesionales científicos e intelectuales', '3': 'Técnicos y profesionales de nivel medio',
          '4': 'Personal de apoyo administrativo', '5': 'Trabajadores de los servicios y vendedores', '6': 'Agricultores y trabajadores agropecuarios cualificados',
          '7': 'Oficiales, operarios y artesanos', '8': 'Operadores de instalaciones y máquinas', '9': 'Ocupaciones elementales', '0': 'Ocupaciones militares'}


def _grupo(c):
    m = re.match(r'^OCU_ISCO08_(\d)$', c or ''); return m.group(1) if m else None


def _ids_ilostat(patron):
    try:
        toc = bajar('https://rplumber.ilo.org/metadata/toc/indicator/?lang=en&format=.csv', 120).decode('utf-8-sig', 'replace')
        ids = [f.get('id') for f in csv.DictReader(io.StringIO(toc)) if re.search(patron, f.get('id') or '')]
        print('ILOSTAT: indicadores que encajan', ids[:20]); return ids
    except Exception as ex:
        print('  índice ILOSTAT', ex); return []


def salarios():
    # EAR_EMTA: ingreso MENSUAL medio de los asalariados (el antiguo EAR_4MTH ya no existe en ILOSTAT); EMTM es la mediana
    filas, url = ilostat('EAR_EMTA_SEX_OCU_CUR_NB_A')
    for ind in ([] if filas else ['EAR_EMTM_SEX_OCU_CUR_NB_A']):
        filas, url = ilostat(ind)
        if filas: break
    if not filas: print('::warning::Salarios: ILOSTAT no respondió'); return
    print('Columnas:', list(filas[0]))
    res = {}
    for f in filas:
        if f.get('sex') != 'SEX_T': continue
        g = _grupo(f.get('classif1')); cur = f.get('classif2') or ''
        if not g or not f.get('obs_value'): continue
        moneda = 'local' if cur.endswith('LCU') else 'ppa' if 'PPP' in cur else 'usd' if cur.endswith('USD') else None
        if not moneda: continue
        pais, anio = f.get('ref_area'), int(f.get('time') or 0)
        e = res.setdefault(pais, {}).setdefault(g, {})
        if anio >= e.get(moneda + '_anio', 0):
            e[moneda] = round(float(f['obs_value'])); e[moneda + '_anio'] = anio
    guardar('salarios.json', {'fuente': 'ILOSTAT, Organización Internacional del Trabajo: ingreso medio mensual de los asalariados por ocupación (ISCO-08)',
                              'url': url, 'fecha': HOY, 'grupos': GRUPOS, 'paises': res})


def empleo():
    filas, url = ilostat('EMP_TEMP_SEX_OCU_NB_A')
    if not filas: print('::warning::Empleo: ILOSTAT no respondió'); return
    serie = {}
    for f in filas:
        if f.get('sex') != 'SEX_T': continue
        g = _grupo(f.get('classif1'))
        if not g or not f.get('obs_value'): continue
        serie.setdefault(f['ref_area'], {}).setdefault(g, {})[int(f['time'])] = float(f['obs_value'])
    res = {}
    for pais, gs in serie.items():
        for g, s in gs.items():
            ult = max(s); antes = max((a for a in s if a <= ult - 5), default=None)
            e = {'anio': ult, 'miles': round(s[ult], 1)}
            if antes and s[antes] > 0: e.update({'antes': antes, 'var_pct': round((s[ult] / s[antes] - 1) * 100, 1)})
            res.setdefault(pais, {})[g] = e
    guardar('empleo.json', {'fuente': 'ILOSTAT, Organización Internacional del Trabajo: empleo por ocupación (ISCO-08), en miles de personas',
                            'url': url, 'fecha': HOY, 'grupos': GRUPOS, 'paises': res})


if __name__ == '__main__':
    pasos = sys.argv[1:] or ['esco', 'ia', 'salarios', 'empleo']
    for p in pasos:
        try: {'esco': esco, 'ia': ia, 'salarios': salarios, 'empleo': empleo}[p]()
        except Exception as ex: print(f'::warning::Secciones: {p} falló: {ex}')
