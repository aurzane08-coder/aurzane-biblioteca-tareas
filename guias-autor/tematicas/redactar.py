"""Redacción automática de las guías temáticas que faltan (22/12/2026), con Gemini (ai/ia_respaldo.py).
Sigue ENCARGO.md: primero el plan, luego capítulo a capítulo (6.000 a 8.000 palabras), después la versión inglesa adaptada.
Cada guía queda marcada con "borrador_ia": true hasta que Claude la revise; no se publica nada desde aquí.
Las referencias se comprueban en Crossref: las de revista que no aparecen se quitan.
Uso: python3 redactar.py [máximo de guías por ejecución]"""
import json, os, re, sys, time, urllib.request, urllib.parse, unicodedata
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, '..', '..', 'ai'))
from ia_respaldo import generar

ENCARGO = open(os.path.join(AQUI, 'ENCARGO.md'), encoding='utf-8').read()
PENDIENTES = [
    ('Calma tu cuerpo: ejercicios para la ansiedad', 'ansiedad', 'Ejercicios corporales con evidencia: respiración lenta, relajación muscular progresiva, ejercicio físico, estiramientos, anclaje sensorial. Sin repetir el programa general de ansiedad ni el de pánico.'),
    ('Sal del bucle de la tristeza', 'animo', 'Ánimo bajo y activación conductual (Martell, Dimidjian), con plan semanal y registro de actividades. Cuándo es depresión y cuándo pedir ayuda.'),
    ('Regula tus emociones', 'emociones', 'Regulación emocional: modelo de Gross, habilidades DBT (STOP, acción opuesta, PLEASE), etiquetado emocional.'),
    ('Diario de gratitud y bienestar de 8 semanas', 'bienestar', 'Psicología positiva con evidencia (Emmons, Seligman, Lyubomirsky): una ficha por semana durante 8 semanas; límites de la evidencia.'),
    ('Dependencia emocional: vuelve a elegirte', 'relaciones', 'Dependencia emocional en pareja, señales, origen, cómo recuperar autonomía; ayuda si hay maltrato.'),
    ('El síndrome del impostor', 'autoestima', 'Fenómeno del impostor (Clance e Imes, 1978), ciclo del impostor, técnicas cognitivas y de registro de logros.'),
    ('Deja de complacer a todos', 'relaciones', 'Necesidad de aprobación, su origen y cómo cambiarla. Sin repetir la guía de límites (comunicación asertiva).'),
    ('Celos: de la desconfianza a la calma', 'relaciones', 'Celos en pareja: normales y problemáticos, control, ansiedad, técnicas de TCC; señales de violencia de control.'),
    ('Tu historia no te define: heridas de la infancia', 'emociones', 'Experiencias adversas en la infancia (estudio ACE, Felitti 1998), apego, esquemas de Young, resiliencia. Sin pseudociencia como las "cinco heridas".'),
    ('Habla en público sin bloquearte', 'ansiedad', 'Ansiedad al hablar en público: exposición gradual, preparación, técnicas de voz y de atención.'),
    ('Menos móvil, más vida', 'habitos', 'Uso problemático del móvil y redes: qué dice la evidencia (sin alarmismo), plan de reducción, diseño del entorno.'),
    ('Ansiedad ante los exámenes', 'estudio', 'Ansiedad ante exámenes: modelo, técnicas antes y durante el examen, preparación eficaz. Sin repetir la guía de técnicas de estudio.'),
    ('Estudiar o vivir en otro país', 'estudio', 'Adaptación cultural (curva de Lysgaard y críticas), choque cultural, soledad, idioma, red de apoyo.'),
    ('Docentes con energía', 'trabajo', 'Bienestar y prevención del desgaste en profesorado: estrés docente, gestión del aula, límites, recuperación.'),
    ('Rabietas y emociones en niños de 2 a 8 años', 'familia', 'Rabietas y crianza basada en evidencia (programas de parentalidad positiva como Triple P, Incredible Years), para madres y padres.'),
]
REGLAS = ('Escribe en español de España comprensible en Latinoamérica, en segunda persona, frases cortas, ejemplos cotidianos. '
          'PROHIBIDO usar raya larga (—) o media (–): usa comas, puntos o paréntesis. Nada de relleno. Solo datos y técnicas con respaldo científico; '
          'cifras con su fuente en el texto. Nunca inventes autores, años ni cifras: si no estás seguro, no lo pongas. ')


