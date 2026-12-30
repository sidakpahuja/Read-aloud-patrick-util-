"""Load a local CMU voice once, without starting a process per word."""
import ctypes as C
import re
import threading

_lock = threading.Lock()
_voices = {}
_lib = None


def speak(text, path, name):
    global _lib
    if name not in ('slt', 'rms'):
        raise ValueError('Unknown Flite voice')
    with _lock:
        if _lib is None:
            lib = C.CDLL('libflite.so.1', mode=C.RTLD_GLOBAL)
            lib.flite_init()
            lib.flite_text_to_wave.argtypes = [C.c_char_p, C.c_void_p]
            lib.flite_text_to_wave.restype = C.c_void_p
            lib.cst_wave_save_riff.argtypes = [C.c_void_p, C.c_char_p]
            lib.delete_wave.argtypes = [C.c_void_p]
            lib.delete_wave.restype = None
            _lib = lib
        if name not in _voices:
            module = C.CDLL(f'libflite_cmu_us_{name}.so.1')
            register = getattr(module, 'register_cmu_us_' + name)
            register.argtypes = [C.c_char_p]
            register.restype = C.c_void_p
            voice = register(None)
            if not voice:
                raise RuntimeError('Cannot initialise voice')
            _voices[name] = module, voice
        clean = text.replace('’', "'").replace('–', '-').replace('—', ', ')
        data = _lib.flite_text_to_wave(clean.encode(), _voices[name][1])
        if not data:
            raise RuntimeError('Voice returned no audio')
        try:
            if _lib.cst_wave_save_riff(data, bytes(path)) < 0:
                raise RuntimeError('Could not save speech')
        finally:
            _lib.delete_wave(data)


def sections(text, limit=80):
    parts = []
    current = []
    for token in text.split():
        current.append(token)
        if len(current) >= limit or (len(current) >= limit//2 and re.search(r'[.!?]$', token)):
            parts.append(' '.join(current))
            current = []
    if current:
        parts.append(' '.join(current))
    return [part for part in parts if any(c.isalnum() for c in part)]
