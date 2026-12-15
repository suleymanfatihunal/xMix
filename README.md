<p align="center">
  <img src="assets/xmix.png" width="110" alt="xMix logo">
</p>
<h1 align="center">xMix</h1>
<p align="center"><b>🇹🇷 Türkçe</b> &nbsp;·&nbsp; <a href="README.en.md">🇬🇧 English</a></p>
<p align="center">
  <b>Ücretsiz ve açık kaynak projeksiyon / ikinci ekran yansıtma programı</b><br>
  Görsel, video, ses, PDF ve PowerPoint dosyalarını tek tıkla ikinci monitöre veya projeksiyona tam ekran yansıtın.
</p>
<p align="center">
  <a href="https://github.com/suleymanfatihunal/xmix/releases/latest/download/xMix.exe"><img src="https://img.shields.io/badge/%C4%B0ndir-xMix.exe-2ea44f?style=for-the-badge" alt="xMix.exe indir"></a>
</p>
<p align="center">
  <img src="https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D6?logo=windows" alt="Windows 10 / 11">
  <img src="https://img.shields.io/badge/lisans-MIT-green" alt="MIT lisansı">
  <img src="https://img.shields.io/badge/kurulum-gerekmez-blueviolet" alt="Kurulum gerekmez">
  <img src="https://img.shields.io/badge/dil-T%C3%BCrk%C3%A7e%20%7C%20English-orange" alt="Türkçe ve İngilizce arayüz">
  <img src="https://img.shields.io/badge/Python-PySide6%20(Qt%206)-3776AB?logo=python&logoColor=white" alt="Python + PySide6">
</p>

![xMix arayüzü: solda önizleme, sağda yayın, altta girişler](docs/arayuz_v09.png)

Görselleri, videoları, müzikleri ve sunumları giriş olarak ekleyin, soldaki önizlemede hazırlayın, tek tuşla geçiş
efektiyle (Fade, Wipe, Kaydır, Zoom) ikinci ekrana yansıtın. Projeyi `.xmix` dosyası olarak kaydedip daha sonra aynen geri açın.

**Kimler için?** Konferans ve seminerler, okul törenleri ve sınıf, düğün / nişan / etkinlik ekranları, cami, kilise ve
dernek salonları, sahne ve tiyatro, toplantı odaları, mağaza ve vitrin ekranları: kısacası bir bilgisayara bağlı
projeksiyon veya TV'de görsel, video ve slayt göstermek isteyen herkes.

