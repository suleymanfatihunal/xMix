"""Playlist penceresi: girişlerden istediklerini seçip sıraya koy, süre ve geçiş belirle, otomatik oynat."""
from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QFont, QIcon
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog,
                               QDoubleSpinBox, QGroupBox, QHBoxLayout, QHeaderView,
                               QLabel, QListWidget, QListWidgetItem, QPushButton,
                               QSplitter, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget)

from .i18n import tr
from .model import TRANSITIONS
from .widgets import ITEM_MIME, make_thumb

ICON = QSize(96, 54)
KIND_TR = {"image": "Görsel", "video": "Video", "color": "Renk", "document": "Belge", "audio": "Ses",
           "title": "Yazı", "clock": "Saat", "camera": "Kamera", "screen": "Ekran"}


class PlaylistWindow(QDialog):
    def __init__(self, main):
        super().__init__(main)
        self.main = main
        self.setWindowTitle("Playlist")
        self.resize(1100, 640)
        self._building = False

        # --- kontrol çubuğu
        top = QHBoxLayout()
        self.b_start = QPushButton(tr("▶  Başlat")); self.b_start.clicked.connect(lambda: main.pl_start(self._sel_row()))
        self.b_start.setStyleSheet("background:#1f6f3a;font-weight:bold;padding:6px 14px;")
        self.b_stop = QPushButton(tr("■  Durdur")); self.b_stop.clicked.connect(main.pl_stop)
        self.b_stop.setStyleSheet("background:#8a1c1c;font-weight:bold;padding:6px 14px;")
        b_prev = QPushButton(tr("⏮ Önceki")); b_prev.clicked.connect(lambda: main.pl_step(-1))
        b_next = QPushButton(tr("Sonraki ⏭")); b_next.clicked.connect(lambda: main.pl_step(1))
        self.cb_loop = QCheckBox(tr("Döngü (sona gelince başa dön)"))
        self.cb_loop.toggled.connect(self._opts)
        self.cb_autostart = QCheckBox(tr("Proje açılınca otomatik başlat"))
        self.cb_autostart.toggled.connect(self._opts)
        self.status = QLabel()
        f = QFont(); f.setBold(True); self.status.setFont(f)
        for w in (self.b_start, self.b_stop, b_prev, b_next):
            top.addWidget(w)
        top.addSpacing(12); top.addWidget(self.cb_loop); top.addWidget(self.cb_autostart)
        top.addStretch(1); top.addWidget(self.status)

        # --- sol: tüm girişler
        left = QGroupBox(tr("Tüm girişler"))
        lv = QVBoxLayout(left)
        self.inputs = QListWidget()
        self.inputs.setIconSize(ICON)
        self.inputs.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.inputs.itemDoubleClicked.connect(lambda li: self._add_ids([li.data(Qt.UserRole)]))
        lv.addWidget(QLabel(tr("Seçip “Ekle”ye basın (çift tık = ekle). Ana penceredeki kutucukları\nveya dosyaları bu pencereye sürükleyip de ekleyebilirsiniz.")))
        lv.addWidget(self.inputs, 1)
        hb = QHBoxLayout()
        b_add = QPushButton(tr("Seçilenleri ekle  →")); b_add.clicked.connect(self._add_selected)
        b_all = QPushButton(tr("Tümünü ekle")); b_all.clicked.connect(
            lambda: self._add_ids([it.id for it in main.project.items]))
        hb.addWidget(b_add, 1); hb.addWidget(b_all)
        lv.addLayout(hb)

        # --- sağ: playlist
        right = QGroupBox(tr("Playlist (yukarıdan aşağı sırayla oynar)"))
        rv = QVBoxLayout(right)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([tr("Giriş"), tr("Tür"), tr("Süre"), tr("Geçiş")])
        self.table.setIconSize(ICON)
        self.table.verticalHeader().setDefaultSectionSize(ICON.height() + 8)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.Stretch)
        for c in (1, 2, 3):
            hh.setSectionResizeMode(c, QHeaderView.ResizeToContents)
        self.table.cellDoubleClicked.connect(lambda r, c: main.pl_start(r) if c in (0, 1) else None)
        rv.addWidget(QLabel(tr("Çift tık: o öğeden başlat  ·  Süre: görsel/renk için saniye, belge için sayfa başına")))
        rv.addWidget(self.table, 1)
        hb2 = QHBoxLayout()
        for text, fn in ((tr("▲ Yukarı"), lambda: self._move(-1)), (tr("▼ Aşağı"), lambda: self._move(1)),
                         (tr("Kaldır"), self._remove), (tr("Temizle"), self._clear)):
            b = QPushButton(text); b.clicked.connect(fn); hb2.addWidget(b)
        hb2.addStretch(1)
        hb2.addWidget(QLabel(tr("Yeni eklenenlerin süresi:")))
        self.def_dur = QDoubleSpinBox(); self.def_dur.setRange(0.5, 36000); self.def_dur.setSuffix(tr(" sn"))
        self.def_dur.valueChanged.connect(self._opts)
        hb2.addWidget(self.def_dur)
        rv.addLayout(hb2)

        self.setAcceptDrops(True)
        self.table.setAcceptDrops(False)
        self.table.viewport().setAcceptDrops(False)
        split = QSplitter(Qt.Horizontal)
        split.addWidget(left); split.addWidget(right)
        split.setSizes([360, 740])
        v = QVBoxLayout(self)
        v.addLayout(top)
        v.addWidget(split, 1)
        self.refresh()

    # --- sürükle-bırak: kutucuk veya dosya bırakılınca playlist'e ekle
    def dragEnterEvent(self, e):
        if e.mimeData().hasFormat(ITEM_MIME) or e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dragMoveEvent(self, e):
        e.acceptProposedAction()

    def dropEvent(self, e):
        md = e.mimeData()
        if md.hasFormat(ITEM_MIME):
            self._add_ids([bytes(md.data(ITEM_MIME)).decode()])
        elif md.hasUrls():
            before = {it.id for it in self.main.project.items}
            self.main.add_files([u.toLocalFile() for u in md.urls() if u.isLocalFile()])
            self._add_ids([it.id for it in self.main.project.items if it.id not in before])
        e.acceptProposedAction()

    # ------------------------------------------------------------------
    @property
    def pl(self):
        return self.main.project.playlist

    def _sel_row(self):
        rows = sorted({i.row() for i in self.table.selectedIndexes()})
        return rows[0] if rows else None

    def _opts(self, *_):
        if self._building:
            return
        p = self.main.project
        p.loop_playlist = self.cb_loop.isChecked()
        p.auto_advance = self.cb_autostart.isChecked()
        p.default_duration = self.def_dur.value()
        self.main._mark_dirty()
        self.main._pl_ui()

    def _changed(self):
        self.main._mark_dirty()
        self.main._pl_ui()
        self.refresh()

    def _add_ids(self, ids):
        dur = self.main.project.default_duration
        for iid in ids:
            it = self.main._item(iid) if iid else None
            if it is None:
                continue
            # "Yeni eklenenlerin süresi": görsel/renk/belge vb. bu süreyle eklenir (video/ses sonuna kadar oynar)
            d = None if it.kind in ("video", "audio") else dur
            self.pl.append({"id": iid, "duration": d, "transition": None})
        self._changed()
        self.table.scrollToBottom()

    def _add_selected(self):
        self._add_ids([li.data(Qt.UserRole) for li in self.inputs.selectedItems()])

    def _move(self, d):
        r = self._sel_row()
        if r is None:
            return
        n = r + d
        if 0 <= n < len(self.pl):
            self.pl[r], self.pl[n] = self.pl[n], self.pl[r]
            if self.main.pl_pos == r:
                self.main.pl_pos = n
            elif self.main.pl_pos == n:
                self.main.pl_pos = r
            self._changed()
            self.table.selectRow(n)

    def _remove(self):
        rows = sorted({i.row() for i in self.table.selectedIndexes()}, reverse=True)
        for r in rows:
            del self.pl[r]
            if self.main.pl_pos > r:
                self.main.pl_pos -= 1
            elif self.main.pl_pos == r:
                self.main.pl_pos = -1
        self._changed()

    def _clear(self):
        self.main.pl_stop()
        self.pl.clear()
        self.main.pl_pos = -1
        self._changed()

    # ------------------------------------------------------------------
    def refresh(self):
        self._building = True
        m, p = self.main, self.main.project
        self.cb_loop.setChecked(p.loop_playlist)
        self.cb_autostart.setChecked(p.auto_advance)
        self.def_dur.setValue(p.default_duration)
        # sol liste
        self.inputs.clear()
        for i, it in enumerate(p.items):
            li = QListWidgetItem(QIcon(make_thumb(it, ICON)), f"{i + 1}. {it.name}")
            li.setData(Qt.UserRole, it.id)
            self.inputs.addItem(li)
        # tablo
        sel = self._sel_row()
        self.table.setRowCount(0)
        self.table.setRowCount(len(self.pl))
        for r, e in enumerate(self.pl):
            it = m._item(e["id"])
            if it is None:
                continue
            name = QTableWidgetItem(QIcon(make_thumb(it, ICON)), f"{r + 1}.  {it.name}")
            self.table.setItem(r, 0, name)
            self.table.setItem(r, 1, QTableWidgetItem(tr(KIND_TR.get(it.kind, it.kind))))
            if it.kind in ("video", "audio"):
                lab = QTableWidgetItem((tr("video sonuna kadar") if it.kind == "video" else tr("ses sonuna kadar"))
                                       + (tr(" (döngü!)") if it.loop else ""))
                self.table.setItem(r, 2, lab)
            else:
                sp = QDoubleSpinBox(); sp.setRange(0.5, 36000); sp.setSuffix(tr(" sn"))
                sp.setValue(e["duration"] if e.get("duration") else it.duration)
                sp.valueChanged.connect(lambda v, e=e: self._set(e, "duration", v))
                self.table.setCellWidget(r, 2, sp)
            cb = QComboBox()
            cb.addItem(tr("Hızlı Geçiş (varsayılan)"), None)
            for k, v in TRANSITIONS:
                cb.addItem(tr(v), k)
            cb.setCurrentIndex(max(0, cb.findData(e.get("transition"))))
            cb.currentIndexChanged.connect(lambda _i, e=e, cb=cb: self._set(e, "transition", cb.currentData()))
            self.table.setCellWidget(r, 3, cb)
        if sel is not None and sel < len(self.pl):
            self.table.selectRow(sel)
        self._building = False
        self.sync()

    def _set(self, e, key, val):
        if self._building:
            return
        e[key] = val
        self.main._mark_dirty()
        if key == "duration" and self.main.pl_running and 0 <= self.main.pl_pos < len(self.pl) \
                and self.pl[self.main.pl_pos] is e:
            self.main._schedule_auto(self.main._item(e["id"]))

    def sync(self):
        """Çalan satırı vurgula, durum yazısını güncelle."""
        m = self.main
        playing = m.pl_pos if m.pl_running else -1
        for r in range(self.table.rowCount()):
            it = self.table.item(r, 0)
            if it is None:
                continue
            if r == m.pl_pos:
                it.setBackground(QColor("#2e9e44") if m.pl_running else QColor("#555"))
            else:
                it.setBackground(QColor(0, 0, 0, 0))
        n = len(self.pl)
        if not n:
            self.status.setText(tr("Playlist boş: soldan giriş ekleyin"))
        elif m.pl_running:
            self.status.setText("● " + tr("ÇALIYOR") + f"  {playing + 1} / {n}")
            self.status.setStyleSheet("color:#4cd964;")
        else:
            self.status.setText(tr("Durduruldu  ({n} öğe)").format(n=n))
            self.status.setStyleSheet("color:#bbb;")
        self.b_start.setEnabled(n > 0 and not m.pl_running)
        self.b_stop.setEnabled(m.pl_running)
