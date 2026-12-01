"""Tests de rellenar formularios PDF: lógica, terminal e interfaz."""

import json
import os

import pypdfium2 as pdfium
import pytest
from pypdf import PdfReader

from pdftool import cli, formularios
from pdftool.core import PdfToolError

from .test_core import crear_pdf
from .formulario_prueba import crear_formulario


@pytest.fixture
def formulario(tmp_path):
    return crear_formulario(tmp_path / "solicitud.pdf")


def valores_de(ruta):
    return {c.nombre: c.valor for c in formularios.leer_campos(ruta)}


def oscuro(ruta, x, y_pdf, alto_pagina=400):
    """True si hay algo dibujado en ese punto de la página (coordenadas PDF)."""
    imagen = pdfium.PdfDocument(ruta)[0].render(scale=1).to_pil().convert("L")
    return imagen.getpixel((x, alto_pagina - y_pdf)) < 128


# ---------- Lógica ----------
def test_leer_campos(formulario):
    campos = {c.nombre: c for c in formularios.leer_campos(formulario)}
    assert list(campos) == ["Nombre", "Acepto", "Pais", "Talla"]
    assert campos["Nombre"].tipo == formularios.TEXTO
    assert campos["Acepto"].tipo == formularios.CASILLA and campos["Acepto"].valor is False
    assert campos["Pais"].tipo == formularios.LISTA
    assert campos["Pais"].opciones == ["España", "México", "Chile"]
    assert campos["Pais"].valor == "España"
    assert campos["Talla"].tipo == formularios.RADIO and campos["Talla"].opciones == ["S", "M"]


def test_pdf_sin_formulario(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf")
    with pytest.raises(PdfToolError, match="no tiene campos"):
        formularios.leer_campos(doc)


def test_rellenar_todos_los_tipos(formulario, tmp_path):
    salida = formularios.rellenar_formulario(
        formulario,
        {"Nombre": "Ana Pérez", "Acepto": True, "Pais": "Chile", "Talla": "M"},
        tmp_path / "rellenado.pdf",
    )
    assert valores_de(salida) == {
        "Nombre": "Ana Pérez", "Acepto": True, "Pais": "Chile", "Talla": "M",
    }
    # El original no se toca
    assert valores_de(formulario)["Nombre"] == ""


def test_rellenar_solo_algunos_campos(formulario, tmp_path):
    salida = formularios.rellenar_formulario(formulario, {"Acepto": "sí"}, tmp_path / "r.pdf")
    valores = valores_de(salida)
    assert valores["Acepto"] is True
    assert valores["Pais"] == "España"


@pytest.mark.parametrize(
    "valores, mensaje",
    [
        ({"Apellido": "X"}, "no tiene estos campos"),
        ({"Pais": "Francia"}, "no es una opción"),
        ({"Talla": "XL"}, "no es una opción"),
        ({"Acepto": "quizá"}, "casilla"),
    ],
)
def test_valores_no_validos(formulario, tmp_path, valores, mensaje):
    with pytest.raises(PdfToolError, match=mensaje):
        formularios.rellenar_formulario(formulario, valores, tmp_path / "r.pdf")


@pytest.mark.parametrize("talla, marcado, vacio", [("S", 22, 52), ("M", 52, 22)])
def test_aplanar(formulario, tmp_path, talla, marcado, vacio):
    salida = formularios.rellenar_formulario(
        formulario, {"Nombre": "Ana", "Acepto": True, "Talla": talla},
        tmp_path / "plano.pdf", aplanar=True,
    )
    lector = PdfReader(salida)
    assert not lector.get_fields()  # ya no hay formulario
    assert "Ana" in lector.pages[0].extract_text()
    assert "España" in lector.pages[0].extract_text()  # también los campos no tocados
    assert oscuro(salida, 26, 306)  # casilla marcada
    assert oscuro(salida, marcado + 4, 226)  # la opción elegida...
    assert not oscuro(salida, vacio + 4, 226)  # ...y no la otra


def test_leer_valores_json(tmp_path):
    archivo = tmp_path / "v.json"
    archivo.write_text(json.dumps({"Nombre": "Ana", "Edad": 30, "Acepto": True}), encoding="utf-8")
    assert formularios.leer_valores_json(archivo) == {"Nombre": "Ana", "Edad": "30", "Acepto": True}
    archivo.write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(PdfToolError, match="objeto"):
        formularios.leer_valores_json(archivo)
    archivo.write_text("{roto", encoding="utf-8")
    with pytest.raises(PdfToolError, match="JSON válido"):
        formularios.leer_valores_json(archivo)


# ---------- Terminal ----------
def test_cli_campos(formulario, capsys):
    assert cli.main(["campos", str(formulario)]) == 0
    salida = capsys.readouterr().out
    assert "Pais (lista) [España | México | Chile]: España" in salida
    assert "Acepto (casilla): no" in salida


def test_cli_rellenar_con_json(formulario, tmp_path):
    datos = tmp_path / "datos.json"
    datos.write_text(json.dumps({"Nombre": "Luis", "Acepto": True}), encoding="utf-8")
    assert cli.main(["rellenar", str(formulario), "-j", str(datos), "-v", "Talla=S"]) == 0
    resultado = tmp_path / "solicitud_rellenado.pdf"
    valores = valores_de(resultado)
    assert (valores["Nombre"], valores["Acepto"], valores["Talla"]) == ("Luis", True, "S")


def test_cli_rellenar_aplanado_y_errores(formulario, tmp_path, capsys):
    salida = tmp_path / "plano.pdf"
    assert cli.main(["rellenar", str(formulario), "-v", "Nombre=Eva", "--aplanar", "-o", str(salida)]) == 0
    assert not PdfReader(salida).get_fields()

    assert cli.main(["rellenar", str(formulario)]) == 1
    assert cli.main(["rellenar", str(formulario), "-v", "sin-igual"]) == 1
    assert cli.main(["rellenar", str(formulario), "-v", "Nope=1"]) == 1
    assert "no tiene estos campos" in capsys.readouterr().err


# ---------- Interfaz ----------
def test_interfaz_rellena_formulario(formulario, tmp_path):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets", exc_type=ImportError)
    from PySide6.QtCore import QThreadPool
    from PySide6.QtWidgets import QApplication

    from pdftool.gui import paginas

    QApplication.instance() or QApplication([])
    p = paginas.PaginaFormulario()
    p.ejecutar()
    assert "Elige" in p.estado.text()

    p.entrada.fijar(formulario)
    assert "4 campos" in p.info.text()
    assert p.salida.ruta().endswith("solicitud_rellenado.pdf")
    p._entradas["Nombre"].setText("Marta")
    p._entradas["Acepto"].setChecked(True)
    p._entradas["Pais"].setCurrentText("México")
    p._entradas["Talla"].setCurrentText("M")
    p.aplanar.setChecked(False)
    p.ejecutar()
    QThreadPool.globalInstance().waitForDone(10_000)
    QApplication.processEvents()
    assert "Listo" in p.estado.text(), p.estado.text()
    assert valores_de(tmp_path / "solicitud_rellenado.pdf") == {
        "Nombre": "Marta", "Acepto": True, "Pais": "México", "Talla": "M",
    }

    # Un PDF sin formulario muestra un aviso en lugar de campos
    p.entrada.fijar(crear_pdf(tmp_path / "normal.pdf"))
    p.ejecutar()
    assert "no tiene campos" in p.estado.text()
