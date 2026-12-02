# -*- coding: utf-8 -*-
"""Textos legales de las apps de AURZANE (Google Play) en aurzane.com/legal/apps/<pagina>/.
Fuente: legal/apps/*.md (copia de aurzane-apps/docs/legal). Usa la misma plantilla que legal/gen.py.
Uso: python3 legal/apps.py  (escribe en publicar/aurzane.com/legal/apps/, que desplegar.yml sube solo)."""
import os, re, subprocess

D = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(D, 'gen.py'), encoding='utf-8').read()
ns = {'__file__': os.path.join(D, 'gen.py')}
exec(src[:src.index('\nfrom textos import')], ns)  # solo la plantilla, sin regenerar las páginas de gen.py
pagina, OUT = ns['pagina'], ns['OUT']

PAGINAS = [  # (archivo, título, descripción, subtítulo)
    ('privacidad', 'Política de privacidad de las apps · AURZANE', 'Qué datos tratan las apps de AURZANE, para qué, con qué base legal, cuánto tiempo y cómo ejercer tus derechos.', 'Qué datos tratamos en las apps y cómo los protegemos.'),
    ('terminos', 'Términos de uso de las apps · AURZANE', 'Reglas de uso de las apps de AURZANE: cuenta AURZANE ID, tests orientativos, contenidos y responsabilidad.', 'Las reglas para usar las apps de AURZANE.'),
    ('plus', 'Condiciones de la suscripción Plus · AURZANE', 'Precio, renovación, prueba, cancelación y reembolsos de las suscripciones Plus de las apps de AURZANE.', 'Cómo funciona la suscripción y cómo cancelarla.'),
    ('borrar-cuenta', 'Borrar tu cuenta y tus datos · AURZANE', 'Cómo borrar tu cuenta AURZANE ID y tus datos de las apps sin reinstalar: desde la app, la web o por correo.', 'Sin reinstalar la app y en un máximo de 30 días.'),
    ('mis-datos', 'Descargar una copia de tus datos · AURZANE', 'Cómo pedir una copia de tus datos de las apps de AURZANE.', 'Tu derecho a llevarte tus datos.'),
    ('ia', 'Uso de inteligencia artificial en las apps · AURZANE', 'Qué hace el asistente de IA de las apps de AURZANE, con qué servicio y cuáles son sus límites.', 'Qué hace la IA y qué no.'),
    ('aviso-legal', 'Aviso legal de las apps · AURZANE', 'Titular, contacto y responsable de los contenidos de las apps de AURZANE.', 'Quién está detrás de las apps y de sus contenidos.'),
]


def html(md):
    cuerpo = subprocess.run(['pandoc', '-f', 'gfm', '-t', 'html5'], input=md, capture_output=True, text=True, check=True).stdout
    h1 = re.search(r'<h1[^>]*>(.*?)</h1>', cuerpo, re.S)
    return re.sub(r'<h1[^>]*>.*?</h1>\s*', '', cuerpo, count=1, flags=re.S), (re.sub('<[^>]+>', '', h1.group(1)) if h1 else '')


CSS_TABLA = '<style>table{border-collapse:collapse;width:100%;font-size:.92rem;margin:14px 0}th,td{border:1px solid rgba(95,80,68,.2);padding:8px 10px;text-align:left;vertical-align:top;min-width:140px}th{background:rgba(15,21,48,.05)}.tabla{overflow-x:auto}</style>'
indice = []
for nombre, titulo, desc, sub in PAGINAS:
    cuerpo, h1 = html(open(os.path.join(D, 'apps', nombre + '.md'), encoding='utf-8').read())
    cuerpo = cuerpo.replace('<table>', '<div class="tabla"><table>').replace('</table>', '</table></div>')
    slug = f'legal/apps/{nombre}/'
    os.makedirs(os.path.join(OUT, slug), exist_ok=True)
    open(os.path.join(OUT, slug, 'index.html'), 'w', encoding='utf-8').write(pagina(slug, titulo, desc, h1 or titulo, sub, cuerpo, CSS_TABLA))
    indice.append(f'<li><a href="/{slug}">{h1 or titulo}</a>: {desc}</li>')

os.makedirs(os.path.join(OUT, 'legal/apps'), exist_ok=True)
open(os.path.join(OUT, 'legal/apps/index.html'), 'w', encoding='utf-8').write(pagina(
    'legal/apps/', 'Legal y privacidad de las apps · AURZANE', 'Textos legales de las apps de AURZANE: privacidad, términos, suscripción Plus, borrar la cuenta, tus datos e inteligencia artificial.',
    'Legal y privacidad de las apps', 'AURZANE Universidades y el resto de apps de AURZANE.', '<ul>' + '\n'.join(indice) + '</ul>'))
print(len(indice) + 1, 'páginas')
