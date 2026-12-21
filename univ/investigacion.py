"""En qué investiga cada universidad (21/12/2026). Contenido propio y útil para las fichas de NEXUS que el detector de
calidad marca como «hechas en serie»: en lugar de sacarlas de Google, se les añaden datos reales y distintos para cada
institución.
Fuente: OpenAlex (datos abiertos CC0). Para cada universidad con ficha en OpenAlex (el identificador I… que ya guarda
univ/ranking.py en ranking.json) se piden, de 50 en 50, sus «topics» y sus «counts_by_year». De ahí sale:
  - las áreas en las que más publica (campos de OpenAlex, traducidos) con su porcentaje,
  - sus líneas concretas más fuertes (subcampos, traducidos cuando hay traducción; si no, en inglés),
  - publicaciones y citas de los últimos años.
Salida: univ/data/investigacion.json {"I123": {"campos": [[nombre, %], ...], "lineas": [...], "anos": [[año, pub, citas], ...]}}
Uso: python3 univ/investigacion.py univ/data   (lo corre cada mes .github/workflows/univ-investigacion.yml)"""
import json, os, sys, time, urllib.request, urllib.parse
D = sys.argv[1] if len(sys.argv) > 1 else 'univ/data'
API = 'https://api.openalex.org/institutions'
CORREO = 'hola@aurzane.com'
SALIDA = os.path.join(D, 'investigacion.json')

# Los 26 campos de OpenAlex (clasificación ASJC)
CAMPOS = {
    'Agricultural and Biological Sciences': 'Ciencias agrarias y biológicas', 'Arts and Humanities': 'Artes y humanidades',
    'Biochemistry, Genetics and Molecular Biology': 'Bioquímica, genética y biología molecular', 'Business, Management and Accounting': 'Empresa, gestión y contabilidad',
    'Chemical Engineering': 'Ingeniería química', 'Chemistry': 'Química', 'Computer Science': 'Informática', 'Decision Sciences': 'Ciencias de la decisión',
    'Earth and Planetary Sciences': 'Ciencias de la Tierra y planetarias', 'Economics, Econometrics and Finance': 'Economía y finanzas', 'Energy': 'Energía',
    'Engineering': 'Ingeniería', 'Environmental Science': 'Ciencias ambientales', 'Immunology and Microbiology': 'Inmunología y microbiología',
    'Materials Science': 'Ciencia de materiales', 'Mathematics': 'Matemáticas', 'Medicine': 'Medicina', 'Neuroscience': 'Neurociencia', 'Nursing': 'Enfermería',
    'Pharmacology, Toxicology and Pharmaceutics': 'Farmacología y farmacia', 'Physics and Astronomy': 'Física y astronomía', 'Psychology': 'Psicología',
    'Social Sciences': 'Ciencias sociales', 'Veterinary': 'Veterinaria', 'Dentistry': 'Odontología', 'Health Professions': 'Profesiones sanitarias',
}
# Subcampos frecuentes (el resto se deja en inglés, que es su nombre oficial en OpenAlex)
SUB = {
    'Education': 'Educación', 'Sociology and Political Science': 'Sociología y ciencia política', 'Political Science and International Relations': 'Ciencia política y relaciones internacionales',
    'Economics and Econometrics': 'Economía y econometría', 'Clinical Psychology': 'Psicología clínica', 'Social Psychology': 'Psicología social',
    'Developmental and Educational Psychology': 'Psicología del desarrollo y de la educación', 'Experimental and Cognitive Psychology': 'Psicología experimental y cognitiva',
    'Cognitive Neuroscience': 'Neurociencia cognitiva', 'Cellular and Molecular Neuroscience': 'Neurociencia celular y molecular', 'Psychiatry and Mental health': 'Psiquiatría y salud mental',
    'Public Health, Environmental and Occupational Health': 'Salud pública, ambiental y laboral', 'Oncology': 'Oncología', 'Cardiology and Cardiovascular Medicine': 'Cardiología',
    'Surgery': 'Cirugía', 'Infectious Diseases': 'Enfermedades infecciosas', 'Pediatrics, Perinatology and Child Health': 'Pediatría y salud infantil',
    'Molecular Biology': 'Biología molecular', 'Genetics': 'Genética', 'Ecology, Evolution, Behavior and Systematics': 'Ecología y evolución', 'Plant Science': 'Biología vegetal',
    'Animal Science and Zoology': 'Zoología', 'Food Science': 'Ciencia de los alimentos', 'Agronomy and Crop Science': 'Agronomía',
    'Artificial Intelligence': 'Inteligencia artificial', 'Computer Networks and Communications': 'Redes y comunicaciones', 'Information Systems': 'Sistemas de información',
    'Software': 'Software', 'Computer Vision and Pattern Recognition': 'Visión por computador', 'Electrical and Electronic Engineering': 'Ingeniería eléctrica y electrónica',
    'Mechanical Engineering': 'Ingeniería mecánica', 'Civil and Structural Engineering': 'Ingeniería civil', 'Biomedical Engineering': 'Ingeniería biomédica',
    'Control and Systems Engineering': 'Ingeniería de control y sistemas', 'Industrial and Manufacturing Engineering': 'Ingeniería industrial', 'Aerospace Engineering': 'Ingeniería aeroespacial',
    'Renewable Energy, Sustainability and the Environment': 'Energías renovables y sostenibilidad', 'Pollution': 'Contaminación', 'Global and Planetary Change': 'Cambio global',
    'Management Science and Operations Research': 'Investigación operativa', 'Marketing': 'Marketing', 'Strategy and Management': 'Estrategia y dirección',
    'Finance': 'Finanzas', 'Accounting': 'Contabilidad', 'History': 'Historia', 'Philosophy': 'Filosofía', 'Literature and Literary Theory': 'Literatura',
    'Language and Linguistics': 'Lengua y lingüística', 'Linguistics and Language': 'Lingüística', 'Music': 'Música', 'Visual Arts and Performing Arts': 'Artes visuales y escénicas',
    'Law': 'Derecho', 'Geography, Planning and Development': 'Geografía y urbanismo', 'Anthropology': 'Antropología', 'Communication': 'Comunicación',
    'Library and Information Sciences': 'Documentación', 'Health': 'Salud', 'Nursing': 'Enfermería', 'Pharmacology': 'Farmacología', 'Organic Chemistry': 'Química orgánica',
    'Analytical Chemistry': 'Química analítica', 'Materials Chemistry': 'Química de materiales', 'Condensed Matter Physics': 'Física de la materia condensada',
    'Astronomy and Astrophysics': 'Astronomía y astrofísica', 'Statistics and Probability': 'Estadística y probabilidad', 'Applied Mathematics': 'Matemática aplicada',
    'Geology': 'Geología', 'Oceanography': 'Oceanografía', 'Atmospheric Science': 'Ciencias atmosféricas', 'Architecture': 'Arquitectura', 'Building and Construction': 'Construcción',
    'Tourism, Leisure and Hospitality Management': 'Turismo y hostelería', 'Sports Science': 'Ciencias del deporte', 'Physical Therapy, Sports Therapy and Rehabilitation': 'Fisioterapia y rehabilitación',
    'Epidemiology': 'Epidemiología', 'Endocrinology, Diabetes and Metabolism': 'Endocrinología', 'Neurology': 'Neurología', 'Obstetrics and Gynecology': 'Obstetricia y ginecología',
    'Immunology': 'Inmunología', 'Microbiology': 'Microbiología', 'Veterinary': 'Veterinaria', 'Dentistry': 'Odontología', 'Gastroenterology': 'Gastroenterología',
    'Pulmonary and Respiratory Medicine': 'Neumología', 'Ophthalmology': 'Oftalmología', 'Radiology, Nuclear Medicine and Imaging': 'Radiología', 'Nutrition and Dietetics': 'Nutrición y dietética',
}


