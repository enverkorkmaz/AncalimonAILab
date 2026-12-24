# v0.3 yön değişikliği · Orchestra v1.1

Güncel ürün kararı gözlem ve ölçüm. [Teslim kaydı](Gozlem-v1.1.md) ve [önceki plan](Uygulama-Plani-v0.3.md).

| Önceki madde | Güncel karar |
|---|---|
| LAB-301 | HTTP ve SQLite ayrıldı. Eski yürütücü yalnız çevrimdışı uyumlulukta kaldı. |
| LAB-302 | Görev kurtarma ve süreç yönetimi Codex'te. Panel başlangıçta süreç ve yayın sürdürmez. |
| LAB-303 | Beyan, gerçek turn_context, üst oturum ve sayaç kaynağı ayrı. |
| LAB-304 | Brain salt okunur. Kalıcı yazım Beyin CLI ve makbuz gerektirir. |
| LAB-305 | Tüm geçmişe filtre, tekil sayaç ve API sayfalaması uygulandı. |
| LAB-306–307 | Panelde çok adımlı yürütme ve manuel Git onayı kapsamdan çıktı. |
| LAB-308–310 | Projeler kayıtlı proje kodlarıyla, beceriler fiziksel kaynaklarla görünür. Otomatik araştırma yok. |

## Sonraki öneriler

1. Büyük geçmişte tam listeyi taşımanın maliyetini ölçün. Gerektiğinde arayüzü mevcut API sayfalamasına bağlayın.
2. Çelişkili rollout kopyalarını kullanıcı incelemesine açın. Sessiz seçim yapmayın.
3. Eski Fleet yürütücüsü 24 Aralık 2026'da kaldırıldı. Tarihsel görev, makbuz ve telemetri çıktıları kaldırma öncesiyle aynı doğrulandı. Kaynak için `19671c7` commit'ine bakın.
4. Açık onayla aynı commit ve kabul şartlarında sınırlı, eşlenmiş model denemeleri yapın. Sonuca göre rol tablosunu güncelleyin.
