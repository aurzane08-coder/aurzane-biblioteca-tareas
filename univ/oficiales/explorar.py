"""Explora las fuentes oficiales de datos abiertos de educación superior (23/11/2026) y muestra su estructura en el registro.
No guarda nada: sirve para escribir los importadores con los campos reales de cada fuente."""
import json, os, re, sys, urllib.request, urllib.parse

UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AURZANE-datos/1.0 (+https://aurzane.com)'}


def get(url, n=400000):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            return r.read(n).decode('utf-8', 'replace'), r.headers.get('Content-Type', '')
    except Exception as e:
        return 'ERROR ' + str(e), ''


def ver(titulo, url, n=1500):
    t, ct = get(url)
    print(f'\n===== {titulo}\n{url}\n[{ct}]\n{t[:n]}')
    return t


def socrata(dom, i):
    ver(f'{dom} {i} metadatos', f'https://{dom}/api/views/{i}.json', 600)
    t, _ = get(f'https://{dom}/api/views/{i}.json')
    try:
        m = json.loads(t); print('Filas aprox:', m.get('rowsUpdatedAt'), '· columnas:', [c.get('fieldName') for c in m.get('columns', [])])
    except Exception: pass
    ver(f'{dom} {i} filas', f'https://{dom}/resource/{i}.json?$limit=3', 3000)
    ver(f'{dom} {i} recuento', f'https://{dom}/resource/{i}.json?$select=count(*)', 200)


def ckan(base, q, n=12):
    t, _ = get(f'{base}/api/3/action/package_search?rows={n}&q=' + urllib.parse.quote(q))
    print(f'\n===== CKAN {base} «{q}»')
    try:
        for p in json.loads(t)['result']['results']:
            print('-', p.get('name'), '|', p.get('title'), '|', p.get('metadata_modified'))
            for r in p.get('resources', [])[:6]:
                print('     ·', r.get('format'), r.get('name'), r.get('url'))
    except Exception as e:
        print('ERROR', e, t[:300])


def enlaces(titulo, url, pat):
    t, _ = get(url, 2000000)
    print(f'\n===== {titulo}\n{url}')
    for h in sorted(set(re.findall(r'href="([^"]+)"', t))):
        if re.search(pat, h, re.I): print('  ', h)




# 23/12/2026: las vueltas detalle, detalle2 y latam1* que miraban el SIES (mifuturo.cl) son solo historial de la exploración.
# El SIES no se usa (licencia no comercial, ver univ/nacionales.py); no las ejecutes para importar nada de Chile.
def detalle():
    """Segunda vuelta: columnas del Excel de Chile y reparto de estados y niveles en Colombia."""
    import io, openpyxl, collections
    t, _ = get('https://www.datos.gov.co/resource/upr9-nkiz.json?$select=nombreestadoprograma,nombrenivelacademico,nombrenivelformacion,count(*)&$group=nombreestadoprograma,nombrenivelacademico,nombrenivelformacion&$limit=200')
    print('\n===== Colombia reparto\n', t[:4000])
    t, _ = get('https://www.datos.gov.co/resource/n5yy-8nav.json?$select=car_cter_acad_mico,principal_seccional,estado,count(*)&$group=car_cter_acad_mico,principal_seccional,estado&$limit=100')
    print('\n===== Colombia IES reparto\n', t[:3000])
    b = urllib.request.urlopen(urllib.request.Request('https://www.mifuturo.cl/wp-content/uploads/2026/06/Oferta_Academica_2026_SIES_05_06_2026_WEB_E.xlsx', headers=UA), timeout=120).read()
    wb = openpyxl.load_workbook(io.BytesIO(b), read_only=True)
    for ws in wb.worksheets:
        print('\n===== Chile hoja', ws.title, ws.max_row, ws.max_column)
        filas = list(ws.iter_rows(max_row=8, values_only=True))
        for f in filas: print(f)
    ws = wb.worksheets[0]; rows = ws.iter_rows(values_only=True); cab = None
    for f in rows:
        if f and sum(1 for x in f if x) > 10: cab = [str(x) for x in f]; break
    cnt = {k: collections.Counter() for k in cab if re.search(r'tipo|nivel|vigencia|estado|modalidad|jornada|regi|clasif|area|carrera gen', k, re.I)}
    n = 0
    for f in rows:
        n += 1
        for k in cnt: cnt[k][f[cab.index(k)]] += 1
    print('\n===== Chile filas:', n)
    for k, c in cnt.items(): print(k, c.most_common(15))


def detalle2():
    import io, openpyxl
    for q in ["$where=nombreestadoprograma='Activo' AND nombrenivelformacion='Universitaria'&$limit=4&$offset=1000",
              "$select=nombreprograma,count(*)&$group=nombreprograma&$order=count(*) DESC&$limit=25"]:
        t, _ = get('https://www.datos.gov.co/resource/upr9-nkiz.json?' + q.replace(' ', '%20').replace("'", '%27'))
        print('\n===== Colombia', q, '\n', t[:5000])
    for i in ('2p93-tnnf', 'fvbn-24bf'):
        t, _ = get(f'https://www.datos.gov.co/api/views/{i}.json')
        try:
            m = json.loads(t); print('\n=====', i, m.get('name'), '|', m.get('attribution'), '| actualizado', m.get('rowsUpdatedAt'), '\n', [c.get('fieldName') for c in m.get('columns', [])])
        except Exception: print(i, t[:300])
        t, _ = get(f'https://www.datos.gov.co/resource/{i}.json?$limit=2'); print(t[:2500])
        t, _ = get(f'https://www.datos.gov.co/resource/{i}.json?$select=count(*)'); print(t[:200])
    b = urllib.request.urlopen(urllib.request.Request('https://www.mifuturo.cl/wp-content/uploads/2026/06/Oferta_Academica_2026_SIES_05_06_2026_WEB_E.xlsx', headers=UA), timeout=120).read()
    ws = openpyxl.load_workbook(io.BytesIO(b), read_only=True).worksheets[0]
    print('\n===== Chile cabecera'); [print(i, c) for i, c in enumerate(next(ws.iter_rows(values_only=True)))]


def detalle3():
    for u in ['https://www.datosabiertos.gob.pe/api/3/action/package_show?id=sunedu-programas-acad%C3%A9micos',
              'https://datosabiertos.gob.pe/dataset/sunedu-programas-acad%C3%A9micos',
              'https://www.datosabiertos.gob.pe/api/3/action/package_show?id=sunedu-licenciamiento-institucional']:
        t, ct = get(u, 600000)
        print('\n=====', u, ct); print(t[:300])
        try:
            for r in json.loads(t)['result'][0].get('resources', []):
                print('  RECURSO', r.get('format'), '|', r.get('name'), '|', r.get('url'), '|', r.get('last_modified') or r.get('created'))
            print('  NOTAS', (json.loads(t)['result'][0].get('notes') or '')[:400])
        except Exception as e: print('  sin recursos', e)
        for h in sorted(set(re.findall(r'https?://[^"\'\s<>]+\.(?:csv|xlsx?|zip)(?:\?[^"\'\s<>]*)?', t))): print('   ', h)
    import subprocess
    for u in ('https://download.inep.gov.br/microdados/microdados_censo_da_educacao_superior_2024.zip',):
        print('\n===== BR curl', subprocess.run(['curl', '-sSI', '--max-time', '60', u], capture_output=True, text=True).stdout[:600])
        print(subprocess.run('echo | openssl s_client -connect download.inep.gov.br:443 -servername download.inep.gov.br 2>/dev/null | openssl x509 -noout -text | grep -A2 "Authority Information"', shell=True, capture_output=True, text=True).stdout)
    return
    for q in ['fq=organization:spu&rows=40', 'q=oferta%20academica&rows=20', 'q=titulos%20universitarios&rows=20', 'q=instituciones%20universitarias&rows=20']:
        t, _ = get('https://datos.gob.ar/api/3/action/package_search?' + q)
        print('\n===== AR', q)
        try:
            for p in json.loads(t)['result']['results']:
                print('-', p.get('name'), '|', p.get('title'), '|', p.get('metadata_modified', '')[:10])
                for r in p.get('resources', [])[:8]: print('     ·', r.get('format'), r.get('name'), r.get('url'))
        except Exception as e: print('ERROR', e, t[:300])
    for a in (2025, 2024, 2023):
        u = f'https://download.inep.gov.br/microdados/microdados_censo_da_educacao_superior_{a}.zip'
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers=UA, method='HEAD'), timeout=60)
            print('\n===== BR', u, r.status, r.headers.get('Content-Length'))
        except Exception as e: print('\n===== BR', u, e)
    t, _ = get('https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/censo-da-educacao-superior', 1500000)
    print('\n===== BR página'); [print('   ', h) for h in sorted(set(re.findall(r'https?://[^"\'\s<>]+\.zip', t)))[:20]]


