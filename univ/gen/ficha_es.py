# -*- coding: utf-8 -*-
"""Análisis propio de cada ficha de universidad en español (23/12/2026, decisión de Adrian: todas las fichas «valiosas»).

El medidor de calidad (calidad/valor.py) quita de cada ficha las frases que se repiten en muchas fichas (plantilla) y mide lo
que queda. Aquí cada ficha se compara con SU ciudad, SU región y SU país usando solo datos que ya tiene NEXUS:
  - oferta oficial (carreras, modalidad, nivel): tamaño frente a las de su ciudad y su región, áreas en las que se inclina,
    carreras que solo ofrece ella en su ciudad o su región, con quién comparte las demás y cuántas instituciones ofrecen cada una;
  - investigación (OpenAlex, CC0): puesto en su región, con quién compite en su ciudad, lo poco o mucho que se repite su línea
    principal en el país, su índice h y cómo cambia su producción frente al país;
  - antigüedad (Wikidata, CC0, o la fuente oficial) frente a su país y su ciudad;
  - España: datos de su inscripción en el RUCT (código, boletín y año de publicación, administración responsable, ánimo de lucro);
  - instituciones parecidas del mismo país (por carreras en común o por perfil de investigación).
Nada inventado: si un dato no existe, la frase no sale. Las frases se eligen por los datos y, cuando dos redacciones dicen lo mismo,
por la propia ficha (elección estable), y casi todas llevan nombres propios de la ficha (ciudad, región, carreras, vecinas), así
que no se repiten como plantilla. Cifras grandes redondeadas a la baja, como en el resto de AURZANE."""
import collections, hashlib, re, statistics, unicodedata

_C = {}


def _h(s, n):
    return int(hashlib.md5(str(s).encode()).hexdigest()[:6], 16) % n


def _n(t):
    t = unicodedata.normalize('NFD', (t or '').lower()); t = ''.join(c for c in t if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9 ]+', ' ', t).strip()


def fmt(n): return f'{int(n):,}'.replace(',', '.')


