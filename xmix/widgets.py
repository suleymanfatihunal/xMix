"""Arayüz parçaları: akışlı yerleşim, giriş kutucukları, video kontrol çubuğu, öğe ayarları."""
from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPixmap
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QDialog, QDialogButtonBox,
                               QDoubleSpinBox, QComboBox, QFormLayout, QFrame,
                               QHBoxLayout, QLabel, QLayout, QLineEdit, QMenu,
                               QPushButton, QSizePolicy, QSlider, QToolButton,
                               QVBoxLayout, QWidget)

from . import imageproc
from .model import FIT_MODES, MediaItem

TILE_THUMB = QSize(192, 108)
C_PREVIEW = "#e67e22"   # turuncu
C_LIVE = "#2e9e44"      # yeşil
C_IDLE = "#2b4a7a"      # mavi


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
    elif not item.exists:
        p.setPen(QColor("#ff6666"))
        p.drawText(pm.rect(), Qt.AlignCenter, "DOSYA BULUNAMADI")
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
        p.drawText(pm.rect().adjusted(6, 0, 0, -4), Qt.AlignLeft | Qt.AlignBottom, "VİDEO")
    p.end()
    return pm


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
    """vMix tarzı giriş kutucuğu."""

    clicked = Signal(str)
    quickPlay = Signal(str)
    cutLive = Signal(str)
    toggleMute = Signal(str)
    toggleLoop = Signal(str)
    openSettings = Signal(str)
    removeMe = Signal(str)
    moveBy = Signal(str, int)
    editImage = Signal(str)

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
        self.thumb = QLabel()
        self.thumb.setFixedSize(TILE_THUMB)
        row = QHBoxLayout(); row.setSpacing(2)
        self.b_quick = self._btn("Hızlı", "Hızlı Geçiş ile yayına al (çift tık)", lambda: self.quickPlay.emit(self.item_id))
        self.b_cut = self._btn("Kes", "Anında yayına al", lambda: self.cutLive.emit(self.item_id))
        self.b_mute = self._btn("🔊", "Sesi aç/kapat", lambda: self.toggleMute.emit(self.item_id))
        self.b_loop = self._btn("⟲", "Döngü", lambda: self.toggleLoop.emit(self.item_id))
        self.b_loop.setCheckable(True)
        self.b_set = self._btn("⚙", "Ayarlar / Düzenle", lambda: self.openSettings.emit(self.item_id))
        for b in (self.b_quick, self.b_cut, self.b_mute, self.b_loop, self.b_set):
            row.addWidget(b)
        v.addWidget(self.header); v.addWidget(self.thumb); v.addLayout(row)
        self.update_item(item, index)
        self.set_state(False, False)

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
        self._set_header()
        if thumb:
            self.thumb.setPixmap(make_thumb(item))
        is_video = item.kind == "video"
        self.b_mute.setEnabled(is_video)
        self.b_loop.setEnabled(is_video)
        self.b_mute.setText("🔇" if item.muted else "🔊")
        self.b_loop.setChecked(item.loop)
        self.setToolTip(item.path or item.name)

    def _set_header(self):
        fm = self.header.fontMetrics()
        name = fm.elidedText(self._name, Qt.ElideRight, TILE_THUMB.width() - 30)
        self.header.setText(f" <b>{self.index + 1}</b>&nbsp; {name}")

    def set_state(self, preview: bool, live: bool):
        color = C_LIVE if live else (C_PREVIEW if preview else C_IDLE)
        self.header.setStyleSheet(f"background:{color};color:white;border-radius:2px;")
        border = color if (live or preview) else "#3a3a3d"
        self.setStyleSheet(f"#tile{{background:#232326;border:2px solid {border};border-radius:4px;}}")

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit(self.item_id)

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.quickPlay.emit(self.item_id)

    def contextMenuEvent(self, e):
        m = QMenu(self)
        m.addAction("Önizlemeye al", lambda: self.clicked.emit(self.item_id))
        m.addAction("Hızlı Geçiş ile yayına al", lambda: self.quickPlay.emit(self.item_id))
        m.addSeparator()
        m.addAction("◀ Sola taşı", lambda: self.moveBy.emit(self.item_id, -1))
        m.addAction("Sağa taşı ▶", lambda: self.moveBy.emit(self.item_id, 1))
        m.addSeparator()
        a = m.addAction("Görseli düzenle (kırp, döndür, renk)…", lambda: self.editImage.emit(self.item_id))
        a.setEnabled(self.kind == "image")
        m.addAction("Ayarlar…", lambda: self.openSettings.emit(self.item_id))
        m.addSeparator()
        m.addAction("Kaldır", lambda: self.removeMe.emit(self.item_id))
        m.exec(e.globalPos())


