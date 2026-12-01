"""
Sombras y animaciones del tema.

Todo es opcional: si la interfaz no llama a nada de esto, aplicar_tema()
ya instala un filtro que pone sombra a las tarjetas, "eleva" los botones
primarios al pasar el ratón y anima los cambios de página.
"""

from __future__ import annotations

from PySide6.QtCore import (
    QAbstractAnimation,
    QEasingCurve,
    QEvent,
    QObject,
    QParallelAnimationGroup,
    QPoint,
    QPropertyAnimation,
    QTimer,
    QVariantAnimation,
)
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QGraphicsDropShadowEffect,
    QGraphicsOpacityEffect,
    QProgressBar,
    QPushButton,
    QStackedWidget,
    QWidget,
)

import shiboken6

from .paleta import DURACION_CORTA, DURACION_LARGA, DURACION_MEDIA, SOMBRA_RGB

# intensidad -> (desenfoque, desplazamiento vertical, opacidad 0-255)
_SOMBRAS = {
    "suave": (18, 3, 28),
    "normal": (32, 8, 38),
    "fuerte": (44, 14, 60),
}


def _en_marcha(anim) -> bool:
    """True si la animación existe todavía y se está ejecutando."""
    return anim is not None and shiboken6.isValid(anim) and anim.state() == QAbstractAnimation.Running


def _color_sombra(alfa: int) -> QColor:
    r, g, b = SOMBRA_RGB
    return QColor(r, g, b, alfa)


def sombra(widget: QWidget, intensidad: str = "normal") -> QGraphicsDropShadowEffect:
    """Añade una sombra suave (ligeramente verdosa) bajo el widget."""
    blur, dy, alfa = _SOMBRAS.get(intensidad, _SOMBRAS["normal"])
    efecto = QGraphicsDropShadowEffect(widget)
    efecto.setBlurRadius(blur)
    efecto.setOffset(0, dy)
    efecto.setColor(_color_sombra(alfa))
    widget.setGraphicsEffect(efecto)
    return efecto


# --------------------------------------------------------------------------- #
# Entrada de páginas
# --------------------------------------------------------------------------- #
def animar_entrada(widget: QWidget, desplazamiento: int = 22, duracion: int = DURACION_LARGA) -> None:
    """
    Hace aparecer un widget con un fundido y un pequeño deslizamiento hacia arriba.
    Pensado para llamarlo justo después de cambiar de página.
    """
    if widget is None or not widget.isVisible():
        return

    # Si ya se estaba animando, terminamos la animación anterior
    anterior = getattr(widget, "_pdftool_anim_entrada", None)
    if _en_marcha(anterior):
        anterior.stop()
        destino_anterior = getattr(widget, "_pdftool_pos_final", None)
        if destino_anterior is not None:
            widget.move(destino_anterior)

    grupo = QParallelAnimationGroup(widget)
    final = widget.pos()
    widget._pdftool_pos_final = QPoint(final)

    mover = QPropertyAnimation(widget, b"pos", grupo)
    mover.setDuration(duracion)
    mover.setStartValue(final + QPoint(0, desplazamiento))
    mover.setEndValue(final)
    mover.setEasingCurve(QEasingCurve.OutCubic)
    grupo.addAnimation(mover)

    # Un widget solo admite un efecto gráfico: si ya tiene sombra no la quitamos,
    # nos conformamos con el deslizamiento.
    efecto_previo = widget.graphicsEffect()
    if efecto_previo is None or isinstance(efecto_previo, QGraphicsOpacityEffect):
        opacidad = QGraphicsOpacityEffect(widget)
        opacidad.setOpacity(0.0)
        widget.setGraphicsEffect(opacidad)
        fundido = QPropertyAnimation(opacidad, b"opacity", grupo)
        fundido.setDuration(duracion)
        fundido.setStartValue(0.0)
        fundido.setEndValue(1.0)
        fundido.setEasingCurve(QEasingCurve.OutCubic)
        grupo.addAnimation(fundido)

        def _limpiar() -> None:
            # Quitamos el efecto al terminar: dibujar sin efectos es más rápido
            if widget.graphicsEffect() is opacidad:
                widget.setGraphicsEffect(None)

        grupo.finished.connect(_limpiar)

    widget._pdftool_anim_entrada = grupo
    grupo.start(QAbstractAnimation.DeleteWhenStopped)


def animar_progreso(barra: QProgressBar, valor: int, duracion: int = DURACION_MEDIA) -> None:
    """Mueve una QProgressBar hasta 'valor' de forma suave en lugar de a saltos."""
    anterior = getattr(barra, "_pdftool_anim_progreso", None)
    if _en_marcha(anterior):
        anterior.stop()
    anim = QPropertyAnimation(barra, b"value", barra)
    anim.setDuration(duracion)
    anim.setStartValue(barra.value())
    anim.setEndValue(int(valor))
    anim.setEasingCurve(QEasingCurve.OutCubic)
    barra._pdftool_anim_progreso = anim
    anim.start(QAbstractAnimation.DeleteWhenStopped)


