"""Completa lo que no escribe el autor en cada guía (30/11/2026): título atractivo, subtítulo, introducción, entrada de cada
capítulo, «Para llevarte», un dato con su fuente (sacado del propio texto de la guía), dos frases reales elegidas de
ai/frases_web.json y la frase de contraportada. Se ejecuta en GitHub (Gemini, con la IA de respaldo).
No toca el texto del autor (los capítulos). Una guía ya completada no se rehace salvo con --rehacer.
Uso: python3 guias-autor/enriquecer.py [slug ...] [--rehacer]"""
import html, json, os, re, sys, hashlib

AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, os.path.join(RAIZ, 'ai')); sys.path.insert(0, AQUI)
from ia_respaldo import generar
from generar import estilo, TITULOS

FRASES = json.load(open(os.path.join(RAIZ, 'ai', 'frases_web.json'), encoding='utf-8'))


def texto(h):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).strip()


def usadas_en_tema(g):
    """Frases ya puestas en otras guías del mismo tema: no se repiten."""
    out = set()
    for x in os.listdir(os.path.join(AQUI, 'textos')):
        if not x.endswith('.json') or x[:-5] == g['slug']: continue
        try: o = json.load(open(os.path.join(AQUI, 'textos', x), encoding='utf-8'))
        except Exception: continue
        if o.get('tema') == g.get('tema'): out |= {p.get('frase') for p in o.get('pausas') or []}
    return out


def candidatas(g):
    temas = estilo(g)['frases'] + ['esperanza', 'vida', 'pensamiento', 'paciencia', 'valor', 'confianza']
    vistas, out = set(), []
    ya = usadas_en_tema(g)
    for tm in temas:
        for f in FRASES:
            if f.get('tema') == tm and f.get('ok') and (f.get('nota') or 0) >= 6 and len(f.get('texto', '')) <= 170 and f['id'] not in vistas and f['texto'] not in ya:
                vistas.add(f['id']); out.append(f)
    out.sort(key=lambda f: hashlib.md5((g['slug'] + f['id']).encode()).hexdigest())
    return out[:30]


def pedir(g):
    caps = g['capitulos']
    base = ' '.join(texto(c['html']) for c in caps[:2])[:6000]
    pasos = '; '.join(re.findall(r'Paso \d+\. ([^<]{5,140})', caps[2]['html'] if len(caps) > 2 else ''))
    cand = candidatas(g)
    lista = '\n'.join(f'{f["id"]}: «{f["texto"]}» ({f["autor"]})' for f in cand)
    prompt = f"""Eres editor de una colección de guías de psicología para el público general, escritas por un psicólogo clínico.
Título de la guía (ya decidido): «{TITULOS.get(g['slug'], ['', ''])[0]}».
Guía: {('ejercicios prácticos') if g.get('compacta') else 'test ' + g['test']}, {'tema' if g.get('compacta') else 'resultado'} «{g['nivel']}» {('(' + g['rango'] + ')') if g.get('rango') else ''}. Tema: {g['tema']}.
Texto del autor (inicio): {base}
Pasos que propone: {pasos}
Frases disponibles (id: texto (autor)):
{lista}

Devuelve SOLO un JSON con estas claves, en español de España, claro y cálido, tuteando, sin rayas largas (—), sin emojis y sin prometer curas:
- "titulo": título atractivo para la portada, de 3 a 8 palabras, que despierte interés y diga de qué trata (puede ser una pregunta). No uses dos puntos.
- "subtitulo": una frase de 12 a 22 palabras que explique qué encontrará el lector.
- "introduccion": lista de 4 o 5 párrafos (de 70 a 110 palabras cada uno, unas 400 palabras en total) que reciban al lector según su resultado: qué mide el test y por qué importa, qué significa estar en este rango, qué va a encontrar en la guía y cómo aprovecharla. Usa la información del texto del autor con tus propias palabras, sin copiar frases enteras, y sin añadir datos que no estén en él.
- "entradas": lista de {len(caps)} frases breves (10 a 22 palabras), una para abrir cada capítulo, en este orden: {' | '.join(c['titulo'] for c in caps)}.{chr(10) + '- "usos": lista de ' + str(len(caps)) + ' frases (15 a 30 palabras), una por capítulo y en el mismo orden, que digan cuándo y durante cuánto tiempo conviene usar ese ejercicio, fieles al texto.' + chr(10) + '- "consejos": lista de ' + str(len(caps)) + ' consejos prácticos (25 a 45 palabras), uno por capítulo y en el mismo orden, con el error más frecuente al practicarlo y cómo evitarlo.' if g.get('compacta') else ''}
- "conclusion": lista de 4 o 5 ideas clave para llevarse (máximo 20 palabras cada una), fieles al texto del autor.
- "dato": un dato numérico que aparezca LITERALMENTE en el texto del autor, con {{"cifra": "la cifra tal cual (por ejemplo 89 %)", "texto": "qué significa en una frase de máximo 25 palabras", "fuente": "la fuente que cita el texto (estudio, guía o escala)"}}. Si el texto no trae ninguna cifra con fuente, pon null. No inventes cifras.
- "frases": lista con 2 ids de la lista de frases, las que mejor acompañen a este lector (tono esperanzador o sereno, nunca negativo, amenazante ni que culpe). Si ninguna encaja, lista vacía.
- "contra": una frase de 15 a 25 palabras para la contraportada que resuma la guía."""
    r = generar(prompt, json_mode=True, temp=0.4)
    try: d = json.loads(r) if r else None
    except Exception: d = None
    if not isinstance(d, dict) or not d.get('titulo'): return None, cand
    return d, cand


