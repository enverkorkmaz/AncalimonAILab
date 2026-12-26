# Ancalimon AI Lab

**Codex ve Claude Code ile yürütülen kişisel yapay zekâ laboratuvarı: açık kaynak projeler, ajanlara iş bölümü yaptıran iki beceri ve Codex oturumlarını ölçen yerel bir panel.**

| Ne var? | Kısaca |
|---|---|
| [Projeler](#projeler) | Sökülebilen bir Formula 1 arabası ve çalışan programlardan kurulan bir İstanbul |
| [Orchestra](#codex-ve-claude) | Büyük işi paketlere ayıran, gerçekte çalışan modeli ve sonucu denetleyen beceriler. Biri Codex, biri Claude Code için |
| [Gözlem paneli](#hızlı-başlangıç) | Hangi ajan ne zaman çalıştı, hangi modeli kullandı, girdinin ne kadarı önbellekten geldi? Yanıtlar Codex oturum kayıtlarından okunur |

Panel yalnızca izler. Görevleri kendi aracınızdan başlatırsınız, paneli kapattığınızda çalışma devam eder. Yeniden açtığınızda kayıtlı oturumların ölçümleri güncellenir. Gözlem için ek model çağrısı yapılmaz.

[English](README.md) · [Projeler](#projeler) · [Codex ve Claude](#codex-ve-claude) · [Hızlı başlangıç](#hızlı-başlangıç) · [Panelde gezinme](#panelde-gezinme) · [Ölçümleri okuma](#ölçümleri-okuma) · [Yol haritası](Docs/ROADMAP.md)

## Projeler

### [Apex Atelier](https://github.com/enverkorkmaz/ApexAtelier)

[![Apex Atelier: fildişi ve turuncu boyalı 2026 Formula 1 arabası](https://raw.githubusercontent.com/enverkorkmaz/ApexAtelier/main/docs/car.jpg)](https://github.com/enverkorkmaz/ApexAtelier)

Tarayıcıda çalıştırabildiğiniz, kesebildiğiniz ve segmanlarına kadar sökebildiğiniz eksiksiz bir 2026 Formula 1 arabası. 100 parça kartı her parçanın ne işe yaradığını ve ölçülerinin kaynağını anlatır: FIA kuralı, hesap veya temsili seçim. Rüzgâr tüneli havanın arabanın çevresinde nasıl aktığını gösterir. Bu ilk sürüm kabadır, yere basma kuvvetini olduğundan çok düşük bulur.

[Filmi izle](https://github.com/enverkorkmaz/ApexAtelier/blob/main/docs/film.mp4) · [Türkçe tanıtım](https://github.com/enverkorkmaz/ApexAtelier/blob/main/README.tr.md) · [Ne kadar gerçek?](https://github.com/enverkorkmaz/ApexAtelier/blob/main/docs/real.tr.md)

### [The City Inside](https://github.com/enverkorkmaz/TheCityInside)

[![The City Inside: çalışan programların bina olduğu gece İstanbul'u](https://raw.githubusercontent.com/enverkorkmaz/TheCityInside/main/docs/city.jpg)](https://github.com/enverkorkmaz/TheCityInside)

Bilgisayarınızda çalışan programları yağmurlu, minyatür bir İstanbul'da binalara dönüştürür. Çok kullandıklarınız kuleye dönüşür, kapattıklarınız kararır ama adresini korur. Yapay zekâ kullanmaz, hiçbir veriyi dışarı göndermez.

[Türkçe tanıtım](https://github.com/enverkorkmaz/TheCityInside/blob/main/README.tr.md)

İki proje de MIT lisanslıdır. Kodları kendi depolarındadır, burada [Projects](Projects) altında alt modül olarak dururlar. İkisini de indirmek için `git submodule update --init`, tek birini indirmek için örneğin `git submodule update --init Projects/TheCityInside` komutunu çalıştırın. Apex Atelier, filmi nedeniyle yaklaşık 100 MB indirir.

## Codex ve Claude

Lab Codex ile çalışmak üzere kuruldu. Claude Code 24 Aralık 2026'da kendi Orchestra becerisiyle katıldı. Yukarıdaki iki projenin bütün commit'leri Claude Opus 5.6 ortak yazarlık kaydı taşır.

| | Codex | Claude Code |
|---|---|---|
| Beceri | [Orchestra v1.2.1](Skills/ancalimon-orchestra/SKILL.md) | [Orchestra Claude v0.1](Skills/ancalimon-orchestra-claude/SKILL.md) |
| Çağırma | `$ancalimon-orchestra` | `/ancalimon-orchestra-claude` |
| İş kime gider? | Ayrı `codex exec` süreçlerine | Opus, Sonnet ve Haiku alt ajanlarına |
| Gerçek model nasıl doğrulanır? | Oturumun `turn_context` kaydı | [check_models.py](Skills/ancalimon-orchestra-claude/scripts/check_models.py) |
| Panelde ölçüm | Var | Henüz yok |

İki beceri de aynı ilkeyle çalışır: küçük iş devredilmez, ajan raporu kanıt sayılmaz, son kontrolü ana oturum yapar. Kurulum için [Codex](#orchestra-v121-ile-çalışma) ve [Claude Code](#claude-code-ile-çalışma) bölümlerine bakın.

## Hızlı başlangıç

Windows ve PowerShell için Git, Python 3.12, Node.js ve npm gerekir. Gerçek oturumları izlemek için aynı kullanıcı hesabında yerel Codex kayıtları bulunmalıdır. Panel Claude Code oturumlarını okumaz. Brain ve Orchestra isteğe bağlıdır.

### 1. Paneli çalıştırın

```powershell
git clone https://github.com/enverkorkmaz/AncalimonAILab.git
cd AncalimonAILab
py -3.12 -m pip install -r requirements.txt
npm ci
npm run build
py -3.12 server.py
```

Tarayıcıda [127.0.0.1:8742](http://127.0.0.1:8742) adresini açın. Panel ilk açılışta İngilizcedir. Üst çubuktaki TR düğmesi Türkçeye geçirir ve seçiminiz hatırlanır. Sonraki açılışlarda Windows üzerinden [Baslat.cmd](Baslat.cmd) dosyasını kullanabilirsiniz. Arayüz kaynaklarını değiştirdiğinizde `npm run build` komutunu yeniden çalıştırın.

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

### Sürüm karşılaştırmaları

24 Aralık 2026'da Orchestra sürümlerini üç küçük deneyde karşılaştırdık. Her koşul bir kez ölçüldü ve önbellek koşulları eşit değildi. Bu yüzden sonuçlar kota tasarrufu kanıtı değildir.

| Deney | Test sonucu | Toplam token | Önbellek dışı girdi + çıktı |
|---|---|---:|---:|
| Normal çalışma ve kontrollü hata, v1.2 → v1.2.1 | İki sürüm de beklenen sonucu verdi | %16,7 azaldı | %7,7 arttı |
| İlk bekleme deneyi, v1.2 → v1.2.1 | İkisi de 8/8 | %30,3 azaldı | %12,6 arttı |
| Uygulama geliştirme, v1.1 → v1.2 | İkisi de 45 kontrolden geçti | %23,7 arttı | %11,0 azaldı |

<details>
<summary><b>Normal çalışma ve kontrollü hata · v1.2 ve v1.2.1</b></summary>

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

</details>

<details>
<summary><b>İlk bekleme deneyi · v1.2 ve v1.2.1</b></summary>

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

</details>

<details>
<summary><b>Uygulama geliştirme deneyi · v1.1 ve v1.2</b></summary>

24 Aralık 2026’da Orchestra v1.1 ve v1.2 aynı hesaplama, API, arayüz ve test görevini ayrı oturumlarda tamamladı. İki sürüm de 45 bağımsız kontrolden geçti ve kör kod incelemesinde 10/10 aldı.

| Ölçüm | v1.1 | v1.2 |
|---|---:|---:|
| Teslim süresi | 344,2 sn | 309,7 sn |
| Model çağrısı | 29 | 38 |
| Toplam token | 807.901 | 999.000 |
| Önbellek dışı girdi + çıktı | 34.552 | 30.761 |

v1.2 bu görevi %10 daha hızlı tamamladı ve toplamda %23,7 daha fazla token kullandı. İki sürüm de görevi tek başına yürüttü. Bu sonuç büyük işlerde delegasyonun etkisini veya abonelik maliyetini göstermiyor.

</details>

[Deney sonuçları ve sınırlamalar](Docs/Orchestra/Mikro-AB-Sonuclar.md) · [Ortak görev ve ölçüm yöntemi](Docs/Orchestra/Mikro-AB.md)

## Claude Code ile çalışma

[Orchestra Claude](Skills/ancalimon-orchestra-claude/) becerisini depo kökünden Claude Code'un beceri dizinine bağlayın.

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
New-Item -ItemType Junction -Path "$HOME\.claude\skills\ancalimon-orchestra-claude" -Target "$PWD\Skills\ancalimon-orchestra-claude"
```

Yeni bir Claude Code oturumunda `/ancalimon-orchestra-claude` ve ardından görevinizi yazın. Beceri yalnızca bu komutla açılır, Claude onu kendiliğinden başlatmaz. Ana oturum seçtiğiniz modeli korur, planı ve kabulü üstlenir. Büyük işlerde zor paketleri Opus'a, sınırları belli işleri Sonnet'e, toplu veri işlerini Haiku'ya verir. [Rol ve model rehberi](Skills/ancalimon-orchestra-claude/references/roller.md) seçimleri, [operasyon rehberi](Skills/ancalimon-orchestra-claude/references/operasyon.md) paralel çalışmayı açıklar.

İş bitince `check_models.py` her alt ajan için istenen modelle çalışan modeli karşılaştırır. Bu kontrol Claude Code'un belgelenmemiş yerel kayıt biçimine dayanır ve 2.1.358 sürümüyle denendi. v0.1'in token veya kota etkisi henüz ölçülmedi.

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
py -3.12 -m unittest discover -s Skills/ancalimon-orchestra-claude/scripts
npm run build
node Tests/smoke.cjs
git diff --check
```

[Kurulum ve kullanım](KULLANIM.md) · [Mimari, test kanıtları ve geri dönüş](Docs/Gozlem-v1.1.md) · [Orkestrasyon araştırması](Docs/Orchestra/Karsilastirma-v1.1.md) · Kaynaklar ve lisanslar: [Codex becerisi](Skills/ancalimon-orchestra/UPSTREAM.md), [Claude becerisi](Skills/ancalimon-orchestra-claude/UPSTREAM.md)
