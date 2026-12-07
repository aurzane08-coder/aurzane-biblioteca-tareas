"""Idiomas de las apps AURZANE (07/12/2026, petición de Adrián: «la mayoría de apps te ofrecen muchos idiomas»).
Las apps llevan dentro español, inglés y portugués. El resto de idiomas se traduce aquí sola con la IA (Gemini) a partir
del texto en español (apps-idiomas/es.json, copia de packages/idiomas/textos/es.json de aurzane-apps) y se publica en
nexus.aurzane.com/app-idiomas/<idioma>.json. La app lo baja al elegir el idioma (o si el móvil está en ese idioma) y lo
guarda: no hay que publicar otra versión de la app para tener un idioma nuevo, ni traducir nada a mano.
Solo se traduce lo nuevo o lo que cambió (se compara con la traducción anterior). Cada texto se comprueba: mismas claves,
mismas variables {{n}} y longitud razonable para que quepa en el móvil; si algo falla se queda en inglés.
Uso: python3 apps-idiomas/traducir.py [fr de ...]  → apps-idiomas/salida/"""
import hashlib, json, os, re, sys, time
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, '..', 'ai'))
from ia_respaldo import generar

SAL = os.path.join(AQUI, 'salida')
# idioma: (nombre en su idioma, nombre en inglés para la IA). Sin árabe, hebreo ni persa de momento: se escriben de derecha a
# izquierda y la app necesita otra maquetación (se añadirán cuando esté probada en el móvil).
IDIOMAS = {'fr': ('Français', 'French'), 'it': ('Italiano', 'Italian'), 'de': ('Deutsch', 'German'), 'nl': ('Nederlands', 'Dutch'),
           'pl': ('Polski', 'Polish'), 'ro': ('Română', 'Romanian'), 'ca': ('Català', 'Catalan'), 'tr': ('Türkçe', 'Turkish'),
           'ru': ('Русский', 'Russian'), 'uk': ('Українська', 'Ukrainian'), 'zh': ('中文 (简体)', 'Simplified Chinese'),
           'ja': ('日本語', 'Japanese'), 'ko': ('한국어', 'Korean'), 'hi': ('हिन्दी', 'Hindi'), 'id': ('Bahasa Indonesia', 'Indonesian'),
           'vi': ('Tiếng Việt', 'Vietnamese'), 'th': ('ไทย', 'Thai'), 'tl': ('Filipino', 'Filipino (Tagalog)'), 'sw': ('Kiswahili', 'Swahili'),
           'qu': ('Runasimi', 'Southern Quechua')}
VAR = re.compile(r'\{\{\s*\w+\s*\}\}')


def planos(d, pre=''):
    for k, v in d.items():
        if isinstance(v, dict): yield from planos(v, pre + k + '.')
        else: yield pre + k, v


def poner(d, clave, v):
    ps = clave.split('.')
    for p in ps[:-1]: d = d.setdefault(p, {})
    d[ps[-1]] = v


def valido(orig, trad):
    if not isinstance(trad, str) or not trad.strip(): return False
    if sorted(VAR.findall(orig)) != sorted(m.replace(' ', '') for m in VAR.findall(trad)): return False
    return len(trad) <= max(24, len(orig) * 2.2)   # que quepa en el móvil (el alemán o el ruso alargan)


def traducir_lote(lote, idioma_en):
    prompt = ('You translate the user interface of AURZANE, a mobile app that helps students choose a career and a university.\n'
              f'Translate every value of this JSON object from Spanish into {idioma_en}.\n'
              'Rules: keep every key exactly; keep {{variables}} exactly as they are; keep brand names unchanged (AURZANE, AURZANE ID, '
              'MIND, NEXUS, LIVE, LEARN, BUILD, OVP, Plus, Google, RIASEC, CHASIDE); keep emojis and symbols; use the natural, short wording '
              'that real apps use in that language (buttons stay short); address the user informally if the language allows it; '
              'country, exam and university names keep their usual name in that language. Return only the JSON object.\n\n'
              + json.dumps(lote, ensure_ascii=False))
    r = generar(prompt, json_mode=True, temp=0.2, maxt=16384)
    try: return json.loads(r)
    except Exception:
        m = re.search(r'\{.*\}', r or '', re.S)
        try: return json.loads(m.group(0)) if m else {}
        except Exception: return {}


def main(pedidos):
    es = json.load(open(os.path.join(AQUI, 'es.json'), encoding='utf-8'))
    en = dict(planos(json.load(open(os.path.join(AQUI, 'en.json'), encoding='utf-8'))))
    os.makedirs(SAL, exist_ok=True)
    origen = dict(planos(es))
    huella_es = {k: hashlib.md5(v.encode()).hexdigest()[:8] for k, v in origen.items() if isinstance(v, str)}
    manifiesto = {}
    for cod, (nativo, ingles) in IDIOMAS.items():
        f = os.path.join(SAL, cod + '.json'); fh = os.path.join(SAL, cod + '.huellas.json')
        previo = dict(planos(json.load(open(f, encoding='utf-8')))) if os.path.exists(f) else {}
        hprev = json.load(open(fh, encoding='utf-8')) if os.path.exists(fh) else {}
        if not pedidos or cod in pedidos:
            falta = {k: v for k, v in origen.items() if isinstance(v, str) and (k not in previo or hprev.get(k) != huella_es[k])}
            print(cod, len(falta), 'textos por traducir', flush=True)
            claves = list(falta)
            for i in range(0, len(claves), 90):
                lote = {k: falta[k] for k in claves[i:i + 90]}
                r = traducir_lote(lote, ingles)
                ok = 0
                for k, v in lote.items():
                    if valido(v, r.get(k)): previo[k] = r[k].strip(); hprev[k] = huella_es[k]; ok += 1
                print(f'  {cod} lote {i // 90 + 1}: {ok}/{len(lote)} válidos', flush=True)
                time.sleep(2)
        # lo que no se pudo traducir se queda en inglés (y se reintenta en la próxima pasada, porque no tiene huella)
        final = {}
        for k, v in origen.items():
            poner(final, k, previo.get(k) if k in previo and hprev.get(k) == huella_es.get(k) else en.get(k, v))
        cobertura = sum(1 for k in origen if hprev.get(k) == huella_es.get(k)) / max(1, len(origen))
        json.dump(final, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        json.dump(hprev, open(fh, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        if cobertura >= 0.9:   # solo se ofrece en la app el idioma que está traducido casi entero
            manifiesto[cod] = {'nombre': nativo, 'version': hashlib.md5(open(f, 'rb').read()).hexdigest()[:10], 'cobertura': round(cobertura, 3)}
        print(cod, f'cobertura {cobertura:.0%}', flush=True)
    json.dump(manifiesto, open(os.path.join(SAL, 'idiomas.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('Idiomas listos para la app:', ', '.join(manifiesto) or 'ninguno')


if __name__ == '__main__':
    main(set(sys.argv[1:]))
