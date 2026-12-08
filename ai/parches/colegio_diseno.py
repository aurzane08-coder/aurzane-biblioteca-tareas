"""Panel del colegio entero con diseño (08/12/2026, skill diseno-aurzane): nada blanco ni plano, de arriba abajo.
- Cabecera con foto real y capa verde, escudo y selector de colegio.
- Cifras en cuatro colores con icono (azul, ámbar, violeta, naranja).
- «Invita a tus estudiantes» en bloque verde AURZANE con pasos en chips y el QR sobre blanco.
- «Tus estudiantes» con banda de foto, avatares de color con iniciales y avisos de privacidad en caja con icono.
- «Intereses», «Personaliza» y «Escríbenos» (con foto) teñidos; nota de administración en caja ámbar.
Fotos (banco AURZANE, Unsplash) distintas de las del canal, ninguna se repite.
Repetible: el bloque marcado se cambia entero. Copia previa en ovp.aurzane.com/eliminar/colegio-diseno-FECHA/."""
import os, sys, re, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
f = os.path.join(base, 'ovp.aurzane.com', 'public_html', 'colegio.html')
U = 'https://images.unsplash.com/'
FOTO_CAB = U + 'photo-1564981797816-1043664bf78d?auto=format&fit=crop&w=1800&q=70'     # Drahomír Hugo Posteby-Mach (biblioteca)
FOTO_EST = U + 'photo-1633940907831-945322bc60f3?auto=format&fit=crop&w=1600&q=70'     # sq lim (estudiante escribiendo)
FOTO_ESC = U + 'photo-1455390582262-044cdead277a?auto=format&fit=crop&w=900&q=70'      # Aaron Burden (pluma)


def ico(d):   # icono SVG como máscara CSS (toma el color del elemento)
    return "url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>" + d + "</svg>\")"


I_EST = ico("<circle cx='9' cy='8' r='3.5'/><path d='M2 20c0-3.5 3-6 7-6s7 2.5 7 6M16 4a3.5 3.5 0 010 7M22 20c0-3-2-5-5-5.7'/>")
I_CUR = ico("<circle cx='12' cy='12' r='9'/><path d='M12 7v5l3 2'/>")
I_FIN = ico("<path d='M22 10L12 5 2 10l10 5 10-5z'/><path d='M6 12v5c0 1.7 2.7 3 6 3s6-1.3 6-3v-5'/>")
I_COM = ico("<path d='M4 12v7a1 1 0 001 1h14a1 1 0 001-1v-7M16 6l-4-4-4 4M12 2v13'/>")
I_CAN = ico("<rect x='4' y='11' width='16' height='10' rx='2'/><path d='M8 11V7a4 4 0 018 0v4'/>")
I_PER = ico("<circle cx='13.5' cy='6.5' r='1.5'/><circle cx='17.5' cy='10.5' r='1.5'/><circle cx='8.5' cy='7.5' r='1.5'/><circle cx='6.5' cy='12.5' r='1.5'/><path d='M12 2a10 10 0 000 20c1 0 2-.8 2-2 0-.5-.2-1-.5-1.3-.3-.4-.5-.8-.5-1.2 0-1 .8-2 2-2h2.3A5.7 5.7 0 0022 10c0-4.4-4.5-8-10-8z'/>")

