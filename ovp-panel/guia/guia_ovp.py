"""Guía de AURZANE OVP para colegios y estudiantes en PDF (06/12/2026), en español e inglés.
Misma plantilla de marca que las guías de autor (guias-autor/plantilla.css): portada con foto real del banco de NEXUS,
créditos, índice, capítulos con capturas reales del panel y del portal, una pausa con foto y contraportada.
El texto es el de los documentos de la guía («Guía de AURZANE OVP para colegios y estudiantes» y su versión en inglés).
Salida: ovp-panel/guia/salida/guia-aurzane-ovp-es.pdf y guia-aurzane-ovp-en.pdf (+ PNG de muestra con --png).
Uso: python3 ovp-panel/guia/guia_ovp.py [--png]"""
import base64, datetime, html, json, os, re, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(RAIZ, 'guias-autor'))
import generar as G   # noqa: E402

SAL = os.path.join(AQUI, 'salida')
# paleta de OVP: azul petróleo sereno (nada de rosa)
E = {'acento': '#1F6F8B', 'tinta': '#0F2430', 'claro': '#E3F0F5', 'pizarra': '#45606C'}
AUTOR = 'Dr. Adrian Sánchez Samaniego'

CSS_EXTRA = '''
.cap p a,.cap li a,.cap td a{color:var(--violeta);text-decoration:underline;text-decoration-thickness:.5pt;text-underline-offset:1.5pt}
.cap h3{font:800 12pt 'Manrope',sans-serif;margin:8mm 0 2mm;color:var(--violeta);break-after:avoid}
.fig{margin:5mm 0 7mm;break-inside:avoid}
.fig img{display:block;width:100%;border:1px solid var(--linea);border-radius:2.5mm}
.fig figcaption{font:500 8pt 'Manrope',sans-serif;color:var(--gris);margin-top:2mm;text-align:left}
table.t{width:100%;border-collapse:collapse;font:500 8.8pt/1.45 'Manrope',sans-serif;margin:4mm 0 6mm;break-inside:avoid}
table.t th{text-align:left;font-weight:800;color:var(--tinta);border-bottom:2px solid var(--violeta);padding:2.2mm 2.5mm}
table.t td{border-bottom:1px solid var(--linea);padding:2.4mm 2.5mm;vertical-align:top;text-align:left}
table.t tr.rec td{background:var(--lavanda)}
table.t td:first-child{font-weight:700;color:var(--tinta)}
code{font:600 8.4pt 'Manrope',sans-serif;background:var(--lavanda);padding:.6mm 1.6mm;border-radius:1mm;word-break:break-all}
.faq{border-bottom:1px solid var(--linea);padding:3mm 0;break-inside:avoid}
.faq b{display:block;font:800 10pt 'Manrope',sans-serif;margin-bottom:1mm}
.faq p{margin:0}
ol.pasos li strong strong,ol.pasos li>strong~strong{display:inline}
'''

