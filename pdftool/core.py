"""
Lógica principal de PDF Toolkit.

Aquí solo hay funciones "puras": reciben rutas de archivos y parámetros,
hacen la operación y devuelven las rutas de los archivos creados.
No saben nada de ventanas ni botones; así se pueden probar con tests
y reutilizar desde cualquier interfaz (escritorio, terminal, web...).
"""

from __future__ import annotations

import io
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Iterable, Sequence

import img2pdf
import pypdfium2 as pdfium
from PIL import Image
from pypdf import PageObject, PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

# Formatos de imagen que aceptamos para convertir a PDF
FORMATOS_IMAGEN = {".jpg", ".jpeg", ".png", ".bmp", ".gif", ".tif", ".tiff", ".webp"}

# Niveles de compresión: (resolución máxima de las imágenes en ppp, calidad JPEG)
NIVELES_COMPRESION = {
    "baja": (200, 85),   # casi sin pérdida visible
    "media": (150, 70),  # buen equilibrio para leer en pantalla e imprimir
    "alta": (96, 50),    # el archivo más pequeño, para enviar por correo
}


class PdfToolError(Exception):
    """Error 'amigable' que la interfaz puede mostrar directamente al usuario."""


# --------------------------------------------------------------------------- #
# Utilidades
# --------------------------------------------------------------------------- #
def _comprobar_existe(ruta: str | Path) -> Path:
    ruta = Path(ruta)
    if not ruta.is_file():
        raise PdfToolError(f"No se encuentra el archivo: {ruta}")
    return ruta


def _abrir_pdf(ruta: str | Path) -> PdfReader:
    ruta = _comprobar_existe(ruta)
    try:
        lector = PdfReader(ruta)
    except Exception as e:  # pypdf lanza varios tipos de error distintos
        raise PdfToolError(f"No se puede leer '{ruta.name}' como PDF: {e}") from e
    if lector.is_encrypted:
        raise PdfToolError(f"'{ruta.name}' está protegido con contraseña.")
    return lector


