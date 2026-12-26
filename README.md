# SplitX

**Organiza un navegador y una terminal en tu escritorio Linux con un clic.**

SplitX es una utilidad libre para Linux Mint y KDE Plasma **en sesiones X11**. Detecta el navegador, abre Konsole (u otra terminal compatible) y coloca las dos ventanas una junto a otra. Permite redimensionarlas y **recordar la disposición personalizada** para la próxima vez.

> Versión **1.2.3** · Escritorio KDE Plasma/X11 · Idioma español · Estado: versión para pruebas reales. Wayland aún no está soportado.

## Funciones

- Distribuye el navegador y la terminal lado a lado, sin cerrar pestañas.
- Reconoce Firefox, Brave, Chromium, Chrome y otros navegadores X11.
- **Guarda automáticamente la anchura, altura y posición** de las dos ventanas después de moverlas o redimensionarlas; espera a que termines el ajuste (aprox. 2 segundos).
- La próxima vez que abras SplitX, **recupera la última distribución**. Los valores se adaptan proporcionalmente al área disponible en pantalla.
- **Ventana de Configuración** con opciones de posición de terminal, porcentaje inicial, separación, recordar distribución, barra de título de Konsole y restaurar valores iniciales.
- **Pestaña Acerca de** con los datos del autor y la licencia GPL-3.0, cuyo texto íntegro puede consultarse desde la propia aplicación.
- El instalador **no modifica el panel de Plasma**: los iconos que coloques manualmente se mantienen sin duplicarse en cada actualización.
- Utiliza Python 3, PyQt5/PyQt6 solo para la configuración, y herramientas X11.

## Aspecto

```text
┌─────────────────────────────────────┬─────────────────────┐
│                                     │                     │
│              NAVEGADOR              │       TERMINAL      │
│                                     │                     │
│              62 %                   │        38 %         │
└─────────────────────────────────────┴─────────────────────┘
```

Los porcentajes anteriores solo son los valores iniciales. **Puedes cambiar el tamaño de las ventanas manualmente**. Cuando dejes de modificarlas, SplitX guarda los tamaños y posiciones para la siguiente ejecución; no vuelve a moverlas por su cuenta.

## Requisitos

