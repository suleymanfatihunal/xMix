"""Ana kontrol penceresi (Önizleme | Geçişler | Yayın + giriş kutucukları)."""
from __future__ import annotations

import json
import os
import sys
import time

from PySide6.QtCore import QProcess, QProcessEnvironment, QSettings, Qt, QTimer
from PySide6.QtGui import QAction, QActionGroup, QColor, QGuiApplication, QKeySequence, QShortcut
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtWidgets import (QApplication, QCheckBox, QColorDialog, QComboBox, QFileDialog,
                               QHBoxLayout, QInputDialog, QLabel, QMainWindow, QMessageBox,
                               QMenu, QPushButton, QScrollArea, QSlider, QSpinBox,
                               QSplitter, QToolButton, QVBoxLayout, QWidget)

from . import APP_NAME, __version__, audio, docs, sources, titles
from .dialogs import OutputsDialog, RemoteDialog, SourceDialog, TitleDialog
from .editor import ImageEditDialog
from . import i18n
from .i18n import pick, tr
from .model import (AUDIO_EXT, DOC_EXT, IMAGE_EXT, LIVE_KINDS, OVERLAY_KINDS, PROJECT_EXT, TAG_COLORS,
                    TRANSITIONS, VIDEO_EXT, MediaItem, Project, media_kind)
from .output import OutputEngine, OutputWindow, SceneView
from .playlist import PlaylistWindow
from .remote import RemoteServer
from .widgets import (C_LIVE, C_PREVIEW, ITEM_MIME, ElideLabel, FlowLayout,
                      InputTile, ItemDialog, MusicBar, PagesWindow, VideoBar)

# Orta sütundaki geçiş butonları: (etiket, geçiş türü, kısayol)
TRANSITION_BUTTONS = [
    ("Kes", "cut", "Return"),
    ("Fade", "fade", "F"),
    ("Wipe", "wipe", "W"),
    ("Kaydır", "slide_left", "S"),
    ("Zoom", "zoom", "Z"),
]

SHORTCUT_HELP = """<b>Kısayollar</b><br>
<b>Tıkla</b>: önizlemeye al &nbsp; <b>Çift tık</b>: Hızlı Geçiş ile yayına al<br>
<b>1-9</b>: o girişi önizlemeye al &nbsp; <b>Ctrl+1-9</b>: doğrudan yayına al<br>
<b>Space</b>: Hızlı Geçiş (önizleme → yayın)<br>
<b>Enter</b>: Kes &nbsp; <b>F</b>: Fade &nbsp; <b>W</b>: Wipe &nbsp; <b>S</b>: Kaydır &nbsp; <b>Z</b>: Zoom<br>
<b>B</b>: Siyah ekran (FTB) aç/kapa<br>
<b>→ / ←</b>: sıradaki / önceki girişi yayına al (yayında PDF/PPTX varsa önce sayfaları geçer)<br>
<b>PageDown / PageUp</b>: yayındaki belgede sonraki / önceki sayfa (sunum kumandası)<br>
<b>K</b>: yayındaki videoyu (veya geri sayımı) duraklat/oynat<br>
<b>O</b>: üst katmanı (yazı, alt bant, saat, logo) kaldır / son üst katmanı geri getir<br>
<b>T-bar</b>: orta sütundaki sürgüyü sağa çekerek geçişi elle yapın<br>
<b>Ctrl+Z / Ctrl+Y</b>: geri al / yinele<br>
<b>F11</b>: tam ekran çıkışı aç/kapa<br>
<b>Ses girişleri</b>: 🖼♫ = görsel ile yayınla (kapak, yoksa siyah ekran) &nbsp; ♫ = sadece ses (ekran değişmez)<br>
<b>N</b>: müziği duraklat/devam &nbsp; <b>M</b>: yayındaki videonun sesini kapat/aç (müzik etkilenmez)<br>
<b>Sürükle-bırak</b>: dosyaları pencerenin herhangi bir yerine bırakın; kutucukları sürükleyerek sıralayın
veya Playlist penceresine sürükleyin<br>
<b>📋 Playlist…</b>: girişleri seçip sırala, süre/geçiş ver, Başlat/Durdur<br>
<b>Ctrl+S / Ctrl+O / Ctrl+N</b>: kaydet / aç / yeni proje"""

SHORTCUT_HELP_EN = """<b>Shortcuts</b><br>
<b>Click</b>: send to preview &nbsp; <b>Double-click</b>: take live with Quick Transition<br>
<b>1-9</b>: send that input to preview &nbsp; <b>Ctrl+1-9</b>: take it live directly<br>
<b>Space</b>: Quick Transition (preview → program)<br>
<b>Enter</b>: Cut &nbsp; <b>F</b>: Fade &nbsp; <b>W</b>: Wipe &nbsp; <b>S</b>: Slide &nbsp; <b>Z</b>: Zoom<br>
<b>B</b>: black screen (FTB) on/off<br>
<b>→ / ←</b>: take the next / previous input live (if a PDF/PPTX is live, its pages come first)<br>
<b>PageDown / PageUp</b>: next / previous page of the live document (presentation clicker)<br>
<b>K</b>: pause/play the live video (or countdown)<br>
<b>O</b>: remove the overlay (title, lower third, clock, logo) / bring back the last overlay<br>
<b>T-bar</b>: drag the slider in the middle column to the right to do the transition by hand<br>
<b>Ctrl+Z / Ctrl+Y</b>: undo / redo<br>
<b>F11</b>: fullscreen output on/off<br>
<b>Audio inputs</b>: 🖼♫ = play with visual (cover art, or black screen) &nbsp; ♫ = audio only (screen unchanged)<br>
<b>N</b>: pause/resume music &nbsp; <b>M</b>: mute/unmute the live video (music is not affected)<br>
<b>Drag and drop</b>: drop files anywhere in the window; drag tiles to reorder them
or drag them into the Playlist window<br>
<b>📋 Playlist…</b>: pick and order inputs, set duration/transition, Start/Stop<br>
<b>Ctrl+S / Ctrl+O / Ctrl+N</b>: save / open / new project"""

STYLE = """
QWidget { font-size: 9pt; }
QPushButton, QToolButton { background:#3a3a3e; border:1px solid #4a4a50; border-radius:3px; padding:4px 8px; color:#eee; }
QPushButton:hover, QToolButton:hover { background:#4a4a52; }
QPushButton:pressed, QToolButton:pressed { background:#2a2a2e; }
QPushButton:checked, QToolButton:checked { background:#1f6f3a; border-color:#2e9e44; }
QPushButton:disabled, QToolButton:disabled { color:#777; }
QPushButton#trans { min-height:22px; font-weight:bold; }
QPushButton#quick { min-height:36px; font-weight:bold; background:#1f5fa8; border-color:#2b78d0; }
QPushButton#ftb:checked { background:#a31515; border-color:#d02020; }
QPushButton#fullscreen { font-weight:bold; padding:5px 16px; }
QPushButton#fullscreen:checked { background:#2e9e44; }
QScrollArea { border:none; }
QSlider::groove:horizontal { height:6px; background:#444; border-radius:3px; }
QSlider::sub-page:horizontal { background:#2b78d0; border-radius:3px; }
QSlider::handle:horizontal { background:#ddd; width:12px; margin:-5px 0; border-radius:6px; }
"""