def _preparar_salida(salida: str | Path) -> Path:
    """Convierte la salida en Path y crea su carpeta padre si no existe."""
    salida = Path(salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    return salida


def contar_paginas(ruta: str | Path) -> int:
    """Devuelve el número de páginas de un PDF."""
    return len(_abrir_pdf(ruta).pages)


def parsear_rangos(texto: str, total_paginas: int) -> list[list[int]]:
    """
    Convierte un texto como "1-3, 5, 8-10" en una lista de grupos de páginas.

    Las páginas se escriben empezando en 1 (como las ve una persona),
    pero se devuelven empezando en 0 (como las usa Python).

    >>> parsear_rangos("1-3, 5", 10)
    [[0, 1, 2], [4]]
    """
    grupos: list[list[int]] = []
    for trozo in texto.replace(";", ",").split(","):
        trozo = trozo.strip()
        if not trozo:
            continue
        try:
            if "-" in trozo:
                inicio_txt, fin_txt = trozo.split("-", 1)
                inicio = int(inicio_txt)
                # "5-" significa "de la 5 hasta el final"
                fin = int(fin_txt) if fin_txt.strip() else total_paginas
            else:
                inicio = fin = int(trozo)
        except ValueError:
            raise PdfToolError(f"Rango no válido: '{trozo}'. Usa algo como 1-3, 5, 8-")

        if inicio < 1 or fin > total_paginas or inicio > fin:
            raise PdfToolError(
                f"El rango '{trozo}' no es válido: el documento tiene {total_paginas} páginas."
            )
        grupos.append(list(range(inicio - 1, fin)))

    if not grupos:
        raise PdfToolError("No has indicado ninguna página.")
    return grupos


# --------------------------------------------------------------------------- #
# Operaciones
# --------------------------------------------------------------------------- #
def unir_pdfs(rutas: Sequence[str | Path], salida: str | Path) -> Path:
    """Une varios PDFs, en el orden recibido, en un único archivo."""
    if len(rutas) < 2:
        raise PdfToolError("Necesitas al menos dos PDFs para unir.")

    escritor = PdfWriter()
    for ruta in rutas:
        escritor.append(_abrir_pdf(ruta))

    salida = _preparar_salida(salida)
    with open(salida, "wb") as f:
        escritor.write(f)
    return salida


def separar_pdf(ruta: str | Path, carpeta_salida: str | Path) -> list[Path]:
    """Separa un PDF en un archivo por página: nombre_p1.pdf, nombre_p2.pdf..."""
    lector = _abrir_pdf(ruta)
    total = len(lector.pages)
    return dividir_por_rangos(ruta, f"1-{total}", carpeta_salida, por_pagina=True)


def dividir_por_rangos(
    ruta: str | Path,
    rangos: str,
    carpeta_salida: str | Path,
    por_pagina: bool = False,
) -> list[Path]:
    """
    Crea un PDF por cada rango. Ej: "1-3, 4-6" -> dos archivos.
    Con por_pagina=True, cada página de los rangos va a su propio archivo.
    """
    ruta = Path(ruta)
    lector = _abrir_pdf(ruta)
    grupos = parsear_rangos(rangos, len(lector.pages))
    if por_pagina:
        grupos = [[p] for grupo in grupos for p in grupo]

    carpeta = Path(carpeta_salida)
    carpeta.mkdir(parents=True, exist_ok=True)

    creados: list[Path] = []
    for grupo in grupos:
        escritor = PdfWriter()
        for num in grupo:
            escritor.add_page(lector.pages[num])
        if len(grupo) == 1:
            sufijo = f"p{grupo[0] + 1}"
        else:
            sufijo = f"p{grupo[0] + 1}-{grupo[-1] + 1}"
        destino = carpeta / f"{ruta.stem}_{sufijo}.pdf"
        with open(destino, "wb") as f:
            escritor.write(f)
        creados.append(destino)
    return creados


def extraer_paginas(ruta: str | Path, rangos: str, salida: str | Path) -> Path:
    """Crea UN único PDF con las páginas indicadas. Ej: "1, 3, 5-7"."""
    lector = _abrir_pdf(ruta)
    grupos = parsear_rangos(rangos, len(lector.pages))

    escritor = PdfWriter()
    for grupo in grupos:
        for num in grupo:
            escritor.add_page(lector.pages[num])

    salida = _preparar_salida(salida)
    with open(salida, "wb") as f:
        escritor.write(f)
    return salida


def _imagen_a_bytes_compatibles(ruta: Path) -> bytes:
    """
    img2pdf mete las imágenes en el PDF sin recomprimirlas (sin perder calidad),
    pero no acepta algunas (PNG con transparencia, WEBP, GIF...).
    En esos casos la convertimos antes con Pillow.
    """
    datos = ruta.read_bytes()
    try:
        img2pdf.convert(datos)  # prueba rápida
        return datos
    except Exception:
        pass

    with Image.open(ruta) as img:
        if img.mode in ("RGBA", "LA", "P"):
            img = img.convert("RGBA")
            fondo = Image.new("RGB", img.size, (255, 255, 255))
            fondo.paste(img, mask=img.split()[-1])  # transparencia -> fondo blanco
            img = fondo
        elif img.mode != "RGB":
            img = img.convert("RGB")
        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        return buffer.getvalue()


def imagenes_a_pdf(rutas: Sequence[str | Path], salida: str | Path) -> Path:
    """Convierte una o varias imágenes en un PDF (una imagen por página)."""
    if not rutas:
        raise PdfToolError("No has seleccionado ninguna imagen.")

    imagenes: list[bytes] = []
    for ruta in rutas:
        ruta = _comprobar_existe(ruta)
        if ruta.suffix.lower() not in FORMATOS_IMAGEN:
            raise PdfToolError(f"'{ruta.name}' no es un formato de imagen soportado.")
        try:
            imagenes.append(_imagen_a_bytes_compatibles(ruta))
        except Exception as e:
            raise PdfToolError(f"No se puede abrir la imagen '{ruta.name}': {e}") from e

    salida = _preparar_salida(salida)
    with open(salida, "wb") as f:
        f.write(img2pdf.convert(imagenes))
    return salida


def pdf_a_imagenes(
    ruta: str | Path,
    carpeta_salida: str | Path,
    formato: str = "png",
    dpi: int = 150,
) -> list[Path]:
    """
    Guarda cada página del PDF como una imagen.
    dpi = calidad: 72 (pantalla), 150 (normal), 300 (impresión).
    """
    ruta = _comprobar_existe(ruta)
    formato = formato.lower().lstrip(".")
    if formato not in {"png", "jpg", "jpeg"}:
        raise PdfToolError("Formato no soportado. Usa png o jpg.")

    carpeta = Path(carpeta_salida)
    carpeta.mkdir(parents=True, exist_ok=True)

    try:
        documento = pdfium.PdfDocument(ruta)
    except Exception as e:
        raise PdfToolError(f"No se puede leer '{ruta.name}' como PDF: {e}") from e

    creados: list[Path] = []
    try:
        escala = dpi / 72  # los PDFs miden en puntos: 72 puntos = 1 pulgada
        for i in range(len(documento)):
            imagen = documento[i].render(scale=escala).to_pil()
            destino = carpeta / f"{ruta.stem}_p{i + 1}.{formato}"
            if formato in ("jpg", "jpeg"):
                imagen.convert("RGB").save(destino, quality=90)
            else:
                imagen.save(destino)
            creados.append(destino)
    finally:
        documento.close()
    return creados


def rotar_paginas(
    ruta: str | Path,
    grados: int,
    salida: str | Path,
    rangos: str | None = None,
) -> Path:
    """Gira las páginas indicadas (o todas) 90, 180 o 270 grados."""
    if grados % 90 != 0:
        raise PdfToolError("Solo se puede rotar en múltiplos de 90 grados.")

    lector = _abrir_pdf(ruta)
    total = len(lector.pages)
    if rangos:
        a_rotar = {p for grupo in parsear_rangos(rangos, total) for p in grupo}
    else:
        a_rotar = set(range(total))

    escritor = PdfWriter()
    for i, pagina in enumerate(lector.pages):
        if i in a_rotar:
            pagina.rotate(grados)
        escritor.add_page(pagina)

    salida = _preparar_salida(salida)
    with open(salida, "wb") as f:
        escritor.write(f)
    return salida


def _recomprimir_imagen(imagen, ancho_pt: float, alto_pt: float, dpi: int, calidad: int) -> bool:
    """
    Reduce la resolución y recomprime como JPEG una imagen de una página.
    Devuelve True si la ha sustituido (solo si así ocupa menos que antes).
    """
    objeto = imagen.indirect_reference.get_object() if imagen.indirect_reference else None
    if objeto is None or "/SMask" in objeto or "/Mask" in objeto:
        return False  # imágenes inline o con transparencia: se dejan como están
    pil = imagen.image
    if pil is None or pil.mode not in ("RGB", "L"):
        return False  # CMYK, paletas, 1 bit...: recomprimirlas podría cambiar los colores

    # Tamaño máximo en píxeles si la imagen ocupara toda la página a 'dpi'
    max_ancho = max(1, round(ancho_pt / 72 * dpi))
    max_alto = max(1, round(alto_pt / 72 * dpi))
    escala = min(1.0, max_ancho / pil.width, max_alto / pil.height)
    if escala < 1.0:
        nuevo = (max(1, round(pil.width * escala)), max(1, round(pil.height * escala)))
        pil = pil.resize(nuevo, Image.LANCZOS)

    buffer = io.BytesIO()
    pil.save(buffer, format="JPEG", quality=calidad, optimize=True)
    tamano_original = len(getattr(objeto, "_data", b"") or b"")
    if tamano_original and len(buffer.getvalue()) >= tamano_original:
        return False
    imagen.replace(pil, quality=calidad)
    return True


def comprimir_pdf(ruta: str | Path, salida: str | Path, nivel: str = "media") -> Path:
    """
    Reduce el tamaño de un PDF: baja la resolución de las imágenes, las
    recomprime como JPEG, comprime el contenido de las páginas y elimina
    objetos repetidos. Niveles: "baja", "media" o "alta" (más compresión,
    menos calidad). Si el resultado no ocupa menos, se guarda una copia
    del original para no empeorarlo.
    """
    nivel = nivel.lower()
    if nivel not in NIVELES_COMPRESION:
        raise PdfToolError(f"Nivel de compresión no válido: '{nivel}'. Usa baja, media o alta.")
    dpi, calidad = NIVELES_COMPRESION[nivel]

    ruta = Path(ruta)
    lector = _abrir_pdf(ruta)
    try:
        escritor = PdfWriter(clone_from=lector)
        for pagina in escritor.pages:
            ancho = float(pagina.mediabox.width)
            alto = float(pagina.mediabox.height)
            try:
                imagenes = list(pagina.images)
            except Exception:
                imagenes = []  # alguna imagen rara que pypdf no sabe leer
            for imagen in imagenes:
                try:
                    _recomprimir_imagen(imagen, ancho, alto, dpi, calidad)
                except Exception:
                    continue  # si una imagen falla, se queda como estaba
            pagina.compress_content_streams()
        escritor.compress_identical_objects()  # por defecto quita duplicados y huérfanos
        buffer = io.BytesIO()
        escritor.write(buffer)
    except PdfToolError:
        raise
    except Exception as e:
        raise PdfToolError(f"No se ha podido comprimir '{ruta.name}': {e}") from e

    salida = _preparar_salida(salida)
    if len(buffer.getvalue()) < ruta.stat().st_size:
        salida.write_bytes(buffer.getvalue())
    elif salida.resolve() != ruta.resolve():
        shutil.copyfile(ruta, salida)  # ya estaba optimizado: no lo hacemos más grande
    return salida


def tamano_legible(num_bytes: int) -> str:
    """1536 -> '1,5 KB'. Para mostrar tamaños de archivo a una persona."""
    tamano = float(num_bytes)
    for unidad in ("bytes", "KB", "MB"):
        if tamano < 1024 or unidad == "MB":
            break
        tamano /= 1024
    if unidad == "bytes":
        return f"{int(tamano)} bytes"
    return f"{tamano:.1f} {unidad}".replace(".", ",")


def resumen_compresion(original: str | Path, comprimido: str | Path) -> str:
    """Texto como '2,3 MB → 0,8 MB (−65 %)'."""
    antes = Path(original).stat().st_size
    despues = Path(comprimido).stat().st_size
    ahorro = round((1 - despues / antes) * 100) if antes else 0
    if ahorro <= 0:
        return f"{tamano_legible(despues)} (ya estaba optimizado, sin cambios)"
    return f"{tamano_legible(antes)} → {tamano_legible(despues)} (−{ahorro} %)"


# --------------------------------------------------------------------------- #
# Numeración de páginas, encabezado y pie
# --------------------------------------------------------------------------- #
POSICIONES_NUMERO = (
    "abajo-centro",
    "abajo-derecha",
    "abajo-izquierda",
    "arriba-centro",
    "arriba-derecha",
    "arriba-izquierda",
)

# Anchos de la fuente Helvetica (en milésimas del tamaño de letra) para poder
# centrar o alinear a la derecha el texto. Lo que no está aquí mide 556.
_ANCHOS_HELVETICA = {
    191: "'", 222: "ijl", 260: "|", 278: " !,./:;I[\\]ftíÍ·", 333: "()-`r¡",
    334: "{}", 355: '"', 365: "º", 370: "ª", 389: "*", 469: "^",
    500: "Jcksvxyz", 584: "+<=>~", 611: "FTZ¿", 667: "&ABEKPSVXYÁÉ",
    722: "CDHNRUwÚÑÜ", 778: "GOQÓ", 833: "Mm", 889: "%", 944: "W",
    1000: "—", 1015: "@",
}
_ANCHO_LETRA = {c: ancho for ancho, letras in _ANCHOS_HELVETICA.items() for c in letras}


def _ancho_texto(texto: str, tamano: float) -> float:
    return sum(_ANCHO_LETRA.get(c, 556) for c in texto) * tamano / 1000


def _texto_pdf(texto: str) -> str:
    """Convierte el texto a una cadena literal de PDF (codificación WinAnsi)."""
    try:
        datos = texto.encode("cp1252")
    except UnicodeEncodeError:
        raise PdfToolError(
            f"El texto «{texto}» tiene caracteres que no se pueden escribir "
            "(se admiten letras latinas, acentos, ñ, € y signos habituales)."
        )
    salida = []
    for b in datos:
        if b in (0x28, 0x29, 0x5C):  # ( ) \ hay que escaparlos
            salida.append("\\" + chr(b))
        elif 32 <= b < 127:
            salida.append(chr(b))
        else:
            salida.append(f"\\{b:03o}")
    return "(" + "".join(salida) + ")"


def _rellenar(plantilla: str, n: int, total: int) -> str:
    return plantilla.replace("{n}", str(n)).replace("{total}", str(total))


def numerar_paginas(
    ruta: str | Path,
    salida: str | Path,
    formato: str = "Página {n} de {total}",
    posicion: str = "abajo-centro",
    inicio: int = 1,
    rangos: str | None = None,
    encabezado: str = "",
    pie: str = "",
    tamano: float = 10,
    margen: float = 28,
) -> Path:
    """
    Escribe el número de página (y, si se indican, un encabezado y un pie) en
    cada página. En los textos, {n} es el número de la página y {total} el último.

    - formato: texto del número, p. ej. "{n}", "Página {n} de {total}". Vacío = sin número.
    - posicion: dónde va el número (ver POSICIONES_NUMERO).
    - inicio: número que lleva la primera página numerada.
    - rangos: qué páginas se numeran, p. ej. "2-" para saltar la portada. Por defecto, todas.
    - encabezado / pie: texto centrado arriba / abajo en esas mismas páginas.
    - tamano: tamaño de letra en puntos. margen: distancia al borde en puntos.
    """
    if posicion not in POSICIONES_NUMERO:
        raise PdfToolError(
            f"Posición no válida: '{posicion}'. Usa una de: {', '.join(POSICIONES_NUMERO)}."
        )
    if not (formato.strip() or encabezado.strip() or pie.strip()):
        raise PdfToolError("No hay nada que escribir: indica un formato, un encabezado o un pie.")
    if not 4 <= tamano <= 72:
        raise PdfToolError("El tamaño de letra debe estar entre 4 y 72 puntos.")
    if margen < 0:
        raise PdfToolError("El margen no puede ser negativo.")

    lector = _abrir_pdf(ruta)
    total_paginas = len(lector.pages)
    if rangos:
        a_numerar = sorted({p for g in parsear_rangos(rangos, total_paginas) for p in g})
    else:
        a_numerar = list(range(total_paginas))
    ultimo = inicio + len(a_numerar) - 1
    numero_de = {pagina: inicio + i for i, pagina in enumerate(a_numerar)}

    # Se comprueba antes de empezar para no dejar el trabajo a medias
    for plantilla in (formato, encabezado, pie):
        _texto_pdf(_rellenar(plantilla, ultimo, ultimo))

    fuente = DictionaryObject({
        NameObject("/Type"): NameObject("/Font"),
        NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica"),
        NameObject("/Encoding"): NameObject("/WinAnsiEncoding"),
    })

    escritor = PdfWriter()
    for pagina in lector.pages:
        escritor.add_page(pagina)

    for indice, n in numero_de.items():
        pagina = escritor.pages[indice]
        # Si la página está girada, se "endereza" para escribir en horizontal
        if pagina.rotation % 360:
            pagina.transfer_rotation_to_content()
        caja = pagina.cropbox
        izq, abajo = float(caja.left), float(caja.bottom)
        ancho, alto = float(caja.width), float(caja.height)

        # Cada hueco ("arriba-centro"...) puede tener varias líneas
        huecos: dict[str, list[str]] = {}
        if encabezado.strip():
            huecos.setdefault("arriba-centro", []).append(_rellenar(encabezado, n, ultimo))
        if formato.strip():
            huecos.setdefault(posicion, []).append(_rellenar(formato, n, ultimo))
        if pie.strip():
            huecos.setdefault("abajo-centro", []).append(_rellenar(pie, n, ultimo))

        interlinea = tamano * 1.3
        trozos = []
        for hueco, lineas in huecos.items():
            vertical, horizontal = hueco.split("-")
            for j, linea in enumerate(lineas):
                w = _ancho_texto(linea, tamano)
                if horizontal == "izquierda":
                    x = izq + margen
                elif horizontal == "derecha":
                    x = izq + ancho - margen - w
                else:
                    x = izq + (ancho - w) / 2
                if vertical == "arriba":
                    y = abajo + alto - margen - tamano - j * interlinea
                else:
                    y = abajo + margen + (len(lineas) - 1 - j) * interlinea
                trozos.append(
                    f"BT /F1 {tamano:g} Tf 0 g {x:.2f} {y:.2f} Td {_texto_pdf(linea)} Tj ET"
                )

        capa = PageObject.create_blank_page(width=ancho + izq, height=alto + abajo)
        capa[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({NameObject("/F1"): fuente}),
        })
        contenido = DecodedStreamObject()
        contenido.set_data(("q " + " ".join(trozos) + " Q").encode("latin-1"))
        capa.replace_contents(contenido)
        pagina.merge_page(capa)

    salida = _preparar_salida(salida)
    with open(salida, "wb") as f:
        escritor.write(f)
    return salida