# ------------------------------------------------------------------ textos
# bloques: ('p', txt) · ('h', txt) · ('lista', [..]) · ('pasos', [(titulo, texto), ..]) · ('tabla', cab, filas, fila_recomendada)
#          ('img', archivo, pie) · ('nota', titulo, txt) · ('faq', [(pregunta, respuesta), ..])
# En los textos: **negrita**, [texto](url) y `código`.
ES = {
    'lang': 'es', 'archivo': 'guia-aurzane-ovp-es',
    'tipo': 'Guía para colegios', 'titulo': 'AURZANE OVP', 'coleccion': 'Orientación vocacional-profesional',
    'subtitulo': 'Cómo activar el acceso del colegio, usar su panel y acompañar a cada estudiante hasta su informe.',
    'rol': 'Psicólogo clínico', 'contenido': 'Contenido', 'intro_eti': 'Introducción', 'intro_t': 'Antes de empezar',
    'pie': 'AURZANE OVP  ·  Guía para colegios y estudiantes  ·  aurzane.com',
    'der': 'Todos los derechos reservados.', 'copiar': 'Este documento puede compartirse libremente dentro del colegio, sin modificarlo.',
    'edicion': 'Edición', 'fotos': 'Fotografías', 'capturas': 'Capturas del panel del colegio y del portal del estudiante (el nombre de la cuenta aparece difuminado).',
    'contacto': 'AURZANE · aurzane.com · hola@aurzane.com',
    'contra': 'Elegir carrera con datos, con calma y acompañado: eso es AURZANE OVP para tu colegio.',
    'web': 'Orientación vocacional-profesional · ovp.aurzane.com · @aurzane',
    'intro': ['Esta guía reúne en un solo lugar todo lo que necesita el equipo de orientación para poner en marcha AURZANE OVP en el colegio: '
              'qué incluye, qué ruta de evaluaciones conviene a cada curso, cómo se activa el acceso y cómo se usa el panel día a día.',
              'La segunda parte está pensada para compartirla con los estudiantes: cómo crean su cuenta con el enlace del colegio y cómo usan su portal '
              'hasta tener su informe. Puedes leerla entera o ir directamente a la parte que necesites.'],
    'pausa': {'frase': 'Una buena decisión de carrera empieza por conocerse, no por adivinar.',
              'cifra': '55 min', 'dato': 'Lo que dura la ruta Estándar, la que recomendamos para la mayoría de los cursos. Se puede hacer en varios días.'},
    'caps': [
        ('Qué es AURZANE OVP', None, [
            ('p', 'AURZANE OVP es un proceso de orientación vocacional-profesional en línea: cada estudiante hace evaluaciones psicológicas estandarizadas '
                  'y recibe un informe integrado con gráficos y recomendaciones de carrera. Lo dirige el ' + AUTOR + ' (Registro SENESCYT N.º 1033-2023-2618464).'),
            ('h', 'Lo que recibe el colegio'),
            ('lista', ['**Un enlace y un código QR propios** para que sus estudiantes se registren y queden vinculados al colegio.',
                       '**Un panel del colegio** en [ovp.aurzane.com/colegio.html](https://ovp.aurzane.com/colegio.html) con el avance de cada estudiante en tiempo real y la lista descargable en CSV.',
                       '**El informe de cada estudiante con el membrete del colegio**: su color, su escudo y la firma de su orientador u orientadora.',
                       '**Datos de conjunto** sobre los intereses vocacionales del grupo, sin nombres, para planificar charlas y visitas a universidades.',
                       '**Un canal directo con AURZANE** desde el propio panel («Escríbenos»).']),
            ('p', 'Puedes ver cómo es un informe en el [informe de ejemplo](https://ovp.aurzane.com/informe-ejemplo.html).'),
            ('img', 'informe-ejemplo.jpg', 'Informe final con el membrete del colegio.'),
        ]),
        ('Las tres rutas y cuál recomendamos', 'Recomendamos la ruta Estándar para la mayoría de los cursos.', [
            ('p', 'Con unos 55 minutos, la **ruta Estándar** cruza intereses, hábitos de estudio y autoconcepto, que es lo que más ayuda a elegir con seguridad. '
                  'El estudiante puede hacer las evaluaciones en varios días; lo que responde se guarda solo.'),
            ('tabla', ['Ruta', 'Evaluaciones', 'Tiempo', 'Para quién'], [
                ['Básica', 'CHASIDE, Holland (RIASEC) y Hábitos de estudio', '47 min', 'Estudiantes que todavía no saben qué área les encaja'],
                ['Estándar (recomendada)', 'Las de la Básica + AF5 (autoconcepto)', '55 min', 'Estudiantes que dudan entre opciones o no se sienten capaces de la que les gusta'],
                ['Premium', 'Las de la Estándar + APT-B y APT-A (aptitudes)', '3 h 16 min, en varias sesiones', 'Carreras exigentes (ingenierías, salud, arquitectura) o para comparar lo que gusta con lo que hoy se da bien']], 1),
            ('img', 'col-paquetes.jpg', 'Los paquetes Básica, Estándar y Premium en aurzane.com/colegios.'),
            ('h', 'Qué mide cada evaluación'),
            ('tabla', ['Evaluación', 'Qué aporta al informe', 'Preguntas', 'Tiempo'], [
                ['CHASIDE', 'Áreas donde coinciden intereses y aptitudes, con carreras afines', '98', '20 min'],
                ['Holland (RIASEC)', 'Tipo de trabajo que motiva; confirma las áreas de CHASIDE desde otro ángulo', '60', '15 min'],
                ['Hábitos de estudio', 'Qué mejorar para rendir en lo que elija', '56', '12 min'],
                ['AF5', 'Cómo se ve en lo académico, social, emocional, familiar y físico', '30', '8 min'],
                ['APT-B', 'Aptitudes específicas: ortografía, lenguaje, relaciones espaciales y rapidez', '400+ ítems', '51 min'],
                ['APT-A', 'Razonamiento verbal, numérico, abstracto y mecánico', '100+ ítems', '90 min']], None),
            ('nota', 'Bueno saberlo', 'Con una sola evaluación terminada ya hay informe; cada evaluación que se añade lo completa. Para que el informe proponga carreras debe incluir CHASIDE u Holland.'),
        ]),
        ('Para el colegio: activar el acceso', 'El acceso se activa en tres pasos y queda ligado al correo de la solicitud.', [
            ('pasos', [('Solicitud.', 'El orientador o directivo la envía desde [aurzane.com/colegios](https://aurzane.com/colegios/#opciones): elige la ruta con el botón de cada paquete y rellena sus datos.'),
                       ('Aprobación.', 'Cuando AURZANE la aprueba, llega a ese correo el mensaje «Ya tienes acceso a AURZANE OVP» con el enlace del panel, el enlace para estudiantes y esta guía. Si no aparece, conviene revisar la carpeta de correo no deseado.'),
                       ('Activación con tu cuenta AURZANE ID.', 'Pulsa «Activar mi acceso al panel» en ese correo y entra con una cuenta AURZANE ID creada con **exactamente el mismo correo** de la solicitud (o con Google con ese correo). Es un enlace personal: por seguridad, el panel del colegio solo se abre con la cuenta que lo activa, y cada persona solo ve los colegios a los que AURZANE le dio acceso. Después se entra siempre por [ovp.aurzane.com/colegio.html](https://ovp.aurzane.com/colegio.html).')]),
            ('p', 'Cada persona del equipo (orientación o dirección) necesita su propio acceso: se pide escribiendo a AURZANE desde «Escríbenos» con su nombre, cargo y correo.'),
        ]),
        ('Para el colegio: el panel paso a paso', 'El panel tiene cinco partes, de arriba abajo.', [
            ('p', 'Si una persona tiene acceso a varios colegios, los cambia con el selector de la esquina.'),
            ('h', '1. Resumen e invitación'),
            ('p', 'Arriba están las cifras del colegio: estudiantes registrados, con evaluaciones en curso, que terminaron todo y que comparten su informe. '
                  'Debajo, el **enlace propio del colegio** con el botón «Copiar enlace» y su **código QR**, para enviarlo por WhatsApp o correo, o proyectarlo en clase.'),
            ('img', 'col-inicio.jpg', 'Inicio del panel del colegio.'),
            ('h', '2. Tus estudiantes'),
            ('p', 'La lista se actualiza sola con el curso, el avance, el estado y la última actividad de cada estudiante. Se puede buscar por nombre, filtrar por curso o por estado y descargar en CSV.'),
            ('lista', ['El botón «Ver informe» aparece solo cuando el estudiante decide compartirlo desde «Mi cuenta» en su portal. El informe se descarga en PDF o Word.',
                       '«Quitar del colegio» retira a alguien que no pertenece al colegio: deja de verse en el panel y no puede volver a entrar con ese enlace.']),
            ('img', 'col-estudiantes.jpg', 'Lista de estudiantes del colegio.'),
            ('h', '3. Intereses de tus estudiantes'),
            ('p', 'Cuando hay suficientes resultados, el panel muestra sin nombres cuántos estudiantes tienen cada área de CHASIDE y cada tipo de Holland como principal.'),
            ('h', '4. Personaliza el membrete de tu colegio'),
            ('p', 'En esta sección plegable el equipo elige el **color** de la banda, sube el **escudo** y añade la **firma** de su orientador u orientadora: nombre, cargo, registro profesional e imagen de la firma manuscrita. '
                  'El escudo y la firma se pueden subir desde el ordenador o el móvil, arrastrándolos, pegándolos o con su enlace; el fondo blanco se quita solo y la imagen queda guardada en AURZANE, así que no importa si después se borra del ordenador. '
                  'Al pulsar «Guardar cambios» los próximos informes salen así, firmados por el orientador del colegio.'),
            ('img', 'col-personalizar.jpg', 'Personalizar el membrete: color, escudo y firma.'),
            ('h', '5. Escríbenos'),
            ('p', 'Para recomendaciones, dudas o algo que no funcione: se elige el tipo, se escribe el mensaje y AURZANE responde al correo de la cuenta.'),
            ('img', 'col-escribenos.jpg', 'Formulario «Escríbenos».'),
        ]),
        ('Para el estudiante: crear la cuenta', 'Solo necesita el enlace de su colegio y un correo propio. Todo el proceso es gratuito.', [
            ('pasos', [('Abre el enlace del colegio', '(o escanea el QR). Tiene esta forma: `https://ovp.aurzane.com/portal.html?inst=codigo-del-colegio`. Es importante entrar por ese enlace: así queda vinculado a su colegio y su informe lleva el membrete del colegio.'),
                       ('Crea su cuenta AURZANE ID', 'con su correo y una contraseña. Si ya tiene cuenta, inicia sesión y vuelve a abrir el enlace del colegio.'),
                       ('Elige su ruta', '(Básica, Estándar o Premium) con «Elegir esta ruta»; la página baja sola hasta el botón para continuar.'),
                       ('Acepta el aviso de privacidad', 'antes de la primera evaluación. Si tiene menos de 14 años (en España) o la edad que fije la ley de su país, su madre, padre o tutor debe autorizarlo.')]),
            ('img', 'est-rutas.jpg', 'Elegir la ruta de evaluación.'),
            ('img', 'est-consentimiento.jpg', 'Aviso de privacidad y consentimiento.'),
        ]),
        ('Para el estudiante: el portal paso a paso', 'El portal está en ovp.aurzane.com/portal.html y tiene cinco secciones en el menú.', [
            ('tabla', ['Sección', 'Para qué sirve'], [
                ['Inicio', 'Indica qué evaluación toca ahora, cuántas lleva hechas y el tiempo que le queda. El botón grande abre la siguiente.'],
                ['Evaluaciones', 'Todas sus evaluaciones con su estado (pendiente o completada). Con «Quitar o añadir evaluaciones» cambia de ruta o elige una a una y pulsa «Guardar cambios».'],
                ['Mi informe', 'El informe integrado, que aparece al terminar la primera evaluación y se actualiza con cada una. Se puede leer y descargar.'],
                ['Dónde estudiar', 'Las carreras de su informe y dónde se estudian en su país: universidades, cómo es el acceso y enlaces oficiales. Puede cambiar de país si piensa estudiar fuera.'],
                ['Mi cuenta', 'Sus datos y el permiso para **compartir el informe con su colegio**: sin ese permiso, el colegio ve su avance pero no el informe.']], None),
            ('img', 'est-inicio.jpg', 'Inicio del portal del estudiante.'),
            ('img', 'est-evaluaciones.jpg', 'Evaluaciones pendientes y completadas.'),
            ('img', 'est-informe.jpg', 'Mi informe.'),
            ('img', 'est-donde.jpg', 'Dónde estudiar.'),
            ('h', 'Consejos para el estudiante'),
            ('lista', ['Puede parar una evaluación y seguir otro día: lo que responde se guarda solo.',
                       'Al marcar una respuesta, si el botón «Siguiente» no se ve, la página baja sola hasta él.',
                       'Lo mejor es leer el informe con calma y conversarlo en familia o con el orientador del colegio.']),
        ]),
        ('Privacidad y preguntas frecuentes', None, [
            ('p', 'El colegio ve el avance de cada estudiante; el informe completo solo si el propio estudiante decide compartirlo. Los datos de conjunto sobre intereses no llevan nombres.'),
            ('faq', [('¿Cuánto cuesta?', 'Por lanzamiento, todo el proceso es gratuito para colegios y estudiantes.'),
                     ('¿Qué pasa si un estudiante entró sin el enlace del colegio?', 'Basta con que vuelva a abrir el enlace del colegio con su sesión iniciada: si aún no tenía colegio, queda vinculado sin perder lo que ya hizo.'),
                     ('¿Puede firmar el informe nuestro orientador?', 'Sí. Si el colegio añade la firma en «Personaliza el membrete», firma su orientador; si no, firma el psicólogo clínico de AURZANE.'),
                     ('¿Y si un estudiante no pertenece al colegio?', 'Desde «Tus estudiantes», «Quitar del colegio» lo retira del panel; su informe pasa a ser el general de AURZANE.'),
                     ('¿Cómo contactamos con AURZANE?', 'Desde «Escríbenos» en el panel o en [hola@aurzane.com](mailto:hola@aurzane.com).')]),
        ]),
    ],
}

