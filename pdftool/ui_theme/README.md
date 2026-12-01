# Tema verde de PDF Toolkit

Módulo de presentación (PySide6). No contiene lógica: solo colores, fuentes, estilos y animaciones.

```python
from pdftool.ui_theme import aplicar_tema
app = QApplication(sys.argv)
aplicar_tema(app)   # fuentes + hoja de estilos + efectos automáticos
```

Demostración del tema: `python -m pdftool.ui_theme`

## Qué incluye

- **Paleta verde** (`paleta.py`): barra lateral verde bosque con degradado, fondo verde muy claro, verdes `#16A34A`/`#15803D` para acciones y menta `#34D399` para detalles. Cambia los colores aquí y se regenera todo el estilo.
- **Fuentes propias** (`fonts/`, licencia SIL OFL): *Outfit* para títulos y botones principales, *Plus Jakarta Sans* para el texto. Se cargan con la app, no hace falta instalarlas.
- **Hoja de estilos** (`estilos.py`): botones, campos, listas, desplegables, casillas, barra de progreso con degradado, scrollbars finas, tooltips y diálogos.
- **Efectos** (`efectos.py`), aplicados automáticamente:
  - sombra suave en cada `QFrame#tarjeta`;
  - el botón `#primario` se "eleva" (sombra animada) al pasar el ratón y se hunde al pulsarlo;
  - cada página entra con fundido + deslizamiento al cambiar en el `QStackedWidget`;
  - `animar_progreso(barra, valor)` y `pulso(widget)` (destello verde al terminar).
- **Widgets** (`widgets.py`): `toast(ventana, mensaje, tipo)` (notificación que entra deslizándose y se va sola) y `zona_soltar(...)` (zona de arrastrar archivos que se ilumina y hace rebotar el icono).

## objectNames que reconoce el estilo

`primario`, `secundario`, `peligro`, `tarjeta`, `titulo`, `subtitulo`, `seccion`, `ayuda`, `estado` (con propiedad `tipo` = `exito` / `error` / `aviso` / `info`), `navegacion`, `lateral`, `marca`, `pie`, `zona_soltar`.

`aplicar_tema(app, efectos=False)` desactiva sombras y animaciones (equipos lentos o tests).
