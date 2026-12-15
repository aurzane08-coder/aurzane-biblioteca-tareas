"""Shorts, listas y sección de cursos del canal de AURZANE para los vídeos de las lecciones (15/12/2026).

El vídeo largo lo sube Adrián a mano en YouTube Studio (miniaturas en «Probar y comparar», pantalla final, comentario
fijado). En cuanto aparece publicado en el canal, este programa, sin intervención:
  1. crea la lista de reproducción del tema (si no existe) y mete en ella el vídeo largo y sus Shorts;
  2. crea en la página del canal la sección «Curso de neuroanatomía funcional» con las listas de los temas;
  3. sube los Shorts de esa lección PROGRAMADOS (privados hasta su hora): a los 2, 6 y 10 días del vídeo largo, a las
     23:30 UTC (18:30 en Ecuador y Colombia), cada uno con el enlace a la lección completa y sus hashtags.
Los Shorts y el youtube.json de cada lección los deja en el servidor el trabajador del repositorio privado
(www/aurzane.com/privado-ai/control/yt/<lección>/). Estado: privado-ai/control/yt-estado.json.
Secretos: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN, SSH al servidor (SSH, SG_DEST)."""
import json, os, re, subprocess, sys, datetime, urllib.request, urllib.parse, urllib.error

E = os.environ.get
SSH = (E('SSH') or '').split(); DEST = E('SG_DEST') or ''
YT = 'https://www.googleapis.com/youtube/v3/'
D = 'www/aurzane.com/privado-ai/control'
AHORA = datetime.datetime.now(datetime.timezone.utc)
CURSO = 'https://learn.aurzane.com/curso/neuroanatomia-funcional/'
SECCION = 'Curso de neuroanatomía funcional'
DIAS_SHORTS = [2, 6, 10]
HASHTAGS = ['Neuroanatomía', 'Neurociencia', 'SistemaNervioso', 'Anatomía', 'Psicología', 'Medicina', 'Estudiantes', 'AURZANE']


def pedir(url, datos=None, metodo=None, tk=None, crudo=None, cab=None):
    h = dict(cab or {}); h['Authorization'] = 'Bearer ' + tk if tk else h.get('Authorization', '')
    if not h['Authorization']: del h['Authorization']
    cuerpo = crudo if crudo is not None else (json.dumps(datos).encode() if datos is not None else None)
    if datos is not None and crudo is None: h['Content-Type'] = 'application/json; charset=UTF-8'
    rq = urllib.request.Request(url, data=cuerpo, method=metodo or ('POST' if cuerpo is not None else 'GET'), headers=h)
    try:
        with urllib.request.urlopen(rq, timeout=600) as r:
            t = r.read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'{e.code} {e.read().decode("utf-8", "replace")[:300]}')


def remoto(orden, entrada=None, binario=False):
    r = subprocess.run(SSH + [DEST, orden], input=entrada, capture_output=True, timeout=600, text=not binario)
    return r.stdout


