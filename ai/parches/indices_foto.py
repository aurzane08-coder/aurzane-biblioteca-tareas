"""Índices con foto y color (21/12/2026). La revisión de diseño marcaba planas la portada de temas (aurzane.com/temas/),
la de artículos en inglés (aurzane.com/en/articles/) y los «Keep reading» de cada artículo en inglés: tarjetas sin foto,
cabecera sin foto, etiquetas en mayúsculas sostenidas y el pie sin color.
- Cada tarjeta lleva la foto real de la página a la que lleva (su og:image o su primera imagen), sin repetir foto en la página.
- La cabecera de «Temas» lleva una foto real del banco con capa verde AURZANE y su crédito.
- Las rayas largas de los resúmenes de temas pasan a comas.
- CSS común (en aurzane-ds.css y aurzane-ds.js): etiquetas en minúscula normal, franja de color en tarjetas y pie con color.
Repetible: cada página se rehace desde su estado sin parche. Copia previa en aurzane.com/eliminar/indices-FECHA/."""
import os, sys, re, glob, shutil, datetime, html
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
pub = os.path.join(base, 'aurzane.com', 'public_html')
MARCA = '<!--az-indices-->'
HERO = ('https://images.unsplash.com/photo-1564981797816-1043664bf78d?q=80&w=1600&auto=format&fit=crop', 'Drahomír Hugo Posteby-Mach')

CSS = (".art-eyebrow,.tema-card .cat,.related-card .cat{text-transform:none!important;letter-spacing:.02em!important}"
       ".tema-card,.related-card{border-left:4px solid var(--gold,#2F7A55)!important}"
       ".related-card.az-foto{padding:0!important;overflow:hidden}.related-card.az-foto>img{width:100%;aspect-ratio:16/9;object-fit:cover;display:block}"
       ".related-card.az-foto>:not(img){margin-left:18px;margin-right:18px}.related-card.az-foto>.cat{margin-top:14px}.related-card.az-foto>:last-child{margin-bottom:18px}"
       ".tema-hero.az-con-foto{position:relative;max-width:none!important;border-radius:22px;padding:56px 44px 40px!important;margin-top:18px;color:#F7F4EC;"
       "background:linear-gradient(100deg,rgba(15,36,29,.95) 0%,rgba(15,36,29,.72) 55%,rgba(15,36,29,.45) 100%),var(--foto) center/cover no-repeat}"
       ".tema-hero.az-con-foto :is(h1,p,.art-eyebrow){color:#F7F4EC!important}.tema-hero.az-con-foto .tema-count{display:inline-block;margin-top:8px;padding:6px 14px;"
       "border-radius:99px;background:rgba(247,244,236,.16);color:#F7F4EC;font-weight:600}"
       ".tema-hero.az-con-foto small.az-credito{position:absolute;right:16px;bottom:10px;font-size:.72rem;opacity:.8}"
       # Tests de MIND (21/12/2026): «Cómo funciona», preguntas frecuentes y la guía eran bandas planas; ahora alternan bandas con color de la página
       "body:has(#resHero) main section.bloque:nth-of-type(odd),body:has(#resHero) section.bloque.az-guia{background:color-mix(in srgb,var(--gold,#2F7A55) 10%,#F6F5F0)!important;border-top:4px solid var(--gold,#2F7A55)}"
       "[data-tema=oscuro] body:has(#resHero) main section.bloque:nth-of-type(odd),[data-tema=oscuro] body:has(#resHero) section.bloque.az-guia{background:color-mix(in srgb,var(--gold,#C7B99B) 12%,#141B18)!important}"
       # el enlace «Lee tu guía» que se añade dentro de una rejilla de tarjetas quedaba solo en una fila medio vacía: ocupa la fila entera
       ":is([class*=grid],[class*=rasgos],[class*=tarjetas])>a.azg-cta{grid-column:1/-1;display:flex;align-items:center;justify-content:center;min-height:0!important;padding:16px 20px!important}"
       "body:has(#resHero) section.bloque details{border-left:4px solid var(--gold,#2F7A55);padding-left:12px}"
       "footer.site{border-top:4px solid var(--gold,#2F7A55)!important;background:color-mix(in srgb,var(--gold,#2F7A55) 14%,var(--navy-2,#F6F5F0))!important}"
       # Insertar (aurzane.com/insertar/): en oscuro las tarjetas eran grises claras con texto crema, casi ilegible
       "[data-tema=oscuro] main .g>article.w{background:#1C2F28!important;border:1px solid rgba(217,205,178,.18)}"
       "main .g>article.w .acc a{text-decoration:none!important;font-weight:700}main .g>article.w .acc a:hover{text-decoration:underline!important;text-underline-offset:3px}"
       "[data-tema=oscuro] footer.site{background:color-mix(in srgb,var(--gold,#C7B99B) 10%,#141B18)!important}")
