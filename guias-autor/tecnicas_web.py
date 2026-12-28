"""Técnicas clínicas para profesionales en la web (14/12/2026): mind.aurzane.com/tecnicas-clinicas/ y una página por grupo.
El texto está escrito de nuevo para la web (guias-autor/tecnicas_datos.py): organización propia por tipo de técnica, redacción
propia y la fuente original de quien propuso o validó cada técnica. No usa los compendios en Word de Adrián, que siguen
retenidos porque se hicieron a partir de manuales con derechos de autor. Antes de publicar pasa el revisor de guías.
Uso: python3 guias-autor/tecnicas_web.py  → guias-autor/web-tecnicas/"""
import html, json, os, re, sys, datetime
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import generar as G
import web as Wb
from revisar_cuaderno import revisar
from tecnicas_datos import GRUPOS

SAL = os.path.join(AQUI, 'web-tecnicas'); BASE = 'https://mind.aurzane.com/tecnicas-clinicas/'
e = Wb.e


def html_tecnica(t):
    return (f'<h3>{e(t["nombre"])}</h3><p>{e(t["que"])}</p>'
            '<h4>Cuándo se usa</h4><ul>' + ''.join(f'<li>{e(x)}</li>' for x in t['cuando']) + '</ul>'
            '<h4>Cómo se aplica</h4><ol>' + ''.join(f'<li>{e(x)}</li>' for x in t['pasos']) + '</ol>'
            f'<h4>A tener en cuenta</h4><p>{e(t["cuidado"])}</p>'
            f'<p class="tc-origen"><b>Fuente original:</b> {e(t["fuente"])}</p>')


CSS_EXTRA = '''
/* 28/12/2026: más ancho y cada parte de la técnica con su color (antes era texto plano) */
.tc-cap{max-width:980px!important}
.tc-cap .dentro h4{display:inline-flex;align-items:center;gap:6px;padding:5px 12px;border-radius:999px;font-size:.85rem;margin:20px 0 8px}
.tc-cap .dentro h4:nth-of-type(3n+1){background:#A9C6F5;color:#16356b}
.tc-cap .dentro h4:nth-of-type(3n+2){background:#F2D06B;color:#4d3900}
.tc-cap .dentro h4:nth-of-type(3n+3){background:#F5A05A;color:#5a2806}
.tc-cap .dentro h4+ul,.tc-cap .dentro h4+ol,.tc-cap .dentro h4+p{margin:0 0 6px;padding:12px 16px 12px 34px;border-radius:12px}
.tc-cap .dentro h4:nth-of-type(3n+1)+*{background:color-mix(in srgb,#A9C6F5 18%,transparent);border-left:4px solid #2457B0}
.tc-cap .dentro h4:nth-of-type(3n+2)+*{background:color-mix(in srgb,#F2D06B 20%,transparent);border-left:4px solid #7A5B00}
.tc-cap .dentro h4:nth-of-type(3n+3)+*{background:color-mix(in srgb,#F5A05A 18%,transparent);border-left:4px solid #A84B0C}
.tc-cap .dentro h4+p{padding-left:16px}
.tc-cap:nth-of-type(4n+1)>summary .n{background:#2457B0}.tc-cap:nth-of-type(4n+2)>summary .n{background:#7A5B00}
.tc-cap:nth-of-type(4n+3)>summary .n{background:#A84B0C}.tc-cap:nth-of-type(4n+4)>summary .n{background:#6A41C4}
.gw-idx{max-width:1320px}

.tc-aviso{max-width:760px;margin:22px auto 0;padding:16px 20px;border-radius:14px;background:var(--cl);border-left:5px solid var(--ac);font:500 .95rem/1.55 Manrope,sans-serif;color:var(--ti)}
.tc-cap{max-width:760px;margin:14px auto;border:1px solid color-mix(in srgb,var(--ac) 25%,transparent);border-radius:16px;overflow:hidden;background:color-mix(in srgb,var(--cl) 45%,transparent)}
.tc-cap>summary{cursor:pointer;list-style:none;display:flex;gap:16px;align-items:center;padding:16px 20px;font:500 1.35rem/1.25 Newsreader,serif;color:var(--ti)}
.tc-cap>summary::-webkit-details-marker{display:none}
.tc-cap>summary .n{flex:none;width:46px;height:46px;border-radius:50%;display:grid;place-items:center;background:var(--ac);color:#fff;font:800 1rem Manrope,sans-serif}
.tc-cap>summary .m{margin-left:auto;font:700 .8rem Manrope,sans-serif;color:var(--pz);white-space:nowrap}
.tc-cap[open]>summary{border-bottom:1px solid color-mix(in srgb,var(--ac) 20%,transparent)}
.tc-cap .dentro{padding:6px 22px 22px;font:400 .98rem/1.65 Manrope,sans-serif;color:var(--ti)}
.tc-cap .dentro ul,.tc-cap .dentro ol{padding-left:1.3em;margin:6px 0 10px}.tc-cap .dentro li{margin:4px 0}
.tc-cap h3{font:500 1.3rem/1.3 Newsreader,serif;margin:26px 0 8px;color:var(--ac)}
.tc-cap h4{font:800 .9rem Manrope,sans-serif;margin:18px 0 6px;color:var(--ti)}
.tc-cap table{width:100%;border-collapse:collapse;font-size:.95rem;margin:10px 0}.tc-cap td,.tc-cap th{border:1px solid color-mix(in srgb,var(--ac) 22%,transparent);padding:8px 10px;vertical-align:top;text-align:left}
.tc-origen{margin-top:14px;padding:10px 14px;border-radius:10px;background:var(--cl);font-size:.9rem;color:var(--pz)}
.tc-fuentes{max-width:760px;margin:26px auto;padding:0 2px}.tc-fuentes li{margin:6px 0;font-size:.95rem}
'''


