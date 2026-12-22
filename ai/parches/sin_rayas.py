"""Sin rayas largas (—) en lo que se ve de la web (22/12/2026, revisión completa; preferencia de Adrian).
Quedaban rayas en textos que llegan de la base de datos (resúmenes de guías en las portadas de MIND y LIVE, por ejemplo) y en
algunos títulos. Los generadores ya las quitan al escribir, pero lo que ya estaba guardado seguía saliendo. Este bloque de
aurzane-ds.js (común a los 7 sitios) las cambia al pintar la página: «a — b» pasa a «a, b», «2020—2021» a «2020-2021» y una
raya al principio de una línea se quita. No toca código, campos de formulario ni texto editable.
Repetible: el bloque marcado se cambia entero. Copia previa en aurzane.com/eliminar/rayas-FECHA/."""
import os, sys, re, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
pub = os.path.join(base, 'aurzane.com', 'public_html')

JS = r""";(function () {
  var NO = /^(SCRIPT|STYLE|CODE|PRE|TEXTAREA|INPUT|SELECT|OPTION|NOSCRIPT|SVG)$/, veces = 0, espera = null;
  function limpiar(t) {
    return t.replace(/(\d)\s*\u2014\s*(\d)/g, '$1-$2').replace(/^(\s*)\u2014\s*/, '$1').replace(/\s*\u2014\s*([.,;:!?)])/g, '$1').replace(/\s*\u2014\s*/g, ', ').replace(/,\s*,/g, ',');
  }
  function pasar(raiz) {
    if (!raiz || !document.createTreeWalker) return;
    var w = document.createTreeWalker(raiz, 4, { acceptNode: function (n) {
      if (n.nodeValue.indexOf('\u2014') < 0) return 2;
      for (var p = n.parentNode; p && p.nodeType === 1; p = p.parentNode) if (NO.test(p.nodeName.toUpperCase()) || p.isContentEditable) return 2;
      return 1; } }), n, l = [];
    while ((n = w.nextNode())) l.push(n);
    l.forEach(function (x) { x.nodeValue = limpiar(x.nodeValue); });
    if (document.title.indexOf('\u2014') >= 0) document.title = document.title.replace(/\s*\u2014\s*/g, ' | ');
  }
  function pronto() { if (veces > 40) return; clearTimeout(espera); espera = setTimeout(function () { veces++; pasar(document.body); }, 300); }
  function iniciar() { pasar(document.body); if (window.MutationObserver && document.body) new MutationObserver(pronto).observe(document.body, { childList: true, subtree: true, characterData: true }); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', iniciar); else iniciar();
})();"""
INI, FIN = '/*sin-rayas:inicio*/', '/*sin-rayas:fin*/'

js = os.path.join(pub, 'aurzane-ds.js')
if os.path.exists(js):
    viejo = open(js, encoding='utf-8').read()
    nuevo = re.sub(re.escape(INI) + r'.*?' + re.escape(FIN) + r'\n?', '', viejo, flags=re.S).rstrip() + '\n' + INI + JS + FIN + '\n'
    if nuevo != viejo:
        copia = os.path.join(base, 'aurzane.com', 'eliminar', 'rayas-' + hoy, 'aurzane-ds.js')
        if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(js, copia)
        open(js + '.tmp', 'w', encoding='utf-8').write(nuevo); os.replace(js + '.tmp', js)
    print('aurzane-ds.js:', nuevo != viejo)
