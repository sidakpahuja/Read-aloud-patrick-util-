import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import discovery


class SteamDiscovery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        env = patch.dict(os.environ, {"HOME": tmp.name, "XDG_DATA_HOME": ""})
        env.start()
        self.addCleanup(env.stop)

    def install(self, root, appid):
        apps = root / "steamapps"
        game = apps / "common" / "My Game"
        game.mkdir(parents=True)
        (apps / f"appmanifest_{appid}.acf").write_text(
            f'"AppState"\n{{\n"appid" "{appid}"\n"installdir" "My Game"\n}}')
        return game

    def test_packages(self):
        self.assertEqual(discovery.games(), {})
        roots = [".local/share/Steam", ".var/app/com.valvesoftware.Steam/.local/share/Steam",
                 "snap/steam/common/.local/share/Steam"]
        expected = {str(i): self.install(self.home / root, str(i)) for i, root in enumerate(roots)}
        self.assertEqual(discovery.games(), expected)

    def test_multiple_libraries(self):
        steam = self.home / ".steam/steam/steamapps"
        steam.mkdir(parents=True)
        external = self.home / "Big disk"
        old = self.home / "Older"
        (steam / "libraryfolders.vdf").write_text(
            f'"libraryfolders" {{ "1" {{ "path" "{external}" }} "2" "{old}" }}')
        expected = {"123": self.install(external, "123"), "99": self.install(old, "99")}
        prefix = external / "steamapps/compatdata/123/pfx"
        prefix.mkdir(parents=True)
        (self.home / ".steam/root").symlink_to(steam.parent)
        self.assertEqual(discovery.games(), expected)
        self.assertEqual(discovery.prefixes("123"), [prefix])
        self.assertEqual(discovery.prefixes("../123"), [])

    def test_stale_and_invalid(self):
        game = self.install(self.home / ".local/share/Steam", "123")
        game.rmdir()
        directory = game.parent.parent
        (directory / "appmanifest_1.acf").write_text('"installdir" ".."')
        (directory / "appmanifest_2.acf").write_text('"installdir" "/"')
        self.assertEqual(discovery.games(), {})
