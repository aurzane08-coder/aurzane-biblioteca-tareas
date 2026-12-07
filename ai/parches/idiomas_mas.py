"""Selector de idioma (07/12/2026, petición de Adrián): más idiomas para los 186 países del catálogo.
La traducción sigue siendo automática (Google Traductor al vuelo): no se duplica ningún archivo.
Añade a aurzane-idiomas.js los idiomas de los países nuevos (sueco, turco, indonesio, vietnamita, persa, suajili...)
y cambia la versión en aurzane-paleta.js para que los navegadores carguen el archivo nuevo.
Repetible (marcador). Copia previa en aurzane.com/eliminar/idiomas-mas-FECHA/."""
import os, re, sys, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
pub = os.path.join(base, 'aurzane.com', 'public_html')
MARCA = '/*idiomas-mas*/'
MAS = [('sv', 'Svenska', '🇸🇪'), ('no', 'Norsk', '🇳🇴'), ('da', 'Dansk', '🇩🇰'), ('fi', 'Suomi', '🇫🇮'), ('cs', 'Čeština', '🇨🇿'), ('sk', 'Slovenčina', '🇸🇰'),
       ('hu', 'Magyar', '🇭🇺'), ('el', 'Ελληνικά', '🇬🇷'), ('bg', 'Български', '🇧🇬'), ('hr', 'Hrvatski', '🇭🇷'), ('sr', 'Српски', '🇷🇸'), ('sl', 'Slovenščina', '🇸🇮'),
       ('lt', 'Lietuvių', '🇱🇹'), ('lv', 'Latviešu', '🇱🇻'), ('et', 'Eesti', '🇪🇪'), ('sq', 'Shqip', '🇦🇱'), ('ka', 'ქართული', '🇬🇪'), ('hy', 'Հայերեն', '🇦🇲'),
       ('az', 'Azərbaycan', '🇦🇿'), ('kk', 'Қазақ', '🇰🇿'), ('uz', 'Oʻzbek', '🇺🇿'), ('mn', 'Монгол', '🇲🇳'), ('tr', 'Türkçe', '🇹🇷'), ('he', 'עברית', '🇮🇱'),
       ('fa', 'فارسی', '🇮🇷'), ('ur', 'اردو', '🇵🇰'), ('bn', 'বাংলা', '🇧🇩'), ('ne', 'नेपाली', '🇳🇵'), ('si', 'සිංහල', '🇱🇰'), ('ta', 'தமிழ்', '🇮🇳'),
       ('id', 'Bahasa Indonesia', '🇮🇩'), ('ms', 'Bahasa Melayu', '🇲🇾'), ('vi', 'Tiếng Việt', '🇻🇳'), ('th', 'ไทย', '🇹🇭'), ('km', 'ខ្មែរ', '🇰🇭'), ('lo', 'ລາວ', '🇱🇦'),
       ('my', 'မြန်မာ', '🇲🇲'), ('tl', 'Filipino', '🇵🇭'), ('zh-TW', '繁體中文', '🇹🇼'), ('sw', 'Kiswahili', '🇰🇪'), ('am', 'አማርኛ', '🇪🇹'), ('ha', 'Hausa', '🇳🇬'),
       ('yo', 'Yorùbá', '🇳🇬'), ('ig', 'Igbo', '🇳🇬'), ('so', 'Soomaali', '🇸🇴'), ('rw', 'Kinyarwanda', '🇷🇼'), ('mg', 'Malagasy', '🇲🇬'), ('zu', 'isiZulu', '🇿🇦'),
       ('af', 'Afrikaans', '🇿🇦'), ('ht', 'Kreyòl ayisyen', '🇭🇹'), ('qu', 'Runasimi', '🇵🇪'), ('gn', 'Avañeʼẽ', '🇵🇾'), ('mt', 'Malti', '🇲🇹')]


def guardar(ruta, nuevo):
    viejo = open(ruta, encoding='utf-8').read()
    if viejo == nuevo: return False
    copia = os.path.join(base, 'aurzane.com', 'eliminar', 'idiomas-mas-' + hoy, os.path.basename(ruta))
    if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(ruta, copia)
    open(ruta, 'w', encoding='utf-8').write(nuevo); return True


f = os.path.join(pub, 'aurzane-idiomas.js')
t = open(f, encoding='utf-8').read()
if MARCA not in t:
    i = t.index('var IDI = [')
    j = t.index('];', i)
    ya = set(re.findall(r"\['([A-Za-z-]+)'", t[i:j]))
    extra = ', '.join(f"['{c}', '{n}', '{b}']" for c, n, b in MAS if c not in ya)
    t = t[:j] + ',\n             ' + MARCA + ' ' + extra + t[j:]
    print('aurzane-idiomas.js:', guardar(f, t), len(MAS), 'idiomas más')
else:
    print('aurzane-idiomas.js: ya tenía los idiomas nuevos')

p = os.path.join(pub, 'aurzane-paleta.js')
s = open(p, encoding='utf-8').read()
s2 = re.sub(r'aurzane-idiomas\.js\?v=[A-Za-z0-9]+', 'aurzane-idiomas.js?v=i20261207', s)
print('aurzane-paleta.js versión:', guardar(p, s2))
