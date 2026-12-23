# -*- coding: utf-8 -*-
"""Contexto comparado de cada página del catálogo de NEXUS (23/12/2026, pedido de Adrian: todas las páginas «valiosas»).

Lo que NEXUS ya sabe de las DEMÁS instituciones sirve para decir algo propio de cada página: con quién se compara de verdad una
institución en su ciudad, su región y su país, qué alternativas hay a cada curso, qué ciudades con universidades quedan cerca, etc.
Cada frase nombra instituciones, cursos o ciudades concretas y lleva las cifras propias de la página, así que no hay dos páginas
iguales. Nada inventado: solo datos que ya están en univ/data (censos oficiales, ETER, College Scorecard, notas de corte del
Ministerio, OpenAlex CC0, Wikidata CC0, resúmenes de Wikipedia con su licencia CC BY-SA 4.0 citada).

Textos escritos para cada idioma (no son traducciones de una plantilla española):
  - pt_contexto(G, u, ELEG): fichas de Brasil en portugués (Censo da Educação Superior, INEP).
  - en_contexto(G, u, pais, nomp, ELEG, sub_en): fichas en inglés de Reino Unido, Irlanda, Australia, Nueva Zelanda y Canadá.
  - us_comparar(...) y us_lugar(...): fichas y páginas de estado y ciudad de EE. UU. en inglés (College Scorecard).
  - ciudad_es(G, p, c, us): páginas de ciudad en español.
  - nc_extra(...): páginas de notas de corte.
Cifras grandes redondeadas a la baja, como en el resto de AURZANE."""
import collections, hashlib, html, math, re, urllib.parse

E = lambda s: html.escape(str(s or ''), quote=True)


def _h(s, n):
    return int(hashlib.md5(str(s).encode()).hexdigest()[:6], 16) % n


def num(n, lg='es'):
    s = f'{int(n):,}'
    return s if lg == 'en' else s.replace(',', '.')


