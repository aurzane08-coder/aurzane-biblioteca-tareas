"""Mejoras de diseño y audio de AURZANE MIND (28/12/2026, Adrian: «plan para mejorar aún más MIND… y aplicar»).
Repetible (marcas data-az="mind-mejoras" y data-az="voz"). En mind.aurzane.com:
  1. Estilo común: color por bloque en los pasos de OVP y sus planes (portada), en los niveles de puntuación de los tests,
     en «Cómo se hace» de los ejercicios y en las preguntas frecuentes; banda con foto para «Comenzar gratis»;
     etiquetas sin mayúsculas sostenidas. Claro primero; el oscuro ([data-tema="oscuro"]) usa los tonos suaves.
  2. Tests y ejercicios: la guía larga del final queda plegada en «Leer la guía completa» (sigue en la página para Google),
     con su primer párrafo visible.
  3. Ejercicios: corrige la concordancia «deja la espalda relajados» y carga la voz grabada (ejercicios/audio/voz.js,
     de mind/audio/grabar.py) antes del guion; si el archivo no está, la página sigue con la voz del navegador.
Copia previa en mind.aurzane.com/eliminar/mind-mejoras-FECHA/. Uso: python3 - www < mind_mejoras.py"""
import os, re, sys, shutil, datetime, hashlib, glob, json
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www'))
WEB = os.path.join(base, 'mind.aurzane.com', 'public_html')
hoy = datetime.datetime.now().strftime('%Y%m%d-%H%M')
n = {'estilo': 0, 'guia': 0, 'voz': 0, 'erratas': 0, 'faq_unidas': 0}
FOTO_CTA = 'https://images.unsplash.com/photo-1434030216411-0b793f4b4173?auto=format&fit=crop&w=1600&q=70'  # Unseen Studio, Unsplash (persona escribiendo)

