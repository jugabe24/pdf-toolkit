"""
Ver y editar los metadatos de un PDF (título, autor, asunto...).

Igual que pdftool.core, aquí solo hay funciones "puras" que trabajan con
rutas; la interfaz de escritorio y la terminal las reutilizan.
"""

from __future__ import annotations

from pathlib import Path
from typing import Mapping

from pypdf import PdfWriter
from pypdf.generic import NameObject, TextStringObject

from pdftool.core import PdfToolError, _abrir_pdf, _preparar_salida

# Campos que se pueden editar: nombre en español -> clave interna del PDF
CAMPOS = {
    "titulo": "/Title",
    "autor": "/Author",
    "asunto": "/Subject",
    "palabras_clave": "/Keywords",
    "creador": "/Creator",
}

# Nombres para mostrar a una persona
ETIQUETAS = {
    "titulo": "Título",
    "autor": "Autor",
    "asunto": "Asunto",
    "palabras_clave": "Palabras clave",
    "creador": "Creador",
}


def leer_metadatos(ruta: str | Path) -> dict[str, str]:
    """
    Devuelve los metadatos editables de un PDF como textos.
    Los campos que no tienen valor se devuelven como cadena vacía.
    """
    info = _abrir_pdf(ruta).metadata or {}
    resultado = {}
    for campo, clave in CAMPOS.items():
        valor = info.get(clave)
        resultado[campo] = str(valor).strip() if valor is not None else ""
    return resultado


def editar_metadatos(
    ruta: str | Path,
    salida: str | Path,
    cambios: Mapping[str, str | None] | None = None,
    borrar_todo: bool = False,
) -> Path:
    """
    Guarda una copia del PDF con los metadatos cambiados.

    - cambios: {"titulo": "Informe", "autor": "Ana"...}. Un valor vacío
      borra ese campo; un valor None (o no incluirlo) lo deja como estaba.
    - borrar_todo: quita todos los metadatos (también fechas, productor...)
      antes de aplicar los cambios.
    """
    cambios = dict(cambios or {})
    desconocidos = set(cambios) - set(CAMPOS)
    if desconocidos:
        raise PdfToolError(f"Campo de metadatos desconocido: {', '.join(sorted(desconocidos))}")

    lector = _abrir_pdf(ruta)
    escritor = PdfWriter(clone_from=lector)

    info = {} if borrar_todo else {
        str(k): v for k, v in (lector.metadata or {}).items()
    }
    for campo, valor in cambios.items():
        if valor is None:
            continue
        valor = str(valor).strip()
        if valor:
            info[CAMPOS[campo]] = valor
        else:
            info.pop(CAMPOS[campo], None)

    # Sustituimos el diccionario de información entero para poder borrar claves
    nuevo = escritor._info.get_object() if escritor._info is not None else None
    if nuevo is None:
        escritor.add_metadata({})
        nuevo = escritor._info.get_object()
    nuevo.clear()
    for clave, valor in info.items():
        nuevo[NameObject(clave)] = valor if not isinstance(valor, str) else TextStringObject(valor)

    # pypdf añade "/Producer" al escribir; si se pidió borrar todo, lo quitamos
    if borrar_todo:
        nuevo.pop(NameObject("/Producer"), None)
    # Los metadatos XMP (otra copia en XML) podrían contradecir los nuevos
    escritor._root_object.pop(NameObject("/Metadata"), None)

    salida = _preparar_salida(salida)
    with open(salida, "wb") as f:
        escritor.write(f)
    return salida
