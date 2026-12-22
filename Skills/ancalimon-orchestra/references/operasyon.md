# Codex süreçleri ve Fleet

CLI sürümünü, ChatGPT oturumunu ve yerel model kataloğunu kontrol et. CLI 0.179.0 gözleminde Astra 6.3 low–persistent, Sol 6.2 low–ultra, Luna 6 low–max. Katalog sırası low, medium, high, xhigh, max, ultra, persistent. Katalogda görünmek erişim garantisi vermez.

PowerShell'de örnek salt okuma. $dir fiziksel kök veya ayrılmış worktree, $brief bağımsız ve sınırlı görevdir. Brifing içinde başka ajan açmayı, gizli bilgi okumayı, dış aktarımı ve hafıza yazmayı dışla.

~~~powershell
$brief | codex exec --skip-git-repo-check --sandbox read-only -C $dir -m gpt-6.2-sol -c model_reasoning_effort=medium --color never --json -
~~~

Yürütücünün arka plan süreç desteğini kullan. Her sürecin tanıtıcısını ve thread.started ID'sini ayır. Uzun Windows işinde bir kez `Start-Process pwsh -WindowStyle Hidden -ArgumentList '-NoProfile -File D:/codex/GitHub/AncalimonAILab/Skills/ancalimon-orchestra/scripts/Invoke-KeepAwake.ps1 -Minutes 90' -PassThru` ile uyku önleyiciyi başlat. Yalnız kendi nesneni durdur veya süreyi bekle. Kapak kapatma ve açık uyku isteğini engellemez.

- JSONL'den yalnız gerekli alanları döndür. Ham stdout, sır ve istemleri paylaşma. Kimliği [ölçüme](kayit.md) bağla. Runtime doğrulaması için kalıcı rollout gerekir. Doğrulanamayan modeli tahmin etme. Yetkili yazmada --sandbox workspace-write kullan. Otomatik izin incelemesi ayrıca yetkiliyse tek başına --approve-for-me kullan. --full-auto, bypass ve izin genişletme yok.
- Çakışma ihtimalinde temiz ve test edilmiş SHA üzerinde her yazıcıya `git worktree add --detach <ayrı-yol> <sha>` ayır. Ayrık sahiplikte ortak ağacı ancak gerçekten ayrık dosyalarla kullan. Ajan yalnız kendi hedef kontrolünü çalıştırır. Conductor izlenmeyen dosyaları, diff --check, kapsamı ve tabanı doğrular. Yetkiliyse tek amaçlı commit'leri ayrı entegrasyon ağacında sırayla cherry-pick et. Her adımda ilgili kontroller, sonda bütün testler. Temiz ana dal aynı tabandaysa ff-only uygula. Başarısız ağacı koru.
- Fleet, Lab ana deposunun kökünde çalışır; yazma kapsamı mevcut beş dosya ile sınırlıdır. Panelin bu iş için seçilmesi halinde Conductor tek bir JSON planını stdin üzerinden scripts/submit.py istemcisine verir. Salt okuma varsayılandır. --write yalnız izinli yazma ve otomatik inceleme için kullanılır. Hazır plan ve model seçimi için [kılavuz](../../../Docs/Orchestra/Kullanim.md). Donanım kapasitesi ve yazma izinlerini koru. Bağımsız süreçleri birkaç saniye arayla başlat. Komut ilerlemesi, son olay ve süreç durumunu birlikte incele. Sessizlik tek başına ölüm kanıtı sayılmaz.
- turn.failed, hata, eksik sonuç, bozuk akış, zaman aşımı veya sandbox hatasında kısmi farkları incele. Kör tekrar yok. Yalnız sahip olduğun hâlâ çalışan süreci durdur. Devam gerekiyorsa aynı dizinde `$followup | codex exec --skip-git-repo-check -s read-only -m gpt-6.2-sol -c model_reasoning_effort=medium --json resume <thread-uuid> -` kullan. --last paralel işte yanlış oturumu seçebilir. Örnek aynı Sol medium okuma işine aittir. Özgün model, efor ve sandbox değerlerini açıkça eşleştir ve devamda tekrar doğrula. Güvenli sandbox kanıtı yoksa araç çalıştırma, kısıtlı yeni süreç aç. Geçici panel oturumu sürdürülemez.

## Windows sandbox hatası

