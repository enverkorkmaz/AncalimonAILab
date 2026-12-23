> Tarihsel belge. Panel yürütme akışı kaldırıldı. Güncel [gözlem sözleşmesi ve kabul kaydı](../Gozlem-v1.1.md) geçerlidir.

# Orchestra mimarisi

> v0.2 merkezi başlatıcı için [güncel akış](../../KULLANIM.md). Aşağıdaki panel planlayıcısı Manuel Fleet modunda korunur.

## v0.2 merkezi akış

GET /launcher yerel katalog ile izinli model ve efor çiftlerini kesiştirir. POST /runs çağrısında mode=orchestra seçildiğinde Lab/Backend/launcher.py tek kanonik skill yolunu ve çalışma sınırlarını Conductor’a verir. Düz yanıt tek oturumda tamamlanır. Bağımsız okuma planı dönerse server.py aynı Fleet dispatch işlevini kullanır. Başarılı grup sonrasında aynı doğrulanmış UUID ile Conductor devam eder. Raporları ve kabul kanıtlarını değerlendirir. Yanlış model, eksik kayıt veya geçersiz karar başarı sayılmaz. Basit kontrollü yazma planlayıcı gerektirmez.

mode=direct tek süreçtir. mode=fleet ya da alanın yokluğu eski hazır plan ve manuel akışı korur. Model, kota ve kabul için ikinci bir Python karar motoru yoktur. Sunucudaki süreç durumuyla karşılaştırmak için [teslim raporuna](../Teslim-v0.2.md) bakın.

## Sorumluluk

| Katman | Görev | Sınır |
|---|---|---|
| Ana Codex oturumu | İşin parçalanması, Sol önceliği, gerektiğinde Astra veya Luna, efor ve kabul | Kullanıcının ana modelini değiştirmez |
| Skills/ancalimon-orchestra | Karar bağlamı, kısa brifing, çalışma ve kurtarma notları | Yeni bir daemon kurmaz |
| Mevcut Fleet | Plan doğrulama, bağımsız CLI, worktree ve kapılar | Lab ana deposunun mevcut izinli dosyaları ile sınırlı |
| telemetry.py | Yerel sayaç, durum ve kota anlık görüntüsü | AI çağrısı, ağ, harcama veya yönlendirme politikası yok |
| React Telemetry | /telemetry görünümü ve karşılaştırma | Ham komut veya istem almaz |
| Brain | Kalıcı karar ve kanıtlı deneyim | Ham istatistik depolanmaz |

## Akış

1. Önceki sürüm panel planlayıcısında ve ajanlarda sabit Sol kullanıyordu. Şimdi Conductor kendisi çalışır veya bağımsız codex exec seçer. Hazır planı scripts/submit.py ile Fleet’e verdiğinde POST /runs, UUID ve model-efor çiftlerini kontrol eder. Uygunsuz dosya, tekrarlanan iş veya desteklenmeyen çift çalışmadan reddedilir. Hazır planın lead kaydı eski tekrar oynatma ve hafıza sözleşmesini korur, tüketim hesabına girmez.
2. Panelin kendi planlama modunda ana görevi CLI böler. Model kararı planı üreten oturuma aittir. plan.json ve write-plan.json otomatik planlarda low–max sunar. Açık seçimle desteklenen ultra veya persistent geçerlidir. Servis ana oturumun modelini değiştirmez. Yeni katalogda MODELS, iki şema ve testleri birlikte gözden geçirin.
3. Kapasite ve başlangıç aralığı mevcut Fleet’ten gelir. Alt görevler sırayla başlatılıp örtüşebilir. Bağımlı adımları Conductor ayrı gruplarda tamamlar. Dört dakika çıktı sessizliği ve on dakika toplam sınırı korunur. Süreç nesnesi ile sonlandırma var. v0.6 panelin kendi süreç ağacını Windows taskkill ile durdurur; harici süreçler izleme kapsamındadır. Yeniden başlatmada yarım kalan çalışma hata olarak işaretlenir, kendiliğinden tekrarlanmaz.
4. Yazmada temiz main ve sabit taban doğrulanır. Detached worktree başına tek dosya, geçici entegrasyon dalı, kapsam denetimi, Git numstat, cherry-pick, tekrar kontrol ve ff-only. Mevcut otomatik kapı py_compile, TypeScript, Vite, Edge ve git diff --check çalıştırır. Tam unittest ayrıca Conductor sorumluluğunda. Worktree güvenlik sandbox’ı değildir.
5. conductor UUID varken kalıcı yürütme sonrasında turn_context doğrulanır. Uyuşmazlık başarıyı engeller. Bu, seçimi Python’a taşımaz. Eski geçici mod ve otomatik hafıza incelemesi bu denetimi kullanmaz. Hazır plan istemcisi hafıza incelemesini kapatır. İzinli kalıcı bilgi gerektiğinde Conductor bizzat note-read, note-edit ve receipt yapar.

[Kaynak farkları](../../Skills/ancalimon-orchestra/UPSTREAM.md) · [Veri sözleşmesi](Telemetry.md) · [Kullanım](Kullanim.md)