def detalle4():
    import subprocess, csv, io, collections
    for u in ('https://www.datosabiertos.gob.pe/sites/default/files/Programas%20de%20Universidades_9.csv',
              'https://www.datosabiertos.gob.pe/sites/default/files/Licenciamiento%20Institucional_18.csv'):
        b = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read()
        for enc in ('utf-8-sig', 'latin-1'):
            try: t = b.decode(enc); break
            except Exception: pass
        sep = '|' if t[:500].count('|') > t[:500].count(',') else (';' if t[:500].count(';') > t[:500].count(',') else ',')
        filas = list(csv.reader(io.StringIO(t), delimiter=sep))
        print('\n===== PE', u, enc, repr(sep), len(filas)); [print('  ', f) for f in filas[:4]]
        cab = filas[0]
        for i, k in enumerate(cab):
            c = collections.Counter(f[i] for f in filas[1:] if len(f) > i)
            if len(c) < 40: print('   ', k, c.most_common(12))
    r = subprocess.run('''set -e
      curl -sS http://secure.globalsign.com/cacert/rnpicpedugr46ovtlsca2025.crt -o /tmp/int.der
      openssl x509 -inform DER -in /tmp/int.der -out /tmp/int.pem
      cat /etc/ssl/certs/ca-certificates.crt /tmp/int.pem > /tmp/ca.pem
      for a in 2024 2023; do echo "== $a"; curl -sSI --cacert /tmp/ca.pem --max-time 60 https://download.inep.gov.br/microdados/microdados_censo_da_educacao_superior_$a.zip | head -8; done
    ''', shell=True, capture_output=True, text=True)
    print('\n===== BR', r.stdout[:2000], r.stderr[:800])


if len(sys.argv) > 1 and sys.argv[1] == 'detalle4':
    detalle4(); sys.exit(0)
if len(sys.argv) > 1 and sys.argv[1] == 'detalle3':
    detalle3(); sys.exit(0)
if len(sys.argv) > 1 and sys.argv[1] == 'detalle2':
    detalle2(); sys.exit(0)

