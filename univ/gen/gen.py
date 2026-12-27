# -*- coding: utf-8 -*-
"""Generador del portal de universidades de AURZANE NEXUS.

Entrada (carpeta de datos):
  sb_universidades.json.gz, sb_carreras.json.gz  -> exportación de Supabase
  ruct.json                                      -> España completa desde el RUCT (opcional)
  principales.json                               -> universidades principales de países nuevos (opcional)
Salida: carpeta lista para subir a nexus.aurzane.com/universidades/

Uso: python3 gen.py DATOS SALIDA
"""
import json, gzip, re, os, sys, html, unicodedata, collections, shutil, datetime, urllib.parse

DATOS, SALIDA = sys.argv[1], sys.argv[2]
AQUI = os.path.dirname(os.path.abspath(__file__))


def _fuentes_propias():
    # las letras de AURZANE servidas desde aurzane.com/fuentes/ (24/11/2026). Antes las páginas salían con Google Fonts y el
    # parche diario las reescribía todas tras cada publicación, guardando 14.000 copias en la papelera cada vez.
    src = open(os.path.join(AQUI, '..', '..', 'ai', 'parches', 'fuentes.py'), encoding='utf-8').read()
    ns = {}; exec(src[src.index("U = 'https"):src.index('ENLACE = ')], ns); return ns['NUEVO']


FUENTES = _fuentes_propias()
HOY = datetime.date.today()
import hashlib
V = hashlib.md5(open(os.path.join(AQUI, 'univ.css'), 'rb').read() + open(os.path.join(AQUI, 'univ.js'), 'rb').read()).hexdigest()[:10]
SITIO = 'https://nexus.aurzane.com'
BASE = '/universidades/'
ADS = 'ca-pub-8763758728010451'
# Anuncios por tandas (29/11/2026, auditoría AdSense): las fichas, ciudades y listados de NEXUS salen SIN anuncios hasta que
# estén ampliadas. Se reactivan en univ/data/anuncios.json: "todas": true, o por prefijos/URLs concretas en "con".
try: ANUNCIOS = json.load(open(os.path.join(os.path.dirname(AQUI), 'data', 'anuncios.json'), encoding='utf-8'))
except Exception: ANUNCIOS = {'todas': False, 'con': []}


def con_anuncios(canon):
    return bool(ANUNCIOS.get('todas')) or any(canon.startswith(x) for x in ANUNCIOS.get('con') or [])


def script_ads(canon):
    return (f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADS}" crossorigin="anonymous"></script>'
            if con_anuncios(canon) else '<meta name="az-sin-anuncios" content="por ampliar">')

# ---------------------------------------------------------------- países
PAISES = {  # nombre: (iso, continente)
 'España': ('es', 'Europa'), 'Ecuador': ('ec', 'América Latina y el Caribe'), 'México': ('mx', 'América Latina y el Caribe'),
 'Colombia': ('co', 'América Latina y el Caribe'), 'Argentina': ('ar', 'América Latina y el Caribe'), 'Chile': ('cl', 'América Latina y el Caribe'),
 'Perú': ('pe', 'América Latina y el Caribe'), 'Bolivia': ('bo', 'América Latina y el Caribe'), 'Venezuela': ('ve', 'América Latina y el Caribe'),
 'Uruguay': ('uy', 'América Latina y el Caribe'), 'Paraguay': ('py', 'América Latina y el Caribe'), 'Brasil': ('br', 'América Latina y el Caribe'),
 'Costa Rica': ('cr', 'América Latina y el Caribe'), 'Panamá': ('pa', 'América Latina y el Caribe'), 'Guatemala': ('gt', 'América Latina y el Caribe'),
 'Honduras': ('hn', 'América Latina y el Caribe'), 'El Salvador': ('sv', 'América Latina y el Caribe'), 'Nicaragua': ('ni', 'América Latina y el Caribe'),
 'Cuba': ('cu', 'América Latina y el Caribe'), 'República Dominicana': ('do', 'América Latina y el Caribe'), 'Puerto Rico': ('pr', 'América Latina y el Caribe'),
 'Estados Unidos': ('us', 'América del Norte'), 'Canadá': ('ca', 'América del Norte'),
 'Reino Unido': ('gb', 'Europa'), 'Francia': ('fr', 'Europa'), 'Alemania': ('de', 'Europa'), 'Italia': ('it', 'Europa'), 'Portugal': ('pt', 'Europa'),
 'Países Bajos': ('nl', 'Europa'), 'Suiza': ('ch', 'Europa'), 'Bélgica': ('be', 'Europa'), 'Irlanda': ('ie', 'Europa'), 'Austria': ('at', 'Europa'),
 'Suecia': ('se', 'Europa'), 'Dinamarca': ('dk', 'Europa'), 'Noruega': ('no', 'Europa'), 'Finlandia': ('fi', 'Europa'), 'Polonia': ('pl', 'Europa'),
 'Grecia': ('gr', 'Europa'), 'Chequia': ('cz', 'Europa'), 'Rusia': ('ru', 'Europa'),
 'China': ('cn', 'Asia'), 'Japón': ('jp', 'Asia'), 'Corea del Sur': ('kr', 'Asia'), 'India': ('in', 'Asia'), 'Singapur': ('sg', 'Asia'),
 'Filipinas': ('ph', 'Asia'), 'Israel': ('il', 'África y Oriente Medio'), 'Turquía': ('tr', 'Asia'), 'Emiratos Árabes Unidos': ('ae', 'África y Oriente Medio'),
 'Egipto': ('eg', 'África y Oriente Medio'), 'Marruecos': ('ma', 'África y Oriente Medio'), 'Sudáfrica': ('za', 'África y Oriente Medio'),
 'Australia': ('au', 'Oceanía'), 'Nueva Zelanda': ('nz', 'Oceanía'),
 # 02/12/2026: países nuevos desde OpenAlex (univ/mundo.py)
 'Taiwán': ('tw', 'Asia'), 'Hong Kong': ('hk', 'Asia'), 'Malasia': ('my', 'Asia'), 'Tailandia': ('th', 'Asia'), 'Indonesia': ('id', 'Asia'), 'Vietnam': ('vn', 'Asia'),
 'Pakistán': ('pk', 'Asia'), 'Bangladés': ('bd', 'Asia'), 'Kazajistán': ('kz', 'Asia'), 'Irán': ('ir', 'Asia'),
 'Arabia Saudí': ('sa', 'África y Oriente Medio'), 'Catar': ('qa', 'África y Oriente Medio'), 'Jordania': ('jo', 'África y Oriente Medio'), 'Líbano': ('lb', 'África y Oriente Medio'),
 'Hungría': ('hu', 'Europa'), 'Rumanía': ('ro', 'Europa'), 'Ucrania': ('ua', 'Europa'), 'Croacia': ('hr', 'Europa'), 'Eslovenia': ('si', 'Europa'), 'Eslovaquia': ('sk', 'Europa'),
 'Luxemburgo': ('lu', 'Europa'), 'Islandia': ('is', 'Europa'), 'Estonia': ('ee', 'Europa'), 'Lituania': ('lt', 'Europa'), 'Letonia': ('lv', 'Europa'), 'Bulgaria': ('bg', 'Europa'), 'Serbia': ('rs', 'Europa'),
 'Nigeria': ('ng', 'África y Oriente Medio'), 'Kenia': ('ke', 'África y Oriente Medio'), 'Ghana': ('gh', 'África y Oriente Medio'), 'Etiopía': ('et', 'África y Oriente Medio'),
 'Túnez': ('tn', 'África y Oriente Medio'), 'Argelia': ('dz', 'África y Oriente Medio'),
 'Jamaica': ('jm', 'América Latina y el Caribe'), 'Trinidad y Tobago': ('tt', 'América Latina y el Caribe'),
}
# 07/12/2026: el resto de países del mundo (univ/mundo.py los saca de OpenAlex con su nombre en español y continente)
try:
    for _n, (_iso, _cn) in json.load(open(os.path.join(os.path.dirname(AQUI), 'data', 'paises_extra.json'), encoding='utf-8')).items():
        if _n not in PAISES and _iso not in {v[0] for v in PAISES.values()}: PAISES[_n] = (_iso, _cn)
except Exception: pass
CONTINENTES = ['América Latina y el Caribe', 'Europa', 'América del Norte', 'Asia', 'África y Oriente Medio', 'Oceanía']
EN_LINEA_ES = {'028', '054', '074', '076', '077', '080', '094', '108'}  # UNED, UOC, UDIMA, VIU, UNIR, Isabel I, UNIE, UNINDE


def slug(s):
    s = unicodedata.normalize('NFD', str(s).lower())
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn').replace('ñ', 'n')
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')[:90] or 'x'


def e(s):
    # \x92: apóstrofo de Windows mal leído en algunos nombres oficiales (24/11/2026)
    return html.escape(str(s if s is not None else '').replace('\x92', '’'), quote=True)


def fmt(n):
    return f'{n:,}'.replace(',', '.')


