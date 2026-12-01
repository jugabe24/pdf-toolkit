"""
Tema visual "verde" de PDF Toolkit (PySide6).

Uso mínimo, después de crear la QApplication:

    from pdftool.ui_theme import aplicar_tema
    app = QApplication(sys.argv)
    aplicar_tema(app)

Con eso basta: carga las fuentes, aplica la hoja de estilos y activa los
efectos automáticos (sombras en las tarjetas, botones primarios que se
elevan, páginas que aparecen con animación). La interfaz solo tiene que
poner objectName a sus widgets (ver estilos.py).

Para ver una demostración del tema:  python -m pdftool.ui_theme
"""

from __future__ import annotations

from PySide6.QtGui import QColor, QFont, QFontDatabase, QIcon, QPalette
from PySide6.QtWidgets import QApplication

from .efectos import AutoEfectos, animar_entrada, animar_progreso, elevar_al_pasar, pulso, sombra
from .estilos import construir_qss
from .paleta import (
    CARPETA_ASSETS,
    CARPETA_FUENTES,
    COLORES,
    ESPACIO,
    FUENTE_TEXTO,
    FUENTE_TITULOS,
    RADIO,
    SIDEBAR_ANCHO,
    TAMANOS,
)
from .widgets import ZonaSoltar, marcar_estado, toast, zona_soltar

__all__ = [
    "aplicar_tema", "cargar_fuentes", "icono_app", "fuente",
    "sombra", "animar_entrada", "animar_progreso", "elevar_al_pasar", "pulso",
    "toast", "zona_soltar", "ZonaSoltar", "marcar_estado",
    "COLORES", "RADIO", "ESPACIO", "SIDEBAR_ANCHO",
]

_fuentes_cargadas: list[str] = []


def cargar_fuentes() -> list[str]:
    """Registra en Qt las fuentes incluidas. Devuelve las familias cargadas."""
    if _fuentes_cargadas:
        return _fuentes_cargadas
    for ruta in sorted(CARPETA_FUENTES.glob("*.ttf")):
        ident = QFontDatabase.addApplicationFont(str(ruta))
        if ident != -1:
            for familia in QFontDatabase.applicationFontFamilies(ident):
                if familia not in _fuentes_cargadas:
                    _fuentes_cargadas.append(familia)
    return _fuentes_cargadas


def fuente(rol: str = "cuerpo") -> QFont:
    """QFont del tema para un rol: titulo, subtitulo, cuerpo, boton, pequena."""
    familia = FUENTE_TITULOS if rol in ("titulo", "boton") else FUENTE_TEXTO
    f = QFont(familia)
    f.setPixelSize(TAMANOS.get(rol, TAMANOS["cuerpo"]))
    if rol == "titulo":
        f.setWeight(QFont.Bold)
    elif rol == "boton":
        f.setWeight(QFont.DemiBold)
    return f


def icono_app() -> QIcon:
    """Icono verde de la aplicación (para la ventana y la barra de tareas)."""
    # PNG en lugar de SVG: funciona aunque falte el plugin de SVG de Qt
    return QIcon(str(CARPETA_ASSETS / "icono.png"))


def _paleta_qt() -> QPalette:
    # La paleta se usa en lo que el QSS no cubre (diálogos nativos, menús...)
    p = QPalette()
    c = lambda k: QColor(COLORES[k])  # noqa: E731
    p.setColor(QPalette.Window, c("fondo"))
    p.setColor(QPalette.WindowText, c("texto"))
    p.setColor(QPalette.Base, c("superficie"))
    p.setColor(QPalette.AlternateBase, c("superficie_alt"))
    p.setColor(QPalette.Text, c("texto"))
    p.setColor(QPalette.Button, c("superficie"))
    p.setColor(QPalette.ButtonText, c("primario_hover"))
    p.setColor(QPalette.Highlight, c("primario"))
    p.setColor(QPalette.HighlightedText, QColor("#FFFFFF"))
    p.setColor(QPalette.ToolTipBase, c("sidebar"))
    p.setColor(QPalette.ToolTipText, c("sidebar_texto"))
    p.setColor(QPalette.PlaceholderText, c("texto_desactivado"))
    p.setColor(QPalette.Link, c("primario"))
    return p


def aplicar_tema(app: QApplication | None = None, efectos: bool = True) -> QApplication:
    """
    Aplica el tema verde a toda la aplicación.

    efectos=False desactiva las sombras y animaciones automáticas
    (útil en equipos muy lentos o en tests).
    """
    app = app or QApplication.instance()
    if app is None:
        raise RuntimeError("Crea la QApplication antes de llamar a aplicar_tema().")

    cargar_fuentes()
    # "Fusion" es el estilo base que mejor respeta el QSS en todos los sistemas
    app.setStyle("Fusion")
    app.setPalette(_paleta_qt())
    base = QFont(FUENTE_TEXTO)
    base.setPixelSize(TAMANOS["cuerpo"])
    base.setHintingPreference(QFont.PreferNoHinting)
    app.setFont(base)
    app.setStyleSheet(construir_qss())
    app.setWindowIcon(icono_app())

    if efectos and not getattr(app, "_pdftool_auto_efectos", None):
        filtro = AutoEfectos(app)
        app.installEventFilter(filtro)
        app._pdftool_auto_efectos = filtro
    return app
