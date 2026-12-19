"""Çıkış motoru: sahne, katmanlar, geçişler ve tam ekran çıkış penceresi."""
from __future__ import annotations

import os
import sys

from PySide6.QtCore import (QEvent, QObject, QPointF, QTimer, QEasingCurve, QRectF, QSizeF, Qt, QUrl,
                            QVariantAnimation, Signal)
from PySide6.QtGui import QBrush, QColor, QImage, QPainter, QPixmap
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer, QVideoSink
from PySide6.QtMultimediaWidgets import QGraphicsVideoItem
from PySide6.QtWidgets import (QGraphicsPixmapItem, QGraphicsRectItem,
                               QGraphicsScene, QGraphicsView, QFrame)

from . import audio, docs, imageproc, sources, titles
from .i18n import tr
from .model import LIVE_KINDS, MediaItem


def _message_image(W, H, text) -> QImage:
    img = QImage(max(16, int(W)), max(16, int(H)), QImage.Format_ARGB32_Premultiplied)
    img.fill(QColor(20, 20, 24))
    p = QPainter(img)
    f = p.font(); f.setPixelSize(max(10, int(H * 0.04))); p.setFont(f)
    p.setPen(QColor("#ff8080"))
    p.drawText(img.rect(), Qt.AlignCenter | Qt.TextWordWrap, text)
    p.end()
    return img


_FIT = {"contain": Qt.KeepAspectRatio, "cover": Qt.KeepAspectRatioByExpanding, "stretch": Qt.IgnoreAspectRatio}


