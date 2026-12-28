"""Texto propio para las fichas de universidades casi iguales a otras (22/12/2026, pedido de Adrian).
El detector de calidad marcaba unas 8.400 fichas como casi duplicadas: sus frases salen de la misma plantilla y, quitando el
nombre y las cifras, se parecen demasiado. Esas fichas salen de Google (univ/gen/gen.py, univ/data/fuera_duplicadas.json) hasta
que tengan un texto propio. Este script lo escribe:
  - datos de cada ficha: univ/data/fichas_hechos_pend.json (lo deja gen.py en cada publicación; primero las que tienen
    impresiones en Google y las de países hispanohablantes);
  - la IA escribe una guía corta de orientación SOLO con esos datos (sin cifras ni hechos inventados);
  - comprobaciones automáticas: nombre de la institución, largo, tildes, sin rayas largas, y toda cifra del texto tiene que
    estar en los datos;
  - una segunda pasada de la IA la revisa contra los datos y le pone nota; solo se guarda con nota 8 o más.
Salida: univ/data/textos_propios.json {url: {titulo, parrafos, faq, nota, fecha}}. La ficha vuelve a Google en la siguiente
publicación (univ-publicar.yml), salvo las retenidas hasta la respuesta de AdSense (univ/data/retenidas_adsense.json), que se
mejoran pero siguen fuera hasta que Adrian ponga "devolver": true. Orden de la cola (gen.py): mejorables con impresiones en Google,
después retenidas y el resto. Uso: MAX=120 python3 univ/textos_propios.py"""
import json, os, re, sys, time, datetime
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, 'ai')); import ia_respaldo; from ia_respaldo import generar
D = os.path.join(RAIZ, 'univ', 'data')
PEND, SAL = os.path.join(D, 'fichas_hechos_pend.json'), os.path.join(D, 'textos_propios.json')
MAX = int(os.environ.get('MAX') or 120)
HASTA = time.time() + int(os.environ.get('SEGUNDOS') or 3000)
HOY = datetime.date.today().isoformat()


def leer(f, d):
    try: return json.load(open(f, encoding='utf-8'))
    except Exception: return d


def ia_json(prompt, temp=0.4):
    t = generar(prompt, json_mode=True, temp=temp)
    if not t: return None
    try: return json.loads(t[min([i for i in (t.find('{'), t.find('[')) if i >= 0]):])
    except Exception: return None


def cifras(t):
    return {re.sub(r'[.,\s]', '', n) for n in re.findall(r'\d[\d.,]*\d|\d', t or '')}


ESCRIBE = """Eres orientador vocacional y escribes en español neutro, claro y cercano, para estudiantes y familias de cualquier país
hispanohablante que están decidiendo dónde estudiar (nada de palabras solo de España: vale, tío, móvil, ordenador, piso, coger). Escribe una guía corta y ÚNICA sobre esta institución usando SOLO los datos de abajo.

Reglas obligatorias:
- 3 párrafos, entre 170 y 260 palabras en total. Escribe con todas las tildes y la ñ.
- Nombra la institución tal cual: «{nombre}».
- Párrafo 1: qué es y dónde está, y lo que la distingue según los datos (tamaño, áreas fuertes, investigación, antigüedad,
  modalidad en línea, cifras oficiales si las hay…). Párrafo 2: para qué tipo de estudiante encaja y qué conviene mirar de su oferta
  (cita 2 o 3 carreras o áreas concretas de los datos si las hay). Párrafo 3: cómo compararla con otras de su ciudad
  ({misma_ciudad} más en la misma ciudad{vec}) y qué comprobar antes de matricularse (requisitos, precios y plazos en su web oficial).
- Si los datos traen cifras oficiales (estudiantes, titulados, profesorado, oferta oficial, admisión, costes) cita al menos una con su
  fuente tal como aparece en los datos («según …»). Usa también la comparación con su ciudad, su región y su país si está en los datos.
- NO inventes nada: ni cifras, ni rankings, ni premios, ni precios, ni fechas que no estén en los datos. Si un dato no está, no lo menciones.
- No uses rayas largas (—), ni frases de relleno («en conclusión», «sin duda», «en el mundo actual»), ni mayúsculas para destacar.
- Las «vecinas» pueden incluir instituciones de otra ciudad con el mismo nombre en otro estado o región: si una no encaja con la
  ubicación de esta institución, no la nombres y compara solo con las de su mismo estado o región.
- Cada guía tiene que ser específica de esta institución: no uses frases hechas que valdrían para cualquier otra.
- Añade 2 preguntas frecuentes útiles y específicas de esta institución, con respuestas breves basadas en los datos.

Datos:
{datos}

Responde solo con JSON: {{"titulo": "Guía para elegir {nombre}", "parrafos": ["...", "...", "..."], "faq": [{{"p": "...", "r": "..."}}, {{"p": "...", "r": "..."}}]}}"""

