"""Web de gramática inglesa de AURZANE LEARN (learn.aurzane.com/ingles/).

Lee ingles/datos.json (sale de extraer.py, a partir de la guía de gramática de Adrian) y genera en ingles/web/:
  index.html                      portada: ruta de 7 días, mapa por niveles, hojas, vocabulario y exámenes oficiales
  gramatica/<tema>/index.html     un tema por página: teoría y cuadernos con ejercicios que se corrigen solos
  resumenes/<hoja>/index.html     las 12 hojas de resumen
  vocabulario/<lista>/index.html  verbos irregulares, regulares y palabras más usadas
  sitemap.xml
Fotos reales del banco (banco/banco.json, Unsplash), sin repetir ninguna en todo el sitio de inglés.
"""
import json, os, re, html, hashlib, datetime, unicodedata
import markdown

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
SAL = os.path.join(AQUI, 'web')
BASE = 'https://learn.aurzane.com/ingles/'
ANIO = '2026'
E = lambda s: html.escape(str(s or ''), quote=True)
D = json.load(open(os.path.join(AQUI, 'datos.json'), encoding='utf-8'))

# ---------------------------------------------------------------- niveles y ruta
NIVEL = {}
for ns, nv in [((1, 2, 5, 6, 7, 8, 9, 10, 38), 'A1'), ((3, 4, 17, 41, 42, 43), 'A2'),
               ((12, 14, 15, 16, 18, 19, 20, 21, 39, 40, 44, 45, 46), 'B1'), ((11, 13, 22, 32, 35, 47, 48, 49, 52), 'B2'),
               ((23, 24, 25, 26, 27, 28, 29, 30, 31, 33, 34, 50, 51), 'C1'), ((36, 37), 'C2')]:
    for n in ns: NIVEL[n] = nv
RANGO = {3: 'A1 a B2', 6: 'A1 a A2', 11: 'A2 a C1', 13: 'A2 a C1', 22: 'Todos los niveles', 37: 'C1 a C2'}
NIV_INFO = {'A1': ('Lo básico', 'Presentarte, preguntar y responder lo más básico.', 'azul'),
            'A2': ('Lo cotidiano', 'Hablar de tu rutina, tu pasado y tus planes.', 'verde'),
            'B1': ('Independencia', 'Desenvolverte en casi todo y escribir textos conectados.', 'ambar'),
            'B2': ('Uso fluido', 'Interactuar con soltura y defender tus ideas por escrito.', 'naranja'),
            'C1': ('Dominio', 'Usar el idioma en contextos académicos y profesionales.', 'violeta'),
            'C2': ('Matiz y precisión', 'Dominio casi nativo: estilo, registro y precisión.', 'arena')}
RUTA = [('Día 1', 'Los cimientos y los tiempos presentes', [1, 2, 3]),
        ('Día 2', 'Pasados, futuros, números y fechas', [4, 38]),
        ('Día 3', 'Las palabras', [5, 6, 7, 8, 9, 10]),
        ('Día 4', 'Modales, pasiva y condicionales', [11, 12, 13, 47, 48]),
        ('Día 5', 'Indirecto, relativos y gerundio', [14, 15, 16, 25, 26, 27, 39, 40]),
        ('Día 6', 'Phrasal verbs, conectores y vocabulario', [17, 18, 19, 41, 42, 43, 44, 45, 46]),
        ('Día 7', 'Nivel C1', [23, 24, 28, 29, 30, 31, 32, 33, 34, 35, 49, 50, 51, 52])]
OTROS = [20, 21, 22, 36, 37]
BLOQUES = [('cimientos', 'Los cimientos', 'The foundations', range(1, 5)), ('palabras', 'Las palabras', 'Words', range(5, 11)),
           ('estructuras', 'Estructuras clave', 'Key structures', range(11, 23)), ('avanzado', 'Nivel avanzado', 'Advanced level', range(23, 38)),
           ('complementos', 'Complementos por nivel', 'Extra topics by level', range(38, 53))]
BLOQUE = {n: b for b in BLOQUES for n in b[3]}


def slug(t):
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')[:70]


for c in D['capitulos']:
    c['slug'] = slug(c['titulo'])
    c['nivel'] = NIVEL.get(c['n'], 'B1')
CAP = {c['n']: c for c in D['capitulos']}
for h in D['hojas']: h['slug'] = slug(re.sub(r'\s*\((secci|Secci).*\)$', '', h['titulo']))
AP_SLUG = {'A': 'verbos-irregulares', 'B': 'verbos-regulares', 'C': 'palabras-mas-usadas'}

# ---------------------------------------------------------------- fotos (sin repetir en todo el sitio)
BANCO = json.load(open(os.path.join(RAIZ, 'banco', 'banco.json'), encoding='utf-8'))
PERSONAS = re.compile(r'\b(man|woman|girl|boy|person|people|child|kid|men|women|lady|guy|toddler|baby|couple|teen)\b', re.I)
POOL = []
for k in ['idiomas', 'libros', 'lectura', 'apuntes', 'escritura', 'estudiar', 'aula', 'memoria', 'online', 'concentracion']:
    for x in BANCO['learn'][k]:
        if not PERSONAS.search(x.get('t', '')) and x['r'] not in {p['r'] for p in POOL}: POOL.append(x)
USADAS = {}


def foto(clave, ancho=1600):
    """Foto fija para cada clave (no cambia entre generaciones) y distinta de todas las demás."""
    if clave not in USADAS:
        libres = [p for p in POOL if p['r'] not in {u['r'] for u in USADAS.values()}]
        i = int(hashlib.md5(clave.encode()).hexdigest(), 16) % len(libres)
        USADAS[clave] = libres[i]
    p = USADAS[clave]
    return {'url': f"{p['r']}?auto=format&fit=crop&w={ancho}&q=72", 'autor': p.get('a', ''), 'alt': p.get('t', '')}


# ---------------------------------------------------------------- Markdown de la guía a HTML
def unir_tablas(t):
    """El PDF parte las tablas en cada salto de página: se vuelven a unir y se quitan filas basura."""
    lin = t.split('\n'); out = []; i = 0
    while i < len(lin):
        l = lin[i]
        if l.startswith('|') and re.match(r'^\|(\s*:?-+:?\s*\|)+\s*$', lin[i + 1] if i + 1 < len(lin) else ''):
            ncol = l.count('|'); bloque = [l, lin[i + 1]]; i += 2
            while True:
                while i < len(lin) and lin[i].startswith('|'): bloque.append(lin[i]); i += 1
                j = i
                while j < len(lin) and not lin[j].strip(): j += 1
                if j + 1 < len(lin) and lin[j].startswith('|') and lin[j].count('|') == ncol and re.match(r'^\|(\s*:?-+:?\s*\|)+\s*$', lin[j + 1]):
                    bloque.append(lin[j]); i = j + 2; continue
                break
            filas = [bloque[0], bloque[1]] + [f for f in bloque[2:] if not all(len(re.sub(r'[_*\s]|<br>', '', c)) <= 2 for c in f.strip('|').split('|'))]
            out += filas + ['']
            continue
        out.append(l); i += 1
    return '\n'.join(out)


LETRA = re.compile(r'[A-Za-zÁÉÍÓÚáéíóúñÑ0-9]')
SUFIJO = {'s', 'es', 'ed', 'd', 'ing', 'ies'}


def negritas(l):
    """Recorre los pares de ** de una línea y pone espacio donde el PDF lo quitó (pasó**antes**de)."""
    p = l.split('**')
    if len(p) < 3 or len(p) % 2 == 0: return l
    out = p[0]
    for i in range(1, len(p), 2):
        dentro = p[i].strip(); despues = p[i + 1]
        if not dentro: out += despues; continue
        if out and LETRA.match(out[-1]) and dentro not in SUFIJO: out += ' '
        elif dentro in SUFIJO: out = out.rstrip()
        out += '**' + dentro + '**'
        if despues and LETRA.match(despues[0]): despues = ' ' + despues
        out += despues
    return out


def sublistas(t):
    """'1. Regla. - ✗ ejemplo - ✓ ejemplo' (sublista aplastada por el PDF) -> sublista de verdad."""
    o = []
    for l in t.split('\n'):
        m = re.match(r'^(\s*)(\d+\.|[-*])\s', l)
        if m and re.search(r'\s-\s+(?=[✗✓×"¿A-ZÁÉÍÓÚ_*(])', l[m.end():]):
            ind = m.group(1) + '    '
            trozos = re.split(r'\s-\s+(?=[✗✓×"¿A-ZÁÉÍÓÚ_*(])', l)
            o.append(trozos[0]); o += [ind + '- ' + x for x in trozos[1:]]
        else:
            o.append(l)
    return '\n'.join(o)


def arreglar(t):
    """Espacios que el paso de PDF a Markdown rompe."""
    t = re.sub(r'(\*\*|_)[ \t]+([.,;:?!)])', r'\1\2', t)
    t = re.sub(r'\*\*[ \t]+\*\*', ' ', t)
    t = '\n'.join(negritas(l) for l in t.split('\n'))
    t = re.sub(r'([A-Za-zÁÉÍÓÚáéíóúñÑ?])_([A-Za-z¿][^_\n]*?)_', r'\1 _\2_', t)
    t = re.sub(r'(\w) \*\*(s|es|ed|d|ing|ies)\*\*', r'\1**\2**', t)        # work **s** -> work**s**
    t = re.sub(r'[ \t]+_([.,;:?!])_', r'\1', t)
    t = re.sub(r'\([ \t]+', '(', t)
    t = re.sub(r'[ \t]+([.,;:?!)])(?=\s|$)', r'\1', t)
    return t


