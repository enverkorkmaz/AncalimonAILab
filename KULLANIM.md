# Avenox Fleet v0.2

Windows üzerinde [yerel paneli aç](http://127.0.0.1:8741). Sunucu kapalıysa Baslat.cmd ile başlat. Aynı anda tek sunucu çalıştır. Komut penceresinde Ctrl+C servisi durdurur.

- Yeni görev menüsünde ekip modu varsayılandır. Bir Codex ana ajanı iki ayrı görev tanımlar. Plan doğrulandıktan sonra iki bağımsız Codex süreci paralel başlar. Üç oturum da gerçek kullanım kotası harcar. Seçimi kaldırarak tek ajan çalıştırabilirsin. Tek seferde bir ana görev kabul edilir. Çalışma klasörü AvenoxFleet'tir.
- Haritadaki rolü veya grafik açıklamasını seçerek olayları süz. Sağdaki kartlar görev, komutlar ve tam raporu açar. Grafik son 60 saniyede saniye başına olay sayısını gösterir. Alt şeritler ajan çalışma aralıklarıdır. Çizginin sıfırda olması ajanın kapandığı anlamına gelmez.
- Geçmiş ekranında her görev kendi süresine ölçeklenir. İlk kayıttan bugüne oynatma, panelin SQLite kayıtlarını sırayla açar. Bekleme aralarını atlar. Olay zamanı kaydırıcısı ve duraklatma tek görev içinde çalışır. Harici oturumlar ve panel kurulmadan önceki çalışmalar dahil değildir.
- Olay günlüğü komutları ve çıkış kodlarını gösterir. Rapor kartı tam yanıtı açar. Tamamlandı durumu CLI çalışmasının bittiğini gösterir. Ajanın iddiaları ayrıca doğrulanmalıdır.
- Tekrar oynat, kayıttaki olayları 850 ms arayla gösterir. Yeni bir istek göndermez. Sayacı olayların gerçek zaman damgaları belirler.
- Son 20 görev kenar çubuğunda, tüm görevler Geçmiş ekranında görünür. Yeni görevlerde son 500 olay saklanır. SQLite geçmişi .runtime/fleet.db dosyasında yerel olarak saklanır. Bu dizini paylaşma. İstemlere özel bilgi yazma. Maskeleme sınırlıdır. Codex CLI model erişimi için ağ kullanır.
- Görev iptali, paralel yazma, başka projeler ve panelden AvenoxBeyin kaydı yoktur. Süre sınırı süreç başına 10 dakikadır. Servis kapanırsa yarım kalan çalışma yeniden başlatılmaz.

## Kurulum ve geliştirme

Python 3.12, Node.js 24 ve oturumu açılmış Codex CLI ile proje kökünde çalıştır.

```powershell
python -m pip install -r requirements.txt
npm ci
npm run build
python server.py
```

main.tsx ve style.css değişikliklerinden sonra npm run build çalıştır. server.py değişiklikleri için servisi yeniden başlat. HTTP ve SSE aynı kaynaktan sunulur. 127.0.0.1:8741 adresini ağ üzerinden paylaşma.
