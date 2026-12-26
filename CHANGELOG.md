# Historial de cambios

## 1.2.3 — 2026-12-26

- Corregida la causa de los iconos duplicados en KDE Plasma: el instalador deja de ejecutar la integración automática con el panel, que no detectaba iconos independientes del gestor de tareas.
- Las actualizaciones ya **no añaden ni eliminan accesos del panel**, aunque SplitX esté abierto o su icono se haya retirado manualmente.
- Retirados los scripts anteriores de anclaje automático; el instalador elimina únicamente sus copias instaladas por SplitX, nunca widgets del usuario.
- Conservados los accesos del menú de aplicaciones y escritorio, preferencias, memoria de tamaños y corrección de la barra de título de Konsole.

## 1.2.2 — 2026-12-26

- Arreglado el posicionamiento de la barra de título de Konsole: SplitX consulta los márgenes de decoración de KWin (`_NET_FRAME_EXTENTS`) y corrige el desplazamiento de `wmctrl` tras medir la posición real de la ventana.
- Redimensiona cada ventana teniendo en cuenta sus marcos exteriores, sin restar una altura fija para todos los navegadores.
- Memorización de la geometría exterior (formato V2) y lectura de distribuciones antiguas (formato V1).
- Anclaje al panel idempotente: limpia únicamente los accesos duplicados de SplitX y el antiguo acceso Pantalla Doble; conserva los demás iconos.
- Se conservan el README, la interfaz de Configuración y Acerca de, la autoría y la licencia GPL-3.0.

## 1.2.1 — 2026-12-24

- Nueva opción «Mostrar la barra de título de Konsole (botón X)», activada de forma predeterminada.
- Si Konsole tiene habilitada la opción de quitar el marco, SplitX la desactiva antes de abrir una terminal nueva y conserva una copia de seguridad de `konsolerc`.
- Si una regla de KWin sigue ocultando el marco, indica cómo restablecerlo con Alt+F3.
- No fuerza el cierre de Konsole ni modifica las reglas globales de ventanas de Plasma.
- Compatible con la configuración de SplitX 1.2.0, que se conserva al actualizar.

## 1.2.0 — 2026-12-24

- Guarda automáticamente las dimensiones y posiciones modificadas por el usuario.
- Restaura la distribución aprendida en futuras ejecuciones, adaptándola al área de pantalla.
- Nuevo panel gráfico Qt con pestañas **Configuración** y **Acerca de**.
- Opción para desactivar la memorización y olvidar una distribución guardada.
- Muestra la autoría de **Francisco Aleixandre Berlanga Jiménez (AlexDsoft)** y el texto GPL-3.0.
- Acceso a Configuración desde el menú y como acción contextual en el icono de SplitX.
- Conserva las preferencias al actualizar desde versiones anteriores.

## 1.1.0 — 2026-12-22

- Nuevo README para la publicación del proyecto y licencia GNU GPLv3 (`GPL-3.0-only`).
- Instalación opcional del acceso anclado en el panel de KDE Plasma.
- Anclaje junto al acceso de capturas de pantalla cuando sea posible.

## 1.0.0 — 2026-12-22

- Primera versión del organizador de navegador y terminal para X11.