def frase_caso(txt):
    """'3.3 PRESENTE SIMPLE (Present Simple)' -> '3.3 Presente simple (Present Simple)'."""
    if re.search(r'\b[A-ZÁÉÍÓÚÑ]{4,}\b', txt):
        txt = re.sub(r'\b[A-ZÁÉÍÓÚÑ]{4,}\b', lambda m: m.group(0).lower(), txt)
        txt = re.sub(r'^((?:\d+(?:\.\d+)*\s+)?)(\w)', lambda m: m.group(1) + m.group(2).upper(), txt)
    return txt


def md_html(t, nivel_sub=2):
    t = unir_tablas(t)
    t = sublistas(arreglar(t))
    t = re.sub(r'^(\s*)[-*]\s*$', '', t, flags=re.M)
    def cab(m):
        txt = frase_caso(re.sub(r'\*\*|<u>|</u>|(?<![\w])_|_(?![\w])', '', m.group(2)).strip())
        if re.match(r'^\d+\.\d+\b', txt): nivel = nivel_sub
        elif len(m.group(1)) >= 6: return f'\n**{txt}**\n'
        else: nivel = nivel_sub + 1
        return '#' * nivel + ' ' + txt
    t = re.sub(r'^(#{1,6})\s+(.+?)\s*$', cab, t, flags=re.M)
    h = markdown.markdown(t, extensions=['tables', 'sane_lists'])
    h = h.replace('<table>', '<div class="tabla"><table>').replace('</table>', '</table></div>')
    h = re.sub(r'<h2>(.*?)</h2>', lambda m: f'<h2 id="s-{slug(re.sub("<.*?>", "", m.group(1)))}">{m.group(1)}</h2>', h)
    h = h.replace('—', ', ').replace('–', ', ')
    h = h.replace('<em>', '<em class="notranslate" translate="no">')
    return h


def limpio(s):
    """Texto de una respuesta sin marcas de Markdown (para comparar)."""
    return re.sub(r'\s+', ' ', re.sub(r'\*\*|__|(?<!\w)_|_(?!\w)', '', s)).strip()


def inline(s):
    h = markdown.markdown(arreglar(s)).strip()
    return re.sub(r'^<p>(.*)</p>$', r'\1', h, flags=re.S)


TRANSFORMA = re.compile(r'corrig|pasa a|reescrib|transform|cambia|convierte|enfatiza|une |unir|combina|reformula|haz m[aá]s|suaviza|formal', re.I)


def ejercicio_html(cid, e):
    eid = f'{cid}-{e["letra"]}'
    h = [f'<div class="ej" data-ej="{eid}"><h4><span class="letra">{E(e["letra"])}</span>{inline(e["enunciado"])}</h4>']
    if e.get('nota') and e['items']: h.append(f'<p class="nota">{inline(e["nota"])}</p>')
    if not e['items']:
        h.append(f'<p class="nota">{inline(e.get("nota") or "")}</p><textarea class="libre" rows="5" aria-label="Tu respuesta" placeholder="Escribe aquí tu respuesta"></textarea>')
        if e.get('respuesta_texto'):
            h.append(f'<details class="modelo"><summary>Ver la respuesta</summary><p>{inline(e["respuesta_texto"])}</p></details>')
        else:
            h.append('<p class="pista">Ejercicio libre: no tiene una única respuesta. Repasa tus frases con la teoría de esta página.</p>')
        h.append('</div>'); return '\n'.join(h)
    h.append('<ol class="items">')
    for k, (it, so) in enumerate(zip(e['items'], e['respuestas'] or [''] * len(e['items'])), 1):
        so = arreglar(so); so_l = limpio(so)
        huecos = it.count('___')
        if huecos >= 1:
            partes_sol = [x.strip() for x in re.split(r'\s+/\s+', so_l.rstrip('.'))]
            if huecos > 1 and len(partes_sol) == huecos:
                sol = [[p] for p in partes_sol]
            elif huecos == 1:
                sol = [partes_sol]
            else:
                sol = None
            if sol:
                trozos = it.split('___'); frase = ''
                for i, tz in enumerate(trozos):
                    frase += inline(tz) if tz.strip() else E(tz)
                    if i < len(trozos) - 1:
                        frase += f'<input class="hueco" type="text" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="Hueco {i + 1}" data-sol="{E(json.dumps(sol[i], ensure_ascii=False))}">'
                h.append(f'<li data-n="{k}"><span class="frase">{frase}</span><span class="res" aria-live="polite"></span><span class="sol notranslate" translate="no" hidden>{inline(so)}</span></li>')
                continue
        # ítem de frase completa
        alt = [x.strip() for x in re.split(r'\s+/\s+', so_l)] if ' / ' in so_l else [so_l]
        corta = '**' in so and len(so_l.split()) < len(limpio(it).split())
        claves = [limpio(arreglar(so)).rstrip(' .')] if corta else []
        previo = limpio(re.sub(r'\s*\([^)]*\)\s*$', '', it)).strip() if TRANSFORMA.search(e['enunciado']) and '/' not in it else ''
        h.append(f'<li data-n="{k}"><span class="frase">{inline(it)}</span>'
                 f'<input class="frase-in" type="text" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="Tu respuesta {k}" value="{E(previo)}"'
                 f' data-sol="{E(json.dumps(alt, ensure_ascii=False))}" data-claves="{E(json.dumps(claves, ensure_ascii=False))}">'
                 f'<span class="res" aria-live="polite"></span><span class="sol notranslate" translate="no" hidden>{inline(so)}</span></li>')
    h.append('</ol><div class="ej-acc"><button type="button" class="b-comprobar">Comprobar</button><button type="button" class="b-ver">Ver soluciones</button>'
             '<button type="button" class="b-borrar">Empezar de nuevo</button><span class="marcador" aria-live="polite"></span></div></div>')
    return '\n'.join(h)


def cuaderno_html(cap, q):
    cid = f'c{q["n"]}'
    tot = sum(len(e['items']) for e in q['ejercicios'])
    cuerpo = '\n'.join(ejercicio_html(cid, e) for e in q['ejercicios'])
    return (f'<details class="cuaderno" id="cuaderno-{q["n"]}" data-cuaderno="{cid}"><summary><span class="cq-n">Cuaderno {q["n"]}</span>'
            f'<span class="cq-t">{E(re.sub(r"\s*\((secci|Secci).*\)$", "", q["titulo"]))}</span><span class="cq-m">{tot} ejercicios</span>'
            f'<span class="cq-p" data-prog="{cid}"></span></summary><div class="cq-cuerpo">'
            '<p class="cq-ayuda">Escribe tus respuestas y pulsa <b>Comprobar</b>. Las mayúsculas y los puntos no cuentan, y <i>don\'t</i> vale igual que <i>do not</i>. '
            'Si una respuesta tuya es correcta pero distinta, márcala como buena. Tu progreso se guarda en este navegador.</p>'
            f'{cuerpo}</div></details>')


