"""Cifras oficiales de las universidades de Chile SOLO con datos de licencia comercial (23/12/2026, pedido de Adrian).
Las webs de AURZANE llevan anuncios, así que en Chile NO se usan las bases del SIES (mifuturo.cl: matrícula, titulados y personal
académico), que datos.gob.cl publica con licencia CC BY-NC 2.0 (no comercial); ver la nota de Chile en univ/nacionales.py.

Fuente usada: DEMRE (Universidad de Chile) y Subsecretaría de Educación Superior, «Pruebas de admisión a la educación superior»
(Proceso de Admisión PAES del año más reciente), en datosabiertos.mineduc.cl. En el catálogo oficial datos.gob.cl este conjunto
(pruebas-de-admision-a-la-educacion-superior) tiene licencia Creative Commons Atribución (CC BY): uso comercial permitido citando
la fuente. El script lo comprueba en cada ejecución: si la licencia deja de permitir el uso comercial, borra las cifras de Chile.
De sus tres bases (oferta definitiva de programas, postulaciones y matrícula) salen, por universidad del Sistema de Acceso:
  plz  vacantes regulares de primer año (1.º y 2.º semestre) de todas sus carreras;
  sol  postulaciones válidas en primera preferencia (vía regular);
  nue  estudiantes nuevos de primer año de la base de matrícula del proceso (todas sus vías de ingreso; el diccionario del DEMRE
       no explica los códigos de VIA_INGRESO, así que no se separan). Puede no incluir a quien entró por vías propias de la universidad.
Solo entran las universidades del Sistema de Acceso (unas 47): IP, CFT y academias no admiten por la PAES.
Emparejamiento: código de la institución en el código de carrera de la oferta (I<código>S...), el mismo código oficial que tienen
las fichas (universidades_paginas.json, 8.º campo); nada por parecido de nombre.

Descartado (23/12/2026):
  - CNA (cnachile.cl, buscador de acreditaciones): su web no publica ninguna licencia ni condiciones de reutilización y la CNA no
    tiene conjuntos en datos.gob.cl; sin licencia clara, no se usa.
  - Asignaciones de becas y créditos (Mineduc, CC BY): no trae la institución, no sirve por universidad.
  - Wikidata (CC0): ya se usa en «Sobre la universidad» (univ/universidades_info.py: fundación y estudiantes); solo 6 instituciones
    chilenas tienen número de estudiantes en Wikidata, así que no se repite aquí.
Salida: univ/data/chile_cifras.json {fuente: {...}, universidades: {clave: {f: 'cl', curso, plz, sol, nue}}} y chile_cifras.log.

Oferta de carreras (23/12/2026, pedido de Adrian): la misma descarga deja también univ/data/chile_oferta.json, la «Oferta definitiva
de programas» del Proceso de Admisión, que sustituye en las fichas a la oferta académica del SIES (que ya no se usa):
  {fuente: {...}, instituciones: {código de la institución: {ciudad, carreras: [{cod, n, sede, pond, v1, v2, bea, pace, sc1,
   prom_min, pond_min, ped, corte, sol, mat}]}}}
  pond      ponderaciones de la carrera (NEM, Ranking, Competencia Lectora, M1, Historia, Ciencias, M2), en %;
  v1, v2    vacantes regulares del 1.er y 2.º semestre; bea, pace, sc1: vacantes BEA, PACE y sobrecupo del 1.er semestre;
  prom_min  promedio mínimo de postulación (Competencia Lectora y M1); pond_min: puntaje ponderado mínimo de la carrera;
  corte     puntaje ponderado del último seleccionado en la vía regular (base de postulaciones, estado 24);
  sol, mat  postulaciones válidas en primera preferencia y matriculados de primer año en la carrera.
gen.py lo junta con univ/data/chile_instituciones.json (nombre, tipo y código de cada institución, sin datos del SIES).
gen.py lo junta con las cifras nacionales (bloque «en cifras oficiales») y los textos propios lo reciben igual que en los demás países.
La red de las sesiones de trabajo bloquea esos dominios: se ejecuta en GitHub (univ-nacionales.yml, cada mes).
Uso: python3 univ/chile_cifras.py   (SECO=1: no guarda; CL_CRUDO=carpeta de descargas, por defecto /tmp/cl-crudo)"""
import collections, csv, datetime, io, json, os, re, subprocess, sys, urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen'))
from acentos import acentuar  # noqa: E402   mismo diccionario de tildes que las fichas

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
CRUDO = os.environ.get('CL_CRUDO') or '/tmp/cl-crudo'
F_OFERTA = os.path.join(D, 'chile_oferta.json')
PAG = 'https://datosabiertos.mineduc.cl/pruebas-de-admision-a-la-educacion-superior/'
CKAN = 'https://datos.gob.cl/api/3/action/package_show?id=pruebas-de-admision-a-la-educacion-superior'
LIC_OK = {'cc-by', 'cc-by-4.0', 'cc-zero', 'cc0', 'odc-pddl', 'odc-by', 'other-pd', 'cc-by-sa', 'cc-by-sa-4.0'}
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AURZANE-datos/1.0 (+https://aurzane.com)'}
HOY = datetime.date.today()
log = []


def p(*a):
    t = ' '.join(str(x) for x in a); print(t, flush=True); log.append(t)


def pedir(u, t=300):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t) as r: return r.read()


