"""
Tests de la extracción de texto (con y sin OCR).
El OCR real solo se prueba si Tesseract está instalado; el resto usa un OCR simulado.
"""

import os

import pypdfium2 as pdfium
import pytest
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from pdftool import cli, core
from pdftool.core import PdfToolError

from .test_core import crear_pdf


def crear_pdf_con_texto(ruta, textos):
    """Crea un PDF con una página por texto (texto digital, seleccionable)."""
    escritor = PdfWriter()
    fuente = escritor._add_object(DictionaryObject({
        NameObject("/Type"): NameObject("/Font"),
        NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica"),
    }))
    for texto in textos:
        pagina = escritor.add_blank_page(width=300, height=200)
        pagina[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): fuente})}
        )
        contenido = DecodedStreamObject()
        contenido.set_data(f"BT /F1 14 Tf 20 100 Td ({texto}) Tj ET".encode("latin-1"))
        pagina[NameObject("/Contents")] = escritor._add_object(contenido)
    with open(ruta, "wb") as f:
        escritor.write(f)
    return ruta


def crear_pdf_escaneado(ruta, tmp_path, texto="Hola mundo"):
    """Simula un escaneo: convierte una página con texto en una imagen y la mete en un PDF."""
    original = crear_pdf_con_texto(tmp_path / "_original.pdf", [texto])
    doc = pdfium.PdfDocument(original)
    imagen = tmp_path / "_escaneo.png"
    doc[0].render(scale=4).to_pil().save(imagen)
    doc.close()
    return core.imagenes_a_pdf([imagen], ruta)


@pytest.fixture
def ocr_simulado(monkeypatch):
    """Sustituye Tesseract por un OCR falso que siempre 'lee' el mismo texto."""
    llamadas = []
    monkeypatch.setattr(core, "comprobar_ocr", lambda idiomas=core.IDIOMAS_OCR: ("tesseract", idiomas))

    def falso(imagen, tesseract, idiomas):
        llamadas.append(idiomas)
        return "texto reconocido\n"

    monkeypatch.setattr(core, "ocr_imagen", falso)
    return llamadas


# ---------- Texto digital ----------
def test_extraer_texto_digital(tmp_path):
    doc = crear_pdf_con_texto(tmp_path / "doc.pdf", ["Hola mundo", "Segunda pagina"])
    salida = core.extraer_texto(doc, tmp_path / "doc.txt")
    texto = salida.read_text(encoding="utf-8")
    assert "===== Página 1 =====\nHola mundo" in texto
    assert "===== Página 2 =====\nSegunda pagina" in texto


def test_extraer_texto_solo_algunas_paginas(tmp_path):
    doc = crear_pdf_con_texto(tmp_path / "doc.pdf", ["uno", "dos", "tres"])
    texto = core.extraer_texto(doc, tmp_path / "t.txt", rangos="3, 1").read_text(encoding="utf-8")
    assert "Página 2" not in texto
    assert texto.index("tres") < texto.index("uno")  # respeta el orden pedido


def test_pdf_sin_texto_pide_activar_ocr(tmp_path):
    doc = crear_pdf(tmp_path / "blanco.pdf", paginas=2)
    with pytest.raises(PdfToolError, match="OCR"):
        core.extraer_texto(doc, tmp_path / "t.txt")
    assert not (tmp_path / "t.txt").exists()


def test_modo_ocr_invalido(tmp_path):
    doc = crear_pdf_con_texto(tmp_path / "doc.pdf", ["hola"])
    with pytest.raises(PdfToolError, match="Modo de OCR"):
        core.extraer_texto(doc, tmp_path / "t.txt", ocr="quizas")


def test_pdf_con_contrasena(tmp_path):
    doc = crear_pdf_con_texto(tmp_path / "doc.pdf", ["secreto"])
    escritor = PdfWriter(clone_from=doc)
    escritor.encrypt("clave")
    escritor.write(tmp_path / "cifrado.pdf")
    with pytest.raises(PdfToolError, match="contraseña"):
        core.extraer_texto(tmp_path / "cifrado.pdf", tmp_path / "t.txt")


# ---------- OCR (simulado) ----------
def test_ocr_auto_solo_en_paginas_escaneadas(tmp_path, ocr_simulado):
    digital = crear_pdf_con_texto(tmp_path / "digital.pdf", ["Texto digital"])
    blanco = crear_pdf(tmp_path / "blanco.pdf", paginas=1)
    mixto = core.unir_pdfs([digital, blanco], tmp_path / "mixto.pdf")
    texto = core.extraer_texto(mixto, tmp_path / "t.txt", ocr="auto").read_text(encoding="utf-8")
    assert "Texto digital" in texto
    assert "===== Página 2 =====\ntexto reconocido" in texto
    assert len(ocr_simulado) == 1  # solo la página sin texto


