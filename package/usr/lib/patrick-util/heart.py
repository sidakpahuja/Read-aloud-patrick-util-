"""Local Kokoro worker. Keep the model loaded across dictation phrases."""
import json, subprocess, sys, threading, wave
from pathlib import Path

ROOT = Path.home()/'.local/share/patrick-util/kokoro'
PYTHON = ROOT/'venv/bin/python'
MODEL = ROOT/'kokoro-v1.0.onnx'
VOICES = ROOT/'voices-v1.0.bin'
lock = threading.Lock()
worker = None


def installed():
    return all(p.is_file() for p in (PYTHON, MODEL, VOICES, ROOT/'ready'))


def speak(text, path):
    global worker
    if not installed():
        raise RuntimeError("Run patrick-install-heart in Terminal first, then reopen Patrick.")
    with lock:
        if worker is None or worker.poll() is not None:
            worker = subprocess.Popen([str(PYTHON), '-I', '-u', __file__],
                                      stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        worker.stdin.write(json.dumps([text, str(path)])+'\n')
        worker.stdin.flush()
        line = worker.stdout.readline()
        if not line:
            raise RuntimeError("Heart stopped. Run patrick-install-heart to check your installation.")
        error = json.loads(line)
        if error:
            raise RuntimeError(error)


def render(engine, text, path):
    import numpy as np
    samples, rate = engine.create(text, voice='af_heart', speed=1., lang='en-us')
    pcm = np.asarray(samples).reshape(-1)
    if not pcm.size or not np.isfinite(pcm).all():
        raise ValueError('Invalid Heart audio')
    pcm = np.clip(pcm, -1., 1.).copy()
    n = min(len(pcm)//2, int(rate*.005))
    if n:
        fade = np.linspace(0, 1, n)
        pcm[:n] *= fade
        pcm[-n:] *= fade[::-1]
    with wave.open(str(path), 'wb') as out:
        out.setparams((1, 2, int(rate), 0, 'NONE', 'not compressed'))
        out.writeframes((pcm * 32000).astype('<i2').tobytes())


if __name__ == '__main__':
    output = sys.stdout
    sys.stdout = sys.stderr
    from kokoro_onnx import Kokoro
    engine = Kokoro(str(MODEL), str(VOICES))
    if len(sys.argv) > 1:
        render(engine, 'Patrick is ready to read.', sys.argv[1])
    else:
        for line in sys.stdin:
            try:
                render(engine, *json.loads(line))
                error = None
            except Exception as exc:
                error = str(exc)
            print(json.dumps(error), file=output, flush=True)