def main():
    tk = pedir('https://oauth2.googleapis.com/token', {'client_id': E('YT_CLIENT_ID'), 'client_secret': E('YT_CLIENT_SECRET'),
                                                       'refresh_token': E('YT_REFRESH_TOKEN'), 'grant_type': 'refresh_token'})['access_token']
    canal = pedir(YT + 'channels?part=snippet,contentDetails&mine=true', tk=tk)['items'][0]
    if 'aurzane' not in canal['snippet']['title'].lower():
        raise SystemExit(f"El YouTube conectado es «{canal['snippet']['title']}», no el canal de AURZANE")
    permisos = pedir('https://oauth2.googleapis.com/tokeninfo?access_token=' + tk).get('scope', '')
    gestionar = 'auth/youtube ' in permisos + ' ' or 'youtube.force-ssl' in permisos
    print('Canal:', canal['snippet']['title'], '| permisos:', permisos)
    if not gestionar: print('::warning::El acceso de YouTube solo permite subir vídeos: sin permiso para crear listas ni secciones del canal.')

    lecciones = [x for x in (remoto(f'ls {D}/yt 2>/dev/null') or '').split() if x]
    if not lecciones: print('Todavía no hay lecciones con Shorts en el servidor.'); return
    try: est = json.loads(remoto(f'cat {D}/yt-estado.json 2>/dev/null') or '{}')
    except Exception: est = {}
    est.setdefault('lecciones', {}); est.setdefault('listas', {})

    # vídeos del canal (lista de subidas: 1 unidad por página)
    subidas = canal['contentDetails']['relatedPlaylists']['uploads']; videos = []
    pt = ''
    for _ in range(4):
        r = pedir(YT + f'playlistItems?part=snippet,contentDetails,status&maxResults=50&playlistId={subidas}' + (f'&pageToken={pt}' if pt else ''), tk=tk)
        videos += r.get('items', []); pt = r.get('nextPageToken')
        if not pt: break

    def norm(x): return re.sub(r'\W+', ' ', x.lower()).strip()

    for slug in lecciones:
        try: y = json.loads(remoto(f'cat {D}/yt/{slug}/youtube.json'))
        except Exception: continue
        L = est['lecciones'].setdefault(slug, {'shorts': {}})
        # 1. el vídeo largo, ya publicado por Adrián (por título; si cambió el título, por las primeras palabras)
        largo = next((v for v in videos if norm(v['snippet']['title']) == norm(y['titulo'])), None) or \
                next((v for v in videos if norm(v['snippet']['title'])[:40] == norm(y['titulo'])[:40]), None)
        if not largo or largo.get('status', {}).get('privacyStatus') != 'public':
            print(f'{slug}: esperando a que el vídeo largo esté publicado en el canal'); continue
        vid = largo['contentDetails']['videoId']; L['largo'] = vid
        # un estreno programado ya es «público» antes de emitirse: los Shorts se cuentan desde el estreno, no desde la subida
        info = (pedir(YT + f'videos?part=snippet,liveStreamingDetails&id={vid}', tk=tk).get('items') or [{}])[0]
        if info.get('snippet', {}).get('liveBroadcastContent') in ('upcoming', 'live'):
            print(f'{slug}: estreno programado para {info.get("liveStreamingDetails", {}).get("scheduledStartTime")}; los Shorts se programan cuando se haya estrenado'); continue
        lsd = info.get('liveStreamingDetails') or {}
        publicado = datetime.datetime.fromisoformat((lsd.get('actualStartTime') or largo['contentDetails'].get('videoPublishedAt') or largo['snippet']['publishedAt']).replace('Z', '+00:00'))
        print(f'{slug}: vídeo largo https://youtu.be/{vid} publicado {publicado:%Y-%m-%d}')

        # 2. lista del tema
        lista = None
        if gestionar:
            nombre = y.get('lista_reproduccion') or 'Neuroanatomía funcional'
            lista = est['listas'].get(nombre)
            if not lista:
                existentes = pedir(YT + 'playlists?part=snippet&mine=true&maxResults=50', tk=tk).get('items', [])
                lista = next((p['id'] for p in existentes if p['snippet']['title'] == nombre), None)
                if not lista:
                    lista = pedir(YT + 'playlists?part=snippet,status', {'snippet': {'title': nombre, 'defaultLanguage': 'es',
                                  'description': f'{nombre}. Lecciones en 3D con preguntas de repaso. Curso completo y gratis: {CURSO}'},
                                  'status': {'privacyStatus': 'public'}}, tk=tk)['id']
                    print('  lista creada:', nombre)
                est['listas'][nombre] = lista
            if not L.get('en_lista'):
                pedir(YT + 'playlistItems?part=snippet', {'snippet': {'playlistId': lista, 'resourceId': {'kind': 'youtube#video', 'videoId': vid}}}, tk=tk)
                L['en_lista'] = True; print('  vídeo largo añadido a la lista')

        # 3. Shorts programados
        cortos = sorted(x for x in (remoto(f'ls {D}/yt/{slug}') or '').split() if re.match(r'short-\d+\.mp4$', x))
        for k, f in enumerate(cortos):
            if f in L['shorts']: continue
            cuando = (publicado + datetime.timedelta(days=DIAS_SHORTS[min(k, len(DIAS_SHORTS) - 1)] + 4 * max(0, k - 2))).replace(hour=23, minute=30, second=0, microsecond=0)
            if cuando < AHORA + datetime.timedelta(hours=1): cuando = (AHORA + datetime.timedelta(days=1)).replace(hour=23, minute=30, second=0, microsecond=0)
            tema = re.sub(r'\s*[|:].*$', '', y['titulo']).strip()
            titulo = f'¿Sabes la respuesta? {tema} en 3D, pregunta {k + 1}'
            if len(titulo) > 100: titulo = f'¿Sabes la respuesta? Neuroanatomía en 3D, pregunta {k + 1}'
            desc = (f'Pregunta de repaso {k + 1} de la lección «{tema}». Escribe tu respuesta en los comentarios antes de que aparezca.\n\n'
                    f'▶ Lección completa en 3D: https://youtu.be/{vid}\n📚 Curso completo y gratis: {CURSO}\n\n' + ' '.join('#' + h for h in HASHTAGS))
            datos = remoto(f'cat {D}/yt/{slug}/{f}', binario=True)
            if not datos: continue
            meta = {'snippet': {'title': titulo, 'description': desc, 'categoryId': '27', 'defaultLanguage': 'es', 'defaultAudioLanguage': 'es',
                                'tags': ['neuroanatomía', 'neurociencia', 'sistema nervioso', 'anatomía', 'psicología', 'medicina', 'pregunta de repaso', 'AURZANE']},
                    'status': {'privacyStatus': 'private', 'publishAt': cuando.strftime('%Y-%m-%dT%H:%M:%SZ'), 'selfDeclaredMadeForKids': False}}
            rq = urllib.request.Request('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status', data=json.dumps(meta).encode(),
                                        method='POST', headers={'Authorization': 'Bearer ' + tk, 'Content-Type': 'application/json; charset=UTF-8',
                                                                'X-Upload-Content-Type': 'video/mp4', 'X-Upload-Content-Length': str(len(datos))})
            sesion = urllib.request.urlopen(rq, timeout=60).headers['Location']
            r = pedir(sesion, crudo=datos, metodo='PUT', tk=tk, cab={'Content-Type': 'video/mp4'})
            L['shorts'][f] = {'id': r['id'], 'publica': cuando.strftime('%Y-%m-%d %H:%M UTC')}
            print(f'  {f} subido, se publica el {cuando:%Y-%m-%d a las %H:%M} UTC: https://youtu.be/{r["id"]}')
            if lista:
                try: pedir(YT + 'playlistItems?part=snippet', {'snippet': {'playlistId': lista, 'resourceId': {'kind': 'youtube#video', 'videoId': r['id']}}}, tk=tk)
                except Exception as e: print('  (no se pudo añadir a la lista:', e, ')')
            remoto(f'cat > {D}/yt-estado.json', json.dumps(est, ensure_ascii=False))   # tras cada subida, para no repetir nunca

    # 4. sección del canal con las listas del curso
    if gestionar and est['listas']:
        try:
            secs = pedir(YT + 'channelSections?part=snippet,contentDetails&mine=true', tk=tk).get('items', [])
            mia = next((s for s in secs if (s['snippet'].get('title') or '') == SECCION), None)
            ids = list(est['listas'].values())
            cuerpo = {'snippet': {'type': 'multiplePlaylists', 'title': SECCION, 'position': 0}, 'contentDetails': {'playlists': ids}}
            if not mia:
                pedir(YT + 'channelSections?part=snippet,contentDetails', cuerpo, tk=tk); print('Sección del canal creada:', SECCION)
            elif sorted(mia.get('contentDetails', {}).get('playlists', [])) != sorted(ids):
                cuerpo['id'] = mia['id']; pedir(YT + 'channelSections?part=snippet,contentDetails', cuerpo, metodo='PUT', tk=tk); print('Sección del canal actualizada')
        except Exception as e:
            print('::warning::Sección del canal:', e)
    remoto(f'cat > {D}/yt-estado.json', json.dumps(est, ensure_ascii=False))


if __name__ == '__main__':
    main()
