---
name: ancalimon-orchestra-claude
description: "Claude Code'da büyük işi planla, bağımsız paketleri Opus, Sonnet ve Haiku alt ajanlarına dağıt, gerçek modeli ve sonucu doğrula. Yalnız /ancalimon-orchestra-claude ile çağrılır."
disable-model-invocation: true
argument-hint: "[görev]"
allowed-tools: Read(~/.claude/skills/ancalimon-orchestra-claude/**), Read(//d/codex/GitHub/AncalimonAILab/Skills/ancalimon-orchestra-claude/**)
---

# Ancalimon Orchestra Claude v0.1

Görev: $ARGUMENTS

Conductor bu oturumdur. Kullanıcının model ve eforunu koru. Bu çağrı, aşağıdaki sınırlar içinde Agent aracını kullanma iznidir. Commit, push, yayın veya silme izni değildir.

1. Amacı, kabul kanıtını, riski ve yetkiyi belirle. İlgili AGENTS.md ve CLAUDE.md kurallarını, fiziksel kökü, SHA'yı ve yerel farkı kontrol et. Lab'daki "yalnız codex exec" kuralı Codex oturumları içindir. Kullanıcının bu komutu çağırması Claude alt ajanlarını seçtiğini gösterir.
2. Küçük, belirli veya sıkı bağımlı işi doğrudan yap, ajan açma. Devretmek, brifing ve kontrolden pahalıysa devretme.
3. Büyük işte koddan önce [paketleri, sahipleri ve modelleri](references/roller.md) ayır. Mimari, ortak sözleşme, uyuşmazlık, entegrasyon ve kabul sende kalır.
4. Referansları Read aracıyla `${CLAUDE_SKILL_DIR}/references/` altından oku. Her Agent çağrısında `model` değerini açıkça yaz. Bağımsız ajanları aynı mesajda başlat, bağımlıları sırala. [Operasyon](references/operasyon.md) kurallarına uy.
5. Ajan raporu iddiadır. Farkı oku, kabul kontrolünü kendin çalıştır, birleşik sonucu sına. Ajan açtıysan modelleri doğrula:

   `py -3.12 "${CLAUDE_SKILL_DIR}/scripts/check_models.py" --session ${CLAUDE_SESSION_ID}`

6. Teslimde sonucu, kimin neyi yaptığını, geçen ve koşmayan kontrolleri ve kalan riski kısa yaz. Commit yalnız yetki varsa ve yalnız senden çıkar.

[Kaynaklar](UPSTREAM.md)
