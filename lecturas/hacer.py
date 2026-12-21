# -*- coding: utf-8 -*-
"""Lecturas escolares de AURZANE (21/12/2026): guías de lectura de las obras que se mandan leer en el colegio y el instituto.
Las fichas de libros son lo que más visitas trae de Google (sobre todo estudiantes que buscan Marianela, El árbol de la ciencia…).
Trabaja solo, por la noche y por fases:
  demanda   mide en el autocompletado de Google si la gente busca «resumen de <obra>», «<obra> personajes»… (sin IA, rápido)
  ampliar   (domingos) la IA propone lecturas por país y curso; solo entran las que tienen búsquedas
  escribir  la IA escribe las guías de las obras más buscadas (MAX por pasada); una segunda pasada las puntúa y solo se publican con 8/10
  publicar  rehace todas las páginas (sin IA), la portada de lecturas y el sitemap, y sube solo lo que cambió
Páginas: aurzane.com/biblioteca/lecturas/<obra>/ con resumen, argumento por partes, personajes, temas, contexto, lectura desde la
psicología, preguntas tipo examen y un apartado para el aula (actividades, hoja imprimible para el alumno y enlace para el aula virtual).
Fotos reales del banco (sin repetir en la página) y portadas de Open Library. Nunca borra: copia previa en eliminar/lecturas-FECHA."""
import os, re, sys, json, html, time, random, hashlib, unicodedata, subprocess, datetime, urllib.request, urllib.parse, urllib.error
R = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(R)
sys.path.insert(0, os.path.join(RAIZ, 'ai')); from ia_respaldo import generar as _respaldo
sys.path.insert(0, R); from semilla import S as SEMILLA
SSH = os.environ.get('SSH', ''); DEST = os.environ.get('SG_DEST', '')
WEB = 'www/aurzane.com/public_html'; DIRW = WEB + '/biblioteca/lecturas'; URL = 'https://aurzane.com/biblioteca/lecturas/'
HOY = datetime.date.today(); ANIO = HOY.year
MAX = int(os.environ.get('MAX', '6')); FASES = (sys.argv[1:] or ['demanda', 'escribir', 'traducir', 'publicar'])
LISTA_F = os.path.join(R, 'lista.json'); GUIAS_D = os.path.join(R, 'guias'); EST_F = os.path.join(R, 'estado.json')
os.makedirs(GUIAS_D, exist_ok=True)
E = lambda s: html.escape(str(s or ''), quote=True)


def nrm(t):
    t = unicodedata.normalize('NFD', str(t).lower()); t = ''.join(c for c in t if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]+', ' ', t).strip()