EN = {
    'lang': 'en', 'archivo': 'guia-aurzane-ovp-en',
    'tipo': 'Guide for schools', 'titulo': 'AURZANE OVP', 'coleccion': 'Vocational and career guidance',
    'subtitulo': 'How to activate your school’s access, use the dashboard and guide each student to their report.',
    'rol': 'Clinical psychologist', 'contenido': 'Contents', 'intro_eti': 'Introduction', 'intro_t': 'Before you start',
    'pie': 'AURZANE OVP  ·  Guide for schools and students  ·  aurzane.com',
    'der': 'All rights reserved.', 'copiar': 'This document may be shared freely within the school, without changes.',
    'edicion': 'Edition', 'fotos': 'Photographs', 'capturas': 'Screenshots of the school dashboard and the student portal (the account name is blurred). The platform is in Spanish; button names are given in Spanish with their meaning.',
    'contacto': 'AURZANE · aurzane.com · hola@aurzane.com',
    'contra': 'Choosing a degree with data, calmly and with support: that is AURZANE OVP for your school.',
    'web': 'Vocational and career guidance · ovp.aurzane.com · @aurzane',
    'intro': ['This guide brings together everything the counselling team needs to launch AURZANE OVP at the school: what it includes, '
              'which assessment route suits each class, how access is activated and how to use the dashboard day to day.',
              'The second part is meant to be shared with students: how they create their account with the school link and how they use '
              'their portal until they have their report. Read it all, or go straight to the part you need.'],
    'pausa': {'frase': 'A good career decision starts with knowing yourself, not with guessing.',
              'cifra': '55 min', 'dato': 'How long the Standard route takes, the one we recommend for most classes. It can be done over several days.'},
    'caps': [
        ('What AURZANE OVP is', None, [
            ('p', 'AURZANE OVP is an online vocational and career guidance process: each student takes standardized psychological assessments and receives an '
                  'integrated report with charts and career recommendations. It is led by ' + AUTOR + ' (SENESCYT Registration No. 1033-2023-2618464).'),
            ('h', 'What the school receives'),
            ('lista', ['**Its own link and QR code** so its students sign up and are linked to the school.',
                       '**A school dashboard** at [ovp.aurzane.com/colegio.html](https://ovp.aurzane.com/colegio.html) with each student’s progress in real time and a downloadable CSV list.',
                       '**Each student’s report with the school letterhead**: its colour, its crest and the signature of its school counsellor.',
                       '**Group data** on the class’s vocational interests, without names, to plan talks and university visits.',
                       '**A direct channel to AURZANE** from the dashboard itself («Escríbenos», Write to us).']),
            ('p', 'You can see what a report looks like in the [sample report](https://ovp.aurzane.com/informe-ejemplo.html).'),
            ('img', 'informe-ejemplo.jpg', 'Final report with the school letterhead.'),
        ]),
        ('The three routes and which one we recommend', 'We recommend the Standard route for most classes.', [
            ('p', 'In about 55 minutes the **Standard route** combines interests, study habits and self-concept, which is what helps most to choose with confidence. '
                  'Students can take the assessments over several days; their answers are saved automatically.'),
            ('tabla', ['Route', 'Assessments', 'Time', 'Best for'], [
                ['Basic (Básica)', 'CHASIDE, Holland (RIASEC) and Study habits', '47 min', 'Students who don’t yet know which field suits them'],
                ['Standard (Estándar, recommended)', 'Basic + AF5 (self-concept)', '55 min', 'Students torn between options, or who doubt they can manage the one they like'],
                ['Premium', 'Standard + APT-B and APT-A (aptitudes)', '3 h 16 min, over several sessions', 'Demanding degrees (engineering, health, architecture), or to compare what they like with what they are good at today']], 1),
            ('img', 'col-paquetes.jpg', 'The Basic, Standard and Premium packages at aurzane.com/colegios.'),
            ('h', 'What each assessment measures'),
            ('tabla', ['Assessment', 'What it adds to the report', 'Questions', 'Time'], [
                ['CHASIDE', 'Fields where interests and aptitudes match, with related degrees', '98', '20 min'],
                ['Holland (RIASEC)', 'The kind of work that motivates them; confirms the CHASIDE fields from another angle', '60', '15 min'],
                ['Study habits', 'What to improve to do well in what they choose', '56', '12 min'],
                ['AF5', 'How they see themselves academically, socially, emotionally, at home and physically', '30', '8 min'],
                ['APT-B', 'Specific aptitudes: spelling, language, spatial relations and speed', '400+ items', '51 min'],
                ['APT-A', 'Verbal, numerical, abstract and mechanical reasoning', '100+ items', '90 min']], None),
            ('nota', 'Good to know', 'As soon as one assessment is finished there is a report; each assessment added completes it. For the report to suggest degrees it must include CHASIDE or Holland.'),
        ]),
        ('For the school: activating access', 'Access is activated in three steps and is tied to the email used in the request.', [
            ('pasos', [('Request.', 'The counsellor or school leader sends it from [aurzane.com/colegios](https://aurzane.com/colegios/#opciones): they pick the route with each package’s button and fill in their details.'),
                       ('Approval.', 'When AURZANE approves it, that email address receives the message «Ya tienes acceso a AURZANE OVP» (You now have access) with the dashboard link, the student link and this guide. If it doesn’t show up, check the spam folder.'),
                       ('Activation with your AURZANE ID account.', 'Press «Activar mi acceso al panel» (Activate my access) in that email and sign in with an AURZANE ID account created with **exactly the same email** used in the request (or with Google using that email). It is a personal link: for security, the school dashboard only opens with the account that activates it, and each person only sees the schools AURZANE gave them access to. Afterwards, sign in at [ovp.aurzane.com/colegio.html](https://ovp.aurzane.com/colegio.html).')]),
            ('p', 'Each team member (counselling or management) needs their own access: request it by writing to AURZANE from «Escríbenos» with their name, role and email.'),
        ]),
        ('For the school: the dashboard step by step', 'The dashboard has five parts, from top to bottom.', [
            ('p', 'If someone has access to several schools, they switch with the selector in the corner.'),
            ('h', '1. Summary and invitation'),
            ('p', 'At the top are the school’s figures: students registered, with assessments in progress, who finished everything and who share their report. '
                  'Below is the **school’s own link** with the «Copiar enlace» (Copy link) button and its **QR code**, to send by WhatsApp or email, or project in class.'),
            ('img', 'col-inicio.jpg', 'School dashboard home.'),
            ('h', '2. Your students'),
            ('p', 'The list updates itself with each student’s class, progress, status and last activity. You can search by name, filter by class or status and download it as CSV.'),
            ('lista', ['The «Ver informe» (View report) button only appears when the student chooses to share it from «Mi cuenta» (My account) in their portal. The report downloads as PDF or Word.',
                       '«Quitar del colegio» (Remove from school) removes someone who doesn’t belong to the school: they no longer appear in the dashboard and can’t re-enter with that link.']),
            ('img', 'col-estudiantes.jpg', 'The school’s student list.'),
            ('h', '3. Your students’ interests'),
            ('p', 'When there are enough results, the dashboard shows, without names, how many students have each CHASIDE field and each Holland type as their main one.'),
            ('h', '4. Customise your school letterhead'),
            ('p', 'In this collapsible section the team chooses the band **colour**, uploads the **crest** and adds the **signature** of its school counsellor: name, role, professional registration and an image of the handwritten signature. '
                  'The crest and signature can be uploaded from a computer or phone, by dragging, pasting or with their link; the white background is removed automatically and the image is stored at AURZANE, so it doesn’t matter if it is later deleted from the computer. '
                  'After pressing «Guardar cambios» (Save changes) the next reports come out this way, signed by the school’s counsellor.'),
            ('img', 'col-personalizar.jpg', 'Customise the letterhead: colour, crest and signature.'),
            ('h', '5. Write to us'),
            ('p', 'For recommendations, questions or something that isn’t working: choose the type, write the message and AURZANE replies to the account’s email.'),
            ('img', 'col-escribenos.jpg', '«Escríbenos» (Write to us) form.'),
        ]),
        ('For the student: creating the account', 'They only need their school’s link and their own email. The whole process is free.', [
            ('pasos', [('Open the school link', '(or scan the QR). It looks like this: `https://ovp.aurzane.com/portal.html?inst=school-code`. It’s important to come in through that link: that way they’re linked to their school and the report carries the school letterhead.'),
                       ('Create an AURZANE ID account', 'with their email and a password. If they already have an account, they sign in and open the school link again.'),
                       ('Choose a route', '(Basic, Standard or Premium) with «Elegir esta ruta» (Choose this route); the page scrolls down by itself to the button to continue.'),
                       ('Accept the privacy notice', 'before the first assessment. If they are under 14 (in Spain) or the age set by their country’s law, their mother, father or guardian must authorise it.')]),
            ('img', 'est-rutas.jpg', 'Choosing the assessment route.'),
            ('img', 'est-consentimiento.jpg', 'Privacy notice and consent.'),
        ]),
        ('For the student: the portal step by step', 'The portal is at ovp.aurzane.com/portal.html and has five sections in the menu.', [
            ('tabla', ['Section', 'What it’s for'], [
                ['Inicio (Home)', 'Shows which assessment is next, how many are done and the time left. The big button opens the next one.'],
                ['Evaluaciones (Assessments)', 'All their assessments with their status (pending or completed). With «Quitar o añadir evaluaciones» (Remove or add assessments) they change route or pick one by one and press «Guardar cambios».'],
                ['Mi informe (My report)', 'The integrated report, which appears after the first assessment and updates with each one. It can be read and downloaded.'],
                ['Dónde estudiar (Where to study)', 'The degrees in their report and where to study them in their country: universities, how admission works and official links. They can switch country if they plan to study abroad.'],
                ['Mi cuenta (My account)', 'Their details and the permission to **share the report with their school**: without it, the school sees their progress but not the report.']], None),
            ('img', 'est-inicio.jpg', 'Student portal home.'),
            ('img', 'est-evaluaciones.jpg', 'Pending and completed assessments.'),
            ('img', 'est-informe.jpg', 'My report.'),
            ('img', 'est-donde.jpg', 'Where to study.'),
            ('h', 'Tips for students'),
            ('lista', ['They can pause an assessment and continue another day: answers are saved automatically.',
                       'When they tick an answer, if the «Siguiente» (Next) button isn’t visible, the page scrolls down to it by itself.',
                       'It’s best to read the report calmly and talk it over with family or the school counsellor.']),
        ]),
        ('Privacy and FAQ', None, [
            ('p', 'The school sees each student’s progress; the full report only if the student chooses to share it. Group data on interests carries no names.'),
            ('faq', [('How much does it cost?', 'For the launch, the whole process is free for schools and students.'),
                     ('What if a student signed up without the school link?', 'They just need to open the school link again while signed in: if they had no school yet, they’re linked without losing what they’ve done.'),
                     ('Can our counsellor sign the report?', 'Yes. If the school adds the signature in «Personaliza el membrete», its counsellor signs; otherwise, AURZANE’s clinical psychologist signs.'),
                     ('What if a student doesn’t belong to the school?', 'From «Tus estudiantes» (Your students), «Quitar del colegio» removes them from the dashboard; their report becomes the general AURZANE one.'),
                     ('How do we contact AURZANE?', 'From «Escríbenos» in the dashboard or at [hola@aurzane.com](mailto:hola@aurzane.com).')]),
        ]),
    ],
}
MESES_EN = 'January February March April May June July August September October November December'.split()


