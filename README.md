# xMix

Açık kaynak **görsel/video yansıtma** programı. Görselleri ve videoları giriş olarak ekleyin,
önizlemede hazırlayın, tek tuşla geçiş efektiyle ikinci (veya istediğiniz) monitöre tam ekran yansıtın.
Projeyi `.xmix` dosyası olarak kaydedip daha sonra aynen geri açın.

![xMix arayüzü](docs/arayuz.png)

## ⬇️ İndir
**[xMix.exe (son sürüm)](../../releases/latest/download/xMix.exe)**: kurulum gerekmez, çift tıklayıp çalıştırın.
Releases sayfasında her zaman yalnızca en son sürüm durur.

## Nasıl çalışır?
![xMix nasıl çalışır](docs/calisma.png)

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
| K | Yayındaki videoyu duraklat/oynat |
| N | Arka plan müziğini duraklat/devam |
| M | Yayındaki videonun sesini kapat/aç (müzik etkilenmez) |
| F11 | Tam ekran çıkış |
| Ctrl+S / Ctrl+O / Ctrl+N | Kaydet / Aç / Yeni |

## Geliştiriciler için
```bash
pip install -r requirements.txt
python main.py               # veya: python main.py proje.xmix
```
İkon: `python tools/make_icon.py` ile `assets/` altına yeniden üretilir.
Windows'ta `calistir.bat` (Python ile çalıştır) ve `exe_olustur.bat` (yerelde exe üret) hazır.
`main` dalına her gönderimde GitHub Actions tek dosyalık `xMix.exe` derleyip Releases'e koyar.

Teknoloji: Python + [PySide6 (Qt 6)](https://doc.qt.io/qtforpython-6/) (arayüz, çoklu monitör, FFmpeg tabanlı video),
[Pillow](https://python-pillow.org/) (görsel düzenleme).

## Lisans
MIT
