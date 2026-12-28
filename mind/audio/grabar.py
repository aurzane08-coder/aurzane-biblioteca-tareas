"""Audio guiado grabado para los ejercicios de MIND (28/12/2026, Adrian: «audio guiado»).
Antes los ejercicios hablaban con la voz del navegador (speechSynthesis), que en muchos móviles suena robótica o no está
en español. Este script:
  1. lee de la web real el guion (objeto GUIA) de cada ejercicio de mind.aurzane.com/ejercicios/;
  2. graba cada frase una sola vez con voz natural y calmada: Gemini TTS (voz VOZ, por defecto Achernar, «suave»);
     si Gemini no responde, Kokoro-82M (Apache 2.0, voz ef_dora). Un ejercicio entero va siempre con el mismo motor;
  3. guarda los MP3 en mind/audio/clips/ (no se vuelven a grabar) y escribe voz.js: el mapa frase -> archivo y un
     sustituto de speechSynthesis que reproduce el MP3 y, si una frase no tiene audio, usa la voz del navegador.
La página no cambia su código: ai/parches/mind_mejoras.py solo añade <script src=".../voz.js"> antes del guion."""
import os, re, json, hashlib, subprocess, urllib.request, base64, time, sys
import numpy as np, soundfile as sf
AQUI = os.path.dirname(os.path.abspath(__file__))
CLIPS = os.path.join(AQUI, 'clips'); os.makedirs(CLIPS, exist_ok=True)
META = os.path.join(AQUI, 'clips.json')
BASE = 'https://mind.aurzane.com/ejercicios/'
SLUGS = ['atencion-a-la-respiracion', 'coherencia-cardiaca', 'escaneo-corporal', 'lugar-seguro', 'pausa-de-autocompasion',
         'relajacion-muscular-progresiva', 'respiracion-4-7-8', 'respiracion-alterna', 'respiracion-cuadrada',
         'respiracion-diafragmatica', 'suspiro-ciclico', 'tecnica-5-4-3-2-1', 'tecnica-stop']
FINAL = 'Has terminado. Tómate unos segundos antes de volver a lo que estabas haciendo.'
NOM = {'inhala': 'Inhala', 'exhala': 'Exhala', 'manten': 'Mantén', 'pausa': 'Pausa'}
VOZ = os.environ.get('VOZ', 'Achernar')
MODELOS = os.environ.get('GEMINI_TTS_MODELOS', 'gemini-2.5-flash-preview-tts').split(',')   # un solo modelo: la voz no cambia
TEMPO = 0.9   # un 10 % más despacio, sin cambiar el tono: ritmo de relajación
SR = 24000
h = lambda t: hashlib.sha1(t.encode('utf-8')).hexdigest()[:12]
meta = json.load(open(META, encoding='utf-8')) if os.path.exists(META) else {}


def guion(slug):
    req = urllib.request.Request(BASE + slug + '/', headers={'User-Agent': 'AURZANE-audio/1.0'})
    for _ in range(4):   # la página puede estar a medio escribir si el parche la está tocando: se reintenta
        s = urllib.request.urlopen(urllib.request.Request(BASE + slug + '/', headers={'User-Agent': 'Mozilla/5.0 (AURZANE-audio)'}), timeout=60).read().decode('utf-8')
        mg = re.search(r'GUIA\s*=\s*(\{.*?\});', s, re.S)
        if mg: break
        time.sleep(20)
    if not mg: print('  sin GUIA en', slug, '(la web no respondió bien); se salta en esta pasada', flush=True); return None, []
    g = json.loads(mg.group(1))
    tx = []
    if g.get('inicio'): tx.append(g['inicio'])
    tx += [p[1] for p in g.get('pasos', [])]
    tx += [(f[2] if len(f) > 2 and f[2] else NOM.get(f[0], f[0])) for f in g.get('fases', [])]
    tx.append(g.get('final') or FINAL)
    return g, list(dict.fromkeys(tx))


