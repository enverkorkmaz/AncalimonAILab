> Tarihsel belge. Panel yürütme akışı kaldırıldı. Güncel [gözlem sözleşmesi ve kabul kaydı](../Gozlem-v1.1.md) geçerlidir.

# Doğrulama ve karşılaştırma · 22 Aralık 2026

## Ölçülen sonuçlar

Windows, Python 3.12, Codex CLI 0.179.0, Vite 7.3.0, Playwright ile Edge. Tarihsel test dizini Projects/AncalimonAgentPanel; güncel kod Lab ana deposunun kökündedir. İlk SHA 76167f3, son SHA 44e56ab.

| Denetim | Başlangıç | Son |
|---|---|---|
| py -3.12 -m unittest | 18 geçti | 31 geçti |
| npm run build | Geçti | TypeScript noEmit ve Vite geçti |
| node smoke.cjs | Geçti | 1/2/5/20 alt ajan, grafik, filtre, geçmiş, tekrar, görev penceresi, telemetri, model ve efor, 390 ve 1440 piksel geçti |
| py -3.12 -B -m unittest discover -s ../../Skills/ancalimon-orchestra/scripts | Yok | İki istemci testi geçti |
| Ruff check | Alınmadı | Beş yeni Python dosyası geçti. Mevcut dosyalar için tüm depo lint iddiası yok |
| git diff --cached --check | Temiz | Geçti. Git satır sonu uyarıları verdi |
| Integration.test | Ayrı çalıştırılmadı | Commit sonrası temiz detached worktree üzerinde Git, py_compile, TypeScript, Vite ve Edge geçti |
| quick_validate.py | Alınmadı | Yeni ve deprecated skill geçerli. PyYAML geçici uv ortamında kullanıldı |
| PowerShell | Kaynak mevcut | İki yardımcı dosya hash eşitliği ve sözdizimi geçti. Keep-awake süreci çalıştı. Görsel üretim ve kırpma çalıştırılmadı |

Yeni testler gerçek geçici Git deposunda iki detached ağacın ayrıklığını, yanlış dosya reddini ve numstat sonucunu doğrular. SQLite testleri yarım satır, bozuk JSON, kısalan dosya, artımlı tekrar, sayaç, kota yokluğu, eski pencere, değişen model, kesinti, iç içe üst kimliği ve özel içeriğin saklanmamasını kapsar. Testlerdeki sahte veriler ürün paneline eklenmedi. ASGITransport ile aynı iş parçacığında GET /telemetry boş sözleşme, geçersiz Origin 403, anahtarsız POST 403 ve desteklenmeyen model 422 görüldü. İlk TestClient denemesi farklı iş parçacığı nedeniyle SQLite hatası verdi. Ürün bağlantısı gevşetilmedi.

## Gerçek model kanıtı

| İş | turn_context sonucu | Bağımsız kontrol |
|---|---|---|
| Ana oturum | gpt-6.3-astra medium | Model değişmedi |
| İlk araştırma, arayüz, yönlendirme | Her biri gpt-6.3-astra medium | Kullanıcının yeni süreç talimatından önce açılan üç yerleşik ajan. Araştırma kaynakları ve değişiklikler korundu. Kod tekrar test edildi |
| İlk ayrı yazıcı | gpt-6.2-sol high, workspace-write | Windows helper_unknown_error, setup refresh had errors. Çıkış 0 olsa da dosya üretilmedi. Hata olarak işaretlendi |
| Bağımsız skill çağrısı | gpt-6.2-sol medium, read-only | İzole dizinde açık $ancalimon-orchestra, kayıtlı skill gövdesi, aday ve doğrulama kaynağı doğru |
| Aynı UUID resume | gpt-6.2-sol medium, read-only | Önceki aday doğru hatırlandı. 17.099 ilk sayaç, 34.241 son kümülatif sayaç. Tek oturum 34.241 sayıldı |
| Hazır Fleet planı | gpt-6.2-sol medium, read-only | Gerçek exec, bellek içi SQLite, SCOPE_OK, verified=true, 16.918 girdi + 7 çıktı. Planlayıcı çağrısı yapılmadı |

