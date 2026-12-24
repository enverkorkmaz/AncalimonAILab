# Ancalimon Orchestra kaynak kaydı

22 Aralık 2026 · Windows · [İnceleme ve tarihçe](../../Docs/Orchestra/Arastirma.md)

Bu beceri Lab için uyarlanmıştır. [MIT lisans metni](LICENSE) bu dizindedir. Aşağıdaki bağlantılar tasarım kaynaklarıdır. Dış depoların kurulumu veya bu metinlerde önerilen komutların çalıştırılması gerekmez.

| Kaynak ve sabit revizyon | Alınan fikir | Lab sınırı |
|---|---|---|
| avenoxskills · 18.12.2026 · `33f72d428425638db77a617c72a15bdb22083da5` · [MIT](https://github.com/avenoxai/avenoxskills/blob/33f72d428425638db77a617c72a15bdb22083da5/LICENSE) | [Astra](https://github.com/avenoxai/avenoxskills/blob/33f72d428425638db77a617c72a15bdb22083da5/skills/astra-orchestration/SKILL.md) ile göreve göre brief, [Codex Fleet](https://github.com/avenoxai/avenoxskills/blob/33f72d428425638db77a617c72a15bdb22083da5/skills/codex-fleet/SKILL.md#part-3--fleets-parallel-multi-lane-orchestration) ile ayrık sahiplik ve bağımsız kontrol | Yalnız Codex. Claude, OMP, harici inceleme, otomatik sağlayıcı değişimi ve ücretli API geçişi yok. |
| Aynı revizyon · [limit.py](https://github.com/avenoxai/avenoxskills/blob/33f72d428425638db77a617c72a15bdb22083da5/skills/limit/scripts/limit.py) | Tarihli kota pencereleri, geçersiz ölçümü bilinmiyor olarak koruma | Yerel Codex JSONL. Kimlik dosyası, canlı kota sorgusu veya ek model çağrısı yok. |
| avenoxbeyin · 19.12.2026 · v3.29.0 · `89509f59455edf99a79e6b6debb32558996ede91` · [MIT](https://github.com/avenoxai/avenoxbeyin/blob/89509f59455edf99a79e6b6debb32558996ede91/LICENSE) | [Kullanım paneli](https://github.com/avenoxai/avenoxbeyin/blob/89509f59455edf99a79e6b6debb32558996ede91/extras/kullanim-paneli/usage.py) ile metinsiz yerel ölçüm, [Beyin](https://github.com/avenoxai/avenoxbeyin/blob/89509f59455edf99a79e6b6debb32558996ede91/README.md) ile kaynaklı hafıza | Claude panelini kurmadan Fleet SQLite içinde artımlı Codex ölçümü. Özel kasa ve telemetri ayrı. |
| serai-oss · 08.12.2026 · `435bd6e3ca4451390c45e3d6666bfbea892fcf42` · [Apache 2.0](https://github.com/avenoxai/serai-oss/blob/435bd6e3ca4451390c45e3d6666bfbea892fcf42/LICENSE) | [Conductor](https://github.com/avenoxai/serai-oss/blob/435bd6e3ca4451390c45e3d6666bfbea892fcf42/apps/cli/src/fleet-conductor.ts) ile açık kurallar, bekleme, kanıt ve kurtarma | Serai sunucusu, izin atlama seçenekleri ve uzaktan çalıştırma taşınmaz. Serai’nin deterministik politika motoru taşınmadı. Lab kararlarını ana oturum verir. Gerçek Codex işi kendi kotasını tüketebilir. |

Avenox’un iki MIT kaynağında hak sahibi © 2026 Avenox. Doğrudan kod veya önemli metin bölümleri yeniden dağıtılırsa ilgili lisans bildirimleri korunmalıdır. Serai ayrı lisanslıdır. Tarihsel [Fable](https://github.com/avenoxai/avenoxskills/blob/18e74b8741f851d3362fe00c8f632bec391e947b/skills/fable-orchestration/SKILL.md), [18 Aralık değişikliği](https://github.com/avenoxai/avenoxskills/commit/359a55f4bf2064dc033fe25409268e8627b46280) öncesindeki politikayı gösterir. Güncel bir bağımlılık değildir.
## Uyarlama ve sonraki güncelleme

Yerel codex-fleet/SKILL.md ile upstream arasında başlangıçta YAML açıklamasının tırnakları farklıydı. Yeni metin eski monolitin CLI, çoklu görsel, görsel üretim, hata, kurtarma ve Fleet bölümlerini ayrı operasyon notlarına dönüştürür. Avenox’un Windows scripts/Invoke-KeepAwake.ps1 ve scripts/Resize-Image.ps1 dosyaları eski Lab kopyasından aynen taşındı. Invoke-KeepAwake.ps1 24 Aralık 2026'da Windows PowerShell 5.1 ile çalışacak şekilde uyarlandı. MIT metni LICENSE içinde korundu. Serai kodu alınmadı.

- Avenox’un görev bazlı seçimini ve yöntemini koruyoruz. Tek modele sabitleme, tüm işleri koşulsuz paralelleştirme ve sabit maliyet katsayıları yerine Conductor eldeki kanıta bakar. Kullanıcı rutin işlerde Sol önceliği ve bağımsız süreç istedi.
- --last yerine UUID, kimlik karışmasını önler. Geçici CLI kaydında bağlam kanıtı bulunmadığından Orchestra için kalıcı oturum ve turn_context denetimi var. Eski panelin geçici modu uyumluluk için korunur.
- Geniş sandbox, --ignore-rules, ücretli görsel yedeği ve dış aktarım tarifleri taşınmadı. Lab izinlerini ve abonelik sınırını koruyoruz. Görsel yetenekler kurulu araçtan kontrol edilir.
- Eklenen yerel bileşenler SQLite imleci, Conductor bağlantısı, kullanım özeti, kanıt işaretleri, hazır plan istemcisi ve panel sekmesi. limit.py yaklaşımındaki olay tarihi, çekirdek pencere ve 45 dakika denetimi korundu. Hesap kimliği okunmadığı için etkin hesabı garanti edemeyiz.

Güncellemede ayrı araştırma klonunda git fetch --tags yap. HEAD yerine yeni uzak SHA’yı kaydet. git log --oneline ESKI..YENI ve git diff --find-renames ESKI YENI -- README.md LICENSE skills tests ile değişimleri incele. Beyin için template, extras ve docs, Serai için apps/cli/src/fleet* kullan. Tarihçe için git log --follow -- ilgili/dosya çalıştır. CLI yardımını, model kataloğunu, lisansı ve yerel farkları yeniden karşılaştır. Özel kasaya upstream kopyalama. Kararı ve tarihini bu dosyaya ekleyip birim, tarayıcı ve en küçük uygun gerçek çağrıyı tekrarla.

23 Aralık 2026 · [v1.1 karşılaştırması ve kaynak ayrımı](../../Docs/Orchestra/Karsilastirma-v1.1.md). Bağımsız exec korunur. Panel istemcisi emekliye ayrıldı.
