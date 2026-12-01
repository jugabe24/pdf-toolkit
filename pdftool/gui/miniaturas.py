"""Cuadrícula de miniaturas de páginas: se reordenan arrastrando y se pueden borrar."""

from __future__ import annotations

from PIL import Image
from PySide6.QtCore import QSize, Qt, QTimer, Signal
from PySide6.QtGui import QIcon, QImage, QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView,
    QListView,
    QListWidget,
    QListWidgetItem,
    QStyledItemDelegate,
)

ALTO_MINIATURA = 180


def pil_a_pixmap(imagen: Image.Image) -> QPixmap:
    """Convierte una imagen de Pillow en un QPixmap de Qt."""
    imagen = imagen.convert("RGBA")
    datos = imagen.tobytes("raw", "RGBA")
    qimg = QImage(datos, imagen.width, imagen.height, imagen.width * 4, QImage.Format_RGBA8888)
    return QPixmap.fromImage(qimg.copy())  # copy(): Qt deja de depender de `datos`


class _DelegadoMiniatura(QStyledItemDelegate):
    """Dibuja la miniatura arriba y el número de página centrado debajo."""

    def initStyleOption(self, opcion, indice):
        super().initStyleOption(opcion, indice)
        opcion.decorationPosition = opcion.Position.Top
        opcion.displayAlignment = Qt.AlignHCenter | Qt.AlignTop


class CuadriculaPaginas(QListWidget):
    """
    Muestra una miniatura por página. Cada elemento guarda en Qt.UserRole
    el índice (desde 0) de la página en el PDF original, así el orden visible
    se traduce directamente en la lista de páginas a guardar.
    """

    cambiada = Signal()

    def __init__(self):
        super().__init__()
        self.setObjectName("cuadriculaPaginas")
        # Modo lista con flujo horizontal y salto de línea: parece una cuadrícula,
        # pero al arrastrar se reordenan las filas de verdad (en IconMode solo se
        # moverían los iconos de sitio).
        self.setViewMode(QListView.ListMode)
        self.setFlow(QListView.LeftToRight)
        self.setWrapping(True)
        self.setResizeMode(QListView.Adjust)
        self.setUniformItemSizes(True)
        # Caben páginas verticales (A4) y apaisadas, que se reducen hasta el ancho.
        ancho = int(ALTO_MINIATURA * 0.8)
        self.setIconSize(QSize(ancho, ALTO_MINIATURA))
        self.setGridSize(QSize(ancho + 24, ALTO_MINIATURA + 44))
        self.setItemDelegate(_DelegadoMiniatura(self))

        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setDragDropMode(QAbstractItemView.InternalMove)
        self.setDefaultDropAction(Qt.MoveAction)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)

        self.model().rowsMoved.connect(lambda *_: QTimer.singleShot(0, self._renumerar))
        QShortcut(QKeySequence.Delete, self, activated=self.eliminar_seleccionadas)
        QShortcut(QKeySequence(Qt.Key_Backspace), self, activated=self.eliminar_seleccionadas)

    # ----- API pública -----
    def cargar(self, imagenes: list[Image.Image]) -> None:
        """Sustituye el contenido por las miniaturas recibidas (una por página)."""
        self.clear()
        for i, imagen in enumerate(imagenes):
            item = QListWidgetItem(QIcon(pil_a_pixmap(imagen)), "")
            item.setData(Qt.UserRole, i)
            item.setFlags(
                Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsDragEnabled
            )
            self.addItem(item)
        self._renumerar()

    def orden(self) -> list[int]:
        """Índices (desde 0) de las páginas originales, en el orden visible."""
        return [self.item(i).data(Qt.UserRole) for i in range(self.count())]

    def eliminar_seleccionadas(self) -> None:
        filas = sorted((self.row(it) for it in self.selectedItems()), reverse=True)
        for fila in filas:
            self.takeItem(fila)
        if filas:
            self._renumerar()

    def mover_seleccionadas(self, paso: int) -> None:
        """Mueve las páginas seleccionadas una posición (-1 = antes, 1 = después)."""
        filas = sorted(self.row(it) for it in self.selectedItems())
        if not filas:
            return
        if paso < 0 and filas[0] == 0 or paso > 0 and filas[-1] == self.count() - 1:
            return
        recorrido = filas if paso < 0 else reversed(filas)
        for fila in recorrido:
            item = self.takeItem(fila)
            self.insertItem(fila + paso, item)
        self.clearSelection()
        for fila in filas:
            self.item(fila + paso).setSelected(True)
        self.setCurrentRow(filas[0] + paso, self.selectionModel().SelectionFlag.NoUpdate)
        self._renumerar()

    # ----- Interno -----
    def _renumerar(self) -> None:
        """Etiqueta cada miniatura con su posición nueva y la página original."""
        for i in range(self.count()):
            item = self.item(i)
            original = item.data(Qt.UserRole) + 1
            texto = f"{i + 1}" if original == i + 1 else f"{i + 1}  (era {original})"
            item.setText(texto)
            item.setToolTip(f"Página {original} del original")
        self.cambiada.emit()
