"""Universidades de todos los países del mundo con instituciones de educación superior en OpenAlex (07/12/2026).
Antes (02/12/2026) solo cubría una lista fija con tope por país; ahora recorre TODOS los países y trae todas sus
instituciones con producción científica mínima, con paginación. Las más importantes salen primero porque el catálogo
las ordena por el ranking mundial abierto (univ/ranking.py).
Fuente: OpenAlex (datos abiertos CC0, https://openalex.org), instituciones de tipo «education».
Solo nombre, ciudad y web oficial: la oferta se consulta en la web de cada universidad, salvo los países con importador
de oferta propio (univ/oferta_abierta.py y los importadores oficiales).
Salida: univ/data/oficial_<iso>.json (mismo formato que los importadores oficiales) y univ/data/paises_extra.json
(nombre en español y continente de los países que no estaban en el catálogo, lo lee univ/gen/gen.py).
Uso: python3 univ/mundo.py [iso ...]"""
import datetime, json, os, re, sys, time, urllib.parse, urllib.request

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
GEN = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen', 'gen.py')
UA = {'User-Agent': 'Mozilla/5.0 AURZANE-datos/1.0 (mailto:hola@aurzane.com)'}
TOPE = 600            # máximo por país (los grandes ya tienen catálogo oficial propio)
MIN_OBRAS = 20        # producción científica mínima para entrar (filtra registros vacíos)
MIN_OBRAS_LATAM = 3   # en América Latina y el Caribe muchas universidades publican poco: se baja el listón
SIN_TOCAR = {'es', 'us'}   # España (RUCT) y EE. UU. (College Scorecard) tienen catálogo oficial completo
ORIENTE_MEDIO = {'ae', 'sa', 'qa', 'kw', 'bh', 'om', 'ye', 'jo', 'lb', 'sy', 'iq', 'il', 'ps', 'eg', 'cy'}
NOMBRE = {'ci': 'Costa de Marfil', 'mm': 'Myanmar', 'ps': 'Palestina', 'mo': 'Macao', 'cd': 'República Democrática del Congo', 'cg': 'República del Congo',
          'kp': 'Corea del Norte', 'va': 'Ciudad del Vaticano', 'mk': 'Macedonia del Norte', 'cz': 'Chequia', 'tl': 'Timor Oriental'}
NORTEAMERICA = {'us', 'ca', 'gl', 'bm', 'pm'}


def get(url):
    for i in range(6):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read())
        except Exception as e:
            print('  reintento', e, flush=True); time.sleep(3 * (i + 1))
    raise RuntimeError(url)


def nombre_es(x):
    intl = ((x.get('international') or {}).get('display_name') or {})
    return intl.get('es') or x['display_name']


def paises_gen():
    """{iso: (nombre, continente)} de los países que ya conoce el catálogo."""
    t = open(GEN, encoding='utf-8').read()
    return {iso: (n, c) for n, iso, c in re.findall(r"'([^']+)': \('([a-z]{2})', '([^']+)'\)", t)}


AFRICA = set('dz ao bj bw bf bi cv cm cf td km cg cd ci dj eg gq er sz et ga gm gh gn gw ke ls lr ly mg mw ml mr mu ma mz na ne ng rw st sn sc sl so za ss sd tz tg tn ug zm zw re yt eh sh'.split())
EUROPA = set('al ad am at az by be ba bg hr cy cz dk ee fi fr ge de gr hu is ie it xk lv li lt lu mt md mc me nl mk no pl pt ro ru sm rs sk si es se ch tr ua gb va fo gi gg im je ax'.split())
OCEANIA = set('au nz fj pg sb vu nc pf ws to ki tv nr fm mh pw gu mp as ck nu'.split())
LATAM = set('ar bo br cl co ec gy py pe sr uy ve gf fk mx bz cr sv gt hn ni pa cu do ht jm tt bs bb ag dm gd kn lc vc pr aw cw sx bq vg vi ky tc ai ms mf bl gp mq'.split())


