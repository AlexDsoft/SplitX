#!/usr/bin/env python3
"""Configuración de SplitX con pestañas Qt para KDE Plasma."""

# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Francisco Aleixandre Berlanga Jiménez (AlexDsoft)

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

try:
    from PyQt5.QtCore import Qt
    from PyQt5.QtWidgets import (
        QApplication, QCheckBox, QComboBox, QDialog, QFormLayout, QHBoxLayout,
        QLabel, QMainWindow, QMessageBox, QPushButton, QSpinBox, QTabWidget,
        QTextEdit, QVBoxLayout, QWidget,
    )
    QT6 = False
except ImportError:
    try:
        from PyQt6.QtCore import Qt
        from PyQt6.QtWidgets import (
            QApplication, QCheckBox, QComboBox, QDialog, QFormLayout, QHBoxLayout,
            QLabel, QMainWindow, QMessageBox, QPushButton, QSpinBox, QTabWidget,
            QTextEdit, QVBoxLayout, QWidget,
        )
        QT6 = True
    except ImportError as exc:
        raise RuntimeError(
            "No está disponible PyQt5 ni PyQt6. En Linux Mint ejecuta: "
            "sudo apt install python3-pyqt5"
        ) from exc

from splitx import (
    VERSION, LAYOUT_PATH, Settings, invalidate_watcher, read_settings, save_settings,
)

BASE = Path(__file__).resolve().parent


def qt_exec(widget) -> int:
    return widget.exec() if QT6 else widget.exec_()


class SettingsWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"SplitX {VERSION} — Configuración")
        self.resize(600, 510)
        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)
        self.settings = read_settings()
        self._create_settings_tab()
        self._create_about_tab()

    def _create_settings_tab(self) -> None:
        page = QWidget()
        layout = QVBoxLayout(page)
        intro = QLabel(
            "Distribuye navegador y terminal como prefieras. "
            "Los ajustes se guardan para próximas ejecuciones."
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)
        form = QFormLayout()
        self.side = QComboBox()
        self.side.addItem("A la derecha", "derecha")
        self.side.addItem("A la izquierda", "izquierda")
        self.side.setCurrentIndex(0 if self.settings.side == "derecha" else 1)
        form.addRow("Posición de la terminal:", self.side)

        self.percent = QSpinBox()
        self.percent.setRange(30, 80)
        self.percent.setSuffix(" %")
        self.percent.setValue(round(self.settings.browser_ratio * 100))
        form.addRow("Ancho inicial del navegador:", self.percent)

        self.gap = QSpinBox()
        self.gap.setRange(0, 36)
        self.gap.setSuffix(" px")
        self.gap.setValue(self.settings.gap)
        form.addRow("Separación entre ventanas:", self.gap)
        layout.addLayout(form)

        self.remember = QCheckBox("Recordar automáticamente el tamaño y la posición de las ventanas")
        self.remember.setChecked(self.settings.remember)
        layout.addWidget(self.remember)
        self.terminal_titlebar = QCheckBox("Mostrar la barra de título de Konsole (incluye el botón X para cerrar)")
        self.terminal_titlebar.setChecked(self.settings.terminal_titlebar)
        self.terminal_titlebar.setToolTip(
            "Si Konsole tiene activada la opción 'Eliminar barra de título y marco', "
            "SplitX la desactivará al abrir una terminal nueva. También afecta a otras ventanas de Konsole."
        )
        layout.addWidget(self.terminal_titlebar)
        tip = QLabel(
            "Si una regla de KWin oculta el marco, pulsa Alt+F3 en Konsole > Más acciones "
            "> desactiva «Sin barra de título y marco». Alt+F4 cierra la ventana."
        )
        tip.setWordWrap(True)
        layout.addWidget(tip)
        detail = QLabel(
            "Cuando muevas o redimensiones las dos ventanas, SplitX guardará "
            "su distribución aproximadamente 2 segundos después del último ajuste. "
            "La próxima vez que pulses SplitX la recuperará."
        )
        detail.setWordWrap(True)
        layout.addWidget(detail)
        layout.addStretch(1)
        self.message = QLabel("")
        self.message.setWordWrap(True)
        layout.addWidget(self.message)

        actions = QHBoxLayout()
        self.reset = QPushButton("Olvidar distribución")
        self.reset.setToolTip("Elimina los tamaños guardados; recupera la distribución inicial")
        self.reset.clicked.connect(self.reset_layout)
        actions.addWidget(self.reset)
        actions.addStretch(1)
        save = QPushButton("Guardar")
        save.clicked.connect(self.save)
        actions.addWidget(save)
        apply = QPushButton("Guardar y distribuir ahora")
        apply.clicked.connect(self.apply)
        actions.addWidget(apply)
        layout.addLayout(actions)
        self.tabs.addTab(page, "Configuración")

    def _create_about_tab(self) -> None:
        page = QWidget()
        layout = QVBoxLayout(page)
        heading = QLabel(f"<h2>SplitX {VERSION}</h2>")
        layout.addWidget(heading)
        about = QLabel(
            "Organizador de ventanas para Linux y KDE Plasma (X11).<p>"
            "<b>Autor:</b> Francisco Aleixandre Berlanga Jiménez<br>"
            "<b>Proyecto:</b> AlexDsoft<br>"
            "<b>Copyright:</b> © 2026 Francisco Aleixandre Berlanga Jiménez</p>"
            "<b>Licencia:</b> GNU General Public License, versión 3 "
            "(GPL-3.0-only).<p>"
            "Este software es libre: puedes usarlo, estudiar su código, "
            "modificarlo y redistribuirlo bajo los términos de la licencia. "
            "Se proporciona sin garantía, según los términos de la GPL.</p>"
        )
        about.setWordWrap(True)
        about.setTextFormat(Qt.TextFormat.RichText if QT6 else Qt.RichText)
        layout.addWidget(about)
        view = QPushButton("Leer la licencia GPL-3.0 completa")
        view.clicked.connect(self.show_license)
        layout.addWidget(view)
        layout.addStretch()
        self.tabs.addTab(page, "Acerca de")

    def values(self) -> Settings:
        return Settings(self.side.currentData(), self.percent.value() / 100,
                        self.gap.value(), self.remember.isChecked(),
                        self.terminal_titlebar.isChecked())

    def save(self) -> None:
        new = self.values()
        old = read_settings()
        save_settings(new)
        # Cambiar la distribución base borra la anterior para que el ajuste
        # elegido en la pestaña se aplique de verdad en el siguiente clic.
        changed_base = (new.side, new.browser_ratio, new.gap) != (
            old.side, old.browser_ratio, old.gap
        )
        if changed_base:
            LAYOUT_PATH.unlink(missing_ok=True)
        if changed_base or not new.remember:
            invalidate_watcher()
        self.message.setText(
            "Preferencias guardadas. Se aplicará la nueva distribución inicial."
            if changed_base else "Preferencias guardadas."
        )

    def apply(self) -> None:
        self.save()
        subprocess.Popen([sys.executable, str(BASE / "splitx.py")],
                         stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
        self.close()

    def reset_layout(self) -> None:
        invalidate_watcher()
        LAYOUT_PATH.unlink(missing_ok=True)
        self.message.setText("Distribución memorizada eliminada. Puedes aplicar ahora la inicial.")

    def show_license(self) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle("Licencia GNU GPL-3.0 — SplitX")
        dialog.resize(720, 550)
        layout = QVBoxLayout(dialog)
        display = QTextEdit()
        display.setReadOnly(True)
        try:
            display.setPlainText((BASE / "LICENSE").read_text(encoding="utf-8"))
        except OSError:
            display.setPlainText("Archivo LICENSE no encontrado en la carpeta de instalación.")
        layout.addWidget(display)
        close = QPushButton("Cerrar")
        close.clicked.connect(dialog.accept)
        layout.addWidget(close)
        qt_exec(dialog)


def run() -> None:
    app = QApplication(sys.argv)
    app.setApplicationName("SplitX")
    window = SettingsWindow()
    window.show()
    sys.exit(qt_exec(app))


if __name__ == "__main__":
    run()
