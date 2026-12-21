# -*- coding: utf-8 -*-
"""Biblioteca de AURZANE en inglés, fase 1: cosecha de candidatos (21/12/2026). No publica nada.
Casi toda la biblioteca está en español. Para el público de habla inglesa se buscan libros en inglés con licencia abierta y PDF:
  - OAPEN Library y DOAB (Directory of Open Access Books): libros académicos con licencia Creative Commons, con PDF.
  - Proyecto Gutenberg (vía Gutendex): clásicos de dominio público en inglés, los más descargados.
Solo se guardan metadatos (título, autores, año, editorial, licencia, resumen, temas y enlace al PDF) en biblioteca_en/candidatos.json.
La fase 2 (clasificar en los temas de la biblioteca, ficha en inglés, portada, descarga del PDF y filtro de idioma) va aparte y se revisa antes."""
import os, re, json, time, datetime, urllib.request, urllib.parse, xml.etree.ElementTree as ET
R = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(R, 'candidatos.json')
HOY = datetime.date.today().isoformat()
C = json.load(open(F, encoding='utf-8')) if os.path.exists(F) else {}

TEMAS = ['psychology', 'psychotherapy', 'mental health', 'psychiatry', 'neuroscience', 'cognitive science', 'education', 'pedagogy', 'learning',
         'child development', 'adolescence', 'parenting', 'wellbeing', 'happiness', 'emotions', 'stress', 'addiction', 'ageing', 'dementia', 'autism',
         'social psychology', 'organisational behaviour', 'mindfulness', 'sleep', 'trauma', 'grief', 'suicide prevention', 'disability', 'counselling',
         'philosophy of mind', 'ethics', 'sociology of health', 'nutrition', 'public health', 'gender studies', 'migration', 'digital media', 'careers']
LIC_OK = re.compile(r'creativecommons|cc[ -]by|public domain|dominio p', re.I)


def get(url, t=60):
    req = urllib.request.Request(url, headers={'User-Agent': 'AURZANE library harvester (aurzane.com; contact via web)', 'Accept': 'application/json'})
    with urllib.request.urlopen(req, timeout=t) as r: return json.loads(r.read().decode('utf-8', 'replace'))


def meta(item):
    m = {}
    for x in item.get('metadata', []) or []:
        m.setdefault(x.get('key', ''), []).append(x.get('value', ''))
    return m


def dspace(base, nombre, tema, limite=100):
    """OAPEN y DOAB usan la misma API (DSpace): búsqueda por texto, con metadatos y archivos."""
    n = 0
    for off in range(0, 300, limite):
        q = f'{tema} AND dc.language:English'
        try: r = get(f'{base}/rest/search?' + urllib.parse.urlencode({'query': q, 'expand': 'metadata,bitstreams', 'limit': limite, 'offset': off}))
        except Exception as e: print(nombre, tema, str(e)[:80]); return n
        items = r if isinstance(r, list) else r.get('items', r.get('results', []))
        if not items: break
        for it in items:
            m = meta(it); tit = (m.get('dc.title') or [''])[0].strip()
            if not tit: continue
            lang = ' '.join(m.get('dc.language', []) + m.get('dc.language.iso', [])).lower()
            if lang and 'en' not in lang: continue
            lic = ' '.join(m.get('dc.rights', []) + m.get('dc.rights.uri', []) + m.get('oapen.license', []) + m.get('dc.rights.license', []))
            pdf = ''
            for b in it.get('bitstreams', []) or []:
                if 'pdf' in (b.get('mimeType') or '').lower() or (b.get('name') or '').lower().endswith('.pdf'):
                    l = b.get('retrieveLink') or ''
                    pdf = l if l.startswith('http') else base + l
                    break
            if not pdf and nombre == 'DOAB':
                pdf = next((u for u in m.get('oapen.relation.isbn', []) + m.get('dc.identifier.uri', []) + m.get('oapen.identifier.downloadUrl', []) if u.lower().endswith('.pdf')), '')
            k = re.sub(r'[^a-z0-9]+', '-', tit.lower())[:80].strip('-')
            if k in C: continue
            C[k] = {'t': tit, 'a': '; '.join((m.get('dc.contributor.author') or m.get('dc.contributor.editor') or [])[:4]), 'anio': (m.get('dc.date.issued') or [''])[0][:4],
                    'editorial': (m.get('publisher.name') or m.get('dc.publisher') or [''])[0], 'licencia': lic[:200], 'lic_ok': bool(LIC_OK.search(lic)),
                    'resumen': (m.get('dc.description.abstract') or [''])[0][:1500], 'temas': (m.get('dc.subject.other') or m.get('dc.subject.classification') or [])[:8],
                    'pdf': pdf, 'url': (m.get('dc.identifier.uri') or [f'{base}/handle/{it.get("handle", "")}'])[0], 'fuente': nombre, 'busqueda': tema, 'fecha': HOY}
            n += 1
        if len(items) < limite: break
        time.sleep(1)
    return n


