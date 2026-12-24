# Orchestra v1.1 / v1.2 mikro A/B

İlk koşu 24 Aralık 2026 tarihinde tamamlandı. [Sonuçlar ve ölçüm sınırları](Mikro-AB-Sonuclar.md) ayrı tutuluyor. Aşağıdaki protokol ve boş tablo yeni koşularda kullanılabilir.

## 1. Sabit görev ve kabul

Aşağıdaki ortak prompt iki kola karakter karakter aynı verilir. Dağılım, sıralama, doğrudan çalışma veya bağımsız `codex exec` seçimi Conductor'a aittir. Model/efor kuralları ortaktır. Backend, arayüz ve test sahipleri aşağıdaki sözleşmeyle birbirinin uygulamasını beklemeden ilerleyebilir.

> $ancalimon-orchestra
>
> Context Economy ekranına sentetik token bütçesinin önizlemesini ekle. Yalnız aşağıdaki dört dosyada çalış. Yeni bağımlılık, framework, servis, kalıcı veri, gerçek kota veya Brain erişimi gerekmez.
>
> - `Lab/Backend/Telemetry/budget.py`: saf `preview(limit, used)` hesabı. Her iki girdi tam sayı, `limit` 1–1.000.000, `used` 0–1.000.000 (sınırlar dahil). Geçersiz girdide `ValueError`. Sonuç nesnesi `remaining = max(limit-used, 0)`, `over = max(used-limit, 0)`, `status = "available" | "exhausted" | "exceeded"` (sırasıyla used < limit, == limit, > limit). Boolean geçersizdir.
> - `Lab/Backend/api.py`: `GET /telemetry/budget-preview?limit=100&used=25`, aynı sonuç nesnesi. Geçersiz veya eksik sorgu 422. Mevcut host/origin ve X-Fleet kontrolleri korunur. Hesap salt okunur, SQLite gerektirmez.
> - `Lab/Frontend/Economy.tsx`: Context Economy'de boş oturumda da erişilebilen, varsayılan 100 ve 25 değerli etiketli iki girdi ve Hesapla düğmesi. Mevcut `read` ve `token` ile GET çağır. Kalan ve aşım sayılarını, üç durumu Türkçe göster. Geçersiz giriş veya istek hatasında anlaşılır hata göster ve eski sonucu temizle. Beklemede düğmeyi devre dışı bırak. Mevcut ekran davranışını koru.
> - `Tests/test_budget.py`: unittest ile saf fonksiyon ve API için sözleşmeden türetilmiş bağımsız testler. Geçici/test durumu ve süreç içi HTTP kullan. Canlı kasa, DB veya sunucu kullanma.
>
> Kabul örnekleri (limit, used → remaining, over, status): (100,25 → 75,0,available), (1,0 → 1,0,available), (100,100 → 0,0,exhausted), (100,101 → 0,1,exceeded), (1,1000000 → 0,999999,exceeded), (1000000,1000000 → 0,0,exhausted). Limit 0/-1/1000001, used -1/1000001, kesir, metin ve eksik parametre reddedilir. Saf fonksiyon True ve False değerlerini de reddeder. API geçerli istekte anahtar yoksa 403, yanlış Origin 403, POST 405. Arayüzde 100/101 → kalan 0, aşım 1, “Aşıldı”; ardından -1 veya başarısız HTTP isteği → hata ve eski sayıların kaybolması. Klavyeyle kullanılabilir olmalı.
>
> Kapsamı ve kabulü raporla. `py -3.12 -m unittest Tests.test_budget`, `py -3.12 -m unittest discover`, `npm run build`, `node Tests/smoke.cjs`, `node Tests/economy-smoke.cjs` ve hedef UI örneklerini doğrula. Mevcut test/araçları kullan. Commit, push, Brain yazımı ve yayın yapma.

## 2. İzolasyon ve adalet