def _abajo(n):   # redondeo hacia abajo para cifras grandes del catálogo (24/11/2026): 9.364 → 9.000, 164 → 160
    return n if n < 100 else (n // 10 * 10 if n < 1000 else n // 1000 * 1000)


def aprox(n):   # para cifras destacadas: «9.000+»
    return fmt(n) if _abajo(n) == n else fmt(_abajo(n)) + '+'


def mas(n):   # para frases: «más de 9.000»
    return fmt(n) if _abajo(n) == n else 'más de ' + fmt(_abajo(n))


# acentos (Ecuador, Chile, Colombia): univ/gen/acentos.py
from acentos import ACENTOS, acentuar  # noqa: E402


def titulo(t):
    t = re.sub(r'\s+', ' ', str(t or '')).strip()
    if t.isupper() and len(t) > 4:
        menores = {'de', 'del', 'la', 'las', 'los', 'y', 'en', 'e', 'o', 'a', 'el', 'para', 'con'}
        t = ' '.join(w.lower() if w.lower() in menores and i else w.capitalize() for i, w in enumerate(t.lower().split()))
    return t


TIPO_GRUPO = {'pública': 'Pública', 'privada': 'Privada', 'privada cofinanciada': 'Privada', 'privada con fines de lucro': 'Privada'}
TIPO_TXT = {'pública': 'Pública', 'privada': 'Privada', 'privada cofinanciada': 'Privada cofinanciada', 'privada con fines de lucro': 'Privada con fines de lucro'}
NIVEL_TXT = {'Universitario (grado)': 'Grado', 'Técnico/Tecnológico superior': 'Técnico y tecnológico superior'}

# ---------------------------------------------------------------- carga
def cargar_json(n):
    p = os.path.join(DATOS, n)
    if not os.path.exists(p):
        return None
    return json.load(gzip.open(p, 'rt', encoding='utf-8') if n.endswith('.gz') else open(p, encoding='utf-8'))


SBU = cargar_json('sb_universidades.json.gz')
SBC = cargar_json('sb_carreras.json.gz')
RUCT = cargar_json('ruct.json')
PRIN = cargar_json('principales.json')
UNIS = []
# Ranking mundial abierto (OpenAlex, CC0): lo prepara cada mes univ/ranking.py
RANK = cargar_json('ranking.json') or {'dom': {}, 'nom': {}}
# patrocinios (17/11/2026, etapa 4, tarea 46): solo los vigentes hoy; caducan solos
PRECIO = (cargar_json('patrocinios.json') or {}).get('precio') or {}
PINFO = cargar_json('paises_info.json') or {}
INVEST = cargar_json('investigacion.json') or {}   # en qué investiga cada universidad (univ/investigacion.py, OpenAlex, 21/12/2026)
UINFO = cargar_json('universidades_info.json') or {}   # «Sobre la universidad»: Wikidata y Wikipedia (univ/universidades_info.py, 29/11/2026)
PAG_UNI = []
CIU = cargar_json('ciudades_info.json') or {}   # «Vivir en [ciudad]»: Wikidata, Wikipedia y Banco Mundial (univ/ciudades.py)
PAG_CIU = []   # idiomas, moneda y capital (univ/paises_info.py)
PATRO = {x['id']: x for x in ((cargar_json('patrocinios.json') or {}).get('lista') or [])
         if x.get('id') and x.get('url', '').startswith('https://') and str(x.get('desde', '')) <= datetime.date.today().isoformat() <= str(x.get('hasta', '9999'))}


def patro(u):
    return PATRO.get(PSLUG[u['pais']] + '/' + u['slug'])


def utm(url, donde):
    return url + ('&' if '?' in url else '?') + 'utm_source=aurzane&utm_medium=nexus&utm_campaign=patrocinio&utm_content=' + donde


def _dom(u):
    if not u: return ''
    h = urllib.parse.urlparse(u if '//' in u else 'http://' + u).netloc.lower().split(':')[0]
    return re.sub(r'^(www\d?|web|portal|en|es)\.', '', h)


def _nrm(t):
    t = unicodedata.normalize('NFD', (t or '').lower()); t = ''.join(c for c in t if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9 ]+', ' ', t).strip()


def rank_de(u):
    """[posición mundial, posición en su país, índice h, publicaciones, citas, id OpenAlex] o None."""
    r = RANK['dom'].get(_dom(u.get('web')))
    if not r:
        iso = (PAISES.get(u['pais']) or ('',))[0]
        r = RANK['nom'].get(iso.lower() + '|' + _nrm(u['nombre']))
    return r

# Universidades que ya vienen del RUCT en Supabase (tras la importación) se reconocen por fuente
RUCT_EN_SB = any((u.get('fuente') or '') == 'RUCT' for u in SBU)

carr_por_u = collections.defaultdict(list)
for c in SBC:
    carr_por_u[c['universidad_id']].append(c)


def moda(vals):
    vals = [v for v in vals if v]
    return collections.Counter(vals).most_common(1)[0][0] if vals else ''


for u in SBU:
    if u['pais'] == 'España' and RUCT and not RUCT_EN_SB:
        continue  # se sustituye por el RUCT
    if u.get('visible') is False:
        continue
    cs = carr_por_u[u['id']]
    reales = [c for c in cs if c.get('nivel_detalle') in ('programa', 'area_facultad')]
    nivel = 'programas' if any(c.get('nivel_detalle') == 'programa' for c in cs) else ('areas' if reales else 'basico')
    carreras = []
    vistos = {}
    for c in reales:
        nom = titulo(acentuar(c['nombre'])) if u['pais'] == 'Ecuador' else titulo(c['nombre'])
        k = slug(nom)
        area = c.get('rama') or (acentuar(c.get('campo_amplio')) if c.get('campo_amplio') else '')
        grupo = c.get('rama') or (NIVEL_TXT.get(c.get('nivel_categoria') or '', '') if nivel == 'programas' else 'Áreas y facultades')
        sedes_c = [x.strip() for x in (c.get('sedes') or '').split(',') if x.strip()] or ([c['canton']] if c.get('canton') else [])
        cred = c.get('creditos')
        cred = (str(int(cred)) if float(cred) == int(float(cred)) else str(cred)) if cred not in (None, '') else ''
        if k in vistos:
            x = vistos[k]
            x.setdefault('cods', []).append(c.get('codigo_externo') or '')
            if c.get('modalidad') and c['modalidad'] not in x['mod']: x['mod'].append(c['modalidad'])
            for sd in sedes_c:
                if sd not in x['sedes']: x['sedes'].append(sd)
            continue
        x = {'n': nom, 'area': area, 'grupo': grupo or 'Grado', 'campo': c.get('campo_amplio') if c.get('rama') else '', 'mod': [c['modalidad']] if c.get('modalidad') else [], 'sedes': sedes_c, 'cred': cred, 'prof': c.get('profesion_regulada') or '', 'cods': [c.get('codigo_externo') or '']}
        vistos[k] = x
        carreras.append(x)
    UNIS.append({
        'id': u['id'], 'pais': u['pais'], 'nombre': titulo(acentuar(u['nombre'])) if u['pais'] == 'Ecuador' else titulo(u['nombre']), 'tipo_raw': (u.get('tipo') or '').lower(),
        'tipo_ies': u.get('tipo_ies') or 'Universidad', 'web': u.get('sitio_web') or '', 'logo': u.get('logo_url') or '',
        'ciudad': u.get('ciudad') or moda([c.get('canton') for c in cs]), 'region': u.get('region') or moda([c.get('provincia') for c in cs]),
        'nivel': nivel, 'carreras': carreras, 'fuente': u.get('fuente') or 'catalogo', 'descripcion': u.get('descripcion') or '',
        'extra': {'acronimo': u.get('acronimo') or '', 'anio': str(u['anio_creacion']) if u.get('anio_creacion') else '', 'en_linea': bool(u.get('en_linea')), 'cod': u.get('codigo_externo') or ''},
        'destacada': bool(u.get('destacada')),
    })

# --- España desde el RUCT
if RUCT and not RUCT_EN_SB:
    centros = RUCT.get('centros', {})
    for cod, r in RUCT['universidades'].items():
        f = r.get('ficha', {})
        tipo = (f.get('Tipo') or '').lower()
        web = (f.get('URL') or '').split()[0] if f.get('URL') else ''
        if web and not web.startswith('http'): web = 'https://' + web
        region = re.sub(r'^(Comunidad (Autónoma )?(de |del )?|Comunitat |Comunidad Foral de |Principado de |Región de |Illes |Islas )', '', f.get('Comunidad Autónoma') or '').strip()
        region = {'Valenciana': 'Comunidad Valenciana', 'Madrid': 'Comunidad de Madrid', 'Navarra': 'Navarra', 'Balears': 'Islas Baleares', 'Baleares': 'Islas Baleares'}.get(region, region)
        carreras, vistos = [], {}
        for g in r.get('grados', []):
            nom = g.get('denominacion') or g.get('titulo')
            sedes = []
            for c in g.get('centros', []):
                cc = centros.get(c['univ'] + '-' + c['codigo'], {})
                muni = cc.get('Municipio') or ''
                if muni and muni not in sedes: sedes.append(muni)
            k = slug(nom)
            if k in vistos:
                for s in sedes:
                    if s not in vistos[k]['sedes']: vistos[k]['sedes'].append(s)
                continue
            x = {'n': nom, 'area': g.get('rama') or '', 'grupo': g.get('rama') or 'Grado', 'campo': g.get('campo') or '', 'mod': ['En línea'] if cod in EN_LINEA_ES else [],
                 'sedes': sedes, 'cred': g.get('creditos') or '', 'centros': [c['nombre'] for c in g.get('centros', [])]}
            vistos[k] = x
            carreras.append(x)
        # másteres y doctorados oficiales del RUCT (02/12/2026): sin ficha, el ámbito se deduce del nombre
        for clave, grupo in (('masteres', 'Máster'), ('doctorados', 'Doctorado')):
            for g in r.get(clave, []):
                nom = g.get('denominacion') or g.get('titulo')
                k = slug(nom)
                if not nom or k in vistos: continue
                x = {'n': nom, 'area': '', 'grupo': grupo, 'campo': '', 'mod': ['En línea'] if cod in EN_LINEA_ES else [], 'sedes': [], 'cred': '', 'centros': []}
                vistos[k] = x
                carreras.append(x)
        anio = f.get('Año publicación') or ''
        UNIS.append({
            'id': 'ruct-' + cod, 'pais': 'España', 'nombre': r['nombre'], 'tipo_raw': 'pública' if tipo.startswith('p') and 'priv' not in tipo else 'privada',
            'tipo_ies': 'Universidad', 'web': web, 'logo': '', 'ciudad': f.get('Municipio') or f.get('Localidad') or '', 'region': region,
            'nivel': 'programas' if carreras else 'basico', 'carreras': carreras, 'fuente': 'RUCT', 'descripcion': '', 'destacada': False,
            'extra': {'acronimo': f.get('Acrónimo') or '', 'anio': anio if re.match(r'^\d{3,4}$', anio) else '', 'cod': cod, 'en_linea': cod in EN_LINEA_ES},
        })

# --- másteres y doctorados del RUCT para las universidades españolas que vienen de Supabase (02/12/2026)
if RUCT and RUCT_EN_SB:
    _n_pos = 0
    for u in UNIS:
        if u['pais'] != 'España': continue
        r = RUCT['universidades'].get((u['extra'].get('cod') or '').strip())
        if not r: continue
        ya = {slug(c['n']) for c in u['carreras']}
        for clave, grupo in (('masteres', 'Máster'), ('doctorados', 'Doctorado')):
            for g in r.get(clave, []):
                nom = g.get('denominacion') or g.get('titulo')
                if not nom or slug(nom) in ya: continue
                ya.add(slug(nom)); _n_pos += 1
                u['carreras'].append({'n': nom, 'area': '', 'grupo': grupo, 'campo': '', 'mod': ['En línea'] if u['extra'].get('en_linea') else [], 'sedes': [], 'cred': '', 'prof': '', 'cods': []})
        if u['carreras']: u['nivel'] = 'programas'
    print('RUCT posgrados añadidos a España:', _n_pos)

# --- universidades principales de países nuevos
if PRIN:
    ya = {(u['pais'], slug(u['nombre'])) for u in UNIS}
    for p in PRIN:
        if (p['pais'], slug(p['nombre'])) in ya:
            continue
        UNIS.append({'id': 'prin-' + slug(p['pais']) + '-' + slug(p['nombre']), 'pais': p['pais'], 'nombre': p['nombre'], 'tipo_raw': p['tipo'].lower(),
                     'tipo_ies': 'Universidad', 'web': p.get('web_final') or p['web'], 'logo': '', 'ciudad': p['ciudad'], 'region': '', 'nivel': 'basico', 'carreras': [],
                     'fuente': 'principales', 'descripcion': '', 'destacada': False, 'extra': {}})

# --- datos abiertos oficiales por país (univ/oficiales/importar.py → univ/data/oficial_<iso>.json, 23/11/2026)
# Completan las fichas que ya existen (misma dirección: se conserva el nombre y el id) con la oferta oficial vigente y añaden las que faltan.
OFICIAL = {}


# Chile (23/12/2026, decisión de Adrian): nada del SIES (mifuturo.cl, licencia no comercial; la web lleva anuncios). La antigua
# oficial_cl.json (oferta académica del SIES) está en eliminar/limpieza-20261223/ y no se lee. Las fichas se arman con:
#   - univ/data/chile_instituciones.json: nombre, tipo y código oficial de cada institución (sin datos del SIES);
#   - univ/data/chile_oferta.json: «Oferta definitiva de programas» del Proceso de Admisión del DEMRE (CC BY, licencia comprobada
#     en datos.gob.cl en cada descarga; univ/chile_cifras.py): carreras, vacantes, ponderaciones y puntaje del último seleccionado.
# Solo las universidades del Sistema de Acceso tienen oferta; las demás (IP, CFT, academias y alguna universidad fuera del
# Sistema) quedan con su nombre, su web y lo de Wikidata, fuera de Google y del sitemap hasta que haya una fuente compatible.
_CL_POND = (('NEM', 'NEM'), ('RANKING', 'Ranking'), ('CLEC', 'Lectora'), ('M1', 'M1'), ('M2', 'M2'))
_CL_SANTIAGO = {'santiago', 'region metropolitana', 'providencia', 'campus providencia', 'casa central providencia', 'santiago centro', 'la florida',
                'maipu', 'campus macul', 'campus nunoa', 'campus central', 'campus santiago', 'campus santiago san joaquin', 'campus santiago vitacura',
                'campus serrano', 'campus condell', 'campus republica', 'campus salvador sanfuentes', 'campus el llano subercaseaux', 'campus lo canas',
                'casona san isidro', 'campus joaquin cabezas garcia', 'santiago-lbi', 'santiago lbi'}
_CL_SEDE = {'chillan': 'Chillán', 'copiapo': 'Copiapó', 'curico': 'Curicó', 'curico (los niches)': 'Curicó (Los Niches)', 'los angeles': 'Los Ángeles',
            'quiilpue': 'Quilpué', 'quilpue': 'Quilpué', 'santiago-lbi': 'Santiago'}
_CL_CIUDAD = {'campus casa central valparaiso': 'Valparaíso', 'casa central antofagasta': 'Antofagasta', 'campus isla teja - valdivia': 'Valdivia',
              'campus miraflores - valdivia': 'Valdivia', 'campus rancagua': 'Rancagua', 'campus guayacan coquimbo': 'Coquimbo', 'sede concepcion': 'Concepción',
              'sede puerto montt': 'Puerto Montt', 'sede vina del mar': 'Viña del Mar', 'campus san felipe': 'San Felipe'}
_CL_CASA = {'72': 'Valparaíso', '42': 'Santiago'}   # «Casa Central» de la Universidad de Valparaíso y de la Silva Henríquez
_CL_REGION = {'Santiago': 'Región Metropolitana', 'Melipilla': 'Región Metropolitana', 'Valparaíso': 'Valparaíso', 'Viña del Mar': 'Valparaíso',
              'San Felipe': 'Valparaíso', 'Quilpué': 'Valparaíso', 'Quillota': 'Valparaíso', 'Concepción': 'Biobío', 'Los Ángeles': 'Biobío',
              'Chillán': 'Ñuble', 'Talca': 'Maule', 'Curicó': 'Maule', 'Linares': 'Maule', 'Temuco': 'La Araucanía', 'Villarrica': 'La Araucanía',
              'Victoria': 'La Araucanía', 'Valdivia': 'Los Ríos', 'Osorno': 'Los Lagos', 'Puerto Montt': 'Los Lagos', 'Castro': 'Los Lagos',
              'Antofagasta': 'Antofagasta', 'Arica': 'Arica y Parinacota', 'Iquique': 'Tarapacá', 'Copiapó': 'Atacama', 'La Serena': 'Coquimbo',
              'Coquimbo': 'Coquimbo', 'Ovalle': 'Coquimbo', 'Rancagua': "O'Higgins", 'Coyhaique': 'Aysén', 'Punta Arenas': 'Magallanes'}


def _cl_ciudad(sede):
    k = _nrm(sede)
    if k in _CL_SANTIAGO: return 'Santiago'
    c = _CL_CIUDAD.get(k) or _CL_SEDE.get(k) or sede
    return c if c in _CL_REGION else ''


def _cl_cred(c, anio):
    """«120 vacantes (+90 en el 2.º semestre) · NEM 10 %, Ranking 20 %, Lectora 20 %, M1 30 %, Historia o Ciencias 10 % · último seleccionado 2026: 690,1»."""
    pd, partes = c.get('pond') or {}, []
    if c.get('v1') or c.get('v2'):
        partes.append(f'{fmt(c.get("v1") or c.get("v2"))} vacantes' + (f' (+{fmt(c["v2"])} en el 2.º semestre)' if c.get('v1') and c.get('v2') else ' (2.º semestre)' if c.get('v2') else ''))
    po = [f'{t} {pd[k]} %' for k, t in _CL_POND[:4] if pd.get(k)]
    h, ci = pd.get('HSCO'), pd.get('CIEN')
    if h and ci: po.append(f'Historia o Ciencias {h} %' if h == ci else f'Historia {h} % o Ciencias {ci} %')
    elif h or ci: po.append(f'{"Historia" if h else "Ciencias"} {h or ci} %')
    if pd.get('M2'): po.append(f'M2 {pd["M2"]} %')
    if po: partes.append(', '.join(po))
    if c.get('pond_min'): partes.append(f'ponderado mínimo {fmt(c["pond_min"])}')
    if c.get('prom_min') and c['prom_min'] != 458: partes.append(f'promedio mínimo Lectora y M1 {fmt(c["prom_min"])}')
    if c.get('corte'): partes.append(f'último seleccionado {anio}: {str(round(c["corte"], 1)).replace(".", ",")}')
    return ' · '.join(partes)


def _chile_oficial():
    reg = (cargar_json('chile_instituciones.json') or {}).get('instituciones') or []
    if not reg: return None
    _of = cargar_json('chile_oferta.json') or {}
    fo, ofi = _of.get('fuente') or {}, _of.get('instituciones') or {}
    anio = fo.get('curso') or ''
    nota = (f'Carreras con admisión por la PAES en el Proceso de Admisión {anio}, licencia {fo.get("licencia", "CC BY")}. Ponderación: peso de cada '
            'prueba en el puntaje (NEM: notas de enseñanza media; Lectora: Competencia Lectora; M1 y M2: Competencia Matemática). Último '
            'seleccionado: puntaje ponderado de la última persona admitida por la vía regular.') if fo else ''
    lista = []
    for r in reg:
        o = ofi.get(str(r['cod'])) or {}
        x = {'cod': r['cod'], 'nombre': r['nombre'], 'tipo': r.get('tipo', ''), 'tipo_ies': r.get('tipo_ies', ''), 'web': r.get('web', ''),
             'ciudad': '', 'region': '', 'extra': {'cod': r['cod']}, 'carreras': []}
        if o.get('carreras') and fo:
            peso = collections.Counter()
            for c in o['carreras']:
                sede = _CL_SEDE.get(_nrm(c.get('sede') or ''), c.get('sede') or '')
                x['carreras'].append({'n': c['n'], 'grupo': 'Pregrado universitario', 'sedes': [sede] if sede else [], 'cred': _cl_cred(c, anio)})
                ciu = _cl_ciudad(c.get('sede') or '') or (_CL_CASA.get(str(r['cod'])) if _nrm(c.get('sede') or '') == 'casa central' else '')
                if ciu: peso[ciu] += (c.get('v1') or 0) + (c.get('v2') or 0) + 1
            if peso: x['ciudad'] = peso.most_common(1)[0][0]; x['region'] = _CL_REGION.get(x['ciudad'], '')
            x['fuente'], x['fuente_url'], x['nota'] = fo.get('nombre', ''), fo.get('url', ''), nota
            x['fecha'] = fo.get('descarga', '')
            x['extra']['cl_demre'] = True
        else:
            x['fuente'], x['fuente_url'], x['nota'], x['fecha'] = 'Ministerio de Educación de Chile (nombre y código oficial de la institución)', '', '', ''
        lista.append(x)
    return {'pais': 'Chile', 'fuente': fo.get('nombre') or 'Ministerio de Educación de Chile (nombres y códigos oficiales de las instituciones)',
            'fuente_url': fo.get('url', ''), 'fecha': fo.get('descarga', ''), 'nota': nota, 'instituciones': lista}


_ARCH_OF = [(_f, None) for _f in sorted(os.listdir(DATOS)) if re.match(r'^oficial_[a-z]{2}(_[a-z]+)?\.json$', _f) and _f != 'oficial_cl.json']
_CL_OF = _chile_oficial()
if _CL_OF: _ARCH_OF.append(('oficial_cl.json', _CL_OF))   # mismo prefijo de id (ofi-cl-<código>) que antes
for _f, _o in _ARCH_OF:   # oficial_gb.json (OpenAlex) + oficial_gb_cursos.json (oferta)
    _o = _o or cargar_json(_f)
    if not _o or not _o.get('instituciones'): continue
    _p = _o['pais']; OFICIAL[_p] = _o
    _vie = [u for u in UNIS if u['pais'] == _p]
    # 23/12/2026: si varias fichas comparten dominio (University of Exeter y el «MRC Centre for Medical Mycology», con web en
    # exeter.ac.uk/research/...), el dominio es de la que tiene la web en la raíz, no de la última leída: antes los 220 grados de
    # Exeter (Discover Uni) acababan en la ficha del centro de investigación.
    _por_dom = {}
    for u in sorted((u for u in _vie if u['web'] and _dom(u['web'])), key=lambda u: len(urllib.parse.urlparse(u['web'] if '//' in u['web'] else 'http://' + u['web']).path.strip('/')) > 0):
        _por_dom.setdefault(_dom(u['web']), u)
    _por_nom = {_nrm(re.sub(r'\(.*?\)', '', u['nombre'])): u for u in _vie}
    for u in _vie:   # nombres en otros idiomas (univ/mundo.py): «Universiteit van Amsterdam» = «Universidad de Ámsterdam»
        for _a in u.get('alias') or []: _por_nom.setdefault(_nrm(re.sub(r'\(.*?\)', '', _a)), u)
    _usadas, _n_nuevas, _n_casan = set(), 0, 0

    def _pareja(x):
        u = _por_dom.get(_dom(x['web'])) if x.get('web') else None
        k = _nrm(re.sub(r'\(.*?\)', '', x['nombre']))
        u = u or _por_nom.get(k)
        if not u and len(k) > 14:   # «Universidad de Playa Ancha» ↔ «Universidad de Playa Ancha de Ciencias de la Educación»
            c = [v for kk, v in _por_nom.items() if len(kk) > 14 and (kk.startswith(k + ' ') or k.startswith(kk + ' '))]
            u = c[0] if len(c) == 1 else None
        return u if u and u['id'] not in _usadas else None
    for x in _o['instituciones']:
        cs = [{'n': c['n'], 'area': c.get('area', ''), 'grupo': c.get('grupo') or 'Grado', 'campo': '', 'mod': c.get('mod') or [], 'sedes': c.get('sedes') or [],
               'cred': c.get('cred', ''), 'prof': '', 'titulo': c.get('titulo', ''), 'mat': c.get('mat') or 0, 'conc': c.get('conc') or 0} for c in x['carreras']]
        u = _pareja(x)
        if u:
            _usadas.add(u['id']); _n_casan += 1
            if cs and _o.get('modo') == 'anadir' and u['carreras'] and u.get('nivel') == 'programas':
                _ya = {(_nrm(c['n']), c.get('grupo')) for c in u['carreras']}
                u['carreras'] += [c for c in cs if (_nrm(c['n']), c['grupo']) not in _ya]
            elif cs: u['carreras'], u['nivel'] = cs, 'programas'
            u['web'] = u['web'] or x.get('web', '')
            if x.get('alias'): u['alias'] = sorted(set(u.get('alias') or []) | set(x['alias']))
            if x.get('tipo'): u['tipo_raw'] = x['tipo']   # el registro oficial manda sobre el dato antiguo (p. ej. la Católica es privada)
            if x.get('tipo_ies'): u['tipo_ies'] = x['tipo_ies']
            u['ciudad'] = u['ciudad'] or x.get('ciudad', ''); u['region'] = u['region'] or x.get('region', '')
            for k2, v2 in (x.get('extra') or {}).items():
                if v2 and not u['extra'].get(k2): u['extra'][k2] = v2
        else:
            _n_nuevas += 1
            u = {'id': f'ofi-{_f[8:10]}-{x["cod"]}', 'pais': _p, 'nombre': x['nombre'], 'tipo_raw': x['tipo'], 'tipo_ies': x['tipo_ies'], 'web': x.get('web', ''), 'logo': '',
                 'ciudad': x.get('ciudad', ''), 'region': x.get('region', ''), 'nivel': 'programas' if cs else 'basico', 'carreras': cs, 'descripcion': '', 'destacada': False,
                 'extra': dict(x.get('extra') or {}), 'alias': x.get('alias') or []}
            UNIS.append(u)
        if x.get('cifras'): u['cifras'] = x['cifras']   # 21/12/2026: cifras del censo (Brasil)
        u['cod_of'] = str(x.get('cod') or '')   # 23/12/2026: código oficial del país, para emparejar sus estadísticas (univ/nacionales.py)
        u['fuente'] = x.get('fuente') or _o['fuente']; u['extra']['fuente_url'] = x.get('fuente_url', _o.get('fuente_url', ''))
        u['extra']['fuente_fecha'] = x.get('fecha', _o.get('fecha', ''))
        if x.get('nota', _o.get('nota')): u['extra']['fuente_nota'] = x.get('nota', _o.get('nota'))
    print(f'Oficiales {_p}: {_n_casan} fichas completadas · {_n_nuevas} nuevas · {sum(len(x["carreras"]) for x in _o["instituciones"])} carreras')

# --- estado oficial (pedido de Adrián, 30/11/2026). Perú: licencia SUNEDU (extra.acreditacion). Argentina: listado SPU de diciembre de 2024
# (univ/data/argentina_spu_2024-12.json). Las que no pueden funcionar conservan su ficha con aviso, pero salen de listados, cifras, buscador y sitemap.
_SPU = cargar_json('argentina_spu_2024-12.json') or {}
_SPU_TIPO = {_nrm(n): t for t, ns in (_SPU.get('tipo') or {}).items() for n in ns}
_SPU_CERR = {_nrm(n) for n in _SPU.get('cerrada') or []}
_SPU_DUP = {_nrm(a): b for a, b in _SPU.get('duplicadas') or []}
_n_est = collections.Counter()
for u in UNIS:
    u['estado'], u['estado_fuente'] = '', ''
    if u['pais'] == 'Perú':
        acr = u['extra'].get('acreditacion') or ''
        if acr.startswith(('Licencia denegada', 'Sin licencia')): u['estado'], u['estado_fuente'] = 'sin_licencia', 'SUNEDU'
        elif acr.startswith('Licenciada'): u['estado'], u['estado_fuente'] = 'licenciada', 'SUNEDU'
    elif u['pais'] == 'Argentina':
        k = _nrm(u['nombre'])
        if not (u['tipo_raw'] or '').strip() and k in _SPU_TIPO: u['tipo_raw'] = _SPU_TIPO[k]; _n_est['ar_tipo'] += 1
        if k in _SPU_CERR: u['estado'], u['estado_fuente'] = 'cerrada', 'SPU'
        elif k in _SPU_DUP and not u['carreras']: u['estado'], u['estado_fuente'], u['duplicada_de'] = 'duplicada', 'SPU', _SPU_DUP[k]
    _n_est[u['pais'] + ' ' + u['estado']] += 1
print('Estado oficial:', dict(_n_est))

ORDEN_NIVEL = ['Pregrado universitario', 'Bacharelado', 'Bacharelado e licenciatura', 'Profesional con licenciatura', 'Profesional', 'Licenciatura', 'Tecnólogo', 'Graduação', 'Bachillerato y plan común', 'Técnico de nivel superior',
               'Tecnológico', 'Técnico profesional', 'Especialización', 'Especialización médico-quirúrgica', 'Especialidad médica u odontológica', 'Segunda especialidad', 'Magíster',
               'Máster', 'Maestría', 'Doctorado', 'Otros']

# Posgrados (maestría, doctorado, especialización…) se cuentan aparte de las carreras: «318 carreras» confundía (pedido de Adrián, 23/11/2026)
ES_POS = re.compile(r'(?i)maestr|mag[ií]ster|m[aá]ster|mestrad|doctor|doutor|especiali|posgrado|postgrado|post[ií]tulo')


# Ámbitos de conocimiento (familias de la CINE-F de la UNESCO) para ordenar la oferta de cada universidad (pedido de Adrián, 23/11/2026).
# Se clasifica primero por el área que da la fuente oficial y, si no hay, por el nombre (sirve en español, inglés y portugués).
AMBITOS = [
    ('Empresa, economía y derecho', r'ingenieria comercial|ingenieria en administracion|comercio exterior|ingenieria en gestion financiera|ingenieria economica'),
    ('Ingeniería, industria y construcción', r'ingenieria electronica|ingeniero electronico|ingeniera electronica'),
    ('Agro, veterinaria y medio natural', r'veterinar|agronom|\bagric|agropec|agroind|forest|zootec|pesca|pesquer|acuicult|aquacult|fisher|animal science|horticult|silvicul|agrar|enolog|zootecn|agroneg'),
    ('Salud y bienestar', r'pediatr|gastroent|cardiol|neurol|oncol|urolog|dermat|oftalm|psiquiatr|ginecol|traumatol|ortodon|endodon|estomatol|periodon|implantol|reumatol|nefrol|hematol|neumol|geriatr|odontopediatr|medic|enferm|nurs|odont|dent|farmac|pharm|fisioter|physio|kinesi|nutri|dietet|psicolog|psycholog|obstetr|matron|radiolog|optomet|fonoaud|logoped|terapia|therap|salud|health|saude|clinic|bacteriol|laboratorio clinico|biomedic|podolog|anestes|cirug|surg|enfermagem|fonoaudiol|gerontol|cuidado|bem estar|bienestar'),
    ('Educación', r'educac|educat|pedagog|docencia|teaching|\bmaestro|profesor|ensino|parvul|magisterio|licenciatura en educ|didact'),
    ('Informática y telecomunicaciones', r'data analytic|data processing|informat|comput|software|ingenieria de sistemas|ingenieria en sistemas|sistemas de informacion|telecomunic|telecom|ciberseg|cyber|ciencia de datos|data science|redes y|telematic|tecnologias de la informacion|information technology|programac|videojuego|video game|inteligencia artificial|artificial intelligence|desarrollo web|web development|analista programador|\btic\b|\bti\b'),
    ('Artes y humanidades', r'histor|rhetoric|writing|bibl|pastoral|ministry|ministries|missio|classical|ancient|medieval|renaissance|archeolog|escritura|redaccion|disen|design|\barte|\barts?\b|artes|music|musica|danza|danca|dance|teatro|theat|\bcine|film|fotograf|photog|histori|filosof|philosoph|letras|literat|lingu|idioma|language|traduc|translat|teolog|theolog|relig|humanid|humanit|filolog|ingles|english|portugues|patrimon|arqueolog|archaeol|animacion|animation|moda|fashion|actuacion|interpretacion musical|conservacion y restauracion|bellas artes|fine arts|estetica y|letras'),
    ('Ingeniería, industria y construcción', r'vehicle|repair|hvac|heating|refriger|carpent|quality control|weld|machin|ingenier|engineer|engenhar|arquitect|architect|arquitet|construc|ingenieria civil|obras civiles|mecanic|mechanic|electric|electron|industrial|minas|mining|minera|petrol|manufact|automotr|aeronaut|naval|topograf|geomens|mecatron|metal|textil|alimentos|food|quimica industrial|procesos|producao|produccion industrial|edificacion|urbanis|soldadur|maquinaria|energia|energy|eletric'),
    ('Ciencias naturales y matemáticas', r'conservation|natural resources|plant scien|sustainab|cognitive|science technolog|biolog|quimic|chemis|\bfisica|physic|matemat|\bmath|estadist|statist|geolog|geofis|astro|ciencias naturales|natural science|ciencias basicas|ambiental|environment|ecolog|biotec|bioquim|biochem|oceanog|marin|geocien|meteorolog|ciencias biologicas|ciencias exatas|bioinform|actuar'),
    ('Empresa, economía y derecho', r'admin|real estate|insurance|business|empresa|negoc|contab|account|contad|contador|finanz|financ|econom|marketing|mercad|comerci|commerce|derecho|\blaw\b|legal|direito|jurid|abogad|gestion|management|gestao|logistic|auditor|recursos humanos|human resources|tributar|seguros|banca|banking|emprend|entrepren|secretari|relaciones laborales'),
    ('Ciencias sociales y comunicación', r'anthropolog|ethnic|gender|genero|area studies|international|internacional|globaliz|cartograph|urban|public policy|politicas publicas|behavioral|community|comunitar|peace|paz y|intercultural|multicultural|diversity|periodis|journal|jornal|comunicac|communic|sociolog|antropolog|\bpolitic|ciencia politica|relaciones internacionales|international relations|trabajo social|social work|servicio social|servico social|geograf|bibliotec|library|archiv|publicid|advertis|propaganda|audiovisual|criminolog|criminal|economia social|estudios sociales|social science|ciencias sociales|ciencias sociais|desarrollo social|demograf|psicopedag|relaciones publicas|public relations|cooperacion|desarrollo local|estudios internacionales'),
    ('Servicios: turismo, deporte y seguridad', r'fire protection|parks|recreation|leisure|family and consumer|turism|tourism|hotel|hospitality|gastronom|culinar|cocina|chef|deport|sport|actividad fisica|educacion fisica|esporte|seguridad|security|policia|policial|militar|bomber|transporte|aviacion|aviation|piloto|estetica|cosmet|belleza|servic|eventos|prevencion de riesgos|seguranca'),
]
AMBITOS_RE = [(n, re.compile(r)) for n, r in AMBITOS]
AMB_GENERICO = re.compile(r'technolog|technician|tecnolog|mantenimiento|maintenance|tecnico en|tecnico superior')   # solo si nada más encaja
ORDEN_AMB = list(dict.fromkeys(n for n, _ in AMBITOS)) + ['Otras áreas']


def ambito(c):
    for t in (c['n'], c.get('area') or '', c.get('campo') or ''):   # primero el nombre; el área de la fuente decide si el nombre no basta
        t = _nrm(t)
        if not t: continue
        for n, rx in AMBITOS_RE:
            if rx.search(t): return n
    if AMB_GENERICO.search(_nrm(c['n'] + ' ' + (c.get('area') or ''))): return 'Ingeniería, industria y construcción'
    return 'Otras áreas'


def oferta(u, corto=False):
    """«61 carreras y 257 posgrados», «74 grados», «5 carreras». Lo que se ofrece en ESA universidad."""
    n, np_ = u['n'], u.get('n_pos', 0)
    ng = n - np_
    pal = 'grado' if u['pais'] == 'España' else ('área' if u.get('nivel') == 'areas' else 'carrera')
    def c(k, w): return f'{fmt(k)} {w}{"s" if k != 1 else ""}' if not corto else f'{fmt(k)} {w}{"s" if k != 1 else ""}'
    if not np_: return c(n, pal)
    if not ng: return c(np_, 'posgrado')
    return f'{c(ng, pal)} y {c(np_, "posgrado")}'


# --- EE. UU.: programas por nivel del College Scorecard (técnico, grado, máster y doctorado), 02/12/2026.
# Sustituyen a la lista antigua (solo grados) en cada ficha unida a su UNITID oficial.
_USP = (cargar_json('us_programas.json.gz') or {}).get('programas', {})
if _USP:
    _sc_ids = {k: str(v.get('unitid')) for k, v in ((cargar_json('scorecard.json') or {}).get('universidades', {})).items() if v.get('unitid')}
    _n_us = 0
    for u in UNIS:
        if u['pais'] != 'Estados Unidos': continue
        progs = _USP.get(_sc_ids.get(u['id'], ''))
        if not progs: continue
        u['carreras'] = [{'n': n, 'area': '', 'grupo': g, 'campo': '', 'mod': [], 'sedes': [], 'cred': '', 'prof': ''} for n, g in progs]
        u['nivel'] = 'programas'; _n_us += 1
    print('EE. UU. con programas del Scorecard:', _n_us)

# --- la misma institución dos veces (23/12/2026, informe de calidad): «Universidade Federal do ABC (UFABC)» (Supabase) y
# «Fundação Universidade Federal do Abc» (Censo del INEP) eran dos fichas. Se reconocen por la misma web, el mismo código oficial o
# las mismas siglas, con el mismo nombre (quitando ciudad, región, «Fundação», «Pty Ltd»...) y la misma ciudad; dos campus de una
# misma cadena (Concorde Memphis y Concorde Tampa) o dos instituciones con su propio código oficial NO se unen. Los datos se unen
# en la ficha buena (la que tiene visitas en Google, si no, la de más carreras) y la otra queda con canónica a la buena, fuera de
# listados, buscador y sitemap, con un aviso que lleva a la buena. Nada se borra.
import unicodedata as _ud
_DUP_GEN = {'campus', 'sede', 'main', 'pty', 'ltd', 'inc', 'limited', 'fundacao', 'fundacion', 'foundation'}
_DUP_EQ = {'university': 'univ', 'universitat': 'univ', 'universite': 'univ', 'universidad': 'univ', 'universidade': 'univ', 'universita': 'univ', 'universiteit': 'univ'}
_DUP_VAC = {'of', 'de', 'do', 'da', 'dos', 'das', 'the', 'd', 'del', 'di', 'and', 'y', 'e', 'la', 'le', 'for', 'und', 'fur', 'at', 'en', 'el', 'a'}


def _dup_t(s):
    s = _ud.normalize('NFD', (s or '').lower()); s = ''.join(c for c in s if _ud.category(c) != 'Mn')
    return [_DUP_EQ.get(t, t) for t in re.findall(r'[a-z0-9]+', s) if t not in _DUP_VAC]


def _dup_acr(u):
    m = re.search(r'\(([A-Z][A-Za-z]{1,9})\)\s*$', u['nombre'] or '')
    return ((u.get('extra') or {}).get('acronimo') or (m.group(1) if m else '') or '').upper()


def _dup_dom(w):
    return re.sub(r'^www\d?\.', '', re.sub(r'^https?://', '', (w or '').lower()).split('/')[0])


def _duplicadas(unis):
    try: _imp = (json.load(open(os.path.join(os.path.dirname(AQUI), '..', 'calidad', 'informe.json'), encoding='utf-8')).get('impresiones') or {})
    except Exception: _imp = {}
    grupos = collections.defaultdict(list)
    for u in unis:
        if u.get('estado'): continue
        d = _dup_dom(u.get('web')); a = _dup_acr(u); c = u.get('cod_of') or ''
        if d: grupos[(u['pais'], 'w', d)].append(u)
        if a and len(a) >= 3: grupos[(u['pais'], 'a', a)].append(u)
        if c: grupos[(u['pais'], 'c', c)].append(u)
    pares, vistos = [], set()
    for (p, k, _), us in grupos.items():
        if not 2 <= len(us) <= 12: continue
        for i in range(len(us)):
            for j in range(i + 1, len(us)):
                a, b = us[i], us[j]
                if (id(a), id(b)) in vistos or a.get('dup_de') or b.get('dup_de'): continue
                dos_of = str(a.get('id', '')).startswith('ofi-') and str(b.get('id', '')).startswith('ofi-')
                if dos_of and k != 'c' and a.get('cod_of') != b.get('cod_of'): continue   # dos registros oficiales con su propio código: dos instituciones
                ca, cb = ' '.join(_dup_t(a.get('ciudad'))), ' '.join(_dup_t(b.get('ciudad')))
                if ca and cb and ca != cb: continue
                loc = set(_dup_t(a.get('ciudad'))) | set(_dup_t(b.get('ciudad'))) | set(_dup_t(a.get('region'))) | set(_dup_t(b.get('region'))) | _DUP_GEN
                ta = set(_dup_t(re.sub(r'\(.*?\)', '', a['nombre']))) - loc; tb = set(_dup_t(re.sub(r'\(.*?\)', '', b['nombre']))) - loc
                if not ta or not tb: continue
                if not (ta == tb if k in ('w', 'c') else ((ta <= tb or tb <= ta) and min(len(ta), len(tb)) >= 2)): continue
                vistos.add((id(a), id(b)))
                url = lambda u: f'{SITIO}{BASE}{slug(u["pais"])}/{slug(u["nombre"])}/'
                buena, otra = sorted((a, b), key=lambda u: (-(_imp.get(url(u)) or 0), -len(u['carreras'] or []), not u.get('web'), len(u['nombre'])))
                # unir: la oferta más completa, las cifras oficiales y el código, y lo que le falte a la buena
                if len(otra['carreras'] or []) > len(buena['carreras'] or []):
                    buena['carreras'], buena['nivel'] = otra['carreras'], otra.get('nivel') or buena.get('nivel')
                    for k2 in ('fuente',): 
                        if otra.get(k2): buena[k2] = otra[k2]
                    for k2 in ('fuente_url', 'fuente_fecha', 'fuente_nota'):
                        if otra['extra'].get(k2): buena['extra'][k2] = otra['extra'][k2]
                for k2 in ('cifras', 'cod_of', 'web', 'ciudad', 'region', 'descripcion', 'logo'):
                    if otra.get(k2) and not buena.get(k2): buena[k2] = otra[k2]
                for k2, v2 in (otra.get('extra') or {}).items():
                    if v2 and not buena['extra'].get(k2): buena['extra'][k2] = v2
                buena['alias'] = sorted(set(buena.get('alias') or []) | set(otra.get('alias') or []) | {otra['nombre']})
                otra['estado'], otra['estado_fuente'], otra['duplicada_de'], otra['dup_de'] = 'duplicada', 'AURZANE', buena['nombre'], buena
                pares.append((buena, otra, k))
    return pares


DUP_PARES = _duplicadas(UNIS)
print('Misma institución en dos fichas (unidas, la otra con canónica):', len(DUP_PARES), '·', ', '.join(f'{o["nombre"]} → {b["nombre"]}' for b, o, _ in DUP_PARES[:6]))

# --- slugs únicos por país
por_pais = collections.defaultdict(list)
for u in UNIS:
    if u['pais'] not in PAISES:
        print('AVISO país sin metadatos:', u['pais']); PAISES[u['pais']] = ('', 'Asia')
    u['tipo'] = TIPO_GRUPO.get(u['tipo_raw'], u['tipo_raw'].capitalize())
    u['tipo_txt'] = TIPO_TXT.get(u['tipo_raw'], u['tipo_raw'].capitalize())
    u['n'] = len(u['carreras'])
    u['n_pos'] = sum(1 for c in u['carreras'] if ES_POS.search(c.get('grupo') or ''))
    por_pais[u['pais']].append(u)
for u in UNIS:
    if u['web'] and not re.match(r'^https?://[^\s<>]+$', u['web']):
        u['web'] = ''

# --- notas de corte oficiales (QEDU) para grados de universidades españolas
NC = cargar_json('notas_corte.json') or {'filas': []}
# Datos oficiales de EE. UU. (College Scorecard, Departamento de Educación): admisión, costes, becas y resultados (19/11/2026)
SC = (cargar_json('scorecard.json') or {}).get('universidades', {})
_PCT = lambda x: f'{round(x * 100)} %'
_USD = lambda x: f'{fmt(int(round(x)))} $'
def bloque_scorecard(u):
    d = SC.get(u['id'])
    if not d: return ''
    neto = d.get('precio_neto_pub') if d.get('control') == 1 else d.get('precio_neto_priv')
    filas = []
    if d.get('admision') is not None: filas.append(('Tasa de admisión', _PCT(d['admision']), f'De cada 100 solicitudes, se admiten {round(d["admision"] * 100)}.'))
    sat = [d.get(k) for k in ('sat_lec_25', 'sat_mat_25', 'sat_lec_75', 'sat_mat_75')]
    if all(v is not None for v in sat): filas.append(('SAT de los admitidos', f'{fmt(int(sat[0] + sat[1]))} a {fmt(int(sat[2] + sat[3]))}', 'La mitad de los admitidos saca una nota en este rango (lectura y matemáticas, sobre 1.600).'))
    if d.get('act_25') is not None and d.get('act_75') is not None: filas.append(('ACT de los admitidos', f'{int(d["act_25"])} a {int(d["act_75"])}', 'La mitad de los admitidos está en este rango (sobre 36).'))
    if d.get('matricula_fuera') is not None:
        filas.append(('Matrícula al año', _USD(d['matricula_fuera']),
                      'Precio oficial de un curso (matrícula y tasas) para quien no reside en el estado; es el que suelen pagar los estudiantes internacionales.' +
                      (f' Para residentes del estado: {_USD(d["matricula_estado"])}.' if d.get('matricula_estado') and d.get('matricula_estado') != d.get('matricula_fuera') else '')))
    if neto is not None: filas.append(('Precio neto medio al año', _USD(neto), 'Lo que paga de media un estudiante de primer curso con ayuda federal, contando alojamiento y comida y restando becas.'))
    if d.get('beca_pell') is not None: filas.append(('Con beca Pell', _PCT(d['beca_pell']), 'Estudiantes de grado que reciben la beca federal Pell.'))
    if d.get('permanencia') is not None: filas.append(('Siguen tras el primer año', _PCT(d['permanencia']), 'Estudiantes de primer curso a tiempo completo que continúan al año siguiente.'))
    if d.get('permanencia') is None and d.get('permanencia_l4') is not None: filas.append(('Siguen tras el primer año', _PCT(d['permanencia_l4']), 'Estudiantes de primer curso a tiempo completo que continúan al año siguiente.'))
    if d.get('graduacion_6') is not None: filas.append(('Se gradúan', _PCT(d['graduacion_6']), 'Terminan un grado de 4 años en un máximo de 6.'))
    elif d.get('graduacion_l4') is not None: filas.append(('Terminan sus estudios', _PCT(d['graduacion_l4']), 'Terminan un programa de menos de 4 años (técnico o certificado) en un máximo de vez y media su duración.'))
    if d.get('coste_total') is not None: filas.append(('Coste total de un curso', _USD(d['coste_total']), 'Matrícula, alojamiento, comida, libros y otros gastos de un curso completo, antes de becas.'))
    if d.get('salario_10') is not None: filas.append(('Salario 10 años después', _USD(d['salario_10']) + ' al año', 'Sueldo mediano de quienes empezaron aquí, diez años después de entrar.'))
    elif d.get('salario_6') is not None: filas.append(('Salario 6 años después', _USD(d['salario_6']) + ' al año', 'Sueldo mediano de quienes empezaron aquí, seis años después de entrar.'))
    if d.get('prestamo_fed') is not None: filas.append(('Con préstamo federal', _PCT(d['prestamo_fed']), 'Estudiantes de grado que piden un préstamo federal para pagar sus estudios.'))
    if d.get('tiempo_parcial') is not None: filas.append(('Estudian a tiempo parcial', _PCT(d['tiempo_parcial']), 'Estudiantes de grado que no van a tiempo completo, a menudo porque trabajan.'))
    if d.get('mayores_25') is not None: filas.append(('Mayores de 25 años', _PCT(d['mayores_25']), 'Estudiantes de grado con 25 años o más.'))
    if d.get('deuda_mediana') is not None: filas.append(('Deuda al terminar', _USD(d['deuda_mediana']), 'Préstamo federal mediano de quienes terminan los estudios.'))
    if d.get('estudiantes_grado'): filas.append(('Estudiantes de grado', fmt(int(d['estudiantes_grado'])), ''))
    if not filas: return ''
    tipo = {1: 'pública', 2: 'privada sin ánimo de lucro', 3: 'privada con ánimo de lucro'}.get(d.get('control'), '')
    dl = ''.join(f'<div><dt>{e(a)}</dt><dd><b>{e(b)}</b>{f"<small>{e(c)}</small>" if c else ""}</dd></div>' for a, b, c in filas)
    nota = ('<p class="sub" style="margin-top:12px"><b>Si vienes de fuera de EE. UU.:</b> la beca Pell y los préstamos federales son solo para ciudadanos y residentes. '
            'Pregunta a la universidad por sus becas para estudiantes internacionales (<i>international student scholarships</i>) y por el coste total del curso (<i>cost of attendance</i>).</p>')
    return (f'<section class="card" id="admision-costes"><h2>Admisión, costes y becas</h2>' + (f'<p class="sub">Institución {e(tipo)}.</p>' if tipo else '') +
            f'<dl class="datos sc-datos">{dl}</dl>{nota}<p class="fuente" style="margin:10px 0 0">Fuente: <a href="https://collegescorecard.ed.gov/school/?{int(d["unitid"])}" target="_blank" rel="noopener">College Scorecard</a>, Departamento de Educación de EE. UU. (datos oficiales; se actualizan solos cada mes).</p></section>')

NC_COD = collections.defaultdict(list)  # (cod_univ, cod_titulo) -> filas
for f in NC['filas']:
    NC_COD[(f.get('cod_univ') or '', f.get('cod_titulo') or '')].append(f)
NC_CURSO = next((f['curso'] for f in NC['filas'] if f.get('curso')), '')
for u in UNIS:
    if u['pais'] != 'España': continue
    cu = u['extra'].get('cod', '')
    for c in u['carreras']:
        notas = [f['nota'] for cd in c.get('cods', []) for f in NC_COD.get((cu, cd), []) if f.get('nota')]
        if notas: c['nota'] = min(notas)
print('Notas de corte:', sum(1 for u in UNIS for c in u['carreras'] if c.get('nota')), 'grados con nota', NC_CURSO)

# --- imágenes de Wikimedia Commons (univ/data/imagenes.json, lo genera imagenes.py desde Wikidata)
IMG = cargar_json('imagenes.json') or {'u': {}, 'c': {}}
def _n(t):
    t = unicodedata.normalize('NFKD', t or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', ' ', t).strip()
def _dom(w):
    w = re.sub(r'^https?://', '', (w or '').lower()).split('/')[0]
    return re.sub(r'^www\d?\.', '', w)
ANCHOS_WM = (120, 250, 330, 500, 960, 1280, 1920)   # tamaños estándar de Wikimedia: salen de su caché (17/11/2026, auditoría final)


# Espejo propio (22/11/2026, pedido de Adrián): las fotos de Commons se guardan en nuestro servidor en AVIF
# (flujo «Universidades: fotos en nuestro servidor», univ/espejo.py); las que ya están se sirven desde allí.
ESPEJO = cargar_json('espejo.json') or {}
def commons(f, ancho=500, local=False):   # local=True usaría las copias en SiteGround (desactivado el 22/11/2026)
    if local and f and f in ESPEJO:
        return f'https://nexus.aurzane.com/universidades/img/{ESPEJO[f]}-{330 if ancho <= 330 else 960}.avif'
    ancho = min((a for a in ANCHOS_WM if a >= ancho), default=1920)
    return 'https://commons.wikimedia.org/wiki/Special:FilePath/' + urllib.parse.quote(f.replace(' ', '_')) + f'?width={ancho}' if f else ''
IMG_DOM, IMG_NOM = collections.defaultdict(dict), collections.defaultdict(dict)
GEN_UNIV = ['1541339907198-e08756dedf3f', '1562774053-701939374585', '1592280771190-3e2e4d571952', '1607237138185-eedd9c632b0b', '1576495199011-eb94736d05d6', '1606761568499-6d2451b23c66', '1427504494785-3a9ca7044f45']
GEN_INST = ['1580582932707-520aed937b7b', '1524178232363-1fb2b075b655', '1523240795612-9a054b0db644', '1541829070764-84a7d30dd3f3', '1517486808906-6ca8b3f04846', '1498243691581-b145c3f54a5a']
for iso, lst in IMG.get('u', {}).items():
    for nom, dom, foto, logo in lst:
        if dom: IMG_DOM[iso].setdefault(dom, (foto, logo))
        IMG_NOM[iso].setdefault(_n(nom), (foto, logo))
n_foto = n_ciudad = 0
for u in UNIS:
    iso = PAISES.get(u['pais'], ('',))[0]
    d = _dom(u['web'])
    hit = IMG_DOM[iso].get(d) or (IMG_DOM[iso].get(d.split('.', 1)[1]) if d.count('.') >= 2 else None) or IMG_NOM[iso].get(_n(u['nombre']))
    foto, logo = hit if hit else ('', '')
    u['foto_archivo'], u['foto_tipo'] = foto, 'u' if foto else ''
    fc = IMG.get('c', {}).get(iso, {}).get(_n(u['ciudad']))
    u['foto_ciudad'] = fc or ''  # para la cabecera de la ficha; en las tarjetas se usa foto propia o de ambiente para no repetir
    if logo and not u.get('logo'): u['logo'] = commons(logo, 120)
    n_foto += u['foto_tipo'] == 'u'; n_ciudad += u['foto_tipo'] == 'c'
    u['foto'] = commons(u['foto_archivo'])
    if not u['foto']:  # foto genérica de ambiente universitario (Unsplash, uso libre), estable por institución
        pool = GEN_INST if re.match(r'^(instituto|escuela|conservatorio|centro)', (u['tipo_ies'] or '') + ' ' + u['nombre'], re.I) and not re.match(r'^universi', u['nombre'], re.I) else GEN_UNIV
        u['foto'] = 'https://images.unsplash.com/photo-' + pool[int(hashlib.md5(u['nombre'].encode()).hexdigest(), 16) % len(pool)] + '?w=640&q=70&auto=format&fit=crop'
print('Imágenes:', n_foto, 'fotos propias,', n_ciudad, 'fotos de su ciudad')
for p, us in por_pais.items():
    usados = collections.Counter()
    for u in sorted(us, key=lambda x: (-x['n'], x['nombre'])):
        s = slug(u['nombre'])
        if usados[s]:
            s = slug(u['nombre'] + ' ' + (u['ciudad'] or u['region'] or str(usados[s] + 1)))
            while usados[s]: s = s + '-' + str(usados[s] + 1)
        usados[s] += 1
        u['slug'] = s
    us.sort(key=lambda x: x['nombre'].lower())

# Perú (23/12/2026): licenciamiento institucional MÁS RECIENTE de SUNEDU (datos abiertos del Perú, ODC-BY), que univ/nacionales.py
# baja cada mes (univ-nacionales.yml) y guarda en nacionales.json (fuentes.pe.lic, por código SUNEDU). Sustituye a la etiqueta del
# importador (corte anterior) y recalcula el estado oficial; la ficha muestra la fuente y la fecha de corte junto a la etiqueta.
_PEF = ((cargar_json('nacionales.json') or {}).get('fuentes') or {}).get('pe') or {}
if _PEF.get('lic') and _PEF.get('lic_corte'):
    _pe_c = collections.Counter()
    for u in UNIS:
        if u['pais'] != 'Perú': continue
        _t = _PEF['lic'].get(str(u['extra'].get('cod') or '').lstrip('0'))
        if not _t: _pe_c['sin código en el corte'] += 1; continue
        _pe_c['cambia' if _t != u['extra'].get('acreditacion') else 'igual'] += 1
        u['extra']['acreditacion'] = _t
        u['extra']['acreditacion_fuente'] = (_PEF.get('lic_url') or '', _PEF['lic_corte'], _PEF.get('lic_licencia') or '')
        u['estado'], u['estado_fuente'] = ('sin_licencia' if _t.startswith(('Licencia denegada', 'Sin licencia')) else 'licenciada'), 'SUNEDU'
    print('Perú, licenciamiento SUNEDU', _PEF['lic_corte'], dict(_pe_c))

# fuera de listados, cifras, buscador y sitemap: sin licencia (Perú), cerradas y copias vacías duplicadas (Argentina)
EXCLUIDAS = [u for u in UNIS if u.get('estado') in ('sin_licencia', 'cerrada', 'duplicada')]
_NOM_SLUG = {(u['pais'], _nrm(u['nombre'])): u['slug'] for u in UNIS}
for u in EXCLUIDAS:
    if u.get('dup_de'): u['dup_slug'] = u['dup_de']['slug']
    elif u.get('duplicada_de'): u['dup_slug'] = _NOM_SLUG.get((u['pais'], _nrm(u['duplicada_de'])), '')
# las cifras guardadas con la clave de la ficha duplicada pasan a la buena (nacionales.json, eter.json, Wikidata)
_DUP_CLAVES = {f'{slug(o["pais"])}/{o["slug"]}': f'{slug(o["pais"])}/{b["slug"]}' for b, o, _ in DUP_PARES}


def _unir_claves(d):
    for vieja, nueva in _DUP_CLAVES.items():
        if vieja in d:
            if nueva not in d: d[nueva] = d[vieja]
            del d[vieja]
    return d


_unir_claves(UINFO)
UNIS = [u for u in UNIS if u not in EXCLUIDAS]
for _u in UNIS: _u['nombre'] = re.sub(r'\s+[—–]\s+', ', ', _u['nombre'])   # 21/12/2026: sin rayas largas en los nombres que vienen así de la fuente
for p in list(por_pais):
    por_pais[p] = [u for u in por_pais[p] if u.get('estado') not in ('sin_licencia', 'cerrada', 'duplicada')]
print('Fichas con aviso, fuera de listados:', len(EXCLUIDAS))
# 23/12/2026 (informe de calidad): varios centros de una misma universidad comparten su web (griffith.edu.au: Griffith University,
# Griffith Asia Institute, Menzies Health Institute...) y el emparejamiento por dominio les daba a TODOS la investigación y el puesto de
# la universidad entera: datos que no son suyos y el mismo texto en varias fichas. Ahora esos datos solo salen en una ficha por
# institución de OpenAlex: la que más se parece a una universidad (sin «centre», «institute», «school of»... en el nombre y con
# «university» o «universidad»), con más carreras y el nombre más corto. Las demás se quedan sin esa sección hasta tener datos propios.
_rank_bruto = rank_de
_RK_DUENO = {}
_RX_SUB = re.compile(r'(?i)\b(centre|center|centro|institut|instituto|institute|research|school of|faculty|facultad|department|departamento|laborator|unit|clinic|hospital|museum|library|press|imprensa|arquivo|campus|sede)\b')
for _u in sorted(UNIS, key=lambda v: (bool(_RX_SUB.search(v['nombre'])), not re.search(r'(?i)univ', v['nombre']), -len(v['carreras'] or []), len(v['nombre']))):
    _r = _rank_bruto(_u)
    if _r: _RK_DUENO.setdefault((_u['pais'], _r[5] if len(_r) > 5 else id(_r)), (_u['nombre'], _u.get('web') or ''))


def rank_de(u):
    r = _rank_bruto(u)
    if not r: return r
    d = _RK_DUENO.get((u['pais'], r[5] if len(r) > 5 else id(r)))
    return r if d is None or d == (u['nombre'], u.get('web') or '') else None   # por nombre y web: las fichas en otros idiomas usan copias


PSLUG = {p: slug(p) for p in PAISES}
import ficha_es as _FES  # noqa: E402
_FES.limpiar_uinfo(globals())   # 23/12/2026: Wikidata/Wikipedia de una universidad repetida en sus centros (MRC Centre ↔ University of Exeter)
ORDEN_P = sorted(por_pais, key=lambda p: (-len(por_pais[p]), p))
TOTAL_U = len(UNIS)
TOTAL_C = sum(u['n'] for u in UNIS)   # opciones de estudio: cada carrera o posgrado en cada universidad cuenta una vez
OPC_TXT = 'opciones de estudio'
OPC_EXPL = 'Una opción de estudio es una carrera o un posgrado en una universidad concreta: Psicología en 300 universidades cuenta como 300 opciones.'


def nivel_pais(p):
    c = collections.Counter(u['nivel'] for u in por_pais[p])
    return 'programas' if c['programas'] >= max(1, len(por_pais[p]) * .5) else ('areas' if c['areas'] + c['programas'] >= len(por_pais[p]) * .4 else 'basico')


NIVEL_LBL = {'programas': 'Con todas sus carreras', 'areas': 'Con áreas y facultades', 'basico': 'Universidades principales'}

# ---------------------------------------------------------------- plantillas comunes
def bandera(iso, cls=''):
    return f'<img class="bandera {cls}" src="https://flagcdn.com/w40/{iso}.png" srcset="https://flagcdn.com/w80/{iso}.png 2x" alt="" width="28" height="21" loading="lazy">' if iso else ''


def iniciales(n):
    w = [x for x in re.sub(r'\(.*?\)', '', n).split() if len(x) > 2 and x.lower() not in {'de', 'del', 'la', 'las', 'los', 'y', 'en', 'para', 'the', 'of', 'and', 'for', 'und', 'der', 'di', 'du', 'des'}]
    return (''.join(x[0] for x in w[:2]) or n[:2]).upper()


# títulos y descripciones reescritos a partir de lo que la gente busca en Google (seo/seo.py, Search Console)
try: GSC_T = json.load(open(os.path.join(DATOS, 'gsc_titulos.json'), encoding='utf-8'))
except Exception: GSC_T = {}


# textos ampliados escritos por la IA para las fichas que la gente ve en Google (seo/seo.py)
try: FICHAS_IA = json.load(open(os.path.join(DATOS, 'fichas_ia.json'), encoding='utf-8'))
except Exception: FICHAS_IA = {}


from acceso import acceso as _acceso, ELEGIR as _ELEGIR


def bloque_auto(u, orden_g, grupos):
    """Texto propio de cada ficha a partir de sus datos y del sistema universitario de su país (sin datos inventados)."""
    p, n = u['pais'], u['n']
    lugar = ', '.join(x for x in [u['ciudad'], u['region']] if x) or p
    tipo = (u['tipo_txt'] or '').lower()
    ies = (u['tipo_ies'] or 'institución de educación superior').lower()
    palabra = 'grados' if p == 'España' else 'carreras'
    top = [g for g in orden_g if g and g not in ('Otras', 'Grado', 'Posgrado', 'Máster', 'Doctorado', 'Técnico y tecnológico superior', 'Tecnológico', 'Técnico')][:3]
    masc = re.match(r'(instituto|conservatorio|centro|colegio|seminario|campus)', ies) or 'college' in ies
    tipo_g = (re.sub(r'a$', 'o', tipo) if masc and tipo in ('pública', 'privada', 'cofinanciada') else tipo)
    intro = f'{u["nombre"]} es {"un" if masc else "una"} {ies}' + (f' {tipo_g}' if tipo_g and tipo_g != '-' else '') + f' con sede en {lugar}.'
    if n:
        intro += (f' En el catálogo de AURZANE figura{"n" if n > 1 else ""} {oferta(u)} de esta institución'
                  + ((f', sobre todo en las áreas de {", ".join(top[:-1])} y {top[-1]}' if len(top) > 1 else f', en el área de {top[0]}') if top else '') + '.')
        intro += f' Puedes buscar dentro de la lista por nombre o filtrar por área para ver todas las opciones.'
    else:
        intro += f' Todavía no tenemos su listado de {palabra}; puedes consultarlo en su web oficial.'
    if u['extra'].get('anio'): intro += f' Fue creada en {u["extra"]["anio"]}.'
    if u['extra'].get('en_linea'): intro += ' Ofrece estudios en línea, lo que permite estudiar sin mudarse a la ciudad.'
    acc = ''.join(f'<p>{e(x)}</p>' for x in _acceso(p))
    faq = [(f'¿{u["nombre"]} es pública o privada?', f'Según los datos oficiales que recogemos, es una institución {tipo}.' if tipo and tipo != '-' else 'No consta en nuestros datos; consúltalo en su web oficial.'),
           (f'¿Dónde está {u["nombre"]}?', f'Su sede está en {lugar}.' + (' También ofrece estudios en línea.' if u['extra'].get('en_linea') else '')),
           (f'¿Qué se puede estudiar en {u["nombre"]}?', (f'En nuestro catálogo tiene {oferta(u)}' + (f', con más oferta en {", ".join(top)}' if top and n > 1 else '') + '. La lista completa está más arriba.') if n else 'Consulta su oferta completa en su web oficial.'),
           (f'¿Cómo se entra a la universidad en {p}?', _acceso(p)[0])]
    faq_h = ''.join(f'<details class="faq"><summary>{e(q)}</summary><p>{e(r)}</p></details>' for q, r in faq)
    # Desplegables: el resumen se ve siempre; acceso, cómo elegir y preguntas, al pulsar (menos ruido visual, 02/12/2026)
    return (f'<section class="card guia-auto"><h2>Antes de elegir {e(u["nombre"])}</h2><p>{e(intro)}</p>'
            f'<details class="plegable"><summary>Cómo es el acceso a la universidad en {e(p)}</summary>{acc}</details>'
            f'<details class="plegable"><summary>Cómo elegir carrera</summary><p>{e(_ELEGIR)}</p></details>'
            f'<details class="plegable"><summary>Preguntas frecuentes</summary>{faq_h}</details></section>')


def bloque_ia(url):
    g = FICHAS_IA.get(url) or TEXTOS.get(url)
    if not g: return ''
    par = ''.join(f'<p>{e(x)}</p>' for x in g.get('parrafos', []))
    faq = ''.join(f'<details><summary>{e(f["p"])}</summary><p>{e(f["r"])}</p></details>' for f in g.get('faq', []))
    return (f'<section class="card guia-ia"><h2>{e(g.get("titulo") or "Guía para futuros estudiantes")}</h2>{par}'
            + (f'<h3>Preguntas frecuentes</h3>{faq}' if faq else '') + '<p class="sub" style="font-size:.85rem">Texto orientativo elaborado por AURZANE a partir de los datos de esta ficha. Confirma requisitos, plazos y precios en la web oficial de la institución.</p></section>')


def acortar(t, m=60):
    """Títulos de 60 caracteres como máximo (Google corta a partir de ~60): se quitan primero los sufijos «| …»,
    después los añadidos menos útiles y, si aún sobra, se corta por palabra sin dejar conectores al final."""
    if len(t) <= m: return t
    partes = t.split(' | ')
    while len(partes) > 1 and len(' | '.join(partes)) > m: partes.pop()
    t = ' | '.join(partes)
    for q in (', públicas y privadas', ', ciudad y web', ' y dónde están', ' instituciones'):
        if len(t) > m and q in t: t = t.replace(q, '' if q != ' instituciones' else ' centros')
    if len(t) > m: t = re.sub(r' y (sus )?[\d.]+ (carreras|grados)', '', t)
    if len(t) <= m: return t
    anio = ' (2026)' if t.endswith(' (2026)') else ''
    base = t[:-len(anio)] if anio else t
    pal = base[:m - len(anio) + 1].rsplit(' ', 1)[0]
    pal = re.sub(r'(\s+(y|de|del|la|las|el|los|en|a|e|o|u|sus|[\d.]+))+$', '', pal).rstrip(' ,:;-')
    return pal + anio


CIUDAD_PAISES = collections.defaultdict(set)


ES_CON_EN = set()   # fichas de España que tienen versión en inglés (univ/gen/en.py): se enlazan con hreflang
US_CON_EN = set()  # 20/12/2026: fichas de EE. UU. con versión en inglés (en.py, con datos del College Scorecard)
def _alt_en(canon):
    mu = re.match(re.escape(SITIO + BASE) + r'estados-unidos/([^/]+)/$', canon)
    if mu and mu.group(1) in US_CON_EN:
        en = f'{SITIO}/en/universities/united-states/{mu.group(1)}/'
        return f'<link rel="alternate" hreflang="es" href="{e(canon)}"><link rel="alternate" hreflang="en" href="{e(en)}"><link rel="alternate" hreflang="x-default" href="{e(en)}">'
    mi = re.match(re.escape(SITIO + BASE) + r'([^/]+)/([^/]+)/$', canon)
    if mi:
        _p = next((p for p, s_ in PSLUG.items() if s_ == mi.group(1)), None)
        x = INTL_ELEG.get((_p, mi.group(2))) if _p else None
        if x and not x[2]: return f'<link rel="alternate" hreflang="es" href="{e(canon)}"><link rel="alternate" hreflang="{x[0]}" href="{e(x[1])}"><link rel="alternate" hreflang="x-default" href="{e(canon)}">'
    m = re.match(re.escape(SITIO + BASE) + r'espana/([^/]+)/$', canon)
    en = (f'{SITIO}/en/universities/{m.group(1)}/' if m and m.group(1) in ES_CON_EN else (f'{SITIO}/en/universities/' if canon == SITIO + BASE + 'espana/' else ''))
    return (f'<link rel="alternate" hreflang="es" href="{e(canon)}"><link rel="alternate" hreflang="en" href="{e(en)}"><link rel="alternate" hreflang="x-default" href="{e(canon)}">') if en else ''
import intl as _intl   # 21/12/2026: fichas en portugués (Brasil) e inglés (Reino Unido, Irlanda, Australia, Nueva Zelanda, Canadá)
INTL_ELEG = _intl.elegibles(globals())
ES_CON_EN.update(u['slug'] for u in por_pais.get('España', []) if u['n'])
US_CON_EN.update(u['slug'] for u in por_pais.get('Estados Unidos', []) if SC.get(u['id']))


def cabeza(titulo_pag, desc, canon, og_img=None, jsonld=None, robots=None, precarga=None):
    _o = GSC_T.get(canon) or {}
    titulo_pag = _o.get('titulo') or titulo_pag; desc = _o.get('desc') or desc
    titulo_pag = acortar(titulo_pag)
    og_img = og_img or f'{SITIO}/universidades/og.jpg'
    return f'''<!DOCTYPE html>
<html lang="es" data-v="{V}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<script src="https://aurzane.com/aurzane-paleta.js"></script>
<title>{e(titulo_pag)}</title>
{f'<link rel="preload" as="image" href="{e(precarga)}" fetchpriority="high">' if precarga else ''}
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(canon)}">
{_alt_en(canon)}
{f'<meta name="robots" content="{robots}">' if robots else ''}
<meta property="og:title" content="{e(titulo_pag)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{e(canon)}">
<meta property="og:image" content="{e(og_img)}">
<meta property="og:locale" content="es_ES">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0b1030">
<script>(function(){{try{{if(localStorage.getItem('aurzane-tema')==='oscuro')document.documentElement.setAttribute('data-tema','oscuro');}}catch(e){{}}}})();</script>
{f'<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>' if jsonld else ''}
{FUENTES}
<link rel="stylesheet" href="{BASE}assets/univ.css?v={V}">
<meta name="google-adsense-account" content="{ADS}">
{script_ads(canon)}
</head>
<body>
<div class="utility"><div class="wrap"><div class="eco"><a href="https://aurzane.com/">AURZANE</a><a href="https://mind.aurzane.com/">MIND</a><a href="https://ovp.aurzane.com/">OVP</a><a class="activo" href="https://nexus.aurzane.com/">NEXUS</a><a href="https://live.aurzane.com/">LIVE</a><a href="https://learn.aurzane.com/">LEARN</a><a href="https://build.aurzane.com/">BUILD</a></div><button type="button" id="btnTema">🌓 Tema</button></div></div>
'''


def topbar(actual=''):
    def a(href, txt, k):
        return f'<a href="{href}"{" aria-current=page" if k == actual else ""}>{txt}</a>'
    return f'''<header class="topbar"><div class="wrap">
<a class="brand" href="https://nexus.aurzane.com/">AUR<span class="z">Z</span>ANE<small>/ NEXUS</small></a>
<button class="menu-btn" type="button" aria-expanded="false" aria-controls="topnav">☰ Menú</button>
<nav class="topnav" id="topnav" aria-label="Universidades">
{a(BASE, 'Universidades', 'inicio')}
{a(BASE + 'espana/', 'España', 'espana')}
{a(BASE + 'paises/', 'Países', 'paises')}
{a(BASE + 'notas-de-corte/', 'Notas de corte', 'nc')}
{a('/calculadora-nota-pau/', 'Nota PAU', 'pau')}
{a(BASE + 'mi-lista/', 'Mi lista <span class="lista-n" hidden>0</span>', 'lista')}
<a class="cuenta" href="https://aurzane.com/mi-aurzane.html">👤 Mi AURZANE</a>
</nav></div></header>
'''


def pie():
    return f'''<footer><div class="wrap"><span>© {HOY.year} AURZANE NEXUS · Catálogo de universidades</span><span><a href="https://nexus.aurzane.com/">NEXUS</a><a href="{BASE}">Universidades</a><a href="{BASE}acerca/">Fuentes y método</a><a href="{BASE}anunciate/">Destaca tu universidad</a><a href="https://aurzane.com/privacidad.html">Privacidad</a></span></div></footer>
<script src="{BASE}assets/univ.js?v={V}" defer></script>
</body></html>
'''


def escribir(ruta, contenido):
    p = os.path.join(SALIDA, ruta)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(contenido)


def migas(*partes):
    out = []
    for t, h in partes:
        out.append(f'<a href="{h}">{e(t)}</a>' if h else e(t))
    return '<p class="migas">' + '<span>/</span>'.join(out) + '</p>'


URLS = []  # (url, prioridad)

# ---------------------------------------------------------------- datos JSON
def datos():
    pidx = {p: i for i, p in enumerate(ORDEN_P)}
    ind = {'p': [[PSLUG[p], PAISES[p][0], p] for p in ORDEN_P], 'u': []}
    for p in ORDEN_P:
        for u in por_pais[p]:
            ind['u'].append([u['nombre'], pidx[p], u['slug'], u['ciudad'], u['tipo'], u['tipo_ies'], u['n'], 0, u['region']])
    escribir('datos/indice.json', json.dumps(ind, ensure_ascii=False, separators=(',', ':')))
    escribir('datos/webs.json', json.dumps([[PSLUG[p] + '/' + u['slug'], u['web']] for p in ORDEN_P for u in por_pais[p] if u['web']], ensure_ascii=False, separators=(',', ':')))
    for p in ORDEN_P:
        us = por_pais[p]
        areas = sorted({c['area'] for u in us for c in u['carreras'] if c['area']})
        ai = {a: i for i, a in enumerate(areas)}
        filas, carr = [], []
        for i, u in enumerate(us):
            ua = sorted({ai[c['area']] for c in u['carreras'] if c['area']})
            filas.append([u['slug'], u['nombre'], u['ciudad'], u['region'], u['tipo'], u['tipo_ies'], u['n'], u['nivel'], ua, u['extra'].get('acronimo', ''), u['logo'], u.get('foto', ''), (rank_de(u) or [0, 0, 0, 0, 0])[:5], 1 if patro(u) else 0])
            for c in u['carreras']:
                if u['nivel'] == 'programas':
                    carr.append([i, c['n'], ai.get(c['area'], -1)] + ([c['nota']] if c.get('nota') else []))   # 4.º valor: nota de corte (España)
        escribir(f'datos/{PSLUG[p]}.json', json.dumps({'pais': p, 'areas': areas, 'u': filas}, ensure_ascii=False, separators=(',', ':')))
        if carr:
            escribir(f'datos/{PSLUG[p]}-carreras.json', json.dumps({'c': carr}, ensure_ascii=False, separators=(',', ':')))


# ---------------------------------------------------------------- catálogo para las apps (30/11/2026)
# AURZANE Carreras lee el mismo catálogo que la web: un índice con versiones y un archivo por país (ISO) en
# nexus.aurzane.com/universidades/datos/app/. La app solo vuelve a bajar un país si cambió su versión.
# No incluye las instituciones sin licencia, cerradas ni duplicadas (EXCLUIDAS).
# EE. UU. por estados (02/12/2026): el país entero pesa ~17 MB; la app baja solo el estado que se elige.
ESTADOS_US = {'AL': 'Alabama', 'AK': 'Alaska', 'AZ': 'Arizona', 'AR': 'Arkansas', 'CA': 'California', 'CO': 'Colorado', 'CT': 'Connecticut',
              'DE': 'Delaware', 'DC': 'Distrito de Columbia', 'FL': 'Florida', 'GA': 'Georgia', 'HI': 'Hawái', 'ID': 'Idaho', 'IL': 'Illinois',
              'IN': 'Indiana', 'IA': 'Iowa', 'KS': 'Kansas', 'KY': 'Kentucky', 'LA': 'Luisiana', 'ME': 'Maine', 'MD': 'Maryland',
              'MA': 'Massachusetts', 'MI': 'Míchigan', 'MN': 'Minnesota', 'MS': 'Misisipi', 'MO': 'Misuri', 'MT': 'Montana', 'NE': 'Nebraska',
              'NV': 'Nevada', 'NH': 'Nuevo Hampshire', 'NJ': 'Nueva Jersey', 'NM': 'Nuevo México', 'NY': 'Nueva York', 'NC': 'Carolina del Norte',
              'ND': 'Dakota del Norte', 'OH': 'Ohio', 'OK': 'Oklahoma', 'OR': 'Oregón', 'PA': 'Pensilvania', 'PR': 'Puerto Rico',
              'RI': 'Rhode Island', 'SC': 'Carolina del Sur', 'SD': 'Dakota del Sur', 'TN': 'Tennessee', 'TX': 'Texas', 'UT': 'Utah',
              'VT': 'Vermont', 'VA': 'Virginia', 'WA': 'Washington', 'WV': 'Virginia Occidental', 'WI': 'Wisconsin', 'WY': 'Wyoming'}
_SC_EST = {k: (v.get('estado') or '').upper() for k, v in ((cargar_json('scorecard.json') or {}).get('universidades', {})).items()}


def estado_us(u):
    e = _SC_EST.get(u['id'], '')
    if e in ESTADOS_US: return e.lower()
    r = (u.get('region') or '').strip()
    if r.upper() in ESTADOS_US: return r.lower()
    return ''


# 07/12/2026: México y Brasil también se bajan en la app por estados (mx.json pesaba 7,5 MB y tardaba en abrir)
BR_UF = {'AC': 'Acre', 'AL': 'Alagoas', 'AP': 'Amapá', 'AM': 'Amazonas', 'BA': 'Bahia', 'CE': 'Ceará', 'DF': 'Distrito Federal', 'ES': 'Espírito Santo',
         'GO': 'Goiás', 'MA': 'Maranhão', 'MT': 'Mato Grosso', 'MS': 'Mato Grosso do Sul', 'MG': 'Minas Gerais', 'PA': 'Pará', 'PB': 'Paraíba', 'PR': 'Paraná',
         'PE': 'Pernambuco', 'PI': 'Piauí', 'RJ': 'Rio de Janeiro', 'RN': 'Rio Grande do Norte', 'RS': 'Rio Grande do Sul', 'RO': 'Rondônia', 'RR': 'Roraima',
         'SC': 'Santa Catarina', 'SP': 'São Paulo', 'SE': 'Sergipe', 'TO': 'Tocantins'}
POR_ESTADOS = ('us', 'mx', 'br')


def region_app(iso, u):
    """(id, nombre) de la región con la que se trocea el país en la app."""
    if iso == 'us':
        e = estado_us(u) or 'otros'
        return e, ESTADOS_US.get(e.upper(), 'Otros territorios')
    r = (u.get('region') or '').strip()
    if iso == 'br': r = BR_UF.get(r.upper(), r)
    if not r: return 'otros', 'Otras regiones'
    return re.sub(r'[^a-z0-9]+', '', unicodedata.normalize('NFKD', r.lower()).encode('ascii', 'ignore').decode())[:30] or 'otros', r


def apps_catalogo():
    paises = []
    # enlaces oficiales de admisión, precios y becas de cada universidad (univ/enlaces_uni.py, semanal)
    try: _ENL = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'enlaces_uni.json'), encoding='utf-8'))
    except Exception: _ENL = {}
    for p in ORDEN_P:
        iso = PAISES[p][0]
        if not iso: continue
        us = []
        for u in por_pais[p]:
            rk = rank_de(u) or []
            foto = u.get('foto') or ''
            us.append({
                'id': u['slug'], 'n': u['nombre'], 'ciudad': u['ciudad'], 'region': u['region'], 'tipo': u['tipo'], 'ies': u['tipo_ies'],
                'web': u['web'], 'logo': u.get('logo') or '', 'foto': foto,
                'credito': 'Wikimedia Commons' if u.get('foto_archivo') else ('Unsplash' if foto else ''),
                'ranking': rk[0] if rk else None, 'acreditacion': u['extra'].get('acreditacion', ''), 'estado': u.get('estado', ''),
                'anio': u['extra'].get('anio', ''), 'siglas': u['extra'].get('acronimo', ''),
                'nivel': u['nivel'], 'carreras': u['n'] - u.get('n_pos', 0), 'posgrados': u.get('n_pos', 0),
                'oferta': [[c['n'], c.get('grupo') or '', ambito(c), c.get('mod') or [], c.get('titulo') or '', c.get('cred') or '']
                           for c in u['carreras']] if u['nivel'] == 'programas' else [],
            })
            _e = {k: v for k, v in (_ENL.get(u['slug']) or {}).items() if k in ('a', 'p', 'b')}
            if _e: us[-1]['enl'] = _e
            _of = cifras_app(u, f'{PSLUG[p]}/{u["slug"]}')   # «En cifras oficiales» (23/12/2026), las mismas de la ficha web
            if _of: us[-1]['of'] = _of
        def _fu(xs):   # nombre, enlace, licencia y periodo de las fuentes que usa cada archivo
            return {k: FUENTES_APP[k] for k in sorted({x['of']['f'] for x in xs if x.get('of')} | ({'eter'} if any(x.get('of', {}).get('ea') for x in xs) else set())) if k in FUENTES_APP}
        cuerpo = json.dumps({'pais': p, 'iso': iso, 'u': us, 'fuentes': _fu(us)}, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
        version = hashlib.md5(cuerpo.encode()).hexdigest()[:10]
        escribir(f'datos/app/{iso}.json', cuerpo)
        entrada = {'iso': iso, 'nombre': p, 'slug': PSLUG[p], 'version': version, 'instituciones': len(us),
                   'opciones': sum(len(x['oferta']) or (x['carreras'] + x['posgrados']) for x in us)}
        if iso in POR_ESTADOS:
            # un archivo por estado (us-ct.json, mx-jalisco.json…); las que no tienen estado conocido van en «otros»
            grupos, nombres = collections.defaultdict(list), {}
            por_id = {u['slug']: u for u in por_pais[p]}
            for x in us:
                rid, rn = region_app(iso, por_id[x['id']])
                grupos[rid].append(x); nombres[rid] = rn
            regiones = []
            for e, xs in sorted(grupos.items(), key=lambda kv: (kv[0] == 'otros', nombres[kv[0]])):
                c = json.dumps({'pais': p, 'iso': f'{iso}-{e}', 'u': xs, 'fuentes': _fu(xs)}, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
                escribir(f'datos/app/{iso}-{e}.json', c)
                regiones.append({'id': e, 'nombre': nombres[e], 'version': hashlib.md5(c.encode()).hexdigest()[:10], 'instituciones': len(xs)})
            entrada['regiones'] = regiones
            # qué estado tiene cada universidad: para abrir favoritos y enlaces antiguos que solo dicen el país
            escribir(f'datos/app/{iso}-mapa.json', json.dumps({x['id']: e for e, xs in grupos.items() for x in xs}, ensure_ascii=False, separators=(',', ':'), sort_keys=True))
        paises.append(entrada)
    indice = {'generado': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
              'instituciones': TOTAL_U, 'opciones': TOTAL_C, 'paises': paises}
    escribir('datos/app/indice.json', json.dumps(indice, ensure_ascii=False, separators=(',', ':')))
    # las más prestigiosas del mundo (ranking por citas de OpenAlex) con foto propia: portada giratoria de Inicio
    top = []
    for p in ORDEN_P:
        iso = PAISES[p][0]
        for u in por_pais[p]:
            rk = rank_de(u) or []
            if rk and u.get('foto_archivo'):
                top.append({'iso': f'{iso}-{region_app(iso, u)[0]}' if iso in POR_ESTADOS else iso, 'pais': p, 'id': u['slug'], 'n': u['nombre'], 'ciudad': u['ciudad'], 'foto': commons(u['foto_archivo'], 1280),
                            'credito': 'Wikimedia Commons', 'logo': u.get('logo') or '', 'ranking': rk[0], 'carreras': u['n']})
    top.sort(key=lambda x: x['ranking'])
    escribir('datos/app/destacadas.json', json.dumps({'mundo': top[:30]}, ensure_ascii=False, separators=(',', ':')))
    print('Catálogo para apps:', len(paises), 'países')
    # Secciones «Pronto» de las apps (02/12/2026): una sección se activa sola cuando tiene página (url) y, si tiene
    # lista de contenidos (fuente), con su número real. Así «Pronto» desaparece en cuanto hay información.
    mods = {}
    try:
        conf = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'modulos.json'), encoding='utf-8'))
    except Exception:
        conf = {}
    for k, v in conf.items():
        if k.startswith('_') or not isinstance(v, dict): continue
        url, n = (v.get('url') or '').strip(), 0
        if url and (v.get('fuente') or '').strip():
            try:
                import urllib.request
                d = json.load(urllib.request.urlopen(urllib.request.Request(v['fuente'], headers={'User-Agent': 'Mozilla/5.0 AURZANE'}), timeout=20))
                n = len(d) if isinstance(d, list) else len(d.get('items') or d.get('lista') or [])
            except Exception as ex:
                print('Módulo', k, 'sin lista:', ex); n = 0
        elif url:
            n = 1
        mods[k] = {'n': n, 'url': url} if url and n else {'n': 0}
    escribir('datos/app/modulos.json', json.dumps(mods, ensure_ascii=False, separators=(',', ':')))
    # Mi plan de la app: pasos, documentos y calendario orientativo por país (univ/gen/acceso_app.json), 02/12/2026
    try:
        _acc = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'acceso_app.json'), encoding='utf-8'))
        # cada enlace oficial se comprueba al publicar: el que no responde no llega a la app (ni un enlace roto en Mi plan)
        import urllib.request as _ur
        def _vivo(u):
            for m in ('HEAD', 'GET'):
                try:
                    with _ur.urlopen(_ur.Request(u, method=m, headers={'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AURZANE'}), timeout=20) as r:
                        if r.status < 400: return True
                except _ur.HTTPError as _he:
                    if _he.code in (401, 403, 405, 412, 429, 503) and m == 'GET': return True   # protección antibots: la web funciona para personas
                except Exception: pass
            return False
        for _k, _v in _acc.items():
            if isinstance(_v, dict) and _v.get('enlaces'):
                _ok = [x for x in _v['enlaces'] if x.get('comprobar') is False or _vivo(x['url'])]   # comprobar:false = web oficial que bloquea a los servidores extranjeros
                for x in _v['enlaces']:
                    if x not in _ok: print('::warning::Mi plan', _k, 'enlace que no responde (se deja fuera):', x['url'])
                _v['enlaces'] = _ok
        # 07/12/2026: todos los países con buscador oficial de carreras lo tienen también en Mi plan de la app
        for _iso in BUSC:
            _b = buscadores(_iso)
            if not _b: continue
            _e = _acc.setdefault(_iso, {})
            _ya = {x['url'] for x in _e.get('enlaces', [])}
            _e['enlaces'] = _e.get('enlaces', []) + [{'t': n, 'url': u} for n, u in _b if u not in _ya]
        escribir('datos/app/acceso.json', json.dumps(_acc, ensure_ascii=False, separators=(',', ':')))
        # Becas de la app (07/12/2026): mismos enlaces comprobados; los que no responden no llegan
        _bec = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'becas_app.json'), encoding='utf-8'))
        _vistos = {}
        def _ok(x):
            if x['url'] not in _vistos: _vistos[x['url']] = _vivo(x['url'])
            if not _vistos[x['url']]: print('::warning::Becas: enlace que no responde (se deja fuera):', x['url'])
            return _vistos[x['url']]
        for _k, _v in _bec.items():
            if _k == '_nota': continue
            if isinstance(_v, list): _bec[_k] = [x for x in _v if _ok(x)]
            else: _bec[_k] = {g: [x for x in xs if _ok(x)] for g, xs in _v.items()}
        escribir('datos/app/becas.json', json.dumps(_bec, ensure_ascii=False, separators=(',', ':')))
    except Exception as ex:
        print('::warning::acceso_app.json:', ex)


