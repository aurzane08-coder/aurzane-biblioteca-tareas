"""Importa las guías que escribe Adrian en Word (30/11/2026) y deja un texto maestro por guía en guias-autor/textos/<slug>.json.
Uso: python3 guias-autor/importar.py guias-autor/fuente/guias.docx
- Pasa el Word a Markdown con pandoc y lo corta por los títulos «Guía N: ...».
- Cada guía tiene 6 apartados fijos (qué significa, día a día, qué hacer, cuándo pedir ayuda, caso, mitos); cada uno se
  convierte a HTML (pandoc) y se limpia (comillas escapadas, numeración rota de Word, paréntesis de los títulos).
- Lo que no es texto del autor (título atractivo, subtítulo, introducción, dato, frase, conclusión) lo completa
  guias-autor/enriquecer.py; si un campo ya existe en el JSON, la importación no lo pisa.
- Los compendios de técnicas y las guías sin test se guardan aparte (guias-autor/textos/extra/) para ebooks y kits."""
import html, json, os, re, subprocess, sys, unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
TXT = os.path.join(AQUI, 'textos')

# título del Word (en minúsculas y sin tildes, empieza por...) → (slug, tema del estilo, nombre del nivel, rango, test)
GUIAS = [
    ('ansiedad minima', 'ansiedad-minima', 'ansiedad', 'Ansiedad mínima', '0 a 4 puntos', 'GAD-7'),
    ('ansiedad leve', 'ansiedad-leve', 'ansiedad', 'Ansiedad leve', '5 a 9 puntos', 'GAD-7'),
    ('ansiedad moderada', 'ansiedad-moderada', 'ansiedad', 'Ansiedad moderada', '10 a 14 puntos', 'GAD-7'),
    ('ansiedad grave', 'ansiedad-grave', 'ansiedad', 'Ansiedad grave', '15 a 21 puntos', 'GAD-7'),
    ('depresion minima', 'depresion-minima', 'depresion', 'Síntomas mínimos', '0 a 4 puntos', 'PHQ-9'),
    ('depresion leve', 'depresion-leve', 'depresion', 'Síntomas leves', '5 a 9 puntos', 'PHQ-9'),
    ('depresion moderada (', 'depresion-moderada', 'depresion', 'Síntomas moderados', '10 a 14 puntos', 'PHQ-9'),
    ('depresion moderadamente grave', 'depresion-moderadamente-grave', 'depresion', 'Síntomas moderadamente graves', '15 a 19 puntos', 'PHQ-9'),
    ('depresion grave', 'depresion-grave', 'depresion', 'Síntomas graves', '20 a 27 puntos', 'PHQ-9'),
    ('estres normal', 'estres-normal', 'estres', 'Estrés normal', '0 a 14 puntos', 'DASS-21'),
    ('estres leve', 'estres-leve', 'estres', 'Estrés leve', '15 a 18 puntos', 'DASS-21'),
    ('estres moderado', 'estres-moderado', 'estres', 'Estrés moderado', '19 a 25 puntos', 'DASS-21'),
    ('estres alto', 'estres-alto', 'estres', 'Estrés alto', '26 a 33 puntos', 'DASS-21'),
    ('estres muy alto', 'estres-muy-alto', 'estres', 'Estrés muy alto', '34 a 42 puntos', 'DASS-21'),
    ('autoestima baja', 'autoestima-baja', 'autoestima', 'Autoestima baja', '10 a 25 puntos', 'Rosenberg'),
    ('autoestima media', 'autoestima-media', 'autoestima', 'Autoestima media', '26 a 29 puntos', 'Rosenberg'),
    ('autoestima alta', 'autoestima-alta', 'autoestima', 'Autoestima alta', '30 a 40 puntos', 'Rosenberg'),
    ('sin burnout', 'burnout-sin', 'burnout', 'Sin burnout', 'menos de 50 puntos', 'Burnout'),
    ('burnout moderado', 'burnout-moderado', 'burnout', 'Burnout moderado', '50 a 74 puntos', 'Burnout'),
    ('burnout alto', 'burnout-alto', 'burnout', 'Burnout alto', '75 a 100 puntos', 'Burnout'),
    ('duermes bien', 'sueno-bien', 'sueno', 'Duermes bien', '', 'Sueño'),
    ('sueno mejorable', 'sueno-mejorable', 'sueno', 'Sueño mejorable', '', 'Sueño'),
    ('tu sueno necesita atencion', 'sueno-necesita-atencion', 'sueno', 'Tu sueño necesita atención', '', 'Sueño'),
    ('rasgo de apertura', 'personalidad-apertura', 'personalidad', 'Apertura a la experiencia', '', 'Cinco Grandes'),
    ('rasgo de responsabilidad', 'personalidad-responsabilidad', 'personalidad', 'Responsabilidad', '', 'Cinco Grandes'),
    ('rasgo de extraversion', 'personalidad-extraversion', 'personalidad', 'Extraversión', '', 'Cinco Grandes'),
    ('rasgo de amabilidad', 'personalidad-amabilidad', 'personalidad', 'Amabilidad', '', 'Cinco Grandes'),
    ('rasgo de estabilidad', 'personalidad-estabilidad-emocional', 'personalidad', 'Estabilidad emocional', '', 'Cinco Grandes'),
    ('sin soledad', 'soledad-sin', 'soledad', 'No te sientes solo/a', '3 a 5 puntos', 'Soledad'),
    ('soledad no deseada moderada', 'soledad-moderada', 'soledad', 'Soledad moderada', '6 a 9 puntos', 'Soledad'),
    ('soledad no deseada severa', 'soledad-severa', 'soledad', 'Soledad severa', '6 a 9 puntos', 'Soledad'),
    ('bienestar adecuado', 'bienestar-adecuado', 'bienestar', 'Bienestar adecuado', '52 o más puntos', 'WHO-5'),
    ('bienestar bajo', 'bienestar-bajo', 'bienestar', 'Bienestar bajo', '29 a 51 puntos', 'WHO-5'),
    ('bienestar muy bajo', 'bienestar-muy-bajo', 'bienestar', 'Bienestar muy bajo', 'menos de 29 puntos', 'WHO-5'),
    ('resiliencia baja (1', 'resiliencia-baja', 'resiliencia', 'Resiliencia baja', '1 a 2,99 puntos', 'BRS'),
    ('resiliencia normal', 'resiliencia-normal', 'resiliencia', 'Resiliencia normal', '3 a 4,30 puntos', 'BRS'),
    ('resiliencia alta (4', 'resiliencia-alta', 'resiliencia', 'Resiliencia alta', '4,31 a 5 puntos', 'BRS'),
    ('muy insatisfecho', 'satisfaccion-muy-insatisfecho', 'bienestar', 'Muy insatisfecho/a', '5 a 9 puntos', 'SWLS'),
    ('insatisfecho', 'satisfaccion-insatisfecho', 'bienestar', 'Insatisfecho/a', '10 a 14 puntos', 'SWLS'),
    ('algo por debajo', 'satisfaccion-algo-por-debajo', 'bienestar', 'Algo por debajo de la media', '15 a 19 puntos', 'SWLS'),
    ('en la media', 'satisfaccion-en-la-media', 'bienestar', 'En la media', '20 a 24 puntos', 'SWLS'),
    ('alta satisfaccion', 'satisfaccion-alta', 'bienestar', 'Alta satisfacción', '25 a 29 puntos', 'SWLS'),
    ('muy alta satisfaccion', 'satisfaccion-muy-alta', 'bienestar', 'Muy alta satisfacción', '30 a 35 puntos', 'SWLS'),
    ('autocompasion baja', 'autocompasion-baja', 'autocompasion', 'Autocompasión baja', '1 a 2,49 puntos', 'Neff'),
    ('autocompasion moderada', 'autocompasion-moderada', 'autocompasion', 'Autocompasión moderada', '2,5 a 3,5 puntos', 'Neff'),
    ('autocompasion alta', 'autocompasion-alta', 'autocompasion', 'Autocompasión alta', '3,51 a 5 puntos', 'Neff'),
    ('autoeficacia baja', 'autoeficacia-baja', 'autoeficacia', 'Autoeficacia baja', '10 a 24 puntos', 'Schwarzer'),
    ('autoeficacia media', 'autoeficacia-media', 'autoeficacia', 'Autoeficacia media', '25 a 32 puntos', 'Schwarzer'),
    ('autoeficacia alta', 'autoeficacia-alta', 'autoeficacia', 'Autoeficacia alta', '33 a 40 puntos', 'Schwarzer'),
    ('estilo de vida poco saludable', 'habitos-poco-saludable', 'habitos', 'Estilo de vida poco saludable', '', 'SLIQ'),
    ('estilo de vida intermedio', 'habitos-intermedio', 'habitos', 'Estilo de vida intermedio', '', 'SLIQ'),
    ('estilo de vida saludable', 'habitos-saludable', 'habitos', 'Estilo de vida saludable', '', 'SLIQ'),
    ('compatible con tdah', 'tdah-compatible', 'tdah', 'Compatible con TDAH', '4 o más en la zona marcada', 'ASRS'),
    ('poco compatible con tdah', 'tdah-poco-compatible', 'tdah', 'Poco compatible con TDAH', 'menos de 4', 'ASRS'),
    # sin test todavía: se guardan aparte
    ('sin sobrecarga', 'extra/cuidadores-sin-sobrecarga', 'bienestar', 'Cuidado sostenible', '', 'Cuidadores'),
    ('sobrecarga moderada', 'extra/cuidadores-sobrecarga-moderada', 'burnout', 'Sobrecarga moderada', '', 'Cuidadores'),
    ('sobrecarga severa', 'extra/cuidadores-sobrecarga-severa', 'burnout', 'Sobrecarga severa', '', 'Cuidadores'),
    ('alta resiliencia', 'extra/resiliencia-general-alta', 'resiliencia', 'Alta resiliencia', '', 'Resiliencia'),
    ('resiliencia moderada', 'extra/resiliencia-general-moderada', 'resiliencia', 'Resiliencia en desarrollo', '', 'Resiliencia'),
    ('resiliencia baja / vulnerabilidad', 'extra/resiliencia-general-baja', 'resiliencia', 'Resiliencia baja', '', 'Resiliencia'),
]
APARTADOS = ['Qué significa tu resultado', 'Qué puedes notar en tu día a día', 'Qué hacer esta semana', 'Cuándo pedir ayuda',
             'Un caso de consulta', 'Mitos y realidades']


