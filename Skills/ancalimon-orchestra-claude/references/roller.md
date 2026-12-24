# Rol, model ve brifing

Seçimler başlangıç hipotezidir, ölçülmüş üstünlük değildir. İşi güvenle kaldırabilecek en ucuz modeli seç. Hatanın bedeli yüksekse doğrudan güçlü modelle başla.

| İş | model | Brifing |
|---|---|---|
| Plan, mimari, entegrasyon, kabul | Conductor | Devredilmez |
| Çok dosyalı kod, zor hata, bağımsız inceleme | `opus` | Hedef, bağlam, gerçek sınırlar, bitti tanımı. Yolu ona bırak |
| Sınırları belli düzenleme, test, belge, odaklı araştırma | `sonnet` | Dosyalar, sıralı adımlar, çıktı biçimi, yasaklar, ne zaman duracağı |
| Toplu veri, envanter, mekanik tarama | `haiku` | Kesin kural, iki veya üç örnek, küçük parti. Kural kararı verdirme |

- `fable` yalnız kullanıcı bu iş için isterse alt ajan olur.
- `effort` alanını yalnız kullanıcı isterse doldur.
- Salt okuma için `Explore`, yazma için `general-purpose` kullan. Explore kabuk çalıştırabilir, bu yüzden brifingde de yazmayı yasakla.
- Mekanik işte önce deterministik komutu dene, ajan gerekmeyebilir.
- Başarısızlıkta önce nedeni ayır. Eksik brifingi düzelt. Yalnız muhakeme yetmediyse bir üst modele geç.

## Brifingde bulunacaklar

Ajan konuşmayı görmez. Hedefi, mutlak kökü, taban SHA'yı, sahip olduğu ve dokunmayacağı dosyaları, ortak sözleşmeyi, kabul komutunu ve rapor biçimini yaz. Gerçek hedef ver, uydurma başarı iddiası kullanma.

Ortak son: "Başka ajan açma. Commit, push, git indeksi ve hafıza yazımı yok. Özel veri okuma. Testi atlama veya zayıflatma. Engelde dur ve nedenini yaz. Değişen dosyaları, çalıştırdığın komutu, çıkış kodunu ve kalan riski bildir."

## Paralellik

Ancak dosya sahipliği ayrık ve sözleşme sabitse paralel çalıştır. Şema belirsizse önce onu bitir. Conductor devrettiği işi aynı anda kendisi yapmaz. Kritik hesap ve veri kurallarında testi, uygulamayı yazandan başka bir ajan gereksinimden türetsin.
