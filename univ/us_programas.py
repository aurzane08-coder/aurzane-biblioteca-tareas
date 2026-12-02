"""Programas de cada universidad de EE. UU. por nivel (técnico, grado, máster, doctorado) desde la API oficial del
College Scorecard (Departamento de Educación de EE. UU.), 02/12/2026. La web de descargas bloquea a los servidores de
GitHub, así que se usa la API (api.data.gov): con la clave SCORECARD_KEY va de una vez; sin ella (DEMO_KEY) baja unas
9 páginas por hora y sigue donde lo dejó.
Salida: univ/data/us_programas.json.gz  {'programas': {unitid: [[programa, nivel], ...]}}  (gen.py lo une por UNITID)."""
import datetime, gzip, json, os, re, sys, time, urllib.parse, urllib.request

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
API = 'https://api.data.gov/ed/collegescorecard/v1/schools'
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AURZANE-datos/1.0 (+https://aurzane.com)'}
CRUDO = os.path.join(D, 'us_programas_crudo.json.gz')
SALIDA = os.path.join(D, 'us_programas.json.gz')
# nivel oficial de la credencial → nivel en AURZANE (los certificados cortos se omiten: no son títulos universitarios)
NIVEL = {2: 'Técnico superior (Associate)', 3: 'Grado (Bachelor)', 5: 'Máster (Master)', 6: 'Doctorado (PhD)', 7: 'Doctorado profesional (MD, JD…)'}


def limpio(t):
    return re.sub(r'\s+', ' ', (t or '').strip()).rstrip('.').strip()


def main():
    clave = os.environ.get('SCORECARD_KEY') or 'DEMO_KEY'
    mes = datetime.date.today().strftime('%Y-%m')
    est = json.load(gzip.open(CRUDO, 'rt')) if os.path.exists(CRUDO) else {}
    if est.get('mes') != mes: est = {'mes': mes, 'total': None, 'paginas': {}}
    hechas = 0
    while True:
        tot = est['total']
        faltan = [p for p in range((tot + 99) // 100 if tot else 1) if str(p) not in est['paginas']]
        if not faltan or (clave == 'DEMO_KEY' and hechas >= 9): break
        p = faltan[0]
        q = urllib.parse.urlencode({'api_key': clave, 'school.operating': 1, 'per_page': 100, 'page': p, 'fields': 'id,latest.programs.cip_4_digit'})
        try: r = json.loads(urllib.request.urlopen(urllib.request.Request(API + '?' + q, headers=UA), timeout=120).read())
        except Exception as e: print('Pausa de la API:', e); break
        est['total'] = r['metadata']['total']
        est['paginas'][str(p)] = [{'id': x.get('id'), 'p': [[limpio(c.get('title')), (c.get('credential') or {}).get('level')] for c in (x.get('latest.programs.cip_4_digit') or [])]} for x in r['results']]
        hechas += 1; print(f'Página {p + 1} de {(est["total"] + 99) // 100}', flush=True)
        time.sleep(1 if clave != 'DEMO_KEY' else 2)
    json.dump(est, gzip.open(CRUDO, 'wt', encoding='utf-8'), separators=(',', ':'))
    tot = est['total'] or 0
    completo = bool(tot) and len(est['paginas']) >= (tot + 99) // 100
    out, n = {}, 0
    for lst in est['paginas'].values():
        for x in lst:
            progs = []
            for t, lv in x['p']:
                nv = NIVEL.get(lv)
                if nv and t and [t, nv] not in progs: progs.append([t, nv])
            if progs: out[str(x['id'])] = progs; n += len(progs)
    json.dump({'fuente': API, 'completo': completo, 'programas': out}, gzip.open(SALIDA, 'wt', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(('Completo: ' if completo else 'Parcial (sigue en la próxima hora): ') + f'{len(est["paginas"])} páginas · {len(out)} instituciones · {n} programas')
    open(os.path.join(D, 'us_programas.log'), 'w').write(('completo' if completo else 'bajadas parciales') + '\n')


if __name__ == '__main__':
    main()
