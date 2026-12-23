# Rol ve model seçimi

Aşağıdakiler başlangıç hipotezi. Önce yerel katalog, erişim, görev riski, ölçülmüş başarı ve tekrar maliyetine bak. Rol bir sorumluluktur. Bir süreç birden fazla uyumlu rol alabilir.

| Sorumluluk | İlk aday | Efor |
|---|---|---|
| Conductor | Kullanıcı seçimi | Seçili |
| Explorer, Data Processor | gpt-6-luna | medium, hassas ayıklamada high |
| Researcher, Planner | gpt-6.2-sol | medium |
| Backend | gpt-6.2-sol | medium veya high |
| Frontend, Test Engineer | gpt-6.2-sol | medium |
| Documentation | gpt-6.2-sol | low veya medium |
| Debugger, Reviewer | gpt-6.2-sol | high |
| Critical Architect | gpt-6.3-astra | medium veya high |
| Complex Optimizer, Critical Reviewer | gpt-6.3-astra | high |
| UI/UX Designer | gpt-6.3-astra | medium |

Luna medium yerel katalog varsayılanı. Tüm görevler için resmî optimum kabul etme. Zor ve pahalı tekrar bekleniyorsa doğrudan daha güçlü adayı seç. Ana model Astra ise ikinci Astra yalnız bağımsız görüş veya ayrı zor problem değer katıyorsa. Low açık işler, medium standart, high hassas işler. Xhigh ve max ek gerekçe ister. Ultra ve persistent açık kullanıcı seçimi gerektirir.

## İş bölümü

- Boyutu bağımsızlık ve risk belirler. Dosya veya token eşiği yok. Basit CSS ve yerel tek dosya hatası doğrudan çözülebilir. Modül düzenlemesinde iki yolu tart.
- Yeni süreçte başlangıç girdisi, brifing, çift araştırma, koordinasyon, bekleme, entegrasyon, test ve tekrar yükü var. Merkezde mevcut bağlam her ek çağrıya taşınabilir. Terminal çıktıları, çoklu alan bilgisi ve ana modelde rutin kod üretimi büyür. Kendi işini sınama riski artar, paralellik ve erken devir fırsatı kaybolur. Doğrulanmış teslim başına toplam kaynak, süre ve kaliteyi karşılaştır. Katsayı uydurma.
- Büyük bağımsız refactoring dahil rutin paketleri önce Sol'a yönlendir. Mekanik işte önce deterministik araç, gerekirse Luna. Sıkı bağımlılık, uygulamadan ayrılamayan kritik karar, yüksek koordinasyon maliyeti, erişim engeli veya küçük entegrasyon düzeltmesi yerel yürütmeyi destekler. Sabit ekip kurma, yakın işleri birleştir.
- API sözleşmesi sabitse backend (servis ve API) ile frontend (sayfa, stil, responsive kontrol) paralel ilerleyebilir. Şema belirsizse önce şemayı doğrula, sonra tüketiciyi başlat. Her sahip alanını araştırır, uygular ve hedefli sınar. Conductor araştırmayı önceden yapmaz.
- Hesaplama, veri dönüşümü, kalıcılık ve kritik kurallarda bağımsız test geliştirmeyi önce değerlendir. Test sahibi ayrı dosyalarda gereksinimden beklenen sonucu çıkarır, sınır ve hata örnekleriyle uygulama varsayımını sınar.

## Kısa brifing

Hedef, ilgili yollar, sahip olunan ve yasak dosyalar, ortak sözleşme, bağımlılık ve kabul kanıtını belirt. Sözleşme veya yetki belirsizse durup Conductor'a dön. Konuşmayı, proje geçmişini ve tüm skill metnini aktarma. Ortak son cümle örneği “Başka ajan, indeks yazımı ve özel veri yok. Blokajda sebebi bildir. Kanıt ve kalan riski beş satırda dön.”

- Luna — Verilen CSV'de id alanını say. Çıktı JSON {unique, missing}. Boş kimliği ayrı tut. İlk on satırı elle kontrol et. Şema değişmişse dur.
- Sol — Yalnız Tests/test_observer.py. 1. Bellek içi SQLite kur. 2. Aynı UUID için JSONL 1200 ve Fleet 1500 ekle. 3. Genel ve görev filtresinde 1200 bekle. Üretim dosyasına dokunma. Komut ve sonucu dön.
- Astra — İki kaynaklı sayaçta devam oturumu kabulünü değerlendir. Öncelik aynı işin iki kez sayılmaması. Ham kayıt taşıma. Karşı örnek, doğrulama yöntemi ve kalan belirsizliği ver.

## Doğrulama sahipliği

Worker kendi hedef testini, Conductor entegrasyon ve nihai kabulü üstlenir. Worker tesliminde komut, kapsam, test edilen sürüm veya fark, ortam ve sonucu eşleştir. Aynı kanıt geçerliyse sırf teslim alındı diye tekrar çalıştırma. Değişen kod, bağımlılık veya ortam, eksik kanıt, düzeltme, bağımsız doğrulama ve birleşik regresyon gerektiğinde yeniden çalıştır.
