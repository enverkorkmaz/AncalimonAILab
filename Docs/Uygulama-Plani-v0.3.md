> Tarihsel belge. Panel yürütme akışı kaldırıldı. Güncel [gözlem sözleşmesi ve kabul kaydı](Gozlem-v1.1.md) geçerlidir.

# Ancalimon AI Lab v0.3 · LAB-301–305 uygulama planı

22 Aralık 2026 · İnceleme tabanı `e072b0d` · [Onaylı kapsam](ROADMAP.md) · [v0.2 teslimi](Teslim-v0.2.md)

**Durum** — P0 kapsamı onaylandı. Uygulama henüz başlamadı. Aşağıdaki iş bölümü, veri modeli ve test senaryoları teknik öneridir. Uygulama adımları kodlama onayından sonra başlar.

**Sürüm sonucu** — Kesintiden sonra hangi işin bittiği, hangi ajanın çalıştığı, hangi kanıtın saklandığı ve Brain’e neyin kaydedildiği birbirinden bağımsız doğrulanabilmeli. Beş P0 işinin tamamı sürüm koşuludur.

## 1. Sınırlar ve uygulama sırası

Tek FastAPI sunucusu, tek SSE bağlantısı, mevcut SQLite yolu ve Windows girişleri korunur. Conductor karar verir, Fleet uygular, Telemetry ölçer. Özel kasa dışarıda kalır. Manuel birleştirme varsayılanı, beş dosyalık Fleet izin listesi ve OkxWaveLab’in salt okunur kapsamı değişmez.

| Sıra | Çalışma ve bağımlılık | Bir sonraki adım için kanıt |
|---|---|---|
| 0 | Başlangıç ölçümü ve geri dönüş provası | Tekrarlanabilir test tabanı, açılabilen izole yedek, örnek API yanıtları |
| 1 | LAB-301. Önce API sözleşmeleri, sonra depolama ve süreç sorumlulukları | İçe aktarmada yan etki yok. Mevcut istemciler ve testler çalışıyor |
| 2A | LAB-302. LAB-301’in görev deposu ve süreç kayıtlarını kullanır | Kesinti matrisi geçer. Aynı iş ikinci kez başlamaz |
| 2B | LAB-304. LAB-301’in yayın deposunu kullanır. İzole kasa testleri 2A ile paralel yürüyebilir | Yayın tekrarları tek not ve tek doğrulanmış makbuz üretir. Açılış sırası 2A ile birlikte sınanır |
| 3A | LAB-303. LAB-302 ile kesinleşen görev, deneme ve oturum kimliklerini kullanır | Oturum kaynağı, model ve kabul kanıtları birbirinden ayrılır |
| 3B | LAB-305. Olay deposu tasarımı 1’den sonra başlayabilir. Toplamlar için 3A, Git kanıtı için 2B gerekir | Sınır üstü geçmiş, sayfalama ve tekil tüketim birlikte doğrulanır |
| 4 | Birleşik regresyon, yükseltme ve geri dönüş | Beş işin kabul kanıtları ve açık sınırlamalar teslim raporunda |

Kritik sıra LAB-301 → LAB-302 → LAB-303 → LAB-305’tir. LAB-304’ün yayın kurtarması ve Git kanıtı doğrulanmadan LAB-305 kapanmaz. Ortak SQLite şeması, sunucu girişi ve API sözleşmelerini tek entegrasyon sorumlusu değiştirir. Paralel çalışmalar ayrık dosyalarla sınırlanır.

LAB-306–307 hedef, LAB-308–310 kapasiteye bağlı kalır. Bu planda yeni görev planlayıcı, Git onay arayüzü, harici proje yazma, otomatik kota yönetimi veya otomatik push yoktur.

## 2. Başlangıç ve veri güvenliği

