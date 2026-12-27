"""Fichas de NEXUS en otros idiomas (21/12/2026), armadas con datos como las de EE. UU. (no las traduce la IA):
  - Brasil en portugués:             nexus.aurzane.com/pt/universidades/brasil/<slug>/   (datos del Censo da Educação Superior, INEP)
  - Reino Unido, Irlanda, Australia,  nexus.aurzane.com/en/universities/<país>/<slug>/   (Discover Uni en Reino Unido, OpenAlex)
    Nueva Zelanda y Canadá en inglés
Solo se generan las fichas con datos propios suficientes (10 o más carreras, o la sección de investigación de OpenAlex), para no
publicar en otro idioma páginas casi vacías o casi iguales (AdSense). Cada una enlaza con hreflang con su ficha en español.
elegibles(G) se llama antes de generar las fichas españolas (para poner sus enlaces de idioma); generar(G) al final."""
import os, re, json, html, collections, urllib.parse
import cifras_idiomas as CI
import perfil as PF
import contexto as CTX

E = lambda s: html.escape(str(s or ''), quote=True)
SITIO = 'https://nexus.aurzane.com'
PAISES = {   # país (como en NEXUS) -> (idioma, ruta, nombre en ese idioma, código)
    'Brasil': ('pt', '/pt/universidades/brasil/', 'Brasil', 'BR'),
    'Reino Unido': ('en', '/en/universities/united-kingdom/', 'the United Kingdom', 'GB'),
    'Irlanda': ('en', '/en/universities/ireland/', 'Ireland', 'IE'),
    'Australia': ('en', '/en/universities/australia/', 'Australia', 'AU'),
    'Nueva Zelanda': ('en', '/en/universities/new-zealand/', 'New Zealand', 'NZ'),
    'Canadá': ('en', '/en/universities/canada/', 'Canada', 'CA'),
}
CORTO = {'the United Kingdom': 'UK'}
# áreas de investigación (investigacion.json las guarda en español)
CAMPO = {
    'Ciencias agrarias y biológicas': ('Agricultural and biological sciences', 'Ciências agrárias e biológicas'), 'Artes y humanidades': ('Arts and humanities', 'Artes e humanidades'),
    'Bioquímica, genética y biología molecular': ('Biochemistry, genetics and molecular biology', 'Bioquímica, genética e biologia molecular'),
    'Empresa, gestión y contabilidad': ('Business, management and accounting', 'Negócios, gestão e contabilidade'), 'Ingeniería química': ('Chemical engineering', 'Engenharia química'),
    'Química': ('Chemistry', 'Química'), 'Informática': ('Computer science', 'Ciência da computação'), 'Ciencias de la decisión': ('Decision sciences', 'Ciências da decisão'),
    'Ciencias de la Tierra y planetarias': ('Earth and planetary sciences', 'Ciências da Terra e planetárias'), 'Economía y finanzas': ('Economics and finance', 'Economia e finanças'),
    'Energía': ('Energy', 'Energia'), 'Ingeniería': ('Engineering', 'Engenharia'), 'Ciencias ambientales': ('Environmental science', 'Ciências ambientais'),
    'Inmunología y microbiología': ('Immunology and microbiology', 'Imunologia e microbiologia'), 'Ciencia de materiales': ('Materials science', 'Ciência dos materiais'),
    'Matemáticas': ('Mathematics', 'Matemática'), 'Medicina': ('Medicine', 'Medicina'), 'Neurociencia': ('Neuroscience', 'Neurociência'), 'Enfermería': ('Nursing', 'Enfermagem'),
    'Farmacología y farmacia': ('Pharmacology and pharmacy', 'Farmacologia e farmácia'), 'Física y astronomía': ('Physics and astronomy', 'Física e astronomia'),
    'Psicología': ('Psychology', 'Psicologia'), 'Ciencias sociales': ('Social sciences', 'Ciências sociais'), 'Veterinaria': ('Veterinary science', 'Medicina veterinária'),
    'Odontología': ('Dentistry', 'Odontologia'), 'Profesiones sanitarias': ('Health professions', 'Profissões da saúde'),
}
REG_EN = {'Inglaterra': 'England', 'Escocia': 'Scotland', 'Gales': 'Wales', 'Irlanda del Norte': 'Northern Ireland', 'NSW': 'New South Wales', 'VIC': 'Victoria',
          'QLD': 'Queensland', 'WA': 'Western Australia', 'SA': 'South Australia', 'ACT': 'Australian Capital Territory', 'TAS': 'Tasmania', 'NT': 'Northern Territory'}
CIU_EN = {'Londres': 'London', 'Edimburgo': 'Edinburgh', 'Dublín': 'Dublin', 'Musselburgh (Edimburgo)': 'Musselburgh (Edinburgh)'}
MOD_PT = {'A distancia': 'A distância', 'En línea': 'A distância', 'Presencial': 'Presencial', 'Semipresencial': 'Semipresencial'}


def _sub_en():
    """Líneas de investigación: nombre original en inglés de OpenAlex (investigacion.py guarda la traducción española)."""
    try:
        t = open(os.path.join(os.path.dirname(__file__), '..', 'investigacion.py'), encoding='utf-8').read()
        return {es: en for en, es in re.findall(r"'([^']+)': '([^']+)'", t[t.find('SUB = {'):])}
    except Exception: return {}


