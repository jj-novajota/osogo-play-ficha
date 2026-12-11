#!/usr/bin/env python3
"""Validador de solo lectura de la ficha de Google Play de OsoGo.

No modifica ningún fichero. Comprueba:
  1. Límites de caracteres de nombre, descripción corta y completa (es-ES y en-US).
  2. Medidas, formato y peso de icono, gráfico de funciones y capturas.
  3. Coherencia entre ficha-play.md y respuestas-play-console.md
     (avisos, no errores: decidir qué es cierto le toca a una persona).

Uso:  python3 scripts/validar_ficha.py [carpeta] [--json] [--estricto]
Sale con código 1 si hay ERRORES; los AVISOS no cambian el código de salida
salvo con --estricto. Con --json imprime el informe en JSON.
Pillow es opcional: si falta, se leen a mano las cabeceras PNG y JPEG.
"""
from __future__ import annotations

import argparse
import json
import re
import struct
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

# Límites de Google Play (fuentes en MEJORAS-20261211.md).
# nombre 30 y corta 80: verificados en la ayuda de Play el 10/12/2026.
# completa 4000: límite habitual de Play Console, NO confirmado en esas páginas.
LIMITES = {"nombre": 30, "corta": 80, "completa": 4000}

# Etiquetas de cada campo en ficha-play.md, por idioma.
ETIQUETAS = {
    "es-ES": {"nombre": "Nombre", "corta": "Descripción corta", "completa": "Descripción completa"},
    "en-US": {"nombre": "Title", "corta": "Short description", "completa": "Full description"},
}

# Política de metadatos de Play: el nombre no puede indicar ranking, precio ni
# promoción. Ejemplos de la ayuda: #1, Best, Top, New, Free, Discount, Sale,
# Popular, Million Downloads. Lista orientativa: genera AVISO, no error.
PALABRAS_VETADAS_TITULO = [
    "gratis", "free", "mejor", "best", "#1", "top", "nuevo", "new", "oferta",
    "sale", "descuento", "discount", "millones", "million", "popular",
]

# Emojis y símbolos gráficos (★, ✓, ♥, ☀...): bloques U+1F300-1FAFF y U+2600-27BF.
EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000027BF]")

# Estilo en nombre y descripción corta. La ayuda de Play («Metadata») prohíbe
# emojis y mayúsculas sostenidas en el nombre; aplicarlo también a la
# descripción corta y avisar de signos repetidos es recomendación no verificada.
PUNTUACION_REPETIDA_RE = re.compile(r"[!?¡¿]{2,}|\.{2,}|,{2,}")
MAYUSCULAS_RE = re.compile(r"\b[^\W\d_a-zà-ÿ]{3,}\b")  # 3+ letras: deja pasar IA, AI, 3D
# Palabras en mayúsculas que son el nombre del juego, no un grito.
SIGLAS_PERMITIDAS = {"OSO", "SOS"}


@dataclass
class Informe:
    """Resultado de la validación: errores (bloquean), avisos (no bloquean) y comprobaciones superadas."""

    errores: list[str] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)
    ok: list[str] = field(default_factory=list)

    def error(self, m: str) -> None:
        """Anota algo que incumple un requisito de Play."""
        self.errores.append(m)

    def aviso(self, m: str) -> None:
        """Anota algo que conviene revisar pero no impide publicar."""
        self.avisos.append(m)

    def bien(self, m: str) -> None:
        """Anota una comprobación superada."""
        self.ok.append(m)


# ---------------------------------------------------------------- textos
def leer_texto(ruta: Path) -> str:
    """Lee un .md en UTF-8 con saltos de línea normalizados a \\n y sin BOM.

    Así un fichero guardado en Windows (CRLF, BOM) da los mismos recuentos.
    """
    return ruta.read_text(encoding="utf-8-sig")


def extraer_secciones(md: str) -> dict[str, str]:
    """Devuelve {idioma: texto de la sección} para cada '## xx-YY'."""
    # Se corta en cualquier título '## ...' para que, p. ej., '## Declaraciones'
    # no se cuele dentro de la descripción completa del último idioma.
    partes = re.split(r"^## (.+?)\s*$", md, flags=re.MULTILINE)
    return {partes[i]: partes[i + 1] for i in range(1, len(partes) - 1, 2)}


