"""Tests de «Organizar páginas»: reordenar y eliminar (lógica, terminal e interfaz)."""

import os

import pytest

from pdftool import cli, core
from pdftool.core import PdfToolError

from .test_core import anchos, crear_pdf


# ---------- lógica ----------
def test_parsear_orden():
    assert core.parsear_orden("3, 1-2", 3) == [2, 0, 1]
    assert core.parsear_orden("2-", 4) == [1, 2, 3]


def test_organizar_reordena_y_quita(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=4, ancho=100)
    salida = core.organizar_paginas(doc, [3, 0, 2], tmp_path / "org.pdf")
    assert anchos(salida) == [103, 100, 102]


def test_organizar_rechaza_vacio_e_indices_fuera(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=2)
    with pytest.raises(PdfToolError):
        core.organizar_paginas(doc, [], tmp_path / "x.pdf")
    with pytest.raises(PdfToolError):
        core.organizar_paginas(doc, [0, 5], tmp_path / "x.pdf")


def test_reordenar_paginas(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=5, ancho=100)
    salida = core.reordenar_paginas(doc, "5, 1-2, 4", tmp_path / "r.pdf")
    assert anchos(salida) == [104, 100, 101, 103]


def test_eliminar_paginas(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=5, ancho=100)
    salida = core.eliminar_paginas(doc, "2, 4-", tmp_path / "e.pdf")
    assert anchos(salida) == [100, 102]


def test_eliminar_todas_da_error(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=2)
    with pytest.raises(PdfToolError):
        core.eliminar_paginas(doc, "1-2", tmp_path / "e.pdf")


def test_miniaturas(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=3, ancho=150)
    imgs = core.miniaturas(doc, alto=120)
    assert len(imgs) == 3
    assert all(img.height == 120 for img in imgs)
    assert imgs[0].width == 60  # 150x300 pt -> la mitad de ancho que de alto


# ---------- terminal ----------
def test_cli_reordenar(tmp_path, capsys):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=3, ancho=100)
    assert cli.main(["reordenar", str(doc), "3,1,2"]) == 0
    assert anchos(tmp_path / "doc_reordenado.pdf") == [102, 100, 101]
    assert "doc_reordenado.pdf" in capsys.readouterr().out


def test_cli_eliminar(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=3, ancho=100)
    salida = tmp_path / "sin.pdf"
    assert cli.main(["eliminar", str(doc), "2", "-o", str(salida)]) == 0
    assert anchos(salida) == [100, 102]


def test_cli_eliminar_salida_por_defecto_y_error(tmp_path, capsys):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=3)
    assert cli.main(["eliminar", str(doc), "1"]) == 0
    assert (tmp_path / "doc_sin_paginas.pdf").is_file()
    assert cli.main(["reordenar", str(doc), "9"]) == 1
    assert "Error" in capsys.readouterr().err


# ---------- interfaz ----------
@pytest.fixture(scope="module")
def app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets", exc_type=ImportError)
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


def _esperar():
    from PySide6.QtCore import QThreadPool
    from PySide6.QtWidgets import QApplication

    QThreadPool.globalInstance().waitForDone(10_000)
    QApplication.processEvents()


def test_organizar_desde_la_interfaz(app, tmp_path):
    from pdftool.gui import paginas

    doc = crear_pdf(tmp_path / "doc.pdf", paginas=4, ancho=100)
    p = paginas.PaginaOrganizar()
    p.entrada.fijar(doc)
    _esperar()
    assert p.cuadricula.count() == 4
    assert p.salida.ruta().endswith("doc_organizado.pdf")

    # quitar la página 2 y mover la última al principio
    p.cuadricula.item(1).setSelected(True)
    p.cuadricula.eliminar_seleccionadas()
    p.cuadricula.clearSelection()
    p.cuadricula.item(2).setSelected(True)
    p.cuadricula.mover_seleccionadas(-1)
    p.cuadricula.mover_seleccionadas(-1)
    p.cuadricula.mover_seleccionadas(-1)  # ya está al principio: no hace nada
    assert p.cuadricula.orden() == [3, 0, 2]
    assert "1 eliminada" in p.resumen.text()
    assert "era 4" in p.cuadricula.item(0).text()

    p.ejecutar()
    _esperar()
    assert anchos(tmp_path / "doc_organizado.pdf") == [103, 100, 102]
    assert "Listo" in p.estado.text()

    p.b_restaurar.click()
    _esperar()
    assert p.cuadricula.orden() == [0, 1, 2, 3]


def test_organizar_sin_paginas_avisa(app, tmp_path):
    from pdftool.gui import paginas

    doc = crear_pdf(tmp_path / "doc.pdf", paginas=2)
    p = paginas.PaginaOrganizar()
    p.entrada.fijar(doc)
    _esperar()
    p.cuadricula.selectAll()
    p.cuadricula.eliminar_seleccionadas()
    p.ejecutar()
    assert "todas las páginas" in p.estado.text()
