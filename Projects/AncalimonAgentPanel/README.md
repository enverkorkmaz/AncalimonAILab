# AncalimonFleet v0.6

Windows üzerinde Codex CLI görevlerini yöneten yerel panel. Ana ajan kapsama göre bağımsız görevler tanımlar. Ajanların komutları, dosya değişiklikleri, test sonuçları ve çalışma süreleri canlı olarak izlenir. Geçmiş çalışmalar yerel SQLite kaydından oynatılabilir.

## Başlarken

Git, Python 3.12, Node.js 24, Microsoft Edge ve oturumu açık Codex CLI gerekir. Bir Git deposunda çalıştırın. Yazma modu için temiz bir main dalı ve Git kullanıcı bilgisi gerekir.

```powershell
python -m pip install -r requirements.txt
npm ci
npm run build
python server.py
```

[Paneli aç](http://127.0.0.1:8741) · [Kullanım ve sınırlar](KULLANIM.md)

## Dinamik görev dağılımı

[Avenox Codex Fleet](https://github.com/avenoxai/avenoxskills/blob/33f72d428425638db77a617c72a15bdb22083da5/skills/codex-fleet/SKILL.md) çalışma yöntemini tanımlar. Panel mevcut Codex CLI süreçlerini yönetir. Yeni bir yürütme servisi gerektirmez. CLI her iş için ayrı oturum açar. Planlama ve tekli çalışmanın varsayılanı gpt-6.2-sol. Model ve efor formdan seçilebilir. Alt ajanlar için seçim plan içindedir. İsteğe bağlı hafıza incelemesi gpt-6.3-astra kullanır. Basit taramalarda low, rutin işlerde medium, hassas görevlerde high kullanılır. Fast istenmez.

FLEET_MAX_LANES toplam alt görev üst sınırıdır (1–20, varsayılan 20). Yazma modunda ayrıca beş izinli dosya sınırı vardır. FLEET_CONCURRENCY eşzamanlı süreç tavanıdır (1–20, varsayılan 6). Windows üzerinde işlemci sayısından bir çekirdek ve kullanılabilir RAM’den 2 GiB ayrılır. Kalan her GiB için en çok bir süreç hesaplanır, en az biri başlatılır. Bu değer tahminidir. Telemetri son eşitlenen kota örneğini gösterir. Kota yürütme sınırı belirlemez. Süreçler en az iki saniye aralıkla başlar. Dört dakika sessizlik veya on dakika toplam sürede süreç durur. Hata sonrası bekleyen işler başlamaz. Başarısız çalışma alanları inceleme için korunur.

## Çalışma biçimi

- Tek ajan ve paralel inceleme seçenekleri salt okunur çalışır.
- Kod yazma seçeneğinde ajanlar aynı başlangıç commit’inden ayrı Git çalışma alanlarına ayrılır. Her biri farklı bir kaynak dosyasına sahiptir. Codex otomatik izin incelemesi açıktır.
- Python denetleyicisi her ajanın dosya kapsamını doğrular, geçici dalda her commit’i sırayla test eder ve test edilen sürümü temiz main dalına alır. Uzak depoya kendiliğinden gönderim yapılmaz.
- Git çalışma alanları bir güvenlik sınırı sağlamaz. Yalnız güvendiğiniz görevleri gönderin. Paneli internete açmayın. İstemler, günlükler ve kod farkları yerel .runtime dizininde kalır. Codex CLI, model erişimi için ağ kullanır.

## Kontroller

```powershell
python -m unittest discover
npm run build
node smoke.cjs
```

Tarayıcı testi örnek görev verisi ile çalışır. Codex oturumu açmaz. Canlı bir yazma görevi planlama ve her dosya için ayrı bir Codex oturumu kullanır. İsteğe bağlı hafıza kaydı, başarılı birleşimden sonra ayrı bir doğrulama oturumu kullanır. AncalimonBrain bölümünde ajan katkıları, doğrulanmış not ve makbuz bilgileri görünür.

---

## İlk tasarım ve yol haritası

Aşağıdaki ilk plan gelecek aşamaları da içerir. Görev iptali ve mevcut kasa notlarının düzenlenmesi henüz uygulanmadı.

## Önerilen mimari

```mermaid
flowchart TD
 UI[React ve TypeScript paneli] -->|HTTP komutları| API[FastAPI yerel servis]
 API --> Q[Görev kuyruğu ve bağımlılıklar]
 Q --> A[Codex CLI A]
 Q --> B[Codex CLI B]
 A -->|JSONL| E[Olay işleyici]
 B -->|JSONL| E
 E --> DB[(SQLite)]
 DB -->|SSE üzerinden sıralı olaylar| UI
 Q --> V[Birleştirme ve bağımsız test]
 V -->|Hata| Q
 V -->|Kanıt ve onay| O[Kalıcı kayıt kuyruğu]
 O --> M[Beyin CLI]
 M -->|Not yolu ve makbuz| DB
 API -->|Arama ve okuma| M
```

**Tek yerel servis.** Python alt süreçleri ve Git çalışma alanlarını yönetir. React ile Vite çıktısı aynı kaynaktan sunulur. Tarayıcı kapandığında servis çalışmaya devam eder. Tek yazıcı ve SQLite ilk sürümde ayrı bir kuyruk sunucusu gerektirmez. Masaüstü paketi ve uzaktan erişim sonraki değerlendirmeye bırakılır.

**Sınır.** İlk sürüm yalnız panelin başlattığı süreçleri yönetir. Harici terminal oturumlarına kontrol atfedilmez. Geçmiş Beyin kayıtları uygun proje bağlamıyla salt okunur gösterilir. Kullanıcıya hangi verinin CLI çıktısından, hangisinin panel geçmişinden geldiği belirtilir.

### Veri ve komutlar

| Varlık | Temel alanlar |
|---|---|
| Project, AgentProfile | İzinli kök, rol, model, yetki |
| Task, Dependency | Hedef, sahip olunan yollar, kabul testi, önkoşullar |
| Run | Görev, deneme, temel SHA, worktree, thread_id, süreç kimliği, durum |
| Event | Global sıra, run_id, zaman, tür, temizlenmiş içerik |
| Verification | Birleşik SHA, test profili, çıkış kodu, kanıt özeti |
| MemoryWrite | Doğrulama, gerçek köprü oturumu, kaynak, beklenen SHA, event_id, adım, makbuz |

- POST /tasks, POST /tasks/{id}/runs, POST /runs/{id}/cancel. Tekrarlanan istekler aynı istek anahtarıyla tek sonuç üretir.
- GET /projects/{id}/snapshot ve GET /projects/{id}/events. Anlık görünüm son sırayı içerir. Yeniden bağlantıda bu sıradan sonraki olaylar alınır. Durum ve olay aynı işlemde yazılır.
- GET /memory/search, GET /memory/notes/{id}, POST /verifications/{id}/memory. Sunucu kimlikleri izinli kaynaklara eşler.

### Yürütme ve hata yönetimi

- Kuyruk → çalışıyor → inceleme → doğrulanmış. Hata, iptal ve bağlantısı belirsiz durumlar ayrı görünür. Bağımlılık döngüsü baştan reddedilir. İlk eşzamanlılık sınırı iki ajan.
- Her süreç için ayrı stdout okuyucusu. JSONL satırlarını panelin run_id değeriyle ilişkilendir. stderr tanılarını ayır. Bilinmeyen olayları işaretle. Süreç çıkışı, son olay ve kabul kanıtı ayrı değerlendirilir. Eksik son olay başarı sayılamaz.
- İptalde yalnız ilgili süreç ağacını Windows Job Object ile kapatmayı pilotta doğrula. İptal ve normal çıkış yarışında tek terminal geçişe izin ver. Yeniden açılışta süreç kimliğini ve başlangıç zamanını doğrulamadan işlem yapma. Belirsiz işi otomatik tekrar başlatma.
- Varsayılan salt okuma. Yazma için açık izin ve sabit bir temel commit üzerinden her ajana ayrı Git worktree. Kapsam dışı fark veya çakışmada dur. Worktree bir güvenlik sınırı değildir. Ana ajan geçici birleştirme alanında testleri yeniden çalıştırır. Kullanıcı çalışma ağacını korur. Revizyon değişirse önceki kanıt geçersizdir.
- Servis yalnız loopback adresinde dinler. Host ve Origin kontrolü, oturum anahtarı, CSRF koruması, sabit CLI yolları, kabuksuz argüman dizileri ve izinli test profilleri kullanılır. Bağlantı ve dizin geçişleri çözümlendikten sonra kök kontrol edilir. Günlüklere sırlar ve ham istemler yazılmaz.

### Hafıza protokolü

Kaynak gerçekliği AvenoxBeyin'de kalır. Panel durum ve referans tutar. Arama için context, okumak için note-read kullanılır. Yeni not note-create ile oluşturulur. Düzenlemede note-edit öncesinde expected_sha256 karşılaştırılır. Çakışmada fark kullanıcıya sunulur.

Doğrulanmış revizyon, göreli dosyalar, test sonucu ve onaylanan özet kalıcı kuyruğa yazılır. Gerçek köprü oturumu yoksa kayıt bekler. CLI thread_id değerini otomatik olarak köprü oturumuna dönüştürme. Kaynak geri okununca aynı iş için sabit event_id ile receipt gönder. Makbuzu doğrulamadan kaydedildi gösterme. Kesintide önce kaynak ve makbuz durumunu uzlaştır. Durum kesinleşmezse elle inceleme iste. Otomatik hook kayıtlarıyla çakışma test edilmelidir.

## Geliştirme sırası

| Aşama | İş bölümü | Çıkış ölçütü |
|---|---|---|
| 1 · Dikey prototip | Ana ajan olay sözleşmesi, A süreç okuyucu, B akış ekranı | Tek salt okunur görev gerçek olaylarla görünür. Yenileme olay kaybettirmez. Bozuk satır başarıya dönüşmez. |
| 2 · Paralel yönetim | A kuyruk ve iptal, B görev ve ajan ayrıntısı | İki işin çıktıları ayrıdır. Biri iptal edilince diğeri biter. İptal yarışı ve servis yeniden başlatma testleri geçer. |
| 3 · Değişiklik ve kanıt | A worktree, B fark ve test görünümü | Geçici depoda çakışma ve başarısız test kaydı engeller. Başarılı birleşimin SHA değeri test edilen SHA ile aynıdır. |
| 4 · Hafıza | A CLI bağlayıcısı, B arama ve kayıt ekranı | Deneme kasasında eski SHA reddedilir. Not hatasında makbuz oluşmaz. Makbuz hatasında ikinci not oluşmaz. Oturum eksikliği görünür. |
| 5 · Pilot | Ana ajan entegrasyon, bağımsız hata senaryoları | Gerçek bir görevden kaynak nota ve geriye gidilir. Yetkisiz istek, yol kaçışı ve gizli veri testleri geçer. |

Her aşamada A servis, B arayüz dosyalarına sahiptir. Ortak veri sözleşmesi ve tam test koşusu ana ajandadır. Süre tahmini ilk dikey prototip ölçüldükten sonra yapılır.

## Bu aşamanın kanıtı

Yerel Codex CLI 0.179.0-alpha.5.1 ile iki paralel salt okunur inceleme çıkış kodu 0 verdi. Ayrı thread.started, turn.started, item.completed ve turn.completed olayları görüldü. Beyin CLI yardımında note-read, note-edit ve receipt arayüzleri incelendi. Korumalı ortamda Codex kullanıcı dizini bulunamadığı için izinli çalıştırma gerekti. Pilot, kendi kullanıcı ortamında bu erişimi denetlemeli. Ürün entegrasyonu ve yukarıdaki kabul testleri henüz uygulanmadı.

## Ancalimon Orchestra v1.0

Sol menüde Telemetri, GET /telemetry verisini gösterir. Lab içinde ana Codex oturumundan `py -3.12 telemetry.py --project Orchestra` ile yerel örneği güncelleyin. Terminalde gerçek oturum UUID için --session kullanın. --detail oturumları, --history SQLite geçmişini getirir. Ham istem ve çıktı telemetriye taşınmaz. Eski panelin kendi kayıtları yerel ve özel kalmalıdır.

POST /runs için isteğe bağlı model, effort ve conductor (UUID) alanları vardır. parallel=true ile plan={reason, lanes} gönderilirse planlayıcı atlanır. Her görev role, task, model ve effort, yazmada ayrıca file içerir. conductor ile başlatılan görevler kalıcı Codex oturumu açar ve model ile eforu yerel turn_context üzerinden doğrular. Yeni panel oturumları kalıcıdır. Önceki geçici kayıtlar sürdürülemez. Lab kılavuzu Docs/Orchestra/Kullanim.md içindedir.

## v0.6 Canlı takip ve süreç denetimi

Telemetri açıkken kayıtlı Orchestra grupları her beş saniyede artımlı olarak güncellenir. Conductor grubu başta telemetry.py ile kaydedilir. Bağımsız CLI ajanının thread.started UUID'si alınır alınmaz --child UUID ile bağlanır. Harici süreçler gözlem kapsamındadır.

Ajan ayrıntısında Durdur panelin başlattığı ve hâlâ yaşayan süreçlere uygulanır. Windows süreç ağacı taskkill ile sonlandırılır. Kullanıcının durdurduğu görev, otomatik birleşime uygun değildir. Diğer bağımsız ajanlar çalışmayı sürdürebilir.

Oturumu sürdür, bitmiş veya durdurulmuş kalıcı salt okunur panel oturumunun UUID, model ve eforunu doğrular ve yeni run kaydında aynı Codex oturumunu açar. Önceki geçici oturumlar, harici süreçler ve yazma oturumları bu butondan sürdürülemez. Yazma kurtarma işlemi için korunmuş worktree ve kapsamı ayrıca doğrulayın. Sunucu yeniden başlamış ve süreç çıkışı kanıtlanmamışsa devam güvenli kabul edilmez.
