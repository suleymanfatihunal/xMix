"""Çıkış motoru: sahne, katmanlar, geçişler ve tam ekran çıkış penceresi."""
from __future__ import annotations

import os
import sys

from PySide6.QtCore import (QEvent, QObject, QTimer, QEasingCurve, QRectF, QSizeF, Qt, QUrl,
                            QVariantAnimation, Signal)
from PySide6.QtGui import QBrush, QColor, QImage, QPainter, QPixmap
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QGraphicsVideoItem
from PySide6.QtWidgets import (QGraphicsPixmapItem, QGraphicsRectItem,
                               QGraphicsScene, QGraphicsView, QFrame)

from . import audio, docs, imageproc
from .i18n import tr
from .model import MediaItem


class Layer(QGraphicsRectItem):
    """Ekrandaki tek bir içerik (görsel, video veya düz renk)."""

    def __init__(self, engine: "OutputEngine", item: MediaItem | None, start_pos: int = 0):
        super().__init__()
        self._start_pos = start_pos
        self.engine = engine
        self.item = item
        self.player: QMediaPlayer | None = None
        self.audio: QAudioOutput | None = None
        self.child = None
        self.setPen(Qt.NoPen)
        self.setFlag(QGraphicsRectItem.ItemClipsChildrenToShape, True)
        W, H = engine.width, engine.height
        self.setRect(0, 0, W, H)
        self.setTransformOriginPoint(W / 2, H / 2)
        if item is None:
            self.setBrush(QColor("black"))
        elif item.kind == "color":
            self.setBrush(QColor(item.color))
        elif item.kind == "image":
            self.setBrush(QColor("black"))
            self.child = QGraphicsPixmapItem(self)
            self.child.setTransformationMode(Qt.SmoothTransformation)
            self._image = imageproc.render(item.path, item.edits)
        elif item.kind == "audio":
            # Ses: yalnızca kapak resmi gösterilir (ses arka plan müzik kanalında çalar)
            self.setBrush(QColor("black"))
            self.child = QGraphicsPixmapItem(self)
            self.child.setTransformationMode(Qt.SmoothTransformation)
            self._image = audio.cover_store().get(item.path) or QImage()
        elif item.kind == "document":
            self.setBrush(QColor("black"))
            self.child = QGraphicsPixmapItem(self)
            self.child.setTransformationMode(Qt.SmoothTransformation)
            self._image = None
        elif item.kind == "video":
            self.setBrush(QColor("black"))
            self.child = QGraphicsVideoItem(self)
            self.player = QMediaPlayer()
            self.audio = QAudioOutput()
            self.player.setAudioOutput(self.audio)
            self.apply_audio()
            self.player.setVideoOutput(self.child)
            self.player.setLoops(QMediaPlayer.Infinite if item.loop else 1)
            self.player.setSource(QUrl.fromLocalFile(os.path.abspath(item.path)))
            self.player.mediaStatusChanged.connect(self._on_status)
            self.player.errorOccurred.connect(self._on_error)
        self.relayout()

    # --- yerleşim -------------------------------------------------------
    def relayout(self):
        W, H = self.engine.width, self.engine.height
        self.setRect(0, 0, W, H)
        self.setTransformOriginPoint(W / 2, H / 2)
        if self.item is None or self.child is None:
            return
        fit = self.item.fit
        if self.item.kind == "document":
            # sayfayı hedef çözünürlükte çiz (keskin görüntü)
            if fit == "cover":
                img = docs.render_page(self.item.path, self.item.page, int(W * 3), int(H * 3))
            else:
                img = docs.render_page(self.item.path, self.item.page, int(W), int(H))
            self._image = img
        if self.item.kind in ("image", "document", "audio"):
            img = self._image
            if img is None or img.isNull():
                self.child.setPixmap(QPixmap())
                return
            if img.isNull():
                return
            mode = {"contain": Qt.KeepAspectRatio, "cover": Qt.KeepAspectRatioByExpanding,
                    "stretch": Qt.IgnoreAspectRatio}.get(fit, Qt.KeepAspectRatio)
            pm = QPixmap.fromImage(img).scaled(int(W), int(H), mode, Qt.SmoothTransformation)
            self.child.setPixmap(pm)
            self.child.setPos((W - pm.width()) / 2, (H - pm.height()) / 2)
        else:
            mode = {"contain": Qt.KeepAspectRatio, "cover": Qt.KeepAspectRatioByExpanding,
                    "stretch": Qt.IgnoreAspectRatio}.get(fit, Qt.KeepAspectRatio)
            self.child.setAspectRatioMode(mode)
            self.child.setSize(QSizeF(W, H))
            self.child.setPos(0, 0)

    # --- video ----------------------------------------------------------
    def apply_audio(self):
        if not self.audio or not self.item:
            return
        e = self.engine
        muted = (not e.audio_enabled) or e.master_muted or self.item.muted
        self.audio.setMuted(muted)
        self.audio.setVolume(max(0, min(100, self.item.volume)) / 100.0 * e.master_volume / 100.0)

    def start(self):
        if self.player:
            self.player.play()

    def _on_status(self, status):
        if status == QMediaPlayer.LoadedMedia and self._start_pos > 0:
            self.player.setPosition(self._start_pos)
            self._start_pos = 0
        if status == QMediaPlayer.EndOfMedia and self.engine.current is self:
            self.engine.itemFinished.emit()

    def _on_error(self, *_):
        if self.player:
            self.engine.error.emit(tr("Video oynatılamadı: {err}").format(err=self.player.errorString()))

    def dispose(self):
        if self.player:
            try:
                self.player.mediaStatusChanged.disconnect(self._on_status)
            except Exception:
                pass
            self.player.stop()
            self.player.setVideoOutput(None)
            self.player.deleteLater()
            self.audio.deleteLater()
            self.player = None
        if self.scene():
            self.scene().removeItem(self)