def tx(s, lang):
    """Texto seguro con **negrita**, [enlaces](url) y `código`; partición silábica solo en español."""
    s = str(s or '')
    enl = []
    def guarda(m):
        enl.append((m.group(1), m.group(2))); return f'{len(enl) - 1}'
    s = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', guarda, s)
    cod = []
    def guarda_c(m):
        cod.append(m.group(1)); return f'{len(cod) - 1}'
    s = re.sub(r'`([^`]+)`', guarda_c, s)
    s = G.t(s, partir=(lang == 'es'))
    s = re.sub('(\\d+)', lambda m: f'<a href="{html.escape(enl[int(m.group(1))][1])}">{html.escape(enl[int(m.group(1))][0])}</a>', s)
    return re.sub('(\\d+)', lambda m: f'<code>{html.escape(cod[int(m.group(1))])}</code>', s)


def img64(nombre):
    with open(os.path.join(AQUI, 'img', nombre), 'rb') as f:
        return 'data:image/jpeg;base64,' + base64.b64encode(f.read()).decode()


def bloque(b, lang):
    k = b[0]
    if k == 'p': return f'<p>{tx(b[1], lang)}</p>'
    if k == 'h': return f'<h3>{tx(b[1], lang)}</h3>'
    if k == 'lista': return '<ul class="lista">' + ''.join(f'<li>{tx(x, lang)}</li>' for x in b[1]) + '</ul>'
    if k == 'pasos': return '<ol class="pasos">' + ''.join(f'<li><strong>{tx(a, lang)}</strong>{tx(c, lang)}</li>' for a, c in b[1]) + '</ol>'
    if k == 'nota': return f'<div class="nota"><h4>{tx(b[1], lang)}</h4><p>{tx(b[2], lang)}</p></div>'
    if k == 'img': return f'<figure class="fig"><img src="{img64(b[1])}" alt="{html.escape(b[2])}"><figcaption>{tx(b[2], lang)}</figcaption></figure>'
    if k == 'tabla':
        cab, filas, rec = b[1], b[2], b[3]
        return ('<table class="t"><thead><tr>' + ''.join(f'<th>{tx(c, lang)}</th>' for c in cab) + '</tr></thead><tbody>'
                + ''.join(('<tr class="rec">' if i == rec else '<tr>') + ''.join(f'<td>{tx(c, lang)}</td>' for c in f) + '</tr>' for i, f in enumerate(filas))
                + '</tbody></table>')
    if k == 'faq': return ''.join(f'<div class="faq"><b>{tx(q, lang)}</b><p>{tx(r, lang)}</p></div>' for q, r in b[1])
    return ''


