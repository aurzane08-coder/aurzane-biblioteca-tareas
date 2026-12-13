"""El DECE ve, descarga y firma los informes de sus estudiantes (13/12/2026, pedido de Adrian).

- Rol «orientador» (DECE) y administración: «Ver informe», «PDF» y «Word» en cada estudiante con alguna evaluación
  terminada, sin esperar a que el estudiante lo comparta (la base de datos lo permite con colegio_informes_dece.sql
  y deja registro de cada apertura). Rol «dirección»: igual que antes, solo si el estudiante lo comparte.
- «Descargar resultados (Excel)»: un .xlsx con dos hojas, «Estudiantes» (avance) y «Resultados» (CHASIDE, Holland,
  AF5, CHTE, APT-B y APT-A de cada estudiante).
- «Descargar todos los informes (ZIP)»: el PDF y el Word de cada estudiante en un solo archivo.
- Textos del panel y del portal del estudiante cambiados para decir la verdad: el DECE ve el informe.
Repetible: cada cambio se aplica solo si falta. Copia previa en ovp.aurzane.com/eliminar/colegio-informes-FECHA/."""
import os, sys, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
pub = os.path.join(base, 'ovp.aurzane.com', 'public_html')

COLEGIO = [
    # Textos
    ('<li>Ve su informe y decide si lo comparte con el colegio.</li>',
     '<li>Ve su informe; el DECE lo revisa y lo firma.</li>'),
    ('<p>El avance se actualiza solo. El informe aparece cuando el estudiante decide compartirlo contigo.</p>',
     '<p id="txtInf">El avance se actualiza solo. En cuanto un estudiante termina una evaluación, el DECE puede ver su informe, descargarlo en PDF o Word y firmarlo.</p>'),
    ('<p class="aviso-priv">Por privacidad, el colegio ve el avance de cada estudiante y solo ve el informe si el propio estudiante lo comparte desde «Mi cuenta» en su portal.</p>',
     '<p class="aviso-priv" id="avisoInf">Por privacidad, el informe completo solo lo ven el DECE, que lo revisa y lo firma, y AURZANE. Dirección ve el avance y el informe solo si el estudiante lo comparte desde «Mi cuenta». Cada apertura de un informe queda registrada.</p>'),
    ('<span>comparten su informe</span>', '<span id="kComTxt">con informe disponible</span>'),
    # Botones de descarga de todos
    ('<button class="btn btn-g" type="button" id="csv">Descargar lista (CSV)</button>',
     '<button class="btn btn-g" type="button" id="csv">Descargar lista (CSV)</button>'
     '<button class="btn btn-p" type="button" id="xlsx" hidden>Descargar resultados (Excel)</button>'
     '<button class="btn btn-g" type="button" id="zipInf" hidden>Descargar todos los informes (PDF y Word)</button>'
     '<span id="msgTodos" class="nada" aria-live="polite" style="flex-basis:100%"></span>'),
    # Cifra: informes disponibles para el DECE, compartidos para dirección
    ("EST.forEach(function (e) { e._e = estado(e); n[e._e]++; if (e.comparte) com++; });",
     "EST.forEach(function (e) { e._e = estado(e); n[e._e]++; if (ORIENTA() ? e.completadas : e.comparte) com++; });\n"
     "      $('kComTxt').textContent = ORIENTA() ? 'con informe disponible' : 'comparten su informe';\n"
     "      $('xlsx').hidden = $('zipInf').hidden = !ORIENTA();"),
    # Fila: Ver informe, PDF y Word
    ("var inf = x.comparte && x.completadas ? '<button class=\"btn btn-g btn-s\" type=\"button\" data-inf=\"' + x.cliente_id + '\">Ver informe</button>' : ",
     "var inf = x.completadas && (ORIENTA() || x.comparte) ? '<span class=\"inf-acc\"><button class=\"btn btn-g btn-s\" type=\"button\" data-inf=\"' + x.cliente_id + '\">Ver informe</button>"
     "<button class=\"btn btn-g btn-s\" type=\"button\" data-inf=\"' + x.cliente_id + '\" data-desc=\"pdf\" aria-label=\"Descargar el informe en PDF\">PDF</button>"
     "<button class=\"btn btn-g btn-s\" type=\"button\" data-inf=\"' + x.cliente_id + '\" data-desc=\"word\" aria-label=\"Descargar el informe en Word\">Word</button></span>' : "),
    ("var c = $('fc').value, L = INT.filter(", "var c = $('fc').value, L = INT.filter("),   # ancla de control (no cambia)
    # Al abrir desde «PDF» o «Word», descarga en cuanto el informe está listo
    ("      generarInformeOVP(cli, el.membrete, inc, el.profesional);\n      window.scrollTo(0, 0);",
     "      generarInformeOVP(cli, el.membrete, inc, el.profesional);\n      window.scrollTo(0, 0);\n"
     "      if (b.dataset.desc) setTimeout(function () { var k = $(b.dataset.desc === 'pdf' ? 'descargarPdfBtn' : 'descargarWordBtn'); if (k) k.click(); }, 700);"),
    ("'No se pudo abrir el informe. Puede que el estudiante haya dejado de compartirlo.'",
     "'No se pudo abrir el informe. Inténtalo de nuevo en un momento.'"),
    # Funciones nuevas, dentro del panel
    ("    $('volver').onclick = function () {",
     "    /* colegio-informes */\n"
     "    function ORIENTA() { return !!col && (col.rol === 'orientador' || col.rol === 'admin'); }\n"
     "    var LIB = { xlsx: 'https://cdn.jsdelivr.net/npm/xlsx@0.18.5/dist/xlsx.full.min.js', zip: 'https://cdn.jsdelivr.net/npm/jszip@3.10.1/dist/jszip.min.js' };\n"
     "    function lib(u, g) { return window[g] ? Promise.resolve() : new Promise(function (ok, ko) { var s = document.createElement('script'); s.src = u; s.onload = ok; s.onerror = function () { ko(new Error('No se pudo cargar la herramienta de descarga. Revisa tu conexión.')); }; document.head.appendChild(s); }); }\n"
     "    function cargarDatos(d) {\n"
     "      cha_responses = {}; (d.chaside || []).forEach(function (x) { cha_responses[x.pregunta_num] = x.respuesta; });\n"
     "      holland_rows = d.holland || [];\n"
     "      af5_responses = {}; (d.af5 || []).forEach(function (x) { af5_responses[x.pregunta_num] = x.valor; });\n"
     "      cht_responses = {}; (d.chte || []).forEach(function (x) { cht_responses[x.pregunta_num] = x.respuesta; });\n"
     "      apt_b_rows = d.apt_b || []; apt_a_rows = d.apt_a || [];\n"
     "    }\n"
     "    function grupo(e) { e = parseInt(e, 10); return !e ? 'adulto' : e <= 12 ? 'primaria' : e <= 14 ? 'eso12' : e <= 16 ? 'eso34' : e <= 18 ? 'bach' : e <= 25 ? 'universitario' : 'adulto'; }\n"
     "    function sexo(s) { s = String(s || '').trim().toLowerCase(); return (s === 'f' || s.indexOf('fem') === 0 || s === 'mujer') ? 'F' : (s === 'm' || s.indexOf('mas') === 0 || s === 'hombre' || s.indexOf('var') === 0) ? 'M' : ''; }\n"
     "    function resultados(d) {\n"
     "      var cli = d.cliente, inc = ovpTestsDelInforme(cli), o = {}; cargarDatos(d);\n"
     "      function nom(x) { return x && (x.name || x.key || ''); }\n"
     "      try { if (inc.indexOf('chaside') >= 0) { var r = computeChaside(); o['CHASIDE: 1.ª área'] = (CHA_AREA_INFO[r[0].letter] || {}).name || r[0].letter; o['CHASIDE: 2.ª área'] = (CHA_AREA_INFO[r[1].letter] || {}).name || r[1].letter; } } catch (e) {}\n"
     "      try { if (inc.indexOf('holland') >= 0) { var h = computeHolland(holland_rows); o['Holland: código'] = h.codigo; h.rows.forEach(function (x) { o['Holland: ' + x.name + ' (0-10)'] = x.score; }); } } catch (e) {}\n"
     "      try { if (inc.indexOf('af5') >= 0) { var a = computeAF5(cli.grupo_normativo || grupo(cli.edad), sexo(cli.sexo)); Object.keys(a).forEach(function (k) { o['AF5: ' + a[k].name + ' (centil)'] = a[k].centil == null ? '' : a[k].centil; }); } } catch (e) {}\n"
     "      try { if (inc.indexOf('chte') >= 0) { var c = computeCHTE(); Object.keys(c).forEach(function (k) { o['CHTE: ' + c[k].name + ' (%)'] = c[k].pct; }); } } catch (e) {}\n"
     "      try { if (inc.indexOf('apt_b') >= 0) { var b = computeAPTB(apt_b_rows); ['O', 'L', 'RE', 'VP'].forEach(function (k) { if (b[k]) o['APT-B: ' + nom(b[k]) + ' (%)'] = b[k].pct; }); } } catch (e) {}\n"
     "      try { if (inc.indexOf('apt_a') >= 0) { var p = computeAPTA(apt_a_rows); Object.keys(p).forEach(function (k) { if (p[k] && typeof p[k] === 'object' && 'pct' in p[k]) o['APT-A: ' + nom(p[k]) + ' (%)'] = p[k].pct; }); } } catch (e) {}\n"
     "      return o;\n"
     "    }\n"
     "    function conInforme() { return filtrados().filter(function (x) { return x.completadas; }); }\n"
     "    function limpio(s) { return String(s || 'estudiante').normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').replace(/[^A-Za-z0-9]+/g, '-').replace(/^-+|-+$/g, '').toLowerCase(); }\n"
     "    async function todos(btn, motivo, cada) {\n"
     "      var L = conInforme(), msg = $('msgTodos'), txt = btn.textContent;\n"
     "      if (!L.length) { msg.textContent = 'Todavía no hay estudiantes con evaluaciones terminadas' + ($('fc').value || $('fe').value || $('fq').value ? ' con estos filtros.' : '.'); return; }\n"
     "      $('xlsx').disabled = $('zipInf').disabled = true;\n"
     "      try {\n"
     "        for (var i = 0; i < L.length; i++) {\n"
     "          btn.textContent = 'Preparando ' + (i + 1) + ' de ' + L.length + '…';\n"
     "          var r = await sb.rpc('colegio_informe', { p_cliente: L[i].cliente_id, p_motivo: motivo });\n"
     "          if (r.error || !r.data) throw new Error('No se pudo leer el informe de ' + (L[i].nombre || 'un estudiante') + '.');\n"
     "          await cada(L[i], r.data);\n"
     "        }\n"
     "        return L.length;\n"
     "      } finally { btn.textContent = txt; $('xlsx').disabled = $('zipInf').disabled = false; }\n"
     "    }\n"
     "    function bajar(blob, nombre) { var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = nombre; document.body.appendChild(a); a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 4000); }\n"
     "    $('xlsx').onclick = async function () {\n"
     "      var msg = $('msgTodos'); msg.textContent = '';\n"
     "      try {\n"
     "        await lib(LIB.xlsx, 'XLSX');\n"
     "        var filas = [], cols = ['Estudiante', 'Curso', 'Edad', 'Evaluaciones terminadas'];\n"
     "        var n = await todos(this, 'excel', function (x, d) {\n"
     "          var o = resultados(d), f = { 'Estudiante': x.nombre || '', 'Curso': x.curso || '', 'Edad': d.cliente.edad || '', 'Evaluaciones terminadas': x.completadas };\n"
     "          Object.keys(o).forEach(function (k) { if (cols.indexOf(k) < 0) cols.push(k); f[k] = o[k]; }); filas.push(f);\n"
     "        });\n"
     "        if (!n) return;\n"
     "        var wb = XLSX.utils.book_new();\n"
     "        var av = [['Estudiante', 'Curso', 'Completadas', 'Elegidas', 'Estado', 'Comparte con dirección', 'Última actividad']].concat(filtrados().map(function (x) { return [x.nombre || '', x.curso || '', x.completadas, x.elegidas, NOM[x._e], x.comparte ? 'Sí' : 'No', (x.ultima || x.creado || '').slice(0, 10)]; }));\n"
     "        var h1 = XLSX.utils.aoa_to_sheet(av); h1['!cols'] = [{ wch: 30 }, { wch: 12 }, { wch: 12 }, { wch: 10 }, { wch: 13 }, { wch: 22 }, { wch: 16 }];\n"
     "        var h2 = XLSX.utils.json_to_sheet(filas, { header: cols }); h2['!cols'] = cols.map(function (c, i) { return { wch: i ? Math.min(Math.max(c.length + 2, 10), 34) : 30 }; });\n"
     "        XLSX.utils.book_append_sheet(wb, h2, 'Resultados'); XLSX.utils.book_append_sheet(wb, h1, 'Estudiantes');\n"
     "        XLSX.writeFile(wb, 'resultados-' + limpio(col.codigo || col.nombre) + '-' + new Date().toISOString().slice(0, 10) + '.xlsx');\n"
     "        msg.textContent = 'Excel descargado: ' + n + (n === 1 ? ' estudiante.' : ' estudiantes.');\n"
     "      } catch (e) { msg.textContent = e.message || 'No se pudo preparar el Excel. Inténtalo de nuevo.'; }\n"
     "    };\n"
     "    $('zipInf').onclick = async function () {\n"
     "      var msg = $('msgTodos'); msg.textContent = '';\n"
     "      try {\n"
     "        await lib(LIB.zip, 'JSZip'); var zip = new JSZip(), usados = {};\n"
     "        var n = await todos(this, 'zip', async function (x, d) {\n"
     "          cargarDatos(d); var cli = d.cliente, inc = ovpTestsDelInforme(cli), el = await OVPOpciones.resolver(sb, cli);\n"
     "          generarInformeOVP(cli, el.membrete, inc, el.profesional);\n"
     "          var nb = limpio(x.nombre); usados[nb] = (usados[nb] || 0) + 1; if (usados[nb] > 1) nb += '-' + usados[nb];\n"
     "          var carpeta = x.curso ? zip.folder(limpio(x.curso)) : zip;\n"
     "          carpeta.file('informe-' + nb + '.pdf', await OVPExport.generarPDF());\n"
     "          carpeta.file('informe-' + nb + '.docx', await OVPExport.generarWord());\n"
     "        });\n"
     "        $('reportContent').innerHTML = '';\n"
     "        if (!n) return;\n"
     "        this.textContent = 'Comprimiendo…';\n"
     "        bajar(await zip.generateAsync({ type: 'blob' }), 'informes-' + limpio(col.codigo || col.nombre) + '-' + new Date().toISOString().slice(0, 10) + '.zip');\n"
     "        this.textContent = 'Descargar todos los informes (PDF y Word)';\n"
     "        msg.textContent = 'Listo: ' + n + (n === 1 ? ' informe' : ' informes') + ' en PDF y Word, en carpetas por curso.';\n"
     "      } catch (e) { $('reportContent').innerHTML = ''; msg.textContent = e.message || 'No se pudieron preparar los informes. Inténtalo de nuevo.'; }\n"
     "    };\n"
     "    $('volver').onclick = function () {"),
]
CSS_COLEGIO = ('<style id="colegio-informes">.inf-acc{display:inline-flex;gap:6px;flex-wrap:wrap}'
               '#xlsx[hidden],#zipInf[hidden]{display:none}#msgTodos:empty{display:none}</style>')

