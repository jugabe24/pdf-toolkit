"""Ejecuta las operaciones en segundo plano para que la ventana no se congele."""

from __future__ import annotations

import traceback
from typing import Any, Callable

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal

from pdftool.core import PdfToolError


class _Senales(QObject):
    terminado = Signal(object)
    fallo = Signal(str)


class Tarea(QRunnable):
    def __init__(self, funcion: Callable[[], Any]):
        super().__init__()
        self.funcion = funcion
        self.senales = _Senales()

    def run(self) -> None:  # se ejecuta en otro hilo
        try:
            resultado = self.funcion()
        except PdfToolError as e:
            self.senales.fallo.emit(str(e))
        except Exception as e:  # error inesperado: lo mostramos igualmente
            traceback.print_exc()
            self.senales.fallo.emit(f"Error inesperado: {e}")
        else:
            self.senales.terminado.emit(resultado)


def lanzar(funcion: Callable[[], Any], al_terminar, al_fallar) -> Tarea:
    tarea = Tarea(funcion)
    tarea.senales.terminado.connect(al_terminar)
    tarea.senales.fallo.connect(al_fallar)
    QThreadPool.globalInstance().start(tarea)
    return tarea
