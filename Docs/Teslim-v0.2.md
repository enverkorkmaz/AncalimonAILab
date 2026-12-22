# Ancalimon AI Lab v0.2 · Yerel teslim

22 Aralık 2026 · [Overview](http://127.0.0.1:8741/#/overview) · [Kullanım](../KULLANIM.md) · [Orchestra](Orchestra/Mimari.md)

## Başlangıç ve mimari bulgular

Fiziksel ana checkout temizdi. Yerel main 7369d16, GitHub main 1f090fb idi. Başlangıçta zaten bulunan yerel checkpoint korundu. Eski AncalimonAgentPanel main 399c5f5 ve uzak HEAD aynıydı. Bu geçmiş ad70d5e ile Lab'a katılmış ve 399c5f5 hâlâ main'in atası. Eski LabUI ayrı worktree olarak kaldı. Dıştaki Fleet bağlantısı ana depoya açılıyor. OkxWaveLab dış projesiyle depodaki tarihsel kopya ayrı tutuldu.

Eski React girişinde tek EventSource, Fleet akışı, seçim, tekrar oynatma ve dialog durumu iç içeydi. Brain, geçmiş, ajan ve telemetri görünümü URL taşımıyordu. FastAPI süreç, plan ve olayları yönetiyor, Git entegrasyonu dosya sahipliğini sınırlandırıyordu. /runs görev metni 900 karakter, genel maskeleme 6.000 karakterle sınırlıydı. Yazma parallel seçimine, otomatik hafıza da doğrulanmış birleşime bağlıydı. Eski panel planlayıcısı skill çağırmıyordu. Gerçek bağlantı scripts/submit.py ile hazır plan ve conductor UUID aktarımıydı.

[Avenox araştırması](Orchestra/Arastirma.md), [skill kaynağı](../Skills/ancalimon-orchestra/UPSTREAM.md), eski codex-fleet metni ve Windows yardımcıları, yerel ikinci beyin kaynağı ve kurulu köprü karşılaştırıldı. Sınırlı brifing, bağımsız CLI, izole yazma ve kaynaklı makbuz korundu. Eski koşulsuz paralellik yaklaşımı merkezi başlatıcıya taşınmadı. Eski skill ve projeler silinmedi.

## Yapı ve sorumluluk

Önceki kök, ilgili dosyalar

~~~text
./
  main.tsx Fleet.tsx BrainExplorer.tsx Memory.tsx Telemetry.tsx
  atlas.css brain.css memory.css fleet.css style.css telemetry.css
  server.py integration.py memory.py brain_view.py telemetry.py
  plan.json write-plan.json review.json test_*.py smoke.cjs
  Skills/ Projects/ Docs/ index.html package*.json requirements.txt Baslat.cmd
~~~

Yeni yapı

~~~text
./
  Lab/Frontend/   main.tsx Launcher.tsx Workspaces.tsx Fleet.tsx
                  BrainExplorer.tsx Memory.tsx Telemetry.tsx ve ilgili CSS
  Lab/Backend/    launcher.py
                  Fleet/integration.py
                  Brain/brain_view.py, memory.py
                  Telemetry/collector.py
                  Schemas/plan.json, write-plan.json, review.json
  Tests/          smoke.cjs, test_*.py, __init__.py
  Skills/         ancalimon-orchestra/ ve uyumluluk kaynakları
  Projects/       OkxWaveLab/
  Docs/           Orchestra/ ve Lab belgeleri
  server.py telemetry.py Baslat.cmd index.html package*.json requirements.txt
  AGENTS.md README.md KULLANIM.md .gitignore
~~~

- Lab tek React kabuğu, tek SSE ve hash rotaları kullanır. Statik dosya sunucusu değişmeden doğrudan bağlantı ve yenileme çalışır. Geçmiş ve uzun incelemeler sayfadır. Form ve durdurma onayı geçicidir. Araştırma, kaynak belgeleri ve mevcut proje kayıtlarını kullanır.
- Orchestra iş bölümü, model, efor ve grup değerlendirmesini yönetir. Yeni görev varsayılanı orchestra. Tek iş doğrudan sonuçlanır. Plan geldiğinde Fleet doğrular ve yürütür. Grup başarılıysa aynı Conductor doğrulanmış UUID ile devam eder. Kabul kararı açık JSON yanıtından gelir. Tekli işte süreç başarısı bağımsız kabul kararı sayılmaz.
- Fleet tek süreç yöneticisidir. server.py ASGI, SQLite, SSE ve süreç yaşam döngüsünün ortak girişidir. Git denetleyicisi dosya kimliklerini gerçek yola çözer. Lab'da main.tsx, Fleet.tsx, style.css, fleet.css ve server.py kimlikleri korunur. İlk dört dosya Lab/Frontend altındadır. Merkezi yazma tek dosya ve tek oturumdur. Manuel dal varsayılandır. Otomatik ff-only ayrıca seçilir. Manuel Fleet önceki ekip ve hazır plan sözleşmesini korur.
- Brain özel kasa dışında yalnız kod köprüsü içerir. Yerel okuma tercihi ve yayın ayrı tutulur. Kullanıcı tarafından doğrulanan sonuç özeti için başarılı ve doğrulanmış oturum, yazmada ayrıca geçmiş testler ve birleşim gerekir. Özet denetimi, note-create, SHA ile geri okuma ve kanıtlı receipt zinciri kullanılır. Eski birleşim incelemesi korundu.
- Telemetry kayıtlı JSONL oturumlarından son mutlak sayaç ve turn_context okur. Aynı UUID iki kaynakta ise tek kez sayar. Önbellek ve reasoning ikinci kez eklenmez. Girdi artı çıktıdan türetilen toplam yıldızla belirtilir. Eksik ölçüm çizgiyle gösterilir. Kota hesap anlık görüntüsüdür.
- Skill discovery bağlantısı tek Skills/ancalimon-orchestra kaynağına gider. telemetry.py CLI yolu, server.py, Vite girişi ve Windows başlatıcısı uyumluluk için kökte kaldı. /Brain ve /Fleet özel dizin adları Git dışında tutulduğundan uygulama kodu Lab/Backend altında gruplandı. Yeni servis, paket veya yönlendirme motoru eklenmedi. Eski uzun inceleme dialog dalları kaldırıldı. İşlev kaldırılmadı.

## HTTP sözleşmesi

| Yol | Kullanım |
|---|---|
| GET /events | SSE görev görüntüsü, modeller, yerel istek anahtarı ve yayınlar |
| GET /launcher | Yerel model kataloğu ile desteklenen çiftler, izinli proje ve dosyalar |
| POST /runs | orchestra, direct veya geriye uyumlu fleet. mode verilmezse Fleet |
| GET /history ve /history/{id} | Özet, tam kayıt ve tekrar oynatma |
| POST /runs/{id}/agents/{lane}/stop ve /resume | Sahip olunan süreç ve desteklenen salt okunur devam |
| GET /brain/catalog ve /brain/source/{note_id} | Yerel, anahtarlı katalog ve kaynak |
| GET /memory ve POST /memory/{id} | Yayınlar ve doğrulanmış katkı isteği |
| GET /telemetry | SQLite geçmişi ve kayıtlı JSONL ölçümleri |

Kök statik dist içeriğini sunar. Yerel host, origin ve X-Fleet denetimleri korundu. Görev 64.000 karaktere kadar stdin üzerinden gider. API serbest dosya sistemi yolu almaz. OkxWaveLab depo kopyasında yalnız okuma açıktır.

## Test kanıtı

| Kontrol | Sonuç |
|---|---|
| Başlangıç | 40 unittest, npm run build ve Edge smoke geçti |
| Son sürüm | py -3.12 -m unittest discover ile 55 test, ayrıca Skills/ancalimon-orchestra/scripts içinde 5 test geçti |
| Derleme ve fixture | npm run build ve node Tests/smoke.cjs geçti. 1/2/5/20 ajan, grafik, filtre, geçmiş, tekrar, resume isteği, form sınırları, harita, açık ve koyu tema |
| Canlı Edge | Geçici localhost portunda 14 rota × 1440 ve 390 px. Yatay sayfa taşması ve açık detay dialogu yok. Geri, ileri, yenileme, doğrudan Fleet ve Orchestra detayları geçti. Geçişlerde tek SSE |
| Gerçek CLI | Aşağıdaki altı Luna sürecinin oturum kimlikleriyle model ve efor kontrol edildi. Conductor devamı aynı UUID kullanır |
| İzole yazma | Boşluk içeren geçici Windows yolunda Direct Agent yalnız Lab/Frontend/style.css değiştirdi. Temel ve aday derleme, Edge, Git farkı, kapsam, korunmuş dal ve değişmeyen main doğrulandı |
| Gerçek kurulum | Boşta olduğu kontrol edilen eski sunucu kullanıcı izniyle yeniden başlatıldı. 8741 üzerinde varsayılan Orchestra, dört görev, Brain notu, Orchestra listesi ve geçmiş görevde üç diff, 21 test/aşama satırı görüldü. Tarayıcı hatası yok |
| Veri | SQLite backup sonrası integrity_check ok. Başlangıçtaki 4 görev, 2 yayın, 24 oturum kimliği korundu. İki yeni geliştirme oturumu kaydedildi. Projects ve Skills farkı yok |

İlk ara derleme Workspaces dosyası henüz yazılmadığı için geçmedi. Windows'ta uzun komut bölündü. Alt süreç sandbox'ında taskkill reddedildi, aynı test ana ortamda geçti. İlk canlı test bekleyicisi erken döndü, sonuç SQLite ve HTTP üzerinden doğrulandı. Bir smoke çalışmasında sayfa zaman aşımı, izole yazma düzeneğinde önce eksik dist, sonra açık dialog tespit edildi. Düzeneğe ön derleme ve teste açık kapanış bekleme eklendi. Kapanış, tekrar oynatma ve işlev kontrolleri korunarak yeniden çalıştırıldı.

## Ölçüm

22 Aralık 20.02 TSİ civarında alınan oturum görüntüsü. Ana oturum rapor yazımı sırasında sürdüğü için değerler nihai fatura veya sabit toplam değildir.

| İş | Model ve efor | Token | Süre |
|---|---|---:|---:|
| Conductor | Astra 6.3 medium | 14.573.789 | yaklaşık 19 dk 45 sn, sürüyor |
| Başlatıcı ve yürütme | Astra 6.3 high | 983.315 | 333 sn |
| Çalışma alanları | Sol 6.2 high | 1.723.029 | 673 sn |
| Tekli Orchestra, kanonik skill okuması | Luna 6 low | 33.332 | 11,4 sn |
| Direct, 7.632 karakter | Luna 6 low | 16.991 | 6,1 sn |
| Manuel Fleet | Luna 6 low | 15.073 | 6,7 sn |
| Kontrollü yazma | Luna 6 low | 64.010 | 78,6 sn, testler dahil |
| Plan, bir bağımsız kontrol ve Conductor devamı | Luna 6 low | 51.913 + 30.623 | 30,2 sn |

İlk üç satır ana kayıt grubudur. Sonraki denemeler ayrı test veritabanlarındadır. Grup denemesinde CLI ve JSONL toplamları birebir eşleşti. Kullanılabilir beş saatlik pencere başlangıçta %100, son örnekte %43, haftalık %67 ve %58 idi. Değişim hesap genelindedir. Tek göreve atfedilmedi ve token yüzdesine dönüştürülmedi.

## Checkpoint ve kurtarma

| Yerel SHA | Kapsam |
|---|---|
| 7369d16 | Korunan başlangıç |
| ca5aca7 | Arayüz ve test yolları |
| f2a4213 | Merkezi başlatıcı, doğrulama, Brain tercihleri |
| 8623ac5 | Backend modülleri ve şemalar |
| 7dc1a34 | Overview ve sayfa rotaları |
| 3f2831c | Conductor değerlendirmesi, ölçüm ve doğrulama |
| 543d4b6 | Kullanım ve mimari belgeleri |

Taşımalarda silinen eski yolları da kaydetmek için açık git mv ve kapsamı denetlenen indeks kullanıldı. Diğer checkpoint'ler skill yardımcısıyla alındı. Raporun kendi commit'i için `git log -1 -- Docs/Teslim-v0.2.md` kullanılabilir. Tam liste `git diff --name-status 7369d16 HEAD` ile alınır. GitHub'a push yapılmadı.

Geri dönüşte etkin görevleri bitirin. Başlangıç sürümünü ayrı bir worktree içinde 7369d16 ile kurun ve orada bağımlılıkları yükleyip derleyin. Aynı portu paylaşmayın. Eski veriyi sınamak gerekirse yalnız kapalı test kopyasında yerel yedeği kullanın. Canlı SQLite üzerine yazmayın. Ana dalda geri alma gerekiyorsa incelenmiş revert commit'leri kullanın.

## Brain ve açık sınırlar

Mevcut Lab karar notu beklenen SHA ile güncellendi. Modüler yollar, görev sınırları ve doğrulama sonuçları kaydedildi. Geri okuma ve receipt kanıtı doğrulandı. Kasa gövdesi, özel oturumlar ve SQLite repoya alınmadı.

- Terminal oturumları açıkça telemetry.py ile kaydedilince görünür. Proje etiketi tek başına skill'in çağrıldığını kanıtlamaz. Bağımsız CLI çocukları --child ile bağlanır. Kayıtsız karar, bağımlılık ve özel muhakeme gösterilmez.
- Brain okuma tercihi ajan talimatıdır. İşletim sistemi düzeyinde dosya engeli sağlamaz. Yeni kullanıcı özeti akışında gerçek kasaya deneme notu yazılmadı. Bu yol sahte köprüyle, gerçek kayıt ise mimari notu ve receipt ile doğrulandı.
- Sunucu hâlâ süreç ve API yaşam döngüsünü birlikte taşır. Tek sunucu varsayımı, son 20 canlı görev, 500 olay, 100 Fleet telemetri kaydı ve kısaltılmış diff önizlemesi korunuyor. Bağımlı çok aşamalı planlar ayrı gruplarla yürütülür.
- Otomatik main ilerletme ve durdurma kontrolleri testlerle doğrulandı. Kullanıcı deposuna örnek değişiklik birleştirilmedi. Eski Panel'in arşivlenmesi veya silinmesi ve GitHub yayını kullanıcı kararına bırakıldı.
