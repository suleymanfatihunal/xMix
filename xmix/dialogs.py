"""Yeni giriş ve ayar pencereleri: yazı / alt bant, saat / geri sayım, kamera ve ekran yakalama,
ek çıkışlar ve telefondan uzaktan kumanda."""
from __future__ import annotations

import copy
from urllib.parse import quote

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QFont, QGuiApplication, QPixmap
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QDialog, QDialogButtonBox,
                               QFontComboBox, QFormLayout, QGroupBox, QHBoxLayout, QLabel,
                               QLineEdit, QPlainTextEdit, QPushButton, QSlider, QSpinBox,
                               QTimeEdit, QVBoxLayout, QWidget)

from . import qr, sources, titles
from .i18n import tr
from .model import CLOCK_MODES, FIT_MODES, TITLE_STYLES, MediaItem
from .widgets import ColorFxBox


def _buttons(dlg) -> QDialogButtonBox:
    bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    bb.button(QDialogButtonBox.Ok).setText(tr("Tamam"))
    bb.button(QDialogButtonBox.Cancel).setText(tr("İptal"))
    bb.accepted.connect(dlg.accept)
    bb.rejected.connect(dlg.reject)
    return bb


class ColorButton(QPushButton):
    def __init__(self, color: str, on_change):
        super().__init__()
        self._color = color
        self._on_change = on_change
        self.setFixedWidth(70)
        self.clicked.connect(self._pick)
        self._paint()

    def _paint(self):
        self.setStyleSheet(f"background:{self._color};border:1px solid #888;min-height:18px;")

    def _pick(self):
        c = QColorDialog.getColor(QColor(self._color), self, tr("Renk seç"))
        if c.isValid():
            self._color = c.name()
            self._paint()
            self._on_change()

    def color(self) -> str:
        return self._color