# ---------------------------------------------------------------- plantilla común
CSS = r'''
:root{--ig-bg:#FBFAF7;--ig-sup:#FFFFFF;--ig-tx:#17211D;--ig-tx2:#4A5751;--ig-lin:#E3E0D6;--ig-ac:#1F5C47;--ig-ac2:#0F241D;--ig-crema:#F7F4EC;
--azul:#A9C6F5;--azul2:#2457B0;--verde:#B5DCC6;--verde2:#1F6B4F;--ambar:#F2D06B;--ambar2:#7A5B00;--naranja:#F5A05A;--naranja2:#A84B0C;--violeta:#C9B2F7;--violeta2:#6A41C4;--arena:#E8DFC9;--arena2:#6B5E40;--ok:#1F7A4D;--mal:#B3261E}
[data-tema="oscuro"]{--ig-bg:#10161A;--ig-sup:#172026;--ig-tx:#E7ECE9;--ig-tx2:#AAB6B0;--ig-lin:#2A353B;--ig-ac:#7FC8A6;--ig-ac2:#0B1714;--ig-crema:#1C262B;
--azul2:#9CC0FF;--verde2:#8FD3B2;--ambar2:#F2C14E;--naranja2:#FFB37A;--violeta2:#C7AEFF;--arena2:#DCCDA8;--ok:#6FD39C;--mal:#FF8A80}
body{margin:0;background:var(--ig-bg);color:var(--ig-tx)}
.ig{font-family:'Instrument Sans',Manrope,system-ui,sans-serif;font-size:.95rem;line-height:1.6;color:var(--ig-tx)}
.ig h1,.ig h2,.ig h3,.ig .cifra{font-family:'Bodoni Moda','Instrument Serif',Georgia,serif;font-weight:500;letter-spacing:-.01em}
.ig a{color:var(--ig-ac);text-decoration:none;font-weight:600}.ig a:hover{text-decoration:underline}
.ig-hero{position:relative;min-height:380px;display:flex;align-items:flex-end;background:#0F241D center/cover no-repeat;color:#F7F4EC}
.ig-hero::before{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(15,36,29,.95) 0%,rgba(15,36,29,.78) 45%,rgba(15,36,29,.45) 100%)}
.ig-hero .in{position:relative;width:100%;max-width:1240px;margin:0 auto;padding:56px 28px 44px;box-sizing:border-box}
.ig-hero h1{font-size:clamp(2rem,4.4vw,3.2rem);line-height:1.08;margin:.2em 0 .3em;max-width:900px;color:#fff}
.ig-hero p{max-width:720px;font-size:1.05rem;color:#E6EFE9;margin:0}.translated-ltr .solo-es{display:none}.translated-ltr .ig-hero .ig-en{font-size:clamp(1.8rem,4vw,2.8rem);font-style:normal;color:#fff;line-height:1.12;margin:.2em 0 .4em}.ig-hero .ig-en{font-family:'Bodoni Moda',Georgia,serif;font-size:1.35rem;font-style:italic;color:#F2D06B;margin:-4px 0 14px}
.ig-hero .migas{font-size:.85rem;color:#CFE3D8}.ig-hero .migas a{color:#F2D06B}
.ig-hero .credito{position:absolute;right:12px;bottom:8px;font-size:.7rem;color:#DDE7E1;opacity:.85}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:18px}
.chip{display:inline-flex;align-items:center;gap:6px;padding:5px 12px;border-radius:999px;font-size:.8rem;font-weight:700;background:rgba(255,255,255,.14);color:#fff;border:1px solid rgba(255,255,255,.25)}
.niv{display:inline-block;padding:2px 10px;border-radius:999px;font-size:.75rem;font-weight:800}
.niv.azul{background:var(--azul);color:#14315F}.niv.verde{background:var(--verde);color:#0F3B2B}.niv.ambar{background:var(--ambar);color:#4A3700}
.niv.naranja{background:var(--naranja);color:#4F2203}.niv.violeta{background:var(--violeta);color:#2F1863}.niv.arena{background:var(--arena);color:#3E3524}
.ig-wrap{max-width:1240px;margin:0 auto;padding:0 28px;box-sizing:border-box}
.ig-franja{background:var(--ig-crema);border-bottom:1px solid var(--ig-lin)}
.ig-franja .ig-wrap{display:flex;flex-wrap:wrap;gap:14px 28px;align-items:center;padding-top:14px;padding-bottom:14px;font-size:.88rem;color:var(--ig-tx2)}
.ig-franja b{color:var(--ig-tx)}.ig-idioma{margin-left:auto;font:inherit;font-weight:700;font-size:.85rem;min-height:36px;padding:0 14px;border-radius:999px;border:1.5px solid var(--ig-ac);background:var(--ig-sup);color:var(--ig-ac);cursor:pointer}.ini{display:inline-grid;place-items:center;width:34px;height:34px;border-radius:50%;background:var(--ig-ac);color:#fff;font-weight:800;font-size:.8rem;margin-right:8px}
[data-tema="oscuro"] .ini{color:#0B1714}
.ig-dos{display:grid;grid-template-columns:260px minmax(0,1fr);gap:40px;padding-top:34px;padding-bottom:60px}
.ig-lado{position:sticky;top:84px;align-self:start;max-height:calc(100vh - 100px);overflow:auto;font-size:.86rem}
.ig-lado b{display:block;font-size:.78rem;color:var(--ig-tx2);margin:0 0 8px}
.ig-lado ol{list-style:none;margin:0 0 18px;padding:0;border-left:2px solid var(--ig-lin)}
.ig-lado li a{display:block;padding:5px 0 5px 12px;color:var(--ig-tx2);font-weight:600;margin-left:-2px;border-left:2px solid transparent}
.ig-lado li a:hover{color:var(--ig-ac);border-left-color:var(--ig-ac);text-decoration:none}
.ig-lado .prog{background:var(--ig-sup);border:1px solid var(--ig-lin);border-radius:12px;padding:12px 14px;margin-bottom:18px}
.barra{height:8px;border-radius:99px;background:var(--ig-lin);overflow:hidden;margin-top:8px}.barra i{display:block;height:100%;background:var(--ig-ac);width:0;transition:width .4s}
.teoria{max-width:none}
.teoria h2{font-size:1.75rem;line-height:1.2;margin:1.8em 0 .5em;padding:12px 18px;background:color-mix(in srgb,var(--ig-ac) 10%,var(--ig-sup));border-left:5px solid var(--ig-ac);border-radius:0 12px 12px 0}
.teoria h2:first-child{margin-top:0}
.teoria h3{font-size:1.3rem;margin:1.4em 0 .4em;color:var(--ig-ac)}
.teoria p,.teoria li{max-width:78ch}
.teoria ul,.teoria ol{padding-left:1.3em}.teoria li{margin:.25em 0}.teoria li::marker{color:var(--ig-ac);font-weight:700}
.teoria strong{color:var(--ig-tx)}.teoria em{color:var(--ig-tx)}
.tabla{overflow-x:auto;margin:1em 0 1.4em;border:1px solid var(--ig-lin);border-radius:12px;background:var(--ig-sup)}
.tabla table{border-collapse:collapse;width:100%;font-size:.9rem}
.tabla th{background:color-mix(in srgb,var(--ig-ac) 14%,var(--ig-sup));text-align:left;padding:9px 12px;font-weight:800;white-space:nowrap}
.tabla td{padding:8px 12px;border-top:1px solid var(--ig-lin);vertical-align:top}
.tabla tr:nth-child(even) td{background:color-mix(in srgb,var(--ig-ac) 4%,var(--ig-sup))}
.cuaderno{margin:26px 0;border-radius:16px;border:1px solid color-mix(in srgb,var(--ambar2) 35%,var(--ig-lin));background:color-mix(in srgb,var(--ambar) 12%,var(--ig-sup));overflow:hidden}
.cuaderno>summary{list-style:none;cursor:pointer;display:grid;grid-template-columns:auto 1fr auto auto;gap:6px 14px;align-items:center;padding:16px 20px;border-left:5px solid var(--ambar2)}
.cuaderno>summary::-webkit-details-marker{display:none}
.cuaderno>summary::after{content:"+";font-size:1.4rem;font-weight:700;color:var(--ambar2);grid-column:4}
.cuaderno[open]>summary::after{content:"−"}
.cq-n{font-weight:800;font-size:.8rem;color:var(--ambar2);background:color-mix(in srgb,var(--ambar) 45%,transparent);padding:3px 10px;border-radius:99px}
.cq-t{font-family:'Bodoni Moda',Georgia,serif;font-size:1.25rem}
.cq-m,.cq-p{font-size:.8rem;color:var(--ig-tx2);font-weight:700}
.cq-cuerpo{padding:4px 20px 22px;background:var(--ig-sup)}
.cq-ayuda{font-size:.85rem;color:var(--ig-tx2);background:var(--ig-crema);border-radius:10px;padding:10px 14px}
.ej{border-top:1px dashed var(--ig-lin);padding:18px 0 8px}.ej:first-of-type{border-top:0}
.ej h4{font-size:1rem;margin:0 0 8px;display:flex;gap:10px;align-items:baseline}
.letra{display:inline-grid;place-items:center;min-width:28px;height:28px;border-radius:8px;background:var(--ig-ac);color:#fff;font-size:.85rem}
[data-tema="oscuro"] .letra{color:#0B1714}
.ej .nota{color:var(--ig-tx2);font-size:.9rem;margin:0 0 8px}
.items{margin:0;padding-left:1.6em}.items li{margin:0 0 12px;line-height:2.1}
.items li::marker{color:var(--ig-tx2);font-weight:700}
.items .frase{margin-right:8px}
.hueco,.frase-in,.libre{font:inherit;font-size:16px;color:var(--ig-tx);background:var(--ig-bg);border:1.5px solid var(--ig-lin);border-radius:8px;padding:4px 9px;box-sizing:border-box}
.hueco{width:9.5em;margin:0 4px}.frase-in{display:block;width:100%;max-width:720px;margin-top:4px}.libre{width:100%;max-width:760px;display:block;line-height:1.5}
.hueco:focus,.frase-in:focus,.libre:focus{outline:3px solid color-mix(in srgb,var(--ig-ac) 40%,transparent);border-color:var(--ig-ac)}
.bien{border-color:var(--ok)!important;background:color-mix(in srgb,var(--ok) 10%,var(--ig-bg))!important}
.malo{border-color:var(--mal)!important;background:color-mix(in srgb,var(--mal) 8%,var(--ig-bg))!important}
.res{display:block;font-size:.86rem;line-height:1.5}.res .si{color:var(--ok);font-weight:800}.res .no{color:var(--mal);font-weight:800}
.res button{font:inherit;font-size:.8rem;margin-left:8px;padding:2px 10px;min-height:28px;border-radius:99px;border:1px solid var(--ig-lin);background:var(--ig-sup);color:var(--ig-tx);cursor:pointer}
.ej-acc{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:6px}
.ej-acc button,.ig-btn{font:inherit;font-weight:700;font-size:.9rem;min-height:40px;padding:0 18px;border-radius:10px;border:1.5px solid var(--ig-ac);background:transparent;color:var(--ig-ac);cursor:pointer}
.ej-acc .b-comprobar,.ig-btn.lleno{background:var(--ig-ac);color:#fff}
[data-tema="oscuro"] .ej-acc .b-comprobar,[data-tema="oscuro"] .ig-btn.lleno{color:#0B1714}
.ej-acc button:focus-visible,.ig-btn:focus-visible{outline:3px solid color-mix(in srgb,var(--ig-ac) 45%,transparent);outline-offset:2px}
.marcador{font-weight:800;color:var(--ig-ac)}
.modelo{margin-top:10px}.modelo summary{cursor:pointer;font-weight:700;color:var(--ig-ac)}.pista{font-size:.85rem;color:var(--ig-tx2)}
.ig-sig{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:40px}
.ig-sig a{display:block;padding:18px 20px;border-radius:14px;background:var(--ig-sup);border:1px solid var(--ig-lin)}
.ig-sig a small{display:block;color:var(--ig-tx2);font-weight:700;font-size:.78rem}.ig-sig a span{font-family:'Bodoni Moda',Georgia,serif;font-size:1.2rem}
.ig-sig a:last-child{text-align:right}.ig-sig a:hover{text-decoration:none;border-color:var(--ig-ac)}
.ig-banda{position:relative;border-radius:18px;overflow:hidden;margin:44px 0 10px;background:#0F241D center/cover;color:#fff}
.ig-banda::before{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(15,36,29,.94),rgba(15,36,29,.55))}
.ig-banda .in{position:relative;padding:30px 32px;display:flex;flex-wrap:wrap;gap:16px 30px;align-items:center;justify-content:space-between}
.ig-banda h3{font-family:'Bodoni Moda',Georgia,serif;font-size:1.6rem;margin:0 0 6px;color:#fff}.ig-banda p{margin:0;color:#DCE8E1;max-width:640px}
.ig-banda .ig-btn{border-color:#F2D06B;color:#0F241D;background:#F2D06B}.ig-banda .credito{position:absolute;right:10px;bottom:6px;font-size:.68rem;opacity:.8}
/* portada */
.filtro{display:flex;flex-wrap:wrap;gap:12px 16px;align-items:end;padding:16px 18px;border-radius:16px;background:var(--ig-crema);border:1px solid var(--ig-lin);margin-bottom:20px;position:sticky;top:64px;z-index:5}
.f-niv{display:flex;flex-wrap:wrap;gap:6px}.f-niv button{font:inherit;font-weight:800;font-size:.88rem;min-height:40px;min-width:46px;padding:0 12px;border-radius:10px;border:1.5px solid var(--ig-lin);background:var(--ig-sup);color:var(--ig-tx);cursor:pointer}
.f-niv button[class*=c-]{border-color:var(--c2);color:var(--c2)}.f-niv button[aria-pressed=true]{background:var(--ig-ac);border-color:var(--ig-ac);color:#fff}
.f-niv button[class*=c-][aria-pressed=true]{background:var(--c2);border-color:var(--c2);color:#fff}[data-tema="oscuro"] .f-niv button[aria-pressed=true]{color:#0B1714}
.f-sel,.f-q{display:flex;flex-direction:column;gap:4px;font-size:.78rem;font-weight:700;color:var(--ig-tx2)}
.f-sel select,.f-q input{font:inherit;font-size:16px;min-height:40px;padding:0 10px;border-radius:10px;border:1.5px solid var(--ig-lin);background:var(--ig-sup);color:var(--ig-tx)}.f-q input{width:240px}.f-sel select{max-width:300px}
.f-cuenta{font-weight:800;color:var(--ig-ac);margin-left:auto;align-self:center}
.temas-g{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:14px}
.tema-c{display:flex;flex-direction:column;gap:8px;padding:16px 18px;border-radius:14px;background:color-mix(in srgb,var(--c1) 13%,var(--ig-sup));border:1px solid var(--ig-lin);border-top:5px solid var(--c2);color:var(--ig-tx)!important;min-height:120px}
.tema-c:hover{text-decoration:none!important;border-color:var(--c2);transform:translateY(-2px)}.tema-c[hidden]{display:none}
.tema-c b{font-family:'Bodoni Moda',Georgia,serif;font-weight:500;font-size:1.18rem;line-height:1.25}.tema-c .num{color:var(--c2)}
.tc-top{display:flex;justify-content:space-between;gap:8px;align-items:center}.tc-b{font-size:.75rem;font-weight:700;color:var(--ig-tx2)}
.tc-pie{margin-top:auto;font-size:.8rem;font-weight:700;color:var(--ig-tx2);display:flex;justify-content:space-between}.tc-pie .pc{color:var(--ok)}
.f-vacio{padding:26px;border-radius:14px;background:var(--ig-crema);text-align:center;font-weight:700}
@media (max-width:700px){.filtro{position:static}.f-q input{width:100%}.f-q{flex:1 1 100%}.f-cuenta{margin-left:0}}
.sec{padding:54px 0}.sec h2{font-size:clamp(1.7rem,3vw,2.3rem);margin:0 0 6px}.sec .lead{color:var(--ig-tx2);max-width:760px;margin:0 0 26px}
.sec.crema{background:var(--ig-crema)}
.cifras{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-top:28px;max-width:900px}
.cifras div{background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.22);border-radius:14px;padding:14px 16px}
.cifras .cifra{font-size:2rem;line-height:1;color:#F2D06B}.cifras small{display:block;color:#E6EFE9;font-size:.82rem;margin-top:6px}
.dias{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:18px}
.dia{position:relative;border-radius:16px;overflow:hidden;min-height:250px;background:#183D32 center/cover;color:#fff;display:flex;flex-direction:column;justify-content:flex-end}
.dia::before{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(15,36,29,.25) 0%,rgba(15,36,29,.92) 62%)}
.dia>*{position:relative}.dia .d{font-weight:800;font-size:.8rem;color:#F2D06B;padding:0 18px}
.dia h3{font-family:'Bodoni Moda',Georgia,serif;font-size:1.35rem;margin:2px 18px 8px;color:#fff}
.dia ul{list-style:none;margin:0;padding:0 18px 16px;font-size:.84rem}.dia li{margin:3px 0}
.dia li a{color:#F1F6F3;font-weight:600}.dia li a::before{content:"› ";color:#F2D06B}.dia li .ok{color:#8FE0B5;font-weight:800;margin-left:4px}
.dia .credito{position:absolute;top:8px;right:10px;font-size:.66rem;opacity:.75}
.niveles{display:grid;gap:14px}
.nivel{border-radius:16px;border:1px solid var(--ig-lin);background:var(--ig-sup);overflow:hidden}
.nivel>summary{list-style:none;cursor:pointer;display:flex;gap:14px;align-items:center;padding:16px 20px;border-left:6px solid var(--c2)}
.nivel>summary::-webkit-details-marker{display:none}.nivel>summary::after{content:"+";margin-left:auto;font-size:1.4rem;color:var(--c2);font-weight:700}
.nivel[open]>summary::after{content:"−"}
.nivel .nn{font-family:'Bodoni Moda',Georgia,serif;font-size:2rem;color:var(--c2);min-width:58px}
.nivel .nt b{display:block;font-size:1.05rem}.nivel .nt span{color:var(--ig-tx2);font-size:.88rem}
.nivel .temas{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:10px;padding:4px 20px 20px;background:color-mix(in srgb,var(--c1) 12%,var(--ig-sup))}
.tema{display:flex;gap:10px;align-items:center;padding:10px 12px;border-radius:10px;background:var(--ig-sup);border:1px solid var(--ig-lin);color:var(--ig-tx)!important}
.tema:hover{border-color:var(--c2);text-decoration:none!important}.tema .num{font-weight:800;color:var(--c2);min-width:26px}.tema .pc{margin-left:auto;font-size:.75rem;color:var(--ig-tx2)}
.c-azul{--c1:var(--azul);--c2:var(--azul2)}.c-verde{--c1:var(--verde);--c2:var(--verde2)}.c-ambar{--c1:var(--ambar);--c2:var(--ambar2)}
.c-naranja{--c1:var(--naranja);--c2:var(--naranja2)}.c-violeta{--c1:var(--violeta);--c2:var(--violeta2)}.c-arena{--c1:var(--arena);--c2:var(--arena2)}
.tarjetas{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:16px}
.tarjeta{position:relative;display:block;border-radius:14px;overflow:hidden;min-height:190px;background:#223 center/cover;color:#fff!important}
.tarjeta::before{content:"";position:absolute;inset:0;background:linear-gradient(180deg,transparent 20%,rgba(10,22,18,.9))}
.tarjeta div{position:absolute;left:16px;right:16px;bottom:14px}.tarjeta small{display:block;font-weight:800;font-size:.72rem;color:#F2D06B}
.tarjeta b{font-family:'Bodoni Moda',Georgia,serif;font-weight:500;font-size:1.2rem;line-height:1.2}.tarjeta:hover{text-decoration:none!important;transform:translateY(-2px)}
.tarjeta .credito{position:absolute;top:6px;right:8px;font-size:.62rem;opacity:.75}
.oficial{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:14px}
.oficial a{display:block;padding:18px;border-radius:14px;background:var(--ig-sup);border:1px solid var(--ig-lin);border-top:4px solid var(--c2);color:var(--ig-tx)!important}
.oficial a b{display:block;font-size:1rem;margin-bottom:4px}.oficial a span{color:var(--ig-tx2);font-size:.88rem;font-weight:500}.oficial a:hover{text-decoration:none!important;border-color:var(--c2)}
.como{display:grid;grid-template-columns:repeat(5,1fr);gap:14px;counter-reset:p}
.como div{background:var(--ig-sup);border:1px solid var(--ig-lin);border-radius:14px;padding:16px}
.como div::before{counter-increment:p;content:counter(p);display:inline-grid;place-items:center;width:30px;height:30px;border-radius:50%;background:var(--ig-ac);color:#fff;font-weight:800;margin-bottom:8px}
[data-tema="oscuro"] .como div::before{color:#0B1714}
.como b{display:block}.como span{font-size:.86rem;color:var(--ig-tx2)}
.ig-pie{border-top:1px solid var(--ig-lin);padding:26px 0;font-size:.82rem;color:var(--ig-tx2)}
@media (max-width:980px){.ig-dos{grid-template-columns:minmax(0,1fr)}.ig-lado{position:static;max-height:300px;min-width:0;background:var(--ig-sup);border:1px solid var(--ig-lin);border-radius:14px;padding:14px}.ig-lado a{overflow-wrap:anywhere}.como{grid-template-columns:1fr 1fr}.cifras{grid-template-columns:1fr 1fr}}
@media (max-width:600px){.ig-wrap,.ig-hero .in{padding-left:18px;padding-right:18px}.ig-sig{grid-template-columns:1fr}.ig-sig a:last-child{text-align:left}
.cuaderno>summary{grid-template-columns:1fr auto}.cq-n{justify-self:start}.cq-m,.cq-p{grid-column:1}.cuaderno>summary::after{grid-column:2;grid-row:1}.como{grid-template-columns:1fr}.hueco{width:7.5em}}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
@media print{.ig-lado,.ig-hero::before,.ej-acc,.ig-banda{display:none}.cuaderno{break-inside:auto}}
'''

