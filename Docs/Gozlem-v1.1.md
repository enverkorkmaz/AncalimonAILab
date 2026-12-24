# Ancalimon AI Lab · Gözlem sürümü ve Orchestra v1.1

23 Aralık 2026 · Yerel dal `local/observatory-v11`. [Kurulum](../KULLANIM.md) · [Araştırma](Orchestra/Karsilastirma-v1.1.md) · [Güncel yol haritası](ROADMAP.md).

> **24 Aralık 2026:** Aşağıda anlatılan çevrimdışı Fleet kodu ve testleri kaldırıldı. Son sürümü `19671c7` commit'indedir. SQLite kayıtları ve salt okunur geçmiş korunur.

## Başlangıç ve karar

Uzak main da5b0fb, yerel main 3cdf7f750227954faf1baee73ea864948c3a29ef. Önceki durum özeti kodlamayı beklemede gösteriyordu. Yerelde altı değiştirilmiş ve üç izlenmeyen kaynak bulundu. Ayrı dalda 6dfd759 ile aynen kaydedildi. Başlangıçta 55 Python testi geçti. FullDiff, bir eksik argüman ve iki HistoryNotice hatası derlemeyi engelledi. Mevcut dist ile geçen Edge testi yeni kaynağı doğrulamıyordu.

| Katman | Önce | Şimdi |
|---|---|---|
| Codex ve Orchestra | Panel veya CLI görev açabiliyordu | Görev Codex'ten gelir. Seçili Conductor kapsamı, modeli, kabulü ve entegrasyonu yönetir. |
| server.py ve Lab/Backend/api.py | FleetRuntime, süreç kurtarma, yayın kuyruğu, POST ve SSE | Loopback 8742, GET, aynı origin, geçici anahtar ve gözlem okumaları. Telemetri okuması kayıtlı ölçüm indeksini günceller. |
| Lab/Backend/Fleet ve launcher.py | Panelin doğrudan yürütme bağımlılığı | Çevrimdışı uyumluluk ve geçmiş testleri için ayrıldı. Sunucunun import zincirinde bulunmuyor. Eski manuel plan istemcisi kaldırıldı. |
| Lab/Backend/Storage ve Telemetry | Görev seçimi sayacı değiştirebiliyordu | store.py aynı SQLite yolunda. collector.py izinli JSONL, reconcile.py kimlik ve sayaç seçimi, benchmark.py çevrimdışı karşılaştırma. |
| Lab/Frontend | Yeni görev, model, efor, plan, Git, durdurma ve sürdürme | main.tsx gezinme ve özet, Workspaces.tsx ayrıntı ve beceriler, Telemetry.tsx sayaç ve zaman çizelgesi. BrainExplorer.tsx kaynak haritası korunur. |
| Skills/ancalimon-orchestra | Panel üzerinden de plan gönderimi | Tek kanonik SKILL.md ve gereken anda yüklenen references. scripts altında checkpoint ve doğrulama. |