class TitleDialog(QDialog):
    """Yazı / alt bant ve saat / geri sayım girişi düzenleyici (canlı önizlemeli)."""

    def __init__(self, item: MediaItem, parent=None):
        super().__init__(parent)
        self.item = item
        self.work = copy.deepcopy(item)
        is_clock = item.kind == "clock"
        self.setWindowTitle(tr("Saat / Geri Sayım") if is_clock else tr("Yazı / Alt Bant"))
        self.resize(900, 560)
        root = QHBoxLayout(self)
        f = QFormLayout()
        left = QWidget(); left.setLayout(f); left.setMinimumWidth(380)
        self.name = QLineEdit(item.name)
        f.addRow(tr("Giriş adı:"), self.name)
        if is_clock:
            self.mode = QComboBox()
            for k, v in CLOCK_MODES:
                self.mode.addItem(tr(v), k)
            self.mode.setCurrentIndex(max(0, self.mode.findData(item.clock_mode)))
            self.mode.currentIndexChanged.connect(self._changed)
            f.addRow(tr("Tür:"), self.mode)
            self.count = QTimeEdit(); self.count.setDisplayFormat("HH:mm:ss")
            from PySide6.QtCore import QTime
            secs = max(0, int(item.count_secs))
            self.count.setTime(QTime(min(23, secs // 3600), (secs % 3600) // 60, secs % 60))
            self.count.timeChanged.connect(self._changed)
            f.addRow(tr("Geri sayım süresi:"), self.count)
            self.end_text = QLineEdit(item.end_text); self.end_text.setPlaceholderText(tr("ör. Başlıyoruz!"))
            self.end_text.textChanged.connect(self._changed)
            f.addRow(tr("Bitince yazı:"), self.end_text)
            self.secs = QCheckBox(tr("Saniyeleri göster")); self.secs.setChecked(item.show_seconds)
            self.secs.toggled.connect(self._changed)
            f.addRow("", self.secs)
            self.text = QLineEdit(item.text); self.text.setPlaceholderText(tr("ör. Programın başlamasına"))
            self.text.textChanged.connect(self._changed)
            f.addRow(tr("Etiket (alt satır):"), self.text)
        else:
            self.text = QPlainTextEdit(item.text); self.text.setFixedHeight(70)
            self.text.textChanged.connect(self._changed)
            f.addRow(tr("Yazı:"), self.text)
            self.sub = QLineEdit(item.subtext); self.sub.setPlaceholderText(tr("ör. unvan veya açıklama (isteğe bağlı)"))
            self.sub.textChanged.connect(self._changed)
            f.addRow(tr("Alt satır:"), self.sub)
        self.style = QComboBox()
        for k, v in TITLE_STYLES:
            self.style.addItem(tr(v), k)
        self.style.setCurrentIndex(max(0, self.style.findData(item.style)))
        self.style.currentIndexChanged.connect(self._changed)
        f.addRow(tr("Yerleşim:"), self.style)
        self.font = QFontComboBox(); self.font.setCurrentFont(QFont(item.font))
        self.font.currentFontChanged.connect(self._changed)
        f.addRow(tr("Yazı tipi:"), self.font)
        row = QHBoxLayout()
        self.size = QSpinBox(); self.size.setRange(2, 60); self.size.setSuffix(" %"); self.size.setValue(item.font_size)
        self.size.setToolTip(tr("Yazı yüksekliği, ekran yüksekliğinin yüzdesi"))
        self.size.valueChanged.connect(self._changed)
        self.bold = QCheckBox(tr("Kalın")); self.bold.setChecked(item.bold); self.bold.toggled.connect(self._changed)
        row.addWidget(self.size); row.addWidget(self.bold); row.addStretch(1)
        f.addRow(tr("Boyut:"), self._wrap(row))
        row = QHBoxLayout()
        self.c_text = ColorButton(item.text_color, self._changed)
        self.c_bg = ColorButton(item.bg_color, self._changed)
        row.addWidget(QLabel(tr("Yazı rengi"))); row.addWidget(self.c_text); row.addSpacing(10)
        row.addWidget(QLabel(tr("Arka plan"))); row.addWidget(self.c_bg); row.addStretch(1)
        f.addRow(tr("Renkler:"), self._wrap(row))
        self.opacity = QSlider(Qt.Horizontal); self.opacity.setRange(0, 100); self.opacity.setValue(item.bg_opacity)
        self.opacity.valueChanged.connect(self._changed)
        f.addRow(tr("Arka plan saydamlığı:"), self.opacity)
        tip = QLabel(tr("İpucu: ▣ düğmesiyle bu girişi yayındaki görüntünün üstüne bindirebilirsiniz\n"
                        "(üst katman). Tam ekran yayına alındığında arka plan rengi kullanılır."))
        tip.setWordWrap(True); tip.setStyleSheet("color:#aaa;")
        f.addRow(tip)
        f.addRow(_buttons(self))
        root.addWidget(left)
        rv = QVBoxLayout()
        self.ov = QCheckBox(tr("Önizlemeyi üst katman olarak göster (resmin üstünde)"))
        self.ov.toggled.connect(self._render)
        rv.addWidget(self.ov)
        self.preview = QLabel(); self.preview.setMinimumSize(480, 270); self.preview.setAlignment(Qt.AlignCenter)
        from PySide6.QtWidgets import QSizePolicy
        self.preview.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        rv.addWidget(self.preview, 1)
        root.addLayout(rv, 1)
        self.state = titles.ClockState()
        self._t = QTimer(self, interval=500); self._t.timeout.connect(self._render); self._t.start()
        self._changed()

    @staticmethod
    def _wrap(layout):
        layout.setContentsMargins(0, 0, 0, 0)
        w = QWidget(); w.setLayout(layout)
        from PySide6.QtWidgets import QSizePolicy
        w.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        return w

    def _collect(self, it: MediaItem):
        it.name = self.name.text().strip() or it.name
        if it.kind == "clock":
            it.clock_mode = self.mode.currentData()
            t = self.count.time()
            it.count_secs = t.hour() * 3600 + t.minute() * 60 + t.second()
            it.end_text = self.end_text.text()
            it.show_seconds = self.secs.isChecked()
            it.text = self.text.text()
            self.count.setEnabled(it.clock_mode == "countdown")
            self.end_text.setEnabled(it.clock_mode == "countdown")
        else:
            it.text = self.text.toPlainText()
            it.subtext = self.sub.text()
        it.style = self.style.currentData()
        it.font = self.font.currentFont().family()
        it.font_size = self.size.value()
        it.bold = self.bold.isChecked()
        it.text_color = self.c_text.color()
        it.bg_color = self.c_bg.color()
        it.bg_opacity = self.opacity.value()

    def _changed(self, *_):
        self._collect(self.work)
        self.state.restart()
        self._render()

    def _render(self, *_):
        W, H = 960, 540
        ov = self.ov.isChecked()
        img = titles.render(self.work, W, H, ov, self.state)
        pm = QPixmap(W, H)
        if ov:  # şeffaf yazının altında örnek bir görüntü
            from PySide6.QtGui import QLinearGradient, QPainter
            pm.fill(QColor("#335"))
            p = QPainter(pm)
            g = QLinearGradient(0, 0, W, H); g.setColorAt(0, QColor("#2c5364")); g.setColorAt(1, QColor("#0f2027"))
            p.fillRect(pm.rect(), g)
            p.drawImage(0, 0, img)
            p.end()
        else:
            pm = QPixmap.fromImage(img)
        self.preview.setPixmap(pm.scaled(self.preview.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._render()

    def apply(self):
        self._collect(self.item)


class SourceDialog(QDialog):
    """Kamera / capture kartı veya ekran / pencere yakalama girişi seçimi."""

    def __init__(self, item: MediaItem, parent=None, on_fx=None, new=False):
        super().__init__(parent)
        self.item = item
        is_cam = item.kind == "camera"
        self.setWindowTitle(tr("Kamera / Capture Kartı") if is_cam else tr("Ekran Yakalama"))
        self.resize(520, 0)
        f = QFormLayout(self)
        self.name = QLineEdit(item.name)
        f.addRow(tr("Giriş adı:"), self.name)
        self.dev = QComboBox()
        self.audio = None
        if is_cam:
            cams = sources.cameras()
            for cid, name in cams:
                self.dev.addItem(name, cid)
            if not cams:
                self.dev.addItem(tr("(kamera bulunamadı)"), "")
            i = self.dev.findData(item.device)
            if i < 0:
                i = self.dev.findText(item.device)
            self.dev.setCurrentIndex(max(0, i))
            f.addRow(tr("Kamera / capture kartı:"), self.dev)
            self.audio = QComboBox()
            self.audio.addItem(tr("(ses yok)"), "")
            for aid, name in sources.audio_inputs():
                self.audio.addItem(name, aid)
            self.audio.setCurrentIndex(max(0, self.audio.findData(item.audio_device)))
            self.audio.setToolTip(tr("Capture kartının veya mikrofonun sesi, giriş yayındayken hoparlörden verilir"))
            f.addRow(tr("Ses girişi:"), self.audio)
            f.addRow("", QLabel(tr("Not: Mikrofon seçerseniz hoparlörden geri besleme (çınlama) olabilir.")))
        else:
            self.src = QComboBox()
            self.src.addItem(tr("Bütün ekran"), "screen")
            self.src.addItem(tr("Tek pencere"), "window")
            self.src.setCurrentIndex(max(0, self.src.findData(item.source)))
            self.src.currentIndexChanged.connect(self._fill_targets)
            f.addRow(tr("Yakala:"), self.src)
            f.addRow(tr("Kaynak:"), self.dev)
            b = QPushButton(tr("Listeyi yenile")); b.clicked.connect(self._fill_targets)
            f.addRow("", b)
            f.addRow("", QLabel(tr("Çıkışın gösterildiği ekranı yakalarsanız görüntü kendi içinde tekrar eder.")))
            self._fill_targets()
        self.fit = QComboBox()
        for k, v in FIT_MODES:
            self.fit.addItem(tr(v), k)
        self.fit.setCurrentIndex(max(0, self.fit.findData(item.fit)))
        f.addRow(tr("Ekrana yerleşim:"), self.fit)
        self.fx = None
        if not new:
            g = QGroupBox(tr("Renk düzeltme"))
            gl = QVBoxLayout(g)
            self.fx = ColorFxBox(item, on_fx)
            gl.addWidget(self.fx)
            f.addRow(g)
            self.rejected.connect(self.fx.revert)
        f.addRow(_buttons(self))

    def _fill_targets(self, *_):
        self.dev.clear()
        if self.src.currentData() == "window":
            for w in sources.windows():
                self.dev.addItem(w, w)
            if self.dev.count() == 0:
                self.dev.addItem(tr("(pencere bulunamadı)"), "")
        else:
            for i, s in enumerate(QGuiApplication.screens()):
                g = s.geometry()
                self.dev.addItem(f"{i + 1}: {s.name()} {g.width()}x{g.height()}", s.name())
        i = self.dev.findData(self.item.device)
        self.dev.setCurrentIndex(max(0, i))

    def apply(self):
        it = self.item
        if self.item.kind == "screen":
            it.source = self.src.currentData()
        it.device = self.dev.currentData() or ""
        if self.audio is not None:
            it.audio_device = self.audio.currentData() or ""
        it.fit = self.fit.currentData()
        default = self.dev.currentText() if it.device else it.name
        it.name = self.name.text().strip() or default


class OutputsDialog(QDialog):
    """Ek çıkış ekranları: yayın veya önizleme, istenen monitörde tam ekran."""

    MAX = 3

    def __init__(self, main):
        super().__init__(main)
        self.main = main
        self.setWindowTitle(tr("Çıkışlar"))
        v = QVBoxLayout(self)
        v.addWidget(QLabel(tr("Ana çıkış üst çubuktaki “Çıkış ekranı” ve TAM EKRAN (F11) ile açılır.\n"
                              "Buradan aynı anda başka ekranlara da (ör. sahne monitörü, ikinci projeksiyon) çıkış verin.")))
        self.rows = []
        for i in range(self.MAX):
            g = QGroupBox(tr("Ek çıkış {n}").format(n=i + 2))
            h = QHBoxLayout(g)
            on = QCheckBox(tr("Açık"))
            scr = QComboBox(); scr.setMinimumWidth(240)
            src = QComboBox()
            src.addItem(tr("Yayın (program)"), "program")
            src.addItem(tr("Önizleme"), "preview")
            h.addWidget(on); h.addWidget(QLabel(tr("Ekran:"))); h.addWidget(scr, 1)
            h.addWidget(QLabel(tr("Gösterilen:"))); h.addWidget(src)
            v.addWidget(g)
            self.rows.append((on, scr, src))
        b = QPushButton(tr("Kapat")); b.clicked.connect(self.accept)
        v.addWidget(b, 0, Qt.AlignRight)
        self.reload()
        for on, scr, src in self.rows:
            on.toggled.connect(self._apply)
            scr.currentIndexChanged.connect(self._apply)
            src.currentIndexChanged.connect(self._apply)

    def reload(self):
        cfg = self.main.project.extra_outputs
        screens = QGuiApplication.screens()
        for i, (on, scr, src) in enumerate(self.rows):
            for w in (on, scr, src):
                w.blockSignals(True)
            scr.clear()
            for j, s in enumerate(screens):
                g = s.geometry()
                scr.addItem(f"{j + 1}: {s.name()} {g.width()}x{g.height()}")
            c = cfg[i] if i < len(cfg) else {}
            on.setChecked(bool(c.get("enabled")))
            scr.setCurrentIndex(max(0, min(int(c.get("screen", min(i + 1, len(screens) - 1))), len(screens) - 1)))
            src.setCurrentIndex(max(0, src.findData(c.get("source", "program"))))
            for w in (on, scr, src):
                w.blockSignals(False)

    def _apply(self, *_):
        cfg = [{"enabled": on.isChecked(), "screen": scr.currentIndex(), "source": src.currentData()}
               for on, scr, src in self.rows]
        self.main.set_extra_outputs(cfg)


class RemoteDialog(QDialog):
    """Telefondan / tabletten web tarayıcısıyla kumanda ayarları."""

    def __init__(self, main):
        super().__init__(main)
        self.main = main
        srv = main.remote
        self.setWindowTitle(tr("Uzaktan Kumanda (telefon / tablet)"))
        f = QFormLayout(self)
        f.addRow(QLabel(tr("Aynı Wi-Fi / ağdaki telefon veya tabletin tarayıcısından xMix'i yönetin:\n"
                           "önizlemeye alma, yayına alma, geçişler, siyah ekran, playlist ve üst katmanlar.")))
        self.on = QCheckBox(tr("Uzaktan kumandayı aç")); self.on.setChecked(srv.is_running())
        f.addRow("", self.on)
        self.port = QSpinBox(); self.port.setRange(1024, 65535); self.port.setValue(srv.port)
        f.addRow(tr("Port:"), self.port)
        self.pin = QLineEdit(srv.pin); self.pin.setPlaceholderText(tr("boş = şifresiz"))
        self.pin.setMaxLength(12)
        f.addRow(tr("PIN (isteğe bağlı):"), self.pin)
        self.info = QLabel(); self.info.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.info.setWordWrap(True)
        f.addRow(self.info)
        # QR kod: telefon kamerasıyla okutunca kumanda doğrudan açılır
        self.addr = QComboBox(); self.addr.currentIndexChanged.connect(self._show_qr)
        self.addr_row = QLabel(tr("Adres:"))
        f.addRow(self.addr_row, self.addr)
        self.qr = QLabel(); self.qr.setAlignment(Qt.AlignCenter)
        self.qr_hint = QLabel(tr("Telefonun kamerasıyla QR kodu okutun.")); self.qr_hint.setAlignment(Qt.AlignCenter)
        f.addRow(self.qr)
        f.addRow(self.qr_hint)
        f.addRow(QLabel(tr("Windows güvenlik duvarı izin isterse “Özel ağlar” için izin verin.")))
        b = QPushButton(tr("Kapat")); b.clicked.connect(self.accept)
        f.addRow(b)
        self.on.toggled.connect(self._apply)
        self.port.editingFinished.connect(self._apply)
        self.pin.editingFinished.connect(self._apply)
        self._urls: list[str] = []
        self._qr_key = None
        self._show_info()
        # IP adresi değişirse (Wi-Fi değişimi, DHCP vb.) adres ve QR kod kendiliğinden yenilensin
        self._watch = QTimer(self); self._watch.timeout.connect(self._check_urls); self._watch.start(2000)

    def _check_urls(self):
        if self.main.remote.is_running() and self.main.remote.urls() != self._urls:
            self._show_info()

    def _apply(self, *_):
        ok = self.main.set_remote(self.on.isChecked(), self.port.value(), self.pin.text().strip())
        if self.on.isChecked() and not ok:
            self.on.blockSignals(True); self.on.setChecked(False); self.on.blockSignals(False)
        self._show_info()

    def _show_info(self):
        srv = self.main.remote
        running = srv.is_running()
        self._urls = srv.urls() if running else []
        if running:
            urls = "<br>".join(f"<b>{u}</b>" for u in self._urls)
            self.info.setText(tr("Açık. Telefonda şu adresi açın:") + "<br>" + urls)
        else:
            err = srv.last_error
            self.info.setText(tr("Kapalı.") + (f"<br><span style='color:#f77'>{err}</span>" if err else ""))
        prev = self.addr.currentText()
        self.addr.blockSignals(True)
        self.addr.clear()
        self.addr.addItems(self._urls)
        if prev in self._urls:
            self.addr.setCurrentText(prev)
        self.addr.blockSignals(False)
        many = len(self._urls) > 1
        self.addr_row.setVisible(many); self.addr.setVisible(many)
        self._show_qr()

    def _show_qr(self, *_):
        srv = self.main.remote
        url = self.addr.currentText() if srv.is_running() else ""
        if url and srv.pin:
            url += "?pin=" + quote(srv.pin, safe="")
        self.qr.setVisible(bool(url)); self.qr_hint.setVisible(bool(url))
        if url and url != self._qr_key:
            self.qr.setPixmap(qr_pixmap(url, 220))
            self.qr.setToolTip(url)
        self._qr_key = url
        self.adjustSize()


def qr_pixmap(text: str, size: int) -> QPixmap:
    """Metnin QR kodunu beyaz zeminli, kenar boşluklu kare bir resim olarak çizer."""
    from PySide6.QtGui import QPainter
    m = qr.encode(text)
    n = len(m) + 8  # 4 modüllük sessiz kenar
    scale = max(1, size // n)
    pm = QPixmap(n * scale, n * scale)
    pm.fill(Qt.white)
    p = QPainter(pm)
    for r, row in enumerate(m):
        for c, on in enumerate(row):
            if on:
                p.fillRect((c + 4) * scale, (r + 4) * scale, scale, scale, Qt.black)
    p.end()
    return pm
