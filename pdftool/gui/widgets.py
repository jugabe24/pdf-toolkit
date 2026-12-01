"""Widgets reutilizables: lista de archivos ordenable y selector de rutas."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from . import tema

FILTRO_PDF = "Documentos PDF (*.pdf)"
FILTRO_TXT = "Texto (*.txt)"


def filtro_imagenes() -> str:
    from pdftool.core import FORMATOS_IMAGEN

    patrones = " ".join(f"*{ext}" for ext in sorted(FORMATOS_IMAGEN))
    return f"Imágenes ({patrones})"


def boton(texto: str, nombre: str = "secundario", ayuda: str = "") -> QPushButton:
    b = QPushButton(texto)
    b.setObjectName(nombre)
    b.setCursor(Qt.PointingHandCursor)
    if ayuda:
        b.setToolTip(ayuda)
    return b


def _extensiones_validas(rutas, extensiones) -> list[str]:
    validas = []
    for r in rutas:
        p = Path(r)
        if p.is_file() and (not extensiones or p.suffix.lower() in extensiones):
            validas.append(str(p))
    return validas


class _ListaConSoltar(QListWidget):
    """QListWidget que acepta archivos arrastrados desde el explorador."""

    soltados = Signal(list)

    def __init__(self, extensiones):
        super().__init__()
        self.extensiones = extensiones
        self.setAcceptDrops(True)
        self.setDragDropMode(QAbstractItemView.InternalMove)
        self.setDefaultDropAction(Qt.MoveAction)
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setAlternatingRowColors(True)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
        else:
            super().dragEnterEvent(e)

    def dragMoveEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
        else:
            super().dragMoveEvent(e)

    def dropEvent(self, e):
        if e.mimeData().hasUrls():
            rutas = [u.toLocalFile() for u in e.mimeData().urls()]
            self.soltados.emit(_extensiones_validas(rutas, self.extensiones))
            e.acceptProposedAction()
        else:
            super().dropEvent(e)


class ListaArchivos(QWidget):
    """Lista de archivos con botones para añadir, quitar y reordenar."""

    cambiada = Signal()

    def __init__(self, filtro: str, extensiones: set[str], texto_soltar: str):
        super().__init__()
        self.filtro = filtro
        self.extensiones = extensiones

        self.lista = _ListaConSoltar(extensiones)
        self.lista.setObjectName("listaArchivos")
        self.lista.soltados.connect(self.anadir)
        self.lista.model().rowsMoved.connect(lambda *_: self.cambiada.emit())

        capa = QVBoxLayout(self)
        capa.setContentsMargins(0, 0, 0, 0)

        zona = tema.zona_soltar(self, texto_soltar, extensiones=sorted(extensiones))
        if zona is not None and hasattr(zona, "archivos_soltados"):
            zona.archivos_soltados.connect(
                lambda rutas: self.anadir(_extensiones_validas(rutas, extensiones))
            )
            capa.addWidget(zona)
        else:
            self.lista.setToolTip(texto_soltar)

        capa.addWidget(self.lista, 1)

        botones = QHBoxLayout()
        self.b_anadir = boton("➕ Añadir…", ayuda="Elegir archivos")
        self.b_quitar = boton("Quitar", ayuda="Quitar los seleccionados")
        self.b_subir = boton("▲", ayuda="Subir")
        self.b_bajar = boton("▼", ayuda="Bajar")
        self.b_limpiar = boton("Vaciar", ayuda="Quitar todos")
        for b in (self.b_anadir, self.b_quitar, self.b_subir, self.b_bajar, self.b_limpiar):
            botones.addWidget(b)
        botones.addStretch(1)
        capa.addLayout(botones)

        self.b_anadir.clicked.connect(self._elegir)
        self.b_quitar.clicked.connect(self._quitar)
        self.b_subir.clicked.connect(lambda: self._mover(-1))
        self.b_bajar.clicked.connect(lambda: self._mover(1))
        self.b_limpiar.clicked.connect(self._limpiar)

    # API pública
    def rutas(self) -> list[str]:
        return [self.lista.item(i).data(Qt.UserRole) for i in range(self.lista.count())]

    def anadir(self, rutas) -> None:
        for r in rutas:
            item = QListWidgetItem(Path(r).name)
            item.setData(Qt.UserRole, str(r))
            item.setToolTip(str(r))
            self.lista.addItem(item)
        if rutas:
            self.cambiada.emit()

    # Acciones
    def _elegir(self):
        rutas, _ = QFileDialog.getOpenFileNames(self, "Elegir archivos", "", self.filtro)
        self.anadir(rutas)

    def _quitar(self):
        for item in self.lista.selectedItems():
            self.lista.takeItem(self.lista.row(item))
        self.cambiada.emit()

    def _limpiar(self):
        self.lista.clear()
        self.cambiada.emit()

    def _mover(self, paso: int):
        fila = self.lista.currentRow()
        nueva = fila + paso
        if fila < 0 or not 0 <= nueva < self.lista.count():
            return
        item = self.lista.takeItem(fila)
        self.lista.insertItem(nueva, item)
        self.lista.setCurrentRow(nueva)
        self.cambiada.emit()


class SelectorRuta(QWidget):
    """Campo de texto + botón 'Elegir…' para un archivo o una carpeta."""

    cambiada = Signal(str)

    ABRIR, GUARDAR, CARPETA = "abrir", "guardar", "carpeta"

    def __init__(self, modo: str, filtro: str = FILTRO_PDF, marcador: str = ""):
        super().__init__()
        self.modo = modo
        self.filtro = filtro
        self.campo = QLineEdit()
        self.campo.setPlaceholderText(marcador)
        self.campo.setAcceptDrops(True)
        self.campo.textChanged.connect(self.cambiada.emit)
        self.b_elegir = boton("Elegir…")
        self.b_elegir.clicked.connect(self._elegir)

        # Campo y botón con la misma altura (si no, el botón sobresale o se corta)
        for w in (self.campo, self.b_elegir):
            w.setSizePolicy(w.sizePolicy().horizontalPolicy(), QSizePolicy.Preferred)

        capa = QHBoxLayout(self)
        capa.setContentsMargins(0, 0, 0, 0)
        capa.addWidget(self.campo, 1)
        capa.addWidget(self.b_elegir)

    def ruta(self) -> str:
        return self.campo.text().strip().strip('"')

    def fijar(self, ruta: str | Path) -> None:
        self.campo.setText(str(ruta))

    def _elegir(self):
        actual = self.ruta()
        if self.modo == self.ABRIR:
            r, _ = QFileDialog.getOpenFileName(self, "Elegir archivo", actual, self.filtro)
        elif self.modo == self.GUARDAR:
            r, _ = QFileDialog.getSaveFileName(self, "Guardar como", actual, self.filtro)
            extension = {FILTRO_PDF: ".pdf", FILTRO_TXT: ".txt"}.get(self.filtro)
            if r and extension and not r.lower().endswith(extension):
                r += extension
        else:
            r = QFileDialog.getExistingDirectory(self, "Elegir carpeta", actual)
        if r:
            self.fijar(r)