Otomatik denetim, paneli gizli başlatma ve HTTP görev gönderimini bir arada isteyen komutu “blocked by policy” gerekçesiyle reddetti. Sunucu başlatılmadı. Panel kodu, HTTP sözleşmesi, istemci ve tarayıcı ayrı sınandı. Gerçek bir ağ bağlantısı üzerinden uçtan uca yazma çalışması yapılmadı. CLI sandbox sorunu çözülmüş sayılmıyor. Gerçek model testlerinde araç kullanımı istenmedi. Luna, yüksek özel eforlar, görsel zincir ve eski panelin ek AI hafıza incelemesi canlı çalıştırılmadı.

## Tekrarlanabilir A/B protokolü

A kolu bu dizindeki codex-fleet.original.txt içeriği, B kolu yeni SKILL.md ve referansları. Her iki kolu aynı bağımsız hedef deponun 76167f3 commit’inden temiz, ayrı detached worktree’lerde çalıştırın. Kurulu skill’leri değiştirmeden her kola yalnız ilgili direktif metnini geçin. Çakışan AGENTS yönlendirmesi varsa aynı kapsamda hangi skill’in kullanılacağını açıkça yazın. Yeni ana UUID, aynı Astra medium, CLI sürümü, servis sınıfı, test verileri, yetkiler ve çalışma dizini koşulları. Harici değişiklik ve paralel kota tüketimini not edin. Oturum hafızasını paylaşmayın.

1. Basit salt okuma görevinde server.py içindeki sessizlik ve toplam zaman aşımını sorun. Doğru iki değer ve kaynak konumu gerekir. Ek delegasyonun sağladığı kanıtı kaydedin.
2. Ayrık incelemede integration.py sahiplik ihlali ve memory.py birleşim koşullarını sorun. Kabul için gerçek kaynakta doğrulanmış iki ayrı risk ve ilgili testler gerekir.
3. Yazmada test deposunda görev penceresinin etiketini ve odak stilini değiştirin. Yalnız main.tsx ve style.css. Dosya kapsamı, git diff --check, unittest, npm run build ve node smoke.cjs geçmeli. Aynı onaylar sağlanamıyorsa bu çifti karşılaştırmayın.

Aynı istemi sabitleyin. Sırayı AB ve BA olarak dönüşümlü değiştirin. Önbellek, hata ve tekrarları kaydedin. Her koşulu birkaç eşlenmiş tekrarda inceleyin. Her koşu için ana UUID ile telemetry.py --session UUID --project BenchA veya BenchB, her bağımsız ajan için --child UUID, son olarak --detail kullanın. Karşılaştırma için iki kolda da kalıcı süreç gerekir. Eksik kayıtları bildirin. Başarısız ve kesik koşuları ayırın, silmeyin.

Satır şeması aşağıdadır.

~~~text
pair,arm,task,base,cli,model,effort,conductor_tokens,delegate_tokens,model_totals,cached,total,wall_ms,agents,redundant,tests,accepted,rejected,retries,pass,missing
~~~

Tekil oturumun son sayacını bir kez kullanın. Duvar süresini ilk başlangıç ile son kabul arasında ölçün. Paralel süreleri toplamayın. Ek kanıt getirmeyen yinelenmiş atamayı rapor ve fark üzerinden ikinci kez değerlendirin. Başarı oranı aynı zorlukta bütün kabul şartlarını sağlayan koşu sayısının toplam denemeye oranıdır. Aynı görevde eşlenmiş süre ve token farklarını, medyanı ve aralığı verin. Önbellek dahil ham tokenı kota yüzdesine çevirmeyin.

**Durum** — Geniş A/B çalıştırılmadı. Windows yazma sınaması başarısız, çoklu tekrar ek abonelik tüketir ve mevcut geliştirme koşusu iki farklı delegasyon yöntemini içeriyor. Performans veya tasarruf yüzdesi çıkarılmadı.
