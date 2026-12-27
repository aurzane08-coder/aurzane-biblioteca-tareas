"""Biblioteca: nueva jerarquía categoría > subcategoría > subtema (27/12/2026, aprobada por Adrian).
Las 14 «categorías» de antes eran todas de psicología. Ahora hay 18 categorías generales (novela, poesía, infantil, biografías,
psicología, bienestar, familia, salud y ejercicio, cocina, deportes, educación, filosofía, historia, ciencia, economía, arte,
idiomas, hogar y viajes); los 50 temas de psicología pasan a ser subcategorías dentro de la que les toca, sin perder ningún libro.
La jerarquía completa está en biblioteca/jerarquia.json del repositorio (el flujo la mete en JERARQUIA al lanzar este parche).
En el catálogo solo salen las categorías y subcategorías que tienen libros: las vacías aparecen solas cuando llegan libros.
Repetible. Copia previa en aurzane.com/eliminar/biblioteca-FECHA/."""
import os, sys, re, json, shutil, datetime
JERARQUIA = {}   # lo rellena el flujo
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
bib = os.path.join(base, 'aurzane.com', 'public_html', 'biblioteca'); ruta = os.path.join(bib, 'catalogo.js')
txt = open(ruta, encoding='utf-8').read()
ini, fin = txt.index('{'), txt.rstrip().rstrip(';').rindex('}') + 1
B = json.loads(txt[ini:fin])
viejos = {t['n']: t for t in B['temas']}
# guardar la definición original de los temas 1-50 la primera vez (para no perder sus nombres y subtemas)
orig = os.path.join(base, 'aurzane.com', 'eliminar', 'biblioteca-temas-originales.json')
if not os.path.exists(orig):
    os.makedirs(os.path.dirname(orig), exist_ok=True); json.dump({'macrotemas': B['macrotemas'], 'temas': B['temas']}, open(orig, 'w', encoding='utf-8'), ensure_ascii=False)
else:
    viejos.update({t['n']: t for t in json.load(open(orig, encoding='utf-8'))['temas']})
todos = dict(viejos)
for n, es, en in JERARQUIA['temas_nuevos']:
    todos.setdefault(n, {'n': n, 'nombre': es, 'subtemas': []}); todos[n]['en'] = en
uso = {}
for l in B['libros']:
    for k in (l.get('temas') or {}): uso[int(k)] = uso.get(int(k), 0) + 1
macros = []
for c in JERARQUIA['categorias']:
    ts = [n for n in c['temas'] if uso.get(n)]
    if ts: macros.append({'id': c['id'], 'nombre': c['es'], 'en': c['en'], 'descripcion': c['d'], 'temas': ts})
usados = sorted(n for m in macros for n in m['temas'])
sin_cat = [n for n in uso if n not in usados]
if sin_cat: print('AVISO: temas con libros sin categoría:', sin_cat); sys.exit(1)
B['macrotemas'] = macros; B['temas'] = [todos[n] for n in usados]
nuevo = txt[:ini] + json.dumps(B, ensure_ascii=False, separators=(',', ':')) + txt[fin:]
if nuevo != txt:
    copia = os.path.join(base, 'aurzane.com', 'eliminar', 'biblioteca-' + hoy, 'catalogo.js')
    if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(ruta, copia)
    open(ruta + '.tmp', 'w', encoding='utf-8').write(nuevo); os.replace(ruta + '.tmp', ruta)
    idx = os.path.join(bib, 'index.html'); h = open(idx, encoding='utf-8').read()
    h2 = re.sub(r'catalogo\.js\?v=[^"]*', 'catalogo.js?v=' + hoy + 'j', h)
    if h2 != h: open(idx + '.tmp', 'w', encoding='utf-8').write(h2); os.replace(idx + '.tmp', idx)
print('categorías con libros:', [(m['nombre'], len(m['temas'])) for m in macros])
print('catálogo cambiado:', nuevo != txt)
