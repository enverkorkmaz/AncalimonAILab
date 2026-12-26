# Yerel kurulum

Fiziksel Lab deposunda Python 3.12, Git, Node.js ve npm kullanın. Edge yalnız tarayıcı testi için gerekir. Bağımlılıkları temiz kurulumda hazırlayın.

~~~powershell
py -3.12 -m pip install -r requirements-dev.txt
npm ci
npm run build
py -3.12 server.py
~~~

[Yerel gözlem merkezi](http://127.0.0.1:8742) yalnız loopback üzerindedir. Panel İngilizce açılır, üst çubuktaki TR düğmesiyle Türkçeye geçer. Aşağıdaki ekran adları Türkçe görünüme göredir. Windows'ta Baslat.cmd kullanılabilir. Kaynak değişince yeniden derleyin. Sunucuyu çalıştığı terminalden Ctrl+C ile kapatın. Eski 8741 sunucusunu kullanmayın. Eski kurulum hâlâ açıksa orijinal terminalinde etkin iş olmadığını kontrol ederek kapatın.

## Bir oturumu izle

1. Codex'te çalışmayı başlatın. Gerekirse $ancalimon-orchestra çağırın. Skills/ancalimon-orchestra dizininin Codex beceri dizinine bağlı olduğunu Beceriler ekranından kontrol edin. Yeni oturumda v1.2.1 başlığını doğrulayın.
2. Standart oturum için yalnız izinli UUID'yi kaydedin. Ortamda CODEX_THREAD_ID varsa --session gerekmez. Komut panel kapalıyken de çalışır.

~~~powershell
py -3.12 telemetry.py --session $uuid --project Lab
py -3.12 telemetry.py --session $uuid --detail
py -3.12 telemetry.py --history
~~~

3. Orchestra grubunda [kayıt örneklerini](Skills/ancalimon-orchestra/references/kayit.md) kullanın. --orchestra bir beyan, --expect gerçek tur kontrolüdür. --discover genel başlık taramasıdır. Özel oturumlar için kullanmayın.
4. Canlı ekranında zaman çizelgesini açın. Geçmişte bir çalışma seçip adresini kopyalayabilir, kaydedilmiş olayları kaydırabilirsiniz. Telemetri tablosunda boş sayaç çizgiyle gösterilir. Ortak UUID aynı listede bir kez sayılır. Tek görev ayrıntısında ilgili sayaç tekrar görünür.
5. Brain özel kasadaki kaynakları ve makbuzları gösterir. Farklı kurulumda AVENOX_BEYIN_CLI ortam değişkenine beyin.py yolunu verin. Kayıt ve düzeltmeler Beyin CLI üzerinden yapılır.

## Kontrol

~~~powershell
py -3.12 -m unittest discover
py -3.12 -m unittest discover -s Skills/ancalimon-orchestra/scripts
npm run build
node Tests/smoke.cjs
git diff --check
~~~

[Ölçüm, güvenli geri dönüş ve sınırlar](Docs/Gozlem-v1.1.md)
