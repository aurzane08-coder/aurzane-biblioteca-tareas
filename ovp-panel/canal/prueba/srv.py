import http.server, os, json, subprocess, re
R='/tmp/sim/www/ovp.aurzane.com/public_html'
U={'ana':('00000000-0000-0000-0000-0000000000a1','ana@x.com'),'beto':('00000000-0000-0000-0000-0000000000b2','beto@x.com'),
   'dece':('00000000-0000-0000-0000-0000000000e5','dece@col.ec'),'dani':('00000000-0000-0000-0000-0000000000d4','dani@x.com')}
C1='11111111-1111-1111-1111-111111111111'
def lit(v):
    if v is None: return 'null'
    if isinstance(v,bool): return 'true' if v else 'false'
    if isinstance(v,(int,float)): return str(v)
    if isinstance(v,list): return "'{"+','.join(str(x) for x in v)+"}'"
    return "'"+str(v).replace("'","''")+"'"
CANNED={
 'colegio_mis_colegios':[{'id':C1,'nombre':'Colegio Militar','subtitulo':'N.º 12 «Capitán Giovanni Calles»','institucion':'COMIL 12','codigo':'comil12','escudo_url':None,'color_acento':'#C9A24B','rol':'orientador','enfoque':'militar','activo':True}],
 'colegio_activar':0,'colegio_pendiente':False,'colegio_intereses':[],
 'colegio_estudiantes':[{'cliente_id':'aaaaaaaa-0000-0000-0000-000000000001','nombre':'Ana Pérez','curso':'3.º BGU','creado':'2026-11-20T10:00:00Z','elegidas':6,'completadas':3,'ultima':'2026-12-05T10:00:00Z','terminado':None,'comparte':False},
   {'cliente_id':'aaaaaaaa-0000-0000-0000-000000000002','nombre':'Beto Ruiz','curso':'2.º BGU','creado':'2026-11-21T10:00:00Z','elegidas':6,'completadas':6,'ultima':'2026-12-06T10:00:00Z','terminado':'2026-12-06T10:00:00Z','comparte':True}],
 'ovp_mi_colegio':[{'nombre':'Colegio Militar','subtitulo':'N.º 12','comparte':False}],
}
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory=R,**k)
    def log_message(s,*a): pass
    def do_POST(s):
        n=int(s.headers.get('content-length',0)); b=json.loads(s.rfile.read(n) or b'{}')
        fn=s.path.split('/rpc/')[1]; who=b.get('who'); args=b.get('args') or {}
        if not fn.startswith('canal_'):
            out={'data':CANNED.get(fn),'error':None}
        else:
            uid,em=U[who]
            sql=f"set role authenticated; set request.jwt.claim.sub='{uid}'; set request.jwt.claim.email='{em}'; select to_jsonb(public.{fn}("+', '.join(f'{k} => {lit(v)}' for k,v in args.items())+"));"
            r=subprocess.run(['psql','-h','/tmp/pg','-p','5499','-U','postgres','-d','canal','-At','-v','ON_ERROR_STOP=1','-c',sql],capture_output=True,text=True)
            lines=[l for l in r.stdout.split('\n') if l not in ('SET','')]
            if r.returncode: out={'data':None,'error':{'message':re.sub(r'^.*?ERROR:\s*','',r.stderr.strip().split('\n')[0])}}
            else: out={'data':json.loads(lines[-1]) if lines and lines[-1] else None,'error':None}
        d=json.dumps(out).encode(); s.send_response(200); s.send_header('content-type','application/json'); s.send_header('content-length',len(d)); s.end_headers(); s.wfile.write(d)
http.server.ThreadingHTTPServer(('127.0.0.1',8765),H).serve_forever()
