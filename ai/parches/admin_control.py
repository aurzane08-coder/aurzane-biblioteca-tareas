"""Panel de admin, fases 1 a 5 de la auditoría del 15/12/2026, sobre el admin.html vivo. Repetible: sustituye su bloque.

1. Arreglos: el inicio nombra cada aviso y da su botón; aviso viejo de Usuarios oculto cuando la función ya responde;
   la OVP es gratis (el plan «Premium» se muestra como «Gratis, todas»); entradas de prueba de Configuración plegadas.
2. Vigilancia: secciones Automatizaciones (GitHub de los repositorios) y Campaña a colegios, con avisos en Inicio.
3. Orden y diseño: seis áreas en el menú, menú lateral navy y dorado en los dos modos, cabecera con foto real en cada
   sección (sin repetir), fondo con color, acciones rápidas en Inicio y barra inferior en el móvil.
4. Vídeos y cursos: lecciones con vídeo (miniatura, duración, Shorts, revisor de diseño) y botón para generar las demás.
5. Apps: estado de cada app, compilaciones (con EXPO_TOKEN), errores y peticiones de borrado desde la app.
Los datos los da aurzane.com/panel/control.php (solo administradores); las acciones las ejecutan los trabajadores de
GitHub (control.yml). No cambia ninguna función ni dato existente. Copia previa en aurzane.com/eliminar/admin-control-FECHA/."""
import os, re, sys, shutil, datetime, json
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
f = os.path.join(base, 'aurzane.com', 'public_html', 'admin.html')
s = open(f, encoding='utf-8').read()
t = re.sub(r'<style id="azControl">.*?</style>\n', '', s, flags=re.S)
t = re.sub(r'<script id="azControlJs">.*?</script>\n', '', t, flags=re.S)

# --- fase 1: la OVP es gratis (los datos no cambian: «premium» = todas las evaluaciones)
t = t.replace("const PLAN_NAMES = { basico:'Básico', completo:'Completo', premium:'Premium' };",
              "const PLAN_NAMES = { basico:'Básico (antiguo)', completo:'Completo (antiguo)', premium:'Gratis, todas' };")
t = t.replace('<option value="premium">Premium</option>', '<option value="premium">Gratis, todas las evaluaciones</option>')
t = t.replace('Se genera solo cuando todos los tests del plan del cliente estén completados (varía según Básico/Completo/Premium, ver la pestaña "Reactivos" para el detalle por plan).',
              'Se genera solo cuando el cliente completa todas sus evaluaciones activadas. La OVP es gratis: todas las evaluaciones para todos.')

# --- fotos de cabecera: reales (banco de AURZANE, Unsplash), sin personas ni rosa, sin repetir entre secciones
# Elegidas del banco de AURZANE (banco/banco.json) el 15/12/2026: objetos y paisajes, sin personas ni rosa, sin repetir.
FOTOS = {"resumen": {"u": "https://images.unsplash.com/photo-1563693998336-93c10e5d8f91?w=1600&q=70&auto=format&fit=crop", "a": "Amel Majanovic"}, "clientes": {"u": "https://images.unsplash.com/photo-1506744038136-46273834b3fb?w=1600&q=70&auto=format&fit=crop", "a": "Bailey Zindel"}, "colegios": {"u": "https://images.unsplash.com/photo-1562774053-701939374585?w=1600&q=70&auto=format&fit=crop", "a": "Michael Marsh"}, "campana": {"u": "https://images.unsplash.com/photo-1667831083048-4ddd6a8cd4db?w=1600&q=70&auto=format&fit=crop", "a": "Oona Ahonen"}, "reactivos": {"u": "https://images.unsplash.com/photo-1462642109801-4ac2971a3a51?w=1600&q=70&auto=format&fit=crop", "a": "Aaron Burden"}, "membretes": {"u": "https://images.unsplash.com/photo-1455390582262-044cdead277a?w=1600&q=70&auto=format&fit=crop", "a": "Aaron Burden"}, "personalidad": {"u": "https://images.unsplash.com/photo-1557316655-8715fdecd2d1?w=1600&q=70&auto=format&fit=crop", "a": "Neil Thomas"}, "universidades": {"u": "https://images.unsplash.com/photo-1589982334462-f1cead0e1519?w=1600&q=70&auto=format&fit=crop", "a": "Johnny Briggs"}, "contenido": {"u": "https://images.unsplash.com/photo-1719310469053-8c5c0c6803d3?w=1600&q=70&auto=format&fit=crop", "a": "Bhautik Patel"}, "videos": {"u": "https://images.unsplash.com/photo-1496181133206-80ce9b88a853?w=1600&q=70&auto=format&fit=crop", "a": "Kari Shea"}, "opiniones": {"u": "https://images.unsplash.com/photo-1610116306796-6fea9f4fae38?w=1600&q=70&auto=format&fit=crop", "a": "Gülfer ERGİN"}, "apps": {"u": "https://images.unsplash.com/photo-1461749280684-dccba630e2f6?w=1600&q=70&auto=format&fit=crop", "a": "Ilya Pavlov"}, "ingresos": {"u": "https://images.unsplash.com/photo-1586974710160-55f48f417990?w=1600&q=70&auto=format&fit=crop", "a": "Dan Dennis"}, "patrocinios": {"u": "https://images.unsplash.com/photo-1564981797816-1043664bf78d?w=1600&q=70&auto=format&fit=crop", "a": "Drahomír Hugo Posteby-Mach"}, "resultados": {"u": "https://images.unsplash.com/photo-1597200381847-30ec200eeb9a?w=1600&q=70&auto=format&fit=crop", "a": "uriel"}, "automatizaciones": {"u": "https://images.unsplash.com/photo-1509391366360-2e959784a276?w=1600&q=70&auto=format&fit=crop", "a": "American Public Power Association"}, "reportes": {"u": "https://images.unsplash.com/photo-1488972685288-c3fd157d7c7a?w=1600&q=70&auto=format&fit=crop", "a": "Anders Jildén"}, "ai": {"u": "https://images.unsplash.com/photo-1604313890727-5542ff314405?w=1600&q=70&auto=format&fit=crop", "a": "Talha Hassan"}, "usuarios": {"u": "https://images.unsplash.com/photo-1560518883-ce09059eeffa?w=1600&q=70&auto=format&fit=crop", "a": "Tierra Mallorca"}, "productos": {"u": "https://images.unsplash.com/photo-1612637968894-660373e23b03?w=1600&q=70&auto=format&fit=crop", "a": "Isaac Quesada"}, "configuracion": {"u": "https://images.unsplash.com/photo-1604328698692-f76ea9498e76?w=1600&q=70&auto=format&fit=crop", "a": "Copernico"}, "feature_flags": {"u": "https://images.unsplash.com/photo-1477959858617-67f85cf4f1df?w=1600&q=70&auto=format&fit=crop", "a": "Pedro Lastra"}, "ajustes": {"u": "https://images.unsplash.com/photo-1494783367193-149034c05e8f?w=1600&q=70&auto=format&fit=crop", "a": "Diego Jimenez"}}

