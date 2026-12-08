"""Portal del estudiante entero con diseño (08/12/2026, skill diseno-aurzane): ninguna vista blanca ni plana.
- Cabecera de cada apartado (Evaluaciones, Mi informe, Dónde estudiar, Mi cuenta) con foto real distinta y capa verde.
- Inicio: bloque principal teñido; «Tus evaluaciones» y «Carreras que encajan» con color.
- Evaluaciones: tarjetas y rutas con franja y fondo de color propio.
- Dónde estudiar: áreas teñidas (principal en violeta, la otra en azul), chips con color y herramientas con franja.
- Mi cuenta: cada bloque con su color y etiquetas sin mayúsculas sostenidas.
Repetible (bloque marcado). Copia previa en ovp.aurzane.com/eliminar/portal-diseno-FECHA/."""
import os, sys, re, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
f = os.path.join(base, 'ovp.aurzane.com', 'public_html', 'portal.html')
U = 'https://images.unsplash.com/'
FOTOS = {   # apartado: (id de Unsplash, autor) del banco de AURZANE, ninguna usada en el canal ni en el Inicio
    'tests': ('photo-1486312338219-ce68d2c6f44d', 'Glenn Carstens-Peters'),
    'informe': ('photo-1654356709115-3f68998bead4', 'Chris Vasquez'),
    'estudiar': ('photo-1667831083048-4ddd6a8cd4db', 'Oona Ahonen'),
    'cuenta': ('photo-1499914485622-a88fac536970', 'Christin Hume'),
}
COLS = [('#2457B0', '#A9C6F5'), ('#6A41C4', '#C9B2F7'), ('#A84B0C', '#F5A05A'), ('#7A5B00', '#F2D06B'), ('#1F6B52', '#8FD1B4'), ('#6B5E40', '#E8DFC9')]

css = ["""
/* ===== portal con diseño (portal_diseno.py) ===== */
.test-card,.sel-test,.ov-tile,.ov-area,.ov-area-mini,.ov-herr>*,.panel{--c:var(--c2)}
html:not(.az-claro) :is(.test-card,.sel-test,.ov-tile,.ov-area,.ov-area-mini,.ov-herr>*,.panel),html[data-tema="oscuro"] :is(.test-card,.sel-test,.ov-tile,.ov-area,.ov-area-mini,.ov-herr>*,.panel){--c:var(--c1)}
.page-head{position:relative;overflow:hidden;border-radius:20px;padding:30px 28px 24px;min-height:150px;display:flex;align-items:flex-end;background:#16392E center 40%/cover;margin-bottom:22px}
.page-head::before{content:"";position:absolute;inset:0;background:linear-gradient(100deg,rgba(15,36,29,.95) 0%,rgba(15,36,29,.8) 55%,rgba(15,36,29,.45) 100%)}
.page-head>div{position:relative;z-index:1}
.page-head h2{color:#fff!important;font-size:clamp(1.6rem,3vw,2.2rem)!important}
.page-head p{color:#E7E4DC!important;max-width:60ch}
.page-head::after{position:absolute;top:9px;right:12px;z-index:1;font:500 .64rem 'Instrument Sans',sans-serif;color:rgba(255,255,255,.8);background:rgba(10,20,16,.5);padding:2px 8px;border-radius:99px}
.ov-hero{background:color-mix(in srgb,#C98A0B 9%,var(--navy-2))!important;border-left:5px solid #C98A0B!important}
.test-card,.sel-test,.ov-tile,.ov-area,.ov-area-mini,.ov-herr>*,.panel{border-left:5px solid var(--c)!important;background:color-mix(in srgb,var(--c) 8%,var(--navy-2))!important}
.test-card,.sel-test,.ov-tile,.ov-area,.ov-area-mini,.ov-herr>*,.panel{--c1:#A9C6F5;--c2:#2457B0}
.ov-chip{border-color:color-mix(in srgb,var(--c) 45%,transparent)!important;background:color-mix(in srgb,var(--c) 10%,var(--navy-2))!important}
.panel-head{background:color-mix(in srgb,var(--c) 12%,transparent)}
.panel-head h3::before{content:"";display:inline-block;width:10px;height:10px;border-radius:50%;background:var(--c);margin-right:10px;vertical-align:2px}
.a-lbl,.field label,.field>span{text-transform:none!important;letter-spacing:0!important;font-family:'Instrument Sans',sans-serif!important;font-size:.8rem!important;font-weight:600}
.chip-test.active{background:var(--gold)!important;color:var(--navy)!important}
"""]
for k, (fid, autor) in FOTOS.items():
    css.append(f"#page-{k} .page-head{{background-image:url('{U}{fid}?auto=format&fit=crop&w=1600&q=70')}}#page-{k} .page-head::after{{content:'Foto: {autor} / Unsplash'}}")
for i, (c2, c1) in enumerate(COLS):
    n = f'{len(COLS)}n+{i + 1}'
    css.append(f".test-card:nth-child({n}),.sel-test:nth-child({n}),.ov-tile:nth-child({n}),.ov-herr>*:nth-child({n}),.panel:nth-of-type({n}),"
               f".ov-area:nth-of-type({n}),.ov-area-mini:nth-of-type({n}){{--c1:{c1};--c2:{c2}}}")
css.append('html.az-claro:not([data-tema="oscuro"]){--ok:#2F6B22}')   # «Completada» legible en claro
# Barra de pestañas en tablet y móvil (≤ 900 px): el fondo es verde oscuro fijo en los dos temas, así que el texto va claro
css.append("@media(max-width:900px){.sidebar .nav-item:not(.active){color:rgba(242,239,230,.88)}.sidebar .nav-item:not(.active) svg{opacity:1}"
           ".sidebar .nav-item:not(.active):hover{background:rgba(255,255,255,.1);color:#fff}"
           ".sidebar .nav-item .nav-badge{background:#F2C14E;color:#14251F;border-color:transparent}"
           ".sidebar .nav-item.active{background:#F7F4EC;color:#14251F}}")
CSS = '\n'.join(css)
JS = ''
INI, FIN = '<!-- portal-diseno:inicio -->', '<!-- portal-diseno:fin -->'
s = open(f, encoding='utf-8').read(); s0 = s
s = re.sub(re.escape(INI) + r'.*?' + re.escape(FIN) + r'\n?', '', s, flags=re.S)
s = s.replace('</body>', INI + '<style id="portal-diseno">' + CSS + '</style>' + FIN + '\n</body>', 1)
if s != s0:
    copia = os.path.join(base, 'ovp.aurzane.com', 'eliminar', 'portal-diseno-' + hoy, 'portal.html')
    if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(f, copia)
    open(f + '.tmp', 'w', encoding='utf-8').write(s); os.replace(f + '.tmp', f); print('portal.html: portal con diseño')
else:
    print('portal.html sin cambios')