def licencia():
    """La licencia del conjunto en datos.gob.cl: (id, título, url)."""
    x = json.loads(pedir(CKAN, 60))['result']
    return (x.get('license_id') or '').lower(), x.get('license_title') or '', x.get('license_url') or ''


def bases():
    """Las tres bases del año más reciente que tenga las tres publicadas: {'oferta': ruta, 'postulantes': ruta, 'matricula': ruta}, año."""
    h = pedir(PAG, 120).decode('utf-8', 'replace')
    us = set(re.findall(r'href="(https://datosabiertos\.mineduc\.cl/wp-content/uploads/[^"]+\.(?:rar|zip))"', h))
    por = collections.defaultdict(dict)
    for u in us:
        m = re.search(r'PAES[-_](20\d\d)[-_](Oferta-Definitiva-Programas|Matricula|Postulantes(?:[-_]Totales)?)\.', u, re.I)
        if m: por[int(m.group(1))][{'o': 'oferta', 'm': 'matricula', 'p': 'postulantes'}[m.group(2)[0].lower()]] = u
    anio = max((a for a, v in por.items() if len(v) == 3), default=None)
    if not anio: raise RuntimeError('no hay un año con las tres bases (oferta, postulantes, matrícula)')
    os.makedirs(CRUDO, exist_ok=True)
    rutas = {}
    for k, u in por[anio].items():
        d = os.path.join(CRUDO, f'{anio}-{k}')
        if not os.path.isdir(d):
            os.makedirs(d)
            open(os.path.join(d, 'b.bin'), 'wb').write(pedir(u, 900))
            subprocess.run(['7z', 'x', '-y', 'b.bin'], cwd=d, check=True, capture_output=True)
        cs = [os.path.join(r, f) for r, _, fs in os.walk(d) for f in fs if f.lower().endswith('.csv')]
        if not cs: raise RuntimeError(f'{u}: sin CSV')
        rutas[k] = max(cs, key=os.path.getsize)
        p(f'  {k}: {u} → {os.path.basename(rutas[k])}')
        pdfs = [os.path.join(r, f) for r, _, fs in os.walk(d) for f in fs if f.lower().endswith('.pdf')]
        if pdfs: diccionario(pdfs[0], 'ESTADO_PREF' if k == 'postulantes' else 'VIA_INGRESO' if k == 'matricula' else 'VAC_1ER')
    return rutas, anio


def diccionario(pdf, var):
    """Del diccionario de variables (PDF) se apuntan en el registro los códigos de la variable, para revisar los filtros."""
    try:
        from pypdf import PdfReader
        t = '\n'.join(pg.extract_text() or '' for pg in PdfReader(pdf).pages)
        i = t.find(var)
        p(f'  diccionario {var}:', re.sub(r'\s+', ' ', t[i:i + 2500]) if i >= 0 else '(no aparece)')
        j = t.find('ANEXO')
        if j >= 0: p('  anexo:', re.sub(r'\s+', ' ', t[j:j + 2500]))
    except Exception as ex: p('  diccionario:', ex)


