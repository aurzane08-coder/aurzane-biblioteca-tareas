"""Guías de autor dentro de cada test (30/11/2026).
En cada página de test de MIND y LIVE (y en la de ejercicios) pone, antes de la firma o del pie, la sección
«Guías para cada resultado» con una tarjeta (foto, nivel y título) por guía de ese test, enlazada a mind.aurzane.com/guias/.
Cuando la persona termina el test, un pequeño script busca en la página el nombre de su nivel (por ejemplo «Ansiedad
moderada»), resalta esa tarjeta y pone justo debajo del resultado el botón «Lee tu guía».
Lee las guías de mind.aurzane.com/public_html/guias/indice.json (lo deja guias-autor/web.py). Repetible (bloque marcado).
Copia previa en <sitio>/eliminar/guias-en-tests-FECHA/."""
import os, re, sys, json, html, glob, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
try: idx = json.load(open(os.path.join(base, 'mind.aurzane.com', 'public_html', 'guias', 'indice.json'), encoding='utf-8'))
except Exception as e: print('::warning::sin índice de guías:', e); sys.exit(0)
E = lambda s: html.escape(str(s or ''), quote=True)
ABRE, CIERRA = '<!--az-guias-autor-->', '<!--/az-guias-autor-->'
CSS = ('<style>.azg{max-width:1100px;margin:44px auto 0;padding:26px 20px 0;box-sizing:border-box;border-top:1px solid color-mix(in srgb,currentColor 14%,transparent)}'
       '.azg h2{margin:0 0 4px;font-size:1.55rem}.azg>p{margin:0 0 16px;opacity:.78;font-size:.95rem}'
       '.azg-g{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:14px}'
       '.azg-t{position:relative;display:block;min-height:190px;border-radius:14px;overflow:hidden;background:#1d2a33 center/cover;color:#fff!important;text-decoration:none!important;outline:3px solid transparent;transition:outline-color .2s}'
       '.azg-t::before{content:"";position:absolute;inset:0;background:linear-gradient(180deg,transparent 25%,rgba(8,14,20,.9))}'
       '.azg-t div{position:absolute;left:14px;right:14px;bottom:12px}.azg-t small{display:block;font-size:.72rem;font-weight:700;opacity:.9;margin-bottom:3px}'
       '.azg-t b{font-size:1.08rem;line-height:1.2;font-weight:600}.azg-t.tu{outline-color:#E2B54A}'
       '.azg-t.tu small::after{content:" · tu resultado";color:#F3D58A}'
       '.azg-cta{display:inline-flex;gap:8px;align-items:center;margin:14px 0 4px;padding:12px 18px;border-radius:10px;background:#1F5F6B;color:#fff!important;font-weight:700;text-decoration:none!important}'
       '</style>')
JS = ('<script>(function(){var s=document.getElementById("azg");if(!s)return;var ts=[].slice.call(s.querySelectorAll(".azg-t[data-e]")).filter(function(t){return t.dataset.e}).sort(function(a,b){return b.dataset.e.length-a.dataset.e.length});'
      'var SEL="h1,h2,h3,h4,strong,b,span,p,div",ini=new WeakMap();[].forEach.call(document.querySelectorAll(SEL),function(el){ini.set(el,el.textContent)});'
      'var hecho="";function mira(){var r=[].slice.call(document.querySelectorAll(SEL)).filter(function(el){return !s.contains(el)&&el.children.length<4&&el.offsetParent!==null&&ini.get(el)!==el.textContent});'
      'for(var i=0;i<ts.length;i++){var e=ts[i].dataset.e.toLowerCase();var el=r.find(function(x){var t=(x.textContent||"").trim().toLowerCase();return t.length<140&&t.indexOf(e)>-1});'
      'if(el){if(hecho===e)return;hecho=e;ts.forEach(function(t){t.classList.remove("tu")});ts[i].classList.add("tu");var v=document.getElementById("azg-cta");if(v)v.remove();'
      'var a=document.createElement("a");a.id="azg-cta";a.className="azg-cta";a.href=ts[i].href;a.textContent="📘 Lee tu guía: "+ts[i].dataset.t;el.parentNode.insertBefore(a,el.nextSibling);return}}}'
      'new MutationObserver(function(){clearTimeout(window.__azg);window.__azg=setTimeout(mira,300)}).observe(document.body,{childList:true,subtree:true,characterData:true});})();</script>')