## ⬇️ İndir
**[xMix.exe (son sürüm)](https://github.com/suleymanfatihunal/xmix/releases/latest/download/xMix.exe)**: kurulum gerekmez, çift tıklayıp çalıştırın.
Releases sayfasında her zaman yalnızca en son sürüm durur.

> **"Windows kişisel bilgisayarınızı korudu" uyarısı çıkarsa:** xMix imzasız, yeni bir program olduğu için SmartScreen
> ilk açılışta uyarabilir. **Ek bilgi → Yine de çalıştır** deyin. Kaynak kodun tamamı bu sayfada açıktır ve exe,
> GitHub Actions tarafından bu koddan otomatik derlenir.

## Nasıl çalışır?
![xMix nasıl çalışır](docs/calisma_v09.png)

1. **Ekle:** Görsel, video, ses, PDF ve PowerPoint dosyalarını pencereye sürükleyip bırakın.
2. **Hazırla:** Bir kutucuğa tıklayın; içerik soldaki turuncu **ÖNİZLEME** ekranında görünür.
3. **Yayınla:** Space'e veya bir geçiş butonuna (Fade, Wipe, Kaydır, Zoom) basın; içerik sağdaki yeşil **YAYIN**
   ekranına ve ikinci monitöre / projeksiyona geçer (TAM EKRAN / F11 ile çıkışı açın).
4. **Kaydet:** Ctrl+S ile her şey `.xmix` proje dosyasına kaydedilir; açtığınızda aynen geri gelir.

## Ekran düzeni
| Sol | Orta | Sağ |
|---|---|---|
| **ÖNİZLEME** (turuncu): seçtiğiniz giriş | Geçiş butonları: Hızlı Geçiş, Kes, Fade, Wipe, Kaydır, Zoom, Siyah/FTB | **YAYIN** (yeşil): çıkış ekranında görünen |

Altta girişler kutucuk olarak durur: **tıkla** = önizlemeye al, **çift tıkla / “Hızlı”** = yayına al,
**“Kes”** = anında yayına al, 🔊 ses aç/kapa, ⟲ video döngüsü, ⚙ ayarlar (yerleşim, ses, görsel düzenleme).
Sağ tık menüsünden sıralama ve kaldırma yapılır.

## Özellikler
### v0.9'da yeni
- **Yazı ve alt bant (+ Yazı):** Ekrana başlık yazın ya da isim / unvan şeridi (alt bant) hazırlayın. Yazı tipi, boyut,
  kalınlık, yazı ve arka plan rengi, saydamlık; yerleşim olarak ortada büyük yazı, alt bant, üst bant veya köşe.
  Canlı önizlemeli düzenleyici.
- **Üst katman (overlay):** Yazı, alt bant, saat veya logo (PNG) kutucuğundaki **▣** ile girişi yayındaki görüntünün
  üstüne bindirin; altta geçiş yapsanız da üstte kalır. **O** tuşu kaldırır / son üst katmanı geri getirir.
  Üst katman önizlemede de görünür: fareyle sürükleyerek taşıyın, tekerlekle büyütüp küçültün, çift tıkla sıfırlayın.
  Arka planı şeffaf (saydamlığı %100'den az) bir yazı veya saati yayına aldığınızda otomatik olarak üst katman olur.
- **Saat ve geri sayım (+ Saat):** Saat, geri sayım (ör. 05:00, bitince "Başlıyoruz!" yazısı) veya kronometre.
  Tam ekran ya da köşede üst katman olarak gösterin; ⏮ baştan, ⏯ duraklat (K), −1 / +1 dk. Önizleme, yayın ve üst katman aynı sayacı gösterir; girişi tekrar yayına almak sayacı sıfırlamaz.
- **Videolarda renk düzeltme:** Video ayarlarında parlaklık, kontrast, doygunluk; yayında hemen uygulanır.
  Kamera ve ekran yakalama girişlerinde de çalışır.
- **T-bar:** Orta sütundaki yatay sürgüyü sağa çekerek geçişi elle, istediğiniz hızda yapın; yarıda bırakabilir,
  geri çekerek vazgeçebilirsiniz.
- **Kamera / capture kartı (+ Kamera):** Webcam veya HDMI capture kartını giriş olarak ekleyin; istenirse capture
  kartının / mikrofonun sesi de yayında verilir. Aynı kamera önizlemede ve yayında aynı anda görünebilir.
- **Ekran yakalama (+ Ekran):** Bütün bir monitörü veya tek bir pencereyi (ör. tarayıcı, Excel) canlı yansıtın.
- **Birden fazla çıkış (🖥 Çıkışlar…):** Ana çıkışa ek olarak 3 ekrana daha aynı anda yayın veya önizleme verin
  (ör. ikinci projeksiyon, sahne monitörü).
- **Telefondan kumanda (📱 Kumanda…):** Aynı Wi-Fi'deki telefon veya tabletin tarayıcısından girişleri önizlemeye /
  yayına alın, Hızlı Geçiş, Kes, FTB, önceki / sonraki, playlist ve üst katmanları yönetin. İsteğe bağlı PIN.
  Uygulama kurmak gerekmez; xMix'in gösterdiği adresi (ör. `http://192.168.1.20:8088/`) açmanız yeterli
  ya da pencerede çıkan QR kodu telefonun kamerasıyla okutun (IP değişirse QR kod da kendiliğinden yenilenir).
  Telefonda önizleme ve yayın ekranları küçük resim olarak canlı görünür.

  ![Telefondan kumanda: önizleme ve yayın ekranları, geçiş butonları ve girişler](docs/kumanda_v09.png)
- **Geri al / yinele:** Ctrl+Z / Ctrl+Y (ve üst çubuktaki ↶ ↷) ile giriş ekleme, silme, sıralama, ayar ve playlist
  değişiklikleri geri alınır.
- **Giriş adı ve renk etiketi:** Sağ tık → **Yeniden adlandır**, **Renk etiketi** (8 renk), **Çoğalt**. Alttaki
  **Göster** listesinden yalnızca bir renkteki girişleri gösterip girişleri gruplayın.

### Diğer özellikler
- **Türkçe / İngilizce arayüz:** Menüdeki **🌐 Dil / Language** ya da sağ üstteki **🌐 TR / EN** düğmesiyle dili
  değiştirin; xMix açık projenizle birlikte yeni dilde yeniden açılır. İlk açılışta Windows'un diline göre seçilir.
- **Sabit yayın:** Yayına aldığınız görsel siz değiştirene kadar ekranda kalır.
- **Playlist sayfası (📋 Playlist…):** Girişlerden istediklerinizi seçip istediğiniz sırayla playlist'e koyun
  (aynı giriş birden fazla kez eklenebilir). Her öğeye ayrı süre ve geçiş verin. Başlat / Durdur / Önceki / Sonraki,
  döngü ve "proje açılınca otomatik başlat" seçenekleri. Çalan öğe yeşil görünür. Program açılışta playlist kapalı başlar.
- **Video kontrolü:** Oynat/duraklat, ±10 sn, başa sar, sürükleyerek ileri-geri sarma, geçen/kalan süre. Önizlemede sardığınız
  noktadan yayına alınır.
- **Ses:** Girişe göre sessize alma ve ses seviyesi, ana ses seviyesi ve yayın sessiz butonu.
- **PDF ve PowerPoint (PPTX/PPSX/POTX):** Eklenince sayfalarına ayrılır. Yayındayken → / ← veya PageDown / PageUp
  (sunum kumandası) ile sayfa değişir; son sayfadan sonra sıradaki girişe geçilir. 📄 **Sayfalar** penceresinde tüm
  sayfalar küçük resim olarak görünür, tıklayarak istediğiniz sayfaya atlarsınız.
  **PowerPoint gerekmez:** xMix'in yerleşik PPTX okuyucusu slaytları (arka plan, tema renkleri, şekiller, metinler,
  madde işaretleri, resimler, tablolar, gruplar) kendisi çizer. Bilgisayarda PowerPoint veya LibreOffice varsa, en iyi
  görünüm için önce onlar kullanılır. Grafik (chart) ve SmartArt yalnızca PowerPoint/LibreOffice ile tam görünür.
  Eski .ppt / .odp dosyaları için PowerPoint veya LibreOffice gerekir.
- **Her zaman üstte çıkış:** Tam ekran çıkış Win+D (masaüstünü göster) veya küçültme ile kaybolmaz; görev çubuğunda ve
  Alt+Tab'da ayrı pencere olarak görünmez, Windows görev çubuğu yansıtılan ekranın üstüne çıkamaz, kontrol penceresine geçerken titremez. Kapatmak için F11 veya TAM EKRAN butonu.
- **Ses / müzik (MP3, WAV, FLAC, M4A, AAC, OGG, OPUS, WMA):** İki şekilde yayınlanır:
  **🖼♫ Görsel ile yayınla** (kapak resmi gösterilir, yoksa siyah ekran) veya **♫ Sadece ses** (ekrandaki görüntü
  değişmez, ses arkada çalar; görsel/video yayındayken arka plan müziği). Önizlemede ses seçiliyken iki büyük buton da
  çıkar. Müzik çubuğunda duraklat/durdur, sarma, döngü, ayrı ses seviyesi ve sessiz butonu var (N: duraklat/devam).
  Videonun sesi (M / "Video sesi") ve müziğin sesi birbirinden bağımsızdır. Ses girişleri playlist'te bitene kadar çalar.
- **Sürükle-bırak:** Dosyaları pencerenin herhangi bir yerine bırakın; kutucukları sürükleyerek sıralayın ya da
  Playlist penceresine sürükleyip ekleyin.
- **Görsel düzenleme:** Fare ile kırpma, 90° döndürme, çevirme, parlaklık, kontrast, doygunluk, keskinlik (orijinal dosya değişmez).
- **Ekrana yerleşim:** Sığdır / Doldur / Uzat. **Düz renk** girişleri.
- **Çıkış ekranı seçimi** ve tam ekran (F11, çıkışta Esc kapatır).
- **Proje dosyası (.xmix):** Girişler, sıra, düzenlemeler, ses ayarları, geçiş türü/süresi ve çıkış ekranı kaydedilir.
  Klasör taşınırsa medya dosyaları göreli yoldan bulunur. Son projeler menüsü.

## Kısayollar
| Tuş | İşlev |
|---|---|
| 1-9 | O girişi önizlemeye al |
| Ctrl+1-9 | O girişi doğrudan yayına al |
| Space | Hızlı Geçiş (önizleme → yayın) |
| Enter | Kes |
| F / W / S / Z | Fade / Wipe / Kaydır / Zoom |
| B | Siyah ekran (FTB) aç/kapa |
| → / ← | Sıradaki / önceki girişi yayına al (yayında belge varsa önce sayfa değişir) |
| PageDown / PageUp | Yayındaki PDF/PPTX'te sonraki / önceki sayfa |
| K | Yayındaki videoyu (veya geri sayımı) duraklat/oynat |
| O | Üst katmanı kaldır / son üst katmanı geri getir |
| N | Arka plan müziğini duraklat/devam |
| M | Yayındaki videonun sesini kapat/aç (müzik etkilenmez) |
| F11 | Tam ekran çıkış |
| Ctrl+S / Ctrl+O / Ctrl+N | Kaydet / Aç / Yeni |
| Ctrl+Z / Ctrl+Y | Geri al / Yinele |
| Ctrl+T | Yazı / alt bant ekle |

## Geliştiriciler için
```bash
pip install -r requirements.txt
python main.py               # veya: python main.py proje.xmix
```
İkon: `python tools/make_icon.py` ile `assets/` altına yeniden üretilir.
Windows'ta `calistir.bat` (Python ile çalıştır) ve `exe_olustur.bat` (yerelde exe üret) hazır.
`main` dalına her gönderimde GitHub Actions tek dosyalık `xMix.exe` derleyip Releases'e koyar.
Çeviriler `xmix/i18n.py` içinde durur (Türkçe metin → İngilizce karşılığı); `XMIX_LANG=en` ya da `tr` ile dil zorlanabilir.

Teknoloji: Python + [PySide6 (Qt 6)](https://doc.qt.io/qtforpython-6/) (arayüz, çoklu monitör, FFmpeg tabanlı video),
[Pillow](https://python-pillow.org/) (görsel düzenleme).

## Hata bildirimi ve öneriler
Bir sorun mu buldunuz ya da yeni bir özellik mi istiyorsunuz? [Issues](https://github.com/suleymanfatihunal/xmix/issues) sayfasından yazabilirsiniz.
Beğendiyseniz sağ üstteki ⭐ **Star** butonuna basarak projenin daha çok kişiye ulaşmasına yardım edebilirsiniz.

## English
**xMix** is a free, open-source **projector / second-screen presentation app for Windows**. Add images, videos,
music, PDF and PowerPoint files, cue them in the preview, then send them full screen to a second monitor or projector
with one key and a transition (cut, fade, wipe, slide, zoom).

- Preview / Program layout, live stays fixed until you change it
- Optional playlist with per-item duration and transition, loop, autostart
- Video seek, mute, volume; background music independent of video audio; audio cover art
- PDF and PowerPoint (PPTX/PPSX/POTX) split into pages, **no PowerPoint installation required**
- Always-on-top borderless output (survives Win+D, hidden from taskbar and Alt+Tab)
- Basic image editing: crop, rotate, flip, brightness, contrast, saturation, sharpness
- Drag and drop, keyboard shortcuts, project files (`.xmix`) that restore everything

- **Interface in English and Turkish** (switch from the 🌐 Dil / Language menu)
- **New in v0.9:** titles and lower thirds, overlays, clock / countdown, video color correction, T-bar,
  camera / capture card and screen capture inputs, multiple outputs, phone remote control, undo / redo, color tags

**[Download xMix.exe](https://github.com/suleymanfatihunal/xmix/releases/latest/download/xMix.exe)**: portable, no installer.
**[Full English README →](README.en.md)**

## Lisans
[MIT](LICENSE): ücretsiz kullanabilir, değiştirebilir ve dağıtabilirsiniz.
