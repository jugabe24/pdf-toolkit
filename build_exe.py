"""
Genera el ejecutable de escritorio de PDF Toolkit con PyInstaller.

Uso (desde la raíz del repositorio):
    pip install -r requirements-dev.txt
    python build_exe.py

El resultado queda en  dist/PDFToolkit/  (ejecutable PDFToolkit o PDFToolkit.exe).
Se usa --onedir en vez de --onefile porque arranca mucho más rápido.
"""

from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent


EXCLUIR = [
    "tkinter", "numpy", "lxml",
    "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtNetwork", "PySide6.QtPdf",
    "PySide6.QtVirtualKeyboard", "PySide6.QtWebEngineCore", "PySide6.QtMultimedia",
    "PySide6.QtOpenGL", "PySide6.Qt3DCore",
]


def argumentos() -> list[str]:
    """Opciones que se pasan a PyInstaller."""
    args = [
        str(RAIZ / "pdftool" / "__main__.py"),
        "--name", "PDFToolkit",
        "--windowed",          # sin ventana de consola
        "--onedir",            # carpeta con el ejecutable: arranque rápido
        "--noconfirm",         # sobrescribe dist/ y build/ sin preguntar
        "--clean",
        "--paths", str(RAIZ),
        "--collect-submodules", "pdftool",   # incluye pdftool.gui aunque se importe dentro de un try
        "--collect-data", "pdftool",         # fuentes y estilos (pdftool/ui_theme/...)
        "--collect-all", "pypdfium2",
        "--collect-all", "pypdfium2_raw",
    ]
    # Módulos que no usamos y que solo engordarían el ejecutable
    for modulo in EXCLUIR:
        args += ["--exclude-module", modulo]
    # Icono: .icns en macOS, .ico en el resto (si existe)
    extension = "icns" if sys.platform == "darwin" else "ico"
    icono = RAIZ / "pdftool" / "ui_theme" / f"icon.{extension}"
    if icono.is_file():
        args += ["--icon", str(icono)]
    return args


def main() -> int:
    try:
        import PyInstaller.__main__
    except ImportError:
        print("Falta PyInstaller. Instálalo con:  pip install -r requirements-dev.txt", file=sys.stderr)
        return 1

    PyInstaller.__main__.run(argumentos())
    print(f"\nListo. Ejecutable en: {RAIZ / 'dist' / 'PDFToolkit'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
