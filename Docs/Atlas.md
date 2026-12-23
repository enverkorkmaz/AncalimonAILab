> Tarihsel belge. Panel yürütme akışı kaldırıldı. Güncel [gözlem sözleşmesi ve kabul kaydı](Gozlem-v1.1.md) geçerlidir.

# Atlas · Arayüz checkpointleri

Başlangıç dce5ea4. Ana oturum arayüz ve testlerden sorumlu. Luna yalnız belirtilen dosyaları kaydeder. Sol yedektir. Devam ederken git log ve git status ile son başarılı noktayı kontrol et.

1. Tasarım kararı kaydedildi. Atlas haritası, açık temada mercan, mor, mavi ve buz mavisi, koyu temada petrol yeşili, mor ve amber ışık. Sistem yazı tipi, 13–15 px kontroller, geniş başlıklar, 16–20 px çizgi simgeler, 8 px aralık düzeni ve yarı saydam yüzeyler. Yeni görsel üretimi yok.
2. Fleet görev akışı, ajanlar, Orchestra ölçümleri ve geçmiş ortak kabukta kalacak. Görev oluşturma ve tema değişimi üstte. Dar ekranda tek sütun.
3. Brain içinde gerçek not haritası, kaynak ayrıntısı, arama ve son kayıtlar. Özel içerik yalnız yerel servisten gelir. Örnek kayıt eklenmez.
4. Her adımın durumunu commit geçmişinden doğrula. Kapanış için npm run build, py -3.12 -m unittest discover, node smoke.cjs ve tarayıcıda açık/koyu, geniş/dar kontrolü.

## Uygulama ve karşılaştırma

29258ff tasarım kararı, 906c7e2 ortak kabuk, d9ec688 gerçek kaynak haritası ve görev akışı. Son düzeltmeler bu belgenin güncellendiği commit içinde. Windows alt süreçleri Git indeksine yazamadığı için kayıtları ana oturum aldı.

- Atlas Glass ile yerel arayüz karşılaştırıldı. Dairesel harita, sağ ayrıntı ve alttaki son kayıtlar korundu. Arama ve tür süzme soldaki kaynak listesine taşındı.
- İlk ekranda örnek görev metinleri yerine gerçek kaynak başlıkları, yenileme ve bağlantı durumu var. Tekrar oynatma Fleet içinde kaldı.
- Açık haritanın fazla soluk renkleri güçlendirildi. Cam düğümlerin metin kontrastı ve yazı boyutu artırıldı. Gelen ve giden çizgilerin açıklaması düzeltildi.
- Dar görünümde harita önce gelir. Seçim ayrıntıya kaydırır. Uzun entegrasyon günlükleri Fleet akışının altına alındı.
- Derleme, 40 Python ve 2 Orchestra testi, smoke.cjs geçti. Canlı servis yerleşimi IAB içinde kontrol edildi. Yerel Edge ölçümünde 1586, 1122, 390 ve 320 px genişlikte Brain yatay taşmadı. Devamda iki temada kullanıcı geri bildirimini değerlendir. Gerçek yazma görevi başlatılmadı.