class VideoBar(QWidget):
    """Bir motorun (önizleme/yayın) videosu için oynat/duraklat, sarma ve süre."""

    def __init__(self, engine, parent=None):
        super().__init__(parent)
        self.engine = engine
        h = QHBoxLayout(self); h.setContentsMargins(0, 0, 0, 0)
        self.b_play = QToolButton(); self.b_play.setText("⏯"); self.b_play.setToolTip("Oynat / Duraklat")
        self.b_play.clicked.connect(self._toggle)
        self.b_restart = QToolButton(); self.b_restart.setText("⏮"); self.b_restart.setToolTip("Başa sar")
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
        self._t = QTimer(self, interval=200); self._t.timeout.connect(self._tick); self._t.start()

    def _toggle(self):
        self.engine.toggle_pause()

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


class ItemDialog(QDialog):
    """Öğe ayarları."""

    def __init__(self, item: MediaItem, parent=None, on_edit_image=None):
        super().__init__(parent)
        self.setWindowTitle("Giriş Ayarları")
        self.item = item
        f = QFormLayout(self)
        self.name = QLineEdit(item.name)
        f.addRow("Ad:", self.name)
        path = QLabel(item.path or "-"); path.setWordWrap(True); path.setTextInteractionFlags(Qt.TextSelectableByMouse)
        f.addRow("Dosya:", path)
        self.fit = QComboBox()
        for k, v in FIT_MODES:
            self.fit.addItem(v, k)
        self.fit.setCurrentIndex(max(0, self.fit.findData(item.fit)))
        f.addRow("Ekrana yerleşim:", self.fit)
        self.duration = QDoubleSpinBox(); self.duration.setRange(0, 36000); self.duration.setSuffix(" sn")
        self.duration.setValue(item.duration)
        self.duration.setToolTip("Otomatik playlist açıkken bu görsel kaç saniye ekranda kalsın")
        if item.kind != "video":
            f.addRow("Playlist süresi:", self.duration)
        if item.kind == "video":
            self.vol = QSlider(Qt.Horizontal); self.vol.setRange(0, 100); self.vol.setValue(item.volume)
            self.mute = QCheckBox("Sessiz"); self.mute.setChecked(item.muted)
            self.loop = QCheckBox("Döngüde oynat"); self.loop.setChecked(item.loop)
            f.addRow("Ses seviyesi:", self.vol); f.addRow("", self.mute); f.addRow("", self.loop)
        self._color = item.color
        if item.kind == "color":
            b = QPushButton("Rengi seç…"); b.clicked.connect(self._pick)
            self.swatch = QLabel(); self._paint_swatch()
            r = QHBoxLayout(); r.addWidget(self.swatch); r.addWidget(b)
            w = QWidget(); w.setLayout(r); f.addRow("Renk:", w)
        if item.kind == "image" and on_edit_image:
            b = QPushButton("Görseli Düzenle (kırp, döndür, renk)…")
            b.clicked.connect(lambda: on_edit_image(item.id))
            f.addRow(b)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText("Tamam"); bb.button(QDialogButtonBox.Cancel).setText("İptal")
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        f.addRow(bb)

    def _paint_swatch(self):
        self.swatch.setFixedSize(40, 20)
        self.swatch.setStyleSheet(f"background:{self._color};border:1px solid #888;")

    def _pick(self):
        c = QColorDialog.getColor(QColor(self._color), self, "Renk seç")
        if c.isValid():
            self._color = c.name(); self._paint_swatch()

    def apply(self):
        it = self.item
        it.name = self.name.text().strip() or it.name
        it.fit = self.fit.currentData()
        it.duration = self.duration.value()
        if it.kind == "video":
            it.volume, it.muted, it.loop = self.vol.value(), self.mute.isChecked(), self.loop.isChecked()
        if it.kind == "color":
            it.color = self._color
