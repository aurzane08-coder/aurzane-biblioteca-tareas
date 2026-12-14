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
    (r'^(\*\*|#+\s*)(Introducción\b|Comprender la [Mm]ente)', 'Introducción'),   # 14/12/2026: cuadernos de ansiedad y rumiación
    (r'¿Para quién es esta guía', 'Cómo usar este cuaderno'),
    (r'^(#+\s|\*\*).*Autoevaluación [Ii]nicial', 'Autoevaluación inicial: dónde estás hoy'),
    (r'^(#+\s*|\*\*)(Hoja de [Tt]rabajo: )?Tus [Oo]bjetivos', 'Tus objetivos'),
    (r'¿Qué es exactamente|^\*\*Entender lo que te pasa|^\*\*1\. ¿Qué es la pensatividad', 'Entender lo que te pasa'),
    (r'^#+\s*(?i:capítulo)\s+\d+\s*[:.]', None),
    (r'Cuándo pedir ayuda|Señales (clave |de alerta )?para consultar', 'Cuándo pedir ayuda'),
    (r'^(#+\s|\*\*).*Autoevaluación [Ff]inal', 'Autoevaluación final: mide tu progreso'),
    (r'^#+\s*(🏁\s*)?Conclusión\s*$|^(#\s*|\*\*)Conclusión:', 'Conclusión y plan para mantenerlo'),
]
# erratas encontradas con el corrector (hunspell) y revisadas una a una: solo faltas claras, nunca cambios de estilo
CORRECCIONES = {'universiarios': 'universitarios', 'sufri un': 'sufrió un', 'haber reledo': 'haber releído', 'Pr ovoca': 'Provoca',
                'exámen de admision': 'examen de admisión', 'queel': 'que el', 'sustituyea': 'sustituye a', 'pensarén': 'pensarán'}
# restos de borradores hechos con un asistente que se colaron en el Word («¡Entendido!», «Aquí tienes la propuesta…»): fuera
RESTOS = re.compile(r'^\s*(¡?Entendido\b|¡?Perfecto[,!]\s*aquí|Aquí tienes\b|A continuación tienes\b|Claro, aquí\b|¿Quieres que\b|Si quieres,? (puedo|te)\b|Espero que (esto|te)\b|A continuación se presentan las\s+\**referencias)', re.I)
FLECHA = re.compile(r'^\s*[│|▼↓⬇]\s*$')
ETIQ = re.compile(r'^\s*\\?\[([^\]\\]+)\\?\]\s*$')


FLECHA_SOLA = re.compile(r'^\s*((\\[|^]|[│▼▲↓⬇]|v)\s*)+$')                 # flechas sueltas de un dibujo (\| \^ v │ ▼)
MARCO = re.compile(r'^\s*(\+(\\-|-)+\+\s*)+$')                              # +\-\-\-+ escrito a mano (no es una tabla de Word)
FILA_MARCO = re.compile(r'^\s*\\\|.*\\\|\s*$')                                # \| texto \| dentro de un marco escrito a mano


