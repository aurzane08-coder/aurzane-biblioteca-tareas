# -*- coding: utf-8 -*-
"""Calculadoras de AURZANE en inglés (21/12/2026).
Las calculadoras universales (agua, calorías, días entre fechas, edad, embarazo, IMC, interés compuesto, porcentajes, hipoteca)
se traducen solas a /en/<nombre-en-inglés>/ en su mismo mundo. El código no se toca: se sacan solo los textos (texto de la página,
atributos visibles, cadenas de los scripts y datos estructurados), la IA los traduce por lotes, se comprueba que cada texto
conserva etiquetas, variables ${...} y cifras, y se vuelven a poner en su sitio. Después:
  - cada script se comprueba con node --check;
  - una segunda pasada de la IA puntúa la traducción (se publica con 8/10 o más);
  - enlaces de idioma (hreflang) entre la versión española y la inglesa, y sitemap /en/sitemap.xml en cada mundo.
Se rehace sola cuando cambia la versión española (huella en estado.json). Nunca borra: copia previa en eliminar/calc-en-FECHA."""
import os, re, sys, json, html, hashlib, subprocess, datetime, tempfile
R = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(R, '..', 'ai')); from ia_respaldo import generar as ia
SSH = os.environ.get('SSH', ''); DEST = os.environ.get('SG_DEST', '')
HOY = datetime.date.today().isoformat()
EST_F = os.path.join(R, 'estado.json'); EST = json.load(open(EST_F)) if os.path.exists(EST_F) else {}
MAX = int(os.environ.get('MAX', '3'))
VERSION = '4'   # 22/12/2026: el inglés puede escribir en cifra un número que en español va en letra; 22/12/2026: cifras con coma decimal ya no dejan textos en español; al subirla se rehacen todas (21/12/2026: las categorías de las listas también se traducen)
CALC = [('live.aurzane.com', 'calculadora-imc', 'bmi-calculator'), ('live.aurzane.com', 'calculadora-calorias', 'calorie-calculator'),
        ('live.aurzane.com', 'calculadora-embarazo', 'pregnancy-due-date-calculator'), ('live.aurzane.com', 'calculadora-porcentajes', 'percentage-calculator'),
        ('live.aurzane.com', 'calculadora-edad', 'age-calculator'), ('live.aurzane.com', 'calculadora-interes-compuesto', 'compound-interest-calculator'),
        ('live.aurzane.com', 'calculadora-dias-entre-fechas', 'days-between-dates-calculator'), ('live.aurzane.com', 'calculadora-agua', 'water-intake-calculator')]
# hipoteca, sueldo neto, reforma y nota PAU dependen del país: van aparte, con selector de país y datos oficiales de cada uno
LETRA = re.compile(r'[A-Za-zÁÉÍÓÚÑáéíóúñü]{2,}')
TAGS = re.compile(r'</?[a-zA-Z][^>]*>'); VARS = re.compile(r'\$\{[^}]*\}'); NUM = re.compile(r'\d+(?:[.,]\d+)?')


def remoto(orden, entrada=None, t=120):
    return subprocess.run(SSH.split() + [DEST, orden], capture_output=True, text=True, timeout=t, input=entrada).stdout


