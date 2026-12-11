"""Ses dosyaları: kapak resmi okuma ve arka plan müzik kanalı."""
from __future__ import annotations

import os

from PySide6.QtCore import QObject, QTimer, QUrl, Signal
from PySide6.QtGui import QImage
from PySide6.QtMultimedia import QAudioOutput, QMediaMetaData, QMediaPlayer

AUDIO_EXT = {".mp3", ".wav", ".flac", ".m4a", ".aac", ".ogg", ".oga", ".opus", ".wma", ".aiff", ".aif"}


class CoverStore(QObject):
    """Ses dosyalarının gömülü kapak resmini arka planda okur (tek tek, sırayla)."""

    ready = Signal(str)

    def __init__(self):
        super().__init__()
        self.covers: dict[str, QImage | None] = {}
        self.durations: dict[str, int] = {}
        self._queue: list[str] = []
        self._player: QMediaPlayer | None = None
        self._current: str | None = None
        self._timeout = QTimer(self, singleShot=True, interval=6000)
        self._timeout.timeout.connect(lambda: self._done(None))

    def get(self, path: str) -> QImage | None:
        img = self.covers.get(path)
        return img if img is not None and not img.isNull() else None

    def request(self, path: str):
        if path in self.covers or path in self._queue or path == self._current or not os.path.exists(path):
            return
        self._queue.append(path)
        if self._current is None:
            QTimer.singleShot(0, self._next)

    def _next(self):
        if self._current is not None or not self._queue:
            return
        self._current = self._queue.pop(0)
        if self._player is None:
            self._player = QMediaPlayer(self)
            self._player.mediaStatusChanged.connect(self._status)
        self._timeout.start()
        self._player.setSource(QUrl.fromLocalFile(os.path.abspath(self._current)))

    def _status(self, st):
        if self._current is None:
            return
        if st in (QMediaPlayer.LoadedMedia, QMediaPlayer.BufferedMedia):
            md = self._player.metaData()
            img = md.value(QMediaMetaData.CoverArtImage)
            if not isinstance(img, QImage) or img.isNull():
                img = md.value(QMediaMetaData.ThumbnailImage)
            self.durations[self._current] = self._player.duration()
            self._done(img if isinstance(img, QImage) and not img.isNull() else None)
        elif st == QMediaPlayer.InvalidMedia:
            self._done(None)

    def _done(self, img):
        self._timeout.stop()
        path, self._current = self._current, None
        if path is None:
            return
        self.covers[path] = img.copy() if img is not None else None
        if self._player:
            self._player.setSource(QUrl())
        self.ready.emit(path)
        QTimer.singleShot(0, self._next)


_store: CoverStore | None = None


def cover_store() -> CoverStore:
    """Tek ortak kapak deposu (QApplication oluştuktan sonra çağrılmalı)."""
    global _store
    if _store is None:
        _store = CoverStore()
    return _store


class MusicPlayer(QObject):
    """Arka plan müzik kanalı: yayındaki görüntüden bağımsız çalar."""

    finished = Signal(str)       # çalan öğenin id'si
    changed = Signal()

    def __init__(self):
        super().__init__()
        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.player.setAudioOutput(self.audio)
        self.item = None
        self.volume = 100       # müzik kanalı ses seviyesi
        self.muted = False       # müzik kanalı sessiz (yayındaki video sesinden bağımsız)
        self.player.mediaStatusChanged.connect(self._status)

    def play(self, item):
        self.item = item
        self.player.stop()
        self.player.setLoops(QMediaPlayer.Infinite if item.loop else 1)
        self.player.setSource(QUrl.fromLocalFile(os.path.abspath(item.path)))
        self.apply_audio()
        self.player.play()
        self.changed.emit()

    def stop(self):
        self.player.stop()
        self.player.setSource(QUrl())
        self.item = None
        self.changed.emit()

    def toggle_pause(self):
        if not self.item:
            return
        if self.player.playbackState() == QMediaPlayer.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def set_loop(self, on):
        self.player.setLoops(QMediaPlayer.Infinite if on else 1)

    def apply_audio(self):
        it = self.item
        muted = self.muted or (it.muted if it else False)
        vol = (it.volume if it else 100) / 100.0 * self.volume / 100.0
        self.audio.setMuted(muted)
        self.audio.setVolume(vol)

    def _status(self, st):
        if st == QMediaPlayer.EndOfMedia and self.item is not None:
            iid = self.item.id
            self.finished.emit(iid)
