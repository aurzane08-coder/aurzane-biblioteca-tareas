"""Compendios clínicos AURZANE (14/12/2026): manuales de técnicas para profesionales escritos por Adrián en Word
(terapia de conducta, cognitivo-conductual, hipnoterapia). Deja el texto maestro para guias-autor/generar.py.
El texto es del autor y no se reescribe: cada módulo (MÓDULO I, «I. Trastornos…», «A. Pruebas…») es un capítulo,
cada técnica un apartado y sus partes (usos, procedimiento, caso) subapartados. Las tablas de Word se conservan.
Uso: python3 guias-autor/importar_compendio.py <archivo.docx> <slug> <tema> [carpeta_salida]"""
import json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from importar_cuaderno import frase, a_html, flujos, sin_dibujos, RESTOS, CORRECCIONES, PROPIOS
# autores y nombres propios de técnicas que no se pasan a minúscula en los títulos
PROPIOS |= set('Chevreul Öst Jacobson Wolpe Meichenbaum Resick Schnicke Shapiro Dugas Ladouceur Deffenbacher Craske Barlow Freeston Marlatt Gordon '
               'Bootzin Spielman Becoña Garner Bemis Fairburn Rosen Saldaña Masters Johnson Kaplan Lewinsohn Orne Erickson Braid Hull Vallejo Godoy '
               'Mesmer Cautela Azrin Nunn Linehan Hayes Rehm Seligman Mahoney Nezu Liberman Jones Cajal Kegel Semans Lazarus Rogers Bandura Skinner '
               'Pavlov Watson Hilgard Weitzenhoffer Spiegel Stanford Harvard Barber Zinn Kabat-Zinn Garnefski Miller Rollnick Prochaska DiClemente'.split())

MODULO = re.compile(r'^(#+\s*)?\**\s*(MÓDULO\s+[IVXLC]+\b.*|[IVXLC]+\.\s+[A-ZÁÉÍÓÚÑ].*|[A-H]\.\s+[A-ZÁÉÍÓÚÑ].*|1\.\s+Fundamentos.*)\**\s*$')
CONTENEDOR = re.compile(r'^\**\s*\d+\.\s+Compendio\b', re.I)      # «2. Compendio exhaustivo de técnicas…»: solo agrupa, sin texto
TECNICA = re.compile(r'^(#+\s*\**\s*(Técnica\s+\d+\s*:.*|[^#*].*)|\**\s*(Técnica\s+\d+\s*:.*)\**|\*\*\d+\.\s+[A-ZÁÉÍÓÚÑ][^*]{8,}\*\*)\s*$')


def limpia_tit(l):
    t = re.sub(r'^#+\s*', '', l).replace('\\', '').strip(' *')
    t = re.sub(r'\s*(---|—|–)\s*', ': ', t)
    if sum(c.isupper() for c in t) > sum(c.isalpha() for c in t) * .6: t = t.lower()
    t = frase(t)
    romano = r'(?i:\b(i|ii|iii|iv|v|vi|vii|viii|ix|x|xi|xii)\b)(?=[.:]|\s*$)'
    t = re.sub(r'(?i:^(módulo|tomo)\s+)' + romano, lambda m: m.group(0).upper().capitalize()[:len(m.group(1))] + m.group(0)[len(m.group(1)):].upper(), t)
    t = re.sub(r'(?i:(tomo)\s+)(i|ii|iii|iv|v|vi)\b', lambda m: m.group(1) + ' ' + m.group(2).upper(), t)
    t = re.sub(r'^' + romano + r'\.', lambda m: m.group(1).upper() + '.', t)
    t = re.sub(r'^(Módulo [IVX]+|[IVX]+|[A-H]|\d+)([.:]\s+)(\w)', lambda m: m.group(1) + '. ' + m.group(3).upper(), t)
    t = re.sub(r'^módulo', 'Módulo', t)
    return t


