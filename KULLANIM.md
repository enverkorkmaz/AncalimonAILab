# Ancalimon AI Lab v0.2

Kökte `npm run build` ardından `Baslat.cmd` çalıştırın. [Overview](http://127.0.0.1:8741/#/overview) açılır. Tek yerel sunucu kullanın. Sürüm değişiminde çalışan görevler bittikten sonra eski sunucuyu kapatın.

## Yeni görev

1. Üst çubuktan **Yeni görev** açın. Lab veya depodaki OkxWaveLab kopyasını seçin. Dış proje dizinleri ve kasa çalışma alanı olarak kabul edilmez.
2. Hedefi ve kabul ölçütlerini girin. Görev 3–64.000 karakterdir. Stdin, Windows komut satırı sınırını aşmadan iletir. Üst sınır SQLite, SSE ve model bağlamına giden metni sınırlar.
3. Orchestra odaklı işi kendisi yanıtlayabilir. Bağımsız salt okunur işler için plan verirse Fleet yürütür. Direct Agent tek oturum açar. Seçenekler yerel Codex kataloğu ve Lab desteğinin kesişimidir.
4. Varsayılan salt okunur. Lab'da kontrollü yazma seçilirse tek dosya ve tek oturum kullanılır. Manuel seçimde Git dalı ve aday SHA korunur. Ajan detayında dalı bulun, farkı inceleyin ve temiz main üzerinde onayladığınız SHA için `git merge --ff-only <SHA>` çalıştırın. Otomatik seçimde testler ve taban denetimi sonrası Fleet bunu yapar. Push yoktur.
5. Brain okuması ajan talimatıdır. İşletim sistemi düzeyinde kasa izolasyonu sağlamaz. Sonuç kaydı ayrıca seçilir. Başarılı araştırma veya otomatik birleşim sonrası Fleet görevinde doğruladığınız bulguyu ve kaynak adını yazın. Köprü, geri okuma ve makbuz doğrulanır. Ham çıktı aktarılmaz. Manuel dal beklerken yayın yoktur.

## Gezinme

`#/orchestra` içinde oturum seçin. `#/fleet/history` tekrar oynatır. `#/fleet/41/detail/1/logs` örneğinde 41 görev, 1 ajan kimliğidir. Son bölüm commands, diff veya tests olabilir. Fark ve testler görev genelindedir. `#/brain`, `#/telemetry`, `#/projects`, `#/research` ve `#/settings` doğrudan açılabilir.

## Manuel Fleet


Windows üzerinde [yerel paneli aç](http://127.0.0.1:8741). Sunucu kapalıysa Baslat.cmd ile başlat. Aynı anda tek sunucu çalıştır. Komut penceresinde Ctrl+C servisi durdurur.

- Manuel Fleet menüsünde ekip modu varsayılandır. Ana ajan kapsamı değerlendirerek bir veya daha fazla bağımsız görev tanımlar. Her görev ayrı kota kullanır. [Sınırlar ve kuyruk](README.md#manuel-fleet-ve-kapasite). Seçimi kaldırarak tek ajan çalıştırabilirsin. Tek seferde bir ana görev kabul edilir. Çalışma klasörü Ancalimon AI Lab ana deposudur.
- Haritadaki rolü veya grafik açıklamasını seçerek olayları süz. Sağdaki kartlar görev, komutlar ve tam raporu açar. Grafik son 60 saniyede saniye başına olay sayısını gösterir. Alt şeritler ajan çalışma aralıklarıdır. Çizginin sıfırda olması ajanın kapandığı anlamına gelmez.
- Geçmiş ekranında her görev kendi süresine ölçeklenir. İlk kayıttan bugüne oynatma, panelin SQLite kayıtlarını sırayla açar. Bekleme aralarını atlar. Olay zamanı kaydırıcısı ve duraklatma tek görev içinde çalışır. Harici oturumlar ve panel kurulmadan önceki çalışmalar dahil değildir.
- Olay günlüğü komutları ve çıkış kodlarını gösterir. Rapor kartı tam yanıtı açar. Tamamlandı durumu CLI çalışmasının bittiğini gösterir. Ajanın iddiaları ayrıca doğrulanmalıdır.
- Tekrar oynat, kayıttaki olayları 850 ms arayla gösterir. Yeni bir istek göndermez. Sayacı olayların gerçek zaman damgaları belirler.
- Son 20 görev kenar çubuğunda, tüm görevler Geçmiş ekranında görünür. Her görevde son 500 olay saklanır. SQLite geçmişi .runtime/fleet.db dosyasında yerel olarak saklanır. Bu dizini paylaşma. İstemlere özel bilgi yazma. Maskeleme sınırlıdır. Codex CLI model erişimi için ağ kullanır.
- Çalışan ajan ayrıntısından desteklenen süreci durdurabilir, uygun salt okunur oturumu sürdürebilirsiniz. Ana çalışma süre sınırı süreç başına 10 dakikadır.

## AncalimonBrain (AvenoxBeyin V3)

Yazma modunda otomatik kayıt varsayılan olarak kapalı. Manuel Fleet formundan açılabilir. Başarılı birleşimden sonra ana ajan ayrı bir salt okunur Codex oturumunda her katkıyı doğrular. Bu ek inceleme de kota kullanır. İnceleme sırasında ilgili kaynaklar, Git farkları ve atamalar Codex tarafından işlenir. Kasa notuna kısa katkı özetleri, dosya adları, commit kimlikleri, test özeti ve öğrenilen bilgi yazılır.

Sol menüdeki AvenoxBeyin bölümünden bu panelin kayıtlarını açın. Not içeriği, SHA ve makbuz kayıt anındaki kopyadır. Fleet kayıtları sekmesi panelin katkılarını gösterir. Bilgi haritası ve Son kayıtlar sekmeleri doğrudan yetkili Brain kaynaklarını okur. Başarısız incelemede veya köprü sorunu olduğunda ana dal korunur. Kayıt gerekçesini okuyup Yeniden dene ile işlemi tekrarlayabilirsiniz. Yarım kalan kayıtlar servis açılışında sürdürülür. Önceki sürümün uygun görevlerinde İncele ve kaydet seçeneği vardır.

Varsayılan CLI yolu D:/codex/AncalimonAILab/Brain/beyin.py. Başka bir kurulumda AVENOX_BEYIN_CLI değişkenini mutlak yola ayarlayın. Projenin resmi Codex köprüsüne bağlı olması gerekir. Köprü oturumu, yazma kanıtı ve geri okunan içerik doğrulanmadan kayıt başarılı sayılmaz.

## Kod yazma
Manuel Fleet ekranında ekip ve kod yazma seçeneklerini işaretleyin. İzinli dosyalarda yapılacak somut değişiklikleri tanımlayın. Kapsam main.tsx, Fleet.tsx, style.css, fleet.css ve server.py ile sınırlıdır. Her ajan tek bir dosyada çalışır. Otomatik izin incelemesi kullanılır. Yalnız güvendiğiniz görevleri çalıştırın.

Ana denetleyici temiz main dalını temel alır. Her çalışma alanından gelen farkları denetler, ayrı ayrı commit eder ve geçici dalda birleştirir. Git farkı, Python sözdizimi, TypeScript, Vite ve Edge arayüz testleri geçerse main yalnız ileri alınır. Bu kontroller her özelliğin işlevsel doğruluğunu garanti etmez. Testler başarısız olursa inceleme için çalışma alanları korunur. Panel yayını ve GitHub push ayrı işlemlerdir. Birleştirme sonrası npm run build çalıştırın. Sunucu kodu değiştiyse servisi yeniden başlatın.

## Kurulum ve geliştirme

Python 3.12, Node.js 24 ve oturumu açılmış Codex CLI ile proje kökünde çalıştır.

```powershell
python -m pip install -r requirements.txt
npm ci
npm run build
python server.py
```

Lab/Frontend değişikliklerinden sonra npm run build çalıştır. server.py değişiklikleri için servisi yeniden başlat. HTTP ve SSE aynı kaynaktan sunulur. 127.0.0.1:8741 adresini ağ üzerinden paylaşma.

## Ancalimon Orchestra v1.0

Sol menüde Telemetri, GET /telemetry verisini gösterir. Lab içinde ana Codex oturumundan `py -3.12 telemetry.py --project Orchestra` ile yerel örneği güncelleyin. Terminalde gerçek oturum UUID için --session kullanın. --detail oturumları, --history SQLite geçmişini getirir. Ham istem ve çıktı telemetriye taşınmaz. Eski panelin kendi kayıtları yerel ve özel kalmalıdır.

POST /runs için isteğe bağlı model, effort ve conductor (UUID) alanları vardır. parallel=true ile plan={reason, lanes} gönderilirse planlayıcı atlanır. Her görev role, task, model ve effort, yazmada ayrıca file içerir. conductor ile başlatılan görevler kalıcı Codex oturumu açar ve model ile eforu yerel turn_context üzerinden doğrular. Bağımsız eski panel modu geçicidir. Lab kılavuzu Docs/Orchestra/Kullanim.md içindedir.

## Canlı AncalimonBrain bilgi merkezi

Sol menüden **AncalimonBrain** bölümünü açın. Bilgi haritasında kaynak arayın, not seçin, gelen ve giden gerçek Markdown bağlantılarını gezin. Son kayıtlar son 365 günün en yeni 100 kabul edilmiş makbuzunu, kaynakları ve yazım kanıtı durumunu gösterir; yazım kanıtı olgunun doğruluğunu tek başına kanıtlamaz. Fleet kayıtları mevcut görev katkısı ekranıdır. Görünüm açılışta ve 30 saniyede bir yenilenir; Yenile düğmesi de kullanılabilir.

`Lab/Backend/Brain/brain_view.py`, kurulu Brain v3.29.0'ın kaynak filtresi, frontmatter ve bağlantı ayrıştırıcısı ile salt okunur receipt okuyucusunu kullanır. `knowledge/`, `notes/` ve güncel devir kaynaklarının özel/erişilemez kayıtları dışlanır. Kaynak gövdesi, göreli yol ve SHA-256 yalnız yerel `127.0.0.1:8741` tarayıcısına mevcut panel anahtarı ile sunulur. Brain runtime yoksa bağlantı hatası gösterilir. Kasa ve SQLite verileri kod deposuna kopyalanmaz.
