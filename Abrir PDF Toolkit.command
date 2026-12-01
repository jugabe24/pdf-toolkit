#!/bin/bash
# Abre PDF Toolkit con doble clic (macOS; en Linux: ./"Abrir PDF Toolkit.command").
# La primera vez prepara el entorno de Python; puede tardar un par de minutos.
cd "$(dirname "$0")" || exit 1
if [ ! -x .venv/bin/python ]; then
    echo "Preparando PDF Toolkit por primera vez..."
    python3 -m venv .venv || { echo "No se encuentra Python 3. Instálalo desde https://www.python.org/downloads/"; read -r; exit 1; }
    .venv/bin/python -m pip install --upgrade pip >/dev/null
    .venv/bin/python -m pip install -r requirements.txt || { read -r; exit 1; }
fi
nohup .venv/bin/python -m pdftool >/dev/null 2>&1 &
