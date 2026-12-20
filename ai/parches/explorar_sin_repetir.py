"""«Sigue explorando» sin repetir (20/12/2026). Al final de cada test, aurzane-estilo.js añade «Sigue explorando» con tests
relacionados; muchos tests ya tienen su propio «Sigue conociéndote» con los mismos tests y las mismas fotos, y la revisión de
diseño marcaba fotos repetidas en unas 50 páginas. Ahora se quitan los tests que la página ya enlaza; si quedan menos de dos,
la sección no se pone. Repetible. Copia previa en aurzane.com/eliminar/explorar-FECHA/."""
import os, sys, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
f = os.path.join(base, 'aurzane.com', 'public_html', 'aurzane-estilo.js')
s = open(f, encoding='utf-8').read()
MARCA = '/*explorar-sin-repetir*/'
VIEJO = "rel.split(' ').map(function (k) {"
NUEVO = (MARCA + "rel.split(' ').filter(function (k) { return !d.querySelector('main a[href*=\"test-de-' + k + '/\"], .bloque a[href*=\"test-de-' + k + '/\"]'); })"
         ".map(function (k) {")
if MARCA in s:
    print('explorar: ya aplicado')
elif VIEJO in s:
    copia = os.path.join(base, 'aurzane.com', 'eliminar', 'explorar-' + hoy); os.makedirs(copia, exist_ok=True)
    shutil.copy2(f, os.path.join(copia, 'aurzane-estilo.js'))
    s = s.replace(VIEJO, NUEVO, 1)
    # si quedan menos de dos tests, no se pone la sección
    s = s.replace("var sec = d.createElement('section'); sec.className = 'az-explorar';",
                  "if (rel.split(' ').filter(function (k) { return !d.querySelector('main a[href*=\"test-de-' + k + '/\"], .bloque a[href*=\"test-de-' + k + '/\"]'); }).length < 2) return;\n    var sec = d.createElement('section'); sec.className = 'az-explorar';", 1)
    open(f, 'w', encoding='utf-8').write(s)
    print('explorar: aplicado')
else:
    print('explorar: no se encontró el bloque; no se cambia nada')
