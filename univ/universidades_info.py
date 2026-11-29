"""«Sobre la universidad» en las fichas de NEXUS (29/11/2026, auditoría de AdSense: fichas con poco contenido propio).
Todo automático y con fuente, como univ/ciudades.py:
- Qué elemento de Wikidata es cada universidad: el que da OpenAlex (univ/ranking.py, 7.º campo) y, si no hay, se busca
  por el nombre dentro del país, aceptando solo instituciones educativas.
- Wikidata: año de fundación (P571), número de estudiantes (P2196, la cifra más reciente) y sus artículos de Wikipedia.
- Wikipedia: el primer párrafo en español y en inglés (licencia CC BY-SA, se cita en la ficha).
Qué universidades: las que tienen ficha (gen.py deja la lista en univ/data/universidades_paginas.json en cada publicación).
Se completa poco a poco (MAX por pasada) y se refresca cada 180 días (14 si no se encontró). Si algo falla, la ficha sale sin ese bloque.
Salida: univ/data/universidades_info.json {"pais/slug": {...}}"""
import json, os, re, sys, time, datetime, unicodedata, urllib.parse, urllib.request
D = sys.argv[1] if len(sys.argv) > 1 else 'univ/data'
F, LISTA = os.path.join(D, 'universidades_info.json'), os.path.join(D, 'universidades_paginas.json')
MAX = int(os.environ.get('MAX_UNIVERSIDADES') or 3000)
HASTA = time.time() + int(os.environ.get('SEGUNDOS') or 1400)
HOY = datetime.date.today()
UA = {'User-Agent': 'AURZANE-NEXUS/1.0 (https://nexus.aurzane.com/universidades/; hola@aurzane.com)'}
# instituciones educativas (P31) que se aceptan al buscar por nombre
EDU = {'Q3918', 'Q875538', 'Q902104', 'Q38723', 'Q1371037', 'Q189004', 'Q1188663', 'Q15936437', 'Q62078547', 'Q23002054', 'Q2385804',
       'Q5341295', 'Q1664720', 'Q23002042', 'Q1059324', 'Q847027', 'Q2467461', 'Q1663017', 'Q3354859', 'Q20971972', 'Q9842', 'Q1244442'}
LENGUA = {'br': 'pt', 'pt': 'pt', 'fr': 'fr', 'de': 'de', 'it': 'it', 'nl': 'nl', 'be': 'fr', 'ch': 'de', 'at': 'de', 'ca': 'fr'}


def get(url, t=40):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=dict(UA, Accept='application/json')), timeout=t) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(3 * (i + 1))
        except Exception: time.sleep(3 * (i + 1))
    return None