def latam1():
    """Cifras por institución (23/12/2026): Argentina (SPU, estadísticas universitarias) y Chile (SIES: matrícula, titulados, personal académico)."""
    for q in ('estadisticas universitarias', 'estudiantes universitarios', 'egresados universitarios', 'nuevos inscriptos', 'sistema universitario'):
        ckan('https://datos.gob.ar', q, 10)
    t, _ = get('https://datos.gob.ar/api/3/action/package_search?rows=60&fq=organization:spu', 3000000)
    try:
        for pk in json.loads(t)['result']['results']:
            print('- SPU', pk.get('name'), '|', pk.get('title'), '|', pk.get('license_title'), '|', pk.get('metadata_modified'))
            for r in pk.get('resources', [])[:12]: print('     ·', r.get('format'), r.get('name'), r.get('url'))
    except Exception as e: print('SPU', e, t[:300])
    for u in ('https://datos.gob.ar/dataset/educacion-superior', 'https://www.argentina.gob.ar/capital-humano/educacion/universidades/informacion-universitaria',
              'https://www.argentina.gob.ar/educacion/universidades/sintesis-de-informacion-estadisticas-universitarias',
              'https://www.argentina.gob.ar/capital-humano/educacion/universidades/estadisticas', 'https://www.argentina.gob.ar/educacion/universidades/estadisticas',
              'https://www.argentina.gob.ar/node/139510', 'https://www.argentina.gob.ar/node/253411', 'https://www.argentina.gob.ar/node/370441',
              'https://www.argentina.gob.ar/node/483556', 'https://www.argentina.gob.ar/node/140763'):
        t, _ = get(u, 3000000)
        print(f'\n===== AR {u} · {re.sub(r"\s+", " ", (re.search(r"<title>(.*?)</title>", t, re.S) or [None, t[:120]])[1])[:140]}')
        for h, tt in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', t, re.S):
            if re.search(r'\.(xlsx?|csv|zip|ods|pdf)|estad[ií]stic|anuario|s[ií]ntesis|datos', h + tt, re.I): print('  ', re.sub(r'<[^>]+>|\s+', ' ', tt).strip()[:90], '→', h)
    for u in ('https://www.mifuturo.cl/bases-de-datos-de-matriculados/', 'https://www.mifuturo.cl/bases-de-datos-de-titulados/', 'https://www.mifuturo.cl/bases-de-datos-personal-academico/',
              'https://www.mifuturo.cl/bases-de-datos-de-personal-academico/', 'https://www.mifuturo.cl/bases-de-datos/', 'https://www.mifuturo.cl/informes-sies/',
              'https://datosabiertos.mineduc.cl/', 'https://datosabiertos.mineduc.cl/matricula-en-educacion-superior/', 'https://datosabiertos.mineduc.cl/titulados-en-educacion-superior/',
              'https://datosabiertos.mineduc.cl/terminos-de-uso/', 'https://www.mifuturo.cl/terminos-y-condiciones/'):
        t, _ = get(u, 3000000)
        print(f'\n===== CL {u} · {re.sub(r"\s+", " ", (re.search(r"<title>(.*?)</title>", t, re.S) or [None, t[:120]])[1])[:140]}')
        for h, tt in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', t, re.S):
            if re.search(r'\.(xlsx?|csv|zip|rar|7z)|matr[ií]cul|titulad|acad[eé]mic|licen|t[eé]rmino|creative', h + tt, re.I): print('  ', re.sub(r'<[^>]+>|\s+', ' ', tt).strip()[:90], '→', h)
        for m in re.findall(r'[^.<>]{0,160}(?:licencia|Creative Commons|CC BY|reutiliz)[^.<>]{0,200}', t, re.I)[:6]: print('   licencia?', re.sub(r'\s+', ' ', m).strip())
    ckan('https://datos.gob.cl', 'matricula educacion superior', 10)
    ckan('https://datos.gob.cl', 'titulados educacion superior', 6)


if len(sys.argv) > 1 and sys.argv[1] == 'latam1':
    latam1(); sys.exit(0)

