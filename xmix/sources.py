"""Canlı kaynaklar (kamera / capture kartı, ekran ve pencere yakalama) ve video renk düzeltmesi.

Bir kaynak (ör. kamera) aynı anda hem önizlemede hem yayında görünebilir; cihaz bir kez açılır ve
kareler tüm görüntülere dağıtılır (LiveSource). Renk düzeltmesi açık olan katmanlar kareleri
arka planda (ayrı iş parçacığında) Pillow ile işler (FxWorker).
"""
from __future__ import annotations

import threading
import weakref

import sys

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtGui import QGuiApplication, QImage
from PySide6.QtMultimedia import (QAudioInput, QAudioOutput, QCamera,
                                  QMediaCaptureSession, QMediaDevices, QScreenCapture,
                                  QVideoFrame, QVideoSink, QWindowCapture)

from .i18n import tr
from .model import MediaItem


# ------------------------------------------------------------------ cihaz listeleri
def cameras() -> list[tuple[str, str]]:
    """(kimlik, ad) listesi: kameralar ve capture kartları."""
    out = []
    for d in QMediaDevices.videoInputs():
        out.append((bytes(d.id()).decode(errors="replace"), d.description()))
    return out


def audio_inputs() -> list[tuple[str, str]]:
    return [(bytes(d.id()).decode(errors="replace"), d.description()) for d in QMediaDevices.audioInputs()]


def screens() -> list[str]:
    return [s.name() for s in QGuiApplication.screens()]


def windows() -> list[str]:
    try:
        return [w.description() for w in QWindowCapture.capturableWindows() if w.description().strip()]
    except Exception:
        return []


def _find_camera(dev_id: str):
    devs = QMediaDevices.videoInputs()
    for d in devs:
        if bytes(d.id()).decode(errors="replace") == dev_id:
            return d
    for d in devs:  # kimlik değişmişse adından bul
        if d.description() == dev_id:
            return d
    return None


def _best_format(dev):
    """1080p'yi aşmayan en yüksek çözünürlük, mümkünse 25+ fps."""
    best, score = None, None
    for f in dev.videoFormats():
        r = f.resolution()
        if r.width() > 1920 or r.height() > 1080:
            continue
        fps = f.maxFrameRate()
        s = (fps >= 24, r.width() * r.height(), fps)
        if score is None or s > score:
            best, score = f, s
    return best


# ------------------------------------------------------------------ renk düzeltme
class FxWorker(QObject):
    """En son gelen kareyi ayrı iş parçacığında işler; meşgulse eski kareler atlanır."""

    done = Signal(QImage)

    def __init__(self, item: MediaItem, max_w: int = 1920):
        super().__init__()
        self.item = item
        self.max_w = max_w
        self._pending: QImage | None = None
        self._cv = threading.Condition()
        self._alive = True
        self._t = threading.Thread(target=self._run, daemon=True)
        self._t.start()

    def push(self, img: QImage):
        with self._cv:
            self._pending = img
            self._cv.notify()

    def stop(self):
        with self._cv:
            self._alive = False
            self._cv.notify()

    def _run(self):
        from . import imageproc
        while True:
            with self._cv:
                while self._alive and self._pending is None:
                    self._cv.wait()
                if not self._alive:
                    return
                img, self._pending = self._pending, None
            try:
                out = imageproc.adjust_qimage(img, self.item.edits, self.max_w)
            except Exception:
                out = img
            if self._alive:
                self.done.emit(out)


