"""Páginas de temas con contenido de verdad (21/12/2026). El detector de calidad marcaba 21 de las 35 páginas de aurzane.com/temas/<tema>/
como casi vacías: cada una enlazaba a un solo artículo. Ahora cada tema añade:
  - «Más lecturas sobre <tema>»: hasta 6 artículos de AURZANE relacionados por sus etiquetas y su título, con foto (sin repetir fotos en la página),
    su resumen y su sección;
  - «Herramientas de AURZANE para <tema>»: tests, guías, calculadoras y buscadores relacionados (lista fija por tema, solo enlaces que existen).
Se rehace cada día (los artículos nuevos entran solos). Repetible: el bloque marcado se cambia entero. Copia previa en aurzane.com/eliminar/temas-FECHA/."""
import os, sys, re, glob, html, shutil, datetime, unicodedata
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
pub = os.path.join(base, 'aurzane.com', 'public_html')
INI, FIN = '<!--az-tema-mas-->', '<!--/az-tema-mas-->'
E = lambda s: html.escape(str(s or ''), quote=True)
M, N, L, B, LE = 'https://mind.aurzane.com/', 'https://nexus.aurzane.com/', 'https://live.aurzane.com/', 'https://build.aurzane.com/', 'https://learn.aurzane.com/'
H = {  # herramientas por tema: (texto, url)
    'salud_mental': [('Test de ansiedad', M + 'test-de-ansiedad/'), ('Test de depresión', M + 'test-de-depresion/'), ('Test de estrés', M + 'test-de-estres/'), ('Guías prácticas', M + 'guias/')],
    'personalidad': [('Test de personalidad', M + 'test-de-personalidad/'), ('Test de autoestima', M + 'test-de-autoestima/'), ('Test de autocompasión', M + 'test-de-autocompasion/')],
    'bienestar': [('Test de satisfacción con la vida', M + 'test-de-satisfaccion-con-la-vida/'), ('Test de resiliencia', M + 'test-de-resiliencia/'), ('Guías prácticas', M + 'guias/')],
    'equilibrio': [('Test de burnout', M + 'test-de-burnout/'), ('Test de estrés', M + 'test-de-estres/'), ('Calculadora de sueldo neto', B + 'calculadora-sueldo-neto/')],
    'habitos': [('Test de autoeficacia', M + 'test-de-autoeficacia/'), ('Calculadora de agua al día', L + 'calculadora-agua/'), ('Calculadora de calorías', L + 'calculadora-calorias/')],
    'proposito': [('Test de satisfacción con la vida', M + 'test-de-satisfaccion-con-la-vida/'), ('Test de resiliencia', M + 'test-de-resiliencia/'), ('Orientación vocacional', 'https://ovp.aurzane.com/')],
    'longevidad': [('Calculadora de edad exacta', L + 'calculadora-edad/'), ('Calculadora de IMC', L + 'calculadora-imc/'), ('Test de soledad', M + 'test-de-soledad/')],
    'salud_fisica': [('Calculadora de IMC', L + 'calculadora-imc/'), ('Calculadora de calorías', L + 'calculadora-calorias/'), ('Calculadora de agua al día', L + 'calculadora-agua/')],
    'alimentacion': [('Calculadora de calorías', L + 'calculadora-calorias/'), ('Calculadora de IMC', L + 'calculadora-imc/'), ('Calculadora de agua al día', L + 'calculadora-agua/')],
    'deporte': [('Calculadora de calorías', L + 'calculadora-calorias/'), ('Calculadora de IMC', L + 'calculadora-imc/'), ('Calculadora de agua al día', L + 'calculadora-agua/')],
    'aventura': [('Calculadora de días entre fechas', L + 'calculadora-dias-entre-fechas/'), ('Calculadora de calorías', L + 'calculadora-calorias/')],
    'aprendizaje': [('Cursos de AURZANE LEARN', LE + 'cursos.html'), ('Test de autoeficacia', M + 'test-de-autoeficacia/'), ('Biblioteca de libros', 'https://aurzane.com/biblioteca/')],
    'aprendizaje-adultos': [('Cursos de AURZANE LEARN', LE + 'cursos.html'), ('Biblioteca de libros', 'https://aurzane.com/biblioteca/'), ('Test de autoeficacia', M + 'test-de-autoeficacia/')],
    'aprendizaje-informal': [('Cursos de AURZANE LEARN', LE + 'cursos.html'), ('Biblioteca de libros', 'https://aurzane.com/biblioteca/'), ('Research Hub', 'https://aurzane.com/research.html')],
    'metodos-estudio': [('Cursos de AURZANE LEARN', LE + 'cursos.html'), ('Calculadora de nota de la PAU', N + 'calculadora-nota-pau/'), ('Test de TDAH en adultos', M + 'test-de-tdah/')],
    'motivacion-adultos': [('Test de autoeficacia', M + 'test-de-autoeficacia/'), ('Test de burnout', M + 'test-de-burnout/'), ('Cursos de AURZANE LEARN', LE + 'cursos.html')],
    'productividad': [('Test de TDAH en adultos', M + 'test-de-tdah/'), ('Test de burnout', M + 'test-de-burnout/'), ('Calculadora de porcentajes', L + 'calculadora-porcentajes/')],
    'dominio-experticia': [('Cursos de AURZANE LEARN', LE + 'cursos.html'), ('Test de autoeficacia', M + 'test-de-autoeficacia/'), ('Research Hub', 'https://aurzane.com/research.html')],
    'desarrollo-academico': [('Buscador de universidades', N + 'universidades/'), ('Calculadora de nota de la PAU', N + 'calculadora-nota-pau/'), ('Orientación vocacional', 'https://ovp.aurzane.com/')],
    'educacion': [('Buscador de universidades', N + 'universidades/'), ('Cursos de AURZANE LEARN', LE + 'cursos.html'), ('Biblioteca de libros', 'https://aurzane.com/biblioteca/')],
    'ensenanza-efectiva': [('Cursos de AURZANE LEARN', LE + 'cursos.html'), ('Biblioteca de libros', 'https://aurzane.com/biblioteca/'), ('Research Hub', 'https://aurzane.com/research.html')],
    'tecnologia-educativa': [('Cursos de AURZANE LEARN', LE + 'cursos.html'), ('Research Hub', 'https://aurzane.com/research.html'), ('Calculadoras para insertar en tu web', 'https://aurzane.com/insertar/')],
    'credenciales-certificaciones': [('Buscador de universidades', N + 'universidades/'), ('Cursos de AURZANE LEARN', LE + 'cursos.html'), ('Calculadora de sueldo neto', B + 'calculadora-sueldo-neto/')],
    'eleccion-carrera': [('Orientación vocacional', 'https://ovp.aurzane.com/'), ('Buscador de universidades', N + 'universidades/'), ('Calculadora de nota de la PAU', N + 'calculadora-nota-pau/'), ('Test de personalidad', M + 'test-de-personalidad/')],
    'orientacion': [('Orientación vocacional', 'https://ovp.aurzane.com/'), ('Test de personalidad', M + 'test-de-personalidad/'), ('Buscador de universidades', N + 'universidades/')],
    'alianzas-institucionales': [('Buscador de universidades', N + 'universidades/'), ('Research Hub', 'https://aurzane.com/research.html')],
    'inteligencia_artificial': [('Research Hub', 'https://aurzane.com/research.html'), ('Cursos de AURZANE LEARN', LE + 'cursos.html')],
    'accesibilidad': [('Research Hub', 'https://aurzane.com/research.html'), ('Calculadoras para insertar en tu web', 'https://aurzane.com/insertar/')],
    'bienes-raices': [('Calculadora de hipoteca', B + 'calculadora-hipoteca/'), ('Calculadora de reforma', B + 'calculadora-reforma/'), ('Calculadora de interés compuesto', L + 'calculadora-interes-compuesto/')],
    'economia-inmobiliaria': [('Calculadora de hipoteca', B + 'calculadora-hipoteca/'), ('Calculadora de interés compuesto', L + 'calculadora-interes-compuesto/'), ('Calculadora de sueldo neto', B + 'calculadora-sueldo-neto/')],
    'construccion-sostenible': [('Calculadora de reforma', B + 'calculadora-reforma/'), ('Calculadora de hipoteca', B + 'calculadora-hipoteca/')],
    'infraestructura-fisica': [('Calculadora de reforma', B + 'calculadora-reforma/'), ('Biblioteca de BUILD', B + 'build-biblioteca.html')],
    'patrimonio-arquitectonico': [('Biblioteca de BUILD', B + 'build-biblioteca.html'), ('Calculadora de reforma', B + 'calculadora-reforma/')],
    'urbanismo': [('Calculadora de hipoteca', B + 'calculadora-hipoteca/'), ('Biblioteca de BUILD', B + 'build-biblioteca.html')],
}
VACIAS = {'de', 'la', 'el', 'y', 'en', 'los', 'las', 'del', 'para', 'con', 'por', 'un', 'una', 'que', 'a', 'o', 'al', 'su', 'sus', 'es', 'como', 'mas', 'se'}


