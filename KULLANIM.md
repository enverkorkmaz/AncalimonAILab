# Avenox Fleet v0.1

Windows üzerinde [yerel paneli aç](http://127.0.0.1:8741). Sunucu kapalıysa Baslat.cmd ile başlat. Aynı anda tek sunucu çalıştır. Komut penceresinde Ctrl+C servisi durdurur.

- Yeni görev menüsü gerçek bir salt okunur Codex oturumu başlatır ve Codex kotasını kullanır. Tek seferde bir iş kabul edilir. Ajanın çalışma klasörü AvenoxFleet'tir.
- Olay günlüğü komutları ve çıkış kodlarını gösterir. Rapor kartı tam yanıtı açar. Tamamlandı durumu CLI çalışmasının bittiğini gösterir. Ajanın iddiaları ayrıca doğrulanmalıdır.
- Tekrar oynat, kayıttaki olayları 850 ms arayla gösterir. Yeni bir istek göndermez. Sayacı olayların gerçek zaman damgaları belirler.
- Son 20 görev ve görev başına en fazla 120 son olay panelde görünür. SQLite geçmişi .runtime/fleet.db dosyasında yerel olarak saklanır. Bu dizini paylaşma. İstemlere özel bilgi yazma. Maskeleme sınırlıdır. Codex CLI model erişimi için ağ kullanır.
- İlk sürümde görev iptali, paralel yazma, başka projeler ve panelden AvenoxBeyin kaydı yoktur. Süre sınırı 10 dakikadır. Servis kapanırsa yarım kalan çalışma yeniden başlatılmaz.

## Kurulum ve geliştirme

Python 3.12, Node.js 24 ve oturumu açılmış Codex CLI ile proje kökünde çalıştır.

```powershell
python -m pip install -r requirements.txt
npm ci
npm run build
python server.py
```

main.tsx ve style.css değişikliklerinden sonra npm run build çalıştır. server.py değişiklikleri için servisi yeniden başlat. HTTP ve SSE aynı kaynaktan sunulur. 127.0.0.1:8741 adresini ağ üzerinden paylaşma.
