"""Pruebas de almacenamiento, restauración y observación sin entorno X11."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, call

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import splitx


class SettingsTests(unittest.TestCase):
    def test_existing_ini_from_v1_is_accepted(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / 'config.ini'
            cfg.write_text('[ventanas]\nterminal = izquierda\nnavegador_porcentaje = 70\nseparacion_px = 10\n', encoding='utf-8')
            with patch.object(splitx, 'CONFIG_PATH', cfg):
                s = splitx.read_settings()
            self.assertEqual(s.side, 'izquierda')
            self.assertEqual(s.browser_ratio, 0.70)
            self.assertEqual(s.gap, 10)
            self.assertTrue(s.remember)

    def test_settings_save_and_reload(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / 'config.ini'
            with patch.object(splitx, 'CONFIG_DIR', Path(d)), patch.object(splitx, 'CONFIG_PATH', cfg):
                splitx.save_settings(splitx.Settings('derecha', 0.55, 11, False))
                got = splitx.read_settings()
                self.assertEqual(got, splitx.Settings('derecha', 0.55, 11, False))
                self.assertEqual(cfg.stat().st_mode & 0o777, 0o600)

    def test_invalid_percent_is_clamped(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / 'config.ini'
            cfg.write_text('[ventanas]\nnavegador_porcentaje = 100\n', encoding='utf-8')
            with patch.object(splitx, 'CONFIG_PATH', cfg):
                self.assertEqual(splitx.read_settings().browser_ratio, 0.80)


class KonsoleTitlebarTests(unittest.TestCase):
    def test_titlebar_enabled_by_default_for_old_ini(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / 'config.ini'
            cfg.write_text('[ventanas]\nrecordar_distribucion = yes\n', encoding='utf-8')
            with patch.object(splitx, 'CONFIG_PATH', cfg):
                self.assertTrue(splitx.read_settings().terminal_titlebar)

    def test_disable_titlebar_setting_is_respected(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / 'config.ini'
            with patch.object(splitx, 'CONFIG_DIR', Path(d)), patch.object(splitx, 'CONFIG_PATH', cfg):
                splitx.save_settings(splitx.Settings(terminal_titlebar=False))
                self.assertFalse(splitx.read_settings().terminal_titlebar)

    def test_frameless_konsole_uses_correct_kconfig_key(self):
        with tempfile.TemporaryDirectory() as d:
            config = Path(d) / 'konsolerc'
            config.write_text('[KonsoleWindow]\nRemoveWindowTitleBarAndFrame=true\n\n[Other]\nTheme=Dark\n', encoding='utf-8')
            backup = Path(d) / 'backup.ini'
            with patch.object(splitx, 'KONSOLE_CONFIG', config), \
                 patch.object(splitx, 'KONSOLE_BACKUP', backup), \
                 patch.object(splitx, 'CONFIG_DIR', Path(d)), \
                 patch.object(splitx.shutil, 'which', side_effect=lambda exe: '/usr/bin/kwriteconfig5' if exe == 'kwriteconfig5' else None), \
                 patch.object(splitx.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, '', '')) as run:
                self.assertTrue(splitx.ensure_konsole_titlebar())
                self.assertTrue(backup.exists())
                self.assertIn('RemoveWindowTitleBarAndFrame=true', backup.read_text(encoding='utf-8'))
                self.assertEqual(backup.stat().st_mode & 0o777, 0o600)
                self.assertEqual(run.call_args.args[0], [
                    '/usr/bin/kwriteconfig5', '--file', 'konsolerc', '--group',
                    'KonsoleWindow', '--key', 'RemoveWindowTitleBarAndFrame', 'false'])
                self.assertIn('Theme=Dark', config.read_text(encoding='utf-8'))

    def test_no_change_when_konsole_already_has_frame(self):
        with tempfile.TemporaryDirectory() as d:
            config = Path(d) / 'konsolerc'
            config.write_text('[KonsoleWindow]\nRemoveWindowTitleBarAndFrame=false\n', encoding='utf-8')
            with patch.object(splitx, 'KONSOLE_CONFIG', config), \
                 patch.object(splitx.subprocess, 'run') as run:
                self.assertTrue(splitx.ensure_konsole_titlebar())
                run.assert_not_called()

    def test_frame_extents_detect_decorations(self):
        with patch.object(splitx, 'command', return_value='_NET_FRAME_EXTENTS(CARDINAL) = 5, 5, 30, 5'):
            self.assertTrue(splitx.terminal_has_titlebar('0x123'))
        with patch.object(splitx, 'command', return_value='_NET_FRAME_EXTENTS(CARDINAL) = 0, 0, 0, 0'):
            self.assertFalse(splitx.terminal_has_titlebar('0x123'))
        with patch.object(splitx, 'command', return_value='_NET_FRAME_EXTENTS:  not found.'):
            self.assertIsNone(splitx.terminal_has_titlebar('0x123'))


class GeometryTests(unittest.TestCase):
    def test_default_side(self):
        area = splitx.Rectangle(0, 0, 1600, 900)
        b, t = splitx.default_rectangles(area, splitx.Settings())
        self.assertLess(b.x, t.x)
        self.assertLessEqual(b.x + b.width, t.x)
        self.assertEqual(b.width + t.width, 1600 - 10 - 8)

    def test_preserve_manual_geometries(self):
        area = splitx.Rectangle(0, 0, 1600, 900)
        b = splitx.Window('0x1', 0, 8, 24, 950, 845, 'firefox', 'Navegador')
        t = splitx.Window('0x2', 0, 967, 25, 621, 840, 'konsole', 'Terminal')
        layout = splitx.make_layout(b, t, area)
        br = splitx.restore_rectangle(layout['browser'], area)
        tr = splitx.restore_rectangle(layout['terminal'], area)
        for original, restored in ((b, br), (t, tr)):
            self.assertLessEqual(abs(restored.x - original.x), 1)
            self.assertLessEqual(abs(restored.y - original.y), 1)
            self.assertLessEqual(abs(restored.width - original.width), 1)
            self.assertLessEqual(abs(restored.height - original.height), 1)

    def test_scale_to_new_resolution(self):
        area = splitx.Rectangle(0, 0, 1600, 900)
        b = splitx.Window('0x1', 0, 0, 0, 800, 900, 'firefox', '')
        t = splitx.Window('0x2', 0, 800, 0, 800, 900, 'konsole', '')
        data = splitx.make_layout(b, t, area)
        smaller = splitx.Rectangle(0, 0, 1280, 720)
        br = splitx.restore_rectangle(data['browser'], smaller)
        tr = splitx.restore_rectangle(data['terminal'], smaller)
        self.assertEqual(br.width, 640)
        self.assertEqual(tr.x, 640)

    def test_invalid_saved_layout_is_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'layout.json'
            path.write_text('{bad json', encoding='utf-8')
            with patch.object(splitx, 'LAYOUT_PATH', path):
                self.assertIsNone(splitx.load_layout(splitx.Rectangle(0, 0, 1600, 900)))

    def test_saved_layout_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            area = splitx.Rectangle(0, 0, 1600, 900)
            br = splitx.Window('0x01', 0, 6, 6, 995, 840, 'firefox', '')
            tr = splitx.Window('0x02', 0, 1010, 6, 570, 840, 'konsole', '')
            path = Path(d) / 'layout.json'
            with patch.object(splitx, 'LAYOUT_PATH', path):
                splitx.atomic_json(path, splitx.make_layout(br, tr, area))
                pair = splitx.load_layout(area)
            self.assertIsNotNone(pair)
            self.assertEqual(pair[0].x, 6)
            self.assertEqual(pair[1].width, 570)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)


class FramePlacementTests(unittest.TestCase):
    def test_terminal_frame_stays_visible_when_wmctrl_positions_client(self):
        """Simula KWin: la posición -e es del cliente, no del título."""
        margin = (4, 4, 32, 4)
        target = splitx.Rectangle(1020, 5, 550, 850)
        current = [splitx.Window('0x77', 0, 1020, 5, 400, 400, 'konsole', 'terminal')]
        positions = []
        def fake_command(*args, **kwargs):
            if args[:5] == ('wmctrl', '-i', '-r', '0x77', '-e'):
                x,y,w,h = [int(n) for n in args[5].split(',')[1:]]
                positions.append((x,y,w,h))
                current[0] = splitx.Window('0x77', 0, x, y, w, h, 'konsole', 'terminal')
            return ''
        with patch.object(splitx, 'frame_extents', return_value=margin), \
             patch.object(splitx, 'command', side_effect=fake_command), \
             patch.object(splitx, 'window_list', side_effect=lambda: [current[0]]), \
             patch.object(splitx.time, 'sleep', return_value=None):
            splitx.arrange_window(current[0], target)
            result = splitx.outer_rectangle(current[0])
        self.assertGreaterEqual(len(positions), 2)
        self.assertEqual(result.y, 5)
        self.assertEqual(result.x, 1020)
        self.assertEqual(result.width, 550)
        self.assertEqual(result.height, 850)
        self.assertEqual(positions[1][1] - positions[0][1], 32)

    def test_client_side_decorations_need_no_correction(self):
        target = splitx.Rectangle(5, 5, 1000, 850)
        current = [splitx.Window('0x88', 0, 0, 0, 100, 100, 'firefox', 'browser')]
        moves = []
        def fake_command(*args, **kwargs):
            if args[:5] == ('wmctrl', '-i', '-r', '0x88', '-e'):
                x,y,w,h = [int(n) for n in args[5].split(',')[1:]]
                moves.append((x,y,w,h))
                current[0] = splitx.Window('0x88', 0, x, y, w, h, 'firefox', '')
            return ''
        with patch.object(splitx, 'frame_extents', return_value=(0,0,0,0)), \
             patch.object(splitx, 'command', side_effect=fake_command), \
             patch.object(splitx, 'window_list', side_effect=lambda: [current[0]]), \
             patch.object(splitx.time, 'sleep', return_value=None):
            splitx.arrange_window(current[0], target)
        self.assertEqual(moves, [(5, 5, 1000, 850)])

    def test_saved_layout_includes_titlebar_in_v2(self):
        browser = splitx.Window('0x1', 0, 5, 5, 1000, 800, 'firefox', '')
        terminal = splitx.Window('0x2', 0, 1030, 37, 550, 760, 'konsole', '')
        area = splitx.Rectangle(0,0,1600,900)
        with patch.object(splitx, 'frame_extents', side_effect=[(0,0,0,0), (4,4,32,4)]):
            data = splitx.make_layout(browser, terminal, area)
        self.assertEqual(data['version'], 2)
        self.assertEqual(splitx.restore_rectangle(data['terminal'], area).y, 5)
        self.assertEqual(splitx.restore_rectangle(data['terminal'], area).height, 796)


class WatcherTests(unittest.TestCase):
    def test_watcher_saves_only_after_change_stabilizes(self):
        area = splitx.Rectangle(0, 0, 1600, 900)
        start_b = splitx.Window('0x01', 0, 5, 5, 990, 800, 'firefox', '')
        start_t = splitx.Window('0x02', 0, 1002, 5, 580, 800, 'konsole', '')
        changed_b = splitx.Window('0x01', 0, 5, 5, 1100, 800, 'firefox', '')
        changed_t = splitx.Window('0x02', 0, 1112, 5, 470, 800, 'konsole', '')
        calls = 0
        clock = [0.0]
        writes = []
        def fake_sleep(seconds):
            clock[0] += seconds
        def fake_list():
            nonlocal calls
            calls += 1
            windows = (start_b, start_t) if calls == 1 else (changed_b, changed_t)
            return list(windows)
        token_checks = [0]
        def active(_):
            token_checks[0] += 1
            return token_checks[0] < 9
        with patch.object(splitx, 'window_list', side_effect=fake_list), \
             patch.object(splitx, 'watcher_is_current', side_effect=active), \
             patch.object(splitx, 'read_settings', return_value=splitx.Settings()), \
             patch.object(splitx.time, 'sleep', side_effect=fake_sleep), \
             patch.object(splitx.time, 'monotonic', side_effect=lambda: clock[0]), \
             patch.object(splitx, 'atomic_json', side_effect=lambda p, v: writes.append(v)):
            splitx.watch_layout(start_b.wid, start_t.wid, area, 'abc')
        self.assertEqual(len(writes), 1)
        self.assertEqual(writes[0]['browser'][2], round(1100/1600, 6))

    def test_watcher_exits_if_remember_off(self):
        area = splitx.Rectangle(0, 0, 1600, 900)
        b = splitx.Window('0x1', 0, 0, 0, 800, 720, 'firefox', '')
        t = splitx.Window('0x2', 0, 800, 0, 480, 720, 'konsole', '')
        with patch.object(splitx, 'window_list', return_value=[b, t]), \
             patch.object(splitx, 'watcher_is_current', return_value=True), \
             patch.object(splitx, 'read_settings', return_value=splitx.Settings(remember=False)), \
             patch.object(splitx.time, 'sleep', return_value=None), \
             patch.object(splitx, 'atomic_json') as atomic:
            splitx.watch_layout('0x1','0x2',area,'abc')
            atomic.assert_not_called()


if __name__ == '__main__':
    unittest.main()