def latam1b():
    """Segunda vuelta (23/12/2026): estructura de las bases de Chile y páginas de estadísticas universitarias de Argentina."""
    import io, zipfile, subprocess, openpyxl
    print(subprocess.run('which unrar 7z 7za unar bsdtar; python3 --version', shell=True, capture_output=True, text=True).stdout)
    def bajar(u):
        return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=600).read()
    b = bajar('https://www.mifuturo.cl/wp-content/uploads/2026/07/Matricula_2026_WEB_10_07_2026.zip')
    z = zipfile.ZipFile(io.BytesIO(b)); print('\n===== CL matrícula zip', len(b), [(i.filename, i.file_size) for i in z.infolist()])
    for i in z.infolist():
        raw = z.read(i.filename)
        if i.filename.lower().endswith(('.csv', '.txt')):
            t = raw[:6000].decode('utf-8', 'replace'); print(i.filename, '\n', t[:3500])
        elif i.filename.lower().endswith(('.xlsx', '.xlsm')):
            wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True)
            for ws in wb.worksheets:
                print('hoja', ws.title, ws.max_row, ws.max_column)
                for k, f in enumerate(ws.iter_rows(max_row=6, values_only=True)): print('  ', f)
    for u in ('https://www.mifuturo.cl/wp-content/uploads/2026/11/PAC_web_2026_SIES_EE.xlsx',):
        wb = openpyxl.load_workbook(io.BytesIO(bajar(u)), read_only=True)
        for ws in wb.worksheets:
            print('\n===== CL PAC hoja', ws.title, ws.max_row, ws.max_column)
            for f in ws.iter_rows(max_row=8, values_only=True): print('  ', f)
    enlaces('CL titulados', 'https://www.mifuturo.cl/bases-de-datos-titulados/', r'\.(xlsx?|csv|zip|rar)')
    for q in ('matricula educacion superior', 'titulados educacion superior'):
        t, _ = get('https://datos.gob.cl/api/3/action/package_search?rows=4&q=' + urllib.parse.quote(q))
        try:
            for pk in json.loads(t)['result']['results']: print('CL licencia', pk.get('title'), '|', pk.get('license_title'), pk.get('license_id'), '|', (pk.get('organization') or {}).get('title'))
        except Exception as ex: print('CL ckan', ex)
    t, _ = get('https://datosabiertos.mineduc.cl/matricula-en-educacion-superior/', 2000000)
    for m in re.findall(r'[^<>]{0,200}(?:licen|Creative|CC BY|condiciones|reutiliz)[^<>]{0,250}', t, re.I)[:8]: print('CL dam licencia?', re.sub(r'\s+', ' ', m).strip())
    t, _ = get('https://www.mifuturo.cl/bases-de-datos-de-matriculados/', 2000000)
    for m in re.findall(r'[^<>]{0,200}(?:licen|Creative|CC BY|condiciones de uso|reutiliz|citar)[^<>]{0,250}', t, re.I)[:8]: print('CL mf licencia?', re.sub(r'\s+', ' ', m).strip())
    # Argentina
    for q in ('universidades', 'estudiantes', 'universitaria'):
        ckan('https://datos.gob.ar', q, 15)
    t, _ = get('https://www.argentina.gob.ar/sites/default/files/00._educ_superior_datos.csv', 4000); print('\n===== AR csv OCDE\n', t[:1500])
    for u in ('https://www.argentina.gob.ar/node/384288', 'https://www.argentina.gob.ar/node/62491', 'https://www.argentina.gob.ar/capital-humano/educacion/universidades',
              'https://www.argentina.gob.ar/educacion/universidades', 'https://www.argentina.gob.ar/capital-humano/educacion/universidades/estadisticas-universitarias',
              'https://www.argentina.gob.ar/educacion/universidades/estadisticas-universitarias', 'https://www.argentina.gob.ar/educacion/universidades/informacion',
              'https://www.argentina.gob.ar/capital-humano/educacion/universidades/informacion-y-estadisticas'):
        t, _ = get(u, 3000000)
        print(f'\n===== AR {u} · {(re.search(r"<title>(.*?)</title>", t, re.S) or [None, t[:120]])[1][:140]}')
        for h, tt in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', t, re.S):
            if re.search(r'share|facebook|twitter|whatsapp|linkedin|t\.me', h): continue
            if re.search(r'\.(xlsx?|csv|zip|ods|pdf)|estad[ií]stic|anuario|s[ií]ntesis|datos|informaci', h + tt, re.I): print('  ', re.sub(r'<[^>]+>|\s+', ' ', tt).strip()[:90], '→', h)


if len(sys.argv) > 1 and sys.argv[1] == 'latam1b':
    latam1b(); sys.exit(0)

def latam1c():
    """Tercera vuelta (23/12/2026): publicaciones y consultas de la SPU (Argentina); columnas de matrícula y titulados de Chile."""
    import io, zipfile, subprocess, tempfile, openpyxl
    for u in ('https://www.argentina.gob.ar/educacion/universidades/informacion/publicaciones', 'https://www.argentina.gob.ar/educacion/universidades/informacion/consultas',
              'https://www.argentina.gob.ar/educacion/universidades/informacion/publicaciones/sintesis', 'https://www.argentina.gob.ar/educacion/universidades/informacion/publicaciones/anuarios'):
        t, _ = get(u, 3000000)
        print(f'\n===== AR {u} · {(re.search(r"<title>(.*?)</title>", t, re.S) or [None, t[:120]])[1][:140]}')
        for h, tt in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', t, re.S):
            if re.search(r'share|facebook|twitter|whatsapp|linkedin|t\.me|mailto', h): continue
            if re.search(r'\.(xlsx?|csv|zip|ods|pdf)|estad[ií]stic|anuario|s[ií]ntesis|datos|consulta|publicac|drive|tableau|powerbi|araucano', h + tt, re.I): print('  ', re.sub(r'<[^>]+>|\s+', ' ', tt).strip()[:110], '→', h)
    for q in ('universidades', 'estadisticas universitarias'):
        ckan('https://datos.gob.ar', q, 15)
    d = tempfile.mkdtemp()
    b = urllib.request.urlopen(urllib.request.Request('https://www.mifuturo.cl/wp-content/uploads/2026/07/Matricula_2026_WEB_10_07_2026.zip', headers=UA), timeout=600).read()
    open(d + '/m.zip', 'wb').write(b)
    print(subprocess.run(f'cd {d} && unzip -o -q m.zip && 7z x -y *.rar >/dev/null; ls -la {d}', shell=True, capture_output=True, text=True).stdout)
    for fn in os.listdir(d):
        q = os.path.join(d, fn)
        if fn.lower().endswith(('.csv', '.txt')):
            print('\n===== CL', fn); print(open(q, 'rb').read(5000).decode('utf-8', 'replace'))
        elif fn.lower().endswith('.xlsx'):
            wb = openpyxl.load_workbook(q, read_only=True)
            for ws in wb.worksheets:
                print('\n===== CL', fn, 'hoja', ws.title, ws.max_row, ws.max_column)
                for f in ws.iter_rows(max_row=5, values_only=True): print('  ', f)
    b = urllib.request.urlopen(urllib.request.Request('https://www.mifuturo.cl/wp-content/uploads/2026/05/TITULADO_2025_web_27_05_2026_E.xlsx', headers=UA), timeout=600).read()
    wb = openpyxl.load_workbook(io.BytesIO(b), read_only=True)
    for ws in wb.worksheets:
        print('\n===== CL titulados hoja', ws.title, ws.max_row, ws.max_column)
        for f in ws.iter_rows(max_row=5, values_only=True): print('  ', f)
    t, _ = get('https://www.mifuturo.cl/bases-de-datos-titulados/', 2000000)
    for m in re.findall(r'[^<>]{0,300}(?:citar|licen|Creative|comercial)[^<>]{0,300}', t, re.I)[:6]: print('CL tit condiciones?', re.sub(r'\s+', ' ', m).strip())
    t, _ = get('https://datos.gob.cl/dataset/matricula-en-educacion-superior', 2000000)
    for m in re.findall(r'[^<>]{0,200}(?:licen|Creative|comercial)[^<>]{0,300}', t, re.I)[:6]: print('CL dgc condiciones?', re.sub(r'\s+', ' ', m).strip())


