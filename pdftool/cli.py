"""
Interfaz de línea de comandos de PDF Toolkit.

Es una capa fina sobre pdftool.core: lee los argumentos de la terminal,
llama a la función que toca y muestra las rutas de los archivos creados.

Ejemplos:
    python -m pdftool unir a.pdf b.pdf -o unido.pdf
    python -m pdftool dividir doc.pdf "1-3, 4-" -d trozos
    python -m pdftool info doc.pdf
    python -m pdftool metadatos doc.pdf --titulo "Informe" --autor "Ana"
    python -m pdftool marca-agua doc.pdf -t "BORRADOR"
"""

from __future__ import annotations

import argparse
import getpass
import sys
from pathlib import Path
from typing import Sequence

from pdftool import __version__, core, formularios, metadatos
from pdftool.core import PdfToolError


# --------------------------------------------------------------------------- #
# Valores por defecto para las salidas
# --------------------------------------------------------------------------- #
def _junto_a(entrada: str | Path, sufijo: str, extension: str = ".pdf") -> Path:
    """'carpeta/doc.pdf' + '_rotado' -> 'carpeta/doc_rotado.pdf'."""
    entrada = Path(entrada)
    return entrada.with_name(f"{entrada.stem}{sufijo}{extension}")


def _carpeta_junto_a(entrada: str | Path, sufijo: str) -> Path:
    """'carpeta/doc.pdf' + '_paginas' -> 'carpeta/doc_paginas/'."""
    entrada = Path(entrada)
    return entrada.with_name(f"{entrada.stem}{sufijo}")


# --------------------------------------------------------------------------- #
# Un manejador por subcomando: reciben los argumentos y devuelven lo creado
# --------------------------------------------------------------------------- #
def _cmd_unir(args: argparse.Namespace) -> list[Path]:
    salida = args.salida or _junto_a(args.archivos[0], "_unido")
    return [core.unir_pdfs(args.archivos, salida)]


def _cmd_separar(args: argparse.Namespace) -> list[Path]:
    carpeta = args.carpeta or _carpeta_junto_a(args.archivo, "_paginas")
    return core.separar_pdf(args.archivo, carpeta)


def _cmd_dividir(args: argparse.Namespace) -> list[Path]:
    carpeta = args.carpeta or _carpeta_junto_a(args.archivo, "_partes")
    return core.dividir_por_rangos(args.archivo, args.rangos, carpeta)


def _cmd_extraer(args: argparse.Namespace) -> list[Path]:
    salida = args.salida or _junto_a(args.archivo, "_extracto")
    return [core.extraer_paginas(args.archivo, args.rangos, salida)]


def _cmd_rotar(args: argparse.Namespace) -> list[Path]:
    salida = args.salida or _junto_a(args.archivo, "_rotado")
    return [core.rotar_paginas(args.archivo, args.grados, salida, rangos=args.paginas)]


def _cmd_reordenar(args: argparse.Namespace) -> list[Path]:
    salida = args.salida or _junto_a(args.archivo, "_reordenado")
    return [core.reordenar_paginas(args.archivo, args.orden, salida)]


def _cmd_eliminar(args: argparse.Namespace) -> list[Path]:
    salida = args.salida or _junto_a(args.archivo, "_sin_paginas")
    return [core.eliminar_paginas(args.archivo, args.paginas, salida)]


def _cmd_comprimir(args: argparse.Namespace) -> list[Path]:
    salida = args.salida or _junto_a(args.archivo, "_comprimido")
    creado = core.comprimir_pdf(args.archivo, salida, nivel=args.nivel)
    print(f"{Path(args.archivo).name}: {core.resumen_compresion(args.archivo, creado)}")
    return [creado]


def _cmd_numerar(args: argparse.Namespace) -> list[Path]:
    salida = args.salida or _junto_a(args.archivo, "_numerado")
    return [
        core.numerar_paginas(
            args.archivo,
            salida,
            formato=args.formato,
            posicion=args.posicion,
            inicio=args.inicio,
            rangos=args.paginas,
            encabezado=args.encabezado,
            pie=args.pie,
            tamano=args.tamano,
        )
    ]


