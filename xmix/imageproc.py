"""Görsel işleme: döndürme, çevirme, kırpma, parlaklık/kontrast/doygunluk."""
from __future__ import annotations

import os
from collections import OrderedDict

from PIL import Image, ImageEnhance, ImageOps
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage

from .model import ImageEdits

_cache: "OrderedDict[tuple, QImage]" = OrderedDict()
_CACHE_MAX = 24


def load_pil(path: str, max_side: int | None = None) -> Image.Image:
    img = Image.open(path)
    img = ImageOps.exif_transpose(img)
    if max_side:
        img.thumbnail((max_side, max_side), Image.LANCZOS)
    if img.mode not in ("RGB", "RGBA"):
        img = img.convert("RGBA")
    return img


def geometry(img: Image.Image, e: ImageEdits) -> Image.Image:
    """Döndür + çevir (kırpmadan önce)."""
    rot = int(e.rotation) % 360
    if rot == 90:
        img = img.transpose(Image.ROTATE_270)   # PIL saat yönünün tersine döndürür
    elif rot == 180:
        img = img.transpose(Image.ROTATE_180)
    elif rot == 270:
        img = img.transpose(Image.ROTATE_90)
    if e.flip_h:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    if e.flip_v:
        img = img.transpose(Image.FLIP_TOP_BOTTOM)
    return img


def crop(img: Image.Image, e: ImageEdits) -> Image.Image:
    l, t, r, b = [max(0.0, min(0.95, float(x))) for x in e.crop]
    w, h = img.size
    box = (int(w * l), int(h * t), int(w * (1 - r)), int(h * (1 - b)))
    if box[2] - box[0] < 2 or box[3] - box[1] < 2 or box == (0, 0, w, h):
        return img
    return img.crop(box)


def enhance(img: Image.Image, e: ImageEdits) -> Image.Image:
    alpha = img.getchannel("A") if img.mode == "RGBA" else None
    rgb = img.convert("RGB")
    if abs(e.brightness - 1) > 1e-3:
        rgb = ImageEnhance.Brightness(rgb).enhance(e.brightness)
    if abs(e.contrast - 1) > 1e-3:
        rgb = ImageEnhance.Contrast(rgb).enhance(e.contrast)
    if abs(e.saturation - 1) > 1e-3:
        rgb = ImageEnhance.Color(rgb).enhance(e.saturation)
    if abs(e.sharpness - 1) > 1e-3:
        rgb = ImageEnhance.Sharpness(rgb).enhance(e.sharpness)
    if alpha is not None:
        rgb.putalpha(alpha)
    return rgb


def apply_all(img: Image.Image, e: ImageEdits, do_crop: bool = True) -> Image.Image:
    img = geometry(img, e)
    if do_crop:
        img = crop(img, e)
    return enhance(img, e)


def pil_to_qimage(img: Image.Image) -> QImage:
    img = img.convert("RGBA")
    data = img.tobytes("raw", "RGBA")
    q = QImage(data, img.width, img.height, img.width * 4, QImage.Format_RGBA8888)
    return q.copy()  # veriyi kopyala (bytes ömrü)


def render(path: str, edits: ImageEdits, max_side: int | None = None) -> QImage:
    """Düzenlenmiş görseli QImage olarak döndürür (önbellekli)."""
    try:
        mtime = os.path.getmtime(path)
    except OSError:
        return QImage()
    key = (path, mtime, edits.key(), max_side)
    if key in _cache:
        _cache.move_to_end(key)
        return _cache[key]
    try:
        img = apply_all(load_pil(path, max_side), edits)
        q = pil_to_qimage(img)
    except Exception:
        q = QImage(path)
    _cache[key] = q
    while len(_cache) > _CACHE_MAX:
        _cache.popitem(last=False)
    return q


def adjust_qimage(q: QImage, e: ImageEdits, max_w: int | None = None) -> QImage:
    """Video/kamera karesine hızlı renk düzeltmesi (parlaklık, kontrast, doygunluk).

    Parlaklık ve kontrast tek bir tabloda (LUT) birleştirilir; doygunluk gri tonla karıştırılarak yapılır.
    """
    if q.isNull():
        return q
    if max_w and q.width() > max_w:
        q = q.scaledToWidth(max_w, Qt.SmoothTransformation)
    q = q.convertToFormat(QImage.Format_RGB888)
    w, h = q.width(), q.height()
    img = Image.frombuffer("RGB", (w, h), bytes(q.constBits()), "raw", "RGB", q.bytesPerLine(), 1)
    b, c, s = float(e.brightness), float(e.contrast), float(e.saturation)
    if abs(b - 1) > 1e-3 or abs(c - 1) > 1e-3:
        lut = [max(0, min(255, int(round((i * b - 128) * c + 128)))) for i in range(256)]
        img = img.point(lut * 3)
    if abs(s - 1) > 1e-3:
        gray = img.convert("L").convert("RGB")
        img = Image.blend(gray, img, s)
    data = img.tobytes()
    return QImage(data, w, h, w * 3, QImage.Format_RGB888).copy()