if len(sys.argv) > 1 and sys.argv[1] == 'latam1c':
    latam1c(); sys.exit(0)

def latam1d():
    """Cuarta vuelta (23/12/2026): contenido de los anuarios de estadísticas universitarias de Argentina (SPU) y su licencia."""
    import io, zipfile, openpyxl
    t, _ = get('https://www.argentina.gob.ar/educacion/universidades/informacion/publicaciones/anuarios', 3000000)
    for m in re.findall(r'[^<>]{0,250}(?:licen|Creative|Reconocimiento|CC BY)[^<>]{0,250}', t, re.I)[:6]: print('AR licencia?', re.sub(r'\s+', ' ', m).strip())
    for h in re.findall(r'href="([^"]*creativecommons[^"]*)"', t): print('AR cc', h)
    for u in ('https://www.argentina.gob.ar/sites/default/files/2020/04/adelanto_anuario_24_14-08.zip', 'https://www.argentina.gob.ar/sites/default/files/rv_anuario_finales_todos.zip',
              'https://www.argentina.gob.ar/sites/default/files/2020/04/anuario_csv_2022.zip'):
        try: b = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=600).read()
        except Exception as ex: print('\n===== AR', u, ex); continue
        z = zipfile.ZipFile(io.BytesIO(b))
        print(f'\n===== AR {u} ({len(b)} bytes): {len(z.namelist())} archivos')
        for i in z.infolist(): print('   ', i.filename, i.file_size)
        vistos = 0
        for i in z.infolist():
            fn = i.filename
            if not re.search(r'instituc|univers|estudiant|egres|inscript|ingres|docent|cargo', fn, re.I) or vistos >= 14: continue
            raw = z.read(fn); vistos += 1
            if fn.lower().endswith(('.csv', '.txt')):
                print(f'\n----- {fn}\n' + raw[:1800].decode('utf-8', 'replace'))
            elif fn.lower().endswith(('.xlsx', '.xlsm')):
                try:
                    wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
                    for ws in wb.worksheets[:3]:
                        print(f'\n----- {fn} hoja {ws.title} {ws.max_row}x{ws.max_column}')
                        for f in ws.iter_rows(max_row=14, values_only=True):
                            if any(x is not None for x in f): print('  ', [x for x in f][:16])
                except Exception as ex: print(fn, ex)
            elif fn.lower().endswith('.zip'):
                z2 = zipfile.ZipFile(io.BytesIO(raw)); print(f'\n----- {fn} (zip):', [(x.filename, x.file_size) for x in z2.infolist()][:40])


if len(sys.argv) > 1 and sys.argv[1] == 'latam1d':
    latam1d(); sys.exit(0)

def latam1e():
    """Quinta vuelta (23/12/2026): hojas del adelanto del Anuario 2024 de la SPU (Argentina)."""
    import io, zipfile, openpyxl
    b = urllib.request.urlopen(urllib.request.Request('https://www.argentina.gob.ar/sites/default/files/2020/04/adelanto_anuario_24_14-08.zip', headers=UA), timeout=600).read()
    z = zipfile.ZipFile(io.BytesIO(b))
    print(z.read('Nota_Adelanto_Parcial_Anuario.txt').decode('latin-1'))
    for fn in z.namelist():
        if not re.search(r'Z (1\.1|2\.1|2\.2|3\.1|3\.2|4\.)', fn): continue
        wb = openpyxl.load_workbook(io.BytesIO(z.read(fn)), read_only=True, data_only=True)
        print(f'\n===== {fn}: {len(wb.worksheets)} hojas')
        for ws in wb.worksheets:
            filas = [f for f in ws.iter_rows(max_row=40, values_only=True) if any(x is not None for x in f)]
            tit = ' | '.join(str(x) for f in filas[:3] for x in f if x)[:300]
            inst = any(re.search(r'instituci', str(x), re.I) for f in filas[:10] for x in f)
            print(f'--- hoja {ws.title} {ws.max_row}x{ws.max_column} · {tit}')
            if inst and re.search(r'estudiant|inscript|egresad|docente|cargo|alumn', tit, re.I):
                for f in filas[:16]: print('     ', [x for x in f][:14])


if len(sys.argv) > 1 and sys.argv[1] == 'latam1e':
    latam1e(); sys.exit(0)