CSS = """<style data-az="mind-mejoras">
html.az-ds body .sh-eyebrow,html.az-ds body .eyebrow,html body .sh-eyebrow,html body .eyebrow{text-transform:none!important;letter-spacing:.01em!important;font-size:.88rem!important}
.proceso-steps>.proceso-step:nth-child(4n+1),.tarjetas>.tcard:nth-child(4n+1),.g-pasos>li:nth-child(4n+1),details.faq:nth-of-type(4n+1),.planes-grid>.plan-card:nth-child(3n+1){--c:#2457B0;--cs:#A9C6F5}
.proceso-steps>.proceso-step:nth-child(4n+2),.tarjetas>.tcard:nth-child(4n+2),.g-pasos>li:nth-child(4n+2),details.faq:nth-of-type(4n+2),.planes-grid>.plan-card:nth-child(3n+2){--c:#7A5B00;--cs:#F2D06B}
.proceso-steps>.proceso-step:nth-child(4n+3),.tarjetas>.tcard:nth-child(4n+3),.g-pasos>li:nth-child(4n+3),details.faq:nth-of-type(4n+3),.planes-grid>.plan-card:nth-child(3n+3){--c:#A84B0C;--cs:#F5A05A}
.proceso-steps>.proceso-step:nth-child(4n+4),.tarjetas>.tcard:nth-child(4n+4),.g-pasos>li:nth-child(4n+4),details.faq:nth-of-type(4n+4){--c:#6A41C4;--cs:#C9B2F7}
.proceso-step,.plan-card,.tarjetas>.tcard{background:color-mix(in srgb,var(--cs) 15%,var(--surface))!important;border:1px solid color-mix(in srgb,var(--cs) 55%,transparent)!important;border-top:5px solid var(--c)!important}
.proceso-step .num,.tarjetas>.tcard .big,.plan-card h3{color:var(--c)}
.plan-card.destacado{background:color-mix(in srgb,var(--cs) 30%,var(--surface))!important;box-shadow:0 14px 34px -18px color-mix(in srgb,var(--c) 70%,transparent)}
@media(min-width:900px){.plan-card.destacado{transform:scale(1.04)}.tarjetas{grid-template-columns:repeat(auto-fit,minmax(190px,1fr))!important}}
.g-pasos{list-style:none;padding-left:0!important;counter-reset:azp;display:grid;gap:10px;max-width:none!important;grid-template-columns:repeat(auto-fit,minmax(220px,1fr))}
.g-pasos>li{counter-increment:azp;position:relative;margin:0!important;padding:14px 16px 14px 56px;border-radius:14px;background:color-mix(in srgb,var(--cs) 16%,var(--surface));border-left:5px solid var(--c)}
.g-pasos>li::before{content:counter(azp);position:absolute;left:14px;top:12px;width:30px;height:30px;border-radius:50%;display:grid;place-items:center;font-family:'Bodoni Moda',serif;font-size:1.05rem;color:#fff;background:var(--c)}
details.faq{background:color-mix(in srgb,var(--cs) 11%,var(--surface));border:1px solid color-mix(in srgb,var(--cs) 45%,transparent)!important;border-left:5px solid var(--c)!important;border-radius:12px;padding:12px 16px!important;margin:10px 0}
details.faq[open]{background:color-mix(in srgb,var(--cs) 18%,var(--surface))}
.az-cta-foto{margin-top:26px!important;padding:40px 22px;border-radius:18px;background:linear-gradient(90deg,rgba(15,36,29,.95),rgba(15,36,29,.5)),url(""" + FOTO_CTA + """) center/cover;color:#F7F4EC}
.az-cta-foto b{display:block;font-family:'Bodoni Moda',serif;font-weight:400;font-size:1.5rem;margin-bottom:12px}
.az-cta-foto small{display:block;margin-top:10px;font-size:.75rem;opacity:.8}
.az-cta-foto small a{color:inherit}
details.az-guia-leer{margin-top:10px}
details.az-guia-leer>summary{cursor:pointer;display:inline-flex;align-items:center;gap:8px;min-height:40px;padding:8px 18px;border-radius:999px;font-weight:600;background:color-mix(in srgb,#A9C6F5 22%,var(--surface));border:1px solid color-mix(in srgb,#A9C6F5 60%,transparent);list-style:none}
details.az-guia-leer>summary::-webkit-details-marker{display:none}
details.az-guia-leer>summary::after{content:'\\25BE'}
details.az-guia-leer[open]>summary::after{content:'\\25B4'}
div#guia.guia.panel{background:radial-gradient(120% 90% at 50% 0%,#DCEBE4 0%,#E4ECF6 45%,#FBF8F2 100%)!important;border:1px solid color-mix(in srgb,#A9C6F5 55%,transparent)!important}
[data-tema="oscuro"] div#guia.guia.panel{background:radial-gradient(120% 90% at 50% 0%,#1D3A31 0%,#17263A 50%,#121A1F 100%)!important;border-color:rgba(169,198,245,.18)!important}
.bloque .angosto{max-width:1040px!important}
.angosto>details{background:color-mix(in srgb,#A9C6F5 11%,var(--surface,#fff));border:1px solid color-mix(in srgb,#A9C6F5 45%,transparent)!important;border-left:5px solid #2457B0!important;border-radius:12px;padding:12px 16px!important;margin:10px 0}
.angosto>details:nth-of-type(4n+2){border-left-color:#7A5B00!important;background:color-mix(in srgb,#F2D06B 12%,var(--surface,#fff))}
.angosto>details:nth-of-type(4n+3){border-left-color:#A84B0C!important;background:color-mix(in srgb,#F5A05A 11%,var(--surface,#fff))}
.angosto>details:nth-of-type(4n+4){border-left-color:#6A41C4!important;background:color-mix(in srgb,#C9B2F7 12%,var(--surface,#fff))}
.az-guia>p,.az-guia details.az-guia-leer>p,.az-guia details.az-guia-leer>h3,.az-guia details.az-guia-leer>ul{margin-left:auto!important;margin-right:auto!important}
.az-mi .section-head{display:flex;justify-content:space-between;align-items:flex-end;gap:12px;flex-wrap:wrap}
.az-mi-mas{display:inline-flex;align-items:center;min-height:40px;padding:8px 18px;border-radius:999px;font-weight:600;font-size:.88rem;text-decoration:none;color:var(--text,inherit);border:1px solid var(--border)}
.az-mi-mas:hover{border-color:currentColor}
.az-mi-guias{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:16px}
.az-mi-guias a{position:relative;display:flex;flex-direction:column;justify-content:flex-end;min-height:280px;padding:18px;border-radius:16px;overflow:hidden;text-decoration:none;color:#fff;background:#1b2a26 center/cover}
.az-mi-guias a::before{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(15,36,29,0) 30%,rgba(15,36,29,.92))}
.az-mi-guias a>*{position:relative}
.az-mi-guias span{font-size:.72rem;font-weight:700;opacity:.9;margin-bottom:4px}
.az-mi-guias b{font-family:'Bodoni Moda',serif;font-weight:400;font-size:1.35rem;line-height:1.2}
.az-mi-guias a:hover,.az-mi-ejs a:hover{transform:translateY(-3px)}
.az-mi-guias a,.az-mi-ejs a{transition:transform .2s ease}
.az-mi-ejs{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px}
.az-mi-ejs a{display:flex;flex-direction:column;gap:6px;min-height:150px;padding:18px;border-radius:16px;text-decoration:none;color:#fff}
.az-mi-ejs i{font-style:normal;font-size:1.6rem}
.az-mi-ejs b{font-family:'Bodoni Moda',serif;font-weight:400;font-size:1.25rem}
.az-mi-ejs span{font-size:.86rem;line-height:1.45;opacity:.9}
.az-guia[data-az="guia-v2"]>h2{font-size:clamp(1.6rem,3vw,2.2rem)!important;margin-bottom:.6em}
.az-iintro{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:28px;align-items:center;margin:0 0 26px}
.az-iintro figure{margin:0!important}.az-iintro figure img{border-radius:16px}
.az-iintro-t p{font-size:1.02rem;line-height:1.7}
.az-ig{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:16px;margin:8px 0 26px}
.az-ic{position:relative;padding:22px 22px 18px;border-radius:16px;background:color-mix(in srgb,var(--cs) 13%,var(--surface,#fff));border:1px solid color-mix(in srgb,var(--cs) 50%,transparent);border-top:5px solid var(--c)}
.az-ic:nth-child(5n+1){--c:#2457B0;--cs:#A9C6F5}.az-ic:nth-child(5n+2){--c:#7A5B00;--cs:#F2D06B}.az-ic:nth-child(5n+3){--c:#6A41C4;--cs:#C9B2F7}.az-ic:nth-child(5n+4){--c:#A84B0C;--cs:#F5A05A}.az-ic:nth-child(5n+5){--c:#6B5E40;--cs:#E8DFC9}
.az-ic .n{display:inline-grid;place-items:center;width:34px;height:34px;border-radius:50%;background:var(--c);color:#fff;font:600 .9rem 'Bodoni Moda',serif;margin-bottom:8px}
.az-ic h3{margin:0 0 8px!important;font-size:1.15rem!important;line-height:1.3;color:var(--c)}
.az-ic p,.az-ic li{font-size:.93rem!important;line-height:1.6!important}
.az-ic ul{padding-left:1.1em!important}.az-ic li::marker{color:var(--c)}
.az-ifaq{margin:10px 0 18px}.az-ifaq details{background:color-mix(in srgb,#A9C6F5 10%,var(--surface,#fff));border:1px solid color-mix(in srgb,#A9C6F5 40%,transparent)!important;border-left:5px solid #2457B0!important;border-radius:12px;padding:12px 16px!important;margin:8px 0}
.az-ifuentes{font-size:.86rem;opacity:.85}.az-ifuentes h3{font-size:1rem!important}
@media(max-width:760px){.az-iintro{grid-template-columns:1fr}.az-ig{grid-template-columns:1fr}}
[data-tema="oscuro"] .az-ic h3{color:var(--cs)}[data-tema="oscuro"] .az-ic{background:color-mix(in srgb,var(--cs) 8%,var(--surface,#151a18))}
body:has(section[data-az="mind-tests"]) a.pz-promo{display:none!important}
.az-tt{max-width:1200px;margin:0 auto 5vh;padding:0 16px}
.az-tt-cab{display:flex;justify-content:space-between;align-items:flex-end;gap:12px;flex-wrap:wrap;margin-bottom:6px}
.az-tt-cab h2{font-family:'Bodoni Moda',Georgia,serif;font-size:clamp(1.7rem,3.2vw,2.3rem);margin:0 0 6px}
.az-tt-cab p{color:var(--text-dim);margin:0 0 18px;max-width:70ch}
.az-tt-dest{position:relative;display:block;padding:30px 30px 26px;border-radius:18px;color:#F7F4EC!important;text-decoration:none;background:#183D32 center/cover;margin-bottom:26px;min-height:190px}
.az-tt-dest span{display:inline-block;font-size:.75rem;font-weight:700;padding:4px 10px;border-radius:999px;background:rgba(247,244,236,.16);border:1px solid rgba(247,244,236,.3)}
.az-tt-dest b{display:block;font-family:'Bodoni Moda',serif;font-weight:400;font-size:clamp(1.6rem,3vw,2.2rem);margin:10px 0 6px}
.az-tt-dest p{max-width:52ch;margin:0 0 16px;font-size:.95rem;opacity:.92}
.az-tt-dest em{font-style:normal;display:inline-flex;align-items:center;min-height:40px;padding:8px 20px;border-radius:999px;background:#F7F4EC;color:#0E1513;font-weight:700;font-size:.9rem}
.az-tt-dest small{position:absolute;right:14px;bottom:10px;font-size:.68rem;opacity:.7}
.az-tt-g{display:grid;grid-template-columns:230px 1fr;gap:20px;padding:22px 0;border-top:1px solid var(--border)}
.az-tt-gc h3{margin:0 0 6px;font-family:'Bodoni Moda',serif;font-weight:400;font-size:1.35rem;color:var(--c)}
.az-tt-gc h3::before{content:"";display:block;width:34px;height:4px;border-radius:2px;background:var(--c);margin-bottom:10px}
.az-tt-gc p{margin:0;font-size:.9rem;color:var(--text-dim);line-height:1.5}
.az-tt-l{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:14px}
.az-tt-l a{display:flex;flex-direction:column;border-radius:14px;overflow:hidden;text-decoration:none;color:inherit;background:color-mix(in srgb,var(--cs) 12%,var(--surface,#fff));border:1px solid color-mix(in srgb,var(--cs) 50%,transparent);transition:transform .2s ease,box-shadow .2s ease}
.az-tt-l a:hover{transform:translateY(-3px);box-shadow:0 14px 28px -18px rgba(0,0,0,.45)}
.az-tt-f{display:block;aspect-ratio:16/8;background:#cfd8d3 center/cover}
.az-tt-t{display:block;padding:14px 16px 16px}
.az-tt-t small{display:block;font-size:.74rem;font-weight:700;color:var(--c);margin-bottom:4px}
.az-tt-t b{display:block;font-family:'Bodoni Moda',serif;font-weight:400;font-size:1.2rem;margin-bottom:4px;color:var(--text)}
.az-tt-t span{display:block;font-size:.88rem;line-height:1.45;color:var(--text-dim)}
@media(max-width:760px){.az-tt-g{grid-template-columns:1fr;gap:12px}}
[data-tema="oscuro"] .az-tt-gc h3,[data-tema="oscuro"] .az-tt-t small{color:var(--cs)}
[data-tema="oscuro"] .az-tt-l a{background:color-mix(in srgb,var(--cs) 8%,var(--surface,#151a18))}
.az-rf-l{display:grid;gap:12px}
.az-rf{border-radius:16px;background:color-mix(in srgb,var(--cs) 16%,var(--surface,#fff));border:1px solid color-mix(in srgb,var(--cs) 55%,transparent);border-left:6px solid var(--c)!important;overflow:hidden}
.az-rf>summary{list-style:none;cursor:pointer;display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 14px;padding:16px 20px;min-height:40px}
.az-rf>summary::-webkit-details-marker{display:none}
.az-rf>summary b{font-family:'Bodoni Moda',serif;font-weight:400;font-size:1.3rem;color:var(--c)}
.az-rf>summary span{font-size:.92rem;color:var(--text-dim)}
.az-rf>summary::after{content:"Ver más";margin-left:auto;font-size:.82rem;font-weight:700;color:var(--c)}
.az-rf[open]>summary::after{content:"Cerrar"}
.az-rf-d{display:grid;grid-template-columns:1fr 1fr;gap:12px;padding:0 20px 18px}
.az-rf-d>div{background:var(--surface,#fff);border-radius:12px;padding:14px 16px}
.az-rf-d h4{margin:0 0 6px;font-size:.86rem;color:var(--c)}
.az-rf-d p{margin:0;font-size:.92rem;line-height:1.55}
@media(max-width:700px){.az-rf-d{grid-template-columns:1fr}}
[data-tema="oscuro"] .az-rf>summary b,[data-tema="oscuro"] .az-rf-d h4,[data-tema="oscuro"] .az-rf>summary::after{color:var(--cs)}
.az-evo{position:relative;overflow:hidden;margin:18px 22px 22px;padding:20px 20px 18px;border-radius:22px;background:linear-gradient(160deg,rgba(255,255,255,.95),rgba(169,198,245,.22));border:1px solid rgba(36,87,176,.16);box-shadow:0 24px 50px -34px rgba(20,50,110,.7);color:#2457B0}
.az-evo::before{content:"";position:absolute;top:-70px;right:-70px;width:200px;height:200px;border-radius:50%;background:radial-gradient(circle,rgba(201,178,247,.45),transparent 70%);pointer-events:none}
.az-evo>*{position:relative}
.az-evo h3{margin:0 0 4px;font-family:'Bodoni Moda',serif;font-weight:400;font-size:1.25rem;color:var(--text)}
.az-evo p{margin:0;font-size:.9rem;color:var(--text-dim)}.az-evo p b{color:#2457B0}
.az-evo-g{width:100%;height:auto;display:block;margin:10px 0 8px}
.az-evo-btn{display:inline-flex;align-items:center;gap:8px;min-height:42px;padding:9px 20px;border-radius:999px;background:linear-gradient(120deg,#2457B0,#5a4ac2);color:#fff!important;font-weight:700;font-size:.88rem;text-decoration:none;box-shadow:0 12px 24px -14px #2457B0}
.az-evo-btn::after{content:"";width:7px;height:7px;border-top:2px solid #fff;border-right:2px solid #fff;transform:rotate(45deg)}
[data-tema="oscuro"] .az-evo{background:linear-gradient(160deg,rgba(28,40,37,.95),rgba(36,87,176,.14));color:#A9C6F5}
details.az-desp{max-width:1200px;margin:0 auto 26px;border-radius:22px;background:linear-gradient(150deg,rgba(255,255,255,.92),rgba(169,198,245,.16));border:1px solid rgba(36,87,176,.14);box-shadow:0 24px 50px -38px rgba(20,50,110,.7);overflow:hidden}
details.az-desp>summary{list-style:none;cursor:pointer;display:flex;align-items:center;justify-content:space-between;gap:16px;min-height:64px;padding:18px 26px;position:relative}
details.az-desp>summary::-webkit-details-marker{display:none}
details.az-desp>summary::before{content:"";position:absolute;left:0;top:18px;bottom:18px;width:4px;border-radius:0 4px 4px 0;background:linear-gradient(180deg,#2457B0,#6A41C4)}
.az-desp-t b{display:block;font-family:'Bodoni Moda',serif;font-weight:400;font-size:1.45rem;color:var(--text)}
.az-desp-t small{display:block;margin-top:2px;font-size:.88rem;color:var(--text-dim)}
.az-desp-i{flex:none;width:42px;height:42px;border-radius:50%;display:grid;place-items:center;background:linear-gradient(130deg,#2457B0,#6A41C4);box-shadow:0 10px 20px -12px #2457B0;transition:transform .25s ease}
.az-desp-i::after{content:"";width:9px;height:9px;border-right:2.5px solid #fff;border-bottom:2.5px solid #fff;transform:translateY(-2px) rotate(45deg)}
details.az-desp[open]>summary .az-desp-i{transform:rotate(180deg)}
details.az-desp[open]>summary{border-bottom:1px solid rgba(36,87,176,.1)}
details.az-desp>section,details.az-desp>.filter-bar{margin-left:22px!important;margin-right:22px!important}
details.az-desp>section:first-of-type{margin-top:22px!important}
details.az-desp>summary:focus-visible{outline:3px solid #A9C6F5;outline-offset:-3px}
[data-tema="oscuro"] details.az-desp{background:linear-gradient(150deg,rgba(28,40,37,.95),rgba(36,87,176,.12));border-color:rgba(255,255,255,.08)}
@media(prefers-reduced-motion:reduce){.az-desp-i{transition:none}}
.az-mp3-c{position:relative;overflow:hidden;display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,1fr) auto;gap:18px;align-items:center;padding:22px 24px;border-radius:22px;color:#F2F5F3;background:radial-gradient(70% 120% at 100% 0%,rgba(169,198,245,.28),transparent 60%),radial-gradient(60% 120% at 0% 100%,rgba(201,178,247,.22),transparent 60%),linear-gradient(135deg,#12251F,#1b2f4a);box-shadow:0 26px 50px -34px rgba(10,20,40,.9)}
.az-mp3-t{display:flex;gap:14px;align-items:center}
.az-mp3-t h2{margin:0 0 4px!important;font-family:'Bodoni Moda',serif;font-weight:400;font-size:1.4rem!important;color:#F7F4EC!important}
.az-mp3-t p{margin:0;font-size:.9rem;opacity:.85}
.az-mp3-ico{flex:none;width:48px;height:48px;border-radius:50%;background:linear-gradient(130deg,#A9C6F5,#C9B2F7);box-shadow:0 0 0 6px rgba(169,198,245,.15),0 10px 24px -10px #A9C6F5;position:relative}
.az-mp3-ico::after{content:"";position:absolute;left:19px;top:15px;border-left:14px solid #12251F;border-top:9px solid transparent;border-bottom:9px solid transparent}
.az-mp3-c audio{width:100%;min-width:0;height:42px;border-radius:999px}
.az-mp3-b{display:inline-flex;align-items:center;min-height:42px;padding:9px 18px;border-radius:999px;border:1px solid rgba(247,244,236,.4);color:#F7F4EC!important;font-weight:700;font-size:.86rem;text-decoration:none;white-space:nowrap}
.az-mp3-b:hover{background:rgba(247,244,236,.1)}
@media(max-width:860px){.az-mp3-c{grid-template-columns:1fr}}
.az-cr-cab p{margin:-4px 0 14px;color:var(--text-dim);font-size:.93rem}
.az-cr-l{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:14px}
.az-cr-l a{position:relative;display:flex;flex-direction:column;justify-content:flex-end;gap:4px;min-height:190px;padding:18px;border-radius:20px;text-decoration:none;color:#F7F4EC!important;overflow:hidden;box-shadow:0 20px 40px -30px rgba(10,20,40,.9);transition:transform .25s ease}
.az-cr-l a:hover{transform:translateY(-3px)}
.az-cr-g{background:#183D32 center/cover}
.az-cr-t{background:radial-gradient(80% 100% at 100% 0%,rgba(169,198,245,.35),transparent 60%),linear-gradient(135deg,#12251F,#1b2f4a)}
.az-cr-l small{font-size:.72rem;font-weight:700;opacity:.85}
.az-cr-l b{font-family:'Bodoni Moda',serif;font-weight:400;font-size:1.25rem;line-height:1.25}
.az-cr-l span{font-size:.86rem;opacity:.85;line-height:1.4}
#lista>a.scard:first-child{display:flex!important;flex-direction:column}
#lista>a.scard:first-child .v4-foto{flex:1 1 auto;height:auto!important;min-height:280px;object-fit:cover}
[data-tema="oscuro"] .proceso-step .num,[data-tema="oscuro"] .tarjetas>.tcard .big,[data-tema="oscuro"] .plan-card h3{color:var(--cs)}
[data-tema="oscuro"] .proceso-step,[data-tema="oscuro"] .plan-card,[data-tema="oscuro"] .tarjetas>.tcard,[data-tema="oscuro"] .g-pasos>li,[data-tema="oscuro"] details.faq{background:color-mix(in srgb,var(--cs) 10%,var(--surface))!important}
[data-tema="oscuro"] .g-pasos>li::before{background:var(--cs);color:#0E1513}
</style>"""

