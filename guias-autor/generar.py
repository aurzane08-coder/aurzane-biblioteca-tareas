"""Guías de autor de AURZANE (29/11/2026): un texto maestro por guía (guias-autor/textos/<slug>.json) y de ahí salen
el PDF con la plantilla de marca (y más adelante la web, el EPUB y el contenido de las apps).
Uso: python3 guias-autor/generar.py [slug ...]   → guias-autor/salida/<slug>.html y <slug>.pdf (+ PNG de muestra con --png)
El PDF lo imprime Chromium (Playwright). Las fotos son reales (Unsplash o Pexels, del banco de fotos) y se citan.

Formato del texto maestro (todo opcional salvo titulo, autor e introduccion):
{"slug", "titulo", "subtitulo", "tipo": "Guía práctica", "tema": "Depresión", "mundo": "mind", "fecha": "2026-11-29",
 "autor": {"nombre", "rol", "bio", "foto"}, "portada": {"foto", "credito"}, "muestra": true,
 "introduccion": ["párrafo", ...],
 "secciones": [{"titulo", "entrada", "bloques": [{"p": "texto"} | {"h": "subtítulo"} | {"lista": [...]} | {"pasos": [["título", "texto"], ...]}
                | {"nota": ["título", "texto"]} | {"cita": "frase"} | {"caso": "texto"} | {"mitos": [["mito", "realidad"], ...]}],
                "pausa": {"foto", "credito", "frase", "autor_frase", "dato": {"cifra", "texto", "fuente"}}}],
 "ayuda": true, "conclusion": ["idea para llevarte", ...], "fuentes": ["referencia", ...], "contra": "frase de contraportada"}
En el texto, **así** pone negrita."""
import html, json, os, re, sys, datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)

