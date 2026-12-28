"""Rutas de 7 días de AURZANE MIND (28/12/2026, Adrian): ansiedad, sueño y estrés.
Cada día: un ejercicio guiado (con voz), una lectura de las guías del psicólogo y una acción concreta. El progreso se guarda
solo en el navegador (localStorage «az-rutas») y aparece también en Mi MIND. Crea /rutas/ y /rutas/<ruta>/ con la cabecera y el
pie de /ejercicios/. Repetible: reescribe las páginas solo si cambian. Uso: python3 - www < mind_rutas.py"""
import os, re, sys, json, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www'))
WEB = os.path.join(base, 'mind.aurzane.com', 'public_html')
hoy = datetime.datetime.now().strftime('%Y%m%d-%H%M')

EJ = {'atencion-a-la-respiracion': 'Meditación de la respiración', 'coherencia-cardiaca': 'Coherencia cardiaca', 'escaneo-corporal': 'Escaneo corporal',
      'lugar-seguro': 'Visualización del lugar seguro', 'pausa-de-autocompasion': 'Pausa de autocompasión', 'relajacion-muscular-progresiva': 'Relajación muscular progresiva',
      'respiracion-4-7-8': 'Respiración 4-7-8', 'respiracion-cuadrada': 'Respiración cuadrada', 'respiracion-diafragmatica': 'Respiración diafragmática',
      'suspiro-ciclico': 'Suspiro cíclico', 'tecnica-5-4-3-2-1': 'Técnica 5-4-3-2-1', 'tecnica-stop': 'Técnica STOP'}