# ---------------------------------------------------------------- tarjeta estática (SEO, antes del JS)
def hero_foto(archivo, tipo_txt):
    if not archivo: return '', ''
    estilo = f' style="--foto:url(\'{commons(archivo, 960)}\')"'
    credito = f'<a class="credito-foto" href="https://commons.wikimedia.org/wiki/File:{urllib.parse.quote(archivo.replace(" ", "_"))}" target="_blank" rel="noopener">📷 {e(tipo_txt)}: Wikimedia Commons</a>'
    return estilo, credito


def tarjeta(u):
    p = PSLUG[u['pais']]
    url = f'{BASE}{p}/{u["slug"]}/'
    tipo = f'<span class="etq {"pub" if u["tipo"] == "Pública" else "priv"}">{e(u["tipo"])}</span>' if u['tipo'] else ''
    lugar = ', '.join(x for x in [u['ciudad'], u['region']] if x) or u['pais']
    cnt = re.sub(r'^([\d.]+)', r'<b>\1</b>', oferta(u)) if u['n'] else 'Carreras en su web'
    foto = f'<div class="uc-foto"><img src="{e(u["foto"])}" alt="" loading="lazy" onerror="this.parentNode.classList.add(\'sin\');this.remove()"><span>{e(iniciales(u["nombre"]))}</span></div>' if u.get('foto') else f'<div class="uc-foto sin"><span>{e(iniciales(u["nombre"]))}</span></div>'
    if patro(u): tipo = '<span class="etq patro">Patrocinado</span>' + tipo
    return (f'<article class="uc{" uc-patro" if patro(u) else ""}">{foto}<div class="top"><span class="mono" aria-hidden="true">{e(iniciales(u["nombre"]))}</span><div style="min-width:0;flex:1"><h3><a href="{url}">{e(u["nombre"])}</a></h3>'
            f'<p class="lugar">📍 {e(lugar)}</p></div><button class="guardar" type="button" data-guardar data-id="{p}/{u["slug"]}" data-n="{e(u["nombre"])}" data-url="{url}" aria-pressed="false">☆</button></div>'
            f'<div class="etqs">{tipo}<span class="etq">{e(u["tipo_ies"])}</span></div><div class="pie"><span>{cnt}</span><span aria-hidden="true">→</span></div></article>')


def panel_listado(p, us, ciudad_fija='', titulo_res=''):
    pslug = PSLUG[p]
    tiene_carr = any(u['nivel'] == 'programas' for u in us)
    tiene_area = any(c['area'] for u in us for c in u['carreras'])
    regiones = len({u['region'] for u in us if u['region']}) > 1
    area_lbl = 'Rama de conocimiento' if p == 'España' else 'Área de estudio'
    ies = len({u['tipo_ies'] for u in us}) > 1
    lbl_q = 'Universidad, ciudad o carrera' if tiene_carr else 'Universidad o ciudad'
    estaticas = ''.join(tarjeta(u) for u in sorted(us, key=lambda x: (0 if patro(x) else 1, 0 if x['tipo_ies'].lower().startswith('universi') else 1, -x['n'], x['nombre']))[:36])
    return f'''<div class="wrap"><div class="app" id="listado" data-pais="{pslug}" data-ciudad="{e(ciudad_fija)}" {"data-carreras=1" if tiene_carr else ""}>
<aside class="filtros cerrado" aria-label="Filtros">
<h2>Filtrar <span><button type="button" id="limpiar">Quitar filtros</button><button type="button" id="togFiltros" aria-expanded="false" aria-controls="cuerpoF">Más filtros ▾</button></span></h2>
<div class="f"><label for="fQ">Buscar</label><input type="search" id="fQ" placeholder="{lbl_q}" autocomplete="off"></div>
<div class="cuerpo" id="cuerpoF">
{'' if not regiones or ciudad_fija else '<div class="f"><label for="fRegion">' + ('Comunidad autónoma' if p == 'España' else 'Región o provincia') + '</label><select id="fRegion"></select></div>'}
{'' if ciudad_fija else '<div class="f"><label for="fCiudad">Ciudad</label><select id="fCiudad"></select></div>'}
<div class="f"><span class="lbl">Tipo</span><div class="seg" id="fTipo" role="group" aria-label="Tipo de universidad"><button type="button" data-v="" aria-pressed="true">Todas</button><button type="button" data-v="Pública" aria-pressed="false">Pública</button><button type="button" data-v="Privada" aria-pressed="false">Privada</button></div></div>
{'<div class="f"><label for="fIes">Tipo de institución</label><select id="fIes"></select></div>' if ies else ''}
{f'<div class="f"><label for="fArea">{area_lbl}</label><select id="fArea"></select></div>' if tiene_area else ''}
{'<div class="f"><label class="chk"><input type="checkbox" id="fCon"> Solo con carreras publicadas</label></div>' if tiene_carr and any(not u["n"] for u in us) else ''}
</div>
</aside>
<div>
<div class="barra-res"><p id="nRes" aria-live="polite"><b>{fmt(len(us))}</b> instituciones</p><label><span class="vh">Ordenar</span><select id="fOrden"><option value="rel">Relevancia</option><option value="az">Nombre (A-Z)</option><option value="carr">Número de carreras</option></select></label></div>
<div class="activos" id="activos"></div>
<div class="coinc" id="coinc" hidden></div>
<div class="grid-u" id="grid">{estaticas}</div>
<div class="mas" id="mas"{" hidden" if len(us) <= 36 else ""}><button type="button" class="btn btn-osc">Ver más</button></div>
</div></div></div>'''


# ---------------------------------------------------------------- portada
def portada():
    desc = f'Buscador de universidades gratis: {mas(TOTAL_U)} universidades e institutos de {len(ORDEN_P)} países y {mas(TOTAL_C)} {OPC_TXT} entre carreras y posgrados. España completa con todos sus grados oficiales.'
    jl = {'@context': 'https://schema.org', '@type': 'WebSite', 'name': 'Universidades AURZANE NEXUS', 'url': SITIO + BASE,
          'potentialAction': {'@type': 'SearchAction', 'target': SITIO + BASE + '?q={search_term_string}', 'query-input': 'required name=search_term_string'}}
    atajos = ''.join(f'<a href="{BASE}{PSLUG[p]}/">{bandera(PAISES[p][0])}{e(p)}</a>' for p in ['España', 'Ecuador', 'México', 'Colombia', 'Argentina', 'Perú', 'Chile', 'Estados Unidos'] if p in por_pais)
    es = por_pais.get('España', [])
    es_n = sum(u['n'] for u in es)
    top_es = sorted(es, key=lambda u: -u['n'])[:6]
    cont = ''
    for cn in CONTINENTES:
        ps = [p for p in ORDEN_P if PAISES[p][1] == cn]
        if not ps: continue
        cont += f'<div class="continente" data-foto="campus universidad estudiantes {e(cn)}"><h3>{cn}</h3><div class="paises">' + ''.join(
            f'<a class="pais" href="{BASE}{PSLUG[p]}/">{bandera(PAISES[p][0], "g")}<span><b>{e(p)}</b><small>{fmt(len(por_pais[p]))} instituciones{" · " + fmt(sum(u["n"] for u in por_pais[p])) + " carreras" if nivel_pais(p) == "programas" else ""}</small></span><i class="nivel {nivel_pais(p)}" title="{NIVEL_LBL[nivel_pais(p)]}"></i></a>'
            for p in ps) + '</div></div>'
    h = cabeza('Buscador de universidades y carreras gratis | AURZANE NEXUS', desc, SITIO + BASE, jsonld=jl) + topbar('inicio') + f'''
<main>
<section class="hero" style="padding-bottom:56px"><div class="wrap">
<p class="migas"><a href="https://nexus.aurzane.com/">NEXUS</a><span>/</span>Universidades</p>
<h1>Encuentra tu <em>universidad</em> y tu carrera</h1>
<p class="lead">{mas(TOTAL_U).capitalize()} universidades e institutos de {len(ORDEN_P)} países, y {mas(TOTAL_C)} {OPC_TXT} (carreras y posgrados de cada una). España completa con todos sus grados oficiales, Ecuador con todas sus carreras y las universidades principales de toda Latinoamérica.</p>
<div class="busca"><label for="qGlobal" class="vh">Buscar universidad</label><svg class="lupa" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
<input type="search" id="qGlobal" data-buscador placeholder="Busca una universidad o una ciudad: Salamanca, Cuenca, UNAM…" autocomplete="off" role="combobox" aria-expanded="false" aria-controls="sugs" aria-autocomplete="list"><div class="sugs" id="sugs" role="listbox" hidden></div></div>
<div class="atajos">{atajos}</div>
<ul class="stats"><li><b>{aprox(TOTAL_U)}</b><span>instituciones</span></li><li title="{OPC_EXPL}"><b>{aprox(TOTAL_C)}</b><span>{OPC_TXT}</span></li><li><b>{len(ORDEN_P)}</b><span>países</span></li><li><b>{fmt(len(es))}</b><span>universidades en España</span></li></ul><p class="sub" style="margin-top:10px;font-size:.9rem">{OPC_EXPL}</p>
</div></section>

<div class="wrap">
<section class="bloque"><div class="espana">
<div><span class="pre" style="color:var(--accent-text);background:var(--surface-2);border-color:var(--border)">{bandera('es')} Nuevo · España completa</span>
<h3>Todas las universidades de España y sus {fmt(es_n)} grados oficiales</h3>
<p>Datos del Registro de Universidades, Centros y Títulos (RUCT) del Ministerio. Filtra por comunidad autónoma, rama, ciudad o tipo, y calcula si te llega la nota.</p>
<a class="btn btn-osc" href="{BASE}espana/">Ver universidades de España</a> <a class="btn btn-borde" href="/calculadora-nota-pau/" style="color:var(--accent-text)">🧮 Calcular mi nota PAU</a></div>
<ul>{''.join(f'<li><a href="{BASE}espana/{u["slug"]}/">{e(u["nombre"])}<small>{e(u["ciudad"])} · {fmt(u["n"])} grados</small></a></li>' for u in top_es)}</ul>
</div></section>

<section class="bloque" id="paises"><h2 class="t">Universidades por país</h2>
<p class="sub">Elige un país para ver todas sus instituciones con filtros por ciudad, tipo y carrera.</p>
<p class="leyenda"><span><i class="nivel programas"></i>Con todas sus carreras</span><span><i class="nivel areas"></i>Con áreas y facultades</span><span><i class="nivel basico"></i>Universidades principales</span></p>
{cont}
</section>

<section class="bloque"><h2 class="t">Antes de elegir universidad</h2><p class="sub">Herramientas gratuitas de AURZANE para decidir mejor.</p>
<div class="tres">
<a class="scard" href="{BASE}notas-de-corte/" style="background:linear-gradient(135deg,#3a50c4,#0f1538)"><span class="e">📊</span><b>Notas de corte 2025-2026</b><span>La nota oficial de cada carrera en cada universidad pública, ordenada.</span></a>
<a class="scard" href="/calculadora-nota-pau/" style="background:linear-gradient(135deg,#2b3fb8,#0b1030)"><span class="e">🧮</span><b>Calculadora de nota PAU</b><span>Tu nota de acceso y de admisión sobre 14, y si te llega para tu carrera.</span></a>
<a class="scard" href="https://ovp.aurzane.com/" style="background:linear-gradient(135deg,#2b3fb8,#8b7bff)"><span class="e">🧭</span><b>Test vocacional gratis</b><span>Seis instrumentos y un informe con las carreras que encajan contigo.</span></a>
<a class="scard" href="https://mind.aurzane.com/test-de-personalidad/" style="background:linear-gradient(135deg,#ff7a45,#a35be0)"><span class="e">🧠</span><b>Test de personalidad</b><span>Descubre tu perfil entre 11 y las carreras afines a él.</span></a>
</div></section>

<section class="bloque" style="max-width:800px"><h2 class="t">Preguntas frecuentes</h2>
<details class="faq"><summary>¿De dónde salen los datos?</summary><p>España viene del Registro de Universidades, Centros y Títulos (RUCT) del Ministerio de Ciencia, Innovación y Universidades. Ecuador, del registro oficial de la SENESCYT. Estados Unidos, del College Scorecard del Departamento de Educación. Colombia, del SNIES del Ministerio de Educación Nacional. Chile, de la oferta definitiva de programas del Proceso de Admisión del DEMRE (datos abiertos del Ministerio de Educación, licencia CC BY). Perú, de SUNEDU. Brasil, del Censo da Educação Superior del INEP. El resto, de las fuentes oficiales de cada país y de las webs de cada universidad. Más detalles en <a href="{BASE}acerca/">fuentes y método</a>.</p></details>
<details class="faq"><summary>¿Por qué algunas universidades no tienen carreras?</summary><p>En algunos países solo publicamos las universidades principales o sus áreas y facultades. En esos casos te enlazamos a su web oficial, donde está su oferta completa.</p></details>
<details class="faq"><summary>¿Puedo comparar universidades?</summary><p>Sí. Usa el <a href="{BASE}comparar/">comparador</a> para ver hasta tres lado a lado, con las carreras que tienen en común y su nota de corte en España. También puedes pulsar ☆ para guardarlas en <a href="{BASE}mi-lista/">Mi lista</a>.</p></details>
<details class="faq"><summary>He visto un dato que no es correcto</summary><p>Pulsa «Reportar un error» en la ficha de la universidad, o el botón ⚑ que tienes en cualquier página, y lo revisamos. Cada ficha indica su fuente.</p></details>
</section>
</div></main>
''' + pie()
    escribir('index.html', h)
    URLS.append((SITIO + BASE, '1.0'))


# ---------------------------------------------------------------- índice de países
def paises():
    filas = ''
    for cn in CONTINENTES:
        ps = [p for p in ORDEN_P if PAISES[p][1] == cn]
        if not ps: continue
        filas += f'<div class="continente"><h3>{cn}</h3><div class="paises">' + ''.join(
            f'<a class="pais" href="{BASE}{PSLUG[p]}/">{bandera(PAISES[p][0], "g")}<span><b>{e(p)}</b><small>{fmt(len(por_pais[p]))} instituciones · {NIVEL_LBL[nivel_pais(p)].lower()}</small></span><i class="nivel {nivel_pais(p)}"></i></a>' for p in ps) + '</div></div>'
    h = cabeza(f'Universidades por país: {len(ORDEN_P)} países | AURZANE NEXUS', f'Universidades de {len(ORDEN_P)} países organizadas por continente: España, Latinoamérica, Europa, Estados Unidos, Asia y más.', SITIO + BASE + 'paises/') + topbar('paises') + f'''
<main><section class="hero" style="padding-bottom:40px"><div class="wrap">{migas(("NEXUS", "https://nexus.aurzane.com/"), ("Universidades", BASE), ("Países", ""))}
<h1>Universidades por <em>país</em></h1><p class="lead">{len(ORDEN_P)} países y {mas(TOTAL_U)} instituciones.</p></div></section>
<div class="wrap"><section class="bloque"><p class="leyenda"><span><i class="nivel programas"></i>Con todas sus carreras</span><span><i class="nivel areas"></i>Con áreas y facultades</span><span><i class="nivel basico"></i>Universidades principales</span></p>{filas}</section></div></main>''' + pie()
    escribir('paises/index.html', h)
    URLS.append((SITIO + BASE + 'paises/', '0.7'))


