"""Yazı (başlık, alt bant) ve saat / geri sayım girişlerinin çizimi."""
from __future__ import annotations

import time

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QImage, QPainter, QPainterPath

from .i18n import tr
from .model import MediaItem


def _color(hex_: str, opacity: int = 100) -> QColor:
    c = QColor(hex_ or "#000000")
    c.setAlphaF(max(0, min(100, opacity)) / 100.0)
    return c


def fmt_secs(secs: float, show_seconds: bool = True) -> str:
    s = max(0, int(secs))
    h, m, s = s // 3600, (s % 3600) // 60, s % 60
    if not show_seconds:
        return f"{h}:{m:02d}" if h else f"0:{m:02d}"
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


class ClockState:
    """Bir saat girişinin sayacı (önizleme ve yayın ayrı ayrı sayar)."""

    def __init__(self):
        self.started = time.monotonic()
        self.paused_at: float | None = None

    def elapsed(self) -> float:
        now = self.paused_at if self.paused_at is not None else time.monotonic()
        return now - self.started   # geri sayıma süre eklenince negatif olabilir

    def restart(self):
        self.started = time.monotonic()
        if self.paused_at is not None:
            self.paused_at = self.started

    def toggle_pause(self):
        if self.paused_at is None:
            self.paused_at = time.monotonic()
        else:
            self.started += time.monotonic() - self.paused_at
            self.paused_at = None

    def add(self, secs: float):
        """Geri sayıma süre ekle/çıkar (pozitif = daha çok süre)."""
        self.started += secs

    @property
    def paused(self) -> bool:
        return self.paused_at is not None


_states: dict[str, ClockState] = {}


def clock_state(item_id: str) -> ClockState:
    """Bir saat girişinin ortak sayacı: önizleme, yayın ve üst katman aynı sayacı gösterir;
    girişi tekrar yayına almak sayacı sıfırlamaz (sıfırlamak için ⏮ Baştan)."""
    st = _states.get(item_id)
    if st is None:
        st = _states[item_id] = ClockState()
    return st


def reset_clock(item_id: str):
    _states.pop(item_id, None)


def clock_text(item: MediaItem, state: ClockState | None) -> tuple[str, str]:
    """(ana metin, alt metin) döndürür."""
    mode = item.clock_mode
    if mode == "clock":
        fmt = "%H:%M:%S" if item.show_seconds else "%H:%M"
        return time.strftime(fmt), item.subtext or item.text
    el = state.elapsed() if state else 0.0
    if mode == "countup":
        return fmt_secs(max(0.0, el), item.show_seconds), item.subtext or item.text
    left = item.count_secs - el
    if left <= 0 and item.end_text:
        return item.end_text, item.subtext or item.text
    # yukarı yuvarla: 4.2 sn kaldıysa 00:05 görünsün, 0 olunca biter
    import math
    return fmt_secs(math.ceil(max(0.0, left)), item.show_seconds), item.subtext or item.text


def countdown_finished(item: MediaItem, state: ClockState | None) -> bool:
    return item.kind == "clock" and item.clock_mode == "countdown" and state is not None \
        and state.elapsed() >= item.count_secs


def lines_for(item: MediaItem, state: ClockState | None = None) -> tuple[str, str]:
    if item.kind == "clock":
        return clock_text(item, state)
    return item.text or "", item.subtext or ""


def _font(item: MediaItem, px: float, bold: bool) -> QFont:
    f = QFont(item.font or "Segoe UI")
    f.setPixelSize(max(4, int(px)))
    f.setBold(bold)
    return f


def _draw_text(p: QPainter, rect: QRectF, text: str, font: QFont, color: QColor, align, shadow: bool):
    p.setFont(font)
    if shadow:
        off = max(1.0, font.pixelSize() / 22)
        p.setPen(QColor(0, 0, 0, 170))
        p.drawText(rect.translated(off, off), align | Qt.TextWordWrap, text)
    p.setPen(color)
    p.drawText(rect, align | Qt.TextWordWrap, text)


def _fit_font(item: MediaItem, text: str, px: float, bold: bool, max_w: float, max_h: float) -> QFont:
    """Metin kutuya sığmazsa yazı boyutunu küçült."""
    f = _font(item, px, bold)
    for _ in range(30):
        fm = QFontMetricsF(f)
        r = fm.boundingRect(QRectF(0, 0, max_w, 100000), Qt.TextWordWrap, text or " ")
        if (r.width() <= max_w and r.height() <= max_h) or f.pixelSize() <= 6:
            break
        f.setPixelSize(max(6, int(f.pixelSize() * 0.9)))
    return f


