"""Trabajador del centro de control del admin (15/12/2026). Corre en GitHub, en cada repositorio, con su propio token.

1. Estado de las automatizaciones del repositorio: última ejecución de cada tarea, fallos de los últimos 7 días y la última
   vez que salió bien → www/aurzane.com/privado-ai/control/auto-<repo>.json (lo lee control.php, solo administradores).
2. Cola de acciones que pide el admin (control.php → privado-ai/control/acciones.json): ejecuta las de este repositorio
   (reintentar una tarea fallida, lanzar una tarea, una tanda de correos a colegios, generar el vídeo de una lección) y anota
   el resultado en hechas-<repo>.json. Nunca repite una acción ya hecha ni ejecuta una de hace más de 3 días.
3. Solo en el repositorio «aurzane»: lista de vídeos de los cursos (rama videos) y lecciones que aún no tienen vídeo.

Entradas: GITHUB_TOKEN (permisos actions: write), GITHUB_REPOSITORY, SSH (orden ssh), SG_DEST (usuario@host).
Uso: python3 control.py"""
import json, os, subprocess, datetime, urllib.request, urllib.error, sys

REPO = os.environ['GITHUB_REPOSITORY']; NOMBRE = REPO.split('/')[1]
TK = os.environ['GITHUB_TOKEN']; SSH = os.environ.get('SSH', '').split(); DEST = os.environ.get('SG_DEST', '')
CTL = 'www/aurzane.com/privado-ai/control'
AHORA = datetime.datetime.now(datetime.timezone.utc)


def gh(ruta, datos=None, metodo=None):
    rq = urllib.request.Request('https://api.github.com/repos/' + REPO + ruta, data=json.dumps(datos).encode() if datos is not None else None,
                                method=metodo or ('POST' if datos is not None else 'GET'),
                                headers={'Authorization': 'Bearer ' + TK, 'Accept': 'application/vnd.github+json', 'User-Agent': 'aurzane-control'})
    try:
        with urllib.request.urlopen(rq, timeout=60) as r:
            t = r.read(); return r.status, (json.loads(t) if t else {})
    except urllib.error.HTTPError as e:
        return e.code, {'message': e.read().decode('utf-8', 'replace')[:300]}


def remoto(orden, entrada=None):
    if not SSH or not DEST: return ''
    r = subprocess.run(SSH + [DEST, orden], input=entrada, capture_output=True, text=True, timeout=180)
    return r.stdout


def subir(nombre, datos):
    remoto(f'mkdir -p {CTL} && chmod 700 {CTL} && cat > {CTL}/{nombre}.tmp && mv {CTL}/{nombre}.tmp {CTL}/{nombre} && chmod 600 {CTL}/{nombre}',
           json.dumps(datos, ensure_ascii=False))


def fecha(s):
    return datetime.datetime.fromisoformat(s.replace('Z', '+00:00'))


# ---------------------------------------------------------------- 1. automatizaciones
def automatizaciones():
    _, wf = gh('/actions/workflows?per_page=100')
    runs = []
    for p in (1, 2, 3):
        _, r = gh(f'/actions/runs?per_page=100&page={p}')
        runs += r.get('workflow_runs', [])
        if not r.get('workflow_runs') or fecha(runs[-1]['created_at']) < AHORA - datetime.timedelta(days=7): break
    tareas = []
    for w in wf.get('workflows', []):
        if w.get('state') != 'active': continue
        rs = [r for r in runs if r['workflow_id'] == w['id']]
        if not rs: continue
        ult = rs[0]; fin = [r for r in rs if r['status'] == 'completed']
        fallos7 = [r for r in fin if r['conclusion'] == 'failure' and fecha(r['created_at']) > AHORA - datetime.timedelta(days=7)]
        bien = next((r for r in fin if r['conclusion'] == 'success'), None)
        ultf = fin[0] if fin else None
        concl = (ultf or {}).get('conclusion')
        # Un fallo viejo de una tarea que ya no se usa no es un problema de hoy: se marca «antigua»
        if concl == 'failure' and fecha(ultf['created_at']) < AHORA - datetime.timedelta(days=14): concl = 'antigua'
        tareas.append({'nombre': w['name'], 'archivo': w['path'].split('/')[-1], 'url': w['html_url'],
                       'estado': ult['status'], 'conclusion': concl, 'fecha': ult['created_at'],
                       'run': (ultf or ult)['id'], 'run_url': (ultf or ult)['html_url'], 'fallos_7d': len(fallos7),
                       'ultimo_bien': bien['created_at'] if bien else None})
    # mal: la última ejecución terminada falló
    tareas.sort(key=lambda t: (t['conclusion'] != 'failure', -t['fallos_7d'], t['nombre']))
    subir(f'auto-{NOMBRE}.json', {'repo': NOMBRE, 'generado': AHORA.strftime('%Y-%m-%dT%H:%MZ'), 'tareas': tareas})
    print(len(tareas), 'tareas;', sum(1 for t in tareas if t['conclusion'] == 'failure'), 'con la última ejecución fallida')