REVISA = """Revisa esta guía sobre una institución educativa comparándola con sus datos. Puntúa de 1 a 10:
10 = todo lo que afirma está en los datos, es útil, específica de esta institución, bien escrita en español con tildes.
Resta mucho si inventa cifras, hechos, rankings, precios o carreras que no están en los datos, si es genérica (valdría para
cualquier otra institución cambiando el nombre), si tiene errores de lengua, si usa palabras solo de España o si compara con
instituciones que por los datos están en otra ciudad u otro estado.

Datos:
{datos}

Guía:
{guia}

Responde solo con JSON: {{"nota": 0, "problemas": ["..."]}}"""


def datos_txt(h):
    l = [f'Nombre: {h["nombre"]}', f'País: {h["pais"]}', f'Ubicación: {h["lugar"]}']
    if h.get('tipo') and h['tipo'] != '-': l.append(f'Titularidad: {h["tipo"]}')
    if h.get('ies'): l.append(f'Tipo de institución: {h["ies"]}')
    if h.get('anio'): l.append(f'Año de creación: {h["anio"]}')
    if h.get('en_linea'): l.append('Ofrece estudios en línea')
    if h.get('oferta'): l.append(f'Oferta en el catálogo de AURZANE: {h["oferta"]}')
    if h.get('areas'): l.append('Áreas con más oferta: ' + ', '.join(f'{a} ({n})' for a, n in h['areas']))
    if h.get('carreras'): l.append('Algunas carreras: ' + '; '.join(h['carreras']))
    l.append(f'Otras instituciones en la misma ciudad: {h.get("misma_ciudad", 0)}' + (f' (por ejemplo: {", ".join(h["vecinas"])})' if h.get('vecinas') else ''))
    if h.get('eter'): l.append(h['eter'] + f' (cita la fuente así: «{h.get("cifras_fuente") or "según ETER, el registro europeo de educación superior"}»)')
    if h.get('datos'): l.append('Más datos de su ficha (Wikipedia, Wikidata, OpenAlex, datos oficiales): ' + h['datos'])
    if h.get('analisis'): l.append('Comparación con su ciudad, su región y su país (calculada por AURZANE con la oferta oficial, OpenAlex y Wikidata): ' + h['analisis'])
    return '\n'.join(l)


def valida(g, h, dt):
    if not isinstance(g, dict) or not isinstance(g.get('parrafos'), list) or len(g['parrafos']) < 3: return 'formato'
    t = ' '.join(g['parrafos'])
    faq = ' '.join(f.get('p', '') + ' ' + f.get('r', '') for f in g.get('faq') or [] if isinstance(f, dict))
    pal = len(t.split())
    if pal < 150 or pal > 300: return f'largo {pal}'
    if h['nombre'].split()[0].lower() not in t.lower(): return 'sin nombre'
    if '—' in t + faq: return 'raya larga'
    if not re.search(r'[áéíóúñ]', t): return 'sin tildes'
    extra = cifras(t + ' ' + faq) - cifras(dt)
    if extra: return 'cifras inventadas ' + ' '.join(sorted(extra)[:5])
    rep = [f for f in frases(t) if f in VISTAS]
    if rep: return 'frase repetida de otra guía: ' + rep[0][:60]
    return None