RELAJ = {'la': 'relajada', 'las': 'relajadas', 'el': 'relajado', 'los': 'relajados'}


def concord(m):
    art = m.group(1); return f'deja {art} {m.group(2)} {RELAJ[art]}'


def unir_faq(s):
    """Google da error si una página tiene dos FAQPage: se unen sus preguntas en la primera y se quita la segunda."""
    bloques = list(re.finditer(r'<script type="application/ld\+json">(.*?)</script>\n?', s, re.S))
    faqs = []
    for m in bloques:
        try: d = json.loads(m.group(1))
        except Exception: continue
        nodos = d.get('@graph', [d]) if isinstance(d, dict) else []
        for nd in nodos:
            if isinstance(nd, dict) and nd.get('@type') == 'FAQPage': faqs.append((m, d, nd))
    if len(faqs) < 2: return s
    m0, d0, f0 = faqs[0]
    vistos = {q.get('name') for q in f0.get('mainEntity', [])}
    quitar = []
    for m, d, nd in faqs[1:]:
        for q in nd.get('mainEntity', []):
            if q.get('name') not in vistos: f0.setdefault('mainEntity', []).append(q); vistos.add(q.get('name'))
        if d is nd or d.get('@graph') == [nd]: quitar.append(m)
        else: d['@graph'].remove(nd)   # (no ocurre hoy) FAQPage dentro de otro grafo
    for m in sorted(quitar, key=lambda x: -x.start()): s = s[:m.start()] + s[m.end():]
    nuevo = '<script type="application/ld+json">' + json.dumps(d0, ensure_ascii=False) + '</script>\n'
    s = s.replace(m0.group(0), nuevo, 1)
    n['faq_unidas'] += 1
    return s


TIPO_ES = "const TIPO_ES={Research:'Investigación',Analysis:'Análisis',Guide:'Guía',AURZANE:'AURZANE'};"


