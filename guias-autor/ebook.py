"""Ebooks de AURZANE (30/11/2026): reúnen varias guías de autor en un solo libro, con la misma plantilla de marca.
Configuración: guias-autor/ebooks/<nombre>.json (título, introducción, partes → textos de guias-autor/textos, conclusión, fuentes).
Salida en guias-autor/salida/ebooks/: <slug>.pdf (A4, para venta directa), <slug>.epub (Amazon KDP, Google Play Libros, Apple Books)
y <slug>-portada.jpg (portada para las tiendas). Uso: python3 guias-autor/ebook.py [nombre ...] (vacío = todos)."""
import html, json, os, re, sys, subprocess
import generar as G

AQUI = G.AQUI
SAL = os.path.join(G.SAL, 'ebooks')
ROMANOS = ['I', 'II', 'III', 'IV', 'V', 'VI']
AUTOR = {'nombre': 'Adrián Sánchez Samaniego', 'rol': 'Psicólogo clínico'}

# paleta propia de los ebooks de cuidadores: verde azulado sereno; solo paisajes (a Adrian no le gustan los retratos)
G.TEMAS.setdefault('cuidadores', {'acento': '#2F7A6E', 'tinta': '#10292A', 'claro': '#E3F1EE', 'pizarra': '#46605B',
                                  'portada': ['calma', 'esperanza'], 'pausas': ['calma', 'esperanza', 'meditacion'],
                                  'frases': ['bondad', 'paciencia', 'amor']})
G.TEMA_NOMBRE.setdefault('cuidadores', 'personas cuidadoras')

CSS_EXTRA = '''
.parte{background:var(--papel)}
.parte .foto{position:absolute;left:0;right:0;top:0;height:150mm;background-size:cover;background-position:center}
.parte .credito{position:absolute;right:6mm;top:143mm;color:rgba(255,255,255,.8);font-size:6pt}
.parte .texto{position:absolute;left:22mm;right:22mm;top:166mm}
.parte .num{font:700 10pt 'Manrope',sans-serif;color:var(--violeta);letter-spacing:.04em}
.parte h2{font-size:34pt;line-height:1.05;margin:3mm 0 6mm;max-width:150mm}
.parte .entrada{font-size:13pt;line-height:1.5;color:var(--pizarra);max-width:150mm;text-align:left}
.parte .senales{font-family:'Manrope',sans-serif;margin-top:8mm;padding-top:5mm;border-top:1px solid var(--linea)}
.parte .senales b{display:block;font-size:8.5pt;color:var(--gris);margin-bottom:2mm}
.parte .senales li{font-size:10pt;margin-bottom:1.5mm;text-align:left}
.indice .parte-i{font:700 9pt 'Manrope',sans-serif;color:var(--violeta);margin:6mm 0 2mm;list-style:none}
'''


def frase(tit):
    """«Técnicas Cognitivas y de Manejo» → «Técnicas cognitivas y de manejo» (mayúscula solo al inicio, como se escribe en español).
    Se respetan siglas, palabras con números y lo que va entre paréntesis (nombres propios de escalas y autores)."""
    out, par = [], 0
    for i, w in enumerate(tit.split(' ')):
        if i and not par and re.fullmatch(r'[A-ZÁÉÍÓÚÑ][a-záéíóúüñ]+[,:]?', w): w = w.lower()
        par += w.count('(') - w.count(')')
        out.append(w)
    r = ' '.join(out)
    return r[:1].upper() + r[1:]


