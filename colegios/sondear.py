"""Sondeo de directorios oficiales de colegios (23/12/2026). Solo mira: busca los enlaces de descarga en las páginas
oficiales, baja los archivos y dice columnas, filas y cuántas filas traen correo. NUNCA imprime correos (el registro de
las acciones es público) ni guarda nada. Sirve para comprobar una fuente antes de añadirla a colegios/catalogo.py.
Uso: python3 colegios/sondear.py"""
import json, os, re, sys, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import catalogo as C

DATOS = re.compile(r'''href=["']([^"']+\.(?:csv|xlsx|xls|zip|rar|dbf)(?:\?[^"']*)?)["']''', re.I)
PAGINAS = {
    'ar': (['https://www.argentina.gob.ar/educacion/evaluacion-e-informacion-educativa/padron-oficial-de-establecimientos-educativos'], r'padron'),
    'cl': (['https://datosabiertos.mineduc.cl/directorio-de-establecimientos-educacionales/', 'https://datosabiertos.mineduc.cl/'], r'irectorio'),
    'pe': (['https://escale.minedu.gob.pe/', 'https://escale.minedu.gob.pe/web/inicio/padron-de-iiee',
            'https://escale.minedu.gob.pe/web/inicio/descargas', 'https://escale.minedu.gob.pe/web/inicio/censo-educativo'], r'adr[oó]n|arco'),
    'ec': (['https://educacion.gob.ec/datos-abiertos/'], r'egistro|AMIE|nstituci'),
}
PRUEBAS = {'pe': ['https://escale.minedu.gob.pe/documents/inicio/Bases de datos/A. Censo Educativo/2025/Padron.zip',
                  'https://escale.minedu.gob.pe/documents/inicio/Bases de datos/A. Censo Educativo/2025/Marco censal 2025.zip',
                  'https://escale.minedu.gob.pe/documents/inicio/Bases de datos/A. Censo Educativo/2025/01_Marco censal 2025.zip',
                  'https://escale.minedu.gob.pe/documents/inicio/Padron/Padron_web.zip',
                  'https://escale.minedu.gob.pe/documents/10156/0/Padron_web.zip']}


def analizar(pais, url, nombre=None):
    try: b = C.bajar(url.replace(' ', '%20'), 300)
    except Exception as e: print(f'   no baja: {str(e)[:160]}', flush=True); return
    print(f'   {len(b) // 1024} KB, empieza por {b[:4]!r}', flush=True)
    try: ts = C.tablas(b, nombre or urllib.parse.unquote(url.split('?')[0]))
    except Exception as e: print(f'   no se lee: {str(e)[:160]}', flush=True); return
    for cab, fs in ts:
        cab = [c for c in cab if c]
        cm = [c for c in cab if re.search(r'mail|correo', c, re.I)]
        con = sum(1 for f in fs if any(C.CORREO.search(str(f.get(c) or '')) for c in cm))
        sec = C.contactos(cab, fs, pais, 'sondeo')
        print(f'   tabla: {len(fs)} filas, {len(cab)} columnas; columnas de correo {cm}; filas con correo {con}; '
              f'de secundaria con correo {len(sec)} ({len({x["correo"] for x in sec})} distintos)', flush=True)
        print('   columnas:', ', '.join(c for c in cab[:70] if c)[:900], flush=True)
        for c in cab:
            if re.search(r'fecha|fec_|act|a[nñ]o|agno|periodo', c, re.I):
                vals = sorted({str(f.get(c) or '')[:10] for f in fs if f.get(c)})
                if vals: print(f'   {c}: de {vals[0]} a {vals[-1]}', flush=True)


def main():
    for pais, (pags, filtro) in PAGINAS.items():
        print(f'\n== {pais}', flush=True)
        enlaces = []
        for p in pags:
            try: h = C.bajar(p, 90).decode('utf-8', 'replace')
            except Exception as e: print(f'  página {p}: {str(e)[:140]}', flush=True); continue
            ls = [urllib.parse.urljoin(p, l) for l in DATOS.findall(h)]
            print(f'  página {p}: {len(h) // 1024} KB, {len(ls)} enlaces a datos', flush=True)
            for l in ls[:40]: print('    ', l[:200], flush=True)
            enlaces += [l for l in ls if re.search(filtro, l, re.I) and l not in enlaces]
        for u in enlaces[:2] + PRUEBAS.get(pais, []):
            print(f'  -> {u[:200]}', flush=True)
            try: analizar(pais, u)
            except Exception as e: print('   error:', str(e)[:160], flush=True)
    print('\n== co (datos.gov.co)', flush=True)
    vistos = set()
    for q in ['MEN establecimientos educativos', 'MEN sedes educativas', 'directorio establecimientos educativos']:
        try: d = C.js('https://www.datos.gov.co/api/catalog/v1?' + urllib.parse.urlencode({'q': q, 'only': 'dataset', 'limit': 20}))
        except Exception as e: print('  catálogo:', str(e)[:140]); continue
        for x in d.get('results', []):
            r = x['resource']
            if r['id'] in vistos: continue
            vistos.add(r['id'])
            cm = [c for c in r.get('columns_name') or [] if re.search(r'mail|correo', c, re.I)]
            dueno = (x.get('classification', {}).get('domain_metadata') or [])
            print(f"  {r['id']} | {r.get('name', '')[:80]} | datos {str(r.get('data_updated_at'))[:10]} | correo {cm} | "
                  f"{x.get('metadata', {}).get('domain', '')} | {str(r.get('attribution'))[:50]}", flush=True)
            if cm and re.search(r'^MEN_', r.get('name') or ''):
                for u in [f"https://www.datos.gov.co/resource/{r['id']}.csv?$limit=500000",
                          f"https://www.datos.gov.co/api/views/{r['id']}/rows.csv?accessType=DOWNLOAD"]:
                    print(f'  -> {u}', flush=True); analizar('co', u, 'x.csv')


if __name__ == '__main__':
    main()