def extraer_campos(seccion: str, etiquetas: dict[str, str]) -> dict[str, str | None]:
    """Devuelve {campo: texto} de una sección; None si el campo no aparece.

    Cada campo es una línea «**Etiqueta (≤N):** texto»; si tras la etiqueta no hay
    texto, el campo ocupa las líneas siguientes hasta la próxima etiqueta en negrita.
    """
    campos: dict[str, str | None] = {}
    for clave, etiqueta in etiquetas.items():
        # **Etiqueta (≤N):** texto   — el texto puede seguir en las líneas siguientes
        m = re.search(r"^\*\*" + re.escape(etiqueta) + r"[^*]*:\*\*[ \t]*(.*)$", seccion, flags=re.MULTILINE)
        if not m:
            campos[clave] = None
            continue
        en_linea = m.group(1).strip()
        if en_linea:
            campos[clave] = en_linea
        else:
            resto = seccion[m.end():]
            fin = re.search(r"^\*\*[^*]+:\*\*", resto, flags=re.MULTILINE)
            campos[clave] = (resto[: fin.start()] if fin else resto).strip("\n").rstrip()
    return campos


def validar_textos(carpeta: Path, inf: Informe) -> dict[str, dict[str, str | None]]:
    """Comprueba longitudes y estilo de los textos de cada idioma y devuelve los campos leídos."""
    ruta = carpeta / "ficha-play.md"
    if not ruta.exists():
        inf.error("No existe ficha-play.md")
        return {}
    secciones = extraer_secciones(leer_texto(ruta))
    todo: dict[str, dict[str, str | None]] = {}
    for idioma, etiquetas in ETIQUETAS.items():
        if idioma not in secciones:
            inf.error(f"[{idioma}] falta la sección '## {idioma}' en ficha-play.md")
            continue
        campos = extraer_campos(secciones[idioma], etiquetas)
        todo[idioma] = campos
        for clave, texto in campos.items():
            etiqueta = etiquetas[clave]
            if texto is None:
                inf.error(f"[{idioma}] falta el campo «{etiqueta}»")
                continue
            n, lim = len(texto), LIMITES[clave]
            if n > lim:
                inf.error(f"[{idioma}] «{etiqueta}»: {n} caracteres, límite {lim}")
            else:
                inf.bien(f"[{idioma}] «{etiqueta}»: {n}/{lim} caracteres")
            if EMOJI_RE.search(texto):
                inf.aviso(f"[{idioma}] «{etiqueta}» contiene emojis o símbolos ({''.join(EMOJI_RE.findall(texto))})")
            if "  " in texto.replace("\n", " ") and clave != "completa":
                inf.aviso(f"[{idioma}] «{etiqueta}» tiene espacios dobles")
            if texto != texto.strip():
                inf.aviso(f"[{idioma}] «{etiqueta}» empieza o acaba con espacios")
            if clave != "completa":
                if PUNTUACION_REPETIDA_RE.search(texto):
                    inf.aviso(f"[{idioma}] «{etiqueta}» repite signos de puntuación (!!, ??, ...)")
                gritos = [p for p in MAYUSCULAS_RE.findall(texto) if p not in SIGLAS_PERMITIDAS]
                if gritos:
                    inf.aviso(f"[{idioma}] «{etiqueta}» tiene palabras en mayúsculas: {', '.join(gritos)}")
        nombre = campos.get("nombre") or ""
        for palabra in PALABRAS_VETADAS_TITULO:
            if re.search(r"(?<!\w)" + re.escape(palabra) + r"(?!\w)", nombre, flags=re.IGNORECASE):
                inf.aviso(f"[{idioma}] el nombre contiene «{palabra}» (política de metadatos)")
    return todo


# ---------------------------------------------------------------- paridad es-ES / en-US
# Afirmaciones que deben aparecer en los dos idiomas o en ninguno.
# (Comprobación propia de este repositorio, no un requisito de Play.)
AFIRMACIONES = {
    "sin anuncios": (r"\bsin anuncios\b", r"\bno ads\b"),
    "sin compras": (r"\b(sin|no hay) compras\b", r"\bno (in-app )?purchases\b"),
    "sin cuenta": (r"\bsin cuenta\b", r"\bno account\b"),
    "sin conexión": (r"\bsin conexión\b", r"\boffline\b"),
}
VINETA_RE = re.compile(r"^\s*(?:•|-|\*)\s", flags=re.MULTILINE)


