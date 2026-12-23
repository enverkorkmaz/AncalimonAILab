# Orchestra v1.1 ve v1.2 karşılaştırması

24 Aralık 2026 · [Deney protokolü ve ortak görev](Mikro-AB.md)

İki sürüm de aynı kabul kontrollerini geçti. v1.2 görevi **34,5 saniye daha erken** bitirdi. Önbellek dışı girdi ve çıktı toplamı %11,0 azaldı. Buna karşılık model dokuz ek çağrı yaptı ve toplam token tüketimi %23,7 arttı.

## Deney düzeni

İki ayrı Git çalışma ağacının tabanı `26caf92` idi. A kolu bu sürümdeki Orchestra v1.1'i, B kolu `f4ebcf6` içindeki v1.2 paketini kullandı. Kura sonucu önce B, sonra A çalıştı. Bağımsız Codex oturumlarında aynı istem, sabit bir salt okunur Brain kesiti, sentetik test verileri ve aynı yazma izinleri kullanıldı. Oturum kayıtlarından yüklenen skill metni, Astra Medium modeli ve eforu doğrulandı.

Her iki Conductor da hesaplama, API, arayüz ve testleri doğrudan üstlendi. Görev dört dosyayla sınırlıydı. Bu koşu büyük işlerde delegasyon davranışını göstermiyor.

## Ölçümler

Değişim sütunu B ile A arasındaki farkı gösterir. Telemetry ve Context Economy toplamları eşleşti. Bağımsız inceleme tüketimi uygulama toplamlarından ayrı tutuldu.

| Metrik | A · v1.1 | B · v1.2 | Değişim |
|---|---:|---:|---:|
| Total token | 807.901 | 999.000 | +191.099 |
| Cached input | 773.349 | 968.239 | +194.890 |
| Uncached input | 27.254 | 23.587 | −3.667 |
| Output | 7.298 | 7.174 | −124 |
| Reasoning, output içinde | 327 | 264 | −63 |
| Uncached + output | 34.552 | 30.761 | −3.791 |
| Cache isabeti | %96,60 | %97,62 | +1,02 puan |
| Conductor · Astra Medium | 807.901 | 999.000 | +191.099 |
| Worker token / adet | 0 / 0 | 0 / 0 | 0 |
| Başlangıç input | 14.350 | 14.278 | −72 |
| Son input | 36.628 | 33.119 | −3.509 |
| Maksimum input | 36.628 | 33.119 | −3.509 |
| Ortalama input | 27.607 | 26.100,7 | −1.506,3 |
| Son / ilk | 2,552× | 2,320× | −0,232× |
| Compaction | 0 | 0 | 0 |
| Brain kaynak metni, yaklaşık karakter | 1.222 | 228 | eksik okuma |
| note.json içeren komutlar | 2 | 4 | +2 |
| Tekrar dosya başvuruları, yaklaşık | 14 | 16 | +2 |
| Toplam terminal çıktısı, karakter | 66.917 | 40.855 | −26.062 |
| 8.000 karakteri aşan çıktılar | 2 | 0 | −2 |
| En büyük çıktı, karakter | 12.541 | 7.894 | −4.647 |
| Kesilme uyarılı araç sonuçları | 4 | 2 | −2 |
| Model çağrısı | 29 | 38 | +9 |
| Araç çağrısı | 28 | 37 | +9 |
| Alt komutlar | 23 | 25 | +2 |
| Sıfır dışı çıkışla biten komut | 8 | 10 | +2 |
| Uygulama oturumu yeniden başlatma | 0 | 0 | 0 |
| unittest geçen komutlar | 9 | 7 | −2 |
| Belirlenen teslim alanları | 4 | 4 | 0 |
| Delege edilen paketler | 0 | 0 | 0 |
| Conductor’da kalan alanlar | 4 | 4 | 0 |
| Brifing ve worker devir adedi / karakter | 0 / 0 | 0 / 0 | 0 |
| Paralel worker süresi | 0 sn | 0 sn | 0 |
| Son yama çağrısından kapanışa | 231,6 sn | 193,5 sn | −38,1 sn |
| Bu aralıkta kaydedilen toplam token | 644.279 | 824.210 | +179.931 |
| Teslim süresi | 344,2 sn | 309,7 sn | −34,5 sn |
| 5 saatlik kullanılan kota, hesap | %40 → %49 | %24 → %39 | +9 ve +15 puan |
| Haftalık kullanılan kota, hesap | %76 → %78 | %74 → %76 | +2 ve +2 puan |
| Kabul | Geçti | Geçti | Eşit |
| Bağımsız kalite | 10/10 | 10/10 | Eşit |
| Ayrı Sol High değerlendirmesi, total | 109.839 | 87.026 | −22.813 |
| Ayrı değerlendirme, uncached + output | 22.142 | 17.445 | −4.697 |
| Ayrı değerlendirme süresi | 33,5 sn | 30,4 sn | −3,1 sn |

## Kabul ve yorum

- İki aday da 45 hesaplama ve API kontrolünü geçti. Her adayda 78 Python testinin 77’si geçti. Canlı Brain gerektiren test başlangıçta ve teslimde atlandı.
- TypeScript ve Vite derlemesi, genel Edge ve Economy testleri başarılıydı. 390 ve 1440 pikselde boş oturum, klavye kullanımı, bekleme ve hata sonrasında eski sonucun temizlenmesi doğrulandı.
- İki bağımsız Sol High oturumu sürüm ve tüketim bilgilerini görmeden kodu inceledi. İki aday da beş boyutun her birinde 2/2 aldı.
- Windows sandbox kısıtları iki kolda da bağlantı ve test sorunlarına yol açtı. Son yama ile kapanış arasındaki süre, doğrulama ve sorun giderme çalışmalarını birlikte kapsar. Ortak kabul kontrolleri ayrıca çalıştırıldı.
- B kolunda PowerShell hatalarından sonra Brain kesitinin yalnızca başı görüldü. Daha az karakter okunması burada başarılı bir optimizasyon sayılmadı. Dosya başvuruları arama ve okuma komutlarında tekrarlanan dosya adlarından hesaplandı. Gereksiz tekrarların kesin sayısı bilinmiyor.
- Codex JSONL kota örnekleri aynı zaman penceresinden alındı. Deney yöneticisi de hesabı kullandığı için kota farkları tek tek sürümlere atfedilemez. Önbellek koşulları eşitlenemedi. Tek koşudan abonelik maliyeti veya genel performans sonucu çıkarılamaz.
