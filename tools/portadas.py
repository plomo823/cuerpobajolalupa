"""Genera la imagen de cada guía (1200x630) para Facebook, WhatsApp y Google Discover.

Cada guía nueva: añade una entrada en PORTADAS (archivo sin .html) con
  tema, titular (pregunta corta que enganche), sub (una línea; solo cifras que estén en la guía)
  y dibujo (uno de los de DIBUJOS) con sus parámetros.
Después: python tools/portadas.py   (crea img/guias/<archivo>.png)
         python tools/build.py      (pone esa imagen como og:image de la guía)
Necesita Google Chrome o Microsoft Edge instalado (lo usa sin ventana para hacer la captura).
"""
import shutil
import subprocess
import sys
import tempfile
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "img" / "guias"

TEMAS = {
    "corazon": ("Corazón y tensión", "#c8323a", "#e2545b"),
    "colesterol": ("Colesterol", "#d9730d", "#ee8f2e"),
    "diabetes": ("Diabetes y azúcar", "#1c64c4", "#3b82e0"),
    "sueno": ("Sueño", "#3f3596", "#5a4fbf"),
    "habitos": ("Hábitos y nutrición", "#0d7a64", "#1d9a80"),
    "metabolismo": ("Metabolismo", "#8a4b0f", "#b06a24"),
}

