"""Mejoras de OVP tras la revisión del 06/12/2026 (petición de Adrián). Repetible (marcadores); copia previa en <web>/eliminar/ovp-mejoras-FECHA/.
1. «Que la pantalla baje sola»: al elegir una ruta (Básica, Estándar…) o «Elegir las seis» en el portal, la página baja hasta el botón
   para continuar y lo resalta; en los tests, al marcar una respuesta, baja hasta «Siguiente» si no se ve. Respeta «reducir movimiento».
2. aurzane.com/colegios/: cada paquete (Básico, Completo, Premium) tiene su botón «Elegir»: marca el paquete en el formulario y baja
   hasta él; se quita una tarjeta repetida y el texto de la firma dice ya que firma el orientador del colegio.
3. colegios/contacto.php guarda también el paquete elegido (antes se perdía).
4. Pequeños arreglos: «evaluación(es) pendiente(s)» con su plural correcto y los títulos de los tests con «AURZANE OVP»."""
import os, re, sys, glob, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')


def guardar(web, ruta, nuevo):
    viejo = open(ruta, encoding='utf-8').read()
    if viejo == nuevo: return False
    pub = os.path.join(base, web, 'public_html')
    copia = os.path.join(base, web, 'eliminar', 'ovp-mejoras-' + hoy, os.path.relpath(ruta, pub))
    if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(ruta, copia)
    open(ruta, 'w', encoding='utf-8').write(nuevo); return True


GUIAR = r'''<!-- ovp_mejoras: guiar -->
<style>.az-pulso{animation:azPulso 1.6s ease}@keyframes azPulso{0%,100%{box-shadow:0 0 0 0 rgba(199,185,155,0)}35%{box-shadow:0 0 0 7px rgba(199,185,155,.6)}}@media (prefers-reduced-motion:reduce){.az-pulso{animation:none;outline:3px solid #C7B99B}}</style>
<script>
/* ovp_mejoras (06/12/2026): después de elegir, la pantalla baja sola hasta el botón para seguir, para que nadie se quede sin saber que hay que bajar */
(function(){
  var quieto = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  function seVe(el){ var r = el.getBoundingClientRect(); return r.top >= 70 && r.bottom <= (window.innerHeight || 800) - 16; }
  function visible(el){ return el && el.offsetParent !== null && !el.closest('[hidden]'); }
  function llevar(el){
    if(!visible(el) || seVe(el)) return;
    el.scrollIntoView({ behavior: quieto ? 'auto' : 'smooth', block: 'center' });
    el.classList.remove('az-pulso'); void el.offsetWidth; el.classList.add('az-pulso'); setTimeout(function(){ el.classList.remove('az-pulso'); }, 1700);
  }
  var SIGUE = /^(siguiente|continuar|enviar|terminar|finalizar|comenzar|guardar|ver (mi )?resultado|next|continue|submit|finish)/i;
  document.addEventListener('click', function(e){
    // portal: «Quitar o añadir evaluaciones» lleva directamente al selector, no al principio de la sección
    var ab = e.target.closest('button,a'); 
    if(ab && /quitar o a[ñn]adir|a[ñn]adir o quitar|a[ñn]adir evaluaciones/i.test(ab.textContent || '')){
      setTimeout(function(){
        var h = [].slice.call(document.querySelectorAll('h2,h3')).filter(function(x){ return visible(x) && /a[ñn]adir o quitar evaluaciones/i.test(x.textContent); })[0];
        if(h) h.scrollIntoView({ behavior: quieto ? 'auto' : 'smooth', block: 'start' });
      }, 450);
    }
    // portal: rutas («Elegir esta ruta») y atajos («Elegir las seis»)
    if(e.target.closest('[data-og],[data-atajo]')){
      setTimeout(function(){ llevar(['submitPlanBtn', 'guardarSeleccionBtn'].map(function(i){ return document.getElementById(i); }).filter(visible)[0]); }, 380);
    }
  });
  // tests: al responder, si «Siguiente» no se ve, la página baja hasta él
  document.addEventListener('change', function(e){
    var inp = e.target; if(!inp.matches || !inp.matches('input[type=radio],input[type=checkbox],select')) return;
    if(inp.closest('.sel-test,#cajaPer,#escForm,form.contacto')) return;
    setTimeout(function(){
      var b = document.getElementById('qNextBtn');
      if(!visible(b)){
        var todos = [].slice.call(document.querySelectorAll('button,a.btn')).filter(function(x){ return visible(x) && !x.disabled && SIGUE.test((x.textContent || '').trim()) && (inp.compareDocumentPosition(x) & Node.DOCUMENT_POSITION_FOLLOWING); });
        b = todos[0];
      }
      if(b && !b.disabled) llevar(b);
    }, 260);
  });
})();
</script>
<!-- /ovp_mejoras: guiar -->
'''
ovp = os.path.join(base, 'ovp.aurzane.com', 'public_html')
for h in [os.path.join(ovp, 'portal.html')] + glob.glob(os.path.join(ovp, '*-cliente.html')):
    if not os.path.exists(h): continue
    s = open(h, encoding='utf-8').read()
    t = re.sub(r'<!-- ovp_mejoras: guiar -->.*?<!-- /ovp_mejoras: guiar -->\n', '', s, flags=re.S)
    i = t.rfind('</body>'); t = t[:i] + GUIAR + t[i:]
    t = t.replace('`Te quedan ${pendientes.length} evaluación(es) pendiente(s).`',
                  '`Te ${pendientes.length === 1 ? \'queda 1 evaluación pendiente\' : \'quedan \' + pendientes.length + \' evaluaciones pendientes\'}.`')
    t = re.sub(r'<title>([^<|—]+?)\s*[|—–-]\s*AURZANE MIND</title>', r'<title>\1 · AURZANE OVP</title>', t)
    if guardar('ovp.aurzane.com', h, t): print('ovp:', os.path.basename(h), 'guiado y arreglos')