# Estilo propio por tema (29/11/2026, idea de Adrian): paleta, fotos (banco de fotos de AURZANE, reales y citadas) y frases
# (ai/frases_web.json, frases reales con autor y fuente). acento, tinta, claro (recuadros), pizarra (introducción).
# portada/pausas = temas del banco (mind/<tema>); frases = temas de frases_web.json. Si el texto maestro trae foto o frase, manda el texto.
TEMAS = {
    'depresion':   {'acento': '#5468D4', 'tinta': '#1B2040', 'claro': '#E9ECFB', 'pizarra': '#4A5878', 'portada': ['esperanza', 'tristeza'], 'pausas': ['meditacion', 'esperanza', 'calma'], 'frases': ['esperanza', 'adversidad', 'dolor']},
    'ansiedad':    {'acento': '#2B8A86', 'tinta': '#10302F', 'claro': '#E2F2F0', 'pizarra': '#3E6461', 'portada': ['calma', 'ansiedad'], 'pausas': ['calma', 'meditacion'], 'frases': ['paciencia', 'esperanza', 'valor']},
    'estres':      {'acento': '#4F8A3C', 'tinta': '#1A2914', 'claro': '#EAF2E3', 'pizarra': '#4C5F45', 'portada': ['estres', 'calma'], 'pausas': ['meditacion', 'calma'], 'frases': ['paciencia', 'tiempo', 'naturaleza']},
    'burnout':     {'acento': '#B04A3E', 'tinta': '#2B1512', 'claro': '#F7E7E3', 'pizarra': '#6A4F4A', 'portada': ['estres'], 'pausas': ['calma', 'meditacion'], 'frases': ['trabajo', 'tiempo', 'paciencia']},
    'autoestima':  {'acento': '#B7801C', 'tinta': '#2C2210', 'claro': '#FAF0DC', 'pizarra': '#6A5B3E', 'portada': ['autoestima'], 'pausas': ['autoestima', 'esperanza'], 'frases': ['confianza', 'caracter', 'valor']},
    'sueno':       {'acento': '#3D4AA0', 'tinta': '#111532', 'claro': '#E6E8F6', 'pizarra': '#4A5078', 'portada': ['sueno'], 'pausas': ['sueno', 'calma'], 'frases': ['naturaleza', 'tiempo', 'paciencia']},
    'estudio':     {'acento': '#2F5D9A', 'tinta': '#13213A', 'claro': '#E5EDF8', 'pizarra': '#46566E', 'portada': ['learn/estudiar', 'nexus/biblioteca', 'learn/libros'], 'pausas': ['nexus/biblioteca', 'learn/libros', 'learn/estudiar', 'learn/lectura', 'calma'], 'frases': ['conocimiento', 'perseverancia', 'paciencia']},
    'ansiedad-examenes': {'acento': '#2B7A8A', 'tinta': '#0F2A30', 'claro': '#E1F0F2', 'pizarra': '#3E5F66', 'portada': ['learn/estudiar', 'calma'], 'pausas': ['calma', 'meditacion', 'nexus/biblioteca', 'learn/lectura', 'esperanza'], 'frases': ['paciencia', 'valor', 'esperanza']},
    'tdah':        {'acento': '#C9632A', 'tinta': '#2A170A', 'claro': '#FBE9DC', 'pizarra': '#6A5444', 'portada': ['emociones'], 'pausas': ['calma', 'esperanza'], 'frases': ['perseverancia', 'conocimiento', 'paciencia']},
    'soledad':     {'acento': '#41779E', 'tinta': '#13243A', 'claro': '#E3EDF5', 'pizarra': '#4A6075', 'portada': ['soledad'], 'pausas': ['amistad', 'esperanza'], 'frases': ['soledad', 'amistad']},
    'personalidad': {'acento': '#8A4FB0', 'tinta': '#24143A', 'claro': '#F1E7F8', 'pizarra': '#5D4E70', 'portada': ['emociones'], 'pausas': ['amistad', 'calma'], 'frases': ['caracter', 'pensamiento']},
    'resiliencia': {'acento': '#2F7A5A', 'tinta': '#102A1F', 'claro': '#E2F1EA', 'pizarra': '#45614F', 'portada': ['resiliencia'], 'pausas': ['resiliencia', 'esperanza'], 'frases': ['perseverancia', 'adversidad', 'valor']},
    'bienestar':   {'acento': '#2F8F6F', 'tinta': '#0F2A22', 'claro': '#E2F3EC', 'pizarra': '#456156', 'portada': ['calma'], 'pausas': ['meditacion', 'esperanza'], 'frases': ['felicidad', 'alegria', 'gratitud']},
    'autocompasion': {'acento': '#2F7EA0', 'tinta': '#0F2633', 'claro': '#E3F0F6', 'pizarra': '#48606C', 'portada': ['autoestima', 'calma'], 'pausas': ['calma', 'esperanza'], 'frases': ['bondad', 'paciencia', 'amor']},
    'autoeficacia': {'acento': '#C0761E', 'tinta': '#2A1C0A', 'claro': '#FBEEDD', 'pizarra': '#6A5640', 'portada': ['resiliencia', 'esperanza'], 'pausas': ['esperanza', 'resiliencia'], 'frases': ['perseverancia', 'confianza', 'exito']},
    'habitos':     {'acento': '#3E8E5C', 'tinta': '#10291A', 'claro': '#E4F2E8', 'pizarra': '#476052', 'portada': ['calma', 'meditacion'], 'pausas': ['meditacion', 'calma'], 'frases': ['naturaleza', 'perseverancia', 'tiempo']},
    'relaciones':  {'acento': '#9A5B2E', 'tinta': '#2A180C', 'claro': '#F6EADF', 'pizarra': '#66503F', 'portada': ['pareja', 'amistad'], 'pausas': ['amistad', 'calma', 'esperanza'], 'frases': ['amor', 'amistad']},
    'emociones':   {'acento': '#7A5AA8', 'tinta': '#1F1530', 'claro': '#EFE8F7', 'pizarra': '#584C6C', 'portada': ['emociones', 'calma'], 'pausas': ['calma', 'meditacion', 'esperanza'], 'frases': ['paciencia', 'valor']},
    'familia':     {'acento': '#B7701A', 'tinta': '#2B1B08', 'claro': '#FAEEDC', 'pizarra': '#6A5640', 'portada': ['familia', 'infancia'], 'pausas': ['familia', 'esperanza', 'calma'], 'frases': ['amor', 'paciencia']},
    'trabajo':     {'acento': '#3F6E8C', 'tinta': '#12222E', 'claro': '#E4EEF4', 'pizarra': '#4A5E6C', 'portada': ['estres', 'calma'], 'pausas': ['calma', 'meditacion'], 'frases': ['trabajo', 'perseverancia']},
    'mind':        {'acento': '#6A55C2', 'tinta': '#1F1B33', 'claro': '#EEEAFB', 'pizarra': '#4A5878', 'portada': ['calma'], 'pausas': ['meditacion', 'esperanza'], 'frases': ['esperanza', 'vida']},
}
SIN_TILDES = str.maketrans('áéíóúñü', 'aeiounu')


def estilo(g):
    clave = (g.get('estilo') or g.get('tema') or '').lower().translate(SIN_TILDES).split()[0] if (g.get('estilo') or g.get('tema')) else 'mind'
    return TEMAS.get(clave) or next((v for k, v in TEMAS.items() if clave.startswith(k[:5])), TEMAS['mind'])