def _titulares(texto: str) -> int:
    """Cuenta las líneas escritas enteras en mayúsculas (los titulares de la descripción)."""
    return sum(1 for linea in texto.splitlines() if linea.strip() and linea.isupper())


def validar_paridad(campos: dict[str, dict[str, str | None]], inf: Informe) -> None:
    """Avisa si es-ES y en-US no cuentan lo mismo: números, viñetas, titulares y afirmaciones.

    Sirve para detectar que se cambió un idioma y se olvidó el otro
    (p. ej. «10 niveles» frente a «12 levels»). Solo genera AVISOS.
    """
    if not {"es-ES", "en-US"} <= campos.keys():
        return
    es, en = campos["es-ES"], campos["en-US"]
    avisos_antes = len(inf.avisos)
    for clave in ("corta", "completa"):
        a, b = es.get(clave) or "", en.get(clave) or ""
        if not (a and b):
            continue
        nombre = ETIQUETAS["es-ES"][clave]
        num_es, num_en = Counter(re.findall(r"\d+", a)), Counter(re.findall(r"\d+", b))
        if num_es != num_en:
            solo_es = sorted((num_es - num_en).elements(), key=int)
            solo_en = sorted((num_en - num_es).elements(), key=int)
            inf.aviso(
                f"Paridad «{nombre}»: los números no coinciden "
                f"(solo en es-ES: {', '.join(solo_es) or '—'}; solo en en-US: {', '.join(solo_en) or '—'})"
            )
        if clave == "completa":
            v_es, v_en = len(VINETA_RE.findall(a)), len(VINETA_RE.findall(b))
            if v_es != v_en:
                inf.aviso(f"Paridad «{nombre}»: {v_es} viñetas en es-ES y {v_en} en en-US")
            t_es, t_en = _titulares(a), _titulares(b)
            if t_es != t_en:
                inf.aviso(f"Paridad «{nombre}»: {t_es} titulares en mayúsculas en es-ES y {t_en} en en-US")
    texto_es = " ".join(filter(None, (es.get("corta"), es.get("completa"))))
    texto_en = " ".join(filter(None, (en.get("corta"), en.get("completa"))))
    for afirmacion, (re_es, re_en) in AFIRMACIONES.items():
        en_es = re.search(re_es, texto_es, flags=re.IGNORECASE) is not None
        en_en = re.search(re_en, texto_en, flags=re.IGNORECASE) is not None
        if en_es != en_en:
            falta = "en-US" if en_es else "es-ES"
            inf.aviso(f"Paridad: «{afirmacion}» aparece en un idioma pero no en {falta}")
    if len(inf.avisos) == avisos_antes:
        inf.bien("Paridad es-ES/en-US: mismos números, viñetas, titulares y afirmaciones")


# ---------------------------------------------------------------- imágenes
@dataclass
class InfoImagen:
    """Medidas, modo de color (RGB, RGBA, P, PA = paleta con transparencia...), formato y peso."""

    ancho: int
    alto: int
    modo: str  # RGB, RGBA, P, L...
    formato: str
    bytes: int


PNG_FIRMA = b"\x89PNG\r\n\x1a\n"
# Marcadores SOF de JPEG que llevan medidas (C4, C8 y CC no son SOF).
JPEG_SOF = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


def _ilegible(ruta: Path) -> InfoImagen:
    return InfoImagen(0, 0, "?", "?", ruta.stat().st_size)


def _leer_png(datos: bytes) -> tuple[int, int, str] | None:
    """Lee medidas y modo de un PNG recorriendo sus fragmentos (sin Pillow).

    Un PNG de paleta con fragmento tRNS se marca como «PA» (tiene transparencia),
    igual que hace la rama con Pillow.
    """
    if datos[:8] != PNG_FIRMA or len(datos) < 26 or datos[12:16] != b"IHDR":
        return None
    ancho, alto, _bits, tipo = struct.unpack(">IIBB", datos[16:26])
    modo = {0: "L", 2: "RGB", 3: "P", 4: "LA", 6: "RGBA"}.get(tipo, "?")
    pos = 8
    while pos + 8 <= len(datos):
        largo, nombre = struct.unpack(">I4s", datos[pos : pos + 8])
        if nombre == b"tRNS" and modo == "P":
            modo = "PA"
        if nombre in {b"IDAT", b"IEND"}:
            break
        pos += 12 + largo
    return ancho, alto, modo