def segmentos(s):
    """Lista de (inicio, fin, texto, tipo) con todo lo que lee una persona. tipo: t (texto HTML), a (atributo), js (cadena de script con su comilla)."""
    segs, zonas = [], []
    for m in re.finditer(r'<script\b([^>]*)>(.*?)</script>|<style\b[^>]*>.*?</style>', s, re.S | re.I):
        zonas.append((m.start(), m.end()))
        if m.group(0).lower().startswith('<script') and 'src=' not in (m.group(1) or ''):
            ini = m.start(2); cuerpo = m.group(2)
            if 'ld+json' in (m.group(1) or ''):
                for q in re.finditer(r'"((?:[^"\\]|\\.)*)"\s*(?=[,}\]])', cuerpo):
                    v = q.group(1)
                    if LETRA.search(v) and ' ' in v and not v.startswith('http'): segs.append((ini + q.start(1), ini + q.end(1), v, 'jsonld'))
                continue
            for q in re.finditer(r"'((?:[^'\\\n]|\\.)*)'|\"((?:[^\"\\\n]|\\.)*)\"|`((?:[^`\\]|\\.)*)`", cuerpo):
                g = 1 if q.group(1) is not None else 2 if q.group(2) is not None else 3
                v = q.group(g)
                if not v or not LETRA.search(v) or re.match(r'^[.#\[]|^[a-z-]+$|^[\w-]+(\s[\w-]+)*$(?<![áéíóúñ])', v) and ' ' not in v: continue
                if re.search(r'[{};]|=>|function|querySelector|getElement|^\s*[a-z-]+:\s', v) and g != 3: continue
                if ' ' not in v and not re.search(r'[áéíóúñÁÉÍÓÚÑ]', v) and not v[:1].isupper(): continue
                if re.match(r'^(?:[a-z]+-)+[a-z]+$|^\w+\.\w+$', v): continue
                if re.fullmatch(r'\s?[a-z][a-z-]*\s?', v) or re.search(r'^[#.][\w-]|\s[#.][\w-]+\b(?:\s|$)', v): continue   # clases CSS y selectores
                if re.search(r'\b\d+px\b|sans-serif|serif\b|stroke|viewBox|rgba?\(', v): continue   # fuentes, SVG y estilos
                solo = re.sub(r'<[^>]*>?|^[^<]*>|"[^"]*"|[\w-]+="', ' ', v)   # lo que queda fuera de etiquetas y atributos
                if '="' in v or v.lstrip().startswith('<') or v.startswith('"'):
                    if not re.search(r'[a-záéíóúñ]{3,}', solo.lower()) or re.search(r'="[^"]*$|^[^"]*"', v): continue
                lit = re.escape(q.group(0))
                if re.search(r'(?:[=!]==?|case|includes\(|indexOf\()\s*' + lit, cuerpo) or re.search(r'\[\s*' + lit + r'\s*\]', cuerpo) or re.search(lit + r'\s*[=!]==?', cuerpo) or re.search(r'[{,]\s*' + lit + r'\s*:', cuerpo): continue   # se usa como clave o se compara: no se toca
                segs.append((ini + q.start(g), ini + q.end(g), v, 'js' + "'\"`"[g - 1]))
    dentro = lambda p: any(a <= p < b for a, b in zonas)
    for m in re.finditer(r'>([^<>]+)<', s):
        if dentro(m.start()): continue
        v = m.group(1)
        if LETRA.search(v) and v.strip() and not v.strip().startswith('{'): segs.append((m.start(1), m.end(1), v, 't'))
    for m in re.finditer(r'\b(placeholder|aria-label|title|alt|data-tip|value)="([^"]+)"', s):
        if dentro(m.start()) or (m.group(1) == 'value' and ' ' not in m.group(2)): continue
        if LETRA.search(m.group(2)): segs.append((m.start(2), m.end(2), m.group(2), 'a'))
    for m in re.finditer(r'<meta (?:name|property)="(?:description|og:title|og:description|twitter:title|twitter:description)" content="([^"]+)"', s):
        segs.append((m.start(1), m.end(1), m.group(1), 'a'))
    segs.sort(); out, fin = [], -1
    for x in segs:
        if x[0] >= fin: out.append(x); fin = x[1]
    return out


def traducir_lote(textos, nombre):
    pedir = ('You translate the interface and text of a free online calculator from AURZANE (a science-communication website) from Spanish into natural, '
             f'clear US English. Calculator: {nombre}. Each value is one text from the page: a sentence, a label, a button or a piece of a message built by code. '
             'Rules: keep every HTML tag, every ${...} placeholder, every number, unit symbol, % sign and leading or trailing space exactly as they are; '
             'translate only the words. Keep it short like the original. Do not translate brand names (AURZANE, MIND, NEXUS, LIVE, LEARN, BUILD, OVP). '
             'No em dashes. Use "you". If a value is not Spanish text (a code, a unit, a name), return it unchanged. '
             'Reply ONLY with JSON with the same keys: {"1": "...", ...}\n\n' + json.dumps(textos, ensure_ascii=False))
    for _ in range(2):
        r = ia(pedir, json_mode=True, temp=0.1, maxt=30000, t=240)
        try: j = json.loads(re.sub(r'^```[a-z]*\s*|\s*```$', '', (r or '').strip()))
        except Exception: continue
        if isinstance(j, dict) and set(j) >= set(textos): return j
    return None