def sin_dibujos(lineas):
    """Dibujos hechos con caracteres en el Word: flechas sueltas fuera; marcos +---+ con texto dentro pasan a recuadros
    (varios marcos en fila unidos por ───► son pasos de un esquema); un marco vacío con «[ Espacio para… ]» es un recuadro
    en blanco para escribir o dibujar. Las tablas de verdad (+---+ sin escapar) no se tocan."""
    out, i = [], 0
    while i < len(lineas):
        l = lineas[i]
        if FLECHA_SOLA.match(l): i += 1; continue
        if MARCO.match(l) and '\\-' in l:
            filas, j = [], i + 1
            while j < len(lineas) and (not lineas[j].strip() or FILA_MARCO.match(lineas[j])):
                if lineas[j].strip(): filas.append(lineas[j])
                j += 1
            if j < len(lineas) and MARCO.match(lineas[j]): j += 1
            celdas = [[c.strip() for c in re.split(r'\\\|', f)[1:-1]] for f in filas]
            celdas = [[c for c in fila if c and not re.fullmatch(r'[─—\-]*[►>]', c)] for fila in celdas]
            celdas = [f for f in celdas if f]
            if not celdas: i = j; continue
            ancho = max(len(f) for f in celdas)
            if ancho == 1 and len(celdas) == 1 and re.match(r'^\\?\[', celdas[0][0]):
                out += ['', f'<div class="espacio-dibujo">{html.escape(re.sub(r"^\\?\[\s*|\s*\\?\]$", "", celdas[0][0]))}</div>', '']
            else:
                pasos = [' '.join(f[k] for f in celdas if k < len(f)).strip() for k in range(ancho)]
                def paso(t):
                    m = re.match(r'^([A-Z0-9]\.\s*[^|]{2,40}?)\s{1,}(?=[A-ZÁÉÍÓÚÑ])', t)
                    return f'<div class="paso"><b>{html.escape(m.group(1))}</b><span>{html.escape(t[m.end():])}</span></div>' if m else f'<div class="paso"><span>{html.escape(t)}</span></div>'
                out += ['', '<div class="flujo">' + ''.join(paso(t) for t in pasos) + '</div>', '']
            i = j; continue
        if not l.lstrip().startswith(('|', '+')):            # fuera de las tablas de Word (su ancho no se puede tocar)
            l = re.sub(r'(?<![\w\\])\\?\[\s+([A-ZÁÉÍÓÚÑ][^\]]{2,60}?)\s+\\?\]', r'**\1**', l)   # [ PUNTO DE ELECCIÓN ] → negrita
        out.append(l); i += 1
    return out


def fuera_de_tablas(md):
    """Correcciones de texto solo fuera de las tablas de Word: en una tabla en cuadrícula (+---+ y | … |) cambiar la longitud
    de una línea descuadra las columnas y pandoc deja la tabla como texto suelto."""
    out = []
    for l in md.split('\n'):
        if not l.lstrip().startswith(('|', '+')):
            for mal, bien in CORRECCIONES.items(): l = l.replace(mal, bien)
            l = l.replace('ANEXXOS', 'ANEXOS').replace('\\"', '"').replace('\\...', '...')
        out.append(l)
    return '\n'.join(out)


def flujos(lineas):
    """Esquemas escritos a mano con [ETIQUETA], texto y flechas │ ▼ → recuadros encadenados (bloque HTML «flujo»)."""
    out, i = [], 0
    while i < len(lineas):
        m = ETIQ.match(lineas[i])
        if not m: out.append(lineas[i]); i += 1; continue
        pasos, j = [], i
        while j < len(lineas) and ETIQ.match(lineas[j]):
            et = ETIQ.match(lineas[j]).group(1).strip(); j += 1; txt = []
            while j < len(lineas) and not ETIQ.match(lineas[j]) and not FLECHA.match(lineas[j]):
                if lineas[j].strip() and not (txt and not lineas[j - 1].strip() and len(pasos) and False): txt.append(lineas[j].strip())
                if not lineas[j].strip() and txt: break
                j += 1
            pasos.append((et, ' '.join(txt)))
            k = j
            while k < len(lineas) and (not lineas[k].strip() or FLECHA.match(lineas[k])): k += 1
            if any(FLECHA.match(x) for x in lineas[j:k]) and k < len(lineas) and ETIQ.match(lineas[k]): j = k
            else: break
        if len(pasos) < 3: out.append(lineas[i]); i += 1; continue
        cuerpo = ''.join(f'<div class="paso"><b>{html.escape(frase(et.lower()))}</b><span>' + subprocess.run(['pandoc', '-f', 'markdown', '-t', 'html'], input=tx, capture_output=True, text=True).stdout.strip().removeprefix('<p>').removesuffix('</p>') + '</span></div>' for et, tx in pasos)
        out += ['', f'<div class="flujo">{cuerpo}</div>', '']
        i = j
    return out


