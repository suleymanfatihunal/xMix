"""Veri modeli ve proje dosyası (.xmix) kaydetme/yükleme."""
from __future__ import annotations

import json
import os
import uuid
from dataclasses import dataclass, field, asdict

from .i18n import tr

PROJECT_EXT = ".xmix"
FORMAT_VERSION = 1

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", ".tif", ".tiff"}
VIDEO_EXT = {".mp4", ".mov", ".mkv", ".avi", ".wmv", ".webm", ".m4v", ".mpg", ".mpeg"}

# (kimlik, Türkçe ad)
TRANSITIONS = [
    ("cut", "Kesme (anında)"),
    ("fade", "Çapraz geçiş (Fade)"),
    ("fade_black", "Siyaha geçiş"),
    ("slide_left", "Sola kaydır"),
    ("slide_right", "Sağa kaydır"),
    ("slide_up", "Yukarı kaydır"),
    ("zoom", "Yakınlaşarak"),
    ("wipe", "Silme (Wipe)"),
]
# Yazı / saat girişlerinin ekrandaki yerleşimi
TITLE_STYLES = [
    ("center", "Ortada büyük yazı"),
    ("lower_third", "Alt bant (isim / unvan)"),
    ("top", "Üst bant"),
    ("top_right", "Sağ üst köşe"),
    ("bottom_right", "Sağ alt köşe"),
]
CLOCK_MODES = [
    ("clock", "Saat"),
    ("countdown", "Geri sayım"),
    ("countup", "İleri sayım (kronometre)"),
]
# Renk etiketleri (gruplama için)
TAG_COLORS = [
    ("#d64545", "Kırmızı"),
    ("#e08a1e", "Turuncu"),
    ("#d6c21e", "Sarı"),
    ("#3aa655", "Yeşil"),
    ("#2b8fd6", "Mavi"),
    ("#8a55d6", "Mor"),
    ("#d655a8", "Pembe"),
    ("#8a8a8a", "Gri"),
]
# Dosyası olmayan (programın kendisinin ürettiği veya cihazdan gelen) giriş türleri
GENERATED_KINDS = ("color", "title", "clock", "camera", "screen")
# Canlı kaynaklar (kamera, capture kartı, ekran yakalama)
LIVE_KINDS = ("camera", "screen")
# Üst katman (overlay) olarak gösterilebilen türler
OVERLAY_KINDS = ("title", "clock", "image")

FIT_MODES = [
    ("contain", "Sığdır (kenar boşluklu)"),
    ("cover", "Doldur (taşanı kırp)"),
    ("stretch", "Uzat"),
]


DOC_EXT = {".pdf", ".pptx", ".ppt", ".pps", ".ppsx", ".potx", ".pptm", ".ppsm", ".odp", ".key"}
AUDIO_EXT = {".mp3", ".wav", ".flac", ".m4a", ".aac", ".ogg", ".oga", ".opus", ".wma", ".aiff", ".aif"}


def media_kind(path: str) -> str | None:
    ext = os.path.splitext(path)[1].lower()
    if ext in DOC_EXT:
        return "document"
    if ext in AUDIO_EXT:
        return "audio"
    if ext in IMAGE_EXT:
        return "image"
    if ext in VIDEO_EXT:
        return "video"
    return None


@dataclass
class ImageEdits:
    rotation: int = 0            # 0, 90, 180, 270 (saat yönünde)
    flip_h: bool = False
    flip_v: bool = False
    # Döndürülmüş görsele göre kırpma oranları (0..1): sol, üst, sağ, alt kenardan kesilen pay
    crop: list = field(default_factory=lambda: [0.0, 0.0, 0.0, 0.0])
    brightness: float = 1.0
    contrast: float = 1.0
    saturation: float = 1.0
    sharpness: float = 1.0

    def is_default(self) -> bool:
        return self == ImageEdits()

    def key(self) -> str:
        return json.dumps(asdict(self), sort_keys=True)

    @classmethod
    def from_dict(cls, d: dict | None) -> "ImageEdits":
        e = cls()
        for k, v in (d or {}).items():
            if hasattr(e, k):
                setattr(e, k, v)
        e.crop = list(e.crop)[:4] + [0.0] * (4 - len(list(e.crop)[:4]))
        return e


