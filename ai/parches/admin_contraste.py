"""Admin · contraste en modo claro (14/12/2026): el cuadro «Pedir una reparación» de AURZANE AI tenía un fondo gris oscuro
fijo y el texto de ejemplo no se leía; la etiqueta «estudio» tenía texto claro fijo. Pasan a las variables del tema.
Además, el resumen de OVP de Inicio ya no dice «Sin datos de OVP» mientras carga.
Repetible. Copia previa en aurzane.com/eliminar/admin-contraste-FECHA/."""
import os, sys, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
f = os.path.join(base, 'aurzane.com', 'public_html', 'admin.html')
s = open(f, encoding='utf-8').read(); s0 = s
CAMBIOS = [
    ('.ai-pedir textarea,.ai-pedir input{width:100%;background:rgba(20,28,25,.55);',
     '.ai-pedir textarea,.ai-pedir input{width:100%;background:var(--navy-2);'),
    ('.ai-chip.estudio{background:rgba(134,168,255,.16);color:#C8D4CF}',
     '.ai-chip.estudio{background:rgba(134,168,255,.16);color:var(--bone)}'),
    # «OVP: del registro al resultado» decía «Sin datos de OVP» al abrir el panel: lee las tarjetas de OVP, que llegan después.
    # Ahora dice que está cargando y se vuelve a pintar en cuanto llegan esas tarjetas.
    ('\'<p class="in-vacio">Sin datos de OVP.</p>\'', '\'<p class="in-vacio">Cargando los datos de OVP…</p>\''),
    ('setTimeout(datos, 2500); setInterval(pintar, 15000);',
     'setTimeout(datos, 2500); setInterval(pintar, 15000); (function(){ var k = document.getElementById(\'kpiRow\'), t; if(k) new MutationObserver(function(){ clearTimeout(t); t = setTimeout(function(){ try { pintar(); } catch(e){} }, 500); }).observe(k, { childList: true, subtree: true, characterData: true }); })();'),
    # el texto de «Cuentas por borrar» seguía explicando el borrado a mano en Supabase y el antiguo botón «Hecho»
    ('Para borrar: abre <a href="https://supabase.com/dashboard/project/chtfpqwrrarfdjcivlad/auth/users" target="_blank" rel="noopener" style="color:var(--gold-light)">Usuarios de Supabase</a>, busca el correo, elimina el usuario y pulsa «Hecho» aquí. Si la cuenta tiene datos de OVP, revísalos antes.',
     'Para borrar, pulsa «Borrar cuenta» en su fila y confirma: se borran la cuenta AURZANE ID y los datos de las apps, sin pasar por Supabase. Si la cuenta tiene datos de OVP, revísalos antes.'),
]
for viejo, nuevo in CAMBIOS:
    if nuevo not in s and viejo in s: s = s.replace(viejo, nuevo, 1)
EXTRA = '<style id="azContrasteAI">.ai-pedir textarea::placeholder,.ai-pedir input::placeholder{color:color-mix(in srgb,var(--bone) 55%,transparent)}</style>'
if 'azContrasteAI' not in s: s = s.replace('</head>', EXTRA + '</head>', 1)
if s != s0:
    copia = os.path.join(base, 'aurzane.com', 'eliminar', 'admin-contraste-' + hoy, 'admin.html')
    if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(f, copia)
    open(f + '.tmp', 'w', encoding='utf-8').write(s); os.replace(f + '.tmp', f); print('admin.html: contraste de AURZANE AI en modo claro')
else:
    print('admin.html sin cambios')
