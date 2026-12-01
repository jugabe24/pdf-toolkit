"""
Tests de la lógica principal. Se ejecutan con:  pytest
Cada test crea sus propios archivos de prueba en una carpeta temporal.
"""

import pytest
from PIL import Image
from pypdf import PdfReader, PdfWriter

from pdftool import core
from pdftool.core import PdfToolError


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


# ---------- parsear_rangos ----------
def test_parsear_rangos_basico():
    assert core.parsear_rangos("1-3, 5", 10) == [[0, 1, 2], [4]]


def test_parsear_rangos_hasta_el_final():
    assert core.parsear_rangos("8-", 10) == [[7, 8, 9]]


@pytest.mark.parametrize("texto", ["0", "11", "5-3", "abc", "", "1-20"])
def test_parsear_rangos_invalidos(texto):
    with pytest.raises(PdfToolError):
        core.parsear_rangos(texto, 10)


# ---------- unir ----------
def test_unir_pdfs(tmp_path):
    a = crear_pdf(tmp_path / "a.pdf", paginas=2, ancho=100)
    b = crear_pdf(tmp_path / "b.pdf", paginas=3, ancho=500)
    salida = core.unir_pdfs([a, b], tmp_path / "unido.pdf")
    assert anchos(salida) == [100, 101, 500, 501, 502]


def test_unir_necesita_dos(tmp_path):
    a = crear_pdf(tmp_path / "a.pdf")
    with pytest.raises(PdfToolError):
        core.unir_pdfs([a], tmp_path / "x.pdf")


# ---------- separar / dividir / extraer ----------
def test_separar_pdf(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=4)
    creados = core.separar_pdf(doc, tmp_path / "salida")
    assert [c.name for c in creados] == [f"doc_p{i}.pdf" for i in range(1, 5)]
    assert all(core.contar_paginas(c) == 1 for c in creados)


def test_dividir_por_rangos(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=6)
    creados = core.dividir_por_rangos(doc, "1-2, 3-6", tmp_path / "salida")
    assert [core.contar_paginas(c) for c in creados] == [2, 4]
    assert creados[1].name == "doc_p3-6.pdf"


def test_extraer_paginas(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=5, ancho=100)
    salida = core.extraer_paginas(doc, "5, 1-2", tmp_path / "extracto.pdf")
    assert anchos(salida) == [104, 100, 101]


# ---------- rotar ----------
def test_rotar_solo_algunas(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=3)
    salida = core.rotar_paginas(doc, 90, tmp_path / "rotado.pdf", rangos="2")
    assert [p.rotation for p in PdfReader(salida).pages] == [0, 90, 0]


# ---------- imágenes <-> PDF ----------
def test_imagenes_a_pdf_incluye_png_transparente(tmp_path):
    jpg = tmp_path / "foto.jpg"
    Image.new("RGB", (400, 300), "red").save(jpg)
    png = tmp_path / "logo.png"
    Image.new("RGBA", (200, 200), (0, 0, 255, 128)).save(png)  # con transparencia

    salida = core.imagenes_a_pdf([jpg, png], tmp_path / "fotos.pdf")
    assert core.contar_paginas(salida) == 2


def test_imagenes_a_pdf_rechaza_otros_formatos(tmp_path):
    txt = tmp_path / "nota.txt"
    txt.write_text("hola")
    with pytest.raises(PdfToolError):
        core.imagenes_a_pdf([txt], tmp_path / "x.pdf")


def test_pdf_a_imagenes(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=2, ancho=144)
    creados = core.pdf_a_imagenes(doc, tmp_path / "imgs", formato="jpg", dpi=144)
    assert [c.name for c in creados] == ["doc_p1.jpg", "doc_p2.jpg"]
    with Image.open(creados[0]) as img:
        assert img.size == (288, 600)  # 144 pt a 144 dpi = 2 pulgadas = 288 px


# ---------- comprimir ----------
def crear_pdf_con_foto(ruta, lado_px=2400, dpi=300):
    """PDF de una página con una foto grande (ruido, que comprime mal) a 'dpi' ppp."""
    foto = Image.effect_noise((lado_px, lado_px), 40).convert("RGB")
    foto.save(ruta, "PDF", resolution=dpi)  # página de lado_px/dpi pulgadas
    return ruta