def continente(iso):
    """Mismos grupos que el catálogo: Turquía e Irán van en Asia, como ya estaban."""
    if iso in ORIENTE_MEDIO or iso in AFRICA: return 'África y Oriente Medio'
    if iso in LATAM: return 'América Latina y el Caribe'
    if iso in NORTEAMERICA: return 'América del Norte'
    if iso in OCEANIA: return 'Oceanía'
    if iso in EUROPA and iso != 'tr': return 'Europa'
    return 'Asia'


def no_openalex(iso):
    """El país ya tiene un importador oficial (SNIES, INEP, SUNEDU...): no se pisa."""
    f = os.path.join(D, f'oficial_{iso}.json')
    if not os.path.exists(f): return False
    return not json.load(open(f, encoding='utf-8')).get('fuente', '').startswith('OpenAlex')


if __name__ == '__main__':
    pedir = set(sys.argv[1:])
    from babel import Locale
    ES = Locale('es').territories
    conocidos = paises_gen()
    grupos = get('https://api.openalex.org/institutions?' + urllib.parse.urlencode(
        {'filter': f'type:education,works_count:>{MIN_OBRAS_LATAM - 1}', 'group_by': 'country_code', 'per_page': 200, 'mailto': 'hola@aurzane.com'}))['group_by']
    extra = {}
    for g in grupos:
        iso = (g['key'].rsplit('/', 1)[-1] or '').lower()
        if len(iso) != 2 or iso in SIN_TOCAR or (pedir and iso not in pedir) or no_openalex(iso): continue
        if iso in conocidos: pais, cont = conocidos[iso]
        else:
            pais = NOMBRE.get(iso) or re.sub(r'\s*\(.*?\)', '', ES.get(iso.upper()) or '').replace('RAE de ', '')
            if not pais: continue
            cont = continente(iso)
        minimo = MIN_OBRAS_LATAM if cont == 'América Latina y el Caribe' else MIN_OBRAS
        inst = []
        try:
            for pag in range(1, TOPE // 200 + 1):   # páginas normales (el «cursor» de OpenAlex pide clave desde 2026)
                r = get('https://api.openalex.org/institutions?' + urllib.parse.urlencode(
                    {'filter': f'country_code:{iso.upper()},type:education,works_count:>{minimo - 1}', 'sort': 'works_count:desc', 'per_page': 200,
                     'page': pag, 'mailto': 'hola@aurzane.com', 'select': 'id,display_name,display_name_alternatives,homepage_url,geo,international,works_count'}))
                for x in r['results']:
                    web = (x.get('homepage_url') or '').strip()
                    if not web: continue
                    if not web.startswith('http'): web = 'https://' + web
                    inst.append({'cod': x['id'].rsplit('/', 1)[-1], 'nombre': nombre_es(x), 'tipo': '', 'tipo_ies': 'Universidad',
                                 'ciudad': (x.get('geo') or {}).get('city') or '', 'region': (x.get('geo') or {}).get('region') or '',
                                 'web': web, 'extra': {}, 'carreras': [],
                                 # nombres en otros idiomas: casan esta ficha con los registros oficiales de carreras (DUO, DBH...)
                                 'alias': sorted(({v for v in ((x.get('international') or {}).get('display_name') or {}).values() if v} | set(x.get('display_name_alternatives') or []) | {x['display_name']}) - {nombre_es(x)})[:12]})
                if len(r['results']) < 200: break
                time.sleep(0.2)
        except Exception as ex:
            print('  aviso', iso, 'se queda con lo descargado:', ex, flush=True)
            if not inst: continue
        inst = inst[:TOPE]
        if len(inst) < 2 and iso not in conocidos: continue   # países sin universidades reconocibles
        if iso not in conocidos: extra[pais] = [iso, cont]
        json.dump({'pais': pais, 'fuente': 'OpenAlex (datos abiertos CC0) y web oficial de cada universidad', 'fuente_url': 'https://openalex.org',
                   'fecha': datetime.date.today().isoformat(), 'nota': 'La oferta de carreras se consulta en la web oficial de cada universidad.',
                   'instituciones': inst}, open(os.path.join(D, f'oficial_{iso}.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(pais, iso, cont, len(inst), 'universidades', flush=True)
    if not pedir:
        json.dump(dict(sorted(extra.items())), open(os.path.join(D, 'paises_extra.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        print('Países nuevos:', len(extra))
