# Ancalimon AI Lab

Kişisel yapay zekâ laboratuvarı · v0.1 · 21 Aralık 2026

Bu depoda ajanların birlikte kod geliştirmesini, sonuçların sınanmasını ve doğrulanmış bilginin sonraki oturumlarda kullanılmasını araştırıyorum.

## Bileşenler

| Bileşen | Bu sürümdeki kapsam |
| --- | --- |
| [AncalimonFleet v0.5](Projects/AncalimonAgentPanel/) | Windows üzerinde yerel Codex paneli, paralel görevler, Git worktree ve test akışı. Kaynak sürüm 76167f3. |
| [OkxWaveLab](Projects/OkxWaveLab/) | Geliştirme aşamasındaki analiz uygulaması. Kaynak sürüm c378b49. Veri, pivot, harmonic ve web bileşenleri henüz bu sürüme girmediği için sunucu çalışmaz. |
| [Skills](Skills/) | [Avenox Codex Fleet](https://github.com/avenoxai/avenoxskills/tree/main/skills/codex-fleet) ve Antigravity Fleet çalışma yöntemleri. |
| AncalimonBrain | Yerel hafıza katmanı [AvenoxBeyin v3.29.0](https://github.com/avenoxai/avenoxbeyin/releases/tag/v3.29.0) kullanır. Kişisel kasa ayrı tutulur. |

## Kullanım

[Fleet kullanım kılavuzu](Projects/AncalimonAgentPanel/KULLANIM.md) bağımsız panel deposu içindir. Panelin yazma modu kendi Git kökünü bekler. Bu birleşik kopyadan çalıştırmak için panel klasörünü ayrı bir Git deposunda kullanın. Brain bağlantısı olmayan kurulumda otomatik hafıza kaydını kapatın.

Bu depo seçilmiş kaynakların anlık kopyasıdır. Alt projelerin geçmişi, yerel oturumlar, kullanıcı ayarları, özel arşivler ve henüz commit edilmemiş çalışmalar dahil değildir.

[İlk dört hafta ve 90 günlük yol haritası](Docs/ROADMAP.md)
