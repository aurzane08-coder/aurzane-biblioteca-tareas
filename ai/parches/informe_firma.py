"""Firma del informe OVP (13/12/2026, Adrian).
- La firma de quien legaliza el informe va centrada (la imagen salía pegada a la izquierda).
- En el informe de un colegio no va la firma de Adrian: si el colegio no ha subido la firma de su orientador u
  orientadora, sale un espacio centrado para firmar y sellar a mano («Orientación DECE · colegio»).
- «Profesional a cargo» dice el DECE del colegio en lugar de Adrian.
Toca informe-v2.js e informe-v2.css de ovp.aurzane.com y sube su versión en las páginas que los cargan.
Repetible. Copia previa en ovp.aurzane.com/eliminar/informe-firma-FECHA/."""
import os, sys, re, shutil, datetime, hashlib
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
pub = os.path.join(base, 'ovp.aurzane.com', 'public_html')


def guardar(nombre, s, s0):
    if s == s0:
        print(nombre + ' sin cambios'); return False
    f = os.path.join(pub, nombre)
    copia = os.path.join(base, 'ovp.aurzane.com', 'eliminar', 'informe-firma-' + hoy, nombre)
    if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(f, copia)
    open(f + '.tmp', 'w', encoding='utf-8').write(s); os.replace(f + '.tmp', f); print(nombre + ': actualizado'); return True


# --- informe-v2.js ---
f = os.path.join(pub, 'informe-v2.js'); s = open(f, encoding='utf-8').read(); s0 = s
MARCA = '/* informe-firma-colegio */'
if MARCA not in s:
    a = "    var aCargo = conFirma ? (firmaTitulo || 'Psicólogo clínico') : firmaNombre;"
    assert a in s, 'aCargo'
    s = s.replace(a, a + "\n    " + MARCA + "\n    var deColegio = !!(membrete && membrete.id && String(membrete.nombre_marca || '').trim() && !/^AURZANE$/i.test(String(membrete.nombre_marca).trim()));", 1)
    # «Profesional a cargo»
    a = ": aCargo + '</b>' + (firmaRegistro ? ', ' + firmaRegistro : '')) + '.</p>' /* firma-colegio-cargo */"
    assert a in s, 'cargo'
    s = s.replace(a, ": (deColegio ? 'Orientación (DECE) de ' + txt(membrete.nombre_marca) + '</b>' : aCargo + '</b>' + (firmaRegistro ? ', ' + firmaRegistro : ''))) + '.</p>' /* firma-colegio-cargo */", 1)
    # Bloque de firma: colegio sin firma subida → espacio para firmar a mano
    a = "+ '</div>' : (\n'<div class=\"signature-block\">' +"
    assert a in s, 'firma'
    s = s.replace(a, "+ '</div>' : deColegio ? ('<div class=\"signature-block sig-colegio\"><div class=\"sig-espacio\" aria-hidden=\"true\"></div>"
                     "<div class=\"sig-name\">Firma y sello</div><div class=\"sig-title\">Orientación (DECE) · ' + txt(membrete.nombre_marca) + '</div></div>') : (\n'<div class=\"signature-block\">' +", 1)
guardar('informe-v2.js', s, s0)

# --- informe-v2.css ---
f = os.path.join(pub, 'informe-v2.css'); c = open(f, encoding='utf-8').read(); c0 = c
CSS = ("/*informe-firma:inicio*/.signature-block .sig-img{margin:0 auto 6px!important}"
       ".signature-block .sig-espacio{height:78px;width:280px;max-width:70%;margin:0 auto 8px;border-bottom:1px solid rgba(23,24,23,.5)}"
       ".signature-block{display:flex;flex-direction:column;align-items:center;text-align:center}/*informe-firma:fin*/")
c = re.sub(r'/\*informe-firma:inicio\*/.*?/\*informe-firma:fin\*/', '', c, flags=re.S).rstrip() + '\n' + CSS + '\n'
guardar('informe-v2.css', c, c0)

# --- versión nueva en las páginas que los cargan (para que nadie vea la copia vieja en caché) ---
for arch in ('informe-v2.js', 'informe-v2.css'):
    v = hashlib.md5(open(os.path.join(pub, arch), 'rb').read()).hexdigest()[:8]
    for pag in os.listdir(pub):
        if not pag.endswith('.html'): continue
        p = os.path.join(pub, pag); h = open(p, encoding='utf-8').read(); h0 = h
        h = re.sub(re.escape(arch) + r'\?v=[A-Za-z0-9]+', arch + '?v=' + v, h)
        if h != h0: guardar(pag, h, h0)