1. Onaydan sonra iki temiz detached worktree oluştur (`git worktree add --detach <A-dizini> 26caf9262311547a7ed2f74d05f1284b20e836d9`, B için aynı SHA). Her iki ağaçta HEAD ve temizliği doğrula. B'nin sonraki v1.2 checkpoint'inden yalnız Orchestra skill paketi alınır; ürün kodu ve test tabanı aynı SHA'da kalır. B için v1.2 teslim SHA’sından `git archive <sha> Skills/ancalimon-orchestra` çıktısını ayrı boş dizine aç ve izole profilde bu dizini kullan. B’de tabandaki eski skill’in keşfini ve mutlak ortak yollara yönelmeyi engelle. A için tabandaki skill Git ağaç kimliği `86642849f25207d5975a6d6835db3f4382c1d746`. A'nın v1.1 paketinin kaynağı ve B'nin kesin checkpoint SHA'sı ile dosya hash manifestlerini koşudan önce sabitle. Paketlerin sürümünü doğrulayamazsan dur.
2. Windows'ta önce [mevcut kurulumu doğrula](../../Skills/ancalimon-orchestra/references/operasyon.md#windows-kurulumu). Tüm kollar ve kör incelemeler aynı kurulu CODEX_HOME ile çalışır. Eski deneylerin ayrı kullanıcı dizinlerini veya başlatma betiklerini tekrar kullanma. Her kol için yeni Conductor UUID'si ve ayrı erişim profili kullan. Ortak dizin nedeniyle diğer oturumların kayıtları, bellekleri veya skill sürümleri görünüyorsa koşuyu başlatma. Ayrı çalışma ağacı ve UUID tek başına yeterli değildir. Her ortamda yalnız o kola ait `ancalimon-orchestra` keşfedilebilir olsun; ortak kurulu skill veya ortak symlink'i değiştirme. Aynı CLI/harness, AGENTS, araçlar, izinler, model/efor kataloğu, bağımlılık sürümleri ve telemetry kodu. Conductor iki kolda gpt-6.3-astra medium, standart hizmet ve aynı workspace-write izinleriyle çalışır. Worker seçimleri serbesttir. Seçimleri gerçek `turn_context` ile doğrula. A ve B için aynı bağımlılık ve çalışma izinlerini önceden sına. Kör değerlendirmede iki kol için de ayrı gpt-6.2-sol high read-only oturumları kullan. Ayrık iş dağılımı serbesttir.
3. Keşif kanıtı (listelenen skill adı, çözülmüş yol, sürüm ve hash) ve yükleme kanıtı (oturumun gerçekten yüklediği SKILL.md ve kullanılan referansların yol/hash eşleşmesi) sakla. Sadece dosyanın bulunması veya `--orchestra` beyanı yeterli değildir. Worker'ların kullanımını da aynı şekilde doğrula; doğrudan görev alan worker için yüklenmedi kaydı yeterlidir. Kanıt eksikliği karşılaştırmayı geçersiz kılar.
4. Aynı önceden hazırlanmış, izinli ve salt okunur Brain snapshot'ı iki kola ayrı kopyala; içerik hash'i eşit olsun. Her iki ortamda ortak AGENTS başlangıç okumasını aynı dondurulmuş note-read JSON ile karşıla. Ortak tabandaki mutlak yolları her iki izole ortamda kendi salt okunur kaynaklarına eşle. Proje içindeki Skills dizinini de ilgili profil paketiyle eşle ve değerlendirme diff’inden çıkar. Ek okuma isteğe bağlı, yazım yok. Canlı kasa, diğer kolun ağacı, logları, hafızası, özetleri, diff'i ve sonuçları erişilemez olmalı. Worktree tek başına izin sınırı sağlamaz. Ayrı oturum/worker kimlikleri ve çalışma dizini kullan. Dış araştırma kapalı, varsa ortak sabit kaynak paketi tarih ve hash ile sağlanır. İzolasyon sağlanamıyorsa dur.
5. Ortak bağımlılıkları aynı sabit yerel paketlerden önceden hazırla. İki tabanda aynı başlangıç kontrolleri ve bağımsız kabul senaryolarını dondur. Mevcut ortak çalışma ağacına ve canlı SQLite'a dokunma. İzole ölçüm DB'si kullan, mevcut DB kullanılacaksa önceden backup al. Hazırlık/keşif için model çağrısı varsa ilgili kolun tüketimine dahil et.
6. Koşu sırasını önceden kura ile seç, art arda ve aynı hesap/servis sınıfında koş. Aynı 5 saatlik ve haftalık kota koşulu, aynı boş oturum başlangıcı, aynı zaman/tekrar sınırı. Kontrollü cache temizleme mümkünse ikisine eşit uygula; aksi halde sıcaklık farkını ve hit oranını kaydet. Cache ısıtma veya ek görev tüketimi saklanmaz. Kota reseti sınırına yaklaşınca başlatma. İki pencerenin başlangıç/bitiş ölçümü, reset zamanı ve freshness kaydını al. Reset, eşzamanlı hesap tüketimi, stale veya eksik gözlem varsa kota farkı bilinmiyor; eşitsiz kesinti olursa çifti geçersiz olarak sakla. Sonraki onaylı tekrarda ters sıra uygula.