def norm(t):
    t = unicodedata.normalize('NFKD', t or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'\s+', ' ', re.sub(r'[*_#$\\]', '', t)).strip()


def a_html(md):
    r = subprocess.run(['pandoc', '-f', 'markdown', '-t', 'html5', '--wrap=none'], input=md, capture_output=True, text=True, check=True)
    h = r.stdout
    h = re.sub(r'<ol( start="\d+")?( type="[^"]+")?>', '<ol>', h)              # la numeración de Word salta (5, 6, 7...): se reinicia
    h = re.sub(r'<blockquote>', '<blockquote class="caso">', h)
    h = re.sub(r'\s*\((?:Guía|Gu&iacute;a)[^)]*\)\s*(?=</strong>)', '', h)      # «(Guía detallada de ...)» en títulos internos
    h = h.replace('❌ ', '').replace('✅ ', '')
    return h.strip()


def limpiar(md):
    md = md.replace('\\"', '"').replace("\\'", "'").replace('\\...', '…').replace('\\-', '-').replace('\\[', '[').replace('\\]', ']')
    md = re.sub(r'^#{4} \*\*(PASO|Paso) (\d+):\s*', r'#### **Paso \2. ', md, flags=re.M)
    return md


def trocear(md):
    """[(titulo, cuerpo_md)] por cada «Guía N:» o compendio (título de nivel 1)."""
    lineas = md.split('\n'); trozos, act = [], None
    for ln in lineas:
        m = re.match(r'^(?:#|\$\$)\s*\*\*(.+?)\*\*\s*$', ln)
        if m:
            if act: trozos.append(act)
            act = [m.group(1), []]; continue
        if act: act[1].append(ln)
    if act: trozos.append(act)
    return [(t, '\n'.join(c)) for t, c in trozos]


