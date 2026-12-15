"""Universidades de países que faltaban o tenían muy pocas (Asia, Europa, África, Caribe), 02/12/2026.
Fuente: OpenAlex (datos abiertos CC0, https://openalex.org), instituciones de tipo «education» de cada país ordenadas
por producción científica. Solo nombre, ciudad y web oficial: la oferta se consulta en la web de cada universidad
(la app y el portal enlazan a ella). Salida: univ/data/oficial_<iso>.json, con el mismo formato que los importadores oficiales.
Uso: python3 univ/mundo.py [iso ...]"""
import datetime, json, os, re, sys, time, urllib.parse, urllib.request

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
UA = {'User-Agent': 'Mozilla/5.0 AURZANE-datos/1.0 (mailto:hola@aurzane.com)'}
# país en español → (iso, cuántas universidades como máximo)
PAISES = {
    'Taiwán': ('tw', 60), 'Hong Kong': ('hk', 25), 'Malasia': ('my', 60), 'Tailandia': ('th', 60), 'Indonesia': ('id', 80), 'Vietnam': ('vn', 60),
    'Pakistán': ('pk', 60), 'Bangladés': ('bd', 40), 'Arabia Saudí': ('sa', 40), 'Catar': ('qa', 15), 'Kazajistán': ('kz', 30), 'Jordania': ('jo', 25),
    'Líbano': ('lb', 20), 'Irán': ('ir', 60),
    'Hungría': ('hu', 30), 'Rumanía': ('ro', 40), 'Ucrania': ('ua', 40), 'Croacia': ('hr', 20), 'Eslovenia': ('si', 10), 'Eslovaquia': ('sk', 20),
    'Luxemburgo': ('lu', 5), 'Islandia': ('is', 7), 'Estonia': ('ee', 10), 'Lituania': ('lt', 15), 'Letonia': ('lv', 12), 'Bulgaria': ('bg', 25), 'Serbia': ('rs', 20),
    'Suiza': ('ch', 40), 'Austria': ('at', 40), 'Bélgica': ('be', 40), 'Suecia': ('se', 40), 'Dinamarca': ('dk', 25), 'Noruega': ('no', 25), 'Finlandia': ('fi', 30),
    'Irlanda': ('ie', 25), 'Polonia': ('pl', 60), 'Grecia': ('gr', 30), 'Chequia': ('cz', 40),
    'Nigeria': ('ng', 50), 'Kenia': ('ke', 30), 'Ghana': ('gh', 20), 'Etiopía': ('et', 25), 'Túnez': ('tn', 20), 'Argelia': ('dz', 30),
    'Jamaica': ('jm', 8), 'Trinidad y Tobago': ('tt', 5),
}


def get(url):
    for i in range(5):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read())
        except Exception as e:
            print('  reintento', e); time.sleep(3 * (i + 1))
    raise RuntimeError(url)


def nombre_es(x):
    intl = ((x.get('international') or {}).get('display_name') or {})
    return intl.get('es') or x['display_name']


if __name__ == '__main__':
    pedir = set(sys.argv[1:])
    for pais, (iso, n) in PAISES.items():
        if pedir and iso not in pedir: continue
        q = urllib.parse.urlencode({'filter': f'country_code:{iso.upper()},type:education', 'sort': 'works_count:desc', 'per_page': min(n, 200),
                                    'select': 'id,display_name,homepage_url,geo,international,works_count'})
        res = get('https://api.openalex.org/institutions?' + q)['results']
        inst = []
        for x in res:
            web = (x.get('homepage_url') or '').strip()
            if not web or x.get('works_count', 0) < 50: continue
            if not web.startswith('http'): web = 'https://' + web
            inst.append({'cod': x['id'].rsplit('/', 1)[-1], 'nombre': nombre_es(x), 'tipo': '', 'tipo_ies': 'Universidad', 'ciudad': (x.get('geo') or {}).get('city') or '',
                         'region': (x.get('geo') or {}).get('region') or '', 'web': web, 'extra': {}, 'carreras': []})
        json.dump({'pais': pais, 'fuente': 'OpenAlex (datos abiertos CC0) y web oficial de cada universidad', 'fuente_url': 'https://openalex.org',
                   'fecha': datetime.date.today().isoformat(), 'nota': 'La oferta de carreras se consulta en la web oficial de cada universidad.',
                   'instituciones': inst}, open(os.path.join(D, f'oficial_{iso}.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(pais, len(inst), 'universidades', flush=True)
        time.sleep(0.3)
