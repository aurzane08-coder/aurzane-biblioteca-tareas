"""Convierte ingles/fuente.md (la guía de gramática de Adrian, pasada de PDF a Markdown) en ingles/datos.json:
capítulos con su teoría y sus cuadernos (ejercicios, ítems y respuestas), hojas de resumen y apéndices."""
import json, re, os
AQUI = os.path.dirname(os.path.abspath(__file__))
md = open(os.path.join(AQUI, 'fuente.md'), encoding='utf-8').read()
md = re.sub(r'<!-- Start of picture text -->.*?<!-- End of picture text -->', '', md, flags=re.S)
md = re.sub(r'\n## \*\*<u>(.+?)</u>\*\*', r' \1', md)          # título partido por un salto de página
md = md.replace('\u2013', ', ').replace('\u2014', ', ')
# títulos de capítulo completos (los del índice), porque en el PDF algunos se parten en dos líneas
TIT = {16: 'Infinitivo y gerundio', 27: 'Infinitivo y gerundio: formas compuestas y pasivas', 30: 'Concesión y generalización',
       45: 'Concordancia sujeto y verbo, y matices de pronombres y determinantes', 49: 'Cláusulas nominales y grupo nominal complejo',
       37: 'Visión general y ruta C1 a C2', 2: 'Los verbos to be, to have y to do'}
HOJA_TIT = {2: 'Afirmativa, negativa y pregunta (sección 3)'}

def trozos(texto, patron):
    ms = list(re.finditer(patron, texto, re.M))
    for i, m in enumerate(ms):
        fin = ms[i + 1].start() if i + 1 < len(ms) else len(texto)
        yield m, texto[m.end():fin]

def limpiar(t):
    t = re.sub(r'^#{1,6} \*\*([^*\n]{1,40})\*\*\s*$\n(?=#{1,6} )', '', t, flags=re.M)  # restos de títulos partidos
    t = re.sub(r'\n{3,}', '\n\n', t)
    return t.strip()

def ejercicios(c):
    """Separa un cuaderno en ejercicios con ítems y respuestas (puede haber varios bloques de respuestas)."""
    c = re.sub(r'\*\*([A-Z])\.\*\*\s*\*\*', r'**\1. ', c)
    c = re.sub(r'\*\*Respuestas\.?\s*([A-Z]):\*\*', r'**Respuestas.**\n**\1:**', c)
    RESP = r'^(?:#{3,6} )?\*\*Respuestas\.?\*\*\s*'
    EJ = r'^\s*(?:-\s*)?(?:#{3,6} )?\*\*([A-Z])\.\s*(.+?)\*\*(.*)$'
    marcas = sorted([(m.start(), m.end(), 'r', m) for m in re.finditer(RESP, c, re.M)] + [(m.start(), m.end(), 'e', m) for m in re.finditer(EJ, c, re.M)])
    R = {}; ej = []
    for i, (ini, fin, tipo, m) in enumerate(marcas):
        hasta = marcas[i + 1][0] if i + 1 < len(marcas) else len(c)
        bloque = c[fin:hasta]
        if tipo == 'r':
            for x in re.finditer(r'\*\*([A-Z]):\*\*:?\s*(.+?)(?=\s*(?:-\s*)?\*\*[A-Z]:\*\*|\Z)', bloque, re.S):
                R[x.group(1)] = ' '.join(x.group(2).split()).rstrip(' -')
            continue
        letra, enun, resto = m.group(1), m.group(2).strip(), m.group(3).strip()
        linea = re.sub(r'^\s*(?:-\s*)?(?:#{3,6} )?\*\*[A-Z]\.\s*', '', m.group(0))
        items = numerados(bloque)
        texto_libre = ' '.join((resto + ' ' + re.sub(r'^\s*\d+\..*$', '', bloque, flags=re.M)).split())
        if items:   # el enunciado entero, aunque venga en varias negritas (**At, on o** **_in_** **(tiempo).**)
            enun, resto = ' '.join(re.sub(r'\*\*', ' ', linea).split()), ''
        ej.append({'letra': letra, 'enunciado': enun.rstrip('.') + '.', 'nota': texto_libre if not items else resto, 'items': items})
    if not ej:
        partes = re.split(RESP, c, maxsplit=1, flags=re.M)
        enun = re.search(r'^(?:#{3,6} )?\*\*(.+?)\*\*(.*)$', partes[0], re.M)
        resp = partes[1] if len(partes) > 1 else ''
        nums = numerados(resp)
        ej = [{'letra': 'A', 'enunciado': (enun.group(1).strip().rstrip('.') + '.') if enun else 'Completa.', 'nota': enun.group(2).strip() if enun else '',
               'items': numerados(partes[0])}]
        R['A'] = ' '.join(f'{i} {x}' for i, x in enumerate(nums, 1)) if nums else ' '.join(resp.split())
    for e in ej:
        e['respuesta_texto'] = R.get(e['letra'], '')
        e['respuestas'] = separar(e['respuesta_texto'], len(e['items'])) if e['items'] else []
    return ej

