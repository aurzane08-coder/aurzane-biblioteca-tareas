# -*- coding: utf-8 -*-
"""Perfil comparado de cada institución (23/12/2026, informe de calidad: fichas casi duplicadas en inglés y portugués).

Antes, la sección de investigación de cada ficha decía casi lo mismo en todas («That is well above the average of the 463
institutions in the United Kingdom with data, which is...»): solo cambiaba una cifra. Aquí cada ficha se compara con su país
Y con su ciudad usando sus propios datos, y dice lo que de verdad la distingue:
  - en qué área pesa más que casi todas las de su país (su puesto en ese área, no solo la media),
  - qué área importante en su país apenas trabaja,
  - su puesto por publicaciones en el país y en su ciudad (o que es la única de su ciudad con datos),
  - cuántas veces se cita cada trabajo frente a la mediana del país,
  - su tamaño frente a la institución típica (mediana) del país y su puesto en la ciudad,
  - su oferta frente a la mediana del país.
Solo con datos que ya tiene NEXUS (OpenAlex CC0, cifras oficiales, carreras). Las frases se eligen por los datos (no al azar) y,
cuando dos redacciones dicen lo mismo, por la propia institución, para que dos fichas parecidas no repitan la misma frase.
Cifras grandes redondeadas a la baja como en el resto de AURZANE."""
import collections, hashlib, statistics

_CACHE = {}


def _h(s, n):
    """Elección estable (misma ficha, misma frase en cada publicación)."""
    return int(hashlib.md5(str(s).encode()).hexdigest()[:6], 16) % n