def importar(docx, slug, tema):
    md = subprocess.run(['pandoc', docx, '-t', 'markdown-simple_tables-multiline_tables', '--wrap=none'], capture_output=True, text=True, check=True).stdout
    for mal, bien in CORRECCIONES.items(): md = md.replace(mal, bien)
    md = md.replace('\\"', '"').replace('\\...', '...')
    lineas = sin_dibujos(flujos([l for l in md.split('\n') if not RESTOS.match(l)]))
    no_vacias = [l for l in lineas if l.strip()]
    titulo = limpia_tit(no_vacias[0])
    subt = limpia_tit(no_vacias[1]) if len(no_vacias) > 1 and re.fullmatch(r'\**[^*]{10,200}\**', no_vacias[1].strip()) and not MODULO.match(no_vacias[1]) else ''
    # si el manual marca sus técnicas con títulos o «Técnica N:», una negrita numerada es una parte de la técnica, no otra técnica
    marcadas = any(re.match(r'^#+\s', l) or re.search(r'Técnica\s+\d+\s*:', l) for l in lineas)
    intro, caps, actual, ultima, top = [], [], None, 0, 0
    for l in lineas[lineas.index(no_vacias[1 if subt else 0]) + 1:]:
        s = l.strip()
        num = re.match(r'^\*\*(\d+)\.\s', s)
        es_mod = bool(MODULO.match(s) or CONTENEDOR.match(s))
        # numeración que vuelve atrás (12 → 3): es otra parte del manual, y las siguientes (4, 5…) también
        partida = bool(num and not es_mod and not marcadas and actual and (int(num.group(1)) < ultima or (top and int(num.group(1)) == top + 1)))
        if es_mod: ultima, top = 0, 0
        elif partida: top, ultima = int(num.group(1)), 0
        elif num and not marcadas: ultima = int(num.group(1))
        if (MODULO.match(s) and not CONTENEDOR.match(s)) or partida:
            t = limpia_tit(s)
            if actual and actual['titulo'] == t: continue          # el Word repite el módulo antes de cada técnica
            actual = {'titulo': t, 'md': []}; caps.append(actual); continue
        if CONTENEDOR.match(s): continue
        if actual is None:
            if s and not s.startswith('#'): intro.append(re.sub(r'\*\*|\*', '', s))
            continue
        if TECNICA.match(s) and len(s) < 220 and not (marcadas and re.match(r'^\*\*\d+\.', s)):
            actual['md'] += ['', '## ' + limpia_tit(s), '']           # técnica → apartado (h3)
        elif re.fullmatch(r'\*\*\s*(\d+\.\s*)?[^*]{3,120}?:?\s*\*\*', s):
            actual['md'] += ['', '#### ' + re.sub(r'^\*\*\s*|\s*\*\*$', '', s).rstrip(':'), '']   # partes de la técnica → subapartado (h4)
        else:
            actual['md'].append(l)
    capitulos = []
    for c in caps:
        h = a_html('\n'.join(c['md']))
        # las tablas de casos (etiqueta | texto) traen anchos de Word que parten la etiqueta en sílabas: se deja que el navegador reparta
        h = re.sub(r'<colgroup>.*?</colgroup>', '', h, flags=re.S); h = re.sub(r'(<table[^>]*?) style="width:[^"]*"', r'\1', h)
        tit = re.sub(r'^(Módulo\s+[IVXLC]+|[IVXLC]+|[A-H]|\d+)\.\s+', '', c['titulo'])   # el número del capítulo ya lo pone la plantilla
        if re.sub(r'<[^>]+>', '', h).strip(): capitulos.append({'titulo': tit[:1].upper() + tit[1:], 'html': h})
    return {'slug': slug, 'titulo': titulo, 'subtitulo': subt, 'autor': {'nombre': 'Adrián Sánchez Samaniego', 'rol': 'Psicólogo clínico'},
            'tipo': 'Compendio clínico para profesionales', 'coleccion': 'Compendios clínicos AURZANE', 'tema': tema, 'mundo': 'mind',
            'fecha': os.environ.get('FECHA_CUADERNO', '2027-01-01'), 'fotos_capitulos': True, 'pausas': [{'tras': 3}, {'tras': 7}],
            'introduccion': intro[:4] or [f'{titulo}: compendio de técnicas para profesionales de la psicología clínica.'],
            'capitulos': capitulos, 'ayuda': False, 'fuentes': [], 'contra': '', 'sinopsis': intro[:2]}


if __name__ == '__main__':
    docx, slug, tema = sys.argv[1:4]
    sal = sys.argv[4] if len(sys.argv) > 4 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'textos')
    g = importar(docx, slug, tema)
    os.makedirs(sal, exist_ok=True)
    json.dump(g, open(os.path.join(sal, slug + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(slug, '|', g['titulo'], '|', g['subtitulo'][:60], '|', len(g['capitulos']), 'capítulos:', ' / '.join(c['titulo'] for c in g['capitulos']))