def pagina(g, todos):
    foto, cred = g['_foto'], g['_cred']
    velo, luz, _ = G.colores_foto(foto)
    css = Wb.CSS % {"acento": "#3F6E8C", "tinta": "#13243A", "claro": "#E6EEF4", "pizarra": "#4A6075", "portada": velo, "luz": luz}
    url = BASE + g['slug'] + '/'
    ld = {'@context': 'https://schema.org', '@type': 'Article', 'headline': g['titulo'] + ': técnicas clínicas', 'description': g['entrada'][:158], 'image': foto, 'inLanguage': 'es',
          'author': {'@type': 'Person', 'name': 'Adrian Sánchez Samaniego', 'jobTitle': 'Psicólogo clínico'}, 'audience': {'@type': 'Audience', 'audienceType': 'Profesionales de la psicología'},
          'publisher': {'@type': 'Organization', 'name': 'AURZANE', 'url': 'https://aurzane.com/'}, 'mainEntityOfPage': url}
    h = [Wb.cabeza(g['titulo'], g['entrada'][:158], url, foto, f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>').replace('| AURZANE MIND', '| Técnicas clínicas · AURZANE MIND'),
         f'<main class="gw"><style>{css}{CSS_EXTRA}</style>',
         f'<section class="gw-hero" style="background-image:url(\'{e(foto)}\')"><div class="in"><span class="tipo">Técnicas clínicas · Para profesionales</span>'
         f'<h1>{e(g["titulo"])}</h1><p class="sub">{e(g["entrada"])}</p></div>' + (f'<span class="credito">Foto: {e(cred)}</span>' if cred else '') + '</section>',
         '<div class="gw-franja"><div class="in"><span class="ini">AS</span><span><b>Redactado por Adrian Sánchez Samaniego, psicólogo clínico</b>'
         '<small>Edición 2026 · <a href="https://aurzane.com/politica-editorial.html">Cómo revisamos el contenido</a></small></span></div></div>',
         '<div class="tc-aviso"><b>Material de consulta para profesionales de la psicología.</b> Resume técnicas con eficacia estudiada para orientar la práctica; '
         'no sustituye la formación reglada ni la supervisión clínica, y cada técnica debe adaptarse a la evaluación de cada caso.</div>']
    for i, t in enumerate(g['tecnicas'], 1):
        h.append(f'<details class="tc-cap" id="t{i}"' + (' open' if i == 1 else '') + f'><summary><span class="n">{i:02d}</span><span>{e(t["nombre"])}</span></summary>'
                 f'<div class="dentro">{html_tecnica(t).split("</h3>", 1)[1]}</div></details>')
    otros = [x for x in todos if x['slug'] != g['slug']]
    h.append('<section class="gw-rel"><h2>Otros grupos de técnicas</h2><div class="gw-tarjetas">'
             + ''.join(f'<a class="gw-tarjeta" href="/tecnicas-clinicas/{x["slug"]}/" style="background-image:url(\'{e(x["_foto"])}\')"><div><small>{len(x["tecnicas"])} técnicas</small><b>{e(x["titulo"])}</b></div></a>' for x in otros)
             + '</div></section>'
             '<p class="gw-der" style="max-width:760px;margin:10px auto 40px;padding:0 20px">Texto de Adrian Sánchez Samaniego, psicólogo clínico. © 2026 Adrian Sánchez Samaniego y AURZANE. Todos los derechos reservados.</p></main>' + Wb.PIE)
    return '\n'.join(h)


def indice(todos, portada, cred):
    desc = 'Técnicas clínicas para psicólogos explicadas con claridad: qué son, cuándo se usan, cómo se aplican paso a paso y su fuente original. Exposición, técnicas cognitivas, operantes, sueño, hipnosis y más.'
    css = Wb.CSS % {"acento": "#3F6E8C", "tinta": "#13243A", "claro": "#E6EEF4", "pizarra": "#4A6075", "portada": "#0F2533", "luz": "#DCEBF5"}
    n = sum(len(g['tecnicas']) for g in todos)
    h = [Wb.cabeza('Técnicas clínicas para profesionales', desc, BASE, portada), f'<main class="gw"><style>{css}{CSS_EXTRA}</style>',
         f'<section class="gw-hero" style="background-image:url(\'{e(portada)}\');min-height:420px"><div class="in"><span class="tipo">Para profesionales de la psicología</span>'
         f'<h1>Técnicas clínicas</h1><p class="sub">{(n // 10) * 10}+ técnicas con eficacia estudiada, explicadas para aplicarlas en consulta: qué son, cuándo se usan, cómo se hacen paso a paso y de dónde vienen. Redactadas por Adrian Sánchez Samaniego, psicólogo clínico.</p></div>'
         + (f'<span class="credito">Foto: {e(cred)}</span>' if cred else '') + '</section>',
         '<div class="tc-aviso">Material de consulta gratuito para profesionales. No sustituye la formación reglada ni la supervisión clínica.</div>',
         '<div class="gw-idx"><div class="gw-tarjetas" style="margin-top:26px">']
    for g in todos:
        h.append(f'<a class="gw-tarjeta" href="/tecnicas-clinicas/{g["slug"]}/" style="background-image:url(\'{e(g["_foto"])}\');min-height:260px">'
                 f'<div><small>{len(g["tecnicas"])} técnicas</small><b>{e(g["titulo"])}</b></div></a>')
    h.append('</div></div></main>' + Wb.PIE)
    return '\n'.join(h)


def main():
    os.makedirs(SAL, exist_ok=True)
    todos, usadas = [], set()
    for g in GRUPOS:
        # el revisor también pasa por este texto (restos, manuales ajenos, marcas sueltas)
        crit, imp, _ = revisar({'titulo': g['titulo'], 'capitulos': [{'titulo': t['nombre'], 'html': html_tecnica(t)} for t in g['tecnicas']], 'fuentes': ['x']})
        if crit: print(f'::error title=Técnicas clínicas::{g["slug"]} no se publica: ' + ' | '.join(crit[:3])); continue
        todos.append(dict(g))
    # una foto distinta para cada grupo y otra para la portada (no se repiten en ninguna página)
    for g in todos: g['_foto'], g['_cred'] = G._fotos(g['foto'] + ['calma', 'esperanza', 'resiliencia'], 'tc-' + g['slug'], usadas, solo_paisaje=True)
    portada, cred = G._fotos(['calma', 'meditacion', 'esperanza', 'resiliencia'], 'tc-portada', usadas, solo_paisaje=True)
    for g in todos:
        d = os.path.join(SAL, g['slug']); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(pagina(g, todos))
    open(os.path.join(SAL, 'index.html'), 'w', encoding='utf-8').write(indice(todos, portada, cred))
    hoy = datetime.date.today().isoformat()
    open(os.path.join(SAL, 'sitemap.xml'), 'w', encoding='utf-8').write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + ''.join(f'<url><loc>{u}</loc><lastmod>{hoy}</lastmod></url>' for u in [BASE] + [BASE + g['slug'] + '/' for g in todos]) + '</urlset>\n')
    print('Técnicas clínicas:', len(todos), 'grupos,', sum(len(g['tecnicas']) for g in todos), 'técnicas')


if __name__ == '__main__':
    main()
