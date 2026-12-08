# Nokta (Boyutlar giriş bölümü), ses kaydı yok

Yarı otomatik: sahneler bu hikâyeye özel elle kuruldu (kaynak/nokta.py), altyazı okuma hızında, müzik/efekt kaynak/muzik.py.
Ses (2026-12-08): ElevenLabs kaydı voice/kayit.mp3 (repoya girmez) → voice/voice.wav; hizalama voice/hizalama.json (elle doğrulandı; hizala.py "Çizgi genişledi" parçasını kaydırmıştı). Her grubun sesi sahnesi başladıktan 0,4 sn sonra girer, altyazı konuşmayla belirir, müzik konuşurken ~8 dB kısılır. Ses yoksa okuma hızına döner.
Karakter yalnız bir nokta (Mehmet, 2026-12-08). Açılış onaylı akışla: bordo defter (kalem sayfaya nokta koyar) → KAM 1 kulis (nokta gerinir, aynaya zıplar, kamerayı fark edip camına tıklatır) → 3B boş sahne (KAM 2 kulis yanı, KAM 3 salon, KAM 4 sahne; dimmer) → noktaya odaklanan geçiş (nokta ekranı doldurur, içi Sahne Karası) → hikâye → final sahne, perde açılır.

```bash
cd stories/nokta/kaynak && python3 nokta.py ../arka && python3 muzik.py    # arka plan kareleri (~1 dk) + audio/mix.wav
cd ../../../engine && node cizgi.mjs nokta                                   # insan katmanı (cizgi.js) + ses → out/nokta.mp4 (~4 dk)
python3 nokta.py /tmp/x still 25 60 80                                     # tek kareler
```
Süreler ve metin: nokta.py başındaki METIN, SURE; insan eylemleri EY (sahne.json ile cizgi.js'e geçer).