class OutputEngine(QObject):
    """Program çıkışını yöneten sahne. Aynı sahne hem önizleme hem tam ekran pencerede gösterilir."""

    itemFinished = Signal()          # video bitti
    changed = Signal(object)         # yayındaki öğe değişti (MediaItem | None)
    error = Signal(str)

    def __init__(self, width=1920, height=1080, parent=None, audio_enabled=True):
        super().__init__(parent)
        self.audio_enabled = audio_enabled
        self.master_volume = 100
        self.master_muted = False
        self.width, self.height = width, height
        self.scene = QGraphicsScene(0, 0, width, height, self)
        self.scene.setBackgroundBrush(QColor("black"))
        self.current: Layer | None = None
        self._old: Layer | None = None
        self._z = 0
        self._anim = QVariantAnimation(self)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.InOutQuad)
        self._anim.valueChanged.connect(self._step)
        self._anim.finished.connect(self._finish)
        self._kind = "cut"

    # --- dışa açık API --------------------------------------------------
    def set_resolution(self, w: int, h: int):
        if (w, h) == (self.width, self.height) or w < 16 or h < 16:
            return
        self._complete_now()
        self.width, self.height = w, h
        self.scene.setSceneRect(0, 0, w, h)
        if self.current:
            self.current.relayout()

    def show(self, item: MediaItem | None, transition: str | None = None, ms: int | None = None,
             start_pos: int = 0):
        self._complete_now()
        layer = Layer(self, item, start_pos)
        self._z += 1
        layer.setZValue(self._z)
        self.scene.addItem(layer)
        self._old, self.current = self.current, layer
        self._kind = transition or (item.transition if item else "fade")
        dur = ms if ms is not None else (item.transition_ms if item else 600)
        layer.start()
        self.changed.emit(item)
        if self._kind == "cut" or dur <= 0 or self._old is None:
            self._step(1.0)
            self._finish()
        else:
            self._step(0.0)
            self._anim.setDuration(int(dur))
            self._anim.start()

    def black(self, ms: int = 600):
        self.show(None, "fade" if ms > 0 else "cut", ms)

    def toggle_pause(self):
        if self.current and self.current.player:
            p = self.current.player
            p.pause() if p.playbackState() == QMediaPlayer.PlayingState else p.play()

    def restart(self):
        if self.current and self.current.player:
            self.current.player.setPosition(0)
            self.current.player.play()

    @property
    def player(self) -> QMediaPlayer | None:
        return self.current.player if self.current else None

    @property
    def item(self) -> MediaItem | None:
        return self.current.item if self.current else None

    def apply_audio(self):
        for lay in (self.current, self._old):
            if lay is not None:
                lay.apply_audio()

    def refresh_current(self):
        """Düzenleme / sayfa değişimi sonrası yeniden çiz."""
        if self.current and self.current.item and self.current.item.kind == "document":
            self.current.relayout()
        elif self.current and self.current.item and self.current.item.kind == "image":
            self.current._image = imageproc.render(self.current.item.path, self.current.item.edits)
            self.current.relayout()
        elif self.current and self.current.item and self.current.item.kind == "color":
            self.current.setBrush(QColor(self.current.item.color))

    # --- geçiş animasyonu -----------------------------------------------
    def _complete_now(self):
        if self._anim.state() == QVariantAnimation.Running:
            self._anim.stop()
            self._step(1.0)
            self._finish()

    def _step(self, p):
        p = float(p)
        new, old = self.current, self._old
        if new is None:
            return
        W, H = self.width, self.height
        k = self._kind
        new.setOpacity(1.0); new.setPos(0, 0); new.setScale(1.0); new.setRect(0, 0, W, H)
        if old is not None:
            old.setOpacity(1.0); old.setPos(0, 0); old.setScale(1.0)
        if k == "fade":
            new.setOpacity(p)
        elif k == "fade_black":
            if old is not None:
                old.setOpacity(max(0.0, 1 - 2 * p))
            new.setOpacity(max(0.0, 2 * p - 1))
        elif k == "slide_left":
            new.setPos(W * (1 - p), 0)
            if old is not None:
                old.setPos(-W * p, 0)
        elif k == "slide_right":
            new.setPos(-W * (1 - p), 0)
            if old is not None:
                old.setPos(W * p, 0)
        elif k == "slide_up":
            new.setPos(0, H * (1 - p))
            if old is not None:
                old.setPos(0, -H * p)
        elif k == "zoom":
            new.setOpacity(p)
            new.setScale(1.25 - 0.25 * p)
        elif k == "wipe":
            new.setRect(0, 0, max(0.5, W * p), H)
        # yeniden yerleşim gerekirse (wipe sonrası tam genişlik)
        if k == "wipe" and p >= 1.0:
            new.setRect(0, 0, W, H)

    def _finish(self):
        if self.current:
            self.current.setOpacity(1.0)
            self.current.setPos(0, 0)
            self.current.setScale(1.0)
            self.current.setRect(0, 0, self.width, self.height)
        if self._old is not None:
            self._old.dispose()
            self._old = None


