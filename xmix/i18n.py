"""Arayüz dili: Türkçe (kaynak metinler) ve İngilizce.

Kodda metinler Türkçe yazılır ve tr("...") ile sarılır; dil İngilizce ise EN sözlüğünden
karşılığı döner. Seçilen dil ayarlarda saklanır ve program yeniden açılınca uygulanır.
"""
from __future__ import annotations

import os

from PySide6.QtCore import QLocale, QSettings

LANGUAGES = [("tr", "Türkçe"), ("en", "English")]
_lang: str | None = None


def _settings() -> QSettings:
    return QSettings("xMix", "xMix")


def system_default() -> str:
    return "tr" if QLocale.system().language() == QLocale.Language.Turkish else "en"


def lang() -> str:
    """Çalışan programın dili (açılışta bir kez okunur)."""
    global _lang
    if _lang is None:
        v = os.environ.get("XMIX_LANG") or _settings().value("language", "")
        _lang = v if v in ("tr", "en") else system_default()
    return _lang


def set_lang(code: str) -> None:
    """Tercihi kaydet; yeni dil program yeniden açılınca geçerli olur."""
    if code in ("tr", "en"):
        _settings().setValue("language", code)


def tr(text: str) -> str:
    return EN.get(text, text) if lang() == "en" else text


def translate(text: str, code: str) -> str:
    """Belirli bir dildeki karşılık (dil değiştirme sorusunu yeni dilde sormak için)."""
    return EN.get(text, text) if code == "en" else text


def pick(tr_text: str, en_text: str) -> str:
    return en_text if lang() == "en" else tr_text


