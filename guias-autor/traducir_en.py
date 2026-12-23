"""Guías de MIND en inglés (21/12/2026), punto 2 del plan de inglés (diseno/PLAN-INGLES.md).
Traduce el texto maestro de cada guía (guias-autor/textos/<slug>.json) a guias-autor/textos_en/<slug>.json:
  1. La IA de AURZANE (Gemini, con varios modelos por turnos) traduce y adapta al lector de EE. UU., Reino Unido, Canadá y Australia
     todos los textos visibles, sin cambiar datos, cifras, estudios ni consejos, y sin rayas largas.
  2. Se comprueba que el HTML de cada capítulo conserva las mismas etiquetas y que no queda nada en español.
  3. Una segunda pasada puntúa la traducción frente al original; solo se guarda con 8/10 o más.
Si el texto español cambia, su versión inglesa se rehace sola (huella del original en _origen).
Pocas guías por ejecución (MAX, 2 por defecto): el cupo gratuito de la IA lo comparte el resto de AURZANE."""
import os, re, sys, json, hashlib
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, '..', 'ai'))
from ia_respaldo import generar as ia
sys.path.insert(0, AQUI)
import generar as G   # completar(): títulos, fotos y frases de las pausas, igual que la web española

ES, EN = os.path.join(AQUI, 'textos'), os.path.join(AQUI, 'textos_en')
MAX = int(os.environ.get('MAX') or 2)
# claves que no se traducen: identificadores, fechas, fotos, créditos, el nombre del autor y las fuentes citadas
NO = {'slug', 'tema', 'fecha', 'enriquecida', 'tras', 'foto', 'credito', 'nombre', 'test', 'compacta', 'fuente', 'acento', 'tinta', 'claro', 'pizarra', 'ayuda', 'paleta'}
ETQ = re.compile(r'<(/?[a-zA-Z][a-zA-Z0-9]*)')
ESP = re.compile(r'\b(que|para|los|las|del|una|con|por|cuando|también|puedes|tu|está|semana)\b')


def huella(d): return hashlib.sha1(json.dumps(d, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]


def recoger(x, ruta=(), out=None):
    """Todos los textos traducibles con su ruta dentro del JSON."""
    out = {} if out is None else out
    if isinstance(x, dict):
        for k, v in x.items():
            if k in NO or k == 'portada': continue
            recoger(v, ruta + (k,), out)
    elif isinstance(x, list):
        for i, v in enumerate(x): recoger(v, ruta + (i,), out)
    elif isinstance(x, str) and re.search(r'[A-Za-zÁÉÍÓÚáéíóúñÑ]', x) and not re.match(r'^https?://', x):
        out['/'.join(map(str, ruta))] = x
    return out


def poner(d, ruta, valor):
    partes = [int(p) if p.isdigit() else p for p in ruta.split('/')]
    for p in partes[:-1]: d = d[p]
    d[partes[-1]] = valor


def traducir(textos):
    pedir = ('You translate a practical psychology guide written by a clinical psychologist for AURZANE, a free science-communication website, '
             'from Spanish into natural, warm and precise English for readers in the US, UK, Canada and Australia. You get a JSON object whose values are '
             'texts (some contain HTML). Return a JSON object with EXACTLY the same keys and every value translated. Rules: never change facts, numbers, '
             'score ranges, scale names (GAD-7, PHQ-9...), study details or advice, and do not add or remove information; keep every HTML tag and attribute exactly as it is, '
             'in the same order; do not use em dashes or en dashes (use commas, colons or full stops); translate quotations by famous people into their usual English '
             'wording and the word "Refrán" as "Proverb"; Spanish-only services (such as the 024 phone line) may be described as being in Spain. '
             'Reply with the JSON only.\n\n' + json.dumps(textos, ensure_ascii=False))
    for _ in range(2):
        r = ia(pedir, json_mode=True, temp=0.2, maxt=60000, t=300)
        try: j = json.loads(re.sub(r'^```[a-z]*\s*|\s*```$', '', (r or '').strip()))
        except Exception: print('  respuesta no legible'); continue
        malos = [k for k in textos if k not in j or not isinstance(j[k], str) or ETQ.findall(j[k]) != ETQ.findall(textos[k])]
        if malos: print(f'  {len(malos)} textos sin traducir o con el HTML cambiado (p. ej. {malos[0]}); reintento'); continue
        return {k: j[k].replace(' — ', ', ').replace('—', ', ').replace(' – ', ', ') for k in textos}
    return None


def nota(es, en):
    plano = lambda d: re.sub(r'<[^>]+>', ' ', '\n'.join(d.values()))
    r = ia('You review translations for AURZANE. Score from 1 to 10 this English version of a psychology guide against the Spanish original: same facts, numbers, '
           'advice and caveats, nothing added or missing, natural English for a general reader, no leftover Spanish. '
           'Reply ONLY with JSON: {"score": <1-10>, "reason": "<one sentence>"}\n\nSPANISH:\n' + plano(es)[:14000] + '\n\nENGLISH:\n' + plano(en)[:14000],
           json_mode=True, temp=0, maxt=2000)
    try: j = json.loads(r)
    except Exception: j = {}
    return int(j.get('score') or 0), str(j.get('reason') or '')


def main():
    os.makedirs(EN, exist_ok=True)
    hechas = seguidos = 0
    for f in sorted(os.listdir(ES)):
        if not f.endswith('.json'): continue
        g = json.load(open(os.path.join(ES, f), encoding='utf-8'))
        if not g.get('capitulos') or not g.get('enriquecida') or g.get('par'): continue   # temáticas: ya escritas en inglés
        h = huella(g); dest = os.path.join(EN, f)
        g, _ = G.completar(g)   # se traduce la guía tal como sale en la web (título definitivo, frases de las pausas)
        if os.path.exists(dest) and json.load(open(dest, encoding='utf-8')).get('_origen') == h: continue
        if hechas >= MAX: continue
        hechas += 1
        print('Traduciendo', g['slug'])
        textos = recoger(g)
        en = traducir(textos)
        if not en:
            print('::warning::Sin traducción válida para', g['slug']); seguidos += 1
            if seguidos >= 2: print('Dos fallos seguidos: sin cupo de IA por hoy, se sigue mañana'); break
            continue
        seguidos = 0
        restos = [k for k, v in en.items() if len(ESP.findall(re.sub(r'<[^>]+>', ' ', v).lower())) >= 3]
        if restos: print('::warning::Quedan frases en español en', g['slug'], restos[:3]); continue
        nt, motivo = nota(textos, en)
        print(f'  nota {nt}/10: {motivo}')
        if nt < 8: print('::warning::Traducción de', g['slug'], 'con', nt, '/10, no se guarda:', motivo); continue
        out = json.loads(json.dumps(g))
        for k, v in en.items(): poner(out, k, v)
        for c_es, c_en in zip(g.get('capitulos') or [], out.get('capitulos') or []):
            if (c_es.get('titulo') or '').startswith('Cuándo pedir ayuda'): c_en['_ayuda'] = True   # capítulo que lleva las líneas de crisis
        out['_origen'] = h; out['_nota'] = nt
        json.dump(out, open(dest, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('  guardada', dest)
    print('Guías en inglés:', len([x for x in os.listdir(EN) if x.endswith('.json')]), 'de', len([x for x in os.listdir(ES) if x.endswith('.json')]))


if __name__ == '__main__':
    main()
