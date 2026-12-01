"""
Puente con el módulo visual `pdftool.ui_theme`.

La GUI funciona aunque ese módulo no exista (o le falte alguna función):
todas las llamadas pasan por aquí y, si no hay tema, no hacen nada.
"""

from __future__ import annotations

try:  # el tema es opcional
    from pdftool import ui_theme as _tema
except Exception:  # ImportError u otro fallo al cargar fuentes/estilos
    _tema = None


def _funcion(nombre: str):
    return getattr(_tema, nombre, None) if _tema is not None else None


def aplicar_tema(app) -> None:
    f = _funcion("aplicar_tema")
    if f:
        f(app)


def sombra(widget, intensidad: str = "normal") -> None:
    f = _funcion("sombra")
    if f:
        f(widget, intensidad=intensidad)


def animar_entrada(widget) -> None:
    f = _funcion("animar_entrada")
    if f:
        f(widget)


def animar_progreso(barra, valor: int) -> None:
    f = _funcion("animar_progreso")
    if f:
        f(barra, valor)
    else:
        barra.setValue(valor)


def toast(ventana, mensaje: str, tipo: str = "info") -> bool:
    """Muestra una notificación. Devuelve False si el tema no la ofrece."""
    f = _funcion("toast")
    if f:
        f(ventana, mensaje, tipo=tipo)
        return True
    return False


def zona_soltar(parent, texto: str, extensiones=None):
    """Zona de arrastrar y soltar del tema, o None si no existe."""
    f = _funcion("zona_soltar")
    if f:
        try:
            return f(parent, texto, extensiones=extensiones)
        except Exception:
            return None
    return None