# 2. página para colegios
cp = os.path.join(base, 'aurzane.com', 'public_html', 'colegios')
f = os.path.join(cp, 'index.html')
if os.path.exists(f):
    s = open(f, encoding='utf-8').read(); t = s
    # tarjeta repetida
    tar = re.findall(r'    <div><b>Panel con datos del colegio</b>.*?</div>\n', t)
    if len(tar) > 1: t = t.replace(tar[1], '', 1)
    t = t.replace('En las tres el informe sale con el membrete del colegio y la firma del psicólogo clínico.',
                  'En las tres el informe sale con el membrete y el escudo del colegio, firmado por su orientador u orientadora (o por el psicólogo clínico de AURZANE si el colegio lo prefiere).')
    # mismos nombres que en el portal del estudiante: Básica, Estándar y Premium
    t = t.replace('<h3>Básico</h3>', '<h3>Básica</h3>').replace('<h3>Completo</h3>', '<h3>Estándar</h3>').replace('<li>Las 4 del Completo</li>', '<li>Las 4 de la Estándar</li>')
    t = t.replace('<option>Básico (3 evaluaciones)</option>', '<option>Básica (3 evaluaciones)</option>').replace('<option selected>Completo (4 evaluaciones)</option>', '<option selected>Estándar (4 evaluaciones)</option>')
    t = t.replace('data-paquete="Básico (3 evaluaciones)">Elegir Básico', 'data-paquete="Básica (3 evaluaciones)">Elegir Básica').replace('data-paquete="Completo (4 evaluaciones)">Elegir Completo', 'data-paquete="Estándar (4 evaluaciones)">Elegir Estándar')
    for nom, val in (('Básica', 'Básica (3 evaluaciones)'), ('Estándar', 'Estándar (4 evaluaciones)'), ('Premium', 'Premium (6 evaluaciones)')):
        m = re.search(r'(<div class="plan[^"]*">(?:<p class="et">[^<]*</p>)?<h3>' + nom + r'</h3>.*?)(</div>\n)', t)
        if m and 'data-paquete=' not in m.group(1):
            t = t[:m.end(1)] + '<button type="button" class="btn oro plan-elegir" data-paquete="' + val + '">Elegir ' + nom + '</button>' + t[m.end(1):]
    JS = '''<!-- ovp_mejoras: paquetes -->
<style>.plan{display:flex;flex-direction:column}.plan .plan-elegir{margin-top:auto;width:100%}.plan>p:last-of-type{margin-bottom:16px}</style>
<script>
/* ovp_mejoras (06/12/2026): «Elegir» un paquete lo marca en el formulario y baja hasta él */
document.addEventListener('click', function(e){
  var b = e.target.closest('[data-paquete]'); if(!b) return;
  var sel = document.querySelector('#formColegio select[name=paquete]'); if(sel) sel.value = b.dataset.paquete;
  document.querySelectorAll('.plan').forEach(function(p){ p.classList.toggle('reco', p.contains(b)); });
  var f = document.getElementById('contacto'); if(f) f.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' });
  setTimeout(function(){ var n = document.querySelector('#formColegio input[name=nombre]'); if(n) n.focus({ preventScroll: true }); }, 700);
});
</script>
<!-- /ovp_mejoras: paquetes -->
'''
    t = re.sub(r'<!-- ovp_mejoras: paquetes -->.*?<!-- /ovp_mejoras: paquetes -->\n', '', t, flags=re.S)
    i = t.rfind('</body>'); t = t[:i] + JS + t[i:]
    if guardar('aurzane.com', f, t): print('colegios/index.html: paquetes con «Elegir», sin tarjeta repetida')

# 3. el formulario guarda el paquete
f = os.path.join(cp, 'contacto.php')
if os.path.exists(f):
    s = open(f, encoding='utf-8').read(); t = s
    if "'paquete'" not in t:
        t = t.replace("'tipo' => $c('tipo', 20),", "'tipo' => $c('tipo', 20), 'paquete' => $c('paquete', 60),")
        t = t.replace("'Colegio militar' => 'tipo',", "'Colegio militar' => 'tipo', 'Paquete' => 'paquete',")
    if guardar('aurzane.com', f, t): print('colegios/contacto.php: guarda el paquete elegido')
