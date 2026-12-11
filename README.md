# xMix

Açık kaynak, vMix tarzı **görsel/video yansıtma** programı. Görselleri ve videoları bir oynatma listesine
ekleyin, geçiş efektleriyle ikinci (veya istediğiniz) monitöre tam ekran yansıtın, projeyi `.xmix`
dosyası olarak kaydedip daha sonra aynen geri açın.

## Özellikler
- **Çıkış ekranı seçimi:** Bağlı monitörlerden birini seçip tam ekran çıkış açın (F11). Esc ile kapanır.
- **Program önizleme:** Kontrol penceresinde çıkışta ne varsa canlı görünür.
- **Oynatma listesi:** Sürükle-bırak ile dosya/klasör ekleme, sıralama, çift tıkla yayına alma.
- **Geçişler:** Kesme, çapraz geçiş (fade), siyaha geçiş, sola/sağa/yukarı kaydırma, yakınlaşma, wipe. Öğe başına süre ayarı.
- **Otomatik ilerleme:** Görseller belirlenen süre sonra, videolar bitince sıradakine geçer. Liste döngüsü.
- **Video:** Ses seviyesi, döngü, duraklat/devam.
- **Görsel düzenleme:** Fare ile kırpma, 90° döndürme, yatay/dikey çevirme, parlaklık, kontrast, doygunluk, keskinlik.
  Düzenlemeler orijinal dosyayı değiştirmez, projede saklanır.
- **Ekrana yerleşim:** Sığdır / Doldur / Uzat.
- **Düz renk** öğeleri ve **Siyah ekran** butonu.
- **Proje dosyası (.xmix):** Liste, sıra, geçişler, düzenlemeler, çıkış ekranı ve ayarlar kaydedilir.
  Klasör taşınırsa medya dosyaları göreli yoldan da bulunur. Son projeler menüsü.

## Çalıştırma
**Windows:** Python 3.10+ kurulu olsun ([python.org](https://www.python.org/downloads/), kurulumda "Add to PATH" işaretli),
sonra `calistir.bat` dosyasına çift tıklayın. İlk açılışta gerekli paketler kurulur.

**Elle:**
```bash
pip install -r requirements.txt
python main.py               # veya: python main.py proje.xmix
```

## .exe oluşturma
Windows'ta `exe_olustur.bat` dosyasına çift tıklayın. Sonuç: `dist\xMix\xMix.exe`
(`dist\xMix` klasörünü bütün olarak taşıyın). Kod GitHub'daysa `.github/workflows/build-exe.yml`
main dalına her gönderimde ve her `v*` etiketinde exe'yi otomatik derler (Actions sekmesi → son çalışma → Artifacts → xMix-windows).

## Kısayollar
| Tuş | İşlev |
|---|---|
| Çift tık / Ctrl+Enter | Seçili öğeyi yayına al |
| Ctrl+→ / Ctrl+← | Sonraki / önceki |
| Ctrl+B | Siyah ekran |
| Ctrl+Space | Videoyu duraklat/devam |
| F11 | Çıkışı aç/kapat |
| Ctrl+E | Görseli düzenle |
| Ctrl+S / Ctrl+O / Ctrl+N | Kaydet / Aç / Yeni |

## Proje dosyası biçimi
`.xmix` dosyası okunabilir bir JSON'dur: `settings` (çıkış ekranı, otomatik ilerleme vb.) ve `items`
(dosya yolu, göreli yol, süre, geçiş, yerleşim, görsel düzenlemeleri).

## Teknoloji
Python + [PySide6 (Qt 6)](https://doc.qt.io/qtforpython-6/) arayüz, çoklu monitör ve video (FFmpeg tabanlı QtMultimedia) için;
[Pillow](https://python-pillow.org/) görsel düzenleme için.

## Lisans
MIT