def numerados(bloque):
    """Ítems '1. ...', '2. ...' en orden, aunque dos vengan en la misma línea."""
    lineas = re.findall(r'^\s*(\d+)\.\s+(.+?)\s*$', bloque, re.M)
    if not lineas: return []
    txt = ' '.join(f'{n}. {t}' for n, t in lineas)
    out = []; ini = 0; k = 1; pos = []
    while True:
        m = re.compile(r'(?:^|(?<=\s))' + str(k) + r'\.\s').search(txt, ini)
        if not m: break
        pos.append(m); ini = m.end(); k += 1
    for i, m in enumerate(pos):
        fin = pos[i + 1].start() if i + 1 < len(pos) else len(txt)
        out.append(' '.join(txt[m.end():fin].split()))
    return out


def separar(r, n):
    """'1 works. 2 studies. 3 ...' -> ['works.', 'studies.', ...] buscando los números en orden."""
    if not r or n == 0: return []
    pos = []; ini = 0
    for k in range(1, n + 1):
        m = re.compile(r'(?:^|(?<=\s))' + str(k) + r'\s').search(r, ini)
        if not m: return []
        pos.append(m); ini = m.end()
    out = []
    for i, m in enumerate(pos):
        fin = pos[i + 1].start() if i + 1 < len(pos) else len(r)
        out.append(r[m.end():fin].strip())
    return out

datos = {'capitulos': [], 'hojas': [], 'apendices': []}
cuerpo = md[md.index('## **1. La oración en inglés**'):]
prin = md[md.index('## **Cómo está organizada**'):md.index('## **1. La oración en inglés**')]
datos['introduccion'] = limpiar(prin)
ini_hojas = cuerpo.index('## **Hoja 1:'); ini_ap = cuerpo.index('## **Apéndice A')
caps_txt, hojas_txt, ap_txt = cuerpo[:ini_hojas], cuerpo[ini_hojas:ini_ap], cuerpo[ini_ap:]
for m, t in trozos(caps_txt, r'^## \*\*(\d+)\. (.+?)\*\*\s*$'):
    n = int(m.group(1)); titulo = TIT.get(n, m.group(2).strip())
    t = re.sub(r'^#{1,6} \*\*Parte \d.*$', '', t, flags=re.M)
    # la teoría y los cuadernos se intercalan: un cuaderno acaba donde empieza el siguiente apartado (3.4, 3.5...)
    marcas = [(m.start(), 'c', m) for m in re.finditer(r'^#{1,4} \*\*Cuaderno (\d+): (.+?)\*\*\s*$', t, re.M)]
    marcas += [(m.start(), 't', m) for m in re.finditer(r'^#{1,5} \*\*\d+\.\d+\b', t, re.M)]
    marcas.sort(key=lambda x: x[0])
    bloques = []; pos = 0; modo = 't'; actual = None
    def cerrar(hasta):
        txt = t[pos:hasta]
        if modo == 't':
            if txt.strip(): bloques.append({'tipo': 'teoria', 'md': limpiar(txt)})
        else:
            actual['ejercicios'] = ejercicios(txt); bloques.append(actual)
    for ini, tipo, m in marcas:
        if tipo == 't' and modo == 't': continue
        cerrar(ini)
        if tipo == 'c':
            actual = {'tipo': 'cuaderno', 'n': int(m.group(1)), 'titulo': m.group(2).strip()}; modo = 'c'; pos = m.end()
        else:
            modo = 't'; pos = ini
    cerrar(len(t))
    cuads = [b for b in bloques if b['tipo'] == 'cuaderno']
    teoria = '\n\n'.join(b['md'] for b in bloques if b['tipo'] == 'teoria')
    datos['capitulos'].append({'n': n, 'titulo': titulo, 'bloques': bloques, 'cuadernos': cuads})
for m, t in trozos(hojas_txt, r'^## \*\*Hoja (\d+): (.+?)\*\*\s*$'):
    n = int(m.group(1)); datos['hojas'].append({'n': n, 'titulo': HOJA_TIT.get(n, m.group(2).strip()), 'texto': limpiar(t)})
for m, t in trozos(ap_txt, r'^## \*\*Apéndice ([A-C]): (.+?)\*\*\s*$'):
    datos['apendices'].append({'letra': m.group(1), 'titulo': m.group(2).strip(), 'texto': limpiar(t)})
json.dump(datos, open(os.path.join(AQUI, 'datos.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# resumen
mal = 0
for c in datos['capitulos']:
    for q in c['cuadernos']:
        for e in q['ejercicios']:
            if e['items'] and len(e['respuestas']) != len(e['items']):
                mal += 1; print('  sin cuadrar: cap', c['n'], 'cuad', q['n'], e['letra'], len(e['items']), repr(e['respuesta_texto'][:80]))
print(len(datos['capitulos']), 'capítulos,', sum(len(c['cuadernos']) for c in datos['capitulos']), 'cuadernos,',
      sum(len(e['items']) for c in datos['capitulos'] for q in c['cuadernos'] for e in q['ejercicios']), 'ítems,', mal, 'ejercicios sin cuadrar,',
      len(datos['hojas']), 'hojas,', len(datos['apendices']), 'apéndices')
