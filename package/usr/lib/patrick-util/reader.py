"""Patrick Reader - native GTK document narration."""
from pathlib import Path
import shutil
import tempfile
import threading
import time

from gi.repository import Gtk as G, GLib, Gdk, Pango
import reader_core as core
import dictation
from speech import sections


class ReaderPage:
    def __init__(self, panel, box, add, label):
        self.panel, self.add, self.label = panel, add, label
        self.player = None
        self.temp = None
        self.generation = 0
        self.duration = 0.0
        self.position = 0.0
        self.paused = True
        self.ready = False
        self.start_deadline = 0
        self.busy = False
        self.closed = False
        self.timer = 0
        self.delay_timer = 0
        self.plan = None
        self.track = None
        self.resume_index = 0
        self.resume_paused = False
        self.cancel_event = threading.Event()
        self.active_mode = "listen"
        panel.nav.append("reader", "Read aloud")
        self.root = box(True, 7)
        panel.stack.add_named(self.root, "reader")
        add(self.root, label("Read aloud", "hero"))
        self.parts = []
        self.part = 0
        self.offset = 0
        self.marker = None

        row = add(self.root, box(False, 8))
        self.open_button = self.button(row, "Open PDF / text", self.open_file)
        self.button(row, "Paste text", self.paste)
        self.button(row, "Clear", self.clear)
        self.source = add(row, label("No file selected", "hint"), True)
        self.source.set_ellipsize(Pango.EllipsizeMode.END)

        scroll = add(self.root, G.ScrolledWindow(), True)
        scroll.set_policy(G.PolicyType.NEVER, G.PolicyType.AUTOMATIC)
        scroll.set_min_content_height(105)
        self.view = G.TextView(wrap_mode=G.WrapMode.WORD_CHAR)
        self.view.set_left_margin(14)
        self.view.set_right_margin(14)
        self.view.set_top_margin(12)
        self.view.set_bottom_margin(12)
        self.buf = self.view.get_buffer()
        self.buf.connect("changed", self.edited)
        scroll.add(self.view)

        nav = add(self.root, box(False, 8))
        self.prev = self.button(nav, "‹ Previous", lambda: self.move(-1))
        self.section = add(nav, label("Section 1", "status"), True)
        self.next = self.button(nav, "Next ›", lambda: self.move(1))
        settings = add(self.root, box(False, 10))
        settings.set_name("row")
        add(settings, label("Voice", "hint"))
        self.voice = G.ComboBoxText()
        for key, name in core.VOICES.items():
            self.voice.append(key, name)
        self.voice.set_active_id("heart" if core.heart.installed() else "slt")
        self.voice.connect("changed", self.edited)
        add(settings, self.voice)
        self.mode = G.ComboBoxText()
        self.mode.append("listen", "Listening mode")
        self.mode.append("phrase", "Phrase mode")
        self.mode.append("write", "Writing mode")
        self.mode.set_active_id("listen")
        add(settings, self.mode)
        self.mode.connect("changed", self.mode_changed)
        self.rates = G.Stack()
        self.rates.set_hhomogeneous(False)
        add(self.root, self.rates)
        listening = box(False, 10)
        self.rates.add_named(listening, "listen")
        add(listening, label("Playback speed", "hint"))
        self.speed = G.Scale.new_with_range(G.Orientation.HORIZONTAL, .25, 2.0, .05)
        self.speed.set_value(1.0)
        self.speed.set_digits(2)
        self.speed.set_draw_value(False)
        self.speed.connect("value-changed", self.speed_changed)
        add(listening, self.speed, True)
        self.rate = add(listening, label("1.00×", "status"))
        self.button(listening, "1×", lambda: self.speed.set_value(1.0))

        writing = box(True, 6)
        self.rates.add_named(writing, "write")
        row = add(writing, box(False, 10))
        add(row, label("Pause after speech", "hint"))
        self.delay = G.Scale.new_with_range(G.Orientation.HORIZONTAL, .25, 5.0, .25)
        self.delay.set_value(1.0)
        self.delay.set_digits(2)
        self.delay.set_draw_value(False)
        add(row, self.delay, True)
        self.gap_label = add(row, label("1.00 sec", "status"))
        self.delay.connect("value-changed", self.delay_changed)
        self.button(row, "1 sec", lambda: self.delay.set_value(1.0))
        add(writing, label("Phrase mode groups up to 5 words. Sentence endings add 1 second.", "hint"))
        self.rates.set_visible_child_name("listen")
        self.rates.connect("map", lambda w: w.set_visible_child_name("listen" if self.active_mode == "listen" else "write"))

        self.timeline = G.Scale.new_with_range(G.Orientation.HORIZONTAL, 0, 1, .1)
        self.timeline.set_draw_value(False)
        self.timeline.connect("change-value", self.scrub)
        self.timeline.set_sensitive(False)
        add(self.root, self.timeline)
        times = add(self.root, box(False, 8))
        self.elapsed = add(times, label("00:00", "hint"))
        add(times, label("", "hint"), True)
        self.total = add(times, label("00:00", "hint"))

        transport = add(self.root, box(False, 8))
        self.back = self.button(transport, "⟲  5 sec", lambda: self.jump(-5))
        self.play = self.button(transport, "▶  Listen", self.toggle, primary=True, fill=True)
        self.forward = self.button(transport, "5 sec  ⟳", lambda: self.jump(5))
        self.stop_button = self.button(transport, "■  Stop", self.stop)
        self.word_position = add(self.root, label("", "tiletitle"))
        self.status = add(self.root, label("Ready. Ctrl+Space plays/pauses; Ctrl+Left/Right skips 5 seconds.", "status"))
        self.root.connect("destroy", self.shutdown)
        panel.connect("key-press-event", self.keys)
        self.refresh()
        self.timer = GLib.timeout_add(250, self.tick)

    def button(self, parent, title, action, primary=False, fill=False):
        b = self.add(parent, G.Button(label=title), fill)
        if primary:
            b.set_name("primary")
        b.connect("clicked", lambda *_: self.action(action))
        return b

    def action(self, callback):
        try:
            callback()
        except Exception as exc:
            self.status.set_text(str(exc))

    def text(self):
        return self.buf.get_text(self.buf.get_start_iter(), self.buf.get_end_iter(), True)

    def invalidate(self):
        self.generation += 1
        self.cancel_event.set()
        if self.delay_timer:
            GLib.source_remove(self.delay_timer)
            self.delay_timer = 0
        self.release()
        self.plan = self.track = None
        self.busy = False
        self.position = self.duration = 0

    def edited(self, *_):
        self.invalidate()
        self.parts = sections(self.text())
        self.part = self.offset = 0
        self.status.set_text("Ctrl+Space to play or pause   •   Ctrl+← / → to skip 5 seconds")
        self.refresh()

    def move(self, delta, offset=0):
        target = self.part + delta
        if not 0 <= target < len(self.parts):
            return
        play = self.ready and not self.paused
        active = self.ready or self.busy
        self.invalidate()
        self.part = target
        self.offset = offset
        self.refresh()
        if active:
            self.begin_generation(paused=not play)

    def mode_changed(self, *_):
        self.active_mode = self.mode.get_active_id()
        self.rates.set_visible_child_name("listen" if self.active_mode == "listen" else "write")
        self.edited()

    def delay_changed(self, *_):
        delay = dictation.clamp_delay(self.delay.get_value())
        self.gap_label.set_text(f"{delay:.2f} sec")
        # Debounce a slider drag; the current word is preserved across rebuilding.
        if self.delay_timer:
            GLib.source_remove(self.delay_timer)
        self.delay_timer = GLib.timeout_add(400, self.apply_delay)

    def apply_delay(self):
        self.delay_timer = 0
        if self.closed or self.active_mode == "listen" or self.busy or not (self.player and self.ready and self.track):
            return False
        if abs(self.track.delay - self.delay.get_value()) < .001:
            return False
        try:
            actual = self.player.get("time-pos")
            pos = self.position if actual is None else actual
            index = self.track.word_at(pos)
            paused = self.paused or pos >= self.duration - .1
            self.begin_generation(index, paused, reuse=True)
        except Exception as exc:
            self.status.set_text(str(exc))
        return False

    def paste(self):
        clip = G.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        text = clip.wait_for_text()
        if text:
            self.buf.set_text(text)
            self.source.set_text("Pasted text")

    def clear(self):
        self.buf.set_text("")
        self.source.set_text("No file selected")

    def open_file(self):
        chooser = G.FileChooserDialog(
            title="Open document", transient_for=self.panel, action=G.FileChooserAction.OPEN)
        chooser.add_buttons("Cancel", G.ResponseType.CANCEL, "Open", G.ResponseType.OK)
        f = G.FileFilter()
        f.set_name("PDF and text documents")
        for ext in ("pdf", "PDF", "txt", "TXT", "md", "MD", "text", "TEXT"):
            f.add_pattern("*." + ext)
        chooser.add_filter(f)
        path = chooser.get_filename() if chooser.run() == G.ResponseType.OK else None
        chooser.destroy()
        if not path:
            return
        self.invalidate()
        token = self.generation
        self.busy = True
        self.status.set_text("Extracting document text…")
        self.refresh()
        def worker():
            try:
                text = core.extract(path)
                GLib.idle_add(self.loaded, token, path, text, None)
            except Exception as exc:
                GLib.idle_add(self.loaded, token, path, None, str(exc))
        threading.Thread(target=worker, daemon=True).start()

    def loaded(self, token, path, text, error):
        if self.closed or token != self.generation:
            return False
        self.busy = False
        if error:
            self.status.set_text(error)
            self.refresh()
        else:
            self.buf.set_text(text)
            self.source.set_text(Path(path).name)
            self.source.set_tooltip_text(path)
        return False

    def toggle(self):
        if self.busy:
            return
        if self.player and self.ready:
            if self.position >= self.duration - .15:
                self.player.seek(0, "absolute")
                self.position = 0
                self.paused = True
            self.player.set("pause", not self.paused)
            self.paused = not self.paused
            self.refresh()
            return
        if self.player:
            return
        self.begin_generation()

    def begin_generation(self, index=0, paused=False, reuse=False):
        if not self.parts:
            raise ValueError("Open a file or paste some text first.")
        text = core.checked_text(self.parts[self.part])
        for program in ("espeak-ng", "mpv"):
            if not shutil.which(program):
                raise RuntimeError("Missing " + program + ". Install package dependencies using apt.")
        voice = self.voice.get_active_id()
        mode = self.active_mode
        gap = self.delay.get_value()
        plan = self.plan if reuse else None
        self.cancel_event.set()
        cancel = threading.Event()
        self.cancel_event = cancel
        self.generation += 1
        token = self.generation
        self.release()
        self.track = None
        self.busy = True
        self.resume_index, self.resume_paused = index, paused
        self.status.set_text("Updating word spacing…" if reuse else "Generating speech locally…")
        self.refresh()
        def progress(done, total):
            GLib.idle_add(self.generation_progress, token, done, total)
        def worker():
            temp = tempfile.TemporaryDirectory(prefix="patrick-reader-")
            try:
                audio = Path(temp.name) / "speech.wav"
                built_plan, track = plan, None
                if mode != "listen":
                    if built_plan is None:
                        built_plan = dictation.prepare(text, voice, temp.name, cancel.is_set, progress, phrase=mode == "phrase")
                    track = dictation.render(built_plan, audio, gap, cancel.is_set)
                    duration = track.duration
                else:
                    duration = core.synthesize(text, audio, voice)
                if cancel.is_set():
                    temp.cleanup()
                    return
                GLib.idle_add(self.generated, token, temp, duration, built_plan, track, None)
            except dictation.Cancelled:
                temp.cleanup()
            except Exception as exc:
                temp.cleanup()
                if not cancel.is_set():
                    GLib.idle_add(self.generated, token, None, 0, None, None, str(exc))
        threading.Thread(target=worker, daemon=True).start()

    def generation_progress(self, token, done, total):
        if not self.closed and token == self.generation:
            self.status.set_text(f"Preparing pronunciation: {done}/{total} clips…")
        return False

    def generated(self, token, temp, duration, plan, track, error):
        if self.closed or token != self.generation:
            if temp:
                temp.cleanup()
            return False
        self.busy = False
        if error:
            self.status.set_text(error)
            self.refresh()
            return False
        self.plan, self.track = plan, track
        self.temp = temp
        self.duration = duration
        self.position = track.start_at(self.resume_index) if track else 0
        if self.offset:
            self.position = core.clamp_position(self.offset if self.offset > 0 else duration + self.offset, duration)
            self.offset = 0
        # If the slider moved while synthesis was underway, reuse the word clips
        # to render at the latest pace before starting playback.
        if track and abs(track.delay - self.delay.get_value()) > .001:
            self.begin_generation(self.resume_index, self.resume_paused, reuse=True)
            return False
        try:
            speed = 1.0 if track else self.speed.get_value()
            self.player = core.MPV(Path(temp.name) / "speech.wav", Path(temp.name) / "mpv.sock", speed)
            self.start_deadline = time.monotonic() + 10
            self.status.set_text("Opening audio…")
        except Exception as exc:
            self.release()
            self.status.set_text(str(exc))
        self.refresh()
        return False

    def speed_changed(self, *_):
        speed = core.clamp_speed(self.speed.get_value())
        self.rate.set_text(f"{speed:.2f}×")
        if self.player and self.ready and self.active_mode == "listen":
            self.action(lambda: self.player.set("speed", speed))

    def jump(self, seconds):
        if self.player and self.ready:
            actual = self.player.get("time-pos")
            wanted = (self.position if actual is None else actual) + seconds
            if wanted < 0 and self.part:
                return self.move(-1, wanted)
            if wanted >= self.duration and self.part+1 < len(self.parts):
                return self.move(1, wanted-self.duration)
            target = core.clamp_position(wanted, self.duration)
            self.player.seek(target, "absolute")
            self.position = target
            self.timeline.set_value(target)
            self.refresh()

    def scrub(self, _widget, _scroll, value):
        if self.player and self.ready:
            target = core.clamp_position(value, self.duration)
            def task():
                self.player.seek(target, "absolute")
                self.position = target
                self.timeline.set_value(target)
                self.refresh()
            self.action(task)
        return True

    def stop(self):
        self.invalidate()
        self.status.set_text("Stopped. Your text is still here.")
        self.refresh()

    def release(self):
        if self.player:
            try:
                self.player.close()
            except (OSError, RuntimeError):
                pass
            self.player = None
        if self.temp:
            self.temp.cleanup()
            self.temp = None
        self.paused = True
        self.ready = False

    def tick(self):
        if self.closed:
            return False
        if not self.player:
            return True
        if self.player.process.poll() is not None:
            self.release()
            self.status.set_text("Audio player stopped unexpectedly. Check mpv and your sound output.")
            self.refresh()
            return True
        try:
            if not self.ready:
                if self.player.get("duration") is None:
                    raise core.MPVError("Loading")
                self.player.set("speed", 1.0 if self.track else self.speed.get_value())
                if self.position > 0:
                    self.player.seek(self.position, "absolute")
                self.player.set("pause", self.resume_paused)
                self.ready = True
                self.paused = self.resume_paused
                self.status.set_text("Ctrl+Space to play or pause   •   Ctrl+← / → to skip 5 seconds")
                self.refresh()
                if self.track and abs(self.track.delay - self.delay.get_value()) > .001:
                    self.apply_delay()
            else:
                try:
                    pos = self.player.get("time-pos")
                except core.MPVError:
                    pos = None
                if pos is not None:
                    self.position = core.clamp_position(pos, self.duration)
                self.paused = bool(self.player.get("pause"))
                if self.player.get("eof-reached"):
                    if self.part+1 < len(self.parts):
                        self.paused = False
                        self.move(1)
                        return True
                    self.position = self.duration
                    self.paused = True
                self.refresh()
        except core.MPVError:
            if not self.ready and time.monotonic() > self.start_deadline:
                self.release()
                self.status.set_text("Could not initialise audio. Check your audio output and mpv installation.")
                self.refresh()
        return True

    def refresh(self):
        self.section.set_text(f"Section {self.part+1} of {len(self.parts)}" if self.parts else "Paste text or open a document")
        self.prev.set_sensitive(self.part > 0)
        self.next.set_sensitive(self.part+1 < len(self.parts))
        active = bool(self.player and self.ready)
        self.play.set_label("Preparing…" if self.busy or (self.player and not self.ready) else (
            "⏸  Pause" if active and not self.paused else "▶  Resume" if active else "▶  Dictate" if self.active_mode != "listen" else "▶  Listen"))
        self.play.set_sensitive(bool(self.parts) and not self.busy and (not self.player or active))
        for b in (self.back, self.forward, self.timeline):
            b.set_sensitive(active)
        self.stop_button.set_sensitive(self.busy or bool(self.player))
        self.timeline.set_range(0, max(1, self.duration))
        self.timeline.set_value(self.position)
        self.elapsed.set_text(core.format_time(self.position))
        self.total.set_text(core.format_time(self.duration))
        if self.track and self.plan:
            index = self.track.word_at(self.position)
            unit = "Phrase" if self.active_mode == "phrase" else "Word"
            word = self.plan.words[index].text
            self.word_position.set_text(f"{unit} {index+1}/{len(self.plan.words)}  •  {word}")
        else:
            self.word_position.set_text("")

    def keys(self, _window, event):
        if self.panel.nav.get_active_id() != "reader" or not (event.state & Gdk.ModifierType.CONTROL_MASK):
            return False
        commands = {Gdk.KEY_space: self.toggle, Gdk.KEY_Left: lambda: self.jump(-5),
                    Gdk.KEY_Right: lambda: self.jump(5)}
        if event.keyval not in commands:
            return False
        self.action(commands[event.keyval])
        return True

    def shutdown(self, *_):
        self.closed = True
        self.invalidate()
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0
        self.release()
