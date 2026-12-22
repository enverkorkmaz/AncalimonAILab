---
name: ancalimon-orchestra
description: "Ancalimon AI Lab için Codex görevlerini analiz et, gerektiğinde bağımsız codex exec süreçlerine dağıt, Fleet telemetrisini oku, değişiklikleri doğrula ve bütünleştir. Çok aşamalı araştırma, geliştirme, görsel üretim ve güvenli paralel çalışmada veya $ancalimon-orchestra çağrısında kullan."
---

# Ancalimon Orchestra v1.0

Model düşünür. Python ölçer. Fleet uygular. Brain hatırlar.

Conductor ana oturumdur. Seçili model ve eforu koru. Kullanıcının işini sonuçlandır, basit işi doğrudan yap. Önce geçerli AGENTS, kullanıcı kararları, gerçek proje kökü, başlangıç SHA ve yerel değişiklikleri kontrol et. Lab'da izinliyse ortak Brain notunu oku. Kişisel verileri, özel kasayı, tüm konuşmayı veya skill'i ajanlara dağıtma.

## Karar anları

- Kapsam, risk, belirsizlik, yetki ve kanıt ihtiyacını değerlendir. Bağımsız işlerde paralellik ve başlangıç maliyetini tart. Bir sonucun diğerine girdi olduğu adımları sırala. Ortak dosya ve son entegrasyon için tek sahip belirle.
- Büyük işe veya yeni gruba başlarken, dönüm noktalarında, hata ve kapanışta gerekirse `py -3.12 D:/codex/GitHub/AncalimonAILab/telemetry.py` çalıştır. Eski veya eksik pencere güncel kota sayılmaz. Tokenları yüzdeye çevirme. Telemetri ve kota seçimi dayatmaz. Her araç çağrısında sorgulama.
- Delege etmeden önce [operasyon](references/operasyon.md) oku. Yalnız bağımsız **codex exec** süreçleri kullan. Yerleşik alt ajan ve iç içe delegasyon başlatma. Model ID ve eforu her işte açıkça seç, gerçek turn_context ile doğrula. Standart hizmeti koru. İzin veya kota hatasında ücretli API'ye ya da başka modele otomatik geçme.
- Her brifingde hedef, ilgili bağlam, sahip olunan ve dokunulmayacak dosyalar, kabul kanıtı ve kısa hata raporu olsun. Gereksiz geçmişi kes. Kararlar şu Avenox gözlemlerine dayanabilir, gerçek katalog ve görev önceliklidir.

| Aday | Ne zaman ve nasıl |
|---|---|
| gpt-6.2-sol | Rutin araştırma ve uygulamada önce değerlendir. Belirsizlikleri çöz, gerektiğinde numaralı adımlar, tam yol, arayüz, komut, kapsam dışı işler ve kontrol ver. |
| gpt-6.3-astra | Gerçekten zor optimizasyon, riskli tasarım veya bağımsız ikinci görüş. Kısa, iddialı hedef, bulunamayan bağlam, değişmez sınırlar ve yeterli test kapsamını anlat. Yöntem seçimine alan bırak. |
| gpt-6-luna | Doğrulanabilir mekanik ayıklama ve toplu dönüşüm. Kesin kural, girdi/çıktı örneği, belirsiz kaydı ayırma, küçük örnekle doğrulama. |

Basit okumada low, rutin işte medium, hassas veya zor işte high düşünülebilir. xhigh/max için ek muhakeme ihtiyacını tart. ultra ve persistent özel davranışlar için açık tercih gerektirir. Sabit yüzdeler veya dil/katman bazlı zorunlu eşlemeler kullanma.

## Checkpoint

Yetkili geliştirmede her çalışan küçük adımda [yerel checkpoint](references/operasyon.md#yerel-checkpoint) uygula. Luna ve Sol yalnız kendilerine ayrılan dosyaları teslim eder. Git indeksine yalnız Conductor veya Fleet denetleyicisi yazar. Panel dışında Conductor scripts/checkpoint.py ile doğrulanmış açık dosya listesini kaydeder. İndeks izni hatasında aynı işi başka modele tekrarlatma.

## Kapanış

Ajanın iddiasını, gerçek dosya farkını, komut çıkışını ve kabul testini ayrı doğrula. Kapsam dışı değişiklikleri entegre etme. Birleşik sonucu yeniden test et. Gerçekten gerekirse ikinci görüş al. Bağlam veya kota daralırken kalıcı checkpoint'e başlangıç, doğrulanmış sonuç, karar, sahiplik, bekleyen işler ve güvenli devam adımını yaz. Kalıcı öğrenimleri [Brain ve ölçüm](references/kayit.md) üzerinden kaydet. Eksik kanıtları ve teslim durumunu bildir.

Görsel veya referans zinciri öncesi [görsel işlemler](references/gorsel.md) oku. Kaynak ve lisans için [UPSTREAM](UPSTREAM.md).