def pulso(widget: QWidget, color: str = "#22C55E", duracion: int = 900) -> None:
    """Un 'latido' de brillo verde alrededor del widget (p. ej. al terminar una tarea)."""
    efecto = widget.graphicsEffect()
    if not isinstance(efecto, QGraphicsDropShadowEffect):
        efecto = sombra(widget, "suave")
    blur0, off0, col0 = efecto.blurRadius(), efecto.offset(), QColor(efecto.color())
    brillo = QColor(color)

    anim = QVariantAnimation(widget)
    anim.setDuration(duracion)
    anim.setStartValue(0.0)
    anim.setKeyValueAt(0.35, 1.0)
    anim.setEndValue(0.0)
    anim.setEasingCurve(QEasingCurve.InOutSine)

    def _paso(t: float) -> None:
        efecto.setBlurRadius(blur0 + 30 * t)
        efecto.setOffset(off0 * (1 - t))
        c = QColor(brillo)
        c.setAlpha(int(col0.alpha() + (170 - col0.alpha()) * t))
        efecto.setColor(c if t > 0.01 else col0)

    anim.valueChanged.connect(_paso)
    anim.finished.connect(lambda: (efecto.setBlurRadius(blur0), efecto.setOffset(off0), efecto.setColor(col0)))
    anim.start(QAbstractAnimation.DeleteWhenStopped)


# --------------------------------------------------------------------------- #
# Botones que se "elevan" al pasar el ratón
# --------------------------------------------------------------------------- #
class _Elevador(QObject):
    """Anima la sombra de un botón: sube al pasar el ratón y baja al pulsar."""

    REPOSO = (14, 4, 50)
    ENCIMA = (28, 9, 85)
    PULSADO = (8, 1, 40)

    def __init__(self, boton: QPushButton) -> None:
        super().__init__(boton)
        self.boton = boton
        self.efecto = QGraphicsDropShadowEffect(boton)
        self.efecto.setColor(QColor(22, 163, 74, self.REPOSO[2]))
        self.efecto.setBlurRadius(self.REPOSO[0])
        self.efecto.setOffset(0, self.REPOSO[1])
        boton.setGraphicsEffect(self.efecto)
        self.actual = self.REPOSO
        self.anim = QVariantAnimation(self)
        self.anim.setDuration(DURACION_CORTA + 60)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self.anim.valueChanged.connect(self._aplicar)
        boton.installEventFilter(self)

    def _ir_a(self, destino: tuple[int, int, int]) -> None:
        self.anim.stop()
        self._desde, self._hasta = self.actual, destino
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.start()

    def _aplicar(self, t: float) -> None:
        a, b = self._desde, self._hasta
        self.actual = tuple(int(x + (y - x) * t) for x, y in zip(a, b))
        blur, dy, alfa = self.actual
        if not self.boton.isEnabled():
            alfa = 0
        self.efecto.setBlurRadius(blur)
        self.efecto.setOffset(0, dy)
        self.efecto.setColor(QColor(22, 163, 74, alfa))

    def eventFilter(self, obj, evento):  # noqa: N802 (nombre de Qt)
        tipo = evento.type()
        if tipo == QEvent.Enter and self.boton.isEnabled():
            self._ir_a(self.ENCIMA)
        elif tipo == QEvent.Leave:
            self._ir_a(self.REPOSO)
        elif tipo == QEvent.MouseButtonPress:
            self._ir_a(self.PULSADO)
        elif tipo == QEvent.MouseButtonRelease:
            self._ir_a(self.ENCIMA if self.boton.underMouse() else self.REPOSO)
        elif tipo == QEvent.EnabledChange:
            self._ir_a(self.REPOSO)
        return False


def elevar_al_pasar(boton: QPushButton) -> None:
    """Activa el efecto de 'elevación' en un botón (los #primario lo llevan solo)."""
    if getattr(boton, "_pdftool_elevador", None) is None:
        boton._pdftool_elevador = _Elevador(boton)


# --------------------------------------------------------------------------- #
# Filtro global: aplica efectos automáticamente según el objectName
# --------------------------------------------------------------------------- #
class AutoEfectos(QObject):
    """
    Se instala en la QApplication. Cada vez que aparece un widget revisa su
    objectName y le añade el efecto que le toca, sin que la interfaz tenga
    que hacer nada:

      tarjeta        -> sombra
      primario       -> botón que se eleva al pasar el ratón
      QStackedWidget -> animación al cambiar de página
    """

    def eventFilter(self, obj, evento):  # noqa: N802
        if evento.type() == QEvent.Show and isinstance(obj, QWidget):
            self._decorar(obj)
        return False

    def _decorar(self, w: QWidget) -> None:
        if getattr(w, "_pdftool_decorado", False):
            return
        nombre = w.objectName()
        if nombre == "tarjeta" and w.graphicsEffect() is None:
            sombra(w, "normal")
        elif nombre == "primario" and isinstance(w, QPushButton):
            elevar_al_pasar(w)
        elif isinstance(w, QStackedWidget) and not getattr(w, "_pdftool_sin_animacion", False):
            w.currentChanged.connect(
                lambda _i, pila=w: QTimer.singleShot(0, lambda: animar_entrada(pila.currentWidget()))
            )
        else:
            return
        w._pdftool_decorado = True