def _abajo(n): return n if n < 100 else (n // 10 * 10 if n < 1000 else n // 1000 * 1000)


def ap(n):
    """Cifra del catálogo redondeada a la baja («más de 1.000»)."""
    n = int(n); a = _abajo(n)
    return fmt(n) if a == n else 'más de ' + fmt(a)


def caja(n):
    n = int(n); a = _abajo(n)
    return fmt(n) if a == n else fmt(a) + '+'


def ordn(k): return f'{k}.ª'


def lista(xs, y='y'):
    xs = [x for x in xs if x]
    if not xs: return ''
    return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + f' {y} ' + xs[-1]


def pct(a, b): return round(a / b * 100) if b else 0


def pct_txt(v):
    return 'menos del 1 %' if v < 1 else f'{round(v)} %'


ES_POS = re.compile(r'(?i)maestr|mag[ií]ster|m[aá]ster|mestrad|doctor|doutor|especiali|posgrado|postgrado|post[ií]tulo')


def _nombre_c(c):
    return re.sub(r'\s+', ' ', c.get('n') or '').strip()


_GEN = {'university', 'universidad', 'universidade', 'universite', 'universitat', 'universita', 'universiteit', 'of', 'de', 'del', 'la', 'the',
        'do', 'da', 'and', 'y', 'e', 'campus', 'sede', 'college', 'institute', 'instituto', 'centre', 'center', 'centro', 'school', 'escuela'}


def _tok(t): return {w for w in _n(t).split() if w not in _GEN and len(w) > 1}


def limpiar_uinfo(G):
    """El mismo elemento de Wikidata asignado a varias fichas de un país (el emparejamiento por la web de OpenAlex): se queda solo en la
    ficha cuyo nombre se parece al artículo de Wikipedia; en las demás (centros y unidades con otro nombre) se quita, para no mostrar
    como suyos la fundación y el resumen de otra institución (el «MRC Centre for Medical Mycology» salía con la historia de Exeter)."""
    UI, PS = G['UINFO'], G['PSLUG']
    por_q = collections.defaultdict(list)
    for p, us in G['por_pais'].items():
        for u in us:
            k = f'{PS[p]}/{u["slug"]}'; x = UI.get(k)
            if x and x.get('q'): por_q[(p, x['q'])].append((k, u))
    quitadas = 0
    for (p, q), lst in por_q.items():
        if len(lst) < 2: continue
        x = UI[lst[0][0]]; ref = _tok(x.get('wiki_es') or '') | _tok(x.get('wiki_en') or '')
        if not ref: continue
        punt = [(len(_tok(u['nombre']) & ref) / max(1, len(_tok(u['nombre']) | ref)), k) for k, u in lst]
        mejor = max(punt)[0]
        for sc, k in punt:
            if sc < mejor and sc < 0.34:
                UI[k] = {'fecha': UI[k].get('fecha')}; quitadas += 1
    print('Wikidata repetida en centros con otro nombre, quitada:', quitadas)


# ---------------------------------------------------------------- contexto por país (se calcula una vez)
def ctx(G, pais):
    if pais in _C: return _C[pais]
    us = G['por_pais'].get(pais, [])
    ambito = G['ambito']
    oferta_ciu, oferta_reg = collections.defaultdict(list), collections.defaultdict(list)
    carr_df = collections.Counter(); carr_ciu = collections.defaultdict(set); carr_reg = collections.defaultdict(set); carr_ins = collections.defaultdict(list)
    amb_reg = collections.defaultdict(collections.Counter); mod_reg = collections.defaultdict(collections.Counter)
    sets = {}
    for u in us:
        cs = {_n(_nombre_c(c)) for c in u.get('carreras') or [] if _nombre_c(c)}
        sets[id(u)] = cs
        if cs:
            oferta_ciu[u.get('ciudad') or ''].append(u); oferta_reg[u.get('region') or ''].append(u)
        for k in cs:
            carr_df[k] += 1; carr_ciu[(u.get('ciudad') or '', k)].add(id(u)); carr_reg[(u.get('region') or '', k)].add(id(u)); carr_ins[k].append(u)
        for c in u.get('carreras') or []:
            amb_reg[u.get('region') or ''][ambito(c)] += 1
            for m in c.get('mod') or []: mod_reg[u.get('region') or ''][m] += 1
    for d in (oferta_ciu, oferta_reg):
        for k in d: d[k].sort(key=lambda u: (-(len(sets[id(u)])), u['nombre']))
    # índice invertido para «parecidas» (sin las carreras que ofrece casi todo el mundo)
    inv = collections.defaultdict(list)
    tope = max(40, len(us) // 12)
    for u in us:
        for k in sets[id(u)]:
            if carr_df[k] <= tope: inv[k].append(u)
    # investigación
    INV, rank_de = G['INVEST'], G['rank_de']
    res = []; vistos = set()
    for u in us:
        r = rank_de(u); iid = r[5] if r and len(r) > 5 else None
        x = INV.get(iid) if iid else None
        if not x or not x.get('campos') or iid in vistos: continue
        vistos.add(iid)
        anos = sorted(x.get('anos') or [])
        res.append({'u': u, 'iid': iid, 'pubs': sum(a[1] for a in anos), 'campos': dict(x['campos']), 'lineas': x.get('lineas') or [],
                    'anos': anos, 'h': (r[2] if r and len(r) > 2 else 0) or 0})
    res.sort(key=lambda z: -z['pubs'])
    inv_ciu, inv_reg = collections.defaultdict(list), collections.defaultdict(list)
    for z in res:
        inv_ciu[z['u'].get('ciudad') or ''].append(z); inv_reg[z['u'].get('region') or ''].append(z)
    lin_df = collections.Counter(l for z in res for l in z['lineas'])
    hs = sorted((z['h'] for z in res if z['h']), reverse=True)
    cambios = [(z['anos'][-1][1] - z['anos'][0][1]) / z['anos'][0][1] * 100 for z in res if len(z['anos']) >= 3 and z['anos'][0][1] >= 20]
    por_iid = {z['iid']: z for z in res}
    por_area = collections.defaultdict(list)
    for z in res: por_area[max(z['campos'], key=z['campos'].get)].append(z)
    # antigüedad
    funds = []
    for u in us:
        f = fundacion(G, u)
        if f: funds.append((f, u))
    funds.sort(key=lambda z: z[0])
    fund_ciu = collections.defaultdict(list)
    for f, u in funds: fund_ciu[u.get('ciudad') or ''].append((f, u))
    _C[pais] = dict(us=us, sets=sets, carr_ins=carr_ins, oferta_ciu=oferta_ciu, oferta_reg=oferta_reg, carr_df=carr_df, carr_ciu=carr_ciu, carr_reg=carr_reg,
                    amb_reg=amb_reg, mod_reg=mod_reg, inv=inv, res=res, inv_ciu=inv_ciu, inv_reg=inv_reg, lin_df=lin_df, hs=hs,
                    cambio_med=statistics.median(cambios) if len(cambios) >= 8 else None, por_iid=por_iid, por_area=por_area,
                    funds=funds, fund_ciu=fund_ciu, n_ofer=sum(1 for u in us if sets[id(u)]))
    return _C[pais]


def fundacion(G, u):
    clave = f'{G["PSLUG"][u["pais"]]}/{u["slug"]}'
    f = (G['UINFO'].get(clave) or {}).get('fund') or (u['extra'].get('anio') if u['pais'] != 'España' else None)   # en España «anio» es el año del boletín
    try:
        f = int(str(f)[:4])
        return f if 900 <= f <= G['HOY'].year else None
    except Exception: return None


# ---------------------------------------------------------------- frases
def frases_oferta(G, u, C, vecinas, amplio=False):
    """Oferta frente a su ciudad y su región."""
    e, p = G['e'], u['pais']
    cs = C['sets'][id(u)]
    if not cs: return [], [], []
    fr, cajas, filas = [], [], []
    ciu, reg = u.get('ciudad') or '', u.get('region') or ''
    nom_c = {}
    for c in u.get('carreras') or []:
        nom_c.setdefault(_n(_nombre_c(c)), _nombre_c(c))
    N = len(cs)
    # 1. tamaño en la ciudad y en la región, con las vecinas de verdad (la de arriba y la de abajo)
    lc = C['oferta_ciu'].get(ciu) or []
    if ciu and len(lc) >= 2 and u in lc:
        k = lc.index(u) + 1
        arriba = lc[k - 2] if k > 1 else None; abajo = lc[k] if k < len(lc) else None
        na = lambda v: len(C['sets'][id(v)])
        if k == 1:
            fr.append(f'Con {N} programas distintos en el catálogo, es la institución de {ciu} con más oferta, por delante de {abajo["nombre"]} ({na(abajo)}).' if _h(u['slug'], 2) else
                      f'Ninguna otra institución de {ciu} tiene tanta oferta en el catálogo: {N} programas, frente a los {na(abajo)} de {abajo["nombre"]}, la segunda.')
        else:
            fr.append(f'Por número de programas es la {ordn(k)} de las {len(lc)} instituciones de {ciu} con oferta en AURZANE: tiene {N}, entre {arriba["nombre"]} ({na(arriba)}) y {abajo["nombre"]} ({na(abajo)}).' if abajo else
                      f'De las {len(lc)} instituciones de {ciu} con oferta en AURZANE, es la que menos programas tiene ({N}); la anterior es {arriba["nombre"]}, con {na(arriba)}.')
        cajas.append(('🏙️', f'{ordn(k)} de {len(lc)}', f'por oferta en {ciu}'))
    lr = C['oferta_reg'].get(reg) or []
    if reg and reg != ciu and len(lr) >= 3 and u in lr:
        k = lr.index(u) + 1
        q = round((1 - (k - 1) / len(lr)) * 100)
        fr.append(f'En {reg} ocupa el puesto {k} de {len(lr)} por oferta' + (f', por encima del {q} % de las instituciones del territorio.' if 15 <= q <= 95 and k > 1 else '.'))
    # 2. áreas: dónde se inclina frente a su región
    amb = collections.Counter(G['ambito'](c) for c in u.get('carreras') or [])
    tot = sum(amb.values()); R = C['amb_reg'].get(reg) or collections.Counter(); totr = sum(R.values())
    if tot >= 3:
        a0, v0 = amb.most_common(1)[0]
        if a0 != 'Otras áreas':
            if totr >= 30 and reg:
                rr = pct(R.get(a0, 0), totr)
                fr.append(f'{a0} concentra el {pct(v0, tot)} % de su oferta, frente al {rr} % del conjunto de {reg}.' if abs(pct(v0, tot) - rr) >= 8 else
                          f'Su área con más programas es {a0.lower()} ({pct(v0, tot)} %), un peso parecido al que tiene en el conjunto de {reg} ({rr} %).')
            else:
                fr.append(f'Su área con más programas es {a0.lower()}: {v0} de {tot}.')
        if totr >= 30 and reg:
            fal = sorted(((R[a] / totr, a) for a in R if a not in amb and a != 'Otras áreas'), reverse=True)
            if fal and fal[0][0] >= 0.12 and tot >= 5:
                fr.append(f'No ofrece nada de {fal[0][1].lower()}, que en {reg} reúne el {round(fal[0][0] * 100)} % de los programas.')
    # 3. modalidad frente a su región
    mods = collections.Counter(m for c in u.get('carreras') or [] for m in (c.get('mod') or []))
    if mods and sum(mods.values()) >= 2:
        tm = sum(mods.values()); m0, v0 = mods.most_common(1)[0]
        MR = C['mod_reg'].get(reg) or collections.Counter(); tmr = sum(MR.values())
        if len(mods) == 1:
            s = f'Todos sus programas son de modalidad {m0.lower()}'
        else:
            s = 'Por modalidad: ' + ', '.join(f'{v} en modalidad {m.lower()}' for m, v in mods.most_common(3))
        if tmr >= 30 and reg and not (len(mods) == 1 and pct(MR.get(m0, 0), tmr) >= 95): s += f'; en {reg}, el {pct(MR.get(m0, 0), tmr)} % de los programas son de modalidad {m0.lower()}.'
        else: s += '.'
        fr.append(s)
    # 4. carreras que solo ofrece ella en su ciudad (o en su región)
    if ciu and len(lc) >= 2:
        solo = sorted((k for k in cs if len(C['carr_ciu'].get((ciu, k)) or ()) == 1), key=lambda k: C['carr_df'][k])
        if solo and len(solo) < N:
            nn = [nom_c[k] for k in solo[:4]]
            fr.append((f'Es la única de {ciu} que ofrece {lista(nn)}' if len(solo) <= 4 else f'{len(solo)} de sus programas no los ofrece ninguna otra institución de {ciu}, entre ellos {lista(nn)}') + '.')
        elif not solo and N >= 2:
            k = max(cs, key=lambda k: len(C['carr_ciu'].get((ciu, k)) or ()))
            otros = [v['nombre'] for v in C['us'] if id(v) in (C['carr_ciu'].get((ciu, k)) or ()) and v is not u][:3]
            fr.append(f'Todos sus programas tienen alternativa en {ciu}; {nom_c[k]} se imparte también en {lista(otros)}.')
        # con quién comparte su programa más buscado (el más ofrecido en el país)
        if solo is not None and N >= 2:
            com = sorted((k for k in cs if len(C['carr_ciu'].get((ciu, k)) or ()) >= 2), key=lambda k: -C['carr_df'][k])
            if com and (not solo or len(com) >= 1):
                k = com[0]; otros = [v['nombre'] for v in lc if id(v) in C['carr_ciu'][(ciu, k)] and v is not u]
                if otros and solo:
                    fr.append(f'{nom_c[k]}, en cambio, también se puede estudiar en {lista(otros[:3])}' + (f' y {len(otros) - 3} más de la ciudad.' if len(otros) > 3 else '.'))
    elif reg:
        solo = sorted((k for k in cs if len(C['carr_reg'].get((reg, k)) or ()) == 1), key=lambda k: C['carr_df'][k])
        if solo and len(solo) < N and len(lr) >= 3:
            fr.append(f'En el conjunto de {reg}, solo ella ofrece {lista([nom_c[k] for k in solo[:3]])}.')
    # 4b. fichas con pocos programas: cada uno con sus alternativas reales en la ciudad y su peso en la región y el país
    if N <= 4 and ciu:
        for k in sorted(cs, key=lambda k: nom_c[k]):
            otros = [v['nombre'] for v in lc if id(v) in (C['carr_ciu'].get((ciu, k)) or ()) and v is not u]
            nr = len(C['carr_reg'].get((reg, k)) or ()) if reg else 0; npais = C['carr_df'][k]
            s = f'{nom_c[k]}: ' + (f'en {ciu} también lo imparten {lista(otros[:3])}' + (f' y {len(otros) - 3} más' if len(otros) > 3 else '') if otros else f'en {ciu} no lo imparte ninguna otra institución')
            if reg and reg != ciu and nr > 1: s += f'; en {reg} lo ofrecen {nr} instituciones'
            s += (f' y en {p}, {ap(npais)}.' if npais > 1 else f', y en {p} es el único programa con ese nombre en el catálogo.')
            fr.append(s)
    # 4c. las otras de su mismo tipo en la ciudad
    if ciu and u.get('tipo') in ('Pública', 'Privada'):
        mismas = [v['nombre'] for v in vecinas if v.get('tipo') == u['tipo']]
        if mismas and len(mismas) <= 6: fr.append(f'Otras instituciones {u["tipo"].lower()}s de {ciu}: {lista(mismas)}.')
        elif len(mismas) > 6: fr.append(f'En {ciu} hay otras {len(mismas)} instituciones {u["tipo"].lower()}s; las de más oferta son {lista(mismas[:3])}.')
    # 5. tabla: cuántas instituciones ofrecen cada una de sus carreras (las más escasas primero)
    orden = sorted(cs, key=lambda k: (C['carr_df'][k], nom_c[k]))[:30 if amplio else 12]
    for k in orden:
        filas.append((nom_c[k], len(C['carr_ciu'].get((ciu, k)) or ()) if ciu else None, len(C['carr_reg'].get((reg, k)) or ()) if reg else None, C['carr_df'][k]))
    rara = orden[0] if orden else None
    if rara and C['carr_df'][rara] <= 3 and C['n_ofer'] >= 30:
        fr.append(f'{nom_c[rara]} es su programa menos común: ' + ('ninguna otra institución de ' + p + ' tiene en el catálogo un programa con ese mismo nombre.' if C['carr_df'][rara] == 1 else f'solo {C["carr_df"][rara]} instituciones de {p} tienen en el catálogo un programa con ese mismo nombre.'))
    niveles = collections.Counter('pos' if ES_POS.search(c.get('grupo') or '') else 'car' for c in u.get('carreras') or [])
    if niveles.get('car'): cajas.append(('📚', caja(niveles['car']), 'carreras de grado o pregrado'))
    if niveles.get('pos'): cajas.append(('🎓', caja(niveles['pos']), 'posgrados'))
    return fr, cajas, filas


def frases_inv(G, u, C):
    rk = G['rank_de'](u); iid = rk[5] if rk and len(rk) > 5 else None
    z = C['por_iid'].get(iid) if iid else None
    if not z: return [], []
    fr, cajas = [], []
    ciu, reg, p = u.get('ciudad') or '', u.get('region') or '', u['pais']
    principal = max(z['campos'], key=z['campos'].get)
    # 1. con quién comparte ciudad en investigación
    lc = [y for y in C['inv_ciu'].get(ciu) or [] if y is not z]
    if ciu and lc:
        mas_ = [y for y in lc if y['pubs'] > z['pubs']][:2]
        menos = [y for y in lc if y['pubs'] <= z['pubs']][:2]
        def desc(y): return f'{y["u"]["nombre"]} ({ap(y["pubs"])} trabajos, sobre todo de {max(y["campos"], key=y["campos"].get).lower()})'
        if mas_: fr.append(f'En {ciu} publican más que ella {lista([desc(y) for y in mas_])}' + (f', y {len([y for y in lc if y["pubs"] > z["pubs"]]) - 2} más.' if len([y for y in lc if y['pubs'] > z['pubs']]) > 2 else '.'))
        if menos: fr.append(f'Por detrás, en la misma ciudad, están {lista([desc(y) for y in menos])}.' if len(menos) > 1 else f'Por detrás, en la misma ciudad, está {desc(menos[0])}.')
        mismo = [y for y in lc if max(y['campos'], key=y['campos'].get) == principal]
        if mismo: fr.append(f'En {ciu}, {lista([y["u"]["nombre"] for y in mismo[:3]])} también {"tiene" if len(mismo) == 1 else "tienen"} {principal.lower()} como área principal.')
        else: fr.append(f'Ninguna otra institución de {ciu} con datos de investigación tiene {principal.lower()} como área principal.')
    # 2. puesto en su región
    lr = C['inv_reg'].get(reg) or []
    if reg and reg != ciu and len(lr) >= 3 and z in lr:
        k = lr.index(z) + 1
        fr.append(f'Dentro de {reg} es la {ordn(k)} de {len(lr)} instituciones por volumen de publicaciones' + (f'; la primera es {lr[0]["u"]["nombre"]}.' if k > 1 else ', la que más publica del territorio.'))
        cajas.append(('🗺️', f'{ordn(k)} de {len(lr)}', f'por publicaciones en {reg}'))
    # 3. su línea principal: ¿la trabaja mucha gente en el país?
    if z['lineas'] and len(C['res']) >= 4:
        l0 = z['lineas'][0]; df = C['lin_df'][l0]
        if df <= 1: fr.append(f'{l0}, su línea más fuerte, no aparece entre las cinco principales de ninguna otra institución de {p} con datos.')
        elif df <= max(5, len(C['res']) // 20): fr.append(f'{l0}, su línea más fuerte, solo está entre las principales de otras {df - 1} instituciones de {p}.')
        else: fr.append(f'{l0}, su línea más fuerte, es habitual en {p}: aparece entre las principales de {df} instituciones.')
    # 4. índice h frente al país
    if z['h'] and len(C['hs']) >= 4:
        k = 1 + sum(1 for v in C['hs'] if v > z['h'])
        fr.append(f'Su índice h en OpenAlex es {z["h"]}: {"el más alto" if k == 1 else "el " + str(k) + ".º más alto"} de las {len(C["hs"])} instituciones de {p} con ese dato.')
        cajas.append(('📈', str(z['h']), 'índice h (OpenAlex)'))
    # 5. evolución frente a la del país
    a = z['anos']
    if len(a) >= 3 and a[0][1] >= 20 and C['cambio_med'] is not None:
        ch = round((a[-1][1] - a[0][1]) / a[0][1] * 100); m = round(C['cambio_med'])
        if abs(ch - m) >= 10:
            fr.append(f'Entre {a[0][0]} y {a[-1][0]} su producción {"creció" if ch > 0 else "cayó"} un {abs(ch)} %, cuando la mediana de {p} fue {"un aumento" if m >= 0 else "una caída"} del {abs(m)} %.')
    # 6. tabla de sus áreas frente al país
    return fr, cajas


def tabla_ciudad(G, u, C, amplio=False):
    """Las instituciones de su ciudad (o de su región, si en la ciudad hay pocas) frente a ella: oferta o investigación."""
    e = G['e']; ciu, reg = u.get('ciudad') or '', u.get('region') or ''
    rk = G['rank_de'](u); iid = rk[5] if rk and len(rk) > 5 else None
    z = C['por_iid'].get(iid) if iid else None
    if z:
        for donde, lst in ((ciu, C['inv_ciu'].get(ciu) or []), (reg, C['inv_reg'].get(reg) or [])):
            if donde and len(lst) >= 3 and z in lst: break
        else: z = None
    if not z: lst = None   # sin datos propios no se pone la tabla de la ciudad: sería igual en todas sus vecinas (casi duplicadas)
    if lst is not None:
        t = 14 if amplio else 7
        k = lst.index(z) if z in lst else 99; sel = lst[:t] if k < t else lst[:t - 2] + [z]
        fil = ''.join(f'<tr{" class=yo" if y is z else ""}><td>{lst.index(y) + 1}</td><td>{"<b>" if y is z else ""}{e(y["u"]["nombre"])}{"</b>" if y is z else ""}</td><td>{e(caja(y["pubs"]))}</td>'
                      f'<td>{e(max(y["campos"], key=y["campos"].get))}</td><td>{y["h"] or "-"}</td></tr>' for y in sel)
        return (f'<details class="plegable"><summary>Las que más publican en {e(donde)}</summary><table class="inv-anos"><thead><tr><th>Puesto</th><th>Institución</th>'
                f'<th>Trabajos (5 años)</th><th>Área principal</th><th>Índice h</th></tr></thead><tbody>{fil}</tbody></table>'
                f'<p class="sub">De las {len(lst)} instituciones de {e(donde)} con datos de investigación en OpenAlex.</p></details>')
    lst = C['oferta_ciu'].get(ciu) or []
    if not (ciu and len(lst) >= 3 and u in lst): return ''
    t = 14 if amplio else 7
    k = lst.index(u); sel = lst[:t] if k < t else lst[:t - 2] + [u]
    amb = G['ambito']
    def a0(v):
        c = collections.Counter(amb(x) for x in v.get('carreras') or [])
        return c.most_common(1)[0][0] if c else '-'
    fil = ''.join(f'<tr{" class=yo" if v is u else ""}><td>{lst.index(v) + 1}</td><td>{"<b>" if v is u else ""}{e(v["nombre"])}{"</b>" if v is u else ""}</td><td>{len(C["sets"][id(v)])}</td>'
                  f'<td>{e(v.get("tipo") or "-")}</td><td>{e(a0(v))}</td></tr>' for v in sel)
    return (f'<details class="plegable"><summary>Las de más oferta en {e(ciu)}</summary><table class="inv-anos"><thead><tr><th>Puesto</th><th>Institución</th>'
            f'<th>Programas</th><th>Tipo</th><th>Área con más oferta</th></tr></thead><tbody>{fil}</tbody></table>'
            f'<p class="sub">De las {len(lst)} instituciones de {e(ciu)} con oferta en el catálogo de AURZANE.</p></details>')


def tabla_alternativas(G, u, C, amplio=False):
    """Fichas con pocos programas: dónde más se puede estudiar cada uno en su región (primero en su ciudad)."""
    e = G['e']; cs = C['sets'][id(u)]; ciu, reg = u.get('ciudad') or '', u.get('region') or ''
    if not cs or len(cs) > (8 if amplio else 4): return ''
    nom_c = {}
    for c in u.get('carreras') or []: nom_c.setdefault(_n(_nombre_c(c)), _nombre_c(c))
    lr = C['oferta_reg'].get(reg) or []
    filas = []
    for k in sorted(cs, key=lambda k: C['carr_df'][k]):
        ids = C['carr_reg'].get((reg, k)) or set()
        tope = 15 if amplio else 8
        otras = sorted((v for v in lr if id(v) in ids and v is not u), key=lambda v: (v.get('ciudad') != ciu, -len(C['sets'][id(v)]), v['nombre']))[:tope] if reg else []
        if len(otras) < 3:   # pocas o ninguna en su región: las del resto del país con más oferta
            fuera_r = sorted((v for v in C['carr_ins'].get(k, []) if v is not u and v not in otras), key=lambda v: (-len(C['sets'][id(v)]), v['nombre']))
            otras += fuera_r[:max(0, min(tope, 6) - len(otras))]
        filas += [(nom_c[k], v) for v in otras]
    if not filas: return ''
    sale = any((v.get('region') or '') != reg for _, v in filas) or not reg
    fil = ''.join(f'<tr><td>{e(n)}</td><td>{e(v["nombre"])}</td><td>{e(v.get("ciudad") or "-")}</td>' + (f'<td>{e(v.get("region") or "-")}</td>' if sale else '')
                  + f'<td>{e(v.get("tipo") or "-")}</td></tr>' for n, v in filas[:30 if amplio else 16])
    donde = reg if reg and not sale else u['pais']
    return (f'<details class="plegable"><summary>Dónde más estudiar lo mismo en {e(donde)}</summary><table class="inv-anos"><thead><tr><th>Programa</th><th>Institución</th>'
            f'<th>Ciudad</th>' + ('<th>Región</th>' if sale else '') + f'<th>Tipo</th></tr></thead><tbody>{fil}</tbody></table>'
            + (f'<p class="sub">Otras instituciones de {e(reg)} con un programa del mismo nombre en el catálogo de AURZANE; primero, las de {e(ciu or reg)}.</p></details>' if not sale else
               (f'<p class="sub">Instituciones con un programa del mismo nombre en el catálogo de AURZANE: primero las de {e(reg or ciu)} y, como allí hay pocas, las de más oferta del resto de {e(u["pais"])}.</p></details>' if reg or ciu else
                f'<p class="sub">Instituciones de {e(u["pais"])} con un programa del mismo nombre en el catálogo de AURZANE; primero, las de más oferta.</p></details>')))


def frases_ciudad(G, u, C, vecinas):
    """Su ciudad en cifras (otras instituciones, oferta, investigación y población de Wikidata)."""
    ciu, p = u.get('ciudad') or '', u['pais']
    if not ciu: return []
    fr = []
    x = (G['CIU'].get(G['PAISES'][p][0].lower()) or {}).get(G['_n'](ciu)) or {}
    if vecinas:
        npub = sum(1 for v in vecinas if v.get('tipo') == 'Pública'); npri = sum(1 for v in vecinas if v.get('tipo') == 'Privada')
        nof = [v for v in vecinas if C['sets'][id(v)]]
        ninv = sum(1 for z in C['inv_ciu'].get(ciu) or [] if z['u'] is not u)
        nv = len(vecinas); _pl = lambda k, a, b: f'{k} {a if k == 1 else b}'
        if npub + npri == nv and npub and npri: rep = f' ({_pl(npub, "pública", "públicas")} y {_pl(npri, "privada", "privadas")})'
        elif npub == nv: rep = ' (pública)' if nv == 1 else ' (todas públicas)'
        elif npri == nv: rep = ' (privada)' if nv == 1 else ' (todas privadas)'
        elif npub or npri: rep = f' ({", ".join(x for x in (_pl(npub, "pública", "públicas") if npub else "", _pl(npri, "privada", "privadas") if npri else "") if x)} con titularidad conocida)'
        else: rep = ''
        s = f'Además de ella, {ciu} tiene {nv} {"institución" if nv == 1 else "instituciones"} en AURZANE{rep}'
        if nof: s += f'; {len(nof)} con oferta en el catálogo, que suman {ap(sum(len(C["sets"][id(v)]) for v in nof))} programas'
        if ninv: s += (f', y {ninv} con datos de investigación' if nof else f'; {"todas" if ninv == nv else str(ninv)} con datos de investigación' if nv > 1 else '; también con datos de investigación')
        fr.append(s + '.')
    else:
        lr = [v for v in C['us'] if (v.get('region') or '') == (u.get('region') or '') and v is not u] if u.get('region') else []
        if lr:
            g = max(lr, key=lambda v: len(C['sets'][id(v)]))
            fr.append(f'Es la única institución de {ciu} en AURZANE; en {u["region"]} hay otras {len(lr)}' + (f', y la de más oferta es {g["nombre"]} ({len(C["sets"][id(g)])} programas, en {g.get("ciudad") or u["region"]}).' if C['sets'][id(g)] else '.'))
    if x.get('pop') and x.get('q'):
        n = len(vecinas) + 1
        fr.append(f'Según Wikidata, {ciu} tiene unos {fmt(_abajo(x["pop"]))} habitantes' + (f': una institución de educación superior por cada {fmt(_abajo(x["pop"] // n))}.' if n >= 2 else '.'))
    return fr


def tabla_lineas(G, u, C):
    """Sus cinco líneas de investigación más fuertes y cuántas instituciones del país las tienen también entre las suyas."""
    e = G['e']; rk = G['rank_de'](u); iid = rk[5] if rk and len(rk) > 5 else None
    z = C['por_iid'].get(iid) if iid else None
    if not z or not z['lineas'] or len(C['res']) < 5: return ''
    fil = ''.join(f'<tr><td>{e(l)}</td><td>{"ninguna" if C["lin_df"][l] <= 1 else fmt(C["lin_df"][l] - 1)}</td></tr>' for l in z['lineas'][:5])
    return (f'<details class="plegable"><summary>Sus líneas de investigación frente a {e(u["pais"])}</summary><table class="inv-anos"><thead><tr><th>Línea</th>'
            f'<th>Otras instituciones de {e(u["pais"])} con esa línea entre sus cinco principales</th></tr></thead><tbody>{fil}</tbody></table></details>')


def filas_areas(G, u, C):
    rk = G['rank_de'](u); iid = rk[5] if rk and len(rk) > 5 else None
    z = C['por_iid'].get(iid) if iid else None
    if not z or len(C['res']) < 5: return []
    n = len(C['res']); fil = []
    for c, v in sorted(z['campos'].items(), key=lambda kv: -kv[1]):
        vals = [y['campos'].get(c, 0) for y in C['res']]
        media = sum(vals) / n
        k = 1 + sum(1 for x in vals if x > v)
        fil.append((c, v, media, k))
    return fil


def frases_fund(G, u, C):
    f = fundacion(G, u)
    if not f or len(C['funds']) < 8: return [], []
    ciu, p = u.get('ciudad') or '', u['pais']
    fs = [x for x, _ in C['funds']]
    mas_ant = round(sum(1 for x in fs if x > f) / len(fs) * 100)
    med = int(statistics.median(fs))
    fr = []
    s = (f'Fundada en {f}, es más antigua que el {mas_ant} % de las {len(fs)} instituciones de {p} con fecha conocida (la mediana es {med})' if mas_ant >= 50 else
         f'Fundada en {f}, es más reciente que la mayoría: la mediana de las {len(fs)} instituciones de {p} con fecha conocida es {med}')
    lc = C['fund_ciu'].get(ciu) or []
    if ciu and len(lc) >= 3:
        k = 1 + sum(1 for x, _ in lc if x < f)
        mayor = lc[0][1]
        s += (f'; en {ciu} es la más antigua de las {len(lc)} con ese dato.' if k == 1 else
              f'; en {ciu} es la {ordn(k)} más antigua de {len(lc)}, por detrás de {mayor["nombre"]} ({lc[0][0]}).')
    elif ciu and len(lc) == 2:
        otra = [z for z in lc if z[1] is not u]
        if otra: s += f'; la otra institución de {ciu} con fecha conocida, {otra[0][1]["nombre"]}, es de {otra[0][0]}.'
        else: s += '.'
    else: s += '.'
    fr.append(s)
    return fr, [('📜', str(f), 'año de fundación')]


def frases_ruct(G, u):
    """España: lo que dice su inscripción en el RUCT (datos públicos del Ministerio)."""
    R = G.get('RUCT') or {}
    cod = (u['extra'].get('cod') or u.get('cod_of') or '').strip()
    r = (R.get('universidades') or {}).get(cod) if cod else None
    if not r:
        for k, v in (R.get('universidades') or {}).items():
            if _n(v.get('nombre')) == _n(u['nombre']): r = v; cod = k; break
    if not r: return []
    f = r.get('ficha') or {}
    adm = re.sub(r'\s*Datos de ubicaci[oó]n.*$', '', f.get('Administración Educativa Responsable') or '').strip()
    bol = re.sub(r'\s*Documento.*$', '', f.get('Tipo Boletín') or '').strip()
    ano = (f.get('Año publicación') or '').strip()
    fr = []
    s = f'En el Registro de Universidades, Centros y Títulos (RUCT) figura con el código {cod}'
    if bol and ano: s += f'; su creación o reconocimiento se publicó en el {bol} en {ano}'
    s += '.'
    fr.append(s)
    if adm: fr.append(f'La administración educativa responsable es la {adm}.' if adm.startswith('Comunidad') else f'La administración educativa responsable es {adm}.')
    al = (f.get('Con ánimo de lucro') or '').strip()
    if al in ('Sí', 'No') and u.get('tipo') == 'Privada': fr.append(f'Es una universidad privada {"con" if al == "Sí" else "sin"} ánimo de lucro, según su ficha del RUCT.')
    if (f.get('Código Erasmus') or '').strip(): fr.append(f'Su código Erasmus es {f["Código Erasmus"].strip()}, el que se usa para los intercambios europeos.')
    return fr


def hermana_es(G, u):
    """España: universidad sin grados inscritos cuyo nombre amplía el de otra que sí los tiene (IE Universidad Madrid ↔ IE Universidad):
    se enseña la oferta oficial de la otra (RUCT) y en qué sedes se imparte, sin atribuírsela."""
    if u['pais'] != 'España' or u.get('carreras'): return ''
    e = G['e']; nu = _n(u['nombre'])
    for v in G['por_pais'].get('España', []):
        nv = _n(v['nombre'])
        if v is u or not v.get('carreras') or not nu.startswith(nv + ' '): continue
        ciu = u.get('ciudad') or ''
        en_ciu = lambda c: ciu and any(_n(x) == _n(ciu) for x in c.get('sedes') or [])
        gr = sorted((c for c in v['carreras'] if not ES_POS.search(c.get('grupo') or '')), key=lambda c: (not en_ciu(c), c['n']))
        pos = sorted(c['n'] for c in v['carreras'] if ES_POS.search(c.get('grupo') or ''))
        aqui = [c for c in gr if en_ciu(c)]
        ramas = collections.Counter(c.get('grupo') or c.get('area') or '' for c in gr)
        s = (f'<p>Todavía no tiene grados propios inscritos en el RUCT. <a href="{G["BASE"]}espana/{v["slug"]}/">{e(v["nombre"])}</a>, con sede en {e(v.get("ciudad") or "")}, '
             f'tiene {len(gr)} grados oficiales' + (f', {len(aqui)} de ellos impartidos en {e(ciu)} según el RUCT' if aqui else '')
             + (f', y {len(pos)} másteres y doctorados oficiales' if pos else '') + '. '
             + (f'Por ramas: {e(lista([f"{n} de {r}" for r, n in ramas.most_common() if r]))}.' if len(ramas) > 1 else '') + '</p>')
        s += ('<details class="plegable" open><summary>Grados oficiales de ' + e(v['nombre']) + ' y dónde se imparten</summary><table class="inv-anos"><thead><tr><th>Grado</th>'
              '<th>Rama</th><th>Créditos</th><th>Sedes</th></tr></thead><tbody>'
              + ''.join(f'<tr><td>{e(c["n"])}</td><td>{e(c.get("grupo") or "-")}</td><td>{e(c.get("cred") or "-")}</td><td>{e(", ".join(c.get("sedes") or []) or "-")}</td></tr>' for c in gr)
              + '</tbody></table></details>')
        if pos:
            s += (f'<details class="plegable"><summary>Másteres y doctorados oficiales de {e(v["nombre"])}</summary><ul class="eter-lista">'
                  + ''.join(f'<li>{e(x)}</li>' for x in pos[:30]) + '</ul><p class="sub">El RUCT no indica la sede de estos estudios.</p></details>')
        return s
    return ''


def parecidas(G, u, C):
    """Instituciones del mismo país con más carreras en común (o, si no hay oferta, con un perfil de investigación parecido)."""
    cs = C['sets'][id(u)]; out = []
    if len(cs) >= 2:
        cnt = collections.Counter()
        for k in cs:
            for v in C['inv'].get(k, ()):
                if v is not u: cnt[id(v)] += 1
        por_id = {}
        for k in cs:
            for v in C['inv'].get(k, ()): por_id[id(v)] = v
        cand = []
        for i, c in cnt.most_common(60):
            v = por_id[i]; b = len(C['sets'][i])
            if c >= 2 and _n(v['nombre']) != _n(u['nombre']):
                cand.append((c / (len(cs) + b - c), c, v))
        cand.sort(key=lambda z: -z[0])
        for j, c, v in cand[:4]:
            if j >= 0.15: out.append((v, f'{c} programas en común' + (f', en {v["ciudad"]}' if v.get('ciudad') else '')))
    if not out:
        rk = G['rank_de'](u); iid = rk[5] if rk and len(rk) > 5 else None
        z = C['por_iid'].get(iid) if iid else None
        if z:
            pr = max(z['campos'], key=z['campos'].get)
            cand = []
            for y in C['por_area'].get(pr, [])[:500]:
                if y is z or _n(y['u']['nombre']) == _n(u['nombre']): continue
                sim = sum(min(v, y['campos'].get(c, 0)) for c, v in z['campos'].items())
                cand.append((sim, -abs(y['pubs'] - z['pubs']), y))
            cand.sort(key=lambda t: (-t[0], -t[1]))
            for sim, _, y in cand[:4]:
                if sim >= 55: out.append((y['u'], f'perfil de investigación parecido en un {sim} %' + (f', en {y["u"]["ciudad"]}' if y['u'].get('ciudad') else '')))
    return out


# ---------------------------------------------------------------- bloque
def bloque(G, u, vecinas, amplio=False):
    """amplio=True: tablas más largas (gen.py lo pide cuando la ficha se queda entre 8 y 19 datos propios)."""
    e, p = G['e'], u['pais']
    if u.get('estado') in ('sin_licencia', 'cerrada', 'duplicada'): return ''   # «licenciada» (Perú) sí lleva análisis
    C = ctx(G, p)
    nom = u['nombre']
    fo, co, filas = frases_oferta(G, u, C, vecinas, amplio)
    fi, ci = frases_inv(G, u, C)
    ff, cf = frases_fund(G, u, C)
    fc = frases_ciudad(G, u, C, vecinas)
    fr_es = frases_ruct(G, u) if p == 'España' else []
    herm = hermana_es(G, u)
    par = parecidas(G, u, C)
    fa = filas_areas(G, u, C)
    if not (fo or fi or ff or fr_es or herm or par or fc): return ''
    cajas = (co + ci + cf)[:6]
    caj = ''.join(f'<li class="c{i % 6 + 1}"><span class="ico" aria-hidden="true">{a}</span><b>{e(b)}</b><span>{e(t)}</span></li>' for i, (a, b, t) in enumerate(cajas))
    cuerpo = ''
    if fo: cuerpo += f'<h3>Su oferta frente a {e(u.get("ciudad") or p)}</h3><p>{e(" ".join(fo))}</p>'
    if fi: cuerpo += f'<h3>Su investigación en contexto</h3><p>{e(" ".join(fi))}</p>'
    if ff: cuerpo += f'<p>{e(" ".join(ff))}</p>'
    if fc: cuerpo += f'<h3>{e(u.get("ciudad") or "")} en cifras</h3><p>{e(" ".join(fc))}</p>'
    if fr_es: cuerpo += f'<h3>Registro oficial</h3><p>{e(" ".join(fr_es))}</p>'
    cuerpo += herm
    ciu, reg = u.get('ciudad') or '', u.get('region') or ''
    if filas:
        cab = '<tr><th>Programa</th>' + (f'<th>En {e(ciu)}</th>' if ciu else '') + (f'<th>En {e(reg)}</th>' if reg and reg != ciu else '') + f'<th>En {e(p)}</th></tr>'
        cuerpo_t = ''.join('<tr><td>' + e(n) + '</td>' + (f'<td>{a}</td>' if ciu else '') + (f'<td>{b}</td>' if reg and reg != ciu else '') + f'<td>{fmt(c)}</td></tr>' for n, a, b, c in filas)
        cuerpo += (f'<details class="plegable"{" open" if len(filas) <= 4 else ""}><summary>Cuántas instituciones ofrecen sus programas</summary>'
                   f'<table class="inv-anos"><thead>{cab}</thead><tbody>{cuerpo_t}</tbody></table>'
                   f'<p class="sub">Instituciones del catálogo de AURZANE con un programa del mismo nombre (ella incluida). Primero, los menos comunes.</p></details>')
    if fa:
        cuerpo += ('<details class="plegable"><summary>Sus áreas de investigación frente a ' + e(p) + '</summary><table class="inv-anos"><thead><tr><th>Área</th><th>Su peso</th>'
                   f'<th>Media en {e(p)}</th><th>Puesto en el país</th></tr></thead><tbody>'
                   + ''.join(f'<tr><td>{e(c)}</td><td>{v} %</td><td>{pct_txt(m)}</td><td>{ordn(k)} de {fmt(len(C["res"]))}</td></tr>' for c, v, m, k in fa) + '</tbody></table></details>')
    cuerpo += tabla_alternativas(G, u, C, amplio) + tabla_ciudad(G, u, C, amplio) + tabla_lineas(G, u, C)
    if par:
        ps = G['PSLUG'][p]
        cuerpo += (f'<details class="plegable"><summary>Instituciones parecidas en {e(p)}</summary><ul class="cercanas">'
                   + ''.join(f'<li><a href="{G["BASE"]}{ps}/{v["slug"]}/">{e(v["nombre"])}</a><small>{e(t)}</small></li>' for v, t in par) + '</ul></details>')
    fuentes = ['oferta oficial de cada institución' if fo or filas else '', 'OpenAlex (CC0)' if fi or fa else '', 'Wikidata (CC0)' if ff or any('Wikidata' in x for x in fc) else '', 'RUCT del Ministerio de Ciencia, Innovación y Universidades' if fr_es or herm else '']
    return (f'<section class="card eter analisis-es"><h2>Qué distingue a {e(nom)}</h2>'
            + (f'<ul class="eter-cajas">{caj}</ul>' if caj else '') + cuerpo
            + f'<p class="sub">Calculado por AURZANE comparando esta institución con las demás de su ciudad, su región y su país. Fuentes: {e(", ".join(x for x in fuentes if x))}.</p></section>')


_RX_Q = re.compile(r'<(script|style|noscript|svg|nav|header|footer|aside|form|template)\b[^>]*>.*?</\1>', re.S | re.I)


def datos_de(h):
    """Datos propios de una página tal como los cuenta calidad/valor.py (listas sin enlace, filas de tabla y <dd> dentro de <main>)."""
    m = re.search(r'<main\b[^>]*>(.*)</main>', h, re.S | re.I)
    s = _RX_Q.sub(' ', m.group(1) if m else h)
    return (sum(1 for li in re.findall(r'<li\b[^>]*>(.*?)</li>', s, re.S | re.I) if '<a ' not in li and len(re.sub(r'<[^>]+>', ' ', li).split()) >= 2)
            + len(re.findall(r'<tr\b', s, re.I)) + len(re.findall(r'<dd\b', s, re.I)))
