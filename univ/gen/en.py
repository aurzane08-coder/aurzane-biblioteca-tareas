# -*- coding: utf-8 -*-
"""AURZANE NEXUS en inglés: «Study in Spain» (23/11/2026, plan de inglés acordado con Adrián, etapa 1).

Lo llama gen.py al final, con sus datos ya cargados (universidades de España del RUCT, notas de corte, fotos, ranking).
Escribe en SALIDA/../en/ lo que se publica en https://nexus.aurzane.com/en/ :
  /en/                                  portada «Study in Spain» con todas las universidades españolas
  /en/universities/<slug>/              ficha de cada universidad española con grados (versión inglesa de la ficha española)
  /en/guides/apply-to-a-spanish-university/, /en/guides/student-visa-spain/, /en/guides/cost-of-studying-in-spain/
Nada inventado: los datos salen de los mismos registros oficiales que la versión española, y las guías citan fuentes oficiales con fecha.
Los nombres de los grados se muestran con su traducción (univ/data/grados_en.json, la rellena univ/traducir_grados.py con la IA
y un glosario fijo) y siempre con el nombre oficial en español, que es el que vale para la preinscripción.
Lo que aún no tiene traducción se guarda en univ/data/grados_en_pendientes.json para la siguiente pasada."""
import os, re, json, gzip, html, collections, urllib.parse
import cifras_idiomas as CI
import contexto as CTX

EN_BASE = '/en/'
SITIO = 'https://nexus.aurzane.com'

RAMA_EN = {'Artes y Humanidades': 'Arts and Humanities', 'Ciencias': 'Sciences', 'Ciencias de la Salud': 'Health Sciences',
           'Ciencias Sociales y Jurídicas': 'Social Sciences and Law', 'Ingeniería y Arquitectura': 'Engineering and Architecture',
           'Grado': "Bachelor's degrees", 'Otras': 'Other degrees'}
REGION_EN = {'Andalucía': 'Andalusia', 'Aragón': 'Aragon', 'Asturias': 'Asturias', 'Canarias': 'Canary Islands', 'Cantabria': 'Cantabria',
             'Castilla y León': 'Castile and León', 'Castilla-La Mancha': 'Castilla-La Mancha', 'Cataluña': 'Catalonia',
             'Comunidad Valenciana': 'Valencian Community', 'Extremadura': 'Extremadura', 'Galicia': 'Galicia', 'Comunidad de Madrid': 'Community of Madrid',
             'Madrid': 'Community of Madrid', 'Murcia': 'Region of Murcia', 'Navarra': 'Navarre', 'País Vasco': 'Basque Country', 'Euskadi': 'Basque Country',
             'La Rioja': 'La Rioja', 'Rioja': 'La Rioja', 'Islas Baleares': 'Balearic Islands', 'Ceuta': 'Ceuta', 'Melilla': 'Melilla'}
CIUDAD_EN = {'Sevilla': 'Seville', 'Zaragoza': 'Zaragoza', 'Pamplona/Iruña': 'Pamplona', 'Donostia-San Sebastián': 'San Sebastián',
             'Coruña (A)': 'A Coruña', 'Palmas de Gran Canaria (Las)': 'Las Palmas de Gran Canaria', 'Laguna (San Cristóbal de La)': 'San Cristóbal de La Laguna'}
# Precio medio del crédito de grado, primera matrícula, curso 2024-25 (Ministerio de Ciencia, Innovación y Universidades, enero de 2025).
# Solo las comunidades que publica la nota oficial; para las demás se da el rango nacional.
PRECIO_CRED = {'Galicia': 11.95, 'Asturias': 12.34, 'Canarias': 12.50, 'Andalucía': 12.62, 'Navarra': 19.29, 'Comunidad de Madrid': 18.55, 'Madrid': 18.55, 'Cataluña': 18.15}
F_PRECIOS = ('https://www.ciencia.gob.es/en/Noticias/2025/enero/estadistica-precios.universidades.html', 'Ministry of Science, Innovation and Universities, university fee statistics 2024-25')
F_UAM = ('https://uam.es/uam/en/admision-sistemas-educativos-extranjeros', 'Universidad Autónoma de Madrid, admission from foreign education systems')
F_UV = ('https://www.uv.es/uvweb/delegacion-incorporacion-UV/es/admision-grados/vias-acceso/preuniversitarios-fuera-union-europea-1285870573087.html', 'Universitat de València, access for students from outside the EU')
F_VISA = ('https://www.exteriores.gob.es/Consulados/lisboa/pt/ServiciosConsulares/Paginas/Consular/Visado-de-estudios.aspx', 'Spanish Ministry of Foreign Affairs, study visa requirements')
F_IPREM = ('https://www.ocu.org/dinero/trabajo-paro/noticias/smi-iprem', 'OCU, IPREM 2026 (unchanged at €600 a month)')
F_UNEDASISS = ('https://unedasiss.uned.es/', 'UNEDasiss (UNED), accreditation for students from foreign education systems')
F_HOMOL = ('https://educacionfpydeportes.gob.es/en/dam/jcr:7862606d-5908-4d9e-b147-ec65ac682deb/ayuda-solicitud-hom.pdf', 'Ministry of Education, Vocational Training and Sports, guide to the homologation application')

# \x92 es el apóstrofo de Windows mal leído en algunos nombres oficiales («Bachelor\x92s»): se muestra como ’
E = lambda s: html.escape(str(s or '').replace('\x92', '’'), quote=True)


def _cargar(p, defecto):
    try: return json.load(open(p, encoding='utf-8'))
    except Exception: return defecto


# ------------------------------------------------------------------ EE. UU.: todos los datos del College Scorecard (23/12/2026)
# Informe de calidad del 23/12/2026: 355 fichas de pequeños colleges «hechas en serie» (15 a 40 palabras propias). Ahora muestran
# todo lo que publica el Scorecard de cada una: también la graduación y permanencia de los centros de menos de 4 años, el coste
# total, el perfil de sus estudiantes, sus certificados y cuántos títulos da cada programa al año.
LOCALE = {11: 'a large city', 12: 'a midsize city', 13: 'a small city', 21: 'a suburb of a large city', 22: 'a suburb of a midsize city', 23: 'a suburb of a small city',
          31: 'a town on the edge of an urban area', 32: 'a distant town', 33: 'a remote town', 41: 'a rural area near a city', 42: 'a distant rural area', 43: 'a remote rural area'}
PRED = {1: 'certificates', 2: "associate degrees", 3: "bachelor's degrees", 4: 'graduate degrees'}
CERT = {1: 'Undergraduate certificates', 4: 'Post-baccalaureate certificates', 8: 'Graduate certificates'}
NIV_EN = {1: 'certificate', 2: 'associate', 3: "bachelor's", 4: 'post-bacc. certificate', 5: "master's", 6: 'doctorate', 7: 'professional doctorate', 8: 'graduate certificate'}


def _f(n): return f'{n:,}'
def _pct(x): return f'{round(x * 100)}%'
def _usd(x): return f'${_f(int(round(x)))}'


def filas_us(d):
    """[(dato, cifra, explicación)] en inglés con todo lo que trae el Scorecard de una institución."""
    neto = d.get('precio_neto_pub') if d.get('control') == 1 else d.get('precio_neto_priv')
    bajo = d.get('neto_bajo_pub') if d.get('control') == 1 else d.get('neto_bajo_priv')
    f = []
    if d.get('admision') is not None: f.append(('Acceptance rate', _pct(d['admision']), f'Out of every 100 applicants, {round(d["admision"] * 100)} are admitted.'))
    sat = [d.get(k) for k in ('sat_lec_25', 'sat_mat_25', 'sat_lec_75', 'sat_mat_75')]
    if all(v is not None for v in sat): f.append(('SAT range', f'{_f(int(sat[0] + sat[1]))} to {_f(int(sat[2] + sat[3]))}', 'The middle 50% of admitted students scored in this range (reading and math, out of 1,600).'))
    if d.get('act_25') is not None and d.get('act_75') is not None: f.append(('ACT range', f'{int(d["act_25"])} to {int(d["act_75"])}', 'The middle 50% of admitted students (out of 36).'))
    if d.get('matricula_fuera') is not None:
        f.append(('Tuition per year', _usd(d['matricula_fuera']), 'Published tuition and fees for out-of-state students, which international students usually pay.' +
                  (f' In-state: {_usd(d["matricula_estado"])}.' if d.get('matricula_estado') and d.get('matricula_estado') != d.get('matricula_fuera') else '')))
    if d.get('coste_total') is not None: f.append(('Total cost of a year', _usd(d['coste_total']), 'Tuition, housing, food, books and other costs for a full academic year, before any grants.'))
    if neto is not None: f.append(('Average net price', _usd(neto) + ' a year', 'What a first-year student with federal aid pays on average, including housing and food, after grants.'))
    if bajo is not None: f.append(('Net price for low-income families', _usd(bajo) + ' a year', 'Average for students from families earning up to $30,000 a year.'))
    if d.get('beca_pell') is not None: f.append(('Pell Grant students', _pct(d['beca_pell']), 'Undergraduates who receive a federal Pell Grant.'))
    if d.get('prestamo_fed') is not None: f.append(('Students with a federal loan', _pct(d['prestamo_fed']), 'Undergraduates who borrow through federal student loans.'))
    if d.get('permanencia') is not None: f.append(('Retention rate', _pct(d['permanencia']), 'Full-time first-year students who come back for a second year.'))
    elif d.get('permanencia_l4') is not None: f.append(('Retention rate', _pct(d['permanencia_l4']), 'Full-time first-year students who come back for a second year.'))
    if d.get('graduacion_6') is not None: f.append(('Graduation rate', _pct(d['graduacion_6']), 'Students who finish a four-year degree within six years.'))
    elif d.get('graduacion_l4') is not None: f.append(('Completion rate', _pct(d['graduacion_l4']), 'Students who finish their certificate or associate program within 150% of its normal length.'))
    if d.get('salario_10') is not None: f.append(('Earnings after 10 years', _usd(d['salario_10']) + ' a year', 'Median earnings of students ten years after they started here.'))
    if d.get('salario_6') is not None: f.append(('Earnings after 6 years', _usd(d['salario_6']) + ' a year', 'Median earnings of students six years after they started here.'))
    if d.get('deuda_mediana') is not None: f.append(('Median debt', _usd(d['deuda_mediana']), 'Median federal loan debt of students who complete their studies.'))
    if d.get('cuota_mensual') is not None: f.append(('Monthly loan payment', _usd(d['cuota_mensual']), 'Typical monthly payment on that debt over ten years.'))
    if d.get('estudiantes_grado'): f.append(('Undergraduates', _f(int(d['estudiantes_grado'])), 'Degree-seeking undergraduate students.'))
    if d.get('estudiantes_posgrado'): f.append(('Graduate students', _f(int(d['estudiantes_posgrado'])), "Master's and doctoral students."))
    if d.get('tiempo_parcial') is not None: f.append(('Part-time students', _pct(d['tiempo_parcial']), 'Undergraduates who do not study full-time, often because they work.'))
    if d.get('mujeres') is not None and d.get('estudiantes_grado', 0) >= 20: f.append(('Women', _pct(d['mujeres']), 'Share of undergraduates who are women.'))
    if d.get('mayores_25') is not None: f.append(('Students aged 25 or older', _pct(d['mayores_25']), 'Undergraduates who started or came back to study as adults.'))
    if d.get('profesores_tc') is not None: f.append(('Full-time faculty', _pct(d['profesores_tc']), 'Teaching staff who work full-time at the institution.'))
    if d.get('salario_prof'): f.append(('Average faculty salary', _usd(d['salario_prof']) + ' a month', 'Average monthly salary of full-time teaching staff.'))
    return f


def detalle_us(G, d):
    """[(título, nivel, títulos al año, (años, ganancia))] de us_programas.json.gz (clave UNITID)."""
    if 'US_DET' not in G:
        try: G['US_DET'] = (json.load(gzip.open(os.path.join(G['DATOS'], 'us_programas.json.gz'), 'rt', encoding='utf-8')) or {}).get('detalle') or {}
        except Exception: G['US_DET'] = {}
    return G['US_DET'].get(str(d.get('unitid')), []) if d else []


