"""Colegios de Latinoamérica: busca en los portales oficiales de datos abiertos de cada país los directorios de
establecimientos educativos y mira cuáles traen correo electrónico (07/12/2026, petición de Adrián: catálogo de colegios
para presentarles AURZANE OVP). Este paso solo DESCUBRE fuentes: guarda en colegios/fuentes.json la URL de cada
directorio, sus columnas y cuántos correos válidos trae. Ningún correo se guarda aquí (el repositorio es público):
el catálogo con correos lo arma colegios/catalogo.py y se guarda solo en el servidor, fuera de la web.
Uso: python3 colegios/descubrir.py"""
import csv, io, json, os, re, sys, time, urllib.parse, urllib.request, zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
UA = {'User-Agent': 'Mozilla/5.0 AURZANE-datos/1.0 (mailto:hola@aurzane.com)'}
CORREO = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
BUSCAR = ['establecimientos educativos', 'instituciones educativas', 'centros educativos', 'escuelas', 'padrón de escuelas', 'directorio de establecimientos', 'colegios']
# portales CKAN oficiales (los que tienen API pública)
CKAN = {'ar': 'https://datos.gob.ar', 'mx': 'https://www.datos.gob.mx', 'cl': 'https://datos.gob.cl', 'pe': 'https://www.datosabiertos.gob.pe',
        'py': 'https://www.datos.gov.py', 'uy': 'https://catalogodatos.gub.uy', 'cr': 'https://datosabiertos.gob.go.cr', 'gt': 'https://datos.gob.gt',
        'hn': 'https://datos.gob.hn', 'sv': 'https://datosabiertos.gob.sv', 'pa': 'https://www.datosabiertos.gob.pa', 'do': 'https://datos.gob.do',
        'bo': 'https://datos.gob.bo', 'ec': 'https://www.datosabiertos.gob.ec', 'br': 'https://dados.gov.br'}
SOCRATA = {'co': 'https://www.datos.gov.co'}
MAX = 150 * 1024 * 1024


def get(url, t=90, bruto=False):
    r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=t)
    b = r.read(MAX + 1)
    return b if bruto else json.loads(b)


def leer_tabla(b, nombre):
    """Devuelve (columnas, filas) de un CSV, XLSX o ZIP con uno de ellos dentro."""
    if b[:2] == b'PK' and not nombre.lower().endswith('.xlsx'):
        z = zipfile.ZipFile(io.BytesIO(b))
        dentro = [n for n in z.namelist() if re.search(r'\.(csv|txt|xlsx)$', n, re.I)]
        if not dentro: return [], []
        dentro.sort(key=lambda n: -z.getinfo(n).file_size)
        return leer_tabla(z.read(dentro[0]), dentro[0])
    if nombre.lower().endswith('.xlsx') or b[:2] == b'PK':
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(b), read_only=True, data_only=True)
        ws = wb.worksheets[0]
        filas = list(ws.iter_rows(values_only=True))
        # la cabecera es la primera fila con varias celdas de texto
        k = next((i for i, f in enumerate(filas[:30]) if sum(1 for c in f if isinstance(c, str)) >= 3), 0)
        cab = [str(c or '') for c in filas[k]]
        return cab, [dict(zip(cab, [str(c or '') for c in f])) for f in filas[k + 1:]]
    t = b.decode('utf-8-sig', 'replace')
    if t.count('�') > 50: t = b.decode('latin-1')
    sep = max([',', ';', '|', '\t'], key=lambda s: t[:3000].count(s))
    fs = list(csv.DictReader(io.StringIO(t), delimiter=sep))
    return (list(fs[0].keys()) if fs else []), fs


def analizar(url, nombre):
    b = get(url, bruto=True)
    if len(b) > MAX: return {'error': 'demasiado grande'}
    cab, fs = leer_tabla(b, nombre or url)
    col_mail = [c for c in cab if re.search(r'(mail|correo|e_mail|email)', c, re.I)]
    validos = set()
    for f in fs:
        for c in (col_mail or cab):
            for m in CORREO.findall(str(f.get(c, ''))): validos.add(m.lower())
    return {'filas': len(fs), 'columnas': cab[:60], 'columnas_correo': col_mail, 'correos_validos': len(validos)}


def ckan(iso, base):
    vistos, res = set(), []
    for q in BUSCAR:
        try: d = get(f'{base}/api/3/action/package_search?' + urllib.parse.urlencode({'q': q, 'rows': 20}), t=40)
        except Exception as e: print(f'  {iso} {base}: sin API ({str(e)[:80]})'); return res
        for p in d.get('result', {}).get('results', []):
            for r in p.get('resources', []):
                u = r.get('url') or ''
                if u in vistos or not re.search(r'(csv|xlsx|zip)', (r.get('format') or '') + u, re.I): continue
                if not re.search(r'(escuel|establecim|institucion|centro|colegi|padr[oó]n|educa)', (p.get('title') or '') + ' ' + (r.get('name') or ''), re.I): continue
                vistos.add(u); res.append({'pais': iso, 'conjunto': p.get('title'), 'recurso': r.get('name'), 'url': u})
        time.sleep(1)
    return res


def socrata(iso, base):
    res = []
    for q in BUSCAR[:4]:
        try: d = get(f'{base}/api/catalog/v1?' + urllib.parse.urlencode({'q': q, 'only': 'dataset', 'limit': 30}), t=40)
        except Exception as e: print(f'  {iso}: {e}'); return res
        for x in d.get('results', []):
            r = x['resource']; cols = r.get('columns_name') or []
            if not any(re.search(r'(mail|correo)', c, re.I) for c in cols): continue
            res.append({'pais': iso, 'conjunto': r.get('name'), 'recurso': r.get('id'), 'url': f"{base}/api/views/{r['id']}/rows.csv?accessType=DOWNLOAD", 'columnas_socrata': cols[:60]})
    return list({r['url']: r for r in res}.values())


if __name__ == '__main__':
    todo = []
    for iso, base in CKAN.items(): todo += ckan(iso, base)
    for iso, base in SOCRATA.items(): todo += socrata(iso, base)
    # directorios oficiales conocidos que no están en el CKAN de su país
    todo += [{'pais': 'pe', 'conjunto': 'Padrón de instituciones educativas (ESCALE, Minedu)', 'recurso': 'Padron_web', 'url': 'https://escale.minedu.gob.pe/documents/10156/0/Padron_web.zip'}]
    print('Recursos candidatos:', len(todo), flush=True)
    for r in todo:
        try: r.update(analizar(r['url'], r.get('recurso') or ''))
        except Exception as e: r['error'] = str(e)[:150]
        print(r['pais'], '|', (r.get('conjunto') or '')[:60], '|', r.get('filas'), 'filas |', r.get('correos_validos'), 'correos |', r.get('error', ''), flush=True)
    utiles = sorted([r for r in todo if r.get('correos_validos')], key=lambda r: (r['pais'], -r['correos_validos']))
    json.dump({'fecha': time.strftime('%Y-%m-%d'), 'con_correo': utiles, 'sin_correo': [{k: r.get(k) for k in ('pais', 'conjunto', 'url', 'filas', 'error')} for r in todo if not r.get('correos_validos')]},
              open(os.path.join(AQUI, 'fuentes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('\nPaíses con directorio con correo:', sorted({r['pais'] for r in utiles}))
    for iso in sorted({r['pais'] for r in utiles}):
        print(iso, max(r['correos_validos'] for r in utiles if r['pais'] == iso), 'correos en su mejor directorio')