# ---------------------------------------------------------------- 2. acciones pedidas desde el admin
def acciones():
    try: cola = json.loads(remoto(f'cat {CTL}/acciones.json 2>/dev/null') or '[]')
    except Exception: cola = []
    try: hechas = json.loads(remoto(f'cat {CTL}/hechas-{NOMBRE}.json 2>/dev/null') or '{}')
    except Exception: hechas = {}
    _, info = gh(''); rama = info.get('default_branch', 'main')
    nuevas = 0
    for a in cola:
        if a.get('repo') != NOMBRE or a['id'] in hechas: continue
        try:
            if datetime.datetime.strptime(a['fecha'], '%Y-%m-%d %H:%M').replace(tzinfo=datetime.timezone.utc) < AHORA - datetime.timedelta(days=3):
                hechas[a['id']] = {'fecha': AHORA.strftime('%Y-%m-%d %H:%M'), 'ok': False, 'detalle': 'Caducada: tenía más de 3 días'}; continue
        except Exception: pass
        t = a['tipo']
        if t == 'reintentar':
            c, r = gh(f"/actions/runs/{a['run']}/rerun-failed-jobs", {})
            if c >= 300: c, r = gh(f"/actions/runs/{a['run']}/rerun", {})
        elif t == 'lanzar':
            c, r = gh(f"/actions/workflows/{a['workflow']}/dispatches", {'ref': rama})
        elif t == 'colegios_tanda':
            c, r = gh('/actions/workflows/colegios-envio.yml/dispatches', {'ref': rama, 'inputs': {'accion': 'lote', 'n': str(a.get('n') or 30)}})
        elif t == 'generar_leccion':
            c, r = gh('/actions/workflows/video-leccion.yml/dispatches', {'ref': rama, 'inputs': {'leccion': a['leccion']}})
        else:
            c, r = 400, {'message': 'Acción no disponible en este repositorio'}
        ok = c < 300
        hechas[a['id']] = {'fecha': AHORA.strftime('%Y-%m-%d %H:%M'), 'ok': ok, 'detalle': 'Lanzada en GitHub' if ok else (r.get('message') or str(c))[:200]}
        nuevas += 1; print('acción', t, a['id'], 'ok' if ok else 'fallo', '' if ok else r)
    hechas = dict(list(hechas.items())[-300:])
    subir(f'hechas-{NOMBRE}.json', hechas)
    print(nuevas, 'acciones ejecutadas')