JS = r'''
(function(){
var K='aurzane-ingles-v1',S={};try{S=JSON.parse(localStorage.getItem(K)||'{}')}catch(e){}
function guardar(){try{localStorage.setItem(K,JSON.stringify(S))}catch(e){}}
var C={"can't":"can not","cannot":"can not","won't":"will not","shan't":"shall not","n't":" not","'m":" am","'re":" are","'ve":" have","'ll":" will","'d":" would"};
function norm(s){s=(s||'').toLowerCase().replace(/[’‘`´]/g,"'").replace(/\*\*|__/g,'');
 s=s.replace(/can't|cannot|won't|shan't/g,function(m){return C[m]}).replace(/n't|'m|'re|'ve|'ll|'d/g,function(m){return C[m]});
 s=s.replace(/\b(he|she|it|that|there|what|who|where|here)'s\b/g,'$1 is');
 return s.replace(/[.,!?;:"«»¿¡…]/g,' ').replace(/\s+/g,' ').trim();}
function variantes(sol){var o=[];sol.forEach(function(x){x=x.replace(/\.\.\.$/,'');o.push(x.replace(/\(([^)]*)\)/g,'$1'));o.push(x.replace(/\s*\([^)]*\)\s*/g,' '));});return o.map(norm).filter(Boolean);}
function comprobar(inp){var v=norm(inp.value);if(!v)return null;var sol=[];try{sol=JSON.parse(inp.dataset.sol||'[]')}catch(e){}
 var vs=variantes(sol);if(vs.indexOf(v)>=0)return true;
 for(var i=0;i<sol.length;i++){if(/\.\.\.$/.test(sol[i])&&v.indexOf(norm(sol[i]))===0)return true;}
 var cl=[];try{cl=JSON.parse(inp.dataset.claves||'[]')}catch(e){}
 if(cl.length&&cl.every(function(c){return (' '+v+' ').indexOf(' '+norm(c)+' ')>=0}))return true;
 return false;}
function idItem(li){var ej=li.closest('.ej');return ej.dataset.ej+'-'+li.dataset.n;}
function pintar(li,estado,manual){var r=li.querySelector('.res'),sol=li.querySelector('.sol').innerHTML;r.innerHTML='';
 li.querySelectorAll('input').forEach(function(i){i.classList.remove('bien','malo');if(estado===true)i.classList.add('bien');if(estado===false)i.classList.add('malo');});
 if(estado===true){r.innerHTML='<span class="si">✓ Correcto</span>'+(manual?'':'');}
 else if(estado===false){r.innerHTML='<span class="no">✗</span> Solución: '+sol+' <button type="button" class="b-mia">Mi respuesta también vale</button>';}
 else if(estado==='ver'){r.innerHTML='Solución: '+sol;}}
function marcador(ej){var lis=ej.querySelectorAll('.items>li'),ok=0,hechos=0;lis.forEach(function(li){var e=S[idItem(li)];if(e!==undefined){hechos++;if(e===1)ok++;}});
 var m=ej.querySelector('.marcador');if(m)m.textContent=hechos?ok+' de '+lis.length+' bien':'';}
function evaluarItem(li){var ins=li.querySelectorAll('input'),todo=true,vacio=true;ins.forEach(function(i){var r=comprobar(i);if(r!==null)vacio=false;if(r!==true)todo=false;});
 if(vacio){pintar(li,null);return;}S[idItem(li)]=todo?1:0;pintar(li,todo);}
document.querySelectorAll('.ej').forEach(function(ej){
 var b=ej.querySelector('.b-comprobar');if(!b)return;
 b.addEventListener('click',function(){ej.querySelectorAll('.items>li').forEach(evaluarItem);guardar();marcador(ej);progreso();});
 ej.querySelector('.b-ver').addEventListener('click',function(){ej.querySelectorAll('.items>li').forEach(function(li){if(S[idItem(li)]===undefined)pintar(li,'ver');});});
 ej.querySelector('.b-borrar').addEventListener('click',function(){ej.querySelectorAll('.items>li').forEach(function(li){delete S[idItem(li)];li.querySelectorAll('input').forEach(function(i){i.value=i.defaultValue;i.classList.remove('bien','malo');});li.querySelector('.res').innerHTML='';});guardar();marcador(ej);progreso();});
 ej.addEventListener('click',function(e){if(e.target.classList.contains('b-mia')){var li=e.target.closest('li');S[idItem(li)]=1;pintar(li,true,true);guardar();marcador(ej);progreso();}});
 ej.addEventListener('keydown',function(e){if(e.key==='Enter'&&e.target.tagName==='INPUT'){e.preventDefault();var li=e.target.closest('li');evaluarItem(li);guardar();marcador(ej);progreso();}});
 marcador(ej);});
function progreso(){document.querySelectorAll('[data-prog]').forEach(function(el){var c=el.dataset.prog,tot=0,ok=0;
  document.querySelectorAll('[data-cuaderno="'+c+'"] .items>li').forEach(function(li){tot++;if(S[idItem(li)]===1)ok++;});
  el.textContent=ok?Math.floor(100*ok/tot)+' % bien':'';});
 var tot=0,ok=0;document.querySelectorAll('.items>li').forEach(function(li){tot++;if(S[idItem(li)]===1)ok++;});
 var b=document.querySelector('#igBarra');if(b){b.style.width=(tot?100*ok/tot:0)+'%';var t=document.querySelector('#igBarraT');if(t)t.textContent=ok+' de '+tot+' ejercicios bien';}
 document.querySelectorAll('[data-hecho]').forEach(function(el){var pre=el.dataset.hecho.split(','),n=0,b=0;Object.keys(S).forEach(function(k){if(pre.some(function(p){return k.indexOf(p+'-')===0})){n++;if(S[k]===1)b++;}});
  var tot=+el.dataset.total||0;el.textContent=b?Math.floor(100*b/(tot||n))+' %':'';});}
progreso();
function idioma(){var en=/googtrans=\/es\/en/.test(document.cookie);document.querySelectorAll('.ig-idioma').forEach(function(b){b.hidden=(b.dataset.idioma==='en')===en;});}
document.querySelectorAll('.ig-idioma').forEach(function(b){b.addEventListener('click',function(){var l=b.dataset.idioma;
 if(window.AurzaneIdiomas&&AurzaneIdiomas.elegir){AurzaneIdiomas.elegir(l);}else{var v=l==='es'?'':'/es/'+l;document.cookie='googtrans='+v+';path=/;domain=.aurzane.com;max-age='+(l==='es'?0:31536000);location.reload();}
 setTimeout(idioma,800);});});idioma();
var F=document.querySelector('#igFiltro');if(F){var q=F.querySelector('input'),sel=F.querySelector('select'),niv='';
 function filtrar(){var t=(q.value||'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,''),b=sel.value,n=0;
  document.querySelectorAll('.tema-c').forEach(function(c){var ok=(!niv||c.dataset.nivel===niv)&&(!b||c.dataset.bloque===b)&&(!t||c.dataset.q.indexOf(t)>=0);c.hidden=!ok;if(ok)n++;});
  document.querySelector('#igCuenta').textContent=n===1?'1 tema':n+' temas';document.querySelector('#igVacio').hidden=n>0;}
 F.querySelectorAll('[data-niv]').forEach(function(b){b.addEventListener('click',function(){niv=b.dataset.niv;F.querySelectorAll('[data-niv]').forEach(function(x){x.setAttribute('aria-pressed',x===b?'true':'false');});filtrar();});});
 q.addEventListener('input',filtrar);sel.addEventListener('change',filtrar);
 document.querySelector('#igLimpiar').addEventListener('click',function(){q.value='';sel.value='';niv='';F.querySelectorAll('[data-niv]').forEach(function(x){x.setAttribute('aria-pressed',x.dataset.niv===''?'true':'false');});filtrar();});
 filtrar();}
if(location.hash&&/^#cuaderno-/.test(location.hash)){var d=document.querySelector(location.hash);if(d)d.open=true;}
document.querySelectorAll('a[href^="#cuaderno-"]').forEach(function(a){a.addEventListener('click',function(){var d=document.querySelector(a.getAttribute('href'));if(d)d.open=true;});});
})();
'''


