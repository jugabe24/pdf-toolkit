"""
Colores, fuentes y medidas del tema verde de PDF Toolkit.

Si quieres cambiar el aspecto de la aplicación, este es el único archivo
que tienes que tocar: la hoja de estilos (estilos.py) se genera a partir
de estos valores.
"""

from __future__ import annotations

from pathlib import Path

CARPETA = Path(__file__).resolve().parent
CARPETA_FUENTES = CARPETA / "fonts"
CARPETA_ASSETS = CARPETA / "assets"

# --------------------------------------------------------------------------- #
# Paleta
# --------------------------------------------------------------------------- #
COLORES = {
    # Fondos
    "fondo": "#F2F7F3",          # fondo general, verde casi blanco
    "superficie": "#FFFFFF",     # tarjetas
    "superficie_alt": "#F7FBF8", # campos de texto, listas
    "borde": "#DCE8E0",
    "borde_fuerte": "#B9D3C2",

    # Verdes principales
    "primario": "#16A34A",
    "primario_hover": "#15803D",
    "primario_pulsado": "#166534",
    "primario_suave": "#DCFCE7",  # fondos de selección
    "primario_texto": "#FFFFFF",
    "acento": "#34D399",          # menta, para detalles y degradados

    # Texto
    "texto": "#10231A",
    "texto_suave": "#5B7266",
    "texto_desactivado": "#A3B5AA",

    # Barra lateral (verde bosque)
    "sidebar": "#0D2B1F",
    "sidebar_2": "#14452F",       # final del degradado
    "sidebar_hover": "#1B5A3D",
    "sidebar_activo": "#22C55E",
    "sidebar_texto": "#CFE9DA",

    # Estados
    "exito": "#16A34A",
    "error": "#DC2626",
    "aviso": "#D97706",
    "info": "#0E7490",
}

# Color de las sombras (verde muy oscuro, se ve más natural que el negro)
SOMBRA_RGB = (13, 43, 31)

# --------------------------------------------------------------------------- #
# Tipografía
# --------------------------------------------------------------------------- #
# Fuentes incluidas en ui_theme/fonts (licencia SIL OFL, libres para usar).
# Se cargan todos los .ttf de esa carpeta: Outfit (títulos) y Plus Jakarta Sans (texto),
# cada una en 4 pesos: Regular, Medium, SemiBold y Bold.

FUENTE_TITULOS = "Outfit"
FUENTE_TEXTO = "Plus Jakarta Sans"
# Si no se pudieran cargar, se usan estas del sistema
FUENTES_RESPALDO = "'Segoe UI', 'SF Pro Text', 'Helvetica Neue', Arial, sans-serif"

TAMANOS = {
    "titulo": 26,
    "subtitulo": 13,
    "cuerpo": 13,
    "boton": 13,
    "pequena": 11,
}

# --------------------------------------------------------------------------- #
# Medidas
# --------------------------------------------------------------------------- #
RADIO = 14          # esquinas de tarjetas
RADIO_CONTROL = 10  # esquinas de botones y campos
ESPACIO = 16
SIDEBAR_ANCHO = 232

# Duraciones de animación (milisegundos)
DURACION_CORTA = 160
DURACION_MEDIA = 280
DURACION_LARGA = 420