# --------------------------------------------------------------------------- #
# Extraer texto (con OCR opcional mediante Tesseract)
# --------------------------------------------------------------------------- #
# Modos de OCR: "no" = solo el texto digital del PDF; "auto" = OCR solo en las
# páginas sin texto (escaneadas); "siempre" = OCR en todas las páginas.
MODOS_OCR = ("no", "auto", "siempre")
IDIOMAS_OCR = "spa+eng"
# Una página con menos caracteres que esto se considera escaneada (sin texto)
MIN_CARACTERES_TEXTO = 10

AYUDA_TESSERACT = (
    "El OCR necesita el programa gratuito Tesseract, que no viene incluido en PDF Toolkit. "
    "Instálalo y vuelve a intentarlo:\n"
    "  • Windows: instalador de https://github.com/UB-Mannheim/tesseract/wiki "
    "(marca el idioma «Spanish» durante la instalación).\n"
    "  • macOS: brew install tesseract tesseract-lang\n"
    "  • Linux: sudo apt install tesseract-ocr tesseract-ocr-spa\n"
    "Si lo instalaste en otra carpeta, indica la ruta de tesseract en la variable de entorno TESSERACT_CMD."
)


def buscar_tesseract() -> str | None:
    """Devuelve la ruta del ejecutable de Tesseract, o None si no está instalado."""
    candidatos = [os.environ.get("TESSERACT_CMD"), shutil.which("tesseract")]
    if sys.platform == "win32":
        # El instalador de Windows no lo añade al PATH
        for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"),
                     os.environ.get("LOCALAPPDATA") and str(Path(os.environ["LOCALAPPDATA"]) / "Programs")):
            if base:
                candidatos.append(str(Path(base) / "Tesseract-OCR" / "tesseract.exe"))
    elif sys.platform == "darwin":
        # Las apps de macOS abiertas desde el Finder no ven el PATH de Homebrew
        candidatos += ["/opt/homebrew/bin/tesseract", "/usr/local/bin/tesseract"]
    for c in candidatos:
        if c and Path(c).is_file():
            return c
    return None


