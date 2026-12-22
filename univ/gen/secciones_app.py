"""Secciones de la app Universidades en formato propio (22/12/2026).
La app abría en el navegador las páginas de salarios, demanda, IA, competencias, idiomas, etc. Ahora el catálogo, al generarlas,
deja también su contenido en JSON (datos/app/secciones/<id>.json) y la app lo muestra con pantallas propias (barras, chips,
enlaces, filtro por país). Se rehace sola cada vez que se regeneran las páginas.
Formato: {"t": título, "intro": [párrafos], "porPais": bool, "items": [{"t", "sub", "foto", "credito", "p" (país ISO3),
          "bloques": [{"k": "p"|"h"|"barras"|"chips"|"enl", ...}]}], "faq": [[pregunta, respuesta]], "web": url}
Solo biblioteca estándar (html.parser)."""
import json, os, re
from html.parser import HTMLParser

VACIOS = {'img', 'br', 'hr', 'input', 'meta', 'link', 'source', 'wbr'}


class Nodo:
    def __init__(self, tag, attrs, padre=None):
        self.tag, self.a, self.padre, self.hijos = tag, dict(attrs), padre, []

    def texto(self):
        return re.sub(r'\s+', ' ', ''.join(h if isinstance(h, str) else h.texto() for h in self.hijos)).strip()

    def clases(self): return (self.a.get('class') or '').split()

    def todos(self, cond):
        for h in self.hijos:
            if isinstance(h, Nodo):
                if cond(h): yield h
                yield from h.todos(cond)

    def uno(self, cond): return next(self.todos(cond), None)

    def hijos_n(self): return [h for h in self.hijos if isinstance(h, Nodo)]


