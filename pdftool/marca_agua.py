"""
Marca de agua: estampa un texto o una imagen sobre las páginas de un PDF.

La marca se dibuja primero como imagen con transparencia (con Pillow) y se
inserta UNA sola vez en el PDF; cada página solo guarda dónde colocarla.
Así el archivo apenas crece aunque tenga cientos de páginas, y el texto puede
llevar cualquier carácter (tildes, ñ, emojis según la fuente...).
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw, ImageFont
from pypdf import PdfWriter
from pypdf.generic import (
    ArrayObject,
    DecodedStreamObject,
    DictionaryObject,
    IndirectObject,
    NameObject,
    NumberObject,
)

from pdftool.core import (
    FORMATOS_IMAGEN,
    PdfToolError,
    _abrir_pdf,
    _comprobar_existe,
    _preparar_salida,
    parsear_rangos,
)

# Posiciones disponibles (las mismas palabras en el CLI y en la ventana)
POSICIONES = (
    "centro",
    "arriba-izquierda", "arriba", "arriba-derecha",
    "izquierda", "derecha",
    "abajo-izquierda", "abajo", "abajo-derecha",
    "mosaico",  # repetida por toda la página
)

_NOMBRE_XOBJETO = "/PdfToolkitMarca"
_MARGEN = 36          # puntos (media pulgada) desde el borde
_PIXELES_POR_PUNTO = 4  # resolución del texto rasterizado (~288 ppp)
_LADO_MAXIMO = 4000   # píxeles: limita el tamaño de imágenes enormes
_FUENTE = Path(__file__).parent / "ui_theme" / "fonts" / "PlusJakartaSans-Bold.ttf"


# --------------------------------------------------------------------------- #
# Dibujar la marca como imagen RGBA
# --------------------------------------------------------------------------- #
def _cargar_fuente(pixeles: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(str(_FUENTE), pixeles)
    except OSError:
        return ImageFont.load_default(pixeles)


def _imagen_de_texto(texto: str, tamano: float, color: str) -> Image.Image:
    try:
        rgb = ImageColor.getrgb(color)[:3]
    except ValueError:
        raise PdfToolError(f"Color no válido: '{color}'. Usa algo como #808080 o red.")
    fuente = _cargar_fuente(max(1, round(tamano * _PIXELES_POR_PUNTO)))
    caja = ImageDraw.Draw(Image.new("L", (1, 1))).multiline_textbbox(
        (0, 0), texto, font=fuente, align="center"
    )
    izq, arr, der, aba = (math.floor(caja[0]), math.floor(caja[1]),
                          math.ceil(caja[2]), math.ceil(caja[3]))
    relleno = max(2, round(tamano * 0.1 * _PIXELES_POR_PUNTO))
    img = Image.new("RGBA", (der - izq + 2 * relleno, aba - arr + 2 * relleno), rgb + (0,))
    ImageDraw.Draw(img).multiline_text(
        (relleno - izq, relleno - arr), texto, font=fuente, fill=rgb + (255,), align="center"
    )
    return img


def _imagen_de_archivo(ruta: str | Path) -> Image.Image:
    ruta = _comprobar_existe(ruta)
    if ruta.suffix.lower() not in FORMATOS_IMAGEN:
        raise PdfToolError(f"'{ruta.name}' no es un formato de imagen soportado.")
    try:
        with Image.open(ruta) as img:
            img = img.convert("RGBA")
    except Exception as e:
        raise PdfToolError(f"No se puede abrir la imagen '{ruta.name}': {e}") from e
    img.thumbnail((_LADO_MAXIMO, _LADO_MAXIMO))
    return img


def _aplicar_opacidad(img: Image.Image, opacidad: float) -> Image.Image:
    alfa = img.getchannel("A").point(lambda a: round(a * opacidad))
    img.putalpha(alfa)
    return img


def _xobjeto_imagen(escritor: PdfWriter, img: Image.Image):
    """Mete la imagen RGBA en el PDF (color + máscara de transparencia)."""

    def flujo(datos: bytes, espacio: str):
        s = DecodedStreamObject()
        s.set_data(datos)
        s.update({
            NameObject("/Type"): NameObject("/XObject"),
            NameObject("/Subtype"): NameObject("/Image"),
            NameObject("/Width"): NumberObject(img.width),
            NameObject("/Height"): NumberObject(img.height),
            NameObject("/ColorSpace"): NameObject(espacio),
            NameObject("/BitsPerComponent"): NumberObject(8),
        })
        return s.flate_encode()

    mascara = escritor._add_object(flujo(img.getchannel("A").tobytes(), "/DeviceGray"))
    imagen = flujo(img.convert("RGB").tobytes(), "/DeviceRGB")
    imagen[NameObject("/SMask")] = mascara
    return escritor._add_object(imagen)


# --------------------------------------------------------------------------- #
# Colocar la marca en una página
# --------------------------------------------------------------------------- #
def _colocaciones(posicion, caja, ancho, alto) -> list[tuple[float, float]]:
    """Esquinas inferiores izquierdas donde dibujar la marca (en puntos)."""
    x0, y0 = float(caja.left), float(caja.bottom)
    w, h = float(caja.width), float(caja.height)

    if posicion == "mosaico":
        paso_x, paso_y = ancho * 1.25, alto * 1.25
        filas = math.ceil(h / paso_y) + 1
        columnas = math.ceil(w / paso_x) + 1
        puntos = []
        for f in range(filas):
            desplazamiento = (paso_x / 2) * (f % 2)  # al tresbolillo
            for c in range(columnas):
                puntos.append((x0 + c * paso_x - desplazamiento, y0 + f * paso_y))
        return puntos

    margen_x = min(_MARGEN, max(0.0, (w - ancho) / 2))
    margen_y = min(_MARGEN, max(0.0, (h - alto) / 2))
    if "izquierda" in posicion:
        x = x0 + margen_x
    elif "derecha" in posicion:
        x = x0 + w - ancho - margen_x
    else:
        x = x0 + (w - ancho) / 2
    if posicion.startswith("arriba"):
        y = y0 + h - alto - margen_y
    elif posicion.startswith("abajo"):
        y = y0 + margen_y
    else:
        y = y0 + (h - alto) / 2
    return [(x, y)]


def _estampar(pagina, ref_imagen, ancho, alto, posicion) -> None:
    recursos = pagina.get("/Resources")
    if recursos is None:
        recursos = DictionaryObject()
        pagina[NameObject("/Resources")] = recursos
    else:
        recursos = recursos.get_object()
    xobjetos = recursos.get("/XObject")
    if xobjetos is None:
        xobjetos = DictionaryObject()
        recursos[NameObject("/XObject")] = xobjetos
    else:
        xobjetos = xobjetos.get_object()
    xobjetos[NameObject(_NOMBRE_XOBJETO)] = ref_imagen

    ordenes = [
        f"q {ancho:.3f} 0 0 {alto:.3f} {x:.3f} {y:.3f} cm {_NOMBRE_XOBJETO} Do Q"
        for x, y in _colocaciones(posicion, pagina.cropbox, ancho, alto)
    ]
    # Se envuelve el contenido original en q/Q para que su estado gráfico
    # (escalas, colores...) no afecte a la marca.
    antes = DecodedStreamObject()
    antes.set_data(b"q\n")
    despues = DecodedStreamObject()
    despues.set_data(("\nQ\n" + "\n".join(ordenes) + "\n").encode())

    contenido = pagina.get("/Contents")
    if contenido is None:
        partes = []
    else:
        contenido = contenido.get_object()
        partes = list(contenido) if isinstance(contenido, ArrayObject) else [pagina["/Contents"]]
    escritor = pagina.indirect_reference.pdf
    # Dentro de un array, cada flujo debe ser un objeto indirecto
    partes = [p if isinstance(p, IndirectObject) else escritor._add_object(p) for p in partes]
    pagina[NameObject("/Contents")] = ArrayObject(
        [escritor._add_object(antes), *partes, escritor._add_object(despues)]
    )


# --------------------------------------------------------------------------- #
# Función pública
# --------------------------------------------------------------------------- #
def marca_de_agua(
    ruta: str | Path,
    salida: str | Path,
    *,
    texto: str | None = None,
    imagen: str | Path | None = None,
    opacidad: float = 0.3,
    posicion: str = "centro",
    rotacion: float | None = None,
    tamano: float | None = None,
    color: str = "#808080",
    rangos: str | None = None,
) -> Path:
    """
    Añade una marca de agua de texto O de imagen a las páginas indicadas (o a todas).

    - opacidad: de 0 (invisible) a 1 (opaca).
    - posicion: una de POSICIONES ("centro", "abajo-derecha", "mosaico"...).
    - rotacion: grados en sentido antihorario (por defecto 45 en texto y 0 en imagen).
    - tamano: con texto, tamaño de letra en puntos (por defecto 60);
              con imagen, % del ancho de la página (por defecto 50).
    - color: solo para texto, p. ej. "#808080" o "red".
    """
    texto = (texto or "").strip() or None
    if bool(texto) == bool(imagen):
        raise PdfToolError("Indica un texto o una imagen para la marca de agua (solo uno).")
    if not 0 < opacidad <= 1:
        raise PdfToolError("La opacidad debe estar entre 0 y 1 (p. ej. 0.3 = 30 %).")
    if posicion not in POSICIONES:
        raise PdfToolError(f"Posición no válida: '{posicion}'. Usa: {', '.join(POSICIONES)}.")
    if tamano is not None and tamano <= 0:
        raise PdfToolError("El tamaño debe ser mayor que 0.")
    if imagen and tamano is not None and tamano > 100:
        raise PdfToolError("Con imagen, el tamaño es un % del ancho de la página (1-100).")

    lector = _abrir_pdf(ruta)
    total = len(lector.pages)
    if rangos:
        elegidas = {p for grupo in parsear_rangos(rangos, total) for p in grupo}
    else:
        elegidas = set(range(total))

    # 1) Dibujar la marca
    if texto:
        img = _imagen_de_texto(texto, tamano or 60, color)
        rotacion = 45 if rotacion is None else rotacion
    else:
        img = _imagen_de_archivo(imagen)
        rotacion = 0 if rotacion is None else rotacion
    if rotacion % 360:
        img = img.rotate(rotacion, expand=True, resample=Image.BICUBIC)
    img = _aplicar_opacidad(img, opacidad)

    # 2) Insertarla una vez y colocarla en cada página
    escritor = PdfWriter(clone_from=lector)
    ref_imagen = _xobjeto_imagen(escritor, img)
    for i, pagina in enumerate(escritor.pages):
        if i not in elegidas:
            continue
        if pagina.rotation:
            # Así "arriba" es arriba tal y como se ve la página
            pagina.transfer_rotation_to_content()
        caja = pagina.cropbox
        if texto:
            ancho = img.width / _PIXELES_POR_PUNTO
            alto = img.height / _PIXELES_POR_PUNTO
        else:
            ancho = float(caja.width) * (tamano or 50) / 100
            alto = ancho * img.height / img.width
        # Que nunca se salga de la página (salvo en mosaico, que se repite)
        if posicion != "mosaico":
            reduccion = min(1.0, float(caja.width) / ancho, float(caja.height) / alto)
            ancho, alto = ancho * reduccion, alto * reduccion
        _estampar(pagina, ref_imagen, ancho, alto, posicion)

    salida = _preparar_salida(salida)
    with open(salida, "wb") as f:
        escritor.write(f)
    return salida
