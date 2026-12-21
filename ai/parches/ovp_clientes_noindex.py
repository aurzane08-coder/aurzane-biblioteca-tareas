"""Tests de OVP (21/12/2026): ovp.aurzane.com/*-cliente.html (Holland, CHASIDE, AF5, aptitudes, CHTE) son los tests de orientación
vocacional que cualquiera puede hacer, así que deben salir en Google (decisión de Adrian). Este parche:
  - quita el noindex que se puso por error ese mismo día;
  - añade al final un pie discreto con enlaces a privacidad, cookies, aviso legal y contacto (lo pide AdSense), si la página no lo tiene.
Repetible. Copia previa en aurzane.com/eliminar/ovp-clientes-FECHA/."""
import os, sys, re, glob, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
raiz = os.path.join(base, 'ovp.aurzane.com', 'public_html'); n = 0
PIE = ('<footer class="az-pie-ovp" style="max-width:1100px;margin:40px auto 24px;padding:16px 20px;border-top:1px solid rgba(127,127,127,.25);'
       'font:14px/1.5 system-ui,sans-serif;display:flex;flex-wrap:wrap;gap:8px 18px;justify-content:center;opacity:.85">'
       '<span>© AURZANE · Orientación vocacional</span><a href="https://aurzane.com/privacidad.html" style="color:inherit;text-decoration:none">Privacidad</a>'
       '<a href="https://aurzane.com/cookies.html" style="color:inherit;text-decoration:none">Cookies</a><a href="https://aurzane.com/aviso-legal.html" style="color:inherit;text-decoration:none">Aviso legal</a>'
       '<a href="https://aurzane.com/contacto.html" style="color:inherit;text-decoration:none">Contacto</a></footer>')
for f in sorted(glob.glob(os.path.join(raiz, '*-cliente.html'))):
    t0 = t = open(f, encoding='utf-8', errors='ignore').read()
    t = t.replace('\n<meta name="robots" content="noindex,follow">', '', 1)
    if 'az-pie-ovp' not in t and not re.search(r'privacidad', t, re.I) and '</body>' in t:
        t = t.replace('</body>', PIE + '\n</body>', 1)
    if t == t0: continue
    copia = os.path.join(base, 'aurzane.com', 'eliminar', 'ovp-clientes-' + hoy + '-b', os.path.basename(f))
    os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(f, copia)
    open(f + '.tmp', 'w', encoding='utf-8').write(t); os.replace(f + '.tmp', f); n += 1
print('OVP: tests en Google con enlaces legales', n)
