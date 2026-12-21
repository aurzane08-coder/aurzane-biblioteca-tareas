"""Qué buscan desde Estados Unidos (21/12/2026): consultas y páginas de los últimos 90 días con el país «usa», separadas en inglés y español,
para decidir qué traducir primero. Escribe seo/eeuu.json. Mismo acceso a Search Console que seo/seo.py (por SSH)."""
import os, sys, json, re, datetime, urllib.parse, subprocess, urllib.request
SSH = os.environ['SSH']; DEST = os.environ['SG_DEST']
def remoto(o): return subprocess.run(SSH.split() + [DEST, o], capture_output=True, text=True, timeout=120).stdout
def pedir(url, datos=None, cab=None):
    cab = dict(cab or {}); body = None
    if datos is not None:
        if 'oauth2' in url: body = urllib.parse.urlencode(datos).encode()
        else: body = json.dumps(datos).encode(); cab['Content-Type'] = 'application/json'
    return json.load(urllib.request.urlopen(urllib.request.Request(url, body, cab), timeout=60))
app = json.loads(remoto('cat www/aurzane.com/privado-youtube/app.json') or '{}'); rt = remoto('cat www/aurzane.com/privado-youtube/refresh_gsc').strip()
tk = pedir('https://oauth2.googleapis.com/token', {'client_id': app['client_id'], 'client_secret': app['client_secret'], 'refresh_token': rt, 'grant_type': 'refresh_token'})['access_token']
AUT = {'Authorization': 'Bearer ' + tk}
sitios = [s['siteUrl'] for s in pedir('https://www.googleapis.com/webmasters/v3/sites', cab=AUT).get('siteEntry', []) if 'aurzane' in s['siteUrl'] and s.get('permissionLevel') != 'siteUnverifiedUser']
if any(s.startswith('sc-domain:') for s in sitios): sitios = [s for s in sitios if s.startswith('sc-domain:')]
hoy = datetime.date.today(); ini, fin = (hoy - datetime.timedelta(days=93)).isoformat(), (hoy - datetime.timedelta(days=3)).isoformat()
filas = []
for s in sitios:
    r = pedir('https://www.googleapis.com/webmasters/v3/sites/' + urllib.parse.quote(s, safe='') + '/searchAnalytics/query',
              {'startDate': ini, 'endDate': fin, 'dimensions': ['query', 'page'], 'rowLimit': 25000,
               'dimensionFilterGroups': [{'filters': [{'dimension': 'country', 'operator': 'equals', 'expression': 'usa'}]}]}, AUT)
    filas += [{'q': x['keys'][0], 'p': x['keys'][1], 'c': x['clicks'], 'i': x['impressions'], 'pos': round(x['position'], 1)} for x in r.get('rows', [])]
ES = re.compile(r'[áéíóúñ¿¡]|\b(de|la|el|los|las|para|que|en|del|como|qué|universidad|carrera|carreras|test|cuánto|dónde|mejor)\b', re.I)
def idioma(q): return 'es' if ES.search(q) else 'en'
tot = {'es': [0, 0], 'en': [0, 0]}; por_q = {}; por_p = {}; por_tipo = {}
for f in filas:
    l = idioma(f['q']); tot[l][0] += f['c']; tot[l][1] += f['i']
    a = por_q.setdefault(f['q'], [0, 0, l]); a[0] += f['c']; a[1] += f['i']
    b = por_p.setdefault(f['p'], [0, 0]); b[0] += f['c']; b[1] += f['i']
    m = re.match(r'https://([a-z]+)\.aurzane\.com/([^/]+)/', f['p'].replace('https://aurzane.com/', 'https://www.aurzane.com/'))
    t = (m.group(1) + '/' + m.group(2)) if m else f['p'][:40]
    c = por_tipo.setdefault(t, [0, 0, 0, 0]); c[0 if l == 'es' else 2] += f['i']; c[1 if l == 'es' else 3] += f['c']
out = {'fecha': hoy.isoformat(), 'periodo': [ini, fin], 'total': tot,
       'consultas': sorted(([q] + v for q, v in por_q.items()), key=lambda z: -z[2])[:80],
       'paginas': sorted(([p] + v for p, v in por_p.items()), key=lambda z: -z[2])[:50],
       'por_seccion': sorted(([k] + v for k, v in por_tipo.items()), key=lambda z: -(z[1] + z[3]))[:30]}
json.dump(out, open('seo/eeuu.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(out['total']), len(filas), 'filas')