def inicio_extra(s):
    """Portada: tipos de artículo en español, categorías sin «(1)» y dos secciones nuevas (guías completas y ejercicios guiados)."""
    if 'const TIPO_ES=' not in s and 'const TIPO_OVERRIDE' in s:
        s = s.replace('const TIPO_OVERRIDE', TIPO_ES + '\nconst TIPO_OVERRIDE', 1)
    s = s.replace('">${tipoArticulo(main)}</span>', '">${TIPO_ES[tipoArticulo(main)]||tipoArticulo(main)}</span>')
    s = s.replace('">${tipoArticulo(a)}</span>', '">${TIPO_ES[tipoArticulo(a)]||tipoArticulo(a)}</span>')
    s = s.replace(' (${presentes[key]})</span>', '${presentes[key]>2?\' (\'+presentes[key]+\')\':\'\'}</span>')
    # los artículos no son las guías del psicólogo: se llaman artículos para no confundir
    s = s.replace('recentTitle">Guías recientes</h2>', 'recentTitle">Artículos recientes</h2>').replace("? 'Tus guías guardadas' : 'Guías recientes'", "? 'Tus artículos guardados' : 'Artículos recientes'")
    s = re.sub(r'\n?<section data-az="mind-inicio".*?</section>\n {0,6}', '', s, flags=re.S)
    usadas = set(re.findall(r'photo-[\w-]+', s))
    gi = os.path.join(WEB, 'guias', 'index.html'); ei = os.path.join(WEB, 'ejercicios', 'index.html')
    guias, ejs = [], []
    if os.path.exists(gi):
        t = open(gi, encoding='utf-8').read()
        m = re.search(r'<section class="gw-destacadas">(.*?)</section>', t, re.S)
        for a in re.findall(r'<a class="gw-tarjeta" href="([^"]+)" style="background-image:url\(\'([^\']+)\'\)"><div><small>[^<]*</small><b>([^<]+)</b>', m.group(1) if m else ''):
            pid = re.search(r'photo-[\w-]+', a[1])
            if pid and pid.group(0) in usadas: continue
            guias.append(a)
            if pid: usadas.add(pid.group(0))
            if len(guias) == 4: break
    if os.path.exists(ei):
        t = open(ei, encoding='utf-8').read()
        todos = re.findall(r'<a class="scard" style="background:(linear-gradient\([^"]+\))" href="([^"]+)"[^>]*><span class="e">([^<]*)</span><b>([^<]+)</b><span>([^<]+)</span></a>', t)
        ELEGIDOS = ['respiracion-4-7-8', 'relajacion-muscular-progresiva', 'escaneo-corporal', 'tecnica-5-4-3-2-1', 'lugar-seguro']
        PAL = ['linear-gradient(150deg,#2457B0,#142e5e)', 'linear-gradient(150deg,#8a6a08,#3f3000)', 'linear-gradient(150deg,#6A41C4,#2f1a63)',
               'linear-gradient(150deg,#A84B0C,#4f2205)', 'linear-gradient(150deg,#2f6b5a,#12302a)']
        por = {x[1].strip('/').split('/')[-1]: x for x in todos}
        ejs = [(PAL[k],) + por[sl][1:] for k, sl in enumerate([x for x in ELEGIDOS if x in por])]
    if not guias and not ejs: return s
    h = '<section data-az="mind-inicio" class="az-mi" style="margin-bottom:60px;">'
    if guias:
        h += ('<div class="section-head"><div><span class="sh-eyebrow">Guías del psicólogo</span><h2>Guías completas para ponerte en marcha</h2></div>'
              '<a class="az-mi-mas" href="/guias/">Ver las 90+ guías</a></div><div class="az-mi-guias">'
              + ''.join(f'<a href="{h_}" style="background-image:url(\'{f}\')"><span>Programa guiado</span><b>{tt}</b></a>' for h_, f, tt in guias) + '</div>')
    if ejs:
        h += ('<div class="section-head" style="margin-top:40px"><div><span class="sh-eyebrow">Con voz y temporizador</span><h2>Ejercicios guiados de 2 a 10 minutos</h2></div>'
              '<a class="az-mi-mas" href="/ejercicios/">Ver los 13 ejercicios</a></div><div class="az-mi-ejs">'
              + ''.join(f'<a href="{hr}" style="background:{g}"><i>{em}</i><b>{tt}</b><span>{d}</span></a>' for g, hr, em, tt, d in ejs) + '</div>')
    h += '</section>\n'
    mt = re.search(r'<section[^>]*data-az="mind-tests"[^>]*>.*?</section>', s, re.S)
    if mt: return s[:mt.end()] + '\n' + h.replace('style="margin-bottom:60px;"', 'style="max-width:1200px;margin:0 auto 60px;padding:0 16px"', 1) + s[mt.end():]
    return s.replace('<section id="featuredSection"', h + '      <section id="featuredSection"', 1)


def estructurar_guia(s):
    m = re.search(r'<section class="bloque az-guia"[^>]*>.*?</section>', s, re.S)
    if not m or 'data-az="guia-v2"' in m.group(0): return s
    sec = m.group(0)
    sec = re.sub(r'<details class="az-guia-leer"><summary>[^<]*</summary>', '', sec).replace('</details></section>', '</section>') if 'az-guia-leer' in sec else sec
    ini = re.match(r'(<section[^>]*>)((?:<style>.*?</style>)?)(<h2>.*?</h2>)(.*)(</section>)$', sec, re.S)
    if not ini: return s
    abre, estilo, h2, cuerpo, cierra = ini.groups()
    scripts = ''.join(re.findall(r'<script[^>]*>.*?</script>', cuerpo, re.S))
    cuerpo = re.sub(r'<script[^>]*>.*?</script>', '', cuerpo, flags=re.S)
    trozos = re.split(r'(?=<h3>)', cuerpo)
    pre, caps = trozos[0], trozos[1:]
    fig = re.search(r'<figure>.*?</figure>', pre, re.S)
    txt = re.sub(r'<figure>.*?</figure>', '', pre, flags=re.S)
    intro = (f'<div class="az-iintro"><div class="az-iintro-t">{txt}</div>' + (fig.group(0) if fig else '') + '</div>') if fig else txt
    tarjetas, resto = [], []
    for k, c in enumerate(caps):
        t = re.sub(r'<[^>]+>', '', re.match(r'<h3>(.*?)</h3>', c, re.S).group(1)).strip().lower()
        if t.startswith('preguntas frecuentes'): resto.append(f'<div class="az-ifaq">{c}</div>')
        elif t.startswith('para saber m'): resto.append(f'<div class="az-ifuentes">{c}</div>')
        else: tarjetas.append(c)
    grid = '<div class="az-ig">' + ''.join(f'<article class="az-ic"><span class="n">{i:02d}</span>{c}</article>' for i, c in enumerate(tarjetas, 1)) + '</div>' if tarjetas else ''
    nuevo = abre.replace('<section ', '<section data-az="guia-v2" ', 1) + estilo + h2 + intro + grid + ''.join(resto) + scripts + cierra
    return s[:m.start()] + nuevo + s[m.end():]


FOTOS_TESTS = {"ansiedad": [["photo-1557316655-8715fdecd2d1", "Neil Thomas"], ["photo-1533757879476-8f4a3cb1ae4b", "Emma Harper"], ["photo-1501597301489-8b75b675ba0a", "Emily Campbell"]], "depresion": [["photo-1503803548695-c2a7b4a5b875", "Sebastien Gabriel"], ["photo-1470252649378-9c29740c9fa8", "Dawid Zawiła"], ["photo-1500534623283-312aade485b7", "Ivana Cajina"]], "estres": [["photo-1522075782449-e45a34f1ddfb", "Sage Friedman"], ["YEc7WB6ASDydBTw6GDlF_antalya-beach-lulu.jpg", "Dingzeyu Li"], ["photo-1602192509154-0b900ee1f851", "Benjamin Child"]], "autoestima": [["photo-1581404717261-d2a6e9aa3b8a", "Adam Winger"], ["photo-1481931436684-61af4d3388c4", "Brooke Lark"], ["photo-1495490140452-5a226aef25d4", "Clarke Sanders"]], "autocompasion": [["photo-1721456795124-fd5b56ba682e", "Katelyn G"], ["photo-1646085556110-9ff68242bf34", "Roberto Pochetti"], ["photo-1615206295961-fd698fdd377a", "Natsumi"]], "autoeficacia": [["photo-1689014029824-3603ee80aa41", "Artem Shuba"], ["photo-1693423362454-7db6c8e07a5c", "Lucas Chizzali"], ["photo-1782216750867-7d1872af4a97", "Ashes Sitoula"]], "resiliencia": [["photo-1710831629055-a21e7ed5e122", "Zoshua Colah"], ["photo-1775806844656-e51c20664adf", "Marija Zaric"], ["photo-1710831629003-ec49c1fbeda6", "Zoshua Colah"]], "satisfaccion": [["photo-1484766280341-87861644c80d", "JOHN TOWNER"], ["photo-1492176273113-2d51f47b23b0", "Marc-Olivier Jodoin"], ["photo-1474524955719-b9f87c50ce47", "frank mckenna"]], "burnout": [["photo-1602829249794-819fbfcb3ac4", "Pascal Debrunner"], ["photo-1724019576112-08e9e0024a64", "Dylan Crawford"], ["photo-1534258690312-27d7966899e1", "Colter Olmstead"]], "soledad": [["photo-1530047139082-5435ca3c4614", "Omar Lopez"], ["photo-1539635278303-d4002c07eae3", "Felix Rostig"], ["photo-1511988617509-a57c8a288659", "Helena Lopes"]], "tdah": [["photo-1695795910772-6336b0beba36", "Sumit Bisht"], ["photo-1600618528240-fb9fc964b853", "Jared Rice"], ["photo-1577344718665-3e7c0c1ecf6b", "Max"]], "personalidad": [["photo-1724225619025-e140fb866dc5", "Aditya Sethia"], ["photo-1500534623283-312aade485b7", "Ivana Cajina"]]}
GRUPOS_TESTS = [["Ánimo y ansiedad", "Cómo estás estas semanas: nervios, ánimo y tensión.", "#2457B0", "#A9C6F5", [["test-de-ansiedad", "Test de ansiedad", "GAD-7", 7, 2, "Si tus nervios están en un nivel esperable o conviene atenderlos.", "ansiedad"], ["test-de-depresion", "Test de depresión", "PHQ-9", 9, 2, "Cómo está tu ánimo en las dos últimas semanas.", "depresion"], ["test-de-estres", "Test de estrés", "DASS-21", 7, 2, "Cuánta tensión acumulas y cómo te afecta en el día a día.", "estres"]]], ["Autoestima y bienestar", "Cómo te ves y cómo valoras tu vida.", "#7A5B00", "#F2D06B", [["test-de-autoestima", "Test de autoestima", "Rosenberg", 10, 3, "La escala de autoestima más usada del mundo.", "autoestima"], ["test-de-autocompasion", "Test de autocompasión", "Kristin Neff", 12, 3, "Cómo te tratas cuando las cosas van mal.", "autocompasion"], ["test-de-satisfaccion-con-la-vida", "Test de satisfacción con la vida", "SWLS, Diener", 5, 1, "Cuánto se parece tu vida a la que querrías.", "satisfaccion"]]], ["Fortalezas", "Lo que te ayuda a levantarte y a conseguir lo que te propones.", "#6A41C4", "#C9B2F7", [["test-de-resiliencia", "Test de resiliencia", "Brief Resilience Scale", 6, 2, "Cuánto te cuesta recuperarte después de un golpe.", "resiliencia"], ["test-de-autoeficacia", "Test de autoeficacia", "Schwarzer", 10, 3, "Cuánto confías en tu capacidad para resolver problemas.", "autoeficacia"]]], ["Trabajo, relaciones y atención", "El desgaste, la compañía y la concentración.", "#A84B0C", "#F5A05A", [["test-de-burnout", "Test de burnout", "Copenhagen (CBI)", 7, 2, "Si el trabajo te está quemando y en qué grado.", "burnout"], ["test-de-soledad", "Test de soledad", "Escala breve", 3, 1, "Cuánta soledad sientes, en solo tres preguntas.", "soledad"], ["test-de-tdah", "Test de TDAH en adultos", "ASRS v1.1 de la OMS", 6, 2, "Seis preguntas de cribado de la Organización Mundial de la Salud.", "tdah"]]]]


