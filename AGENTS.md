# Fleet proje çalışma düzeni

Kullanıcı Avenox Codex Fleet çalışma biçimini istiyor. Proje ana ajanı `codex-fleet` skill'ini kullanır; görevleri bölüştürür, bağımsız çalışma alanlarını ve kabul ölçütlerini belirler, çıktıları doğrular ve birleştirir. Projeler bu dizinin ayrı alt klasörlerinde yürütülür. Yeni bir Git proje kökü oluştururken bu hafıza protokolünü kendi AGENTS.md dosyasına da aktar.

## İkinci beyin

AncalimonBrain (AvenoxBeyin V3), `D:/codex/AncalimonAILab/Brain` konumundadır. Bu proje kökü resmi Codex global bridge ile bağlıdır. Oturum başlangıcında gelen Beyin bağlamını ve kaynaklı kayıt yönergelerini kullan. Yalnız gerektiğinde `python D:/codex/AncalimonAILab/Brain/beyin.py context "konu"` ile ilgili notları ara.

Anlamlı iş tamamlandığında ana ajan doğrulanan proje kararlarını, sonuçları ve yeniden kullanılabilir öğrenimleri bu kasaya kaydeder. Kaynak kod deposunun göreli dosya yolu, Git commit veya PR bağlantısı ve test kanıtını belirt; gerçekleşen sonucu öneriden ayır. `note-create` ile yeni not oluştur; mevcut insan notlarını `note-read` ve `note-edit` ile düzenle. Daha sonra `receipt --harness codex --session <köprünün verdiği oturum kimliği> --event-id <benzersiz-id> --summary <sonuç> --ref <kasa-içi-not>` ile kaynaklı kayıt gönder. Komutları mutlak CLI yoluyla çalıştır. Oturum kimliği verilmemişse uydurma. Alt ajanların raporları ana ajanın doğrulamasından geçer; ana ajan anlamlı ortak sonucu kaydeder. Kayıtların başarılı olduğunu kontrol et. Normal Beyin CLI çağrısı Windows WinError 5 veya sandbox erişim hatası verirse, yalnız gerekli Beyin komutu için standart araç izin mekanizmasıyla (require_escalated) yeniden dene. İzin reddedilirse veya köprü eksikse bunu açıkça bildir. Kullanıcı no-memory talep ederse kaydetme.