EN = {
    # --- ana pencere: üst çubuk, menüler
    "Yeni": "New",
    "Aç": "Open",
    "Kaydet": "Save",
    "Farklı Kaydet": "Save As",
    "Çıkış ekranı:": "Output screen:",
    " (ana ekran)": " (main screen)",
    "TAM EKRAN (F11)": "FULLSCREEN (F11)",
    "Kısayollar": "Shortcuts",
    "&Dosya": "&File",
    "Yeni Proje": "New Project",
    "Proje Aç…": "Open Project…",
    "Son Projeler": "Recent Projects",
    "Farklı Kaydet…": "Save As…",
    "Çıkış": "Exit",
    "&Girişler": "&Inputs",
    "Medya Ekle…": "Add Media…",
    "Klasör Ekle…": "Add Folder…",
    "Düz Renk Ekle…": "Add Solid Color…",
    "Önizlemedeki görseli düzenle…": "Edit image in preview…",
    "Önizlemedeki girişi kaldır": "Remove input in preview",
    "&Yardım": "&Help",
    "Kısayollar / Hakkında": "Shortcuts / About",
    "açık kaynak yansıtma programı": "open-source projection software",
    "(boş)": "(empty)",
    # --- önizleme / yayın
    "ÖNİZLEME": "PREVIEW",
    "ÖNİZLEME  —  (bir girişe tıklayın)": "PREVIEW  —  (click an input)",
    "YAYIN": "PROGRAM",
    "YAYIN  —  boş": "PROGRAM  —  empty",
    "YAYIN  —  SİYAH EKRAN": "PROGRAM  —  BLACK SCREEN",
    "  [sayfa {page}/{total}]": "  [page {page}/{total}]",
    "  [hazırlanıyor…]": "  [preparing…]",
    "🔊 Video sesi": "🔊 Video audio",
    "🔇 Video sessiz": "🔇 Video muted",
    "Yayındaki videonun sesini kapat/aç (M). Arka plan müziği etkilenmez.":
        "Mute/unmute the live video (M). Background music is not affected.",
    "Yayındaki videonun ses seviyesi": "Volume of the live video",
    "Playlist sayfasını aç: girişleri seç, sırala, süre ve geçiş ayarla":
        "Open the playlist page: pick inputs, order them, set duration and transition",
    "▶ Playlist başlat": "▶ Start playlist",
    "■ Playlist durdur": "■ Stop playlist",
    "çalıyor": "playing",
    "{n} öğe": "{n} items",
    "boş": "empty",
    # --- geçişler
    "Hızlı Geçiş türü": "Quick Transition type",
    "Hızlı Geçiş türü:": "Quick Transition type:",
    "HIZLI GEÇİŞ\n(Space)": "QUICK TRANSITION\n(Space)",
    "Kes": "Cut",
    "Kaydır": "Slide",
    "SİYAH / FTB  (B)": "BLACK / FTB  (B)",
    "Geçiş süresi:": "Transition time:",
    "Kesme (anında)": "Cut (instant)",
    "Çapraz geçiş (Fade)": "Crossfade (Fade)",
    "Siyaha geçiş": "Fade through black",
    "Sola kaydır": "Slide left",
    "Sağa kaydır": "Slide right",
    "Yukarı kaydır": "Slide up",
    "Yakınlaşarak": "Zoom in",
    "Silme (Wipe)": "Wipe",
    # --- girişler alanı
    "+ Medya Ekle": "+ Add Media",
    "+ Klasör": "+ Folder",
    "+ Renk": "+ Color",
    "Tek tıkla doğrudan yayına al": "Single click goes live",
    "Açıkken kutucuğa tek tıklamak önizlemeyi atlayıp Hızlı Geçiş ile yayına alır":
        "When on, a single click on a tile skips the preview and takes it live with the Quick Transition",
    "Görsel, video, ses, PDF veya PowerPoint dosyalarını pencereye sürükleyip bırakın ya da “+ Medya Ekle”ye tıklayın.":
        "Drag and drop image, video, audio, PDF or PowerPoint files onto the window, or click “+ Add Media”.",
    "Medya Ekle": "Add Media",
    "Tüm desteklenenler ({exts});;Ses / Müzik ({aexts});;PDF ve Sunumlar ({dexts});;Tüm Dosyalar (*)":
        "All supported ({exts});;Audio / Music ({aexts});;PDF and Presentations ({dexts});;All Files (*)",
    "Klasör Ekle": "Add Folder",
    "Düz Renk Seç": "Choose Solid Color",
    "Renk": "Color",
    # --- durum mesajları ve uyarılar
    "Uyarı: çıkış, kontrol penceresiyle aynı ekranda. Kapatmak için Esc.":
        "Warning: the output is on the same screen as the control window. Press Esc to close it.",
    "Dosya bulunamadı: {path}": "File not found: {path}",
    "Dosya bulunamadı:": "File not found:",
    "♫ Sadece ses yayında (ekran değişmedi): {name}": "♫ Audio only is live (screen unchanged): {name}",
    "{name} açılamadı.": "Could not open {name}.",
    "Playlist boş. Playlist sayfasından giriş ekleyin.": "The playlist is empty. Add inputs on the playlist page.",
    "Playlist bitti.": "Playlist finished.",
    "Önce bir girişe tıklayıp önizlemeye alın.": "First click an input to put it in the preview.",
    "Playlist durduruldu (playlist dışı bir giriş yayına alındı).":
        "Playlist stopped (an input outside the playlist was taken live).",
    "Adsız proje": "Untitled project",
    "Projede kaydedilmemiş değişiklikler var. Kaydedilsin mi?": "The project has unsaved changes. Save them?",
    "Kaydetme": "Don't Save",
    "Proje Aç": "Open Project",
    "xMix Projesi": "xMix Project",
    "Proje açılamadı:": "Could not open the project:",
    "Bazı medya dosyaları bulunamadı:\n\n": "Some media files were not found:\n\n",
    "Proje açıldı: {path}": "Project opened: {path}",
    "Kaydedilemedi:": "Could not save:",
    "Kaydedildi: {path}": "Saved: {path}",
    "proje": "project",
    "Projeyi Kaydet": "Save Project",
    # --- dil değiştirme
    "Dil değiştirildi. Yeni dilin uygulanması için xMix yeniden başlatılsın mı?":
        "Language changed. Restart xMix now to apply the new language?",
    "Şimdi yeniden başlat": "Restart now",
    "Sonra": "Later",
    "Yeni dil, xMix bir sonraki açılışında uygulanacak.": "The new language will be applied the next time xMix starts.",
    "xMix yeniden başlatılamadı. Lütfen programı kapatıp yeniden açın.":
        "xMix could not be restarted. Please close and reopen it.",
    # --- kutucuklar
    "DOSYA BULUNAMADI": "FILE NOT FOUND",
    "SES": "AUDIO",
    "VİDEO": "VIDEO",
    "Açılamadı": "Could not open",
    "Hazırlanıyor…": "Preparing…",
    "Hızlı": "Quick",
    "Hızlı Geçiş ile yayına al (çift tık)": "Take live with Quick Transition (double-click)",
    "Anında yayına al": "Take live instantly",
    "Sesi aç/kapat": "Mute/unmute",
    "Döngü": "Loop",
    "Ayarlar / Düzenle": "Settings / Edit",
    "Sayfalar": "Pages",
    "Sadece ses: ekrandaki görüntü değişmez": "Audio only: the picture on screen does not change",
    "Görsel ile yayınla: kapak resmi (yoksa siyah ekran) + ses":
        "Play with visual: cover art (or black screen) + audio",
    "Önizlemeye al": "Send to preview",
    "Hızlı Geçiş ile yayına al": "Take live with Quick Transition",
    "◀ Sola taşı": "◀ Move left",
    "Sağa taşı ▶": "Move right ▶",
    "Görseli düzenle (kırp, döndür, renk)…": "Edit image (crop, rotate, color)…",
    "Sayfalar…": "Pages…",
    "🖼 Görsel ile yayınla (kapak / siyah ekran)": "🖼 Play with visual (cover / black screen)",
    "♫ Sadece ses yayınla (ekran değişmez)": "♫ Play audio only (screen unchanged)",
    "Ayarlar…": "Settings…",
    "Kaldır": "Remove",
    # --- video / sayfa çubuğu
    "🖼  Görsel ile yayınla": "🖼  Play with visual",
    "Kapak resmiyle (kapak yoksa siyah ekranla) yayına alır ve sesi çalar":
        "Takes it live with its cover art (black screen if none) and plays the audio",
    "♫  Sadece ses yayınla": "♫  Play audio only",
    "Ekrandaki görüntü değişmez, ses arkada çalar": "The picture on screen stays, the audio plays in the background",
    "♫ Ses yayında: kontrol için aşağıdaki müzik çubuğunu kullanın": "♫ Audio is live: use the music bar below to control it",
    "◀ Önceki sayfa": "◀ Previous page",
    "Sonraki sayfa ▶": "Next page ▶",
    "📄 Sayfalar…": "📄 Pages…",
    "Oynat / Duraklat": "Play / Pause",
    "Başa sar": "Back to start",
    # --- giriş ayarları
    "Giriş Ayarları": "Input Settings",
    "Ad:": "Name:",
    "Dosya:": "File:",
    "Ekrana yerleşim:": "Fit to screen:",
    "Sığdır (kenar boşluklu)": "Fit (with borders)",
    "Doldur (taşanı kırp)": "Fill (crop overflow)",
    "Uzat": "Stretch",
    " sn": " s",
    "Otomatik playlist açıkken bu görsel kaç saniye ekranda kalsın":
        "How many seconds this stays on screen while the playlist runs",
    "Sayfa başına süre:": "Time per page:",
    "Playlist süresi:": "Playlist duration:",
    "Sessiz": "Muted",
    "Döngüde oynat": "Play in a loop",
    "Ses seviyesi:": "Volume:",
    "Kapak resmi var: “Görsel ile yayınla” onu gösterir.": "Has cover art: “Play with visual” shows it.",
    "Kapak resmi yok: “Görsel ile yayınla” siyah ekran gösterir.": "No cover art: “Play with visual” shows a black screen.",
    "Rengi seç…": "Choose color…",
    "Renk:": "Color:",
    "Görseli Düzenle (kırp, döndür, renk)…": "Edit Image (crop, rotate, color)…",
    "Tamam": "OK",
    "İptal": "Cancel",
    "Renk seç": "Choose color",
    # --- sayfalar penceresi
    "◀ Önceki": "◀ Previous",
    "Sonraki ▶": "Next ▶",
    "● Yayına al": "● Take live",
    "Tıkla: o sayfaya geç  ·  Çift tık: o sayfayı yayına al  ·  Klavye/sunum kumandası: → ← veya PageDown/PageUp":
        "Click: go to that page  ·  Double-click: take that page live  ·  Keyboard/clicker: → ← or PageDown/PageUp",
    " (YAYINDA)": " (LIVE)",
    "  Sayfa {page} / {total}": "  Page {page} / {total}",
    "  Hazırlanıyor…": "  Preparing…",
    # --- müzik çubuğu
    "♫ Müzik: —": "♫ Music: —",
    "♫ Müzik: — (ses girişindeki ♫ ile arka planda çalın)": "♫ Music: — (use ♫ on an audio input to play it in the background)",
    "Müziği duraklat / devam": "Pause / resume music",
    "Müziği durdur": "Stop music",
    "Müzik döngüsü": "Loop music",
    "Müzik sesini kapat/aç (yayındaki video etkilenmez)": "Mute/unmute music (the live video is not affected)",
    "Müzik ses seviyesi": "Music volume",
    "Çalıyor": "Playing",
    "Duraklatıldı": "Paused",
    # --- playlist penceresi
    "Görsel": "Image",
    "Video": "Video",
    "Belge": "Document",
    "Ses": "Audio",
    "▶  Başlat": "▶  Start",
    "■  Durdur": "■  Stop",
    "⏮ Önceki": "⏮ Previous",
    "Sonraki ⏭": "Next ⏭",
    "Döngü (sona gelince başa dön)": "Loop (start over at the end)",
    "Proje açılınca otomatik başlat": "Start automatically when the project opens",
    "Tüm girişler": "All inputs",
    "Seçip “Ekle”ye basın (çift tık = ekle). Ana penceredeki kutucukları\nveya dosyaları bu pencereye sürükleyip de ekleyebilirsiniz.":
        "Select and press “Add” (double-click = add). You can also drag tiles from the main window\nor files into this window.",
    "Seçilenleri ekle  →": "Add selected  →",
    "Tümünü ekle": "Add all",
    "Playlist (yukarıdan aşağı sırayla oynar)": "Playlist (plays from top to bottom)",
    "Giriş": "Input",
    "Tür": "Type",
    "Süre": "Duration",
    "Geçiş": "Transition",
    "Çift tık: o öğeden başlat  ·  Süre: görsel/renk için saniye, belge için sayfa başına":
        "Double-click: start from that item  ·  Duration: seconds for images/colors, per page for documents",
    "▲ Yukarı": "▲ Up",
    "▼ Aşağı": "▼ Down",
    "Temizle": "Clear",
    "Yeni eklenenlerin süresi:": "Duration for new items:",
    "video sonuna kadar": "until the video ends",
    "ses sonuna kadar": "until the audio ends",
    " (döngü!)": " (loop!)",
    "Hızlı Geçiş (varsayılan)": "Quick Transition (default)",
    "Playlist boş: soldan giriş ekleyin": "Playlist is empty: add inputs from the left",
    "ÇALIYOR": "PLAYING",
    "Durduruldu  ({n} öğe)": "Stopped  ({n} items)",
    # --- görsel düzenleme
    "Görsel Düzenle": "Edit Image",
    "Döndür / Çevir": "Rotate / Flip",
    "Yatay çevir": "Flip horizontal",
    "Dikey çevir": "Flip vertical",
    "Kırpma (%)  -  önizlemede fareyle sürükleyin, çift tık sıfırlar":
        "Crop (%)  -  drag in the preview, double-click resets",
    "Sol": "Left",
    "Üst": "Top",
    "Sağ": "Right",
    "Alt": "Bottom",
    "Renk ve Ton": "Color and Tone",
    "Parlaklık": "Brightness",
    "Kontrast": "Contrast",
    "Doygunluk": "Saturation",
    "Keskinlik": "Sharpness",
    "Tümünü Sıfırla": "Reset All",
    "Uygula": "Apply",
    # --- çıkış, belgeler, proje dosyası
    "xMix - Çıkış": "xMix - Output",
    "Video oynatılamadı: {err}": "Could not play the video: {err}",
    "Dönüştürme çıktı üretmedi.": "The conversion produced no output.",
    "LibreOffice dönüştüremedi.": "LibreOffice could not convert it.",
    "Yerleşik okuyucu": "Built-in reader",
    "Sunum açılamadı. Eski .ppt / .odp / .key dosyaları için PowerPoint veya LibreOffice gerekir; "
    "ya da dosyayı PowerPoint'te .pptx veya PDF olarak kaydedip ekleyin.\n":
        "Could not open the presentation. Old .ppt / .odp / .key files need PowerPoint or LibreOffice; "
        "or save the file as .pptx or PDF in PowerPoint and add that.\n",
    "PDF açılamadı (bozuk veya şifreli olabilir).": "Could not open the PDF (it may be damaged or password protected).",
    "Bu dosya bir xMix proje dosyası değil.": "This file is not an xMix project file.",
    "Grafik": "Chart",
    # --- v0.9: yazı/alt bant, saat, kamera, ekran yakalama, T-bar, çoklu çıkış, kumanda, geri al, etiketler
    ' (kopya)': ' (copy)',
    '(kamera bulunamadı)': '(no camera found)',
    '(pencere bulunamadı)': '(no window found)',
    '(ses yok)': '(no audio)',
    '+ Ekran': '+ Screen',
    '+ Kamera': '+ Camera',
    '+ Saat': '+ Clock',
    '+ Yazı': '+ Title',
    '+1 dk': '+1 min',
    '−1 dk': '−1 min',
    'Alt bant (isim / unvan)': 'Lower third (name / title)',
    'Alt satır:': 'Second line:',
    'Ana çıkış üst çubuktaki “Çıkış ekranı” ve TAM EKRAN (F11) ile açılır.\nBuradan aynı anda başka ekranlara da (ör. sahne monitörü, ikinci projeksiyon) çıkış verin.': 'The main output is opened with “Output screen” and FULLSCREEN (F11) in the top bar.\nFrom here you can also send output to other screens at the same time (e.g. a stage monitor, a second projector).',
    'Arka plan': 'Background',
    'Arka plan saydamlığı:': 'Background opacity:',
    "Aynı Wi-Fi / ağdaki telefon veya tabletin tarayıcısından xMix'i yönetin:\nönizlemeye alma, yayına alma, geçişler, siyah ekran, playlist ve üst katmanlar.": 'Control xMix from the browser of a phone or tablet on the same Wi-Fi / network:\npreview, take live, transitions, black screen, playlist and overlays.',
    'Aynı anda birden fazla ekrana çıkış': 'Output to more than one screen at the same time',
    'Açık': 'On',
    'Açık. Telefonda şu adresi açın:': 'On. Open this address on your phone:',
    'Açık: yayında bir üst katman (yazı, alt bant, saat, logo) var. Tıkla: kaldır / son üst katmanı geri getir': 'On: an overlay (title, lower third, clock, logo) is live. Click: remove it / bring back the last overlay',
    'Başlık': 'Title',
    'Bilgisayarda kamera veya capture kartı bulunamadı.\nCihazı takıp tekrar deneyin.': 'No camera or capture card was found on this computer.\nConnect the device and try again.',
    'Bitince yazı:': 'Text when finished:',
    'Boyut:': 'Size:',
    'Bu renk etiketinde giriş yok. Sağ tık → Renk etiketi ile girişleri gruplayın.': 'No inputs with this color tag. Group inputs with right-click → Color tag.',
    'Bütün ekran': 'Whole screen',
    'Capture kartının veya mikrofonun sesi, giriş yayındayken hoparlörden verilir': 'The sound of the capture card or microphone is played while the input is live',
    'Değişiklikler yayında hemen görünür. Renk düzeltmesi işlemciyi biraz daha yorar.': 'Changes appear live right away. Color correction uses a bit more CPU.',
    'Dü&zen': '&Edit',
    'EKRAN': 'SCREEN',
    'Ek çıkış {n}': 'Extra output {n}',
    'Ekran': 'Screen',
    'Ekran Yakalama': 'Screen Capture',
    'Ekran Yakalama Ekle…': 'Add Screen Capture…',
    'Ekran:': 'Screen:',
    'Etiket (alt satır):': 'Label (second line):',
    'Etiket yok': 'No tag',
    'Geri al': 'Undo',
    'Geri al (Ctrl+Z)': 'Undo (Ctrl+Z)',
    'Geri alındı.': 'Undone.',
    'Geri sayım': 'Countdown',
    'Geri sayım süresi:': 'Countdown time:',
    'Giriş adı:': 'Input name:',
    'Gri': 'Gray',
    'Göster:': 'Show:',
    'Gösterilen:': 'Shows:',
    'KAMERA': 'CAMERA',
    'Kalın': 'Bold',
    'Kamera': 'Camera',
    'Kamera / Capture Kartı': 'Camera / Capture Card',
    'Kamera / Capture Kartı Ekle…': 'Add Camera / Capture Card…',
    'Kamera / capture kartı:': 'Camera / capture card:',
    'Kamera bulunamadı: {name}': 'Camera not found: {name}',
    'Kapalı.': 'Off.',
    'Adres:': 'Address:',
    'Telefonun kamerasıyla QR kodu okutun.': 'Scan the QR code with your phone camera.',
    'Kapat': 'Close',
    'Kaynak:': 'Source:',
    'Kırmızı': 'Red',
    'Listeyi yenile': 'Refresh list',
    'Mavi': 'Blue',
    'Mor': 'Purple',
    'Not: Mikrofon seçerseniz hoparlörden geri besleme (çınlama) olabilir.': 'Note: if you pick a microphone, the speakers may cause feedback (howling).',
    'Ortada büyük yazı': 'Large centered text',
    'PENCERE': 'WINDOW',
    'PIN (isteğe bağlı):': 'PIN (optional):',
    'Pembe': 'Pink',
    'Pencere bulunamadı: {name}': 'Window not found: {name}',
    'Port açılamadı ({port}): {err}': 'Could not open port ({port}): {err}',
    'Port:': 'Port:',
    'Renk düzeltme': 'Color correction',
    'Renk etiketi': 'Color tag',
    'Renk etiketine göre grupla: yalnızca o renkteki girişleri göster': 'Group by color tag: show only the inputs with that color',
    'Renkler:': 'Colors:',
    'SAAT': 'CLOCK',
    'Saat': 'Clock',
    'Saat / Geri Sayım': 'Clock / Countdown',
    'Saat / Geri Sayım Ekle…': 'Add Clock / Countdown…',
    'Saniyeleri göster': 'Show seconds',
    'Sarı': 'Yellow',
    'Sağ alt köşe': 'Bottom right corner',
    'Sağ üst köşe': 'Top right corner',
    'Ses girişi:': 'Audio input:',
    'Sıfırla': 'Reset',
    'T-bar: sağa çekerek önizlemedeki girişi Hızlı Geçiş türüyle elle yayına alın.\nYarıda bırakabilir, geri çekerek vazgeçebilirsiniz.': 'T-bar: drag right to take the preview input live by hand with the Quick Transition type.\nYou can stop halfway, or drag back down to cancel.',
    'Tek pencere': 'Single window',
    'Telefondan / tabletten web tarayıcısıyla kumanda': 'Control from a phone / tablet web browser',
    'Turuncu': 'Orange',
    'Tür:': 'Type:',
    'Uzaktan Kumanda (telefon / tablet)': 'Remote Control (phone / tablet)',
    'Uzaktan Kumanda (telefon / tablet)…': 'Remote Control (phone / tablet)…',
    'Uzaktan kumanda açık: {url}': 'Remote control is on: {url}',
    'Uzaktan kumandayı aç': 'Turn on remote control',
    'Windows güvenlik duvarı izin isterse “Özel ağlar” için izin verin.': 'If Windows Firewall asks, allow access on “Private networks”.',
    'Yakala:': 'Capture:',
    'Yayın (program)': 'Program (live)',
    'Yazı': 'Title',
    'Yazı / Alt Bant': 'Title / Lower Third',
    'Yazı / Alt Bant Ekle…': 'Add Title / Lower Third…',
    'Yazı tipi:': 'Font:',
    'Yazı yüksekliği, ekran yüksekliğinin yüzdesi': 'Text height as a percentage of the screen height',
    'Yazı:': 'Text:',
    'Yeniden adlandır': 'Rename',
    'Yeniden adlandır…': 'Rename…',
    'Yerleşim:': 'Layout:',
    'Yeşil': 'Green',
    'Yinele': 'Redo',
    'Yinele (Ctrl+Y)': 'Redo (Ctrl+Y)',
    'Yinelendi.': 'Redone.',
    'boş = şifresiz': 'empty = no PIN',
    'Çoğalt': 'Duplicate',
    'Çı&kış': '&Output',
    'Çıkışlar': 'Outputs',
    'Çıkışlar (birden fazla ekran)…': 'Outputs (multiple screens)…',
    'Çıkışın gösterildiği ekranı yakalarsanız görüntü kendi içinde tekrar eder.': 'If you capture the screen the output is shown on, the picture repeats inside itself.',
    'Önizleme': 'Preview',
    'Önizlemeyi üst katman olarak göster (resmin üstünde)': 'Show the preview as an overlay (on top of a picture)',
    'Üst bant': 'Top band',
    'Üst katman yok. Yazı, saat veya görsel kutucuğundaki ▣ ile bindirin.': 'No overlay. Use ▣ on a title, clock or image tile to overlay it.',
    'Üst katman: yayındaki görüntünün üstüne bindir / kaldır (O)': 'Overlay: put on top of the live picture / remove (O)',
    'ör. Başlıyoruz!': 'e.g. Starting now!',
    'ör. Programın başlamasına': 'e.g. Starting in',
    'ör. unvan veya açıklama (isteğe bağlı)': 'e.g. job title or description (optional)',
    'İleri sayım (kronometre)': 'Count up (stopwatch)',
    'İpucu: ▣ düğmesiyle bu girişi yayındaki görüntünün üstüne bindirebilirsiniz\n(üst katman). Tam ekran yayına alındığında arka plan rengi kullanılır.': 'Tip: with the ▣ button you can put this input on top of the live picture\n(overlay). When taken live full screen, the background color is used.',
    '⏮ Baştan': '⏮ Restart',
    'Yazı rengi': 'Text',
    'Üst katmanı fareyle sürükleyerek taşıyın, tekerlekle büyütüp küçültün, çift tıklayarak ilk yerine alın.':
        'Drag the overlay with the mouse to move it, use the wheel to resize it, double-click to reset it.',
    'Arka planı şeffaf olduğu için yayındaki görüntünün üstüne bindirildi (üst katman). Kaldırmak için O veya ▣.':
        'Its background is transparent, so it was put on top of the live picture (overlay). Press O or ▣ to remove it.',
    '▣ Üst katman  (O)': '▣ Overlay  (O)',
    '▣ Üst katman olarak göster / kaldır': '▣ Show / remove as overlay',
    '📱 Kumanda…': '📱 Remote…',
    '🖥 Çıkışlar…': '🖥 Outputs…',
}