# ---------------------------------------------------------------- página de país
def pagina_pais(p):
    us = por_pais[p]
    iso = PAISES[p][0]
    nc = sum(u['n'] for u in us)
    npub = sum(1 for u in us if u['tipo'] == 'Pública')
    ciudades = collections.Counter(u['ciudad'] for u in us if u['ciudad'])
    nivel = nivel_pais(p)
    if p == 'España':
        tit = f'Universidades de España: las {len(us)} universidades y {mas(nc)} grados | AURZANE NEXUS'
        lead = f'Las {len(us)} universidades del sistema universitario español con {mas(nc)} grados oficiales vigentes, según el Registro de Universidades, Centros y Títulos (RUCT). Filtra por comunidad autónoma, rama, ciudad o tipo.'
    elif nivel == 'basico':
        nombres = [u['nombre'] for u in us[:3]]
        tit = next(t for t in (f'Universidades en {p}: ranking y cómo estudiar allí (2026)', f'Universidades en {p}: ranking y cómo estudiar allí', f'Universidades en {p}: las {len(us)} principales (2026)', f'Universidades en {p}') if len(t) <= 60 or t == f'Universidades en {p}')
        lead = f'Las {len(us)} universidades principales de {p}' + (f', como {", ".join(nombres[:-1])} y {nombres[-1]}' if len(nombres) > 1 else '') + '. Consulta su ciudad, si son públicas o privadas y su web oficial para estudiar en ' + p + '.'
    else:
        tit = next(t for t in (f'Universidades en {p}: ranking, carreras y cómo estudiar allí', f'Universidades en {p}: ranking y carreras', f'Universidades en {p}') if len(t) <= 60 or t == f'Universidades en {p}')
        lead = f'{mas(len(us))[:1].upper() + mas(len(us))[1:]} universidades e institutos de educación superior en {p}' + (f', con {mas(nc)} {OPC_TXT} entre carreras y posgrados.' if nivel == 'programas' else '.') + ' Filtra por ciudad, tipo y área.'
    jl = {'@context': 'https://schema.org', '@type': 'ItemList', 'name': f'Universidades de {p}', 'numberOfItems': len(us),
          'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'url': f'{SITIO}{BASE}{PSLUG[p]}/{u["slug"]}/', 'name': u['nombre']} for i, u in enumerate(sorted(us, key=lambda x: -x['n'])[:50])]}
    top_c = [c for c, n in ciudades.most_common(12) if n >= 2]
    ciudades_html = ''
    if top_c and p not in ('Estados Unidos',):
        ciudades_html = '<section class="bloque"><h2 class="t">Universidades por ciudad</h2><div class="paises">' + ''.join(
            (lambda fc: f'<a class="pais ciudad{" con-foto" if fc else ""}" href="{BASE}{PSLUG[p]}/ciudad/{slug(c)}/"' + (f' style="--foto:url(\'{commons(fc, 500)}\')"' if fc else '') + f'><span><b>{e(c)}</b><small>{ciudades[c]} instituciones</small></span></a>')(IMG.get('c', {}).get(PAISES[p][0], {}).get(_n(c))) for c in top_c) + '</div></section>'
    todas = ''
    if len(us) <= 600:
        todas = '<details class="todas"><summary>Todas las instituciones de ' + e(p) + ' (A-Z)</summary><ul>' + ''.join(f'<li><a href="{BASE}{PSLUG[p]}/{u["slug"]}/">{e(u["nombre"])}</a></li>' for u in us) + '</ul></details>'
    pau = '<a class="btn btn-luz" href="/calculadora-nota-pau/">🧮 ¿Te llega la nota? Calcúlala</a>' if p == 'España' else ''
    h = cabeza(tit, lead, f'{SITIO}{BASE}{PSLUG[p]}/', jsonld=jl) + topbar('espana' if p == 'España' else 'paises') + f'''
<main><section class="hero" style="padding-bottom:40px"><div class="wrap">{migas(("NEXUS", "https://nexus.aurzane.com/"), ("Universidades", BASE), (p, ""))}
<h1>{bandera(iso, "g")} Universidades {"de" if p in ("España",) else "en"} <em>{e(p)}</em></h1>
<p class="lead">{e(lead)}</p>
<ul class="stats"><li><b>{aprox(len(us))}</b><span>instituciones</span></li>{f"<li title='{OPC_EXPL}'><b>{aprox(nc)}</b><span>{'grados' if p == 'España' else OPC_TXT}</span></li>" if nc else ""}<li><b>{fmt(npub)}</b><span>públicas</span></li><li><b>{fmt(len(us) - npub)}</b><span>privadas</span></li></ul>
{f'<div class="acc">{pau}</div>' if pau else ''}
</div></section>
{panel_listado(p, us)}
<div class="wrap">{ciudades_html}{todas}
{_CTX.pais_es(globals(), p, us)}{estudiar_en(p, us)}
<section class="card guia-auto" style="margin-top:24px"><h2>Cómo es el acceso a la universidad en {e(p)}</h2>{''.join('<p>' + e(x) + '</p>' for x in _acceso(p))}<h3>Cómo elegir universidad y carrera</h3><p>{e(_ELEGIR)}</p></section>
<p class="fuente">{fuente_pais(p)}</p></div>
</main>''' + pie()
    escribir(f'{PSLUG[p]}/index.html', h)
    URLS.append((f'{SITIO}{BASE}{PSLUG[p]}/', '0.9' if p in ('España', 'Ecuador') else '0.8'))
    if p not in ('Estados Unidos',):
        for c in [c for c, n in ciudades.items() if n >= 2]:
            pagina_ciudad(p, c, [u for u in us if u['ciudad'] == c])


def estudiar_en(p, us):
    """Estudiar en [país]: lo esencial con datos reales (auditoría final, punto 44): idiomas, moneda, capital,
    las universidades mejor situadas en el ranking mundial abierto y los siguientes pasos dentro de AURZANE."""
    iso = PAISES[p][0].lower(); pi = PINFO.get(iso) or {}
    rk = sorted(((rank_de(u), u) for u in us if rank_de(u)), key=lambda x: x[0][0])[:5]
    filas = []
    if pi.get('idiomas'): filas.append(('Idiomas oficiales', ', '.join(pi['idiomas'])))
    if pi.get('moneda'): filas.append(('Moneda', ', '.join(pi['moneda'])))
    if pi.get('capital'): filas.append(('Capital', pi['capital']))
    npub = sum(1 for u in us if u['tipo'] == 'Pública')
    filas.append(('En el catálogo', f'{fmt(len(us))} instituciones, {fmt(npub)} públicas'))
    datos_h = '<dl class="datos">' + ''.join(f'<dt>{e(a)}</dt><dd>{e(b)}</dd>' for a, b in filas) + '</dl>'
    top = ''
    if rk:
        top = ('<h3>Las mejor situadas en el ranking mundial</h3><ol class="top-rank">' + ''.join(
            f'<li><a href="{BASE}{PSLUG[p]}/{u["slug"]}/">{e(u["nombre"])}</a> <small>n.º {fmt(r[0])} del mundo</small></li>' for r, u in rk) +
            f'</ol><p class="sub">Ranking abierto por citas científicas (OpenAlex). <a href="{BASE}acerca/#ranking">Cómo se calcula</a>.</p>')
    bus = buscadores(iso)
    if bus:
        top += (f'<h3>Buscador oficial de carreras de {e(p)}</h3><p class="sub">' + ('Aquí aún no tenemos el listado de carreras de cada universidad: ' if nivel_pais(p) != 'programas' else '')
                + 'el buscador oficial del país tiene todas las carreras, requisitos y plazos.</p><p class="buscadores">' + ''.join(
                f'<a class="btn btn-claro" href="{e(u)}" target="_blank" rel="noopener">{e(n)}</a> ' for n, u in bus) + '</p>')
    pasos = (f'<p class="pasos"><a class="btn btn-luz" href="https://ovp.aurzane.com/">Haz el test vocacional gratis</a> '
             f'<a class="btn btn-claro" href="{BASE}comparar/">Compara universidades</a></p>')
    return f'<section class="card estudiar-en" style="margin-top:24px"><h2>Estudiar en {e(p)}: lo esencial</h2>{datos_h}{top}{pasos}</section>' + esim(p)


# eSIM de viaje de Simbye (Awin 107814, código propio AURZANE15, 24/11/2026): para quien se va a estudiar fuera.
SIMBYE_ES = {'es': 'esim-spain', 'gb': 'uk-data-esim', 'de': 'esim-germany', 'fr': 'esim-france', 'it': 'esim-italy', 'ca': 'esim-canada', 'au': 'esim-australia', 'us': 'usa-data-esim'}


def esim(p):
    iso = PAISES[p][0].lower()
    destino = f'https://simbye.com/es/products/{SIMBYE_ES[iso]}' if iso in SIMBYE_ES else 'https://simbye.com/es'
    url = 'https://www.awin1.com/cread.php?' + urllib.parse.urlencode({'awinmid': 107814, 'awinaffid': 3149553, 'clickref': 'nexus-' + PSLUG[p], 'ued': destino})
    con_art = {'Reino Unido': 'el Reino Unido', 'Países Bajos': 'los Países Bajos', 'Emiratos Árabes Unidos': 'los Emiratos Árabes Unidos'}.get(p, p)
    a_p = ('al ' + con_art[3:]) if con_art.startswith('el ') else ('a ' + con_art)
    return (f'<aside class="card esim" aria-label="Recomendado"><a class="esim-img" href="{e(url)}" rel="sponsored noopener" target="_blank">'
            f'<img src="{BASE}assets/simbye-horizontal.webp" width="900" height="471" loading="lazy" alt="eSIM de viaje Simbye"></a>'
            f'<div class="esim-txt"><small class="esim-tag">Recomendado</small><h2>Llega {e(a_p)} con internet desde el primer minuto</h2>'
            f'<p>Con una eSIM de Simbye tienes datos móviles al aterrizar, sin buscar tarjetas en el aeropuerto ni pagar roaming. Se activa desde el móvil y sirve en más de 190 países.</p>'
            f'<p class="esim-cod">Código <b>AURZANE15</b>: 15&nbsp;% de descuento</p>'
            f'<a class="btn btn-luz" href="{e(url)}" rel="sponsored noopener" target="_blank">Ver la eSIM para {e(con_art)}</a></div></aside>')



# Buscadores oficiales de carreras por país (07/12/2026): solo los que responden (univ/comprobar_buscadores.py)
BUSC = (cargar_json('buscadores.json') or {}).get('paises', {})
BUSC_EST = cargar_json('buscadores_estado.json') or {}


def buscadores(iso):
    return [(n, u) for n, u in BUSC.get(iso, []) if not BUSC_EST or BUSC_EST.get(u) in range(200, 400) or BUSC_EST.get(u) in (401, 403, 405, 412, 429, 503)]   # 403/412/503: protección antibots, la web funciona para personas


CL_SIN_FUENTE = ('Nombre y tipo oficiales de la institución. Esta institución no admite por el Sistema de Acceso (PAES) y todavía no hay '
                 'una fuente oficial de sus carreras que permita reutilizarla en esta web; consulta su oferta en su web oficial.')


def fuente_pais(p):
    if p == 'España': return 'Fuente: Registro de Universidades, Centros y Títulos (RUCT), Ministerio de Ciencia, Innovación y Universidades. Solo grados oficiales vigentes. Actualizado: ' + HOY.strftime('%d/%m/%Y') + '.'
    if p == 'Ecuador': return 'Fuente: registro oficial de carreras vigentes de la SENESCYT. Los nombres de las carreras aparecen tal como figuran en el registro.'
    if p == 'Estados Unidos': return 'Fuente: College Scorecard, Departamento de Educación de EE. UU. Los nombres de los programas aparecen en inglés, como en la fuente oficial.'
    if p in OFICIAL: return f'Fuente: {OFICIAL[p]["fuente"]}. {OFICIAL[p].get("nota", "")} Se actualiza cada mes.'
    if nivel_pais(p) == 'basico': return 'Selección de las universidades principales del país. Consulta la web oficial de cada una para ver su oferta completa.'
    return 'Fuentes oficiales del país y webs de cada institución. En algunas universidades mostramos áreas o facultades en lugar del listado completo de carreras.'


def _pob(n):
    if n >= 1_000_000:
        m = f'{n / 1_000_000:.1f}'.replace('.', ',').replace(',0', '')
        return m + (' millón de habitantes' if m == '1' else ' millones de habitantes')
    return ('más de ' + fmt(n // 1000 * 1000) if n >= 1000 else fmt(n)) + ' habitantes'


def vivir_en(p, c, iso):
    """Vivir en [ciudad]: datos abiertos con su fuente (24/11/2026). Sin datos, no sale nada."""
    x = (CIU.get(iso.lower()) or {}).get(_n(c)) or {}
    if x.get('pop') is not None and (x['pop'] < 1000 or x['pop'] > 25000000): x = {}   # 23/12/2026: Milano con 20 habitantes, São Paulo con 46 millones (el estado): era otro lugar
    pre = CIU.get('_precios') or {}
    filas = []
    if x.get('pop'): filas.append(('Población', _pob(x['pop'])))
    if x.get('alt') is not None and x.get('q'): filas.append(('Altitud', f'{fmt(x["alt"])} m sobre el nivel del mar'))
    coste = ''
    if iso.lower() != 'es' and pre.get(iso.lower()) and pre.get('es'):
        v, anio = pre[iso.lower()]; r = v / pre['es'][0]; d = round((r - 1) * 100)
        en_p = {'Reino Unido': 'el Reino Unido', 'Países Bajos': 'los Países Bajos', 'Emiratos Árabes Unidos': 'los Emiratos Árabes Unidos', 'Estados Unidos': 'Estados Unidos'}.get(p, p)
        if abs(d) < 5: coste = f'Según el Banco Mundial ({anio}), los precios en {en_p} son, de media, parecidos a los de España.'
        else: coste = f'Según el Banco Mundial ({anio}), los precios en {en_p} son, de media, un {abs(d)} % {"más altos" if d > 0 else "más bajos"} que en España.'
        coste += ' Es una media del país: en las ciudades grandes el alquiler suele costar más.'
    if not (filas or x.get('txt_es') or coste): return ''
    txt = f'<p>{e(x["txt_es"])}</p>' if x.get('txt_es') else ''
    mapa = (f'<a class="btn btn-luz" href="https://www.openstreetmap.org/?mlat={x["lat"]}&amp;mlon={x["lon"]}#map=12/{x["lat"]}/{x["lon"]}" target="_blank" rel="noopener">Ver {e(c)} en el mapa</a>'
            if x.get('lat') else '')
    leer = ' · '.join(f'<a href="https://{l}.wikipedia.org/wiki/{urllib.parse.quote(x["wiki_" + l].replace(" ", "_"))}" hreflang="{l}" lang="{l}" target="_blank" rel="noopener">{n}</a>'
                      for l, n in (('es', 'Español'), ('en', 'English'), ('pt', 'Português'), ('fr', 'Français')) if x.get('wiki_' + l))
    datos_h = '<dl class="datos">' + ''.join(f'<dt>{e(a)}</dt><dd>{e(b)}</dd>' for a, b in filas) + '</dl>' if filas else ''
    fuente = ('Fuentes: ' + ', '.join(z for z in ('Wikidata' if x.get('q') else '', 'Wikipedia (CC BY-SA)' if x.get('txt_es') else '', 'Banco Mundial' if coste else '') if z) + '.')
    return (f'<section class="card vivir-en" style="margin-top:28px"><h2>Vivir y estudiar en {e(c)}</h2>{txt}{datos_h}'
            + (f'<h3>Coste de vida</h3><p>{e(coste)}</p>' if coste else '')
            + (f'<p class="pasos">{mapa}</p>' if mapa else '')
            + (f'<p class="sub">Leer más sobre {e(c)}: {leer}</p>' if leer else '')
            + f'<p class="sub">{fuente}</p></section>')


_INV_PAIS = {}


def _inv_pais(pais):
    """Media de su país (instituciones con datos de OpenAlex): peso de cada área y volumen de publicaciones de 5 años, para comparar."""
    if pais in _INV_PAIS: return _INV_PAIS[pais]
    vistos, pesos, vols = set(), collections.defaultdict(list), []
    for v in UNIS:
        if v.get('pais') != pais: continue
        r = rank_de(v); iid = r[5] if r and len(r) > 5 else None
        x = INVEST.get(iid) if iid else None
        if not x or iid in vistos: continue
        vistos.add(iid)
        d = dict(x.get('campos') or [])
        for c in set(c for c, _ in x.get('campos') or []): pesos[c].append(d.get(c, 0))
        vols.append((sum(a[1] for a in x.get('anos') or []), iid))
    n = len(vistos)
    media = {c: sum(l) / n for c, l in pesos.items()} if n else {}
    vols.sort(reverse=True)
    _INV_PAIS[pais] = (n, media, {iid: k + 1 for k, (_, iid) in enumerate(vols)})
    return _INV_PAIS[pais]


def _frase_peso(v, area):
    if v >= 80: return f'Casi todas sus publicaciones son de {area} ({v} %).'
    if v >= 60: return f'La mayoría de sus publicaciones son de {area} ({v} %).'
    if v >= 45: return f'Cerca de la mitad de sus publicaciones son de {area} ({v} %).'
    if v >= 30: return f'Aproximadamente una de cada tres de sus publicaciones es de {area} ({v} %).'
    if v >= 22: return f'Aproximadamente una de cada cuatro de sus publicaciones es de {area} ({v} %).'
    return f'Su área con más trabajos es {area}, con un {v} %, en un reparto muy variado.'


def bloque_cifras(u, clave=''):
    """Cifras oficiales del censo de la institución (21/12/2026; Brasil, INEP): matriculados, ingresantes, titulados, plazas, candidatos por
    plaza y los cursos con más estudiantes. Son datos propios de cada institución: lo que más la distingue de otras parecidas."""
    c = u.get('cifras') or {}
    if not c or not c.get('matriculas'): return ''
    if clave in NAC:   # 23/12/2026: las cifras de la institución ya salen en «en cifras oficiales»; aquí solo las carreras con más estudiantes
        top = sorted([x for x in u.get('carreras') or [] if x.get('mat')], key=lambda x: -x['mat'])[:6]
        if len(top) < 2: return ''
        _top = top[0]['mat']; _tot = c['matriculas']
        return (f'<section class="card investigacion cifras-censo"><h2>{"Los cursos" if u.get("pais") == "Brasil" else "Las carreras"} con más estudiantes</h2>'
                + (f'<p>Su programa más grande reúne al {round(_top / _tot * 100)} % de sus estudiantes.</p>' if _tot else '') + '<ul class="inv-campos">' + ''.join(
                    f'<li><span>{e(x["n"])}</span><b>{fmt(x["mat"])}</b><i style="--v:{max(4, round(x["mat"] / _top * 100))}%"></i></li>' for x in top) + '</ul>'
                f'<p class="sub">Fuente: {e(u.get("fuente") or "censo oficial")}.</p></section>')
    filas = [('Estudiantes matriculados', c['matriculas']), ('Nuevos estudiantes en el último año', c.get('ingressantes')),
             ('Titulados en el último año', c.get('concluintes')), ('Plazas ofrecidas', c.get('vagas')), ('Inscripciones recibidas', c.get('inscritos'))]
    dl = ''.join(f'<div><dt>{a}</dt><dd>{fmt(b)}</dd></div>' for a, b in filas if b)
    frases = [f'Según {"el anuario oficial de la ANUIES" if u["pais"] == "México" else "el último censo oficial"}, {e(u["nombre"])} tiene {fmt(c["matriculas"])} estudiantes matriculados'
              + (f' en {fmt(len([x for x in u.get("carreras") or [] if x.get("mat")]))} programas.' if u.get('carreras') else '.')]
    _tot = c['matriculas']; _top = max((x.get('mat') or 0 for x in u.get('carreras') or []), default=0)
    if _top and _tot: frases.append(f'Su programa más grande reúne al {round(_top / _tot * 100)} % de sus estudiantes.')
    if c.get('vagas') and c.get('inscritos'):
        r = c['inscritos'] / c['vagas']
        frases.append(f'Recibió {fmt(c["inscritos"])} inscripciones para {fmt(c["vagas"])} plazas: unas {str(round(r, 1)).replace(".", ",")} por plaza, '
                      + ('así que entrar es muy competido.' if r >= 5 else 'una competencia media.' if r >= 1.5 else 'por lo que suele haber plazas libres.'))
    if c.get('concluintes') and c.get('matriculas'):
        frases.append(f'Cada año se titulan unos {fmt(c["concluintes"])} estudiantes.')
    top = sorted([x for x in u.get('carreras') or [] if x.get('mat')], key=lambda x: -x['mat'])[:6]
    lista = (f'<h3 style="margin-top:16px">{"Los cursos" if u.get("pais") == "Brasil" else "Las carreras"} con más estudiantes</h3><ul class="inv-campos">' + ''.join(
        f'<li><span>{e(x["n"])}</span><b>{fmt(x["mat"])}</b><i style="--v:{max(4, round(x["mat"] / top[0]["mat"] * 100))}%"></i></li>' for x in top) + '</ul>') if len(top) >= 2 else ''
    return (f'<section class="card investigacion cifras-censo"><h2>{e(u["nombre"])} en cifras</h2><p>{" ".join(frases)}</p><dl class="datos">{dl}</dl>{lista}'
            f'<p class="sub">Fuente: {e(u.get("fuente") or "censo oficial")}.</p></section>')


# --- Europa: cifras oficiales de ETER (European Tertiary Education Register), 23/12/2026. Las baja y empareja univ/eter.py
# (univ-eter.yml, cada mes); aquí se muestran con su fuente y año. Condiciones de ETER: citar la fuente y avisar de los cambios
# (AURZANE redondea a la baja las cifras grandes).
_ETER = cargar_json('eter.json') or {}
ETER = _unir_claves(_ETER.get('universidades') or {})
_ETER_PUESTO = {}
for _cl in sorted(ETER, key=lambda k: -(ETER[k].get('estudiantes') or 0)):
    if ETER[_cl].get('estudiantes'):
        _ps = _cl.split('/')[0]; _ETER_PUESTO.setdefault(_ps, []).append(_cl)
_ETER_TIT = {0: 'Pública', 1: 'Privada', 2: 'Privada con financiación pública'}
_ETER_CAT = {1: 'Universidad', 2: 'Universidad de ciencias aplicadas (formación profesional superior)'}
_ETER_GMAX = {3: 'Ofrece doctorado', 2: 'Estudios hasta máster', 1: 'Estudios hasta grado', 0: 'Ciclos cortos de educación superior'}


# Cifras nacionales MÁS RECIENTES (23/12/2026): estadística oficial de Francia, Países Bajos, Italia, Reino Unido y España, que
# prevalece sobre ETER donde existe (univ/nacionales.py, univ-nacionales.yml, cada mes). ETER sigue dando lo que la fuente
# nacional no trae (titulados, profesorado...), siempre con su propio año a la vista.
_NAC = cargar_json('nacionales.json') or {}
NAC_F = _NAC.get('fuentes') or {}
NAC = _unir_claves({c: v for c, v in (_NAC.get('universidades') or {}).items() if v.get('est') and v.get('f') in NAC_F})
# Chile (23/12/2026): sin el SIES (licencia CC BY-NC, no comercial; ver univ/nacionales.py). Solo cifras de admisión del DEMRE
# (CC BY): vacantes, postulaciones en primera preferencia y matriculados por el Sistema de Acceso (univ/chile_cifras.py).
# No traen el total de estudiantes: el bloque sale con esas cifras y sin la de estudiantes.
_CLC = cargar_json('chile_cifras.json') or {}
if (_CLC.get('fuente') or {}).get('nombre') and _CLC.get('universidades'):
    NAC_F['cl'] = _CLC['fuente']
    NAC.update({c: v for c, v in _CLC['universidades'].items() if c not in NAC and v.get('f') == 'cl' and (v.get('nue') or v.get('sol'))})
_NAC_SIGLA = {'fr': 'SISE', 'nl': 'DUO', 'it': 'USTAT', 'gb': 'HESA', 'es': 'SIIU', 'mx': 'la ANUIES', 'co': 'el SNIES', 'pe': 'la SUNEDU', 'ec': 'la SENESCYT'}
_NAC_SIGLA.update({'br': 'el INEP', 'ar': 'la SPU', 'cl': 'el DEMRE'})
_NAC_SIGLA.update({'de': 'Destatis', 'ca': 'Statistics Canada', 'pt': 'la DGEEC', 'au': 'el Departamento de Educación', 'gb': 'HESA'})   # 23/12/2026
_NAC_PUESTO = {}
for _cl in sorted((k for k in NAC if NAC[k].get('est')), key=lambda k: -NAC[k]['est']):
    _NAC_PUESTO.setdefault((_cl.split('/')[0], NAC[_cl]['f']), []).append(_cl)


def _de(t):   # «de el Ministerio» → «del Ministerio»
    return 'del ' + t[3:] if t.startswith('el ') else 'de ' + t


def _periodo(fu, cur):
    """Cómo se nombra el periodo de cada fuente: («Curso 2024-25», «en el curso 2024-25»); México va por ciclos escolares y
    Colombia, Perú y Ecuador por años naturales (23/12/2026)."""
    t = (fu or {}).get('periodo') or 'curso'
    if t == 'año': return f'Año {cur}', f'en {cur}'
    return f'{t[:1].upper()}{t[1:]} {cur}', f'en el {t} {cur}'


def _puesto(lst, clave, p, de):
    if clave not in lst or len(lst) < 5: return ''
    k = lst.index(clave) + 1
    return (f'Por número de estudiantes es la {k}.ª de las {fmt(len(lst))} instituciones de {p} con datos {_de(de)} en AURZANE.' if k <= 10 else
            f'Por número de estudiantes está en la mitad superior de las {fmt(len(lst))} instituciones de {p} con datos {_de(de)} en AURZANE.' if k <= len(lst) / 2 else
            f'Es de las más pequeñas de las {fmt(len(lst))} instituciones de {p} con datos {_de(de)} en AURZANE, lo que suele significar grupos reducidos.')


def _eter_datos(u, clave):
    """Las cifras oficiales ya redondeadas como se muestran: [(icono, cifra, etiqueta, explicación)], etiquetas, frases, año y fuentes.
    Con datos nacionales recientes (NAC), los estudiantes salen de ahí; ETER completa lo demás con su año."""
    d = ETER.get(clave) or {}
    nc = NAC.get(clave)
    fu = NAC_F.get(nc['f']) if nc else None
    if not nc and not (d.get('estudiantes') or d.get('pdi_hc') or d.get('pdi_fte')): return None
    p = u['pais']; anio = d.get('anio')
    cajas, fr = [], []
    de_eter = f' Dato de ETER, {anio}.' if nc else ''
    usa_eter = False
    A, AE = {}, {}   # 23/12/2026: las mismas cifras sin redondear, para la app (cifras_app); AE = las que vienen de ETER junto a las nacionales
    if nc:
        est, doc = nc.get('est') or 0, nc.get('doc') or 0   # Chile (DEMRE) no trae el total de estudiantes
        cur = nc.get('curso') or fu.get('curso') or ''
        P, en_p = _periodo(fu, cur)
        notas = fu.get('notas') or {}
        def nota(k): return ' ' + notas[k] if notas.get(k) else f' {P}.'
        _ex = fu.get('est_exp') or ''
        if est: cajas.append(('🎓', aprox(est), fu['est_txt'], (_ex if cur and cur in _ex else f'{_ex} {P}.').strip())); A['est'] = est
        if doc: cajas.append(('🔬', aprox(doc), 'estudiantes de doctorado', f'Hacen su tesis doctoral aquí. {P}.')); A['doc'] = doc
        if nc.get('int') and est >= 50:
            pc = round(nc['int'] / est * 100)
            if pc >= 1: cajas.append(('🌍', f'{pc} %', fu.get('int_txt') or 'estudiantes internacionales', f'{pc} de cada 100 estudiantes {fu.get("int_exp") or "llegaron de otro país para estudiar aquí"}. {P}.')); A['int'] = pc
        if nc.get('muj') and est >= 50:
            pc = round(nc['muj'] / est * 100)
            if 1 <= pc <= 99: cajas.append(('👩‍🎓', f'{pc} %', 'mujeres entre sus estudiantes', f'{pc} de cada 100 estudiantes son mujeres. {P}.')); A['muj'] = pc
        # 23/12/2026 (América Latina): nuevo ingreso, demanda, titulados, egresados y profesorado de la misma fuente oficial
        nue, sol, adm, plz, tit, egr, pdi_n = (nc.get(k) or 0 for k in ('nue', 'sol', 'adm', 'plz', 'tit', 'egr', 'pdi'))
        if plz and fu.get('plz_caja'):   # 23/12/2026 (Chile): las vacantes de primer año, en su propia caja
            cajas.append(('🪑', aprox(plz), 'plazas para primer año', notas.get('plz') or f'Lugares ofertados {en_p}.')); A['plz'] = plz
        if nue: cajas.append(('🆕', aprox(nue), 'estudiantes de primer ingreso', notas.get('nue') or f'Empezaron a estudiar aquí {en_p}.')); A['nue'] = nue
        if sol and plz and sol >= 20:
            r = sol / plz
            if 0.2 <= r <= 60: cajas.append(('🎯', str(round(r, 2) if r < 1 else round(r, 1)).replace('.', ','), 'solicitudes por cada lugar', f'Recibió {mas(sol)} solicitudes de ingreso para {mas(plz)} lugares ofertados.' + nota('sol'))); A['spl'] = round(r, 2) if r < 1 else round(r, 1)
        elif sol and adm and sol >= 20 and adm <= sol:
            pc = round(adm / sol * 100)
            if pc >= 1: cajas.append(('🎯', f'{pc} %', 'de los aspirantes fueron admitidos', f'Se inscribieron {mas(sol)} aspirantes y fueron admitidos {mas(adm)}.' + nota('sol'))); A['adm'] = pc
        if tit: cajas.append(('📜', aprox(tit), 'titulados en un año', notas.get('tit') or f'Obtuvieron su título {en_p}.')); A['tit'] = tit
        if egr and not tit: cajas.append(('🏁', aprox(egr), 'egresados en un año', notas.get('egr') or f'Terminaron sus estudios {en_p}.')); A['egr'] = egr
        if nc.get('ead') and est >= 50:   # 23/12/2026 (Brasil): estudiantes a distancia
            pc = round(nc['ead'] / est * 100)
            if pc >= 1: cajas.append(('💻', f'{pc} %', 'estudian a distancia', f'{pc} de cada 100 estudiantes siguen sus estudios en línea, sin ir a clase cada día. {P}.')); A['ead'] = pc
        if pdi_n:
            cajas.append(('👩‍🏫', aprox(pdi_n), 'profesores', 'Docentes que dan clase aquí, a tiempo completo o parcial.' + nota('pdi'))); A['pdi'] = pdi_n
            if nc.get('pdi_dr') and pdi_n >= 10:   # 23/12/2026 (Brasil): profesores con doctorado
                pc = round(nc['pdi_dr'] / pdi_n * 100)
                if pc >= 1: cajas.append(('🎖️', f'{pc} %', 'de sus profesores son doctores', f'{pc} de cada 100 profesores tienen doctorado.' + nota('pdi'))); A['pdr'] = pc
            r = est / pdi_n
            if 2 <= r <= 150 and est >= 50 and pdi_n >= 5 and not notas.get('pdi'): cajas.append(('🧑‍🤝‍🧑', f'unos {round(r)}', 'estudiantes por profesor', 'Contando a todo el profesorado, también a tiempo parcial. Cuantos menos, más fácil es tener atención personal.')); A['rat'] = round(r)
        if est: fr.append(f'Según los datos oficiales {_de(fu["corta"])}, {en_p} {u["nombre"]} tenía {mas(est)} {fu["est_txt"]}' + (f' y {mas(doc)} de doctorado.' if doc else '.'))
        else:   # 23/12/2026 (Chile): solo cifras de admisión
            _pa = [x for x in ((f'ofreció {mas(plz)} plazas de primer año' if plz else ''), (f'recibió {mas(sol)} postulaciones válidas en primera preferencia' if sol else ''),
                               (f'matriculó a {mas(nue)} estudiantes nuevos en ese proceso' if nue else '')) if x]
            if _pa: fr.append(f'Según los datos oficiales {_de(fu["corta"])}, en el Proceso de Admisión {cur}, {u["nombre"]} ' + (', '.join(_pa[:-1]) + ' y ' + _pa[-1] if len(_pa) > 1 else _pa[0]) + '.')
        if nue >= 20 and tit >= 20: fr.append(f'Cada año empiezan unos {fmt(_abajo(nue))} estudiantes nuevos y se titulan unos {fmt(_abajo(tit))}.')
        elif nue >= 20 and egr >= 20: fr.append(f'Cada año empiezan unos {fmt(_abajo(nue))} estudiantes nuevos y terminan sus estudios unos {fmt(_abajo(egr))}.')
        if sol and plz and sol >= 20 and 0.2 <= sol / plz <= 60:
            r = sol / plz
            fr.append('Hay muchas más solicitudes que lugares, así que entrar es muy competido.' if r >= 5 else 'Hay más solicitudes que lugares: una competencia media.' if r >= 1.5 else 'Suele haber lugares para casi todos los que lo solicitan.')
        x = _puesto(_NAC_PUESTO.get((clave.split('/')[0], nc['f'])) or [], clave, p, _NAC_SIGLA.get(nc['f'], 'esta fuente'))
        if x: fr.append(x)
        if not doc and d.get('doctorandos') and nc['f'] in ('it', 'es'):
            cajas.append(('🔬', aprox(d['doctorandos']), 'estudiantes de doctorado', 'Hacen su tesis doctoral aquí.' + de_eter)); usa_eter = True; AE['doc'] = d['doctorandos']
    else:
        est, doc = d.get('estudiantes') or 0, d.get('doctorandos') or 0
        if est: cajas.append(('🎓', aprox(est), 'estudiantes de grado y máster', 'Matriculados en ciclos cortos, grados y másteres.')); A['est'] = est
        if doc: cajas.append(('🔬', aprox(doc), 'estudiantes de doctorado', 'Hacen su tesis doctoral aquí.')); A['doc'] = doc
        if d.get('extranjeros') and est >= 50:
            pc = round(d['extranjeros'] / est * 100)
            if pc >= 1: cajas.append(('🌍', f'{pc} %', 'estudiantes de otros países', f'{pc} de cada 100 estudiantes de grado y máster tienen otra nacionalidad.')); A['ext'] = pc
    _A = AE if nc else A
    if d.get('titulados'): cajas.append(('📜', aprox(d['titulados']), 'titulados en un año', 'Terminan un grado o un máster en el curso de referencia.' + de_eter)); usa_eter = True; _A['tit'] = d['titulados']
    pdi, fte = (d.get('pdi_hc'), False) if d.get('pdi_hc') else (d.get('pdi_fte'), True)
    if pdi:
        cajas.append(('👩‍🏫', aprox(int(pdi)), 'profesores e investigadores', 'Personal docente e investigador' + (' (en jornadas completas).' if fte else '.') + de_eter)); usa_eter = True
        _A['pdi'] = int(pdi)
        if fte: _A['fte'] = 1
    base = d.get('pdi_fte') or d.get('pdi_hc')
    if not nc and est and base:   # con datos nacionales no se mezclan años distintos en una misma cuenta
        r = (est + doc) / base
        if 2 <= r <= 150: cajas.append(('🧑‍🤝‍🧑', f'unos {round(r)}', 'estudiantes por profesor o investigador', 'Contando todo el personal docente e investigador a jornada completa. Cuantos menos, más fácil es tener atención personal.')); A['rat'] = round(r)
    etq_nac = list(nc.get('etq') or []) if nc else []   # licenciamiento o acreditación oficial, con su organismo en el propio texto
    etq = [x for x in (f'Fundada en {d["fundacion"]}' if d.get('fundacion') else '', _ETER_TIT.get(d.get('titularidad')), _ETER_CAT.get(d.get('categoria')), _ETER_GMAX.get(d.get('grado_max')),
                       'Hace investigación' if d.get('investigacion') == 1 else '', 'Tiene hospital universitario' if d.get('hospital') == 1 else '',
                       'Casi toda la enseñanza a distancia' if d.get('distancia') == 2 else 'Mucha enseñanza a distancia' if d.get('distancia') == 1 else '') if x]
    if not nc:
        if est:
            fr.append(f'Según los datos oficiales que {p} envía al registro europeo de educación superior (ETER), en {anio} {u["nombre"]} tenía {mas(est)} estudiantes de grado y máster'
                      + (f' y {mas(doc)} de doctorado.' if doc else '.'))
            x = _puesto(_ETER_PUESTO.get(clave.split('/')[0]) or [], clave, p, 'ETER')
            if x: fr.append(x)
        elif pdi:
            fr.append(f'Según los datos oficiales que {p} envía al registro europeo de educación superior (ETER), en {anio} {u["nombre"]} contaba con {mas(int(pdi))} profesores e investigadores.')
    elif usa_eter:
        fr.append(f'El resto de cifras son las últimas que {p} envió al registro europeo de educación superior (ETER), del año {anio}.')
    et = {k: v for k, v in (('fund', d.get('fundacion') or None), ('tit', d.get('titularidad')), ('cat', d.get('categoria')), ('gmax', d.get('grado_max')),
                            ('inv', 1 if d.get('investigacion') == 1 else None), ('hosp', 1 if d.get('hospital') == 1 else None),
                            ('dist', d.get('distancia') if d.get('distancia') in (1, 2) else None)) if v is not None and v != ''
          and (k != 'tit' or v in _ETER_TIT) and (k != 'cat' or v in _ETER_CAT) and (k != 'gmax' or v in _ETER_GMAX)}
    return {'cajas': cajas, 'etq': etq_nac + etq, 'etq_eter': bool(etq), 'frases': fr, 'anio': anio, 'nac': nc, 'fu': fu, 'usa_eter': usa_eter or not nc,
            'app': {'v': A, 'e': AE, 'et': et, 'acr': etq_nac}}


_ETER_LIC = '(European Tertiary Education Register, hoy EHESO, Comisión Europea; licencia CC BY 4.0)'


def bloque_eter(u, clave):
    x = _eter_datos(u, clave)
    if not x or len(x['cajas']) < 2: return ''
    cajas = ''.join(f'<li class="c{k % 6 + 1}"><span class="ico" aria-hidden="true">{i}</span><b>{e(c)}</b><span>{e(t)}</span>{f"<small>{e(s)}</small>" if s else ""}</li>'
                    for k, (i, c, t, s) in enumerate(x['cajas']))
    etq = ('<ul class="eter-etq">' + ''.join(f'<li>{e(t)}</li>' for t in x['etq']) + '</ul>') if x['etq'] else ''
    eter_f = f'<a href="https://www.eter-project.com" target="_blank" rel="noopener">ETER</a>, año {x["anio"]} {_ETER_LIC}'
    if x['nac']:
        fu, nc = x['fu'], x['nac']
        _P = _periodo(fu, nc.get("curso") or fu.get("curso") or "")[0]
        fuente = (f'Fuente: <a href="{e(fu["url"])}" target="_blank" rel="noopener">{e(fu["nombre"])}</a>, {e(_P[:1].lower() + _P[1:])} '
                  f'(licencia: {e(fu["licencia"])}).' + (f' Titulados, profesorado y etiquetas: {eter_f}.' if x['usa_eter'] or x['etq_eter'] else ''))
    else:
        fuente = f'Fuente: {eter_f}.'
    return (f'<section class="card eter" id="cifras-europa"><h2>{e(u["nombre"])} en cifras oficiales</h2><p>{e(" ".join(x["frases"]))}</p>'
            f'<ul class="eter-cajas">{cajas}</ul>{etq}'
            f'<p class="fuente" style="margin:12px 0 0">{fuente} Se actualiza solo cada mes. '
            f'AURZANE redondea a la baja las cifras grandes; los porcentajes{"" if x["nac"] else " y los estudiantes por profesor"} están calculados con esos datos.</p></section>')


# --- Las mismas cifras oficiales para la app AURZANE Universidades (23/12/2026). Sin redondear (la app redondea a la baja igual
# que la web) y con la regla de la web: el dato nacional reciente manda; ETER completa lo que falta, con su año aparte («e»).
# Solo sale si la ficha web muestra el bloque (2 cifras o más). En EE. UU., las del College Scorecard.
_PER_APP = {'curso': 'curso', 'año': 'anio', 'ciclo escolar': 'ciclo'}
_ACR_APP = {'Acreditación institucional de alta calidad (Ministerio de Educación Nacional)': '@co'}   # '@cl' (SIES) retirada el 23/12/2026


def fuentes_app():
    # «c»: nombre corto para el comparador (SISE, ANUIES, INEP...)
    f = {k: {'n': v['nombre'], 'c': re.sub(r'^(el|la) ', '', _NAC_SIGLA.get(k, k.upper())), 'url': v['url'], 'lic': v['licencia'],
             'per': _PER_APP.get(v.get('periodo') or 'curso', 'curso')} for k, v in NAC_F.items()}
    f['eter'] = {'n': 'ETER, European Tertiary Education Register (hoy EHESO, Comisión Europea)', 'c': 'ETER', 'url': 'https://www.eter-project.com', 'lic': 'CC BY 4.0', 'per': 'anio'}
    f['sc'] = {'n': 'College Scorecard, Departamento de Educación de EE. UU.', 'c': 'College Scorecard', 'url': 'https://collegescorecard.ed.gov/', 'lic': 'datos públicos del Gobierno federal de EE. UU.', 'per': ''}
    return f


FUENTES_APP = fuentes_app()


def cifras_app(u, clave):
    """{'f': fuente, 'c': curso o año, 'v': cifras, 'e': cifras de ETER junto a las nacionales, 'ea': año de ETER, 'et': rasgos de ETER, 'acr': acreditación}."""
    if u.get('pais') == 'Estados Unidos':
        d = SC.get(u['id'])
        if not d: return None
        v = {}
        if d.get('estudiantes_grado'): v['est'] = int(d['estudiantes_grado'])
        if d.get('admision') is not None: v['adm'] = round(d['admision'] * 100)
        sat = [d.get(k) for k in ('sat_lec_25', 'sat_mat_25', 'sat_lec_75', 'sat_mat_75')]
        if all(x is not None for x in sat): v['sat'] = [int(sat[0] + sat[1]), int(sat[2] + sat[3])]
        if d.get('permanencia') is not None: v['perm'] = round(d['permanencia'] * 100)
        if d.get('graduacion_6') is not None: v['grad'] = round(d['graduacion_6'] * 100)
        if len(v) < 2: return None
        r = {'f': 'sc', 'c': '', 'v': v}
        if d.get('unitid'): r['id'] = int(d['unitid'])
        return r
    x = _eter_datos(u, clave)
    if not x or len(x['cajas']) < 2: return None
    a = x['app']
    if x['nac']:
        r = {'f': x['nac']['f'], 'c': x['nac'].get('curso') or x['fu'].get('curso') or '', 'v': a['v']}
        if a['e']: r['e'] = a['e']
        if (a['e'] or a['et']) and x['anio']: r['ea'] = x['anio']
    else:
        r = {'f': 'eter', 'c': str(x['anio'] or ''), 'v': a['v']}
    if a['et']: r['et'] = a['et']
    if a['acr']: r['acr'] = [_ACR_APP.get(t, t) for t in a['acr']]
    return r


def eter_hechos(u, clave):
    """Las mismas cifras de la ficha, en texto, para los textos propios (univ/textos_propios.py)."""
    x = _eter_datos(u, clave)
    if not x: return ''
    if x['nac']:
        _P = _periodo(x['fu'], x['nac'].get('curso') or x['fu'].get('curso') or '')[0]
        cab = f'Cifras oficiales de {x["fu"]["nombre"]}, {_P[:1].lower() + _P[1:]}' + (f' (titulados y profesorado: ETER, año {x["anio"]})' if x['usa_eter'] and x['anio'] else '')
    else:
        cab = f'Cifras oficiales de ETER, año {x["anio"]}'
    return (cab + ': ' + '; '.join(f'{c} {t}' for _, c, t, _ in x['cajas'])
            + ('. ' + ', '.join(x['etq']) if x['etq'] else '') + '. ' + ' '.join(x['frases']))


def cifras_fuente(clave):
    """Cómo citar la fuente de las cifras en los textos propios."""
    nc = NAC.get(clave)
    if nc: return f'según los datos oficiales {_de(NAC_F[nc["f"]]["corta"])}'
    return 'según ETER, el registro europeo de educación superior' if ETER.get(clave) else ''


def bloque_investigacion(u, rk):
    """En qué investiga (21/12/2026): áreas con su peso, líneas más fuertes y publicaciones por año, de OpenAlex (CC0).
    El texto sale de los datos de cada institución (comparada con la media de su país, su evolución en 5 años y su puesto en el país),
    así cada ficha dice algo distinto y no una misma frase con otras cifras."""
    iid = rk[5] if rk and len(rk) > 5 else None
    x = INVEST.get(iid) if iid else None
    if not x or not x.get('campos'): return ''
    nom = e(u['nombre']); pais = u.get('pais') or ''
    campos = x['campos']; principal, peso = campos[0]
    barras = ''.join(f'<li><span>{e(c)}</span><b>{v} %</b><i style="--v:{max(4, v)}%"></i></li>' for c, v in campos)
    frases = [_frase_peso(peso, e(principal.lower()))]
    # 23/12/2026: comparación propia con su país y su ciudad (perfil.py), en vez de una frase igual en todas las fichas
    import perfil as _PF
    frases += [e(z) for z in _PF.frases_investigacion_es(globals(), u)]
    anos = sorted(x.get('anos') or [])
    if len(anos) >= 3 and anos[0][1] > 0:
        a0, a1 = anos[0], anos[-1]; cambio = round((a1[1] - a0[1]) / a0[1] * 100)
        if cambio >= 10: frases.append(f'Su producción va en aumento: de {fmt(a0[1])} trabajos en {a0[0]} a {fmt(a1[1])} en {a1[0]} (un {cambio} % más).')
        elif cambio <= -10: frases.append(f'Publica menos que hace unos años: de {fmt(a0[1])} trabajos en {a0[0]} a {fmt(a1[1])} en {a1[0]}.')
        else: frases.append(f'Publica de forma estable, unos {fmt(round(sum(a[1] for a in anos) / len(anos)))} trabajos al año desde {a0[0]}.')
    pos = (f' Por citas, ocupa el puesto {fmt(rk[0])} del mundo entre las instituciones educativas de OpenAlex.' if rk and rk[0] else '')
    lineas = x.get('lineas') or []
    lin = (f'<p>Sus líneas más fuertes son {e(", ".join(lineas[:-1]))} y {e(lineas[-1])}.</p>' if len(lineas) > 1 else
           f'<p>Su línea más fuerte es {e(lineas[0])}.</p>' if lineas else '')
    tabla = ('<table class="inv-anos"><thead><tr><th>Año</th><th>Publicaciones</th><th>Citas recibidas</th></tr></thead><tbody>'
             + ''.join(f'<tr><td>{a}</td><td>{fmt(p_)}</td><td>{fmt(c_)}</td></tr>' for a, p_, c_ in reversed(anos)) + '</tbody></table>') if anos else ''
    return (f'<section class="card investigacion"><h2>En qué investiga {nom}</h2>'
            f'<p>{" ".join(frases)}{pos}</p>'
            f'<ul class="inv-campos">{barras}</ul>{lin}'
            + (f'<details><summary>Publicaciones por año</summary>{tabla}</details>' if tabla else '')
            + '<p class="sub">Si te interesa investigar o hacer un posgrado, las áreas con más peso suelen tener más grupos, laboratorios y profesorado activo. '
              'Fuente: <a href="https://openalex.org" target="_blank" rel="noopener">OpenAlex</a> (datos abiertos), actualizado cada mes.</p></section>')


def sobre_uni(u, clave):
    """Sobre la universidad (29/11/2026): resumen de Wikipedia en español, año de fundación y estudiantes (Wikidata). Sin datos, nada."""
    x = UINFO.get(clave) or {}
    if not x.get('q'): return ''
    filas = []
    if x.get('fund'): filas.append(('Fundada en', str(x['fund'])))
    if x.get('est') and not (ETER.get(clave) or {}).get('estudiantes') and clave not in NAC: filas.append(('Estudiantes', 'más de ' + fmt(_abajo(x['est'])) if x['est'] >= 1000 else fmt(x['est'])))
    if not (x.get('txt_es') or filas): return ''
    leer = ' · '.join(f'<a href="https://{l}.wikipedia.org/wiki/{urllib.parse.quote(x["wiki_" + l].replace(" ", "_"))}" hreflang="{l}" lang="{l}" target="_blank" rel="noopener">{n}</a>'
                      for l, n in (('es', 'Español'), ('en', 'English')) if x.get('wiki_' + l))
    datos_h = '<dl class="datos">' + ''.join(f'<div><dt>{e(a)}</dt><dd>{e(b)}</dd></div>' for a, b in filas) + '</dl>' if filas else ''
    fuente = 'Fuentes: ' + ', '.join(z for z in (f'<a href="https://www.wikidata.org/wiki/{e(x["q"])}" target="_blank" rel="noopener">Wikidata</a>',
                                               ('traducción del resumen de Wikipedia en inglés (texto con licencia CC BY-SA 4.0)' if x.get('txt_es_trad') else 'Wikipedia (texto con licencia CC BY-SA 4.0)') if x.get('txt_es') else '') if z) + '.'
    return (f'<section class="card sobre-uni"><h2>Sobre {e(u["nombre"])}</h2>' + (f'<p>{e(x["txt_es"])}</p>' if x.get('txt_es') else '') + datos_h
            + (f'<p class="sub">Leer más: {leer}</p>' if leer else '') + f'<p class="sub">{fuente}</p></section>')


_CIU_PAIS = {}


def _ciu_pais(p):
    """Datos del país para comparar sus ciudades (23/12/2026)."""
    if p in _CIU_PAIS: return _CIU_PAIS[p]
    us = por_pais.get(p, [])
    amb = collections.Counter(ambito(c) for u in us for c in u['carreras'] or [])
    ciu = collections.Counter(u['ciudad'] for u in us if u['ciudad'])
    _CIU_PAIS[p] = {'N': len(us), 'pub': sum(1 for u in us if u['tipo'] == 'Pública'), 'oferta': sum(u['n'] or 0 for u in us), 'amb': amb,
                    'rank': {c: k + 1 for k, (c, _) in enumerate(ciu.most_common())}, 'nciu': len(ciu)}
    return _CIU_PAIS[p]


def ciudad_perfil(p, c, us):
    """23/12/2026 (informe de calidad: páginas de ciudad casi iguales o mejorables): qué tiene ESTA ciudad frente a su país, con los
    datos de sus propias instituciones (oferta por áreas, públicas y privadas, investigación de OpenAlex, estudiantes oficiales)."""
    P = _ciu_pais(p); N = len(us)
    if not P['N'] or N < 1: return ''
    fr, cajas = [], []
    k = P['rank'].get(c)
    if k and P['nciu'] >= 5:
        fr.append(f'Con {N} {"institución" if N == 1 else "instituciones"}, es la {k}.ª de las {fmt(P["nciu"])} ciudades de {p} en NEXUS y reúne el {max(1, round(N / P["N"] * 100))} % de las instituciones del país.' if k <= 20 else
                  f'Tiene {N} de las {fmt(P["N"])} instituciones de {p} en NEXUS.')
    npub = sum(1 for u in us if u['tipo'] == 'Pública')
    if N >= 3 and P['N'] >= 10:
        pc, pp = round(npub / N * 100), round(P['pub'] / P['N'] * 100)
        if abs(pc - pp) >= 10: fr.append(f'El {pc} % son públicas, {"más" if pc > pp else "menos"} que en el conjunto del país ({pp} %).')
        else: fr.append(f'El {pc} % son públicas, una proporción parecida a la del país ({pp} %).')
    amb = collections.Counter(ambito(x) for u in us for x in u['carreras'] or [])
    tot = sum(amb.values()); totp = sum(P['amb'].values())
    if tot >= 20 and totp:
        difs = sorted(((v / tot - P['amb'].get(a, 0) / totp, a, v) for a, v in amb.items() if a != 'Otras áreas'), reverse=True)
        d, a, v = difs[0]
        if d >= 0.03: fr.append(f'Su oferta se inclina hacia {a.lower()}: {round(v / tot * 100)} % de sus {fmt(tot)} programas, frente al {round(P["amb"].get(a, 0) / totp * 100)} % en todo {p}.')
        a0, v0 = amb.most_common(1)[0]
        if a0 != a: fr.append(f'El área con más programas es {a0.lower()} ({fmt(v0)}).')
        cajas.append(('📚', aprox(tot), 'programas en la ciudad'))
    inv = []
    for u in us:
        r = rank_de(u); x = INVEST.get(r[5]) if r and len(r) > 5 else None
        if x and x.get('campos'): inv.append((sum(a[1] for a in x.get('anos') or []), u, x['campos'][0]))
    inv.sort(key=lambda z: -z[0])
    if inv and inv[0][0]:
        t, u0, (c0, v0) = inv[0]
        fr.append((f'{len(inv)} de sus instituciones tienen datos de investigación; la que más publica es {u0["nombre"]} ({fmt(_abajo(t))}{"+" if _abajo(t) != t else ""} trabajos en cinco años, sobre todo de {c0.lower()}).' if len(inv) > 1 else
                   f'La única con datos de investigación es {u0["nombre"]}: {fmt(_abajo(t))}{"+" if _abajo(t) != t else ""} trabajos en cinco años, sobre todo de {c0.lower()}.'))
        cajas.append(('🔬', aprox(sum(z[0] for z in inv)), 'publicaciones en cinco años'))
    est = []
    for u in us:
        cl = f'{PSLUG[p]}/{u["slug"]}'
        v = (NAC.get(cl) or {}).get('est') or (ETER.get(cl) or {}).get('estudiantes') or (u.get('cifras') or {}).get('matriculas') or 0
        if v: est.append((v, u))
    est.sort(key=lambda z: -z[0])
    if len(est) >= 2:
        fr.append(f'Por estudiantes, la más grande es {est[0][1]["nombre"]} ({mas(est[0][0])}); entre las {len(est)} con cifras oficiales suman {mas(sum(z[0] for z in est))}.')
        cajas.append(('🎓', aprox(sum(z[0] for z in est)), 'estudiantes con cifras oficiales'))
    elif len(est) == 1:
        fr.append(f'{est[0][1]["nombre"]} tiene {mas(est[0][0])} estudiantes según las cifras oficiales.')
    if npub and N - npub: cajas.append(('🏛️', f'{npub} / {N - npub}', 'públicas / privadas'))
    if len(fr) < 2: return ''
    caj = ''.join(f'<li class="c{i % 6 + 1}"><span class="ico" aria-hidden="true">{a}</span><b>{e(b)}</b><span>{e(t)}</span></li>' for i, (a, b, t) in enumerate(cajas))
    return (f'<section class="card eter" style="margin-top:28px"><h2>{e(c)} frente al resto de {e(p)}</h2><p>{e(" ".join(fr))}</p>'
            + (f'<ul class="eter-cajas">{caj}</ul>' if caj else '')
            + '<p class="sub">Calculado por AURZANE con los datos de cada institución: oferta oficial, cifras oficiales de estudiantes y OpenAlex (investigación).</p></section>')


# 23/12/2026 (Adrian): las páginas de ciudad que hoy están fuera de Google se quedan fuera aunque mejoren hasta la respuesta de AdSense
# (antes volvían solas en cuanto el informe siguiente dejaba de medirlas). Estado en univ/data/fuera_ciudades.json; mientras el
# interruptor esté apagado solo sale de Google una ciudad nueva si el informe la marca como casi duplicada.
import cifras_idiomas as _CI
import contexto as _CTX   # 23/12/2026: contexto comparado de ciudades y notas de corte
try: FUERA_CIU = set(json.load(open(os.path.join(DATOS, 'fuera_ciudades.json'), encoding='utf-8')))
except Exception: FUERA_CIU = set()
try: FLOJAS_CIU = set(_inf['listas'].get('duplicada') or []) - set((_inf.get('impresiones') or {}).keys())
except Exception: FLOJAS_CIU = set()


def pagina_ciudad(p, c, us):
    iso = PAISES[p][0]
    PAG_CIU.append([iso.lower(), c])
    us = sorted(us, key=lambda u: -(u['n'] or 0))
    N, nc = len(us), sum(u['n'] or 0 for u in us)
    npub = sum(1 for u in us if u['tipo'] == 'Pública'); npriv = N - npub
    corto = lambda u: u['extra'].get('acronimo') or u['nombre']
    nombres = [corto(u) for u in us[:3]]
    lista = ', '.join(nombres[:-1]) + (' y ' + nombres[-1] if len(nombres) > 1 else nombres[0]) + (' y más' if N > 3 else '')
    partes = []
    if npub: partes.append(f'{npub} pública' + ('s' if npub > 1 else ''))
    if npriv: partes.append(f'{npriv} privada' + ('s' if npriv > 1 else ''))
    reparto = ' y '.join(partes)
    palabra = 'grados' if p == 'España' else OPC_TXT
    cn = f'{c}, {p}' if len(CIUDAD_PAISES.get(c, ())) > 1 else c   # ciudades con el mismo nombre en varios países (La Paz)
    tit = f'Universidades en {cn}: {N} {"instituciones" if N != 1 else "institución"}' + (f' y {mas(nc)} {palabra}' if nc else ', públicas y privadas') + ' (2026)'
    desc = f'¿Cuántas universidades hay en {c}? Hay {N} ({reparto}): {lista}.' + (f' Compara {mas(nc)} {palabra}, modalidades y web oficial.' if nc else ' Compara tipo, ubicación y web oficial.')
    lead = f'En {c} hay {N} universidades e institutos de educación superior ({reparto})' + (f', con {mas(nc)} {palabra} en total.' if nc else '.') + ' Filtra por tipo o área y entra en cada una para ver su oferta y su web oficial.'
    respuesta = f'En {c} ({p}) hay {N} instituciones de educación superior: {reparto}. ' + ('Las que más oferta tienen son ' + ', '.join(f'{u["nombre"]} ({oferta(u)})' for u in us[:3] if u['n']) + '.' if nc else 'Entre ellas están ' + ', '.join(u['nombre'] for u in us[:3]) + '.')
    canon = f'{SITIO}{BASE}{PSLUG[p]}/ciudad/{slug(c)}/'
    jsonld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': f'¿Cuántas universidades hay en {c}?', 'acceptedAnswer': {'@type': 'Answer', 'text': respuesta}}]},
        {'@type': 'ItemList', 'name': f'Universidades en {c}', 'numberOfItems': N, 'itemListElement': [
            {'@type': 'ListItem', 'position': k + 1, 'name': u['nombre'], 'url': f'{SITIO}{BASE}{PSLUG[p]}/{u["slug"]}/'} for k, u in enumerate(us[:30])]},
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Universidades', 'item': f'{SITIO}{BASE}'},
            {'@type': 'ListItem', 'position': 2, 'name': p, 'item': f'{SITIO}{BASE}{PSLUG[p]}/'},
            {'@type': 'ListItem', 'position': 3, 'name': c, 'item': canon}]}]}
    fc = IMG.get('c', {}).get(iso, {}).get(_n(c))
    hf, cred = hero_foto(fc, 'Foto de ' + c)
    # 21/12/2026 (AdSense): páginas de ciudad casi iguales a otras, sin impresiones en Google: fuera de Google hasta que mejoren (se revisa cada semana)
    floja = canon in FLOJAS_Q if _CI.DEVOLVER else (canon in FUERA_CIU or canon in FLOJAS_CIU)   # interruptor: univ/data/devolver_a_google.json
    if floja: FLOJAS_FUERA.append(canon); FUERA_CIU.add(canon)
    if NUCLEO_ON and not floja and len(us) < 3 and not any(f'{SITIO}{BASE}{PSLUG[p]}/{x["slug"]}/' in NUCLEO for x in us): floja = True; NUCLEO_FUERA.append(canon)
    h = cabeza(tit, desc, canon, og_img=commons(fc, 1280, local=False) if fc else None, jsonld=jsonld, robots='noindex,follow' if floja else None) + topbar('espana' if p == 'España' else 'paises') + f'''
<main><section class="hero{' con-foto' if hf else ''}"{hf.replace(' style="', ' style="padding-bottom:40px;') if hf else ' style="padding-bottom:40px"'}><div class="wrap">{migas(("Universidades", BASE), (p, f"{BASE}{PSLUG[p]}/"), (c, ""))}
<h1>{bandera(iso, "g")} Universidades en <em>{e(c)}</em></h1><p class="lead">{e(lead)}</p>{cred}</div></section>
{panel_listado(p, us, ciudad_fija=c)}
<div class="wrap"><section class="card" style="margin-top:28px"><h2>¿Cuántas universidades hay en {e(c)}?</h2><p>{e(respuesta)}</p></section>{ciudad_perfil(p, c, us)}{_CTX.ciudad_es(globals(), p, c, us)}{vivir_en(p, c, iso)}
<p class="fuente">{fuente_pais(p)}</p></div></main>''' + pie()
    escribir(f'{PSLUG[p]}/ciudad/{slug(c)}/index.html', h)
    if not floja: URLS.append((f'{SITIO}{BASE}{PSLUG[p]}/ciudad/{slug(c)}/', '0.6'))