PORTADAS = {
    "tension-140-90-es-alta": dict(tema="corazon", titular="¿140/90 es tensión alta?",
        sub="En consulta, 140/90; en casa, 135/85", dibujo=("tensiometro", "140", "90")),
    "colesterol-240-es-malo": dict(tema="colesterol", titular="¿Colesterol en 240? ¿Es malo?",
        sub="Deseable: menos de 200 mg/dL. Alto: desde 240", dibujo=("analisis",)),
    "colesterol-no-hdl": dict(tema="colesterol", titular="¿Sabes qué es el colesterol no HDL?",
        sub="Total menos HDL: lo deseable, menos de 130 mg/dL", dibujo=("analisis",)),
    "hipercolesterolemia-familiar": dict(tema="colesterol", titular="¿Colesterol alto en toda la familia?",
        sub="Cómo se hereda y con qué cifra de LDL se sospecha", dibujo=("arteria",)),
    "frecuencia-cardiaca-normal": dict(tema="corazon", titular="¿Cuántas pulsaciones son normales?",
        sub="Adultos en reposo: de 60 a 100 por minuto", dibujo=("reloj_pulso", "60-100")),
    "gota-sintomas-que-hacer": dict(tema="metabolismo", titular="¿Te duele de golpe el dedo gordo?",
        sub="Gota: síntomas, qué hacer en un ataque y cómo prevenirla", dibujo=("pie_gota",)),
    "acido-urico-alto": dict(tema="metabolismo", titular="¿Tienes el ácido úrico alto?",
        sub="Valores normales, causas y relación con la gota", dibujo=("tubo_cristales",)),
    "insuficiencia-cardiaca-sintomas": dict(tema="corazon", titular="¿Te ahogas y se hinchan tus tobillos?",
        sub="Insuficiencia cardíaca: casi 2 % de adultos", dibujo=("corazon_ecg",)),
    "taquicardia": dict(tema="corazon", titular="¿Más de 100 pulsaciones en reposo?",
        sub="Taquicardia: causas, tipos y cuándo es peligrosa", dibujo=("reloj_pulso", "+100")),
    "angina-de-pecho": dict(tema="corazon", titular="¿Opresión en el pecho al esforzarte?",
        sub="Angina estable: suele ceder en minutos con reposo", dibujo=("corazon_ecg",)),
    "fibrilacion-auricular": dict(tema="corazon", titular="¿Tu pulso va irregular?",
        sub="Fibrilación auricular: x5 el riesgo de ictus", dibujo=("corazon_ecg",)),
    'palpitaciones-cardiacas': dict(tema="corazon", titular="¿Notas latidos extraños?", sub="Qué observar y cuándo llamar al 112", dibujo=("corazon_ecg",)),
    'insomnio': dict(tema="sueno", titular="¿Por qué no consigues dormir?", sub="Diario de sueño y cuándo pedir ayuda", dibujo=("cama",)),
    "tension-arterial-valores-normales": dict(tema="corazon", titular="¿130/85 es tensión normal?",
        sub="Tabla con los valores de referencia y cuándo es alta", dibujo=("tensiometro", "130", "85")),
    "tension-alta-sintomas": dict(tema="corazon", titular="Tensión alta: ¿da síntomas?",
        sub="Síntomas, causas y qué hacer", dibujo=("tensiometro", "150", "90")),
    "tension-minima-alta": dict(tema="corazon", titular="¿Tienes la mínima alta?",
        sub="Límite: 90 en consulta, 85 en casa", dibujo=("tensiometro", "125", "92")),
    "tension-alta-embarazo": dict(tema="corazon", titular="¿Tensión alta en el embarazo?",
        sub="Desde 140/90 es alta; desde 160/110, grave", dibujo=("tensiometro", "142", "92")),
    "tension-alta-jovenes": dict(tema="corazon", titular="¿Tensión alta con menos de 40?",
        sub="Alta desde 140/90; en casa, desde 135/85", dibujo=("tensiometro", "145", "95")),
    "tension-baja": dict(tema="corazon", titular="¿Tu tensión está baja?",
        sub="Por debajo de 90/60: síntomas y qué hacer", dibujo=("tensiometro", "88", "58")),
    "presion-en-casa": dict(tema="corazon", titular="¿Te mides bien la tensión en casa?",
        sub="4 pasos y los errores más frecuentes", dibujo=("tensiometro_ok",)),
    "sintomas-infarto": dict(tema="corazon", titular="Señales de un posible infarto",
        sub="Cuándo llamar al 112 sin esperar", dibujo=("corazon_ecg",)),
    "colesterol-valores-normales": dict(tema="colesterol", titular="¿Sabes leer tu análisis de colesterol?",
        sub="LDL, HDL y triglicéridos, línea por línea", dibujo=("analisis",)),
    "colesterol-ldl-alto": dict(tema="colesterol", titular="Colesterol LDL alto: ¿cuánto es demasiado?",
        sub="Normal: menos de 100 mg/dL. Mira la tabla", dibujo=("arteria",)),
    "colesterol-hdl-bajo": dict(tema="colesterol", titular="¿Tu colesterol bueno está bajo?",
        sub="Lo deseable: 60 mg/dL o más", dibujo=("hdl_flecha",)),
    "como-bajar-el-colesterol": dict(tema="colesterol", titular="Cómo bajar el colesterol",
        sub="Hábitos que funcionan y cuándo hace falta medicación", dibujo=("bajar",)),
    "trigliceridos-altos": dict(tema="colesterol", titular="Triglicéridos altos: ¿qué significan?",
        sub="Normal: menos de 150 mg/dL. Causas y cómo bajarlos", dibujo=("gota_grasa",)),
    "glucosa-ayunas-valores-normales": dict(tema="diabetes", titular="¿Tu glucosa en ayunas es normal?",
        sub="Normal, prediabetes o diabetes: la tabla", dibujo=("glucometro", "100")),
    "hemoglobina-glicosilada-hba1c": dict(tema="diabetes", titular="Hemoglobina glicosilada: ¿qué dice tu cifra?",
        sub="5,7 %, 6,5 %… la tabla explicada", dibujo=("hematie",)),
    "prediabetes": dict(tema="diabetes", titular="¿Tienes prediabetes sin saberlo?",
        sub="Glucosa en ayunas de 100 a 125 mg/dL", dibujo=("glucometro", "110")),
    "resistencia-a-la-insulina": dict(tema="diabetes", titular="¿Tu insulina funciona bien?",
        sub="Señales, análisis y qué hacer", dibujo=("llave_celula",)),
    "sindrome-metabolico": dict(tema="diabetes", titular="¿Cumples 3 de estos 5 criterios?",
        sub="Síndrome metabólico: la tabla y qué hacer", dibujo=("lista_criterios",)),
    "higado-graso": dict(tema="diabetes", titular="¿Tienes grasa en el hígado?",
        sub="Suele no dar síntomas. Perder un 3-5 % del peso ayuda", dibujo=("higado",)),
    "apnea-del-sueno": dict(tema="sueno", titular="¿Roncas? Podría ser apnea del sueño",
        sub="Síntomas, diagnóstico y tratamiento", dibujo=("cama",)),
    "ronquidos": dict(tema="sueno", titular="¿Roncar es peligroso?",
        sub="Cuándo consultar y cómo dejar de roncar", dibujo=("cama",)),
    "dormir-corazon": dict(tema="sueno", titular="¿Cuántas horas debes dormir?",
        sub="Adultos: de 7 a 9 horas. Tabla por edad", dibujo=("reloj_luna", "7-9 h")),
    "caminar-corazon": dict(tema="habitos", titular="¿Cuánto hay que caminar a la semana?",
        sub="Lo que recomienda la OMS y si hacen falta 10.000 pasos", dibujo=("huellas", "150-300 min")),
    "magnesio-para-que-sirve": dict(tema="habitos", titular="Magnesio: ¿para qué sirve?",
        sub="Alimentos ricos y síntomas de falta", dibujo=("magnesio",)),
    "cuanta-sal-al-dia": dict(tema="habitos", titular="¿Cuánta sal puedes tomar al día?",
        sub="La OMS: menos de 5 g. En España tomamos 9,8 g", dibujo=("salero", "5 g")),
    "dieta-dash": dict(tema="habitos", titular="¿Qué comer para bajar la tensión?",
        sub="Dieta DASH: puede bajarla en solo 2 semanas", dibujo=("plato",)),
    "alimentos-ricos-en-potasio": dict(tema="habitos", titular="¿Qué alimentos tienen más potasio?",
        sub="Tabla por ración y mínimo diario (OMS)", dibujo=("potasio",)),
    "alcohol-y-tension-arterial": dict(tema="habitos", titular="¿El alcohol sube la tensión?",
        sub="Bajo riesgo: menos de 1-2 UBE al día (Sanidad)", dibujo=("copa_tension",)),
    "cafe-y-tension-arterial": dict(tema="habitos", titular="¿El café sube la tensión?",
        sub="Adulto sano: hasta 400 mg de cafeína al día (EFSA)", dibujo=("taza_cafe",)),
    "somnolencia-diurna": dict(tema="sueno", titular="¿Tienes sueño todo el día?",
        sub="Causas, señales de alarma y qué hacer", dibujo=("reloj_luna", "Zzz")),
    "piernas-inquietas": dict(tema="sueno", titular="¿Te hormiguean las piernas en la cama?",
        sub="Síntomas, hierro y qué hacer para dormir", dibujo=("piernas_cama",)),
    "sintomas-diabetes-tipo-2": dict(tema="diabetes", titular="¿Mucha sed, orinas a menudo y cansancio?",
        sub="Síntomas de diabetes tipo 2 y cuándo ir al médico", dibujo=("glucometro", "126")),
    "glucosa-despues-de-comer": dict(tema="diabetes", titular="¿Tu glucosa después de comer es normal?",
        sub="Sin diabetes: menos de 140 mg/dL a las 2 horas (ADA)", dibujo=("glucometro", "140")),
    "hipoglucemia-sintomas-que-hacer": dict(tema="diabetes", titular="¿Temblor y sudor frío? ¿Azúcar baja?",
        sub="Hipoglucemia: menos de 70 mg/dL. Qué hacer paso a paso", dibujo=("glucometro", "62")),
    "alimentos-que-suben-el-colesterol": dict(tema="colesterol", titular="¿Qué alimentos suben el colesterol?",
        sub="Grasa saturada: menos del 10 % de las calorías", dibujo=("mantequilla_huevo",)),
    "dieta-diabetes-tipo-2": dict(tema="diabetes", titular="¿Qué puedes comer si tienes diabetes?",
        sub="Medio plato de verdura, un cuarto de proteína y un cuarto de hidratos", dibujo=("plato_diabetes",)),
}

INK = "#1b2430"


