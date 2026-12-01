"""Crea un PDF con formulario (texto, casilla, botones de opción y desplegable) para los tests."""

from pypdf import PdfWriter
from pypdf.generic import (
    ArrayObject,
    DecodedStreamObject,
    DictionaryObject,
    FloatObject,
    NameObject,
    NumberObject,
    TextStringObject,
)


def _rect(x, y, ancho, alto):
    return ArrayObject([FloatObject(v) for v in (x, y, x + ancho, y + alto)])


def _apariencia(escritor, contenido=b""):
    flujo = DecodedStreamObject()
    flujo.set_data(contenido)
    flujo.update(
        {
            NameObject("/Type"): NameObject("/XObject"),
            NameObject("/Subtype"): NameObject("/Form"),
            NameObject("/BBox"): _rect(0, 0, 12, 12),
        }
    )
    return escritor._add_object(flujo)


def _estados(escritor, encendido):
    return DictionaryObject(
        {
            NameObject("/N"): DictionaryObject(
                {
                    NameObject(f"/{encendido}"): _apariencia(escritor, b"0 0 12 12 re f"),
                    NameObject("/Off"): _apariencia(escritor),
                }
            )
        }
    )


def crear_formulario(ruta):
    escritor = PdfWriter()
    pagina = escritor.add_blank_page(width=300, height=400)
    pagina_ref = pagina.indirect_reference
    fuente = escritor._add_object(
        DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            }
        )
    )
    campos = ArrayObject()
    anotaciones = ArrayObject()

    def widget(extra):
        d = DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Annot"),
                NameObject("/Subtype"): NameObject("/Widget"),
                NameObject("/P"): pagina_ref,
            }
        )
        d.update(extra)
        ref = escritor._add_object(d)
        anotaciones.append(ref)
        return ref

    def campo_simple(extra):
        ref = widget(extra)
        campos.append(ref)
        return ref

    # Campo de texto
    campo_simple(
        {
            NameObject("/FT"): NameObject("/Tx"),
            NameObject("/T"): TextStringObject("Nombre"),
            NameObject("/V"): TextStringObject(""),
            NameObject("/Rect"): _rect(20, 340, 200, 20),
            NameObject("/DA"): TextStringObject("/Helv 12 Tf 0 g"),
        }
    )
    # Casilla
    campo_simple(
        {
            NameObject("/FT"): NameObject("/Btn"),
            NameObject("/T"): TextStringObject("Acepto"),
            NameObject("/V"): NameObject("/Off"),
            NameObject("/AS"): NameObject("/Off"),
            NameObject("/Rect"): _rect(20, 300, 12, 12),
            NameObject("/AP"): _estados(escritor, "Si"),
        }
    )
    # Desplegable
    campo_simple(
        {
            NameObject("/FT"): NameObject("/Ch"),
            NameObject("/Ff"): NumberObject(1 << 17),
            NameObject("/T"): TextStringObject("Pais"),
            NameObject("/V"): TextStringObject("España"),
            NameObject("/Opt"): ArrayObject(
                [TextStringObject("España"), TextStringObject("México"), TextStringObject("Chile")]
            ),
            NameObject("/Rect"): _rect(20, 260, 150, 20),
            NameObject("/DA"): TextStringObject("/Helv 12 Tf 0 g"),
        }
    )
    # Botones de opción: un campo padre con dos widgets hijos
    padre = DictionaryObject(
        {
            NameObject("/FT"): NameObject("/Btn"),
            NameObject("/Ff"): NumberObject(1 << 15),
            NameObject("/T"): TextStringObject("Talla"),
            NameObject("/V"): NameObject("/Off"),
        }
    )
    padre_ref = escritor._add_object(padre)
    hijos = ArrayObject()
    for i, opcion in enumerate(["S", "M"]):
        hijos.append(
            widget(
                {
                    NameObject("/Parent"): padre_ref,
                    NameObject("/AS"): NameObject("/Off"),
                    NameObject("/Rect"): _rect(20 + 30 * i, 220, 12, 12),
                    NameObject("/AP"): _estados(escritor, opcion),
                }
            )
        )
    padre[NameObject("/Kids")] = hijos
    campos.append(padre_ref)

    pagina[NameObject("/Annots")] = anotaciones
    escritor._root_object[NameObject("/AcroForm")] = DictionaryObject(
        {
            NameObject("/Fields"): campos,
            NameObject("/DA"): TextStringObject("/Helv 0 Tf 0 g"),
            NameObject("/DR"): DictionaryObject(
                {NameObject("/Font"): DictionaryObject({NameObject("/Helv"): fuente})}
            ),
        }
    )
    with open(ruta, "wb") as f:
        escritor.write(f)
    return ruta