slug = lambda t: nrm(t).replace(' ', '-')[:70]
leer = lambda f, d: json.load(open(f, encoding='utf-8')) if os.path.exists(f) else d
guardar = lambda f, v: json.dump(v, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def remoto(orden, entrada=None, t=180):
    if not SSH: return ''
    return subprocess.run(SSH.split() + [DEST, orden], capture_output=True, text=True, timeout=t, input=entrada).stdout


def remoto_bin(orden, datos):
    return subprocess.run(SSH.split() + [DEST, orden], capture_output=True, timeout=120, input=datos).stdout.decode('utf-8', 'replace')


def http(url, datos=None, cab=None, t=40):
    req = urllib.request.Request(url, json.dumps(datos).encode() if datos is not None else None, {'User-Agent': 'AURZANE-lecturas/1.0 (https://aurzane.com/contacto.html)', **(cab or {})})
    with urllib.request.urlopen(req, timeout=t) as r: return r.read()


def ia(prompt, temp=0.3):
    k = os.environ.get('GEMINI_API_KEY', '')
    for m in ('gemini-flash-latest', 'gemini-flash-lite-latest'):
        if not k: break
        try:
            j = json.loads(http(f'https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={k}',
                                {'contents': [{'parts': [{'text': prompt}]}], 'generationConfig': {'temperature': temp, 'responseMimeType': 'application/json'}},
                                {'Content-Type': 'application/json'}, 150))
            return json.loads(j['candidates'][0]['content']['parts'][0]['text'])
        except Exception as e: print('IA', m, str(e)[:90])
    t = _respaldo(prompt, json_mode=True)
    try: return json.loads(t[min([i for i in (t.find('{'), t.find('[')) if i >= 0]):]) if t else None
    except Exception as e: print('respaldo IA', str(e)[:90]); return None


# ------------------------------------------------------------------ lista de obras
lista = leer(LISTA_F, {})
for t, a, p, c in SEMILLA:
    x = lista.setdefault(slug(t), {'t': t, 'a': a, 'paises': p, 'cursos': c, 'origen': 'semilla'})
    x.update(t=t, a=a); x['paises'] = sorted(set(x.get('paises', [])) | set(p)); x['cursos'] = sorted(set(x.get('cursos', [])) | set(c))


def sugerencias(q, hl='es'):
    try:
        j = json.loads(http(f'https://suggestqueries.google.com/complete/search?client=firefox&hl={hl}&q=' + urllib.parse.quote(q), t=15).decode('utf-8', 'replace'))
        return j[1] if isinstance(j, list) and len(j) > 1 else []
    except Exception as e: print('autocompletado', q, str(e)[:60]); return None


def _dem(titulo, consultas, hl):
    clave = nrm(titulo); pal = [w for w in clave.split() if len(w) > 2] or clave.split()
    total, vistas = 0, []
    for q in consultas:
        s = sugerencias(q, hl)
        if s is None: return None
        for v in s:
            if all(w in nrm(v) for w in pal[:3]):
                total += 1
                if v not in vistas: vistas.append(v)
        time.sleep(0.6)
    return total, vistas[:20]


def demanda(x):
    """Cuántas búsquedas sobre la obra sugiere Google en español y en inglés (0 = nadie la busca). Las búsquedas se usan para las preguntas frecuentes."""
    es = _dem(x['t'], (f'resumen de {x["t"]}', f'{x["t"]} personajes', f'{x["t"]} resumen por capitulos', f'{x["t"]} analisis'), 'es')
    if es is None: return None
    en = (0, [])
    if x.get('t_en'):
        en = _dem(x['t_en'], (f'{x["t_en"]} summary', f'{x["t_en"]} characters', f'{x["t_en"]} themes', f'{x["t_en"]} chapter summary'), 'en')
        if en is None: return None
    return es[0], es[1], en[0], en[1]


WD_429 = [0]


def wikidata(x):
    """Título en inglés y en español, año y género de la obra según Wikidata (datos que ya vienen en los dos idiomas)."""
    try:
        r = json.loads(http('https://www.wikidata.org/w/api.php?' + urllib.parse.urlencode({'action': 'wbsearchentities', 'search': x['t'], 'language': 'es', 'uselang': 'es', 'type': 'item', 'limit': 7, 'format': 'json'}), t=20))
        ids = [d['id'] for d in r.get('search', [])]
        if not ids: return {}
        ents = json.loads(http('https://www.wikidata.org/w/api.php?' + urllib.parse.urlencode({'action': 'wbgetentities', 'ids': '|'.join(ids), 'props': 'labels|claims', 'languages': 'es|en', 'format': 'json'}), t=20))['entities']
        ape = nrm(x['a'].split(',')[0]).split()[-1:] if x['a'] and 'anonimo' not in nrm(x['a']) else []
        for i in ids:
            e = ents.get(i, {}); c = e.get('claims', {})
            if 'P50' not in c: continue
            autores = [z['mainsnak'].get('datavalue', {}).get('value', {}).get('id') for z in c['P50']]
            if ape:
                la = json.loads(http('https://www.wikidata.org/w/api.php?' + urllib.parse.urlencode({'action': 'wbgetentities', 'ids': '|'.join(a for a in autores if a)[:200], 'props': 'labels', 'languages': 'es|en', 'format': 'json'}), t=20))['entities']
                if not any(ape[0] in nrm(v.get('value', '')) for a in la.values() for v in a.get('labels', {}).values()): continue
            lab = e.get('labels', {}); out = {'wd': i}
            if lab.get('en'): out['t_en'] = lab['en']['value']
            try: out['anio'] = c['P577'][0]['mainsnak']['datavalue']['value']['time'][1:5]
            except Exception: pass
            return out
        return {}
    except Exception as e:
        print('wikidata', x['t'], str(e)[:70])
        if '429' in str(e): WD_429[0] += 1; time.sleep(30)
        return None


if 'demanda' in FASES:
    n = 0
    for k, x in sorted(lista.items(), key=lambda z: z[1].get('dem_fecha', '')):
        if 'wd' not in x and not x.get('wd_no') and WD_429[0] < 3:
            w = wikidata(x); time.sleep(2)
            if w is None: pass
            elif w: x.update({kk: vv for kk, vv in w.items() if kk != 't_en' or not x.get('t_en')})
            else: x['wd_no'] = HOY.isoformat()
        if x.get('dem_fecha', '') >= (HOY - datetime.timedelta(days=30)).isoformat() and ('dem_en' in x or not x.get('t_en')): continue
        r = demanda(x)
        if r is None: break
        x['dem'], x['busquedas'], x['dem_en'], x['busquedas_en'] = r; x['dem_fecha'] = HOY.isoformat(); n += 1
        if n >= 400: break
    print('demanda medida en', n, 'obras;', sum(1 for x in lista.values() if x.get('t_en')), 'con título en inglés')
    guardar(LISTA_F, lista)

# Lecturas escolares de todo el mundo: la gente lee lo mismo en muchos países (y en inglés y en español)
SISTEMAS = [('España', 'ESO y Bachillerato'), ('España', 'Primaria'), ('México', 'secundaria y preparatoria'), ('Perú', 'secundaria (plan lector)'),
            ('Ecuador', 'educación básica y bachillerato'), ('Colombia', 'secundaria'), ('Argentina', 'secundaria'), ('Chile', 'enseñanza media'),
            ('Venezuela, Uruguay, Bolivia, Paraguay y Centroamérica', 'secundaria'), ('Estados Unidos', 'middle school y high school (English y Spanish class)'),
            ('Reino Unido e Irlanda', 'GCSE y A level'), ('Canadá', 'high school'), ('Australia y Nueva Zelanda', 'secondary school'),
            ('Francia', 'collège y lycée'), ('Alemania y Austria', 'Gymnasium'), ('Italia', 'scuola media y liceo'), ('Portugal', 'ensino básico e secundário'),
            ('Brasil', 'ensino médio y vestibular'), ('Países nórdicos', 'secundaria'), ('Polonia, Chequia y Europa del Este', 'secundaria'), ('Rusia', 'secundaria'),
            ('India', 'CBSE e ICSE (English literature)'), ('Japón y Corea', 'secundaria'), ('Sudáfrica y Nigeria', 'secondary school'),
            ('Bachillerato Internacional (IB)', 'Literature'), ('cualquier país', 'clásicos juveniles y literatura infantil más leída')]

if 'ampliar' in FASES:
    hoy_sis = [SISTEMAS[(HOY.toordinal() // 7 * 6 + i) % len(SISTEMAS)] for i in range(6)]   # 6 sistemas por semana, rotando
    for pais, curso in hoy_sis:
        r = ia(f'Lista 40 obras literarias que se mandan leer con frecuencia en {pais}, en {curso}: lecturas obligatorias, del currículo o muy habituales en clase. '
               'Solo obras que existen de verdad, que conoces con seguridad y que tienen traducción publicada al español y al inglés (o están escritas en uno de los dos). '
               'Responde JSON: [{"t": "título habitual en español", "t_en": "título habitual en inglés", "a": "autor"}]', 0.2)
        if not isinstance(r, list): print('ampliar: sin respuesta para', pais); continue
        nuevas = 0
        for o in r[:40]:
            if not isinstance(o, dict) or not o.get('t') or not o.get('a'): continue
            k = slug(o['t'])
            if k in lista:
                if pais not in lista[k]['paises']: lista[k]['paises'].append(pais)
                if o.get('t_en') and not lista[k].get('t_en'): lista[k]['t_en'] = o['t_en'].strip()
                continue
            x = {'t': o['t'].strip(), 't_en': (o.get('t_en') or '').strip(), 'a': o['a'].strip(), 'paises': [pais], 'cursos': [curso], 'origen': 'ia'}
            d = demanda(x)
            if d is None: break
            if d[0] + d[2] >= 2: x['dem'], x['busquedas'], x['dem_en'], x['busquedas_en'] = d; x['dem_fecha'] = HOY.isoformat(); lista[k] = x; nuevas += 1
        print('ampliar', pais, '+', nuevas)
        guardar(LISTA_F, lista)


# ------------------------------------------------------------------ escribir guías
PROMPT = '''Eres profesor de Lengua y Literatura y psicólogo, y escribes guías de lectura para AURZANE, una web educativa en español.
Obra: «{t}», de {a}. Se lee en {p} ({c}). Lo que la gente busca sobre ella: {b}.
Si no conoces bien esta obra concreta (argumento, personajes y final), responde solo {{"conozco": false}}.
Si la conoces, escribe en español de España, con tus palabras, claro para un estudiante de 14 a 18 años. Sin citas literales del libro,
sin rayas largas y sin inventar nada: si no estás seguro de un dato (fecha, capítulo, nombre), no lo pongas.
Responde JSON:
{{"conozco": true,
 "anio": "año de publicación si lo sabes con seguridad, si no cadena vacía",
 "genero": "novela, teatro, poesía, cuento, ensayo…",
 "movimiento": "movimiento o época literaria, breve",
 "breve": "resumen de 120 a 170 palabras, con el final",
 "partes": [{{"titulo": "nombre de la parte (por ejemplo «Planteamiento» o «Capítulos 1 a 5» solo si lo sabes)", "texto": "60 a 120 palabras"}}],  (de 4 a 7)
 "personajes": [{{"nombre": "…", "texto": "30 a 60 palabras: quién es, cómo es y qué cambia en él"}}],  (de 4 a 9)
 "temas": [{{"tema": "…", "texto": "40 a 70 palabras"}}],  (de 4 a 6)
 "contexto": "70 a 110 palabras sobre el autor y la época, y por qué importa para entender la obra",
 "estilo": "50 a 90 palabras sobre la forma: narrador, estructura, lenguaje, recursos",
 "psico": "70 a 110 palabras: qué ayuda a entender la obra sobre la mente, las emociones o las relaciones, desde la psicología basada en la evidencia",
 "examen": [["pregunta tipo examen", "respuesta modelo de 30 a 70 palabras"]],  (6)
 "actividades": ["actividad para clase, una o dos frases"],  (4)
 "hoja": ["pregunta abierta para que el alumno responda por escrito"],  (6)
 "faq": [["pregunta que la gente busca", "respuesta de 25 a 60 palabras"]]  (4, basadas en lo que busca la gente)
}}'''

REVISA = '''Eres catedrático de literatura. Revisa esta guía de lectura de «{t}», de {a}. Comprueba que el argumento, el final, los personajes y los datos
son correctos y que no hay nada inventado ni citas literales largas. Responde JSON: {{"nota": número de 0 a 10, "errores": ["error concreto"]}}
Guía: {g}'''


def valida(g):
    try:
        return (g.get('conozco') is True and 600 <= len(g['breve']) <= 1500 and 4 <= len(g['partes']) <= 8 and all(p.get('titulo') and len(p.get('texto', '')) > 150 for p in g['partes'])
                and 4 <= len(g['personajes']) <= 10 and all(p.get('nombre') and p.get('texto') for p in g['personajes']) and 3 <= len(g['temas']) <= 7
                and all(p.get('tema') and p.get('texto') for p in g['temas']) and len(g['contexto']) > 250 and len(g['estilo']) > 200 and len(g['psico']) > 250
                and len(g['examen']) >= 5 and all(isinstance(q, list) and len(q) == 2 for q in g['examen']) and len(g['actividades']) >= 3 and len(g['hoja']) >= 4
                and len(g['faq']) >= 3 and all(isinstance(q, list) and len(q) == 2 for q in g['faq']))
    except Exception: return False


def limpia(v):
    if isinstance(v, str): return re.sub(r'\s*—\s*', ', ', v).replace('–', '-').strip()
    if isinstance(v, list): return [limpia(x) for x in v]
    if isinstance(v, dict): return {k: limpia(x) for k, x in v.items()}
    return v


def texto_real(x):
    """Texto real de la obra si es de dominio público (Proyecto Gutenberg, vía Gutendex): índice de capítulos, inicio y final."""
    try:
        ape = nrm(x['a'].split(',')[0]).split()[-1] if x.get('a') and 'anonimo' not in nrm(x['a']) else ''
        for q in (x['t'] + (' ' + ape if ape else ''), (x.get('t_en') or '') + (' ' + ape if ape else '')):
            if not q.strip(): continue
            r = json.loads(http('https://gutendex.com/books/?' + urllib.parse.urlencode({'search': q.strip()}), t=40))
            for b in r.get('results', [])[:5]:
                if b.get('copyright') or not set(b.get('languages', [])) & {'es', 'en'}: continue
                if ape and not any(ape in nrm(a.get('name', '')) for a in b.get('authors', [])): continue
                u = next((v for k, v in b.get('formats', {}).items() if k.startswith('text/plain') and not v.endswith('.zip')), '')
                if not u: continue
                t = http(u, t=90).decode('utf-8', 'replace')
                i = t.find('*** START'); t = t[t.find('\n', i) + 1:] if i >= 0 else t
                j = t.find('*** END'); t = t[:j] if j > 0 else t
                cab = [l.strip() for l in t.splitlines() if re.match(r'^\s*(CAP[IÍ]TULO|Cap[ií]tulo|CHAPTER|Chapter|LIBRO|BOOK|CANTO|Canto|ACTO|ACT|PARTE|PART|ESCENA|SCENE)\b', l)][:150]
                return {'url': f'https://www.gutenberg.org/ebooks/{b["id"]}', 'idioma': b['languages'][0], 'indice': cab, 'inicio': t[:14000], 'final': t[-14000:], 'todo': t}
    except Exception as e: print('texto real', x['t'], str(e)[:80])
    return None


def cita_ok(c, tx):
    q = re.sub(r'\s+', ' ', nrm(c))
    return 3 <= len(q.split()) <= 35 and q in re.sub(r'\s+', ' ', nrm(tx))


if 'escribir' in FASES:
    hechas, fallos = 0, 0
    pend = [(k, x) for k, x in lista.items() if not os.path.exists(os.path.join(GUIAS_D, k + '.json')) and x.get('dem', 0) + x.get('dem_en', 0) >= 1
            and x.get('saltar_hasta', '') <= HOY.isoformat()]
    pend.sort(key=lambda z: (-(z[1].get('dem', 0) + z[1].get('dem_en', 0)), z[1]['origen'] != 'semilla', z[0]))
    print('obras pendientes con búsquedas:', len(pend))
    for k, x in pend:
        if hechas >= MAX or fallos >= 2: break
        tr = texto_real(x); time.sleep(1)
        extra_tr = ''
        if tr:   # 21/12/2026: obras de dominio público: la guía se basa en el texto real del libro
            extra_tr = ('\n\nTEXTO REAL DE LA OBRA (dominio público, Proyecto Gutenberg, en ' + tr['idioma'] + '). Básate en él para el argumento, los personajes y el final.\n'
                        'Índice de capítulos: ' + ' | '.join(tr['indice'])[:6000] + '\nINICIO:\n' + tr['inicio'] + '\nFINAL:\n' + tr['final'] +
                        '\nAñade además la clave "citas": 3 frases literales y breves (de 8 a 30 palabras) copiadas exactamente del texto anterior, en su idioma original, '
                        'cada una como {"cita": "...", "contexto": "qué pasa en ese momento, en español"}.')
        g = ia(PROMPT.format(t=x['t'], a=x['a'], p=', '.join(x['paises']), c=', '.join(x['cursos']), b='; '.join(x.get('busquedas', [])[:12]) or 'resumen y personajes') + extra_tr)
        if g is None: fallos += 1; continue
        if isinstance(g, dict) and g.get('conozco') is False:
            x['saltar_hasta'] = (HOY + datetime.timedelta(days=90)).isoformat(); print('la IA no conoce la obra:', x['t']); continue
        if not valida(g):
            x['saltar_hasta'] = (HOY + datetime.timedelta(days=3)).isoformat(); print('guía incompleta, se reintenta otro día:', x['t']); continue
        g = limpia(g); time.sleep(4)
        rv = ia(REVISA.format(t=x['t'], a=x['a'], g=json.dumps(g, ensure_ascii=False)[:14000]), 0.1)
        nota = rv.get('nota') if isinstance(rv, dict) else None
        if not isinstance(nota, (int, float)): fallos += 1; continue
        if nota < 8:
            x['saltar_hasta'] = (HOY + datetime.timedelta(days=14)).isoformat(); print('nota', nota, 'no se publica:', x['t'], (rv.get('errores') or [])[:2]); continue
        if tr: g['citas'] = [c for c in (g.get('citas') or []) if isinstance(c, dict) and cita_ok(c.get('cita', ''), tr['todo'])][:3]; g['texto_real'] = tr['url']
        else: g.pop('citas', None)
        g.pop('conozco', None); g.update(t=x['t'], t_en=x.get('t_en', ''), a=x['a'], paises=x['paises'], cursos=x['cursos'], nota=nota, fecha=HOY.isoformat())
        guardar(os.path.join(GUIAS_D, k + '.json'), g); hechas += 1; fallos = 0
        print('guía nueva:', x['t'], 'nota', nota); time.sleep(4)
    guardar(LISTA_F, lista)
    print(f'::notice title=Lecturas escolares::{hechas} guías nuevas')


# ------------------------------------------------------------------ versión en inglés de cada guía
GUIAS_EN = os.path.join(R, 'guias_en'); os.makedirs(GUIAS_EN, exist_ok=True)
TRADUCE = ('You translate a reading guide from AURZANE (a free educational website) from Spanish into natural, clear English for secondary school '
           'students and teachers. The book: "{t}" by {a}; its usual English title is "{ten}". Use the names of characters and places as they appear in the usual '
           'English edition. Translate every value, keep every key and the same number of items, add nothing, no em dashes. In "faq", adapt the questions to what '
           'English speakers search: {b}. Add one more key, "titulo_en": the title of the usual published English edition (if the book is usually '
           'known by its original title in English-speaking countries, that title). Reply ONLY with the JSON.\n{g}')
REVISA_EN = ('You are a literature professor. Check this English reading guide of "{t}" by {a}: plot, ending, characters and facts must be correct and the '
             'English natural. Reply ONLY with JSON: {{"score": 0-10, "errors": ["..."]}}\nGuide: {g}')

if 'traducir' in FASES:
    hechas, fallos = 0, 0
    pend = [f[:-5] for f in sorted(os.listdir(GUIAS_D)) if f.endswith('.json') and not os.path.exists(os.path.join(GUIAS_EN, f))]
    pend.sort(key=lambda k: -lista.get(k, {}).get('dem_en', 0))
    for k in pend:
        if hechas >= MAX or fallos >= 2: break
        x = lista.get(k, {}); g = json.load(open(os.path.join(GUIAS_D, k + '.json'), encoding='utf-8'))
        ten = x.get('t_en') or g['t']
        if x.get('saltar_en', '') > HOY.isoformat(): continue
        cuerpo = {c: g[c] for c in ('genero', 'movimiento', 'breve', 'partes', 'personajes', 'temas', 'contexto', 'estilo', 'psico', 'examen', 'actividades', 'hoja', 'faq') if c in g}
        if g.get('citas'): cuerpo['citas_contexto'] = [c.get('contexto', '') for c in g['citas']]
        e = ia(TRADUCE.format(t=g['t'], a=g['a'], ten=ten, b='; '.join(x.get('busquedas_en', [])[:12]) or 'summary, characters, themes', g=json.dumps(cuerpo, ensure_ascii=False)), 0.2)
        if e is None: fallos += 1; continue
        if not isinstance(e, dict) or not valida(dict(e, conozco=True)) or len(e.get('partes', [])) != len(g['partes']) or len(e.get('personajes', [])) != len(g['personajes']):
            x['saltar_en'] = (HOY + datetime.timedelta(days=3)).isoformat(); print('traducción incompleta:', g['t']); continue
        e = limpia(e); time.sleep(4)
        if not x.get('t_en') and e.get('titulo_en'): ten = x['t_en'] = e['titulo_en'].strip().strip('"«»')
        e.pop('titulo_en', None)
        rv = ia(REVISA_EN.format(t=ten, a=g['a'], g=json.dumps(e, ensure_ascii=False)[:14000]), 0.1)
        nota = rv.get('score') if isinstance(rv, dict) else None
        if not isinstance(nota, (int, float)): fallos += 1; continue
        if nota < 8: x['saltar_en'] = (HOY + datetime.timedelta(days=14)).isoformat(); print('nota EN', nota, g['t'], (rv.get('errors') or [])[:2]); continue
        if g.get('citas'):
            ctx = e.pop('citas_contexto', None) or []
            e['citas'] = [dict(c, contexto=(ctx[i] if i < len(ctx) else '')) for i, c in enumerate(g['citas'])]; e['texto_real'] = g.get('texto_real', '')
        e.update(t=ten, a=g['a'], anio=g.get('anio', ''), paises=g.get('paises', []), cursos=[], nota=nota, fecha=HOY.isoformat())
        guardar(os.path.join(GUIAS_EN, k + '.json'), e); hechas += 1; fallos = 0
        print('guía en inglés:', ten, 'nota', nota); time.sleep(4)
    guardar(LISTA_F, lista)
    print(f'::notice title=Reading guides::{hechas} guías nuevas en inglés')


# ------------------------------------------------------------------ publicar
BANCO = leer(os.path.join(RAIZ, 'banco', 'banco.json'), {})
def fotos(cats):
    out = []
    for m, c in cats:
        out += [dict(f, _c=c) for f in BANCO.get(m, {}).get(c, [])]
    return out
F_HERO = fotos([('learn', 'libros'), ('learn', 'lectura'), ('nexus', 'biblioteca'), ('learn', 'escritura')])
F_PSI = fotos([('mind', 'emociones'), ('mind', 'calma'), ('mind', 'adolescentes'), ('mind', 'amistad'), ('general', 'luz'), ('general', 'camino')])
F_AULA = fotos([('learn', 'aula'), ('learn', 'estudiar'), ('learn', 'apuntes'), ('nexus', 'clase'), ('nexus', 'estudiantes')])


def elige(lista_f, k, usadas):
    if not lista_f: return None
    h = int(hashlib.md5(k.encode()).hexdigest(), 16)
    for i in range(len(lista_f)):
        f = lista_f[(h + i) % len(lista_f)]
        if f['r'] not in usadas: usadas.add(f['r']); return f
    return None


src = lambda f, w=1600: f['r'] + ('&' if '?' in f['r'] else '?') + f'w={w}&q=70&auto=format&fit=crop'
cred = lambda f: f'Foto: {E(f.get("a", ""))} / Unsplash' if f else ''

CSS = '''
:root{--lt-fondo:#F6F3EC;--lt-tinta:#14201B;--lt-suave:#4A5852;--lt-linea:#E2DCCD;--lt-tarj:#FFFFFF;
--az:#A9C6F5;--az2:#2457B0;--am:#F2D06B;--am2:#7A5B00;--vi:#C9B2F7;--vi2:#6A41C4;--na:#F5A05A;--na2:#A84B0C;--ar:#E8DFC9;--ar2:#6B5E40;--arc:#7A6136;--ve:#1F5C47}
html[data-tema="oscuro"]{--lt-fondo:#101A16;--lt-tinta:#ECE7DA;--lt-suave:#B3BDB6;--lt-linea:#2A3A33;--lt-tarj:#17241F;--az2:#9FC3FF;--am2:#F2C14E;--vi2:#C9B2F7;--na2:#F5A05A;--ar2:#E8DFC9;--arc:#E2C58A;--ve:#8FD3B5}
body{background:var(--lt-fondo);color:var(--lt-tinta);margin:0;font-family:"Instrument Sans",system-ui,sans-serif}
.lt{max-width:1240px;margin:0 auto;padding:0 24px}
.lt h2{font-family:"Bodoni Moda",Georgia,serif;font-weight:500;font-size:clamp(1.5rem,2.4vw,2rem);margin:0 0 14px}
.lt p,.lt li{line-height:1.6;font-size:.95rem}
.lt-hero{position:relative;color:#F7F4EC;background:#0F241D center/cover no-repeat;border-radius:0 0 26px 26px;overflow:hidden}
.lt-hero:before{content:"";position:absolute;inset:0;background:linear-gradient(100deg,rgba(15,36,29,.95) 30%,rgba(15,36,29,.45))}
.lt-hero .lt{position:relative;display:grid;grid-template-columns:1fr 220px;gap:40px;align-items:center;padding-top:56px;padding-bottom:48px}
.lt-hero h1{font-family:"Bodoni Moda",Georgia,serif;font-weight:500;font-size:clamp(2rem,4vw,3rem);line-height:1.1;margin:6px 0 12px}
.lt-hero .lt-sub{margin:0;border:0;padding:0;background:none;font-size:1.05rem;opacity:.92;max-width:62ch}
.lt-hero .ruta a{color:#F7F4EC;opacity:.85;text-decoration:none;font-size:.85rem;display:inline-block;padding:6px 0}
.lt-hero .ruta a:hover{text-decoration:underline}
.lt-chips{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0 0;padding:0;list-style:none}
.lt-chips a{color:inherit;text-decoration:none}.lt-chips a:hover{text-decoration:underline}
.lt-otro{margin:16px 0 0}.lt-otro a{text-decoration:none!important;display:inline-flex;align-items:center;min-height:40px;color:#0F241D!important;background:#F7F4EC;font-weight:600;text-decoration:none;border-radius:999px;padding:0 18px}.lt-otro a:hover{background:#fff}
.lt-chips li{background:rgba(247,244,236,.14);border:1px solid rgba(247,244,236,.25);border-radius:999px;padding:6px 12px;font-size:.85rem}
.lt-port{width:220px;aspect-ratio:2/3;border-radius:10px;overflow:hidden;box-shadow:0 18px 40px rgba(0,0,0,.45);background:linear-gradient(160deg,#2457B0,#0F241D);display:flex;align-items:flex-end}
.lt-port img{width:100%;height:100%;object-fit:cover;display:block}
.lt-port span{padding:16px;font-family:"Bodoni Moda",Georgia,serif;font-size:1.3rem;color:#F7F4EC}
.lt-cred{position:absolute;right:14px;bottom:8px;font-size:.7rem;opacity:.7;color:#F7F4EC}
.lt-ir{display:flex;flex-wrap:wrap;gap:10px;margin:22px 0 6px}
.lt-ir a,.lt-ir button{font:inherit;cursor:pointer;text-decoration:none;font-weight:600;font-size:.9rem;color:var(--ve);background:var(--lt-tarj);border:1px solid var(--lt-linea);border-radius:999px;padding:9px 16px;min-height:22px}
.lt-ir a:hover,.lt-ir button:hover,.lt-ir button[aria-pressed="true"]{border-color:var(--ve);background:color-mix(in srgb,var(--ve) 12%,var(--lt-tarj))}
.lt-sec.t{border-radius:22px;padding:26px 26px 20px;background:color-mix(in srgb,var(--tc) 28%,var(--lt-fondo));border:1px solid color-mix(in srgb,var(--tc) 35%,var(--lt-linea));border-top:5px solid var(--tc2)}
.t-az{--tc:var(--az);--tc2:var(--az2)}.t-am{--tc:var(--am);--tc2:var(--am2)}.t-vi{--tc:var(--vi);--tc2:var(--vi2)}.t-ar{--tc:var(--ar);--tc2:#A8874A}.t-ve{--tc:#9FD8C2;--tc2:#2E8A68}
.lt-sec.t>h2{color:var(--lt-tinta)}
.lt-sec{margin:34px 0}
.lt-dos{display:grid;grid-template-columns:1.25fr 1fr;gap:22px}
.lt-caja{border-radius:18px;padding:24px 26px;background:var(--lt-tarj);border:1px solid var(--lt-linea);border-top:5px solid var(--c2,var(--ve))}
.lt-caja.az{--c2:var(--az2);background:color-mix(in srgb,var(--az) 16%,var(--lt-tarj))}
.lt-caja.am{--c2:var(--am2);background:color-mix(in srgb,var(--am) 14%,var(--lt-tarj))}
.lt-caja.vi{--c2:var(--vi2);background:color-mix(in srgb,var(--vi) 14%,var(--lt-tarj))}
.lt-caja.ar{--c2:var(--arc);background:color-mix(in srgb,var(--ar) 30%,var(--lt-tarj))}
.lt-caja h3{margin:0 0 8px;font-size:1.08rem;color:var(--c2)}
.lt-partes details{background:var(--lt-tarj);border:1px solid var(--lt-linea);border-left:5px solid var(--az2);border-radius:14px;margin:0 0 10px}
.lt-partes summary{cursor:pointer;padding:15px 18px;font-weight:600;list-style:none;display:flex;gap:12px;align-items:center}
.lt-partes summary::-webkit-details-marker{display:none}
.lt-partes summary b{display:inline-grid;place-items:center;width:30px;height:30px;border-radius:50%;background:color-mix(in srgb,var(--az) 45%,var(--lt-tarj));color:var(--az2);font-size:.85rem;flex:none}
.lt-partes details p{padding:0 20px 16px 60px;margin:0}
.lt-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:16px}
.lt-pers{display:flex;gap:14px;background:var(--lt-tarj);border:1px solid var(--lt-linea);border-radius:16px;padding:18px}
.lt-pers .av{flex:none;width:46px;height:46px;border-radius:50%;display:grid;place-items:center;font-weight:700;color:#14201B}
.lt-pers h3{margin:0 0 4px;font-size:1rem}.lt-pers p{margin:0;font-size:.9rem}
.lt-tema{background:color-mix(in srgb,var(--am) 14%,var(--lt-tarj));border:1px solid var(--lt-linea);border-top:5px solid var(--am2);border-radius:16px;padding:18px}
.lt-tema h3{margin:0 0 6px;font-size:1rem;color:var(--am2)}.lt-tema p{margin:0;font-size:.9rem}
.lt-banda{position:relative;border-radius:22px;overflow:hidden;color:#F7F4EC;background:#0F241D center/cover no-repeat}
.lt-banda:before{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(15,36,29,.94) 35%,rgba(15,36,29,.55))}
.lt-banda>div{position:relative;padding:34px 36px;max-width:780px}
.lt-banda h2{color:#F7F4EC}.lt-banda .lt-cred{position:absolute}
.lt-faq details{background:var(--lt-tarj);border:1px solid var(--lt-linea);border-radius:14px;margin:0 0 10px}
.lt-faq summary{cursor:pointer;padding:15px 18px;font-weight:600}
.lt-faq details p{margin:0;padding:0 18px 16px}
.lt-aula{border-radius:22px;padding:30px;background:color-mix(in srgb,var(--na) 16%,var(--lt-tarj));border:1px solid var(--lt-linea);border-top:5px solid var(--na2)}
.lt-aula h2{color:var(--na2)}
.lt-aula ol{padding-left:20px}
.lt-btns{display:flex;flex-wrap:wrap;gap:12px;margin-top:16px;align-items:center}
.lt-btn{font:inherit;font-weight:600;font-size:.92rem;min-height:42px;padding:0 18px;border-radius:999px;border:0;cursor:pointer;background:var(--ve);color:#F7F4EC;text-decoration:none;display:inline-flex;align-items:center}
html[data-tema="oscuro"] .lt-btn{color:#0F241D}
html[data-tema="oscuro"] .lt-btn.sec{color:var(--na2)}
html[data-tema="oscuro"] .lt-caja.ar{background:color-mix(in srgb,var(--ar) 10%,var(--lt-tarj))}
.lt-btn.sec{background:transparent;color:var(--na2);border:2px solid var(--na2)}
.lt-btn:focus-visible,.lt-ir a:focus-visible,summary:focus-visible{outline:3px solid var(--az2);outline-offset:2px}
.lt-ok{font-size:.88rem;color:var(--ve);font-weight:600}
.lt-mas{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:16px}
.lt-mas a{text-decoration:none;color:inherit;background:var(--lt-tarj);border:1px solid var(--lt-linea);border-radius:14px;overflow:hidden;display:block}
.lt-mas a:hover{border-color:var(--ve)}
.lt-mas .pt{aspect-ratio:2/3;background:linear-gradient(160deg,var(--az2),#0F241D);display:flex;align-items:flex-end;color:#F7F4EC;font-family:"Bodoni Moda",Georgia,serif;padding:12px;box-sizing:border-box}
.lt-mas .pt img{width:100%;height:100%;object-fit:cover}
.lt-mas .pt.ci{padding:0}
.lt-mas b{display:block;padding:10px 12px 2px;font-size:.92rem}.lt-mas small{display:block;padding:0 12px 12px;color:var(--lt-suave)}
footer.site a{text-decoration:none;font-weight:600}footer.site a:hover{text-decoration:underline}
.lt-citas blockquote{margin:0 0 8px;font-family:"Bodoni Moda",Georgia,serif;font-size:1.15rem;line-height:1.45}.lt-citas figcaption{font-size:.85rem;color:var(--lt-suave)}.lt-citas figure{margin:0}.lt-fuente{font-size:.82rem;color:var(--lt-suave);margin:12px 0 0}
.lt-firma{font-size:.85rem;color:var(--lt-suave);border-top:1px solid var(--lt-linea);padding-top:14px;margin:40px 0}
.lt-hoja{display:none}
@media (max-width:860px){.lt-hero .lt{grid-template-columns:1fr}.lt-port{width:150px}.lt-dos{grid-template-columns:1fr}.lt-banda>div{padding:26px 22px}.lt-partes details p{padding-left:20px}}
@media print{body{background:#fff;color:#000}.topbar,.lt-hero,.lt-ir,.lt-sec,.lt-firma,footer,.az-pie,ins,#azDock{display:none!important}
.lt-hoja{display:block!important;font-family:Georgia,serif;color:#000}.lt-hoja h1{font-size:20pt;margin:0 0 4pt}.lt-hoja .dat{display:flex;gap:30pt;margin:10pt 0 18pt}
.lt-hoja ol li{margin:0 0 14pt;break-inside:avoid}.lt-hoja .ln{border-bottom:1px solid #999;height:20pt}}
'''

AV = ['#A9C6F5', '#F2D06B', '#C9B2F7', '#F5A05A', '#E8DFC9', '#9FD8C2']
ADS = '<meta name="google-adsense-account" content="ca-pub-8763758728010451">\n<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-8763758728010451" crossorigin="anonymous"></script>\n'


GENEROS = [('novela', 'Novela', 'Novels', 'az'), ('teatro', 'Teatro', 'Plays and drama', 'vi'), ('poesia', 'Poesía', 'Poetry', 'am'),
           ('cuento', 'Cuentos y relatos', 'Short stories', 'na'), ('epica', 'Épica, mitos y clásicos antiguos', 'Epics, myths and ancient classics', 've'),
           ('ensayo', 'Ensayo, diarios y no ficción', 'Essays, diaries and non-fiction', 'ar'), ('grafica', 'Novela gráfica', 'Graphic novels', 'vi')]
GEN = {g[0]: g for g in GENEROS}


def genero_de(g):
    t = nrm((g.get('genero') or '') + ' ' + (g.get('movimiento') or ''))
    for k, pals in (('grafica', ('grafica', 'comic', 'graphic')), ('teatro', ('teatro', 'tragedia', 'comedia', 'drama', 'play', 'auto sacramental')),
                    ('epica', ('epica', 'epopeya', 'epic', 'mito', 'cantar')), ('poesia', ('poesia', 'poema', 'poetry', 'verso', 'romancero', 'lirica')),
                    ('cuento', ('cuento', 'relato', 'short stor', 'leyenda', 'tradiciones')), ('ensayo', ('ensayo', 'diario', 'memorias', 'cronica', 'essay', 'diary', 'no ficcion'))):
        if any(p in t for p in pals): return k
    return 'novela'


TX = {
 'es': dict(lang='es', base=URL, titulo='{t}, de {a}: resumen, personajes y análisis', titulo_c='{t}: resumen, personajes y análisis',
            desc=' Resumen por partes, personajes, temas y preguntas de examen.', sub='{a}. Resumen, argumento por partes, personajes, temas y preguntas de examen, con ideas para el aula.',
            ruta=[('/biblioteca/', 'Biblioteca'), ('/biblioteca/lecturas/', 'Lecturas escolares')], ir=['Resumen', 'Argumento', 'Personajes', 'Temas', 'Preguntas de examen', 'Para el aula'],
            resumen='Resumen de {t}', contexto='Contexto y autor', estilo='Estilo y forma', argumento='Argumento por partes', personajes='Personajes', temas='Temas principales',
            psico='{t} desde la psicología', psico_btn=('https://mind.aurzane.com/', 'Explorar AURZANE MIND'), examen='Preguntas tipo examen', examen_sub='Pulsa cada pregunta para ver una respuesta modelo.',
            aula='Para el aula', aula_sub='Ideas para trabajar {t} en clase:', imprimir='Imprimir hoja para el alumno', copiar='Copiar enlace para el aula virtual',
            copiado='Enlace copiado: pégalo en tu aula virtual.', copia='Copia este enlace: ', leer='¿Quieres leerlo?', leer_sub='{t} está en la biblioteca de AURZANE.', leer_btn='Ver el libro en la biblioteca',
            tienda='Ver el libro en la tienda de AURZANE', faq='Preguntas frecuentes', mas='Más lecturas', otro=('en', 'Read this guide in English'),
            firma='Guía de lectura propia de AURZANE, elaborada con ayuda de IA y revisada con un segundo control de calidad. Edición {anio}. Si ves un error, <a href="/contacto.html">escríbenos</a>.',
            hoja=('Nombre', 'Curso', 'Fecha'), nav=[('https://aurzane.com/', 'Inicio'), ('https://aurzane.com/articulos/', 'Artículos'), ('/biblioteca/', 'Biblioteca'), ('/biblioteca/lecturas/', 'Lecturas escolares'), ('https://ovp.aurzane.com/', 'Test vocacional gratis')],
            pie='AURZANE · Guías de lectura para estudiantes y docentes', pie_l=[('/biblioteca/lecturas/', 'Todas las lecturas'), ('/biblioteca/', 'Biblioteca')],
            i_titulo='Lecturas escolares: resúmenes, personajes y análisis | AURZANE', i_h1='Lecturas escolares',
            i_sub='Guías para entender las obras que se leen en clase en todo el mundo: resumen, argumento por partes, personajes, temas, preguntas de examen y una hoja imprimible para el aula.',
            i_desc='Guías de lectura de {n} obras que se leen en el colegio y el instituto: resumen, argumento por partes, personajes, temas y preguntas de examen.',
            i_chips=['{n} obras', 'En español y en inglés', 'Para estudiantes y docentes'], todas='Todas', obras='obras',
            i_firma='Guías propias de AURZANE, elaboradas con ayuda de IA y revisadas con un segundo control de calidad. Cada semana se añaden obras nuevas, empezando por las más buscadas.'),
 'en': dict(lang='en', base='https://aurzane.com/en/reading-guides/', titulo='{t} by {a}: summary, characters and analysis', titulo_c='{t}: summary, characters and analysis',
            desc=' Plot summary by part, characters, themes and exam questions.', sub='{a}. Summary, plot by part, characters, themes and exam-style questions, with classroom ideas.',
            ruta=[('/en/', 'AURZANE'), ('/en/reading-guides/', 'Reading guides')], ir=['Summary', 'Plot', 'Characters', 'Themes', 'Exam questions', 'Classroom'],
            resumen='{t} summary', contexto='Context and author', estilo='Style and form', argumento='Plot, part by part', personajes='Characters', temas='Main themes',
            psico='{t} through psychology', psico_btn=('https://mind.aurzane.com/en/guides/', 'Explore AURZANE MIND guides'), examen='Exam-style questions', examen_sub='Tap each question to see a model answer.',
            aula='For the classroom', aula_sub='Ideas for teaching {t}:', imprimir='Print the student worksheet', copiar='Copy the link for your class page',
            copiado='Link copied: paste it into your class page.', copia='Copy this link: ', leer='', leer_sub='', leer_btn='', tienda='',
            faq='Frequently asked questions', mas='More reading guides', otro=('es', 'Leer esta guía en español'),
            firma='Reading guide written by AURZANE with the help of AI and checked by a second quality review. {anio} edition. Spotted a mistake? <a href="/en/contact.html">Tell us</a>.',
            hoja=('Name', 'Class', 'Date'), nav=[('https://aurzane.com/en/', 'Home'), ('https://aurzane.com/en/articles/', 'Articles'), ('/en/reading-guides/', 'Reading guides'), ('https://ovp.aurzane.com/', 'Free career test')],
            pie='AURZANE · Reading guides for students and teachers', pie_l=[('/en/reading-guides/', 'All reading guides'), ('/en/', 'AURZANE in English')],
            i_titulo='Reading guides: summaries, characters and analysis | AURZANE', i_h1='Reading guides',
            i_sub='Guides to the books students read in class around the world: summary, plot by part, characters, themes, exam questions and a printable worksheet.',
            i_desc='Reading guides for {n} books read in schools: plot summary, characters, themes and exam-style questions.',
            i_chips=['{n} books', 'In English and Spanish', 'For students and teachers'], todas='All', obras='books',
            i_firma='Reading guides written by AURZANE with the help of AI and checked by a second quality review. New books are added every week, starting with the most searched.')}


def url_de(lang, k, g):
    return URL + k + '/' if lang == 'es' else TX['en']['base'] + g['_slug'] + '/'


def cabeza(L, titulo, desc, url, img, ld, alt=''):
    nav = ''.join(f'<a href="{u}"{" aria-current=\"page\"" if i == len(L["nav"]) - 2 else ""}>{E(n)}</a>' for i, (u, n) in enumerate(L['nav']))
    return f'''<!doctype html>
<html lang="{L['lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<script src="https://aurzane.com/aurzane-paleta.js"></script>
<title>{E(titulo)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{url}">{alt}
<meta property="og:type" content="article"><meta property="og:site_name" content="AURZANE">
<meta property="og:title" content="{E(titulo)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{url}">
<meta property="og:image" content="{E(img)}"><meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Bodoni+Moda:ital,opsz,wght@0,6..96,400;0,6..96,500;0,6..96,600;1,6..96,400&family=Instrument+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/biblioteca/biblioteca.css?v=20261025a">
<link rel="stylesheet" href="/biblioteca/lecturas/lecturas.css?v={hashlib.md5(CSS.encode()).hexdigest()[:8]}">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
{ADS}</head>
<body>
<header class="topbar" data-nosnippet><div class="wrap"><a class="brand" href="{L['nav'][0][0]}">AUR<b>Z</b>ANE</a>
<nav class="topnav" aria-label="{'Principal' if L['lang'] == 'es' else 'Main'}">{nav}</nav></div></header>
'''


def pie(L):
    return (f'<footer class="site"><div class="wrap"><p>{E(L["pie"])} · ' + ' · '.join(f'<a href="{u}">{E(n)}</a>' for u, n in L['pie_l']) + '</p></div></footer>\n'
            + "<script>document.querySelectorAll('[data-copiar]').forEach(function(b){b.addEventListener('click',function(){var u=location.origin+location.pathname,o=document.getElementById('ltOk');"
            + f"(navigator.clipboard?navigator.clipboard.writeText(u):Promise.reject()).then(function(){{o.textContent={json.dumps(L['copiado'])}}},function(){{o.textContent={json.dumps(L['copia'])}+u}});}});}});"
            + "document.querySelectorAll('[data-imprimir]').forEach(function(b){b.addEventListener('click',function(){window.print()})});"
            + "document.querySelectorAll('[data-p]').forEach(function(a){a.addEventListener('click',function(){var p=a.getAttribute('data-p');document.querySelectorAll('[data-p]').forEach(function(b){b.setAttribute('aria-pressed',b===a)});"
            + "document.querySelectorAll('.lt-gen').forEach(function(c){c.hidden=!!p&&c.id!=='g-'+p;});});});</script>\n</body>\n</html>\n")


def portada_html(g, cls='lt-port'):
    if g.get('_img'): return f'<div class="{cls}"><img src="{g["_img"]}" alt="{E(g["t"])}" width="400" height="600" loading="lazy"></div>'
    return f'<div class="{cls}"><span>{E(g["t"])}</span></div>'


def alt_de(k, todas_es, todas_en):
    if k in todas_es and k in todas_en:
        es, en = url_de('es', k, todas_es[k]), url_de('en', k, todas_en[k])
        return f'\n<link rel="alternate" hreflang="es" href="{es}"><link rel="alternate" hreflang="en" href="{en}"><link rel="alternate" hreflang="x-default" href="{en}">'
    return ''


def citas_html(L, g):
    if not g.get('citas'): return ''
    t = 'Frases de la obra' if L['lang'] == 'es' else 'Quotes from the book'
    f = (f'Texto de dominio público, del <a href="{g["texto_real"]}">Proyecto Gutenberg</a>.' if L['lang'] == 'es' else f'Public domain text from <a href="{g["texto_real"]}">Project Gutenberg</a>.')
    return (f'<section class="lt-sec t t-am lt-citas"><h2>{t}</h2><div class="lt-grid">' + ''.join(f'<figure class="lt-tema"><blockquote>«{E(c["cita"])}»</blockquote><figcaption>{E(c.get("contexto", ""))}</figcaption></figure>' for c in g['citas'])
            + f'</div><p class="lt-fuente">{f}</p></section>\n')


def pagina(lang, k, g, todas, otras, extra):
    L = TX[lang]; usadas = set(); fh, fp = elige(F_HERO, k + lang, usadas), elige(F_PSI, k + lang, usadas)
    url = url_de(lang, k, g); gen = GEN[genero_de(g)]
    titulo = L['titulo'].format(t=g['t'], a=g['a'])
    if len(titulo) > 70: titulo = L['titulo_c'].format(t=g['t'])
    desc = re.sub(r'\s+', ' ', g['breve'])[:150].rsplit(' ', 1)[0] + '…' + L['desc']
    chips = [f'<li><a href="{L["base"]}#g-{gen[0]}">{E(gen[1] if lang == "es" else gen[2])}</a></li>'] + [f'<li>{E(c)}</li>' for c in (g.get('anio', ''), g.get('movimiento', '')) if c]
    if lang == 'es' and g.get('cursos'): chips.append(f'<li>Se lee en {E(", ".join(g["cursos"][:3]))}</li>')
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'Article', 'headline': titulo, 'inLanguage': lang, 'url': url, 'image': src(fh) if fh else '', 'datePublished': g['fecha'],
         'author': {'@type': 'Organization', 'name': 'AURZANE'}, 'about': {'@type': 'Book', 'name': g['t'], 'author': {'@type': 'Person', 'name': g['a']}}},
        {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': r}} for q, r in g['faq']]},
        {'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': 'https://aurzane.com' + u} for i, (u, n) in enumerate(L['ruta'])]
                                                    + [{'@type': 'ListItem', 'position': len(L['ruta']) + 1, 'name': g['t'], 'item': url}]}]}
    h = cabeza(L, titulo, desc, url, src(fh, 1200) if fh else '', ld, extra.get('alt', ''))
    otro = f'<p class="lt-otro"><a href="{extra["otro"]}" hreflang="{L["otro"][0]}" lang="{L["otro"][0]}">{E(L["otro"][1])}</a></p>' if extra.get('otro') else ''
    h += f'''<main>
<section class="lt-hero" style="background-image:url('{src(fh) if fh else ''}')"><div class="lt">
<div><nav class="ruta" aria-label="Ruta">{' / '.join(f'<a href="{u}">{E(n)}</a>' for u, n in L['ruta'])}</nav>
<h1>{E(g["t"])}</h1><p class="lt-sub">{E(L["sub"].format(a=g["a"]))}</p>
<ul class="lt-chips">{''.join(chips)}</ul>{otro}</div>
{portada_html(g)}</div><span class="lt-cred">{cred(fh)}</span></section>
<div class="lt">
<nav class="lt-ir" aria-label="Índice">{''.join(f'<a href="#{a}">{E(n)}</a>' for a, n in zip(('resumen', 'argumento', 'personajes', 'temas', 'examen', 'aula'), L['ir']))}</nav>
<section class="lt-sec lt-dos t t-ve" id="resumen"><div class="lt-caja az"><h2>{E(L["resumen"].format(t=g["t"]))}</h2><p>{E(g["breve"])}</p></div>
<div class="lt-caja ar"><h3>{L["contexto"]}</h3><p>{E(g["contexto"])}</p><h3 style="margin-top:16px">{L["estilo"]}</h3><p>{E(g["estilo"])}</p></div></section>
<section class="lt-sec lt-partes t t-az" id="argumento"><h2>{L["argumento"]}</h2>
{''.join(f'<details{" open" if i == 0 else ""}><summary><b>{i + 1}</b>{E(p["titulo"])}</summary><p>{E(p["texto"])}</p></details>' for i, p in enumerate(g["partes"]))}</section>
<section class="lt-sec t t-vi" id="personajes"><h2>{L["personajes"]}</h2><div class="lt-grid">
{''.join(f'<div class="lt-pers"><span class="av" style="background:{AV[i % len(AV)]}" aria-hidden="true">{E(p["nombre"].strip()[:1].upper())}</span><div><h3>{E(p["nombre"])}</h3><p>{E(p["texto"])}</p></div></div>' for i, p in enumerate(g["personajes"]))}</div></section>
<section class="lt-sec t t-am" id="temas"><h2>{L["temas"]}</h2><div class="lt-grid">
{''.join(f'<div class="lt-tema"><h3>{E(p["tema"])}</h3><p>{E(p["texto"])}</p></div>' for p in g["temas"])}</div></section>
{citas_html(L, g)}<section class="lt-sec lt-banda" style="background-image:url('{src(fp) if fp else ''}')"><div><h2>{E(L["psico"].format(t=g["t"]))}</h2><p>{E(g["psico"])}</p>
<p><a class="lt-btn" href="{L["psico_btn"][0]}">{E(L["psico_btn"][1])}</a></p></div><span class="lt-cred">{cred(fp)}</span></section>
<section class="lt-sec lt-faq t t-vi" id="examen"><h2>{L["examen"]}</h2><p>{L["examen_sub"]}</p>
{''.join(f'<details><summary>{E(q)}</summary><p>{E(r)}</p></details>' for q, r in g["examen"])}</section>
<section class="lt-sec lt-aula" id="aula"><h2>{L["aula"]}</h2><p>{E(L["aula_sub"].format(t=g["t"]))}</p><ol>{''.join(f'<li>{E(a)}</li>' for a in g["actividades"])}</ol>
<div class="lt-btns"><button class="lt-btn" type="button" data-imprimir>{L["imprimir"]}</button><button class="lt-btn sec" type="button" data-copiar>{L["copiar"]}</button><span class="lt-ok" id="ltOk" role="status"></span></div></section>
'''
    if lang == 'es' and (extra.get('ficha') or extra.get('tienda')):
        bt = (f'<a class="lt-btn" href="{extra["ficha"]}">{L["leer_btn"]}</a> ' if extra.get('ficha') else '') + (f'<a class="lt-btn sec" href="{extra["tienda"]}">{L["tienda"]}</a>' if extra.get('tienda') else '')
        h += f'<section class="lt-sec lt-caja vi"><h3>{L["leer"]}</h3><p>{E(L["leer_sub"].format(t=g["t"]))}</p><div class="lt-btns">{bt}</div></section>\n'
    h += f'<section class="lt-sec lt-faq t t-ar"><h2>{L["faq"]}</h2>{"".join(f"<details><summary>{E(q)}</summary><p>{E(r)}</p></details>" for q, r in g["faq"])}</section>\n'
    mio = genero_de(g)
    rel = sorted([(kk, gg) for kk, gg in todas.items() if kk != k], key=lambda z: (genero_de(z[1]) != mio, -len(set(z[1].get('paises', [])) & set(g.get('paises', []))), z[0]))[:6]
    if rel:
        h += f'<section class="lt-sec t t-ve"><h2>{L["mas"]}</h2><div class="lt-mas">' + ''.join(
            f'<a href="{url_de(lang, kk, gg)}">{portada_html(gg, "pt ci" if gg.get("_img") else "pt")}<b>{E(gg["t"])}</b><small>{E(gg["a"])}</small></a>' for kk, gg in rel) + '</div></section>\n'
    h += f'<p class="lt-firma">{L["firma"].format(anio=ANIO)}</p>\n</div>\n'
    h += (f'<section class="lt-hoja"><h1>{E(g["t"])}</h1><p>{E(g["a"])}</p><div class="dat">' + ''.join(f'<span>{x}: ______________________</span>' for x in L['hoja']) + '</div>'
          '<ol>' + ''.join(f'<li>{E(q)}<div class="ln"></div><div class="ln"></div><div class="ln"></div></li>' for q in g['hoja']) + '</ol><p>aurzane.com</p></section>\n')
    return h + '</main>\n' + pie(L)