def slug(t):
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')[:70]


SIN_CUPO = {'n': 0}


def ia_json(prompt, maxt=8192):
    for _ in range(3):
        r = generar(prompt, json_mode=True, maxt=maxt, temp=0.4)
        if not r:
            SIN_CUPO['n'] += 1
            if SIN_CUPO['n'] >= 3: raise SystemExit('Gemini sin cupo: se sigue en la próxima ejecución')
            continue
        SIN_CUPO['n'] = 0
        try: return json.loads(r)
        except Exception: time.sleep(5)
    return None


def ia_txt(prompt, maxt=8192):
    for _ in range(3):
        r = generar(prompt, maxt=maxt, temp=0.5)
        if r and len(r) > 200: return r.strip()
        time.sleep(5)
    return ''


def limpiar_html(h):
    h = re.sub(r'^```(?:html)?\s*|\s*```$', '', h.strip())
    h = h.replace('—', ', ').replace('–', ', ')
    h = re.sub(r'</?(?!(p|h3|h4|ul|ol|li|strong|em|table|thead|tbody|tr|th|td|blockquote)\b)[a-z][^>]*>', '', h)
    return re.sub(r'\s(class|style|id)="[^"]*"', '', h)


def en_espanol(h):
    """True si a un texto «en inglés» le queda español (tildes, ñ, ¿, ¡ o palabras muy comunes)."""
    t = re.sub(r'<[^>]+>', ' ', h)
    marcas = len(re.findall(r'[áéíóúñ¿¡]', t)) + len(re.findall(r'\b(que|para|con|los|las|una|por|del|tu|cómo|qué)\b', t, re.I))
    return marcas > max(8, len(t.split()) * 0.01)


def palabras(h): return len(re.sub(r'<[^>]+>', ' ', h).split())


def crossref_ok(ref):
    """True si la referencia de revista aparece en Crossref (título parecido); los libros y guías clínicas se dejan pasar."""
    if not re.search(r'\(\d{4}\)', ref): return False
    if not re.search(r'\d+\(\d+\)|\d+,\s*\d+[-‐]\d+|doi', ref, re.I): return True   # libro, manual o guía clínica
    try:
        u = 'https://api.crossref.org/works?rows=3&query.bibliographic=' + urllib.parse.quote(ref[:300])
        d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'AURZANE/1.0 (mailto:aurzane08@gmail.com)'}), timeout=30))
        pal = set(re.findall(r'[a-záéíóúñ]{5,}', ref.lower()))
        for it in d['message']['items']:
            t = ' '.join(it.get('title', [''])).lower()
            tp = set(re.findall(r'[a-záéíóúñ]{5,}', t))
            if tp and len(tp & pal) / len(tp) >= 0.6: return True
    except Exception as e:
        print('   crossref:', str(e)[:80]); return True
    return False


def plan(titulo, nota):
    return ia_json(ENCARGO + '\n\n' + REGLAS + f'\n\nPrepara el PLAN de la guía «{titulo}». Enfoque: {nota}\nDevuelve JSON con: '
                   '"subtitulo", "contra", "capitulos" (lista de 10 a 12 objetos con "titulo", "entrada" y "puntos": lista de 5 a 8 puntos concretos que debe tratar), '
                   '"fuentes" (10 a 14 referencias APA 7 reales y verificables, sobre todo metaanálisis y guías clínicas), '
                   '"pausas" (2 o 3 objetos con "tras", "frase" real y "autor_frase" real, o refrán con autor "Refrán"), "palabras_clave" (6 búsquedas reales), "ayuda" (true o false).')