def pedir(url):
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'AURZANE-NEXUS/1.0 (mailto:' + CORREO + ')'}), timeout=60) as r:
                return json.load(r)
        except Exception as e:
            print('reintento', i + 1, str(e)[:80]); time.sleep(3 * (i + 1))
    return None


rk = json.load(open(os.path.join(D, 'ranking.json'), encoding='utf-8'))
ids = sorted({v[5] for t in ('dom', 'nom') for v in rk.get(t, {}).values() if isinstance(v, list) and len(v) > 5 and str(v[5]).startswith('I')})
print('instituciones con ficha en OpenAlex:', len(ids))
res = {}
ano_actual = time.gmtime().tm_year
for i in range(0, len(ids), 50):
    lote = ids[i:i + 50]
    r = pedir(API + '?' + urllib.parse.urlencode({'filter': 'openalex_id:' + '|'.join(lote), 'select': 'id,topics,counts_by_year,works_count',
                                                   'per-page': 50, 'mailto': CORREO}))
    for x in (r or {}).get('results', []):
        iid = x['id'].rsplit('/', 1)[-1]
        tp = x.get('topics') or []
        if not tp: continue
        por_campo, por_sub = {}, {}
        for t in tp:
            n = t.get('count') or 0
            f = (t.get('field') or {}).get('display_name'); s = (t.get('subfield') or {}).get('display_name')
            if f: por_campo[f] = por_campo.get(f, 0) + n
            if s: por_sub[s] = por_sub.get(s, 0) + n
        tot = sum(por_campo.values()) or 1
        campos = [[CAMPOS.get(f, f), round(100 * n / tot)] for f, n in sorted(por_campo.items(), key=lambda z: -z[1])[:5] if 100 * n / tot >= 3]
        lineas = [SUB.get(s, s) for s, _ in sorted(por_sub.items(), key=lambda z: -z[1])[:6]]
        anos = sorted([[c['year'], c.get('works_count', 0), c.get('cited_by_count', 0)] for c in (x.get('counts_by_year') or [])
                       if ano_actual - 6 <= c['year'] < ano_actual], reverse=True)[:5]
        if campos: res[iid] = {'campos': campos, 'lineas': lineas, 'anos': anos}
    if i % 2000 == 0: print(i, 'procesadas;', len(res), 'con datos', flush=True)
    time.sleep(0.15)
if len(res) < 1000:
    raise SystemExit(f'Solo {len(res)} instituciones con datos: se deja el archivo anterior')
json.dump({'_fuente': 'OpenAlex (CC0)', '_fecha': time.strftime('%Y-%m-%d'), **res}, open(SALIDA, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('guardado', SALIDA, len(res), 'instituciones')