FIN = r'Referencias [Bb]ibliogr|ANEXX?OS|^\*\*[Ff]uentes y referencias'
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
    t = re.sub(r'^#+\s*(?i:capítulo)\s+\d+\s*[:.]\s*', '', linea).replace('\\', '')
    t = re.sub(r'\s*(---|—|–)\s*', ': ', t)
    partes = t.split(': ', 1)
    t = frase(partes[0]) + (': ' + frase(partes[1])[0].lower() + frase(partes[1])[1:] if len(partes) > 1 else '')
    return t.replace('*', '')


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
    h = re.sub(r'\[\s*(Cumplido|Hecho|x|X)?\s*\]', '☐', h)
    h = re.sub(r'\*\*([^*<>]{1,200}?)\*\*', r'<strong>\1</strong>', h)   # negritas que pandoc no cerró (espacios dentro)   # casillas escritas a mano, también dentro de tablas
    # celda de cabecera unida en Word con las columnas escritas a mano («A | B | C |»): una cabecera por columna
    h = re.sub(r'<th colspan="\d+">(.*?)</th>', lambda m: ''.join(f'<th>{x.strip().rstrip("|").strip()}</th>' for x in m.group(1).split(' | ') if x.strip(' |')) if ' | ' in m.group(1) else m.group(0), h)
    h = re.sub(r'(?<![\w*])\*\*\s*\*\*(?![\w*])|(?<=>)\*\*|\*\*(?=<)', '', h)   # negritas de Word que pandoc deja sueltas en celdas
    # un párrafo que es solo una negrita numerada («**1. ¿Qué es...?**») es un subtítulo
    h = re.sub(r'<p><strong>\s*(\d+\.\s*)?([^<]{3,140}?)\s*</strong></p>', lambda m: f'<h3>{frase(html.unescape(m.group(2)))}</h3>', h)
    return hojas_en_html(h).strip()


def hojas_en_html(h):
    """Hojas de trabajo escritas como apartado («Hoja de trabajo 3: ...»): lo que sigue hasta el siguiente apartado del mismo
    nivel va dentro del recuadro imprimible; casillas, líneas para escribir y tablas con filas en blanco."""
    from bs4 import BeautifulSoup
    s = BeautifulSoup(h, 'html.parser')
    for tit in [x for x in s.find_all(['h3', 'h4']) if re.match(r'^\s*([\d.]+\s*)?(hoja de trabajo|tarjeta de|checklist)\b', x.get_text(), re.I)]:
        if tit.find_parent(class_='hoja-trabajo') or not tit.parent: continue
        nivel = int(tit.name[1])
        caja = s.new_tag('div', attrs={'class': 'hoja-trabajo'})
        cab = s.new_tag('div', attrs={'class': 'ht-titulo'}); cab.string = tit.get_text().strip()
        caja.append(cab)
        nodo = tit.next_sibling
        tit.replace_with(caja)
        while nodo is not None:
            sig = nodo.next_sibling
            if getattr(nodo, 'name', None) in ('h1', 'h2', 'h3', 'h4') and int(nodo.name[1]) <= nivel: break
            if getattr(nodo, 'name', None) == 'div' and 'hoja-trabajo' in (nodo.get('class') or []): break
            caja.append(nodo.extract()); nodo = sig
        for x in caja.find_all(['h4', 'h5', 'h6']):
            x.name = 'p'; x['class'] = 'ht-sub'
        for p in caja.find_all('p'):
            if 'ht-sub' in (p.get('class') or []): continue
            txt = p.get_text()
            if re.match(r'^\s*(\[\s?\]|\(\s?\)|☐)', txt):
                for n in p.find_all(string=re.compile(r'^\s*(\[\s?\]|\(\s?\)|☐)')): n.replace_with(re.sub(r'^\s*(\[\s?\]|\(\s?\)|☐)\s*', '', n))
                p['class'] = 'ht-casilla'; p.insert(0, s.new_tag('i'))
            elif re.search(r'_{6,}', txt):
                for n in p.find_all(string=re.compile(r'_{6,}')): n.replace_with(re.sub(r'\s*_{6,}\s*', ' ', n))
                p['class'] = 'ht-linea'; p.append(s.new_tag('span'))
        for tb in caja.find_all('table'):
            tb['class'] = 'ht-tabla'
            fila = tb.find('tr'); n = len(fila.find_all(['th', 'td'])) if fila else 0
            cuerpo = tb.find('tbody') or tb
            for _ in range(3 if n else 0):
                tr = s.new_tag('tr')
                for _ in range(n): td = s.new_tag('td'); td.string = '\u00a0'; tr.append(td)
                cuerpo.append(tr)
    return str(s)