def elegibles(G):
    """{(país, slug)} con datos suficientes, y el mapa de enlaces de idioma para las fichas españolas."""
    INVEST = G['INVEST']; rank_de = G['rank_de']; out = {}
    # 23/12/2026: si van a Google o no lo decide decidir(G) con los datos de cada ficha (antes, el informe de calidad de cada semana)
    # se publica cuando Adrian da el visto bueno a las muestras (archivo univ/intl.activo)
    if not os.path.exists(os.path.join(os.path.dirname(__file__), '..', 'intl.activo')) and not os.environ.get('INTL_PRUEBA'): return out
    for pais, (lg, ruta, _, _) in PAISES.items():
        for u in G['por_pais'].get(pais, []):
            r = rank_de(u); iid = r[5] if r and len(r) > 5 else None
            if len(u.get('carreras') or []) >= 10 or (iid and INVEST.get(iid, {}).get('campos')) or (u.get('cifras') or {}).get('matriculas'):
                url = SITIO + ruta + u['slug'] + '/'
                out[(pais, u['slug'])] = (lg, url, False)
    return out


def puntos(G, u, pais, lg):
    """Datos reales que muestra la ficha: cifras oficiales, carreras, áreas de investigación y el resumen «About»."""
    clave = f'{G["PSLUG"][pais]}/{u["slug"]}'
    d = CI.datos_oficiales(G, u, clave, lg)
    c = u.get('cifras') or {}
    p = len(d[0]) if d else (sum(1 for k in ('matriculas', 'ingressantes', 'concluintes', 'vagas', 'inscritos') if c.get(k)) if lg == 'pt' else 0)
    p += len(u.get('carreras') or [])
    r = G['rank_de'](u); iid = r[5] if r and len(r) > 5 else None
    x = (G['INVEST'].get(iid) or {}) if iid else {}
    p += len(x.get('campos') or []) + len(x.get('anos') or [])
    if lg == 'en' and CI.wiki_txt(G, clave): p += 3
    return p


def decidir(G):
    """23/12/2026: qué fichas van a Google (cifras_idiomas.decidir). Se llama antes de las fichas españolas, que solo enlazan
    con hreflang las que van a Google."""
    ELEG = G['INTL_ELEG']
    if not ELEG: return
    pref = [SITIO + r for _, r, _, _ in PAISES.values()]
    est = {k: v for k, v in CI.cargar_fuera(G['DATOS']).items() if k.startswith(tuple(pref))}
    flojas, imp = CI.informe_flojas()
    por = {(p, u['slug']): u for p in PAISES for u in G['por_pais'].get(p, [])}
    n = collections.Counter()
    for k, (lg, url, _) in list(ELEG.items()):
        f = CI.decidir(url, puntos(G, por[k], k[0], lg), est, flojas, imp)
        if G.get('NUCLEO_ON') and G['SITIO'] + G['BASE'] + G['PSLUG'][k[0]] + '/' + k[1] + '/' not in G['NUCLEO']: f = True   # 27/12/2026: núcleo de NEXUS
        ELEG[k] = (lg, url, f); n[(lg, f)] += 1
    CI.guardar_fuera(G['DATOS'], est, pref)
    print('INTL: fuera de Google ' + ', '.join(f'{lg} {n[(lg, True)]} de {n[(lg, True)] + n[(lg, False)]}' for lg in ('pt', 'en')) + f' (marcadas por un informe: {len(est)})')


