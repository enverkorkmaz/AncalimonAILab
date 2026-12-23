> Tarihsel belge. Panel yürütme akışı kaldırıldı. Güncel [gözlem sözleşmesi ve kabul kaydı](Gozlem-v1.1.md) geçerlidir.

# Lab ve Agent Panel birleştirmesi · 22.12.2026

Başlangıç: Lab `dd71c51`, Agent Panel `399c5f5`. Her iki yerel main ilgili GitHub main ile eşitti. Lab'deki Panel kopyasının bütün takip edilen kaynak nesneleri Panel main ile aynıydı; yalnız Panel AGENTS.md kopyada yoktu. Panel main, Lab'in Git geçmişine ikinci merge parent olarak katıldı.

## Karar

- Panel'in çalışan React/FastAPI uygulaması Lab köküne alındı. Aynı kaynakların ikinci kopyası ve örnek verili Vite prototipi kaldırıldı; eski sürümler Git geçmişinden erişilebilir.
- Mevcut Fleet dosya izinleri ve repo kökü davranışı korunarak geçmiş kayıtların commit kanıtları erişilebilir kaldı. Orchestra çalışma yöntemi ve Brain CLI köprüsü rolünü koruyor. Açık/koyu tema mevcut prototipten merkezi panele taşındı.
- Özel Brain kasası ayrı. Yerel SQLite ve runtime dosyaları Git dışında kopyalanıp doğrulandı. Eski repo değişmeden tutulacak.

## Testler

- Python unittest: 37 geçti (Fleet, Git, memory, routing, telemetry).
- TypeScript + Vite build ve Edge smoke: geçti (1/2/5/20 alt ajan, mobil/masaüstü, geçmiş, telemetri, model/efor, tekrar ve görev penceresi).
- Yerel servis: gerçek geçmiş, hafıza kayıt referansları ve telemetri uçları yanıt verdi; tema tercihi yeniden yüklemede korundu.
- SQLite: quick_check ve kaynak/hedef satır eşitliği doğrulandı.
- Lab ana deposundan detached worktree ile Fleet’in gerçek entegrasyon test kapısı ve iki Orchestra istemci testi geçti. İki tarihsel Fleet görevinin beş dosya katkısı Git geçmişinden yeniden doğrulandı.

Canlı model çağrısı veya yeni özellik eklenmedi. Örnek Brain bilgi haritası tarihsel tasarım olarak Git geçmişinde kalır. Eski Agent Panel deposunun silinmesi veya arşivlenmesi kullanıcı kararı bekler.