def puntos_us(G, u, d):
    """Datos reales de la ficha en inglés: cifras del Scorecard, programas y certificados, y el resumen «About»."""
    certs = {x[0] for x in detalle_us(G, d) if x[1] in CERT}
    return len(filas_us(d)) + len(u.get('carreras') or []) + len(certs) + (3 if CI.wiki_txt(G, f'estados-unidos/{u["slug"]}') else 0)


def decidir(G):
    """23/12/2026: qué fichas de EE. UU. en inglés van a Google (cifras_idiomas.decidir) y cuáles son la misma institución (mismo
    UNITID del Scorecard: canónica a la ficha cuyo nombre coincide con el oficial). Se llama antes de las fichas españolas, que solo
    enlazan con hreflang las que van a Google."""
    SC = G.get('SC') or {}
    us_us = [u for u in G['por_pais'].get('Estados Unidos', []) if SC.get(u['id'])]
    pref = SITIO + EN_BASE + 'universities/united-states/'
    est = {k: v for k, v in CI.cargar_fuera(G['DATOS']).items() if k.startswith(pref)}
    flojas, imp = CI.informe_flojas()
    por_id = collections.defaultdict(list)
    for u in us_us: por_id[SC[u['id']]['unitid']].append(u)
    canon = {}
    for l in por_id.values():
        if len(l) < 2: continue
        best = max(l, key=lambda u: (u['nombre'].lower() == (SC[u['id']].get('nombre_oficial') or '').lower(), len(u.get('carreras') or []), -len(u['slug'])))
        for u in l:
            if u is not best: canon[u['slug']] = best['slug']
    fuera = set()
    for u in us_us:
        url = pref + u['slug'] + '/'
        if u['slug'] in canon or CI.decidir(url, puntos_us(G, u, SC[u['id']]), est, flojas, imp): fuera.add(u['slug'])
    CI.guardar_fuera(G['DATOS'], est, [pref])
    if G.get('NUCLEO_ON'):   # 27/12/2026: núcleo de NEXUS (gen.py): en inglés solo van a Google las de fichas del núcleo
        _es = G['SITIO'] + G['BASE'] + G['PSLUG']['Estados Unidos'] + '/'
        fuera |= {u['slug'] for u in us_us if _es + u['slug'] + '/' not in G['NUCLEO']}
    G['US_EN_FUERA'] = fuera; G['US_EN_CANON'] = canon
    G['US_CON_EN'].difference_update(fuera)
    print(f'EN: fichas de EE. UU. fuera de Google {len(fuera)} de {len(us_us)} (duplicadas con canónica {len(canon)}, marcadas por un informe {len(est)})')


