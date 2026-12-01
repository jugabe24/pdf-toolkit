"""
Permite ejecutar el paquete con  python -m pdftool

- Sin argumentos: abre la aplicación de escritorio.
- Con argumentos: usa la línea de comandos (p. ej.  python -m pdftool unir a.pdf b.pdf).
"""

from __future__ import annotations

import sys


def main() -> int:
    if len(sys.argv) > 1:
        from pdftool import cli

        return cli.main()

    try:
        from pdftool.gui.app import main as gui_main
    except ImportError as e:
        from pdftool import cli

        print(f"No se puede abrir la interfaz gráfica ({e}).", file=sys.stderr)
        cli.crear_parser().print_help()
        return 1

    resultado = gui_main()
    return resultado if isinstance(resultado, int) else 0


if __name__ == "__main__":
    sys.exit(main())