SEP_EQ = re.compile(r'^\s*={15,}\s*$')
SEP_GUION = re.compile(r'^\s*(\\?-){15,}\s*$')


def parrafos_docx(docx):
    """Párrafos del Word con los espacios tal cual (pandoc los junta y las tablas de texto de las hojas de trabajo se pierden)."""
    import zipfile
    x = zipfile.ZipFile(docx).read('word/document.xml').decode('utf-8')
    return [html.unescape(''.join(a or ('    ' if b else '') for a, b in re.findall(r'<w:t[^>]*>([^<]*)</w:t>|(<w:tab/>)', m.group(0))))
            for m in re.finditer(r'<w:p[ >].*?</w:p>', x, re.S)]


def bloques_hoja(lineas):
    """Rangos [inicio, fin] de cada hoja de trabajo: ===, título, ===, contenido y === de cierre. Si falta el cierre, la hoja
    termina donde empieza la siguiente o donde aparece un título (capítulo, apartado)."""
    eq = [i for i, l in enumerate(lineas) if SEP_EQ.match(l)]
    def abre(i):   # === + título + === (con líneas vacías entre medias)
        sig = [j for j in eq if i < j <= i + 4]
        return bool(sig) and sum(1 for j in range(i + 1, sig[0]) if lineas[j].strip()) == 1
    titulo = re.compile(r'^(#{1,3}\s|\s*Capítulo\s+\d+|\*\*\d+\.|\s*(Módulo|Conclusión|Cuándo pedir ayuda|Señales))')
    out, i = [], 0
    while i < len(lineas):
        if i in eq and abre(i):
            b = next(j for j in eq if i < j <= i + 4)
            j = b + 1
            while j < len(lineas):
                if j in eq: fin = j - 1 if abre(j) else j; break
                if titulo.match(lineas[j]): fin = j - 1; break
                j += 1
            else: fin = len(lineas) - 1
            out.append((i, fin)); i = fin + 1
        else: i += 1
    return out


def celdas(linea, n, cortes):
    """Corta una línea de tabla de texto por las columnas de la cabecera; si una palabra pisa el borde, el corte se mueve al
    espacio más cercano (las tablas escritas a mano no siempre están bien alineadas)."""
    xs = [x.strip() for x in re.split(r'\s{2,}', linea.strip())]
    if len(xs) == n and len(linea) - len(linea.lstrip()) < 2: return xs
    bordes = [0]
    for c in cortes[1:]:
        mejor = c
        for d in (0, -1, 1, -2, 2, -3, 3, -4, 4, -5, 5, -6, 6):
            q = c + d
            if q >= len(linea) or (0 < q and linea[q - 1] == ' '): mejor = q; break
        bordes.append(max(mejor, bordes[-1]))
    return [linea[bordes[i]:(bordes[i + 1] if i + 1 < len(bordes) else None)].strip() for i in range(len(bordes))]


