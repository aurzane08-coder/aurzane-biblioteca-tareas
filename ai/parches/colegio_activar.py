"""Panel del colegio (07/12/2026): cada acceso se activa una vez con el enlace personal del correo de bienvenida
(colegio.html?activar=...) o entrando con Google, y queda atado a esa cuenta (ovp-panel/colegios8.sql).
Así nadie puede ver un colegio solo por crear antes una cuenta con el correo del DECE.
Repetible (marcador). Copia previa en ovp.aurzane.com/eliminar/colegio-activar-FECHA/."""
import os, sys, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
pub = os.path.join(base, 'ovp.aurzane.com', 'public_html')
f = os.path.join(pub, 'colegio.html'); s = open(f, encoding='utf-8').read(); s0 = s

ANT = "      var q = await sb.rpc('colegio_mis_colegios');\n      if (q.error) {"
NUEVO = """      /* colegio-activar */
      var tokAct = new URLSearchParams(location.search).get('activar'), nAct = 0;
      try { var ra = await sb.rpc('colegio_activar', { p_token: tokAct || null }); nAct = (ra && ra.data) || 0; } catch (e) {}
      if (tokAct) { try { history.replaceState(null, '', location.pathname); } catch (e) {} }
      var q = await sb.rpc('colegio_mis_colegios');
      if (q.error) {"""
if '/* colegio-activar */' not in s:
    if ANT in s: s = s.replace(ANT, NUEVO, 1)
    else: print('AVISO: no encuentro dónde activar el acceso en colegio.html')

ANT2 = """      if (!COLS.length) {
        vacio('Esta cuenta no está vinculada a ningún colegio',"""
NUEVO2 = """      if (!COLS.length) {
        var pend = false; try { pend = !!(await sb.rpc('colegio_pendiente')).data; } catch (e) {}
        if (pend) {   /* colegio-activar: aprobado pero sin activar con esta cuenta */
          vacio(tokAct ? 'Este enlace no es para esta cuenta' : 'Falta activar tu acceso',
            (tokAct ? 'El enlace de activación es personal y no coincide con ' + E(s.user.email) + ', o ya se usó con otra cuenta. ' : 'Tu acceso está aprobado, pero por seguridad se activa una sola vez. ')
            + 'Abre el botón «Activar mi acceso al panel» del correo «Ya tienes acceso a AURZANE OVP» que recibió ' + E(s.user.email) + ', con esta misma cuenta. Si entras con Google con ese correo, se activa solo. Si no encuentras el correo, revisa el correo no deseado o escríbenos a hola@aurzane.com.',
            '<a class="btn btn-g" href="mailto:hola@aurzane.com?subject=' + encodeURIComponent('Activar acceso al panel del colegio') + '">Escribir a AURZANE</a>');
          return;
        }
        vacio('Esta cuenta no está vinculada a ningún colegio',"""
if 'aprobado pero sin activar con esta cuenta' not in s:
    if ANT2 in s: s = s.replace(ANT2, NUEVO2, 1)
    else: print('AVISO: no encuentro el aviso de cuenta sin colegio en colegio.html')

if s != s0:
    copia = os.path.join(base, 'ovp.aurzane.com', 'eliminar', 'colegio-activar-' + hoy, 'colegio.html')
    if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(f, copia)
    open(f, 'w', encoding='utf-8').write(s); print('colegio.html: acceso que se activa con el enlace personal')
else:
    print('colegio.html sin cambios')