1. Uygulama başlarken gerçek HEAD, çalışma ağacı, ortam sürümleri ve yürürlükteki kararları yeniden kontrol et. Kullanıcı değişikliklerini ayrı tut.
2. [v0.2 kayıtlarında](Teslim-v0.2.md) geçen 55 backend ve 5 skill testini başlangıç referansı olarak kullan. Güncel sonucu ayrıca ölç. Başlangıçta başarısız olan kontrolleri yeni hatalardan ayır.
3. SQLite’ın tutarlı yerel yedeğini çıkar. Yedek üzerinde bütünlük, tablo sayıları, eski kimlikler, örnek görev ve makbuz bağlantılarını doğrula. Yedeği ve test günlüklerini Git’e ekleme. Otomatik yayın ve gerçek CLI çalıştırması kapalı test ortamı kullan.
4. Yeni şema değişikliklerini sürümlü ve tekrar çalıştırılabilir yap. Önce ek tablolar ve indeksler, ardından eski kayıtları okuyabilen geçiş katmanı, en son yeni okuma yolu. Mevcut kayıtları ilk sürümde silme. Yarım geçişi ikinci çalıştırmada güvenle tamamla.
5. Görev kimliği, ajan rolü, yürütme denemesi ve Codex UUID’si ayrı alanlar olsun. Aynı UUID ile resume yeni bir deneme olabilir. Bu durum tüketimin iki kez sayılmasına yol açmamalı.

## 3. LAB-301 · Backend sorumluluklarını ayır

**Bulgu.** [server.py](../server.py) modül yüklenirken veritabanını açıyor, tabloları hazırlıyor ve son 20 görev üzerinde durum değiştiriyor. Genel değişkenler çalışan iş, süreç, yayın ve SSE durumunu paylaşıyor. Bazı testler gerçek SQLite’a erişmemek için içe aktarma sırasında bağlantıyı taklit ediyor.

**İş paketleri**

