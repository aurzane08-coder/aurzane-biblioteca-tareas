"""Resumen legible del informe.json del revisor de diseño: páginas peor primero, con lo que falla en cada una."""
import json, sys, collections
d = json.load(open(sys.argv[1], encoding='utf-8'))
G = {'bloqueante': ['errores_js', 'rotas', 'relleno', 'anclasRotas', 'desborde'],
     'importante': ['planas', 'contraste', 'repetidas', 'subrayados', 'vacios', 'enlacesMuertos', 'rayas'],
     'mejora': ['mayusculas', 'pequenos', 'inputsPeq', 'sinAlt', 'fuentes']}
N = {'errores_js': 'errores JS', 'rotas': 'imágenes rotas', 'relleno': 'textos de relleno', 'anclasRotas': 'anclas rotas', 'desborde': 'desborde',
     'planas': 'secciones planas', 'contraste': 'contraste', 'repetidas': 'fotos repetidas', 'subrayados': 'subrayados', 'vacios': 'botones vacíos',
     'enlacesMuertos': 'enlaces sin destino', 'rayas': 'rayas largas', 'mayusculas': 'mayúsculas', 'pequenos': 'botones pequeños',
     'inputsPeq': 'campos con letra pequeña', 'sinAlt': 'imágenes sin alt', 'fuentes': 'fuentes fuera de marca'}
paginas = collections.defaultdict(collections.Counter); secciones = collections.Counter(); planas = collections.Counter()
for clave, v in d.items():
    url = clave.split(' | ')[0]
    secciones[url] = max(secciones[url], len(v.get('secciones') or []))
    planas[url] = max(planas[url], len(v.get('planas') or []))
    for g, ks in G.items():
        for k in ks: paginas[url][k] = max(paginas[url][k], len(v.get(k) or []))
tot = collections.Counter()
for c in paginas.values(): tot.update(c)
peso = lambda c: sum(c[k] * 100 for k in G['bloqueante']) + sum(c[k] * 10 for k in G['importante']) + sum(c[k] for k in G['mejora'])
print(f'# Revisión de diseño de toda la web\n\n{len(paginas)} páginas, {sum(secciones.values())} secciones, {sum(planas.values())} secciones planas.\n')
for g, ks in G.items():
    print(f'- **{g}**: ' + ', '.join(f'{N[k]} {tot[k]}' for k in ks if tot[k]) or '-')
print('\n## Páginas por arreglar (peor primero)\n')
for url, c in sorted(paginas.items(), key=lambda kv: -peso(kv[1])):
    if not peso(c): continue
    print(f'- {url}: ' + ', '.join(f'{N[k]} {c[k]}' for ks in G.values() for k in ks if c[k]))
