"""xMix başlatıcı.  Kullanım:  python main.py [proje.xmix]"""
import os
import sys

from PySide6.QtCore import QLibraryInfo, QLocale, QTranslator
from PySide6.QtGui import QColor, QIcon, QPalette
from PySide6.QtWidgets import QApplication

from xmix import APP_NAME, i18n
from xmix.mainwindow import MainWindow


def dark_palette(app):
    app.setStyle("Fusion")
    p = QPalette()
    p.setColor(QPalette.Window, QColor(37, 37, 38))
    p.setColor(QPalette.WindowText, QColor(230, 230, 230))
    p.setColor(QPalette.Base, QColor(25, 25, 26))
    p.setColor(QPalette.AlternateBase, QColor(45, 45, 48))
    p.setColor(QPalette.Text, QColor(230, 230, 230))
    p.setColor(QPalette.Button, QColor(50, 50, 53))
    p.setColor(QPalette.ButtonText, QColor(230, 230, 230))
    p.setColor(QPalette.Highlight, QColor(0, 120, 215))
    p.setColor(QPalette.HighlightedText, QColor(255, 255, 255))
    p.setColor(QPalette.ToolTipBase, QColor(50, 50, 53))
    p.setColor(QPalette.ToolTipText, QColor(230, 230, 230))
    p.setColor(QPalette.Disabled, QPalette.Text, QColor(120, 120, 120))
    p.setColor(QPalette.Disabled, QPalette.ButtonText, QColor(120, 120, 120))
    app.setPalette(p)


def resource(rel):
    """PyInstaller ile paketlendiğinde de çalışan dosya yolu."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


def install_qt_translations(app):
    """Qt'nin kendi düğmeleri (Kaydet / Vazgeç / İptal vb.) seçilen dilde görünsün."""
    if i18n.lang() != "tr":
        return
    t = QTranslator(app)
    dirs = [QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)]
    base = getattr(sys, "_MEIPASS", None)
    if base:  # PyInstaller paketinde çevirilerin olası yerleri
        dirs += [os.path.join(base, "PySide6", "translations"), os.path.join(base, "PySide6", "Qt", "translations")]
    for d in dirs:
        if d and t.load(QLocale(QLocale.Language.Turkish), "qtbase", "_", d):
            app.installTranslator(t)
            return


def main():
    if sys.platform == "win32":
        # Görev çubuğunda Python yerine xMix ikonu ve gruplaması
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("xMix.xMix")
        except Exception:
            pass
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    icon_path = resource(os.path.join("assets", "xmix.ico" if sys.platform == "win32" else "xmix.png"))
    if not os.path.exists(icon_path):
        icon_path = resource(os.path.join("assets", "xmix.png"))
    app.setWindowIcon(QIcon(icon_path))
    dark_palette(app)
    install_qt_translations(app)
    win = MainWindow()
    win.show()
    args = [a for a in sys.argv[1:] if a.lower().endswith(".xmix") and os.path.exists(a)]
    if args:
        win.open_project(args[0], ask=False)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
