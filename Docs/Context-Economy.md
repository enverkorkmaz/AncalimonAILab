# Bağlam ekonomisi

Güncel kodu derleyip gözlem sunucusunu yeniden başlatın. [Analiz sayfasını](http://127.0.0.1:8742/#/economy) Telemetri menüsünden veya kayıtlı Orchestra görevinin ayrıntılarından açın. Doğrudan bağlantı biçimi `#/economy/<kök UUID>`. URL yalnız oturumu seçer. Tur, ajan ve model filtrelerini sayfada uygulayın. Grafik ajanı seçimi karşılaştırma grubunu değiştirmez.

## Bir görevi inceleme

1. Ana turu seçin. Örneğin 23 Aralık 2026 Orchestra v1.1 geliştirme kaydının ilk teslimi birinci turda biter. Sonraki iki tur aynı oturumun parçasıdır. Alt ajanlar ana turun zaman aralığına düşen çağrı ve araç olaylarıyla katılır.
2. Grafikte bir çubuğa dokunun veya çağrı seçiciyi ok tuşlarıyla hareket ettirin. Girdi, model çağrısında bildirilen token sayısıdır. Bağlam penceresinin doluluk yüzdesi bilinmiyor. Büyüme, seçili ajanın son girdisinin ilk girdisine oranıdır. Model filtresi çağrı sırasını korur. Sıkıştırma zamanları grafiğin altında da listelenir.
3. Tüketim tablosunu model, rol veya ajan bazında gruplandırın. Önbelleksiz girdi, girdiden önbellek isabetleri çıkarılarak hesaplanır. İsabet oranı toplam önbellek / toplam girdidir. Muhakeme çıktının içindedir. Ham pay ve önbelleksiz girdi + çıktı karşılaştırması fiyat veya kota tahmini sunmaz.
4. Görevler ve araçlar bölümünde rol, üst kimlik, zaman, durum ve beyanları açın. Başlangıç ile bitiş arasındaki süre beklemeyi de kapsar. Hatalı tur tüketimi açık hata ve iptal olaylarıyla eşleşen çağrılardır. Yeniden deneme sayısı varsa beyan olarak görünür. Ayrı deneme maliyeti, kayıt dışı karar gerekçesi veya dosya yazarlığı çıkarılmaz. Dosya sorumluluğu ve değişiklik beyanı Git kanıtından ayrıdır.
5. Çıktı boyutlarını çağrı zamanlarıyla karşılaştırın. Metin bloklarının karakter sayıları, en büyük beş çıktı ve tanınan kesilme işaretleri gösterilir. Terminalin özgün çıktı boyutu bilinmez. İç içe JavaScript çağrılarında komutları tahmin etmiyoruz. Yalnız fiziksel Lab kökünde tanınan doğrudan ve başarılı Get-Content veya cat biçimleri, Lab/Tests/Skills altındaki belirli kod uzantıları ve açık Skip/First aralıkları değerlendirilir. Örtüşme istenen aralıklara aittir. Tekrar, gereksiz okuma kanıtı sayılmaz.

## Veri sözleşmesi

Korunan GET `/telemetry/economy` kayıtlı JSONL gruplarını okur. İsteğe bağlı parametreler `root`, `turn` (1 tabanlı), `agent`, `model`. Fleet geçmişinin tek başına sağlayamadığı çağrılar üretilmez. Arayüz açıkken Telemetri ile aynı yenileme kilidi kullanılır. İlk geçiş kayıtlı dosyaları bir kez yeniden işler. Sonraki okumalar dosya parmak izi, bayt konumu ve son parça kontrolü kullanır. Değişen ajan için SQLite içindeki context_economy JSON özeti ve orchestra_sessions satırı aynı işlemde güncellenir. Çok büyük oturumlarda özetin yeniden yazılması ve grafik aktarımı çağrı sayısıyla büyür.

Çağrı ölçümü token_usage_record.usage ve event_msg.token_count içindeki last_token_usage alanlarından gelir. Yanıt kimliği, aynı kaynaktaki mutlak sayaç ve ardışık eşleşen çağrı verileri tekrarları ayıklar. Sıkıştırma gideri bir kaynakta yer alabilir. Devam oturumu önceki toplamı devralabilir. Bu yüzden mutlak sayaç bağımsız gösterilir. Yalnız mutlak sayaçtan çağrı üretilmez. Eksik ölçümler çizgiyle gösterilir. Kimliksiz, birbiriyle çelişen veya eksik olaylarda kesin çağrı kapsamı garanti edilemez. Araç sayısı dış çağrı kayıtlarıdır. Ham komutlar, konuşmalar, araç metinleri ve muhakeme içeriği analitik tablosuna yazılmaz.

## Kontrol

Standart Python, skill, build ve Edge testlerine ek olarak yerel sunucuda en az bir tamamlanmış turu olan izinli bir grubu sınayın.

```powershell
py -3.12 -m unittest Tests.test_economy
$env:LAB_GROUP = "<kayıtlı kök UUID>"
$env:LAB_PORT = "8742"
node Tests/economy-smoke.cjs
```

Tarayıcı testi yalnız yerel GET istekleri yapar. Yeni görev, yapay zekâ çağrısı veya benchmark başlatmaz.
