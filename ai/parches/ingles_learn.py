"""Enlaza la sección de gramática inglesa (learn.aurzane.com/ingles/, 22/12/2026):
1) añade «Inglés» al menú de LEARN de la cabecera común (aurzane-ds.js);
2) añade su sitemap al robots.txt de learn.aurzane.com.
Idempotente. Copias previas en aurzane.com/eliminar/ingles-learn-FECHA/."""
import os, sys, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
copia = os.path.join(base, 'aurzane.com', 'eliminar', 'ingles-learn-' + hoy)


def guardar(ruta, nuevo):
    os.makedirs(copia, exist_ok=True)
    dest = os.path.join(copia, os.path.basename(os.path.dirname(os.path.dirname(ruta))) + '-' + os.path.basename(ruta))
    if os.path.exists(ruta) and not os.path.exists(dest): shutil.copy2(ruta, dest)
    open(ruta + '.tmp', 'w', encoding='utf-8').write(nuevo); os.replace(ruta + '.tmp', ruta)


ds = os.path.join(base, 'aurzane.com', 'public_html', 'aurzane-ds.js')
s = open(ds, encoding='utf-8').read()
viejo = "['Cursos', 'https://learn.aurzane.com/cursos/'],"
if 'learn.aurzane.com/ingles/' not in s and viejo in s:
    guardar(ds, s.replace(viejo, viejo + " ['Inglés', 'https://learn.aurzane.com/ingles/'],", 1)); print('menú de LEARN: Inglés añadido')
else:
    print('menú de LEARN sin cambios')
rb = os.path.join(base, 'learn.aurzane.com', 'public_html', 'robots.txt')
r = open(rb, encoding='utf-8').read() if os.path.exists(rb) else 'User-agent: *\nAllow: /\n'
linea = 'Sitemap: https://learn.aurzane.com/ingles/sitemap.xml'
if linea not in r:
    guardar(rb, r.rstrip('\n') + '\n' + linea + '\n'); print('robots.txt: sitemap de inglés añadido')
else:
    print('robots.txt sin cambios')
