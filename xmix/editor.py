"""Görsel düzenleme penceresi: kırp (fare ile), döndür, çevir, renk ayarları."""
from __future__ import annotations

import copy

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QCheckBox, QDialog, QDialogButtonBox, QDoubleSpinBox,
                               QFormLayout, QGroupBox, QHBoxLayout, QLabel,
                               QPushButton, QSlider, QVBoxLayout, QWidget)

from . import imageproc
from .i18n import tr
from .model import ImageEdits

PREVIEW_SIDE = 1400


class CropView(QWidget):
    """Görseli gösterir; fare ile sürükleyerek kırpma alanı seçilir."""

    cropChanged = Signal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.pix = QPixmap()
        self.crop = [0.0, 0.0, 0.0, 0.0]
        self._drag = None
        self.setMinimumSize(560, 400)
        self.setCursor(Qt.CrossCursor)

    def set_pixmap(self, pm: QPixmap):
        self.pix = pm
        self.update()

    def set_crop(self, c):
        self.crop = list(c)
        self.update()

    def _img_rect(self) -> QRectF:
        if self.pix.isNull():
            return QRectF()
        s = min(self.width() / self.pix.width(), self.height() / self.pix.height())
        w, h = self.pix.width() * s, self.pix.height() * s
        return QRectF((self.width() - w) / 2, (self.height() - h) / 2, w, h)

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(30, 30, 30))
        r = self._img_rect()
        if r.isNull():
            return
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.drawPixmap(r, self.pix, QRectF(self.pix.rect()))
        l, t, rr, b = self.crop
        cr = QRectF(r.x() + r.width() * l, r.y() + r.height() * t,
                    r.width() * (1 - l - rr), r.height() * (1 - t - b))
        shade = QColor(0, 0, 0, 150)
        p.fillRect(QRectF(r.left(), r.top(), r.width(), cr.top() - r.top()), shade)
        p.fillRect(QRectF(r.left(), cr.bottom(), r.width(), r.bottom() - cr.bottom()), shade)
        p.fillRect(QRectF(r.left(), cr.top(), cr.left() - r.left(), cr.height()), shade)
        p.fillRect(QRectF(cr.right(), cr.top(), r.right() - cr.right(), cr.height()), shade)
        p.setPen(QPen(QColor("#4fc3f7"), 2, Qt.DashLine))
        p.drawRect(cr)

    def _norm(self, pos: QPointF):
        r = self._img_rect()
        x = min(max((pos.x() - r.x()) / r.width(), 0.0), 1.0)
        y = min(max((pos.y() - r.y()) / r.height(), 0.0), 1.0)
        return x, y

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and not self._img_rect().isNull():
            self._drag = self._norm(e.position())

    def mouseMoveEvent(self, e):
        if self._drag is None:
            return
        x0, y0 = self._drag
        x1, y1 = self._norm(e.position())
        if abs(x1 - x0) < 0.01 or abs(y1 - y0) < 0.01:
            return
        self.crop = [min(x0, x1), min(y0, y1), 1 - max(x0, x1), 1 - max(y0, y1)]
        self.update()
        self.cropChanged.emit(self.crop)

    def mouseReleaseEvent(self, e):
        self._drag = None

    def mouseDoubleClickEvent(self, e):
        self.crop = [0.0, 0.0, 0.0, 0.0]
        self.update()
        self.cropChanged.emit(self.crop)


