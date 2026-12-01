@echo off
REM Abre PDF Toolkit con doble clic (Windows), sin escribir comandos.
REM La primera vez prepara el entorno de Python; puede tardar un par de minutos.
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
    echo Preparando PDF Toolkit por primera vez...
    python -m venv .venv || (echo No se encuentra Python. Instalalo desde https://www.python.org/downloads/ marcando "Add python.exe to PATH". & pause & exit /b 1)
    ".venv\Scripts\python.exe" -m pip install --upgrade pip >nul
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt || (pause & exit /b 1)
)
start "" ".venv\Scripts\pythonw.exe" -m pdftool