def _leer_jpeg(datos: bytes) -> tuple[int, int, str] | None:
    """Lee medidas y modo de un JPEG buscando su marcador SOF (sin Pillow)."""
    if datos[:2] != b"\xff\xd8":
        return None
    pos = 2
    while pos + 4 <= len(datos):
        if datos[pos] != 0xFF:
            return None
        marcador = datos[pos + 1]
        if marcador == 0xFF:  # relleno entre marcadores
            pos += 1
            continue
        if marcador in {0x01, *range(0xD0, 0xD8)}:  # marcadores sin longitud
            pos += 2
            continue
        (largo,) = struct.unpack(">H", datos[pos + 2 : pos + 4])
        if marcador in JPEG_SOF and pos + 10 <= len(datos):
            alto, ancho, comps = struct.unpack(">HHB", datos[pos + 5 : pos + 10])
            return ancho, alto, {1: "L", 3: "RGB", 4: "CMYK"}.get(comps, "?")
        pos += 2 + largo
    return None


def leer_imagen(ruta: Path) -> InfoImagen:
    """Devuelve medidas, modo, formato y peso de una imagen.

    Usa Pillow si está instalado; si no, lee las cabeceras PNG y JPEG a mano.
    Si el fichero no se puede interpretar, devuelve formato «?» y medidas 0×0.
    """
    try:
        from PIL import Image, UnidentifiedImageError
    except ImportError:
        datos = ruta.read_bytes()
        for formato, lector in (("PNG", _leer_png), ("JPEG", _leer_jpeg)):
            leido = lector(datos)
            if leido:
                return InfoImagen(*leido, formato, len(datos))
        return _ilegible(ruta)
    try:
        with Image.open(ruta) as im:
            modo = im.mode
            if modo == "P" and "transparency" in im.info:
                modo = "PA"
            return InfoImagen(im.width, im.height, modo, im.format or "?", ruta.stat().st_size)
    except (UnidentifiedImageError, OSError, SyntaxError):
        return _ilegible(ruta)


def legible(info: InfoImagen) -> bool:
    """True si se pudieron leer las medidas de la imagen."""
    return info.formato != "?" and info.ancho > 0 and info.alto > 0


def tiene_alfa(info: InfoImagen) -> bool:
    """True si la imagen tiene canal alfa o transparencia de paleta."""
    return info.modo in {"RGBA", "LA", "PA"}