class Layer(QGraphicsRectItem):
    """Ekrandaki tek bir içerik (görsel, video, yazı, saat, kamera, ekran yakalama veya düz renk)."""

    def __init__(self, engine: "OutputEngine", item: MediaItem | None, start_pos: int = 0, overlay: bool = False):
        super().__init__()
        self._start_pos = start_pos
        self.engine = engine
        self.item = item
        self.overlay = overlay
        self.player: QMediaPlayer | None = None
        self.audio: QAudioOutput | None = None
        self.child = None
        self.source = None              # sources.LiveSource
        self.clock: titles.ClockState | None = None
        self._fx = None                 # sources.FxWorker (renk düzeltme açıksa)
        self._fx_sink = None
        self._image = None
        self._timer = None
        self._last_text = None
        self.setPen(Qt.NoPen)
        self.setFlag(QGraphicsRectItem.ItemClipsChildrenToShape, True)
        W, H = engine.width, engine.height
        self.setRect(0, 0, W, H)
        self.setTransformOriginPoint(W / 2, H / 2)
        bg = QBrush(Qt.NoBrush) if overlay else QBrush(QColor("black"))
        if item is None:
            self.setBrush(QColor("black"))
        elif item.kind == "color":
            self.setBrush(QColor(item.color))
        elif item.kind == "image":
            self.setBrush(bg)
            self._pix_child()
            self._image = imageproc.render(item.path, item.edits)
        elif item.kind == "audio":
            # Ses: yalnızca kapak resmi gösterilir (ses arka plan müzik kanalında çalar)
            self.setBrush(QColor("black"))
            self._pix_child()
            self._image = audio.cover_store().get(item.path) or QImage()
        elif item.kind == "document":
            self.setBrush(QColor("black"))
            self._pix_child()
        elif item.kind in ("title", "clock"):
            self.setBrush(bg)
            self._pix_child()
            if item.kind == "clock":
                self.clock = titles.clock_state(item.id)
                self._timer = QTimer()
                self._timer.setInterval(200)
                self._timer.timeout.connect(self._tick_clock)
                self._timer.start()
        elif item.kind == "video":
            self.setBrush(QColor("black"))
            self.player = QMediaPlayer()
            if engine.audio_enabled:
                self.audio = QAudioOutput()
                self.apply_audio()
                self.player.setAudioOutput(self.audio)
            # Sessiz motor (önizleme): ses çıkışı hiç bağlanmaz. Sessize alınmış bir QAudioOutput
            # bile oynatma başında birkaç milisaniyelik sesi hoparlöre verebiliyor.
            self._video_child()
            self.player.setLoops(QMediaPlayer.Infinite if item.loop else 1)
            self.player.setSource(QUrl.fromLocalFile(os.path.abspath(item.path)))
            self.player.mediaStatusChanged.connect(self._on_status)
            self.player.errorOccurred.connect(self._on_error)
        elif item.kind in LIVE_KINDS:
            self.setBrush(QColor("black"))
            self._video_child()
            self.source = sources.get_source(item)
            if self.source.ok:
                self.source.subscribe(self)
            else:
                self.child.setVisible(False)
                self._msg = QGraphicsPixmapItem(self)
                self._msg.setPixmap(QPixmap.fromImage(_message_image(W, H, getattr(self.source, "error_text", ""))))
        self.relayout()

    # --- çocuk öğeler ---------------------------------------------------
    def _pix_child(self):
        self.child = QGraphicsPixmapItem(self)
        self.child.setTransformationMode(Qt.SmoothTransformation)

    def _video_child(self):
        """Video/kamera görüntüsü: renk düzeltme yoksa doğrudan video öğesi, varsa işlenmiş resim."""
        fx = self.item.has_color_fx
        if self.child is not None and (self._fx is not None) == fx:
            return
        if self.child is not None:
            self.child.setParentItem(None)
            if self.scene():
                self.scene().removeItem(self.child)
            self.child = None
        if self._fx is not None:
            self._fx.stop(); self._fx.deleteLater(); self._fx = None
        if fx:
            self._pix_child()
            self._fx = sources.FxWorker(self.item, max_w=max(640, int(self.engine.width)))
            self._fx.done.connect(self._fx_done, Qt.QueuedConnection)
        else:
            self.child = QGraphicsVideoItem(self)
        if self.player is not None:
            if fx:
                if self._fx_sink is None:
                    self._fx_sink = QVideoSink()
                    self._fx_sink.videoFrameChanged.connect(self.push_frame, Qt.QueuedConnection)
                self.player.setVideoSink(self._fx_sink)
            else:
                self.player.setVideoOutput(self.child)
        self.relayout()

    def push_frame(self, frame):
        """Canlı kaynaktan veya renk düzeltmeli videodan gelen kare."""
        if self.child is None:
            return
        if self._fx is not None:
            if frame.isValid():
                self._fx.push(frame.toImage())
        elif isinstance(self.child, QGraphicsVideoItem):
            self.child.videoSink().setVideoFrame(frame)

    def _fx_done(self, img):
        if self._fx is None or self.child is None:
            return
        self._image = img
        self._place_image()

    def _place_image(self):
        W, H = self.engine.width, self.engine.height
        img = self._image
        if img is None or img.isNull():
            self.child.setPixmap(QPixmap())
            return
        mode = _FIT.get(self.item.fit, Qt.KeepAspectRatio)
        if self.overlay and self.item.kind == "image" and self.item.fit == "contain" \
                and img.width() <= W and img.height() <= H:
            pm = QPixmap.fromImage(img)  # logo gibi küçük üst katman görselleri büyütülmez
        else:
            pm = QPixmap.fromImage(img).scaled(int(W), int(H), mode, Qt.SmoothTransformation)
        self.child.setPixmap(pm)
        self._base_pos = QPointF((W - pm.width()) / 2, (H - pm.height()) / 2)
        self._content = QRectF(0, 0, pm.width(), pm.height())
        self.child.setPos(self._base_pos)
        self.apply_ov_transform()

    def apply_ov_transform(self):
        """Üst katmanın konumu ve boyutu (önizlemede fareyle ayarlanır)."""
        if not self.overlay or self.child is None or self.item is None:
            return
        it = self.item
        W, H = self.engine.width, self.engine.height
        c = getattr(self, "_content", None) or self.child.boundingRect()
        self.child.setTransformOriginPoint(c.center())
        self.child.setScale(max(0.05, float(it.ov_scale or 1.0)))
        base = getattr(self, "_base_pos", QPointF(0, 0))
        self.child.setPos(base + QPointF(float(it.ov_x) * W, float(it.ov_y) * H))

    def _tick_clock(self):
        if self.item is None:
            return
        txt = titles.lines_for(self.item, self.clock)
        if txt != self._last_text:
            self.relayout()

    # --- yerleşim -------------------------------------------------------
    def relayout(self):
        W, H = self.engine.width, self.engine.height
        self.setRect(0, 0, W, H)
        self.setTransformOriginPoint(W / 2, H / 2)
        if self.item is None or self.child is None:
            return
        kind = self.item.kind
        fit = self.item.fit
        if kind in ("title", "clock"):
            self._last_text = titles.lines_for(self.item, self.clock)
            box = []
            img = titles.render(self.item, W, H, self.overlay, self.clock, box)
            self.child.setPixmap(QPixmap.fromImage(img))
            self._base_pos = QPointF(0, 0)
            self._content = box[0] if box else QRectF(0, 0, W, H)
            self.apply_ov_transform()
            return
        if kind == "document":
            # sayfayı hedef çözünürlükte çiz (keskin görüntü)
            if fit == "cover":
                img = docs.render_page(self.item.path, self.item.page, int(W * 3), int(H * 3))
            else:
                img = docs.render_page(self.item.path, self.item.page, int(W), int(H))
            self._image = img
        if isinstance(self.child, QGraphicsPixmapItem):
            self._place_image()
        else:
            self.child.setAspectRatioMode(_FIT.get(fit, Qt.KeepAspectRatio))
            self.child.setSize(QSizeF(W, H))
            self.child.setPos(0, 0)

    def refresh(self):
        """Ayar değişikliği sonrası yeniden çiz."""
        it = self.item
        if it is None:
            return
        if it.kind == "image":
            self._image = imageproc.render(it.path, it.edits)
        elif it.kind == "color":
            self.setBrush(QColor(it.color))
        elif it.kind in ("video",) + LIVE_KINDS:
            self._video_child()
            if self.source is not None:
                self.source.apply_audio()
        self.relayout()

    # --- video ----------------------------------------------------------
    def apply_audio(self):
        if self.source is not None:
            self.source.apply_audio()
        if not self.audio or not self.item:
            return
        e = self.engine
        muted = (not e.audio_enabled) or e.master_muted or self.item.muted
        self.audio.setMuted(muted)
        self.audio.setVolume(max(0, min(100, self.item.volume)) / 100.0 * e.master_volume / 100.0)

    def start(self):
        if self.player:
            if self.engine.audio_enabled:
                self.player.play()
            else:
                # Önizleme: video oynamaz, ilk karede duraklatılmış bekler (⏯ ile elle oynatılabilir)
                self.player.pause()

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
        if self._timer is not None:
            self._timer.stop()
            self._timer = None
        if self._fx is not None:
            self._fx.stop(); self._fx.deleteLater(); self._fx = None
        if self.source is not None:
            self.source.unsubscribe(self)
            self.source = None
        if self.player:
            try:
                self.player.mediaStatusChanged.disconnect(self._on_status)
            except Exception:
                pass
            self.player.stop()
            self.player.setVideoOutput(None)
            self.player.deleteLater()
            if self.audio is not None:
                self.audio.deleteLater()
                self.audio = None
            self.player = None
        if self._fx_sink is not None:
            self._fx_sink.deleteLater()
            self._fx_sink = None
        if self.scene():
            self.scene().removeItem(self)


