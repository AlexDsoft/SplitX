#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Francisco Aleixandre Berlanga Jiménez (AlexDsoft)
set -euo pipefail

BASE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR="$HOME/.local/share/splitx"
CONFIG_DIR="$HOME/.config/splitx"
APPLICATIONS="$HOME/.local/share/applications"
mkdir -p "$APP_DIR" "$CONFIG_DIR" "$APPLICATIONS"

# Python de sistema: apt instala PyQt5 para /usr/bin/python3 en Mint/Ubuntu.
PYTHON_BIN="$(command -v python3)"
if [[ -x /usr/bin/python3 ]]; then PYTHON_BIN="/usr/bin/python3"; fi

missing=()
for program in wmctrl xprop xrandr; do
  command -v "$program" >/dev/null 2>&1 || missing+=("$program")
done
if ((${#missing[@]} > 0)); then
  echo "Faltan herramientas: ${missing[*]}"
  if command -v apt-get >/dev/null 2>&1; then
    echo "Instalando herramientas necesarias a través de APT..."
    sudo apt-get install -y wmctrl x11-utils x11-xserver-utils
  else
    echo "Instala wmctrl, xprop y xrandr con el gestor de paquetes de tu sistema." >&2
    exit 1
  fi
fi

if ! "$PYTHON_BIN" -c 'import PyQt5' >/dev/null 2>&1 &&
   ! "$PYTHON_BIN" -c 'import PyQt6' >/dev/null 2>&1; then
  if command -v apt-get >/dev/null 2>&1; then
    echo "Instalando PyQt5 para la ventana de Configuración y Acerca de..."
    sudo apt-get install -y python3-pyqt5
  else
    echo "Necesitas PyQt5 o PyQt6 para abrir la configuración de SplitX." >&2
    exit 1
  fi
fi

install -m 755 "$BASE/splitx.py" "$APP_DIR/splitx.py"
install -m 644 "$BASE/splitx_gui.py" "$APP_DIR/splitx_gui.py"
install -m 644 "$BASE/splitx.svg" "$APP_DIR/splitx.svg"
install -m 644 "$BASE/LICENSE" "$APP_DIR/LICENSE"
install -m 644 "$BASE/README.md" "$APP_DIR/README.md"
# A partir de 1.2.3 NO se edita el panel de KDE durante una instalación.
# Los accesos anteriores pueden ser widgets independientes del gestor de
# tareas; no existe un método seguro de detectar todos ellos automáticamente.
# Quitamos solo los antiguos scripts instalados por SplitX, nunca iconos o
# archivos de configuración de Plasma.
rm -f -- "$APP_DIR/anclar_plasma.sh" "$APP_DIR/anclar_plasma.js"

# Conserva la configuración existente e importa la edición histórica.
if [[ ! -f "$CONFIG_DIR/config.ini" && -f "$HOME/.config/pantalla-doble/config.ini" ]]; then
  cp -- "$HOME/.config/pantalla-doble/config.ini" "$CONFIG_DIR/config.ini"
fi
if [[ ! -f "$CONFIG_DIR/config.ini" ]]; then
  install -m 644 "$BASE/config.ini" "$CONFIG_DIR/config.ini"
fi

LAUNCHER="$APPLICATIONS/splitx.desktop"
cat > "$LAUNCHER" <<EOF
[Desktop Entry]
Type=Application
Name=SplitX
Comment=Organiza navegador y terminal en dos zonas
Exec=$PYTHON_BIN "$APP_DIR/splitx.py"
Icon=$APP_DIR/splitx.svg
Terminal=false
Categories=Utility;System;
StartupNotify=false
Actions=Settings;

[Desktop Action Settings]
Name=Configurar SplitX
Icon=preferences-system
Exec=$PYTHON_BIN "$APP_DIR/splitx.py" --config
EOF
chmod +x "$LAUNCHER"

# Acceso separado para localizar fácilmente la configuración en el menú.
cat > "$APPLICATIONS/splitx-config.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Configuración de SplitX
Comment=Configuración y Acerca de SplitX
Exec=$PYTHON_BIN "$APP_DIR/splitx.py" --config
Icon=preferences-system
Terminal=false
Categories=Settings;Utility;
StartupNotify=true
EOF
chmod +x "$APPLICATIONS/splitx-config.desktop"

if [[ -f "$APPLICATIONS/pantalla-doble.desktop" ]]; then
  rm -f -- "$APPLICATIONS/pantalla-doble.desktop"
  rm -rf -- "$HOME/.local/share/pantalla-doble"
fi
for old in "$HOME/Escritorio/Pantalla Doble.desktop" "$HOME/Desktop/Pantalla Doble.desktop"; do
  [[ ! -f "$old" ]] || rm -f -- "$old"
done

DESKTOP_DIR=""
if command -v xdg-user-dir >/dev/null 2>&1; then
  DESKTOP_DIR="$(xdg-user-dir DESKTOP 2>/dev/null || true)"
fi
if [[ -z "$DESKTOP_DIR" || ! -d "$DESKTOP_DIR" ]]; then
  for d in "$HOME/Escritorio" "$HOME/Desktop"; do
    if [[ -d "$d" ]]; then DESKTOP_DIR="$d"; break; fi
  done
fi
if [[ -d "$DESKTOP_DIR" ]]; then
  install -m 755 "$LAUNCHER" "$DESKTOP_DIR/SplitX.desktop"
fi

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$APPLICATIONS" >/dev/null 2>&1 || true
fi
if command -v kbuildsycoca5 >/dev/null 2>&1; then
  kbuildsycoca5 >/dev/null 2>&1 || true
elif command -v kbuildsycoca6 >/dev/null 2>&1; then
  kbuildsycoca6 >/dev/null 2>&1 || true
fi

echo
echo "INSTALACIÓN COMPLETADA: SplitX 1.2.3"
echo "Ejecutar: menú de aplicaciones > SplitX"
echo "Configurar: clic derecho sobre SplitX > Configurar SplitX"
echo "Alternativa: menú de aplicaciones > Configuración de SplitX"
echo "La configuración y los tamaños anteriores se conservan."

echo "El instalador NO modifica el panel de Plasma ni añade iconos automáticamente."
echo "Para fijar SplitX en un lugar concreto: menú de aplicaciones > SplitX;"
echo "clic derecho > Añadir al panel, o arrastra el lanzador al panel en modo edición."
echo "Si ya lo tenías fijado, el icono existente se conserva."
