"""Arayüz parçaları: akışlı yerleşim, giriş kutucukları, video kontrol çubuğu, öğe ayarları."""
from __future__ import annotations

import os

from PySide6.QtCore import QMimeData, QPoint, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QDrag, QFont, QPainter, QPixmap
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QDialog, QDialogButtonBox,
                               QDoubleSpinBox, QComboBox, QFormLayout, QFrame,
                               QHBoxLayout, QLabel, QLayout, QLineEdit, QMenu,
                               QPushButton, QSizePolicy, QSlider, QToolButton,
                               QVBoxLayout, QWidget)

from . import audio, docs, imageproc
from .i18n import tr
from .model import FIT_MODES, GENERATED_KINDS, OVERLAY_KINDS, TAG_COLORS, MediaItem

TILE_THUMB = QSize(192, 108)
C_PREVIEW = "#e67e22"   # turuncu
C_LIVE = "#2e9e44"      # yeşil
C_IDLE = "#2b4a7a"      # mavi
ITEM_MIME = "application/x-xmix-item"


def fmt_time(ms: int) -> str:
    s = max(0, int(ms // 1000))
    h, m, s = s // 3600, (s % 3600) // 60, s % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def make_thumb(item: MediaItem, size: QSize = TILE_THUMB) -> QPixmap:
    pm = QPixmap(size)
    pm.fill(QColor("black"))
    p = QPainter(pm)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    if item.kind == "color":
        p.fillRect(pm.rect(), QColor(item.color))
    elif not item.exists and item.kind not in GENERATED_KINDS:
        p.setPen(QColor("#ff6666"))
        p.drawText(pm.rect(), Qt.AlignCenter, tr("DOSYA BULUNAMADI"))
    elif item.kind == "audio":
        cover = audio.cover_store().get(item.path)
        if cover is not None:
            s = cover.scaled(size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            p.drawImage((size.width() - s.width()) // 2, (size.height() - s.height()) // 2, s)
        else:
            p.fillRect(pm.rect(), QColor(52, 30, 70))
            p.setPen(QColor(255, 255, 255, 210))
            f = QFont(); f.setPointSize(26); p.setFont(f)
            p.drawText(pm.rect(), Qt.AlignCenter, "♫")
        f = QFont(); f.setPointSize(8); f.setBold(True); p.setFont(f)
        p.setPen(QColor("white"))
        p.drawText(pm.rect().adjusted(6, 0, 0, -4), Qt.AlignLeft | Qt.AlignBottom, tr("SES"))
    elif item.kind == "document":
        img = docs.render_page(item.path, item.page, size.width(), size.height()) if docs.pdf_path_for(item.path) else None
        if img is not None and not img.isNull():
            p.drawImage((size.width() - img.width()) // 2, (size.height() - img.height()) // 2, img)
        else:
            p.fillRect(pm.rect(), QColor(60, 40, 30))
            p.setPen(QColor("white"))
            msg = tr("Açılamadı") if docs.error_for(item.path) else tr("Hazırlanıyor…")
            p.drawText(pm.rect(), Qt.AlignCenter, f"{os.path.splitext(item.path)[1].upper()[1:]}\n{msg}")
    elif item.kind in ("title", "clock"):
        from . import titles
        img = titles.render(item, size.width() * 2, size.height() * 2, False)
        p.drawImage(pm.rect(), img)
        if item.kind == "clock":
            f = QFont(); f.setPointSize(8); f.setBold(True); p.setFont(f)
            p.setPen(QColor("white"))
            p.drawText(pm.rect().adjusted(6, 0, 0, -4), Qt.AlignLeft | Qt.AlignBottom, tr("SAAT"))
    elif item.kind in ("camera", "screen"):
        p.fillRect(pm.rect(), QColor(24, 48, 44) if item.kind == "camera" else QColor(40, 36, 60))
        p.setPen(QColor(255, 255, 255, 210))
        f = QFont(); f.setPointSize(24); p.setFont(f)
        p.drawText(pm.rect().adjusted(0, -14, 0, -14), Qt.AlignCenter, "📷" if item.kind == "camera" else "🖥")
        f.setPointSize(8); p.setFont(f)
        p.drawText(pm.rect().adjusted(6, 40, -6, -18), Qt.AlignCenter | Qt.TextWordWrap,
                   p.fontMetrics().elidedText(item.device or "-", Qt.ElideRight, size.width() - 12))
        f.setBold(True); p.setFont(f)
        label = tr("KAMERA") if item.kind == "camera" else (tr("PENCERE") if item.source == "window" else tr("EKRAN"))
        p.drawText(pm.rect().adjusted(6, 0, 0, -4), Qt.AlignLeft | Qt.AlignBottom, label)
    elif item.kind == "image":
        img = imageproc.render(item.path, item.edits, max_side=400)
        if not img.isNull():
            s = img.scaled(size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            p.drawImage((size.width() - s.width()) // 2, (size.height() - s.height()) // 2, s)
    else:
        p.fillRect(pm.rect(), QColor(28, 36, 56))
        p.setPen(QColor(255, 255, 255, 200))
        f = QFont(); f.setPointSize(26); p.setFont(f)
        p.drawText(pm.rect(), Qt.AlignCenter, "▶")
        f.setPointSize(8); f.setBold(True); p.setFont(f)
        p.drawText(pm.rect().adjusted(6, 0, 0, -4), Qt.AlignLeft | Qt.AlignBottom, tr("VİDEO"))
    p.end()
    return pm


class ElideLabel(QLabel):
    """Uzun metni kırparak (…) gösteren, pencereyi genişletmeyen etiket."""

    def __init__(self, text="", parent=None):
        super().__init__(parent)
        self._full = ""
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.setMinimumWidth(10)
        self.setText(text)

    def setText(self, text):
        self._full = text
        self._update()

    def fullText(self):
        return self._full

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._update()

    def _update(self):
        w = max(10, self.width() - 12)
        super().setText(self.fontMetrics().elidedText(self._full, Qt.ElideRight, w))
        self.setToolTip(self._full)

    def minimumSizeHint(self):
        return QSize(10, super().minimumSizeHint().height())

    def sizeHint(self):
        return QSize(100, super().sizeHint().height())


class FlowLayout(QLayout):
    """Satır sonunda alta kayan yerleşim (kutucuklar için)."""

    def __init__(self, parent=None, spacing=6):
        super().__init__(parent)
        self._items = []
        self.setSpacing(spacing)
        self.setContentsMargins(6, 6, 6, 6)

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, i):
        return self._items[i] if 0 <= i < len(self._items) else None

    def takeAt(self, i):
        return self._items.pop(i) if 0 <= i < len(self._items) else None

    def expandingDirections(self):
        return Qt.Orientations(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, w):
        return self._do(QRect(0, 0, w, 0), True)

    def setGeometry(self, r):
        super().setGeometry(r)
        self._do(r, False)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        s = QSize()
        for it in self._items:
            s = s.expandedTo(it.minimumSize())
        m = self.contentsMargins()
        return s + QSize(m.left() + m.right(), m.top() + m.bottom())

    def _do(self, rect, test):
        m = self.contentsMargins()
        r = rect.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        x, y, line_h = r.x(), r.y(), 0
        sp = self.spacing()
        for it in self._items:
            sz = it.sizeHint()
            nx = x + sz.width() + sp
            if nx - sp > r.right() and line_h > 0:
                x, y = r.x(), y + line_h + sp
                nx = x + sz.width() + sp
                line_h = 0
            if not test:
                it.setGeometry(QRect(QPoint(x, y), sz))
            x, line_h = nx, max(line_h, sz.height())
        return y + line_h - rect.y() + m.bottom()


class InputTile(QFrame):
    """Giriş kutucuğu."""

    clicked = Signal(str)
    quickPlay = Signal(str)
    cutLive = Signal(str)
    toggleMute = Signal(str)
    toggleLoop = Signal(str)
    openSettings = Signal(str)
    removeMe = Signal(str)
    moveBy = Signal(str, int)
    editImage = Signal(str)
    openPages = Signal(str)
    playMusic = Signal(str)
    toggleOverlay = Signal(str)
    rename = Signal(str)
    setTag = Signal(str, str)
    duplicate = Signal(str)

    def __init__(self, item: MediaItem, index: int):
        super().__init__()
        self.item_id = item.id
        self.setObjectName("tile")
        self.setFixedWidth(TILE_THUMB.width() + 8)
        self.setCursor(Qt.PointingHandCursor)
        v = QVBoxLayout(self)
        v.setContentsMargins(4, 0, 4, 4)
        v.setSpacing(3)
        self.header = QLabel()
        self.header.setFixedHeight(20)
        self.tagbar = QFrame()
        self.tagbar.setFixedHeight(4)
        self.thumb = QLabel()
        self.thumb.setFixedSize(TILE_THUMB)
        row = QHBoxLayout(); row.setSpacing(2)
        self.b_quick = self._btn(tr("Hızlı"), tr("Hızlı Geçiş ile yayına al (çift tık)"), lambda: self.quickPlay.emit(self.item_id))
        self.b_cut = self._btn(tr("Kes"), tr("Anında yayına al"), lambda: self.cutLive.emit(self.item_id))
        self.b_mute = self._btn("🔊", tr("Sesi aç/kapat"), lambda: self.toggleMute.emit(self.item_id))
        self.b_loop = self._btn("⟲", tr("Döngü"), self._loop_or_pages)
        self.b_loop.setCheckable(True)
        self.b_set = self._btn("⚙", tr("Ayarlar / Düzenle"), lambda: self.openSettings.emit(self.item_id))
        for b in (self.b_quick, self.b_cut, self.b_mute, self.b_loop, self.b_set):
            row.addWidget(b)
        v.addWidget(self.tagbar); v.addWidget(self.header); v.addWidget(self.thumb); v.addLayout(row)
        self.update_item(item, index)
        self.set_state(False, False)

    def _loop_or_pages(self):
        if self.kind in OVERLAY_KINDS:
            self.toggleOverlay.emit(self.item_id)
        elif self.kind == "document":
            self.openPages.emit(self.item_id)
        elif self.kind == "audio":
            self.playMusic.emit(self.item_id)
        else:
            self.toggleLoop.emit(self.item_id)

    def _btn(self, text, tip, fn):
        b = QToolButton(); b.setText(text); b.setToolTip(tip); b.clicked.connect(fn)
        b.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        b.setFocusPolicy(Qt.NoFocus)
        b.setStyleSheet("QToolButton{padding:2px 1px;font-size:8pt;}")
        b.setMinimumWidth(10)
        return b

    def update_item(self, item: MediaItem, index: int, thumb=True):
        self.index = index
        self.kind = item.kind
        self._name = item.name
        self._pages = ""
        if item.kind == "document":
            n = docs.page_count(item.path) if docs.pdf_path_for(item.path) else 0
            self._pages = f"{item.page + 1}/{n}" if n else ""
        self._set_header()
        if thumb:
            self.thumb.setPixmap(make_thumb(item))
        is_video = item.kind == "video"
        is_doc = item.kind == "document"
        is_audio = item.kind == "audio"
        is_ov = item.kind in OVERLAY_KINDS
        has_sound = is_video or is_audio or (item.kind == "camera" and bool(item.audio_device))
        self.b_mute.setEnabled(has_sound)
        self.b_loop.setEnabled(is_video or is_doc or is_audio or is_ov)
        self.b_mute.setText("🔇" if item.muted else "🔊")
        self.b_loop.setCheckable(is_video or is_ov)
        self.b_loop.setText("📄" if is_doc else ("♫" if is_audio else ("▣" if is_ov else "⟲")))
        self.b_loop.setToolTip(tr("Sayfalar") if is_doc else (tr("Sadece ses: ekrandaki görüntü değişmez") if is_audio else
                               (tr("Üst katman: yayındaki görüntünün üstüne bindir / kaldır (O)") if is_ov else tr("Döngü"))))
        self._tag = item.tag
        self.b_quick.setText("🖼♫" if is_audio else tr("Hızlı"))
        self.b_quick.setToolTip(tr("Görsel ile yayınla: kapak resmi (yoksa siyah ekran) + ses") if is_audio
                                else tr("Hızlı Geçiş ile yayına al (çift tık)"))
        if not is_ov:
            self.b_loop.setChecked(is_video and item.loop)
        self.tagbar.setStyleSheet(f"background:{item.tag};border-radius:2px;" if item.tag else "background:transparent;")
        self.setToolTip(item.path or item.device or item.name)
        if hasattr(self, "_state"):
            self.set_state(*self._state)

    def set_overlay(self, on: bool):
        if self.kind in OVERLAY_KINDS:
            self.b_loop.setChecked(on)

    def _set_header(self):
        fm = self.header.fontMetrics()
        extra = f"  [{self._pages}]" if self._pages else ""
        name = fm.elidedText(self._name, Qt.ElideRight, TILE_THUMB.width() - 30 - fm.horizontalAdvance(extra))
        self.header.setText(f" <b>{self.index + 1}</b>&nbsp; {name}{extra}")

    def set_state(self, preview: bool, live: bool):
        self._state = (preview, live)
        color = C_LIVE if live else (C_PREVIEW if preview else (getattr(self, "_tag", "") or C_IDLE))
        self.header.setStyleSheet(f"background:{color};color:white;border-radius:2px;")
        border = color if (live or preview) else ("#3a3a3d" if not getattr(self, "_tag", "") else "#4a4a4d")
        self.setStyleSheet(f"#tile{{background:#232326;border:2px solid {border};border-radius:4px;}}")

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._press = e.position().toPoint()
            self.clicked.emit(self.item_id)

    def mouseMoveEvent(self, e):
        start = getattr(self, "_press", None)
        if start is None or not (e.buttons() & Qt.LeftButton):
            return
        if (e.position().toPoint() - start).manhattanLength() < 12:
            return
        self._press = None
        drag = QDrag(self)
        md = QMimeData()
        md.setData(ITEM_MIME, self.item_id.encode())
        drag.setMimeData(md)
        drag.setPixmap(self.thumb.pixmap().scaled(120, 68, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        drag.exec(Qt.MoveAction | Qt.CopyAction)

    def mouseReleaseEvent(self, e):
        self._press = None

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.quickPlay.emit(self.item_id)

    def contextMenuEvent(self, e):
        m = QMenu(self)
        m.addAction(tr("Önizlemeye al"), lambda: self.clicked.emit(self.item_id))
        m.addAction(tr("Hızlı Geçiş ile yayına al"), lambda: self.quickPlay.emit(self.item_id))
        m.addSeparator()
        m.addAction(tr("◀ Sola taşı"), lambda: self.moveBy.emit(self.item_id, -1))
        m.addAction(tr("Sağa taşı ▶"), lambda: self.moveBy.emit(self.item_id, 1))
        m.addSeparator()
        a = m.addAction(tr("Görseli düzenle (kırp, döndür, renk)…"), lambda: self.editImage.emit(self.item_id))
        a.setEnabled(self.kind == "image")
        if self.kind == "document":
            m.addAction(tr("Sayfalar…"), lambda: self.openPages.emit(self.item_id))
        if self.kind in OVERLAY_KINDS:
            m.addAction(tr("▣ Üst katman olarak göster / kaldır"), lambda: self.toggleOverlay.emit(self.item_id))
        if self.kind == "audio":
            m.addAction(tr("🖼 Görsel ile yayınla (kapak / siyah ekran)"), lambda: self.quickPlay.emit(self.item_id))
            m.addAction(tr("♫ Sadece ses yayınla (ekran değişmez)"), lambda: self.playMusic.emit(self.item_id))
        m.addAction(tr("Ayarlar…"), lambda: self.openSettings.emit(self.item_id))
        m.addSeparator()
        m.addAction(tr("Yeniden adlandır…"), lambda: self.rename.emit(self.item_id))
        tm = m.addMenu(tr("Renk etiketi"))
        for hex_, name in TAG_COLORS:
            pm = QPixmap(14, 14); pm.fill(QColor(hex_))
            a = tm.addAction(tr(name), lambda h=hex_: self.setTag.emit(self.item_id, h))
            a.setIcon(pm)
        tm.addSeparator()
        tm.addAction(tr("Etiket yok"), lambda: self.setTag.emit(self.item_id, ""))
        m.addAction(tr("Çoğalt"), lambda: self.duplicate.emit(self.item_id))
        m.addSeparator()
        m.addAction(tr("Kaldır"), lambda: self.removeMe.emit(self.item_id))
        m.exec(e.globalPos())


class VideoBar(QWidget):
    """Bir motorun (önizleme/yayın) videosu için oynat/duraklat, sarma ve süre."""

    def __init__(self, engine, parent=None, on_page=None, on_pages=None,
                 on_audio_visual=None, on_audio_only=None):
        super().__init__(parent)
        self.engine = engine
        self.on_page = on_page
        self.on_pages = on_pages
        self._mode = None
        h = QHBoxLayout(self); h.setContentsMargins(0, 0, 0, 0)
        # Ses girişi: iki yayın şekli (yalnızca önizlemede butonlar, yayında bilgi yazısı)
        self.au_visual = QPushButton(tr("🖼  Görsel ile yayınla"))
        self.au_visual.setToolTip(tr("Kapak resmiyle (kapak yoksa siyah ekranla) yayına alır ve sesi çalar"))
        self.au_visual.clicked.connect(lambda: on_audio_visual and self.engine.item and on_audio_visual(self.engine.item.id))
        self.au_only = QPushButton(tr("♫  Sadece ses yayınla"))
        self.au_only.setToolTip(tr("Ekrandaki görüntü değişmez, ses arkada çalar"))
        self.au_only.clicked.connect(lambda: on_audio_only and self.engine.item and on_audio_only(self.engine.item.id))
        self.au_info = QLabel(tr("♫ Ses yayında: kontrol için aşağıdaki müzik çubuğunu kullanın"))
        self.au_info.setStyleSheet("color:#c9a2ff;")
        if on_audio_visual:
            self.au_visual.setStyleSheet("background:#1f5fa8;font-weight:bold;")
            self.au_only.setStyleSheet("background:#5b2f8a;font-weight:bold;")
            self._audio_widgets = (self.au_visual, self.au_only)
        else:
            self._audio_widgets = (self.au_info,)
        for w in (self.au_visual, self.au_only, self.au_info):
            w.setFocusPolicy(Qt.NoFocus); h.addWidget(w); w.hide()
        # Belge (PDF/PPTX) sayfa kontrolleri
        self.pg_prev = QToolButton(); self.pg_prev.setText(tr("◀ Önceki sayfa"))
        self.pg_prev.clicked.connect(lambda: self._page(-1))
        self.pg_lbl = QLabel(""); self.pg_lbl.setAlignment(Qt.AlignCenter); self.pg_lbl.setMinimumWidth(70)
        self.pg_next = QToolButton(); self.pg_next.setText(tr("Sonraki sayfa ▶"))
        self.pg_next.clicked.connect(lambda: self._page(1))
        self.pg_all = QToolButton(); self.pg_all.setText(tr("📄 Sayfalar…"))
        self.pg_all.clicked.connect(lambda: self.on_pages and self.engine.item and self.on_pages(self.engine.item.id))
        self._page_widgets = (self.pg_prev, self.pg_lbl, self.pg_next, self.pg_all)
        for w in self._page_widgets:
            w.setFocusPolicy(Qt.NoFocus); h.addWidget(w); w.hide()
        self.b_play = QToolButton(); self.b_play.setText("⏯"); self.b_play.setToolTip(tr("Oynat / Duraklat"))
        self.b_play.clicked.connect(self._toggle)
        self.b_restart = QToolButton(); self.b_restart.setText("⏮"); self.b_restart.setToolTip(tr("Başa sar"))
        self.b_restart.clicked.connect(lambda: self._seek_rel(None))
        self.b_back = QToolButton(); self.b_back.setText("−10s"); self.b_back.clicked.connect(lambda: self._seek_rel(-10000))
        self.b_fwd = QToolButton(); self.b_fwd.setText("+10s"); self.b_fwd.clicked.connect(lambda: self._seek_rel(10000))
        self.slider = QSlider(Qt.Horizontal); self.slider.setRange(0, 0)
        self.slider.sliderMoved.connect(self._seek)
        self.slider.sliderReleased.connect(lambda: self._seek(self.slider.value()))
        self.time = QLabel("--:-- / --:--"); self.time.setMinimumWidth(110)
        self.time.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        for w in (self.b_restart, self.b_back, self.b_play, self.b_fwd):
            w.setFocusPolicy(Qt.NoFocus); h.addWidget(w)
        h.addWidget(self.slider, 1); h.addWidget(self.time)
        self._video_widgets = (self.b_restart, self.b_back, self.b_play, self.b_fwd, self.slider, self.time)
        # Saat / geri sayım kontrolleri
        self.ck_restart = QToolButton(); self.ck_restart.setText(tr("⏮ Baştan")); self.ck_restart.clicked.connect(self.engine.restart)
        self.ck_pause = QToolButton(); self.ck_pause.setText("⏯"); self.ck_pause.clicked.connect(self.engine.toggle_pause)
        self.ck_minus = QToolButton(); self.ck_minus.setText(tr("−1 dk")); self.ck_minus.clicked.connect(lambda: self._clock_add(-60))
        self.ck_plus = QToolButton(); self.ck_plus.setText(tr("+1 dk")); self.ck_plus.clicked.connect(lambda: self._clock_add(60))
        self.ck_lbl = QLabel(""); self.ck_lbl.setStyleSheet("font-weight:bold;")
        self._clock_widgets = (self.ck_restart, self.ck_pause, self.ck_minus, self.ck_plus, self.ck_lbl)
        for w in self._clock_widgets:
            w.setFocusPolicy(Qt.NoFocus); h.addWidget(w); w.hide()
        self._t = QTimer(self, interval=200); self._t.timeout.connect(self._tick); self._t.start()

    def _toggle(self):
        self.engine.toggle_pause()

    def _clock_add(self, secs):
        ck = self.engine.clock
        it = self.engine.item
        if ck is None or it is None:
            return
        # geri sayımda +1 dk = daha çok süre; ileri sayımda +1 dk = sayaç ileri
        ck.add(secs if it.clock_mode == "countdown" else -secs)
        self.engine.current._tick_clock()

    def _page(self, d):
        it = self.engine.item
        if it and it.kind == "document" and self.on_page:
            self.on_page(it.id, it.page + d)

    def _set_mode(self, mode: str):
        if self._mode == mode:
            return
        self._mode = mode
        for w in self._page_widgets:
            w.setVisible(mode == "doc")
        for w in self._video_widgets:
            w.setVisible(mode == "video")
        for w in self._audio_widgets:
            w.setVisible(mode == "audio")
        for w in self._clock_widgets:
            w.setVisible(mode == "clock")

    def _seek(self, v):
        p = self.engine.player
        if p:
            p.setPosition(int(v))

    def _seek_rel(self, d):
        p = self.engine.player
        if p:
            p.setPosition(0 if d is None else max(0, min(p.duration(), p.position() + d)))
            if d is None:
                p.play()

    def _tick(self):
        it = self.engine.item
        if it is not None and it.kind == "audio":
            self._set_mode("audio")
            return
        if it is not None and it.kind == "clock":
            self._set_mode("clock")
            ck = self.engine.clock
            counting = it.clock_mode != "clock"
            for w in (self.ck_restart, self.ck_pause, self.ck_minus, self.ck_plus):
                w.setEnabled(counting)
            if ck is not None and counting:
                self.ck_pause.setText("▶" if ck.paused else "⏸")
                self.ck_lbl.setText((tr("Duraklatıldı") + "  ") if ck.paused else "")
            else:
                self.ck_lbl.setText("")
            return
        if it is not None and it.kind in ("title", "camera", "screen", "color", "image"):
            self._set_mode("none")
            return
        if it is not None and it.kind == "document":
            self._set_mode("doc")
            n = docs.page_count(it.path) if docs.pdf_path_for(it.path) else 0
            self.pg_lbl.setText(f"{it.page + 1} / {n}" if n else "…")
            self.pg_prev.setEnabled(it.page > 0)
            self.pg_next.setEnabled(it.page < n - 1)
            return
        self._set_mode("video")
        p = self.engine.player
        on = p is not None
        for w in (self.b_play, self.b_restart, self.b_back, self.b_fwd, self.slider):
            w.setEnabled(on)
        if not on:
            self.time.setText("")
            self.slider.setRange(0, 0)
            return
        dur, pos = p.duration(), p.position()
        if self.slider.maximum() != dur:
            self.slider.setRange(0, max(0, dur))
        if not self.slider.isSliderDown():
            self.slider.setValue(pos)
        playing = p.playbackState() == QMediaPlayer.PlayingState
        self.b_play.setText("⏸" if playing else "▶")
        self.time.setText(f"{fmt_time(pos)} / {fmt_time(dur)}  -{fmt_time(dur - pos)}")


class ColorFxBox(QWidget):
    """Video / kamera / ekran için parlaklık, kontrast, doygunluk sürgüleri (canlı uygulanır)."""

    def __init__(self, item: MediaItem, on_change=None, parent=None):
        super().__init__(parent)
        self.item = item
        self.on_change = on_change
        self._orig = (item.edits.brightness, item.edits.contrast, item.edits.saturation)
        f = QFormLayout(self); f.setContentsMargins(0, 0, 0, 0)
        self.sliders = {}
        for key, label in (("brightness", tr("Parlaklık")), ("contrast", tr("Kontrast")), ("saturation", tr("Doygunluk"))):
            sl = QSlider(Qt.Horizontal); sl.setRange(0, 200); sl.setValue(int(round(getattr(item.edits, key) * 100)))
            lbl = QLabel(); lbl.setMinimumWidth(40)
            sl.valueChanged.connect(lambda v, k=key, l=lbl: self._changed(k, v, l))
            self._changed(key, sl.value(), lbl, notify=False)
            row = QHBoxLayout(); row.addWidget(sl, 1); row.addWidget(lbl)
            w = QWidget(); w.setLayout(row); row.setContentsMargins(0, 0, 0, 0)
            f.addRow(label + ":", w)
            self.sliders[key] = sl
        b = QPushButton(tr("Sıfırla")); b.clicked.connect(self.reset)
        f.addRow("", b)
        f.addRow("", QLabel(tr("Değişiklikler yayında hemen görünür. Renk düzeltmesi işlemciyi biraz daha yorar.")))

    def _changed(self, key, v, lbl, notify=True):
        lbl.setText(f"{v}%")
        setattr(self.item.edits, key, v / 100.0)
        if notify and self.on_change:
            self.on_change()

    def reset(self):
        for sl in self.sliders.values():
            sl.setValue(100)

    def revert(self):
        e = self.item.edits
        e.brightness, e.contrast, e.saturation = self._orig
        if self.on_change:
            self.on_change()


class ItemDialog(QDialog):
    """Öğe ayarları."""

    def __init__(self, item: MediaItem, parent=None, on_edit_image=None, on_fx=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Giriş Ayarları"))
        self.item = item
        self.fx = None
        f = QFormLayout(self)
        self.name = QLineEdit(item.name)
        f.addRow(tr("Ad:"), self.name)
        path = QLabel(item.path or "-"); path.setWordWrap(True); path.setTextInteractionFlags(Qt.TextSelectableByMouse)
        f.addRow(tr("Dosya:"), path)
        self.fit = QComboBox()
        for k, v in FIT_MODES:
            self.fit.addItem(tr(v), k)
        self.fit.setCurrentIndex(max(0, self.fit.findData(item.fit)))
        f.addRow(tr("Ekrana yerleşim:"), self.fit)
        self.duration = QDoubleSpinBox(); self.duration.setRange(0, 36000); self.duration.setSuffix(tr(" sn"))
        self.duration.setValue(item.duration)
        self.duration.setToolTip(tr("Otomatik playlist açıkken bu görsel kaç saniye ekranda kalsın"))
        if item.kind not in ("video", "audio"):
            f.addRow(tr("Sayfa başına süre:") if item.kind == "document" else tr("Playlist süresi:"), self.duration)
        if item.kind in ("video", "audio"):
            self.vol = QSlider(Qt.Horizontal); self.vol.setRange(0, 100); self.vol.setValue(item.volume)
            self.mute = QCheckBox(tr("Sessiz")); self.mute.setChecked(item.muted)
            self.loop = QCheckBox(tr("Döngüde oynat")); self.loop.setChecked(item.loop)
            f.addRow(tr("Ses seviyesi:"), self.vol); f.addRow("", self.mute); f.addRow("", self.loop)
        if item.kind == "audio":
            has = audio.cover_store().get(item.path) is not None
            f.addRow("", QLabel(tr("Kapak resmi var: “Görsel ile yayınla” onu gösterir.") if has else
                                tr("Kapak resmi yok: “Görsel ile yayınla” siyah ekran gösterir.")))
        self._color = item.color
        if item.kind == "color":
            b = QPushButton(tr("Rengi seç…")); b.clicked.connect(self._pick)
            self.swatch = QLabel(); self._paint_swatch()
            r = QHBoxLayout(); r.addWidget(self.swatch); r.addWidget(b)
            w = QWidget(); w.setLayout(r); f.addRow(tr("Renk:"), w)
        if item.kind == "video":
            from PySide6.QtWidgets import QGroupBox
            g = QGroupBox(tr("Renk düzeltme"))
            gl = QVBoxLayout(g)
            self.fx = ColorFxBox(item, on_fx)
            gl.addWidget(self.fx)
            f.addRow(g)
            self.rejected.connect(self.fx.revert)
        if item.kind == "image" and on_edit_image:
            b = QPushButton(tr("Görseli Düzenle (kırp, döndür, renk)…"))
            b.clicked.connect(lambda: on_edit_image(item.id))
            f.addRow(b)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText(tr("Tamam")); bb.button(QDialogButtonBox.Cancel).setText(tr("İptal"))
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        f.addRow(bb)

    def _paint_swatch(self):
        self.swatch.setFixedSize(40, 20)
        self.swatch.setStyleSheet(f"background:{self._color};border:1px solid #888;")

    def _pick(self):
        c = QColorDialog.getColor(QColor(self._color), self, tr("Renk seç"))
        if c.isValid():
            self._color = c.name(); self._paint_swatch()

    def apply(self):
        it = self.item
        it.name = self.name.text().strip() or it.name
        it.fit = self.fit.currentData()
        it.duration = self.duration.value()
        if it.kind in ("video", "audio"):
            it.volume, it.muted, it.loop = self.vol.value(), self.mute.isChecked(), self.loop.isChecked()

        if it.kind == "color":
            it.color = self._color


class PagesWindow(QDialog):
    """Bir PDF/PPTX girişinin tüm sayfalarını küçük resim olarak gösterir."""

    def __init__(self, main, item: MediaItem):
        super().__init__(main)
        from PySide6.QtWidgets import QListWidget, QListWidgetItem, QListView
        self._QListWidgetItem = QListWidgetItem
        self.main = main
        self.item = item
        self.setWindowTitle(tr("Sayfalar") + f" — {item.name}")
        self.resize(980, 640)
        v = QVBoxLayout(self)
        top = QHBoxLayout()
        self.info = QLabel()
        b_prev = QPushButton(tr("◀ Önceki")); b_prev.clicked.connect(lambda: main.change_page(item.id, item.page - 1))
        b_next = QPushButton(tr("Sonraki ▶")); b_next.clicked.connect(lambda: main.change_page(item.id, item.page + 1))
        b_prevw = QPushButton(tr("Önizlemeye al")); b_prevw.clicked.connect(lambda: main.set_preview(item.id))
        b_live = QPushButton(tr("● Yayına al")); b_live.clicked.connect(lambda: main.go_live(item.id, None))
        b_live.setStyleSheet("background:#a31515;font-weight:bold;")
        for w in (b_prev, b_next):
            top.addWidget(w)
        top.addWidget(self.info, 1)
        top.addWidget(b_prevw); top.addWidget(b_live)
        v.addLayout(top)
        v.addWidget(QLabel(tr("Tıkla: o sayfaya geç  ·  Çift tık: o sayfayı yayına al  ·  "
                           "Klavye/sunum kumandası: → ← veya PageDown/PageUp")))
        self.list = QListWidget()
        self.list.setViewMode(QListView.IconMode)
        self.list.setResizeMode(QListView.Adjust)
        self.list.setMovement(QListView.Static)
        self.list.setIconSize(QSize(220, 124))
        self.list.setSpacing(8)
        self.list.setUniformItemSizes(True)
        self.list.itemClicked.connect(lambda li: main.change_page(item.id, self.list.row(li)))
        self.list.itemDoubleClicked.connect(self._dbl)
        v.addWidget(self.list, 1)
        self._next = 0
        self._timer = QTimer(self, interval=0)
        self._timer.timeout.connect(self._render_some)
        self.reload()

    def _dbl(self, li):
        self.main.change_page(self.item.id, self.list.row(li))
        if self.main.live_id != self.item.id:
            self.main.go_live(self.item.id, None)

    def reload(self):
        self.list.clear()
        n = docs.page_count(self.item.path) if docs.pdf_path_for(self.item.path) else 0
        ph = QPixmap(220, 124); ph.fill(QColor(40, 40, 40))
        for i in range(n):
            self.list.addItem(self._QListWidgetItem(ph, f"{i + 1}"))
        self._next = 0
        if n:
            self._timer.start()
        self.sync()

    def _render_some(self):
        n = self.list.count()
        for _ in range(3):
            if self._next >= n:
                self._timer.stop()
                return
            img = docs.render_page(self.item.path, self._next, 220, 124)
            pm = QPixmap(220, 124); pm.fill(QColor("black"))
            p = QPainter(pm); p.drawImage((220 - img.width()) // 2, (124 - img.height()) // 2, img); p.end()
            self.list.item(self._next).setIcon(pm)
            self._next += 1

    def sync(self):
        n = self.list.count()
        live = tr(" (YAYINDA)") if self.main.live_id == self.item.id else ""
        self.info.setText(tr("  Sayfa {page} / {total}").format(page=self.item.page + 1, total=n) + live if n else tr("  Hazırlanıyor…"))
        if 0 <= self.item.page < n:
            self.list.setCurrentRow(self.item.page)
            self.list.scrollToItem(self.list.item(self.item.page))


class MusicBar(QWidget):
    """Arka plan müzik kanalı kontrolü."""

    def __init__(self, music, on_volume=None, on_mute=None, parent=None):
        super().__init__(parent)
        self.music = music
        self.on_volume = on_volume
        self.on_mute = on_mute
        h = QHBoxLayout(self); h.setContentsMargins(0, 0, 0, 0)
        self.name = ElideLabel(tr("♫ Müzik: —")); self.name.setMinimumWidth(160)
        self.name.setStyleSheet("color:#c9a2ff;font-weight:bold;")
        self.b_play = QToolButton(); self.b_play.setText("⏯"); self.b_play.clicked.connect(music.toggle_pause)
        self.b_play.setToolTip(tr("Müziği duraklat / devam"))
        self.b_stop = QToolButton(); self.b_stop.setText("■"); self.b_stop.clicked.connect(music.stop)
        self.b_stop.setToolTip(tr("Müziği durdur"))
        self.b_loop = QToolButton(); self.b_loop.setText("⟲"); self.b_loop.setCheckable(True)
        self.b_loop.setToolTip(tr("Müzik döngüsü")); self.b_loop.toggled.connect(self._loop)
        self.slider = QSlider(Qt.Horizontal); self.slider.setRange(0, 0); self.slider.setMinimumWidth(140)
        self.slider.sliderMoved.connect(lambda v: music.player.setPosition(int(v)))
        self.time = QLabel(""); self.time.setMinimumWidth(90); self.time.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.b_mute = QToolButton(); self.b_mute.setText("🔊"); self.b_mute.setCheckable(True)
        self.b_mute.setToolTip(tr("Müzik sesini kapat/aç (yayındaki video etkilenmez)"))
        self.b_mute.setFocusPolicy(Qt.NoFocus)
        self.b_mute.toggled.connect(self._mute)
        self.vol = QSlider(Qt.Horizontal); self.vol.setRange(0, 100); self.vol.setMaximumWidth(90)
        self.vol.setToolTip(tr("Müzik ses seviyesi")); self.vol.valueChanged.connect(self._vol)
        h.addWidget(self.name, 4)
        for w in (self.b_play, self.b_stop, self.b_loop):
            w.setFocusPolicy(Qt.NoFocus); h.addWidget(w)
        h.addWidget(self.slider, 2); h.addWidget(self.time); h.addWidget(self.b_mute); h.addWidget(self.vol)
        self._t = QTimer(self, interval=250); self._t.timeout.connect(self._tick); self._t.start()

    def set_volume(self, v, muted=False):
        self.vol.blockSignals(True); self.vol.setValue(v); self.vol.blockSignals(False)
        self.b_mute.blockSignals(True); self.b_mute.setChecked(muted); self.b_mute.blockSignals(False)
        self.b_mute.setText("🔇" if muted else "🔊")

    def _mute(self, on):
        self.b_mute.setText("🔇" if on else "🔊")
        if self.on_mute:
            self.on_mute(on)

    def _vol(self, v):
        if self.on_volume:
            self.on_volume(v)

    def _loop(self, on):
        if self.music.item:
            self.music.item.loop = on
            self.music.set_loop(on)

    def _tick(self):
        it = self.music.item
        on = it is not None
        for w in (self.b_play, self.b_stop, self.b_loop, self.slider):
            w.setEnabled(on)
        if not on:
            self.name.setText(tr("♫ Müzik: — (ses girişindeki ♫ ile arka planda çalın)"))
            self.time.setText(""); self.slider.setRange(0, 0)
            return
        p = self.music.player
        playing = p.playbackState() == QMediaPlayer.PlayingState
        self.name.setText(f"♫ {tr('Çalıyor') if playing else tr('Duraklatıldı')}: {it.name}")
        self.b_play.setText("⏸" if playing else "▶")
        self.b_loop.blockSignals(True); self.b_loop.setChecked(it.loop); self.b_loop.blockSignals(False)
        dur, pos = p.duration(), p.position()
        if self.slider.maximum() != dur:
            self.slider.setRange(0, max(0, dur))
        if not self.slider.isSliderDown():
            self.slider.setValue(pos)
        self.time.setText(f"{fmt_time(pos)} / {fmt_time(dur)}")