def validar(g, d, cand):
    todo = ' '.join(texto(c['html']) for c in g['capitulos'])
    limpia = lambda s: str(s or '').replace('—', ', ').replace('–', '-').strip()
    out = {'titulo': (TITULOS.get(g['slug']) or [limpia(d['titulo']).rstrip('.')])[0], 'subtitulo': (TITULOS.get(g['slug']) or [None, limpia(d.get('subtitulo'))])[1],
           'introduccion': [limpia(x) for x in (d.get('introduccion') or [])][:5],
           'conclusion': [limpia(x) for x in (d.get('conclusion') or [])][:5], 'contra': limpia(d.get('contra'))}
    ent = d.get('entradas') or []
    if len(ent) >= len(g['capitulos']):
        for c, e in zip(g['capitulos'], ent): c['entrada'] = limpia(e)
    usos = d.get('usos') or []
    if g.get('compacta') and len(usos) >= len(g['capitulos']):
        for c, u in zip(g['capitulos'], usos): c['uso'] = limpia(u)
    cons = d.get('consejos') or []
    if g.get('compacta') and len(cons) >= len(g['capitulos']):
        for c, u in zip(g['capitulos'], cons): c['consejo'] = limpia(u)
    dato = d.get('dato') if isinstance(d.get('dato'), dict) else None
    if dato and dato.get('cifra'):
        num = re.sub(r'[^0-9,.]', '', dato['cifra']).strip('.,')
        test = re.sub(r'[^0-9]', '', g.get('test') or '')
        if len(num) >= 2 and num != test and num in todo and len(str(dato.get('fuente') or '')) > 8: out['dato'] = {k: limpia(dato.get(k)) for k in ('cifra', 'texto', 'fuente')}
    por_id = {f['id']: f for f in cand}
    fr = [por_id[i] for i in (d.get('frases') or []) if i in por_id][:2]
    pausas = []
    for k, f in enumerate(fr):
        p = {'tras': 2 if k == 0 else 4, 'frase': f['texto'], 'autor_frase': f['autor'] + (f' ({f["vida"]})' if f.get('vida') else '')}
        if k == 0 and out.get('dato'): p['dato'] = out['dato']
        pausas.append(p)
    if not pausas: pausas = [{'tras': 2, **({'dato': out['dato']} if out.get('dato') else {})}, {'tras': 4}]
    out['pausas'] = pausas
    return out


def main(slugs, rehacer=False):
    hechas = 0
    for slug in slugs:
        f = os.path.join(AQUI, 'textos', slug + '.json')
        g = json.load(open(f, encoding='utf-8'))
        if not g.get('capitulos') or (g.get('enriquecida') and not rehacer): continue
        import time; t0 = time.time(); d, cand = pedir(g); print(f'  {slug}: {time.time() - t0:.0f} s', flush=True)
        if not d: print('sin respuesta de la IA:', slug); continue
        g.update(validar(g, d, cand)); g['enriquecida'] = True
        json.dump(g, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        hechas += 1; print('ok', slug, '·', g['titulo'], flush=True)
        if hechas >= int(os.environ.get('MAX_GUIAS') or 60): break
    print('Guías completadas:', hechas)


if __name__ == '__main__':
    args = [x for x in sys.argv[1:] if not x.startswith('--')]
    todas = sorted(x[:-5] for x in os.listdir(os.path.join(AQUI, 'textos')) if x.endswith('.json') and not x.startswith('muestra'))
    main(args or todas, '--rehacer' in sys.argv)
