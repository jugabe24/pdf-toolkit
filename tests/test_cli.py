"""
Tests de la línea de comandos. Se ejecutan con:  pytest
Llaman a cli.main() con una lista de argumentos, como si se escribieran en la terminal.
"""

import pytest
from PIL import Image
from pypdf import PdfReader, PdfWriter

from pdftool import __version__, cli, core


# ---------- Ayudantes para crear archivos de prueba ----------
def crear_pdf(ruta, paginas=3, ancho=200):
    """Crea un PDF de prueba con páginas en blanco. El ancho sirve para identificarlas."""
    escritor = PdfWriter()
    for i in range(paginas):
        escritor.add_blank_page(width=ancho + i, height=300)
    with open(ruta, "wb") as f:
        escritor.write(f)
    return ruta


def anchos(ruta):
    return [round(float(p.mediabox.width)) for p in PdfReader(ruta).pages]


def ejecutar(*args):
    """Ejecuta el CLI con argumentos (convertidos a texto) y devuelve el código de salida."""
    return cli.main([str(a) for a in args])


# ---------- unir ----------
def test_unir(tmp_path, capsys):
    a = crear_pdf(tmp_path / "a.pdf", paginas=2, ancho=100)
    b = crear_pdf(tmp_path / "b.pdf", paginas=1, ancho=500)
    salida = tmp_path / "unido.pdf"
    assert ejecutar("unir", a, b, "-o", salida) == 0
    assert anchos(salida) == [100, 101, 500]
    assert str(salida) in capsys.readouterr().out


def test_unir_salida_por_defecto(tmp_path):
    a = crear_pdf(tmp_path / "a.pdf", paginas=1)
    b = crear_pdf(tmp_path / "b.pdf", paginas=1)
    assert ejecutar("unir", a, b) == 0
    assert core.contar_paginas(tmp_path / "a_unido.pdf") == 2


# ---------- separar / dividir / extraer ----------
def test_separar(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=3)
    assert ejecutar("separar", doc, "-d", tmp_path / "out") == 0
    assert sorted(p.name for p in (tmp_path / "out").iterdir()) == [
        "doc_p1.pdf", "doc_p2.pdf", "doc_p3.pdf"
    ]


def test_separar_carpeta_por_defecto(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=2)
    assert ejecutar("separar", doc) == 0
    assert len(list((tmp_path / "doc_paginas").iterdir())) == 2


def test_dividir(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=5)
    assert ejecutar("dividir", doc, "1-3, 4-", "-d", tmp_path / "out") == 0
    assert core.contar_paginas(tmp_path / "out" / "doc_p1-3.pdf") == 3
    assert core.contar_paginas(tmp_path / "out" / "doc_p4-5.pdf") == 2


def test_extraer(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=7, ancho=100)
    salida = tmp_path / "extracto.pdf"
    assert ejecutar("extraer", doc, "1,3,5-7", "-o", salida) == 0
    assert anchos(salida) == [100, 102, 104, 105, 106]


# ---------- rotar ----------
def test_rotar_todas_por_defecto(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=2)
    assert ejecutar("rotar", doc, 90) == 0
    rotado = tmp_path / "doc_rotado.pdf"
    assert [p.rotation for p in PdfReader(rotado).pages] == [90, 90]


def test_rotar_algunas(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=3)
    salida = tmp_path / "r.pdf"
    assert ejecutar("rotar", doc, 180, "-p", "2-", "-o", salida) == 0
    assert [p.rotation for p in PdfReader(salida).pages] == [0, 180, 180]


# ---------- imágenes <-> PDF ----------
def test_imagenes_a_pdf(tmp_path):
    jpg = tmp_path / "foto.jpg"
    Image.new("RGB", (400, 300), "green").save(jpg)
    png = tmp_path / "logo.png"
    Image.new("RGBA", (200, 200), (0, 255, 0, 128)).save(png)
    salida = tmp_path / "fotos.pdf"
    assert ejecutar("imagenes-a-pdf", jpg, png, "-o", salida) == 0
    assert core.contar_paginas(salida) == 2


def test_pdf_a_imagenes(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=2, ancho=144)
    carpeta = tmp_path / "imgs"
    assert ejecutar("pdf-a-imagenes", doc, "-d", carpeta, "-f", "jpg", "--dpi", 72) == 0
    with Image.open(carpeta / "doc_p1.jpg") as img:
        assert img.size == (144, 300)
    assert (carpeta / "doc_p2.jpg").is_file()