def _cmd_imagenes_a_pdf(args: argparse.Namespace) -> list[Path]:
    salida = args.salida or _junto_a(args.imagenes[0], "")
    return [core.imagenes_a_pdf(args.imagenes, salida)]


def _cmd_pdf_a_imagenes(args: argparse.Namespace) -> list[Path]:
    carpeta = args.carpeta or _carpeta_junto_a(args.archivo, "_imagenes")
    return core.pdf_a_imagenes(args.archivo, carpeta, formato=args.formato, dpi=args.dpi)


def _cmd_campos(args: argparse.Namespace) -> list[Path]:
    for campo in formularios.leer_campos(args.archivo):
        valor = ("sí" if campo.valor else "no") if campo.tipo == formularios.CASILLA else campo.valor
        detalle = f" [{' | '.join(campo.opciones)}]" if campo.opciones and campo.tipo != formularios.CASILLA else ""
        bloqueo = " (solo lectura)" if campo.solo_lectura else ""
        print(f"{campo.nombre} ({campo.tipo}){detalle}{bloqueo}: {valor}")
    return []


def _cmd_rellenar(args: argparse.Namespace) -> list[Path]:
    valores: dict[str, str | bool] = {}
    if args.json:
        valores.update(formularios.leer_valores_json(args.json))
    for par in args.valor or []:
        nombre, separador, valor = par.partition("=")
        if not separador or not nombre.strip():
            raise PdfToolError(f"Valor no válido: '{par}'. Usa CAMPO=VALOR.")
        valores[nombre.strip()] = valor
    if not valores:
        raise PdfToolError("Indica los valores con -j valores.json o -v CAMPO=VALOR.")
    salida = args.salida or _junto_a(args.archivo, "_rellenado")
    return [formularios.rellenar_formulario(args.archivo, valores, salida, aplanar=args.aplanar)]


def _contrasena(args: argparse.Namespace, confirmar: bool) -> str:
    """Usa -c si se ha dado; si no, la pide por teclado sin mostrarla."""
    if args.contrasena:
        return args.contrasena
    contrasena = getpass.getpass("Contraseña: ")
    if confirmar and contrasena != getpass.getpass("Repite la contraseña: "):
        raise PdfToolError("Las contraseñas no coinciden.")
    return contrasena


def _cmd_proteger(args: argparse.Namespace) -> list[Path]:
    salida = args.salida or _junto_a(args.archivo, "_protegido")
    return [core.proteger_pdf(args.archivo, _contrasena(args, confirmar=True), salida)]


def _cmd_quitar_contrasena(args: argparse.Namespace) -> list[Path]:
    salida = args.salida or _junto_a(args.archivo, "_desbloqueado")
    return [core.quitar_contrasena(args.archivo, _contrasena(args, confirmar=False), salida)]


def _cmd_marca_agua(args: argparse.Namespace) -> list[Path]:
    salida = args.salida or _junto_a(args.archivo, "_marca")
    texto = args.texto.replace("\\n", "\n") if args.texto else None
    return [core.marca_de_agua(
        args.archivo, salida,
        texto=texto, imagen=args.imagen,
        opacidad=args.opacidad / 100, posicion=args.posicion,
        rotacion=args.rotacion, tamano=args.tamano, color=args.color,
        rangos=args.paginas,
    )]


def _cmd_texto(args: argparse.Namespace) -> list[Path]:
    salida = args.salida or _junto_a(args.archivo, "_texto", ".txt")
    return [core.extraer_texto(args.archivo, salida, ocr=args.ocr, rangos=args.paginas,
                               idiomas=args.idiomas)]


def _cmd_info(args: argparse.Namespace) -> list[Path]:
    paginas = core.contar_paginas(args.archivo)
    print(f"{Path(args.archivo).name}: {paginas} página{'s' if paginas != 1 else ''}")
    return []


