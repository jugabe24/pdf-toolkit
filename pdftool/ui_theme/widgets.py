"""
Widgets decorativos reutilizables: notificaciones (toast) y zona de soltar archivos.
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

from PySide6.QtCore import (
    QAbstractAnimation,
    QEasingCurve,
    QEvent,
    QParallelAnimationGroup,
    QPoint,
    QPropertyAnimation,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from .efectos import sombra
from .paleta import CARPETA_ASSETS, COLORES, DURACION_LARGA, DURACION_MEDIA

# --------------------------------------------------------------------------- #
# Estado de una etiqueta (#estado)
# --------------------------------------------------------------------------- #
def marcar_estado(etiqueta: QLabel, tipo: str | None, texto: str | None = None) -> None:
    """Colorea una QLabel#estado según el tipo: exito, error, aviso, info o None."""
    if texto is not None:
        etiqueta.setText(texto)
    etiqueta.setProperty("tipo", tipo or "")
    # Qt no re-aplica el QSS al cambiar una propiedad si no se lo pedimos
    etiqueta.style().unpolish(etiqueta)
    etiqueta.style().polish(etiqueta)


# --------------------------------------------------------------------------- #
# Toast
# --------------------------------------------------------------------------- #
_ICONOS = {"exito": "✓", "error": "✕", "aviso": "!", "info": "i"}


class _Toast(QFrame):
    MARGEN = 22

    def __init__(self, ventana: QWidget, mensaje: str, tipo: str, duracion: int) -> None:
        super().__init__(ventana)
        self._ventana = ventana
        self.setObjectName("toast")
        self.setProperty("tipo", tipo)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setAttribute(Qt.WA_DeleteOnClose, True)
        self.setMaximumWidth(420)

        fila = QHBoxLayout(self)
        fila.setContentsMargins(16, 12, 18, 12)
        fila.setSpacing(12)
        icono = QLabel(_ICONOS.get(tipo, "i"))
        icono.setObjectName("toast_icono")
        icono.setAlignment(Qt.AlignCenter)
        icono.setFixedSize(28, 28)
        color = COLORES.get(tipo, COLORES["primario"])
        icono.setStyleSheet(f"background:{color}; color:white; border-radius:14px;")
        texto = QLabel(mensaje)
        texto.setWordWrap(True)
        fila.addWidget(icono, 0, Qt.AlignTop)
        fila.addWidget(texto, 1)

        sombra(self, "fuerte")
        self.adjustSize()
        ventana.installEventFilter(self)
        self._colocar()
        self.show()
        self.raise_()
        self._entrar()
        QTimer.singleShot(duracion, self._salir)

    def _posicion_final(self) -> QPoint:
        v = self._ventana
        return QPoint(v.width() - self.width() - self.MARGEN, v.height() - self.height() - self.MARGEN)

    def _colocar(self) -> None:
        self.move(self._posicion_final())

    def eventFilter(self, obj, evento):  # noqa: N802
        if obj is getattr(self, "_ventana", None) and evento.type() == QEvent.Resize:
            self._colocar()
        return False

    def _entrar(self) -> None:
        fin = self._posicion_final()
        anim = QPropertyAnimation(self, b"pos", self)
        anim.setDuration(DURACION_LARGA)
        anim.setStartValue(fin + QPoint(0, 40))
        anim.setEndValue(fin)
        anim.setEasingCurve(QEasingCurve.OutBack)
        anim.start(QAbstractAnimation.DeleteWhenStopped)

    def _salir(self) -> None:
        # Fundido de salida: el efecto de opacidad sustituye a la sombra
        opacidad = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(opacidad)
        grupo = QParallelAnimationGroup(self)
        f = QPropertyAnimation(opacidad, b"opacity", grupo)
        f.setDuration(DURACION_MEDIA)
        f.setStartValue(1.0)
        f.setEndValue(0.0)
        m = QPropertyAnimation(self, b"pos", grupo)
        m.setDuration(DURACION_MEDIA)
        m.setStartValue(self.pos())
        m.setEndValue(self.pos() + QPoint(0, 16))
        m.setEasingCurve(QEasingCurve.InCubic)
        grupo.addAnimation(f)
        grupo.addAnimation(m)
        grupo.finished.connect(self.close)
        grupo.start(QAbstractAnimation.DeleteWhenStopped)


def toast(ventana: QWidget, mensaje: str, tipo: str = "exito", duracion: int = 3200) -> QFrame:
    """
    Muestra una notificación flotante en la esquina inferior derecha de la ventana,
    que entra deslizándose y desaparece sola.
    tipo: "exito", "error", "aviso" o "info".
    """
    ventana = ventana.window() if ventana is not None else ventana
    # Si ya hay toasts visibles, los subimos para que no se tapen
    for anterior in ventana.findChildren(_Toast):
        if anterior.isVisible():
            anterior.move(anterior.pos() - QPoint(0, anterior.height() + 10))
    return _Toast(ventana, mensaje, tipo, duracion)


