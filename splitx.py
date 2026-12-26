#!/usr/bin/env python3
"""SplitX: sitúa navegador y terminal en una pantalla KDE Plasma/X11.

La disposición editada por el usuario se recuerda mediante un observador ligero
que solo está activo mientras existen las dos ventanas organizadas.
"""

# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Francisco Aleixandre Berlanga Jiménez (AlexDsoft)

from __future__ import annotations

import configparser
import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

NAME = "SplitX"
VERSION = "1.2.3"
APP_ID = "splitx"
CONFIG_DIR = Path.home() / ".config" / APP_ID
CONFIG_PATH = CONFIG_DIR / "config.ini"
LAYOUT_PATH = CONFIG_DIR / "distribucion.json"
LOG_PATH = Path.home() / ".cache" / APP_ID / "errores.log"
KONSOLE_CONFIG = Path.home() / ".config" / "konsolerc"
KONSOLE_BACKUP = CONFIG_DIR / "konsolerc-antes-de-splitx.bak"
# El token se guarda en runtime para que al pulsar SplitX de nuevo el observador
# antiguo deje de trabajar (y no sobrescriba la distribución nueva).
RUNTIME_BASE = Path(os.environ.get("XDG_RUNTIME_DIR", str(Path.home() / ".cache")))
WATCH_TOKEN_PATH = RUNTIME_BASE / f"splitx-watch-{os.getuid()}.json"

BROWSERS = re.compile(
    r"firefox|navigator|librewolf|waterfox|floorp|zen(?:-browser)?|"
    r"chrom(?:e|ium)|brave|vivaldi|opera|microsoft-edge|edge|"
    r"falkon|epiphany|qutebrowser|midori|tor-browser|palemoon|"
    r"ungoogled|seamonkey|yandex-browser", re.IGNORECASE,
)
TERMINALS = re.compile(
    r"konsole|xterm|gnome-terminal|xfce4-terminal|mate-terminal|"
    r"qterminal|lxterminal|tilix|alacritty|kitty|wezterm|terminator|"
    r"foot|st(?:-256color)?", re.IGNORECASE,
)


@dataclass(frozen=True)
class Window:
    wid: str
    desktop: int
    x: int
    y: int
    width: int
    height: int
    wmclass: str
    title: str


@dataclass(frozen=True)
class Rectangle:
    x: int
    y: int
    width: int
    height: int


@dataclass(frozen=True)
class Settings:
    side: str = "derecha"
    browser_ratio: float = 0.62
    gap: int = 8
    remember: bool = True
    terminal_titlebar: bool = True


def command(*args: str, required: bool = True) -> str:
    proc = subprocess.run(args, text=True, capture_output=True, check=False, timeout=9)
    if required and proc.returncode != 0:
        raise RuntimeError(f"{' '.join(args)}: {proc.stderr.strip() or 'falló'}")
    return proc.stdout


def notify(message: str, error: bool = False) -> None:
    if error:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with LOG_PATH.open("a", encoding="utf-8") as file:
            file.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} | {message}\n")
    if shutil.which("notify-send"):
        subprocess.run(
            ["notify-send", "-u", "critical" if error else "normal", NAME, message],
            check=False, timeout=5,
        )
    else:
        print(message, file=sys.stderr if error else sys.stdout)


def read_settings() -> Settings:
    cfg = configparser.ConfigParser()
    cfg.read(CONFIG_PATH, encoding="utf-8")
    side = cfg.get("ventanas", "terminal", fallback="derecha").strip().lower()
    if side not in ("derecha", "izquierda"):
        side = "derecha"
    try:
        percent = cfg.getfloat("ventanas", "navegador_porcentaje", fallback=62.0)
        percent = max(30.0, min(80.0, percent))
        gap = max(0, min(36, cfg.getint("ventanas", "separacion_px", fallback=8)))
        remember = cfg.getboolean("ventanas", "recordar_distribucion", fallback=True)
        terminal_titlebar = cfg.getboolean("ventanas", "mostrar_barra_terminal", fallback=True)
    except ValueError:
        percent, gap, remember, terminal_titlebar = 62.0, 8, True, True
    return Settings(side, percent / 100, gap, remember, terminal_titlebar)


