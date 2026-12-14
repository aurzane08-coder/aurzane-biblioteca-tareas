"""Revisor de guías, cuadernos y compendios de AURZANE (14/12/2026, pedido por Adrian).
Lee el texto maestro ya importado (guias-autor/textos/<slug>.json) y busca lo que no puede salir publicado:
- CRÍTICO (bloquea el PDF y el Kindle): obras ajenas usadas como base («Basado en el Manual de…», «Referencia en Manual»,
  coordinadores o autores de manuales como fuente del texto), restos de conversaciones con asistentes, textos de relleno.
- IMPORTANTE: dibujos con caracteres (│ ▼ +---+), marcas de Word o Markdown sueltas, capítulos vacíos, párrafos repetidos,
  frases en inglés, casos con nombres anglosajones (pueden venir traducidos de otro libro: revisar originalidad).
- AVISO: guía sin fuentes, capítulos muy cortos.
Uso: python3 guias-autor/revisar_cuaderno.py <carpeta_textos> <slug> [<slug>...] --informe REVISION.md
Sale con código 0 siempre; los slugs con críticos se escriben en bloqueados.txt para que el flujo no los maquete."""
import html, json, os, re, sys
from collections import Counter

# Manuales y obras de otros que no pueden figurar como base del texto. Citar un estudio original en «Fuentes» sí se puede;
# lo que no se puede es que el libro esté hecho a partir de otro libro.
OBRA_AJENA = [
    (r'basad[oa]s? en (el|la|los|las) (manual|libro|obra|tratado|protocolos? del tomo)', 'dice que está basado en otro libro'),
    (r'referencia en (el )?manual', 'remite a un manual ajeno en cada técnica'),
    (r'\bmanual (de|para el) (terapia de conducta|tratamiento cognitivo)', 'nombra un manual con derechos de autor'),
    (r'\b(coordinad[oa]s?|dirigid[oa]|coordinadores?)\b[^.]{0,40}\b(por|:)', 'nombra a los coordinadores de otra obra'),
    (r'\bvallejo(-slocker| pareja)?\b', 'cita a Vallejo (Manual de Terapia de Conducta)'),
    (r'\bvicente e\. caballo\b|\bcaballo manrique\b|\b(dowd y caballo|caballo / dowd)\b', 'cita a Caballo (Manual de Tratamiento Cognitivo-Conductual)'),
    (r'\bcuadro \d+\.\d+\b', 'copia un cuadro numerado de otro libro'),
    (r'presentación del manual', 'presenta el texto como un manual ajeno'),
]
RESTOS = [r'¡?entendido\b', r'aquí tienes\b', r'a continuación tienes\b', r'siguiendo (exactamente )?tus \d+ reglas', r'¿quieres que (te|lo|la)\b',
          r'si quieres,? (puedo|te)\b', r'espero que (esto|te) (sea|ayude)', r'como (modelo de lenguaje|ia)\b', r'\bchatgpt\b|\bgemini\b|\bclaude\b',
          r'a continuación se presentan las\s+referencias', r'claro, aquí']
RELLENO = [r'lorem ipsum', r'\bxxx+\b', r'(?-i:\bTODO\b)', r'\[(nombre|insertar|completar)[^\]]*\]', r'soy adrián sánchez, psicólogo clínico\.\.\.']
DIBUJO = r'[│┃▼▲►◄┌┐└┘├┤]|^\s*\+-{5,}|-{8,}\+|\|\s{2,}\||^\s*[v^]\s*$'
MARCAS = r'\*\*|(?<![\w/])##|\\\[|\\\]|\{=html\}'
INGLES = {'the', 'and', 'with', 'your', 'you', 'this', 'that', 'what', 'from', 'will', 'are', 'have', 'for', 'of', 'to', 'is'}
NOMBRES_EN = r'\b(Marcus|Sarah|David|Lisa|John|Emily|Michael|Jessica|Jennifer|Mark|Tom|Anna|Emma|James|Robert|Mary|Linda|Susan|Kevin|Brian|Jake|Kate|Rachel)\b'


def texto(h):
    return html.unescape(re.sub(r'<[^>]+>', ' ', h))


