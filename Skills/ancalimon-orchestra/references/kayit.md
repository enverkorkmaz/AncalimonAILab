# Ölçüm ve kalıcı bilgi

Lab kökünden `$meter='D:/codex/GitHub/AncalimonAILab/telemetry.py'`. Varsayılan kök CODEX_THREAD_ID. Eksikse gerçek --session UUID ver. Kimlik uydurma.

~~~powershell
py -3.12 $meter --project Lab --orchestra --role Conductor --brief "Kısa görev adı" --selection "Kullanıcı seçimi"
py -3.12 $meter --child $thread --mark $thread --role Reviewer --delegation "Bağımsız kontrol" --selection "Karmaşık hata" --parallel "Ayrı okuma" --ownership "Salt okuma"
py -3.12 $meter --mark $thread --expect gpt-6.2-sol high
py -3.12 $meter --detail
~~~

--expect için yeni turn_context bekle. Eşleşmezse kabul etme. Gerekirse --depends, --changed, --failure, --retries, --tests passed|failed, --decision accepted|rejected ve --outcome done|error kullan. Yalnız bilinen alanlar. Değerler kısa, hassas olmayan etiketlerdir. İstem, komut çıktısı, özel ad, sır, mutlak yol veya düşünce zinciri yazma. --mark olmadan kayıt köke aittir. --orchestra yalnız gerçek kullanım beyanı. --project bir sınıflandırma alanı.

Bağımsız UUID'yi yalnız bir köke bağla. Standart Codex oturumu için --session UUID --project Kod yeterli. --discover tüm oturum başlıklarına bakar, yalnız kapsam açıkça izinliyse kullan. Otomatik yenileme yalnız kayıtlı kimliklerle çalışır. --history kayıtlı geçmişi okur. Karma modeli tek modele yazma.

## Paket kanıtı

Büyük iş başında ve dağılım değişince kökte tutulan paketleri gerekçeleriyle, her çocukta devredilen paketi ve seçimi işaretle. Aynı alan güncellenirken önceki paketleri özette koru (alan başına 180 karakter). Sığmayanları teslimde listele. Örnekler aynı planın parçalarıdır.

~~~powershell
py -3.12 $meter --ownership "schema integration" --delegation "schema critical_decision, integration integration_owner" --parallel "api ui separate files" --depends "api ui after schema"
py -3.12 $meter --child $thread --mark $thread --role Backend --ownership "api" --delegation "independent_package" --selection "sol medium routine" --depends "schema" --parallel "ui stable contract"
~~~

Seçim etiketi beyan, gerçek model ve efor kanıtı turn_context. Başlangıç, aşama veya hata ve kapanışta gerektiği kadar ölç. Eksik telemetride güvenli işe devam et, paket özetini teslimde ver. Runtime doğrulanmadan worker sonucunu kabul etme. Kota hesap genelidir. Eski ölçümden veya ham tokendan kota ve maliyet çıkarma.

## Brain

Lab için izinliyse PowerShell'de JSON'u yerelde tut.

~~~powershell
$note = py -3.12 D:/codex/AncalimonAILab/Brain/beyin.py note-read knowledge/concepts/ancalimon-ai-lab.md
$view = 'Skills/ancalimon-orchestra/scripts/brain_view.py'
$note | py -3.12 $view
$note | py -3.12 $view --section 3
~~~

İlk görünüm kaynak, hash, başlık dizini ve uygunsa ilk bölümdür. İlk bölümün güncelliğini, aktif kısıtları ve son checkpoint'i AGENTS ve Git ile karşılaştır. Numarayı dizinden seç, ilgili karar ve kaynakları tam bölümden doğrula. Başlık dışı içerik, eksik veya çelişkili kararda --full ile yerelde incele. Hata halinde filtreyi boş karar sayma. Başka kurulumda AVENOX_BEYIN_CLI kullan.

Kalıcı sonuçta gerçek kaynak, commit ve test kanıtıyla note-read → note-edit (mevcut hash ile) veya note-create. Geri oku. session-writes --harness codex ile doğrulanan köprü kimliğini receipt --harness codex --session ... --event-id ... --summary ... --ref ... için kullan, evidence durumunu denetle. Köprü eksikse bildir. Ham sayaç, log, kişisel bilgi ve geçici sorunları hafızaya kopyalama. Otomatik AI incelemesi açma.

## Doğrulama ölçümü

Planlanan, geçen, başarısız, atlanan, engellenen ve kanıtı eksik kontrolleri teslimde ayır. --tests passed yalnız tüm zorunlu kanıtlar tamamsa kullanılır. Eksikse nedeni bildir, bilinmeyen sonucu boş bırak. Süre, tekrar nedeni ve ortam engelini kısa tut. Gerektiğinde mevcut kayıttan yalnız bekleyen çağrıları (başka iş içermeyen wait veya süreç bekleme) ayır. Test aşaması ile bekleme alt kümesini toplama. Ham token, önbelleksiz girdi + çıktı ve süreyi ayrı yorumla. Her kontrolde telemetri çağırma.
