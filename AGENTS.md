# Ancalimon AI Lab

Bu depo Lab, Fleet ve Orchestra kodunun tek yetkili kaynağıdır. Ana dal ve GitHub deposu `enverkorkmaz/AncalimonAILab`. Eski AncalimonAgentPanel deposu tarihsel kaynaktır. Yeni geliştirmeyi burada yürüt. Kullanıcı değişikliklerini ve Git geçmişini koru.

- Fleet mevcut `server.py` ve `integration.py` ile yerel Codex süreçlerini, Git worktree ve testleri yönetir. Orchestra `Skills/ancalimon-orchestra` ile iş bölümü/model seçimi yapar ve `telemetry.py` ölçer. Brain özel harici kasadır; `memory.py` doğrulanmış kayıt köprüsüdür; `brain_view.py` gerçek Brain kaynak ve makbuzlarını salt okunur yerel arayüze sunar.
- Yeni delegasyonlarda yalnız bağımsız codex exec süreçleri ve doğrulanmış model/efor kullan. Basit işi doğrudan yap. Mevcut beş dosyalık Fleet yazma sınırını koru.
- Lab hakkında planlamadan önce izin varsa `py -3.12 D:/codex/AncalimonAILab/Brain/beyin.py note-read knowledge/concepts/ancalimon-ai-lab.md` ile güncel kararları oku. Başka kurulumda `AVENOX_BEYIN_CLI` kullan. Doğrulanmış kararları kaynak ve gerçek test kanıtıyla özel kasaya note-read/note-edit ve receipt kullanarak kaydet.
- Brain, `.runtime`, Codex oturumları, ayarlar, günlükler ve kişisel veri yerel kalır. Bunları commit veya push yapma. Eski Panel'i silme veya arşivleme kararı kullanıcıya aittir.
- Yerel checkpoint için [Orchestra akışını](Skills/ancalimon-orchestra/references/operasyon.md#yerel-checkpoint) izle. Luna ve Sol dosyaları hazırlar. Doğrulama ve Git commit işlemi Conductor veya Fleet denetleyicisindedir. Her çalışan adımı kota bitmeden kaydet.
- Kontroller: kökte `npm ci`, `npm run build`, `py -3.12 -m unittest discover`, `node smoke.cjs`. Yerel arayüz `http://127.0.0.1:8741`.