def libro(cfg):
    g = {'slug': cfg['slug'], 'titulo': cfg['titulo'], 'subtitulo': cfg.get('subtitulo'), 'tema': cfg['tema'], 'tipo': cfg.get('tipo', 'Ebook')}
    partes = []
    for p in cfg['partes']:
        x = json.load(open(os.path.join(AQUI, 'textos', p['guia'] + '.json'), encoding='utf-8'))
        if x.get('capitulos'):
            caps = [{'titulo': cfg.get('renombrar', {}).get(c['titulo'], c['titulo']), 'html': c['html'], 'orig': c['titulo']} for c in x['capitulos']]
        else:   # compendio: un solo HTML, se parte en capítulos por cada <h2>
            caps = []
            for trozo in re.split(r'(?=<h2[\s>])', x['html'].replace('\uec02', '')):
                m = re.match(r'<h2[^>]*>(.*?)</h2>', trozo, re.S)
                if not m:
                    if re.sub(r'<[^>]+>|\s', '', trozo) and caps: caps[-1]['html'] += trozo
                    continue
                tit = re.sub(r'<[^>]+>', '', m.group(1)).strip()
                tit = re.sub(r'^\d+(\.\d+)*\.?\s*', '', tit)
                tit = re.sub(r'^(Bloque|Módulo)( de Intervención)?\s+[IVX\d]+\s*:\s*', '', tit, flags=re.I).strip()
                caps.append({'titulo': frase(tit), 'html': trozo[m.end():], 'orig': tit})
        partes.append(dict(p, caps=caps, autor=x.get('autor') or AUTOR))
    a = partes[0]['autor']; fecha = cfg['fecha']; anio = fecha[:4]
    e = G.estilo(g); usadas = G.USADAS.setdefault('todas', set()); fus = set()
    po = {}
    po['foto'], po['credito'] = G._fotos(e['portada'] + ['esperanza', 'calma'], g['slug'], usadas, solo_paisaje=True)
    for i, p in enumerate(partes):
        p['foto'], p['credito'] = G._fotos(e['pausas'] + ['calma'], g['slug'] + 'parte' + str(i), usadas, solo_paisaje=True)
        f = G._frase(e['frases'], g['slug'] + str(i), fus)
        p['pausa'] = None
        if f:
            ft, fc = G._fotos(e['pausas'] + ['calma', 'esperanza'], g['slug'] + 'pausa' + str(i), usadas, solo_paisaje=True)
            p['pausa'] = {'foto': ft, 'credito': fc, 'frase': f['texto'], 'autor_frase': f['autor'] + (f' ({f["vida"]})' if f.get('vida') else '')}
    velo, luz, medio = G.colores_foto(po['foto'])
    css = open(os.path.join(AQUI, 'plantilla.css'), encoding='utf-8').read() + CSS_EXTRA
    css = css.replace('--tinta:#1F1B33', '--tinta:' + e['tinta']).replace('--violeta:#6A55C2', '--violeta:' + e['acento']) \
             .replace('--lavanda:#EEEAFB', '--lavanda:' + e['claro']).replace('--pizarra:#4A5878', '--pizarra:' + e['pizarra'])
    css = css.replace('--papel:#FFFFFF', f'--papel:#FFFFFF;--portada:{velo};--luz:{luz};--medio:{medio}')
    css = css.replace('var(--pie, "")', json.dumps(f'{a["nombre"]}, {a.get("rol", "").lower()}  ·  {cfg["titulo"]}  ·  AURZANE', ensure_ascii=False))
    css = G.sin_color_mix(css)
    t = G.t
    _n = a['nombre'].split()
    cita = f'{" ".join(_n[1:])}, {_n[0][0]}. ({anio}). {cfg["titulo"]}: {cfg.get("subtitulo", "")}. AURZANE.'
    creditos = sorted({x for x in [po['credito']] + [p['credito'] for p in partes] + [(p['pausa'] or {}).get('credito') for p in partes] if x})
    h = [f'<!doctype html><html lang="es"><head><meta charset="utf-8"><title>{t(cfg["titulo"], False)}</title>',
         '<link href="https://fonts.googleapis.com/css2?family=Unbounded:wght@500;600;700&family=Newsreader:ital,opsz,wght@0,6..72,400..700;1,6..72,400..600&family=Manrope:wght@400;500;600;700;800&display=swap" rel="stylesheet">',
         f'<style>{css}</style></head><body>']
    h.append(f'<section class="completa portada"><div class="foto" style="background-image:url(\'{html.escape(po["foto"])}\')"></div><div class="velo"></div>'
             f'<div class="arriba"><span class="marca">AURZANE</span><span class="coleccion">Colección de guías</span></div>'
             f'<div class="bloque"><span class="tipo">{t(cfg.get("etiqueta", "Guía práctica"), False)}</span><h1>{t(cfg["titulo"], False)}</h1>'
             f'<p class="sub">{t(cfg.get("subtitulo"), False)}</p>'
             f'<div class="autor"><div><strong>{t(a["nombre"])}</strong>{t(a.get("rol", ""))}</div><div>{G.fecha_larga(fecha)}</div></div></div>'
             + (f'<div class="credito">Foto: {t(po["credito"])}</div>' if po.get('credito') else '') + '</section>')
    h.append('<section class="hoja limpia"><div class="creditos">'
             f'<p class="der">© {anio} {t(a["nombre"])} y AURZANE. Todos los derechos reservados.</p>'
             '<p>Queda prohibida la reproducción total o parcial de este libro, por cualquier medio, sin permiso escrito del autor. Se permite citar fragmentos breves indicando la fuente.</p>'
             f'<h4>Cómo citar este libro</h4><p>{t(cita)}</p>'
             '<h4>Aviso importante</h4><p>Este libro es informativo y educativo. No sustituye una evaluación, un diagnóstico ni un tratamiento profesional. '
             'Si estás pasando un mal momento, habla con un profesional de la salud. En España, si tienes pensamientos de hacerte daño, llama al 024 (gratuito, 24 horas); ante una emergencia, al 112.</p>'
             f'<h4>Edición</h4><p>Primera edición: {G.fecha_larga(fecha)}. Escrito y revisado por {t(a["nombre"])}, {t(a.get("rol", "").lower())}.<br>Fotografías: {t(", ".join(creditos) or "AURZANE")}.</p>'
             '<p>AURZANE · aurzane.com · hola@aurzane.com</p></div></section>')
    ind = ['<li class="extra"><span>·</span>Introducción</li>']; k = 0
    for i, p in enumerate(partes):
        ind.append(f'<li class="parte-i">Parte {ROMANOS[i]}. {t(p["titulo"], False)}</li>')
        for c in p['caps']:
            k += 1; ind.append(f'<li><span>{k:02d}</span>{t(c["titulo"], False)}</li>')
    ind += (['<li class="extra"><span>·</span>Para llevarte</li>'] if cfg.get('conclusion') else []) + ['<li class="extra"><span>·</span>Fuentes</li>']
    h.append('<section class="hoja limpia indice"><h2>Contenido</h2><ol>' + ''.join(ind) + '</ol></section>')
    h.append('<section class="hoja intro"><div class="eti">Introducción</div><h2>Antes de empezar</h2>' + ''.join(f'<p>{t(x)}</p>' for x in cfg['introduccion']) + '</section>')
    k = 0
    for i, p in enumerate(partes):
        h.append(f'<section class="completa parte"><div class="foto" style="background-image:url(\'{html.escape(p["foto"])}\')"></div>'
                 + (f'<div class="credito">Foto: {t(p["credito"])}</div>' if p.get('credito') else '')
                 + f'<div class="texto"><div class="num">Parte {ROMANOS[i]}</div><h2>{t(p["titulo"], False)}</h2><p class="entrada">{t(p["entrada"])}</p>'
                 + ('<div class="senales"><b>Esta parte es para ti si…</b><ul>' + ''.join(f'<li>{t(s)}</li>' for s in p.get('senales') or []) + '</ul></div>' if p.get('senales') else '')
                 + '</div></section>')
        for j, c in enumerate(p['caps'], 1):
            k += 1
            cuerpo = G.partir_html(re.sub(r'<h[1-6][^>]*>\s*</h[1-6]>', '', c['html']))
            ayuda = G.AYUDA if c['orig'].startswith('Cuándo pedir ayuda') and i == len(partes) - 1 else ''
            clase = ' mitos-cap' if c['orig'].startswith('Mitos') else ''
            h.append(f'<section class="cap{clase}"><div class="num">{k:02d}</div><h2>{t(c["titulo"], False)}</h2>' + cuerpo + ayuda + '</section>')
            if j == 3 and p.get('pausa'): h.append(G.pausa(p['pausa']))
    if not any(c['orig'].startswith('Cuándo pedir ayuda') for c in partes[-1]['caps']):
        h.append('<section class="cap"><h2>Si lo necesitas ahora</h2>' + G.AYUDA + '</section>')
    if cfg.get('conclusion'):
        h.append('<section class="cap"><h2>Para llevarte</h2><ul class="llevar">' + ''.join(f'<li>{t(x)}</li>' for x in cfg['conclusion']) + '</ul></section>')
    cfg['fuentes'] = cfg.get('fuentes') or list(dict.fromkeys(x for p in cfg['partes'] for x in G.FUENTES.get(p.get('tema', ''), [])))
    h.append('<section class="cap fuentes"><h2>Fuentes</h2><ol>' + ''.join(f'<li>{t(x)}</li>' for x in cfg['fuentes']) + '</ol></section>')
    h.append(f'<section class="completa contra"><div class="franja"></div><div class="dentro"><p class="resumen">{t(cfg["contra"], False)}</p>'
             '<div class="marca">AURZANE</div><div class="web">Psicología, aprendizaje y bienestar con base científica · aurzane.com</div></div></section>')
    h.append('</body></html>')
    return '\n'.join(h), partes, a