def test_comprimir_reduce_tamano_y_resolucion(tmp_path):
    doc = crear_pdf_con_foto(tmp_path / "foto.pdf")
    salida = core.comprimir_pdf(doc, tmp_path / "comprimido.pdf", nivel="media")
    assert salida.stat().st_size < doc.stat().st_size / 2
    assert core.contar_paginas(salida) == 1
    imagen = PdfReader(salida).pages[0].images[0].image
    assert imagen.size == (1200, 1200)  # 8 pulgadas a 150 ppp
    assert "→" in core.resumen_compresion(doc, salida)


def test_comprimir_niveles_mas_fuertes_ocupan_menos(tmp_path):
    doc = crear_pdf_con_foto(tmp_path / "foto.pdf")
    tamanos = [
        core.comprimir_pdf(doc, tmp_path / f"{n}.pdf", nivel=n).stat().st_size
        for n in ("baja", "media", "alta")
    ]
    assert tamanos[0] > tamanos[1] > tamanos[2]


def test_comprimir_no_empeora_un_pdf_ya_optimizado(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=3)
    salida = core.comprimir_pdf(doc, tmp_path / "comprimido.pdf")
    assert salida.stat().st_size <= doc.stat().st_size
    assert anchos(salida) == [200, 201, 202]


def test_comprimir_nivel_invalido(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf")
    with pytest.raises(PdfToolError):
        core.comprimir_pdf(doc, tmp_path / "x.pdf", nivel="maxima")


def test_tamano_legible():
    assert core.tamano_legible(500) == "500 bytes"
    assert core.tamano_legible(1536) == "1,5 KB"
    assert core.tamano_legible(3 * 1024 * 1024) == "3,0 MB"


# ---------- errores ----------
def test_archivo_inexistente(tmp_path):
    with pytest.raises(PdfToolError):
        core.contar_paginas(tmp_path / "no_existe.pdf")


def test_archivo_que_no_es_pdf(tmp_path):
    falso = tmp_path / "falso.pdf"
    falso.write_text("esto no es un pdf")
    with pytest.raises(PdfToolError):
        core.contar_paginas(falso)


# ---------- carpetas de salida ----------
def test_salida_crea_carpeta_padre(tmp_path):
    a = crear_pdf(tmp_path / "a.pdf", paginas=2)
    b = crear_pdf(tmp_path / "b.pdf", paginas=1)
    unido = core.unir_pdfs([a, b], tmp_path / "nueva" / "unido.pdf")
    extracto = core.extraer_paginas(a, "1", tmp_path / "otra" / "sub" / "extracto.pdf")
    rotado = core.rotar_paginas(a, 180, tmp_path / "rotados" / "rotado.pdf")
    assert core.contar_paginas(unido) == 3
    assert core.contar_paginas(extracto) == 1
    assert core.contar_paginas(rotado) == 2


# ---------- marca de agua ----------
def _tiene_marca(pagina):
    if pagina.get_contents() is None:
        return False
    xobjetos = pagina.get("/Resources", {}).get("/XObject", {})
    return "/PdfToolkitMarca" in xobjetos and b"/PdfToolkitMarca Do" in pagina.get_contents().get_data()


def test_marca_de_agua_texto_en_todas(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=3)
    salida = core.marca_de_agua(doc, tmp_path / "m.pdf", texto="BORRADOR")
    paginas = PdfReader(salida).pages
    assert all(_tiene_marca(p) for p in paginas)
    assert anchos(salida) == [200, 201, 202]  # el tamaño de página no cambia


def test_marca_de_agua_imagen_solo_en_algunas(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=3)
    logo = tmp_path / "logo.png"
    Image.new("RGBA", (40, 20), (255, 0, 0, 128)).save(logo)
    salida = core.marca_de_agua(doc, tmp_path / "m.pdf", imagen=logo,
                                posicion="abajo-derecha", rangos="2-3")
    assert [_tiene_marca(p) for p in PdfReader(salida).pages] == [False, True, True]


def test_marca_de_agua_mosaico_y_pagina_girada(tmp_path):
    escritor = PdfWriter()
    escritor.add_blank_page(width=300, height=200).rotate(90)
    with open(tmp_path / "doc.pdf", "wb") as f:
        escritor.write(f)
    salida = core.marca_de_agua(tmp_path / "doc.pdf", tmp_path / "m.pdf",
                                texto="X", posicion="mosaico", tamano=20)
    pagina = PdfReader(salida).pages[0]
    assert pagina.get_contents().get_data().count(b"/PdfToolkitMarca Do") > 4
    assert pagina.rotation == 0 and round(float(pagina.mediabox.width)) == 200


def test_marca_de_agua_se_ve_al_renderizar(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=1)
    salida = core.marca_de_agua(doc, tmp_path / "m.pdf", texto="MARCA", color="#000000",
                                opacidad=1, rotacion=0, tamano=30)
    imagenes = core.pdf_a_imagenes(salida, tmp_path / "img", dpi=72)
    pixeles = Image.open(imagenes[0]).convert("L")
    assert pixeles.getextrema()[0] < 100  # hay algo oscuro sobre la página en blanco


@pytest.mark.parametrize("opciones", [
    {},                                       # ni texto ni imagen
    {"texto": "A", "imagen": "logo.png"},     # los dos a la vez
    {"texto": "A", "opacidad": 0},
    {"texto": "A", "posicion": "en-medio"},
    {"texto": "A", "color": "nocolor"},
    {"texto": "A", "rangos": "9"},
    {"imagen": "no_existe.png"},
])
def test_marca_de_agua_errores(tmp_path, opciones):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=2)
    with pytest.raises(PdfToolError):
        core.marca_de_agua(doc, tmp_path / "m.pdf", **opciones)