def capitulo(titulo, cap, previos, fuentes):
    h = ia_txt(ENCARGO + '\n\n' + REGLAS + f'\n\nGuía: «{titulo}». Capítulos anteriores: {previos}.\nEscribe AHORA SOLO el capítulo «{cap["titulo"]}» '
               f'tratando estos puntos: {"; ".join(cap["puntos"])}.\nPuedes citar estas fuentes (autor, año) cuando corresponda: {"; ".join(fuentes)}.\n'
               'Extensión: entre 600 y 800 palabras. Incluye al menos un ejemplo realista y, si encaja, una ficha o tabla HTML para rellenar. '
               'Devuelve SOLO el HTML del capítulo (p, h3, h4, ul, ol, li, strong, em, table, thead, tbody, tr, th, td, blockquote), sin el título del capítulo, sin markdown.', maxt=6000)
    return limpiar_html(h)


def redactar_es(titulo, tema, nota):
    sl = slug(titulo); ruta = os.path.join(AQUI, 'es', sl + '.json')
    if os.path.exists(ruta): return json.load(open(ruta, encoding='utf-8'))
    print('Plan:', titulo)
    p = plan(titulo, nota)
    if not p or not p.get('capitulos'): print('  sin plan'); return None
    fuentes = [f for f in p.get('fuentes', []) if crossref_ok(f)]
    print(f'  fuentes comprobadas: {len(fuentes)} de {len(p.get("fuentes", []))}')
    caps = []
    for c in p['capitulos']:
        h = capitulo(titulo, c, [x['titulo'] for x in caps], fuentes)
        if palabras(h) < 300: print('  capítulo corto, se repite:', c['titulo']); h = capitulo(titulo, c, [x['titulo'] for x in caps], fuentes)
        caps.append({'titulo': c['titulo'].replace('—', ', '), 'entrada': c.get('entrada', '').replace('—', ', '), 'html': h})
        print(f'  {c["titulo"][:50]}: {palabras(h)} palabras')
    total = sum(palabras(c['html']) for c in caps)
    if total < 6000: print(f'  solo {total} palabras: no se guarda'); return None
    intro = ia_json(REGLAS + f'\nGuía «{titulo}». Capítulos: {[c["titulo"] for c in caps]}. Devuelve JSON con "introduccion" (3 párrafos que expliquen para quién es, qué va a conseguir y cómo usarla) '
                    'y "conclusion" (8 ideas clave, una frase cada una).') or {}
    g = {'slug': sl, 'idioma': 'es', 'par': '', 'tema': tema, 'tipo': 'Guía práctica', 'publico': 'Para todos', 'titulo': titulo,
         'subtitulo': p.get('subtitulo', ''), 'autor': {'nombre': 'Adrián Sánchez Samaniego', 'rol': 'Psicólogo clínico'}, 'fecha': time.strftime('%Y-%m-%d'),
         'introduccion': intro.get('introduccion', []), 'capitulos': caps, 'conclusion': intro.get('conclusion', []), 'contra': p.get('contra', ''),
         'pausas': p.get('pausas', []), 'ayuda': bool(p.get('ayuda')), 'fuentes': fuentes, 'palabras_clave': p.get('palabras_clave', []), 'borrador_ia': True}
    txt = json.dumps(g, ensure_ascii=False, indent=1).replace('—', ', ').replace('–', ', ')
    open(ruta, 'w', encoding='utf-8').write(txt)
    print(f'  guardada: {sl} ({total} palabras)')
    return json.loads(txt)