CSS = """
/* ===== panel del colegio con diseño (colegio_diseno.py) ===== */
.cab{position:relative;overflow:hidden;border-radius:22px;padding:34px 30px 30px;min-height:210px;align-items:flex-end;background:#16392E url('FOTO_CAB') center 40%/cover;color:#fff;margin-bottom:22px}
.cab::before{content:"";position:absolute;inset:0;background:linear-gradient(100deg,rgba(15,36,29,.96) 0%,rgba(15,36,29,.84) 50%,rgba(15,36,29,.5) 100%)}
.cab>*{position:relative;z-index:1}
.cab h1{color:#fff;font-size:clamp(1.7rem,3.4vw,2.5rem)}
.cab p{color:#E7E4DC!important;font-size:.94rem}
.cab img{width:72px;height:72px;box-shadow:0 10px 26px -12px rgba(0,0,0,.6)}
.cab select{background:rgba(255,255,255,.12);color:#fff;border:1px solid rgba(255,255,255,.3);backdrop-filter:blur(6px)}
.cab select option{color:#0E1513}
.cab .credito{position:absolute;top:10px;right:14px;z-index:1;font-size:.66rem;color:rgba(255,255,255,.8);background:rgba(10,20,16,.5);padding:2px 8px;border-radius:99px}
.kpi{position:relative;--c:#2457B0;--s:#A9C6F5;background:color-mix(in srgb,var(--c) 9%,var(--navy-2));border:1px solid color-mix(in srgb,var(--c) 28%,transparent);border-left:5px solid var(--c);padding:18px 18px 16px 18px}
.kpi::after{content:"";position:absolute;right:16px;top:16px;width:26px;height:26px;background:var(--c);-webkit-mask:var(--i) center/contain no-repeat;mask:var(--i) center/contain no-repeat;opacity:.9}
.kpi b{color:var(--c)!important;font-size:2.3rem!important}
.kpi:nth-child(1){--c:#2457B0;--s:#A9C6F5;--i:I_EST}
.kpi:nth-child(2){--c:#7A5B00;--s:#F2D06B;--i:I_CUR}
.kpi:nth-child(3){--c:#6A41C4;--s:#C9B2F7;--i:I_FIN}
.kpi:nth-child(4){--c:#A84B0C;--s:#F5A05A;--i:I_COM}
html:not(.az-claro) .kpi,html[data-tema="oscuro"] .kpi{--c:var(--s)}
section.caja[aria-labelledby="tInv"]{background:#16392E;border-color:#16392E;color:#F5F3EE;position:relative;overflow:hidden}
section.caja[aria-labelledby="tInv"] h2{color:#fff;font-size:1.5rem}
section.caja[aria-labelledby="tInv"] p{color:#E7E4DC!important}
section.caja[aria-labelledby="tInv"] .enlace input{background:#F7F4EC;color:#0E1513;border-color:#F7F4EC}
section.caja[aria-labelledby="tInv"] .btn-p{background:#F2D06B;color:#0E1513}
section.caja[aria-labelledby="tInv"] .pasos li{background:rgba(255,255,255,.09);border:1px solid rgba(255,255,255,.16);color:#F1EEE6}
section.caja[aria-labelledby="tInv"] .pasos li::before{background:#F2D06B;color:#0E1513}
section.caja[aria-labelledby="tInv"] #qr{box-shadow:0 14px 30px -14px rgba(0,0,0,.6)}
.cd-banda{position:relative;overflow:hidden;margin:-24px -24px 18px;padding:30px 24px 22px;min-height:150px;display:flex;flex-direction:column;justify-content:flex-end;background:#16392E url('FOTO_EST') center 35%/cover}
.cd-banda::before{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(15,36,29,.95),rgba(15,36,29,.6))}
.cd-banda>*{position:relative;z-index:1}
.cd-banda h2{color:#fff!important;font-size:1.5rem!important}
.cd-banda p{color:#E7E4DC!important;margin:4px 0 0!important}
.cd-banda .credito{position:absolute;right:12px;top:8px;font-size:.64rem;color:rgba(255,255,255,.78)}
.cd-av{display:inline-flex;width:34px;height:34px;border-radius:50%;align-items:center;justify-content:center;color:#fff;font:700 .78rem 'Instrument Sans',sans-serif;margin-right:10px;vertical-align:middle;flex:none}
#tabla tr:hover td{background:color-mix(in srgb,#2457B0 5%,transparent)}
.aviso-priv{position:relative;background:color-mix(in srgb,#2457B0 7%,var(--navy-2));border-left:4px solid #2457B0;border-radius:12px;padding:10px 14px 10px 40px!important;margin-top:10px}
.aviso-priv:empty{display:none}
.aviso-priv::before{content:"";position:absolute;left:13px;top:12px;width:17px;height:17px;background:#2457B0;-webkit-mask:I_CAN center/contain no-repeat;mask:I_CAN center/contain no-repeat}
html:not(.az-claro) .aviso-priv,html[data-tema="oscuro"] .aviso-priv{border-left-color:#A9C6F5}
html:not(.az-claro) .aviso-priv::before,html[data-tema="oscuro"] .aviso-priv::before{background:#A9C6F5}
#cajaEsc .aviso-priv,#cajaPer .aviso-priv,#cajaInt .aviso-priv{background:none;border-left:0;padding:0!important;margin-top:4px}
#cajaEsc .aviso-priv::before,#cajaPer .aviso-priv::before,#cajaInt .aviso-priv::before{display:none}
#cajaInt{background:color-mix(in srgb,#6A41C4 7%,var(--navy-2));border-left:5px solid #6A41C4}
#cajaPer{background:color-mix(in srgb,#7A5B00 8%,var(--navy-2));border-left:5px solid #C98A0B}
#cajaPer summary{cursor:pointer;list-style:none;display:flex;align-items:center;gap:12px}
#cajaPer summary::-webkit-details-marker{display:none}
#cajaPer summary::before{content:"";width:38px;height:38px;border-radius:50%;flex:none;background:#C98A0B;-webkit-mask:I_PER center/58% no-repeat;mask:I_PER center/58% no-repeat}
#cajaPer summary::after{content:"Abrir";margin-left:auto;font:600 .82rem 'Instrument Sans',sans-serif;border:1px solid #C98A0B;border-radius:99px;padding:6px 14px;color:var(--ink)}
#perDet[open] summary::after{content:"Cerrar"}
#cajaEsc{display:grid;grid-template-columns:minmax(220px,.75fr) minmax(0,1.25fr);padding:0;overflow:hidden;column-gap:0}
#cajaEsc::before{content:"";grid-column:1;grid-row:1/span 3;min-height:260px;background:#16392E url('FOTO_ESC') center/cover;box-shadow:inset -140px 0 120px -100px rgba(15,36,29,.6)}
#cajaEsc>*{grid-column:2;margin-left:26px!important;margin-right:26px!important}
#cajaEsc>h2{margin-top:24px}
#cajaEsc>form{margin-bottom:24px}
html.az-claro:not([data-tema="oscuro"]){--ok:#2F6B22}
.per-drop{background:color-mix(in srgb,#A9C6F5 14%,var(--navy-2))!important;border:2px dashed color-mix(in srgb,#2457B0 45%,transparent)!important;color:var(--ink)!important}
.per-drop span{color:var(--ink-2,var(--ink))!important}
.per-drop u{text-decoration:none;font-weight:700;color:var(--gold)}
.cd-ses{display:flex;align-items:center;gap:10px;flex-wrap:wrap;background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.25);border-radius:12px;padding:6px 6px 6px 12px;backdrop-filter:blur(6px)}
.cd-ses .cd-mail{font-size:.8rem;color:#E7E4DC;max-width:220px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.cd-ses button{background:#F7F4EC;color:#0E1513;border:0;border-radius:9px;padding:8px 14px;font:700 .82rem 'Instrument Sans',sans-serif;cursor:pointer;min-height:36px}
.cd-ses button:hover{background:#fff}
.cd-aviso-ses{position:fixed;left:50%;bottom:22px;transform:translateX(-50%);z-index:1000;background:#F7F4EC;color:#0E1513;border-radius:12px;padding:12px 16px;font:600 .9rem 'Instrument Sans',sans-serif;box-shadow:0 14px 34px -10px rgba(0,0,0,.6);display:flex;gap:12px;align-items:center}
.cd-aviso-ses button{background:#16392E;color:#fff;border:0;border-radius:9px;padding:8px 12px;font:700 .82rem 'Instrument Sans',sans-serif;cursor:pointer}
#admNota{background:color-mix(in srgb,#C98A0B 12%,var(--navy-2));border-left:5px solid #C98A0B}
#admNota a{font-weight:600}
@media (max-width:760px){.cab{padding:26px 18px 20px}.cab select{margin-left:0;width:100%}.cd-ses{width:100%;justify-content:space-between}
  #cajaEsc{grid-template-columns:1fr}#cajaEsc::before{grid-row:auto;min-height:150px}#cajaEsc>*{grid-column:1}
  .cd-banda{margin:-24px -24px 16px}}
"""
for k, v in {'FOTO_CAB': FOTO_CAB, 'FOTO_EST': FOTO_EST, 'FOTO_ESC': FOTO_ESC, 'I_EST': I_EST, 'I_CUR': I_CUR, 'I_FIN': I_FIN, 'I_COM': I_COM, 'I_CAN': I_CAN, 'I_PER': I_PER}.items():
    CSS = CSS.replace(k, v)