def cabeza(titulo, desc, url, img, ld, extra=''):
    v = hashlib.md5((CSS + JS).encode()).hexdigest()[:8]
    return f'''<!DOCTYPE html>
<html lang="es"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<script src="https://aurzane.com/aurzane-paleta.js"></script>
<title>{E(titulo)}</title>
<meta name="description" content="{E(desc)}"><link rel="canonical" href="{url}">
<meta property="og:title" content="{E(titulo)}"><meta property="og:description" content="{E(desc)}"><meta property="og:type" content="article">
<meta property="og:url" content="{url}"><meta property="og:image" content="{E(img)}"><meta property="og:locale" content="es_ES"><meta name="twitter:card" content="summary_large_image">
<meta name="google-adsense-account" content="ca-pub-8763758728010451">
<script>(function(){{try{{if(localStorage.getItem('aurzane-tema')==='oscuro')document.documentElement.setAttribute('data-tema','oscuro');}}catch(e){{}}}})();</script>
<link rel="stylesheet" href="/ingles/ingles.css?v={v}">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>{extra}
</head><body>
<header class="topbar" data-nosnippet><div class="wrap"><a class="brand" href="https://learn.aurzane.com/">AUR<span class="z">Z</span>ANE<small>/ LEARN</small></a>
<nav aria-label="LEARN"><a href="/ingles/">Inglés</a><a href="/cursos/">Cursos</a><a href="/learn-biblioteca.html">Biblioteca</a></nav></div></header>
'''