def test_ocr_siempre_en_todas(tmp_path, ocr_simulado):
    doc = crear_pdf_con_texto(tmp_path / "doc.pdf", ["uno", "dos"])
    texto = core.extraer_texto(doc, tmp_path / "t.txt", ocr="siempre").read_text(encoding="utf-8")
    assert texto.count("texto reconocido") == 2
    assert ocr_simulado == ["spa+eng", "spa+eng"]


def test_sin_tesseract_explica_como_instalarlo(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "buscar_tesseract", lambda: None)
    doc = crear_pdf(tmp_path / "blanco.pdf", paginas=1)
    with pytest.raises(PdfToolError, match="Tesseract") as error:
        core.extraer_texto(doc, tmp_path / "t.txt", ocr="auto")
    assert "Windows" in str(error.value)


def test_idiomas_que_faltan_se_omiten(monkeypatch):
    monkeypatch.setattr(core, "buscar_tesseract", lambda: "tesseract")
    monkeypatch.setattr(core, "idiomas_tesseract", lambda t: {"eng", "osd"})
    assert core.comprobar_ocr("spa+eng") == ("tesseract", "eng")
    monkeypatch.setattr(core, "idiomas_tesseract", lambda t: {"osd"})
    with pytest.raises(PdfToolError, match="idioma"):
        core.comprobar_ocr("spa+eng")


def test_tesseract_cmd_tiene_prioridad(tmp_path, monkeypatch):
    falso = tmp_path / "mi_tesseract"
    falso.write_text("")
    monkeypatch.setenv("TESSERACT_CMD", str(falso))
    assert core.buscar_tesseract() == str(falso)


# ---------- OCR real (solo si Tesseract está instalado) ----------
@pytest.mark.skipif(core.buscar_tesseract() is None, reason="Tesseract no está instalado")
def test_ocr_real_reconoce_un_escaneo(tmp_path):
    escaneo = crear_pdf_escaneado(tmp_path / "escaneo.pdf", tmp_path, "Hola mundo")
    texto = core.extraer_texto(escaneo, tmp_path / "t.txt", ocr="auto").read_text(encoding="utf-8")
    assert "Hola mundo" in texto


# ---------- Terminal ----------
def test_cli_texto_por_defecto_junto_al_original(tmp_path, capsys):
    doc = crear_pdf_con_texto(tmp_path / "doc.pdf", ["Hola"])
    assert cli.main(["texto", str(doc)]) == 0
    assert "Hola" in (tmp_path / "doc_texto.txt").read_text(encoding="utf-8")
    assert "doc_texto.txt" in capsys.readouterr().out


def test_cli_texto_con_ocr(tmp_path, ocr_simulado):
    doc = crear_pdf(tmp_path / "blanco.pdf", paginas=1)
    assert cli.main(["texto", str(doc), "--ocr", "auto", "-o", str(tmp_path / "s.txt")]) == 0
    assert "texto reconocido" in (tmp_path / "s.txt").read_text(encoding="utf-8")


def test_cli_texto_error_amigable(tmp_path, capsys):
    doc = crear_pdf(tmp_path / "blanco.pdf", paginas=1)
    assert cli.main(["texto", str(doc)]) == 1
    assert "Activa el OCR" in capsys.readouterr().err


# ---------- Interfaz ----------
def test_interfaz_extraer_texto(tmp_path):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets", exc_type=ImportError)
    from PySide6.QtCore import QThreadPool
    from PySide6.QtWidgets import QApplication

    from pdftool.gui import paginas

    QApplication.instance() or QApplication([])
    doc = crear_pdf_con_texto(tmp_path / "doc.pdf", ["Hola interfaz"])
    p = paginas.PaginaExtraerTexto()
    p.entrada.fijar(doc)
    assert p.salida.ruta().endswith("doc_texto.txt")
    p.ejecutar()
    QThreadPool.globalInstance().waitForDone(10_000)
    QApplication.processEvents()
    assert "Listo" in p.estado.text()
    assert "Hola interfaz" in (tmp_path / "doc_texto.txt").read_text(encoding="utf-8")


def test_interfaz_avisa_si_falta_tesseract(tmp_path, monkeypatch):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets", exc_type=ImportError)
    from PySide6.QtWidgets import QApplication

    from pdftool.gui import paginas

    QApplication.instance() or QApplication([])
    monkeypatch.setattr(core, "buscar_tesseract", lambda: None)
    p = paginas.PaginaExtraerTexto()
    p.entrada.fijar(crear_pdf(tmp_path / "doc.pdf", paginas=1))
    p.ocr.setCurrentIndex(1)
    p.ejecutar()
    assert "Tesseract" in p.estado.text()
    assert p.b_ejecutar.isEnabled()
