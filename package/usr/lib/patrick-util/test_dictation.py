from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import wave

import dictation as d


class TestDictation(unittest.TestCase):
    def test_tokens(self):
        words = d.tokenize('• India is great. "Visit!"\nMore words?')
        self.assertEqual([w.text for w in words], ["India", "is", "great", "Visit", "More", "words"])
        self.assertEqual([w.sentence_end for w in words], [False, False, True, True, False, True])

    def test_speed_independent_and_exact_gap(self):
        rate = 100
        clip = b"\xff\x01" * 10
        plan = d.Plan(d.tokenize("one two. three"), {word: clip for word in ("one", "two", "three")}, rate)
        with tempfile.TemporaryDirectory() as root:
            slow_path = Path(root) / "slow.wav"
            slow = d.render(plan, slow_path, 1)
            self.assertEqual(slow.starts, [0, 1.1, 3.2])
            self.assertAlmostEqual(slow.duration, 3.3)
            with wave.open(str(slow_path), "rb") as reader:
                samples = reader.readframes(reader.getnframes())
            self.assertEqual(samples[:20], clip)
            self.assertEqual(samples[20:220], bytes(200))
            self.assertEqual(samples[220:240], clip)
            self.assertEqual(samples[240:640], bytes(400))
            self.assertEqual(samples[640:], clip)
            fast = d.render(plan, Path(root) / "fast.wav", .25)
            self.assertEqual(fast.starts, [0, .35, 1.7])
            self.assertEqual(slow.word_at(1.5), 1)
            self.assertEqual(fast.start_at(slow.word_at(1.5)), .35)

    def test_unique_clip_cache(self):
        generated = []
        def fake(word, path, voice):
            generated.append(word)
            with wave.open(str(path), "wb") as f:
                f.setparams((1, 2, 1000, 0, "NONE", "not compressed"))
                f.writeframes(bytes(200) + b"\x00\x10" * 100 + bytes(200))
        with tempfile.TemporaryDirectory() as root:
            with patch.object(d.core, "synthesize", side_effect=fake):
                plan = d.prepare("one two one.", "en-gb", root)
            self.assertEqual(generated, ["one", "two"])
            self.assertEqual(len(plan.clips["one"]), 300)
            self.assertFalse((Path(root) / "word.wav").exists())

    def test_cancelled_render_cleanup(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "cancel.wav"
            plan = d.Plan(d.tokenize("one two"), {"one": b"\x00\x10", "two": b"\x00\x10"}, 100)
            with self.assertRaises(d.Cancelled):
                d.render(plan, path, 1, lambda: True)
            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()

class PhraseTests(unittest.TestCase):
    def test_punctuation(self):
        self.assertEqual(d.phrases('On the trail, listen carefully. Then stop!'),
                         [d.Word('On the trail,',False),d.Word('listen carefully.',True),d.Word('Then stop!',True)])

    def test_limit(self):
        self.assertEqual([len(w.text.split()) for w in d.phrases('hello '*13)], [5,5,3])