class OutputEngine(QObject):
    """Program çıkışını yöneten sahne. Aynı sahne hem önizleme hem tam ekran pencerelerde gösterilir."""

    itemFinished = Signal()          # video bitti
    changed = Signal(object)         # yayındaki öğe değişti (MediaItem | None)
    overlayChanged = Signal(object)  # üst katman değişti (MediaItem | None)
    manualEnded = Signal(bool)       # T-bar geçişi bitti (True) / iptal edildi (False)
    error = Signal(str)

    OVERLAY_Z = 1_000_000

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
        self._manual = False
        self._anim = QVariantAnimation(self)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.InOutQuad)
        self._anim.valueChanged.connect(self._step)
        self._anim.finished.connect(self._finish)
        self._kind = "cut"
        # üst katman (overlay): yazı, alt bant, saat veya logo; geçişlerden etkilenmez
        self.overlay: Layer | None = None
        self._ov_old: Layer | None = None
        self._ov_hidden = False
        self._ov_anim = QVariantAnimation(self)
        self._ov_anim.setStartValue(0.0)
        self._ov_anim.setEndValue(1.0)
        self._ov_anim.valueChanged.connect(self._ov_step)
        self._ov_anim.finished.connect(self._ov_finish)

    # --- dışa açık API --------------------------------------------------
    def set_resolution(self, w: int, h: int):
        if (w, h) == (self.width, self.height) or w < 16 or h < 16:
            return
        self._complete_now()
        self._ov_complete()
        self.width, self.height = w, h
        self.scene.setSceneRect(0, 0, w, h)
        for lay in (self.current, self.overlay):
            if lay:
                lay.relayout()

    def show(self, item: MediaItem | None, transition: str | None = None, ms: int | None = None,
             start_pos: int = 0):
        self._complete_now()
        layer = self._new_layer(item, start_pos)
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

    def _new_layer(self, item, start_pos=0) -> Layer:
        layer = Layer(self, item, start_pos)
        self._z += 1
        layer.setZValue(self._z)
        self.scene.addItem(layer)
        self._old, self.current = self.current, layer
        return layer

    # --- T-bar (elle geçiş) ---------------------------------------------
    def begin_manual(self, item: MediaItem | None, transition: str, start_pos: int = 0):
        self._complete_now()
        layer = self._new_layer(item, start_pos)
        self._kind = transition if transition and transition != "cut" else "fade"
        self._manual = True
        layer.start()
        self._step(0.0)
        self.changed.emit(item)

    @property
    def manual_active(self) -> bool:
        return self._manual

    def manual_progress(self, p: float):
        if self._manual:
            self._step(max(0.0, min(1.0, p)))

    def manual_finish(self):
        if not self._manual:
            return
        self._manual = False
        self._step(1.0)
        self._finish()
        self.manualEnded.emit(True)

    def manual_cancel(self):
        if not self._manual:
            return
        self._manual = False
        new, self.current, self._old = self.current, self._old, None
        if new is not None:
            new.dispose()
        if self.current is not None:
            self.current.setOpacity(1.0); self.current.setPos(0, 0); self.current.setScale(1.0)
        self.changed.emit(self.current.item if self.current else None)
        self.manualEnded.emit(False)

    def black(self, ms: int = 600):
        self.show(None, "fade" if ms > 0 else "cut", ms)

    def toggle_pause(self):
        if self.current and self.current.player:
            p = self.current.player
            p.pause() if p.playbackState() == QMediaPlayer.PlayingState else p.play()
        elif self.current and self.current.clock:
            self.current.clock.toggle_pause()
            self.current._tick_clock()

    def restart(self):
        if self.current and self.current.player:
            self.current.player.setPosition(0)
            self.current.player.play()
        elif self.current and self.current.clock:
            self.current.clock.restart()
            self.current._tick_clock()

    @property
    def player(self) -> QMediaPlayer | None:
        return self.current.player if self.current else None

    @property
    def clock(self):
        return self.current.clock if self.current else None

    @property
    def item(self) -> MediaItem | None:
        return self.current.item if self.current else None

    def apply_audio(self):
        for lay in (self.current, self._old):
            if lay is not None:
                lay.apply_audio()

    def refresh_current(self):
        """Düzenleme / sayfa değişimi sonrası yeniden çiz."""
        if self.current and self.current.item:
            self.current.refresh()

    def refresh_item(self, item: MediaItem):
        for lay in (self.current, self.overlay):
            if lay is not None and lay.item is item:
                lay.refresh()

    # --- üst katman (overlay) -------------------------------------------
    @property
    def overlay_item(self) -> MediaItem | None:
        return self.overlay.item if self.overlay else None

    def set_overlay(self, item: MediaItem | None, ms: int = 400):
        self._ov_complete()
        old = self.overlay
        new = None
        if item is not None:
            new = Layer(self, item, overlay=True)
            new.setZValue(self.OVERLAY_Z)
            new.setOpacity(0.0)
            new.setVisible(not self._ov_hidden)
            self.scene.addItem(new)
        self.overlay, self._ov_old = new, old
        self.overlayChanged.emit(item)
        if ms <= 0:
            self._ov_step(1.0)
            self._ov_finish()
        else:
            self._ov_anim.setDuration(int(ms))
            self._ov_anim.start()

    def set_overlay_hidden(self, hidden: bool):
        """Siyah ekran (FTB) sırasında üst katmanı gizle."""
        self._ov_hidden = hidden
        for lay in (self.overlay, self._ov_old):
            if lay is not None:
                lay.setVisible(not hidden)

    def _ov_step(self, p):
        p = float(p)
        if self.overlay is not None:
            self.overlay.setOpacity(p)
        if self._ov_old is not None:
            self._ov_old.setOpacity(1.0 - p)

    def _ov_finish(self):
        if self.overlay is not None:
            self.overlay.setOpacity(1.0)
        if self._ov_old is not None:
            self._ov_old.dispose()
            self._ov_old = None

    def _ov_complete(self):
        if self._ov_anim.state() == QVariantAnimation.Running:
            self._ov_anim.stop()
            self._ov_step(1.0)
            self._ov_finish()

    # --- geçiş animasyonu -----------------------------------------------
    def _complete_now(self):
        if self._manual:
            self.manual_finish()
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
    overlayMoved = Signal()      # üst katman fareyle taşınıyor / boyutlanıyor
    overlayEdited = Signal()     # bırakıldı (kaydedilecek değişiklik)

    def __init__(self, engine: OutputEngine, parent=None, use_gl=False):
        super().__init__(engine.scene, parent)
        self.engine = engine
        self.drag_overlay = False
        self._drag = None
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

    # --- üst katmanı fareyle taşıma (yalnızca önizlemede) ----------------
    def _ov_item(self):
        lay = self.engine.overlay if self.drag_overlay else None
        return lay.item if lay is not None else None

    def mousePressEvent(self, e):
        it = self._ov_item()
        if it is not None and e.button() == Qt.LeftButton:
            self._drag = (self.mapToScene(e.position().toPoint()), it.ov_x, it.ov_y)
            self.viewport().setCursor(Qt.ClosedHandCursor)
            return
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        it = self._ov_item()
        if it is not None and self._drag is not None:
            start, x0, y0 = self._drag
            d = self.mapToScene(e.position().toPoint()) - start
            it.ov_x = max(-1.0, min(1.0, x0 + d.x() / self.engine.width))
            it.ov_y = max(-1.0, min(1.0, y0 + d.y() / self.engine.height))
            self.overlayMoved.emit()
            return
        self.viewport().setCursor(Qt.OpenHandCursor if it is not None else Qt.ArrowCursor)
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        if self._drag is not None:
            self._drag = None
            self.viewport().setCursor(Qt.OpenHandCursor)
            self.overlayEdited.emit()
            return
        super().mouseReleaseEvent(e)

    def mouseDoubleClickEvent(self, e):
        it = self._ov_item()
        if it is not None:
            it.ov_x = it.ov_y = 0.0
            it.ov_scale = 1.0
            self.overlayMoved.emit()
            self.overlayEdited.emit()
            return
        super().mouseDoubleClickEvent(e)

    def wheelEvent(self, e):
        it = self._ov_item()
        if it is not None:
            steps = e.angleDelta().y() / 120.0
            it.ov_scale = max(0.1, min(5.0, float(it.ov_scale or 1.0) * (1.1 ** steps)))
            self.overlayMoved.emit()
            self.overlayEdited.emit()
            return
        super().wheelEvent(e)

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