def _cmd_metadatos(args: argparse.Namespace) -> list[Path]:
    cambios = {campo: getattr(args, campo) for campo in metadatos.CAMPOS}
    if not args.borrar_todo and all(v is None for v in cambios.values()):
        # Sin cambios: solo mostramos los metadatos actuales
        print(Path(args.archivo).name)
        for campo, valor in metadatos.leer_metadatos(args.archivo).items():
            print(f"  {metadatos.ETIQUETAS[campo]}: {valor or '(vacío)'}")
        return []
    salida = args.salida or _junto_a(args.archivo, "_metadatos")
    return [metadatos.editar_metadatos(args.archivo, salida, cambios, borrar_todo=args.borrar_todo)]


# --------------------------------------------------------------------------- #
# Definición de los argumentos
# --------------------------------------------------------------------------- #
def crear_parser() -> argparse.ArgumentParser:
    """Construye el analizador de argumentos con todos los subcomandos."""
    parser = argparse.ArgumentParser(
        prog="pdftool",
        description="PDF Toolkit: une, separa, extrae, rota, numera, comprime, convierte, protege y marca PDFs, extrae su texto y rellena formularios.",
        epilog="Los rangos de páginas empiezan en 1. Ejemplos: '1-3, 5', '8-' (de la 8 al final).",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    sub = parser.add_subparsers(dest="comando", metavar="COMANDO")
    sub.required = True

    p = sub.add_parser("unir", help="Une varios PDFs en uno solo.")
    p.add_argument("archivos", nargs="+", help="PDFs a unir, en orden.")
    p.add_argument("-o", "--salida", help="PDF resultante (por defecto <primero>_unido.pdf).")
    p.set_defaults(func=_cmd_unir)

    p = sub.add_parser("separar", help="Crea un PDF por cada página.")
    p.add_argument("archivo", help="PDF a separar.")
    p.add_argument("-d", "--carpeta", help="Carpeta de destino (por defecto <nombre>_paginas).")
    p.set_defaults(func=_cmd_separar)

    p = sub.add_parser("dividir", help="Crea un PDF por cada rango de páginas.")
    p.add_argument("archivo", help="PDF a dividir.")
    p.add_argument("rangos", help="Rangos, p. ej. \"1-3, 4-\".")
    p.add_argument("-d", "--carpeta", help="Carpeta de destino (por defecto <nombre>_partes).")
    p.set_defaults(func=_cmd_dividir)

    p = sub.add_parser("extraer", help="Copia las páginas indicadas a un PDF nuevo.")
    p.add_argument("archivo", help="PDF de origen.")
    p.add_argument("rangos", help="Páginas, p. ej. \"1,3,5-7\".")
    p.add_argument("-o", "--salida", help="PDF resultante (por defecto <nombre>_extracto.pdf).")
    p.set_defaults(func=_cmd_extraer)

    p = sub.add_parser("rotar", help="Gira páginas 90, 180 o 270 grados.")
    p.add_argument("archivo", help="PDF a rotar.")
    p.add_argument("grados", type=int, help="Grados (múltiplo de 90; negativo = antihorario).")
    p.add_argument("-p", "--paginas", help="Rangos a rotar (por defecto, todas).")
    p.add_argument("-o", "--salida", help="PDF resultante (por defecto <nombre>_rotado.pdf).")
    p.set_defaults(func=_cmd_rotar)

    p = sub.add_parser("reordenar", help="Cambia el orden de las páginas (las no indicadas se quitan).")
    p.add_argument("archivo", help="PDF de origen.")
    p.add_argument("orden", help="Nuevo orden, p. ej. \"3, 1-2, 4-\".")
    p.add_argument("-o", "--salida", help="PDF resultante (por defecto <nombre>_reordenado.pdf).")
    p.set_defaults(func=_cmd_reordenar)

    p = sub.add_parser("eliminar", help="Quita páginas de un PDF.")
    p.add_argument("archivo", help="PDF de origen.")
    p.add_argument("paginas", help="Páginas a quitar, p. ej. \"2, 5-7\".")
    p.add_argument("-o", "--salida", help="PDF resultante (por defecto <nombre>_sin_paginas.pdf).")
    p.set_defaults(func=_cmd_eliminar)

    p = sub.add_parser("comprimir", help="Reduce el tamaño de un PDF.")
    p.add_argument("archivo", help="PDF a comprimir.")
    p.add_argument("-n", "--nivel", choices=list(core.NIVELES_COMPRESION), default="media",
                   help="baja = más calidad, alta = archivo más pequeño (por defecto media).")
    p.add_argument("-o", "--salida", help="PDF resultante (por defecto <nombre>_comprimido.pdf).")
    p.set_defaults(func=_cmd_comprimir)

    p = sub.add_parser("numerar", help="Añade números de página, encabezado y pie.")
    p.add_argument("archivo", help="PDF a numerar.")
    p.add_argument("-f", "--formato", default="Página {n} de {total}",
                   help="Texto del número: {n} = página, {total} = última "
                        "(por defecto \"Página {n} de {total}\"; \"\" = sin número).")
    p.add_argument("--posicion", choices=core.POSICIONES_NUMERO, default="abajo-centro",
                   help="Dónde va el número (por defecto abajo-centro).")
    p.add_argument("-i", "--inicio", type=int, default=1,
                   help="Número de la primera página numerada (por defecto 1).")
    p.add_argument("-p", "--paginas", help="Páginas a numerar, p. ej. \"2-\" (por defecto, todas).")
    p.add_argument("--encabezado", default="", help="Texto centrado arriba (admite {n} y {total}).")
    p.add_argument("--pie", default="", help="Texto centrado abajo (admite {n} y {total}).")
    p.add_argument("--tamano", type=float, default=10, help="Tamaño de letra (por defecto 10).")
    p.add_argument("-o", "--salida", help="PDF resultante (por defecto <nombre>_numerado.pdf).")
    p.set_defaults(func=_cmd_numerar)

    p = sub.add_parser("imagenes-a-pdf", help="Convierte imágenes en un PDF.")
    p.add_argument("imagenes", nargs="+", help="Imágenes, una por página.")
    p.add_argument("-o", "--salida", help="PDF resultante (por defecto <primera imagen>.pdf).")
    p.set_defaults(func=_cmd_imagenes_a_pdf)

    p = sub.add_parser("pdf-a-imagenes", help="Guarda cada página como una imagen.")
    p.add_argument("archivo", help="PDF de origen.")
    p.add_argument("-d", "--carpeta", help="Carpeta de destino (por defecto <nombre>_imagenes).")
    p.add_argument("-f", "--formato", choices=["png", "jpg"], default="png",
                   help="Formato de imagen (por defecto png).")
    p.add_argument("--dpi", type=int, default=150,
                   help="Calidad: 72 pantalla, 150 normal, 300 impresión (por defecto 150).")
    p.set_defaults(func=_cmd_pdf_a_imagenes)

    p = sub.add_parser("campos", help="Lista los campos de un formulario PDF.")
    p.add_argument("archivo", help="PDF con formulario.")
    p.set_defaults(func=_cmd_campos)

    p = sub.add_parser("rellenar", help="Rellena un formulario PDF.")
    p.add_argument("archivo", help="PDF con formulario.")
    p.add_argument("-j", "--json", help='JSON con los valores: {"Nombre": "Ana", "Acepto": true}.')
    p.add_argument("-v", "--valor", action="append", metavar="CAMPO=VALOR",
                   help="Valor de un campo (se puede repetir; tiene prioridad sobre el JSON).")
    p.add_argument("--aplanar", action="store_true",
                   help="Convierte los campos en texto fijo (ya no se podrán editar).")
    p.add_argument("-o", "--salida", help="PDF resultante (por defecto <nombre>_rellenado.pdf).")
    p.set_defaults(func=_cmd_rellenar)
    p = sub.add_parser("proteger", help="Protege un PDF con contraseña (AES-256).")
    p.add_argument("archivo", help="PDF a proteger.")
    p.add_argument("-c", "--contrasena",
                   help="Contraseña (si no la pones, se pide sin mostrarla en pantalla).")
    p.add_argument("-o", "--salida", help="PDF resultante (por defecto <nombre>_protegido.pdf).")
    p.set_defaults(func=_cmd_proteger)

    p = sub.add_parser("quitar-contrasena", help="Quita la contraseña de un PDF (hay que saberla).")
    p.add_argument("archivo", help="PDF protegido.")
    p.add_argument("-c", "--contrasena",
                   help="Contraseña actual (si no la pones, se pide sin mostrarla en pantalla).")
    p.add_argument("-o", "--salida", help="PDF resultante (por defecto <nombre>_desbloqueado.pdf).")
    p.set_defaults(func=_cmd_quitar_contrasena)
    p = sub.add_parser("marca-agua", help="Añade una marca de agua de texto o imagen.")
    p.add_argument("archivo", help="PDF de origen.")
    origen = p.add_mutually_exclusive_group(required=True)
    origen.add_argument("-t", "--texto", help="Texto de la marca (\\n para varias líneas).")
    origen.add_argument("-i", "--imagen", help="Imagen de la marca (PNG con transparencia ideal).")
    p.add_argument("--opacidad", type=float, default=30,
                   help="Opacidad en %% de 1 a 100 (por defecto 30).")
    p.add_argument("--posicion", choices=core.POSICIONES_MARCA, default="centro",
                   help="Dónde colocarla (por defecto centro; mosaico = repetida).")
    p.add_argument("-r", "--rotacion", type=float,
                   help="Grados en sentido antihorario (por defecto 45 con texto y 0 con imagen).")
    p.add_argument("-s", "--tamano", type=float,
                   help="Texto: tamaño de letra en puntos (60). Imagen: %% del ancho de página (50).")
    p.add_argument("-c", "--color", default="#808080",
                   help="Color del texto, p. ej. '#c00000' o red (por defecto gris).")
    p.add_argument("-p", "--paginas", help="Rangos donde ponerla (por defecto, todas).")
    p.add_argument("-o", "--salida", help="PDF resultante (por defecto <nombre>_marca.pdf).")
    p.set_defaults(func=_cmd_marca_agua)
    p = sub.add_parser("texto", help="Guarda el texto del PDF en un .txt (con OCR opcional).")
    p.add_argument("archivo", help="PDF de origen.")
    p.add_argument("-o", "--salida", help="Archivo .txt resultante (por defecto <nombre>_texto.txt).")
    p.add_argument("-p", "--paginas", help="Rangos a extraer (por defecto, todas).")
    p.add_argument("--ocr", choices=core.MODOS_OCR, default="no",
                   help="no: solo texto digital (por defecto); auto: OCR en páginas escaneadas; "
                        "siempre: OCR en todas. Necesita Tesseract instalado.")
    p.add_argument("--idiomas", default=core.IDIOMAS_OCR,
                   help=f"Idiomas del OCR en formato Tesseract (por defecto {core.IDIOMAS_OCR}).")
    p.set_defaults(func=_cmd_texto)

    p = sub.add_parser("info", help="Muestra el número de páginas de un PDF.")
    p.add_argument("archivo", help="PDF a consultar.")
    p.set_defaults(func=_cmd_info)

    p = sub.add_parser(
        "metadatos",
        help="Muestra o cambia el título, autor y otros metadatos.",
        description="Sin opciones muestra los metadatos. Con opciones guarda una copia cambiada; "
                    "un valor vacío (\"\") borra ese campo.",
    )
    p.add_argument("archivo", help="PDF de origen.")
    p.add_argument("--titulo", help="Nuevo título.")
    p.add_argument("--autor", help="Nuevo autor.")
    p.add_argument("--asunto", help="Nuevo asunto.")
    p.add_argument("--palabras-clave", dest="palabras_clave", help="Nuevas palabras clave.")
    p.add_argument("--creador", help="Programa creador.")
    p.add_argument("--borrar-todo", action="store_true",
                   help="Quita todos los metadatos (se aplican después los que indiques).")
    p.add_argument("-o", "--salida", help="PDF resultante (por defecto <nombre>_metadatos.pdf).")
    p.set_defaults(func=_cmd_metadatos)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Punto de entrada del CLI. Devuelve 0 si todo va bien y 1 si hay un error."""
    args = crear_parser().parse_args(argv)
    try:
        creados = args.func(args)
    except PdfToolError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    if creados:
        print(f"Creado{'s' if len(creados) != 1 else ''} {len(creados)} archivo{'s' if len(creados) != 1 else ''}:")
        for ruta in creados:
            print(f"  {ruta}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
