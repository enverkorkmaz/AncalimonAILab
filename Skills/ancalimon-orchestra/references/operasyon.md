# Codex süreçleri ve Fleet

CLI sürümünü, ChatGPT oturumunu ve yerel model kataloğunu kontrol et. CLI 0.179.0 gözleminde Astra 6.3 low–persistent, Sol 6.2 low–ultra, Luna 6 low–max. Katalog sırası low, medium, high, xhigh, max, ultra, persistent. Katalogda görünmek erişim garantisi vermez.

PowerShell'de örnek salt okuma. $dir fiziksel kök veya ayrılmış worktree, $brief bağımsız ve sınırlı görevdir. Brifing içinde başka ajan açmayı, gizli bilgi okumayı, dış aktarımı ve hafıza yazmayı dışla.

~~~powershell
$brief | codex exec --skip-git-repo-check --sandbox read-only -C $dir -m gpt-6.2-sol -c model_reasoning_effort=medium --color never --json -
~~~

Yürütücünün arka plan süreç desteğini kullan. Her sürecin tanıtıcısını ve thread.started ID'sini ayır. Uzun Windows işinde bir kez `Start-Process pwsh -WindowStyle Hidden -ArgumentList '-NoProfile -File D:/codex/AncalimonAILab/Skills/ancalimon-orchestra/scripts/Invoke-KeepAwake.ps1 -Minutes 90' -PassThru` ile uyku önleyiciyi başlat. Yalnız kendi nesneni durdur veya süreyi bekle. Kapak kapatma ve açık uyku isteğini engellemez.

- JSONL'den yalnız gerekli alanları döndür. Ham stdout, sır ve istemleri paylaşma. Kimliği [ölçüme](kayit.md) bağla. Runtime doğrulaması için kalıcı rollout gerekir. Doğrulanamayan modeli tahmin etme. Yetkili yazmada --sandbox workspace-write kullan. Otomatik izin incelemesi ayrıca yetkiliyse tek başına --approve-for-me kullan. --full-auto, bypass ve izin genişletme yok.
- Çakışma ihtimalinde temiz ve test edilmiş SHA üzerinde her yazıcıya `git worktree add --detach <ayrı-yol> <sha>` ayır. Ayrık sahiplikte ortak ağacı ancak gerçekten ayrık dosyalarla kullan. Ajan yalnız kendi hedef kontrolünü çalıştırır. Conductor izlenmeyen dosyaları, diff --check, kapsamı ve tabanı doğrular. Yetkiliyse tek amaçlı commit'leri ayrı entegrasyon ağacında sırayla cherry-pick et. Her adımda ilgili kontroller, sonda bütün testler. Temiz ana dal aynı tabandaysa ff-only uygula. Başarısız ağacı koru.
- Mevcut panel yalnız kendi deposunda çalışır. Panelin bu iş için seçilmesi halinde Conductor tek bir JSON planını stdin üzerinden scripts/submit.py istemcisine verir. Salt okuma varsayılandır. --write yalnız izinli yazma ve otomatik inceleme için kullanılır. Hazır plan ve model seçimi için [kılavuz](../../../Docs/Orchestra/Kullanim.md). Donanım kapasitesi ve yazma izinlerini koru. Bağımsız süreçleri birkaç saniye arayla başlat. Komut ilerlemesi, son olay ve süreç durumunu birlikte incele. Sessizlik tek başına ölüm kanıtı sayılmaz.
- turn.failed, hata, eksik sonuç, bozuk akış, zaman aşımı veya sandbox hatasında kısmi farkları incele. Kör tekrar yok. Yalnız sahip olduğun hâlâ çalışan süreci durdur. Devam gerekiyorsa aynı dizinde `$followup | codex exec --skip-git-repo-check -s read-only -m gpt-6.2-sol -c model_reasoning_effort=medium --json resume <thread-uuid> -` kullan. --last paralel işte yanlış oturumu seçebilir. Örnek aynı Sol medium okuma işine aittir. Özgün model, efor ve sandbox değerlerini açıkça eşleştir ve devamda tekrar doğrula. Güvenli sandbox kanıtı yoksa araç çalıştırma, kısıtlı yeni süreç aç. Geçici panel oturumu sürdürülemez.