def tests_inicio(s):
    """Portada: la sección de tests, agrupada por tema, con foto distinta en cada tarjeta y el test de personalidad destacado."""
    m = re.search(r'<section[^>]*data-az="mind-tests"[^>]*>.*?</section>', s, re.S) or re.search(r'<section class="az-herr"[^>]*aria-labelledby="azHerrT"[^>]*>.*?</section>', s, re.S)
    if not m: return s
    usadas = set(re.findall(r'photo-[\w-]+', s[:m.start()] + s[m.end():]))
    def foto(clave):
        for pid, autor in FOTOS_TESTS.get(clave, []):
            if pid.startswith('photo-') and pid not in usadas:
                usadas.add(pid); return f'https://images.unsplash.com/{pid}?auto=format&fit=crop&w=700&h=440&q=70', autor
        return '', ''
    pf, pa = foto('personalidad')
    h = ('<section class="az-tt" id="tests" data-az="mind-tests"><div class="az-tt-cab"><div><h2>Tests psicológicos gratis</h2>'
         '<p>Cuestionarios validados que usan psicólogos y médicos. Respondes en pocos minutos y ves tu resultado explicado al momento. Gratis y anónimo.</p></div>'
         '<a class="az-mi-mas" href="/mi-mind/">Mi MIND: mis resultados</a></div>'
         f'<a class="az-tt-dest" href="/test-de-personalidad/" style="background-image:linear-gradient(90deg,rgba(15,36,29,.94),rgba(15,36,29,.55)),url(\'{pf}\')">'
         '<span>El más completo</span><b>Test de personalidad</b><p>Tu perfil de los Cinco Grandes: fortalezas, retos y carreras afines. Elige versión exprés, clásica o completa.</p>'
         '<em>Hacer el test</em>' + (f'<small>Foto: {pa} / Unsplash</small>' if pa else '') + '</a>')
    for nombre, desc, c, cs, tests in GRUPOS_TESTS:
        h += f'<div class="az-tt-g" style="--c:{c};--cs:{cs}"><div class="az-tt-gc"><h3>{nombre}</h3><p>{desc}</p></div><div class="az-tt-l">'
        for slug, tit, escala, n, mins, d, clave in tests:
            f, a = foto(clave)
            h += (f'<a href="/{slug}/"><span class="az-tt-f" style="background-image:url(\'{f}\')"></span><span class="az-tt-t"><small>{escala} · {n} preguntas · {mins} min</small>'
                  f'<b>{tit}</b><span>{d}</span></span></a>')
        h += '</div></div>'
    h += '</section>'
    return s[:m.start()] + h + s[m.end():]


RASGOS = [
 ('Extraversión', '#A84B0C', '#F5A05A', 'Cuánta energía sacas del contacto con la gente y de la actividad.',
  'Buscas compañía, hablas con facilidad, te animan los planes con gente y sueles sentir entusiasmo.',
  'Prefieres grupos pequeños, recargas energía a solas y piensas antes de hablar. No es lo mismo que timidez.',
  'Cordialidad, gusto por estar con gente, asertividad, nivel de actividad, búsqueda de emociones y emociones positivas.',
  'Encaja con trabajos de trato con personas y de liderazgo; quienes puntúan bajo suelen rendir muy bien en tareas que piden concentración larga.'),
 ('Amabilidad', '#2f6b5a', '#9FD3C0', 'Tu tendencia a cooperar, confiar y preocuparte por los demás.',
  'Cooperas, confías, te pones en el lugar del otro y evitas los conflictos innecesarios.',
  'Eres más directo, competitivo y escéptico. Ayuda a negociar, a poner límites y a defender una postura.',
  'Confianza, franqueza, altruismo, actitud conciliadora, modestia y sensibilidad hacia los demás.',
  'Facilita el trabajo en equipo y las relaciones estables; muy alta, puede costar decir que no.'),
 ('Responsabilidad', '#2457B0', '#A9C6F5', 'Orden, constancia y autodisciplina para cumplir lo que te propones.',
  'Planificas, eres constante, cumples plazos y terminas lo que empiezas.',
  'Eres más flexible y espontáneo; te cuestan las rutinas y dejar todo para el final es más probable.',
  'Competencia, orden, sentido del deber, necesidad de logro, autodisciplina y reflexión antes de actuar.',
  'De los cinco rasgos, es el que mejor predice el rendimiento en los estudios y en el trabajo (Poropat, 2009; Barrick y Mount, 1991).'),
 ('Estabilidad emocional', '#6B5E40', '#E8DFC9', 'Cómo reaccionas al estrés y a las emociones difíciles.',
  'Mantienes la calma bajo presión y te recuperas rápido de los contratiempos.',
  'Sientes con más intensidad la preocupación, la tristeza o la irritación, y el estrés te afecta más.',
  'Es el polo opuesto del neuroticismo, que incluye ansiedad, irritabilidad, tristeza, timidez social, impulsividad y vulnerabilidad al estrés.',
  'Puntuar bajo no es un trastorno; la regulación emocional se puede entrenar, y los ejercicios guiados de MIND ayudan.'),
 ('Apertura a la experiencia', '#6A41C4', '#C9B2F7', 'Curiosidad, imaginación y gusto por las ideas nuevas.',
  'Te atraen el arte, las ideas, los viajes y probar cosas distintas; piensas de forma imaginativa.',
  'Prefieres lo práctico, lo conocido y las formas de hacer que ya funcionan.',
  'Imaginación, sensibilidad estética, atención a las emociones, gusto por lo nuevo, curiosidad intelectual y apertura en los valores.',
  'Se relaciona con la creatividad y con carreras artísticas, de investigación y de innovación.'),
]


def rasgos_personalidad(s):
    if 'data-az="rasgos-a-fondo"' in s: s = re.sub(r'\n  <section class="bloque" data-az="rasgos-a-fondo".*?</section>\n', '', s, flags=re.S)
    i = s.find('Los cinco rasgos que vas a descubrir')
    if i < 0: return s
    k = s.find('</section>', i)
    if k < 0: return s
    tarj = ''.join(
        f'<details class="az-rf" style="--c:{c};--cs:{cs}"><summary><b>{n}</b><span>{q}</span></summary>'
        f'<div class="az-rf-d"><div><h4>Si puntúas alto</h4><p>{a}</p></div><div><h4>Si puntúas bajo</h4><p>{b}</p></div>'
        f'<div class="az-rf-x"><h4>Qué incluye</h4><p>{fa}</p></div><div class="az-rf-x"><h4>Lo que dice la investigación</h4><p>{d}</p></div></div></details>'
        for n, c, cs, q, a, b, fa, d in RASGOS)
    sec = ('\n  <section class="bloque" data-az="rasgos-a-fondo" style="padding-top:0"><div class="wrap"><h2>Los cinco rasgos, a fondo</h2>'
           '<p class="sub">Abre cada rasgo para ver qué significa puntuar alto o bajo, qué incluye y qué se sabe de él. Ningún extremo es mejor: los dos tienen ventajas.</p>'
           f'<div class="az-rf-l">{tarj}</div></div></section>\n')
    return s[:k + 10] + sec + s[k + 10:]


FOTO_MM = 'https://images.unsplash.com/photo-1474524955719-b9f87c50ce47?auto=format&fit=crop&w=1600&q=70'   # frank mckenna, Unsplash