def tensiometro(c, sys_="", dia="", ok=False):
    pantalla = (
        f'<text x="118" y="150" font-size="22" font-weight="700" fill="#4b5a6a">SYS</text>'
        f'<text x="290" y="170" font-size="{64 if len(sys_) >= 3 else 76}" font-weight="900" fill="{INK}" text-anchor="end">{sys_}</text>'
        f'<text x="118" y="215" font-size="22" font-weight="700" fill="#4b5a6a">DIA</text>'
        f'<text x="290" y="228" font-size="56" font-weight="900" fill="{INK}" text-anchor="end">{dia}</text>'
    ) if not ok else (
        f'<path d="M150 170 l35 35 l70 -75" fill="none" stroke="{c}" stroke-width="26" stroke-linecap="round" stroke-linejoin="round"/>'
    )
    return (
        f'<path d="M335 230 C 400 250 395 330 330 345" fill="none" stroke="#27313d" stroke-width="12" stroke-linecap="round"/>'
        f'<rect x="250" y="320" width="120" height="60" rx="16" fill="#27313d"/>'
        f'<rect x="60" y="70" width="280" height="280" rx="40" fill="#fff"/>'
        f'<rect x="92" y="102" width="216" height="145" rx="16" fill="#e3f1ec"/>' + pantalla +
        f'<circle cx="200" cy="295" r="28" fill="{c}"/><circle cx="125" cy="295" r="14" fill="#cfd8df"/><circle cx="275" cy="295" r="14" fill="#cfd8df"/>'
    )


HEART = "M200 345 C 80 265 35 195 65 130 C 95 65 172 68 200 122 C 228 68 305 65 335 130 C 365 195 320 265 200 345 Z"


def corazon_ecg(c):
    return (
        f'<path d="{HEART}" fill="#fff"/>'
        f'<polyline points="40,215 135,215 160,170 188,270 218,130 245,215 360,215" fill="none" stroke="{c}" stroke-width="14" stroke-linejoin="round" stroke-linecap="round"/>'
        f'<circle cx="320" cy="85" r="56" fill="#ffd23f"/><text x="320" y="103" font-size="48" font-weight="900" fill="{INK}" text-anchor="middle">112</text>'
    )


def lupa(x, y, r, color="#27313d"):
    return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="rgba(255,255,255,.35)" stroke="{color}" stroke-width="16"/>'
            f'<line x1="{x + r * .72}" y1="{y + r * .72}" x2="{x + r * 1.5}" y2="{y + r * 1.5}" stroke="{color}" stroke-width="24" stroke-linecap="round"/>')


def analisis(c):
    filas = [("Total", 150, "#9aa7b3"), ("LDL", 190, c), ("HDL", 110, "#2e9e6a"), ("TG", 140, "#e6b422")]
    s = '<rect x="80" y="40" width="240" height="320" rx="20" fill="#fff"/><rect x="80" y="40" width="240" height="56" rx="20" fill="#27313d"/><rect x="80" y="76" width="240" height="20" fill="#27313d"/>'
    s += '<text x="200" y="78" font-size="24" font-weight="800" fill="#fff" text-anchor="middle">ANÁLISIS</text>'
    for i, (n, w, col) in enumerate(filas):
        y = 140 + i * 52
        s += f'<text x="102" y="{y}" font-size="22" font-weight="800" fill="{INK}">{n}</text>'
        s += f'<rect x="172" y="{y - 18}" width="{w * .6:.0f}" height="20" rx="10" fill="{col}"/>'
    return s + lupa(285, 290, 52)


def arteria(c):
    return (
        '<defs><clipPath id="lum"><circle cx="200" cy="200" r="105"/></clipPath></defs>'
        '<circle cx="200" cy="200" r="160" fill="#fbd5cf"/><circle cx="200" cy="200" r="130" fill="#f4a59a"/>'
        '<circle cx="200" cy="200" r="105" fill="#b71c1c"/>'
        '<g clip-path="url(#lum)"><ellipse cx="150" cy="140" rx="120" ry="78" fill="#ffd23f"/>'
        '<circle cx="120" cy="120" r="12" fill="#ffe680"/><circle cx="170" cy="105" r="9" fill="#ffe680"/><circle cx="95" cy="165" r="8" fill="#ffe680"/></g>'
        '<ellipse cx="235" cy="250" rx="26" ry="16" fill="#e53935"/><ellipse cx="275" cy="210" rx="22" ry="14" fill="#e53935"/>'
        f'<rect x="250" y="30" width="130" height="58" rx="29" fill="#fff"/><text x="315" y="70" font-size="32" font-weight="900" fill="{c}" text-anchor="middle">LDL</text>'
    )


def hdl_flecha(c):
    return (
        '<circle cx="200" cy="215" r="160" fill="#fbd5cf"/><circle cx="200" cy="215" r="130" fill="#f4a59a"/>'
        '<circle cx="200" cy="215" r="105" fill="#b71c1c"/>'
        '<ellipse cx="160" cy="250" rx="26" ry="16" fill="#e53935"/><ellipse cx="245" cy="270" rx="22" ry="14" fill="#e53935"/>'
        '<ellipse cx="230" cy="175" rx="20" ry="13" fill="#e53935"/>'
        '<path d="M200 300 L200 150" stroke="#fff" stroke-width="26" stroke-linecap="round"/>'
        '<path d="M150 185 L200 125 L250 185" fill="none" stroke="#fff" stroke-width="26" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<rect x="250" y="20" width="130" height="58" rx="29" fill="#fff"/><text x="315" y="60" font-size="32" font-weight="900" fill="{c}" text-anchor="middle">HDL</text>'
    )


def bajar(c):
    return (
        '<rect x="50" y="60" width="300" height="230" rx="24" fill="#fff"/>'
        '<line x1="85" y1="255" x2="320" y2="255" stroke="#cfd8df" stroke-width="6"/>'
        f'<polyline points="90,100 160,130 210,170 260,200 300,235" fill="none" stroke="{c}" stroke-width="16" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="M282 250 L318 245 L305 212 Z" fill="{c}"/>'
        '<path d="M120 380 C 70 340 80 290 150 280 C 160 330 150 360 120 380 Z" fill="#2e9e6a"/>'
        '<path d="M190 385 C 180 330 220 300 275 310 C 265 350 240 380 190 385 Z" fill="#43b97f"/>'
        '<path d="M140 380 L135 300" stroke="#1d7a4e" stroke-width="5"/>'
    )


