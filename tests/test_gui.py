"""
Tests básicos de la interfaz gráfica (sin mostrar ventanas).
Se saltan automáticamente si PySide6 no está instalado.
"""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6.QtWidgets", exc_type=ImportError)

from PySide6.QtCore import QThreadPool  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from pdftool import core  # noqa: E402
from pdftool.gui import paginas  # noqa: E402
from pdftool.gui.app import VentanaPrincipal  # noqa: E402

from .test_core import crear_pdf  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def esperar():
    QThreadPool.globalInstance().waitForDone(10_000)
    QApplication.processEvents()


def test_ventana_tiene_todas_las_paginas(app):
    v = VentanaPrincipal()
    assert v.navegacion.count() == len(paginas.PAGINAS) == v.paginas.count()
    v.navegacion.setCurrentRow(3)
    assert v.paginas.currentIndex() == 3


def test_unir_desde_la_interfaz(app, tmp_path):
    a = crear_pdf(tmp_path / "a.pdf", paginas=2)
    b = crear_pdf(tmp_path / "b.pdf", paginas=1)
    p = paginas.PaginaUnir()
    p.archivos.anadir([str(a), str(b)])
    assert p.salida.ruta().endswith("a_unido.pdf")  # se sugiere automáticamente
    p.ejecutar()
    esperar()
    assert core.contar_paginas(tmp_path / "a_unido.pdf") == 3
    assert "Listo" in p.estado.text()


def test_rotar_rellena_salida_e_info(app, tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=4)
    p = paginas.PaginaRotar()
    p.entrada.fijar(doc)
    assert "4 páginas" in p.info.text()
    assert p.salida.ruta().endswith("doc_rotado.pdf")
    p.rangos.setText("1")
    p.ejecutar()
    esperar()
    assert (tmp_path / "doc_rotado.pdf").is_file()


def test_errores_se_muestran_sin_romper(app, tmp_path):
    p = paginas.PaginaExtraer()
    p.ejecutar()  # sin PDF elegido
    assert "Elige" in p.estado.text()

    doc = crear_pdf(tmp_path / "doc.pdf", paginas=2)
    p.entrada.fijar(doc)
    p.rangos.setText("7")
    p.ejecutar()
    esperar()
    assert "✖" in p.estado.text()
    assert p.b_ejecutar.isEnabled()


def test_pdf_a_imagenes_desde_la_interfaz(app, tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=2)
    p = paginas.PaginaPdfAImagenes()
    p.entrada.fijar(doc)
    p.formato.setCurrentText("JPG")
    p.ejecutar()
    esperar()
    assert sorted(f.name for f in (tmp_path / "doc_imagenes").iterdir()) == ["doc_p1.jpg", "doc_p2.jpg"]


def test_marca_de_agua_desde_la_interfaz(app, tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=2)
    p = paginas.PaginaMarcaAgua()
    p.entrada.fijar(doc)
    assert p.salida.ruta().endswith("doc_marca.pdf")
    p.ejecutar()  # sin texto
    assert "texto" in p.estado.text()

    p.texto.setText("BORRADOR")
    p.posicion.setCurrentText("Repetida (mosaico)")
    p.ejecutar()
    esperar()
    assert "Listo" in p.estado.text()
    assert (tmp_path / "doc_marca.pdf").is_file()


def test_marca_de_agua_cambia_campos_segun_tipo(app, tmp_path):
    p = paginas.PaginaMarcaAgua()
    p.entrada.fijar(crear_pdf(tmp_path / "doc.pdf", paginas=1))
    p.tipo.setCurrentText("Imagen")
    assert p.tamano.suffix() == " % ancho" and p.rotacion.value() == 0
    p.ejecutar()
    assert "imagen" in p.estado.text()


def test_comprimir_desde_la_interfaz(app, tmp_path):
    from .test_core import crear_pdf_con_foto

    doc = crear_pdf_con_foto(tmp_path / "foto.pdf", lado_px=1200)
    p = paginas.PaginaComprimir()
    p.entrada.fijar(doc)
    assert p.salida.ruta().endswith("foto_comprimido.pdf")
    p.nivel.setCurrentIndex(2)  # alta
    p.ejecutar()
    esperar()
    assert (tmp_path / "foto_comprimido.pdf").stat().st_size < doc.stat().st_size
    assert "→" in p.estado.text()


def test_numerar_desde_la_interfaz(app, tmp_path):
    from pypdf import PdfReader

    doc = crear_pdf(tmp_path / "doc.pdf", paginas=2)
    p = paginas.PaginaNumerar()
    p.entrada.fijar(doc)
    assert p.salida.ruta().endswith("doc_numerado.pdf")
    p.formato.setCurrentText("{n} / {total}")
    p.encabezado.setText("Mi informe")
    p.ejecutar()
    esperar()
    textos = [pg.extract_text() for pg in PdfReader(tmp_path / "doc_numerado.pdf").pages]
    assert textos == ["Mi informe\n1 / 2", "Mi informe\n2 / 2"]


def test_proteger_y_quitar_desde_la_interfaz(app, tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=2)
    p = paginas.PaginaProteger()
    p.entrada.fijar(doc)
    assert p.salida.ruta().endswith("doc_protegido.pdf")
    p.contrasena.setText("clave")
    p.repetir.setText("otra")
    p.ejecutar()
    assert "no coinciden" in p.estado.text()
    p.repetir.setText("clave")
    p.ejecutar()
    esperar()
    protegido = tmp_path / "doc_protegido.pdf"
    assert core.esta_protegido(protegido)

    q = paginas.PaginaQuitarContrasena()
    q.entrada.fijar(protegido)
    assert "Protegido" in q.info.text()
    assert q.salida.ruta().endswith("doc_protegido_desbloqueado.pdf")
    q.contrasena.setText("clave")
    q.ejecutar()
    esperar()
    assert core.contar_paginas(tmp_path / "doc_protegido_desbloqueado.pdf") == 2


def test_ventana_baja_no_aplasta_los_campos(app):
    """Con poca altura la página se desplaza en vez de aplastar los campos."""
    from PySide6.QtWidgets import QAbstractSpinBox, QComboBox, QLineEdit

    v = VentanaPrincipal()
    v.setFixedSize(900, 420)
    v.show()
    for fila in range(v.navegacion.count()):
        v.navegacion.setCurrentRow(fila)
        QApplication.processEvents()
        pagina = v.paginas.currentWidget()
        for campo in pagina.findChildren(QLineEdit):
            interno = isinstance(campo.parent(), (QComboBox, QAbstractSpinBox))
            if campo.isVisible() and not interno:
                assert campo.height() >= campo.sizeHint().height(), type(pagina).__name__
    v.close()
    v.deleteLater()
    QApplication.processEvents()


def test_etiqueta_centrada_con_su_campo(app):
    p = paginas.PaginaOrganizar()
    p.show()
    QApplication.processEvents()
    etiqueta = p.formulario.labelForField(p.salida)
    assert abs(etiqueta.geometry().center().y() - p.salida.geometry().center().y()) <= 2
    assert p.salida.campo.height() == p.salida.b_elegir.height()
    p.close()
    p.deleteLater()
    QApplication.processEvents()