def generar(G):
    """G = globals() de gen.py."""
    DATOS, SALIDA, HOY, V = G['DATOS'], G['SALIDA'], G['HOY'], G['V']
    BASE = G['BASE']; fmt = lambda n: f'{n:,}'   # en inglés, miles con coma
    _ab = lambda n: n if n < 100 else (n // 10 * 10 if n < 1000 else n // 1000 * 1000)   # cifras redondeadas hacia abajo
    mas_ = lambda n: fmt(n) if _ab(n) == n else fmt(_ab(n)) + '+'
    sobre = lambda n: fmt(n) if _ab(n) == n else 'over ' + fmt(_ab(n))
    fmt_nota = G['fmt_nota']; commons = G['commons']; iniciales = G['iniciales']; slug = G['slug']
    rank_de = G['rank_de']; NC_CURSO = G.get('NC_CURSO') or ''
    us = [u for u in G['por_pais'].get('España', []) if u['n']]
    if not us:
        print('EN: sin universidades españolas con grados; no se genera'); return
    TRAD = _cargar(os.path.join(DATOS, 'grados_en.json'), {})
    # Idioma de cada grado según su memoria en el RUCT (univ/idiomas.py). «en» = solo en inglés; «mixto» = inglés y otra lengua.
    IDI = _cargar(os.path.join(DATOS, 'idiomas_grados.json'), {})
    def idioma(c):
        ls = set()
        for k in c.get('cods') or []:
            ls |= set((IDI.get(k) or {}).get('idiomas') or [])
        if 'INGLÉS' not in ls: return ''
        return 'en' if ls == {'INGLÉS'} else 'mixto'
    pendientes = set()
    RAIZ = os.path.normpath(os.path.join(SALIDA, '..', 'en'))
    URLS = []

    def esc(ruta, contenido):
        p = os.path.join(RAIZ, ruta); os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w', encoding='utf-8').write(contenido)

    def tr(t):   # nombre oficial en español -> inglés (o None si aún no hay traducción revisada)
        x = TRAD.get(t)
        if not x: pendientes.add(t)
        return x

    def region_en(r): return REGION_EN.get(r, r)
    def ciudad_en(c): return CIUDAD_EN.get(c, c)
    def lugar_en(u): return ', '.join(x for x in [ciudad_en(u['ciudad']), region_en(u['region'])] if x) or 'Spain'
    def tipo_en(u): return 'public' if u['tipo'] == 'Pública' else 'private'
    def url_es(u): return f'{SITIO}{BASE}espana/{u["slug"]}/'
    def url_en(u): return f'{SITIO}{EN_BASE}universities/{u["slug"]}/'

    def cabeza(titulo, desc, canon, alt_es=None, og=None, jsonld=None, precarga=None, robots=None):
        alts = f'<link rel="alternate" hreflang="en" href="{E(canon)}">' + (f'<link rel="alternate" hreflang="es" href="{E(alt_es)}"><link rel="alternate" hreflang="x-default" href="{E(alt_es)}">' if alt_es else '')
        return f'''<!DOCTYPE html>
<html lang="en" data-v="{V}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="aurzane-idiomas" content="no">
<script src="https://aurzane.com/aurzane-paleta.js"></script>
<title>{E(titulo)}</title>{f'<meta name="robots" content="{robots}">' if robots else ''}
{f'<link rel="preload" as="image" href="{E(precarga)}" fetchpriority="high">' if precarga else ''}
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{E(canon)}">
{alts}
<meta property="og:title" content="{E(titulo)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{E(canon)}">
<meta property="og:image" content="{E(og or SITIO + BASE + 'og.jpg')}">
<meta property="og:locale" content="en_GB">
<meta name="twitter:card" content="summary_large_image">
{f'<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>' if jsonld else ''}
{G['FUENTES']}
<link rel="stylesheet" href="{BASE}assets/univ.css?v={V}">
<meta name="google-adsense-account" content="{G['ADS']}">
{G['script_ads'](canon)}
</head>
<body class="nexus-en">
<div class="utility"><div class="wrap"><div class="eco"><a href="https://aurzane.com/">AURZANE</a><a href="https://mind.aurzane.com/en/">MIND</a><a class="activo" href="{EN_BASE}">NEXUS</a></div><button type="button" id="btnTema">🌓 Theme</button></div></div>
'''

    def topbar(actual='', es_url=None):
        def a(href, txt, k): return f'<a href="{href}"{" aria-current=page" if k == actual else ""}>{txt}</a>'
        return f'''<header class="topbar"><div class="wrap">
<a class="brand" href="{EN_BASE}">AUR<span class="z">Z</span>ANE<small>/ Study in Spain</small></a>
<button class="menu-btn" type="button" aria-expanded="false" aria-controls="topnav">☰ Menu</button>
<nav class="topnav" id="topnav" aria-label="Study in Spain">
{a(EN_BASE, 'Study in Spain', 'inicio')}
{a(EN_BASE + 'universities/', 'Universities', 'unis')}
{a(EN_BASE + 'degrees-taught-in-english/', 'Degrees in English', 'ingles')}
{a(EN_BASE + 'guides/apply-to-a-spanish-university/', 'How to apply', 'apply')}
{a(EN_BASE + 'guides/student-visa-spain/', 'Student visa', 'visa')}
{a(EN_BASE + 'guides/cost-of-studying-in-spain/', 'Costs', 'costs')}
<a class="cuenta" href="{E(es_url or SITIO + BASE + 'espana/')}" hreflang="es" lang="es">Español</a>
</nav></div></header>
'''

    def pie():
        return f'''<footer><div class="wrap"><span>© {HOY.year} AURZANE NEXUS · Study in Spain</span><span><a href="{EN_BASE}">Study in Spain</a><a href="{EN_BASE}universities/">Universities</a><a href="{BASE}acerca/" hreflang="es">Sources and method (Spanish)</a><a href="https://aurzane.com/privacidad.html" hreflang="es">Privacy</a></span></div></footer>
<script src="{BASE}assets/univ.js?v={V}" defer></script>
</body></html>
'''

    def migas(*partes):
        return '<p class="migas">' + '<span>/</span>'.join(f'<a href="{h}">{E(t)}</a>' if h else E(t) for t, h in partes) + '</p>'

    def fuentes(lista):
        return '<p class="fuente">Sources: ' + '; '.join(f'<a href="{E(u)}" target="_blank" rel="noopener">{E(t)}</a>' for u, t in lista) + f'. Checked on {HOY.strftime("%-d %B %Y")}.</p>'

    def precio_txt(u):
        if u['tipo'] != 'Pública':
            return ('Private universities set their own tuition fees, and they are usually much higher than at public universities. '
                    'Check the official website of the university for the current price of each degree.')
        p = PRECIO_CRED.get(u['region'])
        base = (f'At public universities the price per credit is set by each regional government. In {region_en(u["region"])} the average price of a credit '
                f'in a first-enrolment bachelor\'s degree was €{p:.2f} in 2024-25, so a full year of 60 ECTS credits costs roughly €{fmt(round(p * 60))}.' if p else
                'At public universities the price per credit is set by each regional government. In 2024-25 the average price of a credit in a first-enrolment '
                'bachelor\'s degree ranged from €11.95 (Galicia) to €19.29 (Navarre), so a full year of 60 ECTS credits costs roughly €720 to €1,160.')
        return base + ' Some regions charge more to students from outside the EU who are not resident in Spain, so check the fee page of the university.'

    def tarjeta(u):
        foto = (f'<div class="uc-foto"><img src="{E(u["foto"])}" alt="" loading="lazy" onerror="this.parentNode.classList.add(\'sin\');this.remove()"><span>{E(iniciales(u["nombre"]))}</span></div>'
                if u.get('foto') else f'<div class="uc-foto sin"><span>{E(iniciales(u["nombre"]))}</span></div>')
        return (f'<article class="uc" data-region="{E(region_en(u["region"]))}" data-tipo="{tipo_en(u)}" data-q="{E((u["nombre"] + " " + u["ciudad"] + " " + region_en(u["region"])).lower())}">{foto}'
                f'<div class="top"><span class="mono" aria-hidden="true">{E(iniciales(u["nombre"]))}</span><div style="min-width:0;flex:1"><h3><a href="{EN_BASE}universities/{u["slug"]}/">{E(u["nombre"])}</a></h3>'
                f'<p class="lugar">📍 {E(lugar_en(u))}</p></div></div><div class="etqs"><span class="etq {"pub" if u["tipo"] == "Pública" else "priv"}">{"Public" if u["tipo"] == "Pública" else "Private"}</span>'
                + ('<span class="etq">Online</span>' if u['extra'].get('en_linea') else '') +
                f'</div><div class="pie"><span><b>{fmt(u["n"])}</b> bachelor\'s degree{"s" if u["n"] != 1 else ""}</span><span aria-hidden="true">→</span></div></article>')

    # ------------------------------------------------------------------ fichas
    for u in us:
        canon = url_en(u)
        grupos = collections.OrderedDict()
        for c in sorted(u['carreras'], key=lambda c: (tr(c['n']) or c['n']).lower()):
            grupos.setdefault(c['grupo'] or 'Otras', []).append(c)
        orden_g = sorted(grupos, key=lambda g: (-len(grupos[g]), g))
        chips = ''
        if len(orden_g) > 1:
            chips = ('<div class="chips" role="group" aria-label="Filter by branch"><button type="button" class="chip" aria-pressed="true" data-area="">All</button>' +
                     ''.join(f'<button type="button" class="chip" aria-pressed="false" data-area="{E(g)}">{E(RAMA_EN.get(g, g))} ({len(grupos[g])})</button>' for g in orden_g) + '</div>')
        lis = ''
        for g in orden_g:
            items = ''
            for c in grupos[g]:
                en = tr(c['n'])
                der = []
                if c.get('nota'): der.append(f'Cut-off mark {fmt_nota(c["nota"]).replace(",", ".")} / 14')
                if c.get('cred'): der.append(f'{c["cred"]} ECTS')
                li_ = idioma(c)
                if li_: der.insert(0, 'Taught in English' if li_ == 'en' else 'Taught partly in English')
                if c.get('mod'): der.append('Online' if c['mod'] == ['En línea'] else ' · '.join(c['mod']))
                if c.get('sedes') and (len(c['sedes']) > 1 or c['sedes'][0] != u['ciudad']): der.append(', '.join(ciudad_en(s) for s in c['sedes'][:4]) + ('…' if len(c['sedes']) > 4 else ''))
                nombre = (f'{E(en)}<small lang="es">Official name: {E(c["n"])}</small>' if en else f'<span lang="es">{E(c["n"])}</span><small>Official name in Spanish (English translation coming soon)</small>')
                items += f'<li><span>{nombre}</span>{"<small>" + E(" · ".join(der)) + "</small>" if der else ""}</li>'
            lis += f'<div class="grupo" data-area="{E(g)}"><h3><span>{E(RAMA_EN.get(g, g))}</span><span>{len(grupos[g])}</span></h3><ul class="carreras">{items}</ul></div>'
        n = u['n']
        con_nota = sum(1 for c in u['carreras'] if c.get('nota'))
        bloque_c = (f'<section class="card" id="degrees"><div class="carr-cab"><h2>{fmt(n)} official bachelor\'s degree{"s" if n != 1 else ""}</h2>'
                    + (f'<input type="search" class="carr-busca" placeholder="Search its degrees" aria-label="Search degrees">' if n > 8 else '') + f'</div>{chips}{lis}'
                    '<p id="carrVacio" class="sub" hidden>No degrees match that search.</p>'
                    + (f'<p class="sub" style="margin-top:12px">Cut-off marks are the lowest admission grade that got a place in the {E(NC_CURSO) or "latest"} academic year, on the Spanish scale from 5 to 14. '
                       'They change every year with the number of places and applicants.</p>' if con_nota else '') + '</section>')
        lugar = lugar_en(u)
        tipo = tipo_en(u)
        rk = rank_de(u)
        _cl = f'{G["PSLUG"]["España"]}/{u["slug"]}'
        oficial = CI.bloque_oficial(G, u, _cl, 'en')   # 23/12/2026: «en cifras oficiales», como la ficha española
        sobre_h = CI.sobre_en(G, u, _cl, ya_est=bool(oficial))
        intro = (f'{u["nombre"]} is a {tipo} university based in {lugar}, Spain. It offers {fmt(n)} official bachelor\'s degree{"s" if n != 1 else ""} '
                 f'listed in the Spanish government\'s Registry of Universities, Centres and Degrees (RUCT).')
        if u['extra'].get('anio'): intro += f' It was established in {u["extra"]["anio"]}.'
        if u['extra'].get('en_linea'): intro += ' It teaches online, so you can study without moving to its city.'
        top = [RAMA_EN.get(g, g) for g in orden_g if g in RAMA_EN and g not in ('Grado', 'Otras')][:3]
        if len(top) > 1: intro += f' Most of its degrees are in {", ".join(top[:-1])} and {top[-1]}.'
        n_en = sum(1 for c in u['carreras'] if idioma(c))
        intl_en = (f'<p><b>Degrees in English:</b> according to the official registry, {fmt(n_en)} of its degrees {"is" if n_en == 1 else "are"} taught fully or partly in English. '
                   f'They are marked in the list above. <a href="{EN_BASE}degrees-taught-in-english/">See all degrees taught in English in Spain →</a></p>') if n_en else ''
        intl = (f'<section class="card" id="international"><h2>Studying at {E(u["nombre"])} as an international student</h2>' + intl_en +
                '<p><b>From an EU country, or with the International or European Baccalaureate:</b> you can apply with your own school-leaving qualification. '
                'You first get an accreditation from UNEDasiss, the service run by the Spanish open university (UNED), which converts your grade to the Spanish scale. '
                'You can raise your admission grade up to 14 points with the specific competence tests (PCE).</p>'
                '<p><b>From outside the EU:</b> you usually need to have your secondary studies recognised as equivalent to the Spanish Bachillerato (homologación), '
                'through the Ministry of Education, and then get the UNEDasiss accreditation. You can apply for the accreditation as soon as you have filed the homologation request.</p>'
                '<p><b>Language:</b> most bachelor\'s degrees at Spanish universities are taught in Spanish, and in some regions partly in Catalan, Galician or Basque. '
                'Many universities ask international students for a B2 level of Spanish. Check the language of each degree on the university\'s website.</p>'
                f'<p><a href="{EN_BASE}guides/apply-to-a-spanish-university/">Read the full guide: how to apply to a Spanish university →</a></p></section>')
        costes = (f'<section class="card" id="costs"><h2>Tuition fees</h2><p>{E(precio_txt(u))}</p>'
                  f'<p>If you come from outside the EU, the student visa asks you to show at least €600 a month (100% of the IPREM, unchanged in 2026) to cover your living costs. '
                  f'<a href="{EN_BASE}guides/cost-of-studying-in-spain/">See the full cost guide →</a></p></section>')
        faq = [(f'Is {u["nombre"]} public or private?', f'According to the official registry it is a {tipo} university.'),
               (f'Where is {u["nombre"]}?', f'It is based in {lugar}, Spain.' + (' It also teaches online.' if u['extra'].get('en_linea') else '')),
               (f'How many degrees does {u["nombre"]} offer?', f'The official registry lists {fmt(n)} bachelor\'s degree{"s" if n != 1 else ""}. You can see all of them on this page, grouped by branch of knowledge.'),
               ('Can international students study here?', 'Yes. Students from other countries apply through UNEDasiss and, if they come from outside the EU, usually need the homologation of their secondary studies first. Most degrees are taught in Spanish.')]
        faq_h = ''.join(f'<details><summary>{E(q)}</summary><p>{E(r)}</p></details>' for q, r in faq)
        about = f'<section class="card guia-auto"><h2>About {E(u["nombre"])}</h2><p>{E(intro)}</p><h3>Frequently asked questions</h3>{faq_h}</section>'
        dato = [('Country', 'Spain'), ('City', E(ciudad_en(u['ciudad']) or '-'))]
        if u['region']: dato.append(('Region', E(region_en(u['region']))))
        dato.append(('Type', 'Public' if u['tipo'] == 'Pública' else 'Private'))
        if u['extra'].get('acronimo'): dato.append(('Acronym', E(u['extra']['acronimo'])))
        if u['extra'].get('anio'): dato.append(('Established', E(u['extra']['anio'])))
        if u['extra'].get('en_linea'): dato.append(('Mode', 'Online'))
        if rk: dato.append(('World ranking', f'No. {fmt(rk[0])} in the world · No. {fmt(rk[1])} in Spain <small>(by scientific citations, OpenAlex)</small>'))
        if u['web']:
            dom = re.sub(r'^https?://(www\.)?', '', u['web']).rstrip('/')
            dato.append(('Website', f'<a href="{E(u["web"])}" target="_blank" rel="noopener nofollow">{E(dom)}</a>'))
        datos_h = '<dl class="datos">' + ''.join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in dato) + '</dl>'
        vec = [v for v in us if v is not u and v['ciudad'] == u['ciudad']][:6]
        cerca = (f'<section class="card"><h2>Other universities in {E(ciudad_en(u["ciudad"]))}</h2><ul class="cercanas">' + ''.join(
            f'<li><a href="{EN_BASE}universities/{v["slug"]}/">{E(v["nombre"])}</a><small>{"Public" if v["tipo"] == "Pública" else "Private"} · {fmt(v["n"])} degree{"s" if v["n"] != 1 else ""}</small></li>' for v in vec) + '</ul></section>') if vec else ''
        cta = (f'<section class="cta"><b>Prefer Spanish?</b><p>This page is also available in Spanish, with the Spanish admission grade calculator.</p>'
               f'<a class="btn btn-luz" href="{url_es(u)}" hreflang="es" lang="es">Ver en español</a></section>')
        meta = [f'<li>📍 {E(lugar)}</li>', f'<li>{"🏛️" if u["tipo"] == "Pública" else "🏢"} {"Public" if u["tipo"] == "Pública" else "Private"} university</li>', f'<li>📚 {fmt(n)} bachelor\'s degree{"s" if n != 1 else ""}</li>']
        if rk: meta.append(f'<li>🌍 No. {fmt(rk[0])} in the world</li>')
        tit = next(t for t in (f'{u["nombre"]}: {fmt(n)} degrees, admission and fees', f'{u["nombre"]}: degrees, admission and fees', f'{u["nombre"]}: degrees and fees', u['nombre']) if len(t) <= 65)
        desc = f'{u["nombre"]} ({lugar}, Spain): its {fmt(n)} official bachelor\'s degrees in English, cut-off marks, tuition fees and how to apply as an international student.'
        jl = {'@context': 'https://schema.org', '@type': 'CollegeOrUniversity', 'name': u['nombre'], 'url': u['web'] or canon,
              'address': {'@type': 'PostalAddress', 'addressLocality': u['ciudad'] or None, 'addressRegion': u['region'] or None, 'addressCountry': 'ES'}}
        jl['address'] = {k: v for k, v in jl['address'].items() if v}
        fa = u.get('foto_archivo') or u.get('foto_ciudad')
        hf = f' style="--foto:url(\'{commons(fa, 960)}\')"' if fa else ''
        cred = (f'<a class="credito-foto" href="https://commons.wikimedia.org/wiki/File:{E(fa.replace(" ", "_"))}" target="_blank" rel="noopener">📷 Photo: Wikimedia Commons</a>') if fa else ''
        h = cabeza(tit, desc, canon, url_es(u), og=commons(fa, 1280) if fa else None, jsonld=jl, precarga=commons(fa, 960) if fa else None) + topbar('unis', url_es(u)) + f'''
<main><section class="hero ficha-h{' con-foto' if hf else ''}"{hf}><div class="wrap">{migas(("Study in Spain", EN_BASE), ("Universities", EN_BASE + "universities/"), (u["nombre"], ""))}
<div class="fila" style="margin-top:16px"><span class="mono" aria-hidden="true">{E((u["extra"].get("acronimo") or iniciales(u["nombre"]))[:5])}</span><div><h1 style="margin:0">{E(u["nombre"])}</h1></div></div>
<ul class="meta">{''.join(meta)}</ul>
<div class="acc">{f'<a class="btn btn-luz" href="{E(u["web"])}" target="_blank" rel="noopener nofollow">Official website ↗</a>' if u["web"] else ''}<a class="btn btn-claro" href="#degrees">See degrees</a>{'<a class="btn btn-claro" href="#official-figures">Official figures</a>' if oficial else ''}<a class="btn btn-claro" href="#international">How to apply</a><a class="btn btn-claro" href="{url_es(u)}" hreflang="es" lang="es">Español</a></div>
{cred}</div></section>
<div class="wrap"><div class="ficha"><div>{oficial}{sobre_h}{bloque_c}{intl}{costes}{about}</div>
<aside><section class="card"><h2>Key facts</h2>{datos_h}</section>{cta}{cerca}</aside></div>
{fuentes([("https://www.educacion.gob.es/ruct/home", "Registry of Universities, Centres and Degrees (RUCT), Spanish Ministry of Science, Innovation and Universities"), F_PRECIOS, F_UAM, F_IPREM] + ([("https://www.eter-project.com", "ETER (European Tertiary Education Register)")] if oficial else []) + ([("https://www.wikidata.org/", "Wikidata and Wikipedia (CC BY-SA 4.0)")] if sobre_h else []))}
</div></main>''' + pie()
        esc(f'universities/{u["slug"]}/index.html', h)
        URLS.append(canon)

    # ------------------------------------------------------------------ listado y portada
    regiones = sorted({region_en(u['region']) for u in us if u['region']})
    filtro = (f'<div class="en-filtro"><label><span class="vh">Search</span><input type="search" id="enQ" placeholder="University, city or region" autocomplete="off"></label>'
              f'<label><span class="vh">Region</span><select id="enR"><option value="">All regions</option>{"".join(f"<option>{E(r)}</option>" for r in regiones)}</select></label>'
              '<label><span class="vh">Type</span><select id="enT"><option value="">Public and private</option><option value="public">Public</option><option value="private">Private</option></select></label>'
              f'<p id="enN" aria-live="polite"><b>{len(us)}</b> universities</p></div>')
    js = ('<script>(function(){var q=document.getElementById("enQ"),r=document.getElementById("enR"),t=document.getElementById("enT"),n=document.getElementById("enN");'
          'function f(){var a=(q.value||"").toLowerCase().trim(),k=0;document.querySelectorAll("#enGrid .uc").forEach(function(c){'
          'var ok=(!a||c.dataset.q.indexOf(a)>=0)&&(!r.value||c.dataset.region===r.value)&&(!t.value||c.dataset.tipo===t.value);c.hidden=!ok;if(ok)k++;});'
          'n.innerHTML="<b>"+k+"</b> universit"+(k===1?"y":"ies");}[q,r,t].forEach(function(x){x.addEventListener("input",f);x.addEventListener("change",f);});})();</script>')
    orden = sorted(us, key=lambda x: (0 if x['tipo'] == 'Pública' else 1, -x['n'], x['nombre']))
    grid = f'<div class="grid-u" id="enGrid">{"".join(tarjeta(u) for u in orden)}</div>'
    n_pub = sum(1 for u in us if u['tipo'] == 'Pública'); n_grados = sum(u['n'] for u in us)
    lista_h = cabeza(f'Universities in Spain: {len(us)} public and private universities', f'All {len(us)} Spanish universities with official bachelor\'s degrees, in English: degrees, cut-off marks, fees and how to apply from abroad.',
                     SITIO + EN_BASE + 'universities/', SITIO + BASE + 'espana/') + topbar('unis') + f'''
<main><section class="hero"><div class="wrap">{migas(("Study in Spain", EN_BASE), ("Universities", ""))}
<h1>Universities in Spain</h1><p class="lead">{len(us)} universities, {n_pub} of them public, with {('over ' + fmt(n_grados // 1000 * 1000)) if n_grados >= 1000 and n_grados % 1000 else fmt(n_grados)} official bachelor's degrees between them. Every degree comes from the Spanish government's official registry.</p></div></section>
<div class="wrap" style="padding-top:28px">{filtro}{grid}</div></main>{js}''' + pie()
    esc('universities/index.html', lista_h)
    URLS.append(SITIO + EN_BASE + 'universities/')

    # ------------------------------------------------------------------ grados que se imparten en inglés (24/11/2026)
    filas_en = []
    for u in us:
        for c in u['carreras']:
            li_ = idioma(c)
            if li_: filas_en.append((u, c, li_))
    mirados = sum(1 for u in us for c in u['carreras'] if any(k in IDI for k in (c.get('cods') or [])))
    total_c = sum(len(u['carreras']) for u in us)
    if filas_en:
        FOTO_RAMA = {'Ciencias Sociales y Jurídicas': 'empresa trabajo dinero', 'Ingeniería y Arquitectura': 'arquitectura obra', 'Ciencias de la Salud': 'medico salud',
                     'Ciencias': 'laboratorio investigacion', 'Artes y Humanidades': 'lectura libro', 'Grado': 'estudiantes universidad', 'Otras': 'campus universidad'}
        por_rama = collections.OrderedDict()
        for u, c, li_ in sorted(filas_en, key=lambda x: ((tr(x[1]['n']) or x[1]['n']).lower(), x[0]['nombre'])):
            por_rama.setdefault(c['grupo'] or 'Otras', []).append((u, c, li_))
        n_en_solo = sum(1 for x in filas_en if x[2] == 'en'); n_unis = len({x[0]['slug'] for x in filas_en})
        def tarjeta_en(u, c, li_):
            en = tr(c['n'])
            nombre = f'<b>{E(en)}</b><small lang="es">{E(c["n"])}</small>' if en else f'<b lang="es">{E(c["n"])}</b>'
            extra = []
            if c.get('nota'): extra.append(f'Cut-off {fmt_nota(c["nota"]).replace(",", ".")} / 14')
            if c.get('cred'): extra.append(f'{c["cred"]} ECTS')
            if c.get('mod') == ['En línea']: extra.append('Online')
            return (f'<li data-q="{E(((en or "") + " " + c["n"] + " " + u["nombre"] + " " + u["ciudad"]).lower())}" data-region="{E(region_en(u["region"]))}" data-li="{li_}" data-tipo="{tipo_en(u)}">'
                    f'<span class="ie-badge {li_}">{"Fully in English" if li_ == "en" else "English and Spanish"}</span>{nombre}'
                    f'<a class="ie-uni" href="{EN_BASE}universities/{u["slug"]}/">{E(u["nombre"])}</a>'
                    f'<span class="ie-meta">{E(lugar_en(u))} · {"Public" if u["tipo"] == "Pública" else "Private"}{" · " + E(" · ".join(extra)) if extra else ""}</span></li>')
        secciones = ''.join(f'<section class="ie-rama" data-foto="{E(FOTO_RAMA.get(g, "estudiantes universidad"))} {E(g)}"><h2>{E(RAMA_EN.get(g, g))}<small>{len(v)} degree{"s" if len(v) != 1 else ""}</small></h2>'
                            f'<ul class="ie-grid">{"".join(tarjeta_en(*x) for x in v)}</ul></section>' for g, v in sorted(por_rama.items(), key=lambda kv: -len(kv[1])))
        regs = sorted({region_en(x[0]['region']) for x in filas_en if x[0]['region']})
        filtro_ie = (f'<div class="en-filtro ie-filtro"><label><span class="vh">Search</span><input type="search" id="ieQ" placeholder="Degree, university or city" autocomplete="off"></label>'
                     f'<label><span class="vh">Region</span><select id="ieR"><option value="">All regions</option>{"".join(f"<option>{E(r)}</option>" for r in regs)}</select></label>'
                     '<label><span class="vh">Language</span><select id="ieL"><option value="">Fully or partly in English</option><option value="en">Fully in English</option><option value="mixto">English and Spanish</option></select></label>'
                     '<label><span class="vh">Type</span><select id="ieT"><option value="">Public and private</option><option value="public">Public</option><option value="private">Private</option></select></label>'
                     f'<p id="ieN" aria-live="polite"><b>{len(filas_en)}</b> degrees</p></div>')
        js_ie = ('<script>(function(){var q=document.getElementById("ieQ"),r=document.getElementById("ieR"),l=document.getElementById("ieL"),t=document.getElementById("ieT"),n=document.getElementById("ieN");'
                 'function f(){var a=(q.value||"").toLowerCase().trim(),k=0;document.querySelectorAll(".ie-grid li").forEach(function(c){'
                 'var ok=(!a||c.dataset.q.indexOf(a)>=0)&&(!r.value||c.dataset.region===r.value)&&(!l.value||c.dataset.li===l.value)&&(!t.value||c.dataset.tipo===t.value);c.hidden=!ok;if(ok)k++;});'
                 'document.querySelectorAll(".ie-rama").forEach(function(s){s.hidden=!s.querySelector("li:not([hidden])");});'
                 'n.innerHTML="<b>"+k+"</b> degree"+(k===1?"":"s");document.getElementById("ieNada").hidden=k>0;}[q,r,l,t].forEach(function(x){x.addEventListener("input",f);x.addEventListener("change",f);});})();</script>')
        aviso_cob = ('' if mirados >= total_c * 0.97 else
                     f'<p class="ie-nota">We are checking the official records degree by degree: so far {fmt(mirados)} of {fmt(total_c)}. This list grows automatically as the check advances.</p>')
        canon_ie = SITIO + EN_BASE + 'degrees-taught-in-english/'
        tit_ie = f"Bachelor's degrees taught in English in Spain ({sobre(len(filas_en))} official degrees)"
        desc_ie = (f'{sobre(len(filas_en)).capitalize()} official bachelor\'s degrees at {n_unis} Spanish universities are taught fully or partly in English, according to the government registry (RUCT). '
                   'Search by subject, region and university, with cut-off marks and fees.')
        jl_ie = {'@context': 'https://schema.org', '@type': 'ItemList', 'name': tit_ie, 'url': canon_ie, 'numberOfItems': len(filas_en)}
        faq_ie = [('What does "English and Spanish" mean?', 'The university declares in its official degree report that the degree is taught in English and in Spanish (or in another regional language). Usually that means some groups or some subjects are in English. Check on the university website which part you can take entirely in English.'),
                  ('Do I need to speak Spanish for a degree taught in English?', 'Not for the classes taught in English, but the university may ask for Spanish for the parts that are not, and you will need it for daily life. Each university sets its own language requirements, often a B2 level in the language of instruction.'),
                  ('Is the admission process the same?', 'Yes. Degrees taught in English are official Spanish degrees and you apply through the same route: UNEDasiss accreditation and, if you studied outside the EU, homologation. Some private universities run their own admission process as well.'),
                  ('Where does this list come from?', 'From the Registry of Universities, Centres and Degrees (RUCT) of the Spanish Ministry of Science, Innovation and Universities. For every degree we read the languages that each teaching centre declares in the official report. The list is checked again automatically every few months.')]
        ie_h = cabeza(tit_ie, desc_ie, canon_ie, jsonld=jl_ie) + topbar('ingles') + f"""
<main><section class="hero en-hero ie-hero"><div class="wrap">{migas(("Study in Spain", EN_BASE), ("Degrees taught in English", ""))}
<p class="eyebrow">Official data · Spanish government registry</p>
<h1>Bachelor's degrees taught in English in Spain</h1>
<p class="lead">{sobre(len(filas_en)).capitalize()} official bachelor's degrees at {sobre(n_unis)} Spanish universities are taught fully or partly in English. Filter them by subject, region, language and type of university.</p>
<ul class="stats"><li><b>{mas_(len(filas_en))}</b><span>degrees with English</span></li><li><b>{mas_(n_en_solo)}</b><span>fully in English</span></li><li><b>{mas_(n_unis)}</b><span>universities</span></li></ul>
</div></section>
<div class="wrap" style="padding-top:28px">{aviso_cob}{filtro_ie}{secciones}<p id="ieNada" class="ie-nota" hidden>No degree matches these filters. Try another region or remove the search words.</p>
<section class="card guia-auto" style="margin-top:36px"><h2>Before you choose</h2>
<p>"Fully in English" means every teaching centre of that degree declares English as its only language of instruction. "English and Spanish" means the degree is taught in English and in another language, so check which groups or subjects you can take in English.</p>
<p>You apply to these degrees in the same way as to any Spanish degree. <a href="{EN_BASE}guides/apply-to-a-spanish-university/">Read how to apply →</a></p>
<h3>Frequently asked questions</h3>{"".join(f"<details><summary>{E(q_)}</summary><p>{E(r_)}</p></details>" for q_, r_ in faq_ie)}</section>
{fuentes([("https://www.educacion.gob.es/ruct/home", "Registry of Universities, Centres and Degrees (RUCT), Spanish Ministry of Science, Innovation and Universities")])}
</div></main>{js_ie}""" + pie()
        esc('degrees-taught-in-english/index.html', ie_h)
        URLS.append(canon_ie)
        print(f'EN: {len(filas_en)} grados en inglés en {n_unis} universidades (mirados {mirados} de {total_c})')

    destacadas = sorted(us, key=lambda x: (-(1 if rank_de(x) else 0), (rank_de(x) or [10 ** 9])[0], -x['n']))[:6]
    guia_cards = ''.join(f'<a class="en-guia" href="{EN_BASE}guides/{s}/"><b>{t}</b><span>{d}</span></a>' for s, t, d in (
        ('apply-to-a-spanish-university', 'How to apply', 'UNEDasiss, homologation, the 14-point grade and the language you need.'),
        ('student-visa-spain', 'Student visa', 'Documents, the money you must show and what to do when you arrive.'),
        ('cost-of-studying-in-spain', 'What it costs', 'Public and private tuition, and the minimum budget for living costs.')))
    portada = cabeza('Study in Spain: universities, admission and costs for international students',
                     f'Everything you need to study a bachelor\'s degree in Spain: {len(us)} universities and {fmt(n_grados)} official degrees in English, how to apply from abroad, the student visa and real costs.',
                     SITIO + EN_BASE, SITIO + BASE + 'espana/') + topbar('inicio') + f'''
<main><section class="hero en-hero"><div class="wrap">
<p class="eyebrow">AURZANE NEXUS · in English</p>
<h1>Study in Spain</h1>
<p class="lead">Spain has {len(us)} universities with {fmt(n_grados)} official bachelor's degrees. Public universities charge from about €720 a year, and you can apply from anywhere in the world. Here is how it works, step by step, with official sources.</p>
<div class="acc"><a class="btn btn-luz" href="{EN_BASE}universities/">Browse the universities</a><a class="btn btn-claro" href="{EN_BASE}guides/apply-to-a-spanish-university/">How to apply</a></div></div></section>
<div class="wrap" style="padding-top:32px">
<section class="en-guias">{(f'<a class="en-guia" href="{EN_BASE}degrees-taught-in-english/"><b>Degrees in English</b><span>{fmt(len(filas_en))} official degrees taught fully or partly in English, by subject and region.</span></a>' if filas_en else '')}{guia_cards}</section>
<h2 class="en-h2">Top universities by research</h2>
<div class="grid-u">{"".join(tarjeta(u) for u in destacadas)}</div>
<p style="margin:18px 0 40px"><a class="btn btn-osc" href="{EN_BASE}universities/">See all {len(us)} universities</a></p>
<section class="card guia-auto"><h2>Studying a bachelor's degree in Spain, in short</h2>
<p>A Spanish bachelor's degree (<i>grado</i>) usually lasts four years and 240 ECTS credits, and some, like medicine or architecture, last longer. Degrees are official only if they appear in the government's registry (RUCT); every degree on this site comes from it.</p>
<p>Admission works on a scale from 5 to 14. Students from the EU and from education systems with an agreement apply with their own school-leaving grade, converted by UNEDasiss. Students from other countries usually have their secondary studies recognised first (<i>homologación</i>). Everyone can raise their grade with extra exams.</p>
<p>Public universities are subsidised: in 2024-25 a credit cost between €11.95 and €19.29 on average depending on the region. If you come from outside the EU you will also need a student visa, which asks you to show at least €600 a month for living costs.</p></section>
{fuentes([F_UAM, F_PRECIOS, F_VISA, F_IPREM])}
</div></main>''' + pie()
    esc('index.html', portada)
    URLS.insert(0, SITIO + EN_BASE)

    # ------------------------------------------------------------------ guías (texto propio, revisado a mano; fuentes oficiales)
    def guia(s, titulo, desc, h1, cuerpo, fts, es_url=None):
        canon = f'{SITIO}{EN_BASE}guides/{s}/'
        hh = cabeza(titulo, desc, canon, es_url) + topbar({'apply-to-a-spanish-university': 'apply', 'student-visa-spain': 'visa', 'cost-of-studying-in-spain': 'costs'}[s], es_url) + f'''
<main><section class="hero"><div class="wrap">{migas(("Study in Spain", EN_BASE), ("Guides", ""), (h1, ""))}<h1>{E(h1)}</h1><p class="lead">{E(desc)}</p></div></section>
<div class="wrap en-guia-txt" style="padding-top:28px"><article class="card guia-auto">{cuerpo}</article>
<section class="cta" style="margin-top:24px"><b>Find your university</b><p>{len(us)} Spanish universities with all their official degrees, cut-off marks and fees.</p><a class="btn btn-luz" href="{EN_BASE}universities/">Browse universities</a></section>
{fuentes(fts)}</div></main>''' + pie()
        esc(f'guides/{s}/index.html', hh); URLS.append(canon)

    guia('apply-to-a-spanish-university', 'How to apply to a Spanish university as an international student',
         'The admission route depends on where you finished school. This guide explains UNEDasiss, homologation, the 14-point grade and the Spanish language requirement.',
         'How to apply to a Spanish university',
         '''<h2>1. Find out which route applies to you</h2>
<p>Spanish universities admit international students for bachelor's degrees through two main routes. Which one you follow depends on the education system where you finished secondary school, not on your nationality.</p>
<h3>Route A: EU countries and systems with an agreement</h3>
<p>This route is for students with a school-leaving qualification from an EU country, the International Baccalaureate, the European Baccalaureate, or a country that has a reciprocity agreement with Spain, as long as that qualification gives access to university in its own country.</p>
<ul><li>You request an <b>accreditation from UNEDasiss</b>, a service of the Spanish open university (UNED). It certifies your studies and gives you an access grade from 5 to 10. You do not sit the Spanish university entrance exam.</li>
<li>To compete for degrees with high demand, you can add up to 4 more points with the <b>specific competence tests (PCE)</b> run by UNEDasiss, or with the optional part of the Spanish entrance exam (PAU). Your admission grade can then reach 14.</li></ul>
<h3>Route B: other education systems</h3>
<p>If you finished school outside the EU, in a system with no agreement, you normally follow these steps:</p>
<ol><li><b>Homologation.</b> Ask the Spanish Ministry of Education, Vocational Training and Sports to recognise your secondary studies as equivalent to the Spanish <i>Bachillerato</i>. This is called <i>homologación</i>.</li>
<li><b>UNEDasiss accreditation.</b> You can request it as soon as you have filed the homologation request; you do not need to wait for the ministry's decision. Your homologated grade gives an access grade.</li>
<li><b>PCE exams (optional but often decisive).</b> At some universities the access grade combines 60% of your homologated grade with the PCE results, and the admission grade adds your two best weighted subjects, up to 14 points.</li></ol>
<p>The exact formula and the role of each test can vary between regions and universities, so check the admission page of the university you choose.</p>
<h2>2. Apply for a place (preinscripción)</h2>
<p>With your accreditation you apply for places through the <i>preinscripción</i> of each region or university, usually in early summer. You list the degrees you want in order of preference. Places are allocated by admission grade, and the lowest grade that gets a place becomes that year's <b>cut-off mark</b> (<i>nota de corte</i>). You can see the cut-off marks of each degree on our university pages.</p>
<h2>3. Check the language requirement</h2>
<p>Most bachelor's degrees at Spanish universities are taught in Spanish, and in Catalonia, the Valencian Community, the Balearic Islands, Galicia and the Basque Country some classes may be in the regional language. Many universities ask students whose education was not in Spanish for a <b>B2 level of Spanish</b>, shown with a certificate such as the DELE or the SIELE, or recorded in the UNEDasiss accreditation.</p>
<h2>4. Plan the visa and the costs</h2>
<p>If you are not an EU citizen, start the <a href="/en/guides/student-visa-spain/">student visa</a> as soon as you have your admission letter. Read our <a href="/en/guides/cost-of-studying-in-spain/">cost guide</a> to plan tuition and living costs.</p>
<h2>Frequently asked questions</h2>
<details><summary>Do I need to take the Spanish entrance exam (PAU)?</summary><p>No. International students apply with the UNEDasiss accreditation. The PAU's optional part, or the PCE exams, only serve to raise your grade.</p></details>
<details><summary>Can I apply before the homologation is approved?</summary><p>Yes, in general you can request the UNEDasiss accreditation with the receipt of your homologation request. If your admission is provisional, you must later bring the final documents within the deadline.</p></details>
<details><summary>Are there degrees taught in English?</summary><p>Some universities offer degrees or groups taught in English, especially in business, engineering and international studies, but they are a minority. Check each university's website.</p></details>''',
         [F_UAM, F_UV, F_UNEDASISS, F_HOMOL], SITIO + BASE + 'espana/')

    guia('student-visa-spain', 'Spain student visa: requirements, money and steps (2026)',
         'Who needs a Spanish student visa, the documents the consulate asks for, how much money you must show and what to do when you arrive.',
         'Spain student visa',
         '''<h2>Who needs it</h2>
<p>Citizens of the European Union, the European Economic Area and Switzerland do not need a visa to study in Spain. Everyone else needs a <b>study visa</b> (<i>visado de estudios</i>) for a stay of more than 90 days, requested at the Spanish consulate that covers the place where you live.</p>
<h2>Documents the consulate asks for</h2>
<ul><li>The national visa application form, completed and signed, and a recent passport photo.</li>
<li>A valid passport covering the whole stay, with two blank pages, issued less than 10 years ago.</li>
<li><b>Proof of admission</b> to a full-time programme at an authorised institution.</li>
<li><b>Proof of financial means:</b> at least 100% of the IPREM for each month of stay, plus 75% for the first family member who comes with you and 50% for each additional one. If you have paid your accommodation for the whole stay in advance, that amount is deducted.</li>
<li><b>Health insurance</b> from an insurer authorised in Spain, covering everything the Spanish public health system covers.</li>
<li>For stays of more than 180 days: a <b>criminal record certificate</b> from the countries where you lived in the last five years, and a <b>medical certificate</b>, both legalised or apostilled and translated into Spanish when needed.</li>
<li>Payment of the visa fee: €80 in general. Citizens of some countries, such as the United States, Canada, the United Kingdom and Australia, pay a different amount by reciprocity.</li></ul>
<h2>How much money you must show</h2>
<p>The IPREM is the Spanish reference index used for this requirement. It stays at <b>€600 a month in 2026</b>, unchanged since 2023, so a student coming alone must show at least €600 for each month of the stay, which is €7,200 for a full year.</p>
<h2>Timing</h2>
<p>Apply in person, with an appointment, well before your course starts. The consulate has one month to decide, which can be longer if it asks for more documents or an interview. Once approved, you have two months to collect the visa.</p>
<h2>When you arrive in Spain</h2>
<p>If your studies last six months or less, the visa covers the whole stay. If they last longer, the visa is valid for 90 days and you must apply for the <b>Foreigner Identity Card (TIE)</b> within one month of entering Spain.</p>
<p class="sub">Requirements can differ slightly between consulates. Always check the website of the Spanish consulate that covers where you live before you apply.</p>''',
         [F_VISA, F_IPREM])

    guia('cost-of-studying-in-spain', 'Cost of studying in Spain: tuition fees and living costs (2026)',
         'What a bachelor\'s degree costs at Spanish public and private universities, and the minimum budget for living costs that the student visa asks for.',
         'Cost of studying in Spain',
         '''<h2>Tuition at public universities</h2>
<p>Public universities are funded by the regional governments, which set the price of each credit every year. According to the Ministry of Science, Innovation and Universities, in 2024-25 the average price of a credit in a first-enrolment bachelor's degree was the lowest in its historical series. The cheapest regions were Galicia (€11.95), Asturias (€12.34), the Canary Islands (€12.50) and Andalusia (€12.62); the most expensive were Navarre (€19.29), the Community of Madrid (€18.55) and Catalonia (€18.15).</p>
<p>A full year has 60 ECTS credits, so a first year at a public university costs roughly <b>€720 to €1,160</b> in tuition, depending on the region. Repeated subjects cost more, and some regions charge higher prices to students from outside the EU who are not resident in Spain. Each university publishes its exact fees.</p>
<h2>Tuition at private universities</h2>
<p>Private universities set their own fees, which are usually several thousand euros a year and vary a lot between degrees. Check the official website of each university.</p>
<h2>Living costs</h2>
<p>The Spanish student visa asks you to show at least <b>€600 a month</b> (100% of the IPREM in 2026) for your living costs. That is the legal minimum, not a comfortable budget: rent varies a lot between cities, and Madrid, Barcelona, the Basque Country and the Balearic Islands are usually the most expensive.</p>
<h2>Scholarships</h2>
<p>Universities and regional governments offer scholarships and fee reductions, some of them open to international students. Ask the international office of the university you choose.</p>''',
         [F_PRECIOS, F_IPREM, F_VISA])

    # ------------------------------------------------------------------ ciudades (24/11/2026): «Study in [city]» con datos abiertos
    CIU = (G.get('CIU') or {}).get('es') or {}; IMG = G.get('IMG') or {}; _n = G['_n']; hero_foto = G['hero_foto']
    por_c = {}
    for u in us:
        if u['ciudad']: por_c.setdefault(u['ciudad'], []).append(u)
    hechas = []; hechas_info = []
    for c, lista in sorted(por_c.items(), key=lambda kv: -len(kv[1])):
        if len(lista) < 2: continue
        x = CIU.get(_n(c)) or {}
        cs = slug(c); canon = f'{SITIO}{EN_BASE}cities/{cs}/'; ce = ciudad_en(c)
        lista = sorted(lista, key=lambda u: -u['n'])
        npub = sum(1 for u in lista if u['tipo'] == 'Pública'); ng = sum(u['n'] for u in lista)
        hf, cred = hero_foto(IMG.get('c', {}).get('ES', {}).get(_n(c)) or IMG.get('c', {}).get('es', {}).get(_n(c)), 'Photo of ' + ce)
        filas = []
        if x.get('pop'): filas.append(('Population', (f"{x['pop'] / 1_000_000:.1f} million" if x['pop'] >= 1_000_000 else 'over ' + fmt(x['pop'] // 1000 * 1000)) + ' inhabitants'))
        if x.get('alt') is not None and x.get('q'): filas.append(('Altitude', f"{fmt(x['alt'])} m above sea level"))
        filas.append(('Universities', f'{len(lista)} ({npub} public, {len(lista) - npub} private)'))
        filas.append(("Bachelor's degrees", sobre(ng)))
        dl = '<dl class="datos">' + ''.join(f'<dt>{E(a)}</dt><dd>{E(b)}</dd>' for a, b in filas) + '</dl>'
        leer = ' · '.join(f'<a href="https://{l}.wikipedia.org/wiki/{urllib.parse.quote(x["wiki_" + l].replace(" ", "_"))}" hreflang="{l}" lang="{l}" target="_blank" rel="noopener">{n}</a>'
                          for l, n in (('en', 'English'), ('es', 'Español'), ('pt', 'Português'), ('fr', 'Français')) if x.get('wiki_' + l))
        mapa = (f'<a class="btn btn-luz" href="https://www.openstreetmap.org/?mlat={x["lat"]}&amp;mlon={x["lon"]}#map=12/{x["lat"]}/{x["lon"]}" target="_blank" rel="noopener">See {E(ce)} on the map</a>' if x.get('lat') else '')
        desc = f'{len(lista)} universities in {ce}, Spain, with {sobre(ng)} official bachelor\'s degrees: compare public and private universities, fees and cut-off marks.'
        es_url = f'{SITIO}{BASE}espana/ciudad/{cs}/'
        hh = cabeza(f'Study in {ce}: {len(lista)} universities and {sobre(ng)} degrees (2026)', desc, canon, es_url) + topbar('', es_url) + f'''
<main><section class="hero{' con-foto' if hf else ''}"{hf}><div class="wrap">{migas(("Study in Spain", EN_BASE), ("Universities", EN_BASE + "universities/"), (ce, ""))}
<h1>Study in <em>{E(ce)}</em></h1><p class="lead">{E(desc)}</p>{cred}</div></section>
<div class="wrap" style="padding-top:28px"><section class="card vivir-en"><h2>Living and studying in {E(ce)}</h2>{('<p>' + E(x['txt_en']) + '</p>') if x.get('txt_en') else ''}{dl}
{('<p class="pasos">' + mapa + '</p>') if mapa else ''}{('<p class="sub">Read more about ' + E(ce) + ': ' + leer + '</p>') if leer else ''}
<p class="sub">Sources: official registry of Spanish universities (RUCT){', Wikidata' if x.get('q') else ''}{', Wikipedia (CC BY-SA)' if x.get('txt_en') else ''}.</p></section>
<h2 style="margin-top:30px">Universities in {E(ce)}</h2><div class="grid-u">{''.join(tarjeta(u) for u in lista)}</div>{CTX.ciudad_en_es(G, c, ce, lista, url_en, ciudad_en)}
<section class="cta" style="margin-top:24px"><b>Moving to Spain to study?</b><p>Read how admission works, the student visa and what it costs to live here.</p><a class="btn btn-luz" href="{EN_BASE}guides/apply-to-a-spanish-university/">How to apply</a> <a class="btn btn-claro" href="{EN_BASE}guides/cost-of-studying-in-spain/">Costs</a></section>
</div></main>''' + pie()
        esc(f'cities/{cs}/index.html', hh); URLS.append(canon); hechas.append((ce, cs, len(lista))); hechas_info.append((ce, cs, lista, x))
    if hechas:
        idx = cabeza('Study in Spain by city: universities in each Spanish city', 'Where to study in Spain: every Spanish city with two or more universities, with their degrees and key facts.', f'{SITIO}{EN_BASE}cities/') + topbar() + f'''
<main><section class="hero"><div class="wrap">{migas(("Study in Spain", EN_BASE), ("Cities", ""))}<h1>Study in Spain <em>by city</em></h1><p class="lead">Every Spanish city with two or more universities, with key facts and the universities you can choose.</p></div></section>
<div class="wrap" style="padding-top:28px"><div class="paises">{''.join(f'<a class="pais" href="{EN_BASE}cities/{cs}/"><span><b>{E(ce)}</b><small>{n} universities</small></span></a>' for ce, cs, n in hechas)}</div>{CTX.ciudades_en_indice(G, hechas_info)}</div></main>''' + pie()
        esc('cities/index.html', idx); URLS.append(f'{SITIO}{EN_BASE}cities/')
    print(f'EN: {len(hechas)} páginas de ciudad')

    # ------------------------------------------------------------------ Estados Unidos en inglés (20/12/2026)
    # Las fichas de EE. UU. salían en Google en los puestos 3 a 7 para búsquedas como «desales university» (más de mil veces al
    # mes cada una) y no recibían ni un clic: quien busca así lo hace en inglés y veía una página en español. Cada universidad
    # con datos del College Scorecard tiene ahora su ficha en inglés, enlazada con hreflang con la española.
    SC = G.get('SC') or {}
    us_us = [u for u in G['por_pais'].get('Estados Unidos', []) if SC.get(u['id'])]
    EST_EN = {'AL': 'Alabama', 'AK': 'Alaska', 'AZ': 'Arizona', 'AR': 'Arkansas', 'CA': 'California', 'CO': 'Colorado', 'CT': 'Connecticut', 'DE': 'Delaware',
              'DC': 'District of Columbia', 'FL': 'Florida', 'GA': 'Georgia', 'HI': 'Hawaii', 'ID': 'Idaho', 'IL': 'Illinois', 'IN': 'Indiana', 'IA': 'Iowa',
              'KS': 'Kansas', 'KY': 'Kentucky', 'LA': 'Louisiana', 'ME': 'Maine', 'MD': 'Maryland', 'MA': 'Massachusetts', 'MI': 'Michigan', 'MN': 'Minnesota',
              'MS': 'Mississippi', 'MO': 'Missouri', 'MT': 'Montana', 'NE': 'Nebraska', 'NV': 'Nevada', 'NH': 'New Hampshire', 'NJ': 'New Jersey', 'NM': 'New Mexico',
              'NY': 'New York', 'NC': 'North Carolina', 'ND': 'North Dakota', 'OH': 'Ohio', 'OK': 'Oklahoma', 'OR': 'Oregon', 'PA': 'Pennsylvania', 'RI': 'Rhode Island',
              'SC': 'South Carolina', 'SD': 'South Dakota', 'TN': 'Tennessee', 'TX': 'Texas', 'UT': 'Utah', 'VT': 'Vermont', 'VA': 'Virginia', 'WA': 'Washington',
              'WV': 'West Virginia', 'WI': 'Wisconsin', 'WY': 'Wyoming', 'PR': 'Puerto Rico', 'GU': 'Guam', 'VI': 'U.S. Virgin Islands', 'AS': 'American Samoa', 'MP': 'Northern Mariana Islands'}
    US_BASE = EN_BASE + 'universities/united-states/'
    pct = lambda x: f'{round(x * 100)}%'
    usd = lambda x: f'${fmt(int(round(x)))}'
    def estado_en(u): return EST_EN.get((G['estado_us'](u) or '').upper(), '')
    def url_es_us(u): return f'{SITIO}{BASE}estados-unidos/{u["slug"]}/'
    def url_en_us(u): return f'{SITIO}{US_BASE}{u["slug"]}/'
    def topbar_us(es_url=None):
        return f'''<header class="topbar"><div class="wrap">
<a class="brand" href="{US_BASE}">AUR<span class="z">Z</span>ANE<small>/ US universities</small></a>
<button class="menu-btn" type="button" aria-expanded="false" aria-controls="topnav">☰ Menu</button>
<nav class="topnav" id="topnav" aria-label="US universities">
<a href="{US_BASE}">US universities</a><a href="{EN_BASE}">Study in Spain</a>
<a class="cuenta" href="{E(es_url or SITIO + BASE + 'estados-unidos/')}" hreflang="es" lang="es">Español</a>
</nav></div></header>
'''
    F_SC = ('https://collegescorecard.ed.gov/', 'College Scorecard, U.S. Department of Education')
    hechas_us = []
    # páginas por estado y por ciudad (21/12/2026): desde EE. UU. se busca «community colleges chicago», «tech schools in texas»,
    # «technical schools chattanooga»... y solo había fichas sueltas
    def url_estado(est): return f'{US_BASE}in/{slug(est)}/'
    def url_ciudad(est, c): return f'{US_BASE}in/{slug(est)}/{slug(c)}/'
    _ciu_n = collections.Counter((estado_en(u), u['ciudad']) for u in us_us if u['ciudad'] and estado_en(u))
    CIU_PAG = {k for k, v in _ciu_n.items() if v >= 3}
    FUERA_US = G.get('US_EN_FUERA') or set(); CANON_US = G.get('US_EN_CANON') or {}
    _por_ciu = collections.defaultdict(list)
    for u in us_us: _por_ciu[(estado_en(u), u['ciudad'])].append(u)
    _todos_us = [(u, SC[u['id']], estado_en(u)) for u in us_us if u['slug'] not in CANON_US]
    _por_est = collections.defaultdict(list)   # 23/12/2026: para comparar cada ficha con las demás de su estado (contexto.py)
    for u in us_us:
        if estado_en(u) and u['slug'] not in CANON_US: _por_est[estado_en(u)].append((u, SC[u['id']]))
    for u in us_us:
        d = SC[u['id']]; canon = url_en_us(u); est = estado_en(u)
        lugar = ', '.join(x for x in [u['ciudad'], est] if x) or 'United States'
        tipo = {1: 'public', 2: 'private nonprofit', 3: 'private for-profit'}.get(d.get('control'), '')
        neto = d.get('precio_neto_pub') if d.get('control') == 1 else d.get('precio_neto_priv')
        filas = filas_us(d)
        dl = ''.join(f'<div><dt>{E(a)}</dt><dd><b>{E(b)}</b>{f"<small>{E(c)}</small>" if c else ""}</dd></div>' for a, b, c in filas)
        rasgos = [x for x in (f'Located in {LOCALE[d["localidad"]]}' if d.get('localidad') in LOCALE else '', 'Online only: all teaching is online' if d.get('solo_online') == 1 else '',
                              'Historically Black college or university (HBCU)' if d.get('hbcu') == 1 else '', 'Tribal college' if d.get('tribal') == 1 else '',
                              f'Awards mostly {PRED[d["grado_pred"]]}' if d.get('grado_pred') in PRED else '') if x]
        bloque_sc = (f'<section class="card" id="admissions"><h2>Admissions, costs and outcomes</h2>' + (f'<p class="sub">A {E(tipo)} institution.</p>' if tipo else '') +
                     f'<dl class="datos sc-datos">{dl}</dl>' + (('<ul class="eter-etq">' + ''.join(f'<li>{E(x)}</li>' for x in rasgos) + '</ul>') if rasgos else '') +
                     f'<p class="fuente" style="margin:10px 0 0">Source: <a href="https://collegescorecard.ed.gov/school/?{int(d["unitid"])}" target="_blank" rel="noopener">College Scorecard</a>, U.S. Department of Education (official data, updated monthly).</p></section>')
        # programas (los nombres ya están en inglés en la fuente oficial), agrupados y plegados para no hacer la página eterna;
        # 23/12/2026: con los títulos que da cada uno al año y lo que se gana después, y los certificados aparte
        det = detalle_us(G, d)
        info_p = {}
        for t_, lv, aw, gan in det:
            k = (t_, lv); info_p[k] = (aw, gan)
        NV_COD = {'Técnico superior (Associate)': 2, 'Grado (Bachelor)': 3, 'Máster (Master)': 5, 'Doctorado (PhD)': 6, 'Doctorado profesional (MD, JD…)': 7}
        def extra_p(t_, lv):
            aw, gan = info_p.get((t_, lv), (None, None))
            x = [f'{_f(aw)} awarded in a year' if aw else '', f'median earnings {_usd(gan[1])} a year, {gan[0]} year{"s" if gan[0] != 1 else ""} after finishing' if gan else '']
            return ' · '.join(y for y in x if y)
        grupos = collections.OrderedDict()
        for c in sorted(u['carreras'], key=lambda c: c['n'].lower()):
            g0 = c.get('grupo') or ''
            g_en = ("Bachelor's degrees" if 'Bachelor' in g0 or g0.startswith('Grado') else "Master's degrees" if 'Master' in g0 or 'Máster' in g0 else
                    'Professional doctorates' if 'profesional' in g0 else 'Doctoral degrees' if 'PhD' in g0 or 'Doctorado' in g0 else
                    "Associate degrees" if 'Associate' in g0 or 'Asociado' in g0 else 'Certificates' if 'ertific' in g0 else (g0 or 'Programs'))
            grupos.setdefault(g_en, []).append((c['n'], extra_p(c['n'], NV_COD.get(g0)) or c.get('campo') or ''))
        for lv, nom_g in CERT.items():
            cs = sorted({t_ for t_, l_, _, _ in det if l_ == lv})
            if cs: grupos.setdefault(nom_g, []).extend((t_, extra_p(t_, lv)) for t_ in cs)
        n = sum(len(v) for v in grupos.values())
        bloque_c = ''
        if n:
            gr_top = max(((t_, aw) for t_, lv, aw, _ in det if aw), key=lambda z: z[1], default=None)
            bloque_c = (f'<section class="card" id="programs"><h2>{fmt(n)} program{"s" if n != 1 else ""}</h2>'
                        + (f'<p class="sub">Its program with the most graduates in the latest year is {E(gr_top[0])}, with {_f(gr_top[1])} awards.</p>' if gr_top and gr_top[1] >= 5 else '') + ''.join(
                f'<details class="grupo-des"{" open" if i == 0 else ""}><summary>{E(g)} <small>{len(cs)}</small></summary><ul class="carreras">' +
                ''.join(f'<li><span>{E(t_)}</span>{"<small>" + E(x_) + "</small>" if x_ else ""}</li>' for t_, x_ in cs) + '</ul></details>'
                for i, (g, cs) in enumerate(grupos.items())) + '<p class="fuente" style="margin:10px 0 0">Programs, awards and earnings: College Scorecard, field of study data.</p></section>')
        sobre_h = CI.sobre_en(G, u, f'estados-unidos/{u["slug"]}', ya_est=bool(d.get('estudiantes_grado')))
        intl = (f'<section class="card" id="international"><h2>Applying from outside the United States</h2>'
                f'<p>International students apply to {E(u["nombre"])} through its undergraduate admissions office, usually with the Common App or the university\'s own application. '
                'Most universities ask for your secondary school transcripts, an English test (TOEFL, IELTS or Duolingo) if English is not your first language, and proof that you can pay for your studies, which you need for the F-1 student visa.</p>'
                '<p>Federal aid such as the Pell Grant and federal loans is only for U.S. citizens and permanent residents. Ask the university about <b>international student scholarships</b> and its full <b>cost of attendance</b>.</p></section>')
        intro = f'{u["nombre"]} is a {tipo + " " if tipo else ""}institution in {lugar}.'
        if d.get('admision') is not None: intro += f' It admits {round(d["admision"] * 100)}% of applicants'
        intro += (f' and its published out-of-state tuition is {usd(d["matricula_fuera"])} a year.' if d.get('matricula_fuera') is not None else '.') if d.get('admision') is not None else (f' Its published out-of-state tuition is {usd(d["matricula_fuera"])} a year.' if d.get('matricula_fuera') is not None else '')
        if d.get('estudiantes_grado'): intro += f' It has {_f(int(d["estudiantes_grado"]))} undergraduate student{"s" if d["estudiantes_grado"] != 1 else ""}.'
        dato = [('Country', 'United States')]
        if u['ciudad']: dato.append(('City', f'<a href="{url_ciudad(est, u["ciudad"])}">{E(u["ciudad"])}</a>' if (est, u['ciudad']) in CIU_PAG else E(u['ciudad'])))
        if est: dato.append(('State', f'<a href="{url_estado(est)}">{E(est)}</a>'))
        if tipo: dato.append(('Type', tipo.capitalize()))
        if u['web']:
            dom = re.sub(r'^https?://(www\.)?', '', u['web']).rstrip('/')
            dato.append(('Website', f'<a href="{E(u["web"])}" target="_blank" rel="noopener nofollow">{E(dom)}</a>'))
        datos_h = '<dl class="datos">' + ''.join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in dato) + '</dl>'
        # 23/12/2026: otras de la misma ciudad, con sus cifras para comparar (como «Otras en...» de la ficha española)
        vec = sorted((v for v in _por_ciu.get((est, u['ciudad']), []) if v is not u and v['slug'] not in CANON_US), key=lambda v: -(SC[v['id']].get('estudiantes_grado') or 0))[:6] if u['ciudad'] else []
        def _vtxt(v):
            dv = SC[v['id']]; nv = dv.get('precio_neto_pub') if dv.get('control') == 1 else dv.get('precio_neto_priv')
            return ' · '.join(x for x in ({1: 'Public', 2: 'Private nonprofit', 3: 'Private for-profit'}.get(dv.get('control'), ''), f'{_pct(dv["admision"])} accepted' if dv.get('admision') is not None else '',
                                          f'{usd(nv)} net price' if nv is not None else '') if x)
        cerca = (f'<section class="card"><h2>Other colleges in {E(u["ciudad"])}</h2><ul class="cercanas">' + ''.join(
            f'<li><a href="{US_BASE}{v["slug"]}/">{E(v["nombre"])}</a><small>{E(_vtxt(v))}</small></li>' for v in vec) + '</ul></section>') if vec else ''
        cta = (f'<section class="cta"><b>¿Prefieres español?</b><p>Esta ficha también está en español.</p>'
               f'<a class="btn btn-luz" href="{url_es_us(u)}" hreflang="es" lang="es">Ver en español</a></section>')
        meta = [f'<li>📍 {E(lugar)}</li>'] + ([f'<li>🏛️ {E(tipo.capitalize())}</li>'] if tipo else []) + ([f'<li>✅ {pct(d["admision"])} acceptance rate</li>'] if d.get('admision') is not None else [])
        tit = next((t for t in ((f'{u["nombre"]}: {pct(d["admision"])} acceptance rate, tuition and costs' if d.get('admision') is not None else ''),
                                (f'{u["nombre"]}: {pct(d["admision"])} acceptance, tuition, costs' if d.get('admision') is not None else ''),
                                (f'{u["nombre"]}: {pct(d["admision"])} acceptance rate and costs' if d.get('admision') is not None else ''),
                                f'{u["nombre"]}: acceptance rate, tuition and costs', f'{u["nombre"]}: admissions and tuition', f'{u["nombre"]}: admissions and costs') if t and len(t) <= 65), u['nombre'])
        partes = [x for x in (f'{pct(d["admision"])} acceptance rate' if d.get('admision') is not None else '', f'{usd(d["matricula_fuera"])} tuition' if d.get('matricula_fuera') is not None else '',
                              f'{usd(neto)} average net price' if neto is not None else '', f'{pct(d["graduacion_6"])} graduation rate' if d.get('graduacion_6') is not None else '') if x]
        desc = f'{u["nombre"]} ({lugar}): ' + ', '.join(partes) + '.'
        for extra in (' Official data and how to apply from abroad.', ' Official data.'):
            if len(desc + extra) <= 160: desc += extra; break
        jl = {'@context': 'https://schema.org', '@type': 'CollegeOrUniversity', 'name': u['nombre'], 'url': u['web'] or canon,
              'address': {k: v for k, v in {'@type': 'PostalAddress', 'addressLocality': u['ciudad'] or None, 'addressRegion': est or None, 'addressCountry': 'US'}.items() if v}}
        fa = u.get('foto_archivo') or u.get('foto_ciudad')
        hf = f' style="--foto:url(\'{commons(fa, 960)}\')"' if fa else ''
        cred = (f'<a class="credito-foto" href="https://commons.wikimedia.org/wiki/File:{E(fa.replace(" ", "_"))}" target="_blank" rel="noopener">📷 Photo: Wikimedia Commons</a>') if fa else ''
        fuera_g = u['slug'] in FUERA_US
        canon_h = url_en_us({'slug': CANON_US[u['slug']]}) if u['slug'] in CANON_US else canon
        h = (cabeza(tit, desc, canon_h, None if fuera_g else url_es_us(u), og=commons(fa, 1280) if fa else None, jsonld=jl, precarga=commons(fa, 960) if fa else None,
                    robots='noindex,follow' if fuera_g and u['slug'] not in CANON_US else None).replace('og:locale" content="en_GB"', 'og:locale" content="en_US"')
             + topbar_us(url_es_us(u)) + f'''
<main><section class="hero ficha-h{' con-foto' if hf else ''}"{hf}><div class="wrap">{migas(("US universities", US_BASE), *([(est, url_estado(est))] if est else []), *([(u["ciudad"], url_ciudad(est, u["ciudad"]))] if (est, u["ciudad"]) in CIU_PAG else []), (u["nombre"], ""))}
<div class="fila" style="margin-top:16px"><span class="mono" aria-hidden="true">{E(iniciales(u["nombre"])[:5])}</span><div><h1 style="margin:0">{E(u["nombre"])}</h1></div></div>
<ul class="meta">{''.join(meta)}</ul><p class="lead" style="margin-top:14px">{E(intro)}</p>
<div class="acc">{f'<a class="btn btn-luz" href="{E(u["web"])}" target="_blank" rel="noopener nofollow">Official website ↗</a>' if u["web"] else ''}<a class="btn btn-claro" href="#admissions">Admissions and costs</a>{'<a class="btn btn-claro" href="#programs">Programs</a>' if n else ''}<a class="btn btn-claro" href="{url_es_us(u)}" hreflang="es" lang="es">Español</a></div>
{cred}</div></section>
<div class="wrap"><div class="ficha"><div>{bloque_sc}{sobre_h}{CTX.us_comparar(u, d, est, _por_est.get(est, []), url_en_us)}{bloque_c}{CTX.us_programas(G, u, d, est, _todos_us, detalle_us, url_en_us)}{intl}</div>
<aside><section class="card"><h2>Key facts</h2>{datos_h}</section>{cta}{cerca}</aside></div>
{fuentes([F_SC] + ([(f"https://en.wikipedia.org/wiki/{urllib.parse.quote(((G['UINFO'].get('estados-unidos/' + u['slug']) or {}).get('wiki_en') or '').replace(' ', '_'))}", "Wikipedia (CC BY-SA 4.0)")] if 'about-wiki' in sobre_h and (G['UINFO'].get('estados-unidos/' + u['slug']) or {}).get('wiki_en') else []))}
</div></main>''' + pie())
        esc(f'universities/united-states/{u["slug"]}/index.html', h)
        if not fuera_g: URLS.append(canon)
        hechas_us.append((est, u, d))
    TECNICO = re.compile(r'community college|technical|technology|trade|career|vocational|institute of|beauty|cosmetology|nursing', re.I)
    def tipo_us(d): return {1: 'Public', 2: 'Private nonprofit', 3: 'Private for-profit'}.get(d.get('control'), '')
    def tarjeta_us(u, d, usadas):
        f = u.get('foto') if u.get('foto') and u.get('foto') not in usadas else None
        if f: usadas.add(f)
        foto = (f'<div class="uc-foto"><img src="{E(f)}" alt="" loading="lazy" onerror="this.parentNode.classList.add(\'sin\');this.remove()"><span>{E(iniciales(u["nombre"]))}</span></div>'
                if f else f'<div class="uc-foto sin"><span>{E(iniciales(u["nombre"]))}</span></div>')
        neto = d.get('precio_neto_pub') if d.get('control') == 1 else d.get('precio_neto_priv')
        datos = [x for x in ((f'<span><b>{pct(d["admision"])}</b> accepted</span>' if d.get('admision') is not None else ''),
                             (f'<span><b>{usd(neto)}</b> net price</span>' if neto is not None else ''),
                             (f'<span><b>{pct(d["graduacion_6"])}</b> graduate</span>' if d.get('graduacion_6') is not None else '')) if x]
        return (f'<article class="uc">{foto}<div class="top"><span class="mono" aria-hidden="true">{E(iniciales(u["nombre"]))}</span><div style="min-width:0;flex:1">'
                f'<h3><a href="{US_BASE}{u["slug"]}/">{E(u["nombre"])}</a></h3><p class="lugar">📍 {E(u["ciudad"] or "")}</p></div></div>'
                f'<div class="etqs"><span class="etq {"pub" if d.get("control") == 1 else "priv"}">{E(tipo_us(d))}</span>' +
                ('<span class="etq">Technical / career</span>' if TECNICO.search(u['nombre']) else '') + f'</div><div class="pie">{" ".join(datos) or "<span>Official data</span>"}</div></article>')
    def resumen_us(lista, donde):
        """Frase con los datos del grupo: cuántas, públicas, la más barata, la media de admisión y de graduación."""
        n = len(lista); pub = sum(1 for _, d in lista if d.get('control') == 1); tec = sum(1 for u, _ in lista if TECNICO.search(u['nombre']))
        netos = [((d.get('precio_neto_pub') if d.get('control') == 1 else d.get('precio_neto_priv')), u) for u, d in lista]
        netos = [(v, u) for v, u in netos if v is not None]
        adm = [d['admision'] for _, d in lista if d.get('admision') is not None]; gr = [d['graduacion_6'] for _, d in lista if d.get('graduacion_6') is not None]
        t = [f'{donde} has {fmt(n)} colleges and universities with official federal data: {fmt(pub)} public and {fmt(n - pub)} private.']
        if tec: t.append(f'{fmt(tec)} of them are community, technical or career colleges.')
        if netos:
            v, u = min(netos, key=lambda z: z[0]); t.append(f'The lowest average net price is at {u["nombre"]} ({usd(v)} a year after grants).')
        if len(adm) >= 3: t.append(f'On average they admit {round(sum(adm) / len(adm) * 100)}% of applicants.')
        if len(gr) >= 3: t.append(f'The average graduation rate is {round(sum(gr) / len(gr) * 100)}%.')
        return ' '.join(t)
    def tabla_us(lista):
        filas = ''.join(f'<tr><td><a href="{US_BASE}{u["slug"]}/">{E(u["nombre"])}</a></td><td>{E(tipo_us(d))}</td><td>{pct(d["admision"]) if d.get("admision") is not None else "–"}</td>'
                        f'<td>{usd(d["matricula_fuera"]) if d.get("matricula_fuera") is not None else "–"}</td>'
                        f'<td>{(lambda v: usd(v) if v is not None else "–")(d.get("precio_neto_pub") if d.get("control") == 1 else d.get("precio_neto_priv"))}</td>'
                        f'<td>{pct(d["graduacion_6"]) if d.get("graduacion_6") is not None else "–"}</td></tr>' for u, d in sorted(lista, key=lambda z: z[0]['nombre']))
        return ('<details class="grupo-des"><summary>Compare all in a table</summary><div style="overflow-x:auto"><table class="inv-anos"><thead><tr><th>College</th><th>Type</th><th>Acceptance</th>'
                f'<th>Tuition (out-of-state)</th><th>Net price</th><th>Graduation</th></tr></thead><tbody>{filas}</tbody></table></div></details>')
    def pagina_lugar(ruta, canon, tit, desc, h1, lead, lista, migas_, extra='', foto=None):
        usadas = set(); lista = sorted(lista, key=lambda z: (-(z[1].get('estudiantes_grado') or 0)))
        tec = [z for z in lista if TECNICO.search(z[0]['nombre'])]; resto = [z for z in lista if not TECNICO.search(z[0]['nombre'])]
        bloques = ''
        def grupo_us(titulo, l):
            # las 12 más grandes a la vista; el resto en un desplegable para no hacer la página eterna
            vista = ''.join(tarjeta_us(u, d, usadas) for u, d in l[:12])
            mas = (f'<details class="grupo-des"><summary>See {len(l) - 12} more</summary><div class="grid-u">{"".join(tarjeta_us(u, d, usadas) for u, d in l[12:])}</div></details>' if len(l) > 12 else '')
            return f'<section class="bloque-us"><h2>{titulo}</h2><div class="grid-u">{vista}</div>{mas}</section>'
        if resto: bloques += grupo_us('Universities and colleges', resto)
        if tec: bloques += grupo_us('Community, technical and career colleges', tec)
        bloques += CTX.us_lugar(lista, h1.replace('Colleges and universities in ', ''), True, G, detalle_us)   # 23/12/2026: cada institución con sus cifras (contexto.py)
        bloques += CTX.us_programas_lugar(G, lista, h1.replace('Colleges and universities in ', ''), detalle_us)
        hf = f' style="--foto:url(\'{commons(foto, 1280)}\')"' if foto else ''
        h = (cabeza(tit, desc, canon, og=commons(foto, 1280) if foto else None).replace('og:locale" content="en_GB"', 'og:locale" content="en_US"') + topbar_us() + f'''
<main><section class="hero{' ficha-h con-foto' if hf else ''}"{hf}><div class="wrap">{migas(*migas_)}<h1>{E(h1)}</h1><p class="lead">{E(lead)}</p></div></section>
<div class="wrap" style="padding-top:28px">{bloques}{extra}{tabla_us(lista)}{fuentes([F_SC])}</div></main>''' + pie())
        esc(ruta, h); URLS.append(canon)
    n_est = n_ciu = 0
    if hechas_us:
        _pe = collections.defaultdict(list)
        for est, u, d in hechas_us:
            if est: _pe[est].append((u, d))
        for est, l in _pe.items():
            cius = collections.Counter(u['ciudad'] for u, _ in l if (est, u['ciudad']) in CIU_PAG)
            for c in cius:
                lc = [(u, d) for u, d in l if u['ciudad'] == c]
                foto = next((u.get('foto_ciudad') for u, _ in lc if u.get('foto_ciudad')), None)
                pagina_lugar(f'universities/united-states/in/{slug(est)}/{slug(c)}/index.html', SITIO + url_ciudad(est, c),
                             f'Colleges in {c}, {est}: community colleges, tuition and acceptance'[:68], f'{len(lc)} colleges and universities in {c}, {est}, including community and technical colleges, with acceptance rate, tuition, net price and graduation rate from official data.'[:160],
                             f'Colleges and universities in {c}, {est}', resumen_us(lc, c), lc,
                             (("US universities", US_BASE), (est, url_estado(est)), (c, "")), foto=foto); n_ciu += 1
            enl = (f'<section class="bloque-us"><h2>Cities in {E(est)}</h2><div class="etqs">' + ''.join(f'<a class="etq" href="{url_ciudad(est, c)}">{E(c)} ({n})</a>' for c, n in cius.most_common()) + '</div></section>') if cius else ''
            foto = next((u.get('foto_ciudad') for u, _ in l if u.get('foto_ciudad')), None)
            pagina_lugar(f'universities/united-states/in/{slug(est)}/index.html', SITIO + url_estado(est),
                         f'Colleges in {est}: universities, community colleges and tuition'[:68], f'{len(l)} colleges and universities in {est}, from community and technical colleges to research universities, with acceptance rate, tuition and graduation rate from official data.'[:160],
                         f'Colleges and universities in {est}', resumen_us(l, est), l, (("US universities", US_BASE), (est, "")), extra=enl, foto=foto); n_est += 1
    print(f'EN: {n_est} páginas de estado y {n_ciu} de ciudad de EE. UU.')
    if hechas_us:
        por_est = collections.defaultdict(list)
        for est, u, d in hechas_us: por_est[est or 'Other'].append((u, d))
        secs = ''.join(f'<details class="grupo-des" id="{slug(e_)}"><summary>{E(e_)} <small>{len(l)}</small></summary>' + (f'<p><a class="btn btn-claro" href="{url_estado(e_)}">All colleges in {E(e_)}</a></p>' if e_ != 'Other' else '') + '<ul class="cercanas">' + ''.join(
            f'<li><a href="{US_BASE}{u["slug"]}/">{E(u["nombre"])}</a><small>{E(u["ciudad"] or "")}{" · " + pct(d["admision"]) + " acceptance rate" if d.get("admision") is not None else ""}</small></li>'
            for u, d in sorted(l, key=lambda x: x[0]['nombre'])) + '</ul></details>' for e_, l in sorted(por_est.items()))
        idx = cabeza(f'US universities: acceptance rates and tuition for {fmt(len(hechas_us) // 100 * 100)}+ colleges', f'Acceptance rate, tuition, net price and graduation rate of {fmt(len(hechas_us) // 100 * 100)}+ US colleges and universities, from official College Scorecard data, by state.',
                     SITIO + US_BASE, SITIO + BASE + 'estados-unidos/').replace('og:locale" content="en_GB"', 'og:locale" content="en_US"') + topbar_us() + f'''
<main><section class="hero"><div class="wrap">{migas(("US universities", ""))}<h1>US colleges and universities</h1><p class="lead">Acceptance rate, tuition, net price and graduation rate of {fmt(len(hechas_us) // 100 * 100)}+ institutions, from the U.S. Department of Education. Open a state to see its universities.</p></div></section>
<div class="wrap" style="padding-top:28px">{secs}{fuentes([F_SC])}</div></main>''' + pie()
        esc('universities/united-states/index.html', idx); URLS.append(SITIO + US_BASE)
    print(f'EN: {len(hechas_us)} fichas de Estados Unidos en inglés')

    # sitemap propio (también lo recoge el mapa diario del dominio)
    x = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(
        f'<url><loc>{E(u)}</loc><lastmod>{HOY.isoformat()}</lastmod></url>\n' for u in URLS) + '</urlset>\n'
    open(os.path.join(RAIZ, '..', 'sitemap-en.xml'), 'w', encoding='utf-8').write(x)
    json.dump(sorted(pendientes), open(os.path.join(DATOS, 'grados_en_pendientes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(f'EN: {len(us)} universidades, {len(URLS)} páginas en inglés; {len(pendientes)} nombres de grado sin traducir todavía')
