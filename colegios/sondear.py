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


def ronda2():
    """Segunda ronda (23/12/2026): Perú (la página de ESCALE se arma con JavaScript), Ecuador (CKAN) y el MEN de Colombia."""
    print('\n== pe: enlaces y scripts de ESCALE', flush=True)
    for p in ['https://escale.minedu.gob.pe/web/inicio/padron-de-iiee', 'https://escale.minedu.gob.pe/padron-de-iiee']:
        try: h = C.bajar(p, 90).decode('utf-8', 'replace')
        except Exception as e: print('  ', p, str(e)[:120], flush=True); continue
        hrefs = sorted(set(re.findall(r'''(?:href|src)=["']([^"'#]+)["']''', h)))
        print(f'  {p}: {len(hrefs)} enlaces', flush=True)
        for l in hrefs[:120]: print('    ', l[:180], flush=True)
        for m in sorted(set(re.findall(r'''["'](https?://[^"'\s]*(?:api|ws|padron|Padron|descarg|zip|rar)[^"'\s]*)["']''', h)))[:40]: print('    url en página:', m[:180])
        for js_ in [urllib.parse.urljoin(p, l) for l in hrefs if l.endswith('.js') or '.js?' in l][:12]:
            try: t = C.bajar(js_, 60).decode('utf-8', 'replace')
            except Exception: continue
            ms = sorted(set(re.findall(r'''["'`]([^"'`\s]{0,120}(?:[Pp]adr[oó]n|\.zip|\.rar|\.dbf|[Bb]ases de datos|/api/|-ws/)[^"'`\s]{0,120})["'`]''', t)))
            if ms: print(f'   {js_[:120]}: ' + ' | '.join(m[:160] for m in ms[:40]), flush=True)
    print('\n== ec: CKAN del Ministerio de Educación', flush=True)
    base = 'https://www.datosabiertos.gob.ec'
    for q in ['organization:ministerio-de-educacion', 'mineduc instituciones', 'registro administrativo mineduc']:
        try: d = C.js(f'{base}/api/3/action/package_search?' + urllib.parse.urlencode({'q': q, 'rows': 30}))['result']['results']
        except Exception as e: print('  ', q, str(e)[:140], flush=True); continue
        for p in d:
            print(f"  {p.get('name')} | {p.get('title', '')[:70]} | mod {str(p.get('metadata_modified'))[:10]}", flush=True)
            for r in p.get('resources', [])[-3:]:
                print(f"     {r.get('name', '')[:70]} | {r.get('format')} | {str(r.get('last_modified') or r.get('created'))[:10]} | {str(r.get('url'))[:150]}", flush=True)
        break
    for u in ['https://educacion.gob.ec/datos-abiertos/', 'https://educacion.gob.ec/amie/']:
        try: print('  ', u, len(C.bajar(u, 60)), 'bytes', flush=True)
        except Exception as e: print('  ', u, str(e)[:100], flush=True)
    print('\n== co: conjuntos del MEN', flush=True)
    for q in ['MEN_ESTABLECIMIENTOS_EDUCATIVOS', 'establecimientos educativos preescolar básica media']:
        try: d = C.js('https://www.datos.gov.co/api/catalog/v1?' + urllib.parse.urlencode({'q': q, 'only': 'dataset', 'limit': 20}))
        except Exception as e: print('  ', str(e)[:140]); continue
        for x in d.get('results', []):
            r = x['resource']
            cm = [c for c in r.get('columns_name') or [] if re.search(r'mail|correo', c, re.I)]
            print(f"  {r['id']} | {r.get('name', '')[:80]} | datos {str(r.get('data_updated_at'))[:10]} | correo {cm} | {str(r.get('attribution'))[:50]}", flush=True)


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


def ver(url):
    """Muestra el texto de una página o script público (para ver cómo descarga sus datos), recortado."""
    try: t = C.bajar(url, 90).decode('utf-8', 'replace')
    except Exception as e: print('no baja:', str(e)[:160]); return
    print(f'{len(t)} caracteres')
    ls = sorted(set(re.findall(r'''(?:href|src)=["']([^"']+)["']''', t)))
    datos = [l for l in ls if re.search(r'\.(csv|xlsx?|zip|rar|dbf|7z)(\?|$)|document_library|/documents/', l, re.I)]
    if datos:
        print(f'{len(datos)} enlaces a archivos:'); [print('  ', urllib.parse.urljoin(url, l)[:220]) for l in datos[:150]]
    else: print(t[:12000])


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1].startswith('http'): ver(sys.argv[1])
    elif 'ronda2' in sys.argv: ronda2()
    else: main()
