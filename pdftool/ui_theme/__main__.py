"""
Escaparate del tema: muestra todos los componentes estilizados.

    python -m pdftool.ui_theme             # abre la ventana de demostración
    python -m pdftool.ui_theme --captura carpeta   # guarda capturas PNG y sale
"""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from . import SIDEBAR_ANCHO, aplicar_tema, animar_progreso, marcar_estado, pulso, toast, zona_soltar

PAGINAS = [
    ("⧉", "Unir PDFs"),
    ("✂", "Separar"),
    ("☰", "Dividir por rangos"),
    ("⇲", "Extraer páginas"),
    ("↻", "Rotar"),
    ("▣", "Imágenes → PDF"),
    ("◫", "PDF → imágenes"),
]


def _cabecera(titulo: str, subtitulo: str) -> list[QLabel]:
    t = QLabel(titulo)
    t.setObjectName("titulo")
    s = QLabel(subtitulo)
    s.setObjectName("subtitulo")
    s.setWordWrap(True)
    return [t, s]


class Demo(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("PDF Toolkit · tema verde")
        self.resize(1080, 700)

        central = QWidget()
        fila = QHBoxLayout(central)
        fila.setContentsMargins(0, 0, 0, 0)
        fila.setSpacing(0)

        # ---- barra lateral --------------------------------------------------
        barra = QWidget()
        barra.setObjectName("barra_lateral")
        barra.setAttribute(Qt.WA_StyledBackground, True)
        barra.setFixedWidth(SIDEBAR_ANCHO)
        col = QVBoxLayout(barra)
        col.setContentsMargins(16, 22, 16, 18)
        marca = QLabel("PDF Toolkit")
        marca.setObjectName("marca")
        lema = QLabel("Tus PDFs, sin salir de tu equipo")
        lema.setObjectName("ayuda")
        lema.setStyleSheet("color: #8FBFA4;")
        col.addWidget(marca)
        col.addWidget(lema)
        col.addSpacing(14)
        self.nav = QListWidget()
        self.nav.setObjectName("navegacion")
        for icono, nombre in PAGINAS:
            QListWidgetItem(f"{icono}   {nombre}", self.nav)
        col.addWidget(self.nav, 1)
        version = QLabel("v0.1 · 100 % local")
        version.setStyleSheet("color: #6FA287; font-size: 11px;")
        col.addWidget(version)
        fila.addWidget(barra)

        # ---- páginas ------------------------------------------------------
        self.pila = QStackedWidget()
        self.pila.addWidget(self._pagina_unir())
        self.pila.addWidget(self._pagina_formulario())
        for _, nombre in PAGINAS[2:]:
            p = QWidget()
            QVBoxLayout(p).addWidget(QLabel(nombre))
            self.pila.addWidget(p)
        fila.addWidget(self.pila, 1)
        self.nav.currentRowChanged.connect(self.pila.setCurrentIndex)
        self.nav.setCurrentRow(0)
        self.setCentralWidget(central)

    def _pagina_unir(self) -> QWidget:
        pagina = QWidget()
        col = QVBoxLayout(pagina)
        col.setContentsMargins(36, 30, 36, 30)
        col.setSpacing(8)
        for w in _cabecera("Unir PDFs", "Combina varios documentos en uno solo. Arrastra para cambiar el orden."):
            col.addWidget(w)

        tarjeta = QFrame()
        tarjeta.setObjectName("tarjeta")
        t = QVBoxLayout(tarjeta)
        t.setContentsMargins(24, 22, 24, 22)
        t.setSpacing(14)
        zona = zona_soltar(texto="Arrastra aquí tus PDFs", extensiones=[".pdf"])
        zona.archivos_soltados.connect(lambda r: [self.lista.addItem(Path(x).name) for x in r])
        t.addWidget(zona)

        self.lista = QListWidget()
        for nombre in ["informe_anual_2026.pdf", "anexo_presupuesto.pdf", "facturas_noviembre.pdf"]:
            self.lista.addItem(f"📄  {nombre}")
        self.lista.setCurrentRow(1)
        self.lista.setMaximumHeight(150)
        t.addWidget(self.lista)

        botones = QHBoxLayout()
        for texto in ("Añadir", "Subir", "Bajar"):
            b = QPushButton(texto)
            b.setObjectName("secundario")
            botones.addWidget(b)
        quitar = QPushButton("Quitar")
        quitar.setObjectName("peligro")
        botones.addWidget(quitar)
        botones.addStretch(1)
        t.addLayout(botones)
        col.addWidget(tarjeta)

        self.progreso = QProgressBar()
        self.progreso.setValue(0)
        col.addSpacing(6)
        col.addWidget(self.progreso)

        pie = QHBoxLayout()
        self.estado = QLabel("3 archivos listos para unir")
        self.estado.setObjectName("estado")
        marcar_estado(self.estado, "info")
        pie.addWidget(self.estado)
        pie.addStretch(1)
        self.boton = QPushButton("Unir PDFs")
        self.boton.setObjectName("primario")
        self.boton.setCursor(Qt.PointingHandCursor)
        self.boton.clicked.connect(self._simular)
        pie.addWidget(self.boton)
        col.addLayout(pie)
        col.addStretch(1)
        return pagina

    def _pagina_formulario(self) -> QWidget:
        pagina = QWidget()
        col = QVBoxLayout(pagina)
        col.setContentsMargins(36, 30, 36, 30)
        col.setSpacing(8)
        for w in _cabecera("Separar y convertir", "Ejemplo de todos los controles de formulario del tema."):
            col.addWidget(w)
        tarjeta = QFrame()
        tarjeta.setObjectName("tarjeta")
        g = QGridLayout(tarjeta)
        g.setContentsMargins(24, 22, 24, 22)
        g.setHorizontalSpacing(16)
        g.setVerticalSpacing(14)
        g.addWidget(QLabel("Archivo"), 0, 0)
        g.addWidget(QLineEdit("contrato_firmado.pdf"), 0, 1)
        g.addWidget(QLabel("Rangos"), 1, 0)
        r = QLineEdit()
        r.setPlaceholderText("Ej: 1-3, 5, 8-")
        g.addWidget(r, 1, 1)
        g.addWidget(QLabel("Formato"), 2, 0)
        cb = QComboBox()
        cb.addItems(["PNG (sin pérdida)", "JPG (más ligero)"])
        g.addWidget(cb, 2, 1)
        g.addWidget(QLabel("Calidad (DPI)"), 3, 0)
        sp = QSpinBox()
        sp.setRange(72, 600)
        sp.setValue(150)
        g.addWidget(sp, 3, 1)
        opciones = QHBoxLayout()
        for i, txt in enumerate(["90°", "180°", "270°"]):
            rb = QRadioButton(txt)
            rb.setChecked(i == 0)
            opciones.addWidget(rb)
        ch = QCheckBox("Abrir la carpeta al terminar")
        ch.setChecked(True)
        opciones.addSpacing(20)
        opciones.addWidget(ch)
        opciones.addStretch(1)
        g.addWidget(QLabel("Rotación"), 4, 0)
        g.addLayout(opciones, 4, 1)
        col.addWidget(tarjeta)
        pie = QHBoxLayout()
        pie.addStretch(1)
        b = QPushButton("Convertir")
        b.setObjectName("primario")
        pie.addWidget(b)
        col.addSpacing(10)
        col.addLayout(pie)
        col.addStretch(1)
        return pagina

    def _simular(self) -> None:
        self.progreso.setValue(0)
        for i, v in enumerate((35, 70, 100)):
            QTimer.singleShot(350 * (i + 1), lambda v=v: animar_progreso(self.progreso, v))
        QTimer.singleShot(1300, self._terminar)

    def _terminar(self) -> None:
        marcar_estado(self.estado, "exito", "✓  PDF creado: documento_unido.pdf")
        toast(self, "¡Listo! Se ha creado documento_unido.pdf", "exito")
        pulso(self.boton)


def _capturar(ventana: Demo, carpeta: Path) -> None:
    carpeta.mkdir(parents=True, exist_ok=True)
    app = QApplication.instance()

    def esperar(ms: int) -> None:
        fin = QTimer()
        fin.setSingleShot(True)
        fin.start(ms)
        while fin.isActive():
            app.processEvents()

    esperar(700)
    ventana.grab().save(str(carpeta / "1_unir.png"))
    ventana._simular()
    esperar(1700)
    ventana.grab().save(str(carpeta / "2_unir_terminado.png"))
    ventana.nav.setCurrentRow(1)
    esperar(700)
    ventana.grab().save(str(carpeta / "3_formulario.png"))
    toast(ventana, "El rango '12-15' no es válido: el documento tiene 10 páginas.", "error")
    esperar(700)
    ventana.grab().save(str(carpeta / "4_error.png"))


def main() -> None:
    app = QApplication(sys.argv)
    aplicar_tema(app)
    ventana = Demo()
    ventana.show()
    if "--captura" in sys.argv:
        i = sys.argv.index("--captura")
        carpeta = Path(sys.argv[i + 1] if len(sys.argv) > i + 1 else "capturas")
        _capturar(ventana, carpeta)
        return
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
