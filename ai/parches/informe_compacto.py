"""Informe de OVP más compacto al imprimir y al descargar en PDF (22/12/2026, Adrian: «reducir el espaciado y el tamaño de las
gráficas, ocupa todo el largo de las hojas y son muchas»). Con el informe de ejemplo: de 16 a 9 hojas al imprimir y un 27 % menos de
alto en la descarga en PDF, con la misma letra y el mismo contenido:
  - gráficas más pequeñas y centradas (barras hasta 190 px de alto, radar 230 px);
  - menos aire en títulos, cajas, tarjetas y listas;
  - las tarjetas de dimensiones, las de hábitos y las barras por dimensión van a dos columnas;
  - los títulos ya no se quedan sueltos al final de una hoja.
En pantalla no cambia nada. Va al final de ovp.aurzane.com/informe-v2.css (bloque marcado, repetible) y cambia la versión
?v= en las páginas que lo cargan (portal, colegio, generar-informe e informe de ejemplo) para que se vea sin caché.
Copia previa en aurzane.com/eliminar/informe-compacto-FECHA/."""
import os, sys, re, shutil, datetime, hashlib
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
ovp = os.path.join(base, 'ovp.aurzane.com', 'public_html')
CSS = r"""@media print{
  @page{size:A4;margin:11mm 11mm 12mm}
  html{font-size:13px}
  .aurzane-report.report,.aurzane-report .report{padding:0 4px!important}
  .aurzane-report .report-head{margin:0 0 14px!important;padding:16px 22px 14px!important}
  .aurzane-report p,.aurzane-report li{line-height:1.45!important}
  .aurzane-report h2.section-title{font-size:1.15rem;margin:14px 0 4px!important;break-after:avoid;page-break-after:avoid}
  .aurzane-report h3.sub-title{font-size:.98rem;margin:12px 0 4px!important;break-after:avoid;page-break-after:avoid}
  .aurzane-report .module-divider{margin:14px 0 6px!important;padding:0!important}
  .aurzane-report .section-note{margin-bottom:8px!important;break-after:avoid;page-break-after:avoid}
  .aurzane-report .methodology,.aurzane-report .interpretive-disclaimer{padding:10px 14px!important;margin:8px 0 14px!important;line-height:1.45!important}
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
  .aurzane-report .applicant-box{padding:8px 0!important;margin-bottom:10px!important}
  .aurzane-report .signature-block{margin-top:16px!important;break-inside:avoid}
}
/* misma compactación en la descarga en PDF (informe-export.js copia el informe con la clase exportando-pdf) */
.exportando-pdf,.exportando-pdf .report{padding:0 4px!important}
.exportando-pdf .report-head{margin:0 0 14px!important;padding:16px 22px 14px!important}
.exportando-pdf p,.exportando-pdf li{line-height:1.45!important}
.exportando-pdf h2.section-title{font-size:1.15rem;margin:14px 0 4px!important;break-after:avoid;page-break-after:avoid}
.exportando-pdf h3.sub-title{font-size:.98rem;margin:12px 0 4px!important;break-after:avoid;page-break-after:avoid}
.exportando-pdf .module-divider{margin:14px 0 6px!important;padding:0!important}
.exportando-pdf .section-note{margin-bottom:8px!important;break-after:avoid;page-break-after:avoid}
.exportando-pdf .methodology,.exportando-pdf .interpretive-disclaimer{padding:10px 14px!important;margin:8px 0 14px!important;line-height:1.45!important}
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
.exportando-pdf .applicant-box{padding:8px 0!important;margin-bottom:10px!important}
.exportando-pdf .signature-block{margin-top:16px!important;break-inside:avoid}
.exportando-pdf .chart-box img{max-height:200px!important}"""
INI, FIN = '/*informe-compacto:inicio*/', '/*informe-compacto:fin*/'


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
v = hashlib.md5(nuevo.encode()).hexdigest()[:8]
for h in ('portal.html', 'colegio.html', 'generar-informe.html', 'informe-ejemplo.html'):
    r = os.path.join(ovp, h)
    if not os.path.isfile(r): continue
    s = open(r, encoding='utf-8').read()
    print(h, guardar(r, re.sub(r'informe-v2\.css(\?v=[0-9a-z]+)?"', 'informe-v2.css?v=' + v + '"', s)))