# (slug, título, subtítulo, colores, foto Unsplash y autor, test final, días)
# Día: (título, ejercicio, guía, título de la guía, acción del día)
RUTAS = [
 ('ansiedad', 'Ansiedad', 'Siete días para entender tus nervios y bajarles el volumen', '#2457B0', '#A9C6F5',
  ('photo-1501597301489-8b75b675ba0a', 'Emily Campbell'), ('/test-de-ansiedad/', 'Test de ansiedad (GAD-7)'), [
  ('Entiende qué te pasa', 'respiracion-diafragmatica', 'ansiedad-leve', 'Cuando los nervios empiezan a hacer ruido',
   'Apunta tres momentos de hoy en los que notes ansiedad: qué pasaba, qué pensaste y qué sentiste en el cuerpo. Ponerle nombre ya baja su intensidad.'),
  ('Respira para frenar el cuerpo', 'suspiro-ciclico', 'ejercicios-ansiedad', 'Seis ejercicios para calmar la ansiedad',
   'Haz el ejercicio dos veces hoy, una por la mañana y otra en el momento de más tensión. Fíjate en cómo cambia el cuerpo después.'),
  ('Vuelve al presente', 'tecnica-5-4-3-2-1', 'ansiedad-moderada', 'Recupera el control de tu mente acelerada',
   'Cuando la mente se vaya al «y si…», usa el 5-4-3-2-1: cinco cosas que ves, cuatro que oyes, tres que tocas, dos que hueles, una que saboreas.'),
  ('Pon horario a la preocupación', 'atencion-a-la-respiracion', 'calma-la-ansiedad-en-4-semanas', 'Calma la ansiedad en 4 semanas',
   'Reserva 15 minutos a la misma hora para pensar en lo que te preocupa y escríbelo. Si aparece fuera de ese rato, recuérdate que ya tiene su momento.'),
  ('Suelta la tensión del cuerpo', 'relajacion-muscular-progresiva', 'ansiedad-minima', 'Tu calma también se entrena',
   'Camina rápido o haz ejercicio 20 a 30 minutos. El movimiento regular es de lo que más reduce la ansiedad leve.'),
  ('Da un paso pequeño', 'tecnica-stop', 'ataques-de-panico-entiende-y-frena-el-miedo', 'Ataques de pánico: entiende y frena el miedo',
   'Elige algo que evitas por los nervios y haz una versión pequeña de ello. Evitar alivia hoy pero hace crecer el miedo; acercarse poco a poco lo encoge.'),
  ('Repasa lo que te funciona', 'lugar-seguro', 'ansiedad-grave', 'Cuando la ansiedad lo ocupa todo',
   'Relee tus notas: qué ejercicio te sirvió más y cuándo. Guárdalo como tu plan para los días difíciles. Si la ansiedad te limita, pide ayuda profesional.')]),
 ('sueno', 'Sueño', 'Siete días para volver a dormir mejor, con lo que dice la evidencia', '#6A41C4', '#C9B2F7',
  ('photo-1552858725-2758b5fb1286', 'Jp Valery'), ('https://live.aurzane.com/test-de-sueno/', 'Test de sueño'), [
  ('Un horario fijo para levantarte', 'respiracion-4-7-8', 'sueno-mejorable', 'Noches mejores empiezan de día',
   'Elige una hora de levantarte y respétala los siete días, también el fin de semana. Es lo que más ordena el reloj interno.'),
  ('Luz por la mañana, café hasta mediodía', 'respiracion-diafragmatica', 'ejercicios-sueno', 'Cinco claves para dormir mejor esta noche',
   'Sal a la luz del día en la primera hora después de levantarte y no tomes café ni bebidas con cafeína después de las 14:00.'),
  ('La cama, solo para dormir', 'escaneo-corporal', 'sueno-necesita-atencion', 'Cuando dormir se vuelve una lucha',
   'Si a los 20 minutos no te duermes, levántate y haz algo tranquilo con poca luz hasta tener sueño. Así la cama vuelve a asociarse con dormir.'),
  ('Una hora sin pantallas', 'relajacion-muscular-progresiva', 'duerme-mejor-en-4-semanas', 'Duerme mejor en 4 semanas',
   'Apaga pantallas una hora antes de acostarte y crea una rutina corta y siempre igual: ducha, luz baja, lectura o el ejercicio de hoy.'),
  ('Saca las preocupaciones de la cama', 'atencion-a-la-respiracion', 'sueno-mejorable', 'Noches mejores empiezan de día',
   'Antes de cenar, escribe lo que te preocupa y el siguiente paso de cada cosa. Si en la cama vuelve, recuerda que ya está apuntado.'),
  ('Siestas cortas y algo de movimiento', 'lugar-seguro', 'ejercicios-sueno', 'Cinco claves para dormir mejor esta noche',
   'Si duermes siesta, que sea de menos de 30 minutos y antes de las 16:00. Muévete al menos 30 minutos, mejor no justo antes de dormir.'),
  ('Repasa tu semana de sueño', 'coherencia-cardiaca', 'sueno-bien', 'Sigue durmiendo así de bien',
   'Mira qué cambios te ayudaron más y quédate con ellos. Si llevas meses durmiendo mal tres o más noches por semana, consulta: el insomnio tiene tratamiento.')]),
 ('estres', 'Estrés', 'Siete días para bajar la presión antes de que te agote', '#A84B0C', '#F5A05A',
  ('photo-1582222228565-ecaea7d1fa63', 'James Gibson'), ('/test-de-estres/', 'Test de estrés (DASS-21)'), [
  ('Mira de dónde viene', 'respiracion-cuadrada', 'estres-leve', 'Antes de que la presión se acumule',
   'Haz una lista de lo que te estresa ahora y marca qué depende de ti y qué no. Es el primer paso para decidir dónde poner tu energía.'),
  ('Pausas de un minuto', 'tecnica-stop', 'ejercicios-estres', 'Cinco ejercicios para soltar el estrés',
   'Pon tres alarmas hoy y, cuando suenen, haz la técnica STOP: para, respira, observa y sigue. Un minuto basta.'),
  ('Ritmo lento para el corazón', 'coherencia-cardiaca', 'estres-moderado', 'Cuando el día a día te pasa factura',
   'Haz la coherencia cardiaca por la mañana, a mediodía y antes de dormir. Respirar seis veces por minuto calma el sistema nervioso.'),
  ('Elige lo importante', 'atencion-a-la-respiracion', 'estres-alto', 'Baja el volumen antes de agotarte',
   'Escribe las tres tareas que de verdad importan hoy y empieza por una. Busca una cosa que puedas aplazar, delegar o a la que decir que no.'),
  ('Mueve el cuerpo', 'relajacion-muscular-progresiva', 'estres-normal', 'Tu estrés está bajo control',
   'Camina 30 minutos, mejor al aire libre o cerca de árboles. El movimiento quema la tensión que el estrés deja en el cuerpo.'),
  ('Habla con alguien', 'pausa-de-autocompasion', 'estres-moderado', 'Cuando el día a día te pasa factura',
   'Llama o queda con una persona de confianza y cuéntale cómo estás. El apoyo de otros es de lo que más protege frente al estrés.'),
  ('Tu plan para los días duros', 'escaneo-corporal', 'estres-muy-alto', 'Al límite, y con salida',
   'Anota qué te funcionó esta semana y cuándo usarlo. Si el estrés no baja, te afecta al sueño o a la salud, habla con tu médico o un psicólogo.')]),
]