def save_settings(settings: Settings) -> None:
    cfg = configparser.ConfigParser()
    cfg["ventanas"] = {
        "terminal": settings.side,
        "navegador_porcentaje": str(round(settings.browser_ratio * 100)),
        "separacion_px": str(settings.gap),
        "recordar_distribucion": "yes" if settings.remember else "no",
        "mostrar_barra_terminal": "yes" if settings.terminal_titlebar else "no",
    }
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    temp = CONFIG_PATH.with_name(f".config-{uuid.uuid4().hex}.tmp")
    try:
        with temp.open("w", encoding="utf-8") as file:
            cfg.write(file)
        os.chmod(temp, 0o600)
        os.replace(temp, CONFIG_PATH)
    finally:
        temp.unlink(missing_ok=True)


def window_list() -> list[Window]:
    windows: list[Window] = []
    for line in command("wmctrl", "-lGx").splitlines():
        fields = line.split(maxsplit=8)
        if len(fields) < 8:
            continue
        try:
            windows.append(Window(
                fields[0], int(fields[1]), int(fields[2]), int(fields[3]),
                int(fields[4]), int(fields[5]), fields[6],
                fields[8] if len(fields) > 8 else "",
            ))
        except ValueError:
            continue
    return windows


def active_window() -> str | None:
    output = command("xprop", "-root", "_NET_ACTIVE_WINDOW", required=False)
    match = re.search(r"0x[0-9a-fA-F]+", output)
    return match.group(0).lower() if match else None


def current_desktop_and_workarea() -> tuple[int, Rectangle]:
    lines = command("wmctrl", "-d").splitlines()
    active = next((line for line in lines if re.search(r"^\s*\d+\s+\*\s", line)), None)
    if not active:
        active = lines[0] if lines else ""
    m = re.match(r"\s*(\d+)", active)
    desktop = int(m.group(1)) if m else 0
    wa = re.search(r"WA:\s*(-?\d+),(-?\d+)\s+(\d+)x(\d+)", active)
    if wa:
        return desktop, Rectangle(*map(int, wa.groups()))
    geometry = re.search(r"DG:\s*(\d+)x(\d+)", active)
    if geometry:
        return desktop, Rectangle(0, 0, *map(int, geometry.groups()))
    return desktop, Rectangle(0, 0, 1366, 768)


def monitors() -> list[tuple[Rectangle, bool]]:
    result = []
    if not shutil.which("xrandr"):
        return result
    output = command("xrandr", "--listmonitors", required=False)
    for line in output.splitlines()[1:]:
        size = re.search(r"(\d+)/\d+x(\d+)/\d+\+(-?\d+)\+(-?\d+)", line)
        if size:
            w, h, x, y = map(int, size.groups())
            result.append((Rectangle(x, y, w, h), "*" in line.split()[1]))
    return result


def intersection(a: Rectangle, b: Rectangle) -> Rectangle:
    x, y = max(a.x, b.x), max(a.y, b.y)
    right = min(a.x + a.width, b.x + b.width)
    bottom = min(a.y + a.height, b.y + b.height)
    return Rectangle(x, y, max(0, right - x), max(0, bottom - y))


def choose_area(browser: Window, workarea: Rectangle) -> Rectangle:
    screens = monitors()
    if not screens:
        return workarea
    browser_rect = Rectangle(browser.x, browser.y, browser.width, browser.height)
    screen, _ = max(screens, key=lambda item: (
        intersection(item[0], browser_rect).width
        * intersection(item[0], browser_rect).height, item[1],
    ))
    usable = intersection(screen, workarea)
    return usable if usable.width >= 640 and usable.height >= 400 else screen


def pick_browser(windows: list[Window], desktop: int, active: str | None) -> Window | None:
    candidates = [w for w in windows if BROWSERS.search(w.wmclass)]
    if not candidates:
        return None
    focused = next((w for w in candidates if w.wid.lower() == active), None)
    if focused:
        return focused
    on_desktop = [w for w in candidates if w.desktop in (-1, desktop)]
    return (on_desktop or candidates)[-1]