- Linux con sesión gráfica **X11**, como KDE Plasma 5.27 en Linux Mint.
- Python 3.9 o posterior.
- `wmctrl`, `xprop`, `xrandr`; se instalan con APT si faltan.
- Para la interfaz: **PyQt5 o PyQt6** (el instalador proporciona `python3-pyqt5` en Mint/Ubuntu si se necesita). [Paquete de Ubuntu](https://packages.ubuntu.com/noble/python3-pyqt5).
- Un navegador y una terminal, preferentemente Konsole.

Comprueba la sesión:

```bash
echo "$XDG_SESSION_TYPE"
```

Debe indicar `x11`. Si indica `wayland`, esta versión todavía no puede organizar ventanas de forma fiable.

## Instalación o actualización

Descarga el ZIP, descomprímelo y abre una terminal dentro de la carpeta `SplitX`.

```bash
bash instalar.sh
```

No ejecutes el instalador con `sudo`: únicamente pedirá contraseña si necesita instalar dependencias mediante APT. **Si ya tienes instalada la versión anterior, basta con ejecutar de nuevo este instalador**. La configuración anterior y la distribución personalizada se conservan.

Se instala en `~/.local/share/splitx/` y crea los accesos del menú en `~/.local/share/applications/`. Si tienes carpeta de escritorio, también crea un acceso directo allí.

## Uso

1. Abre el navegador habitual.
2. Pulsa **SplitX** en el menú o en la barra de KDE.
3. Se abrirá la terminal junto al navegador.
4. **Cambia la anchura, altura o posición** de ambas ventanas a tu gusto.
5. Deja de moverlas unos segundos. SplitX guardará la disposición.
6. La próxima vez que lo pulses, recuperará esa distribución.

**Nota:** el pequeño observador de cambios solo está activo mientras las dos ventanas de esa ejecución permanezcan abiertas. Una vez se cierre cualquiera de ellas, deja de ejecutarse. Si haces varios cambios muy rápidos y cierras de inmediato, puede que el último no llegue a guardarse.

## Configuración y Acerca de

Tienes dos formas de entrar:

- **Clic derecho en el icono de SplitX** anclado a la barra de Plasma → **Configurar SplitX** (si el gestor de tareas muestra las acciones del lanzador).
- Abre **Configuración de SplitX** desde el menú de aplicaciones de KDE.

La ventana contiene dos pestañas:

### Configuración

- **Posición de la terminal:** izquierda o derecha.
- **Anchura inicial del navegador:** 30 a 80 %.
- **Separación entre ventanas:** 0 a 36 píxeles.
- **Recordar automáticamente el tamaño y la posición:** activado de forma predeterminada.
- **Mostrar barra de título de Konsole:** activado de forma predeterminada; permite ver la X de cerrar.
- **Olvidar distribución:** elimina el tamaño personalizado y vuelve a los porcentajes iniciales en la siguiente ejecución.
- **Guardar y distribuir ahora:** guarda las preferencias y reorganiza las ventanas inmediatamente.

Cambiar la posición, porcentaje inicial o separación borra la disposición guardada para que los nuevos ajustes surtan efecto. Si quieres conservar la distribución que has creado con el ratón, no modifiques esos parámetros.

### Acerca de

Datos del autor y versión, términos de la **GNU GPL versión 3** y un botón para leer la licencia completa.

La configuración se guarda en `~/.config/splitx/config.ini` y la última distribución en `~/.config/splitx/distribucion.json`. Ninguno de estos archivos se elimina al actualizar.

## Anclar el icono en KDE Plasma

**Desde la versión 1.2.3, el instalador no añade, mueve ni elimina iconos del panel.** Este cambio evita un problema de duplicación: en KDE Plasma un acceso puede existir como widget independiente o como lanzador dentro del gestor de tareas. La detección automática anterior solo reconocía algunos tipos de acceso y podía añadir otro icono.

Para dejar SplitX junto a Recortes Mint, abre el menú de aplicaciones, busca **SplitX** y utiliza la opción **Añadir al panel** si aparece. También puedes arrastrar el lanzador en el modo de edición del panel. Colócalo manualmente junto a Recortes Mint.

Si ya tienes el icono de SplitX fijado, **no hagas nada**: continuará ahí después de actualizar. Si retiraste todos los iconos, deberás añadir uno una sola vez.

El instalador sigue creando el acceso de SplitX en el menú, y un acceso de escritorio si utilizas esa carpeta. Esos accesos **no son iconos fijados en la barra inferior**.

## Desinstalación

Desde la carpeta del proyecto:

```bash
bash DESINSTALAR.sh
```

La configuración personal se conserva. Puedes borrar manualmente `~/.config/splitx/` si deseas eliminar también tus ajustes y distribución recordada.

## Barra de título de la terminal y botón de cierre

Por defecto, SplitX intenta que **Konsole muestre su barra de título y los botones de minimizar, maximizar y cerrar (X)**. Si Konsole tiene marcada la opción «Eliminar barra de título y marco», SplitX desactiva **esa preferencia global de Konsole** antes de iniciar la nueva ventana. No cambia ninguna otra preferencia ni fuerza el cierre de procesos existentes. Solo actúa si en Configuración de SplitX está marcada «Mostrar barra de título de Konsole».

**Aviso:** este cambio puede hacer reaparecer los marcos en otras ventanas nuevas de Konsole. Se guarda una copia de seguridad de `~/.config/konsolerc` en `~/.config/splitx/konsolerc-antes-de-splitx.bak` antes de cambiarlo, si era necesario. No se restaura automáticamente al desinstalar, para evitar sobrescribir cambios posteriores del usuario.

En la versión 1.2.2 se ha corregido también la geometría: **la coordenada vertical respeta la altura real de la barra de título** para que la X no termine fuera de la pantalla. Si aun así permanece oculta, comprueba reglas especiales de ventana de KWin. Para cerrar Konsole con el teclado: **Alt+F4**.

## Solución de problemas

- **El tamaño no se memoriza:** comprueba que «Recordar automáticamente...» esté activado, deja las dos ventanas abiertas al menos unos segundos después del cambio y vuelve a pulsar SplitX.
- **Se aplican los porcentajes iniciales:** elimina la distribución guardada si quieres recomenzar; cambia los valores desde Configuración.
- **No aparece el botón X de Konsole:** comprueba si el marco queda fuera de pantalla o si existe una regla de KWin que lo desactiva; véase el apartado anterior.
- **No aparece la interfaz:** ejecuta `sudo apt install python3-pyqt5` en Linux Mint.
- **No aparece el icono en la barra inferior:** añade SplitX manualmente desde el menú de aplicaciones. El instalador ya no modifica el panel automáticamente.
- **Wayland:** esta versión requiere una sesión X11.
- **Otros errores:** revisa `~/.cache/splitx/errores.log`.

## Estructura de archivos

| Archivo | Función |
| --- | --- |
| `splitx.py` | Detección, distribución y observación de ventanas |
| `splitx_gui.py` | Interfaz Qt con pestañas Configuración y Acerca de |
| `config.ini` | Preferencias iniciales |
| `splitx.svg` | Icono vectorial |
| `instalar.sh` | Instalador y accesos KDE |
| `DESINSTALAR.sh` | Desinstalador |
| `LICENSE` | Licencia GPL-3.0 completa |
| `tests/` | Pruebas automáticas |

## Autor y licencia

**Autor:** Francisco Aleixandre Berlanga Jiménez (**AlexDsoft**).

Copyright (C) 2026 Francisco Aleixandre Berlanga Jiménez.

Distribuido bajo la **GNU General Public License, versión 3.0 únicamente (GPL-3.0-only)**. Puedes utilizar, estudiar, modificar y redistribuir este software de acuerdo con las condiciones de la licencia. Se proporciona **sin ninguna garantía**, conforme a la GPL-3.0. Lee el texto íntegro en [LICENSE](LICENSE).

---

*English:* SplitX is an X11 window organizer for Linux. It automatically remembers manual browser and terminal resizing, offers a tabbed Qt settings dialog, and is licensed under GPL-3.0-only.