def leer(ruta):
    b = open(ruta, 'rb').read()
    try: t = b.decode('utf-8-sig')
    except UnicodeDecodeError: t = b.decode('latin-1')
    sep = ';' if t[:3000].count(';') > t[:3000].count(',') else ','
    return csv.DictReader(io.StringIO(t), delimiter=sep)


def n(v):
    v = str(v or '').strip()
    return int(v) if v.isdigit() else 0


def num(v):
    """«712,35», «712.35» → 712.35; vacío o «NA» → None."""
    v = str(v or '').strip().replace(',', '.')
    try: return float(v)
    except ValueError: return None


MENORES = {'de', 'del', 'la', 'las', 'los', 'y', 'e', 'en', 'o', 'u', 'a', 'el', 'para', 'con', 'por', 'al', 'mención', 'menciones'}


def cap(t):
    """«INGENIERÍA CIVIL EN MINAS» → «Ingeniería Civil en Minas», con las tildes que faltan."""
    t = re.sub(r'\s+', ' ', str(t or '')).strip()
    letras = [c for c in t if c.isalpha()]
    if letras and sum(c.isupper() for c in letras) >= 0.8 * len(letras):
        k = [0]
        def r(m):
            w = m.group(0); i = k[0]; k[0] += 1
            if re.fullmatch(r'[ivx]{1,4}', w) and w != 'vi' or w in ('uc', 'tic'): return w.upper()
            return w if i and w in MENORES else w[:1].upper() + w[1:]
        t = re.sub(r'[^\W\d_]+', r, t.lower())
    return acentuar(t, forzar=True)


# Estados de una postulación válida (anexo I del diccionario del DEMRE): 24 en lista de seleccionados, 25 en lista de espera y
# 26 seleccionado en una preferencia anterior (no se da en la primera). El resto no cumple requisitos o le falta algún puntaje.
VALIDAS = {'24', '25', '26'}


