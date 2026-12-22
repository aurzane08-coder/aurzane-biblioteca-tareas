"""Índice compacto del banco para la web (22/12/2026): tema → ids de foto de Unsplash («photo-XXXX» sin el prefijo).
Lo usa aurzane-ds.js para cambiar una foto repetida en la misma página por otra del mismo tema (ai/parches/fotos_sin_repetir.py).
Se lee por jsDelivr y solo cuando una página tiene fotos repetidas. Uso: python3 banco/fotos_temas.py"""
import json, os
d = os.path.dirname(os.path.abspath(__file__))
b = json.load(open(os.path.join(d, 'banco.json')))
out = {}
for w, temas in b.items():
    for t, fotos in temas.items():
        ids = [f['r'].split('/photo-')[1].split('?')[0] for f in fotos if '/photo-' in f['r'] and not f.get('rosa')]
        if ids: out[w + '/' + t] = ids
json.dump(out, open(os.path.join(d, 'fotos_temas.json'), 'w'), separators=(',', ':'))
print(len(out), 'temas', sum(map(len, out.values())), 'fotos')