def pie():
    v = hashlib.md5((CSS + JS).encode()).hexdigest()[:8]
    return (f'<footer class="ig-pie"><div class="ig-wrap">© {ANIO} AURZANE. Todos los derechos reservados. '
            '<a href="/ingles/">Inglés</a> · <a href="https://learn.aurzane.com/">LEARN</a> · <a href="https://aurzane.com/privacidad.html">Privacidad</a> · '
            '<a href="https://aurzane.com/contacto.html">Contacto</a></div></footer>'
            f'<script src="/ingles/ingles.js?v={v}" defer></script></body></html>')


def hero(titulo, sub, f, migas, chips=''):
    return (f'<section class="ig-hero" style="background-image:url(\'{E(f["url"])}\')"><div class="in"><div class="migas">{migas}</div>'
            f'<h1>{E(titulo)}</h1><p>{sub}</p>{chips}</div><span class="credito">Foto: {E(f["autor"])} / Unsplash</span></section>')


FRANJA = (f'<div class="ig-franja"><div class="ig-wrap"><span><span class="ini">AZ</span><b>Revisado por el equipo de AURZANE</b></span>'
          f'<span>Edición {ANIO}</span><span>Gratis y sin registro: tu progreso se guarda en este navegador</span>'
          '<button type="button" class="ig-idioma" data-idioma="en" lang="en">Read in English</button><button type="button" class="ig-idioma" data-idioma="es" hidden>Ver en español</button></div></div>')
MIGA0 = '<a href="https://learn.aurzane.com/">LEARN</a> › <a href="/ingles/">Inglés</a>'


def niv_chip(n):
    nv = NIVEL.get(n, 'B1')
    return f'<span class="niv {NIV_INFO[nv][2]}">{RANGO.get(n, nv)}</span>'


def primer_parrafo(c):
    for b in c['bloques']:
        if b['tipo'] == 'teoria':
            for l in b['md'].split('\n'):
                l = l.strip()
                if l and not l.startswith(('#', '|', '-', '*', '>')) and len(l) > 60:
                    return limpio(re.sub(r'\[|\]\([^)]*\)', '', l))
    return ''


def pagina_capitulo(c, previo, siguiente):
    f = foto(f'cap-{c["n"]}'); fb = foto(f'cap-{c["n"]}-banda', 1400)
    url = f'{BASE}gramatica/{c["slug"]}/'
    nitems = sum(len(e['items']) for q in c['cuadernos'] for e in q['ejercicios'])
    desc = (primer_parrafo(c) or f'{c["titulo"]} en inglés explicado en español, con ejemplos y ejercicios con soluciones.')[:155]
    base_t = c['titulo'] if 'inglés' in c['titulo'].lower() else c['titulo'] + ' en inglés'
    titulo = f'{base_t}: explicación y ejercicios con soluciones' if nitems else f'{base_t}: explicación con ejemplos'
    ld = {'@context': 'https://schema.org', '@type': 'LearningResource', 'name': titulo, 'description': desc, 'url': url, 'inLanguage': 'es',
          'educationalLevel': RANGO.get(c['n'], c['nivel']), 'learningResourceType': 'Explicación y ejercicios', 'isAccessibleForFree': True,
          'teaches': c['titulo'], 'author': {'@type': 'Organization', 'name': 'AURZANE', 'url': 'https://aurzane.com/'},
          'publisher': {'@type': 'Organization', 'name': 'AURZANE', 'url': 'https://aurzane.com/'}, 'image': f['url']}
    cuerpo = []; indice = []
    for b in c['bloques']:
        if b['tipo'] == 'teoria':
            hh = md_html(b['md'])
            for m in re.finditer(r'<h2 id="([^"]+)">(.*?)</h2>', hh): indice.append((m.group(1), re.sub('<.*?>', '', m.group(2))))
            cuerpo.append(hh)
        else:
            cuerpo.append(cuaderno_html(c, b))
            indice.append((f'cuaderno-{b["n"]}', f'Cuaderno {b["n"]}: ejercicios'))
    chips = (f'<div class="chips">{niv_chip(c["n"])}<span class="chip">Tema {c["n"]} de {len(D["capitulos"])}</span>'
             + (f'<span class="chip">{nitems} ejercicios con solución</span>' if nitems else '') + '</div>')
    sub = E(desc)
    lado = ['<aside class="ig-lado" aria-label="En este tema">']
    if nitems:
        lado.append('<div class="prog"><b>Tu progreso en este tema</b><span id="igBarraT">Aún sin empezar</span><div class="barra"><i id="igBarra"></i></div></div>')
    lado.append('<b>En este tema</b><ol>' + ''.join(f'<li><a href="#{a}">{E(t)}</a></li>' for a, t in indice) + '</ol>')
    lado.append('<b>Más</b><ol><li><a href="/ingles/">Ruta de 7 días</a></li><li><a href="/ingles/#niveles">Todos los temas por nivel</a></li><li><a href="/ingles/#resumenes">Hojas de resumen</a></li></ol></aside>')
    nav = '<nav class="ig-sig" aria-label="Temas">'
    nav += (f'<a href="/ingles/gramatica/{previo["slug"]}/"><small>Tema anterior</small><span>{E(previo["titulo"])}</span></a>' if previo else '<span></span>')
    nav += (f'<a href="/ingles/gramatica/{siguiente["slug"]}/"><small>Tema siguiente</small><span>{E(siguiente["titulo"])}</span></a>' if siguiente else '<span></span>')
    nav += '</nav>'
    banda = (f'<div class="ig-banda" style="background-image:url(\'{E(fb["url"])}\')"><div class="in"><div><h3>¿Quieres saber tu nivel oficial?</h3>'
             '<p>Cambridge tiene un test gratuito de 25 preguntas y exámenes de muestra de B1, B2 y C1. Los tienes reunidos en la portada de inglés.</p></div>'
             f'<a class="ig-btn" href="/ingles/#oficial">Ver los tests oficiales</a></div><span class="credito">Foto: {E(fb["autor"])} / Unsplash</span></div>')
    return '\n'.join([cabeza(titulo + ' | AURZANE LEARN', desc, url, f['url'], ld), '<main class="ig">',
                      hero(c['titulo'], sub, f, MIGA0 + f' › <a href="/ingles/#niveles">Gramática</a>', chips), FRANJA,
                      '<div class="ig-wrap ig-dos">', ''.join(lado), '<article class="teoria">', '\n'.join(cuerpo), banda, nav, '</article></div></main>', pie()])


def pagina_simple(clave, titulo, sub, md, url, migas, tit_seo, desc):
    f = foto(clave)
    ld = {'@context': 'https://schema.org', '@type': 'LearningResource', 'name': tit_seo, 'description': desc, 'url': url, 'inLanguage': 'es',
          'isAccessibleForFree': True, 'author': {'@type': 'Organization', 'name': 'AURZANE', 'url': 'https://aurzane.com/'}, 'image': f['url']}
    hh = md_html(md)
    indice = [(m.group(1), re.sub('<.*?>', '', m.group(2))) for m in re.finditer(r'<h2 id="([^"]+)">(.*?)</h2>', hh)]
    lado = ('<aside class="ig-lado" aria-label="Contenido">' + ('<b>En esta página</b><ol>' + ''.join(f'<li><a href="#{a}">{E(t)}</a></li>' for a, t in indice) + '</ol>' if indice else '')
            + '<b>Más</b><ol><li><a href="/ingles/">Ruta de 7 días</a></li><li><a href="/ingles/#niveles">Todos los temas por nivel</a></li><li><a href="/ingles/#resumenes">Hojas de resumen</a></li><li><a href="/ingles/#vocabulario">Vocabulario</a></li></ol></aside>')
    return '\n'.join([cabeza(tit_seo + ' | AURZANE LEARN', desc, url, f['url'], ld), '<main class="ig">', hero(titulo, E(sub), f, migas), FRANJA,
                      '<div class="ig-wrap ig-dos">', lado, '<article class="teoria">', hh, '</article></div></main>', pie()])


PV = json.load(open(os.path.join(AQUI, 'phrasal.json'), encoding='utf-8'))   # [día, verbo, significado, ejemplo, _]