# ---------------------------------------------------------------- 3. vídeos de los cursos (repositorio aurzane)
def videos():
    sys.path.insert(0, 'tools/video_curso')
    import video_leccion as V
    seed = 'supabase/seed/cursos_neuro_300260.sql'
    _, mods, lecs = V.cargar(seed)
    orden = {m['id']: m.get('orden', 0) for m in mods}
    tit_mod = {m['id']: V.limpio(m['titulo']) for m in mods}
    subprocess.run(['git', 'fetch', '-q', 'origin', 'videos'], check=False)
    ls = subprocess.run(['git', 'ls-tree', '-r', '--name-only', 'FETCH_HEAD'], capture_output=True, text=True).stdout.split()
    hechos = {p.split('/')[0] for p in ls if p.endswith('.mp4') and '/' in p and not p.split('/')[1].startswith(('short', 'mudo'))}
    lista = []
    slug_mod = {m['id']: m['slug'] for m in mods}
    from collections import Counter
    repes = Counter(l['slug'] for l in lecs)
    primera = {}
    for l in lecs: primera.setdefault(l['slug'], l['id'])   # el generador, con el nombre solo, toma la primera
    for l in sorted(lecs, key=lambda l: (orden.get(l['module_id'], 0), l.get('orden', 0))):
        # nombre único de la lección: «tema--leccion» cuando el nombre se repite en varios temas
        clave = l['slug'] if repes[l['slug']] == 1 else slug_mod[l['module_id']] + '--' + l['slug']
        s = clave if clave in hechos or not (repes[l['slug']] > 1 and primera[l['slug']] == l['id'] and l['slug'] in hechos) else l['slug']
        d = {'slug': s, 'titulo': V.limpio(l['titulo']), 'tema': tit_mod.get(l['module_id'], ''), 'tiene_video': s in hechos}
        if s in hechos:
            def leer(p):
                return subprocess.run(['git', 'show', f'FETCH_HEAD:{s}/{p}'], capture_output=True).stdout
            try: y = json.loads(leer('youtube.json') or b'{}')
            except Exception: y = {}
            try: rv = json.loads(leer('revision/informe.json') or b'{}')
            except Exception: rv = {}
            d.update({'titulo_yt': y.get('titulo'), 'duracion': y.get('duracion'), 'capitulos': len(y.get('capitulos') or []),
                      'shorts': sum(1 for p in ls if p.startswith(s + '/short-')), 'avisos_diseno': rv.get('con_fallos'),
                      'pantallas': rv.get('pantallas'), 'github': f'https://github.com/{REPO}/tree/videos/{s}',
                      'miniatura': f'https://aurzane.com/panel/videos/{s}.jpg',
                      'miniatura_b': f'https://aurzane.com/panel/videos/{s}-b.jpg' if f'{s}/miniatura-b.jpg' in ls else None,
                      'subtitulos': f'{s}/subtitulos.srt' in ls})
            # Shorts, textos de YouTube y subtítulos al servidor, para que los publique youtube_curso.py del repositorio público
            # y el admin muestre el kit. 20/12/2026: «listo» guarda la versión del vídeo: si se regenera, se vuelve a subir todo.
            ver = subprocess.run(['git', 'rev-parse', f'FETCH_HEAD:{s}/{s}.mp4'], capture_output=True, text=True).stdout.strip() or 'x'
            if SSH and remoto(f'cat {CTL}/yt/{s}/listo 2>/dev/null').strip() != ver:
                for p in ['youtube.json', 'subtitulos.srt'] + sorted(x.split('/')[1] for x in ls if x.startswith(s + '/short-') and x.endswith('.mp4')):
                    datos = leer(p)
                    if datos: subprocess.run(SSH + [DEST, f'mkdir -p {CTL}/yt/{s} && chmod 700 {CTL}/yt && cat > {CTL}/yt/{s}/{p}'], input=datos, timeout=600)
                remoto(f'echo {ver} > {CTL}/yt/{s}/listo')
                for m, dest in (('miniatura.jpg', f'{s}.jpg'), ('miniatura-b.jpg', f'{s}-b.jpg')):
                    mini = leer(m)
                    if mini: subprocess.run(SSH + [DEST, f'mkdir -p www/aurzane.com/public_html/panel/videos && cat > www/aurzane.com/public_html/panel/videos/{dest}'], input=mini, timeout=120)
        lista.append(d)
    _, r = gh('/actions/workflows/video-leccion.yml/runs?per_page=5')
    en_curso = [x for x in r.get('workflow_runs', []) if x['status'] != 'completed']
    subir('videos.json', {'generado': AHORA.strftime('%Y-%m-%dT%H:%MZ'), 'lecciones': lista, 'en_curso': len(en_curso),
                          'en_curso_url': en_curso[0]['html_url'] if en_curso else None})
    print(len(lista), 'lecciones;', len(hechos), 'con vídeo')