# latam1cl (prueba en seco del SIES de Chile) retirada el 23/12/2026: licencia CC BY-NC 2.0, Adrian decidió no usarla.

def europa():
    """Francia, Reino Unido y Alemania (02/12/2026): fuentes abiertas con la oferta de cada universidad."""
    ods = 'https://data.enseignementsup-recherche.gouv.fr/api/explore/v2.1/catalog/datasets'
    for ds in ('fr-esr-parcoursup', 'fr-esr-mon_master', 'fr-esr-principaux-etablissements-enseignement-superieur'):
        ver('Francia ' + ds + ' (metadatos)', f'{ods}/{ds}', 1500)
        ver('Francia ' + ds + ' (2 filas)', f'{ods}/{ds}/records?limit=2', 5000)
    t, _ = get(f'{ods}?limit=40&where=' + urllib.parse.quote('search("master") OR search("formations")'))
    try:
        print('\nDatasets Francia:', [(x['dataset_id'], x.get('metas', {}).get('default', {}).get('records_count')) for x in json.loads(t)['results']])
    except Exception as e: print('Francia catálogo', e, t[:300])
    # Reino Unido: Discover Uni (OGL v3), descarga completa de HESA
    enlaces('UK Discover Uni dataset', 'https://www.hesa.ac.uk/support/tools-and-downloads/unistats', r'\.(zip|csv)|download')
    enlaces('UK Discover Uni dataset 2', 'https://www.hesa.ac.uk/collection/c25061/unistats_dataset', r'\.(zip|csv)|download')
    # Alemania: Hochschulkompass (HRK)
    enlaces('Alemania Hochschulkompass', 'https://www.hochschulkompass.de/hochschulen/downloads.html', r'\.(xlsx?|csv|zip)|download')
    ver('Alemania Hochschulkompass datos', 'https://www.hochschulkompass.de/hochschulen/downloads.html', 3000)
    ckan('https://www.govdata.de/ckan', 'studiengänge hochschulen')


if len(sys.argv) > 1 and sys.argv[1] == 'europa':
    europa(); sys.exit(0)
if len(sys.argv) > 1 and sys.argv[1] == 'detalle':
    detalle(); sys.exit(0)

def chile_lic():
    """Chile sin el SIES (23/12/2026): licencias de la CNA, del Mineduc y de datos.gob.cl, y lo que tiene Wikidata (CC0)."""
    for q in ('acreditacion', 'acreditación institucional', 'comision nacional de acreditacion', 'instituciones de educacion superior',
              'educacion superior', 'cna'):
        t, _ = get('https://datos.gob.cl/api/3/action/package_search?rows=25&q=' + urllib.parse.quote(q), 3000000)
        print(f'\n===== datos.gob.cl «{q}»')
        try:
            for pk in json.loads(t)['result']['results']:
                print('-', pk.get('name'), '|', pk.get('title'), '|', (pk.get('organization') or {}).get('title'), '| licencia:',
                      pk.get('license_title'), pk.get('license_id'), pk.get('license_url'), '|', (pk.get('metadata_modified') or '')[:10])
                for r in pk.get('resources', [])[:5]: print('     ·', r.get('format'), r.get('name'), r.get('url'))
        except Exception as e: print('ERROR', e, t[:300])
    t, _ = get('https://datos.gob.cl/api/3/action/license_list', 200000); print('\n===== datos.gob.cl licencias\n', t[:3000])
    t, _ = get('https://datos.gob.cl/api/3/action/organization_list?all_fields=true&limit=400', 2000000)
    try: print('\n===== datos.gob.cl organizaciones educación:', [(o.get('name'), o.get('title'), o.get('package_count')) for o in json.loads(t)['result'] if re.search(r'educ|acredit|cna|mineduc|superior', (o.get('name') or '') + (o.get('title') or ''), re.I)])
    except Exception as e: print('ERROR orgs', e, t[:200])
    for nom, u in (('CNA inicio', 'https://www.cnachile.cl/'), ('CNA buscador', 'https://www.cnachile.cl/Paginas/buscador-avanzado.aspx'),
                   ('CNA acreditación institucional', 'https://www.cnachile.cl/Paginas/Acreditacion-institucional.aspx'),
                   ('Mineduc datos abiertos', 'https://datosabiertos.mineduc.cl/'), ('Mineduc datos abiertos ES', 'https://datosabiertos.mineduc.cl/educacion-superior/'),
                   ('Mineduc directorio ES', 'https://datosabiertos.mineduc.cl/directorio-de-instituciones-de-educacion-superior/'),
                   ('Acreditación Mineduc', 'https://www.mifuturo.cl/acreditacion/')):
        t, ct = get(u, 3000000)
        print(f'\n===== {nom} {u} [{ct}] {len(t)} car.', t[:200].replace('\n', ' ') if t.startswith('ERROR') else '')
        pl = re.sub(r'<[^>]+>', ' ', re.sub(r'(?s)<(script|style)[^>]*>.*?</\1>', ' ', t)); pl = re.sub(r'\s+', ' ', pl)
        for m in re.finditer(r'(?i)(licen|creative|commons|derechos reservados|t.rminos|condiciones de uso|reutiliz|copyright|©|cc[ -]by|atribuci)', pl):
            print('   texto:', pl[max(0, m.start() - 160):m.end() + 200])
        for h in sorted(set(re.findall(r'href="([^"]+)"', t))):
            if re.search(r'buscador|acredit|t.rmino|legal|licen|datos|xls|csv|json|_api|descarg|transparen|directorio', h, re.I): print('   enlace:', h)
    sp = """SELECT ?u ?uLabel ?est ?fecha ?fund ?tipo ?tipoLabel ?miembro ?miembroLabel ?sedeLabel WHERE {
      ?u wdt:P17 wd:Q298; wdt:P31/wdt:P279* wd:Q38723 .
      OPTIONAL { ?u p:P2196 ?s . ?s ps:P2196 ?est . OPTIONAL { ?s pq:P585 ?fecha } }
      OPTIONAL { ?u wdt:P571 ?fund } OPTIONAL { ?u wdt:P31 ?tipo } OPTIONAL { ?u wdt:P463 ?miembro } OPTIONAL { ?u wdt:P131 ?sede }
      SERVICE wikibase:label { bd:serviceParam wikibase:language "es,en". } }"""
    t, _ = get('https://query.wikidata.org/sparql?format=json&query=' + urllib.parse.quote(sp), 30000000)
    try:
        import collections
        fs = json.loads(t)['results']['bindings']; v = lambda x, k: (x.get(k) or {}).get('value', '')
        us = {v(x, 'u') for x in fs}; con_est = {v(x, 'u') for x in fs if v(x, 'est')}
        print(f'\n===== Wikidata Chile: {len(us)} instituciones · con estudiantes {len(con_est)} · con fundación {len({v(x, "u") for x in fs if v(x, "fund")})}')
        print('tipos:', collections.Counter(v(x, 'tipoLabel') for x in {(v(x, 'u'), v(x, 'tipoLabel')): x for x in fs}.values()).most_common(20))
        print('miembro de:', collections.Counter(v(x, 'miembroLabel') for x in {(v(x, 'u'), v(x, 'miembroLabel')): x for x in fs}.values()).most_common(20))
        vis = set()
        for x in fs:
            if v(x, 'est') and (v(x, 'u'), v(x, 'est')) not in vis:
                vis.add((v(x, 'u'), v(x, 'est'))); print('  est', v(x, 'u').split('/')[-1], v(x, 'uLabel'), v(x, 'est'), v(x, 'fecha')[:10])
    except Exception as e: print('ERROR Wikidata', e, t[:300])


