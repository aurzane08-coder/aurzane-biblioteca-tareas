# -*- coding: utf-8 -*-
"""Lo que ya tiene la ficha española y faltaba en las fichas en inglés y en portugués (23/12/2026, informe de calidad):
  - bloque_oficial(G, u, clave, lg): «en cifras oficiales» (estadística nacional de nacionales.json, ETER, DEMRE...), con las
    mismas cifras y reglas que bloque_eter() de gen.py. No se traduce el texto español: se escribe desde las cifras en bruto
    (_eter_datos(...)['app']) con frases propias de cada idioma.
  - sobre_en(G, u, clave): «About», el resumen ORIGINAL de la Wikipedia en inglés (no la traducción), año de fundación y
    estudiantes de Wikidata, con su licencia.
  - datos_propios(...): cuenta de datos reales de una ficha, para decidir si va a Google (ver intl.py y en.py).
Cifras grandes redondeadas a la baja como en el resto de AURZANE."""
import html, re, urllib.parse

E = lambda s: html.escape(str(s or ''), quote=True)


def num(n, lg):
    return f'{n:,}' if lg == 'en' else f'{n:,}'.replace(',', '.')


def _abajo(n):
    return n if n < 100 else (n // 10 * 10 if n < 1000 else n // 1000 * 1000)


def aprox(n, lg):
    return num(n, lg) if _abajo(n) == n else num(_abajo(n), lg) + '+'


def mas(n, lg):
    return num(n, lg) if _abajo(n) == n else ('over ' if lg == 'en' else 'mais de ') + num(_abajo(n), lg)


def dec(x, lg):
    return str(x) if lg == 'en' else str(x).replace('.', ',')


# fuente nacional -> (nombre, licencia, qué cuenta «estudiantes», explicación) en cada idioma
FUENTES = {
    'br': {'en': ('INEP, Higher Education Census (Brazilian Ministry of Education)', 'CC BY 4.0, open data of the Government of Brazil', 'undergraduate students',
                  'Enrolled in undergraduate courses, on campus and online; postgraduate students are not counted.'),
           'pt': ('INEP, Censo da Educação Superior (Ministério da Educação)', 'CC BY 4.0, dados abertos do Governo Federal', 'estudantes de graduação',
                  'Matriculados em cursos de graduação, presenciais e a distância; a pós-graduação não entra na conta.')},
    'gb': {'en': ('HESA, Higher Education Statistics Agency (Jisc)', 'CC BY 4.0', 'students', 'All higher education levels (undergraduate, master\'s and doctorate), full-time and part-time.')},
    'es': {'en': ('SIIU, university student statistics of the Spanish Ministry of Science, Innovation and Universities', 'reuse allowed with attribution (Spanish Law 37/2007)',
                  'bachelor\'s and master\'s students', 'Enrolled in official bachelor\'s and master\'s degrees.')},
    'fr': {'en': ('SISE, French Ministry of Higher Education', 'Licence Ouverte (Etalab)', 'students', 'Enrolled students.')},
    'nl': {'en': ('DUO, Dutch Ministry of Education (Open Onderwijsdata)', 'CC0', 'students', 'Enrolled students.')},
    'it': {'en': ('USTAT, Italian Ministry of University and Research', 'IODL 2.0', 'students', 'Enrolled students.')},
}
SIGLA = {'br': 'INEP', 'gb': 'HESA', 'es': 'SIIU', 'fr': 'SISE', 'nl': 'DUO', 'it': 'USTAT', 'mx': 'ANUIES', 'co': 'SNIES', 'cl': 'DEMRE', 'ca': 'Statistics Canada', 'de': 'Destatis', 'au': 'the Department of Education'}
PAIS_EN = {'Brasil': 'Brazil', 'España': 'Spain', 'Reino Unido': 'the UK', 'Irlanda': 'Ireland', 'Francia': 'France', 'Italia': 'Italy', 'Países Bajos': 'the Netherlands',
           'Canadá': 'Canada', 'Australia': 'Australia', 'Nueva Zelanda': 'New Zealand', 'Alemania': 'Germany', 'Estados Unidos': 'the US'}
ETER_LIC = {'en': 'European Tertiary Education Register, now EHESO, European Commission; licence CC BY 4.0',
            'pt': 'European Tertiary Education Register, hoje EHESO, Comissão Europeia; licença CC BY 4.0'}
# rasgos de ETER (códigos en bruto de _eter_datos(...)['app']['et'])
ET_TXT = {
    'en': {'tit': {0: 'Public', 1: 'Private', 2: 'Private, government-dependent'}, 'cat': {1: 'University', 2: 'University of applied sciences'},
           'gmax': {3: 'Awards doctorates', 2: 'Degrees up to master\'s level', 1: 'Degrees up to bachelor\'s level', 0: 'Short-cycle higher education'},
           'inv': 'Carries out research', 'hosp': 'Has a university hospital', 'dist': {2: 'Almost all teaching is online', 1: 'A lot of online teaching'}, 'fund': 'Founded in {}'},
}


def _periodo(fu, cur, lg):
    """(«Year 2024», «in 2024»)"""
    t = (fu or {}).get('periodo') or 'curso'
    if lg == 'en':
        if t == 'año': return f'Year {cur}', f'in {cur}'
        if t == 'ciclo escolar': return f'School year {cur}', f'in the {cur} school year'
        return f'Academic year {cur}', f'in the {cur} academic year'
    if t == 'año': return f'Ano {cur}', f'em {cur}'
    return f'Ano letivo {cur}', f'no ano letivo {cur}'


def _puesto(G, u, clave, x, lg):
    nc = x['nac']
    lst = (G['_NAC_PUESTO'].get((clave.split('/')[0], nc['f'])) if nc else G['_ETER_PUESTO'].get(clave.split('/')[0])) or []
    if clave not in lst or len(lst) < 5: return ''
    k = lst.index(clave) + 1; n = len(lst)
    de = SIGLA.get(nc['f'], 'the official source') if nc else 'ETER'
    p = PAIS_EN.get(u['pais'], u['pais'])
    if lg == 'en':
        if k <= 10: return f'By number of students it is No. {k} of the {num(n, lg)} institutions in {p} with {de} data on AURZANE.'
        if k <= n / 2: return f'By number of students it is in the top half of the {num(n, lg)} institutions in {p} with {de} data on AURZANE.'
        return f'It is one of the smallest of the {num(n, lg)} institutions in {p} with {de} data on AURZANE, which usually means small groups.'
    if k <= 10: return f'Pelo número de estudantes, é a {k}ª das {num(n, lg)} instituições do Brasil com dados do {de} na AURZANE.'
    if k <= n / 2: return f'Pelo número de estudantes, está na metade superior das {num(n, lg)} instituições do Brasil com dados do {de} na AURZANE.'
    return f'É uma das menores das {num(n, lg)} instituições do Brasil com dados do {de} na AURZANE, o que costuma significar turmas pequenas.'


def datos_oficiales(G, u, clave, lg):
    """(cajas, frases, fuente_html, etiquetas) o None. Mismas cifras que la ficha española."""
    try: x = G['_eter_datos'](u, clave)
    except Exception: return None
    if not x or len(x['cajas']) < 2: return None   # la misma regla que la ficha española
    A = dict(x['app']['v']); AE = x['app']['e']; nc = x['nac']; fu = x['fu'] or {}; anio = x['anio']
    en = lg == 'en'
    ft = (FUENTES.get(nc['f']) or {}).get(lg) if nc else None
    cur = (nc.get('curso') or fu.get('curso') or '') if nc else str(anio or '')
    P, en_p = _periodo(fu, cur, lg) if nc else ((f'Year {anio}', f'in {anio}') if en else (f'Ano {anio}', f'em {anio}'))
    de_eter = (f' ETER data, {anio}.' if en else f' Dado do ETER, {anio}.') if nc else ''
    est_txt = (ft[2] if ft else ('students' if en else 'estudantes')) if nc else ("bachelor's and master's students" if en else 'estudantes de graduação e mestrado')
    cajas, fr = [], []
    est = A.get('est') or 0
    if est: cajas.append(('🎓', aprox(est, lg), est_txt, ((ft[3] + ' ' if ft else '') + P + '.') if nc else ('Enrolled in short-cycle, bachelor\'s and master\'s degrees.' if en else 'Matriculados em cursos curtos, graduação e mestrado.')))
    doc = A.get('doc') or AE.get('doc') or 0
    if doc: cajas.append(('🔬', aprox(doc, lg), 'doctoral students' if en else 'doutorandos', ('Doing their PhD here.' if en else 'Fazem o doutorado aqui.') + (de_eter if AE.get('doc') else (' ' + P + '.' if nc else ''))))
    if A.get('int'): cajas.append(('🌍', f'{A["int"]}%', 'international students' if en else 'estudantes internacionais', f'{A["int"]} out of every 100 students came from another country to study here.' if en else f'{A["int"]} de cada 100 estudantes vieram de outro país.'))
    if A.get('ext'): cajas.append(('🌍', f'{A["ext"]}%', 'students from other countries' if en else 'estudantes de outros países', f'{A["ext"]} out of every 100 bachelor\'s and master\'s students have another nationality.' if en else f'{A["ext"]} de cada 100 estudantes têm outra nacionalidade.'))
    if A.get('muj'): cajas.append(('👩‍🎓', f'{A["muj"]}%', 'of its students are women' if en else 'dos estudantes são mulheres', (f'{A["muj"]} out of every 100 students are women. {P}.' if en else f'{A["muj"]} de cada 100 estudantes são mulheres. {P}.')))
    if A.get('plz'): cajas.append(('🪑', aprox(A['plz'], lg), 'first-year places' if en else 'vagas para o primeiro ano', f'Places offered {en_p}.' if en else f'Vagas oferecidas {en_p}.'))
    if A.get('nue'): cajas.append(('🆕', aprox(A['nue'], lg), 'new students' if en else 'ingressantes', f'Started studying here {en_p}.' if en else f'Começaram a estudar aqui {en_p}.'))
    if A.get('spl') is not None:
        nn = nc or {}
        cajas.append(('🎯', dec(A['spl'], lg), 'applications per place' if en else 'inscrições por vaga',
                      (f'It received {mas(nn.get("sol") or 0, lg)} applications for {mas(nn.get("plz") or 0, lg)} places. {P}.' if en else
                       f'Recebeu {mas(nn.get("sol") or 0, lg)} inscrições para {mas(nn.get("plz") or 0, lg)} vagas. {P}.')))
    if A.get('adm') is not None and nc:
        cajas.append(('🎯', f'{A["adm"]}%', 'of applicants were admitted' if en else 'dos candidatos foram admitidos',
                      f'{mas(nc.get("sol") or 0, lg)} applied and {mas(nc.get("adm") or 0, lg)} were admitted. {P}.' if en else f'{mas(nc.get("sol") or 0, lg)} se inscreveram e {mas(nc.get("adm") or 0, lg)} foram admitidos. {P}.'))
    tit = A.get('tit') or AE.get('tit') or 0
    if tit: cajas.append(('📜', aprox(tit, lg), 'graduates in a year' if en else 'concluintes em um ano', (f'Got their degree {en_p}.' if en else f'Concluíram o curso {en_p}.') if A.get('tit') and nc else (('Finish a bachelor\'s or master\'s degree in the reference year.' if en else 'Concluem graduação ou mestrado no ano de referência.') + de_eter)))
    if A.get('egr') and not tit: cajas.append(('🏁', aprox(A['egr'], lg), 'finished their studies in a year' if en else 'terminaram os estudos em um ano', f'Finished their studies {en_p}.' if en else f'Terminaram os estudos {en_p}.'))
    if A.get('ead'): cajas.append(('💻', f'{A["ead"]}%', 'study online' if en else 'estudam a distância', f'{A["ead"]} out of every 100 students take their course online, without going to class every day. {P}.' if en else f'{A["ead"]} de cada 100 estudantes fazem o curso a distância, sem ir às aulas todos os dias. {P}.'))
    pdi = A.get('pdi') or AE.get('pdi') or 0
    if pdi:
        fte = A.get('fte') or AE.get('fte')
        nac_pdi = bool(A.get('pdi') and nc)
        cajas.append(('👩‍🏫', aprox(pdi, lg), ('teachers' if en else 'professores') if nac_pdi else ('academic staff' if en else 'professores e pesquisadores'),
                      (('Teaching staff, full-time or part-time.' if en else 'Docentes que dão aula aqui, em tempo integral ou parcial.') + f' {P}.') if nac_pdi else
                      (('Teaching and research staff' if en else 'Pessoal docente e pesquisador') + ((' (full-time equivalent).' if en else ' (em tempo integral equivalente).') if fte else '.') + de_eter)))
    if A.get('pdr'): cajas.append(('🎖️', f'{A["pdr"]}%', 'of its teachers hold a PhD' if en else 'dos professores são doutores', f'{A["pdr"]} out of every 100 teachers have a doctorate.' if en else f'{A["pdr"]} de cada 100 professores têm doutorado.'))
    if A.get('rat'): cajas.append(('🧑‍🤝‍🧑', f'about {A["rat"]}' if en else f'cerca de {A["rat"]}', 'students per teacher' if en else 'estudantes por professor',
                                   'Counting all teaching staff. The fewer, the easier it is to get personal attention.' if en else 'Contando todo o corpo docente. Quanto menos, mais fácil ter atenção individual.'))
    if len(cajas) < 2: return None
    nom = u['nombre']
    # 23/12/2026: frases cortas con las cifras propias y la comparación con su país y su ciudad (perfil.py); antes, frases largas
    # iguales en todas las fichas («According to the official data that the UK reports to the European Tertiary...»)
    pslug = clave.split('/')[0]
    if nc:
        sig = SIGLA.get(nc['f'], ft[0] if ft else fu.get('nombre', ''))
        if est:
            fr.append((f'{sig} counted {mas(est, lg)} {est_txt} at {nom} {en_p}' + (f', plus {mas(doc, lg)} doctoral students.' if A.get('doc') else '.')) if en else
                      (f'O {sig} contou {mas(est, lg)} {est_txt} em {nom} {en_p}' + (f', além de {mas(doc, lg)} doutorandos.' if A.get('doc') else '.')))
        nue, tt = nc.get('nue') or 0, nc.get('tit') or 0
        if nue >= 20 and tt >= 20:
            r = round(tt / nue * 100)
            fr.append((f'About {num(_abajo(nue), lg)} new students start each year and {num(_abajo(tt), lg)} graduate'
                       + (f', roughly {r} graduates for every 100 newcomers.' if 20 <= r <= 150 else '.')) if en else
                      (f'Cerca de {num(_abajo(nue), lg)} novos estudantes entram por ano e {num(_abajo(tt), lg)} se formam'
                       + (f', uns {r} formados para cada 100 ingressantes.' if 20 <= r <= 150 else '.')))
        sol, plz = nc.get('sol') or 0, nc.get('plz') or 0
        if sol and plz and sol >= 20 and 0.2 <= sol / plz <= 60:
            r = sol / plz
            fr.append((f'With {dec(round(r, 1), lg)} applications per place, getting in is very competitive.' if r >= 5 else f'With {dec(round(r, 1), lg)} applications per place, competition is moderate.' if r >= 1.5
                       else f'With {dec(round(r, 2), lg)} applications per place, there is usually room for almost everyone who applies.') if en else
                      (f'Com {dec(round(r, 1), lg)} inscrições por vaga, a disputa é alta.' if r >= 5 else f'Com {dec(round(r, 1), lg)} inscrições por vaga, a concorrência é média.' if r >= 1.5
                       else f'Com {dec(round(r, 2), lg)} inscrições por vaga, costuma haver lugar para quase todos.'))
        if A.get('ead') and A['ead'] >= 50:
            fr.append(f'Most of its students ({A["ead"]}%) study online.' if en else f'A maioria dos seus estudantes ({A["ead"]}%) estuda a distância.')
        f_ = nc['f']
        est_de = lambda v: (G['NAC'].get(f'{pslug}/{v["slug"]}') or {}).get('est') if (G['NAC'].get(f'{pslug}/{v["slug"]}') or {}).get('f') == f_ else 0
        fuente_t = SIGLA.get(f_, 'official')
    else:
        if est:
            fr.append(f'{nom} reported {mas(est, lg)} bachelor\'s and master\'s students' + (f' and {mas(doc, lg)} doctoral students' if doc else '') + f' to ETER for {anio}.')
        elif pdi:
            fr.append(f'{nom} reported {mas(pdi, lg)} academic staff to ETER for {anio}.')
        est_de = lambda v: (G['ETER'].get(f'{pslug}/{v["slug"]}') or {}).get('estudiantes') or 0
        fuente_t = 'ETER'
    if est:
        import perfil as _PF
        p_ = _PF.frase_tamano(G, u, est, lg, PAIS_EN.get(u['pais'], u['pais']) if en else 'Brasil', u.get('ciudad') or '', est_de, fuente_t)
        if p_: fr.append(p_)
    if nc and x['usa_eter'] and en: fr.append(f'Graduates and staff: ETER, {anio}.')
    et = x['app']['et']; T = ET_TXT.get(lg) or {}
    etq = []
    if T:
        if et.get('fund'): etq.append(T['fund'].format(et['fund']))
        for k in ('tit', 'cat', 'gmax'):
            if et.get(k) is not None and T[k].get(et[k]): etq.append(T[k][et[k]])
        if et.get('inv'): etq.append(T['inv'])
        if et.get('hosp'): etq.append(T['hosp'])
        if et.get('dist'): etq.append(T['dist'].get(et['dist'], ''))
    eter_f = f'<a href="https://www.eter-project.com" target="_blank" rel="noopener">ETER</a>, {"year" if en else "ano"} {anio} ({ETER_LIC[lg]})'
    if nc:
        nm, lic = (ft[0], ft[1]) if ft else (fu.get('nombre', ''), fu.get('licencia', ''))
        fuente = (f'{"Source" if en else "Fonte"}: <a href="{E(fu.get("url"))}" target="_blank" rel="noopener">{E(nm)}</a>, {E(P[:1].lower() + P[1:])}'
                  + (f' ({"licence" if en else "licença"}: {E(lic)})' if lic else '') + '.'
                  + ((f' Graduates, staff and labels: {eter_f}.' if en else f' Concluintes, professores e etiquetas: {eter_f}.') if x['usa_eter'] or x['etq_eter'] else ''))
    else:
        fuente = f'{"Source" if en else "Fonte"}: {eter_f}.'
    fuente += (' Updated automatically every month. AURZANE rounds large figures down; percentages are calculated from those data.' if en else
               ' Atualizado automaticamente todo mês. A AURZANE arredonda para baixo os números grandes; as porcentagens são calculadas com esses dados.')
    return cajas, fr, fuente, [t for t in etq if t]


def bloque_oficial(G, u, clave, lg):
    d = datos_oficiales(G, u, clave, lg)
    if not d: return ''
    cajas, fr, fuente, etq = d
    lis = ''.join(f'<li class="c{k % 6 + 1}"><span class="ico" aria-hidden="true">{i}</span><b>{E(c)}</b><span>{E(t)}</span>{f"<small>{E(s)}</small>" if s else ""}</li>'
                  for k, (i, c, t, s) in enumerate(cajas))
    et = ('<ul class="eter-etq">' + ''.join(f'<li>{E(t)}</li>' for t in etq) + '</ul>') if etq else ''
    h2 = f'{E(u["nombre"])} in official figures' if lg == 'en' else f'{E(u["nombre"])} em números oficiais'
    return (f'<section class="card eter" id="{"official-figures" if lg == "en" else "numeros-oficiais"}"><h2>{h2}</h2><p>{E(" ".join(fr))}</p>'
            f'<ul class="eter-cajas">{lis}</ul>{et}<p class="fuente" style="margin:12px 0 0">{fuente}</p></section>')


def sobre_en(G, u, clave, ya_est=False):
    """«About»: resumen original de la Wikipedia en inglés + fundación y estudiantes (Wikidata)."""
    x = (G['UINFO'].get(clave) or {})
    if not x.get('q'): return ''
    filas = []
    if x.get('fund') and not (ya_est and (G['ETER'].get(clave) or {}).get('fundacion')): filas.append(('Founded', str(x['fund'])))   # ETER ya lo pone en sus etiquetas
    if x.get('est') and not ya_est: filas.append(('Students', mas(x['est'], 'en')))
    txt = wiki_txt(G, clave)
    if not (txt or filas): return ''
    return _sobre(u, x, txt, filas)


def wiki_txt(G, clave):
    """Resumen original de la Wikipedia en inglés, si no lo comparte con otra ficha."""
    x = (G['UINFO'].get(clave) or {})
    txt = (x.get('txt_en') or '').strip() if x.get('q') else ''
    if 'WIKI_N' not in G:   # el mismo artículo para varios campus (Carrington College, cadenas de escuelas...): sería texto repetido
        G['WIKI_N'] = {}
        for v in G['UINFO'].values():
            if isinstance(v, dict) and v.get('wiki_en'): G['WIKI_N'][v['wiki_en']] = G['WIKI_N'].get(v['wiki_en'], 0) + 1
    if txt and G['WIKI_N'].get(x.get('wiki_en'), 0) > 1: txt = ''
    return txt


def _sobre(u, x, txt, filas):
    leer = ' · '.join(f'<a href="https://{l}.wikipedia.org/wiki/{urllib.parse.quote(x["wiki_" + l].replace(" ", "_"))}" hreflang="{l}" lang="{l}" target="_blank" rel="noopener" style="text-decoration:none;font-weight:600">{n}</a>'
                      for l, n in (('en', 'English'), ('es', 'Spanish')) if x.get('wiki_' + l))
    dl = ('<dl class="datos">' + ''.join(f'<div><dt>{E(a)}</dt><dd>{E(b)}</dd></div>' for a, b in filas) + '</dl>') if filas else ''
    fuente = 'Sources: ' + ', '.join(z for z in (f'<a href="https://www.wikidata.org/wiki/{E(x["q"])}" target="_blank" rel="noopener" style="text-decoration:none;font-weight:600">Wikidata</a>',
                                              'summary from English Wikipedia (text licensed CC BY-SA 4.0)' if txt else '') if z) + '.'
    return (f'<section class="card sobre-uni" id="about-wiki"><h2>About {E(u["nombre"])}</h2>' + (f'<p>{E(txt)}</p>' if txt else '') + dl
            + (f'<p class="sub">Read more on Wikipedia: {leer}</p>' if leer else '') + f'<p class="sub">{fuente}</p></section>')


def n_datos(html_):
    """Datos reales de un bloque: cifras (<dd>, cajas), elementos de lista sin enlace y filas de tabla, como cuenta calidad/valor.py."""
    lis = sum(1 for li in re.findall(r'<li\b[^>]*>(.*?)</li>', html_, re.S) if '<a ' not in li and len(re.sub(r'<[^>]+>', ' ', li).split()) >= 2)
    return lis + len(re.findall(r'<tr\b', html_)) + len(re.findall(r'<dd\b', html_))


# ---------------------------------------------------------------- qué fichas en inglés y portugués van a Google (23/12/2026)
# Regla de Adrian: mejorar antes que quitar. Una ficha va a Google si muestra al menos MIN_DATOS datos reales (cifras oficiales,
# programas, investigación, resumen «About»). Si un informe de calidad POSTERIOR a este cambio la marca como hecha en serie o casi
# duplicada (y no tiene impresiones en Google), sale de Google (noindex,follow y fuera del sitemap) y se queda fuera aunque el informe
# siguiente ya no la mida, hasta que tenga más datos que cuando la marcó (univ/data/fuera_idiomas.json: {url: datos entonces}).
# Así no entra y sale de Google cada semana. Nunca se borra ninguna página.
import json as _json, os as _os
MIN_DATOS = 5   # menos de 5 datos reales: casi vacía. El resto lo decide el detector de calidad (informe semanal)
DESDE = '2026-12-24'   # los informes anteriores midieron las fichas sin las cifras oficiales: no cuentan
_RAIZ = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..'))


# 23/12/2026 (Adrian): interruptor univ/data/devolver_a_google.json. Con «devolver»: false (hasta la respuesta de AdSense) lo que hoy está
# fuera de Google se queda fuera aunque mejore, y solo sale de Google lo que el informe marque como casi duplicado (no lo «en serie»
# ni lo «casi vacío»). Con true vuelve la regla de siempre: vuelve a Google lo que tenga más datos que cuando salió.
def devolver():
    try: return bool(_json.load(open(_os.path.join(_RAIZ, 'univ', 'data', 'devolver_a_google.json'), encoding='utf-8')).get('devolver'))
    except Exception: return False


DEVOLVER = devolver()


def informe_flojas():
    try:
        inf = _json.load(open(_os.path.join(_RAIZ, 'calidad', 'informe.json'), encoding='utf-8'))
        imp = inf.get('impresiones') or {}
        if (inf.get('fecha') or '') < DESDE or (inf.get('metodo_v') or 1) < 2: return set(), imp   # medidor antiguo: duplicadas falsas
        L = inf.get('listas') or {}
        if not DEVOLVER: return set(L.get('duplicada') or []), imp
        return set(L.get('duplicada') or []) | set(L.get('plantilla') or []) | set(L.get('vacia') or []), imp
    except Exception: return set(), {}


def cargar_fuera(datos):
    try: return _json.load(open(_os.path.join(datos, 'fuera_idiomas.json'), encoding='utf-8'))
    except Exception: return {}


def guardar_fuera(datos, est, prefijos):
    """Guarda el estado de las URL que empiezan por estos prefijos, sin tocar las demás."""
    previo = {k: v for k, v in cargar_fuera(datos).items() if not k.startswith(tuple(prefijos))}
    previo.update(est)
    _json.dump(dict(sorted(previo.items())), open(_os.path.join(datos, 'fuera_idiomas.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)


def decidir(url, puntos, est, flojas, imp):
    """True = fuera de Google. est se actualiza en el sitio."""
    if imp.get(url): est.pop(url, None); return puntos < 3   # con impresiones se mejora, no se quita
    if url in flojas: est[url] = puntos; return True
    if not DEVOLVER:   # interruptor apagado: lo que está fuera sigue fuera aunque tenga datos nuevos (y queda anotado)
        if url in est:
            if est[url] is None or est[url] < 0: est[url] = puntos
            return True
        if puntos < MIN_DATOS: est[url] = puntos; return True
        return False
    if url in est:
        if est[url] is None or est[url] < 0: est[url] = puntos; return True   # semilla: marcada por la medición del 23/12/2026
        if puntos > est[url]: est.pop(url); return puntos < MIN_DATOS   # tiene datos nuevos: vuelve y el informe la juzga otra vez
        return True
    return puntos < MIN_DATOS