def guardar(ruta, nuevo):
    viejo = open(ruta, encoding='utf-8').read() if os.path.exists(ruta) else None
    if viejo == nuevo: return 0
    if viejo is not None:
        c = os.path.join(base, 'mind.aurzane.com', 'eliminar', 'rutas-' + hoy, os.path.dirname(os.path.relpath(ruta, WEB))); os.makedirs(c, exist_ok=True)
        shutil.copy2(ruta, c)
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    open(ruta, 'w', encoding='utf-8').write(nuevo); return 1


CSS = """
.rt-hero{position:relative;overflow:hidden;margin:24px 0 20px;padding:56px 34px 46px;border-radius:26px;color:#F2F5F3;background:#0E1F1A center/cover;box-shadow:0 30px 60px -36px rgba(8,20,16,.8)}
.rt-hero::before{content:"";position:absolute;inset:0;background:radial-gradient(60% 80% at 85% 10%,color-mix(in srgb,var(--cs) 45%,transparent),transparent 60%),linear-gradient(90deg,rgba(14,31,26,.95),rgba(14,31,26,.45))}
.rt-hero>*{position:relative}
.rt-hero .migas,.rt-hero .migas a{color:#DDE7E2;text-decoration:none;font-size:.85rem;opacity:.85}
.rt-hero h1{font-family:'Bodoni Moda',Georgia,serif;font-weight:400;font-size:clamp(2.2rem,5vw,3.6rem);margin:6px 0 10px;color:#F7F4EC}
.rt-hero p{max-width:60ch;margin:0;font-size:1.02rem;opacity:.92}
.rt-hero small{position:absolute;right:16px;bottom:12px;font-size:.68rem;opacity:.65}
.rt-prog{display:flex;align-items:center;gap:16px;margin:0 0 22px;padding:16px 20px;border-radius:18px;background:linear-gradient(150deg,rgba(255,255,255,.92),color-mix(in srgb,var(--cs) 18%,#fff));border:1px solid color-mix(in srgb,var(--c) 18%,transparent)}
.rt-prog b{font-family:'Bodoni Moda',serif;font-weight:400;font-size:1.8rem;color:var(--c);min-width:70px}
.rt-barra{flex:1;height:10px;border-radius:99px;background:rgba(127,127,127,.15);overflow:hidden}
.rt-barra i{display:block;height:100%;width:0;border-radius:99px;background:linear-gradient(90deg,var(--c),color-mix(in srgb,var(--c) 55%,#6A41C4));transition:width .4s ease}
.rt-dias{display:grid;gap:14px}
.rt-dia{position:relative;display:grid;grid-template-columns:70px 1fr;gap:18px;padding:22px;border-radius:22px;background:linear-gradient(160deg,rgba(255,255,255,.96) 30%,color-mix(in srgb,var(--cs) 30%,#fff));border:1px solid color-mix(in srgb,var(--c) 18%,transparent);border-left:5px solid var(--c);box-shadow:0 20px 44px -36px color-mix(in srgb,var(--c) 70%,#000)}
.rt-num{width:60px;height:60px;border-radius:50%;display:grid;place-items:center;font:400 1.5rem 'Bodoni Moda',serif;color:#fff;background:linear-gradient(135deg,var(--c),color-mix(in srgb,var(--c) 55%,#6A41C4));box-shadow:0 10px 22px -12px var(--c)}
.rt-dia h2{margin:4px 0 12px;font-family:'Bodoni Moda',serif;font-weight:400;font-size:1.45rem}
.rt-tres{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.rt-tres>*{display:flex;flex-direction:column;gap:4px;padding:14px 16px;border-radius:14px;background:rgba(255,255,255,.75);border:1px solid rgba(0,0,0,.06);text-decoration:none;color:inherit}
.rt-tres small{font-size:.72rem;font-weight:700;color:var(--c)}
.rt-tres b{font-size:.98rem}
.rt-tres span{font-size:.88rem;line-height:1.5;opacity:.85}
.rt-tres a:hover{border-color:color-mix(in srgb,var(--c) 40%,transparent)}
.rt-hecho{margin-top:14px;min-height:42px;padding:9px 20px;border-radius:999px;border:1px solid var(--c);background:transparent;color:var(--c);font-weight:700;cursor:pointer}
.rt-hecho[aria-pressed="true"]{background:linear-gradient(120deg,var(--c),color-mix(in srgb,var(--c) 60%,#6A41C4));color:#fff}
.rt-dia.ok .rt-num::after{content:"";position:absolute;width:12px;height:7px;border-left:3px solid #fff;border-bottom:3px solid #fff;transform:rotate(-45deg);margin-top:-2px}
.rt-dia.ok .rt-num{font-size:0}
.rt-fin{margin:24px 0 10px;padding:24px;border-radius:22px;color:#F2F5F3;background:radial-gradient(70% 120% at 100% 0%,rgba(169,198,245,.28),transparent 60%),linear-gradient(135deg,#12251F,#1b2f4a)}
.rt-fin h2{margin:0 0 6px;font-family:'Bodoni Moda',serif;font-weight:400;color:#F7F4EC}
.rt-fin a{display:inline-flex;align-items:center;min-height:42px;margin-top:10px;padding:9px 20px;border-radius:999px;background:#F7F4EC;color:#0E1513!important;font-weight:700;text-decoration:none}
.rt-lista{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px}
.rt-lista a{position:relative;display:flex;flex-direction:column;justify-content:flex-end;gap:6px;min-height:280px;padding:22px;border-radius:24px;color:#F7F4EC!important;text-decoration:none;background:#183D32 center/cover;box-shadow:0 26px 50px -34px rgba(8,20,16,.9);transition:transform .25s ease}
.rt-lista a:hover{transform:translateY(-4px)}
.rt-lista small{font-size:.75rem;font-weight:700;opacity:.9}
.rt-lista b{font-family:'Bodoni Moda',serif;font-weight:400;font-size:1.8rem}
.rt-lista span{font-size:.92rem;opacity:.9}
.rt-lista i{font-style:normal;margin-top:8px;font-size:.8rem;font-weight:700}
@media(max-width:820px){.rt-tres{grid-template-columns:1fr}.rt-dia{grid-template-columns:1fr}.rt-hero{padding:38px 22px 34px}}
@media(prefers-reduced-motion:reduce){.rt-lista a,.rt-barra i{transition:none}}
[data-tema="oscuro"] .rt-dia,[data-tema="oscuro"] .rt-prog{background:linear-gradient(160deg,rgba(28,40,37,.95),color-mix(in srgb,var(--cs) 8%,#131c19));border-color:rgba(255,255,255,.08)}
[data-tema="oscuro"] .rt-tres>*{background:rgba(255,255,255,.04);border-color:rgba(255,255,255,.08)}
[data-tema="oscuro"] .rt-tres small,[data-tema="oscuro"] .rt-prog b{color:var(--cs)}
"""