def generar(G):
    INVEST = G['INVEST']; rank_de = G['rank_de']; UINFO = G['UINFO']; commons = G['commons']; iniciales = G['iniciales']
    PSLUG = G['PSLUG']; BASE = G['BASE']; V = G['V']; HOY = G['HOY']; _inv_pais = G['_inv_pais']
    SALIDA = os.path.normpath(os.path.join(G['SALIDA'], '..'))
    ELEG = G['INTL_ELEG']; SUB_EN = _sub_en(); URLS = []
    if not ELEG: print('INTL: pendiente de visto bueno (univ/intl.activo)'); return
    fmt = {'en': lambda n: f'{n:,}', 'pt': lambda n: f'{n:,}'.replace(',', '.')}

    def esc(ruta, contenido):
        p = os.path.join(SALIDA, ruta.lstrip('/')); os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w', encoding='utf-8').write(contenido)

    def url_es(u): return f'{SITIO}{BASE}{PSLUG[u["pais"]]}/{u["slug"]}/'

    def cabeza(lg, titulo, desc, canon, alt_es, og=None, jsonld=None, noindex=False):
        alts = (f'<link rel="alternate" hreflang="{lg}" href="{E(canon)}"><link rel="alternate" hreflang="es" href="{E(alt_es)}">'
                f'<link rel="alternate" hreflang="x-default" href="{E(canon if lg == "en" else alt_es)}">' if alt_es else f'<link rel="alternate" hreflang="{lg}" href="{E(canon)}">')
        loc = 'pt_BR' if lg == 'pt' else 'en_GB'
        return f'''<!DOCTYPE html>
<html lang="{'pt-BR' if lg == 'pt' else 'en'}" data-v="{V}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="aurzane-idiomas" content="no">
<script src="https://aurzane.com/aurzane-paleta.js"></script>
<title>{E(titulo)}</title>{'<meta name="robots" content="noindex,follow">' if noindex else ''}
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{E(canon)}">
{alts}
<meta property="og:title" content="{E(titulo)}"><meta property="og:description" content="{E(desc)}"><meta property="og:type" content="website">
<meta property="og:url" content="{E(canon)}"><meta property="og:image" content="{E(og or SITIO + BASE + 'og.jpg')}"><meta property="og:locale" content="{loc}">
<meta name="twitter:card" content="summary_large_image">
{f'<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>' if jsonld else ''}
{G['FUENTES']}
<link rel="stylesheet" href="{BASE}assets/univ.css?v={V}">
<meta name="google-adsense-account" content="{G['ADS']}">
{G['script_ads'](canon)}
</head>
<body class="nexus-{lg}">
'''

    def topbar(lg, pais, es_url):
        lg_, ruta, nom, _ = PAISES[pais]
        if lg == 'pt':
            return (f'<header class="topbar"><div class="wrap"><a class="brand" href="{ruta}">AUR<span class="z">Z</span>ANE<small>/ Universidades do Brasil</small></a>'
                    f'<nav class="topnav" id="topnav" aria-label="NEXUS"><a href="{ruta}">Universidades do Brasil</a><a class="cuenta" href="{E(es_url)}" hreflang="es" lang="es">Español</a></nav></div></header>\n')
        return (f'<header class="topbar"><div class="wrap"><a class="brand" href="{ruta}">AUR<span class="z">Z</span>ANE<small>/ Universities in {E(CORTO.get(nom, nom.replace("the ", "")))}</small></a>'
                f'<nav class="topnav" id="topnav" aria-label="NEXUS"><a href="{ruta}">Universities in {E(CORTO.get(nom, nom.replace("the ", "")))}</a><a href="/en/universities/united-states/">US universities</a><a href="/en/">Study in Spain</a>'
                f'<a class="cuenta" href="{E(es_url)}" hreflang="es" lang="es">Español</a></nav></div></header>\n')

    def pie(lg):
        if lg == 'pt':
            return (f'<footer><div class="wrap"><span>© {HOY.year} AURZANE NEXUS</span><span><a href="/pt/universidades/brasil/">Universidades do Brasil</a>'
                    f'<a href="{BASE}acerca/" hreflang="es">Fontes e método (em espanhol)</a><a href="https://aurzane.com/privacidad.html" hreflang="es">Privacidade</a></span></div></footer>'
                    f'<script src="{BASE}assets/univ.js?v={V}" defer></script></body></html>\n')
        return (f'<footer><div class="wrap"><span>© {HOY.year} AURZANE NEXUS</span><span><a href="/en/">Study in Spain</a><a href="/en/universities/united-states/">US universities</a>'
                f'<a href="{BASE}acerca/" hreflang="es">Sources and method (Spanish)</a><a href="https://aurzane.com/privacidad.html" hreflang="es">Privacy</a></span></div></footer>'
                f'<script src="{BASE}assets/univ.js?v={V}" defer></script></body></html>\n')

    def migas(partes):
        return '<p class="migas">' + '<span>/</span>'.join(f'<a href="{h}">{E(t)}</a>' if h else E(t) for t, h in partes) + '</p>'

    # ---------------------------------------------------------------- textos fijos por país (escritos una vez)
    ACCESO = {
        'Brasil': ('Como entrar numa universidade no Brasil',
                   '<p>A maioria das universidades públicas seleciona pelo <b>Sisu</b>, que usa a nota do <b>Enem</b>. Muitas instituições também têm vestibular próprio. '
                   'Nas privadas, o <b>ProUni</b> oferece bolsas integrais e parciais para estudantes de baixa renda com base no Enem, e o <b>Fies</b> financia parte da mensalidade.</p>'
                   '<p>Antes de se inscrever, confira no site oficial da instituição as datas, as vagas de cada curso e se o curso é presencial ou a distância.</p>'),
        'Reino Unido': ('Applying from outside the UK',
                        '<p>Undergraduate applications go through <b>UCAS</b>. The deadline is mid-October for Oxford, Cambridge and most medicine, dentistry and veterinary courses, and January for most other courses. '
                        'Postgraduate courses are usually applied for directly on the university\'s website.</p><p>Students from outside the UK and Ireland usually need a <b>Student visa</b>, which requires a '
                        'Confirmation of Acceptance for Studies (CAS) from the university, proof of English and proof of funds. International students pay international tuition fees, set by each university.</p>'),
        'Irlanda': ('Applying from outside Ireland',
                    '<p>Students from the EU usually apply for undergraduate courses through the <b>CAO</b> (Central Applications Office). Students from outside the EU normally apply <b>directly to the university</b>, '
                    'and most need a study visa or permission to stay, proof of English and proof of funds. Non-EU students pay international fees, set by each institution.</p>'),
        'Australia': ('Applying from outside Australia',
                      '<p>International students usually apply <b>directly to the university</b> or through an education agent; some states also have admission centres (UAC, VTAC, QTAC...). '
                      'You need a <b>Student visa (subclass 500)</b>, which requires a Confirmation of Enrolment in a course registered on <b>CRICOS</b>, health insurance (OSHC), proof of English and proof of funds.</p>'),
        'Nueva Zelanda': ('Applying from outside New Zealand',
                          '<p>International students apply <b>directly to the institution</b>. With an offer of place you can apply for a <b>student visa</b>, which requires proof of funds, '
                          'health and travel insurance and, for most courses, proof of English. Fees for international students are set by each institution.</p>'),
        'Canadá': ('Applying from outside Canada',
                   '<p>Applications go through each province\'s system or directly to the university: in Ontario, for example, through the <b>OUAC</b>. With a letter of acceptance from a '
                   '<b>Designated Learning Institution</b> you can apply for a <b>study permit</b>; most applicants also need a provincial attestation letter, proof of funds and proof of English or French.</p>'),
    }
    T = {
        'en': dict(prog='programme', progs='programmes', key='Key facts', pais='Country', ciudad='City', region='Region', tipo='Type', web='Website', fund='Founded',
                   est='Students', pub='Public', priv='Private', ver_es='Ver en español', otras='Other universities in', fuente='Sources', foto='Photo',
                   inv_t='What {n} researches', anos='Publications per year', ano='Year', pubs='Publications', citas='Citations received',
                   inv_sub='If you are interested in research or a postgraduate degree, the areas with more weight usually have more research groups, labs and active staff.'),
        'pt': dict(prog='curso', progs='cursos', key='Dados principais', pais='País', ciudad='Cidade', region='Estado', tipo='Categoria', web='Site', fund='Fundação',
                   est='Estudantes', pub='Pública', priv='Privada', ver_es='Ver em espanhol', otras='Outras instituições em', fuente='Fontes', foto='Foto',
                   inv_t='Em que pesquisa {n}', anos='Publicações por ano', ano='Ano', pubs='Publicações', citas='Citações recebidas',
                   inv_sub='Se você pensa em pesquisa ou pós-graduação, as áreas com mais peso costumam ter mais grupos, laboratórios e professores ativos.'),
    }

    def campo(c, lg): return (CAMPO.get(c) or (c, c))[0 if lg == 'en' else 1]

    def investigacion(u, lg, nomp):
        r = rank_de(u); iid = r[5] if r and len(r) > 5 else None
        x = INVEST.get(iid) if iid else None
        if not x or not x.get('campos'): return ''
        f = fmt[lg]; t = T[lg]; nom = E(u['nombre'])
        campos = [(campo(c, lg), v, c) for c, v in x['campos']]
        principal, peso, _ = campos[0]
        # 23/12/2026: frases propias de esta institución frente a su país y su ciudad (perfil.py); antes, una misma frase con otra cifra
        frases = PF.frases_investigacion(G, u, campos, lg, nomp if lg == 'en' else 'Brasil', u.get('ciudad_txt') or u.get('ciudad') or '')
        anos = sorted(x.get('anos') or [])
        if len(anos) >= 3 and anos[0][1] > 0:
            a0, a1 = anos[0], anos[-1]; cambio = round((a1[1] - a0[1]) / a0[1] * 100)
            if lg == 'en':
                frases.append(f'Its output is growing: from {f(a0[1])} works in {a0[0]} to {f(a1[1])} in {a1[0]} ({cambio}% more).' if cambio >= 10 else
                              f'It publishes less than a few years ago: from {f(a0[1])} works in {a0[0]} to {f(a1[1])} in {a1[0]}.' if cambio <= -10 else
                              f'It publishes steadily, about {f(round(sum(a[1] for a in anos) / len(anos)))} works a year since {a0[0]}.')
            else:
                frases.append(f'A produção está crescendo: de {f(a0[1])} trabalhos em {a0[0]} para {f(a1[1])} em {a1[0]} ({cambio}% a mais).' if cambio >= 10 else
                              f'Publica menos do que há alguns anos: de {f(a0[1])} trabalhos em {a0[0]} para {f(a1[1])} em {a1[0]}.' if cambio <= -10 else
                              f'Publica de forma estável, cerca de {f(round(sum(a[1] for a in anos) / len(anos)))} trabalhos por ano desde {a0[0]}.')
        barras = ''.join(f'<li><span>{E(c)}</span><b>{v} %</b><i style="--v:{max(4, v)}%"></i></li>' for c, v, _ in campos)
        lin = ''
        if lg == 'en':
            ls = [SUB_EN.get(l, l) for l in x.get('lineas') or []]
            if len(ls) > 1:
                lead = ('Its strongest research lines are', 'The topics it publishes on most are', 'Its most active research topics are')[PF._h(u['slug'], 3)]
                lin = f'<p>{lead} {E(", ".join(ls[:-1]))} and {E(ls[-1])}.</p>'
        tabla = ('<details><summary>' + t['anos'] + f'</summary><table class="inv-anos"><thead><tr><th>{t["ano"]}</th><th>{t["pubs"]}</th><th>{t["citas"]}</th></tr></thead><tbody>'
                 + ''.join(f'<tr><td>{a}</td><td>{f(p_)}</td><td>{f(c_)}</td></tr>' for a, p_, c_ in reversed(anos)) + '</tbody></table></details>') if anos else ''
        return (f'<section class="card investigacion"><h2>{t["inv_t"].format(n=nom)}</h2><p>{" ".join(frases)}</p><ul class="inv-campos">{barras}</ul>{lin}{tabla}'
                f'<p class="sub">{t["inv_sub"]} {"Source" if lg == "en" else "Fonte"}: <a href="https://openalex.org" target="_blank" rel="noopener">OpenAlex</a>.</p></section>')

    def cifras_pt(u):
        c = u.get('cifras') or {}
        if not c.get('matriculas'): return ''
        f = fmt['pt']
        filas = [('Estudantes matriculados', c['matriculas']), ('Ingressantes no último ano', c.get('ingressantes')), ('Concluintes no último ano', c.get('concluintes')),
                 ('Vagas oferecidas', c.get('vagas')), ('Inscrições recebidas', c.get('inscritos'))]
        dl = ''.join(f'<div><dt>{a}</dt><dd>{f(b)}</dd></div>' for a, b in filas if b)
        fr = [f'Segundo o último Censo da Educação Superior, {E(u["nombre"])} tem {f(c["matriculas"])} estudantes matriculados.']
        if c.get('vagas') and c.get('inscritos'):
            r = c['inscritos'] / c['vagas']
            fr.append(f'Recebeu {f(c["inscritos"])} inscrições para {f(c["vagas"])} vagas: cerca de {str(round(r, 1)).replace(".", ",")} por vaga, '
                      + ('ou seja, a disputa é alta.' if r >= 5 else 'uma concorrência média.' if r >= 1.5 else 'por isso costuma sobrar vaga.'))
        if c.get('concluintes'): fr.append(f'Todo ano se formam cerca de {f(c["concluintes"])} estudantes.')
        top = sorted([x for x in u.get('carreras') or [] if x.get('mat')], key=lambda x: -x['mat'])[:6]
        lista = ('<h3 style="margin-top:16px">Os cursos com mais estudantes</h3><ul class="inv-campos">' + ''.join(
            f'<li><span>{E(x["n"])}</span><b>{f(x["mat"])}</b><i style="--v:{max(4, round(x["mat"] / top[0]["mat"] * 100))}%"></i></li>' for x in top) + '</ul>') if len(top) >= 2 else ''
        return f'<section class="card investigacion cifras-censo"><h2>{E(u["nombre"])} em números</h2><p>{" ".join(fr)}</p><dl class="datos">{dl}</dl>{lista}<p class="sub">Fonte: Censo da Educação Superior (INEP).</p></section>'

    def top_cursos(u):
        top = sorted([x for x in u.get('carreras') or [] if x.get('mat')], key=lambda x: -x['mat'])[:6]
        if len(top) < 2: return ''
        f = fmt['pt']; tot = (u.get('cifras') or {}).get('matriculas') or 0
        return ('<section class="card investigacion cifras-censo"><h2>Os cursos com mais estudantes</h2>'
                + (f'<p>O seu maior curso reúne {round(top[0]["mat"] / tot * 100)}% dos estudantes.</p>' if tot and top[0]['mat'] <= tot else '') + '<ul class="inv-campos">' + ''.join(
                    f'<li><span>{E(x["n"])}</span><b>{f(x["mat"])}</b><i style="--v:{max(4, round(x["mat"] / top[0]["mat"] * 100))}%"></i></li>' for x in top) + '</ul>'
                '<p class="sub">Fonte: Censo da Educação Superior (INEP).</p></section>')

    def programas(u, lg):
        cs = u.get('carreras') or []
        if not cs: return ''
        t = T[lg]; f = fmt[lg]
        grupos = collections.OrderedDict()
        for c in sorted(cs, key=lambda c: c['n'].lower()):
            g = c.get('grupo') or ''
            if lg == 'en':
                g = ("Undergraduate degrees" if re.search(r'Grado|Bachelor|Licenciatura|^BA|^BSc', g, re.I) else "Postgraduate degrees" if re.search(r'M[áa]ster|Master|Posgrado|Postgrad', g, re.I)
                     else 'Doctoral degrees' if re.search(r'Doctor|PhD', g, re.I) else 'Foundation and other courses' if g else 'Programmes')
            if lg == 'pt' and g == 'Áreas y facultades': g = 'Áreas e centros'
            grupos.setdefault(g or ('Programmes' if lg == 'en' else 'Cursos'), []).append(c)
        ORD = ['Bacharelado', 'Licenciatura', 'Tecnológico', 'Undergraduate degrees', 'Foundation and other courses', 'Programmes', 'Cursos',
               'Mestrado', 'Mestrado profissional', 'Postgraduate degrees', 'Doutorado', 'Doctoral degrees']
        grupos = collections.OrderedDict(sorted(grupos.items(), key=lambda z: (ORD.index(z[0]) if z[0] in ORD else 50, -len(z[1]))))
        POS = re.compile(r'Mestrado|Doutorado|Postgraduate|Doctoral|Especializa', re.I)
        n_pos = sum(len(l) for g, l in grupos.items() if POS.search(g)); n_gr = len(cs) - n_pos
        def extra(c):
            p = []
            if lg == 'pt':
                m = [MOD_PT.get(x, x) for x in c.get('mod') or []]
                if c.get('campo'): p.append(c['campo'])
                if m: p.append(', '.join(m))
                if c.get('sedes'): p.append(', '.join(c['sedes'][:4]) + ('…' if len(c['sedes']) > 4 else ''))
            return f'<small>{E(" · ".join(p))}</small>' if p else ''
        if lg == 'en': h2 = f'{f(len(cs))} {t["progs"] if len(cs) != 1 else t["prog"]}'
        else:
            partes = ([f'{f(n_gr)} curso{"s" if n_gr != 1 else ""} de graduação'] if n_gr else []) + ([f'{f(n_pos)} de pós-graduação'] if n_pos else [])
            h2 = ' e '.join(partes)
        return (f'<section class="card" id="cursos"><h2>{h2}</h2>' + ''.join(
            f'<details class="grupo-des"{" open" if i == 0 and len(l) <= 25 else ""}><summary>{E(g)} <small>{len(l)}</small></summary><ul class="carreras">'
            + ''.join(f'<li><span>{E(c["n"])}</span>{extra(c)}</li>' for c in l) + '</ul></details>' for i, (g, l) in enumerate(grupos.items())) + '</section>')

    def intro_en(u, tipo, lugar, n, info, nomp):
        """23/12/2026: entrada propia de cada ficha (antes, «X is a higher education institution in Y, with N programmes listed in
        official data» en todas): qué tipo de centro es, desde cuándo, cuánta oferta tiene frente a su país y en qué se centra."""
        nom = u['nombre']
        clase = 'university' if re.search(r'universit', nom, re.I) else 'college' if re.search(r'college', nom, re.I) else 'institute' if re.search(r'institut', nom, re.I) else 'higher education institution'
        art = 'an' if (tipo.lower() or clase)[:1] in 'aeiou' else 'a'
        s = f'{nom} is {art} {tipo.lower() + " " if tipo else ""}{clase} in {lugar}' + (f', founded in {info["fund"]}.' if info.get('fund') else '.')
        cs = u.get('carreras') or []
        if n:
            pg = sum(1 for c in cs if re.search(r'M[áa]ster|Master|Posgrado|Postgrad|Doctor|PhD', c.get('grupo') or '', re.I))
            ug = sum(1 for c in cs if re.search(r'Grado|Bachelor|Licenciatura|^BA|^BSc', c.get('grupo') or '', re.I) and not re.search(r'M[áa]ster|Master|Posgrado|Postgrad|Doctor|PhD', c.get('grupo') or '', re.I))
            q = PF.frase_oferta(G, u, 'en', nomp)
            reparto = f' ({f(ug)} undergraduate and {f(pg)} postgraduate)' if ug and pg else ''
            s += f' It offers {f(n)} programme{"s" if n != 1 else ""}{reparto}' + (f', {q}.' if q else '.')
        else:
            r = rank_de(u); iid = r[5] if r and len(r) > 5 else None
            x = INVEST.get(iid) if iid else None
            if x and x.get('campos'):
                c0, v0 = x['campos'][0]
                s += f' Its research centres on {campo(c0, "en").lower()} ({v0}% of its papers).'
        return s

    hechas = collections.defaultdict(list)
    for pais, (lg, ruta, nomp, cc) in PAISES.items():
        t = T[lg]; f = fmt[lg]
        us = [dict(u) for u in G['por_pais'].get(pais, []) if (pais, u['slug']) in ELEG]
        if lg == 'en':
            for u in us: u['ciudad_es'] = u['ciudad']; u['region_es'] = u['region']; u['ciudad'] = CIU_EN.get(u['ciudad'], u['ciudad']); u['region'] = REG_EN.get(u['region'], u['region'])
        por_ciudad = collections.defaultdict(list)
        for u in us: por_ciudad[u['ciudad']].append(u)
        for u in us:
            canon = SITIO + ruta + u['slug'] + '/'; es = url_es(u)
            info = UINFO.get(f'{PSLUG[pais]}/{u["slug"]}') or {}
            clave = f'{PSLUG[pais]}/{u["slug"]}'
            oficial = CI.bloque_oficial(G, u, clave, lg)   # 23/12/2026: «en cifras oficiales», como la ficha española
            sobre = CI.sobre_en(G, u, clave, ya_est=bool(oficial)) if lg == 'en' else ''
            tipo = (t['pub'] if u['tipo'] == 'Pública' else t['priv'] if u['tipo'] == 'Privada' else '')
            lugar = ', '.join(x for x in (u['ciudad'], u['region']) if x) or nomp
            n = len(u.get('carreras') or [])
            n_gr = sum(1 for c in u.get('carreras') or [] if not re.search(r'Mestrado|Doutorado|Especializa', c.get('grupo') or ''))
            if lg == 'pt':
                intro = f'{u["nombre"]} é uma instituição de ensino superior {("pública " if tipo == "Pública" else "privada ") if tipo else ""}em {lugar}' + (',' if n_gr else '')
                intro += (f' com {f(n_gr)} curso{"s" if n_gr != 1 else ""} de graduação registrado{"s" if n_gr != 1 else ""} nos dados oficiais do Ministério da Educação.') if n_gr else '.'
            else:
                intro = intro_en(u, tipo, lugar, n, info, nomp)
            datos = [(t['pais'], 'Brasil' if lg == 'pt' else nomp.replace('the ', '')), (t['ciudad'], u['ciudad']), (t['region'], u['region']), (t['tipo'], tipo)]
            if info.get('fund'): datos.append((t['fund'], str(info['fund'])))
            if info.get('est') and not ((u.get('cifras') or {}).get('matriculas') or f'{PSLUG[pais]}/{u["slug"]}' in G['NAC'] or (G['ETER'].get(f'{PSLUG[pais]}/{u["slug"]}') or {}).get('estudiantes')):
                datos.append((t['est'], f(info['est'])))
            dl = ''.join(f'<div><dt>{E(a)}</dt><dd>{E(b)}</dd></div>' for a, b in datos if b)
            if u.get('web'):
                dom = re.sub(r'^https?://(www\.)?', '', u['web']).rstrip('/')
                dl += f'<div><dt>{t["web"]}</dt><dd><a href="{E(u["web"])}" target="_blank" rel="noopener nofollow">{E(dom)}</a></dd></div>'
            vec = [v for v in por_ciudad.get(u['ciudad'], []) if v is not u][:6]
            cerca = (f'<section class="card"><h2>{t["otras"]} {E(u["ciudad"])}</h2><ul class="cercanas">' + ''.join(
                f'<li><a href="{ruta}{v["slug"]}/">{E(v["nombre"])}</a></li>' for v in vec) + '</ul></section>') if vec and u['ciudad'] else ''
            acc_t, acc_h = ACCESO[pais]
            fa = u.get('foto_archivo') or u.get('foto_ciudad')
            hf = f' style="--foto:url(\'{commons(fa, 960)}\')"' if fa else ''
            cred = f'<a class="credito-foto" href="https://commons.wikimedia.org/wiki/File:{urllib.parse.quote(fa.replace(" ", "_"))}" target="_blank" rel="noopener">📷 {t["foto"]}: Wikimedia Commons</a>' if fa else ''
            fuentes = ([('https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/censo-da-educacao-superior', 'Censo da Educação Superior (INEP)')] if pais == 'Brasil' else
                       [('https://discoveruni.gov.uk/', 'Discover Uni (HESA and Office for Students)')] if pais == 'Reino Unido' and n else [])
            fuentes += [('https://openalex.org', 'OpenAlex')] + ([(f'https://www.wikidata.org/wiki/{info["q"]}', 'Wikidata')] if info.get('q') else [])
            if oficial and pais != 'Brasil': fuentes.append(('https://www.eter-project.com', 'ETER (European Tertiary Education Register)'))
            if 'about-wiki' in sobre and info.get('wiki_en'): fuentes.append((f'https://en.wikipedia.org/wiki/{urllib.parse.quote(info["wiki_en"].replace(" ", "_"))}', 'Wikipedia (CC BY-SA 4.0)'))
            tit = (f'{u["nombre"]}: cursos, pesquisa e como entrar' if lg == 'pt' else f'{u["nombre"]}: programmes, research and how to apply')
            if len(tit) > 68: tit = u['nombre'] + (' | Universidades do Brasil' if lg == 'pt' and len(u['nombre']) < 40 else '')
            desc = intro[:157] + ('…' if len(intro) > 157 else '')
            jl = {'@context': 'https://schema.org', '@type': 'CollegeOrUniversity', 'name': u['nombre'], 'url': u.get('web') or canon,
                  'address': {k: v for k, v in {'@type': 'PostalAddress', 'addressLocality': u['ciudad'] or None, 'addressRegion': u['region'] or None, 'addressCountry': cc}.items() if v}}
            # 23/12/2026: contexto comparado (contexto.py): frente a las demás de su ciudad y su país, cada curso comparado y la ciudad
            ctx = CTX.pt_contexto(G, u, ELEG) if lg == 'pt' else CTX.en_contexto(G, u, pais, nomp, ELEG, ruta, SUB_EN, lambda c_: campo(c_, 'en'))
            cuerpo = ((oficial + top_cursos(u) if oficial else cifras_pt(u)) if lg == 'pt' else oficial + sobre) + programas(u, lg) + investigacion(u, lg, nomp) + ctx + f'<section class="card"><h2>{E(acc_t)}</h2>{acc_h}</section>'
            floja = ELEG[(pais, u['slug'])][2]
            h = (cabeza(lg, tit, desc, canon, None if floja else es, og=commons(fa, 1280) if fa else None, jsonld=jl, noindex=floja) + topbar(lg, pais, es) + f'''
<main><section class="hero ficha-h{' con-foto' if hf else ''}"{hf}><div class="wrap">{migas([(("Universidades do Brasil" if lg == "pt" else "Universities in " + CORTO.get(nomp, nomp.replace("the ", ""))), ruta), (u["nombre"], "")])}
<div class="fila" style="margin-top:16px"><span class="mono" aria-hidden="true">{E(iniciales(u["nombre"])[:5])}</span><div><h1 style="margin:0">{E(u["nombre"])}</h1></div></div>
<p class="lead" style="margin-top:14px">{E(intro)}</p>
<div class="acc">{f'<a class="btn btn-luz" href="{E(u["web"])}" target="_blank" rel="noopener nofollow">{"Site oficial" if lg == "pt" else "Official website"} ↗</a>' if u.get("web") else ''}<a class="btn btn-claro" href="{E(es)}" hreflang="es" lang="es">{t["ver_es"]}</a></div>
{cred}</div></section>
<div class="wrap"><div class="ficha"><div>{cuerpo}</div>
<aside><section class="card"><h2>{t["key"]}</h2><dl class="datos">{dl}</dl></section>{cerca}</aside></div>
<div class="fuente"><p style="margin:0 0 6px">{t["fuente"]}:</p><ul class="fuentes-l">{"".join(f'<li><a href="{E(a)}" target="_blank" rel="noopener">{E(b)}</a></li>' for a, b in fuentes)}</ul></div>
</div></main>''' + pie(lg))
            esc(ruta + u['slug'] + '/index.html', h); hechas[pais].append(u)
            if not floja: URLS.append(canon)
        # 23/12/2026: la misma institución estaba dos veces (gen.py, DUP_PARES): la ficha que sobra apunta con canónica a la buena
        for b, o, _ in G.get('DUP_PARES') or []:
            if o['pais'] != pais or (pais, b['slug']) not in ELEG or o['slug'] == b['slug']: continue
            destino = SITIO + ruta + b['slug'] + '/'
            txt = (f'Esta instituição aparecia duas vezes na AURZANE. Juntamos os seus dados numa só página: <a href="{ruta}{b["slug"]}/">{E(b["nombre"])}</a>.' if lg == 'pt' else
                   f'This institution was listed twice on AURZANE. We have merged its data into one page: <a href="{ruta}{b["slug"]}/">{E(b["nombre"])}</a>.')
            esc(ruta + o['slug'] + '/index.html', cabeza(lg, o['nombre'], txt.split('<a')[0].strip(), destino, None) + topbar(lg, pais, url_es(b))
                + f'<main><section class="hero"><div class="wrap"><h1>{E(o["nombre"])}</h1></div></section><div class="wrap" style="padding-top:28px">'
                  f'<section class="card aviso-estado"><p class="aviso">{txt}</p></section></div></main>' + pie(lg))
        # portada del país, por regiones
        if hechas[pais]:
            por_r = collections.defaultdict(list)
            for u in hechas[pais]: por_r[u['region'] or ('Outros' if lg == 'pt' else 'Other')].append(u)
            secs = ''.join(f'<details class="grupo-des"{" open" if i == 0 else ""}><summary>{E(r)} <small>{len(l)}</small></summary><ul class="cercanas">' + ''.join(
                f'<li><a href="{ruta}{u["slug"]}/">{E(u["nombre"])}</a><small>{E(u["ciudad"] or "")}</small></li>' for u in sorted(l, key=lambda x: x['nombre'])) + '</ul></details>'
                for i, (r, l) in enumerate(sorted(por_r.items(), key=lambda z: -len(z[1]))))
            N = len(hechas[pais]); Nr = N // 100 * 100 if N >= 100 else N
            es_idx = f'{SITIO}{BASE}{PSLUG[pais]}/'
            if lg == 'pt':
                tit = f'Universidades do Brasil: {f(Nr)}{"+" if N >= 100 else ""} instituições, cursos e pesquisa'
                lead = f'{f(Nr)}{"+" if N >= 100 else ""} instituições de ensino superior do Brasil com os seus cursos de graduação (dados oficiais do INEP) e em que pesquisa cada uma. Escolha um estado.'
            else:
                nn = nomp.replace('the ', '')
                tit = f'Universities in {CORTO.get(nomp, nn)}: programmes, research and how to apply'
                lead = f'{f(Nr)}{"+" if N >= 100 else ""} universities and colleges in {nomp}, with their programmes, what they research and how to apply as an international student.'
            idx = cabeza(lg, tit, lead[:158], SITIO + ruta, es_idx) + topbar(lg, pais, es_idx) + f'''
<main><section class="hero"><div class="wrap"><h1>{E(tit.split(":")[0])}</h1><p class="lead">{E(lead)}</p></div></section>
<div class="wrap" style="padding-top:28px"><section class="card"><h2>{E(ACCESO[pais][0])}</h2>{ACCESO[pais][1]}</section>{secs}</div></main>''' + pie(lg)
            esc(ruta + 'index.html', idx); URLS.append(SITIO + ruta)
    x = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(
        f'<url><loc>{E(u)}</loc><lastmod>{HOY.isoformat()}</lastmod></url>\n' for u in URLS) + '</urlset>\n'
    open(os.path.join(SALIDA, 'sitemap-intl.xml'), 'w', encoding='utf-8').write(x)
    print('INTL: ' + ', '.join(f'{p} {len(l)}' for p, l in hechas.items()) + f'; {len(URLS)} páginas')
