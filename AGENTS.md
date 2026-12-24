# Ancalimon AI Lab

Bu depo Lab, Fleet ve Orchestra kodunun tek yetkili kaynağıdır. Ana dal ve GitHub deposu `enverkorkmaz/AncalimonAILab`. Eski AncalimonAgentPanel deposu tarihsel kaynaktır. Yeni geliştirmeyi burada yürüt. Kullanıcı değişikliklerini ve Git geçmişini koru.

- Görevleri Codex başlatır. Skills/ancalimon-orchestra Conductor kararını yönlendirir. telemetry.py yalnız ölçer. server.py ve Lab/Backend/api.py loopback 8742 üzerinde gözlem sunar. HTTP üzerinden AI, Git, kontrol veya otomatik yayın açma. Fleet yürütme kodu çevrimdışı uyumluluk içindir.
- Yeni delegasyonlarda yalnız bağımsız codex exec süreçleri ve doğrulanmış model/efor kullan. Claude Code istisnası: kullanıcı `/ancalimon-orchestra-claude` komutunu çağırırsa o oturum, bu beceriye göre açık `model` ile Claude alt ajanları kullanabilir ve gerçek modeli `check_models.py` ile doğrular. Codex oturumlarının kuralı değişmez. Basit işi doğrudan yap. Mevcut beş dosyalık Fleet yazma sınırını koru.
- Lab hakkında planlamadan önce izin varsa `py -3.12 D:/codex/AncalimonAILab/Brain/beyin.py note-read knowledge/concepts/ancalimon-ai-lab.md | py -3.12 Skills/ancalimon-orchestra/scripts/brain_view.py` ile güncel kararları oku. Dizinden ilgili kararları --section N ile doğrula. Eksikse tam JSON’u yerelde incele. Başka kurulumda `AVENOX_BEYIN_CLI` kullan. Doğrulanmış kararları kaynak ve gerçek test kanıtıyla özel kasaya note-read/note-edit ve receipt kullanarak kaydet.
- Brain, `.runtime`, Codex oturumları, ayarlar, günlükler ve kişisel veri yerel kalır. Bunları commit veya push yapma. Eski Panel'i silme veya arşivleme kararı kullanıcıya aittir.
- Yerel checkpoint için [Orchestra akışını](Skills/ancalimon-orchestra/references/operasyon.md#yerel-checkpoint) izle. Luna ve Sol dosyaları hazırlar. Doğrulama ve Git commit işlemi Conductor sorumluluğundadır. Her çalışan adımı kota bitmeden kaydet.
- Kontroller: kökte `npm ci`, `npm run build`, `py -3.12 -m unittest discover`, `node Tests/smoke.cjs`. Yerel arayüz `http://127.0.0.1:8742`.

## Gözlem sürümü

SQLite yolunu ve geçmişi koru. Değişiklikten önce SQLite backup al. Yalnız izinli kimliklerle çalış. [Güncel sözleşme](Docs/Gozlem-v1.1.md) ve [kurulum](KULLANIM.md) geçerlidir. v0.2 belgeleri ve ilk v0.3 planı tarihsel kayıtlardır.