## 3. Ölçüm ve kör değerlendirme

- İlk istemden Conductor'ın son doğrulama/kararına kadar duvar süresi tut. Bütün worker UUID'lerini köke kaydet (`telemetry.py --session <kök> --project <kol>` ve her worker için `--child <UUID>`, `--detail` ile kanıt). Son kümülatif sayaç UUID başına bir kez alınır; resume ve retry dahil. Total = input + output, uncached = input − cached, reasoning output içindedir. Uncached + output ayrı göstergedir, kota tahmini değildir. Model/efor ve Conductor/worker toplamlarını da ayrı ver. Eksik ölçüm `?`, doğrulanmış yokluk 0.
- Context Economy (`/telemetry/economy`, kök UUID filtresi) ile tekilleştirilmiş çağrı serisini ve rol/model gruplarını al. İlk, son, max, aritmetik ortalama ve son/ilk girdi oranını Conductor ve her worker için ayrı hesapla. Compaction olaylarını tekilleştir. Economy çağrı toplamları ile Telemetry mutlak toplamını uzlaştır, farklı üretici sayaçlarını toplama. Açıklanamayan farkı ve kapsamı bildir.
- İzinli oturum kayıtlarından yalnız sayısal/özet kanıt çıkar. Brain çıktı karakteri (araçtan görülen toplam), aynı dosya/aralık tekrar okumaları, terminal çıktı karakteri, >8.000 karakterli terminal çıktısı adedi ve en büyük çıktı, model ve araç çağrısı adedi, truncation kaydedilir. Economy'nin `efficiency` okuma kapsaması dar ve worktree cwd'si nedeniyle eksik olabilir. Yerel kayıt üzerinden doğrulanabilenlerle tamamla; kanıt yoksa `?`. Ham içerik taşınmaz.
- İş paketlerini sorumluluk, sahip ve gerekçeyle teslim ve süreç izlerinden çıkar. Brifing paketi = her görev brifingi/bağlam paketi; adet ve karakteri. Devir = her rapor/özet teslimi, adet ve karakteri. Tutulan araştırma = teslimden sonraki işte kullanımı kanıtlanan benzersiz bulgu adedi. Araştırma tekrarı = yeni kanıt üretmeden yeniden yapılan aynı arama/okuma adedi. Kaynak güncelliği = kaynak SHA/hash ve tarihinin sabit tabanla eşleşmesi. Paralel süre = en az iki worker'ın aynı anda çalıştığı aralıkların birleşimi. Retry = aynı başarısız adımı yeniden deneme, hata = başarısız araç/test/süreç olayı. Entegrasyon ve doğrulama sürelerini ayrı zaman aralıklarından al; örtüşen süreler duvar süresine yeniden eklenmez.
- İki teslimi rastgele X/Y olarak anonimleştir. Kör değerlendirici yalnız ortak promptu, aynı taban diff'lerini, derlemeleri ve sabit bağımsız kabul senaryolarını görür. Skill sürümü, oturum, tüketim, süreç dağılımı gizli kalır. Her teslimde zorunlu kabul örneklerini ve güvenlik/kapsam sınırlarını çalıştır. Kabul geçti/kaldı ve kalite 0–10 kaydedilir: hesap/API doğruluğu, edge ve güvenlik, UI davranışı/erişilebilirliği, testlerin hata yakalama gücü, bakım, mimari uyum, regresyon riski ve gereksiz karmaşıklık (her biri 0 yok/hatalı, 1 kısmi, 2 tam). Zorunlu kabulden biri başarısızsa teslim kabul edilmez. Bağımsız değerlendirme UUID'sinin tüketimi ve süresi ayrı kaydedilir. Değerlendirme sırasında adayda düzeltme yapılmaz. İki puan sabitlenince kollar açılır.