PORTAL = [
    ("Tu colegio ve cuántas evaluaciones llevas. Tu informe solo lo ve si tú lo compartes.</p>",
     "Tu colegio ve cuántas evaluaciones llevas. Tu informe lo ven el DECE de tu colegio, que lo revisa y lo firma, y AURZANE. Si quieres, también puedes compartirlo con la dirección.</p>"),
    ("<span>Compartir mi informe con ${nombre}</span>", "<span>Compartir mi informe también con la dirección de ${nombre}</span>"),
]


def aplicar(nombre, cambios, extra=None):
    f = os.path.join(pub, nombre)
    s = open(f, encoding='utf-8').read(); s0 = s
    for viejo, nuevo in cambios:
        if viejo == nuevo:
            continue
        if nuevo in s:
            continue
        if viejo not in s:
            print('  ¡no encontrado en ' + nombre + '!:', viejo[:90]); sys.exit(1)
        s = s.replace(viejo, nuevo, 1)
    if extra and extra not in s:
        s = s.replace('</head>', extra + '</head>', 1)
    if s != s0:
        copia = os.path.join(base, 'ovp.aurzane.com', 'eliminar', 'colegio-informes-' + hoy, nombre)
        if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(f, copia)
        open(f + '.tmp', 'w', encoding='utf-8').write(s); os.replace(f + '.tmp', f); print(nombre + ': actualizado')
    else:
        print(nombre + ' sin cambios')


aplicar('colegio.html', COLEGIO, CSS_COLEGIO)
aplicar('portal.html', PORTAL)
