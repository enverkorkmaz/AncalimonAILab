# v0.3 · LAB-301–305 doğrulama kaydı

## Başlangıç · 22.12.2026

Temiz main da5b0fb. [Onaylı plan](Uygulama-Plani-v0.3.md). SQLite backup ile Git dışında .runtime/v03/baseline.db oluşturuldu. Ayrı geri yükleme kopyasında integrity_check ok, yabancı anahtar hatası yok. 4 görev, 2 yayın ve 26 oturumun tüm satırları karşılaştırıldı. JSON ve makbuz referansı okundu. Canlı /history alanları id, task, start, end, status ve agents olarak gözlendi.

npm run build, py -3.12 -m unittest discover (55), skill scripts testleri (5) ve node Tests/smoke.cjs geçti. Kurtarma için yeni yazımları durdur, güncel veriyi ayrıca yedekle, da5b0fb sürümünü ve yedek kopyasını izole ortamda aç. Canlı dosyayı eski yedekle değiştirme.