JS = """
(function () {   /* panel del colegio con diseño: banda con foto en «Tus estudiantes», crédito de la cabecera y avatares */
  var d = document;
  function iniciales(n) { var p = String(n || '?').trim().split(/\\s+/); return ((p[0] || '?')[0] + (p[1] ? p[1][0] : '')).toUpperCase(); }
  var AV = ['#2457B0', '#6A41C4', '#A84B0C', '#1F6B52', '#7A5B00', '#8A3B5E'];
  function color(n) { var h = 0; String(n || '').split('').forEach(function (c) { h = (h * 31 + c.charCodeAt(0)) >>> 0; }); return AV[h % AV.length]; }
  function montar() {
    var cab = d.querySelector('.cab');
    if (cab && !cab.querySelector('.credito')) { var c = d.createElement('span'); c.className = 'credito'; c.textContent = 'Foto: Drahomír Hugo Posteby-Mach / Unsplash'; cab.appendChild(c); }
    var t = d.getElementById('tEst'), caja = t && t.closest('.caja');
    if (caja && !caja.querySelector('.cd-banda')) {
      var b = d.createElement('div'); b.className = 'cd-banda';
      var p = t.nextElementSibling; caja.insertBefore(b, t); b.appendChild(t); if (p && p.tagName === 'P') b.appendChild(p);
      var cr = d.createElement('span'); cr.className = 'credito'; cr.textContent = 'Foto: sq lim / Unsplash'; b.appendChild(cr);
    }
    var esc = d.getElementById('cajaEsc');
    if (esc && !esc.dataset.cred) { esc.dataset.cred = 1; esc.setAttribute('title', ''); }
    avatares();
  }
  function avatares() {
    var tb = d.getElementById('tabla'); if (!tb) return;
    tb.querySelectorAll('tr').forEach(function (tr) {
      var td = tr.querySelector('td'); if (!td || td.colSpan > 1 || td.querySelector('.cd-av')) return;
      var nom = (td.innerText || '').trim().split('\\n')[0]; if (!nom) return;
      var s = d.createElement('span'); s.className = 'cd-av'; s.style.background = color(nom); s.setAttribute('aria-hidden', 'true'); s.textContent = iniciales(nom);
      td.style.whiteSpace = 'nowrap'; td.insertBefore(s, td.firstChild);
    });
  }
  /* Sesión: correo de quien entra, botón «Cerrar sesión» y cierre automático tras 45 min sin usar el panel
     (datos de menores en ordenadores compartidos del colegio). Avisa 2 min antes. */
  var INACT = 45 * 60e3, AVISO = 2 * 60e3, ultima = Date.now(), cli = null, avisoEl = null;
  function cliente() { if (!cli && window.crearClienteAurzaneID) { try { cli = crearClienteAurzaneID('https://chtfpqwrrarfdjcivlad.supabase.co', 'sb_publishable___1v6VjDew0l8uGfMyb9Nw_YyCLTPPw'); } catch (e) {} } return cli; }
  async function salir(motivo) {
    try { var c = cliente(); if (c) await c.auth.signOut(); } catch (e) {}
    location.replace('https://aurzane.com/mi-aurzane.html?' + (motivo ? 'motivo=' + motivo + '&' : '') + 'next=' + encodeURIComponent('https://ovp.aurzane.com/colegio.html'));
  }
  function sesion() {
    var cab = d.querySelector('.cab'); if (!cab || cab.querySelector('.cd-ses')) return;
    var b = d.createElement('div'); b.className = 'cd-ses';
    b.innerHTML = '<span class="cd-mail"></span><button type="button">Cerrar sesión</button>';
    cab.appendChild(b);
    b.querySelector('button').onclick = function () { this.disabled = true; this.textContent = 'Cerrando…'; salir(''); };
    var c = cliente();
    if (c) c.auth.getSession().then(function (r) { var u = r && r.data && r.data.session && r.data.session.user; b.querySelector('.cd-mail').textContent = u ? u.email : ''; }).catch(function () {});
  }
  ['click', 'keydown', 'mousemove', 'scroll', 'touchstart'].forEach(function (ev) { d.addEventListener(ev, function () { ultima = Date.now(); if (avisoEl) { avisoEl.remove(); avisoEl = null; } }, { passive: true }); });
  setInterval(function () {
    var pasado = Date.now() - ultima;
    if (pasado >= INACT) salir('inactividad');
    else if (pasado >= INACT - AVISO && !avisoEl) {
      avisoEl = d.createElement('div'); avisoEl.className = 'cd-aviso-ses'; avisoEl.setAttribute('role', 'alert');
      avisoEl.innerHTML = '<span>Por seguridad, la sesión se cerrará en 2 minutos si no usas el panel.</span><button type="button">Seguir aquí</button>';
      d.body.appendChild(avisoEl);
    }
  }, 20e3);
  /* Si la cuenta no tiene acceso al panel (#estado visible), también puede cerrar sesión desde ahí */
  function sesionEstado() {
    var e = d.getElementById('estado'); if (!e || e.hidden || e.querySelector('.cd-salir')) return;
    var c = cliente(); if (!c) return;
    c.auth.getSession().then(function (r) {
      if (!(r && r.data && r.data.session)) return;
      var b = d.createElement('p'); b.className = 'cd-salir'; b.style.marginTop = '14px';
      b.innerHTML = '<button type="button" class="btn">Cerrar sesión</button>';
      b.querySelector('button').onclick = function () { salir(''); };
      e.appendChild(b);
    }).catch(function () {});
  }
  function iniciar() { montar(); sesion(); setTimeout(sesionEstado, 2500); }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', iniciar); else iniciar();
  var tb = d.getElementById('tabla'); if (tb && window.MutationObserver) new MutationObserver(avatares).observe(tb, { childList: true });
})();
"""
INI, FIN = '<!-- colegio-diseno:inicio -->', '<!-- colegio-diseno:fin -->'
s = open(f, encoding='utf-8').read(); s0 = s
s = re.sub(re.escape(INI) + r'.*?' + re.escape(FIN) + r'\n?', '', s, flags=re.S)
bloque = INI + '<style id="colegio-diseno">' + CSS + '</style><script>' + JS + '</script>' + FIN + '\n'
s = s.replace('</body>', bloque + '</body>', 1)
if s != s0:
    copia = os.path.join(base, 'ovp.aurzane.com', 'eliminar', 'colegio-diseno-' + hoy, 'colegio.html')
    if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(f, copia)
    open(f + '.tmp', 'w', encoding='utf-8').write(s); os.replace(f + '.tmp', f); print('colegio.html: panel con diseño')
else:
    print('colegio.html sin cambios')
