"""Admin · Peticiones de borrado de cuenta de las apps (13/12/2026, auditoría de la app): el botón «Hecho» pasa a ser
«Borrar cuenta», que borra de verdad los datos de las apps y la cuenta AURZANE ID (función admin_borrar_cuenta de
aurzane-apps/docs/supabase/app_mantenimiento.sql), con confirmación en la propia fila (sin alert ni confirm).
Repetible. Copia previa en aurzane.com/eliminar/admin-borrar-cuenta-FECHA/."""
import os, sys, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
f = os.path.join(base, 'aurzane.com', 'public_html', 'admin.html')
s = open(f, encoding='utf-8').read(); s0 = s
VIEJO_BTN = 'data-borr="${x.id}">Hecho</button>'
NUEVO_BTN = 'data-borr="${x.id}">Borrar cuenta</button>'
VIEJO_JS = "cuerpo.querySelectorAll('[data-borr]').forEach(b => b.onclick = async () => { b.disabled = true; const r = await sb.from('app_solicitudes_borrado').update({ atendido: new Date().toISOString() }).eq('id', +b.dataset.borr); if(r.error){ b.disabled = false; alert(r.error.message); } else renderBorrados(); });"
NUEVO_JS = ("cuerpo.querySelectorAll('[data-borr]').forEach(b => b.onclick = async () => {"
            " if(!b.dataset.ok){ b.dataset.ok = '1'; b.textContent = 'Confirmar: se borra para siempre'; b.style.background = 'var(--danger,#B3261E)'; b.style.color = '#fff'; setTimeout(() => { if(b.isConnected && !b.disabled){ delete b.dataset.ok; b.textContent = 'Borrar cuenta'; b.style.background = ''; b.style.color = ''; } }, 6000); return; }"
            " b.disabled = true; b.textContent = 'Borrando…';"
            " const r = await sb.rpc('admin_borrar_cuenta', { p_id: +b.dataset.borr });"
            " if(r.error){ b.disabled = false; delete b.dataset.ok; b.textContent = 'Borrar cuenta'; b.style.background = ''; b.style.color = ''; const td = b.closest('td'); let m = td.querySelector('.borr-msg'); if(!m){ m = document.createElement('div'); m.className = 'borr-msg'; m.style.cssText = 'color:var(--danger,#B3261E);font-size:.8rem;margin-top:4px'; td.appendChild(m); } m.textContent = r.error.message; }"
            " else renderBorrados(); });")
if NUEVO_JS not in s:
    assert VIEJO_JS in s, 'código de borrados no encontrado'
    s = s.replace(VIEJO_JS, NUEVO_JS, 1)
if NUEVO_BTN not in s:
    assert VIEJO_BTN in s, 'botón no encontrado'
    s = s.replace(VIEJO_BTN, NUEVO_BTN, 1)
if s != s0:
    copia = os.path.join(base, 'aurzane.com', 'eliminar', 'admin-borrar-cuenta-' + hoy, 'admin.html')
    if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(f, copia)
    open(f + '.tmp', 'w', encoding='utf-8').write(s); os.replace(f + '.tmp', f); print('admin.html: borrar cuenta con un botón')
else:
    print('admin.html sin cambios')
