> Tarihsel belge. Panel yürütme akışı kaldırıldı. Güncel [gözlem sözleşmesi ve kabul kaydı](../Gozlem-v1.1.md) geçerlidir.

# Telemetry veri sözleşmesi v1

Mevcut .runtime/fleet.db içinde runs ve publications korunur. İlk kayıt orchestra_sessions(id TEXT PRIMARY KEY, root TEXT, data TEXT) ekler. Tek kimlik tek köke bağlanır. Veri kullanıcı profilinde Codex tarafından tutulan JSONL’den okunur. telemetry.py yalnız Python standart kitaplığını kullanır.

| Alan | Kaynak ve anlam |
|---|---|
| id, root, parent | session_meta.id, Conductor UUID ve source.subagent.thread_spawn.parent_thread_id veya açık --child bağı. Bağımsız exec üst oturumu otomatik bildirmez. |
| project, lane | Kısa proje kodu, conductor, lead, numara veya oturum ön eki. Fleet görev kimliği ayrı sayısal dizge. |
| model, effort, verified | turn_context model ve effort. Bir oturumda değişen boyut null. Geçici panelde seçilen değer istek olarak etiketlenir. |
| input, cached, output, reasoning, total | event_msg/token_count/info/total_token_usage veya Fleet turn.completed.usage içindeki input_tokens, cached_input_tokens, output_tokens, reasoning_output_tokens, total_tokens. Total yoksa iki sayı da mevcutken input + output ve derived=true. Alt sayaçlar tekrar eklenmez. |
| start, end, status | Unix milisaniye. Oturum başlangıcı ile son tur sonu arasındaki süre beklemeyi de içerir. task_complete tur kapanışıdır. Kabul kanıtı ayrı tutulur. Kesik kayıt 45 dakika hareketsizlikten sonra unknown. |
| measured, quota.*.at, reset | Unix saniye. Olay zaman damgası kullanılır. Quota kaynağı Codex JSONL. 300 ve 10080 dakika five_hour ve weekly ile eşlenir. remaining = 100 − used_percent. Eski, gelecekte veya yenilemesi geçmiş gözlem stale=true. Eksik pencere null. |
| files, added, deleted | Fleet’in doğruladığı tek dosyalık commit için git diff --numstat. İkili dosyada sayılar bilinmeyebilir. Dosya ve commit bilgisi mevcut görev ayrıntısında kalır. |
| tests, decision, outcome, retries | Fleet son birleşik test sonucu ve gerçek merge, başarısız aday testi ya da manuel Conductor işareti. Sayaç tekrar deneme beyanıdır. Resume otomatik retry sayılmaz. Her hata ret değildir. |

GET /telemetry yanıtında quota ve runs bulunur. Her run kimliği, proje, durum, zamanlar, test, karar ve agents dizisi içerir. Son 100 Fleet kaydı ve eşitlenmiş Orchestra oturumları gösterilir. Kısa CLI çıktısı bilinen model toplamlarını, eksik sayaç sayısını, görev ve ajan durumlarını verir. Ana süreç ajan durumları içinde sayılır. Kök ve bağlı Fleet görevleri ayrı satırlardır. Başarı değerlendirmesinde aynı görevi iki kez saymayın.

**Artımlılık.** UUIDv7 için tarih çevresindeki dizinler, diğer UUID’ler için ilgili dosya adı aranır. --discover ek olarak başlık tarar. Byte konumu ve önceki en çok 128 baytın SHA256 özeti tutulur. Dosya küçülür veya imleç uyuşmazsa oturum yeniden okunur. Tamamlanmamış satır bekler. Bozuk JSON satırı sayılır. Son geçerli kümülatif sayaç önceki değerin yerine geçer. Aynı olayları yeniden okumak toplamı artırmaz. Güncellemeler SQLite transaction içinde önceki kayda karşı kontrol edilir. Kayıtlı oturumların tüm geçmişi panel sorgusunda taranmaz.

**Sınırlar.** Kaynak şeması sürüme bağlıdır. Eski kayıtlar tamamlanmaz. Null değer sıfır değildir. Bir hesap seçimi doğrulanmaz, en yeni kayıtlı çekirdek pencere gösterilir. Oturum değiştirme, hesabı paylaşma, kota gecikmesi veya ek model havuzlarında kesin tüketim atfı yapılamaz. Bir oturum birden çok görevde kullanılırsa toplam oturum düzeyindedir. Ayrı karşılaştırma için yeni UUID açın. Sayaç sıfırlanırsa önceki değerlerle birleştirilmez. Telemetri istem, mesaj, komut, e-posta, hesap kimliği ve erişim anahtarı kaydetmez. Eski Fleet’in runs kaydı, kendi komut ve yama geçmişi ile kalıcı CLI kayıtları özel tutulmalıdır.
