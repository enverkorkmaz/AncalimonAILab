# Rol ve model seçimi

Aşağıdakiler başlangıç hipotezi. Önce yerel katalog, erişim, görev riski, ölçülmüş başarı ve tekrar maliyetine bak. Rol bir sorumluluktur. Bir süreç birden fazla uyumlu rol alabilir.

| Sorumluluk | İlk aday | Efor |
|---|---|---|
| Conductor | Kullanıcı seçimi | Seçili |
| Explorer, Data Processor | gpt-6-luna | medium, hassas ayıklamada high |
| Researcher, Planner | gpt-6.2-sol | medium |
| Backend Developer, Frontend Developer, Test Engineer | gpt-6.2-sol | medium |
| Documentation | gpt-6.2-sol | low |
| Debugger, Reviewer | gpt-6.2-sol | high |
| Architect, Optimizer, Critical Reviewer | gpt-6.3-astra | high |
| UI/UX Designer | gpt-6.3-astra | medium |

Luna medium yerel katalog varsayılanı. Tüm görevler için resmî optimum kabul etme. Zor ve pahalı tekrar bekleniyorsa doğrudan daha güçlü adayı seç. Ana model Astra ise ikinci Astra yalnız bağımsız görüş veya ayrı zor problem değer katıyorsa. Low açık işler, medium standart, high hassas işler. Xhigh ve max ek gerekçe ister. Ultra ve persistent açık kullanıcı seçimi gerektirir.

## Kısa brifing

Hedef, eksik bağlam, sahiplik, sınır, kabul, çıktı ve durma koşulunu gerektiği kadar ver. Ortak son cümle örneği “Başka ajan, indeks yazımı ve özel veri yok. Blokajda sebebi bildir. Kanıt ve kalan riski beş satırda dön.”

- Luna — Verilen CSV'de id alanını say. Çıktı JSON {unique, missing}. Boş kimliği ayrı tut. İlk on satırı elle kontrol et. Şema değişmişse dur.
- Sol — Yalnız Tests/test_observer.py. 1. Bellek içi SQLite kur. 2. Aynı UUID için JSONL 1200 ve Fleet 1500 ekle. 3. Genel ve görev filtresinde 1200 bekle. Üretim dosyasına dokunma. Komut ve sonucu dön.
- Astra — İki kaynaklı sayaçta devam oturumu kabulünü değerlendir. Öncelik aynı işin iki kez sayılmaması. Ham kayıt taşıma. Karşı örnek, doğrulama yöntemi ve kalan belirsizliği ver.