def pagina_phrasal():
    f = foto('phrasal'); url = f'{BASE}vocabulario/phrasal-verbs/'
    t = 'Los 200 phrasal verbs más útiles en inglés'
    desc = 'Los 200 phrasal verbs más útiles con su significado en español, un ejemplo de cada uno y ejercicios que se corrigen solos, en 20 bloques de 10.'
    ld = {'@context': 'https://schema.org', '@type': 'LearningResource', 'name': t, 'description': desc, 'url': url, 'inLanguage': 'es', 'isAccessibleForFree': True,
          'educationalLevel': 'A2 a C1', 'author': {'@type': 'Organization', 'name': 'AURZANE', 'url': 'https://aurzane.com/'}, 'image': f['url']}
    intro = ('<h2 id="s-que-son">Qué es un phrasal verb</h2><p>Un <em class="notranslate" translate="no">phrasal verb</em> es un verbo seguido de una o dos partículas (<em class="notranslate" translate="no">up, out, off, on, in, over…</em>) '
             'que juntos forman un significado nuevo, muchas veces imposible de deducir: <em class="notranslate" translate="no">give</em> es «dar», pero <em class="notranslate" translate="no">give up</em> es «rendirse». '
             'Son la diferencia entre un inglés de libro y el que se oye en la calle, en las series y en el trabajo.</p>'
             '<h3>Cómo aprenderlos</h3><ol><li><strong>Diez al día</strong>, siempre con su ejemplo: el significado se fija mejor dentro de una frase.</li>'
             '<li><strong>Pruébate sin mirar</strong> con los dos ejercicios de cada bloque.</li><li><strong>Repasa</strong> los que falles a los 3 y a los 7 días.</li>'
             '<li><strong>Úsalos</strong>: escribe una frase tuya con cada uno.</li></ol>'
             '<p>Separables e inseparables: en muchos el objeto puede ir en medio (<em class="notranslate" translate="no">turn the light off</em>), y si es un pronombre tiene que ir en medio '
             '(<em class="notranslate" translate="no">turn it off</em>, nunca <em class="notranslate" translate="no">turn off it</em>). Lo tienes explicado en el tema de phrasal verbs.</p>')
    cuerpo = [intro]; indice = [('s-que-son', 'Qué es un phrasal verb')]
    for d in range(1, 21):
        filas = [r for r in PV if r[0] == d]
        tabla = ('<div class="tabla"><table><thead><tr><th>Phrasal verb</th><th>Significado</th><th>Ejemplo</th></tr></thead><tbody>'
                 + ''.join(f'<tr><td><strong class="notranslate" translate="no">{E(r[1])}</strong></td><td>{E(r[2])}</td><td><em class="notranslate" translate="no">{E(r[3])}</em></td></tr>' for r in filas)
                 + '</tbody></table></div>')
        a = {'letra': 'A', 'enunciado': 'Escribe el phrasal verb que significa…', 'nota': '', 'items': [r[2] for r in filas], 'respuestas': [r[1] for r in filas]}
        bi, br = [], []
        for r in filas:
            p = r[1].split()[-1]
            ms = list(re.finditer(r'\b' + re.escape(p) + r'\b', r[3], re.I))
            if ms:
                m = ms[-1]; bi.append(r[3][:m.start()] + '___' + r[3][m.end():]); br.append(p)
        b = {'letra': 'B', 'enunciado': 'Completa con la partícula que falta.', 'nota': '', 'items': bi, 'respuestas': br}
        cid = f'pv{d}'
        cuerpo.append(f'<h2 id="s-bloque-{d}">Bloque {d}: del {filas[0][1]} al {filas[-1][1]}</h2>{tabla}'
                      f'<details class="cuaderno" id="cuaderno-pv{d}" data-cuaderno="{cid}"><summary><span class="cq-n">Bloque {d}</span><span class="cq-t">Pruébate</span>'
                      f'<span class="cq-m">{len(a["items"]) + len(bi)} ejercicios</span><span class="cq-p" data-prog="{cid}"></span></summary><div class="cq-cuerpo">'
                      + ejercicio_html(cid, a) + ejercicio_html(cid, b) + '</div></details>')
        indice.append((f's-bloque-{d}', f'Bloque {d}'))
    lado = ('<aside class="ig-lado" aria-label="Contenido"><div class="prog"><b>Tu progreso</b><span id="igBarraT">Aún sin empezar</span><div class="barra"><i id="igBarra"></i></div></div>'
            '<b>En esta página</b><ol>' + ''.join(f'<li><a href="#{a}">{E(x)}</a></li>' for a, x in indice) + '</ol></aside>')
    chips = '<div class="chips"><span class="niv verde">A2 a C1</span><span class="chip">200 phrasal verbs</span><span class="chip">400 ejercicios con solución</span></div>'
    return '\n'.join([cabeza(t + ' | AURZANE LEARN', desc, url, f['url'], ld), '<main class="ig">',
                      hero(t, E('Con su significado, un ejemplo real y ejercicios que se corrigen solos. Diez al día y en 20 días los tienes.'), f,
                           MIGA0 + ' › <a href="/ingles/#vocabulario">Vocabulario</a>', chips), FRANJA,
                      '<div class="ig-wrap ig-dos">', lado, '<article class="teoria">', '\n'.join(cuerpo), '</article></div></main>', pie()])