if len(sys.argv) > 1 and sys.argv[1] == 'chile_lic':
    chile_lic(); sys.exit(0)

def curl_ca(u, n=3000000):
    """curl con la cadena completada por el AIA del certificado (la CNA no envía el intermedio); nunca sin verificar."""
    import subprocess, tempfile
    r = subprocess.run(['curl', '-sSL', '-m', '90', '-A', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0', u], capture_output=True)
    if r.returncode == 0: return r.stdout[:n].decode('utf-8', 'replace')
    host = urllib.parse.urlparse(u).hostname; d = tempfile.mkdtemp()
    sc = subprocess.run(f'echo | openssl s_client -connect {host}:443 -servername {host} -showcerts 2>/dev/null | openssl x509 -noout -text', shell=True, capture_output=True, text=True).stdout
    aia = re.findall(r'CA Issuers - URI:(\S+)', sc); print('   AIA:', aia, '| curl:', r.stderr.decode()[:200])
    if not aia: return 'ERROR sin AIA'
    subprocess.run(f'curl -sS {aia[0]} -o {d}/i.der && (openssl x509 -inform DER -in {d}/i.der -out {d}/i.pem || cp {d}/i.der {d}/i.pem) && cat /etc/ssl/certs/ca-certificates.crt {d}/i.pem > {d}/ca.pem', shell=True)
    r = subprocess.run(['curl', '-sSL', '-m', '90', '--cacert', f'{d}/ca.pem', '-A', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0', u], capture_output=True)
    return r.stdout[:n].decode('utf-8', 'replace') if r.returncode == 0 else 'ERROR ' + r.stderr.decode()[:300]


def chile_lic2():
    """Segunda vuelta (23/12/2026): términos de la CNA y licencia de cada conjunto en datosabiertos.mineduc.cl."""
    pats = r'(?i)(licen|creative|commons|derechos reservados|t.rminos|condiciones|reutiliz|copyright|©|cc[ -]by|atribuci|propiedad intelectual)'
    def mira(nom, t, enl=r'buscador|acredit|t.rmino|legal|licen|xls|csv|zip|rar|json|_api|descarg|transparen|directorio|instituc'):
        print(f'\n===== {nom} {len(t)} car.', t[:300].replace('\n', ' ') if t.startswith('ERROR') else '')
        pl = re.sub(r'<[^>]+>', ' ', re.sub(r'(?s)<(script|style)[^>]*>.*?</\1>', ' ', t)); pl = re.sub(r'\s+', ' ', pl)
        vis = set()
        for m in re.finditer(pats, pl):
            fr = pl[max(0, m.start() - 200):m.end() + 260]
            if fr[:60] not in vis: vis.add(fr[:60]); print('   texto:', fr)
        for h in sorted(set(re.findall(r'href="([^"]+)"', t)))[:150]:
            if re.search(enl, h, re.I): print('   enlace:', h)
    for u in ('https://www.cnachile.cl/', 'https://www.cnachile.cl/Paginas/buscador-avanzado.aspx', 'https://www.cnachile.cl/Paginas/Inicio.aspx',
              'https://www.cnachile.cl/Paginas/Acreditacion-institucional.aspx', 'https://www.cnachile.cl/Paginas/transparencia.aspx',
              "https://www.cnachile.cl/_api/web/lists?$select=Title,ItemCount&$top=200"):
        mira('CNA ' + u, curl_ca(u))
    for u in ('https://datosabiertos.mineduc.cl/asignaciones-de-becas-y-creditos-en-educacion-superior/', 'https://datosabiertos.mineduc.cl/postulaciones-a-becas-y-creditos-en-educacion-superior/',
              'https://datosabiertos.mineduc.cl/pruebas-de-admision-a-la-educacion-superior/', 'https://datosabiertos.mineduc.cl/matricula-en-educacion-superior/',
              'https://datosabiertos.mineduc.cl/wp-json/wp/v2/pages/2077', 'https://datosabiertos.mineduc.cl/?s=licencia'):
        t, _ = get(u, 3000000); mira('Mineduc ' + u, t)
    for pk in ('asignaciones-fuas', 'matricula-en-educacion-superior'):
        t, _ = get('https://datos.gob.cl/api/3/action/package_show?id=' + pk, 200000)
        try:
            x = json.loads(t)['result']; print(f'\n===== datos.gob.cl {pk}:', {k: x.get(k) for k in ('license_title', 'license_url', 'author', 'maintainer', 'notes', 'extras')})
        except Exception as e: print('ERROR', pk, e, t[:200])


if len(sys.argv) > 1 and sys.argv[1] == 'chile_lic2':
    chile_lic2(); sys.exit(0)

def chile_datos():
    """Tercera vuelta (23/12/2026): estructura de las bases CC BY del Mineduc (PAES 2026 del DEMRE y asignaciones de beneficios 2025)."""
    import subprocess, tempfile, collections, csv, io
    us = ['https://datosabiertos.mineduc.cl/wp-content/uploads/2026/07/PAES-2026-Oferta-Definitiva-Programas.rar',
          'https://datosabiertos.mineduc.cl/wp-content/uploads/2026/07/PAES-2026-Matricula.rar',
          'https://datosabiertos.mineduc.cl/wp-content/uploads/2026/07/PAES-2026-Postulantes.rar',
          'https://datosabiertos.mineduc.cl/wp-content/uploads/2026/02/Asignaciones-a-Becas-y-Creditos-2025.rar']
    for u in us:
        d = tempfile.mkdtemp()
        r = subprocess.run(f'cd {d} && curl -sSL -m 600 -o b.rar "{u}" && ls -la b.rar && 7z x -y b.rar >/dev/null; find . -type f | head -20', shell=True, capture_output=True, text=True)
        print(f'\n===== {u}\n{r.stdout}{r.stderr[:300]}')
        for raiz, _, fs in os.walk(d):
            for fn in fs:
                if fn == 'b.rar': continue
                ruta = os.path.join(raiz, fn)
                print(f'--- {fn} ({os.path.getsize(ruta)} bytes)')
                if not re.search(r'\.(csv|txt)$', fn, re.I): continue
                b = open(ruta, 'rb').read()
                try: t = b.decode('utf-8')
                except UnicodeDecodeError: t = b.decode('latin-1')
                sep = ';' if t[:3000].count(';') > t[:3000].count(',') else ','
                filas = list(csv.reader(io.StringIO(t), delimiter=sep))
                cab = filas[0]; print('filas', len(filas) - 1, '| sep', sep, '| columnas', cab)
                for f in filas[1:4]: print('   ', f)
                for k, c in enumerate(cab):
                    if re.search(r'INST|IES|UNIV|BENEF|TIPO|ESTADO|VIA|ANIO|AÑO|NIVEL|PREF|VACANT|CUPO', c, re.I):
                        cnt = collections.Counter(f[k] for f in filas[1:] if len(f) > k)
                        print(f'   {c}: {len(cnt)} valores ·', cnt.most_common(12))
        subprocess.run(['rm', '-rf', d])


if len(sys.argv) > 1 and sys.argv[1] == 'chile_datos':
    chile_datos(); sys.exit(0)

if len(sys.argv) > 1 and sys.argv[1] == 'chile_seco':   # prueba en seco de univ/chile_cifras.py (23/12/2026)
    import subprocess
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'pypdf'])
    os.environ['SECO'] = '1'
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    import chile_cifras; chile_cifras.main(); sys.exit(0)


if __name__ == "__main__" and len(sys.argv) == 1:
    # Colombia: SNIES (Ministerio de Educación) en datos.gov.co
    socrata('www.datos.gov.co', 'upr9-nkiz')
    socrata('www.datos.gov.co', 'n5yy-8nav')
    # Chile: el SIES (mifuturo.cl) no se usa desde el 23/12/2026 (licencia no comercial); Chile sale del DEMRE (univ/chile_cifras.py)
    ckan('https://datos.gob.cl', 'oferta academica educacion superior')
    # Perú: SUNEDU / Minedu
    ckan('https://www.datosabiertos.gob.pe', 'sunedu universidades')
    ckan('https://www.datosabiertos.gob.pe', 'programas de estudio universidades licenciadas')
    # Argentina: Ministerio de Capital Humano (SIU / Departamento de Información Universitaria)
    ckan('https://datos.gob.ar', 'oferta academica universitaria')
    ckan('https://datos.gob.ar', 'instituciones universitarias')
    # México: SEP / ANUIES
    ckan('https://www.datos.gob.mx', 'instituciones de educacion superior')
    ckan('https://www.datos.gob.mx', 'anuies programas licenciatura')
    # Brasil: e-MEC (Ministério da Educação)
    ckan('https://dados.gov.br/dados', 'e-mec cursos instituicoes')
    enlaces('Brasil dados abertos MEC', 'https://dadosabertos.mec.gov.br/indicadores-sobre-ensino-superior', r'\.(csv|zip|xlsx?)')