# ---------- numerar páginas ----------
def textos(ruta):
    return [p.extract_text() for p in PdfReader(ruta).pages]


def test_numerar_paginas_por_defecto(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=3)
    salida = core.numerar_paginas(doc, tmp_path / "num.pdf")
    assert textos(salida) == ["Página 1 de 3", "Página 2 de 3", "Página 3 de 3"]
    assert anchos(salida) == [200, 201, 202]  # no cambia el tamaño de las páginas


def test_numerar_saltando_portada_y_empezando_en_otro_numero(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=4)
    salida = core.numerar_paginas(
        doc, tmp_path / "num.pdf", formato="{n}/{total}", rangos="2-", inicio=10
    )
    assert textos(salida) == ["", "10/12", "11/12", "12/12"]


def test_numerar_con_encabezado_y_pie(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=2, ancho=600)
    salida = core.numerar_paginas(
        doc, tmp_path / "num.pdf", formato="{n}", posicion="arriba-derecha",
        encabezado="Informe (año 2026) €", pie="Confidencial",
    )
    primera = textos(salida)[0]
    for trozo in ("Informe (año 2026) €", "1", "Confidencial"):
        assert trozo in primera


def test_numerar_pagina_girada(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=1)
    girado = core.rotar_paginas(doc, 90, tmp_path / "girado.pdf")
    salida = core.numerar_paginas(girado, tmp_path / "num.pdf", formato="{n}")
    pagina = PdfReader(salida).pages[0]
    assert pagina.extract_text() == "1"
    # Se ve igual que antes: apaisada
    assert (float(pagina.mediabox.width), float(pagina.mediabox.height)) == (300, 200)


@pytest.mark.parametrize("opciones", [
    {"posicion": "en-medio"},
    {"formato": "", "encabezado": "", "pie": ""},
    {"tamano": 200},
    {"rangos": "9"},
    {"pie": "日本語"},
])
def test_numerar_errores(tmp_path, opciones):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=2)
    with pytest.raises(PdfToolError):
        core.numerar_paginas(doc, tmp_path / "num.pdf", **opciones)
    assert not (tmp_path / "num.pdf").exists()


# ---------- proteger / quitar contraseña ----------
def test_proteger_y_quitar_contrasena(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf", paginas=3, ancho=100)
    protegido = core.proteger_pdf(doc, "secreta", tmp_path / "protegido.pdf")
    assert core.esta_protegido(protegido)
    assert not core.esta_protegido(doc)
    with pytest.raises(PdfToolError, match="protegido"):
        core.contar_paginas(protegido)

    libre = core.quitar_contrasena(protegido, "secreta", tmp_path / "libre.pdf")
    assert not core.esta_protegido(libre)
    assert anchos(libre) == [100, 101, 102]


def test_proteger_requiere_contrasena(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf")
    with pytest.raises(PdfToolError):
        core.proteger_pdf(doc, "", tmp_path / "x.pdf")


def test_quitar_contrasena_incorrecta(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf")
    protegido = core.proteger_pdf(doc, "secreta", tmp_path / "protegido.pdf")
    with pytest.raises(PdfToolError, match="no es correcta"):
        core.quitar_contrasena(protegido, "otra", tmp_path / "x.pdf")
    assert not (tmp_path / "x.pdf").exists()


def test_quitar_contrasena_a_pdf_sin_contrasena(tmp_path):
    doc = crear_pdf(tmp_path / "doc.pdf")
    with pytest.raises(PdfToolError, match="no está protegido"):
        core.quitar_contrasena(doc, "da igual", tmp_path / "x.pdf")
