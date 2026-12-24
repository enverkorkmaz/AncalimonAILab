# Codex süreçleri

CLI sürümünü, ChatGPT oturumunu ve yerel model kataloğunu kontrol et. CLI 0.179.0 gözleminde Astra 6.3 low–persistent, Sol 6.2 low–ultra, Luna 6 low–max. Katalog sırası low, medium, high, xhigh, max, ultra, persistent. Katalogda görünmek erişim garantisi vermez.

## Windows kurulumu

Lab'da tek kurulu kullanıcı dizinini (`%USERPROFILE%\.codex`) ve mevcut `elevated` sandbox'ı kullan. Ajan, inceleme veya deney için CODEX_HOME değiştirme. Eski deney profillerini etkinleştirme. Kimlik dosyalarını, kurulum işaretini veya sandbox sırlarını kopyalama ve bağlama. Bağımsızlık için ayrı oturum, çalışma dizini ve gerekli erişim sınırlarını kullan.

İlk delegasyondan önce ve ortam değişince Conductor’ın normal kullanıcı oturumunda aşağıdaki ön kontrolü çalıştır. Mevcut dizin, ayar, kurulum ve hesap zamanlarını salt okunur denetler. Hata durumunda yeni süreç başlatma. Özel kurulumlar ve farklı CLI sürümleri ayrıca doğrulama gerektirebilir. Oturum içi geçersiz kılmalar, izin profili ve gerçek sandbox sınırları ayrıca kontrol edilir. İzinleri düşürme, ACL düzenleme, UAC otomasyonu veya otomatik kurulum yok. Yeni yönetici isteminde programı ve günlükteki `sandbox setup required` nedenini kontrol et. Normal `setup refresh` tek başına yeniden kurulum kanıtı değildir.

PowerShell'de örnek salt okuma. $dir fiziksel kök veya ayrılmış worktree, $brief bağımsız ve sınırlı görevdir. Brifing içinde başka ajan açmayı, gizli bilgi okumayı, dış aktarımı ve hafıza yazmayı dışla.

~~~powershell
$guard = Join-Path $HOME '.codex/skills/ancalimon-orchestra/scripts/check_windows_sandbox.py'
py -3.12 -I $guard
if ($LASTEXITCODE -ne 0) { throw 'Windows sandbox kurulumu doğrulanamadı' }
$brief | codex exec --skip-git-repo-check --sandbox read-only -C $dir -m gpt-6.2-sol -c model_reasoning_effort=medium -c 'service_tier="default"' --color never --json -
~~~

Yürütücünün arka plan süreç desteğini kullan. Her sürecin tanıtıcısını ve thread.started ID'sini ayır. Uzun Windows işinde bir kez `Start-Process powershell -WindowStyle Hidden -ArgumentList '-NoProfile -File D:/codex/GitHub/AncalimonAILab/Skills/ancalimon-orchestra/scripts/Invoke-KeepAwake.ps1 -Minutes 90' -PassThru` ile uyku önleyiciyi başlat. Yalnız kendi nesneni durdur veya süreyi bekle. Kapak kapatma ve açık uyku isteğini engellemez.

- JSONL'den yalnız gerekli alanları döndür. Ham stdout, sır ve istemleri paylaşma. Kimliği [ölçüme](kayit.md) bağla. Runtime doğrulaması için kalıcı rollout gerekir. Doğrulanamayan modeli tahmin etme. Yetkili yazmada --sandbox workspace-write kullan. Otomatik izin incelemesi ayrıca yetkiliyse tek başına --approve-for-me kullan. --full-auto, bypass ve izin genişletme yok.
- Çakışma ihtimalinde temiz ve test edilmiş SHA üzerinde her yazıcıya `git worktree add --detach <ayrı-yol> <sha>` ayır. Ayrık sahiplikte ortak ağacı ancak gerçekten ayrık dosyalarla kullan. Ajan yalnız kendi hedef kontrolünü çalıştırır. Conductor izlenmeyen dosyaları, diff --check, kapsamı ve tabanı doğrular. Yetkiliyse tek amaçlı commit'leri ayrı entegrasyon ağacında sırayla cherry-pick et. Her adımda ilgili kontroller, sonda bütün testler. Temiz ana dal aynı tabandaysa ff-only uygula. Başarısız ağacı koru.
- Panel yalnız gözler. thread.started kimliğini hemen --child ile bağla. Süreç hareketini, son olayı ve çıkış kodunu izle. Sessizlik tek başına hata sayılmaz.
- Önce kök nedeni ayır. Eksik bağlam veya brifingi tamamla. Bağımlılığı ve uygulama hatasını düzelt. Sandbox, izin veya kota engelinde durumu bildir. Yalnız muhakeme yetersizse daha güçlü adayı değerlendir. Kör tekrar, ücretli fallback ve sağlayıcı geçişi yok.
- turn.failed, hata, eksik sonuç, bozuk akış, zaman aşımı veya sandbox hatasında kısmi farkları incele. Kör tekrar yok. Yalnız sahip olduğun hâlâ çalışan süreci durdur. Devam gerekiyorsa aynı dizinde `$followup | codex exec --skip-git-repo-check -s read-only -m gpt-6.2-sol -c model_reasoning_effort=medium -c 'service_tier="default"' --json resume <thread-uuid> -` kullan. --last paralel işte yanlış oturumu seçebilir. Örnek aynı Sol medium okuma işine aittir. Özgün model, efor ve sandbox değerlerini açıkça eşleştir ve devamda tekrar doğrula. Güvenli sandbox kanıtı yoksa araç çalıştırma, kısıtlı yeni süreç aç. Geçici panel oturumu sürdürülemez.

