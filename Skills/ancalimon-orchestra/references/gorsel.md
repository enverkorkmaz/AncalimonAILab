# Görsel üretimi

Mevcut imagegen becerisinin güncel kurallarını ve yerleşik image_gen aracını kullan. Üretim brifingine kullanım yeri, sahne, konu, kompozisyon, malzeme, ışık, renk, boşluk, boyut, aynen korunacak metin ve kaçınılacak öğeleri ekle. Araç yoksa açıkça bildir. Prosedürel çizim veya ücretli API'ye sessiz geçiş yok.

Bağımsız görseller ayrı iş olabilir. Devamlılıkta karakter sayfası, stil ve önceki kareyi rolleriyle belirt. İlk çıktıyı gözle doğruladıktan sonra sonraki kareye geç. CLI örneğinde -i listesini -- ile bitir.

~~~powershell
codex exec --skip-git-repo-check --sandbox workspace-write --json -C $dir -m gpt-6.2-sol -c model_reasoning_effort=medium -i $sheet -i $previous -- '$imagegen Use built-in image_gen only. Match reference 1 character and reference 2 scene. Save one PNG to frame03.png. Report missing tools.'
~~~

Yalnız yetkili hedefe kopyala. Gerekirse CODEX_HOME/generated_images altındaki doğru oturum kimliğiyle eşleştir. Boyutu, alfa kanalını, görseli ve kompozisyonu kontrol et. Küçük dosya tek başına hata kanıtı değildir. Şeffaflık için kurulu aracın desteğini kontrol et. Gerekirse tekdüze kontrast fon ve kurulu remove_chroma_key.py yardımını kullan. Windows ölçekleme veya merkezden kırpma için scripts/Resize-Image.ps1 -Path in.png -Out out.png -Width 512 ve gerektiğinde -Crop. Kaynağı koru.