def pagina_mi_mind(en=False):
    """Crea /mi-mind/ (y /en/my-mind/) con la cabecera y el pie de una página que ya existe: el panel se rellena en el navegador."""
    plant = os.path.join(WEB, 'en', 'index.html') if en else os.path.join(WEB, 'ejercicios', 'index.html')
    if not os.path.exists(plant): return 0
    t = open(plant, encoding='utf-8').read()
    corte = t.find('<main') if en else t.find('<section class="hero"')
    pie = t.find('<footer')
    if corte < 0 or pie < 0: return 0
    cab, fin = t[:corte], t[pie:]
    fin = re.sub(r'<script>(?:(?!</script>).)*?getElementById\(\'(?:filtro|lista)\'\).*?</script>\s*', '', fin, flags=re.S)   # guiones propios de la plantilla
    url = 'https://mind.aurzane.com/' + ('en/my-mind/' if en else 'mi-mind/')
    tit = 'My MIND: your test results and progress | AURZANE MIND' if en else 'Mi MIND: tus resultados y tu evolución | AURZANE MIND'
    des = ('Your AURZANE MIND test results and a chart of how they change. Saved only on this device.' if en else
           'Tus resultados de los tests de AURZANE MIND y una gráfica de cómo cambian. Se guardan solo en este dispositivo.')
    cab = re.sub(r'<title>.*?</title>', f'<title>{tit}</title>', cab, count=1, flags=re.S)
    cab = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{des}">', cab, count=1)
    cab = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">', cab, count=1)
    cab = re.sub(r'<script type="application/ld\+json".*?</script>\s*', '', cab, flags=re.S)
    cab = re.sub(r'<link rel="alternate" hreflang[^>]*>\s*', '', cab)
    cab = cab.replace('</head>', '<meta name="robots" content="noindex,follow">\n</head>', 1)
    if en:
        cuerpo = ('<main class="w" id="az-contenido"><section class="az-mm-hero" style="background-image:linear-gradient(90deg,rgba(15,36,29,.94),rgba(15,36,29,.45)),url(\'' + FOTO_MM + '\')">'
                  '<h1>My MIND</h1><p>Your test results and how they change over time. They are saved only on this device: nothing is sent anywhere.</p>'
                  '<small>Photo: frank mckenna / Unsplash</small></section><div id="az-mimind"></div>'
                  '<h2 class="az-mm-h2">Tests you can take</h2><div class="grid">' + ''.join(re.findall(r'<a class="card" href="https://mind\.aurzane\.com/en/[^"]+">.*?</a>', t, re.S)) + '</div></main>\n')
    else:
        tarj = ''.join(f'<a href="/{sl}/"><b>{ti}</b><span>{es} · {n} preguntas</span></a>' for _, _, _, _, ts in GRUPOS_TESTS for sl, ti, es, n, _, _, _ in ts)
        cuerpo = ('<main id="az-contenido"><div class="wrap"><section class="az-mm-hero" style="background-image:linear-gradient(90deg,rgba(15,36,29,.94),rgba(15,36,29,.45)),url(\'' + FOTO_MM + '\')">'
                  '<p class="migas"><a href="https://mind.aurzane.com/">MIND</a> / Mi MIND</p><h1>Mi MIND</h1>'
                  '<p>Tus resultados de los tests y cómo cambian con el tiempo. Se guardan solo en este dispositivo: no se envían a ningún sitio.</p>'
                  '<small>Foto: frank mckenna / Unsplash</small></section><div id="az-mimind"></div>'
                  '<h2 class="az-mm-h2">Tests que puedes hacer</h2><div class="az-mm-tests"><a href="/test-de-personalidad/"><b>Test de personalidad</b><span>Cinco Grandes · de 20 a 100+ preguntas</span></a>' + tarj + '</div></div></main>\n')
    css = '<style data-az="mi-mind">' + CSS_MM + '</style>'
    html = cab.replace('</head>', css + '\n</head>', 1) + cuerpo + fin.replace('</body>', f'<script src="https://mind.aurzane.com/mi-mind/evolucion.js?v={v_evo}" defer></script>\n</body>', 1)
    ruta = os.path.join(WEB, 'en', 'my-mind', 'index.html') if en else os.path.join(WEB, 'mi-mind', 'index.html')
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    viejo = open(ruta, encoding='utf-8').read() if os.path.exists(ruta) else None
    if viejo == html: return 0
    if viejo is not None: guardar(ruta, html, viejo); return 1
    open(ruta, 'w', encoding='utf-8').write(html); return 1


CSS_MM = """
.az-mm-hero{position:relative;overflow:hidden;margin:24px 0 18px;padding:56px 34px 48px;border-radius:26px;color:#F2F5F3;background:#0E1F1A center/cover;box-shadow:0 30px 60px -36px rgba(8,20,16,.8)}
.az-mm-hero::before{content:"";position:absolute;inset:0;background:radial-gradient(60% 80% at 85% 10%,rgba(169,198,245,.35),transparent 60%),radial-gradient(50% 70% at 10% 100%,rgba(201,178,247,.28),transparent 60%);pointer-events:none}
.az-mm-hero::after{content:"";position:absolute;inset:0;background-image:linear-gradient(rgba(255,255,255,.05) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.05) 1px,transparent 1px);background-size:38px 38px;mask-image:linear-gradient(90deg,transparent,#000 60%);-webkit-mask-image:linear-gradient(90deg,transparent,#000 60%);pointer-events:none}
.az-mm-hero>*{position:relative;z-index:1}
.az-mm-hero h1{font-family:'Bodoni Moda',Georgia,serif;font-weight:400;font-size:clamp(2.4rem,5.4vw,3.8rem);letter-spacing:-.01em;margin:6px 0 10px;color:#F7F4EC}
.az-mm-hero p{max-width:58ch;margin:0;font-size:1.02rem;line-height:1.6;opacity:.92}
.az-mm-hero .migas,.az-mm-hero .migas a{color:#DDE7E2;text-decoration:none;font-size:.85rem;opacity:.85}
.az-mm-hero small{position:absolute;right:16px;bottom:12px;font-size:.68rem;opacity:.65}
.az-mm-res{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:0 0 16px}
.az-mm-res div{padding:16px 18px;border-radius:18px;background:linear-gradient(150deg,rgba(255,255,255,.9),rgba(255,255,255,.55));border:1px solid rgba(36,87,176,.14);box-shadow:0 16px 34px -26px rgba(20,40,80,.55);backdrop-filter:blur(10px)}
.az-mm-res b{display:block;font-family:'Bodoni Moda',serif;font-weight:400;font-size:2rem;line-height:1.1;background:linear-gradient(120deg,#2457B0,#6A41C4);-webkit-background-clip:text;background-clip:text;color:transparent}
.az-mm-res span{font-size:.82rem;color:var(--text-dim,#5b615d)}
.az-mm-consejo{margin:0 0 18px;padding:12px 16px 12px 44px;position:relative;border-radius:14px;background:linear-gradient(120deg,rgba(242,208,107,.22),rgba(242,208,107,.08));border:1px solid rgba(122,91,0,.18);font-size:.92rem}
.az-mm-consejo::before{content:"";position:absolute;left:18px;top:50%;width:10px;height:10px;margin-top:-5px;border-radius:50%;background:#7A5B00;box-shadow:0 0 0 5px rgba(122,91,0,.15)}
.az-mm-l{display:grid;grid-template-columns:repeat(auto-fill,minmax(440px,1fr));gap:18px}
.az-mm-t{position:relative;overflow:hidden;padding:22px 22px 20px;border-radius:22px;color:var(--c);background:linear-gradient(160deg,rgba(255,255,255,.95),color-mix(in srgb,var(--cs) 16%,#fff));border:1px solid color-mix(in srgb,var(--c) 18%,transparent);box-shadow:0 24px 50px -34px color-mix(in srgb,var(--c) 70%,#000);transition:transform .25s ease,box-shadow .25s ease}
.az-mm-t::before{content:"";position:absolute;top:-60px;right:-60px;width:180px;height:180px;border-radius:50%;background:radial-gradient(circle,color-mix(in srgb,var(--cs) 55%,transparent),transparent 70%);pointer-events:none}
.az-mm-t:hover{transform:translateY(-3px);box-shadow:0 30px 60px -34px color-mix(in srgb,var(--c) 80%,#000)}
.az-mm-cab{position:relative;display:flex;justify-content:space-between;gap:12px;align-items:flex-start}
.az-mm-cab h3{margin:0 0 4px;font-family:'Bodoni Moda',serif;font-weight:400;font-size:1.35rem;color:var(--text,#1f2421)}
.az-mm-cab small{font-size:.8rem;color:var(--text-dim,#5b615d)}
.az-mm-v{text-align:right;flex:none}
.az-mm-v b{font-family:'Bodoni Moda',serif;font-weight:400;font-size:2.6rem;line-height:1;background:linear-gradient(130deg,var(--c),color-mix(in srgb,var(--c) 55%,#6A41C4));-webkit-background-clip:text;background-clip:text;color:transparent}
.az-mm-v span{font-size:.85rem;opacity:.7;margin-left:3px}
.az-mm-v i{display:inline-block;font-style:normal;font-size:.74rem;font-weight:700;margin-top:6px;padding:4px 10px;border-radius:999px;background:color-mix(in srgb,var(--cs) 40%,#fff);border:1px solid color-mix(in srgb,var(--c) 25%,transparent)}
.az-mm-d{position:relative;margin:10px 0 0;font-size:.86rem;font-weight:700}
.az-evo-g{position:relative;width:100%;height:auto;display:block;margin:12px 0 8px;overflow:visible}
.az-evo-btn{position:relative;display:inline-flex;align-items:center;gap:8px;min-height:42px;padding:9px 20px;border-radius:999px;background:linear-gradient(120deg,var(--c,#2457B0),color-mix(in srgb,var(--c,#2457B0) 60%,#6A41C4));color:#fff!important;font-weight:700;font-size:.88rem;text-decoration:none;box-shadow:0 12px 24px -14px var(--c,#2457B0)}
.az-evo-btn::after{content:"";width:7px;height:7px;border-top:2px solid #fff;border-right:2px solid #fff;transform:rotate(45deg)}
.az-mm-vacio{position:relative;overflow:hidden;padding:40px 26px;border-radius:22px;text-align:center;background:linear-gradient(150deg,rgba(169,198,245,.28),rgba(201,178,247,.18));border:1px solid rgba(36,87,176,.16)}
.az-mm-vacio b{display:block;font-family:'Bodoni Moda',serif;font-weight:400;font-size:1.6rem;margin-bottom:6px}
.az-mm-vacio p{max-width:52ch;margin:0 auto}
.az-mm-h2{font-family:'Bodoni Moda',serif;font-weight:400;font-size:1.7rem;margin:38px 0 14px}
.az-mm-ej,.az-mm-tests{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:12px}
.az-mm-ej a,.az-mm-tests a{position:relative;display:flex;flex-direction:column;gap:3px;min-height:40px;padding:15px 18px 15px 22px;border-radius:16px;text-decoration:none;color:inherit;background:linear-gradient(150deg,rgba(255,255,255,.95),rgba(255,255,255,.6));border:1px solid var(--border,rgba(0,0,0,.08));box-shadow:0 12px 26px -22px rgba(20,40,80,.6);transition:transform .2s ease}
.az-mm-ej a::before,.az-mm-tests a::before{content:"";position:absolute;left:0;top:14px;bottom:14px;width:4px;border-radius:0 4px 4px 0;background:var(--k,#6A41C4)}
.az-mm-tests a:nth-child(4n+2){--k:#2457B0}.az-mm-tests a:nth-child(4n+3){--k:#7A5B00}.az-mm-tests a:nth-child(4n+4){--k:#A84B0C}
.az-mm-ej a:hover,.az-mm-tests a:hover{transform:translateY(-2px)}
.az-mm-ej a b,.az-mm-tests a b{font-weight:700}.az-mm-ej a span,.az-mm-tests a span{font-size:.82rem;opacity:.72}
.az-mm-acc{margin:30px 0 10px;display:flex;flex-wrap:wrap;gap:10px;align-items:center}
.az-mm-acc button{min-height:42px;padding:9px 20px;border-radius:999px;border:1px solid #2457B0;background:linear-gradient(120deg,#2457B0,#4a4fc0);color:#fff;font-weight:700;cursor:pointer}
.az-mm-acc button.sec{background:transparent;color:#A84B0C;border-color:rgba(168,75,12,.5)}
.az-mm-acc button:focus-visible,.az-evo-btn:focus-visible{outline:3px solid #A9C6F5;outline-offset:2px}
.az-mm-acc #azMmConf{flex-basis:100%;padding:16px 18px;border-radius:16px;background:linear-gradient(120deg,rgba(245,160,90,.2),rgba(245,160,90,.06));border:1px solid rgba(168,75,12,.2)}
.az-mm-acc #azMmConf p{margin:0 0 10px}
@media(max-width:620px){.az-mm-l{grid-template-columns:1fr}.az-mm-hero{padding:38px 22px 34px}.az-mm-res{grid-template-columns:1fr 1fr 1fr;gap:8px}.az-mm-res b{font-size:1.5rem}}
@media(prefers-reduced-motion:reduce){.az-mm-t,.az-mm-ej a,.az-mm-tests a{transition:none}}
[data-tema="oscuro"] .az-mm-res div,[data-tema="oscuro"] .az-mm-ej a,[data-tema="oscuro"] .az-mm-tests a{background:linear-gradient(150deg,rgba(30,44,40,.9),rgba(20,30,28,.7));border-color:rgba(255,255,255,.08)}
[data-tema="oscuro"] .az-mm-t{background:linear-gradient(160deg,rgba(28,40,37,.95),color-mix(in srgb,var(--cs) 10%,#131c19));color:var(--cs)}
[data-tema="oscuro"] .az-mm-v b,[data-tema="oscuro"] .az-mm-res b{background:linear-gradient(120deg,#A9C6F5,#C9B2F7);-webkit-background-clip:text;background-clip:text}
[data-tema="oscuro"] .az-mm-v i{background:rgba(255,255,255,.08)}
"""


