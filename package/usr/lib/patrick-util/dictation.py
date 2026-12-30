"""Word-paced, offline dictation: unmodified speech separated by PCM silence."""
from array import array
from bisect import bisect_right
from dataclasses import dataclass
from pathlib import Path
import re
import shutil
import sys
import wave
import reader_core as core

MAX_WORDS = 12_000
MAX_WAV_BYTES = 1_500_000_000
SENTENCE_PAUSE = 1.0


@dataclass(frozen=True)
class Word:
    text: str
    sentence_end: bool


def tokenize(text):
    words = []
    for match in re.finditer(r"\S+", core.checked_text(text)):
        raw = match.group()
        spoken = raw.strip(".,!?;:()[]{}\"“”‘’«»")
        if not any(c.isalnum() for c in spoken):
            continue
        sentence = bool(re.search(r"[.!?][\"'”’\)\]]*$", raw))
        words.append(Word(spoken, sentence))
        if len(words) > MAX_WORDS:
            raise ValueError("For Writing mode, choose a section of 12,000 words or fewer.")
    if not words:
        raise ValueError("There are no words to dictate.")
    return words


def clamp_delay(value):
    return max(.25, min(5., float(value)))


def trim_silence(pcm, rate):
    """Remove the synthesizer's padding without changing the word's cadence."""
    samples = array("h")
    samples.frombytes(pcm)
    if sys.byteorder != "little":
        samples.byteswap()
    # A small 25ms margin protects quiet consonants and natural attack/release.
    threshold = 90
    first = next((i for i, s in enumerate(samples) if abs(s) >= threshold), None)
    if first is None:
        return pcm
    last = next(i for i in range(len(samples)-1, -1, -1) if abs(samples[i]) >= threshold)
    margin = int(rate * .025)
    return pcm[2*max(0, first-margin):2*min(len(samples), last+margin+1)]


@dataclass
class Plan:
    words: list
    clips: dict
    rate: int


@dataclass
class Track:
    starts: list
    duration: float
    delay: float

    def word_at(self, position):
        return max(0, min(len(self.starts)-1, bisect_right(self.starts, position)-1))

    def start_at(self, index):
        return self.starts[max(0, min(len(self.starts)-1, index))]


class Cancelled(Exception):
    pass


def prepare(text, voice, temporary, cancelled=lambda: False, progress=lambda *_: None, phrase=False):
    """Cache a naturally pronounced PCM clip once per unique token."""
    words = phrases(text) if phrase else tokenize(text)
    unique = list(dict.fromkeys(word.text for word in words))
    clips = {}
    rate = None
    sample_path = Path(temporary) / "word.wav"
    try:
        for index, word in enumerate(unique):
            if cancelled():
                raise Cancelled()
            core.synthesize(word, sample_path, voice)
            with wave.open(str(sample_path), "rb") as f:
                if f.getnchannels() != 1 or f.getsampwidth() != 2 or f.getcomptype() != "NONE":
                    raise RuntimeError("Speech engine returned an unsupported audio format.")
                if rate is None:
                    rate = f.getframerate()
                if rate != f.getframerate():
                    raise RuntimeError("Unexpected speech sample rate change.")
                raw = f.readframes(f.getnframes())
            clips[word] = trim_silence(raw, rate)
            if index % 20 == 0 or index == len(unique)-1:
                progress(index + 1, len(unique))
    finally:
        sample_path.unlink(missing_ok=True)
    return Plan(words, clips, rate)


def render(plan, path, delay, cancelled=lambda: False):
    """Assemble a single seekable WAV; silence is exact, speech frames are untouched."""
    delay = clamp_delay(delay)
    rate = plan.rate
    gap = round(delay * rate)
    extra = round(SENTENCE_PAUSE * rate)
    total_frames = sum(len(plan.clips[word.text])//2 +
                       (gap + (extra if word.sentence_end else 0) if i+1 < len(plan.words) else 0)
                       for i, word in enumerate(plan.words))
    size = total_frames * 2 + 44
    if size > MAX_WAV_BYTES or size + 10_000_000 > shutil.disk_usage(Path(path).parent).free:
        raise ValueError("Not enough space for this paced audio. Use a shorter section or a smaller word gap.")
    silence = bytes((gap+extra)*2)
    starts = []
    cursor = 0
    try:
        with wave.open(str(path), "wb") as out:
            out.setparams((1, 2, rate, 0, "NONE", "not compressed"))
            for i, word in enumerate(plan.words):
                if cancelled():
                    raise Cancelled()
                starts.append(cursor/rate)
                clip = plan.clips[word.text]
                out.writeframesraw(clip)
                cursor += len(clip)//2
                if i+1 < len(plan.words):
                    n = gap + (extra if word.sentence_end else 0)
                    out.writeframesraw(silence[:n*2])
                    cursor += n
    except BaseException:
        Path(path).unlink(missing_ok=True)
        raise
    return Track(starts, cursor/rate, delay)


def phrases(text):
    groups, pending = [], []
    for token in core.checked_text(text).split():
        if not any(ch.isalnum() for ch in token):
            continue
        pending.append(token)
        end = token.rstrip('”’"\')]').endswith(('.', '!', '?'))
        if end or len(pending) >= 5 or (len(pending) >= 3 and token.endswith((',', ';', ':'))):
            groups.append(Word(' '.join(pending), end))
            pending = []
    if pending:
        groups.append(Word(' '.join(pending), False))
    if not groups:
        raise ValueError('No readable phrases')
    return groups
