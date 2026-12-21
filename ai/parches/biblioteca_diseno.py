"""Biblioteca de libros con color y sin portadas repetidas (21/12/2026). La revisión de diseño marcaba en aurzane.com/biblioteca/:
- 20 portadas repetidas: el mismo libro salía en varios estantes (y en el abanico de arriba). Ahora cada estante prefiere libros
  que aún no han salido en la página; un estante que se queda con menos de 4 no se pone.
- 16 enlaces «Ver todo» subrayados: ahora en negrita con flecha, subrayado solo al pasar el ratón.
- «Explora por tema», «Libros por tema» y la banda de orientación eran planas: grupos con color por categoría y banda con foto real.
Repetible: el bloque marcado se cambia entero. Copia previa en aurzane.com/eliminar/biblioteca-FECHA/."""
import os, sys, re, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
bib = os.path.join(base, 'aurzane.com', 'public_html', 'biblioteca')
FOTO = ('https://images.unsplash.com/photo-1501503069356-3c6b82a17d89?q=80&w=1600&auto=format&fit=crop', 'Robert Bye')

COLS = [('#A9C6F5', '#2457B0'), ('#F2D06B', '#7A5B00'), ('#C9B2F7', '#6A41C4'), ('#F5A05A', '#A84B0C'), ('#E8DFC9', '#6B5E40')]
CSS = ".ver-todo{text-decoration:none!important;font-weight:700}.ver-todo::after{content:' \\2192'}.ver-todo:is(:hover,:focus-visible){text-decoration:underline!important;text-underline-offset:3px;text-decoration-thickness:1px}"
CSS += "#mapa-temas .mt-grupo{border-radius:14px;padding:16px 18px;border-left:5px solid var(--t2);background:color-mix(in srgb,var(--t) 16%,var(--navy-2,#fff))}"
for i, (t, t2) in enumerate(COLS):
    CSS += f"#mapa-temas .mt-grupo:nth-child(5n+{i + 1}){{--t:{t};--t2:{t2}}}"
CSS += "html.az-oscuro #mapa-temas .mt-grupo,[data-tema=oscuro] #mapa-temas .mt-grupo{--t2:color-mix(in srgb,var(--t) 70%,#fff)}#mapa-temas .mt-macro{color:var(--t2);border-bottom-color:color-mix(in srgb,var(--t2) 35%,transparent)}"
CSS += ("section.bloque:has(.indice-temas){background:color-mix(in srgb,#A9C6F5 16%,var(--navy-2,#fff));border-left:5px solid #2457B0;border-radius:18px;padding:28px 30px!important;margin-top:46px}"
        "html.az-oscuro section.bloque:has(.indice-temas),[data-tema=oscuro] section.bloque:has(.indice-temas){border-left-color:#A9C6F5}"
        ".indice-temas span{display:inline-block;min-width:2.2em;text-align:center;padding:1px 8px;border-radius:99px;align-self:flex-start;background:color-mix(in srgb,#A9C6F5 35%,transparent);color:inherit!important;font-weight:600}")
CSS += (".puente{position:relative;overflow:hidden;border:0!important;color:#F7F4EC;background:linear-gradient(100deg,rgba(15,36,29,.95),rgba(15,36,29,.6)),"
        f"url('{FOTO[0]}') center/cover!important;padding:40px 34px!important}}.puente :is(h2,p){{color:#F7F4EC!important}}"
        ".puente .btn{background:#F7F4EC!important;color:#0E1513!important}.puente small.az-credito{position:absolute;right:14px;bottom:8px;font-size:.7rem;opacity:.75}")
INI, FIN = '/*bib-diseno:inicio*/', '/*bib-diseno:fin*/'

JS_VIEJO_AB = "    $('abanico').innerHTML = mezclar(conPortada, 11).slice(0, 5)"
JS_NUEVO_AB = "    var vistos = {}; mezclar(conPortada, 11).slice(0, 5).forEach(function(l){ vistos[l.id] = 1; }); /*bib-sin-repetir*/\n" + JS_VIEJO_AB
JS_VIEJO_NOV = "mezclar(nuevos, 3).slice(0, 18)"
JS_NUEVO_NOV = "mezclar(nuevos, 3).filter(function(l){ return !vistos[l.id]; }).slice(0, 18).map(function(l){ vistos[l.id] = 1; return l; })"
JS_VIEJO_COL = "      html += estante(c.nombre, c.desc, mezclar(con, semana + 17 + i).concat(sin).slice(0, 16), irA({ c: c.id }), 'Ver todo');"
JS_NUEVO_COL = ("      var elegidos = mezclar(con, semana + 17 + i).concat(sin).filter(function(l){ return !vistos[l.id]; }).slice(0, 16);\n"
                "      if(elegidos.length < 4) return; elegidos.forEach(function(l){ vistos[l.id] = 1; });\n"
                "      html += estante(c.nombre, c.desc, elegidos, irA({ c: c.id }), 'Ver todo');")


def guardar(ruta, nuevo):
    viejo = open(ruta, encoding='utf-8').read()
    if viejo == nuevo: return False
    copia = os.path.join(base, 'aurzane.com', 'eliminar', 'biblioteca-' + hoy, os.path.basename(ruta))
    if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(ruta, copia)
    open(ruta + '.tmp', 'w', encoding='utf-8').write(nuevo); os.replace(ruta + '.tmp', ruta); return True


css = os.path.join(bib, 'biblioteca.css')
if os.path.exists(css):
    t = re.sub(re.escape(INI) + r'.*?' + re.escape(FIN) + r'\n?', '', open(css, encoding='utf-8').read(), flags=re.S)
    print('biblioteca.css:', guardar(css, t.rstrip() + '\n' + INI + CSS + FIN + '\n'))
js = os.path.join(bib, 'biblioteca.js')
if os.path.exists(js):
    t = open(js, encoding='utf-8').read()
    if '/*bib-sin-repetir*/' in t: print('biblioteca.js: ya aplicado')
    elif all(x in t for x in (JS_VIEJO_AB, JS_VIEJO_NOV, JS_VIEJO_COL)):
        t = t.replace(JS_VIEJO_AB, JS_NUEVO_AB, 1).replace(JS_VIEJO_NOV, JS_NUEVO_NOV, 1).replace(JS_VIEJO_COL, JS_NUEVO_COL, 1)
        print('biblioteca.js:', guardar(js, t))
    else: print('biblioteca.js: no se encontró el bloque; no se cambia')
idx = os.path.join(bib, 'index.html')
if os.path.exists(idx):
    t = open(idx, encoding='utf-8').read()
    t = re.sub(r'\s*<small class="az-credito">[^<]*</small>(?=\s*</section>\s*<!--puente-->)', '', t)
    t = re.sub(r'<!--puente-->', '', t)
    t = re.sub(r'(<section class="wrap puente">[\s\S]*?)(\s*</section>)', lambda m: m.group(1) + f'\n    <small class="az-credito">Foto: {FOTO[1]} / Unsplash</small>' + m.group(2) + '<!--puente-->', t, count=1)
    # que la hoja nueva se vea al momento
    t = re.sub(r'biblioteca\.css\?v=[^"]*', 'biblioteca.css?v=' + hoy + 'd', t)
    t = re.sub(r'biblioteca\.js\?v=[^"]*', 'biblioteca.js?v=' + hoy + 'd', t)
    print('biblioteca/index.html:', guardar(idx, t))