def gutenberg(paginas=40):
    """Clásicos en inglés de dominio público, los más descargados (Gutendex)."""
    ya = sum(1 for k in C if k.startswith('pg-'))   # sigue donde lo dejó la noche anterior (32 libros por página)
    n, url = 0, f'https://gutendex.com/books/?languages=en&sort=popular&page={ya // 32 + 1}'
    for _ in range(paginas):
        try: r = get(url)
        except Exception as e: print('gutendex', url, str(e)[:80]); time.sleep(20); continue
        for b in r.get('results', []):
            if b.get('copyright'): continue
            k = 'pg-' + str(b['id'])
            if k in C: continue
            f = b.get('formats', {})
            C[k] = {'t': b.get('title', ''), 'a': '; '.join(a.get('name', '') for a in b.get('authors', [])[:3]), 'anio': '', 'editorial': 'Project Gutenberg',
                    'licencia': 'Public domain', 'lic_ok': True, 'resumen': ' '.join(b.get('summaries', [])[:1])[:1500], 'temas': (b.get('subjects', []) + b.get('bookshelves', []))[:10],
                    'pdf': '', 'epub': f.get('application/epub+zip', ''), 'html': f.get('text/html', ''), 'descargas': b.get('download_count', 0),
                    'url': f'https://www.gutenberg.org/ebooks/{b["id"]}', 'fuente': 'Project Gutenberg', 'fecha': HOY}
            n += 1
        url = r.get('next')
        if not url: break
        time.sleep(1)
    return n


def oai(base, nombre, paginas=15):
    """Recolección OAI-PMH (metadatos con licencia CC0, la vía que OAPEN y DOAB ofrecen a bibliotecas). Sigue donde lo dejó la noche anterior."""
    est = C.setdefault('_estado', {}); tok = est.get(nombre + '_token'); n = 0
    NS = {'o': 'http://www.openarchives.org/OAI/2.0/', 'dc': 'http://purl.org/dc/elements/1.1/', 'od': 'http://www.openarchives.org/OAI/2.0/oai_dc/'}
    for _ in range(paginas):
        url = f'{base}/oai/request?verb=ListRecords&' + (f'resumptionToken={urllib.parse.quote(tok)}' if tok else 'metadataPrefix=oai_dc')
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'AURZANE library harvester/1.0 (https://aurzane.com/contacto.html)'})
            raiz = ET.fromstring(urllib.request.urlopen(req, timeout=120).read())
        except Exception as e: print(nombre, 'OAI', str(e)[:90]); break
        for rec in raiz.iter('{http://www.openarchives.org/OAI/2.0/}record'):
            md = rec.find('.//od:dc', NS)
            if md is None: continue
            v = lambda t: [x.text or '' for x in md.findall('dc:' + t, NS)]
            lang = ' '.join(v('language')).lower()
            if 'en' not in lang: continue
            texto = ' '.join(v('subject') + v('title') + v('description')).lower()
            if not any(t.split()[0] in texto for t in TEMAS): continue
            tit = (v('title') or [''])[0].strip(); k = re.sub(r'[^a-z0-9]+', '-', tit.lower())[:80].strip('-')
            if not tit or k in C: continue
            lic = ' '.join(v('rights'))
            ids = v('identifier')
            C[k] = {'t': tit, 'a': '; '.join(v('creator')[:4]), 'anio': (v('date') or [''])[0][:4], 'editorial': (v('publisher') or [''])[0],
                    'licencia': lic[:200], 'lic_ok': bool(LIC_OK.search(lic)), 'resumen': (v('description') or [''])[0][:1500], 'temas': v('subject')[:8],
                    'pdf': next((i for i in ids if i.lower().endswith('.pdf')), ''), 'url': next((i for i in ids if i.startswith('http')), ''),
                    'fuente': nombre, 'fecha': HOY}
            n += 1
        rt = raiz.find('.//o:resumptionToken', NS)
        tok = rt.text if rt is not None and rt.text else None
        est[nombre + '_token'] = tok
        if not tok: break
        time.sleep(2)
    return n


ini = len(C)
dia = datetime.date.today().toordinal()
for tema in [TEMAS[(dia * 7 + i) % len(TEMAS)] for i in range(7)]:   # 7 temas por noche, rotando
    pass   # la API de búsqueda de OAPEN y DOAB rechaza direcciones no autorizadas (403); se usa OAI-PMH
print('OAPEN (OAI) +', oai('https://library.oapen.org', 'OAPEN'))
print('DOAB (OAI) +', oai('https://directory.doabooks.org', 'DOAB'))
print('Gutenberg +', gutenberg())
json.dump(C, open(F, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
ok = [x for k, x in C.items() if k != '_estado' and x.get('lic_ok') and (x.get('pdf') or x.get('epub'))]
print(f'::notice title=Biblioteca en inglés (cosecha)::{len(C) - ini} candidatos nuevos, {len(C) - 1} en total, {len(ok)} con licencia abierta y archivo descargable')