CSS = r'''<style id="azControl">
/* Panel AURZANE, fases 1-5 (admin_control, 15/12/2026) */
:root{--az-ovp:#2457B0;--az-ovp-s:#A9C6F5;--az-cont:#6A41C4;--az-cont-s:#C9B2F7;--az-apps:#A84B0C;--az-apps-s:#F5A05A;--az-ing:#7A5B00;--az-ing-s:#F2D06B;--az-vis:#6B5E40;--az-vis-s:#E8DFC9;--az-sis:#3E5A78;--az-sis-s:#B9CBE0;--az-oro:#C9A24B;--az-oro2:#EACF92;--az-navy:#0F1530}
body{background-image:radial-gradient(1100px 520px at 100% -8%,rgba(201,162,75,.13),transparent 62%),radial-gradient(900px 640px at -12% 108%,rgba(36,87,176,.12),transparent 60%)!important;background-attachment:fixed!important}
/* menú lateral navy y dorado, en los dos modos */
.sidebar{background:linear-gradient(180deg,#121A3A 0%,#0B1022 100%)!important;border-right:1px solid rgba(201,162,75,.18)!important}
.sidebar,.sidebar .nav-item{color:#C7CDD6!important}
.sidebar .sidebar-brand a,.sidebar .sidebar-brand span{color:#F5F3EE!important}.sidebar .sidebar-brand .brand-letters{color:var(--az-oro2)!important}
.sidebar .sidebar-brand .tag,.sidebar .sidebar-footer,.sidebar .sidebar-footer *{color:#9aa3b8!important}
.sidebar .nav-item:hover{background:rgba(255,255,255,.06)!important;color:#fff!important}
.sidebar .nav-item.active{background:linear-gradient(90deg,rgba(201,162,75,.22),rgba(201,162,75,.06))!important;color:var(--az-oro2)!important;box-shadow:inset 3px 0 0 var(--az-oro)}
.sidebar .nav-grupo{display:flex!important;align-items:center;gap:8px;color:#EACF92!important;opacity:.9!important;font-size:.74rem!important;font-weight:700!important;margin:18px 14px 6px!important;cursor:pointer;user-select:none}
.sidebar .nav-grupo i{width:8px;height:8px;border-radius:50%;flex:none}
.sidebar .nav-grupo:after{content:"▾";margin-left:auto;opacity:.6}.sidebar .nav-grupo.plegado:after{content:"▸"}
.sidebar .nav-item .az-nuevo{margin-left:auto;font-size:.62rem;font-weight:700;color:#0F1530;background:var(--az-oro2);border-radius:99px;padding:1px 7px}
.sidebar .nav-item .az-cuenta{margin-left:auto;font-size:.68rem;font-weight:700;color:#fff;background:#c0503f;border-radius:99px;padding:1px 7px}
/* cabecera con foto en cada sección */
.az-hero{position:relative;margin:18px 0 26px;border-radius:20px;overflow:hidden;min-height:168px;display:flex;align-items:flex-end;background:#0F1530 center/cover no-repeat}
.az-hero:before{content:"";position:absolute;inset:0;background:linear-gradient(100deg,rgba(15,21,48,.94) 0%,rgba(15,21,48,.78) 48%,rgba(15,21,48,.35) 100%)}
.az-hero:after{content:"";position:absolute;left:0;right:0;bottom:0;height:4px;background:var(--az-c,var(--az-oro))}
.az-hero .page-head{position:relative;margin:0!important;padding:26px 30px 24px;max-width:860px}
.az-hero .page-head h2{color:#F5F3EE!important}.az-hero .page-head p{color:#D7DBE4!important}.az-hero .page-head *{color:inherit}
.az-hero .page-head a{color:var(--az-oro2)!important}
.az-hero .az-area{display:inline-block;font-size:.72rem;font-weight:700;color:#0F1530;background:var(--az-cs,var(--az-oro2));border-radius:99px;padding:3px 11px;margin-bottom:10px}
.az-hero .az-cred{position:absolute;right:12px;bottom:10px;font-size:.66rem;color:rgba(255,255,255,.7)}
/* piezas comunes de las secciones nuevas */
.az-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px;margin-bottom:22px}
.az-kpi{padding:18px 18px 16px;border-radius:16px;border:1px solid var(--line);background:color-mix(in srgb,var(--az-c,var(--az-oro)) 10%,var(--navy-2));box-shadow:inset 0 3px 0 var(--az-c,var(--az-oro))}
.az-kpi b{display:block;font-family:'Bodoni Moda',serif;font-size:2rem;line-height:1.1;color:inherit}
.az-kpi span{font-size:.8rem;color:var(--silver)}
.az-caja{border:1px solid var(--line);border-radius:16px;background:var(--navy-2);padding:20px 22px;margin-bottom:20px}
.az-caja h3{font-size:1.25rem;margin-bottom:6px}.az-caja>p{font-size:.86rem;color:var(--silver);margin-bottom:14px}
.az-tabla{width:100%;border-collapse:collapse;font-size:.86rem}
.az-tabla th{text-align:left;font-size:.74rem;color:var(--silver-dim);padding:8px 10px;border-bottom:1px solid var(--line)}
.az-tabla td{padding:10px;border-bottom:1px solid var(--line);vertical-align:middle}
.az-pill{display:inline-flex;align-items:center;gap:6px;font-size:.74rem;font-weight:700;padding:3px 10px;border-radius:99px}
.az-pill.ok{background:rgba(95,160,95,.16);color:#7cc47c}.az-pill.mal{background:rgba(201,90,80,.16);color:#e07a70}.az-pill.curso{background:rgba(201,162,75,.18);color:var(--az-oro2)}.az-pill.gris{background:rgba(160,160,160,.14);color:var(--silver)}
html:not([data-tema="oscuro"]) .az-pill.ok{color:#2f7a2f}html:not([data-tema="oscuro"]) .az-pill.mal{color:#a23a30}html:not([data-tema="oscuro"]) .az-pill.curso{color:#7A5B00}
.az-btn{display:inline-flex;align-items:center;gap:6px;min-height:36px;padding:0 14px;border-radius:10px;border:1px solid var(--line-strong);background:transparent;color:inherit;font:inherit;font-size:.82rem;font-weight:600;cursor:pointer;text-decoration:none!important}
.az-btn:not(.lleno){color:inherit!important;border:1px solid color-mix(in srgb,currentColor 32%,transparent)!important;background:transparent!important}
.az-btn.lleno{color:#0F1530!important}.az-chip:not(.on){color:inherit!important;border-color:color-mix(in srgb,currentColor 25%,transparent)!important}
.az-btn:hover{border-color:var(--az-oro)!important;background:color-mix(in srgb,var(--az-oro) 14%,transparent)!important}
select.az-btn{background:transparent!important}select.az-btn option{color:#0F1530}.az-btn:focus-visible{outline:2px solid var(--az-oro);outline-offset:2px}
.az-btn.lleno{background:linear-gradient(135deg,var(--az-oro2),var(--az-oro));color:#0F1530;border-color:transparent}
.az-btn[disabled]{opacity:.45;cursor:not-allowed}
.az-chips{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:14px}
.az-chip{border:1px solid var(--line);background:transparent;color:var(--silver);border-radius:99px;padding:5px 13px;font:inherit;font-size:.8rem;cursor:pointer}
.az-chip.on{background:var(--az-c,var(--az-oro));border-color:transparent;color:#fff}
.az-vacio{padding:26px;border-radius:14px;text-align:center;color:var(--silver);background:color-mix(in srgb,var(--az-c,var(--az-oro)) 8%,transparent);border:1px dashed var(--line-strong)}
.az-rej{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:16px}
.az-tarj{border:1px solid var(--line);border-radius:16px;overflow:hidden;background:var(--navy-2);display:flex;flex-direction:column}
.az-kit-b{margin-top:12px}.az-kit-t{display:flex;align-items:center;gap:10px;margin-bottom:6px}.az-kit-t b{flex:1}.az-kit-b textarea{width:100%;box-sizing:border-box;font:inherit;font-size:.9rem;line-height:1.5;padding:10px 12px;border-radius:12px;border:1px solid var(--line);background:var(--navy-3);color:var(--ink);resize:vertical}.az-kit-pasos{margin:12px 0 0 18px;line-height:1.6;font-size:.92rem}
.az-tarj img{width:100%;aspect-ratio:16/9;object-fit:cover;background:#0F1530;display:block}
.az-tarj .c{padding:14px 16px;display:flex;flex-direction:column;gap:6px;flex:1}.az-tarj .c b{font-size:.95rem}.az-tarj .c small{color:var(--silver-dim);font-size:.78rem}
.az-barras{display:flex;align-items:flex-end;gap:4px;height:120px;padding-top:8px}
.az-barras div{flex:1;background:linear-gradient(180deg,var(--az-oro2),var(--az-oro));border-radius:4px 4px 0 0;min-height:2px;position:relative}
.az-barras div span{position:absolute;bottom:100%;left:50%;transform:translateX(-50%);font-size:.66rem;color:var(--silver);margin-bottom:2px}
.az-eje{display:flex;gap:4px;font-size:.64rem;color:var(--silver-dim);margin-top:4px}.az-eje span{flex:1;text-align:center}
.az-aviso{display:flex;align-items:center;gap:14px;padding:14px 16px;border-radius:14px;border:1px solid var(--line);background:var(--navy-2);margin-bottom:10px;box-shadow:inset 4px 0 0 var(--az-c,var(--az-oro))}
.az-aviso .t{flex:1;min-width:0}.az-aviso .t b{display:block;font-size:.92rem}.az-aviso .t small{color:var(--silver);font-size:.8rem}
.az-rapidas{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin:0 0 22px}
.az-rapida{display:flex;align-items:center;gap:12px;padding:14px 16px;border-radius:14px;border:1px solid var(--line);background:color-mix(in srgb,var(--az-c) 10%,var(--navy-2));color:inherit;font:inherit;text-align:left;cursor:pointer}
.az-rapida:hover{border-color:var(--az-c)}.az-rapida i{width:36px;height:36px;border-radius:10px;display:grid;place-items:center;background:var(--az-c);color:#fff;font-style:normal;font-size:1.05rem;flex:none}
.az-rapida b{display:block;font-size:.88rem}.az-rapida small{color:var(--silver);font-size:.76rem}
details.az-des{border:1px solid var(--line);border-radius:14px;margin-bottom:10px;background:var(--navy-2)}
details.az-des>summary{cursor:pointer;padding:13px 16px;font-weight:600;list-style:none;display:flex;align-items:center;gap:10px}
details.az-des>summary:after{content:"▾";margin-left:auto;opacity:.6}details.az-des[open]>summary:after{content:"▴"}
details.az-des>div{padding:0 16px 14px}
.az-fila{display:flex;align-items:center;gap:12px;padding:9px 0;border-top:1px solid var(--line);font-size:.86rem}.az-fila:first-child{border-top:none}.az-fila .x{flex:1;min-width:0}
.az-mini{font-size:.76rem;color:var(--silver-dim)}
.az-ok-msg{margin-top:10px;font-size:.82rem;color:var(--silver)}
/* móvil: barra inferior con las seis áreas */
.az-abajo{display:none}
@media(max-width:800px){
  .az-abajo{display:flex;position:fixed;left:0;right:0;bottom:0;z-index:60;background:#0F1530;border-top:1px solid rgba(201,162,75,.3);padding:6px 4px calc(6px + env(safe-area-inset-bottom))}
  .az-abajo button{flex:1;background:none;border:none;color:#C7CDD6;font:inherit;font-size:.64rem;display:flex;flex-direction:column;align-items:center;gap:2px;min-height:44px;cursor:pointer}
  .az-abajo button i{width:8px;height:8px;border-radius:50%}
  .az-abajo button.on{color:#EACF92}
  body .main{padding-bottom:90px!important}
  #shell:not(.show) ~ .az-abajo{display:none!important}
  body .az-dock{bottom:calc(74px + env(safe-area-inset-bottom))!important}   /* el botón flotante, por encima de la barra */
  .az-hero{min-height:140px;border-radius:16px}.az-hero .page-head{padding:20px 18px}
  .az-tabla .az-oc{display:none}
}
@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto!important}}
</style>
'''