def plegar(s, ini_id, fin_id, clave, titulo, sub):
    """Mete en un desplegable elegante las secciones de la portada desde ini_id hasta fin_id (sin incluirla)."""
    if f'data-az="pleg-{clave}"' in s: return s
    a = s.find(f'<section id="{ini_id}"'); b = s.find(f'<section id="{fin_id}"')
    if a < 0 or b < 0 or b < a: return s
    return (s[:a] + f'<details class="az-desp" data-az="pleg-{clave}"><summary><span class="az-desp-t"><b>{titulo}</b><small>{sub}</small></span><span class="az-desp-i" aria-hidden="true"></span></summary>\n'
            + s[a:b] + '</details>\n\n      ' + s[b:])


JS_PLEG = """<script data-az="pleg-js">(function(){function mover(){var d=document.querySelector('details[data-az="pleg-articulos"]'),f=document.querySelector('.filter-bar');
if(d&&f&&!d.contains(f)){var s=d.querySelector('summary');s.parentNode.insertBefore(f,s.nextSibling);}
if(d)document.addEventListener('click',function(e){if(e.target.closest&&e.target.closest('a[href="#recentSection"],a[href="#topicsSection"],a[href="#researchSection"]'))d.open=true;});
if(d&&/#(recentSection|topicsSection|researchSection)/.test(location.hash))d.open=true;
var p=document.querySelector('details[data-az="pleg-programas"]');if(p)document.addEventListener('click',function(e){if(e.target.closest&&e.target.closest('a[href="#programasSection"]'))p.open=true;});}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',mover);else mover();})();</script>"""


# Enlaces cruzados (28/12/2026): ejercicio -> guías y test de su tema; test -> ejercicios recomendados
OBJ_TEMA = {'dormir': 'sueno', 'ansiedad': 'ansiedad', 'estres': 'estres', 'concentracion': 'tdah', 'animo': 'depresion'}
TEMA_TEST = {'ansiedad': ('test-de-ansiedad', 'Test de ansiedad'), 'estres': ('test-de-estres', 'Test de estrés'), 'depresion': ('test-de-depresion', 'Test de depresión'),
             'tdah': ('test-de-tdah', 'Test de TDAH en adultos'), 'sueno': ('https://live.aurzane.com/test-de-sueno', 'Test de sueño')}
TEST_OBJ = {'ansiedad': 'ansiedad', 'depresion': 'animo', 'estres': 'estres', 'burnout': 'estres', 'soledad': 'animo', 'tdah': 'concentracion',
            'autocompasion': 'animo', 'autoestima': 'animo', 'resiliencia': 'estres', 'satisfaccion-con-la-vida': 'animo', 'autoeficacia': 'concentracion'}
PAL_EJ = ['linear-gradient(150deg,#2457B0,#142e5e)', 'linear-gradient(150deg,#6A41C4,#2f1a63)', 'linear-gradient(150deg,#2f6b5a,#12302a)']


def _datos_cruce():
    gi = os.path.join(WEB, 'guias', 'indice.json'); ei = os.path.join(WEB, 'ejercicios', 'index.html')
    guias = json.load(open(gi, encoding='utf-8')) if os.path.exists(gi) else []
    ejs = []
    if os.path.exists(ei):
        t = open(ei, encoding='utf-8').read()
        ejs = [{'href': h_, 'obj': o.split(), 'tit': ti, 'd': d} for h_, o, ti, d in
               re.findall(r'<a class="scard"[^>]*href="(/ejercicios/[^"]+)"[^>]*data-obj="([^"]*)"[^>]*>(?:<[^>]+>)*?<span class="e">[^<]*</span><b>([^<]+)</b><span>([^<]+)</span>', t)]
    return guias, ejs


GUIAS_IDX, EJS_IDX = _datos_cruce()


def cruce(s, ruta):
    s = re.sub(r'<section class="bloque az-cruce" data-az="cruce">.*?</section>\n?', '', s, flags=re.S)
    ma = re.search(r'<section[^>]*class="bloque az-guia"', s)
    if not ma: return s
    ancla = ma.start()
    usadas = set(re.findall(r'photo-[\w-]+', s))
    h = ''
    if '/ejercicios/' in ruta:
        slug = os.path.basename(os.path.dirname(ruta))
        ej = next((e for e in EJS_IDX if e['href'].strip('/').endswith(slug)), None)
        if not ej: return s
        tema = OBJ_TEMA.get(ej['obj'][0] if ej['obj'] else '', 'ansiedad')
        gs = []
        for g in GUIAS_IDX:
            pid = re.search(r'photo-[\w-]+', g.get('foto') or '')
            if g.get('tema') != tema or (pid and pid.group(0) in usadas): continue
            gs.append(g)
            if pid: usadas.add(pid.group(0))
            if len(gs) == 3: break
        test = TEMA_TEST.get(tema)
        if not gs and not test: return s
        h = ('<section class="bloque az-cruce" data-az="cruce"><div class="az-cr-cab"><h2 class="t">Para seguir</h2><p>Guías escritas por el psicólogo sobre este tema'
             + (f' y el test para ver cómo estás.</p></div>' if test else '.</p></div>') + '<div class="az-cr-l">'
             + ''.join(f'<a class="az-cr-g" href="/guias/{g["slug"]}/" style="background-image:linear-gradient(180deg,rgba(15,36,29,0) 25%,rgba(15,36,29,.92)),url(\'{g["foto"]}\')"><small>{g.get("nivel") or "Guía"}</small><b>{g["titulo"]}</b></a>' for g in gs)
             + (f'<a class="az-cr-t" href="{test[0] if test[0].startswith("http") else "/" + test[0]}/"><small>Test gratis</small><b>{test[1]}</b><span>Mira cómo estás en dos minutos</span></a>' if test else '')
             + '</div></section>\n')
    elif '/test-de-' in ruta:
        clave = os.path.basename(os.path.dirname(ruta))[len('test-de-'):]
        obj = TEST_OBJ.get(clave)
        if not obj: return s
        es = [e for e in EJS_IDX if obj in e['obj']][:3]
        if not es: return s
        h = ('<section class="bloque az-cruce" data-az="cruce"><div class="az-cr-cab"><h2 class="t">Ejercicios que te pueden ayudar</h2><p>Guiados con voz y temporizador, de 2 a 10 minutos. Gratis.</p></div><div class="az-cr-l">'
             + ''.join(f'<a class="az-cr-e" href="{e["href"]}" style="background:{PAL_EJ[k % 3]}"><small>Ejercicio guiado</small><b>{e["tit"]}</b><span>{e["d"]}</span></a>' for k, e in enumerate(es))
             + '</div></section>\n')
    if not h: return s
    return s[:ancla] + h + s[ancla:]


