"""Una página (pantalla) por cada operación de PDF Toolkit."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSize, Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from pdftool import core, formularios, metadatos
from pdftool.core import PdfToolError

from . import tema, worker
from .miniaturas import CuadriculaPaginas
from .widgets import FILTRO_PDF, FILTRO_TXT, ListaArchivos, SelectorRuta, boton, filtro_imagenes


def _info_paginas(ruta: str) -> str:
    try:
        n = core.contar_paginas(ruta)
    except PdfToolError as e:
        return f"⚠ {e}"
    return f"{n} página{'s' if n != 1 else ''}"



class EtiquetaFila(QLabel):
    """
    Etiqueta de una fila de formulario centrada en vertical con su campo.

    QFormLayout coloca la etiqueta arriba cuando el campo es más alto que
    ella (p. ej. un campo con botón «Elegir…»). Esta etiqueta pide la misma
    altura que el campo, así el texto queda a media altura.
    """

    ALTURA_MAXIMA = 64  # con campos más altos (listas...) se queda arriba

    def __init__(self, texto: str, campo: QWidget):
        super().__init__(texto)
        self._campo = campo
        self.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

    def _ajustar(self, tam: QSize) -> QSize:
        try:
            alto = self._campo.sizeHint().height()
        except RuntimeError:  # el campo ya se destruyó (al cerrar)
            return tam
        if tam.height() < alto <= self.ALTURA_MAXIMA:
            tam.setHeight(alto)
        return tam

    def sizeHint(self) -> QSize:  # noqa: N802 (nombre de Qt)
        return self._ajustar(super().sizeHint())

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return self._ajustar(super().minimumSizeHint())


class PaginaBase(QWidget):
    """Estructura común: cabecera, tarjeta con formulario, botón y estado."""

    titulo = ""
    subtitulo = ""
    icono = ""
    texto_boton = "Ejecutar"

    def __init__(self):
        super().__init__()
        self._tarea = None
        self._ultima_salida: Path | None = None

        # Todo el contenido va dentro de un área desplazable: si la ventana es
        # más baja que el formulario (pantallas pequeñas o escalado de Windows
        # al 125-150 %), aparece una barra de desplazamiento en lugar de
        # aplastar los campos y cortar su texto.
        self.desplazamiento = QScrollArea()
        self.desplazamiento.setObjectName("desplazamiento_pagina")
        self.desplazamiento.setWidgetResizable(True)
        self.desplazamiento.setFrameShape(QFrame.NoFrame)
        self.desplazamiento.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        contenido = QWidget()
        contenido.setObjectName("contenido_pagina")
        self.desplazamiento.setWidget(contenido)
        exterior = QVBoxLayout(self)
        exterior.setContentsMargins(0, 0, 0, 0)
        exterior.addWidget(self.desplazamiento)

        capa = QVBoxLayout(contenido)
        capa.setContentsMargins(32, 28, 32, 28)
        capa.setSpacing(16)

        l_titulo = QLabel(f"{self.icono}  {self.titulo}".strip())
        l_titulo.setObjectName("titulo")
        l_sub = QLabel(self.subtitulo)
        l_sub.setObjectName("subtitulo")
        l_sub.setWordWrap(True)
        capa.addWidget(l_titulo)
        capa.addWidget(l_sub)

        self.tarjeta = QFrame()
        self.tarjeta.setObjectName("tarjeta")
        self.formulario = QFormLayout()
        self.formulario.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.formulario.setSpacing(12)
        capa_tarjeta = QVBoxLayout(self.tarjeta)
        capa_tarjeta.setContentsMargins(24, 24, 24, 24)
        capa_tarjeta.addLayout(self.formulario)
        capa.addWidget(self.tarjeta, 1)
        tema.sombra(self.tarjeta)

        self.construir()

        # Pie: botón de ejecutar, progreso y mensaje
        pie = QHBoxLayout()
        self.b_ejecutar = boton(self.texto_boton, "primario")
        self.b_ejecutar.clicked.connect(self.ejecutar)
        self.b_abrir = boton("📂 Abrir resultado")
        self.b_abrir.clicked.connect(self._abrir_resultado)
        self.b_abrir.hide()
        self.progreso = QProgressBar()
        self.progreso.setTextVisible(False)
        self.progreso.setMaximumWidth(220)
        self.progreso.hide()
        pie.addWidget(self.b_ejecutar)
        pie.addWidget(self.progreso)
        pie.addWidget(self.b_abrir)
        pie.addStretch(1)
        capa.addLayout(pie)

        self.estado = QLabel("")
        self.estado.setObjectName("estado")
        self.estado.setWordWrap(True)
        self.estado.setTextInteractionFlags(Qt.TextSelectableByMouse)
        capa.addWidget(self.estado)

    # ----- A implementar por cada página -----
    def construir(self) -> None:
        raise NotImplementedError

    def preparar(self):
        """Valida el formulario y devuelve una función sin argumentos que hace el trabajo."""
        raise NotImplementedError

    # ----- Utilidades -----
    def _fila(self, etiqueta: str, widget: QWidget) -> QWidget:
        if etiqueta:
            self.formulario.addRow(EtiquetaFila(etiqueta, widget), widget)
        else:
            self.formulario.addRow("", widget)
        return widget

    def _mostrar(self, mensaje: str, tipo: str) -> None:
        self.estado.setText(mensaje)
        self.estado.setProperty("tipo", tipo)  # el tema puede colorear por tipo
        self.estado.style().unpolish(self.estado)
        self.estado.style().polish(self.estado)
        tema.toast(self.window(), mensaje.splitlines()[0], tipo=tipo)

    def ejecutar(self) -> None:
        try:
            funcion = self.preparar()
        except PdfToolError as e:
            self._mostrar(str(e), "aviso")
            return
        self.b_ejecutar.setEnabled(False)
        self.b_abrir.hide()
        self.progreso.setRange(0, 0)  # indeterminada mientras trabaja
        self.progreso.show()
        self.estado.setText("Trabajando…")
        self._tarea = worker.lanzar(funcion, self._al_terminar, self._al_fallar)

    def _fin(self) -> None:
        self.b_ejecutar.setEnabled(True)
        self.progreso.setRange(0, 100)
        tema.animar_progreso(self.progreso, 100)
        self.progreso.hide()
        self._tarea = None

    def _al_terminar(self, resultado) -> None:
        self._fin()
        rutas = resultado if isinstance(resultado, list) else [resultado]
        rutas = [Path(r) for r in rutas]
        if not rutas:
            self._mostrar("No se ha creado ningún archivo.", "aviso")
            return
        self._ultima_salida = rutas[0] if len(rutas) == 1 else rutas[0].parent
        if len(rutas) == 1:
            msg = f"✔ Listo: {rutas[0]}"
        else:
            msg = f"✔ Listo: {len(rutas)} archivos creados en {rutas[0].parent}"
        self.b_abrir.show()
        self._mostrar(msg, "exito")

    def _al_fallar(self, mensaje: str) -> None:
        self._fin()
        self._mostrar(f"✖ {mensaje}", "error")

    def _abrir_resultado(self) -> None:
        if self._ultima_salida:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._ultima_salida)))


def _requerir(valor: str, mensaje: str) -> str:
    if not valor:
        raise PdfToolError(mensaje)
    return valor


class _PaginaUnPdf(PaginaBase):
    """Base para las operaciones que parten de un único PDF."""

    sufijo_salida = ""  # p. ej. "_rotado.pdf" o "_paginas" (carpeta)
    salida_es_carpeta = False
    filtro_salida = FILTRO_PDF

    def construir(self) -> None:
        self.entrada = SelectorRuta(SelectorRuta.ABRIR, FILTRO_PDF, "Elige o pega la ruta de un PDF")
        self._fila("PDF de origen", self.entrada)
        self.info = QLabel("")
        self.info.setObjectName("subtitulo")
        self._fila("", self.info)
        self.construir_opciones()
        modo = SelectorRuta.CARPETA if self.salida_es_carpeta else SelectorRuta.GUARDAR
        self.salida = SelectorRuta(modo, self.filtro_salida, "Se rellena automáticamente")
        self._fila("Carpeta de salida" if self.salida_es_carpeta else "Guardar como", self.salida)
        self.entrada.cambiada.connect(self._entrada_cambiada)

    def construir_opciones(self) -> None:
        pass

    def _entrada_cambiada(self, texto: str) -> None:
        ruta = Path(texto.strip().strip('"'))
        if not ruta.is_file():
            self.info.setText("")
            return
        self.info.setText(_info_paginas(str(ruta)))
        self.salida.fijar(ruta.with_name(ruta.stem + self.sufijo_salida))

    def _rutas(self) -> tuple[str, str]:
        entrada = _requerir(self.entrada.ruta(), "Elige primero un PDF de origen.")
        salida = _requerir(self.salida.ruta(), "Indica dónde guardar el resultado.")
        return entrada, salida


# --------------------------------------------------------------------------- #
class PaginaUnir(PaginaBase):
    titulo = "Unir PDFs"
    icono = "🔗"
    subtitulo = "Junta varios PDFs en uno solo. Arrastra los archivos y ordénalos como quieras."
    texto_boton = "Unir PDFs"

    def construir(self) -> None:
        self.archivos = ListaArchivos(FILTRO_PDF, {".pdf"}, "Arrastra aquí tus PDFs")
        self.formulario.addRow(self.archivos)
        self.salida = SelectorRuta(SelectorRuta.GUARDAR, FILTRO_PDF, "Ruta del PDF unido")
        self._fila("Guardar como", self.salida)
        self.archivos.cambiada.connect(self._sugerir)

    def _sugerir(self) -> None:
        rutas = self.archivos.rutas()
        if rutas and not self.salida.ruta():
            primera = Path(rutas[0])
            self.salida.fijar(primera.with_name(primera.stem + "_unido.pdf"))

    def preparar(self):
        rutas = self.archivos.rutas()
        if len(rutas) < 2:
            raise PdfToolError("Añade al menos dos PDFs para unir.")
        salida = _requerir(self.salida.ruta(), "Indica dónde guardar el PDF unido.")
        return lambda: core.unir_pdfs(rutas, salida)


class PaginaSeparar(_PaginaUnPdf):
    titulo = "Separar páginas"
    icono = "✂️"
    subtitulo = "Crea un PDF independiente por cada página del documento."
    texto_boton = "Separar"
    sufijo_salida = "_paginas"
    salida_es_carpeta = True

    def preparar(self):
        entrada, carpeta = self._rutas()
        return lambda: core.separar_pdf(entrada, carpeta)


class PaginaDividir(_PaginaUnPdf):
    titulo = "Dividir por rangos"
    icono = "📑"
    subtitulo = "Crea un PDF por cada rango. Ejemplo: «1-3, 4-10, 11-» genera tres archivos."
    texto_boton = "Dividir"
    sufijo_salida = "_partes"
    salida_es_carpeta = True

    def construir_opciones(self) -> None:
        self.rangos = QLineEdit()
        self.rangos.setPlaceholderText("1-3, 4-10, 11-")
        self._fila("Rangos", self.rangos)

    def preparar(self):
        entrada, carpeta = self._rutas()
        rangos = _requerir(self.rangos.text().strip(), "Escribe los rangos, por ejemplo 1-3, 4-")
        return lambda: core.dividir_por_rangos(entrada, rangos, carpeta)


class PaginaExtraer(_PaginaUnPdf):
    titulo = "Extraer páginas"
    icono = "📄"
    subtitulo = "Copia las páginas que elijas, en ese orden, a un PDF nuevo. Ejemplo: «1, 3, 5-7»."
    texto_boton = "Extraer"
    sufijo_salida = "_extracto.pdf"

    def construir_opciones(self) -> None:
        self.rangos = QLineEdit()
        self.rangos.setPlaceholderText("1, 3, 5-7")
        self._fila("Páginas", self.rangos)

    def preparar(self):
        entrada, salida = self._rutas()
        rangos = _requerir(self.rangos.text().strip(), "Escribe las páginas, por ejemplo 1, 3, 5-7")
        return lambda: core.extraer_paginas(entrada, rangos, salida)


class PaginaRotar(_PaginaUnPdf):
    titulo = "Rotar páginas"
    icono = "🔄"
    subtitulo = "Gira todas las páginas o solo las que indiques."
    texto_boton = "Rotar"
    sufijo_salida = "_rotado.pdf"

    GRADOS = {"90° a la derecha": 90, "180°": 180, "90° a la izquierda": 270}

    def construir_opciones(self) -> None:
        self.grados = QComboBox()
        self.grados.addItems(list(self.GRADOS))
        self._fila("Giro", self.grados)
        self.rangos = QLineEdit()
        self.rangos.setPlaceholderText("Vacío = todas las páginas (o p. ej. 2, 5-7)")
        self._fila("Páginas", self.rangos)

    def preparar(self):
        entrada, salida = self._rutas()
        grados = self.GRADOS[self.grados.currentText()]
        rangos = self.rangos.text().strip() or None
        return lambda: core.rotar_paginas(entrada, grados, salida, rangos=rangos)


class PaginaComprimir(_PaginaUnPdf):
    titulo = "Comprimir PDF"
    icono = "🗜️"
    subtitulo = (
        "Reduce el tamaño del PDF bajando la resolución de sus imágenes. "
        "Ideal para enviarlo por correo o subirlo a una web."
    )
    texto_boton = "Comprimir"
    sufijo_salida = "_comprimido.pdf"

    NIVELES = {
        "Baja (mejor calidad)": "baja",
        "Media (recomendada)": "media",
        "Alta (archivo más pequeño)": "alta",
    }
    _entrada_actual = ""

    def construir_opciones(self) -> None:
        self.nivel = QComboBox()
        self.nivel.addItems(list(self.NIVELES))
        self.nivel.setCurrentIndex(1)
        self._fila("Compresión", self.nivel)

    def preparar(self):
        entrada, salida = self._rutas()
        nivel = self.NIVELES[self.nivel.currentText()]
        self._entrada_actual = entrada
        return lambda: core.comprimir_pdf(entrada, salida, nivel=nivel)

    def _mostrar(self, mensaje: str, tipo: str) -> None:
        # Al terminar bien, añadimos cuánto ha bajado el tamaño
        if tipo == "exito" and self._ultima_salida:
            try:
                resumen = core.resumen_compresion(self._entrada_actual, self._ultima_salida)
                mensaje = f"{mensaje}\n{resumen}"
            except OSError:
                pass
        super()._mostrar(mensaje, tipo)


class PaginaNumerar(_PaginaUnPdf):
    titulo = "Numerar páginas"
    icono = "🔢"
    subtitulo = (
        "Añade el número de página y, si quieres, un encabezado o un pie. "
        "En los textos, {n} es el número de página y {total} el último."
    )
    texto_boton = "Numerar"
    sufijo_salida = "_numerado.pdf"

    FORMATOS = ["Página {n} de {total}", "{n}", "{n} / {total}", "- {n} -", "Sin número"]
    POSICIONES = {
        "Abajo, centrado": "abajo-centro",
        "Abajo, a la derecha": "abajo-derecha",
        "Abajo, a la izquierda": "abajo-izquierda",
        "Arriba, centrado": "arriba-centro",
        "Arriba, a la derecha": "arriba-derecha",
        "Arriba, a la izquierda": "arriba-izquierda",
    }

    def construir_opciones(self) -> None:
        self.formato = QComboBox()
        self.formato.setEditable(True)  # se puede escribir un formato propio
        self.formato.addItems(self.FORMATOS)
        self._fila("Formato", self.formato)
        self.posicion = QComboBox()
        self.posicion.addItems(list(self.POSICIONES))
        self._fila("Posición", self.posicion)
        self.inicio = QSpinBox()
        self.inicio.setRange(0, 99999)
        self.inicio.setValue(1)
        self._fila("Empezar en", self.inicio)
        self.rangos = QLineEdit()
        self.rangos.setPlaceholderText("Vacío = todas (o p. ej. 2- para saltar la portada)")
        self._fila("Páginas", self.rangos)
        self.encabezado = QLineEdit()
        self.encabezado.setPlaceholderText("Opcional, centrado arriba")
        self._fila("Encabezado", self.encabezado)
        self.pie = QLineEdit()
        self.pie.setPlaceholderText("Opcional, centrado abajo")
        self._fila("Pie", self.pie)
        self.tamano = QSpinBox()
        self.tamano.setRange(6, 36)
        self.tamano.setValue(10)
        self.tamano.setSuffix(" pt")
        self._fila("Tamaño de letra", self.tamano)

    def preparar(self):
        entrada, salida = self._rutas()
        formato = self.formato.currentText().strip()
        if formato == "Sin número":
            formato = ""
        opciones = dict(
            formato=formato,
            posicion=self.POSICIONES[self.posicion.currentText()],
            inicio=self.inicio.value(),
            rangos=self.rangos.text().strip() or None,
            encabezado=self.encabezado.text().strip(),
            pie=self.pie.text().strip(),
            tamano=self.tamano.value(),
        )
        if not (formato or opciones["encabezado"] or opciones["pie"]):
            raise PdfToolError("Elige un formato de número o escribe un encabezado o pie.")
        return lambda: core.numerar_paginas(entrada, salida, **opciones)


class PaginaImagenesAPdf(PaginaBase):
    titulo = "Imágenes a PDF"
    icono = "🖼️"
    subtitulo = "Convierte fotos o imágenes (JPG, PNG, WEBP…) en un PDF, una imagen por página."
    texto_boton = "Crear PDF"

    def construir(self) -> None:
        self.archivos = ListaArchivos(
            filtro_imagenes(), set(core.FORMATOS_IMAGEN), "Arrastra aquí tus imágenes"
        )
        self.formulario.addRow(self.archivos)
        self.salida = SelectorRuta(SelectorRuta.GUARDAR, FILTRO_PDF, "Ruta del PDF a crear")
        self._fila("Guardar como", self.salida)
        self.archivos.cambiada.connect(self._sugerir)

    def _sugerir(self) -> None:
        rutas = self.archivos.rutas()
        if rutas and not self.salida.ruta():
            self.salida.fijar(Path(rutas[0]).with_suffix(".pdf"))

    def preparar(self):
        rutas = self.archivos.rutas()
        if not rutas:
            raise PdfToolError("Añade al menos una imagen.")
        salida = _requerir(self.salida.ruta(), "Indica dónde guardar el PDF.")
        return lambda: core.imagenes_a_pdf(rutas, salida)


class PaginaPdfAImagenes(_PaginaUnPdf):
    titulo = "PDF a imágenes"
    icono = "🧩"
    subtitulo = "Guarda cada página del PDF como una imagen PNG o JPG."
    texto_boton = "Convertir"
    sufijo_salida = "_imagenes"
    salida_es_carpeta = True

    CALIDADES = {"Pantalla (72 ppp)": 72, "Normal (150 ppp)": 150, "Impresión (300 ppp)": 300}

    def construir_opciones(self) -> None:
        self.formato = QComboBox()
        self.formato.addItems(["PNG", "JPG"])
        self._fila("Formato", self.formato)
        self.calidad = QComboBox()
        self.calidad.addItems(list(self.CALIDADES))
        self.calidad.setCurrentIndex(1)
        self._fila("Calidad", self.calidad)

    def preparar(self):
        entrada, carpeta = self._rutas()
        formato = self.formato.currentText().lower()
        dpi = self.CALIDADES[self.calidad.currentText()]
        return lambda: core.pdf_a_imagenes(entrada, carpeta, formato=formato, dpi=dpi)


class PaginaMarcaAgua(_PaginaUnPdf):
    titulo = "Marca de agua"
    icono = "💧"
    subtitulo = "Estampa un texto (p. ej. «BORRADOR») o tu logo sobre las páginas, con la transparencia que quieras."
    texto_boton = "Añadir marca"
    sufijo_salida = "_marca.pdf"

    TIPOS = ["Texto", "Imagen"]
    COLORES = {"Gris": "#808080", "Rojo": "#c62828", "Azul": "#1565c0",
               "Verde": "#2e7d32", "Negro": "#000000"}
    POSICIONES = {
        "Centro": "centro", "Repetida (mosaico)": "mosaico",
        "Arriba": "arriba", "Abajo": "abajo",
        "Arriba izquierda": "arriba-izquierda", "Arriba derecha": "arriba-derecha",
        "Izquierda": "izquierda", "Derecha": "derecha",
        "Abajo izquierda": "abajo-izquierda", "Abajo derecha": "abajo-derecha",
    }

    @staticmethod
    def _numero(minimo: int, maximo: int, valor: int, sufijo: str) -> QSpinBox:
        caja = QSpinBox()
        caja.setRange(minimo, maximo)
        caja.setValue(valor)
        caja.setSuffix(sufijo)
        return caja

    def construir_opciones(self) -> None:
        self.tipo = QComboBox()
        self.tipo.addItems(self.TIPOS)
        self._fila("Tipo", self.tipo)

        self.texto = QLineEdit()
        self.texto.setPlaceholderText("CONFIDENCIAL")
        self._fila("Texto", self.texto)
        self.color = QComboBox()
        self.color.addItems(list(self.COLORES))
        self._fila("Color", self.color)
        self.imagen = SelectorRuta(SelectorRuta.ABRIR, filtro_imagenes(), "Elige un logo o imagen (mejor PNG)")
        self._fila("Imagen", self.imagen)

        self.posicion = QComboBox()
        self.posicion.addItems(list(self.POSICIONES))
        self._fila("Posición", self.posicion)

        # Tamaño, giro y opacidad en una sola fila para no alargar la tarjeta
        self.tamano = self._numero(4, 400, 60, " pt")
        self.rotacion = self._numero(-180, 180, 45, "°")
        self.opacidad = self._numero(5, 100, 30, " %")
        estilo = QWidget()
        capa = QHBoxLayout(estilo)
        capa.setContentsMargins(0, 0, 0, 0)
        for etiqueta, caja in (("Tamaño", self.tamano), ("Giro", self.rotacion),
                               ("Opacidad", self.opacidad)):
            capa.addWidget(QLabel(etiqueta))
            capa.addWidget(caja, 1)
        self._fila("Estilo", estilo)

        self.rangos = QLineEdit()
        self.rangos.setPlaceholderText("Vacío = todas las páginas (o p. ej. 1, 3-5)")
        self._fila("Páginas", self.rangos)

        self.tipo.currentTextChanged.connect(self._tipo_cambiado)
        self._tipo_cambiado(self.tipo.currentText())

    def _tipo_cambiado(self, tipo: str) -> None:
        es_texto = tipo == "Texto"
        for widget in (self.texto, self.color):
            self.formulario.setRowVisible(widget, es_texto)
        self.formulario.setRowVisible(self.imagen, not es_texto)
        # Con texto el tamaño es la letra en puntos; con imagen, % del ancho de página
        if es_texto:
            self.tamano.setRange(4, 400)
            self.tamano.setSuffix(" pt")
            self.tamano.setValue(60)
            self.rotacion.setValue(45)
        else:
            self.tamano.setRange(1, 100)
            self.tamano.setSuffix(" % ancho")
            self.tamano.setValue(50)
            self.rotacion.setValue(0)

    def preparar(self):
        entrada, salida = self._rutas()
        opciones = dict(
            opacidad=self.opacidad.value() / 100,
            posicion=self.POSICIONES[self.posicion.currentText()],
            rotacion=self.rotacion.value(),
            tamano=self.tamano.value(),
            rangos=self.rangos.text().strip() or None,
        )
        if self.tipo.currentText() == "Texto":
            opciones["texto"] = _requerir(self.texto.text().strip(), "Escribe el texto de la marca de agua.")
            opciones["color"] = self.COLORES[self.color.currentText()]
        else:
            opciones["imagen"] = _requerir(self.imagen.ruta(), "Elige la imagen de la marca de agua.")
        return lambda: core.marca_de_agua(entrada, salida, **opciones)


class PaginaExtraerTexto(_PaginaUnPdf):
    titulo = "Extraer texto"
    icono = "🔤"
    subtitulo = (
        "Guarda el texto del PDF en un archivo .txt. Para PDFs escaneados activa el OCR "
        "(reconoce español e inglés; necesita Tesseract instalado)."
    )
    texto_boton = "Extraer texto"
    sufijo_salida = "_texto.txt"
    filtro_salida = FILTRO_TXT

    MODOS_OCR = {
        "Sin OCR (solo texto digital)": "no",
        "OCR en páginas escaneadas": "auto",
        "OCR en todas las páginas": "siempre",
    }

    def construir_opciones(self) -> None:
        self.ocr = QComboBox()
        self.ocr.addItems(list(self.MODOS_OCR))
        self.ocr.setToolTip(
            "El OCR reconoce el texto de las páginas escaneadas (imágenes). Es más lento."
        )
        self._fila("OCR", self.ocr)
        self.rangos = QLineEdit()
        self.rangos.setPlaceholderText("Vacío = todas las páginas (o p. ej. 1-3, 5)")
        self._fila("Páginas", self.rangos)

    def preparar(self):
        entrada, salida = self._rutas()
        ocr = self.MODOS_OCR[self.ocr.currentText()]
        rangos = self.rangos.text().strip() or None
        if ocr != "no":
            core.comprobar_ocr()  # avisa al momento si falta Tesseract
        return lambda: core.extraer_texto(entrada, salida, ocr=ocr, rangos=rangos)


class PaginaOrganizar(_PaginaUnPdf):
    titulo = "Organizar páginas"
    icono = "🗂️"
    subtitulo = (
        "Arrastra las miniaturas para cambiar el orden. Selecciona páginas y pulsa "
        "«Eliminar» (o Supr) para quitarlas."
    )
    texto_boton = "Guardar PDF"
    sufijo_salida = "_organizado.pdf"

    def construir_opciones(self) -> None:
        self._ruta_cargada: str | None = None
        self._tarea_miniaturas = None
        self._total = 0

        self.cuadricula = CuadriculaPaginas()
        self.cuadricula.setMinimumHeight(270)
        self.cuadricula.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.cuadricula.cambiada.connect(self._actualizar_resumen)
        self.formulario.addRow(self.cuadricula)

        botones = QHBoxLayout()
        self.b_eliminar = boton("🗑 Eliminar", ayuda="Quitar las páginas seleccionadas (Supr)")
        self.b_antes = boton("◀", ayuda="Mover la selección una posición antes")
        self.b_despues = boton("▶", ayuda="Mover la selección una posición después")
        self.b_restaurar = boton("↺ Restaurar", ayuda="Volver al orden original con todas las páginas")
        for b in (self.b_eliminar, self.b_antes, self.b_despues, self.b_restaurar):
            botones.addWidget(b)
        botones.addStretch(1)
        self.resumen = QLabel("")
        self.resumen.setObjectName("subtitulo")
        botones.addWidget(self.resumen)
        self.formulario.addRow(botones)

        self.b_eliminar.clicked.connect(self.cuadricula.eliminar_seleccionadas)
        self.b_antes.clicked.connect(lambda: self.cuadricula.mover_seleccionadas(-1))
        self.b_despues.clicked.connect(lambda: self.cuadricula.mover_seleccionadas(1))
        self.b_restaurar.clicked.connect(self._cargar_miniaturas)

    def _entrada_cambiada(self, texto: str) -> None:
        super()._entrada_cambiada(texto)
        ruta = Path(texto.strip().strip('"'))
        if ruta.is_file() and str(ruta) != self._ruta_cargada:
            self._cargar_miniaturas()
        elif not ruta.is_file():
            self._ruta_cargada = None
            self.cuadricula.clear()
            self._actualizar_resumen()

    def _cargar_miniaturas(self) -> None:
        ruta = self.entrada.ruta()
        if not ruta or not Path(ruta).is_file():
            return
        self._ruta_cargada = ruta
        self.cuadricula.clear()
        self.resumen.setText("Cargando miniaturas…")
        self._tarea_miniaturas = worker.lanzar(
            lambda: (ruta, core.miniaturas(ruta)),
            self._miniaturas_listas,
            lambda msg: self._mostrar(f"✖ {msg}", "error"),
        )

    def _miniaturas_listas(self, resultado) -> None:
        ruta, imagenes = resultado
        self._tarea_miniaturas = None
        if ruta != self._ruta_cargada:  # el usuario cambió de PDF mientras tanto
            return
        self._total = len(imagenes)
        self.cuadricula.cargar(imagenes)

    def _actualizar_resumen(self) -> None:
        orden = self.cuadricula.orden()
        if not orden:
            self.resumen.setText("")
            return
        quitadas = self._total - len(orden)
        texto = f"{len(orden)} página{'s' if len(orden) != 1 else ''}"
        if quitadas > 0:
            texto += f" · {quitadas} eliminada{'s' if quitadas != 1 else ''}"
        self.resumen.setText(texto)

    def preparar(self):
        entrada, salida = self._rutas()
        if entrada != self._ruta_cargada:
            raise PdfToolError("Espera a que se carguen las miniaturas del PDF.")
        orden = self.cuadricula.orden()
        if not orden:
            raise PdfToolError("Has eliminado todas las páginas: no quedaría nada que guardar.")
        return lambda: core.organizar_paginas(entrada, orden, salida)


class PaginaFormulario(_PaginaUnPdf):
    titulo = "Rellenar formulario"
    icono = "📝"
    subtitulo = "Abre un PDF con formulario, escribe los valores de sus campos y guarda una copia rellenada."
    texto_boton = "Guardar rellenado"
    sufijo_salida = "_rellenado.pdf"

    SIN_ELEGIR = "(sin elegir)"

    def construir_opciones(self) -> None:
        self._entradas: dict[str, QWidget] = {}
        self._campos: dict[str, formularios.CampoFormulario] = {}
        self.contenedor = QWidget()
        self.capa_campos = QFormLayout(self.contenedor)
        self.capa_campos.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.capa_campos.setSpacing(10)
        self.desplazable = QScrollArea()
        self.desplazable.setWidgetResizable(True)
        self.desplazable.setFrameShape(QFrame.NoFrame)
        self.desplazable.setWidget(self.contenedor)
        self.desplazable.setMinimumHeight(160)
        self.formulario.addRow(self.desplazable)
        self.aplanar = QCheckBox("Aplanar (los campos quedan fijos y ya no se pueden editar)")
        self._fila("", self.aplanar)
        self._vaciar_campos("Elige un PDF para ver sus campos.")

    def _vaciar_campos(self, aviso: str = "") -> None:
        while self.capa_campos.rowCount():
            self.capa_campos.removeRow(0)
        self._entradas.clear()
        self._campos.clear()
        if aviso:
            etiqueta = QLabel(aviso)
            etiqueta.setObjectName("subtitulo")
            etiqueta.setWordWrap(True)
            self.capa_campos.addRow(etiqueta)

    def _entrada_cambiada(self, texto: str) -> None:
        super()._entrada_cambiada(texto)
        ruta = Path(texto.strip().strip('"'))
        if not ruta.is_file():
            self._vaciar_campos("Elige un PDF para ver sus campos.")
            return
        try:
            campos = formularios.leer_campos(ruta)
        except PdfToolError as e:
            self._vaciar_campos(f"⚠ {e}")
            return
        self._vaciar_campos()
        for campo in campos:
            self._campos[campo.nombre] = campo
            entrada = self._crear_entrada(campo)
            entrada.setEnabled(not campo.solo_lectura)
            self._entradas[campo.nombre] = entrada
            self.capa_campos.addRow(EtiquetaFila(campo.nombre, entrada), entrada)
        self.info.setText(self.info.text() + f" · {len(campos)} campo{'s' if len(campos) != 1 else ''}")

    def _crear_entrada(self, campo: formularios.CampoFormulario) -> QWidget:
        if campo.tipo == formularios.CASILLA:
            casilla = QCheckBox()
            casilla.setChecked(bool(campo.valor))
            return casilla
        if campo.tipo in (formularios.LISTA, formularios.RADIO):
            lista = QComboBox()
            lista.setEditable(campo.editable)
            lista.addItem(self.SIN_ELEGIR if not campo.editable else "")
            lista.addItems(campo.opciones)
            if campo.valor:
                if lista.findText(str(campo.valor)) < 0:
                    lista.addItem(str(campo.valor))
                lista.setCurrentText(str(campo.valor))
            return lista
        linea = QLineEdit(str(campo.valor))
        return linea

    def valores(self) -> dict[str, str | bool]:
        """Valores escritos en la pantalla (solo los campos que se pueden editar)."""
        resultado: dict[str, str | bool] = {}
        for nombre, entrada in self._entradas.items():
            if self._campos[nombre].solo_lectura:
                continue
            if isinstance(entrada, QCheckBox):
                resultado[nombre] = entrada.isChecked()
            elif isinstance(entrada, QComboBox):
                texto = entrada.currentText()
                resultado[nombre] = "" if texto == self.SIN_ELEGIR else texto
            else:
                resultado[nombre] = entrada.text()
        return resultado

    def preparar(self):
        entrada, salida = self._rutas()
        if not self._entradas:
            raise PdfToolError("Este PDF no tiene campos de formulario para rellenar.")
        valores = self.valores()
        aplanar = self.aplanar.isChecked()
        return lambda: formularios.rellenar_formulario(entrada, valores, salida, aplanar=aplanar)


class PaginaProteger(_PaginaUnPdf):
    titulo = "Proteger con contraseña"
    icono = "🔒"
    subtitulo = "Crea una copia del PDF que pide contraseña para abrirse (cifrado AES-256)."
    texto_boton = "Proteger"
    sufijo_salida = "_protegido.pdf"

    def construir_opciones(self) -> None:
        self.contrasena = QLineEdit()
        self.contrasena.setEchoMode(QLineEdit.Password)
        self.contrasena.setPlaceholderText("Contraseña")
        self._fila("Contraseña", self.contrasena)
        self.repetir = QLineEdit()
        self.repetir.setEchoMode(QLineEdit.Password)
        self.repetir.setPlaceholderText("Repite la contraseña")
        self._fila("Repetir", self.repetir)

    def preparar(self):
        entrada, salida = self._rutas()
        contrasena = _requerir(self.contrasena.text(), "Escribe una contraseña.")
        if contrasena != self.repetir.text():
            raise PdfToolError("Las contraseñas no coinciden.")
        return lambda: core.proteger_pdf(entrada, contrasena, salida)


class PaginaQuitarContrasena(_PaginaUnPdf):
    titulo = "Quitar contraseña"
    icono = "🔓"
    subtitulo = "Crea una copia sin contraseña de un PDF protegido. Necesitas saber la contraseña."
    texto_boton = "Quitar contraseña"
    sufijo_salida = "_desbloqueado.pdf"

    def construir_opciones(self) -> None:
        self.contrasena = QLineEdit()
        self.contrasena.setEchoMode(QLineEdit.Password)
        self.contrasena.setPlaceholderText("Contraseña actual del PDF")
        self._fila("Contraseña", self.contrasena)

    def _entrada_cambiada(self, texto: str) -> None:
        super()._entrada_cambiada(texto)
        ruta = Path(texto.strip().strip('"'))
        if not ruta.is_file():
            return
        try:
            protegido = core.esta_protegido(ruta)
        except PdfToolError as e:
            self.info.setText(f"⚠ {e}")
            return
        self.info.setText("🔒 Protegido con contraseña" if protegido else "⚠ Este PDF no tiene contraseña")

    def preparar(self):
        entrada, salida = self._rutas()
        contrasena = _requerir(self.contrasena.text(), "Escribe la contraseña del PDF.")
        return lambda: core.quitar_contrasena(entrada, contrasena, salida)


class PaginaMetadatos(_PaginaUnPdf):
    titulo = "Editar metadatos"
    icono = "🏷️"
    subtitulo = (
        "Cambia el título, el autor y otros datos guardados dentro del PDF. "
        "Deja un campo vacío para borrarlo."
    )
    texto_boton = "Guardar metadatos"
    sufijo_salida = "_metadatos.pdf"

    def construir_opciones(self) -> None:
        self.campos: dict[str, QLineEdit] = {}
        for campo, etiqueta in metadatos.ETIQUETAS.items():
            caja = QLineEdit()
            caja.setPlaceholderText("(vacío)")
            self.campos[campo] = caja
            self._fila(etiqueta, caja)
        self.borrar_todo = QCheckBox("Borrar todos los metadatos (también fechas y programa productor)")
        self.borrar_todo.toggled.connect(self._borrar_todo_cambiado)
        self._fila("", self.borrar_todo)

    def _borrar_todo_cambiado(self, marcado: bool) -> None:
        for caja in self.campos.values():
            caja.setEnabled(not marcado)

    def _entrada_cambiada(self, texto: str) -> None:
        super()._entrada_cambiada(texto)
        ruta = Path(texto.strip().strip('"'))
        if not ruta.is_file():
            return
        try:
            actuales = metadatos.leer_metadatos(ruta)
        except PdfToolError:
            return  # el aviso ya aparece en la línea de información
        for campo, caja in self.campos.items():
            caja.setText(actuales[campo])

    def preparar(self):
        entrada, salida = self._rutas()
        if self.borrar_todo.isChecked():
            return lambda: metadatos.editar_metadatos(entrada, salida, borrar_todo=True)
        cambios = {campo: caja.text() for campo, caja in self.campos.items()}
        return lambda: metadatos.editar_metadatos(entrada, salida, cambios)


PAGINAS = [
    PaginaUnir,
    PaginaSeparar,
    PaginaDividir,
    PaginaExtraer,
    PaginaRotar,
    PaginaOrganizar,
    PaginaComprimir,
    PaginaNumerar,
    PaginaImagenesAPdf,
    PaginaPdfAImagenes,
    PaginaFormulario,
    PaginaProteger,
    PaginaQuitarContrasena,
    PaginaMetadatos,
    PaginaMarcaAgua,
    PaginaExtraerTexto,
]