def portada():
    f = foto('portada')
    ncuad = sum(len(c['cuadernos']) for c in D['capitulos'])
    nitems = sum(len(e['items']) for c in D['capitulos'] for q in c['cuadernos'] for e in q['ejercicios'])
    redondo = lambda n: f'{(n // 100) * 100}+' if n >= 100 else str(n)
    desc = 'Toda la gramática inglesa de A1 a C1 explicada en español: 52 temas, cuadernos con ejercicios que se corrigen solos, hojas de resumen y una ruta de 7 días.'
    ld = {'@context': 'https://schema.org', '@type': 'Course', 'name': 'Gramática inglesa completa, de A1 a C1', 'description': desc, 'url': BASE, 'inLanguage': 'es',
          'isAccessibleForFree': True, 'provider': {'@type': 'Organization', 'name': 'AURZANE', 'url': 'https://aurzane.com/'},
          'hasCourseInstance': {'@type': 'CourseInstance', 'courseMode': 'online', 'courseWorkload': 'P7D'}}
    h = [cabeza('Gramática inglesa completa de A1 a C1, gratis y con ejercicios | AURZANE LEARN', desc, BASE, f['url'], ld), '<main class="ig">',
         f'<section class="ig-hero" style="background-image:url(\'{E(f["url"])}\');min-height:520px"><div class="in"><div class="migas"><a href="https://learn.aurzane.com/">LEARN</a> › Inglés</div>'
         '<h1 class="solo-es">Toda la gramática inglesa, de A1 a C1, explicada en español</h1>'
         '<p class="ig-en notranslate" translate="no" lang="en">The complete English grammar, from A1 to C1. Explained step by step, with exercises that correct themselves.</p>'
         '<p>Entiende cómo se construye el inglés, tema a tema: idea clave, forma, uso, ejemplos y los errores típicos de quien habla español. Cada tema trae su cuaderno de ejercicios, que se corrige solo.</p>'
         f'<div class="cifras"><div><span class="cifra">{len(D["capitulos"])}</span><small>temas de gramática</small></div><div><span class="cifra">{ncuad}</span><small>cuadernos de ejercicios</small></div>'
         f'<div><span class="cifra">{redondo(nitems)}</span><small>ejercicios con solución</small></div><div><span class="cifra">12</span><small>hojas de resumen</small></div></div>'
         '<div class="chips" style="margin-top:22px"><a class="ig-btn lleno" href="#ruta" style="background:#F2D06B;border-color:#F2D06B;color:#0F241D;display:inline-flex;align-items:center">Empezar la ruta de 7 días</a>'
         '<a class="ig-btn" href="#niveles" style="border-color:#fff;color:#fff;display:inline-flex;align-items:center">Ver los temas por nivel</a></div></div>'
         f'<span class="credito">Foto: {E(f["autor"])} / Unsplash</span></section>', FRANJA]
    # cómo estudiar
    h.append('<section class="sec"><div class="ig-wrap"><h2>Cómo estudiar cada tema</h2><p class="lead">El mismo método en los 52 temas. Está pensado para entender la estructura, no para memorizar frases sueltas.</p><div class="como">'
             '<div><b>Lee la idea clave</b><span>Qué expresa la estructura y cuándo se usa.</span></div>'
             '<div><b>Mira la forma</b><span>Afirmativa, negativa y pregunta, en tablas.</span></div>'
             '<div><b>Haz el cuaderno</b><span>Sin mirar las soluciones. Pulsa Comprobar al final.</span></div>'
             '<div><b>Repite lo fallado</b><span>Si bajas del 80 %, vuelve a la teoría y repítelo a los 3 y a los 7 días.</span></div>'
             '<div><b>Explícalo tú</b><span>Si puedes explicar la regla con tus palabras, la has entendido.</span></div></div></div></section>')
    # ruta
    h.append('<section class="sec crema" id="ruta"><div class="ig-wrap"><h2>La ruta intensiva de 7 días</h2><p class="lead">Toda la gramática en una semana, para quien quiere entender el sistema entero de golpe: unas 7 u 8 horas al día. Si vas con más calma, haz un día de la ruta por semana.</p><div class="dias">')
    for d, tit, caps in RUTA:
        fd = foto(f'ruta-{d}', 900)
        lis = ''.join(f'<li><a href="/ingles/gramatica/{CAP[n]["slug"]}/">{E(CAP[n]["titulo"])}</a><span class="ok" data-hecho="{",".join("c" + str(q["n"]) for q in CAP[n]["cuadernos"])}" data-total="{sum(len(e["items"]) for q in CAP[n]["cuadernos"] for e in q["ejercicios"])}"></span></li>' for n in caps)
        h.append(f'<div class="dia" style="background-image:url(\'{E(fd["url"])}\')"><span class="credito">Foto: {E(fd["autor"])} / Unsplash</span><span class="d">{d}</span><h3>{E(tit)}</h3><ul>{lis}</ul></div>')
    h.append('</div></div></section>')
    # temas con filtro por nivel, bloque y búsqueda
    h.append('<section class="sec" id="niveles"><div class="ig-wrap"><h2>Todos los temas</h2><p class="lead">Filtra por nivel del Marco Común Europeo, por bloque o escribe lo que buscas (por ejemplo «pasiva», «would» o «preposiciones»). Los niveles son orientativos: muchos temas empiezan en un nivel y se profundizan en los siguientes.</p>')
    h.append('<div class="filtro" id="igFiltro" role="search"><div class="f-niv" role="group" aria-label="Nivel"><button type="button" data-niv="" aria-pressed="true">Todos</button>'
             + ''.join(f'<button type="button" class="c-{v[2]}" data-niv="{k}" aria-pressed="false" title="{E(v[0])}">{k}</button>' for k, v in NIV_INFO.items()) + '</div>'
             '<label class="f-sel"><span>Bloque</span><select aria-label="Bloque"><option value="">Todos los bloques</option>'
             + ''.join(f'<option value="{k}">{E(es)} · {E(en)}</option>' for k, es, en, _ in BLOQUES) + '</select></label>'
             '<label class="f-q"><span>Buscar</span><input type="search" placeholder="Pasiva, would, artículos…" aria-label="Buscar un tema"></label>'
             '<span class="f-cuenta" id="igCuenta" aria-live="polite"></span><button type="button" class="ig-btn" id="igLimpiar">Quitar filtros</button></div>')
    h.append('<div class="temas-g">')
    for c in D['capitulos']:
        col = NIV_INFO[c['nivel']][2]; bl = BLOQUE[c['n']]
        tot = sum(len(e['items']) for q in c['cuadernos'] for e in q['ejercicios'])
        qtxt = unicodedata.normalize('NFKD', (c['titulo'] + ' ' + ' '.join(re.findall(r'^#{1,5} \*\*(.+?)\*\*', '\n'.join(b['md'] for b in c['bloques'] if b['tipo'] == 'teoria'), re.M))).lower()).encode('ascii', 'ignore').decode()
        h.append(f'<a class="tema-c c-{col}" href="/ingles/gramatica/{c["slug"]}/" data-nivel="{c["nivel"]}" data-bloque="{bl[0]}" data-q="{E(qtxt)}">'
                 f'<span class="tc-top"><span class="niv {col}">{RANGO.get(c["n"], c["nivel"])}</span><span class="tc-b">{E(bl[1])}</span></span>'
                 f'<b><span class="num">{c["n"]}.</span> {E(c["titulo"])}</b>'
                 f'<span class="tc-pie">{tot} ejercicios<span class="pc" data-hecho="{",".join("c" + str(q["n"]) for q in c["cuadernos"])}" data-total="{tot}"></span></span></a>' if tot else
                 f'<a class="tema-c c-{col}" href="/ingles/gramatica/{c["slug"]}/" data-nivel="{c["nivel"]}" data-bloque="{bl[0]}" data-q="{E(qtxt)}">'
                 f'<span class="tc-top"><span class="niv {col}">{RANGO.get(c["n"], c["nivel"])}</span><span class="tc-b">{E(bl[1])}</span></span>'
                 f'<b><span class="num">{c["n"]}.</span> {E(c["titulo"])}</b><span class="tc-pie">Teoría y ejemplos</span></a>')
    h.append('</div><p class="f-vacio" id="igVacio" hidden>No hay temas con esos filtros. Prueba con otra palabra o pulsa «Quitar filtros».</p></div></section>')
    # resúmenes y vocabulario
    h.append('<section class="sec crema" id="resumenes"><div class="ig-wrap"><h2>Hojas de resumen</h2><p class="lead">Una página por bloque para repasar antes de pasar al siguiente nivel o antes de un examen.</p><div class="tarjetas">')
    for hj in D['hojas']:
        ft = foto(f'hoja-{hj["n"]}', 700)
        h.append(f'<a class="tarjeta" href="/ingles/resumenes/{hj["slug"]}/" style="background-image:url(\'{E(ft["url"])}\')"><span class="credito">Foto: {E(ft["autor"])}</span><div><small>Hoja {hj["n"]}</small><b>{E(re.sub(r"\s*\((secci|Secci).*\)$", "", hj["titulo"]))}</b></div></a>')
    h.append('</div></div></section>')
    h.append('<section class="sec" id="vocabulario"><div class="ig-wrap"><h2>Vocabulario esencial</h2><p class="lead">Las listas de consulta de la guía. Aprende diez palabras al día, tápalas y pruébate, y repásalas a los 3 y a los 7 días.</p><div class="tarjetas">')
    for ap in D['apendices']:
        ft = foto(f'ap-{ap["letra"]}', 700)
        h.append(f'<a class="tarjeta" href="/ingles/vocabulario/{AP_SLUG[ap["letra"]]}/" style="background-image:url(\'{E(ft["url"])}\')"><span class="credito">Foto: {E(ft["autor"])}</span><div><small>Lista {ap["letra"]}</small><b>{E(ap["titulo"].capitalize())}</b></div></a>')
    fpv = foto('phrasal-tarjeta', 700)
    h.append(f'<a class="tarjeta" href="/ingles/vocabulario/phrasal-verbs/" style="background-image:url(\'{E(fpv["url"])}\')"><span class="credito">Foto: {E(fpv["autor"])}</span><div><small>200 con ejercicios</small><b>Phrasal verbs más útiles</b></div></a>')
    h.append('</div></div></section>')
    # oficiales
    OF = [('azul', 'Test your English (Cambridge)', 'Test gratuito de 25 preguntas para saber tu nivel y qué examen te conviene.', 'https://www.cambridgeenglish.org/test-your-english/'),
          ('verde', 'B1 Preliminary: exámenes de muestra', 'Muestras oficiales de Reading, Writing, Listening y Speaking.', 'https://www.cambridgeenglish.org/exams-and-tests/preliminary/preparation/'),
          ('ambar', 'B2 First: exámenes de muestra', 'El examen más pedido para certificar un B2.', 'https://www.cambridgeenglish.org/exams-and-tests/first/preparation/'),
          ('violeta', 'C1 Advanced: exámenes de muestra', 'Para el nivel que piden muchos másteres y doctorados.', 'https://www.cambridgeenglish.org/exams-and-tests/advanced/preparation/'),
          ('naranja', 'Write & Improve (Cambridge)', 'Corrige tus textos gratis y te da un nivel orientativo.', 'https://writeandimprove.com/'),
          ('arena', 'British Council LearnEnglish', 'Gramática por niveles con más ejercicios, gratis y sin cuenta.', 'https://learnenglish.britishcouncil.org/free-resources/grammar')]
    h.append('<section class="sec crema" id="oficial"><div class="ig-wrap"><h2>Tests y exámenes oficiales</h2><p class="lead">Para medir tu nivel con la escala oficial y prepararte para certificarlo. Son recursos externos y gratuitos.</p><div class="oficial">'
             + ''.join(f'<a class="c-{c}" href="{u}" target="_blank" rel="noopener"><b>{E(t)}</b><span>{E(dd)}</span></a>' for c, t, dd, u in OF) + '</div>')
    fb = foto('portada-banda', 1400)
    h.append(f'<div class="ig-banda" style="background-image:url(\'{E(fb["url"])}\')"><div class="in"><div><h3>Empieza por el tema 1</h3><p>La oración en inglés: por qué el orden de las palabras lo es todo y cómo se hacen las preguntas.</p></div>'
             f'<a class="ig-btn" href="/ingles/gramatica/{CAP[1]["slug"]}/">Ir al tema 1</a></div><span class="credito">Foto: {E(fb["autor"])} / Unsplash</span></div></div></section>')
    h.append('</main>' + pie())
    return '\n'.join(h)


def main():
    import shutil
    if os.path.isdir(SAL): shutil.rmtree(SAL)
    os.makedirs(SAL)
    open(os.path.join(SAL, 'ingles.css'), 'w', encoding='utf-8').write(CSS)
    open(os.path.join(SAL, 'ingles.js'), 'w', encoding='utf-8').write(JS)
    urls = [BASE]
    caps = D['capitulos']
    for i, c in enumerate(caps):
        d = os.path.join(SAL, 'gramatica', c['slug']); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(pagina_capitulo(c, caps[i - 1] if i else None, caps[i + 1] if i + 1 < len(caps) else None))
        urls.append(f'{BASE}gramatica/{c["slug"]}/')
    for hj in D['hojas']:
        d = os.path.join(SAL, 'resumenes', hj['slug']); os.makedirs(d, exist_ok=True)
        t = re.sub(r'\s*\((secci|Secci).*\)$', '', hj['titulo'])
        url = f'{BASE}resumenes/{hj["slug"]}/'
        open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(pagina_simple(
            f'hoja-p-{hj["n"]}', t, f'Hoja de resumen {hj["n"]} de 12: todo lo esencial en una página para repasar rápido.', hj['texto'], url,
            MIGA0 + ' › <a href="/ingles/#resumenes">Hojas de resumen</a>', f'{t} en inglés: resumen en una página',
            f'Resumen en una página de {t.lower()} en inglés, explicado en español, para repasar antes de un examen.'))
        urls.append(url)
    TIT_AP = {'A': ('Lista de verbos irregulares en inglés', 'Todos los verbos irregulares de uso común con su pasado, participio y significado en español.'),
              'B': ('Los verbos regulares más usados en inglés', 'Los verbos regulares más frecuentes del inglés con su significado en español.'),
              'C': ('Las palabras más usadas en inglés', 'Las palabras más frecuentes del inglés que no son verbos, por categorías y con su traducción.')}
    for ap in D['apendices']:
        sl = AP_SLUG[ap['letra']]; d = os.path.join(SAL, 'vocabulario', sl); os.makedirs(d, exist_ok=True)
        t, dd = TIT_AP[ap['letra']]; url = f'{BASE}vocabulario/{sl}/'
        open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(pagina_simple(
            f'ap-p-{ap["letra"]}', t, dd + ' Aprende diez al día y repásalas a los 3 y a los 7 días.', ap['texto'], url,
            MIGA0 + ' › <a href="/ingles/#vocabulario">Vocabulario</a>', t + ' con traducción', dd))
        urls.append(url)
    d = os.path.join(SAL, 'vocabulario', 'phrasal-verbs'); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(pagina_phrasal()); urls.append(f'{BASE}vocabulario/phrasal-verbs/')
    open(os.path.join(SAL, 'index.html'), 'w', encoding='utf-8').write(portada())
    hoy = datetime.date.today().isoformat()
    open(os.path.join(SAL, 'sitemap.xml'), 'w', encoding='utf-8').write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + ''.join(f'<url><loc>{u}</loc><lastmod>{hoy}</lastmod></url>' for u in urls) + '</urlset>\n')
    print('Inglés:', len(urls), 'páginas;', len(USADAS), 'fotos distintas')


if __name__ == '__main__':
    main()