def foto(temas, semilla, usadas, paisaje=False):
    """Foto real del banco de NEXUS (campus, estudiantes, orientación...), sin retratos de cerca ni texto."""
    import hashlib
    banco = json.load(open(os.path.join(RAIZ, 'banco', 'banco.json'), encoding='utf-8')).get('nexus', {})
    veto = re.compile(r'(text|words?|quote|sign|poster|portrait|selfie|close-up|face|smil|laugh|posing|model|beer|wine|party|woman|women|girl|lady|\bman\b|\bmen\b|boy|person|people|student|child|kid|teen|sitting|standing|wearing|hair)', re.I)
    for tema in temas:
        lista = [x for x in banco.get(tema, []) if (x.get('r') or x.get('p')) and not veto.search(x.get('t', ''))]
        n = int(hashlib.md5((semilla + tema).encode()).hexdigest(), 16)
        for k in range(len(lista)):
            x = lista[(n + k) % len(lista)]
            if (x.get('r') or x.get('p')) in usadas: continue
            url, cred = ((x['r'] + '?w=1300&q=60&fit=crop&auto=format', 'Unsplash') if x.get('r') else
                         (f'https://images.pexels.com/photos/{x["p"]}/pexels-photo-{x["p"]}.jpeg?auto=compress&cs=tinysrgb&w=1300', 'Pexels'))
            if G._rosa(url): continue
            usadas.add(x.get('r') or x.get('p'))
            return url, cred
    return '', ''