# ---------------------------------------------------------------- ficha de universidad
def fmt_nota(x):
    return f'{x:.3f}'.rstrip('0').rstrip('.').replace('.', ',')


FINAS = []
# 21/12/2026 (AdSense): fichas que el detector de calidad marca como casi duplicadas o hechas en serie, sin impresiones en Google y sin datos
# propios (menos de 10 carreras y sin la sección de investigación): visibles para quien llega, pero fuera de Google hasta que tengan datos.
# Se revisa sola cada semana con el informe nuevo (calidad/informe.json): si la ficha mejora y deja de salir floja, vuelve a Google.
try:
    _inf = json.load(open(os.path.join(AQUI, '..', '..', 'calidad', 'informe.json'), encoding='utf-8'))
    if (_inf.get('metodo_v') or 1) < 2: _inf['listas'] = {}   # 23/12/2026: informes con el medidor antiguo (duplicadas falsas): sus listas no cuentan
    FLOJAS_Q = (set(_inf['listas'].get('duplicada') or []) | set(_inf['listas'].get('plantilla') or [])) - set((_inf.get('impresiones') or {}).keys())
except Exception: FLOJAS_Q = set()
FLOJAS_FUERA = []
# 22/12/2026 (Adrian): fichas casi iguales a otras. Las que no tienen ninguna impresión en Google salen de Google (noindex, fuera del
# sitemap) y se quedan fuera aunque el informe siguiente ya no las vea (una ficha fuera de Google no se mide): el estado se guarda en
# univ/data/fuera_duplicadas.json. Vuelven solas a Google cuando tienen su texto propio (univ/textos_propios.py, revisado por la IA).
# Para escribir ese texto se dejan sus datos en univ/data/fichas_hechos_pend.json (primero las que tienen impresiones).
try: TEXTOS = {k: v for k, v in json.load(open(os.path.join(DATOS, 'textos_propios.json'), encoding='utf-8')).items() if not k.startswith('_')}
except Exception: TEXTOS = {}
try: FUERA_D = set(json.load(open(os.path.join(DATOS, 'fuera_duplicadas.json'), encoding='utf-8')))
except Exception: FUERA_D = set()
try:
    DUP_TODAS = set(_inf['listas'].get('duplicada') or []) | set(_inf['listas'].get('plantilla') or [])
    IMP_Q = _inf.get('impresiones') or {}
except Exception: DUP_TODAS, IMP_Q = set(), {}
# 23/12/2026 (Adrian): las fichas en español que salieron de Google por las duplicadas falsas del medidor antiguo NO vuelven a Google hasta
# que AdSense responda, aunque ya tengan texto propio o salgan valiosas: se mejoran, pero siguen con noindex,follow y fuera del sitemap.
# Interruptor: univ/data/devolver_a_google.json (el general de NEXUS) o univ/data/retenidas_adsense.json, "devolver": true. Entonces vuelven las que el último informe de calidad ve valiosas si
# volvieran (calidad/informe.json, listas.fuera_valiosa) o que ya tienen su texto propio; las demás siguen fuera hasta mejorar.
try: _RET = json.load(open(os.path.join(DATOS, 'retenidas_adsense.json'), encoding='utf-8'))
except Exception: _RET = {}
RETENIDAS = set(_RET.get('urls') or [])
DEVOLVER = bool(_RET.get('devolver')) or _CI.DEVOLVER   # 24/12/2026: el interruptor general de Adrian (univ/data/devolver_a_google.json) también las devuelve
try: VALIOSAS_FUERA = set(_inf['listas'].get('fuera_valiosa') or [])
except Exception: VALIOSAS_FUERA = set()
RET_FUERA, RET_VUELVEN = [], []
try: MEJORABLES_Q = set(_inf['listas'].get('mejorable_fichas') or [])
except Exception: MEJORABLES_Q = set()
HECHOS_PEND = {}
def _plano(h, m=1800):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<(script|style)[^>]*>.*?</\1>|<[^>]+>', ' ', h or '', flags=re.S))).strip()[:m]
def ficha(u, vecinas):
    p = u['pais']; iso = PAISES[p][0]; ps = PSLUG[p]
    url = f'{SITIO}{BASE}{ps}/{u["slug"]}/'
    lugar = ', '.join(x for x in [u['ciudad'], u['region']] if x) or p
    n = u['n']
    es_es = p == 'España'
    palabra = 'grados' if es_es else ('áreas y facultades' if u['nivel'] == 'areas' else 'carreras')
    # carreras por nivel (carreras / posgrados) y, dentro, por ámbito de conocimiento en secciones plegables (23/11/2026)
    def fila_c(c, nivel_det):
        det = []
        if nivel_det and c.get('grupo') and c['grupo'] not in ('Grado', 'Pregrado universitario', 'Universitario (grado)'): det.append(c['grupo'])
        if c.get('campo'): det.append(c['campo'])
        elif c.get('area') and c['area'] != c.get('grupo') and _nrm(c['area']) != _nrm(c['n']): det.append(c['area'])
        if c.get('titulo'): det.append('Título: ' + c['titulo'])
        der = []
        if c.get('cred'): der.append(f'{c["cred"]} ECTS' if es_es else c['cred'])
        if c.get('mod'): der.append(' · '.join(c['mod']))
        if c.get('sedes') and (len(c['sedes']) > 1 or (c['sedes'][0] != u['ciudad'])): der.append(', '.join(c['sedes'][:4]) + ('…' if len(c['sedes']) > 4 else ''))
        prof = f'<em class="prof">Habilita para: {e(c["prof"])}</em>' if c.get('prof') else ''
        if c.get('nota'): der.insert(0, f'Nota de corte {fmt_nota(c["nota"])}')
        return f'<li><span>{e(c["n"])}{prof}{"<small>" + e(" · ".join(det)) + "</small>" if det else ""}</span>{"<small>" + e(" · ".join(der)) + "</small>" if der else ""}</li>'
    niveles = collections.OrderedDict()
    for c in sorted(u['carreras'], key=lambda c: c['n'].lower()):
        nv = 'posgrados' if ES_POS.search(c.get('grupo') or '') else 'carreras'
        amb = (c.get('grupo') or 'Otras') if es_es else ambito(c)   # España: las cinco ramas oficiales del RUCT
        niveles.setdefault(nv, collections.OrderedDict()).setdefault(amb, []).append(c)
    if 'carreras' in niveles and 'posgrados' in niveles: niveles.move_to_end('posgrados')
    chips, lis = '', ''
    if len(niveles) > 1:
        chips = '<div class="chips" role="group" aria-label="Carreras o posgrados">' + ''.join(
            f'<button type="button" class="chip" aria-pressed="{"true" if i == 0 else "false"}" data-nivel="{k}">{"Carreras" if k == "carreras" else "Posgrados"} ({fmt(sum(len(v) for v in g.values()))})</button>'
            for i, (k, g) in enumerate(niveles.items())) + '</div>'
    for i, (k, g) in enumerate(niveles.items()):
        tot = sum(len(v) for v in g.values())
        varios = len({c.get('grupo') for v in g.values() for c in v}) > 1
        orden_a = sorted(g, key=lambda a: (-len(g[a]), a)) if es_es else sorted(g, key=lambda a: (a == 'Otras áreas', -len(g[a]), a))
        abrir = tot <= 15 or len(g) == 1
        secc = ''.join(f'<details class="grupo" data-area="{e(a)}"{" open" if abrir else ""}><summary><span>{e(a)}</span><span>{len(g[a])}</span></summary>'
                       f'<ul class="carreras">{"".join(fila_c(c, varios) for c in g[a])}</ul></details>' for a in orden_a)
        lis += f'<div class="nivel" data-nivel="{k}"{" hidden" if i else ""}><h3 class="nivel-tit">{"Carreras" if k == "carreras" else "Posgrados"}</h3>{"<p class=\"sub\" style=\"margin:0 0 10px\">Ordenadas por ámbito de conocimiento. Abre un ámbito para ver sus " + ("posgrados" if k == "posgrados" else palabra) + ".</p>" if not abrir else ""}{secc}</div>'
    grupos = niveles.get('carreras') or (next(iter(niveles.values())) if niveles else {})   # para el texto automático (áreas con más oferta)
    orden_g = [a for a in sorted(grupos, key=lambda a: -len(grupos[a])) if a != 'Otras áreas']
    if n:
        bloque_c = f'''<section class="card" id="carreras"><div class="carr-cab"><h2>{oferta(u)}</h2>{"<input type=search class=carr-busca placeholder='Buscar en sus " + palabra + "' aria-label='Buscar carrera'>" if n > 8 else ""}</div>
{chips}{lis}<p id="carrVacio" class="sub" hidden>No hay {palabra} con esa búsqueda.</p>
{"<p class='aviso'>Esta universidad publica sus áreas y facultades. Consulta su oferta completa de carreras en su web oficial.</p>" if u["nivel"] == "areas" else ""}</section>'''
    else:
        if (u['extra'].get('acreditacion') or '').startswith('Licencia denegada'):
            bloque_c = f'<section class="card" id="carreras"><h2>Carreras</h2><p class="aviso"><b>Sin licencia para funcionar.</b> {e(u["extra"]["acreditacion"])}. Si estudias aquí, consulta a SUNEDU las opciones de traslado.</p></section>'
        else:
            bloque_c = f'<section class="card" id="carreras"><h2>Carreras</h2><p class="aviso">Todavía no tenemos el listado de carreras de esta institución. Puedes consultar su oferta completa en su {"<a href=" + e(u["web"]) + " target=_blank rel=noopener>web oficial</a>" if u["web"] else "web oficial"}.</p></section>'
    if u['extra'].get('fuente_url') and n:   # datos abiertos oficiales: se cita la fuente y la fecha de la descarga
        _ff = u['extra'].get('fuente_fecha', '')
        _ff = f'{int(_ff[8:10])}/{int(_ff[5:7])}/{_ff[:4]}' if re.match(r'^\d{4}-\d\d-\d\d$', _ff) else ''
        bloque_c = bloque_c.replace('</section>', f'<p class="sub fuente-of">Fuente: <a href="{e(u["extra"]["fuente_url"])}" target="_blank" rel="noopener">{e(u["fuente"])}</a>'
                                    f'{", consultada el " + _ff if _ff else ""}. {e(u["extra"].get("fuente_nota", ""))}</p></section>', 1)
    dato = [('País', f'{bandera(iso)} {e(p)}'), ('Ciudad', e(u['ciudad'] or '-'))]
    if u['region']: dato.append(('Comunidad autónoma' if es_es else 'Región', e(u['region'])))
    dato.append(('Tipo', e(u['tipo_txt'] or '-')))
    dato.append(('Institución', e(u['tipo_ies'])))
    if u['extra'].get('acronimo'): dato.append(('Siglas', e(u['extra']['acronimo'])))
    if u['extra'].get('anio'): dato.append(('Creada en', e(u['extra']['anio'])))
    if u['extra'].get('en_linea'): dato.append(('Modalidad', 'En línea'))
    if u['extra'].get('acreditacion'):
        _af = u['extra'].get('acreditacion_fuente')   # Perú: corte del licenciamiento de SUNEDU (23/12/2026)
        _afc = f'{int(_af[1][8:10])}/{int(_af[1][5:7])}/{_af[1][:4]}' if _af and re.match(r'^\d{4}-\d\d-\d\d$', _af[1]) else ''
        dato.append(('Licenciamiento' if _af else 'Acreditación', e(u['extra']['acreditacion']) + (
            f' <small class="sub">(fuente: <a href="{e(_af[0])}" target="_blank" rel="noopener">SUNEDU, datos abiertos del Perú</a>, corte del {_afc}; licencia: {e(_af[2])})</small>' if _af and _afc else '')))
    rk = rank_de(u)
    if rk: dato.append(('Ranking mundial', f'<a href="{BASE}acerca/#ranking" title="Posición por citas científicas en OpenAlex">n.º {fmt(rk[0])} del mundo · n.º {fmt(rk[1])} en {e(p)}</a>'))
    if u['web']:
        dom = re.sub(r'^https?://(www\.)?', '', u['web']).rstrip('/')
        dato.append(('Web', f'<a href="{e(u["web"])}" target="_blank" rel="noopener nofollow">{e(dom)}</a>'))
    datos_html = '<dl class="datos">' + ''.join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in dato) + '</dl>'
    cerca = ''
    if vecinas:
        cerca = f'<section class="card"><h2>Otras en {e(u["ciudad"] or p)}</h2><ul class="cercanas">' + ''.join(
            f'<li><a href="{BASE}{ps}/{v["slug"]}/">{e(v["nombre"])}</a><small>{e(v["tipo"])}{" · " + oferta(v) if v["n"] else ""}</small></li>' for v in vecinas[:6]) + '</ul>' + (
            f'<p style="margin:10px 0 0"><a href="{BASE}{ps}/ciudad/{slug(u["ciudad"])}/">Ver todas en {e(u["ciudad"])} →</a></p>' if u['ciudad'] and len(vecinas) >= 1 and p != 'Estados Unidos' else '') + '</section>'
    cta = ('<section class="cta"><b>¿Te llega la nota?</b><p>Calcula tu nota de admisión de la PAU sobre 14 y compárala con la nota de corte.</p><a class="btn btn-luz" href="/calculadora-nota-pau/">Calcular mi nota</a></section>' if es_es else
           '<section class="cta"><b>¿No sabes qué estudiar?</b><p>Haz el test vocacional gratis y descubre las carreras que encajan contigo.</p><a class="btn btn-luz" href="https://ovp.aurzane.com/">Hacer el test vocacional</a></section>')
    pt = patro(u)
    if pt:
        cta = (f'<section class="cta cta-patro"><span class="etq patro">Patrocinado</span><b>{e(pt.get("texto") or "Admisiones abiertas")}</b>'
               f'<p>Información oficial de admisión de {e(u["nombre"])}.</p><a class="btn btn-luz" href="{e(utm(pt["url"], "ficha"))}" target="_blank" rel="sponsored noopener">Ver admisión ↗</a></section>') + cta
    destaca = '' if pt else f'<p class="destaca"><a href="{BASE}anunciate/?u={ps}/{u["slug"]}">¿Trabajas en {e(u["nombre"])}? Destácala ante estudiantes que buscan carrera</a></p>'
    desc_meta = f'{u["nombre"]} ({lugar}, {p}): ' + (f'{oferta(u)}, ' if n else '') + f'tipo {u["tipo_txt"].lower() or "-"}, ciudad y web oficial.'
    jl = {'@context': 'https://schema.org', '@type': 'CollegeOrUniversity', 'name': u['nombre'], 'url': u['web'] or url,
          'address': {'@type': 'PostalAddress', 'addressLocality': u['ciudad'] or None, 'addressRegion': u['region'] or None, 'addressCountry': iso.upper()},
          'sameAs': [u['web']] if u['web'] else None}
    if n and u['nivel'] == 'programas':
        jl['hasOfferCatalog'] = {'@type': 'OfferCatalog', 'name': 'Carreras', 'itemListElement': [{'@type': 'Offer', 'itemOffered': {'@type': 'EducationalOccupationalProgram', 'name': c['n']}} for c in u['carreras'][:60]]}
    jl = {k: v for k, v in jl.items() if v}
    jl['address'] = {k: v for k, v in jl['address'].items() if v}
    meta = [f'<li>📍 {e(lugar)}</li>', f'<li>{"🏛️" if u["tipo"] == "Pública" else "🏢"} {e(u["tipo_txt"] or "-")}</li>', f'<li>🎓 {e(u["tipo_ies"])}</li>']
    if u.get('estado') == 'licenciada': meta.insert(0, '<li>✅ Licencia SUNEDU vigente</li>')
    if u['extra'].get('anio'): meta.append(f'<li>📜 Creada en {e(u["extra"]["anio"])}</li>')
    if n: meta.append(f'<li>📚 {oferta(u)}</li>')
    tit = f'{u["nombre"]}: ' + (oferta(u) if n else 'carreras, ciudad y web') + f' | Universidades de {p}'
    rk_u = rank_de(u)
    if rk_u and not es_es:   # lo que diferencia la ficha de la web oficial: su puesto en el ranking mundial (auditoría final, punto 45)
        tit = next((t for t in (f'{u["nombre"]}: n.º {fmt(rk_u[0])} del mundo y {oferta(u)}' if n else '', f'{u["nombre"]}: n.º {fmt(rk_u[0])} del mundo, ranking y carreras',
                                 f'{u["nombre"]}: n.º {fmt(rk_u[0])} del mundo') if t and len(t) <= 65), tit)
    _sc = SC.get(u['id']) if p == 'Estados Unidos' else None
    if _sc:   # 19/11/2026: título y descripción con lo que busca un estudiante (admisión y coste reales)
        _neto = _sc.get('precio_neto_pub') if _sc.get('control') == 1 else _sc.get('precio_neto_priv')
        _ad = f'admisión {round(_sc["admision"] * 100)} %' if _sc.get('admision') is not None else ''
        tit = next((t for t in (f'{u["nombre"]}: {_ad}, costes y becas' if _ad else '', f'{u["nombre"]}: admisión, costes y becas', f'{u["nombre"]}: costes y becas') if t and len(t) <= 65), tit)
        desc_meta = f'{u["nombre"]} ({lugar}): ' + ', '.join(x for x in (f'tasa de admisión del {round(_sc["admision"] * 100)} %' if _sc.get('admision') is not None else '', f'precio neto medio de {_USD(_neto)} al año' if _neto else '', f'{fmt(n)} {palabra}' if n else '') if x) + '. Datos oficiales y cómo estudiar allí siendo de fuera.'
    hf, cred = hero_foto(u.get('foto_archivo') or u.get('foto_ciudad'), 'Foto' if u.get('foto_tipo') == 'u' else 'Foto de ' + (u['ciudad'] or p))
    # ficha casi vacía (sin carreras, descripción ni foto): visible para quien llega, pero fuera de Google y del sitemap
    # hasta que tenga contenido propio (auditoría 16/11/2026: 2.395 páginas «descubiertas, sin indexar» por contenido escaso)
    bloque_sc = bloque_scorecard(u) if p == 'Estados Unidos' else ''
    _clave = f'{ps}/{u["slug"]}'; _rk = rank_de(u) or []
    PAG_UNI.append([_clave, u['nombre'], iso.lower(), (_rk[6] if len(_rk) > 6 else '') or '', u.get('web') or '', u.get('ciudad') or '', u.get('alias') or [],
                    u.get('cod_of') or ''])   # ciudad y alias: univ/eter.py · código oficial: univ/nacionales.py
    bloque_et = bloque_eter(u, _clave)
    bloque_an = _FES.bloque(globals(), u, vecinas)   # 23/12/2026: análisis propio frente a su ciudad, región y país (univ/gen/ficha_es.py)
    bloque_sobre = bloque_et + sobre_uni(u, _clave) + bloque_cifras(u, _clave) + bloque_investigacion(u, _rk)
    fina = not n and not u.get('descripcion') and not (u.get('foto_archivo') or u.get('foto_ciudad')) and not bloque_sc and not bloque_sobre
    if not fina and url in FLOJAS_Q and n < 10 and 'card investigacion' not in bloque_sobre and not bloque_sc:
        fina = True; FLOJAS_FUERA.append(url)
    _txt = TEXTOS.get(url)
    _ret = url in RETENIDAS
    if _ret and DEVOLVER and url in VALIOSAS_FUERA: FUERA_D.discard(url); RET_VUELVEN.append(url)
    elif _txt and (not _ret or DEVOLVER): FUERA_D.discard(url)
    elif DEVOLVER and not _ret and url in FUERA_D and url in VALIOSAS_FUERA:   # las demás (p. ej. las 74 duplicadas de EE. UU.): con el interruptor, vuelven si el informe ya las ve valiosas
        FUERA_D.discard(url); RET_VUELVEN.append(url)
    elif (url in FLOJAS_Q or url in FUERA_D) and not IMP_Q.get(url):
        FUERA_D.add(url)
        if not fina: fina = True; FLOJAS_FUERA.append(url)
    if _ret and not DEVOLVER:
        fina = True; RET_FUERA.append(url)
    # textos propios (IA): primero las mejorables que ya ven en Google, después las retenidas y el resto de mejorables y casi iguales
    if not _txt and (url in DUP_TODAS or url in FUERA_D or _ret or url in MEJORABLES_Q or (NUCLEO_ON and url not in NUCLEO)) and u.get('estado') in (None, '', 'licenciada'):   # 27/12/2026: también las que quedan fuera del núcleo, para que vuelvan con texto propio
        HECHOS_PEND[url] = {'nombre': u['nombre'], 'pais': p, 'lugar': lugar, 'tipo': u.get('tipo_txt') or '', 'ies': u.get('tipo_ies') or '',
                            'oferta': oferta(u) if n else '', 'anio': u['extra'].get('anio') or '', 'en_linea': bool(u['extra'].get('en_linea')),
                            'misma_ciudad': len(vecinas), 'vecinas': [v['nombre'] for v in vecinas[:5]], 'imp': IMP_Q.get(url, 0),
                            'datos': _plano(bloque_sc + bloque_sobre[len(bloque_et):], 2200), 'retenida': _ret, 'mejorable': url in MEJORABLES_Q,
                            'ya_valiosa': url in VALIOSAS_FUERA,   # el informe ya la ve valiosa si volviera: la IA va antes a las que no
                            'analisis': _plano(re.sub(r'<(table|details)\b.*?</\1>', ' ', bloque_an, flags=re.S), 1500),
                            'eter': eter_hechos(u, _clave), 'cifras_fuente': cifras_fuente(_clave),
                            'areas': [[a, len(grupos[a])] for a in orden_g[:6]],
                            'carreras': [c.get('n') for a in orden_g[:4] for c in grupos[a][:4] if c.get('n')][:14]}
    if p == 'Chile' and not u['extra'].get('cl_demre') and not fina:   # Chile sin oferta del DEMRE (ver _chile_oficial): fuera de Google y del sitemap
        fina = True
    if NUCLEO_ON and not fina and url not in NUCLEO: fina = True; NUCLEO_FUERA.append(url)
    if fina: FINAS.append(url)
    _est = u.get('estado')
    if _est in ('sin_licencia', 'cerrada', 'duplicada'):
        fina = True
        if _est == 'sin_licencia':
            _av = f'<b>Esta universidad no tiene licencia de SUNEDU para funcionar.</b> {e(u["extra"].get("acreditacion") or "")}.{"" if "admitir" in (u["extra"].get("acreditacion") or "") else " No puede admitir estudiantes nuevos."} Si estudias aquí, consulta a SUNEDU las opciones de traslado.'
        elif _est == 'cerrada':
            _av = '<b>Esta institución está cerrada o dejó de funcionar</b>, según el listado oficial de la Subsecretaría de Políticas Universitarias de Argentina (diciembre de 2024).'
        else:
            _bn = f'<a href="{BASE}{ps}/{u["dup_slug"]}/">{e(u["duplicada_de"])}</a>' if u.get('dup_slug') else e(u['duplicada_de'])
            _av = (f'<b>Esta institución aparecía dos veces en NEXUS.</b> Hemos unido sus datos (oferta, cifras oficiales y web) en una sola ficha: {_bn}.' if u.get('dup_de') else
                   f'<b>Esta ficha es una copia antigua.</b> La información actualizada está en {_bn}.')
        bloque_c = f'<section class="card aviso-estado" id="estado"><h2>Estado oficial</h2><p class="aviso">{_av}</p></section>' + (bloque_c if _est == 'cerrada' or (_est == 'sin_licencia' and n) else '')
    h = cabeza(tit, desc_meta, f'{SITIO}{BASE}{ps}/{u["dup_slug"]}/' if u.get('dup_de') and u.get('dup_slug') else url, og_img=commons(u.get('foto_archivo') or u.get('foto_ciudad'), 1280, local=False) if (u.get('foto_archivo') or u.get('foto_ciudad')) else None, jsonld=jl, robots='noindex,follow' if fina and not (u.get('dup_de') and u.get('dup_slug')) else None, precarga=commons(u.get('foto_archivo') or u.get('foto_ciudad'), 960) or None) + topbar('espana' if es_es else 'paises') + f'''
<main><section class="hero ficha-h{' con-foto' if hf else ''}"{hf}><div class="wrap">{migas(("Universidades", BASE), (p, f"{BASE}{ps}/"), *([(u["ciudad"], f"{BASE}{ps}/ciudad/{slug(u['ciudad'])}/")] if u["ciudad"] and vecinas and p != "Estados Unidos" else []), (u["nombre"], ""))}
<div class="fila" style="margin-top:16px"><span class="mono" aria-hidden="true">{e(u["extra"].get("acronimo") or iniciales(u["nombre"]))[:5]}</span><div><h1 style="margin:0">{e(u["nombre"])}</h1></div></div>
<ul class="meta">{''.join(meta)}</ul>{f'<p class="lead" style="margin-top:14px">{e(u["descripcion"])}</p>' if u["descripcion"] else ''}
<div class="acc">{f'<a class="btn btn-luz" href="{e(u["web"])}" target="_blank" rel="noopener nofollow">Web oficial ↗</a>' if u["web"] else ''}<button type="button" class="btn btn-claro" data-guardar data-id="{ps}/{u["slug"]}" data-n="{e(u["nombre"])}" data-url="{BASE}{ps}/{u["slug"]}/" aria-pressed="false">☆ Guardar</button>{'<a class="btn btn-claro" href="#carreras">Ver ' + palabra + '</a>' if n else ''}<a class="btn btn-claro" href="{BASE}comparar/?u={ps}/{u["slug"]}">Comparar con otra</a>{f'<a class="btn btn-claro" href="/en/universities/{u["slug"]}/" hreflang="en" lang="en">English</a>' if es_es and u["slug"] in ES_CON_EN else ''}</div>
{cred}</div></section>
<div class="wrap"><div class="ficha"><div>{bloque_sc}{bloque_sobre}{bloque_c}{bloque_an}{bloque_ia(url) or bloque_auto(u, orden_g, grupos)}</div>
<aside><section class="card"><h2>Datos</h2>{datos_html}</section>{cta}{cerca}</aside></div>
<p class="fuente">{CL_SIN_FUENTE if p == "Chile" and not u["extra"].get("cl_demre") else fuente_pais(p)} </p>
<div class="reportar"><span>¿Algún dato no es correcto o un enlace no funciona?</span><button type="button" class="btn btn-borde" data-reportar data-tipo="dato" data-ref="{e(u["nombre"] + " (" + p + ")")}">⚑ Reportar un error</button></div>{destaca}</div>
</main>''' + pie()
    if bloque_an and 8 <= _FES.datos_de(h) < 20:   # entre 8 y 19 datos el medidor la ve «mejorable»: tablas completas si hay más filas reales
        _b2 = _FES.bloque(globals(), u, vecinas, amplio=True)
        if _b2 != bloque_an: h = h.replace(bloque_an, _b2, 1)
    escribir(f'{ps}/{u["slug"]}/index.html', h)
    if not fina: URLS.append((url, '0.7' if n else '0.5'))