def _ejecutar(comando: list[str]) -> subprocess.CompletedProcess:
    opciones = {}
    if sys.platform == "win32":  # que no aparezca una ventana negra de consola
        opciones["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return subprocess.run(comando, capture_output=True, **opciones)


def idiomas_tesseract(tesseract: str) -> set[str]:
    """Idiomas instalados en Tesseract (p. ej. {'eng', 'spa'})."""
    salida = _ejecutar([tesseract, "--list-langs"])
    lineas = (salida.stdout or salida.stderr).decode("utf-8", "replace").splitlines()
    return {l.strip() for l in lineas[1:] if l.strip()}  # la 1.ª línea es un encabezado


def comprobar_ocr(idiomas: str = IDIOMAS_OCR) -> tuple[str, str]:
    """
    Comprueba que el OCR se puede usar. Devuelve (ruta de tesseract, idiomas a usar).
    Si falta algún idioma usa solo los instalados. Lanza PdfToolError con
    instrucciones de instalación si Tesseract no está disponible.
    """
    tesseract = buscar_tesseract()
    if not tesseract:
        raise PdfToolError("No se encuentra Tesseract. " + AYUDA_TESSERACT)
    try:
        instalados = idiomas_tesseract(tesseract)
    except OSError as e:
        raise PdfToolError(f"No se puede ejecutar Tesseract ({e}). " + AYUDA_TESSERACT) from e
    pedidos = [i for i in idiomas.split("+") if i]
    usables = [i for i in pedidos if i in instalados]
    if not usables:
        raise PdfToolError(
            f"Tesseract no tiene instalado ningún idioma de «{idiomas}». " + AYUDA_TESSERACT
        )
    return tesseract, "+".join(usables)


def ocr_imagen(imagen: Image.Image, tesseract: str, idiomas: str) -> str:
    """Reconoce el texto de una imagen con Tesseract."""
    with tempfile.TemporaryDirectory() as tmp:
        archivo = Path(tmp) / "pagina.png"
        imagen.save(archivo)
        resultado = _ejecutar([tesseract, str(archivo), "stdout", "-l", idiomas])
    if resultado.returncode != 0:
        detalle = resultado.stderr.decode("utf-8", "replace").strip().splitlines()
        raise PdfToolError(f"Tesseract ha fallado: {detalle[-1] if detalle else 'error desconocido'}")
    return resultado.stdout.decode("utf-8", "replace")


def extraer_texto(
    ruta: str | Path,
    salida: str | Path,
    ocr: str = "no",
    rangos: str | None = None,
    idiomas: str = IDIOMAS_OCR,
    dpi: int = 300,
) -> Path:
    """
    Guarda el texto del PDF en un archivo .txt (UTF-8), con un separador por página.

    ocr: "no" (solo texto digital), "auto" (OCR en las páginas escaneadas)
         o "siempre" (OCR en todas). El OCR necesita Tesseract instalado.
    rangos: páginas a extraer (p. ej. "1-3, 5"); por defecto todas.
    """
    if ocr not in MODOS_OCR:
        raise PdfToolError(f"Modo de OCR no válido: '{ocr}'. Usa no, auto o siempre.")
    ruta = _comprobar_existe(ruta)
    # Se comprueba antes de empezar para no trabajar en balde
    tesseract, idiomas = comprobar_ocr(idiomas) if ocr != "no" else (None, idiomas)

    try:
        documento = pdfium.PdfDocument(ruta)
    except Exception as e:
        mensaje = str(e).lower()
        if "password" in mensaje or "contraseña" in mensaje:
            raise PdfToolError(f"'{ruta.name}' está protegido con contraseña.") from e
        raise PdfToolError(f"No se puede leer '{ruta.name}' como PDF: {e}") from e

    trozos: list[str] = []
    algun_texto = False
    try:
        total = len(documento)
        if rangos:
            numeros = [p for grupo in parsear_rangos(rangos, total) for p in grupo]
        else:
            numeros = list(range(total))
        for i in numeros:
            pagina = documento[i]
            texto_pagina = pagina.get_textpage()
            texto = texto_pagina.get_text_range().replace("\r\n", "\n").replace("\r", "\n")
            texto_pagina.close()
            escaneada = len(texto.strip()) < MIN_CARACTERES_TEXTO
            if ocr == "siempre" or (ocr == "auto" and escaneada):
                imagen = pagina.render(scale=dpi / 72).to_pil()
                texto = ocr_imagen(imagen, tesseract, idiomas)
            texto = texto.strip()
            algun_texto = algun_texto or bool(texto)
            trozos.append(f"===== Página {i + 1} =====\n{texto}\n")
    finally:
        documento.close()

    if not algun_texto and ocr == "no":
        raise PdfToolError(
            "No se ha encontrado texto: el PDF parece escaneado (son imágenes). "
            "Activa el OCR para reconocer el texto."
        )

    salida = _preparar_salida(salida)
    salida.write_text("\n".join(trozos), encoding="utf-8")
    return salida


def parsear_orden(texto: str, total_paginas: int) -> list[int]:
    """
    Convierte un texto como "3, 1-2, 5-" en la lista de páginas en ese orden
    (empezando en 0). Una página puede repetirse.

    >>> parsear_orden("3, 1-2", 3)
    [2, 0, 1]
    """
    return [p for grupo in parsear_rangos(texto, total_paginas) for p in grupo]


def organizar_paginas(
    ruta: str | Path, orden: Sequence[int], salida: str | Path
) -> Path:
    """
    Crea un PDF con las páginas en el orden indicado (índices empezando en 0).
    Las páginas que no aparecen en `orden` se eliminan.
    """
    lector = _abrir_pdf(ruta)
    total = len(lector.pages)
    if not orden:
        raise PdfToolError("El documento resultante no tendría ninguna página.")
    for num in orden:
        if not 0 <= num < total:
            raise PdfToolError(
                f"La página {num + 1} no existe: el documento tiene {total} páginas."
            )

    escritor = PdfWriter()
    for num in orden:
        escritor.add_page(lector.pages[num])

    salida = _preparar_salida(salida)
    with open(salida, "wb") as f:
        escritor.write(f)
    return salida


def reordenar_paginas(ruta: str | Path, orden: str, salida: str | Path) -> Path:
    """Reordena con un texto como "3, 1-2, 4-". Las páginas no indicadas se quitan."""
    total = contar_paginas(ruta)
    return organizar_paginas(ruta, parsear_orden(orden, total), salida)


def eliminar_paginas(ruta: str | Path, rangos: str, salida: str | Path) -> Path:
    """Quita las páginas indicadas (p. ej. "2, 5-7") y conserva el resto en su orden."""
    total = contar_paginas(ruta)
    quitar = set(parsear_orden(rangos, total))
    return organizar_paginas(ruta, [p for p in range(total) if p not in quitar], salida)


def miniaturas(ruta: str | Path, alto: int = 180) -> list[Image.Image]:
    """Devuelve una imagen pequeña (de `alto` píxeles) de cada página, para previsualizar."""
    ruta = _comprobar_existe(ruta)
    try:
        documento = pdfium.PdfDocument(ruta)
    except Exception as e:
        raise PdfToolError(f"No se puede leer '{ruta.name}' como PDF: {e}") from e

    imagenes: list[Image.Image] = []
    try:
        for i in range(len(documento)):
            pagina = documento[i]
            escala = alto / max(pagina.get_height(), 1)
            imagenes.append(pagina.render(scale=escala).to_pil().convert("RGB"))
    finally:
        documento.close()
    return imagenes


def esta_protegido(ruta: str | Path) -> bool:
    """Indica si un PDF está protegido con contraseña (cifrado)."""
    ruta = _comprobar_existe(ruta)
    try:
        return PdfReader(ruta).is_encrypted
    except Exception as e:
        raise PdfToolError(f"No se puede leer '{ruta.name}' como PDF: {e}") from e


def proteger_pdf(ruta: str | Path, contrasena: str, salida: str | Path) -> Path:
    """
    Crea una copia del PDF protegida con contraseña (cifrado AES-256).
    Hará falta la contraseña para abrirlo.
    """
    if not contrasena:
        raise PdfToolError("Escribe una contraseña.")
    lector = _abrir_pdf(ruta)

    escritor = PdfWriter(clone_from=lector)
    try:
        escritor.encrypt(user_password=contrasena, owner_password=contrasena, algorithm="AES-256")
    except Exception as e:  # p. ej. falta la librería 'cryptography'
        raise PdfToolError(f"No se ha podido cifrar el PDF: {e}") from e

    salida = _preparar_salida(salida)
    with open(salida, "wb") as f:
        escritor.write(f)
    return salida


def quitar_contrasena(ruta: str | Path, contrasena: str, salida: str | Path) -> Path:
    """Crea una copia sin contraseña de un PDF protegido (hay que saber la contraseña)."""
    ruta = _comprobar_existe(ruta)
    try:
        lector = PdfReader(ruta)
    except Exception as e:
        raise PdfToolError(f"No se puede leer '{ruta.name}' como PDF: {e}") from e
    if not lector.is_encrypted:
        raise PdfToolError(f"'{ruta.name}' no está protegido con contraseña.")

    try:
        resultado = lector.decrypt(contrasena or "")
    except Exception as e:
        raise PdfToolError(f"No se ha podido descifrar '{ruta.name}': {e}") from e
    if not resultado:
        raise PdfToolError("La contraseña no es correcta.")

    escritor = PdfWriter(clone_from=lector)
    salida = _preparar_salida(salida)
    with open(salida, "wb") as f:
        escritor.write(f)
    return salida


def es_imagen(ruta: str | Path) -> bool:
    return Path(ruta).suffix.lower() in FORMATOS_IMAGEN


def filtrar_imagenes(rutas: Iterable[str | Path]) -> list[Path]:
    return [Path(r) for r in rutas if es_imagen(r)]


# La marca de agua vive en su propio módulo; se reexporta aquí para que
# todas las operaciones estén disponibles como core.<operación>.
from pdftool.marca_agua import POSICIONES as POSICIONES_MARCA, marca_de_agua  # noqa: E402,F401
