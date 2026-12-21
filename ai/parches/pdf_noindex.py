"""PDF de la biblioteca fuera de Google (21/12/2026). Search Console marcaba 87 PDF de aurzane.com/biblioteca/pdf/ y
/biblioteca/recientes/pdf/ como «Duplicada: el usuario no ha indicado ninguna versión canónica»: son copias de documentos de
acceso abierto que ya existen en otras webs. La página de cada libro (con su ficha y su resumen) es la que debe salir en Google.
Se añade a esas carpetas un .htaccess con la cabecera X-Robots-Tag: noindex, follow (los PDF se siguen leyendo y descargando igual).
Repetible; si ya había un .htaccess se conserva y solo se añade el bloque. Copia previa en aurzane.com/eliminar/pdf-noindex-FECHA/."""
import os, sys, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
BLOQUE = ('# az-pdf-noindex (21/12/2026): los PDF no compiten en Google con la ficha de cada libro\n'
          '<IfModule mod_headers.c>\n  <FilesMatch "\\.pdf$">\n    Header set X-Robots-Tag "noindex, follow"\n  </FilesMatch>\n</IfModule>\n')
for rel in ('biblioteca/pdf', 'biblioteca/recientes/pdf'):
    d = os.path.join(base, 'aurzane.com', 'public_html', rel)
    if not os.path.isdir(d): continue
    f = os.path.join(d, '.htaccess')
    t = open(f, encoding='utf-8').read() if os.path.exists(f) else ''
    if 'az-pdf-noindex' in t: print(rel, 'ya estaba'); continue
    if t:
        c = os.path.join(base, 'aurzane.com', 'eliminar', 'pdf-noindex-' + hoy, rel); os.makedirs(c, exist_ok=True); shutil.copy2(f, os.path.join(c, '.htaccess'))
    open(f, 'w', encoding='utf-8').write(t.rstrip() + ('\n\n' if t else '') + BLOQUE)
    print(rel, 'noindex en los PDF')
