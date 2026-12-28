"""Test de personalidad (ES y EN): las ilustraciones de los 11 perfiles pasan a fotos reales (28/12/2026, Adrian dio el sí).
Las fotos están en test-de-personalidad/img/<clave>.jpg (las sube perfiles-fotos.yml, de mind/perfiles). Las .svg antiguas se quedan
en el servidor sin uso, no se borran. Cambia la ruta de la imagen en test.js e index.html, recorta la foto en círculo en la imagen
para compartir, da a las fotos forma redonda y añade el crédito de los autores. Repetible. Uso: python3 - www < mind_perfiles.py
(lee fotos.json por la entrada estándar del segundo argumento: python3 - www creditos.json)"""
import os, re, sys, json, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www'))
WEB = os.path.join(base, 'mind.aurzane.com', 'public_html')
IMGD = os.path.join(WEB, 'test-de-personalidad', 'img')
hoy = datetime.datetime.now().strftime('%Y%m%d-%H%M')
cred = {}
if len(sys.argv) > 2 and os.path.exists(sys.argv[2]): cred = json.load(open(sys.argv[2], encoding='utf-8'))
elif os.path.exists(os.path.join(IMGD, 'fotos.json')): cred = json.load(open(os.path.join(IMGD, 'fotos.json'), encoding='utf-8'))
FOTO = {k.lower(): v['src'] for k, v in cred.items() if v.get('src')}
con_foto = set(FOTO)
V = '3'

CSS = ('<style data-az="perfiles-fotos">'
       '.pf .pfi{width:96px!important;height:96px!important;border-radius:50%;object-fit:cover;border:3px solid rgba(255,255,255,.85);filter:none!important;box-shadow:0 10px 22px -10px rgba(0,0,0,.55)}'
       '.avatar-perfil{object-fit:cover;border:5px solid rgba(255,255,255,.9);box-shadow:0 24px 50px -20px rgba(0,0,0,.6);filter:none!important}'
       '.badge-f{border-radius:50%;object-fit:cover;border:3px solid rgba(255,255,255,.9);filter:none!important;box-shadow:0 12px 24px -10px rgba(0,0,0,.55)}'
       '.az-pf-cred{margin:14px 0 0;font-size:.78rem;opacity:.7;line-height:1.5}'
       '</style>')


def guardar(ruta, viejo, nuevo):
    if viejo == nuevo: return 0
    c = os.path.join(base, 'mind.aurzane.com', 'eliminar', 'perfiles-' + hoy, os.path.relpath(os.path.dirname(ruta), WEB)); os.makedirs(c, exist_ok=True)
    shutil.copy2(ruta, c); open(ruta, 'w', encoding='utf-8').write(nuevo); return 1


def js(s):
    # la ruta de la imagen: .svg -> .jpg (solo si están las 11 fotos, para no dejar ningún perfil sin imagen)
    mapa = 'var AZ_PF = ' + json.dumps(FOTO, separators=(',', ':')) + ';'
    s = re.sub(r"var AZ_PF = \{.*?\};\n?", '', s)
    s = re.sub(r"(  function imgPerfil\(k\) \{)", lambda m: mapa + '\n' + m.group(1), s, count=1)
    s = re.sub(r"function imgPerfil\(k\) \{ return (?:AZ_PF\[k\.toLowerCase\(\)\] \|\| )?", "function imgPerfil(k) { return AZ_PF[k.toLowerCase()] || ", s, count=1)
    s = s.replace("var im = new Image(); im.onload", "var im = new Image(); im.crossOrigin = 'anonymous'; im.onload")
    viejo = "x.drawImage(im, W / 2 - 190, 60, 380, 380); x.restore();"
    nuevo = ("x.beginPath(); x.arc(W / 2, 250, 190, 0, Math.PI * 2); x.fillStyle = 'rgba(0,0,0,.2)'; x.fill(); x.restore(); x.save(); x.beginPath(); x.arc(W / 2, 250, 190, 0, Math.PI * 2); x.clip(); "
             "x.drawImage(im, W / 2 - 190, 60, 380, 380); x.restore(); x.beginPath(); x.arc(W / 2, 250, 190, 0, Math.PI * 2); x.lineWidth = 8; x.strokeStyle = 'rgba(255,255,255,.88)'; x.stroke();")
    if viejo in s and 'x.clip(); x.drawImage(im' not in s: s = s.replace(viejo, nuevo)
    s = s.replace("'Ilustración del perfil ' + P.nombre", "'Foto del perfil ' + P.nombre")
    return s


def html(s, en):
    s = re.sub(r'src="[^"]*?/test-de-personalidad/img/([a-z]+)\.svg"', lambda m: f'src="{FOTO[m.group(1)]}" data-pf="{m.group(1)}"' if m.group(1) in FOTO else m.group(0), s)
    s = re.sub(r'src="[^"]*" data-pf="([a-z]+)"', lambda m: f'src="{FOTO.get(m.group(1), "")}" data-pf="{m.group(1)}"' if m.group(1) in FOTO else m.group(0), s)
    # las fotos de los perfiles salen dos veces a propósito (arriba y en la lista): que aurzane-ds.js no las cambie por otras
    s = s.replace('<div class="perfiles-grid" id="perfilesGrid">', '<div class="perfiles-grid" id="perfilesGrid" data-foto-fija>')
    s = s.replace('<div class="radar-hero" aria-hidden="true">', '<div class="radar-hero" aria-hidden="true" data-foto-fija>')
    s = s.replace('<img class="avatar-perfil" id="resImg"', '<img class="avatar-perfil" data-foto-fija id="resImg"')
    s = re.sub(r'(test-de-personalidad/test\.js\?v=)[^"\']*', lambda m: m.group(1) + 'pf' + V, s)
    s = re.sub(r'<style data-az="perfiles-fotos">.*?</style>\n?', '', s, flags=re.S)
    s = s.replace('</head>', CSS + '\n</head>', 1)
    s = re.sub(r'\s*<p class="az-pf-cred">.*?</p>', '', s, flags=re.S)
    autores = ', '.join(f'{v["autor"]} ({v["perfil"]})' for v in cred.values() if v.get('autor'))
    if autores:
        fu = ' y '.join(sorted({v.get('fuente', 'Unsplash') for v in cred.values()}))
        t = ('Profile photos: ' if en else 'Fotos de los perfiles: ') + autores + ' / ' + fu + '.'
        s = s.replace('<div class="perfiles-grid" id="perfilesGrid"></div>', '<div class="perfiles-grid" id="perfilesGrid"></div>\n      <p class="az-pf-cred">' + t + '</p>', 1)
    return s


n = 0
if len(con_foto) < 11:  # todas o ninguna, para que ningún perfil quede sin imagen
    print('perfiles: faltan fotos (' + str(len(con_foto)) + ' de 11), no se cambia nada')
else:
    for carpeta, en in (('test-de-personalidad', False), (os.path.join('en', 'personality-test-big-five'), True)):
        d = os.path.join(WEB, carpeta)
        for nom, f in (('test.js', js), ('index.html', lambda s, en=en: html(s, en))):
            r = os.path.join(d, nom)
            if not os.path.exists(r): continue
            v = open(r, encoding='utf-8').read()
            n += guardar(r, v, f(v))
    print('perfiles: archivos cambiados', n)