def cifras(t):
    # las cifras se comparan sin separadores: «18,5» y «18.5», o «2.601» y «2,601», son la misma (22/12/2026: antes se
    # rechazaban y la respuesta se quedaba en español en las calculadoras en inglés)
    return sorted(re.sub(r'[.,]', '', n) for n in NUM.findall(re.sub(r'\$\{[^}]*\}|<[^>]*>', '', t)))


def cifras_ok(es, en):
    # todas las cifras del español siguen en el inglés; el inglés puede añadir hasta 2 (p. ej. «el uno de marzo» → «March 1»)
    a, b = cifras(es), cifras(en)
    for n in a:
        if n in b: b.remove(n)
        else: return False
    return len(b) <= 2


def ok_seg(es, en):
    return (isinstance(en, str) and TAGS.findall(es) == TAGS.findall(en) and sorted(VARS.findall(es)) == sorted(VARS.findall(en))
            and cifras_ok(es, en)
            and es.startswith(' ') == en.startswith(' ') and es.endswith(' ') == en.endswith(' ') and ('\n' not in en.strip() or '\n' in es))


def escapar(v, tipo):
    if tipo == 't': return v.replace('<', '&lt;').replace('>', '&gt;') if not TAGS.search(v) else v
    if tipo == 'a': return v.replace('"', '&quot;')
    if tipo == 'jsonld': return json.dumps(v, ensure_ascii=False)[1:-1]
    q = tipo[2]
    return re.sub(r'(?<!\\)' + re.escape(q), '\\\\' + q, v) if q != '`' else v.replace('`', '\\`')


def scripts_ok(s):
    for m in re.finditer(r'<script\b([^>]*)>(.*?)</script>', s, re.S | re.I):
        if 'src=' in m.group(1) or 'json' in m.group(1) or not m.group(2).strip(): continue
        with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f: f.write(m.group(2))
        r = subprocess.run(['node', '--check', f.name], capture_output=True, text=True)
        if r.returncode: print('  script roto:', r.stderr.strip().splitlines()[-1][:160] if r.stderr.strip() else ''); return False
    return True


def nota(es, en):
    txt = lambda h: re.sub(r'\s+', ' ', re.sub(r'<script.*?</script>|<style.*?</style>|<[^>]+>', ' ', h, flags=re.S))[:12000]
    r = ia('Score from 1 to 10 this English version of a calculator page against the Spanish original: accurate meaning, nothing missing, numbers and units '
           'identical, natural English, no Spanish left. Reply ONLY with JSON: {"score": <1-10>, "reason": "<one sentence>"}\n\nSPANISH:\n' + txt(es) + '\n\nENGLISH:\n' + txt(en),
           json_mode=True, temp=0, maxt=2000)
    try: j = json.loads(re.sub(r'^```[a-z]*\s*|\s*```$', '', (r or '').strip()))
    except Exception: j = {}
    return int(j.get('score') or 0), str(j.get('reason') or '')


def alt(es_url, en_url):
    return f'<link rel="alternate" hreflang="es" href="{es_url}"><link rel="alternate" hreflang="en" href="{en_url}"><link rel="alternate" hreflang="x-default" href="{es_url}">'


def escribir(dom, ruta, contenido):
    web = f'www/{dom}/public_html'; dst = f'{web}/{ruta}'; cp = f'www/{dom}/eliminar/calc-en-{HOY}/{ruta}'
    return 'OK' in remoto(f'if [ -f {dst} ] && [ ! -f {cp} ]; then mkdir -p "$(dirname {cp})" && cp -p {dst} {cp}; fi; mkdir -p "$(dirname {dst})" && cat > {dst}.tmp && mv {dst}.tmp {dst} && echo OK', contenido)


