"""Informe de OVP más compacto al imprimir y al descargar en PDF (22/12/2026, Adrian: «reducir el espaciado y el tamaño de las
gráficas, ocupa todo el largo de las hojas y son muchas»; después: «el tamaño de letra debe ser 12», «que no salgan esos guiones»
y «ese espacio lo podrías ocupar mejor» sobre los datos del postulante).
  - gráficas más pequeñas y centradas (barras hasta 190 px de alto, radar 230 px);
  - menos aire en títulos, cajas, tarjetas y listas; tarjetas de dimensiones y de hábitos a dos columnas;
  - los títulos ya no se quedan sueltos al final de una hoja;
  - texto a 12 pt en la hoja (en la descarga en PDF, 17 px sobre los 760 px de ancho de la copia = 12 pt en A4);
  - postulante, edad, institución y curso en una sola fila, y «Profesional a cargo» debajo, sin montarse;
  - textos sin guiones: «vocacional y profesional» (antes «vocacional-profesional»), «sensoperceptivo», «saber hacer»,
    «de 1 a 99», y el código Holland como «Investigador, Social y Artístico» (antes con rayas). Los nombres de las pruebas
    (APT-A, APT-B) y los números de registro se dejan como son.
En pantalla solo cambian los textos. Va al final de ovp.aurzane.com/informe-v2.css (bloque marcado, repetible), cambia esos textos
en los .js y páginas del informe y pone versiones nuevas (?v=) para que se vea sin caché.
Copia previa en aurzane.com/eliminar/informe-compacto-FECHA/."""
import os, sys, re, shutil, datetime, hashlib
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
ovp = os.path.join(base, 'ovp.aurzane.com', 'public_html')
CSS = r"""@media print{
  @page{size:A4;margin:11mm 11mm 12mm}
  html{font-size:16px}
  .aurzane-report p,.aurzane-report li,.aurzane-report td,.aurzane-report th,.aurzane-report .career-list,.aurzane-report .dim-name,.aurzane-report .a-val{font-size:12pt!important}
  .aurzane-report .a-item:first-child .a-val{font-size:13pt!important}
  .aurzane-report.report,.aurzane-report .report{padding:0 4px!important}
  .aurzane-report .report-head{margin:0 0 14px!important;padding:16px 22px 14px!important}
  .aurzane-report p,.aurzane-report li{line-height:1.45!important}
  .aurzane-report h2.section-title{font-size:1.15rem;margin:14px 0 4px!important;break-after:avoid;page-break-after:avoid}
  .aurzane-report h3.sub-title{font-size:.98rem;margin:12px 0 4px!important;break-after:avoid;page-break-after:avoid}
  .aurzane-report .module-divider{margin:14px 0 6px!important;padding:0!important}
  .aurzane-report .section-note{margin-bottom:8px!important;break-after:avoid;page-break-after:avoid}
  .aurzane-report .methodology,.aurzane-report .interpretive-disclaimer{padding:10px 14px!important;margin:8px 0 14px!important;line-height:1.45!important}
  .aurzane-report .brief-row{grid-template-columns:1fr!important;gap:8px!important;margin-bottom:10px!important;padding-bottom:8px!important}
  .aurzane-report .brief-col p,.aurzane-report .section-note,.aurzane-report .methodology,.aurzane-report .interpretive-disclaimer,.aurzane-report .conclusion-box,.aurzane-report .fb-body,.aurzane-report .interp-def{font-size:12pt!important}
  .aurzane-report .chart-box{padding:8px 10px!important;margin:0 auto 10px!important;max-width:520px;break-inside:avoid;page-break-inside:avoid}
  .aurzane-report .chart-box svg{width:100%!important;height:auto!important;max-height:190px}
  .aurzane-report .chart-box svg[viewBox="0 0 420 410"]{max-height:230px}
  .aurzane-report .finding-block{margin-bottom:10px!important}
  .aurzane-report .finding-block .fb-head{padding:7px 14px!important}
  .aurzane-report .finding-block .fb-body{padding:9px 14px!important}
  .aurzane-report .finding-block p{margin-bottom:5px!important}
  .aurzane-report .career-card{padding:10px 14px!important}
  .aurzane-report .career-card .career-list{line-height:1.45!important;margin-bottom:6px!important}
  .aurzane-report .career-grid{gap:10px!important}
  .aurzane-report .conclusion-box{padding:10px 14px!important;margin-bottom:12px!important}
  .aurzane-report .conclusion-box p{line-height:1.5!important;margin-bottom:7px!important}
  .aurzane-report .dim-list{display:grid!important;grid-template-columns:1fr 1fr;column-gap:22px;row-gap:0}
  .aurzane-report .dim-row{padding:3px 0!important;margin:0!important;break-inside:avoid}
  .aurzane-report .interp-list{display:grid!important;grid-template-columns:1fr 1fr;gap:8px!important}
  .aurzane-report .interp-item{padding:8px 11px!important;margin:0!important;break-inside:avoid;page-break-inside:avoid}
  .aurzane-report .interp-item p{margin-bottom:3px!important}
  .aurzane-report .reco-box,.aurzane-report .reco-area{padding:8px 12px!important;margin-bottom:10px!important}
  .aurzane-report .reco-list li{padding:4px 0!important}
  .aurzane-report .exec-summary{gap:8px!important;margin-bottom:10px!important}
  .aurzane-report .exec-card{padding:8px 12px!important}
  .aurzane-report .summary-table td,.aurzane-report .summary-table th{padding:5px 8px!important}
  .aurzane-report .fichas-grid{gap:8px!important}
  .aurzane-report .fichas-grid>*{padding:8px 12px!important;margin:0!important}
  .aurzane-report .balance-grid{gap:10px!important}
  .aurzane-report .applicant-box{display:grid!important;grid-template-columns:1.4fr .6fr 1.3fr 1fr;gap:0!important;padding:4px 0 8px!important;margin-bottom:6px!important;border-bottom:1px solid var(--hair)}
  .aurzane-report .a-item{border-top:none!important;border-left:1px solid var(--hair)!important;padding:0 12px!important}
  .aurzane-report .a-item:first-child{border-left:none!important;padding-left:0!important}
  .aurzane-report .a-item .a-val{margin-top:3px!important}
  .aurzane-report .applicant-box+.section-note{margin-top:6px!important;margin-bottom:14px!important}
  .aurzane-report .signature-block{margin-top:16px!important;break-inside:avoid}
}
/* misma compactación en la descarga en PDF (informe-export.js copia el informe con la clase exportando-pdf); 17 px en esa copia = 12 pt en la hoja A4 */
.exportando-pdf p,.exportando-pdf li,.exportando-pdf td,.exportando-pdf th,.exportando-pdf .career-list,.exportando-pdf .dim-name,.exportando-pdf .a-val{font-size:17px!important}
.exportando-pdf .a-item:first-child .a-val{font-size:19px!important}
.exportando-pdf,.exportando-pdf .report{padding:0 4px!important}
.exportando-pdf .report-head{margin:0 0 14px!important;padding:16px 22px 14px!important}
.exportando-pdf p,.exportando-pdf li{line-height:1.45!important}
.exportando-pdf h2.section-title{font-size:1.15rem;margin:14px 0 4px!important;break-after:avoid;page-break-after:avoid}
.exportando-pdf h3.sub-title{font-size:.98rem;margin:12px 0 4px!important;break-after:avoid;page-break-after:avoid}
.exportando-pdf .module-divider{margin:14px 0 6px!important;padding:0!important}
.exportando-pdf .section-note{margin-bottom:8px!important;break-after:avoid;page-break-after:avoid}
.exportando-pdf .methodology,.exportando-pdf .interpretive-disclaimer{padding:10px 14px!important;margin:8px 0 14px!important;line-height:1.45!important}
.exportando-pdf .brief-row{grid-template-columns:1fr!important;gap:8px!important;margin-bottom:10px!important;padding-bottom:8px!important}
.exportando-pdf .brief-col p,.exportando-pdf .section-note,.exportando-pdf .methodology,.exportando-pdf .interpretive-disclaimer,.exportando-pdf .conclusion-box,.exportando-pdf .fb-body,.exportando-pdf .interp-def{font-size:17px!important}
.exportando-pdf .chart-box{padding:8px 10px!important;margin:0 auto 10px!important;max-width:520px;break-inside:avoid;page-break-inside:avoid}
.exportando-pdf .chart-box svg{width:100%!important;height:auto!important;max-height:190px}
.exportando-pdf .chart-box svg[viewBox="0 0 420 410"]{max-height:230px}
.exportando-pdf .finding-block{margin-bottom:10px!important}
.exportando-pdf .finding-block .fb-head{padding:7px 14px!important}
.exportando-pdf .finding-block .fb-body{padding:9px 14px!important}
.exportando-pdf .finding-block p{margin-bottom:5px!important}
.exportando-pdf .career-card{padding:10px 14px!important}
.exportando-pdf .career-card .career-list{line-height:1.45!important;margin-bottom:6px!important}
.exportando-pdf .career-grid{gap:10px!important}
.exportando-pdf .conclusion-box{padding:10px 14px!important;margin-bottom:12px!important}
.exportando-pdf .conclusion-box p{line-height:1.5!important;margin-bottom:7px!important}
.exportando-pdf .dim-list{display:grid!important;grid-template-columns:1fr 1fr;column-gap:22px;row-gap:0}
.exportando-pdf .dim-row{padding:3px 0!important;margin:0!important;break-inside:avoid}
.exportando-pdf .interp-list{display:grid!important;grid-template-columns:1fr 1fr;gap:8px!important}
.exportando-pdf .interp-item{padding:8px 11px!important;margin:0!important;break-inside:avoid;page-break-inside:avoid}
.exportando-pdf .interp-item p{margin-bottom:3px!important}
.exportando-pdf .reco-box,.exportando-pdf .reco-area{padding:8px 12px!important;margin-bottom:10px!important}
.exportando-pdf .reco-list li{padding:4px 0!important}
.exportando-pdf .exec-summary{gap:8px!important;margin-bottom:10px!important}
.exportando-pdf .exec-card{padding:8px 12px!important}
.exportando-pdf .summary-table td,.exportando-pdf .summary-table th{padding:5px 8px!important}
.exportando-pdf .fichas-grid{gap:8px!important}
.exportando-pdf .fichas-grid>*{padding:8px 12px!important;margin:0!important}
.exportando-pdf .balance-grid{gap:10px!important}
.exportando-pdf .applicant-box{display:grid!important;grid-template-columns:1.4fr .6fr 1.3fr 1fr;gap:0!important;padding:4px 0 8px!important;margin-bottom:6px!important;border-bottom:1px solid var(--hair)}
.exportando-pdf .a-item{border-top:none!important;border-left:1px solid var(--hair)!important;padding:0 12px!important}
.exportando-pdf .a-item:first-child{border-left:none!important;padding-left:0!important}
.exportando-pdf .a-item .a-val{margin-top:3px!important}
.exportando-pdf .applicant-box+.section-note{margin-top:6px!important;margin-bottom:14px!important}
.exportando-pdf .signature-block{margin-top:16px!important;break-inside:avoid}
.exportando-pdf .chart-box img{max-height:200px!important}
.exportando-pdf h2.section-title{font-size:23px!important}.exportando-pdf h3.sub-title{font-size:20px!important}"""
INI, FIN = '/*informe-compacto:inicio*/', '/*informe-compacto:fin*/'
TEXTOS = [('Vocacional-Profesional', 'Vocacional y Profesional'), ('vocacional-profesional', 'vocacional y profesional'),
          ('"Senso-perceptivo"', '"Sensoperceptivo"'), ('saber-hacer', 'saber hacer'), ('(1-99)', '(de 1 a 99)'),
          (".join(' – ')", ".reduce(function(a, n, i, l){ return a + (i ? (i === l.length - 1 ? ' y ' : ', ') : '') + n; }, '')")]
