"""Tests de ver y editar metadatos (lógica, terminal e interfaz)."""

import os

import pytest
from pypdf import PdfReader, PdfWriter

from pdftool import cli, metadatos
from pdftool.core import PdfToolError

from .test_core import crear_pdf


def crear_pdf_con_metadatos(ruta, **info):
    escritor = PdfWriter()
    escritor.add_blank_page(width=200, height=300)
    escritor.add_blank_page(width=201, height=300)
    escritor.add_metadata({"/Title": "Viejo", "/Author": "Ana", "/CreationDate": "D:20200101", **info})
    with open(ruta, "wb") as f:
        escritor.write(f)
    return ruta


# ---------- lógica ----------
def test_leer_metadatos(tmp_path):
    doc = crear_pdf_con_metadatos(tmp_path / "doc.pdf", **{"/Keywords": "a, b"})
    datos = metadatos.leer_metadatos(doc)
    assert datos == {
        "titulo": "Viejo",
        "autor": "Ana",
        "asunto": "",
        "palabras_clave": "a, b",
        "creador": "",
    }


def test_leer_pdf_sin_metadatos(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf")
    assert set(metadatos.leer_metadatos(doc)) == set(metadatos.CAMPOS)


def test_editar_cambia_borra_y_conserva(tmp_path):
    doc = crear_pdf_con_metadatos(tmp_path / "doc.pdf")
    salida = metadatos.editar_metadatos(
        doc, tmp_path / "out.pdf", {"titulo": "Informe ñ", "autor": "", "asunto": "Ventas"}
    )
    lector = PdfReader(salida)
    assert len(lector.pages) == 2
    assert lector.metadata["/Title"] == "Informe ñ"
    assert "/Author" not in lector.metadata  # vacío = borrar
    assert lector.metadata["/Subject"] == "Ventas"
    assert lector.metadata["/CreationDate"] == "D:20200101"  # lo no tocado se conserva


def test_none_deja_el_campo_igual(tmp_path):
    doc = crear_pdf_con_metadatos(tmp_path / "doc.pdf")
    metadatos.editar_metadatos(doc, tmp_path / "out.pdf", {"titulo": None, "creador": "Yo"})
    datos = metadatos.leer_metadatos(tmp_path / "out.pdf")
    assert datos["titulo"] == "Viejo" and datos["creador"] == "Yo"


def test_borrar_todo(tmp_path):
    doc = crear_pdf_con_metadatos(tmp_path / "doc.pdf")
    metadatos.editar_metadatos(doc, tmp_path / "limpio.pdf", borrar_todo=True)
    assert not PdfReader(tmp_path / "limpio.pdf").metadata

    metadatos.editar_metadatos(doc, tmp_path / "solo.pdf", {"titulo": "Nuevo"}, borrar_todo=True)
    assert dict(PdfReader(tmp_path / "solo.pdf").metadata) == {"/Title": "Nuevo"}


def test_editar_errores(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf")
    with pytest.raises(PdfToolError, match="desconocido"):
        metadatos.editar_metadatos(doc, tmp_path / "out.pdf", {"color": "rojo"})
    with pytest.raises(PdfToolError, match="No se encuentra"):
        metadatos.leer_metadatos(tmp_path / "no_existe.pdf")


# ---------- terminal ----------
def test_cli_muestra_metadatos(tmp_path, capsys):
    doc = crear_pdf_con_metadatos(tmp_path / "doc.pdf")
    assert cli.main(["metadatos", str(doc)]) == 0
    out = capsys.readouterr().out
    assert "Título: Viejo" in out and "Asunto: (vacío)" in out
    assert not (tmp_path / "doc_metadatos.pdf").exists()


def test_cli_edita_metadatos(tmp_path):
    doc = crear_pdf_con_metadatos(tmp_path / "doc.pdf")
    assert cli.main(["metadatos", str(doc), "--titulo", "Nuevo", "--palabras-clave", "x", "--autor", ""]) == 0
    datos = metadatos.leer_metadatos(tmp_path / "doc_metadatos.pdf")
    assert datos["titulo"] == "Nuevo" and datos["palabras_clave"] == "x" and datos["autor"] == ""


def test_cli_borrar_todo(tmp_path):
    doc = crear_pdf_con_metadatos(tmp_path / "doc.pdf")
    salida = tmp_path / "limpio.pdf"
    assert cli.main(["metadatos", str(doc), "--borrar-todo", "-o", str(salida)]) == 0
    assert not PdfReader(salida).metadata


# ---------- interfaz ----------
def test_interfaz_metadatos(tmp_path):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets", exc_type=ImportError)
    from PySide6.QtCore import QThreadPool
    from PySide6.QtWidgets import QApplication

    from pdftool.gui import paginas

    QApplication.instance() or QApplication([])
    doc = crear_pdf_con_metadatos(tmp_path / "doc.pdf")
    p = paginas.PaginaMetadatos()
    p.entrada.fijar(doc)
    assert p.campos["titulo"].text() == "Viejo"  # se cargan los actuales
    assert p.salida.ruta().endswith("doc_metadatos.pdf")

    p.campos["titulo"].setText("Desde la app")
    p.ejecutar()
    QThreadPool.globalInstance().waitForDone(10_000)
    QApplication.processEvents()
    assert "Listo" in p.estado.text()
    assert metadatos.leer_metadatos(tmp_path / "doc_metadatos.pdf")["titulo"] == "Desde la app"

    p.borrar_todo.setChecked(True)
    assert not p.campos["autor"].isEnabled()