# ---------------------------------------------------------------- 4. apps (en el repositorio público, que no gasta minutos)
# Catálogo de apps de la fábrica (aurzane-apps). Al crear una app nueva, se añade aquí.
APPS = [{'id': 'universidades', 'nombre': 'Universidades: Test Vocacional', 'paquete': 'com.aurzane.universidades',
         'slug': 'aurzane-universidades', 'proyecto': '8fdbe080-789b-4ce0-9efc-70664591341b', 'estado': 'En preparación para Google Play'}]


def apps():
    exp = os.environ.get('EXPO_TOKEN', '')
    out = []
    for a in APPS:
        d = dict(a, play=f"https://play.google.com/store/apps/details?id={a['paquete']}", compilaciones=[])
        # ficha pública de Google Play: si ya está publicada, se ven valoración y descargas sin credenciales
        try:
            h = urllib.request.urlopen(urllib.request.Request(d['play'] + '&hl=es', headers={'User-Agent': 'Mozilla/5.0'}), timeout=30).read().decode('utf-8', 'replace')
            import re
            d['publicada'] = True
            m = re.search(r'"(\d[\d.,]*\s*(?:mil|M)?\+?)"\s*,\s*"Descargas"', h) or re.search(r'>(\d[\d.,]*\s*(?:mil|M)?\+)<[^>]*>\s*<[^>]*>Descargas', h)
            if m: d['descargas'] = m.group(1)
            m = re.search(r'"(\d[.,]\d)"\s*,\s*"(?:Valoración|estrellas)', h) or re.search(r'aria-label="Valoración: (\d[.,]\d)', h)
            if m: d['valoracion'] = m.group(1)
        except urllib.error.HTTPError as e:
            d['publicada'] = False if e.code == 404 else None
        except Exception:
            d['publicada'] = None
        if exp:
            tmp = f"/tmp/app-{a['id']}"; os.makedirs(tmp, exist_ok=True)
            json.dump({'expo': {'name': a['nombre'], 'slug': a['slug'], 'owner': 'aurzane', 'extra': {'eas': {'projectId': a['proyecto']}}}}, open(tmp + '/app.json', 'w'))
            r = subprocess.run('npx -y eas-cli@latest build:list --json --non-interactive --limit 8', shell=True, cwd=tmp, capture_output=True, text=True, timeout=600,
                               env=dict(os.environ, EXPO_TOKEN=exp))
            try:
                for b in json.loads(r.stdout[r.stdout.index('['):]):
                    art = b.get('artifacts') or {}
                    d['compilaciones'].append({'id': b.get('id'), 'estado': b.get('status'), 'perfil': b.get('buildProfile'), 'version': b.get('appVersion'),
                                               'codigo': b.get('appBuildVersion'), 'fecha': b.get('createdAt'), 'descarga': art.get('buildUrl') or art.get('applicationArchiveUrl'),
                                               'error': (b.get('error') or {}).get('message')})
            except Exception as e:
                d['error_expo'] = (r.stderr or str(e))[-300:]
        out.append(d)
    subir('apps.json', {'generado': AHORA.strftime('%Y-%m-%dT%H:%MZ'), 'apps': out, 'falta_expo': not exp})
    print(len(out), 'apps', '(sin EXPO_TOKEN: sin compilaciones)' if not exp else '')


if __name__ == '__main__':
    for paso in (automatizaciones, acciones) + ((videos,) if NOMBRE == 'aurzane' else (apps,)):
        try: paso()
        except Exception as e: print('::warning::', paso.__name__, e)
