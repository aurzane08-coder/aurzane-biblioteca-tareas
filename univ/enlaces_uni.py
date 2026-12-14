"""Enlaces oficiales de cada universidad (07/12/2026, punto 9 de la app): busca en la web oficial de cada universidad sus
páginas de admisión, precios o matrícula y becas, para que la ficha de la app lleve directo a la fuente. Solo se guardan
enlaces de la propia web de la universidad (mismo dominio) y nunca cifras: los precios y plazos los da la universidad.
Va por tandas, empezando por los países con más estudiantes de la app, y vuelve a revisar cada universidad a los 60 días.
Salida: univ/data/enlaces_uni.json  {id: {"a": url, "p": url, "b": url, "f": "AAAA-MM-DD"}}
Uso: python3 univ/enlaces_uni.py [minutos]"""
import concurrent.futures as cf, datetime, html, json, os, re, sys, time, urllib.parse, urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
SAL = os.path.join(AQUI, 'data', 'enlaces_uni.json')
APP = 'https://nexus.aurzane.com/universidades/datos/app'
PRIORIDAD = 'es pe ec mx co ar cl bo py uy ve cr pa do gt hn sv ni br us gb de fr it pt ca au nl ie jp kr'.split()
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36', 'Accept-Language': 'es,en;q=0.8,pt;q=0.6'}
CLAVES = {
    'a': r'admisi[oó]n|admisiones|admissions?|ingreso|ingresar|apply|aplica|postula|inscripci[oó]n|vestibular|acceso-a-la-universidad|future-students|como-ingresar',
    'p': r'precios?|tasas|matr[ií]cula|aranceles?|tuition|fees|costos?|pensi[oó]n(es)?|mensualidad|cuotas',
    'b': r'becas?|scholarships?|financial-aid|ayudas-al-estudio|bolsas?[ -]de[ -]estudo|cr[eé]dito-educativo',
}
VERSION = 2   # sube al cambiar las reglas: se vuelve a revisar todo
NO = re.compile(r'noticia|news|blog|evento|agenda|convenio|bolsa-de-(empleo|trabajo|valores)|\.(pdf|jpg|jpeg|png|docx?|xlsx?|zip)(\?|$)|mailto:|tel:|javascript:|facebook|twitter|instagram|youtube|linkedin|whatsapp', re.I)


def leer(url, t=15):
    r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=t)
    return r.geturl(), r.read(1_500_000).decode('utf-8', 'replace')


def dominio(u):
    h = urllib.parse.urlparse(u).hostname or ''
    partes = h.split('.')
    return '.'.join(partes[-3:]) if len(partes) > 2 and len(partes[-1]) == 2 and len(partes[-2]) <= 3 else '.'.join(partes[-2:])


def enlaces(web):
    if not web: return None
    if not web.startswith('http'): web = 'https://' + web
    try: final, h = leer(web)
    except Exception:
        try: final, h = leer(web.replace('https://', 'http://', 1))
        except Exception: return None
    dom = dominio(final)
    mejores = {}
    for href, texto in re.findall(r'<a\s[^>]*href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', h, re.S | re.I):
        try: u = urllib.parse.urljoin(final, html.unescape(href.strip())); dominio(u); urllib.parse.urlparse(u).path
        except ValueError: continue   # enlaces mal escritos en la web de la universidad (p. ej. «http://[…»)
        if NO.search(u) or not u.startswith('http') or dominio(u) != dom: continue
        txt = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', texto))).strip().lower()[:80]
        for k, rx in CLAVES.items():
            en_texto, en_url = bool(re.search(rx, txt, re.I)), bool(re.search(rx, urllib.parse.urlparse(u).path, re.I))
            if not (en_texto or en_url): continue
            ruta = urllib.parse.urlparse(u).path
            puntos = 2 * en_texto + en_url - len(ruta) / 200 - (ruta.count('-') > 5)   # las páginas de sección ganan a las noticias
            if k not in mejores or puntos > mejores[k][0]: mejores[k] = (puntos, u.replace('http://', 'https://', 1) if final.startswith('https') else u)
    return {k: v[1] for k, v in mejores.items()}


def main(minutos=45):
    fin = time.time() + minutos * 60
    datos = json.load(open(SAL, encoding='utf-8')) if os.path.exists(SAL) else {}
    hoy = datetime.date.today()
    vence = (hoy - datetime.timedelta(days=60)).isoformat()
    cola = []
    for iso in PRIORIDAD:
        try:   # el servidor corta a urllib desde GitHub; con curl responde bien
            import subprocess
            if os.environ.get('SSH_EU'):   # la web no responde a GitHub: se lee el archivo publicado directamente en el servidor
                import shlex
                _r = subprocess.run(shlex.split(os.environ['SSH_EU']) + [f'cat www/nexus.aurzane.com/public_html/universidades/datos/app/{iso}.json'], capture_output=True, check=True, timeout=120).stdout
            else:
                _r = subprocess.run(['curl', '-sSLf', '--compressed', '--max-time', '120', '-A', UA['User-Agent'], f'{APP}/{iso}.json'], capture_output=True, check=True).stdout
            if _r[:2] == b'\x1f\x8b': import gzip; _r = gzip.decompress(_r)
            d = json.loads(_r)
        except Exception as e: print(iso, 'sin catálogo:', str(e)[:80], flush=True); continue
        for u in d.get('u', []):
            x = datos.get(u['id'], {})
            if u.get('web') and (x.get('v') != VERSION or x.get('f', '') < vence): cola.append((iso, u['id'], u['web']))
    print('Universidades por revisar:', len(cola), flush=True)
    hechas = con = 0
    with cf.ThreadPoolExecutor(12) as ex:
        for i in range(0, len(cola), 60):
            if time.time() > fin: break
            tanda = cola[i:i + 60]
            for (iso, uid, web), r in zip(tanda, ex.map(lambda x: enlaces(x[2]), tanda)):
                hechas += 1
                datos[uid] = {**(r or {}), 'f': hoy.isoformat(), 'v': VERSION}
                if r: con += 1
            json.dump(datos, open(SAL, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    total = sum(1 for v in datos.values() if len(v) > 1)
    print(f'Revisadas {hechas} (con algún enlace: {con}). En total, {total} universidades con enlaces oficiales.', flush=True)


if __name__ == '__main__':
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 45)