def hoja_html(ls):
    """Hoja de trabajo como recuadro imprimible: título, tablas, casillas y líneas para escribir."""
    e = lambda s: html.escape(EMOJI.sub('', s).strip())
    titulo = next((l for l in ls if l.strip() and not SEP_EQ.match(l)), '')
    cuerpo = ls[ls.index(titulo) + 1:] if titulo in ls else ls
    h, i = [f'<div class="hoja-trabajo"><div class="ht-titulo">{e(frase(titulo.lower()))}</div>'], 0
    cuerpo = [l for l in cuerpo if not SEP_EQ.match(l)]
    while i < len(cuerpo):
        l = cuerpo[i]
        if not l.strip(): i += 1; continue
        if i + 1 < len(cuerpo) and SEP_GUION.match(cuerpo[i + 1]) and len(re.split(r'\s{2,}', l.strip())) >= 2:
            cab = [x.strip() for x in re.split(r'\s{2,}', l.strip())]
            cortes = [m.start() for m in re.finditer(r'(?:^|(?<=\s{2}))\S', l)]
            # filas: una por línea; si las filas ocupan varias líneas, van separadas por una línea vacía y se juntan por columna
            filas, i, grupo = [], i + 2, []
            j = i
            while j < len(cuerpo) and not SEP_EQ.match(cuerpo[j]) and not SEP_GUION.match(cuerpo[j]) and not re.match(r'^\s*(PARTE|PASO)\b', cuerpo[j]): j += 1
            tramo = cuerpo[i:j]
            multilinea = any(not x.strip() for x in tramo[:-1]) and any(x.strip() and x[:3].strip() == '' for x in tramo)
            if multilinea:
                for x in tramo + ['']:
                    if x.strip(): grupo.append(celdas(x, len(cab), cortes))
                    elif grupo:
                        filas.append([' '.join(g[k] for g in grupo if k < len(g) and g[k]).strip() for k in range(len(cab))]); grupo = []
                i = j
            else:
                while i < len(cuerpo) and cuerpo[i].strip() and not SEP_GUION.match(cuerpo[i]) and not SEP_EQ.match(cuerpo[i]):
                    filas.append(celdas(cuerpo[i], len(cab), cortes)); i += 1
            h.append('<table class="ht-tabla"><thead><tr>' + ''.join(f'<th>{e(frase(c.lower()))}</th>' for c in cab) + '</tr></thead><tbody>'
                     + ''.join('<tr>' + ''.join(f'<td>{e(c)}</td>' for c in f) + '</tr>' for f in filas)
                     + ''.join('<tr>' + '<td>&nbsp;</td>' * len(cab) + '</tr>' for _ in range(3)) + '</tbody></table>')
            continue
        if SEP_GUION.match(l): i += 1; continue
        s = l.strip()
        if re.match(r'^(\(\s?\)|\[\s?\]|☐)', s): h.append(f'<p class="ht-casilla"><i></i>{e(re.sub(r"^(\(\s?\)|\[\s?\]|☐)\s*", "", s))}</p>')
        elif re.fullmatch(r'[A-ZÁÉÍÓÚÑ0-9 :()/\-.,]{6,}', s): h.append(f'<p class="ht-sub">{e(frase(s.lower()))}</p>')
        elif re.search(r'_{8,}', s): h.append(f'<p class="ht-linea">{e(re.sub(r"_{8,}", "", s))}<span></span></p>')
        else: h.append(f'<p>{e(s)}</p>')
        i += 1
    return '\n'.join(h) + '</div>'


