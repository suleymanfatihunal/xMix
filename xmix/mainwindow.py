"""Ana kontrol penceresi."""
from __future__ import annotations

import os

from PySide6.QtCore import QSettings, QSize, Qt, QTimer
from PySide6.QtGui import (QAction, QColor, QFont, QGuiApplication, QIcon,
                           QKeySequence, QPainter, QPixmap, QShortcut)
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QColorDialog,
                               QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout,
                               QGroupBox, QHBoxLayout, QLabel, QListWidget,
                               QListWidgetItem, QMainWindow, QMessageBox,
                               QPushButton, QSlider, QSpinBox, QSplitter,
                               QVBoxLayout, QWidget)

from . import APP_NAME, __version__, imageproc
from .editor import ImageEditDialog
from .model import (FIT_MODES, IMAGE_EXT, PROJECT_EXT, TRANSITIONS, VIDEO_EXT,
                    MediaItem, Project, media_kind)
from .output import OutputEngine, OutputWindow, SceneView

THUMB = QSize(128, 72)
LIVE_COLOR = QColor(170, 30, 30)


def make_thumb(item: MediaItem) -> QIcon:
    pm = QPixmap(THUMB)
    pm.fill(QColor("black"))
    p = QPainter(pm)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    if item.kind == "color":
        p.fillRect(pm.rect(), QColor(item.color))
    elif not item.exists:
        p.setPen(QColor("#ff6666"))
        p.drawText(pm.rect(), Qt.AlignCenter, "DOSYA YOK")
    elif item.kind == "image":
        img = imageproc.render(item.path, item.edits, max_side=320)
        if not img.isNull():
            s = img.scaled(THUMB, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            p.drawImage((THUMB.width() - s.width()) // 2, (THUMB.height() - s.height()) // 2, s)
    else:
        p.fillRect(pm.rect(), QColor(35, 45, 70))
        p.setPen(QColor("white"))
        f = QFont(); f.setPointSize(20); p.setFont(f)
        p.drawText(pm.rect(), Qt.AlignCenter, "▶")
        f.setPointSize(7); p.setFont(f)
        p.drawText(pm.rect().adjusted(4, 0, 0, -2), Qt.AlignLeft | Qt.AlignBottom, "VİDEO")
    p.end()
    return QIcon(pm)


class PlaylistWidget(QListWidget):
    """Sürükle-bırak ile sıralanabilen, dosya bırakılabilen liste."""

    def __init__(self, main: "MainWindow"):
        super().__init__()
        self.main = main
        self.setIconSize(THUMB)
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setDragDropMode(QAbstractItemView.InternalMove)
        self.setDefaultDropAction(Qt.MoveAction)
        self.setAcceptDrops(True)
        self.setSpacing(2)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
        else:
            super().dragEnterEvent(e)

    def dragMoveEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
        else:
            super().dragMoveEvent(e)

    def dropEvent(self, e):
        if e.mimeData().hasUrls():
            paths = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
            proj = [p for p in paths if p.lower().endswith(PROJECT_EXT)]
            if proj:
                self.main.open_project(proj[0])
            else:
                self.main.add_files(paths)
            e.acceptProposedAction()
        else:
            super().dropEvent(e)
            self.main.sync_order_from_list()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = QSettings("xMix", "xMix")
        self.project = Project()
        self.path: str | None = None
        self.dirty = False
        self.live_id: str | None = None
        self._binding = False

        self.engine = OutputEngine()
        self.engine.itemFinished.connect(self._on_video_finished)
        self.engine.error.connect(lambda m: self.statusBar().showMessage(m, 8000))
        self.output_win = OutputWindow(self.engine)
        self.output_win.escapePressed.connect(self.close_output)

        self.adv_timer = QTimer(self, singleShot=True)
        self.adv_timer.timeout.connect(self.next_item)

        self._build_ui()
        self._build_menus()
        self._binding = True
        self.cb_auto.setChecked(self.project.auto_advance)
        self.cb_loop.setChecked(self.project.loop_playlist)
        self._binding = False
        self._refresh_screens()
        QGuiApplication.instance().screenAdded.connect(lambda *_: self._refresh_screens())
        QGuiApplication.instance().screenRemoved.connect(lambda *_: self._refresh_screens())
        self.resize(1280, 800)
        self._update_title()

    # ================================================================ UI
    def _build_ui(self):
        self.list = PlaylistWidget(self)
        self.list.currentRowChanged.connect(self._bind_props)
        self.list.itemDoubleClicked.connect(lambda *_: self.take_selected())
        self.list.model().rowsMoved.connect(lambda *_: self.sync_order_from_list())

        left = QWidget(); lv = QVBoxLayout(left); lv.setContentsMargins(0, 0, 0, 0)
        lv.addWidget(QLabel("<b>Oynatma Listesi</b>  (dosyaları buraya sürükleyin, çift tık = yayına al)"))
        lv.addWidget(self.list, 1)
        hb = QHBoxLayout()
        for text, fn in (("+ Medya Ekle", self.add_dialog), ("+ Renk", self.add_color),
                         ("Kaldır", self.remove_selected), ("▲", lambda: self.move_selected(-1)),
                         ("▼", lambda: self.move_selected(1))):
            b = QPushButton(text); b.clicked.connect(fn); hb.addWidget(b)
        lv.addLayout(hb)

        # --- Program önizleme + kontroller
        self.preview = SceneView(self.engine)
        self.preview.setMinimumSize(480, 270)
        self.live_label = QLabel("YAYINDA: —")
        self.live_label.setStyleSheet("color:#ff5555;font-weight:bold;")

        ctrl = QHBoxLayout()
        self.btn_prev = QPushButton("⏮ Önceki"); self.btn_prev.clicked.connect(self.prev_item)
        self.btn_take = QPushButton("● YAYINA AL"); self.btn_take.clicked.connect(self.take_selected)
        self.btn_take.setStyleSheet("background:#b71c1c;color:white;font-weight:bold;padding:6px 14px;")
        self.btn_next = QPushButton("Sonraki ⏭"); self.btn_next.clicked.connect(self.next_item)
        self.btn_black = QPushButton("■ Siyah"); self.btn_black.clicked.connect(self.to_black)
        self.btn_pause = QPushButton("⏯ Video Duraklat"); self.btn_pause.clicked.connect(self.engine.toggle_pause)
        for b in (self.btn_prev, self.btn_take, self.btn_next, self.btn_black, self.btn_pause):
            ctrl.addWidget(b)

        opts = QHBoxLayout()
        self.cb_auto = QCheckBox("Otomatik ilerle"); self.cb_auto.toggled.connect(self._opt_changed)
        self.cb_loop = QCheckBox("Listeyi döngüye al"); self.cb_loop.toggled.connect(self._opt_changed)
        opts.addWidget(self.cb_auto); opts.addWidget(self.cb_loop); opts.addStretch(1)

        outbox = QHBoxLayout()
        self.screen_combo = QComboBox(); self.screen_combo.currentIndexChanged.connect(self._screen_changed)
        self.btn_output = QPushButton("Çıkışı Aç (F11)"); self.btn_output.setCheckable(True)
        self.btn_output.toggled.connect(self._toggle_output)
        outbox.addWidget(QLabel("Çıkış ekranı:")); outbox.addWidget(self.screen_combo, 1)
        outbox.addWidget(self.btn_output)

        # --- Özellikler
        props = QGroupBox("Seçili Öğe Ayarları")
        pf = QFormLayout(props)
        self.p_name = QLabel("—"); self.p_name.setWordWrap(True)
        self.p_duration = QDoubleSpinBox(); self.p_duration.setRange(0, 36000); self.p_duration.setSuffix(" sn")
        self.p_duration.setToolTip("Görsel ekranda bu kadar kalır, sonra otomatik geçer. 0 = elle geç.")
        self.p_trans = QComboBox()
        for k, v in TRANSITIONS:
            self.p_trans.addItem(v, k)
        self.p_trans_ms = QSpinBox(); self.p_trans_ms.setRange(0, 10000); self.p_trans_ms.setSingleStep(100); self.p_trans_ms.setSuffix(" ms")
        self.p_fit = QComboBox()
        for k, v in FIT_MODES:
            self.p_fit.addItem(v, k)
        self.p_loop = QCheckBox("Videoyu döngüde oynat")
        self.p_vol = QSlider(Qt.Horizontal); self.p_vol.setRange(0, 100)
        self.btn_edit = QPushButton("🖉 Görseli Düzenle (kırp, döndür, renk)…"); self.btn_edit.clicked.connect(self.edit_selected)
        self.btn_color = QPushButton("Rengi Değiştir…"); self.btn_color.clicked.connect(self.change_color)
        self.btn_apply_all = QPushButton("Geçişi tüm öğelere uygula"); self.btn_apply_all.clicked.connect(self.apply_transition_all)
        pf.addRow("Dosya:", self.p_name)
        pf.addRow("Süre:", self.p_duration)
        pf.addRow("Geçiş:", self.p_trans)
        pf.addRow("Geçiş süresi:", self.p_trans_ms)
        pf.addRow("Ekrana yerleşim:", self.p_fit)
        pf.addRow("", self.p_loop)
        pf.addRow("Ses:", self.p_vol)
        pf.addRow(self.btn_edit)
        pf.addRow(self.btn_color)
        pf.addRow(self.btn_apply_all)
        for w in (self.p_duration, self.p_trans_ms):
            w.valueChanged.connect(self._props_changed)
        for w in (self.p_trans, self.p_fit):
            w.currentIndexChanged.connect(self._props_changed)
        self.p_loop.toggled.connect(self._props_changed)
        self.p_vol.valueChanged.connect(self._props_changed)
        props.setEnabled(False)
        self.props_box = props

        right = QWidget(); rv = QVBoxLayout(right); rv.setContentsMargins(0, 0, 0, 0)
        rv.addWidget(QLabel("<b>Program (Çıkış Önizleme)</b>"))
        rv.addWidget(self.preview, 3)
        rv.addWidget(self.live_label)
        rv.addLayout(ctrl); rv.addLayout(opts); rv.addLayout(outbox)
        rv.addWidget(props, 2)

        split = QSplitter(Qt.Horizontal)
        split.addWidget(left); split.addWidget(right)
        split.setStretchFactor(0, 2); split.setStretchFactor(1, 3)
        self.setCentralWidget(split)

        for key, fn in (("Ctrl+Right", self.next_item), ("Ctrl+Left", self.prev_item),
                        ("Ctrl+Return", self.take_selected), ("Ctrl+B", self.to_black),
                        ("Ctrl+Space", self.engine.toggle_pause),
                        ("F11", lambda: self.btn_output.toggle()), ("Delete", self.remove_selected)):
            QShortcut(QKeySequence(key), self, activated=fn)
        # Çıkış penceresi odaktayken de kısayollar çalışsın
        for key, fn in (("Ctrl+Right", self.next_item), ("Ctrl+Left", self.prev_item),
                        ("Ctrl+B", self.to_black), ("Ctrl+Space", self.engine.toggle_pause)):
            QShortcut(QKeySequence(key), self.output_win, activated=fn)

    def _build_menus(self):
        m = self.menuBar().addMenu("&Dosya")
        def act(menu, text, fn, key=None):
            a = QAction(text, self); a.triggered.connect(fn)
            if key:
                a.setShortcut(QKeySequence(key))
            menu.addAction(a); return a
        act(m, "Yeni Proje", self.new_project, QKeySequence.New)
        act(m, "Proje Aç…", self.open_dialog, QKeySequence.Open)
        self.recent_menu = m.addMenu("Son Projeler")
        self.recent_menu.aboutToShow.connect(self._fill_recent)
        act(m, "Kaydet", self.save, QKeySequence.Save)
        act(m, "Farklı Kaydet…", self.save_as, QKeySequence("Ctrl+Shift+S"))
        m.addSeparator()
        act(m, "Çıkış", self.close, QKeySequence("Ctrl+Q"))
        mm = self.menuBar().addMenu("&Medya")
        act(mm, "Medya Ekle…", self.add_dialog, QKeySequence("Ctrl+I"))
        act(mm, "Klasör Ekle…", self.add_folder)
        act(mm, "Düz Renk Ekle…", self.add_color)
        act(mm, "Seçili Görseli Düzenle…", self.edit_selected, QKeySequence("Ctrl+E"))
        hm = self.menuBar().addMenu("&Yardım")
        act(hm, "Hakkında / Kısayollar", self.about)

    # ============================================================ Ekranlar
    def _refresh_screens(self):
        screens = QGuiApplication.screens()
        self.screen_combo.blockSignals(True)
        self.screen_combo.clear()
        for i, s in enumerate(screens):
            g = s.geometry()
            primary = " (ana ekran)" if s == QGuiApplication.primaryScreen() else ""
            self.screen_combo.addItem(f"{i + 1}: {s.name()} {g.width()}x{g.height()}{primary}")
        want = self.project.output_screen
        if want >= len(screens):
            want = len(screens) - 1
        self.screen_combo.setCurrentIndex(max(0, want))
        self.screen_combo.blockSignals(False)
        self._apply_screen()

    def _screen(self):
        screens = QGuiApplication.screens()
        i = self.screen_combo.currentIndex()
        return screens[i] if 0 <= i < len(screens) else QGuiApplication.primaryScreen()

    def _apply_screen(self):
        s = self._screen()
        g, dpr = s.geometry(), s.devicePixelRatio()
        self.engine.set_resolution(int(g.width() * dpr), int(g.height() * dpr))
        if self.output_win.isVisible():
            self.output_win.show_on(s)

    def _screen_changed(self, idx):
        if idx >= 0 and idx != self.project.output_screen:
            self.project.output_screen = idx
            self._mark_dirty()
        self._apply_screen()

    def _toggle_output(self, on):
        if on:
            if self._screen() == self.screen() and len(QGuiApplication.screens()) > 1:
                self.statusBar().showMessage("Uyarı: çıkış, kontrol penceresiyle aynı ekranda. Kapatmak için Esc.", 6000)
            self.output_win.show_on(self._screen())
            self.btn_output.setText("Çıkışı Kapat (F11)")
        else:
            self.output_win.hide()
            self.btn_output.setText("Çıkışı Aç (F11)")

    def close_output(self):
        self.btn_output.setChecked(False)

    # ============================================================ Liste
    def _rebuild_list(self, select: int | None = None):
        self.list.blockSignals(True)
        self.list.clear()
        for it in self.project.items:
            self.list.addItem(self._make_list_item(it))
        self.list.blockSignals(False)
        self._paint_live()
        if select is not None and 0 <= select < self.list.count():
            self.list.setCurrentRow(select)
        else:
            self._bind_props(self.list.currentRow())

    def _info(self, it: MediaItem) -> str:
        tr = dict(TRANSITIONS).get(it.transition, it.transition)
        if it.kind == "video":
            extra = "Video" + (" · döngü" if it.loop else "")
        elif it.kind == "color":
            extra = f"Renk {it.color}"
        else:
            extra = f"Görsel · {it.duration:g} sn" if it.duration > 0 else "Görsel · elle"
            if not it.edits.is_default():
                extra += " · düzenlendi"
        return f"{it.name}\n{extra} · {tr}"

    def _make_list_item(self, it: MediaItem) -> QListWidgetItem:
        li = QListWidgetItem(make_thumb(it), self._info(it))
        li.setData(Qt.UserRole, it.id)
        return li

    def _refresh_row(self, row: int):
        it = self.project.items[row]
        li = self.list.item(row)
        li.setText(self._info(it))

    def _paint_live(self):
        for r in range(self.list.count()):
            li = self.list.item(r)
            live = li.data(Qt.UserRole) == self.live_id
            li.setBackground(LIVE_COLOR if live else QColor(0, 0, 0, 0))

    def sync_order_from_list(self):
        by_id = {it.id: it for it in self.project.items}
        order = [self.list.item(r).data(Qt.UserRole) for r in range(self.list.count())]
        new = [by_id[i] for i in order if i in by_id]
        if [i.id for i in new] != [i.id for i in self.project.items]:
            self.project.items = new
            self._mark_dirty()

    def selected_item(self) -> MediaItem | None:
        r = self.list.currentRow()
        return self.project.items[r] if 0 <= r < len(self.project.items) else None

    def add_files(self, paths):
        added = 0
        for p in paths:
            if os.path.isdir(p):
                inner = sorted(os.path.join(p, f) for f in os.listdir(p))
                self.add_files([f for f in inner if os.path.isfile(f)])
                continue
            kind = media_kind(p)
            if not kind:
                continue
            self.project.items.append(MediaItem(
                path=os.path.abspath(p), kind=kind,
                duration=self.project.default_duration,
                transition=self.project.default_transition,
                transition_ms=self.project.default_transition_ms))
            added += 1
        if added:
            self._rebuild_list(select=len(self.project.items) - 1)
            self._mark_dirty()

    def add_dialog(self):
        exts = " ".join("*" + e for e in sorted(IMAGE_EXT | VIDEO_EXT))
        files, _ = QFileDialog.getOpenFileNames(self, "Medya Ekle", self.settings.value("last_dir", ""),
                                                f"Görsel ve Videolar ({exts});;Tüm Dosyalar (*)")
        if files:
            self.settings.setValue("last_dir", os.path.dirname(files[0]))
            self.add_files(files)

    def add_folder(self):
        d = QFileDialog.getExistingDirectory(self, "Klasör Ekle", self.settings.value("last_dir", ""))
        if d:
            self.add_files([d])

    def add_color(self):
        c = QColorDialog.getColor(QColor("black"), self, "Düz Renk Seç")
        if c.isValid():
            self.project.items.append(MediaItem(path="", kind="color", name=f"Renk {c.name()}",
                                                color=c.name(), duration=self.project.default_duration,
                                                transition=self.project.default_transition,
                                                transition_ms=self.project.default_transition_ms))
            self._rebuild_list(select=len(self.project.items) - 1)
            self._mark_dirty()

    def remove_selected(self):
        rows = sorted({i.row() for i in self.list.selectedIndexes()}, reverse=True)
        if not rows:
            return
        for r in rows:
            del self.project.items[r]
        self._rebuild_list(select=min(rows[-1], len(self.project.items) - 1))
        self._mark_dirty()

    def move_selected(self, d):
        r = self.list.currentRow()
        n = r + d
        if 0 <= r < len(self.project.items) and 0 <= n < len(self.project.items):
            items = self.project.items
            items[r], items[n] = items[n], items[r]
            self._rebuild_list(select=n)
            self._mark_dirty()

    # ============================================================ Özellikler
    def _bind_props(self, row):
        it = self.project.items[row] if 0 <= row < len(self.project.items) else None
        self.props_box.setEnabled(it is not None)
        if not it:
            self.p_name.setText("—")
            return
        self._binding = True
        self.p_name.setText(it.path or it.name)
        self.p_duration.setValue(it.duration)
        self.p_trans.setCurrentIndex(max(0, self.p_trans.findData(it.transition)))
        self.p_trans_ms.setValue(it.transition_ms)
        self.p_fit.setCurrentIndex(max(0, self.p_fit.findData(it.fit)))
        self.p_loop.setChecked(it.loop)
        self.p_vol.setValue(it.volume)
        self.p_duration.setEnabled(it.kind != "video")
        self.p_loop.setEnabled(it.kind == "video")
        self.p_vol.setEnabled(it.kind == "video")
        self.btn_edit.setEnabled(it.kind == "image")
        self.btn_color.setVisible(it.kind == "color")
        self._binding = False

    def _props_changed(self, *_):
        if self._binding:
            return
        it = self.selected_item()
        if not it:
            return
        it.duration = self.p_duration.value()
        it.transition = self.p_trans.currentData()
        it.transition_ms = self.p_trans_ms.value()
        it.fit = self.p_fit.currentData()
        it.loop = self.p_loop.isChecked()
        it.volume = self.p_vol.value()
        self.project.default_transition = it.transition
        self.project.default_transition_ms = it.transition_ms
        if it.id == self.live_id and it.kind == "video":
            self.engine.set_volume(it.volume)
        self._refresh_row(self.list.currentRow())
        self._mark_dirty()

    def apply_transition_all(self):
        it = self.selected_item()
        if not it:
            return
        for x in self.project.items:
            x.transition, x.transition_ms = it.transition, it.transition_ms
        self._rebuild_list(select=self.list.currentRow())
        self._mark_dirty()

    def edit_selected(self):
        it = self.selected_item()
        if not it or it.kind != "image":
            return
        if not it.exists:
            QMessageBox.warning(self, APP_NAME, "Dosya bulunamadı:\n" + it.path)
            return
        dlg = ImageEditDialog(it.path, it.edits, self)
        if dlg.exec():
            it.edits = dlg.result_edits()
            row = self.list.currentRow()
            self.list.item(row).setIcon(make_thumb(it))
            self._refresh_row(row)
            self._mark_dirty()
            if it.id == self.live_id:
                self.engine.show(it, "fade", 300)

    def change_color(self):
        it = self.selected_item()
        if not it or it.kind != "color":
            return
        c = QColorDialog.getColor(QColor(it.color), self, "Renk Seç")
        if c.isValid():
            it.color, it.name = c.name(), f"Renk {c.name()}"
            row = self.list.currentRow()
            self.list.item(row).setIcon(make_thumb(it))
            self._refresh_row(row)
            self._mark_dirty()

    def _opt_changed(self, *_):
        if self._binding:
            return
        self.project.auto_advance = self.cb_auto.isChecked()
        self.project.loop_playlist = self.cb_loop.isChecked()
        if not self.project.auto_advance:
            self.adv_timer.stop()
        self._mark_dirty()

    # ============================================================ Yayın
    def _index_of(self, item_id):
        for i, it in enumerate(self.project.items):
            if it.id == item_id:
                return i
        return -1

    def go_live(self, idx: int):
        if not (0 <= idx < len(self.project.items)):
            return
        it = self.project.items[idx]
        if not it.exists:
            self.statusBar().showMessage(f"Dosya bulunamadı, atlanıyor: {it.path}", 5000)
            return
        self.adv_timer.stop()
        self.engine.show(it)
        self.live_id = it.id
        self.project.current_index = idx
        self.live_label.setText(f"YAYINDA: {idx + 1}. {it.name}")
        self._paint_live()
        if self.project.auto_advance and it.kind != "video" and it.duration > 0:
            self.adv_timer.start(int(it.duration * 1000) + max(0, it.transition_ms))

    def take_selected(self):
        r = self.list.currentRow()
        if r < 0 and self.project.items:
            r = 0
        self.go_live(r)

    def _step_index(self, d):
        n = len(self.project.items)
        if n == 0:
            return -1
        cur = self._index_of(self.live_id)
        for _ in range(n):
            cur = cur + d
            if cur >= n or cur < 0:
                if not self.project.loop_playlist:
                    return -1
                cur %= n
            if self.project.items[cur].exists:
                return cur
        return -1

    def next_item(self):
        i = self._step_index(1)
        if i >= 0:
            self.go_live(i)
            self.list.setCurrentRow(i)
        else:
            self.adv_timer.stop()

    def prev_item(self):
        i = self._step_index(-1)
        if i >= 0:
            self.go_live(i)
            self.list.setCurrentRow(i)

    def to_black(self):
        self.adv_timer.stop()
        self.engine.black(600)
        self.live_id = None
        self.live_label.setText("YAYINDA: Siyah ekran")
        self._paint_live()

    def _on_video_finished(self):
        if self.project.auto_advance:
            self.next_item()

    # ============================================================ Proje
    def _mark_dirty(self):
        if not self.dirty:
            self.dirty = True
            self._update_title()

    def _update_title(self):
        name = os.path.basename(self.path) if self.path else "Adsız proje"
        self.setWindowTitle(f"{'*' if self.dirty else ''}{name} - {APP_NAME} {__version__}")

    def _confirm_discard(self) -> bool:
        if not self.dirty:
            return True
        r = QMessageBox.question(self, APP_NAME, "Projede kaydedilmemiş değişiklikler var. Kaydedilsin mi?",
                                 QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel)
        if r == QMessageBox.Save:
            return self.save()
        return r == QMessageBox.Discard

    def _load_project_into_ui(self):
        self._binding = True
        self.cb_auto.setChecked(self.project.auto_advance)
        self.cb_loop.setChecked(self.project.loop_playlist)
        self._binding = False
        self.live_id = None
        self.adv_timer.stop()
        self.engine.black(0)
        self.live_label.setText("YAYINDA: —")
        self._refresh_screens()
        ci = self.project.current_index
        self._rebuild_list(select=ci if 0 <= ci < len(self.project.items) else 0)

    def new_project(self):
        if not self._confirm_discard():
            return
        self.project = Project()
        if len(QGuiApplication.screens()) < 2:
            self.project.output_screen = 0
        self.path = None
        self.dirty = False
        self._load_project_into_ui()
        self._update_title()

    def open_dialog(self):
        if not self._confirm_discard():
            return
        f, _ = QFileDialog.getOpenFileName(self, "Proje Aç", self.settings.value("last_proj_dir", ""),
                                           f"xMix Projesi (*{PROJECT_EXT})")
        if f:
            self.open_project(f, ask=False)

    def open_project(self, path, ask=True):
        if ask and not self._confirm_discard():
            return
        try:
            self.project = Project.load(path)
        except Exception as e:
            QMessageBox.critical(self, APP_NAME, f"Proje açılamadı:\n{e}")
            return
        self.path = os.path.abspath(path)
        self.dirty = False
        self._add_recent(self.path)
        self._load_project_into_ui()
        self._update_title()
        missing = [it.path for it in self.project.items if not it.exists]
        if missing:
            QMessageBox.warning(self, APP_NAME, "Bazı medya dosyaları bulunamadı:\n\n" + "\n".join(missing[:15]))
        self.statusBar().showMessage(f"Proje açıldı: {self.path}", 5000)

    def save(self) -> bool:
        if not self.path:
            return self.save_as()
        try:
            self.project.save(self.path)
        except Exception as e:
            QMessageBox.critical(self, APP_NAME, f"Kaydedilemedi:\n{e}")
            return False
        self.dirty = False
        self._add_recent(self.path)
        self._update_title()
        self.statusBar().showMessage(f"Kaydedildi: {self.path}", 4000)
        return True

    def save_as(self) -> bool:
        start = self.path or os.path.join(self.settings.value("last_proj_dir", ""), "proje" + PROJECT_EXT)
        f, _ = QFileDialog.getSaveFileName(self, "Projeyi Kaydet", start, f"xMix Projesi (*{PROJECT_EXT})")
        if not f:
            return False
        if not f.lower().endswith(PROJECT_EXT):
            f += PROJECT_EXT
        self.path = os.path.abspath(f)
        self.settings.setValue("last_proj_dir", os.path.dirname(self.path))
        return self.save()

    def _add_recent(self, path):
        rec = [p for p in (self.settings.value("recent", []) or []) if p != path]
        if isinstance(rec, str):
            rec = [rec]
        self.settings.setValue("recent", ([path] + rec)[:10])

    def _fill_recent(self):
        self.recent_menu.clear()
        rec = self.settings.value("recent", []) or []
        if isinstance(rec, str):
            rec = [rec]
        for p in rec:
            a = self.recent_menu.addAction(p)
            a.triggered.connect(lambda _=False, p=p: self.open_project(p))
        if not rec:
            self.recent_menu.addAction("(boş)").setEnabled(False)

    def about(self):
        QMessageBox.information(self, APP_NAME, f"""<b>{APP_NAME} {__version__}</b> – açık kaynak yansıtma programı<br><br>
<b>Kısayollar</b><br>
Çift tık / Ctrl+Enter: Seçili öğeyi yayına al<br>
Ctrl+→ / Ctrl+←: Sonraki / önceki<br>
Ctrl+B: Siyah ekran<br>
Ctrl+Space: Videoyu duraklat/devam<br>
F11: Çıkış penceresini aç/kapat (çıkışta Esc kapatır)<br>
Ctrl+E: Seçili görseli düzenle<br>
Ctrl+S / Ctrl+O: Projeyi kaydet / aç""")

    def closeEvent(self, e):
        if not self._confirm_discard():
            e.ignore()
            return
        self.output_win.close()
        self.engine.black(0)
        e.accept()
