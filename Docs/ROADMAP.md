# Ancalimon AI Lab · Yol haritası

## v0.3 · Güvenilir yürütme, gözlemlenebilirlik ve görev sürekliliği

**22.12.2026 · Kullanıcı kapsamı onayladı.** Kodlamaya henüz başlanmayacak. Başlangıç noktası [yayımlanan v0.2](https://github.com/enverkorkmaz/AncalimonAILab/releases/tag/v0.2) (`d20ff94`) ve [teslim raporundaki açık sınırlar](Teslim-v0.2.md#brain-ve-açık-sınırlar).

### P0 · Zorunlu

Bu beş iş v0.3 sürümünün kabul koşuludur.

| Kimlik | İş | Kabul ölçütü |
|---|---|---|
| LAB-301 | Backend sorumluluklarını ayır | API, süreç yönetimi ve depolama ayrı sınanabilir. Tek FastAPI sunucusu, mevcut API, CLI girişleri ve SQLite yolu korunur. |
| LAB-302 | Kesintiden sonra görev durumunu doğrula | Sunucu kesintisi ile ajan hatası ayırt edilir. Aynı görev yeniden başlatılmaz. Sahipliği belirsiz süreç durdurulmaz. Yarım kalan yazma için worktree ve aday dal korunur. |
| LAB-303 | Orchestra oturumlarını kanıtla ilişkilendir | Proje etiketi tek başına skill kanıtı sayılmaz. Kayıtlı CLI, doğrulanmış Orchestra ve Fleet süreçleri ayırt edilir. Model, efor ve üst-alt oturum ilişkileri mevcut kayıtlarla doğrulanır. |
| LAB-304 | Brain erişimini ve kayıt zincirini doğrula | Ajan talimatı ile teknik erişim sınırı ayrı gösterilir. İzole test kasasında araştırma ve kod katkıları için yazma, geri okuma, makbuz ve kesinti sonrası mükerrer kaydı önleme sınanır. |
| LAB-305 | Telemetry ve geçmiş kayıtlarını iyileştir | Canlı görünüm ile kalıcı geçmiş ayrılır. 20 görev, 500 olay, 100 telemetri kaydı ve 4.800 karakterlik diff önizlemesi aşıldığında geçmiş ve kanıtlar incelenebilir. Aynı UUID bir kez sayılır. Ölçülen, hesaplanan ve eksik değerler ayrılır. |

### P1 · Hedef

P0 tamamlandıktan sonra bu iki iş hedeflenir. Yetişmeyenler teslim raporunda ayrıca belirtilir.

| Kimlik | İş | Kabul ölçütü |
|---|---|---|
| LAB-306 | Çok aşamalı Orchestra çalışmaları | Bağımlılıklar ve aşama sonuçları kaydedilir. Conductor kabul kanıtını değerlendirir. Fleet yalnız uygun aşamayı yürütür. Başarısız ön koşulda bağımlı iş başlamaz. |
| LAB-307 | Lab üzerinden manuel Git onayı | Tam diff, test sonuçları, taban ve aday SHA incelenebilir. Yalnız açıkça onaylanan ve test edilen aday, değişmemiş temiz main üzerine `ff-only` ile alınabilir. Ret veya uyuşmazlıkta aday korunur. |

### P2 · Kapasiteye bağlı

| Kimlik | İş | Kapsam sınırı |
|---|---|---|
| LAB-308 | Projects altyapısını hazırla | Doğrulanmış yerel proje kimlikleri, yollar ve görev geçmişi. OkxWaveLab dış projesi ile depo kopyası ayrı gösterilir. İlk kapsam salt okunurdur. |
| LAB-309 | Atlas kullanılabilirliğini iyileştir | Uzun görevler, büyük ajan ağaçları, bağlantı güncelliği, geri navigasyonu, klavye ve mobil kullanım. Mevcut görsel dil korunur. |
| LAB-310 | Research ve belgeleri güncelle | Kaynak sürümleri, araştırma önerileri, doğrulanmış kararlar ve tarihsel yayın bilgileri ayrılır. |

### Uygulama sırası ve sürüm doğrulaması

1. Kodlama onayından sonra başlangıç SHA’sını, veri yedeğini ve regresyon sonuçlarını kaydet. LAB-301 ile sorumlulukları ayır.
2. LAB-302 ve LAB-304 için kurtarma ve erişim sınırlarını doğrula. LAB-303 ve LAB-305 ile oturum kanıtlarını ve geçmişi birlikte sınayarak P0’ı kapat.
3. Önce P1 hedeflerini, ardından kalan kapasiteye göre P2 işlerini değerlendir. Bu iki grubu P0 kabul koşullarına ekleme.
4. Windows’ta v0.2’nin 55 backend ve 5 skill testini, derlemeyi ve Edge smoke kontrollerini yeniden çalıştır. Yeni kesinti, uzun geçmiş ve mükerrer kayıt senaryolarını bağımsız doğrula. Sonuçları ve ertelenen işleri `Docs/Teslim-v0.3.md` içinde belgele.

### Korunacak kararlar

Orchestra iş bölümü ve model kararlarını verir. Fleet yürütür. Telemetry ölçer. Brain özel kalır. Mevcut beş dosyalık Fleet yazma sınırı korunur. İkinci bir planlayıcı, otomatik kota yönetimi, ücretli API geçişi, otomatik push ve harici projelerde yazma kapsam dışıdır. Sonraki sürümlere ilişkin öneriler ayrıca kararlaştırılır.

## Önceki kararlar ve tamamlanan çalışmalar

22.12.2026 · Kullanıcı kararı: Ancalimon AI Lab tek ana repo, Overview merkezi giriş, Fleet teknik çalışma alanı. Brain özel kasa olarak kalır; Orchestra görev dağıtımı, Fleet yürütme ve doğrulama işlevini sürdürür.

- LAB-001: AvenoxBeyin v3.29.0 kaynak incelemesi tamamlandı.
- LAB-002: 30 senaryolu hafıza benchmark çalışması kullanıcı tarafından durduruldu.
- Fleet v0.6 ve Orchestra v1.0: mevcut görev, geçmiş, telemetri, süreç durdurma ve salt okunur resume korunur.
- Lab UI: çalışan Fleet paneli ile birleştirildi; örnek verili prototip tarihsel Git kaydıdır.
- Brain bilgi haritası: gerçek not, bağlantı, kaynak ve makbuzlarla yerel bilgi merkezine bağlandı.
- OkxWaveLab: açık geliştirme alanı.

İlk dört hafta ve 90 günlük eski yol haritası `dd71c51:Docs/ROADMAP.md` sürümünden okunabilir. Eski öneriler güncel görev listesi sayılmaz. Eski Agent Panel reposunun arşivlenmesi veya silinmesi kullanıcı onayına bağlıdır.

### v0.2 · Yayımlandı

Overview, bağımsız çalışma alanları, Orchestra ve Direct Agent merkezi akışı ile manuel Fleet ayrımı uygulandı. Güncel kanıt ve açık sınırlar [teslim raporunda](Teslim-v0.2.md).