def validar_imagenes(carpeta: Path, inf: Informe) -> None:
    """Comprueba icono, gráfico de funciones y capturas contra los requisitos de Play."""
    # Icono: 512×512, PNG de 32 bits (con alfa), ≤ 1024 KB.
    icono = carpeta / "icono-512.png"
    if not icono.exists():
        inf.error("Falta icono-512.png")
    else:
        i = leer_imagen(icono)
        if not legible(i):
            inf.error("icono-512.png no se puede leer como imagen PNG")
        elif (i.ancho, i.alto) != (512, 512):
            inf.error(f"icono-512.png mide {i.ancho}×{i.alto}, debe ser 512×512")
        elif i.formato != "PNG":
            inf.error(f"icono-512.png es {i.formato}, debe ser PNG")
        elif i.bytes > 1024 * 1024:
            inf.error(f"icono-512.png pesa {i.bytes} bytes, máximo 1 MB")
        else:
            inf.bien(f"icono-512.png: 512×512 PNG {i.modo}, {i.bytes // 1024} KB")
        if legible(i) and not tiene_alfa(i):
            inf.aviso(
                f"icono-512.png es PNG {i.modo} (24 bits, sin canal alfa); la ayuda de Play lo pone como requisito: "
                "«32-bit PNG (with alpha)». Comprobar en Play Console si lo acepta antes de rehacerlo"
            )

    # Gráfico de funciones: 1024×500, JPEG o PNG de 24 bits sin alfa (la ayuda no da peso máximo).
    graf = carpeta / "grafico-1024x500.png"
    if not graf.exists():
        inf.error("Falta grafico-1024x500.png")
    else:
        g = leer_imagen(graf)
        if not legible(g):
            inf.error("grafico-1024x500.png no se puede leer como imagen")
        elif g.formato not in {"PNG", "JPEG"}:
            inf.error(f"grafico-1024x500.png es {g.formato}; Play pide JPEG o PNG de 24 bits")
        elif (g.ancho, g.alto) != (1024, 500):
            inf.error(f"grafico-1024x500.png mide {g.ancho}×{g.alto}, debe ser 1024×500")
        elif tiene_alfa(g):
            inf.error("grafico-1024x500.png tiene canal alfa; Play no lo admite")
        else:
            inf.bien(f"grafico-1024x500.png: 1024×500 {g.formato} {g.modo}, {g.bytes // 1024} KB")

    # Capturas de teléfono: 2-8, JPEG o PNG 24 bits, lado 320-3840 px,
    # lado largo ≤ 2,3 × lado corto, ≤ 8 MB.
    capturas = sorted(carpeta.glob("captura-*.png")) + sorted(carpeta.glob("captura-*.jp*g"))
    if len(capturas) < 2:
        inf.error(f"Hay {len(capturas)} capturas; Play pide al menos 2")
    elif len(capturas) > 8:
        inf.error(f"Hay {len(capturas)} capturas; Play admite como máximo 8 por tipo de dispositivo")
    else:
        inf.bien(f"{len(capturas)} capturas de teléfono (mínimo 2, máximo 8)")
    if 2 <= len(capturas) < 4:
        inf.aviso(
            f"Solo {len(capturas)} capturas: Play recomienda al menos 4 (de 1080 px o más) "
            "para optar a formatos de recomendación"
        )
    for c in capturas:
        ci = leer_imagen(c)
        if not legible(ci):
            inf.error(f"{c.name}: no se puede leer como imagen")
            continue
        corto, largo = sorted((ci.ancho, ci.alto))
        problemas = []
        if ci.formato not in {"PNG", "JPEG"}:
            problemas.append(f"formato {ci.formato} (Play pide JPEG o PNG)")
        if corto < 320 or largo > 3840:
            problemas.append(f"lados fuera de 320-3840 px ({ci.ancho}×{ci.alto})")
        if largo > 2.3 * corto:
            problemas.append(f"proporción {largo / corto:.2f}:1 mayor que 2,3:1")
        if tiene_alfa(ci):
            problemas.append("tiene canal alfa")
        if ci.bytes > 8 * 1024 * 1024:
            problemas.append(f"pesa {ci.bytes} bytes (máx. 8 MB)")
        if problemas:
            inf.error(f"{c.name}: " + "; ".join(problemas))
        else:
            inf.bien(f"{c.name}: {ci.ancho}×{ci.alto} {ci.modo}, {ci.bytes // 1024} KB")


# ---------------------------------------------------------------- coherencia
# Lo que la descripción (es-ES) promete frente a lo que se contesta en Play Console.
# Cada entrada: afirmación de AFIRMACIONES -> (qué se busca en respuestas-play-console.md,
# expresión que extrae la respuesta, expresión que la respuesta debe cumplir).
AFIRMACIONES_VS_RESPUESTAS = {
    "sin anuncios": ("fila «Anuncios»", r"^\|\s*Anuncios\s*\|([^|\n]*)\|", r"^\W*No\b"),
    "sin compras": ("«permite compras digitales» (IARC)", r"permite compras digitales\W*(\w+)", r"^No\b"),
    "sin cuenta": (
        "fila «Acceso a la aplicación»",
        r"^\|\s*Acceso a la aplicación\s*\|([^|\n]*)\|",
        r"sin credenciales|sin login|sin restricciones",
    ),
}