def revisar(g):
    crit, imp, aviso = [], [], []
    partes = [('introducción', ' '.join(g.get('introduccion') or [])), ('subtítulo', g.get('subtitulo') or ''), ('sinopsis', ' '.join(g.get('sinopsis') or [])),
              ('contraportada', g.get('contra') or '')] + [(c['titulo'], texto(c['html'])) for c in g.get('capitulos') or []]
    vistos = Counter()
    for donde, t in partes:
        for rx, motivo in OBRA_AJENA:
            for m in re.finditer(rx, t, re.I):
                crit.append(f'{donde}: {motivo}: «…{t[max(0, m.start() - 50):m.end() + 60].strip()}…»'); break
        for rx in RESTOS + RELLENO:
            m = re.search(rx, t, re.I)
            if m: crit.append(f'{donde}: texto que no es del libro: «…{t[max(0, m.start() - 30):m.end() + 80].strip()}…»')
        for l in t.split('\n'):
            if re.search(DIBUJO, l): imp.append(f'{donde}: dibujo hecho con caracteres: «{l.strip()[:90]}»'); break
        m = re.search(MARCAS, t)
        if m: imp.append(f'{donde}: marca de formato suelta: «…{t[max(0, m.start() - 30):m.end() + 30].strip()}…»')
        for p in re.split(r'\n\s*\n|(?<=[.!?])\s{2,}', t):
            p = re.sub(r'\s+', ' ', p).strip()
            if len(p) > 140 and donde != 'sinopsis' and re.search(r'[a-záéíóú]{4}', p): vistos[p] += 1   # la sinopsis repite la introducción a propósito
            pal = re.findall(r'[a-zA-Z]+', p.lower())
            if len(pal) > 12 and sum(w in INGLES for w in pal) / len(pal) > .18: imp.append(f'{donde}: frase en inglés: «{p[:100]}»')
        nom = set(re.findall(NOMBRES_EN, t))
        if nom: aviso.append(f'{donde}: casos con nombres anglosajones ({", ".join(sorted(nom))}): comprobar que el caso es original y no traducido de otro libro')
    for p, n in vistos.items():
        if n > 1: imp.append(f'párrafo repetido {n} veces: «{p[:90]}…»')
    for c in g.get('capitulos') or []:
        largo = len(texto(c['html']).split())
        if largo < 40: imp.append(f'{c["titulo"]}: capítulo casi vacío ({largo} palabras)')
        elif largo < 150: aviso.append(f'{c["titulo"]}: capítulo corto ({largo} palabras)')
    if not g.get('fuentes'): aviso.append('sin lista de fuentes: añadir las referencias científicas originales (no manuales de otros autores)')
    return list(dict.fromkeys(crit)), list(dict.fromkeys(imp)), list(dict.fromkeys(aviso))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    informe = sys.argv[sys.argv.index('--informe') + 1] if '--informe' in sys.argv else 'REVISION.md'
    carpeta, slugs = args[0], [a for a in args[1:] if a != informe]
    out, bloq = ['# Revisión de guías y cuadernos', '', 'Crítico: no se maqueta hasta corregir el Word. Importante: corregir antes de subir a Kindle. Aviso: mejora recomendada.', ''], []
    for s in slugs:
        f = os.path.join(carpeta, s + '.json')
        if not os.path.exists(f): continue
        g = json.load(open(f, encoding='utf-8'))
        crit, imp, av = revisar(g)
        estado = 'BLOQUEADA' if crit else ('revisar' if imp else 'bien')
        out += [f'## {g.get("titulo", s)} ({s}): {estado}', '']
        for nivel, lista in (('Crítico', crit), ('Importante', imp), ('Aviso', av)):
            for x in lista[:25]: out.append(f'- **{nivel}.** {x}')
            if len(lista) > 25: out.append(f'- {nivel}: y {len(lista) - 25} más del mismo tipo')
        if not (crit or imp or av): out.append('- Sin problemas.')
        out.append('')
        if crit: bloq.append(s); print(f'::error title=Revisor de guías::{s}: {len(crit)} problemas críticos (no se maqueta)')
        elif imp: print(f'::warning title=Revisor de guías::{s}: {len(imp)} cosas que revisar')
        print(s, estado, len(crit), len(imp), len(av))
    open(informe, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    open(os.path.join(os.path.dirname(informe) or '.', 'bloqueados.txt'), 'w').write('\n'.join(bloq) + ('\n' if bloq else ''))


if __name__ == '__main__':
    main()
