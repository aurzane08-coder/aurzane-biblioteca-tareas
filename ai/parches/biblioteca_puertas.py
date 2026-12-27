"""Biblioteca: cuatro puertas claras arriba (27/12/2026, petición de Adrian).
La portada de aurzane.com/biblioteca/ mezclaba libros gratis y de pago, y las lecturas escolares y las guías en inglés no se
encontraban desde aquí. Ahora, debajo del título, cuatro tarjetas con foto real:
  - Libros gratis (se leen aquí)        -> #d=aqui (filtro «Disponibilidad»)
  - Libros de pago (ficha y dónde comprarlo) -> #d=ficha y la tienda /libros/
  - Lecturas escolares                   -> /biblioteca/lecturas/
  - In English (reading guides)          -> /en/reading-guides/
Las cifras se cuentan en el servidor y se redondean hacia abajo (700+). También se aclaran las etiquetas del filtro.
Repetible: el bloque marcado se cambia entero. Copia previa en aurzane.com/eliminar/biblioteca-FECHA/."""
import os, sys, re, json, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
pub = os.path.join(base, 'aurzane.com', 'public_html'); bib = os.path.join(pub, 'biblioteca')


def guardar(ruta, nuevo):
    viejo = open(ruta, encoding='utf-8').read()
    if viejo == nuevo: return False
    copia = os.path.join(base, 'aurzane.com', 'eliminar', 'biblioteca-' + hoy, os.path.basename(ruta))
    if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(ruta, copia)
    open(ruta + '.tmp', 'w', encoding='utf-8').write(nuevo); os.replace(ruta + '.tmp', ruta); return True


def abajo(n):
    if not n: return 'Muchos'
    for paso in (1000, 100, 10):
        if n >= paso: return f'{n // paso * paso}+'
    return str(n)


cat = open(os.path.join(bib, 'catalogo.js'), encoding='utf-8').read()
n_pdf = len(re.findall(r'"tipo"\s*:\s*"pdf"', cat)); n_ref = len(re.findall(r'"tipo"\s*:\s*"referencia"', cat))
tienda = os.path.join(pub, 'libros'); n_tienda = len([d for d in os.listdir(tienda) if os.path.isdir(os.path.join(tienda, d))]) if os.path.isdir(tienda) else 0
lec = os.path.join(bib, 'lecturas'); n_lec = len([d for d in os.listdir(lec) if os.path.isdir(os.path.join(lec, d))]) if os.path.isdir(lec) else 0
en = os.path.join(pub, 'en', 'reading-guides'); n_en = len([d for d in os.listdir(en) if os.path.isdir(os.path.join(en, d))]) if os.path.isdir(en) else 0
print('cifras:', n_pdf, n_ref, n_tienda, n_lec, n_en)

U = 'https://images.unsplash.com/'
P = [  # (título, texto, enlace, botón, foto, autor, colores)
    ('Libros gratis', f'{abajo(n_pdf)} libros abiertos y legales que se leen completos aquí, sin registrarte.', '#d=aqui', 'Leer gratis',
     'photo-1524995997946-a1c2e315a42f', 'Susan Q Yin', ('#A9C6F5', '#2457B0')),
    ('Libros de pago', f'{abajo(n_ref + n_tienda)} libros actuales: te contamos de qué tratan, para quién son y dónde conseguirlos.', '#d=ficha', 'Ver recomendados',
     'photo-1680437523206-5d13fe676d0d', 'Paul Lichtblau', ('#F2D06B', '#7A5B00')),
    ('Lecturas escolares', f'{abajo(n_lec)} guías de las lecturas del colegio y del instituto: resumen, personajes y preguntas de examen.', '/biblioteca/lecturas/', 'Ver lecturas',
     'photo-1503676260728-1c00da094a0b', 'Element5 Digital', ('#C9B2F7', '#6A41C4')),
    ('In English', f'{abajo(n_en)} reading guides in English: summaries, characters, themes and exam questions.', '/en/reading-guides/', 'Read in English',
     'photo-1434030216411-0b793f4b4173', 'Unseen Studio', ('#F5A05A', '#A84B0C')),
]
tarjetas = ''.join(
    f'<a class="pta" href="{h}" style="--t:{c[0]};--t2:{c[1]}"><span class="pta-f" style="background-image:linear-gradient(180deg,rgba(15,36,29,.05),rgba(15,36,29,.55)),url(\'{U}{f}?q=80&w=900&auto=format&fit=crop\')"></span>'
    f'<span class="pta-c"><b>{t}</b><span>{x}</span><em>{bt}</em><small>Foto: {a} / Unsplash</small></span></a>'
    for t, x, h, bt, f, a, c in P)