## Windows sandbox hatası

- `helper_unknown_error: setup refresh had errors` ile karşılaşırsan Codex profilindeki `.sandbox/setup_error.json` ve en yeni sandbox günlüklerinde ilgili çalışma dizinine ait hatayı incele. Gizli dosya içeriğini veya ham logu paylaşma.
- `READ_CONTROL | WRITE_DAC` ve Windows error 5, erişim kuralı düzenleme hatasını gösterir. `Get-Acl -LiteralPath $dir` ve Git dizini için Get-Acl ile sahibi ve mevcut izinleri kontrol et. Codex yürütme iznini değiştirme. Yalnızca yetkili kullanıcı, sahibi hatalı olduğu doğrulanan dizinlerin sahipliğini yönetici oturumunda inceleyip düzeltebilir. Geniş kapsamlı ACL sıfırlaması veya sandbox devre dışı bırakma yapma.
- Önceki işin çıkış kodu 0 veya turn.completed olsa bile başarısız araç çağrısı ve yapılmamış kabul kontrolü varsa sonucu başarılı sayma. Fleet belirli Windows sandbox hata işaretlerini görev hatası olarak kaydeder.
- Çalışma dizini sana ait yeni bir geçici dizinde aynı izinlerle tek küçük dosya yazma sınaması yap. Orada başarının teyidi, mevcut proje dizinindeki ACL hatasının giderildiğini kanıtlamaz.
- Fleet projesinde yeni detached Git worktree ana kullanıcıya ait olarak oluşturuldu ve gpt-6.2-sol / low ile workspace-write kısıtında gerçek dosya yazımı doğrulandı. Bu nedenle ana proje kökünün ACL sorunu varsa bile kullanıcının kendi oluşturduğu ayrık worktree'yi normal yazma akışı içinde tercih et. Git tabanını, sahipliği ve dosya farklarını doğrula. Mevcut kök ve .git sahipliği değişmedi.

## Yerel checkpoint

- Luna veya Sol yalnız kendi dosyalarını hazırlar, hedef testi ve git diff --check sonucunu bildirir. workspace-write altında .git korumalıdır. Aynı indeks hatasında model değiştirme, izinleri genişletme veya kilit silme.
- Yetkili geliştirmede Conductor her küçük çalışan adım öncesi depo kökünde `$base = git rev-parse HEAD` alır. Teslimde ilgili yazıcıyı duraklatır, git status, dosya içerikleri (yeni dosyalar dahil), kapsam, özel veri ve testleri doğrular. Ajan çıktısını komut olarak çalıştırmaz. Yalnız güvenilen script ve elle seçilen göreli dosya adlarını kullanır. Tek indeks yazıcısı Conductor olur.
- Örnek kullanım
~~~powershell
py -3.12 D:/codex/GitHub/AncalimonAILab/Skills/ancalimon-orchestra/scripts/checkpoint.py --base $base -m "Atlas görünümü" -- main.tsx atlas.css
~~~
- Başarıda dönen SHA, dosyalar, geçen testler, açık iş ve sonraki güvenli adımı devir notuna kaydet. Sonraki adım için tabanı yenile. Ara commit nihai kabul değildir. Uzak yayın ayrı yetki gerektirir.
- Yardımcı yalnız yeni ve değiştirilmiş normal dosyaları alır. HEAD değişirse, indeks doluysa veya kapsam uyuşmazsa dur. Ekleme sonrası hata indekste değişiklik bırakabilir. git diff --cached ile incele, otomatik reset yapma. Kota kesilirse önce git status ve git log ile son kaydı doğrula.

## Bağlam ekonomisi v2

Dizin ve sembol keşfinden sonra yalnız gereken bölümleri oku. Değişmeyeni tekrar yükleme. Bağımsız salt okumaları birleştir. JSON ve test günlüklerini yerelde ayrıştır, başarı özeti veya ilgili hatayı al. Ham çıktıyı özel yerelde bırak. Sık polling yapma.