class Arbol(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.raiz = Nodo('raiz', []); self.act = self.raiz

    def handle_starttag(self, tag, attrs):
        n = Nodo(tag, attrs, self.act); self.act.hijos.append(n)
        if tag not in VACIOS: self.act = n

    def handle_endtag(self, tag):
        n = self.act
        while n is not self.raiz and n.tag != tag: n = n.padre
        if n is not self.raiz: self.act = n.padre

    def handle_data(self, d): self.act.hijos.append(d)


def leer(html):
    p = Arbol(); p.feed(html); return p.raiz


def limpio(s): return re.sub(r'\s*↗\s*$', '', s.replace('—', ', ').replace('–', ', ')).strip()


def url_abs(u, base):
    if not u: return ''
    if u.startswith('http'): return u
    return 'https://nexus.aurzane.com' + u if u.startswith('/') else base + u


def bloques_de(cont, base):
    out = []
    for h in cont.hijos_n():
        cl = h.clases()
        if h.tag == 'p':
            t = limpio(h.texto())
            if not t: continue
            b = h.hijos_n()
            if len(b) == 1 and b[0].tag in ('b', 'strong') and b[0].texto() == h.texto(): out.append({'k': 'h', 'x': t.rstrip(':')})
            else: out.append({'k': 'p', 'x': t})
        elif h.tag in ('h3', 'h4'):
            out.append({'k': 'h', 'x': limpio(h.texto())})
        elif 'sx-barras' in cl:
            f = []
            for b in h.todos(lambda n: 'sx-b' in n.clases()):
                sp, i, em = b.uno(lambda n: n.tag == 'span'), b.uno(lambda n: n.tag == 'i'), b.uno(lambda n: n.tag == 'em')
                m = re.search(r'width:\s*([\d.]+)%', (i.a.get('style') if i else '') or '')
                f.append([limpio(sp.texto()) if sp else '', float(m.group(1)) if m else 0, em.texto() if em else '', 1 if i and 'baja' in i.clases() else 0])
            if f: out.append({'k': 'barras', 'f': f})
        elif h.tag == 'ul' and 'sx-chips' in cl:
            x = [limpio(li.texto()) for li in h.hijos_n() if li.tag == 'li']
            out.append({'k': 'chips', 'x': x[:30], 'mas': max(0, len(x) - 30)})
        elif h.tag in ('ul', 'ol'):
            x = []
            for li in h.hijos_n():
                if li.tag != 'li': continue
                a = li.uno(lambda n: n.tag == 'a')
                x.append([limpio(li.texto()), url_abs(a.a.get('href'), base) if a else ''])
            if x: out.append({'k': 'enl' if any(u for _, u in x) else 'lista', 'x': x})
        elif h.tag == 'details':
            su = h.uno(lambda n: n.tag == 'summary')
            if su:
                out.append({'k': 'h', 'x': limpio(su.texto())}); su.hijos = []
            out += bloques_de(h, base)
        elif h.tag in ('div', 'section') and not ('sx-foto' in cl):
            out += bloques_de(h, base)
    return out


def tarjeta(n, base):
    it = {'t': '', 'sub': '', 'foto': '', 'credito': '', 'p': n.a.get('data-p', ''), 'bloques': []}
    if n.tag == 'details':
        s = n.uno(lambda x: x.tag == 'summary')
        if s:
            img = s.uno(lambda x: x.tag == 'img'); b = s.uno(lambda x: x.tag in ('b', 'strong')); sm = s.uno(lambda x: x.tag == 'small')
            it['foto'] = img.a.get('src', '') if img else ''
            it['t'] = limpio(b.texto()) if b else limpio(s.texto()); it['sub'] = limpio(sm.texto()) if sm else ''
        cuerpo = n.uno(lambda x: 'sx-in' in x.clases()) or n
    else:
        h2 = n.uno(lambda x: x.tag in ('h2', 'h3')); it['t'] = limpio(h2.texto()) if h2 else ''
        cuerpo = n
    cr = cuerpo.uno(lambda x: 'ac-cred' in x.clases())
    if cr: it['credito'] = limpio(cr.texto()); cr.hijos = []
    it['bloques'] = [b for b in bloques_de(cuerpo, base) if not (b['k'] == 'h' and b['x'] == it['t'])]
    if len(it['bloques']) > 40:      # secciones enormes (competencias): las primeras y el resto en la web
        it['mas'] = len(it['bloques']) - 40; it['bloques'] = it['bloques'][:40]
    return it


def convertir(html, url):
    raiz = leer(html)
    main = raiz.uno(lambda n: n.tag == 'main') or raiz
    h1 = main.uno(lambda n: n.tag == 'h1')
    intro = []
    if h1 and h1.padre:
        for s in h1.padre.hijos_n():
            t = limpio(s.texto())
            if s.tag == 'p' and len(intro) < 3 and not (len(t) < 60 and '/' in t): intro.append(t)
    cartas = list(main.todos(lambda n: (n.tag == 'section' and 'card' in n.clases()) or (n.tag == 'details' and ('sx-card' in n.clases() or 'ac-pais' in n.clases()))))
    cartas = [c for c in cartas if not any(c is not o and c in list(o.todos(lambda _: True)) for o in cartas)]
    faq = []
    for d in main.todos(lambda n: n.tag == 'details' and 'faq' in n.clases()):
        s = d.uno(lambda n: n.tag == 'summary')
        q = limpio(s.texto()) if s else ''
        if s: s.hijos = []
        faq.append([q, limpio(d.texto())])
    items = [tarjeta(c, url) for c in cartas]
    items = [i for i in items if i['t'] and i['bloques']]
    return {'t': limpio(h1.texto()) if h1 else '', 'intro': [i for i in intro if i], 'porPais': any(i['p'] for i in items), 'items': items, 'faq': faq, 'web': url}


EXTRA = {   # bloques añadidos a mano al final de una sección
    'idiomas': {'t': 'Aprende inglés gratis en AURZANE', 'sub': 'Toda la gramática de A1 a C1 con ejercicios que se corrigen solos', 'foto': '', 'credito': '', 'p': '',
                'bloques': [{'k': 'p', 'x': '52 temas explicados en español, cuadernos de ejercicios, hojas de resumen, 200 phrasal verbs y una ruta intensiva de 7 días. Gratis y sin registro.'},
                            {'k': 'enl', 'x': [['Empezar la gramática inglesa', 'https://learn.aurzane.com/ingles/'], ['Los 200 phrasal verbs más útiles', 'https://learn.aurzane.com/ingles/vocabulario/phrasal-verbs/'],
                                               ['Lista de verbos irregulares', 'https://learn.aurzane.com/ingles/vocabulario/verbos-irregulares/']]}]},
}


def generar(salida, conf):
    """salida: carpeta del catálogo (…/universidades). conf: modulos.json. Devuelve los ids convertidos."""
    hechos = []
    os.makedirs(os.path.join(salida, 'datos', 'app', 'secciones'), exist_ok=True)
    for k, v in conf.items():
        if k.startswith('_') or not isinstance(v, dict): continue
        url = (v.get('url') or '').strip()
        m = re.match(r'https://nexus\.aurzane\.com/universidades/(.+?)/?$', url)
        if not m or k in ('paises',): continue
        f = os.path.join(salida, m.group(1), 'index.html')
        if not os.path.exists(f): continue
        try:
            d = convertir(open(f, encoding='utf-8').read(), url)
        except Exception as e:
            print('sección', k, 'no convertida:', e); continue
        if k in EXTRA: d['items'].insert(0, EXTRA[k])
        if not d['items']: continue
        open(os.path.join(salida, 'datos', 'app', 'secciones', k + '.json'), 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, separators=(',', ':')))
        hechos.append(k)
    return hechos