JS = """<script>(function(){var R=document.body.getAttribute('data-ruta');if(!R)return;var K='az-rutas';
function cargar(){try{return JSON.parse(localStorage.getItem(K)||'{}')||{};}catch(e){return {};}}
function guardar(h){try{localStorage.setItem(K,JSON.stringify(h));}catch(e){}}
function pintar(){var h=cargar(),r=h[R]||{},n=0;[].forEach.call(document.querySelectorAll('.rt-dia'),function(d){var k=d.getAttribute('data-dia'),ok=!!r[k];if(ok)n++;d.classList.toggle('ok',ok);var b=d.querySelector('.rt-hecho');b.setAttribute('aria-pressed',ok);b.textContent=ok?'Hecho':'Marcar como hecho';});
var p=document.getElementById('rtN');if(p)p.textContent=n+' de 7';var i=document.getElementById('rtBarra');if(i)i.style.width=(n/7*100)+'%';}
document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('.rt-hecho');if(!b)return;var d=b.closest('.rt-dia'),k=d.getAttribute('data-dia'),h=cargar();h[R]=h[R]||{};if(h[R][k])delete h[R][k];else h[R][k]=new Date().toISOString();h[R].t=document.title.split(':')[0];guardar(h);pintar();});
pintar();})();</script>"""