def validar_afirmaciones(ficha: str, resp: str, inf: Informe) -> None:
    """Avisa si la descripción promete algo (sin anuncios, compras o cuenta) que las respuestas no sostienen."""
    secciones = extraer_secciones(ficha)
    if "es-ES" not in secciones:
        return
    campos = extraer_campos(secciones["es-ES"], ETIQUETAS["es-ES"])
    texto = " ".join(filter(None, (campos.get("corta"), campos.get("completa"))))
    for afirmacion, (donde, re_respuesta, re_esperado) in AFIRMACIONES_VS_RESPUESTAS.items():
        if not re.search(AFIRMACIONES[afirmacion][0], texto, flags=re.IGNORECASE):
            continue
        m = re.search(re_respuesta, resp, flags=re.MULTILINE | re.IGNORECASE)
        if not m:
            inf.aviso(f"La descripción dice «{afirmacion}» y no encuentro {donde} en respuestas-play-console.md")
        elif not re.search(re_esperado, m.group(1).strip(), flags=re.IGNORECASE):
            inf.aviso(
                f"La descripción dice «{afirmacion}» pero en respuestas-play-console.md {donde} "
                f"contesta «{m.group(1).strip()}». Unificar"
            )
        else:
            inf.bien(f"«{afirmacion}»: la descripción y {donde} coinciden")


def validar_coherencia(carpeta: Path, inf: Informe) -> None:
    """Busca contradicciones entre ficha-play.md y respuestas-play-console.md (solo AVISOS)."""
    f = carpeta / "ficha-play.md"
    r = carpeta / "respuestas-play-console.md"
    if not r.exists():
        inf.aviso("No existe respuestas-play-console.md: no se comprueba la coherencia con la ficha")
    if not (f.exists() and r.exists()):
        return
    ficha, resp = leer_texto(f), leer_texto(r)
    validar_afirmaciones(ficha, resp, inf)

    ficha_internet = re.search(r"solo INTERNET", ficha) is not None
    resp_sin_internet = re.search(r"SIN permiso INTERNET|ni siquiera declara INTERNET", resp) is not None
    if ficha_internet and resp_sin_internet:
        inf.aviso(
            "Permisos contradictorios: ficha-play.md dice «solo INTERNET (declarado por Capacitor)» y "
            "respuestas-play-console.md dice «SIN permiso INTERNET». Comprobar en el AAB final"
        )

    ficha_publico = re.search(r"Público:\s*([^\n]+)", ficha)
    if ficha_publico and "13+ o general" in ficha_publico.group(1) and "13-15, 16-17 y 18+" in resp:
        inf.aviso(
            "Público objetivo: ficha-play.md dice «13+ o general» y respuestas-play-console.md fija "
            "«13-15, 16-17 y 18+». Unificar"
        )

    for url in sorted(set(re.findall(r"https://[^\s)|`]+", ficha + resp))):
        inf.bien(f"URL citada (no comprobada en red): {url}")


def validar(carpeta: Path) -> Informe:
    """Ejecuta todas las comprobaciones sobre la carpeta y devuelve el informe."""
    inf = Informe()
    validar_paridad(validar_textos(carpeta, inf), inf)
    validar_imagenes(carpeta, inf)
    validar_coherencia(carpeta, inf)
    return inf


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada de la línea de órdenes. Devuelve el código de salida."""
    parser = argparse.ArgumentParser(description="Valida la ficha de Google Play de OsoGo (solo lectura).")
    parser.add_argument(
        "carpeta", nargs="?", type=Path, default=Path(__file__).resolve().parent.parent,
        help="carpeta con ficha-play.md, respuestas-play-console.md y las imágenes (por defecto, la raíz del repo)",
    )
    parser.add_argument("--json", action="store_true", help="imprimir el informe en JSON")
    parser.add_argument("--estricto", action="store_true", help="salir con código 1 también si hay AVISOS")
    args = parser.parse_args(argv)
    if not args.carpeta.is_dir():
        parser.error(f"no existe la carpeta {args.carpeta}")
    inf = validar(args.carpeta)
    if args.json:
        print(json.dumps(
            {"carpeta": str(args.carpeta), "ok": inf.ok, "avisos": inf.avisos, "errores": inf.errores},
            ensure_ascii=False, indent=2,
        ))
    else:
        for m in inf.ok:
            print(f"OK     {m}")
        for m in inf.avisos:
            print(f"AVISO  {m}")
        for m in inf.errores:
            print(f"ERROR  {m}")
        print(f"\n{len(inf.ok)} OK · {len(inf.avisos)} avisos · {len(inf.errores)} errores")
    return 1 if inf.errores or (args.estricto and inf.avisos) else 0


if __name__ == "__main__":
    sys.exit(main())
