"""Offline text-to-speech helpers and mpv's local JSON IPC."""
from pathlib import Path
import json
import math
import re
import socket
import subprocess
import wave

MAX_TEXT = 250_000
MAX_FILE = 100 * 1024 * 1024
import heart
VOICES = {"heart": "Heart · Kokoro", "slt": "Clara · US", "rms": "Miles · US", "en-gb": "English (UK)", "en-us": "English (US)", "en": "English (default)"}


def checked_text(text):
    if not text.strip():
        raise ValueError("There is no readable text. Paste some text or open a text-based PDF.")
    if len(text) > MAX_TEXT:
        raise ValueError("This document is too long for one session. Select a smaller section (up to 250,000 characters).")
    return text


def extract(path):
    path = Path(path)
    if path.stat().st_size > MAX_FILE:
        raise ValueError("Choose a file smaller than 100 MB.")
    if path.suffix.lower() == ".pdf":
        result = subprocess.run(
            ["pdftotext", "-enc", "UTF-8", "-nopgbrk", str(path.resolve()), "-"],
            capture_output=True, timeout=90, check=False,
        )
        if result.returncode:
            raise ValueError("Could not read PDF: " + result.stderr.decode("utf-8", "replace").strip()[:400])
        text = result.stdout.decode("utf-8", "replace")
        if not text.strip():
            raise ValueError("This PDF has no selectable text. For scanned pages, run OCR first or paste the text.")
        # Repair ordinary PDF line wraps, keeping paragraph breaks.
        text = re.sub(r"(?<=\w)-\r?\n(?=\w)", "", text)
        text = re.sub(r"(?<!\n)\n(?!\n)", " ", text)
        text = re.sub(r"[ \t]+", " ", text)
    elif path.suffix.lower() in (".txt", ".md", ".text"):
        text = path.read_text(encoding="utf-8-sig")
    else:
        raise ValueError("Open a PDF, TXT or Markdown file.")
    return checked_text(text.strip())


def synthesize(text, path, voice="en-gb"):
    if voice not in VOICES:
        raise ValueError("Unknown speech voice.")
    text = checked_text(text)
    if voice == "heart":
        heart.speak(text, path)
    elif voice in ("slt", "rms"):
        from speech import speak
        speak(text, Path(path), voice)
    else:
        result = subprocess.run(
            ["espeak-ng", "-v", voice, "-s", "155", "-w", str(path), "--stdin"],
            input=text.encode("utf-8"), capture_output=True, timeout=180, check=False,
        )
        if result.returncode:
            raise RuntimeError("Speech generation failed: " + result.stderr.decode("utf-8", "replace")[:400])
    with wave.open(str(path), "rb") as wav:
        if wav.getnframes() <= 0 or wav.getframerate() <= 0:
            raise RuntimeError("Speech engine returned empty audio.")
        return wav.getnframes() / wav.getframerate()


def clamp_speed(value):
    return max(0.25, min(2.0, float(value)))


def clamp_position(value, duration):
    return max(0.0, min(max(0.0, float(duration)), float(value)))


def format_time(seconds):
    seconds = max(0, int(seconds)) if math.isfinite(seconds) else 0
    minutes, sec = divmod(seconds, 60)
    hours, minute = divmod(minutes, 60)
    return f"{hours}:{minute:02d}:{sec:02d}" if hours else f"{minute:02d}:{sec:02d}"


class MPVError(RuntimeError):
    pass


class MPV:
    """Own a private mpv subprocess and bounded, request-ID matched local IPC."""
    def __init__(self, wav_path, socket_path, speed):
        self.socket_path = str(socket_path)
        self.request_id = 0
        self.process = subprocess.Popen([
            "mpv", "--no-config", "--no-terminal", "--no-video", "--audio-display=no",
            "--keep-open=yes", "--pause=yes", "--audio-pitch-correction=yes",
            "--input-default-bindings=no", "--input-ipc-server=" + self.socket_path,
            "--speed=" + str(clamp_speed(speed)), "--", str(wav_path),
        ], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def command(self, *command):
        # New connection per request: no stale reply from an earlier seek.
        self.request_id += 1
        rid = self.request_id
        payload = {"command": list(command), "request_id": rid}
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
                sock.settimeout(0.2)
                sock.connect(self.socket_path)
                sock.sendall(json.dumps(payload).encode() + b"\n")
                with sock.makefile("rb") as stream:
                    for _ in range(64):
                        line = stream.readline(65536)
                        if not line:
                            break
                        reply = json.loads(line)
                        if reply.get("request_id") != rid:
                            continue
                        if reply.get("error") != "success":
                            raise MPVError(str(reply.get("error", "unknown error")))
                        return reply.get("data")
        except (OSError, ValueError) as exc:
            raise MPVError(str(exc)) from exc
        raise MPVError("No reply from audio player.")

    def get(self, key):
        return self.command("get_property", key)

    def set(self, key, val):
        return self.command("set_property", key, val)

    def seek(self, seconds, mode="relative"):
        return self.command("seek", float(seconds), mode + "+exact")

    def close(self):
        # Never signal arbitrary processes; this handle owns only our mpv.
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=0.4)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=1)