class ImageEditDialog(QDialog):
    def __init__(self, path: str, edits: ImageEdits, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Görsel Düzenle"))
        self.resize(1100, 680)
        self.edits = copy.deepcopy(edits)
        try:
            self.base = imageproc.load_pil(path, PREVIEW_SIDE)
        except Exception:
            self.base = None

        self.view = CropView()
        self.view.cropChanged.connect(self._crop_from_view)

        side = QVBoxLayout()
        # Döndür / çevir
        g1 = QGroupBox(tr("Döndür / Çevir"))
        h = QHBoxLayout(g1)
        b_l = QPushButton("⟲ 90°"); b_l.clicked.connect(lambda: self._rotate(-90))
        b_r = QPushButton("⟳ 90°"); b_r.clicked.connect(lambda: self._rotate(90))
        self.cb_h = QCheckBox(tr("Yatay çevir")); self.cb_v = QCheckBox(tr("Dikey çevir"))
        for w in (b_l, b_r, self.cb_h, self.cb_v):
            h.addWidget(w)
        self.cb_h.toggled.connect(self._changed); self.cb_v.toggled.connect(self._changed)
        side.addWidget(g1)

        # Kırpma
        g2 = QGroupBox(tr("Kırpma (%)  -  önizlemede fareyle sürükleyin, çift tık sıfırlar"))
        f2 = QFormLayout(g2)
        self.crop_spins = []
        for label in (tr("Sol"), tr("Üst"), tr("Sağ"), tr("Alt")):
            s = QDoubleSpinBox(); s.setRange(0, 95); s.setDecimals(1); s.setSuffix(" %")
            s.valueChanged.connect(self._crop_from_spins)
            f2.addRow(label, s)
            self.crop_spins.append(s)
        side.addWidget(g2)

        # Renk
        g3 = QGroupBox(tr("Renk ve Ton"))
        f3 = QFormLayout(g3)
        self.sliders = {}
        for key, label in (("brightness", tr("Parlaklık")), ("contrast", tr("Kontrast")),
                           ("saturation", tr("Doygunluk")), ("sharpness", tr("Keskinlik"))):
            row = QHBoxLayout()
            sl = QSlider(Qt.Horizontal); sl.setRange(0, 200)
            val = QLabel("100%"); val.setMinimumWidth(42)
            sl.valueChanged.connect(lambda v, lab=val: lab.setText(f"{v}%"))
            sl.valueChanged.connect(self._changed)
            row.addWidget(sl); row.addWidget(val)
            w = QWidget(); w.setLayout(row)
            f3.addRow(label, w)
            self.sliders[key] = sl
        side.addWidget(g3)

        reset = QPushButton(tr("Tümünü Sıfırla")); reset.clicked.connect(self._reset)
        side.addWidget(reset)
        side.addStretch(1)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText(tr("Uygula"))
        bb.button(QDialogButtonBox.Cancel).setText(tr("İptal"))
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        side.addWidget(bb)

        lay = QHBoxLayout(self)
        lay.addWidget(self.view, 3)
        sw = QWidget(); sw.setLayout(side); sw.setMaximumWidth(380)
        lay.addWidget(sw, 1)

        self._timer = QTimer(self, singleShot=True, interval=60)
        self._timer.timeout.connect(self._refresh)
        self._loading = False
        self._load_ui()

    # --- arayüz <-> veri ------------------------------------------------
    def _load_ui(self):
        self._loading = True
        e = self.edits
        self.cb_h.setChecked(e.flip_h); self.cb_v.setChecked(e.flip_v)
        for s, v in zip(self.crop_spins, e.crop):
            s.setValue(v * 100)
        for k, sl in self.sliders.items():
            sl.setValue(int(round(getattr(e, k) * 100)))
        self.view.set_crop(e.crop)
        self._loading = False
        self._refresh()

    def _changed(self, *_):
        if self._loading:
            return
        e = self.edits
        e.flip_h = self.cb_h.isChecked(); e.flip_v = self.cb_v.isChecked()
        for k, sl in self.sliders.items():
            setattr(e, k, sl.value() / 100.0)
        self._timer.start()

    def _rotate(self, d):
        self.edits.rotation = (self.edits.rotation + d) % 360
        self.edits.crop = [0.0, 0.0, 0.0, 0.0]   # döndürünce kırpma sıfırlanır
        self._load_ui()

    def _crop_from_spins(self, *_):
        if self._loading:
            return
        self.edits.crop = [s.value() / 100.0 for s in self.crop_spins]
        self.view.set_crop(self.edits.crop)

    def _crop_from_view(self, c):
        self.edits.crop = [round(x, 4) for x in c]
        self._loading = True
        for s, v in zip(self.crop_spins, c):
            s.setValue(v * 100)
        self._loading = False

    def _reset(self):
        self.edits = ImageEdits()
        self._load_ui()

    def _refresh(self):
        if self.base is None:
            return
        img = imageproc.apply_all(self.base, self.edits, do_crop=False)
        self.view.set_pixmap(QPixmap.fromImage(imageproc.pil_to_qimage(img)))

    def result_edits(self) -> ImageEdits:
        return self.edits
