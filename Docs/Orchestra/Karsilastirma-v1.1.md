# Orkestrasyon araştırması · 23 Aralık 2026

Kaynaklar tasarım kanıtıdır. Dış komutlar çalıştırılmadı. [Avenox sürüm ve lisans kaydı](../../Skills/ancalimon-orchestra/UPSTREAM.md) ve özgün MIT metni korundu. Aşağıdaki tercihlerin hiçbiri model başarı oranı ölçümü değildir.

## Avenox · topluluk pratiği

| Kaynak | Gözlem ve Lab kararı |
|---|---|
| [Astra](https://github.com/avenoxai/avenoxskills/blob/main/skills/astra-orchestration/SKILL.md) ve [tarihsel Fable](https://github.com/avenoxai/avenoxskills/blob/18e74b8741f851d3362fe00c8f632bec391e947b/skills/fable-orchestration/SKILL.md) | İşin zorluğuna göre katman ve brifing değişir. Astra'ya sınırlar ve hedef, rutin yazıcıya dosya ve sözleşme verilir. Eski model tablosunu kalıcı varsaymadık. |
| [Codex Fleet](https://github.com/avenoxai/avenoxskills/blob/main/skills/codex-fleet/SKILL.md) | Bağımsız süreç, farklı sahipler, yazıcıdan ayrı doğrulama ve birleştirme. Kurulum ve inceleme maliyeti küçük işte gereksiz. Otomatik ekip ve panel yürütmesi elendi. |
| [Handoff](https://github.com/avenoxai/avenoxskills/blob/main/skills/gptpro-handoff/SKILL.md) | Soruyu, eksik bağlamı ve teslim kanıtını bir araya getirmek yararlı. Dış modele aktarım yok. |
| [Limit](https://github.com/avenoxai/avenoxskills/blob/main/skills/limit/scripts/limit.py) ve [Beyin kullanım paneli](https://github.com/avenoxai/avenoxbeyin/blob/main/extras/kullanim-paneli/usage.py) | Pencere, zaman ve kaynak ayrımı ile dosyadan yerel ölçüm benimsendi. Kimlik bilgisi okuma, geniş oturum tarama, yeni sağlayıcı veya servis alınmadı. [Beyin](https://github.com/avenoxai/avenoxbeyin) kalıcı kaynak ve makbuz sahibidir. |

## Üretici belgeleri

- [Codex alt ajanları ve özel TOML rolleri](https://developers.openai.com/codex/subagents/) yerleşik koordinasyon, görev ayrımı ve model yapılandırması sağlar. [Codex kaynak kodu](https://github.com/openai/codex) ile yerel CLI sürümünü ayrı değerlendiriyoruz. Yerleşik ajanlar izleme yükünü azaltabilir. Bağımsız exec açık brifing, izin, efor ve UUID kontrolünü kolaylaştırır. Yeni süreç bağlamı ve ebeveyn bağını bildirme yükü doğurur. Kullanıcı kararıyla yalnız exec çalışır.
- [Skills](https://developers.openai.com/codex/skills/) ve [eklenti deposu](https://github.com/openai/plugins) keşif ve gerektiğinde yüklemeyi destekler. Ana beceri kısa, özel işlemler referansta kalır. Yeni eklenti veya kalıcı rol dosyası gerekmedi.
- [Luna model belgesi](https://developers.openai.com/api/docs/models/gpt-6-luna) dar ve yoğun işlerle medium varsayılanını belirtir. Yerel katalog da medium gösterdi. Başlangıç önerisindeki genel high seçimini hassas ayıklamayla sınırladık. Gerçek Codex erişimi ayrı doğrulanır.
- [Claude alt ajanları](https://code.claude.com/docs/en/sub-agents), [beceriler ve batch](https://code.claude.com/docs/en/skills), [komutlar](https://code.claude.com/docs/en/commands) ayrı bağlam ve yetki sınırlarına örnek. Batch'in ayrık çalışma alanları bağımsız dönüşümlere uygun. Ortak şema ve bağımlı uygulama sıralı kalır.
- [Feature Dev](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/feature-dev) keşif, mimari ve incelemeyi ayırır. [Code Review](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/code-review) bağımsız bulguları eler. Her değişiklik için tüm aşamaları ve çoklu hakemi zorunlu kılmadık.
- [Anthropic mühendislik gözlemi](https://www.anthropic.com/engineering/multi-agent-research-system) geniş, ayrıştırılabilir araştırmada paralel bağlamın faydasını ve artan token tüketimini birlikte raporlar. Oradaki maliyet katsayıları Codex kotasına uygulanmadı.

## Superpowers · topluluk pratiği

[Paralel dağıtım](https://github.com/obra/superpowers/tree/main/skills/dispatching-parallel-agents) bağımsız sorun alanlarını ayırır. [Alt ajanlı geliştirme](https://github.com/obra/superpowers/tree/main/skills/subagent-driven-development) taze bağlam ve işin zorluğuna göre model seçimini öne çıkarır. [Plan yazımı](https://github.com/obra/superpowers/tree/main/skills/writing-plans) dosya ve kabul adımlarını belirginleştirir. Bunları kısa brifinge aldık. Her iş için yeni uygulayıcı ve iki inceleme açmak kişisel kullanımda maliyetli.

[İnceleme](https://github.com/obra/superpowers/tree/main/skills/requesting-code-review) başlangıç ve bitiş farkına odaklanır. [Tamamlama öncesi doğrulama](https://github.com/obra/superpowers/tree/main/skills/verification-before-completion) yeni test çıktısı ister. [Sistematik hata ayıklama](https://github.com/obra/superpowers/tree/main/skills/systematic-debugging) yeniden üretme ve kök neden bulmayı öne alır. Uygulamadaki karşılığı eski derlemenin smoke sonucunu ayırmak, sayaç kusurlarını iki tabanda sınamak ve riskli birleştirmeye bağımsız inceleme vermektir.

## Yerel çıkarım

En düşük maliyetli doğru çalışan modeli peşinen bilemeyiz. [Rol tablosu ve örnekler](../../Skills/ancalimon-orchestra/references/roller.md) ölçüm geldikçe değişir. Başarı, toplam token ve kabul edilmiş iş başına tüketim birlikte değerlendirilir. Kaynakların model tercihleri kullanıcı yetkisini, sandbox sınırını veya gerçek turn_context kanıtını değiştirmez.