def cifras():
    rutas, anio = bases()
    inst_carr, nom_inst, plz = {}, {}, collections.Counter()
    sin_cod = collections.defaultdict(list)
    carr = {}   # oferta de carreras por código de carrera (chile_oferta.json)
    for x in leer(rutas['oferta']):
        c, uni = (x.get('COD_CARRERA') or '').strip(), (x.get('UNIVERSIDAD') or '').strip()
        if c:
            pond = {k: int(num(x.get(k))) for k in ('NEM', 'RANKING', 'CLEC', 'M1', 'HSCO', 'CIEN', 'M2') if num(x.get(k))}
            fila = {'cod': c, 'n': cap(x.get('CARRERA')), 'sede': cap(x.get('LUGAR_IMPARTE')), 'pond': pond, 'v1': n(x.get('VAC_1ER')), 'v2': n(x.get('VAC_2DO')),
                    'bea': n(x.get('BEA')), 'pace': n(x.get('PACE')), 'sc1': n(x.get('SOBRECUPOS_1ER')), 'prom_min': n(x.get('PROM_MIN_POST')),
                    'pond_min': n(x.get('POND_MIN_POST')), 'ped': (x.get('PEDAGOGIA') or '').strip().upper() == 'S'}
            carr[c] = {k: v for k, v in fila.items() if v}
        m = re.match(r'^I(\d+)S', (x.get('COD_SIES') or '').strip())
        if m: inst_carr[c] = m.group(1); nom_inst.setdefault(m.group(1), uni)
        else: sin_cod[uni].append(c)
        plz[(c, uni)] += n(x.get('VAC_1ER')) + n(x.get('VAC_2DO'))
    por_nom = {v: k for k, v in nom_inst.items()}
    for uni, cs in sin_cod.items():   # carreras nuevas sin código de carrera del SIES: la institución es la misma de su universidad
        for c in cs:
            if uni in por_nom: inst_carr[c] = por_nom[uni]
            else: p(f'  sin código de institución: {uni} ({c})')
    regs = collections.defaultdict(lambda: {'plz': 0, 'sol': 0, 'nue': 0})
    for (c, _), v in plz.items():
        if c in inst_carr: regs[inst_carr[c]]['plz'] += v
    est, corte, sol_c, muestra = collections.Counter(), {}, collections.Counter(), []
    for x in leer(rutas['postulantes']):
        if (x.get('TIPO_PREF') or '').strip() != 'REGULAR': continue
        e = (x.get('ESTADO_PREF') or '').strip(); cc = (x.get('COD_CARRERA_PREF') or '').strip()
        if e == '24':   # en lista de seleccionados: el puntaje más bajo es el del último seleccionado
            pt = num(x.get('PTJE_PREF'))
            if pt is not None:
                if len(muestra) < 8: muestra.append(x.get('PTJE_PREF'))
                if cc not in corte or pt < corte[cc]: corte[cc] = pt
        if (x.get('ORDEN_PREF') or '').strip() != '1': continue
        est[e] += 1
        i = inst_carr.get(cc)
        if e in VALIDAS:
            sol_c[cc] += 1
            if i: regs[i]['sol'] += 1
    p('  estados de las primeras preferencias regulares:', est.most_common(25))
    sin, vias, mat_c = 0, collections.Counter(), collections.Counter()
    for x in leer(rutas['matricula']):
        vias[((x.get('VIA_INGRESO') or '').strip(), (x.get('PREFERENCIA') or '').strip() == '0')] += 1
        mat_c[(x.get('CODIGO_CARRERA') or '').strip()] += 1
        i = inst_carr.get((x.get('CODIGO_CARRERA') or '').strip())
        if i: regs[i]['nue'] += 1
        else: sin += 1
    p(f'  matrícula sin carrera en la oferta: {sin} · por vía de ingreso (vía, sin preferencia):', vias.most_common(30))
    # puntajes en escala PAES (100 a 1000); si la base los diera sin decimales (×100), se corrigen
    vals = sorted(corte.values())
    esc = 100 if vals and vals[len(vals) // 2] > 2000 else 1
    p(f'  puntaje del último seleccionado: {len(corte)} carreras · muestra {muestra} · escala ÷{esc}')
    oferta = collections.defaultdict(lambda: {'carreras': [], '_s': collections.Counter()})
    for c, f in carr.items():
        i = inst_carr.get(c)
        if not i: continue
        pt = corte.get(c)
        if pt is not None and 100 <= pt / esc <= 1000: f['corte'] = round(pt / esc, 2)
        if sol_c.get(c): f['sol'] = sol_c[c]
        if mat_c.get(c): f['mat'] = mat_c[c]
        o = oferta[i]; o['carreras'].append(f)
        if f.get('sede'): o['_s'][f['sede']] += (f.get('v1') or 0) + (f.get('v2') or 0) + 1
    for o in oferta.values():
        s_ = o.pop('_s'); o['ciudad'] = s_.most_common(1)[0][0] if s_ else ''
        o['carreras'].sort(key=lambda f: (f['n'], f.get('sede', '')))
    p(f'  oferta: {sum(len(o["carreras"]) for o in oferta.values())} carreras en {len(oferta)} universidades')
    return anio, {i: dict(r, nombre=nom_inst.get(i, '')) for i, r in regs.items()}, dict(oferta)


def main():
    seco = bool(os.environ.get('SECO'))
    f = os.path.join(D, 'chile_cifras.json')
    try: previo = json.load(open(f, encoding='utf-8'))
    except Exception: previo = {}
    try: lid, ltit, lurl = licencia()
    except Exception as ex:
        p(f'::warning::Chile: datos.gob.cl no responde ({ex}); no se puede comprobar la licencia, se conservan los datos anteriores'); return guardar_log()
    p(f'Licencia en datos.gob.cl: {ltit} ({lid}) {lurl}')
    if lid not in LIC_OK:
        p('::warning::Chile: la licencia del conjunto ya no permite el uso comercial; se borran las cifras de Chile')
        if not seco:
            json.dump({'nota': 'Sin cifras: la licencia dejó de permitir el uso comercial.', 'fuente': {}, 'universidades': {}}, open(f, 'w', encoding='utf-8'), ensure_ascii=False)
            json.dump({'nota': 'Sin oferta: la licencia dejó de permitir el uso comercial.', 'fuente': {}, 'instituciones': {}}, open(F_OFERTA, 'w', encoding='utf-8'), ensure_ascii=False)
        return guardar_log()
    try: anio, regs, oferta = cifras()
    except Exception as ex:
        p(f'::warning::Chile: la fuente no responde o cambió ({ex}); se conservan los datos anteriores'); return guardar_log()
    pags = json.load(open(os.path.join(D, 'universidades_paginas.json'), encoding='utf-8'))
    por_cod = collections.defaultdict(list)
    for x in pags:
        if x[2] == 'cl' and len(x) > 7 and x[7]: por_cod[str(x[7]).lstrip('0')].append((x[0], x[1]))
    out = {}
    for i, r in sorted(regs.items(), key=lambda kv: -kv[1]['nue']):
        fs = por_cod.get(i.lstrip('0')) or []
        if len(fs) != 1: p(f'  sin ficha única: {i} {r["nombre"]} ({len(fs)} fichas)'); continue
        v = {'f': 'cl', 'curso': str(anio), **{k: r[k] for k in ('plz', 'sol', 'nue') if r[k]}}
        if v.get('nue') and v.get('plz') and v['nue'] > 3 * v['plz'] + 50: v.pop('nue')   # dato raro, fuera
        out[fs[0][0]] = v
        p(f'  {i} {r["nombre"]} → {fs[0][1]}: vacantes {r["plz"]} · 1.ª preferencia {r["sol"]} · matriculados {r["nue"]}')
    p(f'Chile: {len(regs)} universidades en el Proceso de Admisión {anio} · {len(out)} fichas de {sum(len(v) for v in por_cod.values())}')
    fuente = {'nombre': f'DEMRE y Subsecretaría de Educación Superior de Chile, Proceso de Admisión {anio} (datos abiertos del Mineduc)',
              'corta': 'el DEMRE y el Ministerio de Educación de Chile', 'url': PAG,
              'licencia': f'{"CC BY" if lid.startswith("cc-by") else ltit}, según el catálogo oficial datos.gob.cl', 'periodo': 'año', 'curso': str(anio),
              'est_txt': 'estudiantes', 'est_exp': '', 'plz_caja': True, 'registros': len(regs), 'fichas': len(out), 'descarga': str(HOY),
              'notas': {'nue': f'Estudiantes nuevos de primer año en la base de matrícula del Proceso de Admisión {anio} (PAES). Puede no incluir a quien entró por vías propias de la universidad.',
                        'sol': f'Cuenta las postulaciones válidas en primera preferencia del Proceso de Admisión {anio}.',
                        'plz': f'Vacantes regulares de primer año de todas sus carreras en el Proceso de Admisión {anio}.'}}
    if not out: p('::warning::Chile: ninguna ficha emparejada; se conservan los datos anteriores'); return guardar_log()
    if seco: p('SECO: no se guarda'); return guardar_log()
    if sum(len(o['carreras']) for o in oferta.values()) >= 1000:   # menos sería una base incompleta: se conserva la anterior
        fo = {k: fuente[k] for k in ('corta', 'url', 'licencia', 'curso', 'descarga')}
        fo['nombre'] = f'DEMRE y Subsecretaría de Educación Superior de Chile, oferta definitiva de programas del Proceso de Admisión {anio} (datos abiertos del Mineduc)'
        json.dump({'nota': 'Oferta de carreras de las universidades del Sistema de Acceso (DEMRE, CC BY). Ver univ/chile_cifras.py.', 'fuente': fo,
                   'instituciones': dict(sorted(oferta.items()))}, open(F_OFERTA, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    else: p('::warning::Chile: la oferta de programas viene incompleta; se conserva la anterior')
    json.dump({'nota': 'Cifras de admisión de las universidades chilenas (DEMRE, CC BY). Ver univ/chile_cifras.py.', 'fuente': fuente,
               'universidades': dict(sorted(out.items()))}, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    guardar_log()


def guardar_log():
    if not os.environ.get('SECO'): open(os.path.join(D, 'chile_cifras.log'), 'w', encoding='utf-8').write('\n'.join(log) + '\n')


if __name__ == '__main__':
    main()