# ------------------------------------------------------------------ canlı kaynak
class LiveSource(QObject):
    """Bir kamera/ekran/pencere yakalama oturumu; kareleri abone katmanlara dağıtır."""

    error = Signal(str)

    def __init__(self, item: MediaItem):
        super().__init__()
        self.item = item
        self.key = source_key(item)
        self.session = QMediaCaptureSession(self)
        self.sink = QVideoSink(self)
        self.session.setVideoSink(self.sink)
        self.sink.videoFrameChanged.connect(self._frame)
        self.camera = None
        self.capture = None
        self.audio_in = None
        self.audio_out = None
        self._subs: list = []           # weakref(Layer)
        self._stop_timer = QTimer(self, singleShot=True, interval=3000)
        self._stop_timer.timeout.connect(self._stop_if_unused)
        # Ekran/pencere yakalama: Qt'nin yakalayıcısı görüntü vermezse (ör. iki ekran kartlı dizüstüler)
        # yedek yönteme (ekran görüntüsü alarak, saniyede ~20 kare) geçilir.
        self._good_frames = 0
        self._frames_seen = 0
        self._fallback = None
        self._watchdog = QTimer(self, singleShot=True, interval=2500)
        self._watchdog.timeout.connect(self._check_capture)
        self.ok = self._open()

    def _open(self) -> bool:
        it = self.item
        if it.kind == "camera":
            dev = _find_camera(it.device)
            if dev is None:
                self.error_text = tr("Kamera bulunamadı: {name}").format(name=it.device or "-")
                return False
            self.camera = QCamera(dev, self)
            fmt = _best_format(dev)
            if fmt is not None:
                self.camera.setCameraFormat(fmt)
            self.camera.errorOccurred.connect(lambda *_: self.error.emit(self.camera.errorString()))
            self.session.setCamera(self.camera)
            if it.audio_device:
                for d in QMediaDevices.audioInputs():
                    if bytes(d.id()).decode(errors="replace") == it.audio_device or d.description() == it.audio_device:
                        self.audio_in = QAudioInput(d, self)
                        self.audio_out = QAudioOutput(self)
                        self.session.setAudioInput(self.audio_in)
                        self.session.setAudioOutput(self.audio_out)
                        break
            self.apply_audio()
            self.camera.start()
            return True
        if it.source == "window":
            target = None
            for w in QWindowCapture.capturableWindows():
                if w.description() == it.device:
                    target = w
                    break
            if target is None:
                for w in QWindowCapture.capturableWindows():
                    if it.device and it.device.lower() in w.description().lower():
                        target = w
                        break
            if target is None:
                if sys.platform == "win32" and _grab_window(it.device) is not None:
                    # Qt listesinde yok ama Windows'ta bulunabiliyor: doğrudan yedek yöntemle yakala
                    self._target_screen = None
                    self._use_fallback()
                    return True
                self.error_text = tr("Pencere bulunamadı: {name}").format(name=it.device or "-")
                return False
            self.capture = QWindowCapture(self)
            self.capture.setWindow(target)
            self.session.setWindowCapture(self.capture)
        else:
            scr = None
            for s in QGuiApplication.screens():
                if s.name() == it.device:
                    scr = s
            scr = scr or QGuiApplication.primaryScreen()
            self.capture = QScreenCapture(self)
            self.capture.setScreen(scr)
            self.session.setScreenCapture(self.capture)
        self.capture.errorOccurred.connect(lambda *_: self._use_fallback())
        self._target_window = target if it.source == "window" else None
        self._target_screen = None if it.source == "window" else scr
        self.capture.start()
        self._watchdog.start()
        return True

    # --- yedek yakalama ------------------------------------------------
    def _check_capture(self):
        if self._fallback is None and self._good_frames == 0:
            self._use_fallback()

    def _use_fallback(self):
        if self._fallback is not None or self.item.kind != "screen":
            return
        try:
            if self.capture:
                self.capture.stop()
        except Exception:
            pass
        self._fallback = QTimer(self, interval=50)
        self._fallback.timeout.connect(self._grab)
        self._fallback.start()

    def _grab(self):
        if not self._layers():
            return
        img = None
        if self.item.source == "window":
            img = _grab_window(self.item.device)
        else:
            scr = self._target_screen or QGuiApplication.primaryScreen()
            # screen.grabWindow(0) bütün ekranı alır (sanal masaüstü koordinatlarıyla)
            g = scr.geometry()
            img = scr.grabWindow(0, 0, 0, g.width(), g.height()).toImage()
        if img is None or img.isNull():
            return
        frame = QVideoFrame(img.convertToFormat(QImage.Format_RGB32))
        self._frame(frame)

    # --- abonelik
    def subscribe(self, layer):
        self._subs = [r for r in self._subs if r() is not None and r() is not layer]
        self._subs.append(weakref.ref(layer))
        self._stop_timer.stop()
        self.apply_audio()
        f = self.sink.videoFrame()
        if f.isValid():
            layer.push_frame(f)

    def unsubscribe(self, layer):
        self._subs = [r for r in self._subs if r() is not None and r() is not layer]
        self.apply_audio()
        if not self._subs:
            self._stop_timer.start()

    def _layers(self):
        return [r() for r in self._subs if r() is not None]

    def _frame(self, frame):
        if self._fallback is None and self.capture is not None and self._good_frames == 0:
            # Bazı sistemlerde Qt yakalayıcısı simsiyah kare verir: gerçek görüntü gelene kadar say
            self._frames_seen += 1
            try:
                small = frame.toImage().scaled(32, 18)
                if any(small.pixel(x, y) & 0xFFFFFF for x in range(0, 32, 3) for y in range(0, 18, 3)):
                    self._good_frames += 1
            except Exception:
                self._good_frames += 1
        for lay in self._layers():
            lay.push_frame(frame)

    def apply_audio(self):
        """Ses yalnızca kaynak yayındayken (program motorunda) duyulur."""
        if self.audio_out is None:
            return
        live = [lay for lay in self._layers() if lay.engine.audio_enabled]
        it = self.item
        e = live[0].engine if live else None
        muted = (not live) or it.muted or (e is not None and e.master_muted)
        self.audio_out.setMuted(muted)
        vol = max(0, min(100, it.volume)) / 100.0 * ((e.master_volume if e else 100) / 100.0)
        self.audio_out.setVolume(vol)

    def _stop_if_unused(self):
        if not self._layers():
            close_source(self)

    def close(self):
        self._watchdog.stop()
        if self._fallback is not None:
            self._fallback.stop()
        try:
            if self.camera:
                self.camera.stop()
            if self.capture:
                self.capture.stop()
        except Exception:
            pass
        self.deleteLater()


