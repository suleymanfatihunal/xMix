"""PDF / PowerPoint desteği: sayfaları görüntüye çevirir.

PDF'ler Qt'nin kendi PDF motoruyla (QtPdf) açılır. Sunumlar önce PDF'e dönüştürülür:
  1. Microsoft PowerPoint kuruluysa onunla (en iyi görünüm),
  2. yoksa LibreOffice kuruluysa onunla,
  3. hiçbiri yoksa xMix'in yerleşik PPTX okuyucusuyla (hiçbir program gerekmez).
Dönüştürülen PDF önbellekte saklanır, dosya değişmedikçe tekrar dönüştürülmez.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import threading

from PySide6.QtCore import QObject, QSize, QStandardPaths, Signal
from PySide6.QtGui import QImage
from PySide6.QtPdf import QPdfDocument

from .i18n import tr

PDF_EXT = {".pdf"}
SLIDE_EXT = {".pptx", ".ppt", ".pps", ".ppsx", ".potx", ".pptm", ".ppsm", ".odp", ".key"}
DOC_EXT = PDF_EXT | SLIDE_EXT

_docs: dict[str, QPdfDocument] = {}
_errors: dict[str, str] = {}
_converting: set[str] = set()
_lock = threading.Lock()


class _Notifier(QObject):
    ready = Signal(str)       # orijinal dosya yolu
    failed = Signal(str, str)


notifier = _Notifier()


def cache_dir() -> str:
    base = QStandardPaths.writableLocation(QStandardPaths.CacheLocation) or tempfile.gettempdir()
    d = os.path.join(base, "xMix", "slides")
    os.makedirs(d, exist_ok=True)
    return d


def _cached_pdf_path(path: str) -> str:
    st = os.stat(path)
    key = hashlib.sha1(f"{os.path.abspath(path)}|{st.st_mtime_ns}|{st.st_size}".encode()).hexdigest()[:16]
    return os.path.join(cache_dir(), f"{key}.pdf")


def pdf_path_for(path: str) -> str | None:
    """Hazırsa sayfalarının okunacağı PDF yolunu döndürür; yoksa None (dönüştürme sürüyor/başarısız)."""
    ext = os.path.splitext(path)[1].lower()
    if ext in PDF_EXT:
        return path
    try:
        out = _cached_pdf_path(path)
    except OSError:
        return None
    return out if os.path.exists(out) else None


def error_for(path: str) -> str | None:
    return _errors.get(path)


def is_converting(path: str) -> bool:
    return path in _converting


def ensure_ready(path: str) -> bool:
    """Belge kullanıma hazırsa True. Değilse arka planda dönüştürmeyi başlatır."""
    if not os.path.exists(path):
        return False
    if pdf_path_for(path):
        return True
    with _lock:
        if path in _converting or path in _errors:
            return False
        _converting.add(path)
    threading.Thread(target=_convert_worker, args=(path,), daemon=True).start()
    return False


def _convert_worker(path: str):
    try:
        out = _cached_pdf_path(path)
        _convert(path, out)
        if not os.path.exists(out):
            raise RuntimeError(tr("Dönüştürme çıktı üretmedi."))
        with _lock:
            _converting.discard(path)
        notifier.ready.emit(path)
    except Exception as e:  # noqa: BLE001
        with _lock:
            _converting.discard(path)
            _errors[path] = str(e)
        notifier.failed.emit(path, str(e))


def _no_window():
    return subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0


OOXML_EXT = {".pptx", ".ppsx", ".potx", ".pptm", ".ppsm"}


def _has_powerpoint() -> bool:
    if sys.platform != "win32":
        return False
    try:
        import winreg
        winreg.CloseKey(winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r"PowerPoint.Application\CLSID"))
        return True
    except OSError:
        return False


def _convert(src: str, out: str):
    src = os.path.abspath(src)
    errors = []
    if _has_powerpoint():
        ps = (
            "$ErrorActionPreference='Stop';"
            "$pp = New-Object -ComObject PowerPoint.Application;"
            "try { $p = $pp.Presentations.Open($env:XMIX_SRC, $true, $false, $false);"
            "$p.SaveAs($env:XMIX_OUT, 32); $p.Close() } finally { $pp.Quit() }"
        )
        env = dict(os.environ, XMIX_SRC=src, XMIX_OUT=out)
        try:
            r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                               env=env, capture_output=True, text=True, timeout=120,
                               creationflags=_no_window())
            if os.path.exists(out):
                return
            errors.append("PowerPoint: " + (r.stderr or r.stdout).strip()[:200])
        except Exception as e:  # noqa: BLE001
            errors.append(f"PowerPoint: {e}")
    soffice = _find_soffice()
    if soffice:
        tmp = tempfile.mkdtemp(prefix="xmix_")
        try:
            subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", tmp, src],
                           capture_output=True, timeout=120, creationflags=_no_window())
            produced = os.path.join(tmp, os.path.splitext(os.path.basename(src))[0] + ".pdf")
            if os.path.exists(produced):
                shutil.move(produced, out)
                return
            errors.append(tr("LibreOffice dönüştüremedi."))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    # Yerleşik okuyucu: hiçbir program gerektirmez (PPTX ailesi)
    if os.path.splitext(src)[1].lower() in OOXML_EXT:
        try:
            from .pptx_render import render_pptx_to_pdf
            tmp_out = out + ".part"
            render_pptx_to_pdf(src, tmp_out)
            os.replace(tmp_out, out)
            return
        except Exception as e:  # noqa: BLE001
            errors.append(tr("Yerleşik okuyucu") + f": {e}")
    raise RuntimeError(tr("Sunum açılamadı. Eski .ppt / .odp / .key dosyaları için PowerPoint veya LibreOffice "
                       "gerekir; ya da dosyayı PowerPoint'te .pptx veya PDF olarak kaydedip ekleyin.\n")
                       + "\n".join(errors))


def _find_soffice() -> str | None:
    for name in ("soffice", "libreoffice"):
        p = shutil.which(name)
        if p:
            return p
    if sys.platform == "win32":
        for base in (os.environ.get("ProgramFiles", r"C:\Program Files"),
                     os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")):
            p = os.path.join(base, "LibreOffice", "program", "soffice.exe")
            if os.path.exists(p):
                return p
    return None


def document(path: str) -> QPdfDocument | None:
    pdf = pdf_path_for(path)
    if not pdf:
        return None
    doc = _docs.get(pdf)
    if doc is None:
        doc = QPdfDocument()
        doc.load(pdf)
        if doc.status() != QPdfDocument.Status.Ready:
            _errors[path] = tr("PDF açılamadı (bozuk veya şifreli olabilir).")
            return None
        _docs[pdf] = doc
    return doc


def page_count(path: str) -> int:
    doc = document(path)
    return doc.pageCount() if doc else 0


def render_page(path: str, page: int, w: int, h: int) -> QImage:
    """Sayfayı w×h kutusuna sığacak (en-boy korunarak) netlikte çizer."""
    doc = document(path)
    if not doc or doc.pageCount() == 0:
        return QImage()
    page = max(0, min(page, doc.pageCount() - 1))
    ps = doc.pagePointSize(page)
    if ps.width() <= 0 or ps.height() <= 0:
        return QImage()
    s = min(w / ps.width(), h / ps.height())
    size = QSize(max(1, int(ps.width() * s)), max(1, int(ps.height() * s)))
    img = doc.render(page, size)
    if img.isNull():
        return img
    # Saydam arka planı beyaza çevir
    out = QImage(img.size(), QImage.Format_RGB32)
    out.fill(0xFFFFFFFF)
    from PySide6.QtGui import QPainter
    p = QPainter(out); p.drawImage(0, 0, img); p.end()
    return out