def adaptar_en(g):
    """Versión inglesa adaptada (no literal), capítulo a capítulo."""
    t = ia_json(f'Translate and adapt this Spanish self-help guide title for native English readers. Title: «{g["titulo"]}». Subtitle: «{g["subtitulo"]}». '
                f'Back cover: «{g["contra"]}». Return JSON with "titulo", "subtitulo", "contra", "palabras_clave" (6 real English searches).') or {}
    if not t.get('titulo'): return None
    sl = slug(t['titulo']); ruta = os.path.join(AQUI, 'en', sl + '.json')
    if os.path.exists(ruta): return None
    RE = ('Rewrite in natural, warm English as a native writer would (not a literal translation). Adapt examples, sayings and resources to an English-speaking audience. '
          'Translate EVERYTHING into English: every paragraph, heading, list item and every table cell and table header. No Spanish words may remain. '
          'Never use em dashes or en dashes. Keep the same HTML tags and all the content and tables. Keep citations (author, year) unchanged. Return only the HTML.')
    caps = []
    for c in g['capitulos']:
        tt = ia_json(f'Translate to natural English. Return JSON with "titulo" and "entrada". titulo: «{c["titulo"]}». entrada: «{c.get("entrada", "")}»') or {}
        h = ''
        for _ in range(2):
            h = limpiar_html(ia_txt(RE + '\n\n' + c['html'], maxt=7000))
            if palabras(h) >= 0.7 * palabras(c['html']) and not en_espanol(h): break
        if palabras(h) < 0.7 * palabras(c['html']) or en_espanol(h): print('  capítulo inglés corto o con español:', c['titulo']); return None
        caps.append({'titulo': tt.get('titulo', c['titulo']), 'entrada': tt.get('entrada', ''), 'html': h})
    resto = ia_json('Translate to natural English. Return JSON with "introduccion" (list), "conclusion" (list) and "pausas" (list of objects with tras, frase, autor_frase; '
                    'use the well-known English wording of real quotes; Spanish sayings become an equivalent English saying with autor_frase "Proverb").\n'
                    + json.dumps({'introduccion': g['introduccion'], 'conclusion': g['conclusion'], 'pausas': g['pausas']}, ensure_ascii=False)) or {}
    e = dict(g); e.update({'slug': sl, 'idioma': 'en', 'par': g['slug'], 'titulo': t['titulo'], 'subtitulo': t.get('subtitulo', ''), 'contra': t.get('contra', ''),
                           'publico': 'For everyone', 'tipo': 'Practical guide', 'autor': {'nombre': 'Adrián Sánchez Samaniego', 'rol': 'Clinical psychologist'},
                           'capitulos': caps, 'introduccion': resto.get('introduccion', []), 'conclusion': resto.get('conclusion', []),
                           'pausas': resto.get('pausas', []), 'palabras_clave': t.get('palabras_clave', []), 'borrador_ia': True})
    open(ruta, 'w', encoding='utf-8').write(json.dumps(e, ensure_ascii=False, indent=1).replace('—', ', ').replace('–', ', '))
    g['par'] = sl
    open(os.path.join(AQUI, 'es', g['slug'] + '.json'), 'w', encoding='utf-8').write(json.dumps(g, ensure_ascii=False, indent=1))
    print('  inglés guardado:', sl)
    return e


def main():
    tope = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    hechas = 0
    pares_en = {json.load(open(os.path.join(AQUI, 'en', f), encoding='utf-8')).get('par') for f in os.listdir(os.path.join(AQUI, 'en'))}
    # 1) versiones inglesas que faltan de guías ya escritas
    for f in sorted(os.listdir(os.path.join(AQUI, 'es'))):
        if hechas >= tope: break
        g = json.load(open(os.path.join(AQUI, 'es', f), encoding='utf-8'))
        if g['slug'] in pares_en or (g.get('par') and os.path.exists(os.path.join(AQUI, 'en', g['par'] + '.json'))): continue
        print('Inglés de:', g['titulo'])
        if adaptar_en(g): hechas += 1
    # 2) guías nuevas
    for titulo, tema, nota in PENDIENTES:
        if hechas >= tope: break
        if os.path.exists(os.path.join(AQUI, 'es', slug(titulo) + '.json')): continue
        g = redactar_es(titulo, tema, nota)
        if g:
            adaptar_en(g); hechas += 1
    print('Guías completadas en esta ejecución:', hechas)


if __name__ == '__main__':
    main()
