"""Anuncios con criterio (17/11/2026; cambiado el mismo día por decisión de Adrian).
- OVP: SIN anuncios solo en las páginas donde se tratan datos sensibles: portal, evaluaciones (*-cliente.html),
  generar el informe y restablecer la contraseña. Las páginas públicas (portada, colegios, informe de ejemplo, 404)
  sí llevan anuncios. Se quita el script de AdSense y los bloques <ins>; se deja la verificación de la cuenta.
- Los tests de salud de MIND SÍ llevan anuncios y socios (público general), con buena experiencia: la mañana del 17/11
  se les quitaron y aquí se les devuelven desde la copia que se guardó en eliminar/sin-anuncios-*.
- (29/11/2026, auditoría AdSense) Sin anuncios en páginas que muestran material BY-NC (Research Hub y las bibliotecas de
  cada mundo) y en los listados cortos (temas y temas de la biblioteca) hasta que estén ampliados. Las fichas y ciudades
  de NEXUS las deja sin anuncios su generador (univ/data/anuncios.json). Para devolverlos: quitar la ruta de POCO_VALOR.
Corre cada día y tras cada despliegue. Copia previa de cada página cambiada en <web>/eliminar/."""
import os, re, sys, glob, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
ADS = re.compile(r'<script[^>]*src="https://pagead2\.googlesyndication\.com/pagead/js/adsbygoogle\.js[^"]*"[^>]*></script>\s*', re.I)
INS = re.compile(r'<ins class="adsbygoogle".*?</ins>\s*(<script>\s*\(adsbygoogle[^<]*</script>)?\s*', re.I | re.S)
MARCA = '<meta name="az-sin-anuncios" content="datos sensibles">\n'
FUERA = {'eliminar', 'node_modules', '.well-known'}


def guardar(web, raiz, p, t):
    c = os.path.join(base, web, 'eliminar', 'sin-anuncios-' + hoy, os.path.relpath(p, raiz))
    os.makedirs(os.path.dirname(c), exist_ok=True)
    if not os.path.exists(c): shutil.copy2(p, c)
    open(p + '.tmp', 'w', encoding='utf-8').write(t); os.replace(p + '.tmp', p)


# 1) OVP: sin anuncios en las páginas sensibles; las públicas recuperan los suyos (copia en eliminar/)
SENSIBLE = re.compile(r'(^|/)(portal|generar-informe|restablecer-contrasena|[a-z0-9-]+-cliente)\.html$')
n = 0; dev_o = 0; raiz = os.path.join(base, 'ovp.aurzane.com', 'public_html')
for d, sub, fs in os.walk(raiz):
    sub[:] = [s for s in sub if s not in FUERA and not s.startswith('.')]
    for f in fs:
        if not f.endswith('.html'): continue
        p = os.path.join(d, f)
        try: t = open(p, encoding='utf-8').read()
        except Exception: continue
        rel = os.path.relpath(p, raiz)
        if not SENSIBLE.search(rel):
            if 'name="az-sin-anuncios"' in t:
                copias = sorted(glob.glob(os.path.join(base, 'ovp.aurzane.com', 'eliminar', 'sin-anuncios-*', rel)))
                if copias and 'az-sin-anuncios' not in open(copias[-1], encoding='utf-8').read():
                    guardar('ovp.aurzane.com', raiz, p, open(copias[-1], encoding='utf-8').read()); dev_o += 1
            continue
        nuevo = INS.sub('', ADS.sub('', t))
        if 'name="az-sin-anuncios"' not in nuevo and '</head>' in nuevo: nuevo = nuevo.replace('</head>', MARCA + '</head>', 1)
        if nuevo != t: guardar('ovp.aurzane.com', raiz, p, nuevo); n += 1
# 2) tests de MIND: devolver los anuncios quitados por la versión anterior de este parche
dev = 0; raiz_m = os.path.join(base, 'mind.aurzane.com', 'public_html')
for p in glob.glob(os.path.join(raiz_m, '**', 'index.html'), recursive=True):
    if '/eliminar/' in p: continue
    t = open(p, encoding='utf-8').read()
    if 'name="az-sin-anuncios" content="salud mental"' not in t: continue
    rel = os.path.relpath(p, raiz_m)
    copias = sorted(glob.glob(os.path.join(base, 'mind.aurzane.com', 'eliminar', 'sin-anuncios-*', rel)))
    if not copias: continue
    nuevo = open(copias[-1], encoding='utf-8').read()   # la página tal como estaba antes de quitarle los anuncios
    if 'az-sin-anuncios' in nuevo: continue   # (en inglés y portugués nunca hubo anuncios: solo se quita la marca)
    guardar('mind.aurzane.com', raiz_m, p, nuevo); dev += 1
# 3) BY-NC y listados cortos (marca propia, se puede revertir desde la copia de eliminar/)
POCO_VALOR = {'aurzane.com': ['research.html', 'en/research.html', 'temas/**/index.html', 'biblioteca/tema/*.html'],
              'mind.aurzane.com': ['mind-biblioteca.html'], 'nexus.aurzane.com': ['nexus-biblioteca.html'], 'live.aurzane.com': ['live-biblioteca.html'],
              'learn.aurzane.com': ['learn-biblioteca.html'], 'build.aurzane.com': ['build-biblioteca.html']}
MARCA3 = '<meta name="az-sin-anuncios" content="poco valor o BY-NC">\n'
n3 = 0
for web, pats in POCO_VALOR.items():
    r = os.path.join(base, web, 'public_html')
    for pat in pats:
        for p in glob.glob(os.path.join(r, pat), recursive=True):
            if '/eliminar/' in p: continue
            t = open(p, encoding='utf-8').read()
            nuevo = INS.sub('', ADS.sub('', t))
            if 'name="az-sin-anuncios"' not in nuevo and '</head>' in nuevo: nuevo = nuevo.replace('</head>', MARCA3 + '</head>', 1)
            if nuevo != t: guardar(web, r, p, nuevo); n3 += 1
print(f'::notice::BY-NC y listados cortos: {n3} páginas sin anuncios')
# 4) estudios recientes (resumen en inglés de trabajos de otros autores): visibles en la web pero fuera de Google (noindex,
# y mapas.py los saca del sitemap). Para volver a indexarlos: quitar este bloque y la meta az-noindex de cada página.
NOINDEX = '<meta name="robots" content="noindex, follow" data-az="contenido ajeno">\n'
n4 = 0; r = os.path.join(base, 'aurzane.com', 'public_html')
for p in glob.glob(os.path.join(r, 'biblioteca', 'recientes', '*', 'index.html')):
    t = open(p, encoding='utf-8').read()
    if 'data-az="contenido ajeno"' in t or '</head>' not in t: continue
    t2 = re.sub(r'<meta[^>]+name=["\']robots["\'][^>]*>\s*', '', t, flags=re.I).replace('</head>', NOINDEX + '</head>', 1)
    guardar('aurzane.com', r, p, t2); n4 += 1
print(f'::notice::Estudios recientes: {n4} páginas pasan a noindex')
print(f'::notice::OVP: {n} páginas sensibles sin anuncios, {dev_o} públicas con anuncios de nuevo. Tests de MIND con anuncios de nuevo: {dev}')