def _abajo(n):
    return n if n < 100 else (n // 10 * 10 if n < 1000 else n // 1000 * 1000)


def num(n, lg):
    s = f'{int(n):,}'
    return s if lg == 'en' else s.replace(',', '.')


def ap(n, lg):
    """Cifra redondeada a la baja con «+» si se ha redondeado."""
    a = _abajo(int(n))
    return num(a, lg) + ('+' if a != int(n) else '')


def dec(x, lg):
    s = f'{x:.1f}'
    return s if lg == 'en' else s.replace('.', ',')


def ordn(k, lg):
    if lg == 'en': return f'{k}{"th" if 10 <= k % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(k % 10, "th")}'
    return f'{k}.ª' if lg == 'es' else f'{k}ª'


def _iid(G, u):
    r = G['rank_de'](u)
    return r[5] if r and len(r) > 5 else None


def contexto(G, pais):
    """Datos de todas las instituciones de un país (no solo las que tienen ficha en otro idioma) para comparar."""
    if pais in _CACHE: return _CACHE[pais]
    INV = G['INVEST']; vistos = set()
    inv = []            # (iid, slug, ciudad, publicaciones 5 años, {área: %}, citas por trabajo)
    for u in G['por_pais'].get(pais, []):
        iid = _iid(G, u); x = INV.get(iid) if iid else None
        if not x or not x.get('campos') or iid in vistos: continue
        vistos.add(iid)
        anos = x.get('anos') or []
        pubs = sum(a[1] for a in anos); cit = sum(a[2] for a in anos if len(a) > 2)
        inv.append((iid, u['slug'], u.get('ciudad') or '', pubs, dict(x['campos']), (cit / pubs) if pubs >= 20 else None))
    n = len(inv)
    media = collections.defaultdict(float)
    for z in inv:
        for c, v in z[4].items(): media[c] += v / n
    por_area = {c: sorted((z[4].get(c, 0) for z in inv), reverse=True) for c in media}
    vol = sorted(inv, key=lambda z: -z[3])
    pub_rank = {z[0]: k + 1 for k, z in enumerate(vol)}
    ciu = collections.defaultdict(list)
    for z in vol: ciu[z[2]].append(z[0])
    cpp = [z[5] for z in inv if z[5] is not None]
    progs = sorted(len(u.get('carreras') or []) for u in G['por_pais'].get(pais, []) if u.get('carreras'))
    ctx = {'n': n, 'media': dict(media), 'por_area': por_area, 'pub_rank': pub_rank, 'ciu': dict(ciu),
           'cpp_med': statistics.median(cpp) if len(cpp) >= 5 else None, 'prog_med': statistics.median(progs) if len(progs) >= 5 else None,
           'n_prog': len(progs)}
    _CACHE[pais] = ctx
    return ctx


# ---------------------------------------------------------------- textos
def frases_investigacion(G, u, campos_trad, lg, nomp, ciudad_txt):
    """campos_trad: [(nombre traducido, %, clave española)]. Devuelve frases propias de esta institución."""
    iid = _iid(G, u); ctx = contexto(G, u['pais'])
    x = G['INVEST'].get(iid) or {}
    n = ctx['n']; fr = []
    principal, peso, ces = campos_trad[0]
    pl = principal.lower()
    en, pt = lg == 'en', lg == 'pt'
    # 1. su área principal, con su puesto en el país en ese área
    if n >= 5:
        lst = ctx['por_area'].get(ces) or []
        k = 1 + sum(1 for v in lst if v > peso)
        m = round(ctx['media'].get(ces, 0))
        mas_que = round(sum(1 for v in lst if v < peso) / max(1, n) * 100)
        if k <= 10 and peso >= m + 5:
            fr.append([f'{peso}% of its papers are in {pl}: only {k - 1} of the {num(n, lg)} institutions in {nomp} with research data have a larger share (the national average is {m}%).' if k > 1 else
                       f'{peso}% of its papers are in {pl}, the largest share of all {num(n, lg)} institutions in {nomp} with research data (the national average is {m}%).',
                       f'{peso}% dos seus trabalhos são de {pl}: só {k - 1} das {num(n, lg)} instituições do {nomp} com dados de pesquisa têm uma fatia maior (a média nacional é {m}%).' if k > 1 else
                       f'{peso}% dos seus trabalhos são de {pl}, a maior fatia entre as {num(n, lg)} instituições do {nomp} com dados de pesquisa (a média nacional é {m}%).'][0 if en else 1])
        elif peso >= m + 5:
            fr.append([f'With {peso}% of its output in {pl}, it is more focused on that field than {mas_que}% of the institutions in {nomp}, where the average is {m}%.',
                       f'Com {peso}% da produção em {pl}, é mais focada nessa área do que {mas_que}% das instituições do {nomp}, onde a média é {m}%.'][0 if en else 1])
        elif peso <= m - 5:
            fr.append([f'Its largest field is {pl} ({peso}%), yet that is below the {m}% average for {nomp}: its work is spread across many areas.',
                       f'A sua maior área é {pl} ({peso}%), mas fica abaixo da média de {m}% do {nomp}: o trabalho se divide em muitas áreas.'][0 if en else 1])
        else:
            fr.append([f'{pl[:1].upper() + pl[1:]} leads its output with {peso}%, close to the {m}% typical of {nomp}.',
                       f'{pl[:1].upper() + pl[1:]} lidera a sua produção com {peso}%, perto dos {m}% habituais no {nomp}.'][0 if en else 1])
        # 2. la segunda área que más la distingue (por encima de la media), si no es la principal
        otras = sorted(((v - ctx['media'].get(c, 0), t, v, c) for t, v, c in campos_trad[1:]), reverse=True)
        if otras and otras[0][0] >= 4:
            d, t, v, c = otras[0]; mm = round(ctx['media'].get(c, 0))
            fr.append([f'{t} is another strength: {v}% here against {mm}% nationally.' if _h(u['slug'], 2) else f'It also stands out in {t.lower()}, with {v}% of its papers against a national {mm}%.',
                       f'{t} é outro ponto forte: {v}% aqui, contra {mm}% no país.' if _h(u['slug'], 2) else f'Também se destaca em {t.lower()}, com {v}% dos trabalhos contra {mm}% no país.'][0 if en else 1])
        # 3. área grande en el país que aquí casi no aparece
        tiene = {c for _, _, c in campos_trad}
        grandes = sorted(((v, c) for c, v in ctx['media'].items() if c not in tiene), reverse=True)
        if grandes and grandes[0][0] >= 12:
            mv, mc = grandes[0]; nombre = campo_nombre(G, mc, lg)
            fr.append([f'By contrast, {nombre.lower()}, the biggest field across {nomp} ({round(mv)}% on average), is not among its main areas.',
                       f'Já {nombre.lower()}, a maior área do país ({round(mv)}% em média), não está entre as suas principais.'][0 if en else 1])
    # 4. volumen: puesto en el país y en la ciudad
    pubs = sum(a[1] for a in x.get('anos') or [])
    pp = ctx['pub_rank'].get(iid)
    if pp and pubs:
        cl = ctx['ciu'].get(u.get('ciudad_es', u.get('ciudad')) or '') or []
        kc = cl.index(iid) + 1 if iid in cl else 0
        anos = sorted(x.get('anos') or [])
        a0, a1 = (anos[0][0], anos[-1][0]) if anos else ('', '')
        if en:
            s = f'Its {num(pubs, lg)} papers from {a0} to {a1} rank it {ordn(pp, lg)} of {num(n, lg)} in {nomp} by volume'
            if len(cl) >= 3: s += f' and {ordn(kc, lg)} of the {len(cl)} institutions in {ciudad_txt} with research data.' if kc > 1 else f' and first in {ciudad_txt}, ahead of the other {len(cl) - 1} with research data.'
            elif len(cl) == 2: s += f'; it is one of two institutions in {ciudad_txt} with research data, and the ' + ('larger.' if kc == 1 else 'smaller.')
            elif ciudad_txt: s += f', and it is the only one in {ciudad_txt} with research data on AURZANE.'
            else: s += '.'
        else:
            s = f'Os seus {num(pubs, lg)} trabalhos de {a0} a {a1} a colocam em {ordn(pp, lg)} lugar entre {num(n, lg)} no Brasil pelo volume'
            if len(cl) >= 3: s += f' e em {ordn(kc, lg)} entre as {len(cl)} instituições de {ciudad_txt} com dados de pesquisa.' if kc > 1 else f' e em primeiro em {ciudad_txt}, à frente das outras {len(cl) - 1} com dados.'
            elif len(cl) == 2: s += f'; é uma das duas instituições de {ciudad_txt} com dados de pesquisa, e a ' + ('maior.' if kc == 1 else 'menor.')
            elif ciudad_txt: s += f', e é a única de {ciudad_txt} com dados de pesquisa na AURZANE.'
            else: s += '.'
        fr.append(s)
    # 5. impacto: citas por trabajo frente a la mediana del país
    anos = x.get('anos') or []
    cit = sum(a[2] for a in anos if len(a) > 2)
    if pubs >= 20 and ctx['cpp_med']:
        c = cit / pubs; med = ctx['cpp_med']
        if c >= med * 1.5: q = ['well above', 'bem acima d']
        elif c >= med * 1.1: q = ['above', 'acima d']
        elif c <= med * 0.67: q = ['well below', 'bem abaixo d']
        elif c <= med * 0.9: q = ['below', 'abaixo d']
        else: q = ['close to', 'perto d']
        fr.append([f'In those years it received {num(_abajo(cit), lg)}{"+" if _abajo(cit) != cit else ""} citations, {dec(c, lg)} for each paper published, {q[0]} the median of {dec(med, lg)} for {nomp}.',
                   f'Nesses anos recebeu {num(_abajo(cit), lg)}{"+" if _abajo(cit) != cit else ""} citações, {dec(c, lg)} por trabalho publicado, {q[1]}a mediana de {dec(med, lg)} do país.'][0 if en else 1])
    return fr


def campo_nombre(G, ces, lg):
    import intl
    t = intl.CAMPO.get(ces)
    return t[0 if lg == 'en' else 1] if t else ces


def frase_tamano(G, u, est, lg, nomp, ciudad_txt, est_de, fuente):
    """Tamaño frente a la mediana del país y puesto en su ciudad. est_de(u): estudiantes de cada institución (misma fuente)."""
    med, rk, ciu, n = _tam(G, u['pais'], fuente, est_de)
    if not med or not est or u['slug'] not in rk: return ''
    k = rk[u['slug']]; r = est / med
    en = lg == 'en'
    if r >= 1.8: q = (f'about {round(r)} times the median of {ap(med, lg)}' if r >= 2.5 else f'almost twice the median of {ap(med, lg)}') if en else (f'cerca de {round(r)} vezes a mediana de {ap(med, lg)}' if r >= 2.5 else f'quase o dobro da mediana de {ap(med, lg)}')
    elif r >= 1.15: q = f'above the median of {ap(med, lg)}' if en else f'acima da mediana de {ap(med, lg)}'
    elif r >= 0.85: q = f'close to the median of {ap(med, lg)}' if en else f'perto da mediana de {ap(med, lg)}'
    elif r >= 0.4: q = f'below the median of {ap(med, lg)}' if en else f'abaixo da mediana de {ap(med, lg)}'
    else: q = f'a small fraction of the median of {ap(med, lg)}' if en else f'uma pequena fração da mediana de {ap(med, lg)}'
    cl = ciu.get(u.get('ciudad_es', u.get('ciudad')) or '') or []
    kc = cl.index(u['slug']) + 1 if u['slug'] in cl else 0
    if en:
        s = f'By size it is {ordn(k, lg)} of {num(n, lg)} in {nomp} with {fuente} data, {q}'
        if len(cl) >= 3: s += f'; in {ciudad_txt} it is {"the largest" if kc == 1 else ordn(kc, lg) + " of " + str(len(cl))}.'
        elif len(cl) == 2: s += f'; in {ciudad_txt} it is the {"larger" if kc == 1 else "smaller"} of the two with these data.'
        else: s += '.'
    else:
        s = f'Pelo tamanho, é a {ordn(k, lg)} de {num(n, lg)} instituições do Brasil com dados do {fuente}, {q}'
        if len(cl) >= 3: s += f'; em {ciudad_txt} é {"a maior" if kc == 1 else "a " + ordn(kc, lg) + " de " + str(len(cl))}.'
        elif len(cl) == 2: s += f'; em {ciudad_txt} é a {"maior" if kc == 1 else "menor"} das duas com esses dados.'
        else: s += '.'
    return s


def _tam(G, pais, fuente, est_de):
    k = ('tam', pais, fuente)
    if k in _CACHE: return _CACHE[k]
    us = sorted([(est_de(u) or 0, u) for u in G['por_pais'].get(pais, [])], key=lambda z: -z[0])
    us = [z for z in us if z[0] > 0]
    med = statistics.median([z[0] for z in us]) if len(us) >= 5 else None
    rk = {u['slug']: i + 1 for i, (_, u) in enumerate(us)}
    ciu = collections.defaultdict(list)
    for _, u in us: ciu[u.get('ciudad') or ''].append(u['slug'])
    _CACHE[k] = (med, rk, dict(ciu), len(us))
    return _CACHE[k]


def frase_oferta(G, u, lg, nomp):
    """Número de programas frente a la mediana del país, con su reparto por nivel."""
    ctx = contexto(G, u['pais']); n = len(u.get('carreras') or [])
    med = ctx['prog_med']
    if not n or not med or ctx['n_prog'] < 5: return ''
    r = n / med
    en = lg == 'en'
    if r >= 2: q = (f'well above the {num(round(med), lg)} that is typical in {nomp}') if en else f'bem acima dos {num(round(med), lg)} habituais no país'
    elif r >= 1.2: q = (f'more than the typical {num(round(med), lg)} in {nomp}') if en else f'mais do que os {num(round(med), lg)} habituais no país'
    elif r >= 0.8: q = (f'close to the typical {num(round(med), lg)} in {nomp}') if en else f'perto dos {num(round(med), lg)} habituais no país'
    else: q = (f'fewer than the typical {num(round(med), lg)} in {nomp}, so a more specialised offer') if en else f'menos do que os {num(round(med), lg)} habituais no país: uma oferta mais especializada'
    return q


def frases_investigacion_es(G, u):
    """La misma comparación para la ficha en español (bloque_investigacion de gen.py): puesto en su área, otra área fuerte, área
    grande del país que no trabaja, puesto por volumen en el país y en su ciudad, y citas por trabajo frente a la mediana."""
    iid = _iid(G, u); ctx = contexto(G, u['pais'])
    x = G['INVEST'].get(iid) or {}
    campos = x.get('campos') or []
    if not campos: return []
    n = ctx['n']; fr = []; p = u['pais']; c_ = u.get('ciudad') or ''
    if n >= 5:
        ces, peso = campos[0]
        lst = ctx['por_area'].get(ces) or []
        k = 1 + sum(1 for v in lst if v > peso); m = round(ctx['media'].get(ces, 0))
        mas_que = round(sum(1 for v in lst if v < peso) / max(1, n) * 100)
        if k == 1 and peso >= m + 5: fr.append(f'Ninguna de las {num(n, "es")} instituciones de {p} con datos de investigación dedica tanto a {ces.lower()}; la media del país es del {m} %.')
        elif k <= 10 and peso >= m + 5: fr.append(f'Solo {k - 1} de las {num(n, "es")} instituciones de {p} con datos dedican más peso a {ces.lower()}, cuando la media del país es del {m} %.')
        elif peso >= m + 5: fr.append(f'En {ces.lower()} está más especializada que el {mas_que} % de las instituciones de {p}, donde la media es del {m} %.')
        elif peso <= m - 5: fr.append(f'Aun así, ese {peso} % queda por debajo de la media de {p} en esa área ({m} %): reparte su trabajo entre muchas áreas.')
        else: fr.append(f'Es un peso parecido al habitual en {p} ({m} %).')
        otras = sorted(((v - ctx['media'].get(c, 0), c, v) for c, v in campos[1:]), reverse=True)
        if otras and otras[0][0] >= 4:
            d, c, v = otras[0]; mm = round(ctx['media'].get(c, 0))
            fr.append(f'También destaca en {c.lower()}: {v} % de sus trabajos, frente al {mm} % del país.' if _h(u['slug'], 2) else f'{c} es otro de sus puntos fuertes, con un {v} % frente al {mm} % de media en {p}.')
        tiene = {c for c, _ in campos}
        grandes = sorted(((v, c) for c, v in ctx['media'].items() if c not in tiene), reverse=True)
        if grandes and grandes[0][0] >= 12:
            fr.append(f'En cambio, {grandes[0][1].lower()}, el área con más peso en {p} ({round(grandes[0][0])} % de media), no está entre las suyas.')
    pubs = sum(a[1] for a in x.get('anos') or [])
    pp = ctx['pub_rank'].get(iid)
    if pp and pubs:
        cl = ctx['ciu'].get(c_) or []
        kc = cl.index(iid) + 1 if iid in cl else 0
        s = f'Con {num(pubs, "es")} trabajos en cinco años es la {ordn(pp, "es")} de {num(n, "es")} en {p} por volumen'
        if len(cl) >= 3: s += (f' y la {ordn(kc, "es")} de las {len(cl)} de {c_} con datos.' if kc > 1 else f' y la primera de {c_}, por delante de las otras {len(cl) - 1} con datos.')
        elif len(cl) == 2: s += f'; en {c_} hay otra institución con datos y esta es la ' + ('que más publica.' if kc == 1 else 'que menos publica.')
        elif c_: s += f', y la única de {c_} con datos de investigación en AURZANE.'
        else: s += '.'
        fr.append(s)
    cit = sum(a[2] for a in x.get('anos') or [] if len(a) > 2)
    if pubs >= 20 and ctx['cpp_med']:
        c = cit / pubs; med = ctx['cpp_med']
        q = 'muy por encima de' if c >= med * 1.5 else 'por encima de' if c >= med * 1.1 else 'muy por debajo de' if c <= med * 0.67 else 'por debajo de' if c <= med * 0.9 else 'cerca de'
        fr.append(f'En esos años recibió {num(_abajo(cit), "es")}{"+" if _abajo(cit) != cit else ""} citas, {dec(c, "es")} por trabajo publicado, {q} la mediana de {p} ({dec(med, "es")}).')
    return fr