Eski isimler ve beş dosyalık Fleet kapsamı tarihsel kayıtlarla uyumluluk için tutuldu. HTTP sunucusu yeni iş açamaz. Yerel 8741 sürecinin kapatılması otomatik yürütme denetiminde engellendi. O süreç yeni güvence kapsamında değildir. Yeni sunucuyu [8742](http://127.0.0.1:8742) üzerinden kullanın.

## Orchestra kararları

[Rol, model, efor ve örnek brifingler](../Skills/ancalimon-orchestra/references/roller.md) ve [operasyon](../Skills/ancalimon-orchestra/references/operasyon.md). Küçük iş doğrudan tamamlanır. Bağımlı iş sıraya girer. Ayrı dosyalı ve kolay doğrulanabilir işler bağlam ve koordinasyon maliyetini karşılıyorsa delege edilir. Çakışma ihtimalinde ayrı worktree ve tek indeks yazıcısı kullanılır. Worktree izin sınırı sağlamaz. Özet ve dosya kanıtı paylaşılır. Kök neden görülmeden tekrar yapılmaz. Süreç bitişi, test sonucu ve kabul ayrı tutulur.

## A–E doğrulaması

| Durum | 3cdf7f7 | 6dfd759 | Yeni sonuç |
|---|---|---|---|
| A · JSONL 1200, Fleet 1500 | Genel 1200, görev 1500 | Genel 1200, görev boş | İkisi de 1200 |
| B · JSONL eksik, Fleet 1500 | Genel eksik, görev 1500 | İkisi de 1500 | İkisi de 1500, Fleet tur sayacı olarak işaretli |
| C · 102 kayıtta ilk görev | Bulunamadı | Bulundu | Önce filtre, sonra sayfa. İlk görev bulunuyor. |
| D · Orchestra adlı proje | Proje etiketi tek başına kanıt sağlamaz | Açık kullanım kanıtı yok | İsim kanıt oluşturmaz. --orchestra beyanı reported olarak ayrılır. |
| E · bağımsız süreç | Bağ ayrıca bildirilmeliydi | Diğer kaynağın üst bağı kaybolabiliyordu | --child veya session_meta, Fleet yedeği ve çelişki işareti. Üç gerçek süreç bağlandı. |

### Veri sözleşmesi

- Kayıt yerel .runtime/fleet.db içindedir. runs ve publications korunur. orchestra_sessions tablosunda UUID, grup UUID'si ve JSON bulunur. Mevcut şemada yıkıcı DDL yok. İndeks biçimi 2 ilk okumada izinli kaynağı yeniden işler. Sonraki okumalar dosya kimliği, uzunluk, değişim zamanı, konum ve sınır özetiyle artımlıdır. Eksik son satır bekler.
- Aynı UUID için kümülatif total_token_usage kullanılır. last_token_usage eklenmez. Yeni ve tam bir mutlak değer daha küçük olabilir. Tam sayaç yoksa Fleet tur ölçümü gösterilir. Bu tüm oturumun garanti edilmiş toplamı değildir. Örtüşen iki listede aynı UUID'yi yeniden toplamayın. Bir listede ortak sayaç tek satıra atanır. Ayrıntı filtresinde ait olduğu görevden görülebilir.
- Birbirini uzatan kopyalarda en kapsamlı dosya seçilir. Ayrışan kopyalarda yenileme reddedilir. Eski indeks son kanıt olarak kalır. Yeni tur önceki test ve kabulü geçersiz kılar. Yeni turn_context gelmeden --expect başarılı olmaz. Farklı modellerin kümülatif toplamı tek modele yüklenmez.
- Girdi önbelleği içerir. Önbelleksiz girdi farktır. Çıktı muhakemeyi içerir. Eksik ölçüm null kalır. Ölçüm zamanı saniye, olaylar milisaniyedir. Kota 300 ve 10080 dakikalık hesap pencereleridir. 45 dakikayı geçen, gelecekteki veya sıfırlanmış ölçüm eskidir.
- GET /observer geçici yerel anahtar verir. Veri istekleri X-Fleet taşır. /telemetry için focus, project, agent, page ve size kullanılabilir. /history ve /history/{id} eski kayıtların sınırlı üst verisini, /memory makbuz bilgilerini verir. /skills yalnız depodaki becerileri açar. /brain/catalog ve /brain/source/{id} gerçek yerel kaynaklara erişir. Bu anahtar işletim sistemi kullanıcıları arasında güvenlik sınırı değildir.

## Testler ve ölçülen tüketim

66 Python testi, 5 beceri testi, quick_validate, TypeScript, Vite ve git diff --check geçti. Edge fixture testleri 1/2/5/20 oturum, filtre, tekrar, tema, Brain haritası ve GET sınırını kapsar. Gerçek 8742 üzerinde 1440 ve 390 pikselde ana sayfa, dört oturumlu ayrıntı ve beceri kaynağı açıldı. Brain runtime ve CLI doğrulandı. Özel kasa içeriği tarayıcı testine aktarılmadı.

Gerçek turn_context ile doğrulanan uygulama sonu ara ölçümü aşağıdadır. Dokümantasyon ve kapanış sayaçları daha sonra artar.

| Süreç | Girdi | Önbellek | Önbelleksiz | Çıktı | Muhakeme | Toplam |
|---|---:|---:|---:|---:|---:|---:|
| Astra 6.3 medium · Conductor | 7.887.321 | 7.783.490 | 103.831 | 36.083 | 2.379 | 7.923.404 |
| Sol 6.2 medium · benchmark kodu | 224.513 | 210.626 | 13.887 | 5.807 | 1.428 | 230.320 |
| Sol 6.2 high · bağımsız inceleme | 77.550 | 59.585 | 17.965 | 1.688 | 1.182 | 79.238 |
| Luna 6 medium · gerçek keşif | 15.058 | 11.520 | 3.538 | 61 | 20 | 15.119 |

Toplam 8.248.081 ham token. İlk gözlemde 5 saatlik ve haftalık kalan %78 ve %42, bu örnekte %48 ve %38. Hesap değişimini göreve atfetmedik. Luna v1.1 başlığını ve küçük düzeltmeyi doğrudan ele alacağını araç çağırmadan bildirdi. Bu tek davranış örneğidir.

v0.2 raporunun ilk üç satırı 17.280.133 eder. Kayıtlı grubun o anki JSONL ölçümünde 14.573.789 toplam, 14.541.212 girdi, 14.398.623 önbellek, 32.577 çıktı ve 2.228 muhakeme doğrulandı. Ana pay %84,34. Kümülatif ham pay doğrudan israf veya kota maliyeti kanıtı sağlamaz.

## Benchmark

A ve B doğrudan Astra ve Sol medium. C ve D aynı ana modellerle Orchestra. Ayrı görev kategorileri için aynı başlangıç commit'i, görev, koşullar ve kabul ölçütlerini taşıyan dört kollu ayrı dosyalar kullanın. Hata düzeltme, araştırma, arayüz, backend, paralel araştırma, çok dosyalı düzenleme, zor hata ayıklama ve mimari ayrı tutulur.

`py -3.12 -m Lab.Backend.Telemetry.benchmark yerel-denemeler.json` yalnız verilen diziyi işler. [Girdi örneği ve sentetik testler](../Tests/test_benchmark.py) alanları gösterir. Ana model ve efor gözlenmiş olmalı. Çalışan modeli farklı olabilir. Tekrar maliyeti toplama tekrar eklenmez. Başarısız denemeler kabul başına paya dahildir. Süre dışarıdan ölçülen duvar süresidir. Gereksiz delegasyon değerlendirmesini insan veya Conductor girer. Güvenilir ve izole olmayan kota farkı bilinmiyor kalır. Gerçek dört kollu deney çalıştırılmadı. Tasarruf yüzdesi yok.

## Checkpoint ve geri dönüş

- 6dfd759 başlangıç çalışması, 8641d7c backend ve benchmark, a1eabd3 arayüz, 5a35529 beceri ve inceleme düzeltmeleri, fe6802a port ve indeks. Son belge commit'i için `git log -1 -- Docs/Gozlem-v1.1.md`.
- .runtime/obs11/baseline.db ilk SQLite yedeği, restore.db doğrulama kopyası, preflight.db canlı geçiş öncesi kopyadır. İlk geri yüklemede tüm satırlar eşleşti. Yeniden indekslemede 29 eski sayacın hiçbiri değişmedi. Tekrarlı yenileme bu makinede bir örnekte yaklaşık 52 ms sürdü. Canlı kontrol 4 görev ve 2 yayının birebir aynı kaldığını, eski kimlik ve grupların korunduğunu gösterdi. integrity_check ok ve yabancı anahtar hatası yok.
- Dönüşte önce yazımları durdurun ve güncel SQLite backup alın. `git worktree add --detach ../Lab-inceleme 6dfd759` başlangıç farklarını korur fakat bu sürüm derlenmiyordu. Çalışan tarihsel v0.2 için d20ff94 ile ayrı worktree kullanın. İzole dizinde bağımlılık ve build hazırlayın. Yalnız yedek kopyasında satırları ve bütünlüğü doğrulayın. Eski sunucu yürütme yetkisi içerir. Canlı dosyanın üstüne kopyalamayın. Yeni projeksiyon alanlarını eski sürümde yazmayın.

## Kalan sınırlar

Tam konuşma ve komut oynatılmaz. CLI zaman çizelgesi son 80 yaşam döngüsü olayını içerir. Bildirilmemiş görev, dosya, test ve kabul tahmin edilmez. Aynı UUID birden çok turda farklı işlere ayrılmışsa sayaç oturum düzeyindedir. Çevrimdışı eski kodun tümü kaldırılmadı. Otomatik yenileme açık sayfaya bağlıdır. Görev başlamadan kimlik kaydedilmediyse sonradan açık UUID ile içe alınabilir. Ölçüm ve kayıt komutları panelden bağımsızdır.
