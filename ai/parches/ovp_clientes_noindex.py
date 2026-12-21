"""Páginas de OVP para clientes (21/12/2026): los tests que los colegios dan a sus estudiantes (ovp.aurzane.com/*-cliente.html)
son herramientas de la plataforma, no contenido para el público: fuera de Google (noindex,follow), igual de accesibles con su enlace.
Repetible. Copia previa en aurzane.com/eliminar/ovp-clientes-FECHA/."""
import os, sys, re, glob, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
raiz = os.path.join(base, 'ovp.aurzane.com', 'public_html'); n = 0
for f in sorted(glob.glob(os.path.join(raiz, '*-cliente.html'))):
    t = open(f, encoding='utf-8', errors='ignore').read()
    if re.search(r'<meta[^>]+name=["\']robots["\'][^>]+noindex', t, re.I) or '<head' not in t: continue
    copia = os.path.join(base, 'aurzane.com', 'eliminar', 'ovp-clientes-' + hoy, os.path.basename(f))
    os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(f, copia)
    t = re.sub(r'(<head[^>]*>)', r'\1\n<meta name="robots" content="noindex,follow">', t, count=1)
    open(f + '.tmp', 'w', encoding='utf-8').write(t); os.replace(f + '.tmp', f); n += 1
print('OVP: páginas de clientes fuera de Google', n)