def importar(docx, slug, tema):
    md = subprocess.run(['pandoc', docx, '-t', 'markdown-simple_tables-multiline_tables', '--wrap=none'], capture_output=True, text=True, check=True).stdout
    # hojas de trabajo: se rehacen desde el Word (con sus columnas) y se meten como HTML en el mismo sitio
    pd = parrafos_docx(docx); hojas_d = bloques_hoja(pd)
    ml = md.split('\n'); hojas_m = bloques_hoja(ml)
    if len(hojas_d) == len(hojas_m):
        for (a, c), (ma, mc) in reversed(list(zip(hojas_d, hojas_m))):
            ml[ma:mc + 1] = ['', hoja_html(pd[a:c + 1]).replace('\n', ''), '']
        md = '\n'.join(ml)
    else:
        print(f'  aviso: {len(hojas_d)} hojas en el Word y {len(hojas_m)} en el texto; se dejan como texto', file=sys.stderr)
    # fórmulas escritas como LaTeX dentro del texto (\\[ \\text{…} = … \\]): se dejan como una línea en negrita y legible
    md = re.sub(r'\\\\\\\[(.+?)\\\\\\\]', lambda m: '\n<p class="formula">' + html.escape(re.sub(r'\\\\(text|mathrm)\{([^}]*)\}', r'\2', m.group(1)).replace('\\\\times', '×').replace('\\\\cdot', '·').strip()) + '</p>\n', md)
    md = re.sub(r'\\text\{([^}]*)\}', r'\1', md)
    md = md.replace('\\approx', '≈').replace('\\times', '×').replace('\\leq', '≤').replace('\\geq', '≥')
    md = re.sub(r'_\{([^}]*)\}', r' \1', md)
    md = md.replace('\\rightarrow', '→').replace('\\leftarrow', '←').replace('\\(', '').replace('\\)', '')
    md = fuera_de_tablas(md)
    lineas = sin_dibujos(flujos([l for l in md.split('\n') if not RESTOS.match(l)]))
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
    # una «Introducción» que es solo el subtítulo del Word (cuadernos de 07/12) no es un capítulo
    capitulos = [c for c in capitulos if c['titulo'] != 'Introducción' or len(re.sub(r'<[^>]+>', '', c['html'])) > 300]
    # referencias, frase y sinopsis de contraportada (después de «Referencias»)
    resto = '\n'.join(lineas[fin:])
    refs = re.split(r'\*\*«', resto)[0]
    fuentes = [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', subprocess.run(['pandoc', '-f', 'markdown', '-t', 'html'], input=x, capture_output=True, text=True).stdout))).strip()
               for x in re.findall(r'^(?:\d+\.|-)\s+(.+(?:\n(?!\d+\.\s|-\s).+)*)', refs, flags=re.M)]
    cita = re.search(r'«([^»]+)»', resto)
    sin = re.split(r'(?i)(?:sinopsis|resumen breve)[^\n]*\n', resto)
    sinopsis = [re.sub(r'^#+\s*', '', EMOJI.sub('', re.sub(r'\*\*|\*|\\', '', p))).strip() for p in sin[-1].split('\n\n') if p.strip() and not p.strip().startswith('-')] if len(sin) > 1 else []
    intro = [p for p in sinopsis if not re.match(r'^(En esta obra|A través de)', p)][:3]
    return {'slug': slug, 'titulo': titulo, 'subtitulo': '', 'autor': {'nombre': 'Adrián Sánchez Samaniego', 'rol': 'Psicólogo clínico'}, 'tipo': 'Cuaderno práctico', 'coleccion': 'Cuadernos AURZANE', 'tema': tema,
            'mundo': 'learn', 'fecha': os.environ.get('FECHA_CUADERNO', '2026-12-07'), 'fotos_capitulos': True, 'pausas': [{'tras': 4}, {'tras': 9}], 'introduccion': intro, 'capitulos': capitulos, 'ayuda': False,
            'fuentes': fuentes, 'contra': (cita.group(1).strip() if cita else ''), 'sinopsis': sinopsis}


if __name__ == '__main__':
    docx, slug, tema = sys.argv[1:4]
    sal = sys.argv[4] if len(sys.argv) > 4 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'textos')
    g = importar(docx, slug, tema)
    os.makedirs(sal, exist_ok=True)
    json.dump(g, open(os.path.join(sal, slug + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(slug, '|', g['titulo'], '|', len(g['capitulos']), 'partes:', ' / '.join(c['titulo'] for c in g['capitulos']), '|', len(g['fuentes']), 'fuentes')