Teslimde STATUS (completed / partial / blocked), RESULT, CHANGED FILES, VERIFICATION (komut ve sonuç), RISKS ve INTEGRATION alanlarından gerekenleri kullan. Önce fark ve kanıta bak, kritik riskte derinleş. Tasarruf için kontrol atlama.

Tekrarlanan okumalar, uzun hata ayıklama, yeni bağımsız paket veya worker kaybında da kalan işleri yeniden bölmeyi değerlendir. Checkpoint bağlamı küçültmez. Daralmadan SHA, sahipler, sözleşme, kanıt, açık iş ve sonraki adımı kaydet. Gerekirse yeni oturumda bu özeti güncel durumla doğrula. Resume geçmişi sürdürebilir.

## Test ve bekleme

1. Önce kabul listesini çıkar. Her kontrol için sahip, önkoşul, başarı kanıtı ve makul zaman aşımı belirle. Çalışma dizini, araçlar, yazılabilir geçici alan, fixture, tarayıcı ve loopback gibi yalnız gereken önkoşulları mevcut kanıttan veya tek kısa kontrolden doğrula.
2. Bağımsız kontrolleri tek çağrıda topla. Ayrı çıktılar, portlar ve veritabanları varsa paralel çalıştırabilirsin. Paylaşılan kaynakları sırala. Her çıkış kodunu koru. Hatalı önkoşul yalnız ona bağlı işleri engeller. Örneğin derleme başarısızsa eski dist ile arayüzü doğrulama.
3. İlk beklemeyi önceki süre ve araç sınırlarına göre seç. Kısa kontrollerde 10–30 sn, regresyon veya tarayıcıda 60–120 sn, worker için 60–180 sn başlangıç örnekleridir. Erken bitişte hemen dön. Dış araç ve iç süreç beklemelerini birlikte ayarla. İç bekleme daha kısaysa aynı araç çağrısında süreç tanıtıcısıyla devam et. Milisaniyelik erken dönüşü yalnız gerçekten örtüşecek iş varsa kullan.
4. Araçtan erken dönüş işlemin zaman aşımı değildir. Süreci tekrar başlatma. Bağımsız iş bittiyse aynı tanıtıcıyla uzun bekle. Tamamlanma bildirimi varsa onu kullan. Karar gerektirmeyen durum sorgularını modele taşıma. Gerçek zaman aşımında yalnız sahip olunan süreci durdur, kısmi çıktıyı koru. Ortam engelinde etkilenen grubu ayır. Aynı hatayı koşullar değişmeden tekrarlama.
5. Kabul listesiyle sonuçları tek tek eşleştir. Başarıda ad, durum, sayı ve süre yeterli. Hata veya eksikte ilgili günlükten ilk somut hata, dosya ve satırı al. Atlanan, engellenen, hiç koşmayan veya kanıtı eksik testler açık kalır. Alternatif testin neyi doğrulamadığını belirt. Kapsamı küçültme.

### Lab örneği

Fiziksel kökte bağımlılıklar hazırsa `py -3.12 Skills/ancalimon-orchestra/scripts/verify.py --lab` tek komutta build, skill testleri, tüm uygulama testleri ve Edge smoke çalıştırır. Uygulama testleri ve Edge güncel dist ister. Skill testleri bağımsızdır. Kurulum, göreve özel kabul ve kayıtlı oturum gerektiren canlı Economy testi ayrı kalır. Gerekenleri plana ayrıca ekle. Tek hedef test için tam paketi gereksiz yere başlatma.

Yardımcı sırayla çalışır. Yalnız tüm kontroller PASSED ise çıkış 0. FAILED hata, TIMEOUT süre aşımı, BLOCKED eksik araç veya bağımlılık, SKIPPED atlama, NOT_RUN sıfır test veya doğrulanamayan sonuçtur. `tree_cleanup_unconfirmed` varsa alt süreçlerin durduğunu doğrulamadan aynı kaynakları kullanma. Özel günlükler her çağrıda ayrı `.runtime/verification/` dizininde kalır.

Başka bir güvenilir yerel planda Python ile `run([Check("unit", [sys.executable, "-m", "unittest", "discover"])], ".runtime/verification")` kullanılabilir. Check ve run, verify modülündedir. Komutları kendin belirle, ajan çıktılarından çalıştırma. needs önceki kontrol adlarını, timeout saniyeyi belirtir. Varsayılan unittest özeti veya evidence ile açıkça seçilen düz metin başarı işareti son 8 KiB içinde aranır. Çıkış 0 tek başına yeterli değildir. Bilinmeyen biçimde günlüğü doğrula.
