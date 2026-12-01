"""
Rellenar formularios PDF (campos AcroForm).

Igual que core.py, aquí solo hay lógica: leer los campos de un formulario
y guardar una copia rellenada. La interfaz y el CLI se apoyan en estas funciones.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from pdftool.core import PdfToolError, _abrir_pdf, _comprobar_existe, _preparar_salida

# Bits del campo /Ff (especificación PDF, tabla de "field flags")
_SOLO_LECTURA = 1
_RADIO = 1 << 15
_BOTON_PULSABLE = 1 << 16
_DESPLEGABLE = 1 << 17
_EDITABLE = 1 << 18

# Tipos de campo que entiende PDF Toolkit
TEXTO = "texto"
CASILLA = "casilla"
RADIO = "radio"
LISTA = "lista"  # desplegables y listas de opciones


@dataclass
class CampoFormulario:
    """Un campo rellenable del formulario, tal y como se le muestra al usuario."""

    nombre: str
    tipo: str
    valor: str | bool = ""
    opciones: list[str] = field(default_factory=list)
    solo_lectura: bool = False
    editable: bool = False  # desplegable que admite texto libre


def _texto(valor) -> str:
    """Pasa un valor de pypdf (/Si, texto, número...) a texto normal."""
    if valor is None:
        return ""
    texto = str(valor)
    return texto[1:] if texto.startswith("/") else texto


def _opciones_lista(opt) -> list[str]:
    opciones = []
    for o in opt or []:
        o = o.get_object() if hasattr(o, "get_object") else o
        # Cada opción puede ser "texto" o ["valor exportado", "texto visible"]
        if isinstance(o, (list, tuple)) and o:
            o = o[0]
        opciones.append(_texto(o))
    return opciones


def leer_campos(ruta: str | Path) -> list[CampoFormulario]:
    """
    Devuelve los campos rellenables del PDF, en el orden del documento.
    Lanza PdfToolError si el PDF no tiene formulario.
    """
    lector = _abrir_pdf(ruta)
    try:
        crudos = lector.get_fields() or {}
    except Exception as e:
        raise PdfToolError(f"No se pueden leer los campos del formulario: {e}") from e

    campos: list[CampoFormulario] = []
    for nombre, info in crudos.items():
        tipo_pdf = info.get("/FT")
        banderas = int(info.get("/Ff", 0) or 0)
        solo_lectura = bool(banderas & _SOLO_LECTURA)
        valor = info.get("/V")

        if tipo_pdf == "/Tx":
            campo = CampoFormulario(nombre, TEXTO, _texto(valor))
        elif tipo_pdf == "/Btn":
            if banderas & _BOTON_PULSABLE:
                continue  # botones tipo "Enviar": no guardan ningún valor
            estados = [_texto(e) for e in info.get("/_States_", []) if _texto(e) != "Off"]
            if banderas & _RADIO:
                actual = _texto(valor)
                campo = CampoFormulario(
                    nombre, RADIO, "" if actual == "Off" else actual, opciones=estados
                )
            else:
                marcada = valor is not None and _texto(valor) not in ("", "Off")
                campo = CampoFormulario(nombre, CASILLA, marcada, opciones=estados)
        elif tipo_pdf == "/Ch":
            if isinstance(valor, list):  # listas de selección múltiple: nos quedamos con la 1.ª
                valor = valor[0] if valor else ""
            campo = CampoFormulario(
                nombre,
                LISTA,
                _texto(valor),
                opciones=_opciones_lista(info.get("/Opt")),
                editable=bool(banderas & _DESPLEGABLE and banderas & _EDITABLE),
            )
        else:
            continue  # firmas, nodos intermedios sin tipo...
        campo.solo_lectura = solo_lectura
        campos.append(campo)

    if not campos:
        raise PdfToolError(f"'{Path(ruta).name}' no tiene campos de formulario rellenables.")
    return campos


def _a_booleano(valor, nombre: str) -> bool:
    if isinstance(valor, bool):
        return valor
    texto = str(valor).strip().lower()
    if texto in {"1", "true", "si", "sí", "s", "yes", "y", "x", "on", "verdadero"}:
        return True
    if texto in {"0", "false", "no", "n", "off", "falso", ""}:
        return False
    raise PdfToolError(f"El campo '{nombre}' es una casilla: usa sí/no o true/false.")


def _valor_para_pypdf(campo: CampoFormulario, valor) -> str:
    """Valida el valor indicado y lo convierte al formato que espera pypdf."""
    if campo.tipo == CASILLA:
        if not _a_booleano(valor, campo.nombre):
            return "/Off"
        return "/" + (campo.opciones[0] if campo.opciones else "Yes")
    if campo.tipo == RADIO:
        texto = _texto(valor)
        if not texto:
            return "/Off"
        if campo.opciones and texto not in campo.opciones:
            raise PdfToolError(
                f"'{texto}' no es una opción de '{campo.nombre}'. "
                f"Opciones: {', '.join(campo.opciones)}"
            )
        return "/" + texto
    texto = "" if valor is None else str(valor)
    if campo.tipo == LISTA and texto and campo.opciones and not campo.editable and texto != campo.valor:
        if texto not in campo.opciones:
            raise PdfToolError(
                f"'{texto}' no es una opción de '{campo.nombre}'. "
                f"Opciones: {', '.join(campo.opciones)}"
            )
    return texto


def rellenar_formulario(
    ruta: str | Path,
    valores: Mapping[str, str | bool],
    salida: str | Path,
    aplanar: bool = False,
) -> Path:
    """
    Guarda una copia del PDF con los campos rellenados.

    valores: {nombre del campo: valor}. Las casillas aceptan True/False (o "sí"/"no").
    Los campos que no aparecen se quedan como estaban.
    aplanar=True convierte los campos en contenido fijo: el resultado ya no se puede editar.
    """
    campos = {c.nombre: c for c in leer_campos(ruta)}
    desconocidos = [n for n in valores if n not in campos]
    if desconocidos:
        raise PdfToolError(
            f"El formulario no tiene estos campos: {', '.join(desconocidos)}. "
            f"Campos disponibles: {', '.join(campos)}"
        )

    a_escribir = {
        nombre: _valor_para_pypdf(campos[nombre], valor) for nombre, valor in valores.items()
    }
    if aplanar:
        # Al aplanar hay que dibujar TODOS los campos, también los que no se han tocado
        for nombre, campo in campos.items():
            if nombre not in a_escribir:
                a_escribir[nombre] = _valor_para_pypdf(campo, campo.valor)

    escritor = PdfWriter(clone_from=_abrir_pdf(ruta))
    try:
        escritor.update_page_form_field_values(None, a_escribir, auto_regenerate=not aplanar)
        if aplanar:
            _aplanar(escritor)
    except PdfToolError:
        raise
    except Exception as e:
        raise PdfToolError(f"No se ha podido rellenar el formulario: {e}") from e

    salida = _preparar_salida(salida)
    with open(salida, "wb") as f:
        escritor.write(f)
    return salida


def _aplanar(escritor: PdfWriter) -> None:
    """
    Dibuja el aspecto de cada campo como contenido fijo de la página y quita el formulario.
    (No usamos flatten=True de pypdf porque con botones de opción dibuja la opción equivocada.)
    """
    for pagina in escritor.pages:
        dibujo = []
        recursos = pagina.get("/Resources")
        recursos = recursos.get_object() if recursos is not None else DictionaryObject()
        pagina[NameObject("/Resources")] = recursos
        xobjetos = recursos.get("/XObject")
        xobjetos = xobjetos.get_object() if xobjetos is not None else DictionaryObject()
        recursos[NameObject("/XObject")] = xobjetos

        for i, anotacion in enumerate(pagina.get("/Annots", None) or []):
            anotacion = anotacion.get_object()
            if anotacion.get("/Subtype") != "/Widget":
                continue
            if int(anotacion.get("/F", 0)) & 2:  # campo oculto
                continue
            normal = anotacion.get("/AP", {}).get("/N")
            if normal is None:
                continue
            normal_obj = normal.get_object()
            if not hasattr(normal_obj, "get_data"):  # casillas/opciones: un aspecto por estado
                estado = anotacion.get("/AS", "/Off")
                normal = normal_obj.get(estado)
                if normal is None:
                    continue
            flujo = normal.get_object()
            x1, y1, x2, y2 = (float(v) for v in anotacion["/Rect"])
            bx1, by1, bx2, by2 = (float(v) for v in flujo.get("/BBox", [0, 0, x2 - x1, y2 - y1]))
            ex = (x2 - x1) / (bx2 - bx1) if bx2 != bx1 else 1
            ey = (y2 - y1) / (by2 - by1) if by2 != by1 else 1
            nombre = f"/PdfToolkitCampo{i}"
            ref = flujo.indirect_reference
            xobjetos[NameObject(nombre)] = ref if ref is not None else escritor._add_object(flujo)
            dibujo.append(
                f"q {ex:.4f} 0 0 {ey:.4f} {min(x1, x2) - bx1 * ex:.4f} {min(y1, y2) - by1 * ey:.4f} cm {nombre} Do Q"
            )
        if dibujo:
            contenido = pagina.get_contents()
            datos = contenido.get_data() if contenido is not None else b""
            # El contenido original va entre q/Q para que no afecte a los campos dibujados
            flujo_nuevo = DecodedStreamObject()
            flujo_nuevo.set_data(b"q\n" + datos + b"\nQ\n" + "\n".join(dibujo).encode("latin-1") + b"\n")
            pagina.replace_contents(flujo_nuevo)

    escritor.remove_annotations(subtypes="/Widget")
    if "/AcroForm" in escritor._root_object:
        del escritor._root_object[NameObject("/AcroForm")]


def leer_valores_json(ruta: str | Path) -> dict[str, str | bool]:
    """Lee un JSON como {"Nombre": "Ana", "Acepto": true} para rellenar un formulario."""
    ruta = _comprobar_existe(ruta)
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8-sig"))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise PdfToolError(f"'{ruta.name}' no es un JSON válido: {e}") from e
    if not isinstance(datos, dict):
        raise PdfToolError('El JSON debe ser un objeto: {"campo": "valor", ...}')
    valores: dict[str, str | bool] = {}
    for nombre, valor in datos.items():
        if isinstance(valor, (dict, list)):
            raise PdfToolError(f"El valor de '{nombre}' debe ser texto, número o true/false.")
        valores[str(nombre)] = valor if isinstance(valor, bool) else ("" if valor is None else str(valor))
    return valores
