# Ancalimon AI Lab v0.2

Windows üzerinde yerel geliştirme laboratuvarı. Overview son işleri, etkin oturumları, kota ve bağlantıları gösterir. Yeni görev Orchestra ile açılır. Direct Agent tek oturum, Manuel Fleet teknik planlama ve çoklu yazma içindir. Atlas, Brain ve Telemetry aynı uygulamada bağımsız sayfalardır.

[Mimari ve teslim](Docs/Teslim-v0.2.md) · [Görev başlatma](KULLANIM.md)

## Başlarken

Git, Python 3.12, Node.js 24, Microsoft Edge ve oturumu açık Codex CLI gerekir. Lab ana deposunun kökünde çalıştırın. Yazma modu için temiz bir main dalı ve Git kullanıcı bilgisi gerekir.

```powershell
python -m pip install -r requirements.txt
npm ci
npm run build
python server.py
```

[Paneli aç](http://127.0.0.1:8741) · [Kullanım ve sınırlar](KULLANIM.md)

## Manuel Fleet ve kapasite

[Avenox Codex Fleet](https://github.com/avenoxai/avenoxskills/blob/33f72d428425638db77a617c72a15bdb22083da5/skills/codex-fleet/SKILL.md) çalışma yöntemini tanımlar. Panel mevcut Codex CLI süreçlerini yönetir. Yeni bir yürütme servisi gerektirmez. CLI her iş için ayrı oturum açar. Planlama ve tekli çalışmanın varsayılanı gpt-6.2-sol. Model ve efor formdan seçilebilir. Alt ajanlar için seçim plan içindedir. İsteğe bağlı hafıza incelemesi gpt-6.3-astra kullanır. Basit taramalarda low, rutin işlerde medium, hassas görevlerde high kullanılır. Fast istenmez.

FLEET_MAX_LANES toplam alt görev üst sınırıdır (1–20, varsayılan 20). Yazma modunda ayrıca beş izinli dosya sınırı vardır. FLEET_CONCURRENCY eşzamanlı süreç tavanıdır (1–20, varsayılan 6). Windows üzerinde işlemci sayısından bir çekirdek ve kullanılabilir RAM’den 2 GiB ayrılır. Kalan her GiB için en çok bir süreç hesaplanır, en az biri başlatılır. Bu değer tahminidir. Telemetri son eşitlenen kota örneğini gösterir. Kota yürütme sınırı belirlemez. Süreçler en az iki saniye aralıkla başlar. Dört dakika sessizlik veya on dakika toplam sürede süreç durur. Hata sonrası bekleyen işler başlamaz. Başarısız çalışma alanları inceleme için korunur.

## Manuel Fleet çalışma biçimi

- Tek ajan ve paralel inceleme seçenekleri salt okunur çalışır.
- Kod yazma seçeneğinde ajanlar aynı başlangıç commit’inden ayrı Git çalışma alanlarına ayrılır. Her biri farklı bir kaynak dosyasına sahiptir. Codex otomatik izin incelemesi açıktır.
- Python denetleyicisi her ajanın dosya kapsamını doğrular, geçici dalda her commit’i sırayla test eder ve test edilen sürümü temiz main dalına alır. Uzak depoya kendiliğinden gönderim yapılmaz.
- Git çalışma alanları bir güvenlik sınırı sağlamaz. Yalnız güvendiğiniz görevleri gönderin. Paneli internete açmayın. İstemler, günlükler ve kod farkları yerel .runtime dizininde kalır. Codex CLI, model erişimi için ağ kullanır.

## Kontroller

```powershell
python -m unittest discover
npm run build
node Tests/smoke.cjs
```

Tarayıcı testi örnek görev verisi ile çalışır. Codex oturumu açmaz. Canlı bir yazma görevi planlama ve her dosya için ayrı bir Codex oturumu kullanır. İsteğe bağlı hafıza kaydı, başarılı birleşimden sonra ayrı bir doğrulama oturumu kullanır. AncalimonBrain bölümünde ajan katkıları, doğrulanmış not ve makbuz bilgileri görünür.


## Merkezi mimari

| Bileşen | Sorumluluk |
|---|---|
| Lab | Tek Git deposu ve merkezi React/FastAPI yönetim arayüzü. |
| Fleet v0.6 | Codex süreçleri, görev geçmişi, Git worktree, birleştirme ve testler (`server.py`, `Lab/Backend/Fleet/integration.py`). |
| Orchestra v1.0 | İş bölümü, model/efor seçimi ve yerel ölçüm (`Skills/ancalimon-orchestra`, `telemetry.py`). |
| Brain v3.29.0 | Harici özel AvenoxBeyin kasası, yalnız doğrulanmış kayıt köprüsü (`Lab/Backend/Brain/memory.py`). |
| OkxWaveLab | `Projects/OkxWaveLab` tarihsel geliştirme kopyası; henüz çalışır pilot değildir. |

Ana çalışma kökü `D:/codex/GitHub/AncalimonAILab`. Eski Panel deposu geçmiş için korunur. Lab'in `main` dalı iki deponun özgün commit geçmişlerini içerir. Önceki görsel prototip Git geçmişinde `dd71c51` ile erişilebilir. Merkezi arayüz Overview ile açılır ve Atlas temalarını korur.

Yerel `.runtime` verileri, Codex kayıtları ve özel Brain kasası Git dışında kalır. Başka kasa konumunda `AVENOX_BEYIN_CLI` ortam değişkenini ayarlayın. [Orchestra kılavuzu](Docs/Orchestra/Kullanim.md) · [Güncel kapsam](Docs/ROADMAP.md) · [Entegrasyon kaydı](Docs/INTEGRATION.md).

## Ancalimon Orchestra v1.0

Sol menüde Telemetry, GET /telemetry verisini gösterir. Lab içinde ana Codex oturumundan `py -3.12 telemetry.py --project Orchestra` ile yerel örneği güncelleyin. Terminalde gerçek oturum UUID için --session kullanın. --detail oturumları, --history SQLite geçmişini getirir. Ham istem ve çıktı telemetriye taşınmaz. Eski panelin kendi kayıtları yerel ve özel kalmalıdır.

POST /runs için isteğe bağlı model, effort ve conductor (UUID) alanları vardır. parallel=true ile plan={reason, lanes} gönderilirse planlayıcı atlanır. Her görev role, task, model ve effort, yazmada ayrıca file içerir. conductor ile başlatılan görevler kalıcı Codex oturumu açar ve model ile eforu yerel turn_context üzerinden doğrular. Yeni panel oturumları kalıcıdır. Önceki geçici kayıtlar sürdürülemez. Lab kılavuzu Docs/Orchestra/Kullanim.md içindedir.

## v0.6 Canlı takip ve süreç denetimi

Telemetri açıkken kayıtlı Orchestra grupları her beş saniyede artımlı olarak güncellenir. Conductor grubu başta telemetry.py ile kaydedilir. Bağımsız CLI ajanının thread.started UUID'si alınır alınmaz --child UUID ile bağlanır. Harici süreçler gözlem kapsamındadır.

Ajan ayrıntısında Durdur panelin başlattığı ve hâlâ yaşayan süreçlere uygulanır. Windows süreç ağacı taskkill ile sonlandırılır. Kullanıcının durdurduğu görev, otomatik birleşime uygun değildir. Diğer bağımsız ajanlar çalışmayı sürdürebilir.

Oturumu sürdür, bitmiş veya durdurulmuş kalıcı salt okunur panel oturumunun UUID, model ve eforunu doğrular ve yeni run kaydında aynı Codex oturumunu açar. Önceki geçici oturumlar, harici süreçler ve yazma oturumları bu butondan sürdürülemez. Yazma kurtarma işlemi için korunmuş worktree ve kapsamı ayrıca doğrulayın. Sunucu yeniden başlamış ve süreç çıkışı kanıtlanmamışsa devam güvenli kabul edilmez.

## Canlı AncalimonBrain bilgi merkezi

Sol menüden **AncalimonBrain** bölümünü açın. Bilgi haritasında kaynak arayın, not seçin, gelen ve giden gerçek Markdown bağlantılarını gezin. Son kayıtlar son 365 günün en yeni 100 kabul edilmiş makbuzunu, kaynakları ve yazım kanıtı durumunu gösterir; yazım kanıtı olgunun doğruluğunu tek başına kanıtlamaz. Fleet kayıtları mevcut görev katkısı ekranıdır. Görünüm açılışta ve 30 saniyede bir yenilenir; Yenile düğmesi de kullanılabilir.

`Lab/Backend/Brain/brain_view.py`, kurulu Brain v3.29.0'ın kaynak filtresi, frontmatter ve bağlantı ayrıştırıcısı ile salt okunur receipt okuyucusunu kullanır. `knowledge/`, `notes/` ve güncel devir kaynaklarının özel/erişilemez kayıtları dışlanır. Kaynak gövdesi, göreli yol ve SHA-256 yalnız yerel `127.0.0.1:8741` tarayıcısına mevcut panel anahtarı ile sunulur. Brain runtime yoksa bağlantı hatası gösterilir. Kasa ve SQLite verileri kod deposuna kopyalanmaz.
