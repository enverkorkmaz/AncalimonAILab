# Operasyon

## Yazan ajanlar

Tek yazıcı ortak ağacı kullanabilir. Aynı depoya paralel yazan her ajana temiz ve test edilmiş SHA'dan ayrı worktree aç:

`git -C <kök> worktree add --detach <ayrı-yol> <sha>`

Mutlak worktree yolunu brifinge yaz ve yalnız orada çalışmasını iste. Agent aracının `isolation: "worktree"` seçeneği oturum klasörünün deposunu kullanır ve tabanı yerel HEAD olmayabilir. Lab üst klasörü Git deposu değildir. Bu yüzden elle açılan worktree tercih edilir.

Teslimde her worktree'de `git status --short` ve yeni dosyalar dahil bütün farkı incele. Sahiplik dışı dosya varsa kabul etme. Değişiklikleri sırayla ana ağaca al, her adımda ilgili testi, sonda bütün testleri çalıştır. Başarısız worktree'yi koru. Kaldırmadan önce işin alındığını doğrula.

## Bekleme ve hata

- Ajan arka planda çalışır ve bitince bildirim gelir. Durum sorgulama, kaydını bağlama yükleme, sonucu tahmin etme.
- Eksik işte aynı ajana SendMessage ile devam et. Koşul değişmeden aynı brifingi tekrarlama.
- Kısmi sonuç, atlanan test veya engeli başarı sayma. Yalnız kendi başlattığın ajanı durdur.

## Kabul

Raporu fark ve kendi çalıştırdığın komutla eşleştir. Çelişkide dosya ve komut çıktısı geçerlidir, çelişkiyi teslimde belirt. Yüksek riskte uygulamayı yazmayan bir `opus` ajanına salt okunur inceleme ver, kendi sonucunu ona söyleme.

Lab deposunda, fiziksel kökte mevcut yardımcıları kullan:

- Tam kontrol: `py -3.12 Skills/ancalimon-orchestra/scripts/verify.py --lab`
- Yetkili commit: `py -3.12 Skills/ancalimon-orchestra/scripts/checkpoint.py --base <sha> -m "<mesaj>" -- <dosyalar>`

## Model kontrolü

`check_models.py` yalnız model adlarını, ajan kimliğini ve durumu yazdırır. Çıkış 0 bütün ajanların istenen model ailesinde çalıştığını gösterir. `MISMATCH`, `UNSPECIFIED` veya `NO_EVIDENCE` varsa o ajanın sonucunu doğrulanmış modelle yapılmış gibi sunma. Aynı oturumdaki eski ajanlar da listelenir, tek ajan için `--agent <kimlik>` kullan. Betik işin doğruluğunu kanıtlamaz. Claude Code'un belgelenmemiş yerel kayıt biçimine dayanır, 2.1.358 ile denendi. Biçim değişirse sonucu bilinmiyor say.
