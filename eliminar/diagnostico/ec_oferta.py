"""Diagnóstico (02/12/2026): qué trae el conjunto «Oferta académica de las IES» de la SENESCYT en datosabiertos.gob.ec
y el de Zenodo (registro de oferta vigente del CES, 2026). Imprime recursos, columnas y valores de nivel."""
import collections, csv, io, json, urllib.request
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'}
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=180).read()
def mirar_tabla(nombre, datos):
    import openpyxl
    if nombre.lower().endswith(('.xlsx', '.xls')):
        wb = openpyxl.load_workbook(io.BytesIO(datos), read_only=True)
        for ws in wb.worksheets:
            filas = list(ws.iter_rows(values_only=True))
            print('  Hoja', ws.title, len(filas), 'filas'); cab = filas[0] if filas else []
            for i, f in enumerate(filas[:6]): print('   ', f[:25])
            resumen(cab, filas[1:])
    else:
        t = datos.decode('utf-8', 'replace') if b'\xef\xbb\xbf' in datos[:3] or True else ''
        sep = ';' if t.count(';') > t.count(',') else ','
        filas = list(csv.reader(io.StringIO(t), delimiter=sep)); print('  CSV', len(filas), 'filas', 'sep', sep)
        for f in filas[:5]: print('   ', f[:25])
        resumen(filas[0] if filas else [], filas[1:])
def resumen(cab, filas):
    for j, c in enumerate(cab or []):
        if c and any(k in str(c).lower() for k in ('nivel', 'tipo', 'grado', 'formaci', 'estado', 'modalidad')):
            print('   ', c, collections.Counter(str(f[j]) for f in filas if j < len(f)).most_common(12))
try:
    d = json.loads(get('https://datosabiertos.gob.ec/api/3/action/package_show?id=b2c4bf96-7c3b-40d5-8f8c-3a7a929bdb4b'))['result']
    print('SENESCYT:', d.get('title'))
    for r in d.get('resources', []):
        print(' recurso', r.get('name'), r.get('format'), r.get('url'))
        if (r.get('format') or '').upper() in ('CSV', 'XLSX', 'XLS'):
            try: mirar_tabla(r['url'], get(r['url']))
            except Exception as e: print('  no pude leer', e)
except Exception as e: print('SENESCYT no responde', e)
try:
    z = json.loads(get('https://zenodo.org/api/records/19013027'))
    for f in z.get('files', []):
        print('ZENODO', f['key'], f['links']['self'])
        mirar_tabla(f['key'], get(f['links']['self']))
except Exception as e: print('Zenodo', e)
