"""Ventana principal de PDF Toolkit: barra lateral + una página por operación."""

from __future__ import annotations

import sys

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from pdftool import __version__

from . import tema
from .paginas import PAGINAS


class VentanaPrincipal(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PDF Toolkit")
        self.resize(1000, 680)
        self.setMinimumSize(780, 560)

        # Barra lateral
        lateral = QWidget()
        lateral.setObjectName("lateral")
        capa_lateral = QVBoxLayout(lateral)
        capa_lateral.setContentsMargins(12, 20, 12, 16)
        marca = QLabel("PDF Toolkit")
        marca.setObjectName("marca")
        capa_lateral.addWidget(marca)

        self.navegacion = QListWidget()
        self.navegacion.setObjectName("navegacion")
        self.navegacion.setFixedWidth(220)
        self.navegacion.setIconSize(QSize(20, 20))
        self.navegacion.setCursor(Qt.PointingHandCursor)
        capa_lateral.addWidget(self.navegacion, 1)

        version = QLabel(f"v{__version__} · tus archivos no salen de tu equipo")
        version.setObjectName("pie")
        version.setWordWrap(True)
        capa_lateral.addWidget(version)

        # Páginas
        self.paginas = QStackedWidget()
        self.paginas.setObjectName("paginas")
        for clase in PAGINAS:
            pagina = clase()
            self.paginas.addWidget(pagina)
            item = QListWidgetItem(f"{clase.icono}  {clase.titulo}")
            item.setSizeHint(QSize(200, 44))
            self.navegacion.addItem(item)

        self.navegacion.currentRowChanged.connect(self._cambiar_pagina)
        self.navegacion.setCurrentRow(0)

        central = QWidget()
        capa = QHBoxLayout(central)
        capa.setContentsMargins(0, 0, 0, 0)
        capa.setSpacing(0)
        capa.addWidget(lateral)
        capa.addWidget(self.paginas, 1)
        self.setCentralWidget(central)

    def _cambiar_pagina(self, fila: int) -> None:
        if fila < 0:
            return
        self.paginas.setCurrentIndex(fila)
        tema.animar_entrada(self.paginas.currentWidget())


def main() -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("PDF Toolkit")
    tema.aplicar_tema(app)
    ventana = VentanaPrincipal()
    ventana.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