def indice(lang, todas, otro_url):
    L = TX[lang]; usadas = set(); fh = elige(F_HERO, 'indice-lecturas-' + lang, usadas)
    n = len(todas); nr = f'{n}' if n < 10 else f'{(n // 10) * 10}+'
    grupos = [(g, sorted([(k, x) for k, x in todas.items() if genero_de(x) == g[0]], key=lambda z: nrm(z[1]['t']))) for g in GENEROS]
    grupos = [(g, xs) for g, xs in grupos if xs]
    ld = {'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': L['i_h1'], 'url': L['base'], 'inLanguage': lang}
    alt = (f'\n<link rel="alternate" hreflang="es" href="{URL}"><link rel="alternate" hreflang="en" href="{TX["en"]["base"]}"><link rel="alternate" hreflang="x-default" href="{TX["en"]["base"]}">' if otro_url else '')
    h = cabeza(L, L['i_titulo'], L['i_desc'].format(n=nr), L['base'], src(fh, 1200) if fh else '', ld, alt)
    otro = f'<p class="lt-otro"><a href="{otro_url}" hreflang="{L["otro"][0]}" lang="{L["otro"][0]}">{E("Reading guides in English" if lang == "es" else "Guías de lectura en español")}</a></p>' if otro_url else ''
    h += f'''<main><section class="lt-hero" style="background-image:url('{src(fh) if fh else ''}')"><div class="lt" style="grid-template-columns:1fr">
<div><nav class="ruta" aria-label="Ruta"><a href="{L['ruta'][0][0]}">{E(L['ruta'][0][1])}</a></nav><h1>{E(L['i_h1'])}</h1>
<p class="lt-sub">{E(L['i_sub'])}</p><ul class="lt-chips">{''.join(f'<li>{E(c.format(n=nr))}</li>' for c in L['i_chips'])}</ul>{otro}</div></div><span class="lt-cred">{cred(fh)}</span></section>
<div class="lt"><div class="lt-ir" role="group" aria-label="Género"><button type="button" data-p="" aria-pressed="true">{L['todas']}</button>{"".join(f'<button type="button" data-p="{g[0]}" aria-pressed="false">{E(g[1] if lang == "es" else g[2])} ({len(xs)})</button>' for g, xs in grupos)}</div>
'''
    for g, xs in grupos:
        h += (f'<section class="lt-sec t t-{g[3]} lt-gen" id="g-{g[0]}"><h2>{E(g[1] if lang == "es" else g[2])}</h2><div class="lt-mas">'
              + ''.join(f'<a href="{url_de(lang, k, x)}">{portada_html(x, "pt ci" if x.get("_img") else "pt")}<b>{E(x["t"])}</b><small>{E(x["a"])}</small></a>' for k, x in xs) + '</div></section>\n')
    return h + f'<p class="lt-firma">{L["i_firma"]}</p></div></main>\n' + pie(L)