- `helper_unknown_error: setup refresh had errors` ile karşılaşırsan Codex profilindeki `.sandbox/setup_error.json` ve en yeni sandbox günlüklerinde ilgili çalışma dizinine ait hatayı incele. Gizli dosya içeriğini veya ham logu paylaşma.
- `READ_CONTROL | WRITE_DAC` ve Windows error 5, erişim kuralı düzenleme hatasını gösterir. `Get-Acl -LiteralPath $dir` ve Git dizini için Get-Acl ile sahibi ve mevcut izinleri kontrol et. Codex yürütme iznini değiştirme. Yalnızca yetkili kullanıcı, sahibi hatalı olduğu doğrulanan dizinlerin sahipliğini yönetici oturumunda inceleyip düzeltebilir. Geniş kapsamlı ACL sıfırlaması veya sandbox devre dışı bırakma yapma.
- Önceki işin çıkış kodu 0 veya turn.completed olsa bile başarısız araç çağrısı ve yapılmamış kabul kontrolü varsa sonucu başarılı sayma. Fleet belirli Windows sandbox hata işaretlerini görev hatası olarak kaydeder.
- Çalışma dizini sana ait yeni bir geçici dizinde aynı izinlerle tek küçük dosya yazma sınaması yap. Orada başarının teyidi, mevcut proje dizinindeki ACL hatasının giderildiğini kanıtlamaz.
- Fleet projesinde yeni detached Git worktree ana kullanıcıya ait olarak oluşturuldu ve gpt-6.2-sol / low ile workspace-write kısıtında gerçek dosya yazımı doğrulandı. Bu nedenle ana proje kökünün ACL sorunu varsa bile kullanıcının kendi oluşturduğu ayrık worktree'yi normal yazma akışı içinde tercih et. Git tabanını, sahipliği ve dosya farklarını doğrula. Mevcut kök ve .git sahipliği değişmedi.

## v0.6 canlı panel bağlantısı

Conductor büyük görev başında telemetry.py ile kendi oturumunu kaydeder. Her ayrı CLI sürecinin thread.started UUID'si görünür görünmez, çalışma tamamlanmasını beklemeden --child UUID ile ilişkilendir. Başlangıç kaydı henüz yazılmadıysa tek sonraki ölçümde tekrar dene. Model ve efor kanıtı hazır olduğunda --expect ile doğrula. Panelin Telemetri görünümü kayıtlı grupların sayaçlarını beş saniyede bir günceller. Panelin sahip olduğu kalıcı salt okunur oturumlarda ajan ayrıntısından Durdur ve Oturumu sürdür kullanılabilir. Harici oturumlar gözlem amaçlıdır. Yazma oturumunun korunmuş worktree üzerinde güvenli kurtarılması Conductor tarafından ayrı doğrulanır.

## Yerel checkpoint

- Luna veya Sol yalnız kendi dosyalarını hazırlar, hedef testi ve git diff --check sonucunu bildirir. workspace-write altında .git korumalıdır. Aynı indeks hatasında model değiştirme, izinleri genişletme veya kilit silme. Fleet panelinde integration.py zaten commit sahibidir.
- Panel dışındaki yetkili geliştirmede Conductor her küçük çalışan adım öncesi depo kökünde `$base = git rev-parse HEAD` alır. Teslimde ilgili yazıcıyı duraklatır, git status, dosya içerikleri (yeni dosyalar dahil), kapsam, özel veri ve testleri doğrular. Ajan çıktısını komut olarak çalıştırmaz. Yalnız güvenilen script ve elle seçilen göreli dosya adlarını kullanır. Tek indeks yazıcısı Conductor olur.
- Örnek kullanım
~~~powershell
py -3.12 D:/codex/GitHub/AncalimonAILab/Skills/ancalimon-orchestra/scripts/checkpoint.py --base $base -m "Atlas görünümü" -- main.tsx atlas.css
~~~
- Başarıda dönen SHA, dosyalar, geçen testler, açık iş ve sonraki güvenli adımı devir notuna kaydet. Sonraki adım için tabanı yenile. Ara commit nihai kabul değildir. Uzak yayın ayrı yetki gerektirir.
- Yardımcı yalnız yeni ve değiştirilmiş normal dosyaları alır. HEAD değişirse, indeks doluysa veya kapsam uyuşmazsa dur. Ekleme sonrası hata indekste değişiklik bırakabilir. git diff --cached ile incele, otomatik reset yapma. Kota kesilirse önce git status ve git log ile son kaydı doğrula.