def bloque(guias, titulo):
    tarjetas = ''.join(
        f'<a class="azg-t" href="https://mind.aurzane.com/guias/{E(g["slug"])}/" style="background-image:url(\'{E(g["foto"])}\')" data-e="{E(g.get("etiqueta"))}" data-t="{E(g["titulo"])}">'
        f'<div><small>{E(g.get("nivel"))}</small><b>{E(g["titulo"])}</b></div></a>' for g in guias)
    return (ABRE + f'<section class="azg wrap" id="azg"><h2>{E(titulo)}</h2><p>Escritas y revisadas por Adrián Sánchez Samaniego, psicólogo clínico. '
            'Qué significa cada resultado, qué hacer esta semana y cuándo pedir ayuda. También en PDF.</p>'
            f'<div class="azg-g">{tarjetas}</div></section>' + CSS + JS + CIERRA)


ORDEN = ['ansiedad-minima', 'ansiedad-leve', 'ansiedad-moderada', 'ansiedad-grave', 'depresion-minima', 'depresion-leve', 'depresion-moderada', 'depresion-moderadamente-grave', 'depresion-grave', 'estres-normal', 'estres-leve', 'estres-moderado', 'estres-alto', 'estres-muy-alto', 'autoestima-baja', 'autoestima-media', 'autoestima-alta', 'burnout-sin', 'burnout-moderado', 'burnout-alto', 'sueno-bien', 'sueno-mejorable', 'sueno-necesita-atencion', 'personalidad-apertura', 'personalidad-responsabilidad', 'personalidad-extraversion', 'personalidad-amabilidad', 'personalidad-estabilidad-emocional', 'soledad-sin', 'soledad-moderada', 'soledad-severa', 'bienestar-adecuado', 'bienestar-bajo', 'bienestar-muy-bajo', 'resiliencia-baja', 'resiliencia-normal', 'resiliencia-alta', 'satisfaccion-muy-insatisfecho', 'satisfaccion-insatisfecho', 'satisfaccion-algo-por-debajo', 'satisfaccion-en-la-media', 'satisfaccion-alta', 'satisfaccion-muy-alta', 'autocompasion-baja', 'autocompasion-moderada', 'autocompasion-alta', 'autoeficacia-baja', 'autoeficacia-media', 'autoeficacia-alta', 'habitos-poco-saludable', 'habitos-intermedio', 'habitos-saludable', 'tdah-compatible', 'tdah-poco-compatible']   # de menor a mayor puntuación, como en importar.py
idx.sort(key=lambda g: ORDEN.index(g['slug']) if g['slug'] in ORDEN else 999)
por_test = {}
for g in idx: por_test.setdefault(g['test'], []).append(g)
ejercicios = {g['tema']: g for g in idx if g['slug'].startswith('ejercicios-')}
n = 0
for test, guias in por_test.items():
    sitio, ruta = test.split('/', 1)
    p = os.path.join(base, sitio, 'public_html', ruta, 'index.html')
    if not os.path.exists(p): continue
    extra = [ejercicios[guias[0]['tema']]] if ruta != 'ejercicios' and guias[0]['tema'] in ejercicios else []
    titulo = 'Guías de ejercicios prácticos' if ruta == 'ejercicios' else 'Guías para cada resultado'
    t = open(p, encoding='utf-8').read(); t0 = t
    t = re.sub(re.escape(ABRE) + r'.*?' + re.escape(CIERRA) + r'\n?', '', t, flags=re.S)
    b = bloque(guias + extra, titulo)
    m = re.search(r'<div class="firma"', t) or re.search(r'<footer', t)
    if not m: continue
    t = t[:m.start()] + b + '\n' + t[m.start():]
    if t != t0:
        c = os.path.join(base, sitio, 'eliminar', 'guias-en-tests-' + hoy, ruta, 'index.html')
        os.makedirs(os.path.dirname(c), exist_ok=True)
        if not os.path.exists(c): shutil.copy2(p, c)
        open(p, 'w', encoding='utf-8').write(t); n += 1
print(f'::notice::Tests con guías enlazadas: {n}')