def portada_ol(g, solo_es=False, idioma='spa'):
    """Portada real de Open Library (se descarga una vez y se sube al servidor). Primero una edición en español."""
    aut = g['a'].split(',')[0].split(' y ')[0]
    for extra in ([{'language': idioma}] + ([] if solo_es else [{}])):
        try:
            j = json.loads(http('https://openlibrary.org/search.json?' + urllib.parse.urlencode({'title': g['t'], 'author': aut, 'limit': 8, 'fields': 'cover_i,language', **extra}), t=25))
            for d in j.get('docs', []):
                if d.get('cover_i') and (not extra or idioma in (d.get('language') or [])):
                    b = http(f'https://covers.openlibrary.org/b/id/{d["cover_i"]}-L.jpg?default=false', t=25)
                    if len(b) > 8000: return b
        except Exception as e: print('portada', g['t'], str(e)[:60])
        time.sleep(1)
    return None


if 'publicar' in FASES and SSH:
    est = leer(EST_F, {})


def subir(ruta_srv, cont, hu, clave):
    hh = hashlib.sha1(cont.encode()).hexdigest()[:16]
    if hu.get(clave) == hh: return 0
    cp = f'www/aurzane.com/eliminar/lecturas-{HOY}/' + ruta_srv.replace(WEB + '/', '')
    r = remoto(f'if [ -f {ruta_srv} ] && [ ! -f {cp} ]; then mkdir -p "$(dirname {cp})" && cp -p {ruta_srv} {cp}; fi; mkdir -p "$(dirname {ruta_srv})" && cat > {ruta_srv}.tmp && mv {ruta_srv}.tmp {ruta_srv} && echo OK', cont)
    if 'OK' in r: hu[clave] = hh; return 1
    return 0


