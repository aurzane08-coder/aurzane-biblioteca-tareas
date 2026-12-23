# Se ejecuta por tandas hasta tener las 62 páginas de la API (con SCORECARD_KEY, todo de una vez); después solo una vez al mes.
"""Datos oficiales de las universidades de Estados Unidos: College Scorecard (Departamento de Educación de EE. UU.).
Fuente: API oficial del College Scorecard (api.data.gov), los mismos datos públicos que https://collegescorecard.ed.gov/data/.
Une cada institución con su ficha de AURZANE por el dominio de su web oficial y, si no, por nombre + ciudad.
Solo se guardan cifras que publica la fuente; ninguna se calcula ni se estima.
Salida: univ/data/scorecard.json  {id de la ficha: {campos}}  +  univ/data/scorecard.log (cobertura)."""
import json, gzip, os, re, sys, unicodedata, urllib.request, urllib.parse, urllib.error

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
PAGINA = 'https://collegescorecard.ed.gov/data/'
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AURZANE-datos/1.0 (+https://aurzane.com)'}
CAMPOS = {   # columna oficial -> nombre en AURZANE
    'UNITID': 'unitid', 'INSTNM': 'nombre_oficial', 'CITY': 'ciudad', 'STABBR': 'estado', 'INSTURL': 'web',
    'CONTROL': 'control', 'HIGHDEG': 'grado_max', 'UGDS': 'estudiantes_grado', 'ADM_RATE': 'admision',
    'SATVR25': 'sat_lec_25', 'SATVR75': 'sat_lec_75', 'SATMT25': 'sat_mat_25', 'SATMT75': 'sat_mat_75',
    'ACTCM25': 'act_25', 'ACTCM75': 'act_75', 'TUITIONFEE_IN': 'matricula_estado', 'TUITIONFEE_OUT': 'matricula_fuera',
    'NPT4_PUB': 'precio_neto_pub', 'NPT4_PRIV': 'precio_neto_priv', 'PCTPELL': 'beca_pell', 'C150_4': 'graduacion_6',
    'RET_FT4': 'permanencia', 'MD_EARN_WNE_P10': 'salario_10', 'GRAD_DEBT_MDN': 'deuda_mediana', 'LATITUDE': 'lat', 'LONGITUDE': 'lon',
}


def norm(s):
    s = unicodedata.normalize('NFKD', (s or '').lower()).encode('ascii', 'ignore').decode()
    s = re.sub(r'\b(the|of|at|and|university|college|universidad|de|la|del|el)\b', ' ', s.replace('&', ' '))
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


def dominio(u):
    u = re.sub(r'^https?://', '', (u or '').strip().lower()).split('/')[0]
    return re.sub(r'^www\d?\.', '', u)


API = 'https://api.data.gov/ed/collegescorecard/v1/schools'
# columna de la API oficial -> nombre en AURZANE (mismas cifras que el archivo descargable)
API_CAMPOS = {
    'id': 'unitid', 'school.name': 'nombre_oficial', 'school.city': 'ciudad', 'school.state': 'estado', 'school.school_url': 'web',
    'school.ownership': 'control', 'school.degrees_awarded.highest': 'grado_max', 'latest.student.size': 'estudiantes_grado',
    'latest.admissions.admission_rate.overall': 'admision',
    'latest.admissions.sat_scores.25th_percentile.critical_reading': 'sat_lec_25', 'latest.admissions.sat_scores.75th_percentile.critical_reading': 'sat_lec_75',
    'latest.admissions.sat_scores.25th_percentile.math': 'sat_mat_25', 'latest.admissions.sat_scores.75th_percentile.math': 'sat_mat_75',
    'latest.admissions.act_scores.25th_percentile.cumulative': 'act_25', 'latest.admissions.act_scores.75th_percentile.cumulative': 'act_75',
    'latest.cost.tuition.in_state': 'matricula_estado', 'latest.cost.tuition.out_of_state': 'matricula_fuera',
    'latest.cost.avg_net_price.public': 'precio_neto_pub', 'latest.cost.avg_net_price.private': 'precio_neto_priv',
    'latest.aid.pell_grant_rate': 'beca_pell', 'latest.completion.completion_rate_4yr_150nt': 'graduacion_6',
    'latest.student.retention_rate.four_year.full_time': 'permanencia', 'latest.earnings.10_yrs_after_entry.median': 'salario_10',
    'latest.aid.median_debt.completers.overall': 'deuda_mediana', 'location.lat': 'lat', 'location.lon': 'lon',
}
# 23/12/2026: más datos oficiales para las fichas en inglés y en español (informe de calidad: fichas de pequeños colleges con 15 a 40
# palabras propias). Los centros de menos de 4 años publican su graduación y permanencia en columnas propias (C150_L4, RET_FT_L4),
# que antes no se bajaban: por eso muchas fichas de community colleges y escuelas técnicas salían casi vacías.
API_EXTRA = {
    'latest.cost.attendance.academic_year': 'coste_total', 'latest.aid.federal_loan_rate': 'prestamo_fed',
    'latest.student.part_time_share': 'tiempo_parcial', 'latest.student.demographics.women': 'mujeres', 'latest.student.share_25_older': 'mayores_25',
    'latest.earnings.6_yrs_after_entry.median': 'salario_6', 'latest.completion.completion_rate_less_than_4yr_150nt': 'graduacion_l4',
    'latest.student.retention_rate.lt_four_year.full_time': 'permanencia_l4', 'school.online_only': 'solo_online', 'school.locale': 'localidad',
    'school.minority_serving.historically_black': 'hbcu', 'school.minority_serving.tribal': 'tribal',
    'latest.cost.net_price.public.by_income_level.0-30000': 'neto_bajo_pub', 'latest.cost.net_price.private.by_income_level.0-30000': 'neto_bajo_priv',
    'school.ft_faculty_rate': 'profesores_tc', 'school.faculty_salary': 'salario_prof', 'school.degrees_awarded.predominant': 'grado_pred',
    'latest.student.grad_students': 'estudiantes_posgrado', 'latest.aid.median_debt.completers.monthly_payments': 'cuota_mensual',
}
CRUDO = os.path.join(D, 'scorecard_crudo.json.gz')   # páginas ya bajadas: sin clave propia la API deja ~10 consultas por hora


def _consulta(clave, pagina, campos, por_pagina=100):
    q = urllib.parse.urlencode({'api_key': clave, 'school.operating': 1, 'per_page': por_pagina, 'page': pagina, 'fields': ','.join(campos)})
    return json.loads(urllib.request.urlopen(urllib.request.Request(API + '?' + q, headers=UA), timeout=90).read())


def campos_validos(clave):
    """Columnas extra que la API acepta (si cambia el nombre de una, se deja fuera esa sola y el resto sigue)."""
    try: _consulta(clave, 0, list(API_CAMPOS) + list(API_EXTRA), 1); return list(API_EXTRA)
    except urllib.error.HTTPError as e:
        if e.code != 400: raise
    ok = []
    for c in API_EXTRA:
        try: _consulta(clave, 0, ['id', c], 1); ok.append(c)
        except urllib.error.HTTPError as e:
            if e.code != 400: raise
            print('Columna no aceptada por la API (se omite):', c)
    return ok


def descargar():
    """Baja todas las instituciones abiertas de la API oficial, por páginas de 100, y continúa donde lo dejó.
    Con la clave gratuita de api.data.gov (secreto SCORECARD_KEY) baja todo de una vez; sin ella usa DEMO_KEY poco a poco.
    23/12/2026: al empezar un mes nuevo (o al cambiar las columnas) NO se tiran las páginas viejas: se siguen usando hasta que
    llegan las nuevas, para que ninguna ficha pierda sus datos mientras dura la descarga."""
    import time, datetime
    clave = os.environ.get('SCORECARD_KEY') or 'DEMO_KEY'
    mes = datetime.date.today().strftime('%Y-%m')
    estado = json.load(gzip.open(CRUDO)) if os.path.exists(CRUDO) else {'paginas': {}, 'total': None}
    firma = mes + '|' + ','.join(sorted(API_EXTRA))
    if estado.get('firma') != firma:
        try: extra = campos_validos(clave)
        except Exception as e: print('Pausa de la API:', e); extra = None
        if extra is not None:
            viejas = list(estado.get('viejas') or []) + list((estado.get('paginas') or {}).values())
            estado = {'paginas': {}, 'total': None, 'mes': mes, 'firma': firma, 'extra': extra, 'viejas': viejas}
    extra = estado.get('extra') or []
    campos = list(API_CAMPOS) + extra
    hechas = 0
    while True:
        tot = estado['total']; faltan = [p for p in range((tot + 99) // 100 if tot else 1) if str(p) not in estado['paginas']]
        if not faltan: break
        if clave == 'DEMO_KEY' and hechas >= 9: break
        p = faltan[0]
        try: r = _consulta(clave, p, campos)
        except Exception as e: print('Pausa de la API:', e); break
        estado['total'] = r['metadata']['total']; estado['paginas'][str(p)] = r['results']; hechas += 1
        print(f'Página {p + 1} de {(estado["total"] + 99) // 100}', flush=True)
        time.sleep(1 if clave != 'DEMO_KEY' else 2)
    tot = estado['total'] or 0
    completo = bool(tot) and len(estado['paginas']) >= (tot + 99) // 100
    if completo: estado.pop('viejas', None)
    json.dump(estado, gzip.open(CRUDO, 'wt', encoding='utf-8'), separators=(',', ':'))
    MAPA = dict(API_CAMPOS, **API_EXTRA)
    por_id = {}
    for lst in (estado.get('viejas') or []) + list(estado['paginas'].values()):   # las nuevas pisan a las viejas
        for x in lst:
            f = {MAPA[k]: v for k, v in x.items() if k in MAPA}
            if f.get('unitid') is not None: por_id[f['unitid']] = f
    return completo, len(estado['paginas']), (tot + 99) // 100, list(por_id.values())


def num(v):
    if v in (None, '', 'NULL', 'PrivacySuppressed', 'PS'): return None
    try:
        x = float(v); return int(x) if x.is_integer() else round(x, 4)
    except ValueError: return None


def main():
    U = json.load(gzip.open(os.path.join(D, 'sb_universidades.json.gz')))
    us = [u for u in U if u.get('pais') == 'Estados Unidos']
    completo, hechas, total_p, filas = descargar()
    # 19/11/2026: aunque falten páginas, se unen ya las que hay (las fichas ganan datos poco a poco)
    if not completo: print(f'Faltan páginas ({hechas} de {total_p}); se unen las que ya hay y se sigue en la próxima ejecución.')
    url = API
    por_dom, por_nom = {}, {}
    n_total = len(filas)
    for x in filas:
        d = dominio(x.get('web'))
        if d: por_dom.setdefault(d, []).append(x)
        por_nom.setdefault((norm(x.get('nombre_oficial')), norm(x.get('ciudad'))), []).append(x)
        por_nom.setdefault((norm(x.get('nombre_oficial')), ''), []).append(x)
    out, como = {}, {'dominio': 0, 'nombre_ciudad': 0, 'nombre': 0}
    for u in us:
        c = None
        d = dominio(u.get('sitio_web'))
        if d and len(por_dom.get(d, [])) == 1: c = por_dom[d][0]; como['dominio'] += 1
        if not c:
            l = por_nom.get((norm(u['nombre']), norm(u.get('ciudad'))), [])
            if len(l) == 1: c = l[0]; como['nombre_ciudad'] += 1
        if not c:
            l = por_nom.get((norm(u['nombre']), ''), [])
            if len(l) == 1: c = l[0]; como['nombre'] += 1
        if c: out[u['id']] = {k: v for k, v in c.items() if v not in (None, '')}
    json.dump({'fuente': url, 'pagina': PAGINA, 'universidades': out}, open(os.path.join(D, 'scorecard.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    con = lambda k: sum(1 for v in out.values() if k in v)
    log = (f'College Scorecard: {n_total} instituciones en la fuente; {len(out)} de {len(us)} fichas de EE. UU. unidas '
           f'(dominio {como["dominio"]}, nombre y ciudad {como["nombre_ciudad"]}, solo nombre {como["nombre"]}).\n'
           f'Con tasa de admisión {con("admision")}, matrícula {con("matricula_fuera")}, precio neto {con("precio_neto_pub") + con("precio_neto_priv")}, '
           f'SAT {con("sat_mat_25")}, graduación {con("graduacion_6")}, salario a 10 años {con("salario_10")}, becas Pell {con("beca_pell")}.')
    if not completo: log = f'College Scorecard: bajadas {hechas} de {total_p} páginas; se sigue en la próxima hora.\n' + log
    open(os.path.join(D, 'scorecard.log'), 'w', encoding='utf-8').write(log + '\n'); print(log)


if __name__ == '__main__':
    main()
