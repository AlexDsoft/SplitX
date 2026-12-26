#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
set -euo pipefail
rm -f -- "$HOME/.local/share/applications/splitx.desktop"
rm -f -- "$HOME/.local/share/applications/splitx-config.desktop"
rm -rf -- "$HOME/.local/share/splitx"
for desktop in "$HOME/Escritorio/SplitX.desktop" "$HOME/Desktop/SplitX.desktop"; do
  [[ ! -f "$desktop" ]] || rm -f -- "$desktop"
done
echo "Si SplitX permanece anclado, clic derecho > Desanclar del gestor de tareas."
echo "SplitX desinstalado. La configuración se conserva en ~/.config/splitx/."
