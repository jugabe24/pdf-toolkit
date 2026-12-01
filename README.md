# PDF Toolkit

Aplicación de escritorio en Python para trabajar con PDFs de forma sencilla y **sin subir tus archivos a internet**.

Incluye una **aplicación de escritorio** (ventana con una sección por operación) y una **línea de comandos** para automatizar tareas.

## Capturas

![Unir PDFs](docs/capturas/2_unir_hecho.png)

![Aviso al validar un formulario](docs/capturas/4_aviso.png)

![Organizar páginas con miniaturas](docs/capturas/5_organizar.png)

![Extraer texto con OCR](docs/capturas/6_extraer_texto.png)

La interfaz usa un tema verde con fuentes propias (Outfit y Plus Jakarta Sans), sombras y animaciones. Todo el aspecto visual vive en `pdftool/ui_theme/` (ver su [README](pdftool/ui_theme/README.md)); para ver una demo del tema: `python -m pdftool.ui_theme`.

## Funciones

| Operación | Escritorio | Terminal |
|---|---|---|
| Unir varios PDFs en uno | ✅ | `unir` |
| Separar un PDF en páginas sueltas | ✅ | `separar` |
| Dividir un PDF por rangos (`1-3, 4-10`) | ✅ | `dividir` |
| Extraer páginas concretas a un nuevo PDF | ✅ | `extraer` |
| Rotar páginas (todas o algunas) | ✅ | `rotar` |
| Organizar páginas con miniaturas: reordenar arrastrando y eliminar | ✅ | `reordenar`, `eliminar` |
| Comprimir un PDF (reducir su tamaño) | ✅ | `comprimir` |
| Numerar páginas y añadir encabezado / pie | ✅ | `numerar` |
| Imágenes (JPG, PNG, WEBP...) -> PDF | ✅ | `imagenes-a-pdf` |
| PDF -> imágenes (PNG / JPG) | ✅ | `pdf-a-imagenes` |
| Rellenar formularios PDF (texto, casillas, listas), con opción de aplanar | ✅ | `campos`, `rellenar` |
| Proteger con contraseña (cifrado AES-256) | ✅ | `proteger` |
| Quitar la contraseña (sabiéndola) | ✅ | `quitar-contrasena` |
| Marca de agua de texto o imagen (opacidad, posición, giro, páginas) | ✅ | `marca-agua` |
| Extraer el texto a un `.txt` (con OCR para escaneados) | ✅ | `texto` |
| Ver el número de páginas | ✅ | `info` |
| Ver y editar metadatos (título, autor, asunto...) | ✅ | `metadatos` |

## Tecnologías

