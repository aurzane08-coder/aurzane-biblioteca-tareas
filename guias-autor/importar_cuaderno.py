"""Cuadernos de autor (07/12/2026): importa una guía larga de Adrián escrita en Word (estructura de cuaderno: para quién es,
autoevaluación inicial, objetivos, entender el problema, capítulos con hojas de trabajo, cuándo pedir ayuda, autoevaluación
final, conclusión, referencias, frase y sinopsis de contraportada) y deja su texto maestro para guias-autor/generar.py.
El texto es del autor y no se reescribe: solo se ordena, se quitan los marcadores de Word vacíos (aviso legal, «Quién soy»,
índice), los emojis de los títulos y las rayas largas, y los títulos pasan a mayúscula solo al inicio, como se escribe en español.
AURZANE figura como editorial («Cuadernos AURZANE»), la autoría es de Adrián.
Uso: python3 guias-autor/importar_cuaderno.py <archivo.docx> <slug> <tema> [carpeta_salida]"""
import html, json, os, re, subprocess, sys

PROPIOS = {'SOS', 'IEC', 'APA', 'A-B-C', 'Ellis', 'Beck', 'Feynman', 'Mayer', 'Roediger', 'Karpicke', 'Laura', 'Carlos', 'Elena', 'Pablo',
           'Time', 'Blocking', 'Active', 'Recall', 'Testing', 'Effect', 'Spaced', 'Repetition', 'Spacing', 'Interleaved', 'Practice',
           'Domain', 'Knowledge', 'Flashcards', 'Pomodoro', 'Dunlosky', 'Cornell'}
CORTES = [   # (expresión de la línea donde empieza la parte, título de la parte; None = se toma de la línea)
    (r'¿Para quién es esta guía', 'Cómo usar este cuaderno'),
    (r'^#+\s.*Autoevaluación [Ii]nicial', 'Autoevaluación inicial: dónde estás hoy'),
    (r'^#+\s*Tus [Oo]bjetivos', 'Tus objetivos'),
    (r'¿Qué es exactamente', 'Entender lo que te pasa'),
    (r'^#+\s*Capítulo\s+\d+\s*[:.]', None),
    (r'Cuándo pedir ayuda|Señales (clave |de alerta )?para consultar', 'Cuándo pedir ayuda'),
    (r'^#+\s.*Autoevaluación [Ff]inal', 'Autoevaluación final: mide tu progreso'),
    (r'^#+\s*(🏁\s*)?Conclusión\s*$', 'Conclusión y plan para mantenerlo'),
]
FIN = r'Referencias [Bb]ibliogr|ANEXX?OS'
EMOJI = re.compile('[\U0001F300-\U0001FAFF☀-➿️‍]')


def frase(tit):
    """Título en mayúscula solo al inicio (se respetan siglas, nombres propios y lo que va entre paréntesis)."""
    tit = re.sub(r'\s+', ' ', EMOJI.sub('', tit)).strip(' :*')
    out, par = [], 0
    for i, w in enumerate(tit.split(' ')):
        limpio = re.sub(r'[^\wÁÉÍÓÚÑáéíóúñü-]', '', w)
        if i and not par and limpio not in PROPIOS and re.fullmatch(r'[A-ZÁÉÍÓÚÑ][a-záéíóúüñ]+', limpio): w = w[0].lower() + w[1:]
        par += w.count('(') - w.count(')')
        out.append(w)
    t = ' '.join(out)
    m = re.search(r'[A-Za-zÁÉÍÓÚÑáéíóúñ¿¡]', t)
    if m and t[m.start()] in '¿¡': m = re.search(r'[A-Za-zÁÉÍÓÚÑáéíóúñ]', t[m.start() + 1:]) and re.compile(r'[A-Za-zÁÉÍÓÚÑáéíóúñ]').search(t, m.start() + 1)
    return t[:m.start()] + t[m.start()].upper() + t[m.start() + 1:] if m else t


def titulo_capitulo(linea):
    t = re.sub(r'^#+\s*Capítulo\s+\d+\s*[:.]\s*', '', linea).replace('\\', '')
    t = re.sub(r'\s*(---|—|–)\s*', ': ', t)
    partes = t.split(': ', 1)
    t = frase(partes[0]) + (': ' + frase(partes[1])[0].lower() + frase(partes[1])[1:] if len(partes) > 1 else '')
    return t