# ---------- info / versión ----------
def test_comprimir(tmp_path, capsys):
    from .test_core import crear_pdf_con_foto

    doc = crear_pdf_con_foto(tmp_path / "foto.pdf")
    assert ejecutar("comprimir", doc, "-n", "alta") == 0
    salida = tmp_path / "foto_comprimido.pdf"
    assert salida.stat().st_size < doc.stat().st_size
    assert "→" in capsys.readouterr().out


def test_comprimir_nivel_invalido_falla(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf")
    with pytest.raises(SystemExit):
        ejecutar("comprimir", doc, "-n", "maxima")


def test_info(tmp_path, capsys):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=4)
    assert ejecutar("info", doc) == 0
    assert "doc.pdf: 4 páginas" in capsys.readouterr().out


def test_version(capsys):
    with pytest.raises(SystemExit) as salida:
        ejecutar("--version")
    assert salida.value.code == 0
    assert __version__ in capsys.readouterr().out


# ---------- errores ----------
def test_error_devuelve_1(tmp_path, capsys):
    assert ejecutar("info", tmp_path / "no_existe.pdf") == 1
    assert capsys.readouterr().err.startswith("Error: ")


def test_error_rango_invalido(tmp_path, capsys):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=2)
    assert ejecutar("extraer", doc, "5", "-o", tmp_path / "x.pdf") == 1
    assert "Error:" in capsys.readouterr().err


def test_sin_subcomando_falla():
    with pytest.raises(SystemExit) as salida:
        ejecutar()
    assert salida.value.code == 2


# ---------- marca-agua ----------
def test_marca_agua_texto(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=2)
    assert ejecutar("marca-agua", doc, "-t", "BORRADOR", "--opacidad", 50,
                    "--posicion", "mosaico", "-p", "2") == 0
    paginas = PdfReader(tmp_path / "doc_marca.pdf").pages
    marcadas = [p.get_contents() is not None and b"/PdfToolkitMarca" in p.get_contents().get_data()
                for p in paginas]
    assert marcadas == [False, True]


def test_marca_agua_imagen(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=1)
    logo = tmp_path / "logo.png"
    Image.new("RGB", (30, 30), "blue").save(logo)
    salida = tmp_path / "sal.pdf"
    assert ejecutar("marca-agua", doc, "-i", logo, "-s", 20, "-o", salida) == 0
    assert salida.is_file()


def test_marca_agua_sin_texto_ni_imagen(tmp_path, capsys):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=1)
    with pytest.raises(SystemExit):
        ejecutar("marca-agua", doc)


# ---------- numerar ----------
def test_numerar(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=3)
    assert ejecutar("numerar", doc, "-f", "{n}", "-i", "5", "--pie", "Borrador") == 0
    textos = [p.extract_text() for p in PdfReader(tmp_path / "doc_numerado.pdf").pages]
    assert textos == ["5\nBorrador", "6\nBorrador", "7\nBorrador"]


def test_numerar_posicion_no_valida(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=1)
    with pytest.raises(SystemExit):
        ejecutar("numerar", doc, "--posicion", "centro")


# ---------- proteger / quitar-contrasena ----------
def test_proteger_y_quitar_contrasena(tmp_path, capsys):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=2, ancho=100)
    assert ejecutar("proteger", doc, "-c", "clave") == 0
    protegido = tmp_path / "doc_protegido.pdf"
    assert PdfReader(protegido).is_encrypted

    assert ejecutar("quitar-contrasena", protegido, "-c", "mala") == 1
    assert "no es correcta" in capsys.readouterr().err

    assert ejecutar("quitar-contrasena", protegido, "-c", "clave") == 0
    assert anchos(tmp_path / "doc_protegido_desbloqueado.pdf") == [100, 101]


def test_proteger_pide_contrasena_si_no_se_da(tmp_path, monkeypatch, capsys):
    doc = crear_pdf(tmp_path / "doc.pdf")
    respuestas = iter(["uno", "dos"])
    monkeypatch.setattr(cli.getpass, "getpass", lambda _: next(respuestas))
    assert ejecutar("proteger", doc) == 1
    assert "no coinciden" in capsys.readouterr().err

    monkeypatch.setattr(cli.getpass, "getpass", lambda _: "igual")
    assert ejecutar("proteger", doc, "-o", tmp_path / "p.pdf") == 0
    assert PdfReader(tmp_path / "p.pdf").decrypt("igual")