def render(item: MediaItem, W: int, H: int, overlay: bool, state: ClockState | None = None,
           box_out: list | None = None) -> QImage:
    """Girişi W x H boyutunda çizer. overlay=True ise arka plan şeffaftır (üst katman).
    box_out verilirse yazının kapladığı alan (QRectF) ona eklenir (üst katmanı taşıma/boyutlandırma için)."""
    W, H = max(16, int(W)), max(16, int(H))
    img = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent if overlay else QColor("black"))
    main, sub = lines_for(item, state)
    p = QPainter(img)
    p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
    txt_col = QColor(item.text_color or "#ffffff")
    bg = _color(item.bg_color, item.bg_opacity)
    style = item.style
    main_px = H * max(1, item.font_size) / 100.0
    sub_px = main_px * (0.32 if item.kind == "clock" else 0.55)

    if style == "center":
        if not overlay:
            p.fillRect(QRectF(0, 0, W, H), bg)
        pad = W * 0.06
        box_w = W - 2 * pad
        f1 = _fit_font(item, main, main_px, item.bold, box_w, H * 0.7)
        f2 = _fit_font(item, sub, sub_px, False, box_w, H * 0.25)
        fm1, fm2 = QFontMetricsF(f1), QFontMetricsF(f2)
        r1 = fm1.boundingRect(QRectF(0, 0, box_w, H), Qt.AlignHCenter | Qt.TextWordWrap, main or " ")
        r2 = fm2.boundingRect(QRectF(0, 0, box_w, H), Qt.AlignHCenter | Qt.TextWordWrap, sub) if sub else QRectF()
        gap = fm2.height() * 0.4 if sub else 0
        total = r1.height() + gap + r2.height()
        y = (H - total) / 2
        bw = max(r1.width(), r2.width()) + main_px * 1.2
        box = QRectF((W - bw) / 2, y - main_px * 0.35, bw, total + main_px * 0.7)
        if overlay and item.bg_opacity > 0:
            path = QPainterPath(); path.addRoundedRect(box, main_px * 0.25, main_px * 0.25)
            p.fillPath(path, bg)
        _draw_text(p, QRectF(pad, y, box_w, r1.height()), main, f1, txt_col, Qt.AlignHCenter | Qt.AlignTop, True)
        if sub:
            _draw_text(p, QRectF(pad, y + r1.height() + gap, box_w, r2.height()), sub, f2,
                       txt_col, Qt.AlignHCenter | Qt.AlignTop, True)
    elif style in ("lower_third", "top"):
        # Bant: solda renkli şerit + isim (büyük) ve unvan (küçük)
        main_px = min(main_px, H * 0.09)
        sub_px = main_px * 0.6
        margin_x = W * 0.06
        max_w = W * 0.8
        f1 = _fit_font(item, main, main_px, item.bold, max_w, main_px * 1.6)
        f2 = _fit_font(item, sub, sub_px, False, max_w, sub_px * 1.6)
        fm1, fm2 = QFontMetricsF(f1), QFontMetricsF(f2)
        w = max(fm1.horizontalAdvance(main), fm2.horizontalAdvance(sub) if sub else 0)
        pad = main_px * 0.45
        h = fm1.height() + (fm2.height() + pad * 0.2 if sub else 0) + pad * 1.2
        bw = min(W - 2 * margin_x, w + pad * 2.4)
        y = H * 0.78 - h / 2 if style == "lower_third" else H * 0.08
        box = QRectF(margin_x, y, bw, h)
        p.fillRect(box, bg)
        accent = QColor(txt_col); accent.setAlpha(230)
        p.fillRect(QRectF(margin_x, y, max(3.0, main_px * 0.12), h), accent)
        tx = margin_x + pad * 1.4
        _draw_text(p, QRectF(tx, y + pad * 0.6, bw - pad * 1.8, fm1.height()), main, f1, txt_col,
                   Qt.AlignLeft | Qt.AlignTop, False)
        if sub:
            c2 = QColor(txt_col); c2.setAlphaF(0.85)
            _draw_text(p, QRectF(tx, y + pad * 0.6 + fm1.height() + pad * 0.2, bw - pad * 1.8, fm2.height()),
                       sub, f2, c2, Qt.AlignLeft | Qt.AlignTop, False)
    else:  # köşe: top_right / bottom_right
        main_px = min(main_px, H * 0.12)
        sub_px = main_px * 0.5
        f1 = _font(item, main_px, item.bold)
        f2 = _font(item, sub_px, False)
        fm1, fm2 = QFontMetricsF(f1), QFontMetricsF(f2)
        pad = main_px * 0.3
        w = max(fm1.horizontalAdvance(main), fm2.horizontalAdvance(sub) if sub else 0) + pad * 2
        h = fm1.height() + (fm2.height() if sub else 0) + pad * 1.4
        m = H * 0.04
        x = W - m - w
        y = m if style == "top_right" else H - m - h
        box = QRectF(x, y, w, h)
        path = QPainterPath(); path.addRoundedRect(box, pad * 0.6, pad * 0.6)
        if item.bg_opacity > 0:
            p.fillPath(path, bg)
        _draw_text(p, QRectF(x, y + pad * 0.7, w, fm1.height()), main, f1, txt_col, Qt.AlignHCenter | Qt.AlignTop,
                   item.bg_opacity < 30)
        if sub:
            _draw_text(p, QRectF(x, y + pad * 0.7 + fm1.height(), w, fm2.height()), sub, f2, txt_col,
                       Qt.AlignHCenter | Qt.AlignTop, item.bg_opacity < 30)
    p.end()
    if box_out is not None:
        box_out.append(box)
    return img


def default_title(kind: str) -> MediaItem:
    """Yeni yazı / saat girişi için başlangıç değerleri."""
    if kind == "clock":
        return MediaItem(path="", kind="clock", name=tr("Geri sayım"), clock_mode="countdown", count_secs=300,
                         style="center", font_size=22, bg_color="#000000", bg_opacity=100, show_seconds=True,
                         text="", subtext="")
    return MediaItem(path="", kind="title", name=tr("Yazı"), text=tr("Başlık"), subtext="", style="center",
                     font_size=9, bg_color="#1f5fa8", bg_opacity=100)