def _rosa(url):
    """True si la foto es sobre todo rosa o magenta (a Adrian no le gusta el rosa en las portadas)."""
    try:
        import io, colorsys, urllib.request
        from PIL import Image
        mini = re.sub(r'w=\d+', 'w=120', url)
        im = Image.open(io.BytesIO(urllib.request.urlopen(mini, timeout=15).read())).convert('RGB').resize((60, 60))
        px = list(im.getdata()); rosa = 0
        for r, g, b in px:
            h, l, sat = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
            if sat > .22 and .08 < l < .92 and (h > .78 or h < .02) and r > g + 18: rosa += 1
        return rosa / len(px) > .16
    except Exception: return False


def _fotos(temas, semilla, usadas, sin_rosa=True, solo_paisaje=False):
    import hashlib
    try: _todo = json.load(open(os.path.join(RAIZ, 'banco', 'banco.json'), encoding='utf-8'))
    except Exception: _todo = {}
    banco = dict(_todo.get('mind', {}))
    for _w, _ts in _todo.items():   # temas de otros mundos como «learn/estudiar» (07/12/2026, cuadernos de estudio)
        if isinstance(_ts, dict): banco.update({f'{_w}/{k}': v for k, v in _ts.items()})
    veto = re.compile(r'(text|words?|quote|sign|poster|blood|cigar|alcohol|beer|wine|weapon|scream|window frame|buddha|statue|religio|church|cross|temple|smil|laugh|selfie|praying|candle)', re.I)
    for tema in temas:
        lista = [x for x in banco.get(tema, []) if (x.get('r') or x.get('p')) and not veto.search(x.get('t', ''))]
        bueno = re.compile(r'(sea|ocean|lake|river|mountain|forest|tree|sky|cloud|sunrise|dawn|morning|field|beach|shore|water|nature|landscape|flower|leaf|leaves|light|path|road|horizon|mist|fog|silhouette|window|bed|sleep|night|stars|garden|meadow|hill|valley)', re.I)
        gente = re.compile(r'(portrait|business|suit|model|posing|close-up|face|selfie|blonde|smiling|sunglasses|dress|woman|women|girl|lady|man |men |boy|child|kid|person|people)', re.I)
        silueta = re.compile(r'(silhouette|from behind|back view|walking away|alone on|standing on|sitting on)', re.I)
        malo = re.compile(r'(office|laptop|computer|desk|meeting|phone|screen|headphone|keyboard|paper|document|stock)', re.I)
        lista.sort(key=lambda x: (bool(malo.search(x.get('t', ''))), not bueno.search(x.get('t', ''))))
        if solo_paisaje: lista = [x for x in lista if bueno.search(x.get('t', '')) and not malo.search(x.get('t', '')) and (not gente.search(x.get('t', '')) or silueta.search(x.get('t', '')))]
        else: lista = lista[:max(6, len(lista) // 2)]   # solo la mitad mejor puntuada
        n = int(hashlib.md5((semilla + tema).encode()).hexdigest(), 16)
        for k in range(len(lista)):
            x = lista[(n + k) % len(lista)]
            if (x.get('r') or x.get('p')) in usadas: continue
            url, cred = ((x['r'] + '?w=1300&q=60&fit=crop&auto=format', 'Unsplash') if x.get('r') else
                         (f'https://images.pexels.com/photos/{x["p"]}/pexels-photo-{x["p"]}.jpeg?auto=compress&cs=tinysrgb&w=1300', 'Pexels'))
            if sin_rosa and _rosa(url): continue
            usadas.add(x.get('r') or x.get('p'))
            return url, cred
    return '', ''


def _frase(temas, semilla, usadas):
    import hashlib
    try: fr = json.load(open(os.path.join(RAIZ, 'ai', 'frases_web.json'), encoding='utf-8'))
    except Exception: return None
    for tema in temas:
        lista = [f for f in fr if f.get('tema') == tema and f.get('ok') and (f.get('nota') or 0) >= 6 and len(f.get('texto', '')) <= 150 and f['id'] not in usadas]
        if lista:
            f = lista[int(hashlib.md5((semilla + tema).encode()).hexdigest(), 16) % len(lista)]; usadas.add(f['id'])
            return f
    return None


try: TITULOS = json.load(open(os.path.join(AQUI, 'titulos.json'), encoding='utf-8'))   # títulos y subtítulos escritos a mano
except Exception: TITULOS = {}
def colores_foto(url):
    """Color del velo de portada a partir de la foto (30/11/2026, a Adrian no le gustaba el rosa que salía al mezclar):
    el tono dominante de la mitad de abajo, muy oscuro para el velo y muy claro para la marca. Los tonos rosa o magenta
    se llevan a azul petróleo. Sin red (pruebas locales) devuelve un azul noche neutro."""
    import colorsys
    try:
        import io, urllib.request
        from PIL import Image
        im = Image.open(io.BytesIO(urllib.request.urlopen(re.sub(r'w=\d+', 'w=160', url), timeout=15).read())).convert('RGB').resize((48, 64))
        px = [im.getpixel((x, y)) for x in range(48) for y in range(28, 64)]
        hs = []
        for r, g, b in px:
            h, l, sa = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
            if .1 < l < .9 and sa > .12: hs.append((h, sa))
        if len(hs) < 40: h, sa = .58, .35
        else:
            import math
            x = sum(math.cos(2 * math.pi * a) * w for a, w in hs); y = sum(math.sin(2 * math.pi * a) * w for a, w in hs)
            h = (math.atan2(y, x) / (2 * math.pi)) % 1; sa = min(.55, sum(w for _, w in hs) / len(hs) + .1)
    except Exception: h, sa = .58, .35
    if .72 < h < .99 or h < .02: h = .53        # rosa, magenta o rojo puro: azul petróleo
    hexa = lambda h, l, sa: '#%02X%02X%02X' % tuple(round(v * 255) for v in colorsys.hls_to_rgb(h, l, sa))
    return hexa(h, .11, sa), hexa(h, .88, min(.6, sa + .1)), hexa(h, .42, min(.5, sa))


PORTADAS = ['#16365F', '#0E4F55', '#1D4A2C', '#0B3A4A', '#26306A', '#1F4E6E', '#38461C', '#14504A', '#2B3F5C', '#4A3A12']
TEMA_NOMBRE = {'estudio': 'estudio', 'ansiedad-examenes': 'ansiedad ante los exámenes', 'ansiedad': 'ansiedad', 'depresion': 'depresión', 'estres': 'estrés', 'autoestima': 'autoestima', 'burnout': 'burnout', 'sueno': 'sueño',
               'personalidad': 'personalidad', 'soledad': 'soledad', 'bienestar': 'bienestar', 'resiliencia': 'resiliencia', 'autocompasion': 'autocompasión',
               'autoeficacia': 'autoeficacia', 'habitos': 'hábitos saludables', 'tdah': 'TDAH',
               'relaciones': 'relaciones', 'emociones': 'emociones', 'familia': 'familia y crianza', 'trabajo': 'trabajo'}
USADAS = {}   # fotos ya usadas por tema en esta pasada: cada guía de un mismo tema lleva fotos distintas


def completar(g):
    """Pone lo que falte: fotos del tema en portada y pausas, y frases reales con autor en las pausas sin frase."""
    if g.get('slug') in TITULOS: g['titulo'], g['subtitulo'] = TITULOS[g['slug']]
    e = estilo(g); fus = set()
    usadas = USADAS.setdefault('todas', set())
    po = g.setdefault('portada', {})
    if not po.get('foto'):   # portada: paisaje o escena sin retratos ni oficinas; si el tema no tiene, se busca en calma y esperanza
        po['foto'], po['credito'] = _fotos(e['portada'] + ['esperanza', 'calma', 'meditacion', 'resiliencia'], g['slug'], usadas, solo_paisaje=True)
        if not po['foto']: po['foto'], po['credito'] = _fotos(e['portada'], g['slug'], usadas)
    else: usadas.add(po['foto'])
    if g.get('fotos_capitulos'):   # cuadernos (07/12/2026): una foto real en la cabecera de cada capítulo, distinta en cada uno
        for i, c in enumerate(g.get('capitulos') or []):
            if not c.get('foto'): c['foto'], c['credito'] = _fotos(e['pausas'] + e['portada'], g['slug'] + 'c' + str(i), usadas)
    lista = [s.get('pausa') for s in g.get('secciones') or []] + list(g.get('pausas') or [])
    for i, p in enumerate(lista):
        if p is None: continue
        if not p.get('foto'): p['foto'], p['credito'] = _fotos(e['pausas'] + e['portada'], g['slug'] + str(i), usadas)
        if not p.get('frase'):
            f = _frase(e['frases'], g['slug'] + str(i), fus)
            if f: p['frase'], p['autor_frase'] = f['texto'], f['autor'] + (f' ({f["vida"]})' if f.get('vida') else '')
    return g, e


SAL = os.path.join(AQUI, 'salida')
MESES = 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split()


try:
    import pyphen; _DIC = pyphen.Pyphen(lang='es')
except Exception: _DIC = None


def _partir(texto):
    """Guiones de partición invisibles (&shy;) en palabras largas, para que el texto justificado no deje huecos."""
    if not _DIC: return texto
    return re.sub(r'[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{8,}', lambda m: _DIC.inserted(m.group(0), hyphen='\u00ad'), texto)


def t(s, partir=True):
    """Texto seguro con **negrita** y partición silábica en español."""
    s = _partir(str(s or '')) if partir else str(s or '')
    return re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', html.escape(str(s or ''), quote=False))


def partir_html(h):
    """Partición silábica solo en el texto, nunca dentro de las etiquetas."""
    return re.sub(r'>([^<]+)<', lambda m: '>' + _partir(m.group(1)) + '<', h) if _DIC else h


try: FUENTES = json.load(open(os.path.join(AQUI, 'fuentes.json'), encoding='utf-8'))
except Exception: FUENTES = {}

# Recuadro de ayuda: España, los principales países de habla hispana y Estados Unidos, y el número de emergencias de cualquier país.
# Fuentes: Ministerio de Sanidad (024), CONASAMA (México), CAS (Argentina), MinSalud (Colombia), MINSAL (Chile), MINSA (Perú),
# MSP (Ecuador), 988 Lifeline (EE. UU.). Revisado el 30/11/2026.
PAISES = [('España', '024', 'línea de atención a la conducta suicida, 24 h'), ('México', '800 911 2000', 'Línea de la Vida, 24 h'),
          ('Argentina', '135', 'desde CABA y GBA; resto del país, 0800 345 1435'), ('Colombia', '106', 'línea de salud mental'),
          ('Chile', '*4141', 'prevención del suicidio, 24 h'), ('Perú', '113', 'opción 5, salud mental, 24 h'),
          ('Ecuador', '171', 'Ministerio de Salud Pública'), ('Estados Unidos', '988', 'atiende también en español, 24 h')]
AYUDA = ('<div class="ayuda"><h3>Si lo necesitas ahora</h3><p>Hablar con alguien es el primer paso. Si tienes pensamientos de hacerte daño o estás en peligro, '
         'llama ya. Estas líneas son gratuitas y confidenciales.</p><table class="paises">'
         + ''.join(f'<tr><td>{p}</td><td><b>{n}</b></td><td>{d}</td></tr>' for p, n, d in PAISES)
         + '</table><p class="otros">En cualquier otro país, llama al número de emergencias local: <b>112</b> en Europa y <b>911</b> en gran parte de América.</p></div>')


def sin_color_mix(css):
    """Resuelve color-mix() a rgba() fijos (30/11/2026): algunos visores de PDF (Vista Previa, navegadores) interpretaban mal
    los colores mezclados que deja Chromium y la portada salía rosa. Con rgba() el color es el mismo en todos los visores."""
    vs = {k: v for k, v in re.findall(r'--([a-z]+):(#[0-9A-Fa-f]{6})', css)}
    def rgb(x):
        x = x.strip()
        if x == 'transparent': return None
        if x == 'white': return (255, 255, 255)
        if x == 'black': return (0, 0, 0)
        m = re.match(r'var\(--([a-z]+)\)', x)
        if m: x = vs.get(m.group(1), '#000000')
        return tuple(int(x[i:i + 2], 16) for i in (1, 3, 5))
    def mezcla(m):
        a, pa, b = rgb(m.group(1)), float(m.group(2)) / 100, rgb(m.group(3))
        if b is None: return f'rgba({a[0]},{a[1]},{a[2]},{pa:g})'
        if a is None: return f'rgba({b[0]},{b[1]},{b[2]},{1 - pa:g})'
        c = [round(x * pa + y * (1 - pa)) for x, y in zip(a, b)]
        return f'rgb({c[0]},{c[1]},{c[2]})'
    return re.sub(r'color-mix\(in srgb,\s*([^,]+?)\s+(\d+)%,\s*([^)]+\)?)\s*\)', mezcla, css)


def portada_html(url, velo):
    """Foto de portada con el velo ya pintado en la imagen (30/11/2026). Un degradado CSS con transparencia se guarda en el PDF
    como sombreado con máscara, y algunos visores (Vista Previa, visores de navegador) lo pintaban rosa. Con el velo dentro de la
    foto todos los visores muestran lo mismo. Sin red, se deja el degradado CSS."""
    try:
        import io, base64, urllib.request
        from PIL import Image
        im = Image.open(io.BytesIO(urllib.request.urlopen(re.sub(r'w=\d+', 'w=1600', url), timeout=20).read())).convert('RGB')
        W, H = 1240, 1754   # A4 a 150 ppp, recorte centrado como background-size:cover
        k = max(W / im.width, H / im.height); im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        x, y = (im.width - W) // 2, (im.height - H) // 2; im = im.crop((x, y, x + W, y + H))
        c = tuple(int(velo[i:i + 2], 16) for i in (1, 3, 5))
        paradas = [(0, .55), (.24, 0), (.42, 0), (.64, .78), (1, 1)]
        def alfa(f):
            for (a, va), (b, vb) in zip(paradas, paradas[1:]):
                if f <= b: return va + (vb - va) * (f - a) / (b - a)
            return 1
        mask = Image.new('L', (1, H)); mask.putdata([round(255 * alfa(j / (H - 1))) for j in range(H)])
        im = Image.composite(Image.new('RGB', (W, H), c), im, mask.resize((W, H)))
        b = io.BytesIO(); im.save(b, 'JPEG', quality=86, optimize=True)
        return f'<div class="foto" style="background-image:url(data:image/jpeg;base64,{base64.b64encode(b.getvalue()).decode()})"></div>'
    except Exception as ex:
        print('portada sin velo pintado:', ex)
        return f'<div class="foto" style="background-image:url(\'{html.escape(url)}\')"></div><div class="velo"></div>'


def fecha_larga(iso):
    # 14/12/2026 (Adrian): en las guías solo se muestra el año de edición, nunca el día exacto
    return iso[:4]


def bloque(b):
    if 'p' in b: return f'<p>{t(b["p"])}</p>'
    if 'h' in b: return f'<h3>{t(b["h"], False)}</h3>'
    if 'lista' in b: return '<ul class="lista">' + ''.join(f'<li>{t(x)}</li>' for x in b['lista']) + '</ul>'
    if 'pasos' in b: return '<ol class="pasos">' + ''.join(f'<li><strong>{t(a)}</strong>{t(c)}</li>' for a, c in b['pasos']) + '</ol>'
    if 'nota' in b: return f'<div class="nota"><h4>{t(b["nota"][0], False)}</h4><p>{t(b["nota"][1])}</p></div>'
    if 'cita' in b: return f'<p class="cita">{t(b["cita"], False)}</p>'
    if 'caso' in b: return f'<div class="caso"><div class="eti">Un caso frecuente</div><p>{t(b["caso"])}</p></div>'
    if 'mitos' in b:
        return '<div class="mitos">' + ''.join(f'<div class="mito"><div class="m"><b>Se suele creer</b>{t(m)}</div><div class="r"><b>En realidad</b>{t(r)}</div></div>'
                                              for m, r in b['mitos']) + '</div>'
    return ''


def pausa(p):
    d = p.get('dato') or {}
    dato = (f'<div class="dato"><div class="cifra">{t(d.get("cifra"), False)}</div><p>{t(d.get("texto"))}</p>'
            + (f'<small>Fuente: {t(d["fuente"])}</small>' if d.get('fuente') else '') + '</div>') if d else '<div></div>'
    return (f'<section class="completa pausa"><div class="foto" style="background-image:url(\'{html.escape(p["foto"])}\')"></div>'
            + (f'<div class="credito">Foto: {t(p["credito"])}</div>' if p.get('credito') else '')
            + f'<div class="texto{"" if d else " sin-dato"}"><p class="frase">{t(p["frase"], False)}' + (f'<small>{t(p["autor_frase"])}</small>' if p.get('autor_frase') else '')
            + f'</p>{dato}</div></section>')


def guia(g):
    a = g['autor']; fecha = g.get('fecha') or str(datetime.date.today()); anio = fecha[:4]
    tema = g.get('tema') or g['titulo']
    ini = ''.join(w[0] for w in a['nombre'].split()[:2]).upper()
    g, e = completar(g)
    css = open(os.path.join(AQUI, 'plantilla.css'), encoding='utf-8').read()
    css = css.replace('--tinta:#1F1B33', '--tinta:' + e['tinta']).replace('--violeta:#6A55C2', '--violeta:' + e['acento']) \
             .replace('--lavanda:#EEEAFB', '--lavanda:' + e['claro']).replace('--pizarra:#4A5878', '--pizarra:' + e['pizarra'])
    import hashlib
    _hermanas = sorted(x[:-5] for x in os.listdir(os.path.join(AQUI, 'textos')) if x.endswith('.json') and json.load(open(os.path.join(AQUI, 'textos', x), encoding='utf-8')).get('tema') == g.get('tema'))
    _k = _hermanas.index(g['slug']) if g['slug'] in _hermanas else int(hashlib.md5(g['slug'].encode()).hexdigest(), 16)
    _base = int(hashlib.md5((g.get('tema') or '').encode()).hexdigest(), 16)
    _velo, _luz, _medio = colores_foto((g.get('portada') or {}).get('foto') or '')
    css = css.replace('--papel:#FFFFFF', f'--papel:#FFFFFF;--portada:{g.get("color_portada") or _velo};--luz:{_luz};--medio:{_medio}')
    css = css.replace('var(--pie, "")', json.dumps(f'{a["nombre"]}, {a.get("rol", "").lower()}  ·  {g.get("tipo", "Guía práctica")}: {TEMA_NOMBRE.get(tema, tema)}  ·  AURZANE', ensure_ascii=False))
    _n = a['nombre'].split()
    cita = f'{" ".join(_n[1:]) or _n[0]}, {_n[0][0]}. ({anio}). {g["titulo"]}. AURZANE. https://mind.aurzane.com/guias/{g["slug"]}/'
    css = sin_color_mix(css)
    secs = g.get('secciones') or []
    h = [f'<!doctype html><html lang="es"><head><meta charset="utf-8"><title>{t(g["titulo"], False)}</title>',
         '<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Unbounded:wght@500;600;700&family=Newsreader:ital,opsz,wght@0,6..72,400..700;1,6..72,400..600&family=Manrope:wght@400;500;600;700;800&display=swap" rel="stylesheet">',
         f'<style>{css}</style></head><body>']
    # 1. portada
    po = g.get('portada') or {}
    h.append(f'<section class="completa portada">' + portada_html(po.get("foto", ""), _velo if not g.get("color_portada") else g["color_portada"]) + ''
             f'<div class="arriba"><span class="marca">AURZANE</span><span class="coleccion">{t(g.get("coleccion") or "Colección de guías")}</span></div>'
             f'<div class="bloque"><span class="tipo">{t(g.get("tipo", "Guía práctica"))}</span><h1>{t(g["titulo"], False)}</h1>'
             + (f'<p class="sub">{t(g["subtitulo"], False)}</p>' if g.get('subtitulo') else '')
             + f'<div class="autor"><div><strong>{t(a["nombre"])}</strong>{t(a.get("rol", ""))}</div><div>{fecha_larga(fecha)}</div></div></div>'
             + (f'<div class="credito">Foto: {t(po["credito"])}</div>' if po.get('credito') else '') + '</section>')
    # 2. créditos y derechos
    h.append('<section class="hoja limpia"><div class="creditos">'
             + ('<div class="muestra">Texto de muestra para revisar el diseño. Se sustituye por el texto del autor.</div>' if g.get('muestra') else '')
             + f'<p class="der">© {anio} {t(a["nombre"])} y AURZANE. Todos los derechos reservados.</p>'
             '<p>Queda prohibida la reproducción total o parcial de esta guía, por cualquier medio, sin permiso escrito del autor. Se permite citar fragmentos breves indicando la fuente.</p>'
             f'<h4>Cómo citar esta guía</h4><p>{t(cita)}</p>'
             '<h4>Aviso importante</h4><p>Esta guía es informativa y educativa. No sustituye una evaluación, un diagnóstico ni un tratamiento profesional. '
             'Si estás pasando un mal momento, habla con un profesional de la salud. En España, si tienes pensamientos de hacerte daño, llama al 024 (gratuito, 24 horas); ante una emergencia, al 112.</p>'
             + f'<h4>Edición</h4><p>Primera edición: {fecha_larga(fecha)}. Revisado por {t(a["nombre"])}, {t(a.get("rol", "").lower())}.<br>Fotografías: {t(", ".join(sorted({x for x in [po.get("credito")] + [(s.get("pausa") or {}).get("credito") for s in secs] + [p.get("credito") for p in g.get("pausas") or []] + [c.get("credito") for c in g.get("capitulos") or []] if x})) or "AURZANE")}.</p>'
             + (f'<p>Edita: AURZANE ({t(g["coleccion"])}). Autor: {t(a["nombre"])}.</p>' if g.get('coleccion') else '')
             + '<p>AURZANE · aurzane.com · hola@aurzane.com</p></div></section>')
    # 3. índice
    caps = g.get('capitulos') or [{'titulo': x['titulo'], 'html': ''.join(bloque(b) for b in x.get('bloques') or []), 'entrada': x.get('entrada'), 'pausa': x.get('pausa')} for x in secs]
    pausas = {p.get('tras'): p for p in g.get('pausas') or []}
    for i, c in enumerate(caps, 1):
        if c.get('pausa'): pausas[i] = c['pausa']
    h.append('<section class="hoja limpia indice"><h2>Contenido</h2><ol><li class="extra"><span>·</span>Introducción</li>'
             + ''.join(f'<li><span>{i:02d}</span>{t(c["titulo"], False)}</li>' for i, c in enumerate(caps, 1))
             + ('<li class="extra"><span>·</span>Para llevarte</li>' if g.get('conclusion') else '')
             + '<li class="extra"><span>·</span>Fuentes</li></ol></section>')
    # 4. introducción
    h.append('<section class="hoja intro"><div class="eti">Introducción</div><h2>Antes de empezar</h2>'
             + ''.join(f'<p>{t(p)}</p>' for p in g.get('introduccion') or []) + '</section>')
    # 5. capítulos, con las pausas (6) y el recuadro de ayuda (7) al final de «Cuándo pedir ayuda»
    for i, c in enumerate(caps, 1):
        cuerpo = partir_html(re.sub(r'<h[1-6][^>]*>\s*</h[1-6]>', '', c['html']))
        ayuda = AYUDA if (c['titulo'].startswith('Cuándo pedir ayuda') or (g.get('ayuda') and i == len(caps))) else ''
        clase = ' mitos-cap' if c['titulo'].startswith('Mitos') else ''
        if g.get('compacta'): clase += ' compacta'
        if c.get('uso'): cuerpo += f'<div class="nota"><h4>Cuándo usarlo</h4><p>{t(c["uso"])}</p></div>'
        if c.get('consejo'): cuerpo += f'<div class="nota consejo"><h4>Un consejo</h4><p>{t(c["consejo"])}</p></div>'
        foto = (f'<div class="cap-foto" style="background-image:url(\'{html.escape(c["foto"])}\')"><span>Foto: {t(c.get("credito", ""))}</span></div>') if c.get('foto') else ''
        h.append(f'<section class="cap{clase}">{foto}<div class="num">{i:02d}</div><h2>{t(c["titulo"], False)}</h2>'
                 + (f'<p class="entrada">{t(c["entrada"])}</p>' if c.get('entrada') else '') + cuerpo + ayuda + '</section>')
        if pausas.get(i): h.append(pausa(pausas[i]))
    # 8. conclusión, 9. fuentes, 10. autor
    fin = []
    if g.get('conclusion'):
        fin.append('<section class="cap"><h2>Para llevarte</h2><ul class="llevar">' + ''.join(f'<li>{t(x)}</li>' for x in g['conclusion']) + '</ul></section>')
    fuentes = g.get('fuentes') or FUENTES.get(g.get('tema'), []) + FUENTES.get('_comun', [])
    fin.append('<section class="cap fuentes"><h2>Fuentes</h2><ol>' + ''.join(f'<li>{t(x)}</li>' for x in fuentes) + '</ol>'
               + '</section>')
    h += fin
    # 11. contraportada
    h.append(f'<section class="completa contra"><div class="franja"></div><div class="dentro"><p class="resumen">{t(g.get("contra") or g.get("subtitulo") or g["titulo"], False)}</p>'
             '<div class="marca">AURZANE</div><div class="web">Psicología, aprendizaje y bienestar con base científica · aurzane.com</div></div></section>')
    h.append('</body></html>')
    return '\n'.join(h)


def main(slugs, png=False):
    os.makedirs(SAL, exist_ok=True)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        nav = pw.chromium.launch(); pag = nav.new_page()
        for slug in slugs:
            g = json.load(open(os.path.join(AQUI, 'textos', slug + '.json'), encoding='utf-8'))
            f = os.path.join(SAL, slug + '.html'); open(f, 'w', encoding='utf-8').write(guia(g))
            pag.goto('file://' + f, wait_until='networkidle'); pag.evaluate('document.fonts.ready')
            pdf = os.path.join(SAL, slug + '.pdf')
            pag.pdf(path=pdf, format='A4', print_background=True, prefer_css_page_size=True)
            print('PDF:', pdf, os.path.getsize(pdf) // 1024, 'KB')
            if png: os.system(f'pdftoppm -r 45 -png "{pdf}" "{os.path.join(SAL, slug)}"')
        nav.close()


if __name__ == '__main__':
    args = [x for x in sys.argv[1:] if not x.startswith('--')]
    main(args or [f[:-5] for f in sorted(os.listdir(os.path.join(AQUI, 'textos'))) if f.endswith('.json')], png='--png' in sys.argv)
