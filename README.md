# Ancalimon AI Lab

**Codex çalışmalarını ikinci bir ekrandan izlemek için yerel gözlem paneli.**

Hangi ajanlar aynı anda çalıştı? Bir görevi hangi model ve muhakeme düzeyiyle tamamladılar? Girdinin ne kadarı önbellekten geldi? Ancalimon AI Lab, kaydettiğiniz Codex oturumlarından bu soruların yanıtlarını toplar. Bir çalışmanın zaman çizelgesini, tüketimini ve varsa test ve kabul kayıtlarını birlikte inceleyebilirsiniz.

Görevleri **Codex** uygulamasından başlatırsınız. **Orchestra v1.2.1** gerektiğinde iş bölümünü yönetir. Paneli kapattığınızda çalışma devam eder. Yeniden açtığınızda Lab kayıtlı oturumların ölçümlerini günceller. Gözlem için ek model çağrısı yapılmaz.

[Hızlı başlangıç](#hızlı-başlangıç) · [Panelde gezinme](#panelde-gezinme) · [Ölçümleri okuma](#ölçümleri-okuma) · [Orchestra v1.2.1](Skills/ancalimon-orchestra/SKILL.md) · [Yol haritası](Docs/ROADMAP.md)

## Projeler

[![The City Inside: çalışan programların bina olduğu gece İstanbul'u](https://raw.githubusercontent.com/enverkorkmaz/TheCityInside/main/docs/city.jpg)](https://github.com/enverkorkmaz/TheCityInside)

**[The City Inside](https://github.com/enverkorkmaz/TheCityInside)**, bilgisayarında çalışan programları yağmurlu, minyatür bir İstanbul'da binalara dönüştürür. Kodu kendi deposundadır, burada [Projects](Projects) altında alt modül olarak durur. Lab ile birlikte indirmek için `git submodule update --init` komutunu çalıştırın.

## Hızlı başlangıç

Windows ve PowerShell için Git, Python 3.12, Node.js ve npm gerekir. Gerçek oturumları izlemek için aynı kullanıcı hesabında yerel Codex kayıtları bulunmalıdır. Brain ve Orchestra isteğe bağlıdır.

### 1. Paneli çalıştırın

```powershell
git clone https://github.com/enverkorkmaz/AncalimonAILab.git
cd AncalimonAILab
py -3.12 -m pip install -r requirements.txt
npm ci
npm run build
py -3.12 server.py
```

Tarayıcıda [127.0.0.1:8742](http://127.0.0.1:8742) adresini açın. Sonraki açılışlarda Windows üzerinden [Baslat.cmd](Baslat.cmd) dosyasını kullanabilirsiniz. Arayüz kaynaklarını değiştirdiğinizde `npm run build` komutunu yeniden çalıştırın.

> **Önceki sürümden geçiyorsanız** eski Fleet sunucusu 8741 portunda çalışmaya devam edebilir. Etkin işleri kontrol edip eski sunucuyu kendi terminalinden kapatın. Yeni panel 8742 portunu kullanır.

### 2. İlk oturumu kaydedin

Codex'te bir görev başlatın. İzlemek istediğiniz oturumun UUID'sini kullanarak depo kökünde ikinci bir PowerShell penceresinden çalıştırın.

```powershell
$oturum = Read-Host "Codex oturum UUID"
py -3.12 telemetry.py --session $oturum --project Lab --detail
```

`Lab` proje etiketidir. Kendi kısa proje kodunuzu kullanabilirsiniz. Komutu çalışan Codex oturumunun içinden çağırıyorsanız ve `CODEX_THREAD_ID` tanımlıysa `--session` parametresini atlayabilirsiniz.

### 3. Çalışmayı izleyin

**Canlı** ekranında etkin grubu seçin. Ayrıntı sayfasında üst oturum bağlantılarını, ajanların çalışma aralıklarını ve sayaç kaynaklarını inceleyin. Görev bittikten sonra aynı sayfaya **Geçmiş** üzerinden ulaşabilirsiniz. Kayıtlarınızı terminalden özetlemek için `py -3.12 telemetry.py --history` kullanın.

## Panelde gezinme

| Ekran | Ne görebilirsiniz? |
|---|---|
| Genel bakış | Etkin oturumlar, alt ajanlar, son çalışmalar ve hesap kotası |
| Canlı | Aynı zaman ekseninde çalışan ajanlar ve üst oturum ilişkileri |
| Geçmiş | Bağlantısı paylaşılabilen yerel ayrıntı sayfası, kayıtlı olaylar, test ve kabul bilgileri |
| [Bağlam ekonomisi](Docs/Context-Economy.md) | Çağrı grafiği, tur ve ajan filtreleri, tüketim dağılımı, araç çıktıları |
| Telemetri | Model ve görev bazında girdi, önbellek, çıktı ve muhakeme sayaçları |
| Projeler | Proje etiketine göre gruplanmış çalışmalar |
| Brain | Yerel bilgi haritası, kaynak bağlantıları ve kayıt makbuzları |
| Beceriler | Depodaki gerçek SKILL.md içerikleri ve Codex keşif yoluyla eşleşme durumu |

## Ölçümleri okuma

Bir oturumda 10.000 girdi tokenının 8.000'i önbellekten geldiyse önbelleksiz girdi 2.000'dir. Model 500 çıktı tokenı ürettiyse ham toplam 10.500 olur. Önbellek girdiye, muhakeme çıktıya zaten dahildir.

- **Oturum kimliği** aynı UUID ile devam eden bir oturumun kümülatif sayaçlarını tekrar toplamayı önler. Eski Fleet tur ölçümü kullanıldığında kaynak ayrıca gösterilir.
- **Model ve efor** için Codex'in `turn_context` kaydı kullanılır. Rol, görev özeti ve delegasyon gerekçesi gibi Conductor bildirimleri ayrı gösterilir.
- **Eksik veri** çizgiyle gösterilir. Sürecin tamamlanması, testlerin geçmesi ve görevin kabul edilmesi ayrı sonuçlardır.
- **Kota** erişilebildiğinde beş saatlik ve haftalık hesap pencerelerinden gelir. Ham token payından bir ajanın kota maliyeti çıkarılamaz.

## Orchestra v1.2.1 ile çalışma

[Ancalimon Orchestra](Skills/ancalimon-orchestra/) becerisini Codex'in keşfettiği beceri dizinine bağlayın. Yeni bir Codex oturumunda `$ancalimon-orchestra` ile çağırın. Ana oturum, yani Conductor, seçtiğiniz modeli ve muhakeme düzeyini korur. Küçük işleri doğrudan tamamlar. Büyük işlerde derin araştırmadan önce sahipleri ayırır, rutin paketleri devretmeyi önce değerlendirir ve tuttuğu paketlerin gerekçesini kaydeder. Gerektiğinde açık model ve eforla ayrı bir `codex exec` süreci çalıştırır.

Bağımsız süreçlerin bağını Conductor `--child` ile bildirir. Bir projeye Orchestra adını vermek becerinin kullanıldığını kanıtlamaz. [Rol ve model rehberi](Skills/ancalimon-orchestra/references/roller.md) ile [kayıt örnekleri](Skills/ancalimon-orchestra/references/kayit.md) bu ayrımı açıklar.

### Windows sandbox kurulumu

Orchestra, ajan ve deney oturumlarında mevcut `CODEX_HOME` dizinini ve `elevated` sandbox kurulumunu kullanır. [Salt okunur ön kontrol](Skills/ancalimon-orchestra/scripts/check_windows_sandbox.py) kurulum kaydı ile Windows hesapları uyuşmazsa işlemi durdurur. [Windows kurulum rehberi](Skills/ancalimon-orchestra/references/operasyon.md#windows-kurulumu) bu kontrolün nasıl uygulanacağını açıklar.

Deney öncesinde erişim kurallarını kaydedin. Her koldan diğer kolun dosyalarına ve oturum kayıtlarına erişimin engellendiğini doğrudan doğrulayın. Profil kapandığında geçici okuma engelleri kalabildiği için normal proje erişimini tekrar kontrol edin.

### Testleri tek çağrıda çalıştırma

v1.2.1, testler sürerken yeni bir karar gerekmiyorsa aynı araç çağrısında sonucu beklemeyi önerir. [Doğrulama yardımcısı](Skills/ancalimon-orchestra/scripts/verify.py) her kontrolün çıkış kodunu ve başarı kanıtını ayrı değerlendirir. Atlanan testleri ve eksik sonuçları başarılı saymaz.

Bağımlılıklar kuruluysa `py -3.12 Skills/ancalimon-orchestra/scripts/verify.py --lab` ile derlemeyi, skill ve uygulama testlerini ve Edge kontrolünü tek komutta çalıştırabilirsiniz. [Test ve bekleme rehberi](Skills/ancalimon-orchestra/references/operasyon.md#test-ve-bekleme) ek kabul kontrollerini ve eksik sonuçların nasıl ele alınacağını açıklar.

### Normal çalışma ve kontrollü hata · v1.2 ve v1.2.1

24 Aralık 2026’da dört bağımsız, salt okunur Sol Medium oturumunda iki senaryo çalıştırdık. Normal koşuda önce v1.2, hata koşusunda önce v1.2.1 çalıştı. Her iki kol aynı Windows sandbox kurulumunu kullandı. Kurulum kaydı değişmedi.

Her sürüm iki bağımsız test grubunu çalıştırdı. Yavaş gruba 14 saniye gecikme ve 240 satır ilerleme çıktısı ekledik. Normal koşuda iki sürüm de bağlı kontrol dahil **9/9 testi geçti**. Hata koşusunda ikisi de kasıtlı hatayı doğru bildirdi, bağımsız grubu tamamladı ve hatalı gruba bağlı kontrolü çalıştırmadı.

| Senaryo | Sürüm | Süre | Model çağrısı | Ayrı bekleme | Toplam token | Önbellek dışı girdi + çıktı |
|---|---|---:|---:|---:|---:|---:|
| Normal | v1.2 | 26,43 sn | 2 | 0 | 40.186 | 9.215 |
| Normal | v1.2.1 | 26,81 sn | 2 | 0 | 41.663 | 9.711 |
| Kontrollü hata | v1.2 | 27,49 sn | 3 | 1 | 60.101 | 9.010 |
| Kontrollü hata | v1.2.1 | 24,84 sn | 2 | 0 | 41.925 | 9.926 |

İki senaryonun toplamında v1.2.1 bir bekleme çağrısını önledi. Toplam token **%16,7 azaldı** (100.287 → 83.588), önbellek dışı girdi ve çıktı toplamı **%7,7 arttı** (18.225 → 19.637). Süre 53,92 saniyeden 51,65 saniyeye indi. Toplam token düşüşü hata koşusundan geldi. Normal koşuda v1.2 daha az token kullandı.

Her senaryo sürüm başına bir kez çalıştı. Önbellek koşulları farklıydı. Bu ölçüm hazır testlerin yürütülmesini kapsıyor. Tam Lab doğrulaması, kod geliştirme ve abonelik maliyeti hakkında genelleme yapılamaz.

### İlk bekleme deneyi · v1.2 ve v1.2.1

24 Aralık 2026’da iki bağımsız, salt okunur Sol Medium oturumunda aynı sekiz testi dörderli iki grup halinde çalıştırdık. Bir gruba 11 saniye sabit gecikme ekledik. Önce v1.2.1, ardından v1.2 çalıştı. Her oturuma ilgili sürümün ana beceri metnini ve operasyon rehberini verdik.

**İki sürüm de 8/8 testi geçti.** v1.2 sonucu almak için ayrı bir bekleme çağrısı yaptı. v1.2.1 iki grubun sonucunu ilk araç çağrısında aldı.

| Ölçüm | v1.2 | v1.2.1 |
|---|---:|---:|
| Model çağrısı | 3 | 2 |
| Ayrı bekleme çağrısı | 1 | 0 |
| Toplam token | 57.076 | 39.786 |
| Önbellekten gelen girdi | 51.004 | 32.949 |
| Önbellek dışı girdi | 5.823 | 6.621 |
| Çıktı | 249 | 216 |
| Önbellek dışı girdi + çıktı | 6.072 | 6.837 |
| Süre | 23,8 sn | 24,9 sn |

v1.2.1 bu koşuda **%30,3 daha az toplam token** kullandı. Önbellek dışı girdi ve çıktı toplamı ise **%12,6 arttı**. Önbellek koşulları eşitlenemediği için tek ölçümden kota tasarrufu sonucu çıkarılamaz. Deney yalnızca bekleme davranışını ölçtü. Tam Lab paketi ve `verify.py` bu karşılaştırmaya dahil edilmedi.

### Uygulama geliştirme deneyi · v1.1 ve v1.2

24 Aralık 2026’da Orchestra v1.1 ve v1.2 aynı hesaplama, API, arayüz ve test görevini ayrı oturumlarda tamamladı. İki sürüm de 45 bağımsız kontrolden geçti ve kör kod incelemesinde 10/10 aldı.

| Ölçüm | v1.1 | v1.2 |
|---|---:|---:|
| Teslim süresi | 344,2 sn | 309,7 sn |
| Model çağrısı | 29 | 38 |
| Toplam token | 807.901 | 999.000 |
| Önbellek dışı girdi + çıktı | 34.552 | 30.761 |

v1.2 bu görevi %10 daha hızlı tamamladı ve toplamda %23,7 daha fazla token kullandı. İki sürüm de görevi tek başına yürüttü. Bu sonuç büyük işlerde delegasyonun etkisini veya abonelik maliyetini göstermiyor.

[Deney sonuçları ve sınırlamalar](Docs/Orchestra/Mikro-AB-Sonuclar.md) · [Ortak görev ve ölçüm yöntemi](Docs/Orchestra/Mikro-AB.md)

## Veriler nerede tutulur?

| Bileşen | Sorumluluk |
|---|---|
| [telemetry.py](telemetry.py) ve [Telemetry](Lab/Backend/Telemetry/) | İzinli JSONL kayıtlarını artımlı okur ve ölçümleri yerel `.runtime/fleet.db` dosyasına yazar. |
| [Yerel API](Lab/Backend/api.py) | Yalnızca `127.0.0.1` üzerinde gözlem verisi sunar. Panelden ajan başlatma, durdurma veya Git işlemi yapma yolu yoktur. |
| [Arayüz](Lab/Frontend/) | React ve TypeScript ile zaman çizelgelerini, geçmişi ve tüketimi gösterir. |
| [Brain bağlantısı](Lab/Backend/Brain/brain_view.py) | Ayrı tutulan özel kasayı salt okunur açar. Farklı bir kurulumda `AVENOX_BEYIN_CLI` değişkenine `beyin.py` yolunu verin. |

Otomatik yenileme yalnızca kayıtlı oturumları izler. `--discover` daha geniş bir oturum başlığı taraması yapar. Yalnızca açıkça izin verilen kapsamda kullanın. Özel kasayı, oturum dosyalarını, SQLite yedeklerini ve kullanıcı ayarlarını Git dışında tutun.

## Geliştirme ve doğrulama

Test bağımlılıkları için aşağıdaki komutları depo kökünden çalıştırın. Tarayıcı testi Microsoft Edge kullanır.

```powershell
py -3.12 -m pip install -r requirements-dev.txt
py -3.12 -m unittest discover
py -3.12 -m unittest discover -s Skills/ancalimon-orchestra/scripts
npm run build
node Tests/smoke.cjs
git diff --check
```

[Kurulum ve kullanım](KULLANIM.md) · [Mimari, test kanıtları ve geri dönüş](Docs/Gozlem-v1.1.md) · [Orkestrasyon araştırması](Docs/Orchestra/Karsilastirma-v1.1.md) · [Kaynaklar ve lisanslar](Skills/ancalimon-orchestra/UPSTREAM.md)