INI, FIN = '/*indices:inicio*/', '/*indices:fin*/'


def guardar(ruta, nuevo):
    viejo = open(ruta, encoding='utf-8').read()
    if viejo == nuevo: return False
    rel = os.path.relpath(ruta, pub)
    copia = os.path.join(base, 'aurzane.com', 'eliminar', 'indices-' + hoy, rel)
    if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(ruta, copia)
    open(ruta + '.tmp', 'w', encoding='utf-8').write(nuevo); os.replace(ruta + '.tmp', ruta); return True


def poner(texto, bloque):
    texto = re.sub(re.escape(INI) + r'.*?' + re.escape(FIN) + r'\n?', '', texto, flags=re.S)
    return texto.rstrip() + '\n' + INI + bloque + FIN + '\n'


def local(url):
    m = re.match(r'https?://aurzane\.com(/[^"#?]*)', url)
    if not m: return None
    p = m.group(1).rstrip('/')
    f = os.path.join(pub, p.lstrip('/'), 'index.html') if not p.endswith('.html') else os.path.join(pub, p.lstrip('/'))
    return f if os.path.exists(f) else None


def fotos_de(url):
    f = local(url)
    if not f: return []
    t = open(f, encoding='utf-8', errors='ignore').read()
    out = re.findall(r'<meta property="og:image" content="([^"]+)"', t) + re.findall(r'<img[^>]+src="(https://images\.unsplash\.com[^"]+)"', t)
    return list(dict.fromkeys(out))


def clave(u):
    return html.unescape(u).split('?')[0]


def limpiar(t):
    """Quita lo puesto por una pasada anterior para rehacerlo igual (repetible)."""
    t = re.sub(r'<img class="az-ifoto"[^>]*>', '', t)
    t = t.replace('class="related-card az-foto"', 'class="related-card"')
    t = re.sub(r'<div class="tema-hero az-con-foto" style="[^"]*">', '<div class="tema-hero">', t)
    t = re.sub(r"\s*<small class=\"az-credito\">.*?</small>", "", t)
    return t.replace(MARCA, '')


def con_fotos(t, hero=None):
    t = limpiar(t)
    usadas = {clave(u) for u in re.findall(r'<img[^>]+src="([^"]+)"', t)}
    if hero:
        usadas.add(clave(hero[0]))
        t = t.replace('<div class="tema-hero">', f'<div class="tema-hero az-con-foto" style="--foto:url(&quot;{html.escape(hero[0])}&quot;)">', 1)
        t = re.sub(r'(<div class="tema-hero az-con-foto"[^>]*>[\s\S]*?)(\n\s*</div>)', lambda m: m.group(1) + f'\n    <small class="az-credito">Foto: {html.escape(hero[1])} / Unsplash</small>' + m.group(2), t, count=1)

    def tarjeta(m):
        a, cls, href = m.group(0), m.group(1), m.group(2)
        for u in fotos_de(href):
            if clave(u) in usadas: continue
            usadas.add(clave(u))
            img = f'<img class="az-ifoto" src="{u}" alt="" loading="lazy">'
            if cls == 'related-card': return a.replace('class="related-card"', 'class="related-card az-foto"', 1) + img
            return a + img
        return a
    t = re.sub(r'<a class="(tema-card|related-card)" href="([^"]+)">', tarjeta, t)
    return t.replace('</main>', MARCA + '</main>', 1)


n = 0
f = os.path.join(pub, 'temas', 'index.html')
if os.path.exists(f):
    t = con_fotos(open(f, encoding='utf-8').read(), HERO)
    # rayas largas de los resúmenes, a comas
    t = re.sub(r'(<div class="tema-card-body">[\s\S]*?<p>[^<]*?) — ', lambda m: m.group(1) + ', ', t)
    t = re.sub(r'(<p>[^<]*?) — ', lambda m: m.group(1) + ', ', t)
    n += guardar(f, t)
for f in [os.path.join(pub, 'en', 'articles', 'index.html')] + sorted(glob.glob(os.path.join(pub, 'en', 'articles', '*', 'index.html'))):
    if os.path.exists(f): n += guardar(f, con_fotos(open(f, encoding='utf-8').read()))
print('índices con foto: páginas cambiadas', n)

css = os.path.join(pub, 'aurzane-ds.css')
if os.path.exists(css): print('aurzane-ds.css:', guardar(css, poner(open(css, encoding='utf-8').read(), CSS)))
js = os.path.join(pub, 'aurzane-ds.js')
if os.path.exists(js):
    bloque = ";(function () { var s = document.createElement('style'); s.id = 'az-indices'; s.textContent = " + repr(CSS) + \
             "; (document.head || document.documentElement).appendChild(s); })();"
    print('aurzane-ds.js:', guardar(js, poner(open(js, encoding='utf-8').read(), bloque)))