def plantilla():
    t = open(os.path.join(WEB, 'ejercicios', 'index.html'), encoding='utf-8').read()
    t = re.sub(r'<section data-az="rutas-banda".*?</section>\n?', '', t, flags=re.S)
    t = re.sub(r'<style data-az="rutas">.*?</style>\n?', '', t, flags=re.S)
    a, b = t.find('<section class="hero"'), t.find('<footer')
    if a < 0 or b < 0: return None, None
    cab, fin = t[:a], t[b:]
    fin = re.sub(r'<script>(?:(?!</script>).)*?getElementById\(\'(?:filtro|lista)\'\).*?</script>\s*', '', fin, flags=re.S)
    cab = re.sub(r'<script type="application/ld\+json".*?</script>\s*', '', cab, flags=re.S)
    cab = re.sub(r'<link rel="alternate" hreflang[^>]*>\s*', '', cab)
    return cab, fin


def cabecera(cab, tit, des, url, color=('#2457B0', '#A9C6F5')):
    c = re.sub(r'<title>.*?</title>', f'<title>{tit}</title>', cab, count=1, flags=re.S)
    c = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{des}">', c, count=1)
    c = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">', c, count=1)
    c = re.sub(r'<meta property="og:(title|description|url)" content="[^"]*">', '', c)
    c = c.replace('</head>', f'<meta property="og:title" content="{tit}"><meta property="og:description" content="{des}"><meta property="og:url" content="{url}">'
                  f'<style data-az="rutas">{CSS}</style>\n</head>', 1)
    return c