def norm(s):
    s = unicodedata.normalize('NFKD', s.lower()); s = ''.join(c for c in s if not unicodedata.combining(c))
    return {w for w in re.findall(r'[a-z]{3,}', s) if w not in VACIAS}


def raiz(w): return w[:6]


def meta(t, pat):
    m = re.search(pat, t); return re.sub(r'\s+[—–]\s+', ', ', html.unescape(m.group(1)).strip()) if m else ''


# artículos publicados
arts = []
for f in glob.glob(os.path.join(pub, 'articulos', '*', 'index.html')):
    t = open(f, encoding='utf-8', errors='ignore').read()
    if re.search(r'name="robots"[^>]+noindex', t): continue
    slug = os.path.basename(os.path.dirname(f))
    tit = meta(t, r'<h1 class="art-title">([^<]+)') or meta(t, r'<title>([^<|]+)')
    tags = re.findall(r'<span>([^<]{2,40})</span>', (re.search(r'class="art-tags">([\s\S]*?)</div>', t) or [None, ''])[1])
    arts.append({'url': f'https://aurzane.com/articulos/{slug}/', 'tit': tit, 'desc': meta(t, r'<meta name="description" content="([^"]*)"'),
                 'img': meta(t, r'<meta property="og:image" content="([^"]*)"'), 'sec': meta(t, r'<span class="art-eyebrow">([^<]+)'),
                 'k': {raiz(w) for w in norm(' '.join(tags) + ' ' + tit)}, 'kt': {raiz(w) for w in norm(' '.join(tags))}})
