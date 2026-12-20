# AncalimonAgentPanel

Mimari önerisi ve ilk sürüm planı · 20 Aralık 2026

Bir görev seçildiğinde kimin hangi dosyada çalıştığı, bekleme sebebi, elde edilen kanıt ve hafıza kaydının kaynağı aynı ekrandan izlenebilmeli. İlk hedef Windows üzerinde tek kullanıcı ve yerel Git projeleri. İlk mimari önerisi aşağıdadır. Güncel sürüm ve kullanım için [KULLANIM.md](KULLANIM.md) dosyasına bakın.

## Panelde bir görev

1. **Görevler** ekranında proje, hedef, izin verilen yollar ve kabul testi girilir. Ana ajan bağımlılıkları ve iş bölümünü önerir. Kullanıcı çalıştırmadan önce kapsamı görür.
2. **Akış** ekranında görevden paralel ajanlara ve ortak doğrulamaya uzanan bağlantılar görünür. Bir düğüm seçildiğinde son olay, çalışma dizini, yetki, süre, değişen dosyalar ve varsa bekleme nedeni açılır. İlerleme tamamlanan adımlardan hesaplanır. Süre tahmini gösterilmez.
3. **Ajanlar** ekranında rol, model, bağlı görev ve son etkinlik görünür. Aktif çalışmayı iptal etme ve başarısız denemeyi yeni kimlikle tekrar başlatma desteklenir. Rol bir ayar profilidir. Her deneme ayrı bir CLI sürecidir.
4. **Doğrulama** ekranı farkı, test komutunu, çıkış kodunu ve test edilen revizyonu birlikte gösterir. Hata ilgili ajana yeni bir düzeltme görevi olarak döner.
5. **AvenoxBeyin** ekranında proje kayıtları aranır. Her kayıttan görev, revizyon, test ve kaynak nota dönülür. Kullanıcı önerilen özeti inceleyebilir. Mevcut notun değişiklik önizlemesi ve sürüm kontrolü ayrı adımdır.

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