def epub(cfg, partes, a, portada_jpg):
    """EPUB limpio (sin la maquetación A4): texto refluible para lectores y tiendas."""
    lim = lambda s: re.sub(r'­', '', s)
    md = [f'<h1>Antes de empezar</h1>' + ''.join(f'<p>{html.escape(x)}</p>' for x in cfg['introduccion'])]
    for i, p in enumerate(partes):
        md.append(f'<h1>Parte {ROMANOS[i]}. {html.escape(p["titulo"])}</h1><p><em>{html.escape(p["entrada"])}</em></p>'
                  + ('<ul>' + ''.join(f'<li>{html.escape(s)}</li>' for s in p.get('senales') or []) + '</ul>'))
        for c in p['caps']:
            cuerpo = re.sub(r'<h[1-6][^>]*>\s*</h[1-6]>', '', c['html'])
            cuerpo = re.sub(r'<h([1-3])', r'<h4', cuerpo).replace('</h1>', '</h4>').replace('</h2>', '</h4>').replace('</h3>', '</h4>')
            if c['orig'].startswith('Cuándo pedir ayuda') and i == len(partes) - 1:
                cuerpo += lim(G.AYUDA)
            md.append(f'<h2>{html.escape(c["titulo"])}</h2>' + cuerpo)
    if not any(c['orig'].startswith('Cuándo pedir ayuda') for c in partes[-1]['caps']): md.append('<h1>Si lo necesitas ahora</h1>' + lim(G.AYUDA))
    if cfg.get('conclusion'): md.append('<h1>Para llevarte</h1><ul>' + ''.join(f'<li>{html.escape(x)}</li>' for x in cfg['conclusion']) + '</ul>')
    md.append('<h1>Fuentes</h1><ol>' + ''.join(f'<li>{html.escape(x)}</li>' for x in cfg['fuentes']) + '</ol>')
    anio = cfg['fecha'][:4]
    md.append(f'<h1>Derechos</h1><p>© {anio} {html.escape(a["nombre"])} y AURZANE. Todos los derechos reservados. Queda prohibida la reproducción total o parcial de este libro sin permiso escrito del autor.</p>'
              '<p>Este libro es informativo y educativo. No sustituye una evaluación, un diagnóstico ni un tratamiento profesional.</p><p>AURZANE · aurzane.com</p>')
    cuerpo = os.path.join(SAL, cfg['slug'] + '-epub.html')
    open(cuerpo, 'w', encoding='utf-8').write('<!doctype html><html lang="es"><head><meta charset="utf-8"><title>' + html.escape(cfg['titulo']) + '</title></head><body>' + '\n'.join(md) + '</body></html>')
    css = os.path.join(SAL, 'epub.css')
    open(css, 'w', encoding='utf-8').write('body{font-family:serif;line-height:1.5}h1,h2{font-family:sans-serif;line-height:1.2}h1{margin-top:2em}'
                                          'h4{font-family:sans-serif;margin:1.4em 0 .4em}p{text-align:justify;margin:0 0 .8em}'
                                          '.ayuda{border:2px solid #2F7A6E;padding:1em;margin:1.5em 0}.ayuda td{padding:.2em .6em .2em 0;vertical-align:top}')
    meta = os.path.join(SAL, cfg['slug'] + '-meta.yaml')
    open(meta, 'w', encoding='utf-8').write(json.dumps({'title': cfg['titulo'], 'subtitle': cfg.get('subtitulo', ''), 'creator': [{'role': 'author', 'text': a['nombre']}],
                                                        'publisher': 'AURZANE', 'lang': 'es-ES', 'date': cfg['fecha'], 'rights': f'© {anio} {a["nombre"]} y AURZANE. Todos los derechos reservados.',
                                                        'description': cfg['contra']}, ensure_ascii=False))
    out = os.path.join(SAL, cfg['slug'] + '.epub')
    subprocess.run(['pandoc', cuerpo, '-f', 'html', '-o', out, '--toc', '--toc-depth=2', '--split-level=2', f'--css={css}',
                    f'--epub-cover-image={portada_jpg}', f'--metadata-file={meta}'], check=True)
    for f in (cuerpo, css, meta): os.remove(f)
    return out


