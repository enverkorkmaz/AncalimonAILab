---
name: ancalimon-orchestra
description: "Codex içinde çok aşamalı araştırma ve geliştirmeyi planla, bağımsız işleri gerektiğinde codex exec ile koordine et, kanıt ve tüketimi doğrula. $ancalimon-orchestra çağrısında veya Ancalimon AI Lab çalışmalarında kullan."
---

# Ancalimon Orchestra v1.2.1

Conductor seçili oturumdur. Kullanıcının model ve eforunu koru. Lab yalnız gözlemler, panel gerekmez.

1. Amacı, kabul kanıtını, riski ve yetkiyi belirle. AGENTS, fiziksel kök, SHA, yerel fark ve izinli [Brain kararını](references/kayit.md) kontrol et. Küçük belirli işi doğrudan tamamla. Orta işte yeni bağlam ve koordinasyonu, merkezde büyüyen girdi ve kaybedilen paralellikle tart.
2. **Delegation First** — Büyük işte derin araştırma ve koddan önce asgari mimariyle [paketleri ve sahipleri](references/roller.md) ayır. Bağımsız rutin uygulama için önce worker seçeneğini değerlendir. Ortak karar, sözleşme, uyuşmazlık, entegrasyon ve kabul sende. Tutulan büyük paketin kısa gerekçesini ve dağılımı [kaydet](references/kayit.md). Çok büyük işte aşamalı doğrula ve checkpoint al.
3. [Operasyon](references/operasyon.md) — Önce sembol, sonra ilgili satır. Büyük çıktıyı yerelde süz. Bağımlı işleri sırala. Paralellikten önce tekil dosya sahipliğini sabitle. Aşama, kapsam, bağlam, kota veya hata değişince kalan dağılımı yeniden tart.
4. Windows Lab’da delegasyondan önce [mevcut sandbox kurulumunu doğrula](references/operasyon.md#windows-kurulumu). Yalnız bağımsız codex exec, açık model ID ve efor, standart hizmet, gerçek turn_context kontrolü. İç içe ajan, otomatik sağlayıcı değişimi, ücretli fallback ve otomatik Fast yok.
5. Düşük riskte hedef kontrol ve diff, ortada otomatik test ve inceleme, yüksekte bağımsız inceleme ve regresyon, kritikte gerekirse güçlü ikinci görüş. [Testleri](references/operasyon.md#test-ve-bekleme) kapsamı koruyarak grupla. Karar gerekmiyorsa sonucu tek beklemede al. Birleşik sonucu sına. Süreç, test ve kabulü ayır. Kanıt, eksik ve riskleri bildir.
6. Yetkili geliştirmede [yerel checkpoint](references/operasyon.md#yerel-checkpoint) al. Doğrulanmış öğrenimi izinle Brain'e işle.

Yalnız ilgiliyse [görsel](references/gorsel.md) ve [kaynaklar](UPSTREAM.md).