BLOQUE = f'<!--puertas:inicio--><section class="wrap puertas" aria-label="Secciones de la biblioteca">{tarjetas}</section><!--puertas:fin-->'
CSS = ('/*puertas:inicio*/.puertas{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px;margin:22px auto 6px}'
       '@media(max-width:980px){.puertas{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:520px){.puertas{grid-template-columns:1fr}}'
       '.pta{display:flex;flex-direction:column;border-radius:16px;overflow:hidden;text-decoration:none!important;color:inherit;'
       'background:color-mix(in srgb,var(--t) 14%,var(--navy-2,#fff));border-top:5px solid var(--t2);transition:transform .15s}'
       '.pta:is(:hover,:focus-visible){transform:translateY(-2px)}.pta:focus-visible{outline:3px solid var(--t2);outline-offset:2px}'
       '.pta-f{display:block;height:130px;background-size:cover;background-position:center}'
       '.pta-c{display:flex;flex-direction:column;gap:6px;padding:14px 16px 12px}.pta-c b{font-size:1.15rem;color:var(--t2)}'
       '.pta-c>span{font-size:.9rem;line-height:1.5}.pta-c em{font-style:normal;font-weight:700;color:var(--t2)}.pta-c em::after{content:" \\2192"}'
       '.pta-c small{font-size:.68rem;opacity:.65}'
       'html.az-oscuro .pta-c :is(b,em),[data-tema=oscuro] .pta-c :is(b,em){color:color-mix(in srgb,var(--t) 75%,#fff)}/*puertas:fin*/')

idx = os.path.join(bib, 'index.html'); t = open(idx, encoding='utf-8').read()
t = re.sub(r'[ \t]*<!--puertas:inicio-->.*?<!--puertas:fin-->\n', '', t, flags=re.S)
t = t.replace('<h1>La biblioteca abierta de psicología en español</h1>', '<h1>Biblioteca AURZANE</h1>')
t = t.replace('<p class="lead">Manuales, guías, clásicos y relatos de vida para entender la mente y cuidarla. Los libros abiertos se leen completos aquí mismo, y de los libros actuales te contamos de qué tratan y dónde conseguirlos.</p>',
              '<p class="lead">Libros gratis que se leen completos aquí, libros actuales recomendados para comprar, guías de lecturas escolares y lecturas en inglés. Manuales, clásicos, relatos de vida y libros para entender la mente y cuidarla.</p>')
t = t.replace('    <div id="estantes"></div>', '    ' + BLOQUE + '\n    <div id="estantes"></div>', 1)
t = re.sub(r'biblioteca\.css\?v=[^"]*', 'biblioteca.css?v=' + hoy + 'p', t); t = re.sub(r'biblioteca\.js\?v=[^"]*', 'biblioteca.js?v=' + hoy + 'p', t)
print('index.html:', guardar(idx, t), 'puertas' in t)

css = os.path.join(bib, 'biblioteca.css'); c = open(css, encoding='utf-8').read()
c = re.sub(r'/\*puertas:inicio\*/.*?/\*puertas:fin\*/\n?', '', c, flags=re.S)
print('biblioteca.css:', guardar(css, c.rstrip() + '\n' + CSS + '\n'))

js = os.path.join(bib, 'biblioteca.js'); j = open(js, encoding='utf-8').read()
j2 = j.replace("txt: 'Para leer aquí'", "txt: 'Gratis: se leen aquí'").replace("txt: 'Fichas de referencia'", "txt: 'De pago: ficha y dónde comprarlo'")
j2 = j2.replace("grupo('d', 'Disponibilidad'", "grupo('d', 'Gratis o de pago'")
print('biblioteca.js:', guardar(js, j2))