def start_browser() -> None:
    default = command("xdg-settings", "get", "default-web-browser", required=False).strip() \
        if shutil.which("xdg-settings") else ""
    if default and shutil.which("gtk-launch"):
        subprocess.Popen(["gtk-launch", default], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return
    if default and shutil.which("gio"):
        for folder in (Path.home() / ".local/share/applications", Path("/usr/share/applications")):
            f = folder / default
            if f.exists():
                subprocess.Popen(["gio", "launch", str(f)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return
    for browser in ("firefox", "brave-browser", "chromium", "google-chrome", "falkon"):
        if shutil.which(browser):
            subprocess.Popen([browser], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
    raise RuntimeError("No encontré ningún navegador. Abre tu navegador habitual y pulsa el icono otra vez.")


def konsole_frameless_enabled() -> bool:
    """Lee la preferencia oficial de Konsole sin alterar su archivo."""
    cfg = configparser.ConfigParser(interpolation=None)
    try:
        cfg.read(KONSOLE_CONFIG, encoding="utf-8")
        return cfg.getboolean("KonsoleWindow", "RemoveWindowTitleBarAndFrame", fallback=False)
    except (OSError, configparser.Error, ValueError):
        return False


def ensure_konsole_titlebar() -> bool:
    """Desactiva la opción sin marco de Konsole antes de abrir otra instancia.

    Solo se modifica una clave concreta y solo si está activada. Se crea una
    copia de seguridad una única vez. Las reglas de KWin podrían prevalecer.
    """
    if not konsole_frameless_enabled():
        return True
    writer = shutil.which("kwriteconfig5") or shutil.which("kwriteconfig6")
    if not writer:
        notify("Konsole tiene oculto el marco. Desactiva «Eliminar barra de título y marco» en Konsole > Configuración > General.", error=True)
        return False
    try:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        if KONSOLE_CONFIG.exists() and not KONSOLE_BACKUP.exists():
            shutil.copy2(KONSOLE_CONFIG, KONSOLE_BACKUP)
            os.chmod(KONSOLE_BACKUP, 0o600)
        result = subprocess.run(
            [writer, "--file", "konsolerc", "--group", "KonsoleWindow",
             "--key", "RemoveWindowTitleBarAndFrame", "false"],
            text=True, capture_output=True, check=False, timeout=9,
        )
        if result.returncode:
            notify("No se pudo restaurar la barra de título de Konsole: " +
                   (result.stderr.strip() or "error desconocido"), error=True)
            return False
        return True
    except (OSError, subprocess.SubprocessError) as exc:
        notify("No se pudo cambiar la preferencia de Konsole: " + str(exc), error=True)
        return False


def frame_extents(window_id: str) -> tuple[int, int, int, int]:
    """Obtiene márgenes reales del marco de KWin: izquierda, derecha, arriba, abajo.

    wmctrl -lGx devuelve coordenadas del cliente. El marco (barra de título)
    se extiende por ENCIMA de esas coordenadas en aplicaciones como Konsole.
    El cálculo evita que la X termine fuera de la pantalla.
    """
    try:
        output = command("xprop", "-id", window_id, "_NET_FRAME_EXTENTS", required=False)
    except (OSError, subprocess.SubprocessError):
        return 0, 0, 0, 0
    match = re.search(r"_NET_FRAME_EXTENTS[^=]*=\s*(-?\d+),\s*(-?\d+),\s*(-?\d+),\s*(-?\d+)", output)
    if match is None:
        return 0, 0, 0, 0
    left, right, top, bottom = map(int, match.groups())
    # Evitamos geometrías incorrectas producidas por extensiones absurdas.
    if any(n < 0 or n > 160 for n in (left, right, top, bottom)):
        return 0, 0, 0, 0
    return left, right, top, bottom


def terminal_has_titlebar(window_id: str) -> bool | None:
    """Consulta si KWin ha aplicado una decoración superior."""
    margins = frame_extents(window_id)
    if margins == (0, 0, 0, 0):
        output = command("xprop", "-id", window_id, "_NET_FRAME_EXTENTS", required=False)
        if "not found" in output or "no such" in output.lower():
            return None
    return margins[2] > 8


def outer_rectangle(w: Window, margins: tuple[int, int, int, int] | None = None) -> Rectangle:
    """Geometría externa, incluida la barra superior y los bordes."""
    left, right, top, bottom = frame_extents(w.wid) if margins is None else margins
    return Rectangle(w.x - left, w.y - top,
                     w.width + left + right, w.height + top + bottom)


def start_terminal() -> None:
    launchers = (
        ("konsole", "--separate"), ("xfce4-terminal", "--disable-server"),
        ("gnome-terminal", "--window"), ("qterminal",), ("mate-terminal",),
        ("x-terminal-emulator",), ("xterm",),
    )
    for launcher in launchers:
        if shutil.which(launcher[0]):
            subprocess.Popen(list(launcher), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
    raise RuntimeError("No encuentro un emulador de terminal. Instala Konsole.")


def wait_for_window(predicate, timeout: float = 6.0) -> Window | None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        candidates = [w for w in window_list() if predicate(w)]
        if candidates:
            return candidates[-1]
        time.sleep(0.20)
    return None


def arrange_window(win: Window, target: Rectangle, exact: bool = False) -> None:
    """Ajusta el rectángulo EXTERIOR real, no solo el área cliente.

    KWin puede interpretar wmctrl -e con el borde superior fuera de la pantalla.
    En lugar de restar una altura fija, medimos _NET_FRAME_EXTENTS y corregimos
    la posición con la geometría obtenida tras la primera orden.
    """
    ident = win.wid
    command("wmctrl", "-i", "-a", ident)
    command("wmctrl", "-i", "-r", ident, "-b", "remove,fullscreen")
    command("wmctrl", "-i", "-r", ident, "-b", "remove,maximized_vert,maximized_horz")
    time.sleep(0.12)
    margins = frame_extents(ident)
    l, r, t, b = margins
    # wmctrl cambia el tamaño de CLIENTE. El objetivo, en cambio, incluye el marco.
    width = max(270, target.width - l - r)
    height = max(220, target.height - t - b)
    request_x, request_y = target.x, target.y
    for attempt in range(3):
        command("wmctrl", "-i", "-r", ident, "-e",
                f"0,{request_x},{request_y},{width},{height}")
        time.sleep(0.17)
        current = next((w for w in window_list() if w.wid.lower() == ident.lower()), None)
        if current is None:
            break
        actual = outer_rectangle(current, margins)
        dx, dy = target.x - actual.x, target.y - actual.y
        dw, dh = target.width - actual.width, target.height - actual.height
        if max(abs(dx), abs(dy), abs(dw), abs(dh)) <= 2:
            break
        # Las coordenadas pasadas a wmctrl pueden tener un desplazamiento
        # sistemático igual a la altura de la barra de título; lo compensamos.
        request_x += dx
        request_y += dy
        width = max(270, width + dw)
        height = max(220, height + dh)


def default_rectangles(area: Rectangle, settings: Settings) -> tuple[Rectangle, Rectangle]:
    border = 5
    width = area.width - 2 * border - settings.gap
    browser_width = int(width * settings.browser_ratio)
    terminal_width = width - browser_width
    left = area.x + border
    top = area.y + border
    height = area.height - 2 * border
    if settings.side == "derecha":
        b_rect = Rectangle(left, top, browser_width, height)
        t_rect = Rectangle(left + browser_width + settings.gap, top, terminal_width, height)
    else:
        t_rect = Rectangle(left, top, terminal_width, height)
        b_rect = Rectangle(left + terminal_width + settings.gap, top, browser_width, height)
    return b_rect, t_rect


def relative_rectangle(rect: Rectangle, area: Rectangle) -> list[float]:
    return [round((rect.x - area.x) / area.width, 6),
            round((rect.y - area.y) / area.height, 6),
            round(rect.width / area.width, 6), round(rect.height / area.height, 6)]


def make_layout(browser: Window, terminal: Window, area: Rectangle) -> dict:
    # V2: guardamos marco COMPLETO, y no las coordenadas del cliente (V1).
    return {"version": 2,
            "area": [area.width, area.height],
            "browser": relative_rectangle(outer_rectangle(browser), area),
            "terminal": relative_rectangle(outer_rectangle(terminal), area)}


def restore_rectangle(coords: list, area: Rectangle) -> Rectangle:
    if not isinstance(coords, list) or len(coords) != 4:
        raise ValueError("Coordenadas de ventana no válidas")
    px, py, pw, ph = (float(n) for n in coords)
    if not all(-1.0 <= n <= 2.0 for n in (px, py, pw, ph)):
        raise ValueError("Coordenadas de ventana fuera de rango")
    w = min(area.width, max(270, round(pw * area.width)))
    h = min(area.height, max(220, round(ph * area.height)))
    x = max(area.x, min(area.x + area.width - w, area.x + round(px * area.width)))
    y = max(area.y, min(area.y + area.height - h, area.y + round(py * area.height)))
    return Rectangle(x, y, w, h)


def load_layout(area: Rectangle) -> tuple[Rectangle, Rectangle] | None:
    try:
        data = json.loads(LAYOUT_PATH.read_text(encoding="utf-8"))
        if data["version"] not in (1, 2):
            return None
        return restore_rectangle(data["browser"], area), restore_rectangle(data["terminal"], area)
    except (OSError, KeyError, ValueError, TypeError, json.JSONDecodeError):
        return None


def atomic_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        with temp.open("w", encoding="utf-8") as file:
            json.dump(obj, file, ensure_ascii=False, indent=2)
            file.write("\n")
        os.chmod(temp, 0o600)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def invalidate_watcher() -> str:
    token = uuid.uuid4().hex
    atomic_json(WATCH_TOKEN_PATH, {"token": token})
    return token


def watcher_is_current(token: str) -> bool:
    try:
        return json.loads(WATCH_TOKEN_PATH.read_text(encoding="utf-8")).get("token") == token
    except (OSError, ValueError):
        return False


def geometric_signature(w: Window) -> tuple[int, int, int, int]:
    return w.x, w.y, w.width, w.height


def watch_layout(browser_id: str, terminal_id: str, area: Rectangle, token: str) -> None:
    """Observa las dos ventanas y memoriza cambios manuales estabilizados.

    No altera nunca la geometría: únicamente la lee y la guarda. Finaliza al
    cerrar una de las ventanas, al desactivar la opción o al iniciar otra pareja.
    """
    time.sleep(0.50)
    windows = {w.wid.lower(): w for w in window_list()}
    browser = windows.get(browser_id.lower())
    terminal = windows.get(terminal_id.lower())
    if not browser or not terminal:
        return
    last = (geometric_signature(browser), geometric_signature(terminal))
    saved = last
    changed_at = time.monotonic()
    while watcher_is_current(token):
        if not read_settings().remember:
            return
        time.sleep(0.75)
        if not watcher_is_current(token):
            return
        windows = {w.wid.lower(): w for w in window_list()}
        browser = windows.get(browser_id.lower())
        terminal = windows.get(terminal_id.lower())
        if not browser or not terminal:
            return
        current = (geometric_signature(browser), geometric_signature(terminal))
        if current != last:
            last = current
            changed_at = time.monotonic()
        elif current != saved and time.monotonic() - changed_at >= 1.5:
            # Las ventanas permanecen en la posición decidida por el usuario.
            if not watcher_is_current(token):
                return
            atomic_json(LAYOUT_PATH, make_layout(browser, terminal, area))
            saved = current


def launch_watcher(browser: Window, terminal: Window, area: Rectangle, token: str) -> None:
    args = [sys.executable, str(Path(__file__).resolve()), "--watch", browser.wid,
            terminal.wid, str(area.x), str(area.y), str(area.width), str(area.height), token]
    subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True)


def main(force_default: bool = False) -> None:
    if os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland":
        raise RuntimeError(
            "Esta versión funciona en una sesión X11. En la pantalla de inicio "
            "de sesión de KDE elige «Plasma (X11)» y vuelve a entrar. "
            "Guarda antes tu trabajo."
        )
    for cmd in ("wmctrl", "xprop"):
        if not shutil.which(cmd):
            raise RuntimeError(f"Falta «{cmd}». Ejecuta de nuevo el instalador.")
    if not os.environ.get("DISPLAY"):
        raise RuntimeError("No encuentro la sesión gráfica X11 (variable DISPLAY ausente).")

    # Impide que un observador anterior sobrescriba los cambios nuevos.
    token = invalidate_watcher()
    settings = read_settings()
    desktop, workarea = current_desktop_and_workarea()
    opened = window_list()
    browser = pick_browser(opened, desktop, active_window())
    if browser is None:
        before = {w.wid for w in opened}
        start_browser()
        browser = wait_for_window(
            lambda w: w.wid not in before and bool(BROWSERS.search(w.wmclass)), timeout=9.0,
        )
        if browser is None:
            desktop, _ = current_desktop_and_workarea()
            browser = pick_browser(window_list(), desktop, active_window())
        if browser is None:
            raise RuntimeError("El navegador no ha abierto una ventana visible.")

    command("wmctrl", "-i", "-a", browser.wid)
    desktop, workarea = current_desktop_and_workarea()
    area = choose_area(browser, workarea)
    if area.width < 630 or area.height < 400:
        raise RuntimeError("La pantalla no tiene espacio suficiente para colocar ambas ventanas.")

    before_terminals = {w.wid for w in window_list() if TERMINALS.search(w.wmclass)}
    if settings.terminal_titlebar and shutil.which("konsole"):
        ensure_konsole_titlebar()
    start_terminal()
    terminal = wait_for_window(
        lambda w: w.wid not in before_terminals and bool(TERMINALS.search(w.wmclass)),
    )
    if terminal is None:
        terminals = [w for w in window_list() if TERMINALS.search(w.wmclass)]
        terminal = terminals[-1] if terminals else None
    if terminal is None:
        raise RuntimeError("La terminal no llegó a abrirse.")
    if terminal.wid == browser.wid:
        raise RuntimeError("No se pudieron distinguir las dos ventanas.")

    cached = load_layout(area) if settings.remember and not force_default else None
    b_rect, t_rect = cached if cached else default_rectangles(area, settings)
    arrange_window(browser, b_rect, exact=bool(cached))
    arrange_window(terminal, t_rect, exact=bool(cached))
    time.sleep(0.25)
    arrange_window(terminal, t_rect, exact=bool(cached))
    command("wmctrl", "-i", "-a", terminal.wid)
    if settings.terminal_titlebar and "konsole" in terminal.wmclass.lower():
        # En caso de reglas de KWin que impidan la decoración, informamos del
        # ajuste manual necesario, sin tocar reglas globales ni matar Konsole.
        if terminal_has_titlebar(terminal.wid) is False:
            notify("KWin informa que Konsole no tiene marco. Comprueba las reglas de ventana de KWin; Alt+F4 permite cerrar.")
        else:
            visible = next((w for w in window_list() if w.wid.lower() == terminal.wid.lower()), None)
            if visible and outer_rectangle(visible).y < area.y - 2:
                notify("La barra de Konsole parece estar fuera de pantalla. Consulta ~/.cache/splitx/errores.log.", error=True)
    # El observador aprende cualquier ajuste hecho después de la distribución.
    if settings.remember:
        launch_watcher(browser, terminal, area, token)


def cli() -> None:
    try:
        if len(sys.argv) > 1 and sys.argv[1] == "--config":
            from splitx_gui import run
            run()
        elif len(sys.argv) > 1 and sys.argv[1] == "--watch":
            if len(sys.argv) != 9:
                raise ValueError("Argumentos de observador incorrectos")
            browser_id, terminal_id = sys.argv[2:4]
            area = Rectangle(*map(int, sys.argv[4:8]))
            watch_layout(browser_id, terminal_id, area, sys.argv[8])
        elif len(sys.argv) > 1 and sys.argv[1] == "--default":
            main(force_default=True)
        elif len(sys.argv) == 1:
            main()
        else:
            raise ValueError("Opciones disponibles: --config, --default")
    except Exception as exc:
        notify(str(exc), error=True)
        sys.exit(1)


if __name__ == "__main__":
    cli()
