"""
Hoja de estilos (QSS) del tema verde.

Se genera a partir de paleta.py. Los widgets se reconocen por su
objectName, así la interfaz no necesita estilos "en línea":

    primario     -> QPushButton de la acción principal (Unir, Convertir...)
    secundario   -> QPushButton de acciones secundarias (Añadir, Quitar...)
    peligro      -> QPushButton para acciones destructivas (opcional)
    tarjeta      -> QFrame que agrupa el contenido de cada página
    titulo       -> QLabel grande de cabecera
    subtitulo    -> QLabel de descripción bajo el título
    navegacion   -> QListWidget de la barra lateral
    estado       -> QLabel de mensajes (propiedad "tipo": exito/error/aviso/info)
    zona_soltar  -> zona de arrastrar y soltar (ver widgets.py)
"""

from __future__ import annotations

from .paleta import (
    CARPETA_ASSETS,
    COLORES as C,
    FUENTE_TEXTO,
    FUENTE_TITULOS,
    FUENTES_RESPALDO,
    RADIO,
    RADIO_CONTROL,
    TAMANOS as T,
)


def _url(nombre: str) -> str:
    # QSS necesita barras normales incluso en Windows
    return (CARPETA_ASSETS / nombre).as_posix()


def construir_qss() -> str:
    texto = f"'{FUENTE_TEXTO}', {FUENTES_RESPALDO}"
    titulos = f"'{FUENTE_TITULOS}', {texto}"

    return f"""
/* ================================================================ */
/*  Base                                                            */
/* ================================================================ */
QWidget {{
    font-family: {texto};
    font-size: {T['cuerpo']}px;
    color: {C['texto']};
}}
QMainWindow, QDialog, QStackedWidget, QStackedWidget > QWidget {{
    background: {C['fondo']};
}}
QToolTip {{
    background: {C['sidebar']};
    color: {C['sidebar_texto']};
    border: 1px solid {C['sidebar_hover']};
    border-radius: 6px;
    padding: 6px 9px;
}}

/* ================================================================ */
/*  Tipografía                                                      */
/* ================================================================ */
QLabel {{ background: transparent; }}
QLabel#titulo {{
    font-family: {titulos};
    font-size: {T['titulo']}px;
    font-weight: 700;
    color: {C['texto']};
    letter-spacing: -0.3px;
    padding-bottom: 2px;
}}
QLabel#subtitulo {{
    font-size: {T['subtitulo']}px;
    color: {C['texto_suave']};
    padding-bottom: 6px;
}}
QLabel#seccion {{
    font-family: {titulos};
    font-size: 15px;
    font-weight: 600;
    color: {C['texto']};
}}
QLabel#ayuda {{
    font-size: {T['pequena']}px;
    color: {C['texto_suave']};
}}
QLabel#estado {{
    font-size: {T['pequena'] + 1}px;
    font-weight: 600;
    color: {C['texto_suave']};
    padding: 8px 12px;
    border-radius: {RADIO_CONTROL}px;
}}
QLabel#estado[tipo="exito"] {{ color: {C['primario_pulsado']}; background: {C['primario_suave']}; }}
QLabel#estado[tipo="error"] {{ color: {C['error']}; background: #FDECEC; }}
QLabel#estado[tipo="aviso"] {{ color: {C['aviso']}; background: #FEF4E2; }}
QLabel#estado[tipo="info"]  {{ color: {C['info']}; background: #E3F4F7; }}

/* ================================================================ */
/*  Tarjetas                                                        */
/* ================================================================ */
QFrame#tarjeta {{
    background: {C['superficie']};
    border: 1px solid {C['borde']};
    border-radius: {RADIO}px;
}}

/* ================================================================ */
/*  Barra lateral                                                   */
/* ================================================================ */
QListWidget#navegacion, QWidget#barra_lateral, QWidget#lateral {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 {C['sidebar']}, stop:1 {C['sidebar_2']});
    border: none;
    outline: none;
    padding: 14px 10px;
}}
QWidget#barra_lateral QListWidget#navegacion, QWidget#lateral QListWidget#navegacion {{
    background: transparent;
    padding: 4px 0;
}}
QWidget#barra_lateral QLabel, QWidget#lateral QLabel {{ color: {C['sidebar_texto']}; }}
QLabel#pie {{ color: #6FA287; font-size: 11px; }}
QWidget#barra_lateral QLabel#marca, QWidget#lateral QLabel#marca {{
    font-family: {titulos};
    font-size: 20px;
    font-weight: 700;
    color: #FFFFFF;
}}
QListWidget#navegacion::item {{
    color: {C['sidebar_texto']};
    font-weight: 500;
    padding: 11px 14px;
    margin: 2px 0;
    border-radius: {RADIO_CONTROL}px;
    border-left: 3px solid transparent;
}}
QListWidget#navegacion::item:hover {{
    background: {C['sidebar_hover']};
    color: #FFFFFF;
}}
QListWidget#navegacion::item:selected {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 rgba(34, 197, 94, 0.38), stop:1 rgba(34, 197, 94, 0.08));
    color: #FFFFFF;
    font-weight: 700;
    border-left: 3px solid {C['acento']};
}}

/* ================================================================ */
/*  Botones                                                         */
/* ================================================================ */
QPushButton {{
    font-size: {T['boton']}px;
    font-weight: 600;
    border-radius: {RADIO_CONTROL}px;
    padding: 9px 18px;
    min-height: 20px;
    background: {C['superficie']};
    color: {C['primario_hover']};
    border: 1px solid {C['borde_fuerte']};
}}
QPushButton:hover {{
    background: {C['primario_suave']};
    border-color: {C['primario']};
}}
QPushButton:pressed {{ background: #C9F3D8; }}
QPushButton:disabled {{
    color: {C['texto_desactivado']};
    background: {C['superficie_alt']};
    border-color: {C['borde']};
}}
QPushButton:focus {{ outline: none; }}

QPushButton#primario {{
    font-family: {titulos};
    font-size: {T['boton'] + 2}px;
    font-weight: 600;
    letter-spacing: 0.2px;
    color: {C['primario_texto']};
    border: none;
    padding: 12px 28px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {C['primario']}, stop:1 {C['primario_hover']});
}}
QPushButton#primario:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {C['primario_hover']}, stop:1 {C['primario_pulsado']});
}}
QPushButton#primario:pressed {{ background: {C['primario_pulsado']}; }}
QPushButton#primario:disabled {{
    background: #A7D7B8;
    color: #F0FAF3;
}}

QPushButton#secundario {{
    background: {C['superficie']};
    color: {C['primario_hover']};
    border: 1px solid {C['borde_fuerte']};
}}
QPushButton#secundario:hover {{
    background: {C['primario_suave']};
    border-color: {C['primario']};
    color: {C['primario_pulsado']};
}}

QPushButton#peligro {{
    background: {C['superficie']};
    color: {C['error']};
    border: 1px solid #F3C4C4;
}}
QPushButton#peligro:hover {{ background: #FDECEC; border-color: {C['error']}; }}

QToolButton {{
    border: none;
    border-radius: 8px;
    padding: 6px;
    background: transparent;
}}
QToolButton:hover {{ background: {C['primario_suave']}; }}

/* ================================================================ */
/*  Campos de texto y selectores                                    */
/* ================================================================ */
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QPlainTextEdit, QTextEdit {{
    background: {C['superficie_alt']};
    border: 1.5px solid {C['borde']};
    border-radius: {RADIO_CONTROL}px;
    padding: 8px 12px;
    selection-background-color: {C['primario']};
    selection-color: #FFFFFF;
}}
QLineEdit:hover, QSpinBox:hover, QDoubleSpinBox:hover, QComboBox:hover,
QPlainTextEdit:hover, QTextEdit:hover {{
    border-color: {C['borde_fuerte']};
}}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus,
QPlainTextEdit:focus, QTextEdit:focus {{
    border-color: {C['primario']};
    background: {C['superficie']};
}}
QLineEdit:disabled, QSpinBox:disabled, QComboBox:disabled {{
    color: {C['texto_desactivado']};
}}
QLineEdit[error="true"] {{ border-color: {C['error']}; background: #FFF7F7; }}

QComboBox {{ padding-right: 30px; }}
QComboBox::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: center right;
    width: 28px;
    border: none;
}}
QComboBox::down-arrow {{ image: url("{_url('chevron.svg')}"); width: 12px; height: 12px; }}
QComboBox QAbstractItemView {{
    background: {C['superficie']};
    border: 1px solid {C['borde']};
    border-radius: 8px;
    padding: 4px;
    outline: none;
    selection-background-color: {C['primario_suave']};
    selection-color: {C['primario_pulsado']};
}}

QSpinBox, QDoubleSpinBox {{ padding-right: 26px; }}
QSpinBox::up-button, QDoubleSpinBox::up-button,
QSpinBox::down-button, QDoubleSpinBox::down-button {{
    width: 22px;
    border: none;
    background: transparent;
}}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{
    image: url("{_url('chevron_up.svg')}"); width: 10px; height: 10px;
}}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{
    image: url("{_url('chevron.svg')}"); width: 10px; height: 10px;
}}

/* ================================================================ */
/*  Casillas y opciones                                             */
/* ================================================================ */
QCheckBox, QRadioButton {{ spacing: 9px; background: transparent; }}
QCheckBox::indicator, QRadioButton::indicator {{
    width: 16px; height: 16px;
    border: 2px solid {C['borde_fuerte']};
    background: {C['superficie']};
}}
QCheckBox::indicator {{ border-radius: 6px; }}
QRadioButton::indicator {{ border-radius: 10px; }}
QCheckBox::indicator:hover, QRadioButton::indicator:hover {{ border-color: {C['primario']}; }}
QCheckBox::indicator:checked {{
    background: {C['primario']};
    border-color: {C['primario']};
    image: url("{_url('check.svg')}");
}}
QRadioButton::indicator:checked {{
    width: 8px; height: 8px;
    border: 6px solid {C['primario']};
    border-radius: 10px;
    background: #FFFFFF;
}}

/* ================================================================ */
/*  Listas de archivos                                              */
/* ================================================================ */
QListWidget, QListView, QTreeView, QTableView {{
    background: {C['superficie_alt']};
    alternate-background-color: {C['superficie_alt']};
    border: 1.5px solid {C['borde']};
    border-radius: {RADIO_CONTROL}px;
    padding: 6px;
    outline: none;
}}
QListWidget::item, QListView::item {{
    padding: 9px 10px;
    margin: 2px 0;
    border-radius: 8px;
    color: {C['texto']};
}}
QListWidget::item:hover, QListView::item:hover {{ background: #EAF5EE; }}
QListWidget::item:selected, QListView::item:selected {{
    background: {C['primario_suave']};
    color: {C['primario_pulsado']};
}}

/* Miniaturas de "Organizar páginas" */
QListWidget#cuadriculaPaginas {{ padding: 10px; }}
QListWidget#cuadriculaPaginas::item {{
    padding: 8px 6px 6px 6px;
    margin: 0;
    border: 2px solid transparent;
    border-radius: 10px;
    color: {C['texto_suave']};
}}
QListWidget#cuadriculaPaginas::item:hover {{ background: #EAF5EE; }}
QListWidget#cuadriculaPaginas::item:selected {{
    background: {C['primario_suave']};
    border: 2px solid {C['primario']};
    color: {C['primario_pulsado']};
}}

/* ================================================================ */
/*  Barra de progreso                                               */
/* ================================================================ */
QProgressBar {{
    background: {C['primario_suave']};
    border: none;
    border-radius: 6px;
    min-height: 12px;
    max-height: 12px;
    text-align: center;
    color: transparent;
}}
QProgressBar::chunk {{
    border-radius: 6px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {C['acento']}, stop:1 {C['primario']});
}}

/* ================================================================ */
/*  Zona de arrastrar y soltar                                      */
/* ================================================================ */
QFrame#zona_soltar {{
    background: {C['superficie_alt']};
    border: 2px dashed {C['borde_fuerte']};
    border-radius: {RADIO}px;
}}
QFrame#zona_soltar:hover {{
    border-color: {C['primario']};
    background: #EEF8F1;
}}
QFrame#zona_soltar[arrastrando="true"] {{
    border: 2px solid {C['primario']};
    background: {C['primario_suave']};
}}
QFrame#zona_soltar QLabel#zona_texto {{
    font-family: {titulos};
    font-size: 15px;
    font-weight: 600;
    color: {C['texto']};
}}
QFrame#zona_soltar QLabel#zona_ayuda {{
    font-size: {T['pequena']}px;
    color: {C['texto_suave']};
}}

/* ================================================================ */
/*  Notificaciones (toast)                                          */
/* ================================================================ */
QFrame#toast {{
    background: {C['superficie']};
    border: 1px solid {C['borde']};
    border-left: 5px solid {C['primario']};
    border-radius: 12px;
}}
QFrame#toast[tipo="error"] {{ border-left-color: {C['error']}; }}
QFrame#toast[tipo="aviso"] {{ border-left-color: {C['aviso']}; }}
QFrame#toast[tipo="info"]  {{ border-left-color: {C['info']}; }}
QFrame#toast QLabel {{ font-weight: 600; color: {C['texto']}; }}
QFrame#toast QLabel#toast_icono {{ font-size: 16px; font-weight: 800; }}

/* ================================================================ */
/*  Barras de desplazamiento                                        */
/* ================================================================ */
QScrollArea {{ background: transparent; border: none; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 4px 2px; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px 4px; }}
QScrollBar::handle {{ background: {C['borde_fuerte']}; border-radius: 3px; min-height: 30px; min-width: 30px; }}
QScrollBar::handle:hover {{ background: {C['primario']}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

/* ================================================================ */
/*  Diálogos                                                        */
/* ================================================================ */
QMessageBox {{ background: {C['superficie']}; }}
QMessageBox QLabel {{ font-size: 13px; }}
QMessageBox QPushButton {{ min-width: 84px; }}
QGroupBox {{
    background: {C['superficie']};
    border: 1px solid {C['borde']};
    border-radius: {RADIO_CONTROL}px;
    margin-top: 14px;
    padding: 14px 12px 10px 12px;
    font-weight: 600;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: {C['primario_hover']};
}}
QStatusBar {{ background: {C['superficie']}; color: {C['texto_suave']}; border-top: 1px solid {C['borde']}; }}
"""