def limpiar_titulo(t):
    t = re.sub(r'\s+', ' ', t or '').strip()
    t = re.sub(r'^(Doble )?Grado (Universitario )?(en|de) ', '', t, flags=re.I)
    t = re.sub(r'\s*/\s*(Bachelor|Degree|Double).*$', '', t, flags=re.I)
    t = re.sub(r'\s*\((Bachelor|Degree)[^)]*\)', '', t, flags=re.I)
    t = re.sub(r'\s+(por|de) la Universidad.*$', '', t, flags=re.I)
    return t[:1].upper() + t[1:]


def nc_analisis(k, nombre, lst, MED_G, NOM_G):
    """23/12/2026: lo que dicen las notas de corte de ESTA carrera (mediana, dispersión, comunidades, plazas libres) frente a todas
    las demás carreras con nota en España, y las carreras con una exigencia parecida de su misma área. Cada página dice cosas
    distintas porque salen de sus propias notas."""
    notas = [f['nota'] for f in lst]; n = len(notas)
    srt = sorted(notas); med = MED_G[k]
    todas = sorted(MED_G.values())
    pct = round(sum(1 for v in todas if v < med) / len(todas) * 100)
    fr = []
    if pct >= 90: fr.append(f'Con una mediana de {fmt_nota(med)}, es de las carreras más exigentes de España: su nota típica supera a la del {pct} % de los {fmt(len(todas))} grados con nota de corte.')
    elif pct >= 60: fr.append(f'Su nota típica (la mediana de sus {n} universidades) es {fmt_nota(med)}, por encima del {pct} % de los {fmt(len(todas))} grados con nota de corte en España.')
    elif pct >= 30: fr.append(f'La mediana de sus {n} notas de corte es {fmt_nota(med)}, en la zona media: más alta que en el {pct} % de los {fmt(len(todas))} grados con nota en España.')
    else: fr.append(f'Es una carrera accesible: la mediana de sus {n} notas de corte es {fmt_nota(med)}, por debajo de la del {100 - pct} % de los {fmt(len(todas))} grados con nota en España.')
    rango = srt[-1] - srt[0]
    if rango >= 4: fr.append(f'Entre la universidad más exigente y la más accesible hay {fmt_nota(round(rango, 2))} puntos: elegir bien dónde solicitar plaza cambia mucho las opciones.')
    elif rango <= 1.2 and n >= 3: fr.append(f'Las notas están muy juntas (solo {fmt_nota(round(rango, 2))} puntos entre la más alta y la más baja): entrar cuesta casi lo mismo en todas.')
    else: fr.append(f'La diferencia entre la nota más alta y la más baja es de {fmt_nota(round(rango, 2))} puntos.')
    libres = [f for f in lst if f['nota'] <= 5.0]
    if libres: fr.append(f'En {len(libres)} {"centro" if len(libres) == 1 else "centros"} ({", ".join(sorted({f["universidad"] for f in libres})[:3])}) la nota fue 5: quedaron plazas libres y entró cualquiera que aprobara el acceso.')
    altos = sum(1 for v in notas if v >= 12)
    if altos: fr.append(f'{altos} de sus {n} notas de corte {"pasa" if altos == 1 else "pasan"} de 12, algo que solo se alcanza con muy buena nota en la fase específica.')
    ccaa = collections.defaultdict(list)
    for f in lst: ccaa[f.get('ccaa') or ''].append(f['nota'])
    ccaa.pop('', None)
    if len(ccaa) >= 3:
        orden = sorted(((sum(v) / len(v), c, len(v)) for c, v in ccaa.items()), reverse=True)
        fr.append(f'Se puede estudiar en {len(ccaa)} comunidades; la media más alta está en {orden[0][1]} ({fmt_nota(round(orden[0][0], 2))}) y la más baja en {orden[-1][1]} ({fmt_nota(round(orden[-1][0], 2))}).')
    elif len(ccaa) == 1: fr.append(f'Todas las plazas con nota están en {next(iter(ccaa))}.')
    if n >= 4:
        dif = [f for f in lst if f['nota'] >= med + 1.5]; fac = [f for f in lst if f['nota'] <= med - 1.5]
        _l = lambda xs: ', '.join(x['universidad'] + ' (' + fmt_nota(x['nota']) + ')' for x in xs)
        if fac: fr.append(f'Si tu nota se queda corta, {_l(fac[-3:][::-1])} ' + ('pidió' if len(fac) == 1 else 'pidieron') + ' al menos un punto y medio menos que la mediana.')
        if dif: fr.append(f'En el otro extremo, {_l(dif[:3])} ' + ('exigió' if len(dif) == 1 else 'exigieron') + ' punto y medio más o algo más.')
    barras_cc = ''
    if len(ccaa) >= 2:
        _o = sorted(((round(sum(v) / len(v), 2), c, len(v)) for c, v in ccaa.items()), reverse=True)
        barras_cc = ('<h3 style="margin-top:18px">Nota media por comunidad</h3><ul class="inv-campos">' + ''.join(
            f'<li><span>{e(c)} <small>({k} {"centro" if k == 1 else "centros"})</small></span><b>{fmt_nota(m_)}</b><i style="--v:{max(4, round((m_ - 5) / 9 * 100))}%"></i></li>' for m_, c, k in _o) + '</ul>')
    # carreras de su misma área con una mediana parecida
    amb = ambito({'n': nombre.replace('Doble grado: ', '')})
    cerca = sorted((abs(v - med), kk) for kk, v in MED_G.items() if kk != k and ambito({'n': NOM_G[kk].replace('Doble grado: ', '')}) == amb)[:4]
    lis = ''.join(f'<li><a href="{BASE}notas-de-corte/{kk}/">{e(doble_corto(NOM_G[kk]))}</a><small>mediana {fmt_nota(MED_G[kk])}</small></li>' for _, kk in cerca)
    cajas = [('📊', fmt_nota(med), 'mediana de sus notas'), ('↕️', fmt_nota(round(rango, 2)), 'puntos entre la más alta y la más baja'), ('🗺️', str(len(ccaa) or 1), 'comunidades con nota'), ('🏁', f'{pct} %', 'de las carreras piden menos')]
    caj = ''.join(f'<li class="c{i % 6 + 1}"><span class="ico" aria-hidden="true">{a}</span><b>{e(b)}</b><span>{e(c)}</span></li>' for i, (a, b, c) in enumerate(cajas))
    return (f'<section class="card eter investigacion" style="margin-top:24px"><h2>Qué dicen estas notas de {e(doble_corto(nombre))}</h2><p>{e(" ".join(fr))}</p><ul class="eter-cajas">{caj}</ul>{barras_cc}'
            + (f'<h3 style="margin-top:18px">Carreras de {e(amb.lower())} con una exigencia parecida</h3><ul class="cercanas">{lis}</ul>' if lis else '')
            + '<p class="sub">La mediana es la nota del centro que queda en medio de la lista: la mitad pide más y la mitad pide menos. Calculado por AURZANE con las notas oficiales de este curso.</p></section>')


def notas_de_corte():
    filas = [f for f in NC['filas'] if f.get('nota')]
    if not filas: return
    u_cod = {u['extra'].get('cod'): u for u in por_pais.get('España', []) if u['extra'].get('cod')}
    grupos = collections.defaultdict(list)
    for f in filas:
        nombre = limpiar_titulo(f['titulo'])
        if f.get('nivel') == 'GRADOD' or ' y ' in nombre and f['titulo'].lower().startswith('doble'):
            nombre = 'Doble grado: ' + nombre
        grupos[slug(nombre)].append((nombre, f))
    idx = []
    # 23/12/2026 (informe de calidad: páginas de notas de corte casi iguales): cada carrera se compara con todas las demás
    _med = lambda xs: (sorted(xs)[len(xs) // 2] if len(xs) % 2 else sum(sorted(xs)[len(xs) // 2 - 1:len(xs) // 2 + 1]) / 2)
    MED_G = {k: round(_med([f['nota'] for _, f in lst]), 2) for k, lst in grupos.items() if len(lst) >= 2}
    NOM_G = {k: collections.Counter(n for n, _ in lst).most_common(1)[0][0] for k, lst in grupos.items() if len(lst) >= 2}
    for k, lst in grupos.items():
        if len(lst) < 2: continue
        nombre = collections.Counter(n for n, _ in lst).most_common(1)[0][0]
        lst = sorted((f for _, f in lst), key=lambda f: -f['nota'])
        notas = [f['nota'] for f in lst]
        idx.append((nombre, k, len(lst), max(notas), min(notas)))
        filas_html = ''
        for i, f in enumerate(lst):
            u = u_cod.get(f.get('cod_univ'))
            uni = f'<a href="{BASE}espana/{u["slug"]}/">{e(f["universidad"])}</a>' if u else e(f['universidad'])
            filas_html += f'<tr><td class="num">{i + 1}</td><td><b>{uni}</b><small>{e(f["centro"] or "")}{" · centro adscrito" if f.get("tipo_centro") == "Adscrito" else ""}</small></td><td>{e(f["provincia"] or "")}<small>{e(f["ccaa"] or "")}</small></td><td class="nota">{fmt_nota(f["nota"])}</td></tr>'
        mx, mn = lst[0], lst[-1]
        tit = f'Nota de corte de {nombre} {NC_CURSO}: {len(lst)} universidades'
        desc = f'Notas de corte de {nombre} en {len(lst)} universidades públicas de España (curso {NC_CURSO}): la más alta es {fmt_nota(mx["nota"])} en la {mx["universidad"]} y la más baja {fmt_nota(mn["nota"])}. Datos oficiales del Ministerio.'
        resp = f'En el curso {NC_CURSO}, la nota de corte de {nombre} va de {fmt_nota(mn["nota"])} ({mn["universidad"]}) a {fmt_nota(mx["nota"])} ({mx["universidad"]}), sobre 14, en la convocatoria ordinaria y por el cupo general.'
        canon = f'{SITIO}{BASE}notas-de-corte/{k}/'
        jl = {'@context': 'https://schema.org', '@graph': [{'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': f'¿Cuál es la nota de corte de {nombre}?', 'acceptedAnswer': {'@type': 'Answer', 'text': resp}}]},
              {'@type': 'Dataset', 'name': tit, 'description': desc, 'url': canon, 'creator': {'@type': 'Organization', 'name': 'Ministerio de Ciencia, Innovación y Universidades'}, 'temporalCoverage': NC_CURSO, 'isAccessibleForFree': True,
               # datos públicos de la Administración General del Estado: reutilización con atribución (CC BY 4.0, licencia por defecto de datos.gob.es)
               'license': 'https://creativecommons.org/licenses/by/4.0/', 'creditText': 'QEDU, Ministerio de Ciencia, Innovación y Universidades'}]}
        analisis = nc_analisis(k, nombre, lst, MED_G, NOM_G) + _CTX.nc_extra(globals(), k, nombre, lst, filas, MED_G, NOM_G)   # 23/12/2026: contexto.py
        h = cabeza(tit, desc, canon, jsonld=jl) + topbar('espana') + f"""
<main><section class="hero" style="padding-bottom:40px"><div class="wrap">{migas(("Universidades", BASE), ("España", BASE + "espana/"), ("Notas de corte", BASE + "notas-de-corte/"), (nombre, ""))}
<h1>Nota de corte de <em>{e(nombre)}</em></h1><p class="lead">{e(resp)}</p>
<div class="acc"><a class="btn btn-luz" href="/calculadora-nota-pau/">🧮 Calcula tu nota sobre 14</a><a class="btn btn-claro" href="{BASE}notas-de-corte/">Todas las notas de corte</a></div></div></section>
<div class="wrap"><section class="card" style="margin-top:24px"><h2>{len(lst)} universidades ordenadas por nota</h2>
<div class="scroll"><table class="tnc"><thead><tr><th>#</th><th>Universidad y centro</th><th>Provincia</th><th>Nota</th></tr></thead><tbody>{filas_html}</tbody></table></div>
<p class="aviso" style="margin-top:14px">Nota de corte final del curso {NC_CURSO} en la convocatoria ordinaria y el cupo general: la nota de admisión del último estudiante que entró. Cambia cada año según plazas y solicitudes. Las universidades privadas no publican nota de corte.</p></section>
{analisis}
<p class="fuente">Fuente: QEDU, Ministerio de Ciencia, Innovación y Universidades. Se actualiza automáticamente cada semana.</p></div></main>""" + pie()
        escribir(f'notas-de-corte/{k}/index.html', h)
        URLS.append((canon, '0.8'))
    idx.sort(key=lambda x: (-x[2], x[0]))
    # 24/11/2026: agrupado por ámbitos de conocimiento, con una foto real por ámbito (la pone v4_tema.js con data-foto),
    # y el 5 explicado: significa que entró cualquiera que aprobara el acceso, no que la carrera sea fácil.
    FOTO_AMB = {'Salud y bienestar': 'medico salud hospital', 'Educación': 'aula escuela colegio', 'Ingeniería, industria y construcción': 'obra construccion arquitectura',
                'Informática y telecomunicaciones': 'tecnologia software digital', 'Empresa, economía y derecho': 'dinero empresa trabajo', 'Ciencias naturales y matemáticas': 'laboratorio investigacion ciencia',
                'Ciencias sociales y comunicación': 'estudiantes universidad', 'Artes y humanidades': 'lectura libro', 'Agro, veterinaria y medio natural': 'naturaleza bosque',
                'Servicios: turismo, deporte y seguridad': 'deporte correr', 'Otras áreas': 'campus universidad'}
    por_amb = collections.defaultdict(list)
    for x in idx:
        por_amb[ambito({'n': x[0].replace('Doble grado: ', '')})].append(x)
    def nc_card(n, k, c, mx, mn):
        n = doble_corto(n)
        rango = f'de {fmt_nota(mn)} a {fmt_nota(mx)}' if mx != mn else (fmt_nota(mx) if mx > 5 else 'sin nota mínima')
        return (f'<li data-n="{e(slug(n))}"><a href="{BASE}notas-de-corte/{k}/"><b>{e(n)}</b><span class="nc-c">{c} universidades</span>'
                f'<span class="nc-r">{rango}</span><span class="nc-barra" style="--a:{(mn - 5) / 9 * 100:.0f}%;--b:{(mx - 5) / 9 * 100:.0f}%"></span></a></li>')
    top = ''.join(f'<section class="nc-amb" data-foto="{e(FOTO_AMB.get(a_, "universidad campus"))} {e(a_)}"><h2>{e(a_)}<small>{len(por_amb[a_])} grados</small></h2>'
                  f'<ul class="nc-grid">{"".join(nc_card(*x) for x in por_amb[a_])}</ul></section>'
                  for a_ in sorted(por_amb, key=lambda a_: (a_ == 'Otras áreas', -sum(x[2] for x in por_amb[a_]))))
    tit = f'Notas de corte {NC_CURSO} de todas las carreras en España'
    desc = f'Consulta las notas de corte oficiales del curso {NC_CURSO} de {len(idx)} grados en las universidades públicas de España: Medicina, Psicología, Enfermería, Derecho y más. Busca tu carrera y compara.'
    h = cabeza(tit, desc, f'{SITIO}{BASE}notas-de-corte/') + topbar('espana') + f"""
<main><section class="hero" style="padding-bottom:40px"><div class="wrap">{migas(("Universidades", BASE), ("España", BASE + "espana/"), ("Notas de corte", ""))}
<h1>Notas de corte <em>{NC_CURSO}</em></h1><p class="lead">{e(desc)}</p>
<div class="busca" style="max-width:560px"><input type="search" id="ncBusca" placeholder="Busca una carrera: psicología, medicina, enfermería…" aria-label="Buscar carrera"></div>
<div class="acc" style="margin-top:14px"><a class="btn btn-luz" href="{BASE}que-puedo-estudiar/">🎯 ¿Qué puedo estudiar con mi nota?</a><a class="btn btn-claro" href="/calculadora-nota-pau/">🧮 Calcula tu nota sobre 14</a></div></div></section>
<div class="wrap"><p class="nc-ayuda">Cada carrera muestra en cuántas universidades públicas se puede estudiar y entre qué notas de admisión (sobre 14) se entró. La barra va de 5 a 14. Un 5 significa que entró cualquiera que aprobara el acceso: quedaron plazas libres.</p>
<div id="ncLista">{top}</div><p id="ncNada" class="nc-ayuda" hidden>No hay ninguna carrera con ese nombre. Prueba con una palabra más corta, por ejemplo «ingeniería».</p>
<p class="fuente">Fuente: QEDU, Ministerio de Ciencia, Innovación y Universidades. Actualización automática semanal.</p></div></main>
<script>(function(){{var i=document.getElementById('ncBusca'),l=document.querySelectorAll('#ncLista li'),g=document.querySelectorAll('#ncLista .nc-amb');
var n=function(t){{return t.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,'-');}};
i.addEventListener('input',function(){{var q=n(i.value),hay=0;l.forEach(function(x){{var v=!q||x.getAttribute('data-n').indexOf(q)>=0;x.hidden=!v;if(v)hay++;}});
g.forEach(function(s){{s.hidden=!s.querySelector('li:not([hidden])');}});document.getElementById('ncNada').hidden=hay>0;}});}})();</script>""" + pie()
    escribir('notas-de-corte/index.html', h)
    URLS.append((f'{SITIO}{BASE}notas-de-corte/', '0.9'))
    print('Notas de corte:', len(idx), 'páginas de carrera')


def doble_corto(n):
    """Solo para mostrar: «Doble grado: PCEO Grado en Derecho / Grado en Economía» → «Doble grado: Derecho + Economía» (la dirección no cambia)."""
    if not n.startswith('Doble grado:'): return n
    r = re.sub(r'\bPCEO\s*', '', n[len('Doble grado:'):]).strip()
    r = re.sub(r'\s*/\s*(Grado|Graduado/a|Graduada?o?)\s+en\s+', ' + ', r)
    r = re.sub(r'^(Grado|Graduado/a)\s+en\s+', '', r)
    r = re.sub(r'\s*/\s*', ' + ', r)
    return 'Doble grado: ' + r


def que_puedo_estudiar():
    """Buscador inverso: con tu nota de admisión, qué grados y universidades públicas te habrían admitido el último curso."""
    filas = [f for f in NC['filas'] if f.get('nota')]
    if not filas: return
    tit_l, uni_l, cc_l, lu_l, ix = [], [], [], [], {}
    def idx(lista, v, k):
        if (k, v) not in ix: ix[(k, v)] = len(lista); lista.append(v)
        return ix[(k, v)]
    # 24/11/2026: cada fila dice también el centro y la provincia (la misma carrera en dos campus parecía repetida)
    # y enlaza a la ficha de la universidad; las filas idénticas se cuentan una vez.
    u_cod = {u['extra'].get('cod'): u for u in por_pais.get('España', []) if u['extra'].get('cod')}
    uslug = []
    datos, vistos = [], set()
    for f in filas:
        nombre = limpiar_titulo(f['titulo'])
        if f.get('nivel') == 'GRADOD': nombre = 'Doble grado: ' + nombre
        lugar = ' · '.join(x for x in ((f.get('centro') or '') + (' (adscrito)' if f.get('tipo_centro') == 'Adscrito' else ''), f.get('provincia') or '') if x)
        clave = (nombre, f['universidad'], lugar, round(f['nota'], 3))
        if clave in vistos: continue
        vistos.add(clave)
        ui = idx(uni_l, f['universidad'], 'u')
        if ui == len(uslug): uslug.append((u_cod.get(f.get('cod_univ')) or {}).get('slug', ''))
        datos.append([idx(tit_l, doble_corto(nombre), 't'), ui, idx(cc_l, f.get('ccaa') or '', 'c'), round(f['nota'], 3), idx(lu_l, lugar, 'l')])
    datos.sort(key=lambda x: -x[3])
    js_datos = json.dumps({'t': tit_l, 'u': uni_l, 'us': uslug, 'c': cc_l, 'l': lu_l, 'd': datos}, ensure_ascii=False, separators=(',', ':'))
    opc = ''.join(f'<option>{e(c)}</option>' for c in sorted(c for c in cc_l if c))
    tit = f'¿Qué carrera puedo estudiar con mi nota? Buscador {NC_CURSO}'
    desc = f'Pon tu nota de admisión sobre 14 y descubre en qué grados y universidades públicas de España habrías entrado con las notas de corte oficiales del curso {NC_CURSO}. Filtra por comunidad autónoma y carrera.'
    canon = f'{SITIO}{BASE}que-puedo-estudiar/'
    jl = {'@context': 'https://schema.org', '@graph': [{'@type': 'WebApplication', 'name': '¿Qué puedo estudiar con mi nota?', 'url': canon, 'applicationCategory': 'EducationalApplication', 'operatingSystem': 'Web', 'inLanguage': 'es', 'isAccessibleForFree': True},
          {'@type': 'FAQPage', 'mainEntity': [
              {'@type': 'Question', 'name': '¿Qué carreras puedo estudiar con un 8?', 'acceptedAnswer': {'@type': 'Answer', 'text': 'Con una nota de admisión de 8 sobre 14 se entra en muchos grados de ciencias sociales, humanidades, ingenierías y educación en universidades públicas. Pon tu nota en el buscador para ver la lista exacta según las notas de corte del último curso.'}},
              {'@type': 'Question', 'name': '¿Qué nota se pone, la de acceso o la de admisión?', 'acceptedAnswer': {'@type': 'Answer', 'text': 'La nota de admisión, sobre 14: la de acceso (60% Bachillerato y 40% fase general) más las ponderaciones de la fase específica para cada grado. Si no la sabes, calcúlala con la calculadora de nota de la PAU.'}}]}]}
    h = cabeza(tit + ' | AURZANE NEXUS', desc, canon, jsonld=jl) + topbar('espana') + f"""
<main><section class="hero" style="padding-bottom:40px"><div class="wrap">{migas(("Universidades", BASE), ("España", BASE + "espana/"), ("Notas de corte", BASE + "notas-de-corte/"), ("¿Qué puedo estudiar?", ""))}
<h1>¿Qué puedo estudiar <em>con mi nota</em>?</h1><p class="lead">{e(desc)}</p>
<div class="qpe-form">
<label>Tu nota de admisión<span><input type="number" id="qNota" min="5" max="14" step="0.001" value="9" inputmode="decimal"><b>/ 14</b></span></label>
<label>Comunidad<span><select id="qCc"><option value="">Toda España</option>{opc}</select></span></label>
<label>Carrera (opcional)<span><input type="search" id="qTxt" placeholder="psicología, enfermería, ingeniería…"></span></label>
</div>
<div class="acc" style="margin-top:14px"><a class="btn btn-claro" href="/calculadora-nota-pau/">🧮 No sé mi nota: calcúlala</a></div></div></section>
<div class="wrap"><section class="card" style="margin-top:24px">
<div class="qpe-res" id="qRes" aria-live="polite"></div>
<div class="seg qpe-tabs" id="qTab"><button type="button" data-v="si" aria-pressed="true">Te llega la nota</button><button type="button" data-v="casi" aria-pressed="false">Te falta poco (menos de 0,5)</button></div>
<div class="scroll"><table class="tnc"><thead><tr><th>Grado</th><th>Universidad</th><th>Nota de corte</th></tr></thead><tbody id="qTabla"></tbody></table></div>
<button class="btn" id="qMas" type="button" hidden style="margin-top:14px;border:1px solid var(--border);color:var(--text)">Ver más</button>
<p class="aviso" style="margin-top:14px">Notas de corte finales del curso {NC_CURSO}, convocatoria ordinaria y cupo general, en universidades públicas. Cada año cambian según plazas y solicitudes, así que tómalo como orientación. Las privadas no publican nota de corte.</p></section>
<p class="fuente">Fuente: QEDU, Ministerio de Ciencia, Innovación y Universidades. Actualización automática semanal.</p></div></main>
<style>.qpe-form{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin-top:22px;max-width:900px}}
.qpe-form label{{display:block;font-size:.85rem;font-weight:600;opacity:.9}}.qpe-form span{{display:flex;align-items:center;gap:8px;margin-top:6px;background:#fff;border-radius:14px;padding:4px 12px;box-shadow:0 14px 30px -14px rgba(0,0,0,.45)}}
.qpe-form input,.qpe-form select{{flex:1;width:100%;border:0;background:transparent;font:600 1.05rem var(--sans);color:#1d1915;padding:10px 0;min-width:0}}.qpe-form b{{color:#655b50}}
#qNota{{font:700 1.5rem var(--serif,Georgia,serif)}}
.qpe-res{{font-size:1.05rem;margin-bottom:14px}}.qpe-res b{{font:700 1.6rem var(--serif,Georgia,serif);color:var(--accent-text)}}
.qpe-tabs{{display:inline-flex;gap:6px;margin-bottom:12px}}.qpe-tabs button{{border:1px solid var(--border);background:transparent;border-radius:99px;padding:8px 14px;font:600 .9rem var(--sans);color:var(--text-dim);cursor:pointer}}
.qpe-tabs button[aria-pressed="true"]{{background:var(--accent-text);color:#fff;border-color:transparent}}
@media (max-width:760px){{.qpe-form{{grid-template-columns:1fr}}}}</style>
<script>(function(){{var D={js_datos};
var $=function(i){{return document.getElementById(i);}},tab='si',lim=150,n=function(t){{return t.normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase();}};
var nt=D.t.map(n),f=function(x){{return x.toLocaleString('es-ES',{{maximumFractionDigits:3}});}};
function pintar(){{var nota=parseFloat(String($('qNota').value).replace(',','.'))||0,cc=$('qCc').value,q=n($('qTxt').value.trim());
var si=[],casi=[],grados={{}};D.d.forEach(function(r){{if(cc&&D.c[r[2]]!==cc)return;if(q&&nt[r[0]].indexOf(q)<0)return;if(r[3]<=nota){{si.push(r);grados[r[0]]=1;}}else if(r[3]-nota<=0.5)casi.push(r);}});
$('qRes').innerHTML='Con un <b>'+f(nota)+'</b> habrías entrado en <b>'+si.length.toLocaleString('es-ES')+'</b> '+(si.length===1?'opción':'opciones')+' ('+Object.keys(grados).length.toLocaleString('es-ES')+(Object.keys(grados).length===1?' grado':' grados distintos')+')'+(cc?' en '+cc:'')+'. Te faltó poco en '+casi.length.toLocaleString('es-ES')+'.';
var l=(tab==='si'?si:casi.slice().reverse()),h='';l.slice(0,lim).forEach(function(r){{var us=D.us[r[1]],un=us?'<a href="{BASE}espana/'+us+'/">'+D.u[r[1]]+'</a>':D.u[r[1]];h+='<tr><td><b>'+D.t[r[0]]+'</b></td><td>'+un+'<small>'+(D.l[r[4]]?D.l[r[4]]+(D.l[r[4]].indexOf(D.c[r[2]].split(' ')[0])<0?' · '+D.c[r[2]]:''):D.c[r[2]])+'</small></td><td class="nota">'+f(r[3])+'</td></tr>';}});
$('qTabla').innerHTML=h||'<tr><td colspan="3">No hay resultados con estos filtros.</td></tr>';$('qMas').hidden=l.length<=lim;}}
['qNota','qCc','qTxt'].forEach(function(i){{$(i).addEventListener('input',function(){{lim=150;pintar();}});}});
$('qTab').addEventListener('click',function(e){{var b=e.target.closest('button');if(!b)return;tab=b.getAttribute('data-v');lim=150;$('qTab').querySelectorAll('button').forEach(function(x){{x.setAttribute('aria-pressed',x===b);}});pintar();}});
$('qMas').addEventListener('click',function(){{lim+=150;pintar();}});
var u=new URLSearchParams(location.search);if(u.get('nota'))$('qNota').value=u.get('nota');if(u.get('carrera')||u.get('q'))$('qTxt').value=u.get('carrera')||u.get('q');if(u.get('cc'))$('qCc').value=u.get('cc');pintar();}})();</script>""" + pie()
    escribir('que-puedo-estudiar/index.html', h)
    URLS.append((canon, '0.9'))
    print('Qué puedo estudiar:', len(datos), 'filas')