class TileArea(QWidget):
    """Kutucukların durduğu, dosya bırakılabilen alan."""

    def __init__(self, main: "MainWindow"):
        super().__init__()
        self.main = main
        self.setAcceptDrops(True)
        self.flow = FlowLayout(self)
        self.hint = QLabel(tr("Görsel, video, ses, PDF veya PowerPoint dosyalarını pencereye sürükleyip bırakın ya da “+ Medya Ekle”ye tıklayın."))
        self.hint.setStyleSheet("color:#888;padding:20px;")

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._fit_height()

    def _fit_height(self):
        # kaydırma alanı son satırın butonlarını da gösterebilsin
        h = self.flow.heightForWidth(self.width())
        if self.minimumHeight() != h:
            self.setMinimumHeight(h)
    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls() or e.mimeData().hasFormat(ITEM_MIME):
            e.acceptProposedAction()

    def dragMoveEvent(self, e):
        e.acceptProposedAction()

    def dropEvent(self, e):
        md = e.mimeData()
        if md.hasFormat(ITEM_MIME):
            # kutucuğu bırakılan yerdeki kutucuğun yerine taşı
            iid = bytes(md.data(ITEM_MIME)).decode()
            target = None
            w = self.childAt(e.position().toPoint())
            while w is not None and w is not self:
                if isinstance(w, InputTile):
                    target = w.item_id
                    break
                w = w.parentWidget()
            self.main.move_item_to(iid, target)
            e.acceptProposedAction()
            return
        paths = [u.toLocalFile() for u in md.urls() if u.isLocalFile()]
        proj = [p for p in paths if p.lower().endswith(PROJECT_EXT)]
        if proj:
            self.main.open_project(proj[0])
        else:
            self.main.add_files(paths)
        e.acceptProposedAction()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = QSettings("xMix", "xMix")
        self.project = Project()
        self.path: str | None = None
        self.dirty = False
        self.preview_id: str | None = None
        self.live_id: str | None = None
        self.ftb_restore: str | None = None
        self.tiles: dict[str, InputTile] = {}
        self.pages_windows: dict[str, PagesWindow] = {}
        self.playlist_win: PlaylistWindow | None = None
        self.pl_running = False
        self.pl_pos = -1
        self._loading = False
        self.overlay_id: str | None = None
        self._last_overlay_id: str | None = None
        self.extra_windows: list[OutputWindow] = []
        self.outputs_dialog = None
        self.tag_filter = ""
        # geri al / yinele: proje durumunun anlık görüntüleri
        self._undo: list[str] = []
        self._redo: list[str] = []
        self._snap = ""
        self._snap_time = 0.0
        self._tbar_active = False
        self._tbar_prev_live = None

        self.prog = OutputEngine(audio_enabled=True)
        self.prev = OutputEngine(audio_enabled=False)
        self.prog.itemFinished.connect(self._on_video_finished)
        self.prog.error.connect(lambda m: self.statusBar().showMessage(m, 8000))
        self.prog.manualEnded.connect(self._tbar_ended)
        self.output_win = OutputWindow(self.prog)
        self.output_win.escapePressed.connect(lambda: self.btn_full.setChecked(False))
        docs.notifier.ready.connect(self._on_doc_ready)
        self.covers = audio.cover_store()
        self.covers.ready.connect(self._on_cover_ready)
        self.music = audio.MusicPlayer()
        self.music.finished.connect(self._on_music_finished)
        self.setAcceptDrops(True)
        docs.notifier.failed.connect(self._on_doc_failed)

        self.adv_timer = QTimer(self, singleShot=True)
        self.adv_timer.timeout.connect(self._auto_tick)

        self.setStyleSheet(STYLE)
        self._build_ui()
        self._build_menus()
        self._build_shortcuts()
        self._load_settings_into_ui()
        self._refresh_screens()
        app = QGuiApplication.instance()
        app.screenAdded.connect(lambda *_: self._refresh_screens())
        app.screenRemoved.connect(lambda *_: self._refresh_screens())
        self.resize(1400, 860)
        self._rebuild_tiles()
        self._update_title()
        self._snap = self._snapshot()
        self.remote = RemoteServer(self)
        if self.settings.value("remote_on", False, type=bool):
            QTimer.singleShot(0, lambda: self.set_remote(True, int(self.settings.value("remote_port", 8088)),
                                                           str(self.settings.value("remote_pin", "") or ""), save=False))
        else:
            self.remote.port = int(self.settings.value("remote_port", 8088))
            self.remote.pin = str(self.settings.value("remote_pin", "") or "")

    # ================================================================ UI
    def _build_ui(self):
        # --- üst çubuk
        top = QHBoxLayout()
        for text, fn, tip in ((tr("Yeni"), self.new_project, "Ctrl+N"), (tr("Aç"), self.open_dialog, "Ctrl+O"),
                              (tr("Kaydet"), self.save, "Ctrl+S"), (tr("Farklı Kaydet"), self.save_as, "Ctrl+Shift+S")):
            b = QPushButton(text); b.setToolTip(tip); b.clicked.connect(fn); b.setFocusPolicy(Qt.NoFocus)
            top.addWidget(b)
        top.addSpacing(10)
        self.btn_undo = QToolButton(); self.btn_undo.setText("↶"); self.btn_undo.setToolTip(tr("Geri al (Ctrl+Z)"))
        self.btn_redo = QToolButton(); self.btn_redo.setText("↷"); self.btn_redo.setToolTip(tr("Yinele (Ctrl+Y)"))
        self.btn_undo.clicked.connect(self.undo); self.btn_redo.clicked.connect(self.redo)
        for b in (self.btn_undo, self.btn_redo):
            b.setFocusPolicy(Qt.NoFocus); b.setEnabled(False); top.addWidget(b)
        top.addStretch(1)
        b = QPushButton(tr("📱 Kumanda…")); b.setToolTip(tr("Telefondan / tabletten web tarayıcısıyla kumanda"))
        b.clicked.connect(self.open_remote); b.setFocusPolicy(Qt.NoFocus); top.addWidget(b)
        self.btn_outputs = QPushButton(tr("🖥 Çıkışlar…")); self.btn_outputs.setToolTip(tr("Aynı anda birden fazla ekrana çıkış"))
        self.btn_outputs.clicked.connect(self.open_outputs); self.btn_outputs.setFocusPolicy(Qt.NoFocus)
        top.addWidget(self.btn_outputs)
        top.addSpacing(10)
        top.addWidget(QLabel(tr("Çıkış ekranı:")))
        self.screen_combo = QComboBox(); self.screen_combo.setMinimumWidth(240)
        self.screen_combo.currentIndexChanged.connect(self._screen_changed)
        top.addWidget(self.screen_combo)
        self.btn_full = QPushButton(tr("TAM EKRAN (F11)")); self.btn_full.setObjectName("fullscreen")
        self.btn_full.setCheckable(True); self.btn_full.setFocusPolicy(Qt.NoFocus)
        self.btn_full.toggled.connect(self._toggle_output)
        top.addWidget(self.btn_full)
        self.btn_lang = QToolButton(); self.btn_lang.setText("🌐 " + i18n.lang().upper())
        self.btn_lang.setToolTip("Dil / Language"); self.btn_lang.setFocusPolicy(Qt.NoFocus)
        self.btn_lang.setPopupMode(QToolButton.InstantPopup)
        top.addWidget(self.btn_lang)
        b = QPushButton("?"); b.setToolTip(tr("Kısayollar")); b.clicked.connect(self.about); b.setFocusPolicy(Qt.NoFocus)
        top.addWidget(b)

        # --- önizleme
        self.prev_header = ElideLabel(); self.prev_header.setFixedHeight(22)
        self.prev_header.setStyleSheet(f"background:{C_PREVIEW};color:white;font-weight:bold;padding-left:6px;")
        self.prev_view = SceneView(self.prev)
        self.prev_view.setMinimumSize(320, 180)
        self.prev_view.setAcceptDrops(False)
        self.prev_view.drag_overlay = True
        self.prev_view.overlayMoved.connect(self._overlay_moved)
        self.prev_view.overlayEdited.connect(self._overlay_edited)
        self.prev_bar = VideoBar(self.prev, on_page=self.change_page, on_pages=self.open_pages,
                                 on_audio_visual=lambda iid: self.go_live(iid, None),
                                 on_audio_only=self.play_music)
        pcol = QVBoxLayout(); pcol.setSpacing(3)
        pcol.addWidget(self.prev_header); pcol.addWidget(self.prev_view, 1); pcol.addWidget(self.prev_bar)

        # --- yayın
        self.prog_header = ElideLabel(); self.prog_header.setFixedHeight(22)
        self.prog_header.setStyleSheet(f"background:{C_LIVE};color:white;font-weight:bold;padding-left:6px;")
        self.prog_view = SceneView(self.prog)
        self.prog_view.setMinimumSize(320, 180)
        self.prog_view.setAcceptDrops(False)
        self.prog_bar = VideoBar(self.prog, on_page=self.change_page, on_pages=self.open_pages)
        audio = QHBoxLayout()
        self.btn_mute = QToolButton(); self.btn_mute.setText(tr("🔊 Video sesi")); self.btn_mute.setCheckable(True)
        self.btn_mute.setToolTip(tr("Yayındaki videonun sesini kapat/aç (M). Arka plan müziği etkilenmez.")); self.btn_mute.setFocusPolicy(Qt.NoFocus)
        self.btn_mute.toggled.connect(self._master_mute)
        self.vol = QSlider(Qt.Horizontal); self.vol.setRange(0, 100); self.vol.setMaximumWidth(160)
        self.vol.setToolTip(tr("Yayındaki videonun ses seviyesi")); self.vol.valueChanged.connect(self._master_volume)
        self.vol_lbl = QLabel("100%"); self.vol_lbl.setMinimumWidth(36)
        self.btn_pl_open = QPushButton("📋 Playlist…"); self.btn_pl_open.clicked.connect(self.open_playlist)
        self.btn_pl_open.setToolTip(tr("Playlist sayfasını aç: girişleri seç, sırala, süre ve geçiş ayarla"))
        self.btn_pl_run = QPushButton(tr("▶ Playlist başlat")); self.btn_pl_run.clicked.connect(self.pl_toggle)
        self.pl_status = QLabel("")
        for w in (self.btn_mute, self.vol, self.vol_lbl):
            audio.addWidget(w)
        audio.addSpacing(16)
        for w in (self.btn_pl_open, self.btn_pl_run, self.pl_status):
            w.setFocusPolicy(Qt.NoFocus)
            audio.addWidget(w)
        audio.addStretch(1)
        self.music_bar = MusicBar(self.music, on_volume=self._music_volume, on_mute=self._music_mute)
        gcol = QVBoxLayout(); gcol.setSpacing(3)
        gcol.addWidget(self.prog_header); gcol.addWidget(self.prog_view, 1); gcol.addWidget(self.prog_bar); gcol.addLayout(audio); gcol.addWidget(self.music_bar)

        # --- orta: geçişler
        mid = QVBoxLayout(); mid.setSpacing(5)
        self.quick_combo = QComboBox()
        for k, v in TRANSITIONS:
            if k != "cut":
                self.quick_combo.addItem(tr(v), k)
        self.quick_combo.setToolTip(tr("Hızlı Geçiş türü")); self.quick_combo.currentIndexChanged.connect(self._opt_changed)
        self.btn_quick = QPushButton(tr("HIZLI GEÇİŞ\n(Space)")); self.btn_quick.setObjectName("quick")
        self.btn_quick.clicked.connect(lambda: self.transition(None))
        mid.addWidget(QLabel(tr("Hızlı Geçiş türü:"))); mid.addWidget(self.quick_combo); mid.addWidget(self.btn_quick)
        mid.addSpacing(6)
        for label, kind, key in TRANSITION_BUTTONS:
            b = QPushButton(f"{tr(label)}  ({'Enter' if key == 'Return' else key})"); b.setObjectName("trans")
            b.clicked.connect(lambda _=False, k=kind: self.transition(k))
            mid.addWidget(b)
        mid.addSpacing(6)
        self.btn_ftb = QPushButton(tr("SİYAH / FTB  (B)")); self.btn_ftb.setObjectName("ftb"); self.btn_ftb.setCheckable(True)
        self.btn_ftb.clicked.connect(lambda: self._apply_ftb())
        mid.addWidget(self.btn_ftb)
        mid.addSpacing(6)
        mid.addWidget(QLabel(tr("Geçiş süresi:")))
        self.trans_ms = QSpinBox(); self.trans_ms.setRange(0, 10000); self.trans_ms.setSingleStep(100); self.trans_ms.setSuffix(" ms")
        self.trans_ms.valueChanged.connect(self._opt_changed)
        mid.addWidget(self.trans_ms)
        mid.addSpacing(6)
        self.btn_ov_off = QPushButton(tr("▣ Üst katman  (O)")); self.btn_ov_off.setCheckable(True)
        self.btn_ov_off.setToolTip(tr("Açık: yayında bir üst katman (yazı, alt bant, saat, logo) var. Tıkla: kaldır / son üst katmanı geri getir"))
        self.btn_ov_off.clicked.connect(lambda: self.toggle_overlay_key())
        mid.addWidget(self.btn_ov_off)
        mid.addSpacing(6)
        self.tbar = QSlider(Qt.Horizontal); self.tbar.setRange(0, 1000); self.tbar.setFixedHeight(34)
        self.tbar.setToolTip(tr("T-bar: sağa çekerek önizlemedeki girişi Hızlı Geçiş türüyle elle yayına alın.\n"
                                "Yarıda bırakabilir, geri çekerek vazgeçebilirsiniz."))
        self.tbar.setStyleSheet("QSlider::groove:horizontal{height:10px;background:#444;border-radius:5px;}"
                                "QSlider::sub-page:horizontal{background:#2e9e44;border-radius:5px;}"
                                "QSlider::handle:horizontal{background:#ddd;width:18px;margin:-12px 0;border-radius:4px;}")
        self.tbar.valueChanged.connect(self._tbar_moved)
        self.tbar.sliderReleased.connect(self._tbar_released)
        tl = QLabel("T-bar"); tl.setAlignment(Qt.AlignCenter)
        mid.addWidget(tl)
        mid.addWidget(self.tbar)
        mid.addStretch(1)
        for w in (self.quick_combo, self.trans_ms):
            w.setFocusPolicy(Qt.ClickFocus)
        self.tbar.setFocusPolicy(Qt.NoFocus)
        midin = QWidget(); midin.setLayout(mid)
        mid.setContentsMargins(0, 0, 4, 0)
        for b in midin.findChildren(QPushButton):
            b.setFocusPolicy(Qt.NoFocus)
        # orta sütun alçak pencerede kaydırılabilir olsun; monitörlerin yüksekliğini zorlamasın
        midw = QScrollArea(); midw.setWidget(midin); midw.setWidgetResizable(True)
        midw.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        midw.setFrameShape(QScrollArea.NoFrame)
        midw.setFixedWidth(162)
        midw.setFocusPolicy(Qt.NoFocus)

        monitors = QHBoxLayout()
        pw = QWidget(); pw.setLayout(pcol)
        gw = QWidget(); gw.setLayout(gcol)
        monitors.addWidget(pw, 1); monitors.addWidget(midw); monitors.addWidget(gw, 1)
        upper = QWidget(); uv = QVBoxLayout(upper); uv.setContentsMargins(6, 6, 6, 0)
        uv.addLayout(top); uv.addLayout(monitors, 1)

        # --- alt: girişler
        bar = QHBoxLayout()
        for text, fn in ((tr("+ Medya Ekle"), self.add_dialog), (tr("+ Klasör"), self.add_folder), (tr("+ Renk"), self.add_color),
                         (tr("+ Yazı"), lambda: self.add_title("title")), (tr("+ Saat"), lambda: self.add_title("clock")),
                         (tr("+ Kamera"), lambda: self.add_source("camera")), (tr("+ Ekran"), lambda: self.add_source("screen"))):
            b = QPushButton(text); b.clicked.connect(fn); b.setFocusPolicy(Qt.NoFocus); bar.addWidget(b)
        bar.addStretch(1)
        bar.addWidget(QLabel(tr("Göster:")))
        self.filter_combo = QComboBox()
        self.filter_combo.addItem(tr("Tüm girişler"), "")
        from PySide6.QtGui import QPixmap
        for hex_, name in TAG_COLORS:
            pm = QPixmap(14, 14); pm.fill(QColor(hex_))
            self.filter_combo.addItem(pm, tr(name), hex_)
        self.filter_combo.setToolTip(tr("Renk etiketine göre grupla: yalnızca o renkteki girişleri göster"))
        self.filter_combo.setFocusPolicy(Qt.NoFocus)
        self.filter_combo.currentIndexChanged.connect(self._filter_changed)
        bar.addWidget(self.filter_combo)
        bar.addSpacing(10)
        self.cb_click_live = QCheckBox(tr("Tek tıkla doğrudan yayına al"))
        self.cb_click_live.setToolTip(tr("Açıkken kutucuğa tek tıklamak önizlemeyi atlayıp Hızlı Geçiş ile yayına alır"))
        self.cb_click_live.toggled.connect(self._opt_changed)
        bar.addWidget(self.cb_click_live)
        self.tile_area = TileArea(self)
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setWidget(self.tile_area)
        lower = QWidget(); lv = QVBoxLayout(lower); lv.setContentsMargins(6, 0, 6, 0)
        lv.addLayout(bar); lv.addWidget(scroll, 1)

        split = QSplitter(Qt.Vertical)
        split.addWidget(upper); split.addWidget(lower)
        split.setStretchFactor(0, 3); split.setStretchFactor(1, 2)
        lower.setMinimumHeight(200)
        split.setSizes([540, 300])
        self.setCentralWidget(split)
        self._update_headers()

    def _build_menus(self):
        m = self.menuBar().addMenu(tr("&Dosya"))

        def act(menu, text, fn, key=None):
            a = QAction(text, self); a.triggered.connect(fn)
            if key:
                a.setShortcut(QKeySequence(key))
            menu.addAction(a); return a
        act(m, tr("Yeni Proje"), self.new_project, QKeySequence.New)
        act(m, tr("Proje Aç…"), self.open_dialog, QKeySequence.Open)
        self.recent_menu = m.addMenu(tr("Son Projeler"))
        self.recent_menu.aboutToShow.connect(self._fill_recent)
        act(m, tr("Kaydet"), self.save, QKeySequence.Save)
        act(m, tr("Farklı Kaydet…"), self.save_as, QKeySequence("Ctrl+Shift+S"))
        m.addSeparator()
        act(m, tr("Çıkış"), self.close, QKeySequence("Ctrl+Q"))
        em = self.menuBar().addMenu(tr("Dü&zen"))
        self.act_undo = act(em, tr("Geri al"), self.undo, QKeySequence.Undo)
        self.act_redo = act(em, tr("Yinele"), self.redo, QKeySequence("Ctrl+Y"))
        self.act_redo.setShortcuts([QKeySequence("Ctrl+Y"), QKeySequence("Ctrl+Shift+Z")])
        self.act_undo.setEnabled(False); self.act_redo.setEnabled(False)
        mm = self.menuBar().addMenu(tr("&Girişler"))
        act(mm, tr("Medya Ekle…"), self.add_dialog, QKeySequence("Ctrl+I"))
        act(mm, tr("Klasör Ekle…"), self.add_folder)
        act(mm, tr("Düz Renk Ekle…"), self.add_color)
        act(mm, tr("Yazı / Alt Bant Ekle…"), lambda: self.add_title("title"), QKeySequence("Ctrl+T"))
        act(mm, tr("Saat / Geri Sayım Ekle…"), lambda: self.add_title("clock"))
        act(mm, tr("Kamera / Capture Kartı Ekle…"), lambda: self.add_source("camera"))
        act(mm, tr("Ekran Yakalama Ekle…"), lambda: self.add_source("screen"))
        mm.addSeparator()
        act(mm, tr("Önizlemedeki görseli düzenle…"), lambda: self.edit_image(self.preview_id), QKeySequence("Ctrl+E"))
        act(mm, tr("Önizlemedeki girişi kaldır"), lambda: self.remove_item(self.preview_id))
        om = self.menuBar().addMenu(tr("Çı&kış"))
        act(om, tr("Çıkışlar (birden fazla ekran)…"), self.open_outputs)
        act(om, tr("Uzaktan Kumanda (telefon / tablet)…"), self.open_remote)
        lm = self.menuBar().addMenu("🌐 Dil / Language")
        group = QActionGroup(self)
        for code, label in i18n.LANGUAGES:
            a = lm.addAction(label); a.setCheckable(True); a.setChecked(code == i18n.lang())
            a.triggered.connect(lambda _=False, c=code: self.set_language(c))
            group.addAction(a)
        self.btn_lang.setMenu(lm)
        hm = self.menuBar().addMenu(tr("&Yardım"))
        act(hm, tr("Kısayollar / Hakkında"), self.about)

    def _build_shortcuts(self):
        def sc(key, fn):
            def guarded():
                if QApplication.activeModalWidget() is None:
                    fn()
            s = QShortcut(QKeySequence(key), self, activated=guarded)
            s.setContext(Qt.ApplicationShortcut)
        sc("Space", lambda: self.transition(None))
        for _, kind, key in TRANSITION_BUTTONS:
            sc(key, lambda k=kind: self.transition(k))
        sc("Enter", lambda: self.transition("cut"))
        sc("B", self.toggle_ftb)
        sc("Right", lambda: self.step_live(1))
        sc("Left", lambda: self.step_live(-1))
        sc("PgDown", lambda: self.step_live(1, pages_only=True))
        sc("PgUp", lambda: self.step_live(-1, pages_only=True))
        sc("K", self.prog.toggle_pause)
        sc("N", self.music.toggle_pause)
        sc("M", lambda: self.btn_mute.toggle())
        sc("F11", lambda: self.btn_full.toggle())
        sc("O", self.toggle_overlay_key)
        for i in range(1, 10):
            sc(str(i), lambda i=i: self._num_preview(i - 1))
            sc(f"Ctrl+{i}", lambda i=i: self._num_live(i - 1))

    # ============================================================ Ayarlar <-> UI
    def _load_settings_into_ui(self):
        p = self.project
        self._loading = True
        self.quick_combo.setCurrentIndex(max(0, self.quick_combo.findData(p.default_transition)))
        self.trans_ms.setValue(p.default_transition_ms)
        self.vol.setValue(p.master_volume)
        self.btn_mute.setChecked(p.master_muted)
        self.cb_click_live.setChecked(p.click_to_live)
        self.music_bar.set_volume(p.music_volume, p.music_muted)
        self.btn_mute.setText(tr("🔇 Video sessiz") if p.master_muted else tr("🔊 Video sesi"))
        self._loading = False
        self._apply_master()

    def _opt_changed(self, *_):
        if self._loading:
            return
        p = self.project
        p.default_transition = self.quick_combo.currentData()
        p.default_transition_ms = self.trans_ms.value()
        p.click_to_live = self.cb_click_live.isChecked()
        self._mark_dirty()

    def _master_volume(self, v):
        self.vol_lbl.setText(f"{v}%")
        if not self._loading:
            self.project.master_volume = v
            self._mark_dirty()
        self._apply_master()

    def _master_mute(self, on):
        self.btn_mute.setText(tr("🔇 Video sessiz") if on else tr("🔊 Video sesi"))
        if not self._loading:
            self.project.master_muted = on
            self._mark_dirty()
        self._apply_master()

    def _apply_master(self):
        self.prog.master_volume = self.project.master_volume
        self.prog.master_muted = self.project.master_muted
        self.vol_lbl.setText(f"{self.project.master_volume}%")
        self.prog.apply_audio()
        self.music.volume = self.project.music_volume
        self.music.muted = self.project.music_muted
        self.music.apply_audio()

    def _music_volume(self, v):
        self.project.music_volume = v
        self._apply_master()
        self._mark_dirty()

    def _music_mute(self, on):
        self.project.music_muted = on
        self._apply_master()
        self._mark_dirty()

    # --- pencerenin her yerine dosya bırakma
    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        paths = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        proj = [p for p in paths if p.lower().endswith(PROJECT_EXT)]
        if proj:
            self.open_project(proj[0])
        else:
            self.add_files(paths)
        e.acceptProposedAction()

    # ============================================================ Ekranlar
    def _refresh_screens(self):
        screens = QGuiApplication.screens()
        self.screen_combo.blockSignals(True)
        self.screen_combo.clear()
        for i, s in enumerate(screens):
            g = s.geometry()
            primary = tr(" (ana ekran)") if s == QGuiApplication.primaryScreen() else ""
            self.screen_combo.addItem(f"{i + 1}: {s.name()} {g.width()}x{g.height()}{primary}")
        want = min(self.project.output_screen, len(screens) - 1)
        self.screen_combo.setCurrentIndex(max(0, want))
        self.screen_combo.blockSignals(False)
        self._apply_screen()
        if any(c.get("enabled") for c in (self.project.extra_outputs or [])):
            self._apply_extra_outputs()

    def _screen(self):
        screens = QGuiApplication.screens()
        i = self.screen_combo.currentIndex()
        return screens[i] if 0 <= i < len(screens) else QGuiApplication.primaryScreen()

    def _apply_screen(self):
        s = self._screen()
        g, dpr = s.geometry(), s.devicePixelRatio()
        w, h = int(g.width() * dpr), int(g.height() * dpr)
        self.prog.set_resolution(w, h)
        self.prev.set_resolution(w, h)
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
                self.statusBar().showMessage(tr("Uyarı: çıkış, kontrol penceresiyle aynı ekranda. Kapatmak için Esc."), 6000)
            self.output_win.show_on(self._screen())
            self.activateWindow()
        else:
            self.output_win.stop()

    # ============================================================ Ek çıkışlar
    def open_outputs(self):
        if self.outputs_dialog is None:
            self.outputs_dialog = OutputsDialog(self)
        self.outputs_dialog.reload()
        self.outputs_dialog.show(); self.outputs_dialog.raise_(); self.outputs_dialog.activateWindow()

    def set_extra_outputs(self, cfg):
        self.project.extra_outputs = cfg
        self._apply_extra_outputs()
        self._mark_dirty()

    def _apply_extra_outputs(self):
        screens = QGuiApplication.screens()
        cfg = list(self.project.extra_outputs or [])
        for i, c in enumerate(cfg):
            eng = self.prev if c.get("source") == "preview" else self.prog
            while len(self.extra_windows) <= i:
                self.extra_windows.append(None)
            w = self.extra_windows[i]
            if w is not None and w.engine is not eng:
                w.stop(); w.close(); w.deleteLater()
                w = self.extra_windows[i] = None
            if not c.get("enabled"):
                if w is not None:
                    w.stop()
                continue
            if w is None:
                w = OutputWindow(eng)
                w.setWindowTitle(tr("xMix - Çıkış") + f" {i + 2}")
                w.escapePressed.connect(lambda i=i: self._disable_extra(i))
                self.extra_windows[i] = w
            idx = int(c.get("screen", 0))
            scr = screens[idx] if 0 <= idx < len(screens) else QGuiApplication.primaryScreen()
            w.show_on(scr)
        for j in range(len(cfg), len(self.extra_windows)):
            if self.extra_windows[j] is not None:
                self.extra_windows[j].stop()
        n = sum(1 for c in cfg if c.get("enabled"))
        self.btn_outputs.setText(tr("🖥 Çıkışlar…") + (f" (+{n})" if n else ""))
        self.btn_outputs.setChecked(False)
        self.activateWindow()

    def _disable_extra(self, i):
        cfg = list(self.project.extra_outputs or [])
        if i < len(cfg):
            cfg[i] = dict(cfg[i], enabled=False)
            self.set_extra_outputs(cfg)
            if self.outputs_dialog is not None:
                self.outputs_dialog.reload()

    # ============================================================ Uzaktan kumanda
    def open_remote(self):
        RemoteDialog(self).exec()

    def set_remote(self, on, port, pin, save=True) -> bool:
        ok = True
        if on:
            ok = self.remote.start(port, pin)
        else:
            self.remote.stop()
            self.remote.port, self.remote.pin = port, pin
        if save:
            self.settings.setValue("remote_on", bool(on and ok))
            self.settings.setValue("remote_port", int(port))
            self.settings.setValue("remote_pin", pin)
        if on and ok:
            self.statusBar().showMessage(tr("Uzaktan kumanda açık: {url}").format(url=self.remote.urls()[0]), 8000)
        elif on:
            self.statusBar().showMessage(self.remote.last_error, 8000)
        return ok

    def remote_state(self) -> dict:
        def name(iid):
            it = self._item(iid)
            return f"{self._index(iid) + 1}. {it.name}" if it else ""
        items = []
        for it in self.project.items:
            v = abs(hash(json.dumps(it.snapshot(), sort_keys=True, default=str) + str(it.page))) % 10**8
            items.append({"id": it.id, "name": it.name, "kind": it.kind, "tag": it.tag, "v": v,
                          "overlay_ok": it.kind in OVERLAY_KINDS})
        return {"items": items, "preview_id": self.preview_id, "live_id": self.live_id,
                "overlay_id": self.overlay_id, "preview": name(self.preview_id), "live": name(self.live_id),
                "overlay": (self._item(self.overlay_id).name if self._item(self.overlay_id) else ""),
                "ftb": self.btn_ftb.isChecked(), "playlist_running": self.pl_running,
                "playlist_pos": self.pl_pos, "playlist_len": len(self.project.playlist)}

    def remote_command(self, a, iid) -> bool:
        if a == "preview":
            self.set_preview(iid)
        elif a == "live":
            self.set_preview(iid)
            return bool(self.go_live(iid, None))
        elif a == "quick":
            self.transition(None)
        elif a == "cut":
            self.transition("cut")
        elif a == "ftb":
            self.toggle_ftb()
        elif a == "next":
            self.step_live(1)
        elif a == "prev":
            self.step_live(-1)
        elif a == "playlist":
            self.pl_toggle()
        elif a == "overlay":
            self.toggle_overlay(iid)
        elif a == "overlay_off":
            self.set_overlay(None)
        else:
            return False
        return True

    def remote_snapshot(self, which):
        """Telefondaki küçük önizleme / yayın ekranları için anlık görüntü."""
        eng = {"preview": self.prev, "program": self.prog}.get(which)
        if eng is None:
            return None
        from PySide6.QtGui import QImage, QPainter
        img = QImage(480, 270, QImage.Format_RGB32)
        img.fill(Qt.black)
        p = QPainter(img)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        eng.scene.render(p)
        p.end()
        return img

    def remote_thumb(self, iid):
        it = self._item(iid)
        if not it:
            return None
        from .widgets import make_thumb
        return make_thumb(it)

    # ============================================================ Geri al / yinele
    def _snapshot(self) -> str:
        return json.dumps({"items": [it.snapshot() for it in self.project.items],
                           "playlist": self.project.playlist}, sort_keys=True, ensure_ascii=False, default=str)

    def _track_undo(self):
        snap = self._snapshot()
        if snap == self._snap:
            return
        now = time.monotonic()
        # sürgü gibi art arda gelen küçük değişiklikleri tek adımda topla
        if not (self._undo and now - self._snap_time < 0.6 and self._snap_merge):
            self._undo.append(self._snap)
            del self._undo[:-100]
        self._snap = snap
        self._snap_time = now
        self._snap_merge = True
        self._redo.clear()
        self._update_undo_ui()

    _snap_merge = False

    def _update_undo_ui(self):
        for w in (self.btn_undo, getattr(self, "act_undo", None)):
            if w is not None:
                w.setEnabled(bool(self._undo))
        for w in (self.btn_redo, getattr(self, "act_redo", None)):
            if w is not None:
                w.setEnabled(bool(self._redo))

    def _reset_undo(self):
        self._undo.clear(); self._redo.clear()
        self._snap = self._snapshot()
        self._snap_merge = False
        self._update_undo_ui()

    def undo(self):
        if not self._undo:
            return
        self._redo.append(self._snapshot())
        self._restore(self._undo.pop())
        self.statusBar().showMessage(tr("Geri alındı."), 2000)

    def redo(self):
        if not self._redo:
            return
        self._undo.append(self._snapshot())
        self._restore(self._redo.pop())
        self.statusBar().showMessage(tr("Yinelendi."), 2000)

    def _restore(self, snap: str):
        data = json.loads(snap)
        pages = {it.id: it.page for it in self.project.items}
        old = {it.id: it for it in self.project.items}
        items = []
        for d in data["items"]:
            it = MediaItem.from_dict(d, None)
            it.page = pages.get(it.id, 0)
            prev = old.get(it.id)
            # değişmeyen girişler aynı nesne olarak kalsın (yayındaki görüntü bozulmasın)
            items.append(prev if prev is not None and prev.snapshot() == it.snapshot() else it)
        self.project.items = items
        self.project.playlist = data["playlist"]
        ids = {it.id for it in items}
        if self.overlay_id and self.overlay_id not in ids:
            self.set_overlay(None)
        if self.preview_id and self.preview_id not in ids:
            self.preview_id = None
            self.prev.show(None, "cut")
        elif self.preview_id:
            it = self._item(self.preview_id)
            if it is not old.get(self.preview_id):
                self.prev.show(it, "cut")
        # yayındaki giriş değiştiyse (ör. yazı metni) yeni hâliyle güncelle, kaldırıldıysa olduğu gibi kalsın
        if self.live_id in ids and self._item(self.live_id) is not old.get(self.live_id):
            it = self._item(self.live_id)
            if it.kind in ("title", "clock", "color", "image", "document") and not self.btn_ftb.isChecked():
                self.prog.show(it, "cut")
        if self.overlay_id in ids and self._item(self.overlay_id) is not old.get(self.overlay_id):
            self.prog.set_overlay(self._item(self.overlay_id), 0)
            self.prev.set_overlay(self._item(self.overlay_id), 0)
        self._snap = snap
        self._snap_merge = False
        self._rebuild_tiles()
        self._update_headers()
        if not self.dirty:
            self.dirty = True
            self._update_title()
        self._update_undo_ui()

    # ============================================================ Girişler
    def _item(self, item_id) -> MediaItem | None:
        for it in self.project.items:
            if it.id == item_id:
                return it
        return None

    def _index(self, item_id) -> int:
        for i, it in enumerate(self.project.items):
            if it.id == item_id:
                return i
        return -1

    def _rebuild_tiles(self):
        flow = self.tile_area.flow
        while flow.count():
            w = flow.takeAt(0).widget()
            if w is self.tile_area.hint:
                w.hide()
            elif w:
                w.setParent(None); w.deleteLater()
        self.tiles.clear()
        shown = 0
        for i, it in enumerate(self.project.items):
            if self.tag_filter and it.tag != self.tag_filter:
                continue
            shown += 1
            t = InputTile(it, i)
            t.clicked.connect(self.on_tile_click)
            t.quickPlay.connect(lambda iid: self.go_live(iid, None))
            t.cutLive.connect(lambda iid: self.go_live(iid, "cut"))
            t.toggleMute.connect(self.toggle_mute)
            t.toggleLoop.connect(self.toggle_loop)
            t.openSettings.connect(self.item_settings)
            t.removeMe.connect(self.remove_item)
            t.moveBy.connect(self.move_item)
            t.editImage.connect(self.edit_image)
            t.openPages.connect(self.open_pages)
            t.playMusic.connect(self.play_music)
            t.toggleOverlay.connect(self.toggle_overlay)
            t.rename.connect(self.rename_item)
            t.setTag.connect(self.set_tag)
            t.duplicate.connect(self.duplicate_item)
            flow.addWidget(t)
            self.tiles[it.id] = t
        if self.project.items and not shown:
            self.tile_area.hint.setText(tr("Bu renk etiketinde giriş yok. Sağ tık → Renk etiketi ile girişleri gruplayın."))
        else:
            self.tile_area.hint.setText(tr("Görsel, video, ses, PDF veya PowerPoint dosyalarını pencereye sürükleyip bırakın ya da “+ Medya Ekle”ye tıklayın."))
        QTimer.singleShot(0, self.tile_area._fit_height)
        if not shown:
            self.tile_area.hint.setParent(self.tile_area)
            flow.addWidget(self.tile_area.hint)
            self.tile_area.hint.show()
        self._update_tile_states()
        if self.playlist_win is not None:
            self.playlist_win.refresh()

    def _update_tile_states(self):
        for iid, t in self.tiles.items():
            t.set_state(iid == self.preview_id, iid == self.live_id)
            t.set_overlay(iid == self.overlay_id)

    def _update_tile(self, it: MediaItem, thumb=False):
        t = self.tiles.get(it.id)
        if t:
            t.update_item(it, self._index(it.id), thumb)

    def _page_info(self, it):
        if it and it.kind == "document":
            n = docs.page_count(it.path) if docs.pdf_path_for(it.path) else 0
            return tr("  [sayfa {page}/{total}]").format(page=it.page + 1, total=n) if n else tr("  [hazırlanıyor…]")
        return ""

    def _update_headers(self):
        p, l = self._item(self.preview_id), self._item(self.live_id)
        pi, li = self._index(self.preview_id), self._index(self.live_id)
        self.prev_header.setText(tr("ÖNİZLEME") + f"  —  {pi + 1}. {p.name}{self._page_info(p)}" if p
                                 else tr("ÖNİZLEME  —  (bir girişe tıklayın)"))
        if self.btn_ftb.isChecked():
            txt = tr("YAYIN  —  SİYAH EKRAN")
        else:
            txt = tr("YAYIN") + f"  —  {li + 1}. {l.name}{self._page_info(l)}" if l else tr("YAYIN  —  boş")
        if self.pl_running:
            txt += f"   [PLAYLIST {self.pl_pos + 1}/{len(self.project.playlist)}]"
        ov = self._item(self.overlay_id)
        if ov:
            txt += "   + ▣ " + ov.name
        self.prog_header.setText(txt)
        if hasattr(self, "btn_ov_off"):
            self.btn_ov_off.setChecked(ov is not None)

    def add_files(self, paths):
        added = 0
        for p in paths:
            if os.path.isdir(p):
                inner = sorted(os.path.join(p, f) for f in os.listdir(p))
                added += self.add_files([f for f in inner if os.path.isfile(f)]) or 0
                continue
            kind = media_kind(p)
            if not kind:
                continue
            self.project.items.append(MediaItem(path=os.path.abspath(p), kind=kind,
                                                duration=self.project.default_duration))
            if kind == "document":
                docs.ensure_ready(os.path.abspath(p))
            if kind == "audio":
                self.covers.request(os.path.abspath(p))
            added += 1
        if added:
            self._rebuild_tiles()
            self._mark_dirty()
            if self.preview_id is None:
                self.set_preview(self.project.items[0].id)
        return added

    def add_dialog(self):
        exts = " ".join("*" + e for e in sorted(IMAGE_EXT | VIDEO_EXT | DOC_EXT | AUDIO_EXT))
        dexts = " ".join("*" + e for e in sorted(DOC_EXT))
        aexts = " ".join("*" + e for e in sorted(AUDIO_EXT))
        files, _ = QFileDialog.getOpenFileNames(
            self, tr("Medya Ekle"), self.settings.value("last_dir", ""),
            tr("Tüm desteklenenler ({exts});;Ses / Müzik ({aexts});;PDF ve Sunumlar ({dexts});;Tüm Dosyalar (*)")
            .format(exts=exts, aexts=aexts, dexts=dexts))
        if files:
            self.settings.setValue("last_dir", os.path.dirname(files[0]))
            self.add_files(files)

    def add_folder(self):
        d = QFileDialog.getExistingDirectory(self, tr("Klasör Ekle"), self.settings.value("last_dir", ""))
        if d:
            self.add_files([d])

    def add_color(self):
        c = QColorDialog.getColor(QColor("black"), self, tr("Düz Renk Seç"))
        if c.isValid():
            self.project.items.append(MediaItem(path="", kind="color", name=tr("Renk") + f" {c.name()}",
                                                color=c.name(), duration=self.project.default_duration))
            self._rebuild_tiles()
            self._mark_dirty()

    def _append_item(self, it: MediaItem):
        if self.tag_filter:
            it.tag = self.tag_filter
        self.project.items.append(it)
        self._rebuild_tiles()
        self._mark_dirty()
        self.set_preview(it.id)

    def add_title(self, kind="title"):
        """Yazı / alt bant veya saat / geri sayım girişi ekle."""
        it = titles.default_title(kind)
        it.duration = self.project.default_duration
        dlg = TitleDialog(it, self)
        if dlg.exec():
            dlg.apply()
            self._append_item(it)

    def add_source(self, kind="camera"):
        """Kamera / capture kartı veya ekran yakalama girişi ekle."""
        it = MediaItem(path="", kind=kind, name=tr("Kamera") if kind == "camera" else tr("Ekran"),
                       duration=self.project.default_duration)
        if kind == "camera" and not sources.cameras():
            QMessageBox.information(self, APP_NAME, tr("Bilgisayarda kamera veya capture kartı bulunamadı.\n"
                                                       "Cihazı takıp tekrar deneyin."))
            return
        dlg = SourceDialog(it, self, new=True)
        if dlg.exec():
            dlg.apply()
            self._append_item(it)

    def rename_item(self, item_id):
        it = self._item(item_id)
        if not it:
            return
        name, ok = QInputDialog.getText(self, tr("Yeniden adlandır"), tr("Giriş adı:"), text=it.name)
        if ok and name.strip():
            it.name = name.strip()
            self._update_tile(it)
            if self.playlist_win is not None:
                self.playlist_win.refresh()
            self._update_headers()
            self._mark_dirty()

    def set_tag(self, item_id, color):
        it = self._item(item_id)
        if not it:
            return
        it.tag = color
        if self.tag_filter and color != self.tag_filter:
            self._rebuild_tiles()
        else:
            self._update_tile(it)
        self._mark_dirty()

    def duplicate_item(self, item_id):
        it = self._item(item_id)
        if not it:
            return
        import copy
        import uuid
        new = copy.deepcopy(it)
        new.id = uuid.uuid4().hex[:12]
        new.name = it.name + tr(" (kopya)")
        self.project.items.insert(self._index(item_id) + 1, new)
        if new.kind == "audio":
            self.covers.request(new.path)
        self._rebuild_tiles()
        self._mark_dirty()

    def _filter_changed(self, *_):
        self.tag_filter = self.filter_combo.currentData() or ""
        self._rebuild_tiles()

    # ============================================================ Üst katman (overlay)
    def toggle_overlay(self, item_id):
        """Girişi yayındaki görüntünün üstüne bindir; zaten üstteyse kaldır."""
        it = self._item(item_id)
        if not it or it.kind not in OVERLAY_KINDS:
            return
        if not it.exists:
            self.statusBar().showMessage(tr("Dosya bulunamadı: {path}").format(path=it.path), 5000)
            self._update_tile_states()
            return
        if self.overlay_id == item_id:
            self.set_overlay(None)
        else:
            self.set_overlay(item_id)

    def set_overlay(self, item_id):
        it = self._item(item_id) if item_id else None
        self.prog.set_overlay(it, 400)
        self.prev.set_overlay(it, 400)   # önizlemede de görünsün: fareyle taşınabilir
        self.prev_view.setToolTip(tr("Üst katmanı fareyle sürükleyerek taşıyın, tekerlekle büyütüp küçültün, "
                                     "çift tıklayarak ilk yerine alın.") if it else "")
        self.overlay_id = it.id if it else None
        if it:
            self._last_overlay_id = it.id
        self._update_tile_states()
        self._update_headers()

    def _overlay_moved(self):
        for eng in (self.prev, self.prog):
            if eng.overlay is not None:
                eng.overlay.apply_ov_transform()

    def _overlay_edited(self):
        it = self._item(self.overlay_id)
        if it:
            self._update_tile(it, thumb=False)
        self._mark_dirty()

    def toggle_overlay_key(self):
        if self.overlay_id:
            self.set_overlay(None)
        elif self._last_overlay_id and self._item(self._last_overlay_id):
            self.set_overlay(self._last_overlay_id)
        else:
            self._update_headers()
            self.statusBar().showMessage(tr("Üst katman yok. Yazı, saat veya görsel kutucuğundaki ▣ ile bindirin."), 4000)

    def remove_item(self, item_id):
        it = self._item(item_id)
        if not it:
            return
        if item_id == self.overlay_id:
            self.set_overlay(None)
        self.project.items.remove(it)
        if self.music.item is it:
            self.music.stop()
        before = len(self.project.playlist)
        cur = self.project.playlist[self.pl_pos] if 0 <= self.pl_pos < before else None
        self.project.playlist[:] = [e for e in self.project.playlist if e["id"] != item_id]
        self.pl_pos = self.project.playlist.index(cur) if cur in self.project.playlist else -1
        if not self.project.playlist:
            self.pl_stop()
        w = self.pages_windows.pop(item_id, None)
        if w:
            w.close()
        if item_id == self.preview_id:
            self.preview_id = None
            self.prev.show(None, "cut")
        self._rebuild_tiles()
        self._update_headers()
        self._mark_dirty()

    def move_item(self, item_id, d):
        i = self._index(item_id)
        n = i + d
        items = self.project.items
        if 0 <= i < len(items) and 0 <= n < len(items):
            items[i], items[n] = items[n], items[i]
            self._rebuild_tiles()
            self._update_headers()
            self._mark_dirty()

    def move_item_to(self, item_id, target_id):
        items = self.project.items
        i = self._index(item_id)
        if i < 0 or item_id == target_id:
            return
        it = items.pop(i)
        j = self._index(target_id) if target_id else len(items)
        if target_id and j >= i:
            j += 1   # sağa taşırken hedefin sağına koy
        items.insert(max(0, min(j, len(items))), it)
        self._rebuild_tiles()
        self._update_headers()
        self._mark_dirty()

    def play_music(self, item_id):
        """Ses girişini arka plan müzik kanalında çal (yayındaki görüntü değişmez)."""
        it = self._item(item_id)
        if not it or it.kind != "audio":
            return
        if not it.exists:
            self.statusBar().showMessage(tr("Dosya bulunamadı: {path}").format(path=it.path), 5000)
            return
        self.music.play(it)
        self.statusBar().showMessage(tr("♫ Sadece ses yayında (ekran değişmedi): {name}").format(name=it.name), 4000)

    def _on_cover_ready(self, path):
        for it in self.project.items:
            if it.kind == "audio" and it.path == path:
                self._update_tile(it, thumb=True)
        if self.playlist_win is not None:
            self.playlist_win.refresh()

    def _on_music_finished(self, iid):
        pl = self.project.playlist
        if self.pl_running and 0 <= self.pl_pos < len(pl) and pl[self.pl_pos]["id"] == iid:
            self.pl_step(1)

    def toggle_mute(self, item_id):
        it = self._item(item_id)
        if it:
            it.muted = not it.muted
            self._update_tile(it)
            self.prog.apply_audio()
            self.music.apply_audio()
            self._mark_dirty()

    def toggle_loop(self, item_id):
        it = self._item(item_id)
        if it:
            it.loop = not it.loop
            for eng in (self.prog, self.prev):
                if eng.item is it and eng.player:
                    eng.player.setLoops(QMediaPlayer.Infinite if it.loop else 1)
            self._update_tile(it)
            self._mark_dirty()

    def item_settings(self, item_id):
        it = self._item(item_id)
        if not it:
            return
        if it.kind in ("title", "clock"):
            dlg = TitleDialog(it, self)
            if dlg.exec():
                old = (it.clock_mode, it.count_secs)
                dlg.apply()
                if it.kind == "clock" and (it.clock_mode, it.count_secs) != old:
                    titles.reset_clock(it.id)
                    for eng in (self.prev, self.prog):
                        for lay in (eng.current, eng.overlay):
                            if lay is not None and lay.item is it:
                                lay.clock = titles.clock_state(it.id)
                self._after_settings(it)
            return
        if it.kind in LIVE_KINDS:
            dlg = SourceDialog(it, self, on_fx=lambda: self._refresh_engines(it))
            if dlg.exec():
                old_key = sources.source_key(it)
                dlg.apply()
                if sources.source_key(it) != old_key:
                    # cihaz değişti: açık görüntüleri yeni kaynakla yeniden başlat
                    if self.prev.item is it:
                        self.prev.show(it, "cut")
                    if self.prog.item is it:
                        self.prog.show(it, "cut")
                self._after_settings(it)
            else:
                self._refresh_engines(it)
            return
        dlg = ItemDialog(it, self, on_edit_image=self.edit_image, on_fx=lambda: self._refresh_engines(it))
        if dlg.exec():
            dlg.apply()
            self._update_tile(it, thumb=True)
            if self.playlist_win is not None:
                self.playlist_win.refresh()
            self._refresh_engines(it)
            self.prog.apply_audio()
            if self.music.item is it:
                self.music.set_loop(it.loop)
                self.music.apply_audio()
            self._update_headers()
            self._mark_dirty()

    def _after_settings(self, it):
        self._update_tile(it, thumb=True)
        if self.playlist_win is not None:
            self.playlist_win.refresh()
        self._refresh_engines(it)
        self.prog.apply_audio()
        self._update_headers()
        self._mark_dirty()

    def edit_image(self, item_id):
        it = self._item(item_id)
        if not it or it.kind != "image":
            return
        if not it.exists:
            QMessageBox.warning(self, APP_NAME, tr("Dosya bulunamadı:") + "\n" + it.path)
            return
        dlg = ImageEditDialog(it.path, it.edits, self)
        if dlg.exec():
            it.edits = dlg.result_edits()
            self._update_tile(it, thumb=True)
            self._refresh_engines(it)
            self._mark_dirty()

    def _refresh_engines(self, it):
        for eng in (self.prev, self.prog):
            eng.refresh_item(it)

    # ============================================================ PDF / PPTX
    def _on_doc_ready(self, path):
        for it in self.project.items:
            if it.kind == "document" and it.path == path:
                n = docs.page_count(path)
                it.page = max(0, min(it.page, n - 1))
                self._update_tile(it, thumb=True)
                self._refresh_engines(it)
                w = self.pages_windows.get(it.id)
                if w:
                    w.reload()
        self._update_headers()

    def _on_doc_failed(self, path, msg):
        for it in self.project.items:
            if it.path == path:
                self._update_tile(it, thumb=True)
        QMessageBox.warning(self, APP_NAME, tr("{name} açılamadı.").format(name=os.path.basename(path)) + f"\n\n{msg}")

    def change_page(self, item_id, page):
        it = self._item(item_id)
        if not it or it.kind != "document" or not docs.pdf_path_for(it.path):
            return False
        n = docs.page_count(it.path)
        page = max(0, min(page, n - 1))
        if page == it.page:
            return False
        it.page = page
        self._refresh_engines(it)
        self._update_tile(it, thumb=True)
        w = self.pages_windows.get(it.id)
        if w:
            w.sync()
        self._update_headers()
        self._mark_dirty()
        if it.id == self.live_id:
            self._schedule_auto(it)
        return True

    def open_pages(self, item_id):
        it = self._item(item_id)
        if not it or it.kind != "document":
            return
        w = self.pages_windows.get(item_id)
        if w is None:
            w = PagesWindow(self, it)
            self.pages_windows[item_id] = w
        w.show(); w.raise_(); w.activateWindow()

    def step_live(self, d, pages_only=False):
        """→/←: yayındaki belge varsa önce sayfa değiştir, sayfa bitince sıradaki girişe geç."""
        it = self._item(self.live_id)
        if it and it.kind == "document" and self.change_page(it.id, it.page + d):
            return
        if pages_only:
            return
        if self.pl_running:
            self.pl_step(d)
        elif d > 0:
            self.next_live()
        else:
            self.prev_live()

    def _auto_tick(self):
        if not self.pl_running:
            return
        if self.prog.manual_active:
            # T-bar elle tutuluyor: geçişi yarıda kesip atlamak yerine bırakılmasını bekle
            self.adv_timer.start(500)
            return
        it = self._item(self.live_id)
        if it and it.kind == "document" and self.change_page(it.id, it.page + 1):
            return
        self.pl_step(1)

    # ============================================================ Playlist
    def open_playlist(self):
        if self.playlist_win is None:
            self.playlist_win = PlaylistWindow(self)
        self.playlist_win.refresh()
        self.playlist_win.show(); self.playlist_win.raise_(); self.playlist_win.activateWindow()

    def _pl_ui(self):
        n = len(self.project.playlist)
        if self.pl_running:
            self.btn_pl_run.setText(tr("■ Playlist durdur"))
            self.btn_pl_run.setStyleSheet("background:#8a1c1c;")
            self.pl_status.setText("<span style='color:#4cd964'>● " + tr("çalıyor") + f" {self.pl_pos + 1}/{n}</span>")
        else:
            self.btn_pl_run.setText(tr("▶ Playlist başlat"))
            self.btn_pl_run.setStyleSheet("")
            self.pl_status.setText(tr("{n} öğe").format(n=n) if n else tr("boş"))
        if self.playlist_win is not None:
            self.playlist_win.sync()
        self._update_headers()

    def pl_toggle(self):
        if self.pl_running:
            self.pl_stop()
        else:
            self.pl_start()

    def pl_start(self, pos=None):
        pl = self.project.playlist
        if not pl:
            self.statusBar().showMessage(tr("Playlist boş. Playlist sayfasından giriş ekleyin."), 4000)
            self.open_playlist()
            return
        if pos is None:
            pos = self.pl_pos if 0 <= self.pl_pos < len(pl) else 0
        self.pl_running = True
        if not self._pl_play(pos, 1):
            self.pl_stop()

    def pl_stop(self):
        self.pl_running = False
        self.adv_timer.stop()
        self._pl_ui()

    def pl_step(self, d):
        """Playlist'te sonraki/önceki öğe (durmuşsa da çalışır ve başlatır)."""
        pl = self.project.playlist
        if not pl:
            return
        start = self.pl_pos + d if 0 <= self.pl_pos < len(pl) else (0 if d > 0 else len(pl) - 1)
        self.pl_running = True
        if not self._pl_play(start, d):
            self.pl_stop()

    def _pl_play(self, pos, d) -> bool:
        pl = self.project.playlist
        n = len(pl)
        for _ in range(n):
            if pos >= n or pos < 0:
                if not self.project.loop_playlist:
                    self.statusBar().showMessage(tr("Playlist bitti."), 4000)
                    return False
                pos %= n
            e = pl[pos]
            it = self._item(e["id"])
            if it and it.exists:
                self.pl_pos = pos
                if it.kind == "document" and it.page != 0:
                    it.page = 0
                    self._refresh_engines(it)
                    self._update_tile(it, thumb=True)
                self.go_live(it.id, e.get("transition"), from_playlist=True)
                self._pl_ui()
                return True
            pos += d
        return False

    def _pl_entry_for(self, it):
        pl = self.project.playlist
        if self.pl_running and 0 <= self.pl_pos < len(pl) and pl[self.pl_pos]["id"] == it.id:
            return pl[self.pl_pos]
        return None

    # ============================================================ Önizleme / Yayın
    def on_tile_click(self, item_id):
        if self.project.click_to_live:
            self.set_preview(item_id)
            self.go_live(item_id, None)
        else:
            self.set_preview(item_id)

    def set_preview(self, item_id):
        it = self._item(item_id)
        if not it:
            return
        self.preview_id = item_id
        self.project.current_index = self._index(item_id)
        if it.exists:
            self.prev.show(it, "cut")
        self._update_tile_states()
        self._update_headers()
        if it.kind == "document":
            docs.ensure_ready(it.path)

    def transition(self, kind):
        """Önizlemedeki girişi yayına al."""
        if self.preview_id is None:
            self.statusBar().showMessage(tr("Önce bir girişe tıklayıp önizlemeye alın."), 3000)
            return
        start = 0
        if self.prev.item and self.prev.item.id == self.preview_id and self.prev.player:
            start = self.prev.player.position()
        self.go_live(self.preview_id, kind, start)

    def go_live(self, item_id, kind=None, start_pos=0, from_playlist=False, manual=False):
        it = self._item(item_id)
        if not it:
            return False
        if self.pl_running and not from_playlist:
            # Elle yayına alındı: girişi playlist'teyse oradan devam et, değilse playlist'i durdur
            ids = [e["id"] for e in self.project.playlist]
            if item_id in ids:
                self.pl_pos = ids.index(item_id)
            else:
                self.pl_stop()
                self.statusBar().showMessage(tr("Playlist durduruldu (playlist dışı bir giriş yayına alındı)."), 4000)
        if not it.exists:
            self.statusBar().showMessage(tr("Dosya bulunamadı: {path}").format(path=it.path), 5000)
            return False
        if (it.kind in ("title", "clock") and it.bg_opacity < 100 and not manual and not from_playlist):
            # Şeffaf arka planlı yazı / saat: yayındaki görüntü kalsın, yazı onun üstüne bindirilsin
            if self.overlay_id != it.id:
                self.set_overlay(it.id)
            self.statusBar().showMessage(tr("Arka planı şeffaf olduğu için yayındaki görüntünün üstüne bindirildi "
                                            "(üst katman). Kaldırmak için O veya ▣."), 5000)
            return True
        kind = kind or self.project.default_transition
        self.adv_timer.stop()
        if it.kind == "audio":
            # "Görsel ile yayınla": ses müzik kanalında çalar, ekranda kapak resmi (yoksa siyah) görünür.
            # ("Sadece ses" için play_music kullanılır.)
            self.music.play(it)
            if self.btn_ftb.isChecked():
                self._ftb_off_silent()
            if manual:
                self.prog.begin_manual(it, kind)
            else:
                self.prog.show(it, kind, self.project.default_transition_ms)
            self.live_id = item_id
            self._update_tile_states()
            self._update_headers()
            if self.pl_running:
                self._pl_ui()
            return True
        if self.btn_ftb.isChecked():
            self._ftb_off_silent()
        if manual:
            self.prog.begin_manual(it, kind, start_pos)
        else:
            self.prog.show(it, kind, self.project.default_transition_ms, start_pos)
        self.live_id = item_id
        self._update_tile_states()
        self._update_headers()
        self._schedule_auto(it)
        if self.pl_running:
            self._pl_ui()
        return True

    # ============================================================ T-bar
    def _tbar_set(self, v):
        self.tbar.blockSignals(True)
        self.tbar.setValue(v)
        self.tbar.blockSignals(False)

    def _tbar_moved(self, v):
        if getattr(self, "_tbar_lock", False):
            return
        if not self._tbar_active:
            if v <= 0:
                return
            if self.preview_id is None or self._item(self.preview_id) is None:
                self._tbar_set(0)
                self.statusBar().showMessage(tr("Önce bir girişe tıklayıp önizlemeye alın."), 3000)
                return
            start = 0
            if self.prev.item and self.prev.item.id == self.preview_id and self.prev.player:
                start = self.prev.player.position()
            prev_live = self.live_id
            self._tbar_active = True
            if not self.go_live(self.preview_id, self.project.default_transition, start, manual=True):
                self._tbar_active = False
                self._tbar_set(0)
                return
            self._tbar_prev_live = prev_live
        if v >= self.tbar.maximum():
            self.prog.manual_finish()
        elif v <= 0 and not self.tbar.isSliderDown():
            self.prog.manual_cancel()
        else:
            # Sürgü basılıyken en başa kadar geri çekilse de geçiş iptal edilmez, 0 noktasında bekler;
            # böylece ileri-geri sallarken yeni katman tekrar tekrar kurulmaz ve sürgü kilitlenmez.
            self.prog.manual_progress(v / self.tbar.maximum())

    def _tbar_released(self):
        self._tbar_lock = False
        if self._tbar_active:
            if self.tbar.value() <= 0:
                self.prog.manual_cancel()   # en başta bırakıldı: vazgeç
            # yarıda bırakılırsa geçiş o noktada bekler; sürgü tekrar çekilerek tamamlanır veya iptal edilir
        else:
            self._tbar_set(0)

    def _tbar_ended(self, completed):
        """T-bar geçişi bitti (completed) veya geri çekilerek iptal edildi."""
        self._tbar_active = False
        if not completed:
            self.live_id = self._tbar_prev_live
            self._update_tile_states()
            self._update_headers()
        self._tbar_prev_live = None
        if completed and self.tbar.isSliderDown():
            self._tbar_lock = True   # sona ulaştı: bırakılınca sıfırlanır
        else:
            self._tbar_set(0)


    def _schedule_auto(self, it):
        self.adv_timer.stop()
        e = self._pl_entry_for(it) if it else None
        if e is None or it.kind in ("video", "audio") or self.btn_ftb.isChecked():
            return
        dur = e.get("duration") or it.duration
        if dur > 0:
            self.adv_timer.start(int(dur * 1000) + max(0, self.project.default_transition_ms))

    def _neighbour(self, d):
        items = self.project.items
        n = len(items)
        if not n:
            return None
        cur = self._index(self.live_id)
        if cur < 0:
            cur = self._index(self.preview_id) - d if self.preview_id else -1 if d > 0 else n
        for _ in range(n):
            cur += d
            if cur >= n or cur < 0:
                if not self.project.loop_playlist:
                    return None
                cur %= n
            if items[cur].exists:
                return items[cur].id
        return None

    def next_live(self):
        iid = self._neighbour(1)
        if iid:
            self.go_live(iid, None)
        else:
            self.adv_timer.stop()

    def prev_live(self):
        iid = self._neighbour(-1)
        if iid:
            self.go_live(iid, None)

    def _num_preview(self, i):
        if 0 <= i < len(self.project.items):
            self.set_preview(self.project.items[i].id)

    def _num_live(self, i):
        if 0 <= i < len(self.project.items):
            self.go_live(self.project.items[i].id, None)

    def toggle_ftb(self):
        self.btn_ftb.setChecked(not self.btn_ftb.isChecked())
        self._apply_ftb()

    def _ftb_off_silent(self):
        """Yeni giriş yayına alınırken siyah ekranı kapat (eski girişi geri getirmeden)."""
        self.btn_ftb.setChecked(False)
        self.ftb_restore = None
        self.prog.set_overlay_hidden(False)

    def _apply_ftb(self):
        if self.btn_ftb.isChecked():
            self.adv_timer.stop()
            self.ftb_restore = self.live_id
            self.prog.black(self.project.default_transition_ms or 600)
            self.prog.set_overlay_hidden(True)
        else:
            self.prog.set_overlay_hidden(False)
            it = self._item(self.ftb_restore)
            if it and it.exists:
                self.prog.show(it, "fade", self.project.default_transition_ms or 600)
                self.live_id = it.id
                self._schedule_auto(it)
            self.ftb_restore = None
        self._update_tile_states()
        self._update_headers()

    def _on_video_finished(self):
        it = self._item(self.live_id)
        if it and self._pl_entry_for(it) is not None and not it.loop:
            self.pl_step(1)

    # ============================================================ Proje
    def _mark_dirty(self):
        if self._loading:
            return
        self._track_undo()
        if not self.dirty:
            self.dirty = True
            self._update_title()
        self._update_headers()

    def _update_title(self):
        name = os.path.basename(self.path) if self.path else tr("Adsız proje")
        self.setWindowTitle(f"{'*' if self.dirty else ''}{name} - {APP_NAME} {__version__}")

    def _confirm_discard(self) -> bool:
        if not self.dirty:
            return True
        box = QMessageBox(QMessageBox.Question, APP_NAME, tr("Projede kaydedilmemiş değişiklikler var. Kaydedilsin mi?"),
                          QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel, self)
        box.button(QMessageBox.Save).setText(tr("Kaydet"))
        box.button(QMessageBox.Discard).setText(tr("Kaydetme"))
        box.button(QMessageBox.Cancel).setText(tr("İptal"))
        r = box.exec()
        if r == QMessageBox.Save:
            return self.save()
        return r == QMessageBox.Discard

    def _load_project_into_ui(self):
        self.adv_timer.stop()
        self.pl_running = False
        self.pl_pos = -1
        self.preview_id = self.live_id = self.ftb_restore = None
        self._loading = True
        self.btn_ftb.setChecked(False)
        self._loading = False
        self.prog.show(None, "cut")
        self.prev.show(None, "cut")
        self.prog.set_overlay(None, 0)
        self.prev.set_overlay(None, 0)
        self.prog.set_overlay_hidden(False)
        self.overlay_id = self._last_overlay_id = None
        for w in list(self.pages_windows.values()):
            w.close()
        self.pages_windows.clear()
        self.music.stop()
        for it in self.project.items:
            if it.kind == "document":
                docs.ensure_ready(it.path)
            if it.kind == "audio":
                self.covers.request(it.path)
        self._load_settings_into_ui()
        self._refresh_screens()
        self._rebuild_tiles()
        ci = self.project.current_index
        if self.project.items:
            self.set_preview(self.project.items[ci if 0 <= ci < len(self.project.items) else 0].id)
        if self.playlist_win is not None:
            self.playlist_win.refresh()
        self._pl_ui()
        self._apply_extra_outputs()
        if self.outputs_dialog is not None:
            self.outputs_dialog.reload()
        self._reset_undo()
        if self.project.auto_advance and self.project.playlist:
            QTimer.singleShot(500, lambda: self.pl_start(0))

    def new_project(self):
        if not self._confirm_discard():
            return
        self.project = Project()
        self.path = None
        self.dirty = False
        self._load_project_into_ui()
        self._update_title()

    def open_dialog(self):
        if not self._confirm_discard():
            return
        f, _ = QFileDialog.getOpenFileName(self, tr("Proje Aç"), self.settings.value("last_proj_dir", ""),
                                           tr("xMix Projesi") + f" (*{PROJECT_EXT})")
        if f:
            self.open_project(f, ask=False)

    def open_project(self, path, ask=True):
        if ask and not self._confirm_discard():
            return
        try:
            self.project = Project.load(path)
        except Exception as e:
            QMessageBox.critical(self, APP_NAME, tr("Proje açılamadı:") + f"\n{e}")
            return
        self.path = os.path.abspath(path)
        self.settings.setValue("last_proj_dir", os.path.dirname(self.path))
        self._load_project_into_ui()
        self.dirty = False
        self._add_recent(self.path)
        self._update_title()
        missing = [it.path for it in self.project.items if not it.exists]
        if missing:
            QMessageBox.warning(self, APP_NAME, tr("Bazı medya dosyaları bulunamadı:\n\n") + "\n".join(missing[:15]))
        self.statusBar().showMessage(tr("Proje açıldı: {path}").format(path=self.path), 5000)

    def save(self) -> bool:
        if not self.path:
            return self.save_as()
        try:
            self.project.save(self.path)
        except Exception as e:
            QMessageBox.critical(self, APP_NAME, tr("Kaydedilemedi:") + f"\n{e}")
            return False
        self.dirty = False
        self._add_recent(self.path)
        self._update_title()
        self.statusBar().showMessage(tr("Kaydedildi: {path}").format(path=self.path), 4000)
        return True

    def save_as(self) -> bool:
        start = self.path or os.path.join(self.settings.value("last_proj_dir", ""), tr("proje") + PROJECT_EXT)
        f, _ = QFileDialog.getSaveFileName(self, tr("Projeyi Kaydet"), start, tr("xMix Projesi") + f" (*{PROJECT_EXT})")
        if not f:
            return False
        if not f.lower().endswith(PROJECT_EXT):
            f += PROJECT_EXT
        self.path = os.path.abspath(f)
        self.settings.setValue("last_proj_dir", os.path.dirname(self.path))
        return self.save()

    def _recent(self):
        rec = self.settings.value("recent", []) or []
        return [rec] if isinstance(rec, str) else list(rec)

    def _add_recent(self, path):
        rec = [p for p in self._recent() if p != path]
        self.settings.setValue("recent", ([path] + rec)[:10])

    def _fill_recent(self):
        self.recent_menu.clear()
        rec = self._recent()
        for p in rec:
            a = self.recent_menu.addAction(p)
            a.triggered.connect(lambda _=False, p=p: self.open_project(p))
        if not rec:
            self.recent_menu.addAction(tr("(boş)")).setEnabled(False)

    def about(self):
        QMessageBox.information(self, APP_NAME,
                                f"<b>{APP_NAME} {__version__}</b> – {tr('açık kaynak yansıtma programı')}<br><br>{pick(SHORTCUT_HELP, SHORTCUT_HELP_EN)}")

    # ============================================================ Dil
    def set_language(self, code):
        """Dil tercihini kaydet ve isterse programı yeni dille yeniden başlat."""
        if code == i18n.lang():
            return
        i18n.set_lang(code)
        t = lambda s: i18n.translate(s, code)  # noqa: E731  (soru yeni dilde sorulur)
        box = QMessageBox(QMessageBox.Question, APP_NAME,
                          t("Dil değiştirildi. Yeni dilin uygulanması için xMix yeniden başlatılsın mı?"), parent=self)
        b_now = box.addButton(t("Şimdi yeniden başlat"), QMessageBox.AcceptRole)
        box.addButton(t("Sonra"), QMessageBox.RejectRole)
        box.exec()
        if box.clickedButton() is not b_now:
            self.statusBar().showMessage(t("Yeni dil, xMix bir sonraki açılışında uygulanacak."), 6000)
            return
        if not self._confirm_discard():
            return
        self.restart_app()

    def restart_app(self):
        if getattr(sys, "frozen", False):
            program, args = sys.executable, []
        else:
            program, args = sys.executable, [os.path.abspath(sys.argv[0])]
        if self.path and os.path.exists(self.path):
            args.append(self.path)
        proc = QProcess()
        proc.setProgram(program)
        proc.setArguments(args)
        env = QProcessEnvironment.systemEnvironment()
        # PyInstaller tek dosya: yeni süreç kendi geçici klasörünü açsın (eskisi kapanınca silinir)
        env.insert("PYINSTALLER_RESET_ENVIRONMENT", "1")
        proc.setProcessEnvironment(env)
        ok = proc.startDetached()
        ok = ok[0] if isinstance(ok, tuple) else ok
        if not ok:
            QMessageBox.warning(self, APP_NAME, tr("xMix yeniden başlatılamadı. Lütfen programı kapatıp yeniden açın."))
            return
        self.dirty = False
        self.close()
        QApplication.quit()

    def closeEvent(self, e):
        if not self._confirm_discard():
            e.ignore()
            return
        self.output_win.stop()
        self.output_win.close()
        for w in self.extra_windows:
            if w is not None:
                w.stop(); w.close()
        self.remote.stop()
        self.music.stop()
        self.prog.set_overlay(None, 0)
        self.prev.set_overlay(None, 0)
        self.prog.show(None, "cut")
        self.prev.show(None, "cut")
        sources.close_all()
        e.accept()
