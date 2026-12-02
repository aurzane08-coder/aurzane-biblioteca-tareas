"""Programas de cada universidad de EE. UU. por nivel (técnico, grado, máster, doctorado) desde el College Scorecard
(archivo oficial «Most Recent Cohorts: Field of Study», Departamento de Educación de EE. UU.), 02/12/2026.
Sin clave de API: baja el archivo público completo una vez al mes.
Salida: univ/data/us_programas.json.gz  {unitid: [[programa, nivel], ...]}  (gen.py lo une a cada ficha por su UNITID)."""
import csv, gzip, io, json, os, re, sys, urllib.parse, urllib.request, zipfile

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
PAGINA = 'https://collegescorecard.ed.gov/data/'
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36', 'Accept': '*/*'}
# CREDLEV oficial → nivel en AURZANE (los certificados cortos se omiten: no son títulos universitarios)
NIVEL = {'2': 'Técnico superior (Associate)', '3': 'Grado (Bachelor)', '5': 'Máster (Master)', '6': 'Doctorado (PhD)', '7': 'Doctorado profesional (MD, JD…)'}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=600).read()


def enlace():
    """Enlace del ZIP «Most Recent Data by Field of Study»: primero el catálogo oficial data.gov (CKAN); si no, la página del Scorecard."""
    try:
        d = json.loads(get('https://catalog.data.gov/api/3/action/package_show?id=college-scorecard'))
        for r in d['result'].get('resources', []):
            if 'field of study' in (r.get('name') or '').lower() and (r.get('url') or '').lower().endswith('.zip') or 'Field-of-Study' in (r.get('url') or ''):
                return r['url']
    except Exception as e:
        print('data.gov no da el enlace:', e)
    html = get(PAGINA).decode('utf-8', 'replace')
    cands = re.findall(r'href="([^"]*Field-of-Study[^"]*\.zip)"', html) or [u for u in re.findall(r'href="([^"]+\.zip)"', html) if 'field' in u.lower()]
    if not cands: raise SystemExit('No encuentro el archivo Field of Study')
    return urllib.parse.urljoin(PAGINA, cands[0])


def limpio(t):
    t = re.sub(r'\s+', ' ', (t or '').strip()).rstrip('.').strip()
    return t


if __name__ == '__main__':
    url = enlace(); print('Archivo:', url, flush=True)
    z = zipfile.ZipFile(io.BytesIO(get(url)))
    nombre = next(n for n in z.namelist() if n.lower().endswith('.csv'))
    out, n = {}, 0
    with z.open(nombre) as f:
        for fila in csv.DictReader(io.TextIOWrapper(f, encoding='utf-8', errors='replace')):
            nv = NIVEL.get((fila.get('CREDLEV') or '').strip())
            prog = limpio(fila.get('CIPDESC'))
            uid = (fila.get('UNITID') or '').strip()
            if not (nv and prog and uid): continue
            lst = out.setdefault(uid, [])
            if [prog, nv] not in lst: lst.append([prog, nv]); n += 1
    if n < 50000 and os.path.exists(os.path.join(D, 'us_programas.json.gz')) and '--forzar' not in sys.argv:
        raise SystemExit(f'Solo {n} programas: se mantiene el archivo anterior')
    json.dump({'fuente': url, 'programas': out}, gzip.open(os.path.join(D, 'us_programas.json.gz'), 'wt', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(len(out), 'instituciones ·', n, 'programas')