def guardar(ruta, nuevo, viejo):
    if nuevo == viejo: return False
    rel = os.path.relpath(ruta, WEB)
    c = os.path.join(base, 'mind.aurzane.com', 'eliminar', 'mind-mejoras-' + hoy, os.path.dirname(rel)); os.makedirs(c, exist_ok=True)
    shutil.copy2(ruta, c); open(ruta, 'w', encoding='utf-8').write(nuevo); return True


evo = os.path.join(WEB, 'mi-mind', 'evolucion.js')
v_evo = hashlib.sha1(open(evo, 'rb').read()).hexdigest()[:8] if os.path.exists(evo) else ''
voz = os.path.join(WEB, 'ejercicios', 'audio', 'voz.js')
v = hashlib.sha1(open(voz, 'rb').read()).hexdigest()[:8] if os.path.exists(voz) else ''
cambios = 0
paginas = [os.path.join(WEB, 'index.html')] + glob.glob(os.path.join(WEB, 'test-de-*', 'index.html')) + glob.glob(os.path.join(WEB, 'en', '*-test-*', 'index.html')) + \
          glob.glob(os.path.join(WEB, 'ejercicios', 'index.html')) + glob.glob(os.path.join(WEB, 'ejercicios', '*', 'index.html'))
for ruta in paginas:
    if '/audio/' in ruta: continue
    s0 = s = open(ruta, encoding='utf-8').read()
    if '/en/' in ruta:   # tests en inglés: solo «My progress», sin el diseño español
        s = re.sub(r'<script data-az="evo"[^>]*></script>\n?', '', s)
        if v_evo and 'var CFG' in s and 'window.__res' in s:
            s = s.replace('</body>', f'<script data-az="evo" src="https://mind.aurzane.com/mi-mind/evolucion.js?v={v_evo}" defer></script>\n</body>', 1); n['evo'] = n.get('evo', 0) + 1
        if guardar(ruta, s, s0): cambios += 1
        continue
    # 1. estilo (se reemplaza entero en cada pasada, así los cambios de este archivo llegan)
    s = re.sub(r'<style data-az="mind-mejoras">.*?</style>\n?', '', s, flags=re.S)
    s = s.replace('</head>', CSS + '\n</head>', 1); n['estilo'] += 1
    if ruta.endswith('public_html/index.html'):
        s = inicio_extra(tests_inicio(s))
        # 28/12/2026 (Adrian): portada más corta; artículos y programas para colegios en desplegables
        s = s.replace('<details class="az-pleg" data-az="pleg-', '<details class="az-desp" data-az="pleg-').replace('class="az-pleg-t"', 'class="az-desp-t"').replace('class="az-pleg-i"', 'class="az-desp-i"')   # antes se llamaba como el plegado común
        s = plegar(s, 'topicsSection', 'toolSection', 'articulos', 'Artículos e investigación', 'Categorías, artículos recientes y fuentes científicas, con buscador')
        s = plegar(s, 'programasSection', 'crossWorldSection', 'programas', 'Orientación vocacional para colegios', 'Programas para cursos completos, con informe por estudiante')
        s = re.sub(r'<script data-az="pleg-js">.*?</script>\n?', '', s, flags=re.S)
        s = s.replace('</body>', JS_PLEG + '\n</body>', 1)
    # banda con foto para «Comenzar gratis» (portada)
    if ruta.endswith('public_html/index.html') and 'class="az-cta-foto"' not in s:
        s = s.replace('<div style="text-align:center;margin-top:22px;"><a class="plan-cta principal"',
                      '<div class="az-cta-foto" style="text-align:center;margin-top:22px;"><b>Tu informe vocacional, gratis y en línea</b><a class="plan-cta principal"', 1)
        s = s.replace('<p class="planes-nota">Todo el proceso es gratuito. <a href="https://ovp.aurzane.com/">Ver el detalle en ovp.aurzane.com →</a></p>',
                      '<p class="planes-nota">Todo el proceso es gratuito. <a href="https://ovp.aurzane.com/">Ver el detalle en ovp.aurzane.com →</a> <small style="opacity:.7">Foto: Unseen Studio / Unsplash</small></p>', 1)
    # 2. guía del final: visible y ordenada en tarjetas (28/12/2026, Adrian: «hay casi cero información»; plegada no se veía)
    s = estructurar_guia(s)
    if '/ejercicios/' in ruta: s = s.replace('La voz usa la del navegador; si no la oyes, sube el volumen o sigue el texto y el círculo.', 'Si no oyes la voz, sube el volumen o sigue el texto y el círculo.')
    if '/ejercicios/' in ruta: s = s.replace('Este test forma parte de las herramientas gratuitas de AURZANE.', 'Este ejercicio forma parte de las herramientas gratuitas de AURZANE.')
    if ruta.endswith('test-de-personalidad/index.html'): s = rasgos_personalidad(s)
    if '/test-de-' in ruta or '/ejercicios/' in ruta: s = unir_faq(s); s = cruce(s, ruta)
    # MP3 de la sesión completa (mind/audio/grabar.py), para escuchar sin pantalla
    if '/ejercicios/' in ruta and 'GUIA' in s:
        s = re.sub(r'<section class="bloque az-mp3" data-az="mp3">.*?</section>\n?', '', s, flags=re.S)
        slug = os.path.basename(os.path.dirname(ruta))
        mp3 = os.path.join(WEB, 'ejercicios', 'audio', 'completo', slug + '.mp3')
        if os.path.exists(mp3):
            vm = hashlib.sha1(open(mp3, 'rb').read()).hexdigest()[:8]
            url = f'https://mind.aurzane.com/ejercicios/audio/completo/{slug}.mp3?v={vm}'
            mins = max(1, round(os.path.getsize(mp3) * 8 / 80000 / 60))
            bloque = ('<section class="bloque az-mp3" data-az="mp3"><div class="az-mp3-c"><div class="az-mp3-t"><span class="az-mp3-ico" aria-hidden="true"></span>'
                      f'<div><h2>Escúchalo sin mirar la pantalla</h2><p>La sesión completa con voz y pausas, unos {mins} minutos. Bloquea el móvil, cierra los ojos y sigue la voz.</p></div></div>'
                      f'<audio controls preload="none" src="{url}"></audio><a class="az-mp3-b" href="{url}" download="{slug}-aurzane.mp3">Descargar el MP3</a></div></section>\n')
            k = s.find('<section class="bloque">\n  <h2 class="t">Cómo se hace</h2>')
            if k > 0: s = s[:k] + bloque + s[k:]; n['mp3'] = n.get('mp3', 0) + 1
    # 3. ejercicios: concordancia y voz grabada
    if '/ejercicios/' in ruta and 'GUIA' in s:
        s2 = re.sub(r'deja (la|las|el|los) ([a-záéíóúñ]+) relajados', concord, s)
        if s2 != s: n['erratas'] += 1; s = s2
        s = re.sub(r'<script data-az="voz"[^>]*></script>\n?', '', s)
        if v:
            i = s.find('var G=GUIA'); j = s.rfind('<script', 0, i)
            if j > 0:
                s = s[:j] + f'<script data-az="voz" src="https://mind.aurzane.com/ejercicios/audio/voz.js?v={v}"></script>\n' + s[j:]
                n['voz'] += 1
    # «Mi evolución»: en cada test que guarda su resultado en window.__res
    s = re.sub(r'<script data-az="evo"[^>]*></script>\n?', '', s)
    if v_evo and (('var CFG' in s and 'window.__res' in s) or ruta.endswith('test-de-tdah/index.html') or ruta.endswith('test-de-personalidad/index.html')):
        s = s.replace('</body>', f'<script data-az="evo" src="https://mind.aurzane.com/mi-mind/evolucion.js?v={v_evo}" defer></script>\n</body>', 1); n['evo'] = n.get('evo', 0) + 1
    if guardar(ruta, s, s0): cambios += 1
if v_evo:
    n['mi_mind'] = pagina_mi_mind() + pagina_mi_mind(en=True)
print('mind_mejoras:', n, '· archivos cambiados:', cambios, '· voz', v or 'sin voz.js todavía')