def gota_grasa(c):
    return (
        '<path d="M200 30 C 200 30 80 175 80 255 A120 120 0 0 0 320 255 C 320 175 200 30 200 30 Z" fill="#d32f2f"/>'
        '<path d="M140 220 C 135 190 150 165 165 150" fill="none" stroke="#ef6b6b" stroke-width="12" stroke-linecap="round"/>'
        '<circle cx="230" cy="245" r="38" fill="#ffd23f"/><circle cx="160" cy="290" r="26" fill="#ffd23f"/>'
        '<circle cx="250" cy="320" r="18" fill="#ffd23f"/><circle cx="195" cy="200" r="14" fill="#ffd23f"/>'
        '<circle cx="220" cy="232" r="10" fill="#fff3b0"/>'
    )


def glucometro(c, valor):
    return (
        '<rect x="180" y="10" width="40" height="80" rx="6" fill="#f2f2f2"/><rect x="180" y="10" width="40" height="22" rx="6" fill="#e0b84a"/>'
        '<path d="M300 40 C 300 40 268 80 268 102 A32 32 0 0 0 332 102 C 332 80 300 40 300 40 Z" fill="#d32f2f"/>'
        '<rect x="105" y="70" width="190" height="300" rx="40" fill="#fff"/>'
        '<rect x="130" y="100" width="140" height="130" rx="16" fill="#dcebfb"/>'
        f'<text x="200" y="180" font-size="62" font-weight="900" fill="{INK}" text-anchor="middle">{valor}</text>'
        '<text x="200" y="212" font-size="22" font-weight="700" fill="#4b5a6a" text-anchor="middle">mg/dL</text>'
        f'<circle cx="200" cy="290" r="30" fill="{c}"/><circle cx="145" cy="290" r="14" fill="#cfd8df"/><circle cx="255" cy="290" r="14" fill="#cfd8df"/>'
    )


def cubo(x, y, rot):
    return (f'<g transform="rotate({rot} {x} {y})"><rect x="{x - 30}" y="{y - 30}" width="60" height="60" rx="8" fill="#fff" stroke="#d6dde5" stroke-width="4"/>'
            f'<circle cx="{x - 10}" cy="{y - 8}" r="4" fill="#d6dde5"/><circle cx="{x + 10}" cy="{y + 8}" r="4" fill="#d6dde5"/></g>')


def hematie(c):
    return (
        '<ellipse cx="200" cy="200" rx="140" ry="105" fill="#d32f2f"/><ellipse cx="200" cy="200" rx="80" ry="52" fill="#a91f1f"/>'
        + cubo(85, 110, -15) + cubo(315, 120, 12) + cubo(300, 300, -8) + cubo(105, 295, 20) +
        f'<rect x="125" y="330" width="150" height="56" rx="28" fill="#fff"/><text x="200" y="369" font-size="30" font-weight="900" fill="{c}" text-anchor="middle">HbA1c</text>'
    )


