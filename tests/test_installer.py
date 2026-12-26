"""Regresión: el instalador jamás debe editar el panel de Plasma."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
INSTALL = (ROOT / 'instalar.sh').read_text(encoding='utf-8')


class InstallerSafetyTests(unittest.TestCase):
    def test_no_automatic_panel_manipulation(self):
        self.assertNotIn('bash "$APP_DIR/anclar_plasma.sh"', INSTALL)
        self.assertNotIn('org.kde.plasmashell', INSTALL)
        self.assertNotIn('qdbus', INSTALL)
        self.assertNotIn('plasma-org.kde.plasma.desktop-appletsrc', INSTALL)

    def test_no_panel_scripts_shipped(self):
        self.assertFalse((ROOT / 'anclar_plasma.sh').exists())
        self.assertFalse((ROOT / 'anclar_plasma.js').exists())

    def test_installer_preserves_settings(self):
        self.assertIn('if [[ ! -f "$CONFIG_DIR/config.ini" ]]', INSTALL)
        self.assertNotIn('rm -rf -- "$CONFIG_DIR"', INSTALL)

    def test_launcher_is_created_for_menu(self):
        self.assertIn('LAUNCHER="$APPLICATIONS/splitx.desktop"', INSTALL)

    def test_removal_is_limited_to_legacy_files(self):
        self.assertIn('rm -f -- "$APP_DIR/anclar_plasma.sh" "$APP_DIR/anclar_plasma.js"', INSTALL)


if __name__ == '__main__':
    unittest.main()
