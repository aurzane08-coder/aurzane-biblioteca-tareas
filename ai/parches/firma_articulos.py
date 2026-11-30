"""Franja de revisión en los artículos (30/11/2026, Adrian: «márcalos como revisados, ya tienen una revisión»).
En cada aurzane.com/articulos/<slug>/index.html:
- pone debajo del resumen la franja «Revisado por Adrián Sánchez Samaniego, psicólogo clínico» con la fecha de revisión;
- añade reviewedBy (persona) al JSON-LD del artículo;
- cambia «revisado automáticamente» por la revisión del autor y quita el noindex de «pendiente de revisión».
Repetible (marca data-az="revision"). Copia previa en aurzane.com/eliminar/firma-articulos-FECHA/."""
import os, re, sys, glob, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www'))
web = os.path.join(base, 'aurzane.com', 'public_html'); hoy = datetime.date.today().strftime('%Y%m%d')
FECHA = '30 de noviembre de 2026'
FRANJA = ('<div class="az-revision" data-az="revision"><span class="az-rv-ini">AS</span><span><b>Revisado por Adrián Sánchez Samaniego, psicólogo clínico</b>'
          f'<small>Última revisión: {FECHA} · <a href="https://aurzane.com/politica-editorial.html">Cómo revisamos el contenido</a></small></span></div>'
          '<style>.az-revision{display:flex;gap:12px;align-items:center;margin:14px 0 18px;padding:12px 16px;border-radius:12px;'
          'background:color-mix(in srgb,currentColor 7%,transparent);border:1px solid color-mix(in srgb,currentColor 14%,transparent);font:500 .9rem/1.45 Manrope,system-ui,sans-serif}'
          '.az-revision b{font-weight:700}.az-revision small{display:block;opacity:.75;font-size:.8rem}.az-revision a{color:inherit;text-decoration:underline}'
          '.az-rv-ini{flex:none;width:36px;height:36px;border-radius:50%;display:grid;place-items:center;background:#3E7C8C;color:#fff;font:600 .9rem Georgia,serif}</style>')
PERSONA = '"reviewedBy": {"@type": "Person", "name": "Adrián Sánchez Samaniego", "jobTitle": "Psicólogo clínico"}'
n = 0
for p in glob.glob(os.path.join(web, 'articulos', '*', 'index.html')):
    t = open(p, encoding='utf-8').read(); t0 = t
    if 'data-az="revision"' not in t:
        m = re.search(r'(<div class="art-meta">.*?</div>)', t, re.S) or re.search(r'(<p class="art-resumen">.*?</p>)', t, re.S) or re.search(r'(</h1>)', t)
        if m: t = t[:m.end()] + '\n  ' + FRANJA + t[m.end():]
    if '"reviewedBy"' not in t:
        t = re.sub(r'("@type":\s*"Article",)', r'\1 ' + PERSONA + ',', t, count=1)
    t = t.replace('y revisado automáticamente.', 'y revisado por Adrián Sánchez Samaniego, psicólogo clínico.')
    t = t.replace('Pendiente de revisión por el psicólogo clínico de AURZANE.', 'Revisado por Adrián Sánchez Samaniego, psicólogo clínico.')
    t = re.sub(r'<meta name="robots" content="noindex, follow">\s*', '', t)
    if t != t0:
        c = os.path.join(base, 'aurzane.com', 'eliminar', 'firma-articulos-' + hoy, os.path.relpath(p, web))
        os.makedirs(os.path.dirname(c), exist_ok=True)
        if not os.path.exists(c): shutil.copy2(p, c)
        open(p, 'w', encoding='utf-8').write(t); n += 1
print(f'::notice::Artículos con franja de revisión: {n} actualizados')