@dataclass
class MediaItem:
    path: str
    kind: str = "image"                 # image | video | color | document | audio | title | clock | camera | screen
    name: str = ""
    duration: float = 5.0               # saniye; görseller için otomatik ilerleme süresi (0 = elle)
    transition: str = "fade"
    transition_ms: int = 800
    fit: str = "contain"
    loop: bool = False                  # video döngü
    volume: int = 100                   # video ses (0-100)
    muted: bool = False                 # video sesi kapalı
    color: str = "#000000"              # kind == color ise
    show_cover: bool = True             # kind == audio: kapak resmi varsa yayında göster
    page: int = 0                       # kind == document ise açık sayfa (0'dan başlar)
    tag: str = ""                       # renk etiketi (#rrggbb, boş = yok)
    # üst katman olarak gösterilirken konum (çıkış genişliği/yüksekliğine oranla kaydırma) ve boyut
    ov_x: float = 0.0
    ov_y: float = 0.0
    ov_scale: float = 1.0
    # --- yazı (title) ve saat (clock) girişleri
    text: str = ""
    subtext: str = ""
    style: str = "center"               # TITLE_STYLES
    font: str = "Segoe UI"
    font_size: int = 9                  # ana satırın yüksekliği, çıkış yüksekliğinin yüzdesi
    bold: bool = True
    text_color: str = "#ffffff"
    bg_color: str = "#1f5fa8"
    bg_opacity: int = 85                # 0-100
    clock_mode: str = "clock"           # CLOCK_MODES
    count_secs: int = 300               # geri sayım süresi (sn)
    show_seconds: bool = True
    end_text: str = ""                  # geri sayım bitince gösterilecek yazı
    # --- kamera / capture kartı / ekran yakalama
    device: str = ""                    # kamera kimliği, ekran adı veya pencere başlığı
    source: str = "screen"              # kind == screen: screen | window
    audio_device: str = ""              # kamera/capture kartıyla birlikte dinlenecek ses girişi (boş = yok)
    edits: ImageEdits = field(default_factory=ImageEdits)
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])

    def __post_init__(self):
        if not self.name:
            self.name = os.path.basename(self.path) if self.path else tr("Renk")
        if not isinstance(self.edits, ImageEdits):
            self.edits = ImageEdits.from_dict(self.edits)

    def to_dict(self, project_dir: str | None) -> dict:
        d = asdict(self)
        if self.path:
            d["path"] = os.path.abspath(self.path)
            if project_dir:
                try:
                    d["rel_path"] = os.path.relpath(self.path, project_dir)
                except ValueError:  # farklı sürücü (Windows)
                    d["rel_path"] = None
        return d

    @classmethod
    def from_dict(cls, d: dict, project_dir: str | None) -> "MediaItem":
        path = d.get("path") or ""
        rel = d.get("rel_path")
        # Proje klasörü taşındıysa göreli yolu dene
        if path and not os.path.exists(path) and rel and project_dir:
            cand = os.path.normpath(os.path.join(project_dir, rel))
            if os.path.exists(cand):
                path = cand
        known = {k: v for k, v in d.items() if k in cls.__dataclass_fields__ and k not in ("edits", "path")}
        item = cls(path=path, **known)
        item.edits = ImageEdits.from_dict(d.get("edits"))
        return item

    @property
    def exists(self) -> bool:
        return self.kind in GENERATED_KINDS or os.path.exists(self.path)

    @property
    def has_color_fx(self) -> bool:
        """Video/kamera için renk düzeltmesi (parlaklık, kontrast, doygunluk) var mı?"""
        e = self.edits
        return (e.brightness, e.contrast, e.saturation) != (1.0, 1.0, 1.0)

    def snapshot(self) -> dict:
        """Geri al / yinele için durum (açık sayfa hariç)."""
        d = asdict(self)
        d.pop("page", None)
        return d


@dataclass
class Project:
    items: list = field(default_factory=list)
    output_screen: int = 1              # tercih edilen monitör indeksi
    auto_advance: bool = False          # proje açılınca playlist otomatik başlasın
    loop_playlist: bool = False
    default_transition: str = "fade"    # Hızlı Geçiş türü
    default_transition_ms: int = 800
    default_duration: float = 5.0
    current_index: int = -1             # önizlemedeki öğe
    master_volume: int = 100
    master_muted: bool = False
    music_volume: int = 100
    music_muted: bool = False
    click_to_live: bool = False         # tek tıkla doğrudan yayına al
    # Ek çıkışlar: [{"screen": int, "source": "program" | "preview", "enabled": bool}]
    extra_outputs: list = field(default_factory=list)
    # Playlist: seçilen girişler, sırayla. Her öğe: {"id", "duration" (None = girişin süresi), "transition" (None = Hızlı Geçiş)}
    playlist: list = field(default_factory=list)

    def to_json(self, project_path: str) -> str:
        pdir = os.path.dirname(os.path.abspath(project_path))
        data = {
            "app": "xMix",
            "format_version": FORMAT_VERSION,
            "settings": {
                "output_screen": self.output_screen,
                "auto_advance": self.auto_advance,
                "loop_playlist": self.loop_playlist,
                "default_transition": self.default_transition,
                "default_transition_ms": self.default_transition_ms,
                "default_duration": self.default_duration,
                "current_index": self.current_index,
                "master_volume": self.master_volume,
                "master_muted": self.master_muted,
                "music_volume": self.music_volume,
                "music_muted": self.music_muted,
                "click_to_live": self.click_to_live,
                "extra_outputs": self.extra_outputs,
            },
            "items": [it.to_dict(pdir) for it in self.items],
            "playlist": self.playlist,
        }
        return json.dumps(data, ensure_ascii=False, indent=2)

    def save(self, project_path: str) -> None:
        tmp = project_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(self.to_json(project_path))
        os.replace(tmp, project_path)

    @classmethod
    def load(cls, project_path: str) -> "Project":
        with open(project_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if data.get("app") != "xMix":
            raise ValueError(tr("Bu dosya bir xMix proje dosyası değil."))
        pdir = os.path.dirname(os.path.abspath(project_path))
        p = cls()
        for k, v in (data.get("settings") or {}).items():
            if hasattr(p, k):
                setattr(p, k, v)
        p.items = [MediaItem.from_dict(d, pdir) for d in data.get("items", [])]
        ids = {it.id for it in p.items}
        p.playlist = [{"id": e.get("id"), "duration": e.get("duration"), "transition": e.get("transition")}
                      for e in (data.get("playlist") or []) if isinstance(e, dict) and e.get("id") in ids]
        return p