- [pypdf](https://github.com/py-pdf/pypdf): unir, separar, rotar, numerar, comprimir y cifrar
- [cryptography](https://cryptography.io/): cifrado AES-256 para las contraseñas
- [img2pdf](https://gitlab.mister-muffin.de/josch/img2pdf): imágenes -> PDF sin pérdida de calidad
- [pypdfium2](https://github.com/pypdfium2-team/pypdfium2): PDF -> imágenes y extracción de texto
- [Tesseract](https://github.com/tesseract-ocr/tesseract) (opcional, se instala aparte): OCR de páginas escaneadas
- [Pillow](https://python-pillow.org/): tratamiento de imágenes y dibujo de las marcas de agua
- [PySide6](https://doc.qt.io/qtforpython/) (Qt): interfaz de escritorio
- [pytest](https://pytest.org/): tests automáticos

## Descargar y abrir sin terminal (recomendado)

1. Entra en **[Releases → última versión](https://github.com/jugabe24/pdf-toolkit/releases/latest)**.
2. Descarga el archivo de tu sistema:
   - Windows: `PDFToolkit-Windows.zip`
   - macOS: `PDFToolkit-macOS.zip`
   - Linux: `PDFToolkit-Linux.tar.gz`
3. Descomprímelo y abre **`PDFToolkit.exe`** (dentro de la carpeta `PDFToolkit`). No hace falta instalar Python.
   - Para tenerlo a mano: clic derecho en `PDFToolkit.exe` → *Enviar a → Escritorio (crear acceso directo)*.
   - **Windows** puede mostrar «Windows protegió su PC» porque el programa no está firmado: pulsa *Más información → Ejecutar de todas formas*.
   - **macOS**: la primera vez, clic derecho sobre `PDFToolkit.app` → *Abrir* → *Abrir*.

Estos archivos se generan solos con GitHub Actions cada vez que se actualiza `main` (pestaña *Actions → Ejecutables*).

### Alternativa: doble clic desde el código

Si has descargado el código y tienes Python instalado, haz doble clic en **`Abrir PDF Toolkit.bat`** (Windows) o **`Abrir PDF Toolkit.command`** (macOS). La primera vez prepara todo automáticamente (tarda un par de minutos); las siguientes abre la app al momento.

## Instalación (para desarrollar)

```bash
git clone https://github.com/jugabe24/pdf-toolkit.git
cd pdf-toolkit
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate
pip install -r requirements-dev.txt
```

## Abrir la aplicación

Con el entorno virtual activado, desde la carpeta del proyecto:

```bash
python -m pdftool
```

Se abre una ventana con una barra lateral. Para cada operación:

1. Elige la operación en la barra lateral (Unir PDFs, Separar páginas...).
2. Añade los archivos con **Elegir…** / **➕ Añadir…** o **arrástralos** a la ventana. En *Unir* e *Imágenes a PDF* puedes reordenarlos arrastrándolos o con ▲ ▼.
3. Rellena las opciones (rangos, giro, formato...). La ruta de salida se sugiere sola junto al archivo original; puedes cambiarla.
4. Pulsa el botón verde de la parte inferior. Al terminar aparece **📂 Abrir resultado**.

**Cómo escribir páginas y rangos** (empiezan en 1):

| Texto | Significado |
|---|---|
| `5` | solo la página 5 |
| `1-3` | páginas 1, 2 y 3 |
| `8-` | de la 8 hasta el final |
| `1, 3, 5-7` | varias a la vez (en *Extraer* se respeta ese orden) |

En *Dividir por rangos* cada rango genera un PDF distinto; en *Extraer páginas* todo va a un único PDF.

**Marca de agua**: elige *Texto* (con color) o *Imagen* (mejor un PNG con fondo transparente), la posición (centro, esquinas, bordes o *repetida* por toda la página), el tamaño, el giro y la opacidad. Con texto el tamaño es la letra en puntos; con imagen, el % del ancho de la página. Deja *Páginas* vacío para ponerla en todas.

**Organizar páginas** muestra una miniatura de cada página. Arrástralas para cambiar el orden (o usa ◀ ▶ con varias seleccionadas), selecciona las que sobran y pulsa **🗑 Eliminar** o la tecla Supr. Cada miniatura indica su posición nueva y, si se ha movido, qué página era en el original. **↺ Restaurar** vuelve a empezar y **Guardar PDF** crea `<nombre>_organizado.pdf`; el original no se toca.

**Niveles de compresión** (*Comprimir PDF* / `comprimir -n`):

| Nivel | Imágenes | Para qué |
|---|---|---|
| `baja` | hasta 200 ppp, calidad JPEG 85 | casi sin pérdida visible |
| `media` (por defecto) | hasta 150 ppp, calidad JPEG 70 | leer en pantalla e imprimir |
| `alta` | hasta 96 ppp, calidad JPEG 50 | el archivo más pequeño, para enviar por correo |

Comprimir ahorra sobre todo en PDFs con fotos o escaneos; en PDFs que son solo texto la mejora es pequeña. Las imágenes con transparencia se dejan intactas, y si el resultado no ocupa menos que el original se guarda una copia sin cambios.

**Numerar páginas**: elige un formato (`Página {n} de {total}`, `{n}`, `- {n} -`... o escribe el tuyo), la posición (arriba o abajo; izquierda, centro o derecha) y el número por el que empezar. Con *Páginas* = `2-` la portada queda sin número. El encabezado y el pie se escriben centrados y también admiten `{n}` y `{total}` (`{total}` es el último número que se escribe).

## Usar desde la terminal

```bash
python -m pdftool unir a.pdf b.pdf c.pdf -o todo.pdf
python -m pdftool separar informe.pdf -d paginas/
python -m pdftool dividir libro.pdf "1-10, 11-20, 21-" -d capitulos/
python -m pdftool extraer informe.pdf "1, 3, 5-7" -o resumen.pdf
python -m pdftool rotar escaneo.pdf 90 -p "2, 4" -o escaneo_ok.pdf   # -90 = antihorario
python -m pdftool reordenar informe.pdf "3, 1-2, 4-" -o ordenado.pdf   # las no indicadas se quitan
python -m pdftool eliminar informe.pdf "2, 5-7" -o limpio.pdf
python -m pdftool comprimir escaneo.pdf -n alta -o escaneo_ligero.pdf
python -m pdftool numerar informe.pdf                                # "Página 1 de N" abajo, centrado
python -m pdftool numerar informe.pdf -f "{n}" --posicion abajo-derecha -p "2-" -i 1
python -m pdftool numerar informe.pdf --encabezado "Informe anual" --pie "Confidencial"
python -m pdftool imagenes-a-pdf foto1.jpg foto2.png -o fotos.pdf
python -m pdftool pdf-a-imagenes informe.pdf -d imagenes/ -f jpg --dpi 300
python -m pdftool proteger informe.pdf -o informe_seguro.pdf   # pide la contraseña sin mostrarla
python -m pdftool quitar-contrasena informe_seguro.pdf -c "mi clave"
python -m pdftool marca-agua informe.pdf -t "CONFIDENCIAL" --opacidad 25
python -m pdftool marca-agua informe.pdf -t "BORRADOR" --posicion mosaico -s 28 -c red
python -m pdftool marca-agua informe.pdf -i logo.png --posicion abajo-derecha -s 20 -p "1"
python -m pdftool texto informe.pdf -o informe.txt
python -m pdftool texto escaneo.pdf --ocr auto           # OCR solo en páginas escaneadas
python -m pdftool texto escaneo.pdf --ocr siempre -p "1-3"
python -m pdftool info informe.pdf
python -m pdftool campos solicitud.pdf                       # lista los campos del formulario
python -m pdftool rellenar solicitud.pdf -j datos.json -o hecho.pdf
python -m pdftool rellenar solicitud.pdf -v "Nombre=Ana" -v "Acepto=sí" --aplanar
python -m pdftool metadatos informe.pdf                          # muestra título, autor...
python -m pdftool metadatos informe.pdf --titulo "Informe 2026" --autor "Ana" --asunto ""   # "" borra el campo
python -m pdftool metadatos informe.pdf --borrar-todo -o limpio.pdf
python -m pdftool --help            # ayuda general
python -m pdftool rotar --help      # ayuda de un comando
```

`-o` / `-d` son opcionales: si no los pones, el resultado se guarda junto al archivo original (`informe_rotado.pdf`, `informe_paginas/`...).

### Rellenar formularios

`campos` muestra el nombre, el tipo y las opciones de cada campo. Con esos nombres escribe un JSON:

```json
{"Nombre": "Ana Pérez", "Acepto": true, "Pais": "Chile", "Talla": "M"}
```

Las casillas aceptan `true`/`false` (o `sí`/`no`), y los desplegables y botones de opción, una de sus opciones. Los campos que no pongas se quedan como estaban; `-v CAMPO=VALOR` tiene prioridad sobre el JSON. Con `--aplanar` los valores pasan a ser parte fija de la página y el formulario ya no se puede editar. En la aplicación de escritorio, la sección **Rellenar formulario** muestra los campos del PDF para escribirlos directamente.

Si instalas el proyecto con `pip install .`, tendrás además los comandos `pdftool ...` (terminal) y `pdf-toolkit` (abre la ventana).

## Extraer texto y OCR

*Extraer texto* guarda el texto del PDF en un `.txt` (UTF-8) con una línea `===== Página N =====` antes de cada página.

- **Sin OCR** (por defecto): saca el texto digital del PDF. Es instantáneo, pero un PDF escaneado son solo imágenes y no tiene texto; en ese caso la app te avisa de que actives el OCR.
- **OCR en páginas escaneadas** (`--ocr auto`): usa el texto digital donde lo hay y reconoce con OCR solo las páginas sin texto.
- **OCR en todas las páginas** (`--ocr siempre`): reconoce todas con OCR (útil si el texto digital sale mal).

El OCR reconoce **español e inglés** (`--idiomas` para cambiarlo, p. ej. `spa`, `eng`, `fra`) y se hace en tu equipo con [Tesseract](https://github.com/tesseract-ocr/tesseract), un programa gratuito que **no viene incluido en el ejecutable** y hay que instalar aparte (solo si quieres OCR; el resto de funciones no lo necesitan):

- **Windows**: instalador de [UB Mannheim](https://github.com/UB-Mannheim/tesseract/wiki). Durante la instalación, en *Additional language data*, marca **Spanish**. PDF Toolkit lo encuentra solo en `C:\Program Files\Tesseract-OCR`.
- **macOS**: `brew install tesseract tesseract-lang`
- **Linux**: `sudo apt install tesseract-ocr tesseract-ocr-spa`

Si no está instalado, la app lo indica con estas mismas instrucciones. Si lo tienes en otra carpeta, pon la ruta completa de `tesseract` en la variable de entorno `TESSERACT_CMD`. Si falta el paquete de español, se usa solo el inglés.

## Crear el ejecutable tú mismo

```bash
pip install -r requirements-dev.txt
python build_exe.py
```

El programa queda en `dist/PDFToolkit/` (en Windows, `dist\PDFToolkit\PDFToolkit.exe`). Puedes copiar esa carpeta a otro equipo con el mismo sistema operativo. Hay que generarlo en cada sistema (Windows, macOS o Linux) en el que quieras usarlo.

## Ejecutar los tests

```bash
pytest
```

Los tests de la interfaz se ejecutan sin abrir ventanas. En Linux sin escritorio puede hacer falta `QT_QPA_PLATFORM=offscreen pytest`.

## Estructura

```
pdf-toolkit/
├── pdftool/
│   ├── core.py        # lógica: unir, separar, comprimir, convertir...
│   ├── formularios.py # lógica: leer y rellenar formularios PDF
│   ├── metadatos.py   # lógica: ver y editar metadatos
│   ├── marca_agua.py  # lógica de la marca de agua
│   ├── cli.py         # línea de comandos
│   ├── __main__.py    # python -m pdftool
│   ├── gui/           # aplicación de escritorio (PySide6)
│   └── ui_theme/      # aspecto visual: colores, fuentes, animaciones
├── tests/             # tests automáticos (lógica, terminal e interfaz)
├── build_exe.py       # genera el ejecutable con PyInstaller
├── .github/workflows/ # compila y publica los ejecutables automáticamente
├── requirements.txt
└── README.md
```

La lógica (`core.py`) está separada de la interfaz, así que se puede probar de forma independiente y reutilizar desde otras interfaces.

### Problemas frecuentes

- **"está protegido con contraseña"**: quita antes la contraseña con *Quitar contraseña* (o `quitar-contrasena`); los PDFs cifrados no se pueden editar.
- **Linux: la ventana no abre por falta de librerías (`libEGL`, `xcb`)**: instala `libegl1 libxkbcommon-x11-0 libxcb-cursor0` con el gestor de paquetes.

## Licencia

MIT