def mi_lista():
    h = cabeza('Mi lista de universidades | AURZANE NEXUS', 'Tus universidades guardadas, comparadas lado a lado.', SITIO + BASE + 'mi-lista/', robots='noindex,follow') + topbar('lista') + f'''
<main><section class="hero" style="padding-bottom:36px"><div class="wrap">{migas(("Universidades", BASE), ("Mi lista", ""))}<h1>Mi <em>lista</em></h1><p class="lead">Las universidades que guardas, comparadas lado a lado. Se guardan en este dispositivo. Para ver también las carreras que tienen en común, usa el <a href="{BASE}comparar/">comparador</a>.</p></div></section>
<div class="wrap" style="margin-top:26px"><div id="miLista"><p class="sub">Cargando…</p></div></div></main>''' + pie()
    escribir('mi-lista/index.html', h)


def comparar():
    """Comparador de universidades (17/11/2026, etapa 3 de la auditoría, tarea 40): hasta 3 universidades de
    cualquier país lado a lado, con las carreras que tienen en común y, en España, su nota de corte. Enlace
    compartible (?u=pais/slug,pais/slug). Todo sale de los mismos datos oficiales del catálogo."""
    desc = 'Compara gratis hasta 3 universidades de cualquier país: ranking mundial, número de carreras, carreras en común y nota de corte en España.'
    h = cabeza('Comparador de universidades del mundo: ranking y carreras | AURZANE NEXUS', desc, SITIO + BASE + 'comparar/') + topbar('comparar') + f'''
<main><section class="hero" style="padding-bottom:36px"><div class="wrap">{migas(("Universidades", BASE), ("Comparar", ""))}<h1>Compara <em>universidades</em></h1><p class="lead">Elige hasta tres universidades de cualquier país y míralas lado a lado: ranking mundial, cuántas carreras ofrecen y qué carreras tienen en común.</p></div></section>
<div class="wrap" style="margin-top:26px">
<div class="card" id="cmpElegir"><h2 style="margin-top:0">Elige las universidades</h2>
<div class="cmp-campos">{''.join(f'<div class="cmp-campo"><label for="cmpQ{i}">Universidad {i + 1}</label><input id="cmpQ{i}" type="search" autocomplete="off" placeholder="Escribe el nombre o la ciudad" data-i="{i}"><ul class="cmp-sug" id="cmpS{i}" role="listbox" hidden></ul></div>' for i in range(3))}</div>
<p class="sub" style="margin:12px 0 0">Los datos salen de los registros oficiales de cada país. <a href="{BASE}acerca/">Fuentes y método</a>.</p></div>
<div id="comparador" style="margin-top:22px"></div>
{_CTX.comparar_populares(globals())}
</div></main>''' + pie()
    escribir('comparar/index.html', h)
    URLS.append((SITIO + BASE + 'comparar/', '0.8'))


def anunciate():
    """Destaca tu universidad (17/11/2026, etapa 4, tarea 46): página para universidades que quieran aparecer
    destacadas. Cifras reales del catálogo, calculadas en cada publicación. Las solicitudes llegan por el
    formulario de contacto de aurzane.com (mismo buzón y mismo registro privado); no hay pagos en la web."""
    n_pais = len(ORDEN_P); n_rank = sum(1 for u in UNIS if rank_de(u))
    activas = len(PATRO)
    desc = f'Destaca tu universidad en AURZANE NEXUS ante estudiantes que comparan {mas(TOTAL_U)} universidades de {n_pais} países: etiqueta Patrocinado, primeras posiciones y enlace a admisión.'
    cifras = [(aprox(TOTAL_U), 'universidades e institutos con ficha propia'), (aprox(TOTAL_C), 'opciones de estudio (carreras y posgrados en cada universidad)'), (str(n_pais), 'países'), (fmt(n_rank), 'fichas con ranking mundial')]
    precio_html = ''
    if PRECIO.get('mes'):
        precio_html = (f'<section class="card" id="precio"><h2>Precio</h2><div class="precios"><div class="precio"><b>{PRECIO["mes"]} €</b><span>al mes por universidad</span></div>'
                       + (f'<div class="precio"><b>{PRECIO["anio"]} €</b><span>al año: {12 * PRECIO["mes"] - PRECIO["anio"]} € menos que pagando mes a mes</span></div>' if PRECIO.get('anio') else '') + '</div>'
                       + (f'<p><b>Los primeros {PRECIO["prueba_dias"]} días son gratis</b> y sin compromiso: si no te convence, no pagas nada y tu ficha vuelve a ser normal sola.</p>' if PRECIO.get('prueba_dias') else '')
                       + '<p class="sub" style="margin:8px 0 0">IVA no incluido. Pagas en línea con tarjeta, Google Pay, Apple Pay, Link, Revolut Pay, adeudo SEPA o transferencia, y recibes la factura al momento. Sin permanencia: la cancelas cuando quieras. Otros portales de estudios cobran entre 100 y 130 € al mes por un solo programa destacado.</p></section>')
    h = cabeza(f'Destaca tu universidad entre {mas(TOTAL_U)} universidades de {n_pais} países | AURZANE NEXUS', desc, SITIO + BASE + 'anunciate/') + topbar() + f'''
<main><section class="hero" style="padding-bottom:36px"><div class="wrap">{migas(("Universidades", BASE), ("Destaca tu universidad", ""))}<h1>Destaca tu <em>universidad</em></h1><p class="lead">Llega a quien está eligiendo carrera justo cuando compara universidades. Tu ficha sale primero en su país y su ciudad, con la etiqueta «Patrocinado» y un botón directo a tu página de admisión.</p></div></section>
<div class="wrap" style="max-width:900px;margin-top:30px">
<section class="card"><h2>El catálogo hoy</h2><dl class="datos cifras-anun">{''.join(f'<div><dt>{t}</dt><dd><b>{n}</b></dd></div>' for n, t in cifras)}</dl><p class="sub" style="margin:10px 0 0">Datos de hoy, {HOY.strftime('%d/%m/%Y')}: se recalculan solos en cada publicación.</p></section>
<section class="card"><h2>Qué incluye</h2><ul class="lista-anun">
<li><b>Primeras posiciones</b> en el listado de tu país y de tu ciudad.</li>
<li><b>Etiqueta «Patrocinado»</b> visible en la tarjeta y en la ficha. Siempre se indica que es publicidad.</li>
<li><b>Botón a tu página de admisión</b> en la ficha, con UTM para que midas las visitas en tu analítica.</li>
<li><b>Sin tocar los datos</b>: el ranking mundial, las carreras y las notas de corte salen de fuentes oficiales y no se pueden comprar.</li></ul></section>
{precio_html}
<section class="card" id="solicitar"><h2>{"Empieza con tu mes gratis" if PRECIO.get("prueba_dias") else "Solicitar información"}</h2>
<form id="formAnun" class="form-anun"><input type="text" name="web" tabindex="-1" autocomplete="off" class="vh" aria-hidden="true">
<label>Universidad<input name="universidad" id="anunU" required maxlength="160" list="anunL" autocomplete="off" placeholder="Empieza a escribir y elígela de la lista"><datalist id="anunL"></datalist></label><input type="hidden" name="id" id="anunId">
<label>Tu nombre y cargo<input name="nombre" required maxlength="120"></label>
<label>Correo institucional<input type="email" name="correo" required maxlength="160"></label>
<label>Página de admisión<input type="url" name="admision" required maxlength="300" placeholder="https://"></label>
<label>Frase para tu ficha (opcional)<input name="texto" maxlength="90" placeholder="Por ejemplo: Matrícula abierta para septiembre"></label>
<label>Mensaje (opcional)<textarea name="mensaje" rows="4" maxlength="2000" placeholder="Países o ciudades que te interesan, fechas de tu campaña de admisión…"></textarea></label>
<label class="chk"><input type="checkbox" name="acepto" required> Acepto la <a href="https://aurzane.com/privacidad.html" target="_blank" rel="noopener">política de privacidad</a></label>
<button type="submit" class="btn btn-osc">Enviar solicitud</button><p id="anunRes" class="sub" aria-live="polite"></p></form></section>
</div></main>
<script>(function(){{var f=document.getElementById('formAnun'),U=document.getElementById('anunU'),L=document.getElementById('anunL'),I=document.getElementById('anunId'),D=null,m=/[?&]u=([a-z0-9-]+[/][a-z0-9-]+)/.exec(location.search);
function idDe(x){{return D.p[x[1]][0]+'/'+x[2]}}
function norm(t){{return (t||'').toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'')}}
function resolver(){{I.value='';if(!D)return;var v=U.value.trim();D.u.some(function(x){{if(x[0]===v){{I.value=idDe(x);return true}}}})}}
fetch('{BASE}datos/indice.json').then(function(r){{return r.json()}}).then(function(d){{D=d;if(m){{d.u.some(function(x){{if(idDe(x)===m[1]){{U.value=x[0];I.value=m[1];return true}}}})}}}}).catch(function(){{}});
U.addEventListener('input',function(){{resolver();if(!D||U.value.length<3)return;var q=norm(U.value),n=0,h='';D.u.some(function(x){{if(norm(x[0]).indexOf(q)>=0){{h+='<option value="'+x[0].replace(/"/g,'&quot;')+'">'+D.p[x[1]][2]+'</option>';n++}}return n>=8}});L.innerHTML=h}});
U.addEventListener('change',resolver);
if(/[?&]pagado=1/.test(location.search)){{var ok=document.createElement('div');ok.className='anun-ok';ok.setAttribute('role','status');ok.innerHTML='<b>Pago recibido. Gracias.</b> Tu universidad sigue destacada y te hemos enviado la factura por correo. La suscripción se renueva sola y la puedes cancelar cuando quieras desde el enlace del correo.';var m=document.querySelector('main')||document.body;m.insertBefore(ok,m.firstChild);ok.scrollIntoView();}}
f.addEventListener('submit',function(ev){{ev.preventDefault();resolver();var r=document.getElementById('anunRes');if(!I.value){{r.textContent='Elige tu universidad de la lista que aparece al escribir.';U.focus();return}}
var d=Object.fromEntries(new FormData(f));d.acepto=d.acepto?1:0;r.textContent='Enviando…';
fetch('https://aurzane.com/patrocinio.php',{{method:'POST',headers:{{'Content-Type':'text/plain'}},body:JSON.stringify(d)}}).then(function(x){{return x.json()}}).then(function(j){{r.textContent=j.ok?(j.mensaje||'Recibido.'):(j.error||'No se pudo enviar.');if(j.ok)f.reset()}}).catch(function(){{r.textContent='No se pudo enviar. Escríbenos a hola@aurzane.com.'}})}});}})();</script>''' + pie()
    escribir('anunciate/index.html', h)
    URLS.append((SITIO + BASE + 'anunciate/', '0.3'))
    print('Patrocinios vigentes:', activas)


def acerca():
    filas = ''.join(f'<tr><td>{bandera(PAISES[p][0])} {e(p)}</td><td class="num">{fmt(len(por_pais[p]))}</td><td class="num">{fmt(sum(u["n"] for u in por_pais[p]))}</td><td>{NIVEL_LBL[nivel_pais(p)]}</td></tr>' for p in ORDEN_P)
    h = cabeza('Fuentes y método del catálogo de universidades | AURZANE NEXUS', 'De dónde salen los datos del catálogo de universidades de AURZANE NEXUS y cómo se actualizan.', SITIO + BASE + 'acerca/') + topbar() + f'''
<main><section class="hero" style="padding-bottom:36px"><div class="wrap">{migas(("Universidades", BASE), ("Fuentes y método", ""))}<h1>Fuentes y <em>método</em></h1><p class="lead">Cómo construimos el catálogo y de dónde sale cada dato.</p></div></section>
<div class="wrap" style="max-width:900px;margin-top:30px">
<section class="card" id="ranking"><h2>Ranking mundial</h2><p>El ranking que ves en cada ficha y en el <a href="{BASE}comparar/">comparador</a> sale de <a href="https://openalex.org" target="_blank" rel="noopener">OpenAlex</a>, un índice abierto (licencia CC0) de la producción científica de todas las instituciones del mundo. Ordenamos más de {fmt(RANK.get("_total") or 0)} instituciones educativas por el número de citas que reciben sus publicaciones y mostramos la posición mundial y la posición dentro de su país, junto al índice h. Mide impacto investigador, no la calidad de la docencia ni la empleabilidad, y no es el ranking QS ni el THE. Se actualiza solo cada mes{(" (último dato: " + RANK["_fecha"] + ")") if RANK.get("_fecha") else ""}.</p></section>
<section class="card"><h2>Fuentes</h2>
<p><b>España:</b> Registro de Universidades, Centros y Títulos (RUCT) del Ministerio de Ciencia, Innovación y Universidades. Incluimos los grados oficiales vigentes (publicados en el BOE o autorizados por la comunidad autónoma), con su rama, su campo de estudio, sus créditos y los municipios donde se imparten.</p>
<p><b>Ecuador:</b> registro oficial de instituciones y carreras vigentes de la SENESCYT.</p>
<p><b>Colombia:</b> SNIES del Ministerio de Educación Nacional (datos abiertos en datos.gov.co): instituciones activas y programas activos. En esa base el nombre del programa no viene bien, así que cada programa se muestra con el título oficial que otorga.</p>
<p><b>Perú:</b> SUNEDU (datos abiertos): universidades con su estado de licenciamiento y programas autorizados por sede.</p>
<p><b>Brasil:</b> INEP, Censo da Educação Superior: instituciones y cursos de graduación en actividad, con los nombres en portugués.</p>
<p><b>Chile:</b> oferta definitiva de programas del Proceso de Admisión del DEMRE (Universidad de Chile) y la Subsecretaría de Educación Superior, en los datos abiertos del Ministerio de Educación (licencia CC BY): carreras de las universidades del Sistema de Acceso con sus vacantes, ponderaciones y el puntaje del último seleccionado. Los institutos profesionales y centros de formación técnica aparecen sin listado de carreras hasta que haya una fuente que permita reutilizarlo.</p>
<p><b>Estados Unidos:</b> College Scorecard del Departamento de Educación.</p>
<p><b>Resto de países:</b> fuentes oficiales de cada país y webs de las propias instituciones. En los países añadidos más recientemente publicamos solo sus universidades principales, con su web oficial comprobada.</p>
<p>Actualizado el {HOY.strftime('%d/%m/%Y')}. ¿Ves un error? Escríbenos a <a href="mailto:hola@aurzane.com">hola@aurzane.com</a>.</p></section>
<section class="card"><h2>Cobertura por país</h2><div class="comp" style="border:0"><table><thead><tr><th>País</th><th>Instituciones</th><th>Carreras</th><th>Nivel de detalle</th></tr></thead><tbody>{filas}</tbody></table></div></section>
</div></main>''' + pie()
    escribir('acerca/index.html', h)
    URLS.append((SITIO + BASE + 'acerca/', '0.4'))



# ---------------------------------------------------------------- fotos reales del banco de AURZANE (Unsplash/Pexels con autor)
try:   # todos los mundos del banco: NEXUS primero y, para temas de trabajo (oficina, obra...), los de BUILD, LIVE o LEARN (07/12/2026)
    _b = json.load(open(os.path.join(os.path.dirname(os.path.dirname(AQUI)), 'banco', 'banco.json'), encoding='utf-8'))
    _BANCO_NX = dict(_b.get('nexus', {}))
    for _m in ('build', 'learn', 'live', 'general'):
        for _k, _v in (_b.get(_m) or {}).items(): _BANCO_NX.setdefault(_k, _v)
except Exception: _BANCO_NX = {}
_BANCO_USADAS = set()
def foto_banco(temas, ancho=1200, sin_gente=False):
    """(url, crédito) de una foto real del banco que no se haya usado ya en esta ejecución."""
    veto = re.compile(r'(text|words?|quote|sign|poster|portrait|selfie|close-up|face|beer|wine|party)' + (r'|woman|women|girl|\bman\b|\bmen\b|boy|person|people|student|child|kid|teen|sitting|standing|wearing|hair' if sin_gente else ''), re.I)
    for t in temas:
        for x in _BANCO_NX.get(t, []):
            k = x.get('r') or x.get('p')
            if not k or k in _BANCO_USADAS or veto.search(x.get('t', '')): continue
            _BANCO_USADAS.add(k)
            if x.get('r'): return x['r'] + f'?w={ancho}&q=60&fit=crop&auto=format', f'{x.get("a") or "Unsplash"} / Unsplash'
            return f'https://images.pexels.com/photos/{x["p"]}/pexels-photo-{x["p"]}.jpeg?auto=compress&cs=tinysrgb&w={ancho}', f'{x.get("a") or "Pexels"} / Pexels'
    return '', ''


# ---------------------------------------------------------------- preparar el acceso (sección de la app, 07/12/2026)
def acceso_pagina():
    """Cómo se entra a la universidad en cada país: examen, pasos, documentos, calendario y webs oficiales.
    Mismos datos que «Mi plan» de la app (univ/gen/acceso_app.json). Cada país con la foto de su universidad más citada."""
    try:
        A = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'acceso_app.json'), encoding='utf-8'))
    except Exception as ex:
        print('Acceso: sin datos', ex); return 0
    por_iso = {v[0]: k for k, v in PAISES.items()}
    li = lambda xs: ''.join(f'<li>{e(x)}</li>' for x in xs)
    tarjetas, n = [], 0
    G0 = A.get('_general') or {}   # países sin pasos propios: los generales (07/12/2026)
    for iso, d in A.items():
        if iso.startswith('_') or not isinstance(d, dict): continue
        d = dict(d, pasos=d.get('pasos') or G0.get('pasos') or [], documentos=d.get('documentos') or G0.get('documentos') or [])
        _ya = {x['url'] for x in d.get('enlaces') or []}
        d['enlaces'] = (d.get('enlaces') or []) + [{'t': nn, 'url': uu} for nn, uu in buscadores(iso) if uu not in _ya]
        p = por_iso.get(iso)
        if not p or p not in por_pais: continue
        n += 1
        top = sorted((u for u in por_pais[p] if u.get('foto_archivo')), key=lambda u: ((rank_de(u) or [1e9])[0], -u['n']))
        f = top[0] if top else None
        foto = f'<img src="{commons(f["foto_archivo"], 640)}" alt="{e(f["nombre"])}" loading="lazy">' if f else ''
        cred = f'<small class="ac-cred">Foto: {e(f["nombre"])} (Wikimedia Commons)</small>' if f else ''
        cal = ''.join(f'<li><b>{e(c.get("cuando", ""))}</b>: {e(c.get("que", ""))}</li>' for c in d.get('calendario') or [])
        enl = ''.join(f'<li><a href="{e(x["url"])}" target="_blank" rel="noopener">{e(x.get("t") or x["url"])} ↗</a></li>' for x in d.get('enlaces') or [])
        partes = [f'<div><h3>Pasos</h3><ol>{li(d.get("pasos") or [])}</ol></div>', f'<div><h3>Documentos que suelen pedir</h3><ul>{li(d.get("documentos") or [])}</ul></div>']
        if cal: partes.append(f'<div><h3>Calendario orientativo</h3><ul>{cal}</ul></div>')
        if enl: partes.append(f'<div><h3>Webs oficiales para prepararlo</h3><ul>{enl}</ul></div>')
        tarjetas.append(f'<details class="ac-pais" id="{iso}"><summary><span class="ac-foto">{foto}</span><span class="ac-tit"><b>{bandera(iso)}{e(p)}</b><small>{e(d.get("examen") or "Proceso de admisión de cada universidad")}</small></span></summary>'
                        f'<div class="ac-in">{"".join(partes)}<div class="ac-mas"><a class="btn btn-osc" href="{BASE}{PSLUG[p]}/">Ver universidades de {e(p)}</a></div>{cred}</div></details>')
    g = A.get('_general') or {}
    if g.get('pasos'):
        gf, gc = foto_banco(['graduacion', 'estudiantes'], 640)
        gimg = ('<img src="' + gf + '" alt="" loading="lazy">') if gf else ''
        gcred = ('<small class="ac-cred">Foto: ' + e(gc) + '</small>') if gc else ''
        tarjetas.append(f'<details class="ac-pais" id="otros"><summary><span class="ac-foto">{gimg}</span><span class="ac-tit"><b>Otros países</b><small>Los pasos que se repiten en casi todo el mundo</small></span></summary>'
                        f'<div class="ac-in"><div><h3>Pasos</h3><ol>{li(g.get("pasos") or [])}</ol></div><div><h3>Documentos que suelen pedir</h3><ul>{li(g.get("documentos") or [])}</ul></div>'
                        f'<div class="ac-mas"><a class="btn btn-osc" href="{BASE}paises/">Universidades por país</a></div>{gcred}</div></details>')
    hf, hc = foto_banco(['biblioteca', 'clase', 'estudiantes'], 1400)
    css = ('<style>.ac-lista{display:grid;gap:14px;margin-top:26px}'
           '.ac-pais{background:var(--surface);border:1px solid var(--border);border-radius:var(--radio);box-shadow:var(--sombra);overflow:hidden}'
           '.ac-pais>summary{list-style:none;cursor:pointer;display:grid;grid-template-columns:150px 1fr auto;gap:18px;align-items:center;padding-right:20px}'
           '.ac-pais>summary::-webkit-details-marker{display:none}.ac-pais>summary::after{content:"▾";font-size:1.1rem;color:var(--accent-text);transition:transform .2s}'
           '.ac-pais[open]>summary::after{transform:rotate(180deg)}'
           '.ac-foto{display:block;height:104px;overflow:hidden;background:var(--surface-2)}.ac-foto img{width:100%;height:100%;object-fit:cover;display:block}'
           '.ac-tit{display:flex;flex-direction:column;gap:3px;padding:12px 0}.ac-tit b{font-size:1.12rem;display:flex;align-items:center;gap:8px}.ac-tit small{color:var(--text-dim);font-size:.9rem}'
           '.ac-in{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:6px 30px;padding:6px 24px 22px;border-top:1px solid var(--border)}'
           '.ac-in h3{font-size:1rem;margin:16px 0 8px;color:var(--accent-text)}.ac-in ol,.ac-in ul{margin:0;padding-left:20px;line-height:1.55}.ac-in li{margin-bottom:5px}'
           '.ac-mas{grid-column:1/-1;margin-top:12px}.ac-cred{grid-column:1/-1;color:var(--text-dim);font-size:.75rem}'
           '@media (max-width:640px){.ac-pais>summary{grid-template-columns:96px 1fr auto;gap:12px}.ac-foto{height:84px}}</style>')
    js = ("<script>(function(){var z={'Europe/Madrid':'es','Atlantic/Canary':'es','America/Guayaquil':'ec','America/Lima':'pe','America/Mexico_City':'mx','America/Monterrey':'mx',"
          "'America/Cancun':'mx','America/Bogota':'co','America/Argentina/Buenos_Aires':'ar','America/Buenos_Aires':'ar','America/Santiago':'cl','America/Sao_Paulo':'br',"
          "'America/New_York':'us','America/Chicago':'us','America/Denver':'us','America/Los_Angeles':'us','Europe/London':'gb'};"
          "var iso=(location.hash||'').slice(1)||new URLSearchParams(location.search).get('pais')||'';"
          "if(!iso){try{iso=z[Intl.DateTimeFormat().resolvedOptions().timeZone]||''}catch(e){}}"
          "var d=iso&&document.getElementById(iso.toLowerCase());if(d&&d.tagName==='DETAILS'){d.open=true;d.parentNode.insertBefore(d,d.parentNode.firstChild);}})();</script>")
    h = cabeza('Cómo entrar a la universidad en cada país: examen, pasos y documentos | AURZANE NEXUS',
               'El examen de acceso, los pasos, los documentos y las fechas para entrar a la universidad en España, Latinoamérica, Brasil, Estados Unidos y Reino Unido, con las webs oficiales.',
               SITIO + BASE + 'acceso/', og_img=hf or None) + css + topbar() + f'''
<main><section class="hero{' con-foto' if hf else ''}"{f' style="--foto:url({chr(39)}{hf}{chr(39)})"' if hf else ''}><div class="wrap">{migas(("Universidades", BASE), ("Preparar el acceso", ""))}
<h1>Prepara tu <em>acceso</em> a la universidad</h1><p class="lead">Qué examen hay que hacer, los pasos, los documentos y las fechas en {n} países, con las webs oficiales para prepararlo.</p>
{f'<span class="credito-foto">📷 {e(hc)}</span>' if hc else ''}</div></section>
<div class="wrap" style="max-width:1000px"><div class="ac-lista">{''.join(tarjetas)}</div>
<p class="fuente">Las fechas y los requisitos cambian cada año: tómalos como orientación y confírmalos siempre en la web oficial del examen y de cada universidad. ¿Ves algo desactualizado? Escríbenos a <a href="mailto:hola@aurzane.com">hola@aurzane.com</a>.</p></div></main>{js}''' + pie()
    escribir('acceso/index.html', h)
    URLS.append((SITIO + BASE + 'acceso/', '0.6'))
    return n



# ---------------------------------------------------------------- secciones de la app con datos reales (07/12/2026)
# Datos: univ/data/secciones/ (univ/secciones_datos.py, cada semana). Sin datos, la página no se crea y la sección sigue «Pronto».
def _sec(nombre):
    try: return json.load(open(os.path.join(DATOS, 'secciones', nombre), encoding='utf-8'))
    except Exception: return None


_SEC_CSS = ('<style>.sx-lista{display:grid;gap:14px;margin-top:24px}'
            '.sx-card{background:var(--surface);border:1px solid var(--border);border-radius:var(--radio);box-shadow:var(--sombra);overflow:hidden}'
            '.sx-card>summary{list-style:none;cursor:pointer;display:grid;grid-template-columns:120px 1fr auto;gap:16px;align-items:center;padding-right:18px}'
            '.sx-card>summary::-webkit-details-marker{display:none}.sx-card>summary::after{content:"▾";color:var(--accent-text);transition:transform .2s}'
            '.sx-card[open]>summary::after{transform:rotate(180deg)}.sx-foto{display:block;height:92px;background:var(--surface-2);overflow:hidden}'
            '.sx-foto img{width:100%;height:100%;object-fit:cover;display:block}.sx-tit{display:flex;flex-direction:column;gap:3px;padding:10px 0}'
            '.sx-tit b{font-size:1.08rem;display:flex;gap:8px;align-items:center}.sx-tit small{color:var(--text-dim);font-size:.88rem}'
            '.sx-in{padding:4px 22px 20px;border-top:1px solid var(--border)}.sx-in p{margin:12px 0 6px}'
            '.sx-barras{display:grid;gap:9px;margin:14px 0}.sx-b{display:grid;grid-template-columns:minmax(120px,38%) 1fr auto;gap:10px;align-items:center;font-size:.9rem}'
            '.sx-b i{display:block;height:12px;border-radius:6px;background:var(--accent);min-width:3px}.sx-b em{font-style:normal;font-variant-numeric:tabular-nums;color:var(--text-dim)}'
            '.sx-b i.baja{background:#B26A00}.sx-chips{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 4px;padding:0;list-style:none}'
            '.sx-chips li{background:var(--surface-2);border:1px solid var(--border);border-radius:999px;padding:4px 10px;font-size:.84rem}'
            '.sx-niv{display:inline-block;border-radius:999px;padding:2px 10px;font-size:.78rem;font-weight:700;color:#fff}'
            '.sx-buscar{width:100%;max-width:520px;padding:12px 14px;border-radius:12px;border:1px solid var(--border);background:var(--surface);color:var(--text);font:inherit;margin-top:18px}'
            '.sx-leyenda{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px;margin-top:18px}'
            '.sx-leyenda div{background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:12px 14px;font-size:.88rem}'
            '.sx-sel{padding:10px 12px;border-radius:10px;border:1px solid var(--border);background:var(--surface);color:var(--text);font:inherit;min-width:220px}'
            '@media (max-width:640px){.sx-card>summary{grid-template-columns:84px 1fr auto;gap:10px}.sx-foto{height:76px}.sx-b{grid-template-columns:1fr auto}.sx-b i{grid-column:1/-1;order:3}}</style>')


def _sec_pagina(ruta, titulo, desc, h1, lead, temas, cuerpo, fuente, js=''):
    hf, hc = foto_banco(temas, 1400)
    h = cabeza(titulo, desc, SITIO + BASE + ruta + '/', og_img=hf or None) + _SEC_CSS + topbar() + f'''
<main><section class="hero{' con-foto' if hf else ''}"{f' style="--foto:url({chr(39)}{hf}{chr(39)})"' if hf else ''}><div class="wrap">{migas(("Universidades", BASE), (re.sub('<[^>]+>', '', h1), ""))}
<h1>{h1}</h1><p class="lead">{lead}</p>{f'<span class="credito-foto">📷 {e(hc)}</span>' if hc else ''}</div></section>
<div class="wrap" style="max-width:1000px">{cuerpo}<p class="fuente">{fuente}</p></div></main>{js}''' + pie()
    escribir(ruta + '/index.html', h)
    URLS.append((SITIO + BASE + ruta + '/', '0.6'))


_ZONAS_JS = ("var z={'Europe/Madrid':'ESP','Atlantic/Canary':'ESP','America/Guayaquil':'ECU','America/Lima':'PER','America/Mexico_City':'MEX','America/Monterrey':'MEX',"
             "'America/Bogota':'COL','America/Argentina/Buenos_Aires':'ARG','America/Buenos_Aires':'ARG','America/Santiago':'CHL','America/Sao_Paulo':'BRA',"
             "'America/New_York':'USA','America/Chicago':'USA','America/Los_Angeles':'USA','Europe/London':'GBR','America/Costa_Rica':'CRI','America/Panama':'PAN',"
             "'America/Montevideo':'URY','America/Asuncion':'PRY','America/La_Paz':'BOL','America/Caracas':'VEN','America/Guatemala':'GTM','America/El_Salvador':'SLV',"
             "'America/Tegucigalpa':'HND','America/Managua':'NIC','America/Santo_Domingo':'DOM','Europe/Lisbon':'PRT','Europe/Paris':'FRA','Europe/Berlin':'DEU','Europe/Rome':'ITA'};")
_NOM_ISO3 = {'ESP': 'España', 'ECU': 'Ecuador', 'PER': 'Perú', 'MEX': 'México', 'COL': 'Colombia', 'ARG': 'Argentina', 'CHL': 'Chile', 'BRA': 'Brasil', 'USA': 'Estados Unidos',
             'GBR': 'Reino Unido', 'CRI': 'Costa Rica', 'PAN': 'Panamá', 'URY': 'Uruguay', 'PRY': 'Paraguay', 'BOL': 'Bolivia', 'VEN': 'Venezuela', 'GTM': 'Guatemala',
             'SLV': 'El Salvador', 'HND': 'Honduras', 'NIC': 'Nicaragua', 'DOM': 'República Dominicana', 'PRT': 'Portugal', 'FRA': 'Francia', 'DEU': 'Alemania',
             'ITA': 'Italia', 'CAN': 'Canadá', 'AUS': 'Australia', 'NLD': 'Países Bajos', 'BEL': 'Bélgica', 'CHE': 'Suiza', 'AUT': 'Austria', 'IRL': 'Irlanda',
             'SWE': 'Suecia', 'NOR': 'Noruega', 'DNK': 'Dinamarca', 'FIN': 'Finlandia', 'POL': 'Polonia', 'GRC': 'Grecia', 'CZE': 'Chequia', 'HUN': 'Hungría',
             'ROU': 'Rumanía', 'JPN': 'Japón', 'KOR': 'Corea del Sur', 'CHN': 'China', 'IND': 'India', 'ZAF': 'Sudáfrica', 'MAR': 'Marruecos', 'TUR': 'Turquía',
             'PHL': 'Filipinas', 'IDN': 'Indonesia', 'THA': 'Tailandia', 'VNM': 'Vietnam', 'MYS': 'Malasia', 'EGY': 'Egipto', 'NZL': 'Nueva Zelanda', 'ISR': 'Israel'}
# qué grandes grupos de ocupación son la salida típica de cada nivel de estudios (CIUO-08 de la OIT)
_GRUPO_NIVEL = {'2': 'Salida típica de una carrera universitaria (grado, máster o doctorado)', '3': 'Salida típica de una carrera técnica o tecnológica',
                '1': 'Puestos de dirección: se llega con experiencia, a menudo tras una carrera universitaria'}


def _selector_pais(paises, id_sel):
    ops = sorted(((c, _NOM_ISO3[c]) for c in paises if c in _NOM_ISO3), key=lambda x: x[1])
    return f'<p style="margin-top:20px"><label for="{id_sel}"><b>País:</b></label> <select class="sx-sel" id="{id_sel}">' + ''.join(f'<option value="{c}">{e(n)}</option>' for c, n in ops) + '</select></p>', [c for c, _ in ops]


def _js_pais(id_sel, cls):
    return ('<script>(function(){' + _ZONAS_JS + f"var s=document.getElementById('{id_sel}');if(!s)return;var q=new URLSearchParams(location.search).get('pais');"
            "var d=(q||'').toUpperCase();if(!d){try{d=z[Intl.DateTimeFormat().resolvedOptions().timeZone]||''}catch(e){}}"
            "if(d&&s.querySelector('option[value=\"'+d+'\"]'))s.value=d;else if(s.querySelector('option[value=\"ESP\"]'))s.value='ESP';"
            f"function ver(){{document.querySelectorAll('.{cls}').forEach(function(x){{x.hidden=x.dataset.p!==s.value}})}}s.addEventListener('change',ver);ver();}})();</script>")


# Mosaico de fotos por tipo de trabajo (07/12/2026, petición de Adrián: que las secciones no vayan en blanco).
_GRUPO_FOTO = {'1': (['oficina'], '#283593'), '2': (['laboratorio', 'investigacion'], '#1F6F8B'), '3': (['tecnologia'], '#00796B'),
               '4': (['oficina', 'trabajo'], '#455A64'), '5': (['cocina', 'ciudad'], '#B26A00'), '6': (['naturaleza', 'bosque'], '#2E7D32'),
               '7': (['obra', 'arquitectura'], '#6D4C41'), '8': (['energia', 'obra'], '#5D4037'), '9': (['trabajo', 'ciudad'], '#37474F')}
_MOSAICO_CSS = ('<style>.sx-mosaico{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:12px;margin:26px 0 8px}'
                '.sx-tile{position:relative;margin:0;border-radius:18px;overflow:hidden;aspect-ratio:4/3;background:var(--c);box-shadow:var(--sombra)}'
                '.sx-tile img{width:100%;height:100%;object-fit:cover;display:block}'
                '.sx-tile figcaption{position:absolute;inset:auto 0 0 0;padding:28px 12px 10px;color:#fff;font-weight:600;font-size:.92rem;line-height:1.25;'
                'background:linear-gradient(180deg,transparent,color-mix(in srgb,var(--c) 88%,#000) 70%);text-shadow:0 1px 2px rgba(0,0,0,.35)}'
                '.sx-tile small{display:block;font-weight:500;opacity:.9;font-size:.8rem}</style>')


def _mosaico(items):
    """items: [(titulo, subtitulo, temas, color)] → fotos reales redondeadas con el color de cada grupo."""
    h = []
    for tit, sub, temas, col in items:
        ff, fc = foto_banco(temas, 520, sin_gente=False)
        img = f'<img src="{ff}" alt="" loading="lazy" title="Foto: {e(fc)}">' if ff else ''
        h.append(f'<figure class="sx-tile" style="--c:{col}">{img}<figcaption>{e(tit)}{f"<small>{e(sub)}</small>" if sub else ""}</figcaption></figure>')
    return _MOSAICO_CSS + '<div class="sx-mosaico">' + ''.join(h) + '</div>'


def _mosaico_grupos(G, marca=('2', '3')):
    return _mosaico([(G.get(g, g), 'Salida de carreras universitarias y técnicas' if g in marca else '', *_GRUPO_FOTO[g]) for g in sorted(_GRUPO_FOTO) if g in G])