def a_html(md):
    md = '\n'.join(l for l in md.split('\n') if not re.fullmatch(r'#+\s*', l.strip()))
    md = re.sub(r'^(#+)\s*(.*)$', lambda m: m.group(1) + ' ' + frase(re.sub(r'\s*(---|—|–)\s*', ': ', m.group(2))), md, flags=re.M)
    h = subprocess.run(['pandoc', '-f', 'markdown', '-t', 'html', '--wrap=none'], input=md, capture_output=True, text=True).stdout
    h = re.sub(r'<h1[^>]*>(.*?)</h1>', r'<h3>\1</h3>', h, flags=re.S)
    h = re.sub(r'<h2[^>]*>(.*?)</h2>', r'<h3>\1</h3>', h, flags=re.S)
    h = re.sub(r'<h([3-6])[^>]*>', r'<h\1>', h)
    h = EMOJI.sub('', h)
    h = re.sub(r'\s*—\s*', ', ', h).replace('–', '-')
    h = re.sub(r'<p>\s*</p>', '', h)
    # un párrafo que es solo una negrita numerada («**1. ¿Qué es...?**») es un subtítulo
    h = re.sub(r'<p><strong>\s*(\d+\.\s*)?([^<]{3,140}?)\s*</strong></p>', lambda m: f'<h3>{frase(html.unescape(m.group(2)))}</h3>', h)
    return h.strip()


def importar(docx, slug, tema):
    md = subprocess.run(['pandoc', docx, '-t', 'markdown', '--wrap=none'], capture_output=True, text=True, check=True).stdout
    md = md.replace('ANEXXOS', 'ANEXOS').replace('\\"', '"').replace('\\...', '...')
    lineas = md.split('\n')
    titulo = next((l.strip() for l in lineas[1:8] if l.strip() and l.strip() != 'AURZANE'), slug)
    titulo = frase(titulo.replace('Como preparar el exámen de admision', 'Cómo preparar el examen de admisión'))
    fin = next((i for i, l in enumerate(lineas) if re.search(FIN, l)), len(lineas))
    partes, actual = [], None
    for i, l in enumerate(lineas[:fin]):
        corte = next(((rx, tt) for rx, tt in CORTES if re.search(rx, l)), None)
        if corte and not (actual and corte[1] and actual['titulo'] == corte[1]):
            actual = {'titulo': corte[1] or titulo_capitulo(l), 'md': []}
            partes.append(actual)
            # la línea que abre la parte es su título: no se repite dentro, salvo las preguntas numeradas (1. ¿Para quién...?)
            if re.match(r'^\*\*1\.', l.strip()): actual['md'].append(l)
            continue
        if actual is None: continue   # portada, aviso legal, «Quién soy» e índice de Word: los pone la plantilla
        if re.match(r'^#\s*(Capítulos [Mm]onográficos|Tu [Hh]oja de [Rr]uta|Hoja de [Cc]ompromiso|' + re.escape(titulo[:20]) + ')', l): continue
        actual['md'].append(l)
    capitulos = [{'titulo': p['titulo'], 'html': a_html('\n'.join(p['md']))} for p in partes if '\n'.join(p['md']).strip()]
    # referencias, frase y sinopsis de contraportada (después de «Referencias»)
    resto = '\n'.join(lineas[fin:])
    refs = re.split(r'\*\*«', resto)[0]
    fuentes = [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', subprocess.run(['pandoc', '-f', 'markdown', '-t', 'html'], input=x, capture_output=True, text=True).stdout))).strip()
               for x in re.findall(r'^\d+\.\s+(.+(?:\n(?!\d+\.\s).+)*)', refs, flags=re.M)]
    cita = re.search(r'«([^»]+)»', resto)
    sin = re.split(r'(?i)sinopsis[^\n]*\n', resto)
    sinopsis = [re.sub(r'\*\*|\*|\\', '', p).strip() for p in sin[1].split('\n\n') if p.strip() and not p.strip().startswith('-')] if len(sin) > 1 else []
    intro = [p for p in sinopsis if not re.match(r'^(En esta obra|A través de)', p)][:3]
    return {'slug': slug, 'titulo': titulo, 'subtitulo': '', 'autor': {'nombre': 'Adrián Sánchez Samaniego', 'rol': 'Psicólogo clínico'}, 'tipo': 'Cuaderno práctico', 'coleccion': 'Cuadernos AURZANE', 'tema': tema,
            'mundo': 'learn', 'fecha': '2026-12-07', 'introduccion': intro, 'capitulos': capitulos, 'ayuda': False,
            'fuentes': fuentes, 'contra': (cita.group(1).strip() if cita else ''), 'sinopsis': sinopsis}


if __name__ == '__main__':
    docx, slug, tema = sys.argv[1:4]
    sal = sys.argv[4] if len(sys.argv) > 4 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'textos')
    g = importar(docx, slug, tema)
    os.makedirs(sal, exist_ok=True)
    json.dump(g, open(os.path.join(sal, slug + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(slug, '|', g['titulo'], '|', len(g['capitulos']), 'partes:', ' / '.join(c['titulo'] for c in g['capitulos']), '|', len(g['fuentes']), 'fuentes')