def gemini(texto):
    key = os.environ.get('GEMINI_API_KEY')
    if not key: return None
    if texto[-1:] not in '.!?…': texto += '.'   # con frases de una palabra («Inhala») Gemini a veces no devuelve audio
    body = {'contents': [{'parts': [{'text': texto}]}],
            'generationConfig': {'responseModalities': ['AUDIO'],
                                 'speechConfig': {'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': VOZ}}}}}
    for intento in range(9):
        m = MODELOS[min(intento // 3, len(MODELOS) - 1)]
        req = urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent',
                                     json.dumps(body).encode(), {'x-goog-api-key': key, 'Content-Type': 'application/json'})
        try:
            d = json.load(urllib.request.urlopen(req, timeout=180))
            p = d['candidates'][0]['content']['parts'][0]['inlineData']
            return np.frombuffer(base64.b64decode(p['data']), dtype='<i2').astype(np.float32) / 32768
        except urllib.error.HTTPError as e:
            print('Gemini', m, 'HTTP', e.code, flush=True)
            if e.code == 429 and intento >= 3: return None   # cupo diario agotado: se sigue mañana
            time.sleep(65 if e.code == 429 else 8)   # cupo por minuto: se espera y se repite
        except Exception as e:
            print('Gemini', m, repr(e)[:160], flush=True); time.sleep(20)
    return None


_kp = None
def kokoro(texto):
    global _kp
    if _kp is None:
        from kokoro import KPipeline
        _kp = KPipeline(lang_code='e')
    return np.concatenate([np.asarray(r.audio) for r in _kp(texto, voice='ef_dora', speed=0.88)])


def recortar(pcm):
    idx = np.where(np.abs(pcm) > 0.012)[0]
    return pcm[max(0, idx[0] - 1200): idx[-1] + 3600] if len(idx) else pcm


def plausible(pcm, texto):
    d = len(pcm) / SR
    return 0.35 + len(texto) / 30 <= d <= 2.5 + len(texto) / 7


def mp3(pcm, ruta):
    tmp = ruta + '.wav'; sf.write(tmp, pcm, SR)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-af',
                    f'atempo={TEMPO},afade=t=in:d=0.04,loudnorm=I=-19:TP=-2:LRA=7,aresample=44100', '-ac', '1', '-b:a', '64k', ruta], check=True)
    os.remove(tmp)


for k, x in list(meta.items()):   # clips grabados antes del cambio de ritmo: se ralentizan una vez
    f = os.path.join(CLIPS, k + '.mp3')
    if 'tempo' not in x and os.path.exists(f):
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f, '-af', f'atempo={TEMPO}', '-ac', '1', '-b:a', '64k', f + '.tmp.mp3'], check=True)
        os.replace(f + '.tmp.mp3', f); x['tempo'] = TEMPO; x['seg'] = round(x['seg'] / TEMPO, 1)