1. Mevcut HTTP alanlarını, hata kodlarını, X-Fleet ve yerel kaynak denetimlerini örneklerle sabitle. Özellikle mode verilmeden yapılan eski Fleet çağrısı, hazır plan, Direct ve Orchestra ayrı vakalardır.
2. Uygulama oluşturmayı ve açılış/kapanış işlemlerini ayır. Bağlantı, süreç kayıtları ve yayın kuyruğunu uygulama örneğine bağla. Testte geçici veritabanı ve sahte yürütücü verilebilsin.
3. Görev, olay ve yayın işlemlerini depolama katmanına al. API yalnız istek doğrulama ve yanıt dönüşümünü, Fleet süreç başlatma, durdurma, kuyruk ve worktree sahipliğini yönetsin. Mevcut [başlatıcı](https://github.com/enverkorkmaz/AncalimonAILab/blob/19671c726515c61e542387023f4a4fdd27dbeb47/Lab/Backend/launcher.py) ve [Git denetleyicisi](https://github.com/enverkorkmaz/AncalimonAILab/blob/19671c726515c61e542387023f4a4fdd27dbeb47/Lab/Backend/Fleet/integration.py) tekrar kullanılmalı.
4. SSE görüntüsünü oluşturma işini kalıcı kayıt yazımından ayır. Açılışta kurtarma için tek çağrı noktası bırak. Bu aşamada mevcut durum anlamlarını değiştirme.

**Kabul** — Sunucuyu içe aktarmak dosya oluşturmaz, kayıt değiştirmez ve süreç başlatmaz. İki test uygulaması birbirinin işlerini görmez. Eski istemci, `server.py`, `telemetry.py`, `Baslat.cmd` ve skill keşfi çalışır. Yetkisiz istekler reddedilir. Gezinmede tek SSE korunur. Kapanışta sahip olunan işler ve bağlantılar kontrollü kapanır.

## 4. LAB-302 · Kesinti ve görev kurtarma

**Bulgu.** [Sunucu](../server.py) açılırken belleğe alınan görevlerden çalışanları hata olarak sonlandırıyor. Süreç nesneleri bellekte. Mevcut resume denetimleri yazma oturumlarını dışlıyor ve gerçek model ile eforu kontrol ediyor. Bu denetimler korunmalı.

1. Süreci başlatmadan önce deneme kimliği, çalışma alanı, izin, beklenen model ve aşamayı kaydet. Süreç başladıktan sonra sahiplik bilgisi ve oluştuğunda UUID ekle. Git işlerinde taban, dal, worktree, aday SHA ve test kanıtını her aşamada sakla.
2. Açılışta yalnız son 20 görev yerine tüm kapanmamış denemeleri sorgula. Yeni iş ve Brain yayınından önce uzlaştır. Durum, gerekçe ve kanıt kaynağını kaydet. İkinci açılış aynı sonucu üretmeli.
3. Eşzamanlı başlatma ve resume taleplerini tek bir görev rezervasyonuyla denetle. Aynı talebin tekrarını yeni kullanıcı görevinden ayır. Metni aynı olan iki bağımsız görevi birleştirme.
4. Fleet detayında son doğrulanmış aşamayı, kesinti nedenini ve güvenli işlemleri göster. API ve arayüz aynı uygunluk kuralını kullansın. Eski istemciler için durum alanını koruyup kurtarma bilgisini ek alanlarda taşı.

| Gözlenen durum | Beklenen davranış |
|---|---|
| Başlatma kaydı var, süreç veya UUID kanıtı eksik | Belirsiz olarak işaretle. Otomatik tekrar yok |
| PID yeniden kullanılmış veya sahiplik belirsiz | Süreci durdurma ya da sahiplenme. Çakışan yazmayı engelle |
| Salt okunur ajan çıkmış, UUID ve çalışma sınırları doğrulanmış | Yalnız uygun son kayıt için kullanıcı kontrollü resume sun |
| CLI turu bitmiş, Conductor kabulü eksik | Turun bittiğini göster. Kabul üretme |
| Worktree hazırlanmış veya aday test edilmiş, birleşim belirsiz | Dalı koru, Git geçmişi ve SHA ile karşılaştır. Otomatik merge ve temizlik yok |
| Birleşim olmuş, son SQLite yazımı eksik | Yalnız kesin Git ve test kanıtıyla durumu düzelt. Birleşimi tekrarlama |

**Kabul** — Her satırı izole ortamda iki ardışık yeniden başlatmayla sına. Ayrıca 21. sıradaki açık görevi, eşzamanlı iki resume isteğini ve Windows’ta sahip olunan alt süreç ağacını dene. Tek bir yürütme hakkı, sıfır yetkisiz sonlandırma ve sıfır kendiliğinden birleşim beklenir. Kanıtı eksik iş başarısız veya başarılı gibi gösterilmez.

## 5. LAB-303 · Orchestra ve oturum kanıtları

**Bulgu.** [Workspaces.tsx](../Lab/Frontend/Workspaces.tsx) içindeki `isExplicitSession` proje adına dayanarak Orchestra sınıflandırması yapabiliyor. [Collector](../Lab/Backend/Telemetry/collector.py) kayıtlı UUID’leri, açık çocuk bağlantılarını ve çalışma zamanı bilgilerini zaten işliyor.

1. Başlatma kaynağını, Fleet yönetimini, Orchestra kullanım kanıtını ve model doğrulamasını ayrı tut. Bir oturum hem Fleet tarafından yönetilebilir hem Orchestra tarafından başlatılabilir. Kullanıcı etiketi yalnız açıklama olarak saklanır.
2. Lab başlatıcısında istenen mod ve skill yolunu kaydet. Skill çağrısının gerçekleştiğini kanıtlamak için aynı UUID’ye bağlı açık yürütme kanıtı ara. İstek, dosyanın varlığı ya da tek başına model eşleşmesi yeterli sayılmaz.
3. Terminal için kurulu CLI’nin izinli hook ve JSONL alanlarını izole örneklerle incele. Güvenilir işaret yoksa kayıtlı CLI olarak göster. Açık `--session` ve `--child` yolunu koru. Kayıtsız kişisel oturumları topluca tarama.
4. Çelişen üst oturum bağlantılarını, döngüleri, eksik çocukları ve devam turlarını ayrı ele al. Model ve efor için `turn_context`, sonuç için açık kabul kaydı kullan. Telemetry’ye ham istem veya özel muhakeme taşınmaz.

**Kabul** — Yalnız proje adı Orchestra olan CLI, doğrulanmış Orchestra sayılmaz. Gerçek tekli görev, ekip ve aynı Conductor UUID’siyle devam, manuel Fleet, eksik JSONL ve çelişen parent örnekleri ayrı sınanır. Oturum kaynağı ve doğrulama durumu Overview, Orchestra ve Telemetry’de tutarlıdır. Tekli süreç başarısı bağımsız kabul olarak görünmez.

## 6. LAB-304 · Brain erişimi ve doğrulanmış yayın

**Bulgu.** [Launcher](https://github.com/enverkorkmaz/AncalimonAILab/blob/19671c726515c61e542387023f4a4fdd27dbeb47/Lab/Backend/launcher.py) okuma tercihini isteme ekliyor. [Brain köprüsü](https://github.com/enverkorkmaz/AncalimonAILab/blob/19671c726515c61e542387023f4a4fdd27dbeb47/Lab/Backend/Brain/memory.py) oturum, SHA ve receipt denetimleri yapıyor. Kullanıcı özeti yolu sahte köprüyle sınandı. Eski Fleet katkı incelemesi Git farkının ilk 4.800 karakterini kayıtlı olayla karşılaştırıyor. 16.000 karakterlik otomatik inceleme sınırı ayrı bir koruma.

1. Okuma tercihi, otomatik context sağlayıcıları, kullanıcı onayı ve köprü yazma yetkisini ayrı incele. Windows’ta izinli ve kapalı senaryoları yalnız sentetik bir işaret içeren test kasasında dene. Teknik engel kanıtlanmazsa UI’da bunun bir ajan talimatı olduğunu açıkça belirt.
2. Gerçek Brain CLI için geçici kasa, ayrı durum dizini ve test oturumunu doğrula. Hedefin özel kasaya veya onun dizin bağlantılarına çözümlenmesi halinde testi yazmadan durdur. Test kurulumu eksikse sahte köprü sonucu tek başına kabul sağlamaz.
3. Mevcut iki yolu koru. Kullanıcı özetinde açık onay ve doğrulanmış sonuç, kod katkısında ayrıca test ve birleşim kanıtı ara. Eski Fleet otomatik incelemesinin koşullarını genişletme. Ham görev metnini veya tam raporu not olarak gönderme.
4. Kalıcı yayın kimliğini ilk dış işlemden önce sakla. Not oluşturma, SHA ile geri okuma ve makbuz adımlarını ayrı kaydet. Kesintide önceki adımı doğrula. Aynı anahtarla farklı içerik, yanlış oturum veya değişmiş not varsa üzerine yazma. LAB-302 belirsiz görevleri çözüme kavuşturmadan yayını sürdürme.
5. LAB-305 ile ortak Git kanıtı sözleşmesini tanımla. Yeni kayıtta taban, ilgili commit, fiziksel yol ve tutarlı biçimde üretilen diff özeti kullanılsın. Eski olay kanıtı için mevcut doğrulamayı koru. Maskeleme, eksik kanıt ve otomatik inceleme boyut sınırı güvenlik kontrollerini atlamasın.

**Kabul** — İzole gerçek kasada bir araştırma ve bir test edilmiş kod katkısı için ayrı ayrı tek not, tek geçerli makbuz ve eşleşen içerik doğrulanır. Not yazıldıktan hemen sonra, geri okumadan sonra ve receipt yanıtı kaybolduğunda işlemi tekrarla. Yeni kopya oluşmaz. Yanlış oturum, bozuk SHA, eksik onay, başarısız test veya doğrulanmamış makbuz başarı üretmez. Özel kasa ve ayarlara test yazımı yapılmaz.

## 7. LAB-305 · Kalıcı geçmiş ve tüketim

**Bulgu.** [Sunucu](../server.py) olayları görev JSON’una yazmadan önce 500’le sınırlıyor. [Telemetry sorgusu](../Lab/Backend/Telemetry/collector.py) son 100 Fleet kaydını seçtikten sonra filtreliyor. [Git entegrasyonu](https://github.com/enverkorkmaz/AncalimonAILab/blob/19671c726515c61e542387023f4a4fdd27dbeb47/Lab/Backend/Fleet/integration.py) önizlemeye 4.800 karakter gönderiyor. Bu sınırlar farklı amaçlara hizmet ediyor.

| Alan | Uygulama önerisi | Sınır testi ve beklenen sonuç |
|---|---|---|
| Canlı görüntü | SSE son 20 görevi taşıyabilir. Geçmiş ayrı ve sayfalı okunur | 19, 20 ve 21 görevde eski görevin doğrudan URL’si açılır. Gezinme ikinci SSE açmaz |
| Olaylar | Maskelenmiş olayları görev ve artan sıra numarasıyla kalıcı yaz. Görev durumu ile olay aynı işlemde güncellensin. Canlı tampon 500 kalabilir | 499, 500, 501 ve 10.000 olayda eski ve yeni olaylar sıralı okunur. Aynı zaman damgası kayıt kaybettirmez |
| Telemetry | Görev, proje, ajan ve tarih filtrelerini sayfa sınırından önce uygula. Aynı ölçümün sayfalar arası sahipliğini belirle | 99, 100 ve 101 görevde en eski kayıt bulunur. Sayfa boyutu değişince toplam değişmez |
| Git farkı | Önizleme kısa kalır. Tam farkı doğrulanmış Git nesnelerinden yetkili yerel istekte üret. Kararsız nesneler için saklama politikasını belirle | 4.799, 4.800 ve 4.801 karakterde son satır doğrulanır. Kayıp nesne açıkça belirtilir. 16.001 karakterlik fark otomatik Brain incelemesine alınmaz |
| Tokenlar | UUID başına en güncel doğrulanmış mutlak sayacı seç. Kaynakları toplama. Gerçek, türetilmiş ve eksik değerleri ayır | Aynı UUID, JSONL ve Fleet’te ve iki sayfada yer alsa bile bir kez sayılır. Önbellek ve reasoning ikinci kez eklenmez |

**Uygulama sırası**

1. Eski JSON içindeki mevcut olayları sıra bilgisiyle okuyacak uyumluluk katmanını hazırla. Taşıma tekrarlandığında aynı olay çoğalmasın. Daha önce atılmış olayları geri kazanılmış gibi gösterme. Eski kaydın tamlığı kanıtlanamıyorsa bunu belirt.
2. Yeni olayları kalıcı yazmaya geçir. Canlı görüntü, geçmiş ve tekrar oynatmanın aynı sıra numaralarını kullanmasını sağla. İstemci sayfaları gezerken eklenen olaylar için sabit bir üst sınır kullan. Yeni kayıtlar yenilemeyle görünür.
3. Mevcut parametresiz istemcileri koru. [Fleet](https://github.com/enverkorkmaz/AncalimonAILab/blob/19671c726515c61e542387023f4a4fdd27dbeb47/Lab/Frontend/Fleet.tsx), [ana kabuk](../Lab/Frontend/main.tsx), [Telemetry](../Lab/Frontend/Telemetry.tsx) ve [Orchestra](../Lab/Frontend/Workspaces.tsx) tüketicilerini aşamalı geçir. Kullanıcıya tüm geçmiş toplamıyla filtrelenmiş sayfa toplamını ayırt ettir.
4. Tam diff isteği yalnız kayıtlı görev ve ajan kimliğinden çözülsün. İstemciden serbest Git referansı veya dosya yolu alma. Gizli bilgi maskelemesini koru. Özel içeriği SSE’ye, Telemetry’ye veya rapora taşımadan yerel erişimi doğrula.
5. Sentetik yükte veritabanı büyümesi, yazma süresi, sayfa gecikmesi ve SSE boyutunu başlangıçla karşılaştır. Kullanıcı kararı olmadan eski kayıtları otomatik silme.

**Kabul** — Yukarıdaki sınır testleri ve tekrar oynatma geçer. Örnek bir UUID için önce 1.200, sonra 1.500 toplam token görülürse son değer 1.500’dür. İkinci bir UUID’nin 300 tokenı ile grup 1.800 olur. Bilinmeyen toplam sıfıra çevrilmez. Aynı sonuç yeniden başlatma, tekrar eşitleme ve farklı sayfa boyutlarında korunur.

## 8. Teknik riskler ve geri dönüş

| Risk | Düzey | Önlem ve durma koşulu |
|---|---|---|
| Yanlış süreci durdurma veya aynı işi iki kez yürütme | Kritik | PID tek başına yeterli sayılmaz. Sahiplik ve çıkış durumu belirsizken otomatik işlem yapılmaz |
| Yanlış kasaya yazma veya yanıltıcı erişim garantisi | Kritik | İzole hedef doğrulaması, sentetik veri ve kapalı erişim testi. Özel kasaya yönelen test durur |
| Kesinti sırasında SQLite ile Git veya Brain’in farklı aşamalarda kalması | Yüksek | Dış işlem öncesi niyet kaydı, sonrasında bağımsız doğrulama. Çelişkide insan incelemesi |
| Geçmiş taşımasında kayıp, çift sayım veya kilitlenme | Yüksek | Kopyada geçiş provası, tek yazma sorumlusu, sıra ve kimlik karşılaştırması. Fark bulunursa yeni okuma yolunu açma |
| CLI olay biçiminin değişmesi | Yüksek | Bozuk, kısmi ve eski JSONL örnekleriyle test. Kanıt eksikse bilinmiyor durumunu koru |
| Uzun geçmişte disk ve arayüz yükü | Orta | Sınırlı canlı tampon, sayfalama, istek üzerine diff ve ölçülmüş yük sonuçları |

Her doğrulanmış aşama için ayrı yerel checkpoint, değişen dosyalar ve test çıktısı kaydedilir. Şema geçişi geri dönüşü ayrıca sınanır. Hata halinde yeni yazımlar durdurulur, son durumun ayrı kopyası alınır ve önceki sürüm izole bir çalışma ağacında uyumlu veri kopyasıyla açılır. Canlı veritabanının üstüne eski yedek yazılmaz. Yedekten sonraki kayıtlar uzlaştırılmadan canlı sürüm geri alınmaz.

## 9. Bağımsız kabul ve teslim

| Kontrol | Mevcut dayanak | Yeni kanıt |
|---|---|---|
| LAB-301 | [Routing](https://github.com/enverkorkmaz/AncalimonAILab/blob/19671c726515c61e542387023f4a4fdd27dbeb47/Tests/test_routing.py), [launcher](https://github.com/enverkorkmaz/AncalimonAILab/blob/19671c726515c61e542387023f4a4fdd27dbeb47/Tests/test_launcher.py) | İçe aktarma, iki uygulama örneği, eski API ve tek SSE |
| LAB-302 | [Fleet](https://github.com/enverkorkmaz/AncalimonAILab/blob/19671c726515c61e542387023f4a4fdd27dbeb47/Tests/test_fleet.py), [Git](https://github.com/enverkorkmaz/AncalimonAILab/blob/19671c726515c61e542387023f4a4fdd27dbeb47/Tests/test_integration.py) | Kesinti matrisi, gerçek Windows alt süreci ve geçici Git deposu |
| LAB-303 | [Telemetry](../Tests/test_telemetry.py), [Orchestra](Orchestra/Telemetry.md) | Yanlış proje etiketi, UUID ilişkileri, model uyuşmazlığı, kontrollü CLI oturumu |
| LAB-304 | [Yayın](https://github.com/enverkorkmaz/AncalimonAILab/blob/19671c726515c61e542387023f4a4fdd27dbeb47/Tests/test_memory.py), [onay](https://github.com/enverkorkmaz/AncalimonAILab/blob/19671c726515c61e542387023f4a4fdd27dbeb47/Tests/test_confirmation.py), [Explorer](../Tests/test_brain_view.py) | İzole gerçek kasa, kesinti ve makbuz tekrarı |
| LAB-305 | [Edge smoke](../Tests/smoke.cjs), Fleet ve Telemetry testleri | Sınır tablosu, sayfalar arası toplam, tekrar oynatma, uzun diff ve eski kayıt uyumluluğu |

Son kontrolde fiziksel ana kökte `npm run build`, `py -3.12 -m unittest discover`, `py -3.12 -m unittest discover -s Skills/ancalimon-orchestra/scripts` ve `node Tests/smoke.cjs` çalıştırılır. Windows’ta boşluk ve Türkçe karakter içeren yol, 390 ve 1440 piksel, açık ve koyu tema, doğrudan bağlantı, yenileme, durdurma ve desteklenen resume ayrıca kontrol edilir.

Teslimde her P0 işi için commit, test girdisi, beklenen ve gerçek sonuç, sınırlama ve geri dönüş kanıtı `Docs/Teslim-v0.3.md` içinde belirtilir. Sahte testlerin kapsamı gerçek CLI ve kasa denemelerinden ayrılır. Doğrulanmamış zorunlu madde açık kalır. P1 ve P2’nin ertelenmesi P0 kabulünü engellemez.