def luna(x, y, r, fondo=None):
    m = f"luna{x}{y}"
    return (f'<defs><mask id="{m}"><rect width="400" height="400" fill="#fff"/>'
            f'<circle cx="{x + r * .45}" cy="{y - r * .3}" r="{r * .85}" fill="#000"/></mask></defs>'
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="#ffd23f" mask="url(#{m})"/>')


def cama(c, fondo):
    return (
        luna(310, 80, 50, fondo) +
        '<text x="200" y="120" font-size="44" font-weight="900" fill="#fff">Z</text><text x="235" y="80" font-size="32" font-weight="900" fill="#fff">z</text><text x="262" y="50" font-size="24" font-weight="900" fill="#fff">z</text>'
        '<rect x="30" y="200" width="22" height="170" rx="8" fill="#27313d"/><rect x="348" y="260" width="22" height="110" rx="8" fill="#27313d"/>'
        '<rect x="40" y="290" width="320" height="40" rx="10" fill="#27313d"/>'
        '<ellipse cx="110" cy="250" rx="62" ry="32" fill="#fff"/><circle cx="120" cy="220" r="40" fill="#f2c9a5"/>'
        '<path d="M88 205 C 100 175 150 175 158 205 Z" fill="#5a3b2e"/>'
        '<rect x="150" y="225" width="210" height="72" rx="24" fill="#8fd3ff"/>'
        '<path d="M100 225 q8 6 16 0" fill="none" stroke="#5a3b2e" stroke-width="4" stroke-linecap="round"/>'
    )


def reloj_luna(c, fondo, texto):
    return (
        '<circle cx="190" cy="200" r="135" fill="#fff"/><circle cx="190" cy="200" r="118" fill="none" stroke="#e3e7ee" stroke-width="6"/>'
        + "".join(f'<rect x="186" y="92" width="8" height="22" rx="4" fill="#9aa7b3" transform="rotate({a} 190 200)"/>' for a in range(0, 360, 30)) +
        f'<line x1="190" y1="200" x2="190" y2="125" stroke="{INK}" stroke-width="12" stroke-linecap="round"/>'
        f'<line x1="190" y1="200" x2="245" y2="230" stroke="{c}" stroke-width="10" stroke-linecap="round"/><circle cx="190" cy="200" r="12" fill="{INK}"/>'
        + luna(320, 70, 52, fondo) +
        f'<rect x="105" y="330" width="170" height="58" rx="29" fill="#ffd23f"/><text x="190" y="370" font-size="32" font-weight="900" fill="{INK}" text-anchor="middle">{texto}</text>'
    )


def pie(x, y, rot):
    return (f'<g transform="rotate({rot} {x} {y})"><ellipse cx="{x}" cy="{y}" rx="30" ry="48" fill="#fff"/>'
            f'<ellipse cx="{x}" cy="{y + 62}" rx="22" ry="22" fill="#fff"/>'
            + "".join(f'<circle cx="{x - 24 + i * 12}" cy="{y - 58 + abs(i - 1) * 4}" r="{8 - i}" fill="#fff"/>' for i in range(5)) + "</g>")


def huellas(c, texto):
    return (pie(130, 290, -12) + pie(230, 200, 10) + pie(140, 110, -12) + pie(290, 60, 10) +
            f'<rect x="170" y="320" width="215" height="62" rx="31" fill="#ffd23f"/><text x="277" y="362" font-size="32" font-weight="900" fill="{INK}" text-anchor="middle">{texto}</text>')


def magnesio(c):
    return (
        '<rect x="90" y="70" width="220" height="220" rx="28" fill="#fff"/>'
        f'<text x="115" y="115" font-size="30" font-weight="800" fill="#6b7785">12</text>'
        f'<text x="200" y="225" font-size="110" font-weight="900" fill="{c}" text-anchor="middle">Mg</text>'
        f'<text x="200" y="270" font-size="26" font-weight="700" fill="{INK}" text-anchor="middle">Magnesio</text>'
        '<ellipse cx="70" cy="330" rx="34" ry="22" fill="#b5713c" transform="rotate(-25 70 330)"/>'
        '<ellipse cx="135" cy="355" rx="34" ry="22" fill="#9c5e2f" transform="rotate(15 135 355)"/>'
        '<path d="M240 380 C 230 320 280 290 360 300 C 350 350 300 385 240 380 Z" fill="#2e9e6a"/>'
        '<path d="M245 375 C 280 345 315 325 352 305" fill="none" stroke="#1d7a4e" stroke-width="5"/>'
        '<path d="M330 70 l18 -40 l18 40 Z" fill="#ffd23f" transform="rotate(20 348 50)"/>'
    )


def salero(c, texto):
    granos = "".join(f'<rect x="{x}" y="{y}" width="9" height="9" rx="2" fill="#fff" transform="rotate({r} {x} {y})"/>'
                     for x, y, r in [(70, 300, 20), (95, 335, -15), (60, 350, 40), (120, 365, 10), (85, 380, -30)])
    return (
        '<path d="M150 60 h100 l20 60 h-140 Z" fill="#cfd8df"/>'
        '<circle cx="180" cy="85" r="6" fill="#27313d"/><circle cx="200" cy="80" r="6" fill="#27313d"/><circle cx="220" cy="85" r="6" fill="#27313d"/>'
        '<path d="M130 120 h140 l25 230 a20 20 0 0 1 -20 22 h-150 a20 20 0 0 1 -20 -22 Z" fill="#fff"/>'
        f'<rect x="140" y="215" width="120" height="70" rx="14" fill="{c}"/>'
        f'<text x="200" y="265" font-size="44" font-weight="900" fill="#fff" text-anchor="middle">{texto}</text>'
        + granos +
        '<circle cx="325" cy="300" r="44" fill="#ffd23f"/><path d="M300 300 h50" stroke="#27313d" stroke-width="10" stroke-linecap="round"/>'
    )


def llave_celula(c):
    """Célula con cerradura y una llave (insulina) que no entra bien."""
    return (
        '<circle cx="210" cy="215" r="150" fill="#fff"/>'
        '<circle cx="210" cy="215" r="150" fill="none" stroke="#dcebfb" stroke-width="18"/>'
        '<circle cx="250" cy="170" r="16" fill="#ffd23f"/><circle cx="160" cy="290" r="12" fill="#ffd23f"/><circle cx="280" cy="290" r="10" fill="#ffd23f"/>'
        '<circle cx="210" cy="205" r="34" fill="#27313d"/><path d="M196 225 L224 225 L234 285 L186 285 Z" fill="#27313d"/>'
        f'<g transform="rotate(-28 95 330)"><circle cx="60" cy="330" r="38" fill="{c}"/><circle cx="60" cy="330" r="14" fill="#fff"/>'
        f'<rect x="92" y="320" width="120" height="20" rx="6" fill="{c}"/><rect x="170" y="340" width="14" height="24" fill="{c}"/><rect x="194" y="340" width="14" height="32" fill="{c}"/></g>'
        '<path d="M300 70 l26 26 M326 70 l-26 26" stroke="#d32f2f" stroke-width="12" stroke-linecap="round"/>'
    )


def higado(c):
    """Hígado en plano con gotas de grasa y una lupa."""
    return (
        '<path d="M40 190 C 40 120 120 90 210 95 C 300 100 360 110 370 150 C 378 185 330 215 280 250 C 230 290 170 330 120 320 C 70 310 40 260 40 190 Z" fill="#b5523b"/>'
        '<path d="M70 175 C 90 140 140 125 190 125" fill="none" stroke="#d27a62" stroke-width="12" stroke-linecap="round"/>'
        '<path d="M250 110 C 245 160 235 200 215 240" fill="none" stroke="#8f3d2b" stroke-width="6" stroke-linecap="round"/>'
        '<circle cx="120" cy="230" r="26" fill="#ffd23f"/><circle cx="185" cy="270" r="18" fill="#ffd23f"/>'
        '<circle cx="300" cy="165" r="20" fill="#ffd23f"/><circle cx="165" cy="190" r="13" fill="#ffd23f"/><circle cx="112" cy="222" r="8" fill="#fff3b0"/>'
        + lupa(300, 300, 52)
    )


def lista_criterios(c):
    """Ficha con 5 criterios, 3 marcados, y una cinta métrica."""
    s = '<rect x="70" y="40" width="260" height="320" rx="22" fill="#fff"/>'
    for i in range(5):
        y = 82 + i * 58
        if i < 3:
            s += f'<circle cx="112" cy="{y}" r="20" fill="{c}"/><path d="M102 {y} l7 8 l14 -16" stroke="#fff" stroke-width="6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
        else:
            s += f'<circle cx="112" cy="{y}" r="18" fill="none" stroke="#c5ced8" stroke-width="5"/>'
        s += f'<rect x="146" y="{y - 9}" width="{150 - (i % 2) * 40}" height="18" rx="9" fill="#dfe6ee"/>'
    s += '<g transform="rotate(-18 300 330)"><rect x="200" y="305" width="190" height="46" rx="8" fill="#ffd23f"/>'
    for k in range(9):
        x = 214 + k * 20
        s += f'<line x1="{x}" y1="305" x2="{x}" y2="{325 if k % 2 else 333}" stroke="#27313d" stroke-width="4"/>'
    return s + '</g>'


def tubo_cristales(c):
    """Tubo de análisis con cristales de ácido úrico (agujas) y lupa."""
    s = '<rect x="120" y="30" width="110" height="40" rx="10" fill="#27313d"/>'
    s += '<path d="M130 70 L220 70 L220 300 A45 45 0 0 1 130 300 Z" fill="#fff"/>'
    s += '<path d="M130 160 L220 160 L220 300 A45 45 0 0 1 130 300 Z" fill="#d32f2f"/>'
    s += '<text x="175" y="125" font-size="26" font-weight="800" fill="#27313d" text-anchor="middle">U</text>'
    agujas = [(235, 120, 275, 100), (240, 150, 300, 140), (235, 175, 285, 190), (260, 115, 290, 85)]
    for x1, y1, x2, y2 in agujas:
        s += f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#fff3b0" stroke-width="9" stroke-linecap="round"/>'
    return s + lupa(268, 140, 58)


def pie_gota(c):
    """Pie de frente con el dedo gordo inflamado (rojo) y destellos de dolor."""
    s = '<ellipse cx="200" cy="255" rx="95" ry="120" fill="#fff"/>'
    s += '<rect x="105" y="250" width="190" height="130" rx="40" fill="#fff"/>'
    dedos = [(128, 128, 34), (178, 112, 20), (214, 116, 17), (246, 128, 15), (274, 146, 13)]
    for i, (x, y, r) in enumerate(dedos):
        s += f'<circle cx="{x}" cy="{y}" r="{r}" fill="{"#e53935" if i == 0 else "#fff"}"/>'
    s += '<circle cx="128" cy="128" r="50" fill="none" stroke="#ffd23f" stroke-width="6" stroke-dasharray="12 10"/>'
    for x1, y1, x2, y2 in [(60, 70, 85, 92), (128, 30, 128, 62), (40, 140, 72, 135), (190, 50, 172, 76)]:
        s += f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#ffd23f" stroke-width="8" stroke-linecap="round"/>'
    return s


def reloj_pulso(c, valor):
    return (
        '<rect x="135" y="0" width="130" height="110" rx="20" fill="#27313d"/><rect x="135" y="290" width="130" height="110" rx="20" fill="#27313d"/>'
        '<rect x="85" y="75" width="230" height="250" rx="56" fill="#fff"/>'
        '<rect x="110" y="100" width="180" height="200" rx="40" fill="#fde8e9"/>'
        f'<path d="M200 168 C 176 150 158 140 166 124 C 174 110 192 112 200 126 C 208 112 226 110 234 124 C 242 140 224 150 200 168 Z" fill="{c}"/>'
        f'<text x="200" y="238" font-size="50" font-weight="900" fill="{INK}" text-anchor="middle">{valor}</text>'
        '<text x="200" y="272" font-size="24" font-weight="700" fill="#4b5a6a" text-anchor="middle">lpm</text>'
        '<rect x="315" y="170" width="16" height="50" rx="6" fill="#cfd8df"/>'
    )


def plato(c):
    return (
        '<circle cx="200" cy="200" r="150" fill="#fff"/>'
        '<circle cx="200" cy="200" r="118" fill="none" stroke="#e3e9ee" stroke-width="6"/>'
        '<path d="M200 200 L200 90 A110 110 0 0 1 310 200 Z" fill="#2e9e6a"/>'
        '<path d="M200 200 L310 200 A110 110 0 0 1 200 310 Z" fill="#e2545b"/>'
        '<path d="M200 200 L200 310 A110 110 0 0 1 90 200 Z" fill="#e8b04a"/>'
        '<path d="M200 200 L90 200 A110 110 0 0 1 200 90 Z" fill="#cfe3f5"/>'
        '<path d="M200 90 V310 M90 200 H310" stroke="#fff" stroke-width="6"/>'
        '<path d="M232 130 c10 -22 34 -26 48 -14" fill="none" stroke="#1d7a4e" stroke-width="7" stroke-linecap="round"/>'
        '<circle cx="250" cy="248" r="16" fill="#c8323a"/><circle cx="270" cy="270" r="12" fill="#c8323a"/>'
        '<rect x="125" y="230" width="44" height="16" rx="8" fill="#b5713c"/><rect x="140" y="258" width="40" height="14" rx="7" fill="#b5713c"/>'
        '<path d="M130 160 q20 -30 45 -10" fill="none" stroke="#1c64c4" stroke-width="7" stroke-linecap="round"/>'
        '<rect x="22" y="110" width="14" height="190" rx="7" fill="#cfd8df"/>'
        '<rect x="364" y="110" width="14" height="190" rx="7" fill="#cfd8df"/>'
        f'<path d="M335 60 l14 28 l30 4 l-22 21 l6 30 l-28 -15 l-28 15 l6 -30 l-22 -21 l30 -4 Z" fill="#ffd23f"/>'
    )


def plato_diabetes(c):
    """Método del plato: mitad verdura, un cuarto proteína y un cuarto hidratos."""
    return (
        '<circle cx="200" cy="200" r="150" fill="#fff"/>'
        '<circle cx="200" cy="200" r="122" fill="none" stroke="#e3e9ee" stroke-width="6"/>'
        '<path d="M200 90 A110 110 0 0 0 200 310 Z" fill="#2e9e6a"/>'
        '<path d="M200 200 L200 90 A110 110 0 0 1 310 200 Z" fill="#e2545b"/>'
        '<path d="M200 200 L310 200 A110 110 0 0 1 200 310 Z" fill="#e8b04a"/>'
        '<path d="M200 90 V310 M200 200 H310" stroke="#fff" stroke-width="6"/>'
        '<text x="148" y="215" font-size="46" font-weight="800" fill="#fff" text-anchor="middle">½</text>'
        '<text x="248" y="170" font-size="36" font-weight="800" fill="#fff" text-anchor="middle">¼</text>'
        '<text x="248" y="256" font-size="36" font-weight="800" fill="#fff" text-anchor="middle">¼</text>'
        '<rect x="22" y="110" width="14" height="190" rx="7" fill="#cfd8df"/>'
        '<rect x="364" y="110" width="14" height="190" rx="7" fill="#cfd8df"/>'
    )


def potasio(c):
    return (
        '<rect x="70" y="60" width="170" height="170" rx="26" fill="#fff"/>'
        '<text x="92" y="100" font-size="26" font-weight="800" fill="#6b7785">19</text>'
        f'<text x="155" y="190" font-size="96" font-weight="900" fill="{c}" text-anchor="middle">K</text>'
        f'<text x="155" y="220" font-size="20" font-weight="700" fill="{INK}" text-anchor="middle">Potasio</text>'
        '<path d="M150 330 C 210 360 300 330 345 250 C 352 236 340 228 330 238 C 290 300 220 320 160 305 C 140 300 135 322 150 330 Z" fill="#ffd23f"/>'
        '<path d="M330 238 l14 -22" stroke="#8a6d1a" stroke-width="9" stroke-linecap="round"/>'
        '<path d="M175 312 C 235 320 290 295 325 250" fill="none" stroke="#e8b04a" stroke-width="5"/>'
        '<ellipse cx="300" cy="120" rx="58" ry="40" fill="#b5713c"/>'
        '<ellipse cx="300" cy="112" rx="46" ry="26" fill="#9c5e2f"/>'
        '<circle cx="282" cy="108" r="7" fill="#e8b04a"/><circle cx="302" cy="102" r="7" fill="#e8b04a"/><circle cx="318" cy="112" r="7" fill="#e8b04a"/><circle cx="292" cy="120" r="7" fill="#e8b04a"/>'
        '<circle cx="95" cy="320" r="34" fill="#c8323a"/><path d="M95 286 q6 -14 18 -16" fill="none" stroke="#1d7a4e" stroke-width="6" stroke-linecap="round"/>'
    )


def copa_tension(c):
    return (
        '<path d="M70 70 h120 c0 70 -20 120 -60 128 c-40 -8 -60 -58 -60 -128 Z" fill="#fff"/>'
        '<path d="M76 120 h108 c-6 40 -24 66 -54 72 c-30 -6 -48 -32 -54 -72 Z" fill="#8e1b2c"/>'
        '<rect x="124" y="196" width="12" height="90" fill="#fff"/>'
        '<ellipse cx="130" cy="292" rx="52" ry="12" fill="#fff"/>'
        '<rect x="215" y="150" width="105" height="160" rx="14" fill="#ffd23f"/>'
        '<path d="M320 185 h22 a22 22 0 0 1 22 22 v46 a22 22 0 0 1 -22 22 h-22" fill="none" stroke="#fff" stroke-width="14"/>'
        '<path d="M208 150 c0 -30 30 -36 44 -26 c10 -18 44 -18 52 4 c20 -4 30 14 22 26 Z" fill="#fff"/>'
        '<rect x="215" y="300" width="105" height="12" rx="6" fill="#fff"/>'
        '<circle cx="245" cy="215" r="5" fill="#fff8d6"/><circle cx="285" cy="245" r="6" fill="#fff8d6"/><circle cx="260" cy="270" r="4" fill="#fff8d6"/>'
        '<circle cx="120" cy="350" r="34" fill="#fff"/>'
        f'<path d="M120 350 l18 -20" stroke="{c}" stroke-width="7" stroke-linecap="round"/><circle cx="120" cy="350" r="6" fill="{INK}"/>'
        '<path d="M190 345 l18 -26 l18 26 Z" fill="#c8323a"/><path d="M208 370 v-36" stroke="#c8323a" stroke-width="10" stroke-linecap="round"/>'
    )


def taza_cafe(c):
    return (
        '<path d="M150 70 c-20 20 20 34 0 58" fill="none" stroke="#fff" stroke-width="8" stroke-linecap="round" opacity=".8"/>'
        '<path d="M195 60 c-20 22 20 36 0 64" fill="none" stroke="#fff" stroke-width="8" stroke-linecap="round" opacity=".8"/>'
        '<path d="M240 70 c-20 20 20 34 0 58" fill="none" stroke="#fff" stroke-width="8" stroke-linecap="round" opacity=".8"/>'
        '<path d="M95 150 h200 v90 c0 50 -40 80 -100 80 c-60 0 -100 -30 -100 -80 Z" fill="#fff"/>'
        '<path d="M295 172 h18 a30 30 0 0 1 0 60 h-22" fill="none" stroke="#fff" stroke-width="16"/>'
        '<ellipse cx="195" cy="150" rx="100" ry="16" fill="#6b3e1f"/>'
        '<ellipse cx="195" cy="335" rx="135" ry="16" fill="#fff"/>'
        f'<rect x="270" y="268" width="90" height="62" rx="10" fill="{INK}"/>'
        '<text x="315" y="295" font-size="18" font-weight="800" fill="#ffd23f" text-anchor="middle">mmHg</text>'
        '<path d="M288 318 l14 -10 l12 6 l16 -16 l14 8" fill="none" stroke="#7ee0a6" stroke-width="4" stroke-linecap="round"/>'
        f'<circle cx="160" cy="235" r="20" fill="{c}" opacity=".25"/>'
    )


def piernas_cama(c, fondo):
    """Cama con la manta y dos piernas que se mueven (líneas de movimiento)."""
    ondas = "".join(
        f'<path d="M{x} {y} q10 -12 20 0 q10 12 20 0" fill="none" stroke="#ffd23f" stroke-width="6" stroke-linecap="round"/>'
        for x, y in ((300, 150), (318, 120), (300, 90)))
    return (
        luna(95, 85, 46, fondo) +
        '<rect x="30" y="200" width="22" height="170" rx="8" fill="#27313d"/>'
        '<rect x="40" y="300" width="300" height="40" rx="10" fill="#27313d"/>'
        '<ellipse cx="105" cy="262" rx="58" ry="30" fill="#fff"/><circle cx="112" cy="232" r="36" fill="#f2c9a5"/>'
        '<path d="M82 218 C 94 190 140 190 148 218 Z" fill="#5a3b2e"/>'
        '<rect x="140" y="240" width="150" height="66" rx="24" fill="#8fd3ff"/>'
        # piernas que salen de la manta, una estirada y otra doblada hacia arriba
        '<path d="M282 262 L340 250" stroke="#f2c9a5" stroke-width="26" stroke-linecap="round"/>'
        '<path d="M282 286 L330 296" stroke="#f2c9a5" stroke-width="26" stroke-linecap="round"/>'
        '<ellipse cx="352" cy="240" rx="12" ry="20" fill="#f2c9a5" transform="rotate(-20 352 240)"/>'
        '<ellipse cx="345" cy="300" rx="12" ry="20" fill="#f2c9a5" transform="rotate(20 345 300)"/>'
        + ondas +
        f'<path d="M260 205 l18 -18 M372 270 l18 -6 M366 330 l16 10" stroke="#fff" stroke-width="6" stroke-linecap="round"/>'
    )


def mantequilla_huevo(c):
    """Mantequilla, huevo frito y flecha de LDL que sube."""
    return (
        '<ellipse cx="200" cy="330" rx="160" ry="22" fill="#fff" opacity=".9"/>'
        '<path d="M60 250 l30 -40 h150 l-30 40 Z" fill="#fff3b0"/>'
        '<rect x="60" y="250" width="150" height="70" rx="6" fill="#ffd23f"/>'
        '<path d="M210 250 l30 -40 v70 l-30 40 Z" fill="#e8b04a"/>'
        '<path d="M105 230 h60" stroke="#fff" stroke-width="6" stroke-linecap="round" opacity=".7"/>'
        '<path d="M262 200 c-30 -10 -40 30 -20 50 c-10 30 30 50 55 35 c30 15 60 -10 50 -40 c25 -20 5 -60 -25 -50 c-15 -25 -50 -20 -60 5 Z" fill="#fff"/>'
        '<circle cx="290" cy="235" r="26" fill="#f2a52b"/><circle cx="282" cy="227" r="7" fill="#ffd37a"/>'
        f'<rect x="250" y="60" width="120" height="72" rx="14" fill="{INK}"/>'
        '<text x="292" y="108" font-size="30" font-weight="900" fill="#ffd23f" text-anchor="middle">LDL</text>'
        '<path d="M345 118 v-40 M332 92 l13 -14 l13 14" fill="none" stroke="#ff6b6b" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def dibujo_svg(spec, c, fondo):
    nombre, *args = spec
    if nombre == "tensiometro":
        inner = tensiometro(c, *args)
    elif nombre == "tensiometro_ok":
        inner = tensiometro(c, ok=True)
    elif nombre in ("cama", "reloj_luna", "piernas_cama"):
        inner = globals()[nombre](c, fondo, *args)
    else:
        inner = globals()[nombre](c, *args)
    return f'<svg viewBox="0 0 400 400" width="430" height="430" font-family="Segoe UI, Arial, sans-serif">{inner}</svg>'


def pagina(p):
    nombre_tema, c, c2 = TEMAS[p["tema"]]
    t = p["titular"]
    size = 72 if len(t) <= 26 else 64 if len(t) <= 34 else 56
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:1200px;height:630px;overflow:hidden}}
body{{font-family:'Segoe UI',Arial,sans-serif;background:linear-gradient(135deg,{c} 0%,{c2} 100%);color:#fff;position:relative}}
.txt{{position:absolute;left:64px;top:56px;width:600px;height:518px;display:flex;flex-direction:column}}
.chip{{align-self:flex-start;background:rgba(255,255,255,.2);border:2px solid rgba(255,255,255,.55);border-radius:40px;padding:8px 22px;font-size:24px;font-weight:700;letter-spacing:.5px;text-transform:uppercase}}
h1{{font-family:'Segoe UI Black','Segoe UI',Arial,sans-serif;font-weight:900;font-size:{size}px;line-height:1.06;margin-top:34px;text-shadow:0 3px 0 rgba(0,0,0,.12)}}
p{{font-size:30px;line-height:1.3;margin-top:22px;font-weight:600;color:rgba(255,255,255,.93)}}
.marca{{margin-top:auto;display:flex;align-items:center;gap:14px;font-size:28px;font-weight:800}}
.cta{{background:#fff;color:{c};border-radius:12px;padding:10px 20px;font-size:26px;font-weight:800}}
.ilu{{position:absolute;right:40px;top:50%;transform:translateY(-50%);width:480px;height:480px;border-radius:50%;background:rgba(255,255,255,.14);display:flex;align-items:center;justify-content:center}}
</style></head><body>
<div class="ilu">{dibujo_svg(p["dibujo"], c, "transparent")}</div>
<div class="txt"><span class="chip">{escape(nombre_tema)}</span><h1>{escape(t)}</h1><p>{escape(p["sub"])}</p>
<div class="marca"><span class="cta">Lee la guía &rarr;</span><span>cuerpobajolalupa.es</span></div></div>
</body></html>"""


def navegador():
    for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              shutil.which("google-chrome") or "", shutil.which("chromium") or "", shutil.which("chromium-browser") or ""):
        if p and Path(p).exists():
            return p
    return None


def main(solo=None):
    OUT.mkdir(parents=True, exist_ok=True)
    nav = navegador()
    if not nav:
        print("AVISO: no hay Chrome/Edge/Chromium; no se generan imágenes (la guía usará la imagen genérica).")
        return
    tmp = Path(tempfile.mkdtemp())
    for slug, p in PORTADAS.items():
        if solo and slug not in solo:
            continue
        html_ = pagina(p)
        f = tmp / f"{slug}.html"
        f.write_text(html_, encoding="utf-8")
        png = OUT / f"{slug}.png"
        subprocess.run([nav, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                        f"--user-data-dir={tmp / 'perfil'}", "--window-size=1200,630",
                        f"--screenshot={png}", f.as_uri()], check=True, capture_output=True, timeout=60)
        print("imagen", png.relative_to(ROOT))
    faltan = [g.stem for g in (ROOT / "guias").glob("*.html") if g.stem != "index" and g.stem not in PORTADAS]
    if faltan:
        print("AVISO: guías sin imagen propia en tools/portadas.py:", ", ".join(faltan))


if __name__ == "__main__":
    main(sys.argv[1:] or None)