ARCH_TXT = ['informe-shared.js', 'informe-v2.js', 'informe-export.js', 'informe-opciones.js', 'colegio.html', 'portal.html', 'generar-informe.html', 'informe-ejemplo.html']
PAGINAS = ['portal.html', 'colegio.html', 'generar-informe.html', 'informe-ejemplo.html']


def guardar(ruta, nuevo):
    viejo = open(ruta, encoding='utf-8').read()
    if viejo == nuevo: return False
    copia = os.path.join(base, 'aurzane.com', 'eliminar', 'informe-compacto-' + hoy, os.path.basename(ruta))
    if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(ruta, copia)
    open(ruta + '.tmp', 'w', encoding='utf-8').write(nuevo); os.replace(ruta + '.tmp', ruta); return True


f = os.path.join(ovp, 'informe-v2.css')
t = re.sub(re.escape(INI) + r'.*?' + re.escape(FIN) + r'\n?', '', open(f, encoding='utf-8').read(), flags=re.S)
nuevo = t.rstrip() + '\n' + INI + '\n' + CSS + '\n' + FIN + '\n'
print('informe-v2.css:', guardar(f, nuevo))
ver = {'informe-v2.css': hashlib.md5(nuevo.encode()).hexdigest()[:8]}
for a in ARCH_TXT:
    r = os.path.join(ovp, a)
    if not os.path.isfile(r): continue
    s = open(r, encoding='utf-8').read(); s2 = s
    for v, n in TEXTOS: s2 = s2.replace(v, n)
    if s2 != s: print('textos', a, guardar(r, s2))
    if a.endswith('.js'): ver[a] = hashlib.md5(s2.encode()).hexdigest()[:8]
for h in PAGINAS:
    r = os.path.join(ovp, h)
    if not os.path.isfile(r): continue
    s = open(r, encoding='utf-8').read()
    for a, v in ver.items(): s = re.sub(re.escape(a) + r'(\?v=[0-9a-z]+)?"', a + '?v=' + v + '"', s)
    print('versiones', h, guardar(r, s))