def norm(t):
    t = unicodedata.normalize('NFKD', t or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', ' ', t).strip()


info = json.load(open(F, encoding='utf-8')) if os.path.exists(F) else {}
paginas = json.load(open(LISTA, encoding='utf-8')) if os.path.exists(LISTA) else []
if not paginas: raise SystemExit('Sin lista de fichas todavía (la deja univ/gen/gen.py al publicar)')


def vigente(x):
    try: return (HOY - datetime.date.fromisoformat(x.get('fecha', '2000-01-01'))).days < (180 if x.get('q') else 14)
    except Exception: return False


PAIS_Q = {}


def por_nombre(iso, nombres):
    """Elementos de Wikidata del país con esa etiqueta (es, en y la lengua del país)."""
    if iso not in PAIS_Q:
        r = get('https://query.wikidata.org/sparql?' + urllib.parse.urlencode({'query': f'SELECT ?p WHERE {{ ?p wdt:P297 "{iso.upper()}" }} LIMIT 1', 'format': 'json'}), 60)
        b = (r or {}).get('results', {}).get('bindings') or []
        PAIS_Q[iso] = b[0]['p']['value'].rsplit('/', 1)[-1] if b else ''
    if not PAIS_Q[iso]: return {}
    lens = ['es', 'en'] + ([LENGUA[iso]] if iso in LENGUA else [])
    vals = ' '.join(f'"{n.replace(chr(92), "").replace(chr(34), "")}"@{l}' for n in nombres for l in lens)
    sp = f'SELECT ?c ?n WHERE {{ VALUES ?n {{ {vals} }} ?c rdfs:label ?n. ?c wdt:P17 wd:{PAIS_Q[iso]}. }}'
    r = get('https://query.wikidata.org/sparql?' + urllib.parse.urlencode({'query': sp, 'format': 'json'}), 60)
    out = {}
    for b in (r or {}).get('results', {}).get('bindings') or []:
        out.setdefault(norm(b['n']['value']), []).append(b['c']['value'].rsplit('/', 1)[-1])
    return out


def entidades(ids):
    res = {}
    for a in range(0, len(ids), 50):
        e = get('https://www.wikidata.org/w/api.php?' + urllib.parse.urlencode({'action': 'wbgetentities', 'ids': '|'.join(ids[a:a + 50]), 'props': 'claims|sitelinks',
                                                                                 'sitefilter': 'eswiki|enwiki', 'format': 'json'}), 60) or {}
        res.update(e.get('entities') or {}); time.sleep(0.3)
    return res


def datos(q, ent):
    cl = ent.get('claims') or {}
    ok = lambda c: c.get('rank') != 'deprecated' and c.get('mainsnak', {}).get('datavalue')
    out = {'q': q, 'tipos': [((c.get('mainsnak', {}).get('datavalue') or {}).get('value') or {}).get('id') for c in cl.get('P31', []) if ok(c)]}
    for c in cl.get('P571', []):
        if ok(c):
            m = re.match(r'^\+(\d{3,4})-', c['mainsnak']['datavalue']['value'].get('time', ''))
            if m and 1000 <= int(m.group(1)) <= HOY.year: out['fund'] = int(m.group(1)); break
    cs = [c for c in cl.get('P2196', []) if ok(c)]
    if cs:
        fecha = lambda c: ((c.get('qualifiers') or {}).get('P585') or [{}])[0].get('datavalue', {}).get('value', {}).get('time', '')
        c = sorted(cs, key=lambda c: (c.get('rank') == 'preferred', fecha(c)))[-1]
        try:
            v = int(float(c['mainsnak']['datavalue']['value']['amount']))
            if 50 <= v <= 2_000_000: out['est'] = v
        except Exception: pass
    for l in ('es', 'en'):
        t = (ent.get('sitelinks') or {}).get(l + 'wiki', {}).get('title')
        if t: out['wiki_' + l] = t
    return out


def resumen(lengua, titulo):
    if not titulo: return ''
    r = get(f'https://{lengua}.wikipedia.org/api/rest_v1/page/summary/' + urllib.parse.quote(titulo.replace(' ', '_'), safe=''), 30)
    if not r or r.get('type') == 'disambiguation': return ''
    t = (r.get('extract') or '').strip()
    t = re.sub(r'\s*\([^()]*\)', '', t) if len(t) > 700 else t
    return t[:900].rsplit('. ', 1)[0] + '.' if len(t) > 900 else t


# 1) pendientes, primero las que tienen Wikidata por OpenAlex
pend = [x for x in paginas if not vigente(info.get(x[0]) or {}) or (x[3] and (info.get(x[0]) or {}).get('q') != x[3])]   # OpenAlex trae un Wikidata nuevo: se rehace
pend.sort(key=lambda x: not x[3])
print(f'Fichas: {len(paginas)}; pendientes: {len(pend)}', flush=True)
n = 0
guardar = lambda: json.dump(info, open(F, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
for a in range(0, len(pend), 40):
    if n >= MAX or time.time() > HASTA: break
    lote = pend[a:a + 40]
    q_de = {x[0]: x[3] for x in lote if x[3]}
    # por nombre, las que no traen Wikidata (agrupadas por país)
    sin = {}
    for x in lote:
        if not x[3]: sin.setdefault(x[2], []).append(x)
    candidatos = {}
    for iso, xs in sin.items():
        hall = por_nombre(iso, [x[1] for x in xs])
        for x in xs:
            if hall.get(norm(x[1])): candidatos[x[0]] = hall[norm(x[1])]
    ids = sorted(set(q_de.values()) | {q for v in candidatos.values() for q in v})
    ents = entidades(ids) if ids else {}
    for x in lote:
        clave = x[0]; d = {}
        if clave in q_de and q_de[clave] in ents: d = datos(q_de[clave], ents[q_de[clave]])
        else:   # por nombre: solo si es una institución educativa; si hay varias, la que tiene más datos
            opc = [datos(q, ents[q]) for q in candidatos.get(clave, []) if q in ents]
            opc = [o for o in opc if EDU & set(o['tipos'])]
            if opc: d = max(opc, key=lambda o: (bool(o.get('wiki_es')), bool(o.get('wiki_en')), bool(o.get('est'))))
        d.pop('tipos', None)
        if d.get('wiki_es'): d['txt_es'] = resumen('es', d['wiki_es'])
        if d.get('wiki_en'): d['txt_en'] = resumen('en', d['wiki_en'])
        d['fecha'] = str(HOY); info[clave] = d; n += 1
    guardar(); print(f'  {n} revisadas', flush=True)
    time.sleep(0.5)
guardar()

# 2) traducción al español de los resúmenes que solo existen en inglés (29/11/2026, decisión de Adrian). Licencia CC BY-SA:
# se permite adaptar citando; la ficha dice «Traducción del resumen de Wikipedia en inglés». Por tandas de 10 con la IA de respaldo.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ai'))
try: from ia_respaldo import generar
except Exception: generar = None
TRAD = int(os.environ.get('MAX_TRADUCIR') or 600)
falta = [k for k, x in info.items() if x.get('txt_en') and not x.get('txt_es') and not x.get('trad_no')][:TRAD]
hechas = 0
if generar and os.environ.get('GEMINI_API_KEY') and falta:
    for a in range(0, len(falta), 10):
        if time.time() > HASTA + 900: break
        lote = falta[a:a + 10]
        pedido = {k: info[k]['txt_en'] for k in lote}
        r = generar('Traduce al español neutro (sin regionalismos) cada texto de este JSON, que son resúmenes de Wikipedia sobre universidades. '
                    'Traducción fiel: no añadas ni quites datos, conserva nombres propios y cifras, y deja los nombres oficiales de las instituciones '
                    'como están (puedes añadir la traducción entre paréntesis solo si es muy habitual). Devuelve un JSON con las mismas claves y el texto traducido.\n\n'
                    + json.dumps(pedido, ensure_ascii=False), json_mode=True, temp=0.1)
        try: res = json.loads(r) if r else {}
        except Exception: res = {}
        for k in lote:
            t = (res.get(k) or '').strip() if isinstance(res, dict) else ''
            if 40 <= len(t) <= 1500 and len(t) > 0.6 * len(info[k]['txt_en']):
                info[k]['txt_es'] = t; info[k]['txt_es_trad'] = 'en'; hechas += 1
        guardar(); time.sleep(1)
print(f'Traducciones nuevas del inglés: {hechas} (quedaban {len(falta)} en esta tanda)')
con = sum(1 for x in info.values() if x.get('q')); txt = sum(1 for x in info.values() if x.get('txt_es'))
print(f'Universidades: {n} revisadas en esta pasada; {con} de {len(info)} con Wikidata; {txt} con resumen en español; fichas: {len(paginas)}')