def _grab_window(title: str) -> QImage | None:
    """Pencereyi başlığına göre bulup görüntüsünü al (Windows: PrintWindow, üstü kapalı olsa da çalışır)."""
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        from ctypes import wintypes
        u, g = ctypes.windll.user32, ctypes.windll.gdi32
        found = []

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def enum(hwnd, _):
            if u.IsWindowVisible(hwnd):
                n = u.GetWindowTextLengthW(hwnd)
                if n:
                    buf = ctypes.create_unicode_buffer(n + 1)
                    u.GetWindowTextW(hwnd, buf, n + 1)
                    if buf.value == title or (title and title.lower() in buf.value.lower()):
                        found.append(hwnd)
                        return False
            return True
        u.EnumWindows(enum, 0)
        if not found:
            return None
        hwnd = found[0]
        r = wintypes.RECT()
        u.GetClientRect(hwnd, ctypes.byref(r))
        w, h = r.right - r.left, r.bottom - r.top
        if w < 2 or h < 2 or u.IsIconic(hwnd):
            return None
        hdc = u.GetDC(hwnd)
        mdc = g.CreateCompatibleDC(hdc)
        bmp = g.CreateCompatibleBitmap(hdc, w, h)
        old = g.SelectObject(mdc, bmp)
        # PW_CLIENTONLY | PW_RENDERFULLCONTENT: tarayıcı gibi GPU ile çizilen pencereler de alınır
        u.PrintWindow(hwnd, mdc, 1 | 2)

        class BIH(ctypes.Structure):
            _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                        ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                        ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                        ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                        ("biClrImportant", wintypes.DWORD)]
        bih = BIH(ctypes.sizeof(BIH), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
        buf = ctypes.create_string_buffer(w * h * 4)
        g.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bih), 0)
        g.SelectObject(mdc, old)
        g.DeleteObject(bmp)
        g.DeleteDC(mdc)
        u.ReleaseDC(hwnd, hdc)
        return QImage(buf.raw, w, h, w * 4, QImage.Format_RGB32).copy()
    except Exception:
        return None


_sources: dict[str, LiveSource] = {}


def source_key(item: MediaItem) -> str:
    return f"{item.kind}|{item.source}|{item.device}|{item.audio_device}"


def get_source(item: MediaItem) -> LiveSource:
    """Aynı cihaz için tek oturum. Ayarlar değiştiyse yenisi açılır."""
    key = source_key(item)
    src = _sources.get(key)
    if src is not None and not src.ok:
        close_source(src)
        src = None
    if src is None:
        src = LiveSource(item)
        _sources[key] = src
    src.item = item
    return src


def close_source(src: LiveSource):
    for k, v in list(_sources.items()):
        if v is src:
            del _sources[k]
    src.close()


def close_all():
    for src in list(_sources.values()):
        close_source(src)