json.dump(meta, open(META, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
MOTOR = os.environ.get('MOTOR', 'gemini')   # un solo motor para todo, para que la voz sea siempre la misma
mapa, por_ej, sin_cupo, GUIAS, SALTADOS = {}, {}, False, {}, []
for slug in SLUGS:
    g, textos = guion(slug)
    if g is None: SALTADOS.append(slug); continue
    GUIAS[slug] = g
    falta = [t for t in textos if h(t) not in meta]
    print(f'{slug}: {len(textos)} frases, faltan {len(falta)}', flush=True)
    for t in falta:
        if sin_cupo: break
        pcm = None
        if MOTOR == 'gemini':
            for _ in range(2):
                pcm = gemini(t)
                if pcm is None: break
                pcm = recortar(pcm)
                if plausible(pcm, t): break
                print('  duración rara, repito:', t[:50], flush=True); pcm = None
            if pcm is None:
                print('  Gemini sin cupo o sin respuesta: sigo en la próxima pasada', flush=True); sin_cupo = True; break
        else:
            pcm = recortar(kokoro(t))
        mp3(pcm, os.path.join(CLIPS, h(t) + '.mp3'))
        meta[h(t)] = {'texto': t, 'motor': MOTOR, 'voz': VOZ if MOTOR == 'gemini' else 'ef_dora', 'seg': round(len(pcm) / SR / TEMPO, 1), 'tempo': TEMPO}
        json.dump(meta, open(META, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    completo = all(h(t) in meta and meta[h(t)]['motor'] == MOTOR for t in textos)
    por_ej[slug] = {'frases': len(textos), 'completo': completo}
    if completo:   # solo se publica la voz grabada de un ejercicio si tiene TODAS sus frases (nunca mezcla de voces)
        for t in textos: mapa[t] = h(t)

if SALTADOS:   # sin el guion de algún ejercicio no se reescribe voz.js (se perdería su voz grabada)
    print('voz.js sin cambios: faltó el guion de', SALTADOS)
    mapa = None
if mapa is not None:
    # voz.js: mapa + sustituto de speechSynthesis (pausa, sigue y cancela también el MP3)
    v = hashlib.sha1(json.dumps(mapa, sort_keys=True).encode()).hexdigest()[:8]
    js = ("/* AURZANE MIND: voz grabada de los ejercicios guiados. Generado por mind/audio/grabar.py */\n(function(){"
          f"var M={json.dumps(mapa, ensure_ascii=False)},D='https://mind.aurzane.com/ejercicios/audio/clips/',V='{v}';"
          "var real=window.speechSynthesis,a=null;function au(){if(!a){a=new Audio();a.preload='auto';}return a;}"
          "function norm(t){return String(t||'').trim();}"
          "var S={speak:function(u){var k=M[norm(u.text)];if(!k){if(real)real.speak(u);return;}"
          "if(real)real.cancel();var x=au();try{x.pause();}catch(e){}x.src=D+k+'.mp3?v='+V;x.currentTime=0;"
          "var p=x.play();if(p&&p.catch)p.catch(function(){if(real)real.speak(u);});},"
          "cancel:function(){if(a){try{a.pause();}catch(e){}}if(real)real.cancel();},"
          "pause:function(){if(a)a.pause();if(real)real.pause();},"
          "resume:function(){if(a&&a.src&&!a.ended&&a.currentTime>0){var p=a.play();if(p&&p.catch)p.catch(function(){});}if(real)real.resume();},"
          "getVoices:function(){return real?real.getVoices():[];},get speaking(){return !!(a&&!a.paused)||!!(real&&real.speaking);},"
          "get paused(){return !!(real&&real.paused);},get pending(){return !!(real&&real.pending);},addEventListener:function(){if(real)real.addEventListener.apply(real,arguments);}};"
          "try{Object.defineProperty(window,'speechSynthesis',{value:S,configurable:true});}catch(e){}"
          "if(!window.SpeechSynthesisUtterance)window.SpeechSynthesisUtterance=function(t){this.text=t;};"
          "window.AZ_VOZ_GRABADA=true;})();\n")
    open(os.path.join(AQUI, 'voz.js'), 'w', encoding='utf-8').write(js)
    json.dump(por_ej, open(os.path.join(AQUI, 'ejercicios.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('frases con audio:', len(mapa), '· versión', v, '· ejercicios completos:', sum(x['completo'] for x in por_ej.values()), 'de', len(por_ej))


# MP3 completo de cada ejercicio (28/12/2026, Adrian): la sesión entera con sus pausas, para escuchar sin pantalla.
# Mismo ritmo que la página: inicio, 4,5 s; cada paso dura lo que dice el guion; en respiración, las fases durante los minutos por defecto.
COMPLETO = os.path.join(AQUI, 'completo'); os.makedirs(COMPLETO, exist_ok=True)
CMETA = os.path.join(AQUI, 'completo.json')
cmeta = json.load(open(CMETA, encoding='utf-8')) if os.path.exists(CMETA) else {}
SR2 = 44100


def leer_mp3(f):
    r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f, '-f', 's16le', '-ac', '1', '-ar', str(SR2), '-'], capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype='<i2').astype(np.float32) / 32768


def campana(frec=528, dur=1.2):
    t = np.arange(int(SR2 * dur)) / SR2
    return (0.10 * np.sin(2 * np.pi * frec * t) * np.exp(-t * 3.2) + 0.04 * np.sin(2 * np.pi * frec * 2 * t) * np.exp(-t * 5)).astype(np.float32)


for slug, g in GUIAS.items():
    if not por_ej.get(slug, {}).get('completo'): continue
    final = g.get('final') or FINAL
    seq = []
    if g.get('inicio'): seq.append((g['inicio'], 4.5, None))
    if g.get('tipo') == 'resp':
        obj, tot = (g.get('defecto') or 3) * 60, 0
        while tot < obj:
            for f in g.get('fases', []):
                tx = f[2] if len(f) > 2 and f[2] else NOM.get(f[0], f[0])
                seq.append((tx, f[1], {'inhala': 528, 'exhala': 396}.get(f[0], 440))); tot += f[1]
    else:
        for pz in g.get('pasos', []): seq.append((pz[1], pz[0], 440))
    seq.append((final, 0, 660))
    firma = hashlib.sha1(json.dumps([(t, d) for t, d, _ in seq]).encode()).hexdigest()[:10]
    out = os.path.join(COMPLETO, slug + '.mp3')
    if cmeta.get(slug, {}).get('firma') == firma and os.path.exists(out): continue
    partes, cache = [], {}
    for tx, d, fr in seq:
        k = h(tx)
        if k not in cache: cache[k] = leer_mp3(os.path.join(CLIPS, k + '.mp3'))
        voz = cache[k]
        n = max(len(voz), int(SR2 * d)) if d else len(voz) + int(SR2 * 2.5)
        seg = np.zeros(n, dtype=np.float32)
        if fr:
            c = campana(fr); seg[:len(c)] += c[:n]
            off = int(SR2 * 0.35)
        else:
            off = 0
        fin = min(n, off + len(voz)); seg[off:fin] += voz[:fin - off]
        partes.append(seg)
    pista = np.concatenate([np.zeros(int(SR2 * 1.0), dtype=np.float32)] + partes)
    tmp = out + '.wav'; sf.write(tmp, np.clip(pista, -1, 1), SR2)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-af', 'loudnorm=I=-18:TP=-2:LRA=9', '-ac', '1', '-b:a', '80k',
                    '-metadata', f'title={g.get("titulo") or slug}', '-metadata', 'artist=AURZANE MIND', out], check=True)
    os.remove(tmp)
    cmeta[slug] = {'firma': firma, 'seg': round(len(pista) / SR2)}
    json.dump(cmeta, open(CMETA, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('MP3 completo:', slug, cmeta[slug]['seg'], 's')