def pagina_salarios():
    S = _sec('salarios.json')
    if not S or not S.get('paises'): return 0
    G = S['grupos']; bloques = []
    paises = {c: v for c, v in S['paises'].items() if c in _NOM_ISO3 and sum(1 for g in v.values() if g.get('local')) >= 5}
    sel, orden = _selector_pais(paises, 'sxPais')
    for c in orden:
        v = paises[c]; filas = sorted(((g, x) for g, x in v.items() if x.get('local') and g != '0'), key=lambda t: -t[1]['local'])
        mx = max(x['local'] for _, x in filas); anio = max(x.get('local_anio', 0) for _, x in filas)
        barras = ''.join(f'<div class="sx-b"><span>{e(G.get(g, g))}{" ⭐" if g in ("2", "3") else ""}</span><i style="width:{max(3, round(x["local"] / mx * 100))}%"></i><em>{fmt(x["local"])}{(" · " + fmt(x["ppa"]) + " $ PPA") if x.get("ppa") else ""}</em></div>' for g, x in filas)
        bloques.append(f'<section class="card sx-p" data-p="{c}" hidden><h2>{e(_NOM_ISO3[c])}: ingreso medio mensual por tipo de trabajo ({anio})</h2>'
                       f'<p>En moneda local{" y en dólares de paridad de poder adquisitivo (PPA), para comparar entre países" if any(x.get("ppa") for _, x in filas) else ""}. ⭐ marca los grupos a los que llevan las carreras universitarias y técnicas.</p><div class="sx-barras">{barras}</div></section>')
    leyenda = ''.join(f'<div><b>⭐ {e(G[g])}</b><br>{e(t)}</div>' for g, t in _GRUPO_NIVEL.items())
    cuerpo = _mosaico_grupos(G) + sel + ''.join(bloques) + f'<h2 class="t" style="margin-top:34px">Cómo leerlo</h2><div class="sx-leyenda">{leyenda}</div>' + \
        '<details class="faq"><summary>¿Por qué no sale el sueldo de cada carrera?</summary><p>La Organización Internacional del Trabajo publica los ingresos por grandes grupos de ocupación, que es el dato oficial comparable entre países. Dentro de cada grupo hay sueldos muy distintos según la profesión, la experiencia y la ciudad: tómalo como una referencia de partida.</p></details>' + \
        '<details class="faq"><summary>¿Qué es el dólar PPA?</summary><p>Es una moneda de referencia que tiene en cuenta lo que cuestan las cosas en cada país. Sirve para comparar el poder de compra de un sueldo entre países, no para convertirlo al cambio del día.</p></details>'
    _sec_pagina('salarios', 'Cuánto se gana según el tipo de trabajo en cada país | AURZANE NEXUS',
                'Ingreso medio mensual por tipo de ocupación en España, Latinoamérica y más de 50 países, con datos oficiales de la OIT.',
                'Cuánto se <em>gana</em>', f'Ingreso medio mensual por tipo de trabajo en {len(orden)} países, con datos oficiales de la Organización Internacional del Trabajo.',
                ['tecnologia', 'ciudad-universitaria', 'campus'], cuerpo,
                f'Fuente: {e(S["fuente"])}. Último año disponible en cada país. Datos descargados el {e(S.get("fecha", ""))}.', _js_pais('sxPais', 'sx-p'))
    return len(orden)


def pagina_demanda():
    S = _sec('empleo.json')
    if not S or not S.get('paises'): return 0
    G = S['grupos']; bloques = []
    paises = {c: v for c, v in S['paises'].items() if c in _NOM_ISO3 and sum(1 for g in v.values() if 'var_pct' in g) >= 5}
    sel, orden = _selector_pais(paises, 'sxPaisD')
    for c in orden:
        v = paises[c]; filas = sorted(((g, x) for g, x in v.items() if 'var_pct' in x and g != '0'), key=lambda t: -t[1]['var_pct'])
        mx = max(abs(x['var_pct']) for _, x in filas) or 1
        barras = ''.join(f'<div class="sx-b"><span>{e(G.get(g, g))}{" ⭐" if g in ("2", "3") else ""}</span><i class="{"baja" if x["var_pct"] < 0 else ""}" style="width:{max(3, round(abs(x["var_pct"]) / mx * 100))}%"></i><em>{"+" if x["var_pct"] >= 0 else ""}{str(x["var_pct"]).replace(".", ",")} %</em></div>' for g, x in filas)
        a0, a1 = filas[0][1]['antes'], filas[0][1]['anio']
        bloques.append(f'<section class="card sx-d" data-p="{c}" hidden><h2>{e(_NOM_ISO3[c])}: cómo ha cambiado el empleo entre {a0} y {a1}</h2>'
                       f'<p>Variación del número de personas que trabajan en cada tipo de ocupación. ⭐ marca los grupos a los que llevan las carreras universitarias y técnicas.</p><div class="sx-barras">{barras}</div></section>')
    cuerpo = _mosaico_grupos(G) + sel + ''.join(bloques) + '<details class="faq"><summary>¿Qué significa que un grupo crezca?</summary><p>Que hoy trabajan en él más personas que hace unos cinco años: hay más puestos. No mide cuánto cuesta encontrar trabajo, que depende también de cuánta gente estudia lo mismo.</p></details>'
    _sec_pagina('demanda', 'Qué trabajos crecen en cada país | AURZANE NEXUS', 'Cómo ha cambiado el empleo por tipo de ocupación en los últimos años, país por país, con datos oficiales de la OIT.',
                'Qué trabajos <em>crecen</em>', f'Cómo ha cambiado el empleo por tipo de trabajo en los últimos años en {len(orden)} países, con datos oficiales de la Organización Internacional del Trabajo.',
                ['ciudad-universitaria', 'tecnologia', 'investigacion'], cuerpo, f'Fuente: {e(S["fuente"])}. Datos descargados el {e(S.get("fecha", ""))}.', _js_pais('sxPaisD', 'sx-d'))
    return len(orden)


_GRAD = [  # orden de menos a más expuesta; etiqueta, color y explicación (OIT 2025)
    (r'not exposed', 'Sin exposición', '#2E7D32', 'Casi todas sus tareas quedan fuera del alcance de la IA generativa.'),
    (r'minimal', 'Exposición mínima', '#558B2F', 'Algunas tareas se pueden apoyar en la IA, pero el trabajo en conjunto cambia poco.'),
    (r'gradient 1', 'Expuesta, nivel 1', '#9E9D24', 'Parte de las tareas cambiará con la IA; el resto sigue siendo humano.'),
    (r'gradient 2', 'Expuesta, nivel 2', '#F9A825', 'Exposición moderada: la IA transformará varias tareas del día a día.'),
    (r'gradient 3', 'Expuesta, nivel 3', '#EF6C00', 'Exposición alta en muchas tareas, aunque otras siguen siendo humanas.'),
    (r'gradient 4', 'Expuesta, nivel 4', '#C62828', 'La exposición más alta y constante: gran parte de las tareas puede automatizarse o cambiar mucho.')]


def _grad(txt):
    t = (txt or '').lower()
    for i, (p, et, col, ex) in enumerate(_GRAD):
        if re.search(p, t): return i, et, col, ex
    return None


def pagina_ia():
    I, E = _sec('ia_ilo.json'), _sec('esco.json')
    if not I or not E or not I.get('isco'): return 0
    por_grupo = collections.defaultdict(list)
    for u, o in E['ocupaciones'].items():
        x = I['isco'].get(o.get('isco') or '')
        g = _grad(x.get('gradiente')) if x else None
        if not g or not o.get('t'): continue
        por_grupo[g[0]].append((o['t'].split('/')[0].strip(), o['isco']))
    if sum(len(v) for v in por_grupo.values()) < 50: return 0
    fotos = {0: ['laboratorio', 'investigacion'], 1: ['clase', 'estudiantes'], 2: ['campus'], 3: ['biblioteca'], 4: ['tecnologia'], 5: ['tecnologia', 'edificio-historico']}
    tarj = []
    for i in sorted(por_grupo):
        _, et, col, ex = _GRAD[i]; xs = sorted(set(por_grupo[i]))
        ff, fc = foto_banco(fotos.get(i, ['campus']), 480, sin_gente=True)
        img = f'<img src="{ff}" alt="" loading="lazy">' if ff else ''
        tarj.append(f'<details class="sx-card sx-ia"><summary><span class="sx-foto">{img}</span><span class="sx-tit"><b><span class="sx-niv" style="background:{col}">{e(et)}</span></b><small>{e(ex)} {fmt(len(xs))} profesiones.</small></span></summary>'
                    f'<div class="sx-in"><ul class="sx-chips">{"".join(f"<li>{e(t[0].upper() + t[1:])}</li>" for t, _ in xs)}</ul>{f"<small class=ac-cred>Foto: {e(fc)}</small>" if fc else ""}</div></details>')
    js = ("<script>(function(){var b=document.getElementById('sxBuscarIA');if(!b)return;var n=function(s){return s.normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase()};"
          "b.addEventListener('input',function(){var q=n(b.value.trim());document.querySelectorAll('.sx-ia').forEach(function(d){var hay=0;d.querySelectorAll('li').forEach(function(li){var s=!q||n(li.textContent).indexOf(q)>=0;li.hidden=!s;if(s)hay++});d.hidden=q&&!hay;if(q&&hay)d.open=true})})})();</script>")
    cuerpo = ('<input class="sx-buscar" id="sxBuscarIA" type="search" placeholder="Busca una profesión: psicólogo, enfermero, programador…" aria-label="Buscar profesión">'
              f'<div class="sx-lista">{"".join(tarj)}</div>'
              '<details class="faq"><summary>¿Estar expuesta significa que esa profesión va a desaparecer?</summary><p>No. La Organización Internacional del Trabajo insiste en que la exposición mide cuántas tareas puede hacer o apoyar la IA generativa, no cuántos empleos se pierden: en la mayoría de profesiones la IA transforma el trabajo más que sustituirlo.</p></details>'
              '<details class="faq"><summary>¿Cómo se calcula?</summary><p>Se puntuó cada tarea de cada ocupación de la clasificación internacional CIUO-08 según cuánto podría automatizarla la IA generativa, con encuestas a trabajadores y la revisión de expertos. Con la media y la variación de esas puntuaciones, cada ocupación queda en uno de los niveles.</p></details>')
    _sec_pagina('carreras-ia', 'Tu profesión y la inteligencia artificial | AURZANE NEXUS', 'Cuánto puede cambiar la IA generativa cada profesión, según el índice mundial de la OIT de 2025.',
                'Tu profesión y la <em>IA</em>', 'Cuánto puede cambiar la inteligencia artificial generativa cada profesión, según el índice mundial de la Organización Internacional del Trabajo.',
                ['tecnologia', 'investigacion', 'laboratorio'], cuerpo,
                f'Fuente: {e(I["fuente"])}. Profesiones y sus códigos CIUO-08 de ESCO (Comisión Europea). Datos descargados el {e(I.get("fecha", ""))}.', js)
    return sum(len(v) for v in por_grupo.values())


def futuro_app():
    """El futuro de cada carrera en la app (22/12/2026): para cada profesión ESCO, su grupo de trabajo (CIUO-08) y su exposición
    a la IA generativa (OIT 2025); para cada país, el salario medio y la variación del empleo de cada grupo. La app los cruza con
    las salidas profesionales de cada carrera. Sale en datos/app/futuro.json."""
    I, E, S, M = _sec('ia_ilo.json'), _sec('esco.json'), _sec('salarios.json'), _sec('empleo.json')
    if not E or not I: return 0
    o = {}
    for u, x in E['ocupaciones'].items():
        isco = x.get('isco') or ''
        g = _grad((I['isco'].get(isco) or {}).get('gradiente'))
        if isco: o[u.rsplit('/', 1)[-1]] = [isco[:1], g[0] if g else -1]
    iso2 = {}
    for c, nm in _NOM_ISO3.items():
        if nm in PAISES: iso2[c] = PAISES[nm][0]
    sal, dem = {}, {}
    for c, v in ((S or {}).get('paises') or {}).items():
        if c not in iso2: continue
        g = {k: [x.get('local'), x.get('ppa')] for k, x in v.items() if k in ('1', '2', '3') and x.get('local')}
        if len(g) >= 2: sal[iso2[c]] = {'anio': max(x.get('local_anio') or 0 for k, x in v.items() if k in g), 'g': g}
    for c, v in ((M or {}).get('paises') or {}).items():
        if c not in iso2: continue
        g = {k: x['var_pct'] for k, x in v.items() if k in ('1', '2', '3') and 'var_pct' in x}
        if g: dem[iso2[c]] = {'a0': next(iter(v.values())).get('antes'), 'a1': next(iter(v.values())).get('anio'), 'g': g}
    d = {'niveles': [[et, col, ex] for _, et, col, ex in _GRAD], 'grupos': {k: v for k, v in ((S or {}).get('grupos') or {}).items() if k in ('1', '2', '3')},
         'o': o, 'sal': sal, 'dem': dem, 'fuentes': ['OIT, índice de exposición a la IA generativa (2025)', 'OIT ILOSTAT: ingresos y empleo por ocupación', 'ESCO, Comisión Europea']}
    escribir('datos/app/futuro.json', json.dumps(d, ensure_ascii=False, separators=(',', ':')))
    return len(o)


def notas_app():
    """«¿Me alcanza la nota?» en la app (23/12/2026): notas de corte oficiales de grados en España (QEDU), una fila por
    titulación, universidad y lugar, con el nombre que tiene esa carrera en el catálogo de la app (para cruzarla con las
    fichas de carrera y de universidad). Mismo formato compacto que el buscador web «¿Qué puedo estudiar?». Sale en
    datos/app/notas.json."""
    filas = [f for f in NC['filas'] if f.get('nota')]
    if not filas: return 0
    u_cod = {u['extra'].get('cod'): u for u in por_pais.get('España', []) if u['extra'].get('cod')}
    en_app = {}  # (código de universidad, código de título) -> nombre de la carrera en el catálogo de la app
    for u in por_pais.get('España', []):
        cu = u['extra'].get('cod', '')
        for c in u['carreras']:
            for cd in c.get('cods', []): en_app.setdefault((cu, cd), c['n'])
    listas = {'t': [], 'u': [], 'c': [], 'l': [], 'a': []}; ix = {}
    def idx(k, v):
        if (k, v) not in ix: ix[(k, v)] = len(listas[k]); listas[k].append(v)
        return ix[(k, v)]
    # comunidades con el nombre de uso corriente: «Madrid (Comunidad de)» → «Comunidad de Madrid», «Rioja (La)» → «La Rioja»
    us, datos, vistos = [], [], set()
    for f in filas:
        nombre = limpiar_titulo(f['titulo'])
        if f.get('nivel') == 'GRADOD': nombre = 'Doble grado: ' + nombre
        lugar = ' · '.join(x for x in ((f.get('centro') or '') + (' (adscrito)' if f.get('tipo_centro') == 'Adscrito' else ''), f.get('provincia') or '') if x)
        app = en_app.get((f.get('cod_univ') or '', f.get('cod_titulo') or ''), '')
        clave = (nombre, f['universidad'], lugar, round(f['nota'], 3), app)
        if clave in vistos: continue
        vistos.add(clave)
        ui = idx('u', f['universidad'])
        if ui == len(us): us.append((u_cod.get(f.get('cod_univ')) or {}).get('slug', ''))
        datos.append([idx('t', doble_corto(nombre)), ui, idx('c', re.sub(r'^(.+) \((.+)\)$', r'\2 \1', f.get('ccaa') or '')), round(f['nota'], 3), idx('l', lugar), idx('a', app) if app else -1])
    datos.sort(key=lambda x: (-x[3], listas['t'][x[0]]))
    d = {'curso': NC_CURSO, 'fuente': NC.get('fuente') or 'QEDU, Ministerio de Ciencia, Innovación y Universidades', 'url': NC.get('url') or 'https://www.ciencia.gob.es/qedu.html',
         'max': 14, **listas, 'us': us, 'd': datos}
    escribir('datos/app/notas.json', json.dumps(d, ensure_ascii=False, separators=(',', ':')))
    return len(datos)


def pagina_competencias():
    """Lo que necesitas: las competencias esenciales de cada profesión (ESCO, en español), agrupadas por tipo de trabajo (CIUO-08)."""
    E = _sec('esco.json'); S = _sec('salarios.json') or {}
    if not E or len(E.get('ocupaciones') or {}) < 50: return 0
    G = S.get('grupos') or {'1': 'Directores y gerentes', '2': 'Profesionales científicos e intelectuales', '3': 'Técnicos y profesionales de nivel medio'}
    temas = {'1': ['campus'], '2': ['investigacion', 'laboratorio'], '3': ['laboratorio', 'tecnologia'], '4': ['biblioteca'], '5': ['estudiantes'], '6': ['campus'], '7': ['tecnologia'], '8': ['tecnologia'], '9': ['campus'], '0': ['edificio-historico']}
    grupos = collections.defaultdict(dict)
    for o in E['ocupaciones'].values():
        t = (o.get('t') or '').split('/')[0].strip()
        if not t or not o.get('esenciales') or not (o.get('isco') or '')[:1]: continue
        grupos[o['isco'][:1]].setdefault(t[:1].upper() + t[1:], o['esenciales'][:10])
    tarj = []
    for g in sorted(grupos, key=lambda g: (g not in ('2', '3'), g)):
        profs = grupos[g]
        dentro = ''.join(f'<details class="sx-prof"><summary>{e(t)}</summary><ul class="sx-chips">{"".join(f"<li>{e(x)}</li>" for x in sk)}</ul></details>' for t, sk in sorted(profs.items()))
        tarj.append(_tarjeta(G.get(g, 'Otras ocupaciones'), f'{fmt(len(profs))} profesiones' + (' · salida típica de carreras universitarias' if g == '2' else ' · salida típica de carreras técnicas' if g == '3' else ''), temas.get(g), dentro, 'sx-co'))
    if sum(len(v) for v in grupos.values()) < 50: return 0
    js = ("<script>(function(){var b=document.getElementById('sxBuscarCo');if(!b)return;var n=function(s){return s.normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase()};"
          "b.addEventListener('input',function(){var q=n(b.value.trim());document.querySelectorAll('.sx-co').forEach(function(c){var hay=0;c.querySelectorAll('.sx-prof').forEach(function(d){var s=!q||n(d.textContent).indexOf(q)>=0;d.hidden=!s;if(s)hay++;d.open=!!q&&s&&hay<4});c.hidden=q&&!hay;c.open=!!q&&hay>0})})})();</script>")
    cuerpo = ('<style>.sx-prof{border-top:1px solid var(--border);padding:8px 0}.sx-prof>summary{cursor:pointer;font-weight:600}.sx-prof .sx-chips{margin-top:8px}</style>'
              '<input class="sx-buscar" id="sxBuscarCo" type="search" placeholder="Busca una profesión o una competencia: enfermero, programador, negociar…" aria-label="Buscar profesión">'
              f'<div class="sx-lista">{"".join(tarj)}</div>')
    _sec_pagina('competencias', 'Lo que necesitas: competencias de cada profesión | AURZANE NEXUS', 'Las competencias esenciales que pide cada profesión, según la clasificación europea ESCO.',
                'Lo que <em>necesitas</em>', 'Las competencias esenciales que pide cada profesión, según la clasificación oficial europea ESCO.',
                ['clase', 'estudiantes', 'biblioteca'], cuerpo, f'Fuente: ESCO, clasificación europea de capacidades, competencias, cualificaciones y ocupaciones (Comisión Europea). Datos descargados el {e(E.get("fecha", ""))}.', js)
    return sum(len(v) for v in grupos.values())



# ---------------------------------------------------------------- secciones de guía de la app (07/12/2026): univ/gen/secciones_guias.json
def _guias():
    try: return json.load(open(os.path.join(AQUI, 'secciones_guias.json'), encoding='utf-8'))
    except Exception as ex: print('Guías:', ex); return {}


def _tarjeta(titulo, sub, temas, dentro, extra_cls=''):
    ff, fc = foto_banco(temas or ['campus'], 480, sin_gente=True)
    img = ('<img src="' + ff + '" alt="" loading="lazy">') if ff else ''
    cred = ('<small class="ac-cred">Foto: ' + e(fc) + '</small>') if fc else ''
    return (f'<details class="sx-card {extra_cls}"><summary><span class="sx-foto">{img}</span><span class="sx-tit"><b>{e(titulo)}</b><small>{e(sub)}</small></span></summary>'
            f'<div class="sx-in">{dentro}{cred}</div></details>')


def _enlaces(xs):
    return '<ul class="sx-enl">' + ''.join(f'<li><a href="{e(u)}" target="_blank" rel="noopener">{e(t)} ↗</a></li>' for t, u in xs) + '</ul>' if xs else ''


_GUIA_CSS = '<style>.sx-enl{margin:6px 0 10px;padding-left:20px;line-height:1.7}.sx-niveles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:20px 0}.sx-niveles div{background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:12px}.sx-niveles b{font-size:1.4rem;color:var(--accent-text);display:block}.sx-intro{font-size:1.05rem;margin:22px 0 4px;max-width:760px}</style>'


def pagina_guia(clave):
    g = _guias().get(clave)
    if not g: return 0
    tarj = []
    for b in g.get('bloques') or []:
        dentro = f'<p>{e(b.get("p", ""))}</p>'
        if b.get('carreras'): dentro += '<p><b>Carreras que llevan a ella</b></p><ul class="sx-chips">' + ''.join(f'<li>{e(c)}</li>' for c in b['carreras']) + '</ul>'
        if b.get('examenes'): dentro += '<p><b>Exámenes oficiales</b></p>' + _enlaces(b['examenes'])
        if b.get('gratis'): dentro += '<p><b>Para practicar gratis</b></p>' + _enlaces(b['gratis'])
        if b.get('certs'): dentro += '<p><b>Certificaciones</b></p>' + _enlaces(b['certs'])
        tarj.append(_tarjeta(b['t'], b.get('s', ''), b.get('temas'), dentro))
    cuerpo = _GUIA_CSS + f'<p class="sx-intro">{e(g.get("intro", ""))}</p>'
    if g.get('niveles'):
        cuerpo += '<div class="sx-niveles">' + ''.join(f'<div><b>{e(n)}</b><strong>{e(t)}</strong><br><small>{e(d)}</small></div>' for n, t, d in g['niveles']) + '</div>'
    cuerpo += f'<div class="sx-lista">{"".join(tarj)}</div>'
    if g.get('recursos'): cuerpo += '<h2 class="t" style="margin-top:30px">Mide tu nivel y aprende gratis</h2>' + _enlaces(g['recursos'])
    for x in g.get('extra') or []:
        cuerpo += f'<details class="faq" open><summary>{e(x["t"])}</summary><p>{e(x["p"])}</p></details>'
    _sec_pagina(g['ruta'], g['titulo'], g['desc'], g['h1'], g['lead'], g.get('temas') or ['campus'], cuerpo, g.get('fuente', ''))
    return len(tarj)


def pagina_crecimiento():
    """Crecimiento profesional: cuánto se gana al subir de técnico a profesional y a dirección (ILOSTAT) y cuántos posgrados
    hay en cada país para seguir formándose (catálogo de NEXUS)."""
    S = _sec('salarios.json')
    if not S or not S.get('paises'): return 0
    iso3 = {'España': 'ESP', 'Ecuador': 'ECU', 'Perú': 'PER', 'México': 'MEX', 'Colombia': 'COL', 'Argentina': 'ARG', 'Chile': 'CHL', 'Brasil': 'BRA',
            'Estados Unidos': 'USA', 'Reino Unido': 'GBR', 'Costa Rica': 'CRI', 'Panamá': 'PAN', 'Uruguay': 'URY', 'Paraguay': 'PRY', 'Bolivia': 'BOL',
            'Guatemala': 'GTM', 'El Salvador': 'SLV', 'Honduras': 'HND', 'República Dominicana': 'DOM', 'Portugal': 'PRT', 'Francia': 'FRA', 'Alemania': 'DEU', 'Italia': 'ITA'}
    filas = []
    for p, c in iso3.items():
        v = S['paises'].get(c) or {}
        t3, t2, t1 = (v.get(g, {}).get('local') for g in ('3', '2', '1'))
        if not (t3 and t2 and t1) or p not in por_pais: continue
        pos = sum(u.get('n_pos', 0) for u in por_pais[p])
        top = sorted((u for u in por_pais[p] if u.get('n_pos')), key=lambda u: -u['n_pos'])[:3]
        filas.append((p, c, t3, t2, t1, pos, top, v['2'].get('local_anio')))
    if len(filas) < 5: return 0
    sel = '<p style="margin-top:20px"><label for="sxPaisC"><b>País:</b></label> <select class="sx-sel" id="sxPaisC">' + ''.join(f'<option value="{c}">{e(p)}</option>' for p, c, *_ in sorted(filas)) + '</select></p>'
    bloques = []
    for p, c, t3, t2, t1, pos, top, anio in filas:
        mx = max(t1, t2, t3)
        bar = lambda et, v: f'<div class="sx-b"><span>{et}</span><i style="width:{max(3, round(v / mx * 100))}%"></i><em>{fmt(v)}</em></div>'
        tops = ''.join(f'<li><a href="{BASE}{PSLUG[p]}/{u["slug"]}/">{e(u["nombre"])}</a></li>' for u in top)
        bloques.append(f'<section class="card sx-c" data-p="{c}" hidden><h2>{e(p)}: cómo crece una carrera</h2>'
                       f'<p>Ingreso medio mensual en moneda local ({anio}). Al pasar de un puesto técnico a uno profesional, se gana un {round((t2 / t3 - 1) * 100)} % más; al llegar a la dirección, un {round((t1 / t2 - 1) * 100)} % más que como profesional.</p>'
                       f'<div class="sx-barras">{bar("Técnicos y profesionales de nivel medio", t3)}{bar("Profesionales científicos e intelectuales", t2)}{bar("Directores y gerentes", t1)}</div>'
                       + (f'<p><b>Para seguir formándote:</b> el catálogo de NEXUS reúne {mas(pos)} posgrados (másteres, especializaciones y doctorados) en {e(p)}. Los que más ofrecen:</p><ul class="sx-enl">{tops}</ul>' if pos else '')
                       + '</section>')
    cuerpo = _mosaico([('Técnico', 'Carreras técnicas y tecnológicas', ['tecnologia'], '#00796B'), ('Profesional', 'Grado, máster o doctorado', ['laboratorio', 'investigacion'], '#1F6F8B'),
                       ('Dirección', 'Con experiencia y posgrado', ['oficina'], '#283593'), ('Posgrado', 'Seguir formándote', ['graduacion', 'biblioteca'], '#6B7F2A')]) + \
        sel + ''.join(bloques) + '<details class="faq"><summary>¿Cómo se sube de nivel?</summary><p>Con experiencia, con formación de posgrado (máster, especialización o doctorado) y con certificaciones reconocidas. Los puestos de dirección casi siempre piden años de experiencia además del título.</p></details>'
    _sec_pagina('crecimiento-profesional', 'Crecimiento profesional: cuánto crece el sueldo y dónde seguir formándote | AURZANE NEXUS',
                'Cuánto más se gana al pasar de técnico a profesional y a dirección en cada país, con datos de la OIT, y los posgrados del catálogo de NEXUS.',
                'Crecimiento <em>profesional</em>', 'Cuánto crece el sueldo al avanzar en tu carrera y dónde seguir formándote, país por país.',
                ['graduacion', 'campus', 'biblioteca'], cuerpo,
                f'Sueldos: {e(S["fuente"])}, último año disponible. Posgrados: catálogo de universidades de AURZANE NEXUS. Datos descargados el {e(S.get("fecha", ""))}.', _js_pais('sxPaisC', 'sx-c'))
    return len(filas)

def sitemap():
    x = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(
        f'<url><loc>{e(u)}</loc><lastmod>{HOY.isoformat()}</lastmod><priority>{pr}</priority></url>\n' for u, pr in URLS) + '</urlset>\n'
    escribir('../sitemap-universidades.xml', x)


def htaccess():
    reglas = ['# Universidades: redirecciones desde las URL antiguas', 'RewriteEngine On',
              'RewriteRule ^universidades/buscador\\.html$ /universidades/ [R=301,L,QSA]']
    viejo = {'espana': 'espana', 'estados-unidos': 'estados-unidos'}
    for p in ORDEN_P:
        reglas.append(f'RewriteRule ^universidades/pais/{PSLUG[p]}\\.html$ /universidades/{PSLUG[p]}/ [R=301,L]')
    eu = por_pais.get('Ecuador', [])
    ciudades = {slug(u['ciudad']) for u in eu if u['ciudad']}
    multi = {slug(c) for c, n in collections.Counter(u['ciudad'] for u in eu if u['ciudad']).items() if n >= 2}
    for c in sorted(ciudades):
        destino = f'/universidades/ecuador/ciudad/{c}/' if c in multi else '/universidades/ecuador/'
        reglas.append(f'RewriteRule ^universidades/ciudad/{c}\\.html$ {destino} [R=301,L]')
    reglas.append('RewriteRule ^universidades/ciudad/.+\\.html$ /universidades/ecuador/ [R=301,L]')
    reglas.append('RewriteRule ^universidades/pais/.+\\.html$ /universidades/paises/ [R=301,L]')
    escribir('../htaccess-universidades.txt', '\n'.join(reglas) + '\n')


# ---------------------------------------------------------------- ejecutar
if os.path.exists(SALIDA):
    shutil.rmtree(SALIDA)
os.makedirs(os.path.join(SALIDA, 'assets'))
shutil.copy(os.path.join(AQUI, 'univ.css'), os.path.join(SALIDA, 'assets/univ.css'))
shutil.copy(os.path.join(AQUI, 'univ.js'), os.path.join(SALIDA, 'assets/univ.js'))
shutil.copy(os.path.join(AQUI, 'simbye', 'horizontal-big.webp'), os.path.join(SALIDA, 'assets/simbye-horizontal.webp'))
if os.path.exists(os.path.join(AQUI, 'og.jpg')):
    shutil.copy(os.path.join(AQUI, 'og.jpg'), os.path.join(SALIDA, 'og.jpg'))
datos()
apps_catalogo()
portada()
paises()
for p in ORDEN_P:
    for u in por_pais[p]:
        if u['ciudad']: CIUDAD_PAISES[u['ciudad']].add(p)
# 27/12/2026 (Adrian): NÚCLEO DE NEXUS. La inspección de URL (univ/indexacion.py) mostró que Google indexa menos del 5 % de NEXUS y que
# a dos de cada tres páginas ni entra: demasiadas páginas parecidas. Se deja en Google solo un núcleo fuerte de fichas en español (las de
# texto propio, las que ya tienen impresiones, las mejor situadas en el ranking mundial y las de países hispanohablantes con más oferta);
# el resto sigue visible para quien llega, pero con noindex,follow y fuera del sitemap. Las ciudades quedan si tienen alguna ficha del núcleo
# o 3 universidades o más. Interruptor y tamaño: univ/data/devolver_a_google.json ("nucleo": true, "nucleo_max": 3000). Al mejorar
# (texto propio, impresiones) una ficha entra sola en el núcleo en la siguiente publicación.
HISPANOS = {'España', 'México', 'Colombia', 'Argentina', 'Perú', 'Venezuela', 'Chile', 'Ecuador', 'Guatemala', 'Cuba', 'Bolivia', 'República Dominicana',
            'Honduras', 'Paraguay', 'El Salvador', 'Nicaragua', 'Costa Rica', 'Panamá', 'Uruguay', 'Puerto Rico', 'Guinea Ecuatorial'}
try: _NCF = json.load(open(os.path.join(DATOS, 'devolver_a_google.json'), encoding='utf-8'))
except Exception: _NCF = {}
NUCLEO_ON, NUCLEO_MAX = bool(_NCF.get('nucleo')), int(_NCF.get('nucleo_max') or 3000)
NUCLEO, NUCLEO_FUERA = set(), []
def _pts_nucleo(u):
    url = f'{SITIO}{BASE}{PSLUG[u["pais"]]}/{u["slug"]}/'
    r = rank_de(u) or []
    return url, ((1000 if url in TEXTOS else 0) + (500 + min(IMP_Q.get(url, 0), 2000) if IMP_Q.get(url) else 0)
                 + (max(0, 400 - r[0] / 5) if r and r[0] else 0) + (120 if u['pais'] in HISPANOS else 0) + min(u.get('n') or 0, 150)
                 + (40 if u.get('descripcion') else 0) + (30 if (u.get('foto_archivo') or u.get('foto_ciudad')) else 0))
if NUCLEO_ON:
    _pts = sorted((_pts_nucleo(u) for p_ in ORDEN_P for u in por_pais[p_] if u.get('estado') in (None, '', 'licenciada')), key=lambda x: -x[1])
    NUCLEO = {url for url, _ in _pts[:NUCLEO_MAX]} | {url for url, _ in _pts if url in TEXTOS or IMP_Q.get(url)}
    print('núcleo de NEXUS en Google:', len(NUCLEO), 'fichas de', len(_pts))
# 23/12/2026: qué fichas en inglés y portugués van a Google, antes de las fichas españolas (que solo enlazan con hreflang esas)
sys.path.insert(0, AQUI)
import en as _en   # versión en inglés «Study in Spain» (nexus.aurzane.com/en/)
_en.decidir(globals())
_intl.decidir(globals())
for p in ORDEN_P:
    pagina_pais(p)
    us = por_pais[p]
    por_ciudad = collections.defaultdict(list)
    for u in us:
        por_ciudad[u['ciudad']].append(u)
    for u in us:
        vec = [v for v in sorted(por_ciudad[u['ciudad']], key=lambda v: -v['n']) if v is not u] if u['ciudad'] else []
        ficha(u, vec)
for u in EXCLUIDAS:
    ficha(u, [])
notas_de_corte()
que_puedo_estudiar()
mi_lista()
comparar()
anunciate()
acerca()
print("Preparar el acceso:", acceso_pagina(), "países")
print('Futuro de las carreras para la app:', futuro_app(), 'profesiones')
print('Notas de corte para la app:', notas_app(), 'filas')
print('Secciones: salarios', pagina_salarios(), '· demanda', pagina_demanda(), '· IA', pagina_ia(), '· competencias', pagina_competencias())
print('Guías: emergentes', pagina_guia('emergentes'), '· idiomas', pagina_guia('idiomas'), '· digitales', pagina_guia('digitales'), '· certificaciones', pagina_guia('certificaciones'), '· crecimiento', pagina_crecimiento())
# una sección de la app con «requiere» solo se activa si su página se ha generado (sin datos sigue «Pronto»)
try:
    _conf = json.load(open(os.path.join(AQUI, 'modulos.json'), encoding='utf-8'))
    _mp = os.path.join(SALIDA, 'datos', 'app', 'modulos.json'); _mods = json.load(open(_mp, encoding='utf-8'))
    for _k, _v in _conf.items():
        if isinstance(_v, dict) and _v.get('requiere') and not os.path.exists(os.path.join(SALIDA, _v['requiere'])): _mods[_k] = {'n': 0}
    # contenido de cada sección en JSON para las pantallas propias de la app (22/12/2026)
    import secciones_app
    for _k in secciones_app.generar(SALIDA, _conf):
        if _mods.get(_k, {}).get('n'): _mods[_k]['nativa'] = 1
    open(_mp, 'w', encoding='utf-8').write(json.dumps(_mods, ensure_ascii=False, separators=(',', ':')))
    print('Secciones de la app activas:', sorted(k for k, v in _mods.items() if v.get('n')))
except Exception as _ex: print('modulos:', _ex)
sitemap()
print('fuera por no estar en el núcleo:', len(NUCLEO_FUERA)); print('fichas casi vacías fuera de Google:', len(FINAS), '· de ellas, casi iguales sin datos propios:', len(FLOJAS_FUERA))
json.dump(sorted(FUERA_D), open(os.path.join(DATOS, 'fuera_duplicadas.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
if not _CI.DEVOLVER: json.dump(sorted(FUERA_CIU), open(os.path.join(DATOS, 'fuera_ciudades.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
_PRIO = ['mexico', 'colombia', 'argentina', 'peru', 'chile', 'ecuador', 'venezuela', 'espana', 'estados-unidos', 'brasil', 'bolivia', 'guatemala']
def _prio(x):
    # 23/12/2026: primero las mejorables que ya salen en Google (más impresiones antes), después las retenidas y luego el resto
    url, h = x; ps = url.split('/universidades/')[-1].split('/')[0]
    return (-h['imp'], 0 if url in NUCLEO else 1, 0 if h.get('mejorable') and h['imp'] else 3 if h.get('ya_valiosa') else 1 if h.get('retenida') else 2,
            _PRIO.index(ps) if ps in _PRIO else 99, -len(h.get('datos') or '') - len(h.get('analisis') or ''))
_pend = dict(sorted(HECHOS_PEND.items(), key=_prio)[:9000])   # 27/12/2026: cola grande para escribir todas las fichas por tandas
json.dump(_pend, open(os.path.join(DATOS, 'fichas_hechos_pend.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('fichas casi iguales fuera de Google hasta tener texto propio:', len(FUERA_D), '· con texto propio:', len(TEXTOS), '· pendientes de texto:', len(HECHOS_PEND))
print('retenidas hasta la respuesta de AdSense (univ/data/retenidas_adsense.json):', len(RETENIDAS), '· devolver:', DEVOLVER, '· fuera ahora:', len(RET_FUERA), '· vuelven a Google por estar ya valiosas:', len(RET_VUELVEN))
htaccess()
_en.generar(globals())
_intl.generar(globals())
print(f'OK {TOTAL_U} universidades, {TOTAL_C} carreras, {len(ORDEN_P)} países, {len(URLS)} URLs')
json.dump(PAG_UNI, open(os.path.join(DATOS, 'universidades_paginas.json'), 'w', encoding='utf-8'), ensure_ascii=False)   # para univ/universidades_info.py
json.dump(PAG_CIU, open(os.path.join(DATOS, 'ciudades_paginas.json'), 'w', encoding='utf-8'), ensure_ascii=False)   # para univ/ciudades.py