def fecha(lang, d):
    return f'{d.day} de {G.MESES[d.month - 1]} de {d.year}' if lang == 'es' else f'{d.day} {MESES_EN[d.month - 1]} {d.year}'


def guia(g, fotos):
    lang = g['lang']; hoy = datetime.date.today()
    (pf, pc), (zf, zc) = fotos
    velo, luz, medio = G.colores_foto(pf)
    css = open(os.path.join(RAIZ, 'guias-autor', 'plantilla.css'), encoding='utf-8').read()
    css = css.replace('--tinta:#1F1B33', '--tinta:' + E['tinta']).replace('--violeta:#6A55C2', '--violeta:' + E['acento']) \
             .replace('--lavanda:#EEEAFB', '--lavanda:' + E['claro']).replace('--pizarra:#4A5878', '--pizarra:' + E['pizarra'])
    css = css.replace('--papel:#FFFFFF', f'--papel:#FFFFFF;--portada:{velo};--luz:{luz};--medio:{medio}')
    css = css.replace('var(--pie, "")', json.dumps(g['pie'], ensure_ascii=False))
    css = G.sin_color_mix(css + CSS_EXTRA)
    h = [f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><title>{html.escape(g["titulo"])}</title>',
         '<link href="https://fonts.googleapis.com/css2?family=Unbounded:wght@500;600;700&family=Newsreader:ital,opsz,wght@0,6..72,400..700;1,6..72,400..600&family=Manrope:wght@400;500;600;700;800&display=swap" rel="stylesheet">',
         f'<style>{css}</style></head><body>']
    # portada
    h.append('<section class="completa portada">' + G.portada_html(pf, velo)
             + f'<div class="arriba"><span class="marca">AURZANE</span><span class="coleccion">{html.escape(g["coleccion"])}</span></div>'
             f'<div class="bloque"><span class="tipo">{html.escape(g["tipo"])}</span><h1>{html.escape(g["titulo"])}</h1>'
             f'<p class="sub">{html.escape(g["subtitulo"])}</p>'
             f'<div class="autor"><div><strong>{html.escape(AUTOR)}</strong>{html.escape(g["rol"])}</div><div>{fecha(lang, hoy)}</div></div></div>'
             + (f'<div class="credito">Foto: {pc}</div>' if pc else '') + '</section>')
    # créditos
    h.append('<section class="hoja limpia"><div class="creditos">'
             f'<p class="der">© {hoy.year} AURZANE. {html.escape(g["der"])}</p><p>{html.escape(g["copiar"])}</p>'
             f'<h4>{html.escape(g["edicion"])}</h4><p>{fecha(lang, hoy)}. {html.escape(AUTOR)}, {html.escape(g["rol"].lower())}.</p>'
             f'<h4>{html.escape(g["fotos"])}</h4><p>{", ".join(sorted({x for x in (pc, zc) if x})) or "AURZANE"}. {html.escape(g["capturas"])}</p>'
             f'<p>{html.escape(g["contacto"])}</p></div></section>')
    # índice
    caps = g['caps']
    h.append(f'<section class="hoja limpia indice"><h2>{html.escape(g["contenido"])}</h2><ol><li class="extra"><span>·</span>{html.escape(g["intro_eti"])}</li>'
             + ''.join(f'<li><span>{i:02d}</span>{html.escape(c[0])}</li>' for i, c in enumerate(caps, 1)) + '</ol></section>')
    # introducción
    h.append(f'<section class="hoja intro"><div class="eti">{html.escape(g["intro_eti"])}</div><h2>{html.escape(g["intro_t"])}</h2>'
             + ''.join(f'<p>{tx(p, lang)}</p>' for p in g['intro']) + '</section>')
    # capítulos, con una pausa con foto antes de la parte del estudiante
    for i, (tit, entrada, bloques) in enumerate(caps, 1):
        if i == 5 and zf:
            p = g['pausa']
            h.append(f'<section class="completa pausa"><div class="foto" style="background-image:url(\'{html.escape(zf)}\')"></div>'
                     + (f'<div class="credito">Foto: {zc}</div>' if zc else '')
                     + f'<div class="texto"><p class="frase">{tx(p["frase"], "en")}</p><div class="dato"><div class="cifra">{p["cifra"]}</div><p>{tx(p["dato"], "en")}</p></div></div></section>')
        h.append(f'<section class="cap"><div class="num">{i:02d}</div><h2>{html.escape(tit)}</h2>'
                 + (f'<p class="entrada">{tx(entrada, lang)}</p>' if entrada else '') + ''.join(bloque(b, lang) for b in bloques) + '</section>')
    # contraportada
    h.append(f'<section class="completa contra"><div class="franja"></div><div class="dentro"><p class="resumen">{html.escape(g["contra"])}</p>'
             f'<div class="marca">AURZANE</div><div class="web">{html.escape(g["web"])}</div></div></section>')
    h.append('</body></html>')
    return '\n'.join(h)


def main(png=False):
    os.makedirs(SAL, exist_ok=True)
    usadas = set()
    fotos = (foto(['campus', 'edificio-historico', 'ciudad-universitaria'], 'ovp-portada', usadas, True),
             foto(['biblioteca', 'campus', 'edificio-historico'], 'ovp-pausa', usadas))
    print('Fotos:', fotos)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        nav = pw.chromium.launch(); pag = nav.new_page()
        for g in (ES, EN):
            f = os.path.join(SAL, g['archivo'] + '.html'); open(f, 'w', encoding='utf-8').write(guia(g, fotos))
            pag.goto('file://' + f, wait_until='networkidle'); pag.evaluate('document.fonts.ready')
            pdf = os.path.join(SAL, g['archivo'] + '.pdf')
            pag.pdf(path=pdf, format='A4', print_background=True, prefer_css_page_size=True)
            print('PDF:', pdf, os.path.getsize(pdf) // 1024, 'KB')
            if png: os.system(f'pdftoppm -r 40 -png "{pdf}" "{os.path.join(SAL, g["archivo"])}"')
        nav.close()


if __name__ == '__main__':
    main(png='--png' in sys.argv)