JS = r'''<script id="azControlJs">
/* Panel AURZANE, fases 1-5 (admin_control, 15/12/2026). Ver ai/parches/admin_control.py */
(function(){
  var FOTOS = __FOTOS__;
  var AREAS = [
    {k:'hoy', n:'Hoy', c:'var(--az-oro)', cs:'var(--az-oro2)', p:['resumen']},
    {k:'ovp', n:'OVP y colegios', c:'var(--az-ovp)', cs:'var(--az-ovp-s)', p:['clientes','colegios','campana','reactivos','membretes','personalidad']},
    {k:'cont', n:'Contenido', c:'var(--az-cont)', cs:'var(--az-cont-s)', p:['universidades','contenido','videos','opiniones']},
    {k:'apps', n:'Apps', c:'var(--az-apps)', cs:'var(--az-apps-s)', p:['apps']},
    {k:'ing', n:'Ingresos', c:'var(--az-ing)', cs:'var(--az-ing-s)', p:['ingresos','patrocinios']},
    {k:'vis', n:'Visitas y redes', c:'var(--az-vis)', cs:'var(--az-vis-s)', p:['resultados']},
    {k:'sis', n:'Sistema', c:'var(--az-sis)', cs:'var(--az-sis-s)', p:['automatizaciones','reportes','ai','usuarios','productos','configuracion','feature_flags','ajustes']}
  ];
  var NUEVAS = {
    campana: {t:'Campaña a colegios', d:'Correos a colegios de Latinoamérica: cuántos salen cada día, por país, bajas y errores. Pausa, reanuda o lanza una tanda.', ico:'<path d="M3 8l9 6 9-6M4 6h16v12H4z"/>'},
    videos: {t:'Vídeos y cursos', d:'Las lecciones con vídeo, su revisión automática y las que faltan. Desde aquí se pide el vídeo de una lección nueva.', ico:'<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M10 9l5 3-5 3z"/>'},
    apps: {t:'Apps', d:'Cada app de AURZANE: estado en Google Play, compilaciones, errores que envían los móviles y peticiones de borrado de cuenta.', ico:'<rect x="7" y="2" width="10" height="20" rx="2"/><path d="M11 18h2"/>'},
    automatizaciones: {t:'Automatizaciones', d:'Todas las tareas automáticas de GitHub: cuál falló, cuándo salió bien por última vez, y reintentarla con un clic.', ico:'<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M5 19l2-2M17 7l2-2"/>'}
  };
  var $ = function(id){ return document.getElementById(id); };
  var esc = function(x){ return String(x == null ? '' : x).replace(/[&<>"']/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); };
  var N = function(n){ return (n == null || n === '') ? '–' : Number(n).toLocaleString('es-ES'); };
  var hace = function(iso){ if(!iso) return '–'; var d = (Date.now() - new Date(iso.replace(' ', 'T') + (/Z|\+/.test(iso) ? '' : 'Z')).getTime()) / 6e4; if(d < 1) return 'ahora'; if(d < 60) return 'hace ' + Math.round(d) + ' min'; if(d < 1440) return 'hace ' + Math.round(d / 60) + ' h'; return 'hace ' + Math.round(d / 1440) + ' d'; };
  var toast = function(m, tipo){ try { showToast(m, tipo); } catch(e) { console.log(m); } };
  async function token(){ try { var s = await window.__aurzaneSb.auth.getSession(); return s.data.session && s.data.session.access_token; } catch(e) { return null; } }
  var EST = null, cargando = null;
  async function estado(forzar){
    if(EST && !forzar) return EST;
    if(cargando) return cargando;
    cargando = (async function(){
      var tk = await token(); if(!tk) return null;
      try { var r = await fetch('/panel/control.php', { method:'POST', cache:'no-store', headers:{ Authorization:'Bearer ' + tk, 'Content-Type':'application/json' }, body:'{"accion":"estado"}' });
        EST = await r.json(); if(EST.error) EST = null; } catch(e) { EST = null; }
      cargando = null; return EST;
    })();
    return cargando;
  }
  async function pedir(datos, boton, msg){
    if(boton){ boton.disabled = true; boton.dataset.t = boton.textContent; boton.textContent = 'Enviando…'; }
    var tk = await token(), ok = false;
    try { var r = await (await fetch('/panel/control.php', { method:'POST', cache:'no-store', headers:{ Authorization:'Bearer ' + tk, 'Content-Type':'application/json' }, body: JSON.stringify(datos) })).json(); ok = !!r.ok; } catch(e) {}
    if(boton){ boton.textContent = ok ? 'Pedido ✓' : (boton.dataset.t || 'Reintentar'); boton.disabled = ok; }
    toast(ok ? (msg || 'Pedido. GitHub lo ejecuta en su próxima pasada.') : 'No se pudo pedir. Vuelve a intentarlo.', ok ? undefined : 'error');
    if(ok) setTimeout(function(){ estado(true); }, 2500);
    return ok;
  }
  window.__azControl = { estado: estado, pedir: pedir };

  // ---------------------------------------------------------------- secciones nuevas (fase 2, 4 y 5)
  var cont = $('page-resumen') && $('page-resumen').parentNode, caja = document.querySelector('.sidebar .nav-items');
  if(!cont || !caja) return;
  Object.keys(NUEVAS).forEach(function(k){
    if($('page-' + k)) return;
    var p = document.createElement('div'); p.className = 'page'; p.id = 'page-' + k;
    p.innerHTML = '<div class="page-head"><h2>' + NUEVAS[k].t + '</h2><p>' + NUEVAS[k].d + '</p></div><div id="az-' + k + '"><div class="az-vacio">Cargando…</div></div>';
    cont.appendChild(p);
    var n = document.createElement('div'); n.className = 'nav-item'; n.dataset.page = k; n.setAttribute('role', 'button'); n.setAttribute('tabindex', '0');
    n.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6">' + NUEVAS[k].ico + '</svg><span class="nav-label">' + NUEVAS[k].t + '</span><span class="az-nuevo">Nuevo</span>';
    caja.appendChild(n);
    var abrir = function(){
      document.querySelectorAll('.nav-item').forEach(function(i){ i.classList.remove('active'); });
      document.querySelectorAll('.page').forEach(function(x){ x.classList.remove('active'); });
      n.classList.add('active'); p.classList.add('active'); try { history.replaceState(null, '', '#' + k); } catch(e) {}
      window.scrollTo(0, 0); PINTAR[k](true);
    };
    n.addEventListener('click', abrir);
    n.addEventListener('keydown', function(ev){ if(ev.key === 'Enter' || ev.key === ' '){ ev.preventDefault(); abrir(); } });
  });

  // ---------------------------------------------------------------- menú en seis áreas (fase 3)
  function agrupar(){
    var items = Array.prototype.slice.call(caja.querySelectorAll('.nav-item'));
    caja.querySelectorAll('.nav-grupo').forEach(function(g){ g.remove(); });
    var plegados = {}; try { plegados = JSON.parse(localStorage.getItem('azAreasPlegadas') || '{}'); } catch(e) {}
    var usados = [];
    AREAS.forEach(function(a){
      var h = document.createElement('div'); h.className = 'nav-grupo' + (plegados[a.k] ? ' plegado' : ''); h.dataset.area = a.k;
      h.innerHTML = '<i style="background:' + a.cs + '"></i>' + a.n; caja.appendChild(h);
      var mios = [];
      a.p.forEach(function(k){ items.forEach(function(e){ if(e.dataset.page === k){ caja.appendChild(e); usados.push(e); mios.push(e); e.dataset.area = a.k; if(plegados[a.k] && !e.classList.contains('active')) e.style.display = 'none'; } }); });
      h.addEventListener('click', function(){
        var pl = !h.classList.contains('plegado'); h.classList.toggle('plegado', pl); plegados[a.k] = pl;
        mios.forEach(function(e){ e.style.display = pl && !e.classList.contains('active') ? 'none' : ''; });
        try { localStorage.setItem('azAreasPlegadas', JSON.stringify(plegados)); } catch(e) {}
      });
    });
    items.forEach(function(e){ if(usados.indexOf(e) < 0) caja.appendChild(e); });
  }
  agrupar();

  // ---------------------------------------------------------------- cabecera con foto en cada sección (fase 3)
  function area(pag){ for(var i = 0; i < AREAS.length; i++) if(AREAS[i].p.indexOf(pag) >= 0) return AREAS[i]; return AREAS[AREAS.length - 1]; }
  function heroes(){
    document.querySelectorAll('.page').forEach(function(p){
      var k = p.id.replace('page-', ''), ph = p.querySelector(':scope > .page-head'); if(!ph || p.querySelector(':scope > .az-hero')) return;
      var a = area(k), F = FOTOS[k] || {}, h = document.createElement('div'); h.className = 'az-hero';
      h.style.setProperty('--az-c', a.c); h.style.setProperty('--az-cs', a.cs);
      if(F.u) h.style.backgroundImage = 'url("' + F.u + '")';
      p.insertBefore(h, ph); h.appendChild(ph);
      var et = document.createElement('span'); et.className = 'az-area'; et.textContent = a.n; ph.insertBefore(et, ph.firstChild);
      if(F.a){ var c = document.createElement('span'); c.className = 'az-cred'; c.textContent = 'Foto: ' + F.a + ' / Unsplash'; h.appendChild(c); }
      p.style.setProperty('--az-c', a.c);
    });
  }
  heroes();
  // Inicio no tiene .page-head propio en algunas versiones: se le añade
  (function(){ var r = $('page-resumen'); if(r && !r.querySelector('.az-hero')){ var ph = r.querySelector('.page-head'); if(!ph){ ph = document.createElement('div'); ph.className = 'page-head'; ph.innerHTML = '<h2>Inicio</h2><p>Lo que tienes que hacer hoy, cómo va AURZANE y tus accesos.</p>'; r.insertBefore(ph, r.firstChild); heroes(); } } })();

  // ---------------------------------------------------------------- barra inferior en el móvil (fase 3)
  (function(){
    var b = document.createElement('nav'); b.className = 'az-abajo'; b.setAttribute('aria-label', 'Áreas del panel');
    b.innerHTML = AREAS.filter(function(a){ return a.k !== 'vis'; }).map(function(a){ return '<button type="button" data-area="' + a.k + '"><i style="background:' + a.cs + '"></i>' + a.n.split(' ')[0] + '</button>'; }).join('');
    b.addEventListener('click', function(ev){ var x = ev.target.closest('button'); if(!x) return; var a = AREAS.filter(function(z){ return z.k === x.dataset.area; })[0]; var n = document.querySelector('.nav-item[data-page="' + a.p[0] + '"]'); if(n) n.click(); });
    document.body.appendChild(b);
    var marcar = function(){ var act = document.querySelector('.nav-item.active'); var ar = act && act.dataset.area; b.querySelectorAll('button').forEach(function(x){ x.classList.toggle('on', x.dataset.area === ar); }); };
    document.addEventListener('click', function(ev){ if(ev.target.closest('.nav-item')) setTimeout(marcar, 50); }); marcar();
  })();

  // ---------------------------------------------------------------- fase 1: arreglos
  // Usuarios: el aviso de «falta la función» solo si de verdad falla (si hay filas, se oculta)
  setInterval(function(){ var av = $('usuariosSinFuncion'); if(av && av.style.display !== 'none'){ var pg = $('page-usuarios'); if(pg && pg.querySelectorAll('tbody tr td:not([colspan])').length) av.style.display = 'none'; } }, 1500);
  // Configuración: entradas de prueba plegadas
  (function(){ var tb = $('cfgTableBody'); if(!tb) return; var PRUEBA = /^(f7_\d+_test_flag|hello|test|prueba)/i;
    new MutationObserver(function(){ var filas = Array.prototype.slice.call(tb.querySelectorAll('tr')).filter(function(r){ var c = r.querySelector('td'); return c && PRUEBA.test(c.textContent.trim()); });
      var nota = $('azCfgPrueba'); if(!filas.length){ if(nota) nota.remove(); return; }
      filas.forEach(function(r){ if(!r.dataset.azp){ r.dataset.azp = 1; r.style.display = 'none'; } });
      if(!nota){ nota = document.createElement('button'); nota.id = 'azCfgPrueba'; nota.type = 'button'; nota.className = 'az-btn'; nota.style.margin = '10px 0';
        nota.addEventListener('click', function(){ var ver = nota.dataset.v !== '1'; nota.dataset.v = ver ? '1' : '0'; tb.querySelectorAll('tr[data-azp]').forEach(function(r){ r.style.display = ver ? '' : 'none'; }); nota.textContent = (ver ? 'Ocultar ' : 'Mostrar ') + filas.length + ' entradas de prueba'; });
        tb.closest('table').parentNode.insertBefore(nota, tb.closest('table').nextSibling); }
      if(nota.dataset.v !== '1') nota.textContent = 'Mostrar ' + filas.length + ' entradas de prueba';
    }).observe(tb, { childList:true }); })();

  // ---------------------------------------------------------------- Inicio: avisos con nombre y botón + acciones rápidas
  var PINTAR = {};
  function avisos(E){
    var L = [];
    (E.automatizaciones || []).forEach(function(r){ (r.tareas || []).forEach(function(t){
      if(t.conclusion === 'failure') L.push({c:'var(--az-sis)', t:'Falló «' + t.nombre + '»', d:(r.repo === 'aurzane' ? 'Repositorio privado' : 'Repositorio público') + ' · ' + hace(t.fecha) + (t.ultimo_bien ? ' · salió bien por última vez ' + hace(t.ultimo_bien) : ''),
        b:'<button class="az-btn" data-az-reintentar="' + esc(r.repo) + '|' + t.run + '">Reintentar</button><a class="az-btn" href="' + esc(t.run_url) + '" target="_blank" rel="noopener">Ver error</a>'}); }); });
    var gen = (E.automatizaciones || []).map(function(r){ return Date.parse((r.generado || '').replace('Z', ':00Z')) || 0; }).sort().pop() || 0;
    if(gen && Date.now() - gen > 2 * 36e5) L.push({c:'var(--az-sis)', t:'El centro de control lleva ' + hace(new Date(gen).toISOString()).replace('hace ', '') + ' sin actualizarse', d:'GitHub no ha lanzado la revisión a su hora. Se pone al día sola con la próxima tarea automática; las acciones que pidas esperan en la cola.', b:'<button class="az-btn" data-az-ir="automatizaciones">Ver automatizaciones</button>'});
    var C = E.colegios || {}, hora = new Date().getUTCHours(), dia = new Date().getUTCDay();
    if(C.catalogo){
      if(!C.activo) L.push({c:'var(--az-ovp)', t:'El envío a colegios está en pausa', d:(C.pausa ? 'Lo paró el freno de seguridad el ' + esc(C.pausa.fecha) + ' UTC: ' + esc(C.pausa.motivo) + '. ' : '') + 'No sale ningún correo hasta que lo reanudes.', b:'<button class="az-btn lleno" data-az-col="activar">Reanudar</button>'});
      else if(dia >= 1 && dia <= 5 && hora >= 16 && !C.enviados_hoy) L.push({c:'var(--az-ovp)', t:'Hoy no ha salido ningún correo a colegios', d:'Las tandas programadas no se han ejecutado. Puedes lanzar una ahora.', b:'<button class="az-btn lleno" data-az-tanda="40">Lanzar 40</button>'});
    }
    var A = (E.apps || {}).apps || [];
    A.forEach(function(a){ var b = (a.compilaciones || [])[0]; if(b && /error/i.test(b.estado || '')) L.push({c:'var(--az-apps)', t:'Falló la compilación de ' + a.nombre, d:(b.error || '') + ' · ' + hace(b.fecha), b:'<button class="az-btn" data-az-ir="apps">Ver apps</button>'}); });
    return L;
  }
  function pintarInicio(){
    var r = $('page-resumen'); if(!r) return;
    var hero = r.querySelector('.in-hero'), ancla = hero || r.querySelector('.az-hero');
    if(!$('azRapidas') && ancla){
      var q = document.createElement('div'); q.className = 'az-rapidas'; q.id = 'azRapidas';
      q.innerHTML = [['var(--az-ovp)','✉','Lanzar tanda a colegios','40 correos ahora','data-az-tanda="40"'],['var(--az-cont)','▶','Vídeos y cursos','Generar la siguiente lección','data-az-ir="videos"'],
        ['var(--az-apps)','▣','Apps','Estado y errores','data-az-ir="apps"'],['var(--az-sis)','⟳','Automatizaciones','Qué falló y reintentar','data-az-ir="automatizaciones"']]
        .map(function(x){ return '<button type="button" class="az-rapida" style="--az-c:' + x[0] + '" ' + x[4] + '><i>' + x[1] + '</i><span><b>' + x[2] + '</b><small>' + x[3] + '</small></span></button>'; }).join('');
      ancla.parentNode.insertBefore(q, ancla.nextSibling);
      var av = document.createElement('section'); av.id = 'azAvisos'; q.parentNode.insertBefore(av, q);
    }
    estado().then(function(E){
      var av = $('azAvisos'); if(!av || !E) return;
      var L = avisos(E); av.dataset.n = L.length; av.dataset.nombres = L.map(function(x){ return x.t; }).join(' · ');
      av.innerHTML = L.length ? '<h3 style="font-size:1.2rem;margin:4px 0 12px">Atención ahora</h3>' + L.map(function(x){ return '<div class="az-aviso" style="--az-c:' + x.c + '"><div class="t"><b>' + esc(x.t) + '</b><small>' + esc(x.d) + '</small></div>' + x.b + '</div>'; }).join('') : '';
      veredicto();
    });
  }
  // el titular de Inicio nombra lo que necesita atención (antes decía «Una cosa…» sin decir cuál)
  function veredicto(){
    var v = $('inVeredicto'); if(!v) return;
    var nombres = Array.prototype.map.call(document.querySelectorAll('#inTareas .in-t:not(.ok) span'), function(s){ return (s.childNodes[0] || {}).textContent || ''; }).filter(Boolean);
    var av = $('azAvisos'); if(av && av.dataset.nombres) nombres = nombres.concat(av.dataset.nombres.split(' · '));
    var txt = nombres.length ? (nombres.length === 1 ? 'Necesita tu atención: ' : nombres.length + ' cosas necesitan tu atención: ') + nombres.slice(0, 3).join(', ') + (nombres.length > 3 ? '…' : '') : 'Todo en orden';
    if(v.textContent !== txt) v.textContent = txt;   // si ya dice lo mismo no se toca: así no se repite sin fin
  }
  (function(){ var v = $('inVeredicto'); if(v) new MutationObserver(veredicto).observe(v, { childList:true, characterData:true, subtree:true }); })();
  PINTAR.resumen = pintarInicio;

  // ---------------------------------------------------------------- Automatizaciones
  var filtroAuto = 'mal';
  PINTAR.automatizaciones = function(forzar){
    var box = $('az-automatizaciones');
    estado(forzar).then(function(E){
      if(!E){ box.innerHTML = '<div class="az-vacio">No se pudieron cargar los datos. <button class="az-btn" data-az-recargar="automatizaciones">Reintentar</button></div>'; return; }
      var R = E.automatizaciones || []; if(!R.length){ box.innerHTML = '<div class="az-vacio">Todavía no hay datos: la primera revisión llega en menos de 20 minutos.</div>'; return; }
      var todas = []; R.forEach(function(r){ (r.tareas || []).forEach(function(t){ t.repo = r.repo; t.gen = r.generado; todas.push(t); }); });
      var mal = todas.filter(function(t){ return t.conclusion === 'failure'; }), f7 = todas.reduce(function(s, t){ return s + (t.fallos_7d || 0); }, 0), curso = todas.filter(function(t){ return t.estado !== 'completed'; });
      var lista = filtroAuto === 'mal' ? mal : filtroAuto === 'curso' ? curso : todas;
      var fila = function(t){
        var p = t.estado !== 'completed' ? '<span class="az-pill curso">En marcha</span>' : t.conclusion === 'success' ? '<span class="az-pill ok">Bien</span>' : t.conclusion === 'failure' ? '<span class="az-pill mal">Falló</span>' : '<span class="az-pill gris">' + esc(({antigua:'En desuso', cancelled:'Cancelada', skipped:'Omitida', neutral:'Sin cambios', action_required:'Espera permiso', timed_out:'Tardó demasiado', startup_failure:'No arrancó'})[t.conclusion] || t.conclusion || '–') + '</span>';
        return '<tr><td>' + p + '</td><td><b>' + esc(t.nombre) + '</b><div class="az-mini">' + (t.repo === 'aurzane' ? 'Privado (aurzane)' : 'Público (biblioteca)') + '</div></td><td class="az-oc">' + hace(t.fecha) + '</td><td class="az-oc">' + (t.fallos_7d || 0) + '</td><td class="az-oc">' + (t.ultimo_bien ? hace(t.ultimo_bien) : 'nunca') + '</td><td style="white-space:nowrap">'
          + (t.conclusion === 'failure' ? '<button class="az-btn" data-az-reintentar="' + esc(t.repo) + '|' + t.run + '">Reintentar</button> ' : '<button class="az-btn" data-az-lanzar="' + esc(t.repo) + '|' + esc(t.archivo) + '">Lanzar</button> ')
          + '<a class="az-btn" href="' + esc(t.run_url) + '" target="_blank" rel="noopener">Ver</a></td></tr>';
      };
      box.innerHTML = '<div class="az-kpis" style="--az-c:var(--az-sis)"><div class="az-kpi"><b>' + todas.length + '</b><span>Tareas automáticas</span></div><div class="az-kpi" style="--az-c:#c0503f"><b>' + mal.length + '</b><span>Con la última ejecución fallida</span></div><div class="az-kpi"><b>' + f7 + '</b><span>Fallos en 7 días</span></div><div class="az-kpi"><b>' + curso.length + '</b><span>En marcha ahora</span></div></div>'
        + '<div class="az-caja"><div class="az-chips" style="--az-c:var(--az-sis)">' + [['mal','Con fallo (' + mal.length + ')'],['curso','En marcha (' + curso.length + ')'],['todas','Todas (' + todas.length + ')']].map(function(x){ return '<button class="az-chip' + (filtroAuto === x[0] ? ' on' : '') + '" data-az-filtro="' + x[0] + '">' + x[1] + '</button>'; }).join('') + '</div>'
        + (lista.length ? '<div style="overflow:auto"><table class="az-tabla"><thead><tr><th>Estado</th><th>Tarea</th><th class="az-oc">Última</th><th class="az-oc">Fallos 7 d</th><th class="az-oc">Último bien</th><th></th></tr></thead><tbody>' + lista.map(fila).join('') + '</tbody></table></div>' : '<div class="az-vacio">' + (filtroAuto === 'mal' ? 'Ninguna tarea tiene su última ejecución fallida. Todo funciona.' : 'Nada que mostrar.') + '</div>')
        + '<p class="az-mini" style="margin-top:12px">Datos ' + hace(R[0].generado) + '. «Reintentar» y «Lanzar» los ejecuta GitHub en su próxima pasada: unos 20 minutos en el repositorio público y hasta 3 horas en el privado.</p></div>'
        + acciones(E);
    });
  };
  function acciones(E){
    var A = E.acciones || []; if(!A.length) return '';
    var nom = {reintentar:'Reintentar', lanzar:'Lanzar', colegios_tanda:'Tanda a colegios', generar_leccion:'Vídeo de una lección'};
    return '<details class="az-des"><summary>Acciones pedidas desde el panel (' + A.length + ')</summary><div>' + A.map(function(a){
      var r = a.resultado, p = !r ? '<span class="az-pill curso">Pendiente</span>' : r.ok ? '<span class="az-pill ok">Hecha</span>' : '<span class="az-pill mal">No se pudo</span>';
      return '<div class="az-fila"><span class="x"><b>' + esc(nom[a.tipo] || a.tipo) + '</b> ' + esc(a.leccion || a.workflow || (a.tipo === 'colegios_tanda' ? a.n + ' correos' : '')) + '<div class="az-mini">' + esc(a.fecha) + ' UTC' + (r && !r.ok ? ' · ' + esc(r.detalle) : '') + '</div></span>' + p + '</div>';
    }).join('') + '</div></details>';
  }

  // ---------------------------------------------------------------- Campaña a colegios
  PINTAR.campana = function(forzar){
    var box = $('az-campana');
    estado(forzar).then(function(E){
      var C = (E || {}).colegios; if(!C){ box.innerHTML = '<div class="az-vacio">No se pudieron cargar los datos. <button class="az-btn" data-az-recargar="campana">Reintentar</button></div>'; return; }
      var dias = Object.keys(C.por_dia || {}), mx = Math.max.apply(null, dias.map(function(d){ return C.por_dia[d]; }).concat([1]));
      var paises = Object.keys(C.enviados_por_pais || {}), NOM = {co:'Colombia',ar:'Argentina',br:'Brasil',cl:'Chile',mx:'México',uy:'Uruguay',pe:'Perú',ve:'Venezuela',ec:'Ecuador',bo:'Bolivia',sv:'El Salvador',gt:'Guatemala',py:'Paraguay',cr:'Costa Rica','do':'R. Dominicana',cu:'Cuba',pa:'Panamá',hn:'Honduras',ni:'Nicaragua'};
      var todos = Object.keys(Object.assign({}, C.enviados_por_pais, C.pendientes_por_pais));
      todos.sort(function(a, b){ return (C.enviados_por_pais[b] || 0) - (C.enviados_por_pais[a] || 0) || (C.pendientes_por_pais[b] || 0) - (C.pendientes_por_pais[a] || 0); });
      box.innerHTML = '<div class="az-kpis" style="--az-c:var(--az-ovp)"><div class="az-kpi"><b>' + N(C.enviados) + '</b><span>Correos enviados en total</span></div><div class="az-kpi"><b>' + N(C.enviados_hoy) + ' / ' + N(C.tope_hoy) + '</b><span>Hoy, sobre el tope del día</span></div><div class="az-kpi"><b>' + N(C.pendientes) + '</b><span>Colegios por escribir</span></div><div class="az-kpi"><b>' + N(C.bajas) + '</b><span>Bajas</span></div><div class="az-kpi" style="--az-c:#c0503f"><b>' + N(C.errores) + '</b><span>Direcciones rechazadas</span></div><div class="az-kpi"><b>' + N(C.solicitudes) + '</b><span>Solicitudes recibidas (' + N(C.solicitudes_nuevas) + ' nuevas)</span></div></div>'
        + '<div class="az-caja" style="--az-c:var(--az-ovp)"><h3>' + (C.activo ? 'El envío está activo' : 'El envío está en pausa') + '</h3><p>' + (C.activo ? 'De lunes a viernes salen tandas cada hora en horario escolar de Latinoamérica, hasta el tope del día. Cada colegio recibe un solo correo en toda la vida.' : (C.pausa ? 'Lo paró el freno de seguridad el ' + esc(C.pausa.fecha) + ' UTC: ' + esc(C.pausa.motivo) + '. ' : '') + 'No sale ningún correo hasta que lo reanudes.') + '</p>'
        + '<div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center">' + (C.activo ? '<button class="az-btn" data-az-col="pausar">Pausar el envío</button>' : '<button class="az-btn lleno" data-az-col="activar">Reanudar el envío</button>')
        + '<label class="az-mini" for="azTandaN">Tanda ahora:</label><select id="azTandaN" class="az-btn" style="padding:0 10px">' + [20,40,60,100].map(function(n){ return '<option value="' + n + '">' + n + ' correos</option>'; }).join('') + '</select><button class="az-btn lleno" data-az-tanda="sel">Lanzar tanda</button></div>'
        + '<p class="az-mini" style="margin-top:10px">La tanda sale en unos 20 minutos y nunca pasa del tope del día (' + N(C.tope_hoy) + '). Último envío: ' + esc(C.ultimo_envio || '–') + '.</p></div>'
        + '<div class="az-caja"><h3>Correos por día</h3><p>Últimos 21 días con envíos.</p>' + (dias.length ? '<div class="az-barras">' + dias.map(function(d){ var v = C.por_dia[d]; return '<div style="height:' + Math.max(2, v / mx * 100) + '%" title="' + d + ': ' + v + '"><span>' + v + '</span></div>'; }).join('') + '</div><div class="az-eje">' + dias.map(function(d){ return '<span>' + d.slice(8) + '/' + d.slice(5, 7) + '</span>'; }).join('') + '</div>' : '<div class="az-vacio">Todavía no hay envíos.</div>') + '</div>'
        + '<details class="az-des"><summary>Por país: enviados y pendientes</summary><div><table class="az-tabla"><thead><tr><th>País</th><th>Enviados</th><th>Pendientes</th></tr></thead><tbody>' + todos.map(function(p){ return '<tr><td>' + esc(NOM[p] || p.toUpperCase()) + '</td><td>' + N(C.enviados_por_pais[p] || 0) + '</td><td>' + N(C.pendientes_por_pais[p] || 0) + '</td></tr>'; }).join('') + '</tbody></table></div></details>'
        + acciones(E);
    });
  };

  // ---------------------------------------------------------------- Vídeos y cursos
  // 20/12/2026 (Adrián): en diciembre solo 2 vídeos más, por los minutos de GitHub; desde el 1 de enero se vuelve a poder pedir
  var CERRADO = Date.now() < Date.parse('2027-01-01T00:00:00Z');
  // Kit para YouTube: todo lo que hay que pegar en Studio, con botón de copiar, miniaturas y subtítulos para descargar
  async function kitYT(slug, boton){
    var box = $('azKit'); if(!box) return; boton.disabled = true;
    var l = ((EST || {}).videos || {}).lecciones || []; l = l.filter(function(x){ return x.slug === slug; })[0] || {};
    try {
      var tk = await token();
      var r = await (await fetch('/panel/control.php', { method:'POST', cache:'no-store', headers:{ Authorization:'Bearer ' + tk, 'Content-Type':'application/json' }, body: JSON.stringify({ accion:'kit', slug:slug }) })).json();
      boton.disabled = false;
      if(!r.youtube){ box.innerHTML = '<div class="az-vacio">' + esc(r.error || 'El kit llega con la próxima revisión.') + '</div>'; return; }
      var y = r.youtube; window.__azKit = { srt: r.srt, slug: slug };
      var bloque = function(t, txt, filas){ return '<div class="az-kit-b"><div class="az-kit-t"><b>' + t + '</b><button class="az-btn" data-az-copiar>Copiar</button></div><textarea readonly rows="' + (filas || 3) + '">' + esc(txt || '') + '</textarea></div>'; };
      var minis = [l.miniatura, l.miniatura_b].filter(Boolean);
      box.innerHTML = '<div class="az-caja" style="--az-c:var(--az-cont);margin-top:18px"><div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center"><h3 style="flex:1;margin:0">Kit para YouTube: ' + esc(l.titulo || slug) + '</h3><a class="az-btn" href="https://studio.youtube.com/" target="_blank" rel="noopener">Abrir YouTube Studio</a></div>'
        + '<ol class="az-kit-pasos"><li>Sube el vídeo (está en GitHub) y pega el título tal cual: así sus Shorts se programan solos.</li><li>Pega la descripción y las etiquetas, elige la miniatura y la lista de reproducción.</li><li>No es contenido para niños. Programa la fecha.</li><li>Cuando salga, pega el comentario y fíjalo. Sube los subtítulos en Subtítulos → Añadir idioma → Español → Subir archivo → Con tiempos.</li></ol>'
        + '<div class="az-rej" style="margin:14px 0">' + minis.map(function(m, i){ return '<div class="az-tarj"><img src="' + esc(m) + '" alt="Miniatura ' + (i ? 'B' : 'A') + '"><div class="c"><b>Miniatura ' + (i ? 'B (foto)' : 'A (3D)') + '</b><a class="az-btn" href="' + esc(m) + '" download="' + esc(slug) + (i ? '-miniatura-b' : '-miniatura') + '.jpg">Descargar</a></div></div>'; }).join('') + '</div>'
        + bloque('Título', y.titulo, 2) + bloque('Descripción', y.descripcion, 12) + bloque('Comentario fijado', y.comentario_fijado, 6)
        + bloque('Etiquetas', (y.etiquetas || []).join(', '), 3) + bloque('Lista de reproducción', y.lista_reproduccion, 1)
        + '<div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:12px">' + (r.srt ? '<button class="az-btn lleno" data-az-srt>Descargar subtítulos (.srt)</button>' : '<span class="az-mini">Este vídeo no tiene subtítulos.</span>') + '<span class="az-mini">' + (r.shorts || 0) + ' Shorts: se programan solos 2, 6 y 10 días después de que salga el vídeo.</span></div></div>';
      box.scrollIntoView({ behavior:'smooth', block:'start' });
    } catch(e){ boton.disabled = false; toast('No se pudo cargar el kit.', 'error'); }
  }

  PINTAR.videos = function(forzar){
    var box = $('az-videos');
    estado(forzar).then(function(E){
      var V = (E || {}).videos; if(!V){ box.innerHTML = '<div class="az-vacio">Todavía no hay datos de los vídeos: llegan en la próxima revisión (cada 3 horas y al terminar cada vídeo).</div>'; return; }
      var L = V.lecciones || [], con = L.filter(function(l){ return l.tiene_video; }), sin = L.filter(function(l){ return !l.tiene_video; });
      var temas = {}; sin.forEach(function(l){ (temas[l.tema] = temas[l.tema] || []).push(l); });
      var pedidas = {}; (E.acciones || []).forEach(function(a){ if(a.tipo === 'generar_leccion' && !(a.resultado && !a.resultado.ok)) pedidas[a.leccion] = 1; });
      box.innerHTML = '<div class="az-kpis" style="--az-c:var(--az-cont)"><div class="az-kpi"><b>' + L.length + '</b><span>Lecciones del curso</span></div><div class="az-kpi"><b>' + con.length + '</b><span>Con vídeo</span></div><div class="az-kpi"><b>' + V.en_curso + '</b><span>Generándose ahora</span></div><div class="az-kpi"><b>' + sin.length + '</b><span>Sin vídeo todavía</span></div></div>'
        + (V.en_curso ? '<div class="az-aviso" style="--az-c:var(--az-cont)"><div class="t"><b>Hay un vídeo generándose</b><small>Tarda unas 2 o 3 horas.</small></div><a class="az-btn" href="' + esc(V.en_curso_url) + '" target="_blank" rel="noopener">Ver progreso</a></div>' : '')
        + '<div class="az-caja"><h3>Vídeos listos</h3><p>Cada vídeo pasa el revisor de diseño (solapes, texto cortado, desbordes) antes de darse por bueno.</p>' + (con.length ? '<div class="az-rej">' + con.map(function(l){
            return '<div class="az-tarj"><img src="' + esc(l.miniatura) + '" alt="Miniatura del vídeo ' + esc(l.titulo) + '" loading="lazy"><div class="c"><small>' + esc(l.tema) + '</small><b>' + esc(l.titulo_yt || l.titulo) + '</b><small>' + Math.round((l.duracion || 0) / 60) + ' min · ' + (l.capitulos || 0) + ' capítulos · ' + (l.shorts || 0) + ' Shorts · ' + (l.avisos_diseno === 0 ? 'revisión sin avisos' : (l.avisos_diseno || '?') + ' avisos de diseño') + '</small><div style="margin-top:auto;padding-top:8px;display:flex;flex-wrap:wrap;gap:8px"><button class="az-btn lleno" data-az-kit="' + esc(l.slug) + '">Kit para YouTube</button><a class="az-btn" href="' + esc(l.github) + '" target="_blank" rel="noopener">Abrir en GitHub</a></div></div></div>'; }).join('') + '</div>' : '<div class="az-vacio">Aún no hay vídeos.</div>') + '<div id="azKit"></div></div>'
        + '<h3 style="font-size:1.2rem;margin:6px 0 12px">Lecciones sin vídeo</h3><p class="az-mini" style="margin-bottom:12px">Cada vídeo gasta unos 200 minutos de GitHub del repositorio privado (unos 2.000 al mes): caben de 8 a 10 vídeos al mes. Se genera en la próxima revisión.</p>'
        + (CERRADO ? '<div class="az-aviso" style="--az-c:var(--az-cont)"><div class="t"><b>Vídeos en pausa hasta el 1 de enero</b><small>Este mes ya se gastaron casi todos los minutos de GitHub del repositorio privado. Los botones vuelven solos el 1 de enero.</small></div></div>' : '')
        + Object.keys(temas).map(function(t, i){ return '<details class="az-des"' + (i === 0 ? ' open' : '') + '><summary>' + esc(t) + ' <span class="az-mini">' + temas[t].length + ' lecciones</span></summary><div>' + temas[t].map(function(l){
            return '<div class="az-fila"><span class="x">' + esc(l.titulo) + '</span>' + (pedidas[l.slug] ? '<span class="az-pill curso">Pedido</span>' : CERRADO ? '<span class="az-pill gris">Desde el 1 de enero</span>' : '<button class="az-btn" data-az-video="' + esc(l.slug) + '">Generar vídeo</button>') + '</div>'; }).join('') + '</div></details>'; }).join('');
    });
  };

  // ---------------------------------------------------------------- Apps
  PINTAR.apps = function(forzar){
    var box = $('az-apps');
    Promise.all([estado(forzar), (async function(){
      var sb = window.__aurzaneSb, d = new Date(Date.now() - 7 * 864e5).toISOString(), o = { err:[], borr:0, opi:0 };
      try { var q = await sb.from('app_errores').select('creado,app,version,tipo,mensaje').gte('creado', d).order('creado', { ascending:false }).limit(300); o.err = q.data || []; } catch(e) {}
      try { var q2 = await sb.from('app_solicitudes_borrado').select('id', { count:'exact', head:true }).is('atendido', null); o.borr = q2.count || 0; } catch(e) {}
      try { var q3 = await sb.from('opiniones').select('id', { count:'exact', head:true }).eq('estado', 'revision'); o.opi = q3.count || 0; } catch(e) {}
      return o; })()]).then(function(x){
      var E = x[0] || {}, S = x[1], AP = (E.apps || {}), A = AP.apps || [];
      var porApp = {}; S.err.forEach(function(e){ (porApp[e.app] = porApp[e.app] || []).push(e); });
      var PROX = [['Frases','Frases con autor, para compartir'],['Hábitos y estrés','Ejercicios y seguimiento de hábitos'],['Biblioteca (READ)','Libros y guías de AURZANE'],['Tests MIND','Los tests de MIND, siempre gratis']];
      box.innerHTML = '<div class="az-kpis" style="--az-c:var(--az-apps)"><div class="az-kpi"><b>' + A.length + '</b><span>Apps en la fábrica</span></div><div class="az-kpi" style="--az-c:#c0503f"><b>' + S.err.length + '</b><span>Errores desde los móviles, 7 días</span></div><div class="az-kpi"><b>' + S.borr + '</b><span>Peticiones de borrar cuenta</span></div><div class="az-kpi"><b>' + S.opi + '</b><span>Opiniones por revisar</span></div></div>'
        + (AP.falta_expo ? '<div class="az-aviso" style="--az-c:var(--az-apps)"><div class="t"><b>Conecta Expo para ver las compilaciones</b><small>En GitHub, repositorio aurzane-biblioteca-tareas → Settings → Secrets → Actions, añade EXPO_TOKEN con el mismo valor que ya tienes en aurzane-apps. Lo pegas tú; en 20 minutos aparecen aquí.</small></div></div>' : '')
        + A.map(function(a){
          var b = a.compilaciones || [], er = porApp[a.id] || porApp['carreras'] || [];
          var estPlay = a.publicada === true ? '<span class="az-pill ok">Publicada en Google Play</span>' : a.publicada === false ? '<span class="az-pill curso">Aún no publicada</span>' : '<span class="az-pill gris">' + esc(a.estado) + '</span>';
          return '<div class="az-caja" style="--az-c:var(--az-apps)"><div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:8px"><h3 style="margin:0;flex:1;min-width:200px">' + esc(a.nombre) + '</h3>' + estPlay + '</div>'
            + '<p class="az-mini">' + esc(a.paquete) + (a.descargas ? ' · ' + esc(a.descargas) + ' descargas' : '') + (a.valoracion ? ' · ' + esc(a.valoracion) + ' ★' : '') + '</p>'
            + '<div style="display:flex;flex-wrap:wrap;gap:8px;margin:12px 0"><a class="az-btn" href="' + esc(a.play) + '" target="_blank" rel="noopener">Ficha de Google Play</a><a class="az-btn" href="https://play.google.com/console" target="_blank" rel="noopener">Play Console</a><a class="az-btn" href="https://expo.dev/accounts/aurzane/projects/' + esc(a.slug) + '/builds" target="_blank" rel="noopener">Compilaciones en Expo</a><button class="az-btn" data-az-ir="opiniones">Opiniones</button></div>'
            + (b.length ? '<details class="az-des" open><summary>Últimas compilaciones</summary><div><table class="az-tabla"><thead><tr><th>Estado</th><th>Versión</th><th class="az-oc">Tipo</th><th>Fecha</th><th></th></tr></thead><tbody>' + b.map(function(c){ var ok = /finish/i.test(c.estado), mal = /error/i.test(c.estado);
                return '<tr><td><span class="az-pill ' + (ok ? 'ok' : mal ? 'mal' : 'curso') + '">' + (ok ? 'Lista' : mal ? 'Falló' : 'En marcha') + '</span></td><td>' + esc(c.version || '–') + ' (' + esc(c.codigo || '–') + ')</td><td class="az-oc">' + esc(c.perfil || '') + '</td><td>' + hace(c.fecha) + '</td><td>' + (c.descarga ? '<a class="az-btn" href="' + esc(c.descarga) + '" target="_blank" rel="noopener">Descargar</a>' : esc(c.error || '')) + '</td></tr>'; }).join('') + '</tbody></table></div></details>' : '')
            + '<details class="az-des"' + (er.length ? ' open' : '') + '><summary>Errores de los móviles, 7 días (' + er.length + ')</summary><div>' + (er.length ? er.slice(0, 15).map(function(e){ return '<div class="az-fila"><span class="x">' + esc((e.mensaje || '').slice(0, 160)) + '<div class="az-mini">' + esc(e.tipo || '') + ' · versión ' + esc(e.version || '–') + ' · ' + hace(e.creado) + '</div></span></div>'; }).join('') : '<div class="az-vacio">Ningún error en 7 días.</div>') + '</div></details></div>';
        }).join('')
        + '<div class="az-caja"><h3>Próximas apps</h3><p>El plan de la fábrica de apps. Cada una aparece arriba en cuanto tenga su primera compilación.</p><div class="az-rej">' + PROX.map(function(p){ return '<div class="az-tarj" style="padding:16px"><b>' + p[0] + '</b><small class="az-mini">' + p[1] + '</small><span class="az-pill gris" style="margin-top:8px;align-self:flex-start">Planificada</span></div>'; }).join('') + '</div></div>';
    });
  };

  // ---------------------------------------------------------------- botones (delegados)
  document.addEventListener('click', function(ev){
    var b;
    if((b = ev.target.closest('[data-az-ir]'))){ ev.preventDefault(); var n = document.querySelector('.nav-item[data-page="' + b.dataset.azIr + '"]'); if(n) n.click(); return; }
    if((b = ev.target.closest('[data-az-reintentar]'))){ var x = b.dataset.azReintentar.split('|'); pedir({ accion:'pedir', tipo:'reintentar', repo:x[0], run:+x[1] }, b, 'Pedido: GitHub la reintenta en su próxima pasada.'); return; }
    if((b = ev.target.closest('[data-az-lanzar]'))){ var y = b.dataset.azLanzar.split('|'); pedir({ accion:'pedir', tipo:'lanzar', repo:y[0], workflow:y[1] }, b, 'Pedido: GitHub la lanza en su próxima pasada.'); return; }
    if((b = ev.target.closest('[data-az-tanda]'))){ var n2 = b.dataset.azTanda === 'sel' ? +(($('azTandaN') || {}).value || 40) : +b.dataset.azTanda; pedir({ accion:'pedir', tipo:'colegios_tanda', n:n2 }, b, 'Pedida una tanda de ' + n2 + ' correos: sale en unos 20 minutos.'); return; }
    if((b = ev.target.closest('[data-az-kit]'))){ kitYT(b.dataset.azKit, b); return; }
    if((b = ev.target.closest('[data-az-copiar]'))){ var ta = b.closest('.az-kit-b').querySelector('textarea'); (navigator.clipboard ? navigator.clipboard.writeText(ta.value) : Promise.reject()).then(function(){ toast('Copiado.'); }, function(){ ta.select(); document.execCommand('copy'); toast('Copiado.'); }); return; }
    if((b = ev.target.closest('[data-az-srt]'))){ var K = window.__azKit || {}; var u = URL.createObjectURL(new Blob([K.srt || ''], { type:'application/x-subrip' })); var a = document.createElement('a'); a.href = u; a.download = (K.slug || 'video') + '.srt'; document.body.appendChild(a); a.click(); a.remove(); setTimeout(function(){ URL.revokeObjectURL(u); }, 2000); return; }
    if((b = ev.target.closest('[data-az-video]'))){ pedir({ accion:'pedir', tipo:'generar_leccion', leccion:b.dataset.azVideo }, b, 'Pedido el vídeo: empieza en la próxima revisión (hasta 3 horas).'); return; }
    if((b = ev.target.closest('[data-az-col]'))){ var ac = b.dataset.azCol; b.disabled = true;
      token().then(function(tk){ return fetch('/panel/control.php', { method:'POST', cache:'no-store', headers:{ Authorization:'Bearer ' + tk, 'Content-Type':'application/json' }, body: JSON.stringify({ accion:'colegios_' + ac }) }); })
        .then(function(r){ return r.json(); }).then(function(r){ toast(r.ok ? (ac === 'pausar' ? 'Envío a colegios en pausa.' : 'Envío a colegios reanudado.') : 'No se pudo cambiar.'); return estado(true); })
        .then(function(){ PINTAR.campana(); pintarInicio(); }).catch(function(){ b.disabled = false; toast('No se pudo cambiar.', 'error'); }); return; }
    if((b = ev.target.closest('[data-az-filtro]'))){ filtroAuto = b.dataset.azFiltro; PINTAR.automatizaciones(); return; }
    if((b = ev.target.closest('[data-az-recargar]'))){ PINTAR[b.dataset.azRecargar](true); return; }
  });

  // buscador Ctrl K: además de ir a una sección, hacer cosas escribiendo («pausar», «tanda», «vídeo»…)
  (function(){
    var ACC = [['Lanzar una tanda de 40 correos a colegios', 'tanda correos colegios enviar campaña', 'tanda'], ['Pausar el envío a colegios', 'pausar parar envio colegios campaña', 'pausar'],
               ['Reanudar el envío a colegios', 'reanudar activar envio colegios campaña', 'activar'], ['Reintentar todas las tareas que fallaron', 'reintentar fallos automatizaciones github errores', 'reintentar'],
               ['Generar el vídeo de la siguiente lección', 'video leccion curso youtube generar', 'video']];
    var norm = function(x){ return x.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, ''); };
    var hecho = false;
    var poner = function(){ var L = $('azBuscaL'), I = $('azBuscaIn'); if(!L || !I || hecho) return; var q = norm(I.value.trim()); if(!q) return;
      var m = ACC.filter(function(a){ return norm(a[0] + ' ' + a[1]).indexOf(q) >= 0; }); if(!m.length) return;
      hecho = true; L.insertAdjacentHTML('beforeend', m.map(function(a){ return '<li data-az-acc="' + a[2] + '">⚡ ' + esc(a[0]) + '</li>'; }).join('')); hecho = false; };
    var mirar = function(){ var L = $('azBuscaL'); if(!L) return setTimeout(mirar, 800); new MutationObserver(function(){ if(!L.querySelector('[data-az-acc]')) poner(); }).observe(L, { childList:true }); };
    mirar();
    document.addEventListener('click', function(ev){ var li = ev.target.closest('[data-az-acc]'); if(!li) return; var k = li.dataset.azAcc; var cj = $('azBusca'); if(cj) cj.classList.remove('ver');
      if(k === 'tanda') pedir({ accion:'pedir', tipo:'colegios_tanda', n:40 }, null, 'Pedida una tanda de 40 correos: sale en unos 20 minutos.');
      else if(k === 'pausar' || k === 'activar'){ var bt = document.createElement('button'); bt.dataset.azCol = k; document.body.appendChild(bt); bt.click(); bt.remove(); }
      else if(k === 'reintentar') estado(true).then(function(E){ var n = 0; (E && E.automatizaciones || []).forEach(function(r){ (r.tareas || []).forEach(function(t){ if(t.conclusion === 'failure'){ n++; pedir({ accion:'pedir', tipo:'reintentar', repo:r.repo, run:t.run }); } }); }); if(!n) toast('No hay tareas fallidas: todo funciona.'); });
      else if(k === 'video') estado(true).then(function(E){ var l = ((E && E.videos || {}).lecciones || []).filter(function(x){ return !x.tiene_video; })[0]; if(l) pedir({ accion:'pedir', tipo:'generar_leccion', leccion:l.slug }, null, 'Pedido el vídeo de «' + l.titulo + '».'); else toast('Todas las lecciones tienen vídeo.'); });
    });
  })();

  // número de avisos junto a cada sección nueva y arranque
  function cuentas(){ estado().then(function(E){ if(!E) return;
    var mal = 0; (E.automatizaciones || []).forEach(function(r){ (r.tareas || []).forEach(function(t){ if(t.conclusion === 'failure') mal++; }); });
    var n = document.querySelector('.nav-item[data-page="automatizaciones"]'); if(n){ var c = n.querySelector('.az-cuenta'); if(mal){ if(!c){ c = document.createElement('span'); c.className = 'az-cuenta'; n.appendChild(c); var nv = n.querySelector('.az-nuevo'); if(nv) nv.remove(); } c.textContent = mal; } else if(c) c.remove(); }
  }); }
  var arrancar = function(){ if(!window.__aurzaneSb){ return setTimeout(arrancar, 400); } pintarInicio(); cuentas();
    var h = (location.hash || '').slice(1); if(NUEVAS[h]){ var nn = document.querySelector('.nav-item[data-page="' + h + '"]'); if(nn) setTimeout(function(){ nn.click(); }, 600); } };
  arrancar();
  setInterval(function(){ estado(true).then(function(){ var a = document.querySelector('.page.active'); var k = a && a.id.replace('page-', ''); if(PINTAR[k] && k !== 'resumen') PINTAR[k](); pintarInicio(); cuentas(); }); }, 120000);
})();
</script>
'''
JS = JS.replace('__FOTOS__', json.dumps(FOTOS, ensure_ascii=False))
t = t.replace('</head>', CSS + '</head>', 1)
t = t.replace('</body>', JS + '</body>', 1)
if t != s:
    copia = os.path.join(base, 'aurzane.com', 'eliminar', 'admin-control-' + hoy)
    os.makedirs(copia, exist_ok=True)
    if not os.path.exists(os.path.join(copia, 'admin.html')): shutil.copy(f, os.path.join(copia, 'admin.html'))
    open(f, 'w', encoding='utf-8').write(t)
    print('admin.html: panel de control (fases 1-5) aplicado')
else:
    print('admin.html: sin cambios')
