# Ancalimon AI Lab

Kişisel yapay zekâ laboratuvarı · v0.1 · 22 Aralık 2026

Bu depoda ajanların birlikte kod geliştirmesini, sonuçların sınanmasını ve doğrulanmış bilginin sonraki oturumlarda kullanılmasını araştırıyorum.

## Bileşenler

| Bileşen | Bu sürümdeki kapsam |
| --- | --- |
| [AncalimonFleet v0.6](Projects/AncalimonAgentPanel/) | Windows üzerinde yerel Codex paneli, paralel görevler, Git worktree ve test akışı. Orchestra telemetrisi ve model seçimi. [Kaynak sürüm 399c5f5](https://github.com/enverkorkmaz/AncalimonAgentPanel/commit/399c5f5a4e6c2cafc5a52ffbb8f40fe0cca2fd3c). |
| [OkxWaveLab](Projects/OkxWaveLab/) | Geliştirme aşamasındaki analiz uygulaması. Kaynak sürüm c378b49. Veri, pivot, harmonic ve web bileşenleri henüz bu sürüme girmediği için sunucu çalışmaz. |
| [Ancalimon Orchestra v1.0](Skills/ancalimon-orchestra/SKILL.md) | Birincil Codex orkestrasyon becerisi. Önceki beceriler uyumluluk için korunuyor. |
| AncalimonBrain | Yerel hafıza katmanı [AvenoxBeyin v3.29.0](https://github.com/avenoxai/avenoxbeyin/releases/tag/v3.29.0) kullanır. Kişisel kasa ayrı tutulur. |

## Kullanım

Yeni çağrı `$ancalimon-orchestra`. Yerel Lab düzeni, bağımsız Codex süreçleri ve SQLite ölçümleri için [kılavuz](Docs/Orchestra/Kullanim.md), [mimari](Docs/Orchestra/Mimari.md), [doğrulama raporu](Docs/Orchestra/Test-Benchmark.md) ve [kaynaklar](Skills/ancalimon-orchestra/UPSTREAM.md).

[Fleet kullanım kılavuzu](Projects/AncalimonAgentPanel/KULLANIM.md) bağımsız panel deposu içindir. Panelin yazma modu kendi Git kökünü bekler. Bu birleşik kopyadan çalıştırmak için panel klasörünü ayrı bir Git deposunda kullanın. Otomatik hafıza kaydı varsayılan olarak kapalıdır.

Bu depo seçilmiş kaynakların anlık kopyasıdır. Alt projelerin geçmişi, yerel oturumlar, kullanıcı ayarları, özel arşivler ve henüz commit edilmemiş çalışmalar dahil değildir.

[İlk dört hafta ve 90 günlük yol haritası](Docs/ROADMAP.md)
