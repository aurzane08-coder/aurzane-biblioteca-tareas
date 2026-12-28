"""Guías de MIND en Zenodo con DOI (28/12/2026, Adrian: licencia CC BY-NC-ND 4.0, empezar con 10-15 guías).
Zenodo (CERN) da a cada guía un DOI permanente y la enlaza con el ORCID de Adrian, así cuenta como publicación citable y
enlaza de vuelta a mind.aurzane.com. Lo publicado NO se puede borrar: por eso solo sube las de zenodo/lista.json.
- PDF: se lee del servidor (mind.aurzane.com/public_html/guias/pdf/<slug>.pdf) por SSH.
- Metadatos: guias-autor/textos/<slug>.json (título, subtítulo, introducción, palabras clave, fuentes).
- Estado: zenodo/publicados.json {slug: {doi, id, url}}; una guía ya publicada no se vuelve a subir.
Entradas: ZENODO_TOKEN (secreto del repositorio; lo crea Adrian en zenodo.org → Applications → Personal access tokens,
permisos deposit:write y deposit:actions), SSH, SG_DEST, MAX (cuántas como mucho por pasada), PUBLICAR=1 para publicar
(con 0 se quedan como borrador en Zenodo para revisarlas)."""
import os, re, json, subprocess, urllib.request, urllib.error, html
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOK = os.environ['ZENODO_TOKEN']; API = 'https://zenodo.org/api'
SSH = os.environ.get('SSH', ''); DEST = os.environ.get('SG_DEST', '')
MAX = int(os.environ.get('MAX', '12')); PUBLICAR = os.environ.get('PUBLICAR', '0') == '1'
ORCID = '0009-0003-1626-8749'
EST = os.path.join(R, 'zenodo', 'publicados.json')
est = json.load(open(EST)) if os.path.exists(EST) else {}
lista = json.load(open(os.path.join(R, 'zenodo', 'lista.json')))


def pedir(metodo, url, datos=None, crudo=None, tipo='application/json'):
    cuerpo = crudo if crudo is not None else (json.dumps(datos).encode() if datos is not None else None)
    rq = urllib.request.Request(url, data=cuerpo, method=metodo, headers={'Authorization': 'Bearer ' + TOK, 'Content-Type': tipo})
    try:
        with urllib.request.urlopen(rq, timeout=180) as r: return json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e:
        raise SystemExit(f'{metodo} {url}: {e.code} {e.read()[:400]!r}')


def texto(x):
    if isinstance(x, list): return ' '.join(texto(i) for i in x)
    if isinstance(x, dict): return ' '.join(texto(v) for v in x.values())
    return re.sub(r'<[^>]+>', ' ', str(x or ''))


BORR = os.path.join(R, 'zenodo', 'borradores.json')
borr = json.load(open(BORR)) if os.path.exists(BORR) else {}
# 28/12/2026: los borradores de la primera pasada (revisados por Adrian) se publican tal cual, sin crear otros nuevos
if PUBLICAR:
    for slug, did in list(borr.items()):
        if slug in est: continue
        d = pedir('POST', f'{API}/deposit/depositions/{did}/actions/publish')
        est[slug] = {'doi': d.get('doi'), 'id': d['id'], 'url': d['links'].get('record_html') or d['links'].get('html')}
        print('publicada', slug, d.get('doi')); borr.pop(slug)
        json.dump(est, open(EST, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        json.dump(borr, open(BORR, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
hechas = 0
for slug in lista:
    if slug in est or slug in borr or hechas >= MAX: continue
    g = json.load(open(os.path.join(R, 'guias-autor', 'textos', slug + '.json'), encoding='utf-8'))
    pdf = subprocess.run(SSH.split() + [DEST, f'cat www/mind.aurzane.com/public_html/guias/pdf/{slug}.pdf'], capture_output=True, timeout=180).stdout
    if not pdf.startswith(b'%PDF'): print('sin PDF en el servidor:', slug); continue
    web = f'https://mind.aurzane.com/guias/{slug}/'
    intro = ' '.join(texto(g.get('introduccion')).split())[:1400]
    desc = (f'<p>{html.escape(g.get("subtitulo") or "")}</p><p>{html.escape(intro)}</p>'
            f'<p>Guía práctica de divulgación en psicología, escrita y revisada por un psicólogo clínico, con fuentes científicas citadas. '
            f'Versión web: <a href="{web}">{web}</a>. Publicada por AURZANE.</p>')
    claves = [k for k in (g.get('palabras_clave') or []) if isinstance(k, str)][:10] or [g.get('tema', 'psicología')]
    meta = {'metadata': {
        'upload_type': 'publication', 'publication_type': 'other',
        'title': g['titulo'] + (': ' + g['subtitulo'] if g.get('subtitulo') and len(g['subtitulo']) < 120 else ''),
        'creators': [{'name': 'Sánchez Samaniego, Adrian', 'orcid': ORCID, 'affiliation': 'AURZANE'}],
        'description': desc, 'access_right': 'open', 'license': 'cc-by-nc-nd-4.0', 'language': 'spa',
        'keywords': claves + ['psicología', 'divulgación', 'AURZANE'],
        'publication_date': (g.get('fecha') or '2026-12-01')[:10],
        'related_identifiers': [{'identifier': web, 'relation': 'isIdenticalTo', 'resource_type': 'publication-other', 'scheme': 'url'}],
        'notes': 'Texto orientativo: no sustituye la valoración de un profesional de la salud mental.'}}
    d = pedir('POST', API + '/deposit/depositions', meta)
    pedir('PUT', d['links']['bucket'] + '/' + slug + '.pdf', crudo=pdf, tipo='application/octet-stream')
    if PUBLICAR:
        d = pedir('POST', d['links']['publish'])
        est[slug] = {'doi': d.get('doi'), 'id': d['id'], 'url': d['links'].get('record_html') or d['links'].get('html')}
        print('publicada', slug, d.get('doi'))
    else:
        borr[slug] = d['id']; json.dump(borr, open(BORR, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('borrador', slug, d['links'].get('html'))
    hechas += 1
    json.dump(est, open(EST, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('hechas:', hechas, '· publicadas en total:', len(est))
