# Ressam (ilk klibin sahneleri + eklemli karakterler)

İlk Ressam klibinin (PIL) sahneleri `kaynak/render.py` ile aynen çizilir; çöp adamların yerine `cizgi.js` eklemli iskeleti koyar.

1. Ses: `voice/kayit.mp3` (repoda değil) → `python ../../tools/hizala.py voice/kayit.mp3 voice/metin.txt voice/words.json`
2. Zamanlama: `cd kaynak && python zamanla.py ../voice/kayit.mp3 ../voice/words.json timing_rec.json voice_clean.wav`
3. Müzik ve miks: `python music.py <DUR> && python mix.py && cp mix.wav ../audio/mix.wav`
   (piyano örnekleri: `npm pack @audio-samples/piano-mp3-velocity4@1.0.5` ve `velocity8`, `piano/` altına açılır; Salamander Grand Piano, Alexander Holm, CC BY 3.0)
4. Arka plan kareleri: `REC=1 KARAKTERSIZ=1 SAHNE=../sahne.json KARELER=../arka python render.py`
   (fontlar `fonts/Nunito.ttf`, `fonts/Caveat.ttf`: google/fonts, SIL OFL)
5. Video: `cd ../../../engine && node cizgi.mjs ressam-klasik`