def main():
    cab, fin = plantilla()
    if not cab: print('rutas: sin plantilla'); return
    n = 0
    tarjetas = ''
    for slug, nom, sub, c, cs, (foto, autor), (turl, tnom), dias in RUTAS:
        url = f'https://mind.aurzane.com/rutas/{slug}/'
        fu = f'https://images.unsplash.com/{foto}?auto=format&fit=crop&w=1600&q=70'
        tit = f'Ruta de 7 días para {nom.lower()}: ejercicios y lecturas | AURZANE MIND'
        des = f'{sub}. Cada día, un ejercicio guiado con voz, una lectura corta del psicólogo y una acción concreta. Gratis.'
        ld = {'@context': 'https://schema.org', '@type': 'Course', 'name': f'Ruta de 7 días: {nom}', 'description': des, 'url': url, 'inLanguage': 'es',
              'provider': {'@type': 'Organization', 'name': 'AURZANE', 'url': 'https://aurzane.com/'}, 'isAccessibleForFree': True,
              'hasCourseInstance': {'@type': 'CourseInstance', 'courseMode': 'online', 'courseWorkload': 'P7D'}}
        h = cabecera(cab, tit, des, url).replace('</head>', f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n</head>', 1)
        h = h.replace('<body>', f'<body data-ruta="{slug}">', 1) if '<body>' in h else h
        cuerpo = (f'<main id="az-contenido" style="--c:{c};--cs:{cs}"><div class="wrap"><section class="rt-hero" style="--cs:{cs};background-image:url(\'{fu}\')">'
                  f'<p class="migas"><a href="https://mind.aurzane.com/">MIND</a> / <a href="/rutas/">Rutas de 7 días</a> / {nom}</p><h1>{nom}: ruta de 7 días</h1><p>{sub}. '
                  'Cada día, un ejercicio guiado, una lectura corta y una acción. Unos 15 minutos al día. Marca cada día al terminarlo: se guarda solo en este dispositivo.</p>'
                  f'<small>Foto: {autor} / Unsplash</small></section>'
                  '<div class="rt-prog"><b id="rtN">0 de 7</b><div class="rt-barra"><i id="rtBarra"></i></div><a class="az-mi-mas" href="/mi-mind/">Mi MIND</a></div><div class="rt-dias">')
        for k, (dt, ej, gs, gt, acc) in enumerate(dias, 1):
            cuerpo += (f'<article class="rt-dia" data-dia="d{k}"><span class="rt-num">{k}</span><div><h2>{dt}</h2><div class="rt-tres">'
                       f'<a href="/ejercicios/{ej}/"><small>Ejercicio guiado</small><b>{EJ.get(ej, ej)}</b><span>Con voz y temporizador</span></a>'
                       f'<a href="/guias/{gs}/"><small>Lectura</small><b>{gt}</b><span>Guía del psicólogo</span></a>'
                       f'<div><small>Acción de hoy</small><span>{acc}</span></div></div><button type="button" class="rt-hecho" aria-pressed="false">Marcar como hecho</button></div></article>')
        cuerpo += (f'</div><section class="rt-fin"><h2>Al terminar la semana</h2><p>Repite el test para ver cómo has cambiado. Si tus síntomas te limitan en el día a día, '
                   'habla con tu médico o con un psicólogo: estas rutas ayudan, pero no sustituyen un tratamiento.</p>'
                   f'<a href="{turl}">Hacer el {tnom[0].lower() + tnom[1:]}</a></section></div></main>\n')
        n += guardar(os.path.join(WEB, 'rutas', slug, 'index.html'), h + cuerpo + fin.replace('</body>', JS + '\n</body>', 1))
        tarjetas += (f'<a href="/rutas/{slug}/" style="background-image:linear-gradient(180deg,rgba(14,31,26,.1) 20%,rgba(14,31,26,.93)),url(\'{fu.replace("w=1600", "w=900")}\')">'
                     f'<small>7 días · unos 15 minutos al día</small><b>{nom}</b><span>{sub}.</span><i>Empezar la ruta</i></a>')
    url = 'https://mind.aurzane.com/rutas/'
    tit = 'Rutas de 7 días: ansiedad, sueño y estrés | AURZANE MIND'
    des = 'Programas gratuitos de 7 días con ejercicios guiados, lecturas del psicólogo y una acción diaria. Para ansiedad, sueño y estrés.'
    h = cabecera(cab, tit, des, url)
    cuerpo = ('<main id="az-contenido"><div class="wrap"><section class="rt-hero" style="--cs:#A9C6F5;background-image:url(\'https://images.unsplash.com/photo-1672573411211-a6a1248c7b07?auto=format&fit=crop&w=1600&q=70\')">'
              '<p class="migas"><a href="https://mind.aurzane.com/">MIND</a> / Rutas de 7 días</p><h1>Rutas de 7 días</h1>'
              '<p>Un pequeño programa para cada tema: cada día, un ejercicio guiado con voz, una lectura corta escrita por el psicólogo y una acción concreta. '
              'Unos 15 minutos al día, gratis y sin registro.</p><small>Foto: d kah / Unsplash</small></section>'
              f'<div class="rt-lista">{tarjetas}</div></div></main>\n')
    n += guardar(os.path.join(WEB, 'rutas', 'index.html'), h + cuerpo + fin)
    # enlaces: banda en /ejercicios/ (antes del pie) y en la portada (tras los ejercicios de inicio)
    banda = ('<section data-az="rutas-banda" class="wrap" style="margin:10px auto 60px"><div class="rt-lista">' + tarjetas + '</div></section>')
    cab_b = (f'<style data-az="rutas">{CSS}</style>')
    for rel, ancla in (('ejercicios/index.html', '<footer'), ('index.html', None)):
        f = os.path.join(WEB, rel)
        if not os.path.exists(f): continue
        s = open(f, encoding='utf-8').read(); o = s
        s = re.sub(r'<section data-az="rutas-banda".*?</section>\n?', '', s, flags=re.S)
        estilo_ok = s.count(cab_b) == 1
        if not estilo_ok: s = re.sub(r'<style data-az="rutas">.*?</style>\n?', '', s, flags=re.S)
        tit = ('<div style="margin:0 0 18px"><h2 style="font-family:\'Bodoni Moda\',serif;font-weight:400;font-size:clamp(1.8rem,3.4vw,2.4rem);margin:0 0 6px">Rutas de 7 días</h2>'
               '<p style="margin:0;opacity:.8">Un ejercicio, una lectura y una acción al día, para ansiedad, sueño o estrés.</p></div>')
        b = banda.replace('<div class="rt-lista">', tit + '<div class="rt-lista">', 1)
        if ancla:
            i = s.find(ancla)
        else:
            i = s.find('<section id="featuredSection"')
            b = b.replace('class="wrap" style="margin:10px auto 60px"', 'style="margin:0 0 60px"')
        if i < 0: continue
        s = s[:i] + b + '\n' + s[i:]
        if not estilo_ok: s = s.replace('</head>', cab_b + '\n</head>', 1)
        if s != o: n += guardar(f, s)
    print('rutas: páginas cambiadas', n)


main()
