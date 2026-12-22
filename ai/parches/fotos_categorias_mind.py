"""Fotos de las categorías de MIND acordes al tema (22/12/2026, revisión completa).
«Métodos de estudio» salía con un hombre gritando, «Productividad» con una chica triste y «Elección de carrera» con un hombre
abatido en la oscuridad: fotos de angustia para temas que no lo son. Se cambian por fotos reales del banco que encajan:
  métodos de estudio → escritorio con planta y libro (Chris Vasquez / Unsplash)
  productividad      → persona trabajando ante el portátil (Miguelangel Miquelena / Unsplash)
  elección de carrera → joven pensativa con la mano en la barbilla (Vitaly Gariev / Unsplash)
Se cambian en la portada de MIND y en las páginas que copiaron esas fotos (temas y artículos de aurzane.com).
Repetible. Copia previa en aurzane.com/eliminar/fotos-mind-FECHA/."""
import os, sys, glob, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
CAMBIOS = {'1593698054469-2bb6fdf4b512': '1654356709115-3f68998bead4',
           '1690228254548-31ef53e40cd1': '1529421308418-eab98863cee4',
           '1673329113582-8a6e57fb36dd': '1758600435260-0ff6e67f42a9'}
mind = os.path.join(base, 'mind.aurzane.com', 'public_html'); raiz = os.path.join(base, 'aurzane.com', 'public_html')
archivos = [os.path.join(mind, 'index.html')] + glob.glob(os.path.join(mind, 'en', 'index.html')) + \
           glob.glob(os.path.join(raiz, 'temas', '*', 'index.html')) + glob.glob(os.path.join(raiz, 'articulos', 'index.html')) + \
           glob.glob(os.path.join(raiz, 'en', 'topics', '*', 'index.html'))
n = 0
for f in archivos:
    if not os.path.isfile(f): continue
    s = open(f, encoding='utf-8', errors='ignore').read(); t = s
    for viejo, nuevo in CAMBIOS.items(): t = t.replace('photo-' + viejo, 'photo-' + nuevo)
    if t == s: continue
    copia = os.path.join(base, 'aurzane.com', 'eliminar', 'fotos-mind-' + hoy, os.path.relpath(f, base).replace(os.sep, '__'))
    os.makedirs(os.path.dirname(copia), exist_ok=True)
    if not os.path.exists(copia): shutil.copy2(f, copia)
    open(f + '.tmp', 'w', encoding='utf-8').write(t); os.replace(f + '.tmp', f); n += 1
print('fotos de categorías de MIND cambiadas en', n, 'archivos')