def frases(t):
    """28/12/2026: frases largas normalizadas (sin el nombre ni cifras) para no repetir la misma frase en guías distintas."""
    out = []
    for f in re.split(r'(?<=[.!?])\s+', t):
        f = re.sub(r'\d+', '#', f.lower()).strip()
        if len(f.split()) >= 12 and '#' not in f: out.append(f)   # las frases con cifras oficiales citadas se parecen por fuerza
    return out


pend = leer(PEND, {})
sal = leer(SAL, {})
VISTAS = set()
for _u, _g in sal.items():
    if isinstance(_g, dict):
        for _f in frases(' '.join(_g.get('parrafos') or [])): VISTAS.add(_f)
hechas = rech = 0


def sin_cupo():
    """23/12/2026: el cupo de Gemini es de todo el repositorio (unos 20 workflows). Cuando todos los modelos han dado «sin cupo» (429)
    se para: antes la pasada seguía y daba por «descartadas» las 1.400 fichas restantes en segundos, sin escribir nada."""
    return all(m in ia_respaldo._FUERA for m in ia_respaldo.MODELOS)


for url, h in pend.items():
    if hechas >= MAX or time.time() > HASTA: break
    if sin_cupo(): print('Sin cupo de IA en todos los modelos: se sigue en la próxima pasada'); break
    if url in sal: continue
    if not (h.get('oferta') or h.get('datos') or h.get('areas') or h.get('eter') or h.get('analisis')): continue   # sin datos no se puede escribir nada propio
    dt = datos_txt(h)
    vec = (': ' + ', '.join(h['vecinas'][:3])) if h.get('vecinas') else ''
    g = ia_json(ESCRIBE.format(nombre=h['nombre'], misma_ciudad=h.get('misma_ciudad', 0), vec=vec, datos=dt))
    mal = valida(g, h, dt)
    if g is None and sin_cupo(): break
    if mal and g is not None:   # sin respuesta (saturado) no se repite: ahorra cupo
        g = ia_json(ESCRIBE.format(nombre=h['nombre'], misma_ciudad=h.get('misma_ciudad', 0), vec=vec, datos=dt) + f'\n\nUn intento anterior falló por: {mal}. Corrígelo.', 0.3)
        mal = valida(g, h, dt)
    if mal: print('descartada', url, mal); rech += 1; continue
    guia = g['titulo'] + '\n' + '\n'.join(g['parrafos']) + '\n' + '\n'.join(f'{f.get("p")} {f.get("r")}' for f in g.get('faq') or [])
    r = ia_json(REVISA.format(datos=dt, guia=guia), 0.1)
    if r is None and sin_cupo(): print('Sin cupo para revisar: se reintenta en la próxima pasada'); break   # no se descarta un texto sin revisar
    r = r or {}
    try: nota = float(r.get('nota') or 0)
    except Exception: nota = 0
    if nota < 8: print('nota baja', nota, url, '; '.join(r.get('problemas') or [])[:160]); rech += 1; continue
    sal[url] = {'titulo': g.get('titulo') or f'Guía para elegir {h["nombre"]}', 'parrafos': g['parrafos'][:3],
                'faq': [f for f in (g.get('faq') or []) if isinstance(f, dict) and f.get('p') and f.get('r')][:3], 'nota': nota, 'fecha': HOY}
    for _f in frases(' '.join(g['parrafos'][:3])): VISTAS.add(_f)
    hechas += 1
    if hechas % 10 == 0: json.dump(sal, open(SAL, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('ok', nota, url)
sal['_fuente'] = 'Textos orientativos de AURZANE escritos con IA a partir de los datos de cada ficha y revisados automáticamente (nota mínima 8/10)'
json.dump(sal, open(SAL, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(f'textos nuevos: {hechas} · descartados: {rech} · total: {len([k for k in sal if not k.startswith("_")])}')