class SceneView(QGraphicsView):
    """Sahneyi en-boy oranını koruyarak gösteren görünüm (önizleme veya çıkış)."""

    escapePressed = Signal()

    def __init__(self, engine: OutputEngine, parent=None, use_gl=False):
        super().__init__(engine.scene, parent)
        self.engine = engine
        if use_gl and not os.environ.get("XMIX_NO_GL"):
            try:
                from PySide6.QtOpenGLWidgets import QOpenGLWidget
                self.setViewport(QOpenGLWidget())
            except Exception:
                pass
        self.setFrameShape(QFrame.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setBackgroundBrush(QBrush(QColor("black")))
        self.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        self.setViewportUpdateMode(QGraphicsView.FullViewportUpdate)
        self.setInteractive(False)
        engine.scene.sceneRectChanged.connect(lambda *_: self._fit())

    def _fit(self):
        self.fitInView(QRectF(self.engine.scene.sceneRect()), Qt.KeepAspectRatio)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._fit()

    def showEvent(self, e):
        super().showEvent(e)
        self._fit()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.escapePressed.emit()
        else:
            super().keyPressEvent(e)


class OutputWindow(SceneView):
    """Seçilen monitörde çerçevesiz, her zaman üstte duran tam ekran çıkış.

    - Görev çubuğunda / Alt+Tab'da görünmez (araç penceresi), odak almaz;
      böylece kontrol penceresine geçerken titremez.
    - Win+D veya küçültme olursa sessizce geri gelir.
    """

    def __init__(self, engine: OutputEngine):
        super().__init__(engine, None, use_gl=True)
        self.setWindowTitle(tr("xMix - Çıkış"))
        self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
                            | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setCursor(Qt.BlankCursor)
        self.setStyleSheet("background:black;")
        self._wanted = False
        self._guard = QTimer(self, interval=250)
        self._guard.timeout.connect(self._keep_on_top)

    def show_on(self, screen):
        self._wanted = True
        self.hide()
        self.setScreen(screen)
        self.setGeometry(screen.geometry())
        self.showFullScreen()
        self._guard.start()

    def stop(self):
        self._wanted = False
        self._guard.stop()
        self.hide()

    def changeEvent(self, e):
        super().changeEvent(e)
        if e.type() == QEvent.WindowStateChange and self._wanted and (self.windowState() & Qt.WindowMinimized):
            QTimer.singleShot(0, self._restore)

    def _restore(self):
        if not self._wanted:
            return
        if sys.platform == "win32" and self._win_restore():
            return
        self.setWindowState(Qt.WindowFullScreen)
        self.show()

    def _keep_on_top(self):
        if not self._wanted:
            return
        if sys.platform == "win32":
            self._win_restore()
        elif not self.isVisible() or self.isMinimized():
            self._restore()

    def _win_restore(self) -> bool:
        """Yalnızca gerçekten gerekiyorsa müdahale eder (gereksiz yeniden çizim/titreme olmasın)."""
        try:
            import ctypes
            u = ctypes.windll.user32
            hwnd = int(self.winId())
            if u.IsIconic(hwnd) or not u.IsWindowVisible(hwnd):
                u.ShowWindow(hwnd, 4)  # SW_SHOWNOACTIVATE
            ex = u.GetWindowLongW(hwnd, -20)  # GWL_EXSTYLE
            covered = False
            # Görev çubuğu (veya başka bir pencere) çıkışın üstüne çıktı mı? Alt/üst kenar ve ortadan bak.
            from ctypes import wintypes
            u.WindowFromPoint.argtypes = [wintypes.POINT]
            u.WindowFromPoint.restype = wintypes.HWND
            u.GetAncestor.argtypes = [wintypes.HWND, ctypes.c_uint]
            u.GetAncestor.restype = wintypes.HWND
            r = wintypes.RECT()
            if u.GetWindowRect(hwnd, ctypes.byref(r)):
                cx = (r.left + r.right) // 2
                for y in (r.bottom - 3, r.top + 3, (r.top + r.bottom) // 2):
                    h = u.WindowFromPoint(wintypes.POINT(cx, y))
                    if h and (u.GetAncestor(h, 2) or 0) != hwnd:  # GA_ROOT
                        covered = True
                        break
            if covered or not ex & 0x8:  # üstü kapalı veya WS_EX_TOPMOST yok
                # HWND_TOPMOST, SWP_NOMOVE|SWP_NOSIZE|SWP_NOACTIVATE
                u.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x0002 | 0x0001 | 0x0010)
            return True
        except Exception:
            return False
