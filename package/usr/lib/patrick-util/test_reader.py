import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import wave
from types import SimpleNamespace

import reader_core as reader


class TestReader(unittest.TestCase):
    def test_text_utf8(self):
        with tempfile.TemporaryDirectory() as root:
            p = Path(root) / "notes.txt"
            p.write_text("Hello, Patrick.\nSecond line.", encoding="utf-8-sig")
            self.assertEqual(reader.extract(p), "Hello, Patrick.\nSecond line.")

    def test_pdf_text_and_scans(self):
        with tempfile.TemporaryDirectory() as root:
            p = Path(root) / "notes.pdf"
            p.touch()
            with patch.object(reader.subprocess, "run", return_value=SimpleNamespace(
                    returncode=0, stdout=b"Study\nnotes\n\nAnother paragraph.", stderr=b"")):
                self.assertEqual(reader.extract(p), "Study notes\n\nAnother paragraph.")
            with patch.object(reader.subprocess, "run", return_value=SimpleNamespace(
                    returncode=0, stdout=b"\n", stderr=b"")):
                with self.assertRaisesRegex(ValueError, "scanned"):
                    reader.extract(p)

    def test_validation(self):
        with self.assertRaises(ValueError):
            reader.checked_text("  ")
        with self.assertRaises(ValueError):
            reader.checked_text("x" * (reader.MAX_TEXT + 1))
        self.assertEqual(reader.clamp_speed(0.05), .25)
        self.assertEqual(reader.clamp_speed(3), 2)
        self.assertEqual(reader.clamp_position(-2, 12), 0)
        self.assertEqual(reader.clamp_position(15, 12), 12)
        self.assertEqual(reader.format_time(3675), "1:01:15")

    def test_generation_wav(self):
        with tempfile.TemporaryDirectory() as root:
            p = Path(root) / "speech.wav"
            def fake_run(args, input, **kwargs):
                self.assertEqual(input, b"hello")
                self.assertIn("--stdin", args)
                self.assertEqual(args[args.index("-v") + 1], "en-gb")
                with wave.open(str(p), "wb") as wav:
                    wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
                    wav.writeframes(b"\x00\x00" * 32000)
                return SimpleNamespace(returncode=0, stderr=b"")
            with patch.object(reader.subprocess, "run", side_effect=fake_run):
                self.assertEqual(reader.synthesize("hello", p), 2.0)

    def test_ipc_request_and_seek(self):
        import io
        from unittest.mock import MagicMock
        cmds = []
        fake = MagicMock()
        fake.__enter__.return_value = fake
        def send(data):
            req = json.loads(data)
            cmds.append(req["command"])
            fake.makefile.return_value = io.BytesIO(
                b'{"event":"property-change"}\n' +
                json.dumps({"request_id": req["request_id"], "error": "success", "data": 17.5}).encode() + b"\n")
        fake.sendall.side_effect = send
        player = reader.MPV.__new__(reader.MPV)
        player.socket_path = "/private/mpv.sock"
        player.request_id = 0
        with patch.object(reader.socket, "socket", return_value=fake):
            self.assertEqual(player.get("time-pos"), 17.5)
            player.seek(-5)
            player.set("speed", .65)
        self.assertEqual(cmds, [["get_property", "time-pos"], ["seek", -5.0, "relative+exact"], ["set_property", "speed", .65]])


if __name__ == "__main__":
    unittest.main()