def apartados(cuerpo):
    partes = re.split(r'^### \*\*(\d)\.\s*(.+?)\*\*\s*$', cuerpo, flags=re.M)
    out = {}
    for i in range(1, len(partes) - 2, 3):
        out[int(partes[i])] = partes[i + 2].strip()
    return out


def main(docx):
    md = subprocess.run(['pandoc', docx, '-t', 'markdown', '--wrap=none'], capture_output=True, text=True, check=True).stdout
    md = limpiar(md)
    os.makedirs(os.path.join(TXT, 'extra'), exist_ok=True)
    hechos, sin_casar, compendios = [], [], []
    usados = set()
    for titulo, cuerpo in trocear(md):
        n = norm(titulo)
        m = re.match(r'^guia \d+:\s*(.+)$', n)
        if not m:
            if len(cuerpo) > 3000:
                compendios.append(titulo)
                slug = f'extra/compendio-{len(compendios):02d}-' + re.sub(r'[^a-z0-9]+', '-', re.sub(r'^(guia|compendio) ', '', norm(titulo)))[:50].strip('-')
                json.dump({'slug': slug, 'titulo_original': titulo, 'html': a_html(cuerpo)}, open(os.path.join(TXT, slug + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            continue
        nombre = m.group(1)
        g = next((x for x in GUIAS if nombre.startswith(x[0]) and x[1] not in usados), None)
        if not g: sin_casar.append(titulo); continue
        usados.add(g[1])
        ap = apartados(cuerpo)
        if len(ap) < 5: sin_casar.append(titulo + f' (solo {len(ap)} apartados)'); continue
        f = os.path.join(TXT, g[1] + '.json')
        previo = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}
        d = dict(previo)
        d.update({'slug': g[1].split('/')[-1], 'tema': g[2], 'nivel': g[3], 'rango': g[4], 'test': g[5], 'titulo_original': titulo,
                  'autor': {'nombre': 'Adrián Sánchez Samaniego', 'rol': 'Psicólogo clínico',
                            'bio': 'Psicólogo clínico con experiencia en adolescentes, adultos y personas mayores, en evaluación psicológica y en orientación. Creador de AURZANE, un proyecto de psicología y aprendizaje con base científica.'},
                  'capitulos': [{'titulo': APARTADOS[k - 1], 'html': a_html(ap[k])} for k in sorted(ap) if 1 <= k <= 6]})
        d.setdefault('titulo', g[3]); d.setdefault('fecha', '2026-11-30')
        json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        hechos.append(g[1])
    faltan = [x[1] for x in GUIAS if x[1] not in usados]
    print(f'Guías importadas: {len(hechos)}; compendios: {len(compendios)}')
    if sin_casar: print('Sin casar:', *sin_casar, sep='\n  ')
    if faltan: print('Faltan en el Word:', *faltan, sep='\n  ')


EJERCICIOS = {'ansiedad': ('ejercicios-ansiedad', 'Ejercicios para la ansiedad'), 'sueno': ('ejercicios-sueno', 'Ejercicios para dormir mejor'),
              'estres': ('ejercicios-estres', 'Ejercicios para el estrés')}


def ejercicios(docx):
    """«Reprograma tu cerebro» (30/11/2026): técnicas por tema, cada una con «Qué hacer» y «Explicación». Una guía por tema."""
    md = limpiar(subprocess.run(['pandoc', docx, '-t', 'markdown', '--wrap=none'], capture_output=True, text=True, check=True).stdout)
    partes = re.split(r'^\*\*\d\.\s*Técnicas y Ejercicios para (?:el |la )?(.+?)\*\*\s*$', md, flags=re.M)
    for i in range(1, len(partes) - 1, 2):
        n = norm(partes[i]); tema = 'ansiedad' if 'ansiedad' in n else 'sueno' if 'sueno' in n else 'estres'
        slug, nivel = EJERCICIOS[tema]
        tecnicas = re.split(r'^-   \*\*(.+?)\*\*\s*$', partes[i + 1], flags=re.M)
        caps = []
        for k in range(1, len(tecnicas) - 1, 2):
            cuerpo = re.sub(r'^    ', '', tecnicas[k + 1], flags=re.M)
            caps.append({'titulo': tecnicas[k].strip().replace('*', ''), 'html': a_html(cuerpo)})
        f = os.path.join(TXT, slug + '.json')
        d = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}
        d.update({'slug': slug, 'tema': tema, 'nivel': nivel, 'rango': '', 'test': 'Ejercicios', 'tipo': 'Ejercicios prácticos', 'compacta': True, 'ayuda': True,
                  'autor': {'nombre': 'Adrián Sánchez Samaniego', 'rol': 'Psicólogo clínico'}, 'capitulos': caps})
        d.setdefault('titulo', nivel); d.setdefault('fecha', '2026-11-30')
        json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('ejercicios:', slug, len(caps), 'técnicas')


if __name__ == '__main__':
    if '--ejercicios' in sys.argv: ejercicios(sys.argv[1])
    else: main(sys.argv[1])