if 'publicar' in FASES and SSH:
    est = leer(EST_F, {})
    todas = {f[:-5]: json.load(open(os.path.join(GUIAS_D, f), encoding='utf-8')) for f in sorted(os.listdir(GUIAS_D)) if f.endswith('.json')}
    todas_en = {f[:-5]: json.load(open(os.path.join(GUIAS_EN, f), encoding='utf-8')) for f in sorted(os.listdir(GUIAS_EN)) if f.endswith('.json')}
    for k, g in todas_en.items(): g['_slug'] = slug(g['t']) or k
    hay = set(remoto(f'ls {DIRW}/portadas 2>/dev/null').split()); hay_en = set(remoto(f'ls {DIRW}/portadas-en 2>/dev/null').split())
    for k, g in todas.items():
        if k + '.jpg' in hay:
            g['_img'] = f'/biblioteca/lecturas/portadas/{k}.jpg'
            if k not in est.setdefault('portada_es', {}):   # cambiar las portadas de ediciones en otro idioma por una en español, si la hay
                b = portada_ol(g, solo_es=True)
                if b: remoto_bin(f'mkdir -p www/aurzane.com/eliminar/lecturas-{HOY}/portadas && cp -p {DIRW}/portadas/{k}.jpg www/aurzane.com/eliminar/lecturas-{HOY}/portadas/ ; cat > {DIRW}/portadas/{k}.jpg && echo OK', b)
                est['portada_es'][k] = bool(b)
            continue
        if est.get('sin_portada', {}).get(k, '') > (HOY - datetime.timedelta(days=30)).isoformat(): continue
        b = portada_ol(g); time.sleep(1)
        if b and 'OK' in remoto_bin(f'mkdir -p {DIRW}/portadas && cat > {DIRW}/portadas/{k}.jpg && echo OK', b):
            g['_img'] = f'/biblioteca/lecturas/portadas/{k}.jpg'; est.setdefault('portada_es', {})[k] = True
        else: est.setdefault('sin_portada', {})[k] = HOY.isoformat()
    for k, g in todas_en.items():   # portada de una edición en inglés; si no hay, la española
        if k + '.jpg' in hay_en: g['_img'] = f'/biblioteca/lecturas/portadas-en/{k}.jpg'; continue
        if est.get('sin_portada_en', {}).get(k, '') <= (HOY - datetime.timedelta(days=30)).isoformat():
            b = portada_ol(g, idioma='eng'); time.sleep(1)
            if b and 'OK' in remoto_bin(f'mkdir -p {DIRW}/portadas-en && cat > {DIRW}/portadas-en/{k}.jpg && echo OK', b):
                g['_img'] = f'/biblioteca/lecturas/portadas-en/{k}.jpg'; continue
            est.setdefault('sin_portada_en', {})[k] = HOY.isoformat()
        if todas.get(k, {}).get('_img'): g['_img'] = todas[k]['_img']
    # la misma obra en la biblioteca (para leerla) y en la tienda
    cat = remoto(f'cat {WEB}/biblioteca/catalogo.js'); fichas = {}
    try:
        c = json.loads(cat[cat.index('{'):cat.rindex('}') + 1])
        for l in c.get('libros', []): fichas.setdefault(nrm(l['titulo']), f'/biblioteca/libro/{l["id"]}.html')
    except Exception as e: print('catálogo', str(e)[:80])
    tienda = {nrm(x['titulo']): f'/libros/{x["id"]}/' for x in leer(os.path.join(RAIZ, 'tienda', 'catalogo.json'), [])}
    hu = est.setdefault('huellas', {}); subidos = 0
    subidos += subir(f'{DIRW}/lecturas.css', CSS, hu, 'lecturas.css')
    subidos += subir(f'{DIRW}/index.html', indice('es', todas, TX['en']['base'] if todas_en else ''), hu, 'index.html')
    for k, g in todas.items():
        ex = {'alt': alt_de(k, todas, todas_en), 'otro': url_de('en', k, todas_en[k]) if k in todas_en else '', 'ficha': fichas.get(nrm(g['t'])), 'tienda': tienda.get(nrm(g['t']))}
        subidos += subir(f'{DIRW}/{k}/index.html', pagina('es', k, g, todas, todas_en, ex), hu, f'{k}/index.html')
    DIRE = WEB + '/en/reading-guides'
    if todas_en:
        subidos += subir(f'{DIRE}/index.html', indice('en', todas_en, URL), hu, 'en/index.html')
        for k, g in todas_en.items():
            ex = {'alt': alt_de(k, todas, todas_en), 'otro': url_de('es', k, todas[k]) if k in todas else ''}
            subidos += subir(f'{DIRE}/{g["_slug"]}/index.html', pagina('en', k, g, todas_en, todas, ex), hu, f'en/{g["_slug"]}/index.html')
    if todas_en:
        vivas = {g['_slug'] for g in todas_en.values()}
        for d in remoto(f'ls -d {DIRE}/*/ 2>/dev/null').split():
            n_ = d.rstrip('/').rsplit('/', 1)[-1]
            if n_ not in vivas: remoto(f'mkdir -p www/aurzane.com/eliminar/lecturas-{HOY}/en && mv {d.rstrip("/")} www/aurzane.com/eliminar/lecturas-{HOY}/en/{n_}-$(date +%H%M%S)')
    xml = lambda urls: '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'<url><loc>{u}</loc><lastmod>{f}</lastmod></url>\n' for u, f in urls) + '</urlset>\n'
    subidos += subir(f'{DIRW}/sitemap.xml', xml([(URL, HOY)] + [(url_de('es', k, g), g['fecha']) for k, g in todas.items()]
                                            + ([(TX['en']['base'], HOY)] + [(url_de('en', k, g), g['fecha']) for k, g in todas_en.items()] if todas_en else [])), hu, 'sitemap.xml')
    remoto(f"grep -q 'biblioteca/lecturas/sitemap.xml' {WEB}/robots.txt || (mkdir -p www/aurzane.com/eliminar/lecturas-{HOY} && cp -p {WEB}/robots.txt www/aurzane.com/eliminar/lecturas-{HOY}/robots.txt && echo 'Sitemap: {URL}sitemap.xml' >> {WEB}/robots.txt)")
    if subidos: remoto('site-tools-client domain-all update id=aurzane.com flush_cache=1 >/dev/null 2>&1; true')
    est['publicadas'] = len(todas); est['publicadas_en'] = len(todas_en); guardar(EST_F, est)
    print(f'::notice title=Lecturas escolares::{len(todas)} guías en español y {len(todas_en)} en inglés publicadas, {subidos} archivos subidos')
