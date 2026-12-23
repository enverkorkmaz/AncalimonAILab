> Tarihsel belge. Panel yürütme akışı kaldırıldı. Güncel [gözlem sözleşmesi ve kabul kaydı](../Gozlem-v1.1.md) geçerlidir.

# Ancalimon Orchestra v1.0 kullanımı

> v0.2 merkezi başlatıcı için [güncel akış](../../KULLANIM.md). Aşağıdaki panel planlayıcısı Manuel Fleet modunda korunur.

Yeni Codex oturumunda `$ancalimon-orchestra` yazıp görevi ekleyin. Örneğin `$ancalimon-orchestra Fleet’in testlerini incele, gereksiz delegasyon yapmadan en önemli eksikliği gider ve doğrula.` Ana oturum seçimini kullanıcı yapar. Kurulumdaki eski açık oturumun listesi yenilenmeyebilir.

## Ölçüm

Lab kökünde PowerShell örneği. İlk komut mevcut Codex oturumunda çalışır. Oturum dışında gerçek --session UUID gerekir. Proje kodu hassas bilgi içermeyen kısa bir etiket olmalı.

~~~powershell
$meter = 'D:/codex/GitHub/AncalimonAILab/telemetry.py'
py -3.12 $meter --project Orchestra
py -3.12 $meter --detail
py -3.12 $meter --history --detail
~~~

Bağımsız süreç için thread.started UUID’sini $thread değişkenine koyun. `py -3.12 $meter --child $thread --mark $thread --expect gpt-6.2-sol medium` ile kaydı bağlayıp son turn_context çiftini sınayın. Eşleşmezse entegrasyonu durdurun. Bir sonraki okumada --child gerekmez. --discover geçmiş iç içe oturumları üst kimliğinden bulur. Her çağrıda kullanılmaz. --tests passed, --decision accepted, --outcome error ve --retries 1 yalnız karşılığı kanıtlıysa kullanılır. --mark olmadan ana oturuma uygulanır. --history salt okur.

## Panel

[Baslat.cmd](../../Baslat.cmd) yerel sunucuyu açar. [Yerel panel](http://127.0.0.1:8741) yalnız kendi makinenizde çalışır. Kod değişimlerinde Lab ana deposunun kökünde npm run build çalıştırın. Eski servis açıkken ikinci kopya başlatmayın. Otomatik hafıza isteğe bağlı olduğu için yeni görevlerde kapalı.

Telemetri sekmesinde zaman damgasını, yenilenmeyi, model ve efor toplamlarını kontrol edin. Görev kimliği veya proje arayın. Ayrıntı satırından süreyi ve doğrulanmış model işaretini okuyun. Bu görünüm açıkken beş saniyede bir yerel DB görüntüsü alınır. Conductor JSONL güncellemesi için ölçüm komutunu çağırır. Deneme verisi yalnız smoke.cjs içinde kullanılır.

## Mevcut Fleet ile hazır plan

Panel çalışıyorsa aşağıdaki komut **gerçek abonelik kullanan** tek bir salt okunur ajan başlatır. Kendi görev metninizle kullanın. JSON girişinde sır veya özel veri olmamalı. Yalnız panel deposundaki işler içindir.

~~~powershell
'{"reason":"Süre denetimi","lanes":[{"role":"Okuma","model":"gpt-6.2-sol","effort":"medium","task":"server.py içindeki zaman aşımı yollarını incele. Dosya değiştirme. İki süreyi ve hata davranışını bildir."}]}' | py -3.12 Skills/ancalimon-orchestra/scripts/submit.py
~~~

Dönen sayı Fleet görev kimliğidir. Panelden ve --detail üzerinden izleyin. İstemci yalnız yerel /events anahtarını bellekte kullanır. Otomatik retry yapmaz. Zaman aşımında yeniden göndermeden önce görev geçmişine bakın. Hazır planda ek planlayıcı çağrısı yoktur. Uygulama yetkisi, otomatik izin incelemesi ve temiz main varsa --write ile her ajana farklı file verilebilir. İzinli dosyalar main.tsx, Fleet.tsx, style.css, fleet.css ve server.py. Diğer projelerde [bağımsız CLI tarifi](../../Skills/ancalimon-orchestra/references/operasyon.md) geçerlidir.

Panelin normal formunda tekli veya planlayıcı modelini seçebilirsiniz. Panelin yeni oturumları kalıcıdır. Model kanıtı gereken Orchestra işinde conductor ile hazır plan veya kayıtlı CLI kullanın. Kalıcı CLI kendi yerel oturum geçmişini tutar. Paylaşmayın.