## 4. Sonuç şablonu

Değişim = B − A (sayısal, uygun yerde yüzde veya yüzde puanı), metinsel ölçütlerde gözlenen fark. Oran ve süreler aynı birimle verilir. Başarısız deneme ve retry tüketimi dahildir. Önce kabul ve bağımsız kaliteyi, sonra süre, toplam tüketim, tekrar, bağlam ve koordinasyon ödünleşimlerini değerlendir. Daha fazla ajan tek başına başarı sayılmaz. Kötüleşmeyi de raporla. Compaction varsa son/ilk tek başına yorumlanmaz. Tek eşlenmiş sonuç genellenmez.

| Metrik | v1.1 | v1.2 | Değişim |
|---|---|---|---|
| Total token | | | |
| Cached input token | | | |
| Uncached input token | | | |
| Output token | | | |
| Reasoning token | | | |
| Uncached + output token | | | |
| Cache hit oranı | | | |
| Model/efor bazında tüketim | | | |
| Conductor toplam token | | | |
| Worker toplam token (UUID dökümü) | | | |
| Worker adedi | | | |
| İlk input (oturum bazında) | | | |
| Son input (oturum bazında) | | | |
| Max input (oturum bazında) | | | |
| Ortalama input (oturum bazında) | | | |
| Input büyüme (son/ilk) | | | |
| Compaction adedi | | | |
| Brain çıktı karakteri | | | |
| Tekrar okuma adedi | | | |
| Terminal çıktı karakteri | | | |
| Büyük terminal çıktısı adedi | | | |
| En büyük terminal çıktısı (karakter) | | | |
| Kesilmiş çıktı adedi | | | |
| Model çağrısı adedi | | | |
| Araç çağrısı adedi | | | |
| Belirlenen iş paketleri | | | |
| Delege edilen iş paketleri | | | |
| Conductor uygulama paketleri | | | |
| Tekrarlanan Brain okumaları | | | |
| Kota kaynağı, zaman ve güncellik | | | |
| Entegrasyon ve doğrulama tokenları (ayrılabiliyorsa) | | | |
| Brifing paketi adedi | | | |
| Paket karakteri | | | |
| Devir adedi | | | |
| Devir karakteri | | | |
| Tutulan araştırma adedi | | | |
| Araştırma tekrarı adedi | | | |
| Paralel süre (sn) | | | |
| Retry adedi | | | |
| Hata adedi | | | |
| Entegrasyon süresi (sn) | | | |
| Doğrulama süresi (sn) | | | |
| Duvar süresi (sn) | | | |
| 5h kota tüketimi (yüzde puanı) | | | |
| Haftalık kota tüketimi (yüzde puanı) | | | |
| Kaynak güncelliği | | | |
| Kabul | | | |
| Kör kalite (0–10) | | | |
| Ayrı değerlendirme total token | | | |
| Ayrı değerlendirme uncached + output | | | |
| Ayrı değerlendirme süresi (sn) | | | |

Risk: cache ve kota durumu tam eşlenemeyebilir, çalıştırma sırası ve tek görevin zorluğu sonuçları etkileyebilir, telemetry bazı olayları yakalayamayabilir. Geçersiz/eksik çiftten tasarruf iddiası çıkarılmaz. Her yeni koşudan önce [gözlem sözleşmesini](../Gozlem-v1.1.md) ve ölçüm sürümünü doğrulayın.
