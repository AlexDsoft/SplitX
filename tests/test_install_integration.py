"""El instalador es repetible y nunca modifica la configuración del panel KDE."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class InstallerIntegrationTests(unittest.TestCase):
    def test_running_twice_keeps_panel_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            home = base / 'home'
            fakebin = base / 'bin'
            module_dir = base / 'modules'
            (home / '.config').mkdir(parents=True)
            (home / 'Desktop').mkdir()
            fakebin.mkdir()
            (module_dir / 'PyQt5').mkdir(parents=True)
            (module_dir / 'PyQt5' / '__init__.py').write_text('# test stub\n')
            panel = home / '.config/plasma-org.kde.plasma.desktop-appletsrc'
            panel.write_text('[OriginalPanel]\nlaunchers=firefox,splitx\n')
            sentinel = base / 'qdbus-was-used'
            # Simula la actualización desde 1.2.2, que instalaba scripts
            # automáticos de anclaje en el panel.
            previous_app = home / '.local/share/splitx'
            previous_app.mkdir(parents=True)
            (previous_app / 'anclar_plasma.sh').write_text('# antiguo\n')
            (previous_app / 'anclar_plasma.js').write_text('// antiguo\n')
            for app in ('wmctrl', 'xprop', 'xrandr', 'kbuildsycoca5', 'update-desktop-database'):
                stub = fakebin / app
                stub.write_text('#!/bin/sh\nexit 0\n')
                stub.chmod(0o755)
            stub = fakebin / 'qdbus'
            stub.write_text('#!/bin/sh\ntouch "$SPLITX_SENTINEL"\n')
            stub.chmod(0o755)
            env = dict(os.environ, HOME=str(home),
                       PATH=str(fakebin) + os.pathsep + os.environ['PATH'],
                       PYTHONPATH=str(module_dir),
                       XDG_CURRENT_DESKTOP='KDE', DBUS_SESSION_BUS_ADDRESS='fake',
                       SPLITX_SENTINEL=str(sentinel))
            for _ in range(2):
                result = subprocess.run(['bash', str(ROOT / 'instalar.sh')], cwd=ROOT,
                                        env=env, text=True, capture_output=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stdout + '\n' + result.stderr)
                self.assertEqual(panel.read_text(), '[OriginalPanel]\nlaunchers=firefox,splitx\n')
                self.assertFalse(sentinel.exists())
                self.assertFalse((home / '.config/plasma-org.kde.plasma.desktop-appletsrc.splitx.bak').exists())
                self.assertTrue((home / '.local/share/applications/splitx.desktop').exists())
                self.assertTrue((home / '.local/share/applications/splitx-config.desktop').exists())
                self.assertFalse((home / '.local/share/splitx/anclar_plasma.sh').exists())


if __name__ == '__main__':
    unittest.main()