n = 0
for f in sorted(glob.glob(os.path.join(pub, 'temas', '*', 'index.html'))):
    slug = os.path.basename(os.path.dirname(f))
    t0 = open(f, encoding='utf-8').read()
    t = re.sub(re.escape(INI) + r'[\s\S]*?' + re.escape(FIN), '', t0)
    nombre = meta(t, r'<h1[^>]*>([^<]+)') or slug.replace('-', ' ').replace('_', ' ')
    ya = set(re.findall(r'href="(https://aurzane\.com/articulos/[^"]+)"', t))
    clave = {raiz(w) for w in norm(slug.replace('-', ' ').replace('_', ' ') + ' ' + nombre)}
    for a in arts:
        if a['url'] in ya: clave |= a['kt']
    # parecido por etiquetas (lo fiable); el título solo suma si ya comparte alguna etiqueta
    cand = sorted(((3 * len(a['kt'] & clave) + len(a['k'] & {raiz(w) for w in norm(nombre)}), a) for a in arts if a['url'] not in ya and a['kt'] & clave), key=lambda z: -z[0])
    elegidos = [a for s, a in cand if s >= 3][:6]
    usadas = {u.split('?')[0] for u in re.findall(r'(?:src|--foto:url\(&quot;)"?([^"&)]+)', t)}
    tarjetas = ''
    for a in elegidos:
        img = ''
        if a['img'] and a['img'].split('?')[0] not in usadas:
            usadas.add(a['img'].split('?')[0]); img = f'<img class="az-ifoto" src="{E(a["img"])}" alt="" loading="lazy">'
        tarjetas += (f'<a class="tema-card" href="{a["url"]}">{img}<div class="tema-card-body"><span class="cat">{E(a["sec"])}</span>'
                     f'<h3>{E(a["tit"])}</h3><p>{E(a["desc"][:170])}</p></div></a>')
    her = [(x, u) for x, u in H.get(slug, [])]
    if not tarjetas and not her: continue
    bloque = (INI + f'\n<h2 class="mundo-titulo">Más lecturas sobre {E(nombre)}</h2>'
              + (f'<div class="tema-grid">{tarjetas}</div>' if tarjetas else '')
              + (f'<h2 class="mundo-titulo">Herramientas de AURZANE para este tema</h2><div class="az-tema-herr">' + ''.join(
                  f'<a href="{u}">{E(x)}</a>' for x, u in her) + '</div>' if her else '') + FIN)
    if '<div class="tema-cta">' in t: t = t.replace('<div class="tema-cta">', bloque + '\n<div class="tema-cta">', 1)
    else: t = t.replace('</main>', bloque + '\n</main>', 1)
    if '.az-tema-herr' not in t:
        t = t.replace('</head>', '<style>.az-tema-herr{display:flex;flex-wrap:wrap;gap:10px;margin:10px 0 28px}.az-tema-herr a{display:inline-flex;align-items:center;min-height:40px;'
                      'padding:8px 16px;border-radius:99px;border:1px solid var(--gold,#2F7A55);color:inherit;text-decoration:none;font-weight:600;'
                      'background:color-mix(in srgb,var(--gold,#2F7A55) 10%,transparent)}.az-tema-herr a:hover{text-decoration:underline;text-underline-offset:3px}</style></head>', 1)
    if t != t0:
        c = os.path.join(base, 'aurzane.com', 'eliminar', 'temas-' + hoy, slug, 'index.html')
        if not os.path.exists(c): os.makedirs(os.path.dirname(c), exist_ok=True); shutil.copy2(f, c)
        open(f + '.tmp', 'w', encoding='utf-8').write(t); os.replace(f + '.tmp', f); n += 1
print('Temas enriquecidos:', n, 'de', len(glob.glob(os.path.join(pub, 'temas', '*', 'index.html'))), '· artículos disponibles:', len(arts))