# --------------------------------------------------------------------------- #
# Zona de soltar archivos
# --------------------------------------------------------------------------- #
class ZonaSoltar(QFrame):
    """
    Recuadro grande donde arrastrar archivos. Al hacer clic abre el diálogo
    de selección. Emite archivos_soltados(list[str]) en ambos casos.
    """

    archivos_soltados = Signal(list)

    def __init__(
        self,
        parent: QWidget | None = None,
        texto: str = "Arrastra aquí tus archivos",
        extensiones: Iterable[str] | None = None,
        ayuda: str | None = None,
        multiple: bool = True,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("zona_soltar")
        self.setAcceptDrops(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(150)
        self.multiple = multiple
        self.extensiones = {
            e.lower() if e.startswith(".") else f".{e.lower()}" for e in (extensiones or [])
        }

        col = QVBoxLayout(self)
        col.setContentsMargins(20, 22, 20, 22)
        col.setSpacing(6)
        col.setAlignment(Qt.AlignCenter)

        self.icono = QLabel()
        self.icono.setAlignment(Qt.AlignCenter)
        self.icono.setPixmap(QPixmap(str(CARPETA_ASSETS / "subir.svg")).scaled(
            44, 44, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.etiqueta = QLabel(texto)
        self.etiqueta.setObjectName("zona_texto")
        self.etiqueta.setAlignment(Qt.AlignCenter)
        if ayuda is None:
            ayuda = "o haz clic para elegirlos"
            if self.extensiones:
                ayuda += "  ·  " + ", ".join(sorted(e.lstrip(".").upper() for e in self.extensiones))
        self.ayuda = QLabel(ayuda)
        self.ayuda.setObjectName("zona_ayuda")
        self.ayuda.setAlignment(Qt.AlignCenter)
        for w in (self.icono, self.etiqueta, self.ayuda):
            w.setAttribute(Qt.WA_TransparentForMouseEvents, True)
            col.addWidget(w)

        # Animación de "rebote" del icono al arrastrar encima
        self._anim_icono: QPropertyAnimation | None = None

    # ---- utilidades -------------------------------------------------------
    def _filtrar(self, rutas: list[str]) -> list[str]:
        if not self.extensiones:
            return rutas
        return [r for r in rutas if Path(r).suffix.lower() in self.extensiones]

    def _set_arrastrando(self, valor: bool) -> None:
        self.setProperty("arrastrando", "true" if valor else "false")
        self.style().unpolish(self)
        self.style().polish(self)
        if valor:
            self._rebotar()

    def _rebotar(self) -> None:
        if self._anim_icono and self._anim_icono.state() == QAbstractAnimation.Running:
            return
        base = self.icono.pos()
        anim = QPropertyAnimation(self.icono, b"pos", self)
        anim.setDuration(520)
        anim.setStartValue(base)
        anim.setKeyValueAt(0.4, base - QPoint(0, 9))
        anim.setEndValue(base)
        anim.setEasingCurve(QEasingCurve.OutQuad)
        self._anim_icono = anim
        anim.start()

    def _filtro_dialogo(self) -> str:
        if not self.extensiones:
            return "Todos los archivos (*)"
        patrones = " ".join(f"*{e}" for e in sorted(self.extensiones))
        return f"Archivos compatibles ({patrones});;Todos los archivos (*)"

    # ---- eventos ----------------------------------------------------------
    def mouseReleaseEvent(self, evento):  # noqa: N802
        if evento.button() == Qt.LeftButton and self.rect().contains(evento.position().toPoint()):
            if self.multiple:
                rutas, _ = QFileDialog.getOpenFileNames(self, "Elegir archivos", "", self._filtro_dialogo())
            else:
                ruta, _ = QFileDialog.getOpenFileName(self, "Elegir archivo", "", self._filtro_dialogo())
                rutas = [ruta] if ruta else []
            if rutas:
                self.archivos_soltados.emit(rutas)
        super().mouseReleaseEvent(evento)

    def dragEnterEvent(self, evento):  # noqa: N802
        if evento.mimeData().hasUrls():
            evento.acceptProposedAction()
            self._set_arrastrando(True)
        else:
            evento.ignore()

    def dragLeaveEvent(self, evento):  # noqa: N802
        self._set_arrastrando(False)
        super().dragLeaveEvent(evento)

    def dropEvent(self, evento):  # noqa: N802
        self._set_arrastrando(False)
        rutas = [u.toLocalFile() for u in evento.mimeData().urls() if u.isLocalFile()]
        rutas = self._filtrar(rutas)
        if not self.multiple:
            rutas = rutas[:1]
        if rutas:
            evento.acceptProposedAction()
            self.archivos_soltados.emit(rutas)


def zona_soltar(
    parent: QWidget | None = None,
    texto: str = "Arrastra aquí tus archivos",
    extensiones: Iterable[str] | None = None,
    **kwargs,
) -> ZonaSoltar:
    """Crea una ZonaSoltar. Conecta su señal archivos_soltados(list[str])."""
    return ZonaSoltar(parent, texto, extensiones, **kwargs)