hechas = 0
for dom, es, en in CALC:
    if hechas >= MAX: break
    web = f'www/{dom}/public_html'
    s = remoto(f'cat {web}/{es}/index.html', t=60)
    if '</html>' not in s: print(dom, es, 'no se pudo leer'); continue
    base = re.sub(r'<link rel="alternate" hreflang="[^"]*"[^>]*>', '', s)
    h = hashlib.sha1((VERSION + base).encode()).hexdigest()[:16]
    if EST.get(es, {}).get('huella') == h and EST[es].get('ok'): continue
    print('traduciendo', dom, es)
    segs = segmentos(base)
    unicos = list(dict.fromkeys(x[2] for x in segs))
    trad, fallo = {}, False
    for i in range(0, len(unicos), 90):
        lote = {str(k + 1): v for k, v in enumerate(unicos[i:i + 90])}
        r = traducir_lote(lote, es.replace('calculadora-', '').replace('-', ' '))
        if r is None: fallo = True; break
        for k, v in lote.items():
            t_ = r.get(k)
            trad[v] = t_.replace(' — ', ', ').replace('—', ', ') if ok_seg(v, t_) else v   # si un texto no supera la comprobación, se queda como estaba
    if fallo: print('  la IA no respondió: se reintenta otro día'); break
    sin = [v for v in unicos if trad.get(v) == v and re.search(r'[áéíóúñ]|\b(de|la|el|tu|para|con)\b', v)]
    out = base
    for a, b, v, tipo in reversed(segs): out = out[:a] + escapar(html.unescape(trad[v]) if tipo == 't' and '&' in v and not TAGS.search(v) else trad[v], tipo) + out[b:]
    es_url, en_url = f'https://{dom}/{es}/', f'https://{dom}/en/{en}/'
    out = re.sub(r'<html lang="[^"]*"', '<html lang="en"', out, count=1)
    out = re.sub(r'(<link rel="canonical" href=")[^"]*(")', lambda m: m.group(1) + en_url + m.group(2), out, count=1)
    out = re.sub(r'(<meta property="og:url" content=")[^"]*(")', lambda m: m.group(1) + en_url + m.group(2), out, count=1)
    out = re.sub(r'<link rel="canonical"[^>]*>', lambda m: m.group(0) + alt(es_url, en_url), out, count=1)
    out = re.sub(r"(['\"])es-(?:ES|EC|MX)\1", lambda m: m.group(1) + 'en-US' + m.group(1), out)
    out = out.replace('<meta property="og:locale" content="es_ES">', '<meta property="og:locale" content="en_US">')
    if not scripts_ok(out): EST[es] = {'huella': h, 'ok': False, 'fecha': HOY, 'motivo': 'script'}; continue
    sc, por = nota(base, out)
    print(f'  {len(segs)} textos, {len(sin)} sin traducir, nota {sc}: {por}')
    if sc < 8 or len(sin) > max(6, len(unicos) // 12):
        EST[es] = {'huella': h, 'ok': False, 'fecha': HOY, 'nota': sc, 'sin': sin[:10]}; continue
    if escribir(dom, f'en/{en}/index.html', out):
        nueva = re.sub(r'<link rel="canonical"[^>]*>', lambda m: m.group(0) + alt(es_url, en_url), base, count=1)
        escribir(dom, f'{es}/index.html', nueva)
        EST[es] = {'huella': hashlib.sha1((VERSION + re.sub(r'<link rel="alternate" hreflang="[^"]*"[^>]*>', '', nueva)).encode()).hexdigest()[:16], 'ok': True, 'fecha': HOY, 'nota': sc, 'en': en_url}
        hechas += 1; print('  publicada', en_url)

# sitemap /en/ de cada mundo con calculadoras en inglés
for dom in sorted({d for d, _, _ in CALC}):
    urls = [v['en'] for k, v in EST.items() if v.get('ok') and v.get('en', '').startswith(f'https://{dom}/')]
    if not urls: continue
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'<url><loc>{u}</loc></url>\n' for u in sorted(urls)) + '</urlset>\n'
    escribir(dom, 'en/calculators-sitemap.xml', xml)
    web = f'www/{dom}/public_html'
    remoto(f"grep -q 'en/calculators-sitemap.xml' {web}/robots.txt 2>/dev/null || (mkdir -p www/{dom}/eliminar/calc-en-{HOY} && cp -p {web}/robots.txt www/{dom}/eliminar/calc-en-{HOY}/ 2>/dev/null; echo 'Sitemap: https://{dom}/en/calculators-sitemap.xml' >> {web}/robots.txt)")
if hechas: remoto('for d in live.aurzane.com build.aurzane.com; do site-tools-client domain-all update id=$d flush_cache=1 >/dev/null 2>&1; done; true')
json.dump(EST, open(EST_F, 'w'), ensure_ascii=False, indent=1)
print(f'::notice title=Calculadoras en inglés::{hechas} publicadas hoy, {len([1 for v in EST.values() if v.get("ok")])} en total')