def _abajo(n):
    n = int(n)
    return n if n < 100 else (n // 10 * 10 if n < 1000 else n // 1000 * 1000)


def ap(n, lg='es'):
    """Cifra redondeada a la baja con «+» si se ha redondeado."""
    a = _abajo(n)
    return num(a, lg) + ('+' if a != int(n) else '')


def dec(x, lg='es', d=1):
    s = f'{x:.{d}f}'
    return s if lg == 'en' else s.replace('.', ',')


def lista_y(xs, lg='es'):
    xs = [x for x in xs if x]
    if not xs: return ''
    if len(xs) == 1: return xs[0]
    y = {'en': ' and ', 'pt': ' e ', 'es': ' y '}[lg]
    return ', '.join(xs[:-1]) + y + xs[-1]


def ordn(k, lg, fem=True):
    if lg == 'en': return f'{k}{"th" if 10 <= k % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(k % 10, "th")}'
    if lg == 'es': return f'{k}.ª' if fem else f'{k}.º'
    return f'{k}ª' if fem else f'{k}º'


def mediana(xs):
    xs = sorted(xs)
    if not xs: return 0
    m = len(xs) // 2
    return xs[m] if len(xs) % 2 else (xs[m - 1] + xs[m]) / 2


def km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def clave(G, u):
    return f'{G["PSLUG"][u["pais"]]}/{u["slug"]}'


def estudiantes(G, u):
    """(estudiantes, fuente corta) con la cifra oficial que use la ficha."""
    cl = clave(G, u)
    nc = G['NAC'].get(cl) or {}
    if nc.get('est'): return nc['est'], nc.get('f') or ''
    et = G['ETER'].get(cl) or {}
    if et.get('estudiantes'): return et['estudiantes'], 'eter'
    c = u.get('cifras') or {}
    if c.get('matriculas'): return c['matriculas'], 'br'
    return 0, ''


def fundacion(G, u):
    cl = clave(G, u)
    f = (G['UINFO'].get(cl) or {}).get('fund') or (G['ETER'].get(cl) or {}).get('fundacion') or u['extra'].get('anio') or 0
    try: f = int(str(f)[:4])
    except Exception: return 0
    return f if 1000 < f <= G['HOY'].year else 0


def invest(G, u):
    r = G['rank_de'](u); iid = r[5] if r and len(r) > 5 else None
    x = G['INVEST'].get(iid) if iid else None
    if not x or not x.get('campos'): return None
    return x


def pubs5(x):
    return sum(a[1] for a in (x.get('anos') or [])) if x else 0


def ciu_info(G, iso, ciudad):
    """Datos de la ciudad (Wikidata y Wikipedia). Descarta emparejamientos imposibles (una ciudad con universidades y 20 habitantes)."""
    if not ciudad: return {}
    x = (G['CIU'].get(iso.lower()) or {}).get(G['_n'](ciudad)) or {}
    if x and x.get('pop') is not None and (x['pop'] < 1000 or x['pop'] > 25000000): return {}   # 20 habitantes o 46 millones: es otro lugar (un pueblo homónimo, el estado)
    return x


def art_pt(nome, prep='em'):
    """«na Universidade…» / «no Centro Universitário…» (em) o «da» / «do» (de)."""
    m = re.match(r'(centro|instituto|conservat|semin|col[eé]gio|polo|grupo|isced|ibmec|inst\.)', nome.lower())
    return {'em': 'no' if m else 'na', 'de': 'do' if m else 'da'}[prep] + ' ' + nome


def _coords_pais(G, pais):
    """{ciudad: (lat, lon, nº de instituciones)} de las ciudades de un país con instituciones en NEXUS."""
    k = ('_CTX_COORD', pais)
    if k in G: return G[k]
    iso = G['PAISES'][pais][0]; n = collections.Counter(u['ciudad'] for u in G['por_pais'].get(pais, []) if u.get('ciudad'))
    out = {}
    for c, k_ in n.items():
        x = ciu_info(G, iso, c)
        if x.get('lat') is not None and x.get('lon') is not None: out[c] = (x['lat'], x['lon'], k_)
    G[k] = out
    return out


def cercanas(G, pais, ciudad, maximo=4, radio=150):
    """[(ciudad, km, nº de instituciones)] de las ciudades más cercanas del mismo país con instituciones en NEXUS."""
    co = _coords_pais(G, pais)
    if ciudad not in co: return []
    a = co[ciudad]
    l = sorted((km(a, b), c, b[2]) for c, b in co.items() if c != ciudad)
    return [(c, round(d), n) for d, c, n in l if d <= radio and d >= 2][:maximo]


def tabla(cab, filas, cls='tnc ctx-t'):
    return ('<div class="scroll"><table class="' + cls + '"><thead><tr>' + ''.join(f'<th>{E(c)}</th>' for c in cab) + '</tr></thead><tbody>'
            + ''.join('<tr' + (' class="yo"' if yo else '') + '>' + ''.join(f'<td>{c}</td>' for c in fila) + '</tr>' for fila, yo in filas) + '</tbody></table></div>')


def foto_ciudad(G, u, lg, ciudad):
    """Foto real de la ciudad (Wikimedia Commons) solo si la cabecera de la ficha ya usa la foto propia de la institución."""
    fc = u.get('foto_ciudad')
    if not fc or not u.get('foto_archivo') or fc == u.get('foto_archivo'): return ''
    alt = {'en': f'{ciudad}', 'pt': f'{ciudad}', 'es': f'{ciudad}'}[lg]
    cred = {'en': 'Photo', 'pt': 'Foto', 'es': 'Foto'}[lg]
    return (f'<figure class="ctx-foto"><img src="{E(G["commons"](fc, 960))}" alt="{E(alt)}" loading="lazy" onerror="this.parentNode.remove()">'
            f'<figcaption><a href="https://commons.wikimedia.org/wiki/File:{urllib.parse.quote(fc.replace(" ", "_"))}" target="_blank" rel="noopener">{cred}: Wikimedia Commons</a></figcaption></figure>')


# =====================================================================================================================
# Brasil en portugués
# =====================================================================================================================
def _norm_curso(c):
    t = G_norm(c.get('n') or '')
    return (t, (c.get('grupo') or '').lower())


def G_norm(t):
    import unicodedata
    t = unicodedata.normalize('NFKD', t or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', ' ', t).strip()


def _br(G):
    if '_CTX_BR' in G: return G['_CTX_BR']
    ciu = collections.defaultdict(list); curso = collections.defaultdict(list)
    for u in G['por_pais'].get('Brasil', []):
        if u.get('estado') in ('duplicada', 'cerrada'): continue
        ciu[(u.get('ciudad') or '', u.get('region') or '')].append(u)
        for c in u.get('carreras') or []:
            if c.get('mat'): curso[_norm_curso(c)].append((c['mat'], u))
    G['_CTX_BR'] = {'ciu': ciu, 'curso': curso}
    return G['_CTX_BR']


def _link_pt(G, u, ELEG):
    if ('Brasil', u['slug']) in ELEG: return f'<a href="/pt/universidades/brasil/{u["slug"]}/">{E(u["nombre"])}</a>'
    return f'<a href="{G["BASE"]}brasil/{u["slug"]}/" hreflang="es">{E(u["nombre"])}</a>'


UF_NOME = {'AC': 'Acre', 'AL': 'Alagoas', 'AP': 'Amapá', 'AM': 'Amazonas', 'BA': 'Bahia', 'CE': 'Ceará', 'DF': 'Distrito Federal', 'ES': 'Espírito Santo',
           'GO': 'Goiás', 'MA': 'Maranhão', 'MT': 'Mato Grosso', 'MS': 'Mato Grosso do Sul', 'MG': 'Minas Gerais', 'PA': 'Pará', 'PB': 'Paraíba', 'PR': 'Paraná',
           'PE': 'Pernambuco', 'PI': 'Piauí', 'RJ': 'Rio de Janeiro', 'RN': 'Rio Grande do Norte', 'RS': 'Rio Grande do Sul', 'RO': 'Rondônia', 'RR': 'Roraima',
           'SC': 'Santa Catarina', 'SP': 'São Paulo', 'SE': 'Sergipe', 'TO': 'Tocantins'}
UF_DO = {'AC', 'AP', 'AM', 'CE', 'DF', 'ES', 'MA', 'MT', 'MS', 'PA', 'PR', 'PI', 'RJ', 'RN', 'RS', 'TO'}   # «do Paraná»; o resto «de São Paulo», «da Bahia»
UF_DA = {'BA', 'PB'}


def de_uf(uf, com_nome=True):
    n = UF_NOME.get(uf, uf)
    return ('do ' if uf in UF_DO else 'da ' if uf in UF_DA else 'de ') + n


def pt_contexto(G, u, ELEG):
    B = _br(G); cid = u.get('ciudad') or ''; uf = u.get('region') or ''
    nom = u['nombre']; f = lambda n: num(n, 'pt')
    nc = G['NAC'].get(clave(G, u)) or {}
    out = []
    # ---- 1. frente às outras instituições da cidade
    pares = []
    for v in B['ciu'].get((cid, uf), []):
        x = G['NAC'].get(clave(G, v)) or {}
        if x.get('est'): pares.append((x['est'], v, x))
    pares.sort(key=lambda z: -z[0])
    idx = next((i for i, z in enumerate(pares) if z[1]['slug'] == u['slug']), None)
    if cid and idx is not None and len(pares) >= 2:
        N = len(pares); k = idx + 1; fr = []
        if k == 1: fr.append(f'{nom} é a maior instituição de {cid} em estudantes de graduação, entre as {N} da cidade com dados do Censo.')
        elif k == N: fr.append([f'Entre as {N} instituições de {cid} com dados do Censo, {nom} é a de menos estudantes de graduação.',
                                f'Das {N} instituições de {cid} no Censo, esta é a menor em estudantes de graduação.'][_h(u['slug'], 2)])
        else: fr.append([f'Entre as {N} instituições de {cid} com dados do Censo, {nom} é a {ordn(k, "pt")} em número de estudantes de graduação.',
                         f'Em {cid}, {nom} ocupa o {ordn(k, "pt", False)} lugar em estudantes de graduação entre {N} instituições com dados do Censo.'][_h(u['slug'], 2)])
        viz = [z for z in (pares[idx - 1] if idx > 0 else None, pares[idx + 1] if idx + 1 < N else None) if z]
        if viz: fr.append('As de porte mais parecido são ' + lista_y([f'{z[1]["nombre"]} ({ap(z[0], "pt")} estudantes)' for z in viz], 'pt') + '.')
        if nc.get('muj') and nc.get('est', 0) >= 20:
            pm = round(nc['muj'] / nc['est'] * 100)
            tot = sum(z[0] for z in pares if z[2].get('muj')); mu = sum(z[2]['muj'] for z in pares if z[2].get('muj'))
            if tot:
                pc = round(mu / tot * 100)
                fr.append(f'Aqui {pm}% dos estudantes são mulheres, ' + (f'bem mais que no conjunto de {cid} ({pc}%).' if pm - pc >= 8 else f'menos que no conjunto de {cid} ({pc}%).' if pc - pm >= 8 else f'uma proporção parecida à de {cid} ({pc}%).'))
        rs = [z[2]['sol'] / z[2]['plz'] for z in pares if z[2].get('sol') and z[2].get('plz') and 0.05 <= z[2]['sol'] / z[2]['plz'] <= 80]
        if nc.get('sol') and nc.get('plz') and len(rs) >= 3:
            r = nc['sol'] / nc['plz']; m = mediana(rs)
            fr.append(f'A procura, de {dec(r, "pt")} inscrições por vaga, ' + ('supera a mediana das instituições de ' if r > m * 1.15 else 'fica abaixo da mediana das instituições de ' if r < m * 0.85 else 'é parecida com a mediana das instituições de ') + f'{cid} ({dec(m, "pt")}).')
        ds = [(z[2]['pdi_dr'] / z[2]['pdi'], z[1]) for z in pares if z[2].get('pdi', 0) >= 5 and z[2].get('pdi_dr') is not None]
        if nc.get('pdi', 0) >= 5 and nc.get('pdi_dr') is not None and len(ds) >= 3:
            d = round(nc['pdi_dr'] / nc['pdi'] * 100); top = max(ds, key=lambda z: z[0])
            fr.append(f'{d}% dos seus professores têm doutorado; em {cid}, a média é de {round(sum(z[0] for z in ds) / len(ds) * 100)}%'
                      + (f' e a proporção mais alta está {art_pt(top[1]["nombre"])} ({round(top[0] * 100)}%).' if top[1]['slug'] != u['slug'] else ', e esta é a instituição da cidade com a proporção mais alta.'))
        lo, hi = max(0, idx - 4), min(N, idx + 5)
        filas = []
        for est, v, x in pares[lo:hi]:
            filas.append(([(_link_pt(G, v, ELEG) if v['slug'] != u['slug'] else f'<b>{E(v["nombre"])}</b>'), f(est),
                           f'{round(x["muj"] / est * 100)}%' if x.get('muj') and est >= 20 else '–',
                           dec(x['sol'] / x['plz'], 'pt') if x.get('sol') and x.get('plz') else '–',
                           f'{round(x["pdi_dr"] / x["pdi"] * 100)}%' if x.get('pdi', 0) >= 5 and x.get('pdi_dr') is not None else '–'], v['slug'] == u['slug']))
        out.append(f'<section class="card ctx" id="na-cidade"><h2>{E(nom)} entre as instituições de {E(cid)}</h2><p>{E(" ".join(fr))}</p>'
                   + tabla(['Instituição', 'Estudantes', 'Mulheres', 'Inscrições por vaga', 'Professores doutores'], filas)
                   + f'<p class="sub">Instituições de {E(cid)} com porte parecido, ordenadas por número de estudantes de graduação. Fonte: Censo da Educação Superior (INEP), ano {E(nc.get("curso") or "")}.</p></section>')
    # ---- 1b. frente ao estado (UF): sempre; com tabela só se a cidade não tem com quem comparar
    est_uf = []
    for (c_, uf_), l in B['ciu'].items():
        if uf_ != uf: continue
        for v in l:
            x = G['NAC'].get(clave(G, v)) or {}
            if x.get('est'): est_uf.append((x['est'], v, x))
    est_uf.sort(key=lambda z: -z[0])
    iu = next((i for i, z in enumerate(est_uf) if z[1]['slug'] == u['slug']), None)
    nome_uf = UF_NOME.get(uf, uf)
    if uf and iu is not None and len(est_uf) >= 3:
        N = len(est_uf); k = iu + 1; fr = []
        ncid = len({(z[1].get('ciudad') or '') for z in est_uf})
        if k == 1: fr.append(f'Em todo o estado {de_uf(uf)}, é a instituição com mais estudantes de graduação entre as {N} com dados do Censo, espalhadas por {ncid} cidades.')
        else: fr.append(f'No estado {de_uf(uf)}, que tem {N} instituições com dados do Censo em {ncid} cidades, {nom}, em {cid or uf}, é a {ordn(k, "pt")} em estudantes de graduação.')
        fora = [z for z in est_uf if (z[1].get('ciudad') or '') != cid and z[1]['slug'] != u['slug']]
        if fora:
            prox = sorted(fora, key=lambda z: abs(z[0] - est_uf[iu][0]))[:2]
            fr.append('Fora de ' + (cid or 'sua cidade') + ', as de tamanho mais parecido no estado são ' + lista_y([f'{z[1]["nombre"]}, em {z[1].get("ciudad") or uf} ({ap(z[0], "pt")} estudantes)' for z in prox], 'pt') + '.')
            maior = est_uf[0]
            if maior[1]['slug'] != u['slug'] and maior not in prox: fr.append(f'A maior do estado é {maior[1]["nombre"]}, em {maior[1].get("ciudad") or uf}, com {ap(maior[0], "pt")} estudantes.')
        pub = sum(1 for z in est_uf if z[1].get('tipo') == 'Pública')
        pc_ = sum(1 for z in est_uf if (z[1].get('ciudad') or '') == cid and z[1].get('tipo') == 'Pública'); nc_ = sum(1 for z in est_uf if (z[1].get('ciudad') or '') == cid)
        if pub and cid: fr.append(f'Das {N} instituições do estado com dados, {pub} são públicas; na cidade de {cid}, {pc_} de {nc_}.')
        tab = ''
        if not out:
            lo, hi = max(0, iu - 4), min(N, iu + 5)
            tab = tabla(['Instituição', 'Cidade', 'Estudantes', 'Mulheres', 'Professores doutores'],
                        [([(_link_pt(G, v, ELEG) if v['slug'] != u['slug'] else f'<b>{E(v["nombre"])}</b>'), E(v.get('ciudad') or ''), f(est),
                           f'{round(x["muj"] / est * 100)}%' if x.get('muj') and est >= 20 else '–',
                           f'{round(x["pdi_dr"] / x["pdi"] * 100)}%' if x.get('pdi', 0) >= 5 and x.get('pdi_dr') is not None else '–'], v['slug'] == u['slug']) for est, v, x in est_uf[lo:hi]])
        out.append(f'<section class="card ctx" id="no-estado"><h2>{E(nom)} no estado {E(de_uf(uf))}</h2><p>{E(" ".join(fr))}</p>{tab}'
                   '<p class="sub">Fonte: Censo da Educação Superior (INEP). Estudantes de graduação, presenciais e a distância.</p></section>')
    # ---- 2. cada curso comparado com a cidade e com o país
    cs = sorted([c for c in u.get('carreras') or [] if c.get('mat')], key=lambda c: -c['mat'])[:12]
    lis = []
    for c in cs:
        L = B['curso'].get(_norm_curso(c)) or []
        Lc = sorted([z for z in L if (z[1].get('ciudad') or '') == cid and (z[1].get('region') or '') == uf], key=lambda z: -z[0])
        g = (c.get('grupo') or '').lower(); mods = ', '.join(x.lower() for x in (c.get('mod') or []))
        t = f'{c["n"]} ({g}{", " + mods if mods else ""}): {f(c["mat"])} estudante{"s" if c["mat"] != 1 else ""}'
        t += (f' e {f(c["conc"])} formado{"s" if c["conc"] != 1 else ""} no último ano.' if c.get('conc') else '.')
        if cid and len(Lc) >= 2:
            kc = next((i + 1 for i, z in enumerate(Lc) if z[1]['slug'] == u['slug']), None)
            if kc:
                prox = min((z for z in Lc if z[1]['slug'] != u['slug']), key=lambda z: abs(z[0] - c['mat']))
                t += f' Em {cid} é o {ordn(kc, "pt", False)} maior de {len(Lc)} cursos de {c["n"]}; o mais parecido em tamanho é o oferecido por {prox[1]["nombre"]} ({f(prox[0])}).'
        elif cid and len(Lc) == 1:
            t += f' É a única instituição de {cid} com este curso nos dados do Censo.'
        Lu = sorted([z for z in L if (z[1].get('region') or '') == uf and z[1]['slug'] != u['slug'] and (z[1].get('ciudad') or '') != cid], key=lambda z: -z[0])
        if uf and Lu: t += f' No estado, fora de {cid or "sua cidade"}, o maior curso de {c["n"]} é o oferecido por {Lu[0][1]["nombre"]}, em {Lu[0][1].get("ciudad") or uf} ({f(Lu[0][0])} estudantes).'
        if len(L) >= 5:
            m = mediana([z[0] for z in L])
            t += f' No Brasil, {len(L)} instituições têm {c["n"]} ({g}), com mediana de {f(round(m))} estudantes' + (f', e o curso daqui em {cid or uf} é maior que essa mediana.' if c['mat'] > m * 1.2 else f', e o curso daqui em {cid or uf} é menor que essa mediana.' if c['mat'] < m * 0.8 else f', perto do que tem o curso daqui em {cid or uf}.')
        lis.append(f'<li>{E(t)}</li>')
    if lis:
        out.append(f'<section class="card ctx" id="cursos-comparados"><h2>Cada curso comparado com {E(cid or "o Brasil")} e com o país</h2>'
                   f'<details class="grupo-des" open><summary>{len(lis)} curso{"s" if len(lis) != 1 else ""} com estudantes no último Censo</summary><ul class="ctx-l">{"".join(lis)}</ul></details>'
                   '<p class="sub">Estudantes matriculados e formados por curso. Fonte: Censo da Educação Superior (INEP).</p></section>')
    # ---- 3. viver na cidade
    x = ciu_info(G, 'br', cid)
    perto = cercanas(G, 'Brasil', cid)
    fr = []
    if x.get('pop'): fr.append(f'{cid} ({uf}) tem cerca de {ap(x["pop"], "pt")} habitantes' + (f' e fica a {num(x["alt"], "pt")} m de altitude.' if x.get('alt') is not None else '.'))
    nci = len(B['ciu'].get((cid, uf), []))
    if cid and nci >= 2: fr.append(f'A AURZANE reúne {nci} instituições de ensino superior em {cid}.')
    if perto: fr.append('Cidades próximas com instituições na AURZANE: ' + lista_y([f'{c} ({num(d, "pt")} km, {n} instituiç{"ões" if n != 1 else "ão"})' for c, d, n in perto], 'pt') + '.')
    if fr:
        dl = [('Cidade', cid), ('Estado', uf)] + ([('População', ap(x['pop'], 'pt'))] if x.get('pop') else []) + ([('Altitude', f'{num(x["alt"], "pt")} m')] if x.get('alt') is not None else [])
        mapa = (f'<a class="btn btn-luz" href="https://www.openstreetmap.org/?mlat={x["lat"]}&amp;mlon={x["lon"]}#map=12/{x["lat"]}/{x["lon"]}" target="_blank" rel="noopener">Ver {E(cid)} no mapa</a>' if x.get('lat') else '')
        wk = (f' · <a href="https://pt.wikipedia.org/wiki/{urllib.parse.quote(x["wiki_pt"].replace(" ", "_"))}" target="_blank" rel="noopener" hreflang="pt">{E(cid)} na Wikipédia</a>' if x.get('wiki_pt') else '')
        out.append(f'<section class="card vivir-en ctx" id="viver"><h2>Estudar e viver em {E(cid)}</h2>{foto_ciudad(G, u, "pt", cid)}<p>{E(" ".join(fr))}</p>'
                   + '<dl class="datos">' + ''.join(f'<dt>{E(a)}</dt><dd>{E(b)}</dd>' for a, b in dl if b) + '</dl>'
                   + (f'<p class="pasos">{mapa}</p>' if mapa else '') + f'<p class="sub">Fontes: Wikidata (população e altitude), Censo da Educação Superior (INEP){wk}.</p></section>')
    return ''.join(out)


# =====================================================================================================================
# Reino Unido, Irlanda, Australia, Nueva Zelanda y Canadá en inglés
# =====================================================================================================================
def _intl_pais(G, pais):
    k = ('_CTX_IN', pais)
    if k in G: return G[k]
    filas = []
    for v in G['por_pais'].get(pais, []):
        if v.get('estado') in ('duplicada', 'cerrada'): continue
        x = invest(G, v)
        filas.append({'u': v, 'x': x, 'pubs': pubs5(x), 'fund': fundacion(G, v), 'n': len(v.get('carreras') or []), 'est': estudiantes(G, v)[0],
                      'lineas': set(x.get('lineas') or []) if x else set(), 'campo': x['campos'][0] if x else None})
    lin = collections.defaultdict(list)
    for r in filas:
        for l in r['lineas']: lin[l].append(r)
    G[k] = {'filas': filas, 'por_u': {r['u']['slug']: r for r in filas}, 'lineas': lin}
    return G[k]


def _link_en(G, v, pais, ELEG, ruta):
    if (pais, v['slug']) in ELEG: return f'<a href="{ruta}{v["slug"]}/">{E(v["nombre"])}</a>'
    return f'<a href="{G["BASE"]}{G["PSLUG"][pais]}/{v["slug"]}/" hreflang="es">{E(v["nombre"])}</a>'


def _prog_norm(t):
    t = re.sub(r'\((?:[^()]*\b(?:years?|year|sandwich|placement|abroad|foundation|part[- ]time|full[- ]time|hons|honours)\b[^()]*)\)', '', t, flags=re.I)
    t = re.sub(r'\([A-Za-z .]{1,12}\)\s*$', '', t.strip())
    return G_norm(t)


def _idx_prog(G, pais):
    k = ('_CTX_PRG', pais)
    if k not in G:
        d = collections.defaultdict(list)
        for v in G['por_pais'].get(pais, []):
            for c in {_prog_norm(c['n']) for c in v.get('carreras') or [] if c.get('n')}:
                if c: d[c].append(v)
        G[k] = d
    return G[k]


def en_programas(G, u, pais, nomp):
    """Cada programa de la ficha con las demás instituciones del país que ofrecen un curso con el mismo nombre."""
    cs = u.get('carreras') or []
    if not cs: return ''
    idx = _idx_prog(G, pais); vistos = set(); lis = []
    for c in sorted(cs, key=lambda c: c['n']):
        k = _prog_norm(c['n'])
        if not k or k in vistos: continue
        vistos.add(k)
        otros = [v for v in idx.get(k, []) if v['slug'] != u['slug']]
        nom = re.sub(r'\s*\([^()]*\)\s*$', '', c['n']).strip()
        nom = re.sub(r'\s*\((?:\d+\s*years?|\d+\s*year)\)', '', nom, flags=re.I).strip()
        if otros:
            sel = sorted(otros, key=lambda v: _h(u['slug'] + v['slug'], 9973))[:3]
            t = f'{nom}: {len(otros)} other institution{"s" if len(otros) != 1 else ""} in {nomp} on AURZANE offer{"s" if len(otros) == 1 else ""} a course with this name, ' + ('including ' if len(otros) > 3 else 'namely ') + lista_y([v['nombre'] for v in sel], 'en') + '.'
        else:
            t = f'{nom}: no other institution in {nomp} on AURZANE lists a course with exactly this name, so it is a distinctive part of what {u["nombre"]} offers.'
        lis.append(f'<li>{E(t)}</li>')
        if len(lis) >= 12: break
    if len(lis) < 2: return ''
    return (f'<section class="card ctx" id="where-else"><h2>Where else you can study these programmes in {E(nomp)}</h2>'
            f'<details class="grupo-des" open><summary>{len(lis)} programmes compared</summary><ul class="ctx-l">{"".join(lis)}</ul></details>'
            '<p class="sub">Courses with the same name in the official register of each country (Discover Uni in the UK, CRICOS in Australia). Ask each institution for its entry requirements and fees.</p></section>')


def en_contexto(G, u, pais, nomp, ELEG, ruta, sub_en, campo_en):
    D = _intl_pais(G, pais); yo = D['por_u'].get(u['slug'])
    if not yo: return en_programas(G, u, pais, nomp)
    nom = u['nombre']; f = lambda n: num(n, 'en'); out = []
    cid = u.get('ciudad_es') or ''; cid_en = u.get('ciudad') or ''; reg = u.get('region') or ''
    pn = nomp
    # el entorno con el que se compara: su ciudad, si no su región, si no las de su país más parecidas en investigación
    misma = [r for r in D['filas'] if cid and (r['u'].get('ciudad') or '') == cid]
    if len(misma) >= 3: area, grupo = cid_en, misma
    else:
        mreg = [r for r in D['filas'] if r['u'].get('region') and u.get('region_es') and r['u'].get('region') == u['region_es']]
        if len(mreg) >= 3: area, grupo = reg, mreg
        else:
            con = sorted((r for r in D['filas'] if r['pubs'] or r is yo), key=lambda r: abs(r['pubs'] - yo['pubs']))[:9]
            area, grupo = None, con
    donde = area or pn
    fr = []
    gi = sorted([r for r in grupo if r['pubs']], key=lambda r: -r['pubs'])
    if yo['pubs'] and yo in gi and len(gi) >= 2:
        k = gi.index(yo) + 1; N = len(gi)
        if area:
            fr.append(f'{nom} publishes more research than any other institution in {area} on AURZANE ({f(N)} with OpenAlex data).' if k == 1 else
                      [f'By research output it is {ordn(k, "en")} of the {f(N)} institutions in {area} with OpenAlex data.',
                       f'Of the {f(N)} institutions in {area} that publish research, it ranks {ordn(k, "en")} by number of papers.'][_h(u['slug'], 2)])
        viz = [r for r in (gi[k - 2] if k >= 2 else None, gi[k] if k < N else None) if r]
        if viz: fr.append(('Closest to it in volume are ' if area else f'Institutions in {pn} with a similar research volume include ') + lista_y([f'{r["u"]["nombre"]} ({ap(r["pubs"], "en")} works in five years)' for r in viz], 'en') + '.')
    fs = sorted([r for r in grupo if r['fund']], key=lambda r: r['fund'])
    if yo['fund'] and yo in fs and len(fs) >= 3 and area:
        old = fs[0]; k = fs.index(yo)
        if old is yo: fr.append(f'Founded in {yo["fund"]}, it is the oldest of the {len(fs)} institutions in {area} with a known founding year.')
        elif k == len(fs) - 1: fr.append(f'Founded in {yo["fund"]}, it is the youngest of the {len(fs)} institutions in {area} with a known founding year; the oldest is {old["u"]["nombre"]} ({old["fund"]}).')
        else: fr.append(f'Founded in {yo["fund"]}, it is younger than {k} and older than {len(fs) - k - 1} of the institutions in {area} with a known founding year; the oldest is {old["u"]["nombre"]} ({old["fund"]}).')
    if yo['campo']:
        c0 = yo['campo'][0]
        otros = sorted(((dict(r['x']['campos']).get(c0, 0), r) for r in grupo if r is not yo and r['x']), key=lambda z: -z[0])
        otros = [z for z in otros if z[0] >= 5][:2]
        if otros: fr.append(f'Its main field is {campo_en(c0).lower()} ({yo["campo"][1]}% of its papers); in {donde}, the other institutions with the most weight in that field are ' + lista_y([f'{r["u"]["nombre"]} ({v}%)' for v, r in otros], 'en') + '.')
    # líneas de investigación compartidas con otras del país
    for l in list((yo['x'] or {}).get('lineas') or [])[:2]:
        otros = [r for r in D['lineas'].get(l, []) if r is not yo]
        if not otros: continue
        otros = sorted(otros, key=lambda r: _h(u['slug'] + r['u']['slug'], 997))[:3]
        fr.append(f'{sub_en.get(l, l)} is also one of the main research topics at ' + lista_y([r['u']['nombre'] for r in otros], 'en') + (f' ({f(len(otros) if len(D["lineas"][l]) - 1 <= 3 else len(D["lineas"][l]) - 1)} institutions in {pn} in total).' if len(D['lineas'][l]) - 1 > 3 else '.'))
    if fr:
        filas = []
        lst = sorted(grupo, key=lambda r: (-r['pubs'], r['u']['nombre']))
        if yo not in lst: lst.append(yo)
        i = lst.index(yo); lst = lst[max(0, i - 4): i + 5]
        for r in lst:
            v = r['u']
            filas.append(([(f'<b>{E(v["nombre"])}</b>' if v['slug'] == u['slug'] else _link_en(G, v, pais, ELEG, ruta)), str(r['fund'] or '–'), ap(r['pubs'], 'en') if r['pubs'] else '–',
                           E(f'{campo_en(r["campo"][0])} ({r["campo"][1]}%)') if r['campo'] else '–', f(r['n']) if r['n'] else '–'], v['slug'] == u['slug']))
        out.append(f'<section class="card ctx" id="compared"><h2>{E(nom)} compared with {E("other institutions in " + area if area else "similar institutions in " + pn)}</h2><p>{E(" ".join(fr))}</p>'
                   + tabla(['Institution', 'Founded', 'Papers (5 years)', 'Main research field', 'Programmes'], filas)
                   + '<p class="sub">Sources: OpenAlex (research, CC0), Wikidata (founding year, CC0) and the official course register of each country. Papers are rounded down.</p></section>')
    out.append(en_programas(G, u, pais, nomp))
    # vivir en la ciudad
    iso = G['PAISES'][pais][0]
    x = ciu_info(G, iso, cid)
    perto = cercanas(G, pais, cid)
    fr2 = []
    if x.get('txt_en'): fr2.append(x['txt_en'].replace('\n', ' ').strip())
    if x.get('pop') and not x.get('txt_en'): fr2.append(f'{cid_en} has about {ap(x["pop"], "en")} inhabitants.')
    if misma and len(misma) >= 2: fr2.append(f'AURZANE lists {len(misma)} higher education institutions in {cid_en}.')
    if perto: fr2.append('Nearby cities with institutions on AURZANE: ' + lista_y([f'{c} ({num(d, "en")} km, {n} institution{"s" if n != 1 else ""})' for c, d, n in perto], 'en') + '.')
    if fr2 and cid:
        dl = [('City', cid_en)] + ([('Region', reg)] if reg else []) + ([('Population', ap(x['pop'], 'en'))] if x.get('pop') else []) + ([('Elevation', f'{f(x["alt"])} m')] if x.get('alt') is not None else [])
        mapa = (f'<a class="btn btn-luz" href="https://www.openstreetmap.org/?mlat={x["lat"]}&amp;mlon={x["lon"]}#map=12/{x["lat"]}/{x["lon"]}" target="_blank" rel="noopener">See {E(cid_en)} on the map</a>' if x.get('lat') else '')
        wk = (f'summary from English Wikipedia (<a href="https://en.wikipedia.org/wiki/{urllib.parse.quote(x["wiki_en"].replace(" ", "_"))}" target="_blank" rel="noopener">{E(x["wiki_en"])}</a>, CC BY-SA 4.0), ' if x.get('txt_en') and x.get('wiki_en') else '')
        out.append(f'<section class="card vivir-en ctx" id="living"><h2>Studying and living in {E(cid_en)}</h2>{foto_ciudad(G, u, "en", cid_en)}<p>{E(" ".join(fr2))}</p>'
                   + '<dl class="datos">' + ''.join(f'<dt>{E(a)}</dt><dd>{E(b)}</dd>' for a, b in dl if b) + '</dl>'
                   + (f'<p class="pasos">{mapa}</p>' if mapa else '') + f'<p class="sub">Sources: {wk}Wikidata (population and elevation, CC0).</p></section>')
    return ''.join(out)


# =====================================================================================================================
# Estados Unidos en inglés (College Scorecard)
# =====================================================================================================================
def _neto(d):
    return d.get('precio_neto_pub') if d.get('control') == 1 else d.get('precio_neto_priv')


def _usd(x): return f'${int(round(x)):,}'


def _pc(x): return f'{round(x * 100)}%'


US_METRICAS = [   # (clave, función, nombre, mejor si es alto)
    ('neto', _neto, 'average net price', False),
    ('admision', lambda d: d.get('admision'), 'acceptance rate', None),
    ('graduacion', lambda d: d.get('graduacion_6') if d.get('graduacion_6') is not None else d.get('graduacion_l4'), 'completion rate', True),
    ('salario', lambda d: d.get('salario_10') if d.get('salario_10') is not None else d.get('salario_6'), 'earnings', True),
    ('deuda', lambda d: d.get('deuda_mediana'), 'median debt', False),
]


def us_comparar(u, d, est, lista, url_de):
    """Ficha de EE. UU.: dónde queda frente a las demás del mismo estado, con las más parecidas nombradas, y una tabla de
    instituciones parecidas (mismo tipo y mismo título principal) del estado."""
    if not est or len(lista) < 2: return ''
    fr = []; nom = u['nombre']
    for k, fn, nombre, alto in US_METRICAS:
        v = fn(d)
        if v is None: continue
        otros = [(fn(dv), uv) for uv, dv in lista if uv is not u and fn(dv) is not None]
        if len(otros) < 4: continue
        menos = sum(1 for x, _ in otros if x < v); N = len(otros) + 1
        cerca = sorted(otros, key=lambda z: (abs(z[0] - v), z[1]['nombre']))[:2]
        fmtv = _usd if k in ('neto', 'salario', 'deuda') else _pc
        nombres = lista_y([f'{uv["nombre"]} ({fmtv(x)})' for x, uv in cerca], 'en')
        p_ = round(menos / (N - 1) * 100)
        if k == 'neto':
            fr.append(f'Its average net price, {fmtv(v)} a year, is lower than at {100 - p_}% of the {N - 1} other colleges in {est} with data; colleges with a similar net price are {nombres}.' if p_ <= 50 else
                      f'Its average net price, {fmtv(v)} a year, is higher than at {p_}% of the {N - 1} other colleges in {est} with data; at a similar price you also find {nombres}.')
        elif k == 'admision':
            fr.append(f'With an acceptance rate of {fmtv(v)}, it is more selective than {100 - p_}% of the colleges in {est} that report admissions, close to {nombres}.' if p_ < 50 else
                      f'It accepts {fmtv(v)} of applicants, a higher rate than {p_}% of the colleges in {est} that report admissions, similar to {nombres}.')
        elif k == 'graduacion':
            fr.append(f'Its completion rate ({fmtv(v)}) beats {p_}% of the colleges in {est} with this figure; {nombres} are the closest.')
        elif k == 'salario':
            fr.append(f'Former students earn a median {fmtv(v)} a year, more than at {p_}% of the colleges in {est} with earnings data; the nearest figures are at {nombres}.' if p_ >= 50 else
                      f'Former students earn a median {fmtv(v)} a year, less than at {100 - p_}% of the colleges in {est} with earnings data; the nearest figures are at {nombres}.')
        elif k == 'deuda':
            fr.append(f'Graduates leave with a median federal debt of {fmtv(v)}, less than at {100 - p_}% of the colleges in {est}; {nombres} have similar debt levels.' if p_ <= 50 else
                      f'Graduates leave with a median federal debt of {fmtv(v)}, more than at {p_}% of the colleges in {est}; {nombres} have similar debt levels.')
    pares = [(uv, dv) for uv, dv in lista if uv is not u and dv.get('control') == d.get('control') and dv.get('grado_pred') == d.get('grado_pred')]
    if len(pares) < 3: pares = [(uv, dv) for uv, dv in lista if uv is not u and dv.get('control') == d.get('control')]
    tam = (d.get('estudiantes_grado') or 0) + (d.get('estudiantes_posgrado') or 0)
    pares = sorted(pares, key=lambda z: (abs((z[1].get('estudiantes_grado') or 0) + (z[1].get('estudiantes_posgrado') or 0) - tam), z[0]['nombre']))[:7]
    if not fr and not pares: return ''
    if not fr:   # sin cifras comparables: al menos con quién se parece en su estado (mismo tipo, tamaño más cercano)
        tipo = {1: 'public', 2: 'private nonprofit', 3: 'private for-profit'}.get(d.get('control'), '')
        fr.append(f'{nom} reports few comparable figures to the College Scorecard, so here are the {tipo + " " if tipo else ""}colleges in {est} closest to it in size: '
                  + lista_y([f'{uv["nombre"]} in {uv.get("ciudad") or est}' for uv, _ in pares[:3]], 'en') + '.')
    filas = []
    for uv, dv in [(u, d)] + pares:
        g = dv.get('graduacion_6') if dv.get('graduacion_6') is not None else dv.get('graduacion_l4'); s = dv.get('salario_10') if dv.get('salario_10') is not None else dv.get('salario_6')
        filas.append(([f'<b>{E(uv["nombre"])}</b>' if uv is u else f'<a href="{url_de(uv)}">{E(uv["nombre"])}</a>', E(uv.get('ciudad') or ''),
                       f'{int(dv["estudiantes_grado"]):,}' if dv.get('estudiantes_grado') else (f'{int(dv["estudiantes_posgrado"]):,} (graduate)' if dv.get('estudiantes_posgrado') else '–'), _pc(dv['admision']) if dv.get('admision') is not None else '–',
                       _usd(_neto(dv)) if _neto(dv) is not None else '–', _pc(g) if g is not None else '–', _usd(s) if s is not None else '–'], uv is u))
    return (f'<section class="card ctx" id="compared"><h2>How {E(nom)} compares in {E(est)}</h2><p>{E(" ".join(fr))}</p>'
            + (f'<h3>Similar colleges in {E(est)}</h3>' + tabla(['College', 'City', 'Students', 'Acceptance', 'Net price', 'Completion', 'Earnings'], filas) if pares else '')
            + '<p class="sub">Same type of institution and same main kind of degree, closest in size. Source: College Scorecard, U.S. Department of Education.</p></section>')


LV_EN = {1: 'undergraduate certificate', 2: 'associate degree', 3: "bachelor's degree", 4: 'post-baccalaureate certificate', 5: "master's degree",
         6: 'doctorate', 7: 'professional doctorate', 8: 'graduate certificate'}


def _us_idx(G, todos, detalle):
    if '_CTX_USP' in G: return G['_CTX_USP']
    idx = collections.defaultdict(list)
    for uv, dv, ev in todos:
        for t_, lv, aw, gan in detalle(G, dv):
            idx[(t_, lv)].append((aw or 0, gan[1] if gan else None, uv, ev))
    G['_CTX_USP'] = idx
    return idx


def us_programas(G, u, d, est, todos, detalle, url_de):
    """Cada programa de la ficha frente al país y al estado: cuántas instituciones dan ese mismo título, cuántos títulos
    al año es lo normal, lo que se gana después frente a la mediana del país y quién más lo ofrece en su estado."""
    det = [x for x in detalle(G, d) if x[2] or x[3]]
    if not det: return ''
    idx = _us_idx(G, todos, detalle)
    det = sorted(det, key=lambda x: -(x[2] or 0))[:8]
    lis = []
    for t_, lv, aw, gan in det:
        L = [z for z in idx.get((t_, lv), []) if z[2]['slug'] != u['slug']]
        nivel = LV_EN.get(lv, 'program')
        t = f'{t_} ({nivel})' + (f': {aw:,} awarded here in the latest year.' if aw else '.')
        es_ = [z for z in L if z[3] == est]
        top = sorted(es_, key=lambda z: (-z[0], z[2]['nombre']))[:2]
        en_est = ((f'in {est} it is also offered by {lista_y([z[2]["nombre"] for z in top], "en")}' + (f' and {len(es_) - 2} more' if len(es_) > 2 else '')) if es_ else
                  f'no other college in {est} on AURZANE awards it') if est else ''
        if len(L) >= 4:
            m = mediana([z[0] for z in L if z[0]] or [0])
            t += f' Across the US, {len(L) + 1:,} institutions award it, with a median of {round(m):,} a year' + (' (this is one of the larger programs)' if aw and aw > m * 1.5 else ' (this one is smaller than most)' if aw and aw < m * 0.6 else '') + (f'; {en_est}.' if en_est else '.')
        elif en_est: t += ' ' + en_est[:1].upper() + en_est[1:] + '.'
        if gan:
            ys = [z[1] for z in L if z[1]]
            if len(ys) >= 4:
                m = mediana(ys)
                t += f' Graduates of this {t_} {nivel} at {u["nombre"]} earn a median {_usd(gan[1])} a year {gan[0]} year{"s" if gan[0] != 1 else ""} after finishing, ' + ('above' if gan[1] > m * 1.05 else 'below' if gan[1] < m * 0.95 else 'close to') + f' the national median of {_usd(m)}.'
        lis.append(f'<li>{E(t)}</li>')
    return (f'<section class="card ctx" id="programs-compared"><h2>Programs at {E(u["nombre"])} compared</h2>'
            f'<details class="grupo-des" open><summary>{len(lis)} program{"s" if len(lis) != 1 else ""} with official figures</summary><ul class="ctx-l">{"".join(lis)}</ul></details>'
            '<p class="sub">Awards in the latest year and median earnings of graduates. Source: College Scorecard, field of study data, U.S. Department of Education.</p></section>')


def us_programas_lugar(G, lista, donde, detalle):
    """Página de ciudad o estado: los programas que más títulos dan entre todas sus instituciones, y dónde."""
    tot = collections.defaultdict(lambda: [0, []])
    for u, d in lista:
        for t_, lv, aw, gan in detalle(G, d):
            if aw: tot[(t_, lv)][0] += aw; tot[(t_, lv)][1].append((aw, u['nombre'], gan[1] if gan else None))
    top = sorted(tot.items(), key=lambda z: -z[1][0])[:10]
    if len(top) < 3: return ''
    lis = []
    for (t_, lv), (n, l) in top:
        l = sorted(l, key=lambda z: -z[0])
        t = f'{t_} ({LV_EN.get(lv, "program")}): {n:,} awarded a year in {donde}'
        t += (f', most of them at {l[0][1]} ({l[0][0]:,})' if len(l) > 1 else f', all at {l[0][1]}') + '.'
        ys = [z[2] for z in l if z[2]]
        if ys: t += f' Graduates earn a median {_usd(ys[0])} a year.' if len(ys) == 1 else f' Median earnings go from {_usd(min(ys))} to {_usd(max(ys))} a year depending on the college.'
        lis.append(f'<li>{E(t)}</li>')
    return (f'<section class="bloque-us ctx"><h2>Most awarded programs in {E(donde)}</h2><ul class="ctx-l">{"".join(lis)}</ul>'
            '<p class="sub">Degrees and certificates awarded in the latest year, adding up all colleges. Source: College Scorecard, field of study data.</p></section>')


def us_lugar(lista, donde, ciudad=True, G=None, detalle=None):
    """Página de ciudad o estado de EE. UU.: cada institución en una frase con sus cifras, y cuál destaca en qué."""
    if not lista: return ''
    tipo = {1: 'public', 2: 'private nonprofit', 3: 'private for-profit'}
    def gr(d): return d.get('graduacion_6') if d.get('graduacion_6') is not None else d.get('graduacion_l4')
    def sal(d): return d.get('salario_10') if d.get('salario_10') is not None else d.get('salario_6')
    lis = []
    for u, d in lista[:40]:
        p = [tipo.get(d.get('control'), '')] + ([f'{int(d["estudiantes_grado"]):,} undergraduates'] if d.get('estudiantes_grado') else [])
        t = f'{u["nombre"]} ({", ".join(x for x in p if x)})'
        bits = []
        if d.get('admision') is not None: bits.append(f'admits {_pc(d["admision"])} of applicants')
        if _neto(d) is not None: bits.append(f'has an average net price of {_usd(_neto(d))} a year')
        if gr(d) is not None: bits.append(f'sees {_pc(gr(d))} of students complete their program')
        if d.get('matricula_fuera') is not None: bits.append(f'publishes an out-of-state tuition of {_usd(d["matricula_fuera"])}')
        if d.get('permanencia') is not None: bits.append(f'keeps {_pc(d["permanencia"])} of first-year students into the second year')
        if sal(d) is not None: bits.append(f'its former students earn a median {_usd(sal(d))}')
        if d.get('deuda_mediana') is not None: bits.append(f'graduates owe a median {_usd(d["deuda_mediana"])} in federal loans')
        if G is not None and detalle:
            dt = [x for x in detalle(G, d) if x[2]]
            if dt:
                t0 = max(dt, key=lambda x: x[2]); bits.append(f'its most awarded program is {t0[0]} ({LV_EN.get(t0[1], "program")}, {t0[2]:,} a year)')
        if not bits: continue
        lis.append(f'<li><b>{E(t)}</b>: {E(lista_y(bits, "en"))}.</li>')
    fr = []
    def mejor(fn, alto, frase):
        xs = [(fn(d), u) for u, d in lista if fn(d) is not None]
        if len(xs) < 2: return
        v, u = (max if alto else min)(xs, key=lambda z: z[0])
        fr.append(frase.format(n=u['nombre'], v=v))
    mejor(_neto, False, 'The most affordable after grants is {n}.')
    mejor(gr, True, 'The best completion rate is at {n}.')
    mejor(sal, True, 'Former students of {n} report the highest earnings.')
    mejor(lambda d: d.get('admision'), False, 'The most selective is {n}.')
    mejor(lambda d: d.get('estudiantes_grado'), True, 'The largest by undergraduate enrollment is {n}.')
    if not lis: return ''
    return (f'<section class="bloque-us ctx"><h2>Each college in {E(donde)} at a glance</h2>' + (f'<p>{E(" ".join(fr))}</p>' if fr else '')
            + f'<details class="grupo-des"{" open" if len(lis) <= 12 else ""}><summary>{len(lis)} colleges with official figures</summary><ul class="ctx-l">{"".join(lis)}</ul></details>'
            '<p class="sub">Completion: share of students who finish within 150% of the normal time. Earnings: median, 10 years after starting (or 6 if that is all there is). Source: College Scorecard.</p></section>')


# =====================================================================================================================
# Páginas de ciudad en español
# =====================================================================================================================
FUENTE_ES = {'br': 'el Censo de la Educación Superior de Brasil', 'gb': 'HESA', 'es': 'el SIIU', 'fr': 'SISE', 'nl': 'DUO', 'it': 'USTAT', 'mx': 'ANUIES', 'co': 'el SNIES',
             'cl': 'el Ministerio de Educación de Chile', 'eter': 'ETER', 'ar': 'la SPU', 'pe': 'SUNEDU', 'ec': 'la SENESCYT', 'us': 'el College Scorecard'}


def _rank_pais(G, p):
    k = ('_CTX_RKP', p)
    if k not in G:
        l = sorted(((pubs5(invest(G, v)), v['slug']) for v in G['por_pais'].get(p, []) if invest(G, v)), reverse=True)
        l = [z for z in l if z[0]]
        G[k] = {sl: (i + 1, len(l)) for i, (_, sl) in enumerate(l)}
    return G[k]


def ciudad_es(G, p, c, us):
    """Párrafos propios de una página de ciudad: cada institución con sus datos y las ciudades con universidades más cercanas.
    Solo prosa (sin listas ni tablas): la página ya tiene la lista de instituciones."""
    fmt = G['fmt']
    ps = _perfiles_es(G, p, us)
    perto = cercanas(G, p, c, 5) if c else []
    if c and not perto:   # nada a menos de 150 km: la ciudad con más instituciones del país, esté donde esté
        co = _coords_pais(G, p)
        if c in co:
            top = max(((v[2], cc) for cc, v in co.items() if cc != c), default=None)
            if top: perto = [(top[1], round(km(co[c], co[top[1]])), top[0])]
    if perto:
        pr = [f'{cc} a {fmt(d)} km ({n} {"institución" if n == 1 else "instituciones"})' for cc, d, n in perto]
        ps.append(f'Si buscas más opciones cerca de {c}, las ciudades con universidades más próximas en NEXUS son ' + lista_y(pr) + '.')
    co = _coords_pais(G, p)
    if c in co and perto:
        top = max(((v[2], cc) for cc, v in co.items() if cc != c), default=None)
        if top and top[1] not in [z[0] for z in perto]:
            ps.append(f'{c} queda a {fmt(round(km(co[c], co[top[1]])))} km en línea recta de {top[1]}, la ciudad de {p} con más instituciones en NEXUS ({top[0]}).')
    if perto: pass
    elif c:   # sin coordenadas: las ciudades de su misma región
        reg = collections.Counter(u.get('region') for u in us if u.get('region')).most_common(1)
        if reg:
            r = reg[0][0]
            otras = collections.Counter(v['ciudad'] for v in G['por_pais'].get(p, []) if v.get('region') == r and v.get('ciudad') and v['ciudad'] != c)
            if otras:
                perto = [(cc, 0, n) for cc, n in otras.most_common(5)]
                ps.append(f'En la misma región que {c} ({r}) hay universidades en NEXUS en ' + lista_y([f'{cc} ({n})' for cc, n in otras.most_common(5)]) + (f' y {len(otras) - 5} ciudades más.' if len(otras) > 5 else '.'))
    if not ps: return ''
    enl = ''
    if perto:
        enl = '<p class="sub">Ver también: ' + ' · '.join(f'<a href="{G["BASE"]}{G["PSLUG"][p]}/ciudad/{G["slug"](cc)}/" style="text-decoration:none;font-weight:600">Universidades en {E(cc)}</a>'
                                                       for cc, _, n in perto if n >= 2) + '</p>'
        if enl == '<p class="sub">Ver también: </p>': enl = ''
    return (f'<section class="card ctx" style="margin-top:28px"><h2>Las instituciones de {E(c)}, una a una</h2>' + ''.join(f'<p>{E(x)}</p>' for x in ps) + enl
            + '<p class="sub">Datos de cada institución: cifras oficiales de estudiantes, oferta oficial, Wikidata (año de fundación) y OpenAlex (investigación). Distancias en línea recta.</p></section>')


def pais_es(G, p, us):
    """Países con pocas instituciones (hasta 30): cada una en un párrafo con sus datos y cómo se reparten por ciudades."""
    if not us or len(us) > 30: return ''
    ps = _perfiles_es(G, p, us)
    ciu = collections.Counter(u['ciudad'] for u in us if u.get('ciudad'))
    if len(ciu) >= 2:
        ps.append(f'Las {len(us)} instituciones de {p} en NEXUS están en {len(ciu)} ciudades: ' + lista_y([f'{c} ({n})' for c, n in ciu.most_common(8)]) + ('…' if len(ciu) > 8 else '') + '.')
    elif len(ciu) == 1:
        c = next(iter(ciu)); ps.append(f'Todas las instituciones de {p} en NEXUS están en {c}.')
    if not ps: return ''
    return (f'<section class="card ctx" style="margin-top:24px"><h2>Las instituciones de {E(p)}, una a una</h2>' + ''.join(f'<p>{E(x)}</p>' for x in ps)
            + '<p class="sub">Datos de cada institución: cifras oficiales de estudiantes, oferta oficial, Wikidata (año de fundación) y OpenAlex (investigación).</p></section>')


def _perfiles_es(G, p, us):
    fmt = G['fmt']; ps = []
    for u in sorted(us, key=lambda u: (-(estudiantes(G, u)[0]), -(u['n'] or 0)))[:8]:
        b = []
        tipo = (u.get('tipo_txt') or u.get('tipo') or '').lower()
        clase = (u.get('tipo_ies') or 'institución').lower()
        fu = fundacion(G, u)
        if not clase.endswith(("a", "ón", "d")): tipo = tipo.replace('pública', 'público').replace('privada', 'privado')
        s = f'{u["nombre"]} es {"una" if clase.endswith(("a", "ón", "d")) else "un"} {clase}' + (f' {tipo}' if tipo else '') + (f' fundada en {fu}' if fu and clase.endswith(("a", "ón", "d")) else f' fundado en {fu}' if fu else '')
        est, fe = estudiantes(G, u)
        if est: b.append(f'tiene {G["mas"](est)} estudiantes según {FUENTE_ES.get(fe, "sus cifras oficiales")}')
        if u['n']:
            amb = collections.Counter(G['ambito'](x) for x in u['carreras'] or []); amb.pop('Otras áreas', None)
            if amb:
                a0, v0 = amb.most_common(1)[0]
                b.append(f'su oferta en NEXUS reúne {G["oferta"](u)}, sobre todo de {a0.lower()} ({fmt(v0)})')
            else: b.append(f'su oferta en NEXUS reúne {G["oferta"](u)}')
        x = invest(G, u); inv = ''
        corto = u['extra'].get('acronimo') or u['nombre']
        if x:
            c0, v0 = x['campos'][0]; t5 = pubs5(x)
            inv = f'En investigación, {corto} publica sobre todo de {c0.lower()} ({v0} % de sus trabajos' + (f', {G["mas"](t5)} en cinco años)' if t5 else ')')
            ls = list(x.get('lineas') or [])[:3]
            if len(ls) >= 2: inv += f', con temas como {lista_y([l_.lower() if not l_[:2].isupper() else l_ for l_ in ls])}'
            anos = sorted(x.get('anos') or [])
            if len(anos) >= 3 and anos[0][1] >= 10:
                a0, a1 = anos[0], anos[-1]; cb = round((a1[1] - a0[1]) / a0[1] * 100)
                if cb >= 15: inv += f'; su producción ha pasado de {fmt(a0[1])} trabajos en {a0[0]} a {fmt(a1[1])} en {a1[0]}'
                elif cb <= -15: inv += f'; publica menos que hace unos años ({fmt(a0[1])} trabajos en {a0[0]} y {fmt(a1[1])} en {a1[0]})'
            rk = _rank_pais(G, p).get(u['slug'])
            if rk and t5 and rk[1] >= 5: inv += f', y es la {rk[0]}.ª de las {fmt(rk[1])} instituciones de {p} con datos de investigación'
            inv += '.'
        if not b and not fu and not inv: continue
        ps.append(s + ('; ' + '; '.join(b) if b else '') + '.' + (' ' + inv if inv else ''))
    return ps


# =====================================================================================================================
# Notas de corte
# =====================================================================================================================
def nc_extra(G, k, nombre, lst, filas_todas, MED_G, NOM_G):
    """Cada universidad de la lista: su nota frente a sus demás grados y otras carreras de la misma área con nota más baja
    en su provincia (por si no llega la nota)."""
    fmt_nota = G['fmt_nota']; ambito = G['ambito']
    if '_CTX_NC' not in G:
        por_u = collections.defaultdict(list); por_prov = collections.defaultdict(list)
        for f in filas_todas:
            n = G['limpiar_titulo'](f['titulo'])
            a = ambito({'n': n})
            por_u[f['cod_univ']].append((f['nota'], n, a))
            por_prov[f.get('provincia') or ''].append((f['nota'], n, a, f['universidad']))
        G['_CTX_NC'] = (por_u, por_prov)
    por_u, por_prov = G['_CTX_NC']
    amb = ambito({'n': nombre.replace('Doble grado: ', '')})
    nb = G['doble_corto'](nombre)
    lis = []
    for f in lst:
        todas = sorted(por_u.get(f['cod_univ']) or [], key=lambda z: -z[0])
        t = f'{f["universidad"]} ({f.get("centro") or ""}{", " if f.get("centro") else ""}{f.get("provincia") or ""}): {fmt_nota(f["nota"])}.'
        if len(todas) >= 5:
            pos = 1 + sum(1 for z in todas if z[0] > f['nota'])
            m = mediana([z[0] for z in todas])
            t = t[:-1] + f', la {pos}.ª nota más alta de sus {len(todas)} grados con nota de corte (mediana de sus grados: {fmt_nota(round(m, 2))}).'
        misma = [z for z in todas if z[2] == amb and G['slug'](z[1]) != k and z[1] != nombre]
        misma = sorted({z[1]: z for z in misma}.values(), key=lambda z: -z[0])[:5]
        if misma: t += f' Otras carreras de {amb.lower()} en la {f["universidad"]}: ' + ', '.join(f'{z[1]} ({fmt_nota(z[0])})' for z in misma) + '.' if f['universidad'].lower().startswith('universidad') else f' Otras carreras de {amb.lower()} en {f["universidad"]}: ' + ', '.join(f'{z[1]} ({fmt_nota(z[0])})' for z in misma) + '.'
        lis.append(f'<li>{E(t)}</li>')
    alt = []
    for prov in sorted({f.get('provincia') for f in lst if f.get('provincia')}):
        nmin = min(f['nota'] for f in lst if f.get('provincia') == prov)
        cand = [z for z in por_prov.get(prov, []) if z[2] == amb and z[0] < nmin - 0.5 and z[1] != nombre and G['slug'](z[1]) != k]
        if not cand: continue
        cand = sorted({z[1]: z for z in cand}.values(), key=lambda z: -z[0])[:3]
        alt.append(f'En {prov}, si no llegas a {fmt_nota(nmin)}: ' + ' o '.join(f'{z[1]} en {z[3]} ({fmt_nota(z[0])})' for z in cand) + '.')
    if not lis: return ''
    priv = []
    if not nombre.startswith('Doble grado'):
        kn = G_norm(re.sub(r'^Grado en |^Grado de ', '', nombre))
        for v in G['por_pais'].get('España', []):
            if v.get('tipo') != 'Privada': continue
            for cc in v.get('carreras') or []:
                if G_norm(re.sub(r'^Grado en |^Grado de ', '', G['limpiar_titulo'](cc.get('n') or ''))) == kn:
                    priv.append(f'{v["nombre"]}' + (f' ({v["ciudad"]})' if v.get('ciudad') else '') + (f': {", ".join(x.lower() for x in cc.get("mod") or [])}' if cc.get('mod') else '')); break
    privh = (f'<h3 style="margin-top:18px">También en universidades privadas (sin nota de corte publicada)</h3><ul class="ctx-l">{"".join(f"<li>{E(x)}</li>" for x in sorted(priv)[:15])}</ul>'
             + (f'<p class="sub">Y {len(priv) - 15} más.</p>' if len(priv) > 15 else '') + '<p class="sub">Grados con el mismo nombre en el Registro de Universidades, Centros y Títulos (RUCT). Las privadas admiten con sus propias pruebas o con la nota de acceso.</p>') if priv else ''
    # carreras con nombre parecido (comparten una palabra clave): para quien busca algo cercano con otra nota
    clave_ = [w for w in re.findall(r'[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{6,}', nb.replace('Doble grado', '')) if w.lower() not in ('educación', 'ciencias', 'estudios', 'ingeniería', 'gestión', 'administración', 'tecnologías', 'grado')]
    rel = ''
    if clave_:
        cand = [(kk, NOM_G[kk]) for kk in MED_G if kk != k and any(w.lower() in NOM_G[kk].lower() for w in clave_)]
        cand = sorted(cand, key=lambda z: abs(MED_G[z[0]] - MED_G.get(k, 0)))[:6]
        if cand:
            rel = (f'<h3 style="margin-top:18px">Carreras con nombre parecido</h3><ul class="cercanas">' + ''.join(
                f'<li><a href="{G["BASE"]}notas-de-corte/{kk}/">{E(G["doble_corto"](nn))}</a><small>Mediana de {fmt_nota(MED_G[kk])}, frente a {fmt_nota(MED_G.get(k, 0))} de {E(nb)}</small></li>' for kk, nn in cand) + '</ul>')
    return (f'<section class="card ctx" style="margin-top:24px"><h2>{E(nb)} en cada universidad</h2>'
            f'<details class="grupo-des"{" open" if len(lis) <= 8 else ""}><summary>Su nota frente al resto de grados de cada universidad ({len(lis)})</summary><ul class="ctx-l">{"".join(lis)}</ul></details>'
            + (f'<h3 style="margin-top:18px">Alternativas de {E(amb.lower())} con nota más baja en la misma provincia</h3><ul class="ctx-l">{"".join(f"<li>{E(a_)}</li>" for a_ in alt[:10])}</ul>' if alt else '')
            + rel + privh
            + '<p class="sub">Calculado por AURZANE con todas las notas de corte oficiales del curso (QEDU, Ministerio de Ciencia, Innovación y Universidades).</p></section>')


# =====================================================================================================================
# «Study in Spain»: páginas de ciudad en inglés
# =====================================================================================================================
AMB_EN = {'Salud y bienestar': 'health', 'Educación': 'education', 'Ingeniería, industria y construcción': 'engineering and construction',
          'Informática y telecomunicaciones': 'computing and telecommunications', 'Empresa, economía y derecho': 'business, economics and law',
          'Ciencias naturales y matemáticas': 'natural sciences and mathematics', 'Ciencias sociales y comunicación': 'social sciences and communication',
          'Artes y humanidades': 'arts and humanities', 'Agro, veterinaria y medio natural': 'agriculture, veterinary science and the environment',
          'Servicios: turismo, deporte y seguridad': 'tourism, sport and security'}


def _nc_univ(G):
    if '_CTX_NCU' in G: return G['_CTX_NCU']
    d = collections.defaultdict(list)
    for f in (G.get('NC') or {}).get('filas') or []:
        if f.get('nota'): d[f.get('cod_univ')].append((f['nota'], G['limpiar_titulo'](f['titulo'])))
    G['_CTX_NCU'] = d
    return d


def ciudad_en_es(G, c, ce, lista, url_en, ciudad_en):
    """Cada universidad de una ciudad española, en inglés: fundación, estudiantes (SIIU), grados por área, notas de corte e
    investigación; y las ciudades universitarias más cercanas."""
    import intl as _I
    campo = lambda x: (_I.CAMPO.get(x) or (x, x))[0].lower()
    NCU = _nc_univ(G); ps = []
    for u in lista[:10]:
        nom = u['nombre']; corto = u['extra'].get('acronimo') or nom
        tipo = 'public' if u['tipo'] == 'Pública' else 'private'
        fu = fundacion(G, u); est, fe = estudiantes(G, u)
        s = f'{nom} is a {tipo} university' + (f' founded in {fu}' if fu else '') + (' that teaches online' if u['extra'].get('en_linea') else '')
        b = []
        if est: b.append(f'it has {ap(est, "en")} students according to {"the Spanish Ministry of Universities (SIIU)" if fe == "es" else "ETER" if fe == "eter" else "official figures"}')
        if u['n']:
            amb = collections.Counter(G['ambito'](x) for x in u['carreras'] or []); amb.pop('Otras áreas', None)
            b.append(f'it offers {u["n"]:,} official degree programmes' + (f', mostly in {AMB_EN.get(amb.most_common(1)[0][0], amb.most_common(1)[0][0].lower())} ({amb.most_common(1)[0][1]})' if amb else ''))
        notas = sorted(NCU.get(u['extra'].get('cod')) or [], reverse=True)
        t2 = ''
        if len(notas) >= 3:
            t2 = (f' At {corto}, the most demanding degree to get into is {notas[0][1]} (cut-off mark {dec(notas[0][0], "en", 2)} out of 14), and the median cut-off across its {len(notas)} degrees with a mark is '
                  f'{dec(mediana([z[0] for z in notas]), "en", 2)}; ' + (f'{sum(1 for z in notas if z[0] <= 5)} of them admitted anyone who passed the entrance exam.' if any(z[0] <= 5 for z in notas) else 'none of them had places left for anyone who just passed the exam.'))
        x = invest(G, u); t3 = ''
        if x:
            c0, v0 = x['campos'][0]; t5 = pubs5(x)
            t3 = f' In research, {corto} publishes mainly in {campo(c0)} ({v0}% of its papers' + (f', {ap(t5, "en")} in five years).' if t5 else ').')
        ps.append(s + ('; ' + '; '.join(b) if b else '') + '.' + t2 + t3)
    perto = cercanas(G, 'España', c, 5)
    if perto: ps.append(f'Other university cities near {ce}: ' + lista_y([f'{ciudad_en(cc)} ({d:,} km, {n} institution{"s" if n != 1 else ""})' for cc, d, n in perto], 'en') + '.')
    if not ps: return ''
    return (f'<section class="card ctx" style="margin-top:28px"><h2>The universities of {E(ce)}, one by one</h2>' + ''.join(f'<p>{E(p_)}</p>' for p_ in ps)
            + '<p class="sub">Sources: official registry of Spanish universities (RUCT), SIIU student figures, cut-off marks of the Spanish Ministry of Science, Innovation and Universities (QEDU), Wikidata and OpenAlex. Straight-line distances.</p></section>')


def ciudades_en_indice(G, hechas_info):
    """Índice «Study in Spain by city»: una fila por ciudad con sus cifras."""
    if not hechas_info: return ''
    filas = []
    for ce, cs, lista, x in hechas_info:
        npub = sum(1 for u in lista if u['tipo'] == 'Pública'); ng = sum(u['n'] or 0 for u in lista)
        big = max(lista, key=lambda u: estudiantes(G, u)[0])
        filas.append(([f'<a href="{cs}/">{E(ce)}</a>', str(len(lista)), str(npub), ap(ng, 'en') if ng else '–', ap(x['pop'], 'en') if x.get('pop') else '–',
                       E(big['nombre']) if estudiantes(G, big)[0] else '–'], False))
    lis = []
    for ce, cs, lista, x in hechas_info:
        npub = sum(1 for u in lista if u['tipo'] == 'Pública'); big = max(lista, key=lambda u: estudiantes(G, u)[0]); eb = estudiantes(G, big)[0]
        lis.append(f'{ce} has {len(lista)} universities ({npub} public)' + (f'; the largest is {big["nombre"]}, with {ap(eb, "en")} students.' if eb else '.'))
    return (f'<section class="card ctx" style="margin-top:28px"><h2>Spanish university cities compared</h2><p>{E(" ".join(lis))}</p>'
            + tabla(['City', 'Universities', 'Public', 'Degrees', 'Population', 'Largest university'], filas)
            + '<p class="sub">Sources: RUCT (degrees), SIIU (students) and Wikidata (population). Figures rounded down.</p></section>')


# =====================================================================================================================
# Comparador: comparaciones ya hechas con datos reales (la página era solo un buscador vacío para Google)
# =====================================================================================================================
def comparar_populares(G, maximo=10):
    """Las dos instituciones más grandes (por estudiantes oficiales) de las ciudades con más universidades, lado a lado."""
    fmt = G['fmt']; pares = []
    ciu = collections.defaultdict(list)
    for p, us in G['por_pais'].items():
        for u in us:
            if u.get('ciudad') and estudiantes(G, u)[0] and u.get('estado') not in ('duplicada', 'cerrada'): ciu[(p, u['ciudad'])].append(u)
    PRIO = ['España', 'México', 'Colombia', 'Argentina', 'Chile', 'Perú', 'Ecuador', 'Brasil', 'Francia', 'Italia', 'Reino Unido', 'Estados Unidos', 'Alemania', 'Portugal']
    for k_ in list(ciu):   # fuera las universidades a distancia gigantes (no se comparan con una presencial)
        ciu[k_] = [u for u in ciu[k_] if estudiantes(G, u)[0] < 300000 and not u['extra'].get('en_linea')]
    orden = sorted(ciu.items(), key=lambda kv: (PRIO.index(kv[0][0]) if kv[0][0] in PRIO else 99, -len(kv[1]), -sum(estudiantes(G, u)[0] for u in kv[1])))
    vistos = set()
    for (p, c), us in orden:
        if len(us) < 2 or p in vistos or p not in PRIO: continue
        a, b = sorted(us, key=lambda u: -estudiantes(G, u)[0])[:2]
        pares.append((p, c, a, b)); vistos.add(p)
        if len(pares) >= maximo: break
    if not pares: return ''
    bloques = []
    for p, c, a, b in pares:
        fila = []
        def dato(u):
            x = invest(G, u)
            return {'est': estudiantes(G, u)[0], 'fund': fundacion(G, u), 'n': u['n'] or 0, 'pubs': pubs5(x), 'campo': x['campos'][0][0] if x else '', 'tipo': u.get('tipo_txt') or u.get('tipo') or ''}
        da, db = dato(a), dato(b)
        for nom, k, f_ in (('Tipo', 'tipo', str), ('Fundación', 'fund', lambda v: str(v) if v else '–'), ('Estudiantes (cifra oficial)', 'est', lambda v: G['aprox'](v) if v else '–'),
                           ('Carreras y programas en NEXUS', 'n', lambda v: G['aprox'](v) if v else '–'), ('Trabajos de investigación en cinco años', 'pubs', lambda v: G['aprox'](v) if v else '–'),
                           ('Área en la que más publica', 'campo', lambda v: v or '–')):
            if da[k] or db[k]: fila.append(([E(nom), E(f_(da[k]) or '–'), E(f_(db[k]) or '–')], False))
        fr = [f'En {c} ({p}), {a["nombre"]} tiene {G["mas"](da["est"])} estudiantes y {b["nombre"]}, {G["mas"](db["est"])}.']
        if da['fund'] and db['fund'] and da['fund'] != db['fund']:
            vieja, nueva = (a, b) if da['fund'] < db['fund'] else (b, a)
            fr.append(f'{vieja["nombre"]} es {abs(da["fund"] - db["fund"])} años más antigua que {nueva["nombre"]}.')
        if da['pubs'] and db['pubs']:
            mas_inv = a if da['pubs'] >= db['pubs'] else b
            fr.append(f'En investigación publica más {mas_inv["nombre"]}' + (f', sobre todo de {(da if mas_inv is a else db)["campo"].lower()}.' if (da if mas_inv is a else db)['campo'] else '.'))
        url = f'?u={G["PSLUG"][p]}/{a["slug"]},{G["PSLUG"][p]}/{b["slug"]}'
        bloques.append(f'<article class="card ctx" style="margin-top:18px"><h3 style="margin-top:0">{E(a["nombre"])} o {E(b["nombre"])}</h3><p>{E(" ".join(fr))}</p>'
                       + tabla(['Dato', a['nombre'], b['nombre']], fila)
                       + f'<p class="pasos"><a class="btn btn-claro" href="{E(url)}">Abrir esta comparación</a> <a class="btn btn-claro" href="{G["BASE"]}{G["PSLUG"][p]}/ciudad/{G["slug"](c)}/">Universidades en {E(c)}</a></p></article>')
    return (f'<section style="margin-top:30px"><h2>Comparaciones ya hechas: las dos más grandes de {len(pares)} ciudades universitarias</h2>'
            '<p class="sub">Una ciudad por país: la que tiene más instituciones con cifras oficiales y, en ella, las dos con más estudiantes.</p>'
            + ''.join(bloques) + '<p class="fuente">Fuentes: cifras oficiales de estudiantes de cada país y ETER, oferta oficial, Wikidata (fundación) y OpenAlex (investigación). Cifras redondeadas a la baja.</p></section>')
