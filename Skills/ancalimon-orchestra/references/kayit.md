# Ölçüm ve kalıcı bilgi

Lab kökünden `$meter='D:/codex/AncalimonAILab/Projects/AncalimonAgentPanel/telemetry.py'`. Varsayılan kök CODEX_THREAD_ID. Eksikse gerçek --session UUID ver. Kimlik uydurma.

~~~powershell
py -3.12 $meter --project Orchestra
py -3.12 $meter --child $thread --mark $thread --expect gpt-6.2-sol medium
py -3.12 $meter --detail
py -3.12 $meter --history --detail
~~~

--child yalnız kendi bağımsız sürecine aittir. Fleet'in yönettiği ajanları ikinci kez ekleme. Başarısızlık doğrulandıysa --mark UUID --outcome error, gerçek ek deneme sayısı biliniyorsa --retries N kullan. Kök için kanıt varsa --tests passed veya failed, --decision accepted veya rejected. Bunlar Conductor beyanıdır. Aynı oturumda devam toplamı artırabilir. Karma modeli tek modele yazma. Panel yalnız kaydedilen son örneği okur.

Lab için izinliyse `py -3.12 D:/codex/AncalimonAILab/Brain/beyin.py note-read knowledge/concepts/ancalimon-ai-lab.md`. Gerekirse yalnız ilgili context sorgusu. Kalıcı sonuçta gerçek kaynak, commit ve test kanıtıyla note-read → note-edit (mevcut hash ile) veya note-create. Geri oku. session-writes --harness codex ile doğrulanan köprü kimliğini receipt --harness codex --session ... --event-id ... --summary ... --ref ... için kullan, evidence durumunu denetle. Köprü eksikse bildir. Ham sayaç, log, kişisel bilgi ve geçici sorunları hafızaya kopyalama. Otomatik AI incelemesi açma.