def main(nombres):
    os.makedirs(SAL, exist_ok=True)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        nav = pw.chromium.launch(); pag = nav.new_page()
        for n in nombres:
            cfg = json.load(open(os.path.join(AQUI, 'ebooks', n + '.json'), encoding='utf-8'))
            doc, partes, a = libro(cfg)
            f = os.path.join(SAL, cfg['slug'] + '.html'); open(f, 'w', encoding='utf-8').write(doc)
            pag.goto('file://' + f, wait_until='networkidle'); pag.evaluate('document.fonts.ready')
            pdf = os.path.join(SAL, cfg['slug'] + '.pdf')
            pag.pdf(path=pdf, format='A4', print_background=True, prefer_css_page_size=True)
            # portada para las tiendas: primera página a 2560 px de alto
            base = os.path.join(SAL, cfg['slug'] + '-portada')
            subprocess.run(['pdftoppm', '-f', '1', '-l', '1', '-scale-to-y', '2560', '-scale-to-x', '-1', '-jpeg', '-jpegopt', 'quality=92', '-singlefile', pdf, base], check=True)
            ep = epub(cfg, partes, a, base + '.jpg')
            os.system(f'pdftoppm -r 40 -png "{pdf}" "{os.path.join(SAL, cfg["slug"])}"')
            print('Ebook:', pdf, os.path.getsize(pdf) // 1024, 'KB ·', ep, os.path.getsize(ep) // 1024, 'KB')
        nav.close()


if __name__ == '__main__':
    args = [x for x in sys.argv[1:] if not x.startswith('--')]
    main(args or [f[:-5] for f in sorted(os.listdir(os.path.join(AQUI, 'ebooks'))) if f.endswith('.json')])
